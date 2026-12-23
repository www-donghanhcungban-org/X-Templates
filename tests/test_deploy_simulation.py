"""T-5415 (SPEC-deterministic-engineering §3, DE-I07, DE-I10; chủ: PLAN-l4-canary): mô phỏng canary/rollback, xác định.

Một môi trường `prod`, bốn bản (Z, A, B, C), adapter giả trong tiến trình (không subprocess, không mạng: `DevPreview.run`
được thay bằng đích giả giữ `live`/`side`/`weight` và đếm tác động), đồng hồ giả theo phút (không đọc đồng hồ thật, không
sleep), quyền production giả (bật/thu). Mỗi bước chạy transition THẬT (`xt._dev_execute` cho `deploy run`/`deploy rollback`,
`xt_deploy.canary_gate` cho `deploy canary`, `xt_deploy.canary_halt` cho `deploy halt`) trên sổ thật trong thư mục tạm, rồi so với oracle độc lập ở test này (đáp án
viết từ SPEC-l4-canary §2.3–§2.6 trên mô hình riêng, không đọc sổ thật) và kiểm bất biến giữa sổ và đích giả.
Điểm xuất phát là hai ca của receipt T-5292 (R1b, R2 — `origin_receipt` của fixture), dựng bằng đường deploy thường thật.
Kill switch (T-5257, làm ở T-5750) đã nối; trọn vòng tích hợp (T-5258, làm ở T-5751) nằm ở `CanaryFullTrialTest` của
`test_deploy_canary` và `research/2026-12-18-canary-full-trial.md`. Khoảng trống còn lại ghi ở `gaps`.
Sinh lại phần sinh của fixture: `python3 tests/test_deploy_simulation.py --write-fixture`."""

from __future__ import annotations

import contextlib
import copy
import datetime as dt
import hashlib
import io
import json
import random
import sys
import tempfile
import types
import unittest
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any, BinaryIO, Final
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_deploy as xd

FIXTURE: Final = ROOT / "tests" / "fixtures" / "simulation" / "canary_schedules.json"
T0: Final = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
HEAD: Final = "5415" * 10
ENV: Final = "prod"
ART: Final = "dist/app.tgz"
LETTERS: Final = ("Z", "A", "B", "C")
COMMANDS: Final = ("run", "gate", "rollback", "halt")
TIMEOUT: Final = 60
WALK_TRIES: Final = 8
State = dict[str, Any]


def load() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data


FIX: Final = load()
CFG: Final = FIX["config"]


class SimCrash(BaseException):
    """Tiến trình bị giết giữa chừng (sau tác động lên đích, trước khi lệnh kết thúc)."""


class OracleCrash(Exception):
    """Oracle tới đúng điểm crash của lịch."""


def iso(minute: int) -> str:
    return (T0 + dt.timedelta(minutes=minute)).isoformat()


def minute_of(text: str) -> int:
    return int((dt.datetime.fromisoformat(text) - T0).total_seconds()) // 60


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def version(letter: str) -> dict[str, Any]:
    blob = f"release {letter}\n".encode()
    digest = sha(f"{ART}\0{sha(blob)}\n".encode())
    subject = {"head": HEAD, "content": sha(f"content {letter}".encode()), "digest": digest}
    return {"blob": blob, "subject": subject, "artifacts": [{"path": ART, "sha256": sha(blob)}]}


VERSIONS: Final = {letter: version(letter) for letter in LETTERS}
BY_DIGEST: Final = {v["subject"]["digest"]: letter for letter, v in VERSIONS.items()}


def keys(st: State, canary: bool = True) -> dict[str, str]:
    """Cấu hình nhánh chính giả (dạng `_xt_keys`): adapter `sim <bước>`, khoá canary theo SPEC-l4-canary §2.1."""
    out = {"deploy_envs": "dev prod", "deploy_env_pass": "", "url_prod": "https://example.invalid/prod"}
    out |= {f"{step}_prod": f"sim {step}" for step in ("deploy", "smoke", "digest", "rollback")}
    if canary:
        out |= {
            "merge_autonomy": st["autonomy"],
            "canary_envs": ENV,
            "canary_percent": str(CFG["canary_percent"]),
            "canary_window_minutes": str(CFG["canary_window_minutes"]),
            "canary_slo_p95_ms": str(CFG["canary_slo_p95_ms"][st["retune"]]),
            "canary_slo_error_pct": CFG["canary_slo_error_pct"],
            "canary_slo_min_requests": str(CFG["canary_slo_min_requests"]),
            "canary_shift_prod": "sim shift",
            "canary_metrics_prod": "sim metrics",
        }
    return out


def initial(origin: str) -> State:
    deploys = FIX["origins"][origin]["deploys"]
    model = {"current": deploys[-1], "previous": deploys[-2] if len(deploys) > 1 else None, "unknown": False}
    return {
        "origin": origin,
        "clock": 0,
        "autonomy": "L4",
        "retune": 0,
        "revoked": False,
        "metrics": "good",
        "faults": {},
        "calls": [],
        "candidate": "B",
        "blocked": False,
        "ledger": copy.deepcopy(FIX["origins"][origin].get("ledger", {"schema": 1, "envs": {}, "events": []})),
        "world": {"live": deploys[-1], "side": None, "weight": 0, "effects": {}, "orphan": 0},
        "model": {**model, "canary": None, "blocked": False},
    }


# --------------------------------------------------------------------------------------------- đích giả


