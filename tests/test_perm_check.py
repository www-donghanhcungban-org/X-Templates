"""T-5752, T-5753 (SPEC-perm-check, ADR-0171): `xt_perm` — PC-01…PC-09 chỉ đọc; `gh` luôn là giả, không gọi mạng.

Dữ liệu giả lấy dạng từ lệnh thật chỉ đọc chạy 2026-12-18 (gh 2.95.0): `gh auth status --active --json hosts` chưa đăng
nhập thoát 0 với `{"hosts":{}}`; `rules/branches/main` trả list rule có `integration_id`; `gh secret list` thiếu quyền
thoát 1 với `HTTP 403`; bảo vệ nhánh kiểu cũ vắng → `HTTP 404`; `actions/organization-secrets` ở repo của tài khoản cá
nhân → `HTTP 422`.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime
import hashlib
import io
import json
import pty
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

import install
import xt
import xt_pack
import xt_perm
from xt_perm import FAIL, OK, UNK, WARN, Ctx, Run

CANARY = {  # khoá canary đủ cho `prod` (như `tests/test_deploy_canary.py`)
    "deploy_envs": "dev prod",
    "canary_envs": "prod",
    "canary_percent": "10",
    "canary_window_minutes": "30",
    "canary_slo_p95_ms": "300",
    "canary_slo_error_pct": "1.5",
    "canary_slo_min_requests": "100",
    "canary_shift_prod": "python3 shift.py",
    "canary_metrics_prod": "python3 shift.py metrics",
}

SLUG = "o/r"
VIEW = ("repo", "view", "--json", "nameWithOwner,defaultBranchRef")
AUTH = ("auth", "status", "--active", "--json", "hosts")
PERMS = ("api", f"repos/{SLUG}", "--jq", ".permissions")
SECRETS = ("secret", "list", "--repo", SLUG, "--json", "name")
ORG = ("api", "--paginate", "--slurp", f"repos/{SLUG}/actions/organization-secrets")  # list các trang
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
        kw.setdefault("user_settings", self.base / "không-có-settings-người-dùng.json")  # không đọc ~/.claude thật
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
        self.assertEqual(len(results), 9)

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
            ({"secrets": ok([]), "org": ok([{"secrets": [{"name": "XT_STEWARD_TOKEN"}]}])}, OK),
            ({"secrets": ok([]), "org": ok([{"secrets": []}])}, FAIL),
            (
                {
                    "secrets": ok([]),
                    "org": ok([{"secrets": [{"name": "A"}]}, {"secrets": [{"name": "XT_STEWARD_TOKEN"}]}]),
                },
                OK,
            ),
            ({"secrets": ok([]), "org": ok([])}, FAIL),  # không trang nào: không có secret tổ chức
            ({"secrets": ok([]), "org": ok({"secrets": []})}, UNK),  # thiếu --slurp: không phải list trang
            ({"secrets": ok([]), "org": ok([{"secrets": []}, {"x": 1}])}, UNK),  # một trang lạ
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
                self.assertIn("`scripts/xt-perm-setup.sh --apply`", r.fix)
                self.assertNotIn("--method POST", r.fix)  # script tự tạo khi chưa có; dòng POST riêng → tạo trùng
                self.assertNotIn("strict_required_status_checks_policy", r.fix)  # tệp khai đã strict: áp là đủ
                self.assertNotIn("<", r.fix)  # không còn chỗ trống `<id>` mà shell đọc thành chuyển hướng

    def test_template_ruleset_l2_ok_l3_fix_edits_file_first(self) -> None:
        """D-898: tệp mẫu (strict=false, BASE-GATE-007) ở L3 vẫn FAIL; lời sửa bảo sửa tệp trước, không áp lại nguyên."""
        tpl = ROOT / "framework/templates/ruleset-main.json"
        shutil.copy(tpl, self.base / ".github/rulesets/main.json")
        live = ok(json.loads(tpl.read_text(encoding="utf-8"))["rules"])  # ruleset sống = đúng tệp vừa áp
        r = xt_perm.pc05(self.ctx(fake(rules=live), level=2))
        self.assertEqual((r.level, r.reason, r.fix), (OK, "nhánh main: 2 check bắt buộc", ""))
        r = xt_perm.pc05(self.ctx(fake(rules=live), level=3))
        self.assertEqual((r.level, r.reason), (FAIL, "L3 cần strict up-to-date"))
        edit = "đặt strict_required_status_checks_policy=true trong .github/rulesets/main.json rồi mới áp"
        self.assertTrue(r.fix.startswith(edit), r.fix)
        self.assertNotIn("--method POST", r.fix)
        owner = owner_block(xt_perm.fix_plan([r]))
        self.assertEqual(owner[0], "# PC-05 FAIL: L3 cần strict up-to-date")
        self.assertTrue(owner[1].startswith(f"# việc tay: {edit}"), owner)  # ghi chú đứng TRƯỚC lệnh áp
        self.assertEqual(owner[2:], ["scripts/xt-perm-setup.sh --apply"])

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


class Pc06Test(Base):
    """PC-06 dùng luật của `xt_deploy.canary_config` qua mô-đun `xt` thật (cùng nội dung S-817/S-819)."""

    def grant(self, *envs: str) -> None:
        lines = "".join(f"- grant: deploy | env={e}\n" for e in envs)
        (self.base / "docs/autopilot").mkdir(parents=True, exist_ok=True)
        (self.base / xt_perm.PLAN).write_text("# PLAN\n## Ủy quyền production\n" + lines, encoding="utf-8")

    def pc06(self, config: dict[str, str], level: int = 4) -> xt_perm.Result:
        return xt_perm.pc06(self.ctx(level=level, config=config, core=xt))

    def test_no_config_is_unk(self) -> None:
        r = xt_perm.pc06(self.ctx())
        self.assertEqual((r.level, r.who), (UNK, "A"))
        self.assertTrue(r.fix)
        self.assertEqual(xt_perm.pc06(self.ctx(config={})).level, UNK)

    def test_no_canary_ok_and_stray_keys_fail(self) -> None:
        for raw in ("", "~", "null", "[]"):
            with self.subTest(raw=raw):
                self.assertEqual(self.pc06({"canary_envs": raw}, level=1).level, OK)
        r = self.pc06({"canary_percent": "10"})
        self.assertEqual((r.level, r.who), (FAIL, "A"))
        self.assertIn("canary_percent", r.reason)

    def test_l4_with_grant_ok(self) -> None:
        self.grant("prod")
        r = self.pc06(dict(CANARY))
        self.assertEqual((r.level, r.who), (OK, "A+H"), r.as_dict())
        self.assertIn("của cây làm việc, không đối chiếu nhánh chính", r.reason)  # nguồn grant ghi rõ
        (self.base / xt_perm.PLAN).unlink()
        self.assertIn("không đối chiếu nhánh chính", self.pc06(dict(CANARY)).reason)

    def test_s906_canary_below_l4_fails_like_s817(self) -> None:
        self.grant("prod")
        r = self.pc06({**CANARY, "merge_autonomy": "L4"}, level=3)  # mức hiệu lực của bên gọi thắng khoá cây làm việc
        self.assertEqual((r.level, r.who), (FAIL, "A"))
        self.assertIn("mức tự chủ là L3", r.reason)
        self.assertIn("nâng `merge_autonomy` lên L4", r.reason)

    def test_missing_keys_and_grant(self) -> None:
        bad = {k: v for k, v in CANARY.items() if k != "canary_percent"}
        r = self.pc06(bad)
        self.assertEqual((r.level, r.who), (FAIL, "A+H"))
        self.assertIn("canary_percent", r.reason)
        self.assertIn("`- grant: deploy | env=prod`", r.fix)
        r = self.pc06(dict(CANARY))
        self.assertEqual((r.level, r.who), (FAIL, "H"))
        self.assertIn("LOOP-STOP-026", r.fix)
        self.grant("edge")
        self.assertEqual(self.pc06(dict(CANARY)).level, FAIL)

    def test_plan_unreadable_is_unk(self) -> None:
        (self.base / "docs/autopilot").mkdir(parents=True)
        (self.base / xt_perm.PLAN).write_bytes(b"\xff\xfe")
        r = self.pc06(dict(CANARY))
        self.assertEqual((r.level, r.who), (UNK, "H"))
        self.assertIn("UnicodeDecodeError", r.reason)


class Pc07Test(Base):
    NOW = datetime.datetime(2026, 12, 18, 12, tzinfo=datetime.UTC)

    def rows(self, *rows: Any, raw: str = "") -> None:
        (self.base / ".autopilot").mkdir(exist_ok=True)
        text = "".join(json.dumps(r) + "\n" for r in rows) + raw
        (self.base / ".autopilot/denials.jsonl").write_text(text, encoding="utf-8")

    def row(self, hours: float, session: str = "s1", label: str = "Rủi ro") -> dict[str, Any]:
        at = (self.NOW - datetime.timedelta(hours=hours)).isoformat()
        return {"schema": 1, "at": at, "session": session, "agent": "main", "kind": "verdict", "label": label}

    def pc07(self, session: Any = "s1") -> xt_perm.Result:
        return xt_perm.pc07(self.ctx(clock=lambda: self.NOW, payload={"session_id": session}))

    def test_no_ledger_is_ok(self) -> None:
        self.assertEqual((self.pc07().level, self.pc07().who), (OK, "H"))
        self.rows(self.row(25), {**self.row(1), "at": "hỏng"}, {**self.row(1), "at": "2026-12-18T11:00:00"}, raw="{\n")
        self.assertEqual(self.pc07().level, OK)  # quá 24 giờ, giờ hỏng hoặc không múi giờ: không tính

    def test_recent_denial_warns(self) -> None:
        self.rows(self.row(2), {**self.row(1, "s2", ""), "kind": "unavailable"})
        r = self.pc07()
        self.assertEqual(r.level, WARN)
        self.assertIn("2 lần", r.reason)
        self.assertIn("Rủi ro ×1, unavailable ×1", r.reason)
        self.assertIn("bị chặn là kết luận", r.reason)
        self.rows(self.row(2), self.row(1))  # cả sổ cùng một phiên, dưới ngưỡng
        self.assertEqual(self.pc07().level, WARN)

    def test_s905_three_in_a_row_fails(self) -> None:
        self.rows(self.row(5, "s0"), self.row(3), self.row(2), {**self.row(1), "label": "", "kind": ""})
        r = self.pc07()
        self.assertEqual((r.level, r.who), (FAIL, "H"))
        self.assertIn("3 lần liên tiếp", r.reason)
        self.assertIn("?", r.reason)
        self.assertIn("/permissions", r.fix)
        self.assertNotIn("retry", (r.reason + r.fix).lower())

    def test_three_in_a_row_of_other_session_only_warns(self) -> None:
        """Chuỗi 3 lần của phiên CŨ không làm phiên hiện tại FAIL; không biết phiên hiện tại → WARN."""
        self.rows(self.row(20, "cũ"), self.row(19, "cũ"), self.row(18, "cũ"))
        for session in ("mới", "", None, 7):
            with self.subTest(session=session):
                r = self.pc07(session)
                self.assertEqual(r.level, WARN)
                self.assertIn("3 lần liên tiếp của phiên khác phiên hiện tại", r.reason)
                self.assertNotIn("sắp tạm dừng", r.reason)
        self.assertEqual(self.pc07("cũ").level, FAIL)
        self.rows(*(self.row(h, "x" * 80) for h in (3, 2, 1)))  # sổ cắt session ở 80 ký tự
        self.assertEqual(self.pc07("x" * 120).level, FAIL)
        self.assertEqual(xt_perm.pc07(self.ctx(clock=lambda: self.NOW)).level, WARN)  # không có payload

    def test_unreadable_is_unk(self) -> None:
        (self.base / ".autopilot/denials.jsonl").mkdir(parents=True)
        self.assertEqual(self.pc07().level, UNK)
        (self.base / ".autopilot/denials.jsonl").rmdir()
        self.rows(self.row(1))
        with unittest.mock.patch.object(os, "access", return_value=False):
            r = self.pc07()
        self.assertEqual((r.level, r.who), (UNK, "H"))
        self.assertTrue(r.fix)

    def test_default_clock_is_utc(self) -> None:
        self.assertIsNotNone(Ctx(base=self.base, level=1).clock().tzinfo)


class Pc09Test(Base):
    def user(self, obj: Any = None, raw: bytes = b"") -> Ctx:
        path = self.base / "home-settings.json"
        path.write_bytes(raw or json.dumps(obj).encode())
        return self.ctx(user_settings=path)

    def test_missing_file_ok(self) -> None:
        r = xt_perm.pc09(self.ctx(user_settings=self.base / "không-có.json"))
        self.assertEqual((r.level, r.who), (OK, "H"))
        self.assertIn("autoMode.environment", r.fix)

    def test_s908_disable_key_warns_without_value(self) -> None:
        for obj in ({"disableAutoMode": "giá-trị-bí-ẩn"}, {"permissions": {"disableAutoMode": "giá-trị-bí-ẩn"}}):
            with self.subTest(obj=obj):
                r = xt_perm.pc09(self.user(obj))
                self.assertEqual((r.level, r.who), (WARN, "H"))
                self.assertNotIn("giá-trị-bí-ẩn", json.dumps(r.as_dict(), ensure_ascii=False))

    def test_environment_is_info_not_error(self) -> None:
        obj = {"autoMode": {"environment": ["bí-ẩn"]}, "permissions": {"denyInsteadOfPrompting": True}}
        r = xt_perm.pc09(self.user(obj))
        self.assertEqual((r.level, r.fix), (OK, ""))
        self.assertIn("denyInsteadOfPrompting: có", r.reason)
        self.assertNotIn("bí-ẩn", r.reason)
        r = xt_perm.pc09(self.user({"autoMode": [], "permissions": []}))
        self.assertEqual(r.level, OK)
        self.assertIn("autoMode.environment: không có", r.reason)

    def test_unreadable_is_unk(self) -> None:
        for raw in (b"{", b"\xff", b"[1]"):
            with self.subTest(raw=raw):
                r = xt_perm.pc09(self.user(raw=raw))
                self.assertEqual((r.level, r.who), (UNK, "H"))
                self.assertTrue(r.fix)

    def test_default_path_is_user_home(self) -> None:
        self.assertEqual(Ctx(base=self.base, level=1).user_settings, Path.home() / ".claude/settings.json")


class AcceptanceTest(Base):
    def test_s907_every_source_unreadable(self) -> None:
        (self.base / ".claude/settings.json").write_text("{", encoding="utf-8")
        (self.base / ".autopilot/denials.jsonl").mkdir(parents=True)
        (self.base / "user.json").write_text("{", encoding="utf-8")
        gh = FakeGh({})
        ctx = self.ctx(gh, tmp=self.base / "không-có", user_settings=self.base / "user.json")
        results = xt_perm.run_all(ctx)
        self.assertEqual([r.id for r in results], [f"PC-0{n}" for n in range(1, 10)])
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


# Cú pháp `gh` 2.95.0 (đọc `gh <lệnh> --help` ngày 2026-12-18; `secret` theo lệnh thật ở ADR-0171): lệnh con → (cờ có giá
# trị, cờ không giá trị, số đối số vị trí tối đa).
GH_SYNTAX: dict[tuple[str, ...], tuple[frozenset[str], frozenset[str], int]] = {
    ("auth", "login"): (
        frozenset({"-h", "--hostname", "-s", "--scopes", "-p", "--git-protocol"}),
        frozenset({"-c"}),
        0,
    ),
    ("auth", "refresh"): (frozenset({"-h", "--hostname", "-s", "--scopes", "-r"}), frozenset({"--reset-scopes"}), 0),
    ("api",): (frozenset({"-X", "--method", "--input", "-q", "--jq"}), frozenset(), 1),
    ("secret", "list"): (frozenset({"--repo", "-R", "--json", "-q", "--jq"}), frozenset(), 0),
    ("secret", "set"): (frozenset({"--repo", "-R", "-b", "--body"}), frozenset(), 1),
}


def gh_syntax_errors(line: str) -> list[str]:
    """Lỗi cú pháp của một dòng lệnh `gh` so với `GH_SYNTAX`; rỗng là đúng. Không chấp nhận mở rộng biến hay chuyển hướng."""
    if any(ch in line for ch in "$<>`|;&"):
        return [f"ký tự shell lạ: {line}"]
    words = line.split()
    key = next((k for k in GH_SYNTAX if tuple(words[1 : 1 + len(k)]) == k), None)
    if words[0] != "gh" or key is None:
        return [f"lệnh con lạ: {line}"]
    valued, bare, max_pos = GH_SYNTAX[key]
    rest, pos, errors = words[1 + len(key) :], 0, []
    while rest:
        word = rest.pop(0)
        if word in valued and rest:
            rest.pop(0)
        elif word.startswith("-") and word not in bare:
            errors.append(f"cờ lạ {word}: {line}")
        elif not word.startswith("-"):
            pos += 1
    return errors + ([f"thừa đối số: {line}"] if pos > max_pos else [])


def owner_block(plan: str) -> list[str]:
    return plan.split(xt_perm.OWNER_HEAD + "\n", 1)[1].splitlines()


class FixPlanTest(Base):
    """S-911: `--fix-plan` gom theo người làm, chỉ in; không có dòng `autoMode.allow`; lệnh `gh` đúng cú pháp."""

    def failing(self) -> list[xt_perm.Result]:
        self.settings({"permissions": {"defaultMode": "auto"}, "sandbox": {"enabled": True}})
        gh = fake(
            auth=ok({"hosts": {"github.com": [account(scopes="repo")]}}),
            perms=ok({"push": False}),
            secrets=ok([]),
            org=err(1, "404"),
            rules=ok([rule(CI_CHECKS[:2], strict=False)]),
        )
        ctx = self.ctx(
            gh, payload={"permission_mode": "default"}, python=(3, 12), platform="linux", which=lambda _: None
        )
        return xt_perm.run_all(ctx)

    def test_s911_blocks_and_gh_syntax(self) -> None:
        results = self.failing()
        plan = xt_perm.fix_plan(results)
        self.assertNotIn("autoMode.allow", plan)
        self.assertIn(xt_perm.AGENT_HEAD, plan)
        self.assertIn("- PC-02 FAIL:", plan)
        owner = owner_block(plan)
        gh_lines = [ln for ln in owner if ln.startswith("gh ")]
        self.assertIn("gh auth refresh -s repo,workflow", gh_lines)
        self.assertIn(f"gh secret set XT_STEWARD_TOKEN --repo {SLUG}", gh_lines)
        self.assertFalse([ln for ln in owner if "--method POST" in ln])  # chạy từ trên xuống không POST lần hai
        self.assertIn("scripts/xt-perm-setup.sh --apply", owner)
        self.assertIn("sudo apt-get install socat bubblewrap", owner)
        self.assertNotIn("python3 scripts/xt.py tmp-clean", owner)  # lệnh của agent không sang khối Chủ
        self.assertEqual([e for ln in gh_lines for e in gh_syntax_errors(ln)], [])
        commands = [ln for ln in owner if ln and not ln.startswith("#")]
        self.assertTrue(all(ln.split()[0] in xt_perm.PROGRAMS for ln in commands), commands)
        self.assertTrue(any(ln.startswith("# việc tay: chủ repo cấp quyền Write") for ln in owner))

    def test_unk_hints_are_valid_gh(self) -> None:
        plan = xt_perm.fix_plan(xt_perm.run_all(self.ctx(FakeGh({}))))
        lines = [ln for ln in owner_block(plan) if ln.startswith("gh ")]
        self.assertIn("gh api repos/{owner}/{repo}/rulesets", lines)  # gh tự thay {owner}/{repo} của repo hiện tại
        self.assertEqual([e for ln in lines for e in gh_syntax_errors(ln)], [])

    def test_forbidden_line_never_printed(self) -> None:
        bad = xt_perm.Result("PC-09", WARN, "H", "x", 'thêm autoMode.allow: ["Bash(*)"]; gh auth login')
        agent = xt_perm.Result("PC-02", FAIL, "A", "autoMode.allow ở settings dự án", "xoá khoá")
        plan = xt_perm.fix_plan([bad, agent])
        self.assertNotIn("autoMode.allow", plan)
        self.assertIn("gh auth login", owner_block(plan))
        self.assertIn("(không có)", plan)  # dòng của agent bị bỏ → khối Agent vẫn còn tiêu đề

    def test_all_ok_prints_empty_blocks(self) -> None:
        plan = xt_perm.fix_plan([xt_perm.Result("PC-01", OK, "H", "chế độ auto")])
        self.assertEqual(plan.count("(không có)"), 2)
        self.assertNotIn("PC-01", plan)

    def test_commands_split_quote_and_dedupe(self) -> None:
        self.assertEqual(xt_perm.commands(""), ([], []))
        self.assertEqual(xt_perm.commands("gh auth login; gh auth login"), (["gh auth login", "gh auth login"], []))
        self.assertEqual(
            xt_perm.commands("chọn `claude --permission-mode auto` hoặc `gh auth login`; làm tay `loop defer`"),
            (["claude --permission-mode auto", "gh auth login"], ["làm tay `loop defer`"]),
        )
        self.assertEqual(xt_perm.commands("gh auth login --help `gh x`"), (["gh auth login --help `gh x`"], []))
        r = xt_perm.Result("PC-08", FAIL, "A+H", "a\nb", "python3 scripts/xt.py tmp-clean; df -h /tmp")
        self.assertEqual(xt_perm.owner_lines(r), ["# PC-08 FAIL: a b", "df -h /tmp"])
        owner = dataclasses.replace(r, who="H")  # kiểm chỉ của chủ: giữ cả lệnh python3
        self.assertEqual(xt_perm.owner_lines(owner)[1:], ["python3 scripts/xt.py tmp-clean", "df -h /tmp"])


SETUP = ROOT / "scripts/xt-perm-setup.sh"
TOOLS = ("bash", "git", "date", "mktemp", "sed", "grep", "tail", "rm", "mkdir", "cat", "env", "dirname")
FAKE_GH = """import json, os, sys
args = " ".join(sys.argv[1:])
state = os.environ["FAKE_GH_STATE"]
table = json.load(open(os.path.join(state, "table.json"), encoding="utf-8"))
write = "--method" in sys.argv or args.startswith(("secret set", "auth refresh"))
row = {"args": args, "write": write, "backup": sorted(os.listdir("docs/ops")) if os.path.isdir("docs/ops") else []}
if args.startswith("secret set"):
    row["stdin"] = "<tty>" if sys.stdin.isatty() else sys.stdin.read()
