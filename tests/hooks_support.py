"""Hàm dùng chung của các tệp `test_hooks*.py`: chạy hook thật, gọi `.claude/hooks/guard.py` trong tiến trình.

Nhập module này đặt `XT_GUARD_PHASE`/`XT_GUARD_POLICY` cho cả tiến trình test.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
import unittest.mock as mock

ROOT = Path(__file__).resolve().parent.parent

# Luật guard được test ở pha harden; pha build nới hành động cục bộ (ADR-0040) — test riêng ở BuildPhaseGuardTest.
os.environ.setdefault("XT_GUARD_PHASE", "harden")

# Test bộ luật ở chế độ strict (hỏi); chính sách mặc định — ask nguy hiểm → deny, còn lại cho qua (ADR-0018) — test riêng ở
# GuardPolicyTest.
os.environ["XT_GUARD_POLICY"] = "strict"


def posixpath_expand(p: str) -> str:
    return os.path.normpath(os.path.expanduser(p))


HOOKS = ROOT / ".claude" / "hooks"


def run_hook(
    name: str, payload: dict | str, project_dir: Path | None = None, extra_env: dict | None = None
) -> tuple[int, str, str]:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project_dir or ROOT), **(extra_env or {}))
    data = payload if isinstance(payload, str) else json.dumps(payload)
    r = subprocess.run(["bash", str(HOOKS / name)], input=data, capture_output=True, text=True, env=env, timeout=120)
    return r.returncode, r.stdout, r.stderr


def decision(out: str) -> str | None:
    if not out.strip():
        return None
    return json.loads(out)["hookSpecificOutput"].get("permissionDecision")


def context(out: str) -> str:
    """`additionalContext` của hook (rỗng khi hook không in gì)."""
    return json.loads(out)["hookSpecificOutput"].get("additionalContext", "") if out.strip() else ""


def _guard():
    sys.path.insert(0, str(HOOKS))
    import guard

    return guard


def guard_decision(mode: str, arg: str, root: Path = ROOT, policy: str = "strict") -> str | None:
    """Quyết định của guard.py gọi trong tiến trình test — như hook ở chế độ `policy`, khỏi bash + một tiến trình python
    (dưới coverage ~200 ms mỗi lần). Bảng ca dùng hàm này; mỗi lớp giữ ca `via_hook` cho đường ống hook thật."""
    g = _guard()
    with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(root), "XT_GUARD_POLICY": policy}):
        if mode == "bash":
            out = g.bash_decision(arg, str(root))
        else:
            d, r = g.edit_decision(arg, str(root))
            out = {"decision": d, "reason": r}
        if policy != "strict":
            out = g.apply_policy(out)
    return str(out["decision"]) or None
