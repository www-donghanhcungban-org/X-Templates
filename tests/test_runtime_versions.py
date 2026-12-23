"""Bảng `framework/runtime-versions.json` là nhà duy nhất của nhánh runtime (BASE-DEP-003)."""

from __future__ import annotations

import json
import re
import unittest
from datetime import date
from pathlib import Path
from typing import TypedDict, cast

ROOT = Path(__file__).resolve().parents[1]
FRAMEWORK = ROOT / "framework"
TABLE = FRAMEWORK / "runtime-versions.json"

PINNED = re.compile(r"(?<![\w-])(?:Node(?:\.js)?|Python|Go|Rust|Java|JDK|\.NET)(?: CI)?\s*(?:[≥|]\s*)?[`v]*\d")
RUNTIME_ROW = re.compile(r"^\|\s*(?:Runtime|Node)[^|]*\|")  # hàng ngôn ngữ còn nêu bản TypeScript: chỉ bắt qua PINNED
OTHER_TOOLS = re.compile(r"(?:TypeScript|Spring Boot|`uv`|uv)\s*\d+(?:\.\d+)*")
BRANCH_NUMBER = re.compile(r"(?<![\w./-])v?\d+(?:\.\d+)*(?![\w/-])")  # mọi số trần trong hàng runtime là ghim
POINTING = (
    "02-profiles/api-service.md",
    "02-profiles/cli-tool.md",
    "02-profiles/data-ml.md",
    "02-profiles/desktop-app.md",
    "02-profiles/library-sdk.md",
    "02-profiles/mobile-app.md",
    "02-profiles/monorepo.md",
    "02-profiles/static-site.md",
    "02-profiles/web-app.md",
    "07-frontend/README.md",
    "07-frontend/build-and-tooling.md",
)


class Row(TypedDict):
    product: str
    name: str
    branch: str
    eol: str | None
    recommended: bool
    source: str
    checked: str


def rows() -> list[Row]:
    return cast("list[Row]", json.loads(TABLE.read_text(encoding="utf-8"))["runtimes"])


def expired(table: list[Row]) -> list[str]:
    """Hàng khuyến nghị đã hết hỗ trợ tại ngày tra (`eol` null: hãng chưa công bố ngày). Chỉ kiểm lúc tra để CI không
    đỏ theo ngày; nhắc khi bảng cũ là việc của lịch rà nguồn (T-5835)."""
    return [
        f"{r['product']} {r['branch']}"
        for r in table
        if r["recommended"]
        and r["eol"] is not None
        and date.fromisoformat(r["eol"]) <= date.fromisoformat(r["checked"])
    ]


def row(eol: str | None, recommended: bool = True) -> Row:
    return Row(
        product="dotnet", name=".NET", branch="8", eol=eol, recommended=recommended, source="x", checked="2026-12-23"
    )


def runtime_row_pins(line: str) -> bool:
    if PINNED.search(line):
        return True
    return bool(RUNTIME_ROW.match(line)) and BRANCH_NUMBER.search(OTHER_TOOLS.sub("", line)) is not None


class RuntimeTableTest(unittest.TestCase):
    def test_every_row_is_complete_and_sourced(self) -> None:
        table = rows()
        self.assertTrue(table)
        for r in table:
            with self.subTest(r=r):
                self.assertEqual(set(r), set(Row.__annotations__))
                self.assertEqual(r["source"], f"https://endoflife.date/api/{r['product']}.json")
                date.fromisoformat(r["checked"])
                if r["eol"] is not None:
                    date.fromisoformat(r["eol"])
        keys = [(r["product"], r["branch"]) for r in table]
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_product_has_a_recommended_branch(self) -> None:
        table = rows()
        self.assertEqual({r["product"] for r in table}, {r["product"] for r in table if r["recommended"]})

    def test_no_recommended_branch_is_past_support(self) -> None:
        self.assertEqual(expired(rows()), [])

    def test_expiry_check_catches_dead_rows_only(self) -> None:
        self.assertEqual(expired([row("2026-11-10")]), ["dotnet 8"])
        self.assertEqual(expired([row("2026-12-23")]), ["dotnet 8"])
        self.assertEqual(expired([row("2026-12-24"), row(None), row("2026-11-10", recommended=False)]), [])
        self.assertEqual(expired([]), [])


class NoScatteredRuntimeVersionTest(unittest.TestCase):
    def test_baseline_checklist_pins_no_runtime_number(self) -> None:
        lines = [
            line
            for path in sorted((FRAMEWORK / "01-baseline").glob("*.md"))
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("- [ ] `BASE-")
        ]
        self.assertTrue(any("BASE-DEP-003" in line for line in lines))
        self.assertEqual([line[:60] for line in lines if PINNED.search(line)], [])

    def test_profile_checklists_pin_no_runtime_number(self) -> None:
        found = [
            f"{path.name}: {line[:60]}"
            for folder in ("02-profiles", "07-frontend")
            for path in sorted((FRAMEWORK / folder).glob("*.md"))
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("- [ ]") and PINNED.search(line)
        ]
        self.assertEqual(found, [])

    def test_profile_tables_pin_no_runtime_number(self) -> None:
        paths = sorted((FRAMEWORK / "02-profiles").glob("*.md")) + sorted((FRAMEWORK / "07-frontend").glob("*.md"))
        found = [
            f"{path.name}: {line[:60]}"
            for path in paths
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("|") and runtime_row_pins(line)
        ]
        self.assertEqual(found, [])

    def test_profiles_point_to_the_table(self) -> None:
        for name in POINTING:
            with self.subTest(name=name):
                self.assertIn("../runtime-versions.json", (FRAMEWORK / name).read_text(encoding="utf-8"))

    def test_patterns_have_control_cases(self) -> None:
        for text in (
            "Node 22/24 LTS",
            "Python ≥ 3.11",
            ".NET 8/10 LTS",
            "- [ ] Chạy Node.js v18",
            "| Node CI | 24 LTS | 24.22.3 | — |",
            "| Node CI | 24 | — | — |",
            "| Runtime CI | Node v24 | — | — |",
            "| Ngôn ngữ | Python | `3.9` | — |",
        ):
            with self.subTest(pinned=text):
                self.assertTrue(runtime_row_pins(text))
        for text in (
            "Node LTS, Go hai bản mới nhất, .NET LTS",
            "| Ngôn ngữ | TypeScript 7.0.2 + Markdown | — | — |",
            "| Ngôn ngữ contract (EVM) | Solidity ≥ 0.8 | — | — |",
            "| Test | Vitest 5.0.4 | — | — |",
        ):
            with self.subTest(clean=text):
                self.assertFalse(runtime_row_pins(text))


if __name__ == "__main__":
    unittest.main()
