"""Đồ thị import của `scripts/` và `.claude/hooks/` (T-5403, SPEC-deterministic-engineering, lớp kiến trúc). Chỉ stdlib,
chỉ dùng trong repo khung, chỉ báo cáo (D-800): `check` không bao giờ làm cổng đỏ vì lệch đường cơ sở.

Nút là tệp `.py` (đường dẫn tương đối repo). Cạnh `(nguồn, đích, loại)` chỉ có khi đích là tệp trong hai gốc trên; import
thư viện chuẩn/bên ngoài không phải cạnh. Loại cạnh: `static` (cấp mô-đun, chạy lúc nạp), `deferred` (trong hàm),
`optional` (trong thân hoặc handler của `try` có handler bắt `ImportError`, kể cả qua lớp cha; `else`/`finally` và `try`
không bắt `ImportError` giữ loại ngoài), `typing` (trong `if TYPE_CHECKING`), `dynamic` (`importlib.import_module`/
`__import__` với tên là hằng chuỗi giải được, kể cả khi đổi tên bằng `from importlib import import_module as x` hoặc
`x = importlib.import_module`). Lời gọi động mà tên không phải hằng (f-string, biến), không có đối số hoặc là tên tương đối
không giải được thành `unresolved` — ghi lại, không bỏ qua. Import tương đối và `from gói import tên` (tên là mô-đun) được
giải; `import a.b.c` chỉ tạo cạnh tới `a.b.c`, không tới `a`, `a.b` (gói cha). Cạnh tự trỏ bị bỏ. Tệp không phân tích
được vào `unparsed`. Các lời gọi `spec_from_file_location`, `runpy`, `exec` không được theo dõi.

SCC (thành phần liên thông mạnh, ≥ 2 nút) tính trên mọi cạnh giải được, kết quả là phân hoạch đã sắp thứ tự nên không
phụ thuộc thứ tự duyệt thư mục hay băm. Đường cơ sở `docs/ops/architecture-baseline.json` chỉ chứa đường dẫn tương đối
repo, không thời gian, không SHA; sinh bằng `baseline`, kiểm bằng `check` (exit 0 kể cả khi có lệch; 2 khi đường cơ sở
không đọc được)."""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt_guard_profile

SCHEMA: Final = 1
ROOTS: Final = ("scripts", ".claude/hooks")
BASELINE: Final = "docs/ops/architecture-baseline.json"
STATIC: Final = "static"
DEFERRED: Final = "deferred"
OPTIONAL: Final = "optional"
TYPING: Final = "typing"
DYNAMIC: Final = "dynamic"
DYNAMIC_CALLS: Final = frozenset({"import_module", "__import__"})
DYNAMIC_MODULES: Final = frozenset({"importlib", "builtins"})
IMPORT_ERRORS: Final = frozenset({"ImportError", "ModuleNotFoundError", "Exception", "BaseException"})
NO_ARG: Final = "<không có đối số>"
EXPR_MAX: Final = 80

Edge = tuple[str, str, str]
Triple = tuple[str, str, str]
Parsed = Mapping[str, ast.Module | str]
Index = dict[str, dict[str, str]]


class GraphError(ValueError):
    """Đường cơ sở không đọc được hoặc sai dạng."""


@dataclass(frozen=True)
class Module:
    path: str
    root: str
    name: str
    package: str  # gói chứa mô-đun (chính nó nếu là `__init__`), để giải import tương đối


@dataclass(frozen=True)
class Graph:
    modules: int
    edges: frozenset[Edge]
    sccs: tuple[tuple[str, ...], ...]
    unresolved: frozenset[Triple]
    unparsed: frozenset[tuple[str, str]]


@dataclass(frozen=True)
class Findings:
    """Lệch so với đường cơ sở. `resolved_sccs` là tin tốt, không tính vào `total`."""

    new_sccs: tuple[tuple[str, ...], ...]
    resolved_sccs: tuple[tuple[str, ...], ...]
    edges_in_scc: tuple[Edge, ...]
    new_unresolved: tuple[Triple, ...]
    new_unparsed: tuple[tuple[str, str], ...]

    @property
    def total(self) -> int:
        return len(self.new_sccs) + len(self.edges_in_scc) + len(self.new_unresolved) + len(self.new_unparsed)


