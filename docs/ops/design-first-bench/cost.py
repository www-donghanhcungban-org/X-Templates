"""Chi phí ước tính của một transcript subagent: gộp theo message.id, giá theo bảng của khung.

Dùng: python3 -I cost.py <transcript.jsonl> <model-tiers.json>
Chỉ đọc trường số (usage, model, id); không in nội dung hội thoại.
"""

from __future__ import annotations

import json
import sys

ORDER = ("input_tokens", "cache_creation_5m", "cache_creation_1h", "cache_read_input_tokens", "output_tokens")


def usage_vector(usage: dict) -> list[int]:
    created = usage.get("cache_creation") or {}
    cw5 = created.get("ephemeral_5m_input_tokens")
    cw1h = created.get("ephemeral_1h_input_tokens")
    if cw5 is None and cw1h is None:
        cw5, cw1h = usage.get("cache_creation_input_tokens", 0), 0
    return [
        int(usage.get("input_tokens", 0)),
        int(cw5 or 0),
        int(cw1h or 0),
        int(usage.get("cache_read_input_tokens", 0)),
        int(usage.get("output_tokens", 0)),
    ]


def main(argv: list[str]) -> int:
    table = json.load(open(argv[2], encoding="utf-8"))["prices"]
    latest: dict[str, tuple[str, list[int]]] = {}
    turns = 0
    with open(argv[1], encoding="utf-8") as handle:
        for line in handle:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            msg = rec.get("message") if isinstance(rec, dict) else None
            if not isinstance(msg, dict) or rec.get("type") != "assistant" or not isinstance(msg.get("usage"), dict):
                continue
            mid = msg.get("id") or rec.get("uuid")
            latest[mid] = (str(msg.get("model")), usage_vector(msg["usage"]))
    totals = [0] * 5
    usd = 0.0
    unknown: set[str] = set()
    for model, vec in latest.values():
        turns += 1
        totals = [a + b for a, b in zip(totals, vec)]
        entry = table["models"].get(model)
        if entry is None:
            unknown.add(model)
            continue
        prompt = vec[0] + vec[1] + vec[2] + vec[3]
        band = entry["long"] if "long" in entry and prompt > entry.get("long_over", 10**12) else entry["std"]
        usd += sum(v * p for v, p in zip(vec, band)) / 1_000_000
    print(
        json.dumps(
            {
                "assistant_messages": turns,
                "tokens": dict(zip(("in", "cw5", "cw1h", "cr", "out"), totals)),
                "usd_estimated": round(usd, 2),
                "unknown_models": sorted(unknown),
                "prices_as_of": table["as_of"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
