"""Baseline chi phí agent và bản đồ điểm nóng (T-5503, CE-03). Chỉ stdlib, chỉ dùng trong repo khung, chỉ ĐỌC.

KPI chính (T-5509, D-793, SPEC-slice-ledger §2.11): tổng chi phí mọi lần chạy (gồm phiên chính) trong một cửa sổ theo thời
điểm chạy thật, chia cho số task hoàn thành trong cửa sổ — lần đầu task được đánh `[x]` trong PLAN ở một commit trên `main`
(lịch sử git first-parent). Cửa sổ: toàn bộ dữ liệu, từng tuần ISO, từng vòng (PLAN). KPI gán từng task (dưới) là cận dưới,
giữ để phân tách. Nguồn: sự kiện `cost` của sổ lát (SPEC-slice-ledger §2.3,
§2.9 — nối lần chạy với task và lát/PR) và, nếu có, transcript của host qua bộ đọc `xt_cost_ingest` (tổng gồm phiên chính
và lần chạy chưa gán: mẫu số của độ phủ). Hai nguồn trùng `cost_id` thì lấy sổ (§2.5). Mỗi số là một số đo của
`xt_eng.baseline` (giá trị, mẫu số, SHA, lệnh, exit, phiên bản Python); mẫu số 0, không có nguồn hay không định giá được
→ `chưa đo` kèm lý do, không bao giờ thành 0. Tất định: cùng dữ liệu → cùng báo cáo (sắp xếp, làm tròn, không đồng hồ).
Không in nội dung hội thoại, đường dẫn ngoài repo, ID phiên hay mã agent."""

from __future__ import annotations

import argparse
import datetime
import json
import math
import platform
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt
import xt_cost_ingest as ci
import xt_flow

from xt_eng import baseline as bl

Doc = dict[str, Any]
Spread = tuple[tuple[datetime.datetime | None, float], ...]
SCHEMA: Final = 1
TASK: Final = "T-5503"
COMMAND: Final = "python3 scripts/xt_eng/cost_baseline.py generate --project <checkout chính>"
ROLES: Final = (
    "main",
    "executor-deep",
    "executor",
    "executor-mech",
    "reviewer",
    "reviewer-alt",
    "researcher",
    "explore",
)
LAYERS: Final = ("cr", "cw5", "cw1h", "in", "out")
LAYER_LABEL: Final = {
    "cr": "đọc cache",
    "cw5": "ghi cache 5 phút",
    "cw1h": "ghi cache 1 giờ",
    "in": "input không cache",
    "out": "output",
}
WHY_LABEL: Final = {
    "main": "phiên chính",
    "no_task": "lần chạy không có T-ID",
    "ambiguous": "nhiều T-ID (mơ hồ)",
    "not_in_plan": "T-ID không có trong PLAN nào",
    "not_ingested": "gán được (mã, nhánh hay cửa sổ) nhưng chưa nhập sổ",
}
ATTR_LAYERS: Final = {
    "direct": frozenset({"direct"}),
    "direct_branch": frozenset({"direct", "branch"}),
    "direct_branch_window": frozenset(ci.PROVENANCES),
}
ATTR_LABEL: Final = {
    "direct": "chỉ mã trong mô tả (`direct`)",
    "direct_branch": "+ nhánh/worktree (`branch`)",
    "direct_branch_window": "+ cửa sổ runs.jsonl (`window`)",
}
COVERAGE_MIN: Final = 0.70  # SPEC-slice-ledger §2.10: độ phủ USD tối thiểu để KPI được dùng quyết đổi mặc định
CAUSES: Final = ("declared", "escalated", "override", "unknown")
CAUSE_LABEL: Final = {
    "declared": "khai sẵn (`exec: deep` trong PLAN)",
    "escalated": f"chuyển cấp (≥ {xt.ESCALATE_AFTER} lần đỏ không phải tầng sâu trong runs.jsonl)",
    "override": "ghi đè (PLAN khai tầng khác, không thấy chuyển cấp)",
    "unknown": "chưa biết (lần chạy không gán được task trong PLAN)",
}
DEEP: Final = "executor-deep"
EXECUTORS: Final = frozenset(("executor-deep", "executor", "executor-mech"))
OWNER_SHARE: Final = 0.59  # chủ repo nêu (tỉ lệ usage subagent)
CE01_SHARE: Final = 0.39  # CE-01 §2.1 (chi phí ước tính trên tổng)
MATCH_TOL: Final = 0.02
P90_MIN: Final = 10
TOP: Final = 10
NO_LEDGER: Final = "sổ lát không có sự kiện `cost`"
NO_TOTAL: Final = "thiếu transcript, không có tổng"
NO_TIMED: Final = "không có `cost` mang thời điểm lần chạy"
NO_PRICE: Final = "không khoản nào định giá được"
UTC_FLOOR: Final = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
MAIN_REF: Final = "main"
PLAN_SPECS: Final = (":(glob)docs/**/PLAN*.md", ":(glob)PLAN*.md")  # PLAN đang dùng và đã lưu trữ
TICK_RE: Final = re.compile(r"^\+\s*- \[[xX]\] `(T-[0-9]{3,5})`")
NO_GIT: Final = "không đọc được lịch sử git của `main`"
NO_DONE: Final = "mẫu số 0: không task nào hoàn thành trong cửa sổ"
NO_WIN_PRICE: Final = "không khoản nào trong cửa sổ định giá được"
NO_WIN_ITEMS: Final = "không có khoản chi nào trong cửa sổ"
WEEK: Final = datetime.timedelta(days=7)
TICK_US: Final = datetime.timedelta(microseconds=1)


@dataclass(frozen=True)
class Item:
    """Một khoản chi (một `cost_id`): lần chạy agent × model × dải giá. `why` = `task` khi gán được task qua sổ."""

    cost_id: str
    role: str
    scope: str
    model: str
    run: str
    tokens: dict[str, int]
    usd: float | None
    layer_usd: dict[str, float] | None
    task: str | None = None
    why: str = "task"
    slice: str = ""
    outcome: str = "unrecorded"
    at: datetime.datetime | None = None
    cand: str | None = None  # task gán được (sổ hay dự kiến sau `ingest`), theo `prov` (T-5508)
    prov: str = "none"
    spread: Spread = ()  # (thời điểm, trọng số) từng `message.id` từ transcript (T-5509); rỗng → cả khoản ở `at`

    @property
    def total(self) -> int:
        return sum(self.tokens.values())


@dataclass(frozen=True)
class TaskInfo:
    plan: str
    done: bool
    tier: str


@dataclass
class History:
    """Từ `.autopilot/runs.jsonl`: số lượt, lần đỏ không phải tầng sâu, lần đỏ sau lần xanh đầu (rework)."""

    rows: Counter[str] = field(default_factory=Counter)
    red_non_deep: Counter[str] = field(default_factory=Counter)
    rework: Counter[str] = field(default_factory=Counter)
    first_green: dict[str, datetime.datetime] = field(default_factory=dict)


@dataclass
class Out:
    """Bộ gom số đo: `has_items` = có khoản chi nào; `has_total` = có transcript (nguồn tổng)."""

    ctx: bl.Context
    has_items: bool
    has_total: bool
    command: str = COMMAND
    metrics: list[Doc] = field(default_factory=list)

    def add(
        self,
        name: str,
        value: float | None,
        den: int,
        unit: str,
        *,
        total: bool = False,
        reason: str = "",
        zero: str = "mẫu số 0",
        **extra: Any,
    ) -> None:
        """Lý do `chưa đo` theo thứ tự: thiếu nguồn → mẫu số 0 (`zero`) → `reason` của số đo → không có dữ liệu."""
        ok = self.has_items and (self.has_total or not total)
        run = bl.Run(self.command, 0 if ok else 1, 0.0, 0.0, "")
        m = bl.metric(self.ctx, name, value, den, unit, run, ok)
        m["samples"] = den
        if m["status"] == bl.NOT_MEASURED:
            source = NO_LEDGER if not self.has_items else NO_TOTAL
            m["reason"] = source if not ok else zero if den == 0 else reason or "không có dữ liệu"
        m.update({k: v for k, v in sorted(extra.items()) if v})
        self.metrics.append(m)


def _num(value: object) -> float:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def _text(value: object, default: str) -> str:
    return value if isinstance(value, str) and value else default


def _tokens(raw: object) -> dict[str, int]:
    """Lớp có số nguyên ≥ 0; lớp vắng không ghi (thiếu, không phải 0)."""
    src = raw if isinstance(raw, dict) else {}
    return {k: v for k in LAYERS if isinstance(v := src.get(k), int) and not isinstance(v, bool) and v >= 0}


def pricing(data: Doc) -> tuple[float | None, dict[str, float] | None]:
    """USD ước tính như `xt_flow` (SPEC §2.4/§2.6) và tách theo lớp khi có bảng giá; gói thuê bao → không quy ra tiền."""
    if data.get("plan"):
        return None, None
    usd = xt_flow._cost_usd(data)
    price, tokens = data.get("price"), _tokens(data.get("tokens"))
    if usd is None and tokens and not any(tokens.values()):
        return 0.0, None  # lượt đo được 0 token (vd. `<synthetic>`): không có gì để định giá — 0 thật, không phải thiếu
    if usd is None or not isinstance(price, dict):
        return usd, None
    return usd, {k: tokens.get(k, 0) * _num(xt_flow._layer_price(price, k)) / 1_000_000 for k in LAYERS}


def run_at(ev: Doc) -> datetime.datetime | None:
    """Thời điểm lần chạy: `loop record` ghi lúc chạy (`at`); sự kiện nhập transcript mang `at` lúc nhập nên chỉ tin
    `run_ts.first` (T-5508); thiếu → None (bộ sinh lấy từ transcript cùng `cost_id` nếu còn)."""
    if ev.get("source") != ci.SOURCE:
        return xt._deploy_utc(ev.get("at"))
    stamp = ev["data"].get("run_ts")
    return ci.utc(stamp.get("first")) if isinstance(stamp, dict) else None


def ledger_prov(data: Doc, task: str | None) -> str:
    """`provenance.task` của sự kiện (T-5508); sự kiện cũ không có khoá: có task → `direct`."""
    prov = data.get("provenance")
    value = prov.get("task") if isinstance(prov, dict) else None
    if task is None:
        return "none"
    return value if value in ci.PROVENANCES else "direct"


