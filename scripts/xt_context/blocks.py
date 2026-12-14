"""Trích block nguồn Python cho XCE (T-5513; D-806, D-807). Chỉ stdlib, chỉ dùng trong repo khung; không gọi mô hình, mạng
hay API. Giao ước byte/dòng: `docs/specs/SPEC-context-retrieval.md` §2.2 và §2.13.

Một block là hàm, hàm `async`, lớp hoặc định nghĩa lồng trong lớp; không xuống thân hàm. Khoảng byte nửa mở `[start, end)`
trên đúng byte của tệp, dòng 1-based đóng hai đầu. Bộ chấm ngoại tuyến (`xt_eng/retrieval_eval.py`) và bộ đọc worktree dưới
đây dùng chung một bộ phân tích, nên nhãn và đoạn trả cho agent không thể lệch nhau.

Đọc worktree chỉ nhận regular file `.py` dưới gốc, không đi qua symlink (cả thư mục cha), không tên nhạy cảm, không quá
`MAX_BYTES`, đúng UTF-8, không NUL, không CR đơn lẻ; bị loại thì không có block và không lưu metadata của tệp đó."""

from __future__ import annotations

import ast
import hashlib
import os
import re
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

MAX_BYTES: Final = 2_000_000
SECRET_RE: Final = re.compile(r"(?i)(secret|credential|passw|^\.env|\.pem$|\.key$)")
DEFS: Final = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
# Không theo symlink, không mở FIFO/thiết bị làm treo tiến trình: `O_NOFOLLOW` + `O_NONBLOCK`, rồi kiểm lại bằng fstat.
DIR_FD_OK: Final = os.open in os.supports_dir_fd  # có `openat`: mở từng thành phần không theo symlink
OPEN_FLAGS: Final = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
# Thư mục trên đường chỉ cần quyền đi qua (x): `O_PATH` (Linux) không đòi quyền đọc; nền không có thì như cũ `O_RDONLY`.
DIR_FLAGS: Final = getattr(os, "O_PATH", os.O_RDONLY) | os.O_DIRECTORY


@dataclass(frozen=True)
class Block:
    """Một định nghĩa (hàm, method, lớp) của tệp Python: khoảng byte nửa mở [start, end) gồm decorator tới hết dòng cuối,
    dòng 1-based [line0, line1], `head` = byte sau dòng có từ khoá def/class, `line` = dòng của từ khoá."""

    path: str
    symbol: str
    kind: str
    start: int
    end: int
    head: int
    line0: int
    line1: int
    line: int
    node: ast.stmt = field(compare=False, repr=False)

    @property
    def key(self) -> str:
        """Tên (`path::symbol`): getter/setter hay định nghĩa lặp trùng tên cùng khoá — dùng `ident` để phân biệt block."""
        return f"{self.path}::{self.symbol}"

    @property
    def ident(self) -> tuple[str, int]:
        """Định danh block trong một snapshot: `(path, start)`; hai block của một tệp không bao giờ cùng `start`."""
        return self.path, self.start


def source_ok(data: bytes) -> bool:
    """Văn bản đọc được: không NUL (binary), UTF-8 hợp lệ, không CR đơn lẻ (dòng của `ast` sẽ lệch)."""
    if b"\0" in data or b"\r" in data.replace(b"\r\n", b""):
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def line_ends(data: bytes) -> list[int]:
    """ends[k] = byte ngay sau ký tự xuống dòng của dòng k+1 (dòng cuối không xuống dòng: hết tệp)."""
    ends = [m.end() for m in re.finditer(rb"\n", data)]
    if not ends or ends[-1] != len(data):
        ends.append(len(data))
    return ends


def _kind(node: ast.stmt) -> str:
    if isinstance(node, ast.ClassDef):
        return "class"
    return "async" if isinstance(node, ast.AsyncFunctionDef) else "def"


def _collect(body: list[ast.stmt], prefix: str, path: str, ends: list[int], out: list[Block]) -> None:
    for node in body:
        if not isinstance(node, DEFS):
            continue
        first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
        last = node.end_lineno or node.lineno
        start = ends[first - 2] if first > 1 else 0
        end, head = ends[last - 1], ends[node.lineno - 1]
        out.append(Block(path, prefix + node.name, _kind(node), start, end, head, first, last, node.lineno, node))
        if isinstance(node, ast.ClassDef):
            _collect(node.body, f"{prefix}{node.name}.", path, ends, out)


def _parse(data: bytes) -> ast.Module | None:
    try:
        return ast.parse(data)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def _blocks_of(tree: ast.Module, path: str, data: bytes) -> list[Block]:
    out: list[Block] = []
    _collect(tree.body, "", path, line_ends(data), out)
    return out


