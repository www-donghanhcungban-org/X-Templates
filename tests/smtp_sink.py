"""Máy chủ thư giả cho CI: nhận thư ứng dụng gửi qua SMTP rồi ghi mỗi thư một tệp, cùng dạng với bản dev của `web-app-ts`.

    python3 tests/smtp_sink.py <cổng> <thư mục>

Chỉ nghe 127.0.0.1, không TLS, không gửi tiếp đi đâu. Python 3.12 đã bỏ `smtpd` nên phần giao thức cần dùng nằm ở đây.
"""

from __future__ import annotations

import email.policy
import socketserver
import sys
from pathlib import Path
from uuid import uuid4

REPLIES = {b"DATA": b"354 end with dot", b"QUIT": b"221 bye"}


def as_text(raw: bytes) -> str:
    message = email.message_from_bytes(raw, policy=email.policy.default)
    body = message.get_body(("plain",))
    return f"Tới: {message['To']}\nTiêu đề: {message['Subject']}\n\n{body.get_content() if body else ''}"


class Session(socketserver.StreamRequestHandler):
    folder: Path

    def reply(self, line: bytes) -> None:
        self.wfile.write(line + b"\r\n")

    def handle(self) -> None:
        self.reply(b"220 sink")
        for line in self.rfile:
            verb = line.split()[0].upper() if line.strip() else b""
            self.reply(REPLIES.get(verb, b"250 ok"))
            if verb == b"DATA":
                if not self.receive():
                    return
                self.reply(b"250 ok")
            if verb == b"QUIT":
                return

    def receive(self) -> bool:
        raw = bytearray()
        for line in self.rfile:
            if line == b".\r\n":
                break
            raw.extend(line.removeprefix(b"."))
        else:
            return False
        # Đổi tên sau khi ghi xong: người đọc không bao giờ thấy thư dở dang.
        partial = self.folder / f"{uuid4().hex}.part"
        partial.write_text(as_text(bytes(raw)), encoding="utf-8")
        partial.rename(partial.with_suffix(".txt"))
        return True


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not argv[0].isdigit():
        print("dùng: smtp_sink.py <cổng> <thư mục>", file=sys.stderr)
        return 2
    Session.folder = Path(argv[1])
    Session.folder.mkdir(parents=True, exist_ok=True)
    with socketserver.ThreadingTCPServer(("127.0.0.1", int(argv[0])), Session) as server:
        server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
