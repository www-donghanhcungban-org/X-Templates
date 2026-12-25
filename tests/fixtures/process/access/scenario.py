"""Mô hình ngoại tuyến cho hợp đồng phân quyền của T-5891."""

from __future__ import annotations

import hashlib
from threading import Lock


class Access:
    def __init__(self):
        self._lock = Lock()
        self._roles = {("lan", "a"): "editor", ("lan", "b"): "viewer", ("minh", "b"): "editor"}
        self._versions = {"lan": 0, "minh": 0}
        self._objects = {("a", "1"): "mẫu A", ("b", "1"): "mẫu B"}
        self._cache = {}
        self.audit = []

    def issue(self, actor):
        with self._lock:
            return actor, self._versions[actor]

    def change_role(self, actor, tenant, role):
        with self._lock:
            self._roles[(actor, tenant)] = role
            self._versions[actor] += 1

    def revoke(self, actor):
        with self._lock:
            self._versions[actor] += 1

    def _result(self, session, key, action, value):
        actor, version = session
        if self._versions.get(actor) != version:
            return 401, None
        role = self._roles.get((actor, key[0]))
        allowed = {"viewer": {"read"}, "editor": {"read", "write"}}
        if action not in allowed.get(role, set()):
            return 403, None
        if key not in self._objects:
            return 404, None
        if action == "write":
            self._objects[key] = value
            self._cache.pop(key, None)
        return 200, self._cache.setdefault(key, self._objects[key])

    def request(self, session, tenant, object_id, action, value=None):
        with self._lock:
            response = self._result(session, (tenant, object_id), action, value)
            self.audit.append({"kind": "access", "status": response[0]})
            return response


def package_allowed(content, receipt):
    """So ảnh giả với phiếu đã được lớp xác minh tin cậy chấp thuận."""
    return receipt == {
        "repository": "example/offline",
        "builder": "offline-release",
        "digest": hashlib.sha256(content).hexdigest(),
    }
