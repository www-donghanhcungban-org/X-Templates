"""T-5834 (R-63): `xt.py validate` đỏ khi mục đòi INP mà phần "Kiểm" chỉ đo bằng Lighthouse (lab, không đo INP)."""

import shutil
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt

DEMAND = "CWV p75 mobile: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1."
LAB_ONLY = f"{DEMAND} → Kiểm: `lhci autorun` assertions; job required. · Nguồn: web.dev/vitals"


def check(text: str, level: str = "MUST") -> list[str]:
    from xt_measure_claim import claim_errors

    return claim_errors([("02-profiles/x", 7, level, text)])


class RuleTest(unittest.TestCase):
    def test_lab_only_check_of_inp_is_red(self) -> None:
        for text in (LAB_ONLY, f"{DEMAND} → Kiểm: Lighthouse Performance ≥ 0.9."):
            with self.subTest(text=text):
                (found,) = check(text)
                self.assertTrue(found.startswith("02-profiles/x.md:7: mục MUST đòi INP"), found)
        self.assertEqual(len(check(LAB_ONLY, "SHOULD")), 1)

    def test_field_data_in_check_is_green(self) -> None:
        for field in ("RUM p75", "CrUX API", "thư viện `web-vitals`"):
            with self.subTest(field=field):
                self.assertEqual(check(f"{DEMAND} → Kiểm: Lighthouse CI + {field}."), [])

    def test_field_data_named_only_in_source_or_file_name_does_not_count(self) -> None:
        for tail in (
            "lhci · Nguồn: CrUX, RUM, web-vitals",
            "lhci; xem [`../07-frontend/performance-web-vitals.md`](../07-frontend/performance-web-vitals.md)",
        ):
            with self.subTest(tail=tail):
                self.assertEqual(len(check(f"{DEMAND} → Kiểm: {tail}")), 1)

    def test_controls_are_not_accused(self) -> None:
        for text in (
            "",
            DEMAND,  # không có phần Kiểm: việc của nhóm kiểm khác
            "LCP ≤ 2.5 s. → Kiểm: `lhci autorun`.",
            "Lighthouse: `total-blocking-time` (lab proxy cho INP). → Kiểm: `lighthouserc` assert.",
            f"{DEMAND} → Kiểm: đo tay trên máy thật.",
            "Đổi phần tử SINPUT. → Kiểm: Lighthouse.",
        ):
            with self.subTest(text=text):
                self.assertEqual(check(text), [])
        self.assertEqual(check(LAB_ONLY, "MAY"), [])

    def test_decomposed_unicode_is_still_seen(self) -> None:
        self.assertEqual(len(check(unicodedata.normalize("NFD", LAB_ONLY))), 1)

    def test_no_items_is_green(self) -> None:
        from xt_measure_claim import claim_errors

        self.assertEqual(claim_errors([]), [])


class ValidateWiringTest(unittest.TestCase):
    """Đường thật của `xt.py validate` trên bản chép khung."""

    def framework_with(self, check_text: str) -> list[str]:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        fw = tmp / "framework"
        shutil.copytree(ROOT / "framework", fw)
        module = fw / "02-profiles" / "web-app.md"
        text = module.read_text(encoding="utf-8")
        start = text.index("- [ ] `PRF-WEB-005`")
        end = text.index("\n", start)
        item = f"- [ ] `PRF-WEB-005` **MUST** {DEMAND} → Kiểm: {check_text}"
        module.write_text(f"{text[:start]}{item}{text[end:]}", encoding="utf-8")
        return [e for e in xt.validate(fw) if "đòi INP" in e]

    def test_lab_only_item_is_red(self) -> None:
        (found,) = self.framework_with("`lhci autorun`.")
        self.assertIn("02-profiles/web-app.md:", found)

    def test_control_item_with_field_data_is_green(self) -> None:
        self.assertEqual(self.framework_with("`lhci autorun`; từ M: CrUX."), [])

    def test_real_framework_is_green(self) -> None:
        self.assertEqual(xt.validate(ROOT / "framework"), [])


if __name__ == "__main__":
    unittest.main()
