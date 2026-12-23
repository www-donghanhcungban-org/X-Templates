"""ADR-0068 lát A (D-355, PLAN-factory-A): hợp đồng kết quả/phát hành có kiểu — adapter đọc report (JUnit XML, SARIF,
`pip-audit` JSON), report bắt buộc của lệnh phát hành, digest artifact, `subject` và `promotion` trong `release-check --json`.
Ca âm ở ADR-0068 §Xác nhận A (sai digest, report thiếu, 0 test, scan chưa xong, duyệt chờ/từ chối/hết hạn) không được
`approved`; `go`/`verdict`/`human` và exit code giữ nghĩa cũ."""

import datetime as dt
import gc
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_release_ci
import xt_release_ops
from test_ci import WORKFLOWS, ci_jobs, ci_steps, job_key, step_run
from test_xt import audit_status_text
from test_xt_cli import TmpDirCase, TmpRepoCase, run_main

JUNIT_OK = (
    '<?xml version="1.0"?><testsuites><testsuite name="s">'
    '<testcase name="a"/><testcase name="b"><skipped/></testcase><testcase name="c"/>'
    "</testsuite></testsuites>"
)
JUNIT_FAIL = '<testsuite><testcase name="a"><failure message="x"/></testcase><testcase name="b"/></testsuite>'
SARIF_OK = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "t"}}, "results": [{"level": "warning"}]}]}
PIP_OK = {"dependencies": [{"name": "a", "version": "1", "vulns": []}, {"name": "b", "skip_reason": "local"}]}


def today(delta: int = 0) -> str:
    return (dt.datetime.now(dt.timezone.utc).date() + dt.timedelta(days=delta)).isoformat()


class ReportAdapterTest(TmpDirCase):
    """T-3675: `report_result` nhận dạng theo nội dung; kết quả có kiểu PASS/FAIL/PENDING/INCONCLUSIVE kèm số đếm."""

    def result(self, content, name: str = "r") -> dict:
        p = self.tmp / name
        p.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return xt.report_result(p)

    def test_junit(self):
        r = self.result(JUNIT_OK)
        self.assertEqual((r["kind"], r["status"], r["total"], r["failed"]), ("junit", "PASS", 2, 0))
        self.assertIn("1 bỏ qua", r["detail"])
        r = self.result(JUNIT_FAIL)
        self.assertEqual((r["status"], r["total"], r["failed"]), ("FAIL", 2, 1))
        r = self.result('<testsuite><testcase name="a"><error/></testcase></testsuite>')
        self.assertEqual((r["status"], r["failed"]), ("FAIL", 1))
        for zero in ("<testsuites/>", '<testsuite><testcase name="a"><skipped/></testcase></testsuite>'):
            with self.subTest(zero=zero):
                r = self.result(zero)
                self.assertEqual((r["status"], r["total"]), ("FAIL", 0))
                self.assertIn("0 test chạy", r["detail"])

    def test_sarif(self):
        r = self.result(SARIF_OK)
        self.assertEqual((r["kind"], r["status"], r["total"], r["failed"]), ("sarif", "PASS", 1, 0))
        bad = {"runs": [{"results": [{"level": "error"}, {"level": "note"}]}, {"results": []}]}
        r = self.result(bad)
        self.assertEqual((r["status"], r["total"], r["failed"]), ("FAIL", 2, 1))
        for pending, why in (
            ({"runs": []}, "chưa có run"),
            ({"runs": [{"tool": {}}]}, "không có `results`"),
            ({"runs": [{"results": [], "invocations": [{"executionSuccessful": False}]}]}, "executionSuccessful"),
        ):
            with self.subTest(why=why):
                r = self.result(pending)
                self.assertEqual(r["status"], "PENDING")
                self.assertIn(why, r["detail"])

    def test_pip_audit(self):
        r = self.result(PIP_OK)
        self.assertEqual((r["kind"], r["status"], r["total"], r["failed"]), ("pip-audit", "PASS", 1, 0))
        r = self.result([{"name": "a", "version": "1", "vulns": []}])  # dạng cũ: danh sách
        self.assertEqual(r["status"], "PASS")
        vulns = [{"id": "PYSEC-1"}, {"id": "GHSA-x"}]
        r = self.result({"dependencies": [{"name": "a", "version": "1", "vulns": vulns}]})
        self.assertEqual((r["status"], r["failed"]), ("FAIL", 2))
        r = self.result({"dependencies": [{"name": "b", "skip_reason": "x"}]})
        self.assertEqual((r["status"], r["total"]), ("PENDING", 0))
        self.assertIn("0 gói được quét", r["detail"])

    def test_pip_audit_counts_unique_ids(self):
        """AUD-HAR-317: mục cùng `id` trong một gói đếm một lần; id trùng ở hai gói là hai lỗ hổng (mỗi gói một bản
        vá); mục không có `id` chuỗi đếm riêng từng mục (không gộp nhầm thành một)."""
        dup = [{"id": "PYSEC-1"}, {"id": "PYSEC-1", "fix_versions": ["2"]}, {"id": "GHSA-x"}]
        deps = [
            {"name": "a", "version": "1", "vulns": dup},
            {"name": "b", "version": "1", "vulns": [{"id": "PYSEC-1"}]},
            {"name": "c", "version": "1", "vulns": [{}, {"id": 7}, "x", "x"]},
        ]
        r = self.result({"dependencies": deps})
        self.assertEqual((r["status"], r["total"], r["failed"]), ("FAIL", 3, 7))
        self.assertIn("3 gói, 7 lỗ hổng", r["detail"])

    def test_sarif_suppressions(self):
        """AUD-HAR-316, D-394 (SARIF §3.27.23, §3.35.3): kết quả error có `suppressions` khác rỗng mà mọi mục ghi
        `status` accepted không tính; vắng `status` (mặc định chưa xác minh — cách hiểu chặt), underReview/rejected,
        mảng rỗng, mục sai dạng → vẫn tính."""
        ok = [{"kind": "inSource", "status": "accepted"}]
        for sups, failed in (
            (ok, 0),
            ([{"kind": "external", "status": "accepted"}, *ok], 0),
            ([{"kind": "inSource"}], 1),  # vắng status: vẫn tính (D-394)
            ([*ok, {"kind": "external"}], 1),  # một mục vắng status → không bị chặn
            ([{"kind": "inSource", "status": "underReview"}], 1),
            ([{"kind": "inSource", "status": "rejected"}], 1),
            ([*ok, {"kind": "external", "status": "rejected"}], 1),  # một mục từ chối → không bị chặn
            ([], 1),  # mảng rỗng: không bị chặn
            (None, 1),
            ("accepted", 1),
            (["accepted"], 1),
            ([{"status": "Accepted"}], 1),  # giá trị khác enum (phân biệt hoa thường)
        ):
            with self.subTest(sups=sups):
                res = {"level": "error", "ruleId": "r", "suppressions": sups}
                r = self.result({"runs": [{"tool": {"driver": {"name": "codeql"}}, "results": [res]}]})
                self.assertEqual((r["status"], r["total"], r["failed"]), ("FAIL" if failed else "PASS", 1, failed))
                if failed:
                    self.assertNotIn("bỏ qua", r["detail"])
                else:
                    self.assertIn("1 đã chấp nhận (suppression) bỏ qua", r["detail"])
        for name in ("gitleaks", "GitLeaks"):  # công cụ quét bí mật: suppression không bao giờ bỏ qua (D-391, D-394)
            with self.subTest(name=name):
                res = {"ruleId": "r", "suppressions": ok}
                r = self.result({"runs": [{"tool": {"driver": {"name": name}}, "results": [res]}]})
                self.assertEqual((r["status"], r["total"], r["failed"]), ("FAIL", 1, 1))
                self.assertNotIn("bỏ qua", r["detail"])

    def test_sarif_level_from_rule(self):
        """Review lát A 🔴2: kết quả không ghi `level` lấy mức theo rule (§3.27.10) — override của invocation, rồi
        `defaultConfiguration` theo chỉ số hay id; `kind` khác `fail` là `none`; không gì cả → `warning`."""
        rules = [{"id": "W"}, {"id": "R", "defaultConfiguration": {"level": "error"}}]
        driver = {"tool": {"driver": {"name": "codeql", "rules": rules}}}
        for res, extra, failed in (
            ({"ruleId": "R", "ruleIndex": 1}, {}, 1),
            ({"ruleId": "R", "rule": {"index": 1}}, {}, 1),
            ({"ruleId": "R"}, {}, 1),  # theo id
            ({"ruleId": "R", "kind": "pass"}, {}, 0),
            ({"ruleId": "W", "ruleIndex": 0}, {}, 0),  # rule không có mức → warning
            ({"ruleIndex": 7}, {}, 0),  # chỉ số ngoài danh sách
            (  # override không khớp rule nào → lấy mức mặc định của rule
                {"ruleId": "R", "ruleIndex": 1},
                {
                    "invocations": [
                        {
                            "ruleConfigurationOverrides": [
                                {"descriptor": {"id": "X"}, "configuration": {"level": "note"}}
                            ]
                        }
                    ]
                },
                1,
            ),
            (
                {"ruleId": "W", "ruleIndex": 0},
                {
                    "invocations": [
                        {
                            "ruleConfigurationOverrides": [
                                {"descriptor": {"id": "W"}, "configuration": {"level": "error"}}
                            ]
                        }
                    ]
                },
                1,
            ),
            (
                {"ruleId": "R", "ruleIndex": 1},
                {
                    "invocations": [
                        {
                            "ruleConfigurationOverrides": [
                                {"descriptor": {"index": 1}, "configuration": {"level": "note"}},
                                5,
                            ]
                        }
                    ]
                },
                0,
            ),
        ):
            with self.subTest(res=res, extra=extra):
                r = self.result({"runs": [{**driver, **extra, "results": [res]}]})
                self.assertEqual(r["failed"], failed, r)

    def test_wrong_shapes_are_inconclusive_not_pass_or_crash(self):
        """Review lát A 🔴3 + 🟠6: chỉ mảng đúng dạng pip-audit mới là pip-audit; kiểu sai/lồng sâu không làm văng."""
        for content in (
            [{}],
            [{"filePath": "a.js", "errorCount": 3}],  # ESLint
            {"bomFormat": "CycloneDX", "dependencies": [{"ref": "x"}], "vulnerabilities": [{"id": "CVE-1"}]},
            {"dependencies": [{"name": "a", "version": "1", "vulns": 5}]},
            "[" * 100000,
        ):
            with self.subTest(content=str(content)[:40]):
                r = self.result(content)
                self.assertEqual(r["status"], "INCONCLUSIVE", r)
        for content, status in (
            ({"runs": 1}, "PENDING"),  # `runs` sai kiểu = không có run
            ({"runs": [{"results": [], "invocations": 5}]}, "PASS"),  # `invocations` sai kiểu bị bỏ qua
        ):
            with self.subTest(content=content):
                self.assertEqual(self.result(content)["status"], status)

    def test_junit_bom_and_skipped_error(self):
        """Review lát A 🟢14: BOM UTF-8 vẫn là JUnit; testcase vừa skipped vừa error tính là đã chạy và hỏng."""
        r = self.result("\ufeff" + JUNIT_OK)
        self.assertEqual((r["kind"], r["status"]), ("junit", "PASS"))
        r = self.result('<testsuite><testcase name="a"><skipped/><error/></testcase></testsuite>')
        self.assertEqual((r["status"], r["total"], r["failed"]), ("FAIL", 1, 1))

    def test_unknown_or_unreadable(self):
        for content, why in (
            ("<html/>", "không phải JUnit"),
            ("<testsuite>", "XML hỏng"),
            ("không phải report", "không phải XML/JSON"),
            ({"khac": 1}, "không nhận dạng"),
            ("42", "không nhận dạng"),
        ):
            with self.subTest(why=why):
                r = self.result(content)
                self.assertEqual((r["kind"], r["status"]), ("?", "INCONCLUSIVE"))
                self.assertIn(why, r["detail"])
        r = xt.report_result(self.tmp)  # thư mục: không đọc được
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertIn("không đọc được", r["detail"])


class ReleaseCase(TmpRepoCase):
    """Repo giả đủ để `release-check` GO trước khi thêm khoá của lát A (như `ReleaseCheckTest`)."""

    BP = (
        "---\ntitle: B\nkind: blueprint\nupdated: 2026-10-19\nscale: S\nprofile: cli-tool\n---\n\n## Checklist\n\n"
        "- [x] `BASE-X-001` **MUST** a — Kiểm: `true`\n"
    )

    def setUp(self):
        super().setUp()
        self.init_repo()
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.repo)}))
        os.environ.pop("XT_RECORD_TIMEOUT", None)
        (self.repo / "docs" / "ops").mkdir(parents=True)
        (self.repo / "docs" / "ops" / "AUDIT-STATUS.md").write_text(audit_status_text(), encoding="utf-8")
        (self.repo / "BLUEPRINT.md").write_text(self.BP, encoding="utf-8")
        (self.repo / ".gitignore").write_text("out/\ndist/\n", encoding="utf-8")

    def setup_xt(self, **keys: str) -> None:
        (self.repo / "xt.yaml").write_text("".join(f"{k}: {v}\n" for k, v in keys.items()), encoding="utf-8")
        self.commit()

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "c")

    def release(self) -> tuple[int, dict]:
        rc, out, _ = run_main("release-check", "--json")
        return rc, json.loads(out)

    @staticmethod
    def by_id(d: dict) -> dict:
        return {r["id"]: r for r in d["rows"]}


class ReleaseReportTest(ReleaseCase):
    """T-3676: `<key>_report` — exit 0 chưa đủ: report phải có, do lần chạy này sinh, kết quả PASS."""

    def junit_cmd(self, content: str) -> str:
        (self.repo / "in.xml").write_text(content, encoding="utf-8")
        return "mkdir -p out && cp in.xml out/junit.xml"

    def test_report_pass_records_result(self):
        self.setup_xt(acceptance=self.junit_cmd(JUNIT_OK), acceptance_report="out/junit.xml")
        rc, d = self.release()
        row = self.by_id(d)["acceptance"]
        self.assertEqual((rc, row["result"], d["verdict"]), (0, "PASS", "GO"), d)
        self.assertIn("report `out/junit.xml` junit PASS", row["evidence"])
        (res,) = d["results"]
        digest = hashlib.sha256((self.repo / "out" / "junit.xml").read_bytes()).hexdigest()
        self.assertEqual(
            (res["key"], res["path"], res["kind"], res["status"], res["total"], res["sha256"]),
            ("acceptance", "out/junit.xml", "junit", "PASS", 2, digest),
        )

    def test_report_fail_blocks(self):
        self.setup_xt(acceptance=self.junit_cmd(JUNIT_FAIL), acceptance_report="out/junit.xml")
        rc, d = self.release()
        row = self.by_id(d)["acceptance"]
        self.assertEqual((rc, row["result"], d["fails"]), (1, "FAIL", ["acceptance"]))
        self.assertIn("1/2 testcase hỏng", row["evidence"])
        self.assertEqual(d["promotion"]["state"], "blocked")

    def test_missing_stale_outside_report(self):
        self.setup_xt(acceptance="test -d .", acceptance_report="out/junit.xml")
        row = self.by_id(self.release()[1])["acceptance"]
        self.assertEqual(row["result"], "FAIL")
        self.assertIn("report `out/junit.xml` thiếu", row["evidence"])
        (self.repo / "out").mkdir()
        old = self.repo / "out" / "junit.xml"
        old.write_text(JUNIT_OK, encoding="utf-8")
        past = time.time() - 3600
        os.utime(old, (past, past))
        rc, d = self.release()
        row = self.by_id(d)["acceptance"]
        self.assertEqual((rc, row["result"]), (1, "FAIL"))
        self.assertIn("cũ hơn lần chạy", row["evidence"])
        self.assertEqual(d["results"][0]["status"], "STALE")
        self.setup_xt(acceptance="test -d .", acceptance_report="../ngoai.xml")
        row = self.by_id(self.release()[1])["acceptance"]
        self.assertEqual(row["result"], "FAIL")
        self.assertIn("ngoài dự án", row["evidence"])

    def test_exit_code_still_decides_first_and_no_key_is_old_behaviour(self):
        self.setup_xt(acceptance="false", acceptance_report="out/junit.xml")
        rc, d = self.release()
        self.assertEqual((rc, self.by_id(d)["acceptance"]["result"], d["results"]), (1, "FAIL", []))
        self.setup_xt(acceptance="test -d .")
        rc, d = self.release()
        self.assertEqual((rc, self.by_id(d)["acceptance"]["evidence"], d["results"]), (0, "`test -d .` exit 0", []))