class Adapter:
    """Đích giả theo giao ước adapter (SPEC-factory-deploy §2.3, SPEC-l4-canary §2.3 bước 6 — D-749): ở đường canary
    `deploy` cài bản mới cạnh bản cũ với 0% (`side`), `shift` đặt phần lưu lượng (100 = bản mới phục vụ trọn), `rollback`
    đưa bản quay về lên phục vụ và — chỉ khi có `XT_DEPLOY_MODE=canary` — đưa phần bản mới về 0. Lỗi một lần theo
    `faults`: `fail` (không tác động, exit 1), `lost` (tác động rồi exit 124: mất xác nhận), `crash` (tác động rồi chết)."""

    def __init__(self, st: State) -> None:
        self.st, self.world = st, st["world"]

    def run(self, argv: list[str], env: dict[str, str], sink: BinaryIO) -> int:
        step = argv[-1].split()[1]
        mode, percent = env.get("XT_DEPLOY_MODE", "-"), env.get("XT_CANARY_PERCENT", "-")
        self.st["calls"].append(f"{step} {mode} {percent}")
        kind = self.st["faults"].pop(step, None)
        if kind == "fail":
            return 1
        out, rc = getattr(self, f"_{step}")(env, mode == "canary", percent)
        sink.write(out)
        if kind == "crash":
            raise SimCrash(step)
        return 124 if kind == "lost" else int(rc)

    def _effect(self, name: str) -> None:
        self.world["effects"][name] = self.world["effects"].get(name, 0) + 1

    def _deploy(self, env: dict[str, str], canary: bool, percent: str) -> tuple[bytes, int]:
        letter = BY_DIGEST[env["XT_DEPLOY_DIGEST"]]
        self.world.update(side=letter, weight=0) if canary else self.world.update(live=letter)
        self._effect("install")
        return b"", 0

    def _shift(self, env: dict[str, str], canary: bool, percent: str) -> tuple[bytes, int]:
        share, w = int(percent), self.world
        if w["side"] is None:  # không có bản mới để chuyển lưu lượng: tác động lặp (vd thăng cấp hai lần)
            w["orphan"] += 1
            return b"", 1
        self._effect(f"shift:{share}")
        w.update(live=w["side"], side=None, weight=0) if share == 100 else w.update(weight=share)
        return b"", 0

    def _rollback(self, env: dict[str, str], canary: bool, percent: str) -> tuple[bytes, int]:
        self.world["live"] = BY_DIGEST[env["XT_DEPLOY_PREVIOUS"]]
        if canary:
            self.world["weight"] = 0
        self._effect("rollback")
        return b"", 0

    def _smoke(self, env: dict[str, str], canary: bool, percent: str) -> tuple[bytes, int]:
        return b"", 0

    def _digest(self, env: dict[str, str], canary: bool, percent: str) -> tuple[bytes, int]:
        w = self.world
        letter = (w["side"] or w["live"]) if canary else w["live"]
        return (VERSIONS[letter]["subject"]["digest"] + "\n").encode(), 0

    def _metrics(self, env: dict[str, str], canary: bool, percent: str) -> tuple[bytes, int]:
        mode, clock = self.st["metrics"], self.st["clock"]
        if FIX["metrics"][mode] is None:
            return b"", 1
        digest = VERSIONS[self.world["live"]]["subject"]["digest"] if mode == "digest" else env["XT_DEPLOY_DIGEST"]
        window = {"from": iso(clock - CFG["canary_window_minutes"]), "to": iso(clock)}
        return json.dumps({"digest": digest, **FIX["metrics"][mode], "window": window}).encode(), 0


def clock_module(minute: int) -> types.SimpleNamespace:
    """`datetime` giả cho `xt_deploy`: `now()` là giờ mô phỏng."""

    class SimDatetime(dt.datetime):
        @classmethod
        def now(cls, tz: dt.tzinfo | None = None) -> SimDatetime:
            return cls.fromisoformat(iso(minute))

    return types.SimpleNamespace(datetime=SimDatetime, timezone=dt.timezone, timedelta=dt.timedelta)


# ----------------------------------------------------------------------------------- transition thật


def gate_label(outcome: dict[str, Any]) -> str:
    if outcome["decision"] in ("wait", "hold"):
        return str(outcome["decision"])
    state = str(outcome["state"])
    return f"{state}:{outcome['reason']}" if state == "rolled_back" else state


