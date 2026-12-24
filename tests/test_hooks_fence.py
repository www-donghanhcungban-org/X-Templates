"""Hàng rào file và thư mục của `guard.py`: fence, đường dẫn adapter, ngoài dự án, tên cổng."""

from __future__ import annotations

import ast
import concurrent.futures
import contextlib
import copy
import fnmatch
import io
import itertools
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
import unittest.mock as mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/hooks_support.py
from git_fixture import init_git_fixture
from patch_used import patch_used
from hooks_support import HOOKS, ROOT, _guard, guard_decision


class CapabilityCodexPathsTest(unittest.TestCase):
    """AUD-SEC-987 (ADR-0082): skill/agent của Codex CLI (`.agents/skills/*`, `.codex/agents/*`) là năng lực ở dự án đích
    như `.claude/skills/*` (repo khung: không hỏi); `.codex/hooks.json` nối guard cho Codex là hàng rào như
    `.claude/settings.json` ở mọi repo. So trực tiếp quyết định với đường tương ứng của Claude Code, cùng công cụ."""

    CLAUDE_CAP = ".claude/skills/x/SKILL.md"
    CODEX_CAPS = (".agents/skills/x/SKILL.md", ".agents/skills/x/agents/openai.yaml", ".codex/agents/a.toml")
    HOOKS, CLAUDE_HOOKS = ".codex/hooks.json", ".claude/settings.json"
    POLICIES = ("default", "strict")
    TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
    BASH = (
        "echo x > {}",
        "echo x >> {}",
        "tee {} < x",
        "tee -a {} < x",
        "cp x {}",
        "mv x {}",
        "rm -f {}",
        "mv {} /tmp/x",
        "sed -i s/a/b/ {}",
        "truncate -s 0 {}",
        "python3 -c \"open('{}','w').write('x')\"",
    )
    # Ranh giới của mẫu glob: không phải skill/agent/hook của Codex — không bị chặn oan
    UNRELATED = (
        ".agents/notes.md",
        ".agents/skillsx/a.md",
        "x.agents/skills/a/SKILL.md",
        ".codex/other.json",
        ".codex/hooks.json.bak",
        ".codex/hooks/x.sh",
        ".codex/agentsx/a.toml",
        "docs/codex/agents/a.toml",
    )

    def setUp(self):
        self.g = _guard()
        base = os.path.realpath(self.enterContext(tempfile.TemporaryDirectory()))
        self.target, self.frame = os.path.join(base, "target"), os.path.join(base, "frame")
        for root in (self.target, self.frame):
            for rel in (self.CLAUDE_CAP, *self.CODEX_CAPS, self.HOOKS, self.CLAUDE_HOOKS, ".claude/hooks/guard.py"):
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                Path(root, rel).write_text("a\n", encoding="utf-8")
        os.makedirs(os.path.join(self.target, ".xtemplates"))

    def _final(self, out: dict, policy: str) -> tuple[str, str]:
        if policy != "strict":
            out = self.g.apply_policy(out)
        return str(out.get("decision") or ""), str(self.g.decide(out).code if policy == "strict" else out.get("code"))

    def edit(self, root: str, path: str, tool: str = "Write", policy: str = "strict") -> tuple[str, str]:
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        args = {"Edit": {"old_string": "a", "new_string": "b"}, "Write": {"content": "b"}}.get(tool, {})
        args = {"edits": [{"old_string": "a", "new_string": "b"}]} if tool == "MultiEdit" else args
        payload = {"tool_name": tool, "tool_input": {key: path, **args}}
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
            return self._final(self.g._rule_decision("edit", payload, root), policy)

    def bash(self, root: str, cmd: str, policy: str = "strict") -> tuple[str, str]:
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
            return self._final(self.g.bash_decision(cmd, root), policy)

    def variants(self, root: str, rel: str) -> tuple[str, ...]:
        """Các cách viết cùng một đường mà guard chuẩn hoá: tương đối, `./`, `..`, tuyệt đối."""
        return (rel, "./" + rel, "src/../" + rel, os.path.join(root, rel))

    def test_target_edit_matches_claude_skill(self):
        for policy, tool, rel in itertools.product(self.POLICIES, self.TOOLS, self.CODEX_CAPS):
            for path, ref in zip(self.variants(self.target, rel), self.variants(self.target, self.CLAUDE_CAP)):
                with self.subTest(policy=policy, tool=tool, path=path):
                    got = self.edit(self.target, path, tool, policy)
                    self.assertEqual(got, self.edit(self.target, ref, tool, policy))
                    self.assertEqual(got, ("ask", "OTHER_ASK") if policy == "strict" else ("", "OTHER_ASK"))

    def test_target_bash_matches_claude_skill(self):
        for policy, cmd, rel in itertools.product(self.POLICIES, self.BASH, self.CODEX_CAPS):
            with self.subTest(policy=policy, cmd=cmd.format(rel)):
                got = self.bash(self.target, cmd.format(rel), policy)
                self.assertEqual(got, self.bash(self.target, cmd.format(self.CLAUDE_CAP), policy))
                self.assertEqual(got[0], "ask" if policy == "strict" else "")

    def test_symlink_to_codex_skill_is_capability(self):
        """Tên trung tính trỏ tới skill của Codex: guard xét đích thật (realpath) như với `.claude/skills`."""
        for rel, name in ((self.CODEX_CAPS[0], "lnk"), (self.CLAUDE_CAP, "lnk-claude")):
            os.symlink(os.path.join(self.target, rel), os.path.join(self.target, name))
        for policy in self.POLICIES:
            with self.subTest(policy=policy):
                self.assertEqual(
                    self.edit(self.target, "lnk", "Write", policy),
                    self.edit(self.target, "lnk-claude", "Write", policy),
                )
                self.assertEqual(
                    self.bash(self.target, "echo x > lnk", policy),
                    self.bash(self.target, "echo x > lnk-claude", policy),
                )
                self.assertEqual(self.edit(self.target, "lnk", "Write", "strict")[0], "ask")

    def test_codex_hooks_json_is_fence_like_claude_settings(self):
        """Dự án đích và repo khung: Edit như `.claude/settings.json` (cổng — mặc định cho chạy, strict hỏi), Bash ghi/xoá/
        đổi quyền/symlink → chặn như gỡ hook (HOOK_BYPASS)."""
        cmds = (*self.BASH, "chmod 000 {}", "ln -sf /dev/null {}", "cp /dev/null {}")
        for root, policy in itertools.product((self.target, self.frame), self.POLICIES):
            for tool in self.TOOLS:
                with self.subTest(root=root, policy=policy, tool=tool):
                    got = self.edit(root, self.HOOKS, tool, policy)
                    self.assertEqual(got, self.edit(root, self.CLAUDE_HOOKS, tool, policy))
                    self.assertEqual(got, ("ask", "OTHER_ASK") if policy == "strict" else ("", "OTHER_ASK"))
            for cmd in cmds:
                with self.subTest(root=root, policy=policy, cmd=cmd):
                    got = self.bash(root, cmd.format(self.HOOKS), policy)
                    self.assertEqual(got, self.bash(root, cmd.format(self.CLAUDE_HOOKS), policy))
                    self.assertEqual(got, ("ask", "HOOK_BYPASS") if policy == "strict" else ("deny", "HOOK_BYPASS"))

    def test_codex_dir_glob_xargs_unknown_cwd_like_claude(self):
        pairs = (
            ("rm -rf .codex", "rm -rf .claude"),
            ("cp x .codex/", "cp x .claude/"),
            ("rm .codex/hook?.json", "rm .claude/setting?.json"),
            ("rm .cod[e]x/hooks.json", "rm .clau[d]e/settings.json"),
            ('cd "$X" && echo x > hooks.json', 'cd "$X" && echo x > settings.json'),
            ("cd .codex && rm hooks.json", "cd .claude && rm settings.json"),
            ("cd .codex && ls | xargs rm", "cd .claude && ls | xargs rm"),
            ("ls .codex | xargs rm", "ls .claude | xargs rm"),
            ("cd .agents/skills/x && ls | xargs rm", "cd .claude/skills/x && ls | xargs rm"),
            ("echo x > ~/.codex/hooks.json", "echo x > ~/.claude/settings.json"),
        )
        for root, policy in itertools.product((self.target, self.frame), self.POLICIES):
            for cmd, ref in pairs:
                with self.subTest(root=root, policy=policy, cmd=cmd):
                    got = self.bash(root, cmd, policy)
                    self.assertEqual(got, self.bash(root, ref, policy))
                    self.assertIn(got[0], ("ask", "deny") if policy == "strict" else ("deny",))
        self.assertEqual(self.bash(self.target, "rm .agents/skills/*/SKILL.md")[0], "ask")  # glob nở ra tệp thật

    def test_unrelated_paths_not_blocked(self):
        for root, policy, rel in itertools.product((self.target, self.frame), self.POLICIES, self.UNRELATED):
            with self.subTest(root=root, policy=policy, rel=rel):
                self.assertEqual(self.edit(root, rel, "Write", policy)[0], "")
                self.assertEqual(self.bash(root, f"echo x > {rel}", policy)[0], "")
        # mẫu khớp ở mọi thư mục con như `.claude/skills` (monorepo) — phía bị bắt của ranh giới
        for rel, ref in (
            (".agents/skills/a", ".claude/skills/a"),
            ("pkg/.codex/agents/a.toml", "pkg/.claude/agents/a"),
        ):
            with self.subTest(rel=rel):
                self.assertEqual(self.edit(self.target, rel), self.edit(self.target, ref))
                self.assertEqual(self.edit(self.target, rel)[0], "ask")

    def test_framework_repo_codex_caps_not_asked(self):
        """Repo khung (không `.xtemplates/`): skill/agent của Codex là sản phẩm đang phát triển như `.claude/skills`."""
        for policy, tool, rel in itertools.product(self.POLICIES, self.TOOLS, self.CODEX_CAPS):
            with self.subTest(policy=policy, tool=tool, rel=rel):
                got = self.edit(self.frame, rel, tool, policy)
                self.assertEqual(got, self.edit(self.frame, self.CLAUDE_CAP, tool, policy))
                self.assertEqual(got[0], "")
        for policy, cmd, rel in itertools.product(self.POLICIES, self.BASH, self.CODEX_CAPS):
            with self.subTest(policy=policy, cmd=cmd.format(rel)):
                got = self.bash(self.frame, cmd.format(rel), policy)
                self.assertEqual(got, self.bash(self.frame, cmd.format(self.CLAUDE_CAP), policy))
                self.assertEqual(got[0], "")

    def test_legit_flows_allowed(self):
        """Sinh lại bằng `install.py` (tiến trình python), khôi phục bằng git, đọc/kiểm, dọn bản `/import` cũ: cho chạy."""
        for root, cmd in itertools.product(
            (self.target, self.frame),
            (
                "python3 .xtemplates/scripts/install.py --harness codex .",
                "python3 scripts/install.py --harness codex /srv/app",
                "git checkout -- .codex/hooks.json",
                "git restore .codex/hooks.json .agents/skills/x/SKILL.md",
                "git add .codex/hooks.json .agents/skills .codex/agents",
                "git diff -- .codex .agents",
                "cat .codex/hooks.json",
                "python3 -m json.tool .codex/hooks.json",
                "ls .codex .agents/skills",
                "rm -rf .codex/hooks",
                "rm -f .codex/hooks.json.bak",
            ),
        ):
            for policy in self.POLICIES:
                with self.subTest(root=root, cmd=cmd, policy=policy):
                    self.assertEqual(self.bash(root, cmd, policy)[0], "")

    def test_codex_adapter_core_matches_claude(self):
        """Đường của Codex qua adapter trung lập (`guard.py core`, ADR-0064): cùng quyết định với `.claude/…` tương ứng."""
        for root, policy in itertools.product((self.target, self.frame), self.POLICIES):
            for rel, ref in ((self.CODEX_CAPS[0], self.CLAUDE_CAP), (self.HOOKS, self.CLAUDE_HOOKS)):
                with (
                    self.subTest(root=root, policy=policy, rel=rel),
                    mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}),
                ):
                    raw = {"tool": "write", "path": os.path.join(root, rel), "project_dir": root}
                    got = self._final(self.g._core_decision(raw), policy)
                    want = self._final(self.g._core_decision({**raw, "path": os.path.join(root, ref)}), policy)
                    self.assertEqual(got, want)

    def test_concurrent_roots_do_not_leak(self):
        """Quyết định theo gốc dự án của từng lời gọi: chạy song song dự án đích và repo khung cho cùng kết quả như tuần tự."""
        jobs = [(root, rel) for root in (self.target, self.frame) for rel in (*self.CODEX_CAPS, self.HOOKS)] * 8
        want = [self.g.edit_decision(rel, root)[0] for root, rel in jobs]
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            got = list(pool.map(lambda j: self.g.edit_decision(j[1], j[0])[0], jobs))
        self.assertEqual(got, want)
        self.assertEqual(set(want), {"ask", ""})


