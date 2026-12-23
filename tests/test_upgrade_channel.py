"""Kênh tự nâng bản khi dự án chưa có secret (R-72): lượt chạy xanh và nói cách nâng, `doctor` nói kênh đang tắt."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_distribution as dist

WORKFLOW = ROOT / "framework" / "templates" / "xt-upgrade.yml"
COMMAND = "python3 .xtemplates/scripts/xt.py upgrade open-pr"
STUB = """import os, sys
print(os.environ.get("STUB_" + sys.argv[2].upper().replace("-", "_") + "_OUT", ""))
open("calls.txt", "a").write(sys.argv[2] + "\\n")
sys.exit(int(os.environ.get("STUB_" + sys.argv[2].upper().replace("-", "_") + "_RC", "0")))
"""


def run_block(text: str, name_prefix: str) -> str:
    """Script `run: |` của bước có `name:` bắt đầu bằng `name_prefix` (`name` có thể đứng sau `id`)."""
    pattern = rf"name: {re.escape(name_prefix)}.*?^        run: \|\n(.*?)(?=^      - |\Z)"
    found = re.search(pattern, text, re.S | re.M)
    assert found, f"không thấy bước {name_prefix!r}"
    return textwrap.dedent(found[1])


@unittest.skipIf(shutil.which("bash") is None or os.name == "nt", "cần bash POSIX")
class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        scripts = self.root / ".xtemplates" / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "xt.py").write_text(STUB)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text('#!/bin/sh\necho "gh $*" >> calls.txt\n')
        (bin_dir / "gh").chmod(0o755)
        text = WORKFLOW.read_text(encoding="utf-8")
        self.check = run_block(text, "Chọn tag")
        self.publish = run_block(text, "Mở hoặc cập nhật PR")

    def run_job(self, **env: str) -> tuple[int, str, str, list[str]]:
        """(exit của job, output của bước `check`, summary, lệnh đã gọi); bước sau chỉ chạy khi `ready=true`."""
        for name in ("output", "summary", "calls.txt"):
            (self.root / name).write_text("")
        base = {
            "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "RUNNER_TEMP": str(self.root),
            "GITHUB_OUTPUT": str(self.root / "output"),
            "GITHUB_STEP_SUMMARY": str(self.root / "summary"),
            "GH_TOKEN": "",
        }
        for script in (self.check, self.publish):
            done = subprocess.run(
                ["bash", "-eu", "-c", script], cwd=self.root, env=base | env, capture_output=True, text=True
            )
            output = (self.root / "output").read_text()
            if done.returncode or "ready=true" not in output:
                break
        calls = (self.root / "calls.txt").read_text().splitlines()
        return done.returncode, output, (self.root / "summary").read_text(encoding="utf-8"), calls

    def test_missing_key_reports_new_version_and_stays_green(self):
        rc, _, summary, calls = self.run_job(STUB_CHECK_RC="10", STUB_CHECK_OUT="v9.8.7")
        self.assertEqual(rc, 0)
        self.assertIn("v9.8.7", summary)
        self.assertIn(COMMAND, summary)
        self.assertIn("XT_STEWARD_TOKEN", summary)
        self.assertEqual(calls, ["check"])  # không `gh`, không mở PR

    def test_missing_key_reports_a_withdrawn_pr_too(self):
        note = "PR #7 nâng khung v1.0.1 trỏ bản đã thu hồi; open-pr đóng PR này."
        rc, _, summary, _ = self.run_job(STUB_CHECK_RC="10", STUB_CHECK_OUT=note)
        self.assertEqual(rc, 0)
        self.assertIn(note, summary)

    def test_with_key_opens_the_pr_and_a_failed_upgrade_stays_red(self):
        rc, _, summary, calls = self.run_job(STUB_CHECK_RC="10", GH_TOKEN="x")
        self.assertEqual((rc, summary), (0, ""))
        self.assertEqual(calls, ["check", "gh auth setup-git --hostname github.com", "open-pr"])
        rc, *_ = self.run_job(STUB_CHECK_RC="10", GH_TOKEN="x", STUB_OPEN_PR_RC="3")
        self.assertEqual(rc, 3)

    def test_nothing_to_do_and_real_errors_keep_their_colour(self):
        for code, expected in (("0", 0), ("11", 0), ("3", 3), ("1", 1), ("2", 2)):
            with self.subTest(code=code):
                rc, output, summary, _ = self.run_job(STUB_CHECK_RC=code)
                self.assertEqual((rc, output, summary), (expected, "", ""))


class DoctorTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        subprocess.run(["git", "init", "-q", str(self.base)], check=True)
        self.git("remote", "add", "origin", "https://github.com/test/project.git")
        workflow = self.base / dist.CHANNEL_WORKFLOW
        workflow.parent.mkdir(parents=True)
        workflow.write_text("name: x\n")
        self.repo: list[str] | None = []
        self.org: list[str] | None = []
        self.paths: list[str] = []
        self.enterContext(mock.patch.object(xt, "_gh_api", self.api))

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.base), *args], check=True, env=dist.repo_env(os.environ))

    def api(self, path: str, paginate: bool = False, timeout: float = 0, host: str = "") -> list[Any]:
        self.paths.append(path)
        names = self.org if "organization-secrets" in path else self.repo
        if names is None:
            raise xt.PrInputError("HTTP 403")
        return [{"total_count": len(names), "secrets": [{"name": name} for name in names]}]

    def found(self) -> list[Any]:
        return dist.channel_findings(xt, self.base)

    def test_missing_key_says_channel_is_off_and_how_to_turn_it_on(self):
        self.repo = ["OTHER"]
        [finding] = self.found()
        self.assertEqual((finding.code, finding.level), ("upgrade-channel", "warn"))
        for part in ("đang tắt", "gh secret set XT_STEWARD_TOKEN", "Workflows", COMMAND):
            self.assertIn(part, finding.msg)
        self.assertTrue(all(path.startswith("repos/test/project/actions/") for path in self.paths))

    def test_key_in_repository_or_organization_is_on(self):
        self.repo = ["XT_STEWARD_TOKEN"]
        self.assertEqual(self.found(), [])
        self.repo, self.org = [], ["XT_STEWARD_TOKEN"]
        self.assertEqual(self.found(), [])

    def test_personal_repository_without_organization_list_still_reports(self):
        self.org = None
        self.assertEqual(len(self.found()), 1)

    def test_unknown_state_is_silent(self):
        self.repo = None  # không có quyền đọc danh sách secret: không kết luận "đang tắt"
        self.assertEqual(self.found(), [])
        self.repo = []
        self.git("remote", "set-url", "origin", "https://example.invalid/a/b.git")
        self.assertEqual(self.found(), [])
        self.git("remote", "remove", "origin")
        self.assertEqual(self.found(), [])

    def test_no_workflow_means_no_channel_to_report(self):
        (self.base / dist.CHANNEL_WORKFLOW).unlink()
        self.assertEqual(self.found(), [])
        self.assertEqual(self.paths, [])

    def test_doctor_asks_only_when_online_and_deep(self):
        with mock.patch.object(xt, "latest_framework_tag", return_value=None):
            codes = [f.code for f in xt.doctor_findings(self.base, ROOT / "framework", offline=True)]
            self.assertNotIn("upgrade-channel", codes)
            codes = [f.code for f in xt.doctor_findings(self.base, ROOT / "framework")]
        self.assertIn("upgrade-channel", codes)


if __name__ == "__main__":
    unittest.main()