def locate(path: str) -> Module | None:
    """Tên mô-đun và gói của một tệp theo gốc chứa nó; tệp ngoài hai gốc hoặc không có tên → None."""
    for root in ROOTS:
        prefix = f"{root}/"
        if path.startswith(prefix) and path.endswith(".py"):
            parts = path[len(prefix) : -len(".py")].split("/")
            is_pkg = parts[-1] == "__init__"
            if is_pkg:
                parts = parts[:-1]
            if not parts:
                return None
            name = ".".join(parts)
            return Module(path, root, name, name if is_pkg else ".".join(parts[:-1]))
    return None


def lookup(index: Index, root: str, name: str) -> str | None:
    """Tệp của mô-đun `name`: tìm ở gốc của người import trước, rồi các gốc còn lại theo thứ tự `ROOTS`."""
    for r in (root, *(x for x in ROOTS if x != root)):
        found = index.get(r, {}).get(name)
        if found:
            return found
    return None


def from_names(node: ast.ImportFrom, mod: Module) -> list[str]:
    """Tên đầy đủ có thể là mô-đun của `from … import …`: chính gói/mô-đun nguồn và `nguồn.tên` cho từng tên nhập."""
    if node.level:
        parts = mod.package.split(".") if mod.package else []
        if node.level > len(parts):  # vượt gói cấp cao nhất, hoặc mô-đun không thuộc gói: Python báo lỗi
            return []
        parts = parts[: len(parts) - (node.level - 1)]
        base = ".".join([*parts, *([node.module] if node.module else [])])
    else:
        base = node.module or ""
    return [base, *(f"{base}.{a.name}" for a in node.names if a.name != "*")]


def is_type_checking(test: ast.expr) -> bool:
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def call_name(func: ast.expr) -> str:
    if isinstance(func, ast.Name):
        return func.id
    return func.attr if isinstance(func, ast.Attribute) else ""


def call_target(node: ast.Call) -> ast.expr | None:
    """Đối số tên mô-đun của lời gọi: đối số vị trí đầu, hoặc từ khoá `name`."""
    if node.args:
        return node.args[0]
    return next((k.value for k in node.keywords if k.arg == "name"), None)


def catches_import_error(handler: ast.ExceptHandler) -> bool:
    """Handler có bắt được `ImportError` không: `except:` trần, `ImportError`/`ModuleNotFoundError` hoặc lớp cha của
    chúng (`Exception`, `BaseException`), đứng riêng hoặc trong nhóm."""
    if handler.type is None:
        return True
    named = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(call_name(n) in IMPORT_ERRORS for n in named)


def from_aliases(tree: ast.AST) -> dict[str, str]:
    """`from importlib import import_module as im` (và `builtins.__import__`): tên cục bộ → tên hàm gốc."""
    out: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and not node.level and node.module in DYNAMIC_MODULES:
            out.update({a.asname: a.name for a in node.names if a.asname and a.name in DYNAMIC_CALLS})
    return out


def assign_aliases(tree: ast.AST) -> dict[str, str]:
    """`load = importlib.import_module` hoặc `LOAD: Final = …` (hoặc tên trần): tên được gán → tên hàm gốc."""
    out: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and call_name(node.value) in DYNAMIC_CALLS:
            out.update({t.id: call_name(node.value) for t in node.targets if isinstance(t, ast.Name)})
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            if call_name(node.value) in DYNAMIC_CALLS:
                out[node.target.id] = call_name(node.value)
    return out


