"""T-5756…T-5759 (SPEC-session-check, ADR-0172): `xt_session` — SC-01…SC-09, khối luật lõi, chống dừng sớm, nối `xt.py`;
payload, môi trường, HOME và cảnh báo sandbox luôn giả.

Ca chấp nhận SC-S01 (phiên đúng cấu hình), SC-S02 (model do người dùng chọn), SC-S03 (payload thiếu trường), SC-S04
(settings lệch), SC-S05 (việc chờ lỗi thời) và SC-S07 (hồ sơ sai) dùng hồ sơ mẫu và bảng bậc thật của khung.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt
import xt_session
from xt_session import FAIL, OK, UNK, WARN, Ctx, ProfileError, Result

HARNESS = ROOT / "framework" / "templates" / "harness"
TIERS_DOC = json.loads((HARNESS / "model-tiers.json").read_text(encoding="utf-8"))
PROFILE_DOC = json.loads((HARNESS / "session-profile.json").read_text(encoding="utf-8"))
TABLE = xt_session.tier_table(TIERS_DOC)
assert TABLE is not None
PROFILE = xt_session.parse_profile(PROFILE_DOC, TABLE)
GOOD = {
    "model": "claude-opus-5-5",
    "effort": {"level": "high"},
    "permission_mode": "auto",
    "session_title": "X — feat/a",
}
YAML = {"merge_autonomy": "L4", "commit_gate": "fast"}
HOOKS: dict[str, Any] = {h: [{"hooks": []}] for h in PROFILE_DOC["settings"]["required_hooks"]}
LOADER_CMD = {"type": "command", "command": 'bash "${CLAUDE_PROJECT_DIR}/.claude/hooks/session-start.sh"'}
HOOKS["SessionStart"] = [{"hooks": [LOADER_CMD]}]
SETTINGS = {".claude/settings.json": {"env": {"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1"}, "hooks": HOOKS}}


def ctx(**kw: Any) -> Ctx:
    base: dict[str, Any] = {
        "profile": PROFILE,
        "tiers": TABLE,
        "payload": dict(GOOD),
        "repo": "X",
        "branch": "feat/a",
        "xt_yaml": YAML,
        "settings": SETTINGS,
        "waiting": [],
        "sandbox": [],
        "today": "2026-12-19",
        "free_tmp": lambda: 0.5,
        "which": lambda name: None,
    }
    base.update(kw)
    return Ctx(**base)


def profile(**changes: Any) -> dict[str, Any]:
    doc = copy.deepcopy(PROFILE_DOC)
    doc.update(changes)
    return doc


class Acceptance(unittest.TestCase):
    def test_s01_all_ok_within_budget(self) -> None:
        results = xt_session.run_all(ctx())
        self.assertEqual([r.level for r in results], [OK] * 9)
        ids = ["SC-01", "SC-02", "SC-03", "SC-04", "SC-05", "SC-06", "SC-07", "SC-08", "SC-09"]
        self.assertEqual([r.id for r in results], ids)
        self.assertLessEqual(len(xt_session.render(results)), xt_session.BUDGET)
        self.assertEqual(xt_session.exit_code(results, strict=True), 0)

    def test_s02_any_tier_is_ok_even_strict(self) -> None:
        for model in ("claude-fable-5-2", "claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "gpt-6.2-astra"):
            with self.subTest(model=model):
                res = xt_session.sc01(ctx(payload={"model": model}))
                self.assertEqual(res.level, OK)
                results = [res]
                self.assertEqual(xt_session.exit_code(results, strict=True), 0)
        self.assertIn("khuyến nghị top-2", xt_session.sc01(ctx(payload={"model": "claude-opus-5-5"})).fix)
        self.assertIn("đúng khuyến nghị", xt_session.sc01(ctx(payload={"model": "claude-sonnet-5-5"})).reason)

    def test_s03_missing_fields_are_unk(self) -> None:
        results = xt_session.run_all(ctx(payload={"session_title": "X — feat/a"}))
        self.assertEqual({r.id: r.level for r in results}["SC-01"], UNK)
        self.assertEqual({r.id: r.level for r in results}["SC-02"], UNK)
        self.assertEqual({r.id: r.level for r in results}["SC-03"], UNK)
        self.assertTrue(all(r.fix for r in results if r.level == UNK))
        self.assertEqual(xt_session.exit_code(results, strict=True), 0)

    def test_s04_settings_default_mode(self) -> None:
        bad = {".claude/settings.json": {**SETTINGS[".claude/settings.json"], "permissions": {"defaultMode": "auto"}}}
        res = xt_session.sc05(ctx(settings=bad))
        self.assertEqual((res.level, res.who), (WARN, "A"))
        self.assertIn(".claude/settings.json: có defaultMode", res.reason)
        self.assertIn("SESSION-SETUP.md §3", res.fix)

    def test_s05_stale_tmp_full(self) -> None:
        res = xt_session.sc07(ctx(waiting=[("T-9", "/tmp đầy (ENOSPC) khi chạy cổng")], free_tmp=lambda: 0.4))
        self.assertEqual((res.level, res.who), (WARN, "H"))  # D-896: gỡ chặn của chính agent là việc của người
        self.assertIn("T-9: thư mục tạm nay còn 40%", res.reason)
        self.assertIn('loop resolve --task T-9 --reason "thư mục tạm nay còn 40%"', res.fix)

    def test_s07_unknown_key_or_tier(self) -> None:
        with self.assertRaisesRegex(ProfileError, "khoá lạ extra"):
            xt_session.parse_profile(profile(extra=1), TABLE)
        main = dict(PROFILE_DOC["main"], recommended=["top-3"])
        with self.assertRaisesRegex(ProfileError, "top-3"):
            xt_session.parse_profile(profile(main=main), TABLE)


class ProfileParsing(unittest.TestCase):
    def bad(self, pattern: str, doc: Any, tiers: Any = TABLE) -> None:
        with self.assertRaisesRegex(ProfileError, pattern):
            xt_session.parse_profile(doc, tiers)

    def test_template_profile(self) -> None:
        self.assertEqual(PROFILE.recommended, ("top-2",))
        self.assertEqual(PROFILE.effort_max, "xhigh")
        self.assertIn("forbid_env", PROFILE.settings)
        self.assertLessEqual(len(PROFILE.core_rules), xt_session.MAX_CORE_RULES)

    def test_top_level(self) -> None:
        self.bad("phải là object", [])
        doc = profile()
        del doc["xt_yaml"]
        self.bad("thiếu khoá xt_yaml", doc)
        doc = profile()
        del doc["note"]
        self.assertEqual(xt_session.parse_profile(doc, TABLE).recommended, ("top-2",))
        self.bad("schema", profile(schema=2))

    def test_main(self) -> None:
        self.bad("main: phải là object", profile(main="x"))
        self.bad("main.recommended", profile(main=dict(PROFILE_DOC["main"], recommended="top-2")))
        self.bad("main.recommended", profile(main=dict(PROFILE_DOC["main"], recommended=[""])))
        self.bad("effort_max", profile(main=dict(PROFILE_DOC["main"], effort_max="ultra")))
        self.bad("permission_modes", profile(main=dict(PROFILE_DOC["main"], permission_modes=[1])))
        loose = xt_session.parse_profile(profile(main=dict(PROFILE_DOC["main"], recommended=["any"])), None)
        self.assertEqual(loose.recommended, ("any",))  # bảng bậc vắng: không kiểm tên bậc, SC-01 báo UNK

    def test_name_pattern(self) -> None:
        self.bad("name_pattern: phải là chuỗi", profile(name_pattern=""))
        self.bad("KeyError", profile(name_pattern="{repo} {user}"))
        self.bad("IndexError", profile(name_pattern="{0}"))
        self.bad("ValueError", profile(name_pattern="{repo"))

    def test_settings(self) -> None:
        settings = dict(PROFILE_DOC["settings"])
        del settings["forbid_env"]
        self.assertNotIn("forbid_env", xt_session.parse_profile(profile(settings=settings), TABLE).settings)
        self.bad("settings.env", profile(settings=dict(settings, env={"A": 1})))
        self.bad("settings.required_hooks", profile(settings=dict(settings, required_hooks="Stop")))
        self.bad("settings: khoá lạ ask", profile(settings=dict(settings, ask=[])))

    def test_xt_yaml_and_rules(self) -> None:
        self.bad("xt_yaml", profile(xt_yaml=["merge_autonomy"]))
        self.bad("core_rules: tối đa", profile(core_rules=["r"] * 9))
        self.bad("core_rules", profile(core_rules="r"))

    def test_accepted(self) -> None:
        self.bad("accepted: phải là danh sách", profile(accepted={}))
        self.bad(r"accepted\[0\]: phải là object", profile(accepted=["SC-09"]))
        self.bad(r"accepted\[0\]: thiếu khoá until", profile(accepted=[{"id": "SC-09"}]))
        for bad_day in ("mai", "2026-99-99", "2026-02-30", "20261219", "2026-W51-1"):  # D-898 (d): ngày lịch thật
            self.bad(r"accepted\[0\].until: phải là ngày thật", profile(accepted=[{"id": "SC-09", "until": bad_day}]))
        self.bad(r"accepted\[0\]: phải là object chuỗi", profile(accepted=[{"id": 9, "until": "2027-01-01"}]))
        ok = xt_session.parse_profile(profile(accepted=[{"id": "SC-09", "until": "2027-01-01"}]), TABLE)
        self.assertEqual(ok.accepted[0]["until"], "2027-01-01")
        full = {"id": "SC-09", "reason": "socat chưa cài", "until": "2027-01-01"}
        self.assertEqual(
            xt_session.parse_profile(profile(accepted=[full]), TABLE).accepted[0]["reason"], "socat chưa cài"
        )

    def test_read_json(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-sc-") as d:
            good = Path(d, "p.json")
            good.write_text('{"schema": 1}', encoding="utf-8")
            self.assertEqual(xt_session.read_json(good), {"schema": 1})
            broken = Path(d, "b.json")
            broken.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ProfileError, "b.json: không đọc được"):
                xt_session.read_json(broken)
            with self.assertRaisesRegex(ProfileError, "FileNotFoundError"):
                xt_session.read_json(Path(d, "vắng.json"))
            raw = Path(d, "r.json")
            raw.write_bytes(b"\xff\xfe")
            with self.assertRaisesRegex(ProfileError, "UnicodeDecodeError"):
                xt_session.read_json(raw)


class Tiers(unittest.TestCase):
    def test_table(self) -> None:
        self.assertIsNone(xt_session.tier_table([]))
        self.assertIsNone(xt_session.tier_table({}))
        assert TABLE is not None
        self.assertEqual(TABLE.names, ("bottom", "top-2", "top-1", "top"))
        self.assertEqual(TABLE.models["opus"], "top-1")
        self.assertEqual(TABLE.models["claude-opus-5-5"], "top-1")
        self.assertEqual(TABLE.models["gpt-6.1-terra"], "top-2")

    def test_tier_of(self) -> None:
        assert TABLE is not None
        cases = {
            "claude-opus-5-5": "top-1",
            "claude-opus-5-5[1m]": "top-1",
            "anthropic/claude-sonnet-5-5": "top-2",
            "claude-haiku-5-5-20261201": "bottom",
            "Opus 5.5": "top-1",
            "sonnet": "top-2",
            "GPT-6.2-astra": "top",
            "gpt-6-luna-2026-11-01": "bottom",
        }
        for name, tier in cases.items():
            with self.subTest(name=name):
                self.assertEqual(xt_session.tier_of(name, TABLE), tier)
        self.assertIsNone(xt_session.tier_of("mythos-1", TABLE))
        self.assertIsNone(xt_session.tier_of("opusx", TABLE))


class Sc01(unittest.TestCase):
    def test_model_name(self) -> None:
        self.assertEqual(
            xt_session.model_name({"model": {"id": "claude-opus-5-5", "display_name": "Opus"}}), "claude-opus-5-5"
        )
        self.assertEqual(xt_session.model_name({"model": {"display_name": "Opus 5.5"}}), "Opus 5.5")
        self.assertEqual(xt_session.model_name({"model": " sonnet "}), "sonnet")
        self.assertEqual(xt_session.model_name({"model": 5}), "")
        self.assertEqual(xt_session.model_name({}), "")

    def test_levels_never_warn(self) -> None:
        self.assertEqual(xt_session.sc01(ctx(payload={})).level, UNK)
        no_table = xt_session.sc01(ctx(tiers=None))
        self.assertEqual((no_table.level, no_table.who), (UNK, "H"))
        self.assertIn("model-tiers.json", no_table.reason)
        odd = xt_session.sc01(ctx(payload={"model": "mythos-1"}))
        self.assertEqual(odd.level, OK)
        self.assertIn("không có trong model-tiers.json", odd.reason)
        self.assertIn("khuyến nghị top-2", odd.fix)
        long = xt_session.sc01(ctx(payload={"model": "m" * 500}))
        self.assertLess(len(long.reason), 120)


class Sc02(unittest.TestCase):
    def test_sources(self) -> None:
        self.assertEqual(xt_session.effort_of(ctx(payload={"effort": {"level": " XHigh "}})), "xhigh")
        self.assertEqual(xt_session.effort_of(ctx(payload={"effort": "low"})), "low")
        env = {"CLAUDE_EFFORT": " ", "CLAUDE_CODE_EFFORT_LEVEL": "max"}
        self.assertEqual(xt_session.effort_of(ctx(payload={"effort": {"level": ""}}, env=env)), "max")
        self.assertEqual(xt_session.effort_of(ctx(payload={}, env={"CLAUDE_EFFORT": "medium"})), "medium")
        self.assertEqual(xt_session.effort_of(ctx(payload={"effort": {"level": 3}})), "")

    def test_levels(self) -> None:
        self.assertEqual(xt_session.sc02(ctx(payload={})).level, UNK)
        odd = xt_session.sc02(ctx(payload={"effort": "ultra"}))
        self.assertEqual(odd.level, UNK)
        self.assertIn("ultra", odd.reason)
        over = xt_session.sc02(ctx(payload={"effort": "max"}))
        self.assertEqual((over.level, over.who, over.fix), (WARN, "H", "`/effort xhigh`"))
        self.assertEqual(xt_session.sc02(ctx(payload={"effort": "xhigh"})).level, OK)


class Sc03(unittest.TestCase):
    def test_levels(self) -> None:
        self.assertEqual(xt_session.sc03(ctx(payload={"permission_mode": ""})).level, UNK)
        self.assertEqual(xt_session.sc03(ctx(payload={"permission_mode": 1})).level, UNK)
        self.assertEqual(xt_session.sc03(ctx(payload={"permission_mode": "plan"})).level, OK)
        res = xt_session.sc03(ctx(payload={"permission_mode": "default"}))
        self.assertEqual((res.level, res.who), (WARN, "H"))
        self.assertIn("--permission-mode auto", res.fix)


class Sc04(unittest.TestCase):
    def test_unknown(self) -> None:
        self.assertEqual(xt_session.sc04(ctx(branch="")).level, UNK)
        self.assertEqual(xt_session.sc04(ctx(repo="")).level, UNK)
        self.assertEqual(xt_session.sc04(ctx(payload={})).level, UNK)

    def test_match_and_who(self) -> None:
        self.assertEqual((xt_session.sc04(ctx()).level, xt_session.sc04(ctx()).who), (OK, "H"))
        cloud = xt_session.sc04(ctx(env={"CLAUDE_CODE_REMOTE": "true"}))
        self.assertEqual((cloud.level, cloud.who), (OK, "A"))

    def test_mismatch(self) -> None:
        cli = xt_session.sc04(ctx(payload={"session_title": "khác"}))
        self.assertEqual((cli.level, cli.who, cli.fix), (WARN, "H", "`/rename X — feat/a`"))
        cloud = xt_session.sc04(ctx(payload={"session_title": " "}, env={"CLAUDE_CODE_REMOTE": "TRUE"}))
        self.assertEqual((cloud.level, cloud.who), (WARN, "A"))
        self.assertIn("(trống)", cloud.reason)
        self.assertIn('set_session_title "X — feat/a"', cloud.fix)
        self.assertIn("(trống)", xt_session.sc04(ctx(payload={"session_title": None})).reason)


class Sc06(unittest.TestCase):
    def test_levels(self) -> None:
        self.assertEqual(xt_session.sc06(ctx(xt_yaml=None)).level, UNK)
        self.assertEqual(xt_session.sc06(ctx()).level, OK)
        lower = xt_session.sc06(ctx(xt_yaml={"merge_autonomy": "L3"}))
        self.assertEqual((lower.level, lower.who), (WARN, "H"))  # D-898 (g): mức tự chủ là lựa chọn của chủ
        self.assertIn("merge_autonomy: L3 ≠ L4", lower.reason)
        self.assertEqual(lower.fix, "chủ dự án chọn merge_autonomy ở xt.yaml (L4 cần phê duyệt quản trị)")
        self.assertNotIn("Edit", lower.fix)
        both = xt_session.parse_profile(profile(xt_yaml={"merge_autonomy": "L4", "commit_gate": "fast"}), TABLE)
        mixed = xt_session.sc06(ctx(profile=both, xt_yaml={"commit_gate": "full"}))
        self.assertEqual(mixed.who, "H")
        self.assertTrue(mixed.fix.endswith("; khoá khác: Edit xt.yaml theo hồ sơ"))
        gate = xt_session.sc06(ctx(profile=both, xt_yaml={"merge_autonomy": "L4", "commit_gate": "full"}))
        self.assertEqual((gate.who, gate.fix), ("A", "Edit xt.yaml theo hồ sơ"))  # khoá khác: agent sửa
        only_gate = xt_session.parse_profile(profile(xt_yaml={"commit_gate": "fast"}), TABLE)
        self.assertEqual(xt_session.sc06(ctx(profile=only_gate, xt_yaml={})).who, "A")
        self.assertIn("(vắng)", xt_session.sc06(ctx(xt_yaml={})).reason)


class Output(unittest.TestCase):
    def test_result_dict_and_line(self) -> None:
        r = Result("SC-02", WARN, "H", "lý do", "sửa")
        self.assertEqual(r.as_dict(), {"id": "SC-02", "level": WARN, "who": "H", "reason": "lý do", "fix": "sửa"})
        self.assertEqual(r.line(), "SC-02 WARN [H] lý do → sửa")
        self.assertEqual(Result("SC-01", OK, "H", "x").line(), "SC-01 OK [H] x")

    def test_render_drops_ok_first(self) -> None:
        results = [Result(f"SC-0{i}", OK, "H", "o" * 50) for i in range(4)] + [Result("SC-06", WARN, "A", "w" * 50)]
        full = xt_session.render(results)
        self.assertEqual(full.count("\n"), 5)
        cut = xt_session.render(results, budget=200)
        self.assertLessEqual(len(cut), 200)
        self.assertIn("SC-06 WARN", cut)
        self.assertIn("SC-00 OK", cut)  # bỏ từ cuối, chỉ đủ để vừa
        tight = xt_session.render(results, budget=10)
        self.assertNotIn(" OK ", tight)
        self.assertIn("SC-06 WARN", tight)  # WARN/FAIL không bao giờ bị cắt

    def test_exit_code(self) -> None:
        bad = [Result("SC-05", FAIL, "A", "x")]
        self.assertEqual(xt_session.exit_code(bad, strict=True), 1)
        self.assertEqual(xt_session.exit_code(bad, strict=False), 0)
        self.assertEqual(xt_session.exit_code([Result("SC-02", WARN, "H", "x")], strict=True), 0)

    def test_explain_matches_checks(self) -> None:
        self.assertEqual(list(xt_session.EXPLAIN), list(xt_session.CHECKS))

    def test_concurrent_runs_are_independent(self) -> None:
        out: dict[int, list[str]] = {}

        def work(i: int) -> None:
            payload = dict(GOOD, effort="max" if i % 2 else "low")
            out[i] = [r.level for r in xt_session.run_all(ctx(payload=payload))]

        threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for i, levels in out.items():
            self.assertEqual(levels[1], WARN if i % 2 else OK)


class Sc05(unittest.TestCase):
    def test_unknown(self) -> None:
        self.assertEqual(xt_session.sc05(ctx(settings=None)).reason, "chưa đọc settings")
        res = xt_session.sc05(ctx(settings=None, settings_error="x.json: hỏng"))
        self.assertEqual((res.level, res.reason), (UNK, "x.json: hỏng"))
        self.assertEqual(xt_session.sc05(ctx(settings={})).level, UNK)

    def test_gaps(self) -> None:
        local = {"env": {"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": 2, "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"}}
        res = xt_session.sc05(ctx(settings={**SETTINGS, ".claude/settings.local.json": local}))
        self.assertEqual(res.level, WARN)
        self.assertIn("settings.local.json: env có CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS", res.reason)
        self.assertIn("env CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH = 2 ≠ 1", res.reason)  # tệp sau đè tệp trước
        odd = {"a.json": {"env": "x", "hooks": [], "permissions": [], "defaultMode": "auto"}}
        res = xt_session.sc05(ctx(settings=odd))
        self.assertEqual((res.level, res.who), (FAIL, "A"))  # thiếu hook bắt buộc → FAIL (SPEC §2.4)
        self.assertIn("thiếu hook SessionStart", res.reason)
        self.assertIn("a.json: có defaultMode", res.reason)
        self.assertIn("(vắng) ≠ 1", res.reason)
        self.assertLessEqual(len(res.reason), 300)
        spec = dict(PROFILE.settings)
        del spec["forbid_env"]
        self.assertEqual(xt_session.settings_gaps(SETTINGS, spec), ([], []))

    def test_empty_or_disabled_hooks(self) -> None:
        # D-898 (c): sự kiện có danh sách rỗng không tính là có hook; `disableAllHooks` (khoá cấm của hồ sơ mẫu) → FAIL.
        main = SETTINGS[".claude/settings.json"]
        empty = {".claude/settings.json": {**main, "hooks": {**HOOKS, "PreToolUse": []}}}
        res = xt_session.sc05(ctx(settings=empty))
        self.assertEqual((res.level, res.reason), (FAIL, "thiếu hook PreToolUse"))
        off = {**SETTINGS, ".claude/settings.local.json": {"disableAllHooks": True}}
        res = xt_session.sc05(ctx(settings=off))
        self.assertEqual(res.level, FAIL)
        self.assertIn("thiếu hook SessionStart", res.reason)
        self.assertIn(".claude/settings.local.json: có disableAllHooks", res.reason)
        res = xt_session.sc05(ctx(settings={**SETTINGS, ".claude/settings.local.json": {"disableAllHooks": False}}))
        self.assertEqual((res.level, res.reason), (WARN, ".claude/settings.local.json: có disableAllHooks"))


class Sc07(unittest.TestCase):
    def test_levels(self) -> None:
        self.assertEqual(xt_session.sc07(ctx(waiting=None)).level, UNK)
        self.assertEqual(xt_session.sc07(ctx()).reason, "0 việc chờ, không việc nào lỗi thời")
        still = ctx(waiting=[("T-1", "No space left on device"), ("T-2", "chờ chủ cấp khoá")], free_tmp=lambda: 0.05)
        self.assertEqual(xt_session.sc07(still).level, OK)
        self.assertEqual(xt_session.sc07(ctx(waiting=[("T-1", "disk full")], free_tmp=lambda: None)).level, OK)

    def test_tool_and_whole_loop(self) -> None:
        found = {"bwrap": "/usr/bin/bwrap"}
        rows = [("", "thiếu `bubblewrap`, sandbox không chạy"), ("T-3", "missing socat"), ("T-4", "thiếu gh")]
        res = xt_session.sc07(ctx(waiting=rows, which=found.get))
        self.assertEqual(res.level, WARN)
        self.assertIn("cả vòng: bubblewrap nay đã có", res.reason)
        self.assertNotIn("T-3", res.reason)  # socat vẫn thiếu: điều kiện còn đúng
        self.assertIn('`python3 scripts/xt.py loop unblock --reason "bubblewrap nay đã có"`', res.fix)

    def test_condition_over(self) -> None:
        c = ctx(free_tmp=lambda: 0.1, which=lambda n: "/bin/" + n)
        self.assertEqual(xt_session.condition_over("ENOSPC khi ghi /tmp/xt-a", c), "thư mục tạm nay còn 10%")
        self.assertEqual(xt_session.condition_over("Đĩa tạm đầy", c), "thư mục tạm nay còn 10%")
        self.assertEqual(xt_session.condition_over("tmpfs full", c), "thư mục tạm nay còn 10%")
        self.assertEqual(xt_session.condition_over("chưa cài shellcheck", c), "shellcheck nay đã có")
        self.assertEqual(xt_session.condition_over("thiếu gh.", c), "gh nay đã có")
        self.assertEqual(xt_session.condition_over("thiếu gh\nthử lại", c), "gh nay đã có")
        self.assertEqual(xt_session.condition_over("thiếu ghost", c), "")
        self.assertEqual(xt_session.condition_over("", c), "")
        self.assertEqual(xt_session.reopen_cmd("x", "T" * 90, "w"), f'`x loop resolve --task {"T" * 40} --reason "w"`')

    def test_needs_human_never_stale(self) -> None:
        # D-898 (b): thiếu quyền/đăng nhập không phải thiếu công cụ; đĩa khác /tmp không kiểm bằng thư mục tạm.
        c = ctx(free_tmp=lambda: 0.9, which=lambda n: "/bin/" + n)
        for reason in (
            "thiếu gh token có quyền admin — chủ cấp",
            "missing gh auth",
            "thiếu gh: cần đăng nhập",
            "thiếu gh nên chưa mở PR",
            "đĩa /home đầy",
            "disk full",
            "ENOSPC",
            "No space left on device",
        ):
            self.assertEqual(xt_session.condition_over(reason, c), "", reason)

    def test_line_length_capped(self) -> None:
        rows = [(f"T-{i:03d}" + "x" * 60, "ENOSPC ở /tmp") for i in range(40)]
        res = xt_session.sc07(ctx(waiting=rows, xt="p" * 300))
        self.assertIn("; +37 việc", res.reason)
        self.assertEqual(res.fix.count("loop resolve"), 3)
        self.assertTrue(res.fix.endswith(f"`{'p' * 80} loop status`"))
        self.assertLess(len(res.line()), 1000)
        two = xt_session.sc07(ctx(waiting=rows[:2]))
        self.assertNotIn("+", two.reason)
        self.assertNotIn("loop status", two.fix)


class Sc08(unittest.TestCase):
    """T-5758 (SPEC §2.2 SC-08, §2.3): khối luật lõi và việc SessionStart nạp lại nó sau `resume`/`compact`."""

    @staticmethod
    def settings(*entries: Any) -> dict[str, Any]:
        return {".claude/settings.json": {"hooks": {"SessionStart": list(entries)}}}

    def test_levels(self) -> None:
        res = xt_session.sc08(ctx())
        self.assertEqual(
            (res.level, res.who, res.reason), (OK, "A", "SessionStart nạp lại khối luật lõi sau resume, compact")
        )
        loaded = ctx(payload={"source": "resume"}, core_loaded=True)
        self.assertEqual(xt_session.sc08(loaded).reason, "khối luật lõi đã nạp lại sau resume")
        self.assertEqual(xt_session.sc08(ctx(payload={"source": "startup"}, core_loaded=True)).level, OK)
        empty = xt_session.parse_profile(profile(core_rules=[]), TABLE)
        self.assertEqual(
            (xt_session.sc08(ctx(profile=empty)).level, xt_session.sc08(ctx(profile=empty)).who), (WARN, "A")
        )
        self.assertEqual(xt_session.sc08(ctx(settings=None)).level, UNK)
        self.assertEqual(xt_session.sc08(ctx(settings={})).reason, "không thấy .claude/settings*.json")
        self.assertEqual(xt_session.sc08(ctx(settings=None, settings_error="hỏng")).reason, "hỏng")

    def test_pending_hook_is_not_ok(self) -> None:
        """AUD-HAR-1065: hook loader đang chạy là bản cũ khi còn `.xtemplates-new` chưa gộp → WARN [H], không OK."""
        res = xt_session.sc08(ctx(pending_hooks=["session-start.sh.xtemplates-new"]))
        self.assertEqual((res.level, res.who), (WARN, "H"))
        self.assertIn("session-start.sh.xtemplates-new", res.reason)
        self.assertIn("gộp", res.fix)
        self.assertEqual(xt_session.sc08(ctx(pending_hooks=[])).level, OK)

    def test_matchers(self) -> None:
        def level(*entries: Any) -> str:
            return xt_session.sc08(ctx(settings=self.settings(*entries))).level

        for matcher in (None, "", "*", "startup|resume|clear|compact", "resume|compact", ".*"):
            entry = {"hooks": [LOADER_CMD]} if matcher is None else {"matcher": matcher, "hooks": [LOADER_CMD]}
            self.assertEqual(level(entry), OK, matcher)
        res = xt_session.sc08(ctx(settings=self.settings({"matcher": "startup", "hooks": [LOADER_CMD]})))
        self.assertEqual((res.level, res.who), (WARN, "A"))
        self.assertIn("khi resume, compact", res.reason)
        self.assertIn("không matcher", res.fix)
        split = ({"matcher": "resume", "hooks": [LOADER_CMD]}, {"matcher": "compact", "hooks": [LOADER_CMD]})
        self.assertEqual(level(*split), OK)  # hai mục cộng lại phủ đủ
        other = {"type": "command", "command": "bash khác.sh"}
        bad = ({"matcher": "(", "hooks": [LOADER_CMD]}, {"hooks": [other]}, {"hooks": "x"}, "x", {"hooks": ["x"]})
        for entry in bad:  # regex hỏng, lệnh khác, kiểu sai → không tính là nạp
            self.assertEqual(level(entry), WARN, entry)
        self.assertEqual(level({"matcher": 3, "hooks": [LOADER_CMD]}), WARN)
        for objs in ({".claude/settings.json": {}}, {".claude/settings.json": {"hooks": {"SessionStart": {}}}}):
            self.assertEqual(xt_session.loader_matchers(objs), [])

    def test_core_block(self) -> None:
        block = xt_session.core_block(ctx())
        lines = block.splitlines()
        self.assertEqual(lines[0], "===== Luật lõi (merge_autonomy L4 ở xt.yaml; nguồn session-profile.json) =====")
        self.assertEqual(lines[1:], [f"- {r}" for r in PROFILE.core_rules])
        self.assertLessEqual(len(lines) - 1, xt_session.MAX_CORE_RULES)
        self.assertLessEqual(len(block), xt_session.CORE_BUDGET)
        self.assertIn("merge_autonomy chưa đọc được", xt_session.core_block(ctx(xt_yaml=None)))
        self.assertIn("merge_autonomy chưa đọc được", xt_session.core_block(ctx(xt_yaml={})))
        long = xt_session.parse_profile(profile(core_rules=["ễ" * 500] * 8), TABLE)
        cut = xt_session.core_block(ctx(profile=long))
        self.assertEqual(cut.count("\n- "), 2)  # dòng nguyên vẹn, trong ngân sách
        self.assertLessEqual(len(cut), xt_session.CORE_BUDGET)
        huge = xt_session.parse_profile(profile(core_rules=["x" * 2000]), TABLE)
        self.assertEqual(xt_session.core_block(ctx(profile=huge)), "")
        self.assertEqual(
            xt_session.core_block(ctx(profile=xt_session.parse_profile(profile(core_rules=[]), TABLE))), ""
        )


class Sc09(unittest.TestCase):
    MSG = "không thấy sandbox (Claude `sandbox.enabled`) — guard không chặn tiến trình con"

    def accepted(self, *until: str) -> xt_session.Profile:
        rows = [{"id": "SC-09", "until": u} for u in until] + [{"id": "SC-05", "until": "2099-01-01"}]
        return xt_session.parse_profile(profile(accepted=rows), TABLE)

    def test_levels(self) -> None:
        self.assertEqual(xt_session.sc09(ctx(sandbox=None)).level, UNK)
        self.assertEqual(xt_session.sc09(ctx()).level, OK)
        bare = xt_session.sc09(ctx(sandbox=[self.MSG]))
        self.assertEqual((bare.level, bare.who), (WARN, "H"))
        self.assertEqual(bare.reason, "không thấy sandbox (Claude `sandbox.enabled`)")
        ok = xt_session.sc09(ctx(sandbox=[self.MSG], profile=self.accepted("2026-12-01", "2026-12-19")))
        self.assertEqual(
            (ok.level, ok.reason), (OK, "cảnh báo sandbox đã chấp nhận đến 2026-12-19")
        )  # hạn tính cả ngày
        old = xt_session.sc09(ctx(sandbox=[self.MSG], profile=self.accepted("2026-12-18")))
        self.assertEqual(old.level, WARN)
        self.assertTrue(old.reason.startswith("chấp nhận hết hạn 2026-12-18: không thấy sandbox"))
        self.assertIn("accepted[]", old.fix)

    def test_until_ceiling(self) -> None:
        # D-898 (d): hạn quá ACCEPT_MAX_DAYS kể từ hôm nay không tính (vd 9999-12-31 là ngày thật nhưng vô hạn).
        edge = xt_session.sc09(ctx(sandbox=[self.MSG], profile=self.accepted("2027-03-19")))  # đúng 90 ngày
        self.assertEqual(edge.level, OK)
        for far in ("2027-03-20", "9999-12-31"):
            res = xt_session.sc09(ctx(sandbox=[self.MSG], profile=self.accepted(far)))
            self.assertEqual(res.level, WARN, far)
            self.assertTrue(res.reason.startswith(f"hạn chấp nhận {far} quá 90 ngày, không tính: "), res.reason)
        self.assertEqual(xt_session._days("hỏng", "2027-01-01"), 0)

    def test_defaults(self) -> None:
        self.assertRegex(xt_session.today_utc(), r"\A\d{4}-\d{2}-\d{2}\Z")
        free = xt_session.tmp_free()
        self.assertTrue(free is None or 0 <= free <= 1)
        with unittest.mock.patch.object(xt_session.shutil, "disk_usage", side_effect=OSError("x")):
            self.assertIsNone(xt_session.tmp_free())
        zero = types.SimpleNamespace(total=0, used=0, free=0)
        with unittest.mock.patch.object(xt_session.shutil, "disk_usage", return_value=zero):
            self.assertIsNone(xt_session.tmp_free())


class Wiring(unittest.TestCase):
    """T-5757: `xt.py session-check`, `doctor`, `--hook`; repo tạm, HOME tạm, sandbox của doctor giả (không phụ thuộc máy)."""

    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-sc-")))
        env = {"HOME": str(self.base), "CLAUDE_PROJECT_DIR": str(self.base), "CLAUDE_EFFORT": "high"}
        self.enterContext(unittest.mock.patch.dict(os.environ, env))
        self.enterContext(unittest.mock.patch.object(xt, "_doctor_sandbox", lambda base: []))
        (self.base / ".claude").mkdir()
        self.write(".claude/settings.json", SETTINGS[".claude/settings.json"])
        (self.base / "xt.yaml").write_text("merge_autonomy: L4\n", encoding="utf-8")

    def write(self, rel: str, obj: Any) -> None:
        (self.base / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.base / rel).write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")

    def cli(self, *argv: str, stdin: str = "") -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            unittest.mock.patch.object(sys, "stdin", io.StringIO(stdin)),
        ):
            code = xt.main(["session-check", *argv])
        return code, out.getvalue(), err.getvalue()

    def test_make_ctx_reads_through_core(self) -> None:
        c = xt_session.make_ctx(xt, self.base)
        self.assertEqual((c.repo, c.branch, c.xt_yaml), (self.base.name, "", {"merge_autonomy": "L4"}))
        self.assertEqual(
            (c.waiting, c.sandbox, c.xt, c.env["CLAUDE_EFFORT"]), ([], [], "python3 scripts/xt.py", "high")
        )
        self.assertEqual(list(c.settings or {}), [".claude/settings.json"])
        self.assertIsNotNone(c.tiers)
        (self.base / "xt.yaml").unlink()
        self.assertIsNone(xt_session.make_ctx(xt, self.base, env={}).xt_yaml)

    def test_make_ctx_finds_unmerged_hook_loader(self) -> None:
        """AUD-HAR-1065: glob thật phải thấy bản `.xtemplates-new` của hook loader (không chỉ `sc08` nhận danh sách)."""
        hooks = self.base / ".claude" / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        self.assertEqual(list(xt_session.make_ctx(xt, self.base).pending_hooks), [])
        (hooks / f"{xt_session.LOADER}.xtemplates-new").write_text("", encoding="utf-8")
        self.assertEqual(
            list(xt_session.make_ctx(xt, self.base).pending_hooks), [f"{xt_session.LOADER}.xtemplates-new"]
        )

    def test_git_names(self) -> None:
        git = ["git", "-C", str(self.base), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
        for args in (["init", "-q", "-b", "feat/x"], ["remote", "add", "origin", "git@github.com:o/My-Repo.git/"]):
            subprocess.run([*git, *args], check=True, capture_output=True)
        self.assertEqual(xt_session.git_names(xt, self.base), ("My-Repo", "feat/x"))

    def test_read_settings(self) -> None:
        objs, err = xt_session.read_settings(self.base)
        self.assertEqual((list(objs or {}), err), ([".claude/settings.json"], ""))
        self.write(".claude/settings.local.json", "[]")
        self.assertEqual(
            xt_session.read_settings(self.base), (None, ".claude/settings.local.json: không phải object JSON")
        )
        self.write(".claude/settings.local.json", "{")
        self.assertEqual(
            xt_session.read_settings(self.base)[1], ".claude/settings.local.json: không đọc được (JSONDecodeError)"
        )

    def test_read_waiting(self) -> None:
        self.assertEqual(xt_session.read_waiting(xt, self.base), [])
        self.write(".autopilot/state.json", "{")
        self.assertIsNone(xt_session.read_waiting(xt, self.base))
        state = {"deferred": {"T-1": {"reason": "/tmp đầy"}, "T-2": "lạ"}, "blocked": True, "blocked_reason": None}
        self.write(".autopilot/state.json", state)
        self.assertEqual(xt_session.read_waiting(xt, self.base), [("T-1", "/tmp đầy"), ("T-2", ""), ("", "")])
        self.assertEqual(xt_session.waiting_of({"deferred": []}), [])

    def test_profile_override_and_broken_tiers(self) -> None:
        self.assertEqual(xt_session.profile_path(xt, self.base), HARNESS / "session-profile.json")
        self.write(".claude/session-profile.json", profile(accepted=[{"id": "SC-09", "until": "2099-01-01"}]))
        self.assertEqual(xt_session.load_profile(xt, self.base)[0].accepted[0]["until"], "2099-01-01")
        with unittest.mock.patch.object(xt_session.xt_tiers, "table_path", lambda _: self.base / "vắng.json"):
            prof, tiers = xt_session.load_profile(xt, self.base)
        self.assertIsNone(tiers)
        self.assertEqual(prof.recommended, ("top-2",))

    def test_template_follows_running_xt_and_partial_install(self) -> None:
        # Mẫu tìm cạnh `SCRIPT_DIR` của xt.py đang chạy, không theo `__file__` của mô-đun đã nạp (bộ cài khác cùng tiến
        # trình); bộ cài thiếu mẫu → doctor im, lệnh exit 2 nêu tệp.
        other = self.base / "khác" / "scripts"
        with unittest.mock.patch.object(xt, "SCRIPT_DIR", other):
            self.assertEqual(
                xt_session.profile_path(xt, self.base), other.parent.joinpath(*xt_session.PROFILE_TEMPLATE)
            )
            self.assertEqual(xt_session.doctor(xt, self.base), [])
            args = types.SimpleNamespace(explain=None, hook=False, payload=None, json=False, strict=False)
            err_buf = io.StringIO()
            with contextlib.redirect_stderr(err_buf):
                code = xt_session.command(xt, args)
            err = err_buf.getvalue()
        self.assertEqual(code, 2)
        self.assertIn("session-profile.json: không đọc được (FileNotFoundError)", err)

    def test_cli_table_json_strict(self) -> None:
        code, out, err = self.cli()
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("===== Session check =====\nSC-01 UNK [H]"))
        self.assertIn("SC-05 OK [A]", out)
        code, out, _ = self.cli("--json", "--strict")
        doc = json.loads(out)
        self.assertEqual((code, doc["unk"]), (0, 3))
        self.assertEqual([r["id"] for r in doc["results"]], list(xt_session.CHECKS))
        self.write(".claude/settings.json", {})
        self.assertEqual(self.cli("--strict")[0], 1)  # SC-05 FAIL: thiếu hook bắt buộc
        self.assertEqual(self.cli()[0], 0)

    def test_cli_payload_file(self) -> None:
        self.write("p.json", {"permission_mode": "default"})
        code, out, _ = self.cli("--payload", str(self.base / "p.json"))
        self.assertEqual(code, 0)
        self.assertIn("SC-03 WARN [H] chế độ default", out)
        code, out, err = self.cli("--payload", str(self.base / "vắng.json"))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--payload: không mở được (FileNotFoundError)", err)

    def test_cli_bad_profile(self) -> None:
        self.write(".claude/session-profile.json", profile(extra=1))
        code, out, err = self.cli()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("khoá lạ extra", err)
        # hook fail-open, không in khối đoán mò; chỉ một dòng báo hồ sơ sai (D-898 e) để phiên biết vì sao mất khối
        self.assertEqual(
            self.cli("--hook", stdin="{}")[:2],
            (0, "===== Session check =====\nsession-profile.json sai → chạy `python3 scripts/xt.py session-check`"),
        )
        found = xt_session.doctor(xt, self.base)
        self.assertEqual([(f.code, f.level) for f in found], [("session", "warn")])
        self.assertIn("session-profile.json sai: hồ sơ: khoá lạ extra", found[0].msg)

    def test_hook(self) -> None:
        code, out, err = self.cli("--hook", stdin='{"permission_mode": "default", "model": "sonnet"}')
        self.assertEqual((code, err), (0, ""))
        core, sess = out.split("\n\n")  # khối luật lõi, dòng trống, khối lệch (hook tách ở dòng trống đầu)
        self.assertEqual(core, xt_session.core_block(xt_session.make_ctx(xt, self.base)))
        lines = sess.splitlines()
        self.assertEqual(lines[0], "===== Session check (`python3 scripts/xt.py session-check`) =====")
        self.assertTrue(lines[1].startswith("SC-03 WARN"))  # WARN trước UNK
        self.assertTrue(lines[-1].startswith("SC-04 UNK"))
        self.assertNotIn(" OK ", out)
        payload = {"permission_mode": "auto", "model": "sonnet", "session_title": f"{self.base.name} — x"}
        with unittest.mock.patch.object(xt_session, "git_names", lambda core, base: (self.base.name, "x")):
            self.assertEqual(self.cli("--hook", stdin=json.dumps(payload))[:2], (0, core))  # không lệch → chỉ luật lõi
        self.write(".claude/session-profile.json", profile(core_rules=[]))
        with unittest.mock.patch.object(xt_session, "git_names", lambda core, base: (self.base.name, "x")):
            code, out, _ = self.cli("--hook", stdin=json.dumps(payload))
        self.assertTrue(out.startswith("===== Session check"), out)  # hồ sơ không có luật → không khối lõi, SC-08 báo
        self.assertIn("SC-08 WARN [A] hồ sơ không có core_rules", out)

    def test_hook_reload_after_compact(self) -> None:
        # SC-S06: `source: compact`/`resume` → khối luật lõi có mặt và SC-08 ghi đã nạp lại; mức tự chủ đọc từ xt.yaml.
        for source in ("compact", "resume", "startup", "clear"):
            with self.subTest(source=source):
                _, out, _ = self.cli("--hook", stdin=json.dumps({"source": source}))
                self.assertTrue(out.startswith("===== Luật lõi (merge_autonomy L4 ở xt.yaml"), out)
                for rule in PROFILE.core_rules:
                    self.assertIn(f"- {rule}\n", out)
        c = xt_session.make_ctx(xt, self.base, {"source": "compact"})
        c.core_loaded = True
        self.assertEqual(xt_session.sc08(c).reason, "khối luật lõi đã nạp lại sau compact")

    def test_hook_text_budget(self) -> None:
        self.assertEqual(xt_session.hook_text([Result("SC-01", OK, "H", "x")], "x"), "")
        many = [Result("SC-01", UNK, "H", "u" * 300)] * 3 + [Result("SC-05", FAIL, "A", "f" * 300)] * 6
        text = xt_session.hook_text(many, "python3 x.py")
        self.assertLessEqual(len(text), xt_session.BUDGET)
        self.assertEqual(text.count("SC-05 FAIL"), 5)
        self.assertNotIn("SC-01", text)
        # D-898 (b): một dòng quá dài (SC-07 cũ > 1 800) chỉ bỏ riêng nó, các dòng sau vẫn in
        rows = [Result("SC-07", WARN, "H", "w" * 2000), Result("SC-02", WARN, "H", "effort")]
        self.assertEqual(xt_session.hook_text(rows, "x").splitlines()[1:], ["SC-02 WARN [H] effort"])

    def test_payload_and_explain(self) -> None:
        broken = unittest.mock.Mock()
        broken.read.side_effect = OSError("đóng")
        self.assertEqual(xt_session.read_payload(broken), {})
        for raw in ("", "{", "[1]"):
            self.assertEqual(xt_session.read_payload(io.StringIO(raw)), {}, raw)
        code, out, _ = self.cli("--explain", "SC-07")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("SC-07: Việc chờ"))
        code, out, err = self.cli("--explain", "SC-99")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("ID lạ: SC-99", err)

    def test_doctor_warn_only(self) -> None:
        self.assertEqual(xt_session.doctor(xt, self.base), [])
        self.write(".claude/settings.json", {"permissions": {"defaultMode": "auto"}})
        found = xt_session.doctor(xt, self.base)
        self.assertEqual([(f.code, f.level) for f in found], [("session", "warn")])
        self.assertTrue(found[0].msg.startswith("SC-05 FAIL [A] thiếu hook"))
        self.assertIn("session", [f.code for f in xt.doctor_findings(self.base, ROOT / "framework", deep=False)])
        with unittest.mock.patch.object(xt, "_sibling_imports", side_effect=[None]):
            self.assertEqual(xt._doctor_perm(self.base, "xt_session"), [])

    def test_parser_needs_module(self) -> None:
        def names() -> set[str]:
            sub = next(a for a in xt.build_parser()._actions if isinstance(a, xt.argparse._SubParsersAction))
            return set(sub.choices)

        self.assertIn("session-check", names())
        real = xt.sibling_exists
        with unittest.mock.patch.object(xt, "sibling_exists", lambda n: n != "xt_session.py" and real(n)):
            self.assertNotIn("session-check", names())

    def test_read_only(self) -> None:
        before = sorted(p.relative_to(self.base) for p in self.base.rglob("*"))
        self.cli()
        self.cli("--hook", stdin="{}")
        xt_session.doctor(xt, self.base)
        self.assertEqual(sorted(p.relative_to(self.base) for p in self.base.rglob("*")), before)


class StopNudge(unittest.TestCase):
    """T-5759 (SPEC §2.5, SC-S08, SC-S09): nhánh thêm của `loop hook-stop` khi vòng không bật mà PLAN còn việc tự làm được.
    Repo tạm; state và runs của vòng giả nằm trong thư mục tạm, không chạm `.autopilot/` của repo."""

    PLAN = "- [ ] `T-001` việc một — Gate: `true`\n- [ ] `T-002` việc hai — Gate: `true`\n"

    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-sn-")))
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.base)}))
        (self.base / "docs" / "autopilot").mkdir(parents=True)
        (self.base / "docs" / "autopilot" / "PLAN.md").write_text(self.PLAN, encoding="utf-8")
        self.state({"verdict": "done", "reason": "đợt trước xong"})

    def state(self, final: Any = None, **extra: Any) -> None:
        st: dict[str, Any] = {"active": False, "plan": "docs/autopilot/PLAN.md", **extra}
        if final is not None:
            st["final_verdict"] = final
        (self.base / ".autopilot").mkdir(exist_ok=True)
        (self.base / ".autopilot" / "state.json").write_text(json.dumps(st), encoding="utf-8")

    def read(self) -> dict[str, Any]:
        return dict(json.loads((self.base / ".autopilot" / "state.json").read_text(encoding="utf-8")))

    def stop(self, payload: Any = None) -> tuple[str, int]:
        text = json.dumps({"stop_hook_active": False} if payload is None else payload)
        return xt.hook_stop(text if isinstance(payload, (dict, type(None))) else str(payload), self.base)

    def turn(self) -> tuple[str, int]:
        """Một lượt người dùng thật: Stop `false` (hook quyết), rồi nếu bị chặn thì Stop `true` (do chính lần chặn kích)."""
        first = self.stop()
        if first[0] and "decision" in json.loads(first[0]):
            self.assertEqual(self.stop({"stop_hook_active": True}), ("", 0))  # cùng chuỗi: cho dừng, không đếm
        return first

    def test_s08_one_block_per_chain_then_quiet_never_defers(self) -> None:
        # D-898: chuỗi thật (Stop false → Stop true mỗi lượt); không bao giờ ghi `deferred`.
        for n in (1, 2, 3):
            out, code = self.turn()
            doc = json.loads(out)
            self.assertEqual((code, doc["decision"]), (0, "block"))
            self.assertIn("Còn việc tự làm được: T-001 việc một", doc["reason"])
            self.assertIn("`python3 scripts/xt.py loop status`", doc["reason"])
            self.assertIn(f"Nhắc lượt {n}/3", doc["reason"])
            self.assertIn("không defer", doc["reason"])
            self.assertEqual(self.read()["stop_nudge"]["count"], n)
        out, code = self.turn()  # lượt 4: báo ngừng nhắc một lần, cho dừng
        self.assertEqual(
            (code, json.loads(out)),
            (0, {"systemMessage": f"[session] {xt_session.QUIET}; xem `python3 scripts/xt.py loop status`"}),
        )
        before = self.read()
        for _ in range(5):  # các lượt sau: im, không ghi
            self.assertEqual(self.turn(), ("", 0))
        self.assertEqual(self.read(), before)
        self.assertNotIn("deferred", before)
        self.assertEqual(before["stop_nudge"]["count"], xt_session.STOP_CAP + 1)

    def test_s08_stop_hook_active_or_unknown_allows(self) -> None:
        before = self.read()
        for payload in ({"stop_hook_active": True}, {}, "{", "[1]"):
            self.assertEqual(self.stop(payload), ("", 0), payload)
        self.assertEqual(self.read(), before)  # không ghi gì

    def test_loop_record_resets_count(self) -> None:
        for _ in range(4):  # tới lúc ngừng nhắc
            self.turn()
        self.assertEqual(self.turn(), ("", 0))
        runs = self.base / ".autopilot" / "runs.jsonl"
        runs.write_text(json.dumps({"task": "T-001", "exit_code": 1}) + "\n", encoding="utf-8")
        self.assertIn("Nhắc lượt 1/3", json.loads(self.turn()[0])["reason"])  # có loop record mới: nhắc lại từ đầu
        self.assertEqual(self.read()["stop_nudge"], {"count": 1, "runs": 1})
        for bad in ({"count": "3", "runs": 1}, "x", {"count": 9, "runs": 0}):
            self.state({"verdict": "done"}, stop_nudge=bad)
            self.assertIn("Nhắc lượt 1/3", json.loads(self.stop()[0])["reason"], bad)

    def test_s09_stop_points_allow(self) -> None:
        for verdict in xt_session.STOP_OK:
            self.state({"verdict": verdict, "reason": "x"})
            self.assertEqual(self.stop(), ("", 0), verdict)
        self.state(None, blocked=True)
        self.assertEqual(self.stop(), ("", 0))
        self.state(None, deferred={"T-001": {"reason": "cần người"}, "T-002": {"reason": "cần người"}})
        self.assertEqual(self.stop(), ("", 0))  # mọi việc còn lại chờ người
        (self.base / "docs" / "autopilot" / "PLAN.md").write_text("- [x] `T-001` xong — Gate: `true`\n", "utf-8")
        self.state(None)
        self.assertEqual(self.stop(), ("", 0))  # hết việc
        (self.base / ".autopilot" / "state.json").unlink()
        self.assertEqual(self.stop(), ("", 0))  # chưa có vòng
        self.assertEqual(xt_session.stop_nudge(xt, self.base, '{"stop_hook_active": false}'), ("", 0))

    def test_active_loop_untouched(self) -> None:
        self.state(None, active_marker=1)
        st = {**self.read(), "active": True}
        with unittest.mock.patch.object(xt, "read_state", return_value=st):
            self.assertEqual(xt_session.stop_nudge(xt, self.base, '{"stop_hook_active": false}'), ("", 0))
        # vòng bật lại giữa lúc tính (trong khoá): không ghi, cho dừng
        real = xt.update_state
        with unittest.mock.patch.object(
            xt, "update_state", lambda base, fn: real(base, lambda cur: fn({**cur, "active": True}))
        ):
            self.assertEqual(self.stop(), ("", 0))
        self.assertNotIn("stop_nudge", self.read())
        self.assertIsNone(xt_session._nudge({}, 0, []))

    def test_quiet_after_cap_even_with_failing_task(self) -> None:
        # Trước D-898 lượt thứ tư defer; nay chỉ báo ngừng nhắc, kể cả khi task đang lỗi lặp, không đụng `deferred`.
        self.state(
            {"verdict": "done"}, stop_nudge={"count": 3, "runs": 0}, same_failure_count=1, last_failure_task="T-001"
        )
        self.assertEqual(sorted(json.loads(self.stop()[0])), ["systemMessage"])
        st = self.read()
        self.assertNotIn("deferred", st)
        self.assertEqual(st["stop_nudge"], {"count": 4, "runs": 0})

    def test_design_hold_and_missing_addon(self) -> None:
        held = {"deferred": {"T-001": {"reason": "giữ"}}}
        design = types.SimpleNamespace(defer_held=lambda core, base, st: {**st, **held})
        real = xt.addon
        for mod, ids in ((design, ["T-002"]), (None, ["T-001", "T-002"])):
            with unittest.mock.patch.object(xt, "addon", lambda name, mod=mod: mod if name == "design" else real(name)):
                self.assertEqual([t["id"] for t in xt_session.ready_tasks(xt, self.base, self.read())], ids)

    def test_hook_stop_without_module_and_fail_open(self) -> None:
        with unittest.mock.patch.object(xt, "_sibling_imports", return_value=None):
            self.assertEqual(self.stop(), ("", 0))
        err = io.StringIO()
        with (
            unittest.mock.patch.object(xt, "update_state", side_effect=OSError("khoá hỏng")),
            unittest.mock.patch.object(sys, "stdin", io.StringIO('{"stop_hook_active": false}')),
            contextlib.redirect_stderr(err),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(xt.main(["loop", "hook-stop"]), 0)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("lỗi, cho dừng: OSError: khoá hỏng", err.getvalue())

    def test_concurrent_stops_count_once_each(self) -> None:
        threads = [threading.Thread(target=self.stop) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(self.read()["stop_nudge"]["count"], 2)  # khoá state: không mất lần đếm
        threads = [threading.Thread(target=self.stop) for _ in range(4)]  # đồng thời quanh trần: vẫn không defer
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        st = self.read()
        self.assertEqual(st["stop_nudge"]["count"], xt_session.STOP_CAP + 1)
        self.assertNotIn("deferred", st)


if __name__ == "__main__":
    unittest.main()
