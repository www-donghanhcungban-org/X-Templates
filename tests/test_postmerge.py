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
from pathlib import Path, PureWindowsPath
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
        self.open: list[object] = []
        self.gh_fail = ""
        self.auto_delete = "true"
        self.origin_config = "https://github.example.test/owner/repo.git\0"
        env = unittest.mock.patch.dict(os.environ, {"GH_HOST": "", "GH_REPO": ""})
        env.start()
        self.addCleanup(env.stop)
        patch = unittest.mock.patch.object(pm, "_run", self.fake_run)
        patch.start()
        self.addCleanup(patch.stop)
        self.keys: dict[str, str] = {"tmp_prefix": "pm-"}
        self.core: Any = types.SimpleNamespace(
            project_dir=lambda: str(self.repo), _xt_keys=lambda _: self.keys, SCRIPT_DIR=self.repo / "scripts"
        )

    def fake_run(self, root: Path, *argv: str) -> tuple[int, str]:
        if argv == ("git", "config", "--local", "--no-includes", "-z", "--get-all", "remote.origin.url"):
            return (0, self.origin_config) if self.origin_config else (1, "")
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

    def test_ref_change_at_delete_keeps_new_tip(self) -> None:
        name = "feat/done"
        self.feature(name)
        newer = self.feature("feat/newer", record=False)

        transaction = pm._delete_transaction

        def move_tip(root: Path, ref: str, tip: str, rows: list[dict[str, str]]) -> str:
            self.git(self.repo, "branch", "-f", name, newer)
            return transaction(root, ref, tip, rows)

        with unittest.mock.patch.object(pm, "_delete_transaction", move_tip):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertEqual(self.git(self.repo, "rev-parse", name), newer)

    def test_worktree_switch_during_log_keeps_worktree(self) -> None:
        self.feature("feat/done")
        self.feature("feat/other", record=False)
        tree = self.tmp / "wt"
        self.git(self.repo, "worktree", "add", "-q", str(tree), "feat/done")
        log = pm._log

        def switch(root: Path, line: str) -> bool:
            self.git(tree, "checkout", "-q", "feat/other")
            return log(root, line)

        with unittest.mock.patch.object(pm, "_log", switch):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertEqual(self.git(tree, "branch", "--show-current"), "feat/other")
        self.assertIn("feat/done", self.branches())

    def test_detached_bisect_keeps_branch(self) -> None:
        self.feature("feat/done")
        tree = self.tmp / "wt"
        self.git(self.repo, "worktree", "add", "-q", str(tree), "feat/done")
        tip = self.commit(tree, "another", "b")
        self.merged["feat/done"][0]["headRefOid"] = tip
        self.git(tree, "bisect", "start", "HEAD", "main")
        self.assertEqual(self.git(tree, "branch", "--show-current"), "")
        self.assertEqual(pm.sweep_branches(self.repo, True).done, [])

    def test_worktree_commit_during_log_keeps_worktree(self) -> None:
        self.feature("feat/done")
        tree = self.tmp / "wt"
        self.git(self.repo, "worktree", "add", "-q", str(tree), "feat/done")
        log = pm._log

        def commit(root: Path, line: str) -> bool:
            self.commit(tree, "new", "chưa merge")
            return log(root, line)

        with unittest.mock.patch.object(pm, "_log", commit):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertTrue(tree.exists())

    def test_worktree_new_file_during_log_keeps_worktree(self) -> None:
        self.feature("feat/done")
        tree = self.tmp / "wt"
        self.git(self.repo, "worktree", "add", "-q", str(tree), "feat/done")
        log = pm._log

        def create_file(root: Path, line: str) -> bool:
            (tree / ".env").write_text("K=1")
            return log(root, line)

        with unittest.mock.patch.object(pm, "_log", create_file):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertTrue((tree / ".env").exists())

    def test_worktree_switch_at_same_tip_keeps_worktree(self) -> None:
        self.feature("feat/done")
        self.git(self.repo, "branch", "feat/same", "feat/done")
        tree = self.tmp / "wt"
        self.git(self.repo, "worktree", "add", "-q", str(tree), "feat/done")
        blocked = pm._blocker
        calls = 0

        def switch(path: Path) -> str:
            nonlocal calls
            calls += 1
            if calls == 2:
                self.git(tree, "checkout", "-q", "feat/same")
            return blocked(path)

        with unittest.mock.patch.object(pm, "_blocker", switch):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertEqual(self.git(tree, "branch", "--show-current"), "feat/same")

    def test_worktree_checkout_after_removal_keeps_branch(self) -> None:
        self.feature("feat/done")
        tree = self.tmp / "wt"
        self.git(self.repo, "worktree", "add", "-q", str(tree), "feat/done")

        def checkout(root: Path, *argv: str) -> tuple[int, str]:
            result = self.fake_run(root, *argv)
            if argv[-3:-1] == ("worktree", "remove"):
                self.git(self.repo, "checkout", "-q", "feat/done")
            return result

        with unittest.mock.patch.object(pm, "_run", checkout):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertIn("feat/done", self.branches())

    def test_github_proof_is_bound_to_origin(self) -> None:
        self.feature("feat/done")
        calls: list[tuple[str, ...]] = []

        def record(root: Path, *argv: str) -> tuple[int, str]:
            if argv[0] == "gh":
                calls.append(argv)
            return self.fake_run(root, *argv)

        with unittest.mock.patch.object(pm, "_run", record):
            self.assertEqual(len(pm.sweep_branches(self.repo, True).done), 1)
        self.assertEqual(len(calls), 2)
        for argv in calls:
            self.assertIn("--repo", argv)
            self.assertEqual(argv[argv.index("--repo") + 1], "github.example.test/owner/repo")

    def test_unverified_origin_keeps_branch(self) -> None:
        self.feature("feat/done")
        with unittest.mock.patch.dict(os.environ, {"GH_REPO": "other/repo"}):
            self.assertIn("origin", pm.sweep_branches(self.repo, False).notes[0])
        for config in ("", "local.git\0", self.origin_config * 2):
            self.origin_config = config
            self.assertIn("origin", pm.sweep_branches(self.repo, False).notes[0])
            self.assertEqual(pm.reminders(self.core), [])
        self.assertIn("feat/done", self.branches())

    def test_missing_or_invalid_pr_fields_keep_branch(self) -> None:
        tip = self.feature("feat/done")
        for pull in (
            {"number": 7, "headRefOid": tip},
            {"number": 7, "headRefOid": tip, "isCrossRepository": None},
            {"number": True, "headRefOid": tip, "isCrossRepository": False},
            {"number": 0, "headRefOid": tip, "isCrossRepository": False},
            {"number": "7", "headRefOid": tip, "isCrossRepository": False},
            {"number": 7, "headRefOid": None, "isCrossRepository": False},
            {"number": 7, "headRefOid": "main", "isCrossRepository": False},
            {"number": 7, "headRefOid": "z" * len(tip), "isCrossRepository": False},
        ):
            with self.subTest(pull=pull):
                self.merged["feat/done"] = [pull]
                self.assertEqual(pm.sweep_branches(self.repo, True).done, [])

    def test_merge_proof_uses_git_without_local_ancestry_overrides(self) -> None:
        self.feature("feat/done", record=False)
        self.git(self.repo, "checkout", "-qb", "tmp", "feat/done")
        head = self.commit(self.repo, "more", "m")
        self.git(self.repo, "checkout", "-q", "main")
        self.merged["feat/done"] = [{"number": 7, "headRefOid": head, "isCrossRepository": False}]
        run = subprocess.run

        def check(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
            if argv[:2] == ["git", "merge-base"]:
                self.assertEqual(kwargs["env"].get("GIT_NO_REPLACE_OBJECTS"), "1")
                self.assertEqual(kwargs["env"].get("GIT_GRAFT_FILE"), os.devnull)
            return run(argv, **kwargs)

        with unittest.mock.patch.object(subprocess, "run", check):
            self.assertEqual(len(pm.sweep_branches(self.repo, True).done), 1)

    def test_windows_gitdir_keeps_exact_case(self) -> None:
        admin = self.tmp / "worktrees" / "entry"
        admin.mkdir(parents=True)
        path = PureWindowsPath("C:/Projects/Case")
        with unittest.mock.patch.object(pm, "_git", return_value=(0, str(self.tmp))):
            for name in (path / ".git", (path / ".git").as_posix()):
                (admin / "gitdir").write_bytes(os.fsencode(name) + b"\n")
                self.assertEqual(pm._missing_admin(self.repo, path), admin)
                self.assertIsNone(pm._missing_admin(self.repo, path.with_name("case")))

    def test_missing_worktree_preserves_branch_and_checks_admin_state(self) -> None:
        tree = self.tree("feat/missing")
        admin = Path(self.git(tree, "rev-parse", "--absolute-git-dir"))
        self.feature("feat/done")
        shutil.rmtree(tree)
        with unittest.mock.patch.object(pm, "_git", return_value=(1, "")):
            self.assertIsNone(pm._missing_admin(self.repo, tree))
        self.assertIsNone(pm._missing_admin(self.repo, self.tmp / "unknown"))
        with unittest.mock.patch.object(pm, "_missing_admin", return_value=None):
            rows = pm._worktree_rows(self.repo)
            assert rows
            tip = self.git(self.repo, "rev-parse", "feat/done")
            result = pm._delete_transaction(self.repo, "refs/heads/feat/done", tip, rows)
            self.assertIn("thư mục quản trị", result)
        duplicate = admin.parent / "duplicate"
        duplicate.mkdir()
        shutil.copyfile(admin / "gitdir", duplicate / "gitdir")
        self.assertIsNone(pm._missing_admin(self.repo, tree))
        shutil.rmtree(duplicate)
        for marker in ("rebase-apply", "rebase-merge", "BISECT_START"):
            (admin / marker).touch()
            self.assertIsNone(pm._worktrees(self.repo))
            (admin / marker).unlink()
        pm.sweep_branches(self.repo, False)
        self.assertIn("feat/missing", self.branches())
        self.assertNotIn("feat/done", self.branches())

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

    def tree(self, name: str) -> Path:
        path = self.tmp / name.replace("/", "-")
        self.feature(name)
        self.git(self.repo, "worktree", "add", "-q", str(path), name)
        return path

    def test_ambiguous_index_names_keep_worktree(self) -> None:
        for index, name in enumerate(("a\rb", os.fsdecode(b"a\xffb"))):
            with self.subTest(index=index):
                path = self.tree(f"feat/marked-{index}")
                (path / name).write_text("old")
                self.git(path, "add", "--", name)
                self.git(path, "commit", "-qm", "tracked")
                self.git(path, "update-index", "--assume-unchanged", name)
                (path / name).write_text("new")
                self.assertTrue(pm._blocker(path))

    def test_hidden_changes_keep_the_worktree(self) -> None:
        """AUD-HAR-1105: cấu hình hay cờ index làm `git status` im lặng từng khiến worktree còn việc bị gỡ như worktree sạch."""
        self.git(self.repo, "config", "status.showUntrackedFiles", "no")
        (self.tree("feat/new") / "moi.py").write_text("x")
        (self.tree("feat/env") / ".env").write_text("K=1")
        for flag in ("--skip-worktree", "--assume-unchanged"):
            path = self.tree(f"feat/{flag.strip('-')}")
            self.git(path, "update-index", flag, ".gitignore")
            (path / ".gitignore").write_text("đã sửa")
        sparse = self.tree("feat/sparse")
        self.git(sparse, "update-index", "--skip-worktree", ".gitignore")
        (sparse / ".gitignore").unlink()  # tệp nằm ngoài sparse-checkout: không có gì để mất
        report = pm.sweep_branches(self.repo, False)
        self.assertEqual([d.split()[1] for d in report.done], ["feat/sparse"])
        self.assertEqual(len(report.kept), 4)
        for path in ("feat-new/moi.py", "feat-env/.env", "feat-skip-worktree", "feat-assume-unchanged"):
            self.assertTrue((self.tmp / path).exists(), path)

    def test_git_itself_refuses_when_a_file_appears_after_the_check(self) -> None:
        self.git(self.repo, "config", "status.showUntrackedFiles", "no")
        path = self.tree("feat/new")
        (path / "moi.py").write_text("x")
        with unittest.mock.patch.object(pm, "_blocker", return_value=""):
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.assertTrue((path / "moi.py").exists())

    def test_deletes_from_a_subfolder_project_and_beside_a_bare_repo(self) -> None:
        self.feature("feat/a")
        (self.repo / "app").mkdir()
        self.assertEqual(len(pm.sweep_branches(self.repo / "app", False).done), 1)
        bare, work = self.tmp / "bare.git", self.tmp / "work"
        tip = self.feature("feat/b")
        self.git(self.tmp, "clone", "-q", "--bare", str(self.repo), str(bare))
        self.git(bare, "worktree", "add", "-q", str(work), "main")
        self.assertEqual(pm._delete_tip(work, "refs/heads/feat/b", tip), "")
        self.assertNotIn("feat/b", self.git(bare, "branch", "--list", "feat/b"))

    def test_fail_closed(self) -> None:
        self.feature("feat/done")
        for state in ("open", "merged"):
            self.gh_fail = state
            self.assertEqual(pm.sweep_branches(self.repo, False).done, [])
        self.gh_fail = ""
        self.assertIn("feat/done", self.branches())
        with unittest.mock.patch.object(pm, "_log", return_value=False):
            self.assertIn("nhật ký", pm.sweep_branches(self.repo, False).kept[0])
        with unittest.mock.patch.object(pm, "_delete_transaction", return_value="hỏng"):
            self.assertTrue(pm.sweep_branches(self.repo, False).kept[0].endswith("hỏng"))
        self.git(self.repo, "worktree", "add", "-q", str(self.tmp / "wt"), "feat/done")

        def fail(root: Path, *argv: str) -> tuple[int, str]:
            if argv[-3:-1] == ("worktree", "remove"):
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
        for command in ("status", "ls-files"):
            with failing(command):
                self.assertIn("không đọc", pm._blocker(self.repo))
        with failing("rev-parse", "--show-toplevel"):
            self.assertIn("không đọc", pm._delete_tip(self.repo, "refs/heads/feat/done2", "0" * 40))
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
        for out in ("{", "{}", "[{}, null]"):
            with unittest.mock.patch.object(pm, "_run", return_value=(0, out)):
                target = xt_merge_intent.RepoTarget("github.example.test", "owner/repo")
                self.assertIsNone(pm._gh_list(self.repo, target, "--state", "open"))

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

    def test_delete_requires_complete_worktree_snapshot(self) -> None:
        name = "feat/late"
        ref = f"refs/heads/{name}"
        tip = self.feature(name)
        for rows in (None, [], [{"worktree": str(self.repo)}], [{"branch": ref}]):
            with self.subTest(rows=rows), unittest.mock.patch.object(pm, "_worktree_rows", return_value=rows):
                self.assertTrue(pm._delete_tip(self.repo, ref, tip))
                self.assertEqual(self.git(self.repo, "rev-parse", ref), tip)

    def test_checkout_during_delete(self) -> None:
        name = "feat/late"
        tip = self.feature(name)

        transaction = pm._delete_transaction

        def checkout(root: Path, ref: str, tip: str, rows: list[dict[str, str]]) -> str:
            self.git(root, "checkout", "-q", name)
            result = transaction(root, ref, tip, rows)
            self.commit(root, "after", "checkout")
            return result

        with unittest.mock.patch.object(pm, "_delete_transaction", checkout):
            self.assertFalse(pm.sweep_branches(self.repo, False).done)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD^"), tip)

    def test_detached_worktree_checkout_at_same_tip(self) -> None:
        name = "feat/late"
        tip = self.feature(name)
        path = self.tmp / "same-tip"
        self.git(self.repo, "worktree", "add", "-q", "--detach", str(path), tip)
        transaction = pm._delete_transaction

        def checkout(root: Path, ref: str, tip: str, rows: list[dict[str, str]]) -> str:
            self.git(path, "checkout", "-q", name)
            return transaction(root, ref, tip, rows)

        with unittest.mock.patch.object(pm, "_delete_transaction", checkout):
            self.assertFalse(pm.sweep_branches(self.repo, False).done)
        self.assertEqual(self.git(path, "rev-parse", "HEAD"), tip)

    def test_incomplete_open_page_keeps_branches(self) -> None:
        tip = self.feature("feat/late")
        for value in (None, "", 12, "  "):
            with self.subTest(value=value):
                self.open = [{"headRefName": "other", "baseRefName": value}]
                self.assertFalse(pm.sweep_branches(self.repo, True).done)
                self.assertEqual(self.git(self.repo, "rev-parse", "feat/late"), tip)

    def test_full_open_page_keeps_branches(self) -> None:
        self.feature("feat/late")
        self.open = [{"headRefName": f"head-{i}", "baseRefName": "main"} for i in range(200)]
        self.assertFalse(pm.sweep_branches(self.repo, True).done)

    def test_parser(self) -> None:
        parser = argparse.ArgumentParser()
        pm.add_parsers(parser.add_subparsers(), self.core)
        with self.assertRaises(SystemExit) as error:
            parser.parse_args(["cleanup-merged", "--dry-run", "--auto"])
        self.assertEqual(error.exception.code, 2)
        args = parser.parse_args(["cleanup-merged", "--dry-run"])
        with unittest.mock.patch.object(pm, "command", return_value=0) as command:
            self.assertEqual(args.fn(args), 0)
        command.assert_called_once()


if __name__ == "__main__":
    unittest.main()
