"""Mô hình dữ liệu giả cho thử chiến dịch và cohort, không tích hợp analytics thật."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
import random


def assign(ids, seed):
    if len(ids) != len(set(ids)):
        raise ValueError("ID trùng")
    shuffled = sorted(ids)
    random.Random(seed).shuffle(shuffled)
    return [
        {"id": value, "group": ("control" if index % 2 == 0 else "treatment")} for index, value in enumerate(shuffled)
    ]


def check_promise(campaign, offer):
    if campaign["price"] != offer["price"] or campaign["duration_days"] != offer["duration_days"]:
        raise ValueError("lời hứa sai với ưu đãi")


def experiment(plan, assignments):
    for key in ("hypothesis", "primary", "guardrail", "unit", "stop", "minimum_effect"):
        if not plan.get(key):
            raise ValueError("thiếu kế hoạch")
    if plan["randomized"] is not True or plan["sample_required"] < 2:
        raise ValueError("thiếu ngẫu nhiên hoặc cỡ mẫu")
    ids = [a["id"] for a in assignments]
    if len(ids) != len(set(ids)) or any(a["group"] not in ("control", "treatment") for a in assignments):
        raise ValueError("phân nhóm")
    counts = Counter(a["group"] for a in assignments)
    if abs(counts["control"] - counts["treatment"]) > plan["max_imbalance"]:
        raise ValueError("lệch phân nhóm")
    return "đủ mẫu" if len(counts) == 2 and len(ids) >= plan["sample_required"] else "chưa đủ mẫu"


def read_events(events):
    seen = {}
    states = {}
    for event in sorted(events, key=lambda e: datetime.fromisoformat(e["at"])):
        if event["id"] in seen:
            if seen[event["id"]] != event:
                raise ValueError("ID sự kiện trùng nội dung khác")
            continue
        seen[event["id"]] = event
        when = datetime.fromisoformat(event["at"])
        if when.utcoffset() is None:
            raise ValueError("thiếu múi giờ")
        day = when.astimezone(timezone.utc).date()
        state = states.setdefault(event["user"], {"consent": False, "events": []})
        kind = event["kind"]
        if kind == "consent":
            state["consent"] = True
        elif kind == "withdraw":
            state["consent"] = False
        elif not state["consent"]:
            raise ValueError("sự kiện sau từ chối hoặc rút quyền")
        else:
            if kind in {"complete", "activate"} and not any(k == "enter" for k, _ in state["events"]):
                raise ValueError("thiếu bước vào luồng")
            state["events"].append((kind, day))
    return states


def measure(events, cutoff, complete=True):
    if not complete:
        return None
    end = date.fromisoformat(cutoff)
    states = read_events(events)
    eligible = [s for s in states.values() if any(k == "enter" and d <= end for k, d in s["events"])]
    completed = sum(any(k == "complete" and d <= end for k, d in s["events"]) for s in eligible)
    activated = []
    for state in eligible:
        dates = [d for k, d in state["events"] if k == "activate" and d + timedelta(days=7) <= end]
        if dates:
            activated.append((state, min(dates)))
    returned = sum(
        any(k == "return" and d == start + timedelta(days=7) for k, d in state["events"]) for state, start in activated
    )
    counts = Counter(k for s in states.values() for k, d in s["events"] if d <= end)
    return {
        "conversion": completed / len(eligible) if eligible else None,
        "d7": returned / len(activated) if activated else None,
        "cancel": counts["cancel"],
        "refund": counts["refund"],
        "complaint": counts["complaint"],
    }
