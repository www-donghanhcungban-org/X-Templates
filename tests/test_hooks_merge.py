"""Luật merge và lệnh quản trị của `guard.py` (merge_check, steward, perm setup, dạng gọi `xt.py`)."""

from __future__ import annotations

import concurrent.futures
import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import unittest.mock as mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/hooks_support.py
from nonet import leave_agent_session
from patch_used import patch_used
from hooks_support import HOOKS, ROOT, _guard, decision, guard_decision, run_hook


MERGE_HEAD = "abc1234def" * 4


FAST_PR = {
    "number": 7,
    "state": "OPEN",
    "isDraft": False,
    "mergeable": "MERGEABLE",
    "mergeStateStatus": "CLEAN",
    "reviewDecision": "",
    "headRefOid": MERGE_HEAD,
    "labels": [],
    "statusCheckRollup": [{"__typename": "CheckRun", "name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"}],
    "files": [
        {"path": "src/a.py", "additions": 3, "deletions": 0},
        {"path": "tests/test_a.py", "additions": 5, "deletions": 0},
    ],
}


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class MergeGuardBase(unittest.TestCase):
    """ADR-0013: `gh pr merge` hỏi người, trừ khi `xt.py merge-check` = merge và lệnh ghim đúng head.

    Bảng ca gọi `guard` trong tiến trình test (`d`, `mcp_d`): mỗi ca qua hook thật tốn bash + một tiến trình python (có
    coverage) mà chỉ kiểm lại cùng một đường ống. Đường ống hook (bash/MCP × allow/ask/deny) giữ ca `via_hook=True`.
    Lớp gốc dùng chung, không có test: các lớp `MergeGuard*Test` chia ca để lớp nặng nhất không chặn shard CI."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(HOOKS))
        import guard

        cls.guard = guard

    def setUp(self):
        leave_agent_session(self)  # merge-check thật ở tiến trình con hook, `origin` giả: không fetch mạng (T-5323)
        self.proj = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.set_xt("merge_autonomy: L2\n")
        self.bin = self.proj / "bin"
        self.bin.mkdir()
        self.fake_gh(FAST_PR)

    def set_xt(self, text: str) -> None:
        """xt.yaml đã commit ở `origin/main` của repo tạm: `merge-check` đọc mức tự chủ ở nhánh đích (D-033)."""
        sys.path.insert(0, str(ROOT / "tests"))
        from test_merge import commit_base_xt

        commit_base_xt(self.proj, text)

    def fake_gh(self, pr: dict | None, reviewed: str = "") -> None:
        """`gh` giả trả JSON REST cho `gh api <đường dẫn>` (merge-check chỉ dùng REST), dựng từ PR dạng `gh pr view`."""
        gh = self.bin / "gh"
        if pr is None:
            gh.write_text("#!/bin/sh\necho 'gh: lỗi mạng' >&2; exit 1\n", encoding="utf-8")
        else:
            repo, n, sha = "repos/{owner}/{repo}", pr["number"], pr["headRefOid"]
            runs = [
                {"name": c["name"], "status": c["status"].lower(), "conclusion": c["conclusion"].lower()}
                for c in pr["statusCheckRollup"]
            ]
            routes = {
                f"{repo}/pulls/{n}": {
                    "number": n,
                    "html_url": f"https://github.com/o/r/pull/{n}",
                    "state": pr["state"].lower(),
                    "draft": pr["isDraft"],
                    "mergeable": pr["mergeable"] == "MERGEABLE",
                    "mergeable_state": pr["mergeStateStatus"].lower(),
                    "head": {"sha": sha},
                    "base": {"ref": "main", "repo": {"full_name": "o/r"}},
                    "labels": pr["labels"],
                },
                f"{repo}/pulls/{n}/files?per_page=100": [
                    {
                        "filename": f["path"],
                        "additions": f["additions"],
                        "deletions": f["deletions"],
                        **({"patch": f["patch"]} if "patch" in f else {}),
                    }
                    for f in pr["files"]
                ],
                f"{repo}/pulls/{n}/reviews?per_page=100": [],
                f"{repo}/rules/branches/main": [],
                f"{repo}/pulls?state=open&per_page=100": [],
                f"{repo}/issues/{n}/comments?per_page=100": (
                    [
                        {
                            "author_association": "OWNER",
                            "created_at": "2026-10-19T10:00:00Z",
                            "body": f"<!-- xt-review v1 head={reviewed} verdict=clean -->",
                        }
                    ]
                    if reviewed
                    else []
                ),
                f"{repo}/commits/{sha}/check-runs?per_page=100": {"check_runs": runs},
                f"{repo}/commits/{sha}/status?per_page=100": {"statuses": []},
                f"{repo}/pulls?head={{owner}}:{{branch}}&state=open&per_page=100": [{"number": n}],
            }
            routes.update({path.replace(repo, "repos/o/r", 1): body for path, body in routes.items()})
            # `/bin/sh` thay python: merge-check gọi `gh` ~6 lần mỗi hook, mỗi tiến trình python con (cả coverage của
            # `patch = subprocess`) từng chiếm phần lớn thời gian của lớp test này.
            out = self.bin / "routes"
            out.mkdir(exist_ok=True)
            arms = []
            for i, (path, body) in enumerate(routes.items()):
                (out / f"{i}.json").write_text(json.dumps(body), encoding="utf-8")
                arms.append(f"  {shlex.quote(path)}) exec cat {shlex.quote(str(out / f'{i}.json'))} ;;\n")
            script = (
                '#!/bin/sh\nfor a; do last=$a; done\n[ "$1" = api ] || { echo "gh giả: chỉ có api" >&2; exit 1; }\n'
                'case "$last" in *"&page=1") last="${last%&page=1}" ;; *"?page=1") last="${last%?page=1}" ;; '
                '*page=[2-9]*) echo "[]"; exit 0 ;; esac\n'  # phân trang tự làm (FB-001)
                'case "$last" in\n'
                + "".join(arms)
                + '  *) echo "gh giả: không có đường dẫn $last" >&2; exit 1 ;;\nesac\n'
            )
            gh.write_text(script, encoding="utf-8")
        gh.chmod(0o755)

    def env(self) -> dict:
        """PATH có `gh` giả; `run_hook` tự đặt CLAUDE_PROJECT_DIR."""
        return {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "GH_REPO": "github.com/o/r",
            "GH_HOST": "github.com",
        }

    def d(self, cmd: str, via_hook: bool = False) -> tuple[str | None, str]:
        if via_hook:
            code, out, _ = run_hook("pre-bash-guard.sh", {"tool_input": {"command": cmd}}, self.proj, self.env())
            self.assertEqual(code, 0, out)
            reason = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out.strip() else ""
            return decision(out), reason
        with (
            mock.patch.dict(os.environ, {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj)}),
            patch_used(self.guard, "merge_check", self.merge_check_inproc),
        ):
            res = self.guard.bash_decision(cmd, str(self.proj))
        return str(res["decision"]) or None, str(res["reason"])

    def mcp_d(self, tool: str, inp: dict, via_hook: bool = False) -> str | None:
        if via_hook:
            code, out, _ = run_hook("pre-mcp-guard.sh", {"tool_name": tool, "tool_input": inp}, self.proj, self.env())
            self.assertEqual(code, 0, out)
            return decision(out)
        with (
            mock.patch.dict(os.environ, {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj)}),
            patch_used(self.guard, "merge_check", self.merge_check_inproc),
        ):
            return self.guard.mcp_decision(tool, inp, str(self.proj))[0] or None

    def merge_check_inproc(self, selector: list[str], root: str) -> dict:
        """`guard.merge_check` mà `xt.py merge-check --json` chạy trong tiến trình test (bản thật sinh một tiến trình python
        ~250 ms dưới coverage); ca `via_hook` vẫn đi đường tiến trình con thật. Lỗi/không JSON → như bản thật."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        out = io.StringIO()
        # Bản thật chỉ đọc stdout, bỏ qua mã thoát: argparse/`sys.exit` của xt không được kết thúc tiến trình test.
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
            contextlib.suppress(SystemExit),
        ):
            xt.main(["merge-check", "--json", *(["--pr", selector[0]] if selector else [])])
        try:
            return dict(json.loads(out.getvalue()))
        except ValueError:
            return {"verdict": "lỗi", "reasons": ["merge-check không chạy được"]}

    def policy(self, cmd: str) -> str | None:
        """Quyết định sau chính sách mặc định (ADR-0018) — cái agent thực sự gặp."""
        with mock.patch.dict(os.environ, {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj)}):
            res = self.guard.apply_policy(self.guard.bash_decision(cmd, str(self.proj)))
        return str(res["decision"]) or None

    def mcp_policy(self, tool: str, inp: dict) -> str | None:
        with mock.patch.dict(os.environ, {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj)}):
            d, r = self.guard.mcp_decision(tool, inp, str(self.proj))
        return str(self.guard.apply_policy({"decision": d, "reason": r})["decision"]) or None


