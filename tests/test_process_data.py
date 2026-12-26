"""T-5892. Thực thi hợp đồng với SQLite tạm và đối chiếu trạng thái đọc lại."""

import importlib.util
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

SOURCE = Path(__file__).parent / "fixtures/process/data/scenario.py"
SPEC = importlib.util.spec_from_file_location("data_fixture", SOURCE)
assert SPEC and SPEC.loader
scenario = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scenario)


def legacy_client(response):
    status, body = response
    if status != 201 or body["state"] != "confirmed":
        raise ValueError("client cũ từ chối")
    reservation_id = body["reservation_id"]
    if not isinstance(reservation_id, str) or not reservation_id:
        raise ValueError("client cũ thiếu mã")
    return reservation_id


class ProcessDataTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "booking.sqlite"
        scenario.initialize(self.path)

    def read(self, sql):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(sql).fetchall()

    def test_last_slot_under_contention(self):
        ready = Barrier(2)

        def book(actor):
            ready.wait()
            return scenario.reserve(self.path, "a", actor, "1", "choice")

        with ThreadPoolExecutor(max_workers=2) as workers:
            statuses = sorted(status for status, _ in workers.map(book, ["lan", "minh"]))
        self.assertEqual(statuses, [201, 409])
        self.assertEqual(self.read("SELECT * FROM spaces ORDER BY tenant"), [("a", 0), ("b", 1)])
        self.assertEqual(
            self.read("SELECT status, count(*) FROM requests GROUP BY status ORDER BY status"), [(201, 1), (409, 1)]
        )

    def test_legacy_response_after_lost_reply(self):
        def drop_reply():
            scenario.reserve(self.path, "a", "lan", "retry", "choice")
            raise ConnectionError("mất phản hồi sau commit")

        with self.assertRaises(ConnectionError):
            drop_reply()
        recovered = scenario.reserve(self.path, "a", "lan", "retry", "choice")
        self.assertEqual(recovered, (201, {"reservation_id": "lan/retry", "state": "confirmed", "schema_version": 2}))
        self.assertEqual(legacy_client(recovered), "lan/retry")
        with self.assertRaises(KeyError):
            legacy_client((201, {"state": "confirmed"}))
        self.assertEqual(scenario.reserve(self.path, "a", "lan", "retry", "other")[0], 409)
        self.assertEqual(scenario.reserve(self.path, "a", "lan", "", "choice")[0], 400)
        self.assertEqual(scenario.reserve(self.path, "b", "lan", "retry", "choice")[0], 403)
        scenario.change_role(self.path, "a", "lan", "viewer")
        self.assertEqual(scenario.reserve(self.path, "a", "lan", "retry", "choice")[0], 403)
        self.assertEqual(self.read("SELECT count(*) FROM requests"), [(1,)])

    def test_events_and_atomic_migration_recovery(self):
        self.assertEqual(scenario.webhook(self.path, "a", "second", 2, "closed"), "applied")
        self.assertEqual(scenario.webhook(self.path, "a", "first", 1, "opened"), "stale")
        self.assertEqual(scenario.webhook(self.path, "a", "second", 2, "closed"), "duplicate")
        self.assertEqual(scenario.webhook(self.path, "unknown", "bad", 1, "opened"), "unknown")
        self.assertEqual(scenario.webhook(self.path, "b", "first", 1, "opened"), "applied")
        self.assertEqual(scenario.reserve(self.path, "a", "lan", "before", "choice")[0], 201)
        scenario.change_role(self.path, "a", "lan", "viewer")
        queries = [
            "SELECT * FROM orders ORDER BY tenant",
            "SELECT * FROM inbound ORDER BY tenant, id",
            "SELECT * FROM spaces ORDER BY tenant",
            "SELECT * FROM members ORDER BY tenant, actor",
            "SELECT * FROM requests ORDER BY tenant, actor, key",
        ]
        original = list(map(self.read, queries))
        self.assertEqual(original[0], [("a", 2, "closed"), ("b", 1, "opened")])
        self.assertEqual(
            original[1], [("a", "first", 1, "opened"), ("a", "second", 2, "closed"), ("b", "first", 1, "opened")]
        )

        def interrupt_copy():
            raise RuntimeError("gián đoạn trước commit")

        with self.assertRaisesRegex(RuntimeError, "gián đoạn"):
            scenario.migrate(self.path, interrupt_copy)
        self.assertEqual(self.read("PRAGMA user_version"), [(0,)])
        self.assertEqual(list(map(self.read, queries)), original)
        scenario.migrate(self.path, lambda: None)
        self.assertEqual(self.read("PRAGMA user_version"), [(1,)])
        self.assertEqual(
            self.read("SELECT tenant, display FROM orders ORDER BY tenant"), [("a", "closed"), ("b", "opened")]
        )
        self.assertEqual(list(map(self.read, queries[1:])), original[1:])
        self.assertEqual(scenario.reserve(self.path, "a", "lan", "before", "choice")[0], 403)