class ReleaseBlockedLoopTest(ReleaseCase):
    """AUD-HAR-377: vòng bị chặn (người phải quyết) → hàng `verify` không PASS dù Gate cũ xanh — mọi nguồn chặn của
    `_blocked_by_state` (cờ, lỗi lặp, task đỏ quá trần) và vòng đã kết thúc `blocked`."""

    def verify_row(self, body: dict) -> tuple[int, dict]:
        state = self.repo / ".autopilot" / "state.json"
        state.parent.mkdir(exist_ok=True)
        state.write_text(json.dumps(body), encoding="utf-8")
        with unittest.mock.patch.object(xt, "final_check", return_value=None):  # kiểm lại cuối xanh khớp cây
            rc, d = self.release()
        return rc, self.by_id(d)["verify"]

    def test_recovery_hint_matches_loop_state(self):
        self.setup_xt()
        plan = self.repo / "docs/autopilot/PLAN.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("- [ ] `T-001` a — Gate: `true`\n", encoding="utf-8")
        running = {"active": True, "started": xt.now_iso(), "plan": "docs/autopilot/PLAN.md"}
        for extra, want, unblock in (
            ({"blocked": True}, xt.EXIT_UNBLOCK, True),
            ({"blocked": True, "iterations": 1, "max_iterations": 1}, xt.EXIT_BUDGET, True),
            ({"blocked": True, "deadline": "2000-01-01T00:00:00+00:00"}, xt.EXIT_BUDGET, True),
            ({"blocked": True, "plan": "missing.md"}, "PLAN mất/rỗng", True),
            ({"blocked": True, "started": None}, "`loop init", True),
            ({"active": False, "final_verdict": {"verdict": "done"}, "same_failure_count": 3}, "đợt đã xong", False),
        ):
            with self.subTest(extra=extra):
                _, row = self.verify_row({**running, **extra})
                self.assertEqual(row["result"], "FAIL")
                self.assertIn(want, row["evidence"])
                self.assertEqual("`loop unblock" in row["evidence"], unblock)

    def test_block_before_first_init_recovery_commands_work(self):
        self.setup_xt()
        plan = self.repo / "docs/autopilot/PLAN.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("- [ ] `T-001` a — Gate: `true`\n", encoding="utf-8")
        self.assertEqual(run_main("loop", "block", "--reason", "cần người xem")[0], 0)
        row = self.by_id(self.release()[1])["verify"]
        self.assertIn("`loop stop` rồi `loop init", row["evidence"])
        self.assertEqual(run_main("loop", "init")[0], 2)
        self.assertEqual(run_main("loop", "stop")[0], 0)
        self.assertEqual(run_main("loop", "init")[0], 0)
        self.assertTrue(xt.read_state(self.repo)["blocked"])
        self.assertEqual(run_main("loop", "unblock", "--reason", "đã xem quyết định")[0], 0)
        self.assertFalse(xt.read_state(self.repo)["blocked"])

    def test_blocked_loop_fails_verify_row(self):
        self.setup_xt()
        for body, reason in (
            ({"blocked": True, "blocked_reason": "cần quyết kiến trúc"}, "cờ chặn — cần quyết kiến trúc"),
            ({"blocked": True}, "cờ chặn — cần người quyết định"),
            (
                {"same_failure_count": 3, "max_same_failure": 3, "last_failure_task": "T-2"},
                "cùng một lỗi lặp 3 lần (T-2)",
            ),
            ({"same_failure_count": 3, "max_same_failure": 3}, "cùng một lỗi lặp 3 lần (?)"),
            ({"task_runs": {"T-1": 6, "T-3": 2}, "max_task_runs": 6}, "T-1 đỏ 6 lần (trần 6)"),
            (
                {"active": False, "final_verdict": {"verdict": "blocked", "reason": "PLAN mất"}},
                "kết thúc `blocked` — PLAN",
            ),
            ({"active": False, "final_verdict": {"verdict": "blocked"}}, "kết thúc `blocked` — không ghi lý do"),
        ):
            with self.subTest(body=body):
                rc, row = self.verify_row(body)
                self.assertEqual((rc, row["result"]), (1, "FAIL"), row)
                self.assertIn(f"vòng đang bị chặn ({reason}", row["evidence"])
                self.assertIn("chưa khởi tạo vòng → `loop init", row["evidence"])
                self.assertEqual("`loop unblock" in row["evidence"], bool(body.get("blocked")))
        rc, row = self.verify_row({"blocked": True, "same_failure_count": 4, "task_runs": {"T-9": 7}})
        self.assertIn(
            "(cờ chặn — cần người quyết định; cùng một lỗi lặp 4 lần (?); T-9 đỏ 7 lần (trần 6))", row["evidence"]
        )

    def test_blocked_loop_recovery_uses_budget_and_plan(self):
        self.setup_xt()
        plan = self.repo / "PLAN.md"
        plan.write_text("- [ ] `T-001` a — Gate: `true`\n", encoding="utf-8")
        start = "2026-11-01T00:00:00+00:00"
        blocked = {"blocked": True, "started": start, "active": True, "plan": "PLAN.md"}
        cases = (
            (blocked, "loop unblock", "loop init"),
            ({**blocked, "iterations": 2, "max_iterations": 2}, "loop init", "loop unblock"),
            ({**blocked, "deadline": start}, "loop init", "loop unblock"),
            ({**blocked, "plan": "missing.md"}, "loop stop", "loop unblock"),
            ({**blocked, "active": False, "plan": "missing.md"}, "loop init", "loop stop"),
            ({**blocked, "active": False, "final_verdict": {"verdict": "done"}}, "loop init", "loop unblock"),
            ({**blocked, "active": False, "final_verdict": {"verdict": "blocked"}}, "loop unblock", "loop init"),
        )
        for state, expected, incorrect in cases:
            with self.subTest(state=state):
                rc, row = self.verify_row(state)
                self.assertEqual((rc, row["result"]), (1, "FAIL"), row)
                primary, _, after_init = row["evidence"].partition("; cờ chặn giữ nguyên ở đợt mới → ")
                self.assertIn(expected, primary)
                self.assertNotIn(incorrect, primary)
                self.assertEqual(after_init, xt.EXIT_UNBLOCK if expected != "loop unblock" else "")

        read_text = Path.read_text

        def unreadable_plan(path, *args, **kwargs):
            if path == plan:
                raise PermissionError("unreadable PLAN")
            return read_text(path, *args, **kwargs)

        with unittest.mock.patch.object(Path, "read_text", unreadable_plan):
            rc, row = self.verify_row(blocked)
        self.assertEqual((rc, row["result"]), (1, "FAIL"), row)
        primary, _, after_init = row["evidence"].partition("; cờ chặn giữ nguyên ở đợt mới → ")
        self.assertIn("loop stop", primary)
        self.assertNotIn("loop unblock", primary)
        self.assertEqual(after_init, xt.EXIT_UNBLOCK)

    def test_unblocked_or_done_loop_passes(self):
        """Vòng xong/dừng/dưới trần/tắt trần/sai kiểu → không chặn: không đỏ oan."""
        self.setup_xt()
        for body in (
            {"active": False, "final_verdict": {"verdict": "done"}},
            {"active": False, "final_verdict": {"verdict": "stopped"}},
            {"active": False, "final_verdict": "blocked"},
            {"same_failure_count": 2, "max_same_failure": 3, "task_runs": {"T-1": 5}, "max_task_runs": 6},
            {"task_runs": {"T-1": 9}, "max_task_runs": 0},
            {"same_failure_count": "3", "blocked": False},
        ):
            with self.subTest(body=body):
                rc, row = self.verify_row(body)
                self.assertEqual((rc, row["result"]), (0, "PASS"), row)

    def test_real_loop_block_then_unblock(self):
        """Qua lệnh thật: lỗi lặp 3 lần (repro review) và `loop block` → FAIL; `loop unblock` → PASS lại."""
        plan = self.repo / "docs/autopilot/PLAN.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("- [x] `T-001` a — Gate: `true`\n- [ ] `T-002` b — Gate: `false`\n", encoding="utf-8")
        (self.repo / ".git/info/exclude").write_text(".autopilot/\n", encoding="utf-8")
        self.setup_xt()
        self.assertEqual(run_main("loop", "init", "--plan", "docs/autopilot/PLAN.md")[0], 0)
        for _ in range(3):
            run_main("loop", "record", "--task", "T-002", "--", "false")
        self.assertEqual(run_main("loop", "verify", "--all")[0], 0)
        row = self.by_id(self.release()[1])["verify"]
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("cùng một lỗi lặp 3 lần (T-002)", row["evidence"])
        self.assertEqual(run_main("loop", "unblock", "--reason", "người xem: Gate T-002 sai")[0], 0)
        self.assertEqual(self.by_id(self.release()[1])["verify"]["result"], "PASS")
        self.assertEqual(run_main("loop", "block", "--reason", "cần quyết kiến trúc")[0], 0)
        rc, d = self.release()
        self.assertEqual((rc, self.by_id(d)["verify"]["result"]), (1, "FAIL"), d)
        self.assertIn("cờ chặn — cần quyết kiến trúc", self.by_id(d)["verify"]["evidence"])
        self.assertEqual(run_main("loop", "unblock", "--reason", "người đã quyết")[0], 0)
        self.assertEqual(self.by_id(self.release()[1])["verify"]["result"], "PASS")


class ReleaseVerifyWorktreeTest(ReleaseCase):
    """AUD-HAR-369: `.autopilot/` riêng mỗi worktree (không theo git) — `release-check` từ worktree không có sổ không
    được bỏ qua `loop verify --all` của cây chính (hàng N/A SHOULD); đọc sổ ở mọi worktree, fail-closed."""

    def setUp(self):
        super().setUp()
        plan = self.repo / "docs/autopilot/PLAN.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("- [ ] `T-001` a — Gate: `true`\n", encoding="utf-8")
        (self.repo / ".git/info/exclude").write_text(".autopilot/\n", encoding="utf-8")
        self.setup_xt()
        self.assertEqual(run_main("loop", "init", "--plan", "docs/autopilot/PLAN.md")[0], 0)
        self.wt = self.tmp / "wt"
        self.git("worktree", "add", "-q", "--detach", str(self.wt))

    def verify_from(self, root: Path) -> dict:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(root)}):
            rc, d = self.release()
        row = self.by_id(d)["verify"]
        self.assertEqual(rc, 1 if row["result"] == "FAIL" else 0, row)
        return row

    def test_main_tree_unverified_fails_from_worktree(self):
        """Cây chính có vòng chưa `loop verify --all` → FAIL từ worktree (trước: N/A SHOULD, GO); verify ở cây chính
        khớp vân tay cây worktree → PASS; worktree đổi mã → vân tay lệch → FAIL."""
        row = self.verify_from(self.wt)
        self.assertEqual((row["result"], row["level"]), ("FAIL", "BLOCKER"), row)
        self.assertIn("worktree này không có sổ máy", row["evidence"])
        self.assertIn(str(self.repo.resolve()), row["evidence"])
        self.assertIn("từ worktree chứa sổ", row["evidence"])
        self.assertIn("loop init", row["evidence"])
        self.assertEqual(run_main("loop", "verify", "--all")[0], 0)
        row = self.verify_from(self.wt)
        self.assertEqual(row["result"], "PASS", row)
        self.assertIn(str(self.repo.resolve()), row["evidence"])
        (self.wt / "app.py").write_text("print(1)\n", encoding="utf-8")
        row = self.verify_from(self.wt)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("loop verify --all", row["evidence"])

    def test_blocked_or_broken_ledger_in_any_worktree_fails(self):
        """Vòng bị chặn hay sổ hỏng ở worktree khác → FAIL, kể cả khi cây đang kiểm đã verify xanh (cùng luật
        `release-sign`, AUD-HAR-340/377)."""
        self.assertEqual(run_main("loop", "verify", "--all")[0], 0)
        self.assertEqual(self.verify_from(self.repo)["result"], "PASS")
        other = self.wt / ".autopilot/state.json"
        other.parent.mkdir()
        for text, msg in (
            ('{"blocked": true, "blocked_reason": "cần quyết"}', "vòng đang bị chặn (cờ chặn — cần quyết"),
            ("{hỏng", "không đọc được"),
            ("[]", "không đọc được"),
        ):
            with self.subTest(text=text):
                other.write_text(text, encoding="utf-8")
                row = self.verify_from(self.repo)
                self.assertEqual(row["result"], "FAIL", row)
                self.assertIn(msg, row["evidence"])
                self.assertIn(str(other.resolve()), row["evidence"])
        other.write_text("{}", encoding="utf-8")
        self.assertEqual(self.verify_from(self.repo)["result"], "PASS")

    def test_blocked_guidance_uses_plan_in_the_ledgers_worktree(self):
        plan = self.wt / "other.md"
        plan.write_text("- [ ] `T-001` a — Gate: `true`\n", encoding="utf-8")
        state = self.wt / ".autopilot/state.json"
        state.parent.mkdir()
        state.write_text(
            json.dumps({"active": True, "blocked": True, "started": "2026-11-01T00:00:00+00:00", "plan": plan.name}),
            encoding="utf-8",
        )
        row = self.verify_from(self.repo)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("loop unblock", row["evidence"])
        plan.unlink()
        row = self.verify_from(self.repo)
        self.assertEqual(row["result"], "FAIL", row)
        primary, _, after_init = row["evidence"].partition("; cờ chặn giữ nguyên ở đợt mới → ")
        self.assertIn("loop stop", primary)
        self.assertNotIn("loop unblock", primary)
        self.assertEqual(after_init, xt.EXIT_UNBLOCK)

    def init_ledger(self, root: Path, verify: tuple = ()) -> None:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(root)}):
            self.assertEqual(run_main("loop", "init", "--plan", "docs/autopilot/PLAN.md")[0], 0)
            if verify:
                self.assertEqual(run_main("loop", "verify", *verify)[0], 0)

    def test_green_ledger_after_unverified_one_counts(self):
        """AUD-TEST-103 (M06): nhánh "nơi khác" xét MỌI sổ — sổ đầu (cây chính) chưa verify, sổ sau xanh khớp → PASS."""
        third = self.tmp / "wt3"
        self.git("worktree", "add", "-q", "--detach", str(third))
        self.init_ledger(third, ("--all",))
        row = self.verify_from(self.wt)
        self.assertEqual(row["result"], "PASS", row)
        self.assertIn(str(third.resolve()), row["evidence"])

    def test_own_ledger_first_not_replaced_by_green_elsewhere(self):
        """AUD-TEST-103 (M09): sổ của chính worktree đứng đầu — vòng ở đây chưa `loop verify --all` thì xanh ở cây chính
        (cùng vân tay) không thay được."""
        self.assertEqual(run_main("loop", "verify", "--all")[0], 0)
        self.init_ledger(self.wt)
        row = self.verify_from(self.wt)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("chưa kiểm lại cuối trên cây hiện tại", row["evidence"])

    def test_partial_verify_elsewhere_not_accepted(self):
        """AUD-TEST-103 (M15): sổ nơi khác chỉ có `loop verify` một phần (`mode` ≠ `all`), xanh và khớp → vẫn FAIL."""
        self.assertEqual(run_main("loop", "verify")[0], 0)
        rec = json.loads((self.repo / ".autopilot" / xt.VERIFIED_FILE).read_text(encoding="utf-8"))
        self.assertEqual((rec["ok"], rec["mode"]), (True, "changed"))
        row = self.verify_from(self.wt)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("worktree này không có sổ máy", row["evidence"])

    def test_no_ledger_anywhere_is_na_and_unlistable_fails(self):
        """Không worktree nào có sổ → N/A SHOULD như cũ (không chạy autopilot); không liệt kê được worktree → FAIL."""
        (self.repo / ".autopilot/state.json").unlink()
        row = self.verify_from(self.wt)
        self.assertEqual((row["result"], row["level"]), ("N/A", "SHOULD"), row)
        real = xt._git

        def fails(cwd, *args, **kw):
            if args[0] == "worktree":
                return subprocess.CompletedProcess(args, 128, "", "fatal: hỏng")
            return real(cwd, *args, **kw)

        with unittest.mock.patch.object(xt, "_git", side_effect=fails):
            row = xt._release_verify(self.wt)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("không liệt kê được worktree", row["evidence"])