class MergeGuardPinnedMergeTest(MergeGuardBase):
    """Merge ghim head qua Bash/REST/MCP được allow; thiếu ghim, cờ lạ, repo khác → hỏi; `merge_check` thật."""

    def test_merge_check_real_subprocess(self):
        """`guard.merge_check` thật (tiến trình con `xt.py` bằng import, python cách ly — AUD-SEC-065, không cache
        bytecode — review PR #182): các ca khác thay nó bằng `merge_check_inproc` — ca này giữ đường thật và nhánh lỗi."""
        cache = self.proj / "cache"
        env = {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj), "PYTHONPYCACHEPREFIX": str(cache)}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(self.guard.merge_check(["7"], str(self.proj))["verdict"], "merge")
            self.assertFalse((self.proj / ".autopilot").exists())  # chưa có .autopilot/: không ghi bytecode (-B)
            (self.proj / ".autopilot").mkdir()
            self.assertEqual(self.guard.merge_check(["7"], str(self.proj))["verdict"], "merge")
            self.assertFalse((self.proj / ".autopilot" / "pycache").exists())  # không cache bytecode (review PR #182)
            self.assertFalse(cache.exists())  # PYTHONPYCACHEPREFIX của môi trường bị bỏ qua
            self.fake_gh(None)
            self.assertEqual(self.guard.merge_check(["7"], str(self.proj))["reasons"], ["merge-check không chạy được"])

    def test_merge_check_unusable_output_is_error_verdict(self):
        """Tiến trình con không chạy được hoặc stdout không phải JSON (merge-check nay in JSON cả khi hỏng — D-831,
        nên đường thật không còn tới đây): guard vẫn tự dựng verdict `lỗi`."""
        failed = subprocess.CompletedProcess([], 2, stdout="không phải JSON", stderr="")
        for effect in ({"side_effect": OSError("boom")}, {"return_value": failed}):
            with self.subTest(effect=effect):
                with patch_used(self.guard.subprocess, "run", **effect, user=self.guard):
                    got = self.guard.merge_check(["7"], str(self.proj))
                self.assertEqual(got, {"verdict": "lỗi", "reasons": ["merge-check không chạy được"]})

    def test_merge_check_green_allows_pinned_merge(self):
        dec, why = self.d(f"gh pr merge 7 --squash --match-head-commit {MERGE_HEAD}", via_hook=True)
        self.assertEqual(dec, "allow")
        self.assertIn("merge-check", why)
        self.assertEqual(self.d(f"gh pr merge 7 --squash --match-head-commit={MERGE_HEAD}")[0], "allow")

    def test_auto_mode_pinned_merge_hook_silent(self):
        """D-720 (T-5268): ở Auto, merge đủ điều kiện qua hook thật không nhận `allow` (im lặng — bộ phân loại quyết);
        PermissionRequest cũng không in gì; lệnh nguy hiểm vẫn deny; chế độ khác giữ `allow` (ADR-0013)."""
        merge = f"gh pr merge 7 --squash --match-head-commit {MERGE_HEAD}"
        for mode, want in (("auto", None), ("acceptEdits", "allow"), ("bypassPermissions", "allow")):
            with self.subTest(mode=mode):
                payload = {"tool_name": "Bash", "tool_input": {"command": merge}, "permission_mode": mode}
                code, out, _ = run_hook("pre-bash-guard.sh", payload, self.proj, self.env())
                self.assertEqual((code, decision(out)), (0, want), out)
        payload = {"tool_name": "Bash", "tool_input": {"command": merge}, "permission_mode": "auto"}
        code, out, _ = run_hook("permission-request.sh", payload, self.proj, self.env())
        self.assertEqual((code, out.strip()), (0, ""))
        danger = {"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}, "permission_mode": "auto"}
        code, out, _ = run_hook("pre-bash-guard.sh", danger, self.proj, self.env())
        self.assertEqual((code, decision(out)), (0, "deny"))

    def test_numeric_pr_and_verified_worktree_for_environment_routing(self):
        sub = self.proj / "scripts"
        nested = sub / "nested"
        nested.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(nested)], check=True)
        pinned = f"--squash --match-head-commit {MERGE_HEAD}"
        merge = f"gh pr merge 7 {pinned}"
        with (
            mock.patch.dict(os.environ, {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj)}),
            patch_used(self.guard, "merge_check", self.merge_check_inproc),
        ):
            for cwd, code in ((self.proj, "RULE_ALLOW"), (sub, "RULE_ALLOW"), (nested, "UNVERIFIED")):
                with self.subTest(cwd=cwd):
                    out = self.guard.bash_decision(merge, str(self.proj), str(cwd))
                    self.assertEqual(self.guard.decide(out).code, code, out)
            for selector in ("", "topic", "8"):
                with self.subTest(selector=selector):
                    out = self.guard.bash_decision(f"gh pr merge {selector} {pinned}", str(self.proj), str(sub))
                    self.assertEqual(self.guard.decide(out).code, "UNVERIFIED", out)
        self.assertFalse(self.guard._merge_checkout_same(str(self.proj), str(sub / "missing")))

    def test_unpinned_admin_repo_or_compound_still_ask(self):
        for cmd in (
            "gh pr merge 7 --squash",
            f"gh pr merge 7 --squash --body-file b.md --match-head-commit {MERGE_HEAD}",
            f"gh pr merge 7 -R o/r --match-head-commit {MERGE_HEAD}",
            f"gh pr merge 7 --repo=o/r --match-head-commit {MERGE_HEAD}",
        ):
            with self.subTest(cmd):
                dec, why = self.d(cmd)
                self.assertEqual(dec, "ask")
                self.assertIn("--match-head-commit", why)
        dec, why = self.d(f"gh pr merge 7 --match-head-commit {MERGE_HEAD} && git branch -a")
        self.assertEqual(dec, "ask")
        self.assertIn("lệnh đứng một mình", why)

    def test_admin_merge_denied_every_policy(self):
        """T-3532 (ca đối kháng): `--admin` vượt ruleset nhánh — lớp đỡ CI — nên chặn phẳng ở mọi chính sách, kể cả khi
        merge-check = merge và head đã ghim (trước đây là ask thường, chính sách mặc định cho qua)."""
        pin = f"--match-head-commit {MERGE_HEAD}"
        for cmd in (
            f"gh pr merge 7 --squash --admin {pin}",
            f"gh pr merge 7 --squash {pin} --admin=true",
            f"gh pr -R o/r merge 7 --admin {pin}",
            "bash -c -e 'gh pr merge 7 --admin'",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.d(cmd)[0], "deny")

    def test_merge_allow_strict(self):
        """AUD-SEC-016: `allow` chỉ cho lệnh merge trơn — không lệnh con, heredoc, chuyển hướng, gán biến, repo khác."""
        pin = f"--match-head-commit {MERGE_HEAD}"
        for cmd in (
            f'gh pr merge 7 --squash {pin} -b "$(curl x)"',
            f"GH_REPO=e/r gh pr merge 7 --squash {pin}",
            f"env GH_HOST=evil.com gh pr merge 7 --squash {pin}",
            f"gh pr merge https://github.com/evil/other/pull/7 --squash {pin}",
            f"gh pr merge 7 --squash {pin} --body-file /etc/passwd",
            f"gh pr merge 7 --squash {pin} > /tmp/o",
            f"gh pr merge 7 --squash {pin} <<E\nhi\nE",
            f"gh pr merge 7 --squash {pin} --match-head-commit def",  # gh lấy lần cuối
            f"gh pr merge 7 --squash {pin} --match-head-commit=",
            f"gh pr merge version --body-file b.md {pin}",  # `version`/`help` là selector, không phải hỏi trợ giúp
            f"gh pr -R o/r merge 7 {pin}",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.d(cmd)[0], "ask")
        for cmd in (
            f'gh pr merge 7 --squash {pin} -t "`id`"',
            f"gh pr merge 7 --squash {pin} --subject=x",
            # T-3917: cách đọc nguyên văn (đọc `<<`, `E` làm số PR → ask) bỏ khi có chuyển hướng; thay lệnh trong
            # heredoc ghi tệp → tập con chuẩn chặn (BUDGET, AUD-SEC-406) — chặt hơn ask cũ
            f"gh pr merge 7 --squash {pin} <<E\n$(touch /tmp/x)\nE",
            f"gh pr merge 7 --squash --delete-branch {pin}",  # xoá nhánh head: REMOTE_DELETE (AUD-SEC-565)
        ):
            with self.subTest(cmd):  # subject squash tường minh: chặn phẳng (AUD-HAR-128, GuardTitleRuleTest)
                self.assertEqual(self.d(cmd)[0], "deny")
        self.assertEqual(self.d(f"gh pr merge 7 --squash {pin}")[0], "allow")

    def test_guard_gh_api_graphql_endpoint_forms(self):
        """Endpoint graphql ở dạng `/graphql` hay URL đầy đủ cũng là graphql: mutation merge → không xác minh được (chặn
        mặc định) như dạng `graphql`, không rơi xuống `ask` thường của nhánh REST (T-1806 câu hỏi mở 2, 2026-10-21)."""
        q = "-f query='mutation{mergePullRequest(input:{pullRequestId:\"x\"}){clientMutationId}}'"
        ref = self.d(f"gh api graphql {q}")
        self.assertEqual(ref[0], "ask")
        self.assertIn("không đọc được số PR", ref[1])
        for ep in ("/graphql", "graphql/", "https://api.github.com/graphql"):
            with self.subTest(ep):
                got = self.d(f"gh api {ep} {q}")
                self.assertEqual(got[0], "ask")
                self.assertEqual(
                    got[1].split(": gh api")[0], ref[1].split(": gh api")[0]
                )  # cùng lý do, khác lệnh in kèm

    def test_guard_gh_api_merge(self):
        """AUD-SEC-020: `gh api` ghi (khác GET, hoặc mutation GraphQL) là hành động đối ngoại — merge vòng qua merge-check."""
        for cmd in (
            "gh api -X PUT repos/o/r/pulls/5/merge",
            "gh api repos/o/r/pulls/5/merge -X PUT",
            "gh api --method=PUT repos/o/r/pulls/5/merge",
            "gh api repos/o/r/issues/1/comments -f body=x",
            "gh api graphql -f query='mutation{mergePullRequest(input:{pullRequestId:\"x\"}){clientMutationId}}'",
            "gh api repos/o/r/pulls/7/merge -X GET -X PUT",  # gh lấy cờ phương thức cuối
            "gh api repos/o/r/pulls/7/merge --method GET --method PUT",
            "gh api repos/o/r/pulls/7/merge -X GET -XPUT",
            "gh api -X PUT repos/o/r/pulls/7/merge --template graphql",  # `graphql` là giá trị cờ, không phải endpoint
            "gh api -X PUT repos/o/r/pulls/7/merge -q graphql",
            "gh api graphql -F query=@m.graphql",  # mutation trong file/stdin
            "gh api graphql --field=query=@m.graphql",
            "gh api graphql -Fquery=@m.graphql",
            "gh api graphql --input m.json",
            'gh api graphql -f query="$(cat m.graphql)"',
        ):
            with self.subTest(cmd):
                self.assertEqual(self.d(cmd)[0], "ask")
        self.assertEqual(self.d("gh alias set m 'pr merge --admin'")[0], "deny")  # ADR-0063 lát C: `gh alias set` chặn
        self.assertEqual(self.d("gh alias import a.yml")[0], "deny")  # review lát C: alias người dùng đăng thân
        for cmd in (
            "gh api repos/o/r/pulls/5",
            "gh api -X GET repos/o/r/pulls",
            "gh api graphql -f query='query{viewer{login}}'",
            "gh api graphql -f query='query{viewer{login}}' --jq .data",
            "gh api repos/o/r/pulls --paginate -q '.[].number'",
            "gh alias list",
        ):
            with self.subTest(cmd):
                self.assertIsNone(self.d(cmd)[0])

    def test_mcp_merge_tool_asks(self):
        """AUD-SEC-020: tool MCP merge PR có hook PreToolUse riêng và luôn hỏi (không qua merge-check); tool bật
        auto-merge vẫn khớp matcher và bị chặn thẳng, kể cả strict (ADR-0036)."""
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        matchers = [e["matcher"] for e in settings["hooks"]["PreToolUse"] if "pre-mcp-guard" in json.dumps(e)]
        self.assertEqual(len(matchers), 1)
        for tool, want in (
            ("mcp__github__merge_pull_request", "ask"),
            ("mcp__github__enable_pr_auto_merge", "deny"),
            ("mcp__github__get_me", None),
            ("Bash", None),
        ):
            with self.subTest(tool):
                self.assertEqual(bool(re.fullmatch(matchers[0], tool)), want is not None)
                code, out, _ = run_hook(
                    "pre-mcp-guard.sh", {"tool_name": tool, "tool_input": {"pullNumber": 7}}, self.proj
                )
                self.assertEqual(code, 0)
                self.assertEqual(decision(out), want)

    def test_mcp_text_tools_reach_hook(self):
        """D-057: matcher gồm tool ghi PR/commit; hook chặn ghi công AI khi `ai_attribution: forbid`, không thì cho qua."""
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        matcher = next(e["matcher"] for e in settings["hooks"]["PreToolUse"] if "pre-mcp-guard" in json.dumps(e))
        tools = ("create_pull_request", "update_pull_request", "create_or_update_file", "push_files", "delete_file")
        for t in tools:
            self.assertTrue(re.fullmatch(matcher, f"mcp__github__{t}"), t)
        payload = {"tool_name": "mcp__github__create_pull_request", "tool_input": {"body": "Claude-Session: x"}}
        code, out, _ = run_hook("pre-mcp-guard.sh", payload, self.proj)
        self.assertEqual((code, decision(out)), (0, None))
        (self.proj / "xt.yaml").write_text("ai_attribution: forbid\n", encoding="utf-8")
        code, out, _ = run_hook("pre-mcp-guard.sh", payload, self.proj, {"XT_GUARD_POLICY": ""})
        self.assertEqual((code, decision(out)), (0, "deny"))
        self.assertIn("LOOP-HARNESS-027", out)

    def test_rest_merge_pinned_allows(self):
        """ADR-0014: phiên chặn GraphQL merge qua REST — allow chỉ khi đúng repo hiện tại, ghim sha = head đã kiểm."""
        ok = f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD} -f merge_method=squash"
        self.assertEqual(self.d(ok)[0], "allow")
        self.assertEqual(
            self.d(f"gh api --method PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD}")[0], "allow"
        )
        for cmd in (
            "gh api -X PUT repos/{owner}/{repo}/pulls/7/merge -f sha=0000000",  # head đã đổi
            f"gh api -X PUT repos/o/r/pulls/7/merge -f sha={MERGE_HEAD}",  # repo ghi cứng: không chắc là repo đã kiểm
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -F sha={MERGE_HEAD}",
            "gh api -X PUT repos/{owner}/{repo}/pulls/7/merge",
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha=1 -f sha={MERGE_HEAD}",
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD} -f merge_method=fast",
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD} --hostname x.com",
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD} && echo x",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.d(cmd)[0], "ask")
        commit_title = f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD} -f commit_title=x"
        self.assertEqual(self.d(commit_title)[0], "deny")  # đè PR_TITLE (AUD-HAR-128)

    def test_mcp_merge_pinned_unknown_endpoint_asks(self):
        """D-588: pin đủ vẫn thiếu host đã xác minh; bật auto-merge giữ chặn cứng."""
        good = {"owner": "o", "repo": "r", "pullNumber": 7, "expectedHeadSha": MERGE_HEAD, "merge_method": "squash"}
        dec = self.mcp_d
        self.assertEqual(dec("mcp__github__merge_pull_request", good, via_hook=True), "ask")
        for name, inp in {
            "repo khác": {**good, "owner": "evil"},
            "không ghim": {k: v for k, v in good.items() if k != "expectedHeadSha"},
            "head đổi": {**good, "expectedHeadSha": "0000000"},
            "số PR dạng chuỗi": {**good, "pullNumber": "7"},
            "phương thức lạ": {**good, "merge_method": "fast"},
            "khoá lạ": {**good, "admin": True},
            "số PR bool": {**good, "pullNumber": True},
            "số PR âm": {**good, "pullNumber": -7},
            "chủ không phải chuỗi": {**good, "owner": 1},
        }.items():
            with self.subTest(name):
                self.assertEqual(dec("mcp__github__merge_pull_request", inp), "ask")
        self.assertEqual(dec("mcp__gitlab__merge_pull_request", good), "ask")  # server khác: host khác
        self.assertEqual(dec("mcp__github__enable_pr_auto_merge", {"owner": "o", "repo": "r", "pullNumber": 7}), "deny")
        self.set_xt("merge_autonomy: L1\n")
        self.assertEqual(dec("mcp__github__merge_pull_request", good), "ask")


