"""Test coding fixture: ghép helper mới với các đoạn chuyển trạng thái của xt.py đã đọc qua API.

Fixture tái tạo lock/atomic write cục bộ; không phải full suite hay guard của X-Templates.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from xt_stage_requests import ReopenRequest, RequestError, cmd, reopen


class StageError(Exception):
    pass


SHA = "a" * 40


def _stage_revision(led):
    return hashlib.sha256(json.dumps(led, sort_keys=True).encode()).hexdigest() if led is not None else None


def _stage_expected(led, revision):
    if revision is not None and revision != _stage_revision(led):
        raise StageError("revision sổ giai đoạn đã đổi; đọc lại `stage status --json` rồi thử lại")
    return led


def _stage_event(led, kind, **extra):
    led["history"].append({"event": kind, "cycle": led["cycle"], "stage": led["stage"], "at": "2026-12-08", **extra})


def _stage_reopen(led, reason):
    if led is None or led["status"] != "awaiting_approval":
        raise StageError("chỉ mở lại giai đoạn đang chờ duyệt")
    led.update(status="active", submitted=None)
    _stage_event(led, "reopen", reason=reason)
    return led


class StageRequestsTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.base / "STAGE.json"
        self.lock = threading.Lock()
        self.writes = 0
        self.fail_write = False
        self.core = ModuleType("core_fixture")
        self.core.StageError = StageError
        self.core._stage_revision = _stage_revision
        self.core._stage_expected = _stage_expected
        self.core._stage_reopen = _stage_reopen
        self.core.update_stage = self.update_stage
        self.before = {
            "schema": 1,
            "cycle": "C-001",
            "stage": 1,
            "status": "awaiting_approval",
            "submitted": {"sha": SHA},
            "history": [
                {"event": "init", "cycle": "C-001", "stage": 1},
                {"event": "submit", "cycle": "C-001", "stage": 1, "sha": SHA},
            ],
        }
        self.path.write_text(json.dumps(self.before), encoding="utf-8")
        self.request = ReopenRequest("req-001", _stage_revision(self.before), "sửa MVP")

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else None

    def update_stage(self, base, fn):
        self.assertEqual(base, self.base)
        with self.lock:
            new = fn(self.read())
            if self.fail_write:
                raise OSError("fixture simulated failure before replace")
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(new), encoding="utf-8")
            tmp.replace(self.path)
            self.writes += 1
            return new

    def run_request(self, request=None):
        return reopen(self.core, self.base, self.request if request is None else request)

    def test_new_request_writes_once_and_records_receipt(self):
        out = self.run_request()
        self.assertEqual(self.writes, 1)
        self.assertEqual(self.read()["status"], "active")
        self.assertEqual(self.read()["history"][-1]["request"], self.request.metadata())
        self.assertEqual(out["current_revision"], _stage_revision(self.read()))
        self.assertEqual(out["outcome"], "applied")
        self.assertFalse(out["replayed"])
        self.assertNotIn("history", out)
        self.assertNotIn("reason", out)

    def test_replay_no_write_same_receipt_identity(self):
        first = self.run_request()
        before = self.path.read_bytes()
        second = self.run_request()
        self.assertTrue(second["replayed"])
        self.assertEqual(first, {**second, "replayed": False})
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.writes, 1)

    def test_replay_after_new_submission_never_reopens_again(self):
        first = self.run_request()
        led = self.read()
        led.update(status="awaiting_approval", submitted={"sha": SHA})
        _stage_event(led, "submit", sha=SHA)
        self.path.write_text(json.dumps(led), encoding="utf-8")
        out = self.run_request()
        self.assertTrue(out["replayed"])
        self.assertEqual(out["event_index"], first["event_index"])
        self.assertNotEqual(out["current_revision"], first["current_revision"])
        self.assertEqual(self.read(), led)
        self.assertEqual(self.writes, 1)

    def test_reuse_id_changed_payload_or_revision_refused(self):
        self.run_request()
        before = self.path.read_bytes()
        for request in (
            ReopenRequest(self.request.request_id, self.request.expected_revision, "khác"),
            ReopenRequest(self.request.request_id, _stage_revision(self.read()), self.request.reason),
        ):
            with self.subTest(request=request), self.assertRaisesRegex(RequestError, "đã dùng"):
                self.run_request(request)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.writes, 1)

    def test_new_id_stale_revision_refused(self):
        self.run_request()
        with self.assertRaisesRegex(StageError, "revision"):
            self.run_request(ReopenRequest("new", self.request.expected_revision, "sửa"))
        self.assertEqual(self.writes, 1)

    def test_new_id_current_revision_does_not_override_state_guard(self):
        self.run_request()
        with self.assertRaisesRegex(StageError, "chờ duyệt"):
            self.run_request(ReopenRequest("new", _stage_revision(self.read()), "sửa"))
        self.assertEqual(self.writes, 1)

    def test_missing_ledger_never_creates_state(self):
        self.path.unlink()
        with self.assertRaisesRegex(StageError, "revision"):
            self.run_request()
        self.assertFalse(self.path.exists())
        self.assertEqual(self.writes, 0)

    def test_concurrent_same_request_only_one_write(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.run_request(), range(16)))
        self.assertEqual(self.writes, 1)
        self.assertEqual(sum(not result["replayed"] for result in results), 1)
        self.assertEqual(len({result["event_index"] for result in results}), 1)

    def test_concurrent_different_ids_same_revision_only_one_wins(self):
        def invoke(i):
            try:
                return self.run_request(ReopenRequest(f"req-{i}", self.request.expected_revision, "sửa"))
            except StageError:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(invoke, range(16)))
        self.assertEqual(self.writes, 1)
        self.assertEqual(sum(result is not None for result in results), 1)

    def test_write_failure_never_reports_applied_retry_succeeds(self):
        self.fail_write = True
        with self.assertRaises(OSError):
            self.run_request()
        self.assertEqual(self.read(), self.before)
        self.assertEqual(self.writes, 0)
        self.fail_write = False
        self.assertFalse(self.run_request()["replayed"])
        self.assertEqual(self.writes, 1)

    def test_duplicate_receipt_ids_refused_even_when_retry_matches(self):
        self.run_request()
        led = self.read()
        event = copy.deepcopy(led["history"][-1])
        led["history"].extend([{"event": "submit", "cycle": "C-001", "stage": 1, "sha": SHA}, event])
        self.path.write_text(json.dumps(led), encoding="utf-8")
        with self.assertRaisesRegex(RequestError, "nhiều lần"):
            self.run_request()
        self.assertEqual(self.read(), led)
        self.assertEqual(self.writes, 1)

    def test_malformed_receipt_refused(self):
        self.run_request()
        for meta in (
            None,
            {},
            {**self.request.metadata(), "schema": True},
            {**self.request.metadata(), "schema": 2},
            {**self.request.metadata(), "id": []},
        ):
            led = self.read()
            led["history"][-1]["request"] = meta
            self.path.write_text(json.dumps(led), encoding="utf-8")
            with self.subTest(meta=meta), self.assertRaises(RequestError):
                self.run_request()
            self.assertEqual(self.read(), led)
        self.assertEqual(self.writes, 1)

    def test_wrong_operation_receipt_refused(self):
        led = self.read()
        led["history"][-1]["request"] = self.request.metadata()
        self.path.write_text(json.dumps(led), encoding="utf-8")
        with self.assertRaisesRegex(RequestError, "operation"):
            self.run_request()
        self.assertEqual(self.writes, 0)

    def invoke_cli(self, **overrides):
        values = {
            "request_id": self.request.request_id,
            "expect_revision": self.request.expected_revision,
            "reason": self.request.reason,
        }
        args = argparse.Namespace(**(values | overrides))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cmd(self.core, args, self.base)
        return rc, out.getvalue(), err.getvalue()

    def test_cli_receipt_and_replay(self):
        rc, out, err = self.invoke_cli()
        self.assertEqual((rc, err), (0, ""))
        self.assertFalse(json.loads(out)["replayed"])
        rc, out, err = self.invoke_cli()
        self.assertEqual((rc, err), (0, ""))
        self.assertTrue(json.loads(out)["replayed"])
        self.assertEqual(self.writes, 1)

    def test_cli_missing_revision_and_stale_revision(self):
        for revision in (None, "0" * 64):
            with self.subTest(revision=revision):
                rc, out, err = self.invoke_cli(expect_revision=revision)
                self.assertEqual((rc, out), (2, ""))
                self.assertIn("revision", err)
        self.assertEqual(self.writes, 0)

    def test_cli_write_failure_returns_no_receipt(self):
        self.fail_write = True
        rc, out, err = self.invoke_cli()
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("fixture simulated failure", err)
        self.assertEqual(self.read(), self.before)
        self.assertEqual(self.writes, 0)

    def test_request_validation(self):
        for invalid in ("", "-x", "a/b", "a\n", "á", "x" * 65, None):
            with self.subTest(invalid=invalid), self.assertRaises(RequestError):
                ReopenRequest(invalid, self.request.expected_revision, "sửa")
        for invalid in (None, "", "a" * 63, "A" * 64, "x" * 64):
            with self.subTest(invalid=invalid), self.assertRaises(RequestError):
                ReopenRequest("valid", invalid, "sửa")
        with self.assertRaises(RequestError):
            ReopenRequest("valid", self.request.expected_revision, None)
        self.assertEqual(ReopenRequest("a" * 64, "0" * 64, "").request_id, "a" * 64)


if __name__ == "__main__":
    unittest.main()
