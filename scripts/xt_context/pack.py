"""Đóng gói truy xuất XCE cho `xt.py context --retrieve` (T-5515). Chỉ stdlib, chỉ đọc worktree, 0 USD, không mạng.

`retrieval_for` nhận truy vấn của một task (`text`, `gate`, `files`) và budget (token ước tính), trả khối `retrieval` theo
`docs/specs/SPEC-context-retrieval.md` §2.3 và không bao giờ ném lỗi: mọi lỗi thành `status: fallback` kèm lý do, để lệnh gọi
giữ nguyên đầu ra cũ.

- Chế độ mỗi block: `full` (nguyên thân, byte của `[start, end)`), `skeleton` (decorator tới hết dòng `def`/`class`),
  `location` (chỉ vị trí). Theo thứ tự xếp hạng thử `full` → `skeleton` → `location`; mục không vừa budget hạ chế độ,
  không vừa mọi chế độ thì bỏ (`dropped`, `status: partial`). `full` lớn hơn `FULL_SHARE` budget bị hạ xuống `skeleton` để một
  hàm không chiếm hết. Hạ chế độ và bỏ mục được ghi ở `read_next` (vị trí và lý do cần đọc tiếp; tối đa `READ_NEXT_CAP`).
- Đối chiếu nguồn: trước khi lấy byte, đọc lại tệp (`blocks.read_source`) và so sha256 của `[start, end)` với bản ghi index;
  lệch (tệp đổi giữa lúc lập index và lúc đóng gói) hay tệp biến mất thì bỏ mục, đếm vào `dropped`, `status: partial`.
- Budget tính trên **toàn bộ** khối `retrieval` (metadata, nội dung, `read_next`): token = ceil(byte JSON gọn UTF-8 / 4). Mỗi
  mục chỉ nhận khi cả khối vẫn ≤ budget; các trường đếm/trạng thái đặt trước bằng giá trị cận trên rồi thay bằng giá trị thật
  (không dài hơn), nên `used` là cận trên và `used ≤ limit` luôn đúng.
- `files:` của task là tín hiệu ưu tiên (`prefer_files`): block thuộc tệp/thư mục khai ở `files:` xếp trước, giữ thứ tự xếp hạng
  trong mỗi nhóm. Chỉ đọc: không tạo, sửa hay xoá tệp nào; không đổi trường Gate/files của gói cũ (do `xt.py` giữ)."""

from __future__ import annotations

import json
import math
import os
import sqlite3
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from xt_context import blocks as bk
from xt_context import graph as gr
from xt_context import index as ix
from xt_context import search as sr
from xt_parallel import in_scope  # phép so `files:` của PLAN, dùng chung (không chép lại)

Doc = dict[str, Any]
Expander = Callable[[Sequence[str]], Mapping[str, str]]  # đường dẫn hạt giống → {tệp lân cận: lý do}
SEED_HITS: Final = 10
EXTRA_HITS: Final = 20
SCHEMA: Final = 1
ESTIMATOR: Final = (
    "token ước tính = ceil(byte JSON gọn UTF-8 / 4), tính cả metadata, nội dung và read_next; không phải usage của host"
)
DEFAULT_BUDGET: Final = 8000
MIN_BUDGET: Final = 256
FULL_SHARE: Final = 0.5
READ_NEXT_CAP: Final = 10
MAX_HITS: Final = 60
GIT_TIMEOUT: Final = 30


def tokens(obj: object) -> int:
    return math.ceil(len(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) / 4)


