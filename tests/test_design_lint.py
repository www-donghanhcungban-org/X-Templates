"""T-5714: bộ kiểm tĩnh tín hiệu giao diện đại trà — mỗi luật có ca dương, ca âm, ca miễn; mặc định chỉ cảnh báo."""

from __future__ import annotations

import contextlib
import io
import runpy
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_design_lint as dl

SCRIPT = ROOT / "scripts" / "xt_design_lint.py"


def ids(text: str) -> list[str]:
    """Danh sách id luật bị báo cho một văn bản."""
    return [f.rule for f in dl.scan_text("x.html", text)[0]]


def hits(text: str) -> list[tuple[int, str]]:
    return [(f.line, f.rule) for f in dl.scan_text("x.html", text)[0]]


class RuleCase(unittest.TestCase):
    """Dương: mẫu bị báo đúng một luật; âm: mẫu giống nhưng hợp lệ thì không báo gì."""

    def positive(self, rule: str, *samples: str) -> None:
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(ids(sample), [rule])

    def negative(self, *samples: str) -> None:
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(ids(sample), [])


class Registry(unittest.TestCase):
    def test_rules_are_stable_and_warn_by_default(self) -> None:
        self.assertEqual([r.id for r in dl.RULES], [f"DL-00{n}" for n in range(1, 10)])
        for rule in dl.RULES:
            with self.subTest(rule=rule.id):
                self.assertEqual(rule.level, "warn")
                self.assertTrue(rule.name)
                self.assertIn("§6.1", rule.reason)


class CopyRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-001",
            "<h1>Empower your workflow</h1>",
            "<p>Lorem ipsum dolor sit amet</p>",
            "<p>LOREM   IPSUM</p>",
            "<h2>Your text here</h2>",
            "<h2>your headline here</h2>",
        )

    def test_negative(self) -> None:
        self.negative(
            "<h1>Lập hoá đơn cho tiệm sửa xe</h1>",
            "<p>Liên hệ Lorem Hernandez, phụ trách kho.</p>",
            "<p>Empowerment là chủ đề buổi họp</p>",
            "<p>Nhập tiêu đề của bạn ở đây</p>",
        )


class GradientRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-002",
            ".hero { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }",
            ".hero { background: linear-gradient(to right, purple, pink); }",
            ".a { background: radial-gradient(circle, #a0f, #f0a); }",
            ".a { background: conic-gradient(from 0deg, rgb(160, 50, 220), rgba(240 60 170 / 0.9)); }",
            ".a { background: linear-gradient(hsl(280, 70%, 50%), hsl(320deg 80% 55%)); }",
            '<div class="bg-gradient-to-r from-purple-500 via-pink-500 to-red-500">',
            ".a {\n  background: linear-gradient(\n    135deg,\n    #667eea,\n    #764ba2\n  );\n}",
        )

    def test_negative(self) -> None:
        self.negative(
            ".a { background: linear-gradient(#0ea5e9, #14b8a6); }",
            ".a { background: linear-gradient(rgba(0, 0, 0, 0.5), rgba(0, 0, 0, 0)); }",
            ".a { background: linear-gradient(#764ba2, #ffffff); }",
            ".a { background: linear-gradient(#1a0033, #12001f); }",
            ".a { background: linear-gradient(#fff0ff, #ffe6ff); }",
            ".a { background: #764ba2; }",
            '<div class="bg-gradient-to-r from-purple-500 to-white">',
            '<div class="text-purple-500 bg-pink-100">',
            ".a { background: linear-gradient(hsl(200, 70%, 50%), hsl(180, 70%, 50%)); }",
        )

    def test_line_numbers_point_at_gradient_start(self) -> None:
        self.assertEqual(hits("\n\n.a { background: linear-gradient(#667eea, #764ba2); }"), [(3, "DL-002")])


class BlurGlowRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-003",
            ".a { backdrop-filter: blur(12px); }",
            ".a { filter: blur(4px) saturate(1.2); }",
            '<nav class="sticky backdrop-blur-md">',
            '<nav class="backdrop-blur">',
            '<div class="blur-[6px]">',
            '<div class="blur-xl">',
            ".a { box-shadow: 0 0 24px #0ff; }",
            ".a { text-shadow: 0px 0px 16px #f0f; }",
        )

    def test_negative(self) -> None:
        self.negative(
            "input.blur();",
            'el.addEventListener("blur", save);',
            "<input onBlur={save} />",
            ".a { box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1); }",
            ".a { box-shadow: 0 0 8px red; }",
            ".a { box-shadow: 0 0 0 3px #38f; }",
            ".a { filter: grayscale(1); }",
            '<div class="blur-none">',
        )


class FontRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-004",
            "body { font-family: Inter, sans-serif; }",
            'body { font-family: "Inter", sans-serif; }',
            "body { font-family: system-ui; }",
            "body { font-family: -apple-system, BlinkMacSystemFont; }",
            'const s = { fontFamily: "Inter, sans-serif" };',
            "body { font-family: Arial, Helvetica, sans-serif }",
        )

    def test_negative(self) -> None:
        self.negative(
            'body { font-family: "Be Vietnam Pro", Inter, sans-serif; }',
            "body { font-family: var(--font-body); }",
            "body { font-family: 'Source Serif 4', serif; }",
            "body { font-family: Interstate, sans-serif; }",
            "body { font-size: 16px; }",
        )


class IconRule(RuleCase):
    def test_positive_reports_second_set(self) -> None:
        text = 'import { Home } from "lucide-react";\nimport { FaBeer } from "react-icons/fa";\n'
        self.assertEqual(hits(text), [(2, "DL-005")])

    def test_react_icons_subsets_are_distinct_sets(self) -> None:
        self.positive("DL-005", 'import { A } from "react-icons/fa";\nimport { B } from "react-icons/md";')

    def test_every_family_is_recognised(self) -> None:
        families = [
            "heroicons",
            "@fortawesome/fontawesome-free",
            "font-awesome.min.css",
            "material-icons",
            "material-symbols",
            "@mui/icons-material",
            "@tabler/icons-react",
            "@phosphor-icons/react",
            "react-feather",
            "feather-icons",
            "bootstrap-icons",
            "remixicon",
        ]
        for family in families:
            with self.subTest(family=family):
                self.assertEqual(ids(f'import "lucide";\nimport "{family}";'), ["DL-005"])

    def test_negative(self) -> None:
        self.negative(
            'import { A } from "lucide-react";\nimport { B } from "lucide-react";',
            'import { A } from "react-icons/fa";\nimport { B } from "react-icons/fa";',
            'import { A } from "heroicons";',
            "<p>không có icon nào</p>",
        )


class UniversalMotionRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-006",
            "* { transition: all 0.3s; }",
            "*::before { animation: pulse 1s; }",
            "*, *::after { transition-duration: 1s; }",
            "html { margin: 0 }\n*,\n*::before {\n  animation: x 1s;\n}",
        )

    def test_line_points_at_selector(self) -> None:
        self.assertEqual(hits("a { color: red }\n\n* {\n  transition: all 1s;\n}"), [(3, "DL-006")])

    def test_negative(self) -> None:
        self.negative(
            "* { box-sizing: border-box; margin: 0; }",
            ".btn { transition: color 0.2s; }",
            "/* transition cho mọi phần tử */ .a { color: red; }",
            "* { margin: 0 }\n.btn { transition: color 0.2s }",
        )


class InfiniteRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-007",
            ".spin { animation: spin 1s linear infinite; }",
            ".spin { animation-iteration-count: infinite; }",
            "el.animate(frames, { duration: 1000, iterations: Infinity });",
        )

    def test_reduced_motion_in_file_clears_it(self) -> None:
        css = ".spin { animation: spin 1s linear infinite; }\n@media (prefers-reduced-motion: reduce) {\n .spin { animation: none; }\n}"
        self.negative(css)

    def test_negative(self) -> None:
        self.negative(
            ".a { animation: fade 1s ease 2; }",
            "<p>Trang có infinite scroll cho danh sách đơn.</p>",
            "const n = Infinity;",
        )


