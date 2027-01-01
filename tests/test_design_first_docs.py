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


WORKFLOW = "framework/06-design-ux/design-first-prototype-workflow.md"
MEMORY_TEMPLATE = "framework/templates/DESIGN-MEMORY.md"
MEMORY_KINDS = ("Pattern đã duyệt", "Pattern đã bác", "Lỗi tái diễn")
# Dạng dữ liệu nhạy cảm không được lọt vào mẫu: email, số điện thoại, khoá/token.
SENSITIVE_RES = (
    re.compile(r"[\w.+-]+@(?!example\.)[\w-]+\.[\w.]+"),
    re.compile(r"\b0\d{9,10}\b"),
    re.compile(r"\b(?:sk-|ghp_|xox[bap]-)[A-Za-z0-9_-]{8,}"),
)


class DesignMemoryTest(unittest.TestCase):
    """T-5722: ghi nhớ thiết kế theo dự án — chỗ lưu, ba loại hàng, nguồn bắt buộc, không dữ liệu nhạy cảm."""

    def setUp(self) -> None:
        self.workflow = read(WORKFLOW)
        self.body = self.workflow.split("## 9. Ghi nhớ thiết kế theo dự án", 1)[1].split("## 10.", 1)[0]
        self.template = read(MEMORY_TEMPLATE)

    def test_section_9_sits_between_limits_and_sources_and_is_in_the_toc(self) -> None:
        self.assertLess(self.workflow.index("## 8. Giới hạn đã biết"), self.workflow.index("## 9. Ghi nhớ"))
        self.assertLess(self.workflow.index("## 9. Ghi nhớ"), self.workflow.index("## 10. Chế độ gọn"))
        self.assertLess(self.workflow.index("## 10. Chế độ gọn"), self.workflow.index("## Nguồn"))
        self.assertIn("[Ghi nhớ](#9-ghi-nhớ-thiết-kế-theo-dự-án)", self.workflow)

    def test_table_has_the_three_kinds_each_with_a_required_source(self) -> None:
        rows = table_rows(self.body)
        self.assertEqual([r.strip("|").split("|")[0].strip() for r in rows], list(MEMORY_KINDS))
        for row in rows:
            cells = [c.strip() for c in row.strip("|").split("|")]
            self.assertEqual(len(cells), 3, row[:60])
            self.assertTrue(cells[2], "thiếu nguồn bắt buộc")

    def test_memory_is_not_the_approval_ledger_and_has_one_committed_home(self) -> None:
        self.assertIn("`docs/design-memory.md`", self.body)
        flat = " ".join(self.body.split())
        self.assertIn("không phải sổ duyệt", flat)
        self.assertIn("`DESIGN.json` vẫn là nơi duy nhất", flat)

    def test_rules_say_when_to_read_write_and_what_never_to_store(self) -> None:
        for needle in (
            "**Đọc:**",
            "**Ghi:**",
            "Hàng không có nguồn thì không ghi",
            "**Không ghi:**",
            "dữ liệu người dùng thật",
            "token",
            "Dữ liệu mẫu tổng hợp của prototype được phép",
            "**Bỏ hàng:**",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.body)

    def test_template_has_the_three_tables_and_the_same_rules(self) -> None:
        for kind in MEMORY_KINDS:
            with self.subTest(kind=kind):
                self.assertIn(f"## {kind}", self.template)
        self.assertIn("docs/design-memory.md", self.template)
        self.assertIn("Hàng không có nguồn thì không ghi", self.template)
        self.assertIn("**Không ghi**", self.template)
        self.assertIn("từ lần xuất hiện thứ hai", self.template)

    def test_template_carries_no_sensitive_looking_data(self) -> None:
        for pattern in SENSITIVE_RES:
            with self.subTest(pattern=pattern.pattern[:24]):
                self.assertIsNone(pattern.search(self.template))

    def test_sensitive_patterns_do_catch_what_they_claim_to(self) -> None:
        for sample in ("a.b@gmail.com", "0912345678", "ghp_abcdefghij12", "sk-abcdefghijkl"):
            with self.subTest(sample=sample):
                self.assertTrue(any(p.search(sample) for p in SENSITIVE_RES))
        self.assertIsNone(SENSITIVE_RES[0].search("ten@example.com"))

    def test_template_is_indexed_and_its_link_resolves(self) -> None:
        index = read("framework/templates/README.md")
        self.assertIn("[`DESIGN-MEMORY.md`](DESIGN-MEMORY.md)", index)
        link = re.search(r"\]\((\.\./06-design-ux/design-first-prototype-workflow\.md)#([^)]+)\)", self.template)
        self.assertIsNotNone(link)
        assert link is not None
        self.assertTrue((ROOT / "framework/templates" / link.group(1)).resolve().exists())
        self.assertIn(f"](#{link.group(2)})", self.workflow.split("**Mục lục:**", 1)[1].split("## 1.", 1)[0])


