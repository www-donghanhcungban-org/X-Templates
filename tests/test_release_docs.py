"""Chữ mà dự án đích đọc khi nâng bản phải khớp mã: danh sách tệp phải gộp của gói `web-api-ts` so với diff thật từ
thẻ phát hành, điều kiện chạy bộ test của gói, id ca đột biến, và tên audit Lighthouse mà khung bảo dự án kiểm.

Để riêng khỏi `test_packs`: job `acceptance` của `pack-web-api.yml` chạy tệp đó trên bản checkout nông, không có thẻ."""

from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK_REL = "framework/templates/packs/web-api-ts"
PACK = ROOT / PACK_REL
STARTER_REL = f"{PACK_REL}/starter"

# Audit có trong Lighthouse 12.6.1 mà 13.9.0 không còn (so `core/audits/` của hai gói npm, 2026-12-24). Bỏ
# `viewport`, `font-size` và `font-display`: trùng chữ CSS và HTML thường, không phân biệt được bằng tên.
REMOVED_AUDITS = (
    "critical-request-chains",
    "dom-size",
    "duplicated-javascript",
    "efficient-animated-content",
    "first-meaningful-paint",
    "interaction-to-next-paint-insight",
    "largest-contentful-paint-element",
    "lcp-lazy-loaded",
    "lcp-phases-insight",
    "legacy-javascript",
    "modern-image-formats",
    "no-document-write",
    "offscreen-images",
    "preload-fonts",
    "prioritize-lcp-image",
    "render-blocking-resources",
    "third-party-facades",
    "third-party-summary",
    "uses-http2",
    "uses-long-cache-ttl",
    "uses-optimized-images",
    "uses-passive-event-listeners",
    "uses-rel-preconnect",
    "uses-rel-preload",
    "uses-responsive-images",
    "uses-text-compression",
    "work-during-interaction",
)


def git(*args: str) -> str:
    cmd = ["git", "-C", str(ROOT), *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=60).stdout


def section(text: str, heading: str) -> str:
    """Nội dung từ `heading` tới đề mục kế cùng cấp hoặc cao hơn."""
    level = len(heading) - len(heading.lstrip("#"))
    body = text.split(f"\n{heading}\n", 1)[1]
    return re.split(rf"\n#{{1,{level}}} ", body, maxsplit=1)[0]


def readme() -> str:
    return (PACK / "README.md").read_text(encoding="utf-8")


class UpgradeFileListTest(unittest.TestCase):
    def setUp(self):
        self.text = section(readme(), "### Nâng dự án đã chép starter")
        base = re.search(r"Từ bản (\d+\.\d+\.\d+)", self.text)
        assert base, "mục Nâng phải ghi bản gốc: `Từ bản X.Y.Z`"
        self.tag = f"v{base[1]}"
        steps = self.text.split("\n3. ", 1)[0]  # chỉ bước 1 và 2 là danh sách tệp; phần sau nhắc lại vài tên
        self.named = set(re.findall(r"`([^`\n]+)`", steps))

    def covered(self, path: str) -> bool:
        if path.startswith("src/migrations/") and Path(path).stem in self.named:
            return True
        return path in self.named or any(n.endswith("/") and path.startswith(n) for n in self.named)

    def test_lists_every_starter_file_changed_since_that_release(self):
        out = git("diff", "--name-only", "--no-renames", self.tag, "--", STARTER_REL)
        changed = [line.removeprefix(f"{STARTER_REL}/") for line in out.splitlines()]
        self.assertEqual([p for p in changed if not self.covered(p)], [])

    def test_dependency_updates_do_not_need_a_readme_change(self):
        """PR nâng phụ thuộc của bot chỉ đổi hai tệp này và không sửa được README."""
        self.assertEqual([p for p in ("package.json", "pnpm-lock.yaml") if not self.covered(p)], [])

    def test_names_every_changed_package_script(self):
        old = json.loads(git("show", f"{self.tag}:{STARTER_REL}/package.json"))["scripts"]
        new = json.loads((PACK / "starter" / "package.json").read_text(encoding="utf-8"))["scripts"]
        changed = [name for name, command in new.items() if old.get(name) != command]
        self.assertEqual([name for name in changed if name not in self.named], [])


class PackReadmeTest(unittest.TestCase):
    def test_every_mutant_is_described(self):
        listed = set(re.findall(r"`([a-z0-9-]+)`", section(readme(), "## Ca sai cố ý (`mutants.json`)")))
        cases = json.loads((PACK / "mutants.json").read_text(encoding="utf-8"))["mutants"]
        self.assertEqual([m["id"] for m in cases if m["id"] not in listed], [])

    def test_superuser_requirement_is_stated_where_the_tests_need_it(self):
        roles = (PACK / "starter" / "test" / "roles.test.ts").read_text(encoding="utf-8")
        self.assertIn("FROM pg_authid", roles)  # chỉ superuser đọc được
        helpers = (PACK / "starter" / "test" / "helpers.ts").read_text(encoding="utf-8")
        running = readme().split("Khi chạy cục bộ", 1)[1].split("\n## ", 1)[0]
        for name, text in (("README.md", running), ("helpers.ts", helpers.split("\nimport ", 1)[0])):
            with self.subTest(name):
                self.assertIn("superuser", text)

    def test_changelog_leaves_the_upgrade_file_list_to_the_readme(self):
        """Danh sách gộp thứ hai trong CHANGELOG từng thiếu tệp, làm theo là hỏng bản dev đang chạy."""
        unreleased = section((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), "## [Unreleased]")
        starter = [p.relative_to(PACK / "starter").as_posix() for p in (PACK / "starter").rglob("*.ts")]
        self.assertEqual([p for p in starter if f"`{p}`" in unreleased], [])


class LighthouseAuditNameTest(unittest.TestCase):
    def test_framework_checks_name_only_audits_that_still_exist(self):
        """Dòng nói rõ tên cũ (`≤ 12`, `đã gỡ`) thì được nhắc."""
        stale = re.compile(rf"(?<![\w-])({'|'.join(REMOVED_AUDITS)})(?![\w-])")
        found = [
            f"{path.relative_to(ROOT)}:{number}: {hit[1]}"
            for path in sorted((ROOT / "framework").rglob("*.md"))
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if "≤ 12" not in line and "đã gỡ" not in line
            for hit in stale.finditer(line)
        ]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
