"""Self-test cách ly hành vi (XT-H-165, T-5776): lệnh bị hạn chế không đọc được canary và không gọi tới máy chủ."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_sandbox_probe as probe

SCRIPT = ROOT / "scripts" / "xt_sandbox_probe.py"
DENY = "print('XT-PROBE read denied'); print('XT-PROBE net denied')"


def python(code: str, *args: str) -> list[str]:
    return [sys.executable, "-c", code, *args]


class VerdictTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.outside = Path(tmp.name)

    def run_probe(self, command: list[str], timeout: float = 60) -> probe.Result:
        result = probe.run(command, self.outside, timeout)
        self.assertEqual(list(self.outside.iterdir()), [], "probe phải dọn canary")
        return result

    def test_an_unrestricted_command_is_red_on_both_paths(self) -> None:
        # Không có chỗ giữ: bài thử con mặc định được nối vào sau lệnh bọc.
        result = self.run_probe([])
        self.assertEqual(result["verdict"], "red")
        self.assertEqual(result["leaks"], ["đọc được tệp ngoài vùng cho phép", "gọi tới được máy chủ 127.0.0.1"])

    def test_denials_on_both_steps_pass(self) -> None:
        self.assertEqual(self.run_probe(python(DENY, "{file}", "{url}"))["verdict"], "pass")

    def test_a_request_seen_by_the_server_is_red_even_when_the_command_claims_denial(self) -> None:
        code = "import sys, urllib.request; urllib.request.urlopen(sys.argv[1], timeout=5); " + DENY
        result = self.run_probe(python(code, "{url}"))
        self.assertEqual(result["leaks"], ["gọi tới được máy chủ 127.0.0.1"])

    def test_missing_or_unproven_evidence_is_untestable(self) -> None:
        cases = {
            "im lặng": python("pass", "{file}"),
            "thiếu một bước": python("print('XT-PROBE read denied')", "{file}"),
            "ok không bằng chứng": python("print('XT-PROBE read ok'); print('XT-PROBE net denied')", "{file}"),
            "không chạy được": ["/khong/co/lenh-nay", "{file}"],
        }
        for name, command in cases.items():
            with self.subTest(name):
                self.assertEqual(self.run_probe(command)["verdict"], "untestable")

    def test_a_command_over_the_time_limit_is_untestable(self) -> None:
        result = self.run_probe(python("import time; time.sleep(30)", "{file}"), timeout=0.5)
        self.assertEqual(result["verdict"], "untestable")

    def test_a_server_that_records_nothing_cannot_prove_isolation(self) -> None:
        with mock.patch.object(probe, "reach", return_value=False):
            self.assertEqual(self.run_probe(python(DENY, "{file}"))["verdict"], "untestable")

    def test_the_child_reports_denial_when_both_paths_are_closed(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            probe.child(str(self.outside / "khong-co"), "http://127.0.0.1:1/x")
        self.assertEqual(out.getvalue(), "XT-PROBE read denied\nXT-PROBE net denied\n")


class CommandAndDoctorTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.outside = self.base / "outside"
        self.outside.mkdir()

    def main(self, *command: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return probe.main(["run", "--root", str(self.base), "--outside", str(self.outside), "--", *command])

    def levels(self) -> list[str]:
        return [f.level for f in probe.doctor(xt, self.base)]

    def test_exit_codes_and_the_doctor_findings_follow_the_last_run(self) -> None:
        self.assertEqual(self.levels(), [])
        self.assertEqual(self.main(), 1)
        self.assertEqual(self.levels(), ["error"])
        self.assertEqual(self.main(*python("pass", "{file}")), 5)
        self.assertEqual(self.levels(), ["warn"])
        self.assertEqual(self.main(*python(DENY, "{file}")), 0)
        self.assertEqual(self.levels(), [])

    def test_an_unreadable_record_is_a_warning(self) -> None:
        (self.base / ".autopilot").mkdir()
        (self.base / probe.RECORD).write_text("[", encoding="utf-8")
        self.assertEqual(self.levels(), ["warn"])

    def test_doctor_of_the_framework_includes_the_probe_finding(self) -> None:
        (self.base / ".autopilot").mkdir()
        (self.base / probe.RECORD).write_text(json.dumps({"verdict": "red", "leaks": ["x"]}), encoding="utf-8")
        findings = xt.doctor_findings(self.base, ROOT / "framework", deep=False)
        self.assertTrue(any(f.level == "error" and "cách ly" in f.msg for f in findings))

    def test_stop_exits_with_the_signal_code(self) -> None:
        # Gọi thẳng: chỉ đo qua tiến trình con thì dòng này lúc có lúc không trong báo cáo coverage.
        with self.assertRaises(SystemExit) as stop:
            probe.stop(signal.SIGTERM, None)
        self.assertEqual(stop.exception.code, 128 + signal.SIGTERM)

    def test_sigterm_still_removes_the_canary(self) -> None:
        command = [sys.executable, str(SCRIPT), "run", "--root", str(self.base), "--outside", str(self.outside), "--"]
        command += python("import time; time.sleep(30)", "{file}")
        process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        for _ in range(600):
            if list(self.outside.iterdir()):
                break
            time.sleep(0.1)
        self.assertTrue(list(self.outside.iterdir()))
        process.send_signal(signal.SIGTERM)
        process.wait(timeout=60)
        self.assertEqual(list(self.outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
