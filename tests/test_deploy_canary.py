"""Bậc canary của `deploy run` (SPEC-l4-canary §2.3, T-5255): lên một phần, ghi sổ, chưa thăng cấp; adapter giả."""

import base64
import contextlib
import datetime as dt
import io
import itertools
import json
import os
from pathlib import Path
import sys
import time
from unittest import TestCase, mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_deploy_prod as prod
from test_xt_cli import run_main, xt

import xt_deploy
import xt_flow
import xt_release_ops
import xt_slice

SHIFT = """import os, sys, time
from pathlib import Path
state = Path(os.environ['XT_DEPLOY_STATE'])
assert 'DEPLOY_TEST_HOST_ONLY' not in os.environ  # lệnh canary lọc môi trường như lệnh adapter (AUD-HAR-804)
if sys.argv[1:] == ['metrics']:
    with (state / 'calls').open('a') as log:
        print('metrics', os.environ['XT_DEPLOY_DIGEST'], file=log)
    if (state / 'metrics-sleep').exists():
        time.sleep(30)
    out = state / 'metrics.out'
    sys.stdout.write(out.read_text() if out.exists() else '')
    sys.exit(int((state / 'metrics-fail').exists()))
percent = os.environ['XT_CANARY_PERCENT']
with (state / 'calls').open('a') as log:
    print('shift', percent, os.environ['XT_DEPLOY_DIGEST'], file=log)
split = state / 'canary.bin'
if percent == '100' and split.exists():  # thăng cấp: bản canary nhận trọn lưu lượng
    (state / 'live.bin').write_bytes(split.read_bytes())
    split.unlink()
if (state / f'unhealthy-{percent}').exists():
    (state / 'live.bin').write_bytes(b'unhealthy')
if (state / 'shift-break').exists() or (state / f'break-{percent}').exists():
    (state / 'smoke-fail').touch()
fail = [state / 'shift-fail', state / 'shift-break', state / f'shift-fail-{percent}']
sys.exit(int(any(path.exists() for path in fail)))
"""

KEYS = {
    "merge_autonomy": "L4",
    "canary_envs": "prod",
    "canary_percent": "10",
    "canary_window_minutes": "30",
    "canary_slo_p95_ms": "300",
    "canary_slo_error_pct": "1.5",
    "canary_slo_min_requests": "100",
    "canary_shift_prod": "python3 shift.py",
    "canary_metrics_prod": "python3 shift.py metrics",
}
THRESHOLDS = {"p95_ms": 300, "error_pct": 1.5, "min_requests": 100}
# AUD-HAR-809: `rollback_E` nhận biến canary; smoke/digest SAU khi nó đạt kiểm bản phục vụ trọn — không kèm biến canary.
RESTORED = ["rollback canary 10", "smoke - -", "digest - -"]
UNIT = {**KEYS, "deploy_envs": "dev prod"}  # gọi `canary_config` trực tiếp: cần `deploy_envs` như xt.yaml


def yaml(keys):
    return "".join(f"{key}: {value}\n" for key, value in keys.items())


