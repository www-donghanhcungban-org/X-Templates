"""Loại `invisible-chars` (QA-STATIC-022, Trojan Source CVE-2021-42574): ký tự điều khiển bidi và ký tự vô hình trong MỌI
tệp văn bản do git theo dõi — mã đọc trên màn hình khác mã chạy. Thư mục nêu ra (mặc định `.`) được liệt kê bằng
`git ls-files -z`, không đi cây: tệp chưa theo dõi hay bị `.gitignore` không bị quét, tệp theo dõi ở thư mục ẩn vẫn bị quét;
thư mục ngoài repo git (hay máy không có git) → `CheckError`, mã thoát 2 (QA-STATIC-021). Tệp nêu đích danh được quét dù
không theo dõi. Bỏ tệp nhị phân (có byte NUL hoặc không giải được UTF-8), liên kết tượng trưng và mục không phải tệp thường.
`INV000` tệp theo dõi không đọc được hay quá `MAX_SCAN`, `INV001` điều khiển bidi, `INV002` ký tự vô hình/định dạng,
`INV003` khối Tag. BOM U+FEFF ở đầu tệp được phép (BOM của Windows), ở chỗ khác là `INV002`. Ngoại lệ chỉ qua tệp JSON
`--opt allow=TỆP` (xem lại được trong diff, không có chú thích tắt theo dòng): mảng `{"path": glob, "codepoints":
["U+200D"], "reason": "…"}`; `path` khớp theo đoạn (`PurePosixPath.full_match`, `**` phủ thư mục con); thiếu lý do hay
điểm mã ngoài danh sách quét → `CheckError`. Test cần các ký tự này viết dạng escape (`"\\u202e"`), không ghi ký tự thật."""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import unicodedata
from bisect import bisect_right
from pathlib import Path, PurePosixPath

from . import CheckError, Finding, _read_prefix

HELP = "ký tự bidi/vô hình (Trojan Source) trong mọi tệp văn bản git theo dõi"
SUFFIXES: tuple[str, ...] = ()
OPTS = ("allow", "ignore")
MAX_SCAN = 64 * 1024 * 1024
BOM = 0xFEFF
BIDI = frozenset([0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)])
INVISIBLE = frozenset(
    [0x00AD, 0x180E, 0x200B, 0x200C, 0x200D, 0x2028, 0x2029, *range(0x2060, 0x2065), *range(0x206A, 0x2070)]
    + [BOM, 0xFFF9, 0xFFFA, 0xFFFB]
)
TAGS = frozenset(range(0xE0000, 0xE0080))
SCANNED = BIDI | INVISIBLE | TAGS
PATTERN = re.compile("[" + "".join(re.escape(chr(c)) for c in sorted(SCANNED)) + "]")
CODEPOINT = re.compile(r"U\+([0-9A-F]{4,6})")
Allow = list[tuple[str, frozenset[int]]]


def _code(point: int) -> str:
    return "INV001" if point in BIDI else "INV003" if point in TAGS else "INV002"


def _name(point: int) -> str:
    return unicodedata.name(chr(point), "TAG (chưa gán)")


def _tracked(folder: str) -> list[Path]:
    """Tệp thường do git theo dõi trong `folder` (đường dẫn ghép với `folder`); tệp đã xoá khỏi cây làm việc, liên kết
    và submodule bị bỏ."""
    try:
        done = subprocess.run(["git", "-C", folder, "ls-files", "-z"], capture_output=True, check=False)
    except OSError as exc:
        raise CheckError(f"{folder}: không chạy được git ({exc.strerror}) — không đánh giá được") from exc
    if done.returncode != 0:
        raise CheckError(f"{folder}: không phải repo git — không đánh giá được")
    found: list[Path] = []
    for raw in done.stdout.split(b"\0"):
        path = Path(folder, os.fsdecode(raw))
        try:
            regular = stat.S_ISREG(os.lstat(path).st_mode) if raw else False
        except OSError:
            continue
        if regular:
            found.append(path)
    return found


def gather(paths: list[str]) -> list[Path]:
    """Thay `collect`: thư mục → tệp git theo dõi; tệp → chính nó; liên kết hay đường dẫn không có → `CheckError`."""
    out: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_symlink():
            raise CheckError(f"{raw}: liên kết tượng trưng — từ chối")
        if path.is_dir():
            out.extend(_tracked(raw))
        elif path.is_file():
            out.append(path)
        else:
            raise CheckError(f"không thấy: {raw}")
    if not out:  # 0 tệp để quét là "không đánh giá được", không phải xanh (QA-STATIC-021)
        raise CheckError("không có tệp nào để quét — không đánh giá được")
    return out


def _entry(item: object, where: str) -> tuple[str, frozenset[int]]:
    if not isinstance(item, dict):
        raise CheckError(f"{where}: cần object có path, codepoints, reason")
    glob, points, reason = item.get("path"), item.get("codepoints"), item.get("reason")
    if not isinstance(glob, str) or not glob or not isinstance(reason, str) or not reason.strip():
        raise CheckError(f"{where}: cần path và reason khác rỗng")
    if not isinstance(points, list) or not points:
        raise CheckError(f"{where}: codepoints cần mảng khác rỗng dạng U+XXXX")
    parsed: set[int] = set()
    for point in points:
        match = CODEPOINT.fullmatch(point) if isinstance(point, str) else None
        if match is None or int(match.group(1), 16) not in SCANNED:
            raise CheckError(f"{where}: {point!r} không phải điểm mã U+XXXX trong danh sách quét")
        parsed.add(int(match.group(1), 16))
    return glob, frozenset(parsed)


def load_allow(name: str) -> Allow:
    """Tệp ngoại lệ → [(glob, điểm mã)]; đọc lỗi hay sai dạng → `CheckError` (mã 2), không âm thầm bỏ ngoại lệ."""
    try:
        data = json.loads(Path(name).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise CheckError(f"--opt allow: không đọc được {name} ({type(exc).__name__})") from exc
    if not isinstance(data, list):
        raise CheckError(f"--opt allow: {name} cần mảng JSON")
    return [_entry(item, f"{name}[{index}]") for index, item in enumerate(data)]


def _allowed(path: Path, point: int, allow: Allow) -> bool:
    rel = PurePosixPath(path.as_posix())
    return any(point in points and rel.full_match(glob) for glob, points in allow)


def _scan(path: Path, text: str, allow: Allow) -> list[Finding]:
    starts = [m.end() for m in re.finditer("\n", text)]
    found: list[Finding] = []
    for match in PATTERN.finditer(text):
        point = ord(match.group())
        if (point == BOM and match.start() == 0) or _allowed(path, point, allow):
            continue
        line = bisect_right(starts, match.start())
        column = match.start() - (starts[line - 1] if line else 0) + 1
        message = f"cột {column}: U+{point:04X} {_name(point)}"
        found.append(Finding(str(path), line + 1, _code(point), message))
    return found


def check(files: list[Path], opts: dict[str, str]) -> list[Finding]:
    ignore = {c.strip() for c in opts.get("ignore", "").split(",") if c.strip()}
    allow = load_allow(opts["allow"]) if opts.get("allow") else []
    found: list[Finding] = []
    for path in files:
        data = _read_prefix(path, MAX_SCAN + 1)
        if data is None or len(data) > MAX_SCAN:
            found.append(Finding(str(path), 0, "INV000", "không đọc được hoặc quá lớn — chưa kiểm ký tự ẩn"))
            continue
        if b"\0" in data:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        found += _scan(path, text, allow)
    return [f for f in found if f.code not in ignore]
