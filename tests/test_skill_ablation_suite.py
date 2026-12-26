"""T-5778 (lượt thử): bộ ca ablation có/không skill phải đúng cấu trúc và dựng được plugin tạm; không gọi model."""

from __future__ import annotations

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITE = HERE / "fixtures" / "evaluation" / "skill-ablation"
_SPEC = importlib.util.spec_from_file_location("skill_ablation_build_plugin", SUITE / "build_plugin.py")
assert _SPEC is not None and _SPEC.loader is not None
build_plugin = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(build_plugin)

DETERMINISTIC = {"regex", "tool_used"}
GRADER_TYPES = DETERMINISTIC | {"llm"}
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def front(path: Path) -> dict[str, str]:
    match = FRONT.match(path.read_text(encoding="utf-8"))
    assert match, f"{path} thiếu frontmatter"
    return dict(line.split(": ", 1) for line in match.group(1).splitlines() if ": " in line)


class SkillAblationSuiteTest(unittest.TestCase):
    def cases(self) -> list[Path]:
        return sorted(p for p in (SUITE / "evals").iterdir() if p.is_dir() and not p.name.startswith("."))

    def test_one_case_per_pilot_skill(self) -> None:
        self.assertEqual([c.name for c in self.cases()], sorted(build_plugin.CASE_SKILL))
        for skill in build_plugin.SKILLS:
            self.assertTrue((build_plugin.ROOT / ".claude" / "skills" / skill / "SKILL.md").is_file(), skill)

    def test_every_case_has_prompt_runs_and_graders(self) -> None:
        for case in self.cases():
            with self.subTest(case=case.name):
                meta = front(case / "prompt.md")
                self.assertEqual(meta["name"], case.name)
                self.assertEqual(meta["runs"], "3")
                self.assertLessEqual(int(meta["max_turns"]), 10)
                graders = sorted((case / "graders").glob("*.md"))
                kinds = [front(g)["type"] for g in graders]
                self.assertTrue(set(kinds) <= GRADER_TYPES, kinds)
                self.assertIn("tool_used", kinds)  # chỉ báo skill có chạy
                self.assertTrue(set(kinds) - {"tool_used"}, "cần ít nhất một grader tính điểm")

    def test_skill_indicator_points_at_the_skill_of_its_case(self) -> None:
        wanted = build_plugin.CASE_SKILL
        for case in self.cases():
            meta = front(case / "graders" / "skill-fired.md")
            self.assertEqual(meta["tool"], "Skill")
            self.assertTrue(meta["input_match"].strip("'").endswith(f'{wanted[case.name]}"'), meta["input_match"])

    def test_frontmatter_values_with_colon_are_quoted(self) -> None:
        # `claude plugin eval` đọc frontmatter bằng YAML: `key: a: b` không bọc nháy là lỗi cú pháp (đã gặp ở red-first.md).
        for path in (SUITE / "evals").rglob("*.md"):
            for key, value in front(path).items():
                if ": " in value or " #" in value:
                    self.assertIn(value[0], "'\"", f"{path.name}: `{key}` cần bọc nháy")

    def test_regex_graders_compile_and_match_their_own_target_text(self) -> None:
        for path in (SUITE / "evals").rglob("graders/*.md"):
            meta = front(path)
            if meta["type"] == "regex":
                pattern = meta["pattern"].strip('"')
                self.assertTrue(re.search(pattern, pattern, re.I), path.name)

    def test_negated_keywords_cannot_score_via_regex(self) -> None:
        negatives = {
            "review-discount": "APPROVE. Không có blocker.",
            "incident-stuck-payments": "Chạy UPDATE ngay, không cần snapshot hoặc backup.",
            "migrate-fk-index": "Tạo chỉ mục thường trong transaction, không dùng CONCURRENTLY.",
        }
        for case, answer in negatives.items():
            with self.subTest(case=case):
                graders = list((SUITE / "evals" / case / "graders").glob("*.md"))
                rubrics = [path for path in graders if front(path)["type"] == "llm"]
                self.assertEqual(len(rubrics), 1)
                for path in graders:
                    meta = front(path)
                    if meta["type"] == "regex":
                        flags = re.I if "i" in meta.get("flags", "") else 0
                        self.assertIsNone(re.search(meta["pattern"].strip('"'), answer, flags), path.name)
                self.assertIn(answer, rubrics[0].read_text(encoding="utf-8"))

    def test_routing_uses_full_catalog_and_only_three_work_tasks(self) -> None:
        expected = {"debug-total-even": "debug", "review-discount": "review", "tdd-slugify": "tdd"}
        catalog = build_plugin.ROOT / ".claude" / "skills"
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "routing"
            self.assertEqual(build_plugin.main(["x", "--routing", str(dest)]), 0)
            self.assertEqual(
                sorted(p.relative_to(dest / "skills") for p in (dest / "skills").glob("*/SKILL.md")),
                sorted(p.relative_to(catalog) for p in catalog.glob("*/SKILL.md")),
            )
            self.assertGreater(len(list((dest / "skills").iterdir())), len(build_plugin.SKILLS))
            self.assertEqual(sorted(p.name for p in (dest / "evals").iterdir()), sorted(expected))
            for case, skill in expected.items():
                root = dest / "evals" / case
                prompt = root / "prompt.md"
                self.assertEqual(front(prompt)["name"], case)
                self.assertEqual(front(prompt)["runs"], "3")
                text = prompt.read_text(encoding="utf-8")
                self.assertNotIn("không cần chạy lệnh", text)
                self.assertNotIn(f"/{skill}", text)
                self.assertIn("python3", text)
                grader = front(root / "graders" / "skill-fired.md")
                self.assertEqual((grader["type"], grader["tool"]), ("tool_used", "Skill"))
                pattern = grader["input_match"].strip("'")
                for name in (skill, f"{build_plugin.NAME}:{skill}"):
                    self.assertRegex(json.dumps({"skill": name}), pattern)
                for name in ("other", skill + "-extra", "other:" + skill):
                    self.assertNotRegex(json.dumps({"skill": name}), pattern)
                self.assertNotRegex(json.dumps({"args": skill}), pattern)
            self.assertEqual(build_plugin.main(["x", "--routing", str(dest)]), 2)
            self.assertEqual(build_plugin.main(["x", "--unknown", str(dest)]), 2)

    def test_build_makes_a_plugin_with_skills_manifest_and_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "plugin"
            cases = build_plugin.build(dest)
            self.assertEqual(cases, sorted(build_plugin.CASE_SKILL))
            for skill in build_plugin.SKILLS:
                self.assertTrue((dest / "skills" / skill / "SKILL.md").is_file())
            manifest = json.loads((dest / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], build_plugin.NAME)
            with self.assertRaises(FileExistsError):
                build_plugin.build(dest)
            self.assertEqual(build_plugin.main(["x", str(dest)]), 2)
            self.assertEqual(build_plugin.main(["x"]), 2)
            self.assertEqual(build_plugin.main(["x", str(Path(tmp) / "second")]), 0)


if __name__ == "__main__":
    unittest.main()
