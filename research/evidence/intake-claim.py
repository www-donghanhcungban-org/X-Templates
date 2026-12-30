"""HAR-392. Mô phỏng tranh lượt và giữ ngân sách trên một máy, không gọi dịch vụ."""

import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier


class IntakeClaim(unittest.TestCase):
    def test_duplicate_delivery_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "queue.sqlite"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE idea(id INTEGER PRIMARY KEY, state TEXT DEFAULT 'queued', cap INTEGER)")
                db.execute("CREATE UNIQUE INDEX slot ON idea(state) WHERE state='active'")
                db.execute("CREATE TABLE hold(idea INTEGER, op TEXT, amount INTEGER, PRIMARY KEY(idea,op))")
                db.executemany("INSERT OR IGNORE INTO idea(id,cap) VALUES (?,100)", [(1,), (1,), (2,)])
            start = Barrier(2)
            claim = (
                "UPDATE idea SET state='active' WHERE id=(SELECT min(id) FROM idea WHERE state='queued') "
                "AND NOT EXISTS (SELECT 1 FROM idea WHERE state='active')"
            )
            reserve = (
                "INSERT OR IGNORE INTO hold SELECT id, ?1, ?2 FROM idea WHERE state='active' AND id=1 "
                "AND ?2>0 AND ?2<=cap-(SELECT coalesce(sum(amount),0) FROM hold WHERE idea=id)"
            )

            def compete(request):
                statement, *args = request
                with closing(sqlite3.connect(path)) as db, db:
                    start.wait(timeout=10)
                    db.execute("BEGIN IMMEDIATE")
                    return db.execute(statement, args).rowcount

            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(compete, [(claim,), (claim,)])), [0, 1])
                attempts = [(reserve, op, 60) for op in ("worker", "controller")]
                self.assertEqual(sorted(pool.map(compete, attempts)), [0, 1])
            with closing(sqlite3.connect(path)) as db, db:
                self.assertEqual(db.execute(claim).rowcount, 0)
                op, amount = db.execute("SELECT op,amount FROM hold").fetchone()
                self.assertEqual(amount, 60)
                self.assertEqual(db.execute(reserve, (op, 10)).rowcount, 0)
                self.assertEqual(db.execute(reserve, ("next", 40)).rowcount, 1)
                self.assertEqual(db.execute("SELECT sum(amount) FROM hold").fetchone(), (100,))
                db.execute("UPDATE idea SET state='done' WHERE id=1")
                self.assertEqual(db.execute(claim).rowcount, 1)
                self.assertEqual(db.execute("SELECT id FROM idea WHERE state='active'").fetchall(), [(2,)])


if __name__ == "__main__":
    unittest.main()
