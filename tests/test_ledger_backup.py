"""T-5841: sao lưu và dựng lại sổ `.autopilot/` (scripts/xt_ledger_backup.py)."""

from __future__ import annotations

import base64
import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

lb = importlib.import_module("xt_ledger_backup")

EVIDENCE = '{"task": "T-001", "finished": "2026-01-02T03:04:05+00:00", "exit_code": 0}\n'


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


class Repo(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "CLAUDE_PROJECT_DIR"}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = self.tmp / "dự án"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "init")
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.repo)
        self.store = self.repo / ".git" / lb.STORE

    def put(self, rel: str, text: str, root: Path | None = None) -> Path:
        path = (root or self.repo) / ".autopilot" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def fill(self, root: Path | None = None) -> None:
        self.put("state.json", '{"active": false, "note": "Tiếng Việt"}\n', root)
        self.put("evidence/T-001.json", EVIDENCE, root)
        self.put("verified.json", '{"ok": true}\n', root)
        self.put("state.lock", "", root)
        self.put(".state.json.abc.tmp", "dở", root)

    def run_cli(self, *args: str, cwd: Path | None = None) -> tuple[int, str]:
        out = io.StringIO()
        with (
            contextlib.chdir(cwd or self.repo),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
        ):
            code = lb.main(list(args))
        return code, out.getvalue()

    def snapshots(self) -> list[Path]:
        return sorted(self.store.glob("*/*.json"))

    def wipe(self) -> None:
        for path in sorted((self.repo / ".autopilot").rglob("*"), reverse=True):
            path.rmdir() if path.is_dir() else path.unlink()
        (self.repo / ".autopilot").rmdir()


class Backup(Repo):
    def test_snapshot_private_hashed_and_without_locks(self) -> None:
        self.fill()
        code, out = self.run_cli("backup")
        self.assertEqual(code, 0, out)
        (snap,) = self.snapshots()
        data = json.loads(snap.read_text(encoding="utf-8"))
        self.assertEqual(sorted(data["files"]), ["evidence/T-001.json", "state.json", "verified.json"])
        self.assertEqual(snap.stat().st_mode & 0o777, 0o600)
        self.assertEqual(snap.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.store.stat().st_mode & 0o777, 0o700)
        self.assertEqual(list(self.store.rglob("*.tmp")), [])

    def test_unchanged_ledger_is_not_copied_again_and_old_ones_are_pruned(self) -> None:
        self.fill()
        self.run_cli("backup", "--keep", "2")
        code, out = self.run_cli("backup", "--keep", "2")
        self.assertEqual((code, len(self.snapshots())), (0, 1), out)
        for n in range(3):
            self.put("runs.jsonl", f"{n}\n")
            self.run_cli("backup", "--keep", "2")
        kept = [json.loads(p.read_text(encoding="utf-8")) for p in self.snapshots()]
        texts = [base64.b64decode(k["files"]["runs.jsonl"]["data"]) for k in kept]
        self.assertEqual(texts, [b"1\n", b"2\n"])

    def test_empty_or_missing_ledger_makes_nothing(self) -> None:
        code, out = self.run_cli("backup")
        self.assertEqual(code, 0, out)
        self.put("state.lock", "")
        self.run_cli("backup")
        self.assertEqual(self.snapshots(), [])

    def test_keep_below_one_is_refused(self) -> None:
        self.fill()
        code, out = self.run_cli("backup", "--keep", "0")
        self.assertEqual(code, 2, out)
        self.assertEqual(self.snapshots(), [])

    def test_root_that_is_not_a_worktree_is_refused(self) -> None:
        fake = self.repo / "nháp"
        self.put("evidence/T-001.json", EVIDENCE, fake)
        code, out = self.run_cli("backup", "--root", str(fake))
        self.assertEqual(code, 2, out)
        self.assertIn("không phải gốc sổ", out)

    def test_outside_git_is_an_input_error(self) -> None:
        plain = self.tmp / "không-git"
        plain.mkdir()
        os.environ["CLAUDE_PROJECT_DIR"] = str(plain)
        code, out = self.run_cli("backup", cwd=plain)
        self.assertEqual(code, 2, out)

    def test_git_missing_is_an_input_error(self) -> None:
        with mock.patch.object(lb.xt, "_git", side_effect=OSError("không có git")):
            code, out = self.run_cli("check")
        self.assertEqual(code, 2, out)

    def test_unlistable_worktrees_are_an_input_error(self) -> None:
        with mock.patch.object(lb.xt, "_worktree_roots", return_value=None):
            code, out = self.run_cli("check")
        self.assertEqual(code, 2, out)

    def test_symlink_in_ledger_is_skipped_and_reported(self) -> None:
        self.fill()
        secret = self.tmp / "secret"
        secret.write_text("khoá", encoding="utf-8")
        (self.repo / ".autopilot" / "link").symlink_to(secret)
        (self.repo / ".autopilot" / "linkdir").symlink_to(self.tmp)
        code, out = self.run_cli("backup")
        self.assertEqual(code, 0, out)
        self.assertIn("bỏ qua symlink: link", out)
        self.assertNotIn("link", json.loads(self.snapshots()[0].read_text(encoding="utf-8"))["files"])

    def test_read_error_is_reported_not_swallowed(self) -> None:
        self.fill()
        with mock.patch.object(lb.os, "scandir", side_effect=PermissionError("cấm")):
            code, out = self.run_cli("backup")
        self.assertEqual(code, 2, out)
        self.assertEqual(self.snapshots(), [])


