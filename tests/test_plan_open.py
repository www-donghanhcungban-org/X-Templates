"""T-5796: sổ đối soát task mở (`docs/autopilot/OPEN-TASKS.md`) và `scripts/xt_plan_open.py` giữ nó không trôi."""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_plan_open as po

TODAY = dt.date(2026, 12, 23)
HEAD = "| ID | PLAN | Nhóm | Hạn | Người chặn | Lý do |\n|---|---|---|---|---|---|\n"
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.test",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.test",
    "GIT_AUTHOR_DATE": "2026-12-13T12:00:00+00:00",
    "GIT_COMMITTER_DATE": "2026-12-13T12:00:00+00:00",
}


def row(task: str, plan: str, group: str = "làm", due: str = "2027-01-21", blocker: str = "không") -> str:
    return f"| {task} | [{plan}]({plan}) | {group} | {due} | {blocker} | lý do — bằng chứng |\n"


class Case(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan("PLAN-a-2026-12-01.md", "- [ ] `T-001` việc mở — Gate: `true`\n- [x] `T-002` xong\n")

    def put(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def plan(self, name: str, text: str, directory: str = po.ACTIVE) -> None:
        self.put(f"{directory}/{name}", text)

    def ledger(self, *rows: str) -> None:
        self.put(po.LEDGER, "# Sổ\n\n" + HEAD + "".join(rows))

    def errors(self, *rows: str, today: dt.date = TODAY) -> str:
        self.ledger(*rows)
        return "\n".join(po.check(self.root, today))

    def cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = po.main(["--root", str(self.root), *args])
        return code, out.getvalue(), err.getvalue()


class CheckTest(Case):
    def test_clean_ledger_passes(self) -> None:
        self.assertEqual(self.errors(row("T-001", "PLAN-a-2026-12-01.md")), "")

    def test_open_task_without_row(self) -> None:
        self.assertIn("T-001 (PLAN-a-2026-12-01.md): task mở chưa có hàng", self.errors())

    def test_row_points_to_closed_or_missing_task(self) -> None:
        good = row("T-001", "PLAN-a-2026-12-01.md")
        for group in ("làm", "hoãn"):
            with self.subTest(group=group):
                self.assertIn("đã đóng", self.errors(good, row("T-002", "PLAN-a-2026-12-01.md", group)))
                self.assertIn("không có", self.errors(good, row("T-009", "PLAN-a-2026-12-01.md", group)))
        self.assertIn("không có", self.errors(good, row("T-001", "PLAN-khác.md")))

    def test_duplicate_row(self) -> None:
        one = row("T-001", "PLAN-a-2026-12-01.md")
        self.assertIn("hàng trùng", self.errors(one, one))

    def test_same_id_in_two_plans_needs_two_rows(self) -> None:
        self.plan("PLAN-b-2026-12-02.md", "- [ ] `T-001` trùng số\n")
        one = row("T-001", "PLAN-a-2026-12-01.md")
        self.assertIn("T-001 (PLAN-b-2026-12-02.md)", self.errors(one))
        self.assertEqual(self.errors(one, row("T-001", "PLAN-b-2026-12-02.md")), "")

    def test_due_date_missing_invalid_or_past(self) -> None:
        for group in ("làm", "hoãn"):
            for due in ("", "-", "2027-13-01", "21/01/2027"):
                with self.subTest(group=group, due=due):
                    self.assertIn("thiếu hạn", self.errors(row("T-001", "PLAN-a-2026-12-01.md", group, due)))
            with self.subTest(group=group):
                late = row("T-001", "PLAN-a-2026-12-01.md", group, "2026-12-22")
                self.assertIn("quá hạn 2026-12-22", self.errors(late))
                on_time = row("T-001", "PLAN-a-2026-12-01.md", group, "2026-12-23")
                self.assertEqual(self.errors(on_time), "")

    def test_dropped_row_needs_a_tilde_task(self) -> None:
        good = row("T-001", "PLAN-a-2026-12-01.md")
        self.plan("PLAN-c-2026-12-03.md", "- [~] `T-003` bỏ — Bỏ: lý do\n", po.ARCHIVE)
        archived = row("T-003", "PLAN-c-2026-12-03.md", "bỏ", "-")
        self.assertEqual(self.errors(good, archived), "")
        self.assertIn("chưa đổi dấu", self.errors(row("T-001", "PLAN-a-2026-12-01.md", "bỏ", "-")))
        done = row("T-002", "PLAN-a-2026-12-01.md", "bỏ", "-")
        self.assertIn("đánh dấu là đã làm", self.errors(good, done))
        self.assertIn("không có", self.errors(good, row("T-009", "PLAN-a-2026-12-01.md", "bỏ", "-")))

    def test_archived_task_is_not_open_work(self) -> None:
        self.plan("PLAN-c-2026-12-03.md", "- [~] `T-003` bỏ — Bỏ: lý do\n", po.ARCHIVE)
        self.assertIn("không có", self.errors(row("T-003", "PLAN-c-2026-12-03.md")))

    def test_bad_group_blocker_reason_and_short_row(self) -> None:
        name = "PLAN-a-2026-12-01.md"
        self.assertIn("nhóm `xem xét`", self.errors(row("T-001", name, "xem xét")))
        self.assertIn("người chặn `ai đó`", self.errors(row("T-001", name, blocker="ai đó")))
        for blocker in ("chủ", "T-123"):
            self.assertEqual(self.errors(row("T-001", name, blocker=blocker)), "")
        self.assertIn("thiếu lý do", self.errors(f"| T-001 | [{name}]({name}) | làm | 2027-01-21 | không |  |\n"))
        self.assertIn("hàng hỏng", self.errors("| T-001 | làm |\n"))
        self.assertIn("không ghi tên PLAN", self.errors("| T-001 | x | làm | 2027-01-21 | không | y |\n"))

    def test_running_upgrade_plan_is_skipped(self) -> None:
        self.plan("PLAN-comprehensive-upgrade-2026-12-23.md", "- [ ] `T-777` đang chạy\n")
        self.assertEqual(self.errors(row("T-001", "PLAN-a-2026-12-01.md")), "")

    def test_empty_repo_and_unicode(self) -> None:
        (self.root / po.ACTIVE / "PLAN-a-2026-12-01.md").unlink()
        self.assertEqual(self.errors(), "")


class CliTest(Case):
    def test_check_exit_codes(self) -> None:
        self.ledger(row("T-001", "PLAN-a-2026-12-01.md"))
        code, out, err = self.cli("--check", "--today", "2026-12-23")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("✓", out)
        code, _, err = self.cli("--check", "--today", "2027-02-01")
        self.assertEqual(code, 1)
        self.assertIn("quá hạn", err)

    def test_today_defaults_to_the_clock(self) -> None:
        self.ledger(row("T-001", "PLAN-a-2026-12-01.md", due="1999-01-01"))
        self.assertEqual(self.cli("--check")[0], 1)

    def test_bad_today_is_a_usage_error(self) -> None:
        with self.assertRaises(SystemExit) as caught:
            self.cli("--check", "--today", "hôm nay")
        self.assertEqual(caught.exception.code, 2)

    def test_unreadable_inputs_exit_2(self) -> None:
        code, _, err = self.cli("--check")
        self.assertEqual(code, 2)
        self.assertIn(po.LEDGER, err)
        (self.root / po.LEDGER).write_bytes(b"\xff\xfe")
        self.assertEqual(self.cli()[0], 2)
        self.ledger()
        (self.root / po.ACTIVE / "PLAN-b.md").mkdir()
        self.assertEqual(self.cli("--check")[0], 2)

    def test_list_text_and_json(self) -> None:
        self.plan("PLAN-b-2026-12-20.md", "- [ ] `T-004` chưa có hàng\n")
        self.ledger(row("T-001", "PLAN-a-2026-12-01.md", "hoãn", blocker="chủ"))
        code, out, _ = self.cli("--today", "2026-12-23")
        self.assertEqual(code, 0)
        self.assertIn("T-001  PLAN-a-2026-12-01.md  22 ngày  hoãn  chặn: chủ  hạn: 2027-01-21", out)
        self.assertIn("T-004  PLAN-b-2026-12-20.md  3 ngày  ?  chặn: ?  hạn: ?", out)
        self.assertIn("2 task mở", out)
        code, out, _ = self.cli("--json", "--today", "2026-12-23")
        self.assertEqual(code, 0)
        first = json.loads(out)[0]
        self.assertEqual(
            first,
            {
                "id": "T-001",
                "plan": "PLAN-a-2026-12-01.md",
                "age_days": 22,
                "group": "hoãn",
                "blocker": "chủ",
                "due": "2027-01-21",
            },
        )


class AgeTest(Case):
    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=True)

    def test_date_from_first_commit_of_the_line_when_name_has_none(self) -> None:
        self.plan("PLAN-x.md", "- [ ] `T-005` việc\n")
        with unittest.mock.patch.dict(os.environ, GIT_ENV):
            self.git("init", "-q")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "một")
            self.assertEqual(po.age_days(self.root, "PLAN-x.md", "T-005", TODAY), 10)
            self.assertIsNone(po.age_days(self.root, "PLAN-x.md", "T-999", TODAY))

    def test_unknown_without_git_or_with_bad_date(self) -> None:
        self.assertIsNone(po.age_days(self.root, "PLAN-x.md", "T-005", TODAY))
        self.assertIsNone(po.age_days(self.root, "PLAN-x-2026-13-45.md", "T-005", TODAY))
        with unittest.mock.patch.object(po.subprocess, "run", side_effect=FileNotFoundError("git")):
            self.assertIsNone(po.age_days(self.root, "PLAN-x.md", "T-005", TODAY))
        self.ledger()
        (self.root / po.ACTIVE / "PLAN-a-2026-12-01.md").rename(self.root / po.ACTIVE / "PLAN-a.md")
        self.assertIn("? ngày", self.cli()[1])


class RealRepoTest(unittest.TestCase):
    def test_ledger_matches_open_tasks(self) -> None:
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts/xt_plan_open.py"), "--check", "--today", "2026-12-23"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual((r.returncode, r.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
