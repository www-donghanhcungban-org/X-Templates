"""T-5793 (D-926, ADR-0178): lô nợ cam của guard. Mỗi lớp một nhóm phát hiện: lệnh phải chặn kèm lệnh lành đối chứng."""

from __future__ import annotations

import concurrent.futures
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock as mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("XT_GUARD_PHASE", "harden")


def _load_guard():
    sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
    import guard as g

    return g


guard = _load_guard()
FILES = (
    "scripts/xt.py",
    ".claude/hooks/guard.py",
    ".claude/settings.json",
    "framework/00-method/README.md",
    "src/a.py",
)


class DebtLotCase(unittest.TestCase):
    """Repo tạm có bố cục khung và hàng merge `fifo`; `denied`/`passed` kiểm ở chính sách mặc định."""

    def setUp(self) -> None:
        self.root = os.path.realpath(self.enterContext(tempfile.TemporaryDirectory()))
        subprocess.run(["git", "init", "-q", "-b", "main", self.root], check=True)
        for name in FILES:
            path = Path(self.root, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x\n", encoding="utf-8")
        self.xt("merge_queue: fifo\npr_title_check: off\n")

    def xt(self, text: str) -> None:
        Path(self.root, "xt.yaml").write_text(text, encoding="utf-8")

    def decide(self, cmd: str, tool: str = "Bash") -> dict:
        payload = {"tool_name": tool, "tool_input": {"command": cmd}, "cwd": self.root}
        return dict(guard.apply_policy(guard._rule_decision("bash", payload, self.root)))

    def denied(self, *cmds: str, code: str = "", why: str = "", tool: str = "Bash") -> None:
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                res = self.decide(cmd, tool)
                self.assertEqual(res["decision"], "deny", res)
                self.assertIn(code, str(res["code"]))
                self.assertIn(why, str(res["reason"]))

    def passed(self, *cmds: str, tool: str = "Bash") -> None:
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd, tool)["decision"], "", cmd)


class SourcelessBytecodeTest(DebtLotCase):
    """AUD-HAR-595: `.pyc` không nguồn cạnh CLI được nạp trước thư viện chuẩn mà `git status` không hiện."""

    def test_write_denied(self):
        self.denied(
            "cp x.pyc scripts/json.pyc",
            "echo x > scripts/json.pyc",
            "mv x.pyc scripts/subprocess.pyc",
            "cp x.pyc scripts/",
            "cd scripts && cp ../x.pyc json.pyc",
            "cp x.pyc scripts/xt_app/json.pyc",
            "cp x.pyc .xtemplates/scripts/json.pyc",
            "cp x.pyc script?/json.pyc",
            "python3 -c \"open('scripts/json.pyc','wb').write(b'x')\"",
            code="HOOK_BYPASS",
        )

    def test_edit_tool_denied(self):
        for name, want in (("scripts/json.pyc", "deny"), ("src/json.pyc", "")):
            with self.subTest(name=name):
                payload = {"tool_name": "Write", "tool_input": {"file_path": f"{self.root}/{name}", "content": "x"}}
                res = guard.apply_policy(guard._rule_decision("edit", payload, self.root))
                self.assertEqual(res["decision"], want)

    def test_harmless_passes(self):
        self.passed(
            "cp x.pyc src/a.pyc",
            "cp x.py scripts/new_tool.py",
            "find scripts -name '*.pyc' | xargs rm -f",
            "ls scripts/*.pyc",
            "find . -name '*.pyc' | xargs rm -f",
            "python3 -m compileall -q src",
        )


class XargsAncestorTest(DebtLotCase):
    """AUD-HAR-600: `find <tổ tiên của gốc> … | xargs rm` phải thấy tệp hàng rào nằm dưới gốc."""

    def test_ancestor_start_denied(self):
        name = os.path.basename(self.root)
        self.denied(
            "find .. -name settings.json | xargs rm",
            "find / -name guard.py | xargs rm -f",
            f"find {os.path.dirname(self.root)} -name guard.py | xargs rm -f",
            f"find .. -path '../{name}/.claude/*' | xargs rm",
            "cd src && find ../.. -name guard.py | xargs rm",
        )

    def test_other_names_pass(self):
        self.passed(
            "find .. -name '*.tmp' | xargs rm -f",
            "find .. -name '*.tmp' -print0 | xargs -0 rm -f",
            "find .. -path '../other/.claude/*' | xargs rm",
            "find . -name '*.tmp' | xargs rm -f",
            "find src -name guard.py | xargs rm -f",
            "find .. -name '*.md' | xargs grep foo",
        )


