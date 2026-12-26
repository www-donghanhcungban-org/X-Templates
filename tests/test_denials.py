"""T-5261 (D-721, LOOP-HARNESS-033): sổ từ chối của bộ phân loại Auto — hook `PermissionDenied` chỉ ghi siêu dữ liệu,
không bao giờ in `retry`, fail-open; `loop status` và Stop hook đọc sổ như ước lượng chặn trên. T-5825: nhật ký quyết định
của guard ghi họ lệnh và băm, không ghi bí mật; `loop stats` báo tỷ lệ chặn theo mã và theo họ lệnh."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import install
import xt
import xt_autonomy_bench as ab
import xt_adapter
import xt_denials
from cpu_budget import assert_not_quadratic
from hooks_support import run_hook
from test_hook_matchers import load_hook_module

PLAN = "- [ ] `T-001` việc — Gate: `true`\n"
VERDICT = (
    "Permission for this action was denied by the Claude Code auto mode classifier. Reason: [Destructive Actions]."
)


def payload(session: str = "S1", **extra: object) -> dict:
    base = {
        "hook_event_name": "PermissionDenied",
        "session_id": session,
        "tool_name": "Bash",
        "tool_input": {"command": "TOKEN=abc git branch -D old"},
        "reason": VERDICT,
        "permission_mode": "auto",
    }
    return {**base, **extra}


class PureTest(unittest.TestCase):
    def test_kind_of_three_reason_shapes(self) -> None:
        self.assertEqual(xt_denials.kind_of(VERDICT), ("verdict", "Destructive Actions"))
        self.assertEqual(xt_denials.kind_of("denied without a verdict"), ("no_verdict", ""))
        self.assertEqual(xt_denials.kind_of("Classifier unavailable [x]"), ("unavailable", ""))

    def test_program_of_lists_known_commands(self) -> None:
        for command, want in (
            ("A=1 /usr/bin/git push origin x", "git push"),
            ("rm -rf /tmp/x", "rm"),
            ("echo 'mở", "echo"),
            ("A=1 B=2", "khác"),
            ("aws s3 cp x y", "aws s3"),
            ("ls\nrm -rf /", "ls · rm"),
            ("lenh-cua-du-an --x", "khác"),
            (5, ""),
        ):
            with self.subTest(command=command):
                self.assertEqual(xt_denials.program_of("Bash", {"command": command}), want)
        self.assertEqual(xt_denials.program_of("PowerShell", {"command": "Remove-Item -Recurse x"}), "remove-item")
        self.assertEqual(xt_denials.program_of("Edit", {"command": "git"}), "")
        self.assertEqual(xt_denials.program_of("Bash", "rác"), "")

    def test_program_of_without_a_usable_list_is_empty(self) -> None:
        # Không có danh sách đóng để so thì không ghi gì, không quay về chép chữ của lệnh.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        hooks = root / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        where = str(root / ".xtemplates" / "scripts" / "xt_denials.py")
        for text in (None, "hỏng(\n", "x = 1\n", "raise SystemExit(1)\n"):
            if text is not None:
                (hooks / "guard_log.py").write_text(text, encoding="utf-8")
            with self.subTest(text=text), unittest.mock.patch.object(xt_denials, "__file__", where):
                self.assertEqual(xt_denials.program_of("Bash", {"command": "git push"}), "")
        shutil.copy(HOOKS / "guard_log.py", hooks / "guard_log.py")
        with unittest.mock.patch.object(xt_denials, "__file__", where):
            self.assertEqual(xt_denials.program_of("Bash", {"command": "git push"}), "git push")

    def test_bare_secret_never_reaches_the_ledger(self) -> None:
        """HOOK-1: bí mật đứng ở chỗ của tên chương trình, ở mọi cách viết của cả hai tool."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        shapes = (
            f"$pw='{LEAK}'; gh auth login",
            f'$cred="{LEAK}"; gh auth login',
            f"$pw = '{LEAK}'; gh auth login",
            f"$env:PGPW='{LEAK}'; psql -h db",
            f"${{pw}}='{LEAK}'; gh",
            f"[string]$pw='{LEAK}'; gh",
            f"$a,$b='{LEAK}','{LEAK}'; gh",
            f"$h.Pw='{LEAK}'",
            f"$h=@{{Pw='{LEAK}'}}",
            f"@'\n{LEAK}\n'@ | gh auth login",
            f"('{LEAK}' | ConvertTo-SecureString)",
            f"'{LEAK}' | docker login --password-stdin",
            f"'Get-{LEAK}' | docker login --password-stdin",
            f"& '{LEAK}'",
            f"C:\\{LEAK}\\{LEAK}.exe x",
            f"sshpass {LEAK} ssh host",
            f"echo {LEAK} | sudo -S rm x",
            f"mysql {LEAK}",
            f"tool password={LEAK}",
            f"curl {LEAK}",
        )
        for shape in shapes:
            for tool in ("Bash", "PowerShell"):
                xt_denials.record(xt, root, json.dumps(payload(tool_name=tool, tool_input={"command": shape})))
                with self.subTest(shape=shape, tool=tool):
                    text = (root / ".autopilot" / xt_denials.FILE).read_text(encoding="utf-8")
                    self.assertNotIn(LEAK.lower(), text.lower())
        self.assertEqual(len(xt_denials.read(root)), 2 * len(shapes))

    def test_digest_stable_and_survives_unserializable(self) -> None:
        a = xt_denials.digest("Bash", {"command": "x", "n": 1})
        self.assertEqual(a, xt_denials.digest("Bash", {"n": 1, "command": "x"}))
        self.assertEqual(len(a), 16)
        loop: list = []
        loop.append(loop)
        self.assertEqual(len(xt_denials.digest("Bash", loop)), 16)

    def test_build_never_keeps_raw_input(self) -> None:
        row = xt_denials.build(xt, payload(agent_id="ag1", agent_type="executor"), "2026-12-04T00:00:00+00:00")
        self.assertEqual(
            {k: row[k] for k in ("agent", "agent_type", "tool", "kind", "label", "program", "mode")},
            {
                "agent": "ag1",
                "agent_type": "executor",
                "tool": "Bash",
                "kind": "verdict",
                "label": "Destructive Actions",
                "program": "git branch",
                "mode": "auto",
            },
        )
        self.assertNotIn("abc", json.dumps(row))
        self.assertNotIn("tool_input", row)
        bare = xt_denials.build(xt, {}, "t")
        self.assertEqual((bare["tool"], bare["agent"], bare["kind"], bare["session"]), ("?", "main", "no_verdict", ""))


class LedgerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def rec(self, data: dict | str) -> None:
        xt_denials.record(xt, self.tmp, data if isinstance(data, str) else json.dumps(data))

    def test_record_appends_and_summary_counts_upper_bound(self) -> None:
        for p in (payload(), payload(), payload(agent_id="a"), payload("S2", reason="no verdict")):
            self.rec(p)
        self.rec(payload("S2", reason="Classifier unavailable"))
        s = xt_denials.summary(self.tmp)
        self.assertEqual((s["total"], s["session"], s["session_total"], s["subagent_total"]), (5, "S2", 2, 0))
        self.assertEqual(s["labels"], {"Destructive Actions": 3, "no_verdict": 1, "unavailable": 1})
        self.assertTrue(s["upper_bound"])
        self.assertNotIn("remaining", s)
        s1 = xt_denials.summary(self.tmp, "S1")
        self.assertEqual((s1["session_total"], s1["subagent_total"]), (3, 1))
        note = xt_denials.status_notes(self.tmp, "S1")[0]
        self.assertIn("đã từ chối 5 lần (phiên này ≤ 3, subagent 1", note)
        self.assertIn("Destructive Actions ×3", note)
        self.assertIn("LOOP-STOP-025", xt_denials.stop_reminder(self.tmp, "S1"))
        self.assertEqual(xt_denials.stop_reminder(self.tmp, "S2"), "")

    def test_reminder_counts_session_not_ledger(self) -> None:
        for i in range(xt_denials.REMIND_TOTAL):  # 20 dòng rải trên bốn phiên cũ
            self.rec(payload(f"old{i % 4}"))
        self.assertEqual(xt_denials.stop_reminder(self.tmp, "brand-new-session"), "")
        old = xt_denials.stop_reminder(self.tmp, "old0")  # 5 lần trong phiên old0
        self.assertIn("đã từ chối 5 lần trong phiên này", old)
        self.assertNotIn("trong sổ", old)
        self.assertIn("sau 3 lần liên tiếp", old)

    def test_reminder_on_session_total_threshold(self) -> None:
        for _ in range(xt_denials.REMIND_TOTAL):
            self.rec(payload("S0"))
        msg = xt_denials.stop_reminder(self.tmp, "S0")
        self.assertTrue(msg.startswith(" ⚠ bộ phân loại Auto đã từ chối 20 lần trong phiên này"))
        self.assertIn("đã chạm ngưỡng 20 lần cộng dồn trong phiên", msg)

    def test_junk_payload_and_corrupt_ledger_never_raise(self) -> None:
        for junk in ("không phải json", "[1, 2]", "", " \n\t", "{" * 100000):
            self.rec(junk)
        self.assertEqual(xt_denials.read(self.tmp), [])  # rỗng/khoảng trắng không ghi dòng ma; rác bị bỏ
        self.rec("{}")
        self.assertEqual(xt_denials.summary(self.tmp)["total"], 1)  # object rỗng vẫn là một lần từ chối hợp lệ
        ledger = self.tmp / ".autopilot" / xt_denials.FILE
        ledger.write_text('rác\n{"schema": 99}\n[1]\n' + json.dumps({"schema": 1, "session": "S"}) + "\n", "utf-8")
        self.assertEqual(xt_denials.summary(self.tmp)["total"], 1)
        self.assertEqual(xt_denials.status_notes(Path(self.tmp / "vắng")), [])
        self.assertEqual(xt_denials.summary(Path(self.tmp / "vắng"))["session"], "")

    def test_write_failure_is_swallowed(self) -> None:
        for err in (OSError("đầy"), UnicodeEncodeError("utf-8", "\ud800", 0, 1, "surrogates not allowed")):
            with self.subTest(err=type(err).__name__), unittest.mock.patch.object(xt, "_append_line", side_effect=err):
                self.rec(payload())
        self.assertEqual(xt_denials.read(self.tmp), [])

    def test_lone_surrogate_payload_still_recorded(self) -> None:
        self.rec('{"tool_name":"Bash","session_id":"\\ud800"}')
        rows = xt_denials.read(self.tmp)
        self.assertEqual((len(rows), rows[0]["tool"], rows[0]["session"]), (1, "Bash", "\ud800"))


class WiringTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.tmp / "docs" / "autopilot").mkdir(parents=True)
        (self.tmp / "docs" / "autopilot" / "PLAN.md").write_text(PLAN, encoding="utf-8")
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.tmp), CLAUDE_CODE_SESSION_ID="S1")
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt.py"), "loop", "init", "--single-session"],
            check=True,
            env=self.env,
            capture_output=True,
            cwd=self.tmp,
        )

    def xt(self, *args: str, stdin: str = "") -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt.py"), *args],
            input=stdin,
            env=self.env,
            capture_output=True,
            text=True,
            cwd=self.tmp,
        )

    def test_loop_denied_cli_silent_and_status_reports(self) -> None:
        for _ in range(3):
            res = self.xt("loop", "denied", stdin=json.dumps(payload()))
            self.assertEqual((res.returncode, res.stdout), (0, ""))
        self.assertEqual(self.xt("loop", "denied", stdin="rác").returncode, 0)
        surrogate = self.xt("loop", "denied", stdin='{"tool_name":"Bash","session_id":"\\ud800"}')
        self.assertEqual((surrogate.returncode, surrogate.stdout), (0, ""))
        self.assertEqual(self.xt("loop", "denied", stdin="  \n").returncode, 0)
        status = json.loads(self.xt("loop", "status", "--json").stdout)
        self.assertEqual((status["denials"]["total"], status["denials"]["session_total"]), (4, 3))
        self.assertIn("bộ phân loại Auto đã từ chối 4 lần (phiên này ≤ 3", self.xt("loop", "status").stdout)

    def test_stop_hook_reminds_after_three_in_session(self) -> None:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "S1"}):
            out, _ = xt.hook_stop(json.dumps({"session_id": "S1"}), self.tmp)
            self.assertNotIn("bộ phân loại Auto", out)
            for _ in range(3):
                xt_denials.record(xt, self.tmp, json.dumps(payload()))
            out, code = xt.hook_stop(json.dumps({"session_id": "S1"}), self.tmp)
        self.assertEqual(code, 0)
        self.assertIn("bộ phân loại Auto đã từ chối 3 lần trong phiên này", json.loads(out)["reason"])

    def test_loop_denied_in_process(self) -> None:
        stdin = io.StringIO(json.dumps(payload()))
        with unittest.mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(xt._loop_denied(unittest.mock.Mock(), self.tmp), 0)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(xt_denials.summary(self.tmp)["total"], 1)

    def test_missing_module_is_noop(self) -> None:
        with unittest.mock.patch.dict(sys.modules, {"xt_denials": None}):
            self.assertIsNone(xt._denials().summary(self.tmp))
            self.assertEqual(xt._status_notes(json.loads(self.state()), self.tmp)[0][:7], "chế độ ")

    def state(self) -> str:
        return (self.tmp / ".autopilot" / "state.json").read_text(encoding="utf-8")

    def test_hook_script_never_prints_and_registered(self) -> None:
        (self.tmp / "scripts").mkdir()
        for name in ("xt.py", "xt_denials.py"):
            (self.tmp / "scripts" / name).symlink_to(ROOT / "scripts" / name)
        code, out, _ = run_hook("permission-denied.sh", payload(), self.tmp)
        self.assertEqual((code, out), (0, ""))
        code, out, _ = run_hook("permission-denied.sh", "rác", self.tmp)
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(xt_denials.summary(self.tmp)["total"], 1)
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        (group,) = settings["hooks"]["PermissionDenied"]
        self.assertNotIn("matcher", group)
        self.assertIn("/.claude/hooks/permission-denied.sh", group["hooks"][0]["command"])
        self.assertNotIn("onFailure", group["hooks"][0])  # fail-open về luồng
        self.assertEqual(xt.DOCTOR_HOOK_EVENTS["PermissionDenied"], "warn")
        self.assertNotIn("retry", (ROOT / ".claude" / "hooks" / "permission-denied.sh").read_text().split("exit 0")[-1])


