"""Trích đúng mục liên quan từ cặp blueprint. Không sửa tệp hoặc thay đổi mức yêu cầu."""

import argparse
import re
from pathlib import Path

SIGNALS = {
    "site": ("PRF-STATIC-002", "PRF-STATIC-003", "PRF-STATIC-004", "UX-VISUAL-001"),
    "save": ("FE-STATE-003", "FE-STATE-008", "FE-STATE-009"),
    "retry": ("ARC-INT-002", "BE-API-008"),
    "mobile": ("PRF-MOB-005", "PRF-MOB-011", "PRF-MOB-012"),
    "desktop": ("PRF-DESK-012", "PRF-DESK-013"),
}
ITEM = re.compile(r"^- \[[ x~]\] `([A-Z0-9-]+-\d+)`")


def select(path, signals):
    needed = {name for signal in signals for name in SIGNALS.get(signal, (signal,))}
    found = {}
    for file in (path, path.with_name(path.stem + "-BACKLOG.md")):
        if file != path and not file.exists():
            continue
        current = None
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            match = ITEM.match(line)
            if match:
                current = match[1] if match[1] in needed else None
                if current:
                    if current in found:
                        raise ValueError(f"Trùng ID {current}")
                    found[current] = [f"{file.name}:{number}", line]
            elif current and line.startswith(("  ", "\t")):
                found[current].append(line)
            else:
                current = None
    if missing := needed - found.keys():
        raise ValueError(f"Thiếu ID trong hồ sơ, kiểm lại tín hiệu và phạm vi: {sorted(missing)}")
    return "\n".join(line for lines in found.values() for line in lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("signals", nargs="+", help=f"Tên nhóm {list(SIGNALS)} hoặc ID chính xác")
    args = parser.parse_args()
    try:
        print(select(args.blueprint, args.signals))
    except (ValueError, OSError) as error:
        parser.error(str(error))
