"""Đặc tả chạy được của mô hình merge hữu hạn và bộ liệt kê trạng thái stdlib (T-5412).

Nguồn: SPEC-deterministic-engineering §3 (DE-I01, DE-I02, DE-I03) và ma trận bất biến của tài liệu nguồn. Đây là
model trừu tượng của luồng merge, không phải mã sản xuất: không import `scripts/`. T-5413 lo chiếu cùng trace sang hàm
quyết định thật. Ranh giới trừu tượng, assumptions và số trạng thái đã duyệt ghi ở `config.json` cùng thư mục.

Biến trạng thái (kiểu TLA+ viết bằng Python):
- `ext`: số lần nhánh đích nhận commit từ ngoài model (đẩy thẳng, PR khác); revision nhánh đích = `ext` + số PR đã vào.
- `policy`: contract của nhánh đích lúc này, `strict` (đòi PR cập nhật theo đích) hoặc `loose`.
- mỗi PR: `needs_review` (PR thuộc diện review D-781, cố định từ đầu), `h` (bản nội dung đã đẩy, chỉ tăng), `behind`
  (cây PR chưa gộp revision mới nhất của đích), `check` (kết quả check bắt buộc duy nhất), `review`, `intent` (bước
  `merge` đã quyết, ghim head) và `landed` (ảnh chụp bằng chứng lúc vào nhánh đích; PR đã vào thì đóng băng).
- `Mark.fresh`: check/review chạy trên đúng head hiện tại. Sha cụ thể được trừu tượng thành cờ này: đúng vì head chỉ đi
  tới (đẩy nội dung mới, cập nhật theo đích), không quay về sha cũ.

Thao tác: `base_push`, `policy(x)`, và với mỗi PR chưa vào: `push`, `update`, `ci(r)`, `review(v)`, `decide`, `merge`.
`decide` = `pr next` quyết merge và ghim head; `merge` = lệnh merge ghim head chạy sau đó, kiểm lại ở thời điểm merge
(cổng của GitHub và `before_action`), merge là nguyên tử. Kiểm lại trượt → `merge(PRi)→giữ`, bỏ quyết định.
"""

from __future__ import annotations

from array import array
from collections import deque
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple

POLICIES = ("strict", "loose")
CHECK_VALUES = ("pass", "fail")
REVIEW_VALUES = ("ok", "changes")
RECHECK = ("current", "decision", "none")
INVARIANTS = ("TYPE_OK", "INV_HEAD", "INV_REVIEW", "INV_STRICT")


class Mark(NamedTuple):
    value: str
    fresh: bool


class Intent(NamedTuple):
    fresh: bool  # head lúc quyết còn là head hiện tại
    policy: str  # contract của đích lúc quyết


class Landed(NamedTuple):
    check: Mark | None
    review: Mark | None
    behind: bool
    policy: str  # contract của đích lúc merge


class Pr(NamedTuple):
    needs_review: bool
    h: int = 0
    behind: bool = False
    check: Mark | None = None
    review: Mark | None = None
    intent: Intent | None = None
    landed: Landed | None = None


class State(NamedTuple):
    ext: int
    policy: str
    prs: tuple[Pr, ...]


@dataclass(frozen=True)
class Bounds:
    prs: int
    heads: int
    base_pushes: int
    policies: tuple[str, ...]


@dataclass(frozen=True)
class Variant:
    """Tập chốt của luồng merge. `Variant("dung")` là model đúng; biến thể sai tắt đúng một (hoặc một nhóm) chốt."""

    name: str
    check_head: bool = True  # check chỉ tính khi chạy trên đúng head
    review_head: bool = True  # review chỉ tính khi ở đúng head
    strict: bool = True  # contract strict: PR tụt sau đích không vào
    pin_head: bool = True  # lệnh merge ghim head đã quyết
    recheck: str = "current"  # lúc merge kiểm lại theo: contract hiện tại | contract lúc quyết | không kiểm

    def __post_init__(self) -> None:
        if self.recheck not in RECHECK:
            raise ValueError(f"recheck phải thuộc {RECHECK}: {self.recheck!r}")


Step = tuple[str, State]


class ReplayError(ValueError):
    """Trace không phát lại được: bước không bật ở trạng thái trước, hoặc trạng thái ghi lệch trạng thái tính lại."""


def _mark_ok(mark: Mark | None, want: str, same_head: bool) -> bool:
    return mark is not None and mark.value == want and (mark.fresh or not same_head)


