"""T-5504 (CE-04): báo cáo phân tầng executor — bộ phân loại tất định theo thuộc tính task (nhạy cảm, protected, đỏ
trước, spec hở, thiếu `files:`, rộng, cơ học, thường), tầng thực tế từ sổ lát, nguyên nhân tầng sâu, kết quả Gate từ
runs.jsonl, bảng bất đồng; chỉ đọc, tất định, không đề xuất hạ tầng cho lớp phức tạp hay protected."""

from __future__ import annotations

import contextlib
import io
import json
import runpy
import sys
import tempfile
import threading
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt_cost_ingest as ci

from xt_eng import tier_report as tr

PLAN_A = """# PLAN A

### Lát
- [x] `T-0001` Thường bản A (files: scripts/a.py, tests/test_a.py, CHANGELOG.md) — Gate: `true`
- [x] `T-0002` Sâu khai (topo: parallel; exec: deep; files: scripts/b.py) — Gate: `true`
- [x] `T-0003` Hook (topo: parallel; files: .claude/hooks/guard.py) — Gate: `true`
- [x] `T-0004` Đăng nhập (files: src/auth/login.ts) — Gate: `true`
- [x] `T-0005` Khảo sát hàng đợi (files: src/q.py) — Gate: `true`
- [ ] `T-0006` Không Gate (files: src/x.py)
- [x] `T-0007` Không files — Gate: `true`
- [x] `T-0008` Rộng (topo: parallel; files: a/1.py, b/2.py, c/3.py, d/4.py) — Gate: `true`
- [x] `T-0009` Sinh lại tệp gương (files: docs/x.md) — Gate: `true`
- [x] `T-0010` Đỏ trước (files: src/z.py) — Gate: `true`
- [x] `T-0011` Phiên agent (files: .claude/hooks/session-start.sh) — Gate: `true`
- [x] `T-0012` Xuất (files: src/user_data/export.py) — Gate: `true`
- [x] `T-0013` Luật con (files: sub/AGENTS.md) — Gate: `true`
- [x] `T-0014` Bảng (files: db/migrations/0001.sql) — Gate: `true`
- [x] `T-0015` Nhiều tệp (files: s/1.py, s/2.py, s/3.py, s/4.py, s/5.py, s/6.py, s/7.py, s/8.py) — Gate: `true`
- [x] `T-0016` Thư mục (files: framework/x/, README.md) — Gate: `true`
- [x] `T-0017` Mặc định khai song song (topo: parallel; files: src/m.py) — Gate: `true`
"""
PLAN_B = "# PLAN B\n- [x] `T-0001` Thường bản B (files: scripts/a.py) — Gate: `exit 0`\n"
SL = "PLAN-a/T-0001"


