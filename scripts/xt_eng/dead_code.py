"""Kiểm kê định nghĩa không còn người gọi, API đánh dấu lỗi thời, entrypoint CLI và caller động (T-5406, SPEC-
deterministic-engineering, lớp cấu trúc mã). Chỉ stdlib, chỉ dùng trong repo khung, chỉ báo cáo (D-800): `report` luôn
exit 0 kể cả khi có ứng viên, không bao giờ sửa hay xoá tệp; exit 2 khi không có thư mục `scripts/`.

Phạm vi: định nghĩa cấp mô-đun (`def`, `class`, hằng IN HOA) của mọi `.py` dưới `scripts/` và `.claude/hooks/`
(`import_graph.collect`, `xt_guard_profile.top_level_definitions`, dùng lại). Một định nghĩa có bốn loại tham chiếu:
- `internal`: tên được đọc ngoài thân chính nó, cùng tệp; `import`: `.tên` hoặc `from … import tên` ở tệp khác (khớp theo
  tên, không giải phạm vi, nên tên trùng chỉ làm kết quả thận trọng hơn, không bao giờ nới);
- `string`: hằng chuỗi bằng tên (hoặc đường dẫn chấm có thành phần cuối bằng tên) — `getattr(m, "tên")`, bảng lệnh, `_xd("tên")`,
  `patch.object(m, "tên")`; `text`: có trong `xt.yaml`, workflow, `.claude/settings.json`, `scripts/*.sh`, `.claude/**/*.md`;
- `test`: dùng ở `tests/` hoặc `tests_e2e/` (`.tên`, import, chuỗi; tên trần không tính vì là biến cục bộ).
Trạng thái (chỉ định nghĩa không có `internal`/`import` mới có): `decorated` (có decorator, bộ đăng ký giữ nó),
`dynamic-caller` (chỉ có `string`/`text`: caller động, giữ), `test-only` (chỉ test dùng), `dynamic-risk` (không ai dùng
nhưng tệp hoặc tệp nhập nó có tra cứu tên động — xem Site), `safe` (không có tham chiếu nào, không có tra cứu động chạm
tới). Ứng viên xoá = `safe` + `dynamic-risk` + `test-only`; chỉ `safe` là ứng viên cơ học. Không tính dây chuyền: định nghĩa
chỉ được gọi bởi một định nghĩa `safe` khác vẫn là `used` cho tới khi người xoá lượt đầu và chạy lại.

Site (tra cứu động): `getattr`/`hasattr`/`setattr`/`delattr` với tên không phải hằng chuỗi, `globals()`, `import_module`/
`__import__` với tên không phải hằng, và bộ nạp theo đường tệp (`exec`, `eval`, `spec_from_file_location`, `exec_module`,
`runpy`). Bộ nạp không biết tên mô-đun đích nên chỉ được ghi lại để người rà.

Entrypoint: tệp phân loại `public-entrypoint` (`typecheck_scope.classify`) kèm nơi nhắc tên script (khớp tên tệp
`.py`, không chứng minh lệnh có chạy): `text` (tệp cấu hình/tài liệu), `string` (chuỗi không phải docstring trong mã
production, vd tên script cho subprocess), `test`. Tệp không phải entrypoint mà không tệp nào
(kể cả test) nhập qua đồ thị import (`import_graph.Collector`, không khớp theo tên thuộc tính/chuỗi) và không ai gọi theo tên
là `orphan`. Bảng lệnh (`dict` tên → hàm, `set_defaults(fn=…)`) là phép đọc tên (`Name` Load) bình thường
nên hàm trong bảng luôn là `internal`.

API lỗi thời: định nghĩa có decorator `deprecated`, docstring hoặc ghi chú ngay phía trên chứa `deprecated`, `obsolete`,
`legacy`, `lỗi thời`, `ngừng dùng`, hoặc thân gọi `warnings.warn` với `DeprecationWarning`/`PendingDeprecationWarning`/
`FutureWarning`; kèm trạng thái tham chiếu để thấy mã còn dùng hay không."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt_guard_profile
from xt_eng import import_graph as ig
from xt_eng import typecheck_scope as ts

SCHEMA: Final = 1
TEST_ROOTS: Final = ("tests", "tests_e2e")
TEXT_GLOBS: Final = ("xt.yaml", ".github/**/*.yml", ".claude/settings.json", "scripts/*.sh", ".claude/**/*.md")
UNTRACKED_DIRS: Final = (
    (".claude", "worktrees"),
)  # bị gitignore: bản sao cục bộ, không phải nguồn tham chiếu (AUD-HAR-1037)
SAFE: Final = "safe"
DYNAMIC_RISK: Final = "dynamic-risk"
TEST_ONLY: Final = "test-only"
DYNAMIC_CALLER: Final = "dynamic-caller"
DECORATED: Final = "decorated"
USED: Final = "used"
REMOVAL: Final = (SAFE, DYNAMIC_RISK, TEST_ONLY)
LOOKUPS: Final = frozenset({"getattr", "hasattr", "setattr", "delattr"})
LOADERS: Final = frozenset({"exec", "eval", "spec_from_file_location", "exec_module", "run_path", "run_module"})
WARN_CATEGORIES: Final = frozenset({"DeprecationWarning", "PendingDeprecationWarning", "FutureWarning"})
MARKER_RE: Final = re.compile(r"deprecated|obsolete|legacy|lỗi thời|ngừng dùng", re.IGNORECASE)
DOTTED_RE: Final = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+")
TOKEN_RE: Final = re.compile(r"[A-Za-z_]\w*")
CODE_RE: Final = re.compile(r"\bimport\b|\w\(")
SCRIPT_RE: Final = re.compile(r"[\w./-]+\.py")
STRING_MAX: Final = 200
SHOW_MAX: Final = 3

Parsed = Mapping[str, ast.Module | str]
Index = Mapping[str, frozenset[str]]


@dataclass(frozen=True)
class Uses:
    """Số lần dùng theo tên trong một cây AST: `loads` (Name Load), `attrs` (`.tên`, tên nhập), `strs` (hằng chuỗi)."""

    loads: Counter[str]
    attrs: Counter[str]
    strs: Counter[str]


@dataclass(frozen=True)
class Item:
    path: str
    name: str
    kind: str  # function | class | constant
    line: int
    end_line: int
    node: ast.stmt


@dataclass(frozen=True)
class Candidate:
    path: str
    name: str
    kind: str
    line: int
    end_line: int
    status: str
    refs: tuple[str, ...]  # `loại:đường dẫn` của nơi tham chiếu, đã sắp thứ tự


@dataclass(frozen=True)
class Site:
    path: str
    line: int
    via: str
    expr: str


@dataclass(frozen=True)
class Entrypoint:
    path: str
    main_block: bool
    callers: tuple[str, ...]  # `loại:đường dẫn`


@dataclass(frozen=True)
class Marker:
    path: str
    name: str
    line: int
    why: str
    status: str  # `used` hoặc trạng thái ứng viên
    refs: tuple[str, ...]


@dataclass(frozen=True)
class Inventory:
    files: int
    definitions: int
    candidates: tuple[Candidate, ...]
    kept: tuple[Candidate, ...]  # decorated và dynamic-caller: không phải ứng viên xoá
    sites: tuple[Site, ...]
    entrypoints: tuple[Entrypoint, ...]
    orphans: tuple[str, ...]
    markers: tuple[Marker, ...]
    tests_unparsed: int

    def count(self, status: str) -> int:
        return sum(c.status == status for c in self.candidates + self.kept)


@dataclass(frozen=True)
class World:
    """Chỉ mục toàn repo: tệp production → Uses, và tên → tệp dùng nó theo từng loại."""

    prod: Mapping[str, Uses]
    prod_attrs: Index
    prod_strs: Index
    tests: Index
    text: Index
    exposed: frozenset[str]


class ScopeError(ValueError):
    """Không có thư mục `scripts/` để kiểm kê."""


def string_keys(value: str) -> list[str]:
    """Tên mà hằng chuỗi có thể chỉ tới: chính nó nếu là định danh, thành phần cuối nếu là đường dẫn chấm, mọi định danh
    nếu chuỗi giống mã (có `import` hoặc lời gọi `tên(`, vd đoạn `python -c`); chuỗi dài hơn `STRING_MAX` bỏ qua."""
    if len(value) > STRING_MAX:
        return []
    if value.isidentifier():
        return [value]
    if DOTTED_RE.fullmatch(value):
        return [value.rsplit(".", 1)[-1]]
    return TOKEN_RE.findall(value) if CODE_RE.search(value) else []


def strings_in(root: ast.AST) -> list[str]:
    """Hằng chuỗi trong cây, trừ docstring (nhắc tên trong lời văn không phải nơi gọi). `ast.walk` duyệt cha trước con
    nên docstring đã được ghi nhận khi tới hằng."""
    docs: set[int] = set()
    out: list[str] = []
    for node in ast.walk(root):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docs.add(id(first.value))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            out.append(node.value)
    return out


def uses_of(root: ast.AST) -> Uses:
    loads: Counter[str] = Counter()
    attrs: Counter[str] = Counter()
    for node in ast.walk(root):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            loads[node.id] += 1
        elif isinstance(node, ast.Attribute):
            attrs[node.attr] += 1
        elif isinstance(node, ast.ImportFrom):
            attrs.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            attrs.update(part for a in node.names for part in a.name.split("."))
    return Uses(loads, attrs, Counter(key for s in strings_in(root) for key in string_keys(s)))


def constant_items(path: str, tree: ast.Module) -> list[Item]:
    out: list[Item] = []
    for node in tree.body:
        targets = (
            node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        )
        out += [
            Item(path, t.id, "constant", node.lineno, node.end_lineno or node.lineno, node)
            for t in targets
            if isinstance(t, ast.Name) and t.id.isupper()
        ]
    return out


def items_of(path: str, tree: ast.Module) -> list[Item]:
    funcs = [
        Item(
            path,
            d.name,
            "class" if isinstance(d, ast.ClassDef) else "function",
            min([d.lineno, *(x.lineno for x in d.decorator_list)]),
            d.end_lineno or d.lineno,
            d,
        )
        for d in xt_guard_profile.top_level_definitions(tree)
    ]
    return sorted(funcs + constant_items(path, tree), key=lambda i: (i.line, i.name))


def invert(per_file: Mapping[str, Counter[str]]) -> dict[str, frozenset[str]]:
    out: dict[str, set[str]] = {}
    for path, counter in per_file.items():
        for name in counter:
            out.setdefault(name, set()).add(path)
    return {name: frozenset(paths) for name, paths in out.items()}


def parse_tree(repo: Path, roots: Iterable[str]) -> dict[str, ast.Module | str]:
    out: dict[str, ast.Module | str] = {}
    for root in roots:
        for path in sorted((repo / root).rglob("*.py")):
            if "__pycache__" in path.parts or path.is_symlink() or not path.is_file():
                continue
            tree, reason = xt_guard_profile.parse_python(path)
            out[path.relative_to(repo).as_posix()] = reason if tree is None else tree
    return out


def text_files(repo: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for pattern in TEXT_GLOBS:
        for path in sorted(repo.glob(pattern)):
            parts = path.relative_to(repo).parts
            if any(parts[: len(skip)] == skip for skip in UNTRACKED_DIRS):
                continue
            try:
                out[path.relative_to(repo).as_posix()] = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
    return out


def lookup_site(node: ast.Call, via: str) -> str | None:
    """Biểu thức tên của một tra cứu động chưa giải được; None khi lời gọi không phải tra cứu động hoặc tên là hằng."""
    if via in LOOKUPS:
        arg = node.args[1] if len(node.args) > 1 else None
    elif via in ig.DYNAMIC_CALLS:
        arg = ig.call_target(node)
    else:
        return "" if via in LOADERS or (via == "globals" and not node.args) else None
    resolved = isinstance(arg, ast.Constant) and isinstance(arg.value, str) and not arg.value.startswith(".")
    if resolved:
        return None
    return ig.NO_ARG if arg is None else ast.unparse(arg)[: ig.EXPR_MAX]


def sites_of(path: str, tree: ast.Module) -> list[Site]:
    out: list[Site] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            via = ig.call_name(node.func)
            expr = lookup_site(node, via)
            if expr is not None:
                out.append(Site(path, node.lineno, via, expr))
    return out


def exposed_paths(sites: Iterable[Site], edges: Iterable[ig.Edge]) -> frozenset[str]:
    """Tệp có tra cứu tên động và mọi tệp nó nhập: tên trong đó có thể bị tra theo chuỗi lúc chạy."""
    sited = {s.path for s in sites if s.via not in LOADERS}
    return frozenset(sited | {dst for src, dst, _ in edges if src in sited})


def script_tokens(text: str) -> set[str]:
    return set(SCRIPT_RE.findall(text))


def names_script(token: str, rel: str) -> bool:
    """Token đường dẫn `.py` trong văn bản chỉ tới tệp `rel`: khớp hậu tố đường dẫn, hoặc cùng tên tệp với tệp cấp gốc."""
    parent, _, base = rel.rpartition("/")
    if token == rel or token.endswith(f"/{rel}"):
        return True
    return parent in ig.ROOTS and token.rsplit("/", 1)[-1] == base


def callers_of(rel: str, sources: Mapping[str, tuple[str, set[str]]]) -> tuple[str, ...]:
    """`loại:đường dẫn` của mọi nguồn (loại, tập token script) có nhắc tới `rel`, trừ chính nó."""
    return tuple(
        sorted(
            f"{kind}:{src}"
            for src, (kind, tokens) in sources.items()
            if src != rel and any(names_script(t, rel) for t in tokens)
        )
    )


def script_sources(
    texts: Mapping[str, str], prod: Mapping[str, ast.Module | str], tests: Mapping[str, ast.Module | str]
) -> dict[str, tuple[str, set[str]]]:
    out: dict[str, tuple[str, set[str]]] = {src: ("text", script_tokens(t)) for src, t in texts.items()}
    for kind, trees in (("string", prod), ("test", tests)):
        for src, tree in trees.items():
            if isinstance(tree, ast.Module):
                out[src] = (kind, {tok for s in strings_in(tree) for tok in script_tokens(s)})
    return out


def marker_why(item: Item, lines: Sequence[str]) -> str:
    """Lý do định nghĩa bị đánh dấu (decorator, docstring, `warn`, ghi chú phía trên); rỗng khi không có."""
    node = item.node
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        if any(ig.call_name(d.func if isinstance(d, ast.Call) else d) == "deprecated" for d in node.decorator_list):
            return "decorator deprecated"
        if MARKER_RE.search(ast.get_docstring(node) or ""):
            return "docstring"
        if any(warns_deprecated(n) for n in ast.walk(node)):
            return "warnings.warn"
    above = []
    index = item.line - 2
    while 0 <= index < len(lines) and lines[index].lstrip().startswith("#"):
        above.append(lines[index])
        index -= 1
    return "ghi chú phía trên" if MARKER_RE.search("\n".join(above)) else ""


def warns_deprecated(node: ast.AST) -> bool:
    if not (isinstance(node, ast.Call) and ig.call_name(node.func) == "warn"):
        return False
    return any(isinstance(n, ast.Name) and n.id in WARN_CATEGORIES for a in node.args for n in ast.walk(a))


def refs_of(world: World, item: Item, own: Uses, whole: Uses) -> dict[str, frozenset[str]]:
    """Nơi tham chiếu `item` theo từng loại; trong chính tệp chỉ tính phần ngoài thân của nó."""
    name = item.name
    mine = {item.path} if whole.loads[name] > own.loads[name] or whole.attrs[name] > own.attrs[name] else set()
    strs = world.prod_strs.get(name, frozenset())
    if whole.strs[name] <= own.strs[name]:
        strs = strs - {item.path}
    return {
        "internal": frozenset(mine),
        "import": world.prod_attrs.get(name, frozenset()) - {item.path},
        "string": strs,
        "text": world.text.get(name, frozenset()),
        "test": world.tests.get(name, frozenset()),
    }


def status_of(refs: Mapping[str, frozenset[str]], item: Item, exposed: bool) -> str:
    if refs["internal"] or refs["import"]:
        return USED
    if isinstance(item.node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and item.node.decorator_list:
        return DECORATED
    if refs["string"] or refs["text"]:
        return DYNAMIC_CALLER
    if refs["test"]:
        return TEST_ONLY
    return DYNAMIC_RISK if exposed else SAFE


def flat_refs(refs: Mapping[str, frozenset[str]]) -> tuple[str, ...]:
    return tuple(sorted(f"{kind}:{p}" for kind, paths in refs.items() for p in paths))


def judge(world: World, items: Iterable[Item], lines: Sequence[str]) -> tuple[list[Candidate], list[Marker]]:
    """Trạng thái từng định nghĩa của MỘT tệp: ứng viên (mọi trạng thái trừ used) và định nghĩa bị đánh dấu."""
    cands: list[Candidate] = []
    marks: list[Marker] = []
    for item in items:
        refs = refs_of(world, item, uses_of(item.node), world.prod[item.path])
        status = status_of(refs, item, item.path in world.exposed)
        found = flat_refs(refs)
        if status != USED:
            cands.append(Candidate(item.path, item.name, item.kind, item.line, item.end_line, status, found))
        if why := marker_why(item, lines):
            marks.append(Marker(item.path, item.name, item.line, why, status, found))
    return cands, marks


def read_lines(repo: Path, rel: str) -> list[str]:
    try:
        return (repo / rel).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def entrypoint_rows(
    entries: Iterable[ts.Entry], mains: Mapping[str, bool], sources: Mapping[str, tuple[str, set[str]]]
) -> list[Entrypoint]:
    return [Entrypoint(e.path, mains[e.path], callers_of(e.path, sources)) for e in entries if e.kind == ts.ENTRYPOINT]


def test_edges(prod: Parsed, tests: Parsed) -> set[ig.Edge]:
    """Cạnh import từ tệp test tới tệp production, cùng `import_graph.Collector` (cùng cách giải `import`, `from … import`,
    `import_module` hằng chuỗi). Test không thuộc hai gốc của đồ thị nên coi như mô-đun cấp gốc `scripts` (tên = tên tệp,
    không gói): import tương đối trong test không giải được. Test không phân tích được bị bỏ."""
    index: ig.Index = {root: {} for root in ig.ROOTS}
    for path in prod:
        if mod := ig.locate(path):
            index[mod.root][mod.name] = mod.path
    edges: set[ig.Edge] = set()
    for path, tree in tests.items():
        if isinstance(tree, ast.Module):
            collector = ig.Collector(ig.Module(path, ig.ROOTS[0], Path(path).stem, ""), index)
            collector.visit(tree)
            edges |= collector.edges
    return edges


def orphan_paths(
    entries: Iterable[ts.Entry], edges: Iterable[ig.Edge], sources: Mapping[str, tuple[str, set[str]]]
) -> list[str]:
    """Tệp không phải entrypoint, không phải `__init__`, không tệp nào (kể cả test) nhập qua đồ thị import (`edges` đã gộp
    cạnh của test) và không ai nhắc tên script. Không khớp theo tên thuộc tính/chuỗi: `search`, `pack` xuất hiện ở test
    không làm mô-đun cùng tên thành có người nhập (AUD-HAR-1042)."""
    imported = {dst for _, dst, _ in edges}
    out: list[str] = []
    for e in entries:
        if e.kind == ts.ENTRYPOINT or Path(e.path).stem == "__init__" or e.path in imported:
            continue
        if not callers_of(e.path, sources):
            out.append(e.path)
    return out


def scan(repo: Path) -> Inventory:
    if not (repo / "scripts").is_dir():
        raise ScopeError("không có thư mục scripts/")
    prod = ig.collect(repo)
    tests = parse_tree(repo, TEST_ROOTS)
    texts = text_files(repo)
    trees = {p: t for p, t in prod.items() if isinstance(t, ast.Module)}
    test_trees = {p: t for p, t in tests.items() if isinstance(t, ast.Module)}
    graph = ig.analyse(prod)
    sites = sorted((s for p, t in trees.items() for s in sites_of(p, t)), key=lambda s: (s.path, s.line, s.via, s.expr))
    test_uses = {p: uses_of(t) for p, t in test_trees.items()}
    prod_uses = {p: uses_of(t) for p, t in trees.items()}
    text_tokens = {p: Counter(TOKEN_RE.findall(t)) for p, t in texts.items()}
    world = World(
        prod_uses,
        invert({p: u.attrs for p, u in prod_uses.items()}),
        invert({p: u.strs for p, u in prod_uses.items()}),
        invert({p: u.attrs + u.strs for p, u in test_uses.items()}),
        invert(text_tokens),
        exposed_paths(sites, graph.edges),
    )
    sources = script_sources(texts, prod, tests)
    entries = [ts.classify(p, t) for p, t in sorted(prod.items())]
    cands, marks = judge_all(repo, world, trees)
    return Inventory(
        len(prod),
        sum(len(items_of(p, t)) for p, t in trees.items()),
        tuple(c for c in cands if c.status in REMOVAL),
        tuple(c for c in cands if c.status not in REMOVAL),
        tuple(sites),
        tuple(entrypoint_rows(entries, {p: ts.has_main(t) for p, t in prod.items()}, sources)),
        tuple(orphan_paths(entries, graph.edges | test_edges(prod, tests), sources)),
        tuple(marks),
        sum(isinstance(t, str) for t in tests.values()),
    )


def judge_all(repo: Path, world: World, trees: Mapping[str, ast.Module]) -> tuple[list[Candidate], list[Marker]]:
    cands: list[Candidate] = []
    marks: list[Marker] = []
    for path, tree in trees.items():
        c, m = judge(world, items_of(path, tree), read_lines(repo, path))
        cands += c
        marks += m
    return cands, marks


def shown(refs: Sequence[str]) -> str:
    more = f" (+{len(refs) - SHOW_MAX})" if len(refs) > SHOW_MAX else ""
    return ", ".join(refs[:SHOW_MAX]) + more if refs else "không có"


def render(inv: Inventory) -> str:
    by = {s: [c for c in inv.candidates if c.status == s] for s in REMOVAL}
    lines = [
        f"Kiểm kê mã chết: {inv.files} tệp, {inv.definitions} định nghĩa cấp mô-đun, {len(inv.candidates)} ứng viên xoá "
        f"({', '.join(f'{s} {len(v)}' for s, v in by.items())}); giữ vì caller động {inv.count(DYNAMIC_CALLER)}, "
        f"vì decorator {inv.count(DECORATED)} (chế độ báo cáo, exit 0)"
    ]
    for status, rows in by.items():
        lines.append(f"{status} ({len(rows)}):")
        lines += [f"  {c.path}:{c.line} {c.name} [{c.kind}] tham chiếu: {shown(c.refs)}" for c in rows]
    lines.append(f"Tra cứu động ({len(inv.sites)}):")
    lines += [f"  {s.path}:{s.line} {s.via}({s.expr})" for s in inv.sites]
    lines.append(f"Entrypoint ({len(inv.entrypoints)}):")
    lines += [
        f"  {e.path} {'có __main__' if e.main_block else 'không có __main__'}; nơi nhắc tên {len(e.callers)}: {shown(e.callers)}"
        for e in inv.entrypoints
    ]
    lines.append(f"Tệp mồ côi ({len(inv.orphans)}):")
    lines += [f"  {p}" for p in inv.orphans]
    lines.append(f"Dấu hiệu API lỗi thời ({len(inv.markers)}):")
    lines += [
        f"  {m.path}:{m.line} {m.name} ({m.why}) trạng thái {m.status}; tham chiếu {len(m.refs)}" for m in inv.markers
    ]
    if inv.tests_unparsed:
        lines.append(f"Test không phân tích được, bị bỏ qua: {inv.tests_unparsed}")
    return "\n".join(lines) + "\n"


def to_doc(inv: Inventory) -> dict[str, Any]:
    def cand(c: Candidate) -> dict[str, Any]:
        return {
            "path": c.path,
            "name": c.name,
            "kind": c.kind,
            "line": c.line,
            "end_line": c.end_line,
            "status": c.status,
            "refs": list(c.refs),
        }

    return {
        "schema": SCHEMA,
        "task": "T-5406",
        "files": inv.files,
        "definitions": inv.definitions,
        "candidates": [cand(c) for c in inv.candidates],
        "kept": [cand(c) for c in inv.kept],
        "sites": [{"path": s.path, "line": s.line, "via": s.via, "expr": s.expr} for s in inv.sites],
        "entrypoints": [
            {"path": e.path, "main_block": e.main_block, "callers": list(e.callers)} for e in inv.entrypoints
        ],
        "orphans": list(inv.orphans),
        "markers": [
            {"path": m.path, "name": m.name, "line": m.line, "why": m.why, "status": m.status, "refs": list(m.refs)}
            for m in inv.markers
        ],
        "tests_unparsed": inv.tests_unparsed,
    }


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.dead_code", description="Kiểm kê mã chết và API lỗi thời (T-5406).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("report", help="in kiểm kê (chỉ báo cáo)")
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--json", action="store_true", help="in JSON ổn định thay cho văn bản")
    args = ap.parse_args(argv)
    try:
        inv = scan(args.repo.resolve())
    except ScopeError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(to_doc(inv), ensure_ascii=False, indent=1) if args.json else render(inv), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
