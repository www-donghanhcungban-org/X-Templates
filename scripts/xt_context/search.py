"""Tra cứu trên index block: exact symbol và lexical BM25 (T-5514). Chỉ stdlib; 0 USD; kết quả tất định.

- `exact`: khớp chính xác theo `đường/dẫn.py::Lớp.method` (`key`), `Lớp.method` (`symbol`) hay đuôi (`suffix`: `Inner.go`,
  `method`). Trùng tên giữa mô-đun trả đủ mọi ứng viên, sắp theo lớp khớp, đường dẫn, dòng; `ambiguous` báo có > 1 ứng viên.
- `lexical`: BM25 trên ba trường `symbol` (trọng số 3), `path`, `body`. Hai backend **cùng công thức** của SQLite FTS5
  (`k1 = 1,2`, `b = 0,75`, độ dài = tổng token mọi trường, tần suất có trọng số, idf ≤ 0 → 1e-6): `fts5` (bm25() của SQLite)
  và `bm25` (stdlib thuần, dự phòng khi SQLite không có FTS5). Điểm bằng nhau (làm tròn 9 chữ số) xếp theo đường dẫn rồi
  dòng, nên thứ tự không phụ thuộc backend hay thứ tự chèn. Kết quả luôn ghi `backend` thật sự dùng và lý do.
- `search`: exact cho các symbol được chỉ định trước, rồi lexical cho phần còn lại, không lặp block."""

from __future__ import annotations

import math
import re
import sqlite3
from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from typing import Final

from xt_context import index as ix
from xt_context import tokens as tk

K1: Final = 1.2
B: Final = 0.75
WEIGHTS: Final = (3.0, 1.0, 1.0)  # symbol, path, body
EPS: Final = 1e-6
ROUND: Final = 9
REASON_TERMS: Final = 6
BACKENDS: Final = ("fts5", "bm25")
IDENT_RE: Final = re.compile(r"`([^`\n]+)`|([A-Za-z_][\w./]*(?:::[\w.]+)?)")
FTS_TABLE: Final = "create virtual table d using fts5(symbol, path, body, tokenize='unicode61 remove_diacritics 0')"
EXACT_ORDER: Final = {"key": 0, "symbol": 1, "suffix": 2}


@dataclass(frozen=True)
class Hit:
    rec: ix.BlockRec
    score: float
    reason: str
    rank: int = 0


@dataclass(frozen=True)
class Result:
    backend: str
    reason: str
    hits: list[Hit] = field(default_factory=list)
    ambiguous: bool = False


def match_class(rec: ix.BlockRec, query: str) -> str | None:
    if rec.key == query:
        return "key"
    if rec.symbol == query:
        return "symbol"
    return "suffix" if rec.symbol.endswith("." + query) else None


def exact(index: ix.Index, query: str) -> Result:
    """Block có định danh khớp `query` đúng từng ký tự (phân biệt hoa thường), sắp theo lớp khớp, đường dẫn, dòng."""
    found = [(c, r) for r in index.blocks if (c := match_class(r, query)) is not None]
    found.sort(key=lambda p: (EXACT_ORDER[p[0]], p[1].path, p[1].line0, p[1].symbol))
    hits = [Hit(r, 1.0 / (1 + EXACT_ORDER[c]), f"khớp chính xác ({c})", i + 1) for i, (c, r) in enumerate(found)]
    reason = f"{len(hits)} định nghĩa khớp chính xác" if hits else "không có định nghĩa trùng tên"
    return Result("exact", reason, hits, len({h.rec.ident for h in hits}) > 1)


@dataclass(frozen=True)
class Corpus:
    """Kho đảo của index: `postings[token]` = [(số thứ tự block, tần suất có trọng số)], `lengths` tổng token mỗi block."""

    recs: list[ix.BlockRec]
    lengths: list[int]
    avgdl: float
    postings: dict[str, list[tuple[int, float]]]


def build_corpus(index: ix.Index) -> Corpus:
    recs = index.blocks
    weighted: dict[str, dict[int, float]] = defaultdict(dict)
    for i, rec in enumerate(recs):
        for key, n in rec.counts:
            name, token = key.split(":", 1)
            w = WEIGHTS[ix.FIELDS.index(name)]
            weighted[token][i] = weighted[token].get(i, 0.0) + w * n
    lengths = [sum(r.lengths) for r in recs]
    avgdl = sum(lengths) / len(lengths) if lengths else 0.0
    postings = {t: sorted(d.items()) for t, d in sorted(weighted.items())}
    return Corpus(recs, lengths, avgdl, postings)


def idf(total: int, hits: int) -> float:
    value = math.log((total - hits + 0.5) / (hits + 0.5))
    return value if value > 0 else EPS


def bm25_scores(corpus: Corpus, query: Sequence[str]) -> dict[int, float]:
    out: dict[int, float] = defaultdict(float)
    total = len(corpus.recs)
    for term in query:
        rows = corpus.postings.get(term, [])
        weight = idf(total, len(rows))
        for i, tf in rows:
            norm = corpus.lengths[i] / corpus.avgdl  # avgdl > 0: đường dẫn nào cũng góp token `py`
            out[i] += weight * tf * (K1 + 1) / (tf + K1 * (1 - B + B * norm))
    return dict(out)


def fts5_available() -> bool:
    try:
        con = sqlite3.connect(":memory:")
    except sqlite3.Error:
        return False
    try:
        con.execute(FTS_TABLE)
    except sqlite3.Error:
        return False
    finally:
        con.close()
    return True


