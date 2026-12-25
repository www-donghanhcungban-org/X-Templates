"""PR ở repo khác repo của phiên (ADR-0196): `merge-check --repo` và dạng lệnh duy nhất guard cho qua.

`gh` là bộ giả theo (host, repo, đường REST); không ca nào gọi mạng hay lệnh merge thật.
"""

from __future__ import annotations

import base64
import io
import json
import os
import subprocess
import sys
import time
import unittest.mock as mock
from contextlib import redirect_stdout
from pathlib import Path
from unittest import main
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
import guard
from test_xt_cli import TmpRepoCase, run_main, xt

import xt_merge_repos as repos

REAL_RUN = subprocess.run
HOST = "github.com"
HOME, APP = "me/home", "org/app"
BOM = "\ufeff"
HEAD, OTHER, BASE = "a" * 40, "c" * 40, "b" * 40
LAW = "merge_autonomy: L3\nmerge_actor: session\nmerge_review: optional\nmerge_hard_exceptions: auto\n"
OPEN = "merge_autonomy: L3\nmerge_repos: org/*\n"
CMD = f"gh pr merge 7 --repo {APP} --squash --match-head-commit {HEAD}"
LEDGER = "docs/autopilot/ACCEPTANCE.json"
GOOD = {"cross_repo": True, "verdict": "merge", "hard": [], "eligible": True, "reasons": [], "pr": 7}
GOOD |= {"repo": APP, "host": HOST, "head": HEAD}


class Gh:
    """GitHub giả: `files[(repo, path)]` là nội dung ở nhánh chính; ghi lại mọi lời gọi."""

    def __init__(self) -> None:
        self.files = {(HOME, "xt.yaml"): OPEN, (APP, "xt.yaml"): LAW}
        self.default_host = HOST
        self.calls: list[tuple[str, str]] = []
        self.pull: dict = {}
        self.pr_file = "src/a.py"
        self.check = "success"
        self.open_prs: list[dict] = [{"number": 7}]
        self.raw: dict[str, str] = {}
        self.heads: list[str] = []
        self.fail: BaseException | None = None

    def pr(self, host: str, slug: str) -> dict:
        head = self.heads.pop(0) if self.heads else HEAD
        return {
            "html_url": f"https://{host}/{slug}/pull/7",
            "number": 7,
            "title": "fix: sửa lỗi",
            "state": "open",
            "merged": False,
            "draft": False,
            "mergeable": True,
            "mergeable_state": "clean",
            "head": {"sha": head, "repo": {"full_name": slug}},
            "base": {"ref": "main", "sha": BASE, "repo": {"full_name": slug, "default_branch": "main"}},
            "author_association": "OWNER",
            "user": {"login": "me"},
            "labels": [],
            **self.pull,
        }

    def contents(self, slug: str, path: str) -> dict | None:
        text = self.files.get((slug, path))
        if text is None:
            return None
        raw = base64.b64encode(text.encode()).decode()
        return {"type": "file", "path": path, "encoding": "base64", "content": raw}

    def payload(self, host: str, slug: str, route: str) -> object:
        if route.startswith("contents/"):
            return self.contents(slug, unquote(route.removeprefix("contents/")))
        run = {"name": "test", "status": "completed", "conclusion": self.check}
        fixed = {
            "pulls/7/files": [{"filename": self.pr_file, "additions": 1, "deletions": 0}],
            "pulls/7/reviews": [],
            "issues/7/comments": [],
            "pulls": self.open_prs,
            "rules/branches/main": [],
            f"commits/{HEAD}/check-runs": {"check_runs": [run]},
            f"commits/{HEAD}/status": {"statuses": []},
            f"commits/{HEAD}": {"parents": []},
            f"compare/{BASE}...{HEAD}": {"merge_base_commit": {"sha": BASE}},
        }
        return self.pr(host, slug) if route == "pulls/7" else fixed.get(route)

    def __call__(self, argv: list[str], **kwargs: object) -> object:
        if argv[0] == "git" and "fetch" not in argv:
            return REAL_RUN(argv, **kwargs)
        if argv[:2] != ["gh", "api"] or "-X" in argv:
            raise AssertionError(f"lệnh không được phép trong test: {argv}")
        if self.fail:
            raise self.fail
        host = argv[argv.index("--hostname") + 1] if "--hostname" in argv else self.default_host
        url = urlsplit(argv[-1])
        _, owner, name, route = url.path.split("/", 3)
        self.calls.append((f"{owner}/{name}", route))
        if route in self.raw:
            return subprocess.CompletedProcess(argv, 0, self.raw[route], "")
        if parse_qs(url.query).get("page", ["1"])[0] != "1":
            return subprocess.CompletedProcess(argv, 0, "[]", "")
        value = self.payload(host, f"{owner}/{name}", route)
        if value is None:
            return subprocess.CompletedProcess(argv, 1, "", "gh: Not Found (HTTP 404)")
        return subprocess.CompletedProcess(argv, 0, json.dumps(value), "")


