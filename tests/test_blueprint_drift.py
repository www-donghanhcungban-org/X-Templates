"""Blueprint lệch với khung đang cài (R-11, T-5810): `install.py`, `doctor`, `release-check` cảnh báo kèm lệnh sửa."""

from __future__ import annotations

import io
import json
import re
import shlex
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import install
import xt
import xt_blueprint
import xt_blueprint_drift as drift
from test_xt import AUTHX_MODULE, make_framework, write, xt_cli

CODE = "blueprint-drift"


class DriftCase(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.fw = make_framework(self.base)
        write(self.fw / "08-backend" / "authx.md", AUTHX_MODULE)
        (self.base / "VERSION").write_text("9.8.7\n", encoding="utf-8")
        self.bp = self.base / "BLUEPRINT.md"
        self.backlog = self.base / "BLUEPRINT-BACKLOG.md"
        self.compose()

    def compose(self) -> None:
        xt.compose_write(self.fw, "web-app", ["fintech"], "S", False, self.bp, quiet=True)

    def edit(self, path: Path, old: str, new: str) -> None:
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def change_framework(self) -> None:
        """Thêm, bớt, đổi chữ, đổi mức: mỗi loại một mục."""
        api = self.fw / "08-backend" / "api.md"
        self.edit(api, "RFC 9457", "RFC 7807")
        self.edit(api, "```markdown", "- [ ] `BE-API-090` **MUST** Mục mới. → Kiểm: test.\n\n```markdown")
        security = self.fw / "01-baseline" / "security.md"
        self.edit(security, "- [ ] `BASE-SEC-001` **MUST** Không commit bí mật. → Kiểm: gitleaks trong CI.\n", "")
        self.edit(security, "`BASE-SEC-002` **MUST@L**", "`BASE-SEC-002` **MUST**")

    def compare(self) -> "drift.Drift | None":
        return drift.compare(xt, self.bp, self.fw)

    def warning(self, name: str = "") -> str:
        return drift.warning(xt, self.base, self.fw, name)


class CompareTest(DriftCase):
    def test_no_blueprint_is_silent(self) -> None:
        self.bp.unlink()
        self.assertIsNone(self.compare())
        self.assertEqual(self.warning(), "")

    def test_same_compose_id_skips_recomposing(self) -> None:
        with unittest.mock.patch.object(xt_blueprint, "_compose_sections", side_effect=AssertionError("ghép lại")):
            self.assertIsNone(self.compare())

    def test_reports_every_kind_of_change(self) -> None:
        self.change_framework()
        got = self.compare()
        assert got is not None
        self.assertEqual(
            (got.added, got.removed, got.reworded, got.releveled, got.problem),
            (["BE-API-090"], ["BASE-SEC-001"], ["BE-API-001"], ["BASE-SEC-002"], ""),
        )
        self.assertEqual((got.built, got.installed), ("9.8.7", "9.8.7"))

    def test_project_state_and_own_items_are_not_drift(self) -> None:
        self.edit(self.bp, "- [ ] `BASE-SEC-001`", "- [x] `BASE-SEC-001`")
        self.edit(self.bp, "Kiểm: gitleaks trong CI.", "Kiểm: gitleaks trong CI. — Bằng chứng: docs/a.md")
        self.edit(self.backlog, "Kiểm: test contract.", "Kiểm: test contract. · ghi chú của dự án")
        self.bp.write_text(
            self.bp.read_text(encoding="utf-8")
            + f"\n{xt_blueprint.OWN_HEADING}\n\n- [ ] `PRJ-API-001` **MUST** Mục riêng.\n",
            encoding="utf-8",
        )
        (self.base / "VERSION").write_text("9.9.0\n", encoding="utf-8")  # compose_id đổi, mục thì không
        self.assertIsNone(self.compare())

    def test_format_one_files_are_still_compared(self) -> None:
        for path in (self.bp, self.backlog):
            text = path.read_text(encoding="utf-8")
            path.write_text(re.sub(r"(?m)^(format|framework|compose_id|include_may|layout): .*\n", "", text), "utf-8")
        self.assertIsNone(self.compare())
        self.change_framework()
        got = self.compare()
        assert got is not None
        self.assertEqual((got.reworded, got.built), (["BE-API-001"], ""))
        self.assertIn("bản không ghi phiên bản", self.warning())

    def test_unicode_normalization_is_not_drift(self) -> None:
        self.bp.write_text(unicodedata.normalize("NFD", self.bp.read_text(encoding="utf-8")), encoding="utf-8")
        (self.base / "VERSION").write_text("9.9.0\n", encoding="utf-8")
        self.assertIsNone(self.compare())

    def test_line_endings_are_not_drift(self) -> None:
        """Git trên Windows có thể đổi riêng một tệp sang CRLF: cặp vẫn cùng lần ghép."""
        plain = {p: p.read_bytes() for p in (self.bp, self.backlog)}
        for crlf in ((self.bp,), (self.backlog,), (self.bp, self.backlog)):
            with self.subTest([p.name for p in crlf]):
                for p, raw in plain.items():
                    p.write_bytes(raw.replace(b"\n", b"\r\n") if p in crlf else raw)
                self.assertEqual(self.warning(), "")

    def test_plain_note_on_item_without_tail_is_not_drift(self) -> None:
        xt.compose_write(self.fw, "web-app", ["fintech"], "S", True, self.bp, quiet=True)
        self.edit(self.backlog, "Bug bounty.", "Bug bounty. — xong ở PR #12")
        (self.base / "VERSION").write_text("9.9.0\n", encoding="utf-8")
        self.assertIsNone(self.compare())

    def test_broken_inputs_say_cannot_compare(self) -> None:
        main = self.bp.read_text(encoding="utf-8")
        rest = self.backlog.read_text(encoding="utf-8")
        cases: dict[str, tuple[bytes, str | None]] = {
            "rỗng": (b"", rest),
            "không frontmatter": (b"# Blueprint\n", rest),
            "không phải UTF-8": (b"\xff\xfe", rest),
            "hồ sơ lạ": (main.replace("profile: web-app", "profile: khong-co").encode(), rest),
            "thiếu quy mô": (main.replace("scale: S\n", "").encode(), rest),
            "mất backlog": (main.encode(), None),
            "không khai backlog": (re.sub(r"(?m)^backlog: .*\n", "", main).encode(), rest),
            "cặp lệch": (main.encode(), re.sub(r"(?m)^compose_id: .*$", "compose_id: 000000000000", rest)),
        }
        for name, (head, tail) in cases.items():
            with self.subTest(name):
                self.bp.write_bytes(head)
                self.backlog.unlink(missing_ok=True)
                if tail is not None:
                    self.backlog.write_text(tail, encoding="utf-8")
                got = self.compare()
                assert got is not None
                self.assertTrue(got.problem)
                line = self.warning()
                self.assertIn("không so được", line)
                self.assertNotIn("compose --refresh", line)
                self.assertNotIn("\n", line)

    def test_io_error_says_cannot_compare(self) -> None:
        with unittest.mock.patch.object(xt_blueprint, "_prepare", side_effect=PermissionError("cấm đọc")):
            self.assertIn("không so được với khung đang cài — cấm đọc", self.warning())


class CommandTest(DriftCase):
    def test_printed_command_runs_and_clears_the_warning(self) -> None:
        self.change_framework()
        line = self.warning()
        self.assertNotIn("\n", line)
        for part in ("thêm (1): BE-API-090", "bớt (1): BASE-SEC-001", "đổi chữ (1): BE-API-001", "đổi mức (1)"):
            self.assertIn(part, line)
        argv = shlex.split(line.split("dự án): ", 1)[1])
        self.assertEqual(argv[0], "python3")
        self.assertEqual((self.base / argv[1]).resolve(), (ROOT / "scripts" / "xt.py").resolve())
        done = xt_cli(*argv[2:], cwd=self.base)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.warning(), "")

    def test_default_framework_of_the_script_needs_no_flag(self) -> None:
        self.change_framework()
        line = drift.warning(xt, self.base, self.fw, script=self.base / "scripts" / "xt.py")
        self.assertTrue(line.endswith("python3 scripts/xt.py compose --refresh --out BLUEPRINT.md"), line)

    def test_blueprint_declared_by_autopilot_state_is_the_one_checked(self) -> None:
        (self.base / "docs").mkdir()
        self.bp = self.base / "docs" / "BP.md"
        self.compose()
        write(self.base / ".autopilot" / "state.json", json.dumps({"blueprint": "docs/BP.md"}))
        self.change_framework()
        self.assertIn("--out docs/BP.md", self.warning())


