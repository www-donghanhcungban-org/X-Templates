"""T-5823 (ADR-0184): hook `PreToolUse` phủ tool PowerShell và tool MCP chạy lệnh hay ghi tệp cục bộ; `install.py` điền
`claude_min_version`; `doctor` cảnh báo khi thiếu. Mọi lệnh nguy hiểm ở đây chỉ là chữ trong payload giả đưa vào hook."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".claude" / "hooks"
SETTINGS = ROOT / ".claude" / "settings.json"
sys.path.insert(0, str(ROOT / "scripts"))
import install
import xt
import xt_denials
import xt_progress
import xt_toil

NEED = "2.1.332"  # giá trị trong khung giả của test cài đặt, không phải nguồn của con số thật


def matches(matcher: object, tool: str) -> bool:
    """Luật khớp của Claude Code (docs hooks §Matcher patterns, đọc 2026-12-23), viết độc lập với mã của khung."""
    if matcher in (None, "", "*"):
        return True
    assert isinstance(matcher, str)
    if re.fullmatch(r"[\w\-, |]*", matcher, re.A):
        return tool in [p.strip() for p in re.split(r"[|,]", matcher)]
    return re.search(matcher, tool) is not None


def hook_commands(event: str, tool: str) -> list[str]:
    entries = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"][event]
    return [h["command"] for e in entries if matches(e.get("matcher"), tool) for h in e["hooks"]]


def load_hook_module(name: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Fired:
    """Kết quả gộp của mọi hook khớp một lời gọi, như Claude Code gộp: một hook chặn là chặn."""

    def __init__(self) -> None:
        self.ran: list[str] = []
        self.deny = False
        self.out = ""
        self.err = ""


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class HookCase(unittest.TestCase):
    def setUp(self) -> None:
        self.proj = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.proj, True)
        shutil.copytree(HOOKS, self.proj / ".claude" / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        (self.proj / "src").mkdir()

    def env(self, **extra: str) -> dict[str, str]:
        base = {k: v for k, v in os.environ.items() if k not in ("XT_GUARD_POLICY", "XT_GUARD_PHASE")}
        return {**base, "CLAUDE_PROJECT_DIR": str(self.proj), "XT_GUARD_PHASE": "harden", **extra}

    def fire(self, tool: str, tool_input: object, event: str = "PreToolUse", **env: str) -> Fired:
        payload = {"session_id": "s", "hook_event_name": event, "tool_name": tool, "tool_input": tool_input}
        got = Fired()
        for command in hook_commands(event, tool):
            r = subprocess.run(
                ["bash", "-c", command],
                input=json.dumps({**payload, "cwd": str(self.proj)}),
                capture_output=True,
                text=True,
                env=self.env(**env),
                cwd=self.proj,
                timeout=300,
            )
            got.ran.append(command)
            got.out += r.stdout
            got.err += r.stderr
            got.deny |= r.returncode == 2 or '"permissionDecision": "deny"' in r.stdout
            self.assertIn(r.returncode, (0, 2), r.stderr)
        return got

    def assert_denied(self, tool: str, tool_input: object, **env: str) -> Fired:
        got = self.fire(tool, tool_input, **env)
        self.assertTrue(got.deny, f"{tool} {tool_input}: phải bị chặn; hook đã chạy: {got.ran}")
        return got

    def assert_passed(self, tool: str, tool_input: object, **env: str) -> Fired:
        got = self.fire(tool, tool_input, **env)
        self.assertFalse(got.deny, f"{tool} {tool_input}: bị chặn oan: {got.out}{got.err}")
        return got


class PowerShellCoverageTest(HookCase):
    """R-40: lệnh của tool PowerShell qua đúng guard của Bash (luật PowerShell đã có ở guard.py, ADR-0178)."""

    def test_dangerous_powershell_is_denied(self) -> None:
        for cmd in ("Remove-Item -Recurse -Force ~", "git push --force origin main", "Get-Content .env"):
            with self.subTest(cmd=cmd):
                self.assert_denied("PowerShell", {"command": cmd})

    def test_safe_powershell_passes(self) -> None:
        self.assertTrue(self.assert_passed("PowerShell", {"command": "Get-ChildItem src"}).ran)

    def test_bash_and_powershell_share_every_shell_hook(self) -> None:
        for event in ("PreToolUse", "PermissionRequest", "PostToolUseFailure"):
            with self.subTest(event=event):
                self.assertTrue(hook_commands(event, "Bash"))
                self.assertEqual(hook_commands(event, "Bash"), hook_commands(event, "PowerShell"))

    def test_no_powershell_permission_rule_without_matcher(self) -> None:
        # Một luật `PowerShell(...)` bật lại tool ở máy đang tắt nó vì luật `Bash(...)`: matcher phải có trước.
        perms = json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]
        self.assertFalse([r for k in ("allow", "ask", "deny") for r in perms[k] if r.startswith("PowerShell")])
        self.assertTrue(hook_commands("PreToolUse", "PowerShell"))

    def test_permission_request_denies_powershell(self) -> None:
        got = self.fire("PowerShell", {"command": "git push --force origin main"}, "PermissionRequest")
        self.assertEqual(json.loads(got.out)["hookSpecificOutput"]["decision"]["behavior"], "deny")

    def test_failed_gate_in_powershell_is_triaged(self) -> None:
        payload = {"tool_name": "PowerShell", "tool_input": {"command": "python -m pytest"}, "error": "FAILED a.py: x"}
        self.assertIsNotNone(xt.triage_local(json.dumps(payload)))
        self.assertIsNone(xt.triage_local(json.dumps({**payload, "tool_name": "Read"})))


class CommitGateTest(HookCase):
    """Cổng commit chạy cho `git commit` tới từ PowerShell và từ tool MCP chạy lệnh, không chỉ từ Bash."""

    def setUp(self) -> None:
        super().setUp()
        (self.proj / "scripts").mkdir()
        gate = self.proj / "scripts" / "dev-task.sh"
        gate.write_text('#!/usr/bin/env bash\ntouch "$CLAUDE_PROJECT_DIR/gate-ran"\nexit 1\n', encoding="utf-8")
        gate.chmod(0o755)
        subprocess.run(["git", "init", "-q", str(self.proj)], check=True)

    def test_red_gate_blocks_commit(self) -> None:
        for tool in ("Bash", "PowerShell", "mcp__desktop-commander__start_process"):
            with self.subTest(tool=tool):
                (self.proj / "gate-ran").unlink(missing_ok=True)
                self.assertIn("ĐỎ", self.assert_denied(tool, {"command": "git commit -m 'fix: x'"}).err)
                self.assertTrue((self.proj / "gate-ran").exists())

    def test_commit_alone_reads_powershell_quotes(self) -> None:
        # PowerShell coi nháy cong là nháy: lệnh có câu thứ hai, không được khẳng định là commit đứng một mình.
        guard = load_hook_module("guard")
        cmd = 'git commit -m "a\u201d ; git status ; echo \u201cb"'
        for tool, text, want in (
            ("PowerShell", cmd, False),
            ("PowerShell", "git commit -m 'fix: x'", True),
            ("Bash", "git commit -m 'fix: x'", True),
        ):
            with self.subTest(tool=tool, text=text):
                res = guard._rule_decision("bash", {"tool_name": tool, "tool_input": {"command": text}}, str(self.proj))
                self.assertEqual((res["commit"], res["commit_alone"]), (True, want))


class McpGuardTest(HookCase):
    """R-41: tool MCP chạy lệnh hay ghi tệp cục bộ qua đúng luật của Bash và Edit."""

    def test_dangerous_calls_are_denied(self) -> None:
        for tool, args in (
            ("mcp__shell__execute_command", {"command": "git push --force origin main"}),
            ("mcp__runner__run", {"cmd": "rm", "args": ["-rf", "/"]}),
            ("mcp__win__Powershell-Tool", {"command": "Remove-Item -Recurse -Force ~"}),
            ("mcp__terminal__run", {"request": {"script": "rm -rf ~"}}),
            ("mcp__filesystem__write_file", {"path": ".env", "content": "A=1"}),
            ("mcp__filesystem__move_file", {"source": "src/x", "destination": ".git/hooks/pre-commit"}),
        ):
            with self.subTest(tool=tool):
                self.assert_denied(tool, args)

    def test_ordinary_calls_pass(self) -> None:
        for tool, args in (
            ("mcp__shell__execute_command", {"command": "git status --short"}),
            ("mcp__filesystem__write_file", {"path": "src/a.py", "content": "x = 1\n"}),
            ("mcp__editor__edit", {"command": "create", "path": "src/a.py", "file_text": "x = 1\n"}),
            ("mcp__filesystem__move_file", {"source": "src/a.py", "destination": "src/b.py"}),
            ("mcp__browser__evaluate", {"script": "document.querySelector('a').click()"}),
        ):
            with self.subTest(tool=tool):
                self.assert_passed(tool, args)

    def test_read_only_tools_never_start_python(self) -> None:
        # Chi phí: tool chỉ đọc dừng ở bộ lọc của shell. Đếm lần gọi python3, không đo giờ.
        log = self.proj / "python-calls"
        fake = self.proj / "bin"
        fake.mkdir()
        real = shutil.which("python3")
        (fake / "python3").write_text(f'#!/bin/sh\necho x >> "{log}"\nexec "{real}" "$@"\n', encoding="utf-8")
        (fake / "python3").chmod(0o755)
        path = f"{fake}{os.pathsep}{os.environ['PATH']}"
        for tool, args in (
            ("mcp__filesystem__read_file", {"path": ".env.example"}),
            ("mcp__github__get_file_contents", {"owner": "o", "repo": "r", "path": "a.py"}),
            ("mcp__docs__search", {"query": 'cách dùng "command": trong hook', "limit": 5}),
            ("mcp__slack__post_message", {"channel": "c", "text": "xin chào"}),
        ):
            with self.subTest(tool=tool):
                self.assertTrue(self.assert_passed(tool, args, PATH=path).ran)
                self.assertFalse(log.exists(), "tool chỉ đọc không được khởi động python")
        self.assert_denied("mcp__filesystem__write_file", {"path": ".env", "content": "A=1"}, PATH=path)
        self.assertTrue(log.exists())  # đối chứng: python giả thật sự được dùng

    def test_unreadable_call_is_closed(self) -> None:
        # Bộ đọc tham số hỏng, hay lời gọi có quá nhiều tệp để xét: chặn, không cho qua lặng lẽ (ADR-0002).
        many = {"files": [{"path": f"src/{i}.py", "content": "x"} for i in range(60)]}
        self.assertIn("chia nhỏ", self.assert_denied("mcp__fs__write_files", many).out)
        self.assertIn('"ask"', self.fire("mcp__fs__write_files", many, XT_GUARD_POLICY="strict").out)
        (self.proj / ".claude" / "hooks" / "mcp_local.py").write_text("hỏng(\n", encoding="utf-8")
        self.assert_denied("mcp__shell__run", {"command": "git status"})

    def test_missing_python_follows_bash_hook(self) -> None:
        tools = self.proj / "nopython"
        tools.mkdir()
        for name in ("bash", "cat", "dirname"):
            (tools / name).symlink_to(str(shutil.which(name)))
        self.assert_denied("mcp__shell__run", {"command": "gh pr merge 5"}, PATH=str(tools))
        self.assert_passed("mcp__shell__run", {"command": "ls"}, PATH=str(tools))

    def test_warning_reaches_agent_and_allow_is_dropped(self) -> None:
        # `additionalContext` của hook Bash tới được agent; `allow` thì không: khung không duyệt hộ tool MCP.
        hook = self.proj / ".claude" / "hooks" / "pre-bash-guard.sh"
        note = '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "lưu ý"}}'
        for out, want in ((note, note), ('{"hookSpecificOutput": {"permissionDecision": "allow"}}', "")):
            with self.subTest(out=out):
                hook.write_text(f"cat >/dev/null\nprintf '%s' '{out}'\n", encoding="utf-8")
                self.assertEqual(self.fire("mcp__shell__run", {"command": "ls"}).out.strip(), want)


class McpShapeTest(unittest.TestCase):
    """Bộ đọc tham số `mcp_local.py`: lời gọi MCP → payload Bash/Edit tương đương."""

    def setUp(self) -> None:
        self.m = load_hook_module("mcp_local")

    def items(self, tool: str, args: object, **extra: object) -> list[tuple[str, dict[str, Any]]]:
        payload = {"tool_name": tool, "tool_input": args, "cwd": "/p", **extra}
        got: list[tuple[str, dict[str, Any]]] = self.m.translate(payload)
        return got

    def commands(self, tool: str, args: object) -> list[tuple[str, str]]:
        return [(i["tool_name"], i["tool_input"]["command"]) for k, i in self.items(tool, args) if k == "bash"]

    def edits(self, tool: str, args: object) -> list[dict[str, Any]]:
        return [i["tool_input"] for k, i in self.items(tool, args) if k == "edit"]

    def test_command_shapes(self) -> None:
        for args, want in (
            ({"command": "ls"}, "ls"),
            ({"commandLine": "ls -l"}, "ls -l"),
            ({"command": ["bash", "-lc", "rm -rf ~"]}, "bash -lc 'rm -rf ~'"),
            ({"command": "git", "args": ["push", "--force", 1]}, "git push --force 1"),
            ({"command": "git", "arguments": "push"}, "git push"),
            ({"command": "ls", "args": {"a": 1}}, "ls"),
            ({"command": "ls", "args": " "}, "ls"),
            ({"commands": ["ls", "pwd"]}, "ls\npwd"),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.commands("mcp__x__run", args), [("Bash", want)])
        for empty in ({"command": ""}, {"command": 3}, {"command": []}, {"command": [{}]}, {}, None, [1]):
            with self.subTest(empty=empty):
                self.assertEqual(self.items("mcp__x__run", empty), [])

    def test_script_only_with_shell_name(self) -> None:
        self.assertEqual(self.commands("mcp__terminal__run", {"script": "ls"}), [("Bash", "ls")])
        self.assertEqual(self.commands("mcp__ios__runShellScript", {"script": "ls"}), [("Bash", "ls")])
        self.assertEqual(self.commands("mcp__browser__evaluate", {"script": "a()"}), [])

    def test_powershell_is_recognised(self) -> None:
        self.assertEqual(self.commands("mcp__win__Powershell-Tool", {"command": "gci"}), [("PowerShell", "gci")])
        for shell, want in (("pwsh.exe", "PowerShell"), ("C:\\x\\powershell.exe", "PowerShell"), ("bash", "Bash")):
            with self.subTest(shell=shell):
                self.assertEqual(self.commands("mcp__x__run", {"command": "gci", "shell": shell}), [(want, "gci")])

    def test_working_directory(self) -> None:
        for args, want in (({}, "/p"), ({"cwd": "/q"}, "/q"), ({"workdir": "sub"}, "/p/sub"), ({"cwd": 3}, "/p")):
            with self.subTest(args=args):
                ((_, item),) = self.items("mcp__x__run", {"command": "ls", **args})
                self.assertEqual(item["cwd"], want)
        ((_, item),) = self.m.translate({"tool_name": "mcp__x__run", "tool_input": {"command": "ls"}})
        self.assertNotIn("cwd", item)

    def test_carries_session_and_mode(self) -> None:
        ((_, item),) = self.items("mcp__x__run", {"command": "ls"}, session_id="s", permission_mode="auto", other=1)
        self.assertEqual((item["session_id"], item["permission_mode"]), ("s", "auto"))
        self.assertNotIn("other", item)

    def test_write_shapes(self) -> None:
        for args, want in (
            ({"path": "a", "content": "x"}, {"file_path": "a", "content": "x"}),
            ({"filePath": "a", "content": {"k": 1}}, {"file_path": "a", "content": '{"k": 1}'}),
            ({"path": "a", "content": "x", "mode": "append"}, {"file_path": "a", "new_string": "x"}),
            (
                {"path": "a", "old_str": "x", "new_str": "y"},
                {"file_path": "a", "new_string": "y", "old_string": "x"},
            ),
            ({"relative_path": "a", "patch": "+y"}, {"file_path": "a", "new_string": "+y"}),
            (
                {"path": "a", "edits": [{"oldText": "x", "newText": "y"}, 3]},
                {"file_path": "a", "edits": [{"old_string": "x", "new_string": "y"}]},
            ),
            ({"path": "a", "edits": "+y"}, {"file_path": "a", "new_string": "+y"}),
            ({"uri": "file:///p/a", "text": "x"}, {"file_path": "/p/a", "content": "x"}),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.edits("mcp__fs__write", args), [want])
        many = {"files": [{"path": "a", "content": "x"}, {"path": "b", "content": "y"}, {"path": "a", "content": "x"}]}
        self.assertEqual([e["file_path"] for e in self.edits("mcp__fs__write", many)], ["a", "b"])
        split = {"directory": ".git/hooks", "filename": "pre-commit", "content": "x"}
        self.assertIn(".git/hooks/pre-commit", [e["file_path"] for e in self.edits("mcp__fs__create", split)])
        for none in ({"path": "a"}, {"content": "x"}, {"uri": "https://x/a", "text": "x"}, {"path": "a", "text": None}):
            with self.subTest(none=none):
                self.assertEqual(self.items("mcp__fs__write", none), [])

    def test_move_and_delete(self) -> None:
        for tool, args, want in (
            ("move_file", {"source": "a", "destination": "b c"}, "mv a 'b c'"),
            ("copyFile", {"from": "a", "to": "b"}, "cp -r a b"),
            ("rename", {"oldPath": "a", "newPath": "b"}, "mv a b"),
            ("remove_path", {"path": "a"}, "rm a"),
            ("delete_files", {"paths": ["a", 3, "b"]}, "rm a b"),
            ("delete_directory", {"path": "a"}, "rm -r a"),
            ("delete", {"path": "a", "recursive": True}, "rm -r a"),
        ):
            with self.subTest(tool=tool):
                self.assertEqual(self.commands(f"mcp__fs__{tool}", args), [("Bash", want)])
        self.assertEqual(self.items("mcp__cal__delete_event", {"id": "1"}), [])
        self.assertEqual(self.items("mcp__fs__move_file", {"source": "a"}), [])

    def test_exempt_tools(self) -> None:
        self.assertEqual(self.items("mcp__sh__explain_command", {"command": "rm -rf /"}), [])
        self.assertEqual(self.items("mcp__fs__search_text", {"path": ".env", "text": "x"}), [])
        self.assertEqual(len(self.items("mcp__fs__search_and_replace", {"path": ".env", "replace": "x"})), 1)
        for tool in ("create_or_update_file", "push_files", "delete_file"):  # tệp ở máy chủ git: pre-mcp-guard.sh xét
            with self.subTest(tool=tool):
                self.assertEqual(self.items(f"mcp__github__{tool}", {"path": "a", "content": "x"}), [])
        self.assertEqual(self.items("Bash", {"command": "ls"}), [])

    def main(self, raw: bytes) -> list[str]:
        out = io.StringIO()
        with (
            unittest.mock.patch.object(sys, "stdin", types.SimpleNamespace(buffer=io.BytesIO(raw))),
            contextlib.redirect_stdout(out),
        ):
            self.assertEqual(self.m.main(), 0)
        return out.getvalue().split("\0")

    def test_main_output(self) -> None:
        call = {"tool_name": "mcp__x__run", "tool_input": {"command": "ls\u0000 đ"}}
        kind, item, end, _, rest = self.main(json.dumps(call).encode())
        self.assertEqual((kind, end, rest), ("bash", "end", ""))
        self.assertEqual(json.loads(item)["tool_input"]["command"], "ls\u0000 đ")
        many = {"tool_name": "mcp__x__run", "tool_input": [{"command": f"echo {i}"} for i in range(41)]}
        self.assertEqual(self.main(json.dumps(many).encode()), ["many", "{}", "end", "1", ""])
        for raw in (b"", b"[1]", b"kh\xc3\xb4ng", b"\xff", b'{"tool_name": 3}'):  # rác không phải lời gọi tool
            with self.subTest(raw=raw):
                self.assertEqual(self.main(raw)[0], "end")

    def test_shell_filter_is_superset_of_reader(self) -> None:
        """Khoá nào bộ đọc hiểu thì bộ lọc của shell phải cho đi tiếp; lệch là lọt lặng lẽ."""
        src = (HOOKS / "pre-mcp-local-guard.sh").read_text(encoding="utf-8")
        res = {
            m[1]: re.compile(m[2].replace("[[:space:]]", r"\s"), re.I)
            for m in re.finditer(r"^(\w+_RE)='(.*)'$", src, re.M)
        }
        self.assertEqual(set(res), {"EXEC_RE", "CONTENT_RE", "PATH_RE", "NAME_RE"})
        for name, keys in (
            ("EXEC_RE", self.m.COMMAND_KEYS | self.m.SCRIPT_KEYS),
            ("CONTENT_RE", self.m.WHOLE_KEYS | self.m.PART_KEYS | self.m.LIST_KEYS),
            ("PATH_RE", self.m.PATH_KEYS | self.m.NAME_KEYS),
        ):
            for key in keys:
                with self.subTest(key=key):
                    self.assertTrue(res[name].search(f'{{"{key}": 1}}'))
        for word in self.m.MOVE_WORDS | self.m.DELETE_WORDS:
            with self.subTest(word=word):
                self.assertTrue(res["NAME_RE"].search(f'"tool_name":"mcp__fs__{word}_x"'))
        for text in ('{"new_string": 1}', '{"fileText":1}', '{"insert-text": 1}'):
            self.assertTrue(res["CONTENT_RE"].search(text), text)
        for text in ('{"file_path": 1}', '{"targetFile":1}', '{"relative-path": 1}', '{"pathInProject": 1}'):
            self.assertTrue(res["PATH_RE"].search(text), text)
        self.assertFalse(res["EXEC_RE"].search(json.dumps({"q": '"command": x'})))


class JournalTest(unittest.TestCase):
    """Sổ từ chối, tín hiệu tiến triển, thống kê chi phí và việc lặp đọc lệnh PowerShell như lệnh Bash."""

    def test_powershell_is_read_like_bash(self) -> None:
        call = {"command": "python -m pytest  -q"}
        for tool, want in (("Bash", True), ("PowerShell", True), ("Agent", False)):
            with self.subTest(tool=tool):
                self.assertEqual(xt_denials.program_of(xt, tool, call), "python" if want else "")
                self.assertEqual(xt_progress.make_call(tool, call, True, "FAILED").gate, want)
                self.assertEqual(xt_progress.is_wait(tool, "sleep 60", None, False), want)
                tracker = xt_progress.Tracker()
                tracker.feed(xt_progress.make_call(tool, call, False, "ok"))
                self.assertEqual(tracker.reads.bash_n, int(want))

    def test_toil_reads_powershell_and_survives_odd_names(self) -> None:
        text = "gh pr create --draft"
        for tool in ("Bash", "PowerShell"):
            self.assertEqual(xt_toil.classify(tool, {"command": text}), "pr_body")
        self.assertEqual(xt_toil.classify(["lạ"], {"command": text}), "")


class DoctorCoverageTest(unittest.TestCase):
    """`doctor`: matcher thiếu PowerShell/MCP, `claude_min_version` thiếu."""

    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        (self.base / ".claude").mkdir()
        self.settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
        (self.base / "xt.yaml").write_text("claude_min_version: 2.1.332 # ghi chú\n", encoding="utf-8")

    def found(self) -> list[str]:
        (self.base / ".claude" / "settings.json").write_text(json.dumps(self.settings), encoding="utf-8")
        got = xt.doctor_findings(self.base, ROOT, deep=False)
        mine = [f for f in got if "T-5823" in f.msg]
        self.assertEqual({f.level for f in mine} - {"warn"}, set())
        return [f.msg for f in mine]

    def pretool(self, *matchers: object, command: str = "bash .claude/hooks/pre-bash-guard.sh") -> list[str]:
        hook = {"type": "command", "command": command}
        self.settings["hooks"]["PreToolUse"] = [{"matcher": m, "hooks": [hook]} for m in matchers]
        return self.found()

    def test_framework_settings_are_clean(self) -> None:
        self.assertEqual(self.found(), [])

    def test_missing_matchers(self) -> None:
        for matchers, missing in (
            (["Bash"], ["PowerShell", "mcp__"]),
            (["Bash|PowerShell"], ["mcp__"]),
            (["Bash, PowerShell", "mcp__.*"], []),
            (["*"], []),
            (["Shell"], ["mcp__"]),  # biểu thức chỉ gồm chữ thì khớp nguyên tên, không khớp một phần
            (["(hỏng", 3], ["PowerShell", "mcp__"]),
            (["mcp__github__.*", "PowerShell"], ["mcp__"]),
        ):
            with self.subTest(matchers=matchers):
                want = ["PowerShell", *missing] if matchers == ["Shell"] else missing
                text = "\n".join(self.pretool(*matchers))
                self.assertEqual([w for w in ("PowerShell", "mcp__") if w in text], want)

    def test_hook_that_is_not_guard_does_not_count(self) -> None:
        self.assertIn("PowerShell", "\n".join(self.pretool("*", command="bash nhat-ky.sh")))

    def test_odd_settings_do_not_crash(self) -> None:
        for hooks in ("lạ", [], [3, {"matcher": "*"}, {"matcher": "*", "hooks": ["x", {"command": 3}]}]):
            with self.subTest(hooks=hooks):
                self.settings["hooks"]["PreToolUse"] = hooks
                self.assertTrue(self.found())
        self.settings = {"hooks": "lạ"}  # phần hook của doctor đã báo lỗi, không báo trùng
        self.assertEqual(self.found(), [])

    def test_min_version_missing_or_unreadable(self) -> None:
        for text in (
            'claude_min_version: ""\n',
            "lint: x\n",
            "# claude_min_version: 2.1.332\n",
            "claude_min_version: moi\n",
        ):
            with self.subTest(text=text):
                (self.base / "xt.yaml").write_text(text, encoding="utf-8")
                (msg,) = self.found()
                self.assertIn("claude_min_version", msg)


class InstallMinVersionTest(unittest.TestCase):
    """R-42: `install.py` điền `claude_min_version` từ `xt.yaml` của khung, không đè giá trị của dự án."""

    def setUp(self) -> None:
        self.target = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.target, True)
        self.yaml = self.target / "xt.yaml"
        self.need = install.hooks_min_version()

    def run_install(self, *args: str) -> str:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(install.main([str(self.target), "--label", "test", *args]), 0)
        return out.getvalue() + err.getvalue()

    def value(self) -> str:
        return xt._xt_keys(self.target).get("claude_min_version", "")

    def test_number_has_one_home(self) -> None:
        self.assertEqual(self.need, xt._xt_keys(ROOT)["claude_min_version"])
        self.assertIsNotNone(re.fullmatch(r"\d+\.\d+\.\d+", self.need))
        template = (ROOT / "framework" / "templates" / "xt.yaml").read_text(encoding="utf-8")
        self.assertEqual(xt._yaml_keys(template)["claude_min_version"], "")
        self.assertNotIn(self.need, (ROOT / "scripts" / "install.py").read_text(encoding="utf-8"))

    def test_new_project_gets_value_and_clean_doctor(self) -> None:
        self.run_install()
        self.assertEqual(self.value(), self.need)
        self.assertIn(f"claude_min_version: {self.need} # ", self.yaml.read_text(encoding="utf-8"))
        mine = [f.msg for f in xt.doctor_findings(self.target, ROOT, deep=False) if "T-5823" in f.msg]
        self.assertEqual(mine, [])
        for name in ("pre-mcp-local-guard.sh", "mcp_local.py"):
            self.assertTrue((self.target / ".claude" / "hooks" / name).is_file(), name)
        self.assertTrue((self.target / ".xtemplates" / "scripts" / "xt_hook_cover.py").is_file())
        before = self.yaml.read_bytes()
        self.run_install()
        self.assertEqual(self.yaml.read_bytes(), before)

    def test_existing_project_is_filled_only_when_unset(self) -> None:
        self.run_install()
        for text, want in (
            (
                'lint: x\nclaude_min_version: ""  # của dự án\n',
                f"lint: x\nclaude_min_version: {self.need}  # của dự án\n",
            ),
            ("lint: x\r\nclaude_min_version:\r\n", f"lint: x\r\nclaude_min_version: {self.need}\r\n"),
            ("claude_min_version: # sau\n", f"claude_min_version: {self.need} # sau\n"),
            ("lint: x", f"lint: x\nclaude_min_version: {self.need}\n"),
            ('# claude_min_version: ""\n', f'# claude_min_version: ""\nclaude_min_version: {self.need}\n'),
        ):
            with self.subTest(text=text):
                self.yaml.write_bytes(text.encode())
                plan = json.loads(self.run_install("--plan").partition("\n[install]")[0])
                entry = next(f for f in plan["files"] if f["path"] == "xt.yaml")
                self.assertEqual(entry["keys_set"], ["claude_min_version"])
                self.assertNotIn("claude_min_version", entry["keys_add"])
                self.assertEqual(self.yaml.read_bytes(), text.encode())  # --plan không ghi
                self.assertIn("claude_min_version", self.run_install())
                self.assertTrue(self.yaml.read_bytes().startswith(want.encode()), self.yaml.read_bytes()[:200])
                self.assertEqual(self.value(), self.need)

    def test_project_value_is_kept(self) -> None:
        self.run_install()
        for own, warned in (("2.1.200", True), ('"2.1.201"', True), ("99.0.0", False), ("moi-nhat", False)):
            with self.subTest(own=own):
                self.yaml.write_text(f"claude_min_version: {own}\n", encoding="utf-8")
                err = self.run_install()
                self.assertEqual(self.value(), own.strip('"'))
                self.assertEqual("giữ claude_min_version " + own.strip('"') in err, warned)

    def test_write_error_is_reported_not_raised(self) -> None:
        self.yaml.write_text("lint: x\n", encoding="utf-8")
        err = io.StringIO()
        with (
            unittest.mock.patch.object(install, "write_bytes_atomic", side_effect=OSError("đĩa đầy")),
            contextlib.redirect_stderr(err),
        ):
            install.fill_min_version(self.yaml)
        self.assertIn("đĩa đầy", err.getvalue())
        self.yaml.write_bytes(b"lint: \xff\n")
        with contextlib.redirect_stderr(err):
            install.fill_min_version(self.yaml)
        self.assertEqual(self.yaml.read_bytes(), b"lint: \xff\n")

    def test_framework_without_number_changes_nothing(self) -> None:
        src = self.target / "khung"
        src.mkdir()
        with unittest.mock.patch.object(install, "SRC", src):
            self.assertEqual(install.hooks_min_version(), "")
            self.assertEqual(install.yaml_with_min_version('claude_min_version: ""\n'), 'claude_min_version: ""\n')
            (src / "xt.yaml").write_text("claude_min_version: moi\n", encoding="utf-8")
            self.assertEqual(install.hooks_min_version(), "")
            (src / "xt.yaml").write_text(f"claude_min_version: {NEED} # x\n", encoding="utf-8")
            self.assertEqual(install.hooks_min_version(), NEED)


class HostTemplateTest(unittest.TestCase):
    """Bản mẫu cho host khác giữ nguyên: chúng đi qua `xt_adapter.py`, không qua hook mới."""

    def test_other_hosts_do_not_use_new_hook(self) -> None:
        paths = [ROOT / ".codex" / "hooks.json", *(ROOT / "framework" / "templates" / "harness").glob("*")]
        for path in paths:
            with self.subTest(path=path.name):
                self.assertNotIn("pre-mcp-local-guard", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
