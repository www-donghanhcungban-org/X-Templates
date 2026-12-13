"""Tách token cho truy xuất lexical của XCE (T-5514). Chỉ stdlib, tất định.

Mỗi từ ứng viên (chữ-số-gạch dưới, có thể nối bằng `-` hoặc `.`: `parse_blocks`, `HTTPServer`, `BASE-GATE-003`, `T-5514`,
`Outer.method`) cho ra **cả tên ghép** (viết thường, bỏ ký tự phân cách: `basegate003`, `parseblocks`) **lẫn các phần**
(`base`, `gate`, `003`; `parse`, `blocks`; `http`, `server`). Nhờ vậy truy vấn `parse blocks` khớp `parse_blocks` và truy vấn
`parse_blocks` khớp cả định nghĩa lẫn nơi gọi. Mọi token chỉ gồm `[a-z0-9]`, nên bộ tách của SQLite FTS5 và bộ tách này cho
cùng một tập token, không phụ thuộc từ điển ký tự của SQLite. Token ngắn hơn `MIN_LEN` và từ dừng bị bỏ ở cả tài liệu lẫn
truy vấn (đối xứng)."""

from __future__ import annotations

import re
from collections import Counter
from typing import Final

MIN_LEN: Final = 2
CANDIDATE_RE: Final = re.compile(r"[A-Za-z0-9_]+(?:[-.][A-Za-z0-9_]+)*")
PART_RE: Final = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+")
STOP: Final = frozenset(
    "the and for with from into that this then none true false self cls return import class async await def "
    "pass else elif try except finally raise yield lambda not and or in is as if while del global nonlocal "
    "assert break continue with args kwargs".split()
)


def _parts(candidate: str) -> list[str]:
    """Các phần của một từ ứng viên: tách theo `_ - .`, rồi theo ranh giới camelCase và chữ/số."""
    out: list[str] = []
    for chunk in re.split(r"[-._]+", candidate):
        out.extend(m.group(0).lower() for m in PART_RE.finditer(chunk))
    return out


def _compound(candidate: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", candidate).lower()


def _keep(token: str) -> bool:
    return len(token) >= MIN_LEN and token not in STOP


def terms(text: str) -> list[str]:
    """Token (có lặp, theo thứ tự xuất hiện) của `text`: phần trước, tên ghép sau; chỉ `[a-z0-9]`."""
    out: list[str] = []
    for m in CANDIDATE_RE.finditer(text):
        cand = m.group(0)
        parts = _parts(cand)
        whole = _compound(cand)
        if len(parts) > 1:
            parts.append(whole)
        out.extend(t for t in parts if _keep(t))
    return out


def term_counts(text: str) -> Counter[str]:
    return Counter(terms(text))


def query_terms(text: str, limit: int = 40) -> list[str]:
    """Token khác nhau của truy vấn, giữ thứ tự xuất hiện đầu tiên, tối đa `limit`."""
    seen: dict[str, None] = {}
    for t in terms(text):
        seen.setdefault(t, None)
    return list(seen)[:limit]
