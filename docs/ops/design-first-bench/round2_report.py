"""Tính E1–E6, điều kiện lùi và kiểm định hoán vị của vòng 2 từ số liệu các cặp (T-5739).

Dùng: python3 -I round2_report.py [--protocol protocol.json] <design-first-bench-round2.json>
  hoặc python3 -I round2_report.py <pair-result.json> <pair-result.json> ... (mỗi tệp một cặp)

Quy tắc đọc ngưỡng (ghi ở đây vì tiêu chí chốt trước nói "trung bình theo cặp" mà chưa nói trung bình của tỷ số hay tỷ số
của tổng): E2, E3 và E4 chỉ **đạt khi cả hai cách đọc đều đạt**: trung bình của tỷ số từng cặp, và tỷ số của tổng. E4
đọc theo số dòng mã sản phẩm của bản dựng đầu; số dòng sau yêu cầu đổi được báo kèm và cũng phải đạt. Cách đọc chặt
hơn thắng (AGENTS.md §4, tiêu chí 1).

Cỡ mẫu (AUD-CODE-088): lần đo mới chốt và commit tệp protocol TRƯỚC khi xem kết quả, dạng
`{"min_pairs": 6, "pair_ids": ["p0", ...]}`. Không có protocol, thiếu, thừa hay trùng cặp thì không được khai "hiệu quả".

Mỗi cặp trong tệp vào có dạng:
  {"id", "kind", "usage_ux": {"a": {"total"}, "b_prime": {"total"}}, "visual": {"a": {"total"}, "b_prime": {"total"}},
   "functional": {"all_pass": {"a": bool, "b_prime": bool}}, "cost_usd_estimated": {"build": {...}, "change": {...}},
   "footprint": {"a": {"first_lines", "change": {"added", "removed"}}, "b_prime": {...}},
   "mock_on_real_path": {"a": [...], "b_prime": [...]}}
"""

from __future__ import annotations

from itertools import product
import json
from pathlib import Path
import sys
from typing import Any

THRESHOLDS = {
    "e1_mean": 2.0,
    "e1_share": 2 / 3,
    "e2": 1.25,
    "e3": 0.75,
    "e4": 1.15,
    "e6_mean": 1.0,
    "e6_share": 2 / 3,
    "rollback_usage": -3.0,
    "rollback_cost": 1.5,
}


def mean(values: list[float]) -> float:
    return sum(values) / len(values)


def sign_flip_p(diffs: list[float]) -> float:
    """p hai phía của kiểm định hoán vị dấu, chính xác (2^n tổ hợp), cho trung bình của hiệu từng cặp."""
    observed = abs(sum(diffs))
    total = 0
    extreme = 0
    for signs in product((1, -1), repeat=len(diffs)):
        total += 1
        if abs(sum(s * d for s, d in zip(signs, diffs))) >= observed - 1e-12:
            extreme += 1
    return extreme / total


def share_at_least(diffs: list[float], bound: float = 0.0) -> float:
    return sum(1 for d in diffs if d >= bound) / len(diffs)


def ratio_views(pairs: list[dict[str, Any]], pick: Any) -> dict[str, float]:
    ratios = [pick(p)["b_prime"] / pick(p)["a"] for p in pairs]
    return {
        "mean_of_ratios": mean(ratios),
        "ratio_of_sums": sum(pick(p)["b_prime"] for p in pairs) / sum(pick(p)["a"] for p in pairs),
        "worst": max(ratios),
    }


def cost_of(p: dict[str, Any], phase: str) -> dict[str, float]:
    costs = p["cost_usd_estimated"][phase]
    return {"a": float(costs["a"]), "b_prime": float(costs["b_prime"])}


def build_cost(p: dict[str, Any]) -> dict[str, float]:
    return cost_of(p, "build")


def change_cost(p: dict[str, Any]) -> dict[str, float]:
    return cost_of(p, "change")


def first_lines(p: dict[str, Any]) -> dict[str, float]:
    fp = p["footprint"]
    return {"a": fp["a"]["first_lines"], "b_prime": fp["b_prime"]["first_lines"]}


def final_lines(p: dict[str, Any]) -> dict[str, float]:
    fp = p["footprint"]
    out = {}
    for arm in ("a", "b_prime"):
        change = fp[arm]["change"]
        out[arm] = fp[arm]["first_lines"] + change["added"] - change["removed"]
    return out


