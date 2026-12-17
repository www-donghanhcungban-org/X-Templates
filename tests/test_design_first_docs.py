"""Giữ các mục của ghi chú nghiên cứu Design-First (T-5701); các task sau thêm test vào cùng tệp."""

import importlib
from pathlib import Path
import re
import sys
from typing import Any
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


SPEC = "docs/specs/SPEC-design-first-product-factory.md"
RECEIPT_TABLE_TITLE = "### Đối chiếu trường receipt (T-5702, D-871)"


class _Clock:
    def now_iso(self) -> str:
        return "2026-12-17T00:00:00Z"


def deploy_receipt_fields() -> set[str]:
    """Các khoá THẬT của `dev_receipt`, lấy từ mã chứ không chép tay."""
    scripts = str(ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        xt_deploy: Any = importlib.import_module("xt_deploy")
        clock: Any = _Clock()
        return set(xt_deploy.dev_receipt(clock, {}, [], "").keys())
    finally:
        sys.path.remove(scripts)


class ReceiptDecisionTest(unittest.TestCase):
    """T-5702: SPEC §11 câu 4 đã quyết bằng D-871 và bảng đối chiếu phủ mọi trường receipt triển khai."""

    def setUp(self) -> None:
        self.spec = read(SPEC)
        start = self.spec.index(RECEIPT_TABLE_TITLE)
        self.table = self.spec[start:]

    def test_question_4_is_decided_with_decision_id(self) -> None:
        line = next(x for x in self.spec.splitlines() if x.startswith("4. "))
        self.assertIn("**Đã quyết (D-871)", line)
        self.assertIn("receipt riêng", line)

    def test_decision_d871_is_recorded(self) -> None:
        self.assertRegex(read("docs/autopilot/DECISIONS.md"), r"D-871")

    def test_table_names_every_field_of_the_deploy_receipt(self) -> None:
        fields = deploy_receipt_fields()
        self.assertTrue(fields, "dev_receipt không trả trường nào")
        missing = sorted(f for f in fields if f"| `{f}` |" not in self.table)
        self.assertEqual(missing, [], "bảng đối chiếu thiếu trường của receipt triển khai")

    def test_table_lists_what_the_prototype_needs_and_deploy_lacks(self) -> None:
        for need in ("loại bản", "phiên bản dữ liệu mẫu", "trình duyệt", "bề rộng", "digest manifest"):
            self.assertIn(need, self.table)

    def test_premise_deploy_subject_schema_is_still_closed(self) -> None:
        # Nếu validator mở ra (không còn đúng ba khoá) thì lý do của D-871 đổi: phải quyết lại, không tự xanh.
        source = read("scripts/xt.py")
        self.assertIn('subject.keys() == {"head", "content", "digest"}', source)


BASELINE = "framework/templates/DESIGN-BASELINE.md"
FEEDBACK_STATUSES = ("Yêu cầu sửa", "Đã sửa", "Quyết không làm", "Hỏi lại")


def ledger_statuses() -> tuple[str, ...]:
    """Ba trạng thái THẬT của sổ thiết kế, lấy từ `scripts/xt_design.py` chứ không chép tay."""
    scripts = str(ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        design: Any = importlib.import_module("xt_design")
        return tuple(design.STATUSES)
    finally:
        sys.path.remove(scripts)


class ReviewerFeedbackTemplateTest(unittest.TestCase):
    """T-5717: nhận xét của người duyệt thành task hoặc quyết định có mã; sổ không có trạng thái từ chối."""

    def setUp(self) -> None:
        self.text = read(BASELINE)
        self.body = section(self.text, 8)

    def test_section_8_follows_section_7_inside_the_template_fence(self) -> None:
        self.assertTrue(self.body.startswith("## 8. Nhận xét của người duyệt và cách xử lý"))
        self.assertLess(self.text.index("## 7. "), self.text.index("## 8. "))
        self.assertLess(self.text.index("## 8. "), self.text.rindex("```"))

    def test_table_has_six_columns_with_a_coded_output(self) -> None:
        rows = [line for line in self.body.splitlines() if line.startswith("|")]
        header = [c.strip() for c in rows[0].strip("|").split("|")]
        self.assertEqual(len(header), 6)
        self.assertIn("Đầu ra có mã", header)
        for row in table_rows(self.body):
            self.assertEqual(len(row.strip("|").split("|")), 6, row[:60])

    def test_every_feedback_status_is_named(self) -> None:
        for status in FEEDBACK_STATUSES:
            with self.subTest(status=status):
                self.assertIn(status, self.body)

    def test_each_outcome_points_to_a_real_command_or_plan_tag(self) -> None:
        needles = ("stage design-reopen --reason", "xt.py loop decide", "(design: prototype; sau: <ID-task-prototype>)")
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertIn(needle, self.body)
        self.assertNotIn("after:", self.body)

    def test_template_says_there_is_no_reject_state_and_matches_the_ledger(self) -> None:
        states = ledger_statuses()
        self.assertEqual(states, ("none", "awaiting_approval", "approved"))
        self.assertIn('Sổ không có trạng thái "từ chối"', self.body)
        for state in states:
            self.assertIn(f"`{state}`", self.body)

    def test_silence_and_reactions_are_not_feedback_rows(self) -> None:
        self.assertIn("Im lặng, mở địa chỉ, biểu tượng cảm xúc", self.body)
        self.assertIn("không tạo hàng", self.body)

    def test_unanswered_feedback_blocks_resubmission(self) -> None:
        self.assertIn("còn `Mở` thì không trình lại", self.body)


SECTION_9_TITLE = "## 9. Skill thiết kế bên ngoài: giấy phép, commit, telemetry (T-5703)"
# Khoá văn bản của sáu nguồn trong bảng mục 9, theo thứ tự ghi chú nghiên cứu dẫn.
EXTERNAL_KEYS = ("frontend-design", "web-design-guidelines", "Taste", "Impeccable", "DESIGN.md", "OpenAI")
SHA_PREFIX_RE = re.compile(r"`[0-9a-f]{8}`")


class ExternalSkillsSectionTest(unittest.TestCase):
    """T-5703: giấy phép, commit và telemetry của các skill thiết kế ngoài, tra ngày 2026-12-17."""

    def setUp(self) -> None:
        self.text = read(RESEARCH)
        self.body = section(self.text, 9)
        self.rows = table_rows(self.body)

    def test_section_9_follows_section_8_with_exact_title(self) -> None:
        self.assertIn(SECTION_9_TITLE, self.text)
        self.assertLess(self.text.index(SECTION_8_TITLE), self.text.index(SECTION_9_TITLE))

    def test_every_source_has_a_row_with_five_cells(self) -> None:
        for key in EXTERNAL_KEYS:
            with self.subTest(source=key):
                self.assertTrue(any(key in row for row in self.rows), f"thiếu hàng cho {key}")
        for row in self.rows:
            self.assertEqual(len(row.strip().strip("|").split("|")), 5, row[:80])

    def test_every_row_states_license_and_commit_or_says_it_is_missing(self) -> None:
        for row in self.rows:
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            license_cell, commit_cell = cells[1], cells[2]
            with self.subTest(source=cells[0][:40]):
                self.assertTrue(license_cell, "ô giấy phép rỗng")
                self.assertTrue(SHA_PREFIX_RE.search(commit_cell) or "không nêu" in commit_cell, commit_cell)

    def test_sources_with_hooks_or_network_are_flagged(self) -> None:
        by_key = {key: next(r for r in self.rows if key in r) for key in ("Taste", "Impeccable")}
        for key, row in by_key.items():
            with self.subTest(source=key):
                self.assertIn("hook", row)
        self.assertIn("telemetry", by_key["Impeccable"])

    def test_gaps_are_named_not_hidden(self) -> None:
        self.assertIn("**Chưa xác minh:**", self.body)
        for gap in ("Taste", "bản `frontend-design` của Anthropic", "stitch.google.com"):
            self.assertIn(gap, self.body)

    def test_section_4_points_to_section_9_and_drops_the_old_claim(self) -> None:
        four = section(self.text, 4)
        self.assertIn("#9-skill-thiết-kế-bên-ngoài", four)
        self.assertNotIn("không đọc được\n  các repo đó", four)
        self.assertIn("2026-12-17", self.body)


if __name__ == "__main__":
    unittest.main()
