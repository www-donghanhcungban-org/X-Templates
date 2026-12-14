"""Kiểm đồ thị import của scripts và hook (T-5403, SPEC-deterministic-engineering, lớp kiến trúc): loại cạnh, SCC tất
định, lệch so với đường cơ sở (SCC mới, cạnh mới trong SCC cũ), import động chưa giải, tệp hỏng/rỗng/Unicode; và ranh
giới domain/policy/I/O (T-5404): vi phạm trả về cạnh, import ngược, ngoại lệ có chủ, tăng ngoại lệ."""

from __future__ import annotations

import ast
import contextlib
import functools
import io
import itertools
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_eng import boundaries as bd
from xt_eng import import_graph as ig

S = "scripts/"
H = ".claude/hooks/"


@functools.cache
def repo_parsed() -> dict[str, ast.Module | str]:
    return ig.collect(ROOT)


def graph(files: dict[str, str]) -> ig.Graph:
    return ig.analyse({path: ast.parse(text) for path, text in files.items()})


def edges_of(files: dict[str, str]) -> set[tuple[str, str, str]]:
    return set(graph(files).edges)


def write(root: Path, rel: str, text: str | bytes = "") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")


def committed_doc() -> dict[str, Any] | None:
    """Đường cơ sở ở `HEAD` (bản đã commit) dạng JSON thô; không có git hoặc chưa commit → None."""
    shown = subprocess.run(
        ["git", "show", f"HEAD:{ig.BASELINE}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if shown.returncode != 0:
        return None
    doc: dict[str, Any] = json.loads(shown.stdout)
    return doc


def committed_policy() -> bd.Policy | None:
    """Luật ranh giới ở `HEAD` làm `base` cho `evaluate`; không có git hoặc chưa commit → None."""
    doc = committed_doc()
    return None if doc is None else bd.policy_from_doc(doc)


def raw_exception_keys(doc: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Khoá ngoại lệ đọc thẳng từ JSON, không qua `boundaries` (phép đối chiếu độc lập, AUD-HAR-1047)."""
    return [(r["rule"], r["src"], r["dst"]) for r in doc["boundary_exceptions"]]


def run_main(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ig.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class EdgeKindTest(unittest.TestCase):
    def test_edge_table(self) -> None:
        a, b = f"{S}a.py", f"{S}b.py"
        cases: list[tuple[str, str, set[tuple[str, str, str]]]] = [
            ("không import", "x = 1\n", set()),
            ("tệp rỗng", "", set()),
            ("static import", "import b\n", {(a, b, "static")}),
            ("import as", "import b as bb\n", {(a, b, "static")}),
            ("from import", "from b import thing\n", {(a, b, "static")}),
            ("import trong class", "class C:\n    import b\n", {(a, b, "static")}),
            ("import dưới if thường", "if True:\n    import b\n", {(a, b, "static")}),
            ("trong hàm", "def f():\n    import b\n", {(a, b, "deferred")}),
            ("trong hàm async", "async def f():\n    import b\n", {(a, b, "deferred")}),
            ("hàm lồng trong class", "class C:\n    def m(self):\n        import b\n", {(a, b, "deferred")}),
            ("try", "try:\n    import b\nexcept ImportError:\n    pass\n", {(a, b, "optional")}),
            ("nhánh except", "try:\n    pass\nexcept ImportError:\n    import b\n", {(a, b, "optional")}),
            ("try*", "try:\n    import b\nexcept* ImportError:\n    pass\n", {(a, b, "optional")}),
            (
                "hàm trong try bắt ImportError",
                "try:\n    def f():\n        import b\nexcept ImportError:\n    pass\n",
                {(a, b, "optional")},
            ),
            (
                "hàm trong try không bắt ImportError",
                "try:\n    def f():\n        import b\nexcept E:\n    pass\n",
                {(a, b, "deferred")},
            ),
            (
                "TYPE_CHECKING",
                "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import b\n",
                {(a, b, "typing")},
            ),
            ("typing.TYPE_CHECKING", "import typing\nif typing.TYPE_CHECKING:\n    import b\n", {(a, b, "typing")}),
            (
                "else của TYPE_CHECKING là static",
                "if TYPE_CHECKING:\n    x = 1\nelse:\n    import b\n",
                {(a, b, "static")},
            ),
            ("điều kiện lạ không phải typing", "if foo():\n    import b\n", {(a, b, "static")}),
            ("import_module hằng", 'import importlib\nimportlib.import_module("b")\n', {(a, b, "dynamic")}),
            ("import_module trần", 'from importlib import import_module\nimport_module("b")\n', {(a, b, "dynamic")}),
            ("__import__ hằng", '__import__("b")\n', {(a, b, "dynamic")}),
            ("tên bằng từ khoá", 'import_module(name="b")\n', {(a, b, "dynamic")}),
            ("hằng ngoài repo", 'import_module("json")\n', set()),
            ("import ngoài repo", "import os\nfrom pathlib import Path\n", set()),
            ("tự import chính mình", "import a\n", set()),
            ("lời gọi khác tên", 'other("b")\nobj.method("b")\nfs[0]("b")\n', set()),
            ("lambda", 'f = lambda: __import__("b")\n', {(a, b, "dynamic")}),
            ("import trong lambda lồng", "f = lambda: (lambda: 1)\nimport b\n", {(a, b, "static")}),
        ]
        for label, source, want in cases:
            with self.subTest(label):
                self.assertEqual(edges_of({a: source, b: ""}), want)

    def test_optional_only_when_a_handler_catches_import_error(self) -> None:
        """AUD-HAR-1042 (2): `try`/`finally`/`else` không đủ để là tuỳ chọn; phải có handler bắt được ImportError."""
        a, b = f"{S}a.py", f"{S}b.py"
        guarded = "try:\n    import b\nexcept {}:\n    pass\n"
        cases: list[tuple[str, str, str]] = [
            ("try/finally", "try:\n    import b\nfinally:\n    pass\n", "static"),
            ("handler khác", guarded.format("ValueError"), "static"),
            ("nhóm không có ImportError", guarded.format("(ValueError, KeyError)"), "static"),
            ("handler khác chứa import", "try:\n    pass\nexcept ValueError:\n    import b\n", "static"),
            ("else", "try:\n    pass\nexcept ImportError:\n    pass\nelse:\n    import b\n", "static"),
            (
                "finally sau handler bắt ImportError",
                "try:\n    pass\nexcept ImportError:\n    pass\nfinally:\n    import b\n",
                "static",
            ),
            ("ImportError", guarded.format("ImportError"), "optional"),
            ("ModuleNotFoundError", guarded.format("ModuleNotFoundError"), "optional"),
            ("nhóm có ImportError", guarded.format("(ValueError, ImportError)"), "optional"),
            ("tên qua thuộc tính", guarded.format("builtins.ImportError"), "optional"),
            ("Exception", guarded.format("Exception"), "optional"),
            ("BaseException", guarded.format("BaseException"), "optional"),
            ("except trần", "try:\n    import b\nexcept:\n    pass\n", "optional"),
            (
                "try lồng, try ngoài bắt",
                "try:\n    try:\n        import b\n    except ValueError:\n        pass\nexcept ImportError:\n    pass\n",
                "optional",
            ),
            (
                "try lồng, chỉ try trong là ValueError",
                "try:\n    try:\n        import b\n    except ValueError:\n        pass\nexcept KeyError:\n    pass\n",
                "static",
            ),
        ]
        for label, source, kind in cases:
            with self.subTest(label):
                self.assertEqual(edges_of({a: source, b: ""}), {(a, b, kind)})

    def test_dynamic_import_through_alias_is_an_edge_or_unresolved(self) -> None:
        """AUD-HAR-1042 (1): `import_module` đổi tên (`as`, gán lại) vẫn sinh cạnh động hoặc vào `unresolved`."""
        a, b = f"{S}a.py", f"{S}b.py"
        edge_cases = [
            ("from … as", 'from importlib import import_module as im\nim("b")\n'),
            ("__import__ as", 'from builtins import __import__ as imp\nimp("b")\n'),
            ("import importlib as", 'import importlib as il\nil.import_module("b")\n'),
            ("gán lại thuộc tính", 'import importlib\nload = importlib.import_module\nload("b")\n'),
            ("gán lại tên trần", 'from importlib import import_module\nload = import_module\nload("b")\n'),
            ("khai báo sau chỗ gọi", 'def f():\n    return im("b")\nfrom importlib import import_module as im\n'),
            ("gán có chú thích Final", 'import importlib\nLOAD: Final = importlib.import_module\nLOAD("b")\n'),
        ]
        for label, source in edge_cases:
            with self.subTest(label):
                got = graph({a: source, b: ""})
                self.assertIn((a, b, "dynamic"), got.edges)
        unresolved = graph({a: "from importlib import import_module as im\nim(name)\n"}).unresolved
        self.assertEqual(unresolved, frozenset({(a, "import_module", "name")}))
        annotated = graph({a: "import importlib\nLOAD: Final = importlib.import_module\nLOAD(name)\n"}).unresolved
        self.assertEqual(annotated, frozenset({(a, "import_module", "name")}))
        self.assertEqual(graph({a: "LOAD: Callable\nLOAD('b')\n", b: ""}).edges, frozenset())
        self.assertEqual(
            graph({a: "from importlib import __import__ as imp\nimp()\n"}).unresolved,
            frozenset({(a, "__import__", ig.NO_ARG)}),
        )

    def test_alias_from_other_modules_or_unrelated_names_is_not_dynamic(self) -> None:
        a, b = f"{S}a.py", f"{S}b.py"
        sources = [
            'from other import import_module as im\nim("b")\n',
            'from importlib import util as im\nim("b")\n',
            'from importlib import import_module as im\nobj.im("b")\n',
            'x = something_else\nx("b")\n',
            'from .importlib import import_module as im\nim("b")\n',
        ]
        for source in sources:
            with self.subTest(source):
                got = graph({a: source, b: ""})
                self.assertEqual((got.edges, got.unresolved), (frozenset(), frozenset()))

    def test_deferred_does_not_leak_after_function(self) -> None:
        a, b, c = f"{S}a.py", f"{S}b.py", f"{S}c.py"
        src = "def f():\n    import b\nimport c\ntry:\n    pass\nexcept E:\n    pass\nimport b\n"
        self.assertEqual(edges_of({a: src, b: "", c: ""}), {(a, b, "deferred"), (a, b, "static"), (a, c, "static")})

    def test_from_import_names_that_are_modules(self) -> None:
        pkg, mod, other = f"{S}pkg/__init__.py", f"{S}pkg/mod.py", f"{S}x.py"
        files = {pkg: "", mod: "", other: "from pkg import mod, Thing\nfrom pkg import *\nfrom pkg.mod import *\n"}
        self.assertEqual(edges_of(files), {(other, pkg, "static"), (other, mod, "static")})

    def test_relative_imports(self) -> None:
        pkg, mod, sib, top = f"{S}pkg/__init__.py", f"{S}pkg/mod.py", f"{S}pkg/sib.py", f"{S}top.py"
        base = {pkg: "", sib: "", top: ""}
        cases: list[tuple[str, str, str, set[tuple[str, str, str]]]] = [
            ("from . import", mod, "from . import sib\n", {(mod, pkg, "static"), (mod, sib, "static")}),
            ("from .sib import", mod, "from .sib import x\n", {(mod, sib, "static")}),
            ("from .. vượt gói cấp cao nhất", mod, "from .. import top\n", set()),
            ("from ... vượt gốc", mod, "from ... import top\n", set()),
            ("từ __init__", pkg, "from . import sib\n", {(pkg, sib, "static")}),
            ("module ở gốc dùng .", top, "from .pkg import sib\n", set()),
        ]
        for label, path, source, want in cases:
            with self.subTest(label):
                self.assertEqual(edges_of({**base, path: source}), want)

    def test_roots_and_cross_root_resolution(self) -> None:
        hook, lib, twin = f"{H}guard.py", f"{S}xt.py", f"{H}xt.py"
        cross = edges_of({hook: "import xt\n", lib: ""})
        self.assertEqual(cross, {(hook, lib, "static")})
        own_first = edges_of({hook: "import xt\n", lib: "", twin: ""})
        self.assertEqual(own_first, {(hook, twin, "static")})
        self.assertEqual(edges_of({lib: "import xt\n", twin: ""}), set())  # tên trùng chính mình ở gốc mình: bỏ
        self.assertEqual(edges_of({f"{S}x.py": "import guard\n", hook: ""}), {(f"{S}x.py", hook, "static")})

    def test_files_outside_roots_or_unnamed_are_ignored(self) -> None:
        got = graph({f"{S}a.py": "import b\n", "tests/b.py": "import a\n", f"{S}__init__.py": "", f"{S}n.txt": ""})
        self.assertEqual((got.modules, got.edges), (1, frozenset()))
        self.assertIsNone(ig.locate("scripts/__init__.py"))
        self.assertIsNone(ig.locate("scripts/notes.md"))
        self.assertEqual(
            ig.locate("scripts/xt_eng/__init__.py"),
            ig.Module("scripts/xt_eng/__init__.py", "scripts", "xt_eng", "xt_eng"),
        )
        self.assertEqual(
            ig.locate("scripts/xt_eng/a.py"), ig.Module("scripts/xt_eng/a.py", "scripts", "xt_eng.a", "xt_eng")
        )

    def test_unicode_names(self) -> None:
        a, b = f"{S}chính.py", f"{S}tên_mô_đun.py"
        self.assertEqual(edges_of({a: "import tên_mô_đun\n", b: "# ghi chú: Việt Nam\n"}), {(a, b, "static")})
        got = graph({a: "import_module(f'{tên}.đích')\n"})
        self.assertEqual(got.unresolved, frozenset({(a, "import_module", "f'{tên}.đích'")}))


class DynamicTest(unittest.TestCase):
    def test_unresolved_table(self) -> None:
        a = f"{S}a.py"
        cases = [
            ("f-string", "import_module(f'{pkg}.{n}')\n", "import_module", "f'{pkg}.{n}'"),
            ("biến", "importlib.import_module(name)\n", "import_module", "name"),
            ("tên tương đối", "import_module('.x', 'pkg')\n", "import_module", "'.x'"),
            ("không đối số", "import_module()\n", "import_module", ig.NO_ARG),
            ("__import__ biến", "__import__(mod)\n", "__import__", "mod"),
            ("dài bị cắt", "import_module('" + "x" * 200 + "' + y)\n", "import_module", None),
        ]
        for label, source, via, expr in cases:
            with self.subTest(label):
                got = graph({a: source})
                self.assertEqual(len(got.unresolved), 1)
                ((src, how, text),) = got.unresolved
                self.assertEqual((src, how), (a, via))
                self.assertEqual(len(text) if expr is None else text, ig.EXPR_MAX if expr is None else expr)
                self.assertEqual(got.edges, frozenset())

    def test_repeated_identical_call_is_one_record(self) -> None:
        got = graph({f"{S}a.py": "import_module(n)\nimport_module(n)\n"})
        self.assertEqual(len(got.unresolved), 1)


class SccTest(unittest.TestCase):
    def test_no_cycle_and_two_node_cycle(self) -> None:
        a, b = f"{S}a.py", f"{S}b.py"
        self.assertEqual(graph({a: "import b\n", b: ""}).sccs, ())
        self.assertEqual(graph({a: "import b\n", b: "import a\n"}).sccs, ((a, b),))

    def test_cycle_through_deferred_and_dynamic_counts(self) -> None:
        a, b = f"{S}a.py", f"{S}b.py"
        self.assertEqual(graph({a: "import b\n", b: "def f():\n    import a\n"}).sccs, ((a, b),))
        self.assertEqual(graph({a: "import b\n", b: "import_module('a')\n"}).sccs, ((a, b),))

    def test_self_import_is_not_a_cycle(self) -> None:
        self.assertEqual(graph({f"{S}a.py": "import a\n"}).sccs, ())

    def test_cross_edges_and_nested_components(self) -> None:
        pairs = [("a", "b"), ("b", "a"), ("b", "c"), ("c", "d"), ("d", "c"), ("a", "d"), ("e", "a"), ("e", "e2")]
        edges = [(x, y, "static") for x, y in pairs]
        self.assertEqual(ig.strongly_connected(edges), (("a", "b"), ("c", "d")))

    def test_big_cycle_with_back_edge_to_ancestor(self) -> None:
        names = [f"n{i}" for i in range(6)]
        ring = [(names[i], names[(i + 1) % 6], "static") for i in range(6)]
        chords = [("n0", "n3", "static"), ("n4", "n1", "static")]
        self.assertEqual(ig.strongly_connected(ring + chords), (tuple(sorted(names)),))

    def test_long_chain_does_not_recurse(self) -> None:
        n = 3000
        chain = [(f"m{i}", f"m{i + 1}", "static") for i in range(n)]
        self.assertEqual(ig.strongly_connected(chain), ())
        self.assertEqual(len(ig.strongly_connected([*chain, (f"m{n}", "m0", "static")])[0]), n + 1)

    def test_result_independent_of_input_order(self) -> None:
        files = {
            f"{S}a.py": "import b\nimport_module(x)\n",
            f"{S}b.py": "import c\n",
            f"{S}c.py": "import a\nimport d\n",
            f"{S}d.py": "import e\n",
            f"{S}e.py": "import d\n",
            f"{H}guard.py": "import a\n",
        }
        results = set()
        for order in itertools.permutations(files):
            doc = ig.dumps(ig.to_doc(ig.analyse({p: ast.parse(files[p]) for p in order})))
            results.add(doc)
        self.assertEqual(len(results), 1)
        self.assertEqual(graph(files), graph(dict(reversed(files.items()))))
        self.assertEqual(
            ig.analyse({p: ast.parse(t) for p, t in files.items()}).sccs,
            ((f"{S}a.py", f"{S}b.py", f"{S}c.py"), (f"{S}d.py", f"{S}e.py")),
        )

    def test_same_result_on_two_runs_of_the_repo(self) -> None:
        parsed = repo_parsed()
        first = ig.dumps(ig.to_doc(ig.analyse(parsed)))
        second = ig.dumps(ig.to_doc(ig.analyse(dict(reversed(parsed.items())))))
        self.assertEqual(first, second)
        self.assertEqual(first, ig.dumps(ig.to_doc(ig.analyse(ig.collect(ROOT)))))  # đọc lại từ đĩa vẫn giống


class CollectTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_collect_reads_roots_and_skips_noise(self) -> None:
        write(self.root, "scripts/a.py", "import b\n")
        write(self.root, "scripts/b.py", "")
        write(self.root, "scripts/__pycache__/c.py", "import a\n")
        write(self.root, "scripts/dir.py/inner.txt", "x")
        write(self.root, ".claude/hooks/guard.py", "import a\n")
        write(self.root, "tests/t.py", "import a\n")
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        write(Path(outside.name), "secret.py", "import a\n")
        (self.root / "scripts" / "link.py").symlink_to(Path(outside.name) / "secret.py")
        got = ig.collect(self.root)
        self.assertEqual(sorted(got), [".claude/hooks/guard.py", "scripts/a.py", "scripts/b.py"])
        graph_ = ig.analyse(got)
        self.assertEqual(
            graph_.edges, frozenset({(f"{H}guard.py", f"{S}a.py", "static"), (f"{S}a.py", f"{S}b.py", "static")})
        )

    def test_missing_roots_give_empty_graph(self) -> None:
        got = ig.analyse(ig.collect(self.root))
        self.assertEqual((got.modules, got.edges, got.sccs), (0, frozenset(), ()))

    def test_broken_files_are_recorded_not_dropped(self) -> None:
        write(self.root, "scripts/ok.py", "import broken\n")
        write(self.root, "scripts/broken.py", "def (:\n")
        write(self.root, "scripts/nul.py", b"x = 1\x00\n")
        write(self.root, "scripts/latin.py", b"x = '\xff\xfe'\n")
        write(self.root, "scripts/trống.py", "")
        got = ig.analyse(ig.collect(self.root))
        names = {p: r for p, r in got.unparsed}
        self.assertEqual(sorted(names), ["scripts/broken.py", "scripts/latin.py", "scripts/nul.py"])
        self.assertEqual(names["scripts/broken.py"], "SyntaxError")
        self.assertEqual(got.modules, 5)
        self.assertEqual(got.edges, frozenset({(f"{S}ok.py", f"{S}broken.py", "static")}))

    def test_unreadable_file_reports_oserror(self) -> None:
        write(self.root, "scripts/a.py", "x = 1\n")
        with mock.patch.object(Path, "read_bytes", side_effect=PermissionError):
            got = ig.collect(self.root)
        self.assertEqual(got, {"scripts/a.py": "PermissionError"})

    def test_no_absolute_path_leaks_into_baseline(self) -> None:
        write(self.root, "scripts/broken.py", "def (:\n")
        text = ig.dumps(ig.to_doc(ig.analyse(ig.collect(self.root))))
        self.assertNotIn(str(self.root), text)
        self.assertNotIn(self.root.name, text)


class BaselineDocTest(unittest.TestCase):
    def test_roundtrip(self) -> None:
        files = {
            f"{S}a.py": "import b\nimport_module(x)\n",
            f"{S}b.py": "import a\n",
            f"{S}c.py": "import b\n",
            f"{S}d.py": "def (:\n",
        }
        parsed: dict[str, ast.Module | str] = {p: ast.parse(t) for p, t in files.items() if "d.py" not in p}
        parsed[f"{S}d.py"] = "SyntaxError"
        current = ig.analyse(parsed)
        text = ig.dumps(ig.to_doc(current))
        self.assertEqual(ig.from_doc(json.loads(text)), current)
        self.assertEqual(text, ig.dumps(ig.to_doc(ig.from_doc(json.loads(text)))))

    def test_dumps_one_row_per_line_and_empty_lists(self) -> None:
        empty = ig.dumps(ig.to_doc(ig.analyse({})))
        self.assertIn('"edges": []', empty)
        self.assertIn('"sccs": []', empty)
        self.assertTrue(empty.endswith("}\n"))
        full = ig.dumps(ig.to_doc(graph({f"{S}a.py": "import b\n", f"{S}b.py": "import a\n"})))
        self.assertIn('  ["scripts/a.py", "scripts/b.py", "static"],', full)
        self.assertEqual(json.loads(full)["task"], "T-5403")

    def test_unicode_survives_unescaped(self) -> None:
        text = ig.dumps(ig.to_doc(graph({f"{S}đ.py": "import_module(f'{tên}')\n"})))
        self.assertIn("đ.py", text)
        self.assertIn("tên", text)

    def test_from_doc_rejects_bad_shapes(self) -> None:
        good = ig.to_doc(ig.analyse({}))

        def bad(**changes: object) -> dict[str, object]:
            return {**good, **changes}

        cases: list[tuple[str, object]] = [
            ("không phải object", []),
            ("sai schema", bad(schema=2)),
            ("modules là bool", bad(modules=True)),
            ("modules thiếu", {k: v for k, v in good.items() if k != "modules"}),
            ("sccs không phải list", bad(sccs="x")),
            ("edges không phải list", bad(edges=None)),
            ("cạnh sai độ dài", bad(edges=[["a", "b"]])),
            ("cạnh có số", bad(edges=[["a", "b", 1]])),
            ("scc có số", bad(sccs=[["a", 1]])),
            ("scc không phải list", bad(sccs=["ab"])),
            ("unresolved thiếu", {k: v for k, v in good.items() if k != "unresolved"}),
            ("unresolved không phải object", bad(unresolved=["x"])),
            ("unresolved thiếu trường", bad(unresolved=[{"src": "a", "via": "b"}])),
            ("unparsed lệch", bad(unparsed=[{"path": 1, "reason": "x"}])),
        ]
        for label, doc in cases:
            with self.subTest(label), self.assertRaises(ig.GraphError):
                ig.from_doc(doc)

    def test_committed_baseline_is_valid_and_private(self) -> None:
        text = (ROOT / ig.BASELINE).read_text(encoding="utf-8")
        base = ig.from_doc(json.loads(text))
        self.assertGreater(base.modules, 0)
        self.assertNotIn(str(ROOT), text)
        self.assertNotIn("/home/", text)
        self.assertEqual(text, ig.dumps(json.loads(text)))


class CompareTest(unittest.TestCase):
    A, B, C, D = f"{S}a.py", f"{S}b.py", f"{S}c.py", f"{S}d.py"

    def found(self, before: dict[str, str], after: dict[str, str]) -> ig.Findings:
        return ig.compare(graph(before), graph(after))

    def test_no_change_has_no_findings(self) -> None:
        files = {self.A: "import b\n", self.B: "import a\n", self.C: ""}
        self.assertEqual(self.found(files, files).total, 0)

    def test_new_scc(self) -> None:
        before = {self.A: "import b\n", self.B: "", self.C: "import a\n"}
        after = {**before, self.B: "import a\n"}
        got = self.found(before, after)
        self.assertEqual(got.new_sccs, ((self.A, self.B),))
        self.assertEqual((got.edges_in_scc, got.resolved_sccs, got.total), ((), (), 1))

    def test_new_edge_inside_old_scc_is_reported_separately(self) -> None:
        before = {self.A: "import b\n", self.B: "import c\n", self.C: "import a\n"}
        after = {**before, self.C: "import a\nimport b\n"}
        old, new = graph(before), graph(after)
        self.assertEqual(old.sccs, new.sccs)  # tập SCC không đổi
        got = ig.compare(old, new)
        self.assertEqual(got.new_sccs, ())
        self.assertEqual(got.edges_in_scc, ((self.C, self.B, "static"),))
        self.assertEqual(got.total, 1)

    def test_new_edge_of_other_kind_between_same_pair_is_reported(self) -> None:
        before = {self.A: "import b\n", self.B: "import a\n"}
        after = {**before, self.B: "import a\ndef f():\n    import a\n"}
        self.assertEqual(self.found(before, after).edges_in_scc, ((self.B, self.A, "deferred"),))

    def test_new_edge_between_acyclic_nodes_is_not_a_finding(self) -> None:
        before = {self.A: "import b\n", self.B: "", self.C: ""}
        after = {**before, self.A: "import b\nimport c\n"}
        self.assertEqual(self.found(before, after).total, 0)

    def test_growing_scc_counts_as_new(self) -> None:
        before = {self.A: "import b\n", self.B: "import a\n", self.C: "import a\n"}
        after = {**before, self.A: "import b\nimport c\n"}
        got = self.found(before, after)
        self.assertEqual(got.new_sccs, ((self.A, self.B, self.C),))
        self.assertEqual(got.resolved_sccs, ())  # SCC lớn lên không phải "đã gỡ" (AUD-HAR-1042)

    def test_merged_sccs_are_not_reported_as_resolved(self) -> None:
        before = {self.A: "import b\n", self.B: "import a\n", self.C: "import d\n", self.D: "import c\n"}
        after = {**before, self.B: "import a\nimport c\n", self.D: "import c\nimport b\n"}
        old, new = graph(before), graph(after)
        self.assertEqual(len(old.sccs), 2)
        self.assertEqual(new.sccs, ((self.A, self.B, self.C, self.D),))
        got = ig.compare(old, new)
        self.assertEqual((got.resolved_sccs, got.new_sccs), ((), new.sccs))

    def test_shrunk_scc_is_reported_as_resolved(self) -> None:
        before = {self.A: "import b\n", self.B: "import a\nimport c\n", self.C: "import a\n"}
        after = {**before, self.C: ""}
        got = self.found(before, after)
        self.assertEqual((got.resolved_sccs, got.new_sccs), (((self.A, self.B, self.C),), ()))

    def test_render_does_not_claim_growth_as_removal(self) -> None:
        before = {self.A: "import b\n", self.B: "import a\n", self.C: "import a\n"}
        grown = {**before, self.A: "import b\nimport c\n"}
        old, new = graph(before), graph(grown)
        text = ig.render(old, new, ig.compare(old, new))
        self.assertIn("SCC mới: ", text)
        self.assertNotIn("SCC đã gỡ hoặc thu nhỏ", text)
        shrunk = ig.render(new, old, ig.compare(new, old))
        self.assertIn(f"SCC đã gỡ hoặc thu nhỏ: {', '.join((self.A, self.B, self.C))}", shrunk)

    def test_resolved_scc_is_good_news(self) -> None:
        before = {self.A: "import b\n", self.B: "import a\n"}
        after = {self.A: "import b\n", self.B: ""}
        got = self.found(before, after)
        self.assertEqual((got.resolved_sccs, got.total), (((self.A, self.B),), 0))

    def test_new_unresolved_and_unparsed(self) -> None:
        old = ig.analyse({self.A: ast.parse("import_module(x)\n")})
        new = ig.analyse({self.A: ast.parse("import_module(x)\nimport_module(y)\n"), self.B: "SyntaxError"})
        got = ig.compare(old, new)
        self.assertEqual(got.new_unresolved, ((self.A, "import_module", "y"),))
        self.assertEqual(got.new_unparsed, ((self.B, "SyntaxError"),))
        self.assertEqual(got.total, 2)


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        write(self.root, "scripts/a.py", "import b\n")
        write(self.root, "scripts/b.py", "import a\n")
        write(self.root, "docs/ops/.keep", "")

    def test_baseline_then_check_is_clean(self) -> None:
        code, out, _ = run_main("baseline", "--repo", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("2 mô-đun, 2 cạnh, 1 SCC", out)
        self.assertTrue((self.root / ig.BASELINE).is_file())
        code, out, err = run_main("check", "--repo", str(self.root))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Không có lệch", out)

    def test_check_reports_drift_but_exits_zero(self) -> None:
        run_main("baseline", "--repo", str(self.root))
        write(self.root, "scripts/c.py", "import a\n")
        write(self.root, "scripts/b.py", "import a\nimport c\n")
        code, out, _ = run_main("check", "--repo", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("SCC mới: scripts/a.py, scripts/b.py, scripts/c.py", out)
        self.assertNotIn("SCC đã gỡ hoặc thu nhỏ", out)  # SCC lớn lên không phải đã gỡ (AUD-HAR-1042)

    def test_check_reports_edge_inside_old_scc_and_dynamic(self) -> None:
        run_main("baseline", "--repo", str(self.root))
        write(self.root, "scripts/a.py", "import b\ndef f():\n    import b\n")
        write(self.root, "scripts/b.py", "import a\nimport_module(n)\n")
        write(self.root, "scripts/bad.py", "def (:\n")
        code, out, _ = run_main("check", "--repo", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("Cạnh mới trong SCC cũ: scripts/a.py -> scripts/b.py [deferred]", out)
        self.assertIn("Import động chưa giải mới: scripts/b.py import_module(n)", out)
        self.assertIn("Tệp mới không phân tích được: scripts/bad.py (SyntaxError)", out)

    def test_missing_or_invalid_baseline_exits_two(self) -> None:
        code, out, err = run_main("check", "--repo", str(self.root))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("không đọc được đường cơ sở", err)
        self.assertNotIn(str(self.root), err)
        bad = self.root / "bad.json"
        for text in ("{", "[]", '{"schema": 1}'):
            bad.write_text(text, encoding="utf-8")
            with self.subTest(text):
                self.assertEqual(run_main("check", "--repo", str(self.root), "--file", str(bad))[0], 2)

    def test_custom_file(self) -> None:
        target = self.root / "mine.json"
        self.assertEqual(run_main("baseline", "--repo", str(self.root), "--file", str(target))[0], 0)
        self.assertTrue(target.is_file())
        self.assertFalse((self.root / ig.BASELINE).exists())
        self.assertEqual(run_main("check", "--repo", str(self.root), "--file", str(target))[0], 0)

    def test_check_on_real_repo_reports_and_exits_zero(self) -> None:
        with mock.patch.object(ig, "collect", return_value=repo_parsed()):
            code, out, err = run_main("check", "--repo", str(ROOT))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Đồ thị import:", out)

    def test_script_entry(self) -> None:
        self.assertEqual(run_main("baseline", "--repo", str(self.root))[0], 0)
        argv = ["import_graph.py", "check", "--repo", str(self.root)]
        self.addCleanup(setattr, sys, "dont_write_bytecode", sys.dont_write_bytecode)
        patches = (mock.patch.object(sys, "argv", argv), mock.patch.object(sys, "path", list(sys.path)))
        with patches[0], patches[1], self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "import_graph.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


MAIN, POL_A, POL_B, IO_A, OTHER = (f"{S}{n}.py" for n in ("main", "pol_a", "pol_b", "io_a", "other"))
ZONES = [("entry", MAIN), ("policy", f"{S}pol_*.py"), ("io", f"{S}io_*.py")]
RULES = [("R-ENTRY", "*", "entry", "lý do entry"), ("R-PIO", "policy", "io", "lý do policy-io")]


def exemption(rule: str, src: str, dst: str, **over: str) -> dict[str, str]:
    item = {"rule": rule, "src": src, "dst": dst, "reason": "lý do", "owner": "chủ", "remove_when": "khi tách xong"}
    return {**item, **over}


def boundary_doc(
    exemptions: list[dict[str, str]] | None = None,
    rules: list[tuple[str, str, str, str]] | None = None,
    zones: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        bd.ZONES_KEY: [{"zone": z, "path": p} for z, p in (ZONES if zones is None else zones)],
        bd.RULES_KEY: [
            {"id": i, "from": f, "to": t, "reason": r} for i, f, t, r in (RULES if rules is None else rules)
        ],
        bd.EXCEPTIONS_KEY: exemptions or [],
    }


def policy_of(*args: Any, **kwargs: Any) -> bd.Policy:
    return bd.policy_from_doc(boundary_doc(*args, **kwargs))


def check_edges(
    edges: set[tuple[str, str, str]], exemptions: list[dict[str, str]] | None = None, base: bd.Policy | None = None
) -> bd.Findings:
    return bd.evaluate(edges, policy_of(exemptions), base)


class ZoneTest(unittest.TestCase):
    def test_first_matching_pattern_wins_and_unmatched_has_no_zone(self) -> None:
        zones = [("a", f"{S}x_*.py"), ("b", f"{S}*.py")]
        self.assertEqual(bd.zone_of(zones, f"{S}x_1.py"), "a")
        self.assertEqual(bd.zone_of(zones, f"{S}y.py"), "b")
        self.assertIsNone(bd.zone_of(zones, "tests/z.py"))
        self.assertIsNone(bd.zone_of([], f"{S}y.py"))

    def test_unicode_pattern(self) -> None:
        self.assertEqual(bd.zone_of([("u", f"{S}đ_*.py")], f"{S}đ_tên.py"), "u")


class ViolationTest(unittest.TestCase):
    def test_reverse_import_returns_edge_and_paths(self) -> None:
        got = bd.violations({(POL_A, MAIN, "static")}, policy_of())
        self.assertEqual(got, (bd.Violation("R-ENTRY", POL_A, MAIN, ("static",)),))
        self.assertEqual((got[0].src, got[0].dst, got[0].key), (POL_A, MAIN, ("R-ENTRY", POL_A, MAIN)))

    def test_kinds_of_one_directed_edge_are_merged_and_sorted(self) -> None:
        edges = {(POL_A, MAIN, "static"), (POL_A, MAIN, "deferred"), (POL_A, MAIN, "typing")}
        self.assertEqual(bd.violations(edges, policy_of())[0].kinds, ("deferred", "static", "typing"))

    def test_allowed_directions_are_not_violations(self) -> None:
        cases: list[tuple[str, set[tuple[str, str, str]]]] = [
            ("không có cạnh", set()),
            ("entry gọi xuống", {(MAIN, POL_A, "static"), (MAIN, IO_A, "dynamic")}),
            ("cùng vùng", {(POL_A, POL_B, "static")}),
            ("io gọi policy", {(IO_A, POL_A, "static")}),
            ("ngoài vùng tới io", {(OTHER, IO_A, "static")}),
            ("ngoài vùng tới ngoài vùng", {(OTHER, f"{S}more.py", "static")}),
            ("entry tự tham chiếu cùng vùng", {(MAIN, MAIN, "static")}),
        ]
        for label, edges in cases:
            with self.subTest(label):
                self.assertEqual(bd.violations(edges, policy_of()), ())

    def test_wildcard_source_includes_unzoned_files(self) -> None:
        got = bd.violations({(OTHER, MAIN, "static"), (IO_A, MAIN, "deferred")}, policy_of())
        self.assertEqual([(v.src, v.kinds) for v in got], [(IO_A, ("deferred",)), (OTHER, ("static",))])

    def test_policy_to_io_is_a_violation_only_for_that_pair(self) -> None:
        got = bd.violations({(POL_A, IO_A, "dynamic")}, policy_of())
        self.assertEqual(got, (bd.Violation("R-PIO", POL_A, IO_A, ("dynamic",)),))

    def test_one_edge_can_break_two_rules_sorted_by_rule(self) -> None:
        rules = [("R-2", "policy", "io", "b"), ("R-1", "*", "io", "a")]
        got = bd.violations({(POL_A, IO_A, "static")}, policy_of(rules=rules))
        self.assertEqual([v.rule for v in got], ["R-1", "R-2"])

    def test_result_is_independent_of_edge_order(self) -> None:
        edges = [(POL_A, MAIN, "static"), (OTHER, MAIN, "deferred"), (POL_B, IO_A, "static")]
        results = {bd.violations(order, policy_of()) for order in itertools.permutations(edges)}
        self.assertEqual(len(results), 1)


class EvaluateTest(unittest.TestCase):
    EDGE = (POL_A, MAIN, "static")

    def test_clean_graph_has_no_findings(self) -> None:
        self.assertEqual(check_edges({(MAIN, POL_A, "static")}), bd.Findings((), (), (), ()))

    def test_unexcepted_violation_is_reported_with_edge(self) -> None:
        got = check_edges({self.EDGE})
        self.assertEqual([(v.rule, v.src, v.dst) for v in got.violations], [("R-ENTRY", POL_A, MAIN)])
        self.assertEqual(got.total, 1)

    def test_exception_hides_exactly_its_directed_edge_in_any_kind(self) -> None:
        item = exemption("R-ENTRY", POL_A, MAIN)
        edges = {(POL_A, MAIN, "static"), (POL_A, MAIN, "deferred")}
        self.assertEqual(check_edges(edges, [item]).total, 0)
        sibling = check_edges(edges | {(POL_B, MAIN, "static")}, [item])
        self.assertEqual([v.src for v in sibling.violations], [POL_B])
        other_rule = check_edges({(POL_A, IO_A, "static")}, [exemption("R-ENTRY", POL_A, IO_A)])
        self.assertEqual([v.rule for v in other_rule.violations], ["R-PIO"])
        self.assertEqual([e.rule for e in other_rule.stale], ["R-ENTRY"])

    def test_exception_is_directional(self) -> None:
        got = check_edges({(MAIN, MAIN, "static"), (POL_A, MAIN, "static")}, [exemption("R-ENTRY", MAIN, POL_A)])
        self.assertEqual([v.src for v in got.violations], [POL_A])

    def test_stale_exception_is_good_news_not_a_finding(self) -> None:
        item = exemption("R-ENTRY", POL_A, MAIN)
        got = check_edges({(MAIN, POL_A, "static")}, [item])
        self.assertEqual((got.total, [e.key for e in got.stale]), (0, [("R-ENTRY", POL_A, MAIN)]))

    def test_invalid_exceptions_and_rules_count_as_findings(self) -> None:
        item = exemption("R-ENTRY", POL_A, MAIN)
        dup = [("R-ENTRY", "*", "entry", "a"), ("R-ENTRY", "policy", "io", "b")]
        cases: list[tuple[str, dict[str, Any], str]] = [
            ("thiếu lý do", boundary_doc([{**item, "reason": " "}]), "thiếu reason"),
            ("thiếu chủ", boundary_doc([{**item, "owner": ""}]), "thiếu owner"),
            ("thiếu điều kiện xoá", boundary_doc([{**item, "remove_when": "\t"}]), "thiếu remove_when"),
            ("quy tắc không tồn tại", boundary_doc([exemption("R-X", POL_A, MAIN)]), "quy tắc không tồn tại"),
            ("ngoại lệ trùng", boundary_doc([item, item]), "trùng"),
            ("id quy tắc trùng", boundary_doc(rules=dup), "id trùng"),
            ("quy tắc thiếu lý do", boundary_doc(rules=[("R-ENTRY", "*", "entry", " ")]), "thiếu reason"),
            ("quy tắc thiếu id", boundary_doc(rules=[(" ", "*", "entry", "x")]), "thiếu id"),
            ("vùng đích lạ", boundary_doc(rules=[("R-Z", "*", "lạ", "x")]), "không có trong boundary_zones"),
            ("vùng nguồn lạ", boundary_doc(rules=[("R-Z", "lạ", "io", "x")]), "không có trong boundary_zones"),
        ]
        for label, doc, expect in cases:
            with self.subTest(label):
                got = bd.evaluate(set(), bd.policy_from_doc(doc))
                self.assertEqual(got.total, len(got.invalid))
                self.assertTrue(any(expect in line for line in got.invalid), got.invalid)

    def test_increasing_exceptions_against_base_is_reported(self) -> None:
        old = exemption("R-ENTRY", POL_A, MAIN)
        new = exemption("R-ENTRY", POL_B, MAIN)
        edges = {(POL_A, MAIN, "static"), (POL_B, MAIN, "static")}
        base = policy_of([old])
        got = check_edges(edges, [old, new], base)
        self.assertEqual([e.key for e in got.added], [("R-ENTRY", POL_B, MAIN)])
        self.assertEqual((got.violations, got.total), ((), 1))

    def test_without_base_or_with_fewer_exceptions_nothing_is_added(self) -> None:
        old, new = exemption("R-ENTRY", POL_A, MAIN), exemption("R-ENTRY", POL_B, MAIN)
        edges = {(POL_A, MAIN, "static"), (POL_B, MAIN, "static")}
        self.assertEqual(check_edges(edges, [old, new]).added, ())
        self.assertEqual(check_edges(edges, [old, new], policy_of([old, new])).added, ())
        self.assertEqual(check_edges(edges, [old], policy_of([old, new])).added, ())

    def test_exception_needed_for_nothing_when_base_already_has_it(self) -> None:
        item = exemption("R-ENTRY", POL_A, MAIN)
        self.assertEqual(check_edges({self.EDGE}, [item], policy_of([item])).total, 0)

    def test_total_sums_violations_invalid_and_added(self) -> None:
        bad = exemption("R-ENTRY", POL_B, MAIN, owner="")
        got = check_edges({self.EDGE}, [bad], policy_of())
        self.assertEqual((len(got.violations), len(got.invalid), len(got.added), got.total), (1, 1, 1, 3))


class PolicyDocTest(unittest.TestCase):
    def test_fields_are_read_in_order(self) -> None:
        item = exemption("R-ENTRY", POL_A, MAIN)
        got = policy_of([item])
        self.assertEqual(got.zones[0], ("entry", MAIN))
        self.assertEqual(got.rules[1], bd.Rule("R-PIO", "policy", "io", "lý do policy-io"))
        self.assertEqual(got.exemptions, (bd.Exemption("R-ENTRY", POL_A, MAIN, "lý do", "chủ", "khi tách xong"),))
        self.assertEqual(got.exemptions[0].key, ("R-ENTRY", POL_A, MAIN))

    def test_bad_shapes_raise_graph_error(self) -> None:
        good = boundary_doc([exemption("R-ENTRY", POL_A, MAIN)])
        cases: list[tuple[str, dict[str, Any]]] = [
            *[(f"thiếu {k}", {n: v for n, v in good.items() if n != k}) for k in good],
            ("zones không phải list", {**good, bd.ZONES_KEY: "x"}),
            ("rule không phải object", {**good, bd.RULES_KEY: ["x"]}),
            ("rule thiếu trường", {**good, bd.RULES_KEY: [{"id": "a", "from": "b", "to": "c"}]}),
            ("exception trường là số", {**good, bd.EXCEPTIONS_KEY: [{**good[bd.EXCEPTIONS_KEY][0], "owner": 1}]}),
        ]
        for label, doc in cases:
            with self.subTest(label), self.assertRaises(ig.GraphError):
                bd.policy_from_doc(doc)


class BoundaryRenderTest(unittest.TestCase):
    def test_render_lists_every_kind_of_finding_with_paths(self) -> None:
        old = exemption("R-ENTRY", POL_B, MAIN)
        new = exemption("R-PIO", POL_A, IO_A, owner="Hà", remove_when="khi tách")
        stale = exemption("R-ENTRY", IO_A, MAIN)
        bad = exemption("R-ENTRY", POL_A, f"{S}x.py", reason="")
        policy = policy_of([old, new, stale, bad])
        edges = frozenset({(OTHER, MAIN, "deferred"), (POL_B, MAIN, "static"), (POL_A, IO_A, "static")})
        text = bd.render(policy, edges, bd.evaluate(edges, policy, policy_of([old, stale, bad])))
        self.assertIn("Ranh giới: 2 quy tắc, 3 mẫu vùng, 4 ngoại lệ, 3 cạnh", text)
        self.assertIn(f"Vi phạm R-ENTRY: {OTHER} (-) -> {MAIN} (entry) [deferred]: lý do entry", text)
        self.assertIn(f"Ngoại lệ không hợp lệ: ngoại lệ R-ENTRY {POL_A} -> {S}x.py: thiếu reason", text)
        self.assertIn(f"Ngoại lệ mới: R-PIO {POL_A} -> {IO_A} (chủ: Hà; xoá khi: khi tách)", text)
        self.assertIn(f"Ngoại lệ có thể xoá (cạnh đã hết): R-ENTRY {IO_A} -> {MAIN}", text)
        self.assertNotIn("Không có vi phạm", text)

    def test_render_clean(self) -> None:
        policy = policy_of()
        text = bd.render(policy, frozenset(), bd.evaluate(set(), policy))
        self.assertTrue(text.endswith("Không có vi phạm ranh giới cần báo.\n"))


class BoundaryCliTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        write(self.root, "scripts/main.py", "")
        write(self.root, "scripts/pol_a.py", "import main\n")
        write(self.root, "scripts/io_a.py", "")

    def put(self, doc: dict[str, Any], name: str = ig.BASELINE) -> Path:
        write(self.root, name, ig.dumps(doc))
        return self.root / name

    def check(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = bd.main(["check", "--repo", str(self.root), *extra])
        return code, out.getvalue(), err.getvalue()

    def test_violation_is_printed_with_edge_and_exit_is_zero(self) -> None:
        self.put(boundary_doc())
        code, out, err = self.check()
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"Vi phạm R-ENTRY: {POL_A} (policy) -> {MAIN} (entry) [static]: lý do entry", out)
        self.assertNotIn(str(self.root), out)

    def test_exception_makes_check_clean(self) -> None:
        self.put(boundary_doc([exemption("R-ENTRY", POL_A, MAIN)]))
        code, out, _ = self.check()
        self.assertEqual(code, 0)
        self.assertIn("Không có vi phạm ranh giới cần báo.", out)

    def test_base_file_reports_increase_of_exceptions(self) -> None:
        self.put(boundary_doc([exemption("R-ENTRY", POL_A, MAIN)]))
        base = self.put(boundary_doc(), "base.json")
        code, out, _ = self.check("--base", str(base))
        self.assertEqual(code, 0)
        self.assertIn(f"Ngoại lệ mới: R-ENTRY {POL_A} -> {MAIN} (chủ: chủ; xoá khi: khi tách xong)", out)

    def test_custom_file(self) -> None:
        mine = self.put(boundary_doc([exemption("R-ENTRY", POL_A, MAIN)]), "mine.json")
        self.assertFalse((self.root / ig.BASELINE).exists())
        self.assertEqual(self.check("--file", str(mine))[0], 0)

    def test_unreadable_rules_exit_two_without_leaking_paths(self) -> None:
        code, out, err = self.check()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("không đọc được luật ranh giới", err)
        self.assertNotIn(str(self.root), err)
        bad = self.root / "bad.json"
        for text in ("{", "[]", '{"schema": 1}', json.dumps({**boundary_doc(), bd.RULES_KEY: 3})):
            bad.write_text(text, encoding="utf-8")
            with self.subTest(text):
                self.assertEqual(self.check("--file", str(bad))[0], 2)

    def test_unreadable_base_exits_two(self) -> None:
        self.put(boundary_doc())
        self.assertEqual(self.check("--base", str(self.root / "nope.json"))[0], 2)

    def test_check_does_not_write_anything(self) -> None:
        path = self.put(boundary_doc())
        before = path.read_bytes()
        self.check()
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in (self.root / "scripts").iterdir()), ["io_a.py", "main.py", "pol_a.py"])

    def test_script_entry(self) -> None:
        self.put(boundary_doc())
        argv = ["boundaries.py", "check", "--repo", str(self.root)]
        self.addCleanup(setattr, sys, "dont_write_bytecode", sys.dont_write_bytecode)
        patches = (mock.patch.object(sys, "argv", argv), mock.patch.object(sys, "path", list(sys.path)))
        with patches[0], patches[1], self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "boundaries.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


class RepoBoundaryTest(unittest.TestCase):
    """Luật đã duyệt trong `docs/ops/architecture-baseline.json` áp lên mã thật của repo."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads((ROOT / ig.BASELINE).read_text(encoding="utf-8"))
        cls.policy = bd.policy_from_doc(cls.doc)
        cls.edges = ig.analyse(repo_parsed()).edges
        cls.base = committed_policy() or cls.policy

    def test_repo_has_no_unexcepted_violation_and_valid_rules(self) -> None:
        found = bd.evaluate(self.edges, self.policy, self.base)
        self.assertEqual((found.violations, found.invalid), ((), ()))

    def test_added_exceptions_are_those_absent_from_the_committed_base(self) -> None:
        """AUD-HAR-1043: `evaluate` được truyền `base` (bản đã commit) nên `added` có nghĩa; đây là phép đối chiếu, không
        phải cổng (D-800: tăng ngoại lệ chỉ báo cáo, cổng chạy trước commit không được đỏ vì chính thay đổi đó)."""
        committed = committed_doc() or self.doc
        old = raw_exception_keys(committed)
        want = [k for k in raw_exception_keys(self.doc) if k not in old]  # đọc JSON thô, không qua `boundaries`
        got = bd.evaluate(self.edges, self.policy, self.base).added
        self.assertEqual([(e.rule, e.src, e.dst) for e in got], want)
        if committed == self.doc:
            self.assertEqual(got, ())  # cây sạch: không ngoại lệ nào mới

    def test_base_without_the_first_exception_reports_it_as_added(self) -> None:
        first, rest = self.policy.exemptions[0], self.policy.exemptions[1:]
        older = bd.Policy(self.policy.zones, self.policy.rules, rest)
        self.assertEqual(bd.evaluate(self.edges, self.policy, older).added, (first,))
        self.assertEqual(bd.evaluate(self.edges, self.policy).added, ())  # không base: không biết cái nào mới

    def test_every_exception_has_reason_owner_and_removal_condition(self) -> None:
        self.assertGreater(len(self.policy.exemptions), 0)
        for item in self.policy.exemptions:
            with self.subTest(item.key):
                self.assertTrue(item.reason.strip() and item.owner.strip() and item.remove_when.strip())

    def test_every_exception_still_has_its_edge(self) -> None:
        self.assertEqual(bd.evaluate(self.edges, self.policy, self.base).stale, ())

    def test_new_reverse_import_of_entry_is_caught_with_edge(self) -> None:
        edge = ("scripts/xt_deploy.py", "scripts/xt.py", "deferred")
        found = bd.evaluate(self.edges | {edge}, self.policy, self.base)
        self.assertEqual(
            [(v.rule, v.src, v.dst, v.kinds) for v in found.violations], [("B-ENTRY", *edge[:2], ("deferred",))]
        )

    def test_policy_importing_io_is_caught(self) -> None:
        edge = ("scripts/xt_merge_actor.py", "scripts/xt_deploy.py", "static")
        found = bd.evaluate(self.edges | {edge}, self.policy, self.base)
        self.assertEqual([(v.rule, v.src, v.dst) for v in found.violations], [("B-POLICY-IO", *edge[:2])])

    def test_removing_an_exception_exposes_its_edge(self) -> None:
        first, rest = self.policy.exemptions[0], self.policy.exemptions[1:]
        found = bd.evaluate(self.edges, bd.Policy(self.policy.zones, self.policy.rules, rest), self.base)
        self.assertEqual([v.key for v in found.violations], [first.key])

    def test_adding_an_exception_against_committed_base_is_caught(self) -> None:
        extra = bd.Exemption("B-ENTRY", "scripts/xt_deploy.py", "scripts/xt.py", "r", "chủ", "khi tách")
        grown = bd.Policy(self.policy.zones, self.policy.rules, (*self.policy.exemptions, extra))
        found = bd.evaluate(self.edges | {(*extra.key[1:], "static")}, grown, self.policy)
        self.assertEqual((found.violations, found.added), ((), (extra,)))

    def test_cli_on_real_repo_reports_and_exits_zero(self) -> None:
        out = io.StringIO()
        with mock.patch.object(ig, "collect", return_value=repo_parsed()), contextlib.redirect_stdout(out):
            code = bd.main(["check", "--repo", str(ROOT)])
        self.assertEqual(code, 0)
        self.assertIn("Không có vi phạm ranh giới cần báo.", out.getvalue())

    def test_committed_rules_are_private(self) -> None:
        text = (ROOT / ig.BASELINE).read_text(encoding="utf-8")
        self.assertNotIn(str(ROOT), text)
        self.assertNotIn("/home/", text)


class ParsePythonTest(unittest.TestCase):
    def test_parse_python_returns_reason_without_path(self) -> None:
        import xt_guard_profile as gp

        with tempfile.TemporaryDirectory() as tmp:
            ok, bad = Path(tmp) / "ok.py", Path(tmp) / "bad.py"
            ok.write_text("x = 1\n", encoding="utf-8")
            bad.write_text("def (:\n", encoding="utf-8")
            tree, reason = gp.parse_python(ok)
            self.assertIsInstance(tree, ast.Module)
            self.assertEqual(reason, "")
            self.assertEqual(gp.parse_python(bad), (None, "SyntaxError"))
            self.assertEqual(gp.parse_python(Path(tmp)), (None, "IsADirectoryError"))
            self.assertEqual(gp.parse_python(Path(tmp) / "nope.py"), (None, "FileNotFoundError"))


if __name__ == "__main__":
    unittest.main()
