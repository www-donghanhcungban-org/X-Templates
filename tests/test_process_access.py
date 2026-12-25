"""Thực thi hợp đồng T-5891 trên dữ liệu tổng hợp."""

import hashlib
import importlib.util
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

SOURCE = Path(__file__).parent / "fixtures/process/access/scenario.py"
SPEC = importlib.util.spec_from_file_location("access_fixture", SOURCE)
assert SPEC and SPEC.loader
fixture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture)


class ProcessAccessTest(unittest.TestCase):
    def test_role_and_tenant_on_warm_cache(self):
        app = fixture.Access()
        lan = app.issue("lan")
        minh = app.issue("minh")
        self.assertEqual(app.request(lan, "a", "1", "read"), (200, "mẫu A"))
        self.assertEqual(app.request(minh, "b", "1", "read"), (200, "mẫu B"))
        self.assertEqual(app.request(minh, "a", "1", "read"), (403, None))
        self.assertEqual(app.request(lan, "b", "1", "write", "thay"), (403, None))
        self.assertEqual(app.request(lan, "b", "1", "read"), (200, "mẫu B"))
        self.assertEqual(app.request(lan, "a", "1", "write", "mới"), (200, "mới"))
        self.assertEqual(app.request(lan, "a", "1", "read"), (200, "mới"))
        self.assertEqual(app.request(lan, "a", "", "read"), (404, None))
        self.assertEqual(app.request(lan, "a", "1", "delete"), (403, None))

    def test_changes_before_concurrent_reads(self):
        app = fixture.Access()
        lan = app.issue("lan")
        self.assertEqual(app.request(lan, "a", "1", "read"), (200, "mẫu A"))
        readers_ready = Event()
        changed = Event()

        def stale_request():
            readers_ready.set()
            changed.wait()
            return app.request(lan, "a", "1", "write", "bản cũ")

        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = pool.submit(stale_request)
            readers_ready.wait()
            try:
                app.change_role("lan", "a", "viewer")
            finally:
                changed.set()
            self.assertEqual(pending.result(), (401, None))
        fresh = app.issue("lan")
        self.assertEqual(app.request(fresh, "a", "1", "write", ""), (403, None))
        self.assertEqual(app.request(fresh, "a", "1", "read"), (200, "mẫu A"))
        app.revoke("lan")
        self.assertEqual(app.request(fresh, "a", "1", "read"), (401, None))

    def test_log_fields_and_package_identity(self):
        app = fixture.Access()
        marker = "DỮ LIỆU NHẠY CẢM GIẢ"
        lan = app.issue("lan")
        self.assertEqual(app.request(lan, "a", "1", "write", marker), (200, marker))
        self.assertEqual(app.request(lan, marker, "1", "read"), (403, None))
        self.assertEqual(app.audit, [{"kind": "access", "status": 200}, {"kind": "access", "status": 403}])
        self.assertNotIn(marker, json.dumps(app.audit, ensure_ascii=False))
        content = b"offline package"
        receipt = {
            "repository": "example/offline",
            "builder": "offline-release",
            "digest": hashlib.sha256(content).hexdigest(),
        }
        self.assertTrue(fixture.package_allowed(content, receipt))
        self.assertFalse(fixture.package_allowed(b"", receipt))
        self.assertFalse(fixture.package_allowed(content, {}))
        self.assertFalse(fixture.package_allowed(content, {**receipt, "builder": "unknown"}))
        self.assertFalse(fixture.package_allowed(content, {**receipt, "repository": "example/other"}))
