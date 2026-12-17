"""Giữ các mục của ghi chú nghiên cứu Design-First (T-5701); các task sau thêm test vào cùng tệp."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
RESEARCH = "research/2026-12-17-design-first-product-factory.md"
SECTION_8_TITLE = "## 8. Bảng chồng lấn và xung đột với phần đã có"
RELATIVE_LINK_RE = re.compile(r"\]\(((?:\.\./|docs/)[^)\s#]+)(?:#[^)]*)?\)")
# Khoá văn bản của bảy đối tượng trong bảng chồng lấn.
OVERLAP_KEYS = ("ADR-0075", "ADR-0083", "ADR-0144", "ADR-0058", "receipt", "nghiệm thu", "Pilot 2")


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def section(text: str, number: int) -> str:
    """Thân mục `## <number>. …` tới tiêu đề `## ` kế tiếp (hoặc hết tệp); rỗng khi không có mục."""
    match = re.search(rf"^## {number}\. .*$", text, re.M)
    if match is None:
        return ""
    rest = text[match.end() :]
    following = re.search(r"^## ", rest, re.M)
    return match.group(0) + "\n" + (rest[: following.start()] if following else rest)


def table_rows(body: str) -> list[str]:
    """Các dòng dữ liệu của bảng Markdown đầu tiên (bỏ tiêu đề và dòng phân cách)."""
    lines = [line for line in body.splitlines() if line.startswith("|")]
    return [line for line in lines[2:]]


class OverlapSectionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read(RESEARCH)
        self.section8 = section(self.text, 8)

    def test_section_8_heading_exists_after_section_7(self) -> None:
        self.assertIn(SECTION_8_TITLE, self.text)
        self.assertLess(self.text.index("## 7. "), self.text.index(SECTION_8_TITLE))

    def test_table_has_exactly_seven_rows(self) -> None:
        self.assertEqual(len(table_rows(self.section8)), 7)

    def test_table_covers_all_seven_subjects(self) -> None:
        rows = " ".join(table_rows(self.section8))
        for key in OVERLAP_KEYS:
            with self.subTest(key=key):
                self.assertIn(key, rows)

    def test_every_row_has_five_cells(self) -> None:
        for row in table_rows(self.section8):
            with self.subTest(row=row[:40]):
                self.assertEqual(len(row.strip().strip("|").split(" | ")), 5)

    def test_conflict_list_follows_the_table(self) -> None:
        self.assertIn("### Xung đột cần quyết", self.section8)

    def test_relative_links_point_to_existing_files(self) -> None:
        links = RELATIVE_LINK_RE.findall(self.section8)
        self.assertGreater(len(links), 0)
        base = (ROOT / RESEARCH).parent
        for link in links:
            with self.subTest(link=link):
                target = (base / link) if link.startswith("../") else (ROOT / link)
                self.assertTrue(target.resolve().is_file())


class ViteAdvisoryStatusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read(RESEARCH)

    def test_section_3_says_vite_advisory_was_fixed_in_pr_1272(self) -> None:
        body = section(self.text, 3)
        self.assertIn("#1272", body)
        self.assertNotIn("Ngoài phạm vi PR #1270", body)

    def test_section_6_says_vite_advisory_was_fixed_in_pr_1272(self) -> None:
        body = section(self.text, 6)
        self.assertIn("#1272", body)
        self.assertNotIn("cần xử lý riêng", body)

    def test_section_6_keeps_advisory_id(self) -> None:
        self.assertIn("GHSA-p4f5-76q4-ffq7", section(self.text, 6))


if __name__ == "__main__":
    unittest.main()