class ReleaseVerifyOldGitTest(ReleaseCase):
    """AUD-HAR-400: git < 2.36 không có `worktree list -z` (exit 129) — hàng `verify` vẫn đọc sổ ở mọi worktree
    (đọc lại `--porcelain` tách dòng), không FAIL ở mọi dự án; đường dẫn git phải trích dẫn → fail-closed."""

    def setUp(self):
        super().setUp()
        plan = self.repo / "docs/autopilot/PLAN.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("- [ ] `T-001` a — Gate: `true`\n", encoding="utf-8")
        (self.repo / ".git/info/exclude").write_text(".autopilot/\n", encoding="utf-8")
        self.setup_xt()
        self.assertEqual(run_main("loop", "init", "--plan", "docs/autopilot/PLAN.md")[0], 0)
        self.wt = self.tmp / "wt"
        self.git("worktree", "add", "-q", "--detach", str(self.wt))

    def old_git(self, quoted: bool = False):
        real = xt._git

        def fake(cwd, *args, **kw):
            if args[:2] == ("worktree", "list"):
                if "-z" in args:
                    return subprocess.CompletedProcess(args, 129, "", "error: unknown switch `z'")
                if quoted:
                    return subprocess.CompletedProcess(args, 0, 'worktree "/tmp/a\\nb"\nHEAD x\n', "")
            return real(cwd, *args, **kw)

        return unittest.mock.patch.object(xt, "_git", side_effect=fake)

    def test_verify_reads_ledger_without_z(self):
        with self.old_git():
            files = xt.worktree_state_files(self.wt)
            row = xt._release_verify(self.wt)
        self.assertIn((self.repo / ".autopilot/state.json").resolve(), [f.resolve() for f in files or []])
        self.assertNotIn("không liệt kê được worktree", row["evidence"], row)

    def test_bare_entry_skipped(self):  # mục bare (repo chính là bare) không phải cây làm việc
        real = xt._git
        listing = f"worktree {self.tmp / 'r.git'}\0bare\0\0worktree {self.wt}\0HEAD x\0detached\0\0"

        def fake(cwd, *args, **kw):
            if args[:2] == ("worktree", "list"):
                return subprocess.CompletedProcess(args, 0, listing, "")
            return real(cwd, *args, **kw)

        with unittest.mock.patch.object(xt, "_git", side_effect=fake):
            roots = xt._worktree_roots(self.wt, {})
        self.assertEqual(roots, [self.wt])

    def test_quoted_path_without_z_fails_closed(self):
        with self.old_git(quoted=True):
            self.assertIsNone(xt.worktree_state_files(self.wt))
            row = xt._release_verify(self.wt)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("không liệt kê được worktree", row["evidence"])


class ReleaseArtifactTest(ReleaseCase):
    """T-3677: `release_artifacts` → hàng `artifacts` (chỉ khi khai) và `subject.digest`."""

    def art(self, data: bytes = b"bundle", sidecar: str | None = None) -> str:
        (self.repo / "dist").mkdir(exist_ok=True)
        (self.repo / "dist" / "a.tar.gz").write_bytes(data)
        if sidecar is not None:
            (self.repo / "dist" / "a.tar.gz.sha256").write_text(sidecar, encoding="utf-8")
        return hashlib.sha256(data).hexdigest()

    def test_no_key_no_row(self):
        self.setup_xt(acceptance="test -d .")
        rc, d = self.release()
        self.assertNotIn("artifacts", self.by_id(d))
        self.assertEqual(
            (d["schema"], d["artifacts"], d["subject"]["digest"]), (4, [], None)
        )  # 4: thêm `states` (T-4019)
        self.assertEqual(d["subject"]["head"], d["head"])
        self.assertEqual(d["subject"]["tree"], xt.tree_fingerprint(self.repo))

    def test_digest_ok_and_mismatch(self):
        sha = self.art(sidecar=None)
        self.setup_xt(release_artifacts="dist/a.tar.gz")
        rc, d = self.release()
        row = self.by_id(d)["artifacts"]
        self.assertEqual((rc, row["result"], row["level"]), (0, "PASS", "BLOCKER"))
        self.assertEqual(d["artifacts"], [{"path": "dist/a.tar.gz", "sha256": sha, "expected": None, "problem": ""}])
        want = hashlib.sha256(f"dist/a.tar.gz\0{sha}\n".encode()).hexdigest()
        self.assertEqual(d["subject"]["digest"], want)
        self.art(sidecar=f"{sha.upper()}  a.tar.gz\n")  # định dạng sha256sum, chữ hoa vẫn khớp
        self.assertEqual(self.by_id(self.release()[1])["artifacts"]["result"], "PASS")
        self.art(sidecar="0" * 64 + "  a.tar.gz\n")
        rc, d = self.release()
        row = self.by_id(d)["artifacts"]
        self.assertEqual((rc, row["result"], d["fails"]), (1, "FAIL", ["artifacts"]))
        self.assertIn("digest lệch sidecar", row["evidence"])
        self.assertIsNone(d["subject"]["digest"])
        self.assertEqual(d["promotion"]["state"], "blocked")

    def test_missing_and_outside(self):
        self.setup_xt(release_artifacts="dist/khong-co.tgz ../ngoai.tgz")
        rc, d = self.release()
        row = self.by_id(d)["artifacts"]
        self.assertEqual((rc, row["result"]), (1, "FAIL"))
        self.assertEqual([a["problem"] for a in d["artifacts"]], ["thiếu file", "ngoài dự án"])
        self.assertIn("2/2 artifact lỗi", row["evidence"])

    def test_sidecar_by_declared_path_inside_project(self):
        """Review lát A 🟠5: sidecar lấy theo đường đã khai (artifact symlink không né được sidecar sai), phải trong dự án
        và đúng 64 hex — không in token của file khác ra `expected`."""
        build = self.repo / "build"
        build.mkdir()
        (build / "a-1.2.0.tar.gz").write_bytes(b"x")
        (self.repo / "dist").mkdir()
        (self.repo / "dist" / "a.tar.gz").symlink_to(build / "a-1.2.0.tar.gz")
        side = self.repo / "dist" / "a.tar.gz.sha256"
        side.write_text("0" * 64 + "\n", encoding="utf-8")
        self.assertEqual(xt._artifact(self.repo, "dist/a.tar.gz")["problem"], "digest lệch sidecar")
        side.unlink()
        secret = self.tmp / "ngoai.txt"
        secret.write_text("gh_token=ghp_fake_demo_0123456789\n", encoding="utf-8")
        side.symlink_to(secret)
        a = xt._artifact(self.repo, "dist/a.tar.gz")
        self.assertEqual((a["problem"], a["expected"]), ("sidecar ngoài dự án", None))
        side.unlink()
        side.write_text("gh_token=ghp_fake_demo_0123456789\n", encoding="utf-8")
        a = xt._artifact(self.repo, "dist/a.tar.gz")
        self.assertEqual((a["problem"], a["expected"]), ("sidecar không phải sha256", None))

    @unittest.skipIf(os.geteuid() == 0, "root đọc được file chmod 000")
    def test_unreadable_files_fail_not_crash(self):
        """Review lát A 🟠6: artifact, sidecar, report không đọc được → hàng FAIL/INCONCLUSIVE, không văng exit 2."""
        (self.repo / "dist").mkdir()
        art = self.repo / "dist" / "a.tar.gz"
        art.write_bytes(b"x")
        side = self.repo / "dist" / "a.tar.gz.sha256"
        side.write_text("0" * 64, encoding="utf-8")
        side.chmod(0)
        self.addCleanup(side.chmod, 0o644)
        self.assertIn("không đọc được sidecar", xt._artifact(self.repo, "dist/a.tar.gz")["problem"])
        art.chmod(0)
        self.addCleanup(art.chmod, 0o644)
        self.assertIn("không đọc được", xt._artifact(self.repo, "dist/a.tar.gz")["problem"])
        row, res = xt._release_report(self.repo, "acceptance", "dist/a.tar.gz", 0.0, "`x` exit 0")
        self.assertEqual((row["result"], res["status"], res["detail"]), ("FAIL", "MISSING", "không đọc được"))
        self.assertIn("không đọc được report", row["evidence"])


