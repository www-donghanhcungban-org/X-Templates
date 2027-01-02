"""Kiểm hồ sơ ảnh, video, log của một bản dựng giao diện. Không chụp và không tự duyệt.

  python3 render-evidence.py <manifest.json> --root <thư mục bản dựng> --source <tệp> [--source <tệp> …]

Mã thoát: 0 = khớp; 1 = có mục bị bác (ảnh cũ, tệp thiếu hoặc rỗng, sai theme, bản dựng lỗi); 2 = hồ sơ sai dạng.

Manifest: `{"sources": {tệp: sha256}, "log": {file, sha256}, "entries": [{state, theme, file, sha256}]}`.
Log là JSON `{"errors": [], "operations": "pass"}` do bộ thu ghi. Theme được đo ở điểm ảnh góc trên trái của PNG,
nên chỉ phân biệt nền sáng với nền tối.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path
from typing import Any, Sequence


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def theme_of(data: bytes) -> str:
    """Điểm ảnh đầu của PNG 8 bit RGB/RGBA: mọi bộ lọc dòng đều giữ nguyên giá trị ở vị trí này."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("không phải PNG")
    offset, body, header = 8, b"", b""
    while offset + 8 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        chunk = data[offset + 8 : offset + 8 + length]
        header = chunk if kind == b"IHDR" else header
        body += chunk if kind == b"IDAT" else b""
        offset += length + 12
    if header[8:10] not in (b"\x08\x02", b"\x08\x06"):
        raise ValueError("PNG không phải RGB 8 bit")
    red, green, blue = zlib.decompressobj().decompress(body, 4)[1:4]
    return "light" if 0.2126 * red + 0.7152 * green + 0.0722 * blue > 127 else "dark"


def check_file(base: Path, record: dict[str, Any]) -> str | None:
    path = base / record["file"]
    if not path.is_file() or path.stat().st_size == 0:
        return f"{record['file']}: thiếu hoặc rỗng"
    if sha256(path) != record["sha256"]:
        return f"{record['file']}: khác băm đã ghi"
    return None


def check_content(base: Path, entry: dict[str, Any], images: dict[str, str]) -> str | None:
    """Loại bằng chứng theo nội dung, không theo đuôi tệp: PNG được đo theme, WebM là video, còn lại bị bác."""
    data = (base / entry["file"]).read_bytes()
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return None
    if not data.startswith(b"\x89PNG"):
        return f"{entry['file']}: định dạng lạ, chỉ nhận PNG hoặc WebM"
    measured = theme_of(data)
    if measured != entry["theme"]:
        return f"{entry['file']}: sai theme, đo được {measured}"
    first = images.setdefault(entry["sha256"], entry["state"])
    return None if first == entry["state"] else f"{entry['file']}: trùng ảnh với trạng thái {first}"


def check(manifest: Path, root: Path, sources: Sequence[str]) -> list[str]:
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    base = manifest.parent
    # Hợp của hai danh sách: khai thiếu `--source` không được làm nguồn trong manifest thoát đối chiếu.
    found = [
        f"{name}: ảnh cũ, nguồn đã đổi"
        for name in sorted({*sources, *doc["sources"]})
        if not (root / name).is_file() or doc["sources"].get(name) != sha256(root / name)
    ]
    if not doc["entries"]:
        found.append("không có mục bằng chứng")
    images: dict[str, str] = {}
    for entry in doc["entries"]:
        problem = check_file(base, entry) or check_content(base, entry, images)
        if problem:
            found.append(f"{entry['state']}: {problem}")
    problem = check_file(base, doc["log"])
    if problem:
        return [*found, problem]
    log = json.loads((base / doc["log"]["file"]).read_text(encoding="utf-8"))
    if log["errors"] or log["operations"] != "pass":
        found.append(f"bản dựng lỗi: {log['errors'] or log['operations']}")
    return found


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--source", action="append", required=True)
    args = parser.parse_args(argv)
    try:
        found = check(args.manifest, args.root, args.source)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, zlib.error) as error:
        return parser.error(f"hồ sơ sai dạng: {error}")
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
