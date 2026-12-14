"""Kiểm đối chiếu tệp production với mypy strict, coverage và manifest cài/đóng gói (T-5405, DE-I11): phân loại,
từng phép đối chiếu, fixture thêm mô-đun ở thư mục mới và bỏ mô-đun khỏi manifest, cấu hình hỏng, CLI chỉ báo cáo."""

from __future__ import annotations

import contextlib
import io
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_eng import typecheck_scope as ts

TYPECHECK = (
    "typecheck: python3 -m mypy --strict --python-version 3.13 scripts/xt.py scripts/xt_a.py scripts/xt_pkg "
    "scripts/xt_eng scripts/check-links.py scripts/install.py scripts/xt_pack.py .claude/hooks"
)
COVERAGERC = "[run]\nbranch = True\nsource =\n    scripts\n    .claude/hooks\n"
INSTALL = """HARNESS_DIRS = ["hooks", "skills"]


def install_framework():
    optional_scripts = (
        "xt_a.py",
    )
    for name in ("dev-task.sh", "check-links.py", *optional_scripts, "xt.py"):
        pass
    for name in ("xt_pkg", "app"):
        pass
"""


def pack(*scripts: str) -> str:
    return (
        f"ARTIFACT_SCRIPTS = {scripts!r}\nPACKAGES = ('xt_pkg',)\n"
        "REPO_ONLY_SCRIPTS = ('xt_pack.py',)\nREPO_ONLY_PACKAGES = ('xt_eng',)\n"
    )


