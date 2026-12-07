"""Lát đọc receipt triển khai (ADR-0077): CLI chỉ đọc và vân tay của ứng viên."""

import json
import os
import shlex
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_xt_cli import TmpRepoCase, run_main, xt

LEDGER = "docs/ops/DEPLOYS.json"
EMPTY = {"schema": 1, "envs": {}, "events": []}
EMPTY_STATUS = {**EMPTY, "metrics": {}}
HEAD = "a" * 40
DIGEST = "b" * 64
CONTENT = "c" * 64
AT = "2026-11-14T12:00:00+00:00"
STEP = {"cmd_sha256": "d" * 64, "exit_code": 0}
UNKNOWN = {"current": None, "previous": None, "unknown": True}
UNDEPLOYED = {**UNKNOWN, "unknown": False}


def receipt(env="dev", **changes):
    return {
        "env": env,
        "result": "deployed",
        "subject": {"head": HEAD, "content": CONTENT, "digest": DIGEST},
        "artifacts": [{"path": "dist/ứng-viên.tgz", "sha256": DIGEST}],
        "started": AT,
        "finished": AT,
        "deploy": STEP,
        "smoke": STEP,
        "served_digest": DIGEST,
        "rollback": None,
        "previous_digest": None,
        "url": "https://example.invalid/ứng-viên",
        "runner": {"kind": "local", "run_id": None, "run_url": None},
        "session": None,
        **changes,
    }


