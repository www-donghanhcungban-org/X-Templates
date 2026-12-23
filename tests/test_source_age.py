"""T-5835 (R-07): lịch rà nguồn theo rủi ro — `scripts/xt_source_age.py` và workflow `source-freshness.yml`."""

import contextlib
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt_source_age as sa

TODAY = dt.date(2026, 12, 23)
WORKFLOW = ROOT / ".github" / "workflows" / "source-freshness.yml"


def ago(days: int) -> str:
    return (TODAY - dt.timedelta(days=days)).isoformat()


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.fw = self.tmp / "framework"
        self.fw.mkdir()
        self.tables()

    def doc(self, text: str, name: str = "a.md") -> None:
        (self.fw / name).write_text(text, encoding="utf-8")

    def tables(self, runtimes: object = (), laws: object = ()) -> None:
        for name, key, rows in (("runtime-versions", "runtimes", runtimes), ("superseded-laws", "laws", laws)):
            data = json.dumps({key: list(rows) if isinstance(rows, tuple) else rows}, ensure_ascii=False)
            (self.fw / f"{name}.json").write_text(data, encoding="utf-8")

    def report(self) -> dict:
        return sa.report(self.fw, TODAY)


class MarkdownSourceTest(Base):
    def kinds(self, text: str) -> list[str]:
        self.doc(text)
        return [s.kind for s in sa.markdown_sources(self.fw)[0]]

    def test_markers_are_read_and_other_dates_are_not(self) -> None:
        self.doc(
            "a — xác minh 2026-10-13; b — tra ngày 2026-10-14; c đọc trọn trang 2026-10-15\n"
            "xác minh gián tiếp **2026-10-16**; (truy cập 2026-10-17)\n"
            "updated: 2026-10-18; bản 1.2 (2026-10-19); chưa xác minh 2026-10-20; chưa fetch lại 2026-10-21\n"
            "research/2026-10-22-x.md\n"
            "→ Kiểm: test với clock giả `2024-02-29T23:59:59Z`\n"
        )
        sources, problems = sa.markdown_sources(self.fw)
        self.assertEqual([s.checked.day for s in sources], [13, 14, 15, 16, 17])
        self.assertEqual([(s.path, s.line) for s in sources[:4]], [("a.md", 1)] * 3 + [("a.md", 2)])
        self.assertEqual(problems, [])

    def test_kind_follows_the_source_next_to_each_date(self) -> None:
        cases = {
            "Luật: <https://vanban.chinhphu.vn/x> — xác minh 2026-10-13": "luật",
            "NĐ 254/2026/NĐ-CP, tra 2026-10-13": "luật",
            "<https://endoflife.date/api/go.json> xác minh 2026-10-13": "hạn hỗ trợ",
            "OWASP ASVS 5.0 — xác minh 2026-10-13": "chuẩn",
            "<https://www.w3.org/TR/WCAG22/> xác minh 2026-10-13": "chuẩn",
            "npm `astro` 7.3.8 — xác minh 2026-10-13": "khác",
        }
        for text, kind in cases.items():
            with self.subTest(text=text):
                self.assertEqual(self.kinds(text), [kind])
        line = "RFC 9457 xác minh 2026-10-13; npm x xác minh 2026-10-13 <https://eur-lex.europa.eu/1>"
        self.assertEqual(self.kinds(line), ["chuẩn", "luật"])
        self.assertEqual(self.kinds("Nghị định 1 và WCAG, EOL — xác minh 2026-10-13"), ["luật"])

    def test_decomposed_unicode_is_read(self) -> None:
        self.assertEqual(self.kinds(unicodedata.normalize("NFD", "Nghị định — xác minh 2026-10-13")), ["luật"])

    def test_impossible_date_is_reported_not_dropped(self) -> None:
        self.doc("xác minh 2026-13-45")
        sources, problems = sa.markdown_sources(self.fw)
        self.assertEqual(sources, [])
        self.assertEqual(problems, ["a.md:1: ngày không tồn tại 2026-13-45"])

    def test_limits_are_exclusive_per_kind(self) -> None:
        rows = (("NĐ-CP", 30), ("EOL", 30), ("WCAG", 90), ("npm", 180))
        for index, (word, limit) in enumerate(rows):
            self.doc(f"{word} xác minh {ago(limit)}\n{word} xác minh {ago(limit + 1)}\n", f"f{index}.md")
        data = self.report()
        self.assertEqual(
            {k: (v["total"], v["overdue"]) for k, v in data["counts"].items()}, dict.fromkeys(sa.LIMITS, (2, 1))
        )
        self.assertEqual([row["line"] for row in data["overdue"]], [2, 2, 2, 2])
        self.assertEqual([row["age_days"] for row in data["overdue"]], [181, 91, 31, 31])  # cũ nhất trước