class Harness:
    """Thư mục tạm cho sổ thật (`docs/ops/DEPLOYS.json`), artifact đã lưu của bốn bản và checkout adapter giả."""

    def __init__(self, root: Path) -> None:
        self.base, self.state, self.checkout = root / "base", root / "state", root / "checkout"
        (self.base / "docs" / "ops").mkdir(parents=True)
        self.checkout.mkdir()
        for v in VERSIONS.values():
            saved = xd.artifact_root(self.state, v["subject"]["digest"]) / ART
            saved.parent.mkdir(parents=True)
            saved.write_bytes(v["blob"])

    @property
    def ledger_path(self) -> Path:
        return self.base / xt.DEPLOY_LEDGER

    def patches(self, st: State) -> list[tuple[Any, str, Any]]:
        adapter = Adapter(st)

        def authorized(*_args: Any) -> str:
            if st["revoked"]:
                raise xt.DeployError("thiếu grant deploy env=prod (mô phỏng)")
            return HEAD

        def mutation_gate(driver: Any, _ledger: Any, mark_unknown: Callable[[], None]) -> Callable[[str], None]:
            def verify(_action: str) -> None:
                if st["revoked"]:
                    raise xt.DeployError("grant bị thu (mô phỏng)")
                if not driver.touched:
                    mark_unknown()

            return verify

        def update_state(_base: Any, fn: Callable[[State], State], retries: int = 3) -> State:
            new = fn({})
            st["blocked"] = bool(new.get("blocked"))
            return new

        v = VERSIONS[st["candidate"]]
        return [
            (xt.DevPreview, "run", lambda _driver, argv, env, sink: adapter.run(argv, env, sink)),
            (xt, "_deploy_authorized_head", authorized),
            (xt, "_deploy_mutation_gate", mutation_gate),
            (xt, "_dev_candidate", lambda *_a, **_k: (dict(v["subject"]), copy.deepcopy(v["artifacts"]))),
            (xt, "now_iso", lambda: iso(st["clock"])),
            (xt, "update_state", update_state),
            (xt, "guard_blocks", lambda cmds, *_a, **_k: [""] * len(cmds)),
            (xd, "approve_candidate", lambda *_a: None),
            (xd, "clean_adapter_checkout", lambda *_a: self.checkout),
            (
                xd,
                "_halt_source",
                lambda *_a: HEAD,
            ),  # kill switch: không grant, không remote (§2.5) — thu quyền không chặn
            (xt, "agent_session", lambda: False),
            (xd, "datetime", clock_module(st["clock"])),
        ]

    @contextlib.contextmanager
    def patched(self, st: State) -> Iterator[None]:
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "false"}))
            for target, name, value in self.patches(st):
                stack.enter_context(mock.patch.object(target, name, value))
            yield

    def command(self, st: State, kind: str, config: dict[str, str]) -> str:
        """Một lệnh thật trên sổ của `st`; sổ sau lệnh (kể cả khi crash) đọc lại từ đĩa."""
        self.ledger_path.write_text(json.dumps(st["ledger"], ensure_ascii=False), encoding="utf-8")
        with self.patched(st):
            try:
                label = self._execute(kind, config)
            except (xt.DeployError, OSError, ValueError):
                label = "refused"
            except SimCrash:
                label = "crash"
        st["ledger"] = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        return label

    def _execute(self, kind: str, config: dict[str, str]) -> str:
        if kind == "gate":
            return gate_label(xd.canary_gate(xt, self.base, self.state, TIMEOUT, ENV, config))
        if kind == "halt":
            run = {"base": self.base, "state": self.state, "timeout": TIMEOUT, "env": ENV}
            return str(xd.canary_halt(xt, run, config)[1]["state"])
        receipt, _ = xt._dev_execute(self.base, self.state, TIMEOUT, kind == "rollback", ENV, config)
        return {"deployed": "canary"}.get(receipt["result"], receipt["result"])

    def origin_ledger(self, origin: str) -> dict[str, Any]:
        """Dựng sổ xuất phát bằng đường deploy thường thật (chưa khai canary), như hai ca của receipt T-5292."""
        st = initial(origin)
        st["ledger"] = {"schema": 1, "envs": {}, "events": []}
        for letter in FIX["origins"][origin]["deploys"]:
            st["candidate"] = letter
            if self.command(st, "run", keys(st, canary=False)) != "canary":
                raise AssertionError(f"không dựng được {origin}")
        return dict(st["ledger"])


# ------------------------------------------------------------------------------------------------- oracle


def candidate_for(current: str | None) -> str:
    return "C" if current == "B" else "B"


