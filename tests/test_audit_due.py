"""`audit check`: `--today`, cảnh báo trước hạn, dồn hạn, hàng `mở` quá hạn (T-5798, R-01)."""

from __future__ import annotations

import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_xt import ROOT, audit_status_text, xt_cli

sys.path.insert(0, str(ROOT / "scripts"))
import xt_audit_due

TODAY = "2027-01-01"


def accepted(n: int, due: str, start: int = 1) -> list[str]:
    return [
        f"AUD-SEC-{i:03d} | 🟢 | chấp nhận | rủi ro | đo được: x | — | chủ: A; hạn: {due}"
        for i in range(start, start + n)
    ]


def open_row(i: int, note: str) -> str:
    return f"AUD-SEC-{i:03d} | 🟢 | mở | còn hở | đo được: x | — | {note}"


class AuditDueCliTest(unittest.TestCase):
    def check(self, findings: list[str], *args: str) -> tuple[int, str, str]:
        f = Path(self.enterContext(tempfile.TemporaryDirectory())) / "AUDIT-STATUS.md"
        f.write_text(audit_status_text(findings=findings), encoding="utf-8")
        r = xt_cli("audit", "check", str(f), *args)
        return r.returncode, r.stdout, r.stderr

    def test_today_moves_the_clock(self):
        rows = accepted(1, "2027-01-31")
        self.assertEqual(self.check(rows, "--today", "2027-01-31")[0], 0)  # đúng ngày hạn: chưa quá
        rc, out, _ = self.check(rows, "--today", "2027-02-01")
        self.assertEqual(rc, 1)
        self.assertIn("đã quá hạn 2027-01-31", out)
        self.assertIn("(xét theo ngày 2027-02-01)", out)  # ngày giả định phải lộ ra ở dòng tổng kết
        self.assertNotIn("xét theo ngày", self.check([])[1])

    def test_bad_today_is_refused(self):
        for bad in ("2027-13-01", "20270101", "2027-W01-1", "mai", "", "２０２７-01-01"):
            with self.subTest(bad=bad):
                rc, out, err = self.check([], "--today", bad)
                self.assertEqual((rc, out), (2, ""))
                self.assertIn("--today phải là YYYY-MM-DD", err)

    def test_nothing_to_warn_keeps_old_output(self):
        for rows in ([], accepted(15, "2027-03-01"), accepted(1, "2027-01-23"), [open_row(1, "hạn 2027-01-01")]):
            with self.subTest(rows=len(rows)):
                rc, out, _ = self.check(rows, "--today", TODAY)
                self.assertEqual(rc, 0)
                self.assertEqual(out.count("\n"), 1, out)
                self.assertTrue(out.startswith("✓ "), out)

    def test_sixteen_rows_on_one_day_warn_without_failing(self):
        rc, out, _ = self.check(accepted(16, "2027-03-01"), "--today", TODAY)
        self.assertEqual(rc, 0)
        self.assertIn("2027-03-01 có 16 hàng `chấp nhận` cùng hạn (quá 15)", out)
        self.assertIn("hết hạn theo tuần (thứ Hai): 2027-03-01: 16", out)
        self.assertNotIn("trong 21 ngày", out)

    def test_warns_21_days_ahead_and_groups_by_week(self):
        rows = accepted(1, "2027-01-22") + accepted(2, "2027-01-24", 2) + accepted(1, "2027-01-25", 4)
        rc, out, _ = self.check(rows, "--today", TODAY)
        self.assertEqual(rc, 0)
        self.assertIn("1 hàng `chấp nhận` hết hạn trong 21 ngày: AUD-SEC-001 (2027-01-22)", out)
        self.assertIn("2027-01-18: 3 · 2027-01-25: 1", out)
        self.assertNotIn("cùng hạn", out)

    def test_open_overdue_is_reported_but_green(self):
        rows = [open_row(1, "nợ; hạn 2026-11-26, trả cuối pha"), open_row(2, "hạn: 2026-12-31"), open_row(3, "")]
        rc, out, _ = self.check(rows, "--today", TODAY)
        self.assertEqual(rc, 0)
        self.assertIn("2 hàng `mở` đã quá hạn (không làm đỏ): AUD-SEC-001 (2026-11-26), AUD-SEC-002 (2026-12-31)", out)
        self.assertNotIn("theo tuần", out)

    def test_warnings_also_print_when_the_ledger_fails(self):
        rows = accepted(1, "2026-12-31") + accepted(16, "2027-03-01", 2)
        rc, out, _ = self.check(rows, "--today", TODAY)
        self.assertEqual(rc, 1)
        self.assertIn("cùng hạn", out)
        self.assertNotIn("2026-12-28", out)  # hàng đã quá hạn là lỗi, không vào bảng tuần
        self.assertTrue(out.splitlines()[-1].startswith("✗ "), out)

    def test_release_check_cannot_be_backdated(self):
        r = xt_cli("release-check", "--today", TODAY)
        self.assertEqual(r.returncode, 2)
        self.assertIn("unrecognized arguments: --today", r.stderr)


class AuditDueUnitTest(unittest.TestCase):
    def test_parse_today_defaults_to_the_clock(self):
        before = dt.date.today()
        self.assertIn(xt_audit_due.parse_today(None), (before, dt.date.today()))

    def test_rows_without_a_real_date_are_ignored(self):
        rows = [
            {"Trạng thái": "chấp nhận", "Ghi chú": "hạn: 2027-13-45"},
            {"Trạng thái": "chấp nhận", "Ghi chú": "hạn 2027-01-02"},  # thiếu `:` — audit_check đã đỏ
            {"Trạng thái": "đã sửa", "Ghi chú": "hạn: 2027-01-02"},
            {},
        ]
        self.assertEqual(xt_audit_due.warnings(rows, dt.date(2027, 1, 1)), [])

    def test_long_lists_are_cut_and_the_end_of_calendar_is_safe(self):
        rows = [{"ID": f"X-{i}", "Trạng thái": "mở", "Ghi chú": "hạn 2027-01-01"} for i in range(12)]
        rows.append({"ID": "Y", "Trạng thái": "chấp nhận", "Ghi chú": "hạn: 9999-12-31"})
        out = xt_audit_due.warnings(rows, dt.date(9999, 12, 31))
        self.assertIn("12 hàng `mở`", out[1])
        self.assertTrue(out[1].endswith("… và 2 hàng nữa"), out[1])


if __name__ == "__main__":
    unittest.main()
