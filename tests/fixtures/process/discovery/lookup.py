"""Mẫu tra cứu tối giản, chỉ dùng dữ liệu được truyền từ môi trường thử."""

import os
import sys
from pathlib import Path


def main():
    value = os.environ.get("DOCUMENT_DIR", "").strip()
    if not value:
        print("Thiếu DOCUMENT_DIR", file=sys.stderr)
        return 2
    try:
        document = (Path(value) / "guide.txt").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError) as exc:
        print(f"Không đọc được hướng dẫn: {exc}", file=sys.stderr)
        return 2
    if not document:
        print("Hướng dẫn rỗng", file=sys.stderr)
        return 2
    print(document)
    if os.environ.get("SUGGESTIONS_AVAILABLE") == "1":
        print("Gợi ý khả dụng")
    else:
        print("Gợi ý không khả dụng")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