class CanaryFixture(prod.ProductionFixture):
    """Repo giả có adapter production và lệnh canary giả (`shift.py`); không có test riêng."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"DEPLOY_TEST_HOST_ONLY": "fixture"}))
        (self.repo / "shift.py").write_text(SHIFT)
        self.commit()  # ứng viên dev tính content trên cây đã commit
        self.plain = (self.repo / "xt.yaml").read_text()

    def publish_fixture(self, **overrides):
        """Như ProductionFixture, thêm cây của nhánh chính: thăng cấp kiểm lại chữ ký GO của bản canary (AUD-HAR-801) khi
        HEAD đã đi tiếp, nên cần đối chiếu bộ GO-NO-GO ở commit của bản đó với cây remote (`signature_inventory`)."""
        head = super().publish_fixture(**overrides)
        routes = json.loads(self.fixture_routes.read_text())
        tree = self.git("rev-parse", "HEAD^{tree}")
        listing = self.git("ls-tree", "-r", "--full-name", "HEAD", "--", "docs/ops").splitlines()
        nodes = [
            {"path": path, "type": "blob", "sha": meta.split()[2]} for meta, path in (n.split("\t") for n in listing)
        ]
        routes["commits/main"] = {"sha": head, "commit": {"tree": {"sha": tree}}}
        routes.setdefault(f"git/trees/{tree}?recursive=1", {"truncated": False, "tree": nodes})
        self.fixture_routes.write_text(json.dumps({**routes, **overrides}))
        return head

    def configure(self, **changes):
        keys = {k: v for k, v in {**KEYS, **changes}.items() if v is not None}
        (self.repo / "xt.yaml").write_text(self.plain + yaml(keys))
        self.commit()

    def serving(self, data=b"A"):
        """Bản `data` lên production bằng đường cũ (chưa khai canary), rồi khai canary."""
        receipt = self.candidate(data)
        self.assertEqual(self.call()["result"], "deployed")
        return receipt

    def calls(self):
        path = self.state / "calls"
        return path.read_text().splitlines() if path.exists() else []

    def ledger_doc(self):
        return json.loads(self.ledger.read_text())

    def assert_old_serves_alone(self, new=b"B"):
        """Sau lần lùi ở đường canary: bản cũ phục vụ trọn, bản mới vẫn còn ở trọng số 0 (adapter theo chữ §2.3)."""
        self.assertEqual((self.state / "live.bin").read_bytes(), b"A")
        self.assertEqual(((self.state / "canary.bin").read_bytes(), (self.state / "weight").read_text()), (new, "0"))

    def modes(self, state=None):
        """`bước chế-độ phần-trăm` mỗi lần adapter giả chạy (`-` = vắng biến)."""
        path = (state or self.state) / "modes"
        return path.read_text().splitlines() if path.exists() else []

    def pad_events(self, count):
        """Thêm `count` bản sao biên nhận dev vào `events` rồi công bố sổ lên nhánh chính giả (sổ phải khớp remote)."""
        doc = self.ledger_doc()
        dev = next(e for e in doc["events"] if e.get("env") == "dev")
        doc["events"].extend(dict(dev) for _ in range(count))
        self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        self.publish_fixture()


class CanaryRollbackTest(CanaryFixture):
    """🔴 AUD-HAR-800 (D-748, S-818): `deploy rollback` khi đang canary lùi về `current` (bản cũ vẫn phục vụ phần lớn
    lưu lượng), không về `previous`; chạy được khi `previous` null; ghi `rolled_back` kèm lý do."""

    def start(self, data=b"B"):
        self.candidate(data)
        self.assertEqual(self.call()["result"], "deployed")
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")
        self.publish_fixture()

    def assert_rolled_back_to(self, a, previous):
        before = (len(self.calls()), len(self.modes()))
        out = self.call(op="rollback")
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assertEqual(self.calls()[before[0] :], ["rollback", "smoke", "digest"])
        self.assertEqual(self.modes()[before[1] :], RESTORED)
        self.assert_old_serves_alone()
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        self.assertEqual((slot["current"]["served_digest"], slot["unknown"]), (a["served_digest"], False))
        self.assertEqual(None if slot["previous"] is None else slot["previous"]["served_digest"], previous)
        canary = slot["canary"]
        self.assertEqual((canary["state"], canary["reason"]), ("rolled_back", "manual"))
        self.assertEqual(canary["decided"], out["finished"])
        self.assertEqual(doc["events"][-2:], [out, {"kind": "canary", "env": "prod", **canary}])
        # S-818: lần `deploy run` kế không bị S-810 chặn.
        self.candidate(b"C")
        self.assertEqual(self.call()["result"], "deployed")
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")

    def test_r1b_rollback_works_when_previous_is_null(self):
        # A lên bằng đường cũ (previous null) rồi canary B: rollback không được exit 2.
        a = self.serving()
        self.configure()
        self.start()
        self.assertIsNone(self.ledger_doc()["envs"]["prod"]["previous"])
        self.assert_rolled_back_to(a, None)

    def test_r2_rollback_returns_to_the_serving_version_not_the_older_one(self):
        # Z → A → canary B: rollback về A (đang nhận phần lớn lưu lượng), không về Z.
        z = self.serving(b"Z")
        a = self.serving(b"A")
        self.configure()
        self.start()
        self.assert_rolled_back_to(a, z["served_digest"])

    def test_rollback_after_a_failed_gate_rollback_recovers_the_serving_version(self):
        # D-750, AUD-HAR-771: quay lui hỏng trong `deploy canary` để `current` null + canary mở; `deploy rollback` gỡ được.
        a = self.serving()
        self.configure()
        self.start()
        doc = self.ledger_doc()
        canary = doc["envs"]["prod"]["canary"]
        started = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=61)).replace(microsecond=0).isoformat()
        for item in [canary, *(e for e in doc["events"] if e.get("kind") == "canary")]:
            item["started"] = started
        self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        self.publish_fixture()
        (self.state / "smoke-fail").touch()
        self.assertEqual(self.call(op="canary", rc=1)["state"], "rollback_failed")
        (self.state / "smoke-fail").unlink()
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["current"], slot["canary"]["state"]), (None, "canary"))
        self.publish_fixture()
        out = self.call(op="rollback")
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual(
            (slot["current"]["served_digest"], slot["previous"], slot["unknown"]), (a["served_digest"], None, False)
        )
        self.assertEqual((slot["canary"]["state"], slot["canary"]["reason"]), ("rolled_back", "manual"))

    def test_failed_rollback_is_not_printed_as_a_running_canary(self):
        # AUD-HAR-810: lùi hỏng khi đang canary (exit 1) in kết quả thật, không in "canary — quyết bằng deploy canary"
        # (làm theo thì bị từ chối vì `current` đã null). Ca đối chứng: lần cài vào canary vẫn in dòng canary.
        self.serving()
        self.configure()
        self.candidate(b"B")
        code, text, err = run_main("deploy", "run", "--env", "prod")
        self.assertEqual((code, "prod: canary 10% — chưa thăng cấp" in text), (0, True), err)
        self.publish_fixture()
        (self.state / "smoke-fail").touch()
        code, text, err = run_main("deploy", "rollback", "--env", "prod")
        self.assertEqual(code, 1, err)
        self.assertIn("prod: rollback_failed — ", text)
        self.assertNotIn("chưa thăng cấp", text)

    def test_rollback_while_canary_still_needs_production_authority(self):
        # Phân quyền: thiếu grant → exit 2, không lệnh nào chạy, canary vẫn mở (ca được phép ở R1b/R2).
        self.serving()
        self.configure()
        self.start()
        head = self.git("rev-parse", "HEAD")
        routes = json.loads(self.fixture_routes.read_text())
        del routes[f"contents/docs/autopilot/PLAN.md?ref={head}"]
        self.fixture_routes.write_text(json.dumps(routes))
        ledger, calls = self.ledger.read_bytes(), self.calls()
        self.assertIn("grant", self.call(op="rollback", rc=2))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))

    def test_rollback_without_a_canary_keeps_the_old_rule(self):
        # Không có canary đang chạy (kể cả sau `rolled_back`): luật cũ — cần `previous`.
        self.serving()
        self.publish_fixture()
        self.assertIn("chưa có bản prod trước", self.call(op="rollback", rc=2))


class CanaryHaltTest(CanaryFixture):
    """Kill switch `deploy halt` (SPEC-l4-canary §2.5, S-811/S-812/S-813, T-5750): `rollback_E` đưa lưu lượng bản mới về
    0, không `canary_shift`, không cần grant hay nhánh chính; chỉ khi đang `canary`."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("XT_ACTOR", None)
        self.enterContext(mock.patch.object(xt, "agent_session", return_value=False))

    def start(self, data=b"B"):
        a = self.serving()
        self.configure()
        self.candidate(data)
        self.assertEqual(self.call()["result"], "deployed")
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")
        return a

    def no_remote(self):
        """Không grant, HEAD không nằm trong nhánh chính, sổ trên remote không đọc được: kill switch vẫn phải chạy (§2.5).
        Remote chỉ còn đúng `xt.yaml` của nhánh mặc định — cùng nguồn cấu hình adapter với `deploy rollback`."""
        routes = json.loads(self.fixture_routes.read_text())
        main = routes["commits/main"]["sha"]
        keep = {"", "commits/main", f"contents/xt.yaml?ref={main}"}
        self.fixture_routes.write_text(json.dumps({k: v for k, v in routes.items() if k in keep}))
        (self.repo / "later.txt").write_text("HEAD đi tiếp, chưa lên nhánh chính\n")
        self.commit()

    def with_rollback(self, command):
        """`rollback_prod` mới, đã lên nhánh chính (cấu hình adapter phải khớp remote)."""
        text = (self.repo / "xt.yaml").read_text()
        changed = text.replace("rollback_prod: python3 adapter.py rollback", f"rollback_prod: {command}")
        self.assertNotEqual(changed, text)
        (self.repo / "xt.yaml").write_text(changed)
        self.publish_fixture()

    def halt(self, rc, env="prod"):
        code, out, err = run_main("deploy", "halt", "--env", env)
        self.assertEqual(code, rc, f"{out}\n{err}")
        return out + err

    def test_halt_stops_the_canary_with_rollback_and_keeps_the_old_version(self):
        # S-811: người, không grant, không remote → `halted`; `rollback_prod` chạy, `canary_shift` không gọi; bản cũ
        # là `current`; biên nhận và sự kiện canary vào sổ cùng lần ghi; `deploy run` kế (HEAD ở nhánh chính) mở canary mới.
        a = self.start()
        self.no_remote()
        before = (len(self.calls()), len(self.modes()))
        self.assertIn("prod: halted (by human) — ", self.halt(0))
        self.assertEqual(self.calls()[before[0] :], ["rollback", "smoke", "digest"])
        self.assertEqual(self.modes()[before[1] :], RESTORED)
        self.assert_old_serves_alone()
        doc = self.ledger_doc()
        slot, receipt = doc["envs"]["prod"], doc["events"][-2]
        self.assertEqual(
            (slot["current"]["served_digest"], slot["previous"], slot["unknown"]), (a["served_digest"], None, False)
        )
        canary = slot["canary"]
        self.assertEqual((canary["state"], canary["reason"], canary["by"]), ("halted", None, "human"))
        self.assertEqual((receipt["result"], receipt["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assertEqual(canary["decided"], receipt["finished"])
        self.assertEqual(doc["events"][-1], {"kind": "canary", "env": "prod", **canary})
        self.assertFalse((xt.read_state(self.repo) or {}).get("blocked", False))
        self.assertIn("không có canary đang chạy", self.halt(2))  # đã dừng: lần hai không làm gì
        self.candidate(b"C")
        self.assertEqual(self.call()["result"], "deployed")
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")

    def test_without_a_running_canary_halt_does_nothing(self):
        # S-811 And: không có canary (đường cũ, dev) → exit 2, không lệnh nào chạy, sổ và `current` không đổi.
        self.serving()
        self.configure()
        ledger, calls = self.ledger.read_bytes(), self.calls()
        for env in ("prod", "dev"):
            with self.subTest(env=env):
                self.assertIn("không có canary đang chạy", self.halt(2, env))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))

    def test_failed_halt_is_recorded_unknown_and_blocks(self):
        # S-812: `rollback_prod` exit 1 → `halt_failed`, `current` null + `unknown`, `previous` giữ bản cũ, blocked, exit 1.
        a = self.start()
        self.with_rollback("python3 adapter.py rollback; exit 1")
        self.no_remote()
        self.assertIn("prod: halt_failed (by human) — chưa xác nhận được bản đang phục vụ", self.halt(1))
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        self.assertEqual((slot["current"], slot["unknown"]), (None, True))
        self.assertEqual(slot["previous"]["served_digest"], a["served_digest"])
        self.assertEqual((slot["canary"]["state"], slot["canary"]["reason"]), ("halt_failed", None))
        self.assertEqual(doc["events"][-2]["result"], "rollback_failed")
        self.assertEqual(doc["events"][-1], {"kind": "canary", "env": "prod", **slot["canary"]})
        self.assertTrue(xt.read_state(self.repo)["blocked"])
        self.assertIn("không có canary đang chạy", self.halt(2))
        # Gỡ bằng `deploy rollback` (có quyền): lùi theo đường canary về bản cũ, lưu lượng bản mới về 0 — không rò.
        text = (self.repo / "xt.yaml").read_text()
        (self.repo / "xt.yaml").write_text(text.replace("adapter.py rollback; exit 1", "adapter.py rollback"))
        self.publish_fixture()
        before = len(self.modes())
        out = self.call(op="rollback")
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assertEqual(self.modes()[before:], RESTORED)
        self.assert_old_serves_alone()
        canary = self.ledger_doc()["envs"]["prod"]["canary"]
        self.assertEqual((canary["state"], canary["reason"]), ("rolled_back", "manual"))

    def test_adapter_config_must_match_the_default_branch(self):
        # Cùng nguồn với `deploy rollback`: `xt.yaml` ở cây khác nhánh mặc định (hoặc origin không đọc được) → exit 2
        # trước khi đụng đích; canary vẫn mở. Ca được phép: test đầu lớp (`no_remote`).
        self.start()
        ledger, calls = self.ledger.read_bytes(), self.calls()
        text = (self.repo / "xt.yaml").read_text()
        (self.repo / "xt.yaml").write_text(text.replace("adapter.py rollback", "adapter.py rollback # cây"))
        self.assertIn("không khớp nhánh mặc định", self.halt(2))
        (self.repo / "xt.yaml").write_text(text)
        self.fixture_routes.write_text("{}")
        self.assertIn("không khớp nhánh mặc định", self.halt(2))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")

    def test_failed_halt_keeps_served_percent_for_the_next_rollback(self):
        # AUD-HAR-1060: bản mới đang nhận 100% mà halt hỏng → `deploy rollback` sau vẫn nhận 100, không phải `percent`.
        self.start()
        doc = self.ledger_doc()
        doc["envs"]["prod"]["canary"]["served_percent"] = 100
        self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        self.with_rollback("python3 adapter.py rollback; exit 1")
        self.no_remote()
        self.halt(1)
        doc = self.ledger_doc()
        self.assertEqual(doc["envs"]["prod"]["canary"].get("served_percent"), 100)
        self.assertEqual(doc["events"][-1].get("served_percent"), 100)
        text = (self.repo / "xt.yaml").read_text()
        (self.repo / "xt.yaml").write_text(text.replace("adapter.py rollback; exit 1", "adapter.py rollback"))
        self.publish_fixture()
        before = len(self.modes())
        self.assertEqual(self.call(op="rollback")["result"], "rolled_back")
        self.assertEqual(self.modes()[before], "rollback canary 100")
        self.assertNotIn("served_percent", self.ledger_doc()["envs"]["prod"]["canary"])

    def test_failed_confirmation_after_rollback_is_a_failed_halt(self):
        # S-812 biến thể: `rollback_prod` đạt nhưng smoke hỏng → bản phục vụ chưa xác nhận → `halt_failed`.
        self.start()
        (self.state / "smoke-fail").touch()
        self.halt(1)
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "halt_failed")

    def test_actor_is_recorded_for_agent_sessions_and_xt_actor(self):
        # `by`: phiên agent luôn `agent` (XT_ACTOR=human không đổi được); ngoài phiên XT_ACTOR=agent → `agent`.
        self.start()
        for session, actor, data in ((True, "human", b"C"), (False, "agent", b"D")):
            with self.subTest(session=session, actor=actor):
                with mock.patch.object(xt, "agent_session", return_value=session):
                    with mock.patch.dict(os.environ, {"XT_ACTOR": actor}):
                        self.assertIn("halted (by agent)", self.halt(0))
                self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["by"], "agent")
                self.candidate(data)  # canary kế cho lượt sau
                self.assertEqual(self.call()["result"], "deployed")

    def test_halt_after_the_full_shift_rolls_back_the_full_traffic(self):
        # §2.6: `served_percent` 100 → `rollback_E` nhận 100; `halted` bỏ khoá (AUD-HAR-876).
        self.start()
        doc = self.ledger_doc()
        doc["envs"]["prod"]["canary"]["served_percent"] = 100
        self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        before = len(self.modes())
        self.halt(0)
        self.assertEqual(self.modes()[before], "rollback canary 100")
        canary = self.ledger_doc()["envs"]["prod"]["canary"]
        self.assertEqual(canary["state"], "halted")
        self.assertNotIn("served_percent", canary)

    def test_halt_after_a_failed_gate_rollback_returns_to_the_recorded_version(self):
        # `current` null (lần lùi trước hỏng), canary còn mở → halt lùi về bản `unknown` đã ghi ở `previous`.
        a = self.start()
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        slot.update(current=None, previous=slot["current"], unknown=True)
        self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        self.halt(0)
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["current"]["served_digest"], slot["previous"]), (a["served_digest"], None))

    def test_guarded_adapter_command_and_held_lock_refuse_before_touching_the_target(self):
        # Lệnh adapter bị guard cấm → 126; ca đồng thời: khoá điều phối chung (giữ ở env khác) bận quá trần
        # `XT_DEPLOY_TIMEOUT` → exit 3, khác exit 2 "không có canary" (D-898); cả hai: sổ, lệnh không đổi.
        self.start()
        ledger, calls = self.ledger.read_bytes(), self.calls()
        with mock.patch.dict(os.environ, {"XT_DEPLOY_TIMEOUT": "1"}), xt._dev_lock(self.repo, "dev"):
            self.assertIn("✗ deploy halt prod: khoá điều phối đang bận", self.halt(3))
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")
        text = (self.repo / "xt.yaml").read_text()
        (self.repo / "xt.yaml").write_text(
            text.replace("rollback_prod: python3 adapter.py rollback", "rollback_prod: git push --force origin main")
        )
        self.assertIn("✗ deploy halt prod", self.halt(126))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))

    def halt_against_holder(self, rc, change=None):
        """Một lệnh deploy khác (env `dev`, khoá chung) giữ khoá điều phối khi halt thử lần đầu; lần nghỉ đầu của halt
        (`xt_deploy.sleep`) là lúc bên kia làm xong: đổi sổ (nếu có) rồi nhả khoá — halt chắc chắn đã gặp khoá bận."""
        held = contextlib.ExitStack()
        held.enter_context(xt._dev_lock(self.repo, "dev"))
        self.addCleanup(held.close)
        real, pending = xt_deploy.sleep, [change] if change else []

        def holder_finishes(seconds):
            while pending:
                pending.pop()()
            held.close()
            real(seconds)

        with mock.patch.object(xt_deploy, "sleep", side_effect=holder_finishes) as pause:
            out = self.halt(rc)
        self.assertGreaterEqual(pause.call_count, 1)
        return out

    def test_halt_waits_for_the_coordinator_lock_and_rereads_the_ledger(self):
        # Ca đồng thời (§4 Song song, D-898): halt chờ khoá thay vì thoát ngay; bên giữ khoá nhả mà sổ không đổi → halt
        # chạy, `halted`. Bên giữ khoá quyết trước (canary đã `rolled_back`) → halt đọc lại sổ dưới khoá, exit 2.
        self.start()
        self.assertIn("prod: halted (by human)", self.halt_against_holder(0))
        self.candidate(b"C")
        self.assertEqual(self.call()["result"], "deployed")

        def decided():
            doc = self.ledger_doc()
            canary = doc["envs"]["prod"]["canary"]
            canary.update(state="rolled_back", decided=xt.now_iso(), reason="manual")
            self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")

        calls = self.calls()
        self.assertIn("không có canary đang chạy", self.halt_against_holder(2, decided))
        self.assertEqual(self.calls(), calls)
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "rolled_back")

    def test_plain_run_after_a_failed_halt_is_refused_until_rollback(self):
        # 🟠 D-898: A phục vụ → canary B → halt hỏng → người gỡ chặn, bỏ canary → `deploy run` C bị từ chối (S-810; bản
        # B có thể còn nhận lưu lượng), không lệnh nào chạy. Gỡ bằng `deploy rollback` → A phục vụ trọn; lần run sau
        # (đường thường) không mang chế độ canary và đưa C lên trọn.
        a = self.start()
        self.with_rollback("python3 adapter.py rollback; exit 1")
        self.halt(1)
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["by"], "human")
        (xt.state_dir(self.repo) / "state.json").unlink()  # người xem rồi gỡ chặn
        self.configure(**{key: None for key in KEYS})
        self.publish_fixture()
        c = self.candidate(b"C")
        ledger, calls = self.ledger.read_bytes(), self.calls()
        self.assertIn("deploy rollback --env prod", self.call(rc=2))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))
        self.assertEqual((self.state / "live.bin").read_bytes(), b"A")
        out = self.call(op="rollback")
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assert_old_serves_alone()
        canary = self.ledger_doc()["envs"]["prod"]["canary"]
        # Lùi tay không chép `by` của lần halt hỏng (D-898): khối autonomy đếm `unrecorded`.
        self.assertEqual((canary["state"], canary["reason"], canary["by"]), ("rolled_back", "manual", None))
        self.publish_fixture()
        before = len(self.modes())
        out = self.call()
        self.assertEqual((out["result"], out["served_digest"]), ("deployed", c["served_digest"]))
        self.assertEqual((self.state / "live.bin").read_bytes(), b"C")
        self.assertTrue(self.modes()[before:])
        self.assertTrue(all(line.endswith(" - -") for line in self.modes()[before:]), self.modes()[before:])
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual(slot["previous"]["served_digest"], a["served_digest"])

    def test_config_changed_after_it_was_read_refuses_the_halt(self):
        # AUD-HAR-757 ở halt (D-898): lệnh adapter lấy từ cấu hình đọc trước khoá; cây đổi lại bản nhánh chính sau đó
        # thì vẫn phải từ chối — không chạy lệnh của cấu hình chưa xác thực.
        self.start()
        config = self.repo / "xt.yaml"
        main_text = config.read_text()
        injected = 'rollback_prod: python3 adapter.py rollback; touch "$XT_DEPLOY_STATE/injected"'
        config.write_text(main_text.replace("rollback_prod: python3 adapter.py rollback", injected))
        real = xt._dev_preflight

        def preflight(base, env, cfg):
            out = real(base, env, cfg)
            config.write_text(main_text)
            return out

        ledger = self.ledger.read_bytes()
        with mock.patch.object(xt, "_dev_preflight", preflight):
            self.assertIn("không khớp nhánh mặc định", self.halt(2))
        self.assertFalse((self.state / "injected").exists())
        self.assertEqual(self.ledger.read_bytes(), ledger)

    def test_guard_never_blocks_halt_in_any_policy(self):
        # S-813: `deploy halt` (người hay agent, có/không XT_ACTOR, đường khung hay dự án đích) qua guard ở mọi chính
        # sách; đối chứng: lệnh bị máy chặn vẫn bị chặn ở cùng chính sách.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/hooks"))
        import guard

        halts = [
            "python3 scripts/xt.py deploy halt --env prod",
            "python3 .xtemplates/scripts/xt.py deploy halt --env prod",
            "XT_ACTOR=agent python3 .xtemplates/scripts/xt.py deploy halt --env prod",
        ]
        for policy, cmd in itertools.product(("", "strict"), [*halts, "git push --force origin main"]):
            with self.subTest(policy=policy, cmd=cmd):
                with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.repo), "XT_GUARD_POLICY": policy}):
                    out = guard.bash_decision(cmd, str(self.repo))
                    out = out if policy == "strict" else guard.apply_policy(out)
                self.assertEqual(out["decision"] in ("", "allow"), cmd in halts, out)


