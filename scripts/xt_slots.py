"""Ô CPU dùng chung giữa các tiến trình và phiên trên một máy (T-5338, ADR-0163): mỗi nhân một ô, không daemon.

Mỗi ô là một tệp khoá `flock` trong thư mục tạm riêng người dùng (`<tmp>/xt-slots-<uid>/slot-<i>.lock`); giữ ô = giữ
khoá, nhân hệ điều hành tự nhả khi tiến trình chết (kể cả `kill -9`) nên không có sổ phải dọn. Số ô = số nhân của tiến
trình (`os.process_cpu_count()`, như `nproc`); `XT_SLOTS` hạ trần (nguyên, không vượt số nhân) hoặc `0` = tắt. Ai muốn
ô phải giữ cửa xoay `turn.lock` trong lúc gom ô, nên việc nặng đang gom không bị việc nhẹ chen mãi; hết hạn chờ thì
chạy với số ô đang giữ (có thể 0 — vẫn chạy: không bỏ đói, không làm hook cổng commit hết giờ). Chỉ stdlib; không có
`fcntl` (Windows) hoặc thư mục ô lỗi → không giới hạn (fail-open, như trước T-5338)."""

from __future__ import annotations

import os
import sys
import tempfile
import time
import types
from pathlib import Path
from typing import List, Mapping, Optional

ENV = "XT_SLOTS"
WAIT = 300.0  # giây chờ ô tối đa của một việc (hook cổng commit có 1200 s)
POLL = 0.2


def _fcntl() -> Optional[types.ModuleType]:
    """Module `fcntl` hoặc None khi nền tảng không có — như `xt._fcntl`."""
    try:
        import fcntl
    except ImportError:
        return None
    return fcntl


def slot_count(env: Optional[Mapping[str, str]] = None) -> int:
    """Tổng số ô: số nhân; `XT_SLOTS` nguyên ≥ 0 hạ trần (`0` = tắt, vượt số nhân → số nhân); rác → số nhân."""
    cpus = os.process_cpu_count() or 1
    raw = (os.environ if env is None else env).get(ENV, "").strip()
    return min(cpus, int(raw)) if raw.isascii() and raw.isdigit() else cpus


def slot_dir() -> Path:
    """Thư mục ô riêng người dùng (tiền tố `xt-`)."""
    return Path(tempfile.gettempdir()) / f"xt-slots-{os.getuid()}"


class Held:
    """Các ô đang giữ (mỗi ô một fd đã `flock`); `release()` hoặc ra khỏi `with` → đóng fd = nhả khoá."""

    def __init__(self, fds: List[int], total: int) -> None:
        self.fds, self.total = fds, total

    @property
    def count(self) -> int:
        return len(self.fds)

    @property
    def exclusive(self) -> bool:
        """Giữ mọi ô (hoặc ô tắt): không việc nào khác của cơ chế ô giữ ô cùng lúc."""
        return self.count >= self.total

    def release(self) -> None:
        while self.fds:
            os.close(self.fds.pop())

    def __enter__(self) -> Held:
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()


def _try_lock(fc: types.ModuleType, path: Path) -> Optional[int]:
    """fd đã khoá độc quyền không chờ, hoặc None khi đã có người giữ (kể cả fd khác của chính tiến trình này)."""
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fc.flock(fd, fc.LOCK_EX | fc.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def _gather(fc: types.ModuleType, d: Path, want: int, total: int, deadline: float) -> List[int]:
    """Giữ cửa xoay rồi gom ô tới `want` hoặc tới hạn (chờ cửa cũng tính vào hạn); nhả cửa xoay khi xong."""
    held: List[int] = []
    turn = _try_lock(fc, d / "turn.lock")
    while turn is None and time.monotonic() < deadline:
        time.sleep(POLL)
        turn = _try_lock(fc, d / "turn.lock")
    if turn is None:
        return held
    try:
        while True:
            for i in range(total):
                fd = _try_lock(fc, d / f"slot-{i}.lock") if len(held) < want else None
                held += [] if fd is None else [fd]
            if len(held) >= want or time.monotonic() >= deadline:
                return held
            time.sleep(POLL)
    except OSError:
        Held(held, total).release()  # không giữ ô mồ côi trong tiến trình sống lâu
        raise
    finally:
        os.close(turn)


def acquire(want: int, wait: float = WAIT, root: Optional[Path] = None, total: Optional[int] = None) -> Held:
    """Giữ `want` ô (trong [1, tổng ô]) trong tối đa `wait` giây; hết hạn → số ô đã gom (có thể 0). Ô tắt, không có
    `fcntl` hoặc thư mục ô lỗi → `Held` rỗng với tổng 0 (chạy không giới hạn)."""
    n = slot_count() if total is None else total
    fc = _fcntl()
    if n <= 0 or fc is None:
        return Held([], 0)
    d = root or slot_dir()
    try:
        d.mkdir(mode=0o700, exist_ok=True)
        return Held(_gather(fc, d, max(1, min(want, n)), n, time.monotonic() + wait), n)
    except OSError as e:
        print(f"[xt] ô CPU: bỏ giới hạn ({e})", file=sys.stderr)
        return Held([], 0)
