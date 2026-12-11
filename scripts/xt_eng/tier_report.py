"""Báo cáo phân tầng executor (T-5504, CE-04). Chỉ stdlib, chỉ ĐỌC, chế độ BÁO CÁO: không đổi verdict, tầng khai trong
PLAN hay tầng `loop status` trả — chỉ đặt tầng đề xuất cạnh tầng thực tế để thấy bất đồng.

Nguồn (bộ đọc có sẵn, không dựng bộ đo thứ hai): PLAN qua `xt.parse_plan` (tầng khai `exec:`, `files:`, Gate), sổ lát qua
`xt_flow.read_slices` + `cost_baseline.ledger_items` (vai executor đã chạy trên task = tầng thực tế), nguyên nhân tầng sâu
qua `cost_baseline.deep_cause`, kết quả Gate qua `xt.read_runs` (lần `loop record` của phiên chính).

Bộ phân loại tất định theo thuộc tính task, theo thứ tự (lớp = luật khớp đầu tiên; mọi luật khớp ghi vào `aspects`):
thiếu Gate máy → không giao · đường dẫn nhạy cảm (bí mật, xác thực, tiền, mật mã, dữ liệu người dùng) → sâu · đường dẫn
protected (cổng/CI, hook, guard, luật agent, schema) → sâu · đỏ trước ≥ ESCALATE_AFTER lần không phải tầng sâu → sâu ·
spec hở/bất định (từ khoá của hàng tầng sâu ở `orchestration-and-subagents.md`) → sâu · rộng (nhiều tệp hay mô-đun) →
sâu · việc cơ học theo mẫu → cơ học · còn lại → mặc định. Lớp phức tạp hay protected không bao giờ được đề xuất hạ tầng.
Đề xuất đổi mặc định chỉ là chữ trong báo cáo và cần ADR của phiên chính. Không in nội dung hội thoại hay đường dẫn ngoài
repo; tất định: cùng dữ liệu → cùng báo cáo."""

from __future__ import annotations

import argparse
import fnmatch
import json
import math
import re
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt
import xt_flow

from xt_eng import cost_baseline as cb

Doc = dict[str, Any]
TASK: Final = "T-5504"
TIERS: Final = ("none", "mech", "default", "deep")  # thứ tự năng lực; `none` = không giao (phiên chính)
TIER_OF_ROLE: Final = {"executor-mech": "mech", "executor": "default", "executor-deep": "deep"}
CLASSES: Final = (
    "no_gate",
    "sensitive",
    "protected",
    "prior_red",
    "uncertain",
    "no_files",
    "wide",
    "mech",
    "plain",
)
SUGGEST: Final = {
    "no_gate": "none",
    "sensitive": "deep",
    "protected": "deep",
    "prior_red": "deep",
    "uncertain": "deep",
    "no_files": "unknown",
    "wide": "deep",
    "mech": "mech",
    "plain": "default",
}
KEEP_DEEP: Final = frozenset(("sensitive", "protected", "prior_red", "uncertain", "wide"))  # không đề xuất hạ
CLASS_LABEL: Final = {
    "no_gate": "thiếu Gate máy (không giao, LOOP-ORCH-002)",
    "sensitive": "nhạy cảm: bí mật, xác thực, tiền, mật mã, dữ liệu người dùng",
    "protected": "protected: cổng/CI, hook, guard, luật agent, schema",
    "prior_red": f"đỏ trước ≥ {xt.ESCALATE_AFTER} lần (không phải tầng sâu)",
    "uncertain": "spec hở hay bất định (khảo sát, chưa rõ nguyên nhân, hàng đợi…)",
    "no_files": "thiếu `files:` (không xét được đường dẫn)",
    "wide": "rộng: nhiều tệp hay mô-đun",
    "mech": "cơ học theo mẫu",
    "plain": "thường",
}
WIDE_FILES: Final = 8  # ngưỡng tự đặt: ≥ 8 mục `files:` là "xuyên nhiều module"
WIDE_MODULES: Final = 4  # ngưỡng tự đặt: ≥ 4 thư mục mã khác nhau (bỏ tests/ và CHANGELOG.md)
MIN_N: Final = 10  # LOOP-ORCH-020: ≥ 10 task mỗi nhóm trước khi đổi mặc định
TOLERANCE: Final = 0.05  # D-795 / CE §6: xanh lần đầu không giảm quá 5 điểm
Z: Final = 1.96  # Wilson 95 % (AI-EVAL-018)
SENSITIVE_TAGS: Final = frozenset(xt.HARD_RISK_TAGS)
PROTECTED_TAGS: Final = frozenset(("cổng/CI", "schema"))
USER_DATA_RE: Final = re.compile(r"(^|[/_.-])(pii|personal|user_?data|gdpr|consent|privacy)", re.I)
PROTECTED_GLOBS: Final = (*xt.MERGE_GATE_GLOBS, *xt.AGENT_RULE_GLOBS, "*guard*")
UNCERTAIN_WORDS: Final = (
    "khảo sát",
    "spec hở",
    "câu hỏi mở",
    "chưa rõ nguyên nhân",
    "không ổn định",
    "flaky",
    "race",
    "tranh chấp",
    "hàng đợi",
    "phục hồi",
    "retry",
)  # "đồng thời" cũng là liên từ ("và") trong tiếng Việt: không dùng làm từ khoá
MECH_WORDS: Final = ("đổi tên", "sinh lại", "nâng phiên bản", "định dạng", "tệp gương", "dòng mẫu")
NO_DATA: Final = "chưa đủ dữ kiện"
UNKNOWN: Final = "unknown"  # tầng đề xuất khi thiếu `files:`: không so bất đồng


