"""Tệp ghim của guard (ADR-0188): `guard_run` trong `_lib.sh` chỉ chạy bytecode có băm ghi ở `.claude/hooks/guard-pin.sh`.

Tệp ghim có đúng một dạng cho mỗi `guard.py`: một dòng cho mỗi bản Python khung hỗ trợ. Nó đúng cho nguồn hiện tại hoặc vắng,
không có trạng thái cũ, và hook chỉ dùng nó khi nội dung trùng bản trong index của git. Ở đây có phần sinh (`write`, `drop`), phần
kiểm bằng cách dựng lại (`check`, `doctor`, `release-check`) và phần kiểm đầu phiên kèm đổ kho bytecode ở máy (`warm`, do
`session-start.sh` gọi). Kho không cần đáng tin: hook băm lại đúng những byte nó sắp nạp.

Bytecode luôn dựng trong một tiến trình Python sạch bằng `BUILD`, nên tệp này không đọc `__pycache__` và không nhập mô-đun nào của
khung theo tên. Chạy: `python3 scripts/xt_guard_pin.py write|check|drop|warm`. Chỉ stdlib."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

PYTHONS = ("3.13", "3.14", "3.15")  # mỗi bản một dòng ghim, đúng thứ tự này
GUARD = ".claude/hooks/guard.py"
PIN = ".claude/hooks/guard-pin.sh"
MANIFEST = ".xtemplates/manifest.json"
HEAD = """#!/usr/bin/env bash
# guard-pin.sh: dữ liệu, không phải hook. Mỗi dòng: khoá Python, cỡ bytecode, băm guard.py, băm khoá + nguồn + bytecode (ADR-0188).
# Do scripts/xt_guard_pin.py sinh, không sửa tay. Sửa guard.py thì xoá tệp này (`drop`); thiếu nó hook vẫn đúng, chỉ chậm hơn.
"""
ROW_RE = re.compile(r"# (cpython-(\d{3})-[0-9a-f]{8}-O0) ([1-9]\d{0,7}) ([0-9a-f]{64}) ([0-9a-f]{64})")
PIN_MAX = 4096  # như `_lib.sh`
KEEP_SECONDS = 30 * 86400  # bytecode không phiên nào dùng lâu hơn thế thì xoá khỏi kho
STORED_RE = re.compile(r"(?:[0-9a-f]{64}|\.tmp-[a-z0-9_]{8})\.bin")  # tên do `warm` và `put` đặt
MINE = f"{sys.version_info[0]}.{sys.version_info[1]}"
# Cờ y như hook. `-I` bỏ mọi biến PYTHON*: PYTHONNODEBUGRANGES làm đổi bytecode.
FLAGS = ("-X", "utf8", "-I", "-S", "-B")
# Khoá Python, cách biên dịch và cách băm phải khớp `guard_run` (test chạy cả hai trên mọi bản Python có ở máy).
BUILD = """import marshal, sys
from _frozen_importlib_external import MAGIC_NUMBER
from _sha2 import sha256
raw = sys.stdin.buffer.read()
blob = marshal.dumps(compile(raw, "guard.py", "exec", dont_inherit=True))
key = f"{sys.implementation.cache_tag}-{MAGIC_NUMBER.hex()}{getattr(sys, 'abiflags', '')}-O{sys.flags.optimize}"
src = sha256(raw).hexdigest()
row = f"# {key} {len(blob)} {src} {sha256(f'{key} {src} '.encode() + blob).hexdigest()}"
sys.stdout.buffer.write(row.encode() + b"\\n" + blob)
"""


class PinError(Exception):
    """Tệp ghim sai, hoặc không dựng lại được để đối chiếu."""


class Mismatch(PinError):
    """Đúng dạng, đúng nguồn, nhưng dựng lại ra bytecode khác: tệp bị thay, hoặc Python này biên dịch khác lúc ghim."""


class Unindexed(PinError):
    """Hook không dùng tệp ghim vì git chưa ghi nhận đúng nội dung này."""

    def __init__(self) -> None:
        super().__init__(f"chưa được git ghi nhận đúng nội dung này nên hook không dùng: `git add -f {PIN}` rồi commit")


class Row(NamedTuple):
    key: str
    version: str  # "3.15"
    size: int
    source: str
    digest: str
    line: str


def read_regular(path: Path, limit: int) -> bytes:
    """Đọc tệp thường không quá `limit` byte. Không theo symlink, không treo ở FIFO hay thiết bị; sai loại, sai cỡ → OSError."""
    flags = os.O_RDONLY
    for name in ("O_NONBLOCK", "O_NOFOLLOW", "O_BINARY"):  # Windows thiếu hai cờ đầu: `lstat` đỡ
        flags |= getattr(os, name, 0)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise OSError(f"{path.name} không phải tệp thường")
    with open(os.open(path, flags), "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise OSError(f"{path.name} không phải tệp thường hoặc quá lớn")
        return f.read(info.st_size)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse(data: bytes) -> list[Row]:
    """Các dòng của tệp ghim đúng dạng chuẩn; thừa, thiếu, lạ một byte cũng là lỗi."""
    text = data.decode("utf-8", "replace")
    rows = [Row(m[1], f"{m[2][0]}.{m[2][1:]}", int(m[3]), m[4], m[5], m[0]) for m in ROW_RE.finditer(text)]
    if tuple(r.version for r in rows) != PYTHONS or render([r.line for r in rows]) != data:
        raise PinError(
            f"sai dạng chuẩn: phải có đúng một dòng cho mỗi bản Python {', '.join(PYTHONS)}, không thêm gì khác"
        )
    return rows


def render(lines: list[str]) -> bytes:
    return (HEAD + "".join(f"{line}\n" for line in lines)).encode()


def matches(data: bytes, source: bytes) -> bool:
    """Tệp ghim `data` đúng dạng và ghi cho đúng nguồn `source` (chưa dựng lại bytecode)."""
    try:
        return {r.source for r in parse(data)} == {sha256(source)}
    except PinError:
        return False


def build(python: str, source: bytes) -> tuple[str, bytes]:
    """(dòng ghim, bytecode) do trình `python` dựng trong một tiến trình mới."""
    try:
        r = subprocess.run([python, *FLAGS, "-c", BUILD], input=source, capture_output=True, timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise PinError(f"không chạy được {python}: {exc}") from exc
    line, _, blob = r.stdout.partition(b"\n")
    if r.returncode:
        raise PinError(f"{python} không biên dịch được guard.py: {r.stderr.decode('utf-8', 'replace').strip()[-300:]}")
    return line.decode("ascii"), blob


def python_for(version: str) -> str | None:
    """Trình Python của bản `version`: chính tiến trình này, hoặc `python<version>` trên PATH."""
    return sys.executable if version == MINE else shutil.which(f"python{version}")


def rebuild(source: bytes, versions: tuple[str, ...]) -> dict[str, tuple[str, bytes]]:
    """(dòng ghim, bytecode) dựng lại cho từng bản có ở máy. Vắng: bản không có, và bản dựng khác thường (free-threaded, PyPy):
    khoá của nó không bao giờ có trong tệp ghim nên hook cũng không dùng dòng nào."""
    out = {}
    for version in versions:
        if python := python_for(version):
            line, blob = build(python, source)
            if (got := ROW_RE.fullmatch(line)) is None:
                continue
            if f"{got[2][0]}.{got[2][1:]}" != version:
                raise PinError(f"{python} cho khoá lạ ({line[:60]}): cần CPython {version}")
            out[version] = line, blob
    return out


def indexed(root: Path, data: bytes) -> bool:
    """Bản trong index của git đúng là `data`, cùng phép thử với `guard_run`. Khi đó mọi thay đổi của tệp ghim hiện trong
    `git status`, kể cả lúc nó bị ghi vào `.git/info/exclude`."""
    argv = ["git", "-C", str(root), "-c", "core.fsmonitor=false", "ls-files", "-s", "--", PIN]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        out = subprocess.run(argv, capture_output=True, timeout=30, check=False, env=env).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return False
    raw = b"blob %d\0" % len(data) + data
    oids = (hashlib.sha1(raw, usedforsecurity=False).hexdigest(), sha256(raw))
    return len(out) == 4 and out[1].decode() in oids and out[2] == b"0"


def present(root: Path) -> bool:
    return os.path.lexists(root / PIN)


def lookalikes(root: Path) -> list[str]:
    """Đường dẫn chỉ khác `guard.py` hay tệp ghim ở chữ hoa thường: hệ tệp không phân biệt hoa thường sẽ mở chính nó."""
    found = [root]
    for names in ((".claude",), ("hooks",), (Path(GUARD).name, Path(PIN).name)):
        inside = [e for folder in found if folder.is_dir() for e in folder.iterdir()]
        found = [e for e in inside if unicodedata.normalize("NFC", e.name).casefold().rstrip(" .") in names]
    return sorted({e.relative_to(root).as_posix() for e in found} - {GUARD, PIN})


class Verified(NamedTuple):
    data: bytes  # tệp ghim
    rows: dict[str, Row]
    built: dict[str, bytes]  # bytecode của các bản đã dựng lại được


def verify(root: Path, versions: tuple[str, ...] = PYTHONS) -> Verified:
    """Kiểm tệp ghim có mặt: đúng loại tệp, dạng chuẩn, đúng nguồn, và dựng lại thì trùng từng byte ở các bản trong `versions` mà
    máy có; sai → PinError."""
    try:
        data = read_regular(root / PIN, PIN_MAX)
        source = (root / GUARD).read_bytes()
    except OSError as exc:
        raise PinError(f"không đọc được: {exc}") from exc
    rows = {r.version: r for r in parse(data)}
    if {r.source for r in rows.values()} != {sha256(source)}:
        raise PinError("ghi cho một guard.py khác")
    built = rebuild(source, versions)
    if wrong := [v for v, (line, _) in built.items() if line != rows[v].line]:
        raise Mismatch(f"bytecode của Python {', '.join(wrong)} không trùng khi dựng lại từ guard.py")
    return Verified(data, rows, {v: blob for v, (_, blob) in built.items()})


def put(path: Path, data: bytes) -> None:
    """Ghi nguyên tử: bên đọc thấy tệp cũ hoặc tệp mới, không thấy tệp dở."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".bin")
    try:
        with open(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def write(root: Path) -> str:
    source = (root / GUARD).read_bytes()
    lines = rebuild(source, PYTHONS)
    if lack := [v for v in PYTHONS if v not in lines]:
        raise PinError(
            f"thiếu CPython {', '.join(lack)} bản thường trên PATH: tệp ghim phải có đủ các bản khung hỗ trợ"
        )
    put(root / PIN, render([lines[v][0] for v in PYTHONS]))
    os.chmod(root / PIN, 0o644)
    return f"đã ghi {PIN} cho Python {', '.join(PYTHONS)}: `git add -f` nó rồi commit thì hook mới dùng"


def drop(root: Path) -> str:
    (root / PIN).unlink(missing_ok=True)
    return f"không còn {PIN}: hook biên dịch guard.py từ nguồn; commit việc xoá này cùng guard.py"


def check(root: Path, everything: bool = False) -> str:
    """`everything` (CI): mọi bản Python phải dựng lại được; vắng tệp ghim thì đạt."""
    if alike := lookalikes(root):
        raise PinError(f"có tệp gần trùng tên, hệ tệp không phân biệt hoa thường sẽ mở nhầm: {', '.join(alike)}")
    if not present(root):
        return f"{PIN} vắng: hook biên dịch guard.py từ nguồn"
    seen = verify(root)
    if not indexed(root, seen.data):
        raise Unindexed
    unseen = [v for v in PYTHONS if v not in seen.built]
    if unseen and everything:
        raise PinError(f"thiếu CPython {', '.join(unseen)} bản thường trên PATH nên chưa dựng lại đủ")
    note = f"; chưa dựng lại cho Python {', '.join(unseen)} vì máy không có" if unseen else ""
    return f"{PIN} đúng cho guard.py hiện tại{note}"


def store() -> Path:
    """Kho bytecode ở máy, cùng chỗ `guard_run` đọc."""
    home = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return Path(home, "x-templates", "guard")


def _stored(path: Path, row: Row) -> bool:
    try:
        blob = read_regular(path, row.size)
    except OSError:
        return False
    return sha256(f"{row.key} {row.source} ".encode() + blob) == row.digest


def _prune(folder: Path, now: float) -> None:
    """Bỏ bytecode của các bản guard không còn dùng (khoảng 2,5 MB mỗi tệp). Chỉ đụng tệp thường mang tên do công cụ này đặt, và
    không đi xuyên liên kết: thư mục kho có thể trỏ vào dữ liệu của người dùng."""
    if folder.is_symlink():
        return
    for old in folder.iterdir():
        try:
            info = old.lstat()
            if STORED_RE.fullmatch(old.name) and stat.S_ISREG(info.st_mode) and now - info.st_mtime > KEEP_SECONDS:
                old.unlink()
        except OSError:
            continue  # phiên khác vừa xoá


def released(root: Path) -> bool | None:
    """Tệp ghim đúng là bản mà bộ cài ghi băm trong manifest; không phải dự án đích → None."""
    try:
        listed = json.loads((root / MANIFEST).read_text(encoding="utf-8"))["files"].get(PIN)
        return bool(listed == f"sha256:{sha256(read_regular(root / PIN, PIN_MAX))}")
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def examine(root: Path) -> Verified:
    """Kiểm bằng Python đang chạy; dòng của các bản khác đối chiếu cả tệp với băm của bản phát hành trong manifest."""
    seen = verify(root, tuple(v for v in PYTHONS if v == MINE))
    if released(root) is False:
        raise PinError("khác bản mà bộ cài đã ghi trong manifest")
    return seen


def _evict(root: Path) -> None:
    """Bỏ khỏi kho mọi bytecode mà tệp ghim sai nêu tên, để hook về nguồn ngay. Quét rộng hơn `parse`: bộ nạp nhận cả dạng không chuẩn."""
    try:
        data = read_regular(root / PIN, PIN_MAX)
    except OSError:
        return  # bộ nạp cũng không đọc
    for name in set(re.findall(rb"[0-9a-f]{64}", data)):
        with contextlib.suppress(OSError):
            (store() / f"{name.decode()}.bin").unlink()


def warm(root: Path) -> str:
    """Đầu phiên: dựng lại dòng của Python đang chạy, rồi đổ bytecode vào kho nếu kho chưa có. Tệp ghim sai → PinError để phiên báo
    ra."""
    if not present(root):
        return f"{PIN} vắng: không có gì để đổ"
    try:
        seen = examine(root)
    except PinError as exc:
        _evict(root)
        if isinstance(exc, Mismatch) and released(root):  # như `doctor`: có thể chỉ là Python khác bản vá
            return f"{exc}: hook chạy từ nguồn"
        raise
    if MINE not in seen.built:
        return "không có dòng cho bản Python này: hook chạy từ nguồn"
    row = seen.rows[MINE]
    path = store() / f"{row.digest}.bin"
    if _stored(path, row):
        os.utime(path)
        return "kho đã có bytecode"
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    _prune(path.parent, time.time())
    put(path, seen.built[MINE])
    return f"đã ghi {path}"


# --- Móc của xt.py ---


def command(root: Path, action: str) -> str:
    """Lệnh chạy được từ gốc `root`: dự án đích có công cụ ở `.xtemplates/scripts`."""
    tool = "scripts/xt_guard_pin.py"
    return f"python3 {'.xtemplates/' if (root / '.xtemplates' / tool).is_file() else ''}{tool} {action}"


def _doctor_lines(base: Path) -> Iterator[tuple[str, str]]:
    try:
        seen = examine(base)
    except PinError as exc:
        if isinstance(exc, Mismatch) and released(base):
            ways = "hoặc Python ở đây khác bản vá lúc phát hành (hook chỉ chậm hơn), hoặc cả hai tệp bị thay"
            yield "warn", f"{PIN} {exc}, dù trùng băm trong manifest: {ways} — xem `git log -p -- {PIN} {MANIFEST}`"
        else:
            fix = f"`{command(base, 'drop')}` rồi commit (hook chạy từ nguồn, chỉ chậm hơn)"
            yield "error", f"{PIN} {exc} — {fix}; chưa sửa guard.py mà thấy lỗi này thì tệp ghim đã bị thay"
        return
    if not indexed(base, seen.data):
        yield "warn", f"{PIN} {Unindexed()}"


def doctor(runtime: Any, base: Path) -> list[Any]:
    if not present(base):
        return []
    return [runtime.Finding("guard-pin", level, msg) for level, msg in _doctor_lines(base)]


def release_rows(runtime: ModuleType, base: Path) -> list[dict[str, str]]:
    """Bản phát hành của khung phải mang tệp ghim đúng. Dự án đích không phát hành guard nên không có hàng này."""
    if not (base / "framework/00-method/README.md").is_file() or not (base / GUARD).is_file():
        return []
    try:
        if not present(base):
            raise PinError("vắng — chạy `python3 scripts/xt_guard_pin.py write` rồi commit")
        said = check(base)
    except PinError as exc:
        return [runtime._release_row("guard_pin", "FAIL", f"{PIN} {exc}")]
    return [runtime._release_row("guard_pin", "PASS", said + "; CI dựng lại đủ ba bản")]


def project_root() -> Path:
    """Gốc dự án chứa tệp này: ở dự án đích công cụ nằm trong `.xtemplates/scripts`. Không giải symlink: `.xtemplates` có thể là liên
    kết tới một bản khung ngoài dự án."""
    base = Path(os.path.abspath(__file__)).parent.parent
    return base.parent if base.name == ".xtemplates" else base


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="ví dụ:\n  python3 scripts/xt_guard_pin.py check\n  python3 scripts/xt_guard_pin.py drop\n\n"
        "Tệp ghim bytecode của guard (ADR-0188): write lúc cắt bản, drop khi sửa guard.py.",
    )
    ap.add_argument("action", choices=("write", "check", "drop", "warm"))
    ap.add_argument("root", nargs="?", type=Path, default=project_root(), help="gốc dự án")
    ap.add_argument("--all", action="store_true", help="check: thiếu bản Python nào để dựng lại cũng là lỗi (CI)")
    args = ap.parse_args(argv)
    if not (args.root / GUARD).is_file() and not present(args.root):  # sai gốc mà báo "vắng" là thành công giả
        print(f"✗ {args.root} không có {GUARD}: truyền gốc dự án làm đối số thứ hai", file=sys.stderr)
        return 1
    try:
        said = (
            check(args.root, args.all)
            if args.action == "check"
            else {"write": write, "drop": drop, "warm": warm}[args.action](args.root)
        )
    except (PinError, OSError) as exc:
        # `session-start.sh` chỉ đưa dòng ✗ vào phiên: kho không ghi được thì hook chỉ chậm hơn, không phải tệp ghim sai.
        mark = "✗" if isinstance(exc, PinError) else "!"
        print(f"{mark} {PIN}: {exc} — `{command(args.root, 'drop')}`, hoặc `write` lúc cắt bản", file=sys.stderr)
        return 1
    print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main())
