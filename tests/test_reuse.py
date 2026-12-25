"""T-5848 (ADR-0191): `xt.py reuse-check` — tệp tệ hơn mốc thì đỏ, tệp mới phải sạch, nợ cũ không chặn ai."""

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import cpu_budget
import xt_reuse as xr

ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}
BLOCK = "".join(f"const giaTri{n} = tinhToan({n});\n" for n in range(xr.WINDOW))


class ReuseCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, env=ENV, capture_output=True)

    def put(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def cli(self, *args):
        parser = argparse.ArgumentParser()
        xr.register(parser.add_subparsers())
        parsed = parser.parse_args(["reuse-check", "--root", str(self.root), *args])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = parsed.fn(parsed)
        return code, out.getvalue() + err.getvalue()

    def counts(self, settings=None):
        return xr.measure(self.root, settings or xr.Settings()).counts


class MeasureTest(ReuseCase):
    def test_raw_control_counts_outside_shared_ui_only(self):
        page = '<button>Lưu</button>\n<input type="hidden" name="a" />\n<Button>Lưu</Button>\n<table>\n'
        self.put("app/page.tsx", page)
        self.put("components/ui/button.tsx", page)
        self.assertEqual(self.counts()["RC-001"], {"app/page.tsx": 2})

    def test_hard_coded_colour_forms(self):
        cases = {
            'const c = "#1a2b3c";': 1,
            '<p className="bg-zinc-800 hover:text-red-500">': 2,
            '<p className="bg-primary text-muted-foreground">': 0,
            "color: rgba(0, 0, 0, 0.5)": 1,
            '<a href="#fade12">': 0,
            "// sửa lỗi #123456": 0,
            "/* màu #123456 cũ */": 0,
            "  --brand: #1a2b3c;": 0,
            'const link = "https://x.vn/#abc123";': 0,
            "<p>Phòng #205, đơn hàng #123456</p>": 0,
            '<p style={{ border: "1px solid #ccc" }}>': 1,
            "  background: linear-gradient(#fff 0%, #000 50%);": 2,
            "    #1a2b3c 40%,": 1,
            "  fill: url(#abc);": 0,
            "<p>Phòng (#205)</p>": 0,
            "Mã đơn: #123456": 0,
            "#205 đã trả phòng": 0,
            "  color: #1a2b3c;": 1,
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.put("app/page.tsx", line + "\n")
                self.assertEqual(self.counts()["RC-002"].get("app/page.tsx", 0), expected)

    def test_token_file_is_clean_but_plain_css_colour_is_not(self):
        self.put("app/globals.css", ":root {\n  --brand: #1a2b3c;\n}\n.card {\n  color: #1a2b3c;\n}\n")
        self.assertEqual(self.counts()["RC-002"], {"app/globals.css": 1})

    def test_css_counts_every_colour_but_no_selector(self):
        cases = {
            "  border: 2px groove #ccc;": 1,
            "  background: url(x.png) #fff;": 1,
            "  scrollbar-color: #888 #eee;": 2,
            "  border-color: #fff #eee #ddd #ccc;": 4,
            "  fill: url(#abc);": 0,
            "#fab {": 0,
            "#fab { color: #fff; }": 1,
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.put("app/a.css", line + "\n")
                self.assertEqual(self.counts()["RC-002"].get("app/a.css", 0), expected)

    def test_long_css_line_is_not_quadratic(self):
        def scan(size):
            css = "@font-face{}" + "src: url(data:font/woff2;base64," + "A" * size + ")"
            xr.scan_lines("a.css", css, xr.Settings(), xr.Report())

        cpu_budget.assert_not_quadratic(self, scan, 20_000)

    def test_inline_style_ignores_css_variables(self):
        self.put("app/page.tsx", '<i style={{ width: 3 }} />\n<i style={{ "--w": w }} />\n')
        self.assertEqual(self.counts()["RC-003"], {"app/page.tsx": 1})

    def test_long_file_counts_lines_over_the_limit(self):
        self.put("app/page.tsx", "a\n" * 12)
        self.put("lib/data.ts", "a\n" * 12)
        self.assertEqual(self.counts(xr.Settings(max_lines=10))["RC-004"], {"app/page.tsx": 2})
        self.assertEqual(self.counts(xr.Settings(max_lines=12))["RC-004"], {}, "đúng trần thì chưa vượt")

    def test_duplicate_block_is_seen_across_and_inside_files(self):
        self.put("lib/a.ts", BLOCK)
        self.put("lib/b.py", "import os\n" + BLOCK + "}\n")
        self.put("lib/c.ts", BLOCK.replace("giaTri", "khac") * 2)
        got = self.counts()["RC-005"]
        self.assertEqual(got, {"lib/a.ts": xr.WINDOW, "lib/b.py": xr.WINDOW, "lib/c.ts": xr.WINDOW * 2})

    def test_repeating_line_is_not_a_duplicate_block(self):
        self.put("lib/a.ts", "  goiHamGiongNhau();\n" * (xr.WINDOW + 3))
        self.assertEqual(self.counts()["RC-005"], {})

    def test_a_string_holding_comment_marks_hides_nothing(self):
        for mark in ("'@/*'", '"image/*"', "`a/*`"):
            with self.subTest(mark=mark):
                self.put("app/page.tsx", f"<Input accept={{{mark}}} />\n" + "<button>\n" * 3 + "{/* chân trang */}\n")
                self.assertEqual(self.counts()["RC-001"], {"app/page.tsx": 3})
        self.put("app/page.tsx", "<p>Nhận image/* và [/*]</p>\n<button>\n{/* chân trang */}\n")
        self.assertEqual(self.counts()["RC-001"], {"app/page.tsx": 1}, "`/*` trong lời không mở chú thích")
        self.put("app/page.tsx", "<p>don't</p> {/* <button> isn't */}\n")
        self.assertEqual(self.counts()["RC-001"], {}, "dấu nháy trong lời không mở chuỗi")

    def test_only_whole_native_tags_count(self):
        self.put("app/a.vue", '<table-view/>\n<button-group>\n<input\n  type="hidden"\n/>\n<input\n  type="text"\n/>\n')
        self.put("app/b.astro", "<button>\n")
        self.assertEqual(self.counts()["RC-001"], {"app/a.vue": 1, "app/b.astro": 1})

    def test_long_repeats_stay_fast_and_count_once(self):
        self.put("lib/a.ts", "  goiHamGiongNhau();\n" * 20_000)
        self.assertEqual(self.counts()["RC-005"], {"lib/a.ts": 20_000})

    def test_waiver_needs_the_right_rule_and_a_reason(self):
        for note, expected in (("RC-001 — in hoá đơn cần thẻ gốc", 0), ("RC-001", 1), ("RC-002 — nhầm luật", 1)):
            with self.subTest(note=note):
                self.put("app/page.tsx", f"{{/* reuse-ignore: {note} */}}\n<button>\n")
                self.assertEqual(self.counts()["RC-001"].get("app/page.tsx", 0), expected)

    def test_skips_tests_ignored_unreadable_and_untracked_by_gitignore(self):
        page = "<button>\n"
        for rel in ("app/a.test.tsx", "e2e/a.tsx", ".xtemplates/a.tsx", "legacy/a.tsx", "out/a.tsx"):
            self.put(rel, page)
        self.put(".gitignore", "out/\n")
        self.put("app/big.tsx", page)
        os.symlink(self.root / "app/big.tsx", self.root / "app/link.tsx")
        with unittest.mock.patch.object(xr, "MAX_BYTES", 3):
            report = xr.measure(self.root, xr.Settings(ignore=["legacy/*"]))
        self.assertEqual((report.files, report.counts["RC-001"]), (0, {}))


class RatchetTest(ReuseCase):
    def baseline(self):
        return json.loads((self.root / xr.BASELINE).read_text(encoding="utf-8"))

    def test_without_baseline_reports_only_unless_strict(self):
        self.put("app/page.tsx", "<button>\n")
        code, out = self.cli()
        self.assertEqual(code, 0)
        self.assertIn("chưa có mốc", out)
        code, out = self.cli("--strict")
        self.assertEqual(code, 1)
        self.assertIn("RC-001 app/page.tsx: 0 → 1", out)
        self.assertIn("dòng 1: <button>", out)

    def test_old_debt_passes_growth_and_new_file_fail(self):
        self.put("app/old.tsx", "<button>\n")
        self.assertEqual(self.cli("--write-baseline")[0], 0)
        self.assertEqual(self.cli()[0], 0)
        self.put("app/new.tsx", "<select>\n")
        self.assertEqual(self.cli()[0], 1)
        self.put("app/new.tsx", "<Select>\n")
        self.put("app/old.tsx", "<button>\n<button>\n")
        code, out = self.cli()
        self.assertEqual(code, 1)
        self.assertIn("app/old.tsx: 1 → 2", out)

    def test_renamed_file_keeps_its_debt_once(self):
        self.put("app/old.tsx", "<button>\n<button>\n")
        self.cli("--write-baseline")
        (self.root / "app/old.tsx").rename(self.root / "app/moved.tsx")
        self.assertEqual(self.cli()[0], 0)
        self.put("app/second.tsx", "<button>\n")
        code, out = self.cli()
        self.assertEqual(code, 1)
        self.assertEqual(out.count("✗"), 1)

    def test_cleaning_one_file_buys_nothing_elsewhere(self):
        self.put("app/old.tsx", "<button>\n" * 3)
        self.put("app/clean.tsx", "<Button>\n")
        self.cli("--write-baseline")
        self.commit()
        self.put("app/old.tsx", "<Button>\n")
        for other in ("app/new.tsx", "app/clean.tsx"):
            with self.subTest(other=other):
                self.put(other, "<select>\n")
                self.assertEqual(self.cli()[0], 1)
                self.put(other, "<Select>\n")

    def test_deleted_file_passes_its_debt_only_to_a_new_file(self):
        self.put("app/old.tsx", "<button>\n" * 3)
        self.put("app/clean.tsx", "<Button>\n")
        self.cli("--write-baseline")
        self.commit()
        (self.root / "app/old.tsx").rename(self.root / "app/moved.tsx")
        code, out = self.cli("--against", "main")
        self.assertEqual(code, 1, "không ghi lại mốc thì PR sau mượn được nợ của tệp đã mất")
        self.assertIn("mốc còn ghi 1 tệp đã mất (app/old.tsx)", out)
        self.cli("--write-baseline")
        self.assertEqual(self.cli("--against", "main")[0], 0)
        (self.root / "app/moved.tsx").unlink()
        self.put("app/clean.tsx", "<button>\n")
        self.assertEqual(self.cli("--against", "main")[0], 1)

    def test_stale_baseline_on_the_base_branch_can_still_be_repaired(self):
        self.put("app/old.tsx", "<button>\n")
        self.cli("--write-baseline")
        self.commit()
        (self.root / "app/old.tsx").rename(self.root / "app/moved.tsx")
        self.commit()
        self.cli("--write-baseline")
        self.assertEqual(self.cli("--against", "main")[0], 0)

    def test_tightening_the_settings_is_not_loosening(self):
        for number in range(6):
            self.put(f"legacy/{number}.tsx", "<button>\n")
        self.put("kit/k.tsx", "<button>\n")
        self.put("app/long.tsx", "a\n" * 450)
        wide = {"schema": 1, "ignore": ["legacy/*"], "ui_home": ["kit/*"], "counts": {}}
        self.put(xr.BASELINE, json.dumps(wide))
        self.cli("--write-baseline")
        self.commit()
        good = self.baseline()
        for change in ({"max_lines": 400}, {"ignore": []}, {"ui_home": []}, {"ignore": ["legacy/1.tsx"]}):
            with self.subTest(change=change):
                self.put(xr.BASELINE, json.dumps({**good, **change}))
                self.assertEqual(self.cli("--write-baseline", "--accept-worse", "siết cấu hình")[0], 0)
                self.assertNotEqual(self.baseline()["counts"], good["counts"])
                self.assertEqual(self.cli("--against", "main"), (0, unittest.mock.ANY))
        inflated = {**self.baseline(), "ignore": []}
        inflated["counts"]["RC-001"]["legacy/0.tsx"] = 9
        self.put(xr.BASELINE, json.dumps(inflated))
        self.assertIn("legacy/0.tsx: 0 → 9", self.cli("--against", "main")[1])

    def test_debt_added_in_an_ignored_folder_cannot_be_moved_out_later(self):
        self.put("legacy/old.tsx", "<button>\n")
        self.put(xr.BASELINE, json.dumps({"schema": 1, "ignore": ["legacy/*"], "counts": {}}))
        self.commit()
        self.put("legacy/new.tsx", "<button>\n" * 4)
        self.put(xr.BASELINE, json.dumps({"schema": 1, "counts": {}}))
        self.cli("--write-baseline", "--accept-worse", "siết cấu hình")
        code, out = self.cli("--against", "main")
        self.assertEqual(code, 1)
        self.assertIn("RC-001 legacy/new.tsx: 0 → 4", out)
        self.assertNotIn("legacy/old.tsx", out)

    def test_first_baseline_listing_a_draft_that_was_not_committed_fails_right_away(self):
        self.put("app/a.tsx", "<button>\n")
        self.commit()
        self.put("app/draft.tsx", "<button>\n")
        self.cli("--write-baseline")
        self.assertEqual(self.cli("--against", "main")[0], 0)
        (self.root / "app/draft.tsx").unlink()
        code, out = self.cli("--against", "main")
        self.assertEqual(code, 1)
        self.assertIn("app/draft.tsx", out)

    def test_many_lost_files_are_summarised(self):
        self.assertEqual(xr.brief(["a", "b"]), "a, b")
        self.assertEqual(xr.brief(list("abcdefg")), "a, b, c, d, e và 2 tệp khác")

    def test_a_branch_cannot_loosen_the_baseline_even_without_new_debt(self):
        self.put("app/a.tsx", "<button>\n")
        self.cli("--write-baseline")
        self.commit()
        good = self.baseline()
        loose = {
            "RC-001 app/a.tsx: 1 → 9": {"counts": {"RC-001": {"app/a.tsx": 9}}},
            "`ignore` thêm ['app/*']": {"ignore": ["app/*"]},
            "`ui_home` thêm ['*']": {"ui_home": [*good["ui_home"], "*"]},
            "`max_lines` 500 → 900": {"max_lines": 900},
        }
        for message, change in loose.items():
            with self.subTest(message=message):
                self.put(xr.BASELINE, json.dumps({**good, **change}))
                code, out = self.cli("--against", "main")
                self.assertEqual(code, 1)
                self.assertIn(f"mốc bị nới: {message}", out)
                self.assertEqual(self.cli("--against", "main", "--json")[0], 1)
        (self.root / xr.BASELINE).unlink()
        code, out = self.cli("--against", "main")
        self.assertEqual(code, 1)
        self.assertIn("không thấy", out)
        self.put(xr.BASELINE, json.dumps({**good, "max_lines": 400, "counts": {}}))
        self.assertEqual(self.cli("--against", "main")[0], 0, "siết lại thì được")

    def test_report_names_the_baseline_in_use(self):
        self.put("app/a.tsx", "<button>\n")
        self.commit()
        self.cli("--write-baseline")
        self.assertIn("main chưa có mốc", self.cli("--against", "main")[1])
        self.commit()
        self.assertIn(f"{xr.BASELINE} ở main", self.cli("--against", "main")[1])

    def test_file_name_that_is_not_utf8_survives_the_baseline(self):
        name = os.fsdecode(b"app/\xff.tsx")
        self.put(name, "<button>\n")
        self.assertEqual(self.cli("--write-baseline")[0], 0)
        self.assertEqual(self.baseline()["counts"]["RC-001"], {name: 1})
        self.assertEqual(self.cli()[0], 0)
        self.put(name, "<button>\n<button>\n")
        code, out = self.cli()
        self.assertEqual(code, 1)
        out.encode("utf-8")
        self.assertEqual(list(self.root.glob("*.tmp")), [])

    def test_waiver_hint_only_for_rules_that_accept_one(self):
        self.put("app/a.tsx", "a\n" * (xr.MAX_LINES + 1))
        self.assertNotIn("reuse-ignore", self.cli("--strict")[1])
        self.put("app/a.tsx", "<button>\n")
        self.assertIn("reuse-ignore", self.cli("--strict")[1])

    def test_baseline_only_goes_down_unless_a_reason_is_given(self):
        self.put("app/a.tsx", "<button>\n<button>\n")
        self.cli("--write-baseline")
        self.put("app/a.tsx", "<button>\n")
        self.cli("--write-baseline")
        self.assertEqual(self.baseline()["counts"]["RC-001"], {"app/a.tsx": 1})
        self.put("app/a.tsx", "<button>\n" * 3)
        for extra in ((), ("--accept-worse", "  ")):
            code, out = self.cli("--write-baseline", *extra)
            self.assertEqual(code, 1)
            self.assertIn("không ghi", out)
        self.assertEqual(self.baseline()["counts"]["RC-001"], {"app/a.tsx": 1})
        self.assertEqual(self.cli("--write-baseline", "--accept-worse", "nhập mã cũ")[0], 0)
        self.assertEqual(self.baseline()["counts"]["RC-001"], {"app/a.tsx": 3})
        self.assertEqual(self.baseline()["notes"], ["nới 1 tệp: nhập mã cũ"])

    def test_rename_does_not_raise_the_written_baseline(self):
        self.assertEqual(xr.tightened({"RC-001": {"a": 1}}, {"RC-001": {"a": 3, "b": 2}}), {"RC-001": {"a": 1, "b": 2}})

    def test_against_ref_ignores_a_baseline_loosened_in_the_branch(self):
        self.put("app/a.tsx", "<button>\n")
        self.commit()
        self.cli("--write-baseline")
        self.assertEqual(self.cli("--against", "main")[0], 0, "nhánh gốc chưa có mốc thì dùng mốc ở cây làm việc")
        self.commit()
        self.put("app/a.tsx", "<button>\n<button>\n")
        self.cli("--write-baseline", "--accept-worse", "tự nới")
        self.assertEqual(self.cli()[0], 0)
        self.assertEqual(self.cli("--against", "main")[0], 1)

    def test_json_exit_code_matches_the_text_form(self):
        self.put("app/a.tsx", "<button>\n")
        code, out = self.cli("--json")
        data = json.loads(out)
        self.assertEqual((code, data["has_baseline"], data["counts"]["RC-001"]), (0, False, {"app/a.tsx": 1}))
        self.assertEqual(self.cli("--json", "--strict")[0], 1)
        self.cli("--write-baseline")
        self.assertEqual(self.cli("--json")[0], 0)
        self.assertEqual(self.cli("--json", "--strict")[0], 1, "có mốc thì --strict vẫn bỏ qua mốc")


class UsageErrorTest(ReuseCase):
    def test_bad_baseline_is_a_usage_error(self):
        good = {"schema": 1, "counts": {}}
        for bad in (
            "{",
            "[]",
            json.dumps({"schema": 2, "counts": {}}),
            json.dumps({"schema": 1, "counts": []}),
            json.dumps({"schema": 1, "counts": {"RC-009": {}}}),
            json.dumps({"schema": 1, "counts": {"RC-001": []}}),
            json.dumps({"schema": 1, "counts": {"RC-001": {"a": True}}}),
            json.dumps({**good, "max_lines": 0}),
            json.dumps({**good, "ui_home": "x"}),
            json.dumps({**good, "ignore": [1]}),
        ):
            with self.subTest(bad=bad):
                self.put(xr.BASELINE, bad)
                self.assertEqual(self.cli()[0], 2)

    def test_baseline_outside_the_project_is_refused(self):
        for name in ("/tmp/x.json", "../x.json"):
            with self.subTest(name=name):
                self.assertEqual(self.cli("--baseline", name)[0], 2)

    def test_unreadable_base_never_falls_back_to_the_branch(self):
        self.put("app/a.tsx", "<button>\n")
        self.cli("--write-baseline")
        self.commit()
        real = xr._git
        for broken in ("ls-tree", "show"):

            def git(root, *args, broken=broken):
                return subprocess.CompletedProcess(args, 128, b"", b"hong") if args[0] == broken else real(root, *args)

            with self.subTest(broken=broken), unittest.mock.patch.object(xr, "_git", git):
                code, out = self.cli("--against", "main")
                self.assertEqual(code, 2)
                self.assertIn("không đọc được", out)

    def test_unknown_ref_missing_repo_and_missing_git(self):
        self.assertEqual(self.cli("--against", "khong-co")[0], 2)
        with tempfile.TemporaryDirectory() as plain:
            with self.assertRaises(xr.ReuseError):
                xr.list_files(Path(plain), ())
        with unittest.mock.patch.object(xr.subprocess, "run", side_effect=OSError("không có git")):
            self.assertEqual(self.cli()[0], 2)


class CommandTest(ReuseCase):
    def test_wired_into_xt(self):
        self.put("app/a.tsx", "<button>\n")
        argv = [sys.executable, str(ROOT / "scripts/xt.py"), "reuse-check", "--root", str(self.root), "--strict"]
        done = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("RC-001 app/a.tsx", done.stdout)


if __name__ == "__main__":
    unittest.main()
