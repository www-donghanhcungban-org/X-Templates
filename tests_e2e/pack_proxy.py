"""Gói `web-app-ts` chạy sau Caddy có HTTPS (T-5868): dùng đúng Caddyfile của dự án, rồi sửa sai từng chỗ và đòi bài kiểm đỏ.

    python3 tests_e2e/pack_proxy.py --project <dự án đã `pnpm build`> --caddy <binary caddy> --database-url <tài khoản ứng dụng>

Cơ sở dữ liệu đã áp migration. Cần Playwright và `certutil` (gói `libnss3-tools`). Chứng chỉ do CA nội bộ của Caddy cấp;
curl của Python và Chromium tin đúng CA đó, không tắt kiểm chứng chỉ. Các ca sai nằm ở khoá `proxy` trong `mutants.json`.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "framework/templates/packs/web-app-ts"
# Máy đóng vai CDN đứng trước Caddy, khai theo ghi chú đầu Caddyfile.
CDN = "127.0.0.9"
# Địa chỉ thứ hai của máy mà Caddy cũng nghe, để thử cổng ứng dụng không mở ra ngoài proxy.
OTHER_ADDRESS = "127.0.0.3"
CDN_SERVERS = f"trusted_proxies static {CDN}/32\ntrusted_proxies_strict"


@dataclass
class Stack:
    """Một lượt chạy: địa chỉ công khai, cổng, chỗ có thư và chỗ có CA của Caddy."""

    args: argparse.Namespace
    work: Path

    @property
    def url(self) -> str:
        return "https://localhost" + ("" if self.args.https_port == 443 else f":{self.args.https_port}")

    @property
    def root_ca(self) -> Path:
        return self.work / "data/caddy/pki/authorities/local/root.crt"

    def request(
        self,
        path: str,
        *,
        tls: bool = True,
        source: str = "127.0.0.1",
        body: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> http.client.HTTPResponse:
        """`source` là địa chỉ thật của khách: cả dải 127/8 đều là máy này."""
        where = {"timeout": 10, "source_address": (source, 0)}
        if tls:
            context = ssl.create_default_context(cafile=str(self.root_ca))
            connection = http.client.HTTPSConnection("localhost", self.args.https_port, context=context, **where)
        else:
            connection = http.client.HTTPConnection("localhost", self.args.http_port, **where)
        data = None if body is None else json.dumps(body)
        connection.request("GET" if body is None else "POST", path, data, headers or {})
        response = connection.getresponse()
        response.read()
        connection.close()
        return response


def redirects_to_https(stack: Stack) -> None:
    # Caddy chuyển sang cổng HTTPS công khai (443), kể cả khi bài kiểm cho nó nghe cổng khác.
    response = stack.request("/dang-nhap", tls=False)
    location = response.headers.get("location")
    assert response.status in (301, 308) and location == "https://localhost/dang-nhap", (
        f"HTTP không chuyển sang HTTPS: {response.status} {location}"
    )


def sends_hsts(stack: Stack) -> None:
    value = stack.request("/dang-nhap").headers.get("strict-transport-security", "")
    assert value.startswith("max-age=") and int(value[8:].split(";")[0]) >= 31536000, f"thiếu HSTS: {value!r}"


def app_port_is_local(stack: Stack) -> None:
    """Ứng dụng chỉ nghe 127.0.0.1: gọi qua địa chỉ khác của máy bị từ chối, còn cổng của Caddy thì vào được."""
    socket.create_connection((OTHER_ADDRESS, stack.args.https_port), timeout=5).close()
    try:
        socket.create_connection((OTHER_ADDRESS, stack.args.app_port), timeout=5).close()
    except ConnectionRefusedError:
        return
    raise AssertionError("cổng ứng dụng mở ra ngoài proxy")


def sign_in(stack: Stack, source: str, forwarded: str) -> int:
    """Một lượt đăng nhập sai, email mới mỗi lượt để khoá theo tài khoản không can dự."""
    body = {"email": f"{uuid4().hex}@example.com", "password": "sai-mat-khau-roi"}
    headers = {"content-type": "application/json", "origin": stack.url, "x-forwarded-for": forwarded}
    return stack.request("/api/auth/sign-in/email", source=source, body=body, headers=headers).status


def counted_per_client(statuses: list[int], other: int) -> None:
    """Máy chủ cho một địa chỉ 5 lượt đăng nhập mỗi phút: khách đổi X-Forwarded-For vẫn bị chặn, khách khác thì không."""
    assert set(statuses) <= {401, 429}, f"đăng nhập trả mã lạ: {statuses}"
    assert 429 in statuses, f"X-Forwarded-For giả né được giới hạn: {statuses}"
    assert other == 401, f"khách ở địa chỉ khác bị giới hạn chung: {other}"


def limits_real_address(stack: Stack) -> None:
    first, second = (f"127.{a}.{b}.{2 + c % 200}" for a, b, c in (secrets.token_bytes(3), secrets.token_bytes(3)))
    statuses = [sign_in(stack, first, f"203.0.113.{n}") for n in range(1, 21)]
    counted_per_client(statuses, sign_in(stack, second, "203.0.113.200"))


def limits_behind_cdn(stack: Stack) -> None:
    """CDN nối địa chỉ khách vào sau giá trị khách tự khai: chỉ phần CDN thêm mới là địa chỉ thật."""
    first, second = (f"198.{net}.{secrets.randbelow(256)}.{2 + secrets.randbelow(200)}" for net in (18, 19))
    statuses = [sign_in(stack, CDN, f"203.0.113.{n}, {first}") for n in range(1, 21)]
    counted_per_client(statuses, sign_in(stack, CDN, second))


def saves_through_proxy(stack: Stack) -> None:
    """Đăng ký qua thư, đăng nhập lại bằng mật khẩu, rồi lưu và xoá bằng Server Actions trên Chromium."""
    sys.path.insert(0, str(stack.args.project / "tests_e2e"))
    from app_flow import PASSWORD, ask_for_link, fill_customer
    from playwright.sync_api import expect, sync_playwright

    home = stack.work / "home"
    store = f"sql:{home / '.pki/nssdb'}"
    if not (home / ".pki/nssdb").is_dir():
        (home / ".pki/nssdb").mkdir(parents=True)
        subprocess.run(["certutil", "-N", "--empty-password", "-d", store], check=True, timeout=30)
    command = ["certutil", "-A", "-n", "caddy-thu", "-t", "C,,", "-i", str(stack.root_ca), "-d", store]
    subprocess.run(command, check=True, timeout=30)
    email = f"thu-{uuid4().hex[:10]}@example.com"
    with sync_playwright() as playwright:
        # Chromium đọc CA người dùng tự tin ở `$HOME/.pki/nssdb`; HOME riêng để không đụng kho của máy.
        browser = playwright.chromium.launch(executable_path=stack.args.browser, env={**os.environ, "HOME": str(home)})
        try:
            context = browser.new_context(locale="vi-VN")
            page = context.new_page()
            page.set_default_timeout(10_000)
            page.goto(f"{stack.url}/dang-ky")
            page.goto(stack.url + ask_for_link(page, stack.work / "mail", email))
            page.get_by_label("Họ tên").fill("Lê Minh Hoà")
            page.get_by_label("Mật khẩu mới").fill(PASSWORD)
            page.get_by_role("button", name="Đặt mật khẩu").click()
            page.get_by_label("Tên tổ chức").fill("Cửa hàng Bình Minh")
            page.get_by_role("button", name="Bắt đầu").click()
            page.get_by_role("button", name="Đăng xuất").click()
            expect(page).to_have_url(f"{stack.url}/dang-nhap")
            page.get_by_label("Email").fill(email)
            page.get_by_label("Mật khẩu").fill(PASSWORD)
            page.get_by_role("button", name="Đăng nhập").click()
            expect(page.get_by_role("heading", name="Khách hàng")).to_be_visible()
            cookies = context.cookies()
            assert any(c["name"].endswith("session_token") for c in cookies), "trình duyệt không nhận cookie phiên"
            assert all(c["name"].startswith("__Host-") and c["secure"] for c in cookies), (
                f"cookie thiếu bảo vệ: {cookies}"
            )
            page.get_by_role("button", name="Thêm khách hàng").click()
            fill_customer(page, "Trần Thị Ngọc Ánh", "0901 234 567", "1.250.000")
            expect(page.get_by_role("dialog")).to_be_hidden()
            page.reload()
            page.get_by_role("button", name="Xoá Trần Thị Ngọc Ánh").click()
            page.get_by_role("dialog").get_by_role("button", name="Xoá").click()
            expect(page.get_by_text("Chưa có khách hàng nào")).to_be_visible()
        finally:
            browser.close()


# Đăng nhập trước, giới hạn theo địa chỉ sau cùng: bài sau tự làm cạn lượt đăng nhập. Bài đăng nhập dùng 2 trong 5 lượt mỗi
# phút của 127.0.0.1, nên trong một phút chỉ chạy được hai lần (cấu hình đúng và một ca sai); thêm ca thứ hai là đỏ giả.
CHECKS: dict[str, Callable[[Stack], None]] = {
    "HTTP chuyển sang HTTPS": redirects_to_https,
    "HTTPS trả HSTS": sends_hsts,
    "cổng ứng dụng không mở ra ngoài": app_port_is_local,
    "đăng nhập rồi lưu, xoá qua proxy": saves_through_proxy,
    "X-Forwarded-For giả vẫn bị giới hạn theo địa chỉ thật": limits_real_address,
    "sau CDN, mỗi khách một bộ đếm": limits_behind_cdn,
}
# Bài cần khối `servers` mà dự án tự thêm; bài không có tên ở đây chạy đúng tệp phát hành.
SERVERS = {"sau CDN, mỗi khách một bộ đếm": CDN_SERVERS}


def load_cases(pack: Path) -> list[dict]:
    return json.loads((pack / "mutants.json").read_text(encoding="utf-8"))["proxy"]


def judge(check: Callable[[], None], evidence: str, log: Callable[[], str]) -> str:
    """Ca sai chỉ tính là bị bắt khi bài kiểm đỏ kèm đúng dấu hiệu của nó. Lỗi hạ tầng thì ném tiếp."""
    try:
        check()
    except AssertionError as error:
        return "" if evidence in f"{error}\n{log()}" else f"đỏ vì lý do khác: {error}"
    return "SỐNG SÓT: bài kiểm vẫn xanh"


@contextmanager
def running(argv: list[str], log: Path, ready: Callable[[int], object], **options) -> Iterator[None]:
    with log.open("ab") as out:
        process = subprocess.Popen(argv, stdout=out, stderr=subprocess.STDOUT, **options)
        try:
            for _ in range(300):
                if process.poll() is not None:
                    break
                try:
                    ready(process.pid)
                except OSError:
                    time.sleep(0.1)
                    continue
                yield
                return
            raise RuntimeError(f"{argv[0]} không chạy được:\n{log.read_text(errors='replace')[-2000:]}")
        finally:
            process.terminate()
            process.wait(timeout=30)


def require_free(port: int) -> None:
    # Chạy trước Popen để listener cũ không thể báo sẵn sàng thay tiến trình sắp chạy.
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(f"Không thể dùng cổng {port}: {exc}") from exc


def listening(port: int) -> Callable[[int], None]:
    require_free(port)

    def ready(pid: int) -> None:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
        if sys.platform != "linux":
            return
        # Trên runner Linux, xác nhận socket LISTEN cho IPv4 loopback thuộc tiến trình vừa mở.
        proc = Path("/proc") / str(pid)
        listeners = {
            f"socket:[{fields[9]}]"
            for row in (proc / "net/tcp").read_text().splitlines()[1:]
            if (fields := row.split())[3] == "0A" and fields[1] in (f"0100007F:{port:04X}", f"00000000:{port:04X}")
        }
        for fd in (proc / "fd").iterdir():
            try:
                if os.readlink(fd) in listeners:
                    return
            except FileNotFoundError:
                continue
        raise RuntimeError(f"Cổng {port} không thuộc tiến trình {pid}")

    return ready


@contextmanager
def site(stack: Stack, config: str, app_env: dict[str, str], servers: str = "") -> Iterator[None]:
    """Ứng dụng production và Caddy đứng trước, với `config` là nội dung Caddyfile của dự án (đã sửa sai, nếu là ca sai)."""
    args = stack.args
    env = {
        **os.environ,
        "HOSTNAME": "127.0.0.1",
        "PORT": str(args.app_port),
        "DATABASE_URL": args.database_url,
        "BETTER_AUTH_URL": stack.url,
        "BETTER_AUTH_SECRET": args.secret,
        "SMTP_URL": f"smtp://127.0.0.1:{args.smtp_port}",
        "MAIL_FROM": "Quản lý <gui@example.com>",
        **app_env,
    }
    # Khối toàn cục chỉ dành cho bài kiểm: CA nội bộ thay cho Let's Encrypt, không đụng kho tin cậy của máy.
    options = (
        "{\n\tlocal_certs\n\tskip_install_trust\n\tadmin off\n"
        # Ảnh runner có `outbound-proxy` giữ 127.0.0.2:443, nên không nghe mọi địa chỉ.
        f"\tdefault_bind 127.0.0.1 {OTHER_ADDRESS}\n"
        f"\thttp_port {args.http_port}\n\thttps_port {args.https_port}\n"
        + (f"\tservers {{\n{servers}\n}}\n" if servers else "")
        + "}\n"
    )
    (stack.work / "Caddyfile").write_text(options + config, encoding="utf-8")
    proxy_env = {
        **os.environ,
        "APP_DOMAIN": "localhost",
        "APP_UPSTREAM": f"127.0.0.1:{args.app_port}",
        "XDG_DATA_HOME": str(stack.work / "data"),
        "XDG_CONFIG_HOME": str(stack.work / "config"),
    }
    proxy = [str(args.caddy), "run", "--adapter", "caddyfile", "--config", str(stack.work / "Caddyfile")]
    require_free(args.http_port)
    require_free(args.https_port)
    with (
        running(
            ["node", "server.js"],
            stack.work / "app.log",
            listening(args.app_port),
            cwd=args.project / ".next/standalone",
            env=env,
        ),
        running(proxy, stack.work / "caddy.log", lambda _pid: stack.request("/readyz"), env=proxy_env),
    ):
        yield


def run(stack: Stack) -> list[str]:
    config = (stack.args.project / "ops/prod/Caddyfile").read_text(encoding="utf-8")
    problems: list[str] = []
    for servers in ("", CDN_SERVERS):
        with site(stack, config, {}, servers):
            try:
                untrusting = ssl.create_default_context()
                untrusting.minimum_version = ssl.TLSVersion.TLSv1_2
                with untrusting.wrap_socket(
                    socket.create_connection(("127.0.0.1", stack.args.https_port), timeout=10),
                    server_hostname="localhost",
                ):
                    raise AssertionError(
                        "CA thử đã có sẵn trong kho của máy: bài kiểm không chứng minh được việc kiểm chứng chỉ"
                    )
            except ssl.SSLCertVerificationError:
                pass
            for name, check in CHECKS.items():
                if SERVERS.get(name, "") == servers:
                    check(stack)
                    print(f"✓ {name}", flush=True)
    log = stack.work / "app.log"
    for case in load_cases(PACK):
        wrong = config
        if "find" in case:
            assert config.count(case["find"]) == 1, f"{case['id']}: Caddyfile đã đổi, cập nhật mutants.json"
            wrong = config.replace(case["find"], case["replace"])
        start = log.stat().st_size
        servers = case.get("servers", SERVERS.get(case["expect_fail"], ""))
        with site(stack, wrong, case.get("env", {}), servers):
            check = CHECKS[case["expect_fail"]]
            problem = judge(
                lambda check=check: check(stack),
                case["evidence"],
                lambda start=start: log.read_bytes()[start:].decode(errors="replace"),
            )
        print(f"✗ {case['id']}: {problem}" if problem else f"✓ cấu hình sai bị bắt: {case['id']}", flush=True)
        problems += [f"{case['id']}: {problem}"] if problem else []
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Kiểm gói web-app-ts sau Caddy có HTTPS")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--caddy", type=Path, required=True)
    parser.add_argument("--database-url", required=True, help="tài khoản ứng dụng, cơ sở dữ liệu đã áp migration")
    parser.add_argument("--http-port", type=int, default=80)
    parser.add_argument("--https-port", type=int, default=443)
    parser.add_argument("--app-port", type=int, default=3000)
    parser.add_argument("--smtp-port", type=int, default=2525)
    parser.add_argument("--browser", help="đường dẫn Chromium có sẵn; bỏ trống thì dùng bản của Playwright")
    args = parser.parse_args()
    args.project, args.caddy, args.secret = args.project.resolve(), args.caddy.resolve(), secrets.token_hex(32)
    with tempfile.TemporaryDirectory() as tmp:
        stack = Stack(args, Path(tmp))
        sink = [sys.executable, str(ROOT / "tests/smtp_sink.py"), str(args.smtp_port), str(stack.work / "mail")]
        with running(sink, stack.work / "smtp.log", listening(args.smtp_port)):
            problems = run(stack)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