@dataclass(frozen=True)
class Task:
    id: str
    plan: str
    done: bool
    declared: str
    topology: str
    files: tuple[str, ...]
    gate: bool
    text: str


@dataclass(frozen=True)
class Verdict:
    cls: str
    suggest: str
    aspects: tuple[str, ...]
    hits: tuple[str, ...]


@dataclass
class Outcome:
    """Kết quả Gate của task trong `runs.jsonl` (lần `loop record` của phiên chính, theo thời điểm xong)."""

    runs: int = 0
    reds_before_green: int = 0
    rework: int = 0
    green: bool = False

    @property
    def first_pass(self) -> bool:
        return self.green and self.reds_before_green == 0


@dataclass
class Actual:
    """Tầng thực tế: vai executor có khoản chi trên task trong sổ lát."""

    runs: Counter[str] = field(default_factory=Counter)
    cause: str | None = None

    @property
    def tier(self) -> str:
        return max(self.runs, key=TIERS.index)

    @property
    def path(self) -> str:
        return "→".join(sorted(self.runs, key=TIERS.index))


def plan_paths(base: Path) -> list[Path]:
    """Cùng thứ tự với `cost_baseline.task_index`: PLAN của vòng rồi `PLAN-*.md` (task trùng ID lấy lần đầu)."""
    state = xt.read_state(base) or {}
    first = [base / state["plan"]] if isinstance(state.get("plan"), str) and state["plan"] else []
    return [*first, *sorted((base / "docs" / "autopilot").glob("PLAN-*.md"))]


def _head(rest: str) -> str:
    g = xt.GATE_RE.search(rest)
    return rest[: g.start()] if g else rest


def load_tasks(base: Path) -> dict[str, Task]:
    out: dict[str, Task] = {}
    for plan in plan_paths(base):
        try:
            parsed = xt.parse_plan(plan)
        except (OSError, ValueError):
            continue
        for t in parsed:
            files = tuple(str(f) for f in t["files"])
            task = Task(
                t["id"],
                plan.stem,
                t["state"] == "x",
                str(t["tier"]),
                str(t["topology"]),
                files,
                bool(t["gate"]),
                _head(t["rest"]),
            )
            out.setdefault(t["id"], task)
    return out


def _sensitive(t: Task) -> list[str]:
    hits = []
    for p in t.files:
        for tag, rx in xt.RISK_PATH_RES:
            if tag in SENSITIVE_TAGS and rx.search(p) and not (tag == "auth" and xt.AGENT_HARNESS_RE.search(p)):
                hits.append(f"{tag}: {p}")
        if USER_DATA_RE.search(p):
            hits.append(f"dữ liệu người dùng: {p}")
    return hits


def _protected_path(p: str) -> bool:
    name = p.rstrip("/").rsplit("/", 1)[-1]
    if any(fnmatch.fnmatch(p, g) or fnmatch.fnmatch(name, g) for g in PROTECTED_GLOBS):
        return True
    return any(tag in PROTECTED_TAGS and rx.search(p) for tag, rx in xt.RISK_PATH_RES)


def _protected(t: Task) -> list[str]:
    return [f"protected: {p}" for p in t.files if _protected_path(p)]


def _words(t: Task, words: Iterable[str]) -> list[str]:
    low = t.text.lower()
    return [w for w in words if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low)]


