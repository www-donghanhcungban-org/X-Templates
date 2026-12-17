"""Nghiệm thu prototype frontend bằng Chromium: không cơ sở dữ liệu, không backend, không request ra ngoài.

Chạy từ gốc dự án: `python tests_e2e/pack_prototype.py [--evidence THU_MUC_MOI]`. Bài kiểm tự khởi động
`node prototype/server.ts` trên một cổng loopback trống rồi đi đúng luồng người duyệt sẽ đi: đăng nhập bằng tài khoản
demo, xem dữ liệu mẫu, tạo ghi chú, tải lại, đặt lại, và mở từng kịch bản trạng thái (`?scenario=empty|error|slow`).
Với `--evidence`, mỗi trạng thái có ảnh ở hai bề rộng và `manifest.json` ghi SHA-256 từng ảnh và từng tệp nguồn.
Commit thư mục đó rồi ghi SHA-256 của `manifest.json` vào `docs/design/DESIGN-BASELINE.md`: baseline mới là tệp trình
duyệt (`xt.py stage design-submit --evidence docs/design/DESIGN-BASELINE.md`), vì máy chỉ băm đúng một tệp.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import Browser, BrowserContext, Page, Route, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = (1280, 390)
HEIGHT = 900
SAMPLE = "Ghi chú tạo trong prototype"
BANNER = "Dữ liệu mẫu chỉ lưu trong trình duyệt này"


class PrototypeFailure(ValueError):
    """Bài kiểm đã chạy và thấy prototype sai."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise PrototypeFailure(reason)


