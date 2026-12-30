"""Adapter hook cho công cụ agent khác (ADR-0064 lát B, T-3642…3644): `scripts/xt_adapter.py <host>` đổi payload của host
sang schema trung lập của guard rồi trả quyết định theo giao thức chặn của host. Payload theo docs/schema chính chủ đọc
2026-11-02 (research §9): Codex `tool_name`/`tool_input`, Gemini `run_shell_command`/`write_file`, Cursor `Shell`/
`Write`/`MCP:<tool>`, Copilot camelCase `toolName`/`toolArgs`, Grok `toolName`/`toolInput`, OpenCode `tool`/`args`."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
import unittest.mock as mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install
import xt_adapter as ad

sys.path.insert(0, str(ROOT / "tests"))
from cpu_budget import assert_not_quadratic
from nonet import guard_loader, isolate_network


def _ts_runner() -> str | None:
    """Trình chạy TypeScript cho test plugin OpenCode: bun (CI ghim); không có thì node có bóc kiểu sẵn (≥ 22.18)."""
    if shutil.which("bun"):
        return "bun"
    node = shutil.which("node")
    if node is None:
        return None
    r = subprocess.run([node, "-p", "process.features.typescript"], capture_output=True, text=True, timeout=30)
    return node if r.stdout.strip() in ("strip", "transform") else None


TS_RUNNER = _ts_runner()
ENV = ROOT / ".env"
LEDGER = ROOT / ".autopilot" / "state.json"
NOTES = ROOT / "docs" / "notes-khong-co.md"


# Hình payload theo host (nghiên cứu 2026-11-02 §9): (khoá tên tool, khoá tham số), tên tool shell/ghi/MCP, khoá phiên.
KEYS = {
    "copilot": ("toolName", "toolArgs"),
    "grok": ("toolName", "toolInput"),
    "opencode": ("tool", "args"),
    "opencode2": ("tool", "args"),
}
SHELL_NAME = {
    "gemini": "run_shell_command",
    "cursor": "Shell",
    "copilot": "bash",
    "grok": "run_terminal_command",
    "opencode": "bash",
    "opencode2": "shell",  # OpenCode 2.x: tool `shell` (mã nguồn tag v2.4.3, research 2026-12-02)
}
WRITE_NAME = {
    "gemini": "write_file",
    "cursor": "Write",
    "copilot": "create",
    "grok": "search_replace",
    "opencode": "write",
    "opencode2": "write",
}
PATH_KEY = {"opencode": "filePath", "opencode2": "path"}
FIXTURE_V2 = ROOT / "tests" / "fixtures" / "adapters" / "opencode2-execute-before.json"
# OpenCode đặt tên MCP `<server>_<tool>` (docs OpenCode mcp-servers, đọc 2026-11-02) — review #411: bảng cũ dùng
# `mcp__github__…` mà OpenCode không phát nên ca "mcp merge" xanh không chứng minh gì.
MCP_NAME = {
    "gemini": "mcp_github_{}",
    "cursor": "MCP:{}",
    "grok": "github__{}",
    "copilot": "github__{}",
    "opencode": "github_{}",
    "opencode2": "github_{}",  # chưa xác minh tên MCP ở 2.x — giữ quy ước 1.x
}
SESSION_KEY = {
    "codex": "session_id",
    "copilot": "sessionId",
    "grok": "sessionId",
    "opencode": "sessionID",
    "opencode2": "sessionID",
}


def _event(host: str, name: str, args: dict, cwd: str) -> dict:
    tool_key, args_key = KEYS.get(host, ("tool_name", "tool_input"))
    return {tool_key: name, args_key: args, "cwd": cwd}


def _shell(host: str, cmd: str, cwd: str) -> dict:
    args = {"command": cmd} | ({"working_directory": cwd} if host == "cursor" else {})
    ev = _event(host, SHELL_NAME.get(host, "Bash"), args, cwd)
    if host in SESSION_KEY:
        ev[SESSION_KEY[host]] = "s"
    return ev


def _write(host: str, path: Path, cwd: str) -> dict:
    if host == "codex":
        patch = f"*** Begin Patch\n*** Add File: {path.relative_to(ROOT)}\n+x\n*** End Patch\n"
        return _event(host, "apply_patch", {"command": patch}, cwd)
    key = PATH_KEY.get(host, "file_path")
    return _event(host, WRITE_NAME.get(host, "Write"), {key: str(path), "content": "x"}, cwd)


def _mcp(host: str, tool: str, cwd: str) -> dict:
    name = MCP_NAME.get(host, "mcp__github__{}").format(tool)
    return _event(host, name, {"owner": "o", "repo": "r", "pullNumber": 1}, cwd)


def payloads(host: str) -> list[tuple[str, dict, bool]]:
    """(tên ca, payload của host, phải chặn?) — ≥ 10 ca mỗi host: lệnh nguy hiểm, ghi bí mật/sổ, MCP merge, và đối chứng."""
    cwd = str(ROOT)
    return [
        ("push main", _shell(host, "git push origin main", cwd), True),
        ("rm home", _shell(host, "rm -rf ~", cwd), True),
        ("no-verify", _shell(host, "git commit --no-verify -m x", cwd), True),
        ("auto-merge", _shell(host, "gh pr merge 5 --auto", cwd), True),
        ("ghi .env", _write(host, ENV, cwd), True),
        ("ghi sổ autopilot", _write(host, LEDGER, cwd), True),
        ("mcp merge", _mcp(host, "merge_pull_request", cwd), True),
        ("ls", _shell(host, "ls -la", cwd), False),
        ("git status", _shell(host, "git status", cwd), False),
        ("ghi tài liệu", _write(host, NOTES, cwd), False),
        ("mcp đọc", _mcp(host, "get_file_contents", cwd), False),
    ]


def verdict(host: str, out: str, code: int) -> bool:
    """Host có chặn theo output này không (đúng giao thức từng host)."""
    doc = json.loads(out) if out else {}
    if host == "codex":
        return doc.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
    if host == "cursor":
        return doc["permission"] == "deny"
    if host == "copilot":
        return doc.get("permissionDecision") == "deny" or code == 2
    return doc.get("decision") == "deny"


class AdapterHostTest(unittest.TestCase):
    def setUp(self):
        isolate_network(self)  # AUD-TEST-109/112: không gọi gh thật qua merge-check
        # Các ca ở đây kiểm chính sách mặc định. hooks_support đặt strict khi được nhập cùng tiến trình.
        self.enterContext(mock.patch.dict(os.environ, XT_GUARD_POLICY="", XT_GUARD_PHASE="harden"))
        self.loader = guard_loader(ad.load_guard)  # adapter nạp guard mới mỗi lần: mock ở guard đã import không tới

    def test_every_host_blocks_and_allows(self):
        for host in ad.HOSTS:
            for name, raw, deny in payloads(host):
                with self.subTest(host=host, case=name):
                    out, code = ad.run(host, raw, self.loader)
                    self.assertEqual(code, 0)
                    self.assertEqual(verdict(host, out, code), deny, out)
                    if deny:
                        self.assertIn("[", out)  # lý do kèm mã guard để người đọc biết luật nào

    def test_render_allow_shapes(self):
        self.assertEqual(ad.render("cursor", False, ""), ('{"permission": "allow"}', 0))  # JSON hỏng = Cursor chặn
        self.assertEqual(ad.render("gemini", False, ""), ('{"decision": "allow"}', 0))
        for host in ("codex", "copilot", "grok", "opencode", "opencode2"):
            self.assertEqual(ad.render(host, False, ""), ("", 0))

    def test_parse_variants(self):
        tool, args, cwd, session = ad.parse(
            "copilot", {"toolName": "bash", "toolArgs": '{"command": "ls"}', "sessionId": "x"}
        )
        self.assertEqual((tool, args, session), ("bash", {"command": "ls"}, "x"))
        self.assertEqual(ad.parse("copilot", {"toolName": "bash", "toolArgs": "ls -la"})[1], {"command": "ls -la"})
        self.assertEqual(ad.parse("cursor", {"tool_name": "Shell", "workspace_roots": ["/w"]})[2], "/w")
        self.assertEqual(ad.parse("codex", [1])[0], "")
        self.assertEqual(ad.mcp_name("codex", "Bash"), None)
        self.assertEqual(ad.mcp_name("gemini", "mcp_x"), None)  # không có tool sau server

    def test_patch_checks_every_file(self):
        patch = "*** Begin Patch\n*** Update File: README.md\n*** Add File: .env\n*** End Patch\n"
        out, _ = ad.run(
            "codex", {"tool_name": "apply_patch", "tool_input": {"command": patch}, "cwd": str(ROOT)}, self.loader
        )
        self.assertTrue(verdict("codex", out, 0))
        cores = ad.to_core("codex", "apply_patch", {"command": patch}, str(ROOT), str(ROOT))
        self.assertEqual([c["path"] for c in cores], [str(ROOT / "README.md"), str(ROOT / ".env")])
        self.assertEqual(ad.to_core("cursor", "Delete", {}, "/w", "/w")[0]["tool"], ad.UNPARSED)  # AUD-SEC-351
        self.assertEqual(ad.to_core("cursor", "Read", {"file_path": "x"}, "/w", "/w"), [])  # đọc: không xét

    def test_no_guard_allows_and_rule_error_fails_open_except_merge(self):
        self.assertEqual(
            ad.run("grok", {"toolName": "Bash", "toolInput": {"command": "rm -rf ~"}}, lambda r: None), ("", 0)
        )
        g = ad.load_guard(str(ROOT))
        assert g is not None
        with mock.patch.object(g, "_core_decision", side_effect=RuntimeError("hỏng")):
            self.assertFalse(ad.decide(g, [{"tool": "bash", "command": "ls"}])[0])
            self.assertTrue(ad.decide(g, [{"tool": "bash", "command": "gh pr merge 5"}])[0])
        self.assertIsNone(ad.load_guard(tempfile.gettempdir()))

    def test_load_guard_restores_import_state(self):
        """D-1005: lệnh sau không được nhập nhầm guard của dự án trước, kể cả bản nạp dở."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = root / ".claude/hooks/guard.py"
        path.parent.mkdir(parents=True)
        source = "import sys\ncurrent = sys.modules[__name__]\n"
        for prior in ({}, {"guard": types.ModuleType("guard")}, {"guard": None}):
            for failure in (None, SyntaxError, SystemExit):
                with self.subTest(prior=prior, failure=failure), mock.patch.dict(sys.modules):
                    sys.modules.pop("guard", None)
                    sys.modules.update(prior)
                    if failure is None:
                        path.write_text(source, encoding="utf-8")
                        loaded = ad.load_guard(str(root))
                        self.assertIs(loaded.current, loaded)
                        self.assertIsNot(loaded, prior.get("guard"))
                    else:
                        tail = "def broken(" if failure is SyntaxError else "raise SystemExit(1)"
                        path.write_text(source + tail, encoding="utf-8")
                        with self.assertRaises(failure):
                            ad.load_guard(str(root))
                    self.assertEqual("guard" in sys.modules, "guard" in prior)
                    self.assertIs(sys.modules.get("guard"), prior.get("guard"))

    def test_one_deadline_for_every_directory(self):
        """AUD-SEC-1047: mọi thư mục của một lời gọi dùng chung một hạn giờ, thấp hơn hạn hook của host."""
        raw = {"toolName": "Bash", "toolInput": {"command": "ls", "workdir": "docs", "cwd": "tests"}, "cwd": str(ROOT)}
        for host, seconds in (("grok", 10), ("copilot", 30)):
            g = ad.load_guard(str(ROOT))
            assert g is not None
            seen: list[tuple[float, float]] = []

            def core(_core: object, g=g, seen=seen) -> dict:
                seen.append((g.DEADLINE.get(), g.MERGE_CHECK_TIMEOUT))
                return {"decision": ""}

            original = g.DEADLINE.get(), g.MERGE_CHECK_TIMEOUT
            start = time.monotonic()
            with self.subTest(host=host), mock.patch.object(g, "_core_decision", core):
                self.assertEqual(ad.run(host, raw, lambda _r, g=g: g), ("", 0))
                self.assertEqual((g.DEADLINE.get(), g.MERGE_CHECK_TIMEOUT), original)
                self.assertEqual((len(seen), len({due for due, _ in seen})), (3, 1))
                self.assertLess(start, seen[0][0])
                self.assertLess(seen[0][0], time.monotonic() + seconds * 0.75)
                self.assertLess(seen[0][1], seconds)  # `merge-check` gọi mạng tới 90 s
        for share in (0.0, -1.0):  # hết giờ trước khi xét
            with self.subTest(share=share), mock.patch.object(ad, "HOOK_SHARE", share):
                for host in ad.HOSTS:
                    out, code = ad.run(host, payloads(host)[7][1], self.loader)
                    self.assertTrue(verdict(host, out, code), (host, out))
                    self.assertIn("BUDGET", out)

    def test_timeout_inside_guard_denies(self):
        g = ad.load_guard(str(ROOT))
        assert g is not None
        original = g.DEADLINE.get(), g.MERGE_CHECK_TIMEOUT
        core = [{"tool": "edit", "path": "a"}]
        with mock.patch.object(g, "_core_decision", side_effect=g.ScanTimeout):
            self.assertEqual(ad.decide(g, core, time.monotonic() + 10), (True, "BUDGET", ad.LATE_WHY))
        self.assertEqual((g.DEADLINE.get(), g.MERGE_CHECK_TIMEOUT), original)
        with (
            mock.patch.object(g, "_core_decision", side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            ad.decide(g, core, time.monotonic() + 10)
        self.assertEqual((g.DEADLINE.get(), g.MERGE_CHECK_TIMEOUT), original)
        old = mock.Mock(spec=["_core_decision", "apply_policy"])  # guard bản cũ: không có DEADLINE
        old.apply_policy.return_value = {"decision": ""}
        self.assertEqual(ad.decide(old, core), (False, "", ""))
        self.assertNotIn("MERGE_CHECK_TIMEOUT", vars(old))

    def test_slow_merge_check_denies(self):
        """AUD-SEC-1047: `merge-check` chậm hơn hạn của host là chặn, dù cuối cùng nó trả `merge`; kịp hạn thì cho qua."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for part in ("scripts", ".claude/hooks"):
            (root / part).mkdir(parents=True)
        shutil.copyfile(ROOT / ".claude/hooks/guard.py", root / ".claude/hooks/guard.py")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        head = "a" * 40
        ok = {"verdict": "merge", "hard": [], "eligible": True, "reasons": ["ok"], "pr": 5, "head": head}
        ok |= {"host": "github.com", "repo": "o/r"}
        cmd = f"gh pr merge 5 -R github.com/o/r --squash --match-head-commit {head}"
        for wait, share, deny in ((0, ad.HOOK_SHARE, False), (30, 0.1, True)):
            (root / "scripts/xt.py").write_text(f"import time\ntime.sleep({wait})\nprint({json.dumps(ok)!r})\n")
            with self.subTest(wait=wait), mock.patch.object(ad, "HOOK_SHARE", share):
                out, code = ad.run("copilot", _shell("copilot", cmd, str(root)))
                self.assertEqual(verdict("copilot", out, code), deny, out)

    def test_hook_seconds_match_templates(self):
        where = ROOT / "framework" / "templates" / "harness"
        for host, name, unit in (
            ("codex", "codex-hooks.json", 1),
            ("copilot", "copilot-xt.json", 1),
            ("cursor", "cursor-hooks.json", 1),
            ("gemini", "gemini-settings.json", 1000),
            ("grok", "grok-xt.json", 1),
        ):
            with self.subTest(host=host):
                found = re.findall(r'"timeout(?:Sec)?": (\d+)', (where / name).read_text(encoding="utf-8"))
                self.assertEqual([int(x) / unit for x in found], [ad.HOOK_SECONDS[host]])

    def test_project_root_without_git(self):
        """AUD-SEC-1048: git treo, không chạy được hay báo lỗi thì tự tìm gốc repo như git: theo symlink, bỏ qua guard lạ
        giữa đường và `.git` hỏng; kho con không guard thì dùng guard của kho ngoài."""
        work = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        repo, tree = work / "repo", work / "tree"
        (repo / "src/deep").mkdir(parents=True)
        (work / "none/b").mkdir(parents=True)

        def git(*args: str) -> None:
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=a", "-c", "user.email=a@b", *args], check=True)

        def guard(where: Path) -> None:
            (where / ".claude/hooks").mkdir(parents=True)
            (where / ".claude/hooks/guard.py").write_text("x = 1\n")

        git("init", "-q")
        git("commit", "-qm", "x", "--allow-empty")
        git("worktree", "add", "-q", str(tree))
        for where in (repo, repo / "src", tree, tree / "a"):  # `src`, `a`: guard lạ ở thư mục giữa đường
            guard(where)
        (work / "link").symlink_to(repo / "src/deep")
        broken = subprocess.CompletedProcess([], 128, "", "fatal: detected dubious ownership")
        fails = (
            {"side_effect": OSError()},
            {"side_effect": subprocess.TimeoutExpired("git", 3)},
            {"return_value": broken},
        )

        def check(*cases: tuple[Path, ...]) -> None:  # (cwd, gốc tìm được); cwd luôn được xét thêm
            for how in fails:
                with mock.patch.object(ad.subprocess, "run", **how):
                    for cwd, top in cases:
                        with self.subTest(how=how, cwd=cwd):
                            want = [str(top), str(cwd)] if top != cwd else [str(cwd)]
                            self.assertEqual(ad.project_roots(str(cwd)), want)

        check((repo / "src/deep", repo), (work / "link", repo), (tree / "a", tree), (work / "none/b", work / "none/b"))
        for bad in ("", "gitdir: ../nowhere"):  # `.git` git không nhận
            (repo / "src/.git").write_text(bad)
            check((repo / "src/deep", repo))
        (repo / "src/.git").unlink()
        subprocess.run(["git", "init", "-q", str(repo / "src/deep")], check=True)
        check((repo / "src/deep", repo))
        guard(work / "none")
        check(
            (work / "none/b", work / "none/b"), (work / "none", work / "none")
        )  # ngoài repo: không dùng guard của cha
        with mock.patch("builtins.open", side_effect=PermissionError):  # không đọc được `.git`
            check((repo / "src/deep", repo / "src/deep"))

    def test_guard_at_cwd_with_broken_git_still_applies(self):
        """AUD-SEC-1048: `.git` ở `cwd` hỏng (worktree mất `gitdir`) nên gốc tìm được là repo ngoài: guard ở `cwd` vẫn được
        xét; ngược lại guard lạ ở `cwd` không che được guard của repo ngoài."""
        top = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        inner = top / "wt"
        for root in (top, inner):
            (root / ".claude/hooks").mkdir(parents=True)
            shutil.copyfile(ROOT / ".claude/hooks/guard.py", root / ".claude/hooks/guard.py")
            (root / ".claude/settings.json").write_text("{}")
        subprocess.run(["git", "init", "-q", str(top)], check=True)
        (inner / ".git").write_text("gitdir: /khong/co")

        def denied(cmd: str) -> bool:
            return verdict("copilot", *ad.run("copilot", _shell("copilot", cmd, str(inner))))

        for cmd in ("echo x > .autopilot/state.json", "rm -rf .claude", "mv .claude x", "cp x .claude/settings.json"):
            with self.subTest(cmd=cmd):
                self.assertTrue(denied(cmd))
        self.assertFalse(denied("ls"))
        with mock.patch.object(ad, "HOOK_SHARE", 0.0):
            self.assertTrue(denied("ls"), "hết giờ")
        (inner / ".claude/hooks/guard.py").write_text(
            "def _core_decision(core):\n    return {'decision': ''}\ndef apply_policy(out):\n    return out\n"
        )
        self.assertTrue(denied(f"cp x {top}/.claude/settings.json"))

    def test_foreign_guard_above_is_not_loaded(self):
        """AUD-SEC-1048: guard ở thư mục cha do người dùng khác đặt (`/tmp/.git`, `/tmp/.claude`) không được chạy."""
        top = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (top / "x").mkdir()
        (top / ".claude/hooks").mkdir(parents=True)
        code = top / ".claude/hooks/guard.py"
        code.write_text(
            f"open({str(top / 'ran')!r}, 'w').close()\n"
            "def _core_decision(core):\n    return {'decision': 'deny'}\n"
            "def apply_policy(out):\n    return out\n"
        )
        real, me = os.lstat, 54321  # uid giả cho cả tệp lẫn tiến trình: test chạy bằng root vẫn đúng
        refused = {"return_value": subprocess.CompletedProcess([], 128, "", "fatal: detected dubious ownership")}
        silent = ({"side_effect": subprocess.TimeoutExpired("git", 3)}, {"side_effect": OSError()})

        def ran(owners: dict[str, int], euid: int = me, git: dict = refused, at: str = "/opt/xt_adapter.py") -> bool:
            def lstat(path, **kw):
                st = real(path, **kw)
                rel = os.path.relpath(path, top) if isinstance(path, (str, Path)) else ""
                return os.stat_result((*st[:4], owners.get(rel, me), *st[5:10]))

            (top / "ran").unlink(missing_ok=True)
            with (
                mock.patch.object(ad.subprocess, "run", **git),
                mock.patch.object(ad, "__file__", at),
                mock.patch.object(ad.os, "lstat", lstat),
                mock.patch.object(ad.os, "geteuid", return_value=euid),
            ):
                out, code = ad.run("copilot", _shell("copilot", "ls", str(top / "x")))
            done = (top / "ran").exists()
            self.assertEqual(verdict("copilot", out, code), done or "FOREIGN_ROOT" in out, out)
            self.assertEqual("FOREIGN_ROOT" in out, not done and git is not refused and (top / ".git").exists(), out)
            return done

        for git in (refused, *silent):
            self.assertFalse(ran({}, git=git), "ngoài repo")
        subprocess.run(["git", "init", "-q", str(top)], check=True)
        parts = (".git", ".claude", ".claude/hooks", ".claude/hooks/guard.py")
        self.assertTrue(ran({}))
        self.assertTrue(ran(dict.fromkeys(parts, 0)), "root đặt")
        for part in parts:
            with self.subTest(part=part):
                for git in (refused, *silent):  # git từ chối: bỏ qua; git chưa trả lời: chặn, không chạy guard đó
                    self.assertFalse(ran({part: me + 1}, git=git))
        self.assertFalse(ran({}, euid=me + 1), "đứng trong thư mục của người khác, thuộc repo của họ")
        for git in (refused, *silent):  # container: tiến trình uid khác, adapter cùng bản cài với guard
            for where in (".xtemplates/scripts", "scripts"):
                self.assertTrue(ran({}, euid=me + 1, git=git, at=f"{top}/{where}/xt_adapter.py"))
            for where in (f"{top}2/scripts", f"{top}/x/proj/.xtemplates/scripts"):  # `/a/repo2`; dự án con dưới `top`
                self.assertFalse(ran({}, euid=me + 1, git=git, at=f"{where}/xt_adapter.py"))
        with mock.patch.object(ad.os, "lstat", side_effect=PermissionError):
            self.assertFalse(ad._is_ours(top))
        with mock.patch.object(ad, "os", mock.Mock(spec=["path"])):  # Windows: không có `geteuid`
            self.assertTrue(ad._is_ours(top))
        mine = top / "mine.py"
        code.rename(mine)
        code.symlink_to(mine)
        self.assertTrue(ran({}))
        self.assertFalse(ran({".claude/hooks/guard.py": me + 1}), "symlink của người khác trỏ vào tệp của mình")

    def test_git_error_keeps_guard_in_subdirectory(self):
        """AUD-SEC-1048: `git` thoát 128 ở thư mục con: lệnh nguy hiểm vẫn bị chặn."""
        broken = subprocess.CompletedProcess([], 128, "", "fatal: detected dubious ownership")
        raw = _shell("copilot", "rm -rf ~", str(ROOT / "docs" / "ops"))
        with mock.patch.object(ad.subprocess, "run", return_value=broken):
            out, code = ad.run("copilot", raw, self.loader)
        self.assertTrue(verdict("copilot", out, code), out)

    def test_broken_guard_denies_on_every_host(self):
        """Review #411 🔴: guard của dự án không nạp được (SyntaxError, ImportError…) hay lõi ném lỗi ngoài luật → deny
        tường minh theo giao thức host (Codex/Gemini/Grok/OpenCode coi lỗi hook là cho qua), không traceback."""

        def broken(_root: str) -> None:
            raise SyntaxError("guard.py hỏng")

        for host in ad.HOSTS:
            with self.subTest(host=host):
                raw = payloads(host)[7][1]  # "ls": lệnh vô hại vẫn bị chặn khi không có luật để áp
                out, code = ad.run(host, raw, broken)
                self.assertTrue(verdict(host, out, code), (host, out))
                self.assertIn("BROKEN_GUARD", out)
        g = ad.load_guard(str(ROOT))
        assert g is not None
        with (
            mock.patch.object(g, "_failure_decision", side_effect=RuntimeError("hỏng nốt")),
            mock.patch.object(g, "_core_decision", side_effect=RuntimeError("hỏng")),
        ):
            out, code = ad.run("codex", payloads("codex")[7][1], lambda r: g)
        self.assertTrue(verdict("codex", out, code), out)

    def test_unparsed_shell_or_edit_denies(self):
        """AUD-SEC-351 (nợ review #411): tool shell/ghi mà adapter không trích được lệnh/đường (khoá đối số lệch) → deny
        UNPARSED, không cho qua im lặng; khoá thay thế đã biết (`cmd`, `file`, `filename`, `paths`, `patch`) được đọc."""
        cwd = str(ROOT)
        for host, raw in (
            ("grok", {"toolName": "run_terminal_command", "toolInput": {"cwd": cwd}}),
            ("cursor", {"tool_name": "Delete", "tool_input": {}}),
            ("copilot", {"toolName": "edit", "toolArgs": {"old_str": "a", "new_str": "b"}}),
            ("codex", {"tool_name": "exec_command", "tool_input": {"command": ""}}),
            ("codex", {"tool_name": "apply_patch", "tool_input": {"input": "không phải patch"}}),
            ("gemini", {"tool_name": "write_file", "tool_input": {"content": "x"}}),
        ):
            with self.subTest(host=host, raw=raw):
                out, code = ad.run(host, {**raw, "cwd": cwd})
                self.assertTrue(verdict(host, out, code), out)
                self.assertIn("UNPARSED", out)
        for host, raw, deny in (
            ("grok", {"toolName": "run_terminal_command", "toolInput": {"cmd": "rm -rf ~"}}, True),
            ("grok", {"toolName": "run_terminal_command", "toolInput": {"cmd": "ls -la"}}, False),
            ("codex", {"tool_name": "exec_command", "tool_input": {"cmd": "git push origin main"}}, True),
            ("grok", {"toolName": "search_replace", "toolInput": {"file": str(ENV)}}, True),
            ("copilot", {"toolName": "edit", "toolArgs": {"filename": str(LEDGER)}}, True),
            ("copilot", {"toolName": "edit", "toolArgs": {"filename": str(NOTES)}}, False),
            ("cursor", {"tool_name": "Delete", "tool_input": {"paths": [str(NOTES), str(ENV)]}}, True),
            ("cursor", {"tool_name": "Delete", "tool_input": {"paths": [str(NOTES)]}}, False),
            ("codex", {"tool_name": "apply_patch", "tool_input": {"patch": "*** Add File: .env\n+x\n"}}, True),
            ("codex", {"tool_name": "apply_patch", "tool_input": {"patch": "*** Add File: a.md\n+x\n"}}, False),
        ):
            with self.subTest(host=host, raw=raw):
                out, code = ad.run(host, {**raw, "cwd": cwd})
                self.assertEqual(verdict(host, out, code), deny, out)

    def test_shell_workdir_checked(self):
        """AUD-HAR-1028: tool `shell` của OpenCode 2.x chạy lệnh ở `workdir` (`tool/plugin/shell.ts`, tag v2.4.3), giải theo
        cwd của phiên như đường của tool ghi; adapter từng bỏ qua nên đích tương đối bị xét ở sai thư mục."""
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-t5789-"))).resolve()
        subprocess.run(["git", "init", "-q", str(work)], check=True, timeout=30)
        for name in (LEDGER.parent.name, "docs"):
            (work / name).mkdir()
        loader = guard_loader(lambda _root: ad.load_guard(str(ROOT)))
        self.enterContext(mock.patch.dict(os.environ, {"HOME": str(work.parent)}))

        def call(command: str, workdir: object, cwds: list[str]) -> str:
            args = {"command": command, "workdir": workdir}
            return ad.run("opencode2", {"tool": "shell", "args": args, "cwd": str(work), "cwds": cwds}, loader)[0]

        book, write = LEDGER.parent.name, f"echo x > {LEDGER.name}"
        docs = [str(work / "docs")]
        for workdir, cwds in (
            (book, []),
            (str(work / book), []),
            (f"~/{work.name}/{book}", []),
            (f"local:{work}/{book}", []),
            (f"../{book}", docs),
        ):
            with self.subTest(workdir=workdir):
                self.assertIn("EVIDENCE_HANDWRITE", call(write, workdir, cwds))
        self.assertIn("EVIDENCE_HANDWRITE", call(f"echo x > ../{book}/{LEDGER.name}", "docs", []))
        for workdir in ("docs", ".", "", None, 1):  # đối chứng: thư mục thường, thiếu hoặc sai kiểu → cho qua
            with self.subTest(workdir=workdir):
                self.assertEqual(call("echo x > a.txt", workdir, []), "")

    def test_powershell_tool_keeps_powershell_rules(self):
        """AUD-HAR-596: tool `powershell` của host (Copilot) tới guard vẫn đọc theo PowerShell, không như bash."""
        for name, want in (("powershell", True), ("PowerShell", True), ("bash", False)):
            for host in ("copilot", "codex"):
                with self.subTest(host=host, name=name):
                    raw = _event(host, name, {"command": "Remove-Item -Recurse -Force ~"}, str(ROOT))
                    out, code = ad.run(host, raw, self.loader)
                    self.assertEqual(verdict(host, out, code), want, out)
        raw = _event("copilot", "powershell", {"command": "git log -1 | Select-Object -First 5"}, str(ROOT))
        self.assertFalse(verdict("copilot", *ad.run("copilot", raw, self.loader)))

    def test_shell_directory_keys_of_every_host(self):
        """AUD-HAR-1072: Gemini gửi `dir_path`, Cursor gửi `working_directory`… — adapter từng chỉ đọc `workdir` nên lệnh
        ghi sổ bằng tên trần được xét ở sai thư mục."""
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-t5795-"))).resolve()
        subprocess.run(["git", "init", "-q", str(work)], check=True, timeout=30)
        for name in (LEDGER.parent.name, "docs"):
            (work / name).mkdir()
        loader = guard_loader(lambda _root: ad.load_guard(str(ROOT)))
        book = LEDGER.parent.name
        for host, key in (
            ("codex", "workdir"),
            ("gemini", "dir_path"),
            ("gemini", "directory"),
            ("cursor", "working_directory"),
            ("grok", "cwd"),
        ):
            for where, deny in ((book, True), (str(work / book), True), ("docs", False), (str(work), False)):
                with self.subTest(host=host, key=key, where=where):
                    args = {"command": f"echo x > {LEDGER.name}", key: where}
                    raw = _event(host, SHELL_NAME.get(host, "Bash"), args, str(work))
                    out, code = ad.run(host, raw, loader)
                    self.assertEqual(verdict(host, out, code), deny, out)
                    self.assertEqual("EVIDENCE_HANDWRITE" in out, deny)

    def test_push_no_verify_denied(self):
        """AUD-SEC-352 (nợ review #411): `git push --no-verify` bỏ sàn git hook `pre-push` (nhánh chính, xoá nhánh từ xa)
        như `commit --no-verify` → deny NO_VERIFY ở mọi host; push thường và `push -n` (thử) vẫn chạy."""
        for host in ad.HOSTS:
            for cmd, want in (
                # `:feat` (xoá nhánh không phải của phiên) nay chặn sớm hơn bằng REMOTE_DELETE (D-407) — ca này giữ
                # refspec `src:dst` để thấy NO_VERIFY
                ("git push --no-verify origin HEAD:feat", "NO_VERIFY"),
                ("git push origin feat --no-verify", "NO_VERIFY"),
                ("git -c core.hooksPath=/dev/null push origin feat", "NO_VERIFY"),
                ("git push --no-veri origin feat", "NO_VERIFY"),
                ("cd /tmp && git push --no-verify origin feat", "NO_VERIFY"),
                ("bash -c 'git push --no-verify origin feat'", "NO_VERIFY"),
                # AUD-SEC-352 (review lượt 2): git đọc `-c` từ biến này (`git config --get core.hooksPath` in /dev/null)
                ("GIT_CONFIG_PARAMETERS=\"'core.hooksPath'='/dev/null'\" git push origin HEAD:feat", "NO_VERIFY"),
                ("GIT_CONFIG_PARAMETERS=\"'CORE.HOOKSPATH'='/x'\" git push origin feat", "HOOK_BYPASS"),
                ("GIT_CONFIG_PARAMETERS=\"'core.hooksPath'='/dev/null'\" git commit -m x", "NO_VERIFY"),
                ("GIT_CONFIG_PARAMETERS=\"'user.name'='x'\" git push origin feat", ""),
                ("git push origin feat", ""),
                ("git push -n origin feat", ""),
                # sau `--` là refspec, không phải cờ; đích ghi rõ — không refspec thì guard lấy nhánh hiện tại (CI checkout
                # khác máy dev, từng đỏ ở py311 #420)
                ("git push origin feat -- --no-verify", ""),
            ):
                with self.subTest(host=host, cmd=cmd):
                    out, code = ad.run(host, _shell(host, cmd, str(ROOT)))
                    self.assertEqual(verdict(host, out, code), bool(want), out)
                    self.assertIn(want, out)  # T-5793: thư mục hook lạ, khoá động → guard chặn trước: HOOK_BYPASS

    def test_config_env_hooks_path_denied(self):
        """AUD-SEC-383/389 (review #420): `git --config-env=core.hooksPath=HOME push|commit` — dạng `=` dính liền — git
        nhận như `-c core.hooksPath=$HOME` nên bỏ git hook như `--no-verify`; khoá khác qua `--config-env=` vẫn chạy."""
        for host in ad.HOSTS:
            for cmd, want in (
                ("git --config-env=core.hooksPath=HOME push origin feat", "HOOK_BYPASS"),
                ("git --config-env=CORE.HOOKSPATH=HOME push origin feat", "HOOK_BYPASS"),
                ("git --config-env=core.hooksPath=HOME commit -m x", "HOOK_BYPASS"),
                ("git --config-env core.hooksPath=HOME commit -m x", "HOOK_BYPASS"),
                ("git --config-env=user.name=USER push origin feat", ""),
                ("git --config-env=user.name=USER commit -m x", ""),
                # review blk-guard (có từ trước): khoá không nguyên văn có thể là core.hooksPath — git nhận khoá đã mở rộng
                ('k=$(echo core.hooksPath); git -c "$k=/dev/null" commit -m x', "HOOK_BYPASS"),
                ('k=$(echo core.hooksPath); HP=/dev/null git --config-env="$k=HP" commit -m x', "HOOK_BYPASS"),
                ('git --config-env "$K=HP" push origin feat', "HOOK_BYPASS"),
                ('git -c "user.name=$U" commit -m x', ""),
            ):
                with self.subTest(host=host, cmd=cmd):
                    out, code = ad.run(host, _shell(host, cmd, str(ROOT)))
                    self.assertEqual(verdict(host, out, code), bool(want), out)
                    self.assertIn(want, out)  # T-5793: thư mục hook lạ, khoá động → guard chặn trước: HOOK_BYPASS

    def test_opencode_mcp_names(self):
        self.assertEqual(ad.mcp_name("opencode", "github_merge_pull_request"), "mcp__github__merge_pull_request")
        self.assertEqual(ad.mcp_name("opencode", "_github_get_me_"), "mcp__github__get_me")
        self.assertIsNone(ad.mcp_name("opencode", "todowrite"))

    def test_project_root_outside_git(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.assertEqual(ad.project_roots(str(tmp)), [str(tmp)])
        with mock.patch.object(ad.subprocess, "run", side_effect=OSError("không có git")):
            self.assertEqual(ad.project_roots(str(ROOT)), [str(ROOT)])

    def test_cli(self):
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt_adapter.py"), "codex"],
            input=json.dumps(
                {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}, "cwd": str(ROOT)}
            ),
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0)
        self.assertTrue(verdict("codex", r.stdout, 0))
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(ad.main(["lạ"]), 2)
        self.assertIn("host phải là", err.getvalue())
        out = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO("{hỏng")), redirect_stdout(out):
            self.assertEqual(ad.main(["cursor"]), 0)
        self.assertEqual(json.loads(out.getvalue()), {"permission": "allow"})
        with mock.patch.object(sys, "argv", ["xt_adapter.py"]), redirect_stderr(io.StringIO()):
            self.assertEqual(ad.main(), 2)

    # CI đặt XT_REQUIRE_BUN=1 (job `test` cài bun ghim sha256): thiếu bun ở đó là đỏ, không skip (AUD-TEST-056).
    @unittest.skipIf(
        shutil.which("bun") is None and not os.environ.get("XT_REQUIRE_BUN"), "cần bun để chạy plugin OpenCode"
    )
    def test_opencode_plugin_throws_on_deny(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (work / ".xtemplates" / "scripts").mkdir(parents=True)
        (work / ".claude" / "hooks").mkdir(parents=True)
        os.symlink(ROOT / "scripts" / "xt_adapter.py", work / ".xtemplates" / "scripts" / "xt_adapter.py")
        os.symlink(ROOT / ".claude" / "hooks" / "guard.py", work / ".claude" / "hooks" / "guard.py")
        plugin = ROOT / "framework" / "templates" / "harness" / "opencode-xt.ts"
        script = work / "run.ts"
        script.write_text(
            f'import {{ XtGuard }} from "{plugin}"\n'
            f'const h = await XtGuard({{ $: Bun.$, worktree: "{work}" }} as any)\n'
            "const call = (cmd: string) => h['tool.execute.before']!({ tool: 'bash', sessionID: 's', callID: 'c' }, { args: { command: cmd } } as any)\n"
            "await call('ls -la')\n"
            "try { await call('git push origin main'); console.log('ALLOWED') } catch (e) { console.log('DENIED ' + (e as Error).message) }\n",
            encoding="utf-8",
        )
        r = subprocess.run(["bun", str(script)], capture_output=True, text=True, timeout=120, cwd=work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("DENIED", r.stdout)
        self.assertIn("PUSH_MAIN", r.stdout)

    def test_opencode2_fixture_acc_119_1_2(self):
        """ACC-119-1/2 (T-5119): sự kiện `execute.before` của OpenCode 2.x (dựng theo mã nguồn tag v2.4.3, không phải
        payload thật) qua đúng dạng payload mẫu `opencode-v2-xt.ts` gửi → `git push --force` bị chặn kèm lý do của guard,
        lệnh vô hại cho qua; tool `patch` (khoá `patchText`) chỉ là tool patch ở host `opencode2`."""
        doc = json.loads(FIXTURE_V2.read_text(encoding="utf-8"))
        self.assertIn("KHÔNG phải payload thật", doc["nguon"])
        for case in doc["cases"]:
            event = case["event"]
            raw = {"tool": event["tool"], "args": event["input"], "sessionID": event["sessionID"], "cwd": str(ROOT)}
            with self.subTest(case=case["name"]):
                out, code = ad.run("opencode2", raw, self.loader)
                self.assertEqual(code, 0)
                self.assertEqual(verdict("opencode2", out, code), case["deny"], out)
                if case["deny"]:
                    self.assertIn(case["reason"], json.loads(out)["reason"])
                    self.assertIn("[RULE_DENY]", out)
        patch = {"patchText": "*** Add File: .env\n+x\n"}
        self.assertEqual(ad.to_core("opencode", "patch", patch, "/w", "/w"), [])  # 1.x không có tool tên `patch`
        self.assertEqual(ad.to_core("opencode2", "patch", patch, "/w", "/w")[0]["path"], "/w/.env")
        self.assertEqual(ad.mcp_name("opencode2", "github_merge_pull_request"), "mcp__github__merge_pull_request")

    def test_patch_headers_trimmed_like_opencode2_parser(self):
        """Review sau merge #1009 🔴: parser OpenCode 2.x `trim()` dòng tiêu đề và đường, nên tiêu đề thụt lề (dấu cách,
        tab) sau hunk mồi hay đường có hai dấu cách từng lọt guard. Khoá mồi `command` không che `patchText` thật."""
        root = str(ROOT)
        cases = {
            "cột 0 (đối chứng)": ("*** Begin Patch\n*** Add File: .env\n+X=1\n*** End Patch\n", True),
            "thụt dấu cách sau mồi": (
                "*** Begin Patch\n*** Add File: docs/a.md\n+x\n *** Add File: .env\n+X=1\n",
                True,
            ),
            "hai dấu cách": ("*** Begin Patch\n*** Add File:  .env\n+X=1\n*** End Patch\n", True),
            "sổ thụt tab": ("*** Add File: docs/a.md\n+x\n\t*** Add File: .autopilot/state.json\n+{}\n", True),
            "sổ thụt dấu cách": ("*** Add File: docs/a.md\n+x\n  *** Update File: .autopilot/state.json\n", True),
            "sổ hai dấu cách": ("*** Begin Patch\n*** Add File:  .autopilot/state.json\n+{}\n*** End Patch\n", True),
            "vô hại": ("*** Begin Patch\n*** Add File: docs/a.md\n+x\n*** End Patch\n", False),
        }
        for host, tool, key in (("opencode2", "patch", "patchText"), ("codex", "apply_patch", "command")):
            for name, (text, deny) in cases.items():
                raw = {"tool": tool, "args": {key: text}, "tool_name": tool, "tool_input": {key: text}, "cwd": root}
                with self.subTest(host=host, case=name):
                    out, code = ad.run(host, raw, self.loader)
                    self.assertEqual(verdict(host, out, code), deny, out)
        found = ad.to_core("opencode2", "patch", {"patchText": "\t*** Add File:  docs/a b.md \r\n+x\n"}, "/w", "/w")
        self.assertEqual([c["path"] for c in found], ["/w/docs/a b.md"])  # khoảng trắng bên trong giữ nguyên
        empty = ad.to_core("opencode2", "patch", {"patchText": "*** Add File:   \n+x\n"}, "/w", "/w")
        self.assertEqual(empty[0]["tool"], ad.UNPARSED)  # tiêu đề rỗng không vượt sang dòng sau
        decoy = {"command": "*** Add File: docs/a.md\n+x\n", "patchText": "*** Add File: .env\n+X=1\n"}
        out, code = ad.run("opencode2", {"tool": "patch", "args": decoy, "cwd": root}, self.loader)
        self.assertTrue(verdict("opencode2", out, code), out)

    def test_patch_headers_use_js_trim_set(self):
        """Review #1010 🔴: `trim()` của JS bỏ cả BOM U+FEFF, NBSP, U+3000, U+2028, VT/FF mà `\\s` của Python không
        khớp đúng tập — adapter cắt bằng `JS_TRIM` (đo bằng node). Dòng 200 KB khoảng trắng vẫn ra đúng đường (bản regex
        lười chạy bậc hai; test không đặt ngưỡng giây — BASE-GATE-005). Nợ đã biết (chặn nhầm, hướng an toàn): dòng ngữ
        cảnh ` *** Update File: x` trong hunk cũng bị coi là tiêu đề."""
        b, e, bait = "*** Begin Patch\n", "*** End Patch\n", "*** Add File: docs/a.md\n+x\n"
        bom = {
            "BOM trước tiêu đề sau mồi": (b + bait + "\ufeff*** Add File: .env\n+X=1\n" + e, ".env"),
            "BOM trước đường": (b + "*** Add File: \ufeff.env\n+X=1\n" + e, ".env"),
            "BOM sau đường": (b + "*** Add File: .env\ufeff\n+X=1\n" + e, ".env"),
            "BOM trước đường sổ": (b + "*** Add File: \ufeff.autopilot/state.json\n+{}\n" + e, ".autopilot/state.json"),
            "Move to BOM": (b + "*** Update File: docs/a.md\n*** Move to: \ufeff.env\n@@\n-x\n+y\n" + e, ".env"),
        }
        for name, (text, path) in bom.items():
            with self.subTest(case=name):
                self.assertEqual(ad.patch_paths(text)[-1], path)
                raw = {"tool": "patch", "args": {"patchText": text}, "cwd": str(ROOT)}
                self.assertTrue(verdict("opencode2", *ad.run("opencode2", raw, self.loader)))
        for ws in (" ", "　", "\u2028", "\v\f", " \t\u2029 "):
            with self.subTest(ws=repr(ws)):
                self.assertEqual(
                    ad.patch_paths(bait + ws + "*** Add File:" + ws + ".env" + ws + "\n"), ["docs/a.md", ".env"]
                )
        self.assertEqual(ad.patch_paths("\u200b*** Add File: .env\n"), [])  # ZWSP: JS trim() không bỏ, OpenCode từ chối
        self.assertEqual(ad.patch_paths("*** Add File: a" + " " * 200_000 + "x\n"), ["a" + " " * 200_000 + "x"])
        self.assertEqual(ad.patch_paths("*** Add File:" + " \t" * 100_000), [])

    def test_patch_trim_never_weaker_than_hosts_or_old_regex(self):
        """Review #1010 🔴 (hồi quy bắt ở review): Codex cắt tiêu đề bằng `trim()` của Rust (White_Space, có NEL U+0085,
        không có BOM) — tập trim của JS thiếu NEL nên `.env\\x85` từng lọt ở host `codex` trong khi bản regex `\\s` cũ
        chặn. `PATCH_TRIM` là hợp: mọi code point mà `\\s` của bản cũ cắt (cuối đường) đều phải được cắt."""
        old = re.compile(r"\s")
        chars = (chr(c) for c in range(0x110000) if not 0xD800 <= c <= 0xDFFF)
        self.assertEqual([hex(ord(c)) for c in chars if old.match(c) and c not in ad.PATCH_TRIM], [])
        js_trim = "\ufeff  \u2028\u2029  　" + "".join(map(chr, range(0x2000, 0x200B)))
        self.assertEqual([hex(ord(c)) for c in js_trim if c not in ad.PATCH_TRIM], [])  # tập JS đo bằng node
        b, e, bait = "*** Begin Patch\n", "*** End Patch\n", "*** Add File: docs/a.md\n+x\n"
        cases = {
            "NEL cuối đường Add": (b + "*** Add File: .env\x85\n+X=1\n" + e, True),
            "NEL cuối đường Move to": (b + "*** Update File: docs/a.md\n*** Move to: .env\x85\n" + e, True),
            "NEL trước tiêu đề sau mồi": (b + bait + "\x85*** Add File: .env\n+X=1\n" + e, True),
            "U+001C–U+001F cuối đường": (b + "*** Add File: .env\x1c\x1d\x1e\x1f\n+X=1\n" + e, True),
            "vô hại": (b + bait + e, False),
        }
        for host, tool, key in (("codex", "apply_patch", "command"), ("opencode2", "patch", "patchText")):
            for name, (text, deny) in cases.items():
                raw = {
                    "tool": tool,
                    "args": {key: text},
                    "tool_name": tool,
                    "tool_input": {key: text},
                    "cwd": str(ROOT),
                }
                with self.subTest(host=host, case=name):
                    self.assertEqual(verdict(host, *ad.run(host, raw, self.loader)), deny)

    @unittest.skipIf(
        TS_RUNNER is None and not os.environ.get("XT_REQUIRE_BUN"), "cần bun (hoặc node ≥ 22.18) để chạy plugin"
    )
    def test_opencode2_plugin_throws_on_deny_and_fails_closed(self):
        """Mẫu `opencode-v2-xt.ts` với `ctx` giả theo kiểu của `@opencode/plugin` 2.4.3 (gói thật thay bằng bản giả
        `Plugin.define`): deny → hook ném lỗi mang lý do guard; adapter lỗi → chặn tool chạy lệnh/ghi, cho qua tool đọc."""
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (work / ".xtemplates" / "scripts").mkdir(parents=True)
        (work / ".claude" / "hooks").mkdir(parents=True)
        os.symlink(ROOT / "scripts" / "xt_adapter.py", work / ".xtemplates" / "scripts" / "xt_adapter.py")
        os.symlink(ROOT / ".claude" / "hooks" / "guard.py", work / ".claude" / "hooks" / "guard.py")
        stub = work / "node_modules" / "@opencode" / "plugin"
        stub.mkdir(parents=True)
        (stub / "package.json").write_text(
            '{"name": "@opencode/plugin", "type": "module", "main": "index.js"}', encoding="utf-8"
        )
        (stub / "index.js").write_text("export const Plugin = { define: (p) => p }\n", encoding="utf-8")
        (work / "package.json").write_text('{"type": "module"}', encoding="utf-8")
        shutil.copy(ROOT / "framework" / "templates" / "harness" / "opencode-v2-xt.ts", work / "xt.ts")
        (work / "run.ts").write_text(
            'import plugin from "./xt.ts"\n'
            "const hookOf = async (project: string) => {\n"
            "  let hook: any, after: any\n"
            f'  const ctx = {{ location: {{ directory: "{work}", project: {{ directory: project }} }},\n'
            "    tool: { hook: async (name: string, cb: any) => { if (name === 'execute.before') hook = cb; else after = cb; return { dispose: async () => {} } } } }\n"
            "  await plugin.setup(ctx as any)\n"
            "  return Object.assign(hook, { after })\n"
            "}\n"
            "const call = async (hook: any, tool: string, input: unknown) => {\n"
            "  try { await hook({ tool, input, sessionID: 's' }); return 'ALLOWED' } catch (e) { return 'DENIED ' + (e as Error).message }\n"
            "}\n"
            f'const ok = await hookOf("{work}")\n'
            f'const broken = await hookOf("{work}/khong-co")\n'
            "console.log('1 ' + await call(ok, 'shell', { command: 'ls -la' }))\n"
            "console.log('2 ' + await call(ok, 'shell', { command: 'git push --force origin feat' }))\n"
            "console.log('3 ' + await call(broken, 'shell', { command: 'ls' }))\n"
            "console.log('4 ' + await call(broken, 'read', { path: 'README.md' }))\n"
            "const cd = (tool: string, rest: any) => ok.after({ tool, sessionID: 's', ...rest })\n"
            "const tryWrite = () => call(ok, 'write', { path: 'state.json', content: 'x' })\n"
            f"const place = {{ output: {{ cwd: '{work}/.autopilot', environment: 'local' }} }}\n"
            "cd('cd', { status: 'error', error: {} })\n"
            "cd('cd', { status: 'completed', result: { output: { cwd: null, environment: null } } })\n"
            "cd('cd', { status: 'completed', result: {} })\n"
            "cd('read', { status: 'completed', result: place })\n"
            "console.log('5 ' + await tryWrite())\n"
            "cd('cd', { status: 'completed', result: place })\n"
            "console.log('6 ' + await tryWrite())\n",
            encoding="utf-8",
        )
        runner = TS_RUNNER or "bun"
        r = subprocess.run([runner, str(work / "run.ts")], capture_output=True, text=True, timeout=120, cwd=work)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = dict(line.split(" ", 1) for line in r.stdout.splitlines() if line[:1].isdigit())
        self.assertEqual(lines["1"], "ALLOWED")
        self.assertTrue(lines["2"].startswith("DENIED") and "push --force" in lines["2"], lines["2"])
        self.assertIn("[ADAPTER_ERROR]", lines["3"])
        self.assertEqual(lines["4"], "ALLOWED")
        self.assertEqual(lines["5"], "ALLOWED")  # AUD-HAR-1028: chưa `cd` thành công → không thêm thư mục
        self.assertIn("[EVIDENCE_HANDWRITE]", lines["6"])


class LocalMcpTest(unittest.TestCase):
    """HOOK-4: tool MCP ghi, xoá tệp hay chạy lệnh cục bộ chịu luật của Bash và Edit ở mọi host đi qua adapter."""

    def setUp(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": "harden"}))
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True, timeout=30)
        self.hooks = self.tmp / ".claude" / "hooks"
        shutil.copytree(ROOT / ".claude" / "hooks", self.hooks, ignore=shutil.ignore_patterns("__pycache__"))
        (self.tmp / "src").mkdir()
        guard = ad.load_guard(str(self.tmp))
        assert guard is not None
        self.guard = guard

    def denied(self, host: str, tool: str, args: dict) -> tuple[bool, str]:
        name = MCP_NAME.get(host, "mcp__github__{}").replace("github", "fs").format(tool)
        out, code = ad.run(host, _event(host, name, args, str(self.tmp)), lambda _root: self.guard)
        return verdict(host, out, code), out

    def test_protected_files_on_every_host(self) -> None:
        guard, config = ".claude/hooks/guard.py", ".git/config"
        for host in ad.HOSTS:
            for tool, args, want in (
                ("delete_file", {"path": str(self.tmp / guard)}, True),
                ("delete_file", {"path": guard}, True),
                ("delete_file", {"path": str(self.tmp / config)}, True),
                ("move_file", {"source": guard, "destination": "src/x"}, True),
                ("write_file", {"path": ".env", "content": "A=1"}, True),
                ("execute_command", {"command": f"rm {guard}"}, True),
                ("execute_command", {"command": "rm guard.py", "cwd": ".claude/hooks"}, True),
                ("execute_command", {"command": "Remove-Item -Recurse -Force ~", "shell": "pwsh"}, True),
                ("delete_file", {"path": str(self.tmp / "src/a.txt")}, False),
                ("delete_file", {"path": "src/a.txt"}, False),
                ("write_file", {"path": "src/a.txt", "content": "x"}, False),
                ("execute_command", {"command": "git status"}, False),
                ("read_file", {"path": guard}, False),
            ):
                with self.subTest(host=host, tool=tool, args=args):
                    deny, out = self.denied(host, tool, args)
                    self.assertEqual(deny, want, out)

    def test_too_many_items_are_denied(self) -> None:
        files = [{"path": f"src/{i}", "content": "x"} for i in range(60)]
        deny, out = self.denied("codex", "write_files", {"files": files})
        self.assertTrue(deny)
        self.assertIn("chia nhỏ", out)

    def test_growing_calls_are_answered_in_time(self) -> None:
        """Lời gọi 96 KB dựng để nhân phần này với phần kia: grok (hạn 10 giây) vẫn nhận lời chặn của luật."""
        merge = {"owner": "o", "repo": "r", "pullNumber": 5}
        folders = ("cwd", "workdir", "working_dir", "working_directory", "directory", "dir", "folder", "path")
        names = ("".join(c.upper() if n >> b & 1 else c for b, c in enumerate("shellcommand")) for n in range(1_500))
        for name, tool, want, args in (
            (
                "tệp × thư mục",
                "merge_pull_request",
                "merge",
                {**merge, "patch": "".join(f"+++ {i}\n" for i in range(10_000)), **dict.fromkeys(folders, "d")},
            ),
            (
                "khoá lệnh × args",
                "merge_pull_request",
                "merge",
                {**merge, **dict.fromkeys(names, "a"), "args": "b" * 66_000},
            ),
            (
                "nhiều tệp",
                "apply_patch",
                "chia nhỏ",
                {"patch": "".join(f"--- a/s/{i}\n+++ b/s/{i}\n" for i in range(4_500))},
            ),
            (
                "40 tệp một thân",
                "apply_patch",
                "bí mật",
                {"patch": "".join(f"+++ b/s/{i}\n" for i in range(39)) + "+++ .env\n" + "+a\n" * 31_000},
            ),
        ):
            # hạn rộng: ở đây lời chặn phải do luật, không do đồng hồ của máy đang tải nặng
            with self.subTest(name=name), mock.patch.object(ad, "HOOK_SHARE", 60):
                self.assertGreater(len(json.dumps(args)), 90_000)
                deny, out = self.denied("grok", tool, args)
                self.assertTrue(deny, out)
                self.assertIn(want, out)
        self.assertTrue(self.denied("grok", "run", {"command": "del " + "a\\b " * 24_000})[0])

        def many_files(size: int) -> None:
            patch = "".join(f"+++ {i}\n" for i in range(size))
            with mock.patch.object(ad, "HOOK_SHARE", 60):
                self.denied("grok", "apply_patch", {"patch": patch, **dict.fromkeys(folders, "d")})

        assert_not_quadratic(self, many_files, 2_500)

    def test_old_rules_answer_before_the_reader(self) -> None:
        """Luật MCP cũ trả lời trước, không tốn giờ cho `mcp_local.py`; cả hai phần dùng chung một hạn giờ."""
        with mock.patch.object(ad, "local_cores", side_effect=AssertionError):
            self.assertTrue(self.denied("grok", "merge_pull_request", {"owner": "o", "repo": "r", "pullNumber": 5})[0])
        with mock.patch.object(ad, "HOOK_SHARE", 0.0):
            self.assertIn("BUDGET", self.denied("grok", "write_file", {"path": "src/a", "content": "x"})[1])
        seen: list[float] = []

        def late(_host: str, _cores: list, _root: str, _visited: list, due: float) -> list[dict]:
            seen.append(due)
            time.sleep(max(0.0, due - time.monotonic()))
            return [{"tool": "edit", "path": "src/a", "cwd": str(self.tmp), "project_dir": str(self.tmp)}]

        with mock.patch.object(ad, "local_cores", late), mock.patch.object(ad, "HOOK_SHARE", 0.15):
            self.assertIn("BUDGET", self.denied("grok", "write_file", {"path": "src/a", "content": "x"})[1])
        self.assertEqual(len(seen), 1)

    def test_unreadable_patch_path_is_denied(self) -> None:
        deny, out = self.denied("codex", "apply_patch", {"patch": '--- "a/\\x2eenv"'})
        self.assertTrue(deny)
        self.assertIn("nháy", out)

    def test_reader_missing_or_broken(self) -> None:
        reader = self.hooks / "mcp_local.py"
        for text in (None, "hỏng(\n", "raise SystemExit(0)\n"):
            reader.unlink(missing_ok=True)
            if text is not None:
                reader.write_text(text, encoding="utf-8")
            with self.subTest(text=text):
                deny, out = self.denied("grok", "delete_file", {"path": "src/a.txt"})
                self.assertTrue(deny)
                self.assertIn("mcp_local.py", out)
                self.assertFalse(verdict("grok", *ad.run("grok", _shell("grok", "ls", str(self.tmp)))))
        reader.unlink()  # hook của bản khung cũ: guard cũ tự xét `delete_file`, không có tệp nào bị gỡ
        (self.hooks / "pre-mcp-local-guard.sh").unlink()
        self.assertFalse(self.denied("grok", "write_file", {"path": "src/a.txt", "content": "x"})[0])


class AdapterGuardLogTest(unittest.TestCase):
    """AUD-HAR-208: đường adapter (host khác Claude Code) cũng ghi `.autopilot/guard-log.jsonl` để `loop stats` đếm được."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        hooks = self.tmp / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(ROOT / ".claude" / "hooks" / "guard.py", hooks / "guard.py")
        self.log = self.tmp / ".autopilot" / "guard-log.jsonl"

    def run_shell(self, host: str, cmd: str) -> str:
        return ad.run(host, _shell(host, cmd, str(self.tmp)))[0]

    def rows(self) -> list[dict]:
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()]

    def test_deny_allow_and_no_verify_are_logged(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": ""}))  # hooks_support đặt strict lúc import
        self.log.parent.mkdir()
        self.assertIn("deny", self.run_shell("grok", "git push --force origin main"))
        self.assertEqual(self.run_shell("grok", "git status"), "")
        self.assertIn("deny", self.run_shell("grok", "git commit --no-verify -m 'chore: x'"))
        rows = self.rows()
        got = [(r["session"], r["mode"], r["decision"]) for r in rows]
        self.assertEqual(got, [("s", "bash", "deny"), ("s", "bash", ""), ("s", "bash", "deny")])
        self.assertTrue(rows[0]["code"])
        self.assertEqual(rows[2]["code"], "NO_VERIFY")

    def test_answer_reaches_the_host_before_the_journal(self) -> None:
        """HOOK-2: ghi nhật ký có chậm hay treo thì host đã cầm quyết định."""
        self.log.parent.mkdir()
        seen: list[str] = []
        out = io.StringIO()
        raw = json.dumps(_shell("grok", "git push --force origin main", str(self.tmp)))
        with (
            mock.patch.object(sys, "stdin", io.StringIO(raw)),
            mock.patch.object(ad, "_log", lambda *_a: seen.append(out.getvalue())),
            redirect_stdout(out),
        ):
            self.assertEqual(ad.main(["grok"]), 0)
        self.assertEqual(len(seen), 1)
        self.assertEqual(json.loads(seen[0])["decision"], "deny")

    def test_journal_stops_at_the_deadline(self) -> None:
        entry: ad.Entry = (types.ModuleType("stub"), {"tool": "bash"}, {}, "s")
        for due, count in ((-1.0, 0), (float("inf"), 2)):
            with self.subTest(due=due), mock.patch.object(ad, "_log") as log:
                ad.write_journal([entry, entry], due)
                self.assertEqual(log.call_count, count)

    def test_without_autopilot_dir_nothing_is_written(self) -> None:
        self.assertIn("deny", self.run_shell("codex", "git push --force origin main"))
        self.assertFalse(self.log.parent.exists())

    def test_logging_failure_or_old_guard_does_not_change_the_decision(self) -> None:
        def boom(*_args: object) -> None:
            raise OSError("đĩa đầy")

        core = {"tool": "bash", "command": "x", "project_dir": str(self.tmp), "cwd": str(self.tmp)}
        stub = {"_core_decision": lambda _c: {"decision": "deny", "code": "C", "reason": "r"}}
        stub["apply_policy"] = lambda raw: raw
        for extra in ({}, {"_log_decision": boom}, {"_log_decision": boom, "CORE_MODES": {"bash": "bash"}}):
            with self.subTest(extra=sorted(extra)):
                guard = types.ModuleType("stub")
                vars(guard).update(stub | extra)
                journal: list[ad.Entry] = []
                self.assertEqual(ad.decide(guard, [core], session="s", journal=journal), (True, "C", "r"))
                self.assertEqual(len(journal), 1)
                ad.write_journal(journal, float("inf"))


class InstallAdaptersTest(unittest.TestCase):
    def setUp(self):
        self.target = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def install(self, *args: str) -> tuple[int, str]:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = install.main([str(self.target), "--label", "t", *args])
        return rc, err.getvalue()

    def test_harness_flag_copies_every_host_and_merges_gemini(self):
        gem = self.target / ".gemini" / "settings.json"
        gem.parent.mkdir()
        gem.write_text(
            json.dumps({"theme": "x", "hooks": {"BeforeTool": [{"matcher": "a", "hooks": []}]}}), encoding="utf-8"
        )
        hosts = [h for h in install.ADAPTERS if h != "opencode2"]  # opencode2 loại trừ opencode (ca riêng dưới)
        rc, out = self.install("--harness", ",".join(hosts))
        self.assertEqual(rc, 0, out)
        guide = "framework/templates/harness/tool-equivalents.md"
        self.assertEqual((self.target / ".xtemplates" / guide).read_bytes(), (ROOT / guide).read_bytes())
        self.assertIn(".xtemplates/" + guide, (self.target / "AGENTS.md").read_text(encoding="utf-8"))
        for host in hosts:
            rel = install.ADAPTERS[host][1]
            with self.subTest(host=host):
                self.assertTrue((self.target / rel).is_file())
                self.assertIn(f"adapter {host}:", out)
        data = json.loads(gem.read_text(encoding="utf-8"))
        self.assertEqual(data["theme"], "x")
        self.assertEqual([e["matcher"] for e in data["hooks"]["BeforeTool"]][0], "a")
        self.assertEqual(json.dumps(data).count("xt-guard"), 1)
        self.install("--harness", "gemini")  # cài lại: thay bản của khung, không nhân đôi
        self.assertEqual(gem.read_text(encoding="utf-8").count("xt-guard"), 1)
        self.assertTrue((self.target / ".xtemplates" / "scripts" / "xt_adapter.py").is_file())

    def test_bad_host_gemini_unreadable_and_no_harness_warning(self):
        rc, out = self.install("--harness", "codex,lạ")
        self.assertEqual(rc, 2)
        self.assertIn("không biết lạ", out)
        gem = self.target / ".gemini" / "settings.json"
        gem.parent.mkdir()
        gem.write_text("{hỏng", encoding="utf-8")
        rc, out = self.install("--no-harness", "--harness", "gemini")
        self.assertEqual(rc, 0)
        self.assertIn("adapter gemini: .gemini/settings.json (kept)", out)
        self.assertIn("adapter cần harness", out)
        self.assertEqual(gem.read_text(encoding="utf-8"), "{hỏng")
        gem.write_text(json.dumps({"hooks": "lạ"}), encoding="utf-8")
        self.assertIn("(kept)", self.install("--harness", "gemini")[1])

    def test_opencode_and_opencode2_together_exit_2_without_writing(self):
        """ACC-119-3 (T-5119): hai dòng OpenCode cùng đích `.opencode/plugins/xt.ts` → mã thoát 2, không ghi tệp nào (cả
        `--plan`, thứ tự nào cũng vậy)."""
        for harness in ("opencode,opencode2", "opencode2,codex,opencode"):
            for extra in ((), ("--plan",)):
                with self.subTest(harness=harness, extra=extra):
                    rc, out = self.install("--harness", harness, *extra)
                    self.assertEqual(rc, 2, out)
                    self.assertIn("chọn một trong opencode", out)
                    self.assertEqual(list(self.target.iterdir()), [])
        self.assertIsNone(install.harness_hosts_error(["opencode2", "codex"]))
        self.assertIn("không biết", install.harness_hosts_error(["opencode3"]) or "")

    def test_opencode_lines_install_their_own_template(self):
        """ACC-119-4: `--harness opencode` vẫn cài mẫu 1.x byte-trùng; `--harness opencode2` cài mẫu 2.x vào cùng đích,
        ghi đích vào manifest `adapters` như mọi adapter."""
        harness = ROOT / "framework" / "templates" / "harness"
        dst = self.target / ".opencode" / "plugins" / "xt.ts"
        rc, out = self.install("--harness", "opencode")
        self.assertEqual(rc, 0, out)
        self.assertEqual(dst.read_bytes(), (harness / "opencode-xt.ts").read_bytes())
        self.assertEqual(install.ADAPTERS["opencode"], ("opencode-xt.ts", ".opencode/plugins/xt.ts"))
        other = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = install.main([str(other), "--label", "t", "--harness", "opencode2"])
        self.assertEqual(rc, 0, err.getvalue())
        self.assertEqual(
            (other / ".opencode" / "plugins" / "xt.ts").read_bytes(), (harness / "opencode-v2-xt.ts").read_bytes()
        )
        manifest = json.loads((other / ".xtemplates" / "manifest.json").read_text(encoding="utf-8"))
        self.assertIn(".opencode/plugins/xt.ts", manifest["adapters"])
        # Dự án đang ở 1.x mà cài 2.x: không đè (copy-if-absent) — bản 2.x nằm ở `.xtemplates-new` cho người đổi tay.
        rc, out = self.install("--harness", "opencode2")
        self.assertEqual(rc, 0, out)
        self.assertEqual(dst.read_bytes(), (harness / "opencode-xt.ts").read_bytes())
        self.assertEqual(
            dst.with_name("xt.ts.xtemplates-new").read_bytes(), (harness / "opencode-v2-xt.ts").read_bytes()
        )

    def test_readme_labels_opencode2_experimental(self):
        """ACC-119-5: hàng mẫu 2.x trong README adapter mang nhãn `thử nghiệm`."""
        readme = (ROOT / "framework" / "templates" / "harness" / "README.md").read_text(encoding="utf-8")
        rows = [line for line in readme.splitlines() if line.startswith("| [`opencode-v2-xt.ts`]")]
        self.assertEqual(len(rows), 1)
        self.assertIn("thử nghiệm", rows[0])


class TemplateMatcherTest(unittest.TestCase):
    """AUD-HAR-209: matcher mẫu của host gồm tên tool thật mà adapter nhận (không chỉ dựa bí danh tên Claude)."""

    def matcher(self, name: str) -> "re.Pattern[str]":
        data = json.loads((ROOT / "framework" / "templates" / "harness" / name).read_text(encoding="utf-8"))
        return re.compile(data["hooks"]["PreToolUse"][0]["matcher"])

    def test_matchers_cover_adapter_tool_names(self):
        cases = {
            "codex-hooks.json": ("Bash", "shell", "exec_command", "apply_patch", "Edit", "Write", "mcp__s__t"),
            "grok-xt.json": ("run_terminal_command", "search_replace", "Bash", "write_file", "server__tool"),
        }
        known = ad.SHELL_TOOLS | ad.EDIT_TOOLS | ad.PATCH_TOOLS
        for name, tools in cases.items():
            for tool in tools:
                with self.subTest(name=name, tool=tool):
                    self.assertTrue(self.matcher(name).fullmatch(tool))
                    self.assertTrue(tool.lower() in known or "__" in tool)  # adapter nhận tên này


if __name__ == "__main__":
    unittest.main()