def modules(files: Iterable[str]) -> set[str]:
    """Thư mục mã khác nhau: thư mục cha của tệp, hay chính thư mục khi mục kết thúc bằng `/`; bỏ tests/ và CHANGELOG."""
    out = set()
    for f in files:
        if f.startswith("tests/") or f == "CHANGELOG.md":
            continue
        out.add(f.rstrip("/") if f.endswith("/") else f.rpartition("/")[0] or ".")
    return out


def _wide(t: Task) -> list[str]:
    n_mod = len(modules(t.files))
    if len(t.files) >= WIDE_FILES or n_mod >= WIDE_MODULES:
        return [f"{len(t.files)} tệp, {n_mod} mô-đun"]
    return []


def classify(t: Task, reds: int) -> Verdict:
    """Tầng đề xuất theo thuộc tính task (luật khớp đầu tiên quyết lớp); `reds` = lần đỏ không phải tầng sâu."""
    if not t.gate:
        return Verdict("no_gate", "none", ("no_gate",), ("thiếu Gate",))
    checks = (
        ("sensitive", _sensitive(t)),
        ("protected", _protected(t)),
        ("prior_red", [f"đỏ {reds} lần"] if reds >= xt.ESCALATE_AFTER else []),
        ("uncertain", _words(t, UNCERTAIN_WORDS)),
        ("no_files", [] if t.files else ["thiếu files:"]),
        ("wide", _wide(t)),
        ("mech", _words(t, MECH_WORDS)),
    )
    hit = [(cls, hits) for cls, hits in checks if hits]
    if not hit:
        return Verdict("plain", "default", ("plain",), ())
    cls = hit[0][0]
    return Verdict(cls, SUGGEST[cls], tuple(c for c, _ in hit), tuple(hit[0][1][:3]))


def outcomes(base: Path) -> dict[str, Outcome]:
    out: dict[str, Outcome] = {}
    rows = [(xt._deploy_utc(r.get("finished")) or cb.UTC_FLOOR, i, r) for i, r in enumerate(xt.read_runs(base))]
    for _, _, r in sorted(rows, key=lambda x: (x[0], x[1])):
        o = out.setdefault(r["task"], Outcome())
        o.runs += 1
        ok = r["exit_code"] == 0
        if not ok:
            o.rework += o.green
            o.reds_before_green += not o.green
        o.green = o.green or ok
    return out


def actual_tiers(items: Iterable[cb.Item], tasks: dict[str, cb.TaskInfo], h: cb.History) -> dict[str, Actual]:
    """Task → vai executor đã chạy (đếm lần chạy theo tầng) và nguyên nhân tầng sâu (`cost_baseline.deep_cause`)."""
    seen: dict[str, set[tuple[str, str]]] = {}
    out: dict[str, Actual] = {}
    for i in items:
        if i.task is None or i.role not in TIER_OF_ROLE:
            continue
        a = out.setdefault(i.task, Actual())
        key = (i.role, i.run)
        if key not in seen.setdefault(i.task, set()):
            seen[i.task].add(key)
            a.runs[TIER_OF_ROLE[i.role]] += 1
        if i.role == cb.DEEP:
            a.cause = cb.deep_cause(i, tasks, h)
    return out


def deep_causes(items: Iterable[cb.Item], tasks: dict[str, cb.TaskInfo], h: cb.History) -> dict[str, int]:
    """Lần chạy tầng sâu theo nguyên nhân, kể cả `unknown` (không gán được task trong PLAN) — như `deep_metrics`."""
    deep = [i for i in items if i.role == cb.DEEP]
    return {c: len(cb.runs_of([i for i in deep if cb.deep_cause(i, tasks, h) == c])) for c in cb.CAUSES}


def wilson(k: int, n: int) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)


def rate(rows: Sequence[Doc]) -> Doc:
    """Xanh lần đầu trên task có lần `loop record`; task chưa ghi Gate không vào mẫu số."""
    measured = [r for r in rows if r["runs"]]
    k = sum(r["first_pass"] for r in measured)
    n = len(measured)
    return {
        "n": n,
        "first_pass": k,
        "rate": round(k / n, 4) if n else None,
        "wilson95": wilson(k, n),
        "reds": sum(r["reds_before_green"] for r in measured),
        "rework": sum(r["rework"] for r in measured),
    }