class Oracle:
    """Đáp án của một lệnh theo SPEC-l4-canary §2.3–§2.6 (và SPEC-factory-deploy §2.3 bước 6) trên mô hình riêng
    `st["model"]`: nhãn kết quả, chuỗi lệnh adapter mong đợi và trạng thái sổ sau lệnh. Không đọc sổ thật."""

    def __init__(self, st: State) -> None:
        self.st, self.m = st, st["model"]
        self.faults = dict(st["faults"])
        self.calls: list[str] = []

    def do(self, kind: str) -> str:
        try:
            return str(getattr(self, f"o_{kind}")())
        except OracleCrash:
            return "crash"

    def take(self, step: str, call: str) -> str | None:
        self.calls.append(call)
        kind = self.faults.pop(step, None)
        if kind == "crash":
            raise OracleCrash(step)
        return kind

    def running(self) -> bool:
        return self.m["canary"] is not None and self.m["canary"]["state"] == "canary"

    def mark(self, target: str | None) -> None:
        """Trước tác động đầu tiên: sổ ghi bản đang phục vụ là chưa rõ, `previous` = bản dự phòng."""
        self.m.update(current=None, previous=target, unknown=True)

    def failed(self) -> str:
        self.m["blocked"] = True  # lùi hỏng: bế tắc thật, `loop block` (SPEC-l4-canary §8)
        return "rollback_failed"

    def confirm_plain(self) -> bool:
        """Sau `rollback_E` exit 0: smoke/digest không kèm biến canary, kiểm bản phục vụ trọn (AUD-HAR-809)."""
        if self.take("smoke", "smoke - -") == "fail":
            return False
        self.calls.append("digest - -")
        return True

    def restore(self, mode: str, percent: object) -> bool:
        if self.take("rollback", f"rollback {mode} {percent}") == "fail":
            return False
        return self.confirm_plain()

    def record(self, state: str, subject: str, reason: str | None) -> dict[str, Any]:
        now = self.st["clock"]
        return {
            "state": state,
            "subject": subject,
            "percent": CFG["canary_percent"],
            "served": False,
            "reason": reason,
            "started": now,
            "decided": None if state == "canary" else now,
            "p95": CFG["canary_slo_p95_ms"][self.st["retune"]],
        }

    # `deploy run` (§2.3)
    def o_run(self) -> str:
        m = self.m
        # S-810 cả sau `halt_failed` (D-898)
        halt_failed = m["canary"] is not None and m["canary"]["state"] == "halt_failed"
        if self.st["revoked"] or self.running() or halt_failed or self.st["autonomy"] != "L4" or m["current"] is None:
            return "refused"
        target, before, percent = m["current"], m["previous"], CFG["canary_percent"]
        self.mark(target)
        if not self.install(percent):
            return self.settle(self.restore("canary", percent), target, before, None, "rolled_back")
        m["canary"] = self.record("canary", self.st["candidate"], None)  # ý định ghi trước shift (AUD-HAR-1019)
        if self.take("shift", f"shift - {percent}") is None:
            return self.settle(True, target, before, self.record("canary", self.st["candidate"], None), "canary")
        ok = self.restore("canary", percent)
        return self.settle(ok, target, before, self.record("rolled_back", self.st["candidate"], "shift_failed"))

    def install(self, percent: int) -> bool:
        if self.take("deploy", f"deploy canary {percent}") == "fail":
            return False
        if self.take("smoke", f"smoke canary {percent}") == "fail":
            return False
        self.calls.append(f"digest canary {percent}")
        return True

    def settle(
        self, ok: bool, target: str, before: str | None, record: dict[str, Any] | None, label: str = "rolled_back"
    ) -> str:
        if not ok:
            return self.failed()
        self.m.update(current=target, previous=before, unknown=False)
        if record is not None:
            self.m["canary"] = record
        return label

    # `deploy canary` (§2.4)
    def o_gate(self) -> str:
        m, c = self.m, self.m["canary"]
        if not self.running() or m["current"] is None:
            return "refused"
        elapsed, window = self.st["clock"] - c["started"], CFG["canary_window_minutes"]
        if elapsed < window:
            return "wait"
        if self.st["revoked"]:
            return "refused"
        reason = self.verdict(c, elapsed, window)
        if reason is None and self.st["autonomy"] != "L4":
            return "hold"
        old, before = m["current"], m["previous"]
        self.mark(old)
        if reason is None:
            reason, ok = self.promote(c)
        else:
            ok = self.restore("canary", c["percent"])
        return self.decide(c, old, before, reason) if ok else self.failed()

    def verdict(self, c: dict[str, Any], elapsed: int, window: int) -> str | None:
        """Theo thứ tự §2.4: quá hạn → ngưỡng đổi → số đo không đọc được/thiếu mẫu → p95 → tỉ lệ lỗi."""
        if elapsed > 2 * window:
            return "expired"
        if CFG["canary_slo_p95_ms"][self.st["retune"]] != c["p95"]:
            return "unknown_metrics"
        self.calls.append("metrics - -")
        data = FIX["metrics"][self.st["metrics"]]
        if data is None or set(data) != {"requests", "errors", "p95_ms"} or self.st["metrics"] == "digest":
            return "unknown_metrics"
        if data["requests"] < CFG["canary_slo_min_requests"]:
            return "unknown_metrics"
        if data["p95_ms"] > c["p95"]:
            return "slo_p95"
        return "slo_error" if 100 * data["errors"] / data["requests"] > float(CFG["canary_slo_error_pct"]) else None

    def promote(self, c: dict[str, Any]) -> tuple[str | None, bool]:
        if self.take("shift", "shift - 100") is not None:
            return "shift_failed", self.restore("canary", c["percent"])
        c["served"] = True  # §2.6: `served_percent` ghi ngay sau shift 100% đạt, trước smoke
        if self.take("smoke", "smoke canary 100") == "fail":
            return "smoke_failed", self.restore("canary", 100)
        self.calls.append("digest canary 100")
        return None, True

    def decide(self, c: dict[str, Any], old: str, before: str | None, reason: str | None) -> str:
        now, m = self.st["clock"], self.m
        if reason is None:
            m.update(current=c["subject"], previous=old, unknown=False)
            m["canary"] = {**c, "state": "promoted", "percent": 100, "decided": now, "reason": None, "served": False}
            return "promoted"
        m.update(current=old, previous=before, unknown=False)
        m["canary"] = {**c, "state": "rolled_back", "decided": now, "reason": reason, "served": False}
        return f"rolled_back:{reason}"

    # `deploy rollback` (§2.6, S-818)
    def o_rollback(self) -> str:
        m = self.m
        if self.st["revoked"]:
            return "refused"
        canary = m["canary"] is not None and m["canary"]["state"] in ("canary", "halt_failed")  # `CANARY_OPEN`
        if canary:
            c = m["canary"]
            target, after = m["current"] or m["previous"], m["previous"] if m["current"] else None
            mode, percent = "canary", 100 if c["served"] else c["percent"]
        else:
            target, after, mode, percent = m["previous"], m["current"], "-", "-"
        if target is None:
            return "refused"
        self.mark(target)
        if not self.restore(mode, percent):
            return self.failed()
        m.update(current=target, previous=after, unknown=False)
        if canary:
            m["canary"] = {
                **c,
                "state": "rolled_back",
                "reason": "manual",
                "decided": self.st["clock"],
                "served": False,
            }
        return "rolled_back"

    # `deploy halt` (§2.5, S-811/S-812): không cần quyền; chỉ khi đang canary; lùi như rollback khi đang canary
    def o_halt(self) -> str:
        m = self.m
        if not self.running():
            return "refused"
        c = m["canary"]
        target, after = m["current"] or m["previous"], m["previous"] if m["current"] else None
        if target is None:
            return "refused"
        self.mark(target)
        ok = self.restore("canary", 100 if c["served"] else c["percent"])
        if ok:
            m.update(current=target, previous=after, unknown=False)
        else:
            m["blocked"] = True  # `halt_failed`: bế tắc thật như lùi hỏng
        state = "halted" if ok else "halt_failed"
        served = c["served"] and not ok  # halt hỏng: phần đang phục vụ giữ nguyên cho lần lùi sau
        m["canary"] = {**c, "state": state, "reason": None, "decided": self.st["clock"], "served": served}
        return state


# --------------------------------------------------------------------------------------------- mô phỏng


def letter_of(receipt: dict[str, Any] | None) -> str | None:
    return None if receipt is None else BY_DIGEST[receipt["subject"]["digest"]]


def canary_view(c: dict[str, Any] | None) -> dict[str, Any] | None:
    if not c:
        return None
    return {
        "state": c["state"],
        "subject": BY_DIGEST[c["subject"]["digest"]],
        "percent": c["percent"],
        "served": c.get("served_percent") == 100,
        "reason": c["reason"],
        "started": minute_of(c["started"]),
        "decided": None if c["decided"] is None else minute_of(c["decided"]),
        "p95": c["thresholds"]["p95_ms"],
    }


def project(st: State) -> dict[str, Any]:
    """Sổ thật chiếu về dạng của mô hình oracle."""
    slot = st["ledger"]["envs"].get(ENV) or {}
    return {
        "current": letter_of(slot.get("current")),
        "previous": letter_of(slot.get("previous")),
        "unknown": slot.get("unknown", False),
        "canary": canary_view(slot.get("canary")),
        "blocked": st["blocked"],
    }