class TableTest(Base):
    def runtime(self, **over: object) -> dict[str, object]:
        row = {"name": "Go", "branch": "1.27", "eol": None, "checked": ago(0)}
        return {**row, **over}

    def reasons(self, *rows: object) -> list[str]:
        self.tables(runtimes=rows)
        return [f"{f['name']}: {f['reason']}" for f in self.report()["tables"]]

    def test_fresh_rows_are_quiet(self) -> None:
        self.assertEqual(self.reasons(self.runtime(), self.runtime(eol=ago(-90), checked=ago(30))), [])

    def test_stale_checked_is_reported_even_without_eol(self) -> None:
        self.assertEqual(self.reasons(self.runtime(checked=ago(31))), [f"Go 1.27: checked {ago(31)} đã 31 ngày"])

    def test_eol_window_and_past_eol(self) -> None:
        self.assertEqual(self.reasons(self.runtime(eol=ago(-89))), [f"Go 1.27: eol {ago(-89)} còn 89 ngày"])
        self.assertEqual(self.reasons(self.runtime(eol=ago(2))), [f"Go 1.27: eol {ago(2)} đã qua 2 ngày"])

    def test_bad_rows_are_reported(self) -> None:
        found = self.reasons("x", self.runtime(eol="mai"), {"name": "Z"})
        self.assertEqual(
            found,
            ["hàng 1: không phải object", "Go 1.27: eol hỏng 'mai'", "Z: checked hỏng None"],
        )

    def test_law_rows_use_the_law_number(self) -> None:
        self.tables(laws=({"law": "1/2020/NĐ-CP", "checked": ago(40)},))
        (found,) = self.report()["tables"]
        self.assertEqual((found["table"], found["name"]), ("superseded-laws.json", "1/2020/NĐ-CP"))

    def test_table_rows_count_as_sources(self) -> None:
        self.tables(runtimes=(self.runtime(),), laws=({"law": "a", "checked": ago(31)},))
        counts = self.report()["counts"]
        self.assertEqual((counts["hạn hỗ trợ"]["total"], counts["luật"]["total"]), (1, 1))


class InputErrorTest(Base):
    def assert_unreadable(self) -> None:
        with self.assertRaises(sa.SourceAgeError):
            self.report()

    def test_missing_framework_is_not_a_clean_report(self) -> None:
        with self.assertRaises(sa.SourceAgeError):
            sa.report(self.tmp / "khong-co", TODAY)

    def test_missing_or_broken_table(self) -> None:
        path = self.fw / "runtime-versions.json"
        for raw in ("{", "[]", '{"runtimes": {}}'):
            with self.subTest(raw=raw):
                path.write_text(raw, encoding="utf-8")
                self.assert_unreadable()
        path.unlink()
        self.assert_unreadable()

    def test_undecodable_or_unreadable_markdown(self) -> None:
        (self.fw / "a.md").write_bytes(b"\xff")
        self.assert_unreadable()
        (self.fw / "a.md").unlink()
        (self.fw / "a.md").mkdir()
        self.assert_unreadable()