def evidence_ok(pr: Pr, policy: str, variant: Variant) -> bool:
    """Đủ bằng chứng để merge PR dưới contract `policy` (DE-I01/I02/I03 theo các chốt của `variant`)."""
    review = not pr.needs_review or _mark_ok(pr.review, "ok", variant.review_head)
    tree = policy != "strict" or not variant.strict or not pr.behind
    return _mark_ok(pr.check, "pass", variant.check_head) and review and tree


def merge_allowed(state: State, pr: Pr, variant: Variant) -> bool:
    """Lệnh merge (đã có `intent`) được nhánh đích nhận."""
    intent = pr.intent
    if intent is None:
        return False
    if variant.pin_head and not intent.fresh:
        return False
    if variant.recheck == "none":
        return True
    policy = state.policy if variant.recheck == "current" else intent.policy
    return evidence_ok(pr, policy, variant)


def _stale(mark: Mark | None) -> Mark | None:
    return None if mark is None else mark._replace(fresh=False)


def _moved(pr: Pr) -> Pr:
    """Head của PR đổi (đẩy nội dung, cập nhật theo đích): mọi dấu cũ thành dấu của head cũ."""
    intent = None if pr.intent is None else pr.intent._replace(fresh=False)
    return pr._replace(check=_stale(pr.check), review=_stale(pr.review), intent=intent)


def _base_moved(state: State) -> State:
    """Nhánh đích có revision mới: mọi PR chưa vào thành tụt sau. Head của PR không đổi nên dấu không cũ đi."""
    return state._replace(prs=tuple(pr if pr.landed else pr._replace(behind=True) for pr in state.prs))


def _put(state: State, i: int, pr: Pr) -> State:
    return state._replace(prs=state.prs[:i] + (pr,) + state.prs[i + 1 :])


def _global_steps(state: State, bounds: Bounds) -> Iterator[Step]:
    if state.ext < bounds.base_pushes:
        yield "base_push", _base_moved(state._replace(ext=state.ext + 1))
    for policy in bounds.policies:
        if policy != state.policy:
            yield f"policy({policy})", state._replace(policy=policy)


def _evidence_steps(state: State, i: int, pr: Pr, bounds: Bounds) -> Iterator[Step]:
    if pr.h + 1 < bounds.heads:
        yield f"push(PR{i})", _put(state, i, _moved(pr._replace(h=pr.h + 1)))
    if pr.behind:
        yield f"update(PR{i})", _put(state, i, _moved(pr._replace(behind=False)))
    for value in CHECK_VALUES:
        yield f"ci(PR{i},{value})", _put(state, i, pr._replace(check=Mark(value, True)))
    if pr.needs_review:
        for value in REVIEW_VALUES:
            yield f"review(PR{i},{value})", _put(state, i, pr._replace(review=Mark(value, True)))


def _merge_steps(state: State, i: int, pr: Pr, variant: Variant) -> Iterator[Step]:
    if pr.intent is None:
        if evidence_ok(pr, state.policy, variant):
            yield f"decide(PR{i})", _put(state, i, pr._replace(intent=Intent(True, state.policy)))
        return
    if merge_allowed(state, pr, variant):
        landed = Pr(pr.needs_review, landed=Landed(pr.check, pr.review, pr.behind, state.policy))
        yield f"merge(PR{i})", _base_moved(_put(state, i, landed))
    else:
        yield f"merge(PR{i})→giữ", _put(state, i, pr._replace(intent=None))


def successors(state: State, bounds: Bounds, variant: Variant) -> Iterator[Step]:
    """Mọi bước bật ở `state`, theo thứ tự cố định (BFS và trace tất định)."""
    yield from _global_steps(state, bounds)
    for i, pr in enumerate(state.prs):
        if pr.landed is None:
            yield from _evidence_steps(state, i, pr, bounds)
            yield from _merge_steps(state, i, pr, variant)


def initial_states(bounds: Bounds) -> list[State]:
    """Mọi tổ hợp PR cần/không cần review và contract ban đầu; head đầu, cây cập nhật, chưa có dấu nào."""
    out = [State(0, policy, ()) for policy in bounds.policies]
    for _ in range(bounds.prs):
        out = [s._replace(prs=s.prs + (Pr(nr),)) for s in out for nr in (False, True)]
    return out


