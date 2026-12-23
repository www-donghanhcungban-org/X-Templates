"""T-5803 (R-05): `xt.py validate` đỏ khi mục MUST/SHOULD còn dẫn văn bản hết hiệu lực mà không nói văn bản thay thế."""

import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt

TODAY = dt.date(2026, 12, 23)


def entry(law: str, by: list[str], since: str = "2026-07-01", **extra: object) -> dict[str, object]:
    row = {"law": law, "replaced_by": by, "from": since, "source": "https://vbpl.vn/", "checked": "2026-12-23"}
    return {**row, **extra}


DECREE = entry("123/2020/NĐ-CP", ["254/2026/NĐ-CP"])
LAW = entry("24/2018/QH14", ["116/2025/QH15"])
CIRCULAR = entry("27/2021/TT-BYT", ["26/2025/TT-BYT"], "2025-07-01")


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def table(self, *rows: object, raw: str | None = None) -> None:
        text = raw if raw is not None else json.dumps({"laws": list(rows)}, ensure_ascii=False)
        (self.tmp / "superseded-laws.json").write_text(text, encoding="utf-8")

    def check(self, text: str, level: str = "MUST", today: dt.date = TODAY) -> list[str]:
        from xt_law_status import law_errors

        return law_errors(self.tmp, [("03-industries/x", 7, level, text)], today)


class ValidateWiringTest(Base):
    """Đường thật của `xt.py validate`: khung thật chép ra, thêm một bảng và một mục dẫn văn bản cũ."""

    def framework_with(self, source: str) -> list[str]:
        fw = self.tmp / "framework"
        shutil.copytree(ROOT / "framework", fw)
        table = {"laws": [entry("999/2001/NĐ-CP", ["1000/2026/NĐ-CP"])]}
        (fw / "superseded-laws.json").write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
        module = fw / "03-industries" / "ecommerce.md"
        text = module.read_text(encoding="utf-8")
        start = text.index("`IND-ECOM-009`")
        end = text.index("\n", start)
        module.write_text(f"{text[:end]} · Nguồn thêm: {source}{text[end:]}", encoding="utf-8")
        return [e for e in xt.validate(fw) if "999/2001" in e]  # bản chép thiếu research/: bỏ lỗi liên kết

    def test_must_item_citing_superseded_law_is_red(self) -> None:
        errors = self.framework_with("NĐ 999/2001/NĐ-CP")
        self.assertTrue(any("999/2001/NĐ-CP" in e and "ecommerce.md" in e for e in errors), errors)

    def test_control_item_naming_replacement_is_green(self) -> None:
        self.assertEqual(self.framework_with("NĐ 999/2001/NĐ-CP (nay là NĐ 1000/2026/NĐ-CP)"), [])


class RealFrameworkTest(unittest.TestCase):
    def test_framework_has_no_stale_citation(self) -> None:
        self.assertEqual(xt.validate(ROOT / "framework"), [])

    def test_validate_runs_in_isolated_python(self) -> None:
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "xt.py"), "validate"]
        done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_table_covers_invoice_decrees(self) -> None:
        rows = json.loads((ROOT / "framework" / "superseded-laws.json").read_text(encoding="utf-8"))["laws"]
        by_law = {r["law"]: r for r in rows}
        for old in ("123/2020/NĐ-CP", "70/2025/NĐ-CP"):
            self.assertEqual(by_law[old]["replaced_by"], ["254/2026/NĐ-CP"])
            self.assertEqual(by_law[old]["from"], "2026-07-01")


