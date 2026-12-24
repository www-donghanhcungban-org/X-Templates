"""T-5820 (R-32, R-33): miễn trừ MUST có hạn kiểm bằng ngày thật; lệnh kiểm rỗng chỉ cảnh báo."""

from __future__ import annotations

import datetime as dt
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import xt
import xt_waivers

APPROVED = 'Duyệt: "bỏ tới bản sau" 2026-12-01'
DUE = "Hạn: 2027-03-01"


def waived(note: str, level: str = "MUST", item: str = "A-001") -> str:
    return f"- [~] `{item}` **{level}** việc — Miễn: chưa làm · {APPROVED}{' · ' if note else ''}{note}\n"


def run_cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = xt.main(list(argv))
        except SystemExit as stop:
            code = int(stop.code or 0)
    return code, out.getvalue(), err.getvalue()


class StatusTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def status(self, text: str, *extra: str) -> tuple[int, dict]:
        path = self.base / "BLUEPRINT.md"
        path.write_text(text, encoding="utf-8")
        code, out, err = run_cli("blueprint-status", str(path), "--strict", "--json", *extra)
        self.assertEqual(err, "")
        return code, json.loads(out)

    def test_waiver_is_valid_through_its_due_date_then_red(self):
        for today, want in (("2027-03-01", 0), ("2027-03-02", 1)):
            with self.subTest(today=today):
                code, doc = self.status(waived(DUE), "--today", today)
                self.assertEqual(code, want)
                self.assertEqual(doc["waiver_warnings"], [])
        self.assertIn("quá hạn từ 2027-03-01", doc["bad_waivers"][0])
        self.assertFalse(doc["ok"])

    def test_without_today_the_real_date_decides(self):
        self.assertEqual(self.status(waived("Hạn: 2000-01-01"))[0], 1)
        self.assertEqual(self.status(waived("Hạn: 9999-12-31"))[0], 0)

    def test_due_date_that_does_not_exist_is_red(self):
        for text in ("2026-13-40", "2027-02-30", "2027-3-1"):
            with self.subTest(text=text):
                code, doc = self.status(waived(f"Hạn: {text}"), "--today", "2026-12-23")
                self.assertEqual(code, 1)
                self.assertIn("không phải ngày có thật", doc["bad_waivers"][0])

    def test_old_waiver_without_due_date_only_warns(self):
        for note in ("", "Hạn: cuối quý 1", "Thời hạn bảo hành: 2000-01-01"):
            with self.subTest(note=note):
                code, doc = self.status(waived(note))
                self.assertEqual((code, doc["bad_waivers"], doc["ok"]), (0, [], True))
                self.assertEqual(doc["waiver_warnings"], ["A-001 (dòng 1: thiếu `Hạn: YYYY-MM-DD`)"])

    def test_impossible_approval_date_only_warns(self):
        line = waived(DUE).replace("2026-12-01", "2026-13-40")
        code, doc = self.status(line, "--today", "2026-12-23")
        self.assertEqual(code, 0)
        self.assertEqual(doc["waiver_warnings"], ["A-001 (dòng 1: ngày `Duyệt:` 2026-13-40 không có thật)"])

    def test_levels_below_must_need_no_due_date_but_a_stated_one_is_enforced(self):
        code, doc = self.status(waived("", "SHOULD"))
        self.assertEqual((code, doc["waiver_warnings"]), (0, []))
        self.assertEqual(self.status(waived("Hạn: 2000-01-01", "SHOULD"))[0], 1)

    def test_not_applicable_needs_no_due_date(self):
        code, doc = self.status("- [~] `A-001` **MUST** việc — Không áp dụng: không có CSDL\n")
        self.assertEqual((code, doc["waiver_warnings"]), (0, []))

    def test_missing_reason_still_reported_before_the_date(self):
        code, doc = self.status("- [~] `A-001` **MUST** việc · Hạn: 2000-01-01\n")
        self.assertEqual((code, doc["bad_waivers"]), (1, ["A-001 (dòng 1)"]))

    def test_backlog_waivers_and_checks_are_counted_too(self):
        (self.base / "BACKLOG.md").write_text(
            waived("Hạn: 2000-01-01", "SHOULD", "B-001") + "- [x] `B-002` **SHOULD** việc — Kiểm: `true`\n",
            encoding="utf-8",
        )
        code, doc = self.status("---\nbacklog: BACKLOG.md\n---\n" + waived("", item="A-001"))
        self.assertEqual(code, 1)
        self.assertEqual(doc["empty_checks"], ["B-002"])
        self.assertEqual(len(doc["waiver_warnings"]), 1)
        self.assertIn("BACKLOG.md dòng 1", doc["bad_waivers"][0])

    def test_empty_check_commands_warn_without_changing_exit_code(self):
        text = (
            "- [x] `A-001` **MUST** a — Kiểm: `true`\n"
            "- [x] `A-002` **SHOULD** b — Kiểm: `test -f x || true`\n"
            "- [x] `A-003` **MUST** c — Kiểm: `test -f x`\n"
        )
        code, doc = self.status(text)
        self.assertEqual((code, doc["empty_checks"]), (0, ["A-001", "A-002"]))
        path = self.base / "BLUEPRINT.md"
        code, out, _ = run_cli("blueprint-status", str(path), "--strict")
        self.assertEqual(code, 0)
        self.assertIn("⚠ 2 mục có lệnh kiểm không kiểm gì (chỉ cảnh báo ở bản này): A-001, A-002", out)

    def test_text_output_names_warnings_and_expired_waivers(self):
        path = self.base / "BLUEPRINT.md"
        path.write_text(waived("") + waived("Hạn: 2000-01-01", item="A-002"), encoding="utf-8")
        code, out, _ = run_cli("blueprint-status", str(path), "--strict")
        self.assertEqual(code, 1)
        self.assertIn("⚠ Miễn trừ cần bổ sung (chỉ cảnh báo ở bản này): A-001 (dòng 1: thiếu `Hạn: YYYY-MM-DD`)", out)
        self.assertIn("quá hạn từ 2000-01-01", out)

    def test_today_must_be_a_real_date(self):
        path = self.base / "BLUEPRINT.md"
        path.write_text(waived(DUE), encoding="utf-8")
        code, _, err = run_cli("blueprint-status", str(path), "--today", "2026-13-40")
        self.assertEqual(code, 2)
        self.assertIn("--today", err)