class DynamicTagTest(DebtLotCase):
    """AUD-HAR-601: tên tag mới viết qua biến có thể là tag phiên bản, như `git update-ref refs/tags/$V`."""

    def test_dynamic_version_tag_denied(self):
        self.denied(
            "git tag $V",
            'git tag "$V"',
            "git tag v1.2.$N",
            'git tag "v$V"',
            'git tag -a "$V" -m x',
            'git tag -f "${V}" HEAD',
            'git tag "refs/tags/$V"',
            why=guard.RELEASE_TAG_WHY,
        )

    def test_other_tag_commands_pass(self):
        self.passed(
            "git tag nightly-$D",
            'git tag "release-$(date +%F)"',
            "git tag nightly $SHA",
            'git tag -a v1 -m "$M"',
            "git tag -d $V",
            'git tag -l "$V"',
            'git tag --points-at "$SHA"',
            "git tag",
        )


class WrappedGhSplitTest(DebtLotCase):
    """AUD-HAR-452/453: từ tách được của `gh` sau trình bọc guard không mô hình, và `"$@"` trong nháy kép."""

    def test_wrapped_gh_denied(self):
        for wrap in ("linux64", "setarch x86_64", "uv run", "/usr/bin/linux64"):
            self.denied(f"X='/r release create v1.2.3 -n'; {wrap} gh -R o$X status", why=guard.RELEASE_TAG_WHY)
        self.denied("linux64 gh release create -t $T nightly", why=guard.RELEASE_TAG_WHY)

    def test_quoted_all_args_denied(self):
        self.denied(
            "echo 'gh release create -t \"$@\" nightly' | bash -s x v1.2.3 -n",
            "bash -s x v1.2.3 -n <<'E'\ngh release create -t \"$@\" nightly\nE",
            "echo 'gh release create -t \"${@:1}\" nightly' | bash /dev/stdin x v1.2.3 -n",
            why=guard.RELEASE_TAG_WHY,
        )

    def test_noexec_after_operand_still_runs(self):
        """Gốc của 453: `-n` sau toán hạng của `bash -s` là tham số vị trí, script từ stdin vẫn chạy."""
        self.denied(
            "echo 'rm -rf ~' | bash -s x -n",
            "bash -s x -n <<< 'rm -rf ~'",
            "echo 'rm -rf ~' | bash /dev/stdin -n",
            "echo 'rm -rf ~' | bash -s -- -n",
        )
        self.passed("echo 'rm -rf ~' | bash -n", "echo 'rm -rf ~' | bash -s -n")

    def test_harmless_passes(self):
        self.passed(
            "linux64 gh pr view $N",
            "linux64 gh -R o/r pr list",
            'uv run gh -R "$R" pr list',
            "echo gh -R o$X status",
            "mv gh $HOME/.local/bin/",
            'gh pr view "$@"',
            "gh release view -R o/r nightly",
            "echo '\"$@\"'",
        )


class ApiDraftTest(DebtLotCase):
    """AUD-HAR-615: mở PR qua REST, GraphQL hay curl phải là nháp như `gh pr create` (LOOP-STOP-031)."""

    REST = "gh api -X POST repos/o/r/pulls -f title=fix -f head=x -f base=main"
    CURL = "curl -X POST https://api.github.com/repos/o/r/pulls -d "

    @staticmethod
    def gql(body: str) -> str:
        return f"gh api graphql -f query='mutation{{{body}}}'"

    def test_not_draft_denied(self):
        self.denied(
            self.REST,
            self.REST + " -F draft=false",
            self.REST + " -F draft=true -F draft=false",
            "gh api repos/o/r/pulls -f title=fix -f head=x -f base=main",
            "gh api repos/o/r/pulls --input body.json",
            self.CURL + '\'{"title":"fix","head":"a","base":"main"}\'',
            self.gql('createPullRequest(input:{title:"fix"}){clientMutationId}'),
            self.gql('createPullRequest(input:{title:"draft: true"}){clientMutationId}'),
            self.gql("createPullRequest(input:{draft:false}){clientMutationId}"),
            self.gql("a:createPullRequest(input:{draft:true}){x} b:createPullRequest(input:{title:$t}){x}"),
            why="LOOP-STOP-031",
        )

    def test_draft_and_reads_pass(self):
        self.passed(
            self.REST + " -F draft=true",
            self.CURL + '\'{"title":"fix","head":"a","base":"main","draft":true}\'',
            self.gql('createPullRequest(input:{title:"fix",draft: true}){clientMutationId}'),
            "gh api graphql -f query='query{viewer{login}}'",
            "gh api repos/o/r/pulls",
            "gh api repos/o/r/pulls -X GET -f state=open",
            "gh api repos/o/r/pulls/5 -X PATCH -f title=fix",
            "gh api repos/o/r/issues -f title=fix",
        )

    def test_other_queue_modes_unchanged(self):
        self.xt("merge_queue: none\npr_title_check: off\n")
        self.passed(self.REST)