class PromotionTest(ReleaseCase):
    """T-3678: `promotion` — chỉ `approved` khi không FAIL, không N/A BLOCKER, GO-NO-GO của VERSION ký GO còn hạn và có
    dòng `subject: content` (+ `subject: digest` khi có artifact) khớp đủ 64 hex (D-389); máy không nâng `pending_human`.
    `go`/`verdict`/exit giữ nghĩa cũ."""

    SIGN = "## 5. Ký\n\n| Vai trò | Tên | Quyết định | Ngày |\n|---|---|---|---|\n"

    def setUp(self):
        super().setUp()
        (self.repo / "VERSION").write_text("1.2.0\n", encoding="utf-8")

    def go_no_go(self, decision: str = "GO", date: str = "", extra: str = "", content: bool = True) -> None:
        """GO-NO-GO v1.2.0 ký §5; `content` = ghi dòng `subject: content` của cây hiện tại (D-389) — file GO-NO-GO nằm
        ngoài vân tay nội dung nên tính trước khi ghi vẫn đúng sau commit."""
        line = f"subject: content {xt.subject_fingerprint(self.repo)}\n" if content else ""
        doc = self.repo / "docs" / "ops" / "GO-NO-GO-v1.2.0.md"
        doc.write_text(
            f"# GO/NO-GO v1.2.0\n\n{line}{extra}\n{self.SIGN}| Chủ repo | An | {decision} | {date or today()} |\n",
            "utf-8",
        )
        self.commit()

    def promotion(self) -> tuple[int, dict, dict]:
        rc, d = self.release()
        return rc, d, d["promotion"]

    def test_pending_until_signed_then_approved(self):
        self.setup_xt()
        rc, d, p = self.promotion()
        self.assertEqual((rc, d["verdict"], p["state"]), (0, "GO (chờ người)", "pending_human"))
        self.assertEqual(p["reasons"], ["go_no_go"])
        self.go_no_go()
        rc, d, p = self.promotion()
        self.assertEqual((rc, d["verdict"], p["state"]), (0, "GO", "approved"), p)
        self.assertEqual(p["reasons"], ["docs/ops/GO-NO-GO-v1.2.0.md"])
        _, out, _ = run_main("release-check")
        self.assertIn("promotion: approved", out)

    def test_tag_waits_for_separate_signoff_and_binds_exact_sha(self):
        self.setup_xt()
        unsigned = self.git("rev-parse", "HEAD")
        tag = xt_release_ops.approved_for_tag
        self.assertFalse(tag(xt, self.repo, self.repo, unsigned))
        self.go_no_go()
        signed = self.git("rev-parse", "HEAD")
        self.assertTrue(tag(xt, self.repo, self.repo, signed))
        with self.assertRaisesRegex(ValueError, "SHA"):
            tag(xt, self.repo, self.repo, unsigned)

        previous = self.repo.parent / "signed-candidate"
        self.git("worktree", "add", "--detach", str(previous), signed)
        self.go_no_go(decision="NO-GO")
        with self.assertRaisesRegex(ValueError, "đã đổi"):
            tag(xt, previous, self.repo, signed)
        with self.assertRaisesRegex(ValueError, "rejected"):
            tag(xt, self.repo, self.repo, self.git("rev-parse", "HEAD"))

    def test_historical_tag_requires_current_version_and_release_policy(self):
        self.setup_xt()
        self.go_no_go()
        signed = self.git("rev-parse", "HEAD")
        candidate = self.tmp / "signed"
        self.git("worktree", "add", "--detach", str(candidate), signed)
        (self.repo / "readme.md").write_text("Independent change on main.\n")
        self.commit()
        self.assertTrue(xt_release_ops.approved_for_tag(xt, candidate, self.repo, signed))

        for name, change in (("VERSION", b"1.3.0\n"), ("xt.yaml", b"release_approval_days: 1\n")):
            with self.subTest(name=name):
                path = self.repo / name
                original = path.read_bytes()
                path.write_bytes(change)
                self.commit()
                with self.assertRaisesRegex(ValueError, name):
                    xt_release_ops.approved_for_tag(xt, candidate, self.repo, signed)
                path.write_bytes(original)
                self.commit()

    def test_tag_refuses_changed_content_and_failed_candidate_checks(self):
        self.setup_xt()
        self.go_no_go()
        (self.repo / "app.py").write_text("print(2)\n")
        self.commit()
        with self.assertRaisesRegex(ValueError, "pending_human"):
            xt_release_ops.approved_for_tag(xt, self.repo, self.repo, self.git("rev-parse", "HEAD"))
        (self.repo / "BLUEPRINT.md").unlink()
        self.commit()
        with self.assertRaisesRegex(ValueError, "blocked"):
            xt_release_ops.approved_for_tag(xt, self.repo, self.repo, self.git("rev-parse", "HEAD"))

    def tag_step(self, checkout: str, target: str | None = None) -> tuple[int, str, str]:
        """Chạy đúng script bước `approval` của `release-tag.yml` (bash, `python3 -P -`) trên worktree ứng viên tách ở
        `checkout`, main = `self.repo`. Chỉ thay đường CLI của dự án đích (`.xtemplates/scripts`) bằng `scripts/` của
        repo này; không có CLAUDE_PROJECT_DIR như runner. Trả (exit, stdout+stderr, nội dung GITHUB_OUTPUT)."""
        script = step_run(ci_jobs((WORKFLOWS / "release-tag.yml").read_text(encoding="utf-8"))["approve"], "approval")
        cli = '"$GITHUB_WORKSPACE/.xtemplates/scripts"'
        self.assertEqual(script.count(cli), 1, script)
        script = script.replace(cli, json.dumps(str(ROOT / "scripts")))
        runner = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.tmp)))
        self.git("worktree", "add", "-q", "--detach", str(runner / "candidate"), checkout)
        shim = runner / "bin"
        shim.mkdir()
        (shim / "python3").symlink_to(sys.executable)
        output = runner / "github_output"
        output.write_text("", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"} | {
            "PATH": f"{shim}{os.pathsep}{os.environ.get('PATH', '')}",
            "GITHUB_WORKSPACE": str(self.repo),
            "RUNNER_TEMP": str(runner),
            "GITHUB_OUTPUT": str(output),
            "TARGET": target or checkout,
        }
        run = subprocess.run(
            ["bash", "-c", script], capture_output=True, text=True, env=env, cwd=self.tmp, timeout=120, check=False
        )
        return run.returncode, run.stdout + run.stderr, output.read_text(encoding="utf-8")

    def test_tag_workflow_pending_then_signed(self):
        """T-5428 (DE-I10): workflow phát hành qua fixture — tăng VERSION chưa ký: exit 0 + `approved=false` + lời chờ;
        ký GO đúng `subject: content`: `approved=true` (job `tag` chỉ chạy khi đúng chuỗi này — test_ci)."""
        self.setup_xt()
        unsigned = self.git("rev-parse", "HEAD")
        code, log, output = self.tag_step(unsigned)
        self.assertEqual((code, output), (0, "approved=false\n"), log)
        self.assertIn("v1.2.0 đang chờ chữ ký GO-NO-GO", log)
        self.go_no_go()
        code, log, output = self.tag_step(self.git("rev-parse", "HEAD"))
        self.assertEqual((code, output), (0, "approved=true\n"), log)

    def test_tag_workflow_refuses_wrong_subject_version_and_rejection(self):
        """T-5428 ca âm qua workflow: mỗi ca exit ≠ 0, không ghi `approved=` (job `tag` không chạy), lý do đúng."""
        self.setup_xt()
        unsigned = self.git("rev-parse", "HEAD")
        self.go_no_go()
        signed = self.git("rev-parse", "HEAD")
        self.assertEqual(self.tag_step(signed)[::2], (0, "approved=true\n"))

        def refused(checkout: str, reason: str, target: str | None = None) -> None:
            code, log, output = self.tag_step(checkout, target)
            self.assertNotEqual(code, 0, log)
            self.assertEqual(output, "", log)
            self.assertIn(reason, log)

        with self.subTest("sai subject: TARGET khác checkout ứng viên"):
            refused(signed, "đúng SHA và nội dung ứng viên", target=unsigned)
            # checkout chưa ký thiếu GO-NO-GO main đang có: chặn sớm hơn, trước khi đối chiếu SHA
            refused(unsigned, "GO-NO-GO của v1.2.0 đã đổi", target=signed)
            (self.repo / "readme.md").write_text("Independent change on main.\n", encoding="utf-8")
            self.commit()
            refused(signed, "đúng SHA và nội dung ứng viên", target=self.git("rev-parse", "HEAD"))
        with self.subTest("đúng VERSION: main tăng VERSION sau commit đã ký"):
            (self.repo / "VERSION").write_text("1.3.0\n", encoding="utf-8")
            self.commit()
            refused(signed, "VERSION đã đổi trên main")
            (self.repo / "VERSION").write_text("1.2.0\n", encoding="utf-8")
            self.commit()
        with self.subTest("rejected: GO-NO-GO đổi thành NO-GO trên main"):
            self.go_no_go(decision="NO-GO")
            refused(signed, "GO-NO-GO của v1.2.0 đã đổi")
            refused(self.git("rev-parse", "HEAD"), "rejected")

    def test_unreadable_git_index_blocks_promotion(self):
        tracked = self.repo / "app.py"
        tracked.write_text("print(1)\n", encoding="utf-8")
        self.setup_xt()
        self.go_no_go()
        self.assertEqual(self.promotion()[2]["state"], "approved")

        tracked.write_text("print(2)\n", encoding="utf-8")
        self.assertEqual(self.promotion()[2]["reasons"], ["tree"])
        (self.repo / ".git" / "index").write_bytes(b"corrupt index\n")

        rc, result, promotion = self.promotion()
        tree = self.by_id(result)["tree"]
        self.assertEqual((rc, result["verdict"], promotion["state"], tree["result"]), (1, "NO-GO", "blocked", "FAIL"))
        self.assertIn("git status", tree["evidence"])
        self.assertIsNone(result["subject"]["tree"])
        self.assertIsNone(result["subject"]["content"])

    def test_index_visibility_flags_block_promotion(self):
        tracked = self.repo / "app.py"
        tracked.write_text("print(1)\n", encoding="utf-8")
        self.setup_xt()
        self.go_no_go()
        for flag in ("assume-unchanged", "skip-worktree"):
            with self.subTest(flag=flag):
                try:  # AUD-TEST-116: subTest đỏ vẫn gỡ cờ và trả nội dung trước subTest sau
                    self.git("update-index", f"--{flag}", tracked.name)
                    tracked.write_text("print(2)\n", encoding="utf-8")
                    self.assertEqual(self.git("status", "--porcelain"), "")
                    rc, result, promotion = self.promotion()
                    self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
                    self.assertIn(flag, self.by_id(result)["tree"]["evidence"])
                    self.assertIsNone(result["subject"]["tree"])
                    self.assertIsNone(result["subject"]["content"])
                finally:
                    self.git("update-index", f"--no-{flag}", tracked.name)
                    # ghi lại nội dung thật: `git restore` tin stat cùng kích thước nên có thể để nguyên `print(2)` —
                    # cây vẫn bẩn, hàng `tree` so nội dung với HEAD bắt được (AUD-HAR-374)
                    tracked.write_text("print(1)\n", encoding="utf-8")
                self.assertEqual(self.promotion()[2]["state"], "approved")

    def test_status_config_cannot_hide_dirty_tree(self):
        """AUD-HAR-334: `status.showUntrackedFiles no` giấu tệp chưa track, `submodule.<tên>.ignore`/
        `diff.ignoreSubmodules all` giấu submodule bẩn khỏi `git status` mặc định — hàng `tree` vẫn FAIL."""
        self.setup_xt()
        self.go_no_go()
        self.git("config", "status.showUntrackedFiles", "no")
        stray = self.repo / "b.py"
        stray.write_text("print(2)\n", encoding="utf-8")
        self.assertEqual(self.git("status", "--porcelain"), "")
        rc, result, promotion = self.promotion()
        self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
        self.assertIn("b.py", self.by_id(result)["tree"]["evidence"])
        stray.unlink()
        self.assertEqual(self.promotion()[2]["state"], "approved")

        sub = self.repo / "sub"
        sub.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(sub)], check=True)
        (sub / "s.txt").write_text("s\n", encoding="utf-8")
        for args in (("add", "s.txt"), ("commit", "-q", "-m", "s")):
            subprocess.run(
                ["git", "-C", str(sub), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True
            )
        (self.repo / ".gitmodules").write_text('[submodule "sub"]\n\tpath = sub\n\turl = ./sub\n', "utf-8")
        self.commit()
        self.go_no_go()
        self.assertEqual(self.promotion()[2]["state"], "approved")
        (sub / "s.txt").write_text("đổi\n", encoding="utf-8")
        for key, value in (("submodule.sub.ignore", "all"), ("diff.ignoreSubmodules", "all")):
            with self.subTest(key=key):
                self.git("config", key, value)
                try:  # AUD-TEST-116: subTest đỏ vẫn gỡ khoá cấu hình trước subTest sau
                    self.assertEqual(self.git("status", "--porcelain"), "")
                    rc, result, promotion = self.promotion()
                    self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
                    self.assertIn("sub", self.by_id(result)["tree"]["evidence"])
                finally:
                    self.git("config", "--unset", key)

    def test_sparse_checkout_blocks_promotion(self):
        source = self.repo / "src"
        source.mkdir()
        tracked = source / "app.py"
        tracked.write_text("print(1)\n", encoding="utf-8")
        self.setup_xt()
        self.go_no_go()
        self.git("sparse-checkout", "set", "docs")
        self.assertFalse(tracked.exists())
        rc, result, promotion = self.promotion()
        self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
        self.assertIn("checkout đầy đủ", self.by_id(result)["tree"]["evidence"])
        self.git("sparse-checkout", "disable")
        self.assertEqual(self.promotion()[2]["state"], "approved")

    def test_failed_release_git_reads_block_promotion(self):
        self.setup_xt()
        self.go_no_go()
        real_git = xt._git
        for command, flag in (
            ("ls-files", "-v"),
            ("ls-tree", "-z"),
            ("diff", "--binary"),
            ("ls-files", "--others"),
        ):
            with self.subTest(command=command, flag=flag):

                def failed_read(cwd, *args, **kwargs):
                    params = args[2:] if args[0] == "-c" else args
                    if cwd == self.repo and params[0] == command and flag in params:
                        return subprocess.CompletedProcess(params, 128, "", "read failed")
                    return real_git(cwd, *args, **kwargs)

                with unittest.mock.patch.object(xt, "_git", side_effect=failed_read):
                    rc, result, promotion = self.promotion()
                self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
                self.assertIn(f"git {command}", self.by_id(result)["tree"]["evidence"])
                self.assertIsNone(result["subject"]["tree"])
                self.assertIsNone(result["subject"]["content"])

    def test_git_launch_error_blocks_promotion(self):
        self.setup_xt()
        self.go_no_go()
        real_git = xt._git

        def failed_status(cwd, *args, **kwargs):
            if cwd == self.repo and args[:3] == ("-c", "core.quotePath=false", "status"):
                raise OSError("git unavailable")
            return real_git(cwd, *args, **kwargs)

        with unittest.mock.patch.object(xt, "_git", side_effect=failed_status):
            rc, result, promotion = self.promotion()
        self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
        self.assertIn("không chạy được `git status`", self.by_id(result)["tree"]["evidence"])

    def test_head_change_during_fingerprint_blocks_promotion(self):
        self.setup_xt()
        self.go_no_go()
        real_read = xt._release_git_stdout
        for changed_read in (2, 3):
            with self.subTest(changed_read=changed_read):
                reads = 0

                def moving_head(cwd, command, *args):
                    nonlocal reads
                    if command == "rev-parse":
                        reads += 1
                        if reads == changed_read:
                            return "0" * 40 + "\n"
                    return real_read(cwd, command, *args)

                with unittest.mock.patch.object(xt, "_release_git_stdout", side_effect=moving_head):
                    rc, result, promotion = self.promotion()
                self.assertEqual((rc, result["fails"], promotion["state"]), (1, ["tree"], "blocked"))
                self.assertIn("HEAD đổi", self.by_id(result)["tree"]["evidence"])
                self.assertIsNone(result["subject"]["content"])

    def test_decision_allowlist(self):
        """Review lát A 🔴1: chỉ ô đúng GO (kèm phiên bản được) là duyệt; biến thể NO-GO/từ chối → `rejected`; ô trống,
        ô mẫu "GO / NO-GO" chưa chọn, chữ khác → `pending_human` (máy không tự nhận là người đã từ chối)."""
        self.setup_xt()
        for decision, state in (
            ("GO", "approved"),
            ("go v1.2.0", "approved"),
            ("NO-GO", "rejected"),
            ("NO GO", "rejected"),
            ("NOGO", "rejected"),
            ("NO–GO", "rejected"),
            ("Từ chối", "rejected"),
            ("Không duyệt", "rejected"),
            ("GO / NO-GO", "pending_human"),
            ("", "pending_human"),
            ("Hoãn", "pending_human"),
            ("GOOD", "pending_human"),
        ):
            with self.subTest(decision=decision):
                self.go_no_go(decision)
                rc, d, p = self.promotion()
                self.assertEqual((rc, d["verdict"], p["state"]), (0, "GO", state), p)

    def test_every_signed_document_counts(self):
        """Review lát A 🟠4: hai GO-NO-GO cùng VERSION — một bản NO-GO là `rejected` bất kể thứ tự file."""
        self.setup_xt()
        self.go_no_go()
        (self.repo / "GO-NO-GO.md").write_text(
            f"# GO/NO-GO v1.2.0\n\n{self.SIGN}| Bảo mật | Chi | NO-GO | {today()} |\n", encoding="utf-8"
        )
        self.commit()
        rc, d, p = self.promotion()
        self.assertEqual((rc, p["state"]), (0, "rejected"))
        self.assertIn("GO-NO-GO.md", p["reasons"][0])
        (self.repo / "GO-NO-GO.md").write_text(
            f"# GO/NO-GO v1.2.0\n\n{self.SIGN}| Bảo mật | Chi | GO | {today(-40)} |\n", encoding="utf-8"
        )
        self.commit()
        _, _, p = self.promotion()
        self.assertEqual(p["state"], "pending_human")
        self.assertIn("hết hạn", p["reasons"][0])

    def test_failing_reports_never_approved(self):
        """ADR-0068 §Xác nhận A end-to-end: 0 test, scan chưa xong → `blocked` dù GO-NO-GO đã ký GO còn hạn."""
        self.go_no_go()
        (self.repo / "zero.xml").write_text("<testsuites/>", encoding="utf-8")
        (self.repo / "pending.sarif").write_text(json.dumps({"runs": [{"tool": {}}]}), encoding="utf-8")
        for src in ("zero.xml", "pending.sarif"):
            with self.subTest(src=src):
                self.setup_xt(acceptance=f"mkdir -p out && cp {src} out/r", acceptance_report="out/r")
                rc, d, p = self.promotion()
                self.assertEqual((rc, p["state"], p["reasons"]), (1, "blocked", ["acceptance"]))

    def test_unsigned_or_bad_date(self):
        """Không có §5 → chưa ký (cùng luật hàng `go_no_go`); ngày dạng số nhưng không có thật → chờ người, không văng."""
        self.setup_xt()
        doc = self.repo / "docs" / "ops" / "GO-NO-GO-v1.2.0.md"
        doc.write_text("# GO/NO-GO v1.2.0\n\nchưa có mục ký\n", encoding="utf-8")
        self.commit()
        rc, d, p = self.promotion()
        self.assertEqual((rc, p["state"], p["reasons"]), (0, "pending_human", ["go_no_go"]))
        self.go_no_go(date="2026-13-40")
        _, _, p = self.promotion()
        self.assertEqual(p["state"], "pending_human")
        self.assertIn("ngày ký không hợp lệ (2026-13-40)", p["reasons"][0])

    def test_expired_future_and_days_key(self):
        self.setup_xt()
        self.go_no_go(date=today(-40))
        _, d, p = self.promotion()
        self.assertEqual((d["verdict"], p["state"]), ("GO", "pending_human"))
        self.assertIn("hết hạn", p["reasons"][0])
        self.setup_xt(release_approval_days="60")
        self.go_no_go(date=today(-40))  # xt.yaml đổi = nội dung đổi: ký lại (D-389)
        self.assertEqual(self.promotion()[2]["state"], "approved")
        for bad in ("0", "x"):  # sai → mặc định 30 ngày
            with self.subTest(bad=bad):
                self.setup_xt(release_approval_days=bad)
                self.go_no_go(date=today(-40))
                _, _, p = self.promotion()
                self.assertEqual(p["state"], "pending_human")
                self.assertIn("hết hạn", p["reasons"][0])
        self.setup_xt()
        self.go_no_go(date=today(1))  # người ký ở múi giờ đi trước UTC (review lát A 🟢11)
        self.assertEqual(self.promotion()[2]["state"], "approved")
        self.go_no_go(date=today(3))
        _, _, p = self.promotion()
        self.assertEqual(p["state"], "pending_human")
        self.assertIn("tương lai", p["reasons"][0])

    def test_content_line_required_and_formats(self):
        """D-389: chữ ký gắn ứng viên bằng dòng `subject: content <64 hex>` — thiếu → chờ người, lý do nói rõ dòng cần ghi
        kèm giá trị; dạng trích dẫn/gạch đầu dòng/backtick, khoá không phân biệt hoa thường đều nhận."""
        self.setup_xt()
        self.go_no_go(content=False)
        _, d, p = self.promotion()
        fp = d["subject"]["content"]
        self.assertRegex(fp, r"^[0-9a-f]{64}$")
        self.assertEqual(fp, xt.subject_fingerprint(self.repo))
        self.assertEqual(p["state"], "pending_human")
        self.assertIn(f"thiếu dòng `subject: content {fp}`", p["reasons"][0])
        for line in (
            f"subject: content {fp}",
            f"> subject: content `{fp}`",
            f"> > - Subject: Content {fp}",
            f"* SUBJECT:content `{fp}`  ",
            f"  + subject : content {fp.upper()}",
        ):
            with self.subTest(line=line):
                self.go_no_go(extra=line, content=False)
                self.assertEqual(self.promotion()[2]["state"], "approved")
        for line in (
            f"subject: content {fp} (ký)",  # chữ thừa sau hex: không phải dòng subject
            f"Ghi chú subject: content {fp}",  # không ở đầu dòng
            f"subject: tree {fp}",
        ):
            with self.subTest(line=line):
                self.go_no_go(extra=line, content=False)
                _, _, p = self.promotion()
                self.assertEqual(p["state"], "pending_human")
                self.assertIn("thiếu dòng `subject: content", p["reasons"][0])

    def test_content_must_match_all_64_hex(self):
        """So đủ 64 hex: 12 ký tự đầu (luật cũ) hay một dòng lệch trong nhiều dòng cùng loại → ứng viên khác."""
        self.setup_xt()
        fp = xt.subject_fingerprint(self.repo)
        other = hashlib.sha256(b"khac").hexdigest()
        for extra in (
            "",  # chỉ có dòng do helper ghi: không lặp
            f"subject: content {fp[:12]}",
            f"subject: content {other}",
            f"subject: content {fp}0",
        ):
            with self.subTest(extra=extra):
                self.go_no_go(extra=extra, content=not extra)
                _, _, p = self.promotion()
                if not extra:
                    self.assertEqual(p["state"], "approved", p)
                    continue
                self.assertEqual(p["state"], "pending_human")
                self.assertIn("chữ ký gắn ứng viên khác", p["reasons"][0])
                self.assertIn(f"`subject: content {fp}`", p["reasons"][0])
        self.go_no_go(extra=f"subject: content {other}")  # dòng đúng (helper) + dòng lệch → lệch
        _, _, p = self.promotion()
        self.assertEqual(p["state"], "pending_human")
        self.assertIn("chữ ký gắn ứng viên khác", p["reasons"][0])

    def test_code_change_after_signing_is_not_approved(self):
        """AUD-HAR-219: ký ở commit A rồi đổi mã (commit B, không khai `release_artifacts`) → không còn `approved`."""
        self.setup_xt()
        self.go_no_go()
        self.assertEqual(self.promotion()[2]["state"], "approved")
        (self.repo / "app.py").write_text("print('khac')\n", encoding="utf-8")
        self.commit()
        rc, d, p = self.promotion()
        self.assertEqual((rc, d["verdict"], p["state"]), (0, "GO", "pending_human"), p)
        self.assertIn("chữ ký gắn ứng viên khác", p["reasons"][0])

    def test_signoff_only_commits_keep_approval(self):
        """Commit chỉ sửa GO-NO-GO/DECISIONS/PROGRESS (commit ký, ghi quyết định) không đổi vân tay nội dung."""
        self.setup_xt()
        self.go_no_go()
        doc = self.repo / "docs" / "ops" / "GO-NO-GO-v1.2.0.md"
        doc.write_text(doc.read_text(encoding="utf-8") + "\nGhi chú sau ký.\n", encoding="utf-8")
        (self.repo / "docs" / "autopilot").mkdir(parents=True)
        (self.repo / "docs" / "autopilot" / "DECISIONS.md").write_text("# Quyết định\n", encoding="utf-8")
        (self.repo / "PROGRESS.md").write_text("# Tiến độ\n", encoding="utf-8")
        self.commit()
        rc, d, p = self.promotion()
        self.assertEqual((rc, p["state"]), (0, "approved"), p)

    def test_subject_excludes_only_signoff_files(self):
        """AUD-HAR-319 (D-393): `subject.content` chỉ loại GO-NO-GO*.md nằm trực tiếp ở `GO_NO_GO_DIRS`, sổ
        `DECISIONS_LOG` và bản tháng cạnh nó (AUD-HAR-329), `PROGRESS.md` gốc và `.autopilot/` — file cùng TÊN ở chỗ khác
        là mã/tài liệu dự án: đổi sau khi
        ký → chờ người ký lại. Vân tay gói stage (`evidence_fingerprint`) giữ luật cũ."""
        self.setup_xt()
        for rel in (
            "src/DECISIONS.md",
            "src/x/GO-NO-GO-y.md",
            "docs/PROGRESS.md",
            "docs/research/DECISIONS.md",
            "docs/ops/old/GO-NO-GO-a.md",
            "src/DECISIONS-2026-11.md",  # bản tháng chỉ loại ở thư mục sổ chính (AUD-HAR-329)
            "docs/autopilot/DECISIONS-2026-1.md",
        ):
            with self.subTest(rel=rel):
                self.go_no_go()
                self.assertEqual(self.promotion()[2]["state"], "approved")
                before = xt.evidence_fingerprint(self.repo)
                f = self.repo / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(f"mã {rel}\n", encoding="utf-8")
                self.commit()
                _, _, p = self.promotion()
                self.assertEqual(p["state"], "pending_human", p)
                self.assertIn("chữ ký gắn ứng viên khác", p["reasons"][0])
                if xt._signoff_excluded(rel):
                    self.assertEqual(xt.evidence_fingerprint(self.repo), before)  # luật cũ: loại theo tên
        self.go_no_go()
        for rel in (
            "docs/ops/GO-NO-GO-x.md",
            "docs/GO-NO-GO-w.md",
            "GO-NO-GO-z.md",
            "docs/autopilot/DECISIONS.md",
            "docs/autopilot/DECISIONS-2026-11.md",  # AUD-HAR-329: chủ dự án ghi quyết định G7 vào bản tháng
            "PROGRESS.md",
            ".autopilot/note.txt",
        ):
            with self.subTest(rel=rel):
                f = self.repo / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(f"ghi {rel}\n", encoding="utf-8")
                self.git("add", "-f", rel)
                self.commit()
                _, _, p = self.promotion()
                self.assertEqual(p["state"], "approved", p)
        before = xt.subject_fingerprint(self.repo)
        (self.repo / "src" / "DECISIONS.md").write_text("đổi chưa commit\n", encoding="utf-8")
        self.assertNotEqual(xt.subject_fingerprint(self.repo), before)  # diff chưa commit cũng tính

    def test_subject_fingerprint_without_git(self):
        self.assertIsNone(xt.subject_fingerprint(self.tmp))

    def test_subject_line_hidden_in_markdown_not_accepted(self):
        """AUD-HAR-320: dòng `subject:` trong khối rào ``` / ~~~ hay chú thích HTML (kể cả nhiều dòng, chưa đóng) người
        ký không thấy khi xem — không nhận; sau khi rào/chú thích đóng thì nhận lại."""
        self.setup_xt()
        fp = xt.subject_fingerprint(self.repo)
        line = f"subject: content {fp}"
        for hidden in (
            f"```\n{line}\n```",
            f"```markdown\n{line}\n```",
            f"~~~\n{line}\n~~~",
            f"> ```\n> {line}\n> ```",
            f"````\n```\n{line}\n````",  # rào ngắn hơn không đóng rào dài
            f"```\n~~~\n{line}\n~~~\n```",  # rào khác ký tự không đóng
            f"```\n``` x\n{line}\n```",  # rào đóng không có chữ sau
            f"<!-- {line} -->",
            f"<!--\n{line}\n-->",
        ):
            with self.subTest(hidden=hidden):
                self.go_no_go(extra=hidden, content=False)
                _, _, p = self.promotion()
                self.assertEqual(p["state"], "pending_human", p)
                self.assertIn("thiếu dòng `subject: content", p["reasons"][0])
        for hidden in (f"```\n{line}", f"<!--\n{line}"):  # chưa đóng: ẩn tới hết file, cả §5 (AUD-HAR-323)
            with self.subTest(hidden=hidden):
                self.go_no_go(extra=hidden, content=False)
                _, _, p = self.promotion()
                self.assertEqual((p["state"], p["reasons"]), ("pending_human", ["go_no_go"]), p)
        for shown in (f"```\nx\n```\n{line}", f"~~~~\n```\n~~~~~\n{line}", f"<!-- ghi chú -->\n{line}"):
            with self.subTest(shown=shown):
                self.go_no_go(extra=shown, content=False)
                self.assertEqual(self.promotion()[2]["state"], "approved")

    def test_subject_line_bom_and_mismatch_message(self):
        """AUD-HAR-320: BOM đầu file không che dòng `subject:` ở dòng 1; dòng lệch in nguyên văn (repr, cắt khi dài) —
        hex kèm dấu câu không hiện ra như hai chuỗi giống nhau."""
        fp = hashlib.sha256(b"x").hexdigest()
        subject = {"content": fp, "digest": None}
        self.assertEqual(xt._subject_problem("G.md", f"\ufeffsubject: content {fp}\n# T\n", subject), "")
        why = xt._subject_problem("G.md", f"- subject: content `{fp}`.\n", subject)
        self.assertIn(repr(f"- subject: content `{fp}`."), why)
        self.assertIn(f"ứng viên này: `subject: content {fp}`", why)
        long = f"subject: content {fp}{'0' * 200}"
        why = xt._subject_problem("G.md", long, subject)
        self.assertIn(repr(long)[:100], why)
        self.assertNotIn(repr(long), why)
        self.assertIn("…", why)

    def test_subject_digest_line_with_artifacts(self):
        """Khai `release_artifacts` → thêm dòng `subject: digest <64 hex>`: thiếu, 12 hex, lệch → chờ người; đủ → duyệt."""
        (self.repo / "dist").mkdir()
        (self.repo / "dist" / "a.tar.gz").write_bytes(b"x")
        self.setup_xt(release_artifacts="dist/a.tar.gz")
        self.go_no_go()
        _, d, p = self.promotion()
        digest = d["subject"]["digest"]
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        self.assertEqual(p["state"], "pending_human")
        self.assertIn(f"thiếu dòng `subject: digest {digest}`", p["reasons"][0])
        for extra in (f"Subject: `{digest[:12]}`", f"subject: digest {digest[:12]}", f"subject: digest {digest[::-1]}"):
            with self.subTest(extra=extra):
                self.go_no_go(extra=extra)
                _, _, p = self.promotion()
                self.assertEqual(p["state"], "pending_human")
        self.go_no_go(extra=f"- subject: digest `{digest}`")
        self.assertEqual(self.promotion()[2]["state"], "approved")
        self.go_no_go(extra=f"subject: digest {digest}", content=False)  # digest đúng không thay dòng content
        _, _, p = self.promotion()
        self.assertEqual(p["state"], "pending_human")
        self.assertIn("thiếu dòng `subject: content", p["reasons"][0])
        _, out, _ = run_main("release-check")
        self.assertIn(f"\nsubject: content {d['subject']['content']}\n", out)
        self.assertIn(f"\nsubject: digest {digest}\n", out)

    def test_text_output_prints_subject_lines(self):
        self.setup_xt()
        _, d, _ = self.promotion()
        _, out, _ = run_main("release-check")
        self.assertIn(f"\nsubject: content {d['subject']['content']}\n", out)
        self.assertNotIn("subject: digest", out)
        self.assertNotIn("commit rồi chạy lại", out)

    def test_text_output_dirty_tree_withholds_subject_lines(self):
        """AUD-HAR-318: cây bẩn (hàng `tree` FAIL) — vân tay gồm diff chưa commit, lệch sau commit: không in dòng
        `subject:` để chép, in nhắc commit rồi chạy lại; JSON vẫn có `subject.content` (máy đọc, không phải để chép)."""
        self.setup_xt()
        (self.repo / "VERSION").write_text("1.2.1\n", encoding="utf-8")
        rc, out, _ = run_main("release-check")
        self.assertEqual(rc, 1)
        self.assertNotIn("subject: content", out)
        self.assertNotIn("chép nguyên", out)
        self.assertIn("cây chưa sạch", out)
        self.assertIn("commit rồi chạy lại", out)
        _, d = self.release()
        self.assertRegex(d["subject"]["content"], r"^[0-9a-f]{64}$")

    def test_text_output_tree_dirty_only_by_signoff_file(self):
        """AUD-HAR-322: cây bẩn chỉ vì GO-NO-GO vừa ghi (file ngoài vân tay) — thông điệp không khẳng định vân tay gồm
        diff chưa commit; chỉ nói cây chưa sạch, commit rồi chạy lại."""
        self.setup_xt()
        before = xt.subject_fingerprint(self.repo)
        (self.repo / "docs" / "ops" / "GO-NO-GO-v1.2.0.md").write_text("# GO/NO-GO v1.2.0\n", encoding="utf-8")
        self.assertEqual(xt.subject_fingerprint(self.repo), before)
        rc, out, _ = run_main("release-check")
        self.assertEqual(rc, 1)
        self.assertNotIn("subject: content", out)
        self.assertNotIn("vân tay gồm diff", out)
        self.assertIn("cây chưa sạch — commit rồi chạy lại", out)

    def sign_doc(self, sign: str) -> str:
        """Ghi và commit GO-NO-GO v1.2.0: dòng `subject:` đúng rồi `sign` (§5); trả nội dung file."""
        fp = xt.subject_fingerprint(self.repo)
        text = f"# GO/NO-GO v1.2.0\n\nsubject: content {fp}\n\n{sign}"
        (self.repo / "docs" / "ops" / "GO-NO-GO-v1.2.0.md").write_text(text, encoding="utf-8")
        self.commit()
        return text

    def test_sign_row_hidden_in_markdown_not_counted(self):
        """AUD-HAR-323: dòng ký §5 trong khối rào ```/~~~ hay chú thích HTML người xem không thấy — không phải chữ ký
        (`go_no_go` N/A BLOCKER, promotion chờ người); `## ` trong khối code không cắt §5. Guard `GO_SIGN` giữ luật riêng."""
        self.setup_xt()
        row = f"| Chủ repo | An | GO | {today()} |\n"
        for hidden in (
            f"{self.SIGN}```\n{row}```\n",
            f"{self.SIGN}~~~markdown\n{row}~~~\n",
            f"{self.SIGN}<!--\n{row}-->\n",
            f"{self.SIGN}```\n{row}",  # rào chưa đóng
            f"```\n{self.SIGN}{row}```\n\n## 5. Ký\n\nchưa ký\n",  # §5 giả trong khối code, §5 thật trống
        ):
            with self.subTest(hidden=hidden):
                text = self.sign_doc(hidden)
                self.assertFalse(xt._go_no_go_signed(text))
                rc, d, p = self.promotion()
                self.assertEqual((rc, self.by_id(d)["go_no_go"]["result"], p["state"]), (0, "N/A", "pending_human"))
                self.assertEqual(p["reasons"], ["go_no_go"])
        for shown in (
            f"{self.SIGN}{row}",
            f"{self.SIGN}```\nx\n```\n{row}",
            f"{self.SIGN}<!-- ghi chú -->\n{row}",
            f"## 5. Ký\n\n```\n## 6. không phải tiêu đề\n```\n\n| Vai trò | Tên | Quyết định | Ngày |\n|---|---|---|---|\n{row}",
        ):
            with self.subTest(shown=shown):
                text = self.sign_doc(shown)
                self.assertEqual(xt._go_sign_rows(text), [("GO", today())])
                rc, d, p = self.promotion()
                self.assertEqual((rc, self.by_id(d)["go_no_go"]["result"], p["state"]), (0, "PASS", "approved"), p)
        for hidden in (
            f"<style>\n{row}</style>\n",
            f"<script>\n{row}</script>\n",
            f"<?\n{row}?>\n",
            f"<![CDATA[\n{row}]]>\n",
            f"<!X\n{row}>\n",
        ):
            with self.subTest(raw_html=hidden):  # review #467 🟠2: raw HTML người không thấy
                self.sign_doc(f"{self.SIGN}{hidden}")
                _, d, p = self.promotion()
                self.assertEqual((self.by_id(d)["go_no_go"]["result"], p["state"]), ("N/A", "pending_human"))

    def test_no_go_row_read_from_raw_section(self):
        """Review #467 🔴1: dòng NO-GO lấy từ §5 THÔ (mọi mục `## 5`) cộng phần hiển thị — bộ lọc Markdown lệch với
        trình xem (ẩn thừa) không được làm mất lời từ chối; GO vẫn chỉ tính phần người thấy."""
        self.setup_xt()
        go = f"| Chủ repo | An | GO | {today()} |\n"
        nogo = f"| Bảo mật | Chi | NO-GO | {today()} |\n"
        for sign in (
            f"{self.SIGN}{go}<!-->\n{nogo}",  # `<!-->`, `<!--->`: chú thích trọn (CommonMark 0.31.2 §4.6)
            f"{self.SIGN}{go}<!--->\n{nogo}",
            f"{self.SIGN}{go}Ghi chú: `<!--` mở chú thích.\n\n{nogo}",  # `<!--` trong code span
            f"{self.SIGN}```\n{nogo}```\n{go}",  # NO-GO trong khối code
            f"{self.SIGN}<!--\n{nogo}-->\n",  # chỉ có NO-GO, bị ẩn: file vẫn được xét
            f"{self.SIGN}{go}```\n## 6. giả\n```\n{nogo}",  # NO-GO hiện, thô nằm sau `## 6` giả
            f"```\n## 5. Ký\n{nogo}```\n\n{self.SIGN}{go}",  # NO-GO ở §5 thô thứ nhất
            # review #467 lượt 2: `## x` trong rào không cắt §5 thô (thô = từ `## 5` đầu tiên tới hết file), dù phần
            # hiển thị ẩn thừa NO-GO
            f"{self.SIGN}{go}```\n## x\n```\n- a\n  ```\n{nogo}",  # rào chưa đóng trong mục danh sách
            f"{self.SIGN}{go}```\n## x\n```\nx <!--\n\n{nogo}",  # chú thích nội dòng + dòng trống
            f"{self.SIGN}{go}```\n## x\n```\n> para\n>     ```\n{nogo}",
            f"{self.SIGN}{go}```\n## x\n```\n<!-- ghi chú --!>\n{nogo}",  # `--!>` đóng chú thích (HTML5)
            f"{self.SIGN}{go}```\n## x\n```\n<!--\n{nogo}",  # ẩn thật, vẫn tính từ chối (chặt)
        ):
            with self.subTest(sign=sign):
                self.sign_doc(sign)
                rc, d, p = self.promotion()
                self.assertEqual((rc, p["state"]), (0, "rejected"), p)
                self.assertIn("NO-GO", p["reasons"][0])
        self.sign_doc(f"{self.SIGN}{go}| Bảo mật | Chi | NO-GO | |\n")  # không ngày: không phải dòng ký
        self.assertEqual(self.promotion()[2]["state"], "approved")

    def test_no_content_fingerprint_never_approved(self):
        """Không tính được vân tay nội dung (không phải repo git/chưa commit) → không gắn được ứng viên, không duyệt."""
        text = f"# GO/NO-GO v1.2.0\n\n{self.SIGN}| Chủ repo | An | GO | {today()} |\n"
        why = xt._approval_problem(self.repo, "G.md", text, {"content": None, "digest": None})
        self.assertIn("không tính được vân tay nội dung", why)
        self.assertEqual(xt.subject_lines({"content": None, "digest": None}), [])

    def test_blocked_and_no_version(self):
        self.setup_xt(acceptance="false")
        rc, d, p = self.promotion()
        self.assertEqual((rc, p["state"], p["reasons"]), (1, "blocked", ["acceptance"]))
        (self.repo / "VERSION").unlink()
        self.setup_xt()
        rc, d, p = self.promotion()
        self.assertEqual((rc, d["verdict"], p["state"]), (0, "GO", "pending_human"))
        self.assertIn("chưa có GO-NO-GO đã ký", p["reasons"][0])


class ReleaseCiCase(TmpDirCase):
    """T-5802 (ADR-0180): API giả của GitHub cho đúng một commit; đồng hồ giả, không gọi mạng và không ngủ thật."""

    SHA = "a" * 40
    WORKFLOW = "ci.yml"

    def run_row(self, **over) -> dict:
        return {
            "id": 7,
            "check_suite_id": 70,
            "run_attempt": 2,
            "event": "push",
            "status": "completed",
            "head_sha": self.SHA,
        } | over

    def check_row(self, **over) -> dict:
        return {
            "id": 700,
            "name": "quality",
            "conclusion": "success",
            "head_sha": self.SHA,
            "app": {"slug": "github-actions"},
        } | over

    def evidence(self, **over) -> dict:
        return {
            "workflow": "ci.yml",
            "run_id": 7,
            "run_attempt": 2,
            "event": "push",
            "commit": self.SHA,
            "check": "quality",
            "check_run_id": 700,
            "conclusion": "success",
        } | over


class ReleaseCiTest(ReleaseCiCase):
    """Chỉ `quality` xanh do GitHub Actions tạo ở đúng commit mới cho gắn thẻ; mọi ca khác dừng."""

    def wait(self, *polls, limit: float = 90) -> dict:
        """Mỗi phần tử `polls` là một lượt hỏi: `(runs, checks)` hoặc ngoại lệ; lượt cuối lặp lại mãi."""
        self.now, self.paths, self.turn = 0.0, [], -1

        def fetch(path: str):
            self.paths.append(path)
            if "/runs?" in path:
                self.turn += 1
            poll = polls[min(self.turn, len(polls) - 1)]
            if isinstance(poll, Exception):
                raise poll
            runs, checks = poll
            return {"workflow_runs": runs} if "/runs?" in path else {"check_runs": checks}

        def sleep(seconds: float) -> None:
            self.now += seconds

        with unittest.mock.patch("builtins.print"):
            return xt_release_ci.wait(
                fetch, "o/r", self.WORKFLOW, self.SHA, limit=limit, clock=lambda: self.now, sleep=sleep
            )

    def refused(self, reason: str, *polls) -> None:
        with self.assertRaisesRegex(xt_release_ci.CiNotGreen, reason):
            self.wait(*polls)

    def test_green_quality_of_the_exact_commit(self):
        self.assertEqual(self.wait(([self.run_row()], [self.check_row()])), self.evidence())
        self.assertEqual(self.now, 0)
        self.assertEqual(
            self.paths,
            [
                f"repos/o/r/actions/workflows/ci.yml/runs?head_sha={self.SHA}&per_page=100",
                "repos/o/r/check-suites/70/check-runs?check_name=quality&filter=latest&per_page=100",
            ],
        )

    def test_waits_until_ci_appears_and_finishes(self):
        running = self.run_row(status="in_progress")
        done = ([self.run_row()], [self.check_row()])
        self.assertEqual(self.wait(([], []), ([running], []), done), self.evidence())
        self.assertEqual(self.now, 60)
        # chạy lại: check cũ (đỏ hay xanh) chưa phải kết quả của lượt đang chạy
        for old in ("failure", "success"):
            with self.subTest(old=old):
                self.wait(([running], [self.check_row(conclusion=old)]), done)
                self.assertEqual(self.now, 30)

    def test_red_cancelled_skipped_or_missing_check_stops_at_once(self):
        for conclusion in ("failure", "cancelled", "skipped", "timed_out", "neutral", "action_required", "stale", None):
            with self.subTest(conclusion=conclusion):
                self.refused("quality", ([self.run_row()], [self.check_row(conclusion=conclusion)]))
                self.assertEqual(self.now, 0)
        self.refused("không có check quality: thêm job.*XT_CI_WORKFLOW", ([self.run_row()], []))

    def test_check_of_other_app_name_or_commit_is_not_accepted(self):
        for over in ({"app": {"slug": "evil"}}, {"app": None}, {"name": "quality-2"}, {"head_sha": "b" * 40}):
            with self.subTest(over=over):
                self.refused("không có check", ([self.run_row()], [self.check_row(**over)]))
        red = self.check_row(conclusion="failure")
        self.refused("failure", ([self.run_row()], [red, self.check_row(id=900, app={"slug": "evil"})]))

    def test_absent_or_foreign_run_times_out(self):
        self.refused("quá 1 phút.*chưa có lượt", ([], []))
        self.assertEqual(self.now, 90)
        # CI của PR chạy trên commit merge tạm, không phải commit này
        for over in ({"event": "pull_request"}, {"head_sha": "b" * 40}):
            with self.subTest(over=over):
                self.refused("chưa có lượt", ([self.run_row(**over)], [self.check_row()]))
        self.refused("in_progress", ([self.run_row(status="in_progress")], [self.check_row()]))

    def test_newest_run_and_check_decide(self):
        old, new = self.run_row(), self.run_row(id=8, check_suite_id=80, event="workflow_dispatch")
        for runs in ([old, new], [new, old]):
            doc = self.wait((runs, [self.check_row(id=700, conclusion="failure"), self.check_row(id=701)]))
            self.assertEqual(doc, self.evidence(run_id=8, event="workflow_dispatch", check_run_id=701))
            self.assertIn("check-suites/80/", self.paths[-1])
        self.refused("failure", ([old], [self.check_row(id=701, conclusion="failure"), self.check_row(id=700)]))

    def test_api_errors_are_retried_then_stop(self):
        down = xt_release_ci.ApiError("HTTP 502")
        done = ([self.run_row()], [self.check_row()])
        self.assertEqual(self.wait(down, down, done), self.evidence())
        self.refused("HTTP 502", down)
        self.assertEqual(self.now, 60)  # 3 lần liền
        self.wait(down, down, ([], []), down, down, done, limit=600)  # lượt đọc được xoá bộ đếm
        self.assertEqual(self.now, 150)

    def test_malformed_answers_are_errors_not_green(self):
        for runs, checks in (
            (None, []),
            (["x"], []),
            ([self.run_row(id="7")], []),
            ([self.run_row(id=True)], []),
            ([self.run_row(check_suite_id=None)], []),
            ([self.run_row(run_attempt=None)], [self.check_row()]),
            ([self.run_row()], [self.check_row(id=None)]),
        ):
            with self.subTest(runs=runs, checks=checks):
                self.refused("API GitHub lỗi", (runs, checks))
        with self.assertRaises(xt_release_ci.ApiError):
            xt_release_ci.probe(lambda path: [], "o/r", "ci.yml", self.SHA)

    def test_gh_api_failures(self):
        done = subprocess.CompletedProcess
        for result, reason in (
            (done([], 1, "", "gh: Not Found (HTTP 404)\n"), "404"),
            (done([], 1, "", ""), "thoát 1"),
            (done([], 0, "<html>", ""), "JSON"),
            (FileNotFoundError("gh"), "không chạy được gh"),
            (subprocess.TimeoutExpired("gh", 30), "không chạy được gh"),
        ):
            effect = {"side_effect": result} if isinstance(result, Exception) else {"return_value": result}
            with self.subTest(reason=reason), unittest.mock.patch.object(xt_release_ci.subprocess, "run", **effect):
                with self.assertRaisesRegex(xt_release_ci.ApiError, reason):
                    xt_release_ci.gh_api("x")
        ok = done([], 0, '{"a": 1}', "")
        with unittest.mock.patch.object(xt_release_ci.subprocess, "run", return_value=ok) as run:
            self.assertEqual(xt_release_ci.gh_api("x"), {"a": 1})
        self.assertEqual(run.call_args.args[0], ["gh", "api", "x"])

    def test_padded_workflow_name_is_accepted_like_the_steward(self):
        env = {"GITHUB_REPOSITORY": "o/r", "TARGET": self.SHA, "CI_WORKFLOW": " ci.yml "}
        with (
            unittest.mock.patch.dict(os.environ, env | {"GITHUB_OUTPUT": str(self.tmp / "out")}),
            unittest.mock.patch.object(xt_release_ci, "wait", return_value=self.evidence()) as wait,
            unittest.mock.patch("builtins.print"),
        ):
            self.assertEqual(xt_release_ci.main(), 0)
        self.assertEqual(wait.call_args.args[1:], ("o/r", "ci.yml", self.SHA))

    def test_bad_input_never_reaches_the_api(self):
        good = {"GITHUB_REPOSITORY": "o/r", "TARGET": self.SHA, "CI_WORKFLOW": "ci.yml"}
        for key, value in (
            ("GITHUB_REPOSITORY", "o"),
            ("TARGET", "main"),
            ("CI_WORKFLOW", "../ci.yml"),
            ("TARGET", ""),
        ):
            with self.subTest(key=key, value=value):
                env = good | {key: value, "GITHUB_OUTPUT": str(self.tmp / "out")}
                with (
                    unittest.mock.patch.dict(os.environ, env),
                    unittest.mock.patch.object(xt_release_ci, "gh_api") as api,
                    unittest.mock.patch("builtins.print") as printed,
                ):
                    self.assertEqual(xt_release_ci.main(), 1)
                self.assertIn("::error::", printed.call_args.args[0])
                api.assert_not_called()
                self.assertFalse((self.tmp / "out").exists())


class ReleaseCiWorkflowTest(ReleaseCiCase):
    """Chạy đúng script của hai bước workflow; quyền, thứ tự và điều kiện của job."""

    def setUp(self):
        super().setUp()
        self.jobs = ci_jobs((WORKFLOWS / "release-tag.yml").read_text(encoding="utf-8"))

    def bash(self, script: str, env: dict) -> tuple[int, str, str]:
        output = self.tmp / "github_output"
        output.write_text("", encoding="utf-8")
        run = subprocess.run(
            ["bash", "-c", script],
            env=dict(os.environ, GITHUB_OUTPUT=str(output), RUNNER_TEMP=str(self.tmp), **env),
            capture_output=True,
            text=True,
            cwd=self.tmp,
            timeout=120,
            check=False,
        )
        return run.returncode, run.stdout + run.stderr, output.read_text(encoding="utf-8")

    def ci_step(self, conclusion: str) -> tuple[int, str, str]:
        script = step_run(self.jobs["approve"], "ci")
        self.assertTrue(script, "job approve thiếu bước chờ CI")
        shim = self.tmp / "bin"
        shim.mkdir(exist_ok=True)
        gh, python = shim / "gh", shim / "python3"
        runs = json.dumps({"workflow_runs": [self.run_row()]})
        checks = json.dumps({"check_runs": [self.check_row(conclusion=conclusion)]})
        gh.write_text(f"#!/bin/sh\ncase \"$2\" in */runs\\?*) echo '{runs}';; *) echo '{checks}';; esac\n", "utf-8")
        gh.chmod(0o755)
        # Script bọc thay cho symlink: giữ môi trường ảo nên coverage đo được tiến trình con.
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', "utf-8")
        python.chmod(0o755)
        env = {"GITHUB_WORKSPACE": str(ROOT), "GITHUB_REPOSITORY": "o/r", "TARGET": self.SHA, "CI_WORKFLOW": "ci.yml"}
        return self.bash(script, env | {"PATH": f"{shim}{os.pathsep}{os.environ['PATH']}"})

    def test_step_records_green_and_refuses_red(self):
        code, log, output = self.ci_step("success")
        self.assertEqual(code, 0, log)
        self.assertEqual(json.loads(output.removeprefix("ci=")), self.evidence())
        self.assertEqual(output.count("\n"), 1)
        code, log, output = self.ci_step("failure")
        self.assertEqual((code, output), (1, ""), log)
        self.assertIn("::error::", log)
        self.assertIn("gh run rerun 7", log)

    def test_waits_only_for_an_approved_candidate_within_the_job_limit(self):
        approve = self.jobs["approve"]
        step = next((b for b in ci_steps(approve) if "\n        id: ci\n" in b), "")
        self.assertIn("\n        if: steps.approval.outputs.approved == 'true'\n", step)
        self.assertLess(approve.index("id: approval"), approve.index("id: ci\n"))
        self.assertIn("      ci: ${{ steps.ci.outputs.ci }}\n", approve)
        # trần chờ của script + 15 phút cho các bước trước vẫn nằm trong trần job, để lỗi quá giờ có lời giải thích
        self.assertGreaterEqual(
            int(job_key(approve, "timeout-minutes").split()[0]), xt_release_ci.WAIT_SECONDS // 60 + 15
        )
        self.assertGreaterEqual(xt_release_ci.WAIT_SECONDS, 25 * 60)

    def test_read_permissions_are_minimal(self):
        block = self.jobs["approve"].split("    permissions:\n", 1)[1].split("    outputs:\n", 1)[0]
        got = {line.split("#")[0].strip() for line in block.splitlines()}
        self.assertEqual(got, {"contents: read", "pull-requests: read", "actions: read", "checks: read"})
        self.assertNotIn("checks:", self.jobs["tag"])

    def receipt_step(self, ci: str) -> tuple[int, str, str]:
        archive = self.tmp / "a.tar.gz"
        archive.write_bytes(b"bytes")
        env = {"ARCHIVE": str(archive), "TARGET": self.SHA, "V": "1.2.3", "GITHUB_REPOSITORY": "Org/Sample", "CI": ci}
        return self.bash(step_run(self.jobs["tag"], "receipt"), env)

    def test_receipts_keep_the_old_bytes_and_add_ci_file(self):
        ci = json.dumps(self.evidence(), separators=(",", ":"))
        code, log, output = self.receipt_step(ci)
        self.assertEqual(code, 0, log)
        base = {
            "repo": "org/sample",
            "tag": "v1.2.3",
            "commit": self.SHA,
            "sha256": hashlib.sha256(b"bytes").hexdigest(),
        }
        # Bản khung đã cài ở dự án đích so biên nhận cũ từng byte (xt_distribution.downloaded_archive): không thêm khoá.
        old = json.dumps(base | {"promotion": "approved"}, separators=(",", ":")) + "\n"
        self.assertEqual((self.tmp / "Sample-v1.2.3.promotion.json").read_text(encoding="utf-8"), old)
        new = self.tmp / "Sample-v1.2.3.ci.json"
        self.assertIn(f"ci={new}\n", output)
        self.assertEqual(json.loads(new.read_text(encoding="utf-8")), base | {"ci": self.evidence()})

    def test_receipt_refuses_missing_red_or_foreign_evidence(self):
        for doc in ({}, self.evidence(conclusion="failure"), self.evidence(commit="b" * 40)):
            with self.subTest(doc=doc):
                code, log, output = self.receipt_step(json.dumps(doc, separators=(",", ":")) if doc else "")
                self.assertEqual((code, output), (1, ""), log)
                self.assertFalse((self.tmp / "Sample-v1.2.3.promotion.json").exists())

    def test_ci_receipt_is_attested_before_the_tag_and_published(self):
        tag = self.jobs["tag"]
        attest = tag.index("subject-path: ${{ steps.receipt.outputs.ci }}")
        self.assertLess(attest, tag.index("git push origin"))
        publish = next(b for b in ci_steps(tag) if "gh release create" in b)
        self.assertIn('"$ARCHIVE" "$RECEIPT" "$CI_RECEIPT"', publish)
        self.assertLess(publish.index('cmp -s "$CI_RECEIPT" "$dir"/*.ci.json'), publish.index("--draft=false"))


class SubjectExcludeWorkTreeTest(TmpDirCase):
    """AUD-TEST-091: nửa pathspec `SUBJECT_EXCLUDE` của `subject_fingerprint` (diff so HEAD + file chưa track) — file
    loại trừ sửa chưa commit hay chưa track → vân tay không đổi; file cùng tên ở chỗ khác → đổi. Dự án ở gốc repo và ở
    thư mục con (pathspec tính từ dự án). Mutant `SUBJECT_EXCLUDE = []` làm ca loại trừ đỏ."""

    EXCLUDED = (
        "docs/ops/GO-NO-GO-v1.md",
        "docs/GO-NO-GO.md",
        "GO-NO-GO-x.md",
        xt.DECISIONS_LOG,
        "docs/autopilot/DECISIONS-2026-11.md",  # AUD-HAR-329: bản tháng cạnh sổ chính (`decision_logs`)
        "PROGRESS.md",
    )
    COUNTED = (
        "src/DECISIONS.md",
        "src/DECISIONS-2026-10.md",
        "docs/autopilot/old/DECISIONS-2026-10.md",
        "docs/autopilot/DECISIONS-2026-1.md",
        "docs/autopilot/DECISIONS-2026-10.md.bak",
        "docs/autopilot/XDECISIONS-2026-10.md",
        "docs/PROGRESS.md",
        "docs/ops/old/GO-NO-GO-a.md",
        "docs/ops/GO-NO-GO-x.txt",
        "src/a.py",
    )

    def project(self, name: str, sub: str, files: tuple) -> Path:
        """Repo mới `name`, dự án ở `sub` (rỗng = gốc), commit `seed.txt` và `files` (nội dung `v0`)."""
        root = self.tmp / name
        root.mkdir()
        base = root / sub if sub else root
        for rel in ("seed.txt", *files):
            f = base / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("v0\n", encoding="utf-8")
        for args in (("init", "-q", "-b", "main"), ("add", "-A"), ("commit", "-q", "-m", "c")):
            xt._git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args).check_returncode()
        return base

    def assert_effect(self, base: Path, rel: str, write: str, restore: str) -> None:
        """Ghi `write` vào `rel` (chưa commit): loại trừ → vân tay giữ nguyên, còn lại → đổi; trả lại trạng thái cũ."""
        before = xt.subject_fingerprint(base)
        self.assertRegex(before, r"^[0-9a-f]{64}$")
        f = base / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(write, encoding="utf-8")
        after = xt.subject_fingerprint(base)
        if rel in self.EXCLUDED:
            self.assertEqual(after, before, rel)
        else:
            self.assertNotEqual(after, before, rel)
        if restore:
            f.write_text(restore, encoding="utf-8")
        else:
            f.unlink()
        self.assertEqual(xt.subject_fingerprint(base), before, rel)

    def test_subject_excluded_same_set(self):
        """Nửa `ls-tree` (`_subject_excluded`) cùng tập với nửa pathspec: bản tháng chỉ ở thư mục sổ chính (AUD-HAR-329)."""
        for rel in self.EXCLUDED:
            self.assertTrue(xt._subject_excluded(rel), rel)
        for rel in self.COUNTED:
            self.assertFalse(xt._subject_excluded(rel), rel)

    def test_uncommitted_and_untracked(self):
        for sub in ("", "apps/web"):
            tracked = self.project(f"tracked{len(sub)}", sub, (*self.EXCLUDED, *self.COUNTED))
            untracked = self.project(f"untracked{len(sub)}", sub, ())
            for rel in (*self.EXCLUDED, *self.COUNTED):
                with self.subTest(sub=sub, rel=rel, kind="diff"):
                    self.assert_effect(tracked, rel, "v1 chưa commit\n", "v0\n")
                with self.subTest(sub=sub, rel=rel, kind="untracked"):
                    self.assert_effect(untracked, rel, "mới, chưa track\n", "")