def write_lines(path: Path, rows: Sequence[object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def cost(ref: str, task: object, role: str, run: str) -> dict[str, object]:
    data = {"task": task, "role": role, "run": run, "tokens": {"out": 100}, "scope": "subagent", "model": "m"}
    return {
        "schema": 1,
        "slice": SL,
        "kind": "cost",
        "at": "2026-12-11T09:00:00+00:00",
        "source": ci.SOURCE,
        "ref": ref,
        "data": data,
    }


def run(task: str, code: int, finished: str | None, executor: str | None = None) -> dict[str, object]:
    return {"task": task, "exit_code": code, "finished": finished, "executor": executor}


def make_project(tmp: Path) -> Path:
    base = tmp / "proj"
    plans = base / "docs" / "autopilot"
    plans.mkdir(parents=True)
    (plans / "PLAN-a.md").write_text(PLAN_A, encoding="utf-8")
    (plans / "PLAN-b.md").write_text(PLAN_B, encoding="utf-8")
    (plans / "PLAN-hong.md").mkdir()  # không đọc được: bỏ qua
    state = base / ".autopilot"
    state.mkdir()
    (state / "state.json").write_text(json.dumps({"plan": "docs/autopilot/PLAN-b.md"}), encoding="utf-8")
    write_lines(
        state / "runs.jsonl",
        [
            run("T-0001", 0, "2026-12-10T01:00:00+00:00"),
            run("T-0002", 1, "2026-12-10T02:00:00+00:00", "executor-deep"),
            run("T-0002", 0, "2026-12-10T03:00:00+00:00", "executor-deep"),
            run("T-0010", 1, "2026-12-10T04:00:00+00:00"),
            run("T-0010", 1, "2026-12-10T05:00:00+00:00", "executor"),
            run("T-0010", 0, "2026-12-10T06:00:00+00:00"),
            run("T-0010", 1, "2026-12-10T07:00:00+00:00"),  # đỏ sau xanh = rework
            run("T-0003", 1, None),  # không có thời điểm: xếp đầu, không bao giờ xanh
            run("T-0008", 0, "2026-12-10T08:00:00+00:00"),
        ],
    )
    write_lines(
        state / "slices" / (SL.replace("/", "__") + ".jsonl"),
        [
            cost("c1", "T-0001", "executor", "r1"),
            cost("c1b", "T-0001", "executor", "r1"),  # cùng lần chạy: đếm một lần
            cost("c2", "T-0001", "executor-deep", "r2"),  # ghi đè: PLAN mặc định, không chuyển cấp
            cost("c3", "T-0002", "executor-deep", "r3"),  # khai sẵn
            cost("c4", "T-0010", "executor-deep", "r4"),  # chuyển cấp
            cost("c5", "T-0999", "executor-deep", "r5"),  # task ngoài PLAN
            cost("c6", "oops", "executor-deep", "r6"),  # không gán được task
            cost("c7", "T-0003", "reviewer", "r7"),  # không phải executor
            cost("c8", "T-0003", "executor-mech", "r8"),
            cost("c9", "T-0007", "executor-deep", "r9"),
            cost("c10", "T-0008", "executor", "r10"),
            cost("c11", "T-0017", "executor-deep", "r11"),
        ],
    )
    return base


def snapshot(base: Path) -> dict[str, bytes]:
    return {str(p.relative_to(base)): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}


class ClassifyTest(unittest.TestCase):
    @staticmethod
    def task(files: Sequence[str] = ("src/a.py",), text: str = "việc", gate: bool = True) -> tr.Task:
        return tr.Task("T-1", "PLAN-x", True, "default", "self", tuple(files), gate, text)

    def test_table(self) -> None:
        cases: list[tuple[tr.Task, int, str, str]] = [
            (self.task(gate=False), 0, "no_gate", "none"),
            (self.task(["src/billing/pay.py"]), 0, "sensitive", "deep"),
            (self.task(["keys/server.pem"]), 0, "sensitive", "deep"),
            (self.task(["src/user_data/x.py"]), 0, "sensitive", "deep"),
            (self.task([".claude/hooks/session-start.sh"]), 0, "protected", "deep"),  # auth miễn cho harness
            (self.task(["pkg/AGENTS.md"]), 0, "protected", "deep"),
            (self.task(["db/migrations/1.sql"]), 0, "protected", "deep"),
            (self.task(["scripts/guard_util.py"]), 0, "protected", "deep"),
            (self.task(), 2, "prior_red", "deep"),
            (self.task(), 1, "plain", "default"),
            (self.task(text="Sửa lỗi Flaky ở bộ đếm"), 0, "uncertain", "deep"),
            (self.task(text="trace log"), 0, "plain", "default"),  # "race" phải là từ riêng
            (self.task(text="đồng thời cập nhật"), 0, "plain", "default"),
            (self.task([]), 0, "no_files", "unknown"),
            (self.task([f"s/{i}.py" for i in range(8)]), 0, "wide", "deep"),
            (self.task(["a/1.py", "b/2.py", "c/3.py", "d/"]), 0, "wide", "deep"),
            (self.task(text="Đổi tên hàng loạt"), 0, "mech", "mech"),
        ]
        for t, reds, cls, tier in cases:
            with self.subTest(files=t.files, text=t.text, reds=reds):
                v = tr.classify(t, reds)
                self.assertEqual((v.cls, v.suggest), (cls, tier))
                self.assertIn(cls, v.aspects)

    def test_aspects_keep_every_rule_and_hits_capped(self) -> None:
        files = [f"src/auth/{i}.py" for i in range(7)] + [".github/workflows/ci.yml"]
        v = tr.classify(self.task(files, "khảo sát"), 3)
        self.assertEqual(v.aspects, ("sensitive", "protected", "prior_red", "uncertain", "wide"))
        self.assertEqual(len(v.hits), 3)

    def test_modules(self) -> None:
        got = tr.modules(["tests/t.py", "CHANGELOG.md", "README.md", "framework/x/", "scripts/a.py", "scripts/b.py"])
        self.assertEqual(got, {".", "framework/x", "scripts"})
        self.assertEqual(tr.modules([]), set())


class StatsTest(unittest.TestCase):
    def test_wilson(self) -> None:
        self.assertIsNone(tr.wilson(0, 0))
        lo, hi = tr.wilson(5, 5) or (0.0, 0.0)
        self.assertEqual(hi, 1.0)
        self.assertLess(lo, 1.0)
        lo0, hi0 = tr.wilson(0, 4) or (1.0, 1.0)
        self.assertEqual(lo0, 0.0)
        self.assertGreater(hi0, 0.0)

    def test_rate_skips_unmeasured(self) -> None:
        rows = [
            {"runs": 0, "first_pass": False, "reds_before_green": 0, "rework": 0},
            {"runs": 2, "first_pass": False, "reds_before_green": 1, "rework": 0},
            {"runs": 1, "first_pass": True, "reds_before_green": 0, "rework": 1},
        ]
        got = tr.rate(rows)
        self.assertEqual((got["n"], got["first_pass"], got["rate"], got["reds"], got["rework"]), (2, 1, 0.5, 1, 1))
        empty = tr.rate([])
        self.assertEqual((empty["n"], empty["rate"], empty["wilson95"]), (0, None, None))

    def test_proposal(self) -> None:
        def r(n: int, rate: float) -> dict[str, Any]:
            return {"n": n, "rate": rate}

        for cls in sorted(tr.KEEP_DEEP):
            with self.subTest(cls=cls):  # kể cả khi mặc định tốt hơn: không hạ năng lực
                self.assertIn("giữ tầng sâu", tr.proposal(cls, r(50, 0.5), r(50, 1.0)))
        self.assertIn("không giao", tr.proposal("no_gate", r(0, 0), r(0, 0)))
        self.assertIn("thiếu `files:`", tr.proposal("no_files", r(50, 1), r(50, 1)))
        self.assertIn(tr.NO_DATA, tr.proposal("plain", r(9, 1.0), r(50, 1.0)))
        self.assertIn(tr.NO_DATA, tr.proposal("plain", r(50, 1.0), r(9, 1.0)))
        self.assertIn("cần ADR", tr.proposal("plain", r(10, 0.9), r(10, 0.86)))
        self.assertIn("giữ: tầng mặc định", tr.proposal("mech", r(10, 0.9), r(10, 0.84)))

    def test_disagreements(self) -> None:
        rows = [
            {"suggested": "deep", "actual": "default"},
            {"suggested": "default", "actual": "deep"},
            {"suggested": "mech", "actual": "mech"},
            {"suggested": "unknown", "actual": "deep"},
            {"suggested": "deep", "actual": None},
        ]
        got = tr.disagreements(rows, "actual")
        self.assertEqual((got["pairs"], got["agree"], got["under"], got["over"], got["skipped"]), (3, 1, 1, 1, 1))
        self.assertEqual(got["matrix"], {"deep→default": 1, "default→deep": 1, "mech→mech": 1})


class ProjectTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = make_project(Path(self.tmp.name))

    def rows(self) -> dict[str, dict[str, Any]]:
        return {r["task"]: r for r in tr.build(self.base)["rows"]}

    def test_rows(self) -> None:
        rows = self.rows()
        self.assertIn("Thường bản B", tr.load_tasks(self.base)["T-0001"].text)  # PLAN của vòng đọc trước
        self.assertEqual(sorted(rows), [f"T-{i:04d}" for i in range(1, 18)])
        expect = {
            "T-0001": ("plain", "default", "deep", "default→deep", 2, "override", True),
            "T-0002": ("plain", "default", "deep", "deep", 1, "declared", False),
            "T-0003": ("protected", "deep", "mech", "mech", 1, None, False),
            "T-0004": ("sensitive", "deep", None, None, 0, None, False),
            "T-0005": ("uncertain", "deep", None, None, 0, None, False),
            "T-0006": ("no_gate", "none", None, None, 0, None, False),
            "T-0007": ("no_files", "unknown", "deep", "deep", 1, "override", False),
            "T-0008": ("wide", "deep", "default", "default", 1, None, True),
            "T-0009": ("mech", "mech", None, None, 0, None, False),
            "T-0010": ("prior_red", "deep", "deep", "deep", 1, "escalated", False),
            "T-0011": ("protected", "deep", None, None, 0, None, False),
            "T-0012": ("sensitive", "deep", None, None, 0, None, False),
            "T-0013": ("protected", "deep", None, None, 0, None, False),
            "T-0014": ("protected", "deep", None, None, 0, None, False),
            "T-0015": ("wide", "deep", None, None, 0, None, False),
            "T-0016": ("plain", "default", None, None, 0, None, False),
        }
        keys = ("class", "suggested", "actual", "actual_path", "executor_runs", "cause", "first_pass")
        for tid, want in expect.items():
            with self.subTest(tid):
                self.assertEqual(tuple(rows[tid][k] for k in keys), want)
        self.assertEqual((rows["T-0010"]["reds_before_green"], rows["T-0010"]["rework"]), (2, 1))
        self.assertEqual((rows["T-0002"]["reds_before_green"], rows["T-0003"]["runs"]), (1, 1))

    def test_report_aggregates(self) -> None:
        rep = tr.build(self.base)
        self.assertEqual(rep["mode"], "report")
        self.assertEqual(rep["deep_causes_runs"], {"declared": 1, "escalated": 1, "override": 3, "unknown": 2})
        self.assertEqual(rep["sources"]["invalid_lines"], 0)
        plain = next(c for c in rep["classes"] if c["class"] == "plain")
        self.assertEqual((plain["delegated"], plain["deep"], plain["retried_runs"]), (3, 3, 1))
        self.assertEqual(plain["causes"], {"declared": 1, "override": 2})
        self.assertEqual((plain["deep_outcome"]["n"], plain["deep_outcome"]["first_pass"]), (2, 1))
        self.assertIn(tr.NO_DATA, plain["proposal"])
        none = next(c for c in rep["classes"] if c["class"] == "no_gate")
        self.assertIsNone(none["deep_share"])
        va = rep["vs_actual"]
        self.assertEqual((va["pairs"], va["under"], va["over"], va["skipped"]), (6, 2, 3, 1))
        vd = rep["vs_declared"]  # chỉ task `topo: parallel` mới có tầng khai có hiệu lực
        self.assertEqual(vd["matrix"], {"deep→default": 2, "default→default": 1, "default→deep": 1})

    def test_markdown_and_json_cli(self) -> None:
        before = snapshot(self.base)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(tr.main(["--project", str(self.base), "--rows", "1"]), 0)
        text = buf.getvalue()
        self.assertIn("chế độ báo cáo", text)
        self.assertIn("dòng bất đồng nữa", text)
        self.assertIn("— (0)", text)
        self.assertIn("100,0 %", text)
        self.assertNotIn(self.tmp.name, text)  # không in đường dẫn ngoài repo
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(tr.main(["--project", str(self.base), "--json", "--rows", "-3"]), 0)
        self.assertEqual(json.loads(buf.getvalue())["task"], "T-5504")
        self.assertEqual(snapshot(self.base), before)  # chỉ đọc

    def test_render_all_rows_without_overflow(self) -> None:
        text = tr.render(tr.build(self.base), 100)
        self.assertNotIn("dòng bất đồng nữa", text)
        self.assertIn("`T-0003`", text)

    def test_deterministic_under_concurrency(self) -> None:
        out: list[str] = []

        def work() -> None:
            out.append(json.dumps(tr.build(self.base), sort_keys=True))

        threads = [threading.Thread(target=work) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(set(out)), 1)
        self.assertEqual(len(out), 4)

    def test_empty_project(self) -> None:
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        rep = tr.build(empty)
        self.assertEqual((rep["rows"], rep["vs_actual"]["pairs"]), ([], 0))
        self.assertTrue(all(c["tasks"] == 0 for c in rep["classes"]))
        self.assertIn("— (0)", tr.render(rep, 10))

    def test_run_as_script(self) -> None:
        argv = ["tier_report.py", "--project", str(self.base), "--json"]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "tier_report.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
