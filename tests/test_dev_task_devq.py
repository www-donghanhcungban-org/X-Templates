"""`scripts/dev-task.sh` xếp hàng task nặng qua DevQueue (`devq run`), tắt/bỏ qua được và fail-open.
`devq` giả trên PATH: ghi argv vào tệp, trả lời `status --json` theo FAKE_DEVQ_STATUS_RC. Dự án giả trong thư mục tạm."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = "bash sh dirname basename grep sed awk tail head mktemp tee rm cat sort ls sleep touch env date"
FAKE_DEVQ = (
    '#!/bin/sh\nif [ "$1" = status ]; then exit "${FAKE_DEVQ_STATUS_RC:-0}"; fi\n'
    'printf "%s\\n" "$*" >>"$FAKE_DEVQ_LOG"\nexit 0\n'
)
HEAVY = ("gate", "gate-fast", "gate-par", "test", "test-shard", "test-combine", "test-weights", "e2e")


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class DevTaskDevqTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.tmp / "scripts").mkdir()
        self.script = self.tmp / "scripts" / "dev-task.sh"
        shutil.copy(ROOT / "scripts" / "dev-task.sh", self.script)
        (self.tmp / "xt.yaml").write_text("test: echo RAN-TEST\nlint: echo RAN-LINT\n", encoding="utf-8")
        self.bin = self.tmp / ".bin"
        self.bin.mkdir()
        for tool in TOOLS.split():
            path = shutil.which(tool)
            if path:
                (self.bin / tool).symlink_to(path)
        (self.bin / "devq").write_text(FAKE_DEVQ, encoding="utf-8")
        (self.bin / "devq").chmod(0o755)
        self.log = self.tmp / "devq.log"

    def env(self, **extra: str) -> dict[str, str]:
        env = {
            "PATH": str(self.bin),
            "HOME": str(self.tmp),
            "CLAUDE_PROJECT_DIR": str(self.tmp),
            "XT_HISTORY": "off",
            "FAKE_DEVQ_LOG": str(self.log),
            **extra,
        }
        env.update({k: v for k, v in os.environ.items() if k.startswith("COVERAGE")})
        return env

    def dt(self, *args: str, **extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [shutil.which("bash") or "bash", str(self.script), *args],
            capture_output=True,
            text=True,
            cwd=self.tmp,
            env=self.env(**extra),
            timeout=120,
        )

    def calls(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def assertDirect(self, r: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls(), [], "không được gọi `devq run`")
        self.assertIn("RAN-TEST", r.stdout)

    def test_heavy_task_routed_through_devq(self):
        r = self.dt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls(), [f"run --memory 8G --timeout 1800 -- {self.script} test"])
        self.assertNotIn("RAN-TEST", r.stdout)  # devq giả không chạy lệnh con
        self.assertIn("xếp hàng 'test' qua DevQueue", r.stderr)

    def test_every_heavy_task_is_queued_with_its_args(self):
        for task in HEAVY:
            with self.subTest(task=task):
                self.log.unlink(missing_ok=True)
                self.assertEqual(self.dt(task, "1", "4").returncode, 0)
                self.assertEqual(self.calls(), [f"run --memory 8G --timeout 1800 -- {self.script} {task} 1 4"])

    def test_relative_script_path_made_absolute(self):
        subprocess.run(
            ["bash", "scripts/dev-task.sh", "test"], cwd=self.tmp, env=self.env(), check=True, capture_output=True
        )
        self.assertEqual(self.calls(), [f"run --memory 8G --timeout 1800 -- {self.tmp}/scripts/dev-task.sh test"])

    def test_memory_and_timeout_overridable(self):
        self.dt("test", XT_DEVQ_MEMORY="2G", XT_DEVQ_TIMEOUT="60")
        self.assertEqual(self.calls(), [f"run --memory 2G --timeout 60 -- {self.script} test"])

    def test_light_task_not_queued(self):
        r = self.dt("lint")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls(), [])
        self.assertIn("RAN-LINT", r.stdout)

    def test_bypasses(self):
        for name, extra in (
            ("ci", {"CI": "1"}),
            ("already-in-job", {"DEVQUEUE_JOB_ID": "x"}),
            ("opt-out", {"XT_DEVQ": "off"}),
            ("daemon-down", {"FAKE_DEVQ_STATUS_RC": "1"}),
        ):
            with self.subTest(case=name):
                self.assertDirect(self.dt("test", **extra))

    def test_no_devq_on_path_runs_directly(self):
        (self.bin / "devq").unlink()
        self.assertDirect(self.dt("test"))


if __name__ == "__main__":
    unittest.main()