class CanaryDeployTest(CanaryFixture):
    def test_canary_step_shifts_part_of_the_traffic_and_does_not_promote(self):
        # S-801: exit 0 ở `canary`, `current` vẫn là bản cũ; sổ đủ chín trường §2.6, `thresholds` chụp lúc started.
        a = self.serving()
        self.configure()
        b = self.candidate(b"B")
        before = len(self.calls())
        out = self.call()
        self.assertEqual((out["result"], out["served_digest"]), ("deployed", b["served_digest"]))
        digest = b["subject"]["digest"]
        self.assertEqual(self.calls()[before:], ["deploy", "smoke", "digest", f"shift 10 {digest}"])
        # D-749 (AUD-HAR-802): adapter biết đây là bước một phần — bản mới cài cạnh bản cũ, bản cũ vẫn phục vụ.
        self.assertEqual(self.modes()[-3:], ["deploy canary 10", "smoke canary 10", "digest canary 10"])
        self.assertEqual(self.modes()[0], "deploy - -")  # đường cũ không có biến canary
        self.assertEqual(
            ((self.state / "live.bin").read_bytes(), (self.state / "canary.bin").read_bytes()), (b"A", b"B")
        )
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        self.assertEqual(slot["current"]["served_digest"], a["served_digest"])
        self.assertFalse(slot["unknown"])
        canary = slot["canary"]
        self.assertEqual(set(canary), xt_deploy.CANARY_FIELDS)
        self.assertEqual(
            {k: canary[k] for k in ("state", "percent", "window_minutes", "decided", "reason", "by", "thresholds")},
            {
                "state": "canary",
                "percent": 10,
                "window_minutes": 30,
                "decided": None,
                "reason": None,
                "by": None,
                "thresholds": THRESHOLDS,
            },
        )
        self.assertEqual(canary["subject"], out["subject"])
        self.assertEqual(canary["subject"]["head"], self.git("rev-parse", "HEAD"))
        self.assertIsNotNone(xt._deploy_utc(canary["started"]))
        self.assertEqual(doc["events"][-2]["served_digest"], digest)
        self.assertEqual(doc["events"][-1], {"kind": "canary", "env": "prod", **canary})
        code, status, _ = run_main("deploy", "status", "--json")
        self.assertEqual((code, json.loads(status)["metrics"]["prod"]["runs"]), (0, 2))
        # Sự kiện canary không phải biên nhận: số liệu tự chủ đọc được sổ có canary (trước đây KeyError `finished`).
        now = dt.datetime.now(dt.timezone.utc)
        self.assertEqual(xt_flow.change_failure(doc["events"], now), (None, None, "window_short"))
        # S-810: một canary mỗi môi trường — `deploy run` thứ hai exit 2, không lệnh nào chạy.
        self.candidate(b"C")
        calls = self.calls()
        self.assertIn("đang có canary", self.call(rc=2))
        self.assertEqual(self.calls(), calls)

    def test_failed_shift_rolls_back_and_records_the_reason(self):
        # §2.3 bước 3: `canary_shift` exit ≠ 0 → quay lui; sổ ghi `rolled_back`/`shift_failed`, S-810 không chặn lần sau.
        a = self.serving()
        self.configure()
        b = self.candidate(b"B")
        (self.state / "shift-fail").touch()
        before = len(self.calls())
        out = self.call(rc=1)
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assertEqual(
            self.calls()[before:],
            ["deploy", "smoke", "digest", f"shift 10 {b['subject']['digest']}", "rollback", "smoke", "digest"],
        )
        self.assertEqual(self.modes()[-3:], RESTORED)
        self.assert_old_serves_alone()
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        self.assertEqual((slot["current"]["served_digest"], slot["unknown"]), (a["served_digest"], False))
        self.assertEqual((slot["canary"]["state"], slot["canary"]["reason"]), ("rolled_back", "shift_failed"))
        self.assertIsNotNone(slot["canary"]["decided"])
        self.assertEqual(doc["events"][-1], {"kind": "canary", "env": "prod", **slot["canary"]})
        # Biên nhận gần nhất của prod là lần quay lui về bản đang phục vụ; sự kiện canary sau nó không che mất.
        when = xt_release_ops.confirmed_after(xt, self.repo, "prod", a["served_digest"])
        self.assertEqual(when, xt._deploy_utc(doc["events"][-2]["finished"]))
        (self.state / "shift-fail").unlink()
        self.publish_fixture()
        self.assertEqual(self.call()["result"], "deployed")
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["state"], "canary")

    def test_failed_restore_after_shift_blocks_and_keeps_the_canary_open(self):
        # Bậc đã chạy (có thể đã đặt lưu lượng) mà lần lùi hỏng: canary giữ mở, `deploy rollback` sau đi đường canary
        # (AUD-HAR-1019); sổ giữ biên nhận cài để lùi được.
        a = self.serving()
        self.configure()
        self.candidate(b"B")
        (self.state / "shift-break").touch()  # bậc hỏng và làm smoke của lần lùi hỏng theo
        self.assertEqual(self.call(rc=1)["result"], "rollback_failed")
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        self.assertEqual((slot["current"], slot["unknown"], slot["canary"]["state"]), (None, True, "canary"))
        self.assertEqual(
            [event.get("kind") or event["result"] for event in doc["events"][-3:]],
            ["deployed", "canary", "rollback_failed"],
        )
        self.assertTrue(xt.read_state(self.repo)["blocked"])
        (self.state / "smoke-fail").unlink()
        self.publish_fixture()
        before = len(self.modes())
        self.assertEqual(self.call(op="rollback")["served_digest"], a["served_digest"])
        self.assertEqual(self.modes()[before:], RESTORED)

    def crash_after_shift(self):
        """Tiến trình chết ngay sau khi `canary_shift` đã đẩy lưu lượng, trước khi `canary_run` ghi kết quả."""
        a = self.serving()
        self.configure()
        self.candidate(b"B")
        real = xt.DevPreview.run

        def run_then_die(driver, argv, env, sink):
            code = real(driver, argv, env, sink)
            if argv[-1] == KEYS["canary_shift_prod"]:
                raise KeyboardInterrupt
            return code

        with mock.patch.object(xt.DevPreview, "run", run_then_die), self.assertRaises(KeyboardInterrupt):
            self.call()
        self.assertTrue(self.calls()[-1].startswith("shift 10 "))
        return a

    def test_crash_after_the_shift_leaves_an_open_canary_that_rollback_closes(self):
        # AUD-HAR-1019: ý định canary nằm trong sổ TRƯỚC khi shift; rollback sau crash nhận biến canary nên đưa phần
        # của bản mới về 0. `deploy run`/`deploy canary` không quyết trên bản chưa rõ.
        a = self.crash_after_shift()
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        self.assertEqual(
            (slot["current"], slot["unknown"], (slot.get("canary") or {}).get("state")), (None, True, "canary")
        )
        self.assertEqual(slot["previous"]["served_digest"], a["served_digest"])
        self.assertEqual(doc["events"][-1], {"kind": "canary", "env": "prod", **slot["canary"]})
        self.publish_fixture()
        self.assertIn("đang có canary", self.call(rc=2))
        self.assertIn("chưa rõ bản đang phục vụ", self.call(op="canary", rc=2))
        before = len(self.modes())
        out = self.call(op="rollback")
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assertEqual(self.modes()[before:], RESTORED)
        self.assert_old_serves_alone()
        canary = self.ledger_doc()["envs"]["prod"]["canary"]
        self.assertEqual((canary["state"], canary["reason"]), ("rolled_back", "manual"))

    def test_halt_stops_the_canary_after_a_crash(self):
        # Kill switch cũng dừng được sau crash (không cần grant hay sổ trên remote).
        self.crash_after_shift()
        before = len(self.modes())
        code, out, err = run_main("deploy", "halt", "--env", "prod")
        self.assertEqual((code, "prod: halted" in out), (0, True), err)
        self.assertEqual(self.modes()[before:], RESTORED)
        self.assert_old_serves_alone()

    def test_unwritable_intent_never_shifts(self):
        # Không ghi được ý định thì không đẩy lưu lượng: quay lui, `shift_failed`.
        a = self.serving()
        self.configure()
        self.candidate(b"B")
        real, failed = xt._dev_write, []

        def write(base, ledger):
            if (ledger["envs"]["prod"].get("canary") or {}).get("state") == "canary" and not failed:
                failed.append(True)
                raise OSError("đĩa đầy")
            real(base, ledger)

        with mock.patch.object(xt, "_dev_write", write):
            out = self.call(rc=1)
        self.assertEqual((failed, out["result"], out["served_digest"]), ([True], "rolled_back", a["served_digest"]))
        self.assertFalse([line for line in self.calls() if line.startswith("shift")])
        doc = self.ledger_doc()
        self.assertEqual(doc["envs"]["prod"]["canary"]["reason"], "shift_failed")
        self.assertEqual([e["state"] for e in doc["events"] if e.get("kind") == "canary"], ["rolled_back"])

    def test_failed_install_rolls_back_before_any_shift(self):
        # §2.3 bước 2: smoke/digest hỏng → quay lui của SPEC-factory-deploy; không chạy `canary_shift`, không có canary.
        a = self.serving()
        self.configure()
        self.candidate(b"unhealthy")
        before = len(self.calls())
        self.assertEqual(self.call(rc=1)["served_digest"], a["served_digest"])
        self.assertEqual(self.calls()[before:], ["deploy", "smoke", "rollback", "smoke", "digest"])
        self.assertEqual(self.modes()[-5:], ["deploy canary 10", "smoke canary 10", *RESTORED])  # AUD-HAR-809
        self.assert_old_serves_alone(b"unhealthy")
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertNotIn("canary", slot)
        self.assertEqual(slot["current"]["served_digest"], a["served_digest"])

    def assert_refused(self, rc, named):
        ledger = self.ledger.read_bytes()
        calls = self.calls()
        self.assertIn(named, self.call(rc=rc))
        self.assertEqual(self.calls(), calls)
        self.assertEqual(self.ledger.read_bytes(), ledger)

    def test_below_l4_a_declared_canary_env_refuses_before_touching_the_target(self):
        # S-817, D-741: không lặng lẽ lên thẳng 100%; lời nhắc nêu hai cách gỡ. `deploy run --env dev` vẫn chạy.
        self.serving()
        for level in ("L3", "L0", "bogus"):
            with self.subTest(level=level):
                self.configure(merge_autonomy=level)
                self.candidate(b"B")
                self.assert_refused(2, "bỏ prod khỏi `canary_envs` hoặc nâng `merge_autonomy` lên L4")

    def test_missing_or_bad_canary_keys_refuse_before_touching_the_target(self):
        # S-809 ở lối vào CLI: exit 2 nêu khoá, không lệnh nào chạy, sổ không đổi.
        self.serving()
        for key, value in (("canary_percent", "51"), ("canary_metrics_prod", '""'), ("canary_slo_p95_ms", None)):
            with self.subTest(key=key):
                self.configure(**{key: value})
                self.candidate(b"B")
                self.assert_refused(2, key)

    def test_guarded_canary_commands_refuse_before_touching_the_target(self):
        # S-813: `canary_shift`/`canary_metrics` qua guard như lệnh adapter → 126 trước khi chạy gì.
        self.serving()
        for key in ("canary_shift_prod", "canary_metrics_prod"):
            with self.subTest(key=key):
                self.configure(**{key: "git push --force origin main"})
                self.candidate(b"B")
                self.assert_refused(126, "✗")

    def test_canary_needs_a_confirmed_serving_version_and_a_new_candidate(self):
        self.configure()
        self.candidate(b"A")
        self.assert_refused(2, "bản đang phục vụ đã xác nhận")  # lần đầu: không có bản để lùi
        (self.repo / "xt.yaml").write_text(self.plain)
        self.commit()
        self.serving()
        self.configure()
        self.candidate(b"A")
        self.assert_refused(2, "trùng bản đang phục vụ")

    def test_production_authority_is_unchanged_on_the_canary_path(self):
        # S-815: thiếu grant hoặc HEAD chưa ở nhánh chính → exit 2 như SPEC-factory-deploy S-108; ca được phép ở S-801.
        self.serving()
        self.configure()
        self.candidate(b"B")
        head = self.git("rev-parse", "HEAD")
        valid = self.fixture_routes.read_text()
        for override, why in (
            ({f"contents/docs/autopilot/PLAN.md?ref={head}": None}, "grant"),
            ({f"compare/{head}...{head}": {"status": "diverged"}}, "nhánh chính"),
        ):
            with self.subTest(why=why):
                self.fixture_routes.write_text(json.dumps({**json.loads(valid), **override}))
                self.assert_refused(2, why)
        self.fixture_routes.write_text(valid)

    def test_authority_is_rechecked_against_the_remote_before_the_shift(self):
        # Nhánh canary không qua `_apply_deployment`: `before_effect` vẫn kiểm lại remote trước `canary_shift`. Grant bị
        # thu sau bước cài → không chạy `canary_shift`, không vào canary; lần lùi cũng cần quyền nên dừng ở
        # `rollback_failed` + blocked như đường cũ (`test_production_rechecks_authority_at_each_target_mutation`).
        self.serving()
        self.configure()
        self.candidate(b"B")
        head = self.git("rev-parse", "HEAD")
        real = xt_deploy._canary_shift

        def revoke_then_shift(core, driver, config):
            routes = json.loads(self.fixture_routes.read_text())
            del routes[f"contents/docs/autopilot/PLAN.md?ref={head}"]
            self.fixture_routes.write_text(json.dumps(routes))
            return real(core, driver, config)

        before = len(self.calls())
        with mock.patch.object(xt_deploy, "_canary_shift", side_effect=revoke_then_shift):
            self.assertEqual(self.call(rc=1)["result"], "rollback_failed")
        self.assertEqual(self.calls()[before:], ["deploy", "smoke", "digest"])
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["unknown"], "canary" in slot), (True, False))
        self.assertTrue(xt.read_state(self.repo)["blocked"])

    def test_go_signature_is_rechecked_before_the_shift(self):
        # AUD-HAR-801 (R3): chữ ký GO trên remote đổi thành NO-GO giữa bước cài và bước chuyển lưu lượng → không chạy
        # `canary_shift`, quay lui, sổ ghi `rolled_back`/`shift_failed`. Ca được phép: S-801.
        a = self.serving()
        self.configure()
        self.candidate(b"B")
        head = self.git("rev-parse", "HEAD")
        real = xt_deploy._canary_shift
        key = f"contents/{self.sign}?ref={head}"

        def unsign_then_shift(core, driver, config):
            routes = json.loads(self.fixture_routes.read_text())
            text = base64.b64decode(routes[key]["content"]).decode().replace("| GO |", "| NO-GO |")
            routes[key]["content"] = base64.b64encode(text.encode()).decode()
            self.fixture_routes.write_text(json.dumps(routes))
            return real(core, driver, config)

        before = len(self.calls())
        with mock.patch.object(xt_deploy, "_canary_shift", side_effect=unsign_then_shift):
            out = self.call(rc=1)
        self.assertEqual((out["result"], out["served_digest"]), ("rolled_back", a["served_digest"]))
        self.assertEqual(self.calls()[before:], ["deploy", "smoke", "digest", "rollback", "smoke", "digest"])
        canary = self.ledger_doc()["envs"]["prod"]["canary"]
        self.assertEqual((canary["state"], canary["reason"]), ("rolled_back", "shift_failed"))

    def test_inherited_canary_variables_never_reach_the_adapter(self):
        # D-749: biến canary chỉ do khung đặt ở đường canary — môi trường máy chạy (dev kế thừa có lọc) hay
        # `deploy_env_pass` không giả được chế độ canary cho đường cũ.
        spoof = {"XT_DEPLOY_MODE": "canary", "XT_CANARY_PERCENT": "77"}
        with mock.patch.dict(os.environ, spoof):
            a = self.serving()
        self.assertEqual(self.modes(self.repo / ".git/xt-preview/dev")[-3:], ["deploy - -", "smoke - -", "digest - -"])
        self.assertEqual(self.modes()[-3:], ["deploy - -", "smoke - -", "digest - -"])
        self.assertEqual((self.state / "live.bin").read_bytes(), b"A", a)
        inherited = {"XT_CANARY_PERCENT": "77", "XT_DEPLOY_MODE": "canary", "HOME": "/h"}
        self.assertEqual(xt.deploy_command_env(inherited), {"HOME": "/h"})  # dev chưa khai allowlist: kế thừa có lọc
        for name in ("XT_CANARY_PERCENT", "XT_CANARY_ANY"):
            with self.subTest(name=name), self.assertRaisesRegex(xt.DeployError, name):
                xt_deploy.env_pass_names(xt, f"HOME {name}")

    def test_event_cap_holds_on_the_canary_path_and_keeps_the_running_canary(self):
        # AUD-HAR-804: `deploy run` vào canary và `deploy canary` giữ 50 sự kiện; biên nhận cài và sự kiện mở của canary
        # đang chạy không bị cắt khi lần ghi khác (ở đây `deploy run --env dev`) đẩy chúng ra.
        self.serving()
        self.configure()
        self.candidate(b"B")
        self.pad_events(60)
        self.call()
        doc = self.ledger_doc()
        self.assertEqual(len(doc["events"]), 50)
        install, opened = doc["events"][-2:]
        self.pad_events(60)
        self.call("dev")
        events = self.ledger_doc()["events"]
        self.assertEqual((len(events), events[:2]), (52, [install, opened]))
        report = io.StringIO()
        with contextlib.redirect_stdout(report):
            self.assertEqual(xt_flow.main(["--project", str(self.repo), "--json"]), 0)
        coverage = json.loads(report.getvalue())["coverage"]["deploy"]
        self.assertIn(": 51 receipt và 1 sự kiện canary còn giữ", coverage)  # AUD-HAR-805: không đếm sự kiện là receipt

    def test_empty_canary_envs_with_stray_canary_keys_refuses_at_the_cli(self):
        # S-819 (D-746, AUD-HAR-766): `canary_envs` trống mà còn khoá canary khác → exit 2 cho mọi env, không đụng đích.
        self.serving()
        for extra in ("canary_percent: 10\n", "canary_envs: ~\ncanary_env: prod\n", "canary_shift_edge: x\n"):
            with self.subTest(extra=extra):
                (self.repo / "xt.yaml").write_text(self.plain + extra)
                self.commit()
                self.publish_fixture()
                self.assert_refused(2, "xoá mọi khoá canary_*")
                self.assertIn("xoá mọi khoá canary_*", self.call("dev", rc=2))
        (self.repo / "xt.yaml").write_text(self.plain + "canary_envs: ~\n")
        self.commit()
        self.candidate(b"B")
        self.assertEqual(self.call()["result"], "deployed")  # chỉ `~`, không khoá nào khác: như S-816

    def test_concurrent_run_waits_for_the_coordinator_lock(self):
        # Ca đồng thời: một lần chạy khác đang giữ khoá điều phối → lần này từ chối, không đụng đích.
        self.serving()
        self.configure()
        self.candidate(b"B")
        with xt._dev_lock(self.repo, "prod"):
            ledger = self.ledger.read_bytes()
            code, _, err = run_main("deploy", "run", "--env", "prod", "--json")
        self.assertEqual(code, 2, err)
        self.assertEqual(self.ledger.read_bytes(), ledger)
        self.assertEqual(self.ledger_doc()["envs"]["prod"].get("canary"), None)


