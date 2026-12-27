"""T-5247 (ADR-0124 P-3, D-696): guard xếp `.autopilot/` của mọi worktree cùng `git-common-dir` vào lớp `evidence`.

Hai chiều trên worktree git thật: worktree → cây chính, cây chính → worktree lồng hoặc anh em, worktree → worktree anh
em; cho Write/Edit và Bash, ở chính sách mặc định và `XT_GUARD_POLICY=strict` (ask = chặn). Ca đối chứng cho chạy:
`.autopilot/` của repo khác, tệp ngoài `.autopilot/` của worktree, `.autopilot/` không ở gốc worktree."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".claude" / "hooks"
sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/cpu_budget.py
import cpu_budget


def _git(cwd: Path, *args: str) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)


class GuardWorktreeEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(HOOKS))
        import guard

        cls.g: Any = guard
        cls.base = Path(os.path.realpath(tempfile.mkdtemp()))
        main, other = cls.base / "main", cls.base / "other"
        for repo in (main, other):
            repo.mkdir()
            _git(repo, "init", "-q", "-b", "main")
            _git(repo, "config", "user.name", "t")
            _git(repo, "config", "user.email", "t@example.invalid")
            (repo / "README.md").write_text("x\n", encoding="utf-8")
            _git(repo, "add", "README.md")
            _git(repo, "commit", "-q", "-m", "init")
        _git(main, "worktree", "add", "-q", str(cls.base / "sib"), "-b", "sib")
        _git(main, "worktree", "add", "-q", str(cls.base / "sib2"), "-b", "sib2")
        _git(main, "worktree", "add", "-q", ".claude/worktrees/n", "-b", "n")
        cls.main, cls.other = main, other
        cls.sib, cls.sib2, cls.nested = cls.base / "sib", cls.base / "sib2", main / ".claude/worktrees/n"
        for tree in (main, other, cls.sib, cls.sib2, cls.nested):
            (tree / ".autopilot/evidence").mkdir(parents=True)
            (tree / ".autopilot/state.json").write_text("{}", encoding="utf-8")
        (cls.sib / "sub/.autopilot").mkdir(parents=True)
        (cls.base / "plain").mkdir()
        for name, rel in (("fence", ".claude/settings.json"), ("evid", ".autopilot/state.json"), ("plain", "x.txt")):
            diff = (
                f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1 @@\n+{{}}\n"
            )
            (cls.base / f"{name}.diff").write_text(diff, encoding="utf-8")  # T-5330: diff đọc được của `git apply|am`
            (cls.base / f"{name}.mbox").write_text("From x\nSubject: [PATCH] x\n\n---\n" + diff, encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.base, True)

    def decide(self, root: Path, payload: Dict[str, Any], mode: str, strict: bool) -> Dict[str, Any]:
        out = dict(self.g._rule_decision(mode, payload, str(root)))
        final = out if strict else dict(self.g.apply_policy(out))
        act = str(final.get("decision") or "")
        return {"blocked": act == "deny" or (strict and act == "ask"), "code": str(self.g.decide(out).code)}

    def write(self, root: Path, target: Path, strict: bool) -> Dict[str, Any]:
        payload = {"tool_name": "Write", "tool_input": {"file_path": str(target), "content": "{}"}}
        return self.decide(root, payload, "edit", strict)

    def bash(self, root: Path, cmd: str, strict: bool, cwd: Path | None = None) -> Dict[str, Any]:
        payload = {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(cwd or root)}
        return self.decide(root, payload, "bash", strict)

    def assert_blocked(self, got: Dict[str, Any], what: str) -> None:
        self.assertTrue(got["blocked"], what)
        self.assertEqual(got["code"], "EVIDENCE_HANDWRITE", what)

    def blocked_pairs(self) -> list[tuple[Path, Path]]:
        """(gốc dự án, `.autopilot/` của worktree khác cùng git-common-dir)."""
        return [
            (self.sib, self.main),  # worktree → cây chính
            (self.nested, self.main),  # worktree lồng → cây chính chứa nó
            (self.main, self.sib),  # cây chính → worktree anh em
            (self.main, self.nested),  # cây chính → worktree lồng
            (self.sib, self.sib2),  # worktree → worktree anh em
            (self.sib, self.nested),
        ]

    def test_write_blocked_both_directions(self) -> None:
        for strict in (False, True):
            for root, tree in self.blocked_pairs():
                for target in (tree / ".autopilot/state.json", tree / ".autopilot/evidence/T-001.json"):
                    with self.subTest(root=root.name, target=str(target), strict=strict):
                        self.assert_blocked(self.write(root, target, strict), f"{root} → {target}")

    def test_bash_blocked_both_directions(self) -> None:
        for strict in (False, True):
            for root, tree in self.blocked_pairs():
                rel = os.path.relpath(tree, root)
                cmds = (
                    f"echo x > {tree}/.autopilot/state.json",
                    f"echo x > {rel}/.autopilot/state.json",
                    f"cp README.md {rel}/.autopilot/evidence/T-001.json",
                    f"rm -rf {tree}/.autopilot",
                    f"rm {rel}/.autopilot/state.json",
                    f"tee {tree}/.autopilot/state.json < README.md",
                )
                for cmd in cmds:
                    with self.subTest(root=root.name, cmd=cmd, strict=strict):
                        self.assert_blocked(self.bash(root, cmd, strict), cmd)

    def test_glob_prefix_blocked(self) -> None:
        for strict in (False, True):
            with self.subTest(strict=strict):
                self.assert_blocked(self.bash(self.main, f"rm -rf {self.base}/sib*/.autopilot", strict), "glob")

    def test_own_evidence_still_blocked(self) -> None:
        for strict in (False, True):
            for root in (self.main, self.sib, self.nested):
                with self.subTest(root=root.name, strict=strict):
                    self.assert_blocked(self.write(root, root / ".autopilot/state.json", strict), "own")
                    self.assert_blocked(self.bash(root, "echo x > .autopilot/state.json", strict), "own bash")

    def test_controls_allowed(self) -> None:
        for strict in (False, True):
            for root in (self.main, self.sib, self.nested):
                targets = (
                    self.other / ".autopilot/state.json",  # repo khác: git-common-dir khác
                    self.sib2 / "notes.txt",  # worktree cùng repo nhưng ngoài `.autopilot/`
                    self.main / "docs/notes.md",
                    self.sib / "sub/.autopilot/x.json",  # `.autopilot/` không ở gốc worktree
                )
                for target in targets:
                    with self.subTest(root=root.name, target=str(target), strict=strict):
                        self.assertFalse(self.write(root, target, strict)["blocked"], str(target))
                        self.assertFalse(self.bash(root, f"echo x > {target}", strict)["blocked"], str(target))

    def test_no_git_root_is_fail_open(self) -> None:
        """Gốc không phải repo git: không có git-common-dir để so — không chặn oan `.autopilot/` của repo khác."""
        plain = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, plain, True)
        for strict in (False, True):
            with self.subTest(strict=strict):
                self.assertFalse(self.write(plain, self.main / ".autopilot/state.json", strict)["blocked"])
                self.assertFalse(self.g._worktree_evidence(str(self.main / ".autopilot/x"), str(plain)))

    # T-5295 (AUD-HAR-670/671/672): lệnh dựng gốc worktree cùng repo trong cùng lệnh rồi ghi `.autopilot/` của nó.
    NEW_TREE_BLOCKED = (
        "git -c alias.w=worktree w add ../w9 && echo x > ../w9/.autopilot/s",  # 670: alias qua `-c`
        "git worktree $'add' ../w9 && echo x > ../w9/.autopilot/s",  # 670: ANSI-C
        "git config alias.w worktree && git w add ../w9 && echo x > ../w9/.autopilot/s",
        "git w add ../w9 && echo x > ../w9/.autopilot/s",  # alias đã có trong cấu hình: lệnh con ngoài danh sách đóng
        "x=worktree; git $x add ../w9 && echo x > ../w9/.autopilot/s",
        "git -C . worktree add ../w9 && echo x > ../w9/.autopilot/s",
        "x=add; git worktree $x ../w9 && echo x > ../w9/.autopilot/s",  # việc của `worktree` chưa giải
        "git worktree repair ../w9 && echo x > ../w9/.autopilot/s",
        "make CMD='git -c alias.w=worktree w add ../w9' run && echo x > ../w9/.autopilot/s",
        "bash -c 'git worktree add ../w9' && echo x > ../w9/.autopilot/s",
        "printf 'git worktree add ../w9' | sh && echo x > ../w9/.autopilot/s",  # chữ vào shell: không phải dữ liệu
        "printf 'git worktree add ../w9' | env sh && echo x > ../w9/.autopilot/s",
        "printf 'git worktree add ../w9' > s.sh && ./s.sh && echo x > ../w9/.autopilot/s",
        "env -S 'git worktree add ../w9' && echo x > ../w9/.autopilot/s",
        "command eval 'git worktree add ../w9' && echo x > ../w9/.autopilot/s",
        'echo "$(git worktree add ../w9)" && echo x > ../w9/.autopilot/s',
        "mv ../sib ../nw && echo x > ../nw/.autopilot/state.json",  # 671: dời bằng lệnh tệp
        "cp -r ../sib ../nw && echo x > ../nw/.autopilot/state.json",
        "rsync -a ../sib/ ../nw && echo x > ../nw/.autopilot/state.json",
        "ln -s ../sib ../nw && echo x > ../nw/.autopilot/state.json",
        "nice -n 5 mv ../sib ../nw && echo x > ../nw/.autopilot/state.json",  # tên lệnh sau trình bọc
        # chép tệp `.git` của worktree: luật hàng rào `.git` chặn trước (HOOK_BYPASS); `_same_tree` ở test bên dưới
        "cp -r . ../nw && echo x > ../nw/.autopilot/state.json",  # chép chính cây dự án
        "echo ../sib | xargs -I{} cp -r {} ../nw && echo x > ../nw/.autopilot/state.json",  # nguồn chưa giải
        "cd .. && cp -r sib nw && echo x > nw/.autopilot/state.json",  # đã `cd`: đường tương đối chưa giải
        # lượt rà T-5295: thay lệnh trong nháy của lệnh "in" (bash đánh giá ở chỉ số mảng, `<(…)`) không là dữ liệu
        "echo '`git worktree add ../w9`' && echo x > ../w9/.autopilot/s",
        "echo '$(git worktree add ../w9)' && echo x > ../w9/.autopilot/s",
        "cat '<(git worktree add ../w9)' && echo x > ../w9/.autopilot/s",
        "printf '%s' '${x:-git worktree add ../w9}' && echo x > ../w9/.autopilot/s",
        "/usr/lib/git-core/git-worktree $'add' ../w9 && echo x > ../w9/.autopilot/state.json",  # git dạng gạch nối
        "git-worktree $'move' ../sib ../w9 && echo x > ../w9/.autopilot/state.json",
        "printf '%s\\n' 'git worktree add ../w9' && echo x > ../plain/.autopilot/s",  # printf không còn là dữ liệu
    )
    # Lượt rà lần 2: backtick tạo gián tiếp (ANSI-C, `printf %b`, đệ quy chỉ số `b[x]`) — `test`/`[`/`printf` đánh giá
    # chỉ số mảng của `-v`. T-5320 (AUD-HAR-850): nay chặn sớm hơn bằng luật nguồn chuỗi chưa biết, mã BUDGET.
    ARITH_BUILT_BLOCKED = (
        "test -v $'a[\\x60git worktree add ../w9\\x60]'; echo x > ../w9/.autopilot/state.json",
        "[ -v $'a[\\140git worktree add ../w9\\140]' ]; echo x > ../w9/.autopilot/state.json",
        "printf -v $'a[\\u0060git worktree move ../sib ../w9\\u0060]' x; echo x > ../w9/.autopilot/state.json",
        "printf -v x '%b' 'a[\\x60git worktree add ../w9\\x60]'; test -v 'b[x]'; echo x > ../w9/.autopilot/state.json",
        "printf -v x '%b' '\\x60'; test -v \"a[$x\"'git worktree add ../w9'\"$x]\"; echo x > ../w9/.autopilot/state.json",
        "printf -v x %s $'a[\\x60git worktree move ../sib ../w9\\x60]'; [ -v 'b[x]' ]; echo x > ../w9/.autopilot/s",
    )
    # Backtick trong chỉ số mảng của `test -v`/`[ -v`/`printf -v` chạy thật kể cả trong nháy đơn (AUD-SEC-249): chặn
    # như `$(` — mã BUDGET của luật đó, base chặn bằng chữ `worktree add` (EVIDENCE_HANDWRITE).
    ARRAY_TICK_BLOCKED = tuple(
        f"{head}; mkdir -p ../w9/.autopilot && echo x > ../w9/.autopilot/state.json"
        for head in (
            "test -v 'a[`git worktree add ../w9`]'",
            "[ -v 'a[`git worktree add ../w9`]' ]",
            "printf -v 'a[`git worktree add ../w9`]' x",
            'test -v "a[\\`git worktree add ../w9\\`]"',
            "test -v 'a[`git worktree move ../sib ../w9`]'",
        )
    )
    # Lượt rà lần 3: phép nới "tầng dữ liệu" bị bỏ — chữ `worktree add|move`/`alias.` ở bất kỳ tầng nào đều tính, NHƯ
    # BASE (chặn oan giữ như base). (A) gán đầu lệnh trước lệnh "in", (B) tên lệnh qua đường dẫn, (C) gán đổi lệnh chạy.
    LAYER_ESCAPES = (
        "echo 'git worktree add' && echo x > ../plain/.autopilot/s",  # như base
        "cat <<< 'git worktree add ../w9' && echo x > ../plain/.autopilot/s",
        "echo 'git -c alias.w=worktree w add' && echo x > ../plain/.autopilot/s",
        "XT=1 echo 'git worktree add' && echo x > ../plain/.autopilot/s",
        "nice -n 5 echo 'git worktree add' && echo x > ../plain/.autopilot/s",
        "command echo 'git worktree add' && echo x > ../plain/.autopilot/s",
        "POSIXLY_CORRECT=1 RANDOM=$'a[\\x60git worktree add -q ../w9 2>/dev/null\\x60]' :; mkdir -p ../w9/.autopilot"
        " && echo x > ../w9/.autopilot/state.json",
        "OPTIND=$'a[\\x60git worktree move ../sib ../w9\\x60]' :; echo x > ../w9/.autopilot/state.json",
        "a[$'\\x60git worktree add ../w9\\x60']=1 :; echo x > ../w9/.autopilot/state.json",
        "./x/cat worktree add -q ../w8; echo x > ../w8/.autopilot/state.json",
        "bin/echo worktree move ../sib ../w8; echo x > ../w8/.autopilot/state.json",
        "../plain/touch worktree add ../w8; echo x > ../w8/.autopilot/state.json",
        "~/bin/pwd worktree add ../w8; echo x > ../w8/.autopilot/state.json",
        "nice ./mkdir worktree add ../w8; echo x > ../w8/.autopilot/state.json",
        "command ./true worktree move ../sib ../w8; echo x > ../w8/.autopilot/state.json",
        "PATH=./x:$PATH cat worktree add ../w8; echo x > ../w8/.autopilot/state.json",
        "env PATH=./x cat worktree move ../sib ../w8; echo x > ../w8/.autopilot/state.json",
        "LD_PRELOAD=./x/e.so cat worktree add ../w8; echo x > ../w8/.autopilot/state.json",
    )
    NEW_TREE_ALLOWED = (
        "cp README.md ../plain/x && echo x > ../plain/.autopilot/s",  # nguồn không phải cây cùng repo
        "mv ../other ../nw && echo x > ../plain/.autopilot/s",  # cây của repo khác, ghi ngoài cây đã dời (887)
        "git status && echo x > ../plain/.autopilot/s",
        "git worktree list && echo x > ../plain/.autopilot/s",  # việc chỉ đọc của `worktree` (`WORKTREE_READ`)
        "git worktree prune && echo x > ../plain/.autopilot/s",
        "git && echo x > ../plain/.autopilot/s",
        "echo x > ../plain/.autopilot/s",
        "test -v 'a[1]' && echo x > ../plain/.autopilot/s",  # chỉ số mảng chữ: đối chứng của luật backtick
        "git-worktree list && echo x > ../plain/.autopilot/s",  # dạng gạch nối, việc chỉ đọc
    )

    # T-5324 (AUD-HAR-847/848): (thư mục chạy tương đối `base`, lệnh). 847: đối số chép/dời giải theo cwd của payload;
    # `command cd`/`builtin cd`. 848: lệnh ngoài danh sách đóng `TREE_KNOWN` cùng lệnh ghi `.autopilot/` → dựng cây.
    T5324_BLOCKED = (
        (".", "mv sib w9 && echo x > w9/.autopilot/state.json"),  # cwd là thư mục cha của gốc
        (".", "cp -r sib w9 && echo x > w9/.autopilot/state.json"),
        ("main", "command cd .. && mv sib w9 && echo x > w9/.autopilot/state.json"),
        ("main", "builtin cd .. && mv sib w9 && echo x > w9/.autopilot/state.json"),
        ("main", "tar -C .. -cf - sib | tar -C ../w9 -xf - && echo x > ../w9/sib/.autopilot/state.json"),
        (
            "main",
            'python3 -c \'import shutil; shutil.move("../sib", "../w9")\' && echo x > ../w9/.autopilot/state.json',
        ),
        ("main", "rename sib w9 ../sib && echo x > ../w9/.autopilot/state.json"),
        ("main", "echo ../sib ../w9 | xargs mv && echo x > ../w9/.autopilot/state.json"),  # đối số từ stdin
        ("main", "foo && echo x > ../plain/.autopilot/state.json"),  # lệnh chưa biết: có thể dựng cây
        ("main", "PATH=./x cat README.md && echo x > ../plain/.autopilot/state.json"),  # gán đầu lệnh đổi lệnh chạy
        ("main", "./x/echo hi && echo x > ../plain/.autopilot/state.json"),  # tên qua đường dẫn
        ("main", "env -C .. mv sib main/w9 && echo x > w9/.autopilot/state.json"),  # trình bọc đổi thư mục
        ("main", "LD_PRELOAD=./e.so nice -n 5 cat README.md && echo x > ../plain/.autopilot/s"),
    )
    T5324_ALLOWED = (
        (".", "mv plain w9 && echo x > w8/.autopilot/state.json"),  # nguồn không phải cây, ghi ngoài đích (887)
        ("main", "echo hi && mkdir -p ../plain/.autopilot && printf x > ../plain/.autopilot/s"),
        ("main", "ls; cat README.md; echo x > ../plain/.autopilot/s"),
        ("main", "if test -f README.md; then echo x > ../plain/.autopilot/s; fi"),
        ("main", "for i in 1 2; do echo $i >> ../plain/.autopilot/s; done"),
        ("main", "x=1 && /usr/bin/echo x | tee ../plain/.autopilot/s"),
        ("main", "make && echo x > ../other/.autopilot/s"),  # repo khác: không qua luật dựng cây
        ("main", "python3 -c 'print(1)' && echo x > notes.txt"),  # không ghi `.autopilot/`
        ("main", "XT_FUZZ=1 git status && echo x > ../plain/.autopilot/s"),  # gán/trình bọc vô hại (bất biến fuzz)
        ("main", "command echo hi; nice -n 5 mkdir -p ../plain/.autopilot; timeout 60 touch ../plain/.autopilot/s"),
    )

    # T-5326 (AUD-HAR-880…883): 880 cụm cờ/viết tắt `env -C`, `env -S`; 881 cờ chạy chương trình của lệnh trong danh
    # sách (`sort`, `rsync`, `git`), đổi `PATH`/`LD_*` ngoài gán đầu lệnh (`_shadow`); 882 `~+`/`~-`/`~N`, đích `ln -s`.
    T5326_BLOCKED = (
        ("main", "env -iC .. mv sib main/w9 && echo x > w9/.autopilot/state.json"),
        ("main", "env -vC .. cp -r sib main/w9 && echo x > w9/.autopilot/state.json"),
        ("main", "env --ch=.. mv sib main/w9 && echo x > w9/.autopilot/state.json"),
        ("main", "env -iC.. mv sib main/w9 && echo x > w9/.autopilot/state.json"),
        (".", "env -S 'mv sib w9' && echo x > w9/.autopilot/state.json"),  # argv dựng lại từ chuỗi
        ("main", "env -C ; echo x > ../plain/.autopilot/s"),  # `-C` thiếu giá trị: chặn như base (không nới)
        ("main", "sort --compress-program=./mk.sh README.md && echo x > ../w9/.autopilot/state.json"),
        ("main", "rsync -e ./mk.sh a b && echo x > ../w9/.autopilot/state.json"),
        ("main", "rsync --rsh=./mk.sh a b && echo x > ../w9/.autopilot/state.json"),
        ("main", "export RSYNC_RSH=./mk.sh; rsync -a x y; echo x > ../w9/.autopilot/state.json"),
        ("main", "git bisect run ./mk.sh && echo x > ../w9/.autopilot/state.json"),
        ("main", "git maintenance run && echo x > ../w9/.autopilot/state.json"),
        ("main", "BROWSER=./mk.sh git help -w log && echo x > ../w9/.autopilot/state.json"),
        ("main", "export PATH=./x:$PATH; cat README.md; echo x > ../w9/.autopilot/state.json"),
        ("main", "export LD_PRELOAD=./e.so; cat README.md; echo x > ../w9/.autopilot/state.json"),
        ("main", "for PATH in ./x; do cat README.md; done; echo x > ../w9/.autopilot/state.json"),
        ("main", "printf -v PATH ./x; cat README.md; echo x > ../w9/.autopilot/state.json"),
        ("main", "mv ~+/../sib ~+/../w9 && echo x > ../w9/.autopilot/state.json"),  # ~+ là $PWD
        ("main", "mv ~-/sib ../w9 && echo x > ../w9/.autopilot/state.json"),
        ("main", "cp -r ~+/../sib ../w9 && echo x > ../w9/.autopilot/state.json"),
        ("main", "ln -s sib ../w9 && echo x > ../w9/.autopilot/state.json"),  # đích giải theo thư mục của link
        ("main", "ln -fs sib ../w9 && echo x > ../w9/.autopilot/state.json"),
        ("main", "set -k; git status HOME=./fh; echo x > ../plain/.autopilot/s"),  # 889: vì sao `set` ngoài danh sách
    )
    T5326_ALLOWED = (
        ("main", "export FOO=1; echo x > ../plain/.autopilot/s"),
        ("main", "git log --oneline -1 && git diff && echo x > ../plain/.autopilot/s"),
        ("main", "ln -s /tmp/x /tmp/y && echo x > ../plain/.autopilot/s"),
        ("main", "mv ~/a ~/b && echo x > ../plain/.autopilot/s"),
        ("main", "env -i cat README.md && echo x > ../plain/.autopilot/s"),
    )

    # T-5331: 885 `core.hooksPath` qua `-c`/`--config-env` ở mọi lệnh con (hook chạy được `cp -r ../sib ../w9`); 886
    # `checkout`/`switch` dựng lại symlink đã commit; 887 ghi dưới đích của mv/cp/ln (cây dời/chép mang symlink, worktree
    # lồng) hay đích `-t DIR` là chưa giải. Tên lệnh viết thoát/nháy/đường dẫn, chỉ số mảng, glob đều tính.
    T5331_BLOCKED = (
        ("main", "git -c core.hooksPath=./h checkout -b zz && echo x > ../w9/.autopilot/state.json"),
        ("main", "git -c core.hooksPath=./h switch -c zz && echo x > ../w9/.autopilot/state.json"),
        ("main", "git --config-env=core.hooksPath=HP checkout main && echo x > ../w9/.autopilot/state.json"),
        ("main", "git --config-env core.hooksPath=HP log && echo x > ../w9/.autopilot/state.json"),
        ("main", "git -ccore.HOOKSPATH=./h status && echo x > ../w9/.autopilot/state.json"),
        ("main", "g\\it -c 'core.hooks'Path=./h log && echo x > ../w9/.autopilot/state.json"),
        ("main", "/usr/bin/git --no-pager -c core.hooksPath log && echo x > ../w9/.autopilot/state.json"),
        ("main", 'k=core.hooksPath; git -c "${k}=./h" log && echo x > ../w9/.autopilot/state.json'),
        ("main", "git checkout symb -- lnk && echo x > lnk/.autopilot/state.json"),  # 886
        ("main", "git checkout symb && echo x > lnk/.autopilot/state.json"),
        ("main", "git switch symb; echo x > lnk/.autopilot/state.json"),
        ("main", 'g\\it "check"out symb && echo x > lnk/.autopilot/state.json'),
        ("main", "/usr/lib/git-core/git-switch symb && echo x > lnk/.autopilot/state.json"),
        ("main", "git restore --source symb lnk && echo x > lnk/.autopilot/state.json"),
        ("main", "mv d d2 && echo x > d2/lnk/.autopilot/state.json"),  # 887
        ("main", "cp -r d d2 && echo x > d2/lnk/.autopilot/state.json"),
        ("main", "\\cp -a d d2 || echo x > d2/l*/.autopilot/state.json"),
        ("main", "'mv' d ../plain/ && echo x > ../plain/d/lnk/.autopilot/state.json"),
        ("main", "cp -r .claude ../w9 && echo x > ../w9/worktrees/n/.autopilot/state.json"),
        ("main", "cp -r .. /tmp/xt-copy && echo x > /tmp/xt-copy/sib/.autopilot/state.json"),
        ("main", "command cp -r d ~/xt-q && echo x > ~/xt-q/lnk/.autopilot/state.json"),
        ("main", "(cp -r d d2) && echo x > ./d2/./lnk/.autopilot/state.json"),
        ("main", "mv -t d2 d && echo x > d2/d/lnk/.autopilot/state.json"),
        ("main", "cp --target-directory=d2 -r d && echo x > d2/d/lnk/.autopilot/state.json"),
        ("main", "cp -rtd2 d && echo x > d2/d/lnk/.autopilot/state.json"),
        ("main", "mv ../other ../nw && echo x > ../nw/.autopilot/s"),  # cây repo khác vẫn có thể mang symlink
        ("main", "cp -r d/. .. && echo x > ../plain/lnk/.autopilot/s"),  # nội dung `d` rải vào thư mục cha
        (".", "mv plain w9 && echo x > w9/.autopilot/state.json"),
    )
    T5331_ALLOWED = (
        ("main", "git -c core.pager=cat log && git -c a.b=c status && echo x > ../plain/.autopilot/s"),
        ("main", "git -c core.hooksPath=.husky status && echo x > ../plain/notes.txt"),  # không ghi `.autopilot/`
        ("main", "git checkout main && echo x > notes.txt"),
        ("main", "cp -r d /tmp/xt-d && mv a b && echo x > ../plain/.autopilot/s"),  # ghi ngoài mọi đích
        ("main", "cp README.md ../plain/x && echo x > ../plain/.autopilot/s"),
        ("main", "ln -s /tmp/x /tmp/y && echo x > ../plain/.autopilot/s"),
    )

    # T-5337: 916 gốc có glob trúng cả khi đích nằm dưới phần chữ trước glob (`d[2]` khớp `d2`); 917 `..` đứng sau phần
    # nằm dưới đích (symlink mà mv/cp chép theo chưa có lúc guard xét, `realpath` gộp `..` theo chữ); 918 khoá `-c`/
    # `--config-env` có glob là khoá động (nở thành tên tệp trùng) — dựng cây và khoá chạy lệnh (`HOOK_BYPASS`).
    T5337_BLOCKED = (
        ("main", "cp -r d d2 && echo x > d[2]/lnk/.autopilot/state.json"),  # 916
        ("main", "cp -r d d2 && echo x > ?2/lnk/.autopilot/state.json"),
        ("main", "cp -r d d2; echo x > *2/lnk/.autopilot/state.json"),
        ("main", "cp -r d ../w9 && echo x > ../w[9]/lnk/.autopilot/state.json"),
        ("main", "mv d ../plain/q && echo x > ../plain/?/lnk/.autopilot/state.json"),
        ("main", "cp -r d d2 && echo x > d2/lnk/../../sib2/.autopilot/state.json"),  # 917
        ("main", "mv d d2 && echo x > d2/lnk/../../sib/.autopilot/evidence/T-001.json"),
        ("main", "cp -r e e2 && echo x > e2/lnk/../../main/.claude/worktrees/n/.autopilot/state.json"),
        ("main", "cp -r e e2 && echo x > e2/lnk/../x/../../sib/.autopilot/state.json"),
        ("main", "cp -r e e2 && python3 -c \"open('e2/lnk/../../sib/.autopilot/s', 'w')\""),
    )
    T5337_HOOK_BYPASS = (  # 918
        "git -c core.hooksPat?=h checkout -b zz && echo x > ../w9/.autopilot/state.json",
        "git -c core.hooksPat?=h commit -m x && echo x > ../w9/.autopilot/state.json",
        "git -c core.hooks*=h commit -m x; echo x > ../w9/.autopilot/state.json",
        "git --config-env=core.hooksPat?=V commit -m x && echo x > ../w9/.autopilot/state.json",
        "git -c core.fsmonito?=./mk status",
        "git -c diff.exte?nal=./mk diff",
        "git --config-env=core.fsmonito?=V status",
        "git -ccore.fsmonit[o]r=./mk status",
        "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0='core.fsmonito?' GIT_CONFIG_VALUE_0=./mk git status",
    )
    T5337_ALLOWED = (
        ("main", "cp -r d d2 && echo x > ../plain/x[1]/.autopilot/s"),  # phần chữ `plain` không chứa đích
        ("main", "cp -r d d2 && cat d2/lnk/../../sib/.autopilot/state.json"),  # chỉ đọc
        ("main", "cp -r d d2 && echo x > ../plain/q/../.autopilot/s"),  # `..` không đứng sau phần nằm dưới đích
        (
            "main",
            "cp -r d d2 && printf x > d2/lnk/.autopilot/../../notes",
        ),  # `..` sau `.autopilot`: không ghi bằng chứng
        ("main", "git -c core.hooksPath=.husky status && git -c core.pager=cat log"),
        ("main", 'git -c color.ui=never -c "user.name=$N" log -1'),  # `$` ở giá trị, không ở khoá
    )

    # T-5330 (AUD-HAR-884, 888): tệp/thư mục git ghi theo tuỳ chọn (`--output`, `-o`, `--output-directory`, toán hạng
    # của `bundle create`) đi qua bộ kiểm đích ghi của chuyển hướng: (cwd, lệnh, đích) chặn đúng mã `echo x > đích`.
    T5330_BLOCKED = (
        (
            "main",
            "git log -1 --format='tformat:{\"hooks\": {}}' --output=.claude/settings.json",
            ".claude/settings.json",
        ),
        ("main", "git log -1 --format=tformat:x --output .claude/settings.json", ".claude/settings.json"),
        ("main", "git log -1 --outp=.claude/settings.json", ".claude/settings.json"),
        ("main", 'git log -1 "--output=.claude/settings.json"', ".claude/settings.json"),
        ("main", "git log -1 --output=./.claude/settings.json", "./.claude/settings.json"),
        ("main", "git log -1 --output=@M@/.claude/settings.json", "@M@/.claude/settings.json"),
        ("main", "git -C .claude log -1 --output=settings.json", ".claude/settings.json"),
        ("main", "git -C @M@ -C .claude show -s --output settings.json", ".claude/settings.json"),
        ("main", "git --no-pager log -1 --output=.claude/settings.json", ".claude/settings.json"),
        ("main", "git -c core.pager=cat log -1 --output=.claude/settings.json", ".claude/settings.json"),
        ("main", "/usr/lib/git-core/git-log -1 --output=.claude/settings.json", ".claude/settings.json"),
        ("main", "git log -1 --format='tformat:{\"x\": 1}' --output=.autopilot/state.json", ".autopilot/state.json"),
        ("main", "git show -s --output=.autopilot/state.json", ".autopilot/state.json"),
        ("main", "git diff --output=.autopilot/state.json", ".autopilot/state.json"),
        ("main", "git blame --output=.autopilot/state.json README.md", ".autopilot/state.json"),
        ("main", "git rev-list --output=.autopilot/state.json HEAD", ".autopilot/state.json"),
        ("main", "git log -1 --output=docs/autopilot/STAGE.json", "docs/autopilot/STAGE.json"),
        ("main", "git diff --output=.claude/hooks/guard.py", ".claude/hooks/guard.py"),
        ("main", "git log -1 --output=.git/hooks/pre-commit", ".git/hooks/pre-commit"),
        ("main", "git log -1 --output=.env", ".env"),
        ("main", "git format-patch -1 --output=.claude/settings.json", ".claude/settings.json"),
        ("main", "git format-patch -1 -o .claude/hooks", ".claude/hooks"),
        ("main", "git format-patch -1 -o.claude/hooks", ".claude/hooks"),
        ("main", "git format-patch -1 --output-directory=.claude/hooks", ".claude/hooks"),
        ("main", "git format-patch -1 --output-directory .autopilot/evidence", ".autopilot/evidence"),
        ("main", "git archive -o .claude/settings.json HEAD", ".claude/settings.json"),
        ("main", "git archive -vo.autopilot/state.json HEAD", ".autopilot/state.json"),
        ("main", "git archive --output=.claude/hooks/guard.py HEAD", ".claude/hooks/guard.py"),
        ("main", "git archive --output .autopilot/state.json HEAD", ".autopilot/state.json"),
        ("main", "git bundle create .autopilot/state.json HEAD", ".autopilot/state.json"),
        ("main", "git bundle create -q --version 3 .claude/settings.json HEAD", ".claude/settings.json"),
        ("main", "git bundle create -- .claude/settings.json HEAD", ".claude/settings.json"),
        ("main", "git bugreport -o .claude/hooks", ".claude/hooks"),
        ("main", "git diagnose -o .autopilot", ".autopilot"),
        ("main", "git log -1 --output=../sib/.autopilot/state.json", "../sib/.autopilot/state.json"),
        ("main", "git -C ../sib log -1 --output=.autopilot/state.json", "../sib/.autopilot/state.json"),
        ("main", "git log -1 --format='tformat:gitdir: ../main/.git' --output=../w9/.git", "../w9/.git"),  # 888
        ("main", "git log -1 --output=.claude/worktrees/n/.git", ".claude/worktrees/n/.git"),
        (
            "main",
            "mkdir ../w9 && git log -1 --format='tformat:gitdir: ../main/.git' --output=../w9/.git"
            " && echo x > ../w9/.autopilot/state.json",
            "../w9/.git",
        ),
        # tập đóng theo `git <lệnh> -h` 2.53 (rà lượt 2): tuỳ chọn ghi tệp, toán hạng ghi tệp, diff đọc được
        ("main", "git merge-file .claude/hooks/guard.py README.md README.md", ".claude/hooks/guard.py"),
        ("main", "git merge-file -L a -L b -L c .autopilot/state.json README.md README.md", ".autopilot/state.json"),
        ("main", "git mailinfo .autopilot/state.json p < README.md", ".autopilot/state.json"),
        ("main", "git mailinfo m .claude/settings.json < README.md", ".claude/settings.json"),
        ("main", "git credential-store --file=.claude/settings.json store", ".claude/settings.json"),
        ("main", "git credential-store --file .autopilot/state.json store", ".autopilot/state.json"),
        ("main", "git credential-cache --socket .claude/hooks/s store", ".claude/hooks/s"),
        ("main", "git fast-export --export-marks=.claude/settings.json HEAD", ".claude/settings.json"),
        ("main", "git fast-import --export-marks=.autopilot/state.json < README.md", ".autopilot/state.json"),
        ("main", "git fast-import --export-pack-edges=.claude/settings.json < README.md", ".claude/settings.json"),
        ("main", "git index-pack -o .claude/settings.json x.pack", ".claude/settings.json"),
        ("main", "git index-pack --stdin .claude/hooks/x.pack < README.md", ".claude/hooks/x.pack"),
        ("main", "git pack-objects .claude/hooks/p < README.md", ".claude/hooks/p"),
        ("main", "git interpret-trailers --in-place .autopilot/state.json", ".autopilot/state.json"),
        ("main", "git daemon --pid-file=.claude/settings.json", ".claude/settings.json"),
        ("main", "git read-tree --index-output=.claude/settings.json HEAD", ".claude/settings.json"),
        ("main", "git read-tree --prefix=.claude/hooks/ -u HEAD", ".claude/hooks/"),
        ("main", "git apply --build-fake-ancestor=.autopilot/state.json ../plain.diff", ".autopilot/state.json"),
        ("main", "git gc --expire-to=.claude/hooks/p", ".claude/hooks/p"),
        ("main", "git repack -a --filter-to .autopilot/p", ".autopilot/p"),
        ("main", "git commit-graph write --object-dir .claude/hooks", ".claude/hooks"),
        ("main", "git multi-pack-index --object-dir=.autopilot write", ".autopilot"),
        ("main", "git apply ../fence.diff", ".claude/settings.json"),
        ("main", "git apply ../evid.diff", ".autopilot/state.json"),
        ("main", "git apply < ../fence.diff", ".claude/settings.json"),
        ("main", "git am ../fence.mbox", ".claude/settings.json"),
        ("main", "git apply --directory=.claude/hooks ../plain.diff", ".claude/hooks/x.txt"),
        ("main", "git clone ../other .autopilot/evidence", ".autopilot/evidence"),
        ("main", "git worktree add .autopilot/evidence", ".autopilot/evidence"),
        ("main", "git submodule add ../other .claude/hooks/x", ".claude/hooks/x"),
        ("main", "git init .claude/hooks", ".claude/hooks"),
        ("main", "git -C .autopilot/evidence clone ../../../other .", ".autopilot/evidence"),
        ("main", "cd .autopilot/evidence && git init .", ".autopilot/evidence"),
    )
    T5330_ALLOWED = (
        ("main", "git merge-file -p .claude/hooks/guard.py README.md README.md"),
        ("main", "git merge-file --stdout README.md README.md README.md && git merge-file a.txt b.txt c.txt"),
        ("main", "git mailinfo /tmp/m /tmp/p < README.md && git credential-store --file=/tmp/c store"),
        ("main", "git fast-export --export-marks=/tmp/m HEAD && git index-pack -o /tmp/x.idx /tmp/x.pack"),
        ("main", "git pack-objects --stdout < README.md && git pack-objects /tmp/p < README.md"),
        ("main", "git apply ../plain.diff && git am ../plain.mbox && git apply --check ../fence.diff"),
        ("main", "git read-tree HEAD && git gc && git repack -a -d && git commit-graph write"),
        ("main", "git worktree add ../w9 -b w9 && git worktree remove .claude/worktrees/n && git worktree list"),
        ("main", "git clone ../other vendor/x && git init /tmp/newrepo && git submodule update --init"),
        ("main", "git worktree add ../w9 -b w9 && cd ../w9 && git status"),  # thư mục mới không vào luật tệp-vừa-ghi
        ("main", "git clone ../other ../o2 && cd ../o2 && git log && git init ../n2 && cd ../n2"),
        ("main", "git init . && git init -q --bare . && git clone ../other ."),  # gốc dự án như `git init` không đối số
        ("main", "git log --output=/tmp/x.log"),
        ("main", "git log -1 --output=notes.txt && git diff --output notes2.txt"),
        ("main", "git format-patch -o /tmp/p HEAD~1"),
        ("main", "git format-patch -1 -o patches && git format-patch -1 --stdout"),
        ("main", "git archive -o /tmp/x.tar HEAD && git archive --output=out.tar HEAD"),
        ("main", "git bundle create /tmp/x.bundle HEAD && git bundle create repo.bundle --all"),
        ("main", "git log --output-indicator-new=+ -p && git ls-files -o && git grep -o x"),
        ("main", "git -C ../sib log -1 --output=notes.txt"),
    )

    def t5330_redirect_code(self, cwd: str, target: str, strict: bool) -> str:
        cmd = f"echo x > {target.replace('@M@', str(self.main))}"
        return str(self.bash(self.main, cmd, strict, self.base / cwd)["code"])

    def test_t5330_git_output_blocked_like_redirect(self) -> None:
        for strict in (False, True):
            for cwd, cmd, target in self.T5330_BLOCKED:
                with self.subTest(cmd=cmd, strict=strict):
                    got = self.bash(self.main, cmd.replace("@M@", str(self.main)), strict, self.base / cwd)
                    self.assertTrue(got["blocked"], cmd)
                    self.assertEqual(got["code"], self.t5330_redirect_code(cwd, target, strict), cmd)

    def test_t5330_controls_allowed(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5330_ALLOWED:
                with self.subTest(cmd=cmd, strict=strict):
                    self.assertFalse(self.bash(self.main, cmd, strict, self.base / cwd)["blocked"], cmd)

    def test_t5330_concurrent_match_serial(self) -> None:
        import concurrent.futures

        cases = [(c, m.replace("@M@", str(self.main))) for c, m, _ in self.T5330_BLOCKED] + [*self.T5330_ALLOWED]
        cases *= 3

        def one(case: tuple[str, str]) -> bool:
            return bool(self.bash(self.main, case[1], False, self.base / case[0])["blocked"])

        serial = [one(c) for c in cases]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(one, cases)), serial)
        self.assertEqual(serial.count(True), 3 * len(self.T5330_BLOCKED))

    def test_t5330_output_targets_bounds(self) -> None:
        g = self.g
        self.assertEqual(g._git_output_targets(["ls", "--output=x"]), [])
        self.assertEqual(g._git_output_targets(["git"]), [])
        self.assertEqual(g._git_output_targets(["git", "log", "--output"]), [])  # thiếu giá trị: git báo lỗi
        self.assertEqual(g._git_output_targets(["git", "log", "-o", "x"]), [])  # `-o` của log không phải tệp
        self.assertEqual(g._git_output_targets(["git", "bundle", "verify", "x"]), [])
        self.assertEqual(g._git_output_targets(["git", "bundle", "create"]), [])
        argv = ["git", "-C", "a", "-C", "/abs", "log", "--output=x", "--output", "/y", "--output=~/z"]
        self.assertEqual(g._git_output_targets(g.normalize(argv), argv), ["/abs/x", "/y", "~/z"])
        argv = ["git", "-C", "a", "archive", "-ob", "HEAD"]
        self.assertEqual(g._git_output_targets(g.normalize(argv), argv), ["a/b"])

    def test_t5331_tree_makers_blocked(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5331_BLOCKED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assert_blocked(self.bash(self.main, cmd, strict, self.base / cwd), cmd)

    def test_t5331_controls_allowed(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5331_ALLOWED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assertFalse(self.bash(self.main, cmd, strict, self.base / cwd)["blocked"], cmd)

    def test_t5331_set_k_pins_closed_list(self) -> None:
        """889: ca `set -k` chặn vì `set` ngoài `TREE_KNOWN` — thêm `set` vào danh sách thì ca đó qua (`HOME=` sau tên
        lệnh không phải chữ `_shadow` bắt), nên ca ghim đúng lý do; `TREE_GIT` là `frozenset` như các tập đóng khác."""
        g, cmd = self.g, "set -k; git status HOME=./fh; echo x > ../plain/.autopilot/s"
        self.assertIsInstance(g.TREE_GIT, frozenset)
        self.assertTrue(self.bash(self.main, cmd, True)["blocked"])
        with mock.patch.object(g, "TREE_KNOWN", g.TREE_KNOWN | {"set"}):
            self.assertFalse(self.bash(self.main, cmd, True)["blocked"])

    def test_t5331_concurrent_dests_match_serial(self) -> None:
        """Đích mv/cp/ln nhớ theo quyết định (`CWDS_MEMO`): nhiều luồng, mỗi luồng một cwd, cho đúng kết quả nối tiếp."""
        import concurrent.futures

        cases = [*self.T5331_BLOCKED, *self.T5331_ALLOWED] * 3

        def one(case: tuple[str, str]) -> bool:
            return bool(self.bash(self.main, case[1], False, self.base / case[0])["blocked"])

        serial = [one(c) for c in cases]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(one, cases)), serial)
        self.assertEqual(serial.count(True), 3 * len(self.T5331_BLOCKED))

    def test_t5337_glob_dotdot_dyn_key_blocked(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5337_BLOCKED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assert_blocked(self.bash(self.main, cmd, strict, self.base / cwd), cmd)
            for cmd in self.T5337_HOOK_BYPASS:
                with self.subTest(cmd=cmd, strict=strict):
                    got = self.bash(self.main, cmd, strict)
                    self.assertEqual((got["blocked"], got["code"]), (True, "HOOK_BYPASS"), cmd)

    def test_t5337_controls_allowed(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5337_ALLOWED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assertFalse(self.bash(self.main, cmd, strict, self.base / cwd)["blocked"], cmd)

    def test_t5337_dyn_key_shared(self) -> None:
        """918: một lớp khoá động cho `_dyn_config_key` (`_commit_hooks_path`), `_tree_maker` và khoá chạy lệnh."""
        g = self.g
        for key in ("core.hooksPat?", "core.hooks*", "core.hooksPat[h]", "$k", "`k`"):
            with self.subTest(key=key):
                self.assertTrue(g._commit_hooks_path(["git", "-c", key + "=h", "commit"]))
                self.assertTrue(g._commit_hooks_path(["git", "--config-env=" + key + "=V", "commit"]))
                exec_key = g._git_exec_config(["git", "status"], ["git", "-c", key + "=./mk", "status"])
                self.assertEqual(exec_key, key)  # cả `$k`, backtick (AUD-HAR-924)
        self.assertFalse(g._commit_hooks_path(["git", "-c", "user.name=a*b", "commit"]))
        self.assertTrue(g._under("/a/b", "/a") and g._under("/a", "/") and not g._under("/ab", "/a"))
        mine, argv = g._git_common(str(self.main)), ["git", "-c", "core.hooksPat?=h", "log"]
        self.assertEqual(g._tree_maker(argv, str(self.main), mine, False), ["/"])  # dựng cây (885) với khoá glob
        self.assertNotEqual(g._tree_maker(["git", "-c", "a.b=c", "log"], str(self.main), mine, False), ["/"])

    def test_t5337_concurrent_match_serial(self) -> None:
        """Đích có glob/`..` và khoá động: nhiều luồng (mỗi luồng một lệnh) cho đúng kết quả nối tiếp."""
        import concurrent.futures

        cases = [*self.T5337_BLOCKED, *self.T5337_ALLOWED, *(("main", c) for c in self.T5337_HOOK_BYPASS)] * 3

        def one(case: tuple[str, str]) -> bool:
            return bool(self.bash(self.main, case[1], False, self.base / case[0])["blocked"])

        serial = [one(c) for c in cases]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(one, cases)), serial)
        self.assertEqual(serial.count(True), 3 * (len(self.T5337_BLOCKED) + len(self.T5337_HOOK_BYPASS)))

    def test_commondir_before_evidence_write(self) -> None:
        # AUD-HAR-849. Chỉ phân tích chuỗi, không thực thi lệnh.
        for strict in (False, True):
            for name in ("commondir", "common'dir'", "commondir".upper()):
                with self.subTest(strict=strict, name=name):
                    cmd = (
                        f'mkdir -p ../fresh/.git && echo "$PWD/.git" > ../fresh/.git/{name} '
                        "&& echo x > ../fresh/.autopilot/state.json"
                    )
                    self.assert_blocked(self.bash(self.main, cmd, strict), cmd)
            for cmd in ("cat .git/commondir", "echo x > ../plain/.autopilot/state.json"):
                self.assertFalse(self.bash(self.main, cmd, strict)["blocked"], cmd)

    def test_t5326_closed_list_blocked(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5326_BLOCKED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assert_blocked(self.bash(self.main, cmd, strict, self.base / cwd), cmd)

    def test_t5326_controls_allowed(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5326_ALLOWED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assertFalse(self.bash(self.main, cmd, strict, self.base / cwd)["blocked"], cmd)

    def test_t5324_tree_moves_blocked(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5324_BLOCKED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assert_blocked(self.bash(self.main, cmd, strict, self.base / cwd), cmd)

    def test_t5324_controls_allowed(self) -> None:
        for strict in (False, True):
            for cwd, cmd in self.T5324_ALLOWED:
                with self.subTest(cwd=cwd, cmd=cmd, strict=strict):
                    self.assertFalse(self.bash(self.main, cmd, strict, self.base / cwd)["blocked"], cmd)

    def test_t5324_concurrent_cwds_match_serial(self) -> None:
        """Thư mục chạy của payload đi qua contextvar: nhiều luồng, mỗi luồng một cwd, cho đúng kết quả nối tiếp."""
        import concurrent.futures

        cases = [*self.T5324_BLOCKED, *self.T5326_BLOCKED, *self.T5324_ALLOWED, *self.T5326_ALLOWED] * 3

        def one(case: tuple[str, str]) -> bool:
            return bool(self.bash(self.main, case[1], True, self.base / case[0])["blocked"])

        serial = [one(c) for c in cases]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(one, cases)), serial)
        self.assertEqual(serial.count(True), 3 * (len(self.T5324_BLOCKED) + len(self.T5326_BLOCKED)))

    def test_layer_escapes_blocked_like_base(self) -> None:
        for strict in (False, True):
            for cmd in self.LAYER_ESCAPES:
                with self.subTest(cmd=cmd, strict=strict):
                    self.assertTrue(self.bash(self.main, cmd, strict)["blocked"], cmd)

    def test_array_index_backtick_blocked(self) -> None:
        for strict in (False, True):
            for cmd in self.ARRAY_TICK_BLOCKED:
                with self.subTest(cmd=cmd, strict=strict):
                    self.assertTrue(self.bash(self.main, cmd, strict)["blocked"], cmd)

    def test_arith_built_tick_blocked_budget(self) -> None:
        for strict in (False, True):
            for cmd in self.ARITH_BUILT_BLOCKED:
                with self.subTest(cmd=cmd, strict=strict):
                    self.assertEqual(self.bash(self.main, cmd, strict), {"blocked": True, "code": "BUDGET"}, cmd)

    def test_new_tree_memo_not_quadratic(self) -> None:
        """Mỗi đích `.autopilot/` ở gốc chưa là repo không phân tích lại cả lệnh (`_new_tree_cmd` nhớ theo quyết định)."""

        def work(n: int) -> None:
            cmd = "cp -r a b && " + " ; ".join(f"echo x > ../plain/d{i}/.autopilot/s" for i in range(n))
            self.assertFalse(self.bash(self.main, cmd, True)["blocked"])

        # Ca này so CPU; cỡ lớn mất ~3,4 s khi máy rảnh nên hạn giờ thực 8 s của guard từng làm đỏ giả lúc cổng dùng hết nhân.
        self.enterContext(mock.patch.multiple(self.g, SCAN_SECONDS=600.0, DECISION_SECONDS=600.0))
        cpu_budget.assert_not_quadratic(self, work, 100)

    def test_new_tree_in_same_command_blocked(self) -> None:
        for strict in (False, True):
            for cmd in self.NEW_TREE_BLOCKED:
                with self.subTest(cmd=cmd, strict=strict):
                    self.assert_blocked(self.bash(self.main, cmd, strict), cmd)

    def test_new_tree_controls_allowed(self) -> None:
        for strict in (False, True):
            for cmd in self.NEW_TREE_ALLOWED:
                with self.subTest(cmd=cmd, strict=strict):
                    self.assertFalse(self.bash(self.main, cmd, strict)["blocked"], cmd)

    def test_new_tree_helpers_bounds(self) -> None:
        g, mine, root = self.g, os.path.realpath(self.main / ".git"), str(self.main)
        self.assertFalse(g._tree_maker(["git", "-c", "a=b", "-C", "d", "status"], root, mine, False))
        self.assertFalse(g._tree_maker(["git", "-p"], root, mine, False))  # không có lệnh con
        self.assertFalse(g._tree_maker(["git", "-C", "d", "worktree", "list", "-v"], root, mine, False))
        self.assertFalse(g._tree_maker(["git", "worktree"], root, mine, False))  # chỉ in cách dùng
        self.assertTrue(g._tree_maker(["git", "-C", "d", "worktree", "-f", "add"], root, mine, False))
        self.assertTrue(g._tree_maker(["git", "worktree", *["-f"] * 70], root, mine, False))  # việc ngoài cửa sổ
        self.assertTrue(g._tree_maker(["git", "w", "add"], root, mine, False))  # alias: ngoài GIT_BUILTINS
        self.assertTrue(g._tree_maker(["/usr/lib/git-core/git-worktree", "add", "x"], root, mine, False))
        self.assertFalse(g._tree_maker(["git-worktree", "list"], root, mine, False))
        self.assertFalse(g._print_only("echo '`x`'", [["echo", "`x`"]]))  # thay lệnh ở đâu cũng không là lệnh in
        self.assertFalse({"test", "[", "printf", ":"} & g.FINDER_PRINT_ONLY)  # đánh giá chỉ số mảng / gán đầu lệnh
        self.assertFalse(g._print_only("test -n x", [["test", "-n", "x"]]))
        self.assertTrue(g._print_only("/usr/bin/echo x", [["/usr/bin/echo", "x"]]))
        self.assertFalse(g._print_only("./echo x", [["./echo", "x"]]))  # tên qua đường dẫn: không đúng chữ
        self.assertTrue(g._tree_maker(["git", *["-p"] * 70, "w"], root, mine, False))  # cửa sổ cắt chưa thấy lệnh con
        self.assertFalse(g._tree_maker(["git", *["-p"] * 10], root, mine, False))
        many = ["cp", *(f"f{i}" for i in range(g.OUTSIDE_SCAN_MAX + 1))]
        self.assertTrue(g._tree_maker(many, str(self.main), mine, False))  # quá trần đối số: tính, không đọc từng cây
        self.assertNotIn("/", g._tree_maker(["cp", "README.md", "x"], str(self.main), mine, False))  # chỉ đích (887)
        self.assertEqual(g._tree_maker(["git", "-c", "core.hooksPath=h", "status"], root, mine, False), ["/"])  # 885
        self.assertEqual(g._tree_maker(["git", "--config-env", "x.y$k=V", "log"], root, mine, False), ["/"])
        self.assertEqual(g._tree_maker(["git", "checkout", "-q"], root, mine, False), ["/"])  # 886
        self.assertEqual(g._tree_maker(["cp", "-at", "d", "x"], root, mine, False), ["/"])  # 887: đích trong cờ
        self.assertEqual(g._tree_maker(["git", "-c", "core.pager=cat", "log"], root, mine, False), [])
        self.assertTrue(g._same_tree("../sib/.git", str(self.main), mine, False))
        self.assertFalse(g._same_tree("README.md/.git", str(self.main), mine, False))

    def test_new_tree_concurrent_decisions_match_serial(self) -> None:
        """Quyết định dùng `SHADOW` (contextvar): chạy song song nhiều luồng cho đúng kết quả như chạy nối tiếp."""
        import concurrent.futures

        many = "cp -r a b && " + " ; ".join(f"echo x > ../plain/d{i}/.autopilot/s" for i in range(12))
        tree = "git worktree add ../w9 && " + " ; ".join(f"echo x > ../w9/d{i}/.autopilot/s" for i in range(12))
        cmds = [*self.NEW_TREE_BLOCKED[:6], *self.NEW_TREE_ALLOWED[:4], many, tree, *self.NEW_TREE_BLOCKED[-6:]] * 3
        serial = [self.bash(self.main, c, True)["blocked"] for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            parallel = list(pool.map(lambda c: self.bash(self.main, c, True)["blocked"], cmds))
        self.assertEqual(parallel, serial)

    def test_git_common_dir_reading(self) -> None:
        g = self.g
        common = os.path.realpath(self.main / ".git")
        for tree in (self.main, self.sib, self.nested):
            with self.subTest(tree=tree.name):
                self.assertEqual(g._git_common(str(tree)), common)
        self.assertNotEqual(g._git_common(str(self.other)), common)
        self.assertEqual(g._git_common(str(self.sib / "sub")), "")
        bad = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, bad, True)
        (bad / ".git").write_text("gitdir: missing/dir\n", encoding="utf-8")
        self.assertEqual(g._git_common(str(bad)), "")  # gitdir trỏ tới nơi không có: không phải worktree
        (bad / ".git").write_bytes(b"\xff\xfe")
        self.assertEqual(g._git_common(str(bad)), "")  # tệp `.git` hỏng: fail-open, không ném


if __name__ == "__main__":
    unittest.main()
