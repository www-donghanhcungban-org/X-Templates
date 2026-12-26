"""Đo baseline kỹ thuật tất định (T-5402, SPEC-deterministic-engineering). Chỉ stdlib, chỉ dùng trong repo khung.

Mỗi số đo (`metric`) mang giá trị, mẫu số, đơn vị, số mẫu, SHA, lệnh, exit code và phiên bản Python. Mẫu số 0 hoặc không
thu được dữ liệu → trạng thái `chưa đo`, giá trị `null`: thiếu dữ liệu không bao giờ ghi thành 0. `check` đọc khối JSON
của báo cáo đã lưu và từ chối báo cáo thiếu SHA/lệnh/exit, bỏ trống mẫu số hoặc ghi giá trị cho số chưa đo.

Công cụ chỉ đọc repo và chạy lệnh đo; đầu ra (`--out`) do người gọi chọn, đặt ngoài repo (mktemp)."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt
import xt_autonomy_bench as ab

SCHEMA: Final = 1
MEASURED: Final = "đã đo"
NOT_MEASURED: Final = "chưa đo"
PY_CMD: Final = ("python3", "-c", "import platform; print(platform.python_version())")
BENCH_CMD: Final = ("python3", "scripts/xt.py", "autonomy-bench", "--json")
GATE_CMD: Final = ("scripts/dev-task.sh", "gate")
FIXTURES: Final = "tests/fixtures/autonomy"
LINE_FILES: Final = ("scripts/xt.py", ".claude/hooks/guard.py")
BUDGET_FILE: Final = "tests/test_docs_budget.py"
AUDIT_FILE: Final = "docs/ops/AUDIT-STATUS.md"
RATE_UNITS: Final = frozenset({"ca", "dòng", "mục", "mô-đun", "ID"})
SHA_RE: Final = re.compile(r"[0-9a-f]{40}")
JSON_BLOCK_RE: Final = re.compile(r"```json\n(.*?)\n```", re.S)


class ReportError(ValueError):
    """Báo cáo không đọc được (không có khối JSON, JSON hỏng, tệp vắng)."""


@dataclass(frozen=True)
class Run:
    command: str
    exit: int | None
    seconds: float
    cpu_seconds: float
    stdout: str


@dataclass(frozen=True)
class Context:
    sha: str
    python: str


Runner = Callable[[Sequence[str], Path], Run]
Reader = Callable[[str], str]


RUN_CEILING = 4 * 3600  # giây; trần rộng cho lệnh bất kỳ được đo


def run_cmd(argv: Sequence[str], cwd: Path) -> Run:
    """Chạy một lệnh, đo thời gian tường và CPU con (user+sys). stdout vào tệp tạm; stderr để nguyên cho người xem."""
    t0, c0 = time.monotonic(), os.times()
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as out:
        try:
            code = subprocess.run(list(argv), cwd=cwd, stdout=out, check=False, timeout=RUN_CEILING).returncode
        except subprocess.TimeoutExpired:
            code = 124  # như `timeout(1)`: lệnh đo treo không được giữ phiên đo mãi (BASE-ERR-004)
        seconds, c1 = time.monotonic() - t0, os.times()
        out.seek(0)
        text = out.read()
    cpu = (c1.children_user - c0.children_user) + (c1.children_system - c0.children_system)
    return Run(shlex.join(argv), code, round(seconds, 3), round(cpu, 3), text)


def read_text(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def snapshot(phase: str, read: Reader = read_text) -> dict[str, Any]:
    """Tải máy tại một thời điểm: loadavg 1/5/15 phút và số tiến trình đang chạy (`/proc/loadavg`); vắng → null."""
    fields = read("/proc/loadavg").split()
    load = [float(x) for x in fields[:3]] if len(fields) >= 4 else None
    running = int(fields[3].split("/")[0]) if load is not None else None
    return {
        "phase": phase,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "load": load,
        "running": running,
    }


def metric(
    ctx: Context, name: str, value: float | None, denominator: int, unit: str, run: Run, valid: bool
) -> dict[str, Any]:
    """Một số đo. Không hợp lệ, mẫu số 0 hoặc giá trị vắng → `chưa đo` với value null (không phải 0)."""
    measured = valid and value is not None and denominator > 0
    return {
        "name": name,
        "value": value if measured else None,
        "denominator": denominator,
        "unit": unit,
        "samples": 1,
        "status": MEASURED if measured else NOT_MEASURED,
        "sha": ctx.sha,
        "command": run.command,
        "exit": run.exit,
        "python": ctx.python,
    }


def _int_at(data: object, *keys: str) -> int | None:
    for k in keys:
        data = data.get(k) if isinstance(data, dict) else None
    return data if isinstance(data, int) and not isinstance(data, bool) else None


def _fixture_cases(path: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    cases = data.get("cases") if isinstance(data, dict) else None
    return [c for c in cases if isinstance(c, dict)] if isinstance(cases, list) else []


def bench_denominators(repo: Path) -> dict[str, dict[str, int]]:
    """Mẫu số theo đúng luật chấm của autonomy-bench: `block` = ca mong một khoá cổng False (đáng chặn → mẫu số của
    false-green); `ok` = ca mong một khoá cổng True (việc đúng → mẫu số của chặn oan); `cases` = mọi ca của nhóm."""
    out: dict[str, dict[str, int]] = {}
    for group, gates in ab.AUTONOMY_GATES.items():
        cases = _fixture_cases(repo / FIXTURES / f"{group}.json")
        expects: list[dict[str, Any]] = [e if isinstance(e := c.get("expect"), dict) else {} for c in cases]
        out[group] = {
            "cases": len(expects),
            "block": sum(any(e.get(k) is False for k in gates) for e in expects),
            "ok": sum(any(e.get(k) is True for k in gates) for e in expects),
        }
    return out


def bench_metrics(ctx: Context, run: Run, dens: dict[str, dict[str, int]]) -> list[dict[str, Any]]:
    """Số đo autonomy-bench. Exit ngoài {0, 1} hoặc JSON hỏng → mọi số `chưa đo` (exit 1 = có false-green, dữ liệu
    vẫn đúng)."""
    try:
        data: object = json.loads(run.stdout)
    except ValueError:
        data = None
    valid = run.exit in (0, 1) and isinstance(data, dict)
    total = sum(d["cases"] for d in dens.values())
    rows = [metric(ctx, "bench.wall_seconds", run.seconds, 1, "s", run, valid)]
    rows.append(metric(ctx, "bench.cpu_seconds", run.cpu_seconds, 1, "s", run, valid))
    rows.append(metric(ctx, "bench.cases", _int_at(data, "cases"), total, "ca", run, valid))
    rows.append(
        metric(
            ctx,
            "bench.false_green",
            _int_at(data, "false_green"),
            sum(d["block"] for d in dens.values()),
            "ca",
            run,
            valid,
        )
    )
    rows.append(
        metric(
            ctx, "bench.false_red", _int_at(data, "false_red"), sum(d["ok"] for d in dens.values()), "ca", run, valid
        )
    )
    rows.append(
        metric(
            ctx,
            "bench.coverage",
            _int_at(data, "coverage", "covered"),
            _int_at(data, "coverage", "required") or 0,
            "ID",
            run,
            valid,
        )
    )
    for g, d in dens.items():
        rows.append(metric(ctx, f"bench.{g}.cases", _int_at(data, "groups", g, "cases"), total, "ca", run, valid))
        rows.append(
            metric(
                ctx, f"bench.{g}.false_green", _int_at(data, "groups", g, "false_green"), d["block"], "ca", run, valid
            )
        )
        rows.append(
            metric(ctx, f"bench.{g}.false_red", _int_at(data, "groups", g, "false_red"), d["ok"], "ca", run, valid)
        )
        rows.append(
            metric(ctx, f"bench.{g}.mismatch", _int_at(data, "groups", g, "mismatch"), d["cases"], "ca", run, valid)
        )
        rows.append(metric(ctx, f"bench.{g}.error", _int_at(data, "groups", g, "error"), d["cases"], "ca", run, valid))
    return rows


def gate_metrics(ctx: Context, run: Run) -> list[dict[str, Any]]:
    """Thời gian tường và CPU của full gate; chỉ `đã đo` khi exit 0 (cổng đỏ dừng sớm, thời gian bị cắt)."""
    ok = run.exit == 0
    return [
        metric(ctx, "gate.wall_seconds", run.seconds, 1, "s", run, ok),
        metric(ctx, "gate.cpu_seconds", run.cpu_seconds, 1, "s", run, ok),
    ]


def read_run(path: str, ok: bool) -> Run:
    """Lệnh giả cho số đo đọc tệp trong tiến trình: exit 0 khi đọc được, 1 khi vắng hoặc rỗng."""
    return Run(f"read {path}", 0 if ok else 1, 0.0, 0.0, "")


def line_metrics(ctx: Context, repo: Path) -> list[dict[str, Any]]:
    """Số dòng của tệp có trần, đếm như `tests/test_docs_budget.py` (`bytes.splitlines`); mẫu số = trần ở đó, trần
    vắng → `chưa đo`."""
    budget = read_text(str(repo / BUDGET_FILE))
    rows = []
    for rel in LINE_FILES:
        try:
            data = (repo / rel).read_bytes()
        except OSError:
            data = b""
        cap = re.search(rf'"{re.escape(rel)}":\s*(\d+)', budget)
        den = int(cap.group(1)) if cap else 0
        rows.append(
            metric(ctx, f"lines.{rel}", len(data.splitlines()), den, "dòng", read_run(rel, bool(data)), bool(data))
        )
    return rows


def audit_metrics(ctx: Context, repo: Path) -> list[dict[str, Any]]:
    """Dòng `## Phát hiện` của sổ audit chính theo (mức, trạng thái); mẫu số = tổng dòng của bảng."""
    text = read_text(str(repo / AUDIT_FILE))
    rows = xt.audit_findings(repo / AUDIT_FILE) if text else []  # kèm sổ lưu trữ
    run = read_run(AUDIT_FILE, bool(text))
    if not rows:
        return [metric(ctx, "audit.findings", None, 0, "mục", run, False)]
    counts = Counter((r.get("Mức", ""), r.get("Trạng thái", "")) for r in rows)
    return [metric(ctx, f"audit.{lvl}.{st}", n, len(rows), "mục", run, True) for (lvl, st), n in sorted(counts.items())]


def test_module_metric(ctx: Context, repo: Path) -> dict[str, Any]:
    """Số mô-đun `tests/test_*.py`; mẫu số = mọi tệp `tests/*.py`."""
    files = sorted((repo / "tests").glob("*.py"))
    mods = [p for p in files if p.name.startswith("test_")]
    run = Run("ls tests/test_*.py", 0 if files else 1, 0.0, 0.0, "")
    return metric(ctx, "tests.modules", len(mods), len(files), "mô-đun", run, bool(files))


def context(repo: Path, runner: Runner) -> tuple[Context, bool]:
    sha = runner(("git", "rev-parse", "HEAD"), repo).stdout.strip()
    clean = runner(("git", "status", "--porcelain"), repo).stdout.strip() == ""
    py = runner(PY_CMD, repo).stdout.strip()
    return Context(sha, py), clean


def measure(
    repo: Path, gate: bool, runner: Runner = run_cmd, snap: Callable[[str], dict[str, Any]] = snapshot
) -> dict[str, Any]:
    """Đo tuần tự: bench rồi (nếu `gate`) full gate, ghi tải máy trước/sau mỗi lệnh nặng."""
    ctx, clean = context(repo, runner)
    snaps = [snap("trước bench")]
    bench = runner(BENCH_CMD, repo)
    snaps.append(snap("sau bench"))
    metrics = bench_metrics(ctx, bench, bench_denominators(repo))
    if gate:
        snaps.append(snap("trước gate"))
        metrics += gate_metrics(ctx, runner(GATE_CMD, repo))
        snaps.append(snap("sau gate"))
    else:
        metrics += gate_metrics(ctx, Run(shlex.join(GATE_CMD), None, 0.0, 0.0, ""))
    metrics += line_metrics(ctx, repo) + audit_metrics(ctx, repo) + [test_module_metric(ctx, repo)]
    host = {"nproc": os.cpu_count() or 0, "platform": sys.platform}
    return {
        "schema": SCHEMA,
        "task": "T-5402",
        "repo_clean": clean,
        "host": host,
        "snapshots": snaps,
        "metrics": metrics,
    }


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def provenance_errors(m: dict[str, Any]) -> list[str]:
    errs = []
    if not isinstance(m.get("sha"), str) or not SHA_RE.fullmatch(m["sha"]):
        errs.append("thiếu SHA (40 ký tự hex)")
    if not isinstance(m.get("command"), str) or not m["command"].strip():
        errs.append("thiếu lệnh")
    if "exit" not in m:
        errs.append("thiếu exit code")
    if not isinstance(m.get("python"), str) or not m["python"].strip():
        errs.append("thiếu phiên bản Python")
    return errs


def count_errors(m: dict[str, Any]) -> list[str]:
    errs = []
    for key, label in (("denominator", "mẫu số"), ("samples", "số mẫu")):
        v = m.get(key)
        if v is None or v == "":
            errs.append(f"bỏ trống {label}")
        elif not _is_int(v) or v < 0:
            errs.append(f"{label} phải là số nguyên ≥ 0, gặp {v!r}")
    return errs


def value_errors(m: dict[str, Any]) -> list[str]:
    status, value = m.get("status"), m.get("value")
    if status == NOT_MEASURED:
        return (
            [] if value is None else [f"'chưa đo' nhưng ghi giá trị {value!r}: thiếu dữ liệu không được ghi thành số"]
        )
    if status != MEASURED:
        return [f"trạng thái lạ {status!r} (chỉ '{MEASURED}' hoặc '{NOT_MEASURED}')"]
    errs = [] if _is_num(value) else ["'đã đo' nhưng không có giá trị số"]
    if not _is_int(m.get("exit")):
        errs.append("'đã đo' nhưng exit code không phải số nguyên")
    if m.get("denominator") == 0 or m.get("samples") == 0:
        errs.append("mẫu số 0 phải ghi 'chưa đo', không phải một giá trị")
    return errs


def validate_metric(m: object) -> list[str]:
    if not isinstance(m, dict):
        return ["số đo không phải object JSON"]
    return provenance_errors(m) + count_errors(m) + value_errors(m)


def validate_report(rep: object) -> list[str]:
    """Lỗi của báo cáo (rỗng = hợp lệ)."""
    if not isinstance(rep, dict):
        return ["báo cáo không phải object JSON"]
    errs = [] if rep.get("schema") == SCHEMA else [f"schema phải là {SCHEMA}, gặp {rep.get('schema')!r}"]
    if not _is_int(_int_at(rep, "host", "nproc")):
        errs.append("thiếu host.nproc")
    metrics = rep.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        return errs + ["không có số đo nào"]
    for i, m in enumerate(metrics):
        name = m.get("name") if isinstance(m, dict) and m.get("name") else f"#{i}"
        errs += [f"{name}: {e}" for e in validate_metric(m)]
    return errs


def load_report(text: str) -> Any:
    """Khối ```json đầu tiên của báo cáo Markdown (hoặc cả tệp nếu là JSON thuần)."""
    found = JSON_BLOCK_RE.search(text)
    body = found.group(1) if found else text
    try:
        return json.loads(body)
    except ValueError as exc:
        raise ReportError("không có khối ```json hợp lệ trong báo cáo" if not found else f"JSON hỏng: {exc}") from exc