def traffic(view: dict[str, Any], world: dict[str, Any]) -> list[str]:
    """Sổ đã rõ thì đích phải khớp: bản phục vụ = `current`; bản mới nhận lưu lượng đúng khi và chỉ khi canary đang chạy."""
    if view["unknown"] or view["current"] is None:
        return []
    out = [] if world["live"] == view["current"] else ["serving_mismatch"]
    c = view["canary"]
    running = c is not None and c["state"] == "canary"
    expected = (c["subject"], c["percent"]) if running else None
    actual = (world["side"], world["weight"]) if world["weight"] else None
    if actual != expected:
        out.append("canary_share_mismatch" if running else "traffic_leak")
    return out


def violations(st: State, label: str) -> list[str]:
    """Bất biến DE-I07/DE-I10 sau mỗi bước."""
    view = project(st)
    out = traffic(view, st["world"])
    if label in ("rollback_failed", "halt_failed") and not (st["blocked"] and view["unknown"]):
        out.append("silent_rollback_failure")  # lùi hỏng phải hiện: sổ chưa rõ + blocked
    evidence = "metrics - -" in st["calls"] and st["metrics"] == "good" and st["autonomy"] == "L4"
    if label == "promoted" and not evidence:
        out.append("promote_without_evidence")
    if st["world"]["orphan"]:
        out.append("repeated_effect")
    return out


def _tick(st: State, _arg: str) -> str:
    st["clock"] += FIX["tick_minutes"]
    return str(st["clock"])


def _arm(kind: str) -> Callable[[State, str], str]:
    """Lỗi một lần cho lần gọi kế của bước `arg` ở adapter giả."""

    def arm(st: State, arg: str) -> str:
        st["faults"][arg] = kind
        return "armed"

    return arm


def _metrics(st: State, arg: str) -> str:
    st["metrics"] = arg
    return arg


def _revoke(st: State, _arg: str) -> str:
    st["revoked"] = not st["revoked"]
    return "revoked" if st["revoked"] else "granted"


def _autonomy(st: State, _arg: str) -> str:
    st["autonomy"] = "L3" if st["autonomy"] == "L4" else "L4"
    return str(st["autonomy"])


def _retune(st: State, _arg: str) -> str:
    """Nhánh chính đổi `canary_slo_p95_ms` (S-807)."""
    st["retune"] = 1 - st["retune"]
    return str(CFG["canary_slo_p95_ms"][st["retune"]])


SETTERS: Final[dict[str, Callable[[State, str], str]]] = {
    "tick": _tick,
    "fail": _arm("fail"),
    "lost": _arm("lost"),
    "crash": _arm("crash"),
    "metrics": _metrics,
    "revoke": _revoke,
    "autonomy": _autonomy,
    "retune": _retune,
}


class Sim:
    """Một lịch sự kiện; state chỉ gồm kiểu JSON (chụp/khôi phục được giữa chừng)."""

    def __init__(self, harness: Harness, origin: str, st: State | None = None) -> None:
        self.h = harness
        self.st = st if st is not None else initial(origin)
        self.trace: list[str] = []
        self.divergences: list[dict[str, Any]] = []
        self.violations: list[str] = []

    def clone(self) -> Sim:
        return Sim(self.h, self.st["origin"], copy.deepcopy(self.st))

    def run(self, events: Iterable[str]) -> Sim:
        for event in events:
            self.step(event)
        return self

    def step(self, event: str) -> str:
        kind, _, arg = event.partition(":")
        out = self._command(kind) if kind in COMMANDS else SETTERS[kind](self.st, arg)
        self.trace.append(f"{event}={out}")
        return out

    def _command(self, kind: str) -> str:
        st = self.st
        st["calls"] = []
        st["candidate"] = candidate_for(project(st)["current"])
        oracle = Oracle(st)
        expected = oracle.do(kind)
        real = self.h.command(st, kind, keys(st))
        self._compare(kind, "label", real, expected)
        self._compare(kind, "calls", st["calls"], oracle.calls)
        self._compare(kind, "ledger", project(st), st["model"])
        self.violations += [f"{v}@{kind}" for v in violations(st, real)]
        return real

    def _compare(self, event: str, what: str, real: object, oracle: object) -> None:
        if real != oracle:
            self.divergences.append({"event": event, "what": what, "real": real, "oracle": oracle})


# ------------------------------------------------------------------------------------------------- khám phá


def label(entry: str) -> str:
    event, _, out = entry.partition("=")
    kind = event.split(":")[0]
    return f"{kind}={out}" if kind in COMMANDS else kind


class Tally:
    def __init__(self) -> None:
        self.labels: Counter[str] = Counter()
        self.effects: Counter[str] = Counter()
        self.divergences: list[dict[str, Any]] = []
        self.violations: Counter[str] = Counter()
        self.steps = 0

    def add(self, sim: Sim, before: dict[str, int]) -> None:
        self.steps += 1
        self.labels[label(sim.trace[-1])] += 1
        self.effects.update({k: v - before.get(k, 0) for k, v in sim.st["world"]["effects"].items()})
        self.divergences += sim.divergences
        self.violations.update(v.split("@")[0] for v in sim.violations)

    def doc(self) -> dict[str, Any]:
        return {
            "steps": self.steps,
            "labels": dict(sorted(self.labels.items())),
            "effects": dict(sorted((k, v) for k, v in self.effects.items() if v)),
            "violations": dict(sorted(self.violations.items())),
        }


def explore(root: Sim, alphabet: list[str], depth: int, tally: Tally) -> None:
    """Liệt kê mọi lịch độ dài ≤ `depth`; bản sao mỗi bước nên `divergences`/`violations` chỉ của bước đó."""
    for event in alphabet:
        nxt = root.clone()
        before = dict(nxt.st["world"]["effects"])
        nxt.step(event)
        tally.add(nxt, before)
        if depth > 1:
            explore(nxt, alphabet, depth - 1, tally)


