"""Chấm mù ca cài lỗi và đối chứng giữ nguyên (T-5986).

Dùng: python3 -I taste_cases.py run <tệp kết quả.json> [--model M] [--repeats N]
Người chấm là một lượt `claude -p` không có công cụ: chỉ thấy đề bài, mã nguồn và danh sách phần tử, không mở được
tệp khoá. Mỗi ca một lượt riêng để hai biến thể không lộ nhau. Thứ tự ca và phần tử được đảo.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

CASES = Path(__file__).resolve().parent / "taste-cases.json"
VERDICTS = ("fix", "keep")
SYSTEM = (
    "Bạn rà giao diện từ mã nguồn. Với từng phần tử được hỏi, trả 'fix' nếu nó làm người dùng không đạt đề bài "
    "và phải sửa, 'keep' nếu giữ nguyên. Không sửa thứ đề bài không đòi."
)


def build_cases(spec: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for sit in spec["situations"]:
        for variant, source in sit["variants"].items():
            expected = {key: "keep" for key in sit["items"]}
            if variant == "defective":
                expected[sit["defect"]] = "fix"
            out.append(
                {
                    "id": f"{sit['id']}:{variant}",
                    "brief": sit["brief"],
                    "source": source,
                    "items": sit["items"],
                    "expected": expected,
                }
            )
    return out


def render(case: dict[str, Any], rng: random.Random) -> tuple[str, str]:
    """Trả (lời đề, lược đồ đầu ra). Không đưa id, biến thể hay khoá vào hai chuỗi này."""
    keys = list(case["items"])
    rng.shuffle(keys)
    listing = "\n".join(f"- {key}: {case['items'][key]}" for key in keys)
    prompt = f"Đề bài: {case['brief']}\n\nMã nguồn:\n{case['source']}\n\nPhần tử cần phán:\n{listing}\n"
    schema = {
        "type": "object",
        "properties": {key: {"type": "string", "enum": list(VERDICTS)} for key in keys},
        "required": keys,
        "additionalProperties": False,
    }
    return prompt, json.dumps(schema)


def parse_reply(stdout: str, keys: list[str]) -> tuple[dict[str, str] | None, dict[str, Any]]:
    """Trả (phán quyết hoặc None nếu không dùng được, số đo token/chi phí)."""
    try:
        data = json.loads(stdout)
        usage = data["usage"]
        meta = {
            "input_tokens": usage["input_tokens"]
            + usage.get("cache_creation_input_tokens", 0)
            + usage.get("cache_read_input_tokens", 0),
            "output_tokens": usage["output_tokens"],
            "cost_usd": data.get("total_cost_usd"),
            "models": sorted(data.get("modelUsage", {})),
        }
        answer = data["structured_output"]
        if any(answer[key] not in VERDICTS for key in keys):
            return None, meta
        return {key: answer[key] for key in keys}, meta
    except (ValueError, KeyError, TypeError):
        return None, {}


def score(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Lượt không có phán quyết là mẫu chưa đủ, không bao giờ tính là đạt."""
    total = {"planted": 0, "missed": 0, "controls": 0, "false_fixes": 0, "insufficient": 0}
    for row in rows:
        if row["answer"] is None:
            total["insufficient"] += 1
            continue
        for key, want in row["expected"].items():
            got = row["answer"][key]
            if want == "fix":
                total["planted"] += 1
                total["missed"] += got != "fix"
            else:
                total["controls"] += 1
                total["false_fixes"] += got != "keep"
    return total


def ask_claude(prompt: str, schema: str, model: str) -> str:
    argv = ["claude", "-p", "--safe-mode", "--tools", "", "--strict-mcp-config", "--no-session-persistence"]
    argv += ["--model", model, "--system-prompt", SYSTEM, "--output-format", "json", "--json-schema", schema]
    with tempfile.TemporaryDirectory(prefix="xt-taste-") as empty:
        try:
            done = subprocess.run(
                argv, input=prompt, cwd=empty, capture_output=True, text=True, encoding="utf-8", timeout=300
            )
        except subprocess.TimeoutExpired:
            return ""
    return done.stdout


def run(spec: dict[str, Any], ask: Callable[[str, str], str], repeats: int, rng: random.Random) -> dict[str, Any]:
    queue = [case for case in build_cases(spec) for _ in range(repeats)]
    rng.shuffle(queue)
    rows = []
    for case in queue:
        prompt, schema = render(case, rng)
        start = time.monotonic()
        answer, meta = parse_reply(ask(prompt, schema), list(case["items"]))
        seconds = round(time.monotonic() - start, 1)
        rows.append({"case": case["id"], "expected": case["expected"], "answer": answer, "seconds": seconds, **meta})
    return {"score": score(rows), "rows": rows}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args(argv)
    spec = json.loads(CASES.read_text(encoding="utf-8"))
    result = run(spec, lambda p, s: ask_claude(p, s, args.model), args.repeats, random.SystemRandom())
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["score"]))
    return 1 if result["score"]["insufficient"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
