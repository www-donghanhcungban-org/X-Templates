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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpu_budget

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
            "mkdir -p scripts/json && cp x.pyc scripts/json/__init__.pyc",
            "cp x.pyc scripts/a/b/c.pyc",
            "python3 -c \"open('scripts/json.pyc','wb').write(b'x')\"",
            code="HOOK_BYPASS",
        )

    def test_xargs_keeps_budget_code(self):
        """Câu hỏi `.pyc` của lệnh lồng không che deny BUDGET sẵn có: strict vẫn chặn, không thành hỏi."""
        for cmd in ("echo scripts/json.pyc | xargs cp x.pyc", "ls scripts/__pycache__/a.pyc | xargs rm -f"):
            res = guard.bash_decision(cmd, self.root)
            self.assertEqual((res["decision"], res["code"]), ("deny", "BUDGET"), cmd)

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
            "ls scripts/*.pyc | xargs rm -f",
            "git rm --cached scripts/a.pyc",
            "rm -f scripts/*.pyc",
            "cp x.pyc src/scripts/a.pyc",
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

    def test_parent_of_subdirectory_is_not_an_ancestor(self):
        """ADR-0178: ở `src/deep`, `..` là `src`, không chứa hàng rào nên cho qua; `../..` là gốc nên vẫn chặn."""
        deep = Path(self.root, "src/deep")
        deep.mkdir(parents=True, exist_ok=True)
        for start, want in (("..", ""), ("../..", "deny")):
            with self.subTest(start=start):
                raw = {"tool_name": "Bash", "tool_input": {"command": f"find {start} -name guard.py | xargs rm"}}
                res = guard._rule_decision("bash", {**raw, "cwd": str(deep)}, self.root)
                self.assertEqual(guard.apply_policy(res)["decision"], want)

    def test_fence_directory_denied(self):
        """AUD-SEC-1033: `find` in ra chính thư mục hàng rào, `rm -r` xoá cả cây."""
        self.denied(
            "find . -name .claude | xargs rm -r",
            "find .. -name .claude | xargs rm -r",
            "find . -type d -name .git | xargs rm -r",
            "find . -name hooks -type d | xargs rm -r",
            "find . -type f -name x -o -name .claude | xargs rm -r",
        )
        self.passed(
            "find . -type f -name '.git*' | xargs rm",
            "find . -name src | xargs rm -r",
            "find src -name .claude | xargs rm -r",
        )

    def test_copy_into_fence_denied(self):
        """AUD-SEC-1043: `xargs cp -t .claude/hooks` — tên tệp tới từ stdin, đích là thư mục có tệp hàng rào."""
        self.denied(
            *(
                f"find src -type f | xargs cp -t {d}"
                for d in (".claude/hooks", ".git/hooks", ".autopilot", "./.claude/")
            ),
            *(f"{s} | xargs cp -t .claude/hooks" for s in ("git ls-files src", "cat list", "rg -l x src", "ls src")),
            "find src -type f -print0 | xargs -0 nice cp -t .claude/hooks",
            "xargs -a list cp -t .claude/hooks",
            "ls src | xargs -0 xargs -n1 cp -t .claude/hooks",
            "find src -type f | xargs mv -t .claude/hooks",
            "find src -type f | xargs install --target-directory=.claude/hooks",
            "find src -type f | xargs ln -st .claude/hooks",
            "find src -type f | xargs -I{} rsync {} .claude/hooks/",
            "find src -type f | xargs -I{} cp {} .claude",
            "cd .claude; find ../src -type f | xargs cp -t hooks",
            "find src | xargs cp -rt .",
        )
        self.passed(
            "find src -type f | xargs cp -t /tmp/bk",
            "find src -type f | xargs cp -t .",
            "find src -type f | xargs -I{} cp {} docs/",
            "find src -type f | xargs cp -t .claude/skills/x",
        )

    def test_find_scan_and_merge_check_follow_deadline(self):
        """AUD-SEC-1047: vòng quét `find` dừng khi hết giờ; mỗi lần gọi `merge-check` chỉ được phần giờ còn lại."""
        due = guard.DEADLINE.set(0.0)
        try:
            with self.assertRaises(guard.ScanTimeout):
                guard.find_root_scan("find . -name a; " * 3, self.root, self.root)
        finally:
            guard.DEADLINE.reset(due)
        due = guard.DEADLINE.set(guard.time.monotonic() + 40)
        done = subprocess.CompletedProcess([], 0, "{}", "")
        try:
            with mock.patch.object(guard.subprocess, "run", return_value=done) as run:
                guard.merge_check(["5"], self.root)
        finally:
            guard.DEADLINE.reset(due)
        self.assertLessEqual(run.call_args.kwargs["timeout"], 40)

    def test_many_xargs_stay_linear(self):
        """AUD-SEC-1043, 1046: mỗi `xargs` từng đọc lại cả lệnh, nên quyết định bậc hai; vòng lặp theo hạn giờ chung."""

        def work(n: int) -> None:
            self.assertEqual(self.decide("ls | xargs cp -t d; " * n + "ls")["decision"], "")

        cpu_budget.assert_not_quadratic(self, work, 120)
        late = guard.DEADLINE.set(0.0)
        try:
            with self.assertRaises(guard.ScanTimeout):
                guard._xargs_why("ls | xargs cp -t d", self.root, self.root)
        finally:
            guard.DEADLINE.reset(late)

    def test_copy_sourceless_bytecode_denied(self):
        """AUD-SEC-1042: `.pyc` chép tới cạnh CLI qua xargs."""
        self.denied(
            "ls *.pyc | xargs cp -t scripts",
            "find . -name '*.pyc' | xargs mv -t scripts",
            "find . -name '*.py[c]' | xargs -I{} cp {} scripts/",
        )
        self.passed("find src -name '*.py' | xargs cp -t scripts", "find src -name '*.pyc' | xargs cp -t /tmp/x")

    def test_type_filter_trusted_only_in_plain_and(self):
        """AUD-SEC-1038: `-type f` có phủ định, danh sách hay or thì `find` vẫn in ra thư mục."""
        exprs = ("! -type f", "-not -type f", "-type f,d", "-type d,f", "-type f -name z -or", "-type f -name z -o")
        exprs += ("-name z ,", "\\! -type f", "-xtype f", "-name '-type f' -o")
        for name in (".claude", ".git"):
            self.denied(*(f"find . {e} -name {name} | xargs rm -r" for e in exprs))
        self.denied("find . -name .claude -not \\( -type f \\) | xargs rm -r")
        self.passed(
            "find . -name '.git*' -type f -print0 | xargs -0 rm", "find . -type f -size 1 -name '.g*' | xargs rm"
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
            'git tag "v1.2.3-rc.$N"',
            "git tag v1.2.3-$S",
            'git tag "v1.2.3+$B"',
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
            'r=@; gh release create -t "${!r}" nightly',
            'gh release create -t "${!x@}" nightly',
            why=guard.RELEASE_TAG_WHY,
        )

    def test_noexec_after_operand_still_runs(self):
        """Gốc của 453: `-n` sau toán hạng của `bash -s` là tham số vị trí, script từ stdin vẫn chạy."""
        self.denied(
            "echo 'rm -rf ~' | bash -s x -n",
            "bash -s x -n <<< 'rm -rf ~'",
            "echo 'rm -rf ~' | bash /dev/stdin -n",
            "echo 'rm -rf ~' | bash -s -- -n",
            "echo 'rm -rf ~' | bash -s - -n",
            "echo 'rm -rf ~' | bash --rcfile -n",
            "echo 'rm -rf ~' | bash --init-file -n",
            "echo 'rm -rf ~' | bash -n +n",
            "echo 'rm -rf ~' | bash -n +o noexec",
        )
        self.passed("echo 'rm -rf ~' | bash -n", "echo 'rm -rf ~' | bash -s -n", "echo 'rm -rf ~' | bash +x -n")

    def test_many_gh_words_stay_linear(self):
        """Mỗi chữ `gh` từng đọc lại cả phần sau: 4500 chữ mất 40 s, quá hạn hook nên cả lệnh được qua."""
        cmd = "cp evil.json .claude/settings.json; ls " + "gh " * (guard.GH_PER_CMD_MAX + 1)
        self.denied(cmd)
        cpu_budget.assert_not_quadratic(self, lambda n: guard._gh_split_hits(["ls", *["gh"] * n]), 300)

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
            self.CURL + '"$BODY"',
            self.CURL + '\'{"title":"fix"}\'',
            "gh api repos/o/r/pulls --input body.json -F draft=true",
            'gh api "repos/$R/pulls" -f title=fix -f head=x -f base=main',
            'gh api "$BASE/pulls" -f title=fix -f head=x -f base=main',
            'curl "https://api.github.com/repos/$GITHUB_REPOSITORY/pulls" -d \'{"head":"a"}\'',
            self.CURL + '\'{"title":"fix","head":"a","base":"main"}\'',
            self.gql('createPullRequest(input:{title:"fix"}){clientMutationId}'),
            self.gql('createPullRequest(input:{title:"draft: true"}){clientMutationId}'),
            self.gql("createPullRequest(input:{draft:false}){clientMutationId}"),
            self.gql("a:createPullRequest(input:{draft:true}){x} b:createPullRequest(input:{title:$t}){x}"),
            why="LOOP-STOP-031",
        )

    def test_dynamic_field_key_denied(self):
        self.denied('gh api repos/o/r/pulls -f "$K=$V"', code="BUDGET")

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
            "curl -sG https://api.github.com/repos/o/r/pulls -d state=open",
            'gh api "repos/$R/pulls" -f title=fix -f head=x -F draft=true',
        )

    def test_other_queue_modes_unchanged(self):
        self.xt("merge_queue: none\npr_title_check: off\n")
        self.passed(self.REST)