class CrossRepoCase(TmpRepoCase):
    def setUp(self) -> None:
        super().setUp()
        self.init_repo()
        self.git("remote", "add", "origin", f"https://{HOST}/{HOME}.git")
        self.tree(OPEN)
        keep = {k: v for k, v in os.environ.items() if not k.startswith(("GH_", "GITHUB_", "XT_"))}
        self.enterContext(mock.patch.dict(os.environ, {**keep, "CLAUDE_PROJECT_DIR": str(self.repo)}, clear=True))
        self.gh = Gh()
        self.enterContext(mock.patch.object(xt.subprocess, "run", side_effect=self.gh))

    def tree(self, text: str) -> None:
        (self.repo / "xt.yaml").write_text(text, encoding="utf-8")

    def law(self, text: str) -> None:
        self.gh.files[APP, "xt.yaml"] = text

    def check(self, repo: str = APP, pr: str = "7", *more: str) -> dict:
        rc, out, err = run_main("merge-check", "--json", "--pr", pr, "--repo", repo, *more)
        self.assertEqual(err, "")
        d = json.loads(out)
        self.assertEqual(rc == 0, d["verdict"] == "merge", d)
        self.assertEqual(os.environ["CLAUDE_PROJECT_DIR"], str(self.repo))
        return d

    def refused(self, d: dict, why: str) -> None:
        self.assertNotIn("hard", d)
        self.assertEqual((d["verdict"], d["cross_repo"]), ("lỗi", True))
        self.assertIn(why, "; ".join(d["reasons"]))


class AllowListTest(CrossRepoCase):
    def test_listed_repo_merges_with_pinned_command(self) -> None:
        d = self.check()
        self.assertEqual((d["verdict"], d["repo"], d["host"], d["pr"], d["head"]), ("merge", APP, HOST, 7, HEAD), d)
        self.assertEqual((d["next"], d["cross_repo"], d["hard"]), (CMD, True, []))
        self.assertNotIn("next_rest", d)
        self.assertEqual(self.check("ORG/App")["next"], CMD)

    def test_value_must_allow_in_tree_and_on_main(self) -> None:
        cases = {
            "": False,
            "merge_repos:\n": False,
            'merge_repos: ""\n': False,
            "merge_repos: other/app\n": False,
            "merge_repos: org\n": False,
            "merge_repos: '*'\n": False,
            "merge_repos: '*/*'\n": False,
            "merge_repos: org/a*\n": False,
            "merge_repos: org/*, bad value\n": False,  # một phần tử hỏng làm hỏng cả khoá
            "merge_repos: org/*,\n": False,
            "merge_repos: [org/*]\n": False,
            "merge_repos: org/*\nmerge_repos: org/*\n": False,
            "merge_repos: org/apps\n": False,
            "merge_repos: \u043erg/*\n": False,  # chữ о Kirin
            BOM + OPEN: False,
            BOM + "merge_repos: org/*\n": False,  # `_hard_key_lines` không thấy dòng này nên PR thêm nó không bị giữ
            BOM + "# ghi chú\n" + OPEN: False,
            "merge_repos: other/x, ORG/App\n": True,
            "merge_repos: org/*\n": True,
        }
        for text, ok in cases.items():
            for where in ("cây", "nhánh chính"):
                with self.subTest(text=text, where=where):
                    self.tree(text if where == "cây" else OPEN)
                    self.gh.files[HOME, "xt.yaml"] = OPEN if where == "cây" else text
                    d = self.check()
                    if ok:
                        self.assertEqual(d["verdict"], "merge", d)
                    else:
                        self.refused(d, "merge_repos")

    def test_loosened_tree_alone_is_not_enough_and_closed_tree_calls_nothing(self) -> None:
        self.gh.files[HOME, "xt.yaml"] = "merge_autonomy: L3\n"
        self.refused(self.check(), "nhánh chính")
        self.assertNotIn(APP, {repo for repo, _ in self.gh.calls})
        self.gh.calls.clear()
        self.tree("merge_autonomy: L3\n")
        self.refused(self.check(), "merge_repos")
        self.assertEqual(self.gh.calls, [])
        (self.repo / "xt.yaml").unlink()
        self.refused(self.check(), "merge_repos")

    def test_unreadable_session_policy_refuses(self) -> None:
        del self.gh.files[HOME, "xt.yaml"]
        self.refused(self.check(), "nhánh chính")
        self.git("remote", "remove", "origin")
        self.refused(self.check(), "origin")

    def test_session_repo_is_left_to_the_old_rule(self) -> None:
        for name in (HOME, "ME/Home"):
            d = self.check(name)
            self.assertIs(d["cross_repo"], False)
            self.assertNotEqual(d["verdict"], "merge")
        self.assertEqual(self.gh.calls, [])

    def test_bad_target_or_number_refuses_before_any_call(self) -> None:
        bad = (
            "org",
            "org/",
            "a/b/c",
            f"{HOST}/org/app",
            f"https://{HOST}/org/app",
            "org/..",
            "org/app ",
            "\u043erg/app",
        )
        for repo in (*bad, "org/\u212apps"):  # KELVIN SIGN hạ chữ thường thành k ASCII
            with self.subTest(repo=repo):
                self.refused(self.check(repo), "--repo")
        for number in ("0", "07", "#7", "x", "7\n", "\u0667"):
            with self.subTest(number=number):
                self.refused(self.check(pr=number), "--pr")
        self.refused(self.check(APP, "7", "--pr-json", "x.json"), "--pr-json")
        self.assertEqual(self.gh.calls, [])