class Collector(ast.NodeVisitor):
    """Gom cạnh và lời gọi động chưa giải của một mô-đun, nhớ ngữ cảnh (hàm, try, TYPE_CHECKING) đang đi qua."""

    def __init__(self, mod: Module, index: Index) -> None:
        self.mod = mod
        self.index = index
        self.edges: set[Edge] = set()
        self.unresolved: set[Triple] = set()
        self.depth: Counter[str] = Counter()
        self.aliases: dict[str, str] = {}

    def visit_Module(self, node: ast.Module) -> None:
        self.aliases = {**from_aliases(node), **assign_aliases(node)}
        self.generic_visit(node)

    def kind(self) -> str:
        if self.depth["typing"]:
            return TYPING
        if self.depth["try"]:
            return OPTIONAL
        return DEFERRED if self.depth["func"] else STATIC

    def link(self, names: Iterable[str], kind: str) -> None:
        for name in names:
            found = lookup(self.index, self.mod.root, name)
            if found and found != self.mod.path:
                self.edges.add((self.mod.path, found, kind))

    def within(self, key: str, nodes: Iterable[ast.AST]) -> None:
        self.depth[key] += 1
        for node in nodes:
            self.visit(node)
        self.depth[key] -= 1

    def visit_Import(self, node: ast.Import) -> None:
        self.link((a.name for a in node.names), self.kind())

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.link(from_names(node, self.mod), self.kind())

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.within("func", ast.iter_child_nodes(node))

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.within("func", ast.iter_child_nodes(node))

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.within("func", ast.iter_child_nodes(node))

    def guarded(self, node: ast.Try | ast.TryStar) -> None:
        """Chỉ thân `try` và các handler của nó là tuỳ chọn, và chỉ khi có handler bắt được ImportError; `else`/`finally`
        không được handler bảo vệ nên giữ loại của ngữ cảnh ngoài."""
        rest: list[ast.AST] = [*node.orelse, *node.finalbody]
        if any(catches_import_error(h) for h in node.handlers):
            self.within("try", [*node.body, *node.handlers])
        else:
            rest = [*node.body, *node.handlers, *rest]
        for child in rest:
            self.visit(child)

    def visit_Try(self, node: ast.Try) -> None:
        self.guarded(node)

    def visit_TryStar(self, node: ast.TryStar) -> None:
        self.guarded(node)

    def visit_If(self, node: ast.If) -> None:
        if not is_type_checking(node.test):
            self.generic_visit(node)
            return
        self.within("typing", node.body)
        for rest in node.orelse:
            self.visit(rest)

    def visit_Call(self, node: ast.Call) -> None:
        via = call_name(node.func)
        if isinstance(node.func, ast.Name):
            via = self.aliases.get(via, via)
        if via in DYNAMIC_CALLS:
            self.dynamic(node, via)
        self.generic_visit(node)

    def dynamic(self, node: ast.Call, via: str) -> None:
        arg = call_target(node)
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and not arg.value.startswith("."):
            self.link([arg.value], DYNAMIC)
            return
        expr = NO_ARG if arg is None else ast.unparse(arg)[:EXPR_MAX]
        self.unresolved.add((self.mod.path, via, expr))


class Tarjan:
    """Tarjan lặp (không đệ quy). Kết quả không phụ thuộc thứ tự duyệt vì người gọi sắp xếp phân hoạch."""

    def __init__(self, succ: Mapping[str, Sequence[str]]) -> None:
        self.succ = succ
        self.number: dict[str, int] = {}
        self.low: dict[str, int] = {}
        self.stack: list[str] = []
        self.on_stack: set[str] = set()
        self.out: list[tuple[str, ...]] = []

    def enter(self, node: str, work: list[tuple[str, Iterator[str]]]) -> None:
        self.number[node] = self.low[node] = len(self.number)
        self.stack.append(node)
        self.on_stack.add(node)
        work.append((node, iter(self.succ[node])))

    def leave(self, node: str, work: list[tuple[str, Iterator[str]]]) -> None:
        work.pop()
        if work:
            parent = work[-1][0]
            self.low[parent] = min(self.low[parent], self.low[node])
        if self.low[node] != self.number[node]:
            return
        comp: list[str] = []
        while not comp or comp[-1] != node:
            comp.append(self.stack.pop())
            self.on_stack.discard(comp[-1])
        if len(comp) > 1:
            self.out.append(tuple(sorted(comp)))

    def run(self) -> list[tuple[str, ...]]:
        for start in sorted(self.succ):
            if start in self.number:
                continue
            work: list[tuple[str, Iterator[str]]] = []
            self.enter(start, work)
            while work:
                node, children = work[-1]
                child = next(children, None)
                if child is None:
                    self.leave(node, work)
                elif child not in self.number:
                    self.enter(child, work)
                elif child in self.on_stack:
                    self.low[node] = min(self.low[node], self.number[child])
        return sorted(self.out)


