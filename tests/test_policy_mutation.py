"""T-5410 (SPEC-deterministic-engineering, DE-I06/DE-I11): đo mutation cho hàm thuần critical bằng đột biến AST stdlib.

Đối tượng: `xt_merge_actor.check_verdict`, `hold_stale`, `actor_of` (quyết định merge, T-5407). Bộ đo ở
`scripts/xt_mutate.py` (`measure`), song song với contract cũ của `xt.py mutate-guard` (không đổi): mỗi mutant một tiến
trình con, kết quả tách bốn loại `killed`/`survived`/`timeout`/`error`; điểm chỉ tính trên mutant có kết luận
(`killed + survived`), còn khung nhìn `legacy` ghi lại cách contract cũ tính (timeout và lỗi bộ chạy = bị giết).

Fixture trong thư mục tạm: bộ test mạnh (điểm 1.0), yếu (điểm thấp), treo khi chính sách đổi (timeout) và kiểm lúc
import (lỗi bộ chạy). Đo lại trên bộ test thật của repo (ghi ở `docs/ops/MUTATION-POLICY-PILOT.md`):
`python3 tests/test_policy_mutation.py --measure` (in JSON, chạy riêng, không nằm trong unittest)."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install
import xt
import xt_mutate as mu
import xt_pack

TARGET = ROOT / "scripts" / "xt_merge_actor.py"
DOC = ROOT / "docs" / "ops" / "MUTATION-POLICY-PILOT.md"
REAL_TESTS = ("tests.test_policy_types", "tests.test_policy_properties", "tests.test_merge_actor")

STRONG = """
import unittest
import xt_merge_actor as ma
from xt_policy_types import ActorFacts

M = {"pr": "7", "verdict": "merge", "reasons": ["a"], "next": "n", "next_rest": "r", "eligible": True}


def without_rest(d):
    return {k: v for k, v in d.items() if k != "next_rest"}


class T(unittest.TestCase):
    def test_actor_of(self):
        self.assertEqual(ma.actor_of({}), "steward")
        self.assertEqual(ma.actor_of({ma.KEY: "session"}), "session")
        self.assertEqual(ma.actor_of({ma.KEY: "bot"}), "human")

    def test_hold_stale(self):
        self.assertIs(ma.hold_stale(M), M)
        review = {**M, "verdict": "review", ma.STALE_KEY: "w"}
        self.assertIs(ma.hold_stale(review), review)
        got = ma.hold_stale({**M, ma.STALE_KEY: "w", "auto_merge_ok": True})
        want = {**without_rest(M), ma.STALE_KEY: "w", "verdict": "human", "reasons": ["a", "w"]}
        want.update({"next": "báo người: w", "eligible": False, "auto_merge_ok": False})
        self.assertEqual(got, want)

    def test_check_verdict(self):
        review = {**M, "verdict": "review"}
        self.assertIs(ma.check_verdict(review, ActorFacts("human")), review)
        self.assertIs(ma.check_verdict(M, ActorFacts("session")), M)
        stale = {**M, ma.STALE_KEY: "w"}
        self.assertEqual(ma.check_verdict(stale, ActorFacts("session"))["verdict"], "human")
        wait = ma.check_verdict(M, ActorFacts("steward", True))
        self.assertEqual(set(wait), set(without_rest(M)))
        self.assertEqual((wait["verdict"], wait["eligible"], wait["reasons"][0]), ("wait", False, "a"))
        self.assertIn("merge-watch --pr 7", wait["next"])
        for facts, why in ((ActorFacts("steward"), ma.NO_STEWARD), (ActorFacts("human"), ma.HUMAN)):
            got = ma.check_verdict(M, facts)
            want = {**without_rest(M), "verdict": "human", "reasons": ["a", why], "next": f"báo người: {why}"}
            self.assertEqual(got, want)
"""

WEAK = """
import unittest
import xt_merge_actor as ma


class T(unittest.TestCase):
    def test_default(self):
        self.assertEqual(ma.actor_of({}), "steward")
