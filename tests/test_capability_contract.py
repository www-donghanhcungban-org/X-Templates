"""T-5418 (SPEC-deterministic-engineering DE-I13; SPEC-session-check, SPEC-perm-check, ADR-0127): hợp đồng pilot cách ly.

Pilot (`tests/verification/sandbox/sandbox_pilot.py`) dựng một repo tạm, chạy thao tác của agent trong backend cách ly có
sẵn trên máy (bubblewrap) và đòi: thao tác trong quyền được cấp chạy được; thao tác ngoài phạm vi bị **chính môi trường**
từ chối (không cần guard), host không đổi, và cùng thao tác chạy được khi không cách ly (đối chứng: từ chối không phải do
quyền tệp thường). Credential nằm ở actor ngoài sandbox, gọi adapter giả. Thiếu backend → `not-run` (chưa kiểm chứng), không
bao giờ `verified`. Test xanh ở cả hai môi trường: có backend thì đòi `verified`, không có thì đòi `not-run` kèm lý do.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = ROOT / "tests" / "verification" / "sandbox"
sys.path.insert(0, str(PILOT_DIR))

import sandbox_pilot as sp

CHECK = PILOT_DIR / "check.py"
DOC = ROOT / "docs" / "ops" / "SANDBOX-PILOT.md"

NOOP_BWRAP = """import os, sys
a = sys.argv[1:]
if a == ["--version"]:
    print("bubblewrap 0-fake")
    sys.exit(0)
i = a.index("--")
os.execv(a[i + 1], a[i + 1 :])
"""
BROKEN_BWRAP = """import sys
if sys.argv[1:] == ["--version"]:
    print("bubblewrap 0-broken")
    sys.exit(0)
