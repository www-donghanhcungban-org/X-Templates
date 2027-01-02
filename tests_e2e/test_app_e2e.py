"""E2E trình duyệt cho app cục bộ `xt.py app` (T-1992, D-133, PRF-WEB-006): 8 màn × 2 viewport, console sạch, không
cuộn ngang ở 390 px, đi được bằng bàn phím, axe 0 vi phạm `critical`/`serious`, một luồng ghi BLUEPRINT.md.

Chạy cục bộ bằng `pip install --require-hashes -r requirements-e2e.txt`, `python -m playwright install --only-shell chromium`
rồi `python3 -m unittest discover -s tests_e2e`. CI thử mở Chromium và chỉ cài thư viện hệ thống khi thiếu.
`XT_E2E_CHROMIUM=<đường chrome/headless_shell>` dùng
trình duyệt có sẵn thay bản Playwright tải. Máy chủ là `xt_app.server.make_server` thật (cổng 0, thread) trên dự án tạm;
`xt._gh_api` bị thay bằng hàm ném `PrInputError` — không gọi `gh`/mạng.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import unittest.mock as mock
from urllib.parse import urlsplit

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
from xt_app import server

FW = ROOT / "framework"
STATIC = ROOT / "scripts" / "app"
AXE = Path(__file__).resolve().parent / "vendor" / "axe" / "axe.min.js"
# axe được phục vụ bằng `page.route` dưới đúng origin của app nên CSP `script-src 'self'` của app vẫn nguyên (không
# `bypass_csp`): axe là công cụ kiểm của test, không phải mã app, và không nằm trong scripts/app.
AXE_PATH = "/__e2e__/axe.min.js"
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
BLOCKING = ("critical", "serious")
VIEWPORTS = {"desktop": (1280, 800), "mobile": (390, 844)}
SCREENS: Tuple[Tuple[str, str], ...] = (
    ("", "Tổng quan"),
    ("catalog", "Thư viện yêu cầu"),
    ("compose", "Ghép blueprint"),
    ("blueprint", "Tiến độ blueprint"),
    ("plan", "Kế hoạch và phân chia việc"),
    ("loop", "Vòng tự động"),
    ("pr", "PR"),
    ("registry", "Registry sản phẩm"),
)
TIMEOUT_MS = 20000

PLAN = """# PLAN

## Lát 1
- [x] `T-001` dựng khung (files: src/a.py)
- [ ] `T-002` màn chính — Gate: `true` (sau: T-001; files: src/b.py)
- [ ] `T-003` kiểm sâu (exec: deep) (sau: T-002; files: src/c.py)
"""
DECISIONS = """# Nhật ký quyết định

### D-001 · 2026-10-21T10:00:00+00:00 · Chọn cách lưu