def strongly_connected(edges: Iterable[Edge]) -> tuple[tuple[str, ...], ...]:
    """Các SCC có ≥ 2 nút của đồ thị cạnh, mỗi SCC và cả danh sách đều đã sắp thứ tự."""
    adjacency: dict[str, set[str]] = {}
    for src, dst, _ in edges:
        adjacency.setdefault(src, set()).add(dst)
        adjacency.setdefault(dst, set())
    return tuple(Tarjan({n: sorted(s) for n, s in adjacency.items()}).run())


def analyse(parsed: Parsed) -> Graph:
    """Đồ thị từ `đường dẫn → cây AST` (hoặc tên lỗi nếu không phân tích được). Tệp ngoài hai gốc bị bỏ."""
    mods = [m for p in sorted(parsed) if (m := locate(p))]
    index: Index = {root: {} for root in ROOTS}
    for m in mods:
        index[m.root][m.name] = m.path
    edges: set[Edge] = set()
    unresolved: set[Triple] = set()
    unparsed: set[tuple[str, str]] = set()
    for m in mods:
        tree = parsed[m.path]
        if isinstance(tree, str):
            unparsed.add((m.path, tree))
            continue
        collector = Collector(m, index)
        collector.visit(tree)
        edges |= collector.edges
        unresolved |= collector.unresolved
    return Graph(len(mods), frozenset(edges), strongly_connected(edges), frozenset(unresolved), frozenset(unparsed))


def collect(repo: Path) -> dict[str, ast.Module | str]:
    """Đọc mọi `.py` dưới hai gốc (bỏ `__pycache__`, symlink và thư mục tên `*.py`)."""
    out: dict[str, ast.Module | str] = {}
    for root in ROOTS:
        for path in sorted((repo / root).rglob("*.py")):
            if "__pycache__" in path.parts or path.is_symlink() or not path.is_file():
                continue
            tree, reason = xt_guard_profile.parse_python(path)
            out[path.relative_to(repo).as_posix()] = reason if tree is None else tree
    return out


def to_doc(graph: Graph) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "task": "T-5403",
        "roots": list(ROOTS),
        "modules": graph.modules,
        "sccs": [list(s) for s in graph.sccs],
        "edges": [list(e) for e in sorted(graph.edges)],
        "unresolved": [{"src": s, "via": v, "expr": x} for s, v, x in sorted(graph.unresolved)],
        "unparsed": [{"path": p, "reason": r} for p, r in sorted(graph.unparsed)],
    }


def dumps(doc: Mapping[str, Any]) -> str:
    """JSON ổn định: mỗi phần tử danh sách một dòng, để diff của đường cơ sở đọc được."""
    parts = []
    for key, value in doc.items():
        if isinstance(value, list) and value:
            rows = ",\n".join(f"  {json.dumps(v, ensure_ascii=False)}" for v in value)
            parts.append(f" {json.dumps(key)}: [\n{rows}\n ]")
        else:
            parts.append(f" {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def _names(value: object, size: int | None = None) -> tuple[str, ...]:
    """Danh sách chuỗi (đúng `size` phần tử nếu có) từ JSON; sai dạng → GraphError."""
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value) or size not in (None, len(value)):
        raise GraphError("phần tử phải là danh sách chuỗi đúng độ dài")
    return tuple(value)


def _rows(doc: Mapping[str, Any], key: str, fields: tuple[str, ...]) -> list[tuple[str, ...]]:
    rows = doc.get(key)
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise GraphError(f"'{key}' phải là danh sách object")
    return [_names([r.get(f) for f in fields], len(fields)) for r in rows]


