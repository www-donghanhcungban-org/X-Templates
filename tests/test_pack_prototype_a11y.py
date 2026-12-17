"""Thanh báo prototype của gói web-api-ts: bài e2e có kiểm bàn phím, focus và tiếp cận, mã thanh có tên truy cập.

Bài e2e chạy thật trên Chromium ở job CI `pack-acceptance`; ở đây chỉ kiểm tĩnh (khoá văn bản, cú pháp) và các hàm
thuần (tương phản) nên không cần trình duyệt. Mỗi khoá văn bản có một ca âm: bản sao trong bộ nhớ đã xoá khoá thì
`missing()` phải báo đúng khoá đó, để bài e2e bị rút ruột thì test này đỏ.
"""

import ast
import io
import re
import runpy
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
STARTER = ROOT / "framework/templates/packs/web-api-ts/starter"
E2E = STARTER / "tests_e2e/pack_prototype.py"
BOOT = STARTER / "prototype/boot.js"
BAR_CSS = STARTER / "prototype/prototype.css"
APP_CSS = STARTER / "src/notes-ui/app.css"

# Mỗi hành vi: tên -> các khoá văn bản bắt buộc có trong bài e2e.
MARKERS = {
    "tab-vao-thanh": ('keyboard.press("Tab")', "expect(reset).to_be_focused()"),
    "thu-tu-focus": ('expect(page.locator("#email")).to_be_focused()', "Thứ tự focus"),
    "ten-truy-cap": ('get_by_role("button", name=RESET)', 'get_by_role("complementary", name=BAR_NAME)'),
    "focus-visible": ("el.matches(':focus-visible')", "style.outlineStyle", "RING_CONTRAST"),
    "enter": ('reset_by_key(view, "Enter")',),
    "space": ('reset_by_key(view, "Space")', "page.keyboard.press(key)"),
    "khong-bay-ban-phim": ('keyboard.press("Shift+Tab")', "Tab không ra khỏi thanh báo prototype"),
    "quet-tiep-can": ("axe.run('.prototype-bar'", "thiếu aria-label", 'contrast_ratio(item["color"], item["back"])'),
    "noi-vao-hanh-trinh": ("    banner_accessibility(view)", "    banner_keyboard(view)"),
    "ghi-chu-gioi-han-quet": ("chỉ phát hiện một phần",),
}


def missing(source: str) -> list[str]:
    return [name for name, keys in MARKERS.items() if any(key not in source for key in keys)]


def load_e2e() -> dict:
    # Mô phỏng Playwright như tests/test_pack_ui.py: không cần tải Chromium.
    with patch.dict(sys.modules, {"playwright": MagicMock(), "playwright.sync_api": MagicMock()}):
        return runpy.run_path(str(E2E))


def rgb(hex_color: str) -> str:
    value = hex_color.lstrip("#")
    return "rgb({}, {}, {})".format(*(int(value[i : i + 2], 16) for i in (0, 2, 4)))


def token(name: str) -> str:
    found = re.search(rf"--{re.escape(name)}:\s*(#[0-9a-fA-F]{{6}});", APP_CSS.read_text(encoding="utf-8"))
    assert found is not None, name
    return rgb(found.group(1))


class PrototypeKeyboardAndScanTest(unittest.TestCase):
    def setUp(self):
        self.source = E2E.read_text(encoding="utf-8")

    def assert_has(self, name: str):
        self.assertNotIn(name, missing(self.source))
        for key in MARKERS[name]:
            self.assertIn(key, self.source)

    def test_e2e_is_valid_python(self):
        ast.parse(self.source, filename=str(E2E))
        compile(self.source, str(E2E), "exec")

    def test_tab_reaches_the_banner_first(self):
        self.assert_has("tab-vao-thanh")

    def test_focus_order_moves_on_to_main_content(self):
        self.assert_has("thu-tu-focus")

    def test_banner_control_is_found_by_accessible_name(self):
        self.assert_has("ten-truy-cap")

    def test_focus_ring_is_measured_from_computed_style(self):
        self.assert_has("focus-visible")

    def test_enter_activates_the_banner_button(self):
        self.assert_has("enter")

    def test_space_activates_the_banner_button(self):
        self.assert_has("space")

    def test_keyboard_trap_is_checked_both_directions(self):
        self.assert_has("khong-bay-ban-phim")

    def test_accessibility_scan_covers_the_banner(self):
        self.assert_has("quet-tiep-can")

    def test_checks_run_inside_the_journey_before_the_demo_flow(self):
        self.assert_has("noi-vao-hanh-trinh")
        journey = self.source[self.source.index("def journey(") :]
        self.assertLess(journey.index("banner_accessibility(view)"), journey.index("banner_keyboard(view)"))
        self.assertLess(journey.index("banner_keyboard(view)"), journey.index("view.open()\n    view.shot"))

    def test_docstring_admits_automatic_scan_finds_only_part(self):
        self.assert_has("ghi-chu-gioi-han-quet")
        self.assertIn("không thêm phụ thuộc", ast.get_docstring(ast.parse(self.source)) or "")

    def test_real_file_has_every_marker(self):
        self.assertEqual(missing(self.source), [])

    def test_mutation_removing_a_marker_is_caught(self):
        for name, keys in MARKERS.items():
            for key in keys:
                with self.subTest(name=name, key=key):
                    self.assertEqual(missing(self.source.replace(key, "")), [name])

    def test_mutation_empty_source_misses_everything(self):
        self.assertEqual(missing(""), list(MARKERS))


