"""Tệp ghim của guard (ADR-0188): `guard_run` trong `_lib.sh` chỉ chạy bytecode có băm ghi ở `.claude/hooks/guard-pin.sh`.

Tệp ghim do git theo dõi, có đúng một dạng cho mỗi `guard.py`: một dòng cho mỗi bản Python khung hỗ trợ. Nó đúng cho nguồn hiện
tại hoặc vắng, không có trạng thái cũ. Ở đây có phần sinh (`write`, `drop`), phần kiểm bằng cách dựng lại (`check`, `doctor`,
`release-check`) và phần đổ kho bytecode ở máy (`warm`, do `session-start.sh` gọi nền). Kho không cần đáng tin: hook băm lại
đúng những byte nó sắp nạp.

Bytecode luôn dựng trong một tiến trình Python sạch bằng `BUILD`, nên tệp này không đọc `__pycache__` và không nhập mô-đun nào của
khung theo tên. Chạy: `python3 scripts/xt_guard_pin.py write|check|drop|warm`. Chỉ stdlib."""

from __future__ import annotations

import argparse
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
    mine = f"{sys.version_info[0]}.{sys.version_info[1]}"
    return sys.executable if version == mine else shutil.which(f"python{version}")


def lines_for(source: bytes, versions: tuple[str, ...]) -> dict[str, str]:
    """Dòng ghim dựng lại cho từng bản có ở máy; bản không có thì vắng."""
    out = {}
    for version in versions:
        if python := python_for(version):
            line = build(python, source)[0]
            got = ROW_RE.fullmatch(line)
            if got is None or f"{got[2][0]}.{got[2][1:]}" != version:
                raise PinError(f"{python} cho khoá lạ ({line[:60]}): cần CPython {version} bản thường")
            out[version] = line
    return out


