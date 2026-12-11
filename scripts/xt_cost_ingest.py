"""Nhập usage thật từ transcript của host vào sổ lát (SPEC-slice-ledger §2.9, T-5502).

`report` đọc transcript phiên chính và subagent, gộp theo `message.id`, in tổng hợp; `ingest` ghi mỗi lần chạy agent đã
đóng × model × dải giá thành một sự kiện `cost` qua `xt.slice_append` (luỹ đẳng theo `cost_id`). Chỉ đọc trường số
(usage, model, effort, bản host), tên tool, độ dài kết quả tool và `T-NNNN` trích từ mô tả giao việc; không ghi, không in
nội dung hội thoại, đường dẫn hay ID phiên thô. Đọc theo dòng, không nạp cả tệp. Chỉ stdlib."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `xt`, `xt_slice` cạnh tệp này

import xt
import xt_slice

Doc = dict[str, Any]
LINE_CAP = 8 * 1024 * 1024  # dòng dài hơn bỏ, đếm `oversized_lines`
META_CAP = 1024 * 1024
SOURCE = "xt_cost_ingest"
LAYERS = ("in", "cr", "cw5", "cw1h", "out")
PRICE_KEYS = {
    "in": "usd_per_mtok_in",
    "cw5": "usd_per_mtok_cache_write_5m",
    "cw1h": "usd_per_mtok_cache_write_1h",
    "cr": "usd_per_mtok_cache_read",
    "out": "usd_per_mtok_out",
}
PRICE_ORDER = ("in", "cw5", "cw1h", "cr", "out")  # thứ tự năm số của mỗi dải trong bảng giá
REQUIRED_USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
TASK_RE = re.compile(r"\bT-[0-9]{3,5}\b")
PLAN_TASK_RE = re.compile(r"^\s*- \[.\] `(T-[0-9]+)`")
ROLE_RE = re.compile(r"[a-z][a-z0-9-]{0,40}")
MODEL_RE = re.compile(r"[a-z0-9][a-z0-9.-]{0,63}")
TOOL_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,40}")
HOST_RE = re.compile(r"[0-9]{1,4}(\.[0-9]{1,6}){1,3}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
EFFORTS = frozenset(("low", "medium", "high", "xhigh", "max"))
TABLE = Path(__file__).resolve().parent.parent / "framework" / "templates" / "harness" / "model-tiers.json"


@dataclasses.dataclass
class Run:
    """Một lần chạy agent (tệp phiên chính hoặc tệp subagent). `key` là định danh thô chỉ dùng trong bộ nhớ."""

    key: str
    role: str
    scope: str
    tasks: frozenset[str]
    closed: bool
    tools: Counter[str] = dataclasses.field(default_factory=Counter)
    tool_ids: set[str] = dataclasses.field(default_factory=set)
    result_ids: set[str] = dataclasses.field(default_factory=set)
    tool_chars: int = 0

    @property
    def code(self) -> str:
        return hashlib.sha256(self.key.encode()).hexdigest()[:12]


@dataclasses.dataclass
class Msg:
    """Một `message.id`: lần chạy sở hữu (gặp trước), usage lớn nhất đã chuẩn hoá (None = thiếu)."""

    run: Run
    model: str
    effort: str
    host: str | None
    tokens: dict[str, int] | None
    standard: bool


@dataclasses.dataclass
class Scan:
    runs: list[Run] = dataclasses.field(default_factory=list)
    msgs: dict[str, Msg] = dataclasses.field(default_factory=dict)
    bad_lines: int = 0
    oversized_lines: int = 0
    unreadable_files: int = 0


@dataclasses.dataclass
class Prices:
    source: str = ""
    as_of: str = ""
    models: dict[str, dict[str, Any]] = dataclasses.field(default_factory=dict)


def project_slug(project: Path) -> str:
    """Tên thư mục dữ liệu host của dự án: mọi ký tự không phải chữ-số của đường dẫn tuyệt đối thay bằng `-`."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(project.resolve()))


