"""Chạy thao tác hai luồng, chụp ảnh, quay video, ghi log rồi lập manifest cho render-evidence.py.

Chạy: `python3 evidence.py THƯ_MỤC_RA`. Cần Playwright và Chromium.
"""

import hashlib
import json
import sys
from pathlib import Path

from check import check
from check_motion import check_motion
from playwright.sync_api import sync_playwright

PILOT = Path(__file__).resolve().parent
SOURCES = ("index.html", "pilot.js", "motion.js", "motion.css")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    url = (PILOT / "index.html").as_uri()
    errors, entries, operations = [], [], "pass"

    def keep(state, name):
        entries.append({"state": state, "theme": "light", "file": name, "sha256": digest(out / name)})

    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for width in (320, 1280):
            size = {"width": width, "height": 800}
            context = browser.new_context(viewport=size, record_video_dir=out, record_video_size=size)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda message: message.type == "error" and errors.append(message.text))
            try:
                for run in (check_motion, check):
                    page.goto(url)
                    run(page)
                page.goto(url)
                for flow in ("stock", "shop"):
                    for state in ("ok", "empty", "error"):
                        page.locator("#mode").select_option(state)
                        page.locator("#" + flow).click()
                        page.evaluate("document.getAnimations().forEach(a => a.finish())")
                        name = f"{flow}-{state}-{width}.png"
                        page.screenshot(path=out / name)
                        keep(f"{flow} {state} {width}", name)
            except Exception as error:  # ghi vào log để công cụ kiểm bác, không nuốt
                operations = f"fail: {error}"
            context.close()
            video = f"run-{width}.webm"
            page.video.save_as(out / video)
            page.video.delete()
            keep(f"thao tác {width}", video)
        version = browser.version
        browser.close()
    log = {"errors": errors, "operations": operations, "chromium": version}
    (out / "log.json").write_text(json.dumps(log, ensure_ascii=False), encoding="utf-8")
    manifest = {
        "sources": {name: digest(PILOT / name) for name in SOURCES},
        "log": {"file": "log.json", "sha256": digest(out / "log.json")},
        "entries": entries,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(entries), "mục,", operations)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
