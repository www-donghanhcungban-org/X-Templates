"""Bậc canary của `deploy run` (SPEC-l4-canary §2.3, T-5255): lên một phần, ghi sổ, chưa thăng cấp; adapter giả."""

import datetime as dt
import json
import os
from pathlib import Path
import sys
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
        self.assertEqual((self.state / "live.bin").read_bytes(), b"A")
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

    def test_failed_restore_after_shift_blocks_without_a_canary_record(self):
        self.serving()
        self.configure()
        self.candidate(b"B")
        (self.state / "shift-break").touch()  # bậc hỏng và làm smoke của lần lùi hỏng theo
        self.assertEqual(self.call(rc=1)["result"], "rollback_failed")
        slot = self.ledger_doc()["envs"]["prod"]
        self.assertEqual((slot["current"], slot["unknown"]), (None, True))
        self.assertNotIn("canary", slot)
        self.assertNotEqual(self.ledger_doc()["events"][-1].get("kind"), "canary")
        self.assertTrue(xt.read_state(self.repo)["blocked"])

    def test_failed_install_rolls_back_before_any_shift(self):
        # §2.3 bước 2: smoke/digest hỏng → quay lui của SPEC-factory-deploy; không chạy `canary_shift`, không có canary.
        a = self.serving()
        self.configure()
        self.candidate(b"unhealthy")
        before = len(self.calls())
        self.assertEqual(self.call(rc=1)["served_digest"], a["served_digest"])
        self.assertEqual(self.calls()[before:], ["deploy", "smoke", "rollback", "smoke", "digest"])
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


class CanaryGateTest(CanaryFixture):
    """Cổng SLO `deploy canary` (SPEC-l4-canary §2.4, T-5256): chờ, giữ dưới L4, thăng cấp, quay lui; adapter giả."""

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

    def assert_unchanged(self, rc, named):
        ledger, calls = self.ledger.read_bytes(), self.calls()
        self.assertIn(named, self.gate(rc))
        self.assertEqual((self.ledger.read_bytes(), self.calls()), (ledger, calls))

    def test_green_metrics_after_the_window_promote_the_canary(self):
        # S-802: L4, đủ cửa sổ, số đo đạt (đúng bằng ngưỡng) → `promoted`; current = bản mới, previous = bản cũ;
        # biên nhận thăng cấp lấy artifacts từ biên nhận cài trong `events`; sự kiện lát `deployed` chỉ lúc này.
        a, installed, started = self.ready()
        digest = installed["subject"]["digest"]
        before = len(self.calls())
        with mock.patch.object(xt_slice, "append", wraps=xt_slice.append) as slices:
            out = self.gate(0)
        self.assertEqual((out["decision"], out["state"], out["reason"]), ("promote", "promoted", None))
        self.assertEqual(out["metrics"], {"requests": 1000, "errors": 15, "p95_ms": 300})
        self.assertEqual(self.calls()[before:], [f"metrics {digest}", f"shift 100 {digest}", "smoke", "digest"])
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
                self.assertEqual((self.state / "live.bin").read_bytes(), b"A")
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

    def restart(self):
        """Canary mới cho bản B sau một lần quay lui, đã qua cửa sổ."""
        self.start()
        return self.age(31)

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
        out = self.gate(0)
        self.assertEqual((out["decision"], out["state"], out["metrics"]["p95_ms"]), ("hold", "canary", 300))
        digest = installed["subject"]["digest"]
        self.assertEqual(self.calls()[before:], [f"metrics {digest}"] * 2)
        self.assertEqual(self.ledger.read_bytes(), ledger)
        self.metrics(digest, started, p95_ms=301)
        out = self.gate(1)
        self.assertEqual((out["state"], out["reason"]), ("rolled_back", "slo_p95"))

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
        for state, percent in (("promoted", 10), ("canary", 100), ("rolled_back", 100), ("promoted", 101)):
            with self.subTest(state=state, percent=percent):
                self.assertIn("percent", xt_deploy.canary_problem(xt, {**base, "state": state, "percent": percent}))
        self.assertIn("window_minutes", xt_deploy.canary_problem(xt, {**base, "window_minutes": 0}))

    def test_shift_counts_a_failed_authority_recheck_as_a_failed_shift(self):
        # Quyền bị thu giữa bước cài và bước chuyển lưu lượng → không chạy `canary_shift`, trả hỏng để quay lui.
        driver = mock.Mock()
        for error in (xt.DeployError("grant"), ValueError("grant"), OSError("network")):
            with self.subTest(error=type(error).__name__):
                driver.before_effect.side_effect = error
                self.assertEqual(xt_deploy._canary_shift(xt, driver, {"percent": 10, "shift": "x"}), 1)
        driver.run.assert_not_called()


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
        self.assertEqual(xt_flow._releases([install, {**opened, "state": "promoted"}]), [install])