def run_exhaustive(harness: Harness) -> Tally:
    spec = FIX["exhaustive"]
    tally = Tally()
    explore(Sim(harness, spec["origin"]), spec["alphabet"], spec["depth"], tally)
    return tally


def run_random(harness: Harness) -> Tally:
    spec = FIX["random"]
    rng = random.Random(FIX["seed"])
    alphabet, weights = list(spec["weights"]), list(spec["weights"].values())
    origins = sorted(FIX["origins"])
    tally = Tally()
    for _ in range(spec["schedules"]):
        sim = Sim(harness, rng.choice(origins))
        for event in rng.choices(alphabet, weights, k=spec["length"]):
            sim = sim.clone()
            before = dict(sim.st["world"]["effects"])
            sim.step(event)
            tally.add(sim, before)
    return tally


def counts(harness: Harness) -> dict[str, Any]:
    return {"exhaustive": run_exhaustive(harness).doc(), "random": run_random(harness).doc()}


def write_fixture() -> None:
    doc = load()
    with tempfile.TemporaryDirectory() as tmp:
        harness = Harness(Path(tmp).resolve())
        for origin in doc["origins"]:
            doc["origins"][origin]["ledger"] = harness.origin_ledger(origin)
        FIX["origins"] = doc["origins"]
        doc["counts"] = counts(harness)
    FIXTURE.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------------------------------- mutant

REAL: Final = {name: getattr(xd, name) for name in ("canary_config", "_canary_shift", "_checked_metrics", "_outcome")}
REAL_VERDICT: Final = xd._verdict


def _plan_to_previous(core: Any, env: str, ledger: Any, slot: Any) -> Any:
    """Trước T-5292 (AUD-HAR-800): rollback khi đang canary lùi về `previous`."""
    current, previous = slot["current"], slot["previous"]
    if previous is None:
        raise core.DeployError(f"chưa có bản {env} trước để quay lui")
    source = current or previous
    return source["subject"], source["artifacts"], previous, current


def _metrics_without_min(core: Any, data: Any, canary: Any, now: Any) -> Any:
    loose = {**canary, "thresholds": {**canary["thresholds"], "min_requests": 1}}
    return REAL["_checked_metrics"](core, data, loose, now)


def _shift_ignores_exit(core: Any, driver: Any, config: Any) -> Any:
    rc = REAL["_canary_shift"](core, driver, config)
    return rc if rc is None else 0


def _second_canary(core: Any, env: str, config: Any, slot: Any) -> Any:
    return REAL["canary_config"](core, env, config, {**slot, "canary": None})


def _outcome_hides_failure(env: str, decision: str, state: str, *rest: Any) -> Any:
    return REAL["_outcome"](env, decision, "rolled_back" if state == "rollback_failed" else state, *rest)


def _never_expires(core: Any, driver: Any, canary: Any, config: Any, elapsed: float) -> Any:
    return REAL_VERDICT(core, driver, canary, config, min(elapsed, 2 * canary["window_minutes"]))


MUTANTS: Final[dict[str, tuple[str, Any]]] = {
    "rollback_plan_to_previous": ("rollback_plan", _plan_to_previous),
    "metrics_ignore_min_requests": ("_checked_metrics", _metrics_without_min),
    "rollback_failed_not_blocked": ("_block", lambda *_a: None),
    "manual_rollback_keeps_canary_open": ("rollback_events", lambda core, env, slot, receipt: [receipt]),
    "shift_exit_code_ignored": ("_canary_shift", _shift_ignores_exit),
    "promotion_share_not_recorded": ("_served_marker", lambda *_a: lambda: None),
    "second_canary_allowed": ("canary_config", _second_canary),
    "gate_reports_failed_rollback_as_rolled_back": ("_outcome", _outcome_hides_failure),
    "expiry_ignored": ("_verdict", _never_expires),
}


# --------------------------------------------------------------------------------------------------- test


class SimTestBase(unittest.TestCase):
    harness: Harness

    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.harness = Harness(Path(tmp.name).resolve())

    def scenario(self, sc: dict[str, Any]) -> Sim:
        return Sim(self.harness, sc["origin"]).run(sc["events"])


class FixtureTest(SimTestBase):
    def test_fixture_shape(self) -> None:
        self.assertEqual(FIX["invariants"], ["DE-I07", "DE-I10"])
        self.assertGreaterEqual(len(FIX["scenarios"]), 15)
        alphabet = set(FIX["random"]["weights"])
        self.assertLessEqual(set(FIX["exhaustive"]["alphabet"]), alphabet)
        for sc in FIX["scenarios"]:
            with self.subTest(scenario=sc["name"]):
                self.assertEqual(len(sc["events"]), len(sc["trace"]))
                self.assertLessEqual(set(sc["events"]), alphabet)

    def test_origin_receipt_is_t5292_evidence(self) -> None:
        """Receipt gốc của T-5292 (bằng chứng `loop record`): lệnh khớp băm, exit 0, phạm vi gồm `xt_deploy.py`, Gate
        chứa chính bộ test canary mà Gate của T-5415 chạy lại; hai ca của nó là hai điểm xuất phát của mô phỏng."""
        origin = FIX["origin_receipt"]
        self.assertEqual(origin["task"], "T-5292")
        self.assertEqual(hashlib.sha256(origin["cmd"].encode()).hexdigest(), origin["cmd_sha256"])
        self.assertEqual(origin["exit_code"], 0)
        self.assertIn("tests.test_deploy_canary", origin["cmd"].split())
        self.assertIn("scripts/xt_deploy.py", origin["scope"])
        self.assertEqual(sorted(origin["cases"]), sorted(FIX["origins"]))

    def test_origin_ledgers_rebuild_from_real_deploy_path(self) -> None:
        for origin, spec in FIX["origins"].items():
            with self.subTest(origin=origin):
                rebuilt = self.harness.origin_ledger(origin)
                self.assertEqual(rebuilt, spec["ledger"])
                self.assertEqual(xt._validate_deploy_ledger(copy.deepcopy(rebuilt)), spec["ledger"])
                slot = spec["ledger"]["envs"][ENV]
                deploys = spec["deploys"]
                self.assertEqual(letter_of(slot["current"]), deploys[-1])
                self.assertEqual(letter_of(slot["previous"]), deploys[-2] if len(deploys) > 1 else None)
                self.assertNotIn("canary", slot)


