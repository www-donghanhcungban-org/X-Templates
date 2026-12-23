"""T-5416 (DE-I05): evidence v2 theo từng nơi tiêu thụ — recorder (`loop record`), tick/verify của vòng lặp, merge và
đường phát hành. Đáp án viết từ SPEC-deterministic-engineering §3 (DE-I05: evidence nguyên bytes nhưng sai nguồn, sai
task hoặc schema lạ → không tick/merge/release) và tài liệu nguồn (§Provenance theo nơi dùng: evidence đời cũ vẫn đọc
được, nơi cho phép hành động yêu cầu chạy lại; không tự bổ sung danh tính còn thiếu), không suy ra từ đầu ra của mã.

Ca chạy qua nơi gọi thật: `xt.main(["loop", …])`, `loop_verdict`, `evidence_stale`, `merge-check`/`pr next` và
`xt_release_ops.rehearsal`/`release_report`; ca đối chứng (bằng chứng đúng) phải vẫn đạt."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_merge
import xt
import xt_evidence as xe
import xt_flow
import xt_release_ops as release_ops
from git_fixture import isolated_git_environment
from test_xt_cli import TmpRepoCase, run_main

PLAN = "- [ ] `T-001` việc trong phạm vi (files: src/a.py) — Gate: `true`\n- [ ] `T-002` việc sau — Gate: `true`\n"
HEX64 = "a" * 64
GOOD = {
    "task": "T-001",
    "schema": 2,
    "cmd_sha256": HEX64,
    "scope": ["src/a.py"],
    "req_rev": "0123456789abcdef",
    "files_digest": HEX64,
    "exit_code": 0,
}


class ShapeTest(unittest.TestCase):
    """Hình dạng schema v2 hiện hành (tái dùng khoá AUTO-02, chỉ thêm dấu `schema`)."""

    def test_current_and_legacy_shapes_pass(self) -> None:
        self.assertEqual(xe.shape_problem(GOOD, 2), "")
        legacy = {k: v for k, v in GOOD.items() if k != "schema"}  # v2 trước T-5416: chưa có dấu schema
        self.assertEqual(xe.shape_problem(legacy, 2), "")
        self.assertEqual(xe.shape_problem({"task": "T-001", "exit_code": 0}, 2), "")  # đời cũ: trình đọc vẫn đọc được
        self.assertEqual(xe.shape_problem({**GOOD, "req_rev": None, "files_digest": None, "scope": []}, 2), "")

    def test_unknown_schema(self) -> None:
        for value in (3, 1, "2", True, None, 2.0):
            with self.subTest(value=value):
                self.assertIn("schema lạ", xe.shape_problem({**GOOD, "schema": value}, 2))

    def test_wrong_field_types_are_an_unknown_schema(self) -> None:
        cases = {
            "cmd_sha256": ["A" * 64, "a" * 63, 1],
            "scope": ["src/a.py", [1], None],
            "req_rev": ["0123", "G" * 16, 7],
            "files_digest": ["x", 0],
            "task": [1, None],
            "exit_code": [False, True, "0", 0.0],
        }
        for key, values in cases.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    got = xe.shape_problem({**GOOD, key: value}, 2)
                    self.assertIn("schema lạ", got)
                    self.assertIn(key, got)


class ReleaseRowsSchemaTest(unittest.TestCase):
    def test_only_a_real_integer_schema_is_accepted(self) -> None:
        rows = [{"id": key, "level": "BLOCKER", "result": "PASS"} for key in xt.RELEASE_ROWS]
        doc = {"schema": xt.RELEASE_SCHEMA, "at": "2026-12-01T00:00:00+00:00", "rows": rows}
        doc.update(fails=[], human=[], verdict="GO", go=True)
        self.assertEqual(set(xt_flow.release_rows(doc)), set(xt.RELEASE_ROWS))
        for value in (4.0, 3.0, True, "4", None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "--release cần"):
                xt_flow.release_rows({**doc, "schema": value})


class SourceTest(unittest.TestCase):
    """Nguồn của evidence vòng lặp: tệp thường do recorder ghi, không qua liên kết ở bất kỳ thành phần nào."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.state = self.tmp / ".autopilot"
        (self.state / "evidence").mkdir(parents=True)

    def test_regular_file_is_accepted(self) -> None:
        (self.state / "evidence" / "T-001.json").write_text("{}", encoding="utf-8")
        self.assertEqual(xe.source_problem(self.state, "T-001"), "")

    def test_links_and_non_files_are_not_accepted(self) -> None:
        outside = self.tmp / "outside.json"
        outside.write_text("{}", encoding="utf-8")
        (self.state / "evidence" / "T-001.json").symlink_to(outside)
        self.assertIn("nguồn không được tin", xe.source_problem(self.state, "T-001"))
        (self.state / "evidence" / "T-002.json").mkdir()
        self.assertIn("nguồn không được tin", xe.source_problem(self.state, "T-002"))
        self.assertIn("nguồn không được tin", xe.source_problem(self.state, "T-003"))  # vắng: không có gì để tin

    def test_linked_folders_are_not_accepted(self) -> None:
        real = self.tmp / "real"
        (real / "evidence").mkdir(parents=True)
        (real / "evidence" / "T-001.json").write_text("{}", encoding="utf-8")
        linked = self.tmp / "linked"
        linked.mkdir()
        (linked / "evidence").symlink_to(real / "evidence")
        self.assertIn("nguồn không được tin", xe.source_problem(linked, "T-001"))
        self.assertEqual(xe.source_problem(real, "T-001"), "")