def proposal(cls: str, deep: Doc, default: Doc) -> str:
    """Chỉ là chữ: không lớp nào tự đổi tầng. Lớp phức tạp/protected luôn giữ tầng sâu."""
    if cls in KEEP_DEEP:
        return "giữ tầng sâu (không hạ năng lực với việc phức tạp hay protected)"
    if cls == "no_gate":
        return "không giao (thiếu Gate máy)"
    if cls == "no_files":
        return f"{NO_DATA} (thiếu `files:`, không xét được đường dẫn; không đề xuất đổi)"
    if deep["n"] < MIN_N or default["n"] < MIN_N:
        return f"{NO_DATA} (cần ≥ {MIN_N} task có Gate mỗi tầng)"
    if default["rate"] >= deep["rate"] - TOLERANCE:
        return "đề xuất: tầng mặc định cho lớp này — cần ADR của phiên chính"
    return "giữ: tầng mặc định xanh lần đầu thấp hơn quá 5 điểm"


def task_rows(base: Path) -> tuple[list[Doc], dict[str, int], Doc]:
    tasks, info, h = load_tasks(base), cb.task_index(base), cb.history(base)
    events, invalid = xt_flow.read_slices(base)
    items = cb.ledger_items(events)
    act, res = actual_tiers(items, info, h), outcomes(base)
    rows = []
    for tid in sorted(tasks):
        t, a, o = tasks[tid], act.get(tid), res.get(tid, Outcome())
        v = classify(t, h.red_non_deep[tid])
        rows.append(
            {
                "task": tid,
                "plan": t.plan,
                "class": v.cls,
                "aspects": list(v.aspects),
                "hits": list(v.hits),
                "suggested": v.suggest,
                "declared": t.declared,
                "topology": t.topology,
                "actual": a.tier if a else None,
                "actual_path": a.path if a else None,
                "executor_runs": sum(a.runs.values()) if a else 0,
                "cause": a.cause if a else None,
                "runs": o.runs,
                "first_pass": o.first_pass,
                "reds_before_green": o.reds_before_green,
                "rework": o.rework,
            }
        )
    src = {"plans_tasks": len(tasks), "cost_items": len(items), "invalid_lines": invalid, "runs_tasks": len(res)}
    return rows, deep_causes(items, info, h), src


def class_row(cls: str, rows: list[Doc]) -> Doc:
    mine = [r for r in rows if r["class"] == cls]
    ran = [r for r in mine if r["actual"]]
    deep = [r for r in ran if r["actual"] == "deep"]
    default = [r for r in ran if r["actual"] == "default"]
    d_rate, m_rate = rate(deep), rate(default)
    return {
        "class": cls,
        "tasks": len(mine),
        "delegated": len(ran),
        "deep": len(deep),
        "deep_share": round(len(deep) / len(ran), 4) if ran else None,
        "causes": dict(sorted(Counter(str(r["cause"]) for r in deep).items())),
        "deep_outcome": d_rate,
        "default_outcome": m_rate,
        "retried_runs": sum(max(0, r["executor_runs"] - 1) for r in ran),
        "proposal": proposal(cls, d_rate, m_rate),
    }


def disagreements(rows: list[Doc], key: str) -> Doc:
    """Ma trận đề xuất × `key` (tầng thực tế hay tầng khai); `under` = thực tế thấp hơn đề xuất (rủi ro), `over` = cao
    hơn (chi phí). Task lớp `unknown` (thiếu `files:`) không vào cặp, đếm riêng ở `skipped`."""
    known = [r for r in rows if r[key]]
    pairs = [(r["suggested"], r[key]) for r in known if r["suggested"] != UNKNOWN]
    matrix = Counter(f"{s}→{a}" for s, a in pairs)
    under = sum(TIERS.index(a) < TIERS.index(s) for s, a in pairs)
    over = sum(TIERS.index(a) > TIERS.index(s) for s, a in pairs)
    return {
        "skipped": len(known) - len(pairs),
        "pairs": len(pairs),
        "agree": len(pairs) - under - over,
        "under": under,
        "over": over,
        "matrix": dict(sorted(matrix.items())),
    }


def build(base: Path) -> Doc:
    rows, causes, src = task_rows(base)
    declared = [dict(r, declared_tier=r["declared"] if r["topology"] == "parallel" else None) for r in rows]
    return {
        "schema": 1,
        "task": TASK,
        "mode": "report",
        "sources": src,
        "deep_causes_runs": causes,
        "classes": [class_row(c, rows) for c in CLASSES],
        "vs_actual": disagreements(rows, "actual"),
        "vs_declared": disagreements(declared, "declared_tier"),
        "rows": rows,
    }


# --- Vẽ Markdown ------------------------------------------------------------------------------------------------------


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v * 100:.1f} %".replace(".", ",")