class TargetLawTest(CrossRepoCase):
    def test_target_law_decides_not_the_session_law(self) -> None:
        cases = {
            LAW.replace("L3", "L1"): "human",
            LAW.replace("L3", "L2"): "human",  # đổi mã không kèm test: làn chuẩn
            LAW.replace("session", "human"): "human",
            LAW.replace("session", "steward"): "wait",
            LAW.replace("merge_actor: session\n", ""): "wait",
            LAW.replace("optional", "required"): "review",
            LAW + 'merge_risk_paths: "src/*"\n': "merge",
            LAW.replace(": auto", ": human") + 'merge_risk_paths: "src/*"\n': "human",
            "merge_actor: session\n": "human",
            LAW.replace("L3", "L4") + "# merge_review: required\n": "merge",
        }
        for text, verdict in cases.items():
            with self.subTest(law=text):
                self.law(text)
                d = self.check()
                self.assertEqual(d["verdict"], verdict, d)
                if verdict != "merge":
                    self.assertIn("--repo org/app", d["next"])
                    self.assertNotIn("{owner}", d["next"])

    def test_hidden_character_before_a_key_refuses(self) -> None:
        """Bộ đọc `xt.yaml` đã commit giữ BOM nên không thấy khoá ở dòng đầu: PR thêm dòng đó không bị giữ cho người."""
        rest = "merge_autonomy: L3\nmerge_actor: session\n"
        self.gh.pr_file = "src/login.py"
        for law, why in (
            (BOM + LAW.replace("L3", "L4"), "BOM"),
            (BOM + "merge_hard_exceptions: auto\n" + rest, "BOM"),
            (BOM + "merge_review: required\n" + rest, "BOM"),
            (BOM + "# ghi chú\n" + LAW, "BOM"),
            (LAW + BOM + "merge_review: required\n", "merge_review"),
            (LAW + "\u200bmerge_review: required\n", "merge_review"),
            (LAW + "\u00a0merge_review: required\n", "merge_review"),
            (LAW + "merge_review\u200b: required\n", "merge_review"),
            (LAW + "{merge_review: required}\n", "merge_review"),
        ):
            with self.subTest(law=law):
                self.law(law)
                self.refused(self.check(), why)

    def test_missing_unreadable_or_strange_law_refuses(self) -> None:
        cases = (
            (None, "xt.yaml"),
            ("", "xt.yaml"),
            (LAW.replace("L3", "L9"), "merge_autonomy"),
            (LAW.replace("session", "bot"), "merge_actor"),
            (LAW.replace(": auto", ": maybe"), "merge_hard_exceptions"),
            (LAW.replace("optional", "sometimes"), "merge_review"),
            (LAW + "merge_queue: lifo\n", "merge_queue"),
            (LAW + "merge_queue_stall_minutes: soon\n", "merge_queue_stall_minutes"),
            (LAW + "immediate_review: maybe\n", "immediate_review"),
            (LAW + "delivery_phase: ship\n", "delivery_phase"),
            (LAW + "pr_title_check: no\n", "pr_title_check"),
            (LAW + "merge_freeze: on\n", "merge_freeze"),  # khoá của bản khung mới hơn
            (LAW + "merge-freeze: on\n", "merge-freeze"),
            (LAW + "merge_actor: session\n", "merge_actor"),  # khoá lặp
            (LAW + " merge_review: required\n", "merge_review"),  # thụt đầu dòng: bộ đọc phẳng bỏ qua
            (LAW + '"merge_review": required\n', "merge_review"),
            (LAW + "merge_review : required\n", "merge_review"),
        )
        for text, why in cases:
            with self.subTest(law=text):
                self.gh.files.pop((APP, "xt.yaml"), None)
                if text is not None:
                    self.law(text)
                self.refused(self.check(), why)

    def test_empty_values_and_stall_minutes_are_accepted(self) -> None:
        self.law(LAW + 'pr_title_check: ""\nmerge_queue_stall_minutes: 30\nmerge_queue: off\n')
        self.assertEqual(self.check()["verdict"], "merge")

    def test_acceptance_paths_of_the_target_need_review(self) -> None:
        self.gh.pr_file = "accept/a.py"
        self.law(LAW + "acceptance_paths: accept\n")
        self.assertEqual(self.check()["verdict"], "review")
        self.law(LAW)
        self.assertEqual(self.check()["verdict"], "merge")
        self.gh.files[APP, LEDGER] = json.dumps({"locks": [{"paths": ["accept"], "files": {}, "spec": "é.md"}]})
        self.assertEqual(self.check()["verdict"], "review")
        self.gh.raw[f"contents/{LEDGER}"] = "{}"  # có mà không đọc được
        self.refused(self.check(), LEDGER)

    def test_hard_exception_and_target_key_change_stay_with_a_person(self) -> None:
        self.gh.pr_file = "src/login.py"
        self.law(LAW.replace(": auto", ": human"))
        d = self.check()
        self.assertTrue(d["hard"])
        self.gh.pr_file = "xt.yaml"  # đọc được cùng nội dung ở ba điểm → không chạm khoá
        self.law(LAW)
        self.assertEqual(self.check()["verdict"], "review")

    def test_queue_ci_draft_and_fork(self) -> None:
        self.gh.open_prs = [{"number": 3, "updated_at": "2999-01-01T00:00:00Z"}, {"number": 7}]
        d = self.check()
        self.assertEqual(d["verdict"], "wait", d)
        self.assertIn("#3", d["reasons"][0])
        self.gh.open_prs = [{"number": 7}]
        self.gh.check = "failure"
        self.assertEqual(self.check()["verdict"], "fix")
        self.gh.check = "success"
        self.gh.pull = {"draft": True}
        d = self.check()
        self.assertEqual(d["verdict"], "wait")
        self.assertNotIn("ready_do", d)  # lệnh đó trỏ vào repo của phiên
        self.gh.pull = {"head": {"sha": HEAD, "repo": {"full_name": "evil/app"}}}
        self.assertEqual(self.check()["verdict"], "human")
        self.gh.pull = {"mergeable": None}
        self.assertEqual(self.check()["verdict"], "wait")
        self.gh.pull = {"mergeable": False}
        self.assertEqual(self.check()["verdict"], "fix")


