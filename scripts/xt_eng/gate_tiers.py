"""Tầng `critical` của cổng tất định (T-5423, SPEC-deterministic-engineering DE-I11). Chỉ stdlib, chỉ dùng trong repo khung.

Tầng (bảng đầy đủ, chứng cứ và lý do chưa nối ở `docs/ops/DETERMINISTIC-GATES.md`): `fast` = cổng commit `gate-fast`
(lint, typecheck, test liên quan — không đổi ở đây); `PR` = mọi job bắt buộc của `quality`; `critical` = kiểm THÊM theo tệp
đổi, chạy ở job CI `critical` (cũng là job con của `quality`) và trong `dev-task.sh gate`; `scheduled`, `release` = workflow
định kỳ và cổng cắt bản. Mô-đun này chỉ lo tầng `critical`: tệp đổi chỉ dùng để THÊM kiểm, không bao giờ bớt job bắt buộc.

Bộ phân loại (§5 tài liệu nguồn): đổi cấu hình chọn hay chạy kiểm (`POLICY`), tệp không phân loại được, tập tệp đổi rỗng
hoặc không biết (chạy cục bộ, push, dispatch, git lỗi), bản đồ requirement không đọc được → chạy MỌI kiểm của tầng (rộng).
Còn lại: kiểm `always` (sàn — lựa chọn không bao giờ rỗng) và kiểm có tệp kích hoạt khớp. Tệp đổi của PR lấy từ base SHA
trong sự kiện `pull_request` của GitHub (`GITHUB_EVENT_PATH`), không có biến môi trường riêng.

Bộ chạy: mỗi kiểm là các bước argv (`{py}` = trình thông dịch hiện tại, `{tmp}` = thư mục tạm của lượt), hạn giờ cho cả
kiểm. Chỉ xanh khi có ít nhất một kiểm được chọn, mọi kiểm được chọn có kết quả và đều `passed`; `failed`, `timeout`,
`not_run` (bị ngắt) đều đỏ. `cost_s` là số đo một lần trên máy dev (18 CPU, 2026-12-13), dùng cho ngân sách tầng, không
thành ngưỡng giây lúc chạy (BASE-GATE-005)."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from typing import Any, Final

MAP: Final = "docs/ops/requirement-map.json"
RM: Final = "scripts/xt_eng/requirement_map.py"
TIER_BUDGET_S: Final = {"critical": 120.0}  # tổng `cost_s` của tầng; job CI 10 phút gồm cả cài đặt
JOB_LIMIT_S: Final = 480  # tổng hạn giờ các kiểm, chừa thời gian checkout và cài công cụ trong job 10 phút
SHA_RE: Final = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")

# Đổi một trong các tệp này là đổi chính cách chọn hay chạy kiểm → chạy mọi kiểm (§5).
POLICY: Final = (
    "xt.yaml",
    "scripts/dev-task.sh",
    ".github/*",
    ".claude/settings.json",
    ".claude/hooks/*",
    ".coveragerc",
    "requirements-*.txt",
    "ruff.toml",
    ".python-version",
    "tests/shard-weights.json",
    MAP,
    "scripts/xt_eng/gate_tiers.py",
    "tests/test_engineering_gate.py",
)
DOCS: Final = ("*.md", "docs/*", "research/*", "changelog.d/*", "VERSION", "LICENSE", "NOTICE")
CODE: Final = ("scripts/*", "tests/*", "tests_e2e/*", "framework/*", ".claude/*", ".agents/*", ".codex/*")
CATEGORIES: Final = (("policy", POLICY), ("docs", DOCS), ("code", CODE))


@dataclass(frozen=True)
class Check:
    id: str
    title: str
    steps: tuple[tuple[str, ...], ...]
    triggers: tuple[str, ...] = ()
    always: bool = False
    from_map: bool = False  # thêm tệp triển khai và tệp test của bản đồ requirement vào tệp kích hoạt
    cost_s: float = 0.0
    timeout_s: int = 60


@dataclass(frozen=True)
class Selection:
    broad: bool
    reasons: tuple[str, ...]
    checks: tuple[Check, ...]
    paths: tuple[tuple[str, str], ...]  # (đường dẫn, loại)


@dataclass(frozen=True)
class Result:
    id: str
    status: str  # passed | failed | timeout | not_run
    seconds: float
    detail: str = ""


EVIDENCE: Final = "{tmp}/requirement-evidence.json"
CHECKS: Final[tuple[Check, ...]] = (
    Check(
        "REQ-MAP",
        "bản đồ requirement: cấu trúc, ID treo/trùng, ca kiểm còn tồn tại (T-5421)",
        (("{py}", RM, "check"),),
        always=True,
        cost_s=3.0,
        timeout_s=60,
    ),
    Check(
        "REQ-EVIDENCE",
        "bản đồ requirement: chạy ca máy, đối chiếu chứng cứ đúng subject, ca review do người ký (D-837)",
        (
            ("{py}", RM, "collect", "--out", EVIDENCE, "--timeout", "300"),
            ("{py}", RM, "check", "--evidence", EVIDENCE, "--machine-only"),
        ),
        triggers=("framework/*", RM, "tests/test_requirement_map.py"),
        from_map=True,
        cost_s=45.4,
        timeout_s=360,
    ),
)

Runner = Callable[..., subprocess.CompletedProcess[str]]


def normalize(path: str) -> str | None:
    """Đường dẫn tương đối kiểu POSIX trong repo; rỗng, tuyệt đối, có `..`, `\\` hay NUL → None (không tin được)."""
    text = path.strip()
    if text.startswith("./"):
        text = text[2:]
    bad = not text or text.startswith("/") or "\\" in text or "\x00" in text
    if bad or ".." in PurePosixPath(text).parts:
        return None
    return text


def category(path: str) -> str:
    return next((name for name, globs in CATEGORIES if any(fnmatchcase(path, g) for g in globs)), "unknown")


def map_paths(repo: Path) -> tuple[str, ...] | None:
    """Tệp triển khai và mọi tiền tố module của ca máy trong bản đồ requirement (thừa thì vô hại); hỏng → None."""
    try:
        doc = json.loads((repo / MAP).read_text(encoding="utf-8"))
        out: list[str] = []
        reqs = doc["requirements"]
        if not isinstance(reqs, list):
            return None
        for req in reqs:
            impl = req["implementation"]
            if not isinstance(impl, list) or not all(isinstance(p, str) for p in impl):
                return None
            out += impl
            out += [p for case in req["checks"] for p in _case_modules(case)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return tuple(dict.fromkeys(out))


def _case_modules(case: Mapping[str, Any]) -> list[str]:
    if case["type"] != "machine":
        return []
    parts = case["id"].split(".")
    return ["/".join(parts[:k]) + ".py" for k in range(2, len(parts))]


def select(
    paths: Sequence[str] | None, why: str, mapped: tuple[str, ...] | None, checks: tuple[Check, ...] = CHECKS
) -> Selection:
    if paths is None:
        return Selection(True, (why,), checks, ())
    cats = tuple(_classified(p) for p in paths)
    reasons = [] if cats else ["tập tệp đổi rỗng → chạy mọi kiểm"]
    reasons += [f"đổi cấu hình chọn kiểm: {p}" for p, c in cats if c == "policy"]
    reasons += [f"không phân loại được: {p}" for p, c in cats if c == "unknown"]
    if mapped is None:
        reasons.append("không đọc được bản đồ requirement → chạy mọi kiểm")
    if reasons:
        return Selection(True, tuple(reasons), checks, cats)
    chosen: list[Check] = []
    for check in checks:
        globs = check.triggers + (mapped or () if check.from_map else ())
        hit = next((p for p, _ in cats if any(fnmatchcase(p, g) for g in globs)), None)
        if check.always or hit is not None:
            chosen.append(check)
            reasons.append(f"{check.id} ← {'luôn chạy (sàn)' if check.always else hit}")
    return Selection(False, tuple(reasons), tuple(chosen), cats)


def _classified(path: str) -> tuple[str, str]:
    norm = normalize(path)
    return (path, "unknown") if norm is None else (norm, category(norm))


def pr_base(env: Mapping[str, str]) -> str | None:
    """Base SHA đầy đủ của sự kiện `pull_request` (payload do GitHub ghi); khác sự kiện hay payload lạ → None."""
    if env.get("GITHUB_EVENT_NAME") != "pull_request" or not env.get("GITHUB_EVENT_PATH"):
        return None
    try:
        doc = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        sha = doc["pull_request"]["base"]["sha"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return sha if isinstance(sha, str) and SHA_RE.fullmatch(sha) else None


def changed_paths(repo: Path, env: Mapping[str, str], git: Runner = subprocess.run) -> tuple[list[str] | None, str]:
    base = pr_base(env)
    if base is None:
        return None, "không có base PR (cục bộ, push hoặc dispatch) → chạy mọi kiểm"
    argv = ["git", "-C", str(repo), "-c", "core.quotePath=false", "diff", "--no-renames", "--name-only", "-z"]
    try:
        proc = git([*argv, f"{base}...HEAD"], capture_output=True, text=True, errors="replace", timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        proc = None
    if proc is None or proc.returncode != 0:
        return None, f"không lấy được tệp đổi so với {base[:12]} → chạy mọi kiểm"
    return [p for p in proc.stdout.split("\0") if p], f"tệp đổi so với base {base[:12]}"


def run_check(check: Check, repo: Path, tmp: str, runner: Runner, clock: Callable[[], float]) -> Result:
    start = clock()
    for n, step in enumerate(check.steps, 1):
        left = check.timeout_s - (clock() - start)
        argv = [a.replace("{py}", sys.executable).replace("{tmp}", tmp) for a in step]
        status, detail = _step(runner, argv, repo, left) if left > 0 else ("timeout", "")
        if status != "passed":
            detail = detail or f"quá {check.timeout_s} s"
            return Result(check.id, status, clock() - start, f"bước {n}: {detail}")
    return Result(check.id, "passed", clock() - start)


def _step(runner: Runner, argv: list[str], repo: Path, left: float) -> tuple[str, str]:
    print(f"[critical] $ {' '.join(argv)}", flush=True)
    try:
        code = runner(argv, cwd=repo, timeout=left, check=False).returncode
    except subprocess.TimeoutExpired:
        return "timeout", ""
    except OSError as exc:
        return "failed", f"không chạy được ({type(exc).__name__})"
    return ("passed", "") if code == 0 else ("failed", f"exit {code}")


def run_checks(
    checks: tuple[Check, ...], repo: Path, runner: Runner | None = None, clock: Callable[[], float] = time.monotonic
) -> list[Result]:
    run = runner or subprocess.run  # nạp lúc gọi: test vá được `subprocess.run`
    results: list[Result] = []
    with tempfile.TemporaryDirectory(prefix="xt-gate-") as tmp:
        for i, check in enumerate(checks):
            try:
                results.append(run_check(check, repo, tmp, run, clock))
            except KeyboardInterrupt:
                results += [Result(c.id, "not_run", 0.0, "bị ngắt") for c in checks[i:]]
                break
    return results


def green(selected: Sequence[Check], results: Sequence[Result]) -> bool:
    """Xanh chỉ khi chọn ít nhất một kiểm, đủ kết quả cho mọi kiểm đã chọn và tất cả `passed`."""
    done = {r.id for r in results if r.status == "passed"}
    return bool(selected) and len(results) == len(selected) and done == {c.id for c in selected}


def render(sel: Selection) -> str:
    mode = "rộng" if sel.broad else "theo tệp đổi"
    lines = [f"tầng critical: {len(sel.checks)} kiểm ({mode})"]
    lines += [f"  lý do: {r}" for r in sel.reasons]
    lines += [f"  - {c.id}: {c.title}" for c in sel.checks]
    return "\n".join(lines)


def summary(sel: Selection, results: Sequence[Result]) -> str:
    ok = green(sel.checks, results)
    passed = sum(r.status == "passed" for r in results)
    lines = [f"{r.id} {r.status} {r.seconds:.1f}s {r.detail}".rstrip() for r in results]
    lines.append(f"critical {'XANH' if ok else 'ĐỎ'}: {passed}/{len(sel.checks)} kiểm")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="xt_eng.gate_tiers", description="Tầng critical của cổng (T-5423).")
    parser.add_argument("cmd", choices=("select", "run"))
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    parser.add_argument("--changed", help="tệp liệt kê tệp đổi, mỗi dòng một đường dẫn (thay cho base PR)")
    parser.add_argument("--json", action="store_true", help="`select`: in JSON")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    paths: list[str] | None
    if args.changed:
        try:
            text = Path(args.changed).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"không đọc được danh sách tệp đổi ({type(exc).__name__})")
            return 2
        paths, why = [ln for ln in text.splitlines() if ln.strip()], "danh sách tệp đổi"
    else:
        paths, why = changed_paths(repo, os.environ if env is None else env)
    sel = select(paths, why, map_paths(repo), CHECKS)
    if args.cmd == "select":
        doc = {"broad": sel.broad, "reasons": list(sel.reasons), "checks": [c.id for c in sel.checks]}
        print(json.dumps({**doc, "paths": dict(sel.paths)}, ensure_ascii=False) if args.json else render(sel))
        return 0
    print(render(sel), flush=True)
    results = run_checks(sel.checks, repo)
    print(summary(sel, results))
    return 0 if green(sel.checks, results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
