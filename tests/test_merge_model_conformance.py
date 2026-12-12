"""T-5413 (SPEC-deterministic-engineering §3, DE-I01/I02/I03): chiếu cùng state/trace của model merge sang hàm quyết
định thật và đối chiếu hai phía.

Hai phía, mỗi phía một oracle viết riêng (`tests/verification/merge/oracle.py`, không import model hay mã sản xuất):
- phía model: `merge_model.evidence_ok` / `merge_allowed` trên state chiếu từ bộ dữ kiện;
- phía thật: `xt.merge_check_result` / `optional_review_decision` + `check_verdict` (bước quyết) và guard
  `_rule_decision` (bước merge ghim head) trên PR chiếu từ cùng bộ dữ kiện.
Test này bắt: bảng ánh xạ thiếu trường, chiếu không khứ hồi, một phía trả verdict sai (đột biến), fixture replay lệch
mã chạy lại, ca lệch không được ghi nhận. Đáp án lấy từ oracle viết theo SPEC, không suy từ đầu ra của hai phía.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = ROOT / "tests" / "verification" / "merge"
sys.path.insert(0, str(PILOT_DIR))

import conformance as cf
import merge_model as mm
import pilot
import projection as pj
import real_side

FIXTURE = ROOT / "tests" / "fixtures" / "autonomy" / "merge_model_conformance.json"
INDEPENDENT = {
    "oracle": {"merge_model", "projection", "real_side", "conformance", "xt", "guard", "xt_merge_actor"},
    "real_side": {"merge_model", "projection", "oracle", "conformance", "pilot"},
    "merge_model": {"real_side", "oracle", "projection", "conformance", "xt", "guard"},
}


def small_subset(facts: pj.Facts) -> bool:
    """Tập con 48 dòng giữ đủ mọi chiều (check đỏ/xanh, review na/ok/cũ, tụt sau, contract, ghim) cho test đột biến."""
    return facts.check in ("pass_fresh", "fail_fresh") and facts.review in ("na", "ok_fresh", "ok_stale")


def load_fixture() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data


def imported_modules(name: str) -> set[str]:
    tree = ast.parse((PILOT_DIR / f"{name}.py").read_text(encoding="utf-8"))
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


def reachable_functions(tree: ast.Module, root: str) -> set[str]:
    """Tên hàm cấp module mà `root` gọi, trực tiếp hoặc gián tiếp (không tính chính `root`)."""
    defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    seen: set[str] = set()
    todo = [root]
    while todo:
        node = defs[todo.pop()]
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and sub.id in defs and sub.id not in seen and sub.id != root:
                seen.add(sub.id)
                todo.append(sub.id)
    return seen


class ConformanceCase(unittest.TestCase):
    """Chạy hàm thật một lần cho cả lớp: bảng dữ kiện, vài trăm lần gọi merge_check_result + guard."""

    real: real_side.Real
    rows: list[dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls._stack = contextlib.ExitStack()
        cls.real = cls._stack.enter_context(real_side.Real())
        cls.rows = cf.build_rows(cls.real)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._stack.close()


class MappingTest(unittest.TestCase):
    def test_mapping_table_covers_every_model_field_and_fact(self) -> None:
        covered = {m["model"] for m in pj.MAPPING}
        for cls in (mm.State, mm.Pr, mm.Intent, mm.Mark, mm.Landed):
            for field in cls._fields:
                self.assertIn(f"{cls.__name__}.{field}", covered, f"bảng ánh xạ thiếu {cls.__name__}.{field}")
        for field in pj.Facts._fields:
            self.assertIn(f"Facts.{field}", covered)
        for item in pj.MAPPING:
            self.assertIn(item["kind"], ("mapped", "not_mapped"))
            self.assertTrue(item["real"].strip() and item["rule"].strip(), item)
        ids = [m["model"] for m in pj.MAPPING]
        self.assertEqual(len(ids), len(set(ids)))

    def test_fact_space_is_the_full_cross_product(self) -> None:
        space = pj.enumerate_facts()
        self.assertEqual(len(space), 5 * 6 * 2 * 2 * 2)
        self.assertEqual(len(set(space)), len(space))

    def test_projection_round_trips_through_the_real_input_shape(self) -> None:
        for facts in pj.enumerate_facts():
            pr, pin = pj.to_real(facts)
            with self.subTest(facts=facts):
                self.assertEqual(pj.from_real(pr, pin, facts.policy), pj.canon(facts))

    def test_projection_to_model_state_keeps_every_fact(self) -> None:
        for facts in pj.enumerate_facts():
            state, pr = pj.to_model(facts)
            with self.subTest(facts=facts):
                self.assertEqual(state.policy, facts.policy)
                self.assertEqual(pj.facts_of(state, pr), facts)

    def test_stale_collapse_is_the_only_information_lost(self) -> None:
        lost = {f for f in pj.enumerate_facts() if pj.canon(f) != f}
        self.assertTrue(lost)
        for facts in lost:
            self.assertTrue(
                facts.check in ("pass_stale", "fail_stale") or (facts.behind and facts.policy == "loose"), facts
            )


class AgreementTest(ConformanceCase):
    def test_each_side_matches_its_own_oracle_on_every_row(self) -> None:
        self.assertEqual(cf.oracle_mismatches(self.rows), [])

    def test_two_sides_agree_on_every_row_in_the_fact_space(self) -> None:
        self.assertEqual(cf.mismatches(self.rows), [])
        self.assertEqual(len(self.rows), 240)

    def test_rows_cover_both_outcomes_and_every_blocker(self) -> None:
        verdicts = {(r["model"]["decide"], r["model"]["merge"]) for r in self.rows}
        self.assertEqual(verdicts, {(True, True), (True, False), (False, False)})
        self.assertEqual({r["real"]["blocker"] for r in self.rows}, {"none", "ci", "behind", "review"})
        self.assertEqual({r["code"] for r in self.rows if r["facts"]["pin"]}, cf.GUARD_CODES)

    def test_real_selection_of_review_path_matches_the_bench_entry(self) -> None:
        """`real_side` chọn `merge_check_result` hay `optional_review_decision` như `_merge_eval`; `autonomy-bench`
        (`_bench_pr`) chọn theo khoá `merge_review`: hai đường phải cho cùng verdict."""
        for facts in pj.enumerate_facts():
            pr, _ = pj.to_real(facts)
            got = self.real.bench(pr, facts.review != "na")
            with self.subTest(facts=facts):
                self.assertEqual(got["eligible"], self.real.decide(pr, facts.review != "na")["eligible"])

    def test_oracles_are_independent_code(self) -> None:
        for name, banned in INDEPENDENT.items():
            with self.subTest(module=name):
                self.assertEqual(imported_modules(name) & banned, set())
        tree = ast.parse((PILOT_DIR / "oracle.py").read_text(encoding="utf-8"))
        model_side = reachable_functions(tree, "model_oracle")
        real_side_fns = reachable_functions(tree, "real_oracle")
        self.assertTrue(model_side and real_side_fns)
        self.assertEqual(model_side & real_side_fns, set())
        self.assertNotIn("real_oracle", model_side)
        self.assertNotIn("model_oracle", real_side_fns)


class FixtureTest(ConformanceCase):
    def test_recorded_fixture_equals_a_fresh_run(self) -> None:
        fresh = cf.build_fixture(self.real, self.rows)
        self.assertEqual(json.loads(json.dumps(fresh)), load_fixture())
        self.assertEqual(cf.dump(fresh), FIXTURE.read_text(encoding="utf-8"))

    def test_replay_needs_no_real_code_and_no_full_search(self) -> None:
        self.assertEqual(cf.replay_errors(load_fixture()), [])

    def test_replay_catches_a_recorded_verdict_that_no_longer_matches(self) -> None:
        for side, key in (("model", "decide"), ("real", "merge"), ("oracle_model", "decide"), ("oracle_real", "merge")):
            fx = copy.deepcopy(load_fixture())
            fx["rows"][0][side][key] = not fx["rows"][0][side][key]
            with self.subTest(side=side):
                self.assertTrue(cf.replay_errors(fx))
        fx = copy.deepcopy(load_fixture())
        fx["traces"][0]["steps"][1]["prs"][0]["decide"]["real"] ^= True
        self.assertTrue(cf.replay_errors(fx))

    def test_fixture_declares_schema_mapping_assumptions_and_counts(self) -> None:
        fx = load_fixture()
        self.assertEqual(fx["task"], "T-5413")
        self.assertEqual(fx["mapping"], pj.MAPPING)
        self.assertEqual(fx["counts"]["rows"], len(fx["rows"]))
        self.assertEqual(fx["counts"]["traces"], len(fx["traces"]))
        self.assertTrue(fx["assumptions"] and all(a["id"].startswith("C") for a in fx["assumptions"]))
        self.assertEqual(fx["counts"]["row_mismatches"], 0)

    def test_traces_replay_and_both_sides_refuse_every_violating_landing(self) -> None:
        traces = {t["name"]: t for t in load_fixture()["traces"]}
        violating = {n: t for n, t in traces.items() if t["violation"]}
        self.assertEqual(
            set(violating),
            {"bo_kiem_head", "check_moi_head", "review_moi_head", "bo_strict"} | {"khong_kiem_lai", "policy_cu"},
        )
        for name, trace in violating.items():
            self.assertEqual(len(trace["landings"]), 1)
            landing = trace["landings"][0]
            with self.subTest(trace=name):
                self.assertTrue(landing["variant_model"], "biến thể sai phải cho landing (đó là phản ví dụ)")
                self.assertFalse(landing["correct_model"])
                self.assertFalse(landing["real"])
        happy = traces["dung_happy"]
        self.assertEqual(happy["violation"], [])
        self.assertEqual(len(happy["landings"]), 2)
        for landing in happy["landings"]:
            self.assertTrue(landing["correct_model"] and landing["real"])

    def test_every_trace_step_agrees_between_correct_model_and_real(self) -> None:
        for trace in load_fixture()["traces"]:
            for step in trace["steps"]:
                for pr in step["prs"]:
                    with self.subTest(trace=trace["name"], step=step["step"], pr=pr["i"]):
                        if pr.get("landed"):
                            continue
                        self.assertEqual(pr["decide"]["model"], pr["decide"]["real"])
                        if pr["merge"] is not None:
                            self.assertEqual(pr["merge"]["model"], pr["merge"]["real"])


class DivergenceTest(ConformanceCase):
    def test_every_divergence_is_recorded_and_reproduces(self) -> None:
        recorded = load_fixture()["divergences"]
        self.assertEqual({d["id"] for d in recorded}, {"DIV-CARRY", "DIV-ACTOR", "DIV-BASE-STALE"})
        self.assertEqual(cf.build_divergences(self.real), recorded)
        for item in recorded:
            self.assertNotEqual(item["model"]["allowed"], item["real"]["allowed"], item["id"])
            self.assertIn(item["looser"], ("model", "real"))
            self.assertTrue(item["why"].strip() and item["status"].strip())

    def test_carry_is_the_one_case_where_real_is_looser_than_model(self) -> None:
        by_id = {d["id"]: d for d in load_fixture()["divergences"]}
        self.assertEqual(by_id["DIV-CARRY"]["looser"], "real")
        self.assertTrue(by_id["DIV-CARRY"]["real"]["allowed"])
        self.assertFalse(by_id["DIV-CARRY"]["model"]["allowed"])
        for key in ("DIV-ACTOR", "DIV-BASE-STALE"):
            self.assertEqual(by_id[key]["looser"], "model")

    def test_carry_needs_the_base_merge_mark_to_be_looser(self) -> None:
        facts = pj.Facts("pass_fresh", "ok_stale", False, "strict", "fresh")
        pr, _ = pj.to_real(facts)
        self.assertFalse(self.real.decide(pr, True)["eligible"])
        carried = {**pr, "baseMergeOf": [pj.OLD]}
        self.assertTrue(self.real.decide(carried, True)["eligible"])
        scoped = {**pr, "baseMergeOf": [pj.OLD], "xtReviews": [{**pr["xtReviews"][0], "scope": "x"}]}
        self.assertFalse(self.real.decide({**scoped, "headScope": "y"}, True)["eligible"])


class MutantTest(ConformanceCase):
    def test_unmutated_sides_have_no_mismatch(self) -> None:
        self.assertEqual(cf.mismatches(self.rows), [])
        self.assertEqual(cf.oracle_mismatches(self.rows), [])

    def test_recorded_data_mutants_turn_the_comparison_red(self) -> None:
        mutants = load_fixture()["mutants"]
        self.assertEqual({m["side"] for m in mutants}, {"model", "real"})
        for mutant in mutants:
            with self.subTest(mutant=mutant["id"]):
                mutated, changed = cf.apply_mutant(self.rows, mutant)
                self.assertGreater(changed, 0, "đột biến không đổi verdict nào = vô nghĩa")
                self.assertEqual(changed, mutant["changes"])
                self.assertTrue(cf.mismatches(mutated))
                self.assertTrue(cf.oracle_mismatches(mutated))

    def test_wrong_pilot_variants_on_the_model_side_are_caught_by_real_and_oracle(self) -> None:
        cfg = json.loads((PILOT_DIR / "config.json").read_text(encoding="utf-8"))
        caught = {}
        for spec in cfg["variants"]:
            if spec["name"] == "dung":
                continue
            rows = cf.build_rows(self.real, variant=pilot.variant_of(spec), real_rows=self.rows)
            caught[spec["name"]] = (bool(cf.mismatches(rows)), bool(cf.oracle_mismatches(rows)))
        self.assertTrue(all(both == (True, True) for name, both in caught.items() if name != "policy_cu"), caught)
        self.assertEqual(caught["policy_cu"], (False, False), "chỉ lộ ở trace (decided khác policy hiện tại)")

    def test_policy_cu_is_caught_only_by_its_trace(self) -> None:
        trace = next(t for t in load_fixture()["traces"] if t["name"] == "policy_cu")
        self.assertTrue(trace["landings"][-1]["variant_model"])
        self.assertFalse(trace["landings"][-1]["real"])

    def test_pin_bug_is_invisible_to_the_search_but_visible_to_the_real_guard(self) -> None:
        """D-820: `bo_ghim_rieng` không vỡ invariant nào ở BFS (merge nguyên tử), nhưng guard thật chặn head lệch ghim."""
        spec = next(
            v for v in json.loads((PILOT_DIR / "config.json").read_text())["variants"] if v["name"] == "bo_ghim_rieng"
        )
        rows = cf.build_rows(self.real, variant=pilot.variant_of(spec), real_rows=self.rows)
        bad = cf.mismatches(rows)
        self.assertTrue(bad)
        self.assertTrue(all(r["facts"]["pin"] == "stale" for r in rows if r["id"] in bad))

    def test_real_function_returning_wrong_verdict_is_caught(self) -> None:
        import xt

        always_ok = {"strict": False, "state": "na", "last": None}
        guard = real_side.guard
        patches = {
            "review_gate": mock.patch.object(xt, "review_gate", return_value=always_ok),
            "ci_blocker": mock.patch.object(xt, "_ci_blocker", return_value=None),
            "merge_blockers": mock.patch.object(xt, "_merge_blockers", return_value=None),
            "guard_ineligible": mock.patch.object(guard, "_ineligible_merge", return_value=""),
            "guard_allows_all": mock.patch.object(guard, "_merge_ask", return_value=("allow", "mock")),
            "guard_refuses_all": mock.patch.object(guard, "_merge_target_ok", return_value=False),
        }
        for name, patch in patches.items():
            with self.subTest(mutant=name), patch:
                rows = cf.build_rows(self.real, only=small_subset)
            self.assertTrue(cf.mismatches(rows), name)
            self.assertTrue(cf.oracle_mismatches(rows), name)

    def test_equivalent_guard_mutant_is_not_a_conformance_failure(self) -> None:
        """`_review_block` chỉ đổi mã (REVIEW_MISSING ↔ MERGE_INELIGIBLE), verdict vẫn chặn: đột biến tương đương."""
        with mock.patch.object(real_side.guard, "_review_block", return_value=""):
            rows = cf.build_rows(self.real, only=small_subset)
        self.assertEqual(cf.mismatches(rows), [])

    def test_projection_bug_is_caught_by_the_cross_check_not_by_the_real_oracle(self) -> None:
        with mock.patch.object(pj, "OLD", pj.HEAD):
            rows = cf.build_rows(self.real, only=small_subset)
        self.assertTrue(cf.mismatches(rows))
        self.assertTrue(all(r["real"] == r["oracle_real"] for r in rows), "oracle phía thật đọc đúng PR đã chiếu sai")

    def test_model_function_returning_wrong_verdict_is_caught(self) -> None:
        with mock.patch.object(mm, "evidence_ok", return_value=True):
            rows = cf.build_rows(self.real, real_rows=self.rows)
        self.assertTrue(cf.mismatches(rows))
        self.assertTrue(cf.oracle_mismatches(rows))


class CliTest(unittest.TestCase):
    def test_unreadable_or_malformed_fixture_is_an_error_not_a_pass(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-merge-conf-") as tmp:
            path = Path(tmp) / "fx.json"
            for text, want in (("", 2), ("không phải JSON", 2), ("{}", 1), ('{"rows": [], "traces": []}', 1)):
                path.write_text(text, encoding="utf-8")
                with self.subTest(text=text):
                    rc, out = self.run_main(["--check", "--fixture", str(path)])
                    self.assertEqual(rc, want, out)

    def test_replay_rejects_empty_and_truncated_fixtures(self) -> None:
        fx = load_fixture()
        self.assertTrue(cf.replay_errors({**fx, "rows": []}))
        self.assertTrue(cf.replay_errors({**fx, "rows": fx["rows"][:-1]}))
        self.assertTrue(cf.replay_errors({**fx, "traces": [{**fx["traces"][0], "name": "không_có"}]}))
        broken = copy.deepcopy(fx)
        broken["traces"][-1]["inline_steps"][1]["action"] = "ci(PR1,pass)"
        self.assertTrue(cf.replay_errors(broken))

    def run_main(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = cf.main(argv)
        return rc, buf.getvalue()

    def test_check_passes_on_the_recorded_fixture(self) -> None:
        rc, out = self.run_main(["--check"])
        self.assertEqual(rc, 0, out)

    def test_update_writes_a_fixture_equal_to_the_recorded_one_and_check_flags_drift(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-merge-conf-") as tmp:
            path = Path(tmp) / "fx.json"
            rc, out = self.run_main(["--update", "--fixture", str(path)])
            self.assertEqual(rc, 0, out)
            self.assertEqual(path.read_text(encoding="utf-8"), FIXTURE.read_text(encoding="utf-8"))
            data = json.loads(path.read_text(encoding="utf-8"))
            data["rows"][3]["real"]["decide"] ^= True
            path.write_text(json.dumps(data), encoding="utf-8")
            rc, out = self.run_main(["--check", "--fixture", str(path)])
            self.assertEqual(rc, 1, out)
            rc, out = self.run_main(["--check", "--fixture", str(Path(tmp) / "none.json")])
            self.assertEqual(rc, 2, out)


if __name__ == "__main__":
    unittest.main()
