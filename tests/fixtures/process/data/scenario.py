"""Dữ liệu tổng hợp cho quy trình đặt chỗ và nhận sự kiện."""

import json
import sqlite3
from contextlib import closing, contextmanager


@contextmanager
def transaction(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        yield db


def initialize(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE spaces (tenant TEXT PRIMARY KEY, remaining INTEGER NOT NULL CHECK(remaining >= 0));
            CREATE TABLE members (tenant TEXT, actor TEXT, role TEXT, PRIMARY KEY (tenant, actor));
            CREATE TABLE requests (tenant TEXT, actor TEXT, key TEXT, payload TEXT NOT NULL,
                status INTEGER NOT NULL, body TEXT NOT NULL, PRIMARY KEY (tenant, actor, key));
            CREATE TABLE inbound (tenant TEXT, id TEXT, revision INTEGER, state TEXT, PRIMARY KEY (tenant, id));
            CREATE TABLE orders (tenant TEXT PRIMARY KEY, revision INTEGER NOT NULL, state TEXT NOT NULL);
            INSERT INTO spaces VALUES ('a', 1), ('b', 1);
            INSERT INTO members VALUES ('a','lan','writer'), ('a','minh','writer'), ('b','lan','viewer');
            INSERT INTO orders VALUES ('a', 0, 'pending'), ('b', 0, 'pending');
        """)


def reserve(path, tenant, actor, key, payload):
    with transaction(path) as db:
        role = db.execute("SELECT role FROM members WHERE tenant = ? AND actor = ?", (tenant, actor)).fetchone()
        if role != ("writer",):
            return 403, {"error": "forbidden"}
        if not key:
            return 400, {"error": "missing key"}
        previous = db.execute(
            "SELECT payload, status, body FROM requests WHERE tenant = ? AND actor = ? AND key = ?",
            (tenant, actor, key),
        ).fetchone()
        if previous:
            if previous[0] != payload:
                return 409, {"error": "key already used"}
            return previous[1], json.loads(previous[2])
        update = db.execute("UPDATE spaces SET remaining = remaining - 1 WHERE tenant = ? AND remaining > 0", (tenant,))
        if update.rowcount:
            status, body = 201, {"reservation_id": f"{actor}/{key}", "state": "confirmed", "schema_version": 2}
        else:
            status, body = 409, {"error": "full"}
        db.execute(
            "INSERT INTO requests VALUES (?, ?, ?, ?, ?, ?)", (tenant, actor, key, payload, status, json.dumps(body))
        )
        return status, body


def webhook(path, tenant, event_id, revision, state):
    """Nhận sự kiện đầu vào đã được xác thực bởi tầng HTTP của dự án."""
    with transaction(path) as db:
        exists = db.execute("SELECT 1 FROM orders WHERE tenant = ?", (tenant,)).fetchone()
        if exists is None:
            return "unknown"
        saved = db.execute(
            "INSERT INTO inbound VALUES (?, ?, ?, ?) ON CONFLICT (tenant, id) DO NOTHING",
            (tenant, event_id, revision, state),
        )
        if saved.rowcount == 0:
            return "duplicate"
        changed = db.execute(
            "UPDATE orders SET revision = ?, state = ? WHERE tenant = ? AND revision < ?",
            (revision, state, tenant, revision),
        )
        return "applied" if changed.rowcount else "stale"


def migrate(path, after_copy):
    with transaction(path) as db:
        db.execute("ALTER TABLE orders ADD COLUMN display TEXT")
        db.execute("UPDATE orders SET display = state")
        after_copy()
        db.execute("PRAGMA user_version = 1")


def change_role(path, tenant, actor, role):
    with transaction(path) as db:
        db.execute("UPDATE members SET role = ? WHERE tenant = ? AND actor = ?", (role, tenant, actor))
