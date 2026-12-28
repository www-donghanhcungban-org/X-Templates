"""T-4019: `release-check` tách ba trạng thái (kiểm kỹ thuật · nội dung đã ký đúng vân tay · đã phân phối); trạng thái chờ ký
không nói "human" khi agent là người ký; lược đồ 4, bên đọc nhận cả tên cũ `pending_human` và schema 3 một chu kỳ; consumer
chỉ tin `promotion.state == approved`, không tin riêng `go`/exit code."""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import xt
import xt_flow
import xt_release_ops
import xt_rollback_drill
from test_xt import audit_status_text


def row(rid: str, result: str, level: str = "BLOCKER") -> dict:
    return {"id": rid, "result": result, "level": level, "evidence": "x"}


class StatesTest(unittest.TestCase):
    def states(self, rows, fails, state, reasons=("r",)):
        return xt.release_states(rows, fails, {"state": state, "reasons": list(reasons)})

    def test_technical_passed_or_failed_with_ids(self):
        ok = self.states([row("deploy", "PASS")], [], "approved")
        self.assertEqual(ok["technical"], {"state": "passed", "fails": []})
        bad = self.states([row("deploy", "PASS")], ["blueprint", "tree"], "blocked")
        self.assertEqual(bad["technical"], {"state": "failed", "fails": ["blueprint", "tree"]})

    def test_signed_state_follows_promotion_not_exit_code(self):
        for promo, want in (
            ("approved", "signed"),
            ("rejected", "rejected"),
            ("pending_signoff", "pending"),
            ("pending_human", "pending"),  # tên cũ vẫn đọc được
            ("blocked", "not_ready"),
            ("lạ", "not_ready"),  # trạng thái lạ: không bao giờ là signed
        ):
            with self.subTest(promo=promo):
                self.assertEqual(self.states([], [], promo)["signed"]["state"], want)

    def test_distributed_comes_from_the_deploy_row(self):
        for result, want in (("PASS", "deployed"), ("FAIL", "not_distributed"), ("N/A", "not_configured")):
            with self.subTest(result=result):
                self.assertEqual(self.states([row("deploy", result)], [], "approved")["distributed"], want)
        self.assertEqual(self.states([], [], "approved")["distributed"], "not_configured")  # không có hàng deploy

    def test_three_states_are_independent(self):
        got = self.states([row("deploy", "PASS")], ["tree"], "approved")
        self.assertEqual(
            (got["technical"]["state"], got["signed"]["state"], got["distributed"]), ("failed", "signed", "deployed")
        )


class ConstantsTest(unittest.TestCase):
    def test_promotion_names_do_not_shadow_the_loop_verdict_constant(self):
        self.assertEqual(xt.PENDING_HUMAN, "done-pending-human")  # verdict vòng lặp, không phải trạng thái promotion
        self.assertEqual((xt.PROMO_PENDING_SIGNOFF, xt.PROMO_PENDING_HUMAN), ("pending_signoff", "pending_human"))


class PromotionNamingTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.subject = {"head": "a" * 40, "tree": None, "digest": None, "content": "b" * 64}

    def promotion(self, agent: bool, fails=(), human=("go_no_go",)):
        with unittest.mock.patch.object(xt, "release_agent_signoff", return_value=agent):
            return xt._release_promotion(self.base, list(fails), list(human), self.subject)

    def test_agent_signer_names_the_state_signoff_not_human(self):
        got = self.promotion(True)
        self.assertEqual((got["state"], got["signer"]), ("pending_signoff", "agent"))
        self.assertTrue(xt.promotion_pending(got["state"]))

    def test_human_signer_keeps_the_accurate_old_name(self):
        got = self.promotion(False)
        self.assertEqual((got["state"], got["signer"]), ("pending_human", "human"))
        self.assertTrue(xt.promotion_pending(got["state"]))

    def test_agent_is_the_signer_only_when_the_signature_is_the_sole_human_item(self):
        """Review lô B (🟢): `release-sign` từ chối khi còn việc người ngoài chữ ký — khi đó phải gọi là chờ người."""
        self.assertEqual(self.promotion(True, human=("go_no_go",))["signer"], "agent")
        for human in (("prod_switch",), ("go_no_go", "acceptance"), ("acceptance",)):
            with self.subTest(human=human):
                got = self.promotion(True, human=human)
                self.assertEqual((got["state"], got["signer"]), ("pending_human", "human"))

    def test_unsigned_without_human_rows_follows_the_same_rule(self):
        self.assertEqual(self.promotion(True, human=())["state"], "pending_signoff")
        self.assertEqual(self.promotion(False, human=())["state"], "pending_human")

    def test_blocked_unchanged_and_helper_rejects_other_states(self):
        self.assertEqual(self.promotion(True, fails=("tree",))["state"], "blocked")
        for state in ("approved", "rejected", "blocked", "", "pending", None):
            self.assertFalse(xt.promotion_pending(state))


class ReaderCompatibilityTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.base, self.main = tmp / "base", tmp / "main"
        for d in (self.base, self.main):
            d.mkdir()
            (d / "VERSION").write_text("9.9.9\n", encoding="utf-8")
            (d / "xt.yaml").write_text("release_signoff: agent\n", encoding="utf-8")
        self.target = "c" * 40
        self.versions: list[str] = []

    def check(self, docs=None, **release):
        """`docs`: GO-NO-GO theo thư mục (`{base|main: {path: text}}`); vắng = hai bên cùng rỗng."""
        doc = {
            "head": self.target,
            "subject": {"head": self.target, "content": "d" * 64},
            "go": True,
            "human": ["go_no_go"],
            "verdict": "GO (chờ người)",
            "promotion": {"state": "pending_signoff", "reasons": ["go_no_go"]},
        } | release
        core = SimpleNamespace(
            _go_no_go_docs=lambda base, version: (
                self.versions.append(version) or list((docs or {}).get(base, {}).items())
            ),
            release_check=lambda base, blueprint, status: doc,
            promotion_pending=xt.promotion_pending,
            RELEASE_SIGN_BLUEPRINT="BLUEPRINT.md",
            RELEASE_SIGN_STATUS="docs/ops/AUDIT-STATUS.md",
        )
        return xt_release_ops.approved_for_tag(core, self.base, self.main, self.target)

    def test_both_pending_names_wait_for_signoff(self):
        for state in ("pending_signoff", "pending_human"):
            with self.subTest(state=state):
                self.assertFalse(self.check(promotion={"state": state, "reasons": ["go_no_go"]}))

    def test_only_approved_with_go_is_accepted(self):
        approved = {"state": "approved", "reasons": ["GO-NO-GO.md"]}
        self.assertTrue(self.check(promotion=approved, verdict="GO", human=[]))
        with self.assertRaises(ValueError):  # go True nhưng chưa approved: exit 0 không đủ
            self.check(promotion={"state": "pending_signoff", "reasons": ["x"]}, human=["go_no_go", "prod_switch"])
        with self.assertRaises(ValueError):
            self.check(promotion={"state": "rejected", "reasons": ["x"]}, verdict="GO", human=[])
        with self.assertRaises(ValueError):
            self.check(promotion=approved, verdict="GO (chờ người)", human=["prod_switch"])

    APPROVED = {"promotion": {"state": "approved", "reasons": ["G.md"]}, "verdict": "GO", "human": []}

    def test_pending_prints_the_wait_message_and_returns_false(self):
        """T-5428 (DE-I10) pending: bản tăng VERSION chưa ký không raise — workflow ghi `approved=false`, không đỏ."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertIs(self.check(), False)
        self.assertIn("v9.9.9 đang chờ chữ ký GO-NO-GO", out.getvalue())
        self.assertEqual(self.versions, ["9.9.9", "9.9.9"])  # VERSION đã strip, đọc ở cả base lẫn main
        self.assertIs(self.check(**self.APPROVED), True)

    def test_pending_needs_go(self):
        """Chờ ký chỉ khi kiểm kỹ thuật GO; `go` False mà promotion còn chờ là NO-GO → raise, không lặng lẽ False."""
        with self.assertRaises(ValueError):
            self.check(go=False)

    def test_subject_must_bind_the_candidate_before_any_decision(self):
        """T-5428 sai subject: head báo cáo, `subject.head` và `subject.content` độc lập — lệch một là raise, kể cả khi
        promotion đang chờ ký (không được trả False rồi để PR ký sau gắn nhầm SHA)."""
        other = "e" * 40
        for bad in (
            {"head": other},
            {"subject": {"head": other, "content": "d" * 64}},
            {"subject": {"head": self.target, "content": ""}},
            {"subject": {"head": self.target, "content": None}},
        ):
            for state, base in (("approved", self.APPROVED), ("pending", {})):
                with self.subTest(bad=bad, state=state):
                    with self.assertRaisesRegex(ValueError, "SHA"):
                        self.check(**(base | bad))

    def test_go_no_go_on_main_must_equal_the_candidate(self):
        """T-5428 đúng VERSION: GO-NO-GO của bản này trên main sửa, thêm hay xoá so với ứng viên → raise."""
        same = {"docs/ops/GO-NO-GO-v9.9.9.md": "GO"}
        self.assertIs(self.check(docs={self.base: same, self.main: dict(same)}, **self.APPROVED), True)
        for main in (
            {"docs/ops/GO-NO-GO-v9.9.9.md": "NO-GO"},
            same | {"GO-NO-GO-v9.9.9.md": "NO-GO"},
            {},
        ):
            with self.subTest(main=main):
                with self.assertRaisesRegex(ValueError, "GO-NO-GO của v9.9.9 đã đổi"):
                    self.check(docs={self.base: same, self.main: main}, **self.APPROVED)

    def test_version_and_config_compared_byte_for_byte(self):
        for name, data in (("VERSION", b"9.9.9"), ("VERSION", b"9.9.10\n"), ("xt.yaml", b"release_signoff: agent \n")):
            with self.subTest(name=name, data=data):
                original = (self.main / name).read_bytes()
                (self.main / name).write_bytes(data)
                with self.assertRaisesRegex(ValueError, f"{name} đã đổi trên main"):
                    self.check(**self.APPROVED)
                (self.main / name).write_bytes(original)

    def test_release_schema_accepts_current_and_previous_only(self):
        self.assertEqual(xt.RELEASE_SCHEMA, 4)
        self.assertEqual(xt.RELEASE_SCHEMAS, (3, 4))
        for schema, schema_error in ((2, True), (3, False), (4, False), (5, True)):
            with self.subTest(schema=schema):
                with self.assertRaises(ValueError) as ctx:
                    xt_flow.release_rows({"schema": schema, "rows": [], "at": "2026-11-23T00:00:00+00:00"})
                self.assertEqual("cần báo cáo đầy đủ từ release-check" in str(ctx.exception), schema_error)


class ReleaseCheckOutputTest(unittest.TestCase):
    def setUp(self):
        self.repo = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve()
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.repo)}))
        git = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
        (self.repo / "docs" / "ops").mkdir(parents=True)
        (self.repo / "docs" / "ops" / "AUDIT-STATUS.md").write_text(audit_status_text(), encoding="utf-8")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "c0"], check=True)

    def test_output_carries_schema_four_states_and_signer(self):
        out = xt.release_check(self.repo, "BLUEPRINT.md", "docs/ops/AUDIT-STATUS.md")
        self.assertEqual(out["schema"], 4)
        self.assertEqual(sorted(out["states"]), ["distributed", "signed", "technical"])
        self.assertEqual(out["states"]["technical"]["state"], "failed")  # chưa có BLUEPRINT.md
        self.assertEqual(out["states"]["signed"]["state"], "not_ready")
        for key in ("go", "verdict", "human", "fails", "promotion"):  # trường cũ giữ nguyên
            self.assertIn(key, out)


# Bản cài giả đủ cho diễn tập: chép mã, guard, nhãn; không đè file của dự án.
INSTALLER = """import pathlib, shutil, sys
src = pathlib.Path(__file__).resolve().parent.parent
target = pathlib.Path(sys.argv[1])
(target / ".xtemplates/scripts").mkdir(parents=True, exist_ok=True)
(target / ".claude/hooks").mkdir(parents=True, exist_ok=True)
shutil.copy(src / "scripts/xt.py", target / ".xtemplates/scripts/xt.py")
shutil.copy(src / ".claude/hooks/guard.py", target / ".claude/hooks/guard.py")
shutil.copy(src / "VERSION", target / ".xtemplates/VERSION")
if not (target / "PROGRESS.md").exists():
    (target / "PROGRESS.md").write_text("tiến độ", encoding="utf-8")
