"""T-5899 dùng cohort giả UTC để kiểm phép đo và rút đồng ý."""

import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parent / "fixtures/process/growth/contract.py"
spec = importlib.util.spec_from_file_location("growth_contract", PATH)
assert spec and spec.loader
growth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(growth)


def event(eid, user, kind, day):
    return {"id": eid, "user": user, "kind": kind, "at": f"2026-12-{day:02}T12:00:00+00:00"}


class GrowthTest(unittest.TestCase):
    def test_campaign_cohort_and_duplicate(self):
        events = [
            event("1", "a", "consent", 1),
            event("2", "a", "enter", 1),
            event("3", "a", "complete", 1),
            event("4", "a", "activate", 1),
            event("5", "a", "return", 8),
            event("6", "a", "cancel", 8),
            event("7", "b", "consent", 4),
            event("8", "b", "enter", 4),
            event("9", "b", "activate", 4),
            event("10", "b", "complaint", 5),
        ]
        self.assertEqual(
            growth.measure(events + [events[2]], "2026-12-08"),
            {"conversion": 0.5, "d7": 1.0, "cancel": 1, "refund": 0, "complaint": 1},
        )
        self.assertIsNone(growth.measure(events, "2026-12-08", complete=False))
        self.assertIsNone(growth.measure([], "2026-12-08")["d7"])
        with self.assertRaises(ValueError):
            growth.measure(events + [event("11", "a", "withdraw", 9), event("12", "a", "return", 10)], "2026-12-10")
        with self.assertRaises(ValueError):
            growth.measure(events + [event("2", "a", "refund", 1)], "2026-12-08")

    def test_experiment_predeclared_and_sample(self):
        plan = {
            "hypothesis": "Tăng kích hoạt",
            "primary": "complete",
            "guardrail": "complaint",
            "unit": "user",
            "stop": "khiếu nại tăng",
            "minimum_effect": 0.1,
            "randomized": True,
            "sample_required": 4,
            "max_imbalance": 1,
        }
        assignments = [{"id": "a", "group": "control"}, {"id": "b", "group": "treatment"}]
        self.assertEqual(growth.experiment(plan, assignments), "chưa đủ mẫu")
        one_arm = [{"id": "a", "group": "control"}, {"id": "b", "group": "control"}]
        self.assertEqual(growth.experiment(dict(plan, sample_required=2, max_imbalance=2), one_arm), "chưa đủ mẫu")
        self.assertEqual(
            growth.experiment(plan, assignments + [{"id": "c", "group": "control"}, {"id": "d", "group": "treatment"}]),
            "đủ mẫu",
        )
        with self.assertRaises(ValueError):
            growth.experiment(plan, assignments + [{"id": "a", "group": "control"}])
        with self.assertRaises(ValueError):
            growth.experiment(plan, [{"id": "a", "group": "control"}, {"id": "b", "group": "control"}])
        with self.assertRaises(ValueError):
            growth.experiment({**plan, "randomized": False}, assignments)

    def test_randomization_and_message(self):
        ids = ["a", "b", "c", "d"]
        self.assertEqual(growth.assign(ids, 42), growth.assign(list(reversed(ids)), 42))
        self.assertEqual(len({x["id"] for x in growth.assign(ids, 42)}), 4)
        growth.check_promise({"price": 100, "duration_days": 30}, {"price": 100, "duration_days": 30})
        with self.assertRaises(ValueError):
            growth.check_promise({"price": 0, "duration_days": 30}, {"price": 100, "duration_days": 30})

    def test_event_time_controls_consent_and_funnel(self):
        events = [event("1", "a", "consent", 1), event("2", "a", "enter", 2), event("3", "a", "complete", 3)]
        self.assertEqual(growth.measure(list(reversed(events)), "2026-12-08")["conversion"], 1)
        with self.assertRaises(ValueError):
            growth.measure(
                [event("1", "a", "consent", 1), event("3", "a", "complete", 2), event("2", "a", "enter", 3)],
                "2026-12-08",
            )