- Phương án: (1) Tệp · (2) SQLite
- Chọn: Tệp
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 3: đơn giản.
- Đường lùi: đổi sang SQLite
"""
ADR = "# ADR-0001: Dùng tệp phẳng\n\n- **Trạng thái:** Đã chấp nhận\n"
REGISTRY = """{"schema": 1, "products": [{"repo": "owner/a-very-long-product-repository-name-for-narrow-table", "owner": "o",
 "type": "web-api", "risk": "high", "core": "1.0.0", "pack": null, "environments": ["prod"], "slo": "",
 "release": {"version": "1.0.0", "date": "2026-10-01", "digest": null},
 "exceptions": [{"id": "EX-1", "until": "2020-01-01", "why": "<script>alert(1)</script>"}]}]}"""

_pw: Optional[Playwright] = None
_browser: Optional[Browser] = None
_gh_patch = mock.patch.object(xt, "_gh_api", side_effect=xt.PrInputError("không có gh"))


def setUpModule() -> None:
    global _pw, _browser
    _gh_patch.start()
    _pw = sync_playwright().start()
    exe = os.environ.get("XT_E2E_CHROMIUM") or None
    _browser = _pw.chromium.launch(executable_path=exe)


def tearDownModule() -> None:
    if _browser is not None:
        _browser.close()
    if _pw is not None:
        _pw.stop()
    _gh_patch.stop()


def browser() -> Browser:
    assert _browser is not None, "setUpModule chưa chạy"
    return _browser


def compose_blueprint(base: Path) -> None:
    """BLUEPRINT.md ghép thật bằng `xt.py compose` (cùng lệnh người dùng chạy)."""
    cmd = [sys.executable, str(ROOT / "scripts" / "xt.py"), "--framework", str(FW), "compose"]
    cmd += ["--profile", "web-app", "--scale", "S", "--out", str(base / "BLUEPRINT.md")]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=base, check=False)
    assert res.returncode == 0, res.stderr


def make_project(base: Path, with_blueprint: bool) -> None:
    (base / "docs" / "autopilot").mkdir(parents=True)
    (base / "docs" / "adr").mkdir(parents=True)
    (base / "docs" / "autopilot" / "PLAN.md").write_text(PLAN, encoding="utf-8")
    (base / "docs" / "autopilot" / "DECISIONS.md").write_text(DECISIONS, encoding="utf-8")
    (base / "docs" / "adr" / "0001-flat-files.md").write_text(ADR, encoding="utf-8")
    (base / "docs" / "ops").mkdir(parents=True)
    (base / "docs" / "ops" / "registry.json").write_text(REGISTRY, encoding="utf-8")  # màn Registry có bảng
    if with_blueprint:
        compose_blueprint(base)


class AppCase(unittest.TestCase):
    """Một dự án tạm + một máy chủ thật cho mỗi lớp test."""

    with_blueprint = True

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls._tmp.name) / "proj"
        make_project(cls.base, cls.with_blueprint)
        cls.srv, cls.token = server.make_server(xt, base=cls.base, framework=FW, static_root=STATIC)
        cls.srv.quiet = True
        cls.origin = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls._thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.srv.shutdown()
        cls.srv.server_close()
        cls._thread.join(timeout=5)
        cls._tmp.cleanup()

    def new_context(self, viewport: str = "desktop") -> BrowserContext:
        width, height = VIEWPORTS[viewport]
        ctx = browser().new_context(viewport={"width": width, "height": height})
        ctx.set_default_timeout(TIMEOUT_MS)
        self.addCleanup(ctx.close)
        return ctx

    def open_app(self, ctx: BrowserContext) -> Tuple[Page, Watch]:
        """Trang mới mở bằng URL có token (như URL in ở terminal); `Watch` gắn TRƯỚC khi tải để bắt cả lỗi lúc nạp."""
        page = ctx.new_page()
        watch = Watch(page)
        page.goto(f"{self.origin}/#t={self.token}")
        wait_screen(page, "Tổng quan")
        return page, watch


def wait_screen(page: Page, title: str) -> None:
    """Chờ `main h1` đúng tiêu đề và hết mọi trạng thái `.state.loading`."""
    page.locator("main h1").filter(has_text=re.compile(rf"^{re.escape(title)}$")).wait_for()
    page.wait_for_function("() => !document.querySelector('.state.loading')")
    words = page.locator("main").inner_text().splitlines()
    assert not {"null", "undefined", "false"} & set(words), f"màn {title}: giá trị rỗng in thành chữ"


def go(page: Page, route: str, title: str) -> None:
    page.evaluate("(r) => { location.hash = '#/' + r; }", route)
    wait_screen(page, title)


class Watch:
    """Thu lỗi console (mức error), lỗi JS chưa bắt và phản hồi 4xx/5xx/thất bại tới `/api/*` của một trang."""

    def __init__(self, page: Page) -> None:
        self.problems: List[str] = []
        page.on("console", self._console)
        page.on("pageerror", lambda e: self.problems.append(f"pageerror: {e}"))
        page.on("response", self._response)
        page.on("requestfailed", lambda r: self._api(r.url) and self.problems.append(f"requestfailed: {r.url}"))

    def _console(self, msg: Any) -> None:
        if msg.type == "error":
            self.problems.append(f"console: {msg.text} @ {msg.location.get('url', '')}")

    @staticmethod
    def _api(url: str) -> bool:
        return urlsplit(url).path.startswith("/api/")

    def _response(self, resp: Any) -> None:
        if self._api(resp.url) and resp.status >= 400:
            self.problems.append(f"{resp.status} {resp.url}")

    def take(self) -> List[str]:
        out, self.problems[:] = list(self.problems), []
        return out


def axe_violations(page: Page, origin: str) -> Tuple[int, List[Dict[str, Any]]]:
    """(số luật đạt, vi phạm mức chặn `critical`/`serious`) của trang hiện tại; nạp axe một lần mỗi tài liệu. Số luật
    đạt > 0 chứng minh axe đã chạy thật trên tài liệu (không phải 0 vi phạm vì không quét gì)."""
    if not page.evaluate("() => typeof window.axe === 'object'"):
        page.add_script_tag(url=origin + AXE_PATH)
    found = page.evaluate(
        """async (tags) => {
            const r = await axe.run(document, {runOnly: {type: 'tag', values: tags}});
            return {passes: r.passes.length, violations: r.violations.map(v => ({id: v.id, impact: v.impact,
                    help: v.help, targets: v.nodes.map(n => n.target.join(' '))}))};
        }""",
        AXE_TAGS,
    )
    return found["passes"], [v for v in found["violations"] if v["impact"] in BLOCKING]


def serve_axe(ctx: BrowserContext, origin: str) -> None:
    ctx.route(origin + AXE_PATH, lambda r: r.fulfill(path=str(AXE), content_type="text/javascript; charset=utf-8"))


def horizontal_overflow(page: Page) -> int:
    return page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")


def assert_clean(tc: unittest.TestCase, page: Page, watch: Watch, origin: str) -> None:
    """Không lỗi console/JS/API, không cuộn ngang, axe chạy thật và 0 vi phạm `critical`/`serious`."""
    tc.assertEqual(watch.take(), [])
    tc.assertLessEqual(horizontal_overflow(page), 0, "cuộn ngang")
    passes, bad = axe_violations(page, origin)
    tc.assertGreater(passes, 0, "axe không chạy")
    tc.assertEqual(bad, [], "\n".join(f"{v['impact']} {v['id']}: {v['help']} → {v['targets']}" for v in bad))
    tc.assertEqual(watch.take(), [])  # axe không gây lỗi console


class ScreensTest(AppCase):
    """PRF-WEB-006: mọi màn × hai viewport — tải không lỗi, không cuộn ngang, axe 0 vi phạm critical/serious."""

    def test_every_screen_every_viewport(self) -> None:
        checked = 0
        for name in VIEWPORTS:
            ctx = self.new_context(name)
            serve_axe(ctx, self.origin)
            page = ctx.new_page()
            watch = Watch(page)
            page.goto(f"{self.origin}/#t={self.token}")
            wait_screen(page, "Tổng quan")
            for route, title in SCREENS:
                with self.subTest(viewport=name, screen=route or "overview"):
                    go(page, route, title)
                    self.check_screen(page, watch, route)
                    checked += 1
        self.assertEqual(checked, len(VIEWPORTS) * len(SCREENS))

    def check_screen(self, page: Page, watch: Watch, route: str) -> None:
        if route == "pr":  # không có gh: màn PR báo rõ, các màn khác vẫn dùng được
            page.get_by_text("Không đọc được GitHub").wait_for()
        if route == "registry":  # bảng có dòng; lý do ngoại lệ chứa thẻ HTML hiện thành chữ, không thành phần tử
            page.get_by_text("hết hạn · EX-1", exact=False).wait_for()
            self.assertEqual(page.locator("main script").count(), 0)
        assert_clean(self, page, watch, self.origin)

    def test_catalog_module_detail_mobile(self) -> None:
        """Trạng thái sâu hơn của màn Thư viện ở 390 px: mở mảng, chọn module → danh sách mục dài."""
        ctx = self.new_context("mobile")
        serve_axe(ctx, self.origin)
        page, watch = self.open_app(ctx)
        go(page, "catalog", "Thư viện yêu cầu")
        with_must = page.locator("button.link").filter(has_text=re.compile(r"\([1-9]\d*/"))  # module có MUST
        area = page.locator("main details").filter(has=with_must).first
        area.locator("summary").click()
        area.locator("button.link").filter(has_text=re.compile(r"\([1-9]\d*/")).first.click()
        page.locator("main section ul.items li").first.wait_for()
        assert_clean(self, page, watch, self.origin)


class KeyboardTest(AppCase):
    """Đi bằng bàn phím: link bỏ qua là điểm Tab đầu, Enter không đổi màn; Tab tới nav, Enter chuyển màn, focus vào main."""

    def active(self, page: Page) -> Dict[str, Any]:
        return page.evaluate(
            "() => { const a = document.activeElement;"
            " return {tag: a.tagName, id: a.id, text: a.textContent.trim(), href: a.getAttribute('href')}; }"
        )

    def test_skip_link_first_and_keeps_screen(self) -> None:
        page, watch = self.open_app(self.new_context())
        page.keyboard.press("Tab")
        self.assertEqual(self.active(page)["text"], "Bỏ qua tới nội dung")
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.activeElement && document.activeElement.id === 'main'")
        self.assertEqual(page.locator("main h1").inner_text(), "Tổng quan")
        self.assertEqual(page.locator("nav a[aria-current=page]").get_attribute("href"), "#/")
        self.assertEqual(watch.take(), [])

    def test_tab_to_nav_enter_moves_focus_to_main(self) -> None:
        page, watch = self.open_app(self.new_context("mobile"))
        seen = []
        for _ in range(4):
            page.keyboard.press("Tab")
            seen.append(self.active(page)["href"])
            if seen[-1] == "#/catalog":
                break
        self.assertEqual(seen, ["#main", "#/", "#/catalog"])
        page.keyboard.press("Enter")
        wait_screen(page, "Thư viện yêu cầu")
        page.wait_for_function("() => document.activeElement && document.activeElement.id === 'main'")
        self.assertEqual(page.locator("nav a[aria-current=page]").get_attribute("href"), "#/catalog")
        self.assertEqual(watch.take(), [])


class AnnounceAndNamesTest(AppCase):
    """AUD-A11Y-002/003: thông báo ngắn thay vì đọc cả danh sách, gợi ý nhập, mục đang chọn, tiêu điểm, tên bảng, đích bấm."""

    def status_is(self, page: Page, pattern: str) -> None:
        page.wait_for_function("p => new RegExp(p).test(document.getElementById('status').textContent)", arg=pattern)

    def open_catalog(self) -> Page:
        page, _ = self.open_app(self.new_context())
        go(page, "catalog", "Thư viện yêu cầu")
        return page

    def open_module(self, page: Page) -> None:
        with_must = re.compile(r"\([1-9]\d*/")  # module có mục, để danh sách không rỗng
        area = page.locator("main details").filter(has=page.locator("button.link").filter(has_text=with_must)).first
        area.locator("summary").click()
        area.locator("button.link").filter(has_text=with_must).first.click()

    def test_search_hint_and_short_announcement(self) -> None:
        page = self.open_catalog()
        self.assertEqual(page.locator("#cat-q").get_attribute("aria-describedby"), "cat-hint")
        self.assertIn("2 ký tự", page.locator("#cat-hint").inner_text())
        page.locator("#cat-q").fill("B")
        self.status_is(page, "^Gõ ít nhất 2 ký tự")
        page.locator("#cat-q").fill("BASE-SEC")
        self.status_is(page, r"^\d+ mục: Kết quả cho")
        self.assertEqual(page.locator("main [aria-live]").count(), 0)

    def test_current_module_is_marked(self) -> None:
        page = self.open_catalog()
        self.open_module(page)
        self.status_is(page, r"^\d+ mục: ")
        self.assertEqual(page.locator("button.link[aria-current=true]").count(), 1)
        page.locator("#cat-q").fill("BASE-SEC")
        self.status_is(page, "Kết quả cho")
        self.assertEqual(page.locator("button.link[aria-current]").count(), 0)

    def test_keyboard_module_and_search_announce_once(self) -> None:
        page = self.open_catalog()
        self.status_is(page, "^Đã mở màn Thư viện")
        with_must = re.compile(r"\([1-9]\d*/")
        area = page.locator("main details").filter(has=page.locator("button.link").filter(has_text=with_must)).first
        summary = area.locator("summary")
        summary.focus()
        page.keyboard.press("Enter")
        target = area.locator("button.link").filter(has_text=with_must).first
        target.focus()
        self.assertTrue(page.evaluate("() => document.activeElement.matches('button.link')"))
        page.evaluate(
            "() => { window.said = []; const s = document.getElementById('status');"
            " new MutationObserver(() => { if (s.textContent) window.said.push(s.textContent); })"
            " .observe(s, {childList: true}); }"
        )
        page.keyboard.press("Enter")
        self.status_is(page, r"^\d+ mục: ")
        self.assertEqual(page.locator("button.link[aria-current=true]").count(), 1)
        self.assertEqual(len(page.evaluate("() => window.said")), 1)
        page.locator("#cat-q").focus()
        page.keyboard.type("B")
        self.status_is(page, "^Gõ ít nhất 2 ký tự")
        page.keyboard.type("ASE-SEC")
        self.status_is(page, r"^\d+ mục: Kết quả cho")
        self.assertEqual(page.locator("button.link[aria-current]").count(), 0)
        said = page.evaluate("() => window.said")
        self.assertEqual(len(said), 3)
        self.assertTrue(all(len(message) < 150 for message in said))

    def test_long_list_keeps_live_region_in_view_and_repeats_after_clear(self) -> None:
        page = self.open_catalog()
        page.locator("#cat-q").fill("base")
        self.status_is(page, r"^\d+ mục: Kết quả cho")
        self.assertGreater(page.locator("main .items li").count(), 50)
        self.assertTrue(page.evaluate("() => document.querySelector('#status').getBoundingClientRect().top < innerHeight"))
        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        self.assertGreaterEqual(page.evaluate("() => document.querySelector('#status').getBoundingClientRect().top"), 0)
        before = page.locator("#status").text_content()
        cleared = page.evaluate(
            "async () => { const { announce } = await import('/app.js'); const s = document.querySelector('#status');"
            " const last = s.textContent; announce('Câu đã cũ'); announce(last); return s.textContent; }"
        )
        self.assertEqual(cleared, "")
        self.status_is(page, r"^\d+ mục: Kết quả cho")
        self.assertEqual(page.locator("#status").text_content(), before)

    def test_retry_keeps_focus(self) -> None:
        page = self.open_catalog()
        page.route("**/api/catalog/module*", lambda r: r.fulfill(status=500, body="{}"), times=1)
        self.open_module(page)
        page.get_by_role("button", name="Thử lại").focus()
        page.keyboard.press("Enter")
        page.locator("main section ul.items li").first.wait_for()
        self.assertNotEqual(page.evaluate("() => document.activeElement.tagName"), "BODY")

    def test_compose_multi_select_hint_and_preview_announcement(self) -> None:
        page, _ = self.open_app(self.new_context())
        go(page, "compose", "Ghép blueprint")
        for name in ("cp-industry", "cp-add", "cp-feature"):
            self.assertEqual(page.locator("#" + name).get_attribute("aria-describedby"), "cp-multi-hint", name)
        self.assertIn("Ctrl", page.locator("#cp-multi-hint").inner_text())
        page.get_by_role("button", name="Xem trước").click()
        self.status_is(page, r"^Đã tạo bản xem trước: MUST \d+")
        self.assertEqual(page.locator("main [aria-live]").count(), 0)

    def test_tables_are_named_and_targets_are_big_enough(self) -> None:
        page, _ = self.open_app(self.new_context("mobile"))
        tables = 0
        for route, title in SCREENS:
            go(page, route, title)
            if route in ("blueprint", "plan", "registry"):  # bảng vẽ sau tiêu đề
                page.locator(".table-wrap").first.wait_for()
            for wrap in page.locator(".table-wrap").all():
                self.assertEqual((wrap.get_attribute("role"), wrap.get_attribute("tabindex")), ("region", "0"), route)
                self.assertTrue(wrap.get_attribute("aria-label"), route)
                self.assertEqual(wrap.locator("th:not([scope=col])").count(), 0, route)
                tables += 1
            small = page.evaluate(
                "() => [...document.querySelectorAll('nav a, button, summary, select, input:not([type=checkbox])')]"
                ".map(e => [e.textContent.trim().slice(0, 30), e.getBoundingClientRect()])"
                ".filter(([, r]) => r.width && (r.width < 24 || r.height < 24)).map(([t, r]) => [t, r.width, r.height])"
            )
            self.assertEqual(small, [], route)
        self.assertGreaterEqual(tables, 3)


FAKE_PRS = {
    "available": True,
    "prs": [{"number": 7, "title": "Dữ liệu giả", "lane": "standard", "action": "wait", "reasons": ["CI đang chạy"]}],
}
FAKE_STATS = {
    "available": True,
    "days": 7,
    "merged": 3,
    "reverts": 0,
    "bad_run_rate": 0.1,
    "lead_time_hours": {"p50": 2},
}
# (tên trạng thái, route, tiêu đề, {mẫu URL: (mã, thân)}, dấu hiệu trạng thái đã vẽ)
AXE_STATES: Tuple[Tuple[str, str, str, Dict[str, Tuple[int, Any]], str], ...] = (
    ("pr-du-lieu", "pr", "PR", {"**/api/prs": (200, FAKE_PRS), "**/api/pr-stats*": (200, FAKE_STATS)}, ".table-wrap"),
    (
        "thieu-blueprint",
        "blueprint",
        "Tiến độ blueprint",
        {"**/api/blueprint*": (404, {"error": "không có"})},
        ".state",
    ),
    ("loi", "registry", "Registry sản phẩm", {"**/api/registry": (500, {"error": "hỏng"})}, ".state.error"),
    ("chi-tiet-mo", "catalog", "Thư viện yêu cầu", {}, "main details[open]"),
)


def fixed_reply(code: int, body: Any) -> Any:
    """Handler của `page.route` trả cố định; Playwright chỉ đưa `route` vì handler có một tham số."""
    return lambda route: route.fulfill(status=code, json=body)


class AxeStateMatrixTest(AppCase):
    """AUD-A11Y-001: mọi màn và trạng thái phụ ở giao diện sáng, tối; ghi mọi mức, chặn `critical`/`serious`."""

    def scan(self, page: Page, label: str) -> int:
        if not page.evaluate("() => typeof window.axe === 'object'"):
            page.add_script_tag(url=self.origin + AXE_PATH)
        found = page.evaluate(
            "async (tags) => { const r = await axe.run(document, {runOnly: {type: 'tag', values: tags}});"
            " return {rules: r.passes.length + r.violations.length + r.incomplete.length,"
            " incomplete: r.incomplete.length, violations: r.violations.map(v => [v.impact, v.id])}; }",
            AXE_TAGS,
        )
        sys.stderr.write(
            f"axe {label}: luật={found['rules']} chưa kết luận={found['incomplete']} vi phạm={found['violations']}\n"
        )
        self.assertGreater(found["rules"], 0, label)
        self.assertEqual([v for v in found["violations"] if v[0] in BLOCKING], [], label)
        return 1

    def test_states_and_themes(self) -> None:
        scanned = 0
        backgrounds = set()
        for theme in ("light", "dark"):
            ctx = self.new_context()
            serve_axe(ctx, self.origin)
            page, _ = self.open_app(ctx)
            page.emulate_media(color_scheme=theme)
            backgrounds.add(page.evaluate("() => getComputedStyle(document.body).backgroundColor"))
            for route, title in SCREENS:
                go(page, route, title)
                scanned += self.scan(page, f"{theme} {route or 'overview'}")
            for name, route, title, mocks, ready in AXE_STATES:
                go(page, "", "Tổng quan")
                for url, (code, body) in mocks.items():
                    page.route(url, fixed_reply(code, body))
                go(page, route, title)
                if name == "chi-tiet-mo":
                    page.locator("main details").first.wait_for()
                    page.evaluate("() => document.querySelectorAll('main details').forEach(d => { d.open = true; })")
                page.locator(ready).first.wait_for()
                scanned += self.scan(page, f"{theme} {name}")
                for url in mocks:
                    page.unroute(url)
        self.assertEqual(len(backgrounds), 2, "hai giao diện phải khác nhau")
        self.assertEqual(scanned, 2 * (len(SCREENS) + len(AXE_STATES)))


class TokenTest(AppCase):
    """Phân quyền: có token → API trả 200; không token → app báo mở lại bằng URL; token sai → API từ chối."""

    def fetch_status(self, page: Page, token: str) -> int:
        return page.evaluate("async (t) => (await fetch('/api/overview', {headers: {'X-XT-Token': t}})).status", token)

    def test_allowed_with_token(self) -> None:
        page, _watch = self.open_app(self.new_context())
        self.assertEqual(self.fetch_status(page, self.token), 200)

    def test_denied_without_or_with_wrong_token(self) -> None:
        page = self.new_context().new_page()
        page.goto(self.origin + "/")
        page.get_by_role("alert").filter(has_text="Mở lại bằng URL in ở terminal.").wait_for()
        self.assertGreaterEqual(self.fetch_status(page, "sai-" + self.token), 400)
        self.assertGreaterEqual(self.fetch_status(page, ""), 400)


class ConcurrentTest(AppCase):
    """Hai tab cùng tải màn nhiều request song song (Vòng tự động: 3 API cùng lúc) — không lỗi, không lẫn dữ liệu."""

    def test_two_tabs_load_together(self) -> None:
        ctx = self.new_context()
        pages = [ctx.new_page(), ctx.new_page()]
        watches = [Watch(p) for p in pages]
        for p in pages:
            p.goto(f"{self.origin}/#t={self.token}", wait_until="commit")
        for p in pages:
            wait_screen(p, "Tổng quan")
            p.evaluate("() => { location.hash = '#/loop'; }")
        for p, w in zip(pages, watches):
            wait_screen(p, "Vòng tự động")
            p.get_by_text("D-001").wait_for()
            self.assertEqual(w.take(), [])


class StaleRouteTest(AppCase):
    """Rời một màn đang tải rồi phản hồi chậm mới về: lượt cũ không được đọc tên màn, giành focus hay vẽ đè."""

    def leave_then_answer(self, slow: str, hash_name: str, status: int) -> None:
        """Giữ request `slow` của màn `hash_name`, về Tổng quan, đưa focus sang link nav, rồi mới cho phản hồi về."""
        page, _watch = self.open_app(self.new_context())
        held: List[Any] = []
        page.route(self.origin + slow, lambda r: held.append(r))
        page.evaluate("(r) => { location.hash = '#/' + r; }", hash_name)
        for _ in range(TIMEOUT_MS // 20):
            if held:
                break
            page.wait_for_timeout(20)
        self.assertEqual(len(held), 1, "request chậm chưa tới")
        go(page, "", "Tổng quan")
        page.locator("#status").filter(has_text="Đã mở màn Tổng quan").wait_for(state="attached")
        page.locator("nav a[href='#/pr']").focus()
        done = "requestfinished" if status else "requestfailed"
        with page.expect_event(done, lambda r: r.url == self.origin + slow):
            if status == 200:
                held[0].continue_()
            elif status == 0:
                held[0].abort()
            else:
                held[0].fulfill(status=status, json={"error": "chậm"})
        page.evaluate("() => new Promise((done) => setTimeout(done, 200))")
        self.assertEqual(page.locator("#status").text_content(), "Đã mở màn Tổng quan")
        self.assertEqual(page.evaluate("() => document.activeElement.getAttribute('href')"), "#/pr")
        self.assertEqual(page.locator("main h1").inner_text(), "Tổng quan")
        self.assertEqual(page.locator("main .state.error").count(), 0)
        self.assertEqual(page.title(), "Tổng quan — X-Templates")

    def test_slow_api_of_left_screen(self) -> None:
        self.leave_then_answer("/api/compose/options", "compose", 500)

    def test_slow_view_module_of_left_screen(self) -> None:
        self.leave_then_answer("/views/loop.js", "loop", 200)

    def test_failed_view_module_of_left_screen(self) -> None:
        self.leave_then_answer("/views/registry.js", "registry", 0)  # 0 = đứt mạng

    def test_same_screen_again_is_announced_again(self) -> None:
        page, _watch = self.open_app(self.new_context())
        page.locator("#status").filter(has_text="Đã mở màn Tổng quan").wait_for(state="attached")
        page.evaluate(
            "() => { window.said = []; const s = document.getElementById('status');"
            " new MutationObserver(() => window.said.push(s.textContent)).observe(s, {childList: true});"
            " window.dispatchEvent(new HashChangeEvent('hashchange')); }"
        )
        page.wait_for_function("() => window.said.includes('Đã mở màn Tổng quan')")
        self.assertEqual(page.evaluate("() => window.said"), ["", "Đã mở màn Tổng quan"])

    def test_loading_inside_live_region_is_not_a_second_status(self) -> None:
        page, _watch = self.open_app(self.new_context())
        roles = page.evaluate(
            "async () => { const { loading } = await import('/app.js');"
            " const live = document.createElement('section'); live.setAttribute('aria-live', 'polite');"
            " const inner = document.createElement('div'); live.append(inner); const plain = document.createElement('div');"
            " loading(inner); loading(plain);"
            " return [inner.firstChild.getAttribute('role'), plain.firstChild.getAttribute('role')]; }"
        )
        self.assertEqual(roles, [None, "status"])


class BlueprintFilterTest(AppCase):
    """R-61: lọc ở máy chủ trên toàn bộ mục mở, ghi rõ đang hiện bao nhiêu; dùng bằng bàn phím ở màn hẹp."""

    with_blueprint = False

    def setUp(self) -> None:
        rows = [f"- [ ] `T-ABC-{i:03d}` **MUST** Việc {i}" for i in range(1, 211)]
        rows += ["- [ ] `IND-FIN-001` **MUST** Sổ cái kép", "- [ ] `T-ABC-900` **SHOULD** Nên làm"]
        (self.base / "BLUEPRINT.md").write_text("## Mảng\n" + "\n".join(rows) + "\n", encoding="utf-8")

    def counted(self, page: Page, text: str) -> None:
        page.locator("#bp-count").filter(has_text=text).wait_for()

    def test_filter_by_keyboard_on_narrow_screen(self) -> None:
        ctx = self.new_context("mobile")
        serve_axe(ctx, self.origin)
        page, watch = self.open_app(ctx)
        go(page, "blueprint", "Tiến độ blueprint")
        self.counted(page, "Đang hiện 200/211 mục MUST chưa đạt.")
        items = page.locator("#bp-results li")
        self.assertTrue(items.first.inner_text().startswith("IND-FIN-001"))
        assert_clean(self, page, watch, self.origin)
        level = page.get_by_role("combobox", name="Mức", exact=True)
        level.focus()
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("() => document.activeElement.id"), "bp-filter")
        page.keyboard.type("t-abc-210")  # nằm ngoài 200 mục đầu
        self.counted(page, "Đang hiện 1/1 mục MUST chưa đạt (lọc từ 211 mục mở).")
        self.assertEqual(items.count(), 1)
        page.keyboard.type("x")
        page.keyboard.press("Enter")
        page.get_by_text("Không có mục khớp bộ lọc.").wait_for()
        self.assertEqual(page.evaluate("() => document.activeElement.id"), "bp-filter")
        page.keyboard.press("Control+a")
        page.keyboard.press("Delete")
        level.focus()
        page.keyboard.press("ArrowDown")
        self.counted(page, "Đang hiện 1/1 mục SHOULD chưa đạt.")
        assert_clean(self, page, watch, self.origin)

    def test_expired_waiver_is_shown_and_not_counted_as_resolved(self) -> None:
        note = '— Miễn: hoãn · Duyệt: "đồng ý hoãn" 2026-11-01'
        rows = ["- [x] `T-ABC-001` **MUST** Xong", f"- [~] `T-ABC-002` **MUST** Hoãn {note} · Hạn: 2026-12-01"]
        rows.append(f"- [~] `T-ABC-003` **MUST** Không ghi hạn {note}")
        (self.base / "BLUEPRINT.md").write_text("## Mảng\n" + "\n".join(rows) + "\n", encoding="utf-8")
        page, _watch = self.open_app(self.new_context("mobile"))
        go(page, "blueprint", "Tiến độ blueprint")
        text = page.locator("main").inner_text()
        self.assertIn("MUST đã giải quyết: 2/3", text)
        self.assertNotIn("Không còn MUST mở.", text)
        self.assertIn("quá hạn từ 2026-12-01", page.get_by_role("alert").inner_text())
        self.assertIn("T-ABC-003 (dòng 4: thiếu `Hạn: YYYY-MM-DD`)", text)

    def test_loading_then_error_then_retry(self) -> None:
        page, _watch = self.open_app(self.new_context("mobile"))
        go(page, "blueprint", "Tiến độ blueprint")
        held: List[Any] = []
        page.route(re.compile(r"/api/blueprint\?"), lambda r: held.append(r))
        page.get_by_role("combobox", name="Mức", exact=True).select_option("SHOULD")
        page.locator("#bp-results .state.loading").wait_for()
        held[0].fulfill(status=400, json={"error": "bộ lọc hỏng"})
        page.locator("#bp-results").get_by_role("alert").filter(has_text="bộ lọc hỏng").wait_for()
        page.unroute(re.compile(r"/api/blueprint\?"))
        page.get_by_role("button", name="Thử lại").click()
        self.counted(page, "Đang hiện 1/1 mục SHOULD chưa đạt.")


class ComposeWriteTest(AppCase):
    """Luồng ghi: Ghép blueprint `cli-tool` quy mô S → Xem trước (số MUST) → Ghi BLUEPRINT.md (xác nhận) → file có thật."""

    with_blueprint = False

    def test_preview_then_write(self) -> None:
        ctx = self.new_context("mobile")  # bản xem trước dài nhất ở viewport hẹp: kiểm cuộn ngang + axe
        serve_axe(ctx, self.origin)
        page, watch = self.open_app(ctx)
        go(page, "compose", "Ghép blueprint")
        page.select_option("#cp-profile", "cli-tool")
        page.select_option("#cp-scale", "S")
        page.get_by_role("button", name="Xem trước").click()
        counts = page.locator("main section p").filter(has_text=re.compile(r"^MUST \d+ · SHOULD \d+"))
        counts.wait_for()
        must = int(re.match(r"MUST (\d+)", counts.inner_text()).group(1))
        self.assertGreater(must, 0)
        assert_clean(self, page, watch, self.origin)
        self.assertFalse((self.base / "BLUEPRINT.md").exists())
        dialogs: List[str] = []
        page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        page.get_by_role("button", name="Ghi BLUEPRINT.md").click()
        page.get_by_text(re.compile(r"^Đã ghi ")).wait_for()
        self.assertEqual(len(dialogs), 1)
        text = (self.base / "BLUEPRINT.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^- \[ \] `[A-Z0-9-]+` \*\*MUST\*\*", text, re.M)), must)
        self.assertEqual(watch.take(), [])


class ComposeConfigTest(AppCase):
    """R-10: form mở bằng cấu hình của dự án; sắp mất trạng thái thì liệt kê ID, chỉ ghi khi xác nhận bằng bàn phím."""

    with_blueprint = False

    def compose(self, *extra: str) -> str:
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "xt.py"),
            "--framework",
            str(FW),
            "compose",
            "--profile",
            "web-app",
        ]
        cmd += ["--scale", "M", "--add", "13-ai-engineering/*", "--feature", "pii", "--include-may", *extra]
        subprocess.run([*cmd, "--out", "BLUEPRINT.md"], check=True, capture_output=True, cwd=self.base)
        return (self.base / "BLUEPRINT.md").read_text(encoding="utf-8")

    def setUp(self) -> None:
        self.bp = self.base / "BLUEPRINT.md"
        item = re.compile(r"^- \[ \] `([A-Z0-9-]+)` \*\*MUST\*\*", re.M)
        plain = set(item.findall(self.compose()))
        text = self.compose("--industry", "fintech")
        self.ticked = next(i for i in item.findall(text) if i not in plain)
        self.bp.write_text(text.replace(f"- [ ] `{self.ticked}`", f"- [x] `{self.ticked}`", 1), encoding="utf-8")

    def test_prefill_conflict_and_confirm(self) -> None:
        ctx = self.new_context("mobile")
        serve_axe(ctx, self.origin)
        page, watch = self.open_app(ctx)
        go(page, "compose", "Ghép blueprint")
        page.locator("#cp-layout").wait_for()
        chosen = "(id) => Array.from(document.getElementById(id).selectedOptions, (o) => o.value)"
        for field, want in (
            ("cp-profile", ["web-app"]),
            ("cp-scale", ["M"]),
            ("cp-industry", ["fintech"]),
            ("cp-add", ["13-ai-engineering/*"]),
            ("cp-feature", ["pii"]),
            ("cp-layout", ["split"]),
        ):
            self.assertEqual(page.evaluate(chosen, field), want, field)
        self.assertTrue(page.is_checked("#cp-may"))
        before = self.bp.read_bytes()
        page.on("dialog", lambda d: d.accept())
        page.select_option("#cp-industry", [])
        page.get_by_role("button", name="Xem trước").click()
        page.get_by_role("button", name="Ghi BLUEPRINT.md").click()
        title = page.get_by_role("heading", name=re.compile(r"^Ghi sẽ mất trạng thái của 1 mục$"))
        title.wait_for()
        self.assertEqual(page.evaluate("() => document.activeElement.id"), "cp-drop-title")
        self.assertEqual(page.locator("ul.drop li").all_inner_texts(), [self.ticked])
        self.assertEqual(self.bp.read_bytes(), before)
        go_button = page.get_by_role("button", name="Ghi và bỏ 1 mục")
        self.assertTrue(go_button.is_disabled())
        self.assertEqual(watch.take()[0].split()[0], "409")
        watch.take()
        passes, bad = axe_violations(page, self.origin)
        self.assertGreater(passes, 0)
        self.assertEqual(bad, [])
        self.assertLessEqual(horizontal_overflow(page), 0)
        page.locator("#cp-drop-agree").focus()
        page.keyboard.press("Space")
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        done = page.get_by_text(re.compile(r"^Đã ghi "))
        done.wait_for()
        self.assertIn(f"bỏ 1: {self.ticked}.", done.inner_text())
        self.assertNotIn(self.ticked, self.bp.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
