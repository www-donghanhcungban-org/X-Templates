"""Mô phỏng hợp đồng riêng tư cho T-5889, không xác định nghĩa vụ pháp lý."""

from datetime import date


class Scenario:
    def __init__(self, policy, records):
        self.policy = policy
        self.records = list(records)
        self.consent = set()
        self.events = []

    def grant(self, subject, purpose):
        self.consent.add((subject, purpose))
        self.events.append(("grant", subject, purpose))

    def withdraw(self, subject, purpose):
        self.consent.discard((subject, purpose))
        self.events.append(("withdraw", subject, purpose))

    def allowed(self, subject, purpose, on):
        p = self.policy.get(purpose, {})
        required = ("source", "version", "effective", "jurisdiction", "license", "owner", "basis")
        if any(not p.get(k) for k in required):
            return False
        if date.fromisoformat(p["effective"]) > on:
            return False
        if p["basis"] == "consent":
            return (subject, purpose) in self.consent
        return p["basis"] == "documented"

    def delete(self, subject, evidence, on):
        kept = []
        for record in self.records:
            if record["subject"] != subject:
                kept.append(record)
                continue
            reason = evidence.get(record["id"])
            if (
                reason
                and reason.get("source")
                and reason.get("owner")
                and reason.get("until")
                and date.fromisoformat(reason["until"]) > on
            ):
                kept.append(record)
        self.records = kept

    def expire(self, on):
        self.records = [r for r in self.records if date.fromisoformat(r["until"]) > on]
