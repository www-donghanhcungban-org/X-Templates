"""T-5887. Đối soát ma trận theo nguồn và kiểm bằng chứng trước khi nâng mức."""

import datetime as dt
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_control_index import render

REPORT = ROOT / "docs/ops/PROCESS-DEPTH.md"
BASE = "e04d446e9fa1ccaa477a8008cd3c35a65dd59897"
STAGES = "0122244466644657224"


def inventory():
    index = json.loads(render())["files"]
    paths = sorted((ROOT / "framework").rglob("*.md"))
    paths += sorted((ROOT / ".agents/skills").glob("*/SKILL.md"))
    for path in paths:
        key = path.relative_to(ROOT).as_posix()
        ids = index.get(key.removeprefix("framework/"), [])
        lines = path.read_text().splitlines()
        retired = [i for i in ids if any(f"`{i}`" in line and "Ngừng dùng" in line for line in lines)]
        group = path.relative_to(ROOT).parts[1][:2]
        stage = "G" + STAGES[int(group)] if group.isdigit() else "G0–G8"
        digest = hashlib.sha256(json.dumps([ids, retired]).encode()).hexdigest()[:16]
        yield key, (stage, str(len(ids)), str(len(retired)), digest)


def rows():
    for key, fields in inventory():
        yield "| " + " | ".join([key, *fields, "L1" if fields[1] != "0" else "?", "nguồn", BASE[:12], "-", "-"]) + " |"


def check_expiry(kind, expiry, today, receipt):
    if kind == "miễn":
        if dt.date.fromisoformat(expiry) < today or receipt in {"", "-"}:
            raise ValueError("miễn")
    elif expiry != "-":
        raise ValueError("hạn")


def validate(records, expected, today):
    seen = set()
    for key, stage, n, old, digest, level, kind, sha, expiry, receipt in records:
        if key in seen or expected.get(key) != (stage, n, old, digest):
            raise ValueError(key)
        seen.add(key)
        if sha != BASE[:12]:
            raise ValueError("sai mốc")
        check_expiry(kind, expiry, today, receipt)
        if kind not in {"nguồn", "tay", "miễn", "máy"} or level not in {"?", "L0", "L1", "L2", "L3", "L4", "L5"}:
            raise ValueError("loại")
        if level in {"L4", "L5"} and kind != "máy":
            raise ValueError("chưa kiểm")
        if kind == "máy":
            result = json.loads(receipt)
            if (
                result.get("sha") != BASE
                or result.get("source") != key
                or result.get("kind") != "machine"
                or type(result.get("exit")) is not int
                or result.get("exit") != 0
                or not result.get("command", "").strip()
            ):
                raise ValueError("chưa chạy")
    if seen != set(expected):
        raise ValueError("thiếu hàng")


class DepthTest(unittest.TestCase):
    def test_report(self):
        records = [
            [v.strip() for v in l.split("|")[1:-1]]
            for l in REPORT.read_text().splitlines()
            if l.startswith(("| framework/", "| .agents/"))
        ]
        validate(records, dict(inventory()), dt.date.today())
        self.assertEqual(sum(int(r[2]) for r in records), 2905)

    def test_mutations(self):
        day = dt.date(2026, 12, 26)
        row = ["x", "G1", "1", "0", "abc", "L1", "nguồn", BASE[:12], "-", "-"]
        expected = {"x": tuple(row[1:5])}
        valid = json.dumps(dict(sha=BASE, source="x", kind="machine", exit=0, command="test -s x"))
        machine = [*row[:5], "L4", "máy", BASE[:12], "-", valid]
        check = [
            [],
            [row, row],
            [[*row[:7], "old", "-", "-"]],
            [[*row[:4], "xyz", *row[5:]]],
            [[*row[:6], "miễn", BASE[:12], "2026-12-25", "phiếu"]],
            [[*machine[:6], "tay", *machine[7:]]],
        ]
        validate([machine], expected, day)
        for bad in [valid.replace("machine", "manual"), valid.replace(BASE, "old"), valid.replace(": 0", ": 1")]:
            check.append([[*machine[:-1], bad]])
        for case in check:
            with self.assertRaises(ValueError):
                validate(case, expected, day)
