"""Chạy riêng với Playwright và Chromium của bộ nghiệm thu UI."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(page):
    mode = page.locator("#mode")
    main = page.locator("main")
    status = page.locator("main > [role=status]")

    def fits():
        if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
            raise AssertionError("Trang tràn ngang")

    for area in ("Kho hàng", "Cửa hàng"):
        page.get_by_role("button", name=area).click()
        fits()
        mode.select_option("empty")
        expect(status).to_contain_text("chưa", ignore_case=True)
        expect(main.locator("button")).to_have_count(0)
        mode.select_option("slow")
        expect(status).to_have_text("Đang tải…")
        expect(status).to_be_empty()
        fits()
        mode.select_option("error")
        expect(status).to_contain_text("Không tải")
        page.get_by_text("Thử lại").press("Enter")
        expect(main.locator("h1")).to_be_focused()
        expect(main.locator("button").first).to_be_visible()
    page.get_by_text("Quay lại kho").click()
    page.get_by_text("Dưới 5 chậu").press("Space")
    expect(page.locator("tbody tr")).to_have_count(2)
    page.get_by_text("Hồng").press("Enter")
    expect(page.locator("#details")).to_have_text("Hồng · 95.000 ₫ · Còn 3 chậu")
    page.get_by_role("button", name="Kem").click()
    expect(page.locator("#details")).to_contain_text("Hết hàng")
    fits()
    page.get_by_text("Quay lại kho").click()
    expect(page.locator("tbody tr")).to_have_count(2)
    page.get_by_text("Cửa hàng", exact=True).click()
    expect(page.get_by_role("button", name="Kem")).to_have_attribute("aria-pressed", "true")


if __name__ == "__main__":
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for width in (320, 1280):
            page = browser.new_page(viewport={"width": width, "height": 800})
            page.goto(Path(__file__).with_name("index.html").resolve().as_uri())
            check(page)
            print(browser.version, width, "OK")
            page.close()
        browser.close()
