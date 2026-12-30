"""T-5265 (ADR-0130, D-722): khoá `merge_actor` chọn ai merge — `steward` (mặc định) phiên chỉ chờ, `session` phiên merge
(ADR-0013), `human` người merge; hiệu lực là giá trị chặt hơn giữa cây làm việc và nhánh đích."""

from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_merge_actor as ma
from git_fixture import isolated_git_environment
from test_merge import MODELS, FakeGh, commit_base_xt, run_main
from xt_policy_types import ActorFacts

CORPUS = ROOT / "tests" / "fixtures" / "autonomy" / "merge_actor.json"
STEWARD_YML = 'jobs:\n  s:\n    steps:\n      - run: |\n          python3 "$xt" pr steward --apply --repo "$R"\n'


def runtime(base: Path, work: dict[str, str], committed: dict[str, str]) -> types.ModuleType:
    """Runtime giả: `project_dir`, `_xt_keys`, `_committed_xt_keys`, `_pr_policy_ref`, `Finding`, `_git` như xt.py."""
    fake = types.ModuleType("xt_fake")
    fake.project_dir = lambda: base
    fake._xt_keys = lambda _b: work
    fake._committed_xt_keys = lambda _b, _ref: committed
    fake._pr_policy_ref = lambda _b, branch: f"ref-{branch}"
    fake.Finding = xt.Finding
    fake._git, fake._go_git_env = xt._git, xt._go_git_env
    return fake


def pick(value: str) -> dict[str, str]:
    return {ma.KEY: value} if value else {}


MERGE_OUT = {"pr": "7", "head": "a" * 40, "action": "merge", "why": "check CI", "do": "gh …", "merge_intent": {"x": 1}}
DECISION = {"pr": "7", "verdict": "merge", "reasons": ["CI xanh"], "next": "gh pr merge", "next_rest": "gh api"}


class MergeActorTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def steward(self, text: str = STEWARD_YML, name: str = "pr-steward.yml") -> None:
        wf = self.base / ".github" / "workflows"
        wf.mkdir(parents=True, exist_ok=True)
        (wf / name).write_text(text, encoding="utf-8")

    def rt(self, work: str = "", committed: str = "") -> types.ModuleType:
        return runtime(self.base, pick(work), pick(committed))

    def test_actor_values_default_and_invalid(self) -> None:
        self.assertEqual(ma.actor_of({}), "steward")
        self.assertEqual(ma.actor_of({ma.KEY: "session"}), "session")
        self.assertEqual(ma.actor_of({ma.KEY: "bot"}), "human")  # hỏng không nới
        self.assertIsNone(ma.error({}))
        self.assertIsNone(ma.error({ma.KEY: "human"}))
        self.assertIn("không hợp lệ", str(ma.error({ma.KEY: "bot"})))

    def test_effective_takes_stricter_of_tree_and_target(self) -> None:
        pr = {"baseRefName": "main"}
        self.assertEqual(ma.effective(self.rt("session", "session"), pr), "session")
        self.assertEqual(ma.effective(self.rt("session", ""), pr), "steward")  # sửa tại chỗ không nới
        self.assertEqual(ma.effective(self.rt("steward", "session"), pr), "steward")
        self.assertEqual(ma.effective(self.rt("human", "session"), pr), "human")

    def test_has_steward_reads_only_live_workflow_lines(self) -> None:
        rt = self.rt()
        self.assertFalse(ma.has_steward(rt, self.base))  # không có thư mục
        self.steward("# chạy `xt.py pr steward --apply` ở đây\njobs: {}\n")
        self.assertFalse(ma.has_steward(rt, self.base))  # chỉ chú thích
        (self.base / ".github" / "workflows" / "notes.txt").write_text(STEWARD_YML, encoding="utf-8")
        (self.base / ".github" / "workflows" / "dir.yml").mkdir()
        self.assertFalse(ma.has_steward(rt, self.base))  # đuôi khác, thư mục trùng tên
        self.steward(STEWARD_YML, "other.yaml")
        self.assertTrue(ma.has_steward(rt, self.base))

    def test_on_next_session_keeps_merge(self) -> None:
        self.assertEqual(ma.on_next(self.rt("session", "session"), {}, DECISION, MERGE_OUT), MERGE_OUT)

    def test_on_next_steward_waits_passively(self) -> None:
        self.steward()
        out = ma.on_next(self.rt(), {}, {**DECISION, "live_selector": "https://h/o/r/pull/7"}, MERGE_OUT)
        self.assertEqual(out["action"], "wait")
        self.assertNotIn("merge_intent", out)
        self.assertEqual(out["do"], "chạy nền xt.py merge-watch --pr https://h/o/r/pull/7")
        self.assertIn("workflow_dispatch", out["why"])
        self.assertIn("LOOP-STOP-025", out["why"])

    def test_on_next_steward_without_workflow_hands_to_human_with_two_choices(self) -> None:
        out = ma.on_next(self.rt("steward", "steward"), {}, DECISION, MERGE_OUT)
        self.assertEqual(out["action"], "defer-human")
        self.assertTrue(out["do"].startswith("báo người: "))
        self.assertIn("install.py --with-github", out["why"])
        self.assertIn("merge_actor: session", out["why"])

    def test_on_next_human_and_other_actions(self) -> None:
        self.steward()
        out = ma.on_next(self.rt("human", ""), {}, DECISION, MERGE_OUT)
        self.assertEqual((out["action"], "merge_intent" in out), ("defer-human", False))
        self.assertIn("merge_actor: human", out["why"])
        wait = {**MERGE_OUT, "action": "wait"}
        self.assertIs(ma.on_next(self.rt("human", ""), {}, DECISION, wait), wait)

    def test_on_next_derived_lane_keeps_its_own_rule_in_session(self) -> None:
        derived = {**DECISION, "lane": "derived"}
        self.assertIs(ma.on_next(self.rt(), {}, derived, MERGE_OUT), MERGE_OUT)

    def test_on_next_in_steward_job(self) -> None:
        """Job steward (CI): `steward`/`session` merge như cũ; chỉ `human` giữ PR lại, cả làn derived."""
        self.assertIs(ma.on_next(self.rt(), {}, DECISION, MERGE_OUT, True), MERGE_OUT)
        self.assertIs(ma.on_next(self.rt("session", "session"), {}, DECISION, MERGE_OUT, True), MERGE_OUT)
        held = ma.on_next(self.rt("", "human"), {}, {**DECISION, "lane": "derived"}, MERGE_OUT, True)
        self.assertEqual(held["action"], "defer-human")

    def test_on_check(self) -> None:
        wait = {**DECISION, "verdict": "wait"}
        self.assertIs(ma.on_check(self.rt(), {}, wait), wait)
        self.assertIs(ma.on_check(self.rt("session", "session"), {}, DECISION), DECISION)
        human = ma.on_check(self.rt(), {}, DECISION)  # steward mà không workflow
        self.assertEqual(human["verdict"], "human")
        self.assertNotIn("next_rest", human)
        self.assertTrue(human["next"].startswith("báo người: "))
        self.steward()
        waiting = ma.on_check(self.rt(), {}, DECISION)
        self.assertEqual((waiting["verdict"], waiting["eligible"]), ("wait", False))
        self.assertEqual(waiting["next"], "chạy nền xt.py merge-watch --pr 7")
        self.assertEqual(waiting["reasons"][0], "CI xanh")
        self.assertEqual(ma.on_check(self.rt("human"), {}, DECISION)["verdict"], "human")

    def test_doctor(self) -> None:
        self.assertEqual([f.level for f in ma.doctor(self.rt("bot"), self.base)], ["error"])
        warn = ma.doctor(self.rt(), self.base)
        self.assertEqual((warn[0].code, warn[0].level), ("merge", "warn"))
        self.assertEqual(ma.doctor(self.rt("human"), self.base), [])
        self.steward()
        self.assertEqual(ma.doctor(self.rt(), self.base), [])

    def test_doctor_findings_and_hard_gated_key(self) -> None:
        (self.base / "xt.yaml").write_text("merge_actor: bot\n", encoding="utf-8")
        msgs = [f.msg for f in xt.doctor_findings(self.base, ROOT / "framework", deep=False) if f.code == "merge"]
        self.assertTrue(any("merge_actor" in m for m in msgs))
        self.assertNotIn("merge_actor", xt.HARD_GATED_KEYS)  # chỉ nới mới cần người, không phải mọi lần chạm
        self.assertIn("nới `merge_actor`", xt.HARD_KEY_REASON)
        self.assertEqual(xt._hard_key_lines("merge_actor: session\n"), [])

    def test_only_loosening_needs_human(self) -> None:
        """PR đổi `merge_actor` cần người merge chỉ khi head lỏng hơn đáy (human > steward > session; vắng = steward,
        lạ = human) hoặc khoá lặp ở head — thêm `steward`, siết sang `human`, giữ nguyên thì không."""
        k = "merge_actor: "
        for before, after, hard in (
            ("lint: x\n", f"lint: x\n{k}steward\n", False),  # thêm bằng mặc định
            (f"{k}steward\n", f"{k}human\n", False),  # siết
            ("", f"{k}human\n", False),
            (f"{k}session\n", f"{k}steward\n", False),
            (f"{k}session\n", "lint: x\n", False),  # bỏ khoá = steward, chặt hơn session
            (f"{k}steward\n", f"{k}steward\n", False),
            (f"{k}bot\n", f"{k}human\n", False),  # lạ = human
            ("", f"{k}bot\n", False),
            (f"{k}steward\n", f"{k}session\n", True),  # nới sang session
            ("lint: x\n", f"lint: x\n{k}session\n", True),  # thiếu → session
            (f"{k}human\n", f"{k}session\n", True),
            (f"{k}human\n", f"{k}steward\n", True),
            (f"{k}human\n", "", True),  # bỏ khoá: human → steward
            (f"{k}bot\n", f"{k}steward\n", True),
            (f"{k}human\n", f"{k}human\n{k}human\n", True),  # khoá lặp ở head
        ):
            with self.subTest(before=before, after=after):
                self.assertEqual(ma.loosened(xt, before, after, before), hard)  # đầu nhánh đích = đáy
                reads = iter([(before, False), (after, False), (before, False)])
                with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda *a: next(reads)):
                    self.assertEqual(xt._hard_key_changed("o/r", "b", "h", "", "main"), hard)
        # khoá cứng khác vẫn như cũ: đổi `stage_approval` cạnh `merge_actor: steward` không đổi vẫn cần người
        reads = iter([(f"{k}steward\nstage_approval: human\n", False), (f"{k}steward\nstage_approval: agent\n", False)])
        with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda *a: next(reads)):
            self.assertTrue(xt._hard_key_changed("o/r", "b", "h"))

    def test_raising_merge_autonomy_needs_human(self) -> None:
        """AUD-HAR-760 (ADR-0136 §5): PR nâng `merge_autonomy` (đầu cao hơn đáy; vắng/lạ = L1) hoặc lặp khoá ở đầu là
        ngoại lệ cứng; hạ mức, giữ nguyên hay đổi khoá không liên quan thì không (hạ là siết, như `merge_actor`)."""
        k = "merge_autonomy: "
        for before, after, hard in (
            (f"{k}L3\n", f"{k}L4\n", True),  # nâng L3 → L4
            ("lint: x\n", f"lint: x\n{k}L2\n", True),  # vắng = L1 → L2
            (f"{k}bogus\n", f"{k}L3\n", True),
            (f"{k}L3\n", f"{k}L3\n{k}L3\n", True),  # khoá lặp ở head
            (f"{k}L4\n", f"{k}L3\n", False),  # hạ L4 → L3
            (f"{k}L3\n", "lint: x\n", False),  # bỏ khoá = L1
            (f"{k}L2\n", f"{k}L9\n", False),  # lạ = L1
            (f"{k}L3\nlint: a\n", f"{k}L3\nlint: b\n", False),  # đổi khoá không liên quan
        ):
            with self.subTest(before=before, after=after):
                self.assertEqual(ma.autonomy_raised(xt, before, after, before), hard)  # đầu nhánh đích = đáy
                self.assertEqual(ma.loosened(xt, before, after, before), hard)
                reads = iter([(before, False), (after, False), (before, False)])
                with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda *a: next(reads)):
                    self.assertEqual(xt._hard_key_changed("o/r", "b", "h", "", "main"), hard)
        self.assertIn("nâng `merge_autonomy`", xt.HARD_KEY_REASON)
        self.assertNotIn("merge_autonomy", xt.HARD_GATED_KEYS)  # chỉ nâng mới cần người

    def test_loosening_against_target_tip(self) -> None:
        """AUD-HAR-705 (rà #1052): PR tách trước khi chủ siết `merge_actor: human` ở nhánh đích, chỉ DỜI dòng `steward` —
        đáy và đầu PR cùng steward nhưng merge 3 chiều sạch (nhánh đích không bật strict up-to-date) thì dòng của PR đè
        khoá của chủ → so cả đầu nhánh đích hiện tại; không đọc được đầu nhánh đích → cần người (fail-closed)."""
        k = "merge_actor: "
        before, after = f"a: 1\n{k}steward\nb: 2\n", f"a: 1\nb: 2\n{k}steward\n"
        for tip, hard in (
            (f"a: 1\nb: 2\n{k}human\n", True),  # chủ đã siết ở nhánh đích → PR dời dòng đè khoá
            (f"a: 1\n{k}bot\nb: 2\n", True),  # nhánh đích lạ = human
            (f"a: 1\n{k}steward\nb: 2\n", False),  # nhánh đích không đổi
            (f"a: 1\n{k}session\nb: 2\n", False),  # nhánh đích lỏng hơn: PR không nới so với nó
            ("", False),  # nhánh đích vắng xt.yaml/bỏ khoá = steward
            (None, True),  # không đọc được đầu nhánh đích
        ):
            with self.subTest(tip=tip):
                self.assertEqual(ma.loosened(xt, before, after, tip), hard)
                reads = iter([(before, False), (after, False), (tip, tip == "")])
                with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda *a: next(reads)) as rd:
                    self.assertEqual(xt._hard_key_changed("o/r", "b", "h", "apps/", "main"), hard)
                self.assertEqual(rd.call_args_list[2].args, ("o/r", "apps/xt.yaml", "main"))
        # Siết ở PR thắng đầu nhánh đích lỏng hơn; đầu nhánh đích `human` mà PR cũng `human` → không nới.
        self.assertFalse(ma.loosened(xt, before, f"{k}human\n", f"{k}human\n"))
        self.assertTrue(ma.loosened(xt, f"{k}human\n", f"{k}human\n", None))  # fail-closed cả khi PR không đổi khoá

        # không có tên nhánh đích (mặc định `tip=""`): `_contents_read` thật trả None, không gọi REST → cần người
        def gh(path: str) -> dict:
            self.assertTrue(path.endswith(("?ref=b", "?ref=h")), path)
            body = base64.b64encode((before if path.endswith("=b") else after).encode()).decode()
            return {"type": "file", "path": "xt.yaml", "encoding": "base64", "content": body}

        with unittest.mock.patch.object(xt, "_gh_one", side_effect=gh) as rest:
            self.assertTrue(xt._hard_key_changed("o/r", "b", "h"))
        self.assertEqual(rest.call_count, 2)

    def test_autonomy_raised_against_target_tip(self) -> None:
        """AUD-HAR-790 (ADR-0138): PR tách trước khi chủ hạ `merge_autonomy` ở nhánh đích, chỉ dời dòng mức cũ — đáy và đầu
        PR cùng mức nhưng merge 3 chiều sạch đè mức thấp của chủ → nâng so với đầu nhánh đích; không đọc được → cần người."""
        k = "merge_autonomy: "
        before, after = f"a: 1\n{k}L3\nb: 2\n", f"a: 1\nb: 2\n{k}L3\n"
        for tip, hard in (
            (f"a: 1\n{k}L1\nb: 2\n", True),  # chủ đã hạ ở nhánh đích
            ("a: 1\nb: 2\n", True),  # nhánh đích bỏ khoá = L1
            (f"a: 1\n{k}bogus\nb: 2\n", True),  # lạ = L1
            (f"a: 1\n{k}L3\nb: 2\n", False),  # nhánh đích không đổi
            (f"a: 1\n{k}L4\nb: 2\n", False),  # nhánh đích cao hơn: PR không nâng so với nó
            (None, True),
        ):
            with self.subTest(tip=tip):
                self.assertEqual(ma.autonomy_raised(xt, before, after, tip), hard)
                self.assertEqual(ma.loosened(xt, before, after, tip), hard)
                reads = {"b": (before, False), "h": (after, False), "main": (tip, False)}
                with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda _r, _p, ref: reads[ref]):
                    self.assertEqual(xt._hard_key_changed("o/r", "b", "h", "", "main"), hard)

    def test_repeated_key_on_any_side_needs_human(self) -> None:
        """AUD-HAR-853 (T-5323): chủ thêm dòng lỏng hơn NẰM TRÊN dòng chặt ở nhánh đích sau khi PR tách (hiệu lực vẫn chặt
        — dòng cuối thắng); PR xoá dòng chặt, merge 3 chiều sạch làm dòng lỏng lộ ra. Đáy, đầu nhánh đích, đầu PR đều ở
        mức chặt nên phép so mức không thấy → khoá lặp ở BẤT KỲ phía nào (đáy, đầu nhánh đích, đầu PR) là cần người."""
        for key, loose, strict, raised in (
            ("merge_autonomy", "L4", "L1", ma.autonomy_raised),
            # `steward` (= vắng): phép so mức không thấy gì, chỉ `_repeated` bắt — cô lập luật khoá lặp (review T-5323)
            ("merge_actor", "session", "steward", ma.loosened),
        ):
            before = f"a: 1\nb: 2\nc: 3\n{key}: {strict}\n"
            tip = f"{key}: {loose}\n{before}"
            head = "a: 1\nb: 2\nc: 3\n"
            with tempfile.TemporaryDirectory(prefix="xt-853-") as d:
                paths = [Path(d) / n for n in ("tip", "base", "head")]
                for p, text in zip(paths, (tip, before, head)):
                    p.write_text(text, encoding="utf-8")
                merged = subprocess.run(["git", "merge-file", "-p", *map(str, paths)], capture_output=True, text=True)
            self.assertEqual((merged.returncode, xt._yaml_keys(merged.stdout)[key]), (0, loose))  # lỗ có thật
            with self.subTest(key=key):
                self.assertTrue(raised(xt, before, head, tip))
                self.assertTrue(ma.loosened(xt, before, head, tip))
                reads = {"b": (before, False), "h": (head, False), "main": (tip, False)}
                with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda _r, _p, ref: reads[ref]):
                    self.assertTrue(xt._touches_hard_key({"filename": "xt.yaml"}, "o/r", "b", "h", "", "main"))
                dup = f"{key}: {strict}\n{before}"
                self.assertTrue(raised(xt, dup, head, head))  # khoá lặp ở đáy
                self.assertFalse(raised(xt, before, before, before))  # đối chứng: không lặp, không đổi

    def test_hard_keys_and_grants_against_target_tip(self) -> None:
        """AUD-HAR-808 (ADR-0138): bộ sinh biến thể — mọi khoá cứng (`HARD_GATED_KEYS` + tiền tố `canary_`) và grant PLAN.md
        × PR (dời dòng, sửa dòng khác, xoá, đổi giá trị) × nhánh đích (bằng, dời, đổi giá trị/xoá khoá, vắng file, không đọc
        được). Danh sách dòng khoá ở đầu PR phải trùng đáy VÀ đầu nhánh đích (probe_move/delete/grant của hàng 808)."""
        tips = ("same", "moved", "lower", "deleted", "absent", "unreadable")
        tip_hard = {"same": False, "moved": False, "lower": True, "deleted": True, "absent": True, "unreadable": True}
        prs = {"move": False, "other": False, "delete": True, "change": True}  # True: đổi so với đáy → cần người như cũ

        def texts(line: str, low: str) -> tuple[dict[str, str], dict[str, str | None]]:
            before = f"a: 1\n{line}\nb: 2\n"
            pr = {
                "move": f"a: 1\nb: 2\n{line}\n",
                "other": f"a: 9\n{line}\nb: 2\n",
                "delete": "a: 1\nb: 2\n",
                "change": f"a: 1\n{low}\nb: 2\n",
            }
            tip = {"same": before, "moved": f"{line}\na: 1\nb: 2\n", "lower": f"a: 1\n{low}\nb: 2\n"}
            return {"before": before, **pr}, {**tip, "deleted": "a: 1\nb: 2\n", "absent": "", "unreadable": None}

        cases = [(k, f"{k}: agent", f"{k}: human") for k in (*xt.HARD_GATED_KEYS, "canary_new_key")]
        cases.append(("grant", "- grant: payments | mode=live", "- grant: payments | mode=sandbox"))
        seen = 0
        for key, line, low in cases:
            path = xt.PLAN_PATH_SUFFIX if key == "grant" else "xt.yaml"
            body, tip_text = texts(line, low)
            for pr_kind, tip_kind in ((p, t) for p in prs for t in tips):
                want = prs[pr_kind] or tip_hard[tip_kind]
                reads = {
                    "b": (body["before"], False),
                    "h": (body[pr_kind], False),
                    "main": (tip_text[tip_kind], tip_kind == "absent"),
                }
                with (
                    self.subTest(key=key, pr=pr_kind, tip=tip_kind),
                    unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda _r, _p, ref: reads[ref]),
                ):
                    seen += 1
                    self.assertEqual(xt._touches_hard_key({"filename": path}, "o/r", "b", "h", "", "main"), want)
        self.assertEqual(seen, (len(xt.HARD_GATED_KEYS) + 2) * len(prs) * len(tips))
        # đối chứng (705): `merge_actor` dời dòng mà nhánh đích đã `human` vẫn cần người; nhánh đích lỏng hơn thì không
        before, after = "a: 1\nmerge_actor: steward\nb: 2\n", "a: 1\nb: 2\nmerge_actor: steward\n"
        for tip, want in (("merge_actor: human\n", True), ("merge_actor: session\na: 1\nb: 2\n", False)):
            reads = {"b": (before, False), "h": (after, False), "main": (tip, False)}
            with unittest.mock.patch.object(xt, "_contents_read", side_effect=lambda _r, _p, ref: reads[ref]):
                self.assertEqual(xt._touches_hard_key({"filename": "xt.yaml"}, "o/r", "b", "h", "", "main"), want)

    def test_has_steward_at_git_root_for_subdir_project(self) -> None:
        """AUD-HAR-707: GitHub chỉ chạy workflow ở gốc repo — dự án ở thư mục con (`apps/web`) tìm workflow ở gốc repo git,
        không ở `project_dir()`; ngoài repo git → thư mục dự án như cũ."""
        self.steward()
        sub = self.base / "apps" / "web"
        sub.mkdir(parents=True)
        (sub / "xt.yaml").write_text("lint: x\n", encoding="utf-8")
        self.assertFalse(ma.has_steward(xt, sub))  # chưa là repo git: chỉ xét `sub`
        subprocess.run(["git", "init", "-q", str(self.base)], check=True, capture_output=True)
        self.assertTrue(ma.has_steward(xt, sub))
        self.assertEqual(ma.doctor(xt, sub), [])
        (sub / ".github" / "workflows").mkdir(parents=True)
        (sub / ".github" / "workflows" / "pr-steward.yml").write_text(STEWARD_YML, encoding="utf-8")
        (self.base / ".github" / "workflows" / "pr-steward.yml").unlink()
        self.assertFalse(ma.has_steward(xt, sub))  # workflow ở thư mục con không bao giờ chạy

    def test_unreadable_target_ref_gives_steward(self) -> None:
        """AUD-HAR-706: không đọc được nhánh đích (`_pr_policy_ref` → None) → xt.yaml đã commit coi như vắng = `steward`;
        cây làm việc `session` không nới được (hiệu lực là chặt hơn)."""
        (self.base / "xt.yaml").write_text("merge_actor: session\n", encoding="utf-8")
        with (
            unittest.mock.patch.object(xt, "project_dir", return_value=self.base),
            unittest.mock.patch.object(xt, "_pr_policy_ref", return_value=None) as ref,
        ):
            self.assertEqual(ma.effective(xt, {"baseRefName": "main"}), "steward")
            self.assertEqual(ma.on_next(xt, {"baseRefName": "main"}, DECISION, MERGE_OUT)["action"], "defer-human")
        self.assertEqual(ref.call_args.args, (self.base, "main"))

    def test_framework_repo_uses_steward_with_workflow(self) -> None:
        """Repo khung có `pr-steward.yml` chạy `pr steward --apply` nên đặt `steward` — `doctor` không cảnh báo."""
        keys = xt._xt_keys(ROOT)
        self.assertEqual(keys.get(ma.KEY), "steward")
        self.assertTrue(ma.has_steward(xt, ROOT))
        template = xt._yaml_keys((ROOT / "framework" / "templates" / "xt.yaml").read_text(encoding="utf-8"))
        self.assertEqual(template.get(ma.KEY), "steward")


