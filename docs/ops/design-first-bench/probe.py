"""Máy đo tất định cho một bản dựng trong thư mục: không phụ thuộc cấu trúc giao diện.

Dùng: python3 -I probe.py <thư mục bản dựng> <đường tới xt_design_lint.py>
In JSON ra stdout. Chỉ khởi động và dừng đúng tiến trình `node server.js` do chính nó chạy.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

WIDTHS = (390, 1280)
# Đường tới tệp thực thi Chromium tương thích với Playwright đã cài; bắt buộc đặt biến này.
CHROMIUM = os.environ["XT_E2E_CHROMIUM"]
READY_TIMEOUT_S = 15
LINT_LINE_RE = re.compile(r"\bDL-\d{3}\b")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_ready(port: int) -> bool:
    deadline = time.monotonic() + READY_TIMEOUT_S
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as resp:
                return bool(resp.status < 500)
        except OSError:
            time.sleep(0.3)
    return False


def measure_width(browser, base: str, width: int, out_dir: Path) -> dict:
    page = browser.new_page(viewport={"width": width, "height": 900})
    console_errors: list[str] = []
    failed: list[str] = []
    page.on("console", lambda m: console_errors.append(m.text[:160]) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)[:160]))
    page.on("requestfailed", lambda r: failed.append(r.url[-80:]))
    page.on("response", lambda r: failed.append(f"{r.status} {r.url[-80:]}") if r.status >= 400 else None)
    page.goto(base, wait_until="networkidle", timeout=15000)
    metrics = page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,"
        " title: document.title, text: document.body.innerText.length,"
        " interactive: document.querySelectorAll('a,button,input,select,textarea,[role=button]').length,"
        " noLabel: [...document.querySelectorAll('input,select,textarea')].filter(e => !e.labels?.length"
        " && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.placeholder).length})"
    )
    shot = out_dir / f"w{width}.png"
    page.screenshot(path=str(shot), full_page=True)
    page.close()
    return {
        "width": width,
        "horizontal_overflow": metrics["sw"] > metrics["cw"],
        "scroll_width": metrics["sw"],
        "client_width": metrics["cw"],
        "title": metrics["title"],
        "visible_text_chars": metrics["text"],
        "interactive_elements": metrics["interactive"],
        "fields_without_name": metrics["noLabel"],
        "console_errors": console_errors,
        "failed_requests": failed,
        "screenshot": str(shot),
    }


def lint(build: Path, lint_script: str) -> dict:
    public = build / "public"
    target = public if public.is_dir() else build
    proc = subprocess.run(
        [sys.executable, lint_script, str(target)], capture_output=True, text=True, timeout=60, check=False
    )
    ids = LINT_LINE_RE.findall(proc.stdout + proc.stderr)
    return {"exit": proc.returncode, "findings": len(ids), "by_rule": {i: ids.count(i) for i in sorted(set(ids))}}


def main(argv: list[str]) -> int:
    build = Path(argv[1]).resolve()
    lint_script = argv[2]
    result: dict = {"build": build.name, "started": False}
    if not (build / "server.js").is_file():
        result["error"] = "không có server.js"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    port = free_port()
    env = {**os.environ, "PORT": str(port)}
    proc = subprocess.Popen(
        ["node", "server.js"], cwd=build, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    try:
        result["started"] = wait_ready(port)
        if result["started"]:
            out_dir = build.parent / f"probe-{build.name}"
            out_dir.mkdir(exist_ok=True)
            base = f"http://127.0.0.1:{port}/"
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=CHROMIUM)
                result["widths"] = [measure_width(browser, base, w, out_dir) for w in WIDTHS]
                browser.close()
        result["lint"] = lint(build, lint_script)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["started"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