class MeasuredLimitsTest(unittest.TestCase):
    """T-5721/T-5722: phần giới hạn và sau duyệt nói đúng điều phép đo đã cho thấy, không hơn."""

    def setUp(self) -> None:
        self.workflow = read(WORKFLOW)

    def test_section_8_no_longer_claims_there_is_no_measurement(self) -> None:
        limits = " ".join(self.workflow.split("## 8. Giới hạn đã biết", 1)[1].split("## 9.", 1)[0].split())
        self.assertNotIn("Chưa có số đo", limits)
        needles = (
            "chưa chứng minh hiệu quả",
            "p = 0,28",
            "+8, +4",
            "43–71 %",
            "p = 0,81",
            "1,95 lần",
            "không đo được lợi ích chính",
        )
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertIn(needle, limits)
        self.assertIn("DESIGN-FIRST-BENCH.md", limits)
        self.assertTrue((ROOT / "docs/ops/DESIGN-FIRST-BENCH.md").exists())

    def test_framework_doc_does_not_link_into_repo_only_docs(self) -> None:
        # `docs/` của repo khung không được cài sang dự án đích: liên kết vào đó hỏng ở bản cài (doctor ✗).
        self.assertNotRegex(self.workflow, r"\]\((?:\.\./)+docs/")
        self.assertNotRegex(read(MEMORY_TEMPLATE), r"\]\((?:\.\./)+docs/")

    def test_section_6_requires_cleaning_or_isolating_the_prototype_layer(self) -> None:
        after = self.workflow.split("## 6. Sau khi duyệt", 1)[1].split("## 7.", 1)[0]
        self.assertIn("Lớp giả lập của prototype không đi vào bản thật", after)
        self.assertIn("cờ tường minh", after)
        self.assertIn("ghi D-NNN", after)


class LiteModeTest(unittest.TestCase):
    """T-5735: chế độ gọn cắt khoản tốn kém đã đo, không cắt kiểm trình duyệt hay cổng duyệt."""

    def setUp(self) -> None:
        text = read(WORKFLOW)
        self.section = text.split("## 10. Chế độ gọn và chặn mở rộng phạm vi", 1)[1].split("## Nguồn", 1)[0]
        self.flat = " ".join(self.section.split())

    def test_entry_condition_is_numeric(self) -> None:
        for needle in ("không quá hai API mới", "một luồng", "Ghi `lite` vào PLAN hoặc D-NNN"):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.flat)

    def test_lite_does_not_cut_browser_check_or_the_approval_gate(self) -> None:
        self.assertIn("không bỏ** prototype chạy được, các trạng thái, kiểm bằng trình duyệt và cổng duyệt", self.flat)
        row = next(r for r in table_rows(self.section) if r.startswith("| Kiểm "))
        self.assertIn("không cắt khoản này", row)

    def test_six_scope_guards_are_numbered_and_name_their_limits(self) -> None:
        numbered = re.findall(r"^\d\. \*\*", self.section, re.M)
        self.assertEqual(len(numbered), 6)
        for needle in (
            "hai trang anh em",
            "Không refactor trang cũ",
            "Vượt 15 %",
            "Không dựng thứ chưa được giao",
            "Một kịch bản kiểm duy nhất",
            "80 % trần lượt",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.flat)

    def test_numbers_come_from_the_measured_footprints_and_are_not_claimed_as_proven(self) -> None:
        bench = read("docs/ops/DESIGN-FIRST-BENCH.md")
        for measured in ("+1416", "+912", "+1312", "+886"):
            with self.subTest(measured=measured):
                self.assertIn(measured, self.flat)
                self.assertIn(measured.lstrip("+"), bench.replace(",", "").replace(".", ""))
        self.assertIn("chưa được đo riêng", self.flat)
        self.assertIn("không khai chế độ gọn là đủ để hạ chi phí", self.flat)
        self.assertNotIn("không được khai trước", self.flat)

    def test_it_links_to_the_kit_and_the_toc_lists_the_section(self) -> None:
        self.assertIn("../templates/prototype-kit/README.md", self.section)
        self.assertIn("(#10-chế-độ-gọn-và-chặn-mở-rộng-phạm-vi)", read(WORKFLOW))


