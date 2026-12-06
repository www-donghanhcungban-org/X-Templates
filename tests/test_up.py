"""SPEC-up 1.0 (T-5304/T-5305, ADR-0137): `xt.py up` — các kiểm UP-01…UP-11 và `--apply`, với gh/mạng/đĩa/tiến trình con
giả qua `Probe` (không gọi mạng thật); ca U-01…U-12 của SPEC."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt
import xt_up

REPO_PATH, RULES_PATH = "repos/{owner}/{repo}", "repos/{owner}/{repo}/rules/branches/main"
SETTINGS = {"hooks": {h: [{"hooks": []}] for h in xt_up.REQUIRED_HOOKS}}
PLAN = (
    "# PLAN\n- [ ] `T-001` việc a — Gate: `true`\n- [ ] `T-002` việc b (người: khoá thật; sau: T-001) — Gate: `true`\n"
)


def repo(admin: bool = True, **over: Any) -> dict[str, Any]:
    perms = {"push": True, "admin": admin}
    return {"full_name": "o/r", "default_branch": "main", "permissions": perms, **xt_up.MERGE_PROFILE, **over}


class Fake:
    """gh/mạng/đĩa/tiến trình con giả; ghi lại lệnh `run`."""

    def __init__(self, gh: dict[str, Any] | None = None, free: int = 50, unreachable: str = "") -> None:
        self.answers = {REPO_PATH: (repo(), ""), RULES_PATH: ([{"type": "required_status_checks"}], ""), **(gh or {})}
        self.free, self.unreachable, self.runs, self.gh_calls = free, unreachable, [], []

    def gh(self, path: str) -> tuple[Any, str]:
        self.gh_calls.append(path)
        return self.answers.get(path, (None, "HTTP 404"))

    def reach(self, host: str) -> str:
        return "proxy 403" if host == self.unreachable else ""

    def run(self, argv: list[str]) -> int:
        self.runs.append(argv)
        return 0

    def probe(self, env: dict[str, str] | None = None) -> xt_up.Probe:
        return xt_up.Probe(self.gh, self.reach, lambda path: (self.free, 100), self.run, env or {})


class UpCase(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.base / ".claude").mkdir()
        self.settings(SETTINGS)
        (self.base / "docs" / "autopilot").mkdir(parents=True)
        (self.base / "docs" / "autopilot" / "PLAN-a.md").write_text(PLAN, encoding="utf-8")
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.base)}))

    def settings(self, data: dict[str, Any]) -> None:
        (self.base / ".claude" / "settings.json").write_text(json.dumps(data), encoding="utf-8")

    def up(self, *argv: str, fake: Fake | None = None, env: dict[str, str] | None = None) -> tuple[int, str, str]:
        parser = argparse.ArgumentParser()
        xt_up.add_parsers(parser.add_subparsers(dest="cmd"), xt)
        args = parser.parse_args(["up", *argv])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = xt_up.command(xt, args, (fake or Fake()).probe(env))
        return rc, out.getvalue(), err.getvalue()

    def checks(self, *argv: str, **kw: Any) -> tuple[int, dict[str, Any]]:
        rc, out, _ = self.up("--json", *argv, **kw)
        data = json.loads(out)
        data["by_id"] = {c["id"]: c for c in data["checks"]}
        return rc, data


class ModeTest(UpCase):
    def test_u01_payload_default_mode_asks_human_for_auto(self) -> None:
        payload = self.base / "p.json"
        payload.write_text('{"permission_mode": "default"}', encoding="utf-8")
        _, d = self.checks("--payload", str(payload))
        self.assertEqual((d["by_id"]["UP-01"]["level"], d["by_id"]["UP-01"]["who"]), ("WARN", "H"))
        self.assertTrue(any(h.startswith("UP-01: chọn Auto") for h in d["human"]))
        with unittest.mock.patch.object(sys, "stdin", io.StringIO('{"permission_mode": "auto"}')):
            _, d = self.checks("--payload", "-")
        self.assertEqual(d["by_id"]["UP-01"]["level"], "OK")
        _, d = self.checks("--mode", "plan", "--payload", str(payload))  # --mode thắng payload
        self.assertEqual(d["by_id"]["UP-01"]["detail"], "plan")

    def test_u02_unknown_mode_hints_by_host(self) -> None:
        _, d = self.checks()
        self.assertEqual((d["by_id"]["UP-01"]["level"], d["by_id"]["UP-01"]["who"]), ("UNK", "H"))
        self.assertIn("/status", d["by_id"]["UP-01"]["fix"])
        _, d = self.checks(env={"CLAUDE_CODE_REMOTE": "true"})
        self.assertEqual(d["by_id"]["UP-01"]["who"], "A")
        self.assertIn("get_session", d["by_id"]["UP-01"]["fix"])

    def test_bad_payload_or_plan_is_usage_error(self) -> None:
        bad = self.base / "bad.json"
        for text in ("{", "[1]"):
            bad.write_text(text, encoding="utf-8")
            rc, out, err = self.up("--payload", str(bad))
            self.assertEqual((rc, out), (2, ""))
            self.assertIn("--payload", err)
        rc, _, err = self.up("--payload", str(self.base / "missing.json"))
        self.assertEqual(rc, 2)
        rc, _, err = self.up("--plan", "docs/autopilot/NONE.md")
        self.assertEqual(rc, 2)
        self.assertIn("không thấy", err)


class GithubTest(UpCase):
    def test_u03_gh_auth_error_fails_and_blocks_dependents(self) -> None:
        rc, d = self.checks(fake=Fake({REPO_PATH: (None, "HTTP 401: Bad credentials")}))
        self.assertEqual(rc, 1)
        self.assertEqual([d["by_id"][i]["level"] for i in ("UP-03", "UP-04", "UP-05")], ["FAIL", "UNK", "UNK"])
        self.assertIn("gh auth login", d["by_id"]["UP-03"]["fix"])
        rc, d = self.checks(fake=Fake({REPO_PATH: ([1], "")}))
        self.assertEqual((rc, d["by_id"]["UP-03"]["detail"]), (1, "không đọc được repo"))
        no_push = repo(permissions={"push": False})
        rc, d = self.checks(fake=Fake({REPO_PATH: (no_push, "")}))
        self.assertEqual((rc, d["by_id"]["UP-03"]["level"]), (1, "FAIL"))
        rc, d = self.checks(fake=Fake({REPO_PATH: (repo(permissions=None), "")}))
        self.assertIn("không có quyền push", d["by_id"]["UP-03"]["detail"])

    def test_u04_admin_drift_is_agent_and_apply_backs_up_then_patches(self) -> None:
        fake = Fake(
            {REPO_PATH: (repo(delete_branch_on_merge=False, squash_merge_commit_title="COMMIT_OR_PR_TITLE"), "")}
        )
        _, d = self.checks(fake=fake)
        row = d["by_id"]["UP-04"]
        self.assertEqual((row["level"], row["who"], row["apply"]), ("WARN", "A", True))
        self.assertIn("delete_branch_on_merge=false", row["detail"])
        self.assertTrue(d["next"].endswith("up --apply --plan docs/autopilot/PLAN-a.md"))
        rc, _, err = self.up("--apply", "--mode", "auto", fake=fake)
        self.assertEqual(rc, 0)
        patch = [r for r in fake.runs if r[:2] == ["gh", "api"]]
        self.assertEqual(len(patch), 1)
        self.assertEqual(
            patch[0][-4:], ["-f", "squash_merge_commit_title=PR_TITLE", "-F", "delete_branch_on_merge=true"]
        )
        (backup,) = (self.base / ".autopilot" / "up").glob("github-before-*.json")
        saved = json.loads(backup.read_text(encoding="utf-8"))
        self.assertEqual(
            saved["before"], {"squash_merge_commit_title": "COMMIT_OR_PR_TITLE", "delete_branch_on_merge": False}
        )
        self.assertIn("✓ cài đặt merge", err)
        self.assertEqual(fake.runs[0][-3:], ["doctor", "--fix", "--offline"])

    def test_u05_non_admin_drift_is_human_and_never_patched(self) -> None:
        fake = Fake({REPO_PATH: (repo(admin=False, allow_merge_commit=True), "")})
        _, d = self.checks(fake=fake)
        self.assertEqual((d["by_id"]["UP-04"]["who"], d["by_id"]["UP-04"]["apply"]), ("H", False))
        self.up("--apply", fake=fake)
        self.assertFalse([r for r in fake.runs if r[0] == "gh"])
        self.assertFalse((self.base / ".autopilot" / "up").exists())

    def test_merge_fields_hidden_without_admin_are_unknown(self) -> None:
        hidden = {k: v for k, v in repo(admin=False).items() if k != "allow_rebase_merge"}
        _, d = self.checks(fake=Fake({REPO_PATH: (hidden, "")}))
        self.assertEqual(d["by_id"]["UP-04"]["level"], "UNK")
        self.assertIn("allow_rebase_merge", d["by_id"]["UP-04"]["detail"])

    def test_ruleset_states(self) -> None:
        _, d = self.checks()
        self.assertEqual(d["by_id"]["UP-05"]["level"], "OK")
        _, d = self.checks(fake=Fake({RULES_PATH: ([{"type": "deletion"}, "x"], "")}))
        self.assertEqual((d["by_id"]["UP-05"]["level"], d["by_id"]["UP-05"]["who"]), ("WARN", "H"))
        self.assertIn("admin-plan --script", d["by_id"]["UP-05"]["fix"])
        _, d = self.checks(fake=Fake({RULES_PATH: (None, "HTTP 403")}))
        self.assertEqual((d["by_id"]["UP-05"]["level"], d["by_id"]["UP-05"]["detail"]), ("UNK", "HTTP 403"))
        _, d = self.checks(fake=Fake({RULES_PATH: ({}, "")}))
        self.assertEqual(d["by_id"]["UP-05"]["detail"], "không đọc được ruleset")

    def test_u06_offline_touches_no_network(self) -> None:
        fake = Fake()
        with unittest.mock.patch.object(fake, "reach", side_effect=AssertionError("mạng")):
            _, d = self.checks("--offline", fake=fake)
        self.assertEqual({d["by_id"][i]["level"] for i in ("UP-03", "UP-04", "UP-05", "UP-06")}, {"UNK"})
        self.assertEqual(fake.gh_calls, [])

    def test_network_hosts_from_config(self) -> None:
        (self.base / "xt.yaml").write_text("up_hosts: api.github.com, pypi.org\n", encoding="utf-8")
        _, d = self.checks()
        self.assertEqual(d["by_id"]["UP-06"]["detail"], "api.github.com, pypi.org")
        _, d = self.checks(fake=Fake(unreachable="pypi.org"), env={"CLAUDE_CODE_REMOTE": "true"})
        self.assertEqual(
            (d["by_id"]["UP-06"]["who"], d["by_id"]["UP-06"]["detail"]), ("A", "không tới: pypi.org (proxy 403)")
        )
        self.assertIn("update_environment", d["by_id"]["UP-06"]["fix"])
        _, d = self.checks(fake=Fake(unreachable="pypi.org"))
        self.assertEqual(d["by_id"]["UP-06"]["who"], "H")


class LocalTest(UpCase):
    def test_tools_missing_old_python_or_shallow(self) -> None:
        with unittest.mock.patch.object(xt_up.shutil, "which", return_value=None):
            row = xt_up.check_tools(xt, self.base, (3, 12))
        self.assertEqual((row.level, row.detail), ("FAIL", "thiếu CPython ≥ 3.13 (đang 3.12), git, gh"))
        shallow = subprocess.CompletedProcess([], 0, "true\n", "")
        with unittest.mock.patch.object(xt, "_git", return_value=shallow):
            row = xt_up.check_tools(xt, self.base, (3, 13))
        self.assertEqual((row.level, row.who, row.fix), ("WARN", "A", "git fetch --unshallow --tags origin"))
        self.assertEqual(xt_up.check_tools(xt, self.base, (3, 13)).level, "OK")

    def test_u07_settings_problems_are_agent_fixes(self) -> None:
        self.settings({**SETTINGS, "permissions": {"defaultMode": "auto"}, "hooks": {"Stop": [1]}})
        _, d = self.checks()
        row = d["by_id"]["UP-07"]
        self.assertEqual((row["level"], row["who"]), ("WARN", "A"))
        self.assertEqual(row["detail"], "permissions.defaultMode: auto; thiếu hook SessionStart; thiếu hook PreToolUse")
        with unittest.mock.patch.object(xt, "addon", return_value=None):
            self.assertNotIn("defaultMode", xt_up.check_settings(xt, self.base).detail)
        (self.base / ".claude" / "settings.json").write_text("{", encoding="utf-8")
        rc, d = self.checks()
        self.assertEqual((rc, d["by_id"]["UP-07"]["level"]), (1, "FAIL"))

    def test_u12_low_tmp_fails_and_apply_cleans(self) -> None:
        fake = Fake(free=5)
        rc, d = self.checks(fake=fake)
        row = d["by_id"]["UP-08"]
        self.assertEqual((rc, row["level"], row["who"]), (1, "FAIL", "A"))
        self.assertTrue(row["fix"].endswith("tmp-clean"))
        self.up("--apply", fake=fake)
        self.assertIn("tmp-clean", [r[-1] for r in fake.runs])
        empty = xt_up.Probe(Fake().gh, Fake().reach, lambda path: (0, 0), Fake().run, {})
        self.assertEqual(xt_up.check_tmp(empty, "xt").detail.split()[-1], "0%")

    def test_u08_apply_with_plan_starts_loop_only_when_asked(self) -> None:
        fake = Fake()
        _, d = self.checks(fake=fake)
        self.assertEqual((d["by_id"]["UP-09"]["level"], d["by_id"]["UP-09"]["who"]), ("WARN", "A"))
        self.up("--apply", fake=fake)
        self.assertFalse([r for r in fake.runs if "init" in r])
        self.up("--apply", "--plan", "docs/autopilot/PLAN-a.md", fake=fake)
        self.assertEqual(fake.runs[-1][-5:], ["loop", "init", "--plan", "docs/autopilot/PLAN-a.md", "--single-session"])

    def test_u09_human_tasks_listed_last(self) -> None:
        rc, out, _ = self.up("--mode", "auto")
        self.assertEqual(rc, 0)
        self.assertIn("Việc người cuối kế hoạch (docs/autopilot/PLAN-a.md):\n  - T-002: khoá thật", out)
        self.assertIn("1 PLAN, 1 task tự làm, 1 việc người; gợi ý: docs/autopilot/PLAN-a.md", out)
        self.assertTrue(out.rstrip().splitlines()[-1].startswith("Bước kế: "))

    def test_no_plan_left_suggests_writing_one(self) -> None:
        (self.base / "docs" / "autopilot" / "PLAN-a.md").write_text(
            "# PLAN\n- [x] `T-001` a — Gate: `true`\n", encoding="utf-8"
        )
        _, d = self.checks("--mode", "auto")
        self.assertEqual(d["plan"], "")
        self.assertFalse(d["by_id"]["UP-09"]["apply"])
        self.assertTrue(d["next"].startswith("lập PLAN"))

    def test_live_loop_states(self) -> None:
        live = unittest.mock.patch.object(
            xt, "_live_loop", return_value="bắt đầu x, 0 vòng, PLAN docs/autopilot/PLAN-a.md"
        )
        with live, unittest.mock.patch.object(xt, "loop_verdict", return_value={"verdict": "blocked"}):
            _, d = self.checks("--mode", "auto")
        self.assertEqual((d["by_id"]["UP-09"]["detail"], d["by_id"]["UP-09"]["who"]), ("vòng BLOCKED", "H"))
        with live, unittest.mock.patch.object(xt, "loop_verdict", return_value={"verdict": "continue"}):
            with unittest.mock.patch.object(xt, "session_mismatch", return_value=True):
                _, d = self.checks("--mode", "auto")
            self.assertTrue(d["by_id"]["UP-09"]["fix"].endswith("loop attach"))
            _, d = self.checks("--mode", "auto")
        self.assertEqual(d["by_id"]["UP-09"]["level"], "OK")
        self.assertTrue(d["next"].endswith("loop status"))

    def test_u11_quota_resume_by_host(self) -> None:
        _, d = self.checks(env={"CLAUDE_CODE_REMOTE": "true"})
        self.assertEqual(d["by_id"]["UP-11"]["who"], "A")
        self.assertIn("send_later", d["by_id"]["UP-11"]["fix"])
        _, d = self.checks()
        self.assertEqual(d["by_id"]["UP-11"]["who"], "H")
        self.assertIn("Continue automatically", d["by_id"]["UP-11"]["fix"])


class BriefTest(UpCase):
    def test_u10_brief_fits_and_keeps_every_warn_fail(self) -> None:
        long = "x" * 300
        rows = [xt_up.Row(f"UP-0{i}", "FAIL" if i % 2 else "WARN", long, "H", long) for i in range(1, 10)]
        rows += [xt_up.Row("UP-10", "INFO", long), xt_up.Row("UP-11", "INFO", long, "A", long)]
        rep = xt_up.Report(rows, {}, {}, "P.md", [("T-1", long)], "")
        text = xt_up.render_brief(rep, "xt")
        self.assertLessEqual(len(text), xt_up.BRIEF_MAX)
        self.assertTrue(all(f"UP-0{i}" in text for i in range(1, 10)))
        self.assertNotIn("INFO", text)
        self.assertTrue(text.splitlines()[-1].startswith("Bước kế:"))
        rc, out, _ = self.up("--brief", "--mode", "auto")
        self.assertEqual(rc, 0)
        self.assertNotIn(" OK ", out)
        self.assertIn("Người cuối: T-002 — khoá thật", out)
        _, out, _ = self.up("--brief", "--offline", "--mode", "auto")
        self.assertIn("UNK  UP-03…UP-06: bỏ qua (--offline)", out)
        self.assertNotIn("UP-04", out)


class DefaultsTest(unittest.TestCase):
    def test_reach(self) -> None:
        self.assertEqual(xt_up.reach("bad host/x"), "tên host không hợp lệ")
        with unittest.mock.patch.object(xt_up.urllib.request, "urlopen") as urlopen:
            self.assertEqual(xt_up.reach("api.github.com"), "")
            urlopen.side_effect = urllib.error.HTTPError("u", 404, "nf", None, None)
            self.assertEqual(xt_up.reach("api.github.com"), "")
            urlopen.side_effect = urllib.error.URLError("Tunnel connection failed: 403")
            self.assertEqual(xt_up.reach("api.github.com"), "Tunnel connection failed: 403")
            urlopen.side_effect = TimeoutError("timed out")
            self.assertEqual(xt_up.reach("api.github.com"), "timed out")

    def test_gh_disk_and_run(self) -> None:
        call = xt_up._gh_call(xt)
        with unittest.mock.patch.object(xt, "_gh_api_once", return_value=[{"a": 1}]) as once:
            self.assertEqual(call("repos/{owner}/{repo}"), ({"a": 1}, ""))
            self.assertEqual(once.call_args.args, ("repos/{owner}/{repo}", xt_up.GH_UP_TIMEOUT))
            once.return_value = []
            self.assertEqual(call("p"), (None, ""))
            once.side_effect = xt.PrInputError("gh api p lỗi: 401")
            self.assertEqual(call("p"), (None, "gh api p lỗi: 401"))
        free, total = xt_up.disk(tempfile.gettempdir())
        self.assertLessEqual(free, total)
        probe = xt_up.default_probe(xt, Path(tempfile.gettempdir()))
        self.assertEqual(probe.run([sys.executable, "-c", "raise SystemExit(3)"]), 3)

    def test_cli_wired_into_xt(self) -> None:
        with tempfile.TemporaryDirectory() as base, unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": base}):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = xt.main(["up", "--offline", "--json", "--mode", "auto"])
        self.assertEqual(rc, 1)  # dự án trống: thiếu .claude/settings.json → UP-07 FAIL
        self.assertEqual(json.loads(out.getvalue())["checks"][6]["id"], "UP-07")


if __name__ == "__main__":
    unittest.main()