def hidden(root: Path) -> bool:
    """git bỏ qua tệp ghim: thay đổi của nó sẽ không hiện trong diff. Không có git hay không phải repo thì không xét."""
    argv = ["git", "-C", str(root), "check-ignore", "-q", "--", PIN]
    try:
        return subprocess.run(argv, capture_output=True, timeout=30, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def present(root: Path) -> bool:
    return os.path.lexists(root / PIN)


def verify(root: Path, versions: tuple[str, ...] = PYTHONS) -> list[str]:
    """Kiểm tệp ghim có mặt: đúng loại tệp, dạng chuẩn, đúng nguồn, và dựng lại thì trùng từng byte. Trả các bản trong `versions`
    không có ở máy nên chưa dựng lại được; sai → PinError."""
    try:
        data = read_regular(root / PIN, PIN_MAX)
        source = (root / GUARD).read_bytes()
    except OSError as exc:
        raise PinError(f"không đọc được: {exc}") from exc
    rows = {r.version: r for r in parse(data)}
    if {r.source for r in rows.values()} != {sha256(source)}:
        raise PinError("ghi cho một guard.py khác")
    if hidden(root):
        raise PinError("bị git bỏ qua nên thay đổi của nó không ai thấy: sửa .gitignore")
    built = lines_for(source, versions)
    if wrong := [v for v, line in built.items() if line != rows[v].line]:
        raise PinError(f"bytecode của Python {', '.join(wrong)} không trùng khi dựng lại từ guard.py")
    return [v for v in versions if v not in built]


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
    lines = lines_for(source, PYTHONS)
    if lack := [v for v in PYTHONS if v not in lines]:
        raise PinError(f"thiếu Python {', '.join(lack)} trên PATH: tệp ghim phải có đủ các bản khung hỗ trợ")
    put(root / PIN, render([lines[v] for v in PYTHONS]))
    os.chmod(root / PIN, 0o644)
    return f"đã ghi {PIN} cho Python {', '.join(PYTHONS)}"


def drop(root: Path) -> str:
    (root / PIN).unlink(missing_ok=True)
    return f"không còn {PIN}: hook biên dịch guard.py từ nguồn"


def check(root: Path, everything: bool = False) -> str:
    """`everything` (CI): mọi bản Python phải dựng lại được; vắng tệp ghim thì đạt."""
    if not present(root):
        return f"{PIN} vắng: hook biên dịch guard.py từ nguồn"
    unseen = verify(root)
    if unseen and everything:
        raise PinError(f"thiếu Python {', '.join(unseen)} trên PATH nên chưa dựng lại đủ")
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
    """Bỏ bytecode của các bản guard không còn dùng (khoảng 2,5 MB mỗi tệp)."""
    for old in folder.glob("*.bin"):
        try:
            if now - old.lstat().st_mtime > KEEP_SECONDS:
                old.unlink()
        except OSError:
            continue  # phiên khác vừa xoá, hoặc là thư mục


def warm(root: Path) -> str:
    """Đổ bytecode cho bản Python đang chạy vào kho nếu kho chưa có. Chỉ ghi khi dựng ra đúng băm đã ghim."""
    if not present(root):
        return f"{PIN} vắng: không có gì để đổ"
    source = (root / GUARD).read_bytes()
    try:
        rows = parse(read_regular(root / PIN, PIN_MAX))
    except OSError as exc:
        raise PinError(f"không đọc được: {exc}") from exc
    row = next((r for r in rows if r.key.startswith(f"{sys.implementation.cache_tag}-")), None)
    if row is None or row.source != sha256(source):
        raise PinError("không có dòng cho bản Python này và guard.py hiện tại")
    path = store() / f"{row.digest}.bin"
    if _stored(path, row):
        os.utime(path)
        return "kho đã có bytecode"
    line, blob = build(sys.executable, source)
    if line != row.line:
        raise PinError("Python ở máy dựng ra bytecode khác bản đã ghim: hook vẫn chạy từ nguồn")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    _prune(path.parent, time.time())
    put(path, blob)
    return f"đã ghi {path}"


# --- Móc của xt.py ---


def _installed_hash(base: Path) -> str | None:
    """Băm tệp ghim mà bộ cài ghi trong manifest của dự án đích; không phải dự án đích → None, không có mục → ""."""
    try:
        doc = json.loads((base / MANIFEST).read_text(encoding="utf-8"))
        return str(doc["files"].get(PIN) or "").removeprefix("sha256:")
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def _doctor_lines(base: Path) -> Iterator[tuple[str, str]]:
    fix = f"xoá {PIN} (hook chạy từ nguồn, chỉ chậm hơn) hoặc chạy lại install.py"
    mine = tuple(v for v in PYTHONS if v == f"{sys.version_info[0]}.{sys.version_info[1]}")
    try:
        verify(base, mine)
        listed = _installed_hash(base)
        if listed is not None and listed != sha256(read_regular(base / PIN, PIN_MAX)):
            raise PinError("khác bản mà bộ cài đã ghi trong manifest")
    except (PinError, OSError) as exc:
        yield "error", f"{PIN} {exc} — {fix}"


def doctor(runtime: Any, base: Path) -> list[Any]:
    """Dựng lại dòng của bản Python đang chạy; các dòng khác đối chiếu cả tệp với băm của bản phát hành trong manifest."""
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="ví dụ:\n  python3 scripts/xt_guard_pin.py check\n  python3 scripts/xt_guard_pin.py drop\n\n"
        "Tệp ghim bytecode của guard (ADR-0188): write lúc cắt bản, drop khi sửa guard.py.",
    )
    ap.add_argument("action", choices=("write", "check", "drop", "warm"))
    ap.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent, help="gốc dự án")
    ap.add_argument("--all", action="store_true", help="check: thiếu bản Python nào để dựng lại cũng là lỗi (CI)")
    args = ap.parse_args(argv)
    try:
        said = (
            check(args.root, args.all)
            if args.action == "check"
            else {"write": write, "drop": drop, "warm": warm}[args.action](args.root)
        )
    except (PinError, OSError) as exc:
        hint = "" if args.action == "warm" else " — chạy lại với `write` (đủ ba bản Python) hoặc `drop`"
        print(f"✗ {PIN}: {exc}{hint}", file=sys.stderr)
        return 1
    print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main())
