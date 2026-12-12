"""Kiểm đồ thị import của scripts và hook (T-5403, SPEC-deterministic-engineering, lớp kiến trúc): loại cạnh, SCC tất
định, lệch so với đường cơ sở (SCC mới, cạnh mới trong SCC cũ), import động chưa giải, tệp hỏng/rỗng/Unicode."""

from __future__ import annotations

import ast
import contextlib
import functools
import io
import itertools
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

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
            ("hàm trong try", "try:\n    def f():\n        import b\nexcept E:\n    pass\n", {(a, b, "optional")}),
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
        self.assertEqual(got.resolved_sccs, ((self.A, self.B),))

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
        self.assertIn("SCC đã gỡ hoặc thu nhỏ: scripts/a.py, scripts/b.py", out)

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