class ReleaseDocTest(unittest.TestCase):
    def test_release_doc_schema(self) -> None:
        self.assertEqual(xe.release_doc_problem({"schema": 4}, (3, 4)), "")
        for doc in ({"schema": 5}, {"schema": "4"}, {"schema": True}, {}):
            with self.subTest(doc=doc):
                self.assertIn("schema lạ", xe.release_doc_problem(doc, (3, 4)))
        self.assertIn("schema lạ", xe.release_doc_problem({"schema": 4}, ()))  # nơi gọi không khai → không nhận gì


class LoopConsumerTest(TmpRepoCase):
    """Recorder và hai nơi tiêu thụ của vòng lặp (tick ở `loop next`, giữ kết quả ở `loop verify`)."""

    def setUp(self) -> None:
        super().setUp()
        self.base = self.tmp
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.base)}))
        (self.base / "src").mkdir()
        (self.base / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        (self.base / "docs" / "autopilot").mkdir(parents=True)
        self.plan = self.base / "docs" / "autopilot" / "PLAN.md"
        self.plan.write_text(PLAN, encoding="utf-8")
        self.assertEqual(run_main("loop", "init", "--force")[0], 0)
        rc, _, err = run_main("loop", "record", "--task", "T-001", "--", "true")
        self.assertEqual(rc, 0, err)
        self.evidence = self.base / ".autopilot" / "evidence" / "T-001.json"

    def task(self) -> dict:
        return next(t for t in xt.parse_plan(self.plan) if t["id"] == "T-001")

    def tick_reason(self) -> str:
        v = xt._verdict_task(self.task(), self.base, {}, "")
        return "" if v is None else str(v["reason"])

    def rewrite(self, **changes: object) -> None:
        ev = json.loads(self.evidence.read_text(encoding="utf-8"))
        ev.update(changes)
        self.evidence.write_text(json.dumps(ev), encoding="utf-8")

    def test_recorder_stamps_the_current_schema(self) -> None:
        ev = json.loads(self.evidence.read_text(encoding="utf-8"))
        self.assertEqual(ev["schema"], xt.EVIDENCE_SCHEMA)
        self.assertEqual(xe.shape_problem(ev, xt.EVIDENCE_SCHEMA), "")
        self.assertEqual((ev["task"], ev["req_rev"]), ("T-001", xt.task_req_rev(self.task())))
        self.assertEqual(self.task()["state"], "x")  # máy tự tick sau bằng chứng xanh khớp Gate

    def test_control_green_evidence_is_kept_everywhere(self) -> None:
        self.assertEqual(self.tick_reason(), "")
        self.assertEqual(xt.evidence_stale(self.task(), self.base), "")

    def test_unknown_schema_is_not_ticked_and_reruns(self) -> None:
        self.rewrite(schema=3)
        self.assertIn("schema lạ", self.tick_reason())
        self.assertIn("schema lạ", xt.evidence_stale(self.task(), self.base))
        self.assertEqual(xt.loop_verdict(self.base)["verdict"], "verify")

    def test_evidence_of_another_task_is_not_ticked(self) -> None:
        self.rewrite(task="T-002")
        self.assertIn("task khác", self.tick_reason())
        self.assertIn("task khác", xt.evidence_stale(self.task(), self.base))

    def test_schema_stamped_evidence_without_task_is_not_ticked(self) -> None:
        ev = json.loads(self.evidence.read_text(encoding="utf-8"))
        del ev["task"]
        self.evidence.write_text(json.dumps(ev), encoding="utf-8")
        self.assertIn("task khác", self.tick_reason())
        self.assertIn("task khác", xt.evidence_stale(self.task(), self.base))

    def test_legacy_evidence_without_task_keeps_the_old_reading(self) -> None:
        ev = json.loads(self.evidence.read_text(encoding="utf-8"))
        del ev["task"], ev["schema"]
        self.evidence.write_text(json.dumps(ev), encoding="utf-8")
        self.assertEqual(self.tick_reason(), "")

    def test_wrong_revision_is_not_ticked(self) -> None:
        text = self.plan.read_text(encoding="utf-8")
        self.plan.write_text(text.replace("việc trong phạm vi", "việc đã đổi yêu cầu"), encoding="utf-8")
        self.assertEqual(self.task()["state"], "x")
        self.assertIn("req_rev", self.tick_reason())
        self.assertIn("req_rev", xt.evidence_stale(self.task(), self.base))

    def test_untrusted_source_is_not_ticked(self) -> None:
        outside = self.tmp.parent / f"{self.tmp.name}-outside.json"
        self.addCleanup(outside.unlink, True)
        outside.write_bytes(self.evidence.read_bytes())  # cùng bytes, khác nguồn
        self.evidence.unlink()
        self.evidence.symlink_to(outside)
        self.assertIn("nguồn không được tin", self.tick_reason())
        self.assertIn("nguồn không được tin", xt.evidence_stale(self.task(), self.base))

    def test_legacy_evidence_is_readable_but_verify_reruns(self) -> None:
        ev = json.loads(self.evidence.read_text(encoding="utf-8"))
        old = {k: ev[k] for k in ("task", "cmd", "exit_code", "started", "finished")}
        self.evidence.write_text(json.dumps(old), encoding="utf-8")
        self.assertEqual(self.tick_reason(), "")  # trình đọc lịch sử vẫn hoạt động
        self.assertIn("evidence cũ thiếu", xt.evidence_stale(self.task(), self.base))  # nơi giữ kết quả: chạy lại

    def test_change_outside_scope_keeps_task_evidence_but_not_final_verify(self) -> None:
        (self.base / "src" / "b.py").write_text("y = 2\n", encoding="utf-8")  # ngoài `files:` của task
        self.assertEqual(xt.evidence_stale(self.task(), self.base), "")
        (self.base / "src" / "a.py").write_text("x = 3\n", encoding="utf-8")  # trong phạm vi
        self.assertIn("files_digest", xt.evidence_stale(self.task(), self.base))

    def test_verify_reruns_the_gate_when_required_data_is_missing(self) -> None:
        self.rewrite(schema="v2")
        rc, out, _ = run_main("loop", "verify")
        self.assertEqual(rc, 0, out)
        rec = json.loads((self.base / ".autopilot" / xt.VERIFIED_FILE).read_text(encoding="utf-8"))
        ran = {r["gate"]: r for r in rec["results"]}
        self.assertFalse(ran["true"].get("kept"))  # Gate chạy lại, không giữ kết quả cũ

    def test_concurrent_readers_agree(self) -> None:
        self.rewrite(schema=9)
        ev = json.loads(self.evidence.read_text(encoding="utf-8"))
        got: list[str] = []
        written, stop = threading.Event(), threading.Event()

        def write() -> None:  # thay nguyên tử giữa hai bản đều sai schema: người đọc nào cũng phải từ chối
            turn = 0
            while not stop.is_set():
                turn += 1
                xt.write_atomic(self.evidence, json.dumps({**ev, "schema": (9, "2")[turn % 2]}))
                written.set()

        writer = threading.Thread(target=write)
        writer.start()
        try:
            self.assertTrue(written.wait(60))
            threads = [threading.Thread(target=lambda: got.append(self.tick_reason())) for _ in range(8)]
            for th in threads:
                th.start()
            for th in threads:
                th.join()
        finally:
            stop.set()
            writer.join()
        self.assertEqual(len(got), 8)
        self.assertTrue(all("schema lạ" in g for g in got), got)

    def test_minimal_install_without_the_module_keeps_previous_rules(self) -> None:
        self.rewrite(schema=3)
        with unittest.mock.patch.object(xt, "addon", return_value=None):
            self.assertEqual(self.tick_reason(), "")
            self.assertEqual(xt.evidence_stale(self.task(), self.base), "")


class MergeSubjectTest(unittest.TestCase):
    """Nơi tiêu thụ merge: quyết định `merge` phải gắn subject là head của PR (`--match-head-commit`); thiếu head →
    chưa đủ dữ kiện, đọc lại PR (wait), không bao giờ là lệnh merge không ghim."""

    def setUp(self) -> None:
        self.enterContext(isolated_git_environment())
        self.enterContext(unittest.mock.patch("xt_merge_actor.refresh_base", return_value=""))
        corpus = json.loads((ROOT / "tests" / "fixtures" / "autonomy" / "merge_actor.json").read_text("utf-8"))
        self.pr = dict(corpus["defaults"]["pr"])
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = tmp / "repo"
        self.repo.mkdir()
        test_merge.commit_base_xt(self.repo, corpus["defaults"]["yaml"] + "merge_actor: session\n")
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.repo)}))

    def run_pr(self, pr: dict) -> tuple[tuple[int, dict], dict]:
        stdin = json.dumps(pr)
        check = test_merge.run_main("merge-check", "--json", "--pr-json", "-", stdin=stdin)
        follow = test_merge.run_main("pr", "next", "--json", "--pr-json", "-", stdin=stdin)
        return (check[0], json.loads(check[1])), json.loads(follow[1])

    def test_pinned_head_merges(self) -> None:
        (rc, check), follow = self.run_pr(self.pr)
        self.assertEqual((rc, check["verdict"], follow["action"]), (0, "merge", "merge"))
        self.assertEqual(check["head"], self.pr["headRefOid"])

    def test_missing_head_waits_without_a_merge_command(self) -> None:
        for head in ("", None, "MISSING"):
            pr = {k: v for k, v in self.pr.items() if k != "headRefOid"} if head == "MISSING" else dict(self.pr)
            if head != "MISSING":
                pr["headRefOid"] = head
            with self.subTest(head=head):
                (rc, check), follow = self.run_pr(pr)
                self.assertEqual((rc, check["verdict"]), (1, "wait"))
                self.assertIn("head", check["reasons"][0])
                self.assertNotIn("gh pr merge", check["next"])
                self.assertNotEqual(follow["action"], "merge")
                self.assertNotIn("merge_intent", follow)

    def test_missing_head_does_not_soften_a_human_hold(self) -> None:
        pr = {**self.pr, "headRefOid": "", "reviewDecision": "REVIEW_REQUIRED"}
        (_, check), _ = self.run_pr(pr)
        self.assertEqual(check["verdict"], "human")


