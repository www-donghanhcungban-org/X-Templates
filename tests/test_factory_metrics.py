"""Ảnh chụp vòng đời phải dùng bằng chứng địa phương và giữ số thiếu là null."""

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import install
import xt
import xt_flow
from test_deploy_receipt import receipt
from test_flow import trial_config
from test_install import make_fake_src
from test_stage import approve, completed, ev, ledger


class FactoryMetricsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.tmp / "product"
        self.root.mkdir()
        self.args = argparse.Namespace(prs=None, release=None, package=None, merged_prs=None)
        self.enterContext(mock.patch.object(xt, "stage_agent_approval", side_effect=AssertionError("remote lookup")))

    def write(self, rel, value):
        p = self.root / rel
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(json.dumps(value), encoding="utf-8")
        return p

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=FactoryFixture", "-c", "user.email=test@example.invalid", *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()

    def snap(self):
        return xt_flow.report(self.root, self.args)

    def test_installer_copies_tools_but_minimal_framework_can_omit_them(self):
        src = make_fake_src(self.tmp)
        for present in (False, True):
            directory = self.tmp / str(present)
            directory.mkdir()
            optional = ["xt_flow.py", "xt_acceptance.py", "xt_adapter.py"]
            if present:
                for rel in optional:
                    (src / "scripts" / rel).write_text(rel, encoding="utf-8")
            with mock.patch.object(install, "SRC", src):
                install.install_framework(directory, "fixture")
            for rel in optional:
                self.assertEqual((directory / "scripts" / rel).exists(), present)

    def test_empty_and_completed_stage_do_not_infer_a_new_decision(self):
        blank = self.snap()
        self.assertEqual(blank["next"]["action"], "stage-init")
        metrics = blank["metrics"]
        for key in (
            "failed_gate_runs",
            "resolved_interventions",
            "pr_open_to_merge",
            "cost_usd_per_slice",
            "escaped_after_merge",
            "ever_conflicted_pr_rate",
        ):
            self.assertIsNone(metrics[key])
        self.write(xt.STAGE_LEDGER, completed())
        done = self.snap()
        self.assertEqual(done["next"]["action"], "cycle-completed")
        self.assertEqual(len(done["metrics"]["stage_submissions"]), 3)
        self.assertIsNone(done["metrics"]["stage_submissions"][0]["submit_to_decision_seconds"])

    def test_completed_stage_routes_by_configured_production_current_receipts(self):
        self.write(xt.STAGE_LEDGER, completed())
        config = self.root / "xt.yaml"
        confirmed = receipt("prod")
        current = {"current": confirmed, "previous": None, "unknown": False}
        log = {"schema": 1, "envs": {"prod": current}, "events": [confirmed]}
        self.write(xt.DEPLOY_LEDGER, log)
        config.write_text("deploy_envs: dev preview live\n", encoding="utf-8")
        self.assertEqual(self.snap()["next"]["action"], "cycle-completed")
        config.write_text("deploy_envs: dev prod production\n", encoding="utf-8")
        todo = self.snap()["next"]
        self.assertEqual((todo["action"], todo["owner"]), ("prepare-rollout", "coordinator"))
        self.assertIn("rollout-drill --env production", todo["reason"])
        # A historical success cannot identify the current service after a failed rollback.
        log["envs"]["production"] = {"current": None, "previous": receipt("production"), "unknown": True}
        self.write(xt.DEPLOY_LEDGER, log)
        recovery = self.snap()["next"]
        self.assertEqual((recovery["action"], recovery["owner"]), ("check-deployment-unknown", "coordinator"))
        self.assertIn("deploy status --env production --json", recovery["reason"])
        self.assertIn("Không khởi động deploy mới", recovery["reason"])
        self.assertEqual(xt_flow.compact_report(self.root, self.args)["next"], recovery)
        prod_long = receipt("production")
        log["envs"]["production"] = {**current, "current": prod_long}
        log["events"].append(prod_long)
        self.write(xt.DEPLOY_LEDGER, log)
        for names in ("prod", "production", "prod production"):
            config.write_text(f"deploy_envs: dev {names}\n", encoding="utf-8")
            step = self.snap()["next"]
            self.assertEqual((step["action"], step["owner"]), ("check-operations", "coordinator"))
            self.assertIn(names.replace(" ", ", "), step["reason"])
            self.assertIn("ops-check", step["reason"])

    def test_completed_stage_prioritizes_unknown_then_open_canary_over_new_rollout(self):
        self.write(xt.STAGE_LEDGER, completed())
        (self.root / "xt.yaml").write_text("deploy_envs: dev prod production\n", encoding="utf-8")
        old = receipt("production")
        canary = {
            "state": "canary",
            "subject": {**old["subject"], "head": "e" * 40},
            "percent": 10,
            "window_minutes": 30,
            "started": old["finished"],
            "decided": None,
            "reason": None,
            "by": None,
            "thresholds": {"p95_ms": 250, "error_pct": 1, "min_requests": 100},
        }
        log = {
            "schema": 1,
            "envs": {"production": {"current": old, "previous": None, "unknown": False, "canary": canary}},
            "events": [old, {"kind": "canary", "env": "production", **canary}],
        }
        self.write(xt.DEPLOY_LEDGER, log)
        step = self.snap()["next"]
        self.assertEqual((step["action"], step["owner"]), ("check-canary", "coordinator"))
        self.assertIn("deploy canary --env production --json", step["reason"])
        self.assertIn("wait/hold", step["reason"])
        self.assertIn("được cấp quyền", step["reason"])
        self.assertEqual(xt_flow.compact_report(self.root, self.args)["next"], step)
        # Unknown on another target overrides an open canary, irrespective of the configured order.
        log["envs"]["prod"] = {"current": None, "previous": None, "unknown": True}
        self.write(xt.DEPLOY_LEDGER, log)
        for names in ("prod production", "production prod"):
            (self.root / "xt.yaml").write_text(f"deploy_envs: dev {names}\n", encoding="utf-8")
            step = self.snap()["next"]
            self.assertEqual(step["action"], "check-deployment-unknown")
            self.assertIn("deploy status --env prod --json", step["reason"])
        # A terminal canary is no longer a pending decision; missing prod still needs preparation.
        log["envs"]["prod"]["unknown"] = False
        canary.update(state="promoted", percent=100, decided=old["finished"])
        self.write(xt.DEPLOY_LEDGER, log)
        self.assertEqual(self.snap()["next"]["action"], "prepare-rollout")

    def test_completed_stage_compares_current_receipt_with_bound_release_candidate(self):
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("dist/\n.autopilot/\n", encoding="utf-8")
        (self.root / "xt.yaml").write_text(
            "deploy_envs: dev prod production\nrelease_artifacts: dist/app.tgz\n", encoding="utf-8"
        )
        self.write(xt.STAGE_LEDGER, completed())
        self.write("dist/app.tgz", {"version": 2})
        old = receipt("production")
        other = receipt("prod")
        log = {
            "schema": 1,
            "envs": {
                r["env"]: {"current": r, "previous": None, "unknown": False} for r in (old, other)
            },
            "events": [old, other],
        }
        self.write(xt.DEPLOY_LEDGER, log)
        self.git("add", "-A")
        self.git("commit", "-m", "candidate")
        snapshot = xt.release_check(self.root, "BLUEPRINT.md", xt.AUDIT_STATUS_DEFAULT)
        p = self.tmp / "release.json"
        p.write_text(json.dumps(snapshot), encoding="utf-8")
        self.args.release = str(p)
        bound = xt_flow.bound_release(self.root, str(p))
        candidate = bound["reported_subject"]
        self.assertEqual(candidate, {k: snapshot["subject"][k] for k in ("head", "content", "digest")})
        self.assertEqual(bound["reported_tree"], "PASS")
        first = self.snap()["next"]
        self.assertEqual(first["action"], "check-deployment-drift")
        self.assertIn("ở prod không khớp", first["reason"])
        self.assertEqual(xt_flow.compact_report(self.root, self.args)["next"], first)

        # Receipt có thể đến từ SHA trước khi commit sổ, nhưng content/digest phải đúng.
        def matching(env):
            return receipt(env, subject={**candidate, "head": "a" * 40}, served_digest=candidate["digest"])

        stage = {"stage": 3, "status": "completed"}
        facts = {"head": snapshot["head"], "release_snapshot": bound}
        matching_prod = matching("prod")
        log["envs"]["prod"]["current"] = matching_prod
        next_step = xt_flow.next_action(self.root, stage, facts, {}, log["envs"])
        self.assertEqual(next_step["action"], "check-deployment-drift")
        self.assertIn("ở production không khớp", next_step["reason"])
        log["envs"]["production"]["current"] = matching("production")
        for key in ("content", "digest"):
            serving = log["envs"]["production"]["current"]["subject"]
            original = serving[key]
            serving[key] = "f" * 64
            self.assertEqual(
                xt_flow.next_action(self.root, stage, facts, {}, log["envs"])["action"], "check-deployment-drift"
            )
            serving[key] = original
        self.assertEqual(xt_flow.next_action(self.root, stage, facts, {}, log["envs"])["action"], "check-operations")

        # Thiếu snapshot, head cũ, cây bẩn hoặc thiếu digest không cho phép suy ra mismatch.
        log["envs"]["production"]["current"] = old
        for report in (
            None,
            {**bound, "head": "0" * 40},
            {**bound, "reported_tree": "FAIL"},
            {**bound, "reported_subject": {**candidate, "digest": None}},
        ):
            with self.subTest(report=report):
                step = xt_flow.next_action(self.root, stage, {**facts, "release_snapshot": report}, {}, log["envs"])
                self.assertEqual(step["action"], "check-operations")
                self.assertIn("Không coi receipt cũ", step["reason"])

    def test_pending_stage_checks_submission_fingerprint_and_current_checkout(self):
        self.git("init", "-q")
        self.git("commit", "--allow-empty", "-m", "baseline")
        head = self.git("rev-parse", "HEAD")
        for number in (1, 2, 3):
            hist = [ev("init", 1)]
            for stage in range(1, number):
                hist.extend(approve(stage, head))
            hist.append(ev("submit", number, sha=head))
            self.write(xt.STAGE_LEDGER, ledger(hist, stage=number, status="awaiting_approval", submitted={"sha": head}))
            out = self.snap()
            self.assertEqual(out["next"]["action"], "review-submission")
            self.assertIn(head, out["next"]["reason"])
        (self.root / "change").write_text("đổi", encoding="utf-8")
        self.assertEqual(self.snap()["next"]["action"], "check-submission")

    def test_active_stages_route_to_loop_hardening_or_committed_optimization(self):
        self.git("init", "-q")
        self.write(xt.STAGE_LEDGER, ledger())
        self.assertEqual(self.snap()["next"]["action"], "replan")
        self.write(xt.STAGE_LEDGER, ledger([ev("init", 1), *approve(1)], stage=2))
        self.assertEqual(self.snap()["next"]["key"]["objective"], "harden-to-signoff")
        self.write(xt.STAGE_LEDGER, ledger([ev("init", 1), *approve(1), *approve(2)], stage=3))
        baseline = self.snap()["next"]
        self.assertEqual(baseline["action"], "measure-baseline")
        self.assertIn("release-check --json", baseline["reason"])
        self.assertIn("perf PASS", baseline["reason"])
        self.assertIn("không cần diff tối ưu", baseline["reason"])
        self.assertEqual(xt_flow.compact_report(self.root, self.args)["next"], baseline)
        self.write("perf/trial.json", trial_config())
        self.assertEqual(self.snap()["next"]["action"], "measure-baseline")
        self.git("add", "perf/trial.json")
        self.git("commit", "-m", "measurements")
        with mock.patch.object(
            xt,
            "trial_rows",
            return_value=[
                {"id": "a", "event": "start"},
                {"id": "a", "event": "decide", "verdict": "aborted"},
                {
                    "id": "b",
                    "event": "decide",
                    "verdict": "kept",
                    "base_sha": "c" * 40,
                    "measures": {"primary": {"compare": {"base": {"change": -0.25}}}},
                },
            ],
        ):
            optimized = self.snap()
        self.assertEqual(optimized["next"]["action"], "optimize")
        self.assertIn("release-check --json", optimized["next"]["reason"])
        self.assertIn("không cần diff tối ưu", optimized["next"]["reason"])
        self.assertIn("N/A không là PASS", optimized["next"]["reason"])
        trial = optimized["metrics"]["optimization"]
        self.assertEqual((trial["target"], trial["recorded_trials"], trial["recorded_kept"]), ("primary <= -20%", 2, 1))
        self.assertEqual(trial["primary_changes"][0]["change_pct"], -25.0)
        self.assertNotIn("cmd", str(trial))
        self.write("perf/trial.json", {})
        self.git("commit", "-am", "invalid measurement definition")
        self.assertIsNotNone(self.snap()["metrics"]["optimization"]["config_problem"])

    def test_stage3_perf_snapshot_routes_to_readiness_without_claiming_verified_target(self):
        self.git("init", "-q")
        self.write(xt.STAGE_LEDGER, ledger([ev("init", 1), *approve(1), *approve(2)], stage=3))
        self.git("add", "-A")
        self.git("commit", "-m", "candidate")
        snapshot = xt.release_check(self.root, "BLUEPRINT.md", xt.AUDIT_STATUS_DEFAULT)
        self.assertEqual(next(r for r in snapshot["rows"] if r["id"] == "perf")["result"], "N/A")
        p = self.tmp / "release.json"
        self.args.release = str(p)
        p.write_text(json.dumps(snapshot), encoding="utf-8")
        self.assertEqual(self.snap()["next"]["action"], "measure-baseline")
        # Mô phỏng báo cáo do caller cung cấp; binding không chứng minh phép đo đã chạy.
        reported = {
            **snapshot,
            "rows": [{**r, "result": "PASS"} if r["id"] == "perf" else r for r in snapshot["rows"]],
        }
        p.write_text(json.dumps(reported), encoding="utf-8")
        full = self.snap()
        step = full["next"]
        self.assertEqual(step["action"], "check-stage3-readiness")
        self.assertEqual(step["owner"], "coordinator")
        self.assertIn("chưa xác minh lại phép đo", step["reason"])
        self.assertIn("Không tự duyệt", step["reason"])
        self.assertEqual(xt_flow.compact_report(self.root, self.args)["next"], step)
        self.assertFalse(xt_flow.compact_report(self.root, self.args)["remote_authority_verified"])

        bound = xt_flow.bound_release(self.root, str(p))
        self.assertEqual(bound["reported_perf"], "PASS")
        self.assertEqual(bound["reported_tree"], "PASS")
        stage = {"stage": 3, "status": "active"}
        opt = {"config_blob_at_head": None}
        for changes in (
            {"head": "0" * 40},
            {"reported_tree": "FAIL"},
            {"reported_perf": "FAIL"},
            {"reported_perf": "N/A"},
        ):
            with self.subTest(changes=changes):
                facts = {
                    "head": snapshot["head"],
                    "verdict": {"verdict": "inactive"},
                    "release_snapshot": {**bound, **changes},
                }
                self.assertEqual(xt_flow.next_action(self.root, stage, facts, opt, {})["action"], "measure-baseline")
        self.git("commit", "--allow-empty", "-m", "new head")
        with self.assertRaisesRegex(ValueError, "HEAD"):
            self.snap()

    def test_historical_submissions_gates_receipts_and_reported_cost_only(self):
        start, middle, end = (f"2026-11-19T0{i}:00:00Z" for i in range(3))
        history = [ev("init", 1, at=start), ev("submit", 1, sha="c" * 40, at=middle), ev("reopen", 1, at=end)]
        self.write(xt.STAGE_LEDGER, ledger(history))
        self.write(
            ".autopilot/state.json",
            {
                "active": False,
                "deferred": {"T-001": {"at": middle}, "T-002": "legacy"},
                "resolved": [{"id": "T-003"}],
                "episode": {"runs": {}, "cost_usd": 0.75},
            },
        )
        logs = [
            {"task": "T-005", "exit_code": 1, "started": start, "finished": middle},
            {"task": "T-005", "exit_code": 0, "started": middle, "finished": end},
        ]
        (self.root / ".autopilot/runs.jsonl").write_text("\n".join(map(json.dumps, logs)), encoding="utf-8")
        r = receipt()
        self.write(
            xt.DEPLOY_LEDGER,
            {
                "schema": 1,
                "envs": {
                    "dev": {"current": r, "previous": None, "unknown": False},
                    "qa": {"current": None, "previous": None, "unknown": False},
                },
                "events": [r],
            },
        )
        with mock.patch.object(xt, "now_iso", return_value=end):
            m = self.snap()["metrics"]
        self.assertEqual(m["pending_human_seconds_by_task"], {"T-001": 3600, "T-002": None})
        self.assertEqual((m["resolved_interventions"], m["reported_ci_episode_cost_usd"]), (1, 0.75))
        self.assertEqual((m["gate_runs"], m["failed_gate_runs"], m["time_to_first_green_hours"]["median"]), (2, 1, 2.0))
        self.assertEqual(m["stage_submissions"][0]["submit_to_decision_seconds"], 3600)
        self.assertEqual(m["stage_submissions"][0]["outcome"], "reopen")
        self.assertIsNone(m["stage_submissions"][0]["cycle_start_to_confirmed_dev_seconds"])
        matched = receipt(subject={**r["subject"], "head": "c" * 40}, started=start, finished=middle)
        self.assertEqual(xt_flow.stage_times(history, [matched])[0]["cycle_start_to_confirmed_dev_seconds"], 3600)
        for excluded in ({"started": None}, {"finished": end}, {"env": "prod"}, {"result": "rolled_back"}):
            self.assertIsNone(
                xt_flow.stage_times(history, [{**matched, **excluded}])[0]["cycle_start_to_confirmed_dev_seconds"]
            )
        self.assertEqual(m["deploy_by_env"]["dev"]["runs"], 1)
        self.assertIsNone(m["deploy_by_env"]["qa"]["rollback_rate"])
        self.assertIsNone(m["resolved_human_waits"][0]["seconds"])
        for task, original, seconds in (("T-001", {"at": middle}, 3600), ("T-002", "legacy", None)):
            st = {"started": start, "active": False, "deferred": {task: original}}
            with mock.patch.object(xt, "now_iso", return_value=end):
                self.write(".autopilot/state.json", xt._resolve_apply(st, task, "reviewed", []))
            self.assertEqual(self.snap()["metrics"]["resolved_human_waits"], [{"task": task, "seconds": seconds}])
        for bad in (True, -1, float("inf")):
            self.write(".autopilot/state.json", {"episode": {"cost_usd": bad}})
            self.assertIsNone(self.snap()["metrics"]["reported_ci_episode_cost_usd"])
        self.assertIsNone(xt_flow.elapsed(end, start))
        self.assertIsNone(xt_flow.elapsed(start, None))

    def test_pr_export_groups_observed_labels_and_rejects_unknown_or_duplicate_prs(self):
        one = {"number": 1, "created_at": "2026-11-19T11:00:00Z", "merged_at": "2026-11-19T14:00:00Z", "labels": []}
        two = {
            **one,
            "number": 2,
            "labels": [{"name": "docs"}, {"name": "xt-parallel"}],
            "merged_at": "2026-11-19T12:00:00Z",
        }
        self.args.merged_prs = self.write("prs.json", [one, two, {"merged_at": None}])
        lanes = self.snap()["metrics"]["pr_open_to_merge"]
        self.assertEqual(lanes["sequential"]["hours"]["median"], 3)
        self.assertEqual(lanes["parallel"]["hours"]["median"], 1)
        for invalid in (
            {"prs": []},
            [True],
            [{}],
            [one, one],
            [{**one, "created_at": None}],
            [{**one, "labels": None}],
            [{**one, "labels": [{"name": False}]}],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                xt_flow.pr_lanes(self.write("prs.json", invalid))

    def test_compact_flow_same_next_without_history_or_remote_consent(self):
        for stage_present in (False, True):
            if stage_present:
                self.write(xt.STAGE_LEDGER, ledger())
            full = self.snap()
            before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
            with (
                mock.patch.object(xt, "loop_stats", side_effect=AssertionError("history")),
                mock.patch.object(xt_flow, "slice_metrics", side_effect=AssertionError("history")),
                mock.patch.object(xt_flow, "autonomy", side_effect=AssertionError("history")),
                contextlib.redirect_stdout(io.StringIO()) as out,
            ):
                self.assertEqual(xt_flow.main(["--project", str(self.root), "--compact"]), 0)
            doc = json.loads(out.getvalue())
            self.assertEqual((doc["schema"], doc["mode"]), (1, "compact"))
            self.assertEqual(doc["next"], full["next"])
            self.assertEqual(doc["stage"], full["stage"])
            self.assertEqual(doc["stage_revision"], xt._stage_revision(xt.read_stage(self.root)))
            self.assertIsNone(doc["stage_cycle_request"])
            self.assertNotIn("history", doc)
            self.assertNotIn("history", doc["submission"] or {})
            self.assertIsNone(doc["user_step"])
            self.assertEqual(doc["product_decision"], "unknown")
            self.assertFalse(doc["remote_authority_verified"])
            self.assertIsNone(doc["audit_open"])
            self.assertFalse(doc["audit_present"])
            self.assertEqual(doc["audit_errors"], [])
            self.assertNotIn("metrics", doc)
            self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)

    def test_compact_reports_only_current_cycle_retry_identity(self):
        """Đọc ID/reason/revision của cycle hiện tại; không suy consent hoặc mượn ID cycle cũ."""
        previous = completed()
        old_revision = xt._stage_revision(previous)
        opening = ev("init", 1, "C-002", reason="phiên bản mới", request_id="cycle-002", expected_revision=old_revision)
        current = ledger([*previous["history"], opening], cycle="C-002", stage=1)
        self.assertEqual(xt.stage_problem(current), "")
        self.write(xt.STAGE_LEDGER, current)
        observed = xt_flow.compact_report(self.root, self.args)
        want = {
            "cycle": "C-002",
            "request_id": "cycle-002",
            "reason": "phiên bản mới",
            "expected_revision": old_revision,
        }
        self.assertEqual(observed["stage_cycle_request"], want)
        self.assertEqual(observed["stage_revision"], xt._stage_revision(current))
        self.assertIsNone(observed["user_step"])
        self.assertFalse(observed["remote_authority_verified"])
        self.assertNotIn("history", observed)

        finished = ledger(
            [
                *current["history"],
                *approve(1, cycle="C-002"),
                *approve(2, cycle="C-002"),
                *approve(3, cycle="C-002"),
            ],
            cycle="C-002",
            stage=3,
            status="completed",
        )
        self.assertEqual(xt.stage_problem(finished), "")
        self.write(xt.STAGE_LEDGER, finished)
        self.assertEqual(xt_flow.compact_report(self.root, self.args)["stage_cycle_request"], want)

        later = ledger(
            [*finished["history"], ev("init", 1, "C-003", reason="lệnh cũ")],
            cycle="C-003",
            stage=1,
        )
        self.assertEqual(xt.stage_problem(later), "")
        self.write(xt.STAGE_LEDGER, later)
        self.assertIsNone(xt_flow.compact_report(self.root, self.args)["stage_cycle_request"])

        adopted = ledger([ev("adopt", 2, by="owner", evidence="legacy")], stage=2)
        self.assertEqual(xt.stage_problem(adopted), "")
        self.write(xt.STAGE_LEDGER, adopted)
        self.assertIsNone(xt_flow.compact_report(self.root, self.args)["stage_cycle_request"])
        self.assertIsNone(xt_flow.current_cycle_request({"cycle": "C-003", "history": [opening]}))

    def test_compact_rejects_revision_changed_with_same_stage(self):
        before = ledger()
        self.write(xt.STAGE_LEDGER, before)
        doc = xt_flow.compact_report(self.root, self.args)
        after = ledger([*before["history"], ev("submit", 1, sha="a" * 40), ev("reopen", 1)])

        def advance(*_):
            self.write(xt.STAGE_LEDGER, after)
            return doc["next"]

        with mock.patch.object(xt_flow, "next_action", side_effect=advance):
            with self.assertRaisesRegex(ValueError, "Sổ giai đoạn đã thay đổi"):
                xt_flow.compact_report(self.root, self.args)
        current = xt_flow.compact_report(self.root, self.args)
        self.assertEqual(current["stage"], doc["stage"])
        self.assertNotEqual(current["stage_revision"], doc["stage_revision"])
        self.assertEqual(xt.read_stage(self.root), after)

    def test_compact_audit_missing_invalid_or_count(self):
        for audit, expected in (
            ({"exists": False, "open": 0, "errors": []}, None),
            ({"exists": True, "open": 0, "errors": ["cannot read"]}, None),
            ({"exists": True, "open": 0, "errors": []}, 0),
            ({"exists": True, "open": 2, "errors": []}, 2),
        ):
            with self.subTest(audit=audit), mock.patch.object(xt, "_audit_facts", return_value=audit):
                doc = xt_flow.compact_report(self.root, self.args)
                self.assertEqual(doc["audit_open"], expected)
                self.assertEqual(doc["audit_present"], audit["exists"])
                self.assertEqual(doc["audit_errors"], audit["errors"])

    def test_compact_rejects_historical_options(self):
        for options in (["--merged-prs", "x"], ["--slice-history", "x"], ["--solo"]):
            with (
                self.subTest(options=options),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as exc,
            ):
                xt_flow.main(["--project", str(self.root), "--compact", *options])
            self.assertEqual(exc.exception.code, 2)

    def test_cli_reports_missing_invalid_or_racing_sources_without_changing_them(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(xt_flow.main(["--project", str(self.root)]), 0)
            self.assertEqual(xt_flow.main(["--project", str(self.tmp / "missing")]), 2)
            self.write(".autopilot/state.json", [])
            self.assertEqual(xt_flow.main(["--project", str(self.root), "--json"]), 2)
            self.write(".autopilot/state.json", {})
            self.write(xt.STAGE_LEDGER, ledger())
            with mock.patch.object(xt, "stage_facts", return_value={"error": "bad ledger"}):
                self.assertEqual(xt_flow.main(["--project", str(self.root)]), 2)
            self.write(xt.DEPLOY_LEDGER, {"schema": 3})
            self.assertEqual(xt_flow.main(["--project", str(self.root)]), 2)
        self.assertIn("thay đổi trong lúc đọc", err.getvalue())
        self.assertIn("stage-init", out.getvalue())
        (self.root / xt.DEPLOY_LEDGER).unlink()
        p = subprocess.run(
            [sys.executable, str(ROOT / "scripts/xt_flow.py"), "--project", str(self.root), "--json"],
            capture_output=True,
            text=True,
            check=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(json.loads(p.stdout)["stage"]["stage"], 1)
        # -I omits the script directory from sys.path; the tool must still import its sibling xt.py.
        isolated = subprocess.run(
            [sys.executable, "-I", str(ROOT / "scripts/xt_flow.py"), "--project", str(self.root), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(isolated.returncode, 0, isolated.stderr)
        self.assertEqual(json.loads(isolated.stdout)["stage"]["stage"], 1)

    def test_release_snapshot_binds_tree_head_artifact_and_current_local_verify(self):
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("dist/\n.autopilot/\n", encoding="utf-8")
        (self.root / "xt.yaml").write_text("release_artifacts: dist/app.tgz\n", encoding="utf-8")
        app = self.root / "app.ts"
        app.write_text("export const version = 1;\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-m", "candidate")
        artifact = self.write("dist/app.tgz", {"version": 1})
        snapshot = xt.release_check(self.root, "BLUEPRINT.md", xt.AUDIT_STATUS_DEFAULT)
        p = self.tmp / "release.json"

        def bind(doc):
            p.write_text(json.dumps(doc), encoding="utf-8")
            return xt_flow.bound_release(self.root, str(p))

        self.assertEqual(bind(snapshot)["head"], self.git("rev-parse", "HEAD"))
        warning = {"id": "additional", "level": "SHOULD", "result": "WARN"}
        self.assertIn("additional", xt_flow.release_rows({**snapshot, "rows": [*snapshot["rows"], warning]}))
        with self.assertRaises(ValueError):
            xt_flow.release_rows({**snapshot, "rows": [*snapshot["rows"], {**warning, "level": "BLOCKER"}]})
        for changed in (
            {},
            {**snapshot, "rows": [None]},
            {**snapshot, "rows": [r for r in snapshot["rows"] if r["id"] != "audit"]},
            {**snapshot, "rows": [r for r in snapshot["rows"] if r["id"] != "artifacts"]},
            {**snapshot, "rows": [{**r, "level": "typo"} for r in snapshot["rows"]]},
            {**snapshot, "rows": []},
            {**snapshot, "fails": []},
            {**snapshot, "head": "0" * 40},
            {**snapshot, "subject": {**snapshot["subject"], "digest": "e" * 64}},
            {**snapshot, "artifacts": []},
            {**snapshot, "waived": []},
            {**snapshot, "waived": {"audit": {"by": "Người thử"}}},
        ):
            with self.subTest(fields=changed.keys()), self.assertRaises(ValueError):
                bind(changed)
        # A required run reported N/A may be waived only by a human GO in the GO-NO-GO for this subject; none is signed.
        required = [{**r, "level": "BLOCKER"} if r["id"] == "perf" else r for r in snapshot["rows"]]
        self.assertEqual(next(r for r in required if r["id"] == "perf")["result"], "N/A")
        unsigned = {**snapshot, "rows": required, "waived": {"perf": {"by": "Người thử", "reason": "ngoại tuyến"}}}
        self.assertIn("perf", xt_flow.release_rows(unsigned))
        with self.assertRaisesRegex(ValueError, "Miễn N/A"):
            bind(unsigned)
        for verdict, human in (("GO", []), ("GO (chờ người)", ["verify"])):
            original = [dict(row, result="PASS") for row in snapshot["rows"]]
            if human:
                original = [
                    {**row, "result": "N/A", "level": "BLOCKER"} if row["id"] == "verify" else row for row in original
                ]
            with self.assertRaisesRegex(ValueError, "Hàng"):
                bind({**snapshot, "rows": original, "fails": [], "human": human, "go": True, "verdict": verdict})
        artifact.write_text("different bytes", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "artifact"):
            bind(snapshot)
        self.write("dist/app.tgz", {"version": 1})
        app.write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "cây mã"):
            bind(snapshot)
        self.git("checkout", "--", "app.ts")
        self.write(".autopilot/state.json", {"active": True, "blocked": True, "blocked_reason": "pending"})
        with self.assertRaisesRegex(ValueError, "verify"):
            bind(snapshot)
        (self.root / ".autopilot/state.json").unlink()
        self.git("commit", "--allow-empty", "-m", "new head, same sources")
        with self.assertRaisesRegex(ValueError, "HEAD"):
            bind(snapshot)
        with mock.patch.object(xt, "next_step", return_value={"action": "signoff-package"}):
            self.assertEqual(
                xt_flow.next_action(self.root, {"stage": 2, "status": "active"}, {}, {}, {})["action"], "review-release"
            )
        (self.root / "xt.yaml").write_text("", encoding="utf-8")
        self.git("commit", "-am", "source-only")
        source_only = xt.release_check(self.root, "BLUEPRINT.md", xt.AUDIT_STATUS_DEFAULT)
        self.assertIsNone(source_only["subject"]["digest"])
        self.assertEqual(bind(source_only)["head"], self.git("rev-parse", "HEAD"))

    def test_local_approval_flag_only_suggests_authoritative_policy_check(self):
        self.write("xt.yaml", "")
        (self.root / "xt.yaml").write_text("stage_approval: agent\n", encoding="utf-8")
        out = xt_flow.next_action(
            self.root, {"stage": 1, "status": "awaiting_approval"}, {"stage": {"changed": [], "sha": "c" * 40}}, {}, {}
        )
        self.assertEqual((out["action"], out["owner"]), ("check-approval-policy", "coordinator"))

    def test_github_summary_removes_untrusted_prose_and_markdown(self):
        raw = self.snap()
        poison = "x\n| fake |\n<img src=x> @reviewer"
        raw["next"].update(owner=poison, action=poison, reason=poison)
        raw["stage"] = {"stage": poison}
        formatted = xt_flow.github_summary(raw)
        self.assertNotIn("@reviewer", formatted)
        self.assertNotIn("<", formatted)
        self.assertIn("`unknown`", formatted)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(xt_flow.main(["--project", str(self.root), "--github-summary"]), 0)
        self.assertIn("`stage-init`", buf.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(xt_flow.main(["--project", str(self.tmp / poison), "--github-summary"]), 2)
        self.assertNotIn("@reviewer", err.getvalue())