class _FenceRootsMixin:
    """Gốc giả dự án đích (có `.xtemplates/`) và repo khung có đủ tệp hàng rào; quyết định cuối theo chính sách."""

    FILES = (
        ".claude/settings.json",
        ".claude/hooks/guard.py",
        ".codex/hooks.json",
        *(".cursor/hooks.json", ".github/hooks/xt.json", ".grok/hooks/xt.json", ".opencode/plugins/xt.ts"),
        *(".gemini/settings.json", ".github/workflows/ci.yml", ".cursor/rules/a.mdc", ".grok/settings.json"),
        *("src/app.py", "list.txt"),
    )
    POLICIES = ("default", "strict")

    def setUp(self):
        self.g = _guard()
        base = os.path.realpath(self.enterContext(tempfile.TemporaryDirectory()))
        self.target, self.frame = os.path.join(base, "target"), os.path.join(base, "frame")
        for root in (self.target, self.frame):
            for rel in self.FILES:
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                Path(root, rel).write_text("a\n", encoding="utf-8")
        os.makedirs(os.path.join(self.target, ".xtemplates"))
        self.roots = (self.target, self.frame)
        # dự án đích chưa cài adapter host khác: chỉ có hàng rào Claude/Codex
        self.bare = os.path.join(base, "bare")
        for rel in self.FILES:
            if not rel.startswith((".cursor", ".github/hooks", ".grok", ".opencode", ".gemini")):
                os.makedirs(os.path.dirname(os.path.join(self.bare, rel)), exist_ok=True)
                Path(self.bare, rel).write_text("a\n", encoding="utf-8")
        os.makedirs(os.path.join(self.bare, ".xtemplates"))

    # Hành động THÔ ở strict theo mã (khẳng định tuyệt đối, review AUD-SEC-988 🟢-4): câu hỏi nguy hiểm → ask; deny của
    # luật/lỗi tập con (BUDGET bị ném) → deny. Mặc định: luôn deny.
    STRICT_ACT = {"HOOK_BYPASS": "ask", "WIPE_OUTSIDE": "ask", "RULE_DENY": "deny", "BUDGET": "deny"}

    def bash(self, root: str, cmd: str, policy: str = "strict", cwd: str | None = None) -> tuple[str, str]:
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
            out = self.g.bash_decision(cmd, root, cwd)
        if policy != "strict":
            out = self.g.apply_policy(out)
            return str(out.get("decision") or ""), str(out.get("code") or "")
        return str(out.get("decision") or ""), self.g.decide(out).code if out.get("decision") else ""

    def edit(self, root: str, path: str, tool: str = "Write", policy: str = "strict") -> tuple[str, str]:
        payload = {"tool_name": tool, "tool_input": {"file_path": path, "content": "b"}}
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
            out = self.g._rule_decision("edit", payload, root)
        if policy != "strict":
            out = self.g.apply_policy(out)
        return str(out.get("decision") or ""), str(self.g.decide(out).code if policy == "strict" else out.get("code"))

    def assert_blocked(
        self, cmd: str, codes: tuple[str, ...] = ("HOOK_BYPASS",), roots: tuple[str, ...] = (), strict: str = ""
    ):
        """Mặc định: deny với mã trong `codes`; strict: đúng hành động `strict` (rỗng → `STRICT_ACT` của mã)."""
        for root, policy in itertools.product(roots or self.roots, self.POLICIES):
            with self.subTest(root=os.path.basename(root), policy=policy, cmd=cmd):
                act, code = self.bash(root, cmd, policy)
                self.assertIn(code, codes)
                self.assertEqual(act, "deny" if policy == "default" else strict or self.STRICT_ACT[code])

    def assert_allowed(self, cmd: str, roots: tuple[str, ...] = ()):
        for root, policy in itertools.product(roots or self.roots, self.POLICIES):
            with self.subTest(root=os.path.basename(root), policy=policy, cmd=cmd):
                self.assertEqual(self.bash(root, cmd, policy)[0], "")


class CliCacheFenceTest(_FenceRootsMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        installed = Path(self.target, ".xtemplates/scripts/xt.py")
        installed.parent.mkdir()
        installed.touch()
        for root in self.roots:
            for scripts in ("scripts", ".xtemplates/scripts"):
                for package in ("", "xt_app", "xt_checks"):
                    Path(root, scripts, package, "__pycache__").mkdir(parents=True, exist_ok=True)

    def test_cache_writes_follow_cli_layout(self):
        for root, scripts in ((self.frame, "scripts"), (self.target, ".xtemplates/scripts")):
            for package in ("", "xt_app", "xt_checks"):
                cache = Path(scripts, package, "__pycache__")
                member = cache / "sample.pyc"
                self.assert_blocked(f"touch {member}", roots=(root,))
                self.assert_blocked(f"chmod 700 {cache}", roots=(root,))
                self.assert_allowed(f"stat {cache}", roots=(root,))
                for policy in self.POLICIES:
                    with self.subTest(root=root, member=member, policy=policy):
                        self.assertEqual(self.edit(root, str(member), policy=policy), ("deny", "HOOK_BYPASS"))

    def test_application_and_uncertain_ownership(self):
        for root, scripts in ((self.frame, "src"), (self.target, "scripts")):
            path = scripts + "/__pycache__/sample.pyc"
            self.assert_allowed(f"touch {path}", roots=(root,))
            for policy in self.POLICIES:
                with self.subTest(root=root, path=path, policy=policy):
                    self.assertEqual(self.edit(root, path, policy=policy)[0], "")
        self.assert_blocked("touch scripts/__pycache__/sample.pyc", roots=(self.bare,))
        self.assert_blocked("touch .xtemplates/scripts/__pycache__/sample.pyc", roots=(self.bare,))

    def test_cache_path_resolution_and_traversal(self):
        for root, scripts in ((self.frame, "scripts"), (self.target, ".xtemplates/scripts")):
            cache = Path(root, scripts, "__pycache__")
            Path(root, "cache-alias").symlink_to(cache, target_is_directory=True)
            for command in (
                "touch cache-alias/sample.pyc",
                f"cd {scripts} && touch __pycache__/sample.pyc",
                'cd "$dir" && touch sample.pyc',
                f"touch {scripts}/__pycache_?/sample.pyc",
                f"mv {scripts} archived",
                f"find {scripts} -name '__pycache__' -delete",
                f"find ./{scripts} -path './{scripts}/__pycache__' -delete",
                f"find {scripts} -name '__pycache__' -print0 | xargs -0 rm -r",
                f"git restore --source=HEAD~ -- {scripts}",
                f"tar -xf fixtures.tar {scripts}/__pycache__",
            ):
                self.assert_blocked(command, ("HOOK_BYPASS", "BUDGET"), roots=(root,))
            self.assertEqual(self.bash(root, f"find {scripts} -name '*.tmp' -delete", "default")[0], "")
            self.assertNotEqual(self.bash(root, f"find {scripts} -name '*.tmp' -delete", "strict")[1], "HOOK_BYPASS")
            self.assertEqual(self.bash(root, f"find {scripts} -name '*.tmp' -exec rm -f {{}} +", "default")[0], "")
            work = Path(root, scripts)
            self.assert_blocked(f"find {work} -path '{cache}' -delete", roots=(root,))
            self.assert_blocked(f"find {scripts} -name '__pycache__' -exec stat {{}} + -delete", roots=(root,))
        self.assert_allowed("find scripts -name '__pycache__' -delete", roots=(self.target,))

    def test_symlinked_install_keeps_cache_fenced(self):
        installed = Path(self.target, ".xtemplates/scripts/xt.py")
        installed.unlink()
        app_cli = Path(self.target, "scripts/xt.py")
        app_cli.touch()
        installed.symlink_to(app_cli)
        self.assert_blocked("touch scripts/__pycache__/sample.pyc", roots=(self.target,))

    def test_no_project_context_preserves_application_cache(self):
        self.assert_allowed("find src -name '__pycache__' -delete", roots=("",))

    def test_xargs_cache_paths_are_resolved_from_project_and_cwd(self):
        cache = Path(".xtemplates/scripts/__pycache__/sample.pyc")
        app_cache = Path(self.target, "src", cache)
        app_cache.parent.mkdir(parents=True)
        app_cache.touch()
        for command, cwd in (
            (f"ls -d src/{cache} | xargs rm -f", None),
            (f"ls -d {cache} | xargs rm -f", str(Path(self.target, "src"))),
            (f"ls -d {app_cache} | xargs rm -f", None),
            (f"grep -rl cache src/{cache.parent} | xargs rm -f", None),
        ):
            with self.subTest(command=command, cwd=cwd):
                self.assertEqual(self.bash(self.target, command, "default", cwd)[0], "")
                self.assertIn(self.bash(self.target, command, "strict", cwd), (("", ""), ("ask", "OTHER_ASK")))
        self.assert_blocked(f"ls -d {cache} | xargs rm -f", ("HOOK_BYPASS", "BUDGET"), roots=(self.target,))
        self.assert_blocked(f"cd src && ls -d ../{cache} | xargs rm -f", ("BUDGET",), roots=(self.target,))
        declared_cache = Path(self.target, cache.parent)
        declared_cache.rmdir()
        declared_cache.symlink_to(app_cache.parent, target_is_directory=True)
        self.assert_blocked(f"grep -rl cache {cache.parent} | xargs rm -f", ("BUDGET",), roots=(self.target,))

    def test_find_keeps_uncertain_cache_listing_protected(self):
        cache = Path(self.frame, "scripts/__pycache__")
        cleanup = "find scripts -name '*.pyc' -delete"
        listed = "find scripts -name '*.pyc' | xargs rm -f"
        self.assert_allowed(cleanup, roots=(self.frame,))
        self.assert_allowed(listed, roots=(self.frame,))
        for name in ("one.tmp", "two.tmp"):
            (cache / name).touch()
        with patch_used(self.g, "OUTSIDE_SCAN_MAX", 1):
            self.assert_blocked(cleanup, roots=(self.frame,))
            self.assert_blocked(listed, ("BUDGET",), roots=(self.frame,))
            indexed = "git ls-files 'scripts/__pycache__/*.pyc' | xargs rm -f"
            self.assert_blocked(indexed, ("BUDGET",), roots=(self.frame,))
            self.assert_allowed("git ls-files src/app.py | xargs rm -f", roots=(self.frame,))
            self.assert_allowed("find src -name '*.pyc' -delete", roots=(self.frame,))

    def test_concurrent_edits_keep_project_ownership_separate(self):
        path = "scripts/__pycache__/sample.pyc"
        roots = (self.frame, self.target) * 12
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            actions = list(pool.map(lambda root: self.g.edit_decision(path, root)[0], roots))
        self.assertEqual(actions, ["deny", ""] * 12)


class FenceRestoreFromRevTest(_FenceRootsMixin, unittest.TestCase):
    """AUD-SEC-988 (T-3968): git đưa nội dung từ commit/nhánh/tag/stash KHÁC chỉ mục/HEAD vào cây làm việc hay chỉ mục ở
    đường phủ tệp hàng rào (tệp, thư mục cha, `.`, `:/`, glob pathspec) = thay hàng rào bằng bản cũ (`git checkout HEAD~3
    -- .claude/hooks/guard.py`) hay xoá nó (`git restore --source=<rev>` no-overlay) → chặn như ghi hàng rào qua Bash
    (HOOK_BYPASS) ở mọi chính sách. Khôi phục từ chỉ mục/HEAD (đường lùi chuẩn), từ rev cho đường khác, đổi nhánh/kéo/
    gộp: cho chạy."""

    FORMS = (
        "git checkout HEAD~3 -- {}",
        "git checkout HEAD~3 {}",
        "git checkout v1.0 -- {}",
        "git checkout stash@{{0}} -- {}",
        "git checkout -p origin/main -- {}",
        "git checkout --no-overlay HEAD~3 -- {}",
        "git restore --source=HEAD~3 -- {}",
        "git restore --source HEAD~3 {}",
        "git restore -sHEAD~3 {}",
        "git restore -s HEAD~3 --staged --worktree {}",
        "git restore -SW -s HEAD~3 {}",
        "git restore --staged --source=HEAD~3 {}",
        "git reset HEAD~3 -- {}",
        "git -C . --no-pager checkout HEAD~3 -- {}",
        # review 🔴-1: `--end-of-options` chỉ dừng đọc tuỳ chọn — git vẫn tách rev/pathspec theo `--`
        "git checkout --end-of-options HEAD~3 -- {}",
        "git checkout --end-of-options HEAD~3 {}",
        "git reset --end-of-options HEAD~3 -- {}",
        "git --icase-pathspecs checkout HEAD~3 -- {}",
    )
    SPECS = (
        ".claude/hooks/guard.py",
        ".claude/settings.json",
        ".codex/hooks.json",
        ".claude",
        ".codex",
        "./.claude/hooks",
        ":/.codex/hooks.json",
        "':(top).claude'",
        "'.claude/*'",
        "'*.py'",
        "'.cl*'",
        ".cursor/hooks.json",
        ".github/hooks",
    )

    def test_fence_paths_from_rev_blocked(self):
        for form, spec in itertools.product(self.FORMS, self.SPECS):
            self.assert_blocked(form.format(spec))

    def test_whole_tree_from_rev_blocked(self):
        """`.`/`:/`/`*` từ rev: luật vứt cả cây (RULE_DENY) chặn ở pha harden; luật hàng rào chặn cả ở pha build."""
        for form, spec in itertools.product(self.FORMS, (".", ":/", "'*'", "':(top)'")):
            self.assert_blocked(form.format(spec), ("HOOK_BYPASS", "RULE_DENY"))
        with patch_used(self.g, "build_phase", return_value=True):
            for cmd in ("git checkout HEAD~3 -- .", "git restore -s HEAD~3 :/", "git checkout -p HEAD~3"):
                self.assert_blocked(cmd)
            for cmd in ("git checkout -- .", "git restore .", "git reset --hard origin/main", "git checkout -f main"):
                self.assert_allowed(cmd)  # pha build nới vứt thay đổi cục bộ (ADR-0040) — không phải hàng rào

    def test_never_looser_than_baseline_budget(self):
        """Review 🔴-2: lệnh nền chặn BUDGET (lỗi tập con đọc chắc — deny ở MỌI chính sách) giữ deny; câu hỏi của luật
        mới không thay được lỗi đó thành ask ở strict; `restore` không pathspec không bị coi là cả cây."""
        for cmd in (
            "git restore --source=$(git rev-parse HEAD~3) src/app.py",
            "xargs -a list.txt git restore -s HEAD~3 --",
            "git restore --source=$(git rev-parse HEAD~3) .codex/hooks.json",
            "git --git-dir=/tmp/old/.git --work-tree=. restore .codex",
        ):
            self.assert_blocked(cmd, ("BUDGET",), strict="deny")
        self.assert_blocked("GIT_DIR=/tmp/old/.git git checkout-index -a", ("BUDGET",), strict="deny")
        # tách thô (`_rough_budget`): câu hỏi luật mới → BUDGET deny; câu hỏi nguy hiểm của luật cũ giữ mã
        new = {"decision": "ask", "reason": self.g.FENCE_WHY.format(f"x {self.g.FENCE_NEW_TAG}")}
        self.assertEqual(self.g._rough_budget(new, "c")["code"], "BUDGET")
        old = {"decision": "ask", "reason": self.g.FENCE_WHY.format(".claude/settings.json")}
        self.assertEqual(self.g._rough_budget(old, "c"), old)
        self.assertNotIn(":/", str(self.g._fence_restore_asks(["git", "restore", "-s", "x"], [], self.target, None)))

    def test_global_icase_worktree_and_toctou(self):
        """Review 🟠-2: `--icase-pathspecs`/`GIT_ICASE_PATHSPECS` so không phân hoa thường; cây làm việc dời → mọi
        pathspec phủ hàng rào; 🟢-1: "toán hạng đầu là tệp có thật → pathspec" chỉ khi cả lệnh là một lệnh đơn."""
        Path(self.target, "x").write_text("a\n", encoding="utf-8")
        Path(self.frame, "x").write_text("a\n", encoding="utf-8")
        for cmd in (
            "git --icase-pathspecs checkout HEAD~3 -- .CLAUDE/HOOKS/GUARD.PY",
            "GIT_ICASE_PATHSPECS=1 git checkout HEAD~3 -- .CLAUDE/HOOKS/GUARD.PY",
            "export GIT_ICASE_PATHSPECS=1; git restore -s HEAD~3 .Codex",
            "git --work-tree=.claude checkout HEAD~3 -- hooks/guard.py",
            "GIT_WORK_TREE=.codex git restore -s HEAD~3 hooks.json",
            "git branch x HEAD~3 && rm x && git checkout x .claude/hooks/guard.py",
            "touch y && git checkout x .claude/settings.json",  # chặn oan chấp nhận: viết `git checkout -- x f`
            ": > y; git checkout x .claude/settings.json",
            "> y; git checkout x .claude/settings.json",
        ):
            self.assert_blocked(cmd)
        for cmd in (  # chỉ một lệnh đổi được tệp/ref, `x` có thật: pathspec từ chỉ mục
            "git checkout x .claude/hooks/guard.py",
            "true; git checkout x .claude/hooks/guard.py",
            "cd . && git status && git checkout x .claude/hooks/guard.py",
        ):
            self.assert_allowed(cmd)
        self.assert_allowed(
            "git checkout HEAD~3 -- .CLAUDE/HOOKS/GUARD.PY"
        )  # không icase: tệp khác (FS phân hoa thường)

    def test_other_sources_and_wrappers_blocked(self):
        for cmd in (
            'git checkout "$REV" -- .claude/hooks/guard.py',
            "git checkout nofile .claude/settings.json",
            "git read-tree HEAD~3",
            "git read-tree -u -m HEAD~3",
            "git read-tree --empty",
            "git read-tree --prefix=.codex/ HEAD~3:.codex",
            "git reset -p HEAD~3",
            "git checkout -p HEAD~3",
            "git restore -p -s HEAD~3",
            "GIT_INDEX_FILE=/tmp/i git checkout -- .claude/hooks/guard.py",
            "bash -c 'git checkout HEAD~3 -- .claude'",
            "env git restore -s HEAD~3 .codex",
            "git checkout HEAD~3 -- src ':(top).codex'",
            "git checkout HEAD~3 -- ':!src'",
            "git restore -s HEAD~3 ':(exclude)src'",
            "git restore -s HEAD~3 -- ':(icase).CLAUDE/SETTINGS.JSON'",
            "git restore -s HEAD~3 -- ':(attr:x).claude'",
            "git restore -s HEAD~3 -- ':(top'",
            "git restore -s HEAD~3 -- '.c[l]aude'",
            "git show HEAD~3:.claude/hooks/guard.py > .claude/hooks/guard.py",
            "git show HEAD~3:.codex/hooks.json > .codex/hooks.json",
        ):
            self.assert_blocked(cmd)

    def test_cwd_relative_pathspecs(self):
        for cmd in (
            "cd .claude && git checkout HEAD~3 -- hooks",
            "cd .claude/hooks && git restore -s HEAD~3 .",
            "cd src && git checkout HEAD~3 -- ../.codex",
            "cd src && git restore -s HEAD~3 -- ..",
            'cd "$X" && git checkout HEAD~3 -- hooks.json',
            'cd "$X" && git restore -s HEAD~3 settings.json',
            "git -C .claude checkout HEAD~3 -- hooks/guard.py",
            "cd src && git checkout HEAD~3 -- ':/.claude'",
        ):
            self.assert_blocked(cmd, ("HOOK_BYPASS", "RULE_DENY"))
        self.assert_allowed("cd src && git checkout HEAD~3 -- app.py")
        self.assert_allowed("git -C src checkout HEAD~3 -- .claude")  # `src/.claude` không phải hàng rào gốc

    def test_outside_root_icase_and_missing_hooks_dir(self):
        """Pathspec tổ tiên của gốc (`..`, glob ra ngoài) phủ cả hàng rào; đường ngoài không phải tổ tiên thì không;
        `:(icase)` trần = cả cây; gốc chưa có `.claude/hooks` vẫn so glob với tên mẫu."""
        for cmd in ("git restore -s HEAD~3 -- ..", "git checkout HEAD~3 -- '../*'", "git restore -s HEAD~3 ':(icase)'"):
            self.assert_blocked(cmd)
        self.assert_allowed("git checkout HEAD~3 -- /srv/other/x")
        shutil.rmtree(os.path.join(self.frame, ".claude", "hooks"))
        self.assert_blocked("git checkout HEAD~3 -- '.claude/*/guard.py'", roots=(self.frame,))

    def test_unresolved_pathspec_from_rev_budget(self):
        """Đường không đọc chắc (biến, thay lệnh, `--pathspec-from-file`) khi nguồn là rev khác: có thể là hàng rào →
        BUDGET (chặn oan chấp nhận: `git checkout "$REV" -- "$F"` của script — viết đường nguyên văn)."""
        for cmd in (
            'git checkout HEAD~3 -- "$X"',
            'git restore -s HEAD~3 "src/$X"',
            "git checkout HEAD~3 --pathspec-from-file=list.txt",
            "git restore --source=HEAD~3 --pathspec-from-file list.txt",
            "git reset HEAD~3 --pathspec-from-file=- < list.txt",
        ):
            self.assert_blocked(cmd, ("BUDGET",), strict="ask")  # câu hỏi BUDGET (nền cho chạy): ask ở strict
        for cmd in ("git restore -s HEAD~3 -- $(cat list.txt)", "git restore -s HEAD~3 -- `cat list.txt`"):
            self.assert_blocked(cmd, ("BUDGET",), strict="deny")  # lỗi tập con của nền giữ deny

    def test_index_head_and_non_fence_restores_allowed(self):
        """Đường lùi chuẩn (chỉ mục/HEAD) cho hàng rào, rev cho đường khác, đổi nhánh/kéo/gộp/stash: cho chạy."""
        for cmd in (
            "git restore .claude/hooks/guard.py",
            "git restore .codex/hooks.json .cursor/hooks.json .github/hooks/xt.json",
            "git checkout -- .claude/hooks/guard.py",
            "git checkout .claude/hooks/guard.py",
            "git checkout .claude/settings.json .claude/hooks/guard.py",
            "git restore --source=HEAD .claude/hooks/guard.py",
            "git restore -s HEAD -- .codex",
            "git restore -s@ .claude",
            "git checkout HEAD -- .claude/hooks/guard.py",
            "git checkout @ -- .claude",
            "git restore --staged .claude/settings.json",
            "git restore -S -W .claude/settings.json",
            "git reset -- .claude/settings.json",
            "git reset HEAD -- .codex/hooks.json",
            "git reset -q HEAD .codex/hooks.json",
            "git reset HEAD~1",
            "git reset --soft HEAD~1",
            "git checkout --ours -- .claude/settings.json",
            "git checkout -m .claude/settings.json",
            "git checkout -p",
            "git restore -p .claude",
            "git checkout HEAD~3 -- src/app.py",
            "git restore --source=HEAD~3 src/app.py",
            "git checkout main -- src",
            "git restore -s origin/main -- src ':!src/x'",
            "git checkout HEAD~3 -- src ':(exclude).claude'",
            "git checkout main",
            "git checkout HEAD~3",
            "git checkout -b feat origin/main",
            "git checkout -B feat HEAD~3 --",
            "git checkout --detach v1.0",
            "git switch main",
            "git switch -c feat origin/main",
            "git switch --detach HEAD~3",
            "git pull",
            "git pull --rebase origin main",
            "git merge origin/main",
            "git rebase origin/main",
            "git stash",
            "git stash pop",
            "git stash apply stash@{1}",
            "git read-tree HEAD",
            "git show HEAD~3:.claude/hooks/guard.py",
            "git diff HEAD~3 -- .claude",
            "git log -p HEAD~3 -- .codex/hooks.json",
            'git checkout "$BRANCH"',
            'git checkout "$REV" -- src/app.py',
            'git restore -- "$X"',
            "git restore --pathspec-from-file=list.txt",
        ):
            self.assert_allowed(cmd)

    def test_concurrent_decisions_match_sequential(self):
        jobs = [
            (root, cmd)
            for root in self.roots
            for cmd in ("git checkout HEAD~3 -- .claude", "git restore .claude", "git restore -s HEAD~3 src")
        ] * 6
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "strict"}):
            want = [str(self.g.bash_decision(c, r).get("decision") or "") for r, c in jobs]
            with concurrent.futures.ThreadPoolExecutor(8) as pool:
                got = list(pool.map(lambda j: str(self.g.bash_decision(j[1], j[0]).get("decision") or ""), jobs))
        self.assertEqual(got, want)
        self.assertEqual(set(want), {"ask", ""})


