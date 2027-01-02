from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


class DesignQualityDocsTest(unittest.TestCase):
    def test_brief_captures_product_identity_and_anti_goals(self):
        brief = read("framework/templates/DESIGN-BRIEF.md")
        for field in ("Bản sắc sản phẩm", "Signature element", "Anti-goals"):
            with self.subTest(field=field):
                self.assertIn(field, brief)

    def test_design_options_compare_real_direction_not_only_decoration(self):
        options = read("framework/templates/DESIGN-OPTIONS.md")
        self.assertIn("Khác biệt thực chất về cấu trúc/interaction/art direction", options)
        self.assertIn("khác gì ngoài màu/bo góc", options)

    def test_visual_critique_uses_contextual_signals_not_absolute_style_bans(self):
        method = read("framework/06-design-ux/visual-refinement.md")
        self.assertIn("Tín hiệu cần đặt câu hỏi, không phải lệnh cấm", method)
        self.assertIn("Không tự động fail", method)
        self.assertIn("false-positive", method)
        self.assertIn("rationale/waiver", method)

    def test_quality_review_records_genericity_and_false_positive(self):
        review = read("framework/templates/DESIGN-QUALITY-REVIEW.md")
        self.assertIn("Phản biện AI Slop", review)
        self.assertIn("Genericity test", review)
        self.assertIn("False-positive check", review)

    def test_ui_design_workflow_invokes_contextual_critique(self):
        workflow = read("framework/06-design-ux/interface-design-workflow.md")
        self.assertIn("visual-refinement.md#6-phản-biện-giao-diện-generic", workflow)

    def test_industry_taste_rows_carry_evidence_and_stay_reference(self):
        """ADR-0179: dòng ngành nào cũng ghi mức bằng chứng; skill dẫn tới bảng, không có bước giao agent chọn hướng."""
        table = read("framework/06-design-ux/industry-taste.md").split("## 2. Bảng ngành")[1].split("## 3.")[0]
        rows = [line.strip("|").split("|") for line in table.splitlines() if line.startswith("|")]
        rows = [[cell.strip() for cell in row] for row in rows if row[0].strip() not in ("Ngành", "---")]
        self.assertGreaterEqual(len(rows), 30)
        self.assertEqual(len({row[0] for row in rows}), len(rows), "trùng ngành")
        self.assertEqual(len({row[5] for row in rows}), len(rows), "hai ngành chung một chuyển động")
        for row in rows:
            with self.subTest(row[0]):
                self.assertEqual(len(row), 7)
                self.assertGreater(len(row[5]), 20, "thiếu chuyển động riêng")
                self.assertRegex(row[6], r"^[ĐMS]( \(màu\))?(, [ĐMS]( \(màu\))?)?$")
        skill = read(".claude/skills/ui-design/SKILL.md")
        self.assertIn("06-design-ux/industry-taste.md", skill)
        self.assertNotIn("DESIGN-JUDGE", skill)

    def test_ten_styles_have_a_trial_and_both_skill_copies_route_to_them(self):
        """T-5990: cả 10 hướng có dòng cấu trúc và ca thử; hai bản skill giữ cùng đường gọi và giới hạn."""
        method = read("framework/06-design-ux/style-and-motion.md")

        def styles(header: str) -> list[str]:
            table = method.split(header, 1)[1].split("\n\n", 1)[0]
            return [line.split("|")[1].strip() for line in table.splitlines()[2:]]

        structure = styles("| Hướng | Bối cảnh và cấu trúc |")
        trials = styles("| Hướng và tên thường gặp |")
        pairs = (
            ("Swiss / tối giản", "Swiss / Minimalism"),
            ("Biên tập", "Editorial"),
            ("Sang trọng tiết chế", "Quiet Luxury"),
            ("Công cụ dữ liệu", "Công cụ dữ liệu"),
            ("Bento", "Bento"),
            ("Material / thích ứng", "Material / Adaptive"),
            ("Kính mờ / phân lớp", "Glassmorphism"),
            ("Neo-brutalism", "Neo-brutalism"),
            ("Minh họa hữu cơ", "Minh họa hữu cơ"),
            ("Không gian / 3D", "Spatial / 3D"),
        )
        self.assertEqual(list(zip(structure, trials, strict=True)), list(pairs))
        for copy in (".claude", ".agents"):
            with self.subTest(copy=copy):
                skill = " ".join(read(f"{copy}/skills/ui-design/SKILL.md").split())
                self.assertIn("06-design-ux/style-and-motion.md", skill)
                self.assertIn("ghi bằng chứng và đề xuất rồi dừng trước khi sửa", skill)
                self.assertIn("Không ép sửa nhỏ thành vòng đổi phong cách", skill)


if __name__ == "__main__":
    unittest.main()
