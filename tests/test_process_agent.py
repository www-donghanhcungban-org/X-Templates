"""Kiểm hành vi dữ liệu, suy luận và điều phối trên fixture T-5902."""

import importlib.util
import re
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "agent_fixture", Path(__file__).parent / "fixtures/process/agent/scenario.py"
)
assert SPEC and SPEC.loader
fixture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture)
SOURCE = {"origin": "synthetic:T-5902", "version": 1, "license": "repo"}
ITEMS = [("a", "policy", 1, "old", "cũ"), ("b", "policy", 1, "new", "khác")]


class AgentProcessTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "model.sqlite"
        self.db = self.enterContext(closing(sqlite3.connect(self.path)))
        fixture.init(self.db)

    def test_backfill_rechecks_provenance_and_preserves_latest_version(self):
        with self.assertRaisesRegex(ValueError, "source"):
            fixture.ingest(self.db, {"origin": "unknown"}, ITEMS)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM sources").fetchone(), (0,))
        fixture.ingest(self.db, SOURCE, ITEMS)
        fixture.ingest(self.db, SOURCE, [("a", "policy", 2, "new", "mới")])
        fixture.ingest(self.db, SOURCE, list(reversed(ITEMS)))
        self.assertEqual(
            self.db.execute("SELECT tenant, version, category, answer FROM sources ORDER BY tenant").fetchall(),
            [("a", 2, "new", "mới"), ("b", 1, "new", "khác")],
        )

    def test_shift_distinguishes_change_and_missing_data(self):
        self.assertEqual(fixture.distribution_shift(["new", "old"], ["old", "new"]), 0)
        self.assertEqual(fixture.distribution_shift(["new", "old"], ["new", "new"]), Fraction(1, 2))
        self.assertIsNone(fixture.distribution_shift(["old"], []))
        self.assertIsNone(fixture.distribution_shift([], ["new"]))

    def test_retrieval_rejects_wrong_tenant_key_version_and_empty_evidence(self):
        fixture.ingest(self.db, SOURCE, ITEMS + [("a", "empty", 1, "new", "  ")])
        candidate = ("a", "policy", 1)
        self.assertEqual(
            fixture.answer(self.db, "a", "policy", candidate),
            {"state": "grounded", "text": "cũ", "source": candidate},
        )
        for key, bad in [
            ("policy", ("b", "policy", 1)),
            ("policy", ("a", "empty", 1)),
            ("policy", ("a", "policy", 0)),
            ("missing", None),
            ("policy", None),
            ("empty", ("a", "empty", 1)),
        ]:
            with self.subTest(key=key, candidate=bad):
                self.assertEqual(fixture.answer(self.db, "a", key, bad), {"state": "abstain"})

    def test_restart_and_replay_keep_single_effect(self):
        with self.assertRaisesRegex(InterruptedError, "before-effect"):
            fixture.perform(self.db, "a", "one", "append_note", "ế", 3, interrupt=True)
        self.db.close()
        with closing(sqlite3.connect(self.path)) as reopened:
            self.assertEqual(reopened.execute("SELECT COUNT(*) FROM receipts").fetchone(), (0,))
            self.assertEqual(reopened.execute("SELECT COUNT(*) FROM notes").fetchone(), (0,))
            self.assertEqual(fixture.perform(reopened, "a", "one", "append_note", "ế", 3), "recorded")
        with closing(sqlite3.connect(self.path)) as reopened:
            self.assertEqual(fixture.perform(reopened, "a", "one", "append_note", "ế", 3), "replayed")
            self.assertEqual(fixture.perform(reopened, "a", "one", "append_note", "x", 3), "conflict")
            self.assertEqual(fixture.perform(reopened, "a", "two", "append_note", "x", 3), "budget")
            self.assertEqual(fixture.perform(reopened, "a", "two", "send_message", "x", 3), "denied")
            self.assertEqual(fixture.perform(reopened, "b", "one", "append_note", "x", 3), "recorded")
            self.assertEqual(
                reopened.execute("SELECT tenant, content FROM notes ORDER BY tenant").fetchall(),
                [("a", "ế"), ("b", "x")],
            )
            self.assertEqual(reopened.execute("SELECT SUM(units) FROM receipts").fetchone(), (4,))

    def test_concurrent_requests_share_one_budget(self):
        def submit(request):
            with closing(sqlite3.connect(self.path)) as db:
                return fixture.perform(db, "a", request, "append_note", "x", 1)

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(submit, ["one", "two"]))
        self.assertCountEqual(results, ["recorded", "budget"])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM notes").fetchone(), (1,))


class DeterministicCrosswalkTest(unittest.TestCase):
    def test_crosswalk_covers_spec_and_preserves_unrun_rows(self):
        report = (ROOT / "docs/ops/DETERMINISTIC-ACCEPTANCE.md").read_text()
        spec = (ROOT / "docs/specs/SPEC-deterministic-engineering.md").read_text()
        original, exercise = report.split("## 7. Đối chiếu T-5902")
        pattern = r"^\| (DE-I\d\d) \|.*\|$"
        expected = [f"DE-I{i:02d}" for i in range(1, 15)]
        for corpus in (spec, original, exercise):
            self.assertEqual(re.findall(pattern, corpus, re.M), expected)
        analogues = {
            "DE-I04": "test_restart_and_replay_keep_single_effect",
            "DE-I05": "test_restart_and_replay_keep_single_effect",
            "DE-I13": "test_retrieval_rejects_wrong_tenant_key_version_and_empty_evidence",
        }
        for line in re.findall(r"^\| DE-I.*$", exercise, re.M):
            _, identifier, test, status, _ = line.split("|")
            case = analogues.get(identifier.strip())
            if case:
                self.assertEqual((test.strip(), status.strip()), (f"`{case}`", "fixture"))
                self.assertTrue(callable(getattr(AgentProcessTest, case)))
            else:
                self.assertEqual((test.strip(), status.strip()), ("—", "not-run"))