def default_transcripts(project: Path) -> Path:
    return Path.home() / ".claude" / "projects" / project_slug(project)


def _label(value: object, rx: re.Pattern[str]) -> str:
    if value is None:
        return "unknown"
    return value if isinstance(value, str) and rx.fullmatch(value) else "other"


def _tool(value: object) -> str:
    if isinstance(value, str) and value.startswith("mcp__"):
        return "mcp"
    return _label(value, TOOL_RE)


def _effort(value: object) -> str:
    if value is None:
        return "unknown"
    return value if isinstance(value, str) and value in EFFORTS else "other"


def _host(value: object) -> str | None:
    return value if isinstance(value, str) and HOST_RE.fullmatch(value) else None


def _version(host: str) -> tuple[int, ...]:
    return tuple(int(p) for p in host.split("."))


def iter_lines(path: Path, cap: int = LINE_CAP) -> Iterator[bytes | None]:
    """Từng dòng (bytes) theo luồng; dòng dài hơn `cap` byte trả None và bị bỏ qua từng khúc, không nạp vào bộ nhớ."""
    with path.open("rb") as fh:
        while line := fh.readline(cap + 1):
            if len(line) <= cap:
                yield line
                continue
            while line and not line.endswith(b"\n"):
                line = fh.readline(cap + 1)
            yield None