def parse_blocks(path: str, data: bytes) -> list[Block]:
    """Hàm, method, lớp lồng trong lớp (không xuống thân hàm); tệp không phân tích được → rỗng."""
    tree = _parse(data)
    return [] if tree is None else _blocks_of(tree, path, data)


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def block_bytes(data: bytes, block: Block) -> bytes:
    """Đúng byte của block trong `data` (đoạn đã băm ở `block_sha`)."""
    return data[block.start : block.end]


def block_sha(data: bytes, block: Block) -> str:
    return sha256_of(block_bytes(data, block))


def skeleton_bytes(data: bytes, block: Block) -> bytes:
    """Vùng skeleton tối thiểu: từ đầu block (decorator đầu nếu có) tới hết dòng chứa từ khoá `def`/`class`."""
    return data[block.start : block.head]


def sensitive(rel: str) -> bool:
    """Có thành phần đường dẫn nào mang tên nhạy cảm (`secret`, `credential`, `passw`, `.env`, `.pem`, `.key`)."""
    return any(SECRET_RE.search(part) for part in rel.split("/"))


def safe_rel(rel: str) -> bool:
    """Đường dẫn tương đối sạch: không rỗng, không tuyệt đối, không `..`/`.`, không NUL hay `\\`, đuôi `.py`."""
    parts = rel.split("/")
    clean = bool(rel) and not rel.startswith("/") and "\0" not in rel and "\\" not in rel
    return clean and all(p not in ("", ".", "..") for p in parts) and rel.endswith(".py")


def _open_under(root: Path, rel: str) -> int | None:
    """Mở `root/rel` bằng chuỗi `openat`: từng thành phần mở qua `dir_fd` của thư mục cha với `O_NOFOLLOW`, nên không có
    khoảng hở giữa kiểm và mở (thành phần bị thay bằng symlink → `ELOOP`). `root` tự nó được theo symlink (người gọi đã chọn).
    Nền không có `dir_fd` (không thể mở an toàn) → None, không dự phòng bằng đường dẫn chuỗi."""
    if not DIR_FD_OK:
        return None
    *dirs, name = rel.split("/")
    cur = os.open(root, DIR_FLAGS)
    try:
        for part in dirs:
            nxt = os.open(part, DIR_FLAGS | getattr(os, "O_NOFOLLOW", 0), dir_fd=cur)
            os.close(cur)
            cur = nxt
        return os.open(name, OPEN_FLAGS, dir_fd=cur)
    finally:
        os.close(cur)


def read_source(root: Path, rel: str) -> bytes | None:
    """Byte của tệp Python đủ điều kiện dưới `root`, hoặc None. Không ném lỗi, không in đường dẫn."""
    if not safe_rel(rel) or sensitive(rel):
        return None
    try:
        fd = _open_under(root, rel)
    except OSError:
        return None
    if fd is None:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        data = _read_all(fd)
    except OSError:
        return None
    finally:
        os.close(fd)
    return accept(rel, data)


def accept(rel: str, data: bytes | None) -> bytes | None:
    """Byte đã đọc (worktree hay blob git) nếu đủ điều kiện: đường dẫn sạch, không nhạy cảm, ≤ `MAX_BYTES`, văn bản hợp lệ."""
    ok = data is not None and safe_rel(rel) and not sensitive(rel) and len(data) <= MAX_BYTES and source_ok(data)
    return data if ok else None


def _read_all(fd: int) -> bytes | None:
    """Đọc tới hết tệp nhưng không quá `MAX_BYTES`; lớn hơn → None."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = os.read(fd, 65536)
        if not chunk:
            return b"".join(chunks)
        total += len(chunk)
        if total > MAX_BYTES:
            return None
        chunks.append(chunk)


def file_blocks(root: Path, rel: str) -> tuple[bytes, list[Block]] | None:
    """(byte tệp, block theo thứ tự nguồn) của tệp đủ điều kiện; không đủ điều kiện hay không phân tích được → None.
    Tệp hợp lệ nhưng không có định nghĩa nào → `(data, [])`."""
    data = read_source(root, rel)
    blocks = None if data is None else blocks_from(rel, data)
    return None if data is None or blocks is None else (data, blocks)


def blocks_from(path: str, data: bytes) -> list[Block] | None:
    """Block của byte đã đọc (qua `read_source`); không phân tích được → None, khác với tệp hợp lệ không có định nghĩa → []."""
    tree = _parse(data)
    return None if tree is None else _blocks_of(tree, path, data)