class CardsRule(RuleCase):
    def test_positive_reports_first_card(self) -> None:
        text = '<p>x</p>\n<div class="card">a</div>\n<div class="card">b</div>\n<div class="card">c</div>'
        self.assertEqual(hits(text), [(2, "DL-008")])

    def test_positive_variants(self) -> None:
        self.positive("DL-008", *['<li class="feature-card">1</li>' * 3, '<li className="feature">1</li>' * 3])

    def test_cards_need_not_be_adjacent_or_unquoted(self) -> None:
        text = (
            '<div class=\'card  shadow\'></div>\n<hr>\n<div class="card shadow"></div>\n<div class="card shadow"></div>'
        )
        self.assertEqual(hits(text), [(1, "DL-008")])

    def test_negative(self) -> None:
        self.negative(
            '<div class="card">a</div><div class="card">b</div>',
            '<div class="card">a</div><div class="card featured">b</div><div class="card wide">c</div>',
            '<h3 class="card-title">a</h3><h3 class="card-title">b</h3><h3 class="card-title">c</h3>',
            "<div class={card}></div>" * 3,
            '<p class="note">a</p>' * 4,
        )


class StockRule(RuleCase):
    def test_positive(self) -> None:
        self.positive(
            "DL-009",
            '<img src="https://images.unsplash.com/photo-1?w=800">',
            '<img src="https://picsum.photos/200">',
            ".a { background: url(https://images.pexels.com/x.jpg); }",
            '<img src="https://placehold.co/600x400">',
        )

    def test_negative(self) -> None:
        self.negative('<img src="/assets/team/an.jpg">', '<a href="https://example.com/anh">ảnh</a>')


class Waivers(unittest.TestCase):
    SAMPLE = "<h1>Empower your workflow</h1>"

    def test_waiver_on_previous_line(self) -> None:
        text = f"<!-- design-lint-ignore: DL-001 — tên chiến dịch do khách chọn -->\n{self.SAMPLE}"
        self.assertEqual(dl.scan_text("x.html", text), ([], 1))

    def test_waiver_on_same_line(self) -> None:
        text = f"{self.SAMPLE} <!-- design-lint-ignore: DL-001 — khẩu hiệu có trong brief -->"
        self.assertEqual(dl.scan_text("x.html", text), ([], 1))

    def test_comment_closers_are_not_a_reason(self) -> None:
        for closer in ("*/", "-->", "--!>", "}}", "*}"):
            with self.subTest(closer=closer):
                text = f"/* design-lint-ignore: DL-001 — {closer}\n{self.SAMPLE}"
                self.assertEqual(sorted(ids(text)), ["DL-000", "DL-001"])

    def test_reason_before_closers_counts(self) -> None:
        for closer in ("*/", "-->", "--!>", "}}", "*}"):
            with self.subTest(closer=closer):
                text = f"/* design-lint-ignore: DL-001 - có lý do {closer}\n{self.SAMPLE}"
                self.assertEqual(ids(text), [])

    def test_missing_reason_does_not_waive_and_reports_error(self) -> None:
        for waiver in (
            "<!-- design-lint-ignore: DL-001 -->",
            "<!-- design-lint-ignore: DL-001 — -->",
            "<!-- design-lint-ignore: DL-001 —    -->",
        ):
            with self.subTest(waiver=waiver):
                findings, waived = dl.scan_text("x.html", f"{waiver}\n{self.SAMPLE}")
                self.assertEqual(waived, 0)
                self.assertEqual(
                    [(f.line, f.rule, f.level) for f in findings], [(1, "DL-000", "error"), (2, "DL-001", "warn")]
                )

    def test_unknown_or_malformed_id_is_an_error(self) -> None:
        for waiver in (
            "<!-- design-lint-ignore: DL-999 — lý do -->",
            "<!-- design-lint-ignore: gradient — lý do -->",
            "<!-- design-lint-ignore: -->",
        ):
            with self.subTest(waiver=waiver):
                self.assertEqual(sorted(ids(f"{waiver}\n{self.SAMPLE}")), ["DL-000", "DL-001"])

    def test_waiver_is_per_rule_and_per_line(self) -> None:
        other = f"<!-- design-lint-ignore: DL-009 — ảnh có nguồn -->\n{self.SAMPLE}"
        self.assertEqual(ids(other), ["DL-001"])
        far = f"<!-- design-lint-ignore: DL-001 — lý do -->\n\n{self.SAMPLE}"
        self.assertEqual(ids(far), ["DL-001"])

    def test_every_rule_can_be_waived_with_reason(self) -> None:
        samples = {
            "DL-001": "<h1>Empower your workflow</h1>",
            "DL-002": ".a { background: linear-gradient(#667eea, #764ba2); }",
            "DL-003": ".a { backdrop-filter: blur(8px); }",
            "DL-004": "body { font-family: Inter, sans-serif; }",
            "DL-006": "* { transition: all 1s; }",
            "DL-007": ".a { animation: s 1s infinite; }",
            "DL-009": '<img src="https://picsum.photos/1">',
        }
        for rule, sample in samples.items():
            with self.subTest(rule=rule):
                self.assertEqual([r for r in ids(sample)], [rule])
                waived = f"/* design-lint-ignore: {rule} — có lý do */\n{sample}"
                self.assertEqual(dl.scan_text("x.css", waived), ([], 1))

    def test_icon_and_card_rules_can_be_waived(self) -> None:
        icons = (
            'import "lucide";\n/* design-lint-ignore: DL-005 — bộ thương hiệu + bộ logo đối tác */\nimport "heroicons";'
        )
        self.assertEqual(dl.scan_text("x.js", icons), ([], 1))
        cards = "/* design-lint-ignore: DL-008 — ba gói giá cùng vai trò */\n" + '<div class="card"></div>\n' * 3
        self.assertEqual(dl.scan_text("x.html", cards), ([], 1))