SKILL_COPIES = (".claude/skills/factory/SKILL.md", ".agents/skills/factory/SKILL.md")
ADR_DEFAULT = "docs/adr/0169-design-first-default-route.md"


def route_row(text: str, route: str) -> str:
    """Dòng bảng chọn đường của một tệp, theo tên đường; rỗng khi không có."""
    return next((line for line in text.splitlines() if line.startswith(f"| `{route}` |")), "")


class DefaultRouteTest(unittest.TestCase):
    """T-5736: `design_first` là mặc định cho việc giao diện không tầm thường; bốn nơi nói cùng một điều."""

    def test_both_skill_copies_are_identical_and_name_the_default(self) -> None:
        first, second = (read(path) for path in SKILL_COPIES)
        self.assertEqual(first, second)
        row = route_row(first, "design_first")
        for needle in ("Mặc định cho mọi việc có giao diện không tầm thường", "ADR-0169", "D-876"):
            with self.subTest(needle=needle):
                self.assertIn(needle, row)

    def test_existing_design_system_is_the_lite_variant_everywhere(self) -> None:
        for path in (*SKILL_COPIES, WORKFLOW, SPEC):
            row = route_row(read(path), "existing_design_system")
            with self.subTest(path=path):
                self.assertIn("Biến thể gọn của `design_first`", row)
                self.assertIn("không quá hai API mới", row)

    def test_every_file_lists_all_five_routes_and_keeps_the_non_default_ones(self) -> None:
        for path in (*SKILL_COPIES, WORKFLOW, SPEC):
            text = read(path)
            for route in ("design_first", "existing_design_system", "fast_ui_change", "non_ui", "uncertain"):
                with self.subTest(path=path, route=route):
                    self.assertTrue(route_row(text, route), "thiếu dòng đường")

    def test_default_does_not_lower_the_approval_gate(self) -> None:
        adr = read(ADR_DEFAULT)
        flat = " ".join(adr.split())
        for needle in ("Không đổi cổng duyệt", "D-870", "không hạ cổng nào", "Đường lùi và điều kiện lùi"):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)

    def test_every_place_that_names_the_approval_line_follows_d870(self) -> None:
        """Bản rà T-5726: skill, phương pháp và SPEC từng bảo khai `khách` ở mọi dự án, trái D-870 và ADR-0169."""
        for path in (*SKILL_COPIES, WORKFLOW, SPEC):
            flat = " ".join(read(path).split())
            with self.subTest(path=path):
                self.assertNotIn("Chỉ để `không` khi", flat)
                self.assertNotIn("Chỉ bỏ khi chủ dự án chọn", flat)
                self.assertRegex(flat, r"`Duyệt thiết kế`.{0,120}`không`.{0,40}tự dùng")
                self.assertIn("`khách`", flat)
                self.assertIn("ADR-0108", flat)

    def test_design_submit_is_only_ever_told_for_a_client_declared_project(self) -> None:
        """Bản rà delta T-5726 (🔴): `stage design-submit` tạo sổ và khoá dòng khai thành `khách` (ADR-0108)."""
        for path in (*SKILL_COPIES, WORKFLOW, SPEC):
            flat = " ".join(read(path).split())
            starts = [m.start() for m in re.finditer(r"stage design-submit", flat)]
            self.assertTrue(starts, path)
            for start in starts:
                with self.subTest(path=path, at=start):
                    self.assertIn("khách", flat[max(0, start - 260) : start])
        baseline = "framework/templates/DESIGN-BASELINE.md"
        for path in (*SKILL_COPIES, WORKFLOW, SPEC, baseline):
            flat = " ".join(read(path).split())
            for found in re.finditer(r"`(?:stage )?design-submit` lại", flat):
                with self.subTest(path=path, resubmit=found.start()):
                    self.assertIn("khách", flat[max(0, found.start() - 320) : found.start()])
        # Các câu vô điều kiện bản rà delta đã bắt: dự án `không` đi tới đó sẽ tạo sổ và tự khoá mình.
        unconditional = (
            "Đổi thiết kế sau khi duyệt: sửa baseline",
            "cập nhật baseline và trình lại. Ca nằm giữa",
            "Bản sau sửa nội dung tại chỗ rồi trình lại",
            "- Sau duyệt mới làm backend theo hợp đồng.",
        )
        for path in (*SKILL_COPIES, WORKFLOW, baseline):
            flat = " ".join(read(path).split())
            for phrase in unconditional:
                with self.subTest(path=path, phrase=phrase):
                    self.assertNotIn(phrase, flat)
        self.assertIn(
            "khai `không` thì chỉ commit",
            " ".join(read("framework/templates/packs/web-api-ts/starter/tests_e2e/pack_prototype.py").split()),
        )
        for path in (*SKILL_COPIES, WORKFLOW):
            flat = " ".join(read(path).split())
            with self.subTest(path=path, need="khai không không trình"):
                self.assertRegex(flat, r"(?i)khai `không`[^.]{0,80}(không chạy|\*\*không\*\* chạy)")

    def test_adr_separates_the_default_from_the_effectiveness_claim(self) -> None:
        flat = " ".join(read(ADR_DEFAULT).split())
        self.assertIn("không phải kết luận rằng đường này hiệu quả hơn", flat)
        self.assertIn("chưa đủ để kết luận", flat)
        self.assertIn("p = 0,28", flat)

    def test_adr_0168_points_to_the_extension_and_the_adr_links_resolve(self) -> None:
        self.assertIn("0169-design-first-default-route.md", read("docs/adr/0168-design-first-product-factory.md"))
        adr = read(ADR_DEFAULT)
        for target in RELATIVE_LINK_RE.findall(adr):
            with self.subTest(target=target):
                self.assertTrue((ROOT / "docs/adr" / target).resolve().exists(), target)

    def test_decisions_back_the_adr(self) -> None:
        decisions = read("docs/autopilot/DECISIONS.md")
        for decision in ("D-876", "D-877", "D-878"):
            with self.subTest(decision=decision):
                self.assertIn(f"### {decision}", decisions)
                self.assertIn(decision, read(ADR_DEFAULT))


