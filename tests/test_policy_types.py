"""T-5407 (SPEC-deterministic-engineering, lớp 2): kiểu dữ liệu tại biên `xt_policy_types` và quyết định thuần
`xt_merge_actor.check_verdict` tách khỏi I/O của `on_check`.

Đặc trưng hoá: `legacy_on_check` là bản nguyên văn của `on_check` trước T-5407 (đường cũ). Cùng fixture chạy qua đường cũ
và mới phải cho cùng verdict, cùng JSON (kể cả thứ tự khoá), cùng exit code của `merge-check`, cùng đối tượng trả về khi
không đổi, và cùng chuỗi lần đọc I/O (khoá hiệu lực, workflow steward)."""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import io
import itertools
import json
import os
import shlex
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_merge_actor as ma
import xt_pack
import xt_policy_types as pt
from git_fixture import isolated_git_environment
from test_merge_actor import STALE_PR, STEWARD_YML, runtime


def legacy_on_check(runtime: types.ModuleType, pr: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    """`xt_merge_actor.on_check` nguyên văn trước T-5407 (gọi qua thuộc tính mô-đun để đếm được I/O như bản mới)."""
    if decision.get("verdict") != "merge":
        return decision
    actor = ma.effective(runtime, pr)
    if actor == "session":
        return ma.hold_stale(decision)
    out = {k: v for k, v in decision.items() if k != "next_rest"}
    if actor == "steward" and ma.has_steward(runtime, runtime.project_dir()):
        why = f"merge_actor: steward — chờ pr-steward merge ghim head; {ma.PASSIVE}"
        nxt = f"chạy nền xt.py merge-watch --pr {shlex.quote(ma.watch_selector(decision))}"
        return {**out, "verdict": "wait", "reasons": [*decision["reasons"], why], "next": nxt, "eligible": False}
    why = ma.HUMAN if actor == "human" else ma.NO_STEWARD
    return {**out, "verdict": "human", "reasons": [*decision["reasons"], why], "next": f"báo người: {why}"}


def exit_code(d: dict[str, Any]) -> int:
    """Luật exit của `cmd_merge_check`: 0 chỉ khi verdict `merge`."""
    return 0 if d["verdict"] == "merge" else 1


BASE = {"pr": "7", "verdict": "merge", "reasons": ["CI xanh"], "next": "gh pr merge", "eligible": True}
# Biến thể quyết định: verdict, `next_rest`, `live_selector` cần trích dẫn shell, lý do fetch lỗi (`base_stale`).
VERDICTS = ("merge", "wait", "review", "human", "update")
EXTRAS: tuple[dict[str, Any], ...] = (
    {},
    {"next_rest": "gh api …"},
    {"live_selector": "https://h/o/r/pull/7"},
    {"live_selector": "x'; rm -rf /"},
    {ma.STALE_KEY: ma.STALE.format(branch="main")},
    {ma.STALE_KEY: "", "next_rest": "gh api", "auto_merge_ok": True},
)
# (khoá ở cây làm việc, khoá đã commit) → khoá hiệu lực session/steward/human, kể cả giá trị lạ và vắng.
KEYS = (("session", "session"), ("", ""), ("steward", "session"), ("human", ""), ("session", "bot"))


class PolicyTypesTest(unittest.TestCase):
    def test_actor_from_accepts_only_normalized_values(self) -> None:
        self.assertEqual(pt.ACTORS, ma.ACTORS)  # một thứ tự chặt dần cho cả hai mô-đun
        for actor in pt.ACTORS:
            self.assertEqual(pt.actor_from(actor), actor)
        for bad in ("", "bot", "Session", "steward "):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "chưa chuẩn hoá"):
                pt.actor_from(bad)

    def test_actor_facts_is_frozen_and_validated(self) -> None:
        facts = pt.ActorFacts("steward", True)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            setattr(facts, "actor", "session")
        self.assertFalse(pt.ActorFacts("human").steward_workflow)
        bad: Any = "bot"  # giá trị ngoài `Actor` lọt qua biên kiểu (dữ liệu chưa chuẩn hoá)
        with self.assertRaisesRegex(ValueError, "chưa chuẩn hoá"):
            pt.ActorFacts(bad)
        for actor in pt.ACTORS:
            if actor != "steward":
                with self.subTest(actor=actor), self.assertRaisesRegex(ValueError, "chỉ đặt khi"):
                    pt.ActorFacts(actor, True)

    def test_check_verdict_is_pure(self) -> None:
        """Không I/O: chạy được khi mọi đường đọc git/tệp bị chặn, và không sửa `decision` đầu vào."""
        boom = unittest.mock.Mock(side_effect=AssertionError("I/O trong hàm thuần"))
        decision = {**BASE, "next_rest": "gh api", ma.STALE_KEY: "fetch lỗi"}
        before = json.dumps(decision, ensure_ascii=False)
        with (
            unittest.mock.patch.object(ma, "effective", boom),
            unittest.mock.patch.object(ma, "has_steward", boom),
            unittest.mock.patch.object(subprocess, "run", boom),
        ):
            got = {
                facts: ma.check_verdict(decision, facts)["verdict"]
                for facts in (
                    pt.ActorFacts("session"),
                    pt.ActorFacts("steward", True),
                    pt.ActorFacts("steward"),
                    pt.ActorFacts("human"),
                )
            }
        self.assertEqual(list(got.values()), ["human", "wait", "human", "human"])
        self.assertEqual(json.dumps(decision, ensure_ascii=False), before)
        wait = {**BASE, "verdict": "wait"}
        self.assertIs(ma.check_verdict(wait, pt.ActorFacts("human")), wait)