class TargetIdentityTest(CrossRepoCase):
    def test_default_host_of_gh_must_be_the_session_host(self) -> None:
        self.gh.default_host = "ghe.example"
        self.refused(self.check(), "host")

    def test_renamed_repo_or_wrong_number_refuses(self) -> None:
        for change in (
            {"html_url": f"https://{HOST}/org/new/pull/7"},
            {"number": 8},
            {"base": {"ref": "", "sha": BASE, "repo": {"full_name": APP}}},
            {"base": {"ref": "a b", "sha": BASE, "repo": {"full_name": APP}}},
            {"base": "main"},
        ):
            with self.subTest(change=change):
                self.gh.pull = change
                self.refused(self.check(), "PR")

    def test_head_moving_during_the_check_refuses(self) -> None:
        self.gh.heads = [OTHER]
        self.refused(self.check(), "đổi")

    def test_broken_json_timeout_and_missing_gh_refuse(self) -> None:
        for raw in ("{", "[]", "null", "[1]"):
            with self.subTest(raw=raw):
                self.gh.raw = {"pulls/7": raw}
                self.refused(self.check(), "")
        self.gh.raw = {}
        for exc in (subprocess.TimeoutExpired("gh", 1), FileNotFoundError("gh")):
            with self.subTest(exc=exc):
                self.gh.fail = exc
                self.refused(self.check(), "không đọc được")

    def test_invalid_branch_name_cannot_build_the_mirror(self) -> None:
        self.gh.pull = {"base": {"ref": "a..b", "sha": BASE, "repo": {"full_name": APP}}}
        self.refused(self.check(), "a..b")

    def test_project_dir_is_restored_when_it_was_unset(self) -> None:
        target = repos.RepoTarget(HOST, APP)
        with mock.patch.dict(os.environ):
            del os.environ["CLAUDE_PROJECT_DIR"]
            with repos.mirror(xt, target, "main"):
                self.assertTrue(xt.project_dir().name.startswith("xt-merge-repos-"))
            self.assertNotIn("CLAUDE_PROJECT_DIR", os.environ)