class FenceAdapterFilesTest(_FenceRootsMixin, unittest.TestCase):
    """AUD-SEC-989 (T-3969): tệp nối guard mà `install.py --harness` cài cho host khác (ADR-0064 lát B) là hàng rào như
    `.codex/hooks.json` (AUD-SEC-987): Bash ghi/xoá/dời → HOOK_BYPASS; Edit/Write → như `.claude/settings.json`. Ranh
    giới: `.github` chỉ rào `.github/hooks` + `xt.json`; tệp khác của người dùng trong `.cursor/`, `.grok/`, `.opencode/`
    nêu đường cụ thể thì không bị chặn thêm."""

    ADAPTERS = (".cursor/hooks.json", ".github/hooks/xt.json", ".grok/hooks/xt.json", ".opencode/plugins/xt.ts")
    GEMINI = ".gemini/settings.json"
    CLAUDE = ".claude/settings.json"
    BASH = (*CapabilityCodexPathsTest.BASH, "chmod 000 {}", "ln -sf /dev/null {}", "cp /dev/null {}")

    def test_bash_write_delete_blocked_like_codex_hooks(self):
        for rel, cmd in itertools.product((*self.ADAPTERS, self.GEMINI), self.BASH):
            for root, policy in itertools.product(self.roots, self.POLICIES):
                with self.subTest(root=os.path.basename(root), policy=policy, cmd=cmd.format(rel)):
                    got = self.bash(root, cmd.format(rel), policy)
                    self.assertEqual(got, self.bash(root, cmd.format(".codex/hooks.json"), policy))
                    self.assertEqual(got, ("ask", "HOOK_BYPASS") if policy == "strict" else ("deny", "HOOK_BYPASS"))

    def test_edit_like_claude_settings(self):
        """Edit/Write: cho chạy ở mặc định, `strict` hỏi (cổng — sửa kèm lý do, ADR-0018), như `.claude/settings.json`."""
        for rel, root, policy in itertools.product((*self.ADAPTERS, self.GEMINI), self.roots, self.POLICIES):
            with self.subTest(rel=rel, root=os.path.basename(root), policy=policy):
                got = self.edit(root, rel, "Write", policy)
                self.assertEqual(got, self.edit(root, self.CLAUDE, "Write", policy))
                self.assertEqual(got, ("ask", "OTHER_ASK") if policy == "strict" else ("", "OTHER_ASK"))

    def test_dirs_globs_xargs_unknown_cwd(self):
        for cmd in (
            *("rm -rf .cursor", "rm -rf .github/hooks", "rm -rf .grok", "rm -rf .grok/hooks", "rm -rf .opencode"),
            *("rm -rf .opencode/plugins", "rm -rf .gemini", "mv .github/hooks /tmp/h", "cp -r evil/ .cursor/"),
            *("rsync -a evil/ .github/hooks/", "tar -xf a.tar -C .opencode/plugins", "rm .cursor/hook?.json"),
            *("rm .github/hook[s]/xt.json", "rm .gro[k]/hooks/*.json", "rm -f .opencode/*/xt.ts"),
            *('cd "$X" && echo x > xt.json', 'cd "$X" && rm -f xt.ts', 'cd "$X" && rm -f hooks.json'),
            *("cd .github/hooks && rm xt.json", "cd .opencode/plugins && echo > xt.ts", "cd .gemini && rm *"),
            *("cd .cursor && ls | xargs rm -f", "cd .github/hooks && ls | xargs rm -f", "ls .grok/hooks | xargs rm"),
            *("ls -d .github/hooks/* | xargs rm -f", "cd .github && ls -d hooks/* | xargs rm -f"),
            *("cd .github/workflows && ls -d ../hooks/* | xargs rm", "echo .opencode/plugins/xt.ts | xargs rm"),
            *("find .cursor -name '*.json' | xargs rm", "git ls-files .github/hooks | xargs rm"),
            *("rm -rf .github/*", "rm -rf .github/hook?", "git rm -r .github/hooks"),
            # review 🟠-1: glob ở đoạn sau `.github` (xargs)
            *("ls .github/hook?/* | xargs rm -f", "cd .github && ls hook?/* | xargs rm -f"),
            *("ls -d .github/h*/x* | xargs rm -f", "grep -rl xt .github/hooks | xargs rm -f"),
            "ls .claude/hooks .github/workflows | xargs rm -f",  # đoạn dấu chấm cũ (`XARGS_DOT_RE`) vẫn bắt trước
        ):
            self.assert_blocked(cmd, ("HOOK_BYPASS", "BUDGET", "WIPE_OUTSIDE"))
        os.makedirs(os.path.join(self.target, "pkg", ".github", "hooks"))
        Path(self.target, "pkg", ".github", "hooks", "xt.json").write_text("{}\n", encoding="utf-8")
        self.assert_blocked("rm -f pkg/.github/hooks/xt.json", roots=(self.target,))  # monorepo: tệp nối có thật

    # Quyết định NỀN (cefba45d) ghi cứng — (mặc định, strict) ở cả dự án đích lẫn repo khung (review 🟢-4)
    GITHUB_BASELINE = (
        *(("rm -f .github/workflows/ci.yml", "ask"), ("mv .github/workflows/a.yml .github/workflows/b.yml", "ask")),
        *(("rm -rf .github/workflows/old", "ask"), ("cp dependabot.yml .github/", "ask")),
        *(
            ("cp dependabot.yml .github/dependabot.yml", "ask"),
            ("rm -rf .github", "ask"),
            ("mv .github .github.b", "ask"),
        ),
        *(("cd .github/workflows && ls | xargs rm -f", ""), ("find .github/workflows -name '*.yml' | xargs rm -f", "")),
        *(("ls .github/workflows/*.yml | xargs rm -f", ""), ("echo x > .cursor/rules/a.mdc", "")),
        *(("rm -rf .cursor/rules", ""), ("rm -f .grok/settings.json", ""), ("cp x .opencode/agent/", "")),
        *(("echo x > .github/hooks/other.json", ""), ("rm -f .opencode/plugins/mine.ts", "")),
    )

    def test_github_and_user_files_not_blocked_more(self):
        """Ranh giới: thao tác thường trong `.github/workflows`, cả `.github` (không rào cha của `.github/hooks`), tệp khác
        của người dùng trong `.cursor/` `.grok/` `.opencode/` — đúng quyết định nền ghi cứng."""
        for (cmd, strict), root in itertools.product(self.GITHUB_BASELINE, self.roots):
            with self.subTest(root=os.path.basename(root), cmd=cmd):
                self.assertEqual(self.bash(root, cmd, "default")[0], "")
                self.assertEqual(self.bash(root, cmd, "strict")[0], strict)

    def test_not_installed_adapter_not_fenced(self):
        """Review 🟢-2: dự án KHÔNG cài adapter host khác — thư mục/tệp của host đó không phải hàng rào (không có gì để
        bảo vệ), như lọc theo tồn tại của glob; `.claude`/`.codex/hooks.json` vẫn rào. Không thành đường lách: xoá tệp nối
        ở lệnh trước trong cùng lệnh ghép tự nó bị chặn (tệp có thật lúc xét)."""
        for cmd in (
            "git checkout main -- .github",
            "git checkout HEAD~3 -- .cursor",
            "rm -rf .cursor .gemini .grok .opencode .github/hooks",
            "cp x .cursor/",
            "rm -rf .github/* .cursor/* .opencode/*/x.ts",
            "ls -d .github/h*/x* | xargs rm -f",
            "cd .cursor && ls | xargs rm -f",
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(self.bare, cmd, "default"), ("", self.bash(self.bare, cmd, "default")[1]))
                self.assertNotEqual(self.bash(self.bare, cmd, "strict")[1], "HOOK_BYPASS")
        self.assert_blocked("rm -rf .claude/hooks", roots=(self.bare,))
        self.assert_blocked("git checkout HEAD~3 -- .codex", roots=(self.bare,))
        for cmd in (
            "rm -f .cursor/hooks.json; rm -rf .cursor",
            "rm -f .github/hooks/xt.json && git checkout main -- .github",
            "mv .gemini/settings.json /tmp/s && rm -rf .gemini",
        ):
            self.assert_blocked(cmd)

    def test_legit_reads_and_restores_allowed(self):
        for cmd in (
            "cat .cursor/hooks.json .github/hooks/xt.json .grok/hooks/xt.json .opencode/plugins/xt.ts",
            "python3 -m json.tool .github/hooks/xt.json",
            "grep -n xt .opencode/plugins/xt.ts",
            "diff .cursor/hooks.json framework/templates/harness/cursor-hooks.json",
            "git add .cursor/hooks.json .github/hooks/xt.json .grok .opencode/plugins/xt.ts .gemini/settings.json",
            "git diff -- .cursor .github/hooks",
            "git restore .cursor/hooks.json .github/hooks/xt.json .grok/hooks/xt.json .opencode/plugins/xt.ts",
            "git checkout -- .gemini/settings.json",
            "ls .cursor .github/hooks .grok/hooks .opencode/plugins",
            "python3 .xtemplates/scripts/install.py --harness cursor,copilot,grok,opencode .",
            "python3 scripts/install.py --harness cursor,copilot,grok,opencode,gemini /srv/app",
            "rm -f .cursor/hooks.json.bak .github/hooks/xt.json.orig",
        ):
            self.assert_allowed(cmd)

    def test_restore_adapter_from_rev_blocked(self):
        for rel in (*self.ADAPTERS, self.GEMINI, ".grok", ".opencode/plugins"):
            self.assert_blocked(f"git checkout HEAD~3 -- {rel}")
            self.assert_blocked(f"git restore -s HEAD~3 {rel}")

    def test_installer_runs_and_result_fenced(self):
        """`install.py --harness cursor,copilot,grok,opencode` (tiến trình python của khung) cài được; tệp nó cài là hàng
        rào ở dự án đích vừa cài."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import install

        dst = Path(self.target) / "app"
        dst.mkdir()
        with contextlib.redirect_stderr(io.StringIO()):
            rc = install.main([str(dst), "--label", "t", "--harness", "cursor,copilot,grok,opencode"])
        self.assertEqual(rc, 0)
        for rel in self.ADAPTERS:
            with self.subTest(rel=rel):
                self.assertTrue((dst / rel).is_file())
                self.assert_blocked(f"rm -f {rel}", roots=(str(dst),))
                self.assert_allowed(f"git restore {rel}", roots=(str(dst),))

    def test_merge_gate_globs_cover_adapters(self):
        """Hai nhà đồng bộ (AUD-HAR-021): PR đổi tệp nối guard không vào làn nhanh."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        for rel in (*self.ADAPTERS, self.GEMINI):
            with self.subTest(rel=rel):
                self.assertTrue(any(fnmatch.fnmatchcase(rel, p) for p in xt.MERGE_GATE_GLOBS))
                self.assertTrue(
                    any(fnmatch.fnmatchcase(rel, p) for p in (*self.g.GATE_PATTERNS, *self.g.CAPABILITY_PATTERNS))
                )

    def test_adapter_core_matches_codex(self):
        for root, policy, rel in itertools.product(self.roots, self.POLICIES, (*self.ADAPTERS, self.GEMINI)):
            with self.subTest(root=os.path.basename(root), policy=policy, rel=rel):
                with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
                    raw = {"tool": "bash", "command": f"rm -f {rel}", "project_dir": root}
                    got = self.g._core_decision(raw)
                    want = self.g._core_decision({**raw, "command": "rm -f .codex/hooks.json"})
                self.assertEqual(got.get("decision"), want.get("decision"))
                self.assertIn(got.get("decision"), ("ask", "deny"))


