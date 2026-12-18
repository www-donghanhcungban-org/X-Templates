"""T-5756 (SPEC-session-check, ADR-0172): `xt_session` — SC-01…SC-04, SC-06 chỉ đọc; payload và môi trường luôn giả.

Ca chấp nhận SC-S01 (phiên đúng cấu hình), SC-S02 (model do người dùng chọn), SC-S03 (payload thiếu trường) và SC-S07
(hồ sơ sai) dùng hồ sơ mẫu và bảng bậc thật của khung.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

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


def ctx(**kw: Any) -> Ctx:
    base: dict[str, Any] = {
        "profile": PROFILE,
        "tiers": TABLE,
        "payload": dict(GOOD),
        "repo": "X",
        "branch": "feat/a",
        "xt_yaml": YAML,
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
        self.assertEqual([r.level for r in results], [OK] * 5)
        self.assertEqual([r.id for r in results], ["SC-01", "SC-02", "SC-03", "SC-04", "SC-06"])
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
        self.bad(r"accepted\[0\].until", profile(accepted=[{"id": "SC-09", "until": "mai"}]))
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
        lower = xt_session.sc06(ctx(xt_yaml={"merge_autonomy": "L2"}))
        self.assertEqual((lower.level, lower.who), (WARN, "A"))
        self.assertIn("merge_autonomy: L2 ≠ L4", lower.reason)
        self.assertIn("loop decide", lower.fix)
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


if __name__ == "__main__":
    unittest.main()
