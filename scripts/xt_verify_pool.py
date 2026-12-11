"""Bể luồng của `loop verify` (T-5335, D-788): chạy các nhóm Gate cùng lúc, giữ thứ tự kết quả và dòng in.

Mỗi Gate vẫn là một tiến trình con riêng (`run_gate_shell` của `xt.py`, cùng `timeout`); luồng chỉ chờ tiến trình nên
không vướng GIL. Số luồng: `XT_VERIFY_JOBS` (nguyên dương, `1` = tuần tự như trước T-5335), không đặt thì số nhân còn
trống (`free_cores`, T-5338) — đo MỘT lần khi khởi động bể, trước khi tạo luồng. Chỉ stdlib, CPython ≥ 3.13 (ADR-0094)."""

from __future__ import annotations

import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple, TypeVar

ENV = "XT_VERIFY_JOBS"
LOADAVG = "/proc/loadavg"
T = TypeVar("T")
R = TypeVar("R")


def free_cores(cpus: Optional[int] = None, loadavg: str = LOADAVG) -> int:
    """Số nhân còn trống (T-5338, D-788): `cpus` (mặc định `os.process_cpu_count()`, như `nproc`) trừ số tiến trình đang
    chạy ở trường 4 `chạy/tổng` của `loadavg` — không kể chính tiến trình đang đo — trong `[1, cpus]`. Không đọc được hoặc
    trường 4 không phải `số/số` (không phải Linux, tệp rác) → nửa số nhân, ít nhất 1. Cùng công thức với `free_jobs` của
    `dev-task.sh` (bash thuần, không gọi Python; test đối chiếu hai đường trên cùng dữ liệu giả)."""
    n = max(1, cpus if cpus is not None else (os.process_cpu_count() or 1))
    try:
        with open(loadavg, encoding="ascii", errors="replace") as f:
            line = f.readline()
    except OSError:
        line = ""
    fields = re.findall(r"[^ \t\n]+", line)
    m = re.fullmatch(r"([0-9]{1,9})/[0-9]+", fields[3]) if len(fields) > 3 else None
    if m is None:
        return max(1, n // 2)
    return max(1, n - max(0, int(m.group(1)) - 1))


def default_jobs() -> int:
    """Số luồng mặc định của `loop verify`: số nhân còn trống lúc gọi (`free_cores`)."""
    return free_cores()


def verify_jobs(env: Optional[Mapping[str, str]] = None) -> Optional[int]:
    """Số luồng của `loop verify`: `XT_VERIFY_JOBS` nguyên dương, không đặt → `default_jobs()`; rác/≤ 0 → báo stderr và
    None (bên gọi exit 2, như `XT_RECORD_TIMEOUT`)."""
    raw = (os.environ if env is None else env).get(ENV)
    if raw is None:
        return default_jobs()
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value > 0:
        return value
    print(f"✗ {ENV} phải là số nguyên dương (1 = chạy Gate tuần tự), nhận {raw!r}", file=sys.stderr)
    return None


def ordered(fn: Callable[[T], R], items: Sequence[T], jobs: int) -> Iterator[R]:
    """`fn(item)` theo đúng thứ tự `items`: phần tử thứ i trả ra khi nó và mọi phần tử trước đã xong. `jobs` ≤ 1 hoặc
    ≤ 1 phần tử → chạy tuần tự trong luồng gọi (hành vi trước T-5335). Lỗi của `fn` ném lại ở vị trí của phần tử đó."""
    if jobs <= 1 or len(items) <= 1:
        yield from map(fn, items)
        return
    with ThreadPoolExecutor(max_workers=min(jobs, len(items)), thread_name_prefix="xt-verify") as pool:
        futures = [pool.submit(fn, item) for item in items]
        for future in futures:
            yield future.result()


def collect(fn: Callable[[T], Tuple[R, str]], items: Sequence[T], jobs: int) -> List[R]:
    """Kết quả `fn(item) = (bản ghi, dòng in)` theo thứ tự `items`; in từng dòng ngay khi tới lượt (không đan xen)."""
    out: List[R] = []
    for rec, line in ordered(fn, items, jobs):
        out.append(rec)
        print(line, flush=True)
    return out


Task = Dict[str, Any]


def verify_groups(
    groups: Sequence[List[Task]],
    why: Mapping[str, str],
    run: Callable[[str], Tuple[int, str]],
    tail: Callable[[str], str],
    jobs: int,
) -> List[Task]:
    """Bản ghi `results` của `loop verify` cho các nhóm task cùng lệnh Gate (`xt._verify_gates`): nhóm không task nào có
    lý do chạy lại (`why` rỗng) → giữ (`kept`, exit 0 của evidence, không chạy); còn lại `run(gate)` = (exit, output) —
    mỗi nhóm một tiến trình con, `jobs` nhóm cùng lúc; `tail(output)` = đuôi đã che bí mật."""

    def one(group: List[Task]) -> Tuple[Task, str]:
        t = group[0]
        reason = next((why[task["id"]] for task in group if why[task["id"]]), "")
        if not reason:
            line = f"[xt] verify {t['id']}: giữ — evidence v2 khớp lệnh, phạm vi, yêu cầu, digest file"
            return {"task": t["id"], "gate": t["gate"], "exit_code": 0, "kept": True, "output_tail": ""}, line
        code, out = run(t["gate"])
        rec = {"task": t["id"], "gate": t["gate"], "exit_code": code, "rerun": reason, "output_tail": tail(out)}
        return rec, f"[xt] verify {t['id']}: exit {code} ({reason})"

    return collect(one, groups, jobs)