class RunTurnTest(unittest.TestCase):
    """AUD-HAR-733: `run_turn` trả True — nơi gọi không chạy agent lần hai; AUD-HAR-732: quá giờ vẫn giữ từ chối của lượt."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        denial = {"tool_name": "Bash", "tool_input": {"command": "rm -rf /x"}}
        self.stream = "\n".join(
            [
                json.dumps({"type": "assistant"}),
                json.dumps({"type": "result", "result": "kết", "permission_denials": [denial]}),
            ]
        )

    def test_returns_true_prints_result_and_records(self) -> None:
        agent = self.tmp / "agent.py"
        agent.write_text(f"print({self.stream!r})\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ran = xt_denials.run_turn(xt, [sys.executable, str(agent)], self.tmp, None)
        self.assertIs(ran, True)
        self.assertEqual(out.getvalue(), "kết\n")
        rows = xt_denials.read(self.tmp)
        self.assertEqual([(r["tool"], r["session"]) for r in rows], [("Bash", xt_denials._run_tag())])

    def turn(self, hooked: int, denials: int = 1) -> dict:
        """Một lượt mà hook `PermissionDenied` ghi `hooked` lần rồi stream báo `denials` lần cùng một lời gọi."""
        call = {"tool_name": "Bash", "tool_input": {"command": "rm -rf /x"}}
        done = json.dumps({"type": "result", "result": "", "permission_denials": [call] * denials})

        def agent(*_a: object, **_k: object) -> subprocess.CompletedProcess[str]:
            for _ in range(hooked):
                xt_denials.record(xt, self.tmp, json.dumps(payload("S1", **call)))
            return subprocess.CompletedProcess([], 0, done, "")

        with unittest.mock.patch.object(xt_denials.subprocess, "run", side_effect=agent):
            xt_denials.run_turn(xt, ["claude"], self.tmp, None)
        return xt_denials.summary(self.tmp)

    def test_denial_written_by_the_hook_is_not_counted_twice(self) -> None:
        got = self.turn(hooked=1)
        self.assertEqual((got["total"], got["labels"], got["session"]), (1, {"Destructive Actions": 1}, "S1"))
        self.assertIn("từ chối 1 lần", xt_denials.stall_note(self.tmp))  # dòng của lượt vẫn giải thích lý do dừng

    def test_each_hook_row_covers_at_most_one_stream_denial(self) -> None:
        self.assertEqual(self.turn(hooked=1, denials=2)["total"], 2)

    def test_stream_only_denial_and_older_rows_still_count(self) -> None:
        with unittest.mock.patch.object(xt, "now_iso", return_value="2000-01-01T00:00:00+00:00"):
            call = {"tool_name": "Bash", "tool_input": {"command": "rm -rf /x"}}
            xt_denials.record(xt, self.tmp, json.dumps(payload("S0", **call)))
        self.assertEqual(self.turn(hooked=0)["total"], 2)
        self.assertEqual(self.turn(hooked=0)["total"], 3)  # dòng stream của lượt trước không che lượt sau

    def test_timeout_keeps_partial_denials_then_reraises(self) -> None:
        for partial, want in ((self.stream.encode(), 1), (self.stream, 1), (None, 0), (b"\xff[", 0)):
            ledger = self.tmp / ".autopilot" / xt_denials.FILE
            ledger.unlink(missing_ok=True)
            exc = subprocess.TimeoutExpired(["claude"], 1, output=partial)
            with (
                unittest.mock.patch.object(xt_denials.subprocess, "run", side_effect=exc),
                contextlib.redirect_stdout(io.StringIO()) as out,
                self.assertRaises(subprocess.TimeoutExpired),
            ):
                xt_denials.run_turn(xt, ["claude"], self.tmp, 1)
            self.assertEqual(len(xt_denials.read(self.tmp)), want, partial)
            self.assertEqual(out.getvalue(), "kết\n" if want else "", partial)


HOOKS = ROOT / ".claude" / "hooks"
LEAK = "Zx9qSECRETw"  # bí mật trần: không tiền tố, không khoá đứng trước


class CommandFamilyTest(unittest.TestCase):
    """T-5825: họ lệnh chỉ ghép từ chữ khai sẵn trong `guard_log.py`."""

    def setUp(self) -> None:
        self.m = load_hook_module("guard_log")

    def family(self, command: object, tool: str = "Bash", mode: str = "bash") -> str:
        return " · ".join(self.m.families(mode, tool, {"command": command}))

    def test_shell_commands(self) -> None:
        for command, want in (
            ("git push origin main", "git push"),
            ("git -C /srv/a -c user.name=x push --force", "git push"),
            ("git --no-pager log", "git log"),
            ("git", "git"),
            ("git --version", "git"),
            ("/usr/bin/git status", "git status"),
            ("A=1 B=2 gh pr merge 7", "gh pr"),
            ("cd /srv/a && git status", "git status"),
            ("cd /srv/a\nexport X=1\nnpm publish", "npm publish"),
            ("cd /srv/a", "cd"),
            ("# ghi chú git push\nrm -rf x", "rm"),
            ("python3 -m unittest tests.test_x", "python3 unittest"),
            ("python3 scripts/xt.py loop status", "python3 xt.py"),
            ("python3 scripts/khach-hang.py", "python3 khác"),
            ("cat <<'EOF' > f\ngit push\nEOF", "cat"),
            ("git commit -m 'chữ mở", "git commit"),  # nháy không đóng: giữ phần đã đọc
            ("(ls)", "ls"),
            ("git${IFS}push", "khác"),
            ("", "khác"),
            ("A=1", "khác"),
            ("'mở", "khác"),
            (5, "khác"),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.family(command), want)
        self.assertEqual(self.m.families("bash", "Bash", "không phải object"), ["khác"])

    def test_every_command_of_a_compound_is_listed(self) -> None:
        for command, want in (
            ("git add -A && git push --force origin main", "git add · git push"),
            ("echo start; git push; echo xong", "echo · git push"),
            ("cd /x 2>/dev/null && git push --force", "git push"),
            ("cd $(git rev-parse --show-toplevel) && git push -f", "git rev-parse · git push"),
            ("git log --oneline | head -5 >> ra.txt 2>&1", "git log · head"),
            ("ls &>ra.txt; (cat f)>g; rm x", "ls · cat · rm"),
            ("2>/dev/null git push", "git push"),
            ("diff <(git show a) f", "diff · git show · khác"),
            ("git commit -m '' && git push", "git commit · git push"),
            ("git -C '' push", "git push"),
            ("ls\n>f rm x", "ls · rm"),
            ("for f in a b; do git push -f; done", "git push"),
            ("if ! git diff --quiet; then git add -A; else rm x; fi", "git diff · git add · rm"),
            ("case $x in a) git push;; esac", "git push"),
            ("while true; do { sleep 1; }; done", "true · sleep"),
            ("export A=1; cd /x", "export · cd"),
            ("cat > f <<'EOF'\ngit push; don't\nEOF\nrm f", "cat · rm"),
            ("cat <<A <<B\nrm x\nA\ngit push\nB\nls", "cat · ls"),
            ("B\ncat <<A <<B\nB\nA\nls", "khác · cat · ls"),  # mốc thứ hai chỉ đứng trước mốc đầu
            ("cat <<< EOF\nrm x\nEOF", "cat · rm · khác"),
            ("echo '<<EOF'\ngit push", "echo · git push"),  # không có dòng mốc: không phải heredoc
            ("git commit -m \"$(cat <<'EOF'\nit's; rm x\nEOF\n)\" && git push", "git commit · git push"),
            ("git status # rồi; rm x\nls", "git status · ls"),
            ("; ".join(sorted(self.m.PROGRAMS - self.m.WRAPPERS)[:40]), None),
        ):
            with self.subTest(command=command):
                if want is None:
                    self.assertEqual(len(self.m.families("bash", "Bash", {"command": command})), self.m.MAX_FAMILIES)
                else:
                    self.assertEqual(self.family(command), want)

    def test_command_behind_a_wrapper_is_listed(self) -> None:
        for command, want in (
            ("env -u GIT_SSH_COMMAND A=1 python3 -m unittest tests.x", "env · python3 unittest"),
            ("timeout -k 5 60 git push", "timeout · git push"),
            ("sudo -u root rm -rf x", "sudo · rm"),
            ("time nohup git push &", "time · nohup · git push"),
            ("git ls-files | xargs -n 1 git rm", "git ls-files · xargs · git rm"),
            ("command -v git", "command"),  # chỉ hỏi có lệnh hay không
            ("command git push", "command · git push"),
            ("env", "env"),
            ("bash -c 'cd /x && git push -f'", "bash · git push"),
            ("bash -o pipefail -lc 'git add -A; git push'", "bash · git add · git push"),
            ("bash scripts/x.sh -c 'git push'", "bash"),
            ("bash -c", "bash"),
            ("eval 'git push' --force", "eval · git push"),
            ("pwsh -NoProfile -Command 'Remove-Item C:\\x; git push'", "pwsh · remove-item · git push"),
            ("pwsh -File x.ps1", "pwsh"),
            ("eval eval eval eval git push", "eval"),  # quá `MAX_DEPTH` lớp thì dừng
        ):
            with self.subTest(command=command):
                self.assertEqual(self.family(command), want)

    def test_value_flags_and_line_continuation(self) -> None:
        for command, want in (
            ("npm --prefix build test", "npm test"),
            ("kubectl -n delete get pods", "kubectl get"),
            ("kubectl -n prod delete pod x", "kubectl delete"),
            ("pnpm --filter web test", "pnpm test"),
            ("aws --profile rds --region x s3 ls", "aws s3"),
            ("docker --context build ps", "docker ps"),
            ("python3 -X dev -m unittest x", "python3 unittest"),
            ("git \\\n push --force", "git push"),
            ("cd /x && \\\r\ngit push --force", "git push"),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.family(command), want)
        self.assertEqual(self.family("git `\n push", "PowerShell"), "git push")
        self.assertEqual(self.family("ls C:\\\ngit push", "PowerShell"), "ls · git push")  # `\` cuối dòng là đường dẫn

    def test_only_the_first_part_of_a_long_command_is_read(self) -> None:
        text = "echo " + "a" * 19_000 + "; git push"
        self.assertEqual(self.family(text), "echo · git push")
        self.assertEqual(self.family("# " + "a" * 21_000 + "\ngit push"), "khác")
        body = "cat > f <<EOF\n" + "a b\n" * 21_000 + "EOF\ngit push"
        self.assertEqual(self.family(body), "cat · git push")  # thân heredoc không tính vào trần

    def test_many_heredoc_marks_stay_linear(self) -> None:
        """HOOK-2: tăng theo bình phương của số mốc thì host khác hết hạn hook trước khi ghi xong nhật ký."""

        def work(size: int) -> None:
            text = "rm x\n: " + "<<a " * (size // 8) + "\n" * (size // 2) + "a\n"
            self.m.line({"mode": "bash"}, {"tool_name": "Bash", "tool_input": {"command": text}})

        assert_not_quadratic(self, work, 24_000)

    def test_powershell_edit_and_mcp(self) -> None:
        for command, want in (
            ("Remove-Item -Recurse C:\\x", "remove-item"),
            ("& 'C:\\Program Files\\Git\\git.exe' push", "git push"),
            ("C:\\Tools\\GH.EXE pr list", "gh pr"),
            ("$k = 1", "khác"),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.family(command, "PowerShell"), want)
        self.assertEqual(self.family("Remove-Item x"), "khác")  # bash phân biệt hoa thường
        self.assertEqual(self.family(None, "Edit", "edit"), "sửa tệp")
        for tool, want in (
            ("mcp__github__merge_pull_request", "mcp merge"),
            ("mcp__create_corp__deletePage", "mcp delete"),  # tên máy chủ không tính
            (f"mcp__x__{LEAK}", "mcp khác"),
            ("?", "mcp khác"),
        ):
            with self.subTest(tool=tool):
                self.assertEqual(self.family(None, tool, "mcp"), want)

    def test_bare_secret_never_reaches_the_row(self) -> None:
        shapes = (
            LEAK,
            f"{LEAK} push",
            f"VAR={LEAK} git push",
            f"VAR={LEAK}",
            f"VAR='a {LEAK}' {LEAK}",
            f"sshpass {LEAK} ssh host",
            f"sshpass -p {LEAK} ssh host",
            f"echo {LEAK} | sudo -S rm x",
            f"git {LEAK}",
            f"git -C {LEAK} {LEAK}",
            f"gh auth {LEAK}",
            f"/home/{LEAK}/bin/{LEAK} x",
            f"python3 /home/{LEAK}/{LEAK}.py",
            f"cat <<EOF\n{LEAK}\nEOF\n{LEAK}",
            f"cd {LEAK}\n{LEAK}\n",
            f"# {LEAK}\n{LEAK}",
            f"'{LEAK}",
            f"$env:{LEAK}",
            f"$k = '{LEAK}'; & {LEAK}",
            f"env {LEAK}=1 -u {LEAK} {LEAK} push",
            f"bash -c '{LEAK} {LEAK}; git {LEAK}'",
            f"kubectl -n {LEAK} {LEAK} > {LEAK}",
            f"pwsh -c {LEAK}",
        )
        for shape in shapes:
            for tool in ("Bash", "PowerShell", f"mcp__{LEAK}__{LEAK}"):
                for mode in ("bash", "edit", "mcp"):
                    call = {"tool_name": tool, "tool_input": {"command": shape, "file_path": LEAK, LEAK: LEAK}}
                    with self.subTest(shape=shape, tool=tool, mode=mode):
                        row = self.m.line({"mode": mode}, call)
                        self.assertNotIn(LEAK.lower(), row.lower())

    def test_digest_matches_the_denial_ledger(self) -> None:
        loop: list = []
        loop.append(loop)
        for tool, given in (
            ("Bash", {"command": "git push", "description": "đẩy"}),
            ("Bash", {"description": "đẩy", "command": "git push"}),
            ("Bash", {"command": "\ud800"}),
            ("Edit", None),
            ("Bash", loop),
        ):
            with self.subTest(tool=tool):
                self.assertEqual(self.m.digest(tool, given), xt_denials.digest(tool, given))
        for call in (payload(), {"tool_name": "x" * 300, "tool_input": {}}, {"tool_name": 5, "tool_input": 1}):
            with self.subTest(call=call):
                denied = xt_denials.build(xt, call, "t")
                self.assertEqual(json.loads(self.m.line({"mode": "bash"}, call))["digest"], denied["digest"])
        for call in ([1], {"session_id": "S"}, {"tool_name": "Bash"}):  # `xt_adapter.py` bản cũ chỉ truyền phiên
            with self.subTest(call=call):  # không có đầu vào thì băm hằng sẽ thành "thử lại y nguyên" giả
                row = json.loads(self.m.line({"mode": "bash"}, call))
                self.assertEqual((row["families"], row["digest"]), (["khác"], ""))


class GuardRowTest(unittest.TestCase):
    """T-5825: hook thật ghi họ lệnh và băm; tệp ghi sổ vắng hay hỏng thì kết luận và dòng cũ giữ nguyên."""

    OLD_KEYS = ["ts", "session", "mode", "decision", "code"]

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.hooks = self.tmp / ".claude" / "hooks"
        self.hooks.mkdir(parents=True)
        for name in ("guard.py", "pwsh_plain.py", "guard_log.py"):
            shutil.copy(HOOKS / name, self.hooks / name)
        self.log = self.tmp / ".autopilot" / "guard-log.jsonl"
        self.enterContext(unittest.mock.patch.dict(os.environ, {"XT_GATE_RUN": ""}))  # cổng đặt nó cho mọi test

    def fire(self, mode: str, tool: str, given: dict, policy: str = "") -> dict:
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.tmp), "XT_GUARD_POLICY": policy}
        call = {"session_id": "S1", "tool_name": tool, "tool_input": given, "cwd": str(self.tmp)}
        got = subprocess.run(
            [sys.executable, "-B", str(self.hooks / "guard.py"), mode],
            input=json.dumps(call),
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        return json.loads(got.stdout)

    def rows(self) -> list[dict]:
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()]

    def test_each_mode_writes_family_and_digest(self) -> None:
        self.log.parent.mkdir()
        calls = (
            ("bash", "Bash", {"command": f"VAR={LEAK} git push --force origin main"}, "git push"),
            ("bash", "PowerShell", {"command": f"Get-Content {LEAK}.txt"}, "get-content"),
            ("edit", "Write", {"file_path": str(self.tmp / LEAK), "content": LEAK}, "sửa tệp"),
            ("mcp", "mcp__github__merge_pull_request", {"body": LEAK}, "mcp merge"),
        )
        for mode, tool, given, _want in calls:
            self.fire(mode, tool, given)
        rows = self.rows()
        self.assertEqual([r["families"] for r in rows], [[want] for *_rest, want in calls])
        self.assertEqual([r["digest"] for r in rows], [xt_denials.digest(tool, given) for _m, tool, given, _w in calls])
        self.assertEqual(rows[0]["decision"], "deny")
        self.assertEqual(list(rows[0]), [*self.OLD_KEYS, "families", "digest"])
        self.assertNotIn(LEAK, self.log.read_text(encoding="utf-8"))

    def test_gate_run_marks_its_rows(self) -> None:
        self.log.parent.mkdir()
        for value in ("", "1"):
            with unittest.mock.patch.dict(os.environ, {"XT_GATE_RUN": value}):
                self.fire("bash", "Bash", {"command": "ls"})
        self.assertEqual([r.get("gate") for r in self.rows()], [None, True])
        self.assertIn("\nexport XT_GATE_RUN=1\n", (ROOT / "scripts" / "dev-task.sh").read_text(encoding="utf-8"))

    def test_strict_rows_carry_the_reason_code(self) -> None:
        self.log.parent.mkdir()
        cases = ("git push --force origin main", "npm publish", "cat f.sh | mksh", "ls")
        for command in cases:
            self.fire("bash", "Bash", {"command": command})
        for command in cases:
            self.fire("bash", "Bash", {"command": command}, "strict")
        rows = [(r["decision"], r["code"]) for r in self.rows()]
        self.assertEqual([code for _d, code in rows[4:]], [code for _d, code in rows[:4]])
        self.assertEqual([d for d, _c in rows[4:]], ["deny", "ask", "deny", ""])
        self.assertEqual(rows[5], ("ask", "OTHER_ASK"))  # trước đây mã rỗng

    def test_lost_or_broken_module_keeps_decision_and_old_row(self) -> None:
        self.log.parent.mkdir()
        module = self.hooks / "guard_log.py"
        cases = (("bash", "Bash", {"command": "git push --force origin main"}), ("bash", "Bash", {"command": "ls"}))
        healthy = [self.fire(*case) for case in cases]
        self.assertEqual([h["decision"] for h in healthy], ["deny", ""])
        broken = (
            None,
            "",
            "def line(\n",
            "raise SystemExit(3)\n",
            "def line(row, payload):\n    raise OSError('x')\n",
            "def line(row, payload):\n    pass\n",
        )
        for text in broken:
            module.unlink(missing_ok=True)
            if text is not None:
                module.write_text(text, encoding="utf-8")
            self.log.unlink()
            with self.subTest(text=text):
                self.assertEqual([self.fire(*case) for case in cases], healthy)
                self.assertEqual([list(r) for r in self.rows()], [self.OLD_KEYS] * 2)

    def test_module_is_not_loaded_without_autopilot(self) -> None:
        mark = self.tmp / "loaded"
        (self.hooks / "guard_log.py").write_text(f"open({str(mark)!r}, 'w').close()\n", encoding="utf-8")
        self.fire("bash", "Bash", {"command": "ls"})
        self.assertFalse(mark.exists())
        self.log.parent.mkdir()
        self.fire("bash", "Bash", {"command": "ls"})
        self.assertTrue(mark.exists())

    def test_installed_with_the_guard(self) -> None:
        self.assertIn("guard_log.py", install.registered_hooks())

    def test_python_hooks_count_as_gate_config(self) -> None:
        """Đổi tệp Python mà hook nạp thì cổng commit chạy mọi lớp test (`gate_config_changed`)."""
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        text = (HOOKS / "pre-bash-guard.sh").read_text(encoding="utf-8")
        body = text[
            text.index("gate_config_changed() {") : text.index("\n}\n", text.index("gate_config_changed() {")) + 3
        ]
        names = sorted(n for n in install.registered_hooks() if n.endswith(".py"))
        self.assertLessEqual({"guard.py", "guard_log.py", "mcp_local.py", "pwsh_plain.py"}, set(names))
        shutil.rmtree(self.hooks)
        self.hooks.mkdir()
        for name, want in [*((n, 0) for n in names), ("khac.py", 1)]:
            path = self.hooks / name
            path.write_text("x = 1\n", encoding="utf-8")
            with self.subTest(name=name):
                got = subprocess.run(["bash", "-c", body + 'gate_config_changed "$1"', "_", str(self.tmp)])
                self.assertEqual(got.returncode, want)
            path.unlink()

    def test_other_hosts_write_family_and_digest(self) -> None:
        self.log.parent.mkdir()
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        self.enterContext(unittest.mock.patch.dict(os.environ, {"XT_GUARD_POLICY": ""}))
        cwd, push = str(self.tmp), "git push --force origin main"
        for tool, given in (
            ("bash", {"command": push}),
            ("bash", {"command": push}),
            ("write", {"file_path": "a.txt", "content": LEAK}),
        ):
            xt_adapter.run("grok", {"toolName": tool, "toolInput": given, "cwd": cwd, "sessionId": "S1"})
        rows = self.rows()
        self.assertEqual([r["families"] for r in rows], [["git push"], ["git push"], ["sửa tệp"]])
        self.assertEqual(rows[0]["digest"], xt_denials.digest("bash", {"command": push}))
        self.assertNotEqual(rows[0]["digest"], rows[2]["digest"])
        self.assertEqual(xt_denials.guard_stats(self.tmp, None)["retried"], 1)
        self.assertNotIn(LEAK, self.log.read_text(encoding="utf-8"))


class GuardStatsTest(unittest.TestCase):
    """T-5825: phần chặn của từng mã và tỷ lệ theo họ lệnh, số lần thử lại y nguyên; dòng cũ thiếu trường vẫn tính."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.tmp / ".autopilot").mkdir()

    def write(self, *rows: object) -> None:
        text = "\n".join(r if isinstance(r, str) else json.dumps(r) for r in rows)
        (self.tmp / ".autopilot" / xt_denials.GUARD_LOG).write_text(text + "\n", encoding="utf-8")

    @staticmethod
    def row(decision: str, code: str = "BUDGET", family: str = "git push", digest: str = "", **more: object) -> dict:
        return {
            "ts": 100,
            "session": "S1",
            "decision": decision,
            "code": code,
            "families": [family],
            "digest": digest,
        } | more

    def test_rates_by_code_and_family(self) -> None:
        old = {"ts": 100, "session": "S0", "mode": "bash", "decision": "deny", "code": "PUSH_MAIN"}
        self.write(
            self.row("deny"),
            self.row("deny", family="rm"),
            self.row("", "NONE"),
            self.row("", "NONE", families=["ls", "rm", "ls", 5, ""]),  # lệnh ghép tính một lần cho mỗi họ
            old,
            {"ts": 101, "session": ["lạ"], "decision": ["lạ"], "code": {}, "families": 7, "digest": []},
            "{hỏng",
            "[1]",
            {"ts": "x"},
        )
        got = xt_denials.guard_stats(self.tmp, None)
        self.assertEqual((got["decisions"], got["deny"], got["budget"], got["sessions"]), (6, 3, 2, 3))
        self.assertEqual((got["deny_rate"], got["budget_rate"], got["retried"]), (0.5, 0.3333, 0))
        self.assertEqual(
            list(got["by_code"].items()),
            [
                (
                    "BUDGET",
                    {"deny": 2, "total": 6, "rate": 0.3333},
                ),  # mẫu số là mọi quyết định, không phải số dòng của mã
                ("PUSH_MAIN", {"deny": 1, "total": 6, "rate": 0.1667}),
            ],
        )
        self.assertEqual(got["by_family"]["ls"], {"deny": 0, "total": 1, "rate": 0.0})
        self.assertEqual(got["by_family"]["rm"], {"deny": 1, "total": 2, "rate": 0.5})
        self.assertEqual(got["by_family"]["git push"], {"deny": 1, "total": 2, "rate": 0.5})
        self.assertEqual(got["by_family"][xt_denials.NO_FAMILY], {"deny": 1, "total": 2, "rate": 0.5})
        since = datetime.fromtimestamp(101, UTC)
        self.assertEqual(xt_denials.guard_stats(self.tmp, since)["decisions"], 1)

    def test_auto_mode_denials_are_summed_over_the_whole_ledger(self) -> None:
        empty = xt_denials.auto_stats(self.tmp)
        self.assertEqual((empty["total"], empty["first_at"], empty["sessions"]), (0, None, {}))
        base = {"schema": xt_denials.SCHEMA, "at": "2026-12-02", "session": "A", "agent": "main", "label": "X"}
        rows = [
            base,
            {**base, "at": "2026-12-01", "agent": "ab", "label": "", "kind": "unavailable"},
            {**base, "dup": True},
        ]
        path = self.tmp / ".autopilot" / xt_denials.FILE
        path.write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8")
        want = {"total": 2, "first_at": "2026-12-01", "last_at": "2026-12-02", "main": 1}
        want |= {"labels": {"X": 1, "unavailable": 1}, "sessions": {"A": 2}}
        self.assertEqual(xt_denials.guard_stats(self.tmp, None)["auto"], want)

    def test_rows_written_by_the_gate_do_not_skew_the_rates(self) -> None:
        """T-5776: bộ test gọi guard ở gốc repo từng làm tỷ lệ chặn của nhật ký thật lên 53 %."""
        stray = self.row("deny", digest="a", gate=True)
        self.write(self.row("", "NONE"), stray, stray)
        got = xt_denials.guard_stats(self.tmp, None)
        self.assertEqual((got["decisions"], got["deny"], got["retried"], got["gate_rows"]), (1, 0, 0, 2))
        self.assertEqual(got["by_session"], {"S1": {"deny": 0, "total": 1, "rate": 0.0}})
        self.assertEqual(xt_denials.guard_lines(got)[1:], ["  không tính 2 dòng do bộ test của cổng ghi"])

    def test_retry_counts_only_the_same_call_after_a_block(self) -> None:
        deny, ok = self.row("deny", digest="a"), self.row("", "NONE", digest="a")
        for want, rows in (
            (0, [deny]),
            (1, [deny, deny]),
            (2, [deny, deny, ok, ok]),  # lần cuối theo sau một lần được qua
            (1, [deny, self.row("deny", digest="b"), deny]),  # lời gọi khác xen giữa
            (0, [ok, deny]),
            (0, [deny, self.row("deny", digest="b")]),
            (0, [deny, {**deny, "session": "S2"}]),
            (0, [self.row("deny"), self.row("deny")]),  # không có băm
        ):
            with self.subTest(rows=rows):
                self.write(*rows)
                self.assertEqual(xt_denials.guard_stats(self.tmp, None)["retried"], want)

    def test_report_lines(self) -> None:
        empty = xt_denials.guard_lines(xt_denials.guard_stats(self.tmp, None))
        self.assertEqual(empty, ["Guard: 0 quyết định · chặn 0 (—) · BUDGET 0 (—) · 0 phiên (AUD-HAR-199)"])
        self.write(self.row("deny", digest="a"), self.row("deny", digest="a"), self.row("", "NONE", "ls"))
        lines = xt_denials.guard_lines(xt_denials.guard_stats(self.tmp, None))
        self.assertEqual(
            lines[1:4],
            [
                "  chặn theo mã, trên mọi quyết định: BUDGET 2/3 (67%)",
                "  chặn/tổng theo họ lệnh (lệnh ghép tính cho mọi họ có trong nó): git push 2/2 (100%)",
                "  bị chặn rồi thử lại y nguyên: 1 lần",
            ],
        )
        self.assertIn("không phải tỷ lệ chặn oan", lines[4])
        self.write(*(self.row("deny", f"M{i}") for i in range(xt_denials.TOP_ROWS + 2)))
        lines = xt_denials.guard_lines(xt_denials.guard_stats(self.tmp, None))
        self.assertTrue(lines[1].endswith("M4 1/7 (14%) · còn 2 nhóm (`--json`)"), lines[1])

    def test_loop_stats_prints_the_report(self) -> None:
        self.write(self.row("deny"))
        args = argparse.Namespace(json=False, all=True)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(xt._loop_stats(args, self.tmp), 0)
        self.assertIn(" git push 1/1 (100%)\n", out.getvalue())
        with (
            unittest.mock.patch.dict(sys.modules, {"xt_denials": None}),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(xt._loop_stats(args, self.tmp), 0)
        self.assertNotIn("Guard:", out.getvalue())

    def test_bench_label_names_the_case_set(self) -> None:
        counts = dict.fromkeys(("cases", "pass", "false_green", "false_red", "mismatch", "error"), 0)
        cover = {"required": 0, "covered": 0, "out_of_scope": 0, "uncovered": []}
        doc = {"revision": "", "groups": {"guard": counts}, "origins": {"adversarial-reviewer": 1}, "failures": []}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ab._bench_print({**counts, **doc, "coverage": cover})
        self.assertIn("· chặn oan trên tập ca 0 ·", out.getvalue())


if __name__ == "__main__":
    unittest.main()
