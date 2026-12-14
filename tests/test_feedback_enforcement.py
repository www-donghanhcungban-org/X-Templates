"""T-5422: áp dụng phản hồi cho lỗi lịch sử đã sửa — báo cáo enforcement hợp lệ, đã che dữ liệu, regression và đối chứng chạy
thật, và regression đỏ khi gỡ bản sửa (`scripts/xt_eng/feedback_enforcement.py`, `xt.py feedback enforce`)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt
from xt_checks import kind_pii_vn
from xt_eng import feedback_enforcement as fe

LIB = 'def norm(text):\n    return text.removeprefix("B")\n'
FIXTURE_TESTS = """import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from lib import norm


class T(unittest.TestCase):
    def test_reg(self):
        self.assertEqual(norm("Bx"), "x")

    def test_ctl(self):
        self.assertEqual(norm("x"), "x")

    def test_fail(self):
        self.assertTrue(False)

    def test_dynamic_skip(self):
        self.skipTest("lúc chạy")

    @unittest.skip("tĩnh")
    def test_static_skip(self):
        pass

    @unittest.expectedFailure
    def test_xfail(self):
        self.fail()

    @(lambda fn: fn)
    def test_other_decorator(self):
        pass


@unittest.skip("cả lớp")
class Skipped(unittest.TestCase):
    def test_a(self):
        pass
"""
LEDGER_TEXT = (
    "# Sổ\n\n| ID | Mức | Trạng thái | Mô tả |\n|---|---|---|---|\n"
    "| AUD-T-001 | 🔴 | đã sửa | a |\n| AUD-T-002 | 🟠 | đã sửa | b |\n| AUD-T-003 | 🟢 | đã sửa | c |\n"
    "| AUD-T-004 | 🔴 | mở | d |\n"
)
REG = "tests.test_t.T.test_reg"
CTL = "tests.test_t.T.test_ctl"
SWAP = ["src/lib.py", 'text.removeprefix("B")', "text"]
LEAK = "TOKEN=abc"
LAYER_CYCLE = ("static-check", "hook", "merge", "ci", "loop")


def redact(text: str) -> str:
    return text.replace(LEAK, "TOKEN=***")


def fields(**over: str) -> dict[str, str]:
    reg, ctl = over.get("regression", REG), over.get("control", CTL)
    base = {
        "ledger": "AUD-T-001",
        "level": "🔴",
        "layer": "static-check",
        "kind": "cong-cu",
        "symptom": "gỡ BOM thiếu nên cổng xanh giả",
        "cause": "đọc tệp không bỏ BOM",
        "regression": REG,
        "control": CTL,
        "revert": json.dumps(SWAP, ensure_ascii=False),
        "evidence": f"`python3 -m unittest {reg} {ctl}` → exit 0; `python3 scripts/xt.py feedback enforce revert` → exit 0",
        "reason": "đại diện lớp",
    }
    return {**base, **over}


def block(rec_id: str = "ENF-001", **over: str) -> str:
    return fe.render_record(rec_id, fields(**over), redact)


def codes(found: list[fe.Finding]) -> list[str]:
    return sorted({f.code for f in found})


def run_cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = xt.main(["feedback", "enforce", *argv])
    return rc, out.getvalue(), err.getvalue()


class ControlCaseTest(unittest.TestCase):
    """Đối chứng của ENF-001: ca hợp lệ không bị chặn oan khi tệp có BOM."""

    def test_bom_csv_with_harmless_header_stays_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ok.csv"
            path.write_bytes(b"\xef\xbb\xbfma,ghi_chu\r\n1,x\r\n2,y\r\n")
            self.assertEqual(kind_pii_vn.check([path], {}), [])


class RealReportTest(unittest.TestCase):
    """Báo cáo thật của repo: hợp lệ, đủ lớp, đã che, và chạy được thật."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (ROOT / fe.DEFAULT_REPORT).read_text(encoding="utf-8")
        cls.records = fe.parse_report(cls.text)

    def test_report_passes_structural_check(self) -> None:
        self.assertEqual(fe.check_report(ROOT, self.text, xt.redact_feedback), [])

    def test_report_has_five_fixed_historical_defects_across_layers(self) -> None:
        self.assertGreaterEqual(len(self.records), fe.MIN_RECORDS)
        self.assertGreaterEqual({r.fields["layer"] for r in self.records}.__len__(), fe.MIN_LAYERS)
        self.assertEqual({r.fields["level"] for r in self.records} - set(fe.LEVELS), set())
        ledger = fe.read_ledger(ROOT)
        for rec in self.records:
            with self.subTest(rec=rec.id):
                self.assertEqual(ledger[rec.heading_ledger], (rec.fields["level"], fe.FIXED))

    def test_report_holds_no_secret_or_home_path(self) -> None:
        self.assertEqual(xt.redact_feedback(self.text), self.text)
        self.assertNotRegex(self.text, r"/home/(?!<user>)|/Users/(?!<user>)")

    def test_kinds_are_feedback_kinds_and_layers_are_distinct_from_them(self) -> None:
        self.assertLessEqual(set(fe.KINDS), set(xt.FEEDBACK_KINDS))
        self.assertEqual(len(set(fe.LAYERS)), len(fe.LAYERS))

    def test_cli_check_on_real_report(self) -> None:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT)}):
            rc, out, err = run_cli("--json")
        self.assertEqual((rc, err), (0, ""))
        data = json.loads(out)
        self.assertEqual((data["mode"], data["ok"], data["findings"]), ("check", True, []))
        self.assertGreaterEqual(data["records"], fe.MIN_RECORDS)

    def test_real_regressions_and_controls_run_green(self) -> None:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT)}):
            rc, out, err = run_cli("run")
        self.assertEqual(rc, 0, out + err)
        self.assertIn("✓ enforcement run", out)

    def test_real_regressions_turn_red_when_the_fix_is_reverted(self) -> None:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT)}):
            rc, out, err = run_cli("revert")
        self.assertEqual(rc, 0, out + err)
        self.assertIn("✓ enforcement revert", out)


