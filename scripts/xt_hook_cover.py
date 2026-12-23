"""`doctor`: hook guard có phủ tool PowerShell và tool MCP không, và `claude_min_version` đã khai chưa (T-5823, ADR-0184).

Bản cài cũ hoặc settings dự án tự sửa có thể thiếu matcher: tool đó chạy không qua guard mà không ai thấy. Hook của khung
dựa vào tính năng theo phiên bản Claude Code, nên dự án phải khai bản tối thiểu. Chỉ cảnh báo, chỉ đọc, chỉ stdlib.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

EXACT_RE = re.compile(r"[\w\-, |]*", re.ASCII)
VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
TOOLS = {  # tool mẫu → tên gọi trong cảnh báo
    "PowerShell": "tool PowerShell",
    "mcp__shell__execute_command": "tool MCP chạy lệnh (`mcp__.*`)",
    "mcp__filesystem__write_file": "tool MCP ghi tệp (`mcp__.*`)",
}


def covers(matcher: object, tool: str) -> bool:
    """Matcher của Claude Code có khớp tên tool (docs hooks §Matcher patterns, đọc 2026-12-23): vắng, rỗng, `*` là mọi
    tool; chỉ chữ, số, `_`, `-`, khoảng trắng, `,`, `|` là danh sách tên đúng nguyên; còn lại là regex không neo."""
    if matcher in (None, "", "*"):
        return True
    if not isinstance(matcher, str):
        return False
    if EXACT_RE.fullmatch(matcher):
        return tool in [part.strip() for part in re.split(r"[|,]", matcher)]
    try:
        return re.search(matcher, tool) is not None
    except re.error:
        return False


def guard_matchers(hooks: dict[str, Any]) -> Iterator[object]:
    """Matcher của các mục `PreToolUse` có lệnh gọi guard; hook khác của dự án (ghi nhật ký…) không tính là phủ."""
    entries = hooks.get("PreToolUse")
    for entry in entries if isinstance(entries, list) else []:
        handlers = entry.get("hooks") if isinstance(entry, dict) else None
        handlers = [h for h in handlers if isinstance(h, dict)] if isinstance(handlers, list) else []
        if any("guard" in str(h.get("command")) for h in handlers):
            yield entry.get("matcher")


def problems(hooks: dict[str, Any], minimum: str) -> list[str]:
    """Các dòng cảnh báo cho khối `hooks` của settings dự án và giá trị `claude_min_version` trong xt.yaml."""
    seen = list(guard_matchers(hooks))
    missing = [label for tool, label in TOOLS.items() if not any(covers(m, tool) for m in seen)]
    found = (
        [f"hook guard ở PreToolUse không phủ {', '.join(missing)} — chạy lại install.py (T-5823)"] if missing else []
    )
    if not VERSION_RE.fullmatch(minimum):
        state = f"`{minimum}` không phải X.Y.Z" if minimum else "chưa khai"
        found.append(
            f"xt.yaml `claude_min_version` {state}: hook của khung cần bản Claude Code tối thiểu, bản cũ hơn bỏ qua hook "
            "mà không báo — chạy lại install.py để điền (T-5823)"
        )
    return found


def doctor(runtime: ModuleType, base: Path) -> list[Any]:
    hooks = (runtime._read_json_obj(base / ".claude" / "settings.json") or {}).get("hooks")
    if not isinstance(hooks, dict):  # nhóm `hooks` của doctor đã báo lỗi
        return []
    minimum = str(runtime._xt_keys(base).get("claude_min_version", "")).strip()
    return [runtime.Finding("hook-cover", "warn", msg) for msg in problems(hooks, minimum)]
