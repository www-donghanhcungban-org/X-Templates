"""Sổ thuê bao tổng hợp cho thử nghiệm sản phẩm ngoại tuyến."""

from dataclasses import dataclass
from datetime import datetime
from threading import Lock


@dataclass(frozen=True)
class Invoice:
    key: str
    plan: str
    currency: str
    amount: int
    quoted_at: datetime
    through: datetime


class Subscription:
    def __init__(self, prices, trial_start, trial_end):
        self.prices = prices
        self.trial_start = trial_start
        self.trial_end = trial_end
        self._lock = Lock()
        self.invoices = {}
        self.payments = {}
        self.refunds = {}
        self.notices = {}
        self._plan = None
        self._paid_from = trial_start
        self._through = trial_end
        self._canceled = None
        self._event_at = trial_start

    def quote(self, key, plan, currency, at, through):
        if at.tzinfo is None or through <= at:
            raise ValueError("mốc thanh toán")
        effective, amount = max(
            (since, price)
            for since, tier, unit, price in self.prices
            if tier == plan and unit == currency and since <= at
        )
        if effective.tzinfo is None or type(amount) is not int or amount < 0:
            raise ValueError("đơn vị giá")
        candidate = Invoice(key, plan, currency, amount, at, through)
        with self._lock:
            if self.invoices.setdefault(key, candidate) != candidate:
                raise ValueError("xung đột hoá đơn")
        return candidate

    def _payment(self, invoice, when, outcome):
        if when < self._event_at or (self._canceled is not None and when >= self._canceled):
            return "stale"
        if outcome == "failed":
            return "failed"
        if invoice.key in self.payments:
            return "duplicate"
        self.payments[invoice.key] = (invoice.currency, invoice.amount)
        self._plan = invoice.plan
        self._paid_from = when
        self._through = invoice.through
        return "paid"

    def payment(self, event_key, invoice_key, when, outcome):
        """Thanh toán qua mô hình sự kiện thành công hoặc thất bại."""
        if outcome not in {"paid", "failed"}:
            raise ValueError("trạng thái lạ")
        event = (invoice_key, when, outcome)
        with self._lock:
            invoice = self.invoices[invoice_key]
            if when < invoice.quoted_at or when >= invoice.through:
                raise ValueError("ngoài kỳ hoá đơn")
            if event_key in self.notices:
                if self.notices[event_key] != event:
                    raise ValueError("xung đột thông báo")
                return "duplicate"
            result = self._payment(invoice, when, outcome)
            self.notices[event_key] = event
            if result in {"paid", "failed"}:
                self._event_at = when
            return result

    def cancel(self, when):
        with self._lock:
            if when < self._event_at:
                raise ValueError("hủy trước trạng thái hiện tại")
            if self._canceled is None:
                self._canceled = when
            self._event_at = when

    def refund(self, key, invoice_key, amount):
        with self._lock:
            currency, charged = self.payments[invoice_key]
            entry = (invoice_key, currency, amount)
            if key in self.refunds:
                if self.refunds[key] != entry:
                    raise ValueError("xung đột hoàn tiền")
                return "duplicate"
            refunded = sum(value for invoice, _, value in self.refunds.values() if invoice == invoice_key)
            if type(amount) is not int or not 0 < amount <= charged - refunded:
                raise ValueError("vượt số tiền được hoàn")
            self.refunds[key] = entry
            return "refunded"

    def access(self, when):
        with self._lock:
            if self._canceled is not None and when >= self._canceled:
                return None
            if self._plan and self._paid_from <= when < self._through:
                return self._plan
            if self.trial_start <= when < self.trial_end:
                return "trial"
            return None