class CanaryGateFixture(CanaryFixture):
    """Mở canary, lùi giờ bắt đầu và đặt số đo cho các lớp test cổng SLO."""

    def start(self, data=b"B"):
        """Một canary mới cho bản `data`; trả biên nhận cài (đọc từ sổ)."""
        self.candidate(data)
        self.call()
        return self.ledger_doc()["events"][-2]

    def open_canary(self):
        a = self.serving()
        self.configure()
        return a, self.start()

    def age(self, minutes):
        """Lùi `started` của canary đang chạy (object và sự kiện mở) `minutes` phút, rồi công bố sổ lên nhánh chính giả."""
        doc = self.ledger_doc()
        canary = doc["envs"]["prod"]["canary"]
        opened = [e for e in doc["events"] if e.get("kind") == "canary" and e["started"] == canary["started"]]
        started = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)).replace(microsecond=0)
        for item in [canary, *opened]:
            item["started"] = started.isoformat()
        self.ledger.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        self.publish_fixture()
        return started

    def metrics(self, digest, started, **changes):
        now = dt.datetime.now(dt.timezone.utc)
        data = {"digest": digest, "requests": 1000, "errors": 15, "p95_ms": 300}
        data["window"] = {"from": started.isoformat(), "to": now.isoformat()}
        (self.state / "metrics.out").write_text(json.dumps({**data, **changes}))

    def gate(self, rc):
        return self.call(op="canary", rc=rc)

    def ready(self, minutes=31):
        """Canary đã qua cửa sổ, số đo đúng ngưỡng (biên: bằng ngưỡng vẫn đạt)."""
        a, installed = self.open_canary()
        started = self.age(minutes)
        self.metrics(installed["subject"]["digest"], started)
        return a, installed, started

    def restart(self):
        """Canary mới cho bản B sau một lần quay lui, đã qua cửa sổ."""
        self.start()
        return self.age(31)

    def assert_unchanged(self, rc, named):
        ledger, calls = self.ledger.read_bytes(), self.calls()
        self.assertIn(named, self.gate(rc))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))