class FileHandling(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="xt-designlint-")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def write(self, name: str, data: str | bytes) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            path.write_text(data, encoding="utf-8")
        else:
            path.write_bytes(data)
        return path

    def test_empty_file(self) -> None:
        self.assertEqual(dl.scan_file(self.write("a.html", "")), ([], 0))

    def test_binary_file_is_skipped(self) -> None:
        self.assertEqual(dl.scan_file(self.write("a.js", b"\x00\x01Lorem ipsum\x00")), ([], 0))

    def test_invalid_utf8_does_not_crash(self) -> None:
        findings, _ = dl.scan_file(self.write("a.html", b"\xff\xfe<h1>Lorem ipsum \xc3</h1>"))
        self.assertEqual([f.rule for f in findings], ["DL-001"])

    def test_oversized_file_is_skipped(self) -> None:
        path = self.write("a.js", "Lorem ipsum")
        with unittest.mock.patch.object(dl, "MAX_BYTES", 5):
            self.assertEqual(dl.scan_file(path), ([], 0))

    def test_unicode_is_kept(self) -> None:
        findings, _ = dl.scan_file(self.write("a.html", "<p>Tiếng Việt có dấu</p>\n<h1>Empower your workflow</h1>\n"))
        self.assertEqual([(f.line, f.rule) for f in findings], [(2, "DL-001")])

    def test_unicode_line_separator_does_not_shift_lines(self) -> None:
        findings, _ = dl.scan_file(self.write("a.html", "<p>a\u2028b</p>\n<h1>Lorem ipsum</h1>"))
        self.assertEqual([f.line for f in findings], [2])

    def test_read_error_becomes_an_error_finding(self) -> None:
        path = self.write("a.html", "x")
        with unittest.mock.patch.object(Path, "read_bytes", side_effect=PermissionError(13, "Permission denied")):
            findings, waived = dl.scan_file(path)
        self.assertEqual(waived, 0)
        self.assertEqual([(f.rule, f.level) for f in findings], [("DL-000", "error")])
        self.assertIn("Permission denied", findings[0].message)

    def test_read_error_without_strerror(self) -> None:
        path = self.write("a.html", "x")
        with unittest.mock.patch.object(Path, "read_bytes", side_effect=OSError("hỏng")):
            findings, _ = dl.scan_file(path)
        self.assertIn("hỏng", findings[0].message)

    def test_collect_skips_vendor_dirs_and_other_extensions(self) -> None:
        for name in ("src/a.tsx", "src/deep/b.CSS", "c.vue", "node_modules/x/d.js", "dist/e.js", ".git/f.html"):
            self.write(name, "")
        for name in ("src/logo.png", "README.md", "src/g.py"):
            self.write(name, "")
        names = sorted(p.relative_to(self.root).as_posix() for p in dl.collect_files(self.root))
        self.assertEqual(names, ["c.vue", "src/a.tsx", "src/deep/b.CSS"])

    def test_explicit_file_is_scanned_whatever_its_extension(self) -> None:
        path = self.write("page.txt", "x")
        self.assertEqual(dl.collect_files(path), [path])

    def test_scan_paths_counts_files_and_waived(self) -> None:
        self.write("a.html", "<h1>Lorem ipsum</h1>")
        self.write("b.html", "/* design-lint-ignore: DL-001 — mẫu minh hoạ */\n<h1>Lorem ipsum</h1>")
        report = dl.scan_paths([self.root])
        self.assertEqual((report.files, report.waived, len(report.findings)), (2, 1, 1))


