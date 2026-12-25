"""T-5840 (R-78): cài mới thì lõi quy trình giữ mô tả, skill còn lại chỉ để tên (`skillOverrides`, khoá chính thức của
Claude Code); lựa chọn của người dùng và dự án đã cài trước không bị đổi."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install
import xt_skill_listing as sl

SKILLS = sorted(p.name for p in (ROOT / ".claude" / "skills").iterdir() if (p / "SKILL.md").is_file())


class CatalogTest(unittest.TestCase):
    def test_table_names_only_real_skills_and_profiles(self):
        table = sl.full_table(ROOT)
        profiles = {p.stem for p in (ROOT / "framework/02-profiles").glob("*.md")} - {"README"}
        self.assertEqual(set(table), {sl.CORE} | profiles)
        for key, skills in table.items():
            with self.subTest(key):
                self.assertTrue(skills)
                self.assertLessEqual(set(skills), set(SKILLS))
        for name in ("factory", "autopilot", "debug", "tdd", "review", "gate", "handover"):
            self.assertIn(name, table[sl.CORE])

    def test_static_and_web_profiles_keep_swiftui_to_its_name(self):
        for profiles in (["static-site"], ["static-site", "web-app"], ["web-app", "api-service"], []):
            with self.subTest(profiles):
                self.assertNotIn("ui-swiftui", sl.full_skills(ROOT, profiles))
        self.assertIn("ui-swiftui", sl.full_skills(ROOT, ["mobile-app"]))

    def test_source_without_the_table_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)
            (src / "framework").mkdir()
            (src / "framework/skill-catalog.md").write_text("# rỗng\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                sl.full_skills(src, [])
            installer = mock.Mock(SRC=src)
            sl.after_harness(installer, src / "app", sl.Before(None, False, None), None)
            installer.update_manifest_doc.assert_not_called()

    def test_minimal_source_without_a_catalog_has_no_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(sl.full_table(Path(tmp)), {})

    def test_profiles_come_from_the_pack_then_the_blueprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(sl.project_profiles(target), [])
            (target / "BLUEPRINT.md").write_text("---\nprofile: web-app, api-service\n---\n", encoding="utf-8")
            self.assertEqual(sl.project_profiles(target), ["web-app", "api-service"])
            self.assertEqual(sl.project_profiles(target, {"profiles": ["static-site"]}), ["static-site"])
            (target / "BLUEPRINT.md").write_text("# không có đầu trang\n", encoding="utf-8")
            self.assertEqual(sl.project_profiles(target), [])

    def test_cli_refuses_a_directory_without_the_framework(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(sl.main([tmp]), 2)
            with self.assertRaises(SystemExit):
                sl.main([])
        self.assertIn("chưa có skill khung", err.getvalue())

    def test_script_prints_the_cases_when_run_directly(self):
        script = ROOT / "scripts" / "xt_skill_listing.py"
        done = subprocess.run([sys.executable, str(script), "--cases"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertGreaterEqual(len(done.stdout.splitlines()), 2 * len(SKILLS))

    def test_cases_need_the_prompt_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests/test_skill_routing.py").write_text("X = 1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                sl.cases(Path(tmp))


class FrameworkRepoTest(unittest.TestCase):
    """Repo khung cũng thu gọn bảng của chính nó (T-5775): lõi và hai skill sửa mẫu giao diện giữ mô tả."""

    def test_repo_listing_fits_the_budget(self):
        chosen = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))["skillOverrides"]
        described = sl.full_skills(ROOT, []) | {"ui-design", "ui-verify"}
        self.assertEqual(chosen, {name: "name-only" for name in SKILLS if name not in described})
        self.assertEqual(sl.measure(ROOT, sl.BUDGET).cut, 0)
        self.assertLessEqual(sl.measure(ROOT, sl.BUDGET).chars, sl.BUDGET)


class Installed(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.target = Path(temp.name) / "app"
        self.target.mkdir()
        (self.target / ".git").mkdir()
        self.log: list[str] = []

    def install(self, **options: object) -> None:
        self.log.clear()
        options = {"force_harness": False, "no_harness": False, "label": None} | options
        with mock.patch.object(install, "log", self.log.append):
            install.install(self.target, no_git_hooks=True, **options)

    def settings(self) -> dict[str, object]:
        return json.loads((self.target / ".claude/settings.json").read_text(encoding="utf-8"))

    def overrides(self) -> dict[str, str]:
        return self.settings().get("skillOverrides", {})

    def edit(self, change: dict[str, object]) -> None:
        (self.target / ".claude/settings.json").write_text(json.dumps(self.settings() | change), encoding="utf-8")


class InstallTest(Installed):
    def test_new_install_keeps_the_core_and_lists_the_rest_by_name(self):
        self.install()
        core = sl.full_skills(ROOT, [])
        self.assertEqual(self.overrides(), {name: "name-only" for name in SKILLS if name not in core})
        self.assertIn("hooks", self.settings())
        self.assertIn("skillOverrides", "\n".join(self.log))

    def test_repo_listing_never_reaches_the_target(self):
        for own, force in ((False, False), (False, True), (True, False)):
            with self.subTest(own=own, force=force):
                (self.target / ".claude/settings.json").unlink(missing_ok=True)
                if own:
                    (self.target / "xt.yaml").write_text("harness_permissions: own\n", encoding="utf-8")
                with mock.patch.object(sl, "after_harness"):  # chỉ xét bản chép, chưa thu gọn theo hồ sơ
                    self.install(force_harness=force)
                self.assertNotIn("skillOverrides", self.settings())

    def test_profiles_from_the_blueprint_keep_their_skills(self):
        (self.target / "BLUEPRINT.md").write_text("---\nprofile: mobile-app\n---\n", encoding="utf-8")
        self.install()
        self.assertNotIn("ui-swiftui", self.overrides())
        self.assertIn("rag-engineering", self.overrides())

    def test_reinstall_never_rewrites_a_choice(self):
        self.install()
        chosen = dict(self.overrides())
        del chosen["ui-swiftui"]  # người dùng bật lại mô tả
        chosen["debug"] = "off"
        self.edit({"skillOverrides": chosen})
        for force in (False, True):
            with self.subTest(force=force):
                self.install(force_harness=force)
                self.assertEqual(self.overrides(), chosen)

    def test_skill_added_by_a_later_release_is_listed_by_name(self):
        self.install()
        doc = install.load_manifest_doc(self.target)
        known = [name for name in doc[sl.RECORD] if name != "ui-demo"]
        install.update_manifest_doc(self.target, **{sl.RECORD: known})
        chosen = {k: v for k, v in self.overrides().items() if k not in ("ui-demo", "ui-figma")}
        self.edit({"skillOverrides": chosen})
        self.install()
        self.assertEqual(self.overrides(), chosen | {"ui-demo": "name-only"})

    def test_project_installed_before_is_left_alone_and_told(self):
        self.install()
        self.edit({"skillOverrides": {}})
        doc = install.load_manifest_doc(self.target)
        del doc[sl.RECORD]
        (self.target / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
        before = (self.target / ".claude/settings.json").read_bytes()
        self.install()
        self.assertEqual((self.target / ".claude/settings.json").read_bytes(), before)
        self.assertNotIn(sl.RECORD, install.load_manifest_doc(self.target))
        told = [line for line in self.log if "xt_skill_listing.py" in line]
        self.assertEqual(len(told), 1)

    def test_settings_that_already_register_the_guard_count_as_installed_before(self):
        claude = self.target / ".claude"
        claude.mkdir()
        hooks = {"PreToolUse": [{"hooks": [{"type": "command", "command": f"python3 {sl.GUARD_HOOK}"}]}]}
        (claude / "settings.json").write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
        self.install()
        self.assertNotIn("skillOverrides", self.settings())

    def test_brownfield_settings_of_its_own_get_the_compact_listing(self):
        claude = self.target / ".claude"
        claude.mkdir()
        (claude / "settings.json").write_text('{"model": "x"}', encoding="utf-8")
        self.install()
        self.assertEqual(self.settings()["model"], "x")
        self.assertIn("ui-swiftui", self.overrides())

    def test_opting_in_adds_only_what_the_project_has_not_chosen(self):
        self.install()
        self.edit({"skillOverrides": {"ui-demo": "on"}})
        own = self.target / ".claude/skills/ui-figma/SKILL.md"
        own.write_text("---\nname: ui-figma\ndescription: của dự án\n---\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sl.main([str(self.target)]), 0)
        self.assertEqual(self.overrides()["ui-demo"], "on")
        self.assertNotIn("ui-figma", self.overrides())  # skill dự án đã sửa: mô tả của họ, không thu gọn
        self.assertEqual(self.overrides()["ui-swiftui"], "name-only")

    def test_no_harness_and_unreadable_settings_write_nothing(self):
        self.install(no_harness=True)
        self.assertFalse((self.target / ".claude").exists())
        (self.target / ".claude").mkdir()
        (self.target / ".claude/settings.json").write_text("{hỏng", encoding="utf-8")
        self.install()
        self.assertEqual((self.target / ".claude/settings.json").read_text(encoding="utf-8"), "{hỏng")


class MeasureTest(Installed):
    def test_listing_shrinks_and_fewer_descriptions_are_cut(self):
        self.install()
        after = sl.measure(self.target, 8000)
        self.edit({"skillOverrides": {}})
        before = sl.measure(self.target, 8000)
        self.assertEqual((before.skills, after.skills), (len(SKILLS), len(SKILLS)))
        self.assertLess(after.chars, before.chars)
        self.assertLess(after.cut, before.cut)
        self.assertGreater(before.chars, 8000)

    def test_every_profile_and_pack_fits_the_budget(self):
        self.install()
        profiles = [[name] for name in sl.full_table(ROOT) if name != sl.CORE]
        profiles += [install.load_pack(pack)["profiles"] for pack in install.available_packs()]
        for chosen in profiles:
            with self.subTest(chosen):
                full = sl.full_skills(ROOT, chosen)
                self.edit({"skillOverrides": {name: "name-only" for name in SKILLS if name not in full}})
                self.assertEqual(sl.measure(self.target, sl.BUDGET).cut, 0)

    def test_count_of_cut_descriptions_is_the_minimum(self):
        skills = self.target / ".claude/skills"
        for name, size in (("a", 10), ("b", 20), ("c", 5000)):
            (skills / name).mkdir(parents=True)
            (skills / name / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {'x' * size}\n---\n")
        (skills / "d").mkdir()
        (skills / "d/SKILL.md").write_text("---\nname: d\ndescription: ẩn\ndisable-model-invocation: true\n---\n")
        (self.target / ".claude/settings.json").write_text('{"skillOverrides": {"b": "off"}}')
        self.assertEqual(sl.measure(self.target, 100), sl.Size(2, 2 + 10 + 1536, 1))
        self.assertEqual(sl.measure(self.target, 10_000).cut, 0)

    def test_cli_prints_size_and_trigger_cases_without_calling_a_model(self):
        self.install()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(sl.main([str(self.target), "--measure"]), 0)
        self.assertIn("8000", out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(sl.main(["--cases"]), 0)
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual({row["skill"] for row in rows}, set(SKILLS))
        self.assertTrue(all(row["prompt"] for row in rows))


if __name__ == "__main__":
    unittest.main()