def _marks_ok(pr: Pr) -> bool:
    checks = [pr.check] + ([] if pr.landed is None else [pr.landed.check])
    reviews = [pr.review] + ([] if pr.landed is None else [pr.landed.review])
    good_checks = all(m is None or m.value in CHECK_VALUES for m in checks)
    good_reviews = all(m is None or (pr.needs_review and m.value in REVIEW_VALUES) for m in reviews)
    return good_checks and good_reviews


def _pr_type_ok(pr: Pr, bounds: Bounds) -> bool:
    frozen = pr.landed is None or pr == Pr(pr.needs_review, landed=pr.landed)
    policies = [] if pr.intent is None else [pr.intent.policy]
    policies += [] if pr.landed is None else [pr.landed.policy]
    return 0 <= pr.h < bounds.heads and frozen and _marks_ok(pr) and all(p in bounds.policies for p in policies)


def type_ok(state: State, bounds: Bounds) -> bool:
    shape = len(state.prs) == bounds.prs and 0 <= state.ext <= bounds.base_pushes
    return shape and state.policy in bounds.policies and all(_pr_type_ok(pr, bounds) for pr in state.prs)


def violated(state: State, bounds: Bounds) -> tuple[str, ...]:
    """Tên invariant `state` vi phạm (rỗng = giữ hết). Invariant đọc ảnh chụp `landed` của PR đã vào nhánh đích."""
    out = [] if type_ok(state, bounds) else ["TYPE_OK"]
    landed = [(pr.needs_review, pr.landed) for pr in state.prs if pr.landed is not None]
    if any(snap.check != Mark("pass", True) for _, snap in landed):
        out.append("INV_HEAD")
    if any(needs and snap.review != Mark("ok", True) for needs, snap in landed):
        out.append("INV_REVIEW")
    if any(snap.policy == "strict" and snap.behind for _, snap in landed):
        out.append("INV_STRICT")
    return tuple(out)


@dataclass
class Run:
    """Kết quả một lần duyệt. `states`/`edges`/`depth` đếm tới lúc dừng (hết không gian, hoặc gặp vi phạm đầu tiên)."""

    initial: int
    states: int
    edges: int
    depth: int
    violation: tuple[str, ...]
    trace: list[Step]
    stuck: int  # số trạng thái mà có PR chưa vào không còn đường nào để vào; -1 = không tính


class _Graph:
    """Đồ thị trạng thái đã duyệt: chỉ số trạng thái, cha + nhãn bước (dựng trace), cạnh (tính khả năng hoàn tất)."""

    def __init__(self, keep_edges: bool) -> None:
        self.index: dict[State, int] = {}
        self.order: list[State] = []
        self.parent = array("q")
        self.label: list[str] = []
        self.depth = array("q")
        self.keep_edges = keep_edges
        self.src = array("q")
        self.dst = array("q")
        self.edges = 0

    def add(self, state: State, parent: int, label: str) -> bool:
        if state in self.index:
            return False
        self.index[state] = len(self.order)
        self.order.append(state)
        self.parent.append(parent)
        self.label.append(label)
        self.depth.append(0 if parent < 0 else self.depth[parent] + 1)
        return True

    def edge(self, a: int, b: State) -> None:
        self.edges += 1
        if self.keep_edges:
            self.src.append(a)
            self.dst.append(self.index[b])

    def trace(self, i: int) -> list[Step]:
        out: list[Step] = []
        while i >= 0:
            out.append((self.label[i], self.order[i]))
            i = self.parent[i]
        return out[::-1]


def explore(bounds: Bounds, variant: Variant, liveness: bool = False) -> Run:
    """BFS toàn bộ không gian hữu hạn; dừng ở trạng thái vi phạm đầu tiên (trace ngắn nhất, như TLC mặc định)."""
    graph = _Graph(liveness)
    queue: deque[int] = deque()
    for state in initial_states(bounds):
        graph.add(state, -1, "init")
        queue.append(len(graph.order) - 1)
    found = -1
    while queue and found < 0:
        i = queue.popleft()
        if violated(graph.order[i], bounds):
            found = i
            break
        for label, nxt in successors(graph.order[i], bounds, variant):
            if graph.add(nxt, i, label):
                queue.append(len(graph.order) - 1)
            graph.edge(i, nxt)
    stuck = _stuck(graph) if liveness and found < 0 else -1
    trace = graph.trace(found) if found >= 0 else []
    violation = violated(graph.order[found], bounds) if found >= 0 else ()
    depth = max(graph.depth) if graph.order else 0
    return Run(len(initial_states(bounds)), len(graph.order), graph.edges, depth, violation, trace, stuck)


