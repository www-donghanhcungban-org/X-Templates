"""Chụp thị giác và chuyển động của một giao diện đang chạy, để người chấm xem ảnh thật (D-878).

Dùng: XT_E2E_CHROMIUM=<chromium> python3 -I capture.py <url gốc> <thư mục ra> [--state tên=/đường?truy-vấn ...]
      [--click bộ-chọn ...] [--width 390 --width 1280]

Với mỗi bề rộng và mỗi trạng thái: một ảnh cả trang, một chùm khung hình lúc mở trang (bắt hoạt ảnh vào), và với mỗi
`--click` một chùm khung hình sau thao tác (bắt chuyển động của tương tác). Cả phiên được quay thành một video `.webm`.
Chạy lại một lượt với `prefers-reduced-motion: reduce` để biết giao diện có tôn trọng cài đặt giảm chuyển động không.
Ghi `capture.json` gồm băm từng tệp và tóm tắt chuyển động: số khung khác nhau trong mỗi chùm. Người chấm đọc ảnh và
khung hình; tóm tắt chỉ cho biết chỗ nào có chuyển động để xem, không thay cho việc xem.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

DEFAULT_WIDTHS = (390, 1280)
HEIGHT = 900
LOAD_FRAMES_MS = (0, 100, 250, 500, 1000)
CLICK_FRAMES_MS = (0, 100, 250, 500)
SETTLE_MS = 300
STATE_NAME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_state(arg: str) -> tuple[str, str]:
    """`tên=/đường?truy-vấn` -> (tên, đường). Tên chỉ gồm chữ thường, số, gạch ngang."""
    name, sep, path = arg.partition("=")
    if not sep or not path.startswith("/") or STATE_NAME_RE.fullmatch(name) is None:
        raise ValueError(f"--state phải có dạng tên=/đường (tên chữ thường, số, gạch ngang): {arg!r}")
    return name, path


def burst_summary(hashes: list[str]) -> dict[str, Any]:
    """Tóm tắt một chùm khung hình: số khung, số khung khác nhau, có chuyển động không."""
    distinct = len(set(hashes))
    return {"frames": len(hashes), "distinct": distinct, "moving": distinct > 1}


def motion_verdict(normal: dict[str, Any], reduced: dict[str, Any]) -> str:
    """So chuỗi chùm bình thường với chùm giảm chuyển động của cùng điểm chụp."""
    if not normal["moving"]:
        return "không có chuyển động để xem"
    return "tôn trọng giảm chuyển động" if not reduced["moving"] else "vẫn chuyển động khi đã yêu cầu giảm"


def plan(states: list[tuple[str, str]], clicks: list[str], widths: tuple[int, ...]) -> list[dict[str, Any]]:
    """Danh sách điểm chụp theo thứ tự cố định; thiếu `--state` thì chụp trang gốc là `default`."""
    use = states or [("default", "/")]
    steps: list[dict[str, Any]] = []
    for width in widths:
        for name, path in use:
            steps.append({"kind": "page", "width": width, "state": name, "path": path})
            steps.append({"kind": "load-burst", "width": width, "state": name, "path": path})
        for selector in clicks:
            steps.append(
                {"kind": "click-burst", "width": width, "state": use[0][0], "path": use[0][1], "click": selector}
            )
    return steps


def _frames(page: Any, out: Path, stem: str, offsets: tuple[int, ...]) -> list[Path]:
    files: list[Path] = []
    elapsed = 0
    for i, at in enumerate(offsets):
        page.wait_for_timeout(max(0, at - elapsed))
        elapsed = at
        target = out / f"{stem}-f{i}.png"
        page.screenshot(path=str(target))
        files.append(target)
    return files


def _run_step(page: Any, base: str, step: dict[str, Any], out: Path, tag: str) -> dict[str, Any]:
    stem = f"{tag}{step['state']}-w{step['width']}"
    page.goto(base.rstrip("/") + step["path"], wait_until="networkidle", timeout=15000)
    if step["kind"] == "page":
        page.wait_for_timeout(SETTLE_MS)
        shot = out / f"{stem}.png"
        page.screenshot(path=str(shot), full_page=True)
        return {**step, "files": [shot.name], "sha256": [sha256_file(shot)]}
    if step["kind"] == "load-burst":
        page.goto("about:blank")
        page.goto(base.rstrip("/") + step["path"], wait_until="commit", timeout=15000)
        files = _frames(page, out, f"{tag}load-{step['state']}-w{step['width']}", LOAD_FRAMES_MS)
    else:
        page.wait_for_timeout(SETTLE_MS)
        page.click(step["click"], timeout=5000)
        slug = "".join(c if c.isalnum() else "-" for c in step["click"]).strip("-")[:24]
        files = _frames(page, out, f"{tag}click-{slug}-w{step['width']}", CLICK_FRAMES_MS)
    hashes = [sha256_file(f) for f in files]
    return {**step, "files": [f.name for f in files], "sha256": hashes, "motion": burst_summary(hashes)}


def capture(
    base: str, out: Path, states: list[tuple[str, str]], clicks: list[str], widths: tuple[int, ...]
) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright  # nạp khi chạy thật, để hàm thuần dùng được không cần trình duyệt

    out.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {"base": base, "widths": list(widths), "steps": [], "reduced_motion": []}
    steps = plan(states, clicks, widths)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ["XT_E2E_CHROMIUM"])
        for width in widths:
            context = browser.new_context(
                viewport={"width": width, "height": HEIGHT},
                record_video_dir=str(out / f"video-w{width}"),
                record_video_size={"width": width, "height": HEIGHT},
            )
            page = context.new_page()
            result["steps"] += [_run_step(page, base, s, out, "") for s in steps if s["width"] == width]
            context.close()
        reduced = browser.new_context(viewport={"width": widths[0], "height": HEIGHT}, reduced_motion="reduce")
        page = reduced.new_page()
        for s in (s for s in steps if s["kind"] != "page" and s["width"] == widths[0]):
            got = _run_step(page, base, s, out, "reduced-")
            normal = next(
                r
                for r in result["steps"]
                if r["kind"] == s["kind"]
                and r["state"] == s["state"]
                and r["width"] == s["width"]
                and r.get("click") == s.get("click")
            )
            result["reduced_motion"].append(
                {
                    "state": s["state"],
                    "kind": s["kind"],
                    "verdict": motion_verdict(normal["motion"], got["motion"]),
                    "files": got["files"],
                }
            )
        reduced.close()
        browser.close()
    result["videos"] = sorted(str(v.relative_to(out)) for v in out.glob("video-w*/*.webm"))
    return result


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    base, out = argv[1], Path(argv[2])
    states: list[tuple[str, str]] = []
    clicks: list[str] = []
    widths: list[int] = []
    rest = iter(argv[3:])
    for flag in rest:
        value = next(rest, "")
        if flag == "--state":
            states.append(parse_state(value))
        elif flag == "--click" and value:
            clicks.append(value)
        elif flag == "--width" and value.isdigit():
            widths.append(int(value))
        else:
            print(f"đối số không hợp lệ: {flag} {value}")
            return 2
    result = capture(base, out, states, clicks, tuple(widths) or DEFAULT_WIDTHS)
    (out / "capture.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"steps": len(result["steps"]), "videos": result["videos"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