class CitationTest(Base):
    def test_full_and_short_forms_are_red(self) -> None:
        self.table(DECREE, LAW, CIRCULAR)
        for text in (
            "· Nguồn: NĐ 123/2020/NĐ-CP",
            "· Nguồn: 123/2020/NĐ-CP Đ.9",
            "· Nguồn: NĐ 123/2020 Đ.9",
            "theo Nghị định số 123/2020",
            "· Nguồn: NĐ 98/2020 + 123/2020",
            "· Nguồn: Luật An ninh mạng 24/2018",
            "· Nguồn: TT 27/2021/TT-BYT",
            "theo Thông tư 27/2021",
            "theo nghị định 123/2020",
            "· Nguồn: NĐ123/2020",
            "· Nguồn: 123/2020/ND-CP",
            "theo Nghị định số: 123/2020",
            "· Nguồn: Luật ATTT và ANM 24/2018",
        ):
            with self.subTest(text=text):
                found = self.check(text)
                self.assertEqual(len(found), 1, found)
                self.assertIn("03-industries/x.md:7: mục MUST", found[0])

    def test_controls_are_green(self) -> None:
        self.table(DECREE, LAW, CIRCULAR)
        for text in (
            "",
            "NĐ 70/2024/NĐ-CP",
            "NIST SP 800-63-4 (123/2020)",
            "TT 123/2020/TT-BTC là văn bản khác",
            "NĐ 1123/2020 và NĐ 123/20201",
            "NĐ 123/2020 đã được NĐ 254/2026 thay",
            "NĐ 123/2020/NĐ-CP (nay: 254/2026/NĐ-CP)",
            "Luật 24/2018 đã được Luật An ninh mạng 116/2025 thay",
            "TT 27/2021 → TT 26/2025/TT-BYT",
            "NĐ 98/2020 và TT 123/2020",
            "· Nguồn: Luật 32/2024 và NĐ 24/2018",
            "Luật Đấu thầu có hiệu lực, ngày 24/2018",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check(text), [])

    def test_decomposed_unicode_is_still_seen(self) -> None:
        self.table(DECREE)
        self.assertEqual(len(self.check(unicodedata.normalize("NFD", "Nghị định 123/2020"))), 1)

    def test_should_is_checked_and_may_is_not(self) -> None:
        self.table(DECREE)
        self.assertEqual(len(self.check("NĐ 123/2020", "SHOULD")), 1)
        self.assertEqual(self.check("NĐ 123/2020", "MAY"), [])

    def test_date_boundary(self) -> None:
        self.table(DECREE)
        self.assertEqual(self.check("NĐ 123/2020", today=dt.date(2026, 6, 30)), [])
        self.assertEqual(len(self.check("NĐ 123/2020", today=dt.date(2026, 7, 1))), 1)

    def test_default_today_is_the_system_date(self) -> None:
        from xt_law_status import law_errors

        self.table(entry("123/2020/NĐ-CP", ["254/2026/NĐ-CP"], "2000-01-01"))
        self.assertEqual(len(law_errors(self.tmp, [("a", 1, "MUST", "NĐ 123/2020")])), 1)


class TableFileTest(Base):
    def test_missing_table_means_no_check(self) -> None:
        self.assertEqual(self.check("NĐ 123/2020"), [])

    def test_empty_table_is_green(self) -> None:
        self.table()
        self.assertEqual(self.check("NĐ 123/2020"), [])

    def test_unreadable_or_wrong_shape_is_red_not_a_crash(self) -> None:
        for raw in ("{", "[]", "{}", '{"laws": {}}'):
            with self.subTest(raw=raw):
                self.table(raw=raw)
                found = self.check("x")
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith("superseded-laws.json: "), found)

    def test_io_error_is_red(self) -> None:
        (self.tmp / "superseded-laws.json").mkdir()
        (found,) = self.check("x")
        self.assertIn("không đọc được", found)

    def test_bad_rows_are_reported_and_good_rows_still_apply(self) -> None:
        bad = (
            "không phải object",
            entry("123", ["254/2026/NĐ-CP"]),
            entry("1/2020/NĐ-CP", []),
            entry("2/2020/NĐ-CP", ["x"]),
            entry("3/2020/NĐ-CP", ["4/2021/NĐ-CP"], "2026-13-40"),
            entry("5/2020/NĐ-CP", ["6/2021/NĐ-CP"], source=""),
            entry("7/2020/NĐ-CP", ["8/2021/NĐ-CP"], checked=None),
            entry("9/2020/NĐ-CP", "10/2021/NĐ-CP"),
            DECREE,
        )
        self.table(*bad, DECREE)
        found = self.check("NĐ 123/2020")
        rows = [e for e in found if e.startswith("superseded-laws.json: dòng ")]
        self.assertEqual(len(rows), 9, found)  # tám dòng hỏng + một dòng khai trùng
        self.assertEqual(len(found), 10, found)


if __name__ == "__main__":
    unittest.main()
