#!/usr/bin/env python3
"""Browser acceptance for the frontend-only prototype; no database or external API."""
from __future__ import annotations

import os
import socket
import subprocess
import time
import urllib.request
from pathlib import Path


def unused_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_for_server(url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"prototype server exited early: {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError("prototype server did not become ready")


def verify() -> None:
    from playwright.sync_api import sync_playwright

    port = unused_port()
    origin = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.pop("DATABASE_URL", None)
    env.pop("PG_TOOLS_CONTAINER", None)
    env["PORT"] = str(port)
    process = subprocess.Popen(
        ["pnpm", "prototype"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_server(f"{origin}/healthz", process)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                requests: list[str] = []
                page.on("request", lambda request: requests.append(request.url))
                page.goto(f"{origin}/?prototype=1", wait_until="domcontentloaded")
                page.get_by_text("Chế độ prototype.", exact=False).wait_for()
                if not page.locator("#password").is_hidden():
                    raise AssertionError("prototype must not request a real password")
                page.get_by_role("button", name="Vào bản demo").click()
                page.get_by_role("heading", name="Ghi chú của nhóm").wait_for()
                if page.locator("#notes-list li").count() != 2:
                    raise AssertionError("expected two synthetic seed notes")

                sample = "Ghi chú tạo trong prototype"
                page.locator("#note-body").fill(sample)
                page.get_by_role("button", name="Lưu ghi chú").click()
                page.get_by_text(sample, exact=True).wait_for()
                if page.locator("#notes-list li").count() != 3:
                    raise AssertionError("created note was not rendered")

                page.reload(wait_until="domcontentloaded")
                page.get_by_role("button", name="Vào bản demo").click()
                page.get_by_text(sample, exact=True).wait_for()
                if page.locator("#notes-list li").count() != 3:
                    raise AssertionError("local browser data did not persist across reload")

                page.get_by_role("button", name="Đặt lại demo").click()
                page.get_by_role("button", name="Vào bản demo").click()
                if page.locator("#notes-list li").count() != 2:
                    raise AssertionError("reset did not restore the synthetic fixture")
                if page.get_by_text(sample, exact=True).count() != 0:
                    raise AssertionError("reset left user-created demo data behind")

                if any("/v1/" in url for url in requests):
                    raise AssertionError("prototype attempted a network API request")
                if any(not url.startswith(origin) for url in requests):
                    raise AssertionError("prototype attempted an external network request")
            finally:
                browser.close()
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


if __name__ == "__main__":
    verify()
    print("Frontend-only prototype browser acceptance passed.")
