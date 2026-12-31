"""T-5417: bằng chứng CI có thẩm quyền — nguồn verifier, cây được test, event, run/attempt (DE-I01, DE-I02, DE-I05).

Corpus `fixtures/autonomy/trusted_gate.json` đối chiếu các phát hiện T-5217 (G1, G3a, G4, G6a) với hàm quyết định thật
(`rest_rollup` → `_ci_blocker`, `xt_merge_queue.check_live_base`). Ca `enforced` phải ra đúng đáp án; ca `gap` là khoảng
trống có chủ (dòng sổ audit): test giữ phán quyết hiện tại để ai sửa thì thấy ngay và chuyển ca sang `enforced`.
"""

from __future__ import annotations

import itertools
import json
import re
import sys
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_checks_rank
import xt_merge_actor
import xt_merge_queue

CORPUS = ROOT / "tests" / "fixtures" / "autonomy" / "trusted_gate.json"
AUDIT = ROOT / "docs" / "ops" / "AUDIT-STATUS.md"
DIMENSIONS = {"control", "verifier", "required-state", "missing", "attempt", "event", "candidate", "tree"}
VERDICTS = {"merge", "wait", "fix", "human", "update"}
HEAD = "a" * 40


def load() -> dict[str, Any]:
    data = json.loads(CORPUS.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def ci_verdict(inp: dict[str, Any]) -> str:
    """Rollup GraphQL (`rollup`) hoặc check-run/status REST qua đúng đường đọc sống: `actions/runs` (nếu có) →
    `suite_runs` → `rest_rollup` → `_ci_blocker`."""
    if "rollup" in inp:
        rollup = list(inp["rollup"])
    else:
        suites = (
            xt_checks_rank.suite_runs(inp["workflow_runs"], str(inp.get("head_sha") or ""))
            if "workflow_runs" in inp
            else []
        )
        flows = {s.sid: s.flow for s in suites}
        rollup = xt.rest_rollup(list(inp["check_runs"]), list(inp["statuses"]), flows, suites)
    pr: dict[str, Any] = {"statusCheckRollup": rollup, "requiredChecks": list(inp.get("required") or [])}
    if inp.get("rules_unknown"):
        pr["rulesUnknown"] = True
    with patch.object(xt, "_committed_xt_text", return_value=inp.get("base_yaml", "")):
        pr["_codeBlock"] = xt_merge_actor.code_evidence(xt, pr, "base")
    blocked = xt._ci_blocker(pr)
    return blocked[0] if blocked else "merge"


def live_base_verdict(inp: dict[str, Any], heads: list[str] | None = None) -> str:
    """`check_live_base` với nhánh đích giả: `strict` = ruleset bật up-to-date; `behind` = số commit head thiếu (None =
    không xác minh được). `heads` ghi lại head được hỏi (phải là head ứng viên của quyết định)."""

    def distance(repo: str, branch: str, head: str) -> int | None:
        if heads is not None:
            heads.append(head)
        behind = inp["behind"]
        return behind if behind is None else int(behind)

    host = ModuleType("trusted_gate_host")
    for name in ("PR_READ_HOST", "MERGE_WAIT_NEXT", "PR_BEHIND_REASON", "_pr_update_next", "_waived_notes"):
        setattr(host, name, getattr(xt, name))
    setattr(host, "_live_base_distance", distance)
    pr = {"baseRefName": "main", **({"strictBaseRepo": "o/r"} if inp["strict"] else {})}
    d = {"verdict": "merge", "head": HEAD, "hard_waived": [], "pr": 1, "reasons": [], "next": ""}
    return str(xt_merge_queue.check_live_base(host, pr, d)["verdict"])


def verdict(case: dict[str, Any]) -> str:
    return ci_verdict(case["input"]) if case["kind"] == "ci" else live_base_verdict(case["input"])


class CorpusShapeTest(unittest.TestCase):
    def test_cases_well_formed(self) -> None:
        cases = load()["cases"]
        ids = [c["id"] for c in cases]
        self.assertEqual(len(ids), len(set(ids)), "id ca lặp")
        for c in cases:
            with self.subTest(c["id"]):
                self.assertIn(c["kind"], {"ci", "live_base"})
                self.assertIn(c["dimension"], DIMENSIONS)
                self.assertIn(c["expect"], VERDICTS)
                self.assertIn(c["status"], {"enforced", "gap"})
                if c["status"] == "gap":
                    self.assertIn(c["current"], VERDICTS)
                    self.assertNotEqual(c["current"], c["expect"])
                    self.assertTrue(c.get("note"))
                else:
                    self.assertNotIn("current", c)

    def test_every_dimension_and_finding_covered(self) -> None:
        data = load()
        cases = data["cases"]
        self.assertEqual({c["dimension"] for c in cases}, DIMENSIONS)
        self.assertEqual(data["findings"], ["G1", "G3a", "G4", "G6a"])
        for finding in data["findings"]:
            with self.subTest(finding):
                hits = [c for c in cases if c["finding"] == finding]
                self.assertTrue(hits, f"{finding} không có ca")
                self.assertTrue(all(c["expect"] != "merge" for c in hits if c["status"] == "gap"))

    def test_gap_owner_is_audit_row(self) -> None:
        rows = set(re.findall(r"^\| (AUD-[A-Z]+-\d+) \|", AUDIT.read_text(encoding="utf-8"), re.M))
        for c in load()["cases"]:
            if c["status"] == "gap":
                with self.subTest(c["id"]):
                    self.assertIn(c["owner"], rows)
                    self.assertIn(c["owner"], c.get("refs", []))

    def test_required_skipped_and_neutral_both_held(self) -> None:
        held = {
            str(c["input"]["check_runs"][0]["conclusion"] if "check_runs" in c["input"] else "")
            for c in load()["cases"]
            if c["dimension"] == "required-state" and c["expect"] == "human"
        }
        self.assertLessEqual({"skipped", "neutral"}, held)

    def test_controls_reach_merge(self) -> None:
        controls = [c for c in load()["cases"] if c["dimension"] == "control"]
        self.assertGreaterEqual(len(controls), 2)
        self.assertTrue(all(c["expect"] == "merge" and c["status"] == "enforced" for c in controls))


class TrustedGateVerdictTest(unittest.TestCase):
    def test_enforced_cases_match_answer(self) -> None:
        for c in load()["cases"]:
            if c["status"] == "enforced":
                with self.subTest(c["id"]):
                    self.assertEqual(verdict(c), c["expect"])

    def test_gap_cases_still_open(self) -> None:
        # Ai sửa khoảng trống: ca này đỏ → chuyển sang `enforced`, bỏ `current`, cập nhật dòng sổ của `owner`.
        for c in load()["cases"]:
            if c["status"] == "gap":
                with self.subTest(c["id"]):
                    self.assertEqual(verdict(c), c["current"])

    def test_arrival_order_does_not_change_verdict(self) -> None:
        # Check-run/status đến đồng thời, trang API theo thứ tự bất kỳ: phán quyết không đổi theo thứ tự.
        for c in load()["cases"]:
            if c["kind"] != "ci":
                continue
            inp = c["input"]
            want = verdict(c)
            key = "rollup" if "rollup" in inp else "check_runs"
            for order in itertools.islice(itertools.permutations(inp[key]), 24):
                with self.subTest(c["id"], order=[x.get("id", x.get("name")) for x in order]):
                    self.assertEqual(ci_verdict({**inp, key: list(order)}), want)
            if inp.get("statuses"):
                self.assertEqual(ci_verdict({**inp, "statuses": list(reversed(inp["statuses"]))}), want)

    def test_live_base_asks_about_candidate_head(self) -> None:
        heads: list[str] = []
        self.assertEqual(live_base_verdict({"strict": True, "behind": 0}, heads), "merge")
        self.assertEqual(heads, [HEAD])
        heads.clear()
        self.assertEqual(live_base_verdict({"strict": False, "behind": 0}, heads), "merge")
        self.assertEqual(heads, [], "ruleset không strict: không hỏi nhánh đích (G6a, AUD-HAR-620)")

    def test_t5217_repro_findings(self) -> None:
        # Đối chiếu lệnh tái hiện của T-5217 (research/evidence/ci-evidence-identity-repro.py) với quy tắc hiện tại.
        by_id = {c["id"]: c for c in load()["cases"]}
        self.assertEqual(verdict(by_id["verifier-g3a-skipped-run-plus-status"]), "human")
        self.assertEqual(verdict(by_id["g1-two-workflows-same-job-runs-readable"]), "fix")
        self.assertEqual(verdict(by_id["g4-only-non-code-check-green"]), "human")
        self.assertEqual(verdict(by_id["g4-only-custom-non-code-check-green"]), "human")
        self.assertEqual(verdict(by_id["g6a-loose-ruleset-base-moved"]), "merge")


class NotRunShadowsStatusTest(unittest.TestCase):
    """G3a: check-run cùng tên bị bỏ qua/trung tính → commit status xanh cùng tên không còn là bằng chứng."""

    RUN = {"__typename": "CheckRun", "name": "ci", "status": "COMPLETED", "conclusion": "SKIPPED"}
    OK = {"__typename": "StatusContext", "context": "ci", "state": "SUCCESS"}

    def test_status_dropped_when_run_not_run(self) -> None:
        for conclusion in ("SKIPPED", "NEUTRAL"):
            with self.subTest(conclusion):
                run = {**self.RUN, "conclusion": conclusion}
                self.assertEqual(xt_checks_rank.latest([self.OK, run]), [run])

    def test_status_kept_when_run_real(self) -> None:
        for conclusion in ("SUCCESS", "FAILURE"):
            with self.subTest(conclusion):
                run = {**self.RUN, "conclusion": conclusion}
                self.assertEqual(xt_checks_rank.latest([self.OK, run]), [self.OK, run])
        pending = {**self.RUN, "status": "IN_PROGRESS", "conclusion": ""}
        self.assertEqual(xt_checks_rank.latest([self.OK, pending]), [self.OK, pending])

    def test_other_name_and_non_green_status_untouched(self) -> None:
        other = {**self.OK, "context": "lint"}
        red = {**self.OK, "state": "FAILURE"}
        self.assertEqual(xt_checks_rank.latest([other, self.RUN]), [other, self.RUN])
        self.assertEqual(xt_checks_rank.latest([red, self.RUN]), [red, self.RUN])

    def test_superseded_skip_does_not_shadow(self) -> None:
        # Bản skipped đã bị lần chạy lại (cùng suite, bắt đầu muộn hơn) thay → không còn hiệu lực, status giữ nguyên.
        old = {**self.RUN, "startedAt": "2026-11-30T10:00:00Z"}
        new = {**self.RUN, "conclusion": "SUCCESS", "startedAt": "2026-11-30T10:05:00Z"}
        self.assertEqual(xt_checks_rank.latest([old, new, self.OK]), [new, self.OK])


if __name__ == "__main__":
    unittest.main()