class DeployStatusTest(TmpRepoCase):
    def setUp(self):
        super().setUp()
        self.project = self.init_repo()
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.project)}))
        self.config = self.project / "xt.yaml"
        self.unexpected = self.project / "unexpected"
        command = f"touch {shlex.quote(str(self.unexpected))}"
        self.config.write_text(
            "deploy_envs: dev prod empty a123456789012345\n"
            f"deploy_dev: {command}\nsmoke_dev: {command}\n"
            f"digest_dev: {command}\nrollback_dev: {command}\n",
            encoding="utf-8",
        )
        self.ledger = self.project / LEDGER

    def write_ledger(self, data):
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        self.ledger.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def status_json(self, *args):
        rc, out, err = run_main("deploy", "status", "--json", *args)
        self.assertEqual((rc, err), (0, ""), out)
        return json.loads(out)

    def assert_error(self, expected, *args):
        rc, out, err = run_main("deploy", "status", "--json", *args)
        self.assertEqual((rc, out), (2, ""), err)
        self.assertIn(expected, err)
        self.assertEqual(len(err.splitlines()), 1, err)

    def test_missing_and_empty_ledgers_are_read_only(self):
        self.assertEqual(self.status_json(), EMPTY_STATUS)
        self.assertFalse(self.ledger.parent.exists())
        self.assertFalse((self.project / ".autopilot").exists())
        self.write_ledger(EMPTY)
        original = self.ledger.read_bytes()
        self.assertEqual(self.status_json("--env", "a123456789012345"), EMPTY_STATUS)
        rc, out, err = run_main("deploy", "status")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("Chưa có biên nhận", out)
        self.assertEqual(self.ledger.read_bytes(), original)

    def test_filter_limits_envs_and_events_without_executing_or_writing(self):
        dev = receipt()
        prod = receipt(
            "prod",
            result="rollback_failed",
            deploy={**STEP, "exit_code": 1},
            smoke=None,
            rollback={**STEP, "exit_code": -1},
            served_digest=None,
            previous_digest=CONTENT,
            url=None,
            runner={"kind": "ci", "run_id": 17, "run_url": "https://example.invalid/17"},
            session="phiên thử",
        )
        historic = receipt("old", runner={"kind": "ci", "run_id": "17", "run_url": None})
        envs = {
            "dev": {
                "current": dev,
                "previous": receipt(subject={**dev["subject"], "digest": CONTENT}, served_digest=CONTENT),
                "unknown": False,
            },
            "empty": UNDEPLOYED,
            "prod": UNKNOWN,
            "old": {**UNDEPLOYED, "current": historic},
        }
        data = {"schema": 1, "envs": envs, "events": [dev, prod, historic, dev]}
        self.write_ledger(data)
        original = self.ledger.read_bytes()
        original_mtime = self.ledger.stat().st_mtime_ns
        original_git = self.git("status", "--porcelain", "--untracked-files=all")
        status = self.status_json()
        self.assertEqual({key: status[key] for key in data}, data)
        self.assertEqual(set(status["metrics"]), set(envs))
        self.assertEqual(
            self.status_json("--env", "dev"),
            {
                "schema": 1,
                "envs": {"dev": envs["dev"]},
                "events": [dev, dev],
                "metrics": {"dev": status["metrics"]["dev"]},
            },
        )
        self.assertEqual(
            self.status_json("--env", "prod"),
            {"schema": 1, "envs": {"prod": UNKNOWN}, "events": [prod], "metrics": {"prod": status["metrics"]["prod"]}},
        )
        rc, out, err = run_main("deploy", "status")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn(f"dev: deployed {DIGEST}", out)
        self.assertIn("empty: chưa có biên nhận", out)
        self.assertIn("prod: chưa rõ bản đang phục vụ", out)
        self.assertEqual(self.ledger.read_bytes(), original)
        self.assertEqual(self.ledger.stat().st_mtime_ns, original_mtime)
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), original_git)
        self.assertFalse(self.unexpected.exists())
        self.assertFalse((self.project / ".autopilot").exists())

    def test_invalid_or_unconfigured_environment(self):
        for name in ("", "a123456789012345x", "Dev", "../x", "môi"):
            with self.subTest(name=name):
                self.assert_error("--env", "--env", name)
        self.assert_error("deploy_envs", "--env", "old")
        for content in ("", "deploy_envs:   \n", "deploy_envs: dev Prod\n"):
            with self.subTest(content=content):
                self.config.write_text(content, encoding="utf-8")
                self.assert_error("deploy_envs")
        self.config.unlink()
        self.assert_error("deploy_envs")

    def test_io_and_parse_errors_leave_ledger_in_place(self):
        self.ledger.mkdir(parents=True)
        self.assert_error(LEDGER)
        self.ledger.rmdir()
        for raw in (b"", b"{x", b"\xff", b"[" * 3000):
            with self.subTest(raw=raw[:10]):
                self.ledger.write_bytes(raw)
                self.assert_error(LEDGER)
                self.assertEqual(self.ledger.read_bytes(), raw)

    def test_config_read_errors_name_xt_yaml_even_with_debug(self):
        self.config.write_bytes(b"\xff")
        with unittest.mock.patch.dict(os.environ, {"XT_DEBUG": "1"}):
            self.assert_error("xt.yaml")
            with unittest.mock.patch.object(Path, "read_text", side_effect=PermissionError("I/O fixture")):
                self.assert_error("xt.yaml")

    def test_rejects_ledger_links_leaving_project(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        outside_ledger = outside / self.ledger.name
        outside_ledger.write_text(json.dumps(EMPTY), encoding="utf-8")
        self.ledger.parent.mkdir(parents=True)
        self.ledger.symlink_to(outside_ledger)
        self.assert_error(LEDGER)
        self.ledger.unlink()
        self.ledger.parent.rmdir()
        self.ledger.parent.symlink_to(outside, target_is_directory=True)
        self.assert_error(LEDGER)
        self.ledger.parent.unlink()
        self.ledger.parent.mkdir()
        self.ledger.symlink_to(self.ledger.name)
        self.assert_error(LEDGER)

    def test_rejects_bad_ledger_shapes(self):
        for data in (
            None,
            [],
            {**EMPTY, "schema": 2},
            {**EMPTY, "schema": True},
            {**EMPTY, "schema": 1.0},
            {**EMPTY, "envs": []},
            {**EMPTY, "events": {}},
            {**EMPTY, "unexpected": "do not print"},
            {**EMPTY, "envs": {"../x": UNKNOWN}},
            {**EMPTY, "envs": {"dev": 0}},
            {**EMPTY, "envs": {"dev": {**UNKNOWN, "unknown": 0}}},
            {**EMPTY, "envs": {"dev": {**UNKNOWN, "current": receipt()}}},
            {**EMPTY, "envs": {"dev": {**UNDEPLOYED, "current": receipt("prod")}}},
            {**EMPTY, "envs": {"dev": {**UNKNOWN, "previous": 0}}},
            {**EMPTY, "envs": {"dev": {"unknown": True, "current": None}}},
            {**EMPTY, "events": [None]},
        ):
            with self.subTest(data=data):
                self.write_ledger(data)
                self.assert_error(LEDGER, "--env", "prod")

    def test_rejects_bad_receipt_shapes(self):
        dev = receipt()
        changes = (
            {"env": "Dev"},
            {"env": 0},
            {"result": []},
            {"result": "OK"},
            {"subject": None},
            {"subject": {**dev["subject"], "head": 0}},
            {"subject": {**dev["subject"], "head": "a"}},
            {"subject": {**dev["subject"], "content": 0}},
            {"subject": {**dev["subject"], "digest": "b"}},
            {"subject": {**dev["subject"], "tree": "do not print"}},
            {"artifacts": None},
            {"artifacts": [None]},
            {"artifacts": [{"path": "dist/app", "sha256": DIGEST, "stdout": "do not print"}]},
            {"artifacts": [{"path": 0, "sha256": DIGEST}]},
            {"artifacts": [{"path": "dist/app", "sha256": True}]},
            {"deploy": None},
            {"deploy": {**STEP, "cmd_sha256": None}},
            {"deploy": {**STEP, "exit_code": False}},
            {"smoke": {}},
            {"rollback": {**STEP, "stdout": "do not print"}},
            {"started": "ngày mai"},
            {"finished": "2026-11-14T12:00:00"},
            {"finished": "2026-11-14T12:00:00+07:00"},
            {"started": 0},
            {"served_digest": 0},
            {"previous_digest": "x"},
            {"url": []},
            {"runner": 1},
            {"runner": {**dev["runner"], "stderr": "do not print"}},
            {"runner": {**dev["runner"], "kind": "remote"}},
            {"runner": {**dev["runner"], "run_id": True}},
            {"runner": {**dev["runner"], "run_url": 0}},
            {"session": 0},
            {"stdout": "do not print"},
        )
        for fields in changes:
            with self.subTest(fields=fields):
                self.write_ledger({**EMPTY, "events": [receipt(**fields)]})
                self.assert_error(LEDGER)

    def test_rejects_receipt_with_impossible_success_or_timestamps(self):
        for fields, expected in (
            ({"served_digest": None}, "`served_digest`"),
            ({"served_digest": CONTENT}, "`served_digest`"),
            ({"deploy": {**STEP, "exit_code": 1}}, "`deploy`"),
            ({"smoke": None}, "`smoke`"),
            ({"smoke": {**STEP, "exit_code": 1}}, "`smoke`"),
            # AUD-HAR-877: `exit_code: null` chỉ hợp lệ ở `deploy`, và chỉ khi lùi (SPEC-factory-deploy §5)
            ({"smoke": {**STEP, "exit_code": None}}, "`smoke` không hợp lệ"),
            (
                {"result": "rolled_back", "rollback": {**STEP, "exit_code": None}, "previous_digest": DIGEST},
                "`rollback` không hợp lệ",
            ),
            ({"result": "failed", "deploy": {**STEP, "exit_code": None}, "served_digest": None}, "`deploy`"),
            ({"rollback": STEP}, "`rollback`"),
            ({"finished": "2026-11-14T11:59:59Z"}, "`finished`"),
            # AUD-TEST-110: cùng múi +07:00, `started` = `finished` — chỉ luật UTC bắt được (luật thứ tự không thấy)
            ({"started": "2026-11-14T12:00:00+07:00", "finished": "2026-11-14T12:00:00+07:00"}, "ISO 8601 UTC"),
            ({"result": "rolled_back", "rollback": STEP, "previous_digest": CONTENT}, "`served_digest`"),
            ({"result": "rolled_back", "previous_digest": DIGEST}, "`rollback`"),
            ({"result": "rolled_back", "rollback": STEP}, "`previous_digest`"),
            ({"result": "rolled_back", "rollback": {**STEP, "exit_code": 1}, "previous_digest": DIGEST}, "`rollback`"),
            ({"result": "rollback_failed", "previous_digest": DIGEST}, "`rollback`"),
            ({"result": "failed", "previous_digest": DIGEST}, "`failed`"),
            ({"result": "failed", "rollback": STEP}, "`failed`"),
        ):
            with self.subTest(fields=fields):
                self.write_ledger({**EMPTY, "events": [receipt(**fields)]})
                self.assert_error(expected)

    def test_current_and_previous_must_be_confirmed_deployments(self):
        unconfirmed = receipt(result="failed", deploy={**STEP, "exit_code": 1}, served_digest=None)
        for field in ("current", "previous"):
            with self.subTest(field=field):
                self.write_ledger({**EMPTY, "envs": {"dev": {**UNDEPLOYED, field: unconfirmed}}})
                self.assert_error(f"envs.dev.{field}")

    def test_metrics_use_retained_events_grouped_by_environment(self):
        successful = receipt(finished="2026-11-14T12:00:02.500Z")
        rolled_back = receipt(
            result="rolled_back",
            deploy={**STEP, "exit_code": 1},
            rollback=STEP,
            previous_digest=CONTENT,
            served_digest=CONTENT,
            finished="2026-11-14T12:00:04+00:00",
        )
        self.write_ledger(
            {
                **EMPTY,
                "envs": {"dev": {**UNDEPLOYED, "current": successful}, "empty": UNDEPLOYED},
                "events": [successful, receipt("prod"), rolled_back],
            }
        )
        self.assertEqual(
            self.status_json()["metrics"],
            {
                "dev": {"runs": 2, "rollback_rate": 0.5, "durations_seconds": [2.5, 4.0]},
                "empty": {"runs": 0, "rollback_rate": 0.0, "durations_seconds": []},
                "prod": {"runs": 1, "rollback_rate": 0.0, "durations_seconds": [0.0]},
            },
        )
        self.assertEqual(
            self.status_json("--env", "dev")["metrics"],
            {
                "dev": {"runs": 2, "rollback_rate": 0.5, "durations_seconds": [2.5, 4.0]},
            },
        )

    def test_ledger_accepts_canary_slot_and_events_without_counting_them_as_runs(self):
        # T-5279 (SPEC-l4-canary §2.6): sổ nhận `envs.<E>.canary` (null hoặc object) và sự kiện `kind: canary`.
        decided = {**CANARY, "state": "rolled_back", "decided": AT, "reason": "slo_p95", "by": "agent"}
        data = {
            **EMPTY,
            "envs": {"prod": {**UNDEPLOYED, "canary": CANARY}, "dev": {**UNDEPLOYED, "canary": None}},
            "events": [receipt("prod"), {"kind": "canary", "env": "prod", **CANARY}, canary_event(**decided)],
        }
        self.write_ledger(data)
        status = self.status_json()
        self.assertEqual(status["envs"], data["envs"])
        self.assertEqual(status["metrics"]["prod"], {"runs": 1, "rollback_rate": 0.0, "durations_seconds": [0.0]})
        self.assertEqual(len(self.status_json("--env", "prod")["events"]), 3)
        rc, out, err = run_main("deploy", "status")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("prod: chưa có biên nhận", out)

    def test_rejects_bad_canary_slot_and_event_shapes(self):
        bad = (
            None,
            [],
            {**CANARY, "stdout": "do not print"},
            {**CANARY, "state": ["canary"]},
            {**CANARY, "state": "running"},
            {**CANARY, "subject": {"head": "a"}},
            {**CANARY, "percent": 0},
            {**CANARY, "percent": 51},
            {**CANARY, "percent": True},
            {**CANARY, "window_minutes": 1441},
            {**CANARY, "started": "2026-11-14T12:00:00"},
            {**CANARY, "decided": "ngày mai"},
            {**CANARY, "reason": "slow"},
            {**CANARY, "reason": ["slo_p95"]},
            {**CANARY, "by": "bot"},
            {**CANARY, "thresholds": None},
            {**CANARY, "thresholds": {**THRESHOLDS, "raw": 1}},
            {**CANARY, "thresholds": {**THRESHOLDS, "p95_ms": 0}},
            {**CANARY, "thresholds": {**THRESHOLDS, "p95_ms": True}},
            {**CANARY, "thresholds": {**THRESHOLDS, "p95_ms": float("inf")}},
            {**CANARY, "thresholds": {**THRESHOLDS, "error_pct": 100.5}},
            {**CANARY, "thresholds": {**THRESHOLDS, "error_pct": -1}},
            {**CANARY, "thresholds": {**THRESHOLDS, "min_requests": 0}},
            {**CANARY, "thresholds": {**THRESHOLDS, "min_requests": 1.5}},
        )
        for shape in bad[1:]:
            with self.subTest(slot=shape):
                self.write_ledger({**EMPTY, "envs": {"prod": {**UNDEPLOYED, "canary": shape}}})
                self.assert_error("envs.prod.canary")
        for shape in bad[2:]:
            with self.subTest(event=shape):
                self.write_ledger({**EMPTY, "events": [{"kind": "canary", "env": "prod", **shape}]})
                self.assert_error("events[0]")
        for event in (canary_event(env="Prod"), canary_event(env=None), {"kind": "canary", "env": "prod"}):
            with self.subTest(event=event):
                self.write_ledger({**EMPTY, "events": [event]})
                self.assert_error("events[0]")
        self.write_ledger({**EMPTY, "envs": {"prod": {**UNDEPLOYED, "canary": None, "extra": None}}})
        self.assert_error("envs.prod")

    def test_canary_keys_are_human_only(self):
        # SPEC-l4-canary §2.1: mọi khoá `canary_*` thuộc HARD_GATED_KEYS, kể cả khoá theo môi trường và khoá thêm sau
        # (`canary_slo_p99_ms`, AUD-HAR-754) — gác theo tiền tố, không theo danh sách tên.
        conf = (
            "canary_envs: prod\ncanary_percent: 10\ncanary_window_minutes: 30\ncanary_slo_p95_ms: 300\n"
            "canary_slo_error_pct: 1\ncanary_slo_min_requests: 100\ncanary_shift_prod: ./shift\n"
            "canary_metrics_prod: ./metrics\ncanary_slo_p99_ms: 9\nstage_approval: agent\ncanaryx: 1\n"
        )
        lines = xt._hard_key_lines(conf)
        self.assertEqual(
            [line.split("=")[0] for line in lines[:-1]], [ln.split(":")[0] for ln in conf.splitlines()[:9]]
        )
        self.assertEqual((len(lines), lines[-1], lines[6]), (10, "stage_approval=agent", "canary_shift_prod=./shift"))
        self.assertFalse(xt._hard_key_repeated(lines))
        self.assertTrue(xt._hard_key_repeated(xt._hard_key_lines("canary_shift_prod: a\ncanary_shift_prod: b\n")))
        self.assertFalse(xt._hard_key_repeated(xt._hard_key_lines("canary_shift_prod: a\ncanary_shift_edge: b\n")))

    def test_canary_and_halt_commands_refuse_until_implemented(self):
        for op in ("canary", "halt"):
            with self.subTest(op=op):
                rc, out, err = run_main("deploy", op, "--env", "prod")
                self.assertEqual((rc, out), (2, ""))
                self.assertIn(f"deploy {op}", err)


THRESHOLDS = {"p95_ms": 300, "error_pct": 1.5, "min_requests": 100}
CANARY = {
    "state": "canary",
    "subject": {"head": HEAD, "content": CONTENT, "digest": DIGEST},
    "percent": 10,
    "window_minutes": 30,
    "started": AT,
    "decided": None,
    "reason": None,
    "by": None,
    "thresholds": THRESHOLDS,
}


def canary_event(env="prod", **changes):
    return {"kind": "canary", "env": env, **CANARY, **changes}