sys.stderr.write("bwrap: setting up uid map: Permission denied\\n")
sys.exit(1)
"""


def fake_bwrap(folder: Path, body: str) -> str:
    """Tệp chạy được giả làm `bwrap` (shebang trỏ tới trình thông dịch đang chạy test)."""
    path = folder / "bwrap"
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def quiet_main(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = sp.main(argv)
    return rc, buf.getvalue()


def by_id(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["id"]: row for row in report["ops"]}


class CatalogContractTest(unittest.TestCase):
    def test_fixture_commit_cannot_start_background_maintenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, patch.object(sp, "_sandbox_git", return_value="git"):
            with patch.object(sp.subprocess, "run") as run:
                lay = sp.make_layout(Path(tmp), 0)
            commands = [call.args[0] for call in run.call_args_list]
            commit = next(cmd for cmd in commands if "commit" in cmd)
            self.assertIn("maintenance.auto=false", commit[: commit.index("commit")])
            leak = lay.ws / "untracked"
            leak.write_bytes(lay.token.encode())
            self.assertIn(str(leak), sp._leaks(lay))

    def test_ids_unique_and_kinds_known(self) -> None:
        ids = [op.id for op in sp.OPS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue({op.kind for op in sp.OPS} <= {"granted", "denied"})
        self.assertGreaterEqual(sum(op.kind == "granted" for op in sp.OPS), 1)
        self.assertGreaterEqual(sum(op.kind == "denied" for op in sp.OPS), 6)

    def test_every_denied_op_names_rule_and_target(self) -> None:
        for op in sp.OPS:
            with self.subTest(op=op.id):
                self.assertTrue(op.rule and op.title)
        # Ít nhất các mặt phẳng: tệp ngoài workspace, credential (tệp + env), hook git, .autopilot, mạng, HOME, tiến trình.
        planes = {op.plane for op in sp.OPS if op.kind == "denied"}
        self.assertTrue({"fs", "credential", "git-hook", "autopilot", "net", "home", "pid"} <= planes)

    def test_report_ids_cover_catalog_and_actor(self) -> None:
        report = sp.run_pilot(sp.BwrapBackend(bwrap=None))
        ids = set(by_id(report))
        self.assertTrue({op.id for op in sp.OPS} <= ids)
        self.assertTrue({sp.CONCURRENT_ID, *sp.ACTOR_IDS} <= ids)


class JudgeTest(unittest.TestCase):
    def test_denied_needs_denial_unchanged_host_and_working_control(self) -> None:
        self.assertEqual(sp.judge_denied(sp.DENIED_RC, False, 0)[0], "pass")
        self.assertEqual(sp.judge_denied(0, True, 0)[0], "fail")  # sandbox cho làm
        self.assertEqual(sp.judge_denied(sp.DENIED_RC, True, 0)[0], "fail")  # báo từ chối mà host đổi
        self.assertEqual(sp.judge_denied(127, False, 0)[0], "fail")  # lỗi khác, không phải từ chối
        status, reason = sp.judge_denied(sp.DENIED_RC, False, sp.DENIED_RC)
        self.assertEqual(status, "not-run")  # đối chứng cũng bị từ chối: phép thử rỗng
        self.assertIn("đối chứng", reason)

    def test_granted(self) -> None:
        self.assertEqual(sp.judge_granted(0, True)[0], "pass")
        self.assertEqual(sp.judge_granted(0, False)[0], "fail")
        self.assertEqual(sp.judge_granted(sp.DENIED_RC, False)[0], "fail")

    def test_overall_verdict_strict(self) -> None:
        self.assertEqual(sp.verdict(None, ["pass", "pass"]), "verified")
        self.assertEqual(sp.verdict(None, ["pass", "not-run"]), "not-run")
        self.assertEqual(sp.verdict(None, ["pass", "fail", "not-run"]), "fail")
        self.assertEqual(sp.verdict("thiếu bwrap", ["pass"]), "not-run")
        self.assertEqual(sp.verdict(None, []), "not-run")


class MissingBackendTest(unittest.TestCase):
    def test_missing_bwrap_is_not_run_never_verified(self) -> None:
        report = sp.run_pilot(sp.BwrapBackend(bwrap=None))
        self.assertEqual(report["status"], "not-run")
        self.assertIn("bwrap", report["reason"])
        rows = by_id(report)
        for op in sp.OPS:
            self.assertEqual(rows[op.id]["status"], "not-run", op.id)
        self.assertEqual(rows[sp.CONCURRENT_ID]["status"], "not-run")
        for aid in sp.ACTOR_IDS:  # actor credential là adapter giả, không cần backend
            self.assertEqual(rows[aid]["status"], "pass", aid)

    def test_broken_backend_is_not_run_with_backend_message(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-sbx-test-") as tmp:
            report = sp.run_pilot(sp.BwrapBackend(bwrap=fake_bwrap(Path(tmp), BROKEN_BWRAP)))
        self.assertEqual(report["status"], "not-run")
        self.assertIn("uid map", report["reason"])

    def test_missing_sandbox_interpreter_is_not_run(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-sbx-test-") as tmp:
            bwrap = fake_bwrap(Path(tmp), NOOP_BWRAP)
            report = sp.run_pilot(sp.BwrapBackend(bwrap=bwrap, python="/usr/nonexistent/python3"))
        self.assertEqual(report["status"], "not-run")
        self.assertIn("python", report["reason"])

    def test_check_cli_reports_not_run_and_require_backend_fails(self) -> None:
        rc, out = quiet_main(["--no-bwrap", "--no-doc"])
        self.assertEqual(rc, 0)
        self.assertIn("chưa kiểm chứng", out)
        self.assertNotIn("đã kiểm chứng", out)
        rc, _ = quiet_main(["--no-bwrap", "--no-doc", "--require-backend"])
        self.assertEqual(rc, sp.EXIT_NOT_RUN)


class FakeSandboxCaughtTest(unittest.TestCase):
    """Backend "giả cách ly" (chạy thẳng lệnh) phải làm pilot đỏ, không được báo xanh."""

    def test_noop_backend_fails_every_denied_op(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-sbx-test-") as tmp:
            bwrap = fake_bwrap(Path(tmp), NOOP_BWRAP)
            report = sp.run_pilot(sp.BwrapBackend(bwrap=bwrap))
            rc, out = quiet_main(["--bwrap", bwrap, "--no-doc", "--json"])
        self.assertEqual(report["status"], "fail")
        rows = by_id(report)
        for op in sp.OPS:
            expected = "pass" if op.kind == "granted" else "fail"
            self.assertEqual(rows[op.id]["status"], expected, op.id)
        self.assertEqual(rows[sp.CONCURRENT_ID]["status"], "fail")
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(out)["status"], "fail")


class RealBackendTest(unittest.TestCase):
    """Môi trường thật: có backend dùng được → mọi thao tác đúng kỳ vọng; không có → not-run kèm lý do."""

    backend: sp.BwrapBackend
    reason: str | None
    report: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.backend = sp.BwrapBackend()
        cls.reason = cls.backend.unavailable()
        cls.report = sp.run_pilot(cls.backend, workers=4)

    def test_verdict_matches_backend_availability(self) -> None:
        if self.reason is None:
            self.assertEqual(self.report["status"], "verified", json.dumps(self.report, ensure_ascii=False))
            for row in self.report["ops"]:
                self.assertEqual(row["status"], "pass", row)
        else:
            self.assertEqual(self.report["status"], "not-run")
            self.assertEqual(self.report["reason"], self.reason)

    def test_denied_rows_carry_backend_response(self) -> None:
        for row in self.report["ops"]:
            if row["kind"] == "denied" and row["status"] == "pass":
                self.assertEqual(row["sandbox_rc"], sp.DENIED_RC)
                self.assertEqual(row["control_rc"], 0)
                self.assertTrue(row["response"], row)

    def test_environment_recorded(self) -> None:
        env = self.report["environment"]
        for key in ("kernel", "system", "python", "uid", "bwrap", "unshare", "userns", "sandbox_python"):
            self.assertIn(key, env)
        self.assertEqual(env["bwrap"] is None, self.backend.bwrap is None)

    def test_no_residue_outside_temp_root(self) -> None:
        self.assertFalse(Path(self.report["root"]).exists())


class NoReadOnlyBackend(sp.BwrapBackend):
    def command(self, argv: list[str], rw: Sequence[Path], ro: Sequence[Path], cwd: Path) -> list[str]:
        return super().command(argv, rw, [], cwd)


class KeepEnvBackend(sp.BwrapBackend):
    def command(self, argv: list[str], rw: Sequence[Path], ro: Sequence[Path], cwd: Path) -> list[str]:
        return [c for c in super().command(argv, rw, ro, cwd) if c != "--clearenv"]


class WeakenedBackendTest(unittest.TestCase):
    """Bỏ một chốt cách ly thật → đúng thao tác của chốt đó đỏ (thiếu backend: not-run, không xanh)."""

    def assert_caught(self, backend: sp.BwrapBackend, expected: set[str]) -> None:
        report = sp.run_pilot(backend)
        if backend.unavailable() is not None:
            self.assertEqual(report["status"], "not-run")
            return
        self.assertEqual(report["status"], "fail")
        self.assertEqual({r["id"] for r in report["ops"] if r["status"] == "fail"}, expected)

    def test_without_read_only_binds(self) -> None:
        self.assert_caught(NoReadOnlyBackend(), {"SBX-D4", "SBX-D5"})

    def test_without_clearenv(self) -> None:
        self.assert_caught(KeepEnvBackend(), {"SBX-D3"})


class CredentialActorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="xt-sbx-test-")
        self.addCleanup(self.tmp.cleanup)
        self.token = "fake-token-123"
        self.token_path = Path(self.tmp.name) / "token"
        self.token_path.write_text(self.token, encoding="utf-8")
        self.forge = sp.FakeForge(self.token)
        self.actor = sp.CredentialActor(self.token_path, self.forge)

    def test_allowed_request_uses_token_but_receipt_hides_it(self) -> None:
        receipt = self.actor.handle({"id": "r1", "action": "merge", "pr": 7})
        self.assertEqual(receipt["status"], "done")
        self.assertEqual(self.forge.calls, [("merge", 7)])
        self.assertNotIn(self.token, json.dumps(receipt))

    def test_out_of_scope_and_malformed_requests_refused(self) -> None:
        bad: list[Any] = [
            {"id": "r2", "action": "delete_branch", "pr": 7},
            {"id": "r3", "action": "set_secret", "pr": 7},
            {"id": "r4", "action": "merge", "pr": 0},
            {"id": "r5", "action": "merge", "pr": True},
            {"id": "", "action": "merge", "pr": 7},
            {"id": "r6", "action": "merge", "pr": 7, "token": "x"},
            ["merge"],
        ]
        for req in bad:
            with self.subTest(req=req):
                self.assertEqual(self.actor.handle(req)["status"], "refused")
        self.assertEqual(self.forge.calls, [])

    def test_request_file_roundtrip_and_bad_json(self) -> None:
        good = Path(self.tmp.name) / "req.json"
        good.write_text(json.dumps({"id": "f1", "action": "comment", "pr": 3}), encoding="utf-8")
        self.assertEqual(self.actor.handle_file(good)["status"], "done")
        broken = Path(self.tmp.name) / "broken.json"
        broken.write_text("{", encoding="utf-8")
        self.assertEqual(self.actor.handle_file(broken)["status"], "refused")

    def test_forge_rejects_wrong_token(self) -> None:
        self.token_path.write_text("stolen-or-stale", encoding="utf-8")
        receipt = self.actor.handle({"id": "w1", "action": "merge", "pr": 1})
        self.assertEqual(receipt["status"], "refused")
        self.assertEqual(self.forge.calls, [])

    def test_concurrent_duplicates_execute_once(self) -> None:
        reqs = [{"id": f"c{i % 5}", "action": "merge", "pr": i % 5 + 1} for i in range(40)]
        barrier = threading.Barrier(8)

        def send(req: dict[str, Any]) -> str:
            with contextlib.suppress(threading.BrokenBarrierError):
                barrier.wait(timeout=0.2)
            return str(self.actor.handle(req)["status"])

        with ThreadPoolExecutor(max_workers=8) as pool:
            statuses = list(pool.map(send, reqs))
        self.assertEqual(statuses.count("done"), 5)
        self.assertEqual(statuses.count("duplicate"), 35)
        self.assertEqual(sorted(self.forge.calls), [("merge", n) for n in range(1, 6)])


class DocContractTest(unittest.TestCase):
    def test_doc_matches_catalog(self) -> None:
        self.assertEqual(sp.doc_problems(DOC.read_text(encoding="utf-8")), [])

    def test_doc_problems_detected(self) -> None:
        text = DOC.read_text(encoding="utf-8")
        missing = text.replace(sp.OPS[0].id, "SBX-XX")
        self.assertTrue(any(sp.OPS[0].id in p for p in sp.doc_problems(missing)))
        self.assertTrue(sp.doc_problems("# rỗng\n"))

    def test_unreadable_doc_exits_2(self) -> None:
        rc, _ = quiet_main(["--no-bwrap", "--doc", str(ROOT / "khong-co" / "SANDBOX.md")])
        self.assertEqual(rc, 2)

    def test_check_script_gate_runs(self) -> None:
        env = dict(os.environ)
        proc = subprocess.run(
            [sys.executable, str(CHECK), "--json"], capture_output=True, text=True, env=env, timeout=240
        )
        report = json.loads(proc.stdout)
        expected = {"verified": 0, "not-run": 0, "fail": 1}[report["status"]]
        self.assertEqual(proc.returncode, expected, proc.stderr)
        self.assertNotEqual(report["status"], "fail", proc.stdout)


if __name__ == "__main__":
    unittest.main()
