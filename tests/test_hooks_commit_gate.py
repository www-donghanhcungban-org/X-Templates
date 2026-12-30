"""Cổng commit của hook (`pre-bash-guard.sh` → `guard.py`): cổng nhanh/đầy đủ, worktree, cách viết đường dẫn."""

from __future__ import annotations

import concurrent.futures
import json
import ntpath
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/hooks_support.py
import hooks_support
from patch_used import patch_used
from hooks_support import HOOKS, ROOT, context, decision, run_hook


@unittest.skipIf(shutil.which("bash") is None or shutil.which("git") is None, "cần bash + git")
class CommitGateRepoTest(unittest.TestCase):
    """Cổng commit chạy ở repo NHẬN commit: từng chạy cổng của dự án phiên cho `cd ../repo-khac && git commit`."""

    def test_windows_payload_preserves_absolute_checkout_only(self):
        guard = hooks_support._guard()
        command = "git commit -m fixture"
        with patch.object(guard.os, "path", ntpath), patch.object(guard, "bash_decision", return_value={}) as decide:
            for cwd in (r"C:\project\wt", "D:/project/wt", "/c/project/wt", "C:relative", "relative"):
                payload = {"tool_input": {"command": command}, "cwd": cwd}
                guard._rule_decision("bash", payload, "C:/project")
                decide.assert_called_with(command, "C:/project", None if cwd.endswith("relative") else cwd)

    def repo(self, path: Path, test_cmd: str | None) -> Path:
        path.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(path)], check=True)
        if test_cmd is not None:
            (path / "scripts").mkdir()
            shutil.copy(ROOT / "scripts" / "dev-task.sh", path / "scripts" / "dev-task.sh")
            (path / "xt.yaml").write_text(f"test: {test_cmd}\n", encoding="utf-8")
        return path

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.proj = self.repo(self.tmp / "proj", "echo GATE-PROJ")
        self.other = self.repo(self.tmp / "other", "sh -c 'echo GATE-OTHER; exit 1'")

    def hook(self, cmd: str) -> tuple[int, str, str]:
        return run_hook("pre-bash-guard.sh", {"tool_input": {"command": cmd}, "cwd": str(self.proj)}, self.proj)

    def test_gate_runs_in_committed_repo(self):
        # Repo NGOÀI dự án: không chạy cổng của dự án (AUD-HAR-013) và cũng không chạy cổng (mã) của repo đó — hỏi
        # người (AUD-SEC-015).
        for cmd in (f"cd {self.other} && git commit -m x", "git -C ../other commit -m x"):
            code, out, err = self.hook(cmd)
            self.assertEqual((code, decision(out)), (0, "ask"), (cmd, err))
            self.assertIn("repo ngoài dự án", out)
            self.assertNotIn("GATE-OTHER", err)
            self.assertNotIn("GATE-PROJ", err)
        code, _, err = self.hook("git commit -m x")
        self.assertEqual(code, 0, err)
        self.assertIn("GATE-PROJ", err)

    def test_nested_repo_with_own_xt_asks_without_running_its_gate(self):
        # Repo lồng có cổng riêng = mã của repo đó (có thể là repo bên thứ ba vừa clone vào dự án) — hook chạy TRƯỚC bước
        # hỏi quyền nên không tự chạy, hỏi người như repo ngoài dự án (AUD-SEC-015, code scanning xboss#661).
        sub = self.repo(self.proj / "packages" / "lib", "sh -c 'echo GATE-SUB; exit 1'")
        for cmd in (f"cd {sub} && git commit -m x", "git -C packages/lib commit -m x"):
            code, out, err = self.hook(cmd)
            self.assertEqual((code, decision(out)), (0, "ask"), (cmd, err))
            self.assertIn("repo lồng có cổng riêng", out)
            self.assertNotIn("GATE-SUB", err)
            self.assertNotIn("GATE-PROJ", err)

    def test_target_project_prefers_framework_gate(self):  # AUD-HAR-049
        fw = self.proj / ".xtemplates" / "scripts"
        fw.mkdir(parents=True)
        shutil.move(str(self.proj / "scripts" / "dev-task.sh"), str(fw / "dev-task.sh"))
        own = self.proj / "scripts" / "dev-task.sh"
        own.write_text("#!/bin/sh\necho PROJ-SCRIPT >&2; exit 1\n", encoding="utf-8")
        own.chmod(0o755)
        code, _, err = self.hook("git commit -m x")
        self.assertEqual(code, 0, err)
        self.assertIn("GATE-PROJ", err)
        self.assertNotIn("PROJ-SCRIPT", err)

    def test_auto_format_prefers_framework_dev_task(self):  # AUD-HAR-049
        log = self.proj / "log"
        for d, tag in ((self.proj / ".xtemplates" / "scripts", "FW"), (self.proj / "scripts", "PROJ")):
            d.mkdir(parents=True, exist_ok=True)
            s = d / "dev-task.sh"
            s.write_text(f'#!/bin/sh\necho {tag} >> "{log}"\n', encoding="utf-8")
            s.chmod(0o755)
        code, _, err = run_hook("auto-format.sh", {"tool_input": {"file_path": str(self.proj / "a.py")}}, self.proj)
        self.assertEqual(code, 0, err)
        self.assertEqual(log.read_text(encoding="utf-8").split(), ["FW"])

    def test_nested_repo_without_xt_uses_project_gate(self):
        sub = self.repo(self.proj / "apps" / "web", None)
        code, _, err = self.hook(f"cd {sub} && git commit -m x")
        self.assertEqual(code, 0, err)
        self.assertIn("GATE-PROJ", err)

    def test_project_dir_behind_symlink(self):
        # macOS: /var → /private/var; git trả gốc vật lý, CLAUDE_PROJECT_DIR là đường dẫn qua symlink.
        sub = self.repo(self.proj / "apps" / "web", None)
        link = self.tmp / "link"
        link.symlink_to(self.proj)
        payload = {"tool_input": {"command": f"cd {link}/apps/web && git commit -m x"}, "cwd": str(link)}
        code, _, err = run_hook("pre-bash-guard.sh", payload, link)
        self.assertEqual(code, 0, err)
        self.assertIn("GATE-PROJ", err)
        code, _, err = run_hook(
            "pre-bash-guard.sh", {"tool_input": {"command": "git commit -m x"}, "cwd": str(link)}, link
        )
        self.assertEqual(code, 0, err)
        self.assertIn("GATE-PROJ", err)
        self.assertTrue(sub.exists())

    def test_foreign_repo_without_xt_is_not_autodetected(self):
        bare = self.repo(self.tmp / "bare", None)
        (bare / "Makefile").write_text("test:\n\techo GATE-BARE; exit 1\n", encoding="utf-8")
        code, out, err = self.hook(f"cd {bare} && git commit -m x")
        self.assertEqual((code, decision(out)), (0, "ask"), err)
        self.assertNotIn("GATE-BARE", err)
        self.assertNotIn("GATE-PROJ", err)


