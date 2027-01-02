"""Huỷ, đổi đích và giảm chuyển động giữa chừng. Chạy riêng với Playwright và Chromium.

Thêm `--record THƯ_MỤC` để lưu video và trace.
"""

import argparse
from pathlib import Path

from check import check
from playwright.sync_api import expect, sync_playwright


def check_motion(page):
    # Kéo dài thời lượng để thao tác chắc chắn rơi vào giữa hoạt ảnh, không cần chờ theo giây.
    page.add_style_tag(content=":root { --motion-duration: 60s; }")

    def active():
        return page.evaluate("motion.active()")

    def require(condition, reason):
        if not condition:
            raise AssertionError(reason)

    def fill():
        return page.evaluate("getComputedStyle(document.querySelector('svg g')).fill")

    # Đổi khu vực ba lần trước khi hoạt ảnh kết thúc: nội dung và trạng thái thuộc lần cuối.
    for name in ("Cửa hàng", "Kho hàng", "Cửa hàng"):
        page.get_by_role("button", name=name).click()
    require(active() > 0, "Không có hoạt ảnh để ngắt")
    expect(page.locator("h1")).to_have_text("Chọn hoa")
    expect(page.locator("h1")).to_be_focused()
    expect(page.locator("#shop")).to_have_attribute("aria-pressed", "true")
    require(page.locator("#content > section").count() == 1, "Hai màn chồng nhau")

    # Đổi đích giữa chừng: lượt mới bắt đầu từ màu đang hiển thị, mỗi phần tử một lượt.
    page.evaluate("document.getAnimations().forEach(a => a.finish())")
    page.get_by_role("button", name="Hồng").click()
    page.evaluate("document.getAnimations().forEach(a => { a.pause(); a.currentTime = 30000; })")
    middle = fill()
    require(middle not in ("rgb(242, 142, 69)", "rgb(228, 129, 136)"), f"Chưa ở giữa chừng: {middle}")
    kem = page.get_by_role("button", name="Kem")
    kem.press("Enter")
    require(fill() == middle, f"Màu nhảy khi đổi đích: {middle} → {fill()}")
    expect(kem).to_be_focused()
    expect(page.locator("#details")).to_contain_text("Kem")
    count = page.evaluate("document.querySelector('svg g').getAnimations().length")
    require(count == 1, f"Chồng {count} hoạt ảnh trên hoa")

    # Bật giảm chuyển động giữa chừng: huỷ hết, còn đúng ảnh tĩnh, dữ liệu và focus.
    require(active() > 0, "Hoạt ảnh đã xong trước khi bật giảm chuyển động")
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_function("motion.active() === 0", timeout=5000)
    require(fill() == "rgb(255, 253, 244)", f"Ảnh tĩnh sai màu: {fill()}")
    expect(kem).to_be_focused()
    expect(page.locator("#details")).to_contain_text("Hết hàng")

    # Khi đã giảm chuyển động, thao tác mới không tạo hoạt ảnh nào.
    page.get_by_role("button", name="Mơ").click()
    page.get_by_text("Quay lại kho").click()
    page.get_by_text("Dưới 5 chậu").click()
    require(active() == 0, "Còn hoạt ảnh khi giảm chuyển động")
    expect(page.locator("tbody tr")).to_have_count(2)
    page.emulate_media(reduced_motion="no-preference")

    # Lọc tiếp khi hàng đang vào: số hàng và focus theo lần bấm cuối.
    for _ in range(3):
        page.get_by_text("Dưới 5 chậu").press("Space")
    expect(page.locator("tbody tr")).to_have_count(3)
    expect(page.get_by_text("Dưới 5 chậu")).to_be_focused()

    # Rời màn khi đang tải: phản hồi cũ không được ghi đè màn mới.
    page.locator("#mode").select_option("slow")
    expect(page.locator(".skeleton")).to_have_count(3)
    page.locator("#mode").select_option("empty")
    page.wait_for_timeout(1700)  # dài hơn độ trễ giả 1,5 giây của phản hồi đã huỷ
    expect(page.locator("#content > *")).to_have_count(0)
    page.locator("#mode").select_option("ok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", type=Path)
    record = parser.parse_args().record
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        url = Path(__file__).with_name("index.html").resolve().as_uri()
        for width in (320, 1280):
            size = {"width": width, "height": 800}
            video = {"record_video_dir": record, "record_video_size": size} if record else {}
            context = browser.new_context(viewport=size, **video)
            if record:
                context.tracing.start(screenshots=True, snapshots=True)
            page = context.new_page()
            page.goto(url)
            check_motion(page)
            page.goto(url)
            check(page)
            if record:
                context.tracing.stop(path=record / f"trace-{width}.zip")
            context.close()
            if record:
                page.video.save_as(record / f"motion-{width}.webm")
                page.video.delete()
            print(browser.version, width, "OK")
        browser.close()
