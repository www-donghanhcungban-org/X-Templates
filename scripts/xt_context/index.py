"""Index block Python theo worktree cho XCE (T-5514). Chỉ stdlib, chỉ đọc, không gọi mô hình hay mạng.

Khoá là **băm nội dung**, không phải thời gian sửa: mỗi lần dựng/làm mới đọc và băm mọi tệp đủ điều kiện (`blocks.read_source`),
chỉ phân tích lại tệp có băm đổi. Nhờ vậy sửa dở (dirty), tệp xoá, đổi tên (cùng nội dung, đường dẫn khác) và hai bản nội dung
khác nhau cùng kích thước cùng mtime đều cho index đúng; làm mới từ một index trước dùng lại phần đã phân tích theo băm.

Danh sách tệp: `git ls-files` (đã track + chưa track, theo `.gitignore`) khi gốc là worktree git; không thì duyệt cây, bỏ
symlink và thư mục `.git`, `__pycache__`, `node_modules`, `.venv`. Tệp bị loại (symlink, tên nhạy cảm, quá lớn, binary, lỗi
cú pháp…) được đếm theo lý do ở `stats`, không có metadata nào của chúng trong index."""

from __future__ import annotations

import hashlib
import os
import subprocess
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from xt_context import blocks as bk
from xt_context import tokens as tk

Reader = Callable[[str], bytes | None]
SNAPSHOT: Final = Path("<snapshot>")  # `root` của index dựng từ bộ đọc tùy ý (không phải thư mục thật)
MAX_FILES: Final = 20000
SKIP_DIRS: Final = frozenset({".git", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".ruff_cache"})
GIT_TIMEOUT: Final = 60
FIELDS: Final = ("symbol", "path", "body")


@dataclass(frozen=True)
class BlockRec:
    """Một block đã lập chỉ mục: vị trí (§2.2 SPEC), sha256 của đúng `[start, end)` và đếm token theo trường."""

    path: str
    symbol: str
    kind: str
    start: int
    end: int
    head: int
    line0: int
    line1: int
    sha256: str
    counts: tuple[tuple[str, int], ...] = field(repr=False, compare=False, default=())
    lengths: tuple[int, int, int] = field(compare=False, default=(0, 0, 0))

    @property
    def key(self) -> str:
        """Tên `path::symbol`; getter/setter cùng khoá. Định danh block là `ident`."""
        return f"{self.path}::{self.symbol}"

    @property
    def ident(self) -> tuple[str, int]:
        """`(path, start)` — duy nhất trong một index (cùng quy ước `blocks.Block.ident`)."""
        return self.path, self.start

    @property
    def name(self) -> str:
        return self.symbol.rsplit(".", 1)[-1]


@dataclass(frozen=True)
class FileRec:
    path: str
    sha256: str
    size: int
    blocks: tuple[BlockRec, ...]


@dataclass(frozen=True)
class Index:
    """Ảnh chụp bất biến: tệp theo đường dẫn (đã sắp), `digest` = băm các cặp (đường dẫn, băm tệp), `stats` đếm."""

    root: Path
    files: dict[str, FileRec]
    digest: str
    stats: dict[str, int]

    @property
    def blocks(self) -> list[BlockRec]:
        """Mọi block, thứ tự ổn định: đường dẫn rồi vị trí trong tệp."""
        return [b for rel in sorted(self.files) for b in self.files[rel].blocks]


def _git_files(root: Path) -> list[str] | None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    cmd = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.py"]
    try:
        run = subprocess.run(cmd, capture_output=True, env=env, timeout=GIT_TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if run.returncode != 0:
        return None
    return [p.decode("utf-8", "surrogateescape") for p in run.stdout.split(b"\0") if p]


def _walk_files(root: Path) -> list[str]:
    out: list[str] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        base = Path(cur).relative_to(root)
        out.extend((base / n).as_posix() for n in names if n.endswith(".py"))
    return out


def list_files(root: Path) -> list[str]:
    """Đường dẫn `.py` tương đối, đã sắp, không trùng; tới `MAX_FILES` (cắt phần dư, đếm ở `stats`)."""
    found = _git_files(root)
    paths = _walk_files(root) if found is None else found
    return sorted(set(paths))


def _rec(path: str, data: bytes, blk: bk.Block) -> BlockRec:
    """Đếm token ba trường: `symbol` (tên đầy đủ), `path`, `body` (nội dung block); mã khoá `trường:token`."""
    text = bk.block_bytes(data, blk).decode("utf-8")
    fields = (tk.term_counts(blk.symbol), tk.term_counts(path), tk.term_counts(text))
    merged = {f"{name}:{t}": n for name, c in zip(FIELDS, fields, strict=True) for t, n in c.items()}
    lengths = (sum(fields[0].values()), sum(fields[1].values()), sum(fields[2].values()))
    return BlockRec(
        path,
        blk.symbol,
        blk.kind,
        blk.start,
        blk.end,
        blk.head,
        blk.line0,
        blk.line1,
        bk.block_sha(data, blk),
        tuple(sorted(merged.items())),
        lengths,
    )


def _file_rec(path: str, data: bytes, blocks: Iterable[bk.Block]) -> FileRec:
    return FileRec(path, hashlib.sha256(data).hexdigest(), len(data), tuple(_rec(path, data, b) for b in blocks))


def _digest(files: Iterable[FileRec]) -> str:
    h = hashlib.sha256()
    for f in sorted(files, key=lambda x: x.path):
        h.update(f"{f.path}\0{f.sha256}\n".encode())
    return h.hexdigest()


def _scan(read: Reader, rel: str, old: FileRec | None) -> tuple[FileRec | None, str]:
    """(bản ghi mới hoặc None, nhãn thống kê): `reused` khi băm và đường dẫn không đổi, `parsed` khi phân tích lại."""
    got = bk.accept(rel, read(rel))
    if got is None:
        return None, "rejected"
    if old is not None and old.sha256 == hashlib.sha256(got).hexdigest():
        return old, "reused"
    parsed = bk.blocks_from(rel, got)
    return (None, "rejected") if parsed is None else (_file_rec(rel, got, parsed), "parsed")


def build(root: Path, previous: Index | None = None, lister: Callable[[Path], list[str]] = list_files) -> Index:
    """Dựng index của `root`; có `previous` thì dùng lại tệp cùng đường dẫn và cùng băm nội dung (làm mới tăng dần)."""
    root = root.resolve()
    return build_from(lambda rel: bk.read_source(root, rel), lister(root), previous, root)


def build_from(read: Reader, paths: Sequence[str], previous: Index | None = None, root: Path = SNAPSHOT) -> Index:
    """Dựng index từ bộ đọc tùy ý (`read(đường dẫn)` → byte hoặc None; byte vẫn qua `blocks.accept`), vd blob của snapshot git."""
    old = previous.files if previous is not None and previous.root == root else {}
    files: dict[str, FileRec] = {}
    stats: Counter[str] = Counter()
    for rel in paths[:MAX_FILES]:
        rec, label = _scan(read, rel, old.get(rel))
        stats[label] += 1
        if rec is not None:
            files[rel] = rec
    stats["over_cap"] = max(0, len(paths) - MAX_FILES)
    stats["files"] = len(files)
    stats["blocks"] = sum(len(f.blocks) for f in files.values())
    stats["removed"] = len(set(old) - set(files))
    return Index(root, files, _digest(files.values()), dict(sorted(stats.items())))