class Restore(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.fill()
        os.utime(self.repo / ".autopilot" / "evidence" / "T-001.json", ns=(10**18, 10**18))
        self.run_cli("backup")

    def test_restores_lost_ledger_without_making_it_look_freshly_run(self) -> None:
        self.wipe()
        code, out = self.run_cli("restore")
        self.assertEqual(code, 0, out)
        evidence = self.repo / ".autopilot" / "evidence" / "T-001.json"
        self.assertEqual(evidence.read_text(encoding="utf-8"), EVIDENCE)
        self.assertEqual(evidence.stat().st_mtime_ns, 10**18)
        self.assertFalse((self.repo / ".autopilot" / "verified.json").exists())
        marker = json.loads((self.repo / ".autopilot" / lb.MARKER).read_text(encoding="utf-8"))
        self.assertIn("/", marker["snapshot"])
        self.assertIn("loop verify --all", out)

    def test_fills_only_missing_files_and_is_repeatable(self) -> None:
        (self.repo / ".autopilot" / "state.json").unlink()
        code, out = self.run_cli("restore")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.repo / ".autopilot" / "state.json").is_file())
        code, out = self.run_cli("restore")
        self.assertEqual(code, 0, out)
        self.assertIn("không có gì để dựng", out)

    def test_different_ledger_is_never_overwritten_without_the_flag(self) -> None:
        self.put("state.json", '{"active": true}\n')
        (self.repo / ".autopilot" / "evidence" / "T-001.json").unlink()
        code, out = self.run_cli("restore")
        self.assertEqual(code, 1, out)
        self.assertIn("state.json (mới hơn bản sao)", out)
        self.assertEqual((self.repo / ".autopilot" / "state.json").read_text(encoding="utf-8"), '{"active": true}\n')
        self.assertFalse((self.repo / ".autopilot" / "evidence" / "T-001.json").exists())

    def test_extra_file_counts_as_different(self) -> None:
        extra = self.put("runs.jsonl", "mới\n")
        os.utime(extra, ns=(1, 1))
        code, out = self.run_cli("restore")
        self.assertEqual(code, 1, out)
        self.assertIn("runs.jsonl (không có trong bản sao)", out)

    def test_overwrite_saves_the_current_ledger_first(self) -> None:
        path = self.put("state.json", "cũ hơn\n")
        os.utime(path, ns=(1, 1))
        self.put("runs.jsonl", "giữ\n")
        code, out = self.run_cli("restore")
        self.assertIn("state.json (khác bản sao)", out)
        self.assertEqual(code, 1, out)
        code, out = self.run_cli("restore", "--snapshot", self.selector(0), "--overwrite")
        self.assertEqual(code, 0, out)
        self.assertIn("Tiếng Việt", path.read_text(encoding="utf-8"))
        self.assertEqual((self.repo / ".autopilot" / "runs.jsonl").read_text(encoding="utf-8"), "giữ\n")
        self.assertEqual(len(self.snapshots()), 2)

    def selector(self, index: int) -> str:
        snap = self.snapshots()[index]
        return f"{snap.parent.name}/{snap.stem}"

    def test_tampered_snapshot_is_refused_and_nothing_written(self) -> None:
        (snap,) = self.snapshots()
        good = snap.read_text(encoding="utf-8")
        data = json.loads(good)
        forged = base64.b64encode(b'{"exit_code": 0}').decode()

        def entry(**change: object) -> str:
            copy = json.loads(good)
            copy["files"]["evidence/T-001.json"].update(change)
            return json.dumps(copy)

        def renamed(name: str) -> str:
            copy = json.loads(good)
            copy["files"][name] = copy["files"].pop("state.json")
            return json.dumps(copy)

        cases = {
            "data": entry(data=forged),
            "digest": json.dumps({**data, "digest": "0" * 64}),
            "base64": entry(data="!!!"),
            "mtime": entry(mtime_ns="x"),
            "format": json.dumps({**data, "format": 99}),
            "not-object": "[]",
            "json": "{",
            "files": json.dumps({**data, "files": []}),
            "escape": renamed("../state.json"),
            "absolute": renamed("/etc/x"),
        }
        self.wipe()
        for name, text in cases.items():
            with self.subTest(name):
                snap.write_text(text, encoding="utf-8")
                code, out = self.run_cli("restore")
                self.assertEqual(code, 2, out)
                self.assertFalse((self.repo / ".autopilot" / "evidence").exists())
        code, out = self.run_cli("list")
        self.assertIn("HỎNG", out)

    def test_selector_cannot_leave_the_store(self) -> None:
        for bad in ("../x", "a/../b", "chỉ-một", "a/b/c", "không/có"):
            with self.subTest(bad):
                code, out = self.run_cli("restore", "--snapshot", bad)
                self.assertEqual(code, 2, out)

    def test_no_snapshot_for_this_worktree(self) -> None:
        other = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", str(other))
        code, out = self.run_cli("restore", "--root", str(other))
        self.assertEqual(code, 2, out)
        self.assertIn("list", out)
        code, out = self.run_cli("restore", "--root", str(other), "--snapshot", self.selector(0))
        self.assertEqual(code, 0, out)
        self.assertEqual((other / ".autopilot" / "evidence" / "T-001.json").read_text(encoding="utf-8"), EVIDENCE)

    def test_symlink_in_target_ledger_is_refused_even_with_overwrite(self) -> None:
        path = self.repo / ".autopilot" / "state.json"
        path.unlink()
        path.symlink_to(self.tmp / "ngoài")
        code, out = self.run_cli("restore", "--overwrite")
        self.assertEqual(code, 2, out)
        self.assertFalse((self.tmp / "ngoài").exists())

    def test_symlinked_ledger_directory_is_refused(self) -> None:
        self.wipe()
        (self.tmp / "nơi khác").mkdir()
        (self.repo / ".autopilot").symlink_to(self.tmp / "nơi khác")
        code, out = self.run_cli("restore")
        self.assertEqual(code, 2, out)
        self.assertEqual(list((self.tmp / "nơi khác").iterdir()), [])

    def test_failed_write_leaves_no_partial_file(self) -> None:
        self.wipe()
        with mock.patch.object(lb.os, "replace", side_effect=OSError("đĩa đầy")):
            code, out = self.run_cli("restore")
        self.assertEqual(code, 2, out)
        self.assertEqual(list((self.repo / ".autopilot").rglob("*.tmp")), [])