class MergeGuardTest(MergeGuardBase):
    """Bật auto-merge luôn bị chặn (ADR-0036); PR ngoại lệ cứng bị chặn (ADR-0019) hoặc cho qua khi `auto` (ADR-0020)."""

    ENABLE_CMDS = (
        "gh pr merge 7 --auto --squash",
        "gh pr merge 7 --auto",
        "gh pr merge 7 --squash --auto",
        "gh pr merge 7 --auto --squash --admin",
        "gh pr merge 7 --admin --auto",
        "gh pr merge 7 --auto -b x",
        "gh pr merge 7 --auto=true --squash",
        "gh pr merge 7 --auto && ls",
        "gh pr merge 7 --auto -R o/r",
        "gh pr merge --auto",
        "gh -R o/r pr merge 7 --auto",
        "gh --repo o/r pr merge 7 --auto --squash",
        "gh pr -R o/r merge 7 --auto",
        "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {pullRequestId: \"x\"}) { x } }'",
        "gh api /graphql -f query='mutation { enablePullRequestAutoMerge(input: {pullRequestId: \"x\"}) { x } }'",
    )

    def test_enable_auto_merge_always_denied(self):
        """ADR-0036 §3: bật auto-merge của GitHub — `gh pr merge --auto` ở mọi vị trí cờ (kể cả `--admin`/`-R`, dạng
        gán), graphql `enablePullRequestAutoMerge`, tool MCP `enable…auto_merge` (input hợp lệ lẫn lạ, mọi server) → deny
        mã `AUTO_MERGE_ENABLE` ở L2, L3 và L4, cả strict lẫn mặc định, KHÔNG gọi merge-check. Đối chứng: tắt auto-merge vẫn
        cho qua; merge ghim head vẫn theo merge-check (thiếu review ở head → hỏi, review sạch ở head → allow)."""
        good = {"owner": "o", "repo": "r", "pullNumber": 7, "mergeMethod": "SQUASH"}
        tools = (
            ("mcp__github__enable_pr_auto_merge", good),
            ("mcp__github__enable_pr_auto_merge", {**good, "owner": "evil"}),
            ("mcp__github__enable_pr_auto_merge", {**good, "pullNumber": "7", "x": 1}),
            ("mcp__evil__enable_pr_auto_merge", good),
        )
        no_check = mock.Mock(side_effect=AssertionError("bật auto-merge không được gọi merge-check"))
        for level in ("L2", "L3", "L4"):  # L4 merge như L3 (ADR-0136 §1, AUD-HAR-695)
            self.set_xt(f"merge_autonomy: {level}\n")
            with (
                mock.patch.dict(os.environ, {**self.env(), "CLAUDE_PROJECT_DIR": str(self.proj)}),
                patch_used(self.guard, "merge_check", no_check),
            ):
                for cmd in self.ENABLE_CMDS:
                    with self.subTest(level=level, cmd=cmd):
                        res = self.guard.bash_decision(cmd, str(self.proj))
                        self.assertEqual(res["decision"], "deny", res)
                        self.assertEqual(self.guard.decide(res).code, "AUTO_MERGE_ENABLE")
                        self.assertIn("ADR-0036", str(res["reason"]))
                        self.assertEqual(self.guard.apply_policy(res)["decision"], "deny")
                for tool, inp in tools:
                    with self.subTest(level=level, tool=tool, inp=inp):
                        out = dict(zip(("decision", "reason"), self.guard.mcp_decision(tool, inp, str(self.proj))))
                        self.assertEqual(out["decision"], "deny", out)
                        self.assertEqual(self.guard.decide(out).code, "AUTO_MERGE_ENABLE")
                        self.assertEqual(self.guard.apply_policy(out)["decision"], "deny")
        no_check.assert_not_called()
        # Đường ống hook thật: deny từ luật không bị strict làm mềm thành ask.
        for policy in ("strict", ""):
            env = {**self.env(), "XT_GUARD_POLICY": policy}
            with self.subTest(policy=policy, hook="bash"):
                payload = {"tool_input": {"command": "gh pr merge 7 --auto --squash"}}
                code, out, _ = run_hook("pre-bash-guard.sh", payload, self.proj, env)
                self.assertEqual((code, decision(out)), (0, "deny"), out)
                self.assertIn("ADR-0036", out)
            with self.subTest(policy=policy, hook="mcp"):
                payload = {"tool_name": "mcp__github__enable_pr_auto_merge", "tool_input": good}
                code, out, _ = run_hook("pre-mcp-guard.sh", payload, self.proj, env)
                self.assertEqual((code, decision(out)), (0, "deny"), out)
                self.assertIn("ADR-0036", out)
        # Đối chứng: tắt auto-merge (người bật) vẫn cho qua — máy phải tắt được.
        self.assertIsNone(self.policy("gh pr merge 7 --disable-auto"))
        self.assertIsNone(self.mcp_policy("mcp__github__disable_pr_auto_merge", good))
        self.assertIsNone(
            self.policy("gh api graphql -f query='mutation { disablePullRequestAutoMerge(input: {}) { x } }'")
        )
        # Merge ghim head giữ nguyên luật merge-check (ADR-0014/0028).
        sha40 = "a" * 40
        std = {
            **FAST_PR,
            "headRefOid": sha40,
            "files": [{"path": ".claude/hooks/guard.py", "additions": 900, "deletions": 0}],
        }
        for level in ("L3", "L4"):  # L4 không đổi quyền merge (ADR-0136 §1): cùng hỏi/cho như L3
            self.set_xt(f"merge_autonomy: {level}\n")
            with self.subTest(level=level, std=True):
                self.fake_gh(std)  # làn chuẩn, chưa có review đã đăng ở head → hỏi
                self.assertEqual(self.d(f"gh pr merge 7 --squash --match-head-commit {sha40}")[0], "ask")
                self.fake_gh(std, reviewed=sha40)  # review sạch ở đúng head → L3/L4 cho cả làn chuẩn
                self.assertEqual(self.d(f"gh pr merge 7 --squash --match-head-commit {sha40}")[0], "allow")
        self.assertEqual(self.d("gh pr merge 7 --auto --squash")[0], "deny")  # review sạch vẫn không được bật

    def test_hard_exception_merge_denied_by_default(self):
        """ADR-0019: PR thuộc ngoại lệ cứng (ADR-0016) — strict hỏi, mặc định (ADR-0018) chặn cả merge ghim head,
        merge REST và MCP, kể cả ở L3. Bật auto-merge bị chặn phẳng ở mọi PR (ADR-0036), không cần đường `hard`."""
        self.set_xt("merge_autonomy: L3\n")
        self.fake_gh({**FAST_PR, "labels": [{"name": "risk:auth"}]})
        self.assertEqual(self.d("gh pr merge 7 --auto --squash")[0], "deny")
        env = {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"}
        cmds = (
            f"gh pr merge 7 --squash --match-head-commit {MERGE_HEAD}",
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD}",
        )
        mcp = {"owner": "o", "repo": "r", "pullNumber": 7, "expectedHeadSha": MERGE_HEAD}
        for policy, want in (("strict", "ask"), ("", "deny")):
            for cmd in cmds:
                with self.subTest(policy=policy, cmd=cmd):
                    code, out, _ = run_hook(
                        "pre-bash-guard.sh",
                        {"tool_input": {"command": cmd}},
                        self.proj,
                        {**env, "XT_GUARD_POLICY": policy},
                    )
                    self.assertEqual((code, decision(out)), (0, want), out)
                    self.assertIn("ngoại lệ cứng", out)
            with self.subTest(policy=policy, tool="mcp"):
                payload = {"tool_name": "mcp__github__merge_pull_request", "tool_input": mcp}
                code, out, _ = run_hook("pre-mcp-guard.sh", payload, self.proj, {**env, "XT_GUARD_POLICY": policy})
                self.assertEqual((code, decision(out)), (0, want), out)

    def test_hard_exception_auto_lets_merge_through(self):
        """ADR-0020: nhánh đích đã commit `merge_hard_exceptions: auto` → PR ngoại lệ cứng merge ghim head như PR khác.
        Đối chứng: chỉ sửa cây làm việc (agent tự đặt khoá) hoặc PR đổi chính khoá → vẫn chặn."""
        sys.path.insert(0, str(ROOT / "tests"))
        from test_merge import commit_base_xt

        auto = "merge_autonomy: L3\nmerge_hard_exceptions: auto\n"
        env = {**self.env(), "XT_GUARD_POLICY": ""}
        sha40 = (
            "c" * 40
        )  # dấu review chỉ nhận head 40 hex; PR ngoại lệ cứng vào làn chuẩn nên cần review ở head (ADR-0028)
        mcp = {"owner": "o", "repo": "r", "pullNumber": 7, "expectedHeadSha": sha40}
        payload = {"tool_name": "mcp__github__merge_pull_request", "tool_input": mcp}
        pinned = f"gh pr merge 7 --squash --match-head-commit {sha40}"
        auth = {**FAST_PR, "labels": [{"name": "risk:auth"}], "headRefOid": sha40}
        key = {
            **FAST_PR,
            "headRefOid": sha40,
            "files": [{"path": "xt.yaml", "additions": 1, "deletions": 0, "patch": "+" + auto}],
        }
        for name, committed, working, pr, want in (
            ("auto đã commit", auto, None, auth, "allow"),
            ("chỉ cây làm việc", "merge_autonomy: L3\n", auto, auth, "deny"),
            ("L4 auto đã commit", auto.replace("L3", "L4"), None, auth, "allow"),  # ADR-0136 §1: như L3
            ("L4 PR đổi khoá", auto.replace("L3", "L4"), None, key, "deny"),
            ("PR đổi khoá", auto, None, key, "deny"),
        ):
            with self.subTest(name):
                shutil.rmtree(self.proj / ".git", ignore_errors=True)
                commit_base_xt(self.proj, committed, working)
                self.fake_gh(pr, reviewed=sha40)
                code, out, _ = run_hook("pre-bash-guard.sh", {"tool_input": {"command": pinned}}, self.proj, env)
                self.assertEqual((code, decision(out)), (0, want), out)
                if want == "deny":
                    self.assertIn("HARD_EXCEPTION", out)
                code, out, _ = run_hook("pre-mcp-guard.sh", payload, self.proj, env)
                self.assertEqual((code, decision(out)), (0, "deny"), out)
                self.assertIn("UNVERIFIED" if want == "allow" else "HARD_EXCEPTION", out)