class TextOutputTest(CrossRepoCase):
    def test_text_output(self) -> None:
        rc, out, _ = run_main("merge-check", "--pr", "7", "--repo", APP)
        self.assertEqual(rc, 0)
        self.assertIn("MERGE · PR #7", out)
        self.assertIn(f"→ {CMD}", out)
        rc, out, _ = run_main("merge-check", "--pr", "7", "--repo", "other/x")
        self.assertEqual(rc, 2)
        self.assertIn("LỖI", out)


class NoNextStepTest(CrossRepoCase):
    def test_text_output_without_next_step(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            repos.show({**GOOD, "lane": "nhanh", "review_deferred": True, "next": ""}, ["ghi chú"], "hoãn")
        self.assertIn("hoãn — chưa có review sạch ở head", out.getvalue())
        self.assertNotIn("→", out.getvalue())


class GuardCase(CrossRepoCase):
    def setUp(self) -> None:
        super().setUp()
        self.seen: list[list[str]] = []
        self.enterContext(mock.patch.object(guard, "merge_check", side_effect=self.inproc))

    def inproc(self, selector: list[str], root: str) -> dict:
        """Như `guard.merge_check` thật (bỏ GH_REPO, GH_HOST) nhưng chạy trong tiến trình test. PR cùng số ở repo của phiên
        luôn đủ điều kiện, để ca bị chặn là vì repo khác chứ không vì PR đó."""
        self.seen.append(selector)
        if "--repo" not in selector:
            return {**GOOD, "repo": HOME, "cross_repo": None}
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": root}):
            os.environ.pop("GH_REPO", None)
            os.environ.pop("GH_HOST", None)
            _, out, _ = run_main("merge-check", "--json", "--pr", *selector)
        return json.loads(out)

    def decide(self, cmd: str) -> tuple[str, str]:
        out = guard.apply_policy(guard.bash_decision(cmd, str(self.repo), str(self.repo)))
        return str(out["decision"]), str(out["code"])


class GuardFormTest(GuardCase):
    def test_exact_form_is_allowed(self) -> None:
        self.assertEqual(self.decide(CMD), ("allow", "RULE_ALLOW"))
        self.assertEqual(self.decide(f"  {CMD}\n"), ("allow", "RULE_ALLOW"))
        self.assertEqual(self.decide(CMD.replace(APP, "Org/App")), ("allow", "RULE_ALLOW"))

    def test_every_other_form_stays_blocked(self) -> None:
        tail = f"--squash --match-head-commit {HEAD}"
        forms = (
            f"gh pr merge 7 -R {APP} {tail}",
            f"gh pr merge 7 -R{APP} {tail}",
            f"gh pr merge 7 --repo={APP} {tail}",
            f"gh pr merge 7 --repo {HOST}/{APP} {tail}",
            f"gh pr merge 7 --repo https://{HOST}/{APP} {tail}",
            f"gh pr merge 7 --repo ghe.example/{APP} {tail}",
            f"gh pr merge 7 --repo {APP} --repo {APP} {tail}",
            f"gh pr merge 7 --repo {APP} --repo {HOME} {tail}",
            f"gh pr merge 7 --repo {HOME} --repo {APP} {tail}",
            f"gh pr merge 7 --repo {APP} --squash",
            f"gh pr merge 7 --repo {APP} --match-head-commit {HEAD}",
            f"gh pr merge 7 --repo {APP} --merge --match-head-commit {HEAD}",
            f"gh pr merge 7 --repo {APP} --rebase --match-head-commit {HEAD}",
            f"gh pr merge 7 --repo {APP} --squash --match-head-commit={HEAD}",
            f"gh pr merge 7 --repo {APP} --squash --match-head-commit {HEAD[:7]}",
            f"gh pr merge 7 --repo {APP} --squash --match-head-commit {HEAD.upper()}",
            f"gh pr merge 7 8 --repo {APP} {tail}",
            f"gh pr merge --repo {APP} {tail}",
            f"gh pr merge topic --repo {APP} {tail}",
            f"gh pr merge https://{HOST}/{APP}/pull/7 {tail}",
            f"gh pr merge https://{HOST}/{APP}/pull/7 --repo {APP} {tail}",
            f"gh pr merge --repo {APP} 7 {tail}",
            f"gh pr --repo {APP} merge 7 {tail}",
            f"gh --repo {APP} pr merge 7 {tail}",
            f"{CMD} --admin",
            f"{CMD} --auto",
            f"{CMD} --delete-branch",
            f"{CMD} -d",
            f"{CMD} --body x",
            f"{CMD} --subject x",
            f"{CMD} && true",
            f"true && {CMD}",
            f"{CMD}; {CMD}",
            f"{CMD} | cat",
            f"{CMD} >/dev/null",
            f"{CMD} &",
            f"{CMD} # x",
            f"({CMD})",
            f"bash -c '{CMD}'",
            f"eval {CMD}",
            f"command {CMD}",
            f"env {CMD}",
            f"sudo {CMD}",
            f"/usr/bin/{CMD}",
            f"GH_HOST={HOST} {CMD}",
            f"GH_REPO={HOME} {CMD}",
            f"export GH_HOST=ghe.example; {CMD}",
            CMD.replace(APP, f"'{APP}'"),
            CMD.replace(APP, "org/$X"),
            CMD.replace(APP, "org/{app,x}"),
            CMD.replace("7", "$N"),
            CMD.replace("org", "\u043erg"),
            CMD.replace(" --squash", " \\\n--squash"),
            CMD.replace("gh pr", "gh  pr"),
            f"gh api -X PUT repos/{APP}/pulls/7/merge -f sha={HEAD} -f merge_method=squash",
            f"gh api -X PUT --hostname {HOST} repos/{APP}/pulls/7/merge -f merge_method=squash -f sha={HEAD}",
        )
        for cmd in forms:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)[0], "deny")

    def test_strict_policy_allows_only_the_exact_form(self) -> None:
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": "strict"}):
            self.assertEqual(guard.bash_decision(CMD, str(self.repo), str(self.repo))["decision"], "allow")
            self.assertNotEqual(
                guard.bash_decision(f"{CMD}; true", str(self.repo), str(self.repo))["decision"], "allow"
            )

    def test_mcp_merge_of_another_repo_stays_blocked(self) -> None:
        args = {"owner": "org", "repo": "app", "pullNumber": 7, "expectedHeadSha": HEAD}
        action, why = guard.mcp_decision("mcp__github__merge_pull_request", args, str(self.repo))
        self.assertEqual(guard.apply_policy({"decision": action, "reason": why})["decision"], "deny")