PACK = pack("xt.py", "xt_a.py")
GOOD: dict[str, str] = {
    "xt.yaml": TYPECHECK + "\n",
    ".coveragerc": COVERAGERC,
    "scripts/install.py": INSTALL,
    "scripts/xt_pack.py": PACK,
    "scripts/xt.py": "import xt_a\n",
    "scripts/xt_a.py": "A = 1\n",
    "scripts/check-links.py": "X = 1\n",
    "scripts/dev-task.sh": "#!/bin/sh\n",
    "scripts/app/index.html": "<html></html>\n",
    "scripts/xt_pkg/__init__.py": "",
    "scripts/xt_pkg/m.py": "M = 1\n",
    "scripts/xt_eng/__init__.py": "",
    "scripts/xt_eng/tool.py": "T = 1\n",
    ".claude/hooks/guard.py": "G = 1\n",
}


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class RepoCase(unittest.TestCase):
    def repo(self, **changes: str | None) -> Path:
        """Fixture từ GOOD; `changes` là `đường dẫn với "__" thay "/" → nội dung` (None = xoá)."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        files = dict(GOOD)
        for key, text in changes.items():
            rel = key if "/" in key or "." in key else key.replace("__", "/") + ".py"
            files.pop(rel, None)
            if text is not None:
                files[rel] = text
        for rel, text in files.items():
            write(root, rel, text)
        return root

    def findings(self, root: Path) -> set[tuple[str, str]]:
        return {(f.check, f.path) for f in ts.scan(root).findings}


class CleanFixtureTest(RepoCase):
    def test_clean_fixture_has_no_findings(self) -> None:
        self.assertEqual(ts.scan(self.repo()).findings, ())

    def test_classification(self) -> None:
        kinds = {e.path: (e.kind, e.ships) for e in ts.scan(self.repo()).entries}
        self.assertEqual(kinds["scripts/xt.py"], (ts.ENTRYPOINT, (ts.INSTALL, ts.PACK)))
        self.assertEqual(kinds["scripts/xt_a.py"], (ts.PRODUCTION, (ts.INSTALL,)))
        self.assertEqual(kinds["scripts/xt_pack.py"], (ts.DEV_ONLY, ()))
        self.assertEqual(kinds["scripts/install.py"], (ts.ENTRYPOINT, ()))
        self.assertEqual(kinds["scripts/xt_eng/tool.py"], (ts.DEV_ONLY, ()))
        self.assertEqual(kinds[".claude/hooks/guard.py"], (ts.ENTRYPOINT, (ts.INSTALL,)))

    def test_main_block_makes_entrypoint_and_reason_is_given(self) -> None:
        for test in ("__name__ == '__main__'", '__name__ == "__main__"'):
            with self.subTest(test=test):
                root = self.repo()
                write(root, "scripts/xt_a.py", f"A = 1\nif {test}:\n    pass\n")
                entry = next(e for e in ts.scan(root).entries if e.path == "scripts/xt_a.py")
                self.assertEqual((entry.kind, entry.reason), (ts.ENTRYPOINT, ts.REASON_MAIN))
                self.assertEqual(entry.ships, (ts.INSTALL,))

    def test_other_if_is_not_main_and_broken_file_is_production(self) -> None:
        self.assertFalse(ts.has_main(__import__("ast").parse("if x == 1:\n    pass\nVALUE = 2\n")))
        self.assertFalse(ts.has_main("SyntaxError"))
        root = self.repo()
        write(root, "scripts/xt_pkg/broken.py", "def (:\n")
        entry = next(e for e in ts.scan(root).entries if e.path == "scripts/xt_pkg/broken.py")
        self.assertEqual(entry.kind, ts.PRODUCTION)

    def test_unicode_paths_and_content(self) -> None:
        root = self.repo()
        write(root, "scripts/xt_pkg/tiếng_việt.py", 'X = "Việt"\n')
        self.assertEqual(ts.scan(root).findings, ())


class NewDirectoryTest(RepoCase):
    def test_module_in_new_directory_is_detected_by_every_check(self) -> None:
        root = self.repo(scripts__newdir__x="N = 1\n")
        found = self.findings(root)
        self.assertIn(("typecheck", "scripts/newdir/x.py"), found)
        self.assertIn(("coverage", "scripts/newdir/x.py"), found)
        self.assertIn(("manifest-install", "scripts/newdir/x.py"), found)
        reasons = [f.detail for f in ts.scan(root).findings if f.check == "coverage"]
        self.assertTrue(any("scripts/newdir thiếu __init__.py" in r for r in reasons))

    def test_new_module_in_listed_package_is_covered_by_directory_entry(self) -> None:
        root = self.repo(scripts__xt_pkg__extra="E = 1\n")
        self.assertEqual(self.findings(root), set())

    def test_new_top_level_module_needs_typecheck_and_manifest(self) -> None:
        found = self.findings(self.repo(scripts__xt_new="N = 1\n"))
        self.assertEqual(
            found,
            {("typecheck", "scripts/xt_new.py"), ("manifest-install", "scripts/xt_new.py")},
        )

    def test_nested_new_directory_under_package_without_init_is_not_measured(self) -> None:
        root = self.repo(scripts__xt_pkg__sub__x="N = 1\n")
        self.assertIn(("coverage", "scripts/xt_pkg/sub/x.py"), self.findings(root))

    def test_new_hook_is_shipped_by_harness_directory(self) -> None:
        self.assertEqual(self.findings(self.repo(**{".claude/hooks/other.py": "O = 1\n"})), set())


class ManifestRemovalTest(RepoCase):
    def test_module_removed_from_install_manifest(self) -> None:
        root = self.repo(scripts__install=INSTALL.replace('"xt_a.py",', ""))
        # xt.py nhập tĩnh xt_a.py nên layout install cũng hỏng lúc nạp
        self.assertEqual(self.findings(root), {("manifest-install", "scripts/xt_a.py"), ("closure", "scripts/xt_a.py")})

    def test_module_removed_from_pack_manifest_breaks_closure(self) -> None:
        root = self.repo(scripts__xt_pack=pack("xt.py"))
        found = {(f.check, f.path, f.detail) for f in ts.scan(root).findings}
        self.assertEqual(len(found), 1)
        check, path, detail = next(iter(found))
        self.assertEqual((check, path), ("closure", "scripts/xt_a.py"))
        self.assertIn("layout pack", detail)
        self.assertIn("scripts/xt.py", detail)

    def test_required_pack_member_removed(self) -> None:
        root = self.repo(scripts__xt_pack=pack("xt_a.py"))
        self.assertIn(("manifest-pack", "scripts/xt.py"), self.findings(root))

    def test_package_removed_from_install_manifest(self) -> None:
        root = self.repo(scripts__install=INSTALL.replace('("xt_pkg", "app")', '("app",)'))
        self.assertEqual(
            self.findings(root),
            {("manifest-install", "scripts/xt_pkg/__init__.py"), ("manifest-install", "scripts/xt_pkg/m.py")},
        )

    def test_hooks_directory_not_harnessed(self) -> None:
        root = self.repo(scripts__install=INSTALL.replace('"hooks", ', ""))
        self.assertEqual(self.findings(root), {("manifest-install", ".claude/hooks/guard.py")})

    def test_dev_only_tool_in_manifest_is_flagged(self) -> None:
        root = self.repo(scripts__install=INSTALL.replace('("xt_pkg", "app")', '("xt_pkg", "app", "xt_eng")'))
        self.assertEqual(
            self.findings(root),
            {("dev-only-shipped", "scripts/xt_eng/__init__.py"), ("dev-only-shipped", "scripts/xt_eng/tool.py")},
        )

    def test_stale_manifest_entries(self) -> None:
        root = self.repo(
            scripts__install=INSTALL.replace('"xt_a.py",', '"xt_a.py", "gone.py",').replace(
                '"app"', '"app", "gone_dir"'
            )
        )
        self.assertEqual(self.findings(root), {("stale-entry", "scripts/gone.py"), ("stale-entry", "scripts/gone_dir")})


class ClosureTest(RepoCase):
    def pack_without_a(self, xt_text: str) -> set[tuple[str, str]]:
        root = self.repo(scripts__xt=xt_text, scripts__xt_pack=pack("xt.py"))
        return self.findings(root)

    def test_static_import_outside_manifest_is_closure(self) -> None:
        self.assertEqual(self.pack_without_a("import xt_a\n"), {("closure", "scripts/xt_a.py")})

    def test_lazy_imports_are_closure_lazy(self) -> None:
        deferred = "def f():\n    import xt_a\n"
        dynamic = 'import importlib\nimportlib.import_module("xt_a")\n'
        for text in (deferred, dynamic):
            with self.subTest(text=text):
                self.assertEqual(self.pack_without_a(text), {("closure-lazy", "scripts/xt_a.py")})

    def test_optional_and_typing_imports_are_ignored(self) -> None:
        optional = "try:\n    import xt_a\nexcept ImportError:\n    pass\n"
        typing = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import xt_a\n"
        for text in (optional, typing):
            with self.subTest(text=text):
                self.assertEqual(self.pack_without_a(text), set())

    def test_import_between_shipped_files_is_fine(self) -> None:
        self.assertEqual(self.findings(self.repo(scripts__xt_pkg__m="import xt_a\n")), set())

    def test_hook_importing_unshipped_module_breaks_install_closure(self) -> None:
        root = self.repo(
            scripts__install=INSTALL.replace('"xt_a.py",', ""), **{".claude/hooks/guard.py": "import xt_a\n"}
        )
        self.assertIn(("closure", "scripts/xt_a.py"), self.findings(root))


class TypecheckScopeTest(RepoCase):
    def test_missing_file_and_strict_and_stale(self) -> None:
        root = self.repo()
        text = "typecheck: python3 -m mypy --python-version 3.13 ./scripts/xt.py scripts/ghost.py scripts/xt_pkg/\n"
        write(root, "xt.yaml", text)
        found = self.findings(root)
        self.assertIn(("typecheck", "xt.yaml"), found)
        self.assertIn(("stale-entry", "scripts/ghost.py"), found)
        self.assertIn(("typecheck", "scripts/xt_a.py"), found)
        self.assertNotIn(("typecheck", "scripts/xt.py"), found)
        self.assertNotIn(("typecheck", "scripts/xt_pkg/m.py"), found)

    def test_value_options_are_not_paths(self) -> None:
        root = self.repo()
        write(root, "xt.yaml", TYPECHECK.replace("--strict", "--strict --config-file mypy.ini --exclude gen") + "\n")
        scope = ts.typecheck_scope(root)
        self.assertTrue(scope.strict)
        self.assertNotIn("mypy.ini", scope.paths)
        self.assertNotIn("gen", scope.paths)
        self.assertNotIn("3.13", scope.paths)
        self.assertIn("scripts/xt.py", scope.paths)

    def test_mypy_by_absolute_path(self) -> None:
        root = self.repo()
        write(root, "xt.yaml", "typecheck: /usr/bin/mypy --strict scripts\n")
        self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(True, ("scripts",)))

    def test_paths_and_strict_stop_at_shell_operator(self) -> None:
        root = self.repo()
        for operator in ("&&", "||", ";", "|"):
            with self.subTest(operator=operator):
                text = f"typecheck: python3 -m mypy --strict scripts/xt.py scripts/xt_a.py {operator} python3 -m ruff --strict scripts/ghost.py --x\n"
                write(root, "xt.yaml", text)
                self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(True, ("scripts/xt.py", "scripts/xt_a.py")))
                self.assertNotIn(("stale-entry", "scripts/ghost.py"), self.findings(root))

    def test_operators_glued_to_words_still_end_mypy(self) -> None:
        root = self.repo()
        for operator in ("&&", "||", ";", "|"):
            with self.subTest(operator=operator):
                text = f"typecheck: mypy --strict scripts/xt.py{operator}python3 -m ruff check scripts\n"
                write(root, "xt.yaml", text)
                self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(True, ("scripts/xt.py",)))
                text = f"typecheck: mypy scripts/xt.py {operator}ruff --strict scripts\n"
                write(root, "xt.yaml", text)
                self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(False, ("scripts/xt.py",)))
        write(root, "xt.yaml", "typecheck: mypy --strict 'scripts/a;b.py' --python-version=3.13 x/\n")
        self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(True, ("scripts/a;b.py", "x")))

    def test_strict_after_operator_does_not_count(self) -> None:
        root = self.repo()
        write(root, "xt.yaml", "typecheck: python3 -m mypy scripts/xt.py && python3 -m other --strict scripts\n")
        self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(False, ("scripts/xt.py",)))
        self.assertIn(("typecheck", "xt.yaml"), self.findings(root))

    def test_operator_before_mypy_is_not_the_end(self) -> None:
        root = self.repo()
        write(root, "xt.yaml", "typecheck: cd . && python3 -m mypy --strict scripts && echo done\n")
        self.assertEqual(ts.typecheck_scope(root), ts.TypeScope(True, ("scripts",)))

    def test_unreadable_command(self) -> None:
        cases = {
            "other: x\n": "không có lệnh typecheck",
            "typecheck: python3 -m ruff scripts\n": "không gọi mypy",
            "typecheck: mypy 'unclosed\n": "sai cú pháp",
        }
        for text, message in cases.items():
            with self.subTest(text=text):
                root = self.repo()
                write(root, "xt.yaml", text)
                with self.assertRaisesRegex(ts.ScopeError, message):
                    ts.scan(root)

    def test_missing_xt_yaml(self) -> None:
        with self.assertRaisesRegex(ts.ScopeError, "không đọc được xt.yaml"):
            ts.scan(self.repo(**{"xt.yaml": None}))


class CoverageScopeTest(RepoCase):
    def cov(self, text: str, **changes: str | None) -> set[tuple[str, str]]:
        root = self.repo(**changes)
        write(root, ".coveragerc", text)
        return {x for x in self.findings(root) if x[0] == "coverage"}

    def test_clean_source(self) -> None:
        self.assertEqual(self.cov(COVERAGERC), set())

    def test_no_source_means_nothing_is_measured(self) -> None:
        found = self.cov("[run]\nbranch = True\n")
        self.assertIn(("coverage", "scripts/xt.py"), found)
        self.assertEqual(len(found), len([1 for _ in ts.scan(self.repo()).entries]))

    def test_source_forms_commas_and_dot_slash(self) -> None:
        self.assertEqual(self.cov("[run]\nsource = ./scripts/, .claude/hooks\n"), set())

    def test_omit_patterns(self) -> None:
        for pattern in ("scripts/xt_a.py", "*/xt_a.py", "./scripts/xt_a.py", "scripts/xt_a*"):
            with self.subTest(pattern=pattern):
                found = self.cov(COVERAGERC + f"omit = {pattern}\n")
                self.assertEqual(found, {("coverage", "scripts/xt_a.py")})
        report = self.cov(COVERAGERC + "[report]\nomit = scripts/xt_a.py\n")
        self.assertEqual(report, {("coverage", "scripts/xt_a.py")})

    def test_report_include_restricts(self) -> None:
        found = self.cov(COVERAGERC + "[report]\ninclude = scripts/xt.py\n")
        self.assertNotIn(("coverage", "scripts/xt.py"), found)
        self.assertIn(("coverage", "scripts/xt_a.py"), found)

    def test_report_include_star_does_not_cross_slash(self) -> None:
        found = self.cov(COVERAGERC + "[report]\ninclude = scripts/*.py, .claude/hooks/*.py\n")
        self.assertEqual(
            found,
            {
                ("coverage", "scripts/xt_pkg/__init__.py"),
                ("coverage", "scripts/xt_pkg/m.py"),
                ("coverage", "scripts/xt_eng/__init__.py"),
                ("coverage", "scripts/xt_eng/tool.py"),
            },
        )
        one_level = self.cov(COVERAGERC + "[report]\ninclude = scripts/*/*.py, .claude/hooks/*.py\n")
        self.assertIn(("coverage", "scripts/xt.py"), one_level)
        self.assertNotIn(("coverage", "scripts/xt_pkg/m.py"), one_level)

    def test_report_include_trailing_star_and_double_star_cross_slash(self) -> None:
        for pattern in ("scripts/*", "scripts/**/*.py", "scripts/**"):
            with self.subTest(pattern=pattern):
                found = self.cov(COVERAGERC + f"[report]\ninclude = {pattern}, .claude/hooks/*\n")
                self.assertEqual(found, set())

    def test_omit_star_does_not_cross_slash(self) -> None:
        self.assertEqual(self.cov(COVERAGERC + "omit = scripts/*/m.py\n"), {("coverage", "scripts/xt_pkg/m.py")})
        deeper = self.cov(
            COVERAGERC + "omit = scripts/*/x.py\n",
            **{"scripts/xt_pkg/sub/__init__.py": "", "scripts/xt_pkg/sub/x.py": "X = 1\n"},
        )
        self.assertEqual(deeper, set())  # `*` không đi qua `/`: tệp ở sâu hơn một cấp vẫn được đo

    def test_omit_pattern_without_slash_matches_name_anywhere(self) -> None:
        self.assertEqual(self.cov(COVERAGERC + "omit = m.py\n"), {("coverage", "scripts/xt_pkg/m.py")})

    def test_namespace_packages_allow_missing_init(self) -> None:
        extra = {"scripts__newdir__x": "N = 1\n"}
        for section in ("run", "report"):
            with self.subTest(section=section):
                text = COVERAGERC + f"[{section}]\ninclude_namespace_packages = true\n"
                self.assertEqual(self.cov(text, **extra), set())
        self.assertIn(("coverage", "scripts/newdir/x.py"), self.cov(COVERAGERC, **extra))

    def test_nested_source_root_uses_longest(self) -> None:
        text = COVERAGERC + "    scripts/newdir\n"
        self.assertEqual(self.cov(text, scripts__newdir__x="N = 1\n"), set())

    def test_unreadable_config(self) -> None:
        cases = {
            "no section header\n": "không đọc được",
            "[run]\ninclude_namespace_packages = maybe\n": "không đọc được",
        }
        for text, message in cases.items():
            with self.subTest(text=text):
                root = self.repo()
                write(root, ".coveragerc", text)
                with self.assertRaisesRegex(ts.ScopeError, message):
                    ts.scan(root)

    def test_missing_coveragerc(self) -> None:
        with self.assertRaisesRegex(ts.ScopeError, "không đọc được .coveragerc"):
            ts.scan(self.repo(**{".coveragerc": None}))


class GlobMatchTest(unittest.TestCase):
    """`glob_match` theo ngữ nghĩa glob của coverage: `*` không đi qua `/`, `**` đi qua, mẫu không có `/` khớp tên."""

    def test_semantics(self) -> None:
        cases = (
            ("scripts/a.py", "scripts/*.py", True),
            ("scripts/pkg/a.py", "scripts/*.py", False),
            ("scripts/pkg/a.py", "scripts/*/a.py", True),
            ("scripts/pkg/sub/a.py", "scripts/*/a.py", False),
            ("scripts/pkg/sub/a.py", "scripts/**/a.py", True),
            ("scripts/a.py", "scripts/**/a.py", True),
            ("scripts/pkg/sub/a.py", "scripts/*", True),
            ("scripts/pkg/sub/a.py", "scripts/**", True),
            ("scripts/pkg/a.py", "*/a.py", True),
            ("a.py", "*/a.py", True),
            ("scripts/pkg/a.py", "a.py", True),
            ("scripts/pkg/ab.py", "a.py", False),
            ("scripts/pkg/a.py", "./scripts/pkg/a.py", True),
            ("scripts/a1.py", "scripts/a?.py", True),
            ("scripts/a/.py", "scripts/a?.py", False),
            ("scripts/ab.py", "scripts/a[bc].py", True),
            ("scripts/ad.py", "scripts/a[bc].py", False),
            ("scripts/a+b.py", "scripts/a+b.py", True),
            ("scripts/aab.py", "scripts/a+b.py", False),
            ("scripts/tiếng_việt.py", "scripts/tiếng_*.py", True),
            ("scripts/xt_a.py", "scripts/xt_a*", True),
        )
        for path, pattern, expected in cases:
            with self.subTest(path=path, pattern=pattern):
                self.assertEqual(ts.glob_match(path, [pattern]), expected)

    def test_any_pattern_and_empty(self) -> None:
        self.assertTrue(ts.glob_match("scripts/a.py", ["x.py", "scripts/*.py"]))
        self.assertFalse(ts.glob_match("scripts/a.py", []))

    def test_invalid_patterns_are_scope_errors(self) -> None:
        for pattern in ("scripts/***/x", "scripts/a**", "scripts/**a", "scripts/**/**", "scripts/a]"):
            with self.subTest(pattern=pattern):
                with self.assertRaisesRegex(ts.ScopeError, "mẫu glob không hợp lệ"):
                    ts.glob_match("scripts/a.py", [pattern])

    def test_invalid_omit_pattern_in_coveragerc_exits_two(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for rel, text in GOOD.items():
            write(root, rel, text)
        write(root, ".coveragerc", COVERAGERC + "omit = scripts/***/x\n")
        with self.assertRaisesRegex(ts.ScopeError, "mẫu glob không hợp lệ"):
            ts.scan(root)


class RepoOnlyTest(RepoCase):
    def test_classification_follows_repo_only_constants(self) -> None:
        extra = "REPO_ONLY_SCRIPTS = ('xt_pack.py', 'xt_a.py')\nREPO_ONLY_PACKAGES = ('xt_eng', 'xt_pkg')\n"
        root = self.repo(scripts__xt_pack=pack("xt.py").split("REPO_ONLY")[0] + extra)
        kinds = {e.path: (e.kind, e.ships) for e in ts.scan(root).entries}
        for path in ("scripts/xt_a.py", "scripts/xt_pkg/m.py", "scripts/xt_pkg/__init__.py", "scripts/xt_eng/tool.py"):
            with self.subTest(path=path):
                self.assertEqual(kinds[path], (ts.DEV_ONLY, ()))
        self.assertEqual(kinds["scripts/xt.py"], (ts.ENTRYPOINT, (ts.INSTALL, ts.PACK)))  # FIXED thắng REPO_ONLY

    def test_repo_only_module_with_main_block_is_still_dev_only_and_needs_no_manifest(self) -> None:
        root = self.repo(scripts__xt_eng__tool="T = 1\nif __name__ == '__main__':\n    pass\n")
        entry = next(e for e in ts.scan(root).entries if e.path == "scripts/xt_eng/tool.py")
        self.assertEqual((entry.kind, entry.reason), (ts.DEV_ONLY, ts.REASON_REPO_ONLY))
        self.assertEqual(self.findings(root), set())

    def test_new_repo_only_package_is_not_demanded_by_manifests(self) -> None:
        listed = pack("xt.py", "xt_a.py").replace("('xt_eng',)", "('xt_eng', 'xt_ctx')")
        root = self.repo(
            scripts__xt_pack=listed, **{"scripts/xt_ctx/__init__.py": "", "scripts/xt_ctx/m.py": "C = 1\n"}
        )
        self.assertEqual(
            self.findings(root), {("typecheck", "scripts/xt_ctx/__init__.py"), ("typecheck", "scripts/xt_ctx/m.py")}
        )

    def test_unlisted_package_is_still_production(self) -> None:
        root = self.repo(**{"scripts/xt_ctx/__init__.py": "", "scripts/xt_ctx/m.py": "C = 1\n"})
        self.assertEqual(
            self.findings(root),
            {
                ("typecheck", "scripts/xt_ctx/__init__.py"),
                ("typecheck", "scripts/xt_ctx/m.py"),
                ("manifest-install", "scripts/xt_ctx/__init__.py"),
                ("manifest-install", "scripts/xt_ctx/m.py"),
            },
        )

    def test_missing_or_bad_repo_only_constants(self) -> None:
        base = 'ARTIFACT_SCRIPTS = ("xt.py", "xt_a.py")\nPACKAGES = ("xt_pkg",)\n'
        for text, message in (
            (base, "không thấy REPO_ONLY_SCRIPTS"),
            (base + "REPO_ONLY_SCRIPTS = ()\n", "không thấy REPO_ONLY_PACKAGES"),
            (base + "REPO_ONLY_SCRIPTS = (x,)\nREPO_ONLY_PACKAGES = ()\n", "không phải hằng"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ts.ScopeError, message):
                    ts.scan(self.repo(scripts__xt_pack=text))

    def test_classify_without_repo_only_reads_this_repos_xt_pack(self) -> None:
        tree = "T = 1\n"
        self.assertEqual(ts.classify("scripts/xt_eng/x.py", tree).kind, ts.DEV_ONLY)
        self.assertEqual(ts.classify("scripts/xt_context/x.py", tree).kind, ts.DEV_ONLY)
        self.assertEqual(ts.classify("scripts/xt_derived.py", tree).kind, ts.DEV_ONLY)
        self.assertEqual(ts.classify("scripts/xt_checks/x.py", tree).kind, ts.PRODUCTION)


class ManifestReaderTest(RepoCase):
    def fails(self, message: str, **changes: str | None) -> None:
        with self.assertRaisesRegex(ts.ScopeError, message):
            ts.scan(self.repo(**changes))

    def test_real_shapes_are_read(self) -> None:
        root = self.repo()
        install = ts.install_manifest(root)
        self.assertEqual(install.scripts, frozenset({"dev-task.sh", "check-links.py", "xt_a.py", "xt.py"}))
        self.assertEqual(install.packages, frozenset({"xt_pkg", "app"}))
        self.assertTrue(install.hooks)
        pack = ts.pack_manifest(root)
        self.assertEqual(
            (pack.scripts, pack.packages, pack.hooks), (frozenset({"xt.py", "xt_a.py"}), frozenset({"xt_pkg"}), False)
        )
        self.assertFalse(pack.ships("elsewhere/x.py"))

    def test_install_py_problems(self) -> None:
        self.fails("không đọc được scripts/install.py", scripts__install=None)
        self.fails("không phân tích được scripts/install.py", scripts__install="def (:\n")
        self.fails("không thấy hàm install_framework", scripts__install="HARNESS_DIRS = []\n")
        self.fails("không thấy HARNESS_DIRS", scripts__install=INSTALL.replace("HARNESS_DIRS", "OTHER"))
        self.fails("không phải hằng", scripts__install=INSTALL.replace('["hooks", "skills"]', "[x]"))
        self.fails("phải là bộ chuỗi", scripts__install=INSTALL.replace('["hooks", "skills"]', "[1]"))
        self.fails("không thấy danh sách tệp/gói", scripts__install=INSTALL.replace("*optional_scripts", '"y.py"'))
        self.fails(
            "không thấy danh sách tệp/gói",
            scripts__install=INSTALL.replace('for name in ("xt_pkg", "app")', "for other in ()"),
        )

    def test_loop_elements_must_be_constants(self) -> None:
        self.fails("không phải hằng chuỗi", scripts__install=INSTALL.replace('"xt.py"', "variable"))
        self.fails("không phải hằng chuỗi", scripts__install=INSTALL.replace("*optional_scripts", "*unknown"))

    def test_non_literal_and_attribute_tuples_are_skipped(self) -> None:
        text = INSTALL.replace(
            "    optional_scripts = (",
            '    helper = (a, b)\n    self.attr = ("z.py",)\n    optional_scripts = (',
        )
        self.assertEqual(self.findings(self.repo(scripts__install=text)), set())

    def test_non_string_tuple_in_install_function(self) -> None:
        self.fails(
            "phải là bộ chuỗi",
            scripts__install=INSTALL.replace("optional_scripts = (", "other = (1, 2)\n    optional_scripts = ("),
        )

    def test_pack_py_problems(self) -> None:
        self.fails("không đọc được scripts/xt_pack.py", scripts__xt_pack=None)
        self.fails("không thấy ARTIFACT_SCRIPTS", scripts__xt_pack="PACKAGES = ()\n")
        self.fails("không phải hằng", scripts__xt_pack="ARTIFACT_SCRIPTS = (x,)\nPACKAGES = ()\n")
        self.fails(
            "không thấy PACKAGES", scripts__xt_pack='ARTIFACT_SCRIPTS = ("xt.py",)\nPACKAGES: tuple[str, ...] = ()\n'
        )

    def test_unreadable_bytes(self) -> None:
        root = self.repo()
        (root / "xt.yaml").write_bytes(b"\xff\xfe\x00bad")
        with self.assertRaisesRegex(ts.ScopeError, "không đọc được xt.yaml"):
            ts.scan(root)


class RepoTest(unittest.TestCase):
    """Repo thật: hợp đồng cấu trúc, không ghim số phát hiện (chúng đổi theo repo; T-5423 mới đặt cổng)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.scope = ts.scan(ROOT)

    def test_every_script_is_classified_with_reason(self) -> None:
        listed = {e.path for e in self.scope.entries}
        on_disk = {
            p.relative_to(ROOT).as_posix() for p in (ROOT / "scripts").rglob("*.py") if "__pycache__" not in p.parts
        }
        self.assertTrue(on_disk <= listed)
        self.assertIn(".claude/hooks/guard.py", listed)
        self.assertTrue(
            all(e.reason and e.kind in (ts.PRODUCTION, ts.ENTRYPOINT, ts.DEV_ONLY) for e in self.scope.entries)
        )

    def test_known_classes_and_layouts(self) -> None:
        by_path = {e.path: e for e in self.scope.entries}
        self.assertEqual(by_path["scripts/xt.py"].ships, (ts.INSTALL, ts.PACK))
        self.assertEqual(by_path["scripts/xt_eng/typecheck_scope.py"].kind, ts.DEV_ONLY)
        self.assertEqual(by_path["scripts/xt_pack.py"].kind, ts.DEV_ONLY)
        self.assertEqual(by_path["scripts/xt_derived.py"].kind, ts.DEV_ONLY)

    def test_real_manifests_match_xt_pack_constants(self) -> None:
        import xt_pack

        pack = ts.pack_manifest(ROOT)
        self.assertEqual(pack.scripts, frozenset(xt_pack.ARTIFACT_SCRIPTS))
        self.assertEqual(pack.packages, frozenset(xt_pack.PACKAGES))
        install = ts.install_manifest(ROOT)
        self.assertIn("xt.py", install.scripts)
        self.assertIn("xt_checks", install.packages)
        self.assertTrue(install.hooks)

    def test_real_typecheck_and_coverage_scope_are_readable(self) -> None:
        self.assertTrue(ts.typecheck_scope(ROOT).strict)
        self.assertIn("scripts/xt_eng", ts.typecheck_scope(ROOT).paths)
        self.assertEqual(ts.coverage_scope(ROOT).sources, ("scripts", ".claude/hooks"))

    def test_repo_only_constants_drive_classification_and_xt_context_is_typechecked(self) -> None:
        import xt_pack

        only = ts.repo_only(ROOT)
        self.assertEqual(
            (only.scripts, only.packages), (frozenset(xt_pack.REPO_ONLY_SCRIPTS), frozenset(xt_pack.REPO_ONLY_PACKAGES))
        )
        by_path = {e.path: e for e in self.scope.entries}
        self.assertEqual(by_path["scripts/xt_context/index.py"].kind, ts.DEV_ONLY)
        self.assertEqual(by_path["scripts/xt_history.py"].kind, ts.DEV_ONLY)
        self.assertIn("scripts/xt_context", ts.typecheck_scope(ROOT).paths)
        self.assertEqual({f for f in self.scope.findings if f.check in ("typecheck", "manifest-install")}, set())

    def test_findings_are_sorted_and_stable(self) -> None:
        keys = [(f.check, f.path, f.detail) for f in self.scope.findings]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(ts.scan(ROOT), self.scope)