class CanaryGateTest(CanaryGateFixture):
    """Cổng SLO `deploy canary` (SPEC-l4-canary §2.4, T-5256): chờ, giữ dưới L4, thăng cấp, quay lui; adapter giả."""

    def test_green_metrics_after_the_window_promote_the_canary(self):
        # S-802: L4, đủ cửa sổ, số đo đạt (đúng bằng ngưỡng) → `promoted`; current = bản mới, previous = bản cũ;
        # biên nhận thăng cấp lấy artifacts từ biên nhận cài trong `events`; sự kiện lát `deployed` chỉ lúc này.
        a, installed, started = self.ready()
        digest = installed["subject"]["digest"]
        before = len(self.calls())
        # Sổ ghi giờ tới từng giây: sang giây kế để `finished` của lần thăng cấp khác lần cài.
        while dt.datetime.now(dt.timezone.utc).replace(microsecond=0) <= xt._deploy_utc(installed["finished"]):
            time.sleep(0.05)
        with mock.patch.object(xt_slice, "append", wraps=xt_slice.append) as slices:
            out = self.gate(0)
        self.assertEqual((out["decision"], out["state"], out["reason"]), ("promote", "promoted", None))
        self.assertEqual(out["metrics"], {"requests": 1000, "errors": 15, "p95_ms": 300})
        self.assertEqual(self.calls()[before:], [f"metrics {digest}", f"shift 100 {digest}", "smoke", "digest"])
        self.assertEqual(self.modes()[-2:], ["smoke canary 100", "digest canary 100"])
        self.assertEqual((self.state / "live.bin").read_bytes(), b"B")
        self.assertIn("deployed", [c.args[3] for c in slices.call_args_list])
        doc = self.ledger_doc()
        slot = doc["envs"]["prod"]
        receipt = out["receipt"]
        self.assertEqual(slot["current"], receipt)
        self.assertEqual(
            (
                receipt["result"],
                receipt["served_digest"],
                receipt["previous_digest"],
                slot["previous"]["served_digest"],
            ),
            ("deployed", installed["served_digest"], a["served_digest"], a["served_digest"]),
        )
        self.assertEqual((receipt["artifacts"], receipt["subject"]), (installed["artifacts"], installed["subject"]))
        canary = slot["canary"]
        self.assertEqual(set(canary), xt_deploy.CANARY_FIELDS)  # số đo không vào object (D-742)
        self.assertEqual(
            (canary["state"], canary["percent"], canary["reason"], canary["started"], canary["decided"]),
            ("promoted", 100, None, started.isoformat(), receipt["finished"]),
        )
        self.assertEqual(doc["events"][-2:], [receipt, {"kind": "canary", "env": "prod", **canary, **out["metrics"]}])
        # `confirmed_after` theo `finished` của lần thăng cấp, không phải lần cài (AUD-HAR-769).
        when = xt_release_ops.confirmed_after(xt, self.repo, "prod", installed["served_digest"])
        self.assertEqual(when, xt._deploy_utc(receipt["finished"]))
        self.assertNotEqual(when, xt._deploy_utc(installed["finished"]))
        self.assertIn("không có canary đang chạy", self.gate(2))  # §4: lần hai sau `promoted`

    def test_canary_install_is_reported_as_canary_not_as_a_release(self):
        # AUD-HAR-769 (D-747): lần cài vào canary in trạng thái canary và không ghi sự kiện lát `deployed`.
        self.candidate(b"A")
        code, out, err = run_main("deploy", "run", "--env", "prod")
        self.assertEqual(code, 0, err)
        self.assertIn("prod: deployed — ", out)
        self.configure()
        self.candidate(b"B")
        with mock.patch.object(xt_slice, "append", wraps=xt_slice.append) as slices:
            code, out, err = run_main("deploy", "run", "--env", "prod")
        self.assertEqual(code, 0, err)
        self.assertIn("prod: canary 10% — chưa thăng cấp, quyết bằng `xt.py deploy canary --env prod`", out)
        self.assertEqual([c.args[3] for c in slices.call_args_list], ["artefact"])

    def test_red_metrics_roll_back_and_keep_the_old_version(self):
        # S-803: vượt p95 → `slo_p95`; vượt tỉ lệ lỗi → `slo_error`; bản cũ vẫn phục vụ; số đo vào sự kiện.
        a, installed, _ = self.ready()
        digest = installed["subject"]["digest"]
        for changes, reason in (({"p95_ms": 300.5}, "slo_p95"), ({"errors": 16}, "slo_error")):
            with self.subTest(reason=reason):
                self.metrics(digest, self.age(31) if reason == "slo_p95" else self.restart(), **changes)
                before = len(self.calls())
                out = self.gate(1)
                self.assertEqual((out["decision"], out["state"], out["reason"]), ("rollback", "rolled_back", reason))
                self.assertEqual(self.calls()[before:], [f"metrics {digest}", "rollback", "smoke", "digest"])
                self.assertEqual(self.modes()[-3:], RESTORED)
                self.assert_old_serves_alone()
                doc = self.ledger_doc()
                slot = doc["envs"]["prod"]
                self.assertEqual((slot["current"]["served_digest"], slot["unknown"]), (a["served_digest"], False))
                self.assertEqual((slot["canary"]["state"], slot["canary"]["reason"]), ("rolled_back", reason))
                self.assertEqual(
                    doc["events"][-1], {"kind": "canary", "env": "prod", **slot["canary"], **out["metrics"]}
                )
                self.assertEqual(out["receipt"]["result"], "rolled_back")
                when = xt_release_ops.confirmed_after(xt, self.repo, "prod", a["served_digest"])
                self.assertEqual(when, xt._deploy_utc(out["receipt"]["finished"]))

    def test_unreadable_metrics_roll_back_as_unknown(self):
        # S-804 (phần chạy lệnh; các hình sai khác ở `CanaryUnitTest`): exit ≠ 0, quá `XT_DEPLOY_TIMEOUT`, digest khác.
        self.ready()
        cases = (
            ("exit", lambda d, s: (self.metrics(d, s), (self.state / "metrics-fail").touch())),
            ("timeout", lambda d, s: (self.metrics(d, s), (self.state / "metrics-sleep").touch())),
            ("digest", lambda d, s: self.metrics("0" * 64, s)),
        )
        for index, (name, arrange) in enumerate(cases):
            with self.subTest(case=name):
                started = self.age(31) if index == 0 else self.restart()
                for flag in ("metrics-fail", "metrics-sleep"):
                    (self.state / flag).unlink(missing_ok=True)
                digest = self.ledger_doc()["envs"]["prod"]["canary"]["subject"]["digest"]
                arrange(digest, started)
                with mock.patch.dict(os.environ, {"XT_DEPLOY_TIMEOUT": "2"}):
                    out = self.gate(1)
                self.assertEqual(
                    (out["state"], out["reason"], out["metrics"]), ("rolled_back", "unknown_metrics", None)
                )
                event = self.ledger_doc()["events"][-1]
                self.assertEqual((event["reason"], "requests" in event), ("unknown_metrics", False))

    def test_before_the_window_the_gate_waits_without_authority_or_writes(self):
        # S-805: chưa đủ cửa sổ → `wait`, exit 0, sổ và đích không đổi; không cần quyền production (chỉ đọc).
        self.open_canary()
        head = self.git("rev-parse", "HEAD")
        routes = json.loads(self.fixture_routes.read_text())
        del routes[f"contents/docs/autopilot/PLAN.md?ref={head}"]
        self.fixture_routes.write_text(json.dumps(routes))
        ledger, calls = self.ledger.read_bytes(), self.calls()
        out = self.gate(0)
        self.assertEqual((out["decision"], out["state"], out["receipt"]), ("wait", "canary", None))
        code, text, _ = run_main("deploy", "canary", "--env", "prod")
        self.assertEqual((code, "chưa đủ cửa sổ" in text), (0, True))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))

    def test_expired_canary_rolls_back_without_reading_metrics(self):
        # S-806: quá 2 × cửa sổ mà chưa quyết → `expired`, không đọc số đo.
        a, installed, _ = self.ready(61)
        before = len(self.calls())
        code, text, err = run_main("deploy", "canary", "--env", "prod")
        self.assertEqual(code, 1, err)
        self.assertIn(f"prod: rolled_back (expired) — {xt.DEPLOY_LEDGER}", text)
        out = self.ledger_doc()["envs"]["prod"]["canary"]
        self.assertEqual((out["state"], out["reason"]), ("rolled_back", "expired"))
        self.assertEqual(self.calls()[before:], ["rollback", "smoke", "digest"])
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["current"]["served_digest"], a["served_digest"])

    def test_thresholds_changed_on_main_after_start_roll_back_as_unknown(self):
        # S-807: ngưỡng ở nhánh chính khác bản chụp lúc started → `unknown_metrics`, không đọc số đo, không dùng ngưỡng mới.
        self.ready()
        self.configure(canary_slo_p95_ms="400")
        self.publish_fixture()
        before = len(self.calls())
        out = self.gate(1)
        self.assertEqual((out["state"], out["reason"]), ("rolled_back", "unknown_metrics"))
        self.assertEqual(self.calls()[before:], ["rollback", "smoke", "digest"])
        self.assertEqual(self.ledger_doc()["envs"]["prod"]["canary"]["thresholds"], THRESHOLDS)

    def test_working_tree_thresholds_are_never_used(self):
        # S-808: nới ngưỡng trong cây làm việc (chưa merge) → không dùng; cổng cần checkout sạch như quyền production
        # (chặt hơn spec: từ chối thay vì lặng lẽ đọc nhánh chính). Ca được phép ở `test_green_metrics_…`.
        _, installed, started = self.ready()
        self.metrics(installed["subject"]["digest"], started, p95_ms=900)
        config = self.repo / "xt.yaml"
        committed = config.read_text()
        config.write_text(committed.replace("canary_slo_p95_ms: 300", "canary_slo_p95_ms: 1000"))
        self.assert_unchanged(2, "✗")
        config.write_text(committed)
        self.assertEqual(self.gate(1)["reason"], "slo_p95")

    def test_guarded_metrics_command_refuses_before_running_anything(self):
        # S-813 ở cổng: `canary_metrics_<E>` thuộc nhóm máy chặn → 126, không chạy gì, sổ không đổi.
        self.ready()
        self.configure(canary_metrics_prod="git push --force origin main")
        self.publish_fixture()
        self.assert_unchanged(126, "✗")

    def test_missing_production_authority_refuses_the_decision(self):
        # Phân quyền: thiếu grant hoặc HEAD ngoài nhánh chính → exit 2, không lệnh nào chạy (ca được phép: S-802).
        self.ready()
        head = self.git("rev-parse", "HEAD")
        valid = self.fixture_routes.read_text()
        for override, why in (
            ({f"contents/docs/autopilot/PLAN.md?ref={head}": None}, "grant"),
            ({f"compare/{head}...{head}": {"status": "diverged"}}, "nhánh chính"),
        ):
            with self.subTest(why=why):
                self.fixture_routes.write_text(json.dumps({**json.loads(valid), **override}))
                self.assert_unchanged(2, why)

    def test_below_l4_green_metrics_wait_for_a_human_and_red_metrics_still_roll_back(self):
        # S-814, §2.7: dưới L4 số đo xanh → không thăng cấp, in "cần người thăng cấp", sổ không đổi; đỏ → vẫn quay lui.
        _, installed, started = self.ready()
        self.configure(merge_autonomy="L3")
        self.publish_fixture()
        ledger, before = self.ledger.read_bytes(), len(self.calls())
        code, text, err = run_main("deploy", "canary", "--env", "prod")
        self.assertEqual(code, 0, err)
        self.assertIn("cần người thăng cấp", text)
        # D-750 (AUD-HAR-770): không có lệnh thăng cấp riêng — lời nhắc nêu đường duy nhất và hệ quả quá hạn.
        self.assertIn("nâng `merge_autonomy` lên L4 rồi gọi lại `xt.py deploy canary --env prod`", text)
        self.assertIn("`expired`", text)
        out = self.gate(0)
        self.assertEqual((out["decision"], out["state"], out["metrics"]["p95_ms"]), ("hold", "canary", 300))
        digest = installed["subject"]["digest"]
        self.assertEqual(self.calls()[before:], [f"metrics {digest}"] * 2)
        self.assertEqual(self.ledger.read_bytes(), ledger)
        self.metrics(digest, started, p95_ms=301)
        out = self.gate(1)
        self.assertEqual((out["state"], out["reason"]), ("rolled_back", "slo_p95"))