class FenceExtractMembersTest(_FenceRootsMixin, unittest.TestCase):
    """AUD-SEC-990 (T-3970): lệnh giải nén có thành viên/mẫu nêu trên dòng lệnh mà đường đích (thư mục giải nén + thành
    viên, cả `--strip-components`, `-P`, glob, thư mục cha) phủ tệp/thư mục hàng rào → chặn như ghi hàng rào qua Bash
    (HOOK_BYPASS) ở mọi chính sách. Ranh giới: giải nén KHÔNG nêu thành viên (cả `-T`/`--files-from`, thành viên hoàn
    toàn động `"$M"`, `git archive … | tar -x`) giữ quyết định nền như `cp -r src/. .`/`rsync -a src/ .` (nội dung guard
    không đọc); giải nén vào thư mục khác không phủ hàng rào giữ nền."""

    TOOLS = (
        "tar -xf a.tar {}",
        "tar -xzf a.tgz {}",
        "tar xf a.tar {}",
        "tar --extract --file=a.tar {}",
        "tar --get -f a.tar {}",
        "tar -xf a.tar -C . {}",
        "tar -xf a.tar --wildcards {}",
        "tar -xf a.tar --exclude=src {}",
        "tar -xf - {}",
        "gtar -xf a.tar {}",
        "bsdtar -xf a.tar {}",
        "busybox tar -xf a.tar {}",
        "unzip -o a.zip {}",
        "unzip a.zip {}",
        "unzip -qo a.zip {} -d .",
        "unzip -o a.zip {} -x src/app.py",
        "busybox unzip -o a.zip {}",
        "7z x a.7z {}",
        "7za x -o. a.7z {}",
        "7zr x a.7z -y {}",
        "cpio -idv {} < a.cpio",
        "cpio -i {}",
        "pax -r -f a.tar {}",
        "ar x a.a {}",
        "jar xf a.jar {}",
        "git archive HEAD~3 | tar -xf - {}",
        "bash -c 'tar -xf a.tar {}'",
        "env tar -xf a.tar {}",
        "TAR_OPTIONS=-v tar -xf a.tar {}",
        "cd src && tar -xf ../a.tar ../{}",
        "tar -xf a.tar -C src/.. {}",
        "tar -xf a.tar {} -C build",
    )
    CLAUDE = (".claude/settings.json", ".claude/hooks/guard.py", ".claude/hooks/new.sh", "./.claude/settings.json")
    PARENTS = (".claude", ".claude/hooks", ".codex", "'.cl*'", "'.claude/*'", "'*.py'", "'.c*/*.json'")
    ADAPTER = (".cursor/hooks.json", ".github/hooks/xt.json", ".gemini/settings.json", ".github/hooks", ".github")

    def test_fence_members_blocked(self):
        for form, member in itertools.product(self.TOOLS, (*self.CLAUDE, ".codex/hooks.json", *self.PARENTS)):
            self.assert_blocked(form.format(member), roots=(*self.roots, self.bare))

    def test_adapter_members_blocked_only_when_live(self):
        """Tệp nối host khác: có thật (dự án đích, repo khung) → chặn; dự án chưa cài adapter đó → không phải hàng rào: mặc
        định cho chạy, strict không HOOK_BYPASS (còn câu hỏi cổng như `cp x .github/…` — AUD-SEC-992)."""
        for form, member in itertools.product(self.TOOLS, self.ADAPTER):
            cmd = form.format(member)
            self.assert_blocked(cmd)
            with self.subTest(root="bare", cmd=cmd):
                self.assertEqual(self.bash(self.bare, cmd, "default")[0], "")
                self.assertNotEqual(self.bash(self.bare, cmd, "strict")[1], "HOOK_BYPASS")

    def test_member_path_forms_blocked(self):
        """Đường đích ghép: bỏ tiền tố, đường tuyệt đối, thư mục động, phần động, không phân hoa thường, `7z -i!`, thư mục
        đang đứng là hàng rào hay cha, thành viên trước `-C`; đổi tên bằng mẫu (`pax -s`; tar/bsdtar: luật sổ nền)."""
        for root in self.roots:
            for cmd in (
                "tar -xf a.tar --strip-components=1 x/.claude",
                "tar -xf a.tar --strip-components=2 x/y/.codex/hooks.json",
                "tar -xzf a.tgz --strip-components 1 -C . pkg/.claude/settings.json",
                f"tar -xf a.tar -P {root}/.claude/settings.json",
                f"tar -xf a.tar -C {os.path.dirname(root)} {os.path.basename(root)}",
                f"unzip -o a.zip -d {root} .codex/hooks.json",
                'tar -xf a.tar -C "$D" .claude',
                'tar -xf a.tar ".claude/$M"',
                "unzip -C a.zip .CLAUDE/SETTINGS.JSON",
                "tar -xf a.tar --ignore-case .Claude",
                "7z x a.7z '-i!.claude/*'",
                "7z x a.7z -ir!.codex",
                "7z e a.7z -o.claude/hooks x/guard.py",
                "cd .claude && tar -xf ../a.tar hooks",
                "cd .claude/hooks && unzip -o ../../a.zip guard.py",
                "tar -xf a.tar .claude -C build",
                "pax -r -s ',^x,.claude,' -f a.tar x",
                "pax -r -s ',^,build/,' -f a.tar",
                # mẫu có phần chữ không phải "cả gói": `.*` phủ `.claude`, `*settings.json` phủ tệp hàng rào
                "tar -xf a.tar --wildcards '.*'",
                "unzip -o a.zip '*settings.json'",
                "7z x a.7z '*/hooks.json'",
                # định nghĩa hàng rào hiện có khớp ở mọi thư mục con (`_match_any`, như `cp x vendor/.claude/settings.json`)
                "unzip -o a.zip -d vendor .claude/settings.json",
                "tar -xf a.tar -C build .claude/hooks/guard.py",
            ):
                self.assert_blocked(cmd, roots=(root,))
        for cmd in ("tar -xf a.tar --transform 's,^x,.claude,' x", "bsdtar -xf a.tar -s ',x,.claude,' x"):
            self.assert_blocked(cmd, ("HOOK_BYPASS", "EVIDENCE_HANDWRITE"), strict="ask")

    def test_redirect_and_interpreter_forms_blocked(self):
        """Dạng đã chặn ở nền giữ chặn: giải nén ra stdout chuyển hướng vào hàng rào, `python -m tarfile|zipfile -e`
        vào thư mục hàng rào."""
        for cmd in (
            "gunzip -c a.gz > .claude/settings.json",
            "zcat a.gz > .codex/hooks.json",
            "tar -xOf a.tar x > .claude/hooks/guard.py",
            "unzip -p a.zip x > .cursor/hooks.json",
            "python3 -m tarfile -e a.tar .claude",
            "python3 -m zipfile -e a.zip .codex",
        ):
            self.assert_blocked(cmd)

    def test_member_flags_stdin_and_git_archive_blocked(self):
        """Review 🟢-1/🟢-5: thành viên qua cờ (`--no-anchored`, `7z -r`, `--include=`, `--add-file=`), qua xargs từ nguồn
        chữ, here-string của `-T -`; `git archive <rev> <pathspec phủ hàng rào> | giải nén vào gốc`."""
        for cmd in (
            "tar -xf a.tar --no-anchored settings.json",
            "tar -xf a.tar --no-anchored guard.py",
            "tar -xf a.tar --no-anchored --wildcards 'set*.json'",
            "7z x a.7z -y -r settings.json",
            "7z x -r a.7z guard.py",
            "bsdtar -xf a.tar --include=.claude/settings.json",
            "tar -xf a.tar --include=.claude/*",
            "tar -xf a.tar --add-file=.claude/hooks/guard.py",
            "echo .claude | xargs tar -xf a.tar",
            "echo .claude/settings.json | xargs unzip -o a.zip",
            "printf '%s\\n' .claude/settings.json | xargs -I{} tar -xf a.tar {}",
            "tar -xf a.tar -T - <<< .claude/settings.json",
            "tar -xf a.tar --files-from=/dev/stdin <<< .codex/hooks.json",
            "git archive HEAD~3 .claude | tar -x",
            "git archive HEAD .claude/hooks/guard.py | tar -xf -",
            "git archive --format=tar HEAD~3 -- .codex | tar -x -C .",
            "git -C . archive v1 '.cl*' | bsdtar -xf -",
            "cd src && git archive HEAD~3 ../.claude | tar -x -C ..",
        ):
            self.assert_blocked(cmd)

    def test_git_archive_into_groups_shells_and_unknown_dirs_blocked(self):
        """Review lượt 2 🟠/🟢-2: vế sau ống là nhóm `( … )`/`{ …; }`, `sh -c`, `eval`, nhiều tầng ống; thư mục không biết
        (`-C "$D"`, `cd "$PWD"`, `cd` trước ống, shell lồng hai tầng) — như luật thành viên coi thư mục động là gốc."""
        for root in self.roots:
            # git-archive(1), EXAMPLES: `git archive --format=tar --prefix=junk/ HEAD | (cd /var/tmp/ && tar xf -)`
            self.assert_blocked(f"git archive --format=tar HEAD~3 .claude | (cd {root} && tar xf -)", roots=(root,))
        for cmd in (
            "git archive HEAD~3 .claude | (tar -x)",
            "git archive HEAD~3 .claude | (cd . && tar -x)",
            "git archive HEAD~3 .claude | sh -c 'tar -x'",
            'git archive HEAD~3 .claude | bash -c "cd . && tar -x"',
            "git archive HEAD~3 .claude | eval tar -x",
            "git archive HEAD~3 .claude | { tar -x; }",
            'git archive HEAD~3 .claude | (cd "$PWD" && tar xf -)',
            'git archive HEAD~3 .claude | tar -x -C "$D"',
            "git archive --format=tar.gz HEAD~3 .claude | gzip -dc | tar -x",
            "git archive HEAD~3 .claude | sh -c 'sh -c \"tar -x -C /tmp/x\"'",
            'cd "$X" && git archive HEAD~3 .claude | tar -x',
            "cd .claude && git archive HEAD~3 . | tar -x",
        ):
            self.assert_blocked(cmd)

    def test_heredoc_list_and_dotdot_whole_members(self):
        """Review lượt 2 🟢-1: thân heredoc không mở rộng của `-T -` đọc như here-string. 🟢-3: thành viên "cả gói" sau
        `..` giải đường rồi xét — vào thư mục phủ hàng rào thì chặn, `../.claude/*` có phần chữ thì chặn."""
        for cmd in (
            "tar -xf a.tar -T - <<EOF\n.claude/settings.json\nEOF",
            "tar -xf a.tar -T - <<'EOF'\n.claude/settings.json\nEOF",
            "tar -xf a.tar --files-from=- <<-E\n\t.codex/hooks.json\n\tE",
            "cd src && tar -xf ../a.tar ../.claude/'*'",
            "cd .claude/skills && tar -xf ../../a.tar ../'*'",
            "cd .claude/hooks && tar -xf a.tar ../../'*'",  # nền đã chặn (thư mục đang đứng là hàng rào)
        ):
            self.assert_blocked(cmd)

    # AUD-SEC-992: nhóm đích ghi khác hàng rào — giải nén có nêu thành viên ra đúng quyết định của `cp x <đích>`
    GROUP_TARGETS = (
        ".autopilot/state.json",
        ".autopilot/evidence/T-001.json",
        "docs/autopilot/STAGE.json",
        ".git/hooks/pre-push",
        ".git/config",
        ".env",
        "certs/server.key",
        ".github/workflows/ci.yml",
        "pyproject.toml",
        "db/migrations/0001_init.sql",
        "tests/test_a.py",
        ".mcp.json",
        ".claude/settings.json",
    )
    GROUP_TOOLS = ("tar -xf a.tar {}", "unzip -o a.zip {}", "cpio -idv {} < a.cpio", "7z x a.7z {}")

    def test_member_targets_decide_like_cp(self):
        for root in self.roots:
            init_git_fixture(Path(root))
            for rel in ("db/migrations/0001_init.sql", "tests/test_a.py", "pyproject.toml"):
                os.makedirs(os.path.dirname(os.path.join(root, rel)) or root, exist_ok=True)
                Path(root, rel).write_text("a\n", encoding="utf-8")
        for rel, form, root, policy in itertools.product(
            self.GROUP_TARGETS, self.GROUP_TOOLS, self.roots, self.POLICIES
        ):
            with self.subTest(rel=rel, form=form, root=os.path.basename(root), policy=policy):
                want = self.bash(root, f"cp x {rel}", policy)
                self.assertNotEqual(want[0] if policy == "strict" else want[1], "")  # nhóm có quyết định thật
                self.assertEqual(self.bash(root, form.format(rel), policy), want)

    def test_scan_deadline_ends_blocked(self):
        """Review 🟠: dạng nhiều `-C` xen thành viên — vòng của luật mới gọi `_tick`: hết hạn quét → BUDGET (deny), không
        chạy tới hết rồi cho; kết thúc trong hạn thì thành viên hàng rào bị chặn."""
        k = 60
        cmd = " ".join(["tar -xf a.tar", *(f"-C d{i} m{i}" for i in range(k)), *(f"n{i}" for i in range(k))])
        with patch_used(self.g, "DECISION_SECONDS", 0.0):
            for policy in self.POLICIES:
                self.assertEqual(self.bash(self.target, cmd + " .claude/settings.json", policy), ("deny", "BUDGET"))
        self.assert_blocked(cmd + " .claude/settings.json", roots=(self.target,))
        self.assert_allowed(cmd, roots=(self.target,))

    # Quyết định NỀN (5fdee31a) ghi cứng — cho chạy ở (mặc định, strict) × (dự án đích, repo khung, chưa cài adapter)
    BASELINE_ALLOWED = (
        # giải nén không nêu thành viên vào gốc/thư mục đang đứng: nội dung guard không đọc (ranh giới, như `cp -r src/. .`)
        *("tar -xf a.tar", "unzip a.zip", "tar -xf a.tar -C .", "7z x a.7z", "cpio -i < a.cpio", "ar x a.a"),
        *("pax -r -f a.tar", "python3 -m tarfile -e a.tar", "python3 -m zipfile -e a.zip .", "jar xf a.jar"),
        *("tar -xf a.tar -T list.txt", "tar -xf a.tar --files-from=list.txt", 'tar -xf a.tar "$M"', 'unzip a.zip "$M"'),
        *("git archive HEAD~3 | tar -x", "curl -fsSL u | tar -xz", "git archive HEAD~3 src | tar -x"),
        # `git archive` pathspec hàng rào ghi ra tệp hay giải vào thư mục khác; tên thành viên qua ống `-T -`
        *("git archive -o out.tar HEAD~3 .claude", "git archive HEAD~3 .claude | tar -x -C /tmp/x"),
        *("git archive -o out.tar HEAD~3 .claude | tar -x", "echo archive | tar -xf - src/app.py"),
        # thành viên "cả gói" (`_whole_member`) = không nêu thành viên (phiên chính quyết, ranh giới A)
        *("tar -xf a.tar .", "tar -xf a.tar ./", "tar -xf a.tar ''", "unzip -o a.zip .", "unzip a.zip '*'"),
        *("tar -xf a.tar --wildcards '*'", "tar --wildcards -xf a.tar './*'", "tar -xf a.tar --wildcards '*/*'"),
        *(
            "7z x a.7z '**'",
            "cpio -idv '**/*' < a.cpio",
            "tar -xf a.tar -P /",
            "tar -xf a.tar --strip-components=1 'x/*'",
        ),
        *('tar -xf a.tar "$M"/"$N"', "tar -xf a.tar -C . './'"),
        "printf '%s\\n' .claude/settings.json | tar -xf a.tar -T -",
        # `cpio -p`: toán hạng là thư mục đích (đích ghi thường của nền), không phải mẫu thành viên (review 🟢-2)
        *("find src | cpio -pdm .", "cpio -pdm build < list.txt", "find . -name '*.py' | cpio -pdm build"),
        # review lượt 2: `git archive` vào thư mục ngoài gốc chắc chắn, không pathspec / pathspec không phủ hàng rào /
        # pathspec cả cây (ranh giới A), không giải nén; thân heredoc có mở rộng hay không phủ hàng rào; cả gói sau `..`
        *("git archive HEAD~3 .claude | (cd /tmp/x && tar xf -)", "git archive HEAD | (cd /tmp/x && tar xf -)"),
        *(
            "git archive HEAD~3 docs | (cd . && tar xf -)",
            "git archive HEAD~3 . | tar -x",
            "git archive HEAD~3 ':/' | tar -x",
        ),
        *("git archive HEAD~3 .claude | sh -c 'cat > x.tar'", "git archive HEAD~3 .claude | { cd /tmp/x && tar -x; }"),
        *("tar -xf a.tar -T - <<EOF\n$X\nEOF", "tar -xf a.tar -T - <<EOF\nsrc/app.py\nEOF"),
        *("cd src && tar -xf ../a.tar ../'*'", "cd src && tar -xf ../a.tar ../.", 'cd src && tar -xf ../a.tar ../"$M"'),
        *(
            "unzip -o a.zip -x src/app.py",
            "unzip -o a.zip -d . -x .claude/settings.json",
            "tar -xf a.tar --exclude=.claude",
        ),
        # vào thư mục khác (luồng hay dùng), cả khi thành viên mang tên hàng rào
        *("tar -xf dist.tar -C build/", "unzip pkg.zip -d vendor/", "tar -xzf node.tgz --strip-components=1 -C /tmp/x"),
        *("tar -xf a.tar -C build .claude", "unzip -o a.zip -d vendor .codex/notes.md", "7z x a.7z -osrc .codex"),
        *("cpio -i -D build .claude < a.cpio", "jar xf a.jar -C build .claude", "tar -xf a.tar -C /tmp/x '*'"),
        *("cd src && tar -xf ../a.tar .claude", "unzip -o a.zip -d /tmp/x '.cl*'", "pax -rw src /tmp/x"),
        # thành viên không phủ hàng rào; chỉ liệt kê/in ra stdout
        *("tar -xf a.tar src/app.py", "tar -xf a.tar x/y z", "unzip a.zip 'docs/*.md'", "7z x a.7z src"),
        *("tar -xf a.tar --strip-components=1 pkg/src", "tar -xf a.tar .claude.bak", "unzip a.zip .codex-notes.md"),
        *(
            "7z e a.7z .claude/settings.json",
            "tar -xOf a.tar .claude/settings.json",
            "unzip -p a.zip .codex/hooks.json",
        ),
        *(
            "tar -tf a.tar .claude",
            "unzip -l a.zip .claude/settings.json",
            "7z l a.7z .claude",
            "cpio -it .claude < a.cpio",
        ),
        *("ar t a.a .claude", "tar -cf out.tar .claude", "zip -r out.zip .claude .codex", "bsdtar -tf a.tar .claude"),
        # archive đọc từ stdin (`< tệp`): đích chuyển hướng không phải thành viên
        *("cpio -idv < .codex/hooks.json", "tar -xf - src/app.py < .claude/settings.json"),
    )

    def test_baseline_decisions_kept(self):
        for cmd in self.BASELINE_ALLOWED:
            self.assert_allowed(cmd, roots=(*self.roots, self.bare))

    def test_strict_keeps_baseline_budget_deny(self):
        """Câu hỏi của luật mới (dấu `FENCE_EXTRACT_TAG`) không thay lỗi tập con đọc chắc của nền (BUDGET, deny ở mọi chính
        sách) thành ask ở strict — `"${a[@]}"` từng thành ask khi `_new_fence_ask` không nhận dấu."""
        for cmd in ('tar -xf a.tar .claude "${a[@]}"', "tar -xf $(cat l) .claude", "tar -xf a.tar .claude `cat l`"):
            self.assert_blocked(cmd, ("BUDGET",), strict="deny")
        new = {"decision": "ask", "reason": self.g.FENCE_WHY.format(f"x {self.g.FENCE_EXTRACT_TAG}")}
        self.assertTrue(self.g._new_fence_ask(new["reason"]))
        self.assertEqual(self.g._rough_budget(new, "c")["code"], "BUDGET")

    def test_concurrent_decisions_match_sequential(self):
        jobs = [
            (root, cmd)
            for root in self.roots
            for cmd in ("tar -xf a.tar .claude", "unzip -o a.zip .codex/hooks.json", "tar -xf a.tar -C build .claude")
        ] * 6
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "strict"}):
            want = [str(self.g.bash_decision(c, r).get("decision") or "") for r, c in jobs]
            with concurrent.futures.ThreadPoolExecutor(8) as pool:
                got = list(pool.map(lambda j: str(self.g.bash_decision(j[1], j[0]).get("decision") or ""), jobs))
        self.assertEqual(got, want)
        self.assertEqual(set(want), {"ask", ""})


