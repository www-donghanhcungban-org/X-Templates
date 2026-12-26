"""Phía hàm quyết định thật của T-5413: gọi đúng hàm sản xuất trên PR đã chiếu, không viết lại luật nào.

- bước quyết (`decide`, tức `pr next` cho phép merge): `xt.merge_check_result` (PR thuộc diện review D-781) hoặc
  `xt.optional_review_decision` (không thuộc diện), rồi `xt_merge_actor.check_verdict` với bên merge `session`;
- bước merge (`merge_code`): `guard._rule_decision` + `guard.decide` trên lệnh `gh pr merge … --match-head-commit <pin>`,
  với `merge_check` của guard thay bằng đúng kết quả của bước quyết (không gọi git/gh, không merge gì).
Không import `merge_model`, bộ chiếu hay oracle: phía này chỉ biết PR dạng `xt`.
"""

from __future__ import annotations

import contextlib
import os
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
for _dir in (ROOT / "scripts", ROOT / ".claude" / "hooks"):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

import guard
import xt
import xt_autonomy_bench as ab
from xt_merge_actor import STALE_KEY, check_verdict
from xt_policy_types import ActorFacts, actor_from

RISK_PATHS = ["src/widgets/*"]  # acceptance_paths của cấu hình chiếu, dạng glob như `_merge_eval` đưa vào
AUTONOMY = 3
GUARD_ENV = {"XT_GUARD_PHASE": "harden", "GH_REPO": "github.com/o/r", "GH_HOST": "github.com"}
ALLOW_CODE = "RULE_ALLOW"
__all__ = ["ALLOW_CODE", "Real", "STALE_KEY", "guard", "xt"]


class Real(contextlib.AbstractContextManager["Real"]):
    """Giữ thư mục dự án giả và môi trường guard trong suốt phiên đánh giá."""

    def __init__(self) -> None:
        self._stack = contextlib.ExitStack()
        self.root = ""

    def __enter__(self) -> Real:
        self.root = self._stack.enter_context(tempfile.TemporaryDirectory(prefix="xt-merge-conf-"))
        self._stack.enter_context(mock.patch.dict(os.environ, {**GUARD_ENV, "CLAUDE_PROJECT_DIR": self.root}))
        return self

    def __exit__(self, *exc: object) -> None:
        self._stack.close()

    def check(self, pr: dict[str, Any], review_path: bool) -> dict[str, Any]:
        """Kết quả merge-check trước bước chọn bên merge: đường review của `_merge_eval` theo diện D-781."""
        if review_path:
            return xt.merge_check_result(pr, AUTONOMY, RISK_PATHS, True, "harden")
        return xt.optional_review_decision(pr, AUTONOMY, [], True, "harden")

    def decide(
        self, pr: dict[str, Any], review_path: bool, actor: str = "session", workflow: bool = False
    ) -> dict[str, Any]:
        """Quyết định cuối của `on_check`: merge-check rồi chọn bên merge. `session` là bên mặc định của chiếu."""
        return check_verdict(self.check(pr, review_path), ActorFacts(actor_from(actor), workflow))

    def decide_stale(self, pr: dict[str, Any], review_path: bool, why: str) -> dict[str, Any]:
        """Như `decide` (bên session) nhưng nhánh đích không fetch được (`base_stale`)."""
        return check_verdict({**self.check(pr, review_path), STALE_KEY: why}, ActorFacts(actor_from("session")))

    def bench(self, pr: dict[str, Any], review_path: bool) -> dict[str, Any]:
        """Cùng PR qua đường của `autonomy-bench` (chọn theo khoá `merge_review`)."""
        inp = {
            "pr": pr,
            "autonomy": AUTONOMY,
            "risk_paths": RISK_PATHS if review_path else [],
            "hard_auto": True,
            "merge_review": "required" if review_path else "optional",
        }
        result: dict[str, Any] = ab._bench_pr(inp, ab.BenchEnv(Path(self.root), xt))
        return result

    def merge_code(self, decision: dict[str, Any], pin: str) -> str:
        """Mã quyết định của guard cho lệnh merge ghim `pin`, với merge-check = `decision`."""
        command = f"gh pr merge {decision['pr']} --squash --match-head-commit {pin}"
        result = {**decision, "host": "github.com"}
        with mock.patch.object(guard, "merge_check", return_value=result):
            raw = guard._rule_decision("bash", {"tool_input": {"command": command}, "cwd": self.root}, self.root)
        return str(guard.decide(raw).code)