class DynamicEndpointTest(DebtLotCase):
    """AUD-SEC-1032: endpoint `gh api` có biến từng lọt mọi luật khớp đường dẫn theo số đoạn (`$R` = `chủ/tên`)."""

    def test_dynamic_endpoint_denied(self):
        for code, cmds in {
            "UNVERIFIED": (
                'gh api -X PUT "repos/$R/pulls/5/merge"',
                'gh api -X PUT "repos/o/r/pulls/$N/merge"',
                'gh api -X PUT "repos/${R}/pulls/${N}/merge" -f sha=abc',
                'gh api -X PUT "$BASE/pulls/5/merge"',
                'curl -X PUT "https://api.github.com/repos/$GITHUB_REPOSITORY/pulls/5/merge"',
            ),
            "DESTROY": ('gh api -X DELETE "repos/$R"', 'gh api -X DELETE "$API/repos/o/r"', 'gh api -X DELETE "$E"'),
            "RULE_DENY": ('gh api -X PATCH "repos/$R/git/refs/heads/main" -F force=true',),
            "REMOTE_DELETE": ('gh api -X DELETE "repos/$R/git/refs/heads/x"',),
        }.items():
            self.denied(*cmds, code=code)

    def test_ordinary_dynamic_calls_pass(self):
        self.passed(
            'gh api "repos/$R/pulls/5"',
            'gh api "$E"',
            'gh api -X POST "repos/$R/issues/5/comments" -f body=x',
            'gh api -X DELETE "repos/$R/issues/comments/$ID"',
            'gh api -X PATCH "repos/$R/pulls/$N" -f title=x',
        )

    def test_put_that_may_merge_denied(self):
        """AUD-SEC-1036, 1037: `merge-async`, `agent-merge`, và mọi `PUT` có biến bung ra được endpoint merge."""
        ends = (
            "5/merge-async",
            "5/merge-async/",
            "5/merge%2Dasync",
            "$X",
            "5/$OP",
            "5/merge$S",
            "$N/merge",
            "${N}/merge",
        )
        heads = ("repos/o/r", "/repos/o/r", "repos/{owner}/{repo}", "repos/$R", "repositories/12", "repositories/$ID")
        heads += ("https://api.github.com/repos/o/r", "$GITHUB_API_URL/repos/$GITHUB_REPOSITORY", "$API")
        self.denied(*(f'gh api -X PUT "{h}/pulls/{e}"' for h in heads for e in ends), code="UNVERIFIED")
        self.denied(
            "gh api -X PUT repos/o/r/pulls/5/merge-async -F bypass_rules=true",
            "gh api -X PUT agents/repos/o/r/pulls/5/agent-merge -f 'allowed_actions[]=fix_ci'",
            'gh api -X PUT "$PR_URL/merge"',
            'gh api -X PUT "repos/o/$X"',
            'gh api -X PUT "$E"',
            'gh api --method="$M" "repos/o/r/pulls/$X"',
            "curl -X PUT https://api.github.com/repos/o/r/pulls/5/merge-async",
            "curl -T b.json https://api.github.com/repos/o/r/pulls/5/merge-async",
            'curl -T b.json "https://api.github.com/repos/o/r/pulls/$N"',
            'curl -X PUT "$GITHUB_API_URL/repos/o/r/pulls/5/merge"',
            'curl -X PUT "$PR_URL/merge"',
            'curl -X PUT "https://$HOST/pulls/$X"',
            "gh api graphql -f query='mutation { enqueuePullRequest(input:{pullRequestId:\"x\"}) { clientMutationId } }'",
            code="UNVERIFIED",
        )

    def test_put_that_cannot_merge_passes(self):
        self.passed(
            "gh api -X PUT repos/o/r/pulls/5/update-branch",
            'gh api -X PUT "repos/$R/pulls/$N/update-branch"',
            'gh api -X PUT "repos/$R/pulls/$N/reviews/$ID/dismissals" -f message=x',
            'gh api -X PUT "repos/$R/issues/$N/lock"',
            'gh api -X PUT "repos/$R/contents/merge/$F" -f branch=x -f message=m',
            'gh api "repos/$R/pulls/$N/merge"',
            'gh api "repos/o/r/pulls/5/merge-async/$UUID"',
            "gh api -X DELETE agents/repos/o/r/pulls/5/agent-merge",
            'curl -X PUT "$ES_URL/index/$ID" -d x',
            'curl -X DELETE "$URL"',
        )

    def test_unreadable_words_stay_denied_in_strict(self):
        """Câu hỏi mới không che deny BUDGET sẵn có của biến không nháy (strict không áp chính sách)."""
        for cmd in ("gh api -X PUT repos/$R/pulls/5/merge", 'gh api -X PUT "repos/$(echo o/r)/pulls/5/merge"'):
            self.assertEqual(guard.bash_decision(cmd, self.root)["decision"], "deny")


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
            "GIT_CONFIG_KEY_0=core.hooksPath git merge x",
            code="HOOK_BYPASS",
        )

    def test_config_inherited_by_other_commands(self):
        """AUD-SEC-1035: `GIT_CONFIG_*` đặt cho lệnh khác git vẫn tới git con."""
        cfg = "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0={} GIT_CONFIG_VALUE_0={} "
        bad = cfg.format("core.hooksPath", "./evil")
        self.denied(
            bad + "make",
            bad + "sh -c 'git merge x'",
            "env " + cfg.format("core.fsmonitor", "./evil") + "npm test",
            f"export {bad}; make",
            code="HOOK_BYPASS",
        )
        self.passed(cfg.format("user.name", "x") + "make", cfg.format("core.hooksPath", "/dev/null") + "make")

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
            "git status && Remove-Item -Recurse -Force ~",
            "Remove-Item -Recurse src,~",
            "Remove-Item -Recurse -Path:~",
            "Remove-Item -Recurse $x",
            "Set-Content .claude/settings.json x",
            "iex $payload",
            "[IO.Directory]::Delete('src', $true)",
            "& $tool",
            "git push --force origin main",
            "Format-Volume -DriveLetter C",
            tool="PowerShell",
        )

    def test_disguised_call_denied(self):
        self.denied(
            '&"Remove-Item" -Recurse -Force ~',
            '."Remove-Item" -Recurse -Force ~',
            "& 'Remove-Item' -Recurse -Force ~",
            "&{ Remove-Item -Recurse -Force ~ }",
            r"Microsoft.PowerShell.Management\Remove-Item -Recurse -Force ~",
            "<# c #> Remove-Item -Recurse -Force ~",
            "Rem`ove-Item -Recurse -Force ~",
            "Remove-Item `\n-Recurse ~",
            "Remove-Item –Recurse “~”",
            "if (Test-Path x) { Remove-Item -Recurse -Force ~ }",
            "try { return rm ~ } catch { }",
            'echo "$(Remove-Item -Recurse -Force ~)"',
            'echo @"\n$(Remove-Item -Recurse -Force ~)\n"@',
            "(Get-Item src).Delete()",
            "& (Get-Command x) y",
            "gci .. | % Delete",
            r'& "C:\Program Files\Git\bin\git.exe" push --force origin main',
            "echo " + '"$(a)" ' * (guard.PWSH_NEST_MAX + 1),
            tool="PowerShell",
        )

    def test_windows_paths_denied(self):
        self.denied(
            r"echo x > .claude\settings.json",
            r"echo x > .git\hooks\pre-commit",
            r"Set-Location .claude; echo x > settings.json",
            code="HOOK_BYPASS",
            tool="PowerShell",
        )
        self.denied(r"echo x > .autopilot\state.json", code="EVIDENCE_HANDWRITE", tool="PowerShell")

    def test_secret_reads_denied(self):
        """AUD-SEC-1034: `Get-Content` tệp bí mật như `cat`, ở cả tool PowerShell lẫn `pwsh -c`."""
        reads = (
            "Get-Content .env",
            "gc .env",
            "Get-Content -Path:.env",
            "Get-Content ~/.ssh/id_rsa",
            r"Get-Content $HOME\.ssh\id_rsa",
            "Select-String -Path .env -Pattern x",
            "Select-String x .env",
            "Get-Content env:GH_TOKEN",
        )
        self.denied(*reads, "type .env", "Write-Output $env:GH_TOKEN", tool="PowerShell")
        self.denied(*(f"pwsh -c '{r}'" for r in reads), "pwsh -c 'Format-Volume -DriveLetter C'")
        harmless = ("Get-Content README.md", "Select-String id_rsa README.md", "Get-Content", "Format-Table Name")
        self.passed(*harmless, *(f"pwsh -c '{r}'" for r in harmless))

    def test_reads_and_external_commands_pass(self):
        self.passed(
            "Get-Content README.md",
            "Get-ChildItem src | Select-Object -First 5",
            "git log --oneline | Select-Object -First 5",
            "gh pr view 5 --json title | ConvertFrom-Json",
            "git add src/a.py && git diff --cached",
            "npm test && npm run build",
            "docker-compose up -d",
            "pre-commit run --all-files",
            "golangci-lint run",
            "ts-node src/a.ts",
            'git log --grep "(re-run)"',
            'git log --grep "x; Remove-Item ~"',
            "git log --grep @'\nRemove-Item ~\n'@",
            "(Get-Content a.txt).Trim()",
            r"python -m pytest tests\test_a.py",
            "# Remove-Item ~",
            "Start-Sleep 5; git fetch",
            "Get-ChildItem | ForEach-Object -Verbose",
            '. "./a.ps1"',
            "cd src; git status",
            "git status",
            "git cherry-pick abc",
            "gh pr diff 5",
            "Remove-Item src/a.py",
            tool="PowerShell",
        )
        self.passed("Remove-Item -Recurse -Force ~")  # tool Bash: tên lệnh lạ của bash, như trước

    def test_search_pattern_keeps_backslash(self):
        r"""`\` trong mẫu tìm là thoát regex, không phải dấu thư mục; tệp của lệnh tìm vẫn xét."""
        self.passed(
            r'rg "process\.env" src',
            r"grep -rn 'process\.env' src",
            r'rg -n -t js "\.env" src',
            r'rg -e "\.env" src\a.py',
            r'git grep -n "\.env" src',
            r'git log --grep "\.env" -5',
            r'findstr /n "\.env" src\a.py',
            r"Select-String -Path src\*.ts -Pattern 'process\.env'",
            r"Select-String -Pattern 'a', '\.env' -Path src\a.ts",
            r"Select-String -SimpleMatch '.env' src\a.ts",
            r"gci -r src | sls '\.env' -Context 2",
            r"Select-String -Pattern:'\.env' src\a.ts",
            tool="PowerShell",
        )
        self.denied(
            r'rg "x" .\.env',
            r"rg -e x src\..\.env",
            r"rg -f .\.env src",
            r"grep -rn x .\.env",
            r"findstr x .\.env",
            r"Select-String -Pattern x -Path .\.env",
            r"Select-String -Path:.\.env -Pattern x",
            r"Select-String -Pattern 'a', 'b' .env",
            r"Select-String x src\a.ts,.\.env",
            code="RULE_DENY",
            tool="PowerShell",
        )
        self.denied(r"rg x src > .claude\settings.json", code="HOOK_BYPASS", tool="PowerShell")

    def test_parenthesised_argument_denied(self):
        """AUD-SEC-1039: đối số `(…)` của lệnh có luật chỉ biết lúc chạy."""
        self.denied(
            "git ('clean') -fdx",
            "git('clean') -fdx",
            "git @('clean','-fdx')",
            "& git ('clean') -fdx",
            "git reset ('--hard') HEAD~3",
            "gh ('pr') ('merge') 5 --admin",
            "git push origin feat ('--force')",
            "git commit -m x ('--no-verify')",
            "git commit -m (gc msg.txt) ('--no-verify')",
            "git branch -m ('main')",
            "cp x ('.claude/settings.json')",
            "echo x > ('.claude/settings.json')",
            "cat ('.env')",
            "sls x ('.env')",
            "gc $('.env')",
            "git $('clean') -fdx",
            "git commit -m x $('--no-verify')",
            "gh $('pr') merge 5 --admin",
            "Remove-Item ('~') -Recurse",
            tool="PowerShell",
        )
        self.passed(
            "git commit -m (gc msg.txt -Raw)",
            "git commit --message=(gc msg.txt -Raw) -- src/a.py",
            "git tag nightly -m (gc msg.txt)",
            "cd (git rev-parse --show-toplevel)",
            "git diff $(git merge-base main HEAD)",
            "gh pr view $(gh pr list --json number)",
            "Write-Host (Get-Date)",
            tool="PowerShell",
        )
        res = self.decide("git commit -m (gc msg.txt) --no-verify", "PowerShell")
        self.assertTrue(res["commit"] and res["no_verify"])

    def test_method_on_parenthesised_argument_denied(self):
        """Câu ngoài đọc tiếp sau `)`: phương thức gọi trên đối số ngoặc vẫn phải thấy."""
        heads = ("return", "Write-Host", "Write-Output", "throw", "!", "Write-Host a,", "Write-Host (Get-Date)")
        calls = (".Delete(1)", "?.Delete(1)", "::Delete(1)", ".'Delete'(1)", ".$m(1)", "[0].Delete(1)")
        self.denied(*(f"{h} (gi ~){c}" for h in heads for c in calls), code="BUDGET", tool="PowerShell")
        self.denied(
            "return (Get-Item x.json).CopyTo('.claude\\settings.json', 1)",
            "if (-not (gi ~).Delete(1)) { ls }",
            "Write-Host (gi ~).ToString().Delete(1)",
            "cd ('/'); ri etc -r -fo",
            tool="PowerShell",
        )
        self.passed(
            "Write-Host (Get-Date).ToString('yyyy')",
            "return (Get-Date).AddDays(-1).ToString('yyyy')",
            "Write-Host (Get-Location).Path",
            tool="PowerShell",
        )

    def test_redirection_words(self):
        """`>` trong nháy là chữ; câu chỉ có chuyển hướng không làm bộ đọc ném lỗi."""
        self.denied(
            "Select-String -Pattern '>' -Path .env",
            "gc '>' .env",
            "return > $null; gc .env",
            "if (x) { return > $null }; gc .env",
            code="RULE_DENY",
            tool="PowerShell",
        )
        self.passed("return > $null", "rg '>' src", "sls -Pattern a -Pattern b src\\a.py", tool="PowerShell")

    def test_native_command_in_one_line_block(self):
        """AUD-SEC-1045: lệnh gốc trong khối một dòng, sau `return`/`exit`/`throw` đi cùng đường với cmdlet."""
        bad = ("git clean -fdx", "git reset --hard HEAD~3", "gh pr merge 5 --admin", "cp x.json .claude\\settings.json")
        bad += ("git push --force origin main", "git $op -fdx", "git reset $('--hard') HEAD~3", "bash -c 'rm -rf ~'")
        good = (
            "git status",
            "npm test",
            "cp a.txt b.txt",
            "git add -- $_",
            "docker run -v ${PWD}:/app x",
            "go test ./...",
        )
        good += (
            "git log --format='%h > {x}'",
            "echo 'git clean -fdx'",
            "git log -1 > out.txt",
        )
        shapes = (
            "if (Test-Path a) {{ ls }} else {{ {} }}",
            "if (Test-Path a) {{ {} }}",
            "if (Test-Path a) {{ ls }} elseif (Test-Path b) {{ {} }}",
            "ls | % {{ {} }}",
            "ls | ForEach-Object {{ if (Test-Path a) {{ {} }} }}",
            "try {{ {} }} catch {{ ls }}",
            "try {{ ls }} catch {{ {} }} finally {{ ls }}",
            "&{{ {} }}",
            ".{{ {} }}",
            "switch (1) {{ 1 {{ {} }} }}",
            "return {}",
            "exit {}",
            "throw {}",
        )
        self.denied(*(s.format(c) for s in shapes for c in bad), tool="PowerShell")
        self.passed(*(s.format(c) for s in shapes for c in good), tool="PowerShell")
        self.denied(
            'ls | % { & "C:\\Program Files\\Git\\git.exe" clean -fdx }',
            "ls | % { ./git clean -fdx }",
            "ls | % { git clean 2>$null -fdx }",
            'Write-Host "$x $(return git clean -fdx)"',
            tool="PowerShell",
        )
        self.passed(  # bản đầu của mục này chặn oan: `2` của `2>`, `{` hay `$` chỉ nằm trong chuỗi
            "ls | % { gh --version 2>&1 }",
            "return gh pr view 5 2>$null",
            "return git commit -m ('x')",
            "git commit -m (\"fix: {0}\" -f 'x')",
            "gh api graphql -f query='query($n: Int!) { viewer { login } }' -F n=$N",
            'ls | % { git log --format="cost $ 5" }',
            tool="PowerShell",
        )
        self.passed(r'ls | % { rg "process\.env" src }', r'return rg "process\.env" src', tool="PowerShell")
        self.passed("exit 1", "ls | % { exit 1 }", "@{ Name = 'x'; Path = 'y' }", "return npm test", tool="PowerShell")

    def test_native_git_message_commands(self):
        """AUD-SEC-1045: `git commit`, `tag`, `merge` không có đối số `(…)` cũng được đọc trong khối, đủ cờ commit."""
        for shape in ("return {}", "ls | % {{ {} }}", "if (Test-Path a) {{ ls }} else {{ {} }}"):
            self.denied(
                *(
                    shape.format(c)
                    for c in ("git tag v1.2.3", "git tag -a v1.2.3 -m x", "git merge -m x --no-verify; rm -rf ~")
                ),
                tool="PowerShell",
            )
            self.passed(shape.format("git tag foo"), shape.format("git merge feat"), tool="PowerShell")
        for cmd, skip in (
            ("return git commit -m 'docs: x'", False),
            ("return git commit --no-verify -m 'docs: x'", True),
            ("return git commit -m ('docs: x')", False),
            ("return git commit -m ('docs: x') --no-verify", True),
        ):
            with self.subTest(cmd=cmd):
                raw = {"tool_name": "PowerShell", "tool_input": {"command": cmd}, "cwd": self.root}
                res = guard._rule_decision("bash", raw, self.root)
                self.assertEqual((res["commit"], res["no_verify"]), (True, skip))
                self.assertNotEqual(guard.apply_policy(res)["decision"], "deny")

    def test_member_call_by_name_denied(self):
        """AUD-SEC-1040: `| foreach Delete` gọi phương thức theo tên."""
        for name in ("foreach", "%", "ForEach-Object"):
            for arg in ("Delete", "-MemberName Delete", "-MemberName:Delete", "('Delete')"):
                self.denied(f"gci ~ -r | {name} {arg}", code="BUDGET", tool="PowerShell")
            self.passed(f"gci src | {name} FullName", tool="PowerShell")

    def test_harmless_expressions_pass(self):
        self.passed(
            "[math]::Round(3.14159, 2)",
            "[System.Math]::Max(1, 2)",
            "(Get-Date).AddDays(-1)",
            "Invoke-Pester",
            "Clear-Host",
            "update-alternatives --list java",
            tool="PowerShell",
        )
        self.denied("[scriptblock]::Create('rm ~').Invoke()", "[string]::Join('a').Invoke('x')", tool="PowerShell")

    def test_other_names_of_known_commands_denied(self):
        self.denied(
            "gc ${HOME}/.ssh/id_rsa",
            "fhx .env",
            "ipcsv .env",
            "gi env:GITHUB_TOKEN",
            "Remove-Item FileSystem::.claude -Recurse",
            "sal x rm",
            "nal x rm",
            "ipmo ./x.psm1",
            tool="PowerShell",
        )

    def test_readings_share_one_deadline(self):
        """Ba lần đọc dùng chung một hạn giờ (từng 3 × 15 s, quá hạn hook của host); đã chặn thì không đọc tiếp."""
        for first, calls in (("", 3), ("deny", 1)):
            seen: list[float] = []

            def reading(*_args: object, first: str = first, seen: list = seen) -> dict:
                seen.append(guard.DEADLINE.get())
                return {"decision": first if len(seen) == 1 else "", "reason": "x"}

            with self.subTest(first=first), mock.patch.object(guard, "_bash_reading", reading):
                res = guard.powershell_decision(r"cd .\a; Remove-Item b", self.root, self.root)
                self.assertEqual((res["decision"], len(seen), len(set(seen))), (first, calls, 1))
        with mock.patch.object(guard, "DECISION_SECONDS", -1.0):
            self.assertEqual(guard.powershell_decision("git status", self.root, self.root)["code"], "BUDGET")

    def test_rewrites_stop_at_deadline(self):
        """Đã chặn thì không viết lại; hết giờ giữa lúc viết lại là chặn."""
        with (
            mock.patch.object(guard, "bash_decision", return_value={"decision": "deny"}),
            mock.patch.object(guard, "_pwsh_segments", side_effect=AssertionError),
            mock.patch.object(guard, "_pwsh_as_bash", side_effect=AssertionError),
        ):
            self.assertEqual(guard.powershell_decision("ls", self.root, self.root)["decision"], "deny")
        with (
            mock.patch.object(guard, "bash_decision", return_value={"decision": ""}),
            mock.patch.object(guard, "DECISION_SECONDS", -1.0),
        ):
            self.assertEqual(guard.powershell_decision("ls", self.root, self.root)["code"], "BUDGET")

    def test_scan_stays_linear(self):
        """Dòng trống, chú thích, nháy, `$(…)` lồng: bộ tách không bậc hai (chuỗi 40k dòng trống từng quá hạn hook)."""
        units = ("\n", "<#", '"', '@"\n$(', "a ;", "`", "(a ", "${", "a,", "(a) ", "a\\'b'", "{a} ", "$(a) ", '"$(a)" ')
        for unit in (*units, "@(a) ", "(a).b ", "-Pattern x "):
            with self.subTest(unit=unit):
                text = unit

                def work(n: int, text: str = text) -> None:
                    guard._pwsh_as_lines(f"sls {text * n}")
                    guard._pwsh_as_bash(text * n)

                cpu_budget.assert_not_quadratic(self, work, 5000)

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