def read_meta(path: Path) -> Doc:
    try:
        if path.stat().st_size > META_CAP:
            return {}
        doc = json.loads(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        return {}
    return doc if isinstance(doc, dict) else {}


def task_ids(description: object) -> frozenset[str]:
    """Chỉ ID `T-NNNN` của mô tả giao việc; phần chữ còn lại không giữ."""
    return frozenset(TASK_RE.findall(description)) if isinstance(description, str) else frozenset()


def _closed(meta: Doc, path: Path, settle_s: float, now: float) -> bool:
    if meta.get("finished") is True or meta.get("stoppedByUser") is True:
        return True
    try:
        return now - path.stat().st_mtime >= settle_s
    except OSError:
        return False


def discover(root: Path, settle_s: float, now: float) -> list[tuple[Path, Run]]:
    """Tệp phiên chính và subagent theo thứ tự đường dẫn (thứ tự quyết định lần chạy sở hữu `message.id` lặp)."""
    files = [*root.glob("*.jsonl"), *root.glob("*/subagents/**/agent-*.jsonl")]  # gồm agent trong workflow
    out = []
    for path in sorted(files, key=lambda p: p.relative_to(root).as_posix()):
        rel = path.relative_to(root).as_posix()
        if path.parent == root:
            out.append((path, Run(rel, "main", "main", frozenset(), _closed({}, path, settle_s, now))))
            continue
        meta = read_meta(path.with_name(path.name[: -len(".jsonl")] + ".meta.json"))
        role, closed = _label(meta.get("agentType"), ROLE_RE), _closed(meta, path, settle_s, now)
        out.append((path, Run(rel, role, "subagent", task_ids(meta.get("description")), closed)))
    return out


def normalize(usage: object) -> dict[str, int] | None:
    """Usage Anthropic → năm lớp; thiếu trường bắt buộc, kiểu sai hay ghi cache không tách TTL → None (thiếu, không 0)."""
    if not isinstance(usage, dict):
        return None
    if not all(isinstance(usage.get(k), int) and not isinstance(usage.get(k), bool) for k in REQUIRED_USAGE):
        return None
    norm = xt_slice.normalize_usage("anthropic", usage)
    return None if norm is None else {k: int(norm[k]) for k in LAYERS}


def _total(tokens: dict[str, int] | None) -> int:
    return -1 if tokens is None else sum(tokens.values())


def _on_tools(content: object, run: Run) -> None:
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            bid = str(block.get("id"))
            if bid not in run.tool_ids:
                run.tool_ids.add(bid)
                run.tools[_tool(block.get("name"))] += 1


def _on_assistant(rec: Doc, run: Run, scan: Scan) -> None:
    msg = rec.get("message")
    mid = msg.get("id") if isinstance(msg, dict) else None
    if not isinstance(msg, dict) or not isinstance(mid, str):
        scan.bad_lines += 1
        return
    _on_tools(msg.get("content"), run)
    usage = msg.get("usage")
    standard = isinstance(usage, dict) and usage.get("speed") == "standard" and usage.get("inference_geo") == "global"
    tokens = normalize(usage)
    prev = scan.msgs.get(mid)
    if prev is None:
        model = _label(msg.get("model"), MODEL_RE)
        scan.msgs[mid] = Msg(run, model, _effort(rec.get("effort")), _host(rec.get("version")), tokens, standard)
    elif _total(tokens) > _total(prev.tokens):
        prev.tokens, prev.standard = tokens, standard


def _text_len(content: object) -> int:
    if isinstance(content, str):
        return len(content)
    items = content if isinstance(content, list) else []
    return sum(len(b["text"]) for b in items if isinstance(b, dict) and isinstance(b.get("text"), str))


def _on_user(rec: Doc, run: Run) -> None:
    msg = rec.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            tid = str(block.get("tool_use_id"))
            if tid not in run.result_ids:
                run.result_ids.add(tid)
                run.tool_chars += _text_len(block.get("content"))


def scan_file(path: Path, run: Run, scan: Scan, cap: int = LINE_CAP) -> None:
    try:
        for raw in iter_lines(path, cap):
            if raw is None:
                scan.oversized_lines += 1
            elif b'"assistant"' in raw or b'"tool_result"' in raw:
                _on_record(raw, run, scan)
    except OSError:
        scan.unreadable_files += 1


def _on_record(raw: bytes, run: Run, scan: Scan) -> None:
    try:
        rec = json.loads(raw)
    except (ValueError, RecursionError):
        scan.bad_lines += 1
        return
    if not isinstance(rec, dict):
        scan.bad_lines += 1
        return
    kind = rec.get("type")
    if kind == "assistant":
        _on_assistant(rec, run, scan)
    elif kind == "user":
        _on_user(rec, run)


def scan_root(root: Path, settle_s: float, now: float, cap: int = LINE_CAP) -> Scan:
    scan = Scan()
    for path, run in discover(root, settle_s, now):
        scan.runs.append(run)
        scan_file(path, run, scan, cap)
    return scan


def _price_row(row: object) -> dict[str, float] | None:
    ok = isinstance(row, list) and len(row) == len(PRICE_ORDER)
    nums = row if ok and isinstance(row, list) else []
    if not ok or not all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in nums):
        return None
    if not all(math.isfinite(n) and n >= 0 for n in nums):
        return None
    return {k: float(n) for k, n in zip(PRICE_ORDER, nums, strict=True)}


def _price_model(item: object) -> dict[str, Any] | None:
    if not isinstance(item, dict) or (std := _price_row(item.get("std"))) is None:
        return None
    out: dict[str, Any] = {"std": std}
    over, long = item.get("long_over"), _price_row(item.get("long"))
    if long is not None and isinstance(over, int) and not isinstance(over, bool) and over > 0:
        out.update(long=long, long_over=over)
    return out


