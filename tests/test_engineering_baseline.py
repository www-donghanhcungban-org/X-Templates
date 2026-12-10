"""Kiểm bộ đo baseline kỹ thuật tất định (T-5402, SPEC-deterministic-engineering): mẫu số không được bỏ trống, thiếu
dữ liệu khác giá trị 0, báo cáo đã lưu đọc được và có đủ SHA/lệnh/exit."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import runpy
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_eng import baseline as b

SHA = "a" * 40
REPORT = ROOT / "docs" / "ops" / "DETERMINISTIC-BASELINE.md"
CTX = b.Context(SHA, "3.13.5")
BENCH_OUT = {
    "cases": 3,
    "false_green": 0,
    "false_red": 0,
    "coverage": {"required": 2, "covered": 1},
    "groups": {"pr": {"cases": 3, "false_green": 0, "false_red": 0, "mismatch": 0, "error": 0}},
}


def good_metric(**kw: object) -> dict[str, object]:
    m: dict[str, object] = {
        "name": "bench.false_green",
        "value": 0,
        "denominator": 5,
        "unit": "ca",
        "samples": 1,
        "status": b.MEASURED,
        "sha": SHA,
        "command": "python3 scripts/xt.py autonomy-bench --json",
        "exit": 0,
        "python": "3.13.5",
    }
    m.update(kw)
    return m


def good_report(*metrics: dict[str, object]) -> dict[str, object]:
    return {"schema": 1, "host": {"nproc": 4}, "metrics": list(metrics) or [good_metric()]}


def write_fixture_repo(root: Path) -> None:
    fx = root / b.FIXTURES
    fx.mkdir(parents=True)
    pr = {
        "cases": [
            {"id": "a", "expect": {"eligible": False}},
            {"id": "b", "expect": {"eligible": True, "auto_merge_ok": False}},
            {"id": "c", "expect": "hỏng"},
            "không phải ca",
        ]
    }
    (fx / "pr.json").write_text(json.dumps(pr), encoding="utf-8")
    (fx / "rollup.json").write_text("{hỏng", encoding="utf-8")
    (fx / "review.json").write_text("[]", encoding="utf-8")
    (fx / "guard.json").write_text('{"cases": 1}', encoding="utf-8")
    (root / "scripts").mkdir()
    (root / "scripts" / "xt.py").write_text("a\nb\n", encoding="utf-8")
    (root / "tests" / "test_docs_budget.py").write_text('LINE_CAPS = {"scripts/xt.py": 10}\n', encoding="utf-8")
    (root / "tests" / "test_x.py").write_text("", encoding="utf-8")
    (root / "tests" / "helper.py").write_text("", encoding="utf-8")
    audit = root / b.AUDIT_FILE
    audit.parent.mkdir(parents=True)
    audit.write_text(
        "## Phát hiện\n\n| ID | Mức | Trạng thái |\n|---|---|---|\n| A-1 | 🟢 | mở |\n| A-2 | 🟢 | mở |\n| A-3 | 🟠 | đã sửa |\n",
        encoding="utf-8",
    )


class FakeRunner:
    """Lệnh giả: ghi thứ tự gọi để kiểm đo tuần tự (không chồng lệnh nặng)."""

    def __init__(self, gate_exit: int = 0, bench: str = json.dumps(BENCH_OUT)) -> None:
        self.calls: list[tuple[str, ...]] = []
        self.gate_exit, self.bench = gate_exit, bench

    def __call__(self, argv: Sequence[str], cwd: Path) -> b.Run:
        self.calls.append(tuple(argv))
        table = {"rev-parse": SHA + "\n", "platform": "3.13.5\n", "autonomy-bench": self.bench}
        out = next((v for k, v in table.items() if any(k in a for a in argv)), "")
        code = self.gate_exit if tuple(argv) == b.GATE_CMD else 0
        return b.Run(" ".join(argv), code, 12.5, 30.0, out)


def by_name(rep: dict[str, object]) -> dict[str, dict[str, object]]:
    metrics = rep["metrics"]
    assert isinstance(metrics, list)
    return {m["name"]: m for m in metrics}


class ValidateTest(unittest.TestCase):
    def test_good_report_passes(self) -> None:
        self.assertEqual(b.validate_report(good_report()), [])

    def test_blank_denominator_rejected(self) -> None:
        for blank in (None, ""):
            errs = b.validate_report(good_report(good_metric(denominator=blank)))
            self.assertEqual(errs, ["bench.false_green: bỏ trống mẫu số"])
        m = good_metric()
        del m["denominator"]
        self.assertEqual(b.validate_report(good_report(m)), ["bench.false_green: bỏ trống mẫu số"])
        m = good_metric()
        del m["samples"]
        self.assertEqual(b.validate_report(good_report(m)), ["bench.false_green: bỏ trống số mẫu"])

    def test_bad_denominator_type(self) -> None:
        self.assertEqual(
            b.validate_report(good_report(good_metric(denominator=-1))),
            ["bench.false_green: mẫu số phải là số nguyên ≥ 0, gặp -1"],
        )
        self.assertEqual(
            b.validate_report(good_report(good_metric(samples=True))),
            ["bench.false_green: số mẫu phải là số nguyên ≥ 0, gặp True"],
        )

    def test_zero_denominator_must_be_not_measured(self) -> None:
        msg = "bench.false_green: mẫu số 0 phải ghi 'chưa đo', không phải một giá trị"
        self.assertEqual(b.validate_report(good_report(good_metric(denominator=0))), [msg])
        self.assertEqual(b.validate_report(good_report(good_metric(samples=0))), [msg])
        ok = good_metric(denominator=0, value=None, status=b.NOT_MEASURED)
        self.assertEqual(b.validate_report(good_report(ok)), [])

    def test_missing_data_is_not_zero(self) -> None:
        errs = b.validate_report(good_report(good_metric(status=b.NOT_MEASURED, value=0)))
        self.assertEqual(
            errs, ["bench.false_green: 'chưa đo' nhưng ghi giá trị 0: thiếu dữ liệu không được ghi thành số"]
        )
        errs = b.validate_report(good_report(good_metric(value=None)))
        self.assertEqual(errs, ["bench.false_green: 'đã đo' nhưng không có giá trị số"])

    def test_unknown_status(self) -> None:
        errs = b.validate_report(good_report(good_metric(status="xanh")))
        self.assertEqual(errs, ["bench.false_green: trạng thái lạ 'xanh' (chỉ 'đã đo' hoặc 'chưa đo')"])

    def test_missing_provenance_rejected(self) -> None:
        m = good_metric(sha="abc", command=" ", python="")
        del m["exit"]
        errs = b.validate_report(good_report(m))
        self.assertEqual(
            errs,
            [
                "bench.false_green: thiếu SHA (40 ký tự hex)",
                "bench.false_green: thiếu lệnh",
                "bench.false_green: thiếu exit code",
                "bench.false_green: thiếu phiên bản Python",
                "bench.false_green: 'đã đo' nhưng exit code không phải số nguyên",
            ],
        )

    def test_not_measured_may_have_null_exit(self) -> None:
        m = good_metric(exit=None, status=b.NOT_MEASURED, value=None)
        self.assertEqual(b.validate_report(good_report(m)), [])

    def test_report_shape_errors(self) -> None:
        self.assertEqual(b.validate_report([]), ["báo cáo không phải object JSON"])
        self.assertEqual(
            b.validate_report({"schema": 2, "metrics": []}),
            ["schema phải là 1, gặp 2", "thiếu host.nproc", "không có số đo nào"],
        )
        self.assertEqual(b.validate_report({**good_report(), "metrics": ["x"]}), ["#0: số đo không phải object JSON"])
        unnamed = good_report(good_metric(name="", command=""), good_metric(name="b", command=""))
        self.assertEqual(b.validate_report(unnamed), ["#0: thiếu lệnh", "b: thiếu lệnh"])


class LoadTest(unittest.TestCase):
    def test_load_block_plain_and_errors(self) -> None:
        self.assertEqual(b.load_report('# t\n\n```json\n{"a": 1}\n```\n'), {"a": 1})
        self.assertEqual(b.load_report('{"a": 2}'), {"a": 2})
        with self.assertRaisesRegex(b.ReportError, "không có khối ```json hợp lệ"):
            b.load_report("# chỉ chữ")
        with self.assertRaisesRegex(b.ReportError, "JSON hỏng"):
            b.load_report("```json\n{hỏng\n```")

    def test_check_report_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "r.md"
            self.assertIn("không đọc được báo cáo", b.check_report(p)[0])
            p.write_text("```json\n{hỏng\n```", encoding="utf-8")
            self.assertIn("JSON hỏng", b.check_report(p)[0])
            p.write_text("```json\n" + json.dumps(good_report()) + "\n```", encoding="utf-8")
            self.assertEqual(b.check_report(p), [])


class SavedReportTest(unittest.TestCase):
    """Báo cáo đã lưu ở docs/ops phải hợp lệ và chứa số đo thật của full gate và từng entrypoint."""

    def test_saved_report_valid(self) -> None:
        self.assertEqual(b.check_report(REPORT), [])

    def test_saved_report_has_measured_gate_and_groups(self) -> None:
        rep = b.load_report(REPORT.read_text(encoding="utf-8"))
        names = by_name(rep)
        self.assertEqual(names["gate.wall_seconds"]["status"], b.MEASURED)
        self.assertEqual(names["gate.wall_seconds"]["exit"], 0)
        for g in ("guard", "pr", "rollup", "review", "ci_log", "harness"):
            self.assertEqual(names[f"bench.{g}.false_green"]["status"], b.MEASURED, g)
        self.assertTrue(rep["repo_clean"])


class MetricTest(unittest.TestCase):
    def run_of(self, code: int | None) -> b.Run:
        return b.Run("cmd", code, 1.0, 2.0, "")

    def test_metric_not_measured_never_zero(self) -> None:
        for value, den, valid in ((0, 0, True), (None, 3, True), (5, 3, False)):
            m = b.metric(CTX, "x", value, den, "ca", self.run_of(0), valid)
            self.assertEqual((m["status"], m["value"]), (b.NOT_MEASURED, None))
        m = b.metric(CTX, "x", 0, 3, "ca", self.run_of(0), True)
        self.assertEqual((m["status"], m["value"]), (b.MEASURED, 0))

    def test_int_at(self) -> None:
        self.assertEqual(b._int_at({"a": {"b": 3}}, "a", "b"), 3)
        self.assertIsNone(b._int_at({"a": True}, "a"))
        self.assertIsNone(b._int_at({"a": 1}, "a", "b"))
        self.assertIsNone(b._int_at(None, "a"))

    def test_bench_metrics_invalid_output_is_not_measured(self) -> None:
        dens = {"pr": {"cases": 3, "block": 1, "ok": 2}}
        for run in (b.Run("c", 0, 1.0, 1.0, "không phải json"), b.Run("c", 2, 1.0, 1.0, json.dumps(BENCH_OUT))):
            rows = b.bench_metrics(CTX, run, dens)
            self.assertTrue(all(r["status"] == b.NOT_MEASURED and r["value"] is None for r in rows))
        rows = by_name({"metrics": b.bench_metrics(CTX, b.Run("c", 1, 1.0, 1.0, json.dumps(BENCH_OUT)), dens)})
        self.assertEqual((rows["bench.pr.false_green"]["value"], rows["bench.pr.false_green"]["denominator"]), (0, 1))
        self.assertEqual(rows["bench.coverage"]["denominator"], 2)

    def test_gate_metrics_red_gate_not_measured(self) -> None:
        self.assertEqual([m["status"] for m in b.gate_metrics(CTX, self.run_of(1))], [b.NOT_MEASURED] * 2)
        self.assertEqual([m["value"] for m in b.gate_metrics(CTX, self.run_of(0))], [1.0, 2.0])

    def test_snapshot(self) -> None:
        snap = b.snapshot("p", lambda _: "1.5 2.0 3.0 4/900 77\n")
        self.assertEqual((snap["load"], snap["running"]), ([1.5, 2.0, 3.0], 4))
        snap = b.snapshot("p", lambda _: "")
        self.assertEqual((snap["load"], snap["running"]), (None, None))
        self.assertEqual(b.read_text("/không/có/tệp"), "")

    def test_run_cmd_real_process(self) -> None:
        run = b.run_cmd([sys.executable, "-c", "print('ok'); raise SystemExit(3)"], ROOT)
        self.assertEqual((run.exit, run.stdout), (3, "ok\n"))
        self.assertGreaterEqual(run.seconds, 0.0)

    def test_render_cells(self) -> None:
        rep = good_report(
            good_metric(),
            good_metric(name="t", unit="s", value=4.5),
            good_metric(name="z", value=None, status=b.NOT_MEASURED, denominator=0),
            good_metric(name="n", value=None, status=b.NOT_MEASURED),
        )
        text = b.render(rep)
        self.assertIn("| `bench.false_green` | 0 | 5 | 0.0 % |", text)
        self.assertIn("| `t` | 4.5 | 5 | — |", text)
        self.assertIn("| `z` | chưa đo (mẫu số 0) |", text)
        self.assertIn("| `n` | chưa đo (không thu được dữ liệu) |", text)
        self.assertEqual(b.load_report(text), rep)


class MeasureTest(unittest.TestCase):
    def test_denominators_follow_bench_scoring(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            write_fixture_repo(root)
            dens = b.bench_denominators(root)
        self.assertEqual(dens["pr"], {"cases": 3, "block": 2, "ok": 1})
        for g in ("rollup", "review", "guard", "ci_log"):
            self.assertEqual(dens[g], {"cases": 0, "block": 0, "ok": 0}, g)

    def test_measure_sequential_with_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            write_fixture_repo(root)
            runner = FakeRunner()
            snaps: list[str] = []
            rep = b.measure(root, True, runner, lambda p: snaps.append(p) or {"phase": p})
        self.assertEqual(runner.calls[-2:], [b.BENCH_CMD, b.GATE_CMD])
        self.assertEqual(snaps, ["trước bench", "sau bench", "trước gate", "sau gate"])
        self.assertEqual(b.validate_report(rep), [])
        self.assertTrue(rep["repo_clean"])
        m = by_name(rep)
        self.assertEqual((m["gate.wall_seconds"]["value"], m["gate.wall_seconds"]["status"]), (12.5, b.MEASURED))
        self.assertEqual(
            (m["bench.rollup.false_green"]["status"], m["bench.rollup.false_green"]["value"]), (b.NOT_MEASURED, None)
        )
        self.assertEqual((m["lines.scripts/xt.py"]["value"], m["lines.scripts/xt.py"]["denominator"]), (2, 10))
        self.assertEqual(m["lines..claude/hooks/guard.py"]["status"], b.NOT_MEASURED)
        self.assertEqual(m["lines..claude/hooks/guard.py"]["exit"], 1)
        self.assertEqual((m["audit.🟢.mở"]["value"], m["audit.🟢.mở"]["denominator"]), (2, 3))
        self.assertEqual((m["tests.modules"]["value"], m["tests.modules"]["denominator"]), (2, 3))

    def test_measure_without_gate_and_empty_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = FakeRunner(bench="")
            rep = b.measure(root, False, runner, lambda p: {"phase": p})
        self.assertNotIn(b.GATE_CMD, runner.calls)
        self.assertEqual(b.validate_report(rep), [])
        m = by_name(rep)
        self.assertEqual((m["gate.wall_seconds"]["status"], m["gate.wall_seconds"]["exit"]), (b.NOT_MEASURED, None))
        self.assertEqual((m["audit.findings"]["status"], m["audit.findings"]["exit"]), (b.NOT_MEASURED, 1))
        self.assertEqual((m["tests.modules"]["status"], m["tests.modules"]["exit"]), (b.NOT_MEASURED, 1))

    def test_audit_without_findings_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / b.AUDIT_FILE).parent.mkdir(parents=True)
            (root / b.AUDIT_FILE).write_text("# sổ\n", encoding="utf-8")
            rows = b.audit_metrics(CTX, root)
        self.assertEqual([(r["name"], r["status"], r["exit"]) for r in rows], [("audit.findings", b.NOT_MEASURED, 0)])

    def test_red_gate_recorded_not_measured(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rep = b.measure(Path(tmp), True, FakeRunner(gate_exit=2), lambda p: {"phase": p})
        m = by_name(rep)["gate.wall_seconds"]
        self.assertEqual((m["status"], m["exit"], m["value"]), (b.NOT_MEASURED, 2, None))


class CliTest(unittest.TestCase):
    def call(self, argv: list[str], runner: b.Runner = FakeRunner()) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = b.main(argv, runner)
        return code, out.getvalue(), err.getvalue()

    def test_measure_render_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data, md = Path(tmp) / "d.json", Path(tmp) / "r.md"
            self.assertEqual(self.call(["measure", "--repo", tmp, "--out", str(data)])[0], 0)
            code, text, _ = self.call(["render", str(data)])
            self.assertEqual(code, 0)
            md.write_text("# Báo cáo\n\n" + text, encoding="utf-8")
            self.assertEqual(
                self.call(["check", str(md)])[:2],
                (0, f"OK: {len(json.loads(data.read_text())['metrics'])} số đo hợp lệ\n"),
            )

    def test_check_rejects_broken_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "r.md"
            bad = copy.deepcopy(good_report(good_metric(denominator=None)))
            md.write_text("```json\n" + json.dumps(bad) + "\n```", encoding="utf-8")
            code, out, err = self.call(["check", str(md)])
            self.assertEqual((code, out), (1, ""))
            self.assertEqual(err, "LỖI: bench.false_green: bỏ trống mẫu số\n")
            self.assertEqual(self.call(["render", str(md)])[0], 1)

    def test_script_entry(self) -> None:
        argv = ["baseline.py", "check", str(REPORT)]
        with mock.patch.object(sys, "argv", argv), self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "baseline.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
