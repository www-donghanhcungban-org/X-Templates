"""T-5888: đối chiếu ghép hồ sơ, ngành và mức hiệu lực."""

from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_blueprint as bp

FW = ROOT / "framework"
TOTALS = {
    "agentic-system": (77, 454, 1095),
    "ai-agent": (75, 452, 1093),
    "api-service": (74, 404, 965),
    "blockchain": (77, 406, 968),
    "cli-tool": (70, 273, 579),
    "data-ml": (74, 451, 1092),
    "desktop-app": (70, 405, 947),
    "embedded-iot": (77, 327, 728),
    "game": (78, 363, 817),
    "library-sdk": (72, 273, 579),
    "mobile-app": (71, 406, 948),
    "monorepo": (72, 474, 1157),
    "static-site": (71, 386, 902),
    "web-app": (70, 474, 1157),
}


class SelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, errors = xt.load_docs(FW)
        if errors:
            raise AssertionError(errors)

    def test_all_profile_industry_scale_pairs(self):
        profiles = [d for d in self.docs if d.kind == "profile"]
        industries = [d for d in self.docs if d.kind == "industry"]
        self.assertEqual(len(profiles), 14)
        self.assertEqual(len(industries), 8)
        cases = 0
        for prof in profiles:
            for industry in [None, *industries]:
                selected = bp._compose_order(xt, self.docs, prof.path.stem, prof, [industry] if industry else [], [])
                previous = set()
                totals = []
                for scale in "SML":
                    sections, counts = bp._compose_sections(xt, FW, selected, scale, False, ("MUST",))
                    lines = "\n".join(sections).splitlines()
                    matches = [xt.ITEM_RE.match(line) for line in lines]
                    ids = [m["id"] for m in matches if m]
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertEqual(len(ids), counts["MUST"])
                    self.assertLessEqual(previous, set(ids))
                    previous = set(ids)
                    totals.append(len(ids))
                    cases += 1
                if industry is None:
                    self.assertEqual(tuple(totals), TOTALS[prof.path.stem])
                else:
                    self.assertIn(industry, selected)
                    self.assertTrue(industry.items)
                    self.assertTrue({i.id for i in industry.items} & previous)
        self.assertEqual(cases, 378)

    def test_seo_and_features(self):
        cli, _ = xt.compose_split(FW, "cli-tool", [], "M", False)
        site, _ = xt.compose_split(FW, "static-site", [], "M", False)
        self.assertIn("`PRF-STATIC-004`", site)
        self.assertNotIn("`PRF-STATIC-004`", cli)
        self.assertNotIn("`FE-RENDER-010`", cli)
        baseline, _ = xt.compose_split(FW, "web-app", [], "M", False)
        baseline_ids = {m["id"] for l in baseline.splitlines() if (m := xt.ITEM_RE.match(l))}
        # essential của authn-authz.md ở M, độc lập với danh sách do compose báo.
        expected = {"auth": "BE-AUTH-003", "jwt": "BE-AUTH-006", "oauth": "BE-AUTH-008", "reset": "BE-AUTH-015"}
        for features in [[f] for f in (*expected, "payment", "pii")] + [["payment", "pii"], list(expected)]:
            promoted = []
            result, _ = xt.compose_split(FW, "web-app", [], "M", False, features=features, promoted=promoted)
            actual = {m["id"] for l in result.splitlines() if (m := xt.ITEM_RE.match(l))}
            added = {expected[f] for f in features if f in expected}
            self.assertEqual(actual, baseline_ids | added)
            self.assertCountEqual(promoted, added)

    def test_keep_note_when_refreshing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BLUEPRINT.md"
            base = [sys.executable, str(ROOT / "scripts/xt.py"), "compose"]
            subprocess.run(
                [*base, "--profile", "web-app", "--scale", "M", "--out", str(path)],
                check=True,
                capture_output=True,
                text=True,
            )
            fresh = path.read_text()
            line = next(l for l in fresh.splitlines() if xt.ITEM_RE.match(l))
            changed = line.replace("[ ]", "[x]", 1) + " — Bằng chứng: phiếu thử"
            path.write_text(fresh.replace(line, changed, 1))
            subprocess.run([*base, "--refresh", "--out", str(path)], check=True, capture_output=True, text=True)
            self.assertIn(changed, path.read_text())

    def test_scenario_contracts_are_selected_and_missing_id_fails(self):
        cases = json.loads((ROOT / "tests/fixtures/process/selection/cases.json").read_text())
        self.assertEqual(len(cases), 22)
        self.assertEqual(len({(c["profile"], c["industry"]) for c in cases}), 22)
        for c in cases:
            with self.subTest(case=c["input"]):
                self.assertTrue(c["expected"])
                industries = [c["industry"]] if c["industry"] else []
                rendered = xt.compose(FW, c["profile"], industries, c["scale"], True)

                def require(text):
                    levels = {m["id"]: m["level"] for line in text.splitlines() if (m := xt.ITEM_RE.match(line))}
                    self.assertEqual(levels.get(c["id"]), c["level"])

                require(rendered)
                stripped = "\n".join(
                    line
                    for line in rendered.splitlines()
                    if not ((match := xt.ITEM_RE.match(line)) and match["id"] == c["id"])
                )
                with self.assertRaises(AssertionError):
                    require(stripped)
