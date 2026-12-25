"""T-5839 (R-79): ma trận hỗ trợ sinh từ `pack.json` và workflow CI, một nguồn cho README hai ngôn ngữ và trình cài."""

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
import xt_support_matrix as sm

ACCEPT = """on:
  pull_request:
jobs:
  acceptance:
    steps:
      - run: python3 scripts/install.py app --new --pack web-x --idea y
  other:
    steps: []
"""
FIRST = """on:
  push:
jobs:
  first-run:
    strategy:
      matrix:
        pack: [web-x, site-x]
    steps:
      - run: python3 scripts/install.py app --new --pack "$PACK"
"""


def put(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("README", "web", "static", "cli"):
            put(self.root, f"framework/02-profiles/{name}.md", "x")
        for name in ("README", "bank"):
            put(self.root, f"framework/03-industries/{name}.md", "x")
        self.pack("web-x", ["web"])
        self.pack("site-x", ["static", "web"])
        put(self.root, ".github/workflows/pack-web.yml", ACCEPT)
        put(self.root, ".github/workflows/pack-first-run.yml", FIRST)

    def pack(self, name: str, profiles: list[str], **extra: object) -> None:
        data = {"id": name, "title": f"Gói {name}", "profiles": profiles, **extra}
        put(self.root, f"framework/templates/packs/{name}/pack.json", json.dumps(data))

    def levels(self, kind: str) -> dict[str, str]:
        return sm.levels(self.root, kind)


class LevelTest(Fixture):
    def test_level_comes_from_ci_evidence_and_the_best_pack_wins(self):
        self.assertEqual(self.levels("profiles"), {"cli": sm.REQUIREMENTS, "static": sm.TRIAL, "web": sm.VERIFIED})
        self.assertEqual(self.levels("industries"), {"bank": sm.REQUIREMENTS})

    def test_a_pack_may_cover_an_industry(self):
        self.pack("web-x", ["web"], industries=["bank"])
        self.assertEqual(self.levels("industries"), {"bank": sm.VERIFIED})

    def test_only_an_acceptance_job_that_installs_this_pack_counts(self):
        for text in (
            ACCEPT.replace("  acceptance:", "  smoke:"),
            ACCEPT.replace("--pack web-x ", "--pack web-x-old "),
            ACCEPT.replace("  pull_request:", "  workflow_dispatch:"),
            ACCEPT.replace("      - run:", "      # - run:"),
        ):
            with self.subTest(text=text):
                put(self.root, ".github/workflows/pack-web.yml", text)
                self.assertEqual(self.levels("profiles")["web"], sm.TRIAL)
        (self.root / ".github/workflows/pack-web.yml").unlink()
        self.assertEqual(self.levels("profiles")["web"], sm.TRIAL)

    def test_a_held_pack_stays_experimental_and_still_links_its_workflow(self):
        with mock.patch.object(sm, "HELD", frozenset({"web-x"})):
            self.assertEqual(self.levels("profiles")["web"], sm.TRIAL)
            table = sm.pack_table(self.root, "en")
        row = next(line for line in table.splitlines() if "web-x`]" in line)
        self.assertIn("| Experimental | [`pack-web.yml`](.github/workflows/pack-web.yml) |", row)

    def test_unknown_profile_or_industry_is_an_error(self):
        self.pack("web-x", ["nope"])
        with self.assertRaisesRegex(ValueError, "nope"):
            self.levels("profiles")


class RenderTest(Fixture):
    def test_table_names_every_profile_and_industry(self):
        for lang, word in (("en", "Requirements only"), ("vi", "Chỉ có yêu cầu")):
            table = sm.pack_table(self.root, lang)
            rows = {line.split("|")[1].strip(): line for line in table.splitlines()}
            self.assertIn("pack-web.yml", rows["[`web-x`](framework/templates/packs/web-x/README.md)"])
            self.assertIn("pack-first-run", rows["[`site-x`](framework/templates/packs/site-x/README.md)"])
            for part in ("`cli`", "`bank`", word):
                self.assertIn(part, rows["—"])
            self.assertIn("Gói web-x", table)  # gói chưa có lời mô tả riêng dùng tiêu đề của pack.json

    def test_no_first_run_and_nothing_left_uncovered(self):
        (self.root / ".github/workflows/pack-first-run.yml").unlink()
        self.pack("site-x", ["static", "cli"], industries=["bank"])
        table = sm.pack_table(self.root, "en")
        self.assertIn("| — |\n", table.split("site-x`]", 1)[1])
        self.assertNotIn("\n| — |", table)

    def readme(self) -> str:
        return "".join(f"{sm.start(key)}\ncũ\n{sm.end(key)}\n" for key in sm.BLOCKS)

    def run_main(self, *args: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return sm.main([*args, "--root", str(self.root)])

    def test_check_is_red_until_the_readme_is_regenerated(self):
        put(self.root, "README.md", self.readme())
        self.assertEqual(self.run_main("--check"), 1)
        self.assertIn("cũ", (self.root / "README.md").read_text(encoding="utf-8"))  # --check không ghi
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.run_main("--check"), 0)
        self.pack("site-x", ["static", "cli"])
        self.assertEqual(self.run_main("--check"), 1)

    def test_missing_marker_or_readme_is_an_error_not_a_pass(self):
        self.assertEqual(self.run_main("--check"), 2)
        put(self.root, "README.md", self.readme().replace(sm.end("tools vi"), ""))
        self.assertEqual(self.run_main("--check"), 2)


class RepositoryTest(unittest.TestCase):
    def test_readme_matches_the_sources(self):
        script = ROOT / "scripts" / "xt_support_matrix.py"
        done = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_real_levels(self):
        profiles, industries = sm.levels(ROOT, "profiles"), sm.levels(ROOT, "industries")
        self.assertEqual((len(profiles), len(industries)), (14, 8))
        covered = {name: level for name, level in profiles.items() if level != sm.REQUIREMENTS}
        self.assertEqual(covered, {"api-service": sm.VERIFIED, "static-site": sm.TRIAL, "web-app": sm.VERIFIED})
        self.assertEqual(set(industries.values()), {sm.REQUIREMENTS})

    def test_tool_table_lists_every_adapter(self):
        self.assertEqual([host for _, host, _ in sm.TOOLS], ["", *install.ADAPTERS])


class InstallerTest(unittest.TestCase):
    def test_harness_install_prints_the_level_of_each_chosen_tool(self):
        lines: list[str] = []
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(install, "log", lines.append):
            install.install_adapters(Path(tmp), ["codex", "cursor"])
        for host in ("codex", "cursor"):
            line = next(text for text in lines if f"adapter {host}:" in text)
            self.assertIn(f"mức hỗ trợ: {sm.tool_level(host)}", line)
        self.assertEqual(sm.tool_level("codex"), "Thử nghiệm")
        self.assertEqual(sm.tool_level(""), "Hỗ trợ")


if __name__ == "__main__":
    unittest.main()
