"""Chạy đúng các lệnh in trong mục `Bắt đầu` của dự án vừa tạo, kiểm nội dung trang rồi dọn dịch vụ (R-23).

    python3 tests/pack_first_run.py <pack> <thư-mục-dự-án>

CI `pack-first-run.yml` dùng; chạy được ở máy (cần Node 24, pnpm, Docker cho `web-api-ts`). Lệnh và địa chỉ đọc từ
README.md của dự án, nên README lệch hành vi thật là đỏ. Kèm các ca hỏng của `web-api-ts`: thiếu DB, chưa migrate, thiếu
Docker, cổng bận.
"""

from __future__ import annotations

import html
import os
import re
import shlex
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from uuid import uuid4

PACKS = ("web-api-ts", "web-app-ts", "site-cms-ts")
SERVERS = ("pnpm dev", "pnpm prototype")  # lệnh không tự thoát: chạy nền, kiểm trang rồi dừng cả nhóm tiến trình
NO_DOCKER = {"DOCKER_HOST": "unix:///nonexistent/docker.sock"}
WAIT_SECONDS = 180


@dataclass(frozen=True)
class Step:
    commands: list[str]
    url: str


def printed_steps(readme: str) -> list[Step]:
    """Các bước chạy thử in ở mục `Bắt đầu`: dòng có điều kiện cần và địa chỉ để mở."""
    section = readme.split("## Bắt đầu\n\n", 1)[1].split("\n\n", 1)[0]
    steps = []
    for line in section.splitlines():
        url = re.search(r"rồi mở (http://\S+?)\. Cần ", line)
        if url:
            steps.append(Step(re.findall(r"`([^`]+)`", line), url.group(1)))
    return steps


def expected_page(pack: str, app: Path) -> list[bytes]:
    """Nội dung trang phải có: giao diện ghi chú đúng từng byte; site có tên công ty và phần giới thiệu."""
    if pack == "web-api-ts":
        return [(app / "src/notes-ui/index.html").read_bytes()]
    if pack == "web-app-ts":  # chưa đăng nhập thì trang đầu chuyển tới màn đăng nhập
        return ["<title>Đăng nhập".encode(), b'name="password"']
    name = re.search(r'name: "([^"]+)"', (app / "src/site.ts").read_text(encoding="utf-8"))
    if name is None:
        raise ValueError("src/site.ts không còn `name:`")
    return [name.group(1).encode(), 'id="services"'.encode()]