LAX = "merge_actor: session\nmerge_hard_exceptions: auto\nmerge_autonomy: L3\nmerge_code_checks: quality\n"
TIGHT = "merge_actor: human\nmerge_hard_exceptions: human\nmerge_autonomy: L1\n"
STALE_PR = {
    "number": 7,
    "title": "feat(auth): đổi phiên đăng nhập",
    "state": "OPEN",
    "isDraft": False,
    "mergeable": "MERGEABLE",
    "mergeStateStatus": "CLEAN",
    "reviewDecision": "",
    "headRefOid": "a" * 40,
    "baseRefName": "main",
    "labels": [{"name": "risk:auth"}],
    "statusCheckRollup": [
        {"__typename": "CheckRun", "name": "quality", "status": "COMPLETED", "conclusion": "SUCCESS"}
    ],
    "files": [{"path": "src/app.py", "additions": 3, "deletions": 1}],
}
AGENT_VARS = {k: "" for k in xt.STAGE_AGENT_ENV}


class StalePolicyTest(unittest.TestCase):
    """Lô B delta 2026-12-07 (T-5323): `merge-check`/`pr next` của phiên đọc chính sách merge từ `origin/<nhánh đích>`
    cục bộ — chủ siết trên remote mà phiên chưa fetch thì verdict vẫn `merge`. Phiên agent fetch nhánh đích trước khi
    đọc; fetch lỗi → giữ người (fail-closed)."""

    def git(self, cwd: Path, *args: str) -> str:
        cfg = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=main"]
        r = subprocess.run(
            ["git", *cfg, "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def setUp(self) -> None:
        self.enterContext(isolated_git_environment())
        # kết quả fetch nhớ dở của test khác cùng tiến trình (đọc PR không qua `_merge_eval`) không lọt vào đây
        self.enterContext(unittest.mock.patch.dict(ma._FRESH, clear=True))
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-stale-")))
        self.remote, owner, self.sess = tmp / "remote.git", tmp / "owner", tmp / "sess"
        self.git(tmp, "init", "-q", "--bare", str(self.remote))
        self.git(tmp, "clone", "-q", str(self.remote), str(owner))
        (owner / "xt.yaml").write_text(LAX, encoding="utf-8")
        self.git(owner, "add", "xt.yaml")
        self.git(owner, "commit", "-qm", "chore: chính sách cũ")
        self.git(owner, "push", "-q", "origin", "HEAD:main")
        self.git(tmp, "clone", "-q", str(self.remote), str(self.sess))
        (owner / "xt.yaml").write_text(TIGHT, encoding="utf-8")
        self.git(owner, "commit", "-qam", "chore: chủ siết")
        self.git(owner, "push", "-q", "origin", "HEAD:main")
        self.tight = self.git(owner, "rev-parse", "HEAD")
        self.pr_json = tmp / "pr.json"
        self.pr_json.write_text(json.dumps(STALE_PR), encoding="utf-8")
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.sess)}))

    def check(self) -> dict:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            xt.cmd_merge_check(argparse.Namespace(pr=None, pr_json=str(self.pr_json), json=True))
        return json.loads(out.getvalue())

    def tracking(self) -> str:
        return self.git(self.sess, "rev-parse", "refs/remotes/origin/main")

    def test_agent_session_fetches_target_before_reading_policy(self) -> None:
        with unittest.mock.patch.dict(os.environ, AGENT_VARS):
            d = self.check()
        self.assertEqual((d["verdict"], self.tracking()), ("human", self.tight))  # chính sách mới nhất của remote
        self.assertTrue(d["hard"])

    def test_fetch_failure_holds_merge_for_a_human(self) -> None:
        self.git(self.sess, "remote", "set-url", "origin", str(self.remote.parent / "gone.git"))
        with unittest.mock.patch.dict(os.environ, AGENT_VARS):
            why = ma.refresh_base(xt, self.sess, "main")
            d = self.check()
        self.assertIn("không fetch được nhánh đích `main`", why)
        self.assertEqual((d["verdict"], d["eligible"], d["auto_merge_ok"]), ("human", False, False))
        self.assertIn(why, d["reasons"])
        self.assertTrue(d["next"].startswith("báo người: "))
        self.assertNotIn("next_rest", d)
        review = ma.mark_stale({**DECISION, "verdict": "review"}, why)
        self.assertIs(ma.hold_stale(review), review)  # không phải `merge` → giữ nguyên
        self.assertIs(ma.mark_stale(DECISION, ""), DECISION)
        self.assertIs(ma.hold_stale(DECISION), DECISION)

    def test_fetch_failure_only_holds_when_the_session_merges(self) -> None:
        """Review T-5323 🟠: `merge_actor: steward` (mặc định) — phiên không bao giờ merge; fetch lỗi thoáng qua không được
        đổi `wait` thành `human` (`merge-watch` sẽ thoát ngay, `pr next` trả `defer-human`). Chỉ khi phiên tự merge
        (`session`) thì verdict `merge` mới thành `human`."""
        (self.sess / "xt.yaml").write_text(
            LAX.replace("merge_actor: session", "merge_actor: steward"), encoding="utf-8"
        )
        wf = self.sess / ".github" / "workflows"
        wf.mkdir(parents=True)
        (wf / "pr-steward.yml").write_text(STEWARD_YML, encoding="utf-8")
        self.git(self.sess, "remote", "set-url", "origin", str(self.remote.parent / "gone.git"))
        with unittest.mock.patch.dict(os.environ, AGENT_VARS):
            d = self.check()
        self.assertEqual(d["verdict"], "wait")
        self.assertIn("không fetch được", d["base_stale"])
        why = d["base_stale"]
        stale = ma.mark_stale(DECISION, why)
        out = ma.on_next(self.rt_session(), {}, stale, MERGE_OUT)
        self.assertEqual((out["action"], "merge_intent" in out), ("defer-human", False))
        self.assertIn(why, out["why"])
        self.assertEqual(out["do"], f"báo người: {why}")
        self.assertIs(ma.on_next(self.rt_session(), {}, DECISION, MERGE_OUT), MERGE_OUT)  # không stale → merge
        waiting = ma.on_next(runtime(self.sess, {}, {}), {}, stale, MERGE_OUT)
        self.assertEqual(waiting["action"], "wait")  # steward có workflow: chờ, không defer-human
        self.assertIs(ma.on_next(self.rt_session(), {}, stale, MERGE_OUT, True), MERGE_OUT)  # job CI: không đụng
        self.assertEqual(ma.on_check(self.rt_session(), {}, stale)["verdict"], "human")

    def rt_session(self) -> types.ModuleType:
        return runtime(self.sess, {ma.KEY: "session"}, {ma.KEY: "session"})

    def test_outside_agent_or_without_origin_reads_without_fetch(self) -> None:
        """Steward trên CI (checkout mới) và người ở terminal không fetch; repo không có `origin` thì không có ref theo
        dõi nào để cũ (ref vắng → các khoá đọc theo luật vắng như trước)."""
        stale = self.tracking()
        env = {k: v for k, v in os.environ.items() if k not in xt.STAGE_AGENT_ENV}
        with unittest.mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(ma.refresh_base(xt, self.sess, "main"), "")
            self.assertEqual(self.check()["verdict"], "merge")  # hành vi cũ ngoài phiên agent
        self.assertEqual(self.tracking(), stale)
        self.git(self.sess, "remote", "remove", "origin")
        with unittest.mock.patch.dict(os.environ, AGENT_VARS):
            self.assertEqual(ma.refresh_base(xt, self.sess, None), "")

    def test_review_identity_is_read_after_the_fetch_once_per_check(self) -> None:
        """AUD-HAR-861: `merge-check <PR>` của phiên đọc `review_identity` ở `_pr_rest_details` — trước đây trước khi
        `_merge_eval` fetch, nên lượt đầu sau khi chủ đặt danh tính trên remote vẫn lọc dấu review theo danh tính cũ. Nay
        đọc PR có kiểm cục bộ fetch trước, `_merge_eval` dùng lại kết quả (một fetch mỗi lượt); lượt kế (như `merge-watch`
        lặp trong cùng tiến trình) fetch mới."""
        owner = self.remote.parent / "owner"
        (owner / "xt.yaml").write_text(TIGHT + "merge_review: required\nreview_identity: rv-bot\n", encoding="utf-8")
        self.git(owner, "commit", "-qam", "chore: chủ đặt review_identity")
        self.git(owner, "push", "-q", "origin", "HEAD:main")
        seen: list[str] = []
        fetched: list[str] = []
        real_config, real_fetch = xt.review_config, ma._fetch_base

        def config(base: Path, ref: str | None) -> dict[str, str]:
            out = real_config(base, ref)
            seen.append(out.get("review_identity", ""))
            return out

        def fetch(runtime: types.ModuleType, base: Path, name: str) -> str:
            fetched.append(name)
            return real_fetch(runtime, base, name)

        with (
            unittest.mock.patch.dict(os.environ, AGENT_VARS),
            unittest.mock.patch.object(xt, "review_config", side_effect=config),
            unittest.mock.patch.object(ma, "_fetch_base", side_effect=fetch),
            FakeGh(real_git=True).patch(),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            for _ in range(2):
                xt.cmd_merge_check(argparse.Namespace(pr="7", pr_json=None, json=True))
        self.assertEqual(seen, ["rv-bot", "rv-bot"])
        self.assertEqual(fetched, ["main", "main"])
        self.assertEqual(ma._FRESH, {})  # kết quả nhớ đã dùng hết, không sống qua lượt


FAKE_SSH = """#!/bin/sh
# ssh giả: ghi dấu đã được gọi rồi chạy `git-upload-pack '<repo>'` (tham số cuối) cục bộ — không mạng
echo "$*" >> "$(dirname "$0")/calls.log"
eval "last=\\${$#}"
exec sh -c "$(printf '%s' "$last" | sed 's/^git-/git /')"
"""


class SshChoiceTest(unittest.TestCase):
    """AUD-HAR-867 + review T-5327 🔴: fetch không người chèn `GIT_SSH_COMMAND="ssh -o BatchMode=yes"` CHỈ khi người dùng
    chưa chọn lệnh ssh (`GIT_SSH_COMMAND`, `GIT_SSH`, `core.sshCommand` đều vắng) — biến môi trường thắng cả hai cách kia,
    chèn đè thì fetch nhánh đích và fetch trần worker hỏng (rc 128: mọi `merge-check` mang `base_stale`, `worker next`
    exit 2). Remote `ssh://fakehost/…` qua ssh giả cục bộ."""

    def git(self, cwd: Path, *args: str) -> str:
        cfg = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null"]
        r = subprocess.run(["git", *cfg, *args], cwd=cwd, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def setUp(self) -> None:
        self.enterContext(isolated_git_environment())
        self.enterContext(unittest.mock.patch.dict(ma._FRESH, clear=True))
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-ssh-")))
        origin, seed, self.clone = tmp / "origin.git", tmp / "seed", tmp / "clone"
        self.git(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
        self.git(tmp, "init", "-q", "-b", "main", str(seed))
        (seed / "xt.yaml").write_text("worker_max_parallel: 1\nworker_budget_usd: 5\nworker_max_turns: 3\n")
        self.git(seed, "add", "xt.yaml")
        self.git(seed, "commit", "-qm", "init")
        self.git(seed, "push", "-q", str(origin), "HEAD:main")
        self.git(tmp, "init", "-q", "-b", "main", str(self.clone))
        self.git(self.clone, "remote", "add", "origin", f"ssh://fakehost{origin}")
        self.git(self.clone, "config", "ssh.variant", "simple")
        self.fake, self.calls = tmp / "fakessh.sh", tmp / "calls.log"
        self.fake.write_text(FAKE_SSH, encoding="utf-8")
        self.fake.chmod(0o755)
        self.enterContext(unittest.mock.patch.dict(os.environ, AGENT_VARS))
        for key in ("GIT_SSH_COMMAND", "GIT_SSH"):
            os.environ.pop(key, None)

    def assert_fetches_through_the_fake(self) -> None:
        self.assertEqual(ma.refresh_base(xt, self.clone, "main"), "")  # fetch nhánh đích qua ssh người dùng chọn
        self.assertTrue(self.calls.is_file())
        why: list[str] = []
        keys = xt.addon("worker").committed_keys(xt, self.clone, why)  # fetch trần worker
        self.assertEqual((keys or {}).get("worker_max_parallel"), "1", why)
        self.assertNotEqual(ma.fetch_env(xt, self.clone).get("GIT_SSH_COMMAND"), ma.NO_SSH_PROMPT)

    def test_core_ssh_command_is_kept(self) -> None:
        self.git(self.clone, "config", "core.sshCommand", str(self.fake))
        self.assert_fetches_through_the_fake()

    def test_git_ssh_is_kept(self) -> None:
        os.environ["GIT_SSH"] = str(self.fake)
        self.assert_fetches_through_the_fake()

    def test_batch_mode_only_when_nothing_is_chosen(self) -> None:
        got = ma.fetch_env(xt, self.clone)
        self.assertEqual((got["GIT_SSH_COMMAND"], got["GIT_TERMINAL_PROMPT"]), ("ssh -o BatchMode=yes", "0"))
        gone = ma.fetch_env(xt, self.clone / "không-có")
        self.assertEqual(gone["GIT_SSH_COMMAND"], ma.NO_SSH_PROMPT)  # đọc config lỗi → vẫn batch
        with unittest.mock.patch.dict(os.environ, {"GIT_SSH_COMMAND": "ssh -i k", "GIT_TERMINAL_PROMPT": "1"}):
            got = ma.fetch_env(xt, self.clone)
        self.assertEqual((got["GIT_SSH_COMMAND"], got["GIT_TERMINAL_PROMPT"]), ("ssh -i k", "0"))


def load_corpus() -> dict:
    return json.loads(CORPUS.read_text(encoding="utf-8"))


def actor_yaml_value(key: str) -> str:
    """Khoá bảng `actor_table` → giá trị `merge_actor` của xt.yaml (`invalid` = giá trị lạ, phải được coi là `human`)."""
    return {"steward_no_workflow": "steward", "invalid": "bot"}.get(key, key)


class MergeDecisionCorpusTest(unittest.TestCase):
    """T-5408 (DE-I01, DE-I03, D-781): corpus quanh quyết định merge của `xt_merge_actor.check_verdict` chạy qua entrypoint
    thật — `xt.main(["merge-check", …])` và `xt.main(["pr", "next", …])` trong repo git tạm có xt.yaml, workflow steward và
    sổ review thật. Đáp án nằm trong `fixtures/autonomy/merge_actor.json`, viết từ SPEC-deterministic-engineering §3,
    ADR-0028, ADR-0130 và D-781; không suy ra từ đầu ra của mã. Ca giữ merge chạy ở ba bên merge, ca được phép (đối chứng
    chặn oan) chạy ở cả năm cấu hình `merge_actor`."""

    maxDiff = None

    def setUp(self) -> None:
        self.corpus = load_corpus()
        self.enterContext(isolated_git_environment())
        self.enterContext(unittest.mock.patch("xt_merge_actor.refresh_base", return_value=""))  # không fetch mạng
        self.enterContext(unittest.mock.patch.object(xt, "_publish_review", return_value=0))

    def plan(self, case: dict, key: str) -> tuple[str, str]:
        """(verdict, bước `pr next`) mong đợi của ca ở cấu hình `key`: ca giữ merge mang đáp án riêng (đứng trước
        `merge_actor`, nên không đổi theo bên merge); ca được phép theo bảng `actor_table` (ADR-0130)."""
        if case["expect"] == "actor":
            row = self.corpus["actor_table"][key]
            return row["verdict"], row["next"]
        return case["expect"]["verdict"], ""

    @classmethod
    def setUpClass(cls) -> None:
        cls.templates: dict[tuple[str, bool], Path] = {}
        cls.template_dir = Path(tempfile.mkdtemp(prefix="xt-corpus-tpl-"))
        cls.addClassCleanup(shutil.rmtree, cls.template_dir, True)

    def repo_template(self, case: dict, key: str) -> Path:
        """Repo git mẫu cho (xt.yaml của ca, có workflow steward hay không) — dựng một lần; mỗi lần chạy chép ra bản riêng
        nên sổ review của lần chạy trước không lọt sang lần sau."""
        workflow = self.corpus["actor_table"][key]["workflow"]
        yaml = f"{self.corpus['defaults']['yaml']}{case.get('yaml', '')}merge_actor: {actor_yaml_value(key)}\n"
        if (yaml, workflow) not in self.templates:
            template = self.template_dir / str(len(self.templates))
            template.mkdir()
            commit_base_xt(template, yaml)
            if workflow:
                (template / ".github" / "workflows").mkdir(parents=True)
                (template / ".github" / "workflows" / "pr-steward.yml").write_text(STEWARD_YML, encoding="utf-8")
            self.templates[(yaml, workflow)] = template
        return self.templates[(yaml, workflow)]

    def invoke(self, case: dict, key: str) -> tuple[tuple[int, dict], tuple[int, dict]]:
        """Chạy `merge-check` và `pr next` qua `xt.main` trong bản chép của repo mẫu (xt.yaml, workflow steward, sổ review
        riêng cho lần chạy); trả (exit, JSON) của từng lệnh."""
        snapshot = {**self.corpus["defaults"]["pr"], **case["pr"]}
        with tempfile.TemporaryDirectory(prefix="xt-corpus-") as tmp:
            base = Path(tmp) / "repo"
            shutil.copytree(self.repo_template(case, key), base, symlinks=True)
            with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(base)}):
                if "ledger_review" in case:
                    local = case["ledger_review"]
                    flag = "--clean" if local["clean"] else "--blocking"
                    done = run_main("pr", "reviewed", "--pr", "7", "--head", local["head"], flag, *MODELS)
                    self.assertEqual(done[0], 0, done[2])
                stdin = json.dumps(snapshot)
                check = run_main("merge-check", "--json", "--pr-json", "-", stdin=stdin)
                follow = run_main("pr", "next", "--json", "--pr-json", "-", stdin=stdin)
        return (check[0], json.loads(check[1])), (follow[0], json.loads(follow[1]))

    def problems(self, case: dict, key: str) -> list[str]:
        """Chênh lệch giữa kết quả của hai entrypoint và đáp án; rỗng = khớp."""
        verdict, step = self.plan(case, key)
        (check_rc, check), (next_rc, follow) = self.invoke(case, key)
        found = []
        if (check["verdict"], check_rc) != (verdict, 0 if verdict == "merge" else 1):
            found.append(f"merge-check: {check['verdict']}/exit {check_rc}, mong {verdict}")
        if next_rc != 0:
            found.append(f"pr next: exit {next_rc}")
        steps = [step] if step else case["expect"]["next"]
        if follow["action"] not in steps:
            found.append(f"pr next: {follow['action']}, mong một trong {steps}")
        if verdict != "merge":
            # giữ merge nghĩa là không còn lệnh merge nào để chạy theo, ở cả hai lệnh
            if "gh pr merge" in check["next"] or check.get("next_rest"):
                found.append(f"merge-check còn gợi ý merge: {check['next']!r}")
            if follow["action"] == "merge" or "merge_intent" in follow:
                found.append("pr next còn ý định merge")
        return [f"{case['id']} @ {key}: {item}" for item in found]

    def every_problem(self, ids: set[str] | None = None, keys: tuple[str, ...] | None = None) -> list[str]:
        """Chạy mọi ca (hoặc chỉ các ca `ids`, các cấu hình `keys`) và gom chênh lệch."""
        found = []
        for case in self.corpus["cases"]:
            if ids is not None and case["id"] not in ids:
                continue
            table = self.corpus["actor_table"] if case["expect"] == "actor" else self.corpus["hold_actors"]
            for key in keys or table:
                found += self.problems(case, key)
        return found

    def test_corpus_counts_per_kind_are_recorded(self) -> None:
        """Số ca và số lần chạy từng loại khớp số đã ghi ở fixture; mỗi loại có cả ca giữ merge lẫn đối chứng được phép."""
        cases = self.corpus["cases"]
        per_kind: dict[str, int] = {}
        runs: dict[str, int] = {}
        for case in cases:
            width = len(self.corpus["actor_table"] if case["expect"] == "actor" else self.corpus["hold_actors"])
            per_kind[case["kind"]] = per_kind.get(case["kind"], 0) + 1
            runs[case["kind"]] = runs.get(case["kind"], 0) + width
        self.assertEqual(
            self.corpus["counts"], {"cases": dict(sorted(per_kind.items())), "runs": dict(sorted(runs.items()))}
        )
        self.assertEqual(set(per_kind), {"allowed", "d781", "missing_check", "stale_head", "wrong_source"})
        self.assertEqual(len({case["id"] for case in cases}), len(cases))
        for case in cases:
            self.assertTrue(case["refs"], case["id"])
            self.assertTrue(set(case["refs"]) <= {"DE-I01", "DE-I03", "D-781"}, case["id"])

    def test_every_case_matches_the_answers_through_real_entrypoints(self) -> None:
        self.assertEqual(self.every_problem(), [])

    def test_corpus_detects_a_decision_that_ignores_the_actor(self) -> None:
        """Bộ ca nhận ra hàm quyết định cố ý sai: bỏ qua `merge_actor` (steward/human vẫn thành `merge`)."""

        def ignore_actor(decision: dict, facts: object) -> dict:
            return decision

        with unittest.mock.patch.object(ma, "check_verdict", ignore_actor):
            found = self.every_problem({"allowed-fast-lane-green"})
        self.assertTrue(any("@ steward" in item or "@ human" in item for item in found), found)
        self.assertFalse(any("@ session" in item for item in found), found)

    def test_corpus_detects_a_decision_that_assumes_a_steward_workflow(self) -> None:
        """Hàm sai kiểu khác: coi `steward` luôn có workflow — ca `steward_no_workflow` phải đỏ, các cấu hình khác thì không."""
        real = ma.check_verdict

        def assume_workflow(decision: dict, facts: ActorFacts) -> dict:
            return real(decision, ActorFacts(facts.actor, facts.actor == "steward"))

        with unittest.mock.patch.object(ma, "check_verdict", assume_workflow):
            found = self.every_problem({"allowed-fast-lane-green"})
        self.assertTrue(found)
        self.assertTrue(all("@ steward_no_workflow" in item for item in found), found)

    def test_corpus_detects_a_predicate_that_accepts_missing_or_foreign_checks(self) -> None:
        """Bộ ca nhận ra `_ci_blocker` cố ý sai (không bao giờ chặn): ca check thiếu và evidence sai nguồn phải đỏ."""
        ids = {"missing-required-check-absent", "wrong-source-foreign-app"}
        with unittest.mock.patch.object(xt, "_ci_blocker", lambda snapshot: None):
            found = self.every_problem(ids, ("session",))
        self.assertEqual({item.split(" @ ")[0] for item in found}, ids)

    def test_corpus_detects_a_predicate_that_ignores_review_head(self) -> None:
        """Bộ ca nhận ra `merge_eligibility` cố ý sai (review nào cũng đạt): ca head cũ và D-781 phải đỏ."""

        def lenient(decision: dict, reviews: list, seen: bool = False) -> dict:
            state = {"strict": False, "review": "ok", "review_deferred": False, "auto_merge_ok": True}
            return {**state, "eligible": decision.get("verdict") == "merge"}

        ids = {"stale-review-clean-at-old-head", "d781-protected-no-review"}
        with unittest.mock.patch.object(xt, "merge_eligibility", lenient):
            found = self.every_problem(ids, ("session",))
        self.assertEqual({item.split(" @ ")[0] for item in found}, ids)


if __name__ == "__main__":
    unittest.main()
