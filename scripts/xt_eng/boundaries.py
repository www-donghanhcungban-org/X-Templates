"""Kiểm ranh giới domain/policy/I/O của `scripts/` và `.claude/hooks/` (T-5404, SPEC-deterministic-engineering, lớp kiến
trúc). Chỉ stdlib, chỉ dùng trong repo khung, chỉ báo cáo (D-800): `check` luôn exit 0 kể cả khi có vi phạm; T-5423 mới
nối vào cổng. Dùng lại đồ thị của `import_graph` (T-5403), không có bộ phân tích thứ hai.

Luật nằm trong `docs/ops/architecture-baseline.json`, cạnh phần đồ thị, ở ba khoá cấp cao (mỗi phần tử một dòng):
- `boundary_zones`: `{zone, path}` theo thứ tự; `path` là mẫu glob (`fnmatch`) trên đường dẫn tương đối repo, mẫu khớp
  đầu tiên quyết định vùng của tệp; tệp không khớp mẫu nào không thuộc vùng nào.
- `boundary_rules`: `{id, from, to, reason}` cấm cạnh có hướng từ vùng `from` (hoặc `*` = mọi tệp) tới vùng `to`; cạnh giữa
  hai tệp cùng vùng không bao giờ vi phạm. Mọi loại cạnh của `import_graph` đều tính (kể cả `typing`: cách hiểu chặt hơn).
- `boundary_exceptions`: `{rule, src, dst, reason, owner, remove_when}` cho phép đúng một cạnh có hướng `src -> dst` của
  một quy tắc, bất kể loại cạnh; mỗi ngoại lệ phải có lý do, chủ và điều kiện xoá (không rỗng). Ngoại lệ mà cạnh đã hết
  là tin tốt (`stale`, không tính vào `total`); ngoại lệ không hợp lệ hoặc mới so với `--base` tính vào `total`.

Vi phạm trả về đúng cạnh gây ra: quy tắc, tệp nguồn, tệp đích và các loại cạnh. `import_graph baseline` ghi lại cả tệp từ
đồ thị và bỏ ba khoá luật trên; khi đó `check` thoát 2 (thiếu khoá) thay vì lặng lẽ không kiểm."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from xt_eng import import_graph as ig

ZONES_KEY: Final = "boundary_zones"
RULES_KEY: Final = "boundary_rules"
EXCEPTIONS_KEY: Final = "boundary_exceptions"
ANY: Final = "*"

Edge = ig.Edge
Key = tuple[str, str, str]  # (id quy tắc, nguồn, đích)


@dataclass(frozen=True)
class Rule:
    id: str
    src: str
    dst: str
    reason: str


@dataclass(frozen=True)
class Exemption:
    rule: str
    src: str
    dst: str
    reason: str
    owner: str
    remove_when: str

    @property
    def key(self) -> Key:
        return (self.rule, self.src, self.dst)


@dataclass(frozen=True)
class Policy:
    zones: tuple[tuple[str, str], ...]
    rules: tuple[Rule, ...]
    exemptions: tuple[Exemption, ...]


@dataclass(frozen=True)
class Violation:
    rule: str
    src: str
    dst: str
    kinds: tuple[str, ...]

    @property
    def key(self) -> Key:
        return (self.rule, self.src, self.dst)


@dataclass(frozen=True)
class Findings:
    """`stale` là tin tốt (ngoại lệ đã hết cạnh), không tính vào `total`."""

    violations: tuple[Violation, ...]
    invalid: tuple[str, ...]
    added: tuple[Exemption, ...]
    stale: tuple[Exemption, ...]

    @property
    def total(self) -> int:
        return len(self.violations) + len(self.invalid) + len(self.added)


def policy_from_doc(doc: Mapping[str, Any]) -> Policy:
    """Đọc luật từ đường cơ sở; thiếu khoá hoặc sai dạng → `ig.GraphError`."""
    zones = ig._rows(doc, ZONES_KEY, ("zone", "path"))
    rules = ig._rows(doc, RULES_KEY, ("id", "from", "to", "reason"))
    exemptions = ig._rows(doc, EXCEPTIONS_KEY, ("rule", "src", "dst", "reason", "owner", "remove_when"))
    return Policy(
        tuple((z, p) for z, p in zones),
        tuple(Rule(*r) for r in rules),
        tuple(Exemption(*e) for e in exemptions),
    )


def zone_of(zones: Iterable[tuple[str, str]], path: str) -> str | None:
    """Vùng của tệp: mẫu khớp đầu tiên; không khớp mẫu nào → None."""
    return next((zone for zone, glob in zones if fnmatchcase(path, glob)), None)


def violations(edges: Iterable[Edge], policy: Policy) -> tuple[Violation, ...]:
    """Mọi cạnh trái quy tắc, gộp theo (quy tắc, nguồn, đích) và sắp thứ tự; chưa trừ ngoại lệ."""
    kinds: dict[Key, set[str]] = {}
    for src, dst, kind in edges:
        src_zone, dst_zone = zone_of(policy.zones, src), zone_of(policy.zones, dst)
        for rule in policy.rules:
            if dst_zone == rule.dst and src_zone != dst_zone and rule.src in (ANY, src_zone):
                kinds.setdefault((rule.id, src, dst), set()).add(kind)
    return tuple(Violation(r, s, d, tuple(sorted(k))) for (r, s, d), k in sorted(kinds.items()))


def _blank(**fields: str) -> list[str]:
    return [name for name, value in fields.items() if not value.strip()]


def _rule_problems(policy: Policy) -> list[str]:
    names = {zone for zone, _ in policy.zones}
    out: list[str] = []
    for i, rule in enumerate(policy.rules):
        if any(r.id == rule.id for r in policy.rules[:i]):
            out.append(f"quy tắc {rule.id}: id trùng")
        out += [f"quy tắc {rule.id}: thiếu {f}" for f in _blank(id=rule.id, reason=rule.reason)]
        if rule.dst not in names or rule.src not in (*names, ANY):
            out.append(f"quy tắc {rule.id}: vùng {rule.src} -> {rule.dst} không có trong boundary_zones")
    return out


def _exemption_problems(policy: Policy) -> list[str]:
    rules = {r.id for r in policy.rules}
    out: list[str] = []
    for i, item in enumerate(policy.exemptions):
        label = f"ngoại lệ {item.rule} {item.src} -> {item.dst}"
        if item.rule not in rules:
            out.append(f"{label}: quy tắc không tồn tại")
        if any(e.key == item.key for e in policy.exemptions[:i]):
            out.append(f"{label}: trùng")
        fields = _blank(reason=item.reason, owner=item.owner, remove_when=item.remove_when)
        out += [f"{label}: thiếu {f}" for f in fields]
    return out


def evaluate(edges: Iterable[Edge], policy: Policy, base: Policy | None = None) -> Findings:
    """Vi phạm chưa có ngoại lệ, ngoại lệ không hợp lệ, ngoại lệ mới so với `base`, ngoại lệ đã hết cạnh."""
    found = violations(edges, policy)
    allowed = {e.key for e in policy.exemptions}
    live = {v.key for v in found}
    known = {e.key for e in base.exemptions} if base else {e.key for e in policy.exemptions}
    return Findings(
        tuple(v for v in found if v.key not in allowed),
        tuple(_rule_problems(policy) + _exemption_problems(policy)),
        tuple(e for e in policy.exemptions if e.key not in known),
        tuple(e for e in policy.exemptions if e.key not in live),
    )


def render(policy: Policy, edges: frozenset[Edge], found: Findings) -> str:
    reasons = {r.id: r.reason for r in policy.rules}

    def zone(path: str) -> str:
        return zone_of(policy.zones, path) or "-"

    lines = [
        f"Ranh giới: {len(policy.rules)} quy tắc, {len(policy.zones)} mẫu vùng, {len(policy.exemptions)} ngoại lệ, "
        f"{len(edges)} cạnh"
    ]
    lines += [
        f"Vi phạm {v.rule}: {v.src} ({zone(v.src)}) -> {v.dst} ({zone(v.dst)}) [{', '.join(v.kinds)}]: {reasons[v.rule]}"
        for v in found.violations
    ]
    lines += [f"Ngoại lệ không hợp lệ: {p}" for p in found.invalid]
    lines += [
        f"Ngoại lệ mới: {e.rule} {e.src} -> {e.dst} (chủ: {e.owner}; xoá khi: {e.remove_when})" for e in found.added
    ]
    lines += [f"Ngoại lệ có thể xoá (cạnh đã hết): {e.rule} {e.src} -> {e.dst}" for e in found.stale]
    if found.total == 0:
        lines.append("Không có vi phạm ranh giới cần báo.")
    return "\n".join(lines) + "\n"


def _load(path: Path) -> Policy:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise ig.GraphError("đường cơ sở phải là object")
    return policy_from_doc(doc)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.boundaries", description="Kiểm ranh giới domain/policy/I/O (T-5404).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check", help="đối chiếu đồ thị hiện tại với luật (chỉ báo cáo)")
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--file", type=Path, help=f"tệp luật (mặc định <repo>/{ig.BASELINE})")
    p.add_argument("--base", type=Path, help="tệp luật cũ để phát hiện ngoại lệ mới (vd. bản ở nhánh đích)")
    args = ap.parse_args(argv)
    repo = args.repo.resolve()
    try:
        policy = _load(args.file or repo / ig.BASELINE)
        base = _load(args.base) if args.base else None
    except (OSError, ValueError) as exc:
        print(f"LỖI: không đọc được luật ranh giới ({type(exc).__name__})", file=sys.stderr)
        return 2
    graph = ig.analyse(ig.collect(repo))
    print(render(policy, graph.edges, evaluate(graph.edges, policy, base)), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
