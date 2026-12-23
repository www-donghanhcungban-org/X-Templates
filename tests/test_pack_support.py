"""T-5800: `doctor` nhắc khi gói mẫu sắp hết hoặc đã hết `support_until`."""

from __future__ import annotations

import datetime
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_pack_support

TODAY = datetime.date(2027, 1, 1)


class PackSupportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def pack(self, home: str, name: str, doc: object) -> None:
        path = self.base / home / xt_pack_support.PACKS / name / "pack.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(doc), encoding="utf-8")

    def manifest(self, doc: object) -> None:
        path = self.base / ".xtemplates" / "manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc), encoding="utf-8")

    def msgs(self, today: datetime.date | None = TODAY) -> list[str]:
        found: list[Any] = xt_pack_support.doctor(xt, self.base, today)
        self.assertEqual({(f.code, f.level) for f in found} - {("pack", "warn")}, set())
        return [f.msg for f in found]

    def test_boundary_days(self) -> None:
        """Còn 46 ngày: im; 45 ngày: nhắc; đúng ngày hạn: còn 0 ngày; qua một ngày: đã hết."""
        for days, expect in ((46, None), (45, "còn 45 ngày"), (0, "còn 0 ngày"), (-1, "đã hết hỗ trợ từ")):
            with self.subTest(days=days), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "web" / "pack.json"
                path.parent.mkdir()
                until = TODAY + datetime.timedelta(days=days)
                path.write_text(json.dumps({"support_until": str(until)}), encoding="utf-8")
                msg = xt_pack_support.problem(path, TODAY)
                if expect is None:
                    self.assertIsNone(msg)
                else:
                    self.assertIn(expect, msg or "")

    def test_target_checks_only_recorded_packs(self) -> None:
        self.manifest({"packs": {"web": {}}})
        self.pack(".xtemplates", "web", {"support_until": "2027-01-21"})
        self.pack(".xtemplates", "cms", {"support_until": "2027-01-02"})
        self.assertEqual(len(self.msgs()), 1)
        self.assertIn("gói `web` hết hỗ trợ ngày 2027-01-21 (còn 20 ngày)", self.msgs()[0])

    def test_target_without_packs_is_silent(self) -> None:
        for doc in ({}, {"packs": []}, []):
            with self.subTest(doc=doc):
                self.manifest(doc)
                self.assertEqual(self.msgs(), [])

    def test_framework_repo_checks_every_pack(self) -> None:
        self.pack(".", "web", {"support_until": "2027-01-21"})
        self.pack(".", "cms", {"support_until": "2027-06-30"})
        self.assertEqual(len(self.msgs()), 1)

    def test_unreadable_date_or_missing_pack_is_reported(self) -> None:
        self.manifest({"packs": {"a": {}, "b": {}, "c": {}}})
        self.pack(".xtemplates", "a", {"support_until": "sau Tết"})
        self.pack(".xtemplates", "b", [1])
        self.assertEqual([m.split(":")[0] for m in self.msgs()], ["gói `a`", "gói `b`", "gói `c`"])

    def test_doctor_runs_this_check(self) -> None:
        """Nối thật vào `doctor`: gói hết hạn từ lâu phải hiện trong kết quả (hôm nay là ngày thật)."""
        self.pack(".", "web", {"support_until": "2020-01-01"})
        self.assertEqual(len(self.msgs(None)), 1)
        found = xt.doctor_findings(self.base, ROOT / "framework", deep=False)
        self.assertEqual([f.level for f in found if f.code == "pack"], ["warn"])


if __name__ == "__main__":
    unittest.main()