class MarkdownShownTest(unittest.TestCase):
    """AUD-HAR-322: `_markdown_shown` — rào trong mục danh sách, khối code thụt 4 cách, chú thích HTML và rào không nuốt
    nhau; khối chứa (danh sách, trích dẫn) đóng thì rào đóng theo."""

    LINE = "subject: content " + "a" * 64

    def assert_hidden(self, text: str) -> None:
        self.assertNotIn(self.LINE, xt._markdown_shown(text), text)

    def assert_shown(self, text: str) -> None:
        self.assertIn(self.LINE, xt._markdown_shown(text), text)

    def test_inline_html_spanning_lines_is_hidden(self):
        """AUD-HAR-324: HTML giữa dòng mà GitHub không hiện (`<?…?>`, CDATA, `<!X…>`, thẻ xuống dòng) không được tính."""
        s = self.LINE
        for text in (
            f"x <?a\n{s}\n?>",
            f"x <![CDATA[\n{s}\n]]>",
            f"x <!a\n{s}\n>",
            f'x <span title="\n{s}\n">chữ</span>',
            f"x <a\n  href='\n{s}\n' hidden>",
            f"`a` x <?a\r\n{s}\r\n?>",
            f"một ` lẻ x <?a\n{s}\n?>",  # backtick không đóng là chữ
            f"x <![CDATA[ y <b z= <?a\n{s}\n?>",  # mở không đóng, thẻ hỏng: phần sau vẫn xét
        ):
            with self.subTest(text):
                self.assertNotIn(s, self.seen(text))
                self.assertIn(s, xt._markdown_shown(text))  # bản guard đọc: vẫn thấy, nên vẫn chặn ghi

    def seen(self, text: str) -> str:
        return str(xt._sibling_imports("xt_release_read").seen(xt, text))

    def test_hidden_html_never_builds_a_signature(self):
        """Rà #1417 🔴: bỏ HTML rồi nối hai dòng thô tạo ra dòng ký không có trong tệp, guard không thấy lúc ghi."""
        row = "| Chủ repo | An | GO | 2026-12-23 |"
        self.assertEqual(xt._go_signers(f"## 5. Ký\n{row}\n"), ["An"])
        for forged in (
            "| Chủ repo | An <?x\n?> | GO | 2026-12-23 |",
            "| Chủ repo | An | GO | <a\n>2026-12-23 |",
            f"{row} <a\n>",
            f"<a\n>{row}",
            f"## 6. Sau <a\n>\n{row}",
        ):
            with self.subTest(forged):
                self.assertEqual(xt._go_signers(f"## 5. Ký\n{forged}\n"), [])

    def test_hiding_a_blocking_row_never_approves(self):
        """Rà lại #1417 🟠: bọc dòng `Xem lại` hay dòng `agent` trong thẻ vắt dòng thì bản đó vẫn chờ người, không biến mất."""
        read, digest = xt._sibling_imports("xt_release_read"), "b" * 64
        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        gone, subject = Path("/khong-co"), {"content": digest}
        good = f"| Chủ repo | An | GO | {today} |"
        doc = f"subject: content {digest}\n\n## 5. Ký\n\n{good}\n"
        self.assertEqual(xt._approval_problem(gone, "G.md", doc, subject), "")
        self.assertTrue(read.signed(xt, doc))
        for row in (f"| QA | Bình | GO | {today} |", f"| Agent | agent | GO | {today} |"):
            with self.subTest(row):
                hidden = f'{doc}\nx <a title="\n{row}\n">\n'
                self.assertEqual(len(xt._go_signers(hidden)), 2)
                self.assertIn("người mở tệp không thấy", xt._approval_problem(gone, "G.md", hidden, subject))
        only = doc.replace(good, f'x <a title="\n{good}\n">')
        self.assertTrue(xt._go_no_go_signed(only))  # vẫn vào danh sách xét, để lý do chặn không mất
        self.assertFalse(read.signed(xt, only))  # nhưng không được báo là đã ký

    def test_hidden_html_never_rebinds_a_signature(self):
        """Rà #1417 🔴: chữ ký của người cho mã X không được chuyển sang mã Y bằng dòng `subject:` cũ giấu trong thẻ."""
        old, new = "a" * 64, "b" * 64
        subject = {"content": new}
        self.assertEqual(xt._subject_problem("GO", f"subject: content {new}\n", subject), "")
        for text in (
            f'x <a title="\nsubject: content {old}\n">\nsub<b\n>ject: content {new}',
            f'x <a title="\nsubject: content {old}\n">\nsubject: content {new}',
            f'x <a title="\nsubject: content {new}\n">',
        ):
            with self.subTest(text):
                self.assertNotEqual(xt._subject_problem("GO", text, subject), "")

    def test_literal_angle_brackets_stay_visible(self):
        """AUD-HAR-324, đối chứng: code span, `\\<`, không đóng, dòng trống ngắt đoạn, so sánh `<` — trình xem vẫn hiện."""
        s = self.LINE
        for text in (
            f"x `<?` y\n{s}\n?>",
            f"x ``<![CDATA[\n{s}\n]]>``",
            f"x \\<?a\n{s}\n?>",
            f"x <?a\n\n{s}\n?>",
            f"x <?a\n{s}",
            f"x <?a <?b\n{s}\n<!c <!d\n` e",
            f"a < b\n{s}\n> c",
            f"<https://example.com>\n{s}\n<br>",
            f'x <span title="t">\n{s}\n</span>',
        ):
            with self.subTest(text):
                self.assertIn(s, self.seen(text))

    def test_list_item_fences(self):
        s = self.LINE
        for text in (
            f"- ```\n  {s}\n  ```",
            f"1. ```\n   {s}\n   ```",
            f"* ~~~ markdown\n  {s}\n  ~~~",
            f"> - ```\n>   {s}\n>   ```",
            f"- ```\n  x\n- ~~~\n  y\n  ~~~\n```\n{s}\n```",  # mục mới đóng rào mục cũ, mở rào mới
            f"- ```\n  x\n- ```\n  {s}\n  ```",
        ):
            with self.subTest(text=text):
                self.assert_hidden(text)
        for text in (
            f"- ```\n  x\n  ```\n{s}",
            f"- ```\n  x\n{s}",  # dòng thụt ít hơn mục: mục (và rào) đã đóng
            f"- ``` a`b\n{s}",  # backtick trong chuỗi info của rào backtick: không phải rào
        ):
            with self.subTest(text=text):
                self.assert_shown(text)

    def test_container_end_closes_fence(self):
        """Trích dẫn đóng (dòng không `>`) thì rào trong nó đóng theo: dòng rào kế tiếp là rào MỞ, không phải rào đóng."""
        s = self.LINE
        self.assert_hidden(f"> ```\n```\n{s}\n```")
        self.assert_shown(f"> ```\n> x\n{s}")
        self.assert_hidden(f"```\n> ```\n{s}\n```")  # `> ```` trong rào gốc là nội dung, không đóng
        self.assert_hidden(f"```\n    ```\n{s}\n```")  # thụt ≥ 4 so với rào: nội dung, không đóng

    def test_indented_code(self):
        s = self.LINE
        for text in (
            f"    {s}",
            f"para\n\n    {s}",
            f"## 5. Ký\n    {s}",
            f"<!-- x -->\n    {s}",
            f"```\nx\n```\n    {s}",
            f"\t{s}",
            f"\n    x\n\n    {s}",
            f"---\n    {s}",  # review #467: sau đường kẻ, gạch setext, bảng, định nghĩa link, HTML, tiêu đề trong trích dẫn
            f"* * *\n    {s}",
            f"para\n===\n    {s}",
            f"| a | b |\n|---|---|\n| 1 | 2 |\n    {s}",
            f"[a]: /u\n    {s}",
            f"<pre>\n</pre>\n    {s}",
            f"para\n<style>x</style>\n    {s}",  # sau khối HTML ẩn
            f"para\n```\nx\n```\n    {s}",  # sau rào đóng
            f"> ## H\n    {s}",
            f"    ```\n```\n{s}\n```",  # rào trong khối thụt là nội dung — dòng sau là rào mở
        ):
            with self.subTest(text=text):
                self.assert_hidden(text)
        for text in (f"para\n    {s}", f"- mục\n    {s}", f"para <!-- c -->\n    {s}"):
            with self.subTest(text=text):
                self.assert_shown(text)

    def test_comment_and_fence_do_not_swallow_each_other(self):
        s = self.LINE
        for text in (
            f"```html\n<!-- a\n```\n{s}",
            f"<!--\n```\n-->\n{s}",
            f"~~~\n<!--\n~~~\n<!-- b -->\n{s}",
            f"<!-- a --> {s}",
        ):
            with self.subTest(text=text):
                self.assert_shown(text)
        for text in (
            f"<!--\n```\n-->\n```\n-->\n{s}\n```",  # rào thật sau chú thích: tách rào trước sẽ lộ dòng này
            f"<!--\n```\n{s}\n```\n-->",
            f"x <!-- a\n{s}\n-->",
            f"<!-- a -->\n<!--\n{s}",
        ):
            with self.subTest(text=text):
                self.assert_hidden(text)

    def test_shown_text_keeps_original_line(self):
        self.assertEqual(xt._markdown_shown("\ufeffa\t<!-- x -->b\r\n```\nc\n```\r\nd"), "a\tb\r\nd")
        self.assertEqual(xt._markdown_shown("    \nx <!-- a --> y <!-- b --> z"), "    \nx  y  z")
        self.assertEqual(xt._markdown_shown("a --> b --!> c"), "a --> b --!> c")  # đuôi lẻ là chữ, không bị bỏ

    def test_reviewer_mutants(self):
        """Review #467: mutant sống M2/M18/M20/M29."""
        s = self.LINE
        self.assert_shown(f"``` a`b\n{s}")  # M2: info có backtick — không phải rào
        self.assert_hidden(f"  ```\n{s}\n  ```")  # M18: rào thụt không dấu mục — dòng thụt ít hơn vẫn trong rào
        self.assert_shown(f"   {s}")  # M20: 3 cách là đoạn văn
        self.assert_shown(f"> ```\n> x\n> ```\n> {s}")  # M29: rào đóng xét sau tiền tố `>`

    def test_comment_edges(self):
        """Review #467 🔴1(b)(c): `<!-->`/`<!--->` đóng cùng dòng; `<!--` trong code span một dòng không mở chú thích."""
        s = self.LINE
        for text in (
            f"<!-->\n{s}",
            f"<!--->\n{s}",
            f"<!-- a --->{s}",
            f"<!-- a <!-->{s}",  # `-->` của `<!-->` đóng chú thích đang mở
            f"a --> {s}",  # `-->` không có chú thích mở: chữ thường
            f"a --!> {s}",
            f"<!-- a --!>\n{s}",  # `--!>` đóng chú thích (HTML5; CodeQL py/bad-tag-filter)
            f"<!--\na --!> {s}",
            f"`<!--` {s}",
            f"``a ` <!-- b`` {s}",
            f"`x` <!-- a --> `<!--` {s}",
        ):
            with self.subTest(text=text):
                self.assert_shown(text)
        for text in (f"` <!-- {s}", f"`` <!-- ` {s}", f"x `a` <!--\n{s}", f"`<!--\n{s}`"):
            with self.subTest(text=text):
                self.assert_hidden(text)

    def test_raw_html_blocks(self):
        """Review #467 🟠2: khối HTML trình xem không hiện (CommonMark loại 1 script/style, 3 `<?`, 4 `<!X`, 5 CDATA) bị
        ẩn tới dòng có đuôi đóng; `<pre>`/`<textarea>` vẫn hiện; dòng sau khối đóng hiện lại."""
        s = self.LINE
        for text in (
            f"<style>\n{s}\n</style>",
            f"<SCRIPT type=x>\n{s}\n</Script>",
            f"<script>\n{s}",
            f"<?\n{s}\n?>",
            f"<![CDATA[\n{s}\n]]>",
            f"<!X\n{s}\n>",
            f"   <style>\n{s}",
            f"> <style>\n> {s}\n> </style>",
            f"para\n<style>\n{s}\n</style>",
            f"<style>x</style> {s}",
        ):
            with self.subTest(text=text):
                self.assert_hidden(text)
        for text in (
            f"<pre>\n{s}\n</pre>",
            f"<textarea>\n{s}\n</textarea>",
            f"<style>\nx\n</style>\n{s}",
            f"<script>\nx\n</SCRIPT>\n{s}",  # đuôi đóng không phân biệt hoa thường (mutant R9)
            f"<style>x</style>\n{s}",
            f"<!DOCTYPE html>\n{s}",
            f"<styles>\n{s}",
            f"<scriptx\n{s}",
            f"<!-- a -->\n{s}",
            f"```\n<style>\n```\n{s}",
            f"<!--\n<style>\n-->\n{s}",
        ):
            with self.subTest(text=text):
                self.assert_shown(text)

    def test_comment_scan_linear(self):
        """Review #467 🟠1: dòng nhiều chú thích / code span — duyệt một lượt, không cắt chuỗi mỗi lần (bậc hai). So thời
        gian N và 4N (đo xen kẽ, tốt nhất 5 lần, tắt GC — GC theo số đối tượng làm tuyến tính trông như ≈ 6×): tuyến tính
        ≈ 4×, bậc hai ≈ 16× (đo được 21–31×) — ngưỡng 8× chừa lề cả hai phía khi máy bận (gate chạy song song); không
        dùng trần tuyệt đối (chập chờn theo máy)."""

        def timed(text: str) -> float:
            gc.disable()
            try:
                start = time.process_time()
                shown = xt._markdown_shown(text)
                spent = time.process_time() - start
            finally:
                gc.enable()
            self.assertTrue(shown.endswith("x"))
            return spent

        for unit in ("<!-- -->", "`a` ", "<!-- a -->`b`"):
            with self.subTest(unit=unit):
                small, big = unit * 25_000 + "`x", unit * 100_000 + "`x"
                rounds = [(timed(small), timed(big)) for _ in range(5)]
                one, four = min(a for a, _ in rounds), min(b for _, b in rounds)
                self.assertLess(four, 8 * one, (one, four))