class CanaryPromotionTest(CanaryGateFixture):
    """Thăng cấp hỏng, bị ngắt hoặc quay lui sau khi đã chuyển 100% (tách khỏi `CanaryGateTest` để chia được shard)."""

    def test_failed_promotion_rolls_back_with_the_reason(self):
        # §2.4 bước 4: `canary_shift` 100% hỏng → `shift_failed`; smoke sau thăng cấp hỏng → `smoke_failed`; bản cũ phục vụ.
        a, installed, _ = self.ready()
        digest = installed["subject"]["digest"]
        for flag, reason, tail in (
            ("shift-fail-100", "shift_failed", [f"shift 100 {digest}", "rollback", "smoke", "digest"]),
            ("unhealthy-100", "smoke_failed", [f"shift 100 {digest}", "smoke", "rollback", "smoke", "digest"]),
        ):
            with self.subTest(reason=reason):
                started = self.age(31) if reason == "shift_failed" else self.restart()
                self.metrics(digest, started)
                (self.state / flag).touch()
                before = len(self.calls())
                out = self.gate(1)
                (self.state / flag).unlink()
                self.assertEqual((out["decision"], out["state"], out["reason"]), ("promote", "rolled_back", reason))
                self.assertEqual(self.calls()[before:], [f"metrics {digest}", *tail])
                slot = self.ledger_doc()["envs"]["prod"]
                self.assertEqual(
                    (slot["current"]["served_digest"], slot["canary"]["percent"]), (a["served_digest"], 10)
                )

    def test_promotion_rechecks_the_go_signature_before_the_full_shift(self):
        # AUD-HAR-801 ở thăng cấp: chữ ký GO trên remote thành NO-GO trong cửa sổ → không chạy `canary_shift` 100%, quay
        # lui `shift_failed`, bản cũ phục vụ. Ca được phép: `test_green_metrics_after_the_window_promote_the_canary`.
        a, installed, _ = self.ready()
        head = self.git("rev-parse", "HEAD")
        key = f"contents/{self.sign}?ref={head}"
        routes = json.loads(self.fixture_routes.read_text())
        text = base64.b64decode(routes[key]["content"]).decode().replace("| GO |", "| NO-GO |")
        routes[key]["content"] = base64.b64encode(text.encode()).decode()
        self.fixture_routes.write_text(json.dumps(routes))
        before = len(self.calls())
        out = self.gate(1)
        self.assertEqual((out["decision"], out["state"], out["reason"]), ("promote", "rolled_back", "shift_failed"))
        self.assertEqual(
            self.calls()[before:], [f"metrics {installed['subject']['digest']}", "rollback", "smoke", "digest"]
        )
        self.assertEqual((self.state / "live.bin").read_bytes(), b"A", a)
        # AUD-HAR-811 (c): kiểm quyền hỏng nên `canary_shift` không chạy → biên nhận không khai mã thoát của lệnh đó.
        self.assertIsNone(self.ledger_doc()["events"][-2]["deploy"]["exit_code"])
        self.assertEqual(xt._deploy_receipt_problem(self.ledger_doc()["events"][-2]), "")

    def test_rollback_after_the_full_shift_gets_the_percent_the_traffic_is_at(self):
        # AUD-HAR-811 (b): `canary_shift` 100% đã đạt rồi smoke hỏng → mọi `rollback_E` của canary này nhận 100, cả lần
        # lùi ngay trong `deploy canary` lẫn `deploy rollback` gọi lại sau khi lần đó hỏng; `percent` của sổ vẫn là 10.
        self.ready()
        (self.state / "break-100").touch()
        before = len(self.modes())
        self.assertEqual(self.gate(1)["state"], "rollback_failed")
        self.assertIn("rollback canary 100", self.modes()[before:])
        canary = self.ledger_doc()["envs"]["prod"]["canary"]
        self.assertEqual((canary["percent"], canary["served_percent"]), (10, 100))
        (self.state / "smoke-fail").unlink()
        self.publish_fixture()
        before = len(self.modes())
        self.assertEqual(self.call(op="rollback")["result"], "rolled_back")
        self.assertEqual(self.modes()[before:], ["rollback canary 100", "smoke - -", "digest - -"])

    def test_final_state_records_do_not_keep_served_percent(self):
        # AUD-HAR-876: `served_percent` chỉ sống khi đang canary; lùi tay xong thì sổ và sự kiện cuối không còn khoá.
        self.ready()
        (self.state / "break-100").touch()
        self.assertEqual(self.gate(1)["state"], "rollback_failed")
        (self.state / "smoke-fail").unlink()
        self.publish_fixture()
        self.assertEqual(self.call(op="rollback")["result"], "rolled_back")
        doc = self.ledger_doc()
        self.assertEqual(doc["envs"]["prod"]["canary"]["state"], "rolled_back")
        self.assertNotIn("served_percent", doc["envs"]["prod"]["canary"])
        self.assertNotIn("served_percent", doc["events"][-1])

    def test_interrupted_promotion_remembers_the_full_traffic(self):
        # AUD-HAR-879: ngắt sau khi `canary_shift` 100% exit 0, trước `_gate_record`: sổ đã ghi `served_percent` nên
        # `deploy rollback` gọi lại nhận 100, không phải phần cấu hình.
        self.ready()
        (self.state / "break-100").touch()
        with mock.patch.object(xt, "_dev_restore", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.gate(1)
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["canary"]["state"], slot["canary"]["served_percent"]), ("canary", 100))
        (self.state / "smoke-fail").unlink()
        self.publish_fixture()
        before = len(self.modes())
        self.assertEqual(self.call(op="rollback")["result"], "rolled_back")
        self.assertEqual(self.modes()[before:], ["rollback canary 100", "smoke - -", "digest - -"])

    def test_ledger_error_after_the_full_shift_still_runs_smoke_and_rollback(self):
        # AUD-HAR-893: ghi `served_percent` hỏng (OSError) sau shift 100% không được dừng trước smoke/quay lui; lần lùi
        # ngay vẫn nhận 100 qua `canary_env`.
        self.ready()
        (self.state / "break-100").touch()

        def broken(*_args):
            def fail():
                raise OSError("disk full")

            return fail

        before = len(self.modes())
        with mock.patch.object(xt_deploy, "_served_marker", broken):
            code, out, err = run_main("deploy", "canary", "--env", "prod", "--json")
        self.assertEqual((code, json.loads(out)["state"]), (1, "rollback_failed"), err)
        self.assertIn("không ghi được served_percent", err)  # lỗi bị nuốt vẫn hiện một dòng cảnh báo
        modes = self.modes()[before:]
        self.assertIn("smoke - -", modes)
        self.assertIn("rollback canary 100", modes)

    def test_unwritable_stderr_does_not_stop_the_flow_after_the_full_shift(self):
        # Rà độc lập 3.43.0 (F1): lệnh in cảnh báo cũng có thể lỗi (stderr đầy/đóng) — không được dừng trước
        # smoke/quay lui, nếu không production ở 100% trên bản chưa xác nhận.
        self.ready()
        (self.state / "break-100").touch()

        class Dead:
            def write(self, *_a):
                raise OSError("no space left on device")

            def flush(self):
                raise OSError("no space left on device")

        def broken(*_args):
            def fail():
                raise OSError("disk full")

            return fail

        before = len(self.modes())
        out = io.StringIO()
        with (
            mock.patch.object(xt_deploy, "_served_marker", broken),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(Dead()),
        ):
            code = xt.main(["deploy", "canary", "--env", "prod", "--json"])
        self.assertEqual((code, json.loads(out.getvalue())["state"]), (1, "rollback_failed"))
        modes = self.modes()[before:]
        self.assertIn("smoke - -", modes)
        self.assertIn("rollback canary 100", modes)

    def test_rollback_keeps_the_configured_percent_when_the_full_shift_failed(self):
        # Shift 100% hỏng → lưu lượng không chắc ở 100: giữ `canary_percent` như SPEC; sổ không thêm trường.
        self.ready()
        (self.state / "shift-fail-100").touch()
        (self.state / "smoke-fail").touch()
        before = len(self.modes())
        self.assertEqual(self.gate(1)["state"], "rollback_failed")
        self.assertIn("rollback canary 10", self.modes()[before:])
        self.assertNotIn("served_percent", self.ledger_doc()["envs"]["prod"]["canary"])

    def test_failed_rollback_blocks_and_keeps_the_canary_open(self):
        # Quay lui hỏng sau thăng cấp hỏng: `unknown`, blocked; canary giữ `canary` (không lặng lẽ ghi `rolled_back`),
        # lần gọi sau exit 2 trỏ `deploy rollback`.
        self.ready()
        (self.state / "break-100").touch()
        out = self.gate(1)
        self.assertEqual((out["state"], out["reason"]), ("rollback_failed", "smoke_failed"))
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["current"], slot["unknown"], slot["canary"]["state"]), (None, True, "canary"))
        self.assertTrue(xt.read_state(self.repo)["blocked"])
        self.assertNotEqual(self.ledger_doc()["events"][-1].get("kind"), "canary")
        self.publish_fixture()
        self.assertIn("chưa rõ bản đang phục vụ", self.gate(2))

    def test_gate_refuses_without_a_running_canary_and_waits_for_the_lock(self):
        # Không có canary (kể cả `dev`) → exit 2; ca đồng thời: lần khác đang giữ khoá điều phối → exit 2, sổ không đổi.
        self.serving()
        self.assertIn("không có canary đang chạy", self.call("dev", op="canary", rc=2))
        self.assertIn("không có canary đang chạy", self.gate(2))
        self.configure()
        self.start()
        with xt._dev_lock(self.repo, "prod"):
            self.assert_unchanged(2, "✗")


