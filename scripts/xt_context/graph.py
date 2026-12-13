"""Tín hiệu đồ thị một bước cho XCE (T-5517; D-806, D-807, D-852). Hàm thuần, chỉ stdlib: không đọc git hay tệp, nên kiểm được
bằng dữ liệu giả. Nguồn dữ kiện do bên gọi cấp: cạnh import (T-5403, `xt_eng.import_graph`) và văn bản `git log`.

Hai tín hiệu, mỗi tín hiệu cho ra `{đường dẫn: lý do}` — tệp lân cận của tệp hạt giống — chứ không tự xếp hạng block:
- `import_neighbours`: tệp import hoặc được import bởi hạt giống qua cạnh **chắc** (`static`); cạnh `deferred`/`optional`/`typing`/
  `dynamic` và import chưa giải được không dùng (chúng đắt hơn lợi: mỗi mô-đun lớn kéo theo hàng chục tệp).
- `cochange_neighbours`: tệp từng đổi cùng commit với hạt giống trong `HISTORY` commit gần nhất **trước** snapshot. Commit hàng loạt
  (> `COMMIT_CAP` tệp `.py`) bị bỏ vì không nói gì về quan hệ; clone nông cho ít commit hơn, không bao giờ lỗi (không dữ kiện → rỗng).

`merge` ghép hit chính với hit của tệp lân cận theo chính sách (`append` hoặc `interleave`)."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Final, TypeVar

HISTORY: Final = 400
COMMIT_CAP: Final = 30
PER_SEED: Final = 5
POLICIES: Final = ("append", "interleave")
SEP: Final = "\x00"
T = TypeVar("T")

CoChange = dict[str, Counter[str]]


def parse_log(text: str, cap: int = COMMIT_CAP) -> tuple[CoChange, dict[str, int]]:
    """Đếm cặp tệp `.py` đổi cùng commit từ `git log --no-merges --name-only --format=%x00%H`.

    Trả (bảng đồng thay đổi, số đếm: `commits` đã đọc, `used` dùng được, `bulk` bỏ vì hàng loạt, `single` bỏ vì chỉ một tệp)."""
    co: CoChange = defaultdict(Counter)
    seen = {"commits": 0, "used": 0, "bulk": 0, "single": 0}
    for chunk in text.split(SEP)[1:]:
        seen["commits"] += 1
        files = sorted({f for f in chunk.split("\n")[1:] if f.endswith(".py")})
        if len(files) > cap:
            seen["bulk"] += 1
        elif len(files) < 2:
            seen["single"] += 1
        else:
            seen["used"] += 1
            for a in files:
                co[a].update(b for b in files if b != a)
    return dict(co), seen


def top(counter: Mapping[str, int], k: int) -> list[str]:
    """`k` khoá đếm cao nhất; hoà thì theo tên (tất định)."""
    return [name for name, _ in sorted(counter.items(), key=lambda p: (-p[1], p[0]))[:k]]


def cochange_neighbours(co: Mapping[str, Counter[str]], seeds: Iterable[str], k: int = PER_SEED) -> dict[str, str]:
    """Tối đa `k` tệp đồng thay đổi nhiều nhất của mỗi hạt giống; hạt giống không bị trả lại; lý do ghi số lần."""
    wanted = set(seeds)
    out: dict[str, str] = {}
    for seed in sorted(wanted):
        for name in top(co.get(seed, Counter()), k):
            if name not in wanted:
                out.setdefault(name, f"đổi cùng {seed} trong {co[seed][name]} commit trước đó")
    return out


def import_neighbours(edges: Iterable[tuple[str, str, str]], seeds: Iterable[str], k: int = PER_SEED) -> dict[str, str]:
    """Tối đa `k` hàng xóm import cạnh chắc mỗi hạt giống (cả hai chiều), theo tên; hạt giống không bị trả lại."""
    wanted = set(seeds)
    near: dict[str, set[str]] = defaultdict(set)
    for src, dst, kind in edges:
        if kind == "static":
            near[src].add(dst)
            near[dst].add(src)
    out: dict[str, str] = {}
    for seed in sorted(wanted):
        for name in sorted(near.get(seed, set()) - wanted)[:k]:
            out.setdefault(name, f"import một bước với {seed}")
    return out


def merge(main: Sequence[T], extra: Sequence[T], policy: str) -> list[T]:
    """`append`: hit chính trước, hit lân cận sau. `interleave`: xen kẽ 1:1 từ đầu mỗi danh sách, phần dư nối cuối."""
    if policy == "append":
        return [*main, *extra]
    if policy != "interleave":
        raise ValueError(f"chính sách không biết: {policy}")
    out: list[T] = []
    for i in range(max(len(main), len(extra))):
        out.extend(x[i] for x in (main, extra) if i < len(x))
    return out
