"""ADR-0196: `xt.py cleanup-merged` — repo git thật trong thư mục tạm riêng, `gh` giả."""

from __future__ import annotations

import argparse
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
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_merge_intent
import xt_postmerge as pm
import xt_tmpclean

REAL_RUN = pm._run


class PostMergeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="postmerge-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.origin, self.repo = self.tmp / "origin.git", self.tmp / "repo"
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        self.git(self.tmp, "clone", "-q", str(self.origin), str(self.repo))
        for key, value in (("user.name", "t"), ("user.email", "t@example.invalid"), ("core.hooksPath", "/dev/null")):
            self.git(self.repo, "config", key, value)
        self.commit(self.repo, ".gitignore", "node_modules/\n.env\n")
        self.git(self.repo, "push", "-q", "origin", "HEAD:main")
        self.merged: dict[str, list[dict[str, Any]]] = {}
        self.open: list[dict[str, str]] = []
        self.gh_fail = ""
        self.auto_delete = "true"
        patch = unittest.mock.patch.object(pm, "_run", self.fake_run)
        patch.start()
        self.addCleanup(patch.stop)
        self.keys: dict[str, str] = {"tmp_prefix": "pm-"}
        self.core: Any = types.SimpleNamespace(
            project_dir=lambda: str(self.repo), _xt_keys=lambda _: self.keys, SCRIPT_DIR=self.repo / "scripts"
        )

    def fake_run(self, root: Path, *argv: str) -> tuple[int, str]:
        if argv[0] != "gh":
            return REAL_RUN(root, *argv)
        if argv[1] == "repo":
            return 0, self.auto_delete
        state = argv[argv.index("--state") + 1]
        if self.gh_fail == state:
            return 1, "offline"
        if state == "open":
            return 0, json.dumps(self.open)
        return 0, json.dumps(self.merged.get(argv[argv.index("--head") + 1], []))

    def git(self, cwd: Path, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, cwd: Path, name: str, text: str) -> str:
        (cwd / name).write_text(text)
        self.git(cwd, "add", name)
        self.git(cwd, "commit", "-qm", name)
        return self.git(cwd, "rev-parse", "HEAD")

    def feature(self, name: str, number: int = 7, record: bool = True) -> str:
        self.git(self.repo, "checkout", "-qb", name, "main")
        sha = self.commit(self.repo, name.replace("/", "-"), name)
        self.git(self.repo, "checkout", "-q", "main")
        if record:
            self.merged[name] = [{"number": number, "headRefOid": sha, "isCrossRepository": False}]
        return sha

    def branches(self) -> list[str]:
        return self.git(self.repo, "for-each-ref", "--format=%(refname:strip=2)", "refs/heads").split()

    def test_deletes_only_proven_merged_branches_and_logs_sha(self) -> None:
        sha = self.feature("feat/done")
        self.feature("feat/unmerged", record=False)
        self.feature("feat/fork")
        self.merged["feat/fork"][0]["isCrossRepository"] = True
        self.feature("feat/base-of-open")
        self.open = [{"headRefName": "other", "baseRefName": "feat/base-of-open"}]
        self.feature("feat/ahead")
        self.git(self.repo, "checkout", "-q", "feat/ahead")
        self.commit(self.repo, "extra", "x")
        self.git(self.repo, "checkout", "-q", "main")
        self.git(self.repo, "branch", "feat/fresh", "main")
        self.merged["feat/fresh"] = [{"number": 1, "headRefOid": sha, "isCrossRepository": False}]
        self.merged["feat/nohead"] = [{"number": 2}]
        self.git(self.repo, "branch", "feat/nohead", "main")
        dry = pm.sweep_branches(self.repo, True)
        self.assertEqual(len(dry.done), 1)
        self.assertIn("feat/done", self.branches())
        report = pm.sweep_branches(self.repo, False)
        self.assertEqual(report.done, [f"nhánh feat/done {sha[:8]} (PR #7)"])
        self.assertNotIn("feat/done", self.branches())
        for kept in ("feat/unmerged", "feat/fork", "feat/base-of-open", "feat/ahead", "feat/fresh", "feat/nohead"):
            self.assertIn(kept, self.branches())
        self.assertIn(f"branch feat/done {sha} PR#7", (self.repo / ".git" / pm.LOG_NAME).read_text())

    def test_branch_behind_merged_head_is_deleted(self) -> None:
        first = self.feature("feat/behind", record=False)
        self.git(self.repo, "checkout", "-qb", "tmp", "feat/behind")
        head = self.commit(self.repo, "more", "m")
        self.git(self.repo, "checkout", "-q", "main")
        self.merged["feat/behind"] = [{"number": 3, "headRefOid": head, "isCrossRepository": False}]
        self.assertEqual(pm.sweep_branches(self.repo, False).done, [f"nhánh feat/behind {first[:8]} (PR #3)"])

    def test_worktrees(self) -> None:
        for name in ("feat/clean", "feat/dirty", "feat/secret", "feat/locked"):
            self.feature(name)
            self.git(self.repo, "worktree", "add", "-q", str(self.tmp / name.replace("/", "-")), name)
        (self.tmp / "feat-clean" / "node_modules").mkdir()
        (self.tmp / "feat-clean" / "node_modules" / "a").write_text("a")
        (self.tmp / "feat-dirty" / "new.txt").write_text("n")
        (self.tmp / "feat-secret" / ".env").write_text("K=1")
        self.git(self.repo, "worktree", "lock", str(self.tmp / "feat-locked"))
        self.git(self.repo, "worktree", "add", "-q", "--detach", str(self.tmp / "detached"))
        self.feature("feat/here")
        self.git(self.repo, "checkout", "-q", "feat/here")
        report = pm.sweep_branches(self.repo, False)
        self.assertEqual([d.split()[1] for d in report.done], ["feat/clean"])
        self.assertFalse((self.tmp / "feat-clean").exists())
        self.assertEqual(len(report.kept), 4)
        for name in ("feat/dirty", "feat/secret", "feat/locked", "feat/here"):
            self.assertIn(name, self.branches())

    def test_fail_closed(self) -> None:
        self.feature("feat/done")
        for state in ("open", "merged"):
            self.gh_fail = state
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.gh_fail = ""
        self.assertIn("feat/done", self.branches())
        with unittest.mock.patch.object(pm, "_log", return_value=False):
            self.assertIn("nhật ký", pm.sweep_branches(self.repo, False).kept[0])
        for verb in ("branch", "worktree"):
            if verb == "worktree":
                self.git(self.repo, "worktree", "add", "-q", str(self.tmp / "wt"), "feat/done")

            def fail(root: Path, *argv: str, verb: str = verb) -> tuple[int, str]:
                if argv[1:3] in ((verb, "-D"), (verb, "remove")):
                    return 1, "hỏng"
                return self.fake_run(root, *argv)

            with unittest.mock.patch.object(pm, "_run", fail):
                self.assertTrue(pm.sweep_branches(self.repo, False).kept[0].endswith("hỏng"))

    def test_git_failures(self) -> None:
        self.feature("feat/done")

        def failing(*prefix: str) -> Any:
            def run(root: Path, *argv: str) -> tuple[int, str]:
                return (1, "x") if argv[1 : 1 + len(prefix)] == prefix else self.fake_run(root, *argv)

            return unittest.mock.patch.object(pm, "_run", run)

        with failing("fetch"):
            self.assertIn("fetch", pm.sweep_branches(self.repo, False).notes[0])
        self.feature("feat/done2")
        with failing("worktree", "list"):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        with failing("for-each-ref"):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        with failing("rev-parse", "--git-common-dir"):
            self.assertFalse(pm._log(self.repo, "x"))
        with failing("status"):
            self.assertIn("không đọc", pm._blocker(self.repo))
        with unittest.mock.patch("builtins.open", side_effect=OSError):
            self.assertFalse(pm._log(self.repo, "x"))

    def test_helpers(self) -> None:
        self.assertEqual(pm.default_branch(self.repo), "main")
        self.git(self.repo, "remote", "set-head", "origin", "main")
        self.assertEqual(pm.default_branch(self.repo), "main")
        plain = self.tmp / "plain"
        self.git(self.tmp, "init", "-q", str(plain))
        self.assertEqual(pm.default_branch(plain), "")
        self.assertIn("nhánh mặc định", pm.sweep_branches(plain, False).notes[0])
        self.assertEqual(REAL_RUN(self.tmp, "no-such-binary-xyz")[0], 127)
        for out in ("{", "{}"):
            with unittest.mock.patch.object(pm, "_run", return_value=(0, out)):
                self.assertIsNone(pm._gh_list(self.repo, "--state", "open"))

    def test_tmp_and_command(self) -> None:
        base = self.tmp / "t"
        base.mkdir()
        for name in ("pm-old", "other"):
            (base / name).write_text("x")
            os.utime(base / name, (0, 0))
        report = pm.run(self.core, False, [base, base, self.tmp / "missing"])
        self.assertEqual(report.done, [str(base / "pm-old")])
        self.assertTrue((base / "other").exists())
        self.keys = {}
        (self.repo / ".xtemplates").mkdir()
        self.assertIn("tmp_prefix", pm.sweep_tmp(self.core, [base], False).notes[0])
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(pm, "sweep_tmp", return_value=pm.Report()):
            self.assertEqual(pm.command(self.core, argparse.Namespace(auto=False, dry_run=True)), 0)
        self.assertIn("sẽ xoá 0 mục", out.getvalue())
        self.assertIn("giữ a", pm.render(pm.Report(["d"], ["a"], ["n"]), False))

    def test_auto(self) -> None:
        def call(result: Any) -> str:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), unittest.mock.patch.object(pm, "run", **result):
                self.assertEqual(pm.command(self.core, argparse.Namespace(auto=True, dry_run=False)), 0)
            return out.getvalue()

        self.assertIn("đã xoá 1", call({"return_value": pm.Report(["x"])}))
        self.assertEqual(call({"return_value": pm.Report()}), "")
        self.assertIn("bỏ qua", call({"side_effect": OSError("x")}))
        self.keys = {pm.CONFIG_KEY: "off"}
        self.assertEqual(call({"side_effect": AssertionError}), "")
        self.keys = {}
        self.git(self.repo, "remote", "remove", "origin")
        self.assertFalse(pm.enabled(self.core))

    def test_keeps_temp_entries_holding_git(self) -> None:
        base = self.tmp / "t"
        (base / "pm-clone" / "a" / ".git").mkdir(parents=True)
        (base / "pm-plain" / "a").mkdir(parents=True)
        (base / "pm-link").symlink_to(base / "pm-clone")
        for path in [*base.rglob("*"), *base.iterdir()]:
            os.utime(path, (0, 0), follow_symlinks=False)
        report = pm.sweep_tmp(self.core, [base], False)
        self.assertEqual(report.done, [str(base / "pm-link"), str(base / "pm-plain")])
        self.assertTrue((base / "pm-clone").exists())

    def test_reminds_both_sides(self) -> None:
        self.assertEqual(pm.reminders(self.core), [])
        self.auto_delete, self.keys = "false", {pm.CONFIG_KEY: "off"}
        local, remote = pm.reminders(self.core)
        self.assertIn("ở máy", local)
        self.assertIn("delete_branch_on_merge", remote)

    def test_missing_module_is_skipped(self) -> None:
        """Bản cài không có `xt_postmerge`: `merge-watch` và `tmp-clean` vẫn chạy."""
        with unittest.mock.patch.dict(sys.modules, {"xt_postmerge": None}):
            xt_merge_intent._cleanup_merged(self.core)
            parser = argparse.ArgumentParser()
            xt_tmpclean.add_parsers(parser.add_subparsers(), self.core)
        with unittest.mock.patch.object(pm, "auto") as auto:
            xt_merge_intent._cleanup_merged(self.core)
        auto.assert_called_once_with(self.core)

    def test_auto_ignores_a_project_the_tool_does_not_live_in(self) -> None:
        self.core.SCRIPT_DIR = self.tmp / "elsewhere"
        with unittest.mock.patch.object(pm, "_run", side_effect=AssertionError):
            self.assertFalse(pm.enabled(self.core))

    def test_parser(self) -> None:
        parser = argparse.ArgumentParser()
        pm.add_parsers(parser.add_subparsers(), self.core)
        args = parser.parse_args(["cleanup-merged", "--dry-run"])
        with unittest.mock.patch.object(pm, "command", return_value=0) as command:
            self.assertEqual(args.fn(args), 0)
        command.assert_called_once()


if __name__ == "__main__":
    unittest.main()
