"""T-4020: README không ghi cứng "bản đã gắn tag" (sửa tay mỗi lần cắt bản và lệch ngay khi tag mới ra) mà trỏ tới danh sách tag
trên GitHub; `validate` (mục của `xt.py checks`) từ chối dòng ghi cứng số phiên bản. T-5814 (R-23, R-24): cài từ thẻ phát hành
mới nhất, khối cài đặt ở đầu, bảng nêu đủ gói và mức hỗ trợ từng công cụ, danh sách ADR ở `docs/design-decisions.md`."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install
import xt

TAGS = "https://github.com/www-donghanhcungban-org/X-Templates/tags"


class ReadmeTagRuleTest(unittest.TestCase):
    def test_link_to_tag_list_passes(self):
        text = f"# X\n\nBản đã gắn tag: xem [danh sách tag]({TAGS}) hoặc `git describe --tags`.\n"
        self.assertEqual(xt.readme_tag_errors(text), [])

    def test_no_such_line_is_not_checked(self):
        self.assertEqual(xt.readme_tag_errors("# Dự án đích\n\nÁp dụng từ phiên bản v3.35.0.\n"), [])
        self.assertEqual(xt.readme_tag_errors(""), [])

    def test_pinned_version_is_rejected_in_every_form(self):
        for line in (
            "Bản đã gắn tag là [`v3.34.0`](https://github.com/o/r/tree/v3.34.0).",
            f"Bản đã gắn tag là v3.35.0, xem [tag]({TAGS}).",
            "Bản đã gắn tag là [mới nhất](https://github.com/o/r/tree/v10.0.0).",
        ):
            with self.subTest(line=line):
                errors = xt.readme_tag_errors(f"x\n{line}\n")
                self.assertEqual(len(errors), 1)
                self.assertIn("ghi cứng", errors[0])

    def test_line_without_tag_list_link_is_rejected(self):
        errors = xt.readme_tag_errors("Bản đã gắn tag: xem GitHub.\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("/tags", errors[0])

    def test_each_offending_line_is_reported_once(self):
        text = "Bản đã gắn tag là v1.0.0.\nBản đã gắn tag: xem GitHub.\n"
        self.assertEqual(len(xt.readme_tag_errors(text)), 2)


class ValidateIntegrationTest(unittest.TestCase):
    def test_real_readme_passes(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Bản đã gắn tag", text)  # dòng vẫn còn, ở dạng liên kết
        self.assertEqual(xt.readme_tag_errors(text), [])
        self.assertEqual([e for e in xt.validate(ROOT / "framework") if "gắn tag" in e], [])

    def test_validate_reports_a_pinned_readme_next_to_the_framework(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "framework").mkdir()
            (root / "README.md").write_text("Bản đã gắn tag là v3.34.0.\n", encoding="utf-8")
            errors = [e for e in xt.validate(root / "framework") if "gắn tag" in e]
            self.assertEqual(len(errors), 1)
            self.assertTrue(errors[0].startswith("README.md:"))
            (root / "README.md").write_text(f"Bản đã gắn tag: [tag]({TAGS}).\n", encoding="utf-8")
            self.assertEqual([e for e in xt.validate(root / "framework") if "gắn tag" in e], [])
            (root / "README.md").unlink()
            self.assertEqual([e for e in xt.validate(root / "framework") if "gắn tag" in e], [])

    def test_unreadable_readme_is_not_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "framework").mkdir()
            (root / "README.md").write_bytes(b"\xff\xfe\x00 khong phai utf-8 \xc3\x28")
            self.assertEqual(xt._check_readme_tag(root / "framework"), [])


REPO_URL = "https://github.com/www-donghanhcungban-org/X-Templates"
VI_ANCHOR = '<a id="tiếng-việt"></a>'
INSTALL_HEADINGS = ("## Use it for a project", "## Dùng cho một dự án")
DECISIONS = ROOT / "docs" / "design-decisions.md"


def halves() -> tuple[str, str]:
    """(nửa tiếng Anh, nửa tiếng Việt) của README gốc."""
    english, vietnamese = (ROOT / "README.md").read_text(encoding="utf-8").split(VI_ANCHOR)
    return english, vietnamese


def install_section(half: str, heading: str) -> str:
    return half.split(f"\n{heading}\n", 1)[1].split("\n## ", 1)[0]


def clone_lines() -> list[str]:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return [line for line in text.splitlines() if line.startswith("git clone ") and REPO_URL in line]


class InstallBlockTest(unittest.TestCase):
    def test_install_is_the_first_section_of_both_languages(self):
        for half, heading in zip(halves(), INSTALL_HEADINGS, strict=True):
            with self.subTest(heading):
                self.assertEqual(re.findall(r"(?m)^## .*$", half)[0], heading)
                self.assertIn("```bash\ngit clone ", install_section(half, heading))

    def test_clone_takes_the_newest_release_tag_without_a_hardcoded_version(self):
        lines = clone_lines()
        self.assertEqual(len(lines), 2)
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp) / "source", Path(tmp) / "clone"
            git = ["git", "-C", str(source), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
            git += ["-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"]
            subprocess.run(["git", "init", "-q", "-b", "main", str(source)], check=True)
            # v3.10.0 > v3.9.0 theo số, không theo chữ; bản rc và thẻ lạ không phải bản phát hành; main đi trước thẻ
            for subject, tag in (("a", "v3.9.0"), ("b", "v3.10.0"), ("c", "v3.11.0-rc1"), ("d", "vnext"), ("e", "")):
                subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", subject], check=True)
                if tag:
                    subprocess.run([*git, "tag", "-a", tag, "-m", tag], check=True)
            for line in lines:
                with self.subTest(line=line):
                    self.assertIsNone(re.search(r"v\d+\.\d+\.\d+", line))
                    command = line.replace(REPO_URL, source.as_uri()).replace("/tmp/x-templates", str(target))
                    subprocess.run(["bash", "-euo", "pipefail", "-c", command], check=True, capture_output=True)
                    at = subprocess.run(
                        ["git", "-C", str(target), "log", "-1", "--format=%s"],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(at.stdout.strip(), "b")
                    subprocess.run(["rm", "-rf", "--", str(target)], check=True)


class ReadmeTablesTest(unittest.TestCase):
    def test_every_pack_is_offered_in_both_languages(self):
        packs = sorted(p.name for p in (ROOT / "framework/templates/packs").iterdir() if p.is_dir())
        self.assertTrue(packs)
        for half, heading in zip(halves(), INSTALL_HEADINGS, strict=True):
            rows = [line for line in install_section(half, heading).splitlines() if line.startswith("| ")]
            for pack in packs:
                with self.subTest(heading=heading, pack=pack):
                    self.assertTrue(any(f"`{pack}`" in row.split("|")[1] for row in rows), "thiếu ở bảng chọn gói")

    def test_every_harness_has_a_support_level(self):
        for half, heading, proven, trial in zip(
            halves(), INSTALL_HEADINGS, ("Supported", "Hỗ trợ"), ("Experimental", "Thử nghiệm"), strict=True
        ):
            rows = [line.split("|") for line in install_section(half, heading).splitlines() if line.startswith("| ")]
            levels = {
                name: row[3].strip()
                for row in rows
                if len(row) > 4
                for name in re.findall(r"`(--harness [\w-]+|\.claude/)`", row[2])
            }
            with self.subTest(heading=heading):
                self.assertEqual(levels, {".claude/": proven, **{f"--harness {h}": trial for h in install.ADAPTERS}})


class DecisionIndexTest(unittest.TestCase):
    def test_adr_back_references(self):
        index = DECISIONS.read_text(encoding="utf-8")
        for later, earlier in {
            "0028": ("0023", "0024", "0027"),
            "0029": ("0008", "0009", "0014"),
            "0039": ("0034",),
            "0040": ("0017", "0018", "0019", "0031"),
            "0041": ("0031",),
        }.items():
            (target,) = (ROOT / "docs/adr").glob(f"{later}-*.md")
            for number in earlier:
                with self.subTest(original=number, later=later):
                    rows = [
                        line for line in index.splitlines() if line.startswith("| ") and number in line.split("|")[1]
                    ]
                    self.assertTrue(any(f"[ADR-{later}](adr/{target.name})" in row for row in rows))

    def test_adr_list_lives_in_docs_and_readme_points_to_it(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"(?m)^- \[ADR-\d{4}\]", readme))
        for half in halves():
            self.assertIn("(docs/design-decisions.md)", half)
        listed = re.findall(r"(?m)^- \[ADR-(\d{4})\]\(adr/(\d{4})-", DECISIONS.read_text(encoding="utf-8"))
        self.assertGreater(len(listed), 60)
        self.assertTrue(all(label == number for label, number in listed))


if __name__ == "__main__":
    unittest.main()