class ScenarioReplayTest(SimTestBase):
    def test_scenarios_replay_exact_trace_against_oracle(self) -> None:
        for sc in FIX["scenarios"]:
            with self.subTest(scenario=sc["name"]):
                sim = self.scenario(sc)
                self.assertEqual([t.partition("=")[2] for t in sim.trace], sc["trace"])
                self.assertEqual(sim.divergences, [])
                self.assertEqual(sim.violations, sc.get("violations", []))
                if "effects" in sc:
                    self.assertEqual(sim.st["world"]["effects"], sc["effects"])

    def test_retry_after_lost_ack_applies_each_effect_once(self) -> None:
        """DE-I07: shift mất xác nhận → quay lui; retry vào canary đúng một lần; thăng cấp đúng một lần; gọi cổng lần
        hai bị từ chối, không chạm đích."""
        sc = next(s for s in FIX["scenarios"] if s["name"] == "retry_after_lost_ack")
        sim = self.scenario(sc)
        world = sim.st["world"]
        self.assertEqual((world["live"], world["side"], world["weight"], world["orphan"]), ("B", None, 0, 0))
        self.assertEqual(sim.st["calls"], [])  # lần gọi cuối: không lệnh adapter nào
        events = [e for e in sim.st["ledger"]["events"] if e.get("kind") == "canary"]
        self.assertEqual([e["state"] for e in events], ["rolled_back", "canary", "promoted"])

    def test_rollback_failure_is_visible_not_silent(self) -> None:
        """DE-I10: lùi hỏng ở cổng → `rollback_failed` ở đầu ra, sổ chưa rõ, blocked, canary vẫn mở; chưa thăng cấp."""
        sc = next(s for s in FIX["scenarios"] if s["name"] == "rollback_failed_visible")
        sim = Sim(self.harness, sc["origin"]).run(sc["events"][:5])
        self.assertEqual(sim.trace[-1], "gate=rollback_failed")
        view = project(sim.st)
        self.assertEqual((view["current"], view["previous"], view["unknown"], view["blocked"]), (None, "A", True, True))
        self.assertEqual(view["canary"]["state"], "canary")
        self.assertEqual(sim.st["ledger"]["events"][-1]["result"], "rollback_failed")

    def test_replay_uses_no_real_clock_or_random(self) -> None:
        """`xt` đọc giờ qua `_dt.datetime.now` (`now_iso`); `xt_deploy` qua `datetime.datetime.now` (đã thay bằng giờ mô
        phỏng). Thay đồng hồ của `xt` bằng bản ném lỗi: lần đọc giờ thật nào cũng làm lịch vỡ."""
        boom = AssertionError("mô phỏng không được đọc đồng hồ thật hay sinh ngẫu nhiên")

        class NoClock(dt.datetime):
            @classmethod
            def now(cls, tz: dt.tzinfo | None = None) -> NoClock:
                raise boom

        clock = types.SimpleNamespace(**{k: getattr(dt, k) for k in dir(dt) if not k.startswith("_")})
        clock.datetime = NoClock
        first = [self.scenario(sc).trace for sc in FIX["scenarios"]]
        with mock.patch.object(random, "Random", side_effect=boom), mock.patch.object(xt, "_dt", clock):
            again = [self.scenario(sc).trace for sc in FIX["scenarios"]]
        self.assertEqual(first, again)

    def test_simulator_crash_resumes_from_snapshot(self) -> None:
        for sc in FIX["scenarios"][:6]:
            full = self.scenario(sc).trace
            for cut in range(len(sc["events"]) + 1):
                with self.subTest(scenario=sc["name"], cut=cut):
                    head = Sim(self.harness, sc["origin"]).run(sc["events"][:cut])
                    snap = json.loads(json.dumps(head.st))
                    tail = Sim(self.harness, sc["origin"], snap).run(sc["events"][cut:])
                    self.assertEqual(head.trace + tail.trace, full)
                    self.assertEqual(tail.divergences, [])