"""
CLI = """import pathlib
print("xt.py", (pathlib.Path(__file__).resolve().parent.parent / "VERSION").read_text().strip())
"""


class RollbackDrillTest(unittest.TestCase):
    """Khoá `rollback` của repo khung: lùi về được thì xanh, mỗi cách không về được đều đỏ đúng bước."""

    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        self.repo = self.base / "khung"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(["git", "-C", str(self.repo), *identity, *args], check=True, capture_output=True, timeout=60)

    def release(self, version: str, installer: str = INSTALLER, cli: str = CLI, tag: bool = True) -> None:
        files = {
            "scripts/install.py": installer,
            "scripts/xt.py": f"# {version}\n{cli}",
            ".claude/hooks/guard.py": f"# guard {version}\n",
            "VERSION": version + "\n",
        }
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", version)
        if tag:
            self.git("tag", "-a", f"v{version}", "-m", version)

    def run_drill(self) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = xt_rollback_drill.main(self.repo)
        return code, out.getvalue() + err.getvalue()

    def test_rolls_back_to_the_previous_release(self):
        self.release("1.0.0")
        self.release("1.1.0")  # đã gắn thẻ ở HEAD: bản liền trước vẫn là 1.0.0
        self.git("tag", "goi-khac")
        code, text = self.run_drill()
        self.assertEqual((code, "lùi về v1.0.0" in text), (0, True), text)

    def test_version_substring_is_not_a_match(self):
        self.release("1.0.0", cli="print('xt.py 11.0.0')\n")
        self.release("1.1.0", tag=False)
        code, text = self.run_drill()
        self.assertEqual(code, 1, text)
        self.assertIn("CLI sau khi lùi báo", text)

    def test_marker_alone_does_not_preserve_progress(self):
        installer = (
            INSTALLER
            + """