class SurfaceTest(DriftCase):
    def findings(self, deep: bool = True) -> list["xt.Finding"]:
        return [f for f in xt.doctor_findings(self.base, self.fw, deep, offline=True) if f.code == CODE]

    def test_doctor_warns_only(self) -> None:
        self.assertEqual(self.findings(), [])
        self.change_framework()
        [found] = self.findings()
        self.assertEqual(found.level, "warn")
        self.assertIn("compose --refresh", found.msg)
        self.assertEqual(self.findings(deep=False), [])  # `loop init` không trả giá ghép lại

    def release_rows(self) -> tuple[list[dict[str, str]], list[str]]:
        with unittest.mock.patch.object(xt, "DEFAULT_FRAMEWORK", self.fw):
            out = xt.release_check(self.base, "BLUEPRINT.md", "docs/ops/AUDIT-STATUS.md")
        return [r for r in out["rows"] if r["id"] == "blueprint_drift"], out["fails"]

    def test_release_check_adds_a_warning_row_that_never_blocks(self) -> None:
        self.assertEqual(self.release_rows()[0], [])
        self.change_framework()
        [row], fails = self.release_rows()
        self.assertEqual((row["level"], row["result"]), ("SHOULD", "WARN"))
        self.assertIn("compose --refresh", row["evidence"])
        self.assertNotIn("blueprint_drift", fails)

    def cli_rows(self, fw: Path) -> dict[str, dict[str, str]]:
        out = io.StringIO()
        with (
            unittest.mock.patch.object(xt, "DEFAULT_FRAMEWORK", self.base / "không-có"),
            unittest.mock.patch.object(xt, "project_dir", return_value=self.base),
            redirect_stdout(out),
        ):
            xt.main(["--framework", str(fw), "release-check", "--json"])
        return {r["id"]: r for r in json.loads(out.getvalue())["rows"]}

    def test_release_check_uses_the_chosen_framework(self) -> None:
        """`--framework` của gói .pyz: hàng `blueprint` lẫn `blueprint_drift` đọc khung đó, không đọc khung mặc định."""
        table = "11-autonomous-loop/stop-points-and-escalation.md"
        write(self.fw / table, (ROOT / "framework" / table).read_text(encoding="utf-8"))
        rows = self.cli_rows(self.fw)
        self.assertIn("MUST mở", rows["blueprint"]["evidence"])
        self.assertNotIn("blueprint_drift", rows)

    def test_missing_framework_file_is_not_blamed_on_the_blueprint(self) -> None:
        row = self.cli_rows(self.fw)["blueprint"]
        self.assertEqual(row["result"], "FAIL")
        self.assertIn("stop-points-and-escalation.md", row["evidence"])
        self.assertIn("--framework", row["evidence"])
        self.assertNotIn("BLUEPRINT.md", row["evidence"])

    def test_minimal_framework_without_the_module_stays_quiet(self) -> None:
        self.change_framework()
        with unittest.mock.patch.object(xt, "_sibling_imports", return_value=None):
            self.assertEqual(xt._blueprint_drift(self.base, self.fw), "")


class InstallUpgradeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.target = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def install(self) -> str:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(install.main([str(self.target), "--label", "test"]), 0)
        return out.getvalue() + err.getvalue()

    def drift_lines(self) -> list[str]:
        return [line for line in self.install().splitlines() if "BLUEPRINT.md" in line and "khung đang cài" in line]

    def test_upgrade_prints_one_line_with_a_working_command(self) -> None:
        self.install()
        self.assertEqual(self.drift_lines(), [])  # chưa có blueprint
        fw = self.target / ".xtemplates" / "framework"
        bp = self.target / "BLUEPRINT.md"
        xt.compose_write(fw, "web-app", [], "S", False, bp, quiet=True)
        self.assertEqual(self.drift_lines(), [])  # vừa ghép
        text = bp.read_text(encoding="utf-8")
        item = re.search(r"(?m)^- \[ \] `([A-Z0-9-]+)` \*\*MUST\*\*.*\n", text)
        assert item is not None
        old = re.sub(r"(?m)^compose_id: .*$", "compose_id: 000000000000", text.replace(item[0], ""))
        bp.write_text(old, encoding="utf-8")
        backlog = self.target / "BLUEPRINT-BACKLOG.md"
        backlog.write_text(
            re.sub(r"(?m)^compose_id: .*$", "compose_id: 000000000000", backlog.read_text(encoding="utf-8")), "utf-8"
        )
        [line] = self.drift_lines()
        self.assertIn(f"thêm (1): {item[1]}", line)
        command = line.split("dự án): ", 1)[1]
        self.assertEqual(command, "python3 .xtemplates/scripts/xt.py compose --refresh --out BLUEPRINT.md")
        argv = [sys.executable, *shlex.split(command)[1:]]
        done = subprocess.run(argv, cwd=self.target, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.drift_lines(), [])

    def test_source_without_the_module_stays_quiet(self) -> None:
        (self.target / "BLUEPRINT.md").write_text("# tay\n", encoding="utf-8")
        with unittest.mock.patch.dict(sys.modules, {"xt_blueprint_drift": None}):
            install.report_blueprint_drift(self.target)


if __name__ == "__main__":
    unittest.main()
