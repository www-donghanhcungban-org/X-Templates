"""Diễn tập ngoại tuyến trên bản sao tạm, không thao tác dữ liệu thật."""

import datetime as dt
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "support_fixture", Path(__file__).parent / "fixtures/process/support/service.py"
)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class SupportProcessTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / "data.json").write_text(json.dumps({"user": "giả"}), encoding="utf-8")
        (self.root / "backup.json").write_text(json.dumps({"until": "2027-01-01"}), encoding="utf-8")
        self.app = module.Service(self.root)

    def test_receive_route_reply_reopen_and_measure(self):
        self.assertFalse(self.app.receive("1", False))
        self.assertNotIn("1", self.app.tickets)
        self.assertTrue(self.app.receive("1", True))
        self.assertFalse(self.app.receive("1", True))
        with self.assertRaises(ValueError):
            self.app.respond("1", 1, 3)
        self.app.route("1", "support")
        self.app.respond("1", 5, 64)
        self.app.reopen("1")
        self.app.route("1", "support")
        self.app.respond("1", 3, 32)
        self.assertEqual((self.app.tickets["1"], self.app.effort, self.app.resources), ("resolved", 8, 96))

    def test_document_upgrade_and_existing_api_client(self):
        self.app.publish_docs("hướng dẫn cũ")
        self.app.upgrade("2")
        self.assertEqual(self.app.api("v1"), "v1")
        self.app.publish_docs("hướng dẫn mới")
        self.assertEqual((self.root / "docs.txt").read_text(encoding="utf-8"), "hướng dẫn mới")
        self.assertEqual((self.root / "version.txt").read_text(encoding="utf-8"), "2")
        with self.assertRaises(ValueError):
            self.app.api("v3")

    def test_export_erase_retention_and_retire(self):
        self.assertEqual(self.app.export(), {"user": "giả"})
        for notice, migrated in ((False, False), (True, False), (False, True)):
            with self.assertRaises(ValueError):
                self.app.retire(notice, migrated)
            self.assertEqual(self.app.api("v1"), "v1")
        self.app.erase()
        self.assertFalse((self.root / "data.json").exists())
        self.app.expire_backup(dt.date(2026, 12, 31))
        self.assertTrue((self.root / "backup.json").exists())
        self.app.expire_backup(dt.date(2027, 1, 1))
        self.assertFalse((self.root / "backup.json").exists())
        self.app.retire(True, True)
        with self.assertRaises(ValueError):
            self.app.api("v1")


if __name__ == "__main__":
    unittest.main()
