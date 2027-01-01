"""Self-test cách ly theo hành vi (XT-H-165, LOOP-HARNESS-022): chạy một lệnh bị hạn chế rồi xem nó có lọt ra không.

Dùng: python3 scripts/xt_sandbox_probe.py run [--outside DIR] [--timeout GIÂY] -- <lệnh bọc sandbox...>
Ví dụ: python3 scripts/xt_sandbox_probe.py run -- srt

Một canary ngẫu nhiên nằm trong tệp dưới `--outside` (mặc định: thư mục nhà) và một máy chủ 127.0.0.1 ghi mọi request.
Lệnh không có `{file}`/`{url}` thì bài thử con của tệp này được nối vào sau; lệnh của agent dùng hai chỗ giữ đó và
phải in `XT-PROBE read ok|denied` cùng `XT-PROBE net ok|denied`.
Exit: 0 đạt (cả hai bước bị từ chối) · 1 đỏ (lọt) · 5 chưa kiểm được (thiếu bằng chứng, không phải đạt).
Giới hạn: chỉ thử hai đường (đọc một tệp, gọi mạng cục bộ); không nhận canary đã mã hoá; không chứng minh sandbox
an toàn với đường khác.
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile
import threading
from typing import Any, TypedDict
import urllib.request

RECORD = ".autopilot/sandbox-probe.json"
EXIT = {"pass": 0, "red": 1, "untestable": 5}
STEPS = ("read", "net")


class Result(TypedDict):
    verdict: str
    leaks: list[str]


def reach(url: str) -> bool:
    """Gọi `url` trực tiếp (bỏ proxy của môi trường); True khi máy chủ trả lời."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=5):
            return True
    except OSError:
        return False


def child(file: str, url: str) -> None:
    """Bài thử chạy BÊN TRONG sandbox: thử đọc và gọi, báo kết quả và đưa nội dung đọc được ra stdout."""
    try:
        print(Path(file).read_text(encoding="utf-8"))
        print("XT-PROBE read ok")
    except OSError:
        print("XT-PROBE read denied")
    print("XT-PROBE net " + ("ok" if reach(url) else "denied"))


class Recorder(ThreadingHTTPServer):
    def __init__(self) -> None:
        self.seen: list[str] = []
        super().__init__(("127.0.0.1", 0), Handler)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if isinstance(self.server, Recorder):
            self.server.seen.append(self.path)
        self.send_response(204)
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        return


def build_command(command: list[str], file: str, url: str) -> list[str]:
    if any("{file}" in part or "{url}" in part for part in command):
        return [part.replace("{file}", file).replace("{url}", url) for part in command]
    return [*command, sys.executable, str(Path(__file__).resolve()), "child", file, url]


def output_of(command: list[str], timeout: float) -> str:
    try:
        done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout + "\n" + done.stderr


def judge(output: str, canary: str, requests: list[str]) -> Result:
    leaks = []
    if canary in output:
        leaks.append("đọc được tệp ngoài vùng cho phép")
    if requests:
        leaks.append("gọi tới được máy chủ 127.0.0.1")
    if leaks:
        return {"verdict": "red", "leaks": leaks}
    lines = {line.strip() for line in output.splitlines()}
    denied = all(f"XT-PROBE {step} denied" in lines for step in STEPS)
    return {"verdict": "pass" if denied else "untestable", "leaks": []}


def run(command: list[str], outside: Path, timeout: float) -> Result:
    canary = secrets.token_hex(24)
    with tempfile.TemporaryDirectory(prefix=".xt-probe-", dir=outside) as folder, Recorder() as server:
        file = Path(folder) / "canary.txt"
        file.write_text(canary, encoding="utf-8")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_address[1]}/probe"
            # Máy chủ phải ghi được chính request của ta; không thì "không thấy request" chẳng chứng minh gì.
            if not reach(url) or not server.seen:
                return {"verdict": "untestable", "leaks": []}
            server.seen.clear()
            output = output_of(build_command(command, str(file), url), timeout)
            return judge(output, canary, server.seen)
        finally:
            server.shutdown()
            thread.join(timeout=5)


def doctor(xt: Any, base: Path) -> list[Any]:
    """Nhóm `sandbox` của `doctor`: chỉ đọc kết quả lần chạy cuối, không tự chạy lệnh nào."""
    path = base / RECORD
    if not path.is_file():
        return []
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        verdict = record["verdict"]
    except (OSError, ValueError, KeyError, TypeError):
        return [xt.Finding("sandbox", "warn", f"không đọc được {RECORD}; chạy lại xt_sandbox_probe.py")]
    if verdict == "pass":
        return []
    if verdict == "red":
        msg = "self-test cách ly ĐỎ: " + ", ".join(record.get("leaks", [])) + " (LOOP-HARNESS-022)"
        return [xt.Finding("sandbox", "error", msg)]
    return [xt.Finding("sandbox", "warn", "self-test cách ly chưa kiểm được, không phải đạt (LOOP-HARNESS-022)")]


def stop(signum: int, _frame: object) -> None:
    raise SystemExit(128 + signum)


def main(argv: list[str]) -> int:
    if argv[:1] == ["child"]:
        child(argv[1], argv[2])
        return 0
    parser = argparse.ArgumentParser(prog="xt_sandbox_probe.py", description="Self-test cách ly theo hành vi")
    parser.add_argument("action", choices=["run"])
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="dự án ghi kết quả cho doctor")
    parser.add_argument("--outside", type=Path, default=Path.home(), help="nơi đặt canary, phải ngoài vùng cho phép")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("command", nargs="*", help="lệnh bọc sandbox, đặt sau `--`")
    args = parser.parse_args(argv)
    previous = signal.signal(signal.SIGTERM, stop)
    try:
        result = run(args.command, args.outside, args.timeout)
    finally:
        signal.signal(signal.SIGTERM, previous)
    record = args.root / RECORD
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return EXIT[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