class ReleaseGateTest(unittest.TestCase):
    def test_release_gate_takes_no_fake_date(self):
        code, _, err = run_cli("release-check", "--today", "2000-01-01")
        self.assertEqual(code, 2)
        self.assertIn("--today", err)

    def test_the_status_the_gates_read_uses_the_real_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "BLUEPRINT.md")
            yesterday = dt.date.today() - dt.timedelta(days=1)
            path.write_text(waived(f"Hạn: {yesterday.isoformat()}"), encoding="utf-8")
            self.assertEqual(len(xt.blueprint_status(path)["bad_waivers"]), 1)
            path.write_text(waived(f"Hạn: {dt.date.today().isoformat()}"), encoding="utf-8")
            self.assertEqual(xt.blueprint_status(path)["bad_waivers"], [])


class EmptyCheckTest(unittest.TestCase):
    def test_commands_that_cannot_fail(self):
        for cmd in (
            "true",
            " : ",
            "/bin/true",
            "exit 0",
            "echo ok",
            "true && echo xong",
            "printf 'đã kiểm'",
            "pytest || true",
            "test -f x; echo done",
            "make check || :",
            "true;",
            "test -f set.txt; echo x",
            "find . -name x; echo x",
            "pytest --exit-first; exit 0",
            "pnpm exec vitest run || true",
            "docker compose exec -T api pytest; echo xong",
            "bundle exec rspec || true",
        ):
            with self.subTest(cmd=cmd):
                self.assertTrue(xt_waivers.is_empty_check(cmd))
                with tempfile.TemporaryDirectory() as empty:  # chạy thật ở thư mục rỗng: đúng là không thể đỏ
                    done = subprocess.run(["bash", "-o", "pipefail", "-c", cmd], cwd=empty, capture_output=True)
                    self.assertEqual(done.returncode, 0)

    def test_commands_that_can_fail_are_not_flagged(self):
        for cmd in (
            "",
            "false",
            "exit 1",
            "test -f x",
            "true && pytest",
            "pytest && echo ok",
            "echo x | grep -q y",
            "echo $(make check)",
            "printf x > /dev/full",
            "{ git grep -q x; test $? -eq 1; }",
            "a || false",
            "set -e; test -f khong-co; echo xong",
            "test -f khong-co || exit 1; echo xong",
            "set -euo pipefail; false; true",
            'trap "exit 1" ERR; false; echo x',
            "set -o errexit; false; echo x",
            "false; exit",
            "\\exit 1; echo x",
            "time exit 1; echo x",
            "command exit 1; echo x",
            "false || exit",
            "if ! test -f x; then exit 1; fi; echo x",
            ". ./moi-truong; echo x",
            "{ . ./moi-truong; }; echo x",
            "$LENH; echo x",
            'cd "${THU_MUC:?}"; echo x',
            "echo $((1 / 0)); echo x",
            'grep -q "a; echo b"',
            "pytest # ; true",
            "echo 'a",
            "false; printf '%d' x",
            "printf",
        ):
            with self.subTest(cmd=cmd):
                self.assertFalse(xt_waivers.is_empty_check(cmd))


if __name__ == "__main__":
    unittest.main()