def from_doc(doc: object) -> Graph:
    """Đọc đường cơ sở; sai dạng → GraphError."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise GraphError(f"đường cơ sở phải là object có schema {SCHEMA}")
    modules, sccs, edges = doc.get("modules"), doc.get("sccs"), doc.get("edges")
    if not isinstance(modules, int) or isinstance(modules, bool):
        raise GraphError("thiếu 'modules' (số nguyên)")
    if not isinstance(sccs, list) or not isinstance(edges, list):
        raise GraphError("thiếu danh sách 'sccs' hoặc 'edges'")
    return Graph(
        modules,
        frozenset((a, b, k) for a, b, k in (_names(e, 3) for e in edges)),
        tuple(sorted(tuple(sorted(_names(c))) for c in sccs)),
        frozenset((a, b, c) for a, b, c in _rows(doc, "unresolved", ("src", "via", "expr"))),
        frozenset((p, r) for p, r in _rows(doc, "unparsed", ("path", "reason"))),
    )


def compare(base: Graph, cur: Graph) -> Findings:
    """Lệch của `cur` so với `base`. SCC mới = SCC hiện tại không nằm trọn trong SCC cũ nào (gồm SCC lớn lên hoặc hợp
    nhất). Cạnh trong SCC cũ = cạnh mới có cả hai đầu cùng trong một SCC cũ: tập SCC không đổi nhưng đồ thị đổi."""
    old = [frozenset(s) for s in base.sccs]
    new_sccs = tuple(s for s in cur.sccs if not any(set(s) <= o for o in old))
    grown = [frozenset(s) for s in cur.sccs]
    resolved = tuple(s for s in base.sccs if not any(set(s) <= c for c in grown))
    inside = tuple(e for e in sorted(cur.edges - base.edges) if any(e[0] in o and e[1] in o for o in old))
    return Findings(
        new_sccs,
        resolved,
        inside,
        tuple(sorted(cur.unresolved - base.unresolved)),
        tuple(sorted(cur.unparsed - base.unparsed)),
    )


def render(base: Graph, cur: Graph, found: Findings) -> str:
    lines = [
        f"Đồ thị import: {cur.modules} mô-đun, {len(cur.edges)} cạnh, {len(cur.sccs)} SCC "
        f"(đường cơ sở: {base.modules} mô-đun, {len(base.edges)} cạnh, {len(base.sccs)} SCC)"
    ]
    lines += [f"SCC mới: {', '.join(s)}" for s in found.new_sccs]
    lines += [f"Cạnh mới trong SCC cũ: {s} -> {d} [{k}]" for s, d, k in found.edges_in_scc]
    lines += [f"Import động chưa giải mới: {s} {v}({x})" for s, v, x in found.new_unresolved]
    lines += [f"Tệp mới không phân tích được: {p} ({r})" for p, r in found.new_unparsed]
    lines += [f"SCC đã gỡ hoặc thu nhỏ: {', '.join(s)}" for s in found.resolved_sccs]
    if found.total == 0:
        lines.append("Không có lệch cần báo so với đường cơ sở.")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.import_graph", description="Đồ thị import và kiểm SCC (T-5403).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, text in (("baseline", "ghi đường cơ sở"), ("check", "so với đường cơ sở (chỉ báo cáo)")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--repo", type=Path, default=Path.cwd())
        p.add_argument("--file", type=Path, help=f"đường cơ sở (mặc định <repo>/{BASELINE})")
    args = ap.parse_args(argv)
    repo = args.repo.resolve()
    target: Path = args.file or repo / BASELINE
    graph = analyse(collect(repo))
    if args.cmd == "baseline":
        target.write_text(dumps(to_doc(graph)), encoding="utf-8")
        print(f"Đã ghi đường cơ sở: {graph.modules} mô-đun, {len(graph.edges)} cạnh, {len(graph.sccs)} SCC")
        return 0
    try:
        base = from_doc(json.loads(target.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        print(f"LỖI: không đọc được đường cơ sở ({type(exc).__name__})", file=sys.stderr)
        return 2
    print(render(base, graph, compare(base, graph)), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