class FixtureCase(unittest.TestCase):
    """Repo giả: sổ audit, mã `src/lib.py` và tệp test nhỏ."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.write("docs/ops/AUDIT-STATUS.md", LEDGER_TEXT)
        self.write("src/lib.py", LIB)
        self.write("tests/test_t.py", FIXTURE_TESTS)
        (self.root / ".git").mkdir()
        (self.root / "README.md").write_text("x\n", encoding="utf-8")

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def record(self, **over: str) -> fe.Record:
        return fe.parse_report(block(**over))[0]

    def check(self, *blocks: str, min_records: int = 1, min_layers: int = 1) -> list[fe.Finding]:
        text = "# Báo cáo\n\n" + "\n\n".join(blocks) + "\n"
        with (
            unittest.mock.patch.object(fe, "MIN_RECORDS", min_records),
            unittest.mock.patch.object(fe, "MIN_LAYERS", min_layers),
        ):
            return fe.check_report(self.root, text, redact)


class ParseRenderTest(FixtureCase):
    def test_round_trip_ignores_prose_and_other_sections(self) -> None:
        text = f"# Tiêu đề\n\nmở đầu\n- Sổ: không thuộc khối\n\n{block()}\n\n## Cách chạy\n\n- Sổ: lạc\n\n{block('ENF-002', ledger='AUD-T-002')}\n"
        recs = fe.parse_report(text)
        self.assertEqual([r.id for r in recs], ["ENF-001", "ENF-002"])
        self.assertEqual(recs[0].block, block())
        self.assertEqual(recs[1].heading_ledger, "AUD-T-002")
        self.assertEqual(recs[0].fields["layer"], "static-check")

    def test_render_collapses_lines_and_redacts_before_saving(self) -> None:
        out = fe.render_record("ENF-009", fields(symptom=f"một\nhai {LEAK}", reason=""), redact)
        self.assertIn("- Triệu chứng: một hai TOKEN=***", out)
        self.assertNotIn(LEAK, out)
        self.assertNotIn("Lý do chọn", out)
        self.assertTrue(out.startswith("## ENF-009 · AUD-T-001\n\n- Sổ: AUD-T-001\n"))
        self.assertEqual(fe.render_record("ENF-010", {}, redact), "## ENF-010 · \n")

    def test_unknown_labels_are_dropped_by_parse(self) -> None:
        rec = fe.parse_report(block() + "\n- Nhãn lạ: x\n")[0]
        self.assertNotIn("Nhãn lạ", rec.fields)
        self.assertEqual(rec.block.splitlines()[-1], "- Nhãn lạ: x")

    def test_read_ledger_missing_file_is_empty(self) -> None:
        self.assertEqual(fe.read_ledger(self.root / "none"), {})
        self.assertEqual(fe.read_ledger(self.root)["AUD-T-002"], ("🟠", "đã sửa"))

    def test_parse_revert_table(self) -> None:
        ok = json.dumps(SWAP)
        self.assertEqual(fe.parse_revert(ok), tuple(SWAP))
        for bad in (
            "không phải json",
            '{"a": 1}',
            '["a", "b"]',
            '["a", "b", 3]',
            '["", "b", "c"]',
            '["/abs", "b", "c"]',
            '["../x", "b", "c"]',
            '["a", "", "c"]',
            '["a", "b", "b"]',
        ):
            with self.subTest(bad=bad):
                self.assertIsNone(fe.parse_revert(bad))


class CheckReportTest(FixtureCase):
    def test_valid_record_has_no_finding(self) -> None:
        self.assertEqual(self.check(block()), [])

    def test_counts_and_layers_have_floors(self) -> None:
        self.assertEqual(codes(self.check(block(), min_records=5, min_layers=4)), ["FE001", "FE011"])
        self.assertEqual(codes(self.check(min_records=0, min_layers=0)), [])
        first = [f for f in fe.check_report(self.root, "", redact) if f.code == "FE001"]
        self.assertEqual((len(first), first[0].record), (1, ""))

    def test_five_layers_satisfy_the_real_floors(self) -> None:
        ledger = "".join(f"| AUD-T-1{i} | 🔴 | đã sửa | x |\n" for i in range(5))
        self.write("docs/ops/AUDIT-STATUS.md", LEDGER_TEXT + ledger)
        blocks = [block(f"ENF-00{i}", ledger=f"AUD-T-1{i}", layer=LAYER_CYCLE[i], kind=fe.KINDS[i]) for i in range(5)]
        self.assertEqual(self.check(*blocks, min_records=fe.MIN_RECORDS, min_layers=fe.MIN_LAYERS), [])

    def test_missing_field_and_heading_mismatch(self) -> None:
        self.assertEqual(codes(self.check(block(cause=""))), ["FE002"])
        self.assertEqual(codes(self.check(block(revert=""))), ["FE002"])
        rec = fe.parse_report(block())[0]
        wrong = fe.Record(rec.id, "AUD-T-002", rec.fields, rec.block)
        self.assertEqual([f.message for f in fe._missing(wrong)], ["ID sổ ở tiêu đề khác dòng Sổ"])

    def test_duplicates_by_id_and_by_ledger(self) -> None:
        found = self.check(block(), block(), block("ENF-002"))
        self.assertEqual([f.message for f in found if f.code == "FE003"].count("ID khối trùng khối trước"), 1)
        self.assertEqual(sum("đã có khối khác" in f.message for f in found), 2)

    def test_closed_sets(self) -> None:
        self.assertIn("FE004", codes(self.check(block(layer="lạ"))))
        self.assertEqual(codes(self.check(block(kind="mien-tru"))), ["FE004"])

    def test_ledger_rows(self) -> None:
        self.assertEqual(codes(self.check(block(ledger="AUD-T-099"))), ["FE005"])
        self.assertEqual(codes(self.check(block(ledger="AUD-T-004"))), ["FE005"])
        self.assertEqual(codes(self.check(block(ledger="AUD-T-003", level="🟢"))), ["FE005"])
        found = self.check(block(level="🟠"))
        self.assertEqual([f.message for f in found], ["Mức 🟠 lệch sổ (🔴)"])
        self.write("docs/ops/AUDIT-STATUS.md", "")
        self.assertEqual(codes(self.check(block())), ["FE005"])

    def test_test_ids_must_resolve(self) -> None:
        for bad in ("module.ca", "tests.test_t.Thiếu.test_reg", "tests.test_t.T.thieu", "tests.khong.T.test_reg"):
            with self.subTest(bad=bad):
                self.assertEqual(codes(self.check(block(regression=bad))), ["FE006"], bad)
        self.write("tests/test_broken.py", "def (:\n")
        self.assertEqual(codes(self.check(block(control="tests.test_broken.T.test_reg"))), ["FE006"])
        self.assertEqual(codes(self.check(block(regression="x" * 3 + ".1.a"))), ["FE006"])

    def test_skipped_or_identical_tests_are_rejected(self) -> None:
        for case in ("T.test_static_skip", "T.test_xfail", "Skipped.test_a"):
            with self.subTest(case=case):
                self.assertEqual(codes(self.check(block(regression=f"tests.test_t.{case}"))), ["FE007"])
        self.assertEqual(codes(self.check(block(control=REG))), ["FE007"])
        self.assertEqual(self.check(block(regression="tests.test_t.T.test_other_decorator")), [])

    def test_evidence_needs_commands_exit_codes_and_both_tests(self) -> None:
        self.assertEqual(codes(self.check(block(evidence="đã chạy"))), ["FE008"])
        self.assertEqual(codes(self.check(block(evidence=f"`unittest {REG} {CTL}` → exit 0"))), ["FE008"])
        self.assertEqual(codes(self.check(block(evidence="`feedback enforce revert` → exit 0"))), ["FE008"])
        self.assertEqual(
            codes(self.check(block(evidence=f"`unittest {REG} {CTL}` → exit 1; `feedback enforce revert` → exit 0"))),
            ["FE008"],
        )
        self.assertEqual(
            codes(self.check(block(evidence=f"`unittest {REG} {CTL}` → exit 0; `feedback enforce revert` → exit 1"))),
            ["FE008"],
        )

    def test_revert_spec_must_match_exactly_once(self) -> None:
        def spec(path: str, old: str, new: str) -> str:
            return json.dumps([path, old, new])

        for bad in (
            "không phải json",
            spec("src/none.py", "a", "b"),
            spec("src/lib.py", "khong co", "b"),
            spec("src/lib.py", "e", "b"),
        ):
            with self.subTest(bad=bad):
                self.assertEqual(codes(self.check(block(revert=bad))), ["FE010"])
        self.assertEqual(self.check(block(revert=spec("src/lib.py", "return", "yield"))), [])

    def test_unredacted_or_non_canonical_blocks_are_rejected(self) -> None:
        raw = fe.render_record("ENF-001", fields(symptom=f"lộ {LEAK}"), lambda s: s)
        self.assertEqual(codes(self.check(raw)), ["FE009", "FE012"])
        self.assertEqual(codes(self.check(block() + "\n\nnhiều dòng thừa")), ["FE012"])
        swapped = block().replace("- Mức: 🔴\n- Lớp: static-check", "- Lớp: static-check\n- Mức: 🔴")
        self.assertEqual(codes(self.check(swapped)), ["FE012"])


class RunTest(FixtureCase):
    def test_run_green_ok_and_fail(self) -> None:
        self.assertEqual(fe.run_green(self.root, self.record(), redact), [])
        bad = fe.run_green(self.root, self.record(control="tests.test_t.T.test_fail"), redact)
        self.assertEqual(codes(bad), ["FE021"])
        self.assertIn("exit 1", bad[0].message)

    def test_run_green_rejects_runtime_skips(self) -> None:
        found = fe.run_green(self.root, self.record(control="tests.test_t.T.test_dynamic_skip"), redact)
        self.assertEqual([f.code for f in found], ["FE021"])
        self.assertIn("skip", found[0].message)

    def test_timeout_is_reported_for_run_and_revert(self) -> None:
        boom = subprocess.TimeoutExpired("x", 1)
        with unittest.mock.patch.object(fe.subprocess, "run", side_effect=boom):
            self.assertEqual([f.code for f in fe.run_green(self.root, self.record(), redact, 3)], ["FE023"])
            self.assertEqual([f.code for f in fe.run_revert(self.root, self.record(), redact, 3)], ["FE023"])

    def test_tail_is_redacted(self) -> None:
        self.write(
            "tests/test_leak.py",
            f"import unittest\n\n\nclass L(unittest.TestCase):\n    def test_x(self):\n        self.fail('{LEAK}')\n",
        )
        found = fe.run_green(self.root, self.record(regression="tests.test_leak.L.test_x"), redact)
        self.assertIn("TOKEN=***", found[0].message)
        self.assertNotIn(LEAK, found[0].message)

    def test_revert_turns_regression_red_and_leaves_control_green(self) -> None:
        self.assertEqual(fe.run_revert(self.root, self.record(), redact), [])
        self.assertEqual((self.root / "src/lib.py").read_text(encoding="utf-8"), LIB)

    def test_revert_without_effect_or_breaking_control_is_reported(self) -> None:
        noop = json.dumps(["src/lib.py", "def norm", "def  norm"])
        self.assertEqual(codes(fe.run_revert(self.root, self.record(revert=noop), redact)), ["FE022"])
        both = json.dumps(["src/lib.py", 'text.removeprefix("B")', '"x!"'])
        found = fe.run_revert(self.root, self.record(revert=both), redact)
        self.assertEqual([f.message for f in found], ["gỡ sửa làm đối chứng đỏ: đối chứng không tách được ca hợp lệ"])

    def test_revert_with_bad_spec_is_reported(self) -> None:
        self.assertEqual(codes(fe.run_revert(self.root, self.record(revert="hỏng"), redact)), ["FE010"])

    def test_revert_never_writes_through_links_or_top_level_files(self) -> None:
        (self.root / "top.py").write_text('V = "B"\n', encoding="utf-8")
        link = self.root / "src" / "alias.py"
        link.symlink_to(self.root / "src" / "lib.py")
        (self.root / "src" / "lib.py").write_text(LIB.replace("def norm", "def _n"), encoding="utf-8")
        self.write("src/lib.py", LIB + "# B\n")
        for path, old in (("top.py", '"B"'), ("src/alias.py", "removeprefix")):
            with self.subTest(path=path):
                rec = self.record(revert=json.dumps([path, old, "xx"]))
                self.assertIsInstance(fe.run_revert(self.root, rec, redact), list)
        self.assertEqual((self.root / "top.py").read_text(encoding="utf-8"), 'V = "B"\n')
        self.assertEqual((self.root / "src" / "lib.py").read_text(encoding="utf-8"), LIB + "# B\n")


class CloneTest(FixtureCase):
    """AUD-HAR-1038/1040: bản sao tạm chỉ chép tệp đích và `tests`, không ghi xuyên về bản gốc, lỗi chép có mã."""

    def clone(self, path: str) -> Path:
        dest = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fe._clone(self.root, dest, PurePosixPath(path))
        return dest

    def test_only_target_file_and_tests_are_copied(self) -> None:
        self.write("src/other.py", "X = 1\n")
        self.write(".claude/worktrees/big/blob.txt", "nặng\n")
        self.write(".claude/hooks/guard.py", "G = 1\n")
        dest = self.clone(".claude/hooks/guard.py")
        self.assertTrue((dest / ".claude/hooks/guard.py").is_file())
        self.assertFalse((dest / ".claude/hooks/guard.py").is_symlink())
        self.assertFalse((dest / ".claude").is_symlink())
        self.assertTrue((dest / ".claude/worktrees").is_symlink())
        self.assertTrue((dest / "src").is_symlink())
        self.assertTrue((dest / "tests").is_dir() and not (dest / "tests").is_symlink())
        self.assertTrue((dest / "tests/test_t.py").is_file())
        self.assertFalse((dest / ".git").exists())

    def test_sibling_files_on_the_path_are_real_copies_and_subdirs_stay_links(self) -> None:
        self.write("src/other.py", "X = 1\n")
        self.write("src/sub/deep.py", "D = 1\n")
        (self.root / "src" / "alias.py").symlink_to(self.root / "src" / "other.py")
        dest = self.clone("src/lib.py")
        self.assertFalse((dest / "src/lib.py").is_symlink())
        self.assertFalse((dest / "src/other.py").is_symlink())
        self.assertEqual((dest / "src/other.py").read_text(encoding="utf-8"), "X = 1\n")
        self.assertFalse((dest / "README.md").is_symlink())
        self.assertTrue((dest / "src/sub").is_symlink())
        self.assertTrue((dest / "src/alias.py").is_symlink())
        self.assertTrue((dest / "src/other.py").resolve().is_relative_to(dest.resolve()))

    def write_cli_fixture(self, value_path: str) -> None:
        """Script `scripts/cli.py` nạp mã cạnh nó qua `Path(__file__).resolve()` như `xt.py` (AUD-HAR-1046)."""
        self.write(value_path, 'def value():\n    return "fixed"\n')
        module = PurePosixPath(value_path).relative_to("scripts").with_suffix("").as_posix().replace("/", ".")
        self.write(
            "scripts/cli.py",
            "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parent))\n"
            f"from {module} import value\nprint(value())\n",
        )
        self.write(
            "tests/test_cli.py",
            "import subprocess\nimport sys\nimport unittest\nfrom pathlib import Path\n\n"
            "ROOT = Path(__file__).resolve().parent.parent\nsys.path.insert(0, str(ROOT / 'scripts'))\n\n\n"
            "class C(unittest.TestCase):\n"
            "    def test_direct(self):\n        import helper\n        self.assertEqual(helper.value(), 'fixed')\n\n"
            "    def test_cli(self):\n"
            "        out = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'cli.py')], capture_output=True, text=True)\n"
            "        self.assertEqual(out.stdout.strip(), 'fixed', out.stderr)\n\n"
            "    def test_ok(self):\n        pass\n",
        )

    def test_cli_regression_through_sibling_script_goes_red(self) -> None:
        self.write_cli_fixture("scripts/pkg/mod.py")
        rec = self.record(
            regression="tests.test_cli.C.test_cli",
            control="tests.test_cli.C.test_ok",
            revert=json.dumps(["scripts/pkg/mod.py", 'return "fixed"', 'return "broken"']),
        )
        self.assertEqual(fe.run_revert(self.root, rec, redact), [])

    def test_cli_control_through_sibling_script_sees_the_revert(self) -> None:
        self.write_cli_fixture("scripts/helper.py")
        rec = self.record(
            regression="tests.test_cli.C.test_direct",
            control="tests.test_cli.C.test_cli",
            revert=json.dumps(["scripts/helper.py", 'return "fixed"', 'return "broken"']),
        )
        found = fe.run_revert(self.root, rec, redact)
        self.assertEqual([f.message for f in found], ["gỡ sửa làm đối chứng đỏ: đối chứng không tách được ca hợp lệ"])
        self.assertIn('"fixed"', (self.root / "scripts/helper.py").read_text(encoding="utf-8"))

    def test_target_inside_tests_is_copied_with_tests(self) -> None:
        dest = self.clone("tests/test_t.py")
        self.assertFalse((dest / "tests/test_t.py").is_symlink())
        self.assertTrue((dest / "src").is_symlink())

    def test_revert_through_directory_link_never_touches_the_original(self) -> None:
        self.write("real/lib.py", LIB)
        (self.root / "src" / "lnk").symlink_to(Path("..") / "real")
        rec = self.record(revert=json.dumps(["src/lnk/lib.py", 'text.removeprefix("B")', "text"]))
        self.assertIsInstance(fe.run_revert(self.root, rec, redact), list)
        self.assertEqual((self.root / "real/lib.py").read_text(encoding="utf-8"), LIB)
        self.assertTrue((self.root / "src/lnk").is_symlink())

    def test_target_resolving_outside_the_temp_tree_is_refused(self) -> None:
        self.write("real/lib.py", LIB)
        (self.root / "tests" / "lnk").symlink_to(Path("..") / "real")
        rec = self.record(revert=json.dumps(["tests/lnk/lib.py", 'text.removeprefix("B")', "text"]))
        found = fe.run_revert(self.root, rec, redact)
        self.assertEqual(codes(found), ["FE024"])
        self.assertIn("ngoài thư mục tạm", found[0].message)
        self.assertEqual((self.root / "real/lib.py").read_text(encoding="utf-8"), LIB)

    def test_copy_errors_become_a_coded_finding(self) -> None:
        errors = (OSError(28, "No space left on device"), shutil.Error([("a", "b", "không đọc được")]))
        for error in errors:
            with self.subTest(error=type(error).__name__):
                with unittest.mock.patch.object(fe.shutil, "copytree", side_effect=error):
                    found = fe.run_revert(self.root, self.record(), redact)
                self.assertEqual(codes(found), ["FE024"])
                self.assertIn("không dựng được bản sao tạm", found[0].message)
        with unittest.mock.patch.object(fe.shutil, "copy2", side_effect=OSError(13, "Permission denied")):
            self.assertEqual(codes(fe.run_revert(self.root, self.record(), redact)), ["FE024"])

    def test_missing_or_undecodable_target_is_a_coded_finding(self) -> None:
        gone = self.record(revert=json.dumps(["src/none.py", "a", "b"]))
        self.assertEqual(codes(fe.run_revert(self.root, gone, redact)), ["FE024"])
        (self.root / "src" / "bin.py").write_bytes(b"\xff\xfe\x00")
        binary = self.record(revert=json.dumps(["src/bin.py", "a", "b"]))
        self.assertEqual(codes(fe.run_revert(self.root, binary, redact)), ["FE024"])

    def test_message_is_redacted(self) -> None:
        with unittest.mock.patch.object(fe.shutil, "copytree", side_effect=OSError(f"{LEAK} đầy")):
            found = fe.run_revert(self.root, self.record(), redact)
        self.assertIn("TOKEN=***", found[0].message)
        self.assertNotIn(LEAK, found[0].message)

    def test_missing_tests_dir_is_a_coded_finding(self) -> None:
        shutil.rmtree(self.root / "tests")
        self.assertEqual(codes(fe.run_revert(self.root, self.record(), redact)), ["FE024"])


class ControlErrorTest(FixtureCase):
    """AUD-HAR-1040: đối chứng hỏng ở `setUpClass`/import không còn lọt thành "đối chứng xanh"."""

    BROKEN = (
        "import unittest\n\n\nclass B(unittest.TestCase):\n"
        "    @classmethod\n    def setUpClass(cls):\n        raise RuntimeError('hỏng')\n\n"
        "    def test_c(self):\n        pass\n"
    )

    def test_setup_class_error_in_control_is_reported(self) -> None:
        self.write("tests/test_b.py", self.BROKEN)
        found = fe.run_revert(self.root, self.record(control="tests.test_b.B.test_c"), redact)
        self.assertEqual(codes(found), ["FE022"])
        self.assertIn("đối chứng", found[0].message)

    def test_import_error_in_control_is_reported(self) -> None:
        self.write("tests/test_imp.py", "import không_có_mô_đun_này\n")
        found = fe.run_revert(self.root, self.record(control="tests.test_imp.I.test_c"), redact)
        self.assertEqual(codes(found), ["FE022"])
        self.assertIn("đối chứng", found[0].message)

    def test_same_method_name_in_another_class_is_not_confused_with_regression(self) -> None:
        self.write(
            "tests/test_same.py",
            "import sys\nimport unittest\nfrom pathlib import Path\n\n"
            "sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))\n"
            "from lib import norm\n\n\nclass A(unittest.TestCase):\n    def test_x(self):\n"
            "        self.assertEqual(norm('Bx'), 'x')\n\n\nclass C(unittest.TestCase):\n    def test_x(self):\n        pass\n",
        )
        rec = self.record(regression="tests.test_same.A.test_x", control="tests.test_same.C.test_x")
        self.assertEqual(fe.run_revert(self.root, rec, redact), [])


class CliTest(FixtureCase):
    def report(self, *blocks: str) -> None:
        self.write("docs/ops/ENFORCEMENT-REPORT.md", "# R\n\n" + "\n\n".join(blocks) + "\n")

    def cli(self, mode: str, *only: str, as_json: bool = False) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            unittest.mock.patch.object(fe, "MIN_RECORDS", 1),
            unittest.mock.patch.object(fe, "MIN_LAYERS", 1),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            rc = fe.cli(self.root, fe.DEFAULT_REPORT, mode, as_json, redact, only)
        return rc, out.getvalue(), err.getvalue()

    def test_missing_report_and_unknown_only_exit_2(self) -> None:
        rc, out, err = self.cli("check")
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("không đọc được", err)
        self.report(block())
        rc, out, err = self.cli("run", "ENF-404")
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("ENF-404", err)

    def test_check_run_and_revert_succeed_on_valid_report(self) -> None:
        self.report(block(), block("ENF-002", ledger="AUD-T-002", level="🟠"))
        for mode in ("check", "run", "revert"):
            with self.subTest(mode=mode):
                rc, out, err = self.cli(mode)
                self.assertEqual((rc, err), (0, ""))
                self.assertIn(f"✓ enforcement {mode}: 2 bản ghi, 0 lỗi", out)

    def test_structural_errors_stop_before_running(self) -> None:
        self.report(block(kind="mien-tru"))
        rc, out, _ = self.cli("run")
        self.assertEqual(rc, 1)
        self.assertIn("✗ [FE004] ENF-001:", out)
        self.assertIn("✗ enforcement run: 1 bản ghi, 1 lỗi", out)

    def test_only_selects_records_and_run_failures_are_reported(self) -> None:
        self.report(block(), block("ENF-002", ledger="AUD-T-002", level="🟠", control="tests.test_t.T.test_fail"))
        self.assertEqual(self.cli("run", "ENF-001")[0], 0)
        rc, out, _ = self.cli("run", "ENF-002")
        self.assertEqual(rc, 1)
        self.assertIn("[FE021] ENF-002", out)

    def test_json_output(self) -> None:
        self.report(block(kind="mien-tru"))
        rc, out, _ = self.cli("check", as_json=True)
        data = json.loads(out)
        self.assertEqual(rc, 1)
        self.assertEqual((data["ok"], data["records"], data["findings"][0]["code"]), (False, 1, "FE004"))
        self.assertEqual(self.cli("check", "ENF-001", as_json=True)[0], 1)

    def test_findings_without_record_print_a_dash(self) -> None:
        self.write("docs/ops/ENFORCEMENT-REPORT.md", "# R\n")
        rc, out, _ = self.cli("check")
        self.assertEqual(rc, 1)
        self.assertIn("✗ [FE001] -:", out)


class XtHandlerTest(FixtureCase):
    def test_xt_loads_the_module_once_and_runs_modes(self) -> None:
        self.write("docs/ops/ENFORCEMENT-REPORT.md", "# R\n\n" + block() + "\n")
        env = {"CLAUDE_PROJECT_DIR": str(self.root)}
        with unittest.mock.patch.dict(sys.modules), unittest.mock.patch.dict(os.environ, env):
            sys.modules.pop("xt_feedback_enforcement", None)
            first = run_cli("--only", "ENF-001")
            second = run_cli("check", "--json", "--report", fe.DEFAULT_REPORT)
        self.assertEqual(first[0], 1)  # sàn mặc định MIN_RECORDS=5, MIN_LAYERS=4
        self.assertIn("[FE001]", first[1])
        self.assertEqual(second[0], 1)
        self.assertEqual(json.loads(second[1])["mode"], "check")

    def test_without_the_repo_only_package_the_command_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as empty, unittest.mock.patch.object(xt, "SCRIPT_DIR", Path(empty)):
            rc, out, err = run_cli()
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("chỉ chạy ở repo khung", err)


if __name__ == "__main__":
    unittest.main()