def environment(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Môi trường của người mới: không thừa kế biến cơ sở dữ liệu, máy chủ thư hay PORT."""
    inherited = ("DATABASE_URL", "MIGRATION_DATABASE_URL", "PORT", "SMTP_URL", "MAIL_FROM", "BETTER_AUTH_URL")
    env = {key: value for key, value in os.environ.items() if key not in inherited}
    return {**env, "ASTRO_TELEMETRY_DISABLED": "1", **(extra or {})}


def run(app: Path, command: str, extra: dict[str, str] | None = None) -> None:
    print(f"$ {command}", flush=True)
    subprocess.run(shlex.split(command), cwd=app, env=environment(extra), check=True, timeout=900)


def expect_failure(app: Path, command: str, needle: str, extra: dict[str, str] | None = None) -> None:
    """Lệnh phải thoát khác 0, tự dừng và nói `needle` (lệnh sửa); không traceback."""
    print(f"$ {command}  # phải lỗi, nêu: {needle}", flush=True)
    result = subprocess.run(
        shlex.split(command), cwd=app, env=environment(extra), capture_output=True, text=True, timeout=120, check=False
    )
    output = result.stdout + result.stderr
    print(output, flush=True)
    if result.returncode == 0 or needle not in output or "\n    at " in output or "Traceback" in output:
        raise AssertionError(f"`{command}` phải lỗi một câu có {needle!r} (mã {result.returncode})")


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=10) as response:
        body: bytes = response.read()
    return body


def check_page(url: str, needles: list[bytes], alive: Callable[[], bool], seconds: int = WAIT_SECONDS) -> None:
    for _ in range(seconds):
        try:
            body = fetch(url)
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if not alive():
                break
            time.sleep(1)
            continue
        missing = [needle for needle in needles if needle not in body]
        if missing:
            raise AssertionError(f"{url} thiếu nội dung {missing[0][:80]!r}")
        print(f"✓ {url} đúng nội dung", flush=True)
        return
    raise AssertionError(f"{url} không trả lời")


def sign_up_by_mail(app: Path, url: str) -> None:
    """Người mới của `web-app-ts` xin liên kết như trình duyệt tắt JavaScript, rồi mở liên kết trong thư ở `.data/mail/`."""
    page = urllib.parse.urljoin(url, "dang-ky")
    form = re.search(r"<form.*?</form>", fetch(page).decode(), re.S)
    if form is None:
        raise AssertionError(f"{page} không có form")
    inputs = [dict(re.findall(r'(\w+)="([^"]*)"', tag)) for tag in re.findall(r"<input[^>]*>", form.group())]
    hidden = {item["name"]: html.unescape(item.get("value", "")) for item in inputs if item.get("type") == "hidden"}
    boundary = uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'
        for name, value in {**hidden, "email": "nguoi-moi@example.com"}.items()
    ]
    headers = {"content-type": f"multipart/form-data; boundary={boundary}", "origin": url.rstrip("/")}
    request = urllib.request.Request(page, "".join([*parts, f"--{boundary}--\r\n"]).encode(), headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        if ".data/mail/" not in response.read().decode():
            raise AssertionError("màn đăng ký không chỉ chỗ xem thư")
    for _ in range(WAIT_SECONDS):
        for mail in (app / ".data/mail").glob("*.txt"):
            link = re.search(r"http://\S+/dat-mat-khau\S+", mail.read_text(encoding="utf-8"))
            if link:
                check_page(link.group(), [b'name="password"', "Họ tên".encode()], lambda: True)
                return
        time.sleep(1)
    raise AssertionError("không có thư nào ở .data/mail/")


def serve(app: Path, command: str, url: str, needles: list[bytes], during: Callable[[], None]) -> None:
    print(f"$ {command} &", flush=True)
    server = subprocess.Popen(shlex.split(command), cwd=app, env=environment(), start_new_session=True)
    try:
        check_page(url, needles, lambda: server.poll() is None)
        during()
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=60)


def container_name(app: Path) -> str | None:
    env_file = app / ".env"
    text = env_file.read_text(encoding="utf-8") if env_file.is_file() else ""
    found = re.search(r"^XT_DEV_DB_CONTAINER=([\w.-]+)$", text, re.M)
    return found.group(1) if found else None


def before_dev_database(app: Path) -> None:
    """Trước `pnpm db:dev`: thiếu DB và thiếu Docker."""
    expect_failure(app, "pnpm dev", "`pnpm db:dev`")
    expect_failure(app, "pnpm db:dev", "Docker", NO_DOCKER)


def after_dev_database(app: Path) -> None:
    """Sau `pnpm db:dev`: DB tắt, rồi chưa migrate; mỗi ca sửa bằng đúng lệnh được in."""
    name = container_name(app)
    if name is None:
        raise AssertionError(".env không có XT_DEV_DB_CONTAINER")
    run(app, f"docker stop {name}")
    expect_failure(app, "pnpm dev", "`pnpm db:dev`")
    run(app, "pnpm db:dev")
    run(app, "node --env-file=.env src/migrate.ts down")
    expect_failure(app, "pnpm dev", "`pnpm migrate up`")
    run(app, "pnpm migrate up")


def run_step(app: Path, step: Step, needles: list[bytes]) -> None:
    for command in step.commands:
        if command in SERVERS:
            busy = command == "pnpm dev" and container_name(app) is not None
            during = (lambda: expect_failure(app, command, "đang bận")) if busy else (lambda: None)
            if (app / "src/server/inbox.ts").is_file():
                during = partial(sign_up_by_mail, app, step.url)
            serve(app, command, step.url, needles, during)
            return
        if command == "pnpm db:dev":
            before_dev_database(app)
            run(app, command)
            after_dev_database(app)
        else:
            run(app, command)
    check_page(step.url, needles, lambda: True)


def cleanup(app: Path) -> None:
    """Dừng preview và xoá container + volume của DB dev; chạy cả khi bước trước đỏ, lỗi dọn không che lỗi gốc."""
    commands = [["node", "scripts/dev-preview.mjs", "stop"]] if (app / "scripts/dev-preview.mjs").is_file() else []
    name = container_name(app)
    if name:
        commands += [["docker", "rm", "--force", name], ["docker", "volume", "rm", name]]
    for command in commands:
        subprocess.run(command, cwd=app, env=environment(), check=False, timeout=300)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in PACKS:
        print(f"dùng: pack_first_run.py {'|'.join(PACKS)} <thư-mục-dự-án>", file=sys.stderr)
        return 2
    pack, app = argv[0], Path(argv[1]).resolve()
    steps = printed_steps((app / "README.md").read_text(encoding="utf-8"))
    if not steps:
        print("✗ README.md không in bước chạy thử nào", file=sys.stderr)
        return 1
    needles = expected_page(pack, app)
    try:
        for step in steps:
            run_step(app, step, needles)
    finally:
        cleanup(app)
    print(f"✓ {pack}: {len(steps)} bước in trong README chạy được")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