class FenceRegexIsolationTest(unittest.TestCase):
    """Review #466 🔴: rào của bộ lọc dòng `subject:` không được đè `FENCE_RE` của PROGRESS/PLAN/bảng audit."""

    def test_progress_and_plan_fences_unchanged(self):
        for text in ("## A\n```\nx\n````\n## B\n", "## A\n> ```\n## B\n"):
            with self.subTest(text=text):
                self.assertEqual([n for n, _ in xt.progress_sections(text)], ["A", "B"])
        self.assertIsNot(xt.FENCE_RE, xt.SHOWN_FENCE_RE)
        self.assertEqual(xt.FENCE_RE.pattern, r"^\s*(```|~~~)")


class ReleaseReadTest(ReleaseCase):
    """AUD-HAR-216/428/690: GO-NO-GO chỉ tính đúng bản và đúng dự án; mảnh changelog chưa gộp thì không cắt bản."""

    SIGNED = (
        "## 5. Ký\n\n| Vai trò | Tên | Quyết định | Ngày |\n|---|---|---|---|\n| Chủ repo | An | GO | 2026-12-01 |\n"
    )

    def setUp(self):
        super().setUp()
        (self.repo / "VERSION").write_text("1.2.0\n", encoding="utf-8")
        self.doc = self.repo / "docs" / "ops" / "GO-NO-GO-old.md"

    def go_row(self, text: str) -> dict:
        self.doc.write_text(text, encoding="utf-8")
        return xt._release_go_no_go(self.repo)

    def test_fence_before_title_is_not_this_version(self):
        fence = "```sh\n# v1.2.0 build\n```\n\n"
        for name, text in (
            ("khối rào", fence + "# GO/NO-GO v1.1.0\n\n" + self.SIGNED),
            ("chú thích", "<!--\n# v1.2.0\n-->\n# GO/NO-GO v1.1.0\n\n" + self.SIGNED),
            ("frontmatter", "---\n# v1.2.0\n---\n# GO/NO-GO v1.1.0\n\n" + self.SIGNED),
            ("bản chỉ hiện trong chú thích cùng dòng", "# GO/NO-GO <!-- v1.2.0 --> v1.1.0\n\n" + self.SIGNED),
        ):
            with self.subTest(name):
                self.assertEqual(self.go_row(text)["result"], "N/A")

    def test_plain_title_still_counts(self):
        for name, text in (
            ("thường", "# GO/NO-GO v1.2.0\n\n" + self.SIGNED),
            ("BOM", "\ufeff# GO/NO-GO v1.2.0\n\n" + self.SIGNED),
            ("frontmatter", "---\n# v1.1.0\n---\n# GO/NO-GO v1.2.0\n\n" + self.SIGNED),
            ("khối rào sau tiêu đề", "# GO/NO-GO v1.2.0\n\n```\n# v1.1.0\n```\n\n" + self.SIGNED),
        ):
            with self.subTest(name):
                self.assertEqual(self.go_row(text)["result"], "PASS")

    def test_refusal_counts_under_either_reading(self):
        refusal = self.SIGNED.replace("| GO |", "| NO-GO |")
        for name, text in (
            ("tiêu đề thô", "```\n# v1.2.0\n```\n# GO/NO-GO v1.1.0\n\n" + refusal),
            ("tiêu đề hiển thị", "```\n# v1.1.0\n```\n# GO/NO-GO v1.2.0\n\n" + refusal),
        ):
            with self.subTest(name):
                self.doc.write_text(text, encoding="utf-8")
                self.assertEqual([r for r, _ in xt._signed_go_no_go(self.repo)], ["docs/ops/GO-NO-GO-old.md"])

    def test_unreadable_go_no_go_fails_closed(self):
        self.doc.write_bytes(b"\xff\xfe")
        row = xt._release_go_no_go(self.repo)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("không đọc được docs/ops/GO-NO-GO-old.md", row["evidence"])

    def test_go_no_go_outside_project_through_symlink_fails(self):
        out = self.tmp / "out" / "ops"
        out.mkdir(parents=True)
        (out / "GO-NO-GO-v1.2.0.md").write_text("# GO/NO-GO v1.2.0\n\n" + self.SIGNED, encoding="utf-8")
        docs = self.repo / "docs"
        docs.rename(self.repo / "docs-real")
        docs.symlink_to(self.tmp / "out", target_is_directory=True)
        row = xt._release_go_no_go(self.repo)
        self.assertEqual(row["result"], "FAIL", row)
        self.assertIn("ngoài dự án", row["evidence"])
        docs.unlink()  # đối chứng: symlink trỏ trong dự án vẫn đọc được
        (self.repo / "docs-real" / "ops" / "GO-NO-GO-v1.2.0.md").write_text(
            "# GO/NO-GO v1.2.0\n\n" + self.SIGNED, encoding="utf-8"
        )
        docs.symlink_to("docs-real", target_is_directory=True)
        self.assertEqual(xt._release_go_no_go(self.repo)["result"], "PASS")

    def test_hidden_signature_row_says_why(self):
        """Rà #1417: dòng ký bị thẻ che thì hàng `go_no_go` nói đúng lý do, không mời ký thêm một dòng."""
        self.setup_xt()
        (self.repo / "docs" / "ops").mkdir(parents=True, exist_ok=True)
        row = "| Chủ repo | An | GO | 2026-12-23 |"
        (self.repo / "docs" / "ops" / "GO-NO-GO-v1.2.0.md").write_text(
            f'# GO/NO-GO v1.2.0\n\n## 5. Ký\n\nx <a title="\n{row}\n">\n', encoding="utf-8"
        )
        got = xt._release_go_no_go(self.repo)
        self.assertEqual((got["result"], got["level"]), ("N/A", "BLOCKER"), got)
        self.assertIn("người mở tệp không thấy", got["evidence"])

    def test_uncompiled_fragments_fail_release_check(self):
        self.setup_xt()
        self.assertNotIn("changelog_fragments", self.by_id(self.release()[1]))
        (self.repo / "changelog.d").mkdir()
        (self.repo / "changelog.d" / "T-1.md").write_text("### Added\n\n- a\n", encoding="utf-8")
        self.commit()
        rc, d = self.release()
        row = self.by_id(d)["changelog_fragments"]
        self.assertEqual((rc, row["result"], row["level"]), (1, "FAIL", "BLOCKER"), row)
        self.assertIn("changelog compile", row["evidence"])
        # công cụ khác khai đúng thư mục này: không xét
        (self.repo / "towncrier.toml").write_text("[tool.towncrier]\ndirectory = 'changelog.d'\n", encoding="utf-8")
        self.commit()
        self.assertNotIn("changelog_fragments", self.by_id(self.release()[1]))


if __name__ == "__main__":
    unittest.main()