class Worktrees(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.wt = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", str(self.wt))

    def test_check_warns_until_the_only_copy_is_backed_up(self) -> None:
        self.fill(self.wt)
        code, out = self.run_cli("check")
        self.assertEqual(code, 1, out)
        self.assertIn(f"{self.wt}: sổ duy nhất", out)
        code, out = self.run_cli("backup", "--all")
        self.assertEqual(code, 0, out)
        code, out = self.run_cli("check")
        self.assertEqual(code, 0, out)
        self.put("runs.jsonl", "thêm\n", self.wt)
        code, out = self.run_cli("check", "--root", str(self.wt))
        self.assertEqual(code, 1, out)

    def test_damaged_newest_snapshot_does_not_count_as_a_copy(self) -> None:
        self.fill(self.wt)
        self.run_cli("backup", "--all")
        self.snapshots()[0].write_text("{", encoding="utf-8")
        code, out = self.run_cli("check")
        self.assertEqual(code, 1, out)
        code, out = self.run_cli("backup", "--all")
        self.assertEqual((code, len(self.snapshots())), (0, 2), out)

    def test_default_root_follows_the_worktree_of_the_cwd(self) -> None:
        self.fill(self.wt)
        code, out = self.run_cli("backup", cwd=self.wt)
        self.assertEqual(code, 0, out)
        self.assertTrue(self.snapshots()[0].parent.name.startswith("wt-"))

    def test_backup_survives_worktree_removal(self) -> None:
        self.fill(self.wt)
        self.run_cli("backup", "--all")
        git(self.repo, "worktree", "remove", "--force", str(self.wt))
        code, out = self.run_cli("list")
        self.assertEqual(code, 0, out)
        self.assertIn(str(self.wt), out)

    def test_project_in_a_subdirectory_uses_the_same_subdirectory(self) -> None:
        for tree in (self.repo, self.wt):
            (tree / "apps").mkdir()
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.repo / "apps")
        self.fill(self.wt / "apps")
        code, out = self.run_cli("check", cwd=self.repo / "apps")
        self.assertEqual(code, 1, out)
        self.assertIn(str(self.wt / "apps"), out)

    def test_script_runs_as_a_program(self) -> None:
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt_ledger_backup.py"), "check"],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
