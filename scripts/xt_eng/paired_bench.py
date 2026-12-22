"""Bộ chạy paired benchmark có trần ngân sách (T-5510, CE-07; D-795, D-802). Chỉ stdlib, chỉ dùng trong repo khung.

Lát này chỉ DỰNG bộ chạy: không gọi host, API hay mạng. Chạy thật còn khoá (D-802): cần quyết định mới và manifest chủ duyệt; lệnh `run` không
`--dry-run` kiểm manifest, phê duyệt và trần rồi vẫn từ chối vì đường chạy thật chưa nối.

1. `manifest` ghi TRƯỚC khi chạy (không ghi đè): pilot D-811 gồm 2 task lớp vừa theo bộ phân loại T-5504
   (`tier_report.classify`; D-795 là 8 task chia ba lớp), chỉ task đã `[x]` có Gate máy và có commit đánh `[x]` trên `main`;
   chọn tất định bằng sha256(seed, mã task). Một biến pilot (T-5505 context; T-5504, T-5506, T-5507 cần quyết định mới)
   một cặp A/B mỗi task, một lượt, thứ tự đối cân (AB rồi BA xen kẽ). Dưới 6 cặp thì kết luận luôn là chưa đủ dữ kiện. Giữ: commit phát lại (cha của commit đánh `[x]`), sha256 Gate, harness (SHA checkout), quyền, phiên bản host,
   bảng giá (nguồn, ngày, sha256), chế độ cache.
2. Bộ đếm ngân sách: USD theo bảng giá của repo (`xt_cost_ingest.load_prices` + `xt_flow._cost_usd_exact`),
   cảnh báo 70 % và 90 %, dừng nhận lượt mới tại trần 50 USD, 7 ngày, hay khi một lượt thiếu usage (`unknown`, không ước
   lượng).
3. Report tái lập: số từng lượt, USD/task hoàn thành và Gate xanh lần đầu theo nhánh (khoảng Wilson 95 %), rework, CI
   triage, audit, khoảng bootstrap tất định của tỉ lệ chi phí B/A theo cặp, kết luận theo §6 của kế hoạch CE.

Không in nội dung hội thoại, prompt, tool output, đường dẫn ngoài repo hay ID phiên: kết quả lượt chỉ đọc các trường số đã
định nghĩa. Tất định: cùng manifest và kết quả → cùng report (không đồng hồ trong report)."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt
import xt_cost_ingest as ci
import xt_flow

from xt_eng import baseline as bl
from xt_eng import cost_baseline as cb
from xt_eng import tier_report as tr

Doc = dict[str, Any]
SCHEMA: Final = 1
TASK: Final = "T-5510"
SEED: Final = "T-5510/D-795"
CAP_USD: Final = 50.0  # D-811 (D-795 đặt 150)
DAYS: Final = 7  # D-795
WARN: Final = (0.70, 0.90)
QUOTA: Final = {"mid": 2}  # pilot 2 task lớp vừa (D-811; D-795 là 8 task: 3 cơ học, 3 vừa, 2 sâu)
PILOT_VARIANTS: Final = ("context",)  # D-811: một biến để vừa trần; biến khác cần quyết định mới
MIN_PAIRS: Final = 6  # D-811: dưới 6 cặp không kết luận đạt/không đạt
CLASS_OF: Final = {"mech": "mech", "default": "mid", "deep": "deep"}  # tầng đề xuất T-5504 → lớp cohort
CLASS_LABEL: Final = {"mech": "cơ học", "mid": "vừa", "deep": "sâu"}
VARIANTS: Final = (
    ("tier", "T-5504", "tầng sâu theo bộ phân loại"),
    ("context", "T-5505", "đường context, đọc tệp, tool output"),
    ("progress", "T-5506", "tín hiệu tiến triển"),
    ("tools", "T-5507", "công cụ tất định"),
)
ARMS: Final = ("A", "B")
KINDS: Final = ("task", "rework", "ci_triage", "audit")
CACHE_START: Final = "cold"  # mỗi lượt một repo tạm và phiên mới: cache nguội; lượt ấm báo riêng, không trộn
PERMISSION: Final = "auto"
WALL_TOLERANCE: Final = 0.10  # §6: p90 wall time/task không tăng quá 10 %
BOOT_N: Final = 2000
MASK: Final = (1 << 64) - 1
PASS: Final = "đạt"
FAIL: Final = "không đạt"
NO_DATA: Final = tr.NO_DATA
NOT_RUN: Final = "chưa chạy"
NO_GIT: Final = "không đọc được lịch sử git của `main`"
REAL_RUN: Final = (
    "đường chạy thật chưa nối: D-802 còn khoá chạy thật, cần quyết định mới và manifest chủ duyệt; dùng `--dry-run`"
)
SHA_RE: Final = re.compile(r"[0-9a-f]{40}")
WORKSPACE: Final = (
    "mỗi lượt một repo tạm sinh từ `replay` (cha của commit đánh `[x]`), harness lấy từ `harness_sha`; nhánh B = harness"
    " nguyên, nhánh A = harness hoàn tác commit của biến; không chạy trên checkout chính hay production"
)
GIT_LOG: Final = (
    "git",
    "log",
    "--first-parent",
    cb.MAIN_REF,
    "-p",
    "--unified=0",
    "--no-color",
    "--no-ext-diff",
    "--format=@@C %H",
    "--",
    *cb.PLAN_SPECS,
)
DOC_CMD: Final = "python3 scripts/xt_eng/paired_bench.py"


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canon(doc: object) -> str:
    return json.dumps(doc, ensure_ascii=False, sort_keys=True)


def tick_commits(text: str) -> dict[str, str]:
    """Task → SHA commit first-parent của `main` lần đầu đánh `[x]` (log mới → cũ: lần ghi sau cùng là lần sớm nhất).
    Chỉ đọc SHA và mã task của dòng `[x]` như `cost_baseline.parse_ticks`."""
    out: dict[str, str] = {}
    sha = ""
    for line in text.splitlines():
        if line.startswith("@@C "):
            cand = line[4:].strip()
            sha = cand if SHA_RE.fullmatch(cand) else ""
        elif sha and (m := cb.TICK_RE.match(line)):
            out[m[1]] = sha
    return out


def read_commits(base: Path, runner: bl.Runner) -> dict[str, str] | None:
    res = runner(GIT_LOG, base)
    return tick_commits(res.stdout) if res.exit == 0 else None


def head_sha(base: Path, runner: bl.Runner) -> str | None:
    res = runner(("git", "rev-parse", "HEAD"), base)
    sha = res.stdout.strip()
    return sha if res.exit == 0 and SHA_RE.fullmatch(sha) else None


def gates(base: Path) -> dict[str, str]:
    """Task → lệnh Gate (cùng thứ tự PLAN với `tier_report.load_tasks`); chỉ để băm, không in."""
    out: dict[str, str] = {}
    for plan in tr.plan_paths(base):
        try:
            parsed = xt.parse_plan(plan)
        except (OSError, ValueError):
            continue
        for t in parsed:
            if t["gate"]:
                out.setdefault(t["id"], t["gate"])
    return out


def rank(task: str) -> str:
    return sha256(f"{SEED}:{task}")


def candidates(
    tasks: dict[str, tr.Task], h: cb.History, commits: dict[str, str], gate: dict[str, str]
) -> dict[str, list[Doc]]:
    skip = {t for _, t, _ in VARIANTS} | {TASK}
    out: dict[str, list[Doc]] = {c: [] for c in CLASS_LABEL}
    for tid, t in sorted(tasks.items()):
        cmd, sha = gate.get(tid), commits.get(tid)
        if tid in skip or not (t.done and cmd and sha):
            continue
        v = tr.classify(t, h.red_non_deep[tid])
        cls = CLASS_OF.get(v.suggest)
        if cls is not None:
            row = {"task": tid, "class": cls, "plan": t.plan, "change_sha": sha, "replay": f"{sha}^"}
            out[cls].append(row | {"gate_sha256": sha256(cmd), "aspects": list(v.aspects)})
    return out


def select(cands: dict[str, list[Doc]]) -> tuple[list[Doc], dict[str, int]]:
    cohort: list[Doc] = []
    short: dict[str, int] = {}
    for cls, n in QUOTA.items():
        picked = sorted(cands[cls], key=lambda d: rank(d["task"]))[:n]
        cohort += picked
        if len(picked) < n:
            short[cls] = n - len(picked)
    return cohort, short


def variant_rows(commits: dict[str, str]) -> list[Doc]:
    out = []
    for key, task, label in VARIANTS:
        sha = commits.get(task)
        reason = "" if sha else "chưa có commit đánh `[x]` trên `main`"
        if sha and key not in PILOT_VARIANTS:
            sha, reason = None, "ngoài phạm vi pilot (D-811)"
        out.append({"key": key, "task": task, "label": label, "commit": sha, "available": bool(sha), "reason": reason})
    return out


def schedule(cohort: list[Doc], variants: list[Doc]) -> list[Doc]:
    """Đối cân: cặp thứ k chạy AB khi k chẵn, BA khi k lẻ (đếm xuyên biến); hai lượt của một cặp liền nhau."""
    rows: list[Doc] = []
    k = 0
    for v in (v for v in variants if v["available"]):
        for c in cohort:
            order = ARMS if k % 2 == 0 else ARMS[::-1]
            for slot, arm in enumerate(order, 1):
                run = {"run": f"R-{len(rows) + 1:03d}", "variant": v["key"], "task": c["task"], "class": c["class"]}
                rows.append(run | {"arm": arm, "pair": k + 1, "slot": slot})
            k += 1
    return rows


def prices_doc(prices: ci.Prices) -> Doc:
    return {"source": prices.source, "as_of": prices.as_of, "sha256": sha256(canon(prices.models))}


def file_sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def fixed_problems(
    commits: dict[str, str] | None, harness: str | None, host: str | None, prices: ci.Prices
) -> list[str]:
    checks = (
        (commits is None, NO_GIT),
        (harness is None, "không đọc được SHA của checkout (harness)"),
        (not (host and ci.HOST_RE.fullmatch(host)), "thiếu phiên bản host hợp lệ"),
        (not prices.models, "bảng giá rỗng: không định giá được"),
    )
    return [why for bad, why in checks if bad]


def build_manifest(base: Path, runner: bl.Runner, prices: ci.Prices, host: str | None) -> Doc:
    """Manifest tái lập; `valid` = đủ điều kiện để duyệt. Không có thời điểm sinh: cùng repo → cùng manifest."""
    commits = read_commits(base, runner)
    harness = head_sha(base, runner)
    problems = fixed_problems(commits, harness, host, prices)
    known = commits or {}
    cohort, short = select(candidates(tr.load_tasks(base), cb.history(base), known, gates(base)))
    problems += [f"lớp {CLASS_LABEL[c]} thiếu {n} task" for c, n in short.items()]
    variants = variant_rows(known)
    if not any(v["available"] for v in variants):
        problems.append("không biến nào có trên `main`")
    fixed = {
        "harness_sha": harness,
        "host": host if host and ci.HOST_RE.fullmatch(host) else None,
        "permission_mode": PERMISSION,
        "settings_sha256": file_sha(base / ".claude" / "settings.json"),
        "prices": prices_doc(prices),
        "spec_gate": "SPEC và Gate theo commit `replay` của task (sha256 Gate ghi ở cohort)",
    }
    return {
        "schema": SCHEMA,
        "task": TASK,
        "decision": "D-811",
        "seed": SEED,
        "quota": dict(QUOTA),
        "runs_per_arm": 1,
        "cache_start": CACHE_START,
        "budget": {"cap_usd": CAP_USD, "days": DAYS, "warn": list(WARN)},
        "fixed": fixed,
        "workspace": WORKSPACE,
        "cohort": cohort,
        "variants": variants,
        "schedule": schedule(cohort, variants),
        "valid": not problems,
        "problems": problems,
    }


def manifest_errors(m: Doc | None) -> list[str]:
    """Điều kiện để chạy (kể cả mô phỏng): manifest hợp lệ, trần không vượt D-795, có lịch chạy."""
    if m is None:
        return ["thiếu manifest (ghi bằng lệnh `manifest` trước khi chạy)"]
    raw = m.get("budget")
    budget: Doc = raw if isinstance(raw, dict) else {}
    cap, days = budget.get("cap_usd"), budget.get("days")
    checks = (
        (m.get("schema") != SCHEMA or m.get("task") != TASK, "manifest không đúng schema T-5510"),
        (m.get("valid") is not True, "manifest chưa hợp lệ: " + "; ".join(map(str, m.get("problems") or ["?"]))),
        (not (xt_flow._amount(cap) and 0 < cap <= CAP_USD), f"trần USD vượt {CAP_USD:g} USD hay không hợp lệ (D-811)"),
        (not (isinstance(days, int) and 0 < days <= DAYS), f"thời hạn vượt {DAYS} ngày hay không hợp lệ (D-795)"),
        (not isinstance(m.get("schedule"), list) or not m.get("schedule"), "manifest không có lịch chạy"),
    )
    return [why for bad, why in checks if bad]


def approval_errors(m: Doc, approval: Doc | None) -> list[str]:
    if approval is None:
        return ["thiếu phê duyệt manifest của chủ dự án (D-795)"]
    who = approval.get("approved_by")
    checks = (
        (approval.get("manifest_sha256") != sha256(canon(m)), "phê duyệt không khớp sha256 của manifest"),
        (not (isinstance(who, str) and who.strip()), "phê duyệt thiếu người duyệt"),
        (ci.utc(approval.get("approved_at")) is None, "phê duyệt thiếu thời điểm UTC"),
    )
    return [why for bad, why in checks if bad]


def band_row(model: object, tokens: dict[str, int], prices: ci.Prices, single: bool = False) -> dict[str, float] | None:
    """Dải giá theo prompt của MỘT tin nhắn (như `xt_cost_ingest`). Mục usage có thể gộp nhiều tin nhắn nên prompt vượt
    `long_over` chỉ tính dải long khi mục tự khai `single_message: true`; không khai → None (`unknown`), không đoán (AUD-CODE-098)."""
    item = prices.models.get(model) if isinstance(model, str) else None
    if item is None:
        return None
    over = item.get("long_over")
    prompt = sum(tokens.get(k, 0) for k in ("in", "cr", "cw5", "cw1h"))
    long = isinstance(over, int) and prompt > over
    if long and not single:
        return None
    row = item.get("long" if long else "std")
    return row if isinstance(row, dict) else None


def entry_cost(u: object, prices: ci.Prices) -> Fraction | None:
    """USD của một mục usage; model ngoài bảng, fast mode, khoá token lạ hay thiếu `in`/`out` → None (`unknown`)."""
    if not isinstance(u, dict) or u.get("standard") is False or not isinstance(u.get("tokens"), dict):
        return None
    tokens = cb._tokens(u["tokens"])
    row = band_row(u.get("model"), tokens, prices, u.get("single_message") is True)
    if row is None or len(tokens) != len(u["tokens"]):
        return None
    price = {ci.PRICE_KEYS[k]: v for k, v in row.items()} | {"source": prices.source, "as_of": prices.as_of}
    return xt_flow._cost_usd_exact({"tokens": tokens, "price": price})


def run_cost(result: Doc, prices: ci.Prices) -> tuple[Fraction | None, dict[str, Fraction | None]]:
    """(tổng, theo loại task/rework/ci_triage/audit); thiếu usage hay một mục không định giá được → tổng None."""
    usage = result.get("usage")
    if not isinstance(usage, list) or not usage:
        return None, {}
    by: dict[str, Fraction | None] = {}
    for u in usage:
        kind = str(u["kind"]) if isinstance(u, dict) and u.get("kind") in KINDS else "task"
        usd, prev = entry_cost(u, prices), by.get(kind, Fraction())
        by[kind] = None if usd is None or prev is None else prev + usd
    total = None if any(v is None for v in by.values()) else sum((v for v in by.values() if v is not None), Fraction())
    return total, by


def _bool(v: object) -> bool | None:
    return v if isinstance(v, bool) else None


def _count(v: object) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def _wall(v: object) -> float | None:
    return float(v) if xt_flow._amount(v) else None


def _round(v: float | None) -> float | None:
    return None if v is None else round(v, 4)


def _report_usd(usd: Fraction | None) -> float | None:
    """Làm tròn nửa về số chẵn ở 4 chữ số thập phân, chỉ để hiển thị."""
    return None if usd is None else xt_flow._usd_float(round(usd, 4))


@dataclass
class Ledger:
    """Bộ đếm ngân sách khi chạy: tổng USD đã tính, lượt thiếu usage, mốc cảnh báo, lý do dừng."""

    cap: Fraction
    limit: datetime.timedelta
    spent: Fraction = field(default_factory=Fraction)
    unknown: list[str] = field(default_factory=list)
    after_stop: list[str] = field(default_factory=list)
    warnings: list[Doc] = field(default_factory=list)
    stop: Doc | None = None
    rows: list[Doc] = field(default_factory=list)

    def refuse(self, run: str, when: datetime.datetime, start: datetime.datetime) -> Doc | None:
        """Lý do không nhận lượt mới: thiếu usage trước đó, chạm trần USD, hết hạn."""
        if self.unknown:
            why = f"lượt {self.unknown[0]} thiếu usage hay không định giá được: không đếm được chi phí"
            return {"code": "unknown_usage", "run": run, "reason": why}
        if self.spent >= self.cap:
            return {"code": "cap", "run": run, "reason": f"chạm trần {float(self.cap):g} USD"}
        if when - start >= self.limit:
            return {"code": "expired", "run": run, "reason": f"hết hạn {self.limit.days} ngày"}
        return None

    def add(self, s: Doc, r: Doc, prices: ci.Prices) -> None:
        usd, by = run_cost(r, prices)
        if usd is None:
            self.unknown.append(s["run"])
        else:
            before, self.spent = self.spent, self.spent + usd
            for w in WARN:
                if before < Fraction(str(w)) * self.cap <= self.spent:
                    self.warnings.append({"level": w, "run": s["run"], "spent_usd": _report_usd(self.spent)})
        cache = r.get("cache_start") if r.get("cache_start") in ("cold", "warm") else "unknown"
        self.rows.append(
            s
            | {
                "status": "done",
                "usd": _report_usd(usd),
                "by_kind": {k: _report_usd(v) for k, v in sorted(by.items())},
                "completed": r.get("completed") is True,
                "first_green": _bool(r.get("gate_first_green")),
                "critical": _count(r.get("critical")),
                "wall_s": _wall(r.get("wall_s")),
                "cache_start": cache,
            }
        )


def results_by_run(results: Sequence[Doc]) -> dict[str, Doc]:
    out: dict[str, Doc] = {}
    for r in results:
        if isinstance(r.get("run"), str):
            out.setdefault(r["run"], r)
    return out


def account(m: Doc, results: Sequence[Doc], prices: ci.Prices, now: datetime.datetime) -> Ledger:
    """Đi theo lịch, ghi mọi kết quả đã có. Sau điểm dừng, lượt chưa có kết quả là `not_run`."""
    led = Ledger(Fraction(str(m["budget"]["cap_usd"])), datetime.timedelta(days=m["budget"]["days"]))
    by = results_by_run(results)
    starts = [t for r in by.values() if (t := ci.utc(r.get("started"))) is not None]
    start = min(starts, default=now)
    for s in m["schedule"]:
        r = by.get(s["run"])
        when = (ci.utc(r.get("started")) if r else None) or now
        led.stop = led.stop or led.refuse(s["run"], when, start)
        if r is None:
            led.rows.append(s | {"status": "not_run" if led.stop else "pending"})
        else:
            if led.stop:
                led.after_stop.append(s["run"])
            led.add(s, r, prices)
    return led


def _sum(values: list[float | None]) -> float | None:
    return None if any(v is None for v in values) else sum(v for v in values if v is not None)


def arm_stats(rows: list[Doc]) -> Doc:
    usd = _sum([r["usd"] for r in rows])
    completed = sum(r["completed"] for r in rows)
    greens = [r["first_green"] for r in rows if r["first_green"] is not None]
    k, n = sum(greens), len(greens)
    walls = [r["wall_s"] for r in rows]
    crit = _sum([r["critical"] for r in rows])
    costs = [r["usd"] for r in rows if r["usd"] is not None]
    return {
        "runs": len(rows),
        "completed": completed,
        "usd": _round(usd),
        "usd_per_completed": cb._ratio(usd, completed) if usd is not None else None,
        "p50_usd": cb._q(costs, 0.5),
        "p90_usd": cb._q(costs, 0.9),
        "gate_n": n,
        "first_green": k,
        "first_green_rate": round(k / n, 4) if n else None,
        "wilson95": tr.wilson(k, n),
        "critical": None if crit is None else int(crit),
        "p90_wall_s": None if None in walls else cb._q([w for w in walls if w is not None], 0.9),
        "by_kind": {k: _round(_sum([r["by_kind"].get(k, 0.0) for r in rows])) for k in KINDS},
    }


def _splitmix(seed: int) -> Iterator[int]:
    x = seed
    while True:
        x = (x + 0x9E3779B97F4A7C15) & MASK
        z = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        yield z ^ (z >> 31)


def bootstrap(pairs: list[tuple[float, float]], key: str) -> tuple[float, float] | None:
    """Khoảng bootstrap 95 % (phân vị 2,5 và 97,5) của tỉ lệ tổng USD B/A trên cặp lấy lại có hoàn lại; PRNG splitmix64
    hạt sha256(seed, biến) — cùng dữ liệu → cùng khoảng trên mọi phiên bản Python. Rỗng hay mọi mẫu A = 0 → None."""
    if not pairs:
        return None
    rng, n, ratios = _splitmix(int(sha256(f"{SEED}:{key}")[:16], 16)), len(pairs), []
    for _ in range(BOOT_N):
        idx = [next(rng) % n for _ in range(n)]
        a = sum(pairs[i][0] for i in idx)
        if a > 0:
            ratios.append(sum(pairs[i][1] for i in idx) / a)
    if not ratios:
        return None
    ratios.sort()
    return round(ratios[int(0.025 * len(ratios))], 4), round(ratios[int(0.975 * len(ratios))], 4)


def paired(rows: list[Doc]) -> list[tuple[float, float]]:
    """(USD A, USD B) của task có cả hai nhánh xong và định giá được, theo thứ tự lịch."""
    cost: dict[tuple[str, str], float | None] = {(r["task"], r["arm"]): r["usd"] for r in rows}
    out = []
    for task in dict.fromkeys(r["task"] for r in rows):
        a, b = cost.get((task, "A")), cost.get((task, "B"))
        if a is not None and b is not None:
            out.append((a, b))
    return out


def gaps(a: Doc, b: Doc, n_pairs: int, cohort: int) -> str | None:
    """Lý do `chưa đủ dữ kiện` (theo thứ tự), hay None khi đủ số để so."""
    if cohort < MIN_PAIRS:
        return f"pilot {cohort} cặp < {MIN_PAIRS}: không đủ mẫu để kết luận (D-811)"
    if n_pairs < cohort or a["runs"] < cohort or b["runs"] < cohort:
        return f"mới {n_pairs}/{cohort} cặp đủ hai nhánh"
    if a["usd"] is None or b["usd"] is None:
        return "thiếu usage (`unknown`)"
    if a["usd_per_completed"] is None or b["usd_per_completed"] is None:
        return "mẫu số 0: không task nào hoàn thành ở một nhánh"
    if a["gate_n"] != a["runs"] or b["gate_n"] != b["runs"]:
        return "thiếu kết quả Gate xanh lần đầu"
    if a["critical"] is None or b["critical"] is None:
        return "thiếu số lỗi critical"
    if a["p90_wall_s"] is None or b["p90_wall_s"] is None:
        return "thiếu `wall_s` ở ít nhất một lượt: không kiểm được p90 wall time (AUD-CODE-097)"
    return None


def quality_fail(a: Doc, b: Doc) -> str | None:
    if b["critical"] > a["critical"]:
        return "có lỗi critical mới ở nhánh B"
    if round(a["first_green_rate"] - b["first_green_rate"], 9) > tr.TOLERANCE:
        return "Gate xanh lần đầu giảm quá 5 điểm"
    if b["p90_wall_s"] > a["p90_wall_s"] * (1 + WALL_TOLERANCE):
        return "p90 wall time/task tăng quá 10 %"
    return None


def verdict(v: Doc, a: Doc, b: Doc, n_pairs: int, ratio: tuple[float, float] | None, cohort: int) -> tuple[str, str]:
    """§6: chất lượng trước chi phí. Đạt = chi phí/task giảm, Gate xanh lần đầu không giảm quá 5 điểm, không critical mới,
    p90 wall time không tăng quá 10 %, và khoảng bootstrap B/A nằm dưới 1 (mẫu nhỏ: chưa loại được nhiễu → chưa đủ)."""
    if not v["available"]:
        return NO_DATA, f"biến chưa có ({v['reason']})"
    gap = gaps(a, b, n_pairs, cohort)
    if gap is not None:
        return NO_DATA, gap
    bad = quality_fail(a, b)
    if bad is not None:
        return FAIL, bad
    if b["usd_per_completed"] >= a["usd_per_completed"]:
        return FAIL, "chi phí/task hoàn thành không giảm"
    if ratio is None or ratio[1] >= 1:
        return NO_DATA, "khoảng bootstrap của tỉ lệ chi phí B/A chạm 1: chưa phân biệt được với nhiễu"
    return PASS, "chi phí giảm, chất lượng giữ"


def variant_report(v: Doc, rows: list[Doc], cohort: int) -> Doc:
    mine = [r for r in rows if r["variant"] == v["key"]]
    a, b = (arm_stats([r for r in mine if r["arm"] == arm]) for arm in ARMS)
    pairs = paired(mine)
    ratio = bootstrap(pairs, v["key"])
    result, why = verdict(v, a, b, len(pairs), ratio, cohort)
    head = {k: v[k] for k in ("key", "task", "label", "available")}
    return head | {"A": a, "B": b, "pairs": len(pairs), "ratio_b_a_ci95": ratio, "verdict": result, "why": why}


def build_report(m: Doc, led: Ledger, bad_lines: int = 0) -> Doc:
    after_stop = set(led.after_stop)
    done = [r for r in led.rows if r["status"] == "done" and r["run"] not in after_stop]
    used = [r for r in done if r["cache_start"] == m["cache_start"]]
    cohort = len(m["cohort"])
    statuses = {s: sum(r["status"] == s for r in led.rows) for s in ("done", "pending", "not_run")}
    budget = {
        "cap_usd": float(led.cap),
        "days": led.limit.days,
        "spent_usd": _report_usd(led.spent),
        "spent_complete": not (led.unknown or led.after_stop or bad_lines),
        "unknown_runs": list(led.unknown),
        "after_stop_runs": list(led.after_stop),
        "warnings": list(led.warnings),
        "stop": led.stop,
    }
    variants = [variant_report(v, used, cohort) for v in m["variants"]]
    if bad_lines:
        for variant in variants:
            variant.update(verdict=NO_DATA, why="có dòng kết quả hỏng")
    return {
        "schema": SCHEMA,
        "task": TASK,
        "manifest_sha256": sha256(canon(m)),
        "budget": budget,
        "runs": statuses,
        "excluded_cache": len(done) - len(used),
        "bad_lines": bad_lines,
        "variants": variants,
        "rows": led.rows,
    }


def _usd(v: float | None) -> str:
    return "unknown" if v is None else f"{v:.2f}"


def _rate(s: Doc) -> str:
    if s["first_green_rate"] is None:
        return "chưa đo (mẫu số 0)"
    lo, hi = s["wilson95"]
    return f"{s['first_green']}/{s['gate_n']} = {s['first_green_rate']:.2f} [{lo:.2f}; {hi:.2f}]"


def _per(s: Doc) -> str:
    if s["usd"] is None:
        return "unknown"
    return "chưa đo (mẫu số 0)" if s["usd_per_completed"] is None else f"{s['usd_per_completed']:.2f}"


def arm_line(v: Doc, arm: str) -> str:
    s = v[arm]
    kinds = " / ".join(_usd(s["by_kind"][k]) for k in ("rework", "ci_triage", "audit"))
    cells = (v["key"], arm, s["runs"], s["completed"], _usd(s["usd"]), _per(s), _rate(s), s["critical"], kinds)
    return "| " + " | ".join("unknown" if c is None else str(c) for c in cells) + " |"


def budget_lines(rep: Doc) -> list[str]:
    b, runs = rep["budget"], rep["runs"]
    stop = b["stop"]["reason"] + f" (trước lượt {b['stop']['run']})" if b["stop"] else "chưa dừng"
    warn = ", ".join(f"{w['level']:.0%} ở {w['run']}" for w in b["warnings"]) or "chưa có"
    spent = f"{b['spent_usd']:.2f}"
    if b["unknown_runs"]:
        spent += " (cận dưới vì có lượt `unknown`)"
    if b["after_stop_runs"]:
        spent += f" (có {len(b['after_stop_runs'])} kết quả sau điểm dừng)"
    if rep["bad_lines"]:
        spent += " (cận dưới vì có dòng kết quả hỏng)"
    return [
        f"- Ngân sách: đã tính {spent} / {b['cap_usd']:g} USD, thời hạn {b['days']} ngày · cảnh báo: {warn} · dừng: {stop}",
        f"- Lượt: {runs['done']} xong, {runs['pending']} chờ, {runs['not_run']} không chạy · loại vì cache khác manifest:"
        f" {rep['excluded_cache']} · dòng kết quả hỏng: {rep['bad_lines']}",
        f"- Manifest sha256 `{rep['manifest_sha256']}`",
    ]


def render_report(rep: Doc) -> str:
    lines = [
        *budget_lines(rep),
        "",
        "| Biến | Nhánh | Lượt | Task hoàn thành | USD | USD/task hoàn thành | Xanh lần đầu (Wilson 95 %) | Critical"
        " | Rework / CI triage / audit USD |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for v in rep["variants"]:
        lines += [arm_line(v, "A"), arm_line(v, "B")]
    lines += [
        "",
        "| Biến | Task | Cặp | Khoảng bootstrap 95 % USD B/A | Kết luận | Lý do |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for v in rep["variants"]:
        ci95 = "—" if v["ratio_b_a_ci95"] is None else "[{:.2f}; {:.2f}]".format(*v["ratio_b_a_ci95"])
        lines.append(f"| {v['key']} | `{v['task']}` | {v['pairs']} | {ci95} | **{v['verdict']}** | {v['why']} |")
    return "\n".join(lines) + "\n\n```json\n" + canon(rep) + "\n```\n"


def doc_head() -> list[str]:
    return [
        "# Paired benchmark chi phí (T-5510, CE-07; D-795, D-802)",
        "",
        f"> Máy sinh — không sửa tay. Sinh: `{DOC_CMD} doc --out docs/ops/COST-BENCH.md`; kiểm: `{DOC_CMD} check"
        " docs/ops/COST-BENCH.md`. Mã: `scripts/xt_eng/paired_bench.py`; test: `tests/test_paired_bench.py` (fixture"
        " tổng hợp, không tốn ngân sách).",
        "",
        "## 1. Cách chạy",
        "",
        f"1. `{DOC_CMD} manifest --project <checkout> --host <phiên bản host> --out <tệp>`: ghi manifest **trước** khi chạy,"
        " không ghi đè manifest khác nội dung.",
        '2. Chủ dự án duyệt: tệp JSON `{"manifest_sha256", "approved_by", "approved_at"}` (sha256 của manifest dạng'
        " chuẩn, thời điểm UTC).",
        f"3. `{DOC_CMD} run --manifest <tệp> --results <kết quả.jsonl> --dry-run`: mô phỏng bộ đếm trên kết quả tổng hợp, không"
        " gọi host hay API.",
        f"4. `{DOC_CMD} run --manifest <tệp> --approval <tệp>` (chạy thật): từ chối khi thiếu manifest hợp lệ, thiếu phê duyệt,"
        " vượt trần hay hết hạn; **đường chạy thật chưa nối** (D-802: cần quyết định mới và manifest chủ duyệt).",
        f"5. `{DOC_CMD} report --manifest <tệp> --results <kết quả.jsonl>`: report tái lập (Markdown + khối JSON).",
        "",
        "Kết quả một lượt (JSONL, một dòng một lượt): `run`, `started` (UTC), `cache_start` (`cold`/`warm`), `usage` (danh"
        " sách `{model, kind: task|rework|ci_triage|audit, tokens: {in, cr, cw5, cw1h, out}, single_message?}`; mục có prompt"
        " vượt `long_over` của model chỉ tính dải long khi khai `single_message: true` (một mục = một tin nhắn), nếu không"
        " là `unknown`), `completed`,"
        " `gate_first_green`, `critical`, `wall_s`. Trường khác bị bỏ qua; không ghi nội dung hội thoại, prompt, tool output,"
        " đường dẫn ngoài repo hay ID phiên.",
        "",
        "## 2. Trần và dừng",
        "",
        f"- Trần {CAP_USD:g} USD theo bảng giá `framework/templates/harness/model-tiers.json` (khối `prices`), thời hạn {DAYS}"
        " ngày tính từ lượt bắt đầu sớm nhất; cảnh báo 70 % và 90 %.",
        "- Dừng nhận lượt mới khi: tổng đã tính chạm trần, hết hạn, hay một lượt thiếu usage / không định giá được"
        " (`unknown`, không ước lượng). Lý do dừng ghi trong report; không cấp thêm ngân sách tự động.",
        "",
        "## 3. Ràng buộc",
        "",
        "- Cohort pilot (D-811) 2 task lớp vừa theo bộ phân loại T-5504 (D-795 là 8 task: 3 cơ học, 3 vừa, 2 sâu); chỉ task đã"
        f" `[x]` có Gate máy; chọn tất định bằng sha256(`{SEED}`, mã task). Bỏ task của chính các biến và T-5510.",
        "- Biến pilot: T-5505 đường context, một cặp A/B mỗi task, một lượt, thứ tự đối cân AB/BA xen kẽ, tối đa 4 lượt (~38 USD"
        " ở 9,41 USD/lượt). T-5504 tầng sâu, T-5506 tiến triển, T-5507 công cụ tất định ngoài phạm vi, cần quyết định mới;"
        " biến chưa có trên `main` không có lượt.",
        "- Giữ cố định: commit phát lại, sha256 Gate, harness (SHA checkout), chế độ quyền, phiên bản host, bảng giá (nguồn,"
        f" ngày, sha256). Cache: mọi lượt `{CACHE_START}` (repo tạm, phiên mới); lượt khác chế độ bị loại khỏi so sánh.",
        "- Repo tạm: " + WORKSPACE + ".",
        "- Không thay review độc lập D-781; không tự chạy phát hành thật.",
        "",
        "## 4. Tiêu chí kết luận (§6 kế hoạch CE)",
        "",
        "- **đạt**: USD/task hoàn thành của B thấp hơn A, Gate xanh lần đầu không giảm quá 5 điểm, không lỗi critical mới,"
        " p90 wall time không tăng quá 10 %, và khoảng bootstrap 95 % của tỉ lệ USD B/A (2000 lần lấy lại cặp, PRNG"
        " splitmix64 hạt cố định) nằm dưới 1.",
        "- **không đạt**: vi phạm một điều kiện chất lượng, hay chi phí không giảm.",
        "- **chưa đủ dữ kiện** (kết luận hợp lệ): thiếu cặp, usage `unknown`, mẫu số 0, chưa có kết quả Gate hay khoảng"
        " bootstrap chạm 1, hay cohort dưới 6 cặp (pilot D-811 luôn ở trường hợp này). Xanh lần đầu kèm khoảng Wilson 95 %;"
        " mẫu nhỏ không tuyên bố thắng.",
        "",
        "## 5. Kết quả hiện tại",
        "",
    ]


def render_doc(rep: Doc | None) -> str:
    tail = (
        [
            f"**{NOT_RUN.capitalize()}.** 0 lượt, 0 USD đã tiêu; chạy thật còn khoá, cần quyết định mới và manifest chủ duyệt (D-802)."
        ]
        if rep is None
        else [render_report(rep).rstrip("\n")]
    )
    return "\n".join([*doc_head(), *tail]) + "\n"


def load_json(path: Path | None) -> Doc | None:
    if path is None:
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    return doc if isinstance(doc, dict) else None


def load_results(path: Path | None) -> tuple[list[Doc], int]:
    """Trả các object và số dòng hỏng. Chỉ bỏ tham số mới mặc định rỗng."""
    if path is None:
        return [], 0
    lines = path.read_text(encoding="utf-8").splitlines()
    out, bad = [], 0
    for line in filter(str.strip, lines):
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            row = None
        if isinstance(row, dict):
            out.append(row)
        else:
            bad += 1
    return out, bad


def report_now(results: Sequence[Doc]) -> datetime.datetime:
    """Mốc "bây giờ" của report tái lập: lượt bắt đầu muộn nhất (không đọc đồng hồ)."""
    starts = [t for r in results if (t := ci.utc(r.get("started"))) is not None]
    return max(starts, default=cb.UTC_FLOOR)


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def cmd_manifest(args: argparse.Namespace, runner: bl.Runner) -> int:
    prices = ci.load_prices(args.prices) if args.prices else ci.load_prices()
    text = json.dumps(
        build_manifest(args.project.resolve(), runner, prices, args.host), ensure_ascii=False, indent=1, sort_keys=True
    )
    old = args.out.read_text(encoding="utf-8") if args.out.is_file() else None
    if old is not None and old != text + "\n":
        print("TỪ CHỐI: manifest đã có và khác nội dung — không ghi đè (manifest ghi trước khi chạy)", file=sys.stderr)
        return 1
    args.out.write_text(text + "\n", encoding="utf-8")
    print(f"manifest sha256 {sha256(canon(json.loads(text)))}")
    return 0


def refuse(errs: list[str], code: int = 2) -> int:
    for e in errs:
        print(f"TỪ CHỐI: {e}", file=sys.stderr)
    return code


def pinned_inputs(args: argparse.Namespace) -> tuple[tuple[Doc, ci.Prices, list[Doc], int] | None, list[str]]:
    m = load_json(args.manifest)
    errs = manifest_errors(m)
    if m is None or errs:
        return None, errs
    prices = ci.load_prices(args.prices) if args.prices else ci.load_prices()
    fixed = m.get("fixed")
    if not isinstance(fixed, dict) or prices_doc(prices) != fixed.get("prices"):
        return None, ["bảng giá khác bảng đã ghi trong manifest"]
    try:
        results, bad = load_results(args.results)
    except (OSError, UnicodeError):
        return None, ["không đọc được tệp kết quả"]
    return (m, prices, results, bad), []


def cmd_run(args: argparse.Namespace, now: datetime.datetime) -> int:
    inputs, errs = pinned_inputs(args)
    if inputs is None:
        return refuse(errs)
    m, prices, results, bad = inputs
    led = account(m, results, prices, now)
    if args.dry_run:
        print("MÔ PHỎNG (không gọi host hay API):")
        print("\n".join(budget_lines(build_report(m, led, bad))))
        return 0
    errs = approval_errors(m, load_json(args.approval))
    if bad:
        errs.append(f"có {bad} dòng kết quả hỏng")
    errs += [led.stop["reason"]] if led.stop else []
    return refuse(errs or [REAL_RUN], 2 if errs else 3)


def cmd_report(args: argparse.Namespace) -> int:
    inputs, errs = pinned_inputs(args)
    if inputs is None:
        return refuse(errs)
    m, prices, results, bad = inputs
    rep = build_report(m, account(m, results, prices, report_now(results)), bad)
    sys.stdout.write(render_report(rep))
    return 0


def doc_text(args: argparse.Namespace) -> tuple[str | None, list[str]]:
    """Tài liệu mặc định hoặc báo cáo dùng đúng bảng giá đã ghi trong manifest."""
    if args.manifest is None:
        if args.results is not None:
            return None, ["cần manifest để đọc kết quả"]
        return render_doc(None), []
    inputs, errs = pinned_inputs(args)
    if inputs is None:
        return None, errs
    m, prices, results, bad = inputs
    return render_doc(build_report(m, account(m, results, prices, report_now(results)), bad)), []


def cmd_doc(args: argparse.Namespace) -> int:
    text, errs = doc_text(args)
    if text is None:
        return refuse(errs)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    text, errs = doc_text(args)
    if text is None:
        return refuse(errs, code=1)
    try:
        saved = args.doc.read_text(encoding="utf-8")
    except OSError:
        saved = None
    if saved != text:
        print("LỖI: tài liệu lệch bản máy sinh — chạy lại lệnh `doc`", file=sys.stderr)
        return 1
    print("OK")
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="xt_eng.paired_bench", description="Paired benchmark có trần ngân sách (T-5510).")
    ap.add_argument("--prices", type=Path, help="bảng giá có khối `prices` (mặc định model-tiers.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    mf = sub.add_parser("manifest", help="ghi manifest tái lập trước khi chạy")
    mf.add_argument("--project", type=Path, default=Path.cwd())
    mf.add_argument("--host", help="phiên bản host sẽ dùng (vd. 2.1.0)")
    mf.add_argument("--out", type=Path, required=True)
    rn = sub.add_parser("run", help="đếm ngân sách; `--dry-run` mô phỏng, chạy thật bị từ chối (D-802)")
    rn.add_argument("--manifest", type=Path, required=True)
    rn.add_argument("--approval", type=Path)
    rn.add_argument("--results", type=Path)
    rn.add_argument("--dry-run", action="store_true")
    rp = sub.add_parser("report", help="report tái lập từ manifest và kết quả lượt")
    rp.add_argument("--manifest", type=Path, required=True)
    rp.add_argument("--results", type=Path)
    for name, helptext in (("doc", "sinh docs/ops/COST-BENCH.md"), ("check", "kiểm tài liệu khớp bản máy sinh")):
        p = sub.add_parser(name, help=helptext)
        if name == "check":
            p.add_argument("doc", type=Path)
        else:
            p.add_argument("--out", type=Path)
        p.add_argument("--manifest", type=Path)
        p.add_argument("--results", type=Path)
    return ap


def main(
    argv: Sequence[str] | None = None, runner: bl.Runner = bl.run_cmd, now: datetime.datetime | None = None
) -> int:
    args = parser().parse_args(argv)
    if args.cmd == "manifest":
        return cmd_manifest(args, runner)
    if args.cmd == "run":
        return cmd_run(args, now or utc_now())
    if args.cmd == "report":
        return cmd_report(args)
    return cmd_doc(args) if args.cmd == "doc" else cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