class CliTest(Base):
    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sa.main(["--root", str(self.tmp), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_markdown_is_compact_and_starts_with_marker(self) -> None:
        self.doc("".join(f"npm xác minh {ago(200 + n)}\n" for n in range(25)))
        self.tables(runtimes=tuple({"name": "N", "branch": str(n), "checked": ago(99)} for n in range(45)))
        code, out, _ = self.run_main("--today", TODAY.isoformat())
        self.assertEqual(code, 0)  # báo cáo, không phải cổng
        self.assertEqual(out.splitlines()[0], sa.MARKER)
        self.assertIn("| khác | 180 | 25 | 25 |", out)
        self.assertIn(f"`a.md:25` — khác, {ago(224)}", out)
        self.assertNotIn("`a.md:1`", out)
        self.assertIn("… còn 15 hàng", out)
        self.assertIn("… còn 15 nguồn quá hạn", out)

    def test_empty_framework_says_nothing_is_overdue(self) -> None:
        code, out, _ = self.run_main("--today", TODAY.isoformat())
        self.assertEqual(code, 0)
        self.assertIn("Không có hàng bảng nào cần xem", out)
        self.assertIn("Không có nguồn quá hạn", out)

    def test_problems_are_listed(self) -> None:
        self.doc("xác minh 2026-02-30")
        _, out, _ = self.run_main("--today", TODAY.isoformat())
        self.assertIn("a.md:1: ngày không tồn tại 2026-02-30", out)

    def test_json(self) -> None:
        self.doc(f"npm xác minh {ago(181)}")
        code, out, _ = self.run_main("--json", "--today", TODAY.isoformat())
        data = json.loads(out)
        self.assertEqual((code, data["today"], len(data["overdue"])), (0, TODAY.isoformat(), 1))

    def test_default_today_is_the_system_date(self) -> None:
        code, out, _ = self.run_main("--json")
        self.assertEqual((code, json.loads(out)["today"]), (0, dt.date.today().isoformat()))

    def test_unreadable_input_exits_2(self) -> None:
        (self.fw / "superseded-laws.json").unlink()
        code, out, err = self.run_main()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("superseded-laws.json", err)

    def test_real_repo_runs_as_a_script(self) -> None:
        cmd = [sys.executable, str(ROOT / "scripts" / "xt_source_age.py"), "--json", "--today", "2026-12-23"]
        done = subprocess.run(cmd, cwd=self.tmp, capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        data = json.loads(done.stdout)
        self.assertEqual(data["problems"], [])
        self.assertGreater(data["counts"]["khác"]["total"], 100)


def run_block() -> str:
    """Thân `run: |` của bước cập nhật issue (chỉ stdlib, không parser YAML)."""
    lines = WORKFLOW.read_text(encoding="utf-8").split("\n")
    start = lines.index("        run: |") + 1
    body = []
    for line in lines[start:]:
        if line and not line.startswith(" " * 10):
            break
        body.append(line)
    return textwrap.dedent("\n".join(body))


class WorkflowTest(unittest.TestCase):
    def test_triggers_permissions_pins_and_timeout(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('    - cron: "', text)
        self.assertIn("  workflow_dispatch: {}", text)
        self.assertNotIn("pull_request:", text)
        self.assertNotIn("push:", text)
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertIn("      issues: write", text)
        self.assertEqual(text.count(": write"), 1)
        self.assertIn("timeout-minutes:", text)
        self.assertIn("shell: bash", text)  # pipefail: `gh api` hỏng không được thành "chưa có issue"
        uses = [line.split("uses:")[1].split("#")[0].strip() for line in text.split("\n") if "uses:" in line]
        self.assertTrue(uses)
        for ref in uses:
            self.assertRegex(ref, r"^[\w./-]+@[0-9a-f]{40}$")

    def test_marker_matches_the_script(self) -> None:
        self.assertIn(f"marker='{sa.MARKER}'", run_block())


GH_STUB = """#!/usr/bin/env bash
echo "$1 $2 ${3:-}" >> "$GH_LOG"
if [ "$1" = api ]; then
  [ -z "${GH_FAIL:-}" ] || exit 1
  printf '%s' "$GH_FOUND"
fi
"""


@unittest.skipIf(shutil.which("bash") is None or os.name == "nt", "cần bash POSIX")
class WorkflowRunTest(Base):
    """Chạy thật khối `run:` với `gh` giả: không chạm GitHub."""

    def run_step(self, found: str, fail: str = "") -> tuple[int, list[str]]:
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir(exist_ok=True)
        for name, body in (("gh", GH_STUB), ("python3", "#!/usr/bin/env bash\necho report\n")):
            (bin_dir / name).write_text(body, encoding="utf-8")
            (bin_dir / name).chmod(0o755)
        log = self.tmp / "gh.log"
        log.write_text("", encoding="utf-8")
        env = {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "GH_LOG": str(log),
            "GH_FOUND": found,
            "GH_FAIL": fail,
            "GH_REPO": "o/r",
            "GITHUB_STEP_SUMMARY": str(self.tmp / "summary.md"),
        }
        done = subprocess.run(
            ["bash", "-eo", "pipefail", "-c", run_block()], cwd=self.tmp, env=env, capture_output=True, check=False
        )
        calls = [line.strip() for line in log.read_text(encoding="utf-8").splitlines()]
        return done.returncode, [c for c in calls if not c.startswith("api ")]

    def test_no_issue_creates_one(self) -> None:
        self.assertEqual(self.run_step(""), (0, ["issue create --title"]))

    def test_open_issue_is_edited_only(self) -> None:
        self.assertEqual(self.run_step("9\n7\n"), (0, ["issue edit 7"]))

    def test_closed_issue_is_found_but_never_reopened(self) -> None:
        """Chủ đóng issue là không muốn nhắc nữa (D-946): vẫn tìm thấy để không tạo bản thứ hai, không mở lại."""
        self.assertIn("state=all", run_block())
        self.assertNotIn("reopen", run_block())

    def test_failed_lookup_never_creates_a_duplicate(self) -> None:
        code, calls = self.run_step("", fail="1")
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
