"""Mô hình ngoại tuyến dùng dữ liệu tự tạo để diễn tập T-5902."""

import json
import sqlite3
from collections import Counter
from fractions import Fraction


def ingest(db: sqlite3.Connection, source, rows):
    if source != {"origin": "synthetic:T-5902", "version": 1, "license": "repo"}:
        raise ValueError("source")
    with db:
        for tenant, key, version, category, answer in rows:
            db.execute(
                """INSERT INTO sources VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(tenant, key) DO UPDATE SET
                   version=excluded.version, category=excluded.category, answer=excluded.answer
                   WHERE excluded.version > sources.version""",
                (tenant, key, version, category, answer),
            )


def distribution_shift(reference, sample):
    if not reference or not sample:
        return None
    left, right = Counter(reference), Counter(sample)
    return (
        sum(
            abs(Fraction(left[k], len(reference)) - Fraction(right[k], len(sample))) for k in left.keys() | right.keys()
        )
        / 2
    )


def answer(db: sqlite3.Connection, tenant, key, candidate):
    row = db.execute("SELECT version, answer FROM sources WHERE tenant = ? AND key = ?", (tenant, key)).fetchone()
    if not row or not row[1].strip() or candidate != (tenant, key, row[0]):
        return {"state": "abstain"}
    return {"state": "grounded", "text": row[1], "source": candidate}


def init(db: sqlite3.Connection):
    db.executescript(
        """CREATE TABLE sources (
               tenant TEXT, key TEXT, version INTEGER, category TEXT, answer TEXT, PRIMARY KEY(tenant, key)
           );
           CREATE TABLE receipts (
               tenant TEXT, request TEXT, action TEXT, units INTEGER, PRIMARY KEY(tenant, request)
           );
           CREATE TABLE notes (tenant TEXT, content TEXT);"""
    )


def perform(db: sqlite3.Connection, tenant, request, tool, text, budget, *, interrupt=False):
    if tool != "append_note":
        return "denied"
    action = json.dumps([tool, text])
    units = len(text.encode("utf-8"))
    with db:
        db.execute("BEGIN IMMEDIATE")
        receipt = db.execute(
            "SELECT action FROM receipts WHERE tenant = ? AND request = ?", (tenant, request)
        ).fetchone()
        if receipt:
            return "replayed" if receipt[0] == action else "conflict"
        (used,) = db.execute("SELECT COALESCE(SUM(units), 0) FROM receipts WHERE tenant = ?", (tenant,)).fetchone()
        if used + units > budget:
            return "budget"
        db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?)", (tenant, request, action, units))
        if interrupt:
            raise InterruptedError("before-effect")
        db.execute("INSERT INTO notes VALUES (?, ?)", (tenant, text))
        return "recorded"