class FenceBaselineMonotoneTest(unittest.TestCase):
    """Review AUD-SEC-988 🔴-2: luật hàng rào mới KHÔNG được lỏng hơn guard nền (cefba45d, trước AUD-SEC-988/989) ở bất
    kỳ (lệnh, gốc, chính sách) nào. `tests/fixtures/autonomy/guard_fence_baseline.json`: quyết định nền ghi sẵn cho lệnh
    của review (tấn công, lành, xargs, dự án chưa cài adapter) và mọi dạng khôi phục × pathspec mẫu; độ chặt: deny > ask >
    cho qua (mặc định: sau `apply_policy`; strict: hành động thô)."""

    FIXTURE = ROOT / "tests" / "fixtures" / "autonomy" / "guard_fence_baseline.json"
    RANK = {"": 0, "allow": 0, "ask": 1, "deny": 2}

    def test_never_looser_than_baseline(self):
        g = _guard()
        doc = json.loads(self.FIXTURE.read_text(encoding="utf-8"))
        base = os.path.realpath(self.enterContext(tempfile.TemporaryDirectory()))
        roots = {}
        for name in ("target", "frame", "bare"):
            roots[name] = os.path.join(base, name)
            for rel in doc["files"]:
                if name != "bare" or not rel.startswith(tuple(doc["adapter_dirs"])):
                    Path(roots[name], rel).parent.mkdir(parents=True, exist_ok=True)
                    Path(roots[name], rel).write_text("a\n", encoding="utf-8")
            if name != "frame":
                os.makedirs(os.path.join(roots[name], ".xtemplates"))
        looser = []
        for cmd, root, policy, was in doc["rows"]:
            with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy, "CLAUDE_PROJECT_DIR": roots[root]}):
                out = g.bash_decision(cmd, roots[root])
            now = str((g.apply_policy(out) if policy == "default" else out).get("decision") or "")
            if self.RANK[now] < self.RANK[was]:
                looser.append((cmd, root, policy, was, now))
        self.assertGreaterEqual(len(doc["rows"]), 1000)
        self.assertEqual(looser, [])