class BannerMarkupTest(unittest.TestCase):
    def setUp(self):
        self.boot = BOOT.read_text(encoding="utf-8")

    def test_banner_is_a_labelled_complementary_landmark(self):
        self.assertIn('createElement("aside")', self.boot)
        label = re.search(r'bar\.setAttribute\("aria-label", "([^"]+)"\)', self.boot)
        self.assertIsNotNone(label)
        assert label is not None
        self.assertTrue(label.group(1).strip())
        # Bài e2e tìm vùng theo đúng tên này: lệch tên thì bài e2e không thấy thanh.
        self.assertIn(f'BAR_NAME = "{label.group(1)}"', E2E.read_text(encoding="utf-8"))

    def test_banner_button_has_text_name_and_is_not_a_submit(self):
        self.assertIn('reset.type = "button"', self.boot)
        text = re.search(r'reset\.textContent = "([^"]+)"', self.boot)
        self.assertIsNotNone(text)
        assert text is not None
        self.assertIn(f'RESET = "{text.group(1)}"', E2E.read_text(encoding="utf-8"))

    def test_banner_comes_first_in_dom_so_tab_reaches_it_first(self):
        self.assertIn("document.body.prepend(bar)", self.boot)

    def test_banner_colors_come_from_tokens_that_the_e2e_measures(self):
        css = BAR_CSS.read_text(encoding="utf-8")
        self.assertIn("background: var(--surface-notice)", css)
        self.assertIn("color: var(--text-main)", css)
        self.assertRegex(
            APP_CSS.read_text(encoding="utf-8"), r":focus-visible\s*\{\s*outline: 3px solid var\(--ring-focus\)"
        )


class ContrastHelperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = load_e2e()

    def test_black_on_white_is_twenty_one(self):
        self.assertAlmostEqual(self.ns["contrast_ratio"]("rgb(0, 0, 0)", "rgb(255, 255, 255)"), 21.0, places=6)

    def test_same_color_is_one_and_order_does_not_matter(self):
        ratio = self.ns["contrast_ratio"]
        self.assertAlmostEqual(ratio("rgb(10, 20, 30)", "rgb(10, 20, 30)"), 1.0)
        self.assertAlmostEqual(ratio("rgb(1, 2, 3)", "rgb(200, 210, 220)"), ratio("rgb(200, 210, 220)", "rgb(1, 2, 3)"))

    def test_rgba_with_full_alpha_is_accepted_and_partial_alpha_is_refused(self):
        ratio = self.ns["contrast_ratio"]
        self.assertAlmostEqual(ratio("rgba(0, 0, 0, 1)", "rgb(255, 255, 255)"), 21.0, places=6)
        failure = self.ns["PrototypeFailure"]
        for translucent in ("rgba(0, 0, 0, 0.5)", "rgb(0 0 0 / 50%)"):
            with self.subTest(color=translucent), self.assertRaisesRegex(failure, "trong suốt"):
                ratio(translucent, "rgb(255, 255, 255)")

    def test_unknown_color_format_is_refused_not_guessed(self):
        with self.assertRaisesRegex(self.ns["PrototypeFailure"], "định dạng lạ"):
            self.ns["contrast_ratio"]("color(display-p3 1 0 0)", "rgb(255, 255, 255)")
        with self.assertRaisesRegex(self.ns["PrototypeFailure"], "định dạng lạ"):
            self.ns["contrast_ratio"]("", "rgb(255, 255, 255)")

    def test_declared_tokens_meet_the_thresholds_the_e2e_enforces(self):
        ratio = self.ns["contrast_ratio"]
        notice = token("surface-notice")
        self.assertGreaterEqual(ratio(token("text-main"), notice), self.ns["TEXT_CONTRAST"])
        self.assertGreaterEqual(ratio(token("primary"), notice), self.ns["TEXT_CONTRAST"])
        self.assertGreaterEqual(ratio(token("ring-focus"), notice), self.ns["RING_CONTRAST"])

    def test_threshold_rejects_a_pale_ring(self):
        # Đối chứng: một vòng focus nhạt trên cùng nền phải thấp hơn ngưỡng 3:1.
        self.assertLess(
            self.ns["contrast_ratio"]("rgb(200, 210, 200)", token("surface-notice")), self.ns["RING_CONTRAST"]
        )

    def test_cli_rejects_a_missing_axe_file(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as stop:
            self.ns["main"](["--axe", str(ROOT / "khong-co-tep-axe.js")])
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("--axe", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
