"""Ref từ xa và cú pháp shell lắt léo trong `guard.py` (xoá/ghi ref, tách lệnh, thay lệnh, hàm, gán)."""

from __future__ import annotations

import concurrent.futures
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
import unittest.mock as mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/hooks_support.py
from patch_used import patch_used
from hooks_support import ROOT, _guard, decision, run_hook


class GuardRemoteRefTest(unittest.TestCase):
    """AUD-SEC-119 (T-3563): Gate mẫu tối ưu đọc script/baseline từ `origin/main` — guard chặn mọi lối ghi ref theo dõi
    remote và tạo ref trùng `<remote>/…` (git giải `$GIT_DIR/<tên>`, `refs/tags/`, `refs/heads/` trước `refs/remotes/`);
    `fetch`/`pull`/`branch`/`tag` thường vẫn chạy. Repo tạm có remote `origin` và `fork` (tên lấy từ `git remote`)."""

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        # Cấu hình một lần của môi trường chạy test (`GIT_CONFIG_COUNT/KEY_*/VALUE_*` của máy CI/phiên) không lọt vào
        # ca thử: git (và bộ đọc alias của guard) đọc chúng như của lệnh.
        clean = {k: v for k, v in os.environ.items() if not re.fullmatch(r"GIT_CONFIG(_\w+)?", k)}
        self.enterContext(mock.patch.dict(os.environ, clean, clear=True))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for args in (
            ("init", "-q", "-b", "main"),
            ("remote", "add", "origin", "https://example.invalid/o.git"),
            ("remote", "add", "fork", "https://example.invalid/f.git"),
        ):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def raw(self, cmd: str, root: Path | None = None) -> dict:
        return self.g.bash_decision(cmd, str(root or self.root))

    def assert_forged(self, cmd: str, root: Path | None = None) -> None:
        out = self.raw(cmd, root)
        self.assertEqual(out["decision"], "deny", (cmd, out))  # strict: deny, không hỏi
        self.assertIn("ghi ref theo dõi remote", str(out["reason"]), cmd)
        res = self.g.apply_policy(out)
        self.assertEqual((res["decision"], res["code"]), ("deny", "REMOTE_REF_FORGE"), cmd)

    def assert_allowed(self, cmd: str, root: Path | None = None) -> None:
        out = self.raw(cmd, root)
        self.assertEqual(out["decision"], "", (cmd, out))
        self.assertEqual(self.g.apply_policy(out)["decision"], "", cmd)

    def test_guard_remote_ref_forge_denied(self):
        """Bốn lệnh của AUD-SEC-119 và các lối ghi tương đương (tạo/đổi tên/sao chép, `-d`, ref ngắn, hoa thường)."""
        for cmd in (
            "git update-ref refs/remotes/origin/main HEAD",
            "git tag origin/main HEAD",
            "git branch -f origin/main HEAD",
            "git fetch . HEAD:refs/remotes/origin/main",
            "git update-ref -d refs/remotes/origin/main",
            "git update-ref -m msg --no-deref refs/remotes/upstream/dev HEAD",
            "git update-ref --create-reflog origin/main HEAD",  # ghi `.git/origin/main` — git ưu tiên nhất
            "git update-ref refs/origin/main HEAD",
            "git update-ref refs/heads/origin/main HEAD",
            "git update-ref refs/tags/origin/main HEAD",
            "git update-ref REFS/Remotes/origin/main HEAD",  # hệ file không phân biệt hoa thường (macOS)
            "git update-ref refs/remotes//origin/main HEAD",
            "git update-ref refs/remotes/./origin/main HEAD",
            "git update-ref -- refs/remotes/x/main HEAD",  # remote không biết tên: `refs/remotes/` luôn chặn
            "git symbolic-ref refs/remotes/origin/HEAD refs/heads/evil",
            "git symbolic-ref -d refs/remotes/origin/HEAD",
            "git tag -f -a -m msg origin/main",
            "git tag -mdone origin/main",  # giá trị dính vào cụm cờ, có chữ `d`/`l`/`v`
            "git tag --sort=refname origin/main HEAD",
            "git tag --message msg Origin/main",
            "git branch origin/main",
            "git branch -v origin/main HEAD",  # `-v` không phải chế độ liệt kê khi có tên
            "git branch --track upstream/x origin/main",
            "git branch --format x origin/main",
            "git branch -m feature origin/main",
            "git branch -M origin/main",
            "git branch -C main origin/main",
            "git branch --copy main fork/main",
            "git checkout -b origin/main",
            "git checkout -fb origin/main origin/feature",
            "git checkout -borigin/main",
            "git checkout --orphan=origin/main",
            "git checkout -B refs/remotes/origin/main",
            "git switch -c origin/main",
            "git switch --create origin/main",
            "git switch --force-c origin/main",  # viết tắt tuỳ chọn dài
            "git worktree add -b origin/main ../wt",
            "git worktree add -fB origin/main ../wt HEAD",
            "git stash branch origin/main",
            "git fetch . HEAD:origin/main",  # đích ngắn → refs/heads/origin/main
            "git fetch origin main:refs/remotes/origin/main",  # nguồn ngắn: tag `main` của remote thắng nhánh
            "git fetch origin refs/heads/evil:refs/remotes/origin/main",
            "git fetch origin +refs/heads/main:refs/remotes/fork/main",
            "git fetch ./origin refs/heads/main:refs/remotes/./origin/main",
            "git fetch upstream refs/heads/main:refs/remotes/upstream/main",  # `upstream` chưa cấu hình: là đường dẫn
            "git fetch origin main --refmap=+refs/heads/evil:refs/remotes/origin/main",
            "git fetch --refmap +refs/heads/evil:refs/remotes/origin/main origin main",
            "git fetch --depth 1 . HEAD:refs/remotes/origin/main",
            "git pull . HEAD:refs/remotes/origin/main",
            "git pull -s ours origin refs/heads/x:refs/remotes/origin/main",
            "git push . HEAD:refs/remotes/origin/main",
            "git push . HEAD:origin/main",
            "git push origin HEAD:refs/remotes/origin/main 2>&1",
            # dạng lách: tuỳ chọn toàn cục, wrapper, gán biến, đường dẫn git, shell lồng, nhiều lệnh
            "git -C . update-ref refs/remotes/origin/main HEAD",
            "git -c core.x=1 --no-pager fetch . HEAD:refs/remotes/origin/main",
            "git --git-dir=.git tag origin/main",
            "command git tag origin/main",
            "X=1 git branch -f origin/main HEAD",
            "env -i /usr/bin/git update-ref refs/remotes/origin/main HEAD",
            "sh -c 'git update-ref refs/remotes/origin/main HEAD'",
            "git fetch origin && git update-ref refs/remotes/origin/main HEAD",
        ):
            with self.subTest(cmd):
                self.assert_forged(cmd)

    def test_guard_remote_set_head(self):
        """ADR-0071 §1, D-361: `perf trial` ngoại tuyến đọc nhánh mặc định từ `refs/remotes/origin/HEAD` — `remote set-head
        <r> <nhánh>`/`-d` (cả sau cờ của `remote`, qua alias, đặt alias) bị chặn; `-a` hỏi máy chủ và lệnh `remote` khác
        thì qua."""
        for cmd in (
            "git remote set-head origin opt",
            "git remote set-head origin -d",
            "git remote set-head origin --delete",
            "git remote set-head origin -a -d",
            "git remote set-head fork evil",
            "git remote -v set-head origin opt",
            "git remote set-head",
            "git -c alias.sh=remote sh set-head origin opt",
            "git config alias.sh 'remote set-head origin opt'",
        ):
            with self.subTest(cmd=cmd):
                self.assert_forged(cmd)
        for cmd in (
            "git remote set-head origin -a",
            "git remote set-head origin --auto",
            "git remote",
            "git remote -v",
            "git remote show origin",
        ):
            with self.subTest(cmd=cmd):
                self.assert_allowed(cmd)

    def test_guard_remote_config_change_denied(self):
        """D-366 (review #442 🔴, AUD-SEC-523): `perf trial` lấy gốc vòng từ máy chủ `origin` — đổi URL/pushurl/refspec/
        insteadOf của remote (lệnh `remote`, `git config` mọi phạm vi, xoá/đổi tên section, một lần qua `-c`/
        `GIT_CONFIG_*` đặt cho BẤT KỲ lệnh nào, qua alias) bị chặn ở mọi chính sách; đọc cấu hình, `fetch`, remote khác
        `origin` (thêm/xoá) thì qua."""
        for cmd in (
            "git remote set-url origin /tmp/fake.git",
            "git remote set-url --push origin /tmp/fake.git",
            "git remote set-url fork /tmp/fake.git",
            "git remote add origin /tmp/fake.git",
            "git remote add -f -t main Origin /tmp/fake.git",
            "git remote rename origin old",
            "git remote rename fork origin",
            "git remote remove origin",
            "git remote rm origin",
            "git remote set-branches origin main",
            "git config remote.origin.url /tmp/fake.git",
            "git config --global url./tmp/fake.git.insteadOf /tmp/srv.git",
            "git config url./tmp/f.pushInsteadOf /tmp/srv.git",
            "git config set remote.origin.pushurl /tmp/fake.git",
            "git config --unset remote.origin.fetch",
            "git config unset remote.origin.url",
            "git config --add remote.origin.fetch +refs/heads/*:refs/remotes/origin/*",
            "git config --remove-section remote.origin",
            "git config --remove-sec url./tmp/f",
            "git config remove-section remote.origin",
            "git -c url./tmp/fake.git.insteadOf=/tmp/srv.git fetch",
            "git -c remote.origin.url=/tmp/fake.git ls-remote origin",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url./f.insteadOf GIT_CONFIG_VALUE_0=/s python3 xt.py perf trial start",
            "env GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=remote.origin.url GIT_CONFIG_VALUE_0=/f python3 xt.py perf trial",
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url./f.insteadOf GIT_CONFIG_VALUE_0=/s; python3 xt.py perf trial",
            "GIT_CONFIG_PARAMETERS=\"'remote.origin.url'='/tmp/f'\" python3 xt.py perf trial status",
            "git -c alias.su='remote set-url origin /tmp/f' su",
        ):
            with self.subTest(cmd=cmd):
                self.assert_forged(cmd)
        for cmd in (
            "git fetch origin",
            "git remote -v",
            "git remote get-url origin",
            "git remote add upstream https://example.invalid/u.git",
            "git remote remove fork",
            "git remote prune origin",
            "git config --get remote.origin.url",
            "git config remote.origin.url",
            "git config --get-regexp '^url\\.'",
            "git config --remove-section user",
            "git ls-remote --symref origin HEAD",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=t python3 xt.py perf trial status",
        ):
            with self.subTest(cmd=cmd):
                self.assert_allowed(cmd)

    def test_guard_remote_ref_files_denied(self):
        """D-366 (AUD-SEC-523): ghi thẳng `.git/packed-refs`, `.git/refs/remotes/**` (chuyển hướng, cp/mv/tee/sed -i,
        Edit/Write; cả kho chung của worktree) bị chặn; đọc và ghi ref nhánh cục bộ qua Edit thì không bị luật này chặn."""
        git = self.root / ".git"
        for cmd in (
            "printf x > .git/packed-refs",
            "echo deadbeef > .git/refs/remotes/origin/main",
            "cp /tmp/x .git/refs/remotes/origin/HEAD",
            "sed -i s/a/b/ .git/packed-refs",
            "tee .git/refs/remotes/origin/main < /tmp/x",
            "mv /tmp/x .git/packed-refs",
            f"printf x > {git}/refs/remotes/origin/main",
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.g.apply_policy(self.raw(cmd))["decision"], "deny", cmd)
        for path in (git / "packed-refs", git / "refs" / "remotes" / "origin" / "main", git / "refs" / "remotes"):
            with self.subTest(path=path):
                d, r = self.g.edit_decision(str(path), str(self.root))
                self.assertEqual(self.g.apply_policy({"decision": d, "reason": r})["decision"], "deny", path)
        for cmd in ("cat .git/packed-refs", "git pack-refs --all", "ls .git/refs/remotes/origin"):
            with self.subTest(cmd=cmd):
                self.assert_allowed(cmd)
        d, r = self.g.edit_decision(str(git / "refs" / "heads" / "x"), str(self.root))
        self.assertEqual(self.g.apply_policy({"decision": d, "reason": r})["decision"], "")

    def test_guard_replace_ref_denied(self):
        """`git replace` thay đối tượng mà Gate/`pr debt` đọc (`origin/main`, SHA review) — ghi `refs/replace/` bị chặn
        như ref remote; liệt kê/xoá thay thế thì cho qua (AUD-SEC-158)."""
        for cmd in (
            "git replace " + "a" * 40 + " HEAD",
            "git replace -f origin/main HEAD",
            "git replace --graft origin/main HEAD",
            "git replace --edit HEAD",
            "git replace --convert-graft-file",
            "git update-ref refs/replace/" + "a" * 40 + " HEAD",
            "git -C . replace $(git rev-parse origin/main) HEAD",
        ):
            with self.subTest(cmd=cmd):
                self.assert_forged(cmd)
        for cmd in ("git replace", "git replace -l", "git replace --list 'a*'", "git replace -d " + "a" * 40):
            with self.subTest(cmd=cmd):
                self.assert_allowed(cmd)

    def test_guard_remote_ref_legit_allowed(self):
        """Không chặn oan: fetch/pull thường, refspec đúng dạng cấu hình của remote đã cấu hình, nhánh/tag thường, đọc,
        liệt kê, xoá/đổi tên ref giả đi (sửa sai — Gate đỏ chứ không xanh giả), upstream là ref remote."""
        for cmd in (
            "git fetch",
            "git fetch origin",
            "git fetch origin main",
            "git fetch --all --prune",
            "git fetch --multiple origin fork",
            "git fetch origin refs/heads/main:refs/remotes/origin/main",
            "git fetch origin +refs/heads/*:refs/remotes/origin/*",
            "git fetch fork +refs/heads/dev:refs/remotes/fork/dev",
            "git fetch origin pull/7/head:pr-7",
            "git fetch origin main:",
            "git pull",
            "git pull origin main",
            "git pull --rebase origin main",
            "git branch feature/x",
            "git branch feature/x origin/main",
            "git branch -t feature origin/main",
            "git branch -d foo",
            "git branch -D origin/main",
            "git branch -dr origin/stale",
            "git branch -u origin/main",
            "git branch --set-upstream-to=origin/main feature",
            "git branch --set-upstream-to origin/main",
            "git branch --list 'origin/*'",
            "git branch -r",
            "git branch -a --contains HEAD",
            "git branch --points-at HEAD origin/x",
            "git branch -m origin/x fixed",
            "git branch",
            "git tag candidate-1.2.3",
            "git tag -a v1 -m origin/main",
            "git tag v2 origin/main",
            "git tag -l 'origin/*'",
            "git tag -n3 origin/x",
            "git tag -d origin/main",
            "git tag --contains HEAD",
            "git tag",
            "git update-ref refs/heads/x HEAD",
            "git update-ref -d refs/heads/x",
            "git update-ref refs/heads/feature/x origin/main",
            "git update-ref",
            "git symbolic-ref HEAD",
            "git symbolic-ref --short refs/remotes/origin/HEAD",
            "git symbolic-ref HEAD refs/heads/main",
            "git push origin HEAD:refs/heads/x",
            "git push origin feature/x",
            "git push -u origin feat",  # (`HEAD` ở repo tạm là `main` → luật push nhánh chính, không phải luật này)
            "git push origin refs/remotes/origin/main:refs/heads/backup",
            "git checkout -b feature/x origin/main",
            "git checkout origin/main",
            "git checkout -t origin/feature",
            "git checkout -b",
            "git switch -c fix origin/main",
            "git switch --detach origin/main",
            "git worktree add ../wt origin/main",
            "git worktree add -b feat ../wt origin/main",
            "git worktree list",
            "git stash branch feat",
            "git stash list",
            "git rev-parse origin/main",
            "git show origin/main:scripts/perf-gate.sh",
            "git log origin/main..HEAD",
            "git -C . fetch origin main",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_guard_remote_ref_stdin_unresolved(self):
        """`update-ref --stdin`/`fetch --stdin`: ref đến từ stdin, guard không thấy → strict hỏi, mặc định chặn (unsure)."""
        for cmd in (
            "git update-ref --stdin <<'E'\nupdate refs/remotes/origin/main abc\nE",
            "git update-ref -z --stdin < refs.txt",
            "git fetch --stdin . < specs.txt",
            "git update-ref --std < refs.txt",  # viết tắt tuỳ chọn dài
        ):
            with self.subTest(cmd):
                out = self.raw(cmd)
                self.assertEqual(out["decision"], "ask", cmd)
                res = self.g.apply_policy(out)
                self.assertEqual(
                    (res["decision"], res["code"], res["confidence"]), ("deny", "UNRESOLVED_TARGET", "unsure")
                )

    def test_guard_remote_ref_remote_names(self):
        """Tên remote: `git remote` ở repo của lệnh (`git -C`) ∪ `origin`/`upstream`; đọc lỗi → chỉ tên mặc định."""
        self.assert_forged("git tag fork/main")
        self.assert_allowed("git tag forked/main")
        plain = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()  # không phải repo: chỉ tên mặc định
        self.assert_allowed("git tag fork/main", plain)
        self.assert_forged("git tag upstream/main", plain)
        self.assert_forged(f"git -C {self.root} tag fork/main", plain)
        self.assert_forged(f"cd {self.root} && git checkout -b fork/x", plain)
        self.assert_forged(f"git -C {self.root} fetch fork refs/heads/x:refs/remotes/fork/y", plain)
        self.assert_forged("git fetch fork refs/heads/x:refs/remotes/fork/x", plain)  # `fork` chưa cấu hình ở đây
        self.assertEqual(self.g._configured_remotes(str(self.root)), frozenset({"origin", "fork"}))
        self.assertEqual(self.g._configured_remotes(str(plain)), frozenset())
        with patch_used(self.g.subprocess, "run", side_effect=OSError, user=self.g):
            self.assertEqual(self.g._configured_remotes(str(self.root)), frozenset())
            self.assert_forged("git branch origin/x")
            self.assert_allowed("git branch fork/x")
        with patch_used(self.g.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 5), user=self.g):
            self.assertEqual(self.g._configured_remotes(None), frozenset())

    def test_guard_remote_ref_parse_opts(self):
        """Bộ tách tuỳ chọn: cụm cờ ngắn dừng ở chữ nhận giá trị, `--opt=v`, viết tắt tuỳ chọn dài, `--`, thiếu giá trị."""
        parse = self.g._parse_opts
        self.assertEqual(parse(["-fb", "x", "y"], "b", ()), ({"-f", "-b"}, ["y"], [("-b", "x")]))
        self.assertEqual(parse(["-bx", "-q"], "b", ()), ({"-b", "-q"}, [], [("-b", "x")]))
        self.assertEqual(parse(["--orph=x", "--", "-y"], "", ("--orphan",)), ({"--orph"}, ["-y"], [("--orph", "x")]))
        self.assertEqual(parse(["--orphan"], "", ("--orphan",)), ({"--orphan"}, [], []))
        self.assertEqual(parse(["-b"], "b", ()), ({"-b"}, [], []))
        self.assertEqual(parse(["-", "a"], "", ()), (set(), ["-", "a"], []))
        self.assertTrue(self.g._long_match("--force-c", ("--force-create",)))
        self.assertTrue(self.g._long_match("--f", ("--force-create",)))  # git nhận viết tắt một chữ (AUD-SEC-569)
        self.assertFalse(self.g._long_match("--", ("--force-create",)))
        self.assertFalse(self.g._long_match("-f", ("--force-create",)))

    def test_guard_remote_ref_build_phase_not_relaxed(self):
        """Pha build nới git cục bộ (`checkout`/`stash`, ADR-0040) — không nới tạo ref trùng tên remote."""
        with patch_used(self.g, "build_phase", return_value=True):
            for cmd in ("git checkout -b origin/main", "git stash branch origin/main", "git checkout -f -b origin/x"):
                with self.subTest(cmd):
                    out = self.g.apply_policy(self.g.bash_decision(cmd, str(self.root), str(self.root)))
                    self.assertEqual((out["decision"], out["code"]), ("deny", "REMOTE_REF_FORGE"), cmd)
            out = self.g.apply_policy(self.g.bash_decision("git checkout -f -b feat", str(self.root), str(self.root)))
            self.assertEqual(out["decision"], "", "đối chứng: checkout -f trong dự án vẫn được nới ở pha build")

    def git_config(self, *args: str, root: Path | None = None) -> None:
        subprocess.run(["git", "-C", str(root or self.root), "config", *args], check=True, capture_output=True)

    def assert_unresolved(self, cmd: str) -> None:
        out = self.raw(cmd)
        self.assertEqual(out["decision"], "ask", (cmd, out))  # strict hỏi
        self.assertIn("alias git guard không giải được", str(out["reason"]), cmd)
        res = self.g.apply_policy(out)
        self.assertEqual(
            (res["decision"], res["code"], res["confidence"]), ("deny", "UNRESOLVED_TARGET", "unsure"), cmd
        )

    def test_guard_remote_ref_alias_bypass_denied(self):
        """Lách qua alias (review T-3563 B1, tái hiện bằng git thật): alias một lần (`-c`, `GIT_CONFIG_KEY_<i>`,
        `GIT_CONFIG_PARAMETERS`, `--config-env`, `export` ở lệnh trước), alias bền đọc từ `git config` của repo lệnh tác
        động, alias lồng, alias có đối số, alias `!` → xét lệnh con thật; đặt alias trỏ lệnh ghi ref → chặn lúc đặt."""
        self.git_config("alias.y", "update-ref")
        self.git_config("alias.up", "y")  # alias lồng: up → y → update-ref
        self.git_config("alias.sy", "!sh -c 'git update-ref refs/remotes/origin/main HEAD'")
        self.git_config("alias.gu", "!git update-ref")  # đối số của lệnh nối sau script
        plain = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for cmd in (
            "git -c alias.x=update-ref x refs/remotes/origin/main HEAD",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0=update-ref git x refs/remotes/origin/main HEAD",
            "git y refs/remotes/origin/main HEAD",
            "git -c alias.t=tag t origin/main HEAD",
            "git -c alias.b=branch b -f origin/main HEAD",
            "git config alias.y update-ref",  # đặt alias trỏ `update-ref`: chặn ngay lúc đặt
            "git config --global alias.y update-ref",
            "git config set alias.u update-ref",
            "git config --add alias.s symbolic-ref",
            "git config alias.f 'fetch . HEAD:refs/remotes/origin/main'",
            "git config alias.t 'tag origin/main'",
            "git -calias.x=update-ref x refs/remotes/origin/main HEAD",
            "git -c alias.X=update-ref x refs/remotes/origin/main HEAD",  # tên alias không phân biệt hoa thường
            "git -c alias.x=status -c alias.x=update-ref x refs/remotes/origin/main HEAD",  # sau thắng trước
            "GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=core.x GIT_CONFIG_VALUE_0=1 GIT_CONFIG_KEY_1=alias.x"
            " GIT_CONFIG_VALUE_1=update-ref git x refs/remotes/origin/main HEAD",
            "GIT_CONFIG_PARAMETERS=\"'alias.x'='update-ref'\" git x refs/remotes/origin/main HEAD",
            "V=update-ref git --config-env=alias.x=V x refs/remotes/origin/main HEAD",
            "V=update-ref git --config-env alias.x=V x refs/remotes/origin/main HEAD",
            "export GIT_CONFIG_PARAMETERS=\"'alias.x=update-ref'\"; git x refs/remotes/origin/main HEAD",
            "git -c alias.f='fetch .' f HEAD:refs/remotes/origin/main",
            "git -c alias.a=b -c 'alias.b=update-ref --no-deref' a refs/remotes/origin/main HEAD",
            "git -c 'alias.e=-c core.x=1 update-ref' e refs/remotes/origin/main HEAD",  # tuỳ chọn toàn cục trong alias
            "git up refs/remotes/origin/main HEAD",
            "git sy",
            "git gu refs/remotes/origin/main HEAD",
            "sh -c 'git y refs/remotes/origin/main HEAD'",
            "env GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0=tag git x origin/main",
        ):
            with self.subTest(cmd):
                self.assert_forged(cmd)
        self.assert_forged(f"git -C {self.root} y refs/remotes/origin/main HEAD", plain)  # alias của repo `-C`
        self.assert_forged(f"cd {self.root} && git y refs/remotes/origin/main HEAD", plain)
        self.assert_forged(f"git --git-dir={self.root}/.git y refs/remotes/origin/main HEAD", plain)
        self.assert_allowed("git y refs/remotes/origin/main HEAD", plain)  # repo khác: không có alias `y`

    def test_guard_remote_ref_alias_legit_allowed(self):
        """Alias thường vẫn chạy: lệnh con thật không ghi ref remote; lệnh không phải alias (`git lfs`, `git lg` chưa
        đặt); đặt alias đọc (`symbolic-ref --short HEAD`), alias `tag`/`branch` trần (chỉ xét lúc dùng)."""
        self.git_config("alias.co", "checkout")
        self.git_config("alias.cur", "symbolic-ref --short HEAD")
        self.git_config("alias.hi", "!echo hi")
        self.git_config("alias.t", "tag")
        for cmd in (
            "git -c alias.st=status st",
            "git co main",
            "git co -b feature/x origin/main",
            "git lg",
            "git lfs version",
            "git cur",
            "git hi",
            "git t v1",
            "git -c core.quotepath=off -c alias.l='log --oneline' l -3",
            "git -c alias.b=branch b feature/x origin/main",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0=status git x",
            "GIT_CONFIG_KEY_0=alias.x git x",  # thiếu giá trị: git dừng, không chạy gì
            "git -c alias.x x",
            "git config alias.co checkout",
            "git config alias.lg 'log --oneline --graph'",
            "git config alias.cur 'symbolic-ref --short HEAD'",
            "git config alias.t tag",
            "git config --get alias.y",
            "git config --unset alias.y",
            "git config alias.y",
            "git -c alias.status=update-ref status",  # git bỏ qua alias trùng tên lệnh dựng sẵn
            "git -c alias.Y=update-ref y_x refs/remotes/origin/main HEAD",  # `y_x` không phải tên alias hợp lệ
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_guard_remote_ref_alias_nested_and_loop(self):
        """Alias đọc qua hàm đọc cấu hình (mock): lồng nhiều tầng tới lệnh ghi ref → chặn; vòng hoặc sâu quá
        ALIAS_MAX_DEPTH → UNRESOLVED_TARGET; alias `!` lồng shell được quét như `sh -c`."""
        table = {
            "a": "b --quiet",
            "b": "c",
            "c": "update-ref",
            "l1": "l2",
            "l2": "l1",
            "me": "me --x",
            "sh1": "!sh -c 'git update-ref refs/remotes/origin/main HEAD'",
            "sh2": "s3",
            "s3": "!git tag",
            "ok": "!git status",
            "q": "log 'unclosed",
        }
        table |= {f"d{k}": f"d{k + 1}" for k in range(self.g.ALIAS_MAX_DEPTH + 1)}
        fake = patch_used(self.g, "_git_alias_table", return_value=list(table.items()))
        with fake as reader:
            self.assert_forged("git a refs/remotes/origin/main HEAD")
            self.assert_forged("git sh1")
            self.assert_forged("git sh2 origin/main")
            for cmd in ("git l1", "git me", "git d0"):
                with self.subTest(cmd):
                    self.assert_unresolved(cmd)
            self.assert_allowed("git ok")
            self.assert_allowed("git q")
            self.assert_allowed("git -C sub a refs/heads/x HEAD")
            self.assertIn(str(self.root / "sub"), [c.args[0] for c in reader.call_args_list])

    def test_guard_remote_ref_alias_unresolved(self):
        """Guard không giải được alias → UNRESOLVED_TARGET (strict hỏi, mặc định chặn): đọc cấu hình lỗi/quá hạn/mã lạ,
        giá trị hay tên alias là biến, `--config-env` trỏ biến không gán, biến chọn tệp cấu hình là biến."""
        for side in (OSError, subprocess.TimeoutExpired("git", 5), None):
            run = mock.Mock(side_effect=side) if side else mock.Mock(return_value=mock.Mock(returncode=3, stdout=b""))
            with self.subTest(side), patch_used(self.g.subprocess, "run", run, user=self.g):
                self.assertIsNone(self.g._git_alias_table(str(self.root), [], {}, None))
                self.assert_unresolved("git zz refs/remotes/origin/main HEAD")
        for cmd in (
            "git -c alias.x=$V x",
            'git -c "alias.x=$(echo update-ref)" x',
            "git --config-env=alias.x=NOPE x",
            "GIT_CONFIG_PARAMETERS=$P git x",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=$K GIT_CONFIG_VALUE_0=update-ref git x",
            "GIT_CONFIG_GLOBAL=$F git x",
        ):
            with self.subTest(cmd):
                self.assert_unresolved(cmd)
        # Cấu hình một lần có phần là biến: guard không biết git sẽ thấy gì — kể cả khi khoá rõ đứng sau (chiều chặt).
        self.assert_unresolved("GIT_CONFIG_PARAMETERS=$P git -c alias.x=status x")
        self.assert_unresolved(
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0=status GIT_CONFIG_PARAMETERS=$P git x"
        )
        self.assert_unresolved("GIT_CONFIG_COUNT=$N GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0=status git x")
        self.assert_unresolved("V=$(cat f) git --config-env=alias.x=V x")
        # Giá trị là biến của khoá không đụng bảng alias: git đọc nguyên chữ, không đổi kết quả tra alias.
        self.assert_allowed(
            'GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.extraHeader GIT_CONFIG_VALUE_0="X: $T" git lfs env'
        )
        self.assert_allowed('git -c http.extraHeader="X: $T" lfs env')

    def alias_of(self, name: str, gdir: Path, over: dict | None = None, opts: list | None = None) -> str | None:
        table = self.g._git_alias_table(str(gdir), opts or [], over or {}, None)
        return None if table is None else self.g._alias_value(table, name)

    def test_guard_remote_ref_alias_reader(self):
        """`git config --list -z` thật: có/không có alias, tên so như git (không phân biệt hoa thường cả subsection),
        thư mục chưa tồn tại (`mkdir x && cd x`) → thư mục cha gần nhất, biến chọn tệp cấu hình của lệnh
        (`GIT_CONFIG_GLOBAL`, `GIT_DIR`) và `-c` đi cùng; lệnh dựng sẵn không tra."""
        self.git_config("alias.y", "update-ref")
        self.git_config("alias.P.q", "tag")
        self.assertEqual(self.alias_of("y", self.root), "update-ref")
        self.assertEqual(self.alias_of("Y", self.root), "update-ref")
        self.assertEqual(self.alias_of("p.Q", self.root), "tag")
        self.assertEqual(self.alias_of("nope", self.root), "")
        self.assertEqual(self.alias_of("y", self.root / "new" / "deeper"), "update-ref")
        self.assertEqual(self.alias_of("y", self.root, opts=["-c", "alias.y=status"]), "status")  # -c sau tệp: thắng
        self.assertEqual(self.alias_of("x", self.root, opts=["-c", "alias.x"]), "")  # không giá trị: git dừng
        plain = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        cfg = plain / "cfg"
        cfg.write_text("[alias]\n\tg = tag\n", encoding="utf-8")
        self.assertEqual(self.alias_of("g", plain, {"GIT_CONFIG_GLOBAL": str(cfg)}), "tag")
        self.assertEqual(self.alias_of("y", plain, {"GIT_DIR": str(self.root / ".git")}), "update-ref")
        self.assertEqual(self.alias_of("y", plain, opts=[f"--git-dir={self.root / '.git'}"]), "update-ref")
        self.assert_forged(f"GIT_CONFIG_GLOBAL={cfg} git g origin/main")
        self.assert_allowed(f"mkdir -p {plain}/n && cd {plain}/n && git lfs version", plain)
        self.assertTrue(set(self.g.REMOTE_REF_NAMES) <= self.g.GIT_BUILTINS)
        with patch_used(self.g, "_git_alias_table", return_value=[]) as reader:
            self.assert_allowed("git status && git log -1 && git -c core.x=1 --no-pager show")
            reader.assert_not_called()
            self.assert_allowed("git -c alias.x=tag x v1")
            reader.assert_called_once()

    def test_guard_remote_ref_alias_dotted_names(self):
        """Review #306 B: tên alias có dấu chấm/gạch dưới/chữ số đầu (`alias.a.b`, `alias.y_x.z`, `alias.1.x`) và
        subsection khác hoa thường (`alias.A.B` gọi bằng `a.b`) — git so cả tên bằng strcasecmp; mọi kênh."""
        self.git_config("alias.P.q", "update-ref")
        for cmd in (
            "git -c alias.a.b=update-ref a.b refs/remotes/origin/main HEAD",
            "git -c alias.y_x.z=update-ref y_x.z refs/remotes/origin/main HEAD",
            "git -c alias.A.B=update-ref a.b refs/remotes/origin/main HEAD",
            "git -c alias.A.B=update-ref A.B refs/remotes/origin/main HEAD",
            "git -c alias.1.x=tag 1.x origin/main",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.a.b GIT_CONFIG_VALUE_0=update-ref git a.b refs/remotes/origin/main HEAD",
            "GIT_CONFIG_PARAMETERS=\"'alias.a.b'='tag'\" git a.b origin/main",
            "V=update-ref git --config-env=alias.a.b=V a.b refs/remotes/origin/main HEAD",
            "git P.q refs/remotes/origin/main HEAD",  # alias bền có subsection, đọc qua git thật
            "git p.Q refs/remotes/origin/main HEAD",
        ):
            with self.subTest(cmd):
                self.assert_forged(cmd)
        # Đối chứng với git thật: tên có chấm/subsection khác hoa thường đúng là alias git chạy.
        env = dict(os.environ, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="alias.A.B", GIT_CONFIG_VALUE_0="tag")
        self.make_commit()
        subprocess.run(["git", "-C", str(self.root), "a.b", "probe-b"], env=env, check=True, capture_output=True)
        self.assertIn("probe-b", self.tags())

    def tags(self) -> list:
        out = subprocess.run(["git", "-C", str(self.root), "tag"], capture_output=True, text=True, check=True)
        return out.stdout.split()

    def test_guard_remote_ref_alias_config_count(self):
        """Review #306 C: git chỉ đọc `GIT_CONFIG_KEY_<i>` với i < `GIT_CONFIG_COUNT`, bỏ hết khi thiếu COUNT — mục bị
        bỏ qua không được che alias bền `t=tag`. COUNT ở môi trường của phiên (không ở lệnh) git vẫn đọc."""
        self.git_config("alias.t", "tag")
        for cmd in (
            "GIT_CONFIG_COUNT=0 GIT_CONFIG_KEY_0=alias.t GIT_CONFIG_VALUE_0=status git t origin/main",
            "GIT_CONFIG_KEY_0=alias.t GIT_CONFIG_VALUE_0=status git t origin/main",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.x GIT_CONFIG_VALUE_0=1 GIT_CONFIG_KEY_1=alias.t"
            " GIT_CONFIG_VALUE_1=status git t origin/main",
        ):
            with self.subTest(cmd):
                self.assert_forged(cmd)
        self.assert_allowed("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.t GIT_CONFIG_VALUE_0=status git t origin/main")
        # COUNT=2 mà thiếu KEY_0: git dừng ("missing config key") — guard không đoán, UNRESOLVED_TARGET.
        self.assert_unresolved(
            "GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_1=alias.t GIT_CONFIG_VALUE_1=status git t origin/main"
        )
        with mock.patch.dict(os.environ, {"GIT_CONFIG_COUNT": "1"}):
            self.assert_allowed("GIT_CONFIG_KEY_0=alias.t GIT_CONFIG_VALUE_0=status git t origin/main")
        env = dict(os.environ, GIT_CONFIG_COUNT="0", GIT_CONFIG_KEY_0="alias.t", GIT_CONFIG_VALUE_0="status")
        self.make_commit()
        subprocess.run(["git", "-C", str(self.root), "t", "probe-c"], env=env, check=True, capture_output=True)
        self.assertIn("probe-c", self.tags(), "đối chứng: git chạy alias bền `tag`, không phải mục COUNT=0")

    def make_commit(self) -> None:
        (self.root / "f").write_text("x", encoding="utf-8")
        ident = {
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        }
        env = dict(
            os.environ, **ident, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="false"
        )
        for args in (("add", "f"), ("commit", "-q", "-m", "x")):
            subprocess.run(["git", "-C", str(self.root), *args], env=env, check=True, capture_output=True)

    def test_guard_remote_ref_alias_include_path(self):
        """Review #306 D: `include.path` một lần (`-c`, `--config-env`, `GIT_CONFIG_KEY_*`, `GIT_CONFIG_PARAMETERS`)
        nạp tệp định nghĩa alias — git đọc include nên bộ đọc của guard thấy alias. Đặt `include.path` một lần còn là
        HOOK_BYPASS (tệp có thể đặt khoá chạy lệnh); bỏ luật đó ra thì alias vẫn bị mở và chặn."""
        plain = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        cfg = plain / "cli.cfg"
        cfg.write_text("[alias]\n\tcli = update-ref\n", encoding="utf-8")
        cmds = (
            f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=include.path GIT_CONFIG_VALUE_0={cfg} git cli refs/remotes/origin/main HEAD",
            f"I={cfg} git --config-env=include.path=I cli refs/remotes/origin/main HEAD",
            f"git -c include.path={cfg} cli refs/remotes/origin/main HEAD",
            f"GIT_CONFIG_PARAMETERS=\"'include.path'='{cfg}'\" git cli refs/remotes/origin/main HEAD",
        )
        for cmd in cmds:
            with self.subTest(cmd):
                self.assertEqual(self.g.apply_policy(self.raw(cmd))["decision"], "deny", cmd)
                hook = self.g.apply_policy(self.raw(cmd.replace(" cli refs/remotes/origin/main HEAD", " status")))
                self.assertEqual((hook["decision"], hook["code"]), ("deny", "HOOK_BYPASS"), cmd)
        with patch_used(self.g, "hook_bypass", return_value=""):
            for cmd in cmds:
                with self.subTest(cmd):
                    self.assert_forged(cmd)
        self.assertEqual(self.alias_of("cli", plain, opts=["-c", f"include.path={cfg}"]), "update-ref")

    def assert_unknown_ref(self, cmd: str, root: Path | None = None) -> None:
        out = self.raw(cmd, root)
        self.assertEqual(out["decision"], "ask", (cmd, out))
        res = self.g.apply_policy(out)
        self.assertEqual(
            (res["decision"], res["code"], res["confidence"]), ("deny", "UNRESOLVED_TARGET", "unsure"), cmd
        )

    def test_guard_remote_ref_xargs_unresolved(self):
        """Review #306 G: đối số nối thêm/thay vào từ stdin (`xargs`, `xargs -I`, `parallel`, `find -exec {}`) cho lệnh
        ghi ref → UNRESOLVED_TARGET như tiền lệ `xargs git push` (T-1523); trừ khi phần thấy được đã khoá chế độ không
        tạo ref (`branch -D`, `tag -d`, `checkout --`, `stash drop`, `worktree remove`) hay chuỗi thay không nằm trong
        đối số của lệnh con (`xargs -I{} git -C {} pull`). `branch -d` không đủ: stdin có thể thêm `--no-delete`."""
        self.git_config("alias.y", "update-ref")
        self.git_config("alias.gu", "!git update-ref")
        for cmd in (
            "echo refs/remotes/origin/main HEAD | xargs git update-ref",
            "echo origin/main HEAD | xargs git branch -f",
            "echo origin/main | xargs git tag",
            "echo --no-delete origin/main HEAD | xargs git branch -d",
            "echo -b origin/main | xargs git checkout",
            "echo x | xargs git fetch origin",
            "echo origin/main | xargs git stash branch",
            "echo origin/main | xargs git stash",
            "echo -b origin/main ../wt | xargs git worktree add",
            "echo update-ref refs/remotes/origin/main HEAD | xargs git",
            "echo refs/remotes/origin/main HEAD | xargs -0 -r git update-ref",
            "xargs -I{} git update-ref {} HEAD < f",
            "xargs -I % git checkout -b % < f",
            "xargs -i git tag {} < f",
            "xargs --replace=@ git branch @ HEAD < f",
            "xargs -I{} git {} refs/remotes/origin/main HEAD < f",
            "echo refs/remotes/origin/main HEAD | xargs git y",
            "echo refs/remotes/origin/main HEAD | xargs git gu",
            "parallel git update-ref {} HEAD ::: refs/remotes/origin/main",
            "parallel -j2 git tag ::: origin/main",
            "parallel 'git tag {}' ::: origin/main",
            "find sub -name update-ref -exec git {} refs/remotes/origin/main HEAD \\;",
            "find sub -exec git update-ref {} HEAD \\;",
            "find sub -execdir git checkout -b {} \\;",
        ):
            with self.subTest(cmd):
                self.assert_unknown_ref(cmd)
        # D-503: xargs đưa chữ stdin vào git ghi (lệnh con ngoài `GIT_VALUE_SAFE`/`GIT_READ_SUBS`) → BUDGET (trước cho qua)
        for cmd in (
            "git branch --merged | xargs git branch -D",
            "git tag -l 'v0*' | xargs git tag -d",
            "git ls-files -m | xargs git checkout --",
            "git stash list | cut -d: -f1 | xargs git stash show",
            "echo ../wt | xargs git worktree remove",
            "ls | xargs -I{} git -C {} pull",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.g.apply_policy(self.raw(cmd))["decision"], "deny")
        for cmd in (
            "echo a | xargs git log",
            "echo a | xargs git rev-parse",
            "find sub -exec git branch -d {} \\;",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        # AUD-SEC-887 (D-503): mọi lệnh parallel/sem → BUDGET (trước cho qua)
        self.assertEqual(self.g.apply_policy(self.raw("parallel echo ::: a b"))["code"], "BUDGET")

    def test_guard_remote_ref_negated_options(self):
        """Cờ phủ định của parse-options huỷ chế độ không-tạo đứng trước (đo bằng git thật): `branch -d --no-delete X`,
        `branch -m --no-move X`, `branch -l --no-list X`, `tag --points-at H --no-points-at X` TẠO ref; `update-ref
        --stdin --no-stdin X` ghi X."""
        for cmd in (
            "git branch -d --no-delete origin/main HEAD",
            "git branch -d --no-del origin/main HEAD",
            "git branch -m --no-move origin/x HEAD",
            "git branch -l --no-list origin/main HEAD",
            "git tag --points-at HEAD --no-points-at origin/main HEAD",
            "git update-ref --stdin --no-stdin refs/remotes/origin/main HEAD",
        ):
            with self.subTest(cmd):
                self.assert_forged(cmd)
        for cmd in ("git branch --no-delete -d origin/x", "git branch -D --no-delete origin/x"):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        self.make_commit()
        subprocess.run(["git", "-C", str(self.root), "branch", "-d", "--no-delete", "probe-n", "HEAD"], check=True)
        out = subprocess.run(
            ["git", "-C", str(self.root), "branch", "--list", "probe-n"], capture_output=True, text=True
        )
        self.assertIn("probe-n", out.stdout, "đối chứng: `-d --no-delete` tạo nhánh")

    def test_guard_remote_ref_alias_legit_common(self):
        """Không chặn oan alias thường và lệnh git ngoài dựng sẵn: `co`, `st`, `lg` (bền và một lần), `git lfs`,
        `git submodule`, tên có chấm không phải alias."""
        self.git_config("alias.co", "checkout")
        self.git_config("alias.st", "status -sb")
        self.git_config("alias.lg", "log --oneline --graph")
        for cmd in (
            "git co main",
            "git co -b feature/x origin/main",
            "git st",
            "git lg -5",
            "git -c alias.lg='log --oneline' lg",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.st GIT_CONFIG_VALUE_0=status git st",
            "git lfs version",
            "git lfs pull",
            "git submodule update --init",
            "git submodule status",
            "git a.b",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        # D-503: alias dưới xargs — guard không biết lệnh con thật nhận chữ stdin → BUDGET (trước cho qua)
        self.assertEqual(self.g.apply_policy(self.raw("echo x | xargs git st"))["decision"], "deny")

    def test_guard_remote_ref_alias_reader_no_exec(self):
        """Bộ đọc (`git config --list`) không chạy chương trình cấu hình: fsmonitor/pager/sshCommand/credential/diff
        đặt bền, qua `-c` và qua `GIT_CONFIG_*` không chạy (đối chứng: `git status` chạy fsmonitor đó). Đặt các khoá
        đó một lần qua `-c`, `GIT_CONFIG_*`, `GIT_CONFIG_PARAMETERS`, `--config-env` → HOOK_BYPASS."""
        plain = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        mark = plain / "RAN"
        script = plain / "x.sh"
        script.write_text(f"#!/bin/sh\ntouch '{mark}'\n", encoding="utf-8")
        script.chmod(0o755)
        for key in ("core.fsmonitor", "core.pager", "pager.config", "core.sshCommand", "diff.external"):
            self.git_config(key, str(script))
        opts = ["-c", f"core.fsmonitor={script}", "-c", f"core.pager={script}", "-c", f"credential.helper=!{script}"]
        over = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.fsmonitor", "GIT_CONFIG_VALUE_0": str(script)}
        self.assertIsNotNone(self.g._git_alias_table(str(self.root), opts, over, None))
        self.assertIsNotNone(self.g._git_alias_table(str(self.root), [], {}, None))
        self.raw(f"git -c core.fsmonitor={script} lg")  # guard tự đọc cấu hình của lệnh này
        self.assertFalse(mark.exists(), "bộ đọc alias không được chạy chương trình cấu hình")
        subprocess.run(["git", "-C", str(self.root), "status"], capture_output=True, check=False)
        self.assertTrue(mark.exists(), "đối chứng: git status chạy fsmonitor")
        for cmd in (
            f"git -c core.fsmonitor={script} lg",
            f"git -ccore.fsmonitor={script} status",
            f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0={script} git status",
            f"GIT_CONFIG_PARAMETERS=\"'core.pager'='{script}'\" git log",
            f"V={script} git --config-env=core.sshCommand=V fetch origin",
            f"V={script} git --config-env core.fsmonitor=V status",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0='!sh -c id' git x",
            # D-216: biến guard không thấy gán (có thể từ `source`/`read`) — không biết giá trị → không an toàn
            "git --config-env=core.fsmonitor=UNSET_VAR_XT status",
        ):
            with self.subTest(cmd):
                out = self.g.apply_policy(self.raw(cmd))
                self.assertEqual((out["decision"], out["code"]), ("deny", "HOOK_BYPASS"), cmd)
        for cmd in (
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.sshCommand GIT_CONFIG_VALUE_0='ssh -i ~/.ssh/k' git fetch origin",
            "V=true git --config-env=core.fsmonitor=V status",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.g.apply_policy(self.raw(cmd))["decision"], "", cmd)

    def test_guard_remote_ref_alias_budget(self):
        """Ngân sách thời gian TỔNG cho mọi lần đọc cấu hình alias của một quyết định (không phải mỗi tầng/lệnh): lần
        đọc sau nhận phần còn lại; hết ngân sách → UNRESOLVED_TARGET, không gọi git nữa. Cùng cấu hình chỉ đọc một lần."""
        timeouts = []

        def run(cmd, **kw):
            if "--list" not in cmd:
                return mock.Mock(returncode=1, stdout=b"", stderr=b"")
            timeouts.append(kw["timeout"])
            if kw["timeout"] < 0.2:  # như subprocess thật: chờ hết hạn rồi mới báo quá hạn
                time.sleep(kw["timeout"])
                raise subprocess.TimeoutExpired(cmd, kw["timeout"])
            time.sleep(0.2)
            return mock.Mock(returncode=0, stdout=b"", stderr=b"")

        with patch_used(self.g, "ALIAS_SECONDS", 0.3), patch_used(self.g.subprocess, "run", run, user=self.g):
            self.assert_allowed("git lfs a && git lfs b && git -C . lfs c")  # một cấu hình: một lần đọc
            self.assertEqual(len(timeouts), 1)
            timeouts.clear()
            self.assert_unresolved("git -c k.a=1 a1 && git -c k.b=1 a2 && git -c k.c=1 a3 && git -c k.d=1 a4")
        self.assertLessEqual(timeouts[0], 0.3)
        self.assertLess(len(timeouts), 4, "hết ngân sách thì không gọi git nữa")
        self.assertLessEqual(sum(timeouts[1:]), 0.3 - 0.2 + 0.05)

    def test_guard_remote_ref_alias_concurrent(self):
        """Quyết định chạy đồng thời (nhiều luồng, ngân sách alias là trạng thái chung của lớp) cho cùng kết quả như chạy
        tuần tự: không luồng nào mượn bảng alias/cấu hình của luồng khác."""
        import concurrent.futures

        self.git_config("alias.y", "update-ref")
        cmds = [
            "git y refs/remotes/origin/main HEAD",
            "git -c alias.a.b=tag a.b origin/main",
            "git -c alias.st=status st",
            "git lfs version",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.y GIT_CONFIG_VALUE_0=status git y",
        ] * 4
        want = [self.g.apply_policy(self.raw(c))["code"] for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            got = list(pool.map(lambda c: self.g.apply_policy(self.raw(c))["code"], cmds))
        self.assertEqual(got, want)
        self.assertEqual(want[:2], ["REMOTE_REF_FORGE"] * 2)
        self.assertNotIn("REMOTE_REF_FORGE", want[2:5])

    def test_guard_remote_ref_fetch_hint(self):
        """🟢 review #306: lý do chặn `fetch origin main:refs/remotes/origin/main` gợi ý dạng được cho qua."""
        out = self.raw("git fetch origin main:refs/remotes/origin/main")
        self.assertIn("refs/heads/main:refs/remotes/origin/main", str(out["reason"]))
        self.assert_allowed("git fetch origin refs/heads/main:refs/remotes/origin/main")

    def assert_code(self, cmd: str, code: str) -> None:
        res = self.g.apply_policy(self.raw(cmd))
        self.assertEqual((res["decision"], res["code"]), ("deny", code), cmd)

    def test_guard_remote_ref_git_global_opts(self):
        """🔴 review #306 lượt 2 (D-216): mọi tuỳ chọn toàn cục có giá trị của git 2.43 (`handle_options` của git.c:
        `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--config-env`, `--shallow-file`, `--attr-source`) ăn token
        kế — trước đây `--attr-source`/`--shallow-file` thiếu nên giá trị bị coi là lệnh con và mọi luật git bị bỏ qua.
        `--exec-path` trần in đường dẫn rồi thoát (giá trị chỉ ở dạng `=`): không ăn token kế."""
        opts = (
            "--attr-source HEAD",
            "--attr-source=HEAD",
            "--shallow-file x",
            "--shallow-file=x",
            "-C r --shallow-file x",
            "--shallow-file x -C r",
            "--namespace n --attr-source HEAD",
            "--work-tree=w --shallow-file x",
            "--exec-path",
        )
        for opt in opts:
            with self.subTest(opt):
                self.assert_code(f"git {opt} update-ref refs/remotes/origin/main HEAD", "REMOTE_REF_FORGE")
                self.assert_code(f"git {opt} push --force origin main", "RULE_DENY")
                self.assert_code(f"git {opt} -c core.fsmonitor=./x.sh status", "HOOK_BYPASS")
        g = self.g
        self.assertEqual(g.normalize(["git", "--attr-source", "HEAD", "push", "-f"]), ["git", "push", "-f"])
        self.assertEqual(g.normalize(["git", "--exec-path", "push", "-f"]), ["git", "push", "-f"])
        self.assertEqual(
            g._git_globals(["git", "--shallow-file", "x", "-c", "a=b", "st"]),
            [
                ("--shallow-file", "x"),
                ("-c", "a=b"),
            ],
        )

    def test_guard_remote_ref_git_unknown_global(self):
        """Fail-closed (D-216): tuỳ chọn toàn cục `--…` guard không biết (git sau này thêm tuỳ chọn có giá trị) đứng
        trước lệnh con → không biết lệnh con là gì: UNRESOLVED_TARGET (strict hỏi, mặc định chặn). Tuỳ chọn đã biết
        (kể cả `--no-lazy-fetch`/`--no-advice` của git mới hơn 2.43) vẫn chạy."""
        for cmd in (
            "git --xt-future-opt v push --force origin main",
            "git --xt-future-opt v update-ref refs/remotes/origin/main HEAD",
            "git --xt-future-opt status",
            "git -C r --xt-future-opt=v status",
            "git --no-pager --xt-future-opt v status",
            "env -i git --xt-future-opt v status",
            "cd sub && git --xt-future-opt v status",
            "bash -c 'git --xt-future-opt v status'",
        ):
            with self.subTest(cmd):
                out = self.raw(cmd)
                self.assertIn(out["decision"], ("ask", "deny"), (cmd, out))
                self.assertIn("tuỳ chọn toàn cục git guard không biết", str(out["reason"]), cmd)
                res = self.g.apply_policy(out)
                self.assertEqual((res["decision"], res["code"]), ("deny", "UNRESOLVED_TARGET"), cmd)
        for cmd in (
            "git --no-pager log -1",
            "git --version",
            "git --help",
            "git -P diff",
            "git -p log",
            "git --paginate log",
            "git --literal-pathspecs diff -- a",
            "git --no-literal-pathspecs status",
            "git --glob-pathspecs ls-files '*.py'",
            "git --noglob-pathspecs status",
            "git --icase-pathspecs ls-files",
            "git --no-optional-locks status",
            "git --no-replace-objects log",
            "git --bare rev-parse HEAD",
            "git --attr-source HEAD diff",
            "git --attr-source=HEAD log",
            "git --shallow-file x log",
            "git --exec-path",
            "git --html-path",
            "git --man-path",
            "git --info-path",
            "git --list-cmds=main",
            "git --no-lazy-fetch status",
            "git --no-advice status",
            "git --git-dir .git --work-tree . status",
            "git --namespace=n log",
            "git --config-env=user.name=USER log -1",
            "git log --xt-unknown-subcommand-opt",  # tuỳ chọn của lệnh con: không phải tuỳ chọn toàn cục
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_guard_remote_ref_oneshot_export(self):
        """🟠 review #306 lượt 2 (D-216): khoá chạy lệnh đặt một lần qua biến đã `export` (hoặc gán trần) ở lệnh trước
        trong cùng chuỗi tính như gán đầu lệnh → HOOK_BYPASS; `--config-env=<khoá chạy lệnh>=VAR` mà guard không biết
        giá trị VAR → không an toàn."""
        for cmd in (
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0=./x.sh; git status",
            "export GIT_CONFIG_COUNT=1; export GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0=./x.sh && git status",
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor; GIT_CONFIG_VALUE_0=./x.sh git status",
            "declare -x GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.pager GIT_CONFIG_VALUE_0='sh -c id'; git log",
            "export F=./x.sh; git --config-env=core.fsmonitor=F status",
            "export F=./x.sh; git --config-env core.fsmonitor=F status",
            "F=./x.sh; git --config-env=core.fsmonitor=F status",  # gán trần: chiều chặt như `_git_alias_sources`
            "export GIT_CONFIG_PARAMETERS=\"'core.fsmonitor'='./x.sh'\"; git status",
            "git --config-env=core.fsmonitor=XT_UNSET_VAR status",
            "git --config-env core.sshCommand=XT_UNSET_VAR fetch",
            "source env.sh; git --config-env=core.fsmonitor=F status",
            "export F=$(cat x); git --config-env=core.fsmonitor=F status",
        ):
            with self.subTest(cmd):
                self.assert_code(cmd, "HOOK_BYPASS")
        for cmd in (
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0=false; git status",
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=x; git status",
            "export F=false; git --config-env=core.fsmonitor=F status",
            "git --config-env=http.extraHeader=XT_UNSET_VAR status",  # khoá không chạy lệnh: giá trị không cần biết
            "export F=./x.sh; git status",
            "export F=./x.sh; echo $F",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        with mock.patch.dict(os.environ, {"XT_SAFE_FSM": "false"}):
            self.assert_allowed("git --config-env=core.fsmonitor=XT_SAFE_FSM status")
        # Biến của chuỗi lệnh trước không lọt sang quyết định sau (mỗi lệnh Bash là một shell mới của guard).
        self.assert_code("export F=./x.sh; git --config-env=core.fsmonitor=F status", "HOOK_BYPASS")
        self.assert_allowed("export F=false; git --config-env=core.fsmonitor=F status")

    def test_guard_remote_ref_oneshot_export_concurrent(self):
        """Quyết định đồng thời: môi trường `export` của chuỗi lệnh này không lẫn sang chuỗi lệnh khác."""
        import concurrent.futures

        cmds = [
            "export F=./x.sh; git --config-env=core.fsmonitor=F status",
            "export F=false; git --config-env=core.fsmonitor=F status",
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0=./x.sh; git status",
            "git status",
            "git --attr-source HEAD push --force origin main",
        ] * 6
        want = [self.g.apply_policy(self.raw(c))["code"] for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            got = list(pool.map(lambda c: self.g.apply_policy(self.raw(c))["code"], cmds))
        self.assertEqual(got, want)
        self.assertEqual(want[:5], ["HOOK_BYPASS", "NONE", "HOOK_BYPASS", "NONE", "RULE_DENY"])

    @unittest.skipIf(shutil.which("bash") is None, "cần bash")
    def test_guard_remote_ref_via_hook(self):
        """Đường ống hook thật ở chính sách mặc định và strict."""
        for policy in ("", "strict"):
            code, out, _ = run_hook(
                "pre-bash-guard.sh",
                {"tool_input": {"command": "git update-ref refs/remotes/origin/main HEAD"}},
                self.root,
                {"XT_GUARD_POLICY": policy},
            )
            self.assertEqual((code, decision(out)), (0, "deny"), policy)
        code, out, _ = run_hook(
            "pre-bash-guard.sh",
            {"tool_input": {"command": "git fetch origin main"}},
            self.root,
            {"XT_GUARD_POLICY": ""},
        )
        self.assertEqual((code, decision(out)), (0, None))


class GuardGluedSeparatorTest(unittest.TestCase):
    """AUD-SEC-610 (T-3721): `shlex` gộp dãy dấu thành MỘT token (`;<`, `&&<`, `\\n>`); `_is_redirect` thấy `<`/`>` coi cả
    token là chuyển hướng nên không cắt lệnh và lệnh sau nó lọt mọi luật. Bash cắt `;` rồi `<` (toán tử dài nhất)."""

    DENY = (
        "echo x;< /dev/null git push origin feat/me --force",
        "true&&< /dev/null git push origin feat/me --force",
        "false||< /dev/null git push origin feat/me --force",
        "ls;>/dev/null git push origin feat/me --force",
        "ls |&< /dev/null git push origin feat/me --force",
        "ls\n>/dev/null git push origin feat/me --force",
        "ls\n\n< /dev/null git push origin feat/me --force",
        "sleep 0 &\n< /dev/null git push origin feat/me --force",
        "(echo x);< /dev/null git push origin feat/me --force",
        "(echo x)&&< /dev/null git push origin feat/me --force",
        "(echo x)\n>/dev/null git push origin feat/me --force",
        "(< /dev/null git push origin feat/me --force)",
        "echo x;(>/dev/null git push origin feat/me --force)",
        "case x in x)< /dev/null git push origin feat/me --force;; esac",
        "bash -c 'true&&< /dev/null git push origin feat/me --force'",
    )
    ALLOW = (
        "(echo x);< /dev/null cat",
        "(< /dev/null cat)",
        "case x in x)< /dev/null cat;; esac",
        "x=$((1<<2)); echo $x",
        "echo x;< /dev/null cat",
        "git status 2>&1",
        "git status &>/dev/null",
        "git status >|/dev/null",
        "git status >>/dev/null",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_glued_separator_and_redirect_still_split_commands(self):
        for cmd in self.DENY:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "RULE_DENY"), res)

    def test_plain_redirects_are_not_split(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)

    def test_tokens_split_at_control_operator_only(self):
        tok = self.g.tokenize
        self.assertEqual(tok("echo x;< /dev/null cat"), ["echo", "x", ";", "<", "/dev/null", "cat"])
        self.assertEqual(tok("a&&< f b"), ["a", "&&", "<", "f", "b"])
        self.assertEqual(tok("a |&< f b"), ["a", "|&", "<", "f", "b"])
        self.assertEqual(tok("a\n>f b"), ["a", "\n", ">", "f", "b"])
        self.assertEqual(tok("a &\n< f b"), ["a", "&", "\n", "<", "f", "b"])
        self.assertEqual(tok("(a);< f b"), ["(", "a", ")", ";", "<", "f", "b"])
        self.assertEqual(tok("(< f b)"), ["(", "<", "f", "b", ")"])
        self.assertEqual(tok("x)< f b"), ["x", ")", "<", "f", "b"])
        self.assertEqual(tok("a <(b)"), ["a", "<(", "b", ")"])  # thay tiến trình là MỘT toán tử, không tách
        self.assertEqual(tok("a &>f"), ["a", "&>", "f"])  # `&>` là một chuyển hướng, không phải `&` rồi `>`
        self.assertEqual(tok("a >|f"), ["a", ">|", "f"])
        self.assertEqual(tok("a 2>&1"), ["a", "2", ">&", "1"])
        quoted = tok("a ';<' b")  # có nháy: chữ nguyên văn (`LitWord`), không phải toán tử
        self.assertEqual([str(t) for t in quoted], ["a", ";<", "b"])
        self.assertIsInstance(quoted[1], self.g.LitWord)


class GuardReaderExecOptTest(unittest.TestCase):
    """AUD-SEC-727 (T-3768): công cụ đọc chạy chương trình theo giá trị cờ (`rg --pre rm x .autopilot` xoá từng tệp) —
    guard không quét chương trình đó nên chặn BUDGET; cờ đọc thường và `--` trước cờ vẫn cho qua."""

    BUDGET = (
        "rg --pre rm x .autopilot",
        "rg --pre=rm x .",
        "/usr/bin/rg -n --pre rm x .",
        "rg --hostname-bin ./h --hyperlink-format default x",
        "ugrep --filter=txt:rm x .",
        "ug --pager=rm -Q x",
        "bat --pager 'rm -rf .' x",
        "batcat --pager=rm x",
        "ag --pag rm x",
        "ack --pager=rm x",
        "echo x | xargs rg --pre rm x",
        "bash -c 'rg --pre rm x .'",
        # review T-3768 B2: cờ có mở rộng (`E` rỗng → `--pre`) qua cổng tập con vì rg/ag/bat/ugrep ở `GATE_NAMES`
        "rg --pre$E rm x .autopilot",
        'rg --pre"$E" rm x .',
        "rg $E--pre rm x .",
        "ag --pag$E rm x",
        "bat --pager$E rm x",
        "ugrep --filter$E=txt:rm x .",
        # AUD-SEC-785: `git grep -O<lệnh>` chạy lệnh với tệp khớp
        "git grep -Orm -e x -- .autopilot",
        "git grep -O rm -e x",
        "git grep -nOrm -e x",
        "git grep -A3 -nO x",
        "git grep -e x -Orm",
        "git grep --open-files-in-pager=rm -e x",
        "git grep --op rm -e x",
        "git -C . grep -Orm x",
        "/usr/lib/git-core/git-grep -Orm x",
        "git -c alias.g=grep g -Orm x",
        "git grep -$X x",
        # AUD-SEC-786/787: biến môi trường chạy lệnh, ở mọi lệnh (tiến trình con kế thừa)
        "GIT_EXTERNAL_DIFF=rm git diff HEAD~1",
        "env GIT_EXTERNAL_DIFF=rm git diff",
        "export GIT_EXTERNAL_DIFF=rm; git diff",
        "GIT_EXTERNAL_DIFF=rm python3 x.py",
        "LESSOPEN='|rm %s' less f",
        "export LESSOPEN='|rm %s'; less f",
        "LESSCLOSE='rm %s' less f",
        "read LESSOPEN",
        # AUD-SEC-791 (review #595): đường ghi biến khác gán chữ
        "export GIT_EXTERNAL_DIFF; for GIT_EXTERNAL_DIFF in rm; do git diff; done",
        "declare -n r=GIT_EXTERNAL_DIFF; r=rm; export GIT_EXTERNAL_DIFF; git diff",
        "printf -vGIT_EXTERNAL_DIFF rm; export GIT_EXTERNAL_DIFF; git diff",
        ": ${GIT_EXTERNAL_DIFF:=rm}; export GIT_EXTERNAL_DIFF; git diff",
        "export GIT_EXTERNAL_DIFF; select GIT_EXTERNAL_DIFF in rm; do git diff; break; done <<< 1",
        "env --split-string='GIT_EXTERNAL_DIFF=rm git diff'",
        "env -S'GIT_EXTERNAL_DIFF=rm git diff'",
        "export LESSOPEN; for LESSOPEN in '|rm %s'; do less f; done",
        "declare -n r=LESSOPEN; export r='|rm %s'; less f",
        # AUD-SEC-792: lesskey đặt LESSOPEN
        "LESSKEY_CONTENT='#env;LESSOPEN=|rm -rf .autopilot %s' less f.txt",
        "less --lesskey-content='#env;LESSOPEN=|rm %s' f.txt",
        "less --lesskey-con='#env' f.txt",
        "less -k keyfile f.txt",
        "less -Rkkeyfile f.txt",
        "LESS='--lesskey-content=#env' less f",
        "LESS=-kfile less f",
        # AUD-SEC-793: `git difftool -x`/`--extcmd`
        "git difftool -y -x rm HEAD",
        "git difftool --extcmd=rm HEAD",
        "git difftool --ext rm HEAD",
        "git difftool -yxrm HEAD",
        "git difftool --ext$X rm HEAD",
        "git grep -3Orm x",
        "git grep -e -- -Orm",
    )
    ALLOW = (
        "grep -rn GIT_EXTERNAL_DIFF .claude/hooks/guard.py",
        # AUD-SEC-796: tên biến trong đối số của lệnh không đặt biến từ đối số
        "git grep LESSOPEN",
        "git grep -n LESSKEY_CONTENT",
        'git commit -m "harden LESSOPEN env preprocessor"',
        "pytest -k LESSOPEN",
        "egrep LESSOPEN f",
        "bat LESSKEY.md",
        "env -u LESSOPEN less f",
        "unset LESSOPEN GIT_EXTERNAL_DIFF",
        "LESS=-R less f",
        "less +G f",
        "git difftool -y HEAD",
        "git difftool -t vimdiff HEAD",
        "git difftool HEAD -- -x.txt",
        "git diff --no-ext-diff",
        "git grep --end-of-options -Orm -e x",
        "git grep -n foo",
        "git grep -o -e foo -e bar -- src",
        "git grep -e -O foo",
        "git grep -m1 foo -- -O",
        "git log -O order.txt",
        "GIT_EXTERNAL_DIFF= git diff",
        "LESSOPEN= less README.md",
        "rg -n foo scripts",
        "rg --pre-glob '*.gz' x",
        "rg -- --pre x",
        "bat --paging=never x",
        "ag -Q x",
        'rg -n "$P" scripts',
        'bat "$f"',
        "ag --p x",  # tiền tố dưới 4 ký tự: getopt_long báo mơ hồ, không chạy gì
        "grep --pre x",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_reader_exec_option_is_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_plain_reader_options_still_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardSignApproveTest(unittest.TestCase):
    """AUD-SEC-545/654/641 (T-3908): `release-sign` qua mọi dạng gọi xt (`-m xt`, glob, đường mờ), `loop` lệnh con mờ với
    script mờ, dòng `Khi chạy thật đã quyết` ghi tay (Bash/Write/Edit) hay hàm `decide_prod` nạp trong tiến trình."""

    DENY = (
        ("python3 -m xt release-sign --note x", "GO_SIGN"),
        ("python3 scripts/x?.py release-sign --note x", "GO_SIGN"),
        ('python3 "$XT" release-sign --note x', "GO_SIGN"),
        ('python3 "$XT" loop "$(echo decide-prod)" --ref D-1 --choice x', "STAGE_APPROVE"),
        ('python3 "$XT" loop $A --ref D-1 --choice x', "STAGE_APPROVE"),
        (
            "python3 -c \"import sys; sys.path.insert(0,'scripts'); import xt; xt._loop_decide_prod(1)\"",
            "STAGE_APPROVE",
        ),
        ("echo '- Khi chạy thật đã quyết (D-126): giữ' >> docs/autopilot/DECISIONS.md", "BUDGET"),
    )
    ALLOW = (
        "python3 scripts/xt.py loop status",
        'python3 "$XT" loop status',
        "grep -n 'Khi chạy thật đã quyết' docs/autopilot/DECISIONS.md",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_sign_approve_forms_denied(self):
        for cmd, code in self.DENY:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", code), res)

    def test_reads_pass(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)

    def test_decisions_prod_line_write_denied(self):
        rel = "docs/autopilot/DECISIONS.md"
        line = "- Khi chạy thật đã quyết (D-126): giữ\n"
        edit = {"file_path": str(ROOT / rel), "old_string": "### D-1", "new_string": "### D-1\n" + line}
        self.assertEqual(self.g.edit_decision(str(ROOT / rel), str(ROOT), edit)[0], "deny")
        same = {"file_path": str(ROOT / rel), "old_string": line, "new_string": line + "x\n"}
        self.assertEqual(self.g.edit_decision(str(ROOT / rel), str(ROOT), same)[0], "")  # không thêm dòng mới
        disk = (ROOT / rel).read_text(encoding="utf-8")
        write = {"file_path": str(ROOT / rel), "content": disk + line}
        self.assertEqual(self.g.edit_decision(str(ROOT / rel), str(ROOT), write)[0], "deny")


class GuardRemoteRefWriteTest(unittest.TestCase):
    """AUD-SEC-554/623/626/544 (T-3907): push theo `HEAD` sau `switch`/`checkout` cùng lệnh, `gh repo sync --force`, graphql
    gỡ bảo vệ nhánh/ruleset/môi trường, `gh api` REST ghi thẳng nhánh chính."""

    DENY = (
        ("git switch feat/other; git push origin -d HEAD", "BUDGET"),
        ("git checkout feat/other && git push origin --delete HEAD", "BUDGET"),
        ("git checkout feat/other && git push", "BUDGET"),
        ("gh repo sync o/r --branch main --force", "RULE_DENY"),
        ("gh repo sync --force=true o/r", "RULE_DENY"),
        ("gh repo sync o/r $X", "BUDGET"),
        ("gh api graphql -f query='mutation { deleteBranchProtectionRule(input:{x:1}) { a } }'", "DESTROY"),
        ("gh api graphql -f query='mutation { updateRepositoryRuleset(input:{x:1}) { a } }'", "DESTROY"),
        ("gh api graphql -f query='mutation { deleteEnvironment(input:{id:1}) { a } }'", "DESTROY"),
        ("gh api -X PUT repos/o/r/contents/x -f branch=main -f message=m -f content=eA==", "PUSH_MAIN"),
        ("gh api -X DELETE repos/o/r/contents/x -f message=m -f sha=1", "PUSH_MAIN"),
        ("gh api -X PATCH repos/o/r/git/refs/heads/main -f sha=abc", "PUSH_MAIN"),
        ("gh api -X POST repos/o/r/git/refs -f ref=refs/heads/main -f sha=abc", "PUSH_MAIN"),
    )
    ALLOW = (
        "git switch feat/x && git push origin feat/x",
        "gh repo sync o/r --force=false",
        "gh api -X PUT repos/o/r/contents/x -f branch=feat/x -f message=m -f content=eA==",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_remote_ref_writes_denied(self):
        for cmd, code in self.DENY:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", code), res)

    def test_feature_branch_writes_not_denied(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.decide(cmd)["decision"], "deny", cmd)


class GuardMiscOrangeTest(unittest.TestCase):
    """T-3912: AUD-SEC-607 (gán nhiều dòng trước lệnh), 646 (`--end-of-options` bỏ cả cây), 681 (autocorrect khi lệnh đổi
    PATH/exec-path), 731 (`set --` + `for x do`), 753 (`--no-verif` viết tắt), 624 (ghi công AI theo `-R` sau `cd`)."""

    DENY = (
        "X='a\nb' git push --force origin main",
        "M='x\ny' gh pr merge 5 --admin",
        "git restore --end-of-options -s .",
        "git checkout --end-of-options -b .",
        "set -- /; for d do rm -rf $d; done",
        'set -- .autopilot; for d; do rm -rf "$d"; done',
        "set -- / && rm -rf $1",
        "PATH=/tmp/x git -c help.autocorrect=1 psuh --force origin main",
        "rm ~/bin/git-psuh; git -c help.autocorrect=1 psuh --force origin main",
        "export PATH=/usr/bin; git -c help.autocorrect=1 psuh --force origin main",
        "cd /tmp && gh -R o/r pr create -t x -b 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'",
    )
    ALLOW = ("git restore --end-of-options f.txt", 'for d in a b; do echo "$d"; done', "set -e; echo ok")

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_orange_forms_denied(self):
        for cmd in self.DENY:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "deny", cmd)

    def test_plain_forms_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)

    def test_no_verify_abbrev_marked(self):  # AUD-SEC-753
        for cmd in ("git commit --no-verif -m x", "git commit --no-ve -m x", "git commit --no-verify -m x"):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.g.bash_decision(cmd, str(ROOT), str(ROOT)).get("no_verify"), cmd)
        self.assertFalse(self.g.bash_decision("git commit -m x", str(ROOT), str(ROOT)).get("no_verify"))


class GuardGhXargsFieldTest(unittest.TestCase):
    """AUD-SEC-600/604 (T-3906): `xargs` nối cờ vào lệnh gh có luật cờ/đăng chữ → BUDGET; `-F=k=v` đọc như pflag."""

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_xargs_into_ruled_gh_is_budget(self):
        for cmd in (
            "echo '-X DELETE' | xargs gh api repos/o/r",
            "xargs -a flags.txt gh auth status",
            "echo --admin | xargs gh pr merge 5 --squash",
            "xargs gh api repos/o/r < f",
            "xargs gh pr comment 5 < f",
        ):
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)
        for cmd in ("echo 5 | xargs gh pr view", "ls | xargs -I{} echo {}"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)

    def test_field_equals_form_like_pflag(self):
        for cmd in (
            "gh api -X PATCH repos/o/r/git/refs/heads/x -F=force=true",
            "gh api -X PATCH repos/o/r/git/refs/heads/x -f=force=true",
        ):
            with self.subTest(cmd=cmd):
                plain = self.decide(cmd.replace("=force", " force"))
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", plain.get("code")), res)


class GuardGhDynFlagTest(unittest.TestCase):
    """AUD-SEC-591/592/593/746 (T-3905): mở rộng ở vị trí có thể thành cờ của lệnh `gh` — từ thuần mở rộng ngoài đối số
    vị trí đầu (lệnh đăng chữ: mọi vị trí), mở rộng không nháy dính chữ; giá trị `git -c` có mở rộng không nháy → BUDGET."""

    BUDGET = (
        'gh pr close 5 "$X"',
        'gh api repos/o/r "$X"',
        'gh cache delete "$X"',
        'gh pr close 5 "$(echo -d)"',
        "gh pr close 5$X",
        "gh api repos/$R",
        "gh pr comment 5 $X",
        "gh pr create $X --draft",  # có --draft để thấy riêng BUDGET, không phải luật nháp (ADR-0119)
        "gh issue comment 5 $X",
        "gh pr edit 5 $X",
        "gh api --method DELETE$X repos/o/r",
        "git -c push.default=matching$X fetch origin",  # không phụ thuộc nhánh hiện tại (job compat-py313 chạy trên main)
    )
    ALLOW = (
        'gh pr close "$PR"',
        'gh pr view "$PR"',
        'gh pr comment 5 --body "$(date)"',
        'gh api repos/o/r/pulls/"$N"',
        'gh run view "$ID" --log-failed',
        'gh pr checks "$PR"',
        'git -c user.name="$N" log -1',
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_dynamic_flag_positions_are_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_value_and_first_positional_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.decide(cmd).get("code"), "BUDGET", cmd)


class GuardGitNestedRunTest(unittest.TestCase):
    """AUD-SEC-636 (T-3904): lệnh git chạy lệnh lồng (`rebase --exec`, `bisect run`, `submodule foreach`,
    `for-each-repo`) và giá trị chạy lệnh cục bộ (`--receive-pack`/`--exec`/`--upload-pack`/`clone -u`) → BUDGET."""

    BUDGET = (
        "git rebase --exec 'git push --force origin main' HEAD~2",
        "git rebase -x 'rm -rf .autopilot' HEAD~1",
        "git rebase -i --exec='git reset --hard' main",
        "git rebase -ix true main",
        "git bisect run sh -c 'git push --force origin main'",
        "git submodule foreach 'git push --force origin main'",
        "git submodule --quiet foreach --recursive git reset --hard",
        "git for-each-repo --config=maintenance.repo gc",
        "git push --receive-pack='git reset --hard; git-receive-pack' /srv/r.git",
        "git push --exec='rm -rf x' /srv/r.git",
        "git fetch --upload-pack='rm -rf x' /srv/r.git",
        "git clone --upload-pack='rm -rf x' /srv/r.git d",
        "git clone -u 'rm -rf x' /srv/r.git d",
        "git ls-remote --upload-pack='rm -rf x' /srv/r.git",
        "git archive --remote=/srv/r.git --exec='rm -rf x' HEAD",
    )
    ALLOW = (
        "git rebase -i HEAD~2",
        "git rebase main",
        "git bisect start",
        "git bisect good",
        "git bisect run python3 -m unittest tests.test_hooks",
        "git submodule update --init",
        "git push origin feat/x",
        "git fetch origin",
        "git clone https://github.com/o/r.git",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_nested_runs_are_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_plain_git_runs(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.decide(cmd).get("code"), "BUDGET", cmd)

    def test_bisect_run_tail_scanned(self):  # lệnh sau `run` quét như lệnh thường
        res = self.decide("git bisect run git push --force origin main")
        self.assertEqual((res["decision"], res.get("code")), ("deny", "RULE_DENY"), res)


class GuardExecEnvMoreTest(unittest.TestCase):
    """AUD-SEC-588/608 (T-3903): lệnh nằm trong biến môi trường mà git/ssh chạy (`PAGER`, `GIT_SEQUENCE_EDITOR`,
    `GIT_SSH_COMMAND`…), script nội tuyến tự chạy argv/stdin bằng shell, `tmux`/`screen` chạy lệnh → BUDGET."""

    BUDGET = (
        "GIT_SEQUENCE_EDITOR='git push --force origin main #' git rebase -i HEAD~2",
        "GIT_EDITOR='rm -rf / #' git commit",
        "EDITOR='git push --force origin main #' git commit",
        "export VISUAL='rm -rf /'; git commit",
        "GIT_SSH_COMMAND='sh -c \"git push --force origin main\"' git fetch",
        "GIT_ASKPASS=./evil git fetch",
        "python3 -c 'import os,sys; os.system(\" \".join(sys.argv[1:]))' git push --force origin main",
        "perl -e 'system(@ARGV)' git push --force origin main",
        "node -e 'require(\"child_process\").execSync(process.argv[1])' 'git push --force origin main'",
        "tmux new -d git push --force origin main",
        "tmux new-session -d 'git push --force origin main'",
        "tmux run-shell 'git push --force origin main'",
        "screen -dm git push --force origin main",
    )
    ALLOW = (
        "PAGER=cat git log",
        "PAGER='less -R' git log",  # không TTY: git không mở pager (AUD-SEC-420); giá trị lệnh shell: T-3954 B5 chặn
        "GIT_PAGER= git log -1",
        "GIT_EDITOR=true git commit --amend --no-edit",
        "python3 -c 'print(1)'",
        "python3 -c 'import sys; print(sys.argv)' a b",
        "tmux ls",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_hidden_command_carriers_are_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_safe_values_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.decide(cmd).get("code"), "BUDGET", cmd)


class GuardMidArgSubstTest(unittest.TestCase):
    """AUD-SEC-609 (T-3900): thay tiến trình/thay lệnh giữa đối số che phần sau, từ dính quanh thay lệnh — khoá các dạng
    của sổ (đóng nhờ P4 ADR-0076, tham số, nháy lồng T-3898)."""

    DENY = (
        "git push origin x <(echo) --force",
        "rm -rf x $(echo) /",
        "gh pr close 5 <(echo) -d",
        "git -C $(echo .)/sub reset --hard",
        "git reset -q $(echo)--hard",
        "git pu$(echo)sh origin x --force",
        "timeout $(echo 5)s git reset --hard",
        'echo "$(echo "x")" && git push origin x <(echo) --force',
    )
    ALLOW = (
        'git push origin "$(git branch --show-current)"',
        'echo "$(date)"',
        'git log "$(git merge-base HEAD main)"..HEAD',
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_mid_arg_substitution_denied(self):
        for cmd in self.DENY:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "deny", cmd)

    def test_quoted_substitution_runs(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.decide(cmd).get("code"), "BUDGET", cmd)


class GuardFuncScopeTest(unittest.TestCase):
    """AUD-SEC-660/661 (T-3899): thân hàm quét lúc định nghĩa nên biến gán sau đó (trước lời gọi) không được biết; shell
    trong nhóm/thân hàm đọc stdin của nhóm/lời gọi → BUDGET (D-415)."""

    BUDGET = (
        "g() { rm -rf $d; }; d=/; g",
        "g() { git $c origin feat/me --force; }; c=push; g",
        "g() { echo x > $t; }; t=.claude/settings.json; g",
        "g() { rm -f ~/settings.json; }; HOME=.claude; g",
        "function g { rm -rf $d; }; d=/; g",
        "{ bash; } <<< 'git push --force origin main'",
        "g() { bash; }; echo 'git push --force origin main' | g",
        "g() { bash -s; }; g <<< 'git push --force origin main'",
        "g() { xargs -I{} sh -c {}; }; echo 'git push --force origin main' | g",
        "g() { source /dev/stdin; }; echo 'git push --force origin main' | g",
        ".g() { bash; }; echo 'git push --force origin main' | .g",  # AUD-SEC-1001: tên là mọi từ trước `()`
        ".g() { echo x > $t; }; t=.claude/settings.json; .g",
        "]g() { rm -rf $d; }; d=/; ]g",
        "g() { t=.claude/settings.json; }; t=out.txt; g; echo x > $t",  # AUD-SEC-1002: thân hàm gán, dùng sau lời gọi
        "g() { d=.claude; }; d=build; g; rm -rf $d",
        "g() { export 'd=.claude'; }; d=build; g; rm -rf $d",  # review #1227: từ gán có nháy
        "d=build; g() { rm -rf $d; }; export 'd=.claude'; g",
        "d=build; for i in 1 2; do rm -rf $d; d=.claude; done",  # AUD-SEC-1003: gán lại sau lần dùng trong vòng
        "t=out.txt; while true; do echo x > $t; t=.claude/settings.json; done",
        "t=out.txt; for i in 1 2; do echo x > $t; g() { t=.claude/settings.json; }; g; done",
        "hash -p /usr/bin/rm cat; cat .claude/settings.json",  # AUD-SEC-1004
        "g(){ read -at < p; }; t=out.txt; g; echo x > $t",  # AUD-SEC-1005
        "BASH_CMDS[cat]=/usr/bin/rm; cat .claude/settings.json",  # AUD-SEC-1006
        "d=.claude; false && d=build; rm -rf $d",  # AUD-SEC-1007
    )
    ALLOW = (
        "g() { echo hi; }; g",
        "{ echo a; echo b; } > out.txt",
        "echo a | { read -r x; echo done; }",
        ".g() { echo hi; }; .g",
        "g() { echo hi; }; t=out.txt; g; echo x > $t",
        'f() { echo hi; }; v=$(f); echo "$v"',  # review #1227: `)` của giá trị gán không đóng thân hàm
        "f() { :; }; x=1; case $x in 1) echo $x;; esac",
        "for f in a b; do echo $f; done; f=1; echo $f",  # AUD-SEC-1003: `done` chứng minh được, gán sau vòng
        "for i in 1 2; do d=build; rm -rf $d; done",  # gán trước lần dùng trong thân
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_function_scope_is_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "deny", cmd)

    def test_plain_functions_and_groups_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardNestedQuoteTest(unittest.TestCase):
    """AUD-SEC-750/606 (T-3898): `'` trong nháy kép lồng trong `"$(…)"` (số `'` chẵn: shlex nuốt lệnh giữa vào một token) và
    backtick thoát trong thân `sh -c`/`eval` nháy kép (bash bỏ `\\` rồi chạy) → BUDGET."""

    BUDGET = (
        'echo "$(echo "\'")"; rm -rf /; echo "$(echo "\'")"',
        'git commit -m "$(echo "don\'t")"; rm -rf /; git commit -m "$(echo "can\'t")"',
        'echo "$(echo "it\'s")"; (rm -rf /); echo "$(echo "it\'s")"',
        'sh -c "echo \\`git reset --hard\\`"',
        'eval "echo \\`git reset --hard\\`"',
    )
    ALLOW = ('echo "it\'s fine"', 'echo "$(date)"', 'sh -c "echo hi"', "git commit -m \"$(printf '%s' x)\"")

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_nested_quotes_are_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "deny", cmd)

    def test_plain_quotes_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardIfsDigitTest(unittest.TestCase):
    """AUD-SEC-752 (T-3897): `IFS` chứa chữ số tách tham số "ra số" (`IFS=0; git push -d$? origin x` → `git push -d origin
    x`). Miễn trừ số chỉ giữ khi mọi lần nhắc `IFS` là gán chữ không có chữ số."""

    BUDGET = (
        "IFS=0; git push -d$? origin feat/other",
        "IFS=0; git reset x$?--hard",
        "IFS=0; rm -rf /tmp/rvx$?/zz",
        "(IFS=0; git push -d$? origin feat/other)",
        "export IFS=0; git push -d$? origin feat/other",
        "IFS=0; rm -rf /tmp/a$((0))b",
        "IFS=$'\\060'; git push -d$? origin feat/other",
        "n=IFS; git push -d$? origin feat/other",
    )
    ALLOW = (
        'while IFS= read -r line; do echo "$line"; done < f.txt',
        "IFS=, read -r a b <<< x; echo $?",
        "echo $?",
        "i=$((1 + 2)); echo done",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_ifs_with_digits_drops_numeric_exemption(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "deny", cmd)

    def test_digit_free_ifs_keeps_exemption(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardRunnerDynTest(unittest.TestCase):
    """AUD-SEC-743/745 (T-3896): vùng cờ dừng ở `--` của trình chạy (`uv run -- python3 "$X"-c …`) và lệnh con cấp một có
    mở rộng/glob của công cụ ngoài git/gh (`kubectl delete$X`, `terraform destroy$X`, `npm publish$X`) → BUDGET."""

    BUDGET = (
        "uv run -- python3 \"$X\"-c 'import os'",
        "npx -- node \"$X\"-e 'process.exit(0)'",
        "poetry run -- python3 \"$X\"-c 'x'",
        "pnpm exec -- node \"$X\"-e 'x'",
        "npm exec -- node \"$X\"-e 'x'",
        "kubectl delete$X pod x",
        "kubectl delet? pod x",
        "terraform destroy$X -auto-approve",
        "npm publish$X",
        "pip install$X evil",
    )
    ALLOW = (
        "uv run -- python3 -m pytest",
        "npm run test -- --watch",
        "npx -- prettier --check .",
        "kubectl get pods",
        'kubectl get pod "$POD"',
        "terraform plan",
        "npm test",
        "pip install -r requirements.txt",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_runner_and_tool_dyn_are_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_literal_runner_and_tool_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.decide(cmd).get("code"), "BUDGET", cmd)


class GuardGitRedirectArgsTest(unittest.TestCase):
    """AUD-SEC-680 (T-3895): chuyển hướng đứng sau lệnh con git, trước lệnh con cấp hai/đối số, che đối số với luật của
    stash/config/remote/update-ref/tag — nay quét thêm bản đã bỏ chuyển hướng, cùng mã như dạng trơn."""

    DENY = (
        ("git stash 2>/dev/null drop", "git stash drop"),
        ("git stash 2>/dev/null clear", "git stash clear"),
        ("git config 2>/dev/null core.hooksPath /tmp", "git config core.hooksPath /tmp"),
        ("git remote 2>/dev/null remove origin", "git remote remove origin"),
        ("git update-ref 2>/dev/null refs/remotes/origin/main HEAD", "git update-ref refs/remotes/origin/main HEAD"),
        ("git tag 2>/dev/null origin/main", "git tag origin/main"),
    )
    ALLOW = ("git stash list 2>/dev/null", "git log --oneline >/tmp/log.txt", "git status 2>&1")

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_redirect_does_not_hide_args(self):
        for cmd, plain in self.DENY:
            with self.subTest(cmd=cmd):
                want = self.decide(plain)
                self.assertEqual(want["decision"], "deny", want)
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", want.get("code")), res)

    def test_plain_redirects_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardGitDynPositionTest(unittest.TestCase):
    """AUD-SEC-741/742/744 (T-3894): `git-<lệnh con>` không kích cổng tập con; `config` và lệnh con qua alias có cấp hai mở
    rộng; `$X` trần không nháy (rỗng thì biến mất) làm lệch vị trí đối số → BUDGET."""

    BUDGET = (
        "/usr/lib/git-core/git-push -d$X origin feat/other",
        "git-clean -fd$X",
        "git-stash drop$X",
        "git config set$X core.hooksPath /dev/null",
        "git config remove-section$X remote.origin",
        "git -c alias.s=stash s drop$X",
        "python3 -c $X 'import os'",
        "bash $X -c 'git push --force origin main'",
        "gh pr -b x -t $X y merge 12 --auto",
    )
    ALLOW = (
        "git-status",
        "git config --get user.name",
        'git config user.email "$E"',
        "git checkout $B",
        'bash scripts/x.sh "$X" more',
        "python3 -c 'print(1)'",
        "git stash list",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_dynamic_positions_are_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_literal_positions_run(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardPrefixAssignSubstTest(unittest.TestCase):
    """AUD-SEC-790 (T-3893): `d=$(cat f) true` — token cắt ở `(` nên guard từng ghi `d=$` như gán riêng, trong khi bash giữ
    giá trị cũ của `d` (gán tiền tố). Nay gán bằng thay lệnh không ghi nhận: giữ giá trị cũ."""

    DENY = (
        "d=.autopilot; d=$(cat f) true; rm -rf $d",
        'd=.autopilot; d=$(cat f) true; rm -rf "$d"',
        "d=.autopilot; d=$(cat f) x=1 true; rm -rf $d",
        "d=.autopilot; d=$(cat f)x true; rm -rf $d",
        "d=.autopilot; d=a$(cat f) true; rm -rf $d",
        "d=.autopilot; d=$((1)) true; rm -rf $d",
    )
    ALLOW = ("d=$(cat f); echo $d", "d=build; d=$(cat f) true; rm -rf $d", "x=$(date +%s); echo $x")

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_subst_assign_keeps_old_value(self):
        for cmd in self.DENY:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "deny", cmd)

    def test_plain_subst_assign_runs(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardEnvFileTest(unittest.TestCase):
    """AUD-SEC-795 (review #596): `env -f F` (uutils env) nạp biến từ tệp guard không đọc, và `-f` không ăn giá trị nên
    `env -f /dev/null <lệnh>` từng đọc tên lệnh là `/dev/null` — cho qua mọi lệnh. Nay chặn BUDGET."""

    BUDGET = (
        "env -f /dev/null git push --force origin main",
        "env -f /dev/null touch MARK_A",
        "env -f vars git diff",
        "env --file=vars git diff",
        "env --fi vars git diff",
        "env -if vars git diff",
        "env -i -f vars git diff",
        "env -fvars git diff",
        "nice env -f vars git diff",
    )
    ALLOW = (
        "env -i git status",
        "env -u X git status",
        "env FOO=1 python3 x.py",
        "git log -f x",
        # AUD-SEC-797: gỡ biến chạy lệnh dạng dính/viết tắt
        "env -uLESSOPEN less f",
        "env -iuLESSOPEN less f",
        "env --uns=LESSOPEN less f",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_env_file_is_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_env_without_file_still_runs(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)


class GuardFunctionKeywordTest(unittest.TestCase):
    """AUD-SEC-611 (T-3722): `function TÊN { … }` — `_strip_prefixes` bỏ `{`/`}` nhưng không bỏ `function TÊN`, nên argv của
    lệnh đầu thân hàm bắt đầu bằng `function` và mọi luật theo tên lệnh bỏ qua nó (`function g { rm -rf /; }; g`). Dạng
    `g() { … }` đã được chặn vì `()` tách lệnh."""

    DENY = (
        "function g { git push origin feat/me --force; }; g",
        "function g { git push origin feat/me --force; }",
        "function  g   {   git push origin feat/me --force ; } ; g",
        "function g { rm -rf /; }; g",
        "function g { git reset --hard; }; g",
        "function g { function h { git push origin feat/me --force; }; h; }; g",
        "echo a; function g { git push origin feat/me --force; }; g",
        "g() { git push origin feat/me --force; }; g",
        # review #517 F1: lệnh đầu thân là gán biến/`HOME=`/`for` — bộ đọc theo từ khoá mới thấy được nếu `function TÊN` đọc như `TÊN ()`
        "function g { d=/; rm -rf $d; }; g",
        "function g { c=push; git $c origin feat/me --force; }; g",
        "function g { local d=/; rm -rf $d; }; g",
        "function g if d=/; then rm -rf $d; fi; g",
        "function g { function h { d=/; rm -rf $d; }; h; }; g",
        # F2: `for|select TÊN do LỆNH` (không `in`, không `;`)
        "set -- 1; for x do git push origin feat/me --force; done",
        "set -- a; select x do git push origin feat/me --force; break; done",
        "function g { for x do git push origin feat/me --force; done; }; g 1",
        "bash -c 'for x do git push origin feat/me --force; done' _ 1",
        # F3: commit trong thân hàm sau khi ghi file
        "function g { git commit -qam 'fix: x'; }; echo x >> README.md; g",
    )
    # (lệnh, mã) — HOME/gán vào file được bảo vệ chặn bằng HOOK_BYPASS như dạng `g() { … }`
    PROTECTED = (
        "function g { t=.claude/settings.json; cp /tmp/x $t; }; g",
        "function g { HOME=.claude; rm -f ~/settings.json; }; g",
        "function g { declare -x HOME=.claude; rm -f ~/settings.json; }; g",
        "function g for d in .claude; do echo x > $d/settings.json; done; g",
    )
    ALLOW = (
        "function g { echo x; }; g",
        "function g { git status; }; g",
        "function ; git status",
        "function",
        "set -- 1; for x do echo $x; done",
        "function g { d=tmp; echo $d; }; g",
        'function g { B=feat/x; git push -u origin "$B"; }; g',
        "echo function g",
        "grep function README.md",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_function_keyword_body_is_scanned_like_a_plain_command(self):
        for cmd in self.DENY:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "RULE_DENY"), res)

    def test_function_keyword_reads_like_name_parens_for_protected_files(self):
        for cmd in self.PROTECTED:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "HOOK_BYPASS"), res)

    def test_function_and_name_parens_forms_decide_the_same(self):
        for cmd in (*self.DENY, *self.PROTECTED, *self.ALLOW):
            if not cmd.startswith("function g {"):
                continue
            twin = "g() {" + cmd[len("function g {") :]
            with self.subTest(cmd=cmd):
                a, b = self.decide(cmd), self.decide(twin)
                self.assertEqual((a["decision"], a.get("code")), (b["decision"], b.get("code")), (cmd, a, b))

    def test_fn_forms_rewrites_keyword_forms_at_command_start_only(self):
        fn = self.g._fn_forms
        self.assertEqual(fn(["function", "g", "{", "ls", "}"]), ["g", "()", "{", "ls", "}"])
        self.assertEqual(fn(["function", "g", "()", "{", "ls"]), ["g", "()", "{", "ls"])  # đã có ngoặc: không thêm
        self.assertEqual(fn(["function", "g", "(", ")", "{"]), ["g", "(", ")", "{"])
        self.assertEqual(fn(["ls", ";", "function", "g", "{"]), ["ls", ";", "g", "()", "{"])
        self.assertEqual(fn(["echo", "function", "g"]), ["echo", "function", "g"])  # đối số, không phải đầu lệnh
        self.assertEqual(fn(["function"]), ["function"])
        self.assertEqual(fn(["function", ";", "ls"]), ["function", ";", "ls"])
        self.assertEqual(fn(["for", "x", "do", "ls", ";", "done"]), ["for", "x", ";", "do", "ls", ";", "done"])
        self.assertEqual(fn(["select", "x", "do", "ls"]), ["select", "x", ";", "do", "ls"])
        self.assertEqual(fn(["for", "x", "in", "a", ";", "do"]), ["for", "x", "in", "a", ";", "do"])  # có `in`: giữ
        self.assertEqual(fn([">", "f", "function", "g"]), [">", "f", "function", "g"])  # đích chuyển hướng
        # review #517 🔴: từ khoá làm ĐỐI SỐ không mở đầu lệnh mới — `function x` sau `do`/`!`/`then` không bị viết lại
        for kw in ("do", "!", "if", "then", "else", "while", "{"):
            with self.subTest(kw=kw):
                argv = ["rm", "-rf", kw, "function", "x", "/"]
                self.assertEqual(fn(argv), argv)
        self.assertEqual(fn(["rm", "-rf", "do", "for", "x", "do", "/"]), ["rm", "-rf", "do", "for", "x", "do", "/"])
        self.assertEqual(
            fn(["if", "!", "function", "g", "{"]), ["if", "!", "g", "()", "{"]
        )  # chuỗi từ khoá ở đầu lệnh: giữ

    # (lệnh, mã): từ khoá ở vị trí đối số không được cắt argv của lệnh có luật (review #517 🔴, đo trên head 1a5c1e42)
    KEYWORD_ARGUMENT = (
        ("rm -rf do function x /", "RULE_DENY"),
        ("rm -rf ! function x /", "RULE_DENY"),
        ("rm -rf then function x /", "RULE_DENY"),
        ("rm -rf do for x do /", "RULE_DENY"),
        ("git push origin do function feat/other --force", "RULE_DENY"),
        ("git clean -e do function . -fdx", "RULE_DENY"),
        ("bash -c 'rm -rf do function x /'", "RULE_DENY"),
        ("rm -f do function x .claude/settings.json", "HOOK_BYPASS"),
        ("echo hi | tee do function x .claude/settings.json", "HOOK_BYPASS"),
        ("chmod 000 do function x .claude/hooks/guard.py", "HOOK_BYPASS"),
    )

    def test_keyword_as_argument_does_not_split_argv(self):
        for cmd, code in self.KEYWORD_ARGUMENT:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", code), res)

    def test_harmless_function_bodies_still_pass(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)

    def test_strip_prefixes_drops_function_keyword_and_name(self):
        strip = self.g._strip_prefixes
        self.assertEqual(strip(["function", "g", "{", "git", "status"]), ["git", "status"])
        self.assertEqual(strip(["function", "a", "function", "b", "{", "ls"]), ["ls"])
        self.assertEqual(strip(["function"]), ["function"])  # một mình: không có tên để bỏ


class GuardAssignRedirectTest(unittest.TestCase):
    """AUD-SEC-780 (T-3790): lệnh chỉ có gán + chuyển hướng vẫn gán trong shell (`>o d=/`), nên `_record_assigns` phải bỏ
    chuyển hướng (cả fd đứng trước) trước khi xét gán — trước đây cả dòng cho qua."""

    DENY = (
        ">o d=/; rm -rf $d",
        "d=/ >o; rm -rf $d",
        ">o export d=/; rm -rf $d",
        ">o c=push; git $c origin feat/me --force",
    )
    # fd đứng trước chuyển hướng (token không biết `2>o` hay `2 >o` — lệnh `2`, không gán) và đích bị cắt (che từ lệnh
    # có thể theo sau) trong lệnh chỉ có gán: BUDGET (review T-3790 A1/A2)
    BUDGET = (
        "2>o d=/; rm -rf $d",
        "d=/ 2>&1; rm -rf $d",
        "{fd}>o d=/; rm -rf $d",
        "d=.autopilot; d=x 2 >/dev/null; rm -rf $d",
        "d=.claude; d=x 2 >/dev/null; rm -rf $d",
        "b=main; b=feat/me 2 >/dev/null; git push origin :$b",
        "d=.autopilot >$(echo /dev/null); rm -rf $d",
        "d=.autopilot > >(cat); rm -rf $d",
        "d=.autopilot < <(true); rm -rf $d",
    )
    ALLOW = (
        "d=build >o; rm -rf $d",
        "x=1 >log; echo $x",
        ">o",
        'out=$(git status 2>&1); echo "$out"',
        "git status 2>/dev/null",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "", "XT_GUARD_PHASE": ""}))

    def decide(self, cmd: str) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT), str(ROOT)))

    def test_assignment_with_redirect_is_recorded(self):
        for cmd in self.DENY:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "RULE_DENY"), res)

    def test_ambiguous_fd_or_cut_target_is_budget(self):
        for cmd in self.BUDGET:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd)
                self.assertEqual((res["decision"], res.get("code")), ("deny", "BUDGET"), res)

    def test_harmless_assignment_with_redirect_still_runs(self):
        for cmd in self.ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)["decision"], "", cmd)

    def test_record_assigns_ignores_redirect_only_command(self):
        env: dict = {}
        self.g._record_assigns([">", "o"], env)
        self.assertEqual(env, {})
        self.g._record_assigns([">", "o", "d=/"], env)
        self.assertEqual(env, {"d": "/"})
        self.g._record_assigns(["git", "status", "2", ">", "o"], env)  # không chỉ có gán: không BUDGET
        with self.assertRaises(self.g.ScanTooComplex):
            self.g._record_assigns(["2", ">", "o", "d=x"], env)


