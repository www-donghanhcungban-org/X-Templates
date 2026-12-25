"""Dịch vụ giả, chỉ dùng trên thư mục thử nghiệm."""

import json
from datetime import date
from pathlib import Path


class Service:
    def __init__(self, root):
        self.root = Path(root)
        self.tickets = {}
        self.effort = 0
        self.resources = 0
        self.closed = False

    def receive(self, ticket, channel_up):
        if ticket in self.tickets or not channel_up:
            return False
        self.tickets[ticket] = "received"
        return True

    def route(self, ticket, team):
        if not team or self.tickets.get(ticket) != "received":
            raise ValueError("không phân tuyến được")
        self.tickets[ticket] = "routed"

    def respond(self, ticket, minutes, bytes_used):
        if self.tickets.get(ticket) != "routed" or minutes < 0 or bytes_used < 0:
            raise ValueError("chưa thể phản hồi")
        self.tickets[ticket] = "resolved"
        self.effort += minutes
        self.resources += bytes_used

    def reopen(self, ticket):
        if self.tickets.get(ticket) != "resolved":
            raise ValueError("chưa đóng")
        self.tickets[ticket] = "received"

    def publish_docs(self, text):
        (self.root / "docs.txt").write_text(text, encoding="utf-8")

    def upgrade(self, version):
        (self.root / "version.txt").write_text(version, encoding="utf-8")

    def api(self, version):
        if self.closed or version not in ("v1", "v2"):
            raise ValueError("không hỗ trợ")
        return version

    def export(self):
        return json.loads((self.root / "data.json").read_text(encoding="utf-8"))

    def erase(self):
        (self.root / "data.json").unlink(missing_ok=True)

    def expire_backup(self, today):
        path = self.root / "backup.json"
        backup = json.loads(path.read_text(encoding="utf-8"))
        if date.fromisoformat(backup["until"]) <= today:
            path.unlink()

    def retire(self, notified, migrated):
        if not notified or not migrated:
            raise ValueError("chưa đủ điều kiện nghỉ")
        self.closed = True