"""

# Treo (không đỏ) khi `actor_of` nới giá trị lạ: lớp `H` xếp trước `T` nên chạy trước, failfast không cắt trước nó.
HANG = (
    STRONG
    + """
import time


class H(unittest.TestCase):
    def test_hang_when_bad_value_loosens(self):
        if ma.actor_of({ma.KEY: "bot"}) != "human":
            time.sleep(60)
"""
)

# Kiểm lúc import: mutant đổi quyết định `human` làm chính module test không nạp được — bộ chạy không kết luận.
IMPORT_CHECK = """
import unittest
import xt_merge_actor as ma
from xt_policy_types import ActorFacts

if ma.check_verdict({"verdict": "merge", "reasons": []}, ActorFacts("human"))["verdict"] != "human":
    raise RuntimeError("fixture: quyết định human đổi")


class T(unittest.TestCase):
    def test_noop(self):
        self.assertTrue(True)
"""

RED = """
import unittest


class T(unittest.TestCase):
    def test_red(self):
        self.fail("đỏ sẵn")
"""

EMPTY = """
import unittest
"""


class PolicyMutationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        bodies = {"t_strong": STRONG, "t_weak": WEAK, "t_hang": HANG, "t_import": IMPORT_CHECK, "t_red": RED}
        for name, body in {**bodies, "t_empty": EMPTY}.items():
            (self.tmp / f"{name}.py").write_text(textwrap.dedent(body), encoding="utf-8")

    def measure(self, tests: str, timeout: float = 60, jobs: int = 4) -> dict[str, Any]:
        return mu.measure(TARGET, mu.POLICY_FUNCS, [tests], self.tmp, timeout, jobs)

    def sites(self) -> list[str]:
        m = mu.GuardMutator(mu.POLICY_FUNCS, swaps=mu.POLICY_SWAPS)
        m.visit(ast.parse(TARGET.read_text(encoding="utf-8")))
        return m.sites

    def test_policy_sites_cover_words_bools_and_operators(self) -> None:
        sites = self.sites()
        self.assertGreaterEqual(len(sites), 20, sites)
        joined = "\n".join(sites)
        for desc in (
            "'merge' → 'human'",
            "'steward' → 'session'",
            "False → True",
            "And → Or",
            "NotEq → Eq",
            "bỏ `not`",
        ):
            self.assertIn(desc, joined)
        self.assertNotIn("'verdict'", joined)  # khoá dict không phải chữ quyết định

    def test_int_constants_are_not_bool_swapped(self) -> None:
        m = mu.GuardMutator(["f"], swaps=mu.POLICY_SWAPS)
        m.visit(ast.parse("def f(x):\n    return x == 1 or x == 0 or True\n"))
        self.assertEqual(
            [s.split(": ", 1)[1] for s in m.sites], ["Eq → NotEq", "Eq → NotEq", "True → False", "Or → And"]
        )

    def test_guard_swaps_keep_legacy_behaviour(self) -> None:
        m = mu.GuardMutator(["f"])
        m.visit(ast.parse("def f(x):\n    return 'deny' if x is True else ''\n"))
        self.assertEqual([s.split(": ", 1)[1] for s in m.sites], ["Is → IsNot", "'deny' → ''", "'' → 'deny'"])

    def test_strong_fixture_kills_every_mutant(self) -> None:
        r = self.measure("t_strong")
        n = len(self.sites())
        self.assertEqual((r["mutants"], r["killed"], r["survived"], r["timeout"], r["error"]), (n, n, [], [], []))
        self.assertEqual(r["score"], 1.0)
        self.assertEqual(r["legacy"], {"killed": n, "survived": 0, "exit": 0})

    def test_weak_fixture_scores_low_and_lists_survivors(self) -> None:
        r = self.measure("t_weak")
        self.assertLess(r["score"], 0.2)
        self.assertEqual(r["killed"] + len(r["survived"]), r["mutants"])
        self.assertEqual(r["legacy"]["exit"], 1)
        text = mu.render(r)
        self.assertIn(f"điểm {r['score']:.2f}", text)
        self.assertRegex(text, r"✗ sống — dòng \d+: ")

    def test_timeout_is_reported_apart_and_not_scored(self) -> None:
        r = self.measure("t_hang", timeout=8)
        self.assertTrue(r["timeout"], r)
        self.assertEqual((r["survived"], r["error"], r["score"]), ([], [], 1.0))
        self.assertEqual(r["killed"] + len(r["timeout"]), r["mutants"])
        self.assertEqual(r["legacy"]["killed"], r["mutants"])  # contract cũ: treo = bị giết
        self.assertIn("treo", mu.render(r))

    def test_runner_error_is_reported_apart_and_not_scored(self) -> None:
        r = self.measure("t_import")
        self.assertTrue(r["error"], r)
        self.assertFalse(set(r["error"]) & set(r["survived"]))
        self.assertEqual(r["killed"], 0)
        self.assertEqual(r["score"], 0.0)
        self.assertEqual(r["legacy"]["killed"], len(r["error"]))  # contract cũ: lỗi bộ chạy = bị giết
        self.assertIn("lỗi bộ chạy", mu.render(r))

    def test_jobs_do_not_change_the_report(self) -> None:
        self.assertEqual(self.measure("t_strong", jobs=1), self.measure("t_strong", jobs=4))

    def test_bad_baseline_or_no_sites_is_input_error(self) -> None:
        for name, want in (("t_red", "killed"), ("t_empty", "error"), ("t_khong_co", "error")):
            with self.assertRaisesRegex(mu.MutationInputError, f"khi chưa đột biến: {want}"):
                self.measure(name)
        with self.assertRaisesRegex(mu.MutationInputError, "không có chỗ đột biến"):
            mu.measure(TARGET, ["khong_co"], ["t_strong"], self.tmp, 60, 1)
        with self.assertRaisesRegex(mu.MutationInputError, "khi chưa đột biến: timeout"):
            self.measure("t_strong", timeout=0.001, jobs=1)

    def test_child_errors_and_unknown_exit_codes_are_runner_errors(self) -> None:
        self.assertEqual(mu.main(["{"]), mu.RUNNER_ERROR)
        self.assertEqual(mu._outcome([sys.executable, "-c", "raise SystemExit(7)"], ROOT, 60), "error")

    def test_summary_without_conclusive_mutant_has_no_score(self) -> None:
        r = mu.summarize(TARGET, ["f"], ["t"], ["dòng 1: a", "dòng 2: b"], ["timeout", "error"])
        self.assertIsNone(r["score"])
        self.assertIn("điểm —", mu.render(r))
        self.assertEqual(json.loads(json.dumps(r)), r)


class ModuleHomeTest(unittest.TestCase):
    def test_mutate_block_lives_only_in_xt_mutate(self) -> None:
        self.assertFalse(hasattr(xt, "GuardMutator") or hasattr(xt, "cmd_mutate_guard"))
        self.assertIn("xt_mutate.py", xt_pack.ARTIFACT_SCRIPTS)
        self.assertIn('"xt_mutate.py"', Path(install.__file__).read_text(encoding="utf-8"))
        self.assertIn("scripts/xt_mutate.py", (ROOT / "xt.yaml").read_text(encoding="utf-8"))

    def test_pilot_doc_records_current_site_count(self) -> None:
        m = mu.GuardMutator(mu.POLICY_FUNCS, swaps=mu.POLICY_SWAPS)
        m.visit(ast.parse(TARGET.read_text(encoding="utf-8")))
        body = DOC.read_text(encoding="utf-8")
        self.assertIn(f"{len(m.sites)} mutant", body)
        for name in (*mu.POLICY_FUNCS, *REAL_TESTS):
            self.assertIn(f"`{name}`", body)


def _measure_real() -> int:
    """Đo trên bộ test thật của repo (ghi kết quả vào tài liệu pilot bằng tay)."""
    report = mu.measure(TARGET, mu.POLICY_FUNCS, list(REAL_TESTS), ROOT, 300, 4)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(_measure_real()) if sys.argv[1:] == ["--measure"] else unittest.main()