class GuardVerdictTest(GuardCase):
    def test_policy_of_both_repos_reaches_the_decision(self) -> None:
        self.law(LAW.replace("session", "steward"))
        self.assertEqual(self.decide(CMD), ("deny", "MERGE_INELIGIBLE"))
        self.law(LAW.replace("optional", "required"))
        self.assertEqual(self.decide(CMD), ("deny", "REVIEW_MISSING"))
        self.gh.pr_file = "src/login.py"
        self.law(LAW.replace(": auto", ": human"))
        self.assertEqual(self.decide(CMD), ("deny", "HARD_EXCEPTION"))
        self.gh.pr_file = "src/a.py"
        self.law("")
        self.assertEqual(self.decide(CMD), ("deny", "UNVERIFIED"))
        self.law(LAW)
        self.gh.files[HOME, "xt.yaml"] = "merge_autonomy: L3\n"  # chỉ cây ở máy bị nới
        self.assertEqual(self.decide(CMD), ("deny", "UNVERIFIED"))
        self.gh.files[HOME, "xt.yaml"] = OPEN
        self.assertEqual(self.decide(CMD.replace(APP, "other/app")), ("deny", "UNVERIFIED"))

    def test_head_moved_since_the_command_was_written(self) -> None:
        self.assertEqual(self.decide(CMD.replace(HEAD, OTHER)), ("deny", "MERGE_HEAD_MISMATCH"))

    def test_ambient_gh_variables(self) -> None:
        for env, want in (
            ({"GH_HOST": "ghe.example"}, "deny"),
            ({"GH_HOST": "GITHUB.com"}, "allow"),
            ({"GH_HOST": f"www.{HOST}"}, "deny"),
            ({"GH_REPO": HOME}, "allow"),  # gh cho `--repo` thắng GH_REPO
            ({"GH_REPO": "evil/app"}, "allow"),
        ):
            with self.subTest(env=env), mock.patch.dict(os.environ, env):
                self.assertEqual(self.decide(CMD)[0], want)

    def test_result_must_match_the_command(self) -> None:
        good = GOOD
        changes = ({"repo": HOME}, {"repo": ""}, {"host": ""}, {"host": None}, {"pr": 8}, {"pr": "7"}, {"head": OTHER})
        changes += ({"head": ""}, {"verdict": "wait"}, {"hard": ["x"]}, {"eligible": False})
        with mock.patch.object(guard, "merge_check", return_value=good):
            self.assertEqual(self.decide(CMD)[0], "allow")
        for change in changes:
            with self.subTest(change=change), mock.patch.object(guard, "merge_check", return_value={**good, **change}):
                self.assertEqual(self.decide(CMD)[0], "deny")
        without_hard = {k: v for k, v in good.items() if k != "hard"}
        for value in (without_hard, {**good, "cross_repo": 1}, {}):
            with self.subTest(value=value), mock.patch.object(guard, "merge_check", return_value=value):
                self.assertEqual(self.decide(CMD)[0], "deny")

    def test_session_repo_named_with_repo_flag_uses_the_old_rule(self) -> None:
        cmd = CMD.replace(APP, HOME)
        with mock.patch.object(guard, "merge_check", return_value={"cross_repo": False, "verdict": "lỗi"}) as check:
            self.assertEqual(self.decide(cmd), ("deny", "UNVERIFIED"))
        self.assertEqual([c.args[0] for c in check.call_args_list], [["7", "--repo", HOME], ["7"]])

    def test_forms_other_than_the_exact_one_never_ask_about_another_repo(self) -> None:
        self.decide(f"gh pr merge 7 --squash --match-head-commit {HEAD}")
        self.decide(f"{CMD} && true")
        self.assertNotIn("--repo", [word for call in self.seen for word in call])


