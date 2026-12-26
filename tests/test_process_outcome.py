"""T-5904. Kiểm tính đầy đủ trước khi đọc kết quả, không cấp phép triển khai."""

import datetime as dt
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ("site", "subscription", "internal")
DAYS = (7, 30)
KEYS = {(case, day) for case in CASES for day in DAYS}


def read_cohort(rows):
    cohort = {}
    for row in rows:
        key = (row["case"], row["day"])
        if key not in KEYS or key in cohort or type(row["day"]) is not int:
            raise ValueError("sai hoặc lặp kỳ đo")
        ids = row["ids"]
        if ids not in (["baseline", "candidate"], ["candidate", "baseline"]):
            raise ValueError("sai cặp đối chứng")
        cohort[key] = ids
    if cohort.keys() != KEYS:
        raise ValueError("thiếu kỳ đo")
    return cohort


def verdict(rows, start, today, cohort, revision):
    seen = set()
    for row in rows:
        key = (row["case"], row["day"])
        if key not in KEYS or key in seen or row["revision"] != revision:
            raise ValueError("sai mẫu hoặc lặp")
        seen.add(key)
        observed = dt.date.fromisoformat(row["observed"])
        if observed > today or observed != start + dt.timedelta(days=row["day"]):
            raise ValueError("sai kỳ")
        runs = row["runs"]
        if not runs or sorted(r["id"] for r in runs) != sorted(cohort[key]):
            raise ValueError("mất mẫu")
    if any(r["status"] == "failed" or r["regression"] is True for row in rows for r in row["runs"]):
        return "lùi"
    if seen != KEYS or any(row["scope"] != "representative" for row in rows):
        return "chưa kết luận"
    if any(
        r["status"] != "passed"
        or r["regression"] is not False
        or not isinstance(r.get("receipt"), str)
        or not r["receipt"].strip()
        for row in rows
        for r in row["runs"]
    ):
        return "chưa kết luận"
    return "đủ kỳ để xét"


class OutcomeTest(unittest.TestCase):
    def setUp(self):
        self.start = dt.date(2020, 1, 1)
        self.today = self.start + dt.timedelta(days=30)
        self.cohort = dict.fromkeys(KEYS, ("baseline", "candidate"))
        self.rows = [
            dict(
                case=c,
                day=d,
                revision="demo",
                scope="representative",
                observed=(self.start + dt.timedelta(days=d)).isoformat(),
                runs=[dict(id=i, status="passed", regression=False, receipt="demo") for i in self.cohort[c, d]],
            )
            for c, d in sorted(KEYS)
        ]

    def read(self):
        return verdict(self.rows, self.start, self.today, self.cohort, "demo")

    def test_missing_and_fixture(self):
        self.assertEqual(self.read(), "đủ kỳ để xét")
        self.rows[0]["scope"] = "fixture"
        self.assertEqual(self.read(), "chưa kết luận")
        self.rows.pop(0)
        self.assertEqual(self.read(), "chưa kết luận")

    def test_adverse_result_survives_retry(self):
        self.rows[0]["runs"][0]["status"] = "failed"
        self.assertEqual(self.read(), "lùi")
        self.rows[0]["runs"].pop(0)
        with self.assertRaises(ValueError):
            self.read()

    def test_wrong_period_and_duplicate(self):
        self.rows.append(self.rows[0])
        with self.assertRaises(ValueError):
            self.read()
        self.rows.pop()
        self.today = self.start
        with self.assertRaises(ValueError):
            self.read()

    def test_missing_receipt(self):
        for value in (None, "", "   ", "\t\n", True, 1, [], {}):
            with self.subTest(receipt=value):
                self.rows[-1]["runs"][1]["receipt"] = value
                self.assertEqual(self.read(), "chưa kết luận")

    def test_cohort_rejects_duplicates_and_wrong_ids(self):
        rows = [dict(case=c, day=d, ids=list(ids)) for (c, d), ids in self.cohort.items()]
        for bad in [rows, [rows[0]], [{**rows[0], "ids": ["extra"]}]]:
            with self.assertRaises(ValueError):
                read_cohort(bad + rows)
        for ids in [[], ["baseline"], ["candidate", "baseline", "baseline"], ["", "candidate"]]:
            with self.assertRaises(ValueError):
                read_cohort([{**rows[0], "ids": ids}, *rows[1:]])
        with self.assertRaises(ValueError):
            read_cohort(rows[1:])

    def test_current_decision(self):
        text = (ROOT / "docs/ops/PROCESS-TRIAL.md").read_text()
        report = json.loads(text.split("<!-- outcome -->")[1].split("```json")[1].split("```")[0])
        cohort = read_cohort(report["cohort"])
        actual = verdict(
            report["observations"], dt.date.fromisoformat(report["start"]), dt.date.today(), cohort, report["revision"]
        )
        self.assertEqual(actual, report["decision"])