class LegacyParityTest(unittest.TestCase):
    """Cùng fixture qua `legacy_on_check` và `on_check` mới: so kết quả, JSON, exit và chuỗi I/O."""

    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-t5407-")))

    def run_path(self, fn: Any, rt: types.ModuleType, decision: dict[str, Any]) -> tuple[Any, list[str]]:
        calls: list[str] = []
        real_effective, real_has = ma.effective, ma.has_steward

        def effective(runtime: types.ModuleType, pr: dict[str, Any]) -> str:
            calls.append("effective")
            return real_effective(runtime, pr)

        def has_steward(runtime: types.ModuleType, base: Path) -> bool:
            calls.append("has_steward")
            return real_has(runtime, base)

        with (
            unittest.mock.patch.object(ma, "effective", effective),
            unittest.mock.patch.object(ma, "has_steward", has_steward),
        ):
            return fn(rt, {"baseRefName": "main"}, decision), calls

    def test_matrix_old_and_new_paths_agree(self) -> None:
        cases = 0
        for workflow in (False, True):
            if workflow:
                wf = self.base / ".github" / "workflows"
                wf.mkdir(parents=True)
                (wf / "pr-steward.yml").write_text(STEWARD_YML, encoding="utf-8")
            for (work, committed), verdict, extra in itertools.product(KEYS, VERDICTS, EXTRAS):
                rt = runtime(self.base, {ma.KEY: work} if work else {}, {ma.KEY: committed} if committed else {})
                decision = {**BASE, "verdict": verdict, **extra}
                with self.subTest(workflow=workflow, keys=(work, committed), verdict=verdict, extra=extra):
                    old, old_io = self.run_path(legacy_on_check, rt, decision)
                    new, new_io = self.run_path(ma.on_check, rt, decision)
                    self.assertEqual(new, old)
                    self.assertEqual(json.dumps(new, ensure_ascii=False), json.dumps(old, ensure_ascii=False))
                    self.assertEqual(exit_code(new), exit_code(old))
                    self.assertEqual(new is decision, old is decision)  # trả nguyên đối tượng khi không đổi
                    self.assertEqual(new_io, old_io)
                    cases += 1
        self.assertEqual(cases, 2 * len(KEYS) * len(VERDICTS) * len(EXTRAS))
        # Mọi nhánh của quyết định đều được chạm: merge, wait chờ steward, human (steward thiếu workflow / human).
        self.assertEqual(
            {
                ma.on_check(runtime(self.base, {ma.KEY: w} if w else {}, {ma.KEY: c} if c else {}), {}, BASE)["verdict"]
                for w, c in KEYS
            },
            {"merge", "wait", "human"},
        )