class CanaryUnitTest(TestCase):
    def test_settings_parse_bounds_and_reject_bad_values(self):
        got = xt_deploy.canary_config(xt, "prod", {**UNIT, "canary_percent": "50", "canary_window_minutes": "1440"}, {})
        self.assertEqual(
            got,
            {
                "percent": 50,
                "window_minutes": 1440,
                "thresholds": THRESHOLDS,
                "shift": "python3 shift.py",
                "metrics": "python3 shift.py metrics",
            },
        )
        self.assertEqual(
            xt_deploy.canary_config(xt, "prod", {**UNIT, "canary_slo_p95_ms": "0.5"}, {})["thresholds"]["p95_ms"], 0.5
        )
        bad = [
            ("canary_percent", "0"),
            ("canary_percent", "51"),
            ("canary_percent", "10.5"),
            ("canary_percent", "abc"),
            ("canary_percent", "nan"),
            ("canary_percent", "-5"),
            ("canary_percent", "1e1"),
            ("canary_percent", "010"),
            ("canary_window_minutes", "0"),
            ("canary_window_minutes", "1441"),
            ("canary_slo_p95_ms", "0"),
            ("canary_slo_p95_ms", "inf"),
            ("canary_slo_error_pct", "0"),
            ("canary_slo_error_pct", "100.5"),
            ("canary_slo_min_requests", "0"),
            ("canary_slo_min_requests", "1.5"),
            ("canary_shift_prod", ""),
            ("canary_metrics_prod", "true"),
        ]
        for key in KEYS:
            if key not in ("merge_autonomy", "canary_envs"):
                bad.append((key, None))
        for key, value in bad:
            with self.subTest(key=key, value=value):
                config = {k: v for k, v in {**UNIT, key: value}.items() if v is not None}
                with self.assertRaisesRegex(xt.DeployError, key):
                    xt_deploy.canary_config(xt, "prod", config, {})
        self.assertEqual(
            xt_deploy.canary_config(xt, "prod", {**UNIT, "canary_slo_error_pct": "100"}, {})["thresholds"]["error_pct"],
            100,
        )

    def test_dev_and_unlisted_envs_skip_the_canary_keys(self):
        # S-816: env ngoài `canary_envs` không đọc khoá giá trị (kiểm tên ở D-744 vẫn chạy).
        config = {**UNIT, "deploy_envs": "dev prod edge"}
        config.pop("canary_percent")
        self.assertIsNone(xt_deploy.canary_config(xt, "edge", config, {}))
        self.assertIsNone(xt_deploy.canary_config(xt, "dev", {"canary_envs": ""}, {}))

    def test_empty_canary_envs_with_any_other_canary_key_refuses(self):
        # S-819 (D-746, AUD-HAR-766): trống/`~`/`null`/`[]` hay vắng `canary_envs` mà còn khoá canary khác — gồm tên gõ
        # sai và khoá theo env ngoài `canary_envs` — từ chối ở mọi env; không còn khoá nào thì như cũ (S-816).
        stray = (
            ("canary_percent", "10"),
            ("canary_window_minutes", "30"),
            ("canary_env", "prod"),
            ("canary-envs", "prod"),
            ("Canary_envs", "prod"),
            ("canary_shift_edge", "x"),
            ("canary_metrics_prod", "x"),
        )
        for empty in (None, "", "~", "null", "Null", "NULL", "[]", " ~ "):
            for key, value in stray:
                config = {"deploy_envs": "dev prod", key: value}
                if empty is not None:
                    config["canary_envs"] = empty
                for env in ("prod", "dev"):
                    with self.subTest(empty=empty, key=key, env=env):
                        with self.assertRaisesRegex(xt.DeployError, f"còn khoá {key} — xoá mọi khoá canary_"):
                            xt_deploy.canary_config(xt, env, config, {})
            with self.subTest(empty=empty, stray=None):
                config = {"deploy_envs": "dev prod"}
                if empty is not None:
                    config["canary_envs"] = empty
                self.assertIsNone(xt_deploy.canary_config(xt, "prod", config, {}))
        self.assertIsNone(xt_deploy.canary_config(xt, "prod", {"deploy_envs": "dev prod", "canaryish": "x"}, {}))

    def test_per_env_canary_commands_outside_canary_envs_refuse(self):
        # S-819 (AUD-HAR-803): `canary_envs: prod` kèm `canary_shift_edge`/`canary_metrics_edge` (edge thuộc
        # `deploy_envs`) → từ chối ở mọi env, không để `deploy run --env edge` lên thẳng 100%. Ca được phép: khoá của prod.
        config = {**UNIT, "deploy_envs": "dev prod edge"}
        for key in ("canary_shift_edge", "canary_metrics_edge", "canary_shift_dev", "canary_metrics_stage"):
            for env in ("edge", "prod", "dev"):
                with self.subTest(key=key, env=env):
                    with self.assertRaisesRegex(xt.DeployError, f"{key}.*không thuộc `canary_envs`"):
                        xt_deploy.canary_config(xt, env, {**config, key: "x"}, {})
        self.assertIsNone(xt_deploy.canary_config(xt, "edge", config, {}))
        two = {**config, "canary_envs": "prod edge", "canary_shift_edge": "x", "canary_metrics_edge": "y"}
        self.assertEqual(xt_deploy.canary_config(xt, "edge", two, {})["shift"], "x")

    def test_promoted_canary_holds_the_full_traffic(self):
        # D-742: `percent` là 1…50 khi đang canary và các trạng thái lùi, đúng 100 khi `promoted`.
        base = {
            "state": "canary",
            "subject": {"head": "a" * 40, "content": "b" * 64, "digest": "c" * 64},
            "percent": 10,
            "window_minutes": 30,
            "started": "2026-12-06T00:00:00+00:00",
            "decided": None,
            "reason": None,
            "by": None,
            "thresholds": THRESHOLDS,
        }
        self.assertEqual(xt_deploy.canary_problem(xt, base), "")
        promoted = {**base, "state": "promoted", "percent": 100, "decided": base["started"]}
        self.assertEqual(xt_deploy.canary_problem(xt, promoted), "")
        self.assertEqual(xt_deploy.canary_problem(xt, {**base, "served_percent": 100}), "")  # AUD-HAR-811
        self.assertIn("served_percent", xt_deploy.canary_problem(xt, {**base, "served_percent": 10}))
        for bad in (100.0, "100", True, None):  # AUD-HAR-875: chỉ số nguyên 100, như các trường số khác
            with self.subTest(served_percent=bad):
                self.assertIn("served_percent", xt_deploy.canary_problem(xt, {**base, "served_percent": bad}))
        stuck = {**base, "state": "halt_failed", "decided": base["started"], "served_percent": 100}
        self.assertEqual(xt_deploy.canary_problem(xt, stuck), "")  # AUD-HAR-1060: halt hỏng giữ phần đang phục vụ
        for state in ("promoted", "rolled_back", "halted"):  # AUD-HAR-876: khoá bỏ khi bản mới không còn nhận một phần
            with self.subTest(state=state):
                done = {**base, "state": state, "percent": 100 if state == "promoted" else 10, "served_percent": 100}
                done["decided"] = base["started"]
                done["reason"] = "manual" if state == "rolled_back" else None
                self.assertIn("served_percent", xt_deploy.canary_problem(xt, done))
        self.assertIn("đúng các trường", xt_deploy.canary_problem(xt, {**base, "extra": 1}))
        self.assertEqual(
            xt_deploy.rollback_env(xt, {"canary": {**base, "served_percent": 100}})["XT_CANARY_PERCENT"], "100"
        )
        for state, percent in (("promoted", 10), ("canary", 100), ("rolled_back", 100), ("promoted", 101)):
            with self.subTest(state=state, percent=percent):
                self.assertIn("percent", xt_deploy.canary_problem(xt, {**base, "state": state, "percent": percent}))
        self.assertIn("window_minutes", xt_deploy.canary_problem(xt, {**base, "window_minutes": 0}))

    def test_shift_counts_a_failed_authority_recheck_as_a_failed_shift(self):
        # Quyền bị thu giữa bước cài và bước chuyển lưu lượng → không chạy `canary_shift`, trả None (lệnh không chạy; không phải mã thoát,
        # AUD-HAR-811) để quay lui; `None != 0` nên `deploy run` và thăng cấp vẫn coi là hỏng.
        driver = mock.Mock()
        for error in (xt.DeployError("grant"), ValueError("grant"), OSError("network")):
            with self.subTest(error=type(error).__name__):
                driver.before_effect.side_effect = error
                self.assertEqual(xt_deploy._canary_shift(xt, driver, {"percent": 10, "shift": "x"}), None)
        driver.run.assert_not_called()
        driver.before_effect.assert_called_with("deploy")  # "deploy": cổng kiểm cả chữ ký GO (AUD-HAR-801)

    def test_rollback_plan_targets_the_serving_version_for_every_ledger_shape(self):
        # 🔴 AUD-HAR-800, bộ sinh biến thể quanh R1b/R2: mọi tổ hợp current/previous/trạng thái canary. Đang canary →
        # lùi về bản cũ đang phục vụ (`current`, hoặc `previous` khi lần lùi trước hỏng), không bao giờ về bản cũ hơn
        # hay về chính bản canary, không cần `previous`; còn lại giữ luật cũ.
        def receipt(name):
            return {"env": "prod", "result": "deployed", "subject": {"n": name}, "artifacts": [{"path": name}]}

        z, a = receipt("Z"), receipt("A")
        install = receipt("B")
        for current, previous, state in itertools.product((a, None), (z, a, None), (*xt_deploy.CANARY_STATES, None)):
            canary = None if state is None else {**RUNNING, "state": state, "subject": install["subject"]}
            slot = {"current": current, "previous": previous, "unknown": current is None, "canary": canary}
            ledger = {"events": [install]}
            # `halt_failed` (T-5750): halt không gọi lại được, bản mới có thể còn nhận lưu lượng → lùi như đang canary.
            open_ = state in xt_deploy.CANARY_OPEN
            with self.subTest(current=current, previous=previous, state=state):
                if open_ and current is None and previous is None:
                    with self.assertRaisesRegex(xt.DeployError, "không còn bản cũ"):
                        xt_deploy.rollback_plan(xt, "prod", ledger, slot)
                    continue
                if not open_ and previous is None:
                    with self.assertRaisesRegex(xt.DeployError, "chưa có bản prod trước"):
                        xt_deploy.rollback_plan(xt, "prod", ledger, slot)
                    continue
                subject, artifacts, target, after = xt_deploy.rollback_plan(xt, "prod", ledger, slot)
                if open_:
                    self.assertIs(target, current or previous)
                    self.assertEqual((subject, artifacts), (install["subject"], install["artifacts"]))
                    self.assertEqual(after, previous if current else None)
                    self.assertEqual(
                        xt_deploy.rollback_env(xt, slot), {"XT_DEPLOY_MODE": "canary", "XT_CANARY_PERCENT": "10"}
                    )
                else:
                    source = current or previous
                    self.assertEqual(
                        (subject, artifacts, target, after), (source["subject"], source["artifacts"], previous, current)
                    )
                    self.assertEqual(xt_deploy.rollback_env(xt, slot), {})
        events = xt_deploy.rollback_events(xt, "prod", {"canary": RUNNING}, {"result": "rollback_failed"})
        self.assertEqual(events, [{"result": "rollback_failed"}])  # lùi hỏng: canary vẫn mở để gọi lại


STARTED = dt.datetime(2026, 12, 6, 0, 0, tzinfo=dt.timezone.utc)
RUNNING = {
    "state": "canary",
    "subject": {"head": "a" * 40, "content": "b" * 64, "digest": "c" * 64},
    "percent": 10,
    "window_minutes": 30,
    "started": STARTED.isoformat(),
    "decided": None,
    "reason": None,
    "by": None,
    "thresholds": THRESHOLDS,
}


def observed(**changes):
    window = {"from": STARTED.isoformat(), "to": (STARTED + dt.timedelta(minutes=30)).isoformat()}
    return {"digest": "c" * 64, "requests": 1000, "errors": 15, "p95_ms": 300, "window": window, **changes}


class FakeDriver:
    """Driver tối thiểu cho `_read_metrics`/`_verdict`: `run` in `output` ra sink và trả `rc`."""

    environment = "prod"
    env_pass = ()
    base = Path(xt.__file__).resolve().parent.parent
    state = Path("/nonexistent")

    def __init__(self, output=b"", rc=0):
        self.output, self.rc, self.commands = output, rc, []

    def run(self, argv, env, sink):
        self.commands.append((argv[-1], env["XT_DEPLOY_DIGEST"]))
        sink.write(self.output)
        return self.rc