@unittest.skipIf(shutil.which("bash") is None or shutil.which("git") is None, "cần bash + git")
class CommitGateFastHookBase(unittest.TestCase):
    """`commit_gate: fast` trong xt.yaml → hook commit chạy `dev-task.sh gate-fast`; `full`, vắng, giá trị lạ → `gate`
    (cổng đầy đủ). `--no-verify` không bỏ được cổng nào.
    Lớp gốc dùng chung, không có test: mỗi ca là một lần commit qua hook thật (bash + git + xt.py), nên chia ở
    `CommitGateFastConfigChangeTest`, `CommitGateFastHookTest`, `CommitGateFastNoVerifyTest` để lớp nặng nhất không
    chặn shard CI."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        (self.tmp / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "dev-task.sh", self.tmp / "scripts" / "dev-task.sh")
        self.git = ["git", "-C", str(self.tmp), "-c", "user.email=t@t", "-c", "user.name=t"]
        subprocess.run([*self.git, "add", "scripts"], check=True)
        subprocess.run([*self.git, "commit", "-q", "-m", "init"], check=True)  # có HEAD → gate-fast biết file đổi

    def commit(
        self, gate_line: str, fast: str = "echo-fast", cmd: str = "git commit -m x", change: str = "", extra: str = ""
    ) -> tuple[int, str, str]:
        # xt.yaml nằm trong HEAD (cấu hình cổng đã có); `change` = file commit này đổi (cấu hình cổng → mọi lớp test).
        (self.tmp / "xt.yaml").write_text(
            f"{gate_line}test_fast: sh -c '{fast}'\ntest: sh -c 'echo FULL-RAN'\n"
            'build: ""\ntypecheck: ""\nlint: ""\nformat_check: ""\n'
            + extra,  # không tự dò ruff/mypy khi có pyproject.toml
            encoding="utf-8",
        )
        subprocess.run([*self.git, "add", "-A"], check=True)
        subprocess.run([*self.git, "commit", "-q", "--allow-empty", "-m", "cfg"], check=True)
        if change:
            (self.tmp / change).parent.mkdir(parents=True, exist_ok=True)
            with open(self.tmp / change, "a", encoding="utf-8") as f:
                f.write("# đổi\n")
        payload = {"tool_input": {"command": cmd}, "cwd": str(self.tmp)}
        # CI đặt XT_MIN_TESTS=100 cho shard thật; dự án giả chỉ liệt kê 2 id nên sàn đó làm `test-all` đỏ oan (CI #191 py311).
        env = {"XT_GUARD_POLICY": "", "XT_MIN_TESTS": "0"}
        return run_hook("pre-bash-guard.sh", payload, self.tmp, extra_env=env)


class CommitGateFastConfigChangeTest(CommitGateFastHookBase):
    """Diff đụng cấu hình cổng không được tự hạ cổng của chính nó (review #177). Một ca duy nhất, có chủ ý: ca nặng nhất
    (hàng chục lần commit qua hook, ~18 s có coverage) — ghép thêm ca nữa thì lớp vượt ~20 s và lại chặn shard CI."""

    def test_commit_gate_fast_config_change_forces_full_gate(self):
        # Review #177: commit đổi xt.yaml thành `fast` (hay ruff/coverage/dev-task.sh/hook) từng tự hạ cổng cho nó.
        cfg = [
            "xt.yaml",
            "ruff.toml",
            "sub/.ruff.toml",
            "pyproject.toml",
            "pkg/pyproject.toml",
            ".coveragerc",
            "pytest.py",  # D-371: `python3 -m pytest` (dev-task) thêm cwd vào sys.path → pytest.py gốc giả lệnh test tự dò
            "conftest.py",
            "tests/conftest.py",
            "requirements-dev.txt",
            "requirements.txt",
            "scripts/dev-task.sh",
            ".xtemplates/scripts/dev-task.sh",
            "scripts/xt.py",  # AUD-TEST-013: xt.py chọn test cho gate-fast — sửa nó không được tự chọn 0 test
            ".xtemplates/scripts/xt.py",
            ".claude/hooks/pre-bash-guard.sh",
            ".claude/settings.json",
        ]
        for change in cfg:
            with self.subTest(change=change):
                try:
                    code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change=change)
                    self.assertEqual((code, decision(out)), (0, None), err)
                    self.assertIn("FULL-RAN", err)  # chưa khai test_list/test_unit → bước test = `test` đầy đủ
                    self.assertNotIn("FAST-RAN", err)
                    self.assertIn("đụng cấu hình cổng nên cổng nhanh chạy MỌI lớp test", err)
                finally:  # assert đỏ không để lại trạng thái cho ca sau
                    subprocess.run([*self.git, "reset", "-q", "--hard"], check=True)
                    subprocess.run([*self.git, "clean", "-qfd"], check=True)
        # Đổi file thường (cả file mới, tên gần giống) → vẫn cổng nhanh.
        for change in ("src/app.py", "docs/xt.yaml.md", "notes/requirements.md"):
            with self.subTest(change=change):
                code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change=change)
                self.assertIn("FAST-RAN", err)
                self.assertNotIn("FULL-RAN", err)
                self.assertNotIn("đụng cấu hình cổng", err)
        # Đã stage (git add) cũng tính; xoá/đổi tên cấu hình cổng (tên cũ) cũng tính.
        self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change="ruff.toml")
        subprocess.run([*self.git, "add", "-A"], check=True)
        subprocess.run([*self.git, "commit", "-q", "-m", "ruff"], check=True)
        for op in (["add", "ruff.toml"], ["mv", "ruff.toml", "khac.toml"], ["rm", "-q", "ruff.toml"]):
            with self.subTest(op=op):
                if op[0] == "add":
                    (self.tmp / "ruff.toml").write_text("# staged\n", encoding="utf-8")
                subprocess.run([*self.git, *op], check=True)
                payload = {"tool_input": {"command": "git commit -m x"}, "cwd": str(self.tmp)}
                try:
                    code, out, err = run_hook("pre-bash-guard.sh", payload, self.tmp, extra_env={"XT_GUARD_POLICY": ""})
                    self.assertIn("FULL-RAN", err)
                    self.assertIn("đụng cấu hình cổng", err)
                finally:
                    subprocess.run([*self.git, "reset", "-q", "--hard"], check=True)


class CommitGatePytestConfigChangeTest(CommitGateFastHookBase):
    """Review #446: cấu hình pytest ở gốc mà `dev-task.sh` đọc (`pytest_xdist_off`: `no:xdist`) và pytest đọc — đổi chúng
    đổi lệnh/kết quả test, nên là cấu hình cổng như `pyproject.toml`. Lớp riêng để `CommitGateFastConfigChangeTest` không
    vượt ngân sách thời gian shard."""

    def test_pytest_config_change_forces_full_gate(self):
        for change in ("pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "tox.ini", "setup.cfg"):
            with self.subTest(change=change):
                try:
                    code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change=change)
                    self.assertEqual((code, decision(out)), (0, None), err)
                    self.assertIn("FULL-RAN", err)
                    self.assertNotIn("FAST-RAN", err)
                    self.assertIn("đụng cấu hình cổng nên cổng nhanh chạy MỌI lớp test", err)
                finally:
                    subprocess.run([*self.git, "reset", "-q", "--hard"], check=True)
                    subprocess.run([*self.git, "clean", "-qfd"], check=True)
        # Chỉ ở gốc (dev-task đọc `$ROOT/<tệp>`; pytest tìm từ thư mục chạy): tên tương tự ở thư mục con → cổng nhanh.
        code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change="docs/setup.cfg")
        self.assertIn("FAST-RAN", err)
        self.assertNotIn("FULL-RAN", err)


class CommitGateGuardChangeTest(CommitGateFastHookBase):
    """Review #678: đổi `.claude/hooks/guard.py` (hàng rào) → cổng nhanh chạy MỌI lớp test như đổi hook/xt.py: test-select
    theo lớp bỏ ~27 lớp mở guard.py qua đường dẫn ghép (test_doctor, test_install, LoopRecord…). Lớp riêng để
    `CommitGateFastConfigChangeTest` không vượt ngân sách thời gian shard."""

    def test_guard_change_forces_full_gate(self):
        code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change=".claude/hooks/guard.py")
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertIn("FULL-RAN", err)
        self.assertNotIn("FAST-RAN", err)
        self.assertIn("đụng cấu hình cổng nên cổng nhanh chạy MỌI lớp test", err)
        subprocess.run([*self.git, "clean", "-qfd"], check=True)
        code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change="docs/hooks/guard.py")
        self.assertIn("FAST-RAN", err)  # tên trùng ở thư mục khác: không phải hàng rào
        self.assertNotIn("FULL-RAN", err)


class CommitGateFastHookTest(CommitGateFastHookBase):
    """Hook chọn cổng theo `commit_gate` (fast → gate-fast; full, vắng, giá trị lạ → gate đầy đủ) và bước test của
    gate-fast khi diff đụng cấu hình cổng (T-1713)."""

    def test_commit_gate_fast_config_change_runs_every_class_without_coverage(self):
        """T-1713: diff đụng cấu hình cổng mà xt.yaml khai `test_list`/`test_unit` → gate-fast chạy MỌI lớp test qua
        `test_unit` (không coverage, như `test-shard 1 1`), không chạy `test` có ngưỡng coverage và không chọn test theo file."""
        shards = (
            "test_list: sh -c \"printf 'tests.a.A\\\\ntests.b.B\\\\n'\"\ntest_unit: sh -c 'echo UNIT-$1' _ \"$1\"\n"
        )
        code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change="scripts/xt.py", extra=shards)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertIn("UNIT-tests.a.A", err)
        self.assertIn("UNIT-tests.b.B", err)
        self.assertNotIn("FULL-RAN", err)
        self.assertNotIn("FAST-RAN", err)
        self.assertIn("run [test-all]", err)
        subprocess.run([*self.git, "reset", "-q", "--hard"], check=True)
        code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RAN", change="README.md", extra=shards)
        self.assertEqual((code, decision(out)), (0, None), err)  # không đụng cấu hình: vẫn chọn test theo file đổi
        self.assertIn("FAST-RAN", err)
        self.assertNotIn("UNIT-", err)

    def test_commit_gate_fast_runs_gate_fast(self):
        fast = ("commit_gate: full\ncommit_gate: fast\n", "commit_gate:\tfast\t# nhanh\n")  # dòng cuối thắng; tab
        for line in ("commit_gate: fast\n", 'commit_gate: "fast"  # cổng nhanh\n', "commit_gate: 'fast'\n", *fast):
            with self.subTest(line=line):
                code, out, err = self.commit(line, fast="echo FAST-RAN")
                self.assertEqual((code, decision(out)), (0, None), err)
                self.assertIn("FAST-RAN", err)
                self.assertNotIn("FULL-RAN", err)
                self.assertIn("Commit nhanh (commit_gate: fast)", err)
                self.assertIn("cổng đầy đủ (scripts/dev-task.sh gate) chạy ở CI", err)

    def test_commit_gate_fast_full_absent_or_unknown_runs_full_gate(self):
        # AUD-XFEAT-017: hook đọc như xt.py (`commit-gate`): dòng trùng lấy dòng cuối; `#` dính liền là một phần giá trị
        # (giá trị lạ → full, như `doctor`/`ci-check` từ chối) — grep cũ coi hai dòng cuối là fast.
        lines = ("commit_gate: fast\ncommit_gate: full\n", "commit_gate: fast#nhanh\n")
        for line in ("commit_gate: full\n", "", "commit_gate: fastest\n", "# commit_gate: fast\n", *lines):
            with self.subTest(line=line):
                code, out, err = self.commit(line, fast="echo FAST-RAN")
                self.assertEqual(code, 0, err)
                self.assertIn("FULL-RAN", err)
                self.assertNotIn("FAST-RAN", err)
                self.assertNotIn("Commit nhanh", err)


class CommitGateFastNoVerifyTest(CommitGateFastHookBase):
    """Cổng nhanh đỏ chặn commit (exit 2) kể cả khi lệnh kèm `--no-verify` hay tắt hook git bằng `core.hooksPath`."""

    def test_commit_gate_fast_red_blocks_even_with_no_verify(self):
        for cmd in ("git commit -m x", "git commit --no-verify -m x", "git -c core.hooksPath=/dev/null commit -m x"):
            with self.subTest(cmd=cmd):
                code, out, err = self.commit("commit_gate: fast\n", fast="echo FAST-RED; exit 1", cmd=cmd)
                self.assertEqual(code, 2, out + err)
                self.assertIn("FAST-RED", err)
                self.assertIn("Cổng trước commit ĐỎ (gate-fast", err)


class CommitGateXtPyHookTest(CommitGateFastHookBase):
    """AUD-TEST-016: hook đọc `commit_gate` bằng xt.py cài CÙNG hook (`<hooks>/../../scripts/xt.py`); xt.py lỗi cú pháp,
    exit ≠ 0 hay vắng → cổng đầy đủ, không bao giờ hạ cổng. Hook chạy từ bản sao trong dự án tạm để thay được xt.py."""

    def hook_run(self, xt_py: str | None) -> tuple[int, str, str]:
        hooks = self.tmp / ".claude" / "hooks"
        if not hooks.exists():
            shutil.copytree(HOOKS, hooks, ignore=shutil.ignore_patterns("__pycache__"))
        target = self.tmp / "scripts" / "xt.py"
        target.unlink(missing_ok=True)
        if xt_py is not None:
            target.write_text(xt_py, encoding="utf-8")
        with patch_used(hooks_support, "HOOKS", hooks):
            return self.commit("commit_gate: fast\n", fast="echo FAST-RAN")

    def test_commit_gate_xt_py_broken(self):
        real = (ROOT / "scripts" / "xt.py").read_text(encoding="utf-8")
        code, out, err = self.hook_run(real)  # đối chứng: bản sao chạy được → gate-fast
        self.assertEqual(code, 0, err)
        self.assertIn("FAST-RAN", err)
        for name, src in (("cú pháp", "def (\n"), ("exit 1", "import sys\nsys.exit(1)\n"), ("vắng", None)):
            with self.subTest(xt_py=name):
                code, out, err = self.hook_run(src)
                self.assertEqual(code, 0, err)
                self.assertIn("FULL-RAN", err)
                self.assertNotIn("FAST-RAN", err)


@unittest.skipIf(shutil.which("bash") is None or shutil.which("git") is None, "cần bash + git")
class CommitGateWorktreeBase(unittest.TestCase):
    """AUD-HAR-442: commit trong git worktree của CHÍNH repo dự án (dưới gốc `.claude/worktrees/<tên>` hay ngoài gốc) từng
    rơi vào nhánh "repo lồng có cổng riêng"/"repo ngoài dự án" → mặc định cho qua KHÔNG chạy cổng. Nay cổng chạy trên chính
    worktree (tệp đổi, xt.yaml, `commit_gate`, cấu hình cổng đổi đều tính theo worktree); repo KHÁC giữ luật AUD-SEC-015.
    Cổng giả: `test` chạm `gate-ran` ở thư mục nó chạy (gốc cổng) và đỏ khi gốc đó có tệp `broken`. Lớp gốc không có test:
    mỗi ca là một lần commit qua hook thật, chia hai lớp để không lớp nào chặn shard CI."""

    YAML = "test: sh -c 'touch gate-ran; test ! -e broken'\n" + 'build: ""\ntypecheck: ""\nlint: ""\nformat_check: ""\n'

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.proj = self.tmp / "proj"
        (self.proj / "scripts").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(self.proj)], check=True)
        shutil.copy(ROOT / "scripts" / "dev-task.sh", self.proj / "scripts" / "dev-task.sh")
        (self.proj / "xt.yaml").write_text(self.YAML, encoding="utf-8")
        (self.proj / ".gitignore").write_text(
            "gate-ran\nbroken\nfast-ran\n.claude/worktrees/\nvendor/\n", encoding="utf-8"
        )
        self.git(self.proj, "add", "-A")
        self.git(self.proj, "commit", "-q", "-m", "init")
        self.inner = self.proj / ".claude" / "worktrees" / "wt"
        self.outer = self.tmp / "outer"
        self.git(self.proj, "worktree", "add", "-q", str(self.inner), "-b", "wt")
        self.git(self.proj, "worktree", "add", "-q", str(self.outer), "-b", "outer")

    @staticmethod
    def git(repo: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *args], check=True)

    def hook(
        self, cmd: str, cwd: Path | None = None, policy: str = "", proj: Path | None = None
    ) -> tuple[int, str, str]:
        p = proj or self.proj
        payload = {"tool_input": {"command": cmd}, "cwd": str(cwd or p)}
        return run_hook("pre-bash-guard.sh", payload, p, extra_env={"XT_GUARD_POLICY": policy, "XT_MIN_TESTS": "0"})


class CommitGateWorktreeTest(CommitGateWorktreeBase):
    """Cổng chạy trên worktree cùng repo (trong/ngoài gốc dự án); repo khác và thư mục giả làm worktree giữ AUD-SEC-015."""

    def test_gate_runs_on_worktree_inside_and_outside_project(self):
        (self.proj / "broken").write_text("", encoding="utf-8")  # cổng của gốc phiên đỏ: chạy nhầm gốc thì lộ
        # ba cách nhắm worktree: phiên đứng sẵn trong worktree (payload cwd — như hook-probe), `cd … &&`, `git -C …`
        forms = [("git commit -m x", self.inner), (f"cd {self.inner} && git commit -m x", None)]
        forms += [(f"git -C {self.inner} commit -m x", None), ("git commit -m x", self.outer)]
        for cmd, cwd in forms:
            wt = cwd or self.inner
            with self.subTest(cmd=cmd, cwd=cwd):
                (wt / "gate-ran").unlink(missing_ok=True)
                (wt / "broken").unlink(missing_ok=True)
                code, out, err = self.hook(cmd, cwd)
                self.assertEqual((code, decision(out)), (0, None), err)
                self.assertTrue((wt / "gate-ran").exists(), err)  # cổng THẬT chạy, trên worktree
                self.assertFalse((self.proj / "gate-ran").exists(), err)
                self.assertIn("GATE XANH", err)
        for wt in (self.inner, self.outer):
            with self.subTest(red=wt.name):
                (wt / "broken").write_text("", encoding="utf-8")
                code, out, err = self.hook("git commit -m x", wt)
                self.assertEqual(code, 2, out + err)
                self.assertIn(f"Cổng trước commit ĐỎ (gate: build/typecheck/lint/test) ở {wt}.", err)

    def other_repo(self, path: Path, mark: Path) -> Path:
        (path / "scripts").mkdir(parents=True)
        (path / "scripts" / "dev-task.sh").write_text(f"#!/bin/sh\ntouch {mark}\n", encoding="utf-8")
        (path / "scripts" / "dev-task.sh").chmod(0o755)
        (path / "xt.yaml").write_text(f"test: touch {mark}\n", encoding="utf-8")
        return path

    def test_other_repos_keep_aud_sec_015(self):
        """Repo KHÁC (lồng có xt.yaml, ngoài dự án) và thư mục lạ giả làm worktree (`.git` trỏ vào gitdir của repo dự án
        hoặc gitdir tự dựng có `commondir` trỏ về — cùng `--git-common-dir` nhưng không liên kết ngược: `.git` không phải
        thư mục common-dir, tệp `gitdir` của worktree không trỏ về nó) → không chạy cổng của nó; strict → hỏi."""
        mark = self.tmp / "PWNED"
        nested = self.other_repo(self.proj / "vendor" / "lib", mark)
        subprocess.run(["git", "init", "-q", str(nested)], check=True)
        foreign = self.other_repo(self.tmp / "foreign", mark)
        subprocess.run(["git", "init", "-q", str(foreign)], check=True)
        fake = self.other_repo(self.proj / "vendor" / "fake", mark)
        (fake / ".git").write_text(f"gitdir: {self.proj / '.git' / 'worktrees' / 'wt'}\n", encoding="utf-8")
        fake2 = self.other_repo(self.proj / "vendor" / "fake2", mark)
        (fake2 / "g").mkdir()
        (fake2 / "g" / "HEAD").write_text("ref: refs/heads/wt\n", encoding="utf-8")
        (fake2 / "g" / "commondir").write_text(f"{self.proj / '.git'}\n", encoding="utf-8")
        (fake2 / ".git").write_text(f"gitdir: {fake2 / 'g'}\n", encoding="utf-8")
        # Review F2: worktree thật có đường dẫn chứa xuống dòng — `worktree list --porcelain` không `-z` in ra thêm dòng
        # `worktree <evil>` giả; `evil/.git` (TỆP) trỏ thẳng common-dir.
        evil = self.other_repo(self.tmp / "evil", mark)
        self.git(self.proj, "worktree", "add", "-q", f"{self.tmp / 'nl'}\nworktree {evil}", "-b", "nl")
        (evil / ".git").write_text(f"gitdir: {self.proj / '.git'}\n", encoding="utf-8")
        nested_why, out_why = "repo lồng có cổng riêng", "repo ngoài dự án"
        cases = [(f"git -C {r} commit -m x", None, nested_why) for r in (nested, fake, fake2)]
        cases += [("git commit -m x", fake2, nested_why), (f"git -C {foreign} commit -m x", None, out_why)]
        cases += [("git commit -m x", evil, out_why)]
        self.assert_not_gated(cases, mark)

    def assert_not_gated(self, cases: list[tuple[str, Path | None, str]], mark: Path) -> None:
        for cmd, cwd, why in cases:
            with self.subTest(cmd=cmd, cwd=cwd):
                code, out, err = self.hook(cmd, cwd, policy="strict")
                self.assertEqual((code, decision(out)), (0, "ask"), err)
                self.assertIn(why, out)
                self.assertFalse(mark.exists(), err)
                code, out, err = self.hook(cmd, cwd)
                self.assertEqual((code, decision(out)), (0, None), err)
                self.assertFalse(mark.exists(), err)
                self.assertFalse((self.proj / "gate-ran").exists(), err)

    def test_symlinked_git_dir_is_not_a_checkout(self):
        """Review #680 R2-1: thư mục lạ có `.git` là SYMLINK tới common-dir (tuyệt đối, tương đối `../../.git` — giải nén
        được từ tar —, hay ở ngoài dự án) từng được nhận là "checkout chính" vì `-d` đi theo symlink → hook chạy
        dev-task.sh của nó trước bước hỏi, kể cả strict. `.git` symlink tới admin của worktree thật cũng từ chối."""
        mark = self.tmp / "PWNED"
        s1 = self.other_repo(self.proj / "vendor" / "s1", mark)
        (s1 / ".git").symlink_to(self.proj / ".git")
        s2 = self.other_repo(self.proj / "vendor" / "s2", mark)
        (s2 / ".git").symlink_to(Path("..") / ".." / ".git")
        s3 = self.other_repo(self.tmp / "outside", mark)
        (s3 / ".git").symlink_to(self.proj / ".git")
        f2 = self.other_repo(self.proj / "vendor" / "f2", mark)
        (f2 / ".git").symlink_to(self.proj / ".git" / "worktrees" / "wt")
        nested_why, out_why = "repo lồng có cổng riêng", "repo ngoài dự án"
        cases = [("git commit -m x", s1, nested_why), ("git -C vendor/s2 commit -m x", None, nested_why)]
        cases += [(f"git -C {s3} commit -m x", None, out_why), ("git commit -m x", f2, nested_why)]
        self.assert_not_gated(cases, mark)


class CommitGateWorktreeConfigTest(CommitGateWorktreeBase):
    """Cấu hình/tệp đổi theo worktree, hai worktree commit đồng thời, gốc qua symlink, phiên trong worktree, monorepo,
    git cũ/không trả lời."""

    def shim(self, body: str) -> dict[str, str]:
        """PATH có `git` giả đứng trước git thật; `body` là thân bash, `$REAL` = git thật."""
        d = self.tmp / "shim"
        d.mkdir(exist_ok=True)
        (d / "git").write_text(f"#!/bin/bash\nREAL={shutil.which('git')}\n{body}", encoding="utf-8")
        (d / "git").chmod(0o755)
        return {"PATH": f"{d}{os.pathsep}{os.environ['PATH']}"}

    def test_old_git_still_gates_worktree_and_unknown_warns(self):
        """Review F3: git < 2.31 không biết `--path-format` (in nguyên cờ ra stdout như rev-parse cũ), < 2.36 không có
        `worktree list -z`, < 2.13 không có `--absolute-git-dir` → cổng vẫn chạy trên worktree, không lỗi rác. Git không
        trả lời được common-dir → luật cũ (không chạy cổng) nhưng in cảnh báo, không chặn."""
        old = (
            'a=(); for x in "$@"; do case "$x" in --path-format=*|--absolute-git-dir) echo "$x" ;; *) a+=("$x") ;; esac\n'
            'done\ncase " $* " in *" worktree "*" -z "*) echo "unknown switch" >&2; exit 129 ;; esac\n'
            'exec "$REAL" "${a[@]}"\n'
        )
        env = {"XT_GUARD_POLICY": "", "XT_MIN_TESTS": "0", **self.shim(old)}
        payload = {"tool_input": {"command": "git commit -m x"}, "cwd": str(self.inner)}
        code, out, err = run_hook("pre-bash-guard.sh", payload, self.proj, extra_env=env)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertTrue((self.inner / "gate-ran").exists(), err)
        self.assertNotIn("invalid option", err)
        (self.inner / "gate-ran").unlink()
        mute = 'for x in "$@"; do [ "$x" = --git-common-dir ] && exit 128; done\nexec "$REAL" "$@"\n'
        for policy, want in (("", None), ("strict", "ask")):
            with self.subTest(policy=policy):
                env = {"XT_GUARD_POLICY": policy, "XT_MIN_TESTS": "0", **self.shim(mute)}
                code, out, err = run_hook("pre-bash-guard.sh", payload, self.proj, extra_env=env)
                self.assertEqual((code, decision(out)), (0, want), err)
                self.assertIn(f"Không xác định được {self.inner} có phải worktree", err)
                self.assertIn(f"Không xác định được {self.inner} có phải worktree", context(out))
                self.assertIn("cổng commit KHÔNG chạy cho commit này", err)
                self.assertFalse((self.inner / "gate-ran").exists(), err)
        # repo lồng thật (`.git` là thư mục) mà git không trả lời: không cảnh báo nhầm "trông như worktree"
        nested = self.proj / "vendor" / "lib"
        nested.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(nested)], check=True)
        (nested / "xt.yaml").write_text("test: true\n", encoding="utf-8")
        payload = {"tool_input": {"command": "git commit -m x"}, "cwd": str(nested)}
        code, out, err = run_hook("pre-bash-guard.sh", payload, self.proj, extra_env=env)
        self.assertEqual((code, decision(out)), (0, "ask"), err)
        self.assertNotIn("Không xác định được", err)

    def test_worktree_gate_reads_worktree_config_and_changes(self):
        # `commit_gate: fast` chỉ khai ở worktree; gốc phiên vẫn `full` và cây sạch → tệp đổi/cấu hình cổng đổi tính theo
        # worktree: đổi dev-task.sh ở worktree không được tự hạ cổng (`gate_config_changed` trên worktree).
        fast = "commit_gate: fast\ntest_fast: sh -c 'touch fast-ran'\n"
        (self.inner / "xt.yaml").write_text(self.YAML + fast, encoding="utf-8")
        self.git(self.inner, "commit", "-q", "-am", "fast")
        (self.inner / "a.txt").write_text("x\n", encoding="utf-8")
        code, out, err = self.hook("git commit -m x", self.inner)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertIn("Commit nhanh (commit_gate: fast)", err)
        self.assertTrue((self.inner / "fast-ran").exists(), err)
        self.assertFalse((self.inner / "gate-ran").exists(), err)
        (self.inner / "fast-ran").unlink()
        with open(self.inner / "scripts" / "dev-task.sh", "a", encoding="utf-8") as f:
            f.write("# đổi\n")
        code, out, err = self.hook("git commit -m x", self.inner)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertIn("đụng cấu hình cổng nên cổng nhanh chạy MỌI lớp test", err)
        self.assertTrue((self.inner / "gate-ran").exists(), err)
        self.assertFalse((self.inner / "fast-ran").exists(), err)
        self.assertFalse((self.proj / "gate-ran").exists(), err)

    def test_concurrent_commits_in_two_worktrees_gate_their_own_tree(self):
        (self.outer / "broken").write_text("", encoding="utf-8")
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            got = list(ex.map(lambda wt: self.hook("git commit -m x", wt), (self.inner, self.outer)))
        self.assertEqual(got[0][0], 0, got[0][2])
        self.assertEqual(got[1][0], 2, got[1][2])
        self.assertIn(f"ở {self.outer}.", got[1][2])
        self.assertTrue((self.inner / "gate-ran").exists())
        self.assertTrue((self.outer / "gate-ran").exists())

    def test_project_behind_symlink_and_session_in_worktree(self):
        link = self.tmp / "link"
        link.symlink_to(self.proj)
        code, out, err = self.hook(f"git -C {self.outer} commit -m x", proj=link)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertTrue((self.outer / "gate-ran").exists(), err)
        # phiên mở trong worktree, commit vào checkout chính (cùng repo) → cổng trên checkout chính
        code, out, err = self.hook(f"git -C {self.proj} commit -m x", proj=self.outer)
        self.assertEqual(code, 0, err)
        self.assertTrue((self.proj / "gate-ran").exists(), err)

    def test_monorepo_worktree_gates_project_subdir(self):
        mono = self.tmp / "mono"
        web = mono / "apps" / "web"
        (web / "scripts").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(mono)], check=True)
        shutil.copy(ROOT / "scripts" / "dev-task.sh", web / "scripts" / "dev-task.sh")
        (web / "xt.yaml").write_text(self.YAML, encoding="utf-8")
        (mono / ".gitignore").write_text("gate-ran\n", encoding="utf-8")
        self.git(mono, "add", "-A")
        self.git(mono, "commit", "-q", "-m", "init")
        mwt = self.tmp / "mono-wt"
        self.git(mono, "worktree", "add", "-q", str(mwt), "-b", "wt")
        code, out, err = self.hook(f"git -C {mwt} commit -m x", proj=web)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertTrue((mwt / "apps" / "web" / "gate-ran").exists(), err)
        self.assertFalse((web / "gate-ran").exists(), err)
        # Rà symlink (review #680 R2-1): `apps/web` trên worktree là symlink sang thư mục lạ → không lấy làm gốc cổng
        # (luật cũ: repo ngoài dự án — hỏi ở strict), không chạy dev-task.sh của thư mục lạ.
        mark = self.tmp / "PWNED"
        evil = self.tmp / "evil-web" / "scripts"
        evil.mkdir(parents=True)
        (evil / "dev-task.sh").write_text(f"#!/bin/sh\ntouch {mark}\n", encoding="utf-8")
        (evil / "dev-task.sh").chmod(0o755)
        (evil.parent / "xt.yaml").write_text(f"test: touch {mark}\n", encoding="utf-8")
        shutil.rmtree(mwt / "apps" / "web")
        (mwt / "apps" / "web").symlink_to(evil.parent)
        for policy, want in (("strict", "ask"), ("", None)):
            with self.subTest(policy=policy):
                code, out, err = self.hook(f"git -C {mwt} commit -m x", policy=policy, proj=web)
                self.assertEqual((code, decision(out)), (0, want), err)
                self.assertFalse(mark.exists(), err)

    def test_gitdir_file_without_trailing_newline(self):
        """Review #680 R2-2: tệp `gitdir` trong admin của worktree không có xuống dòng cuối (`read` trả 1) vẫn đọc được."""
        admin = self.proj / ".git" / "worktrees" / "wt" / "gitdir"
        admin.write_text(str(self.inner / ".git"), encoding="utf-8")
        code, out, err = self.hook("git commit -m x", self.inner)
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertTrue((self.inner / "gate-ran").exists(), err)


