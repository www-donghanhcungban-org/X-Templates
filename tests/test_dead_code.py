"""Kiểm kê mã chết, API lỗi thời, entrypoint và caller động (T-5406): từng trạng thái tham chiếu, tra cứu động, nơi nhắc
tên script, tệp mồ côi, dấu hiệu lỗi thời, cấu hình hỏng, CLI chỉ báo cáo, và đối chiếu độc lập (tokenize) trên cây thật."""

from __future__ import annotations

import ast
import contextlib
import io
import json
import re
import runpy
import sys
import tempfile
import tokenize
import unittest
from collections.abc import Mapping
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_eng import dead_code as dc
from xt_eng import import_graph as ig

XT_PY = """import xt_a
import xt_runner


def main():
    getattr(xt_a, "by_string")
    return xt_a.used() + xt_a.caller()


if __name__ == "__main__":
    raise SystemExit(main())
"""
XT_A = '''"""Mô-đun thử: nhắc xt_tool.py trong docstring không phải nơi gọi."""

import functools

import xt_imp


def used():
    return xt_imp.VALUE


def helper_internal():
    return 2


def caller():
    return helper_internal()


def recursive(n):
    return recursive(n - 1)


def by_string():
    return 3


def by_text():
    return 4


def by_test():
    return 5


def bare_in_test():
    return 6


def lone():
    return "lone"


def g():
    return 7


def f():
    return "g"


def many():
    return 8


@functools.cache
def decorated():
    return 9


CONST = 1
lower = 2
TYPED: int = 3
A, UPPER = 1, 2


async def aio():
    return 10


class Klass:
    pass


def việc():
    """Hàm tiếng Việt."""
'''
XT_M = '''import warnings


@deprecated("dùng cái mới")
def old_deco():
    pass


@deprecated
def old_deco_bare():
    pass


def old_doc():
    """Legacy: thay bằng hàm mới."""


def old_warn():
    warnings.warn("x", DeprecationWarning, stacklevel=2)


def other_warn():
    warnings.warn("x", UserWarning)
    not_warn(1)
    plain_call = print
    return plain_call


# Đã lỗi thời, dùng hàm mới.
# thay bằng new
OLD_CONST = 1

# ghi chú thường

def plain():
    pass


# obsolete
@decorated_other
def old_comment_above_decorator():
    pass
'''
BASE: dict[str, str] = {
    "scripts/xt.py": XT_PY,
    "scripts/xt_a.py": XT_A,
    "scripts/xt_imp.py": "VALUE = 1\n",
    "scripts/xt_runner.py": 'import subprocess\n\nCMD = ["python3", "xt_tool.py"]\nsubprocess.run(CMD)\n',
    "scripts/xt_tool.py": 'def main():\n    return 0\n\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n',
    "scripts/xt_b.py": "import xt_c\n\n\ndef dyn(name):\n    return getattr(xt_c, name)\n",
    "scripts/xt_c.py": "def dyn2():\n    return 1\n",
    "scripts/xt_d.py": "def alone():\n    return 1\n",
    "scripts/xt_e.py": "import xt_f\n\n\ndef load_code(code):\n    exec(code)\n    return xt_f\n",
    "scripts/xt_f.py": "def fx():\n    return 1\n",
    "scripts/xt_m.py": XT_M,
    "scripts/xt_orphan.py": "X = 1\n",
    "scripts/xt_tested.py": "def t():\n    return 1\n",
    "scripts/xt_text.py": "Y = 1\n",
    "scripts/pkg/__init__.py": "",
    "scripts/dev-task.sh": "#!/bin/sh\npython3 scripts/xt_tool.py\n",
    ".claude/hooks/guard.py": "def guard():\n    return 1\n",
    ".claude/skills/x.md": "Chạy `python3 scripts/xt_tool.py` để thử.\n",
    ".claude/settings.json": '{"command": "python3 xt_text.py"}\n',
    ".github/workflows/ci.yml": "run: python3 scripts/xt_tool.py\n",
    "xt.yaml": "gate: python3 scripts/xt_tool.py by_text\n",
    "tests/test_a.py": 'import xt_a\nimport xt_tested\n\nxt_a.by_test()\nbare_in_test()\nTOOL = "xt_tool.py"\n',
    **{f"tests/test_m{i}.py": "import xt_a\n\nxt_a.many()\n" for i in range(5)},
}


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_repo(test: unittest.TestCase, files: Mapping[str, str]) -> Path:
    root = Path(test.enterContext(tempfile.TemporaryDirectory()))
    for rel, text in files.items():
        write(root, rel, text)
    return root