def _reverse(graph: _Graph) -> tuple[array[int], array[int]]:
    """Cạnh ngược dạng CSR: tiền tố `start` theo đích, `came` = nguồn."""
    n = len(graph.order)
    start = array("q", [0] * (n + 1))
    for b in graph.dst:
        start[b + 1] += 1
    for k in range(n):
        start[k + 1] += start[k]
    fill = array("q", start)
    came = array("q", [0] * len(graph.src))
    for a, b in zip(graph.src, graph.dst, strict=True):
        came[fill[b]] = a
        fill[b] += 1
    return start, came


def _can_land(graph: _Graph, start: array[int], came: array[int], i: int) -> bytearray:
    """Trạng thái từ đó PR `i` còn đường vào nhánh đích (EF landed, duyệt ngược từ các trạng thái PR đã vào)."""
    seen = bytearray(len(graph.order))
    queue = deque(k for k, s in enumerate(graph.order) if s.prs[i].landed is not None)
    for k in queue:
        seen[k] = 1
    while queue:
        b = queue.popleft()
        for a in came[start[b] : start[b + 1]]:
            if not seen[a]:
                seen[a] = 1
                queue.append(a)
    return seen


def _stuck(graph: _Graph) -> int:
    start, came = _reverse(graph)
    can = [_can_land(graph, start, came, i) for i in range(len(graph.order[0].prs))] if graph.order else []
    return sum(1 for k in range(len(graph.order)) if not all(c[k] for c in can))


def _mark_json(mark: Mark | None) -> dict[str, Any] | None:
    return None if mark is None else mark._asdict()


def _pr_json(pr: Pr) -> dict[str, Any]:
    out = {**pr._asdict(), "check": _mark_json(pr.check), "review": _mark_json(pr.review)}
    out["intent"] = None if pr.intent is None else pr.intent._asdict()
    if pr.landed is not None:
        snap = pr.landed
        out["landed"] = {**snap._asdict(), "check": _mark_json(snap.check), "review": _mark_json(snap.review)}
    return out


def render(state: State) -> dict[str, Any]:
    """Trạng thái → JSON (trace phản ví dụ)."""
    return {"ext": state.ext, "policy": state.policy, "prs": [_pr_json(pr) for pr in state.prs]}


def _mark_of(data: Mapping[str, Any] | None) -> Mark | None:
    return None if data is None else Mark(str(data["value"]), bool(data["fresh"]))


def _pr_of(data: Mapping[str, Any]) -> Pr:
    intent, snap = data["intent"], data["landed"]
    return Pr(
        bool(data["needs_review"]),
        int(data["h"]),
        bool(data["behind"]),
        _mark_of(data["check"]),
        _mark_of(data["review"]),
        None if intent is None else Intent(bool(intent["fresh"]), str(intent["policy"])),
        None
        if snap is None
        else Landed(_mark_of(snap["check"]), _mark_of(snap["review"]), bool(snap["behind"]), str(snap["policy"])),
    )


def from_json(data: Mapping[str, Any]) -> State:
    return State(int(data["ext"]), str(data["policy"]), tuple(_pr_of(p) for p in data["prs"]))


def replay(steps: Sequence[Mapping[str, Any]], bounds: Bounds, variant: Variant) -> State:
    """Phát lại trace đã lưu, độc lập với BFS: bước đầu là trạng thái đầu hợp lệ; mỗi bước sau phải bật ở trạng thái
    trước và cho đúng trạng thái đã ghi. Trả trạng thái cuối."""
    if not steps or steps[0].get("action") != "init":
        raise ReplayError("trace phải bắt đầu bằng bước `init`")
    state = from_json(steps[0]["state"])
    if state not in initial_states(bounds):
        raise ReplayError("trạng thái `init` không thuộc tập trạng thái đầu")
    for n, step in enumerate(steps[1:], 1):
        moves = dict(successors(state, bounds, variant))
        action = str(step.get("action"))
        if action not in moves:
            raise ReplayError(f"bước {n}: `{action}` không bật")
        if moves[action] != from_json(step["state"]):
            raise ReplayError(f"bước {n}: trạng thái ghi lệch trạng thái tính lại")
        state = moves[action]
    return state