def check_sample(ids: list[str], protocol: dict[str, Any] | None) -> dict[str, Any]:
    """So các cặp đã đo với mẫu chốt trước. Không có protocol thì mẫu không đủ."""
    if protocol is None:
        return {"ok": False, "reason": "không có protocol chốt trước"}
    floor, planned = protocol["min_pairs"], protocol["pair_ids"]
    if type(floor) is not int or floor < 1 or len(set(planned)) != len(planned) or len(planned) < floor:
        raise ValueError("protocol sai: cần min_pairs nguyên >= 1 và pair_ids không trùng, đủ min_pairs")
    missing = sorted(set(planned) - set(ids))
    extra = sorted(set(ids) - set(planned))
    duplicated = sorted({i for i in ids if ids.count(i) > 1})
    return {
        "ok": not (missing or extra or duplicated),
        "min_pairs": floor,
        "missing": missing,
        "extra": extra,
        "duplicated": duplicated,
    }


def split_failures(pairs: list[dict[str, Any]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"only_a": [], "only_b_prime": [], "both": []}
    for p in pairs:
        passed = p["functional"]["all_pass"]
        if not passed["a"] and not passed["b_prime"]:
            out["both"].append(p["id"])
        elif not passed["a"]:
            out["only_a"].append(p["id"])
        elif not passed["b_prime"]:
            out["only_b_prime"].append(p["id"])
    return out


def evaluate(doc: dict[str, Any], protocol: dict[str, Any] | None = None) -> dict[str, Any]:
    pairs = doc["pairs"]
    sample = check_sample([p["id"] for p in pairs], protocol)
    usage = [p["usage_ux"]["b_prime"]["total"] - p["usage_ux"]["a"]["total"] for p in pairs]
    visual = [p["visual"]["b_prime"]["total"] - p["visual"]["a"]["total"] for p in pairs]
    t = THRESHOLDS
    e1 = mean(usage) >= t["e1_mean"] and share_at_least(usage) >= t["e1_share"]
    e6 = mean(visual) >= t["e6_mean"] and share_at_least(visual) >= t["e6_share"]
    build = ratio_views(pairs, build_cost)
    change = ratio_views(pairs, change_cost)
    lines_first = ratio_views(pairs, first_lines)
    lines_final = ratio_views(pairs, final_lines)
    e2 = max(build["mean_of_ratios"], build["ratio_of_sums"]) <= t["e2"]
    e3 = max(change["mean_of_ratios"], change["ratio_of_sums"]) <= t["e3"]
    unisolated = {arm: sorted({f for p in pairs for f in p["mock_on_real_path"][arm]}) for arm in ("a", "b_prime")}
    e4 = (
        max(lines_first["mean_of_ratios"], lines_first["ratio_of_sums"]) <= t["e4"]
        and max(lines_final["mean_of_ratios"], lines_final["ratio_of_sums"]) <= t["e4"]
        and not unisolated["b_prime"]
    )
    e5 = all(all(p["functional"]["all_pass"].values()) for p in pairs)
    claim = sample["ok"] and e1 and e6 and (e2 or e3) and e4 and e5
    rollback = {
        "usage_worse_by_3": mean(usage) <= t["rollback_usage"],
        "cost_over_1_5": max(build["mean_of_ratios"], build["ratio_of_sums"]) > t["rollback_cost"],
        "e5_failed": not e5,
    }
    return {
        "pairs": [p["id"] for p in pairs],
        "n": len(pairs),
        "sample": sample,
        "e5_failures": split_failures(pairs),
        "usage": {"diffs": usage, "mean": mean(usage), "share_b_ge_a": share_at_least(usage), "p": sign_flip_p(usage)},
        "visual": {
            "diffs": visual,
            "mean": mean(visual),
            "share_b_ge_a": share_at_least(visual),
            "p": sign_flip_p(visual),
        },
        "cost_build": build,
        "cost_change": change,
        "lines_first": lines_first,
        "lines_final": lines_final,
        "unisolated_mock": unisolated,
        "criteria": {"E1": e1, "E2": e2, "E3": e3, "E4": e4, "E5": e5, "E6": e6},
        "claim": "hiệu quả" if claim else "chưa chứng minh",
        "rollback": rollback,
        "rollback_proposed": any(rollback.values()),
    }


def load_pairs(paths: list[str]) -> dict[str, Any]:
    """Một tệp có khoá `pairs`, hoặc nhiều tệp kết quả từng cặp (mỗi tệp là một cặp)."""
    docs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]
    if len(docs) == 1 and "pairs" in docs[0]:
        loaded: dict[str, Any] = docs[0]
        return loaded
    return {"pairs": docs}


def main(argv: list[str]) -> int:
    args = argv[1:]
    protocol = None
    if args[:1] == ["--protocol"] and len(args) > 1:
        protocol = json.loads(Path(args[1]).read_text(encoding="utf-8"))
        args = args[2:]
    if not args:
        print(__doc__)
        return 2
    print(json.dumps(evaluate(load_pairs(args), protocol), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