class GuardFenceTest(unittest.TestCase):
    """AUD-SEC-046: hàng rào không gỡ được bằng lệnh được phép (ADR-0018 chặn "tắt/bỏ qua hook")."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(HOOKS))
        import guard

        cls.g = guard

    def bash(self, cmd: str) -> str:
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": ""}):
            return str(self.g.apply_policy(self.g.bash_decision(cmd, str(ROOT)))["decision"])

    def edit(self, path: str, tool_input: dict) -> str:
        d, r = self.g.edit_decision(path, str(ROOT), {"file_path": path, **tool_input})
        return str(self.g.apply_policy({"decision": d, "reason": r})["decision"])

    def test_guard_hook_tamper_denied(self):
        for cmd in (
            "rm .claude/hooks/guard.py",
            "rm -f .claude/hooks/pre-bash-guard.sh",
            "mv .claude/hooks/guard.py /tmp/g.py",
            "git rm .claude/hooks/_lib.sh",
            "echo 'exit 0' > .claude/hooks/pre-bash-guard.sh",
            "cp /tmp/x .claude/hooks/guard.py",
            "truncate -s 0 .claude/settings.json",
            "rm -rf .claude",
            "rm -rf .claude/hooks",
            "unlink .claude/settings.local.json",
            "sed -i 's/deny/x/' .claude/hooks/guard.py",
            "python3 -c \"import os; os.remove('.claude/hooks/guard.py')\"",
            "python3 -c \"from pathlib import Path; Path('.claude/settings.json').write_text('{}')\"",
            # D-105 (review #186): script nhắc hàng rào mà không chỉ đọc → chặn (trước là đối chứng cho qua)
            "python3 -c \"import pathlib; s=open('.claude/hooks/guard.py').read(); pathlib.Path('o.txt').write_text(s)\"",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.bash(cmd), "deny")
        for cmd in (
            "git checkout -- .claude/hooks/guard.py",
            "cat .claude/hooks/guard.py",
            "python3 -m ruff format .claude/hooks/guard.py",
            "cp .claude/hooks/guard.py /tmp/g.py",
            "rm -rf .claude/worktrees/x",
            "python3 -c \"import pathlib; print(open('.claude/hooks/guard.py').read())\"",
        ):
            with self.subTest(ok=cmd):
                self.assertEqual(self.bash(cmd), "")

    def test_edit_disable_all_hooks_denied(self):
        on = '{"disableAllHooks": true}'
        for path, inp in (
            (".claude/settings.local.json", {"content": on}),
            (".claude/settings.json", {"old_string": "{", "new_string": '{"disableAllHooks":true,'}),
            (".claude/settings.json", {"edits": [{"old_string": "a", "new_string": on}]}),
            ("/home/u/.claude/settings.json", {"content": on}),
            (".claude/settings.local.json", {"content": '{"env": {"CLAUDE_CODE_SIMPLE": "1"}}'}),
        ):
            with self.subTest(path=path, inp=inp):
                self.assertEqual(self.edit(path, inp), "deny")
        for path, inp in (
            (".claude/settings.json", {"old_string": "a", "new_string": "b"}),
            ("docs/notes.md", {"content": "disableAllHooks là công tắc của Claude Code"}),
            (".claude/settings.json", {"content": '{"disableAllHooks": false}'}),
        ):
            with self.subTest(ok=path, inp=inp):
                self.assertEqual(self.edit(path, inp), "")


class GuardOutsideDirTest(unittest.TestCase):
    """D-097: đích ghi/dời là thư mục NGOÀI dự án (`mv x /tmp`) — không liệt kê cả thư mục (/tmp ≈ 20k mục làm mỗi lệnh
    chậm ~2,5 s); thư mục chứa file cổng đích danh (`~/.claude/settings.json`, `Makefile`) vẫn là cổng."""

    def setUp(self):
        sys.path.insert(0, str(HOOKS))
        import guard

        self.g = guard
        self.root = self.enterContext(tempfile.TemporaryDirectory())
        self.out = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for i in range(300):
            (self.out / f"tmp{i}").touch()

    def raw(self, cmd: str) -> str:
        return str(self.g.bash_decision(cmd, self.root)["decision"] or "")

    def no_listdir(self):
        return patch_used(
            self.g.os, "listdir", side_effect=AssertionError("không được liệt kê thư mục ngoài"), user=self.g
        )

    def counted_scandir(self, seen: list[int]):
        """`os.scandir` đếm số mục guard thật sự đọc ra (mỗi lần gọi một phần tử trong `seen`)."""
        real = os.scandir

        class Counted:
            def __init__(self, path):
                self.it, self.n = real(path), len(seen)
                seen.append(0)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self.it.close()

            def __iter__(self):
                for entry in self.it:
                    seen[self.n] += 1
                    yield entry

        return patch_used(self.g.os, "scandir", side_effect=Counted, user=self.g)

    def test_outside_dir_is_not_listed(self):
        seen: list[int] = []
        with self.no_listdir(), self.counted_scandir(seen):
            for cmd in (f"mv x {self.out}", f"cp a {self.out}/", f"mv x {self.out}/tmp1"):
                self.assertEqual(self.raw(cmd), "", cmd)
                self.assertEqual(self.g.apply_policy(self.g.bash_decision(cmd, self.root))["decision"], "", cmd)
            self.assertEqual(self.g._target_kind(str(self.out), self.root), "")
        self.assertTrue(seen, "thư mục ngoài nhỏ/lớn đều đọc qua scandir có giới hạn")
        self.assertLessEqual(max(seen), self.g.OUTSIDE_SCAN_MAX + 1, seen)  # 300 mục: dừng sớm, không đọc hết

    def test_outside_large_dir_wildcard_gate_not_seen(self):
        """> OUTSIDE_SCAN_MAX mục: chỉ kiểm tên đích danh — mẫu wildcard (`tsconfig*.json`) không thấy (đánh đổi D-097)."""
        (self.out / "tsconfig.base.json").touch()
        self.assertEqual(self.g._target_kind(str(self.out), self.root), "")
        (self.out / "Makefile").touch()
        self.assertEqual(self.g._target_kind(str(self.out), self.root), "gate")

    def test_outside_small_dir_wildcard_gate_strict_asks(self):
        """Thư mục ngoài nhỏ (≤ OUTSIDE_SCAN_MAX mục) xét đủ như trước D-097, kể cả mẫu wildcard."""
        ts = self.out / "ts"
        ts.mkdir()
        for i in range(self.g.OUTSIDE_SCAN_MAX - 1):
            (ts / f"f{i}").touch()
        self.assertEqual(self.raw(f"cp x {ts}/"), "")
        (ts / "tsconfig.base.json").touch()  # đúng OUTSIDE_SCAN_MAX mục: vẫn đọc hết
        for name in ("eslint.config.mjs", ".eslintrc.cjs", "vitest.config.ts", "jest.config.js"):
            other = self.out / name.replace(".", "_")
            other.mkdir()
            (other / name).touch()
            self.assertEqual(self.g._target_kind(str(other), self.root), "gate", name)
        with self.no_listdir():
            self.assertEqual(self.g._target_kind(str(ts), self.root), "gate")
            self.assertEqual(self.raw(f"cp x {ts}/"), "ask")
            self.assertEqual(guard_decision("bash", f"cp x {ts}/", Path(self.root), "strict"), "ask")
            self.assertIsNone(guard_decision("bash", f"cp x {ts}/", Path(self.root), "default"))
        (ts / "one-more").touch()  # vượt ngưỡng → chỉ tên đích danh
        self.assertEqual(self.g._target_kind(str(ts), self.root), "")

    def test_outside_unreadable_dir_falls_back_to_named(self):
        (self.out / "Makefile").touch()
        with patch_used(self.g.os, "scandir", side_effect=PermissionError("denied"), user=self.g):
            self.assertEqual(self.g._target_kind(str(self.out), self.root), "gate")
            self.assertEqual(self.g._target_kind(str(self.out / "nope"), self.root), "")

    def test_slash_target_is_absolute_root_not_project(self):
        """`cp x /`: rel_path("/").rstrip("/") == "" từng bị coi là gốc dự án (có Makefile → cổng)."""
        Path(self.root, "Makefile").touch()
        for t in ("/", "//", "///"):
            self.assertEqual(self.g._target_kind(t, self.root), "", t)
            self.assertFalse(self.g._is_fence(t, self.root), t)
            self.assertEqual(self.raw(f"cp x {t}"), "", t)
            self.assertEqual(self.raw(f"mv x {t}"), "", t)
        self.assertEqual(self.g._target_kind(".", self.root), "gate")  # gốc dự án thật vẫn là cổng
        self.assertEqual(self.raw("cp x ."), "ask")
        for cmd in ("rm -rf /", "rm -rf //", "rm -fr / --no-preserve-root"):
            self.assertEqual(self.g.apply_policy(self.g.bash_decision(cmd, self.root))["decision"], "deny", cmd)

    def test_outside_dir_with_named_gate_file_is_still_gate(self):
        claude = self.out / ".claude"
        claude.mkdir()
        with self.no_listdir():
            self.assertEqual(self.g._target_kind(str(claude), self.root), "")  # chưa có settings.json
            (claude / "settings.json").write_text("{}", encoding="utf-8")
            self.assertEqual(self.g._target_kind(str(claude), self.root), "gate")
            self.assertEqual(self.raw(f"mv x {claude}/"), "ask")  # strict: hỏi như trước
            self.assertEqual(self.g._target_kind(str(self.out), self.root), "")  # settings.json không nằm thẳng ở đây
            (self.out / "Makefile").touch()
            self.assertEqual(self.g._target_kind(str(self.out), self.root), "gate")
        github = self.out / ".github"
        github.mkdir()
        (github / "dependabot.yml").touch()
        with self.no_listdir():
            self.assertEqual(self.g._target_kind(str(github), self.root), "gate")

    def test_project_dir_holding_gate_is_still_listed(self):
        sub = Path(self.root, "sub")
        sub.mkdir()
        self.assertEqual(self.g._target_kind(str(sub), self.root), "")
        (sub / "tsconfig.base.json").touch()  # mẫu có `*`: chỉ thấy được nhờ liệt kê — trong dự án vẫn liệt kê
        self.assertEqual(self.g._target_kind("sub", self.root), "gate")
        self.assertEqual(self.raw("cp x sub/"), "ask")
        self.assertEqual(self.raw("rm -rf sub"), "ask")

    def test_wipe_outside_and_home_claude_unchanged(self):
        # HOME giả có `.claude/settings.json`: máy dev có sẵn, runner CI thì không — test không phụ thuộc máy chạy.
        # Đặt ngoài thư mục tạm (xoá/dời trong đó được guard miễn) và ngoài cây nguồn (AUD-TEST-012).
        parent = self.home_parent()
        home = (
            Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-tmp-home-", dir=parent))).resolve() / "home"
        )
        (home / ".claude").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        self.enterContext(mock.patch.dict(os.environ, {"HOME": str(home)}))
        for cmd in ("rm -rf ~/.claude", "rm -rf /home/user/other", "mv ~/.claude /home/user/other"):
            self.assertEqual(self.g.apply_policy(self.g.bash_decision(cmd, self.root))["decision"], "deny", cmd)

    def home_parent(self) -> Path:
        """Thư mục ghi được, ngoài thư mục tạm của guard và ngoài cây nguồn: `~/.cache`, `~`, rồi thư mục cha của repo. Không
        có → máy dev bỏ qua kèm lý do, CI thì đỏ (AUD-TEST-018: runner đổi HOME/TMPDIR không được làm mất lặng lẽ)."""
        tops = (*self.g.TEMP_DIRS, tempfile.gettempdir(), os.environ.get("TMPDIR", "/tmp"))
        avoid = [Path(os.path.realpath(d)) for d in (*tops, ROOT, self.root)]
        for c in (Path.home() / ".cache", Path.home(), ROOT.parent):
            r = Path(os.path.realpath(c))
            if r.is_dir() and os.access(r, os.W_OK) and not any(r == a or a in r.parents for a in avoid):
                return r
        why = f"mọi chỗ đặt HOME giả đều dưới thư mục tạm hoặc cây nguồn ({avoid}) — guard miễn thư mục tạm"
        if os.environ.get("CI"):
            self.fail(why)
        raise unittest.SkipTest(why)

    def test_home_parent_outside_temp_or_skips(self):
        parent = self.home_parent()
        temps = [Path(os.path.realpath(d)) for d in (*self.g.TEMP_DIRS, tempfile.gettempdir())]
        self.assertFalse(any(parent == t or t in parent.parents for t in temps), parent)
        self.assertNotIn(ROOT, [parent, *parent.parents])
        with patch_used(self.g, "TEMP_DIRS", ("/",)):
            with mock.patch.dict(os.environ, {"CI": ""}), self.assertRaises(unittest.SkipTest):
                self.home_parent()  # mọi lựa chọn dưới "thư mục tạm" → skip có lý do, không đỏ giả
            # AUD-TEST-018: ở CI không được bỏ qua lặng lẽ (mất phủ `rm -rf ~/.claude` mà CI vẫn xanh)
            with mock.patch.dict(os.environ, {"CI": "true"}):
                try:
                    self.home_parent()
                except unittest.SkipTest:
                    self.fail("CI không được bỏ qua test chặn xoá ~/.claude")
                except AssertionError as exc:
                    self.assertIn("thư mục tạm", str(exc))
                else:
                    self.fail("phải đỏ khi mọi chỗ đặt HOME giả nằm dưới thư mục tạm")

    def test_gate_names_by_dir_tail(self):
        names = self.g._gate_names("/x/.claude")
        self.assertIn("settings.json", names)
        self.assertIn("Makefile", names)
        self.assertNotIn("dependabot.yml", names)
        self.assertFalse(any(c in n for n in names for c in "*?["))
        self.assertIn("dependabot.yml", self.g._gate_names("/x/.github"))


# ADR-0076 lát 0: tên lệnh mà luật guard rẽ nhánh, đọc từ mã (không liệt kê tay). "Tên lệnh" theo quy ước của guard:
# `n[0]`/`n[:1]`/`n[:2]` (n = argv đã `normalize`), `posixpath.basename` của một phần tử argv, và biến/tham số mang giá trị
# đó — gán thẳng hay theo từng phần tử bộ, cả hai vế điều kiện (`name, args = (n[0], n[1:]) if n else …`), truyền vào hàm
# khác (`_special_var_why(c, name, args)`). Nhánh: so sánh `==`/`!=`/`in`/`not in` (vế trái mọi `posixpath.basename(…)`
# cũng tính) với chuỗi, bộ chuỗi, bảng cấp module (dict → khoá), và tra bảng theo tên (`BẢNG[name]`, `BẢNG.get(head)`).
# Ngoài tầm (review #526): biến vòng lặp/comprehension (`for head, args in heads`), kết quả hàm phụ (`_heredoc_head(a)`,
# `head, args = _ifs_head(a)`), `normalize(argv)[:1]` ngoài tên `n` — tên rẽ nhánh kiểu đó khai ở `GATE_UNREAD` (lý do +
# lệnh mẫu đổi quyết định); tiền tố hay biểu thức chính quy (`INTERP_RE.fullmatch(n[0])`, `mkfs*`) — tập không biểu diễn.
GATE_HEAD_LEFTS = ("n[0]", "n[:1]", "n[:2]")


# Tên có luật mà bộ đọc không thấy: (bảng của guard hay tên, cách đọc, lệnh mẫu). Mỗi mục phải còn góp tên bộ đọc không
# thấy (bộ đọc mạnh lên thì gỡ mục); với mỗi tên đó, lệnh mẫu (`{N}` = tên, `{F}` = tệp nạp ngầm) cho quyết định guard khác
# tên lạ `zzqx` ở cùng chỗ — phép so hành vi, độc lập với đọc mã. Dò 2026-11-13 bằng bộ đọc mở rộng thử (biến vòng lặp,
# kết quả `_ifs_head`/`_heredoc_head`, `normalize(…)[:1]`, phương thức lớp) trên guard.py: đúng các tên dưới và `popd`.
GATE_UNREAD = (
    ("IMPLICIT_TOOL_HEADS", "`_implicit_tools`: biến comprehension `h for h in heads`", "echo x > {F} && {N}"),
    # T-3945: `HEREDOC_RUN_SAFE` gỡ — bộ đọc thấy mọi tên của nó qua `_shadow_head`/`_stdin_prog`
    # T-3955: `GLOB_COMMANDS` gỡ — tên của nó nay đều có luật rẽ nhánh bộ đọc thấy
    (
        "IFS_TAINT_HEADS for",
        "`_argv_tainted`/`_argv_split_trigger`: `head, args = _ifs_head(argv)`",
        "{N} $X in a; do :; done",
    ),
    ("m4", "`_is_m4`: `normalize(argv)[:1]`", 'echo "syscmd(rm -rf .autopilot)" | {N}'),
    # AUD-HAR-709: tên tệp xt so bằng `XT_FILE_RE.fullmatch(posixpath.basename(…))` (`_xt_named`, luật chữ)
    ("xt.py", "`_xt_named`: `XT_FILE_RE` khớp `xt.py|.pyz|.pyc…`", "{N} stage approve"),
    # T-3945: `alias` gỡ — bộ đọc thấy qua `BASH_BUILTINS` (`_shadow_head`)
)


def _unread_names(g: object, key: str) -> set[str]:
    """Tên của một mục `GATE_UNREAD`: mỗi từ là bảng của guard (lấy chuỗi, bỏ rỗng) hoặc chính tên lệnh."""
    out: set[str] = set()
    for word in key.split():
        table = getattr(g, word, None)
        out |= {word} if table is None else {x for x in table if isinstance(x, str) and x}
    return out


def _scan_reachable(tree: ast.Module) -> list[ast.FunctionDef]:
    """Hàm cấp module của guard mà `_scan_command` gọi tới (bắc cầu, kể cả hàm truyền như giá trị: bảng luật); nhắc tên
    lớp cấp module thì kéo theo mọi phương thức của lớp (bản sao tên `Lớp.phương_thức` — `_CwdUnion` gọi `_cd_moves`)."""
    funcs = {f.name: [f] for f in tree.body if isinstance(f, ast.FunctionDef)}
    for c in (c for c in tree.body if isinstance(c, ast.ClassDef)):
        funcs[c.name] = [_renamed(m, f"{c.name}.{m.name}") for m in c.body if isinstance(m, ast.FunctionDef)]
    seen: dict[str, list[ast.FunctionDef]] = {}
    todo = ["_scan_command"]
    while todo:
        name = todo.pop()
        if name not in seen:
            seen[name] = funcs[name]
            todo += [x.id for f in funcs[name] for x in ast.walk(f) if isinstance(x, ast.Name) and x.id in funcs]
    return [f for fs in seen.values() for f in fs]


def _renamed(fn: ast.FunctionDef, name: str) -> ast.FunctionDef:
    out = copy.copy(fn)
    out.name = name
    return out


def _is_head(e: ast.expr, local: set[str], compare: bool = False) -> bool:
    """`e` mang tên lệnh: `n[0]`…, biến trong `local`, `posixpath.basename` của phần tử argv hay của tên lệnh; ở vế trái
    phép so sánh (`compare`) mọi `posixpath.basename(…)` đều tính (đường dẫn lọt vào thì loại ở `not_heads`)."""
    if isinstance(e, ast.Name):
        return e.id in local
    if isinstance(e, ast.Call) and ast.unparse(e.func) == "posixpath.basename" and e.args:
        return compare or isinstance(e.args[0], ast.Subscript) or _is_head(e.args[0], local)
    return ast.unparse(e) in GATE_HEAD_LEFTS


def _paired(target: ast.expr, value: ast.expr) -> list[tuple[str, ast.expr]]:
    """(biến, biểu thức gán cho nó) theo từng phần tử: `a, b = (x, y) if c else (z, w)` → a←x, b←y, a←z, b←w."""
    if isinstance(value, ast.IfExp):
        return _paired(target, value.body) + _paired(target, value.orelse)
    if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
        return [p for t, v in zip(target.elts, value.elts) for p in _paired(t, v)]
    return [(target.id, value)] if isinstance(target, ast.Name) else []


def _head_flows(
    fn: ast.FunctionDef, heads: dict[str, set[str]], funcs: dict[str, ast.FunctionDef]
) -> set[tuple[str, str]]:
    """(hàm, biến) mới mang tên lệnh do `fn` sinh ra: vế trái phép gán, tham số của hàm được gọi với tên lệnh (theo vị trí,
    dừng ở `*args`)."""
    local = heads[fn.name]
    out: set[tuple[str, str]] = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign):
            out |= {(fn.name, v) for t in node.targets for v, e in _paired(t, node.value) if _is_head(e, local)}
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in funcs:
            args = itertools.takewhile(lambda a: not isinstance(a, ast.Starred), node.args)
            params = [p.arg for p in funcs[node.func.id].args.args]
            out |= {(node.func.id, p) for p, a in zip(params, args) if _is_head(a, local)}
    return {(f, v) for f, v in out if v not in heads[f]}


def _head_vars(funcs: dict[str, ast.FunctionDef]) -> dict[str, set[str]]:
    """Biến/tham số mang tên lệnh ở từng hàm, lan qua phép gán và lời gọi tới điểm bất động."""
    heads: dict[str, set[str]] = {f: set() for f in funcs}
    while new := set().union(*(_head_flows(fn, heads, funcs) for fn in funcs.values())):
        for f, v in new:
            heads[f].add(v)
    return heads


def _branch_tables(node: ast.AST, local: set[str]) -> list[tuple[ast.expr, bool]]:
    """(biểu thức chứa tên, so theo lát `n[:k]`) của nhánh theo tên lệnh tại `node`: so sánh, `BẢNG[tên]`, `BẢNG.get(tên)`."""
    if isinstance(node, ast.Compare) and _is_head(node.left, local, compare=True):
        sliced = ast.unparse(node.left).startswith("n[:")
        eq = (ast.Eq, ast.NotEq, ast.In, ast.NotIn)
        return [(c, sliced) for op, c in zip(node.ops, node.comparators) if isinstance(op, eq)]
    if isinstance(node, ast.Subscript) and _is_head(node.slice, local):
        return [(node.value, False)]
    get = isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get"
    return [(node.func.value, False)] if get and node.args and _is_head(node.args[0], local) else []


def _value_heads(value: object, sliced: bool) -> set[str]:
    """Chuỗi trong giá trị bảng; so với `n[:k]` thì phần tử là bộ và lấy từ đầu."""
    if isinstance(value, str):
        return {value}
    items = list(value) if isinstance(value, (set, frozenset, dict, tuple, list)) else []
    return {x for x in items if isinstance(x, str)} | {
        x[0] for x in items if sliced and isinstance(x, (tuple, list)) and x and isinstance(x[0], str)
    }


def _node_heads(g: object, node: ast.expr, sliced: bool, tables: set[str]) -> set[str]:
    """Tên lệnh ở vế phải phép so sánh; bảng cấp module dùng tới ghi vào `tables`; biến cục bộ → rỗng."""
    if isinstance(node, ast.Constant):
        return {node.value} if isinstance(node.value, str) else set()
    if isinstance(node, ast.List) and sliced:
        return _node_heads(g, node.elts[0], False, tables) if node.elts else set()
    if isinstance(node, ast.Name) and isinstance(getattr(g, node.id, None), (set, frozenset, dict, tuple, list)):
        tables.add(node.id)
        return _value_heads(getattr(g, node.id), sliced)
    parts = {
        ast.Tuple: lambda: node.elts,
        ast.List: lambda: node.elts,
        ast.Set: lambda: node.elts,
        ast.Starred: lambda: [node.value],
        ast.Subscript: lambda: [node.value],  # `PERM_CMDS[3:]` → cả bảng (chiều rộng)
        ast.BinOp: lambda: [node.left, node.right],
    }.get(type(node), lambda: [])()
    return set().union(*(_node_heads(g, p, sliced, tables) for p in parts))


def _branched_heads(g: object, tree: ast.Module) -> tuple[set[str], set[str]]:
    """(tên lệnh mà luật rẽ nhánh, tên bảng cấp module chứa chúng) trên các hàm `_scan_command` gọi tới."""
    names: set[str] = set()
    tables: set[str] = set()
    funcs = {f.name: f for f in _scan_reachable(tree)}
    heads = _head_vars(funcs)
    for fn in funcs.values():
        for node in ast.walk(fn):
            for expr, sliced in _branch_tables(node, heads[fn.name]):
                names |= _node_heads(g, expr, sliced, tables)
    return names, tables


class GuardGateNamesTest(unittest.TestCase):
    """ADR-0076 lát 0, D-434: `_GATE_BRANCHED` (tên lệnh có luật) đúng bằng tập tên rẽ nhánh mà bộ đọc mã thấy trên luật
    của `_scan_command` (bắc cầu) cộng `GATE_UNREAD` (tên bộ đọc không thấy, mỗi tên có lệnh mẫu đổi quyết định guard),
    chia đôi thành `GATE_NAMES` (kích hoạt cổng) và `GATE_PASSIVE` (ghim nguyên văn ở `PASSIVE_PIN`) — thêm nhánh theo tên
    mới ở dạng bộ đọc thấy mà quên ghi thì đỏ; tên tự thêm tay ngoài các nhánh đó đỏ; mọi đổi `GATE_PASSIVE` đỏ tới khi
    sửa ghim. Ngoài tầm (review #526): tên rẽ nhánh ở dạng bộ đọc không thấy mà chưa khai `GATE_UNREAD`; tên khớp tiền
    tố/biểu thức chính quy (`python3.12`, `mkfs.ext4`, `git-push`) — lát 6 dùng `_is_ruled_name`, không dùng riêng tập.
    Phép so hành vi chỉ chạy trên tên của `GATE_UNREAD`: đo 2026-11-13, 23 lệnh mẫu chung chỉ phân biệt 136/341 tên có
    luật với tên lạ — tên còn lại cần lệnh mẫu riêng từng tên, nên phần đó vẫn dựa vào bộ đọc mã."""

    # Ghim `GATE_PASSIVE` (review #526, AUD-SEC-725): nhóm → tên; mọi đổi tập thụ động phải hiện trong diff của test này.
    PASSIVE_PIN = {
        # D-434: `python3 scripts/xt.py …` không qua cổng; cờ có mở rộng (`python3 -$X '…'`) chặn bằng luật hẹp D-435
        "trình thông dịch không phải shell": frozenset({"python", "python3", "node", "perl", "ruby", "php"}),
        # đọc tệp/luồng, ghi stdout; ngoại lệ có từ trước ghi ở comment `GATE_PASSIVE` (`less -o`); rg/ugrep/ag/ack/bat
        # ở `GATE_NAMES` vì cờ chạy chương trình (`READER_EXEC_OPTS`, AUD-SEC-727); `less` cũng vậy (lesskey, AUD-SEC-792)
        "đọc, lọc, so, tìm, xem": frozenset(
            {"cat", "tac", "head", "tail", "wc", "grep", "egrep", "fgrep", "zgrep", "diff"}
            | {"cmp", "jq", "cut", "tr", "more"}
        ),
        # in chữ hay giá trị; `printf` ở `GATE_NAMES` (D-439: `printf -v` ghi biến)
        "in chữ, không ghi": frozenset({"echo", "true", "false", ":", "date"}),
        # D-503: tạo tệp/thư mục tạm tên ngẫu nhiên — `$(mktemp …)` là đường mới (`_subst_computed`)
        "tạo đường tạm mới": frozenset({"mktemp"}),
        # T-3951: công cụ kiểm chỉ đọc (`FENCE_CHECKERS`), lọc dữ liệu đọc fd (`FD_DATA_OK`)
        "kiểm mã chỉ đọc, lọc cột/dòng": frozenset(
            "actionlint bandit codespell flake8 pylint pyright yamllint column comm fmt fold nl paste".split()
        ),
        "thông tin hệ thống, tiến trình, tên lệnh": frozenset(
            {"nproc", "pwd", "whoami", "hostname", "uname", "id", "ps", "pgrep", "printenv", "type", "which"}
        ),
        "kiểm đường dẫn, siêu dữ liệu, tổng kiểm": frozenset(
            {"ls", "test", "[", "[[", "basename", "dirname", "readlink", "realpath", "stat", "file", "du", "cksum"}
            | {"md5sum", "sha1sum", "sha224sum", "sha256sum", "sha384sum", "sha512sum", "b2sum"}
        ),
        # T-3945: builtin điều khiển job/luồng/giới hạn (không ghi tệp, không chạy lệnh từ đối số), từ khoá đóng khối
        "builtin không ghi, từ khoá đóng": frozenset(
            {"bg", "fg", "jobs", "disown", "dirs", "times", "help", "history", "caller", "break", "continue", "exit"}
            | {"return", "shift", "suspend", "logout", "ulimit", "umask", "unalias", "done", "fi", "esac"}
        ),
    }

    # Bảng tên lệnh ghi tệp, xoá, chạy lệnh từ đối số, ra mạng, cài gói hay ghi biến theo tên đối số của guard: không tên
    # nào của `GATE_PASSIVE` được thuộc chúng, trừ trình thông dịch không phải shell (D-434 — `XARGS_WRITERS`,
    # `GLOB_COMMANDS` có `python3`). Ngoại lệ đã biết ghi ở comment `GATE_PASSIVE` (guard.py).
    ACTIVE_TABLES = (
        *("FILE_WRITERS", "SED_NAMES", "AWK_NAMES", "TAR_NAMES", "SEVEN_ZIP", "UNPACK_HEADS", "PERM_CMDS"),
        *("XARGS_WRITERS", "XARGS_FILE_EDITORS", "REUSE_DELETERS", "GO_DELETERS", "GO_MODELLED", "GO_CHECKERS"),
        *("GLOB_COMMANDS", "SHELLS", "WRAPPERS", "RUNNERS", "SHELL_JOIN_RUNNERS", "RUN_F_FLAG_HEADS", "CALLBACK_OPTS"),
        *("FETCHERS", "CLOUD_COPIERS", "REMOTE_COPY", "REMOTE_SHELLS", "STREAM_SENDERS", "GIT_DIR_COPIERS"),
        *("DB_CLIENTS", "PKG_ADD", "PKG_WRAPPERS", "ASK_CMDS", "DESTROY_CMDS", "AGENT_SELF_APPROVE"),
        *("GIT_DASHED_REWRITERS", "DECLARE_CMDS", "VAR_WRITER_CMDS", "HOME_VAR_HEADS", "GIT_CFG_VAR_HEADS"),
        "READER_EXEC_OPTS",
    )

    @classmethod
    def setUpClass(cls):
        cls.g = _guard()
        names, cls.tables = _branched_heads(cls.g, ast.parse((HOOKS / "guard.py").read_text(encoding="utf-8")))
        # So bằng basename của ĐƯỜNG DẪN (tệp sổ, `.git`) hay tên hàm thư viện khi đọc mã trình thông dịch
        # (`_exec_argv`): không phải tên lệnh
        cls.not_heads = {".git", "create_subprocess_exec", *cls.g.NODE_FILE_EXEC, *cls.g.EVIDENCE_NAMES}
        cls.not_heads |= set(cls.g.STAGE_LEDGER.split("/")[:-1])  # thư mục tệp sổ: `docs`, `autopilot`
        cls.names = names - cls.not_heads
        cls.base = {"git", "gh", "eval", "source"} | cls.g.SHELLS | cls.g.WRAPPERS

    def test_extractor_sees_known_branches(self):  # bộ đọc mã còn thấy nhánh đã biết (không âm thầm trả rỗng)
        known = {"rm", "chmod", "chown", "cp", "mv", "tee", "sed", "find", "dd", "ln", "xargs", "git", "gh", "eval"}
        self.assertLessEqual(known | {"source", "sudo", "psql", "curl", "python3", "echo", "cat"}, self.names)
        self.assertLessEqual({"SHELLS", "WRAPPERS", "DB_CLIENTS", "PERM_CMDS", "COPY_OPT_TABLES"}, self.tables)
        # Nhánh qua biến gán từ bộ có điều kiện (`write_targets`), biến `head` (`secret_exfil`, `_go_reader`), tham số
        # truyền qua lời gọi (`_special_var_why`), tra bảng theo tên (`HOME_VAR_FLAG_HEADS.get(head)`) — review #525
        self.assertLessEqual(
            {"pax", "split", "csplit", "printenv", "prettier", "aider", "read", "let", "wait"}, self.names
        )
        self.assertLessEqual({"FILE_WRITERS", "GO_CHECKERS", "AGENT_SELF_APPROVE", "HOME_VAR_FLAG_HEADS"}, self.tables)

    def test_extractor_flows(self):  # từng đường mang tên lệnh, trên mã giả (không phụ thuộc guard.py hiện có)
        src = (
            "def _scan_command(n, argv, p):\n"
            "    name, args = (n[0], n[1:]) if n else ('', [])\n"  # bộ + hai vế điều kiện
            "    head = posixpath.basename(argv[0])\n"  # basename của phần tử argv
            "    b = posixpath.basename(p)\n"  # basename của đường dẫn: không phải tên lệnh
            "    _callee(args, name)\n"  # tham số theo vị trí
            "    _star(*args, name)\n"  # sau `*args` không biết vị trí: bỏ
            "    return name == 'a1' or head in ('a2',) or b == 'x1' or GET.get(head) or SUB[name]"
            " or posixpath.basename(p) == 'a6' or K(n)\n"
            "def _callee(c, nm):\n"
            "    return nm != 'a3'\n"
            "def _star(x, y):\n"
            "    return y == 'x2'\n"
            "class K:\n"  # lớp được nhắc: phương thức của nó tính (review #526: `popd` ở `_CwdUnion` → `_cd_step`)
            "    def m(self, n):\n"
            "        return n[0] == 'a7'\n"
            "class U:\n"  # lớp không ai nhắc: bỏ
            "    def m(self, n):\n"
            "        return n[0] == 'x3'\n"
        )
        g = type("G", (), {"GET": {"a4": 1}, "SUB": {"a5": 2}})
        want = ({"a1", "a2", "a3", "a4", "a5", "a6", "a7"}, {"GET", "SUB"})
        self.assertEqual(_branched_heads(g, ast.parse(src)), want)

    def test_every_branched_name_classified(self):
        missing = sorted(self.names - self.g._GATE_BRANCHED)
        self.assertEqual(
            missing, [], "tên luật rẽ nhánh chưa thuộc _GATE_BRANCHED (guard.py; xếp vào GATE_PASSIVE nếu thụ động)"
        )

    def test_names_and_passive_partition_branched(self):  # mỗi tên có luật thuộc đúng MỘT trong hai tập
        self.assertLessEqual(self.g.GATE_PASSIVE, self.g._GATE_BRANCHED, "GATE_PASSIVE có tên ngoài _GATE_BRANCHED")
        self.assertEqual(self.g.GATE_NAMES | self.g.GATE_PASSIVE, self.g._GATE_BRANCHED)
        self.assertEqual(sorted(self.g.GATE_NAMES & self.g.GATE_PASSIVE), [], "tên ở cả GATE_NAMES lẫn GATE_PASSIVE")

    def test_passive_not_in_active_tables(self):  # review #525: `tee`/`sed`/`sort` chuyển sang GATE_PASSIVE → đỏ
        checked = self.g.GATE_PASSIVE - (self.g.INTERPRETERS - self.g.SHELLS)
        hits = {t: sorted(checked & set(getattr(self.g, t))) for t in self.ACTIVE_TABLES}
        self.assertEqual({t: h for t, h in hits.items() if h}, {}, "GATE_PASSIVE có tên ghi/chạy lệnh/ra mạng")
        self.assertEqual(
            self.g.GATE_PASSIVE & self.g.INTERPRETERS, {"python", "python3", "node", "perl", "ruby", "php"}
        )

    def test_no_unbranched_name(self):
        unread = set().union(*(_unread_names(self.g, key) for key, _, _ in GATE_UNREAD))
        extra = sorted(self.g._GATE_BRANCHED - self.names - self.base - unread)
        self.assertEqual(
            extra, [], "_GATE_BRANCHED có tên không luật nào rẽ nhánh (nhánh bộ đọc không thấy: GATE_UNREAD)"
        )
        self.assertFalse(self.g._GATE_BRANCHED & self.not_heads)

    def test_unread_entries_live(
        self,
    ):  # review #526: mục `GATE_UNREAD` còn góp tên bộ đọc không thấy, đều đã phân loại
        for key, why, _ in GATE_UNREAD:
            names = _unread_names(self.g, key)
            self.assertTrue(names - self.names, f"{key} ({why}): bộ đọc đã thấy hết — gỡ mục khỏi GATE_UNREAD")
            self.assertLessEqual(names, self.g._GATE_BRANCHED, f"{key}: thiếu ở _GATE_BRANCHED")

    def test_unread_names_change_decision(self):  # so hành vi: tên khai ngoài bộ đọc có luật thật (review #526)
        for key, why, probe in GATE_UNREAD:
            for name in sorted(_unread_names(self.g, key) - self.names):
                loads = self.g.IMPLICIT_LOADS.get(self.g.IMPLICIT_TOOL_HEADS.get(name, ""), ())
                f = next((x for x in loads if "*" not in x), "")
                with self.subTest(name=name, why=why):
                    self.assertNotEqual(
                        guard_decision("bash", probe.format(N=name, F=f)),
                        guard_decision("bash", probe.format(N="zzqx", F=f)),
                    )

    def test_passive_pinned(self):  # review #526 (AUD-SEC-725): `.`/`trap`/`gzip`… chuyển sang GATE_PASSIVE → đỏ
        groups = list(self.PASSIVE_PIN.values())
        self.assertEqual(sum(map(len, groups)), len(frozenset().union(*groups)), "tên ghim ở hai nhóm")
        self.assertEqual(self.g.GATE_PASSIVE, frozenset().union(*groups))

    def test_gate_keeps_ruled_core(self):  # git/gh, shell, eval/source, trình bọc luôn kích hoạt cổng
        self.assertLessEqual(self.base, self.g.GATE_NAMES)
        self.assertLessEqual({"python3", "node", "echo", "cat", "ls", "grep"}, self.g.GATE_PASSIVE)  # ADR-0076, D-432

    def test_sets_frozen(self):
        for s in (self.g.GATE_NAMES, self.g.GATE_PASSIVE, self.g._GATE_BRANCHED):
            self.assertIsInstance(s, frozenset)
            self.assertTrue(all(isinstance(x, str) and x for x in s))


if __name__ == "__main__":
    unittest.main()
