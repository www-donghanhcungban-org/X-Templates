"""Tạo bản sao mù: đổi tên ngẫu nhiên, chép cả cây bản dựng trừ tệp lộ phương pháp, rồi thử khởi động server.

Dùng: python3 -I blind.py <thư mục gốc cặp> <tên nhánh A> <tên nhánh B> [<blind-map.json cũ>]
Ghi ánh xạ x1/x2 -> nhánh vào <gốc cặp>/blind-map.json (người chấm không được đọc tệp này). Có tệp ánh xạ cũ thì dùng
lại đúng nhãn đó (vòng 2: bản dựng đầu và bản sau yêu cầu đổi cùng nhãn để một người chấm xem cả hai).
Thoát 1 nếu một bản sao không khởi động được (không giao người chấm khi đó).
"""

from __future__ import annotations

import fnmatch
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

EXCLUDE = (
    "tests",
    "test",
    "verify",
    "tools",
    "shots",
    "logs",
    "grade",
    "node_modules",
    "__pycache__",
    "README.md",
    "reference",
    "api-contract.md",
    "prototype",
    "prototype.html",
    "prototype*.html",
    "prototype*.js",
    "check_*.py",
    "check-*.js",
    "check-*.py",
    "run_fresh.py",
    "*.log",
    "*.png",
    "*.sh",
    "checks",
    "*.pid",
    "make_*.py",
    "empty-data.json",
    "e2e*.py",
    "api-check*",
    "check*.py",
    "api_check*",
    "proto_check*",
    "e2e_check*",
)


def ignore(_dir: str, names: list[str]) -> set[str]:
    return {n for n in names if any(fnmatch.fnmatch(n, pat) for pat in EXCLUDE)}


def boots(build: Path) -> bool:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen(
        ["node", "server.js"],
        cwd=build,
        env={**os.environ, "PORT": str(port)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                return False
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as resp:
                    return bool(resp.status < 500)
            except OSError:
                time.sleep(0.3)
        return False
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def choose_arms(arms: list[str], reuse: Path | None) -> list[str]:
    """Thứ tự x1, x2: lấy từ ánh xạ đã có (cùng nhãn cho bản dựng đầu và bản sau đổi) hoặc tung ngẫu nhiên."""
    if reuse is not None:
        mapping = json.loads(reuse.read_text(encoding="utf-8"))
        ordered = [mapping["x1"], mapping["x2"]]
        if sorted(ordered) != sorted(arms):
            raise ValueError(f"ánh xạ cũ {ordered} không khớp nhánh {arms}")
        return ordered
    ordered = list(arms)
    if secrets.randbelow(2):
        ordered.reverse()
    return ordered


def main(argv: list[str]) -> int:
    root = Path(argv[1])
    arms = choose_arms([argv[2], argv[3]], Path(argv[4]) if len(argv) > 4 else None)
    out = root / "blind"
    if out.exists():
        shutil.rmtree(out)
    mapping = {}
    for label, arm in zip(("x1", "x2"), arms):
        shutil.copytree(root / arm, out / label, ignore=ignore)
        mapping[label] = arm
    (root / "blind-map.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    bad = [label for label in mapping if not boots(out / label)]
    print("đã tạo", sorted(mapping), "| không khởi động được:", bad or "không")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