class Cli(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="xt-designlint-")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def run_cli(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = dl.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def page(self, name: str, text: str) -> Path:
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_clean_tree_exits_zero_even_when_strict(self) -> None:
        self.page("a.html", "<h1>Lập hoá đơn</h1>")
        for flags in ((), ("--strict",)):
            code, out, _ = self.run_cli(str(self.root), *flags)
            self.assertEqual(code, 0)
            self.assertIn("0 cảnh báo", out)

    def test_warnings_do_not_fail_by_default(self) -> None:
        page = self.page("a.html", "<p>ok</p>\n<h1>Empower your workflow</h1>")
        code, out, _ = self.run_cli(str(page))
        self.assertEqual(code, 0)
        self.assertIn(f"{page}:2: [warn] DL-001 ", out)
        self.assertIn("1 cảnh báo", out)

    def test_strict_fails_on_unwaived_warning(self) -> None:
        page = self.page("a.html", "<h1>Empower your workflow</h1>")
        self.assertEqual(self.run_cli("--strict", str(page))[0], 1)

    def test_strict_passes_when_every_warning_is_waived(self) -> None:
        page = self.page(
            "a.html", "<!-- design-lint-ignore: DL-001 — khẩu hiệu trong brief -->\n<h1>Empower your workflow</h1>"
        )
        code, out, _ = self.run_cli("--strict", str(page))
        self.assertEqual(code, 0)
        self.assertIn("1 đã miễn", out)

    def test_bad_waiver_fails_even_without_strict(self) -> None:
        page = self.page("a.html", "<!-- design-lint-ignore: DL-001 -->")
        code, out, _ = self.run_cli(str(page))
        self.assertEqual(code, 1)
        self.assertIn(f"{page}:1: [error] DL-000 ", out)
        self.assertIn("1 lỗi", out)

    def test_missing_path_is_usage_error(self) -> None:
        page = self.page("a.html", "")
        code, out, err = self.run_cli(str(page), str(self.root / "khong-co"))
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("không thấy đường dẫn", err)
        self.assertIn("khong-co", err)

    def test_no_arguments_is_usage_error(self) -> None:
        with self.assertRaises(SystemExit) as ctx, contextlib.redirect_stderr(io.StringIO()):
            dl.main([])
        self.assertEqual(ctx.exception.code, 2)

    def test_main_reads_sys_argv_by_default(self) -> None:
        page = self.page("a.html", "<h1>Lập hoá đơn</h1>")
        with (
            unittest.mock.patch.object(sys, "argv", ["xt_design_lint.py", str(page)]),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(dl.main(), 0)

    def test_script_entry_point(self) -> None:
        argv = ["xt_design_lint.py", str(self.root / "khong-co")]
        with unittest.mock.patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                runpy.run_path(str(SCRIPT), run_name="__main__")
        self.assertEqual(ctx.exception.code, 2)


class ExitCode(unittest.TestCase):
    def test_matrix(self) -> None:
        warn = dl.Finding("x", 1, "DL-001", "warn", "m")
        error = dl.Finding("x", 1, "DL-000", "error", "m")
        cases = [
            ([], False, 0),
            ([], True, 0),
            ([warn], False, 0),
            ([warn], True, 1),
            ([error], False, 1),
            ([warn, error], True, 1),
        ]
        for findings, strict, expected in cases:
            with self.subTest(n=len(findings), strict=strict):
                self.assertEqual(dl.exit_code(dl.Report(findings=list(findings)), strict), expected)


if __name__ == "__main__":
    unittest.main()