def ledger_items(events: list[Doc]) -> list[Item]:
    """Khoản chi của sổ lát, mỗi `cost_id` một lần (`xt_flow._costs`); thời điểm lần chạy theo `run_at`."""
    out = []
    for cid, ev in sorted(xt_flow._costs(events).items()):
        d = ev["data"]
        task = d.get("task") if isinstance(d.get("task"), str) and ci.TASK_RE.fullmatch(d["task"]) else None
        usd, split = pricing(d)
        outcome = d["outcome"] if d.get("outcome") in xt_flow.COST_OUTCOMES else "unrecorded"
        at = run_at(ev)
        out.append(
            Item(
                cid,
                _text(d.get("role"), "unknown"),
                _text(d.get("scope"), "unknown"),
                _text(d.get("model"), "unknown"),
                _text(d.get("run"), cid),
                _tokens(d.get("tokens")),
                usd,
                split,
                task,
                "task" if task else "no_task",
                ev["slice"],
                outcome,
                at,
                task,
                ledger_prov(d, task),
            )
        )
    return out


def _tx_why(g: ci.Group, tasks: dict[str, TaskInfo]) -> str:
    if g.prov in ci.PROVENANCES:
        return "not_ingested" if g.task in tasks else "not_in_plan"
    if g.run.scope == "main":
        return "main"
    return "ambiguous" if len(g.run.tasks) > 1 else "no_task"


def spreads(scan: ci.Scan, grouped: list[ci.Group], prices: ci.Prices, windows: list[ci.Window]) -> dict[str, Spread]:
    """`cost_id` → thời điểm và trọng số từng `message.id` (USD ước tính; không định giá được thì token; mọi trọng số 0
    thì bằng nhau) để chia khoản kéo dài nhiều ngày (phiên chính) vào đúng cửa sổ (T-5509). Cùng khoá nhóm `ci.groups`."""
    by_key = {(id(g.run), g.model, g.band, g.prov, g.task): g for g in grouped}
    cover = ci.covering((m.first for m in scan.msgs.values() if m.first is not None and not m.run.tasks), windows)
    acc: dict[str, list[tuple[datetime.datetime | None, float]]] = {}
    for msg in scan.msgs.values():
        g = by_key[(id(msg.run), msg.model, ci.band_of(msg, prices), *ci.attribute(msg, cover))]
        row, tokens = ci.priced(g, prices), msg.tokens or {}
        weight = sum(n * row[k] for k, n in tokens.items()) / 1_000_000 if row else float(sum(tokens.values()))
        acc.setdefault(g.cost_id, []).append((msg.first, weight))
    return {cid: tuple(xs) if any(w for _, w in xs) else tuple((at, 1.0) for at, _ in xs) for cid, xs in acc.items()}


def transcript_items(
    root: Path, prices: ci.Prices, tasks: dict[str, TaskInfo], known: dict[str, Item], windows: list[ci.Window]
) -> tuple[list[Item], Doc, dict[str, datetime.datetime], dict[str, Spread]]:
    """Khoản chi chỉ có ở transcript (đọc bằng `xt_cost_ingest`, cùng cách gán §2.10): phiên chính, lần chạy chưa gán,
    chưa nhập. Khoản đã có trong sổ không lấy lại; token của chúng so với sổ để đối chiếu, thời điểm chạy của chúng
    (đầu transcript) trả riêng cho sự kiện sổ thiếu `run_ts` (sổ chỉ thêm, không ghi bù — §2.10)."""
    scan = ci.scan_root(root, 0.0, 0.0)
    out, matched, matched_tx, matched_ledger = [], 0, 0, 0
    stamps: dict[str, datetime.datetime] = {}
    grouped = ci.groups(scan, prices, windows)
    spread = spreads(scan, grouped, prices, windows)
    for g in sorted(grouped, key=lambda g: g.cost_id):
        if g.cost_id in known:
            matched += 1
            matched_tx += sum(g.tokens.values())
            matched_ledger += known[g.cost_id].total
            if g.first is not None:
                stamps[g.cost_id] = g.first
            continue
        usd, split = pricing(ci.event_data(g, prices, None, None))
        why = _tx_why(g, tasks)
        cand = g.task if why == "not_ingested" else None
        item = Item(g.cost_id, g.run.role, g.run.scope, g.model, g.run.code, dict(g.tokens), usd, split, None, why)
        out.append(replace(item, at=g.first, cand=cand, prov=g.prov, spread=spread[g.cost_id]))
    stats = {
        "runs": len(scan.runs),
        "messages": len(scan.msgs),
        "usage_missing": sum(m.tokens is None for m in scan.msgs.values()),
        "bad_lines": scan.bad_lines,
        "oversized_lines": scan.oversized_lines,
        "unreadable_files": scan.unreadable_files,
        "matched_cost_ids": matched,
        "matched_transcript_tokens": matched_tx,
        "matched_ledger_tokens": matched_ledger,
    }
    return out, stats, stamps, spread


def task_index(base: Path) -> dict[str, TaskInfo]:
    """Ưu tiên như xt_cost_ingest, sau đó tra PLAN lưu trữ riêng cho báo cáo lịch sử."""
    state = xt.read_state(base) or {}
    first = [base / state["plan"]] if isinstance(state.get("plan"), str) and state["plan"] else []
    out: dict[str, TaskInfo] = {}
    current = base / "docs" / "autopilot"
    archive = base / "docs" / "archive" / "autopilot"
    for plan in [*first, *sorted(current.glob("PLAN-*.md")), *sorted(archive.glob("PLAN-*.md"))]:
        try:
            parsed = xt.parse_plan(plan)
        except (OSError, ValueError):
            continue
        for t in parsed:
            out.setdefault(t["id"], TaskInfo(plan.stem, t["state"] == "x", str(t["tier"])))
    return out


def history(base: Path) -> History:
    h = History()
    rows = [(xt._deploy_utc(r.get("finished")) or UTC_FLOOR, i, r) for i, r in enumerate(xt.read_runs(base))]
    for when, _, r in sorted(rows, key=lambda x: (x[0], x[1])):
        t, ok = r["task"], r["exit_code"] == 0
        h.rows[t] += 1
        if ok:
            h.first_green.setdefault(t, when)
        elif t in h.first_green:
            h.rework[t] += 1
        h.red_non_deep[t] += not ok and r.get("executor") != DEEP
    return h


def merged_prs(events: list[Doc]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for ev in events:
        if ev["kind"] == "merged":
            out.setdefault(ev["slice"], set()).add(ev["ref"])
    return out


def _sum_usd(items: Iterable[Item]) -> tuple[float, int, int]:
    """(tổng phần định giá được, số khoản định giá, số khoản chưa định giá)."""
    total, priced, unpriced = 0.0, 0, 0
    for i in items:
        if i.usd is None:
            unpriced += 1
        else:
            total, priced = total + i.usd, priced + 1
    return total, priced, unpriced


def _ratio(num: float, den: float) -> float | None:
    return round(num / den, 4) if den else None


def _q(values: list[float], q: float) -> float | None:
    """Phân vị hạng gần nhất (nearest-rank); rỗng → None."""
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[max(1, math.ceil(q * len(ordered))) - 1], 4)


def add_usd(out: Out, name: str, items: list[Item], *, den: int | None = None, total: bool = False) -> float:
    usd, priced, unpriced = _sum_usd(items)
    n = len(items) if den is None else den
    value = round(usd, 4) if priced or not items else None  # nhóm rỗng của một tập đã biết là 0 thật, không phải thiếu
    out.add(name, value, n, "USD", total=total, reason=NO_PRICE, unpriced=unpriced)
    return usd


def add_dist(out: Out, name: str, values: list[float], unit: str, *, total: bool = False) -> None:
    n = len(values)
    out.add(f"{name}.p50", _q(values, 0.5), n, unit, total=total)
    p90 = _q(values, 0.9) if n >= P90_MIN else None
    out.add(f"{name}.p90", p90, n, unit, total=total, reason=f"dưới {P90_MIN} mẫu")


@dataclass
class RunAgg:
    role: str
    tokens: int = 0
    usd: float | None = 0.0


def runs_of(items: Iterable[Item]) -> dict[str, RunAgg]:
    """Gộp khoản chi theo lần chạy; một khoản chưa định giá → USD của lần chạy chưa định giá."""
    out: dict[str, RunAgg] = {}
    for i in items:
        r = out.setdefault(i.run, RunAgg(i.role))
        r.tokens += i.total
        r.usd = None if r.usd is None or i.usd is None else r.usd + i.usd
    return out


def roles_of(items: list[Item]) -> list[str]:
    extra = sorted({i.role for i in items} - set(ROLES))
    return [*ROLES, *extra]


def role_metrics(out: Out, items: list[Item], roles: list[str]) -> None:
    runs = runs_of(items)
    for role in roles:
        its = [i for i in items if i.role == role]
        rr = [r for r in runs.values() if r.role == role]
        add_usd(out, f"role.{role}.usd", its, total=True)
        out.add(f"role.{role}.tokens", sum(i.total for i in its), len(its), "token", total=True)
        out.add(f"role.{role}.runs", len(rr), len(runs), "lần chạy", total=True)
        add_dist(out, f"role.{role}.run_usd", [r.usd for r in rr if r.usd is not None], "USD", total=True)
        add_dist(out, f"role.{role}.run_tokens", [float(r.tokens) for r in rr], "token", total=True)


def model_metrics(out: Out, items: list[Item], models: list[str]) -> None:
    for model in models:
        its = [i for i in items if i.model == model]
        add_usd(out, f"model.{model}.usd", its, total=True)
        out.add(f"model.{model}.tokens", sum(i.total for i in its), len(its), "token", total=True)


def layer_metrics(out: Out, items: list[Item]) -> None:
    split = [i.layer_usd for i in items if i.layer_usd is not None]
    for k in LAYERS:
        have = [i.tokens[k] for i in items if k in i.tokens]
        out.add(f"layer.{k}.tokens", sum(have), len(have), "token", total=True)
        out.add(f"layer.{k}.usd", round(sum(s[k] for s in split), 4) if split else None, len(split), "USD", total=True)
    den = [i for i in items if all(k in i.tokens for k in ("in", "cr", "cw5", "cw1h"))]
    inp = sum(i.tokens[k] for i in den for k in ("in", "cr", "cw5", "cw1h"))
    hit = _ratio(sum(i.tokens["cr"] for i in den), inp)
    out.add("layer.cache_hit_rate", hit, len(den), "tỉ lệ", total=True, reason="tổng token vào 0")