class CliTest(RepoCase):
    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ts.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_report_text_with_findings_exits_zero(self) -> None:
        root = self.repo(scripts__newdir__x="N = 1\n")
        code, out, err = self.run_main("report", "--repo", str(root))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("manifest-install (1):", out)
        self.assertIn("coverage (1):", out)
        self.assertIn("[build-dev-only] scripts/xt_pack.py", out)
        self.assertIn("chế độ báo cáo, exit 0", out)

    def test_report_text_clean(self) -> None:
        code, out, _ = self.run_main("report", "--repo", str(self.repo()))
        self.assertEqual(code, 0)
        self.assertIn("0 phát hiện", out)
        self.assertNotIn("(1):", out)

    def test_report_json_is_stable(self) -> None:
        root = self.repo(scripts__xt_new="N = 1\n")
        code, out, _ = self.run_main("report", "--repo", str(root), "--json")
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual((doc["schema"], doc["task"]), (1, "T-5405"))
        self.assertEqual(self.run_main("report", "--repo", str(root), "--json")[1], out)
        self.assertEqual({f["check"] for f in doc["findings"]}, {"typecheck", "manifest-install"})
        self.assertTrue(all(set(e) == {"path", "kind", "reason", "ships"} for e in doc["entries"]))

    def test_unreadable_source_exits_two_without_path_leak(self) -> None:
        root = self.repo(**{"xt.yaml": None})
        code, out, err = self.run_main("report", "--repo", str(root))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("LỖI:", err)
        self.assertNotIn(str(root), err)

    def test_main_guard_runs_report(self) -> None:
        argv = ["typecheck_scope.py", "report", "--repo", str(self.repo())]
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(sys, "argv", argv):
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "typecheck_scope.py"), run_name="__main__")
        self.assertEqual(caught.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