def call_of(source: str) -> ast.Call:
    node = ast.parse(source, mode="eval").body
    assert isinstance(node, ast.Call)
    return node


def site(source: str) -> str | None:
    call = call_of(source)
    return dc.lookup_site(call, ig.call_name(call.func))


class PureTest(unittest.TestCase):
    def test_string_keys(self) -> None:
        self.assertEqual(dc.string_keys("name"), ["name"])
        self.assertEqual(dc.string_keys("pkg.mod.name"), ["name"])
        self.assertEqual(dc.string_keys("from m import foo"), ["from", "m", "import", "foo"])
        self.assertEqual(dc.string_keys("gọi hàm(x)"), ["gọi", "hàm", "x"])
        self.assertEqual(dc.string_keys("chỉ là lời văn"), [])
        self.assertEqual(dc.string_keys(""), [])
        self.assertEqual(dc.string_keys("a" * (dc.STRING_MAX + 1)), [])

    def test_strings_in_skips_docstrings_only(self) -> None:
        tree = ast.parse(
            '"""mô-đun"""\nx = "giá trị"\n\n\ndef f():\n    """hàm"""\n    1\n    return "ret"\n\n\n'
            'class C:\n    """lớp"""\n    y = 2\n\n\nasync def g():\n    return "async"\n'
        )
        self.assertEqual(sorted(dc.strings_in(tree)), ["async", "giá trị", "ret"])
        self.assertEqual(dc.strings_in(ast.parse("")), [])

    def test_uses_of_counts_each_kind(self) -> None:
        uses = dc.uses_of(
            ast.parse("import a.b\nfrom m import n as k\nx = obj.attr\ny = x\nx = 1\nz = 'name'\n__all__ = ['zz']\n")
        )
        self.assertEqual(uses.loads["x"], 1)  # chỉ Load, không tính Store
        self.assertEqual((uses.attrs["attr"], uses.attrs["a"], uses.attrs["b"], uses.attrs["n"]), (1, 1, 1, 1))
        self.assertEqual((uses.strs["name"], uses.strs["__all__"]), (1, 0))

    def test_items_of_kinds_and_lines(self) -> None:
        tree = ast.parse(
            "import functools\n\n@functools.cache\ndef a():\n    pass\n\nasync def b():\n    pass\n\nclass C:\n    pass\n\n"
            "K = 1\nT: int = 2\nlow = 3\nP, Q = 1, 2\nobj.R = 4\nif K:\n    HIDDEN = 5\n"
        )
        got = {(i.name, i.kind, i.line, i.end_line) for i in dc.items_of("scripts/m.py", tree)}
        self.assertEqual(
            got,
            {
                ("a", "function", 3, 5),
                ("b", "function", 7, 8),
                ("C", "class", 10, 11),
                ("K", "constant", 13, 13),
                ("T", "constant", 14, 14),
            },
        )

    def test_lookup_site_table(self) -> None:
        cases = {
            'getattr(o, "x")': None,
            "getattr(o, name)": "name",
            "getattr(o)": ig.NO_ARG,
            'hasattr(o, f"a{b}")': "f'a{b}'",
            'importlib.import_module("pkg.mod")': None,
            'importlib.import_module(".rel")': "'.rel'",
            "importlib.import_module(name)": "name",
            'import_module(name="x")': None,
            "__import__()": ig.NO_ARG,
            "globals()": "",
            "globals(1)": None,
            "len(x)": None,
            "exec(code)": "",
            'spec_from_file_location("a", "b")': "",
            f"getattr(o, {'x' * 120})": "x" * ig.EXPR_MAX,
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(site(source), expected)

    def test_exposed_paths_ignore_loaders(self) -> None:
        sites = [dc.Site("scripts/a.py", 1, "getattr", "n"), dc.Site("scripts/e.py", 1, "exec", "")]
        edges = [("scripts/a.py", "scripts/b.py", ig.STATIC), ("scripts/e.py", "scripts/f.py", ig.STATIC)]
        self.assertEqual(dc.exposed_paths(sites, edges), frozenset({"scripts/a.py", "scripts/b.py"}))

    def test_names_script(self) -> None:
        cases = [
            ("scripts/xt.py", "scripts/xt.py", True),
            ("repo/scripts/xt.py", "scripts/xt.py", True),
            ("xt.py", "scripts/xt.py", True),  # tệp cấp gốc nhận tên trần
            ("$SCRIPT_DIR/xt.py", "scripts/xt.py", True),
            ("guard.py", ".claude/hooks/guard.py", True),
            ("baseline.py", "scripts/xt_eng/baseline.py", False),  # thư mục con cần hậu tố đường dẫn
            ("xt_eng/baseline.py", "scripts/xt_eng/baseline.py", False),
            ("scripts/xt_eng/baseline.py", "scripts/xt_eng/baseline.py", True),
            ("other.py", "scripts/xt.py", False),
        ]
        for token, rel, expected in cases:
            with self.subTest(token=token, rel=rel):
                self.assertEqual(dc.names_script(token, rel), expected)

    def test_marker_why_without_source_lines(self) -> None:
        item = dc.items_of("scripts/m.py", ast.parse("# lỗi thời\nVALUE = 1\n"))[0]
        self.assertEqual(dc.marker_why(item, []), "")
        self.assertEqual(dc.marker_why(item, ["# lỗi thời", "VALUE = 1"]), "ghi chú phía trên")

    def test_read_lines_unreadable_is_empty(self) -> None:
        self.assertEqual(dc.read_lines(ROOT, "scripts/không-có-tệp-này.py"), [])


class ScanTest(unittest.TestCase):
    inv: dc.Inventory
    repo: Path

    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.repo = Path(tmp.name)
        for rel, text in BASE.items():
            write(cls.repo, rel, text)
        write(cls.repo, "tests/broken.py", "def (:\n")
        (cls.repo / "tests/__pycache__").mkdir()
        write(cls.repo, "tests/__pycache__/skip.py", "import xt_orphan\n")
        (cls.repo / "tests/dir.py").mkdir()
        (cls.repo / "tests/link.py").symlink_to(cls.repo / "tests/test_a.py")
        cls.inv = dc.scan(cls.repo)

    def status(self, path: str, name: str) -> str:
        every = self.inv.candidates + self.inv.kept
        return next((c.status for c in every if (c.path, c.name) == (path, name)), dc.USED)

    def test_status_of_each_reference_kind(self) -> None:
        a = "scripts/xt_a.py"
        expected = {
            "used": dc.USED,  # `.used` ở xt.py
            "helper_internal": dc.USED,  # đọc tên ở def khác cùng tệp
            "caller": dc.USED,
            "recursive": dc.SAFE,  # chỉ tự gọi mình
            "by_string": dc.DYNAMIC_CALLER,  # getattr(m, "tên")
            "by_text": dc.DYNAMIC_CALLER,  # xt.yaml
            "by_test": dc.TEST_ONLY,
            "bare_in_test": dc.SAFE,  # tên trần ở test là biến cục bộ, không tính
            "lone": dc.SAFE,  # chuỗi "lone" nằm trong thân chính nó
            "g": dc.DYNAMIC_CALLER,  # chuỗi "g" ở def khác cùng tệp
            "many": dc.TEST_ONLY,
            "decorated": dc.DECORATED,
            "CONST": dc.SAFE,
            "TYPED": dc.SAFE,
            "UPPER": dc.USED,
            "aio": dc.SAFE,
            "Klass": dc.SAFE,
            "việc": dc.SAFE,
        }
        got = {name: self.status(a, name) for name in expected}
        # `UPPER` nằm trong bộ gán `A, UPPER = …` nên không phải mục: trạng thái mặc định là used.
        self.assertEqual(got, expected)
        self.assertEqual(self.status(a, "lower"), dc.USED)

    def test_refs_are_evidence_paths(self) -> None:
        by = {(c.path, c.name): c for c in self.inv.candidates + self.inv.kept}
        self.assertEqual(by[("scripts/xt_a.py", "by_text")].refs, ("text:xt.yaml",))
        self.assertEqual(by[("scripts/xt_a.py", "by_test")].refs, ("test:tests/test_a.py",))
        self.assertEqual(by[("scripts/xt_a.py", "g")].refs, ("string:scripts/xt_a.py",))
        self.assertEqual(by[("scripts/xt_a.py", "recursive")].refs, ())
        first = XT_A.splitlines().index("def việc():") + 1  # định nghĩa có dấu, dòng tính từ 1, đọc UTF-8
        viet = by[("scripts/xt_a.py", "việc")]
        self.assertEqual((viet.line, viet.end_line), (first, first + 1))

    def test_dynamic_exposure_downgrades_safe(self) -> None:
        self.assertEqual(self.status("scripts/xt_b.py", "dyn"), dc.DYNAMIC_RISK)
        self.assertEqual(
            self.status("scripts/xt_c.py", "dyn2"), dc.DYNAMIC_RISK
        )  # tệp được nhập bởi tệp có getattr động
        self.assertEqual(self.status("scripts/xt_d.py", "alone"), dc.SAFE)
        self.assertEqual(
            self.status("scripts/xt_e.py", "load_code"), dc.SAFE
        )  # bộ nạp không biết tên đích nên không hạ
        self.assertEqual(self.status("scripts/xt_f.py", "fx"), dc.SAFE)

    def test_sites_sorted_and_loaders_recorded(self) -> None:
        got = [(s.path, s.via) for s in self.inv.sites]
        self.assertEqual(got, [("scripts/xt_b.py", "getattr"), ("scripts/xt_e.py", "exec")])
        self.assertEqual(list(self.inv.sites), sorted(self.inv.sites, key=lambda s: (s.path, s.line, s.via, s.expr)))

    def test_entrypoints_list_callers_without_docstrings(self) -> None:
        rows = {e.path: e for e in self.inv.entrypoints}
        self.assertEqual(set(rows), {"scripts/xt.py", "scripts/xt_tool.py", ".claude/hooks/guard.py"})
        tool = rows["scripts/xt_tool.py"]
        self.assertTrue(tool.main_block)
        self.assertEqual(
            tool.callers,
            (
                "string:scripts/xt_runner.py",
                "test:tests/test_a.py",
                "text:.claude/skills/x.md",
                "text:.github/workflows/ci.yml",
                "text:scripts/dev-task.sh",
                "text:xt.yaml",
            ),
        )
        self.assertFalse(rows[".claude/hooks/guard.py"].main_block)

    def test_orphans(self) -> None:
        self.assertEqual(
            self.inv.orphans,
            (
                "scripts/xt_b.py",
                "scripts/xt_d.py",
                "scripts/xt_e.py",
                "scripts/xt_m.py",
                "scripts/xt_orphan.py",
            ),
        )

    def test_markers(self) -> None:
        got = {m.name: (m.why, m.status) for m in self.inv.markers}
        self.assertEqual(
            got,
            {
                "old_deco": ("decorator deprecated", dc.DECORATED),
                "old_deco_bare": ("decorator deprecated", dc.DECORATED),
                "old_doc": ("docstring", dc.SAFE),
                "old_warn": ("warnings.warn", dc.SAFE),
                "OLD_CONST": ("ghi chú phía trên", dc.SAFE),
                "old_comment_above_decorator": ("ghi chú phía trên", dc.DECORATED),
            },
        )

    def test_counts_and_unparsed_tests(self) -> None:
        self.assertEqual(self.inv.tests_unparsed, 1)
        # decorated, old_deco, old_deco_bare, old_comment_above_decorator
        self.assertEqual(self.inv.count(dc.DECORATED), 4)
        self.assertEqual(self.inv.files, sum(1 for rel in BASE if rel.endswith(".py") and not rel.startswith("tests/")))
        removal = {c.status for c in self.inv.candidates}
        self.assertTrue(removal <= set(dc.REMOVAL))
        self.assertTrue(all(c.status not in dc.REMOVAL for c in self.inv.kept))

    def test_scan_is_deterministic_and_json_stable(self) -> None:
        again = dc.scan(self.repo)
        self.assertEqual(again, self.inv)
        self.assertEqual(json.dumps(dc.to_doc(again)), json.dumps(dc.to_doc(self.inv)))

    def test_render_lists_evidence(self) -> None:
        text = dc.render(self.inv)
        self.assertIn("(chế độ báo cáo, exit 0)", text)
        self.assertIn("scripts/xt_a.py:", text)
        self.assertIn(
            "many [function] tham chiếu: test:tests/test_m0.py, test:tests/test_m1.py, test:tests/test_m2.py (+2)", text
        )
        self.assertIn("recursive [function] tham chiếu: không có", text)
        self.assertIn("Test không phân tích được, bị bỏ qua: 1", text)
        self.assertIn("scripts/xt_tool.py có __main__; nơi nhắc tên 6", text)
        self.assertIn(".claude/hooks/guard.py không có __main__", text)
        self.assertIn("scripts/xt_b.py:5 getattr(name)", text)


class EdgeTest(unittest.TestCase):
    def test_missing_scripts_dir_is_scope_error(self) -> None:
        with self.assertRaises(dc.ScopeError):
            dc.scan(make_repo(self, {"README.md": "x\n"}))

    def test_clean_repo_has_no_candidates_and_no_test_line(self) -> None:
        repo = make_repo(self, {"scripts/xt.py": "def main():\n    return 0\n\n\nraise SystemExit(main())\n"})
        inv = dc.scan(repo)
        self.assertEqual((inv.candidates, inv.kept, inv.markers, inv.tests_unparsed), ((), (), (), 0))
        self.assertNotIn("Test không phân tích được", dc.render(inv))

    def test_unreadable_text_source_is_skipped(self) -> None:
        repo = make_repo(self, {"scripts/xt_a.py": "def lone():\n    return 1\n"})
        (repo / "xt.yaml").mkdir()  # glob khớp một thư mục: đọc lỗi OSError
        inv = dc.scan(repo)
        self.assertEqual([c.status for c in inv.candidates], [dc.SAFE])

    def test_worktree_copies_are_not_text_sources(self) -> None:
        """AUD-HAR-1037: `.claude/worktrees/` (bị gitignore) không được là nơi tham chiếu, kết quả không đổi theo cây cục bộ."""
        files = {
            "scripts/xt_a.py": "def lone():\n    return 1\n",
            ".claude/skills/x.md": "không nhắc tên nào\n",
        }
        clean = dc.scan(make_repo(self, files))
        dirty = make_repo(self, {**files, ".claude/worktrees/agent-1/NOTE.md": "gọi lone() ở đây\n"})
        self.assertEqual(list(dc.text_files(dirty)), [".claude/skills/x.md"])
        self.assertEqual(dc.scan(dirty), clean)
        self.assertEqual([c.status for c in clean.candidates], [dc.SAFE])

    def test_unparsable_production_file_is_reported_by_graph_not_crash(self) -> None:
        repo = make_repo(self, {"scripts/xt_a.py": "def lone():\n    return 1\n", "scripts/xt_bad.py": "def (:\n"})
        inv = dc.scan(repo)
        self.assertEqual([c.name for c in inv.candidates], ["lone"])
        self.assertEqual(inv.files, 2)

    def test_hook_script_is_scanned_like_scripts(self) -> None:
        repo = make_repo(self, {"scripts/xt.py": "X = 1\n", ".claude/hooks/guard.py": "def hook_only():\n    pass\n"})
        names = {(c.path, c.name) for c in dc.scan(repo).candidates}
        self.assertIn((".claude/hooks/guard.py", "hook_only"), names)

    def test_unicode_sources_are_read_as_utf8(self) -> None:
        repo = make_repo(self, {"scripts/xt_a.py": '# thay bằng việc mới: lỗi thời\nVIỆC = "tiếng Việt"\n'})
        inv = dc.scan(repo)
        self.assertEqual([(m.name, m.why) for m in inv.markers], [("VIỆC", "ghi chú phía trên")])


class OrphanImportTest(unittest.TestCase):
    """AUD-HAR-1042 (4): tệp mồ côi theo quan hệ import thật, không theo tên trùng ở thuộc tính/chuỗi trong test."""

    FILES = {
        "scripts/search.py": "X = 1\n",
        "scripts/pack.py": "X = 1\n",
        "scripts/graph.py": "X = 1\n",
        "scripts/xt_imported.py": "X = 1\n",
        "scripts/xt_eng/__init__.py": "",
        "scripts/xt_eng/deep.py": "X = 1\n",
        "scripts/xt_eng/late.py": "X = 1\n",
        "scripts/xt_lazy.py": "X = 1\n",
        "scripts/xt_by_prod.py": "X = 1\n",
        "scripts/xt_user.py": "import xt_by_prod\n\nVALUE = xt_by_prod\n",
        "tests/test_names.py": (
            "import xt_imported\n"
            "from xt_eng import deep\n"
            "import importlib\n"
            "import xt_user\n\n"
            "def check(result):\n"
            "    importlib.import_module('xt_lazy')\n"
            "    from xt_eng.late import X\n"
            "    return result.search, result.graph(), 'pack', X, xt_imported, deep, xt_user\n"
        ),
        "tests/test_broken.py": "def (:\n",
    }

    def test_same_name_attribute_or_string_is_not_an_import(self) -> None:
        inv = dc.scan(make_repo(self, self.FILES))
        self.assertEqual(inv.orphans, ("scripts/graph.py", "scripts/pack.py", "scripts/search.py"))

    def test_orphan_without_any_importer_is_reported(self) -> None:
        repo = make_repo(self, {"scripts/search.py": "X = 1\n", "tests/test_s.py": "def t(r):\n    return r.search\n"})
        self.assertEqual(dc.scan(repo).orphans, ("scripts/search.py",))

    def test_test_edges_ignore_unparsable_tests(self) -> None:
        prod = {
            "scripts/xt_a.py": ast.parse("X = 1\n"),
            "scripts/__init__.py": ast.parse(""),
        }  # `__init__` gốc: không tên
        tests = {"tests/test_a.py": ast.parse("import xt_a\n"), "tests/test_bad.py": "SyntaxError"}
        self.assertEqual(dc.test_edges(prod, tests), {("tests/test_a.py", "scripts/xt_a.py", ig.STATIC)})


class CliTest(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = dc.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_report_text_exits_zero_even_with_candidates(self) -> None:
        repo = make_repo(self, BASE)
        code, out, err = self.run_main("report", "--repo", str(repo))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("ứng viên xoá", out)

    def test_report_json_schema_and_stability(self) -> None:
        repo = make_repo(self, BASE)
        code, out, _ = self.run_main("report", "--repo", str(repo), "--json")
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual((doc["schema"], doc["task"]), (1, "T-5406"))
        self.assertEqual(self.run_main("report", "--repo", str(repo), "--json")[1], out)
        self.assertEqual(
            set(doc),
            {
                "schema",
                "task",
                "files",
                "definitions",
                "candidates",
                "kept",
                "sites",
                "entrypoints",
                "orphans",
                "markers",
                "tests_unparsed",
            },
        )
        self.assertTrue(
            all(set(c) == {"path", "name", "kind", "line", "end_line", "status", "refs"} for c in doc["candidates"])
        )

    def test_missing_scripts_exit_two_without_path_leak(self) -> None:
        repo = make_repo(self, {"README.md": "x\n"})
        code, out, err = self.run_main("report", "--repo", str(repo))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("LỖI:", err)
        self.assertNotIn(str(repo), err)

    def test_report_never_writes_into_the_repo(self) -> None:
        repo = make_repo(self, BASE)
        before = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*"))
        self.run_main("report", "--repo", str(repo))
        self.assertEqual(sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*")), before)

    def test_main_guard_runs_report(self) -> None:
        argv = ["dead_code.py", "report", "--repo", str(make_repo(self, BASE))]
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(sys, "argv", argv):
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "dead_code.py"), run_name="__main__")
        self.assertEqual(caught.exception.code, 0)


class RealTreeTest(unittest.TestCase):
    """Đối chiếu kết quả trên cây thật bằng phép khác (tokenize/regex), không dùng lại hàm của mô-đun."""

    inv: dc.Inventory
    token_cache: dict[str, dict[str, list[int]]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.inv = dc.scan(ROOT)
        cls.token_cache = {}

    def read(self, rel: str) -> str:
        return (ROOT / rel).read_text(encoding="utf-8")

    def name_tokens(self, rel: str, name: str) -> list[int]:
        """Dòng của token NAME bằng `name` trong tệp (tokenize); chuỗi, ghi chú, docstring không tính."""
        if rel not in self.token_cache:  # tệp lớn: tokenize một lần cho mọi tên
            table: dict[str, list[int]] = {}
            with (ROOT / rel).open("rb") as handle:
                for tok in tokenize.tokenize(handle.readline):
                    if tok.type == tokenize.NAME:
                        table.setdefault(tok.string, []).append(tok.start[0])
            self.token_cache[rel] = table
        return self.token_cache[rel].get(name, [])

    def test_every_candidate_is_reproducible(self) -> None:
        for c in self.inv.candidates:
            with self.subTest(path=c.path, name=c.name, status=c.status):
                self.assertIn(c.status, dc.REMOVAL)
                lines = self.name_tokens(c.path, c.name)
                self.assertTrue(
                    lines and all(c.line <= n <= c.end_line for n in lines), "tên chỉ xuất hiện trong định nghĩa"
                )
                tests = [r for r in c.refs if r.startswith("test:")]
                self.assertEqual(c.status == dc.TEST_ONLY, bool(tests))
                for ref in tests:
                    self.assertRegex(self.read(ref.partition(":")[2]), rf"\b{re.escape(c.name)}\b")

    def test_safe_candidates_have_no_name_anywhere_in_production_or_tests(self) -> None:
        for c in (c for c in self.inv.candidates if c.status == dc.SAFE):
            with self.subTest(path=c.path, name=c.name):
                self.assertEqual(c.refs, ())
                hits = [p for p in self.production_files() if p != c.path and self.name_tokens(p, c.name)]
                self.assertEqual(hits, [])

    def production_files(self) -> list[str]:
        return sorted(ig.collect(ROOT))

    def test_kept_definitions_cite_a_real_dynamic_reference(self) -> None:
        for c in self.inv.kept:
            with self.subTest(path=c.path, name=c.name, status=c.status):
                if c.status == dc.DECORATED:
                    continue
                kinds = {r.partition(":")[0] for r in c.refs}
                self.assertTrue(kinds & {"string", "text"})

    def test_every_entrypoint_has_main_or_is_listed_by_classification(self) -> None:
        paths = {e.path for e in self.inv.entrypoints}
        for rel in ("scripts/xt.py", ".claude/hooks/guard.py", "scripts/install.py"):
            self.assertIn(rel, paths)
        for e in self.inv.entrypoints:
            if e.main_block:
                self.assertIn("__main__", self.read(e.path))


if __name__ == "__main__":
    unittest.main()