def _git(root: Path, *args: str) -> str | None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        run = subprocess.run(
            ["git", "-C", str(root), "--no-optional-locks", *args],
            capture_output=True,
            env=env,
            timeout=GIT_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return run.stdout.decode("utf-8", "replace").strip() if run.returncode == 0 else None


def snapshot(root: Path, digest: str) -> Doc:
    """`sha` của HEAD và `dirty` (cây có thay đổi so với HEAD, kể cả tệp chưa track); ngoài git thì cả hai None."""
    sha = _git(root, "rev-parse", "HEAD")
    status = None if sha is None else _git(root, "status", "--porcelain")
    return {"sha": sha, "dirty": None if status is None else bool(status), "digest": digest}


def fallback(reason: str, limit: int) -> Doc:
    return {
        "schema_version": SCHEMA,
        "backend": "none",
        "snapshot": None,
        "status": "fallback",
        "budget": {"limit": limit, "used": 0, "estimator": ESTIMATOR},
        "blocks": [],
        "dropped": 0,
        "read_next": [],
        "fallback_reason": reason,
    }


def declared(path: str, files: Sequence[str]) -> bool:
    """`path` thuộc một mục `files:` theo đúng phép so của PLAN (`xt_parallel.in_scope`): trùng, dưới thư mục, glob từng đoạn,
    `**`, `.`. Mục rỗng không khớp gì (khác `.` = cả repo)."""
    return any(f.strip() and in_scope(path, f) for f in files)


def order(hits: Sequence[sr.Hit], files: Sequence[str], prefer_files: bool) -> list[sr.Hit]:
    """Giữ thứ tự xếp hạng; `prefer_files` đưa block thuộc `files:` lên trước (ổn định trong từng nhóm)."""
    if not prefer_files:
        return list(hits)
    return sorted(hits, key=lambda h: 0 if declared(h.rec.path, files) else 1)


def valid(rec: ix.BlockRec, data: bytes) -> bool:
    return rec.end <= len(data) and bk.sha256_of(data[rec.start : rec.end]) == rec.sha256


def modes(rec: ix.BlockRec) -> tuple[str, ...]:
    """Chế độ thử theo thứ tự; block một dòng không có skeleton riêng (skeleton = full)."""
    return ("full", "skeleton", "location") if rec.head < rec.end else ("full", "location")


def make_item(rec: ix.BlockRec, mode: str, data: bytes, reason: str) -> Doc:
    stop = {"full": rec.end, "skeleton": rec.head}.get(mode)
    item: Doc = {
        "path": rec.path,
        "symbol": rec.symbol,
        "kind": rec.kind,
        "mode": mode,
        "bytes": 0 if stop is None else stop - rec.start,
        "lines": [rec.line0, rec.line1],
        "sha256": rec.sha256,
        "reason": reason,
    }
    if stop is not None:
        item["text"] = data[rec.start : stop].decode("utf-8")
    return item


def try_add(obj: Doc, key: str, entry: Doc, limit: int) -> bool:
    """Thêm `entry` vào `obj[key]` nếu cả khối vẫn ≤ `limit` token; không thì hoàn tác."""
    obj[key].append(entry)
    if tokens(obj) > limit:
        obj[key].pop()
        return False
    return True


def place(obj: Doc, rec: ix.BlockRec, data: bytes, reason: str, limit: int) -> str | None:
    """Chế độ đã đặt vào `obj["blocks"]`, hoặc None nếu không chế độ nào vừa."""
    for mode in modes(rec):
        entry = make_item(rec, mode, data, reason)
        if mode == "full" and tokens(entry) > limit * FULL_SHARE:
            continue
        if try_add(obj, "blocks", entry, limit):
            return mode
    return None


def note(rec: ix.BlockRec, why: str) -> Doc:
    return {"path": rec.path, "symbol": rec.symbol, "lines": [rec.line0, rec.line1], "reason": why}


def pack_hits(read: ix.Reader, hits: Sequence[sr.Hit], limit: int, head: Doc, backend: str, why: str) -> Doc:
    # Đặt giá trị cận trên cho trường đếm/trạng thái; giá trị thật (ngắn hơn hoặc bằng) thay vào cuối.
    obj: Doc = {
        "schema_version": SCHEMA,
        "backend": backend,
        "backend_reason": why,
        "snapshot": head,
        "status": "partial",
        "budget": {"limit": limit, "used": limit, "estimator": ESTIMATOR},
        "blocks": [],
        "dropped": limit,
        "read_next": [],
        "fallback_reason": None,
    }
    cache: dict[str, bytes | None] = {}
    notes: list[Doc] = []
    lost = 0
    for hit in hits:
        rec = hit.rec
        if rec.path not in cache:
            cache[rec.path] = bk.accept(rec.path, read(rec.path))
        data = cache[rec.path]
        if data is None or not valid(rec, data):
            lost += 1
            notes.append(note(rec, "nguồn đã đổi sau khi lập index: đọc lại tệp"))
            continue
        mode = place(obj, rec, data, hit.reason, limit)
        if mode is None:
            lost += 1
            notes.append(note(rec, "bỏ vì budget: đọc thân hàm ở vị trí này"))
        elif mode != "full":
            notes.append(note(rec, f"chế độ {mode}: thân hàm chưa đưa vào"))
    for entry in notes[:READ_NEXT_CAP]:
        if not try_add(obj, "read_next", entry, limit):
            break
    obj["dropped"] = lost
    obj["status"] = "partial" if lost else "ok"
    obj["budget"]["used"] = tokens(obj)
    return obj


def retrieval_for(base: Path, query: Mapping[str, Any], budget: int = DEFAULT_BUDGET, prefer_files: bool = True) -> Doc:
    """Khối `retrieval` của một task; không ném lỗi (lỗi → `status: fallback`)."""
    if budget < MIN_BUDGET:
        return fallback(f"budget {budget} nhỏ hơn mức tối thiểu {MIN_BUDGET}", budget)
    try:
        idx = ix.build(base)
        root = idx.root
        return pack_index(
            idx, lambda rel: bk.read_source(root, rel), query, budget, snapshot(root, idx.digest), prefer_files
        )
    except (OSError, ValueError, sqlite3.Error, RecursionError) as exc:  # RecursionError: glob `files:` lồng sâu
        return fallback(f"lỗi khi truy xuất: {type(exc).__name__}", budget)


def query_files(query: Mapping[str, Any]) -> list[str]:
    """`files:` của truy vấn dưới dạng danh sách chuỗi: danh sách/tập thì từng phần tử, chuỗi đơn là một mục, None hay giá trị
    không lặp được (số, bool) là rỗng — đầu vào xấu không làm `retrieval_for` ném."""
    raw = query.get("files")
    if isinstance(raw, str):
        return [raw]
    return [str(f) for f in raw] if isinstance(raw, Iterable) else []


def pack_index(
    idx: ix.Index,
    read: ix.Reader,
    query: Mapping[str, Any],
    budget: int,
    head: Doc,
    prefer_files: bool = True,
    backend: str = "auto",
    expand: Expander | None = None,
    policy: str = "interleave",
) -> Doc:
    """Truy xuất và đóng gói trên một index đã dựng (worktree hay snapshot); `budget` ≥ `MIN_BUDGET`, `read` đọc nguồn.

    `expand` (tùy chọn, T-5517) nhận đường dẫn các tệp hạt giống và trả tệp lân cận; block khớp truy vấn trong các tệp đó được ghép
    vào danh sách xếp hạng theo `policy` (`graph.merge`). Tắt (None) thì kết quả y nguyên."""
    files = query_files(query)
    text = " ".join([str(query.get("text") or ""), str(query.get("gate") or ""), *files])
    res = sr.search(idx, text, sr.identifiers(text), MAX_HITS, backend)
    if not idx.files:
        return fallback("không có tệp Python đủ điều kiện dưới gốc dự án", budget)
    if not res.hits:
        return fallback("không có block nào khớp truy vấn", budget)
    hits = order(res.hits, files, prefer_files)
    if expand is not None:
        hits = with_neighbours(idx, text, hits, expand, policy, backend)
    return pack_hits(read, hits, budget, head, res.backend, res.reason)


def with_neighbours(
    idx: ix.Index, text: str, hits: list[sr.Hit], expand: Expander, policy: str, backend: str
) -> list[sr.Hit]:
    """Ghép hit của tệp lân cận (hạt giống = tệp của `SEED_HITS` hit đầu) vào `hits`, không lặp block; lý do ghi quan hệ."""
    seeds = list(dict.fromkeys(h.rec.path for h in hits[:SEED_HITS]))
    near = expand(seeds)
    if not near:
        return hits
    have = {h.rec.ident for h in hits}
    got = sr.lexical(idx, text, EXTRA_HITS, backend, scope=set(near)).hits
    extra = [sr.Hit(h.rec, h.score, f"{near[h.rec.path]}; {h.reason}", h.rank) for h in got if h.rec.ident not in have]
    return gr.merge(hits, extra, policy)