def unused_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def start_server(port: int) -> subprocess.Popen[bytes]:
    node = shutil.which("node")
    require(node is not None, "Không tìm thấy node trên PATH")
    # Bỏ biến cơ sở dữ liệu để chứng minh prototype không cần backend; gọi node trực tiếp để dừng đúng tiến trình.
    env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "PG_TOOLS_CONTAINER")}
    env["PORT"] = str(port)
    return subprocess.Popen(
        [str(node), "prototype/server.ts"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def wait_until_ready(origin: str, server: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        require(server.poll() is None, f"Server prototype thoát sớm với mã {server.returncode}")
        try:
            with urllib.request.urlopen(origin + "/healthz", timeout=1) as response:
                require(json.load(response) == {"status": "ok", "mode": "prototype"}, "Cổng này không phải prototype")
                return
        except OSError:
            time.sleep(0.1)
    raise PrototypeFailure("Server prototype chưa sẵn sàng sau 15 giây")


def stop_server(server: subprocess.Popen[bytes]) -> None:
    server.terminate()
    try:
        server.wait(timeout=5)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait(timeout=5)


class Session:
    """Một lượt xem ở một bề rộng. Ghi lại mọi request và lỗi của trang để kết luận ở cuối."""

    def __init__(self, browser: Browser, origin: str, width: int, evidence: Path | None):
        self.origin = origin
        self.width = width
        self.evidence = evidence
        self.requests: list[str] = []
        self.problems: list[str] = []
        self.shots: list[dict[str, object]] = []
        self.context: BrowserContext = browser.new_context(
            viewport={"width": width, "height": HEIGHT}, service_workers="block", locale="vi-VN"
        )
        self.context.route("**/*", self.guard)
        self.context.route_web_socket("**/*", lambda ws: ws.close())
        self.page: Page = self.context.new_page()
        self.page.on(
            "console", lambda m: self.problems.append(f"console {m.type}: {m.text}") if m.type == "error" else None
        )
        self.page.on("pageerror", lambda error: self.problems.append(f"lỗi trang: {error}"))

    def guard(self, route: Route) -> None:
        url = route.request.url
        self.requests.append(f"{route.request.method} {url}")
        if url.startswith(self.origin + "/"):
            route.continue_()
        else:
            route.abort()

    def open(self, scenario: str = "") -> None:
        self.page.goto(self.origin + ("/?scenario=" + scenario if scenario else "/"))
        bar = self.page.get_by_role("complementary", name="Chế độ prototype")
        expect(bar).to_contain_text(BANNER)
        expect(bar).to_contain_text("Đừng nhập thông tin thật")
        expect(self.page.locator("#email")).to_have_value("demo@example.test")
        expect(self.page.locator("#password")).to_have_js_property("readOnly", True)

    def sign_in(self) -> None:
        self.page.locator("#login-form").get_by_role("button", name="Đăng nhập").click()
        expect(self.page.get_by_role("heading", name="Ghi chú của nhóm")).to_be_visible()

    def notes(self, count: int) -> None:
        expect(self.page.locator("#notes-list li")).to_have_count(count)

    def status(self, text: str) -> None:
        expect(self.page.get_by_role("status")).to_have_text(text)

    def shot(self, state: str) -> None:
        overflow = self.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        require(overflow <= 0, f"Tràn ngang {overflow}px ở {self.width}px, trạng thái {state}")
        if self.evidence is None:
            return
        name = f"{self.width}-{state}.png"
        self.page.screenshot(path=self.evidence / name, full_page=True, animations="disabled")
        digest = hashlib.sha256((self.evidence / name).read_bytes()).hexdigest()
        self.shots.append({"file": name, "state": state, "width": self.width, "sha256": digest})

    def close(self) -> None:
        self.context.close()


def journey(view: Session) -> None:
    # 1. Người duyệt thấy rõ đây là prototype; tài khoản lạ bị từ chối như bản thật.
    view.open()
    view.shot("login")
    view.page.locator("#email").fill("nguoi-khac@example.test")
    view.page.locator("#login-form").get_by_role("button", name="Đăng nhập").click()
    view.status("Email hoặc mật khẩu chưa đúng.")
    expect(view.page.locator("#login-panel")).to_be_visible()

    # 2. Dữ liệu mẫu, tạo ghi chú, còn nguyên sau khi tải lại trang.
    view.open()
    view.sign_in()
    view.notes(2)
    view.shot("notes")
    view.page.locator("#note-body").fill(SAMPLE)
    view.page.get_by_role("button", name="Lưu ghi chú").click()
    view.status("Đã lưu ghi chú.")
    view.notes(3)
    expect(view.page.locator("#notes-list li").first).to_contain_text(SAMPLE)
    view.shot("saved")
    view.page.reload()
    view.sign_in()
    view.notes(3)

    # 3. Đăng xuất rồi vào lại không cần gõ gì; đặt lại demo xoá ghi chú đã tạo.
    view.page.get_by_role("button", name="Đăng xuất").click()
    expect(view.page.locator("#password")).to_have_value("prototype-only")
    view.sign_in()
    view.notes(3)
    view.page.get_by_role("button", name="Đặt lại demo").click()
    expect(view.page.locator("#login-panel")).to_be_visible()
    view.sign_in()
    view.notes(2)
    expect(view.page.get_by_text(SAMPLE, exact=True)).to_have_count(0)

    # 4. Từng trạng thái mà bản duyệt phải cho xem: rỗng, lỗi rồi thử lại, đang tải.
    view.open("empty")
    view.sign_in()
    expect(view.page.get_by_text("Nhóm chưa có ghi chú nào.")).to_be_visible()
    view.notes(0)
    view.shot("empty")

    view.open("error")
    view.sign_in()
    view.status("Yêu cầu chưa hoàn tất. Vui lòng thử lại.")
    view.shot("error")
    view.page.get_by_role("button", name="Tải lại").click()
    view.status("Đã tải lại danh sách.")
    view.notes(2)

    view.open("slow")
    view.page.locator("#login-form").get_by_role("button", name="Đăng nhập").click()
    view.status("Đang đăng nhập…")
    view.shot("loading")
    view.notes(2)
    view.status("")


def verdict(views: list[Session], origin: str) -> None:
    for view in views:
        api = [r for r in view.requests if "/v1/" in r]
        outside = [r for r in view.requests if not r.split(" ", 1)[1].startswith(origin + "/")]
        require(not api, f"Prototype đã gọi API qua mạng: {api[:3]}")
        require(not outside, f"Prototype đã gọi ra ngoài origin: {outside[:3]}")
        require(not view.problems, f"Trang báo lỗi ở {view.width}px: {view.problems[:3]}")


def write_manifest(evidence: Path, views: list[Session]) -> None:
    sources = sorted([*ROOT.glob("src/notes-ui/*"), *ROOT.glob("prototype/*")])
    manifest = {
        "schema": 1,
        "result": "passed",
        "kind": "frontend-prototype",
        "data": "synthetic",
        "backend": "none",
        "widths": list(WIDTHS),
        "sources": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources if p.is_file()
        },
        "screenshots": [shot for view in views for shot in view.shots],
    }
    (evidence / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify(evidence: Path | None) -> None:
    if evidence is not None:
        evidence.mkdir(parents=True, exist_ok=False)
    port = unused_port()
    origin = f"http://127.0.0.1:{port}"
    server = start_server(port)
    try:
        wait_until_ready(origin, server)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("XT_E2E_CHROMIUM") or None)
            try:
                views = [Session(browser, origin, width, evidence) for width in WIDTHS]
                for view in views:
                    journey(view)
                    view.close()
                verdict(views, origin)
                if evidence is not None:
                    write_manifest(evidence, views)
            finally:
                browser.close()
    finally:
        stop_server(server)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--evidence", type=Path, help="thư mục mới để lưu ảnh và manifest.json")
    args = parser.parse_args(argv)
    try:
        verify(args.evidence)
    except (PrototypeFailure, AssertionError, FileExistsError) as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1
    print("✓ Prototype frontend: luồng demo, bốn kịch bản trạng thái, không request API hay ra ngoài origin.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