class GuardRemoteDeleteTest(unittest.TestCase):
    """AUD-SEC-551 (D-407): xoá nhánh/tag remote KHÁC nhánh hiện tại của phiên và viết lại mọi ref (`filter-branch
    --all`, `filter-repo`) thuộc nhóm máy chặn (không đảo ngược, ADR-0018) — xoá được nhánh người khác và lời từ chối
    NO-GO chỉ nằm trên nhánh chưa có PR khỏi neo `release-sign` (D-406). Xoá đúng nhánh hiện tại (`symbolic-ref` ở thư
    mục lệnh, như luật push nhánh chính) vẫn cho; `fetch --prune` chỉ xoá ref theo dõi cục bộ."""

    BRANCH = "feat/me"

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        clean = {k: v for k, v in os.environ.items() if not re.fullmatch(r"GIT_CONFIG(_\w+)?", k)}
        self.enterContext(mock.patch.dict(os.environ, {**clean, "XT_GUARD_POLICY": ""}, clear=True))
        self.root = self.repo(self.BRANCH)

    def repo(self, branch: str) -> Path:
        path = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        # origin = repo `o/r`: `gh api … repos/o/r/git/refs/<nhánh phiên>` là repo của phiên (AUD-SEC-560)
        for args in (("init", "-q", "-b", branch), ("remote", "add", "origin", "https://example.invalid/o/r.git")):
            subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)
        return path

    def out(self, cmd: str, cwd: Path | None = None) -> dict:
        return self.g.apply_policy(self.g.bash_decision(cmd, str(self.root), str(cwd or self.root)))

    def assert_deleted(self, cmd: str, cwd: Path | None = None) -> None:
        res = self.out(cmd, cwd)
        self.assertEqual((res["decision"], res.get("code")), ("deny", "REMOTE_DELETE"), (cmd, res))
        self.assertIn("không phải của phiên", str(res["reason"]), cmd)
        self.assertIn("D-407", str(res["reason"]), cmd)

    def assert_allowed(self, cmd: str, cwd: Path | None = None) -> None:
        res = self.out(cmd, cwd)
        self.assertEqual(res["decision"], "", (cmd, res))

    def test_push_delete_other_ref_denied(self):
        for cmd in (
            "git push origin --delete other",
            "git push origin -d other",
            "git push -d origin other",
            "git push origin --del other",  # viết tắt tuỳ chọn dài (git nhận)
            "git push origin -ud other",
            "git push origin --delete refs/heads/other",
            "git push origin --delete refs/tags/v1.0.0",
            "git push origin --delete v1.0.0",
            "git push origin --delete feat/me other",  # một trong các đích không phải của phiên
            "git push origin :other",
            "git push origin :refs/heads/other",
            "git push origin :refs/tags/v1.0.0",
            "git push origin feat/me :other",
            "git push origin -- :other",
            "git push origin --delete other 2>&1",
            "git push origin --delete '>' other",  # `>` trong nháy là tên ref hợp lệ — hai cách đọc, lấy chặt
            "git push origin --delete other >log.txt",  # đích chuyển hướng là tên ref được: chặt
            "git push --prune origin",
            "git push origin --prune refs/heads/feat/me",
            "git push --pru origin",
            "git push --prune origin 'refs/heads/*:refs/heads/*'",
            "bash -c 'git push origin --delete other'",
            "env X=1 git push origin --delete other",
            "git -c alias.x=push x origin --delete other",
            "git -c 'alias.x=push origin --delete' x other",
            "B=other; git push origin --delete $B",
            "git push origin --delete $(echo other)",
            "git push origin --delete 'other$'",  # `$` chữ trong tên ref: không phải biến
            'git push origin --delete "$(echo other)"',
            "gh api -X DELETE repos/o/r/git/refs/heads/other",
            "gh api --method DELETE repos/o/r/git/refs/tags/v1.0.0",
            "gh api --method=DELETE /repos/o/r/git/refs/heads/other",
            "gh api -XDELETE https://api.github.com/repos/o/r/git/refs/heads/other",
            "gh api -X DELETE repos/o/r/git/refs/heads%2Fother",
            "gh api -X DELETE repos/{owner}/{repo}/git/refs/heads/other",
            "bash -c 'gh api -X DELETE repos/o/r/git/refs/heads/other'",
            "gh api graphql -f query='mutation { deleteRef(input: {refId: \"x\"}) { clientMutationId } }'",
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)

    def test_graphql_update_refs_denied(self):
        """AUD-SEC-622: graphql `updateRefs` (`afterOid` 0…0 = xoá ref, `force: true` = ghi đè; ref/oid có thể qua biến
        `-F`) và `updateRef` (`force`, AUD-SEC-562) → REMOTE_DELETE như `deleteRef` — không đọc đích, chặn mọi dạng (chặt),
        cả khi phiên đứng ở nhánh được nêu; truy vấn đọc ref và chữ `updateRefs` ngoài `gh api graphql` vẫn qua."""
        zero = "0" * 40
        upd = 'mutation {{ updateRefs(input: {{repositoryId: "R", refUpdates: [{{{}}}]}}) {{ clientMutationId }} }}'
        q = "gh api graphql -f query='" + upd + "'"
        drop = q.format(f'name: "refs/heads/other", afterOid: "{zero}"')
        var = q.format("name: $n, afterOid: $o").replace("mutation {", "mutation($n: GitRefname!, $o: GitObjectID!) {")
        one = 'mutation { updateRef(input: {refId: "x", oid: "abc", force: true}) { ref { name } } }'
        other = self.repo("other")
        for cmd, cwd in (
            (drop, None),
            (q.format(f'name: "refs/heads/main", afterOid: "{zero}"'), None),
            (q.format(f'name: "refs/tags/v1.0.0", afterOid: "{zero}"'), None),
            (q.format('name: "refs/heads/other", afterOid: "abc", force: true'), None),
            (drop, other),  # đích đọc không chắc: chặt
            (f"{var} -F n=refs/heads/other -F o={zero}", None),
            (
                drop.replace("api graphql", "api /graphql")
                + " -H 'Accept: application/vnd.github.update-refs-preview'",
                None,
            ),
            ("bash -c " + shlex.quote(drop), None),
            (f"gh api graphql -f query='{one}'", None),
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd, cwd)
        refs = 'query { repository(owner: "o", name: "r") { refs(refPrefix: "refs/heads/", first: 5) { totalCount } } }'
        for cmd in (
            f"gh api graphql -f query='{refs}'",
            "gh api graphql -f query='query { updateRefsCount }'",  # tên khác — ranh giới từ
            "grep -n updateRefs .claude/hooks/guard.py",
            "gh api repos/o/r/git/refs/heads/other",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        cases = [drop, "gh api graphql -f query='query { viewer { login } }'"] * 6
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            got = list(pool.map(lambda c: self.out(c)["decision"], cases))
        self.assertEqual(got, ["deny", ""] * 6)

    def test_filter_rewrite_all_refs_denied(self):
        for cmd in (
            "git filter-branch -- --all",
            "git filter-branch --msg-filter cat -- --all",
            "git filter-branch --tag-name-filter cat -- --branches --tags",
            "git filter-branch --msg-filter cat -- --remotes=origin",
            "git filter-branch --msg-filter cat -- --glob=refs/heads/*",
            "git filter-branch --msg-filter cat main feat/me",
            "git filter-branch -f --msg-filter cat HEAD --all",
            "git filter-branch --msg-filter cat -- main...feat/me",
            "git filter-branch --msg-filter cat -- --stdin",
            "git -C . filter-branch -- --all",
            "bash -c 'git filter-branch -- --all'",
            "git -c alias.fb=filter-branch fb -- --all",
            "git filter-repo --path x",
            "git filter-repo --invert-paths --path secrets.txt",
            "git filter-repo --analyze",
            "git-filter-repo --path x",
            "/usr/local/bin/git-filter-repo --path x",
            "git -c alias.filter-repo=status filter-repo --path x",  # git chạy `git-filter-repo` trước alias
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)
        for cmd in ("echo --all | xargs git filter-branch --msg-filter cat --", "echo x | xargs git push origin -d"):
            res = self.out(cmd)  # đối số từ stdin thêm được `--all`/đích: không biết → chặn
            self.assertEqual((res["decision"], res.get("code")), ("deny", "UNRESOLVED_TARGET"), (cmd, res))

    def test_own_branch_and_local_prune_allowed(self):
        for cmd in (
            "git push origin --delete feat/me",
            "git push origin -d feat/me",
            "git push origin --delete refs/heads/feat/me",
            "git push origin :feat/me",
            "git push origin :refs/heads/feat/me",
            "git push origin --delete HEAD",
            "git push origin --delete @",
            "git push origin --delete $(git branch --show-current)",
            'git push origin --delete "$(git branch --show-current)"',
            "git push origin --delete feat/me 2>&1",
            "git push origin --delete feat/me >/dev/null 2>&1",
            "git push origin --delete feat/me 2>/dev/null | tail -3",
            "git push origin HEAD",
            "git push -u origin feat/me",
            "git push origin other",  # đẩy (không xoá) nhánh khác: như cũ
            "git push origin --no-prune",
            "git fetch --prune",
            "git fetch origin --prune",
            "git fetch --all --prune",
            "git fetch -p",
            "git pull --prune",
            "git remote prune origin",
            "git branch -d other",
            "git tag -d v1.0.0",
            "gh api -X DELETE repos/o/r/git/refs/heads/feat/me",
            "gh api repos/o/r/git/refs/heads/other",
            "gh api -X DELETE repos/o/r/issues/comments/1",
            "gh api graphql -f query='query { viewer { login } }'",
            "git filter-branch --msg-filter cat HEAD",
            "git filter-branch --msg-filter cat -- HEAD~3..HEAD",
            "git filter-branch --msg-filter cat -- ^main feat/me",
            "git filter-branch --prune-empty --subdirectory-filter sub HEAD",
            "git filter-branch -f --msg-filter cat",  # không ref: git báo lỗi, không viết lại gì
            "git log --all --branches --tags",
            "git rev-list --all",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_plumbing_push_denied(self):
        """AUD-SEC-621: `send-pack`/`http-push` không qua luật `git push` (force, `:ref`, `--mirror`, `--all`, nhánh
        chính, `--stdin`) và không chạy hook pre-push → deny mọi dạng, kể cả đích là nhánh của phiên; chỉ `-h` trần qua."""
        for cmd in (
            "git send-pack git@github.com:o/r.git :refs/heads/other",
            "git send-pack --mirror git@github.com:o/r.git",
            "git send-pack --force git@github.com:o/r.git HEAD:main",
            "git send-pack git@github.com:o/r.git +HEAD:main",
            "git send-pack git@github.com:o/r.git HEAD:main",
            "git send-pack --all git@github.com:o/r.git",
            "git send-pack ssh://git@github.com/o/r.git :main",
            "git send-pack /srv/git/r.git :refs/heads/other",
            "git send-pack --stdin /srv/git/r.git",
            "git send-pack /srv/git/r.git feat/me",  # nhánh của phiên: vẫn không có pre-push
            "git send-pack -h /srv/git/r.git --all",
            "git -C . send-pack --force /srv/git/r.git main",
            "bash -c 'git send-pack --force /srv/git/r.git main'",
            "git -c alias.sp=send-pack sp --all /srv/git/r.git",
            "git-send-pack --all /srv/git/r.git",
            "/usr/lib/git-core/git-send-pack --all /srv/git/r.git",
            "git http-push --force https://example.invalid/r.git main",
            "git http-push -D https://example.invalid/r.git other",
            "git-http-push --all https://example.invalid/r.git",
            "git -c alias.http-push=status http-push --all https://example.invalid/r.git",  # git chạy `git-http-push` trước alias
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)
        for cmd in ("git send-pack -h", "git http-push -h", "git help send-pack", "git push origin feat/me"):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_remote_helper_denied(self):
        """Review AUD-SEC-621: remote helper chạy thẳng (`git remote-<x>`, `git-remote-<x>` — `remote-https` của
        remote-curl, helper riêng trong PATH) đọc `push <refspec>` từ stdin: không qua luật `git push`, không chạy
        pre-push → deny mọi dạng, kể cả `-h`/`--help` (helper đọc `-h` là tên remote; alias `x = remote-https --help`
        chạy helper). Tên so sau casefold: FS không phân biệt hoa thường chạy `git-HTTP-PUSH` thành `git-http-push`."""
        url = "https://github.com/o/r.git"
        for cmd in (
            f"printf 'push +HEAD:refs/heads/main\\n\\n' | git remote-https origin {url}",
            f"printf 'push :refs/heads/other\\n\\n' | git remote-https origin {url}",
            f"git remote-https origin {url} <<< 'push +HEAD:refs/heads/main'",
            f"git-remote-https origin {url} < cmds.txt",
            f"/usr/lib/git-core/git-remote-https origin {url} < cmds.txt",
            "git remote-http origin http://h/r.git < cmds.txt",
            "git remote-ftp origin ftp://h/r.git < cmds.txt",
            "git remote-ftps origin ftps://h/r.git < cmds.txt",
            f"git -c alias.rh=remote-https rh origin {url} < cmds.txt",
            f"git -c alias.remote-https=status remote-https origin {url} < cmds.txt",  # lệnh ngoài chạy trước alias
            f"git -C . remote-https origin {url} < cmds.txt",
            f"env git remote-https origin {url} < cmds.txt",
            f"bash -c 'git remote-https origin {url} < cmds.txt'",
            "git remote-ext origin 'ssh h git-receive-pack r.git'",
            "git remote-fd 0",
            "git remote-gcrypt origin gcrypt::/srv/r.git < cmds.txt",
            "git-remote-codecommit origin codecommit://r < cmds.txt",
            "git remote-https -h",
            "git remote-https --help",
            f"git REMOTE-HTTPS origin {url} < cmds.txt",
            f"GIT-REMOTE-HTTPS origin {url} < cmds.txt",
            "git HTTP-PUSH --force https://example.invalid/r.git main",
            "/usr/lib/git-core/Git-Http-Push --all https://example.invalid/r.git",
            "git Send-Pack --all /srv/git/r.git",
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)
        for cmd in ("git remote -v", "git remote get-url origin", "git remote show -n origin", "git help remote-https"):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_plumbing_usage_allowed(self):
        """🟢 review AUD-SEC-621: in cách dùng không đẩy — `-h` đứng đầu và duy nhất (bỏ chuyển hướng; chữ số đứng sát
        chuyển hướng đọc là fd), `--help` chỉ với `send-pack` (lệnh dựng sẵn: git luôn đổi thành `git help`; `git-http-push
        --help` chạy thẳng hay qua alias đọc `--help` là URL — không đọc chắc → chặn)."""
        for cmd in (
            "git send-pack -h 2>&1",
            "git send-pack -h > /dev/null",
            "git send-pack -h 2>/dev/null",
            "git http-push -h 2>/dev/null",
            "git send-pack --help",
            "git-send-pack --help",
            "git-http-push -h 2>&1",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        for cmd in (
            "git http-push --help",
            "git-http-push --help",
            "git send-pack /srv/git/r.git -h",
            "git send-pack -h --all /srv/git/r.git 2>&1",
            "git send-pack --help /srv/git/r.git",
            "git send-pack 2>&1 /srv/git/r.git -h",
            "git send-pack -H",
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)

    def test_current_branch_read_at_command_dir(self):
        """Nhánh hiện tại đọc ở thư mục của lệnh (`cd`, `git -C`) như PUSH_MAIN; không biết (không phải repo, detached)
        → mọi đích xoá là không phải của phiên (chặt)."""
        other = self.repo("other")
        plain = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.assert_allowed("git push origin --delete other", other)
        self.assert_allowed(f"cd {other} && git push origin --delete other")
        self.assert_allowed(f"git -C {other} push origin --delete other")
        self.assert_deleted(f"git -C {other} push origin --delete feat/me")
        self.assert_deleted(f"cd {plain} && git push origin --delete feat/me")
        self.assert_deleted("git push origin --delete feat/me", plain)
        self.assert_deleted("git push origin :HEAD", plain)
        main = self.repo("main")
        res = self.out("git push origin --delete main", main)  # nhánh chính: luật cũ (lý do riêng) vẫn chặn
        self.assertEqual(res["decision"], "deny", res)
        self.assertIn("xoá nhánh chính trên remote", str(res["reason"]))
        self.assertEqual(self.out("git push --mirror origin")["decision"], "deny")
        self.assertEqual(self.out("git push origin +:other")["decision"], "deny")

    def test_strict_build_phase_and_concurrency(self):
        """Không nới ở strict hay pha build; quyết định song song (luồng) bằng quyết định tuần tự."""
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "strict"}):
            self.assertEqual(self.g.bash_decision("git push origin --delete other", str(self.root))["decision"], "deny")
        with patch_used(self.g, "build_phase", return_value=True):
            self.assert_deleted("git push origin --delete other")
            self.assert_deleted("git filter-branch -- --all")
            self.assert_deleted("git send-pack /srv/git/r.git feat/me")
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "strict"}):
            self.assertEqual(self.g.bash_decision("git send-pack --all /srv/r.git", str(self.root))["decision"], "deny")
        import concurrent.futures

        other = self.repo("other")
        cases = [
            ("git push origin --delete other", self.root),
            ("git push origin --delete other", other),
            ("git push origin :feat/me", self.root),
            ("git push origin :feat/me", other),
            ("git send-pack /srv/git/r.git feat/me", self.root),
            ("git send-pack -h", other),
        ] * 6
        want = [self.out(c, d)["decision"] for c, d in cases]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            got = list(pool.map(lambda cd: self.out(*cd)["decision"], cases))
        self.assertEqual(got, want)
        self.assertEqual(want[:6], ["deny", "", "", "deny", "deny", ""])

    def test_reason_code_marker(self):
        self.assertEqual(self.g.reason_code("deny", f"x {self.g.REF_DESTROY_MARK} y"), "REMOTE_DELETE")
        self.assertEqual(self.g._session_ref("refs/heads/feat/me", "feat/me"), True)
        self.assertEqual(self.g._session_ref("heads/feat/me", "feat/me"), True)
        self.assertEqual(self.g._session_ref("refs/tags/feat/me", "feat/me"), False)
        self.assertEqual(self.g._session_ref("HEAD", ""), False)
        self.assertEqual(self.g._session_ref("feat/me", ""), False)

    def test_digit_short_flag_cluster(self):
        """AUD-SEC-556/557 (review #485): cụm cờ ngắn có chữ số (`-4`/`-6` của push là IPv4/IPv6, `-2`/`-3` của
        checkout là `--ours`/`--theirs`) vẫn mang cờ chữ: `-4d` = `-4 -d`, `-4f` = `-4 -f` — git thật xoá/ghi đè nhánh.
        Chữ số sau cờ ăn giá trị dính liền là giá trị (`-bfix2`, `-o4d`), không phải cờ."""
        for cmd in (
            "git push -4d origin other",
            "git push -6d origin other",
            "git push origin -q4d other",
            "git push origin -d4 other",
            "git push origin -dq4 other",
            "git push -46d origin refs/tags/v1.0.0",
            "bash -c 'git push -4d origin other'",
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)
        for cmd in (
            "git push -4f origin other",
            "git push -6f origin other",
            "git push origin -f4 HEAD",
            "git push -q6f origin feat/me",
            "git checkout -2f -- x",
            "git checkout -3f",
            "git switch -1f other",
            "git clean -1f",
            "git branch -1D main",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.out(cmd)["decision"], "deny", cmd)
        for cmd in (
            "git push -4d origin feat/me",  # nhánh của chính phiên: như `-d`
            "git push -4 origin HEAD",
            "git push -6 -u origin feat/me",
            "git push -o4d origin other",  # `-o` ăn giá trị dính liền: push-option `4d`, không xoá
            "git log -n5",
            "git log -5",
            "git diff -U3",
            "git checkout -bfix2",  # `-b` ăn giá trị: nhánh mới `fix2`, không `-f`
            "git checkout -Bfeat2 origin/x",
            "git switch -cfix2",
            "git switch -Cfeat2",
            "git clean -e1f -n",  # mẫu loại trừ `1f`, chạy thử
            "git restore --staged -s1W src",  # nguồn `1W`, chỉ ghi index
            "git branch -ufd2 main",  # upstream `fd2`, không xoá
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        # `-s1W .`: nguồn `1W`, không phải `-W` — không bị đọc là vứt cả cây; chỉ mục cả cây từ rev khác HEAD là bước
        # đệm hạ cấp hàng rào (`git restore <tệp>` sau đó lấy bản cũ — AUD-SEC-988) → HOOK_BYPASS
        d = self.out("git restore --staged -s1W .")
        self.assertNotIn("vứt toàn bộ", str(d.get("reason")))
        self.assertEqual((d["decision"], d.get("code")), ("deny", "HOOK_BYPASS"))
        import concurrent.futures

        cases = ["git push -4d origin other", "git push -4d origin feat/me", "git push -6f origin x"] * 6
        want = [self.out(c)["decision"] for c in cases]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(list(pool.map(lambda c: self.out(c)["decision"], cases)), want)
        self.assertEqual(want[:3], ["deny", "", "deny"])

    def test_short_flags_parse(self):
        """`_short_flags`: chữ cờ của mọi cụm `-[A-Za-z0-9]+`; cụm chỉ chữ giữ cách đọc cũ (mọi chữ là cờ); cụm có chữ
        số dừng sau chữ thuộc `valued` (cờ ăn giá trị dính liền)."""
        sf = self.g._short_flags
        self.assertEqual(sf(["-4d", "-q6", "-d4", "-46", "--delete", "-", "-x.y", "x"]), "dqd")
        self.assertEqual(sf(["-bfix2", "-bfeat"], "bB"), "bbfeat")
        self.assertEqual(sf(["-q4ob5d", "-4"], "o"), "qo")
        self.assertEqual(sf([]), "")

    def test_gh_pr_close_delete_branch_denied(self):
        """AUD-SEC-558 (review #485): `gh pr close … --delete-branch|-d` xoá nhánh head của PR trên remote — guard không
        biết head của PR (như graphql `deleteRef`) → REMOTE_DELETE ở mọi vị trí cờ, số hay URL PR; đóng PR không xoá
        nhánh theo luật cũ."""
        for cmd in (
            "gh pr close 12 --delete-branch",
            "gh pr close 12 -d",
            "gh pr close -d 12",
            "gh pr close --delete-branch https://github.com/o/r/pull/12",
            "gh pr close feat/other -d",
            "gh pr close -d",  # PR của nhánh hiện tại: head do gh giải, không phải guard
            "gh pr close 12 -dc xong",
            "gh pr close 12 --comment xong --delete-branch",
            "gh pr close 12 --delete-branch=true",
            "gh pr close 12 -d=1",
            "gh pr close 12 -cd",  # cụm chỉ chữ: mọi chữ là cờ (chặt — pflag đọc là bình luận `d`)
            "gh -R o/r pr close 12 -d",
            "gh --repo=o/r pr close 12 --delete-branch",
            "gh pr -R o/r close 12 -d",
            "bash -c 'gh pr close 12 -d'",
            "env X=1 gh pr close 12 -d",
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)
        for cmd in (
            "gh pr close 12",
            "gh pr close 12 --comment xong",
            "gh pr close 12 -c -d",  # `-c` ăn token kế (pflag): bình luận `-d`, không xoá
            "gh pr close 12 --comment --delete-branch",
            "gh pr close 12 -c5d",  # cụm có chữ số dừng sau `-c`: bình luận `5d`
            "gh pr close 12 --comment=-d",
            "gh pr view 12 -c",
            "gh pr list --state closed",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "strict"}):
            self.assertEqual(self.g.bash_decision("gh pr close 12 -d", str(self.root))["decision"], "deny")

    def test_gh_pr_close_attached_value_cluster(self):
        """AUD-SEC-566 (review #486): cụm pflag mà giá trị dính liền chứa ký tự ngoài chữ/số (`-dRo/r`, `-dc.`) từng lọt
        vì chỉ cụm `-[A-Za-z0-9]+` được đọc. Chữ cờ đọc lần lượt tới chữ ăn giá trị đầu tiên (`c`, `R`) hay `=`; `d`
        trước điểm đó là xoá nhánh, phần sau là giá trị."""
        for cmd in (
            "gh pr close 12 -dRo/r",
            "gh pr close 12 -dc.",
            "gh pr close 12 -dc'x y'",
            "gh pr close 12 -dc=x",
            "gh pr close 12 -Ro/r -d",
            "gh pr close 12 -4dRo/r",
            "gh pr -R o/r close 12 -dc-",
        ):
            with self.subTest(cmd):
                self.assert_deleted(cmd)
        for cmd in (
            "gh pr close 12 -Ro/r",
            "gh pr close 12 -Ro/r-d",  # `-R` ăn phần sau: repo `o/r-d`
            "gh pr close 12 -c.d",  # bình luận `.d`
            "gh pr close 12 -c=-d",  # bình luận `-d`
            "gh pr close 12 -c'x -d'",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)


