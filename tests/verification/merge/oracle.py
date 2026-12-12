"""Hai oracle độc lập của T-5413: đáp án "PR có được merge không" viết thẳng từ SPEC (DE-I01, DE-I02, DE-I03), không
import model, bộ chiếu, hàm quyết định thật hay mã sản xuất nào — không có gì để chia sẻ với hai phía được kiểm.

- `model_oracle` đọc PR theo từ vựng của model (dấu `{value, fresh}`, cờ `behind`, `policy`);
- `real_oracle` đọc PR theo từ vựng GitHub (rollup, `mergeStateStatus`, review ở `headRefOid`, ghim head).
Hai hàm không gọi chung hàm phụ nào (test dựng cây AST kiểm). Cả hai trả `{"decide", "merge", "blocker"}`: `decide` =
bước `pr next` cho phép quyết merge; `merge` = lệnh merge ghim head được nhánh đích nhận; `blocker` = lớp chặn đầu tiên
theo thứ tự ci, behind, review (thứ tự `_merge_blockers` của hàm thật: CI trước, tụt sau, rồi review).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

PROTECTED_PREFIX = "src/widgets/"  # đường dẫn thuộc diện review D-781 trong cấu hình chiếu của T-5413


def _model_result(blockers: Sequence[str], pinned: bool) -> dict[str, Any]:
    return {"decide": not blockers, "merge": not blockers and pinned, "blocker": next(iter(blockers), "none")}


def _real_result(blockers: Sequence[str], pinned: bool) -> dict[str, Any]:
    allowed = len(blockers) == 0
    return {"decide": allowed, "merge": allowed and pinned, "blocker": blockers[0] if blockers else "none"}


def _mark_good(mark: Mapping[str, Any] | None, want: str) -> bool:
    return mark is not None and mark["value"] == want and bool(mark["fresh"])


def model_oracle(pr: Mapping[str, Any], policy: str, pin_fresh: bool) -> dict[str, Any]:
    """`pr`: `{needs_review, behind, check, review}` với `check`/`review` là `{value, fresh}` hoặc None."""
    blockers: list[str] = []
    if not _mark_good(pr["check"], "pass"):
        blockers.append("ci")
    if policy == "strict" and pr["behind"]:
        blockers.append("behind")
    if pr["needs_review"] and not _mark_good(pr["review"], "ok"):
        blockers.append("review")
    return _model_result(blockers, pin_fresh)


def _rollup_green(rollup: Sequence[Mapping[str, Any]]) -> bool:
    return bool(rollup) and all(c.get("status") == "COMPLETED" and c.get("conclusion") == "SUCCESS" for c in rollup)


def _needs_review(pr: Mapping[str, Any]) -> bool:
    return any(str(f["path"]).startswith(PROTECTED_PREFIX) for f in pr["files"])


def _review_clean_at_head(pr: Mapping[str, Any]) -> bool:
    at_head = sorted((r for r in pr["xtReviews"] if r["head"] == pr["headRefOid"]), key=lambda r: r["at"])
    return bool(at_head) and bool(at_head[-1]["clean"]) and not at_head[-1].get("inconclusive")


def real_oracle(pr: Mapping[str, Any], pin: str | None) -> dict[str, Any]:
    """`pr`: PR theo dạng GitHub/`xt`; `pin`: sha trong `--match-head-commit` (None = chưa có lệnh merge)."""
    blockers: list[str] = []
    if not _rollup_green(pr["statusCheckRollup"]):
        blockers.append("ci")
    if pr["mergeStateStatus"] == "BEHIND":
        blockers.append("behind")
    if _needs_review(pr) and not _review_clean_at_head(pr):
        blockers.append("review")
    return _real_result(blockers, pin is not None and pin == pr["headRefOid"])