def coverage_metrics(out: Out, items: list[Item]) -> None:
    att = [i for i in items if i.why == "task"]
    a_usd = _sum_usd(att)[0]
    t_usd, priced, unpriced = _sum_usd(items)
    missing = _sum_usd(i for i in items if i.why != "task")[0]
    # Đếm độc lập hai phía sau khi đã loại trùng cost_id. Không cộng khoản thiếu giá như USD bằng 0.
    for key, amount in (("assigned", a_usd), ("unassigned", missing), ("total", t_usd)):
        out.add(f"balance.{key}", amount if priced else None, priced, "USD", total=True, zero=NO_PRICE)
    out.add("balance.unpriced", unpriced, len(items), "khoản", total=True)
    out.add(
        "coverage.usd_attributed_share",
        _ratio(a_usd, t_usd),
        len(items),
        "tỉ lệ",
        total=True,
        reason=NO_PRICE,
        numerator_usd=round(a_usd, 4),
        denominator_usd=round(t_usd, 4),
    )
    a_tok, t_tok = sum(i.total for i in att), sum(i.total for i in items)
    out.add(
        "coverage.tokens_attributed_share", _ratio(a_tok, t_tok), len(items), "tỉ lệ", total=True, reason="tổng token 0"
    )
    a_runs, t_runs = len(runs_of(att)), len(runs_of(items))
    out.add("coverage.runs_attributed_share", _ratio(a_runs, t_runs), t_runs, "tỉ lệ", total=True)


def layer_items(items: Iterable[Item], layer: str) -> list[Item]:
    """Khoản gán được task ở lớp gán cộng dồn `layer` — gồm phần chưa nhập sổ (dự kiến sau `ingest`, §2.10)."""
    allowed = ATTR_LAYERS[layer]
    return [i for i in items if i.cand is not None and i.prov in allowed]


def attribution_metrics(out: Out, items: list[Item]) -> None:
    """Độ phủ (USD, token, lần chạy) theo từng lớp gán và phần mơ hồ (T-5508). Lần chạy tính là gán khi có ít nhất một
    khoản gán được (phiên chính tách theo lượt)."""
    t_usd, t_tok, t_runs = _sum_usd(items)[0], sum(i.total for i in items), len(runs_of(items))
    for layer in ATTR_LAYERS:
        att = layer_items(items, layer)
        a_usd = _sum_usd(att)[0]
        out.add(
            f"coverage.layer.{layer}.usd_share",
            _ratio(a_usd, t_usd),
            len(items),
            "tỉ lệ",
            total=True,
            reason=NO_PRICE,
            numerator_usd=round(a_usd, 4),
            denominator_usd=round(t_usd, 4),
        )
        tok = _ratio(sum(i.total for i in att), t_tok)
        out.add(f"coverage.layer.{layer}.tokens_share", tok, len(items), "tỉ lệ", total=True, reason="tổng token 0")
        out.add(f"coverage.layer.{layer}.runs_share", _ratio(len(runs_of(att)), t_runs), t_runs, "tỉ lệ", total=True)
    _share(out, "coverage.ambiguous", [i for i in items if i.prov == "ambiguous"], items)


def _after_green(task: str, at: datetime.datetime | None, h: History) -> bool:
    green = h.first_green.get(task)
    return green is not None and at is not None and at > green


def layer_kpi_metrics(out: Out, items: list[Item], tasks: dict[str, TaskInfo], h: History) -> None:
    """KPI chi phí / task hoàn thành và chi phí rework theo từng lớp gán: thấy độ nhạy của KPI với cách gán (T-5508)."""
    for layer in ATTR_LAYERS:
        per = completed_items(layer_items(items, layer), tasks, lambda i: i.cand)
        its = [i for xs in per.values() for i in xs]
        usd, priced, unpriced = _sum_usd(its)
        n = len(per)
        name = f"kpi.layer.{layer}"
        value = _ratio(usd, n) if priced else None
        out.add(
            f"{name}.usd_per_completed_task",
            value,
            n,
            "USD",
            total=True,
            reason=NO_PRICE,
            numerator_usd=round(usd, 4),
            unpriced=unpriced,
        )
        done = sum(t.done for t in tasks.values())
        out.add(f"{name}.tasks", n, done, "task", total=True)
        timed = [i for i in its if i.at is not None]
        after = [i for i in timed if _after_green(str(i.cand), i.at, h)]
        rework = round(_sum_usd(after)[0], 4) if timed else None
        untimed = len(its) - len(timed)
        out.add(
            f"{name}.rework_usd",
            rework,
            len(timed),
            "USD",
            total=True,
            zero=NO_TIMED,
            rework_items=len(after),
            untimed=untimed,
        )


def unattributed_metrics(out: Out, items: list[Item]) -> None:
    rest = [i for i in items if i.why != "task"]
    t_usd = _sum_usd(items)[0]
    for why in WHY_LABEL:
        its = [i for i in rest if i.why == why]
        usd = add_usd(out, f"unattributed.{why}.usd", its, den=len(rest), total=True)
        out.add(f"unattributed.{why}.usd_share", _ratio(usd, t_usd), len(items), "tỉ lệ", total=True, reason=NO_PRICE)
        out.add(f"unattributed.{why}.runs", len(runs_of(its)), len(runs_of(rest)), "lần chạy", total=True)


def completed_items(
    items: list[Item], tasks: dict[str, TaskInfo], key: Callable[[Item], str | None] = lambda i: i.task
) -> dict[str, list[Item]]:
    """Task `[x]` → khoản chi đã gán (mọi lần chạy: thử, đỏ, huỷ, retry, review, rework); `key` chọn task của khoản."""
    per: dict[str, list[Item]] = {}
    for i in items:
        task = key(i)
        info = tasks.get(str(task))
        if task and info is not None and info.done:
            per.setdefault(task, []).append(i)
    return dict(sorted(per.items()))


def kpi_metrics(out: Out, per: dict[str, list[Item]], tasks: dict[str, TaskInfo]) -> float:
    """KPI chính: tử số = tổng chi phí (phần định giá) mọi khoản của task hoàn thành; mẫu số = số task hoàn thành có
    chi phí gán được. Task hoàn thành không có chi phí gán báo riêng, không vào mẫu số (tổng cohort của chúng là null)."""
    done = sum(t.done for t in tasks.values())
    its = [i for xs in per.values() for i in xs]
    usd, priced, unpriced = _sum_usd(its)
    n = len(per)
    value = _ratio(usd, n) if priced else None
    out.add(
        "kpi.usd_per_completed_task",
        value,
        n,
        "USD",
        reason=NO_PRICE,
        numerator_usd=round(usd, 4),
        completed_tasks=done,
        unpriced=unpriced,
    )
    tok = sum(i.total for i in its)
    out.add("kpi.tokens_per_completed_task", _ratio(tok, n), n, "token", numerator_tokens=tok)
    out.add("kpi.completed_tasks_without_cost", done - n, done, "task")
    sums = [_sum_usd(xs) for xs in per.values()]
    add_dist(out, "kpi.task_usd", [s[0] for s in sums if s[1]], "USD")
    add_dist(out, "kpi.task_tokens", [float(sum(i.total for i in xs)) for xs in per.values()], "token")
    return usd


def kpi_breakdown(out: Out, per: dict[str, list[Item]], usd: float, prs: dict[str, set[str]]) -> None:
    """Tử số KPI tách theo kết cục lượt và vai; task có nhiều lần chạy thực thi (retry); chi phí / PR đã merge (phụ)."""
    its = [i for xs in per.values() for i in xs]
    for o in (*xt_flow.COST_OUTCOMES, "unrecorded"):
        add_usd(out, f"kpi.outcome.{o}.usd", [i for i in its if i.outcome == o], den=len(its))
    for role in roles_of(its):
        add_usd(out, f"kpi.role.{role}.usd", [i for i in its if i.role == role], den=len(its))
    retry = [t for t, xs in per.items() if len({i.run for i in xs if i.role in EXECUTORS}) > 1]
    out.add("kpi.retry_tasks", len(retry), len(per), "task")
    r_usd = _sum_usd(i for t in retry for i in per[t])[0]
    share = _ratio(r_usd, usd)
    out.add("kpi.retry_usd_share", share, len(its), "tỉ lệ", reason=NO_PRICE, numerator_usd=round(r_usd, 4))
    pr_items = [i for i in its if prs.get(i.slice)]
    n_pr = len({p for i in pr_items for p in prs[i.slice]})
    pr_usd = _sum_usd(pr_items)[0]
    out.add("kpi.usd_per_merged_pr", _ratio(pr_usd, n_pr), n_pr, "USD", numerator_usd=round(pr_usd, 4))


def _is_rework(i: Item, h: History) -> bool:
    return _after_green(str(i.task), i.at, h)


def rework_metrics(out: Out, items: list[Item], tasks: dict[str, TaskInfo], h: History) -> None:
    done = sorted(t for t, info in tasks.items() if info.done and h.rows[t])
    rw = [t for t in done if h.rework[t]]
    out.add("rework.task_rate", _ratio(len(rw), len(done)), len(done), "tỉ lệ", numerator_tasks=len(rw))
    out.add("rework.red_runs", sum(h.rework[t] for t in done), sum(h.rows[t] for t in done), "lượt")
    timed = [i for i in items if i.at is not None and i.task in tasks and tasks[str(i.task)].done]
    after = [i for i in timed if _is_rework(i, h)]
    usd = _sum_usd(after)[0]
    out.add("rework.usd", round(usd, 4) if timed else None, len(timed), "USD", zero=NO_TIMED, rework_items=len(after))


def deep_cause(i: Item, tasks: dict[str, TaskInfo], h: History) -> str:
    info = tasks.get(str(i.task)) if i.task else None
    if info is None:
        return "unknown"
    if info.tier == "deep":
        return "declared"
    return "escalated" if h.red_non_deep[str(i.task)] >= xt.ESCALATE_AFTER else "override"


def deep_metrics(out: Out, items: list[Item], tasks: dict[str, TaskInfo], h: History) -> None:
    deep = [i for i in items if i.role == DEEP]
    n_runs = len(runs_of(deep))
    for cause in CAUSES:
        its = [i for i in deep if deep_cause(i, tasks, h) == cause]
        out.add(f"deep.cause.{cause}.runs", len(runs_of(its)), n_runs, "lần chạy")
        add_usd(out, f"deep.cause.{cause}.usd", its, den=len(deep))


def _share(out: Out, name: str, part: list[Item], base: list[Item]) -> None:
    out.add(
        f"{name}.tokens",
        _ratio(sum(i.total for i in part), sum(i.total for i in base)),
        len(base),
        "tỉ lệ",
        total=True,
        reason="tổng token 0",
    )
    p_usd, b_usd = _sum_usd(part)[0], _sum_usd(base)[0]
    out.add(f"{name}.usd", _ratio(p_usd, b_usd), len(base), "tỉ lệ", total=True, reason=NO_PRICE)
    out.add(f"{name}.runs", _ratio(len(runs_of(part)), len(runs_of(base))), len(runs_of(base)), "tỉ lệ", total=True)


def share_metrics(out: Out, items: list[Item]) -> None:
    """Đối chiếu hai thước đo executor-deep: trên tổng subagent (loại phiên chính) và trên tổng (gồm phiên chính)."""
    sub = [i for i in items if i.scope == "subagent"]
    _share(out, "deep.share_subagent", [i for i in sub if i.role == DEEP], sub)
    _share(out, "deep.share_total", [i for i in items if i.role == DEEP], items)


