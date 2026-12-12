"""T-5409 (SPEC-deterministic-engineering, lớp 2): pilot kiểm thuộc tính bằng stdlib cho hàm quyết định thuần
`xt_merge_actor.check_verdict` (kiểu ở `xt_policy_types`).

Sinh input bằng `random.Random(seed)` (seed ghi ở fixture), rút gọn phản ví dụ bằng tay (tham lam, bước nhỏ nhất còn
làm vi phạm) và lưu ở `tests/fixtures/autonomy/property_pilot.json` để replay không cần sinh lại. Tính đơn điệu chỉ được
tuyên bố dưới tiền điều kiện khai rõ: bỏ tiền điều kiện thì bộ test phải tìm ra phản ví dụ (claim cố ý sai ở fixture).
Sinh lại phần phản ví dụ của fixture: `python3 tests/test_policy_properties.py --write-fixture`."""

from __future__ import annotations

import copy
import itertools
import json
import random
import sys
import unittest
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, Final, NamedTuple
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_merge_actor as ma
import xt_policy_types as pt

FIXTURE: Final = ROOT / "tests" / "fixtures" / "autonomy" / "property_pilot.json"
SEED: Final = 5409
CASES: Final = 1000
MIN_TESTED: Final = 100  # dưới mức này tiền điều kiện gần như loại hết ca: kết luận "đúng" là rỗng
Case = dict[str, Any]
Impl = Callable[[dict[str, Any], pt.ActorFacts], dict[str, Any]]

VERDICTS: Final = ("merge", "wait", "review", "human", "update")
WEIGHTS: Final = (6, 1, 1, 1, 1)
TEXTS: Final = ("CI xanh", "", "đã review ✓", "日本語", "x'; rm -rf /", "a" * 40)
STALE_TEXTS: Final = ("", "fetch lỗi", ma.STALE.format(branch="main"))
OPTIONAL: Final = (
    ("eligible", (True, False)),
    ("auto_merge_ok", (True, False)),
    ("next_rest", TEXTS),
    ("live_selector", TEXTS),
    (ma.STALE_KEY, STALE_TEXTS),
)
REQUIRED: Final = ("verdict", "reasons")  # lược đồ tối thiểu của quyết định merge: không rút gọn bỏ hai khoá này
RANK: Final = {"merge": 2, "wait": 1, "human": 0}  # càng cao càng cho đi tiếp; verdict lạ thấp hơn mọi verdict đã biết
FACTS: Final = (
    pt.ActorFacts("session"),
    pt.ActorFacts("steward", True),
    pt.ActorFacts("steward"),
    pt.ActorFacts("human"),
)


def is_merge(case: Case) -> bool:
    return case["verdict"] == "merge"


def is_stale(case: Case) -> bool:
    return bool(case.get(ma.STALE_KEY))


# Nguyên tử tiền điều kiện mà fixture được dùng (tên → vị từ); tên lạ là lỗi fixture.
PRE_ATOMS: Final[dict[str, Callable[[Case], bool]]] = {
    "merge": is_merge,
    "no_stale": lambda case: not is_stale(case),
    "stale": is_stale,
}


class Prop(NamedTuple):
    name: str
    pre: Callable[[Case], bool]
    holds: Callable[[Case, Impl], bool]


class Found(NamedTuple):
    index: int
    original: Case
    minimal: Case


class Outcome(NamedTuple):
    tested: int
    discarded: int
    found: Found | None


# --------------------------------------------------------------------------------------------- sinh input


def gen_case(rng: random.Random) -> Case:
    """Một quyết định merge-check hợp lệ về lược đồ (có `verdict`, `reasons`), khoá phụ ngẫu nhiên."""
    case: Case = {
        "pr": str(rng.randint(1, 9999)),
        "verdict": rng.choices(VERDICTS, weights=WEIGHTS)[0],
        "reasons": [rng.choice(TEXTS) for _ in range(rng.randint(0, 3))],
        "next": rng.choice(TEXTS),
    }
    for key, values in OPTIONAL:
        if rng.random() < 0.4:
            case[key] = rng.choice(values)
    return case


# ------------------------------------------------------------------------------------------- rút gọn tay