class ReleaseConsumerTest(unittest.TestCase):
    """Đường phát hành: báo cáo `release-check --json` đọc lại từ tệp chỉ được nhận khi schema là bản nơi gọi khai."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.subject = {"head": "b" * 40, "content": HEX64, "digest": HEX64}
        self.doc = {
            "schema": 4,
            "head": self.subject["head"],
            "subject": dict(self.subject),
            "promotion": {"state": "approved"},
            "rows": [{"id": "deploy", "result": "PASS", "level": "BLOCKER"}],
        }
        bound = unittest.mock.patch("xt_flow.bind_release_document", return_value={"verdict": "GO"})
        self.enterContext(bound)

    def report(self, doc: dict, schemas: tuple[int, ...] = xt.RELEASE_SCHEMAS) -> bool:
        path = self.tmp / "release.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return release_ops.release_report(self.tmp, str(path), self.subject, schemas)

    def test_known_schema_is_accepted(self) -> None:
        for schema in xt.RELEASE_SCHEMAS:
            with self.subTest(schema=schema):
                self.assertTrue(self.report({**self.doc, "schema": schema}))

    def test_unknown_or_missing_schema_is_refused(self) -> None:
        for schema in (5, 2, "4", True, None):
            with self.subTest(schema=schema):
                self.assertFalse(self.report({**self.doc, "schema": schema}))
        self.assertFalse(self.report({k: v for k, v in self.doc.items() if k != "schema"}))

    def test_caller_without_schemas_accepts_nothing(self) -> None:
        path = self.tmp / "release.json"
        path.write_text(json.dumps(self.doc), encoding="utf-8")
        self.assertFalse(release_ops.release_report(self.tmp, str(path), self.subject))

    def test_other_subject_is_refused(self) -> None:
        self.assertFalse(self.report({**self.doc, "subject": {**self.subject, "digest": "c" * 64}}))

    def rehearse(self, doc: dict) -> bool:
        """`rehearsal` thật với core giả: mọi bước trước/sau báo cáo đạt, chỉ báo cáo release là biến."""
        path = self.tmp / "release.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        core = unittest.mock.Mock(RELEASE_SCHEMAS=xt.RELEASE_SCHEMAS)
        core._release_artifacts.return_value = ({"result": "PASS"}, [{"path": "dist/a"}])
        core._release_tree.return_value = ({"result": "PASS"}, self.subject["head"], True)
        core._release_subject.return_value = (self.subject, "")
        core._xt_keys.return_value = {"url_dev": "http://127.0.0.1:1/"}
        dev = {"subject": self.subject, "url": "http://127.0.0.1:1/"}
        mod, ops = release_ops, release_ops.ops_setup
        with (
            unittest.mock.patch.object(mod, "current", return_value=dev),
            unittest.mock.patch.object(mod, "dev_health", return_value=HEX64),
            unittest.mock.patch.object(mod, "protected_signoff", return_value=True),
            unittest.mock.patch.object(ops, "Origin", return_value=unittest.mock.Mock(sha=None, cfg={})),
            unittest.mock.patch.object(ops, "target", return_value={}),
            unittest.mock.patch.object(ops, "target_env_pass", return_value=None),
            unittest.mock.patch.object(ops, "deploy_secret_status", return_value=ops.OK),
        ):
            out = release_ops.rehearsal(core, self.tmp, unittest.mock.Mock(release=str(path), env="prod"))
        return bool(out["preflight"]["release_report"])

    def test_rehearsal_reads_the_report_with_the_accepted_schemas(self) -> None:
        self.assertTrue(self.rehearse(self.doc))
        self.assertFalse(self.rehearse({**self.doc, "schema": 9}))


if __name__ == "__main__":
    unittest.main()
