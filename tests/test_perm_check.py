"""T-5752 (SPEC-perm-check, ADR-0171): `xt_perm` — PC-01…PC-05, PC-08 chỉ đọc; `gh` luôn là giả, không gọi mạng.

Dữ liệu giả lấy dạng từ lệnh thật chỉ đọc chạy 2026-12-18 (gh 2.95.0): `gh auth status --active --json hosts` chưa đăng
nhập thoát 0 với `{"hosts":{}}`; `rules/branches/main` trả list rule có `integration_id`; `gh secret list` thiếu quyền
thoát 1 với `HTTP 403`; bảo vệ nhánh kiểu cũ vắng → `HTTP 404`; `actions/organization-secrets` ở repo của tài khoản cá
nhân → `HTTP 422`.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt_perm
from xt_perm import FAIL, OK, UNK, WARN, Ctx, Run

SLUG = "o/r"
VIEW = ("repo", "view", "--json", "nameWithOwner,defaultBranchRef")
AUTH = ("auth", "status", "--active", "--json", "hosts")
PERMS = ("api", f"repos/{SLUG}", "--jq", ".permissions")
SECRETS = ("secret", "list", "--repo", SLUG, "--json", "name")
ORG = ("api", f"repos/{SLUG}/actions/organization-secrets")
RULES = ("api", f"repos/{SLUG}/rules/branches/main?per_page=100")
CLASSIC = ("api", f"repos/{SLUG}/branches/main/protection/required_status_checks")
CI_CHECKS = ("quality", "protection-guard", "gitleaks", "dep-audit", "pack-npm-audit")


def ok(data: Any) -> Run:
    return Run(0, json.dumps(data), "")


def err(code: int, http: str) -> Run:
    return Run(1, "", f"gh: lỗi (HTTP {http})\n") if http else Run(code, "", "")


def account(scopes: str = "gist, read:org, repo, workflow", state: str = "success") -> dict[str, Any]:
    return {"active": True, "login": "bot", "state": state, "scopes": scopes, "tokenSource": "/không/in"}


def rule(names: Sequence[str], strict: bool = True) -> dict[str, Any]:
    checks = [{"context": n, "integration_id": 15368} for n in names]
    return {
        "type": "required_status_checks",
        "parameters": {"strict_required_status_checks_policy": strict, "required_status_checks": checks},
    }


GOOD: dict[tuple[str, ...], Run] = {
    VIEW: ok({"defaultBranchRef": {"name": "main"}, "nameWithOwner": SLUG}),
    AUTH: ok({"hosts": {"github.com": [{"active": False, "login": "khác"}, account()]}}),
    PERMS: ok({"admin": False, "push": True, "pull": True}),
    SECRETS: ok([{"name": "XT_STEWARD_TOKEN"}]),
    RULES: ok([{"type": "deletion"}, rule(CI_CHECKS)]),
}
READ_ONLY = {VIEW, AUTH, PERMS, SECRETS, ORG, RULES, CLASSIC}


class FakeGh:
    """Runner giả: trả theo bảng, lệnh lạ → 127 (như thiếu `gh`); ghi lại mọi lần gọi."""

    def __init__(self, table: dict[tuple[str, ...], Run] | None = None) -> None:
        self.table = dict(GOOD if table is None else table)
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, argv: Sequence[str]) -> Run:
        assert argv[0] == "gh", argv
        key = tuple(argv[1:])
        self.calls.append(key)
        return self.table.get(key, Run(127, "", "không thấy chương trình `gh`"))


def fake(**over: Run) -> FakeGh:
    names = {"view": VIEW, "auth": AUTH, "perms": PERMS, "secrets": SECRETS, "org": ORG, "rules": RULES}
    names["classic"] = CLASSIC
    gh = FakeGh()
    for name, run in over.items():
        gh.table[names[name]] = run
    return gh


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp(prefix="xt-perm-"))
        self.addCleanup(shutil.rmtree, self.base, True)
        (self.base / ".claude").mkdir()
        shutil.copy(ROOT / ".claude/settings.json", self.base / ".claude/settings.json")
        (self.base / ".github/rulesets").mkdir(parents=True)
        shutil.copy(ROOT / ".github/rulesets/main.json", self.base / ".github/rulesets/main.json")

    def ctx(self, gh: FakeGh | None = None, **kw: Any) -> Ctx:
        kw.setdefault("level", 4)
        kw.setdefault("tmp", self.base)
        return Ctx(base=self.base, run=gh or fake(), **kw)

    def settings(self, obj: Any, rel: str = ".claude/settings.json") -> None:
        (self.base / rel).write_text(json.dumps(obj), encoding="utf-8")

    def framework_settings(self) -> dict[str, Any]:
        data: dict[str, Any] = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
        return data


class RunCmdTest(unittest.TestCase):
    def test_runs_without_shell_and_disables_prompts(self) -> None:
        r = xt_perm.run_cmd([sys.executable, "-c", "import os; print(os.environ['GH_PROMPT_DISABLED'])"])
        self.assertEqual((r.code, r.out.strip()), (0, "1"))  # stderr có thể có cảnh báo của coverage tiến trình con

    def test_missing_program_is_127(self) -> None:
        r = xt_perm.run_cmd(["xt-perm-không-có-lệnh-này"])
        self.assertEqual(r.code, 127)
        self.assertIn("không thấy", r.err)

    def test_timeout_is_124_and_oserror_is_126(self) -> None:
        with unittest.mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("gh", 30)):
            self.assertEqual(xt_perm.run_cmd(["gh"]).code, 124)
        with unittest.mock.patch.object(subprocess, "run", side_effect=PermissionError("x")):
            r = xt_perm.run_cmd(["gh"])
        self.assertEqual((r.code, r.err), (126, "`gh` không chạy được (PermissionError)"))


class HelperTest(Base):
    def test_first_line_and_gh_json(self) -> None:
        self.assertEqual(xt_perm.first_line("\n  \n"), "")
        self.assertEqual(xt_perm.first_line("\n a \nb"), "a")
        gh = FakeGh({("x",): Run(1, "", ""), ("y",): Run(0, "{", ""), ("z",): Run(2, "", "gh: hỏng\nthêm")})
        ctx = self.ctx(gh)
        self.assertEqual(xt_perm.gh_json(ctx, ["x"]), (None, "`gh x` thoát 1"))
        self.assertEqual(xt_perm.gh_json(ctx, ["y"]), (None, "`gh y` trả dữ liệu không phải JSON"))
        self.assertEqual(xt_perm.gh_json(ctx, ["z"]), (None, "gh: hỏng"))

    def test_repo_is_read_once(self) -> None:
        gh = fake()
        ctx = self.ctx(gh)
        self.assertEqual(xt_perm.repo(ctx), (SLUG, "main", ""))
        self.assertEqual(xt_perm.repo(ctx), (SLUG, "main", ""))
        self.assertEqual(gh.calls.count(VIEW), 1)

    def test_repo_bad_shapes(self) -> None:
        for run, want in (
            (ok({"nameWithOwner": "khongcogach", "defaultBranchRef": {"name": "main"}}), "thiếu nameWithOwner"),
            (ok({"nameWithOwner": SLUG, "defaultBranchRef": None}), "thiếu nameWithOwner"),
            (ok({"nameWithOwner": SLUG, "defaultBranchRef": {"name": ""}}), "thiếu nameWithOwner"),
            (ok([]), "thiếu nameWithOwner"),
            (err(1, "404"), "HTTP 404"),
        ):
            with self.subTest(run=run):
                self.assertIn(want, xt_perm.repo(self.ctx(fake(view=run)))[2])

    def test_merge_and_as_dict(self) -> None:
        r = xt_perm.merge("PC-X", "H", [(OK, "a", ""), (OK, "b", "")])
        self.assertEqual(r.as_dict(), {"id": "PC-X", "level": OK, "who": "H", "reason": "a; b", "fix": ""})
        r = xt_perm.merge("PC-X", "H", [(OK, "a", ""), (WARN, "w", "f"), (UNK, "u", "f"), (OK, "c", "")])
        self.assertEqual((r.level, r.reason, r.fix), (UNK, "w; u", "f"))
        self.assertEqual(xt_perm.merge("PC-X", "H", [(UNK, "u", ""), (FAIL, "x", "g")]).level, FAIL)


class Pc01Test(Base):
    def test_modes(self) -> None:
        for payload, level in (
            ({}, UNK),
            ({"permission_mode": ""}, UNK),
            ({"permission_mode": 3}, UNK),
            ({"permission_mode": "auto"}, OK),
            ({"permission_mode": "plan"}, OK),
            ({"permission_mode": "bypassPermissions"}, OK),
            ({"permission_mode": "default"}, WARN),
            ({"permission_mode": "acceptEdits"}, WARN),
        ):
            with self.subTest(payload=payload):
                r = xt_perm.pc01(self.ctx(payload=payload))
                self.assertEqual((r.level, r.who), (level, "H"))
                self.assertEqual(bool(r.fix), level != OK)


class Pc02Test(Base):
    def test_framework_settings_pass(self) -> None:
        r = xt_perm.pc02(self.ctx())
        self.assertEqual((r.level, r.who), (OK, "A"), r.reason)

    def test_s901_default_mode_auto(self) -> None:
        obj = self.framework_settings()
        obj["permissions"]["defaultMode"] = "auto"
        self.settings(obj)
        r = xt_perm.pc02(self.ctx())
        self.assertEqual((r.level, r.who), (FAIL, "A"))
        self.assertIn(".claude/settings.json: permissions.defaultMode: auto", r.reason)
        self.assertNotIn("autoMode.allow", r.fix)

    def test_mode_keys_in_local_file(self) -> None:
        for local, want in (
            ({"permissions": {"defaultMode": "acceptEdits"}}, "settings.local.json: permissions.defaultMode"),
            ({"autoMode": {}}, "settings.local.json: autoMode"),
            ({"disableAutoMode": "disable"}, "disableAutoMode: disable"),
            ({"permissions": {"disableAutoMode": "disable"}}, "disableAutoMode: disable"),
            ({"permissions": []}, None),
        ):
            with self.subTest(local=local):
                self.settings(local, ".claude/settings.local.json")
                r = xt_perm.pc02(self.ctx())
                self.assertEqual(r.level, OK if want is None else FAIL)
                if want:
                    self.assertIn(want, r.reason)

    def test_each_gap(self) -> None:
        def drop_bash(o: dict[str, Any]) -> None:
            o["permissions"]["allow"].remove("Bash")

        def drop_deny(o: dict[str, Any]) -> None:
            o["permissions"]["deny"] = [d for d in o["permissions"]["deny"] if "sudo" not in d] + [7]

        def add_ask(o: dict[str, Any]) -> None:
            o["permissions"]["ask"] = ["Bash(git push *)"]

        def no_hooks(o: dict[str, Any]) -> None:
            o["hooks"] = []

        for edit, want in (
            (drop_bash, "allow thiếu `Bash`"),
            (drop_deny, "deny thiếu Bash(sudo *)"),
            (add_ask, "ask không rỗng (1 mục)"),
            (no_hooks, "không có hook PreToolUse"),
        ):
            with self.subTest(edit=edit.__name__):
                obj = self.framework_settings()
                edit(obj)
                self.settings(obj)
                r = xt_perm.pc02(self.ctx())
                self.assertEqual(r.level, FAIL)
                self.assertIn(want, r.reason)

    def test_guard_hook_shapes(self) -> None:
        guard = {"type": "command", "command": "bash .claude/hooks/pre-bash-guard.sh"}
        for entries, hooked in (
            ([{"matcher": "Bash", "hooks": [guard]}], True),
            ([{"hooks": [guard]}], True),
            ([{"matcher": "*", "hooks": [guard]}], True),
            ([{"matcher": "Edit|Bash", "hooks": [guard]}], True),
            ([{"matcher": "BashX", "hooks": [guard]}], False),
            ([{"matcher": "Edit", "hooks": [guard]}], False),
            ([{"matcher": "Bash", "hooks": "x"}], False),
            ([{"matcher": "Bash", "hooks": ["x", {"command": 1}, {"command": "lint.sh"}]}], False),
            (["x"], False),
            ({"Bash": guard}, False),
        ):
            with self.subTest(entries=entries):
                self.assertEqual(xt_perm.guard_hooked({"hooks": {"PreToolUse": entries}}), hooked)
        self.assertFalse(xt_perm.guard_hooked({"hooks": "x"}))

    def test_missing_and_unreadable(self) -> None:
        (self.base / ".claude/settings.json").unlink()
        r = xt_perm.pc02(self.ctx())
        self.assertEqual((r.level, r.reason), (FAIL, "thiếu .claude/settings.json"))
        for raw, kind in ((b"{", "JSONDecodeError"), (b"\xff", "UnicodeDecodeError"), (b"[]", "không phải object")):
            with self.subTest(raw=raw):
                (self.base / ".claude/settings.local.json").write_bytes(raw)
                r = xt_perm.pc02(self.ctx())
                self.assertEqual(r.level, UNK)
                self.assertIn(kind, r.reason)

    def test_os_error_is_unk(self) -> None:
        with unittest.mock.patch.object(Path, "read_text", side_effect=PermissionError("x")):
            r = xt_perm.pc02(self.ctx())
        self.assertEqual(r.level, UNK)
        self.assertIn("PermissionError", r.reason)


class Pc03Test(Base):
    def test_all_good(self) -> None:
        r = xt_perm.pc03(self.ctx())
        self.assertEqual((r.level, r.who), (OK, "H"), r.reason)
        self.assertIn("`bot`", r.reason)
        self.assertNotIn("/không/in", r.reason)

    def test_s902_not_logged_in_others_still_run(self) -> None:
        gh = fake(auth=ok({"hosts": {}}))
        results = {r.id: r for r in xt_perm.run_all(self.ctx(gh, payload={"permission_mode": "auto"}))}
        self.assertEqual((results["PC-03"].level, results["PC-03"].fix), (FAIL, "gh auth login"))
        self.assertEqual(results["PC-05"].level, OK)
        self.assertEqual(len(results), 6)

    def test_s903_missing_workflow_scope(self) -> None:
        r = xt_perm.pc03(self.ctx(fake(auth=ok({"hosts": {"github.com": [account("repo, gist")]}}))))
        self.assertEqual((r.level, r.fix), (FAIL, "gh auth refresh -s repo,workflow"))
        self.assertIn("workflow", r.reason)

    def test_auth_variants(self) -> None:
        bad_state = ok({"hosts": {"github.com": [account(state="error")]}})
        for run, level, want in (
            (Run(127, "", "không thấy chương trình `gh`"), UNK, "không thấy"),
            (Run(1, "", "unknown flag: --json"), UNK, "unknown flag"),
            (ok([]), UNK, "dạng lạ"),
            (ok({"hosts": {"github.com": "x", "ghe": [1, {"active": False}]}}), FAIL, "chưa đăng nhập"),
            (bad_state, FAIL, "lỗi"),
            (ok({"hosts": {"github.com": [account(scopes="")]}}), UNK, "không báo scope"),
            (ok({"hosts": {"github.com": [{"active": True, "state": "success"}]}}), UNK, "scope"),
        ):
            with self.subTest(run=run):
                r = xt_perm.pc03(self.ctx(fake(auth=run)))
                self.assertEqual(r.level, level)
                self.assertIn(want, r.reason)

    def test_push_variants(self) -> None:
        for over, level, want in (
            ({"perms": ok({"push": False})}, FAIL, "không có push"),
            ({"perms": ok(None)}, UNK, "dạng lạ"),
            ({"perms": err(1, "403")}, UNK, "HTTP 403"),
            ({"view": err(1, "")}, UNK, "không xác định được repo"),
        ):
            with self.subTest(over=over):
                r = xt_perm.pc03(self.ctx(fake(**over)))
                self.assertEqual(r.level, level)
                self.assertIn(want, r.reason)
        r = xt_perm.pc03(self.ctx(fake(perms=ok({"push": False}))))
        self.assertIn("Collaborators", r.fix)


class Pc04Test(Base):
    def test_actor_without_secret_need(self) -> None:
        gh = fake()
        for actor, level in (("session", OK), ("human", OK), ("lạ", UNK)):
            with self.subTest(actor=actor):
                self.assertEqual(xt_perm.pc04(self.ctx(gh, merge_actor=actor)).level, level)
        self.assertEqual(gh.calls, [])

    def test_steward_secret_present(self) -> None:
        r = xt_perm.pc04(self.ctx())
        self.assertEqual((r.level, r.who), (OK, "H"))

    def test_s904_missing_secret_fails_unreadable_is_unk(self) -> None:
        for over, level in (
            ({"secrets": ok([]), "org": err(1, "422")}, FAIL),
            ({"secrets": ok([{"name": "KHAC"}, "x"]), "org": err(1, "404")}, FAIL),
            ({"secrets": err(1, "403")}, UNK),
            ({"secrets": ok({"name": "x"})}, UNK),
            ({"view": err(1, "")}, UNK),
            ({"secrets": ok([]), "org": err(1, "403")}, UNK),
            ({"secrets": ok([]), "org": ok({"secrets": [{"name": "XT_STEWARD_TOKEN"}]})}, OK),
            ({"secrets": ok([]), "org": ok({"secrets": []})}, FAIL),
        ):
            with self.subTest(over=over):
                r = xt_perm.pc04(self.ctx(fake(**over)))
                self.assertEqual(r.level, level, r.reason)
                if level == FAIL:
                    self.assertEqual(r.fix, f"gh secret set XT_STEWARD_TOKEN --repo {SLUG}")
                if level == UNK:
                    self.assertTrue(r.fix)


class Pc05Test(Base):
    def test_live_matches_declared(self) -> None:
        r = xt_perm.pc05(self.ctx())
        self.assertEqual((r.level, r.reason), (OK, "nhánh main: 5 check bắt buộc, strict"))

    def test_gaps(self) -> None:
        for over, level, want in (
            ({"rules": ok([rule(CI_CHECKS[:-1])])}, 4, "thiếu check bắt buộc pack-npm-audit"),
            ({"rules": ok([rule(CI_CHECKS, strict=False)])}, 3, "L3 cần strict"),
            ({"rules": ok([]), "classic": err(1, "404")}, 4, "không có check bắt buộc"),
        ):
            with self.subTest(over=over):
                r = xt_perm.pc05(self.ctx(fake(**over), level=level))
                self.assertEqual(r.level, FAIL)
                self.assertIn(want, r.reason)
                self.assertIn("gh api --method PUT", r.fix)

    def test_non_strict_ok_below_l3_and_classic(self) -> None:
        r = xt_perm.pc05(self.ctx(fake(rules=ok([rule(CI_CHECKS, strict=False)])), level=2))
        self.assertEqual((r.level, r.reason), (OK, "nhánh main: 5 check bắt buộc"))
        classic = ok({"strict": True, "contexts": [*CI_CHECKS, 3]})
        r = xt_perm.pc05(self.ctx(fake(rules=ok([]), classic=classic)))
        self.assertEqual(r.level, OK, r.reason)

    def test_unknown(self) -> None:
        for over, want in (
            ({"view": err(1, "")}, "không xác định được repo"),
            ({"rules": err(1, "403")}, "HTTP 403"),
            ({"rules": ok([]), "classic": err(1, "403")}, "bảo vệ nhánh"),
            ({"rules": ok({"x": 1})}, "dạng lạ"),
        ):
            with self.subTest(over=over):
                r = xt_perm.pc05(self.ctx(fake(**over)))
                self.assertEqual(r.level, UNK)
                self.assertIn(want, r.reason)
                self.assertIn("rulesets", r.fix)

    def test_declared_file(self) -> None:
        path = self.base / ".github/rulesets/main.json"
        path.write_text(json.dumps({"rules": [rule(["quality"])]}), encoding="utf-8")
        self.assertEqual(xt_perm.pc05(self.ctx()).level, OK)
        path.unlink()
        self.assertEqual(xt_perm.pc05(self.ctx()).level, OK)
        for raw, want in (("{", "không đọc được"), ('{"rules": 1}', "`rules` dạng lạ")):
            with self.subTest(raw=raw):
                path.write_text(raw, encoding="utf-8")
                r = xt_perm.pc05(self.ctx())
                self.assertEqual(r.level, UNK)
                self.assertIn(want, r.reason)

    def test_parse_rules_shapes(self) -> None:
        self.assertIsNone(xt_perm.parse_rules({}))
        self.assertIsNone(xt_perm.parse_rules(["x"]))
        self.assertIsNone(xt_perm.parse_rules([{"type": "required_status_checks", "parameters": 1}]))
        bad = {"type": "required_status_checks", "parameters": {"required_status_checks": "x"}}
        self.assertIsNone(xt_perm.parse_rules([bad]))
        weird = {"type": "required_status_checks", "parameters": {"required_status_checks": ["x", {"context": 1}]}}
        self.assertEqual(xt_perm.parse_rules([weird, {"type": "deletion"}]), (set(), False))


class Pc08Test(Base):
    def usage(self, total: int, free: int) -> Any:
        return unittest.mock.patch.object(
            shutil, "disk_usage", return_value=types.SimpleNamespace(total=total, free=free)
        )

    def test_good(self) -> None:
        with self.usage(100, 50):
            r = xt_perm.pc08(self.ctx(python=(3, 13)))
        self.assertEqual((r.level, r.who), (OK, "A+H"))

    def test_tmp(self) -> None:
        for total, free, level in ((100, 9, FAIL), (0, 0, FAIL), (100, 10, OK)):
            with self.subTest(total=total, free=free), self.usage(total, free):
                r = xt_perm.pc08(self.ctx())
                self.assertEqual(r.level, level)
        with self.usage(100, 5):
            self.assertEqual(xt_perm.pc08(self.ctx()).fix, "python3 scripts/xt.py tmp-clean")
        r = xt_perm.pc08(self.ctx(tmp=self.base / "không-có"))
        self.assertEqual(r.level, UNK)
        self.assertIn("FileNotFoundError", r.reason)

    def test_python_and_sandbox(self) -> None:
        r = xt_perm.pc08(self.ctx(python=(3, 12)))
        self.assertEqual((r.level, r.reason), (WARN, "CPython 3.12 < 3.13"))
        obj = self.framework_settings()
        obj["sandbox"] = {"enabled": True}
        self.settings(obj)
        none = self.ctx(platform="linux", which=lambda _t: None)
        self.assertEqual(xt_perm.pc08(none).reason, "sandbox bật mà thiếu socat, bwrap")
        self.assertEqual(xt_perm.pc08(none).fix, "sudo apt-get install socat bubblewrap")
        self.assertEqual(xt_perm.pc08(self.ctx(platform="linux", which=lambda t: "/bin/" + t)).level, OK)
        self.assertEqual(xt_perm.pc08(self.ctx(platform="darwin", which=lambda _t: None)).level, OK)
        (self.base / ".claude/settings.json").unlink()
        self.assertEqual(xt_perm.pc08(self.ctx(platform="linux", which=lambda _t: None)).level, OK)


class AcceptanceTest(Base):
    def test_s907_every_source_unreadable(self) -> None:
        (self.base / ".claude/settings.json").write_text("{", encoding="utf-8")
        gh = FakeGh({})
        results = xt_perm.run_all(self.ctx(gh, tmp=self.base / "không-có"))
        self.assertEqual([r.id for r in results], ["PC-01", "PC-02", "PC-03", "PC-04", "PC-05", "PC-08"])
        self.assertEqual({r.level for r in results}, {UNK}, [r.as_dict() for r in results])
        self.assertTrue(all(r.fix for r in results))

    def test_s909_read_only(self) -> None:
        def digest() -> str:
            h = hashlib.sha256()
            for p in sorted(self.base.rglob("*")):
                h.update(str(p.relative_to(self.base)).encode())
                h.update(p.read_bytes() if p.is_file() else b"d")
            return h.hexdigest()

        before = digest()
        gh = fake(rules=ok([]), classic=err(1, "404"), secrets=ok([]), org=err(1, "422"))
        results = xt_perm.run_all(self.ctx(gh, payload={"permission_mode": "auto"}))
        self.assertEqual(digest(), before)
        self.assertLessEqual(set(gh.calls), READ_ONLY)
        self.assertFalse(any("--method" in c or "set" in c for c in gh.calls))
        self.assertTrue(all("autoMode.allow" not in r.fix for r in results))

    def test_default_runner_is_the_single_gate(self) -> None:
        self.assertIs(Ctx(base=self.base, level=1).run, xt_perm.run_cmd)
        self.assertEqual(Ctx(base=self.base, level=1).merge_actor, "steward")
        self.assertTrue(os.path.isabs(Ctx(base=self.base, level=1).tmp))


if __name__ == "__main__":
    unittest.main()
