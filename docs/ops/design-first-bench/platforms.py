"""Đo lượng văn bản chọn theo hồ sơ hoặc so cặp A/B từ thí nghiệm đã chạy.

Không đối số: ghép 5 hồ sơ × S/M/L rồi in số byte đầu vào và đầu ra của bộ trích.
`--pairs <tệp.json>`: tổng hợp các cặp A/B. Mã thoát: 0 = đủ đề, không ca thất bại, không số nào chưa đo;
1 = thiếu đề, có ca thất bại hoặc có số chưa đo (`null`); 2 = đầu vào sai.
"""

from __future__ import annotations

import argparse
import json
import math
import runpy
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[3]
PROFILES = {
    "static-site": ["site"],
    "web-app": ["save", "retry"],
    "mobile-app": ["mobile"],
    "desktop-app": ["desktop"],
    "api-service": ["retry"],
}
METRICS = (
    "task_ms",
    "errors",
    "build_usd",
    "change_usd",
    "input_tokens",
    "product_lines",
    "test_lines",
    "generated_lines",
    "dependencies",
)
CASES = ("news", "services", "returns", "dispatch", "field", "calendar", "editor", "import", "ticket", "job")
ARMS = ("a", "b")


def measure() -> Iterator[dict[str, Any]]:
    select = runpy.run_path(str(ROOT / "framework/templates/task-context.py"))["select"]
    with tempfile.TemporaryDirectory() as directory:
        for profile, signals in PROFILES.items():
            for scale in "SML":
                path = Path(directory) / f"{profile}-{scale}.md"
                cmd = [sys.executable, "scripts/xt.py", "compose", "--profile", profile, "--scale", scale]
                subprocess.run([*cmd, "--out", str(path)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
                full = path.stat().st_size + path.with_name(path.stem + "-BACKLOG.md").stat().st_size
                chosen = select(path, signals, Path(directory))
                if chosen.missing:
                    raise ValueError(f"{profile} {scale}: thiếu {chosen.missing}")
                yield {
                    "profile": profile,
                    "scale": scale,
                    "bytes": full,
                    "selected_bytes": len((chosen.text + "\n").encode()),
                }


def arm_of(row: dict[str, Any], arm: str) -> dict[str, Any]:
    data = row.get(arm)
    if not isinstance(data, dict):
        raise ValueError(f"Thiếu nhánh {arm}")
    if type(data.get("passed")) is not bool:
        raise ValueError(f"Nhánh {arm}: passed phải là true hoặc false")
    if not isinstance(data.get("evidence"), str) or not data["evidence"].strip():
        raise ValueError(f"Nhánh {arm}: thiếu tham chiếu bằng chứng")
    for key in METRICS:
        if key not in data:
            raise ValueError(f"Nhánh {arm}: thiếu {key} (chưa đo thì ghi null)")
        value = data[key]
        if value is None:
            continue
        # `type(...) is` loại bool; isfinite chỉ hỏi float để số nguyên rất lớn không ném OverflowError ở đây.
        if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)) or value < 0:
            raise ValueError(f"Nhánh {arm}: số đo không hợp lệ: {key}")
    return data


def compare(rows: Any) -> dict[str, Any]:
    if not isinstance(rows, list) or not rows:
        raise ValueError("Thiếu cặp đo: cần một mảng JSON không rỗng")
    groups: dict[str, list[dict[str, Any]]] = {}
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Mỗi cặp là một object có case, repeat, a, b")
        case, repeat = row.get("case"), row.get("repeat")
        if case not in CASES or type(repeat) is not int or repeat < 1 or (case, repeat) in seen:
            raise ValueError(f"Sai đề hoặc trùng lượt: {case!r} lượt {repeat!r}")
        seen.add((case, repeat))
        for arm in ARMS:
            arm_of(row, arm)
        groups.setdefault(case, []).append(row)

    def delta(pairs: list[dict[str, Any]], key: str) -> float | None:
        measured = [r["b"][key] - r["a"][key] for r in pairs if r["a"][key] is not None and r["b"][key] is not None]
        return statistics.mean(measured) if measured else None

    # Mỗi đề có trọng số bằng nhau dù số lần lặp khác nhau. Số chưa đo không vào trung bình.
    by_case = {case: {key: delta(pairs, key) for key in METRICS} for case, pairs in groups.items()}
    overall: dict[str, float | None] = {}
    for key in METRICS:
        values = [value for case in by_case.values() if (value := case[key]) is not None]
        overall[key] = statistics.mean(values) if values else None
    return {
        "missing": sorted(set(CASES) - groups.keys()),
        "failed": [[r["case"], r["repeat"], arm] for r in rows for arm in ARMS if not r[arm]["passed"]],
        "unmeasured": [
            [r["case"], r["repeat"], arm, key] for r in rows for arm in ARMS for key in METRICS if r[arm][key] is None
        ],
        "by_case": by_case,
        "mean_delta_b_minus_a": overall,
    }


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    if repeated := sorted({key for key in keys if keys.count(key) > 1}):
        raise ValueError(f"Khoá JSON lặp: {repeated}")
    return dict(pairs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pairs", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.pairs:
            report = compare(json.loads(args.pairs.read_text(encoding="utf-8"), object_pairs_hook=unique))
            print(json.dumps(report, indent=2, allow_nan=False))
            return 1 if report["missing"] or report["failed"] or report["unmeasured"] else 0
        print(json.dumps(list(measure()), indent=2))
        return 0
    except (ValueError, OSError, OverflowError, subprocess.CalledProcessError) as exc:
        return parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