def _top(groups: dict[str, list[Item]]) -> list[tuple[str, list[Item]]]:
    ranked = sorted(groups.items(), key=lambda kv: (-_sum_usd(kv[1])[0], kv[0]))
    return ranked[:TOP]


def hot_metrics(out: Out, items: list[Item], tasks: dict[str, TaskInfo]) -> dict[str, list[str]]:
    att = [i for i in items if i.why == "task"]
    by_task: dict[str, list[Item]] = {}
    by_plan: dict[str, list[Item]] = {}
    for i in att:
        by_task.setdefault(str(i.task), []).append(i)
        info = tasks.get(str(i.task))
        by_plan.setdefault(info.plan if info else "(không có PLAN)", []).append(i)
    rest: dict[str, list[Item]] = {}
    for i in items:
        if i.why != "task":
            rest.setdefault(f"{i.why}.{i.role}", []).append(i)
    names: dict[str, list[str]] = {}
    for kind, groups, total in (("task", by_task, False), ("plan", by_plan, False), ("unattributed", rest, True)):
        names[kind] = []
        for key, its in _top(groups):
            add_usd(out, f"hot.{kind}.{key}.usd", its, total=total)
            out.add(f"hot.{kind}.{key}.runs", len(runs_of(its)), len(its), "lần chạy", total=total)
            names[kind].append(key)
    return names


def round_metrics(out: Out, per: dict[str, list[Item]], tasks: dict[str, TaskInfo]) -> list[str]:
    """KPI theo PLAN (mỗi PLAN một vòng) để so các vòng: chi phí / task hoàn thành có chi phí của PLAN đó."""
    plans: dict[str, list[Item]] = {}
    for task, xs in per.items():
        plans.setdefault(tasks[task].plan, []).extend(xs)
    for plan, its in sorted(plans.items()):
        n = len({i.task for i in its})
        usd, priced, unpriced = _sum_usd(its)
        out.add(
            f"round.{plan}.usd_per_completed_task",
            _ratio(usd, n) if priced else None,
            n,
            "USD",
            reason=NO_PRICE,
            unpriced=unpriced,
        )
    return sorted(plans)


def reconcile_metrics(out: Out, tx: Doc) -> None:
    led, txt = tx.get("matched_ledger_tokens", 0), tx.get("matched_transcript_tokens", 0)
    out.add(
        "reconcile.ledger_vs_transcript_tokens",
        _ratio(led, txt),
        int(tx.get("matched_cost_ids", 0)),
        "tỉ lệ",
        total=True,
    )
    out.add(
        "host.total_cost_usd",
        None,
        0,
        "USD",
        zero="bộ đọc `xt_cost_ingest` không trích số chi phí host tự khai (CE-01 §2.5)",
    )


# --- KPI theo cửa sổ (T-5509, D-793, SPEC-slice-ledger §2.11) --------------------------------------------------------


@dataclass
class Ticks:
    """Từ `git log --first-parent main -p` trên PLAN: lần đầu mỗi task được đánh `[x]` (thời điểm commit trên `main`, PLAN)
    và lần đầu mỗi PLAN xuất hiện. `ok` = đọc được lịch sử (khác: mọi mẫu số cửa sổ là `chưa đo`)."""

    ok: bool = False
    done: dict[str, tuple[datetime.datetime, str]] = field(default_factory=dict)
    touched: dict[str, datetime.datetime] = field(default_factory=dict)


@dataclass(frozen=True)
class Span:
    """Cửa sổ đóng hai đầu [start, end]."""

    key: str
    start: datetime.datetime
    end: datetime.datetime

    def has(self, when: datetime.datetime) -> bool:
        return self.start <= when <= self.end


GIT_LOG: Final = (
    "git",
    "log",
    "--first-parent",
    MAIN_REF,
    "-p",
    "--unified=0",
    "--no-color",
    "--no-ext-diff",
    "--format=@@C %ct",
    "--",
    *PLAN_SPECS,
)