progress = target / "PROGRESS.md"
progress.write_bytes(progress.read_bytes().split(b'\\n', 1)[1])
"""
        )
        self.release("1.0.0", installer=installer)
        self.release("1.1.0", tag=False)
        code, text = self.run_drill()
        self.assertEqual(code, 1, text)
        self.assertIn("PROGRESS.md của dự án bị ghi đè", text)

    def test_no_release_to_return_to_is_red(self):
        self.release("1.0.0")
        code, text = self.run_drill()
        self.assertEqual(code, 1)
        self.assertIn("không có thẻ phát hành nào để lùi về", text)

    def test_each_way_of_not_getting_back_is_red(self):
        cases = {
            "cài lại bằng v1.0.0: exit": {"installer": INSTALLER + "if 'old' in str(src): sys.exit('hỏng')\n"},
            "guard.py không về đúng bản cũ": {
                "installer": INSTALLER.replace('shutil.copy(src / ".claude', 'None and shutil.copy(src / ".claude')
            },
            "xt.py không về đúng bản cũ": {
                "installer": INSTALLER.replace('shutil.copy(src / "scripts', 'None and shutil.copy(src / "scripts')
            },
            ".xtemplates/VERSION ghi": {
                "installer": INSTALLER.replace('shutil.copy(src / "VERSION"', 'None and shutil.copy(src / "VERSION"')
            },
            "PROGRESS.md của dự án bị ghi đè": {
                "installer": INSTALLER.replace('if not (target / "PROGRESS.md").exists():', "if True:")
            },
            "chạy CLI bản cũ: exit": {"cli": "raise SystemExit(3)\n"},
            "CLI sau khi lùi báo": {"cli": "print('xt.py 9.9.9')\n"},
        }
        for want, old in cases.items():
            with self.subTest(want=want):
                shutil.rmtree(self.repo)
                self.repo.mkdir()
                self.git("init", "-q", "-b", "main")
                # bản cũ mang lỗi; bản mới lành nên chỉ bước lùi đỏ
                self.release("1.0.0", **old)
                self.release("1.1.0", tag=False)
                code, text = self.run_drill()
                self.assertEqual(code, 1, text)
                self.assertIn(want, text)

    def test_a_step_that_cannot_start_is_red(self):
        for effect in (OSError("không có git"), subprocess.TimeoutExpired("git", 600)):
            with self.subTest(effect=effect), unittest.mock.patch.object(subprocess, "run", side_effect=effect):
                code, text = self.run_drill()
                self.assertEqual(code, 1)
                self.assertIn("không chạy xong", text)

    def test_script_entry_exits_with_the_drill_result(self):
        with unittest.mock.patch.object(subprocess, "run", side_effect=OSError("không có git")):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
                runpy.run_path(str(ROOT / "scripts/xt_rollback_drill.py"), run_name="__main__")
        self.assertEqual(stop.exception.code, 1)

    def test_default_root_is_the_framework_repo(self):
        with unittest.mock.patch.object(xt_rollback_drill, "drill", return_value="v0.0.1") as drill:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(xt_rollback_drill.main(), 0)
        self.assertEqual(drill.call_args.args[0], ROOT)


class RepoRunKeysTest(unittest.TestCase):
    def setUp(self):
        self.keys = xt._xt_keys(ROOT)

    def test_repo_declares_commands_only_for_rows_it_can_check(self):
        for key in ("attack", "rollback"):
            with self.subTest(key=key):
                self.assertFalse(xt.gate_noop(self.keys.get(key, "")))
        self.assertTrue(xt.gate_noop(self.keys.get("acceptance", "")))  # repo khung chưa có bộ nghiệm thu giai đoạn
        self.assertIn("scripts/xt_rollback_drill.py", self.keys["rollback"])
        for name in re.findall(r"tests\.(test_\w+)", self.keys["attack"]):
            self.assertTrue((ROOT / "tests" / f"{name}.py").is_file(), name)
        for name in ("test_guard_fuzz", "test_app_server.HostOriginTest"):
            self.assertIn(name, self.keys["attack"])


class UncheckedRowsHeaderTest(unittest.TestCase):
    def header(self, *results: str) -> str:
        rows = [{"id": f"h{i}", "level": "SHOULD", "result": r, "evidence": "-"} for i, r in enumerate(results)]
        out = {"head": "a" * 40, "verdict": "GO", "go": True, "rows": rows, "human": [], "subject": {}}
        out["promotion"] = {"state": "blocked", "reasons": ["x"]}
        printed = io.StringIO()
        args = argparse.Namespace(
            blueprint="b", status="s", unchecked_must="warn", json=False, framework=xt.DEFAULT_FRAMEWORK
        )
        with unittest.mock.patch.object(xt, "release_check", return_value=out), redirect_stdout(printed):
            xt.cmd_release_check(args)
        return printed.getvalue().splitlines()[0]

    def test_verdict_line_counts_rows_that_were_not_checked(self):
        self.assertEqual(
            self.header("PASS", "N/A", "N/A"), "release-check @ aaaaaaaaaaaa — GO · 2 hàng không kiểm: h1, h2"
        )
        self.assertEqual(self.header("PASS"), "release-check @ aaaaaaaaaaaa — GO · 0 hàng không kiểm")


if __name__ == "__main__":
    unittest.main()