DS_MODULE = "framework/06-design-ux/design-system-and-tokens.md"


def checklist_row(text: str, item_id: str) -> str:
    return next((line for line in text.splitlines() if line.startswith(f"- [ ] `{item_id}`")), "")


class RequirementIdsTest(unittest.TestCase):
    """T-5725: đường Design-First có ID yêu cầu trong module 06-design-ux, mỗi ID có cách kiểm và nguồn."""

    def setUp(self) -> None:
        self.text = read(DS_MODULE)

    def test_two_new_should_ids_follow_the_last_existing_one(self) -> None:
        ids = re.findall(r"^- \[ \] `(UX-DS-\d{3})`", self.text, re.M)
        self.assertEqual(ids, sorted(ids), "ID phải xếp theo thứ tự")
        self.assertEqual(len(ids), len(set(ids)), "ID không được trùng")
        self.assertEqual(ids[-3:], ["UX-DS-024", "UX-DS-025", "UX-DS-026"])
        for item_id in ("UX-DS-025", "UX-DS-026"):
            with self.subTest(item_id=item_id):
                row = checklist_row(self.text, item_id)
                self.assertIn(f"`{item_id}` **SHOULD**", row)
                self.assertIn("→ Kiểm:", row)
                self.assertIn("· Nguồn:", row)

    def test_requirements_state_the_default_the_lite_mode_and_the_cleanup_rule(self) -> None:
        first = checklist_row(self.text, "UX-DS-025")
        for needle in (
            "design-first-prototype-workflow.md",
            "chế độ gọn",
            "không quá hai API mới",
            "(design: prototype)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, first)
        second = checklist_row(self.text, "UX-DS-026")
        for needle in ("cờ tường minh", "D-NNN", "prototype-kit/README.md", "git ls-files | grep"):
            with self.subTest(needle=needle):
                self.assertIn(needle, second)

    def test_links_in_the_new_rows_resolve_and_the_module_date_moved(self) -> None:
        base = ROOT / "framework/06-design-ux"
        for item_id in ("UX-DS-025", "UX-DS-026"):
            for target in re.findall(r"\]\(([^)\s#]+)", checklist_row(self.text, item_id)):
                with self.subTest(item_id=item_id, target=target):
                    self.assertTrue((base / target).resolve().exists())
        moved = re.search(r"^updated: (\d{4}-\d{2}-\d{2})$", self.text.split("---", 2)[1], re.M)
        self.assertIsNotNone(moved)
        self.assertGreaterEqual(moved[1], "2026-12-17")

    def check_patterns(self) -> tuple[re.Pattern[str], re.Pattern[str]]:
        """Hai biểu thức lấy thẳng từ lệnh Kiểm của UX-DS-026 trong tài liệu, không khai lại ở test."""
        line = next(row for row in self.text.splitlines() if "`UX-DS-026`" in row)
        command = re.search(r"Kiểm: `(git ls-files[^`]*)`", line)
        assert command is not None
        found = re.findall(r"grep -E\w* '([^']+)'", command.group(1))
        assert len(found) == 2
        return re.compile(found[0]), re.compile(found[1], re.IGNORECASE)

    def flagged(self, path: str) -> bool:
        match, exempt = self.check_patterns()
        return bool(match.search(path)) and not exempt.search(path)

    def test_the_grep_in_ux_ds_026_counts_real_mock_paths_only(self) -> None:
        hits = (
            "src/mock-api.js",
            "src/prototype/boot.js",
            "src/ui/mock.ts",
            "apps/dhcb/src/_prototype/mockApi.ts",
            "src/mocks/handlers.ts",
            "app/_prototype/mock-api.ts",
            "public/mock-api.js",
            "src/mockApi.ts",
            "public/mockApi.js",
            "src/data/mockData.ts",
            "src/api/mockServer.ts",
            "src/api/items.mock.ts",
            "src/Prototype/Boot.tsx",
            # AUD-DOC-353
            "src/mockapi.ts",
            "src/data/MOCK_DATA.json",
            "src/mocking/server.ts",
            "src/msw/handlers.ts",
            "app/(prototype)/page.tsx",
        )
        for hit in hits:
            with self.subTest(path=hit):
                self.assertTrue(self.flagged(hit))
        misses = (
            "src/prototypes-list.ts",
            "src/mockingbird.ts",
            "src/notes-ui/app.js",
            "prototype/boot.js",
            "tests/mock-edge.test.mjs",
            "apps/web/e2e/mocks/server.ts",
            "docs/mock-notes.md",
            "app/api/items/route.ts",
            "apps/web/prototype/boot.ts",
            ".github/workflows/prototype.yml",
            "prototype.config.ts",
            "test-utils/mocks.ts",
            "cypress/support/mocks.ts",
            ".storybook/mocks/handlers.ts",
            "fixtures/mock-users.json",
            "Tests/MockHelper.ts",
            "src/__mocks__/api.ts",
            # AUD-DOC-353
            "spec/mocks/api.rb",
            "pkg/testdata/mock.json",
            "app/src/androidTest/java/MockServer.kt",
            "tests_e2e/mocks/server.py",
            "prototype.config.mjs",
        )
        for miss in misses:
            with self.subTest(path=miss):
                self.assertFalse(self.flagged(miss))


class LeanPathAndErrataTest(unittest.TestCase):
    """AUD-DOC-346: một điều kiện đường gọn ở mọi tài liệu hiện hành, và đính chính cho ADR-0168 (ADR không sửa)."""

    ROOT = Path(__file__).resolve().parent.parent
    THRESHOLD_FILES = (
        "framework/06-design-ux/design-first-prototype-workflow.md",
        "framework/06-design-ux/design-system-and-tokens.md",
        "docs/specs/SPEC-design-first-product-factory.md",
        "docs/adr/0169-design-first-default-route.md",
        ".claude/skills/factory/SKILL.md",
        ".agents/skills/factory/SKILL.md",
    )

    def plain(self, rel: str) -> str:
        return " ".join((self.ROOT / rel).read_text(encoding="utf-8").replace("*", "").split())

    def test_every_current_document_draws_the_line_between_two_and_three_apis(self) -> None:
        for rel in self.THRESHOLD_FILES:
            with self.subTest(file=rel):
                text = self.plain(rel)
                self.assertIn("không quá hai API mới và một luồng", text)
                self.assertNotRegex(text, r"(không quá|≤) (ba|3) API")
        spec = self.plain("docs/specs/SPEC-design-first-product-factory.md")
        self.assertIn("Từ ba API mới hoặc từ hai luồng thì đi đường đầy đủ", spec)

    def test_the_spec_corrects_adr_0168_with_paths_that_exist(self) -> None:
        spec = self.plain("docs/specs/SPEC-design-first-product-factory.md")
        erratum = spec.split("Đính chính ADR-0168", 1)
        self.assertEqual(len(erratum), 2)
        for rel in ("scripts/xt_design_receipt.py", "scripts/xt_design_lint.py", "docs/ops/DESIGN-FIRST-BENCH.md"):
            self.assertIn(Path(rel).name, erratum[1])
            self.assertTrue((self.ROOT / rel).is_file(), rel)


if __name__ == "__main__":
    unittest.main()