class MergeCheckCliParityTest(unittest.TestCase):
    """`merge-check --pr-json` thật trên repo tạm (không mạng, ngoài phiên agent): đường cũ (patch `on_check` bằng bản
    cũ) và mới cho cùng stdout JSON, cùng văn bản, cùng exit; artefact `.pyz` (đường cài) chạy được nhánh mới."""

    def git(self, *args: str) -> None:
        cfg = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=main"]
        r = subprocess.run(["git", *cfg, "-c", "core.hooksPath=/dev/null", *args], cwd=self.repo, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def setUp(self) -> None:
        self.enterContext(isolated_git_environment())
        self.enterContext(unittest.mock.patch.dict(ma._FRESH, clear=True))
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-t5407-cli-")))
        self.repo = tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.pr_json = tmp / "pr.json"
        self.pr_json.write_text(json.dumps(STALE_PR), encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if k not in xt.STAGE_AGENT_ENV}
        self.env["CLAUDE_PROJECT_DIR"] = str(self.repo)
        self.enterContext(unittest.mock.patch.dict(os.environ, self.env, clear=True))

    def policy(self, actor: str, workflow: bool) -> None:
        text = f"merge_actor: {actor}\nmerge_hard_exceptions: auto\nmerge_autonomy: L3\nmerge_code_checks: quality\n"
        (self.repo / "xt.yaml").write_text(text, encoding="utf-8")
        wf = self.repo / ".github" / "workflows" / "pr-steward.yml"
        if workflow:
            wf.parent.mkdir(parents=True, exist_ok=True)
            wf.write_text(STEWARD_YML, encoding="utf-8")
        else:
            wf.unlink(missing_ok=True)
        self.git("add", "-A")
        self.git("commit", "-qm", f"chore: {actor}")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")  # chính sách đọc từ ref theo dõi nhánh đích

    def check(self, as_json: bool) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = xt.cmd_merge_check(argparse.Namespace(pr=None, pr_json=str(self.pr_json), json=as_json))
        return code, out.getvalue()

    def test_cli_old_and_new_paths_agree(self) -> None:
        seen = set()
        for actor, workflow in (("session", False), ("steward", True), ("steward", False), ("human", True)):
            self.policy(actor, workflow)
            for as_json in (True, False):
                with self.subTest(actor=actor, workflow=workflow, json=as_json):
                    new = self.check(as_json)
                    with unittest.mock.patch.object(ma, "on_check", legacy_on_check):
                        old = self.check(as_json)
                    self.assertEqual(new, old)
                    if as_json:
                        seen.add((json.loads(new[1])["verdict"], new[0]))
        self.assertEqual(seen, {("merge", 0), ("wait", 1), ("human", 1)})

    def test_packed_artifact_runs_the_new_path(self) -> None:
        self.assertIn("xt_policy_types.py", xt_pack.ARTIFACT_SCRIPTS)
        self.policy("steward", False)
        pyz = self.repo.parent / "xt.pyz"
        xt_pack.build(ROOT / "scripts", pyz)
        cmd = [sys.executable, "-I", str(pyz), "merge-check", "--pr-json", str(self.pr_json), "--json"]
        r = subprocess.run(cmd, capture_output=True, text=True, env=self.env, cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 1, r.stderr)
        got = json.loads(r.stdout)
        self.assertEqual(got["verdict"], "human")
        self.assertIn(ma.NO_STEWARD, got["reasons"])


if __name__ == "__main__":
    unittest.main()