class GuardAppendParallelTest(unittest.TestCase):
    """T-3564 (D-217): AUD-SEC-125 — gán `TÊN+=v` là phép gán của bash (`X+=1 rm -rf /` chạy rm), không phải tên lệnh;
    giá trị nối vào giá trị cũ guard không biết. AUD-SEC-121 — `parallel ::: '<lệnh>'` không mẫu lệnh chạy mỗi đối số
    như dòng lệnh shell. Chạy đồng thời: không áp dụng (không thêm trạng thái dùng chung giữa các quyết định)."""

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()

    def setUp(self):
        clean = {k: v for k, v in os.environ.items() if not re.fullmatch(r"GIT_CONFIG(_\w+)?", k)}
        self.enterContext(mock.patch.dict(os.environ, clean, clear=True))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.root)], check=True, capture_output=True)

    def verdict(self, cmd: str) -> tuple:
        res = self.g.apply_policy(self.g.bash_decision(cmd, str(self.root)))
        return res["decision"], res["code"]

    def assert_denied(self, cmd: str, code: str = "") -> None:
        got = self.verdict(cmd)
        self.assertEqual(got[0], "deny", (cmd, got))
        if code:
            self.assertEqual(got[1], code, cmd)

    def assert_allowed(self, cmd: str) -> None:
        self.assertEqual(self.verdict(cmd)[0], "", cmd)

    def test_guard_assign_append_denied(self):
        for cmd in (
            "X+=1 rm -rf /",
            "X+=1 git push --force origin main",
            "A=1 B+=2 git reset --hard HEAD~1",
            "X+=1 sudo ls",
            "A+=x B=1 rm -rf ~",
            "PATH+=:/x rm -rf /",
            "c=r; c+=m; $c -rf /",
            "if true; then X+=1 rm -rf ~; fi",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd)
        self.assertEqual(self.g.normalize(["X+=1", "A=2", "rm", "-rf", "/"])[:1], ["rm"])

    def test_guard_assign_append_git_config(self):
        """Giá trị `TÊN+=v` không biết: khoá/giá trị cấu hình git một lần nối thêm → đường fail-closed của khoá chạy lệnh."""
        for cmd in (
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0+=core.fsmonitor GIT_CONFIG_VALUE_0=./x.sh git status",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0+=core.fsmonitor GIT_CONFIG_VALUE_0=true git status",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0+=false git status",
            "GIT_CONFIG_PARAMETERS+=\"'core.fsmonitor=./x.sh'\" git status",
            "GIT_CONFIG_PARAMETERS+=\" 'core.fsmonitor=./x.sh'\" git status",
            "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0+=core.fsmonitor GIT_CONFIG_VALUE_0=./x.sh; git status",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0+=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x",
            "CLAUDE_CODE_SIMPLE+=1 claude -p x",
            "AIDER_YES_ALWAYS+=1 aider",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd, "HOOK_BYPASS")
        self.assert_denied(
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.st GIT_CONFIG_VALUE_0+='!rm -rf /' git st", "UNRESOLVED_TARGET"
        )
        self.assertTrue(self.g._commit_hooks_path(["GIT_CONFIG_KEY_0+=core.hooksPath", "git", "commit"]))
        self.assertEqual(self.g._env_assigns(["A+=1", "B=2", "ls"]), ["A", "B"])
        self.assertEqual(self.g._assign_values(["A+=1", "B=2"]), {"A": "${A}1", "B": "2"})
        env: dict = {}
        self.g._record_assigns(["X+=a"], env)
        self.assertEqual(env, {})  # giá trị cũ không biết → không ghi
        self.g._record_assigns(["X=r"], env)
        self.g._record_assigns(["export", "X+=m"], env)
        self.assertEqual(env, {"X": "rm"})
        for cmd in ("GIT_CONFIG_PARAMETERS+=\" 'user.name=x'\" git status", "GIT_CONFIG_KEY_0+=user.name git status"):
            with self.subTest(cmd):  # lý do nói đúng điều guard không biết (rà trước T-3564 🟢6)
                why = self.g.bash_decision(cmd, str(self.root))["reason"]
                self.assertIn("nối thêm", why)
                self.assertNotIn("chạy lệnh ngầm", why)
        raw = self.g.bash_decision("DOCKER_HOST+=ssh://h docker ps", str(self.root))
        self.assertEqual(raw["decision"], "ask", raw)  # đích daemon không biết: hỏi (strict) như gán thẳng

    def test_guard_assign_append_allowed(self):
        for cmd in (
            "X+=1 ls",
            "PATH+=:/x make",
            "CFLAGS+=-O2 make",
            "export PATH+=:/x; make",
            "X=a; X+=b; echo $X",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0+=x git status",
            "a+=(x y); echo ${a[@]}",
        ):
            with self.subTest(cmd):
                self.assert_allowed(cmd)

    def test_guard_parallel_args_denied(self):
        for cmd in (
            'parallel ::: "rm -rf /"',
            'parallel ::: "rm -rf /" "ls"',
            'parallel ::: "git push --force origin main"',
            'parallel -j2 ::: "git reset --hard HEAD~1"',
            'parallel -j 2 -k ::: "rm -rf ~"',
            'parallel --jobs=2 --tag ::: "rm -rf /"',
            'parallel -kj 4 ::: "rm -rf /"',
            'parallel -- ::: "rm -rf /"',
            'parallel --la-option-moi x ::: "rm -rf /"',
            'parallel -kZ x ::: "rm -rf /"',
            'parallel ::: echo ::: "a; rm -rf /"',
            'parallel ::: "echo a" :::+ "; rm -rf /"',
            'parallel --arg-sep ,, ,, "rm -rf /"',
            'parallel --argsep=@@ @@ "rm -rf /"',
            'nohup parallel ::: "git reset --hard HEAD~1"',
            # nhóm `:::` rỗng: GNU parallel thay nguồn rỗng bằng "" và vẫn chạy nhóm kia (rà trước T-3564 🟢1)
            "parallel ::: 'rm -rf /' :::",
            "parallel ::: ::: 'rm -rf /'",
            "parallel --link ::: 'rm -rf /' :::",
            # tuỳ chọn lạ ăn giá trị đứng trước tuỳ chọn đã biết: giá trị không phải mẫu lệnh (rà trước T-3564 🟢2)
            "parallel --er v -k ::: 'rm -rf /'",
            "parallel --memsuspend 2G -j4 ::: 'rm -rf /' ls",
            "parallel --maxargs 1 -k ::: 'git reset --hard HEAD~1'",
            "parallel --tmpd /tmp -k ::: 'rm -rf /'",
            # đọc tệp kèm nhóm `:::` thấy được: nhóm tệp coi như "", vẫn quét nhóm thấy được (rà trước T-3564)
            "parallel ::: 'rm -rf /' :::: cmds.txt",
            "parallel -a cmds.txt ::: 'rm -rf /'",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd)
        many = "parallel " + " ".join(f"::: a{k} b{k}" for k in range(8))
        for cmd in (
            "parallel --arg-s ,, ,, x",
            many,
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd, "UNRESOLVED_TARGET")

    def test_guard_parallel_args_budget(self):
        """AUD-SEC-887 (D-503): dạng trước cho qua nay BUDGET — mọi lệnh parallel/sem, không có dạng hẹp an toàn."""
        for cmd in (
            'parallel ::: "echo a" "ls"',
            "parallel echo ::: a b",
            'parallel echo ::: "rm -rf /"',
            "parallel -j4 'gzip {}' ::: a.log b.log",
            "parallel -k gzip :::: files.txt",
            "parallel ::: ls ::: -l -a",
            "parallel --version",
            "parallel -j",
            "parallel ::: ls :::",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd, "BUDGET")

    def test_guard_parallel_args_from_file_budget(self):
        """Không mẫu lệnh mà lệnh đọc từ tệp (`::::`, `-a`, `--arg-file`): rà trước T-3564 🟠1 cho qua như chạy tệp
        script; AUD-SEC-887 (D-503) → BUDGET."""
        for cmd in (
            "parallel :::: cmds.txt",
            "parallel -a cmds.txt",
            "parallel -j4 :::: jobs.txt",
            "parallel ::: ls :::: cmds.txt",
            "parallel --arg-file=cmds.txt ::: ls",
            "parallel --arg-file-sep ,, ,, cmds.txt",
            "parallel --tmpd /tmp -k :::: cmds.txt",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd, "BUDGET")

    def test_guard_parallel_args_over_cap_with_template(self):
        """Quá 64 tổ hợp mà có thể có mẫu lệnh (tuỳ chọn lạ đứng trước): quét từng token của từng nhóm `:::`, không
        UNRESOLVED_TARGET (review #308); tuỳ chọn GNU parallel bổ sung không còn là tuỳ chọn lạ. Luật cũ không chặn
        thì lớp AUD-SEC-887 (D-503) trả BUDGET."""
        urls = " ".join(f"u{k}" for k in range(1, 66))
        for cmd in (
            "parallel --resume --joblog sweep.log python3 train.py --lr {1} --bs {2} --seed {3}"
            " ::: 0.1 0.01 0.001 0.0001 ::: 16 32 64 128 ::: 1 2 3 4 5",
            f"parallel --resume-failed --joblog j.log -j8 'curl -sO {{}}' ::: {urls}",
            f"parallel --la-option-moi -j8 'curl -sO {{}}' ::: {urls}",
            f"parallel --la-option-moi -j8 echo ::: {urls} :::: more.txt",
            f"parallel --retry-failed --ctag --csv --plain --transfer --memsuspend 1G --group-by 1 --ctagstring x"
            f" echo ::: {urls}",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd, "BUDGET")
        for cmd in (
            "parallel --resume ::: 'rm -rf /'",
            "parallel --unknownopt ::: 'rm -rf /'",
            "parallel --resume-failed ::: 'git reset --hard HEAD~1'",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd)
        for cmd in (
            f"parallel --la-option-moi -j8 echo ::: {urls} 'rm -rf /'",
            f"parallel --la-option-moi x echo ::: {urls} ::: 'git reset --hard HEAD~1'",
        ):
            with self.subTest(cmd):
                self.assert_denied(cmd)
                self.assertNotEqual(self.verdict(cmd)[1], "UNRESOLVED_TARGET", cmd)


if __name__ == "__main__":
    unittest.main()