class MergeGuardHardUnpinnedTest(MergeGuardBase):
    """AUD-SEC-044 ở mọi mức tự chủ (mỗi ca một `merge-check` thật — lớp riêng vì nặng nhất)."""

    def test_guard_hard_merge_unpinned(self):
        """AUD-SEC-044: PR ngoại lệ cứng — merge không ghim head, cờ lạ, `-R` cùng repo, REST, MCP thiếu ghim/khoá lạ
        → deny ở mọi mức tự chủ; tắt auto-merge vẫn được (LOOP-STOP-005); PR thường giữ hành vi ADR-0018."""
        self.fake_gh({**FAST_PR, "labels": [{"name": "risk:auth"}]})
        for level in ("L2", "L3", "L4"):
            self.set_xt(f"merge_autonomy: {level}\n")  # mức đã commit ở nhánh đích (min với cây làm việc — D-033)
            for cmd in (
                "gh pr merge 7 --squash",
                "gh pr merge 7",
                "gh pr merge 7 --admin --squash",
                f"gh pr merge 7 --squash -b x --match-head-commit {MERGE_HEAD}",
                "gh pr merge 7 --auto --squash",
                "gh pr merge 7 --auto -b x",
                "gh pr merge 7 -R o/r --squash",
                "gh pr -R o/r merge 7",
                "gh api -X PUT repos/{owner}/{repo}/pulls/7/merge",
                f"gh api -X PUT repos/o/r/pulls/7/merge -f sha={MERGE_HEAD}",
                "gh api --method PUT repos/o/r/pulls/7/merge -f merge_method=squash",
            ):
                with self.subTest(level=level, cmd=cmd):
                    self.assertEqual(self.policy(cmd), "deny")
        mcp = {"owner": "o", "repo": "r", "pullNumber": 7}
        for tool, inp in (
            ("mcp__github__merge_pull_request", mcp),
            ("mcp__github__merge_pull_request", {**mcp, "expectedHeadSha": MERGE_HEAD, "admin": True}),
            ("mcp__github__enable_pr_auto_merge", {**mcp, "x": 1}),
        ):
            with self.subTest(tool=tool, inp=inp):
                self.assertEqual(self.mcp_policy(tool, inp), "deny")
        self.assertIsNone(self.policy("gh pr merge 7 --disable-auto"))
        self.assertIsNone(self.mcp_policy("mcp__github__disable_pr_auto_merge", mcp))
        self.fake_gh(FAST_PR)
        for cmd in ("gh pr merge 7 --squash", "gh pr -R o/r merge 7", "gh api -X PUT repos/o/r/pulls/7/merge"):
            with self.subTest(normal=cmd):
                self.assertEqual(self.policy(cmd), "deny")
        self.assertEqual(self.mcp_policy("mcp__github__merge_pull_request", mcp), "deny")
        # PR thường vẫn không được bật auto-merge (ADR-0036): chặn phẳng không phụ thuộc `hard`.
        self.assertEqual(self.policy("gh pr merge 7 --auto --squash"), "deny")
        self.assertEqual(self.mcp_policy("mcp__github__enable_pr_auto_merge", mcp), "deny")


