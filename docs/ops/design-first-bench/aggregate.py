"""Gộp kết quả lát 5 thành một tệp JSON: python3 -I aggregate.py <run1> <model-tiers.json> <ra.json>"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BRIEFS = {"fleet": "holdout/saas-fleet-maintenance", "edu": "holdout/edu-assignment-feedback"}


def cost_usd(transcript: Path, tiers: str) -> float:
    proc = subprocess.run(
        [sys.executable, "-I", str(HERE / "cost.py"), str(transcript), tiers],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(json.loads(proc.stdout)["usd_estimated"])


def probe_summary(path: Path) -> dict:
    doc = json.loads(path.read_text(encoding="utf-8"))
    widths = doc["widths"]
    clean = all(not w["horizontal_overflow"] and not w["console_errors"] and not w["failed_requests"] for w in widths)
    return {"probe_clean": clean, "lint_findings": doc["lint"]["findings"]}


def main(argv: list[str]) -> int:
    run = Path(argv[1])
    tiers = argv[2]
    spec = json.loads((run / "agents.json").read_text(encoding="utf-8"))
    results = json.loads((run / "results.json").read_text(encoding="utf-8"))
    base = Path(spec["transcript_dir"])
    pairs = []
    for pair_id in ("fleet-1", "fleet-2", "fleet-3", "edu-1", "edu-2", "edu-3"):
        mapping = json.loads((run / pair_id / "blind-map.json").read_text(encoding="utf-8"))
        arms = {}
        for label, arm in mapping.items():
            score = results[pair_id][label]
            ux = score["ux"]
            probe = probe_summary(run / pair_id / f"probe-{arm}.json")
            build_agent = spec["builds"][f"{pair_id}/{arm}"]
            arms[arm] = {
                "ux": ux,
                "ux_total": sum(sum(items) for items in ux.values()),
                "tasks_pass": score["tasks_pass"],
                "cost_usd": cost_usd(base / f"{build_agent}.output", tiers),
                **probe,
            }
        pairs.append({"id": pair_id, "brief": BRIEFS[pair_id.split("-")[0]], "arms": {k: arms[k] for k in ("a", "b")}})
    out = {
        "schema": 1,
        "recorded": "2026-12-17",
        "decision": "D-874",
        "fixture_commit": "337e35d7da224faf609f80974e07f23ddf0d4e50",
        "arms": {"a": "lát dọc", "b": "Design-First"},
        "scale": {"ux_items": 5, "item_max": 5, "widths": [390, 1280], "total_max": 50},
        "pairs": pairs,
    }
    Path(argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("đã ghi", argv[3], "với", len(pairs), "cặp")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