def load_prices(path: Path = TABLE) -> Prices:
    """Khối `prices` của bảng bậc model. Thiếu `source`/`as_of` hay hỏng → bảng rỗng (mọi model `unknown`)."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return Prices()
    block = doc.get("prices") if isinstance(doc, dict) else None
    block = block if isinstance(block, dict) else {}
    source, as_of, models = block.get("source"), block.get("as_of"), block.get("models")
    if block.get("order") != list(PRICE_ORDER) or not (isinstance(source, str) and source):
        return Prices()  # thứ tự cột lạ: không đoán lớp nào là giá nào
    if not (isinstance(as_of, str) and DATE_RE.fullmatch(as_of)):
        return Prices()
    parsed = {k: _price_model(v) for k, v in models.items()} if isinstance(models, dict) else {}
    return Prices(source, as_of, {k: v for k, v in parsed.items() if v is not None})


def band_of(msg: Msg, prices: Prices) -> str:
    """`std`, `long` (dải giá theo độ dài prompt của lượt) hoặc `unknown` (fast mode, định tuyến khác `global`)."""
    tokens = msg.tokens or {}
    if sum(tokens.values()) and not msg.standard:
        return "unknown"
    over = prices.models.get(msg.model, {}).get("long_over")
    prompt = sum(tokens.get(k, 0) for k in ("in", "cr", "cw5", "cw1h"))
    return "long" if isinstance(over, int) and prompt > over else "std"


@dataclasses.dataclass
class Group:
    run: Run
    model: str
    band: str
    tokens: dict[str, int] = dataclasses.field(default_factory=lambda: dict.fromkeys(LAYERS, 0))
    messages: int = 0
    usage_missing: int = 0
    effort: Counter[str] = dataclasses.field(default_factory=Counter)
    host: str | None = None

    @property
    def cost_id(self) -> str:
        raw = "\n".join((self.run.key, self.model, self.band))
        return "tx-" + hashlib.sha256(raw.encode()).hexdigest()[:20]

    def add(self, msg: Msg) -> None:
        self.messages += 1
        self.effort[msg.effort] += 1
        if msg.tokens is None:
            self.usage_missing += 1
        for k, n in (msg.tokens or {}).items():
            self.tokens[k] += n
        if msg.host and (self.host is None or _version(msg.host) > _version(self.host)):
            self.host = msg.host


def groups(scan: Scan, prices: Prices) -> list[Group]:
    out: dict[tuple[int, str, str], Group] = {}
    for msg in scan.msgs.values():
        band = band_of(msg, prices)
        key = (id(msg.run), msg.model, band)
        out.setdefault(key, Group(msg.run, msg.model, band)).add(msg)
    return list(out.values())


def priced(group: Group, prices: Prices) -> dict[str, float] | None:
    model = prices.models.get(group.model)
    row = model.get(group.band) if model and group.band in ("std", "long") else None
    return row if isinstance(row, dict) else None


def event_data(group: Group, prices: Prices, declared: str | None, plan: str | None) -> Doc:
    """`data` của sự kiện `cost` (§2.9). Không có giá → không có `price` (xt_flow báo `unpriced`), không ghi 0."""
    row = None if plan else priced(group, prices)
    run = group.run
    data: Doc = {
        "tokens": dict(group.tokens),
        "provider": "anthropic",
        "scope": run.scope,
        "run": run.code,
        "role": run.role,
        "model": group.model,
        "band": group.band,
        "messages": group.messages,
        "usage_missing": group.usage_missing,
        "effort": dict(sorted(group.effort.items())),
        "effort_declared_at_ingest": declared,
        "host": group.host,
        "tools": dict(sorted(run.tools.items())),
        "tool_result_chars": run.tool_chars,
        "provenance": {
            "tokens": "unknown" if group.usage_missing else "measured",
            "usd": "estimated" if row else "unknown",
        },
    }
    if len(run.tasks) == 1:
        data["task"] = next(iter(run.tasks))
    if row:
        data["price"] = {PRICE_KEYS[k]: v for k, v in row.items()} | {"source": prices.source, "as_of": prices.as_of}
    if plan:
        data["plan"] = plan
    if group.usage_missing:
        data["partial"] = True
    return data


def plan_index(base: Path) -> dict[str, Path]:
    """Task → PLAN chứa nó: PLAN của vòng đang chạy trước, rồi `docs/autopilot/PLAN-*.md`."""
    state = xt.read_state(base) or {}
    first = [base / state["plan"]] if isinstance(state.get("plan"), str) and state["plan"] else []
    index: dict[str, Path] = {}
    for plan in [*first, *sorted((base / "docs" / "autopilot").glob("PLAN-*.md"))]:
        try:
            lines = plan.read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            continue
        for m in filter(None, map(PLAN_TASK_RE.match, lines)):
            index.setdefault(m[1], plan)
    return index


def declared_effort(base: Path, role: str, cache: dict[str, str | None]) -> str | None:
    """Trường `effort` trong frontmatter `.claude/agents/<vai>.md` lúc nhập; không có → None."""
    if role not in cache:
        cache[role] = None
        path = base / ".claude" / "agents" / f"{role}.md"
        try:
            head = path.read_text(encoding="utf-8").split("---", 2)[1]  # vai đã lọc qua ROLE_RE: không thoát thư mục
        except (OSError, ValueError, IndexError):
            head = ""
        m = re.search(r"^effort:\s*([a-z]+)\s*$", head, re.M)
        cache[role] = _effort(m[1]) if m else None
    return cache[role]


@dataclasses.dataclass
class Plan:
    """Kế hoạch ghi: sự kiện gán được lát và đếm lần chạy theo trạng thái gán."""

    events: list[tuple[str, str, Doc]] = dataclasses.field(default_factory=list)
    runs: Counter[str] = dataclasses.field(default_factory=Counter)


def _run_status(run: Run, index: dict[str, Path]) -> str:
    if not run.closed:
        return "pending"
    if run.scope == "main" or not run.tasks:
        return "unattributed"
    if len(run.tasks) > 1:
        return "ambiguous"
    return "attributed" if next(iter(run.tasks)) in index else "unattributed"


def plan_writes(base: Path, scan: Scan, grouped: list[Group], prices: Prices, plan: str | None) -> Plan:
    index, cache, out = plan_index(base), dict[str, str | None](), Plan()
    status = {id(run): _run_status(run, index) for run in scan.runs}
    out.runs.update(status.values())
    out.runs["total"] = len(scan.runs)
    out.runs["closed"] = sum(run.closed for run in scan.runs)
    for group in sorted(grouped, key=lambda g: g.cost_id):
        if status[id(group.run)] == "attributed":
            task = next(iter(group.run.tasks))
            data = event_data(group, prices, declared_effort(base, group.run.role, cache), plan)
            out.events.append((xt.slice_of(index[task], task), group.cost_id, data))
    return out


def _rate(tokens: dict[str, int]) -> float | str:
    den = sum(tokens[k] for k in ("in", "cr", "cw5", "cw1h"))
    return round(tokens["cr"] / den, 6) if den else "chưa đo"


def _usd(grouped: list[Group], prices: Prices, plan: str | None) -> Doc:
    total, unknown = 0.0, 0
    for group in grouped:
        row = None if plan else priced(group, prices)
        if row is None:
            unknown += sum(group.tokens.values()) > 0
            continue
        total += sum(group.tokens[k] * row[k] for k in LAYERS) / 1_000_000
    if total and unknown:
        return {"value": round(total, 2), "provenance": "partial"}
    return {"value": round(total, 2), "provenance": "estimated"} if total else {"value": None, "provenance": "unknown"}


def _bucket(acc: dict[str, Doc], key: str, msg: Msg) -> None:
    row = acc.setdefault(key, {"messages": 0, "tokens": dict.fromkeys(LAYERS, 0)})
    row["messages"] += 1
    for k, n in (msg.tokens or {}).items():
        row["tokens"][k] += n


def report(scan: Scan, grouped: list[Group], prices: Prices, plan: Plan, subscription: str | None) -> Doc:
    """Tổng hợp chỉ có số và nhãn đã lọc (§2.9); mẫu số tỉ lệ trúng 0 → `chưa đo`."""
    totals: dict[str, int] = dict.fromkeys(LAYERS, 0)
    by_role: dict[str, Doc] = {}
    by_model: dict[str, Doc] = {}
    effort: dict[str, Counter[str]] = {}
    hosts: Counter[str] = Counter()
    for msg in scan.msgs.values():
        for k, n in (msg.tokens or {}).items():
            totals[k] += n
        _bucket(by_role, msg.run.role, msg)
        _bucket(by_model, msg.model, msg)
        effort.setdefault(msg.run.role, Counter())[msg.effort] += 1
        hosts[msg.host or "unknown"] += 1
    for row in (*by_role.values(), *by_model.values()):
        row["cache_hit_rate"] = _rate(row["tokens"])
    return {
        "schema": 1,
        "messages": len(scan.msgs),
        "tokens": totals | {"total": sum(totals.values())},
        "cache_hit_rate": _rate(totals),
        "cache_hit_denominator": "sum(in + cr + cw5 + cw1h)",
        "by_role": dict(sorted(by_role.items())),
        "by_model": dict(sorted(by_model.items())),
        "effort_by_role": {k: dict(sorted(v.items())) for k, v in sorted(effort.items())},
        "host": dict(sorted(hosts.items())),
        "runs": {
            k: plan.runs.get(k, 0) for k in ("total", "closed", "pending", "attributed", "unattributed", "ambiguous")
        },
        "usd_estimated": _usd(grouped, prices, subscription),
        "prices": {"source": prices.source or None, "as_of": prices.as_of or None},
        "usage_missing": sum(msg.tokens is None for msg in scan.msgs.values()),
        "bad_lines": scan.bad_lines,
        "oversized_lines": scan.oversized_lines,
        "unreadable_files": scan.unreadable_files,
        "events_planned": len(plan.events),
    }


def write(base: Path, plan: Plan) -> tuple[int, int, int]:
    """Ghi qua `xt.slice_append`; `cost_id` đã có trong sổ thì bỏ (luỹ đẳng). → (đã ghi, đã có, lỗi ghi)."""
    existing = {ev["ref"] for ev in xt_slice.events(xt, base) if ev["kind"] == "cost"}
    written = skipped = failed = 0
    for sid, cost_id, data in plan.events:
        if cost_id in existing:
            skipped += 1
        elif xt.slice_append(base, sid, "cost", SOURCE, cost_id, data):
            existing.add(cost_id)
            written += 1
        else:
            failed += 1
    return written, skipped, failed


def run(args: argparse.Namespace, now: float | None = None) -> int:
    base = Path(args.project).resolve()
    root = Path(args.transcripts) if args.transcripts else default_transcripts(base)
    if not base.is_dir() or not root.is_dir():
        print(
            "✗ không thấy thư mục dự án hay thư mục transcript của host (khai --project/--transcripts)", file=sys.stderr
        )
        return 2
    prices = load_prices(Path(args.prices)) if args.prices else load_prices()
    scan = scan_root(root, args.settle_minutes * 60, time.time() if now is None else now)
    grouped = groups(scan, prices)
    plan = plan_writes(base, scan, grouped, prices, args.plan)
    out = report(scan, grouped, prices, plan, args.plan)
    failed = 0
    if args.command == "ingest" and not args.dry_run:
        out["written"], out["skipped_existing"], failed = write(base, plan)
        out["write_failed"] = failed
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, indent=None if args.json else 1))
    return 1 if failed else 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="xt_cost_ingest.py", description=__doc__.splitlines()[0])
    p.add_argument("command", choices=("report", "ingest"))
    p.add_argument("--project", default=".", help="gốc dự án (mặc định thư mục hiện tại)")
    p.add_argument("--transcripts", help="thư mục transcript của host (mặc định suy từ --project)")
    p.add_argument("--prices", help="bảng giá JSON có khối `prices` (mặc định model-tiers.json của khung)")
    p.add_argument("--plan", help="gói thuê bao: chỉ báo usage, `usd` null (SPEC-slice-ledger §2.6)")
    p.add_argument("--settle-minutes", type=float, default=30.0, help="tệp không đổi chừng ấy phút coi là đã đóng")
    p.add_argument("--dry-run", action="store_true", help="ingest: chỉ đếm, không ghi sổ")
    p.add_argument("--json", action="store_true", help="JSON một dòng")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if not math.isfinite(args.settle_minutes) or args.settle_minutes < 0:
        print("✗ --settle-minutes phải là số hữu hạn ≥ 0", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
