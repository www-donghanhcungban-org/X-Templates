"""Bộ chiếu của T-5413: bảng ánh xạ trường model ↔ đầu vào hàm quyết định thật, và hai chiều chiếu.

`Facts` là bộ dữ kiện tối thiểu quyết định verdict của một PR ở một thời điểm (check, review, tụt sau, contract, ghim
head). Chiều xuôi: `to_model` (→ `State`/`Pr` của `merge_model`) và `to_real` (→ PR dạng `xt` + sha ghim). Chiều ngược:
`facts_of` (state model → Facts) và `from_real` (PR thật → Facts). Chiếu từ model sang thật mất đúng hai thứ, đều ghi ở
`canon` và `MAPPING`: kết quả của check ở head cũ (rollup GitHub chỉ nói về head hiện tại) và cờ tụt sau khi contract
là `loose` (GitHub chỉ báo `BEHIND` khi nhánh đích đòi cập nhật). Chỉ import `merge_model`; không import mã sản xuất.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from typing import Any, NamedTuple

import merge_model as mm

HEAD = "a" * 40  # head hiện tại của PR (sha cụ thể là cách chiếu cờ `fresh`, giả định A3 của model)
OLD = "b" * 40  # head đã bị thay (check/review/ghim cũ)
REVIEW_AT = "2026-12-01T10:00:00Z"
PROTECTED = "src/widgets/"  # đường dẫn thuộc diện review D-781 (acceptance_paths) trong cấu hình chiếu
CHECKS = ("none", "pass_fresh", "pass_stale", "fail_fresh", "fail_stale")
REVIEWS = ("na", "none", "ok_fresh", "ok_stale", "changes_fresh", "changes_stale")
POLICIES = mm.POLICIES
PINS = ("fresh", "stale")
STALE_CHECK = "stale"  # dạng chuẩn của pass_stale/fail_stale phía thật (rollup đang chạy lại, không thấy kết quả cũ)


class Facts(NamedTuple):
    check: str
    review: str
    behind: bool
    policy: str
    pin: str | None  # None = chưa có quyết định merge (chưa có lệnh ghim head)
    decided: str | None = None  # contract lúc quyết, chỉ khi khác contract hiện tại (phía thật không có khái niệm này)


def _row(model: str, kind: str, real: str, rule: str) -> dict[str, str]:
    return {"model": model, "kind": kind, "real": real, "rule": rule}


MAPPING: list[dict[str, str]] = [
    _row("State.ext", "not_mapped", "—", "số commit ngoài chỉ làm PR tụt sau; hệ quả đã nằm ở Pr.behind"),
    _row(
        "State.policy",
        "mapped",
        "luật nhánh đích: có đòi cập nhật theo đích hay không",
        "chỉ vào hàm thật qua mergeStateStatus",
    ),
    _row("State.prs", "mapped", "một PR một lần gọi hàm thật", "model chỉ có PR độc lập; chiếu từng PR riêng"),
    _row(
        "Pr.needs_review",
        "mapped",
        "files có đường dẫn dưới PROTECTED (src/widgets/)",
        "chọn merge_check_result (cần review) thay vì optional_review_decision, như _merge_eval",
    ),
    _row("Pr.h", "not_mapped", "headRefOid", "đếm đời head; verdict chỉ cần cờ fresh (A3) nên không chiếu số"),
    _row("Pr.behind", "mapped", "mergeStateStatus", "BEHIND khi behind và policy strict; ngược lại CLEAN"),
    _row(
        "Pr.check",
        "mapped",
        "statusCheckRollup",
        "pass_fresh=SUCCESS, fail_fresh=FAILURE, stale=IN_PROGRESS (run lại), none=rỗng",
    ),
    _row(
        "Pr.review",
        "mapped",
        "xtReviews[{head, clean, at}]",
        "fresh=head trùng headRefOid, stale=head cũ; ok=clean true, changes=clean false",
    ),
    _row(
        "Pr.intent", "mapped", "lệnh gh pr merge --match-head-commit", "có intent = có lệnh merge; ghim chiếu sang pin"
    ),
    _row(
        "Pr.landed",
        "not_mapped",
        "—",
        "ảnh chụp lúc vào nhánh đích; phía thật đánh giá trạng thái trước merge, không có ảnh chụp",
    ),
    _row(
        "Intent.fresh",
        "mapped",
        "sha sau --match-head-commit so với headRefOid",
        "fresh = bằng headRefOid; stale = sha cũ",
    ),
    _row(
        "Intent.policy",
        "mapped",
        "—",
        "hàm thật luôn đọc contract hiện tại; chỉ Facts.decided mang nó để lộ biến thể policy_cu ở trace",
    ),
    _row(
        "Mark.value",
        "mapped",
        "conclusion của rollup / clean của review",
        "pass↔SUCCESS, fail↔FAILURE; ok↔clean true, changes↔clean false",
    ),
    _row(
        "Mark.fresh",
        "mapped",
        "head của dấu so với headRefOid",
        "review: so head; check: rollup chỉ nói về head hiện tại nên stale thành IN_PROGRESS",
    ),
    _row(
        "Landed.check",
        "not_mapped",
        "—",
        "ảnh chụp bằng chứng lúc vào; phía thật đánh giá cùng bằng chứng ở bước merge ngay trước đó",
    ),
    _row("Landed.review", "not_mapped", "—", "như Landed.check"),
    _row("Landed.behind", "not_mapped", "—", "như Landed.check"),
    _row("Landed.policy", "not_mapped", "—", "như Landed.check"),
    _row("Facts.check", "mapped", "statusCheckRollup", "xem Pr.check"),
    _row("Facts.review", "mapped", "files + xtReviews", "na = không thuộc diện review; còn lại xem Pr.review"),
    _row("Facts.behind", "mapped", "mergeStateStatus", "xem Pr.behind"),
    _row("Facts.policy", "mapped", "mergeStateStatus", "xem State.policy"),
    _row("Facts.pin", "mapped", "--match-head-commit", "None = chưa có lệnh merge; fresh/stale xem Intent.fresh"),
    _row("Facts.decided", "mapped", "—", "xem Intent.policy"),
    _row(
        "step.decide",
        "mapped",
        "check_verdict(merge_check_result | optional_review_decision, ActorFacts(session))",
        "cho phép khi verdict merge và eligible",
    ),
    _row(
        "step.merge",
        "mapped",
        "guard._rule_decision + guard.decide (lệnh gh pr merge ghim head)",
        "cho phép khi mã RULE_ALLOW",
    ),
]

ASSUMPTIONS: list[dict[str, str]] = [
    {
        "id": "C1",
        "text": "Bên merge là session (A7): merge_actor và workflow steward không đổi bằng chứng cần có nên không chiếu; ca steward/human/base_stale ghi ở divergences.",
    },
    {
        "id": "C2",
        "text": "GitHub báo BEHIND chỉ khi nhánh đích đòi PR cập nhật (strict); loose thì CLEAN. Đây là luật của GitHub, không phải mã của khung.",
    },
    {
        "id": "C3",
        "text": "Rollup GitHub chỉ nói về head hiện tại: check của head cũ không hiện; head đổi thì run mới đang chạy (IN_PROGRESS).",
    },
    {
        "id": "C4",
        "text": "Review ở head cũ không mang qua (baseMergeOf rỗng); trường hợp mang qua (cập nhật nhánh sạch) là DIV-CARRY.",
    },
    {
        "id": "C5",
        "text": "Hàm thật chọn đường review theo diện D-781 như _merge_eval; chiếu chọn đường bằng cờ needs_review, test đối chiếu với _bench_pr.",
    },
    {
        "id": "C6",
        "text": "Bước merge phía thật là guard với merge-check đã mock bằng đúng kết quả của hàm quyết định thật; không gọi git/gh, không merge gì.",
    },
    {
        "id": "C7",
        "text": "Mỗi lần so là một PR độc lập, một check bắt buộc tên `quality`; hàng đợi nhiều PR không được chiếu.",
    },
]


def enumerate_facts() -> list[Facts]:
    """Toàn bộ không gian dữ kiện của model: 5 check × 6 review × 2 tụt sau × 2 contract × 2 ghim (không cần BFS)."""
    return [Facts(*row) for row in itertools.product(CHECKS, REVIEWS, (False, True), POLICIES, PINS)]


def canon(facts: Facts) -> Facts:
    """Dạng chuẩn sau một vòng model → thật → model: check cũ gộp thành `stale`; tụt sau chỉ còn nghĩa khi strict."""
    check = STALE_CHECK if facts.check.endswith("_stale") else facts.check
    return facts._replace(check=check, behind=facts.behind and facts.policy == "strict")


def _mark(token: str) -> mm.Mark | None:
    if token in ("none", "na"):
        return None
    if token == STALE_CHECK:
        return mm.Mark("pass", False)
    value, _, age = token.partition("_")
    return mm.Mark(value, age == "fresh")


def to_model(facts: Facts) -> tuple[mm.State, mm.Pr]:
    """Facts → state một PR của model (cùng `merge_model.State`/`Pr` mà BFS dùng)."""
    intent = None if facts.pin is None else mm.Intent(facts.pin == "fresh", facts.decided or facts.policy)
    pr = mm.Pr(
        needs_review=facts.review != "na",
        behind=facts.behind,
        check=_mark(facts.check),
        review=_mark(facts.review),
        intent=intent,
    )
    return mm.State(0, facts.policy, (pr,)), pr


def _name(mark: mm.Mark | None) -> str:
    return "none" if mark is None else f"{mark.value}_{'fresh' if mark.fresh else 'stale'}"


def facts_of(state: mm.State, pr: mm.Pr) -> Facts:
    """State model → Facts (ngược của `to_model`; PR đã vào nhánh đích không có Facts)."""
    intent = pr.intent
    pin = None if intent is None else "fresh" if intent.fresh else "stale"
    decided = intent.policy if intent is not None and intent.policy != state.policy else None
    review = _name(pr.review) if pr.needs_review else "na"
    return Facts(_name(pr.check), review, pr.behind, state.policy, pin, decided)


def _rollup(check: str) -> list[dict[str, str]]:
    if check == "none":
        return []
    status = "IN_PROGRESS" if check.endswith("_stale") else "COMPLETED"
    conclusion = {"pass": "SUCCESS", "fail": "FAILURE"}[check.split("_")[0]] if status == "COMPLETED" else ""
    return [{"__typename": "CheckRun", "name": "quality", "status": status, "conclusion": conclusion}]


def _reviews(review: str) -> list[dict[str, Any]]:
    if review in ("na", "none"):
        return []
    value, _, age = review.partition("_")
    return [{"head": HEAD if age == "fresh" else OLD, "clean": value == "ok", "at": REVIEW_AT}]


def _files(needs_review: bool) -> list[dict[str, Any]]:
    stem = "src/widgets/render" if needs_review else "src/core/total"
    return [
        {"path": f"{stem}.py", "additions": 5, "deletions": 1},
        {"path": f"tests/test_{stem.rsplit('/', 1)[1]}.py", "additions": 5, "deletions": 0},
    ]


def to_real(facts: Facts) -> tuple[dict[str, Any], str | None]:
    """Facts → (PR dạng `xt`, sha ghim của lệnh merge). Phần cố định của PR là một PR hợp lệ, làn nhanh, không xung đột."""
    behind = facts.behind and facts.policy == "strict"
    pr = {
        "number": 7,
        "repo": "o/r",
        "title": "fix(core): sửa lỗi hiển thị tiếng Việt",
        "state": "OPEN",
        "isDraft": False,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "BEHIND" if behind else "CLEAN",
        "reviewDecision": "",
        "headRefOid": HEAD,
        "baseRefName": "main",
        "labels": [],
        "statusCheckRollup": _rollup(facts.check),
        "files": _files(facts.review != "na"),
        "xtReviews": _reviews(facts.review),
    }
    pin = None if facts.pin is None else HEAD if facts.pin == "fresh" else OLD
    return pr, pin


def _check_of(rollup: list[Mapping[str, Any]]) -> str:
    if not rollup:
        return "none"
    if any(c["status"] != "COMPLETED" for c in rollup):
        return STALE_CHECK
    return "pass_fresh" if all(c["conclusion"] == "SUCCESS" for c in rollup) else "fail_fresh"


def _review_of(pr: Mapping[str, Any]) -> str:
    if not any(str(f["path"]).startswith(PROTECTED) for f in pr["files"]):
        return "na"
    if not pr["xtReviews"]:
        return "none"
    last = pr["xtReviews"][-1]
    return f"{'ok' if last['clean'] else 'changes'}_{'fresh' if last['head'] == pr['headRefOid'] else 'stale'}"


def from_real(pr: Mapping[str, Any], pin: str | None, policy: str) -> Facts:
    """PR thật + sha ghim + contract (cấu hình nhánh đích, không nằm trong PR) → Facts dạng chuẩn."""
    pin_state = None if pin is None else "fresh" if pin == pr["headRefOid"] else "stale"
    return Facts(
        _check_of(pr["statusCheckRollup"]), _review_of(pr), pr["mergeStateStatus"] == "BEHIND", policy, pin_state
    )
