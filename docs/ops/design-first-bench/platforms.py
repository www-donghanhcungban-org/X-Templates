"""Đo lượng văn bản chọn theo hồ sơ hoặc so cặp A/B từ thí nghiệm đã chạy."""

import argparse
import json
import math
import runpy
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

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


def measure():
    select = runpy.run_path(str(ROOT / "framework/templates/task-context.py"))["select"]
    with tempfile.TemporaryDirectory() as directory:
        for profile, signals in PROFILES.items():
            for scale in "SML":
                path = Path(directory) / f"{profile}-{scale}.md"
                cmd = [
                    sys.executable,
                    "scripts/xt.py",
                    "compose",
                    "--profile",
                    profile,
                    "--scale",
                    scale,
                    "--out",
                    str(path),
                ]
                subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
                full = path.stat().st_size + path.with_name(path.stem + "-BACKLOG.md").stat().st_size
                yield {
                    "profile": profile,
                    "scale": scale,
                    "bytes": full,
                    "selected_bytes": len((select(path, signals) + "\n").encode()),
                }


def compare(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Thiếu cặp đo")
    groups = {}
    seen = set()
    for row in rows:
        case, repeat = row["case"], row["repeat"]
        if case not in CASES or type(repeat) is not int or repeat < 1 or (case, repeat) in seen:
            raise ValueError("Sai đề hoặc trùng lượt")
        seen.add((case, repeat))
        for arm in ("a", "b"):
            data = row[arm]
            if (
                type(data["passed"]) is not bool
                or not isinstance(data["evidence"], str)
                or not data["evidence"].strip()
            ):
                raise ValueError("Thiếu bằng chứng hoặc kết quả tác vụ")
            for key in METRICS:
                value = data[key]
                if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                    raise ValueError(f"Số đo không hợp lệ: {key}")
        groups.setdefault(case, []).append(row)
    # Mỗi đề có trọng số bằng nhau dù số lần lặp khác nhau.
    by_case = {
        case: {key: statistics.mean(r["b"][key] - r["a"][key] for r in pairs) for key in METRICS}
        for case, pairs in groups.items()
    }
    return {
        "missing": sorted(set(CASES) - groups.keys()),
        "failed": [[r["case"], r["repeat"], arm] for r in rows for arm in ("a", "b") if not r[arm]["passed"]],
        "by_case": by_case,
        "mean_delta_b_minus_a": {k: statistics.mean(case[k] for case in by_case.values()) for k in METRICS},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path)
    args = parser.parse_args()
    try:
        if args.pairs:
            report = compare(json.loads(args.pairs.read_text(encoding="utf-8")))
            print(json.dumps(report, indent=2, allow_nan=False))
            sys.exit(1 if report["missing"] or report["failed"] else 0)
        print(json.dumps(list(measure()), indent=2))
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