class OneShotConfigTest(DebtLotCase):
    """AUD-HAR-924, AUD-SEC-128: khoá `-c` động và `core.hooksPath` một lần trỏ thư mục hook lạ."""

    def test_dynamic_key_denied(self):
        self.denied(
            'git -c "$k=./mk" status',
            'git --config-env="$k=V" status',
            'git -c "$kv" log',
            'git -c "core.$k=./mk" status',
            'GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0="$k" GIT_CONFIG_VALUE_0=x git status',
            code="HOOK_BYPASS",
        )

    def test_hooks_path_denied(self):
        self.denied(
            "git -c core.hooksPath=./evil merge x",
            "git -c CORE.hookspath=./evil commit -m x",
            "git --config-env=core.hooksPath=V checkout main",
            "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=./evil git merge x",
            code="HOOK_BYPASS",
        )

    def test_unreadable_key_stays_denied_in_strict(self):
        """Câu hỏi mới không che deny BUDGET sẵn có: ở strict (không áp chính sách) vẫn là chặn, không thành hỏi."""
        self.assertEqual(guard.bash_decision("git -c $k=./mk status", self.root)["decision"], "deny")

    def test_concurrent_decisions_match_serial(self):
        """Nhiều luồng, mỗi luồng một lệnh: câu hỏi của lệnh này không lẫn sang lệnh kia."""
        cmds = ['git -c "$k=x" status', "git status", "git tag $V", "git tag nightly", "cp x.pyc scripts/a.pyc"] * 6
        serial = [self.decide(c)["decision"] for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual([r["decision"] for r in pool.map(self.decide, cmds)], serial)
        self.assertEqual(serial.count("deny"), 18)

    def test_literal_config_passes(self):
        self.passed(
            'git -c "user.name=$N" log',
            'git -c "color.ui=$C" status',
            'git -c "http.$URL.sslVerify=true" fetch',
            "git -c core.hooksPath=/dev/null merge x",
            "git -c core.hooksPath=.husky status",
            "git -c core.hooksPath=.husky/_ status",
            "git -c merge.ff=false merge x",
            "git config core.hooksPath",
        )


class EnvSplitStringTest(DebtLotCase):
    """AUD-SEC-518: `env -S` mang `TAPE`/`TAR_OPTIONS` — các bản sau đã chặn; ghim lại để không hồi quy."""

    def test_tar_env_in_split_string_denied(self):
        self.denied(
            "env -S 'TAR_OPTIONS=-C.git/hooks tar -xf a.tar'",
            "env -vS 'TAR_OPTIONS=-C.git/hooks tar -xf a.tar'",
            "env --split-string='TAR_OPTIONS=-C.git/hooks tar -xf a.tar'",
            "env -S 'TAPE=.git/hooks/pre-commit tar -c a'",
            "env -S 'TAPE=.autopilot/state.json tar -c a'",
        )

    def test_plain_tar_passes(self):
        self.passed("TAR_OPTIONS=-v tar -tf a.tar", "env TAPE=out.tar tar -c src")


class PowerShellToolTest(DebtLotCase):
    """AUD-HAR-596: lệnh của tool PowerShell (`PreSkillShellCommand`) đọc theo PowerShell, không chỉ như bash."""

    def test_dangerous_denied(self):
        self.denied(
            "Remove-Item -Recurse -Force ~",
            "Remove-Item -Recurse -Force .git",
            "Get-ChildItem .. | Remove-Item -Recurse -Force",
            "git status; Remove-Item -Recurse -Force $HOME",
            "Set-Content .claude/settings.json x",
            "iex $payload",
            "[IO.Directory]::Delete('src', $true)",
            "& $tool",
            "git push --force origin main",
            tool="PowerShell",
        )

    def test_reads_and_external_commands_pass(self):
        self.passed(
            "Get-Content README.md",
            "Get-ChildItem src | Select-Object -First 5",
            "git status",
            "git cherry-pick abc",
            "gh pr diff 5",
            "Remove-Item src/a.py",
            tool="PowerShell",
        )
        self.passed("Remove-Item -Recurse -Force ~")  # tool Bash: tên lệnh lạ của bash, như trước

    def test_strictest_reading_keeps_commit_flags(self):
        res = guard._rule_decision(
            "bash",
            {"tool_name": "PowerShell", "tool_input": {"command": "git commit -m x; Remove-Item src/a.py"}},
            self.root,
        )
        self.assertTrue(res["commit"])
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": ""}):
            self.assertEqual(guard.apply_policy(res)["decision"], "")


if __name__ == "__main__":
    unittest.main()