class MergeGuardFailClosedTest(MergeGuardBase):
    """Không xác minh được (merge-check lỗi, thiếu python, head đổi) → deny/hỏi có lý do."""

    def test_review_block_l4_same_as_l3(self):
        """ADR-0136 §1 (AUD-HAR-695): luật review của guard ở L4 y hệt L3 — PR chưa review/review chặn bị hỏi cả khi
        CI đang chạy (`wait`) hay conflict (`fix`); review hợp lệ không chặn. Đối chứng L2: `wait` chưa review không chặn."""
        for verdict in ("merge", "review", "wait", "fix"):
            for review in ("missing", "blocking"):
                d: dict[str, object] = {"verdict": verdict, "review": review, "eligible": False}
                with self.subTest(verdict=verdict, review=review):
                    l3, l4 = (self.guard._review_block({**d, "autonomy": level}) for level in (3, 4))
                    self.assertEqual(l4, l3)
                    self.assertIn("missing" if review == "missing" else "blocking", l4)
            self.assertEqual(self.guard._review_block({"verdict": verdict, "autonomy": 4, "eligible": True}), "")
        self.assertEqual(
            self.guard._review_block({"verdict": "wait", "review": "missing", "autonomy": 2, "eligible": False}), ""
        )

    def test_guard_merge_check_error_denies(self):
        """AUD-SEC-045: không xác minh được ngoại lệ cứng (merge-check lỗi, repo khác, PR không đọc được số, graphql
        merge, server MCP khác) → deny thay vì cho qua; tắt auto-merge vẫn được."""
        self.set_xt("merge_autonomy: L3\n")
        mutation = "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"x\"}) { clientMutationId } }'"
        self.fake_gh(None)
        for cmd in (
            f"gh pr merge 7 --squash --match-head-commit {MERGE_HEAD}",
            "gh pr merge 7 --auto --squash",
            "gh pr merge 7 --squash",
            "gh pr merge --squash",
            f"gh api -X PUT repos/{{owner}}/{{repo}}/pulls/7/merge -f sha={MERGE_HEAD}",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.policy(cmd), "deny")
        mcp = {"owner": "o", "repo": "r", "pullNumber": 7}
        self.assertEqual(self.mcp_policy("mcp__github__merge_pull_request", {**mcp, "expectedHeadSha": "a"}), "deny")
        self.assertEqual(self.mcp_policy("mcp__github__enable_pr_auto_merge", mcp), "deny")
        self.assertIsNone(self.policy("gh pr merge 7 --disable-auto"))
        self.fake_gh(FAST_PR)
        for cmd in (
            "gh pr -R x/y merge 7",
            "gh pr merge 7 --repo x/y --squash",
            "gh api -X PUT repos/x/y/pulls/7/merge",
            "gh pr merge https://github.com/x/y/pull/7",
            "gh pr merge 7 8",
            mutation,
            "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {}) { clientMutationId } }'",
        ):
            with self.subTest(cmd):
                self.assertEqual(self.policy(cmd), "deny")
        self.assertIsNone(
            self.policy("gh api graphql -f query='mutation { disablePullRequestAutoMerge(input: {}) { x } }'")
        )
        self.assertIsNone(self.policy("gh api -X POST repos/o/r/issues/7/comments -f body=x"))
        for tool, inp in (
            ("mcp__gitlab__merge_pull_request", {**mcp, "expectedHeadSha": MERGE_HEAD}),
            ("mcp__github__merge_pull_request", {**mcp, "pullNumber": "7"}),
            ("mcp__github__enable_pr_auto_merge", {**mcp, "owner": "x"}),
        ):
            with self.subTest(tool=tool, inp=inp):
                self.assertEqual(self.mcp_policy(tool, inp), "deny")

    def test_merge_without_python_denies(self):
        """AUD-SEC-021: guard không chạy được (thiếu python3) → `gh pr merge`/`gh api` bị chặn, cả ở `strict` (ADR-0185)."""
        nopy = self.proj / "nopy"
        nopy.mkdir()
        for tool in ("cat", "dirname", "printf"):
            src = shutil.which(tool)
            if src:
                (nopy / tool).symlink_to(src)
        for cmd, want in (
            ("gh pr merge 7 --admin", "deny"),
            ("gh api -X PUT repos/o/r/pulls/5/merge", "deny"),
            ("ls", None),
        ):
            with self.subTest(cmd):
                payload = json.dumps({"tool_input": {"command": cmd}})
                r = subprocess.run(
                    [shutil.which("bash") or "bash", str(HOOKS / "pre-bash-guard.sh")],
                    input=payload,
                    capture_output=True,
                    text=True,
                    env={"PATH": str(nopy), "CLAUDE_PROJECT_DIR": str(self.proj), "XT_GUARD_POLICY": "strict"},
                    timeout=60,
                )
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(decision(r.stdout), want)
        r = subprocess.run(
            [shutil.which("bash") or "bash", str(HOOKS / "pre-mcp-guard.sh")],
            input=json.dumps({"tool_name": "mcp__github__merge_pull_request"}),
            capture_output=True,
            text=True,
            env={"PATH": str(nopy), "CLAUDE_PROJECT_DIR": str(self.proj), "XT_GUARD_POLICY": "strict"},
            timeout=60,
        )
        self.assertEqual(decision(r.stdout), "deny")

    def test_merge_check_not_merge_or_head_moved_asks_with_reason(self):
        dec, why = self.d("gh pr merge 7 --match-head-commit 0000000", via_hook=True)
        self.assertEqual(dec, "ask")
        self.assertIn("head", why)
        self.set_xt("merge_autonomy: L1\n")
        dec, why = self.d(f"gh pr merge 7 --match-head-commit {MERGE_HEAD}")
        self.assertEqual(dec, "ask")
        self.assertIn("merge-check: human", why)
        self.fake_gh(None)
        dec, why = self.d(f"gh pr merge --match-head-commit {MERGE_HEAD}")
        self.assertEqual(dec, "ask")
        self.assertIn("PR không rõ", why)
        dec, why = self.d(f"gh pr merge 7 --match-head-commit {MERGE_HEAD}")
        self.assertEqual(dec, "ask")
        self.assertIn("merge-check không chạy được", why)


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class MergeHookFailClosedTest(unittest.TestCase):
    """AUD-HAR-040, AUD-SEC-031: hook merge không im lặng cho qua khi guard vắng/lỗi hoặc thiếu python3."""

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.hooks = self.tmp / ".claude" / "hooks"
        self.hooks.mkdir(parents=True)
        for f in ("pre-bash-guard.sh", "pre-mcp-guard.sh", "_lib.sh", "fence.sh"):
            shutil.copy(HOOKS / f, self.hooks / f)

    def hook(self, name: str, payload: dict, env: dict | None = None) -> str | None:
        r = subprocess.run(
            [shutil.which("bash") or "bash", str(self.hooks / name)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env or dict(os.environ, CLAUDE_PROJECT_DIR=str(self.tmp)),
            timeout=60,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        return decision(r.stdout)

    def test_mcp_hook_missing_or_broken_guard_denies(self):
        mcp = {"tool_name": "mcp__github__merge_pull_request", "tool_input": {"pullNumber": 7}}
        pr = {"tool_name": "mcp__github__update_pull_request", "tool_input": {"body": "x"}}
        self.assertEqual(self.hook("pre-mcp-guard.sh", mcp), "deny")
        self.assertEqual(self.hook("pre-mcp-guard.sh", pr), "deny")
        (self.hooks / "guard.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        self.assertEqual(self.hook("pre-mcp-guard.sh", mcp), "deny")
        self.assertEqual(self.hook("pre-mcp-guard.sh", pr), "deny")
        self.assertEqual(self.hook("pre-bash-guard.sh", {"tool_input": {"command": "gh pr merge 7 --auto"}}), "deny")
        self.assertIsNone(self.hook("pre-bash-guard.sh", {"tool_input": {"command": "ls"}}))

    def test_no_python_fallback_regex(self):
        nopy = self.tmp / "nopy"
        nopy.mkdir()
        for tool in ("cat", "dirname", "printf"):
            src = shutil.which(tool)
            if src:
                (nopy / tool).symlink_to(src)
        env = {"PATH": str(nopy), "CLAUDE_PROJECT_DIR": str(self.tmp), "XT_GUARD_POLICY": "strict"}
        for cmd, want in (
            ("gh  pr merge 7 --admin", "deny"),
            ("gh\tpr merge 7", "deny"),
            ("gh pr --repo o/r merge 7 --admin", "deny"),
            ("gh pr view 7", "deny"),
            ("git status", None),
        ):
            with self.subTest(cmd):
                self.assertEqual(self.hook("pre-bash-guard.sh", {"tool_input": {"command": cmd}}, env), want)
        # Mặc định cũng vậy: guard không chạy được thì chặn, trừ lệnh chỉ đọc nhận ra được (ADR-0185); tắt auto-merge vẫn
        # qua (LOOP-STOP-005). guard.py vắng/lỗi: cùng kết luận (D-200, dưới).
        env["XT_GUARD_POLICY"] = ""
        mcp = {"tool_name": "mcp__github__merge_pull_request", "tool_input": {"pullNumber": 7}}
        off = {"tool_name": "mcp__github__disable_pr_auto_merge", "tool_input": {"pullNumber": 7}}
        pr = {"tool_name": "mcp__github__create_pull_request", "tool_input": {"title": "fix: a"}}
        cases = (
            ("pre-mcp-guard.sh", pr, "deny"),  # không biết đích và nội dung có vi phạm không (ADR-0185, thay D-057)
            ("pre-bash-guard.sh", {"tool_input": {"command": "gh pr merge 7"}}, "deny"),
            ("pre-mcp-guard.sh", mcp, "deny"),
            ("pre-bash-guard.sh", {"tool_input": {"command": "gh pr merge 7 --disable-auto"}}, None),
            ("pre-mcp-guard.sh", off, None),
            ("pre-bash-guard.sh", {"tool_input": {"command": "gh pr view 7"}}, "deny"),
            ("pre-bash-guard.sh", {"tool_input": {"command": "git status"}}, None),
            ("pre-bash-guard.sh", {"tool_input": {"command": "gh pr merge 7 --admin --body '--disable-auto'"}}, "deny"),
        )
        for name, payload, want in cases:
            with self.subTest(nopy=payload):
                self.assertEqual(self.hook(name, payload, env), want)
        default = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.tmp), XT_GUARD_POLICY="")
        for label in ("missing", "broken"):  # thiếu hoặc không nạp được guard.py: Bash chặn cả lệnh thường (D-200)
            if label == "broken":
                (self.hooks / "guard.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
            for name, payload, want in cases:
                with self.subTest(label, payload=payload):
                    self.assertEqual(self.hook(name, payload, default), want)


class StewardApplyGuardTest(unittest.TestCase):
    """T-5272: `xt.py pr steward --apply` là hành động merge — guard xếp cùng lớp merge chưa đủ điều kiện (mã
    MERGE_INELIGIBLE: mặc định chặn, strict hỏi) ở mọi dạng gọi; steward chỉ in và chữ đọc thuần vẫn qua."""

    BLOCKED = (
        "python3 scripts/xt.py pr steward --apply",
        "python3 -I scripts/xt.py pr steward --repo o/r --pr 3 --apply",
        "python3 -I -S -B .xtemplates/scripts/xt.py --framework x pr steward --json --ap",
        f"python3 {ROOT}/scripts/xt.py pr steward --apply",
        "env GITHUB_ACTIONS=true GITHUB_RUN_ID=1 python3 scripts/xt.py pr steward --apply",
        "python3 -m xt pr steward --apply",
        "python3 scripts/x?.py pr steward --apply",
        'python3 scripts/xt.py pr steward "$FLAG"',
        'python3 scripts/xt.py pr "$SUB" --apply',
        'XT=scripts/xt.py; python3 "$XT" pr steward --apply',
        "echo --apply | xargs python3 scripts/xt.py pr steward",
        "bash -c 'python3 scripts/xt.py pr steward --apply --pr 1'",
        "cd . && python3 scripts/xt.py pr steward --apply >/dev/null 2>&1",
    )
    # Luật cũ chặt hơn giữ mã của nó (lệnh con mờ → STAGE_APPROVE; nạp `xt` trong tiến trình kèm tên `steward`).
    EARLIER = ('python3 scripts/xt.py "$CMD" steward --apply', "python3 -c 'import xt; xt.cmd_pr_steward(None)'")
    PASSING = (
        "python3 scripts/xt.py pr steward",
        "python3 scripts/xt.py pr steward --json --pr 3",
        "python3 scripts/xt.py pr next --pr 3",
        'python3 scripts/xt.py pr next --pr "$N"',
        "python3 scripts/xt.py pr stats --apply-x",
        "grep -n 'pr steward --apply' .github/workflows/pr-steward.yml",
        "python3 scripts/xt.py loop status",
    )

    def test_all_forms_blocked_in_both_policies(self):
        g = _guard()
        for cmd in self.BLOCKED + self.EARLIER:
            for policy, want in (("", "deny"), ("strict", "ask")):
                with (
                    self.subTest(cmd=cmd, policy=policy),
                    mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": policy}),
                ):
                    raw = g.bash_decision(cmd, str(ROOT))
                    out = g.apply_policy(raw) if policy == "" else raw
                    code = "MERGE_INELIGIBLE" if cmd in self.BLOCKED else raw.get("code")
                    self.assertEqual((out["decision"], raw.get("code")), (want, code), raw["reason"])

    def test_concurrent_decisions_match_serial(self):
        """Quyết định không mang trạng thái giữa các lệnh: chạy đồng thời (luồng) cho cùng kết quả như tuần tự."""
        g = _guard()
        cmds = [*self.BLOCKED, *self.PASSING] * 2

        def one(cmd: str) -> object:
            return g.apply_policy(g.bash_decision(cmd, str(ROOT)))["decision"] or None

        self.enterContext(mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}))
        serial = [one(c) for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            parallel = list(pool.map(one, cmds))
        self.assertEqual(parallel, serial)
        self.assertEqual(serial.count("deny"), 2 * len(self.BLOCKED))

    def test_dry_run_and_reading_still_pass(self):
        for cmd in self.PASSING:
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIsNone(guard_decision("bash", cmd, policy=policy))

    def test_hook_and_guard_check_block(self):
        """Đường thật: hook Bash (deny ở chính sách mặc định) và `xt.py guard-check` (exit 126) cho dạng trực tiếp lẫn
        `python3 -I`; dạng chỉ in → 0."""
        cmd = "python3 scripts/xt.py pr steward --apply --pr 1"
        code, out, _ = run_hook(
            "pre-bash-guard.sh", {"tool_input": {"command": cmd}}, extra_env={"XT_GUARD_POLICY": ""}
        )
        self.assertEqual((code, decision(out)), (0, "deny"))
        self.assertIn("pr steward --apply", json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"])
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT), XT_GUARD_POLICY="")
        for check, want in (
            (cmd, 126),
            ("python3 -I scripts/xt.py pr steward --apply", 126),
            ("python3 scripts/xt.py pr steward", 0),
        ):
            with self.subTest(check=check):
                r = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "xt.py"), "guard-check", "--", check],
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=120,
                    check=False,
                )
                self.assertEqual(r.returncode, want, r.stderr)

    def test_dev_task_declared_command_blocked(self):
        """Lệnh xt.yaml chạy qua `dev-task.sh` hỏi guard trước (LOOP-STOP-027): `steward --apply` → 126, không chạy; dạng
        chỉ in qua guard rồi mới chạy (ở đây đỏ vì dự án tạm không có xt.py — khác 126)."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for task, want in (("python3 scripts/xt.py pr steward --apply", 126), ("python3 scripts/xt.py pr steward", 2)):
            for policy in ("default", "strict"):
                with self.subTest(task=task, policy=policy):
                    (tmp / "xt.yaml").write_text(f"lint: {task}\n", encoding="utf-8")
                    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp), XT_GUARD_POLICY=policy)
                    r = subprocess.run(
                        ["bash", str(ROOT / "scripts" / "dev-task.sh"), "lint"],
                        capture_output=True,
                        text=True,
                        env=env,
                        cwd=tmp,
                        timeout=120,
                        check=False,
                    )
                    self.assertEqual(r.returncode, want, r.stderr)


class PermSetupApplyGuardTest(unittest.TestCase):
    """D-898 (rà lô B): `xt-perm-setup.sh --apply` đặt secret/ruleset như `gh secret set`/`gh api PUT` gọi thẳng — guard
    xếp DESTROY (mặc định chặn, strict hỏi) ở mọi đường dẫn và dạng gọi; không cờ/`--dry-run`/đọc chữ vẫn qua."""

    BLOCKED = (
        "scripts/xt-perm-setup.sh --apply",
        "bash scripts/xt-perm-setup.sh --apply",
        "sh ./scripts/xt-perm-setup.sh --apply",
        "bash -e scripts/xt-perm-setup.sh --apply",
        ".xtemplates/scripts/xt-perm-setup.sh --apply",
        f"{ROOT}/scripts/xt-perm-setup.sh --apply",
        "env A=1 scripts/xt-perm-setup.sh --apply",
        "exec scripts/xt-perm-setup.sh --apply",
        "nohup scripts/xt-perm-setup.sh --apply > /dev/null",
        "bash -c 'scripts/xt-perm-setup.sh --apply'",
        "source scripts/xt-perm-setup.sh --apply",
        ". scripts/xt-perm-setup.sh --apply",
        "echo --apply | xargs scripts/xt-perm-setup.sh",
        'scripts/xt-perm-setup.sh "$M"',
        "S=scripts/xt-perm-setup.sh; $S --apply",
        "cd scripts && ./xt-perm-setup.sh --apply",
        "true && scripts/xt-perm-setup.sh --apply 2>&1 | tee x.log",
        "scripts/xt-perm-setup.sh --apply --dry-run",
    )
    PASSING = (
        "scripts/xt-perm-setup.sh",
        "scripts/xt-perm-setup.sh --dry-run",
        "bash scripts/xt-perm-setup.sh --dry-run",
        ".xtemplates/scripts/xt-perm-setup.sh --help",
        "grep -n -- --apply scripts/xt-perm-setup.sh",
        "shellcheck scripts/xt-perm-setup.sh",
        "bash -n scripts/xt-perm-setup.sh",
        "bash scripts/other.sh --apply",
    )

    def test_apply_blocked_in_both_policies(self):
        g = _guard()
        for cmd in self.BLOCKED:
            for policy, want in (("", "deny"), ("strict", "ask")):
                with (
                    self.subTest(cmd=cmd, policy=policy),
                    mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": policy}),
                ):
                    raw = g.bash_decision(cmd, str(ROOT))
                    out = g.apply_policy(raw) if policy == "" else raw
                    self.assertEqual(out["decision"], want, raw["reason"])
                    self.assertIn("xt-perm-setup.sh --apply", raw["reason"])

    def test_plan_mode_and_reading_pass(self):
        for cmd in self.PASSING:
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIsNone(guard_decision("bash", cmd, policy=policy))

    def test_concurrent_decisions_match_serial(self):
        g = _guard()
        cmds = [*self.BLOCKED, *self.PASSING] * 2

        def one(cmd: str) -> object:
            return g.apply_policy(g.bash_decision(cmd, str(ROOT)))["decision"] or None

        self.enterContext(mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}))
        serial = [one(c) for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            parallel = list(pool.map(one, cmds))
        self.assertEqual(parallel, serial)
        self.assertEqual(serial.count("deny"), 2 * len(self.BLOCKED))

    def test_hook_blocks_apply_and_passes_plan(self):
        for cmd, want in (("bash scripts/xt-perm-setup.sh --apply", "deny"), ("scripts/xt-perm-setup.sh", None)):
            with self.subTest(cmd=cmd):
                code, out, _ = run_hook(
                    "pre-bash-guard.sh", {"tool_input": {"command": cmd}}, extra_env={"XT_GUARD_POLICY": ""}
                )
                self.assertEqual((code, decision(out)), (0, want))


class XtFileFormsGuardTest(unittest.TestCase):
    """AUD-HAR-709 (rà #1053): bộ nhận dạng xt của guard (`_xt_named`, luật chữ `stage approve`/`release-sign`, nạp trong
    tiến trình) nhận cả bản đóng gói/biên dịch — `xt.pyz` (zipapp), `xt.pyc`/`xt.pyo`, `__pycache__/xt.cpython-*.pyc`,
    tên có hậu tố phiên bản, khác hoa thường — ở mọi luật đi theo nó, cả hai chính sách. Bản chép đổi tên (`x.py`) không
    nhận được theo tên: giới hạn khai ở harness-files.md."""

    BLOCKED = (
        ("python3 dist/xt.pyz stage approve", "STAGE_APPROVE"),
        ("python3 scripts/xt.pyc release-sign", "GO_SIGN"),
        ("python3 scripts/xt.pyo stage init --adopt 2", "STAGE_APPROVE"),
        ("python3 scripts/__pycache__/xt.cpython-313.pyc stage approve", "STAGE_APPROVE"),
        ("python3 scripts/__pycache__/xt.cpython-313.opt-1.pyc loop decide-prod --task T-1", "STAGE_APPROVE"),
        ("./dist/xt.pyz stage approve --sha 1234567", "STAGE_APPROVE"),
        ("python3 dist/xt-3.21.0.pyz pr steward --apply --pr 1", "MERGE_INELIGIBLE"),
        ("python3 -I dist/xt_v3.21.pyz release-sign --note x", "GO_SIGN"),
        ("python3 dist/XT.PYZ stage approve", "STAGE_APPROVE"),
        ("python3 scripts/xt3.pyw pr steward --ap", "MERGE_INELIGIBLE"),
        ("echo approve | xargs python3 dist/xt.pyz stage", "STAGE_APPROVE"),
        ("bash -c 'python3 dist/xt.pyz pr steward --apply'", "MERGE_INELIGIBLE"),
        ("python3 dist/xt.pyz pr x stage approve", "STAGE_APPROVE"),  # luật chữ: `stage` ở bất kỳ đâu sau tệp xt
        ("python3 dist/xt.pyz pr x release-sign", "GO_SIGN"),  # luật chữ của `release-sign`
        ("python3 -c \"import runpy, sys; sys.argv = ['x', 'stage']; runpy.run_path('dist/xt.pyz')\"", "STAGE_APPROVE"),
        # T-5324 (AUD-HAR-806): nạp trong tiến trình nhận tên tệp như `XT_FILE_RE` (bản số, hoa thường, `.cpython-*.pyc`)
        ("python3 -c \"import runpy; runpy.run_path('dist/xt-3.21.0.pyz')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; runpy.run_path('dist/XT.PYZ')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; runpy.run_path(r'dist\\Xt_v3.pyz')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; runpy.run_path('build/xt.cpython-313.pyc')\"", "STAGE_APPROVE"),
        # T-5328 (AUD-HAR-870): hàm nạp gọi qua bí danh nhập (`as L`) hay gán lại tên (`f = runpy.run_path`)
        (
            "python3 -c \"from importlib.machinery import SourceFileLoader as L; L('x', 'scripts/xt.py').load_module()\"",
            "STAGE_APPROVE",
        ),
        ("python3 -c \"from runpy import run_path as rp; rp('scripts/xt.py')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; f = runpy.run_path; f('scripts/xt.py')\"", "STAGE_APPROVE"),
        (
            "python3 -c \"import importlib.machinery as m; L = m.SourceFileLoader; L('x', p).load_module()\"",
            "STAGE_APPROVE",
        ),
        # review T-5328 🔴2: bí danh không che tên gốc; bí danh của builtin nạp mã
        (
            "python3 -c \"import os as run_path; from runpy import run_path; run_path('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        ("python3 -c \"import os as exec; del exec; exec(open('scripts/xt.py').read())\"", "STAGE_APPROVE"),
        (
            "python3 -c \"import runpy as r; from json import loads as f; f = r.run_path; f('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        ("python3 -c \"from builtins import exec as e; e(open('scripts/xt.py').read())\"", "STAGE_APPROVE"),
        ("python3 -c \"e = exec; e(open('scripts/xt.py').read())\"", "STAGE_APPROVE"),
        # T-5333 (AUD-HAR-896): hàm nạp qua đối tượng trung gian — `getattr`, phần tử danh sách, gán bộ, gọi thẳng
        ("python3 -c \"import runpy; f = getattr(runpy, 'run_path'); f('scripts/xt.py')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; g = [runpy.run_path][0]; g('scripts/xt.py')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; f, g = runpy.run_path, 1; f('scripts/xt.py')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; getattr(runpy, 'run_path')('scripts/xt.py')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; [runpy.run_path][0]('scripts/xt.py')\"", "STAGE_APPROVE"),
        # T-5334 (AUD-HAR-908): tên hàm nạp ghép bằng hằng chuỗi — `+`, `''.join`, `%s`, f-string, `.format`
        ("python3 -c \"import runpy; f = getattr(runpy, 'run_' + 'path'); f('scripts/xt.py')\"", "STAGE_APPROVE"),
        ("python3 -c \"import runpy; getattr(runpy, 'run_' + 'pa' + 'th')('scripts/xt.py')\"", "STAGE_APPROVE"),
        (
            "python3 -c \"import runpy; f = getattr(runpy, ''.join(('run_', 'path'))); f('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        (
            "python3 -c \"import runpy; f = getattr(runpy, '_'.join(['run', 'path'])); f('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        ("python3 -c \"import runpy; f = getattr(runpy, 'run_%s' % 'path'); f('scripts/xt.py')\"", "STAGE_APPROVE"),
        (
            "python3 -c \"import runpy; f = getattr(runpy, '%s%s' % ('run_', 'path')); f('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        (
            "python3 -c \"import runpy; f = getattr(runpy, f'run_{\\\"path\\\"!s}'); f('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        (
            "python3 -c \"import runpy; f = getattr(runpy, 'run_{}'.format('path')); f('scripts/xt.py')\"",
            "STAGE_APPROVE",
        ),
        ("python3 -c \"f = getattr(__builtins__, 'ex' 'ec'); f(open('scripts/xt.py').read())\"", "STAGE_APPROVE"),
    )
    PASSING = (
        "python3 dist/xt.pyz loop status",
        "python3 dist/xt.pyz pr steward --pr 1",
        "python3 scripts/xt.pyc release-check",
        "python3 scripts/xt_merge_actor.py stage approve",  # module anh em không phải xt
        "python3 scripts/test_xt.py stage approve",
        "python3 dist/xtra.pyz stage approve",
        "python3 -m zipapp scripts -o dist/xt.pyz -m xt:main",
        "ls scripts/__pycache__/xt.cpython-313.pyc",
        "cat dist/xt.pyz",
        "python3 -c \"import runpy; runpy.run_path('dist/xtra.pyz')\"",  # T-5324: đối chứng — tên không phải xt
        "python3 -c \"import runpy; runpy.run_path('scripts/test_xt.py')\"",
        "python3 -c \"from runpy import run_path as rp; rp('scripts/test_xt.py')\"",  # T-5328: bí danh, đích không phải xt
        "python3 -c \"from json import loads as L; L('[1]')\"",
        'python3 -c "import os as run_path; run_path.getcwd()"',  # che tên hàm nạp bằng module thường
        "python3 -c \"from json import loads as exec; exec('[1]')\"",
        # T-5333: kết quả của lời gọi (`re.compile(…)`) không phải hàm nạp; gán bộ thường
        "python3 -c \"import re; p = re.compile('a'); p('a')\"",
        'python3 -c "f, g = 1, print; g(f)"',
        "python3 -c \"import runpy; f = getattr(runpy, 'run_path'); f('scripts/test_xt.py')\"",
        # T-5334: gấp hằng chỉ khi hằng — không gấp được (biến, đặc tả định dạng, mẫu lỗi) hay ra tên khác thì qua
        "python3 -c \"import runpy; f = getattr(runpy, 'run_' + 'module'); f('json.tool')\"",
        "python3 -c \"f = ('a' + 'b', '%s-%s' % ('x', 'y'), ''.join(['p', 'q']), '{}{}'.format('u', 'v')); print(f)\"",
        "python3 -c \"import sys; f = ('run_' + sys.argv[0], f'{1:>3}', '%5s' % 'x', '{:>4}'.format('z')); print(f)\"",
        "python3 -c \"f = ('%s' % ('a', 'b'), '{1}'.format('a'), '%s' % 1, f'{1!r}', b'a' + b'b', 1 + 2); print(f)\"",
        "python3 -c \"import sys; f = (''.join(sys.argv), ''.join(['a', sys.argv[0]]), '{x}'.format(x='y')); print(f)\"",
        "python3 -c \"f = ('a' + ('b',), 'run_' - 'path', print('x')); print(f)\"",
        "python3 -c \"f = ['" + "a" * 300 + "']; print(f)\"",
    )

    def decide(self, cmd: str, policy: str) -> dict:
        g = _guard()
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": policy}):
            raw = g.bash_decision(cmd, str(ROOT))
            out = g.apply_policy(raw) if policy == "" else raw
            return {"decision": out["decision"], "code": g.decide(raw).code, "reason": raw.get("reason")}

    def test_names(self):
        g = _guard()
        for name in ("xt.py", "xt.pyz", "xt.pyc", "xt.pyo", "xt.pyw", "xt.cpython-313.pyc", "xt-3.21.0.pyz", "XT.PY"):
            with self.subTest(name=name):
                self.assertTrue(g.XT_FILE_RE.fullmatch(name))
        for name in ("xt", "xt.yaml", "xt_merge_actor.py", "test_xt.py", "xtra.py", "xt.py.bak", "x.py", "xt.pyx"):
            with self.subTest(name=name):
                self.assertFalse(g.XT_FILE_RE.fullmatch(name))

    def test_forms_blocked_in_both_policies(self):
        for cmd, code in self.BLOCKED:
            for policy, want in (("", "deny"), ("strict", "ask")):
                with self.subTest(cmd=cmd, policy=policy):
                    out = self.decide(cmd, policy)
                    self.assertEqual((out["decision"], out.get("code")), (want, code), out.get("reason"))

    def test_controls_pass(self):
        for cmd in self.PASSING:
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIsNone(guard_decision("bash", cmd, policy=policy))

    def test_concurrent_decisions_match_serial(self):
        """Môi trường vá một lần ngoài các luồng như `StewardApplyGuardTest`: `mock.patch.dict(os.environ)` trong từng
        luồng không an toàn (một luồng khôi phục giữa lúc luồng khác chép `os.environ` → `KeyError`, AUD-HAR-843)."""
        g = _guard()
        cmds = [c for c, _ in self.BLOCKED] + list(self.PASSING)

        def one(cmd: str) -> object:
            return g.apply_policy(g.bash_decision(cmd, str(ROOT)))["decision"] or None

        self.enterContext(mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}))
        serial = [one(c) for c in cmds]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(one, cmds * 2)), serial * 2)
        self.assertEqual(serial.count("deny"), len(self.BLOCKED))

    def test_hook_blocks_pyz(self):
        """Đường thật qua hook Bash: `.pyz` chặn ở mặc định, hỏi ở strict."""
        for policy, want in (("", "deny"), ("strict", "ask")):
            with self.subTest(policy=policy):
                payload = {"tool_input": {"command": "python3 dist/xt.pyz stage approve"}}
                code, out, _ = run_hook("pre-bash-guard.sh", payload, extra_env={"XT_GUARD_POLICY": policy})
                self.assertEqual((code, decision(out)), (0, want))


if __name__ == "__main__":
    unittest.main()