def _field_text(rec: ix.BlockRec, name: str) -> str:
    """Nội dung trường dạng danh sách token lặp đúng số lần: FTS5 đếm lại đúng tần suất và độ dài."""
    prefix = name + ":"
    return " ".join(t for key, n in rec.counts if key.startswith(prefix) for t in [key[len(prefix) :]] * n)


def fts5_scores(corpus: Corpus, query: Sequence[str]) -> dict[int, float] | None:
    """Điểm bm25() của SQLite (đảo dấu: lớn hơn là tốt hơn); None khi SQLite không dựng được bảng FTS5."""
    con = sqlite3.connect(":memory:")
    try:
        con.execute(FTS_TABLE)
        rows = ((i, *(_field_text(r, f) for f in ix.FIELDS)) for i, r in enumerate(corpus.recs))
        con.executemany("insert into d(rowid, symbol, path, body) values (?, ?, ?, ?)", rows)
        match = " OR ".join(f'"{t}"' for t in query)
        weights = ", ".join(str(w) for w in WEIGHTS)
        got = con.execute(f"select rowid, bm25(d, {weights}) from d where d match ?", (match,)).fetchall()
    except sqlite3.Error:
        return None
    finally:
        con.close()
    return {int(row[0]): -float(row[1]) for row in got}


def _matched(rec: ix.BlockRec, query: Sequence[str]) -> str:
    """Lý do lexical: tối đa `REASON_TERMS` khoá `trường:token` khớp (symbol trước path trước body), số còn lại ở `(+n)`."""
    wanted = set(query)
    names = sorted(
        (key for key, _ in rec.counts if key.split(":", 1)[1] in wanted),
        key=lambda k: (ix.FIELDS.index(k.split(":", 1)[0]), k),
    )
    extra = f" (+{len(names) - REASON_TERMS})" if len(names) > REASON_TERMS else ""
    return "lexical: " + ", ".join(names[:REASON_TERMS]) + extra


def rank_scores(corpus: Corpus, scores: dict[int, float], query: Sequence[str], limit: int) -> list[Hit]:
    order = sorted(scores, key=lambda i: (-round(scores[i], ROUND), corpus.recs[i].path, corpus.recs[i].line0, i))
    return [Hit(corpus.recs[i], scores[i], _matched(corpus.recs[i], query), n + 1) for n, i in enumerate(order[:limit])]


def lexical(
    index: ix.Index, text: str, limit: int = 20, backend: str = "auto", scope: Collection[str] | None = None
) -> Result:
    """BM25 trên `text` (đã tách token). `backend`: `auto` (FTS5 nếu có, không thì stdlib), `fts5`, `bm25`.

    `scope` (đường dẫn) giới hạn ứng viên vào các tệp đó; điểm vẫn tính trên cả index nên không đổi so với khi không giới hạn."""
    query = tk.query_terms(text)
    if not query:
        return Result("none", "truy vấn không có token dùng được", [])
    corpus = build_corpus(index)
    if not corpus.recs:
        return Result("none", "index không có block nào", [])
    used, reason, scores = score_with(corpus, query, backend)
    if scope is not None:
        scores = {i: s for i, s in scores.items() if corpus.recs[i].path in scope}
    return Result(used, reason, rank_scores(corpus, scores, query, limit))


def score_with(corpus: Corpus, query: Sequence[str], backend: str) -> tuple[str, str, dict[int, float]]:
    """(backend dùng thật, lý do, điểm). FTS5 được hỏi trước trừ khi yêu cầu `bm25`; không dựng được thì dự phòng stdlib."""
    if backend == "bm25":
        return "bm25", "BM25 stdlib theo yêu cầu", bm25_scores(corpus, query)
    got = fts5_scores(corpus, query)
    if got is None:
        return "bm25", "SQLite không có FTS5: dùng BM25 stdlib", bm25_scores(corpus, query)
    return "fts5", "FTS5 khả dụng", got


def identifiers(text: str) -> list[str]:
    """Định danh có dạng tên mã trong `text`: nội dung trong dấu huyền, hoặc từ có `_`, `.`, `::` hay chữ hoa giữa từ."""
    out: dict[str, None] = {}
    for m in IDENT_RE.finditer(text):
        raw = (m.group(1) or m.group(2)).strip().rstrip(".,;:")
        for word in raw.split() if m.group(1) else [raw]:
            if m.group(1) or re.search(r"_|\.|::|[a-z][A-Z]", word):
                out.setdefault(word, None)
    return list(out)


def search(index: ix.Index, text: str, symbols: Sequence[str] = (), limit: int = 20, backend: str = "auto") -> Result:
    """Exact cho từng symbol trong `symbols`, rồi lexical cho `text`; không lặp block, cắt ở `limit`."""
    merged: dict[tuple[str, int], Hit] = {}
    ambiguous = False
    for sym in symbols:
        res = exact(index, sym)
        ambiguous = ambiguous or res.ambiguous
        for h in res.hits:
            merged.setdefault(h.rec.ident, h)
    found = len(merged)
    lex = lexical(index, text, limit, backend)
    for h in lex.hits:
        merged.setdefault(h.rec.ident, h)
    hits = [Hit(h.rec, h.score, h.reason, n + 1) for n, h in enumerate(list(merged.values())[:limit])]
    return Result(f"exact+{lex.backend}", f"{found} exact; {lex.reason}", hits, ambiguous)