def _epoch(text: str) -> datetime.datetime | None:
    try:
        seconds = int(text)
        return datetime.datetime.fromtimestamp(seconds, tz=datetime.timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def parse_ticks(text: str) -> Ticks:
    """Chỉ đọc thời điểm commit, tên tệp PLAN (stem) và mã task của dòng thêm ``- [x] `T-NNNN` ``; nội dung khác bỏ.
    Task đánh `[x]` nhiều lần (chuyển PLAN vào lưu trữ, bỏ rồi đánh lại) tính một lần, lấy lần sớm nhất."""
    out, when, stem = Ticks(ok=True), None, ""
    for line in text.splitlines():
        if line.startswith("@@C "):
            when = _epoch(line[4:].strip())
        elif line.startswith("+++ "):
            stem = Path(line[6:]).stem if line.startswith("+++ b/") else ""
            if stem and when is not None:
                out.touched[stem] = min(when, out.touched.get(stem, when))
        elif when is not None and (m := TICK_RE.match(line)):
            prev = out.done.get(m[1])
            if prev is None or when <= prev[0]:
                out.done[m[1]] = (when, stem)
    return out


def read_ticks(base: Path, runner: bl.Runner, ref: str = MAIN_REF) -> Ticks:
    res = runner(tuple(ref if a == MAIN_REF else a for a in GIT_LOG), base)
    return parse_ticks(res.stdout) if res.exit == 0 else Ticks()


def week_spans(lo: datetime.datetime, hi: datetime.datetime) -> list[Span]:
    """Tuần ISO (thứ Hai 00:00 UTC) phủ [lo, hi], nhãn `YYYY-Www`."""
    monday = (lo - datetime.timedelta(days=lo.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    out = []
    while monday <= hi:
        iso = monday.isocalendar()
        out.append(Span(f"{iso.year}-W{iso.week:02d}", monday, monday + WEEK - TICK_US))
        monday += WEEK
    return out


def round_spans(ticks: Ticks) -> list[Span]:
    """Vòng = PLAN: từ commit đầu tiên chạm PLAN trên `main` đến lần hoàn thành muộn nhất của task trong PLAN (task còn
    `[ ]` không kéo dài vòng: PLAN bỏ dở không thành cửa sổ mở mãi). PLAN không có task nào `[x]` không có cửa sổ."""
    ends: dict[str, datetime.datetime] = {}
    for when, plan in ticks.done.values():
        ends[plan] = max(when, ends.get(plan, when))
    out = [Span(plan, start, ends[plan]) for plan, start in ticks.touched.items() if plan in ends]
    return sorted(out, key=lambda s: (s.start, s.key))


def clipped(spans: list[Span], lo: datetime.datetime, hi: datetime.datetime) -> list[Span]:
    """Cắt cửa sổ vào khoảng có dữ liệu chi phí [lo, hi]: ngoài khoảng đó tử số không biết, nên mẫu số cũng không đếm;
    cửa sổ nằm ngoài hẳn bị bỏ."""
    out = []
    for span in spans:
        start, end = max(span.start, lo), min(span.end, hi)
        if start <= end:
            out.append(Span(span.key, start, end))
    return out


def share(i: Item, span: Span | None) -> float:
    """Phần của khoản rơi vào cửa sổ `span` (None = phần không có thời điểm chạy), theo trọng số từng `message.id`;
    khoản không có `spread` (sổ không còn transcript, `loop record`) nằm trọn ở `at`."""
    points = i.spread or ((i.at, 1.0),)
    hit = sum(w for at, w in points if (at is None if span is None else at is not None and span.has(at)))
    return hit / sum(w for _, w in points)


def _part_usd(parts: list[tuple[Item, float]]) -> tuple[float, int, int]:
    """(USD của phần trong cửa sổ, số khoản định giá, số khoản chưa định giá có phần trong cửa sổ)."""
    usd = sum(i.usd * s for i, s in parts if i.usd is not None)
    priced = sum(i.usd is not None for i, _ in parts)
    return usd, priced, len(parts) - priced


def window_metric(out: Out, name: str, span: Span, items: list[Item], ticks: Ticks) -> float | None:
    """Tử số = phần chi phí của mọi khoản (gồm phiên chính, chưa gán) chạy trong cửa sổ; mẫu số = task hoàn thành trong
    cửa sổ."""
    parts = [(i, s) for i in items if (s := share(i, span)) > 0]
    n = sum(span.has(when) for when, _ in ticks.done.values())
    usd, priced, unpriced = _part_usd(parts)
    out.add(
        f"{name}.usd_per_completed_task",
        _ratio(usd, n) if priced else None,
        n,
        "USD",
        total=True,
        reason=NO_WIN_PRICE if parts else NO_WIN_ITEMS,
        zero=NO_DONE if ticks.ok else NO_GIT,
        numerator_usd=round(usd, 4),
        items=len(parts),
        unpriced=unpriced,
        start=span.start.isoformat(),
        end=span.end.isoformat(),
    )
    return _ratio(usd, n) if priced and n else None


def window_metrics(out: Out, items: list[Item], ticks: Ticks) -> Doc:
    """KPI chính theo cửa sổ: toàn bộ, từng tuần (kèm p50, p90 giữa các tuần), từng vòng. Phần không có thời điểm chạy
    báo riêng, không vào tử số."""
    untimed = [(i, part) for i in items if (part := share(i, None)) > 0]
    usd, _, unpriced = _part_usd(untimed)
    out.add("window.untimed.usd", round(usd, 4), len(items), "USD", total=True, unpriced=unpriced)
    out.add("window.untimed.items", len(untimed), len(items), "khoản", total=True)
    times = [at for i in items for at, _ in i.spread or ((i.at, 1.0),) if at is not None]
    if not times:
        out.add("window.all.usd_per_completed_task", None, 0, "USD", total=True, zero=NO_TIMED)
        add_dist(out, "window.week.usd_per_completed_task", [], "USD", total=True)
        return {"weeks": [], "window_rounds": []}
    lo, hi = min(times), max(times)
    window_metric(out, "window.all", Span("all", lo, hi), items, ticks)
    weeks = clipped(week_spans(lo, hi), lo, hi)
    values = [window_metric(out, f"window.week.{s.key}", s, items, ticks) for s in weeks]
    add_dist(out, "window.week.usd_per_completed_task", [v for v in values if v is not None], "USD", total=True)
    rounds = clipped(round_spans(ticks), lo, hi)
    for s in rounds:
        window_metric(out, f"window.round.{s.key}", s, items, ticks)
    return {"weeks": [s.key for s in weeks], "window_rounds": [s.key for s in rounds]}


def context(base: Path, runner: bl.Runner) -> bl.Context:
    return bl.Context(runner(("git", "rev-parse", "HEAD"), base).stdout.strip(), platform.python_version())


def gather(
    base: Path, events: list[Doc], transcripts: Path | None, prices: ci.Prices, tasks: dict[str, TaskInfo]
) -> tuple[list[Item], list[Item], Doc, Doc]:
    """(khoản sổ, khoản chỉ có ở transcript, thống kê transcript, đếm thời điểm chạy). Sự kiện sổ thiếu `run_ts` lấy
    thời điểm từ transcript cùng `cost_id` (chỉ đọc, sổ không ghi bù — SPEC-slice-ledger §2.10)."""
    ledger = [
        replace(i, task=None, why="not_in_plan") if i.task and i.task not in tasks else i for i in ledger_items(events)
    ]
    tx_items: list[Item] = []
    tx: Doc = {}
    found: dict[str, datetime.datetime] = {}
    spread: dict[str, Spread] = {}
    if transcripts is not None:
        windows = ci.task_windows(xt.read_runs(base))
        known = {i.cost_id: i for i in ledger}
        tx_items, tx, found, spread = transcript_items(transcripts, prices, tasks, known, windows)
    own = sum(i.at is not None for i in ledger)
    ledger = [replace(i, at=found.get(i.cost_id)) if i.at is None else i for i in ledger]
    ledger = [replace(i, spread=spread.get(i.cost_id, ())) for i in ledger]
    timed = sum(i.at is not None for i in ledger)
    run_ts = {"own": own, "from_transcript": timed - own, "missing": len(ledger) - timed}
    return ledger, tx_items, tx, run_ts


def build(base: Path, transcripts: Path | None, prices: ci.Prices, runner: bl.Runner = bl.run_cmd) -> Doc:
    """Báo cáo JSON: số đo + chiều để vẽ bảng. Chỉ đọc sổ, runs.jsonl, PLAN và (nếu có) transcript."""
    events, invalid = xt_flow.read_slices(base)
    tasks, h = task_index(base), history(base)
    has_total = transcripts is not None and transcripts.is_dir()
    ledger, tx_items, tx, run_ts = gather(base, events, transcripts if has_total else None, prices, tasks)
    items = sorted([*ledger, *tx_items], key=lambda i: i.cost_id)
    out = Out(context(base, runner), bool(ledger), has_total)
    roles = roles_of(items)
    models = sorted({i.model for i in items})
    ticks = read_ticks(base, runner)
    windows = window_metrics(out, items, ticks)
    per = completed_items(items, tasks)
    kpi_breakdown(out, per, kpi_metrics(out, per, tasks), merged_prs(events))
    rework_metrics(out, items, tasks, h)
    coverage_metrics(out, items)
    attribution_metrics(out, items)
    layer_kpi_metrics(out, items, tasks, h)
    role_metrics(out, items, roles)
    model_metrics(out, items, models)
    layer_metrics(out, items)
    unattributed_metrics(out, items)
    deep_metrics(out, items, tasks, h)
    share_metrics(out, items)
    hot = hot_metrics(out, items, tasks)
    rounds = round_metrics(out, per, tasks)
    reconcile_metrics(out, tx)
    stamps = [e["at"] for e in events if e["kind"] == "cost"]
    return {
        "schema": SCHEMA,
        "task": TASK,
        "as_of": max(stamps) if stamps else None,
        "host": {"nproc": 0, "note": "báo cáo chỉ đọc sổ, không đo máy: nproc 0 = không áp dụng"},
        "prices": {"source": prices.source or None, "as_of": prices.as_of or None},
        "sources": {
            "ledger": {"cost_events": len(ledger), "invalid_lines": invalid, "events": len(events), "run_ts": run_ts},
            "transcript": tx or None,
            "plans": {"tasks": len(tasks), "completed": sum(t.done for t in tasks.values())},
            "runs_jsonl": {"rows": sum(h.rows.values()), "tasks": len(h.rows)},
            "git_main": {"read": ticks.ok, "completed_tasks": len(ticks.done), "plans": len(ticks.touched)},
        },
        "dims": {
            "roles": roles,
            "models": models,
            "rounds": rounds,
            **windows,
            **{f"hot_{k}": v for k, v in hot.items()},
        },
        "metrics": out.metrics,
    }


# --- Vẽ Markdown: mọi số lấy từ khối số đo (cái `check` kiểm), không tính lại ---------------------------------------


def _vn(value: float, digits: int) -> str:
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def fmt(m: Doc | None) -> str:
    if m is None:
        return "—"
    if m["status"] != bl.MEASURED:
        return f"chưa đo ({m.get('reason', '')})"
    v, unit = m["value"], m["unit"]
    text = f"{_vn(100 * v, 1)} %" if unit == "tỉ lệ" else _vn(v, 2 if unit == "USD" else 0)
    return text + (f" (+{m['unpriced']} khoản chưa định giá)" if m.get("unpriced") else "")


def _row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(idx: dict[str, Doc], head: Sequence[str], rows: Iterable[tuple[str, Sequence[str]]]) -> list[str]:
    """Bảng: mỗi dòng = nhãn + các số đo theo tên; cột cuối là mẫu số của số đo đầu."""
    lines = [_row([*head, "Mẫu số"]), _row(["---"] * (len(head) + 1))]
    for label, names in rows:
        first = idx.get(names[0])
        den = str(first["denominator"]) if first else "—"
        lines.append(_row([label, *(fmt(idx.get(n)) for n in names), den]))
    return lines


def _closest(idx: dict[str, Doc], names: Sequence[str], target: float) -> str:
    cands = [(abs(m["value"] - target), n, m["value"]) for n in names if (m := idx[n])["status"] == bl.MEASURED]
    if not cands:
        return f"{_vn(100 * target, 1)} %: chưa đo được thước nào để so"
    gap, name, value = min(cands)
    verb = "tái hiện bởi" if gap <= MATCH_TOL else "không tái hiện; gần nhất là"
    return f"{_vn(100 * target, 1)} %: {verb} `{name}` = {_vn(100 * value, 1)} %"


def header(rep: Doc) -> list[str]:
    m0, src = rep["metrics"][0], rep["sources"]
    tx = src["transcript"]
    tx_line = (
        f"{tx['runs']} lần chạy, {tx['messages']} `message.id`, {tx['usage_missing']} thiếu usage, {tx['bad_lines']} dòng hỏng"
        if tx
        else "không có (mọi số cần tổng là `chưa đo`)"
    )
    return [
        "# Baseline chi phí agent (T-5503, CE-03; KPI theo cửa sổ T-5509)",
        "",
        "> Máy sinh — không sửa tay. Sinh: `python3 scripts/xt_eng/cost_baseline.py generate --project <checkout chính>"
        " --out docs/ops/COST-BASELINE.md`; kiểm: `python3 scripts/xt_eng/cost_baseline.py check docs/ops/COST-BASELINE.md`"
        " (bộ kiểm `check` của `xt_eng/baseline.py`, Gate: `tests.test_cost_baseline`). Nguồn kế hoạch:"
        " [research §5, §9](../../research/2026-12-11-agent-cost-efficiency-plan.md); sổ:"
        " [SPEC-slice-ledger §2.9](../specs/SPEC-slice-ledger.md).",
        "",
        f"- **as_of** (sự kiện `cost` mới nhất của sổ): `{rep['as_of']}` · **SHA** checkout nguồn: `{m0['sha']}` ·"
        f" Python {m0['python']}",
        f"- **Giá**: `estimated` theo bảng niêm yết `{rep['prices']['source']}` (as_of `{rep['prices']['as_of']}`) —"
        " không phải tiền đã trả.",
        f"- **Sổ lát**: {src['ledger']['cost_events']} khoản `cost` (mỗi `cost_id` một lần), {src['ledger']['invalid_lines']}"
        f" dòng hỏng · **PLAN**: {src['plans']['tasks']} task, {src['plans']['completed']} đã `[x]` · **runs.jsonl**:"
        f" {src['runs_jsonl']['rows']} lượt Gate trên {src['runs_jsonl']['tasks']} task.",
        f"- **Lịch sử git `{MAIN_REF}`** (first-parent, PLAN đang dùng và lưu trữ): {_git_line(src['git_main'])}.",
        f"- **Thời điểm chạy của khoản sổ** (T-5508): {_ts_line(src['ledger']['run_ts'])}.",
        f"- **Transcript host** (qua bộ đọc `xt_cost_ingest`, chỉ để có tổng và đối chiếu; ảnh chụp lúc sinh): {tx_line}.",
        "- Quy ước: mỗi số có mẫu số (cột cuối; với tổng là số khoản/lần chạy cộng lại). `chưa đo (lý do)` = giá trị null:"
        " mẫu số 0, thiếu nguồn hay không định giá được — không bao giờ là 0. Phân vị: hạng gần nhất; p90 cần"
        f" ≥ {P90_MIN} mẫu.",
        "",
    ]


def _git_line(git: Doc) -> str:
    if not git["read"]:
        return f"{NO_GIT} — mọi KPI theo cửa sổ là `chưa đo`"
    return f"{git['completed_tasks']} task từng được đánh `[x]` trên {git['plans']} PLAN"


def _cell(m: Doc, key: str, digits: int | None = None) -> str:
    """Trường phụ của số đo (trường bằng 0 không lưu → `—`); `digits` = số; không có → thời điểm cắt đến phút."""
    value = m.get(key)
    if value is None:
        return "—"
    return _vn(value, digits) if digits is not None else f"{str(value)[:16]}Z"


def window_section(idx: dict[str, Doc], dims: Doc) -> list[str]:
    rows = [
        ("toàn bộ dữ liệu", "window.all"),
        *((f"tuần `{w}`", f"window.week.{w}") for w in dims["weeks"]),
        *((f"vòng `{r}`", f"window.round.{r}") for r in dims["window_rounds"]),
    ]
    head = ("Cửa sổ", "từ (UTC)", "đến (UTC)", "USD / task hoàn thành", "tổng USD", "khoản", "task hoàn thành")
    table = [_row(head), _row(["---"] * len(head))]
    for label, key in rows:
        m = idx[f"{key}.usd_per_completed_task"]
        cells = (_cell(m, "start"), _cell(m, "end"), fmt(m), _cell(m, "numerator_usd", 2), _cell(m, "items", 0))
        table.append(_row([label, *cells, str(m["denominator"])]))
    dist = [
        (
            "USD / task theo tuần: p50 · p90",
            ["window.week.usd_per_completed_task.p50", "window.week.usd_per_completed_task.p90"],
        )
    ]
    untimed = [
        ("khoản không có thời điểm chạy (ngoài tử số): USD · số khoản", ["window.untimed.usd", "window.untimed.items"])
    ]
    return [
        "## 1. KPI chính: chi phí trên task hoàn thành theo cửa sổ thời gian (T-5509, D-793)",
        "",
        "Tử số = tổng chi phí **mọi** khoản (gồm phiên chính, lần chạy chưa gán, review, retry, rework) có thời điểm chạy thật"
        " trong cửa sổ. Mẫu số = số task hoàn thành trong cửa sổ: lần đầu task được đánh `[x]` trong PLAN ở một commit trên"
        f" `{MAIN_REF}` (git first-parent, mỗi task một lần), không đọc runs.jsonl. Cửa sổ cắt vào khoảng có dữ liệu chi phí"
        " (khoản sớm nhất → muộn nhất); vòng = PLAN, từ commit đầu chạm PLAN đến lần hoàn thành muộn nhất của task"
        " trong PLAN (các vòng chồng nhau; mỗi cửa sổ tự đủ: mọi chi phí và mọi task trong nó)."
        " Mẫu số 0 → `chưa đo`. **Cửa sổ ngắn nhiễu** (task kéo dài qua nhiều cửa sổ, chi phí và lúc xong rơi vào hai tuần"
        " khác nhau); chỉ so trước và sau trên cửa sổ dài ≥ 2 vòng (SPEC-slice-ledger §2.11).",
        "",
        *table,
        "",
        *_table(idx, ("Số đo", "Giá trị", "Giá trị 2"), [*dist, *untimed]),
        "",
    ]


def _ts_line(run_ts: Doc) -> str:
    return (
        f"{run_ts['own']} có sẵn trong sổ (`loop record` hay `run_ts`), {run_ts['from_transcript']} lấy từ transcript cùng"
        f" `cost_id` (sổ không ghi bù), {run_ts['missing']} thiếu"
    )


def _verdict(m: Doc) -> str:
    """Ngưỡng dùng KPI (SPEC-slice-ledger §2.10) so trên số đo độ phủ USD của lớp."""
    if m["status"] != bl.MEASURED:
        return "chưa đo độ phủ: KPI không dùng để quyết"
    if m["value"] >= COVERAGE_MIN:
        return "đạt ngưỡng: KPI của lớp này dùng được để quyết đổi mặc định"
    return "dưới ngưỡng: KPI là cận dưới, chỉ để báo"


def attribution_section(idx: dict[str, Doc]) -> list[str]:
    cols = ("usd_share", "tokens_share", "runs_share")
    rows = [
        (ATTR_LABEL[k], [*(f"coverage.layer.{k}.{c}" for c in cols), *(f"kpi.layer.{k}.{s}" for s in KPI_COLS)])
        for k in ATTR_LAYERS
    ]
    rows.append(("mơ hồ (`ambiguous`, không chia)", [f"coverage.ambiguous.{s}" for s in ("usd", "tokens", "runs")]))
    head = ("Lớp gán (cộng dồn)", "độ phủ USD", "token", "lần chạy", "USD / task hoàn thành", "task", "USD rework")
    verdicts = [f"- {ATTR_LABEL[k]}: {_verdict(idx[f'coverage.layer.{k}.usd_share'])}." for k in ATTR_LAYERS]
    return [
        "### Độ nhạy theo lớp gán (T-5508, SPEC-slice-ledger §2.10)",
        "",
        "Gồm cả phần gán được nhưng chưa nhập sổ: độ phủ **dự kiến** sau `xt_cost_ingest.py ingest`. Mẫu số độ phủ là tổng"
        " (sổ + transcript); mẫu số KPI là số task `[x]` có chi phí gán được ở lớp đó; rework = khoản có thời điểm chạy sau"
        f" lần xanh đầu của task (runs.jsonl). Ngưỡng dùng KPI để quyết đổi mặc định: độ phủ USD ≥ {_vn(100 * COVERAGE_MIN, 0)} %.",
        "",
        *_table(idx, head, [(label, [*names, "-", "-", "-"][:6]) for label, names in rows]),
        "",
        *verdicts,
        "",
    ]


KPI_COLS: Final = ("usd_per_completed_task", "tasks", "rework_usd")


def kpi_section(idx: dict[str, Doc], roles: list[str]) -> list[str]:
    k = idx["kpi.usd_per_completed_task"]
    lines = [
        "## 2. KPI gán từng task (cận dưới, để phân tách): chi phí trên mỗi task hoàn thành",
        "",
        f"Tử số = tổng chi phí mọi khoản gán được task đã `[x]` (thử, đỏ, huỷ, retry, review, rework): {_vn(k.get('numerator_usd', 0), 2)}"
        f" USD. Mẫu số = số task hoàn thành có chi phí gán được: {k['denominator']} (trên {k.get('completed_tasks', 0)} task `[x]`)."
        " Task hoàn thành không có chi phí gán được không vào mẫu số (tổng cohort của chúng là null, SPEC-slice-ledger §2.5);"
        " chi phí chưa gán báo riêng ở §4, không chia đều; KPI chính §1 gồm cả phần đó.",
        "",
    ]
    rows = [
        ("USD / task hoàn thành", ["kpi.usd_per_completed_task"]),
        ("token / task hoàn thành", ["kpi.tokens_per_completed_task"]),
        ("task `[x]` không có chi phí gán được", ["kpi.completed_tasks_without_cost"]),
        ("USD / task: p50 · p90", ["kpi.task_usd.p50", "kpi.task_usd.p90"]),
        ("token / task: p50 · p90", ["kpi.task_tokens.p50", "kpi.task_tokens.p90"]),
        ("task có ≥ 2 lần chạy thực thi (retry) · phần USD", ["kpi.retry_tasks", "kpi.retry_usd_share"]),
        ("rework: task có lần đỏ sau lần xanh đầu (runs.jsonl)", ["rework.task_rate"]),
        ("rework: lượt đỏ sau khi xong · USD rework", ["rework.red_runs", "rework.usd"]),
        ("USD / PR đã merge (phụ, không thay KPI)", ["kpi.usd_per_merged_pr"]),
    ]
    rows += [(f"tử số theo kết cục `{o}`", [f"kpi.outcome.{o}.usd"]) for o in (*xt_flow.COST_OUTCOMES, "unrecorded")]
    rows += [(f"tử số theo vai `{r}`", [f"kpi.role.{r}.usd"]) for r in roles if f"kpi.role.{r}.usd" in idx]
    return [*lines, *_table(idx, ("Số đo", "Giá trị", "Giá trị 2"), _pad(rows)), ""]


def _pad(rows: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    """Mọi dòng hai cột số đo (thiếu → `—`)."""
    return [(label, [*names, "-"][:2]) for label, names in rows]


def breakdown_section(idx: dict[str, Doc], dims: Doc) -> list[str]:
    roles = [
        (f"`{r}`" + (" (phiên chính)" if r == "main" else ""), [f"role.{r}.{s}" for s in ROLE_COLS])
        for r in dims["roles"]
    ]
    models = [(f"`{m}`", [f"model.{m}.usd", f"model.{m}.tokens"]) for m in dims["models"]]
    layers = [(LAYER_LABEL[k], [f"layer.{k}.usd", f"layer.{k}.tokens"]) for k in LAYERS]
    return [
        "## 3. Chi phí và token theo vai, model, lớp cache",
        "",
        "Độ phủ (phần gán được task / tổng):",
        "",
        *_table(
            idx,
            ("Thước", "Giá trị"),
            [
                ("USD", ["coverage.usd_attributed_share"]),
                ("token", ["coverage.tokens_attributed_share"]),
                ("lần chạy", ["coverage.runs_attributed_share"]),
            ],
        ),
        "",
        "Đối soát sau loại trùng. Tổng USD chỉ gồm các khoản đã có giá.",
        "",
        *_table(
            idx,
            ("Phạm vi", "Gán task (USD)", "Chưa gán (USD)", "Tổng (USD)", "Khoản thiếu giá"),
            [("Đã loại trùng", ["balance.assigned", "balance.unassigned", "balance.total", "balance.unpriced"])],
        ),
        "",
        *_table(idx, ("Vai", "USD", "token", "lần chạy", "USD/lần p50", "p90", "token/lần p50", "p90"), roles),
        "",
        *_table(idx, ("Model", "USD", "token"), models),
        "",
        *_table(idx, ("Lớp", "USD", "token"), [*layers, ("tỉ lệ trúng cache", ["layer.cache_hit_rate", "-"])]),
        "",
    ]


ROLE_COLS: Final = ("usd", "tokens", "runs", "run_usd.p50", "run_usd.p90", "run_tokens.p50", "run_tokens.p90")


def unattributed_section(idx: dict[str, Doc]) -> list[str]:
    rows = [(label, [f"unattributed.{w}.{s}" for s in ("usd", "usd_share", "runs")]) for w, label in WHY_LABEL.items()]
    return [
        "## 4. Chi phí chưa gán (báo riêng, không chia vào KPI gán từng task §2; nằm trong tử số §1)",
        "",
        *_table(idx, ("Nhóm", "USD", "phần tổng USD", "lần chạy"), rows),
        "",
    ]


def deep_section(idx: dict[str, Doc]) -> list[str]:
    rows = [(CAUSE_LABEL[c], [f"deep.cause.{c}.runs", f"deep.cause.{c}.usd"]) for c in CAUSES]
    sub = [f"deep.share_subagent.{s}" for s in ("tokens", "usd", "runs")]
    tot = [f"deep.share_total.{s}" for s in ("tokens", "usd", "runs")]
    return [
        "## 5. Tầng sâu (executor-deep): nguyên nhân và đối chiếu hai thước đo",
        "",
        *_table(idx, ("Nguyên nhân", "lần chạy", "USD"), rows),
        "",
        *_table(
            idx,
            ("Thước đo trên", "theo token", "theo USD ước tính", "theo lần chạy"),
            [("tổng subagent (loại phiên chính)", sub), ("tổng (gồm phiên chính)", tot)],
        ),
        "",
        f"- {_closest(idx, sub + tot, OWNER_SHARE)}.",
        f"- {_closest(idx, sub + tot, CE01_SHARE)}.",
        "- Vì sao khác: thước 59 % lấy mẫu số là usage của subagent (không có phiên chính) và đếm token; token của tầng sâu"
        " phần lớn là đọc cache (giá 0,05× input) nên tỉ lệ theo token cao hơn tỉ lệ theo tiền. Thước 39 % là chi phí ước tính"
        " theo giá niêm yết trên tổng gồm phiên chính (phiên chính ghi cache 1 giờ, giá gấp 1,6 lần ghi 5 phút). Theo lần chạy"
        " tầng sâu chiếm ít vì mỗi lần chạy dài. CE-01 chỉ định giá 4 model (bảng `as_of` 2026-11-24; Fable 5.1, Opus 4.8,"
        " Sonnet 5 là unknown) nên tổng USD của nó nhỏ hơn và tỉ lệ tầng sâu cao hơn; bảng giá hiện hành định giá cả ba."
        " **KPI dùng chi phí ước tính** (§1, §2); các tỉ lệ ở đây chỉ để đối chiếu.",
        "",
    ]


def hot_section(idx: dict[str, Doc], dims: Doc) -> list[str]:
    out = ["## 6. Bản đồ điểm nóng (xếp theo USD, mỗi bảng tối đa " + str(TOP) + " dòng)", ""]
    for kind, title in (("task", "Task (đã gán)"), ("plan", "PLAN (đã gán)"), ("unattributed", "Chưa gán: nhóm.vai")):
        rows = [(f"`{key}`", [f"hot.{kind}.{key}.usd", f"hot.{kind}.{key}.runs"]) for key in dims[f"hot_{kind}"]]
        out += [*_table(idx, (title, "USD", "lần chạy"), rows), ""]
    return out


def rounds_section(idx: dict[str, Doc], dims: Doc) -> list[str]:
    rows = [(f"`{p}`", [f"round.{p}.usd_per_completed_task"]) for p in dims["rounds"]]
    return [
        "## 7. Theo vòng (mỗi PLAN một vòng), gán từng task: USD / task hoàn thành có chi phí",
        "",
        *_table(idx, ("PLAN", "USD / task"), rows),
        "",
    ]


def limits_section(idx: dict[str, Doc]) -> list[str]:
    return [
        "## 8. Đối chiếu nguồn và giới hạn dữ liệu",
        "",
        *_table(
            idx,
            ("Đối chiếu", "Giá trị"),
            [
                ("token sổ / token transcript trên cùng `cost_id`", ["reconcile.ledger_vs_transcript_tokens"]),
                ("chi phí host tự khai", ["host.total_cost_usd"]),
            ],
        ),
        "",
        "- Một chủ, một máy, khoảng sáu tuần; cấu hình đổi giữa chừng (model phiên chính, effort khai báo, bỏ review từng PR"
        " từ D-780) — ảnh chụp lịch sử, không phải baseline có đối chứng (CE-07).",
        "- Tiền thật chưa biết (thuê bao hay API): USD là `estimated` theo bảng giá niêm yết; model ngoài bảng là chưa định giá,"
        " không tính 0. Số host tự khai không dùng làm tiền thật (CE-01 §2.5: không khớp cách tính nào).",
        "- `effort` trên sự kiện là mức thực chạy đọc từ dòng transcript (SPEC-slice-ledger §2.9), không phải khai báo hiện hành.",
        "- KPI gán từng task (§2) chỉ gồm khoản đã nhập sổ; phiên chính và lần chạy không mã được gán thêm theo nhánh/worktree"
        " (`t<ID>` trong tên) rồi cửa sổ runs.jsonl (T-5508) — xem độ nhạy theo lớp ở §2. Cửa sổ runs.jsonl là thời gian chạy"
        " Gate, không phải thời gian làm task, và chỉ có ở task từng `loop record`, nên lớp `window` phủ ít.",
        "- Rework theo chi phí dùng thời điểm lần chạy: `loop record --cost` ghi lúc chạy; sự kiện nhập mang `run_ts` (từ"
        " T-5508), sự kiện nhập trước đó lấy thời điểm từ transcript cùng `cost_id` khi còn. Nguyên nhân chuyển cấp đọc"
        " `runs.jsonl` (lần đỏ không phải tầng sâu, mọi vòng), không đọc mô tả giao việc.",
        "- KPI theo cửa sổ (§1) chỉ thấy transcript của checkout chính còn trên máy (host dọn transcript cũ; phiên mở ở worktree có"
        " thư mục transcript riêng, không đọc ở đây): đầu khoảng dữ liệu là nơi transcript còn, không phải lúc dự án bắt đầu. Task"
        " đánh `[x]` mà không làm (đóng sổ hàng loạt) vẫn vào mẫu số; task huỷ (`[~]`) không vào.",
        "",
    ]


def json_block(rep: Doc) -> str:
    head = {k: v for k, v in rep.items() if k != "metrics"}
    body = json.dumps(head, ensure_ascii=False, sort_keys=True)[:-1]
    rows = ",\n".join(json.dumps(m, ensure_ascii=False, sort_keys=True) for m in rep["metrics"])
    return f'```json\n{body}, "metrics": [\n{rows}\n]}}\n```\n'


def render(rep: Doc) -> str:
    idx = {m["name"]: m for m in rep["metrics"]}
    dims = rep["dims"]
    parts = [
        *header(rep),
        *window_section(idx, dims),
        *kpi_section(idx, dims["roles"]),
        *attribution_section(idx),
        *breakdown_section(idx, dims),
        *unattributed_section(idx),
        *deep_section(idx),
        *hot_section(idx, dims),
        *rounds_section(idx, dims),
        *limits_section(idx),
        "## 9. Khối số đo máy đọc",
        "",
    ]
    return "\n".join(parts) + "\n" + json_block(rep)


# --- Quan sát theo dải ngữ cảnh và dự án sản phẩm (T-5842) -----------------------------------------------------------

OBS_TASK: Final = "T-5842"
OBS_CMD: Final = "python3 scripts/xt_eng/cost_baseline.py observe"
OBS_HEAD: Final = "## 10. Quan sát: USD theo dải ngữ cảnh mỗi tin nhắn, và USD mỗi task ở dự án sản phẩm (T-5842)"
BAND_FLOORS: Final = (0, 50_000, 100_000, 200_000, 300_000, 500_000)  # token prompt của một tin nhắn
BAND_LABELS: Final = ("< 50K", "50K–100K", "100K–200K", "200K–300K", "300K–500K", "≥ 500K")
BAND_COLS: Final = (
    "messages",
    "usd",
    "usd_share",
    "usd_per_message",
    "cache_read_usd_per_message",
    "main_usd_per_message",
    "subagent_usd_per_message",
)
OBS_COLS: Final = (
    "Dải prompt (token)",
    "tin nhắn",
    "chưa định giá",
    "USD",
    "phần USD",
    "USD/tin",
    "đọc cache/tin",
    "USD/tin phiên chính",
    "USD/tin subagent",
)
NO_BAND: Final = "không có tin nhắn nào trong dải"
DRIFT: Final = "mục quan sát lệch khối số đo của nó — chạy lại lệnh `observe`"
KEY_RE: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


@dataclass(frozen=True)
class Source:
    """Một dự án: tên công khai, checkout (đọc lịch sử PLAN) và các thư mục transcript của nó."""

    key: str
    checkout: Path
    roots: tuple[Path, ...]


@dataclass(frozen=True)
class Obs:
    """Một tin nhắn: chỉ số, không nội dung. `prompt` = input + đọc cache + ghi cache; `usd` None = chưa định giá."""

    at: datetime.datetime
    scope: str
    prompt: int
    usd: float | None
    cache_read_usd: float


def band_index(prompt: int) -> int:
    return sum(prompt >= floor for floor in BAND_FLOORS) - 1


def _obs(msg: ci.Msg, at: datetime.datetime, prices: ci.Prices) -> Obs:
    tokens = msg.tokens or {}
    row = ci.priced(ci.Group(msg.run, msg.model, ci.band_of(msg, prices)), prices)
    usd = sum(n * row[k] for k, n in tokens.items()) / 1_000_000 if row else None
    read = tokens["cr"] * row["cr"] / 1_000_000 if row else 0.0
    return Obs(at, msg.run.scope, sum(tokens.values()) - tokens["out"], usd, read)


def read_observations(
    roots: Sequence[Path], prices: ci.Prices, until: datetime.datetime
) -> tuple[list[Obs], dict[str, int]]:
    """Tin nhắn có usage chạy trước `until`; cùng `message.id` ở nhiều thư mục tính một lần. Tin 0 token, không có thời
    điểm bị loại và đếm riêng; tin từ `until` trở đi bỏ hẳn (số còn tăng theo giờ chạy, đếm thì không tái lập được)."""
    dropped = {"empty": 0, "untimed": 0}
    seen: set[str] = set()
    out: list[Obs] = []
    for root in roots:
        for mid, msg in ci.scan_root(root, 0.0, 0.0).msgs.items():
            if mid in seen:
                continue
            seen.add(mid)
            if msg.first is not None and msg.first >= until:
                continue
            if not sum((msg.tokens or {}).values()):
                dropped["empty"] += 1
            elif msg.first is None:
                dropped["untimed"] += 1
            else:
                out.append(_obs(msg, msg.first, prices))
    return out, dropped


def band_metrics(out: Out, name: str, rows: list[Obs], messages: int, total_usd: float) -> None:
    """Số đo của một dải. Mẫu số của USD mỗi tin nhắn = số tin định giá được trong dải."""
    priced = [o for o in rows if o.usd is not None]
    unpriced = len(rows) - len(priced)
    zero = NO_PRICE if rows else NO_BAND
    usd = sum(o.usd or 0.0 for o in priced)
    n = len(priced)

    def add(col: str, value: float | None, den: int, unit: str = "USD", why: str = zero) -> None:
        out.add(f"{name}.{col}", value, den, unit, total=True, zero=why, reason=NO_PRICE, unpriced=unpriced)

    out.add(f"{name}.messages", len(rows), messages, "tin nhắn", total=True)
    add("usd", round(usd, 4), n)
    add("usd_share", _ratio(usd, total_usd), n, "tỉ lệ")
    add("usd_per_message", _ratio(usd, n), n)
    add("cache_read_usd_per_message", _ratio(sum(o.cache_read_usd for o in priced), n), n)
    for scope in ("main", "subagent"):
        part = [o.usd or 0.0 for o in priced if o.scope == scope]
        why = NO_PRICE if any(o.scope == scope for o in rows) else NO_BAND
        add(f"{scope}_usd_per_message", _ratio(sum(part), len(part)), len(part), why=why)


def observe_project(src: Source, prices: ci.Prices, until: datetime.datetime, runner: bl.Runner, ref: str) -> Doc:
    rows, dropped = read_observations(src.roots, prices, until)
    sha = runner(("git", "rev-parse", ref), src.checkout).stdout.strip()
    out = Out(bl.Context(sha, platform.python_version()), True, bool(rows), command=OBS_CMD)
    ticks = read_ticks(src.checkout, runner, ref)
    total = sum(o.usd or 0.0 for o in rows)
    priced = sum(o.usd is not None for o in rows)
    window = Span(src.key, min((o.at for o in rows), default=until), max((o.at for o in rows), default=until))
    done = sum(window.has(when) for when, _ in ticks.done.values())
    out.add(
        f"observe.{src.key}.usd_per_completed_task",
        _ratio(total, done) if priced else None,
        done,
        "USD",
        total=True,
        zero=NO_DONE if ticks.ok else NO_GIT,
        reason=NO_PRICE,
        numerator_usd=round(total, 4),
        unpriced=len(rows) - priced,
        start=window.start.isoformat(),
        end=window.end.isoformat(),
    )
    for i in range(len(BAND_FLOORS)):
        mine = [o for o in rows if band_index(o.prompt) == i]
        band_metrics(out, f"observe.{src.key}.band.{i}", mine, len(rows), total)
    head = {"key": src.key, "messages": len(rows), "folders": sum(r.is_dir() for r in src.roots), "dropped": dropped}
    return {"head": head, "metrics": out.metrics}


def observe(
    sources: Sequence[Source],
    prices: ci.Prices,
    until: datetime.datetime,
    runner: bl.Runner = bl.run_cmd,
    ref: str = MAIN_REF,
) -> Doc:
    parts = [observe_project(s, prices, until, runner, ref) for s in sources]
    return {
        "schema": SCHEMA,
        "task": OBS_TASK,
        "until": until.isoformat(),
        "ref": ref,
        "host": {"nproc": 0, "note": "chỉ đọc transcript, không đo máy: nproc 0 = không áp dụng"},
        "prices": {"source": prices.source or None, "as_of": prices.as_of or None},
        "projects": [p["head"] for p in parts],
        "metrics": [m for p in parts for m in p["metrics"]],
    }


def _obs_cell(m: Doc) -> str:
    """Ô của bảng dải: USD mỗi tin nhắn có ba chữ số lẻ; `chưa đo` là `—` (lý do nằm ở khối số đo)."""
    if m["status"] != bl.MEASURED:
        return "—"
    v = m["value"]
    if m["unit"] == "tỉ lệ":
        return f"{_vn(100 * v, 1)} %"
    return _vn(v, 0 if m["unit"] != "USD" else 3 if m["name"].endswith("_per_message") else 2)


def _band_row(idx: dict[str, Doc], key: str, i: int) -> str:
    cells = [idx[f"observe.{key}.band.{i}.{c}"] for c in BAND_COLS]
    count, rest = cells[0], cells[1:]
    unpriced = _vn(rest[0].get("unpriced", 0), 0)
    return _row([BAND_LABELS[i], _obs_cell(count), unpriced, *map(_obs_cell, rest)])


def _spread_line(idx: dict[str, Doc], key: str) -> str:
    """So dải cao nhất với dải thấp nhất định giá được — mô tả, không quy nguyên nhân."""
    names = [f"observe.{key}.band.{i}.usd_per_message" for i in range(len(BAND_FLOORS))]
    have = [(BAND_LABELS[i], idx[n]["value"]) for i, n in enumerate(names) if idx[n]["status"] == bl.MEASURED]
    if len(have) < 2 or not have[0][1]:
        return "- So dải: không đủ hai dải định giá được."
    (low, a), (high, b) = have[0], have[-1]
    return f"- So dải: USD mỗi tin nhắn ở {high} gấp {_vn(b / a, 1)} lần ở {low}."


def _project_lines(idx: dict[str, Doc], head: Doc) -> list[str]:
    key, drop = head["key"], head["dropped"]
    title = [f"### `{key}`", ""]
    if not head["messages"]:
        return [*title, "Không có transcript trên máy này: không có dữ liệu.", ""]
    task = idx[f"observe.{key}.usd_per_completed_task"]
    return [
        *title,
        f"- USD mỗi task hoàn thành: **{fmt(task)}**; tổng {_cell(task, 'numerator_usd', 2)} USD, {task['denominator']} task,"
        f" cửa sổ {_cell(task, 'start')} đến {_cell(task, 'end')}.",
        _spread_line(idx, key),
        f"- Tin nhắn dùng: {head['messages']}, từ {head['folders']} thư mục transcript; loại: {drop['empty']} không có token, {drop['untimed']} không có thời điểm.",
        "",
        _row(OBS_COLS),
        _row(["---"] * len(OBS_COLS)),
        *(_band_row(idx, key, i) for i in range(len(BAND_LABELS))),
        "",
    ]


def render_observed(rep: Doc) -> str:
    idx = {m["name"]: m for m in rep["metrics"]}
    lines = [
        OBS_HEAD,
        "",
        (
            f"> Máy sinh bằng `{OBS_CMD} --project <tên>=<checkout> --transcripts <tên>=<thư mục> --until <UTC> --ref <nhánh>"
            " --into docs/ops/COST-BASELINE.md`; không sửa tay (`check` đối chiếu bảng với khối số đo)."
        ),
        "",
        (
            "**Đây là quan sát, không phải nhân quả.** Ngữ cảnh dài đi kèm việc khó hơn, model khác và phiên dài hơn, nên không suy ra"
            " được rằng cắt ngữ cảnh sẽ giảm bấy nhiêu tiền. Số giữa các dự án cũng không so được: cỡ task và cách ghi PLAN khác nhau."
        ),
        "",
        (
            f"- Mốc cắt: trước `{rep['until']}`. Lịch sử task đọc ở `{rep['ref']}`. Giá `estimated` theo bảng `as_of`"
            f" `{rep['prices']['as_of']}`, không phải tiền đã trả."
        ),
        (
            "- Dải tính theo prompt của **một** tin nhắn: input không cache, đọc cache và ghi cache. Token ra không tính vào dải nhưng"
            " có trong USD."
        ),
        (
            "- USD mỗi task = tổng USD của mọi tin nhắn trong cửa sổ có dữ liệu, chia cho số task lần đầu đánh `[x]` trong cửa sổ đó,"
            " như §1. Tin nhắn của model ngoài bảng giá đếm là chưa định giá, không tính 0, nên USD là cận dưới."
        ),
        "- Mẫu số của mọi cột USD/tin là số tin nhắn định giá được trong dải. `—` là chưa đo, lý do ghi ở khối số đo.",
        "- Chỉ thấy transcript còn trên máy này; việc làm ở máy khác hay phiên cloud không có mặt.",
        "",
    ]
    for head in rep["projects"]:
        lines += _project_lines(idx, head)
    return "\n".join([*lines, "### Khối số đo máy đọc của mục này", ""]) + "\n" + json_block(rep)


def section_errors(text: str) -> list[str]:
    """Lỗi của mục quan sát trong báo cáo đã lưu: khối số đo sai, hay bảng lệch khối. Không có mục → không lỗi."""
    at = text.find(OBS_HEAD)
    if at < 0:
        return []
    section = text[at:]
    try:
        rep = bl.load_report(section)
    except bl.ReportError as exc:
        return [f"mục quan sát không đọc được: {exc}"]
    errs = bl.validate_report(rep)
    if errs:
        return errs
    try:
        same = render_observed(rep) == section
    except (KeyError, TypeError, IndexError):
        same = False
    return [] if same else [DRIFT]


def check_errors(path: Path) -> list[str]:
    errs = bl.check_report(path)
    return errs or section_errors(path.read_text(encoding="utf-8"))


def splice(text: str, section: str) -> str:
    """Thay mục quan sát (luôn ở cuối tệp) hoặc nối vào cuối."""
    return text.partition(OBS_HEAD)[0].rstrip("\n") + "\n\n" + section


def key_path(raw: str) -> tuple[str, Path]:
    key, _, path = raw.partition("=")
    if not KEY_RE.fullmatch(key) or not path:
        raise argparse.ArgumentTypeError("cần dạng <tên>=<đường dẫn>")
    return key, Path(path)


def cmd_observe(args: argparse.Namespace, prices: ci.Prices, runner: bl.Runner) -> int:
    until = ci.utc(args.until)
    known = {key for key, _ in args.project}
    text = ""
    errs = [] if until else ["--until phải là thời điểm ISO 8601 có múi giờ UTC"]
    errs += [f"--transcripts {key}: không có --project cùng tên" for key, _ in args.transcripts if key not in known]
    if until and not errs:
        sources = [Source(k, base, tuple(p for t, p in args.transcripts if t == k)) for k, base in args.project]
        rep = observe(sources, prices, until, runner, args.ref)
        errs = bl.validate_report(rep)
        text = render_observed(rep)
    if errs:
        for e in errs:
            print(f"LỖI: {e}", file=sys.stderr)
        return 2
    if args.into:
        args.into.write_text(splice(args.into.read_text(encoding="utf-8"), text), encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def main(argv: Sequence[str] | None = None, runner: bl.Runner = bl.run_cmd) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.cost_baseline", description="Baseline chi phí agent (T-5503).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="đọc sổ lát (+ transcript) và in báo cáo Markdown")
    g.add_argument("--project", type=Path, default=Path.cwd(), help="checkout có `.autopilot/` và PLAN")
    g.add_argument("--transcripts", type=Path, help="thư mục transcript host (mặc định suy từ --project)")
    g.add_argument("--no-transcripts", action="store_true", help="chỉ đọc sổ (mọi số cần tổng là `chưa đo`)")
    g.add_argument("--prices", type=Path, help="bảng giá có khối `prices` (mặc định model-tiers.json)")
    g.add_argument("--out", type=Path, help="tệp đầu ra (mặc định stdout)")
    c = sub.add_parser("check", help="kiểm báo cáo đã lưu bằng bộ kiểm của baseline.py")
    c.add_argument("report", type=Path)
    o = sub.add_parser("observe", help="USD theo dải ngữ cảnh mỗi tin nhắn và USD mỗi task ở các dự án (T-5842)")
    o.add_argument("--project", type=key_path, action="append", required=True, help="<tên>=<checkout>")
    o.add_argument("--transcripts", type=key_path, action="append", default=[], help="<tên>=<thư mục>, lặp được")
    o.add_argument("--until", required=True, help="chỉ đọc tin nhắn trước thời điểm UTC này (tái lập được)")
    o.add_argument("--ref", default=MAIN_REF, help="nhánh đọc lịch sử PLAN")
    o.add_argument("--prices", type=Path, help="bảng giá có khối `prices` (mặc định model-tiers.json)")
    o.add_argument("--into", type=Path, help="báo cáo cần thay hoặc nối mục này (mặc định stdout)")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        errs = check_errors(args.report)
        for e in errs:
            print(f"LỖI: {e}", file=sys.stderr)
        if errs:
            return 1
        print("OK")
        return 0
    prices = ci.load_prices(args.prices) if args.prices else ci.load_prices()
    if args.cmd == "observe":
        return cmd_observe(args, prices, runner)
    base = args.project.resolve()
    tx = None if args.no_transcripts else args.transcripts or ci.default_transcripts(base)
    text = render(build(base, tx, prices, runner))
    if args.out:
        old = args.out.read_text(encoding="utf-8") if args.out.is_file() else ""
        _, head, observed = old.partition(OBS_HEAD)  # `observe` ghi mục này vào chính tệp đích: sinh lại phải giữ
        args.out.write_text(splice(text, head + observed) if head else text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