def _outcome(o: Doc) -> str:
    if not o["n"]:
        return "— (0)"
    lo, hi = o["wilson95"]
    return (
        f"{o['first_pass']}/{o['n']} = {_pct(o['rate'])} [{_pct(lo)}; {_pct(hi)}]; đỏ {o['reds']}, rework {o['rework']}"
    )


def _row(cells: Iterable[object]) -> str:
    return "| " + " | ".join(str(c) for c in cells) + " |"


def class_table(rep: Doc) -> list[str]:
    head = (
        "Lớp",
        "task",
        "đã giao",
        "tầng sâu",
        "nguyên nhân sâu",
        "xanh lần đầu: sâu",
        "xanh lần đầu: mặc định",
        "lần chạy lại",
        "đề xuất",
    )
    out = [_row(head), _row("---" for _ in head)]
    for c in rep["classes"]:
        causes = ", ".join(f"{k} {v}" for k, v in c["causes"].items()) or "—"
        share = f"{c['deep']} ({_pct(c['deep_share'])})"
        cells = (
            CLASS_LABEL[c["class"]],
            c["tasks"],
            c["delegated"],
            share,
            causes,
            _outcome(c["deep_outcome"]),
            _outcome(c["default_outcome"]),
            c["retried_runs"],
            c["proposal"],
        )
        out.append(_row(cells))
    return out


def _matrix(d: Doc, title: str) -> list[str]:
    cells = ", ".join(f"`{k}` {v}" for k, v in d["matrix"].items()) or "—"
    return [
        f"- {title}: {d['pairs']} cặp, khớp {d['agree']}, thực tế thấp hơn đề xuất {d['under']}, cao hơn {d['over']}"
        f" ({cells}); bỏ {d['skipped']} task thiếu `files:`."
    ]


def disagreement_table(rows: list[Doc], limit: int) -> list[str]:
    bad = [r for r in rows if r["actual"] and r["suggested"] not in (UNKNOWN, r["actual"])]
    head = ("Task", "lớp", "bằng chứng", "đề xuất", "thực tế", "khai PLAN", "nguyên nhân")
    out = [_row(head), _row("---" for _ in head)]
    for r in bad[:limit]:
        cells = (
            f"`{r['task']}`",
            r["class"],
            "; ".join(r["hits"]) or "—",
            r["suggested"],
            r["actual_path"],
            f"{r['topology']}/{r['declared']}",
            r["cause"] or "—",
        )
        out.append(_row(cells))
    if len(bad) > limit:
        out.append(f"\n({len(bad) - limit} dòng bất đồng nữa trong `--json`.)")
    return out


def render(rep: Doc, limit: int) -> str:
    src, causes = rep["sources"], rep["deep_causes_runs"]
    lines = [
        f"# Báo cáo phân tầng executor ({TASK}, chế độ báo cáo — không đổi verdict hay tầng)",
        "",
        f"- Nguồn: {src['plans_tasks']} task PLAN · {src['cost_items']} khoản chi sổ lát ({src['invalid_lines']} dòng hỏng) ·"
        f" {src['runs_tasks']} task có `loop record`.",
        "- Lần chạy tầng sâu theo nguyên nhân: " + ", ".join(f"{k} {v}" for k, v in causes.items()) + ".",
        *_matrix(rep["vs_actual"], "Đề xuất × tầng thực tế (sổ lát)"),
        *_matrix(rep["vs_declared"], "Đề xuất × tầng khai (`exec:` của task `topo: parallel`)"),
        "- Xanh lần đầu = lần `loop record` đầu của phiên chính exit 0 (không thấy lần đỏ bên trong subagent); khoảng Wilson 95 %.",
        "",
        *class_table(rep),
        "",
        "## Bất đồng: tầng đề xuất khác tầng thực tế",
        "",
        *disagreement_table(rep["rows"], limit),
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.tier_report", description="Báo cáo phân tầng executor (T-5504), chỉ đọc.")
    ap.add_argument("--project", type=Path, default=Path.cwd(), help="checkout có `.autopilot/` và PLAN")
    ap.add_argument("--json", action="store_true", help="in JSON đầy đủ (mọi task)")
    ap.add_argument("--rows", type=int, default=40, help="số dòng bất đồng tối đa ở Markdown")
    args = ap.parse_args(argv)
    rep = build(args.project.resolve())
    if args.json:
        sys.stdout.write(json.dumps(rep, ensure_ascii=False, sort_keys=True, indent=1) + "\n")
    else:
        sys.stdout.write(render(rep, max(0, args.rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