def smaller_text(text: str) -> Iterator[str]:
    if text:
        yield ""
    if len(text) > 1:
        yield text[:1]
    if len(text) > 2:
        yield text[: len(text) // 2]
    if len(text) > 1:  # bỏ một ký tự ở đầu/cuối: tới được cả khi ký tự cần giữ nằm giữa chuỗi
        yield text[1:]
        yield text[:-1]


def with_key(case: Case, key: str, value: object) -> Case:
    return {**case, key: value}


def drop_optional(case: Case) -> Iterator[Case]:
    for key in case:
        if key not in REQUIRED:
            yield {k: v for k, v in case.items() if k != key}


def drop_reasons(case: Case) -> Iterator[Case]:
    reasons = case["reasons"]
    for i in range(len(reasons)):
        yield with_key(case, "reasons", reasons[:i] + reasons[i + 1 :])


def shorten_reasons(case: Case) -> Iterator[Case]:
    reasons = case["reasons"]
    for i, text in enumerate(reasons):
        for smaller in smaller_text(text):
            yield with_key(case, "reasons", [*reasons[:i], smaller, *reasons[i + 1 :]])


def shorten_fields(case: Case) -> Iterator[Case]:
    for key, value in case.items():
        if isinstance(value, str) and key != "verdict":
            for smaller in smaller_text(value):
                yield with_key(case, key, smaller)


def clear_flags(case: Case) -> Iterator[Case]:
    for key, value in case.items():
        if value is True:
            yield with_key(case, key, False)


def shrinks(case: Case) -> Iterator[Case]:
    """Ứng viên đơn giản hơn đúng một bước (thứ tự cố định → kết quả tất định). Mỗi bước giảm một độ đo hữu hạn."""
    steps = (drop_optional, drop_reasons, shorten_reasons, shorten_fields, clear_flags)
    yield from itertools.chain.from_iterable(step(case) for step in steps)
    if case["verdict"] != "merge":
        yield with_key(case, "verdict", "merge")


def violates(prop: Prop, case: Case, impl: Impl) -> bool:
    return prop.pre(case) and not prop.holds(case, impl)


def shrink(case: Case, prop: Prop, impl: Impl) -> Case:
    """Tham lam: nhận ứng viên đầu tiên còn thoả tiền điều kiện mà vẫn vi phạm, lặp tới khi không còn bước nào."""
    for candidate in shrinks(case):
        if violates(prop, candidate, impl):
            return shrink(candidate, prop, impl)
    return case


def search(prop: Prop, impl: Impl = ma.check_verdict, seed: int = SEED, cases: int = CASES) -> Outcome:
    rng = random.Random(seed)
    tested = discarded = 0
    for index in range(cases):
        case = gen_case(rng)
        if not prop.pre(case):
            discarded += 1
            continue
        tested += 1
        if not prop.holds(case, impl):
            return Outcome(tested, discarded, Found(index, case, shrink(case, prop, impl)))
    return Outcome(tested, discarded, None)


# --------------------------------------------------------------------------------------------- thuộc tính


def verdict_of(case: Case, impl: Impl, facts: pt.ActorFacts) -> str:
    return str(impl(copy.deepcopy(case), facts)["verdict"])


def rank_of(case: Case, impl: Impl, actor: str, workflow: bool) -> int:
    facts = pt.ActorFacts(pt.actor_from(actor), workflow)
    return RANK.get(verdict_of(case, impl, facts), -1)


def non_increasing(values: list[int]) -> bool:
    return all(a >= b for a, b in itertools.pairwise(values))


def chain_holds(chain: list[list[Any]]) -> Callable[[Case, Impl], bool]:
    """Claim đơn điệu: cấu hình đứng trước trong `chain` không bao giờ cho verdict tệ hơn cấu hình đứng sau."""

    def holds(case: Case, impl: Impl) -> bool:
        return non_increasing([rank_of(case, impl, str(actor), bool(workflow)) for actor, workflow in chain])

    return holds


def is_other(case: Case) -> bool:
    return not is_merge(case)


def always(_case: Case) -> bool:
    return True


def is_stale_merge(case: Case) -> bool:
    return is_merge(case) and is_stale(case)


def passthrough_holds(case: Case, impl: Impl) -> bool:
    """Verdict khác `merge` → trả đúng đối tượng đầu vào, với mọi bên merge."""
    given = copy.deepcopy(case)
    return all(impl(given, facts) is given for facts in FACTS)


def dump(case: Case) -> str:
    return json.dumps(case, sort_keys=True, ensure_ascii=False)


def no_mutation_holds(case: Case, impl: Impl) -> bool:
    given = copy.deepcopy(case)
    for facts in FACTS:
        impl(given, facts)
    return dump(given) == dump(case)


def model_verdict(facts: pt.ActorFacts, stale: bool) -> str:
    """Mô hình độc lập (bảng quyết định viết lại từ đặc tả `merge_actor`, không gọi `check_verdict`)."""
    if facts.actor == "session":
        return "human" if stale else "merge"
    return "wait" if facts.actor == "steward" and facts.steward_workflow else "human"


def model_holds(case: Case, impl: Impl) -> bool:
    return all(verdict_of(case, impl, f) == model_verdict(f, is_stale(case)) for f in FACTS)


def stale_monotone_holds(case: Case, impl: Impl) -> bool:
    """Gỡ lý do fetch lỗi (giảm rủi ro) không làm verdict tệ đi."""
    clean = {k: v for k, v in case.items() if k != ma.STALE_KEY}
    return all(RANK.get(verdict_of(clean, impl, f), -1) >= RANK.get(verdict_of(case, impl, f), -1) for f in FACTS)


def eligible_cleared_holds(case: Case, impl: Impl) -> bool:
    """Verdict khác `merge` thì `eligible` không còn True (nhất quán với nhánh `wait`/`hold_stale`)."""
    results = (impl(copy.deepcopy(case), facts) for facts in FACTS)
    return all(r["verdict"] == "merge" or r.get("eligible") is not True for r in results)


CODE_PROPS: Final = (
    Prop("passthrough", is_other, passthrough_holds),
    Prop("no-mutation", always, no_mutation_holds),
    Prop("model", is_merge, model_holds),
    Prop("stale-monotone", is_stale_merge, stale_monotone_holds),
)
GAP_PROPS: Final = {"GAP-ELIGIBLE-NOT-CLEARED": Prop("eligible-cleared", is_merge, eligible_cleared_holds)}


def claim_prop(claim: dict[str, Any]) -> Prop:
    """Claim đơn điệu khai bằng dữ liệu → vị từ. Tiền điều kiện hay `expect` lạ là lỗi fixture (ValueError)."""
    unknown = [atom for atom in claim["pre"] if atom not in PRE_ATOMS]
    if unknown or claim["expect"] not in ("holds", "falsified"):
        raise ValueError(f"claim {claim['id']}: tiền điều kiện/expect lạ {unknown or claim['expect']!r}")
    atoms = [PRE_ATOMS[atom] for atom in claim["pre"]]
    return Prop(claim["id"], lambda case: all(atom(case) for atom in atoms), chain_holds(claim["chain"]))


# ------------------------------------------------------------------------------------------ mutant (sai cố ý)


def mutant_swap(decision: dict[str, Any], facts: pt.ActorFacts) -> dict[str, Any]:
    """Đảo `wait` ↔ `human`."""
    out = ma.check_verdict(decision, facts)
    swapped = {"wait": "human", "human": "wait"}.get(out["verdict"])
    return {**out, "verdict": swapped} if swapped else out


def mutant_stale_blind(decision: dict[str, Any], facts: pt.ActorFacts) -> dict[str, Any]:
    """Bỏ qua lý do fetch lỗi: phiên tự merge dù chính sách nhánh đích chưa xác minh."""
    return ma.check_verdict({k: v for k, v in decision.items() if k != ma.STALE_KEY}, facts)


def mutant_mutating(decision: dict[str, Any], facts: pt.ActorFacts) -> dict[str, Any]:
    """Sửa tại chỗ quyết định của nơi gọi."""
    decision.pop("next_rest", None)
    return ma.check_verdict(decision, facts)


# mutant → thuộc tính tối thiểu phải bắt được nó trong CASES ca.
MUTANTS: Final[dict[str, tuple[Impl, set[str]]]] = {
    "swap": (mutant_swap, {"model", "R-WORKFLOW"}),
    "stale-blind": (mutant_stale_blind, {"model"}),  # đơn điệu một mình không thấy: cần mô hình đối chiếu
    "mutating": (mutant_mutating, {"no-mutation"}),
}


# ------------------------------------------------------------------------------------------------- fixture


def load_fixture() -> dict[str, Any]:
    return dict(json.loads(FIXTURE.read_text(encoding="utf-8")))


def entry_prop(entry: dict[str, Any]) -> Prop:
    return GAP_PROPS[entry["id"]] if entry["id"] in GAP_PROPS else claim_prop(entry)


def counterexample(found: Found | None) -> dict[str, Any] | None:
    if found is None:
        return None
    return {"found_index": found.index, "original_size": len(dump(found.original)), "case": found.minimal}


def build_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Tính lại phần phản ví dụ của fixture từ seed + claim (phần tay viết giữ nguyên)."""
    out = copy.deepcopy(doc)
    for entry in [*out["claims"], *out["gaps"]]:
        entry["counterexample"] = counterexample(search(entry_prop(entry), seed=out["seed"], cases=out["cases"]).found)
    return out


def write_fixture() -> None:
    document = json.dumps(build_document(load_fixture()), ensure_ascii=False, indent=2)
    FIXTURE.write_text(document + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------------------------- test


class GeneratorTest(unittest.TestCase):
    def test_same_seed_same_inputs_and_fixture_records_it(self) -> None:
        def draw(seed: int) -> list[Case]:
            rng = random.Random(seed)
            return [gen_case(rng) for _ in range(50)]

        self.assertEqual(draw(SEED), draw(SEED))
        self.assertNotEqual(draw(SEED), draw(SEED + 1))
        doc = load_fixture()
        self.assertEqual((doc["seed"], doc["cases"]), (SEED, CASES))

    def test_every_generated_case_is_a_valid_decision(self) -> None:
        rng = random.Random(SEED)
        cases = [gen_case(rng) for _ in range(CASES)]
        self.assertEqual({c["verdict"] for c in cases}, set(VERDICTS))
        self.assertTrue(all(isinstance(c["reasons"], list) and "verdict" in c for c in cases))
        self.assertTrue(any(c["reasons"] == [] for c in cases))
        self.assertTrue(any(any(not t.isascii() for t in c["reasons"]) for c in cases))  # Unicode có mặt


class ShrinkerTest(unittest.TestCase):
    def test_smaller_text_edge_cases(self) -> None:
        self.assertEqual(list(smaller_text("")), [])
        self.assertEqual(list(smaller_text("é")), [""])
        self.assertEqual(list(smaller_text("日本語")), ["", "日", "日", "本語", "日本"])
        self.assertEqual(list(smaller_text("abcd")), ["", "a", "ab", "bcd", "abc"])
        self.assertEqual(list(smaller_text("ab")), ["", "a", "b", "a"])

    def test_shrink_reaches_minimum_and_keeps_precondition(self) -> None:
        prop = Prop("no-x", is_merge, lambda case, _impl: "x" not in case.get("next", ""))
        big = {"pr": "42", "verdict": "merge", "reasons": ["a", "日本語"], "next": "đxđ", "eligible": True}
        small = shrink(big, prop, ma.check_verdict)
        self.assertEqual(small, {"verdict": "merge", "reasons": [], "next": "x"})
        self.assertTrue(violates(prop, small, ma.check_verdict))
        # verdict khác merge vi phạm tiền điều kiện nên không bao giờ được chọn; verdict đổi về merge khi vẫn vi phạm.
        other = {**big, "verdict": "human"}
        self.assertFalse(violates(prop, other, ma.check_verdict))
        self.assertEqual(
            shrink(other, Prop("p", always, lambda c, _i: "x" not in c.get("next", "")), ma.check_verdict)["verdict"],
            "merge",
        )

    def test_shrink_leaves_a_minimal_case_alone(self) -> None:
        prop = Prop("never", always, lambda _case, _impl: False)
        minimal = {"verdict": "merge", "reasons": []}
        self.assertEqual(shrink(minimal, prop, ma.check_verdict), minimal)


class ClaimValidationTest(unittest.TestCase):
    def test_unknown_precondition_or_expect_is_a_fixture_error(self) -> None:
        base = {"id": "X", "pre": ["merge"], "chain": [["human", False]], "expect": "holds"}
        claim_prop(base)
        for bad in ({"pre": ["merge", "typo"]}, {"expect": "maybe"}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "lạ"):
                claim_prop({**base, **bad})

    def test_workflow_only_for_steward(self) -> None:
        holds = chain_holds([["human", True]])
        with self.assertRaisesRegex(ValueError, "chỉ đặt khi"):
            holds({"verdict": "merge", "reasons": []}, ma.check_verdict)


class PropertyTest(unittest.TestCase):
    def test_code_properties_hold_on_the_real_function(self) -> None:
        for prop in CODE_PROPS:
            with self.subTest(prop=prop.name):
                out = search(prop)
                self.assertIsNone(out.found, out.found)
                self.assertGreaterEqual(out.tested, MIN_TESTED, out)
                self.assertEqual(out.tested + out.discarded, CASES)

    def test_declared_claims_follow_their_expectation(self) -> None:
        claims = load_fixture()["claims"]
        self.assertEqual({c["expect"] for c in claims}, {"holds", "falsified"})
        for claim in claims:
            with self.subTest(claim=claim["id"]):
                out = search(claim_prop(claim))
                self.assertEqual(out.found is not None, claim["expect"] == "falsified", out)
                self.assertGreaterEqual(out.tested, MIN_TESTED if claim["expect"] == "holds" else 1)

    def test_wrong_claim_differs_from_right_claim_only_by_precondition(self) -> None:
        by_id = {c["id"]: c for c in load_fixture()["claims"]}
        right, wrong = by_id["R-ACTOR"], by_id["W-ACTOR-NO-PRECONDITION"]
        self.assertEqual(right["chain"], wrong["chain"])
        self.assertEqual(set(right["pre"]) - set(wrong["pre"]), {"no_stale"})
        self.assertIsNone(search(claim_prop(right)).found)
        self.assertIsNotNone(search(claim_prop(wrong)).found)

    def test_mutants_are_killed_and_real_function_is_not(self) -> None:
        claims = [claim_prop(c) for c in load_fixture()["claims"] if c["expect"] == "holds"]
        props = [*CODE_PROPS, *claims]
        for name, (impl, expected) in MUTANTS.items():
            with self.subTest(mutant=name):
                killed = {p.name for p in props if search(p, impl).found is not None}
                self.assertLessEqual(expected, killed)
        self.assertEqual([p.name for p in props if search(p).found is not None], [])


class CounterexampleFixtureTest(unittest.TestCase):
    def entries(self) -> list[dict[str, Any]]:
        doc = load_fixture()
        return [e for e in [*doc["claims"], *doc["gaps"]] if e["counterexample"] is not None]

    def test_fixture_equals_fresh_regeneration(self) -> None:
        doc = load_fixture()
        self.assertEqual(build_document(doc), doc)

    def test_stored_counterexamples_are_minimal(self) -> None:
        entries = self.entries()
        self.assertGreaterEqual(len(entries), 3)
        for entry in entries:
            prop, case = entry_prop(entry), entry["counterexample"]["case"]
            with self.subTest(entry=entry["id"]):
                self.assertTrue(violates(prop, case, ma.check_verdict))
                self.assertLess(len(dump(case)), entry["counterexample"]["original_size"])
                self.assertEqual([c for c in shrinks(case) if violates(prop, c, ma.check_verdict)], [])

    def test_replay_needs_no_generator(self) -> None:
        with mock.patch.object(random, "Random", side_effect=AssertionError("replay không được sinh lại")):
            for entry in self.entries():
                case = entry["counterexample"]["case"]
                with self.subTest(entry=entry["id"]):
                    self.assertTrue(violates(entry_prop(entry), case, ma.check_verdict))

    def test_falsified_entries_have_counterexamples_and_holding_ones_do_not(self) -> None:
        for claim in load_fixture()["claims"]:
            with self.subTest(claim=claim["id"]):
                self.assertEqual(claim["counterexample"] is not None, claim["expect"] == "falsified")

    def test_known_gap_is_still_open(self) -> None:
        """`human`/`steward` không workflow giữ `eligible: true` dù verdict không còn `merge`. Hành vi bị ghim ở
        `test_policy_types` (parity với bản cũ) nên pilot chỉ ghi phản ví dụ; khi sửa thì cập nhật fixture."""
        gaps = load_fixture()["gaps"]
        self.assertEqual([g["id"] for g in gaps], list(GAP_PROPS))
        for gap in gaps:
            with self.subTest(gap=gap["id"]):
                self.assertEqual(gap["counterexample"]["case"], {"verdict": "merge", "reasons": [], "eligible": True})


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-fixture"]:
        write_fixture()
    else:
        unittest.main()