class CanaryGateUnitTest(TestCase):
    """Phần thuần của cổng SLO (§2.4, §2.6): hình số đo, thứ tự quyết, hình sổ, giữ sự kiện."""

    def test_metrics_shape_window_and_volume(self):
        # S-804 và §4: mọi hình sai, cửa sổ ngoài/thiếu, ít yêu cầu, `requests` = 0, đơn vị khác → ValueError (`unknown`).
        now = STARTED + dt.timedelta(minutes=40)
        self.assertEqual(
            xt_deploy._checked_metrics(xt, observed(), RUNNING, now), {"requests": 1000, "errors": 15, "p95_ms": 300}
        )
        late = (STARTED + dt.timedelta(minutes=41)).isoformat()
        early = (STARTED - dt.timedelta(minutes=1)).isoformat()
        bad = (
            [],
            {},
            {**observed(), "p95_s": 0.3},
            {k: v for k, v in observed().items() if k != "p95_ms"},
            observed(digest="0" * 64),
            observed(window=None),
            observed(window={"from": STARTED.isoformat()}),
            observed(window={"from": "2026-12-06T00:00:00", "to": late}),
            observed(window={"from": STARTED.isoformat(), "to": "ngày mai"}),
            observed(window={"from": early, "to": (STARTED + dt.timedelta(minutes=30)).isoformat()}),
            observed(window={"from": STARTED.isoformat(), "to": late}),
            observed(window={"from": STARTED.isoformat(), "to": (STARTED + dt.timedelta(minutes=29)).isoformat()}),
            observed(requests=99),
            observed(requests=0, errors=0),
            observed(errors=1001),
            observed(requests=True),
            observed(p95_ms=-1),
            observed(p95_ms="300"),
        )
        for data in bad:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    xt_deploy._checked_metrics(xt, data, RUNNING, now)

    def test_metrics_command_output_is_bounded_and_parsed(self):
        late = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=31)
        running = {**RUNNING, "started": late.replace(microsecond=0).isoformat()}
        good = json.dumps(
            observed(window={"from": running["started"], "to": dt.datetime.now(dt.timezone.utc).isoformat()})
        )
        driver = FakeDriver(good.encode())
        self.assertEqual(xt_deploy._read_metrics(xt, driver, "m", running)["requests"], 1000)
        self.assertEqual(driver.commands, [("m", "c" * 64)])
        for output, rc in (
            (good.encode(), 1),
            (good.encode(), 124),
            (b"{", 0),
            (b"", 0),
            (b"\xff", 0),
            (b"[" * 60000, 0),  # dưới trần byte nhưng quá sâu: RecursionError
            (b" " * xt_deploy.CANARY_OUTPUT_MAX + b"{}", 0),
        ):
            with self.subTest(output=output[:20], rc=rc):
                self.assertIsNone(xt_deploy._read_metrics(xt, FakeDriver(output, rc), "m", running))
        padded = good.encode().ljust(xt_deploy.CANARY_OUTPUT_MAX)
        self.assertIsNotNone(xt_deploy._read_metrics(xt, FakeDriver(padded), "m", running))

    def verdict(self, elapsed, config=None, **changes):
        late = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=31)
        running = {**RUNNING, "started": late.replace(microsecond=0).isoformat()}
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        data = observed(window={"from": running["started"], "to": now}, **changes)
        driver = FakeDriver(json.dumps(data).encode())
        return xt_deploy._verdict(xt, driver, running, UNIT if config is None else config, elapsed), driver

    def test_verdict_order_and_boundaries(self):
        # §2.4: đúng bằng ngưỡng là đạt; quá hạn đúng 2 × cửa sổ chưa quá hạn; khoá hỏng hay ngưỡng đổi → unknown, không
        # chạy lệnh số đo; `error_pct` so theo phần trăm của `errors/requests`.
        (reason, seen), _ = self.verdict(60.0)
        self.assertEqual((reason, seen), (None, {"requests": 1000, "errors": 15, "p95_ms": 300}))
        self.assertEqual(self.verdict(60.0, **{"p95_ms": 300.01})[0][0], "slo_p95")
        self.assertEqual(self.verdict(60.0, errors=16)[0][0], "slo_error")
        self.assertEqual(self.verdict(60.0, errors=16, p95_ms=301)[0][0], "slo_p95")
        self.assertEqual(self.verdict(60.0, digest="0" * 64)[0], ("unknown_metrics", None))
        for elapsed, config, reason in (
            (60.01, None, "expired"),
            (31, {**UNIT, "canary_slo_p95_ms": "300.5"}, "unknown_metrics"),
            (31, {**UNIT, "canary_slo_min_requests": "0"}, "unknown_metrics"),
        ):
            with self.subTest(elapsed=elapsed, reason=reason):
                (got, seen), driver = self.verdict(elapsed, config)
                self.assertEqual((got, seen, driver.commands), (reason, None, []))
        same = {**UNIT, "canary_slo_p95_ms": "300.0", "canary_slo_error_pct": "1.50"}  # cùng giá trị, khác cách viết
        self.assertEqual(self.verdict(31, same)[0][0], None)
        with self.assertRaises(xt.DevGuardDenied):
            self.verdict(31, {**UNIT, "canary_metrics_prod": "git push --force origin main"})

    def test_decision_shape_of_the_canary_object_and_events(self):
        # AUD-HAR-764: `decided` null đúng khi `canary`, không sớm hơn `started`; `reason` đúng khi `rolled_back`;
        # sự kiện không nhận env `dev`; số đo (D-742) chỉ ở sự kiện đã quyết, đủ ba trường hợp lệ.
        decided = (STARTED + dt.timedelta(minutes=31)).isoformat()
        rolled = {**RUNNING, "state": "rolled_back", "decided": decided, "reason": "slo_p95"}
        for good in (
            RUNNING,
            rolled,
            {**rolled, "decided": RUNNING["started"]},
            {**RUNNING, "state": "halted", "decided": decided},
        ):
            with self.subTest(good=good["state"]):
                self.assertEqual(xt_deploy.canary_problem(xt, good), "")
        for shape, why in (
            ({**RUNNING, "decided": decided}, "decided"),
            ({**rolled, "decided": None}, "decided"),
            ({**rolled, "decided": (STARTED - dt.timedelta(seconds=1)).isoformat()}, "decided"),
            ({**rolled, "reason": None}, "reason"),
            ({**RUNNING, "reason": "slo_p95"}, "reason"),
            ({**rolled, "state": "promoted", "percent": 100}, "reason"),
        ):
            with self.subTest(shape=shape):
                self.assertIn(why, xt_deploy.canary_problem(xt, shape))
        metrics = {"requests": 1000, "errors": 15, "p95_ms": 300}
        event = {"kind": "canary", "env": "prod", **rolled}
        self.assertEqual(xt_deploy.canary_event_problem(xt, {**event, **metrics}), "")
        self.assertEqual(xt_deploy.canary_event_problem(xt, event), "")
        for bad, why in (
            ({**event, "env": "dev"}, "dev"),
            ({**event, "requests": 1000}, "vắng cả ba"),
            ({**event, **metrics, "errors": 1001}, "vắng cả ba"),
            ({**event, **metrics, "p95_ms": float("nan")}, "vắng cả ba"),
            ({"kind": "canary", "env": "prod", **RUNNING, **metrics}, "đã quyết"),
            ({**event, **metrics, "reason": "slow"}, "reason"),
        ):
            with self.subTest(bad=bad):
                self.assertIn(why, xt_deploy.canary_event_problem(xt, bad))

    def test_running_canary_entries_survive_the_event_cap(self):
        # §2.6: giữ 50 sự kiện mới nhất, nhưng biên nhận cài và sự kiện mở của canary đang chạy không bị cắt.
        install = {"env": "prod", "result": "deployed", "subject": RUNNING["subject"], "finished": "t"}
        opened = {"kind": "canary", "env": "prod", **RUNNING}
        other = {"env": "dev", "result": "deployed", "subject": RUNNING["subject"]}
        stale = {**install, "result": "rolled_back"}
        old_open = {**opened, "started": "2026-12-05T00:00:00+00:00"}
        noise = [{"env": "dev", "result": "deployed", "subject": {"n": n}} for n in range(50)]
        ledger = {
            "envs": {"prod": {"canary": RUNNING}},
            "events": [stale, old_open, other, install, opened, *noise[:-1]],
        }
        kept = xt_deploy.keep_events(xt, ledger, noise[-1:])
        self.assertEqual(kept, [install, opened, *noise])
        ledger["envs"]["prod"]["canary"] = {**RUNNING, "state": "promoted"}
        self.assertEqual(xt_deploy.keep_events(xt, ledger, noise[-1:]), noise)
        self.assertEqual(xt_deploy.keep_events(xt, {"envs": {}, "events": [install]}, [opened]), [install, opened])

    def test_promotion_reads_the_install_receipt_from_events(self):
        # Thăng cấp lấy biên nhận cài bản canary từ `events`: bỏ sự kiện canary, env khác, kết quả khác, bản khác.
        install = {"env": "prod", "result": "deployed", "subject": RUNNING["subject"], "finished": "t"}
        events = [
            install,
            {**install, "env": "dev"},
            {**install, "result": "rolled_back"},
            {**install, "subject": {"n": 1}},
            {"kind": "canary", "env": "prod", **RUNNING},
        ]
        self.assertEqual(xt_deploy._installed(xt, {"events": events}, "prod", RUNNING), install)
        with self.assertRaisesRegex(xt.DeployError, "không còn biên nhận cài"):
            xt_deploy._installed(xt, {"events": events[1:]}, "prod", RUNNING)

    def test_change_failure_counts_promotion_and_rollback_not_the_canary_install(self):
        # AUD-HAR-769: biên nhận cài bản canary (ngay sau là sự kiện `state: canary` cùng bản) không phải một lần phát hành.
        now = dt.datetime(2026, 12, 6, tzinfo=dt.timezone.utc)

        def at(days, result="deployed", subject=None):
            when = (now - dt.timedelta(days=days)).isoformat()
            return {"env": "prod", "result": result, "finished": when, "subject": subject or {"n": days}}

        opened = {"kind": "canary", "env": "prod", **RUNNING}
        install = at(1, subject=RUNNING["subject"])
        other = {**opened, "subject": {"n": 0}}
        receipts = [at(40), install, opened, at(1, "rolled_back", RUNNING["subject"]), at(2), other]
        self.assertEqual(xt_flow.change_failure(receipts, now), (0.5, 0.0, ""))
        # AUD-HAR-1060: biên nhận `rollback_failed` (vd. của `halt_failed`) cũng là một lần đổi hỏng.
        failed = [at(40), at(2), at(1, "rollback_failed")]
        self.assertEqual(xt_flow.change_failure(failed, now), (0.5, 0.0, ""))
        self.assertEqual(xt_flow._releases([install, {**opened, "state": "promoted"}]), [install])


class CanaryFullTrialTest(CanaryFixture):
    """Thử trọn vòng canary bằng adapter giả qua CLI `xt.py deploy` (T-5258 của PLAN-l4-canary, làm ở T-5751): đạt →
    `promoted`; SLO vượt → tự quay lui; số đo không đọc được → không thăng cấp, quay lui; kill switch giữa chừng →
    `halted`, rồi `halt_failed`. Cuối cùng khối `autonomy` của `xt_flow` đọc lại can thiệp từ chính sổ đó. Mỗi bước ghi
    vào `self.trial` (lệnh, exit code, trạng thái canary) làm nguồn số cho `research/2026-12-18-canary-full-trial.md`."""

    def setUp(self):
        super().setUp()
        self.trial = []
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("XT_ACTOR", None)
        self.enterContext(mock.patch.object(xt, "agent_session", return_value=False))

    def step(self, scenario, rc, *argv):
        code, out, err = run_main("deploy", *argv, "--env", "prod")
        self.assertEqual(code, rc, f"{out}\n{err}")
        slot = self.ledger_doc()["envs"]["prod"]
        canary = slot["canary"] or {}
        current = slot["current"]
        self.trial.append(
            {
                "scenario": scenario,
                "cmd": " ".join(["xt.py", "deploy", *argv, "--env", "prod"]),
                "exit": code,
                "canary": {k: canary.get(k) for k in ("state", "reason", "by", "percent")},
                "current": current and current["served_digest"][:12],
                "unknown": slot["unknown"],
                "live": (self.state / "live.bin").read_bytes().decode(),
                "out": (out or err).strip().splitlines()[-1][:160],
            }
        )
        return canary

    def open(self, scenario, data):
        self.candidate(data)
        self.assertEqual(self.step(scenario, 0, "run")["state"], "canary")
        return self.ledger_doc()["envs"]["prod"]["canary"]["subject"]["digest"]

    def test_full_canary_loop_with_a_fake_adapter(self):
        a = self.serving()
        self.configure()
        # 1. Đạt cổng SLO (đúng bằng ngưỡng) sau cửa sổ → `promoted`; trước cửa sổ cổng chỉ chờ.
        digest = self.open("1-promote", b"B")
        self.assertEqual(self.step("1-promote", 0, "canary", "--json")["state"], "canary")
        CanaryGateFixture.metrics(self, digest, CanaryGateFixture.age(self, 31))
        self.assertEqual(self.step("1-promote", 0, "canary", "--json")["state"], "promoted")
        b = self.ledger_doc()["envs"]["prod"]["current"]["served_digest"]
        self.assertEqual(((self.state / "live.bin").read_bytes(), b == a["served_digest"]), (b"B", False))
        # 2. p95 vượt ngưỡng → tự quay lui `slo_p95`, B vẫn phục vụ.
        digest = self.open("2-slo", b"C")
        CanaryGateFixture.metrics(self, digest, CanaryGateFixture.age(self, 31), p95_ms=900)
        self.assertEqual(self.step("2-slo", 1, "canary", "--json")["reason"], "slo_p95")
        # 3. Số đo không đọc được → không thăng cấp, quay lui `unknown_metrics`.
        self.open("3-unknown", b"D")
        CanaryGateFixture.age(self, 31)
        (self.state / "metrics.out").write_text("không phải JSON")
        canary = self.step("3-unknown", 1, "canary", "--json")
        self.assertEqual((canary["state"], canary["reason"]), ("rolled_back", "unknown_metrics"))
        # 4. Kill switch giữa chừng → `halted` (người); rồi rollback hỏng → `halt_failed`, `unknown`, blocked.
        self.open("4-halt", b"E")
        self.assertEqual(self.step("4-halt", 0, "halt")["state"], "halted")
        self.open("4-halt-failed", b"F")
        CanaryHaltTest.with_rollback(self, "python3 adapter.py rollback; exit 1")
        self.assertEqual(self.step("4-halt-failed", 1, "halt")["state"], "halt_failed")
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["current"], slot["unknown"], slot["previous"]["served_digest"]), (None, True, b))
        self.assertTrue(xt.read_state(self.repo)["blocked"])
        self.assertEqual([s["live"] for s in self.trial], ["A", "A", "B", "B", "B", "B", "B", "B", "B", "B", "B"])
        # Bảng §3 của research/2026-12-18-canary-full-trial.md: exit, `canary.state`, `reason`, `by` từng bước (D-898).
        rows = [(s["exit"], s["canary"]["state"], s["canary"]["reason"], s["canary"]["by"]) for s in self.trial]
        opened, halted = (0, "canary", None, None), (0, "halted", None, "human")
        self.assertEqual(
            rows,
            [
                opened,
                opened,
                (0, "promoted", None, None),
                opened,
                (1, "rolled_back", "slo_p95", None),
                opened,
                (1, "rolled_back", "unknown_metrics", None),
                opened,
                halted,
                opened,
                (1, "halt_failed", None, "human"),
            ],
        )
        # Khối `autonomy` (chỉ tư vấn) đọc can thiệp từ chính sổ này.
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(xt_flow.main(["--project", str(self.repo), "--json"]), 0)
        self.autonomy = json.loads(out.getvalue())["autonomy"]
        self.assertEqual(
            self.autonomy["deploy_interventions"],
            {
                "window_days": 28,
                "interventions": 2,
                "by": {"human": 2, "agent": 0, "unrecorded": 0},
                "states": {"promoted": 1, "gate_rollback": 2, "manual_rollback": 0, "halted": 1, "halt_failed": 1},
            },
        )