class GuardWaitTest(CrossRepoCase):
    """`merge-check --repo` đọc hàng chục đường REST, lâu hơn hạn 15 giây của bộ quét. Đồng hồ giả, không chờ thật."""

    def setUp(self) -> None:
        super().setUp()
        self.clock, self.took, self.output = 0.0, 40.0, json.dumps(GOOD)
        self.waits: list[tuple[bool, float]] = []
        fake = mock.Mock(wraps=time, monotonic=lambda: self.clock)
        self.enterContext(mock.patch.object(guard, "time", fake))
        self.enterContext(mock.patch.object(subprocess, "run", side_effect=self.run_tool))

    def run_tool(self, argv: list[str], **kwargs: object) -> object:
        if "merge-check" not in argv:
            return REAL_RUN(argv, **kwargs)
        limit = float(str(kwargs["timeout"]))
        self.waits.append(("--repo" in argv, limit))
        self.clock += min(self.took, limit)
        if self.took > limit:
            raise subprocess.TimeoutExpired(argv, limit)
        return subprocess.CompletedProcess(argv, 0, self.output, "")

    def decide(self, cmd: str = CMD) -> tuple[str, str, str]:
        out = guard.apply_policy(guard.bash_decision(cmd, str(self.repo), str(self.repo)))
        return str(out["decision"]), str(out["code"]), str(out["reason"])

    def test_slow_check_is_waited_for(self) -> None:
        self.assertLess(guard.DECISION_SECONDS, self.took)
        self.assertEqual(self.decide()[:2], ("allow", "RULE_ALLOW"))
        self.assertEqual(self.waits, [(True, float(guard.MERGE_CHECK_TIMEOUT))])
        self.assertEqual(guard.DEADLINE.get(), float("inf"))

    def test_too_slow_check_says_so(self) -> None:
        self.took = 1000.0
        for limit in (guard.MERGE_CHECK_TIMEOUT, 12.5):  # adapter của host khác hạ hằng này theo hạn hook của host
            with self.subTest(limit=limit), mock.patch.object(guard, "MERGE_CHECK_TIMEOUT", limit):
                self.waits.clear()
                decision, code, why = self.decide()
                self.assertEqual((decision, code), ("deny", "UNVERIFIED"))
                self.assertIn(f"merge-check quá {limit:g} giây", why)
                self.assertEqual(self.waits, [(True, float(limit))])

    def test_broken_check_is_not_asked_twice(self) -> None:
        """Tiến trình thoát mà không in kết quả: chặn ngay, không chờ thêm lượt cho repo của phiên (quá hạn hook ở host khác)."""
        self.output = ""
        self.assertEqual(self.decide()[:2], ("deny", "UNVERIFIED"))
        self.assertEqual(self.waits, [(True, float(guard.MERGE_CHECK_TIMEOUT))])

    def test_powershell_tool_keeps_the_short_limit(self) -> None:
        """Chỉ Bash được chờ (ADR-0196): ba cách đọc lệnh PowerShell chung một hạn, quá hạn thì chặn."""
        cases = ((5.0, "PowerShell", "allow", "RULE_ALLOW"), (40.0, "PowerShell", "deny", "BUDGET"))
        for took, tool, decision, code in (*cases, (40.0, "Bash", "allow", "RULE_ALLOW")):
            with self.subTest(took=took, tool=tool):
                self.took = took
                payload = {"tool_name": tool, "tool_input": {"command": CMD}, "cwd": str(self.repo)}
                out = guard.apply_policy(guard._rule_decision("bash", payload, str(self.repo)))
                self.assertEqual((out["decision"], out["code"]), (decision, code))

    def test_every_other_command_keeps_the_short_limit(self) -> None:
        for cmd in (f"gh pr merge 7 --squash --match-head-commit {HEAD}", f"{CMD}; true", CMD.replace("--repo", "-R")):
            with self.subTest(cmd=cmd):
                self.waits.clear()
                self.assertEqual(self.decide(cmd)[0], "deny")
                self.assertTrue(self.waits)
                self.assertTrue(all(not cross and wait <= guard.DECISION_SECONDS for cross, wait in self.waits))


