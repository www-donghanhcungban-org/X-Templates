"""Thử hợp đồng mô phỏng, không khẳng định luật hoặc sản phẩm đích đã tuân thủ."""

import copy
import datetime as dt
import importlib.util
import pathlib
import unittest

PATH = pathlib.Path(__file__).parent / "fixtures/process/privacy/scenario.py"
SPEC = importlib.util.spec_from_file_location("privacy_scenario", PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)

TODAY = dt.date(2026, 12, 26)
POLICY = {
    "source": "https://example.test/source",
    "version": "1",
    "effective": "2026-01-01",
    "jurisdiction": "XX",
    "license": "quyền thử nghiệm giả",
    "owner": "chủ dữ liệu giả",
    "basis": "consent",
}
RECORDS = [
    {"id": "a", "subject": "alice", "until": "2027-01-01"},
    {"id": "b", "subject": "alice", "until": "2027-01-02"},
    {"id": "c", "subject": "bob", "until": "2026-12-26"},
    {"id": "d", "subject": "bob", "until": "2026-12-27"},
]


class PrivacyProcessTest(unittest.TestCase):
    def setUp(self):
        self.model = module.Scenario({"analytics": copy.deepcopy(POLICY)}, copy.deepcopy(RECORDS))

    def test_missing_basis_source_owner_or_version_denies(self):
        self.model.grant("alice", "analytics")
        self.assertTrue(self.model.allowed("alice", "analytics", TODAY))
        for field in POLICY:
            with self.subTest(field=field):
                saved = self.model.policy["analytics"].pop(field)
                self.assertFalse(self.model.allowed("alice", "analytics", TODAY))
                self.model.policy["analytics"][field] = saved
        self.model.policy["analytics"]["effective"] = "2026-12-27"
        self.assertFalse(self.model.allowed("alice", "analytics", TODAY))
        self.assertFalse(self.model.allowed("alice", "unknown", TODAY))

    def test_consent_withdrawal_is_subject_and_purpose_specific(self):
        self.assertFalse(self.model.allowed("alice", "analytics", TODAY))
        self.model.grant("alice", "analytics")
        self.assertTrue(self.model.allowed("alice", "analytics", TODAY))
        self.assertFalse(self.model.allowed("bob", "analytics", TODAY))
        self.model.withdraw("alice", "analytics")
        self.assertFalse(self.model.allowed("alice", "analytics", TODAY))
        self.assertEqual(self.model.events, [("grant", "alice", "analytics"), ("withdraw", "alice", "analytics")])

    def test_delete_requires_evidence_per_record_and_preserves_other_subject(self):
        evidence = {
            "a": {"source": "nguồn giả", "owner": "chủ giả", "until": "2027-01-01"},
            "b": {"source": "", "owner": "chủ giả", "until": "2027-01-01"},
        }
        self.model.delete("alice", evidence, TODAY)
        self.assertEqual([r["id"] for r in self.model.records], ["a", "c", "d"])
        self.model.delete("alice", {}, TODAY)
        self.assertEqual([r["id"] for r in self.model.records], ["c", "d"])

    def test_retention_boundary(self):
        self.model.expire(TODAY)
        self.assertEqual([r["id"] for r in self.model.records], ["a", "b", "d"])
        self.model.expire(dt.date(2027, 1, 2))
        self.assertEqual(self.model.records, [])

    def test_expired_exception_does_not_retain(self):
        self.model.delete("alice", {"a": {"source": "giả", "owner": "giả", "until": "2026-12-26"}}, TODAY)
        self.assertEqual([r["id"] for r in self.model.records], ["c", "d"])

    def test_wrong_consent_and_expiry_are_detected(self):
        # Các lỗi cố ý được so với kết quả định trước, không dùng logic fixture làm oracle.
        self.model.grant("alice", "analytics")
        self.model.withdraw("alice", "analytics")
        self.model.consent.add(("alice", "analytics"))
        with self.assertRaises(AssertionError):
            self.assertFalse(self.model.allowed("alice", "analytics", TODAY))
        self.model.records = copy.deepcopy(RECORDS)
        with self.assertRaises(AssertionError):
            self.assertNotIn("c", [r["id"] for r in self.model.records])


if __name__ == "__main__":
    unittest.main()
