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

SHIFT = """import os, sys
from pathlib import Path
state = Path(os.environ['XT_DEPLOY_STATE'])
with (state / 'calls').open('a') as log:
    print('shift', os.environ['XT_CANARY_PERCENT'], os.environ['XT_DEPLOY_DIGEST'], file=log)
if (state / 'shift-break').exists():
    (state / 'smoke-fail').touch()
sys.exit(int((state / 'shift-fail').exists() or (state / 'shift-break').exists()))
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


class CanaryDeployTest(prod.ProductionFixture):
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
        self.assertEqual(xt_deploy.canary_problem(xt, {**base, "state": "promoted", "percent": 100}), "")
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