class RealProcessTest(CrossRepoCase):
    def test_guard_runs_the_installed_tool(self) -> None:
        """Đường thật: guard sinh tiến trình `xt.py merge-check --repo`, tiến trình đó gọi `gh` giả trên PATH."""
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "gh"
        fake.write_text(
            f"#!{sys.executable}\nimport sys\nsys.path[:0] = {[str(ROOT / 'tests'), str(ROOT / 'scripts')]!r}\n"
            "import test_merge_repos as t\nr = t.Gh()(['gh', *sys.argv[1:]])\n"
            "sys.stdout.write(r.stdout)\nsys.stderr.write(r.stderr)\nsys.exit(r.returncode)\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        path = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
        with (
            mock.patch.object(xt.subprocess, "run", REAL_RUN),
            mock.patch.dict(os.environ, {"PATH": path, "GH_REPO": "x/y"}),
        ):
            d = guard.merge_check(["7", "--repo", APP], str(self.repo))
        self.assertEqual((d["verdict"], d.get("repo")), ("merge", APP), d)


class HardKeyTest(CrossRepoCase):
    def test_changing_the_key_needs_a_person(self) -> None:
        self.assertIn(repos.KEY, xt.HARD_GATED_KEYS)
        self.assertIn(repos.KEY, xt.HARD_KEY_REASON)


if __name__ == "__main__":
    main()