with open(os.path.join(state, "calls.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps(row) + "\\n")
code, out = table.get(args, [0, ""] if write else [1, ""])
sys.stdout.write(out)
sys.exit(code)
"""
RULESET_ID = "42"
# Chỉ ruleset của chính repo (ruleset tổ chức trùng tên không PUT được ở repo), đủ mọi trang.
RULESETS_LIST = (
    f'api --paginate repos/{SLUG}/rulesets --jq .[] | select(.source_type == "Repository") | [.id, .name] | @tsv'
)
SETUP_GH: dict[str, list[Any]] = {
    "auth status --active --json hosts --jq .hosts[][] | select(.active) | .scopes": [0, "gist, repo\n"],
    "repo view --json nameWithOwner --jq .nameWithOwner": [0, f"{SLUG}\n"],
    "repo view --json isInOrganization --jq .isInOrganization": [0, "true\n"],
    "repo view --json viewerPermission --jq .viewerPermission": [0, "ADMIN\n"],
    RULESETS_LIST: [
        0,
        f"7\tkhác\n{RULESET_ID}\tmain — bảo vệ nhánh chính\n",
    ],
    f"api repos/{SLUG}/rulesets/{RULESET_ID}": [0, '{"id": 42, "name": "cũ", "rules": []}'],
    f"secret list --repo {SLUG} --json name --jq .[].name": [0, "KHÁC\n"],
}


class SetupScriptTest(unittest.TestCase):
    """S-910: `xt-perm-setup.sh` chạy thật với `gh` giả trên PATH riêng và HOME giả; không chạm HOME thật."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="xt-perm-setup-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = self.tmp / "repo"
        (self.repo / ".github/rulesets").mkdir(parents=True)
        shutil.copy(ROOT / ".github/rulesets/main.json", self.repo / ".github/rulesets/main.json")
        (self.repo / "xt.yaml").write_text("merge_actor: steward  # chú thích\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.home = self.tmp / "home"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".claude/settings.json").write_text('{"autoMode": {"environment": ["$defaults"]}}\n', "utf-8")
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for tool in TOOLS:
            found = shutil.which(tool)
            assert found, tool
            (self.bin / tool).symlink_to(found)
        (self.bin / "python3").symlink_to(sys.executable)
        self.state = self.tmp / "state"
        self.state.mkdir()
        self.table(SETUP_GH)

    def table(self, rows: dict[str, list[Any]]) -> None:
        (self.state / "table.json").write_text(json.dumps(rows), encoding="utf-8")

    def install_gh(self) -> None:
        gh = self.bin / "gh"
        gh.write_text(f"#!{sys.executable}\n{FAKE_GH}", encoding="utf-8")
        gh.chmod(0o755)

    def home_digest(self) -> list[tuple[str, bytes]]:
        return [
            (str(p.relative_to(self.home)), p.read_bytes() if p.is_file() else b"")
            for p in sorted(self.home.rglob("*"))
        ]

    def run_setup(self, *args: str, stdin: Any = subprocess.DEVNULL, **env: str) -> subprocess.CompletedProcess[str]:
        full = {k: v for k, v in os.environ.items() if k != "XT_STEWARD_TOKEN"}
        full.update(PATH=str(self.bin), HOME=str(self.home), FAKE_GH_STATE=str(self.state), **env)
        before = self.home_digest()
        p = subprocess.run(
            ["bash", str(SETUP), *args],
            cwd=self.repo,
            env=full,
            stdin=stdin,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(self.home_digest(), before, "script không được ghi gì vào HOME (~/.claude)")
        return p

    def calls(self) -> list[dict[str, Any]]:
        path = self.state / "calls.jsonl"
        if not path.exists():
            return []
        return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()]

    def backups(self) -> list[Path]:
        return sorted((self.repo / "docs/ops").glob("perm-setup-*.json"))

    def test_s910_plan_changes_nothing(self) -> None:
        self.install_gh()
        for args in ((), ("--dry-run",)):
            with self.subTest(args=args):
                p = self.run_setup(*args)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn("không đổi gì", p.stdout)
                self.assertIn("sẽ chạy: gh auth refresh -s repo,workflow", p.stdout)
                self.assertIn(f"ruleset hiện tại: id {RULESET_ID}", p.stdout)
                self.assertIn(f"sẽ chạy: gh secret set XT_STEWARD_TOKEN --repo {SLUG}", p.stdout)
                self.assertNotIn("autoMode.allow", p.stdout)
                self.assertIn('"$defaults"', p.stdout)
                self.assertFalse((self.repo / "docs").exists())
                self.assertFalse(any(c["write"] for c in self.calls()))
                planned = [
                    ln.split("sẽ chạy: ", 1)[1].split(" (", 1)[0] for ln in p.stdout.splitlines() if "sẽ chạy: " in ln
                ]
                self.assertEqual([e for ln in planned for e in gh_syntax_errors(ln)], [])
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.repo, capture_output=True, text=True)
        self.assertNotIn("docs/", status.stdout)

    def test_s910_apply_records_old_values_before_each_change(self) -> None:
        self.install_gh()
        p = self.run_setup("--apply", XT_STEWARD_TOKEN="giá-trị-bí-mật")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        writes = [c for c in self.calls() if c["write"]]
        self.assertEqual(
            [c["args"] for c in writes],
            [
                "auth refresh -s repo,workflow",
                f"api --method PUT repos/{SLUG}/rulesets/{RULESET_ID} --input .github/rulesets/main.json",
                f"secret set XT_STEWARD_TOKEN --repo {SLUG}",
            ],
        )
        self.assertTrue(all(c["backup"] for c in writes), writes)  # tệp giá trị cũ có TRƯỚC mỗi lệnh ghi
        self.assertEqual(writes[-1]["stdin"], "giá-trị-bí-mật")
        (backup,) = self.backups()
        data = json.loads(backup.read_text(encoding="utf-8"))
        self.assertEqual([d["step"] for d in data], ["gh-scopes", "ruleset", "secret"])
        self.assertEqual(data[0]["old"], "gist, repo")
        self.assertEqual(data[1]["old"]["name"], "cũ")
        self.assertEqual(data[2]["old"], {"name": "XT_STEWARD_TOKEN", "present": False})
        self.assertNotIn("giá-trị-bí-mật", backup.read_text(encoding="utf-8"))
        self.assertIn(f"Đường lùi: docs/ops/{backup.name}", p.stdout)
        p = self.run_setup("--apply")  # chạy lại cùng ngày: tệp đường lùi mới, không ghi đè tệp cũ
        self.assertEqual({p.name for p in self.backups()}, {backup.name, backup.name.replace(".json", "-2.json")})

    def test_apply_is_idempotent_when_everything_is_set(self) -> None:
        self.install_gh()
        rows = dict(SETUP_GH)
        rows["auth status --active --json hosts --jq .hosts[][] | select(.active) | .scopes"] = [0, "workflow, repo\n"]
        rows[f"secret list --repo {SLUG} --json name --jq .[].name"] = [0, "XT_STEWARD_TOKEN\n"]
        rows[RULESETS_LIST] = [0, ""]
        self.table(rows)
        (self.repo / "xt.yaml").write_text("merge_actor: 'steward'\n", encoding="utf-8")
        p = self.run_setup("--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        writes = [c["args"] for c in self.calls() if c["write"]]
        self.assertEqual(writes, [f"api --method POST repos/{SLUG}/rulesets --input .github/rulesets/main.json"])
        data = json.loads(self.backups()[0].read_text(encoding="utf-8"))
        self.assertEqual(data, [{"step": "ruleset", "at": data[0]["at"], "old": None}])

    def test_apply_without_admin_stops_that_step_only(self) -> None:
        self.install_gh()
        rows = dict(SETUP_GH)
        rows["repo view --json viewerPermission --jq .viewerPermission"] = [0, "WRITE\n"]
        self.table(rows)
        (self.repo / "xt.yaml").write_text("merge_actor: session\n", encoding="utf-8")
        p = self.run_setup("--apply")
        self.assertEqual(p.returncode, 1)
        self.assertIn("dừng: cần quyền admin", p.stdout)
        self.assertIn("merge_actor: session — không cần XT_STEWARD_TOKEN", p.stdout)
        self.assertEqual([c["args"] for c in self.calls() if c["write"]], ["auth refresh -s repo,workflow"])

    def test_outside_org_and_unreadable_sources_skip_steps(self) -> None:
        self.install_gh()
        rows = dict(SETUP_GH)
        rows["repo view --json isInOrganization --jq .isInOrganization"] = [0, "false\n"]
        self.table(rows)
        p = self.run_setup("--apply")
        self.assertEqual(p.returncode, 1)
        self.assertIn("không thuộc tổ chức", p.stdout)
        self.assertFalse(any("rulesets" in c["args"] or "secret" in c["args"] for c in self.calls()))
        self.table({})
        p = self.run_setup()
        self.assertEqual(p.returncode, 0)
        self.assertIn("scope hiện tại: không đọc được", p.stdout)
        self.assertIn("không xác định được repo", p.stdout)

    def test_missing_gh_still_prints_sample(self) -> None:
        for args, code in (((), 0), (("--apply",), 1)):
            p = self.run_setup(*args)
            self.assertEqual(p.returncode, code)
            self.assertIn("thiếu gh", p.stdout)
            self.assertIn("không ghi ~/.claude/", p.stdout)
            self.assertNotIn("autoMode.allow", p.stdout)

    def test_flags_and_outside_git(self) -> None:
        self.assertEqual(self.run_setup("--help").returncode, 0)
        p = self.run_setup("--xoa")
        self.assertEqual((p.returncode, p.stderr.startswith("cờ lạ")), (2, True))
        shutil.rmtree(self.repo / ".git")
        self.assertEqual(self.run_setup().returncode, 2)

    def test_extra_args_exit_2_before_any_call(self) -> None:
        """`--apply --dry-run` từng chạy thật (đối số thứ hai bị bỏ im lặng)."""
        self.install_gh()
        for args in (("--apply", "--dry-run"), ("--dry-run", "--apply"), ("--help", "x"), ("--apply", "")):
            with self.subTest(args=args):
                p = self.run_setup(*args)
                self.assertEqual(p.returncode, 2, p.stdout)
                self.assertTrue(p.stderr.startswith("thừa đối số"), p.stderr)
        self.assertEqual(self.calls(), [])

    def test_secret_without_token_needs_tty(self) -> None:
        """Không có XT_STEWARD_TOKEN và không TTY → dừng bước secret (không đặt secret rỗng); có TTY → gh hỏi nhập tay."""
        self.install_gh()
        p = self.run_setup("--apply")
        self.assertEqual(p.returncode, 1)
        self.assertIn("dừng: cần biến môi trường XT_STEWARD_TOKEN hoặc chạy ở terminal (TTY)", p.stdout)
        self.assertFalse([c for c in self.calls() if c["args"].startswith("secret set")])
        data = json.loads(self.backups()[0].read_text(encoding="utf-8"))
        self.assertEqual([d["step"] for d in data], ["gh-scopes", "ruleset"])  # không ghi đường lùi cho bước bỏ
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        p = self.run_setup("--apply", stdin=slave)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        (secret,) = [c for c in self.calls() if c["args"].startswith("secret set")]
        self.assertEqual(secret["stdin"], "<tty>")

    def test_backup_never_written_through_symlink(self) -> None:
        """Symlink treo ở tên tệp đường lùi (trỏ vào ~/.claude giả) bị bỏ qua khi đặt tên; docs/ops là symlink → dừng."""
        self.install_gh()
        ops = self.repo / "docs/ops"
        ops.mkdir(parents=True)
        target = self.home / ".claude/ghi-xuyên.json"
        today = datetime.datetime.now(datetime.UTC).date()
        for day in (today, today + datetime.timedelta(days=1)):  # qua nửa đêm UTC giữa lúc tạo và lúc chạy
            (ops / f"perm-setup-{day}.json").symlink_to(target)
        p = self.run_setup("--apply", XT_STEWARD_TOKEN="v")  # run_setup kiểm HOME không đổi
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse(target.exists())
        self.assertIn(f"Đường lùi: docs/ops/perm-setup-{today}-2.json", p.stdout)
        shutil.rmtree(self.repo / "docs")
        outside = self.tmp / "ngoài"
        outside.mkdir()
        (self.repo / "docs").mkdir()
        ops.symlink_to(outside)
        (self.state / "calls.jsonl").unlink()
        p = self.run_setup("--apply", XT_STEWARD_TOKEN="v")
        self.assertEqual(p.returncode, 1)
        self.assertIn("dừng: docs hoặc docs/ops là symlink", p.stdout)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse([c for c in self.calls() if c["write"]])  # không có đường lùi → không đổi gì

    def test_installer_ships_script_executable_outside_pyz(self) -> None:
        xt_dir = self.tmp / ".xtemplates"
        xt_dir.mkdir()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            install.install_framework(xt_dir, "perm-setup")
        shipped = xt_dir / "scripts/xt-perm-setup.sh"
        self.assertEqual(shipped.read_bytes(), SETUP.read_bytes())
        self.assertTrue(os.access(shipped, os.X_OK))
        self.assertNotIn("xt-perm-setup.sh", xt_pack.ARTIFACT_SCRIPTS)  # `.pyz` chỉ chứa mô-đun Python

    def test_source_rules(self) -> None:
        text = SETUP.read_text(encoding="utf-8")
        self.assertIn("\nset -u\n", text)
        self.assertNotIn("eval", text)
        self.assertNotIn("autoMode.allow", text)
        writes = [ln for ln in text.splitlines() if ">" in ln and ("HOME" in ln or ".claude" in ln or "~" in ln)]
        self.assertEqual(writes, [])
        self.assertTrue(os.access(SETUP, os.X_OK))


def stub(pc: str, level: str = OK) -> Any:
    return lambda _ctx: xt_perm.Result(pc, level, "H", f"{pc} giả", "gh auth login" if level != OK else "")


NET_OK = {pc: stub(pc) for pc in ("PC-03", "PC-04", "PC-05")}  # kiểm gọi mạng: luôn giả trong test nối


class WiringTest(Base):
    """T-5755: `xt.py perm-check`, `doctor`, `--hook` (SessionStart) và đường dẫn script ở dự án đích; không gọi `gh` thật,
    HOME là thư mục tạm (không đọc ~/.claude thật)."""

    def setUp(self) -> None:
        super().setUp()
        env = {"HOME": str(self.base), "CLAUDE_PROJECT_DIR": str(self.base)}
        self.enterContext(unittest.mock.patch.dict(os.environ, env))
        self.enterContext(unittest.mock.patch.dict(xt_perm.CHECKS, NET_OK))

    def yaml(self, text: str) -> None:
        (self.base / "xt.yaml").write_text(text, encoding="utf-8")

    def installed(self) -> None:
        (self.base / ".xtemplates/scripts").mkdir(parents=True)
        (self.base / ".xtemplates/scripts/xt.py").write_text("", encoding="utf-8")

    def cli(self, *argv: str, stdin: str = "") -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            unittest.mock.patch.object(sys, "stdin", io.StringIO(stdin)),
        ):
            code = xt.main(["perm-check", *argv])
        return code, out.getvalue(), err.getvalue()

    def test_scripts_dir_framework_and_installed(self) -> None:
        self.assertEqual(xt_perm.scripts_dir(self.base), "scripts/")
        gh = fake(rules=ok([rule(CI_CHECKS[:1], strict=False)]))
        ctx = self.ctx(gh, tmp=self.base / "không-có")
        self.assertIn("`scripts/xt-perm-setup.sh --apply`", xt_perm.pc05(ctx).fix)
        self.assertIn("python3 scripts/xt.py deploy status", xt_perm.pc06(ctx).fix)
        self.installed()
        self.assertEqual(xt_perm.scripts_dir(self.base), ".xtemplates/scripts/")
        r = xt_perm.pc05(self.ctx(fake(rules=ok([rule(CI_CHECKS[:1], strict=False)]))))
        self.assertIn("`.xtemplates/scripts/xt-perm-setup.sh --apply`", r.fix)
        self.assertIn(".xtemplates/scripts/xt-perm-setup.sh --apply", owner_block(xt_perm.fix_plan([r])))
        self.assertIn("python3 .xtemplates/scripts/xt.py deploy status", xt_perm.pc06(self.ctx()).fix)
        full = types.SimpleNamespace(total=100, used=99, free=1)
        with unittest.mock.patch.object(xt_perm.shutil, "disk_usage", return_value=full):
            self.assertEqual(xt_perm.tmp_part(self.ctx())[2], "python3 .xtemplates/scripts/xt.py tmp-clean")

    def test_make_ctx_reads_config_through_core(self) -> None:
        self.yaml("merge_autonomy: L4\nmerge_actor: session\ncanary_envs: prod\n")
        ctx = xt_perm.make_ctx(xt, self.base)
        self.assertEqual(ctx.level, 1)  # không có nhánh đích để đọc → mức chặt hơn L1 (ADR-0171 quyết định 3)
        self.assertIn("origin/main (không có refs/remotes/origin/HEAD)", ctx.level_note)
        self.assertIn("< cây làm việc L4 — dùng L1", ctx.level_note)
        self.assertEqual(xt_perm.make_ctx(xt, self.base, level=4).level_note, "")
        self.assertEqual((ctx.merge_actor, ctx.config, ctx.core), ("session", xt._xt_keys(self.base), xt))
        self.assertEqual(xt_perm.make_ctx(xt, self.base, level=4, payload={"a": 1}).level, 4)
        self.assertEqual(xt_perm.make_ctx(xt, self.base, level=4, payload={"a": 1}).payload, {"a": 1})
        self.yaml("merge_actor: robot\n")
        self.assertEqual(xt_perm.pc04(xt_perm.make_ctx(xt, self.base)).level, UNK)  # giá trị thô → PC-04 báo
        self.yaml("")
        self.assertEqual(xt_perm.make_ctx(xt, self.base).merge_actor, "steward")

    def git(self, cwd: Path, *args: str) -> None:
        ident = ("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=main")
        subprocess.run(["git", *ident, "-C", str(cwd), *args], check=True, capture_output=True, timeout=60)

    def origin(self, committed: str, branch: str = "master") -> Path:
        """Repo nguồn nhánh mặc định `branch` có xt.yaml `committed`, clone sang `work` (origin/HEAD → nhánh đó)."""
        src, work = self.base / "src", self.base / "work"
        src.mkdir()
        self.git(src, "init", "-q", "-b", branch)
        (src / "xt.yaml").write_text(committed, encoding="utf-8")
        self.git(src, "add", "xt.yaml")
        self.git(src, "commit", "-q", "-m", "x")
        self.git(self.base, "clone", "-q", str(src), str(work))
        (work / "xt.yaml").write_text("merge_autonomy: L4\n", encoding="utf-8")
        return work

    def test_make_ctx_target_branch_from_origin_head(self) -> None:
        """D-898: nhánh mặc định `master` đọc đúng nhánh đích (trước đây luôn `origin/main` → L1 sai)."""
        work = self.origin("merge_autonomy: L4\n")
        self.assertEqual(xt_perm.target_branch(xt, work), "master")
        ctx = xt_perm.make_ctx(xt, work)
        self.assertEqual((ctx.level, ctx.level_note), (4, ""))
        self.git(work, "remote", "set-head", "origin", "-d")  # không còn origin/HEAD → thử origin/main (vắng) → L1
        self.assertIsNone(xt_perm.target_branch(xt, work))
        ctx = xt_perm.make_ctx(xt, work)
        self.assertEqual(ctx.level, 1)
        self.assertTrue(ctx.level_note.startswith("nhánh đích origin/main (không có refs/remotes/origin/HEAD): "))

    def test_make_ctx_committed_level_is_ceiling_and_no_remote(self) -> None:
        work = self.origin("merge_autonomy: L2\n", branch="trunk")
        ctx = xt_perm.make_ctx(xt, work)
        self.assertEqual(ctx.level, 2)  # cây làm việc L4 chỉ hạ được, không nâng được
        self.assertTrue(ctx.level_note.startswith("nhánh đích origin/trunk: merge_autonomy ở "), ctx.level_note)
        lone = self.base / "lone"
        lone.mkdir()
        self.git(lone, "init", "-q")
        (lone / "xt.yaml").write_text("merge_autonomy: L4\n", encoding="utf-8")
        ctx = xt_perm.make_ctx(xt, lone)  # repo không có remote → L1 kèm lý do
        self.assertEqual(ctx.level, 1)
        self.assertIn("không đọc được xt.yaml ở nhánh đích < cây làm việc L4 — dùng L1", ctx.level_note)

    def test_target_branch_odd_refs(self) -> None:
        def core(code: int, out: str) -> Any:
            done = subprocess.CompletedProcess([], code, out, "")
            return types.SimpleNamespace(_git=lambda *a, **k: done, _go_git_env=dict)

        self.assertEqual(xt_perm.target_branch(core(0, "refs/remotes/origin/a/b\n"), self.base), "a/b")
        self.assertIsNone(xt_perm.target_branch(core(0, "refs/remotes/origin/\n"), self.base))
        self.assertIsNone(xt_perm.target_branch(core(0, "refs/heads/main\n"), self.base))
        self.assertIsNone(xt_perm.target_branch(core(1, "refs/remotes/origin/main\n"), self.base))

    def test_doctor_reports_local_gaps_as_warn_only(self) -> None:
        self.assertEqual(xt_perm.doctor(xt, self.base), [])
        self.settings({"permissions": {"defaultMode": "auto"}})
        found = xt_perm.doctor(xt, self.base)
        self.assertEqual([(f.code, f.level) for f in found], [("perm", "warn")])
        self.assertTrue(found[0].msg.startswith("PC-02 FAIL [A]: "))
        self.assertIn(" → sửa .claude/settings", found[0].msg)
        with unittest.mock.patch.dict(xt_perm.CHECKS, {"PC-01": stub("PC-01", FAIL)}):
            self.assertEqual(len(xt_perm.doctor(xt, self.base)), 1)  # PC-01 không chạy ở doctor (không có payload)
        codes = [f.code for f in xt.doctor_findings(self.base, ROOT / "framework", deep=False)]
        self.assertIn("perm", codes)

    def test_read_payload(self) -> None:
        self.assertEqual(xt_perm.read_payload(io.StringIO('{"permission_mode": "auto"}')), {"permission_mode": "auto"})
        for raw in ("", "{", "[1]", '"x"'):
            self.assertEqual(xt_perm.read_payload(io.StringIO(raw)), {}, raw)
        broken = unittest.mock.Mock()
        broken.read.side_effect = OSError("đóng")
        self.assertEqual(xt_perm.read_payload(broken), {})

    def test_hook_text_filters_and_caps(self) -> None:
        good = xt_perm.Result("PC-02", OK, "A", "ổn")
        self.assertEqual(xt_perm.hook_text([good], "python3 scripts/xt.py"), "")
        bad = xt_perm.Result("PC-07", WARN, "H", "chặn\n2 lần", "xem /permissions")
        text = xt_perm.hook_text([good, bad], "python3 x.py")
        self.assertEqual(
            text.splitlines(),
            [
                "===== Quyền (perm-check) =====",
                "PC-07 WARN [H]: chặn 2 lần → xem /permissions",
                "Kế hoạch sửa đủ: `python3 x.py perm-check --fix-plan`",
            ],
        )
        many = [dataclasses.replace(bad, reason="đ" * 300) for _ in range(5)]
        long = xt_perm.hook_text(many, "python3 x.py")
        self.assertEqual((len(long), long[-1]), (xt_perm.HOOK_MAX, "…"))

    def test_hook_mode_local_only_always_zero(self) -> None:
        for pc in ("PC-03", "PC-04", "PC-05"):
            xt_perm.CHECKS[pc] = stub(pc, FAIL)  # không được chạy ở hook
        code, out, err = self.cli("--hook", stdin='{"permission_mode": "default"}')
        self.assertEqual((code, err), (0, ""))
        self.assertIn("PC-01 WARN [H]: chế độ default", out)
        self.assertNotIn("PC-03", out)
        self.assertIn("`python3 scripts/xt.py perm-check --fix-plan`", out)
        self.assertEqual(self.cli("--hook", stdin='{"permission_mode": "auto"}')[:2], (0, ""))
        self.installed()
        self.yaml("merge_autonomy: L9\n")  # cấu hình sai: hook vẫn fail-open, không exit 2
        code, out, _ = self.cli("--hook", stdin="không phải JSON")
        self.assertEqual(code, 0)
        self.assertIn("PC-01 UNK", out)
        self.assertIn("`python3 .xtemplates/scripts/xt.py perm-check --fix-plan`", out)

    def test_explain(self) -> None:
        self.assertEqual(set(xt_perm.EXPLAIN), set(xt_perm.CHECKS))
        self.assertEqual(set(xt_perm.WHO), set(xt_perm.CHECKS))
        code, out, _ = self.cli("--explain", "PC-04")
        self.assertEqual(code, 0)
        self.assertIn("PC-04: merge_actor: steward cần secret XT_STEWARD_TOKEN", out)
        self.assertIn("ai sửa: H", out)
        code, out, err = self.cli("--explain", "PC-99")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("ID lạ: PC-99", err)

    def test_config_errors_exit_2(self) -> None:
        self.yaml("merge_autonomy: L9\n")
        code, out, err = self.cli()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("merge_autonomy 'L9'", err)
        self.yaml("merge_actor: robot\n")
        code, _, err = self.cli("--json")
        self.assertEqual(code, 2)
        self.assertIn("merge_actor 'robot'", err)
        self.assertEqual(xt_perm.config_errors(xt, {}), [])

    def test_table_json_fix_plan_and_strict(self) -> None:
        code, out, _ = self.cli("--level", "L4")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith(f"perm-check — L4 ({self.base})\n"))
        self.assertIn("✗ PC-01 UNK [H]: payload không có permission_mode", out)
        self.assertIn("✓ PC-02 OK [A]:", out)
        self.assertIn("0 FAIL, 1 UNK, 0 WARN — kế hoạch sửa: perm-check --fix-plan", out)
        self.assertEqual(self.cli("--strict")[0], 0)  # không FAIL
        code, out, _ = self.cli("--json")
        doc = json.loads(out)
        self.assertEqual((code, doc["level"], doc["level_note"]), (0, "L1", ""))
        self.assertEqual([r["id"] for r in doc["results"]], list(xt_perm.CHECKS))
        self.yaml("merge_autonomy: L4\n")  # không có nhánh đích: L1 kèm lý do ở đầu bảng và trong JSON
        out = self.cli()[1]
        self.assertTrue(out.startswith(f"perm-check — L1 ({self.base}) — nhánh đích origin/main"), out)
        self.assertIn("dùng L1", json.loads(self.cli("--json")[1])["level_note"])
        self.yaml("")
        xt_perm.CHECKS["PC-03"] = stub("PC-03", FAIL)
        self.assertEqual(self.cli()[0], 0)  # mặc định luôn 0
        self.assertEqual(self.cli("--strict")[0], 1)
        code, out, _ = self.cli("--fix-plan", "--strict")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("Kế hoạch sửa quyền"))
        self.assertIn("gh auth login", owner_block(out))

    def test_unknown_home_is_unk_not_crash(self) -> None:
        with unittest.mock.patch("pathlib.Path.home", side_effect=RuntimeError("Could not determine home directory")):
            self.assertIsNone(xt_perm.home_settings())
            r = xt_perm.pc09(xt_perm.make_ctx(xt, self.base))
            self.assertEqual(xt_perm.doctor(xt, self.base), [xt.Finding("perm", "warn", xt_perm.line(r))])
        self.assertEqual((r.level, r.reason), (UNK, "không xác định được thư mục HOME"))
        self.assertEqual(xt_perm.home_settings(), self.base / ".claude/settings.json")

    def test_doctor_perm_skips_partial_install(self) -> None:
        self.settings({"permissions": {"defaultMode": "auto"}})
        self.assertEqual([f.code for f in xt._doctor_perm(self.base)], ["perm"])
        for missing in (None, ModuleNotFoundError("x", name="xt_automode")):
            effect = [missing] if missing is None else missing
            with unittest.mock.patch.object(xt, "_sibling_imports", side_effect=effect):
                self.assertEqual(xt._doctor_perm(self.base), [])
        for name in ("yaml", None):  # lỗi không phải mô-đun xt_* → không nuốt
            with unittest.mock.patch.object(xt, "_sibling_imports", side_effect=ModuleNotFoundError("x", name=name)):
                self.assertRaises(ModuleNotFoundError, xt._doctor_perm, self.base)

    def test_parser_hook_needs_module(self) -> None:
        def names() -> set[str]:
            sub = next(a for a in xt.build_parser()._actions if isinstance(a, xt.argparse._SubParsersAction))
            return set(sub.choices)

        self.assertIn("perm-check", names())
        real = xt.sibling_exists
        with unittest.mock.patch.object(xt, "sibling_exists", lambda n: n != "xt_perm.py" and real(n)):
            self.assertNotIn("perm-check", names())  # bộ cài thiếu xt_perm → không có lệnh

    def test_read_only_and_no_network(self) -> None:
        gh = FakeGh({})
        before = sorted(p.relative_to(self.base) for p in self.base.rglob("*"))
        for pc in ("PC-03", "PC-04", "PC-05"):
            xt_perm.CHECKS[pc] = getattr(xt_perm, pc.replace("-", "").lower())
        with unittest.mock.patch.object(xt_perm, "make_ctx", lambda *a, **k: Ctx(base=self.base, level=1, run=gh)):
            self.assertEqual(self.cli("--hook", stdin="{}")[0], 0)
            self.assertEqual(gh.calls, [])  # hook không gọi gh
            self.assertEqual(self.cli()[0], 0)
        self.assertLessEqual(set(gh.calls), READ_ONLY)
        self.assertEqual(sorted(p.relative_to(self.base) for p in self.base.rglob("*")), before)


if __name__ == "__main__":
    unittest.main()
