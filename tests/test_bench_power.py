"""T-5843: luật quyết đăng ký trước — mô phỏng đạt nhầm và lực, luật cũ của P2 bị từ chối bằng số, bộ nghiệm thu ẩn có đột
biến thay việc chờ 7 ngày, tài liệu khớp bản máy sinh."""

from __future__ import annotations

import contextlib
import io
import json
import math
import random
import runpy
import statistics
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_eng import bench_power as bp


def pair(ratio: float, gap: float = 0.0, critical: bool = False) -> bp.Pair:
    """Cặp có tỉ số USD B/A = `ratio` và B kém A `gap` điểm nghiệm thu."""
    return bp.Pair(1.0, ratio, 1.0, 1.0 - gap, critical)


def series(ratio: float, n: int, spread: float = 0.05, gap: float = 0.0) -> list[bp.Pair]:
    """`n` cặp có trung bình nhân đúng `ratio`, dao động đều hai phía."""
    return [pair(ratio * math.exp(spread if i % 2 else -spread), gap) for i in range(n)]


class SimulationTest(unittest.TestCase):
    """Yêu cầu của task: đạt nhầm ≤ 5 %, lực ≥ 80 %, và luật cũ bị từ chối."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.new = bp.table(bp.registered_rule)
        cls.old = bp.table(bp.old_p2_rule)
        cls.cost = bp.table(bp.old_cost_rule)

    def test_registered_rule_meets_both_demands(self) -> None:
        self.assertEqual(bp.rule_errors(self.new), [])
        for row in self.new:
            if row.world.benefit is True:
                self.assertGreaterEqual(row.bounds[0], 0.80, row.world.key)
            elif row.world.benefit is False:
                self.assertLessEqual(row.bounds[1], 0.05, row.world.key)
        self.assertEqual({r.world.benefit for r in self.new}, {True, False, None})

    def test_old_p2_rule_is_rejected_with_numbers(self) -> None:
        errs = bp.rule_errors(self.old)
        self.assertEqual(sum(e.startswith("lực") for e in errs), 2)  # cả hai mức phân tán đều thiếu lực
        self.assertEqual(sum(e.startswith("đạt nhầm") for e in errs), 5)
        power = [r.rate for r in self.old if r.world.benefit is True]
        self.assertLess(max(power), 0.40)
        for e in errs:
            self.assertRegex(e, r"\d+,\d %")

    def test_old_cost_threshold_alone_is_rejected(self) -> None:
        equal = [r.rate for r in self.cost if r.world.ratio == 1.0]
        self.assertGreater(min(equal), 0.11)  # R-75: 11–32 % khi hai nhánh bằng nhau
        self.assertLess(max(equal), 0.32)
        self.assertTrue(bp.rule_errors(self.cost))

    def test_same_seed_same_count_other_seed_same_conclusion(self) -> None:
        world = bp.WORLDS[1]
        self.assertEqual(bp.simulate(bp.registered_rule, world, 200), bp.simulate(bp.registered_rule, world, 200))
        tight = (bp.WORLDS[1], bp.WORLDS[3], bp.WORLDS[6])  # ba thế giới sát ngưỡng nhất
        self.assertEqual(bp.rule_errors(bp.table(bp.registered_rule, seed=bp.SEED + 1, worlds=tight)), [])

    def test_saved_document_matches(self) -> None:
        text = (ROOT / bp.DOC).read_text(encoding="utf-8")
        with mock.patch.object(bp, "table", side_effect=[self.new, self.old, self.cost]):
            self.assertTrue(bp.render_block() in text, "chạy lại `bench_power.py doc`")
        self.assertIn(bp.rule_sha(), text)


class RowTest(unittest.TestCase):
    def test_bounds_not_point_estimate_decide(self) -> None:
        false, true, note = bp.WORLDS[0], bp.WORLDS[5], bp.WORLDS[-1]
        self.assertIn("biên trên", str(bp.Row(false, 5, 100).error()))  # 5/100 đúng 5 % nhưng chưa chắc ≤ 5 %
        self.assertIn("biên dưới", str(bp.Row(true, 80, 100).error()))
        self.assertIsNone(bp.Row(true, 99, 100).error())
        self.assertIsNone(bp.Row(false, 0, 100).error())
        self.assertIsNone(bp.Row(note, 0, 100).error())  # thế giới chỉ báo độ nhạy không quyết
        self.assertEqual(bp.Row(false, 0, 0).bounds, (0.0, 1.0))


class StatisticsTest(unittest.TestCase):
    def test_t_critical_matches_published_table(self) -> None:
        # bảng t một phía 0,025
        for df, want in ((1, 12.706), (2, 4.303), (3, 3.182), (4, 2.776), (10, 2.228), (19, 2.093), (29, 2.045)):
            self.assertAlmostEqual(bp.t_critical(df), want, places=3)

    def test_mean_and_deviation(self) -> None:
        values = [0.1, 0.4, -0.2, 0.9]
        self.assertAlmostEqual(bp.mean(values), statistics.fmean(values))
        self.assertAlmostEqual(bp.deviation(values), statistics.stdev(values))

    def test_pairs_needed_grows_with_spread_and_is_capped(self) -> None:
        gap = -math.log(bp.EFFECT_RATIO)
        self.assertEqual(bp.pairs_needed(0.0, gap), bp.STAGE1)
        self.assertLess(bp.pairs_needed(0.3, gap), bp.pairs_needed(0.45, gap))
        self.assertEqual(bp.pairs_needed(9.0, gap), bp.MAX_PAIRS)

    def test_zero_from_generator_is_survivable(self) -> None:
        rng = mock.Mock(spec=random.Random)
        rng.random.return_value = 0.0  # hàm ngược của phân phối chuẩn không nhận 0
        drawn = bp.drawer(bp.WORLDS[0], rng)()
        self.assertEqual((drawn.usd_a, drawn.usd_b), (1.0, 1.0))


class DecideTest(unittest.TestCase):
    def test_needs_stage_one_then_target(self) -> None:
        self.assertEqual(bp.decide([]), bp.Verdict(bp.MORE, "chưa xong chặng 1", bp.STAGE1))
        self.assertEqual(bp.decide(series(0.5, 3)).pairs, bp.STAGE1)
        v = bp.decide(series(0.5, 4))
        self.assertEqual((v.result, v.pairs), (bp.MORE, bp.MIN_PAIRS))
        # nhìn giữa chừng không được kết luận, dù số đang đẹp
        self.assertEqual(bp.decide(series(0.5, bp.MIN_PAIRS - 1)).result, bp.MORE)

    def test_stage_one_stop(self) -> None:
        self.assertEqual(bp.decide(series(1.11, 4)).result, bp.STOP)
        self.assertEqual(bp.decide(series(1.09, 4)).result, bp.MORE)

    def test_wide_spread_asks_for_the_cap(self) -> None:
        self.assertEqual(bp.decide(series(0.7, 4, spread=1.5)).pairs, bp.MAX_PAIRS)

    def test_quality_spread_also_sizes(self) -> None:
        rows = [pair(0.7, gap) for gap in (0.0, 0.5, 0.0, 0.5)]
        self.assertEqual(bp.decide(rows).pairs, bp.MAX_PAIRS)

    def test_final_gates(self) -> None:
        n = bp.MIN_PAIRS
        self.assertEqual(bp.decide(series(0.7, n)).result, bp.PASS)
        self.assertEqual(bp.decide(series(0.7, n + 5)).pairs, n)  # cặp chạy thừa không vào kết luận
        for rows, why in (
            ([*series(0.7, n - 1), pair(0.7, critical=True)], "nghiêm trọng"),
            (series(0.7, n, gap=0.11), "biên chất lượng"),
            (series(1.0, n), "không rẻ hơn"),
            (series(0.9, n), "mức giảm tối thiểu"),
        ):
            v = bp.decide(rows)
            self.assertEqual(v.result, bp.FAIL)
            self.assertIn(why, v.why)

    def test_old_rule_parts(self) -> None:
        self.assertFalse(bp.old_cost_gate([bp.Pair(1, 1, 1, 1, passed_a=False)]))
        self.assertFalse(bp.old_cost_gate([bp.Pair(1, 1, 1, 1, passed_b=False)]))
        self.assertTrue(bp.old_cost_gate([bp.Pair(1, 0.8, 1, 1)]))
        self.assertEqual(bp.old_p2_rule(lambda: bp.Pair(1, 0.8, 1, 1)), bp.PASS)
        self.assertEqual(bp.old_p2_rule(lambda: bp.Pair(1, 0.8, 1, 1, support_b=1.0)), bp.FAIL)


class SuiteTest(unittest.TestCase):
    """R-76: bộ nghiệm thu ẩn phải chứng minh bắt được lỗi trước khi được dùng."""

    CASES = {"luong-chinh": False, "bien": False, "tu-choi": True, "luu-ben": True, "dong-thoi": False}

    def mutants(self, n: int = 10, alive: int = 0, critical_alive: bool = False) -> dict[str, bp.Mutant]:
        out = {}
        for i in range(n):
            miss = i < alive
            out[f"m{i}"] = bp.Mutant(critical_alive and miss, {c: miss or c != "tu-choi" for c in self.CASES})
        return out

    def test_good_suite(self) -> None:
        ok = dict.fromkeys(self.CASES, True)
        self.assertEqual(bp.suite_errors(self.CASES, ok, self.mutants()), [])
        self.assertEqual(bp.suite_errors(self.CASES, ok, self.mutants(alive=1)), [])  # 90 % đúng ngưỡng

    def test_suite_that_catches_nothing_is_refused(self) -> None:
        ok = dict.fromkeys(self.CASES, True)
        errs = bp.suite_errors(self.CASES, ok, self.mutants(alive=10))
        self.assertEqual(errs, ["bắt được 0,0 % đột biến, cần ít nhất 90,0 %"])

    def test_each_reason(self) -> None:
        ok = dict.fromkeys(self.CASES, True)
        self.assertIn("m0", bp.suite_errors(self.CASES, ok, self.mutants(alive=1, critical_alive=True))[0])
        self.assertIn("luu-ben", bp.suite_errors(self.CASES, ok | {"luu-ben": False}, self.mutants())[0])
        self.assertIn("bien", bp.suite_errors(self.CASES, {"luong-chinh": True}, self.mutants())[0])
        errs = bp.suite_errors({}, {}, {})
        self.assertEqual(len(errs), 4)
        silent = {f"m{i}": bp.Mutant(False, {}) for i in range(8)}  # không có kết quả = không bắt được
        self.assertIn("0,0 %", bp.suite_errors(self.CASES, ok, silent)[0])


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.doc = Path(self.enterContext(tempfile.TemporaryDirectory())) / "prereg.md"

    def run_cli(self, *argv: str) -> tuple[int, str]:
        with (
            contextlib.redirect_stdout(io.StringIO()) as out,
            contextlib.redirect_stderr(out),
            mock.patch.object(bp, "render_block", return_value=f"{bp.BEGIN}\nmới\n{bp.END}"),
        ):
            return bp.main([*argv, "--file", str(self.doc)]), out.getvalue()

    def test_doc_then_check(self) -> None:
        self.assertEqual(self.run_cli("check")[0], 2)  # chưa có tệp
        self.doc.write_text(f"đầu\n{bp.BEGIN}\n", encoding="utf-8")
        self.assertEqual(self.run_cli("doc")[0], 2)  # thiếu dấu cuối: không ghi đè
        self.assertEqual(self.doc.read_text(encoding="utf-8"), f"đầu\n{bp.BEGIN}\n")
        self.doc.write_text(f"đầu\n{bp.BEGIN}\ncũ\n{bp.END}\ncuối\n", encoding="utf-8")
        self.assertEqual(self.run_cli("check"), (1, "LỖI: bảng lệch bản máy sinh — chạy lại lệnh `doc`\n"))
        self.assertEqual(self.run_cli("doc"), (0, "OK\n"))
        self.assertEqual(self.doc.read_text(encoding="utf-8"), f"đầu\n{bp.BEGIN}\nmới\n{bp.END}\ncuối\n")
        self.assertEqual(self.run_cli("check")[0], 0)

    def test_rule_sha_follows_every_number(self) -> None:
        before = bp.rule_sha()
        self.assertEqual(json.loads(json.dumps(bp.rule_doc())), bp.rule_doc())
        with mock.patch.object(bp, "MARGIN", 0.2):
            self.assertNotEqual(bp.rule_sha(), before)

    def test_module_entry(self) -> None:
        path = str(ROOT / "scripts" / "xt_eng" / "bench_power.py")
        with (
            mock.patch.object(sys, "argv", [path, "check", "--file", str(self.doc), "--help"]),
            mock.patch.object(sys, "path", list(sys.path)),
            mock.patch.object(sys, "dont_write_bytecode", sys.dont_write_bytecode),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(SystemExit) as caught,
        ):
            runpy.run_path(path, run_name="__main__")
        self.assertEqual(caught.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