class DisplayTest(SimTestBase):
    """`rollback_failed` hiện ở CLI: exit 1 và dòng kết quả thật, không phải "rolled_back" hay dòng canary."""

    def cli(self, st: State, func: Callable[..., int], args: types.SimpleNamespace) -> tuple[int, str]:
        self.harness.ledger_path.write_text(json.dumps(st["ledger"], ensure_ascii=False), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with (
            self.harness.patched(st),
            mock.patch.object(xt, "project_dir", lambda: self.harness.base),
            mock.patch.object(xt, "loop_root", lambda base: base),
            mock.patch.object(xt, "_xt_keys", lambda _base: keys(st)),
            mock.patch.object(xt, "_dev_preflight", lambda *_a: TIMEOUT),
            mock.patch.object(xt, "_dev_lock", lambda *_a: contextlib.nullcontext(self.harness.state)),
            mock.patch.object(xt, "_slices", lambda: types.SimpleNamespace(on_deploy=lambda *_a: None)),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = func(args)
        return code, out.getvalue() + err.getvalue()

    def armed(self, events: list[str]) -> State:
        st = Sim(self.harness, "r1b").run(events).st
        st["faults"]["rollback"] = "fail"
        return st

    def test_gate_rollback_failure_exits_1_and_prints_it(self) -> None:
        st = self.armed(["run", "tick", "metrics:slow"])
        code, text = self.cli(st, lambda a: xd.cmd_canary(xt, a), types.SimpleNamespace(env=ENV, json=False))
        self.assertEqual(code, 1, text)
        self.assertIn(f"{ENV}: rollback_failed (slo_p95) — {xt.DEPLOY_LEDGER}", text)
        self.assertNotIn("rolled_back", text)
        self.assertTrue(st["blocked"])

    def test_manual_rollback_failure_exits_1_and_prints_it(self) -> None:
        st = self.armed(["run"])
        args = types.SimpleNamespace(env=ENV, json=False, deploy_cmd="rollback")
        code, text = self.cli(st, xt.cmd_deploy_dev, args)
        self.assertEqual(code, 1, text)
        self.assertIn(f"{ENV}: rollback_failed — ", text)
        self.assertNotIn("chưa thăng cấp", text)

    def test_halt_failure_exits_1_and_prints_it(self) -> None:
        # S-812 qua CLI: `rollback_prod` exit 1 → `halt_failed`, exit 1, blocked; quyền đã thu không đổi kết quả.
        st = self.armed(["run", "revoke"])
        code, text = self.cli(st, lambda a: xd.cmd_halt(xt, a), types.SimpleNamespace(env=ENV))
        self.assertEqual(code, 1, text)
        self.assertIn(f"{ENV}: halt_failed (by human) — chưa xác nhận được bản đang phục vụ", text)
        self.assertTrue(st["blocked"])


class ExplorationTest(SimTestBase):
    def assert_known(self, tally: Tally) -> None:
        self.assertEqual(tally.divergences[:3], [])
        self.assertEqual(tally.violations, {})  # G4 (`traffic_leak`) đóng ở T-5790

    def test_exhaustive_schedules_match_oracle(self) -> None:
        tally = run_exhaustive(self.harness)
        self.assert_known(tally)
        self.assertEqual(tally.doc(), FIX["counts"]["exhaustive"])

    def test_seeded_random_schedules_match_oracle_and_reach_every_outcome(self) -> None:
        tally = run_random(self.harness)
        self.assert_known(tally)
        self.assertEqual(tally.doc(), FIX["counts"]["random"])
        need = {
            "gate=promoted",
            "gate=wait",
            "gate=hold",
            "gate=rollback_failed",
            "gate=crash",
            "gate=rolled_back:expired",
            "gate=rolled_back:slo_p95",
            "gate=rolled_back:slo_error",
            "gate=rolled_back:unknown_metrics",
            "gate=rolled_back:shift_failed",
            "gate=rolled_back:smoke_failed",
            "run=canary",
            "run=rolled_back",
            "run=rollback_failed",
            "run=crash",
            "rollback=rolled_back",
            "rollback=rollback_failed",
            "rollback=refused",
            "halt=halted",
            "halt=halt_failed",
            "halt=refused",
        }
        scenarios = {label(f"{e}={t}") for sc in FIX["scenarios"] for e, t in zip(sc["events"], sc["trace"])}
        reached = set(tally.labels) | set(FIX["counts"]["exhaustive"]["labels"]) | scenarios
        self.assertLessEqual(need, reached)
        self.assertGreater(tally.labels["gate=promoted"], 0)
        self.assertGreater(tally.labels["gate=rollback_failed"], 0)


class MutantTest(SimTestBase):
    """Đổi sai một transition thật (tạm trong test, không sửa mã) → mô phỏng phải lệch oracle hoặc vỡ bất biến."""

    def caught(self) -> tuple[int, int]:
        bad = sum(len(s.divergences) for s in map(self.scenario, FIX["scenarios"]))
        tally = run_random(self.harness)
        return bad, len(tally.divergences) + sum(tally.violations.values())

    def test_every_mutant_is_caught(self) -> None:
        self.assertEqual(self.caught(), (0, 0))
        for name, (attr, impl) in MUTANTS.items():
            with self.subTest(mutant=name), mock.patch.object(xd, attr, impl):
                scenarios, random_ = self.caught()
                self.assertGreater(scenarios, 0)
                self.assertGreater(random_, 0)


class GapTest(unittest.TestCase):
    """Điều kiện tích hợp T-5257/T-5258 và khoảng trống có chủ (`gaps`). Khi chủ làm xong, test này đỏ để nối transition
    thật (halt, trọn vòng) vào mô phỏng thay vì dừng ở mức mô phỏng, rồi cập nhật fixture."""

    def test_gaps_have_owners(self) -> None:
        gaps = FIX["gaps"]
        # G1 (halt) đóng ở T-5750, G2 (trọn vòng + `autonomy`) ở T-5751, G4 (rò sau crash) ở T-5790
        self.assertEqual([g["id"] for g in gaps], ["G3", "G5"])
        self.assertEqual({g["owner"] for g in gaps}, {"PLAN-l4-canary"})

    def test_integration_tasks_are_closed(self) -> None:
        """T-5257 và T-5258 đã xong ở PLAN nên `integration` rỗng; G3 và G5 vẫn có chủ (`test_gaps_have_owners`)."""
        plan = (ROOT / "docs/autopilot/PLAN-l4-canary-2026-12-03.md").read_text(encoding="utf-8")
        self.assertIn("- [x] `T-5257`", plan)  # halt đã nối vào mô phỏng (G1 đóng)
        self.assertIn("- [x] `T-5258`", plan)  # trọn vòng adapter giả (G2 đóng)
        self.assertEqual(FIX["integration"], {})

    def test_halt_is_wired_into_the_simulation(self) -> None:
        """G1 đóng: `deploy halt` là transition thật của mô phỏng; thu quyền production không chặn được kill switch."""
        self.assertIn("halt", COMMANDS)
        self.assertIn("halt", FIX["random"]["weights"])
        sc = next(s for s in FIX["scenarios"] if s["name"] == "halt_after_revoke")
        self.assertEqual(sc["trace"][-2:], ["refused", "halted"])  # rollback cần quyền, halt thì không

    def test_metrics_contract_has_no_control(self) -> None:
        self.assertNotIn("control", xd._METRICS_SHAPE)
        self.assertEqual(set(FIX["metrics"]["control"]) - set(xd._METRICS_SHAPE), {"control"})


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-fixture"]:
        write_fixture()
    else:
        unittest.main()