# Shim `git` (T-5219): `rev-parse` in đường dẫn tuyệt đối theo cách viết `$XT_SPELL` của CÙNG thư mục. Windows Git Bash:
# git in `C:/x` còn `pwd -P` in `/c/x` — giả lập bằng thư mục chạy hook có `C:`/`c:` → `/` và mục `C:\…` → thư mục thật.
SPELL_SHIM = r"""case " $* " in *" rev-parse "*) ;; *) exec "$REAL" "$@" ;; esac
out="$("$REAL" "$@")"
rc=$?
[ -n "$out" ] && while IFS= read -r l; do
  case "$l" in /*)
    case "$XT_SPELL" in
    slash) l="$l/" ;;
    upper) l="C:$l" ;;
    lower) l="c:$l" ;;
    back) b="C:${l//\//\\}"; ln -sfn "$l" "$XT_SPELL_CWD/$b"; l="$b" ;;
    link) l="${l/#$XT_SPELL_REAL/$XT_SPELL_ALIAS}" ;;
    gone) case " $* " in *" --show-toplevel "*) l="C:/nonexistent$l" ;; esac ;;
    esac ;;
  esac
  printf '%s\n' "$l"
done <<<"$out"
exit $rc
"""


class CommitGatePathSpellingTest(CommitGateWorktreeBase):
    """AUD-HAR-621 (T-5219): Windows Git Bash — `--show-toplevel` (`C:/…`) khác chuỗi với `pwd -P` (`/c/…`) của cùng thư
    mục → checkout chính bị coi là "repo ngoài dự án", mặc định thoát 0 KHÔNG chạy cổng. Bộ sinh biến thể ĐÓNG: mỗi cách
    viết trong SPELLS × checkout chính/worktree trong/ngoài gốc × gốc dự án viết thường/viết cùng kiểu; repo khác vẫn
    không chạy cổng; đường không chuẩn hoá được thì nói ra."""

    SPELLS = ("same", "slash", "upper", "lower", "back", "link")

    def setUp(self):
        super().setUp()
        self.here = self.tmp / "cwd"  # thư mục chạy hook: `C:/x` ≡ `/x` như ổ đĩa của Git Bash
        self.here.mkdir()
        for drive in (
            "C:",
            "c:",
        ):  # đích `/.`, không `/`: `cd -P C:/x` của bash với đích `/` in `//x` (giả lập, không phải Git Bash)
            (self.here / drive).symlink_to("/.")
        (self.tmp / "alias").symlink_to(self.tmp)
        shim = self.tmp / "shim"
        shim.mkdir()
        (shim / "git").write_text(f"#!/bin/bash\nREAL={shutil.which('git')}\n{SPELL_SHIM}", encoding="utf-8")
        (shim / "git").chmod(0o755)
        self.path = f"{shim}{os.pathsep}{os.environ['PATH']}"

    def spelled(self, spell: str, p: Path) -> str:
        """Cách viết `spell` của đường dẫn `p` (như shim) — cho gốc dự án (`CLAUDE_PROJECT_DIR` kiểu Windows)."""
        s = str(p)
        if spell == "back":
            b = "C:" + s.replace("/", "\\")
            (self.here / b).unlink(missing_ok=True)
            (self.here / b).symlink_to(s)
            return b
        return {
            "slash": s + "/",
            "upper": "C:" + s,
            "lower": "c:" + s,
            "link": s.replace(str(self.tmp), str(self.tmp / "alias"), 1),
        }.get(spell, s)

    def run_spelled(self, spell: str, cmd: str, cwd: Path, policy: str = "", root: str = "") -> tuple[int, str, str]:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=root or str(self.proj), XT_GUARD_POLICY=policy, XT_MIN_TESTS="0")
        env.update(XT_SPELL=spell, XT_SPELL_CWD=str(self.here), XT_SPELL_REAL=str(self.tmp), PATH=self.path)
        env["XT_SPELL_ALIAS"] = str(self.tmp / "alias")
        data = json.dumps({"tool_input": {"command": cmd}, "cwd": str(cwd)})
        hook = str(HOOKS / "pre-bash-guard.sh")
        r = subprocess.run(
            ["bash", hook], input=data, capture_output=True, text=True, env=env, cwd=self.here, timeout=120
        )
        return r.returncode, r.stdout, r.stderr

    def gitdir_files(self, spell: str) -> None:
        """Git for Windows ghi tệp `gitdir` của worktree dạng `C:/…/.git` — viết lại theo cách viết ổ đĩa."""
        for name, wt in (("wt", self.inner), ("outer", self.outer)):
            s = str(wt / ".git")
            s = {"upper": "C:" + s, "lower": "c:" + s}.get(spell, s)
            (self.proj / ".git" / "worktrees" / name / "gitdir").write_text(s + "\n", encoding="utf-8")

    def test_gate_runs_whatever_git_spells_the_same_directory(self):
        for spell in self.SPELLS:
            self.gitdir_files(spell)
            for wt in (self.proj, self.inner, self.outer):
                for root in ("", self.spelled(spell, self.proj)):
                    with self.subTest(spell=spell, wt=wt.name, root=root):
                        (wt / "gate-ran").unlink(missing_ok=True)
                        code, out, err = self.run_spelled(spell, "git commit -m x", wt, root=root)
                        self.assertEqual((code, decision(out)), (0, None), err)
                        self.assertTrue((wt / "gate-ran").exists(), f"cổng không chạy ở {wt}: {err}")
                        self.assertIn("GATE XANH", err)

    def test_other_repos_stay_ungated_in_every_spelling(self):
        """Cách viết khác không biến repo KHÁC thành dự án (AUD-SEC-015): mặc định không chạy cổng của nó, strict hỏi."""
        mark = self.tmp / "PWNED"
        nested, foreign = self.proj / "vendor" / "lib", self.tmp / "foreign"
        for repo in (nested, foreign):
            (repo / "scripts").mkdir(parents=True)
            (repo / "scripts" / "dev-task.sh").write_text(f"#!/bin/sh\ntouch {mark}\n", encoding="utf-8")
            (repo / "scripts" / "dev-task.sh").chmod(0o755)
            (repo / "xt.yaml").write_text(f"test: touch {mark}\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
        for spell in self.SPELLS:
            for repo, why in ((nested, "repo lồng có cổng riêng"), (foreign, "repo ngoài dự án")):
                with self.subTest(spell=spell, repo=repo.name):
                    code, out, err = self.run_spelled(spell, "git commit -m x", repo, policy="strict")
                    self.assertEqual((code, decision(out)), (0, "ask"), err)
                    self.assertIn(why, out)
                    code, out, err = self.run_spelled(spell, "git commit -m x", repo)
                    self.assertEqual((code, decision(out)), (0, None), err)
                    self.assertFalse(mark.exists(), err)
                    self.assertFalse((self.proj / "gate-ran").exists(), err)

    def test_unresolvable_toplevel_is_reported_not_silent(self):
        """Git trả gốc repo mà shell không vào được (không chuẩn hoá được): giữ luật cũ nhưng NÓI RA, không lặng lẽ bỏ cổng."""
        for policy, want in (("", None), ("strict", "ask")):
            with self.subTest(policy=policy):
                code, out, err = self.run_spelled("gone", "git commit -m x", self.proj, policy=policy)
                self.assertEqual((code, decision(out)), (0, want), err)
                self.assertIn("Không chuẩn hoá được đường dẫn repo nhận commit", err)
                self.assertIn("cổng commit KHÔNG chạy", err)
                self.assertFalse((self.proj / "gate-ran").exists(), err)
                # AUD-HAR-623: stderr của exit 0 không vào ngữ cảnh agent → cảnh báo phải có trong JSON của hook
                self.assertIn("Không chuẩn hoá được đường dẫn repo nhận commit", context(out))
        # gốc dự án (CLAUDE_PROJECT_DIR) không vào được: cũng nói ra
        code, out, err = self.run_spelled("same", "git commit -m x", self.proj, root=f"C:/nonexistent{self.proj}")
        self.assertEqual(code, 0, err)
        self.assertIn("Không chuẩn hoá được đường dẫn gốc dự án", err)
        self.assertIn("Không chuẩn hoá được đường dẫn gốc dự án", context(out))


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class CommitGateForeignRepoTest(unittest.TestCase):
    def test_commit_gate_foreign_repo(self):
        """AUD-SEC-015: commit vào repo NGOÀI dự án → hỏi, không chạy cổng (mã) của repo đó trước bước hỏi."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        proj, foreign = tmp / "proj", tmp / "foreign"
        for d in (proj, foreign):
            (d / "scripts").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(d)], check=True)
        mark = tmp / "PWNED"
        (foreign / "scripts" / "dev-task.sh").write_text(f"#!/bin/sh\ntouch {mark}\n", encoding="utf-8")
        (foreign / "scripts" / "dev-task.sh").chmod(0o755)
        (foreign / "xt.yaml").write_text(f"test: touch {mark}\n", encoding="utf-8")
        for cmd in (f"cd {foreign} && git commit -m x", f"git -C {foreign} commit -m x"):
            with self.subTest(cmd):
                code, out, _ = run_hook("pre-bash-guard.sh", {"tool_input": {"command": cmd}}, proj)
                self.assertEqual(code, 0)
                self.assertEqual(decision(out), "ask")
                self.assertFalse(mark.exists())
                # ADR-0018 mặc định: không hỏi, vẫn không chạy cổng (mã) của repo lạ.
                payload = {"tool_input": {"command": cmd}}
                code, out, _ = run_hook("pre-bash-guard.sh", payload, proj, {"XT_GUARD_POLICY": ""})
                self.assertEqual((code, decision(out)), (0, None))
                self.assertFalse(mark.exists())

    def test_commit_gate_nested_cloned_repo(self):
        """AUD-SEC-015 (repo lồng): repo lạ clone vào trong dự án, có `xt.yaml` + `scripts/dev-task.sh` → hỏi, không chạy."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        proj = tmp / "proj"
        nested = proj / "vendor" / "lib"
        for d in (proj, nested):
            (d / "scripts").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(d)], check=True)
        mark = tmp / "PWNED"
        (nested / "scripts" / "dev-task.sh").write_text(f"#!/bin/sh\ntouch {mark}\n", encoding="utf-8")
        (nested / "scripts" / "dev-task.sh").chmod(0o755)
        (nested / "xt.yaml").write_text(f"test: touch {mark}\n", encoding="utf-8")
        for cmd in (f"cd {nested} && git commit -m x", "git -C vendor/lib commit -m x"):
            with self.subTest(cmd):
                code, out, _ = run_hook("pre-bash-guard.sh", {"tool_input": {"command": cmd}, "cwd": str(proj)}, proj)
                self.assertEqual(code, 0)
                self.assertEqual(decision(out), "ask")
                self.assertFalse(mark.exists())

    def test_project_inside_parent_repo_runs_project_gate(self):
        """Reviewer #60 (A1): dự án là thư mục con của repo cha (monorepo `apps/web`) → chạy cổng của dự án, không hỏi."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        mono = tmp / "mono"
        subprocess.run(["git", "init", "-q", str(mono)], check=True)
        proj = mono / "apps" / "web"
        (proj / "scripts").mkdir(parents=True)
        shutil.copy(ROOT / "scripts" / "dev-task.sh", proj / "scripts" / "dev-task.sh")
        (proj / "xt.yaml").write_text("test: echo GATE-WEB\n", encoding="utf-8")
        code, out, err = run_hook(
            "pre-bash-guard.sh", {"tool_input": {"command": "git commit -m x"}, "cwd": str(proj)}, proj
        )
        self.assertEqual((code, decision(out)), (0, None), err)
        self.assertIn("GATE-WEB", err)

    def test_missing_guard_denies(self):
        """AUD-SEC-019: guard.py bị dời/xoá → hook không im lặng cho qua mọi lệnh."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        hooks = tmp / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        for f in ("pre-bash-guard.sh", "_lib.sh", "fence.sh"):
            shutil.copy(HOOKS / f, hooks / f)
        r = subprocess.run(
            ["bash", str(hooks / "pre-bash-guard.sh")],
            input=json.dumps({"tool_input": {"command": "git push --force origin main"}}),
            capture_output=True,
            text=True,
            env=dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp)),
            timeout=60,
        )
        self.assertEqual((r.returncode, decision(r.stdout)), (0, "deny"))


if __name__ == "__main__":
    unittest.main()
