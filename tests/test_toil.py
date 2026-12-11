"""T-5507 (CE-09, SPEC-deterministic-toil): công cụ tất định thay việc AI lặp — gỡ xung đột mục một dòng hai phía, đóng
dấu lại bảng Nhóm của sổ audit, thân PR từ commit và bằng chứng Gate, đếm việc lặp trong transcript (chỉ số đếm)."""

from __future__ import annotations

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
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_toil as tl

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.test",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.test",
}
CANARY = "NỘI-DUNG-MỒI-9c1e"


def run(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True)
    return r.stdout.strip()


def call(fn: Callable[..., object], *args: object, **kw: object) -> tuple[object, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        result = fn(*args, **kw)
    return result, out.getvalue(), err.getvalue()


class GitCase(unittest.TestCase):
    """Repo git tạm, cấu hình git cô lập (không đọc cấu hình toàn cục của máy)."""

    def setUp(self) -> None:
        self.enterContext(unittest.mock.patch.dict(os.environ, GIT_ENV))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-toil-test-")))
        run(self.root, "init", "-q", "-b", "main")
        run(self.root, "config", "user.name", "t")
        run(self.root, "config", "user.email", "t@example.test")

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, msg: str, **files: str) -> str:
        for rel, text in files.items():
            self.write(rel.replace("__", "/").replace("_DOT_", "."), text)
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", msg)
        return run(self.root, "rev-parse", "HEAD")

    def ns(self, **kw: object) -> argparse.Namespace:
        base: dict[str, object] = {"project": str(self.root), "file": None, "dry_run": False, "ours_first": False}
        base.update(kw)
        return argparse.Namespace(**base)


HEAD_CL = "# Changelog\n\n## [Unreleased]\n\n- cũ một\n- cũ hai\n"


class ResolveTextTest(unittest.TestCase):
    def block(self, ours: str, base: str | None, theirs: str) -> str:
        mid = "" if base is None else f"||||||| base\n{base}"
        return f"đầu\n<<<<<<< ours\n{ours}{mid}=======\n{theirs}>>>>>>> theirs\ncuối\n"

    def test_both_sides_add_single_items_keeps_both_target_first(self) -> None:
        text, why = tl.resolve_text(self.block("- mình ✓\n", "", "- đích 中文\n"))
        self.assertEqual(why, [])
        self.assertEqual(text, "đầu\n- đích 中文\n- mình ✓\ncuối\n")

    def test_ours_first_and_duplicate_line_kept_once(self) -> None:
        text, why = tl.resolve_text(self.block("- a\n- chung\n", "", "- chung\n- b\n"), ours_first=True)
        self.assertEqual((text, why), ("đầu\n- a\n- chung\n- b\ncuối\n", []))

    def test_blank_separators_allowed_and_kept(self) -> None:
        text, why = tl.resolve_text(self.block("- a\n\n", "", "- b\n\n"))
        self.assertEqual((text, why), ("đầu\n- b\n\n- a\n\ncuối\n", []))

    def test_multiple_blocks_all_resolved(self) -> None:
        two = self.block("- a\n", "", "- b\n") + self.block("- c\n", "", "- d\n")
        text, why = tl.resolve_text(two)
        self.assertEqual(why, [])
        self.assertEqual(text, "đầu\n- b\n- a\ncuối\nđầu\n- d\n- c\ncuối\n")

    def test_any_bad_block_leaves_whole_text_untouched(self) -> None:
        two = self.block("- a\n", "", "- b\n") + self.block("- c\n  tiếp\n", "", "- d\n")
        text, why = tl.resolve_text(two)
        self.assertEqual(text, two)
        self.assertEqual(len(why), 1)
        self.assertIn("dòng 10", why[0])

    def test_refusals(self) -> None:
        cases = {
            "thiếu phần gốc": self.block("- a\n", None, "- b\n"),
            "cùng sửa": self.block("- a2\n", "- a\n", "- a3\n"),
            "không phải mục": self.block("đoạn văn\n", "", "- b\n"),
            "một phía rỗng": self.block("", "", "- b\n"),
            "chỉ dòng trống": self.block("\n", "", "- b\n"),
        }
        for name, text in cases.items():
            with self.subTest(name):
                out, why = tl.resolve_text(text)
                self.assertEqual(out, text)
                self.assertTrue(why)

    def test_marker_order_errors(self) -> None:
        for text in ("<<<<<<< a\n- x\n", "<<<<<<< a\n<<<<<<< b\n", "<<<<<<< a\n=======\n||||||| b\n>>>>>>> c\n"):
            with self.subTest(text=text):
                out, why = tl.resolve_text(text)
                self.assertEqual(out, text)
                self.assertTrue(why)

    def test_no_conflict_idempotent_and_setext_heading(self) -> None:
        for text in ("", "Tiêu đề\n=======\n>>>>>>> không phải dấu\n", "- x\n"):
            with self.subTest(text=text):
                self.assertEqual(tl.resolve_text(text), (text, []))
        once, _ = tl.resolve_text(self.block("- a\n", "", "- b\n"))
        self.assertEqual(tl.resolve_text(once), (once, []))

    def test_crlf_and_no_final_newline(self) -> None:
        text = "<<<<<<< o\r\n- a\r\n||||||| b\r\n=======\r\n- b\r\n>>>>>>> t"
        out, why = tl.resolve_text(text, ours_first=True)
        self.assertEqual((out, why), ("- a\r\n- b\r\n", []))
        out, why = tl.resolve_text("<<<<<<< o\n- a||||||| b\n=======\n- b\n>>>>>>> t\n")
        self.assertTrue(why)  # dấu dính nội dung → không thấy phần gốc, không gỡ

    def test_marker_kinds(self) -> None:
        self.assertEqual(tl._marker("<<<<<<<\n"), "<")
        self.assertEqual(tl._marker("======= x\n"), "")
        self.assertEqual(tl._marker("<<<<<<<x\n"), "")
        self.assertEqual(tl._marker(">>>>>>> t\n"), ">")

    def test_protected(self) -> None:
        for rel in ("docs/autopilot/DECISIONS.md", "decisions-2026-11.md", "docs/GO-NO-GO-3.md", ".autopilot/x"):
            self.assertTrue(tl.protected(rel), rel)
        self.assertFalse(tl.protected("CHANGELOG.md"))