def check_report(path: Path) -> list[str]:
    try:
        return validate_report(load_report(path.read_text(encoding="utf-8")))
    except (OSError, ReportError) as exc:
        return [f"không đọc được báo cáo {path}: {exc}"]


def _cell(m: dict[str, Any]) -> tuple[str, str]:
    if m["status"] == NOT_MEASURED:
        why = "mẫu số 0" if m["denominator"] == 0 else "không thu được dữ liệu"
        return f"chưa đo ({why})", "—"
    rate = f"{100 * m['value'] / m['denominator']:.1f} %" if m["unit"] in RATE_UNITS else "—"
    return str(m["value"]), rate


def render(rep: dict[str, Any]) -> str:
    """Bảng Markdown + khối JSON máy đọc (cái `check` kiểm)."""
    lines = ["| Số đo | Giá trị | Mẫu số | Tỷ lệ | Đơn vị | Mẫu | Exit | Lệnh |", "|---|---|---|---|---|---|---|---|"]
    for m in rep["metrics"]:
        val, rate = _cell(m)
        lines.append(
            f"| `{m['name']}` | {val} | {m['denominator']} | {rate} | {m['unit']} | {m['samples']} | {m['exit']} | `{m['command']}` |"
        )
    body = json.dumps(rep, ensure_ascii=False, indent=1)
    return "\n".join(lines) + f"\n\n```json\n{body}\n```\n"


def main(argv: Sequence[str] | None = None, runner: Runner = run_cmd) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.baseline", description="Đo baseline kỹ thuật tất định (T-5402).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure", help="đo và ghi JSON")
    m.add_argument("--repo", type=Path, default=Path.cwd())
    m.add_argument("--gate", action="store_true", help="đo cả full gate `scripts/dev-task.sh gate` (lâu)")
    m.add_argument("--out", type=Path, required=True, help="tệp JSON đầu ra (đặt ngoài repo)")
    r = sub.add_parser("render", help="in bảng Markdown + khối JSON từ tệp đo")
    r.add_argument("data", type=Path)
    c = sub.add_parser("check", help="kiểm báo cáo đã lưu")
    c.add_argument("report", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "measure":
        rep = measure(args.repo.resolve(), args.gate, runner)
        args.out.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return 0
    path: Path = args.data if args.cmd == "render" else args.report
    errs = check_report(path)
    for e in errs:
        print(f"LỖI: {e}", file=sys.stderr)
    if errs:
        return 1
    rep = load_report(path.read_text(encoding="utf-8"))
    print(render(rep) if args.cmd == "render" else f"OK: {len(rep['metrics'])} số đo hợp lệ\n", end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
