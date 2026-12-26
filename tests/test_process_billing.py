"""T-5900. Nghiệm thu sổ thuê bao trên đồng hồ và giá tổng hợp."""

import importlib.util
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Barrier

PATH = Path(__file__).parent / "fixtures/process/billing/scenario.py"
SPEC = importlib.util.spec_from_file_location("billing_fixture", PATH)
assert SPEC and SPEC.loader
scenario = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scenario)


def day(value):
    return datetime.fromisoformat(f"2027-01-{value:02}T00:00:00+00:00")


class ProcessBillingTest(unittest.TestCase):
    def setUp(self):
        self.sub = scenario.Subscription(
            [
                (day(1), "basic", "USD", 1200),
                (day(5), "basic", "USD", 1500),
                (day(1), "basic", "VND", 309000),
                (day(1), "pro", "USD", 2200),
            ],
            day(1),
            day(4),
        )

    def test_price_boundary_and_upgrade(self):
        sub = self.sub
        self.assertEqual(sub.access(day(1)), "trial")
        self.assertIsNone(sub.access(day(4)))
        old = sub.quote("base", "basic", "USD", day(4), day(10))
        self.assertEqual((old.amount, old.currency), (1200, "USD"))
        self.assertEqual(sub.quote("new", "basic", "USD", day(5), day(10)).amount, 1500)
        self.assertEqual(sub.quote("vnd", "basic", "VND", day(5), day(10)).amount, 309000)
        self.assertEqual(sub.quote("base", "basic", "USD", day(4), day(10)), old)
        with self.assertRaisesRegex(ValueError, "xung đột"):
            sub.quote("base", "basic", "USD", day(5), day(10))
        with self.assertRaises(ValueError):
            sub.quote("backwards", "basic", "USD", day(5), day(4))
        with self.assertRaises(ValueError):
            sub.quote("currency", "basic", "EUR", day(5), day(10))
        for key, tier, start, end in [("base", "basic", 4, 10), ("upgrade", "pro", 7, 15)]:
            with self.subTest(tier=tier):
                sub.quote(key, tier, "USD", day(start), day(end))
                self.assertEqual(sub.payment(f"paid-{key}", key, day(start), "paid"), "paid")
                self.assertEqual(sub.access(day(start)), tier)
        self.assertEqual(sub.payments, {"base": ("USD", 1200), "upgrade": ("USD", 2200)})

    def test_failed_renewal_boundary_and_late_payment_after_cancel(self):
        sub = self.sub
        sub.quote("base", "basic", "USD", day(4), day(9))
        sub.payment("paid", "base", day(4), "paid")
        sub.quote("renew", "basic", "USD", day(8), day(15))
        self.assertEqual(sub.payment("failed", "renew", day(8), "failed"), "failed")
        self.assertEqual(sub.access(day(8)), "basic")
        self.assertIsNone(sub.access(day(9)))
        sub.cancel(day(8))
        self.assertIsNone(sub.access(day(8)))
        self.assertEqual(sub.payment("late", "renew", day(9), "paid"), "stale")
        self.assertEqual(sub.payment("late", "renew", day(9), "paid"), "duplicate")
        with self.assertRaisesRegex(ValueError, "xung đột"):
            sub.payment("late", "renew", day(9), "failed")
        with self.assertRaises(ValueError):
            sub.payment("outside", "renew", day(15), "paid")
        with self.assertRaises(ValueError):
            sub.payment("bad-status", "renew", day(9), "unknown")
        with self.assertRaises(ValueError):
            sub.cancel(day(4))
        self.assertEqual(sub.payments, {"base": ("USD", 1200)})
        self.assertEqual(len(sub.notices), 3)
        self.assertIsNone(sub.access(day(10)))

    def test_repeated_cancel_keeps_first_cutoff(self):
        self.sub.quote("base", "basic", "USD", day(4), day(10))
        self.sub.payment("paid", "base", day(4), "paid")
        self.sub.cancel(day(5))
        self.sub.cancel(day(5))
        self.sub.cancel(day(7))
        self.assertEqual(self.sub.access(day(4)), "basic")
        self.assertIsNone(self.sub.access(day(5)))
        self.assertIsNone(self.sub.access(day(6)))
        with self.assertRaises(ValueError):
            self.sub.cancel(day(4))

    def test_concurrent_retry_refund_reconciliation(self):
        sub = self.sub
        sub.quote("base", "basic", "USD", day(4), day(9))
        barrier = Barrier(2)

        def pay(key):
            barrier.wait()
            return sub.payment(key, "base", day(4), "paid")

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(pay, ("notice-a", "notice-b")), ["paid", "duplicate"])
        self.assertEqual(sub.payments, {"base": ("USD", 1200)})
        self.assertEqual(sub.refund("part", "base", 450), "refunded")
        self.assertEqual(sub.refund("part", "base", 450), "duplicate")
        with self.assertRaisesRegex(ValueError, "xung đột"):
            sub.refund("part", "base", 451)
        with self.assertRaisesRegex(ValueError, "vượt"):
            sub.refund("extra", "base", 751)
        self.assertEqual(sub.refund("remainder", "base", 750), "refunded")
        self.assertEqual(sum(amount for _, _, amount in sub.refunds.values()), 1200)
        self.assertEqual(sub.access(day(5)), "basic")