class MergeTest(GitCase):
    def diverge(self, ours: str, theirs: str, rel: str = "CHANGELOG.md") -> None:
        self.commit("base", **{rel.replace(".", "_DOT_"): HEAD_CL})
        run(self.root, "checkout", "-q", "-b", "feat")
        self.commit("mình", **{rel.replace(".", "_DOT_"): HEAD_CL.replace("- cũ một", ours + "- cũ một")})
        run(self.root, "checkout", "-q", "main")
        self.commit("đích", **{rel.replace(".", "_DOT_"): HEAD_CL.replace("- cũ một", theirs + "- cũ một")})
        run(self.root, "checkout", "-q", "feat")

    def test_merge_main_resolves_changelog_and_does_not_commit(self) -> None:
        self.diverge("- T-1 mình ✓\n", "- T-2 đích\n")
        head = run(self.root, "rev-parse", "HEAD")
        code, out, _ = call(tl.cmd_merge_main, self.ns(ref="main"))
        self.assertEqual(code, 0, out)
        self.assertEqual(run(self.root, "rev-parse", "HEAD"), head)  # không commit thay người gọi
        self.assertEqual(run(self.root, "rev-parse", "MERGE_HEAD"), run(self.root, "rev-parse", "main"))
        text = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("- T-2 đích\n- T-1 mình ✓\n- cũ một", text)
        self.assertEqual(run(self.root, "diff", "--name-only", "--diff-filter=U"), "")
        code, out, _ = call(tl.cmd_resolve, self.ns())  # chạy lại: không còn gì, luỹ đẳng
        self.assertEqual((code, out.strip()), (0, "✓ không có xung đột"))

    def test_merge_main_leaves_unresolvable_untouched(self) -> None:
        self.diverge("- T-1 mình\n  dòng tiếp\n", "- T-2 đích\n")
        code, out, _ = call(tl.cmd_merge_main, self.ns(ref="main"))
        self.assertEqual(code, 1)
        self.assertIn("CHANGELOG.md", out)
        self.assertIn("<<<<<<<", (self.root / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertEqual(run(self.root, "diff", "--name-only", "--diff-filter=U"), "CHANGELOG.md")

    def test_file_outside_list_and_protected_ledger(self) -> None:
        self.diverge("- a\n", "- b\n", rel="DECISIONS.md")
        code, out, _ = call(tl.cmd_merge_main, self.ns(ref="main", file=["DECISIONS.md"]))
        self.assertEqual(code, 1)
        self.assertIn("sổ có guard", out)
        code, out, _ = call(tl.cmd_resolve, self.ns(dry_run=True))
        self.assertEqual(code, 1)
        self.assertIn("ngoài danh sách", out)

    def test_dry_run_reports_without_writing(self) -> None:
        self.diverge("- a\n", "- b\n")
        subprocess.run(["git", "-C", str(self.root), "merge", "--no-ff", "--no-commit", "main"], capture_output=True)
        before = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        code, out, _ = call(tl.cmd_resolve, self.ns(dry_run=True, ours_first=True))
        self.assertEqual(code, 0)
        self.assertIn("chạy thử", out)
        self.assertEqual((self.root / "CHANGELOG.md").read_text(encoding="utf-8"), before)
        code, out, _ = call(tl.cmd_resolve, self.ns(ours_first=True))
        self.assertEqual(code, 0)
        self.assertIn("- a\n- b\n", (self.root / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_clean_merge_and_up_to_date(self) -> None:
        self.commit("base", a_DOT_txt="a\n")
        run(self.root, "checkout", "-q", "-b", "feat")
        code, out, _ = call(tl.cmd_merge_main, self.ns(ref="main"))
        self.assertEqual(code, 0)
        self.assertIn("đã chứa", out)
        run(self.root, "checkout", "-q", "main")
        self.commit("đích", b_DOT_txt="b\n")
        run(self.root, "checkout", "-q", "feat")
        self.commit("mình", c_DOT_txt="c\n")
        code, out, _ = call(tl.cmd_merge_main, self.ns(ref="main"))
        self.assertEqual(code, 0)
        self.assertIn("sạch", out)

    def test_preflight_refusals(self) -> None:
        sha = self.commit("base", a_DOT_txt="a\n")
        with self.assertRaisesRegex(tl.ToilError, "chỉ gộp vào nhánh làm việc"):
            tl._merge_preflight(self.root, "origin/main")
        run(self.root, "checkout", "-q", sha)
        with self.assertRaisesRegex(tl.ToilError, "tách rời"):
            tl._merge_preflight(self.root, "main")
        run(self.root, "checkout", "-q", "-b", "feat")
        with self.assertRaisesRegex(tl.ToilError, "fetch"):
            tl._merge_preflight(self.root, "origin/main")
        self.write("a.txt", "đổi\n")
        with self.assertRaisesRegex(tl.ToilError, "chưa commit"):
            tl._merge_preflight(self.root, "main")

    def test_preflight_refuses_merge_in_progress_and_merge_error(self) -> None:
        self.diverge("- a\n  x\n", "- b\n")
        call(tl.cmd_merge_main, self.ns(ref="main"))
        with self.assertRaisesRegex(tl.ToilError, "gộp dở"):
            tl._merge_preflight(self.root, "main")
        subprocess.run(["git", "-C", str(self.root), "merge", "--abort"], check=True)
        real = tl.git

        def fake(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
            if args[0] == "merge":
                return subprocess.CompletedProcess(args, 1, "", "lỗi giả")
            return real(root, *args)

        with unittest.mock.patch.object(tl, "git", fake), self.assertRaisesRegex(tl.ToilError, "lỗi giả"):
            tl.cmd_merge_main(self.ns(ref="main"))

    def test_resolve_path_edge_cases(self) -> None:
        self.assertIn("ba phía", tl.resolve_path(self.root, "x.md", {2, 3}, False)[0])
        self.diverge("- a\n", "- b\n")
        subprocess.run(["git", "-C", str(self.root), "merge", "--no-ff", "--no-commit", "main"], capture_output=True)
        with self.assertRaises(ValueError):
            tl._stage_text(self.root, 1, "không-có.md")
        real = tl.git_bytes

        def broken(root: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
            if args[0] == "merge-file":
                return subprocess.CompletedProcess(args, 255, b"", b"")
            return real(root, *args)

        with unittest.mock.patch.object(tl, "git_bytes", broken):
            self.assertIn("diff3", tl.resolve_path(self.root, "CHANGELOG.md", {1, 2, 3}, False)[0])
        add_fails = unittest.mock.patch.object(tl, "git", lambda root, *a: subprocess.CompletedProcess(a, 1, "", ""))
        with add_fails:
            self.assertIn("git add", tl.resolve_path(self.root, "CHANGELOG.md", {1, 2, 3}, False)[0])

    def test_non_utf8_stage_refused(self) -> None:
        self.commit("base", d_DOT_md="- x\n")
        run(self.root, "checkout", "-q", "-b", "feat")
        (self.root / "d.md").write_bytes(b"- \xff\n- x\n")
        self.commit("mình")
        run(self.root, "checkout", "-q", "main")
        (self.root / "d.md").write_bytes(b"- y\n- x\n")
        self.commit("đích")
        run(self.root, "checkout", "-q", "feat")
        code, out, _ = call(tl.cmd_merge_main, self.ns(ref="main", file=["d.md"]))
        self.assertEqual(code, 1)
        self.assertIn("diff3", out)

    def test_not_a_repo(self) -> None:
        with tempfile.TemporaryDirectory() as d, self.assertRaisesRegex(tl.ToilError, "không nằm trong repo"):
            tl.repo_root(Path(d))


def status_text(rows: list[tuple[str, str]], extra_note: str = "ghi chú cũ") -> str:
    """Sổ tối thiểu đúng mẫu: 13 nhóm (SHA, trạng thái theo `rows`), bảng Phát hiện rỗng."""
    lines = ["# AUDIT-STATUS", "", "## Nhóm", "", "| # | Mã | Nhóm | Trạng thái | SHA | Ngày | Ghi chú |"]
    lines.append("|---|---|---|---|---|---|---|")
    for (no, code, name), (state, sha) in zip(xt.AUDIT_GROUPS, rows):
        lines.append(f"| {no} | {code} | {name} | {state} | {sha} | 2026-12-01 | {extra_note} `a|b` |")
    lines += ["", "## Phát hiện", "", "| ID | Mức | Trạng thái | Tóm tắt | Bằng chứng | Gate | Ghi chú |"]
    lines += ["|---|---|---|---|---|---|---|", ""]
    return "\n".join(lines)


class RestampTest(GitCase):
    def setUp(self) -> None:
        super().setUp()
        self.old = self.commit("base", a_DOT_txt="a\n")
        self.write("docs/ops/AUDIT-STATUS.md", status_text([("rút gọn", self.old)] * 13))
        self.new = self.commit("sổ")
        self.path = self.root / "docs/ops/AUDIT-STATUS.md"

    def args(self, **kw: object) -> argparse.Namespace:
        base: dict[str, object] = {"sha": "HEAD", "note": "chỉ đổi sổ", "date": "2026-12-11", "group": None}
        base.update({"status": "docs/ops/AUDIT-STATUS.md", "dry_run": False, **kw})
        return self.ns(**base)

    def test_restamp_rows_then_idempotent_and_strict_green(self) -> None:
        code, out, err = call(tl.cmd_audit_restamp, self.args())
        self.assertEqual(code, 0, err)
        self.assertIn("xanh", out)
        rows = tl.group_rows(self.path.read_text(encoding="utf-8").split("\n"))
        mark = f"(mốc `{self.new[:8]}`: `{self.old[:8]}..{self.new[:8]}` chỉ đổi sổ) ghi chú cũ `a|b`"
        self.assertEqual({(r.cells[4], r.cells[5], r.cells[6]) for r in rows}, {(self.new, "2026-12-11", mark)})
        once = self.path.read_text(encoding="utf-8")
        code, out, _ = call(tl.cmd_audit_restamp, self.args())
        self.assertEqual((code, self.path.read_text(encoding="utf-8")), (0, once))
        self.assertIn("không đổi", out)
        self.assertEqual(xt.audit_check(self.path, strict=True)[0], [])

    def test_only_selected_groups_and_skips_unscanned(self) -> None:
        rows = [("rút gọn", self.old)] * 12 + [("chưa quét", "-")]
        self.path.write_text(status_text(rows), encoding="utf-8")
        code, out, _ = call(tl.cmd_audit_restamp, self.args(group=["arch", "har"], date=None))
        self.assertEqual(code, 0)
        self.assertIn("bỏ qua HAR", out)
        self.assertIn("đỏ từ trước", out)
        rows_after = tl.group_rows(self.path.read_text(encoding="utf-8").split("\n"))
        self.assertEqual([r.cells[1] for r in rows_after if r.cells[4] == self.new], ["ARCH"])

    def test_dry_run_does_not_write(self) -> None:
        before = self.path.read_text(encoding="utf-8")
        code, out, _ = call(tl.cmd_audit_restamp, self.args(dry_run=True))
        self.assertEqual((code, self.path.read_text(encoding="utf-8")), (0, before))
        self.assertIn("chạy thử", out)

    def test_new_strict_error_reverts_file(self) -> None:
        run(self.root, "checkout", "-q", "-b", "side", self.new)
        side = self.commit("nhánh bên", s_DOT_txt="s\n")
        run(self.root, "checkout", "-q", "main")
        self.commit("tiếp", b_DOT_txt="b\n")
        before = self.path.read_text(encoding="utf-8")
        code, _, err = call(tl.cmd_audit_restamp, self.args(sha=side))
        self.assertEqual(code, 1)
        self.assertIn("trả lại tệp cũ", err)
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_argument_and_ledger_refusals(self) -> None:
        bad = {
            "note": self.args(note="a | b"),
            "date": self.args(date="11/12/2026"),
            "sha": self.args(sha="không-có"),
            "group": self.args(group=["XYZ"]),
        }
        for name, args in bad.items():
            with self.subTest(name), self.assertRaises(tl.ToilError):
                tl.cmd_audit_restamp(args)
        self.path.write_text(status_text([("rút gọn", "abc")] * 13), encoding="utf-8")
        with self.assertRaisesRegex(tl.ToilError, "40 ký tự"):
            tl.cmd_audit_restamp(self.args())
        later = self.commit("sau", c_DOT_txt="c\n")
        self.path.write_text(status_text([("rút gọn", later)] * 13), encoding="utf-8")
        with self.assertRaisesRegex(tl.ToilError, "đóng dấu lùi"):
            tl.cmd_audit_restamp(self.args(sha=self.old))

    def test_group_rows_shape_errors(self) -> None:
        with self.assertRaisesRegex(ValueError, "thiếu mục"):
            tl.group_rows(["# x"])
        with self.assertRaisesRegex(ValueError, "khác mẫu"):
            tl.group_rows(["## Nhóm", "", "| # | Mã |"])
        with self.assertRaisesRegex(ValueError, "khác mẫu"):
            tl.group_rows(["## Nhóm", "không có bảng"])
        header = ["## Nhóm", "| # | Mã | Nhóm | Trạng thái | SHA | Ngày | Ghi chú |", "|---|"]
        with self.assertRaisesRegex(ValueError, "bảy cột"):
            tl.group_rows([*header, "| 1 | ARCH |"])
        with self.assertRaisesRegex(ValueError, "bảy cột"):
            tl.group_rows([*header, "| 1 | ARCH | a | b | c | d | e"])
        with self.assertRaisesRegex(tl.ToilError, "thiếu mục"):
            tl.plan_restamp("", self.root, self.new, "2026-12-11", "n", ())
        self.assertEqual(tl.group_rows([*header]), [])


class PrBodyTest(GitCase):
    def test_body_from_commits_and_evidence(self) -> None:
        self.commit("base", a_DOT_txt="a\n")
        run(self.root, "checkout", "-q", "-b", "feat")
        self.commit("feat(toil): lệnh mới (T-0001)", b_DOT_txt="b\n")
        run(self.root, "commit", "-q", "--allow-empty", "-m", "docs: ghi chú\n\nthân dòng một\n\nthân dòng ba (T-0002)")
        head = run(self.root, "rev-parse", "HEAD")
        ev = self.root / "ev"
        ev.mkdir()
        (ev / "T-0001.json").write_text(json.dumps({"cmd": "true", "exit_code": 0, "head": head}), encoding="utf-8")
        (ev / "T-0002.json").write_text(json.dumps({"cmd": "make", "exit_code": 1, "head": "0" * 40}), encoding="utf-8")
        code, out, _ = call(tl.cmd_pr_body, self.ns(base="main", evidence="ev"))
        self.assertEqual(code, 0)
        self.assertIn("- feat(toil): lệnh mới (T-0001)", out)
        self.assertIn("  thân dòng một\n\n  thân dòng ba", out)
        self.assertIn("- [x] `feat`", out)
        self.assertIn("- [ ] `fix`", out)
        self.assertIn("- [x] `refactor`", out)
        self.assertIn("- T-0001: `true` → exit 0 ở HEAD", out)
        self.assertIn("- T-0002: `make` → exit 1 ở `00000000` (khác HEAD", out)
        code2, out2, _ = call(tl.cmd_pr_body, self.ns(base="main", evidence="ev"))
        self.assertEqual((code2, out2), (code, out))  # tất định

    def test_no_task_no_commits_and_bad_base(self) -> None:
        self.commit("base", a_DOT_txt="a\n")
        with self.assertRaisesRegex(tl.ToilError, "không có commit"):
            tl.cmd_pr_body(self.ns(base="HEAD", evidence="ev"))
        with self.assertRaisesRegex(tl.ToilError, "không đọc được"):
            tl.cmd_pr_body(self.ns(base="không-có", evidence="ev"))
        self.commit("chore: dọn", b_DOT_txt="b\n")
        code, out, _ = call(tl.cmd_pr_body, self.ns(base="HEAD~1", evidence="ev"))
        self.assertIn("không có mã task", out)
        self.assertIn("- [ ] `feat`", out)
        self.assertIn("chưa có bằng chứng", tl.evidence_lines(self.root, self.root / "ev", ["T-9"])[0])
        self.assertIn("- [x] `fix`", tl.render_body([("fix: x", ""), ("không theo luật", "")], []))


def tool_use(tid: str, name: str, inp: object) -> dict[str, object]:
    return {"type": "tool_use", "id": tid, "name": name, "input": inp}


def line(kind: str, mid: str, content: object, out_tokens: object = 10) -> str:
    msg: dict[str, object] = {"id": mid, "content": content}
    if kind == "assistant":
        msg["usage"] = {"output_tokens": out_tokens}
    return json.dumps({"type": kind, "message": msg}, ensure_ascii=False)


class MeasureTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-toil-tr-")))
        rows = [
            line(
                "assistant",
                "m1",
                [{"type": "text", "text": CANARY}, tool_use("u1", "Bash", {"command": "git merge origin/main"})],
                30,
            ),
            line("assistant", "m1", [tool_use("u2", "Bash", {"command": f"echo {CANARY}"})], 40),
            line("assistant", "m1", [tool_use("u1", "Bash", {"command": "git merge origin/main"})]),
            line("user", "r1", [{"type": "tool_result", "tool_use_id": "u1", "content": "xung đột " + CANARY}]),
            line("user", "r2", [{"type": "tool_result", "tool_use_id": "u2", "content": "bỏ"}, {"type": "text"}]),
            line(
                "assistant",
                "m2",
                [tool_use("u3", "Edit", {"file_path": "/x/AUDIT-STATUS.md", "new_string": "(mốc `ab`"})],
                True,
            ),
            line(
                "assistant",
                "m3",
                [tool_use("u4", "Write", {"file_path": "/x/s.py", "content": "AUDIT-STATUS (mốc `x"})],
            ),
            line("assistant", "m4", [tool_use("u5", "MultiEdit", {"edits": [{"new_string": "<<<<<<< HEAD"}, "x"]})]),
            line(
                "assistant", "m5", [tool_use("u6", "Bash", {"command": "gh pr checks 1"}), tool_use("u7", "Read", {})]
            ),
            line("assistant", "m6", "chuỗi tool_use, không phải danh sách"),
            line("user", "r3", "chuỗi tool_result, không phải danh sách"),
            json.dumps(["tool_use"]),
            json.dumps({"type": "user", "message": "tool_result"}),
            '{hỏng "tool_use"',
            json.dumps({"type": "summary", "x": 1}),
        ]
        (self.dir / "s1.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")

    def test_counts_by_candidate_without_content(self) -> None:
        code, out, _ = call(tl.cmd_measure, argparse.Namespace(project=".", transcripts=str(self.dir), json=True))
        self.assertEqual(code, 0)
        self.assertNotIn(CANARY, out)
        doc = json.loads(out)
        c = doc["candidates"]
        self.assertEqual(doc["tool_calls"], 7)
        self.assertEqual(c["merge_main"]["calls"], 2)
        self.assertEqual(c["merge_main"]["out_tokens"], 30)  # m1: 40 token chia hai lần gọi → 20; m4: 10
        self.assertEqual(c["merge_main"]["result_chars"], len("xung đột " + CANARY))
        self.assertEqual(c["audit_restamp"]["calls"], 2)
        self.assertEqual(c["ci_wait"]["out_tokens"], 5)
        self.assertEqual(c["pr_body"], {"calls": 0, "out_tokens": 0, "result_chars": 0, "runs": 0})
        code2, out2, _ = call(tl.cmd_measure, argparse.Namespace(project=".", transcripts=str(self.dir), json=True))
        self.assertEqual(out2, out)  # luỹ đẳng: đọc lại cho cùng số

    def test_classify_edges(self) -> None:
        self.assertEqual(tl.classify("Bash", "chuỗi"), "")
        self.assertEqual(tl.classify("Bash", {"command": 1}), "")
        self.assertEqual(tl.classify("Edit", {"file_path": "/a/AUDIT-STATUS.md", "new_string": "khác"}), "")
        sha_row = f"| 1 | ARCH | x | rút gọn | {'a' * 40} |"
        self.assertEqual(
            tl.classify("Edit", {"file_path": "/a/AUDIT-STATUS.md", "new_string": sha_row}), "audit_restamp"
        )
        self.assertEqual(tl.classify("Bash", {"command": "sleep 60"}), "ci_wait")
        self.assertEqual(tl.classify("Bash", {"command": "grep -c x docs/a.md"}), "ledger_count")
        self.assertEqual(tl.classify("Bash", {"command": "gh pr create --draft"}), "pr_body")

    def test_missing_dir_oversized_and_default_path(self) -> None:
        with self.assertRaisesRegex(tl.ToilError, "transcript"):
            tl.cmd_measure(argparse.Namespace(project=".", transcripts=str(self.dir / "không"), json=False))
        with unittest.mock.patch.object(tl.xt_cost_ingest, "default_transcripts", return_value=self.dir):
            code, out, _ = call(tl.cmd_measure, argparse.Namespace(project=".", transcripts=None, json=False))
        self.assertEqual(code, 0)
        self.assertIn('"files": 1', out)
        with unittest.mock.patch.object(tl.xt_cost_ingest, "iter_lines", return_value=iter([None])):
            self.assertEqual(tl.scan(self.dir, tl.Tally()), 1)


class CliTest(unittest.TestCase):
    def test_main_maps_toil_error_to_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            code, _, err = call(tl.main, ["--project", d, "resolve"])
        self.assertEqual(code, 2)
        self.assertIn("không nằm trong repo", err)

    def test_script_entrypoint(self) -> None:
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt_toil.py"), "--project", str(ROOT), "resolve", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
