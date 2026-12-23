"""T-3852 (F-132, SPEC-factory-parallel §2.1, §2.2): file nhiều PR cùng chạm.

Worktree song song ĐÃ ĐĂNG KÝ không sửa PLAN, PROGRESS, sổ quyết định/audit, sổ do lệnh ghi (S-407) và không chạy lệnh
ghi sổ (S-412, exit 2); "xong" trong worktree là bằng chứng xanh, không phải dấu tick (S-403); tick ở nhánh chính sau
merge bằng Gate (S-420). `files:` của tập được giao đọc từ PLAN ở commit `base` — worktree không tự nới được
(AUD-HAR-685). CHANGELOG: mảnh `changelog.d/` được `changelog-check` kiểm, `changelog compile` gộp vào `[Unreleased]`
rồi xoá mảnh (S-408). Khớp phạm vi: tên có `[]` so chữ trước glob, `**` khớp 0…n đoạn, `base` phải là SHA commit
(AUD-HAR-687).
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_parallel_scope as ps

xt, PAR, PLAN_REL, write, git = ps.xt, ps.PAR, ps.PLAN_REL, ps.write, ps.git
ROOT = ps.ROOT


def run_main(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        code = xt.main(list(argv))
    return code, out.getvalue()


class LedgerTest(ps.Repo):
    """S-407 và AUD-HAR-685: worktree song song chạm PLAN hay sổ sách → đỏ, nêu file và §2.2."""

    def test_s407_progress_and_ledgers_are_red(self) -> None:
        """S-407: sửa PROGRESS.md, sổ quyết định, sổ audit, sổ lệnh ghi, CHANGELOG.md → đỏ, lý do nêu file và §2.2."""
        for rel in (
            "PROGRESS.md",
            "docs/autopilot/DECISIONS.md",
            "docs/ops/AUDIT-STATUS.md",
            "docs/autopilot/DECISIONS-2026-11.md",
            "docs/ops/DEPLOYS.json",
            "BLUEPRINT.md",
            "CHANGELOG.md",
        ):
            with self.subTest(rel=rel):
                wt = self.worktree("lat-" + rel.replace("/", "-").replace(".", "-").lower(), ["T-001"])
                write(wt / rel, "ghi tay\n")
                code, out, ev = self.record(wt)
                self.assertNotEqual(code, 0)
                self.assertNotEqual(ev["exit_code"], 0)
                self.assertIn(rel, out)
                self.assertIn("§2.2", ev["output_tail"])

    def test_s407_plan_tick_is_red(self) -> None:
        """S-407: tick một dòng task ở PLAN trong worktree song song → đỏ dù mọi file khác trong phạm vi."""
        wt = self.worktree("lat-a", ["T-001"])
        plan = wt / PLAN_REL
        plan.write_text(plan.read_text(encoding="utf-8").replace("- [ ] `T-001`", "- [x] `T-001`"), encoding="utf-8")
        write(wt / "src" / "a" / "y", "ok\n")
        code, out, _ev = self.record(wt)
        self.assertNotEqual(code, 0)
        self.assertIn(PLAN_REL, out)
        self.assertIn("§2.2", out)

    def test_aud_har_685_plan_edit_does_not_widen_scope(self) -> None:
        """AUD-HAR-685 (test tái hiện của reviewer): sửa dòng task thành `(files: .)` rồi ghi ngoài phạm vi → vẫn đỏ;
        `files:` đọc từ PLAN ở `base`, không từ PLAN của worktree."""
        wt = self.worktree("lat-a", ["T-001"])
        plan = wt / PLAN_REL
        plan.write_text(plan.read_text(encoding="utf-8").replace("(files: src/a/)", "(files: .)"), encoding="utf-8")
        write(wt / "src" / "b" / "x.ts", "lọt\n")
        code, out, ev = self.record(wt)
        self.assertNotEqual(code, 0)
        self.assertIn("src/b/x.ts", ev["scope_outside"])
        self.assertIn("ngoài phạm vi", out)
        git(wt, "commit", "-qam", "tự nới")  # commit sửa PLAN trong worktree cũng không đổi nguồn đọc
        code, _out, ev = self.record(wt)
        self.assertNotEqual(code, 0)
        self.assertIn("src/b/x.ts", ev["scope_outside"])

    def test_ledger_red_even_inside_declared_scope(self) -> None:
        """Task khai `files: .` ở `base`: sổ sách vẫn đỏ (sổ không thuộc phạm vi nào); file mã thì xanh."""
        self.set_base_plan("- [ ] `T-001` cả repo (files: .) — Gate: `true`\n")
        wt = self.worktree("lat-a", ["T-001"])
        write(wt / "src" / "b" / "y", "ok\n")
        self.assertEqual(self.record(wt)[0], 0)
        write(wt / "docs" / "autopilot" / "DECISIONS.md", "D-1\n")
        code, out, ev = self.record(wt)
        self.assertNotEqual(code, 0)
        self.assertEqual(ev["scope_outside"], [])
        self.assertIn("docs/autopilot/DECISIONS.md", out)

    def test_plan_missing_at_base_is_red(self) -> None:
        """PLAN không có ở commit `base` (đường PLAN của vòng đổi sau khi giao) → không biết phạm vi → đỏ."""
        wt = self.worktree("lat-a", ["T-001"])
        st = xt.read_state(self.main) or {}
        xt.write_state({**st, "plan": "docs/autopilot/PLAN-moi.md"}, self.main)
        code, out, _ev = self.record(wt)
        self.assertNotEqual(code, 0)
        self.assertIn("không đọc được PLAN-moi.md ở điểm rẽ nhánh", out)

    def test_sequential_tree_may_write_ledgers(self) -> None:
        """Cây tuần tự (cây chính, worktree không đăng ký): sổ sách là việc của chính phiên đó — không đỏ, PLAN được tick."""
        write(self.main / "PROGRESS.md", "bàn giao\n")
        write(self.main / "src" / "a" / "y", "ok\n")
        code, _out, ev = self.record(self.main)
        self.assertEqual((code, ev["scope_outside"]), (0, ["PROGRESS.md"]))
        self.assertIn("- [x] `T-001`", (self.main / PLAN_REL).read_text(encoding="utf-8"))
        wt = self.worktree("agent-x")
        write(wt / "PROGRESS.md", "bàn giao\n")
        self.assertEqual(self.record(wt)[0], 0)

    def test_two_worktrees_one_touches_ledger_concurrently(self) -> None:
        """Ca đồng thời: hai worktree đăng ký `loop record` cùng lúc; bên chạm PROGRESS.md đỏ, bên kia xanh."""
        wa, wb = self.worktree("lat-a", ["T-001"]), self.worktree("lat-c", ["T-003"])
        write(wa / "src" / "a" / "y", "ok\n")
        write(wb / "src" / "c" / "y", "ok\n")
        write(wb / "PROGRESS.md", "ghi tay\n")
        xt_py = str(ROOT / "scripts" / "xt.py")
        procs = [
            subprocess.Popen(
                [sys.executable, xt_py, "loop", "record", "--task", task, "--", "sleep 0.3"],
                cwd=root,
                env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.main)},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            for root, task in ((wa, "T-001"), (wb, "T-003"))
        ]
        codes = [p.wait(timeout=60) for p in procs]
        self.assertEqual(codes[0], 0)
        self.assertNotEqual(codes[1], 0)

    def set_base_plan(self, text: str) -> None:
        write(self.main / PLAN_REL, text)
        git(self.main, "commit", "-qam", "plan")
        self.base_sha = git(self.main, "rev-parse", "HEAD")


class BaseShaTest(ps.Repo):
    """AUD-HAR-687: `base` của mục đăng ký phải là SHA commit — không chèn được tuỳ chọn git."""

    def test_option_like_base_is_red_and_not_run(self) -> None:
        """`base` dạng tuỳ chọn git (`--output=…`) → đỏ, git không nhận nó làm tuỳ chọn (file không được tạo)."""
        target = self.tmp / "pwned"
        wt = self.worktree("lat-a", ["T-001"], base=f"--output={target}")
        code, out, _ev = self.record(wt)
        self.assertNotEqual(code, 0)
        self.assertIn("không phải SHA commit", out)
        self.assertFalse(target.exists())

    def test_diff_failure_is_red(self) -> None:
        """`base` là commit thật nhưng `git diff` lỗi (đĩa, khoá) → đỏ, không lặng lẽ cho xanh."""
        wt = self.worktree("lat-a", ["T-001"])
        real = xt._git

        def flaky(cwd: Path, *args: str, **kw: object) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(args, 128, "", "lỗi") if args[0] == "diff" else real(cwd, *args, **kw)

        with unittest.mock.patch.object(xt, "_git", side_effect=flaky):
            found = PAR.record_scope(xt, wt, xt.read_state(wt) or {}, "T-001")
        assert found is not None
        self.assertIn("không đọc được diff", found["red"])

    def test_tree_sha_is_not_a_commit(self) -> None:
        """SHA đúng dạng nhưng là tree/blob, hay ref tên → đỏ."""
        for base in (git(self.main, "rev-parse", "HEAD^{tree}"), "HEAD", "main"):
            with self.subTest(base=base):
                wt = self.worktree("lat-" + base.lower()[:6].replace("^", ""), ["T-001"], base=base)
                code, out, _ev = self.record(wt)
                self.assertNotEqual(code, 0)
                self.assertIn("không phải SHA commit", out)


class DoneByEvidenceTest(ps.Repo):
    """S-403: trong worktree, task được giao có bằng chứng xanh coi như đã đóng; PLAN không bị tick."""

    plan = """\
    ### Lát
    - [ ] `T-001` a (files: src/a/) — Gate: `true`
    - [ ] `T-002` b (sau: T-001; files: src/b/) — Gate: `true`
    """

    def code(self, root: Path, task: str = "T-002", cmd: str = "true") -> int:
        """Mã thoát của `loop record` khi có thể không ghi bằng chứng (phụ thuộc `sau:` còn mở → exit 2)."""
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return xt.loop_record(task, [cmd], root)

    def status(self, root: Path) -> dict:
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(root)}):
            code, out = run_main("loop", "status", "--json")
        self.assertEqual(code, 0)
        return json.loads(out)

    def test_s403_slice_without_tick(self) -> None:
        """S-403: T-A xanh, PLAN chưa tick → T-B (sau: T-A) ghi được với diff gồm file của cả hai; status sang bước kế."""
        wt = self.worktree("lat-ab", ["T-001", "T-002"])
        write(wt / "src" / "a" / "y", "a\n")
        code, out, ev = self.record(wt)
        self.assertEqual(code, 0, out)
        self.assertNotIn("đã tick", out)
        self.assertIn("- [ ] `T-001`", (wt / PLAN_REL).read_text(encoding="utf-8"))
        self.assertEqual(self.status(wt)["task"], "T-002")
        write(wt / "src" / "b" / "y", "b\n")
        code, out, ev = self.record(wt, "T-002")
        self.assertEqual((code, ev["scope_outside"]), (0, []), out)
        self.assertNotIn(self.status(wt).get("task"), ("T-001", "T-002"))
        self.assertEqual(git(wt, "status", "--porcelain", "--", PLAN_REL), "")

    def test_red_or_foreign_evidence_does_not_close(self) -> None:
        """Bằng chứng đỏ, của cây khác (thiếu `worktree`), lệnh khác Gate hay task ngoài `assigned` → chưa đóng."""
        wt = self.worktree("lat-ab", ["T-001", "T-002"])
        self.record(wt, cmd="exit 1")
        self.assertEqual(self.code(wt), 2)
        ev_path = wt / ".autopilot" / "evidence" / "T-001.json"
        self.record(wt)
        ev = json.loads(ev_path.read_text(encoding="utf-8"))
        for broken in (
            {**ev, "worktree": "/khác"},
            {**ev, "cmd": "echo khác"},
            {k: v for k, v in ev.items() if k != "cmd"},
        ):
            with self.subTest(broken=broken.get("worktree"), cmd=broken.get("cmd")):
                ev_path.write_text(json.dumps(broken), encoding="utf-8")
                self.assertEqual(self.code(wt), 2)
        only_b = self.worktree("lat-b", ["T-002"])  # bằng chứng xanh của T-001 trong cây không được giao T-001
        key = str(Path(git(only_b, "rev-parse", "--absolute-git-dir")).resolve())
        (only_b / ".autopilot" / "evidence").mkdir(parents=True, exist_ok=True)
        (only_b / ".autopilot" / "evidence" / "T-001.json").write_text(json.dumps({**ev, "worktree": key}), "utf-8")
        self.assertEqual(self.code(only_b), 2)

    def test_task_list_unchanged_outside_registered_worktree(self) -> None:
        """Cây chính và PLAN rỗng: danh sách task giữ nguyên (không gọi git thừa)."""
        st = xt.read_state(self.main) or {}
        self.assertEqual([t["state"] for t in xt._plan_tasks(self.main, st)], [" ", " "])
        self.assertEqual(PAR.overlay(xt, self.main, []), [])
        wt = self.worktree("agent-x")
        self.assertEqual([t["state"] for t in xt._plan_tasks(wt, st)], [" ", " "])
        with unittest.mock.patch.object(xt, "_git", side_effect=FileNotFoundError("git")):
            self.assertEqual([t["state"] for t in xt._plan_tasks(wt, st)], [" ", " "])

    def test_s420_tick_after_merge_on_main(self) -> None:
        """S-420: sau merge, phiên điều phối `loop record` ở nhánh chính → tick khi Gate xanh; Gate đỏ → không tick."""
        wt = self.worktree("lat-ab", ["T-001", "T-002"])
        write(wt / "src" / "a" / "y", "a\n")
        self.assertEqual(self.record(wt)[0], 0)
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "lát")
        git(self.main, "merge", "-q", "--ff-only", "lat-ab")
        code, _out, _ev = self.record(self.main, cmd="exit 1")
        self.assertEqual(code, 1)
        self.assertIn("- [ ] `T-001`", (self.main / PLAN_REL).read_text(encoding="utf-8"))
        code, out, _ev = self.record(self.main)
        self.assertEqual(code, 0)
        self.assertIn("- [x] `T-001`", (self.main / PLAN_REL).read_text(encoding="utf-8"))


class LedgerCommandTest(ps.Repo):
    """S-412 (phần lệnh ghi sổ): trong worktree song song lệnh ghi sổ exit 2; ở cây khác không bị chặn bởi luật này."""

    COMMANDS = (
        ("stage", "submit", "--evidence", "x"),
        ("stage", "init"),
        ("acceptance", "lock", "--spec", "s.md", "--author", "a"),
        ("deploy", "run", "--env", "dev"),
        ("deploy", "rollback", "--env", "dev"),
        (
            "loop",
            "decide",
            "--question",
            "q",
            "--option",
            "a",
            "--option",
            "b",
            "--choice",
            "1",
            "--why",
            "w",
            "--revert",
            "r",
        ),
        ("changelog", "compile"),
    )

    def test_s412_ledger_commands_exit_2_in_registered_worktree(self) -> None:
        wt = self.worktree("lat-a", ["T-001"])
        before = git(wt, "status", "--porcelain")
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(wt)}):
            for argv in self.COMMANDS:
                with self.subTest(argv=argv):
                    code, out = run_main(*argv)
                    self.assertEqual(code, 2, out)
                    self.assertIn("S-412", out)
            code, out = run_main("stage", "status")  # chỉ đọc → không bị luật này chặn
            self.assertNotIn("S-412", out)
        self.assertEqual(git(wt, "status", "--porcelain"), before)

    def test_allowed_outside_registered_worktree(self) -> None:
        """Ca được phép: cùng lệnh ở cây chính và worktree không đăng ký → luật S-412 không chặn."""
        parser = xt.build_parser()
        wt = self.worktree("agent-x")
        for root in (self.main, wt):
            with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(root)}):
                for argv in self.COMMANDS:
                    with self.subTest(root=root.name, argv=argv):
                        self.assertEqual(PAR.refused(xt, parser.parse_args(list(argv))), 0)
        self.assertEqual(PAR.refused(xt, argparse.Namespace(cmd="validate")), 0)
        plain = self.tmp / "plain"
        plain.mkdir()
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(plain)}):
            self.assertEqual(PAR.refused(xt, parser.parse_args(["changelog", "compile"])), 0)


FRAG_OK = "### Added\n- mục mới (T-A)\n\n### Fixed\n- sửa (T-A)\n"
CHANGELOG = """\
# Changelog

## [Unreleased]

### Added
- có sẵn

## [1.0.0] - 2026-01-01

### Added
- đầu tiên
"""


class FragmentTest(unittest.TestCase):
    """S-408: mảnh `changelog.d/` — `changelog-check` kiểm, `changelog compile` gộp và xoá."""

    def setUp(self) -> None:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name).resolve()
        self.log = self.dir / "CHANGELOG.md"
        self.log.write_text(CHANGELOG, encoding="utf-8")
        (self.dir / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        self.frags = self.dir / "changelog.d"

    def frag(self, name: str, text: str) -> Path:
        path = self.frags / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def check(self) -> tuple[int, str]:
        return run_main("changelog-check", str(self.log))

    def compile(self) -> tuple[int, str]:
        return run_main("changelog", "compile", str(self.log))

    def test_s408_fragment_accepted_without_changelog_edit(self) -> None:
        """S-408: PR có `changelog.d/T-A.md`, không sửa CHANGELOG.md → `changelog-check` exit 0; không có mảnh → như cũ."""
        self.assertEqual(self.check()[0], 0)
        self.frag("T-A.md", FRAG_OK)
        self.frag("feat/nhanh-b.md", "### Changed\n- đổi\n")
        self.frag(".gitkeep", "")
        self.frag("README.md", "giải thích thư mục, không phải mảnh\n")
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("2 mảnh", out)

    def test_invalid_fragments_are_red(self) -> None:
        """Mảnh sai dạng → đỏ: nhóm lạ, tiêu đề `##`, dòng trước nhóm, nhóm trùng, nhóm rỗng, mảnh rỗng, không UTF-8."""
        cases = {
            "nhom-la.md": "### Misc\n- x\n",
            "tieu-de.md": "### Added\n- x\n## [2.0.0]\n",
            "truoc-nhom.md": "- x\n### Added\n- y\n",
            "trung.md": "### Added\n- x\n### Added extra\n- y\n",
            "rong-nhom.md": "### Added\n\n### Fixed\n- y\n",
            "rong.md": "\n",
            "khoi-ma-mo.md": "### Added\n- x\n  ```sh\n# chưa đóng\n",
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                path = self.frag(name, text)
                code, out = self.check()
                self.assertEqual(code, 1, out)
                self.assertIn(f"changelog.d/{name}", out)
                path.unlink()
        (self.frags / "hong.md").write_bytes(b"\xff\xfe")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("changelog.d/hong.md", out)

    def test_fenced_hash_lines_are_content(self) -> None:
        """Dòng `#` trong khối mã và dòng `#123` không phải tiêu đề → mảnh hợp lệ, gộp nguyên văn."""
        body = "### Added\n- ví dụ:\n  ```sh\n# chú thích\n  ```\n- #123 đã đóng\n"
        self.frag("T-A.md", body)
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(self.compile()[0], 0)
        self.assertIn("# chú thích\n  ```\n- #123 đã đóng", self.log.read_text(encoding="utf-8"))

    def test_duplicate_fragment_names_are_red(self) -> None:
        """Hai mảnh trùng tên (khác hoa/thường hay dạng Unicode) → `changelog-check` đỏ; symlink làm mảnh → đỏ."""
        self.frag("T-A.md", FRAG_OK)
        self.frag("t-a.md", FRAG_OK)
        if len(list(self.frags.iterdir())) < 2:  # hệ tệp không phân biệt hoa/thường: không tạo được hai tệp
            self.skipTest("hệ tệp không phân biệt hoa/thường")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("trùng tên mảnh", out)
        (self.frags / "t-a.md").unlink()
        (self.frags / "lien-ket.md").symlink_to(self.dir / "CHANGELOG.md")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("liên kết", out)

    def test_s408_compile_merges_deletes_and_is_idempotent(self) -> None:
        """S-408: `changelog compile` đưa mảnh vào `[Unreleased]` (nhóm có sẵn nối thêm, nhóm mới tạo), xoá mảnh;
        chạy lại không đổi gì; kết quả qua `changelog-check`."""
        self.frag("T-A.md", FRAG_OK)
        self.frag("T-B.md", "### Added\n- mục B\n")
        code, out = self.compile()
        self.assertEqual(code, 0, out)
        text = self.log.read_text(encoding="utf-8")
        unreleased = text.split("## [1.0.0]")[0]
        self.assertIn("### Added\n- có sẵn\n- mục mới (T-A)\n- mục B\n\n### Fixed\n- sửa (T-A)\n\n", unreleased)
        self.assertEqual(text.count("### Added"), 2)
        self.assertEqual(list(self.frags.glob("*.md")), [])
        self.assertEqual(self.check()[0], 0)
        code, out = self.compile()
        self.assertEqual(code, 0)
        self.assertIn("không có mảnh", out)
        self.assertEqual(self.log.read_text(encoding="utf-8"), text)

    def test_compile_into_ungrouped_unreleased(self) -> None:
        """`[Unreleased]` chỉ có gạch đầu dòng (không nhóm) và là mục cuối file → nhóm mới thêm cuối mục, giữ dòng cũ."""
        self.log.write_text("# C\n\n## [Unreleased]\n\n- dòng cũ\n", encoding="utf-8")
        (self.dir / "VERSION").unlink()
        self.frag("T-A.md", "### Fixed\n\n- sửa\n\n")
        self.assertEqual(self.compile()[0], 0)
        self.assertEqual(
            self.log.read_text(encoding="utf-8"), "# C\n\n## [Unreleased]\n\n- dòng cũ\n\n### Fixed\n- sửa\n"
        )

    def test_compile_refuses_on_errors_without_change(self) -> None:
        """Mảnh hỏng hay CHANGELOG sai dạng → exit 1, không ghi CHANGELOG, không xoá mảnh."""
        good = self.frag("T-A.md", FRAG_OK)
        bad = self.frag("T-B.md", "### Misc\n- x\n")
        code, out = self.compile()
        self.assertEqual(code, 1)
        self.assertIn("changelog.d/T-B.md", out)
        self.assertEqual(self.log.read_text(encoding="utf-8"), CHANGELOG)
        self.assertTrue(good.exists() and bad.exists())
        bad.unlink()
        self.log.write_text("# C\n\n## [1.0.0] - 2026-01-01\n", encoding="utf-8")
        code, out = self.compile()
        self.assertEqual(code, 1)
        self.assertIn("Unreleased", out)
        self.assertTrue(good.exists())

    def test_compile_rolls_back_when_delete_fails_midway(self) -> None:
        """AUD-HAR-690: xoá mảnh hỏng giữa chừng → CHANGELOG về như cũ, mảnh đã xoá được khôi phục; chạy lại không nhân đôi."""
        first = self.frag("T-A.md", FRAG_OK)
        second = self.frag("T-B.md", "### Added\n- mục B\n")
        real_unlink = Path.unlink
        calls: list[Path] = []

        def flaky(path: Path, *a: object, **k: object) -> None:
            calls.append(path)
            if path == second:
                raise PermissionError("không xoá được")
            real_unlink(path)

        with unittest.mock.patch.object(Path, "unlink", flaky):
            code, out = self.compile()
        self.assertEqual(code, 1, out)
        self.assertIn("không xoá được", out)
        self.assertEqual(self.log.read_text(encoding="utf-8"), CHANGELOG)
        self.assertEqual(first.read_text(encoding="utf-8"), FRAG_OK)
        self.assertEqual(second.read_text(encoding="utf-8"), "### Added\n- mục B\n")
        self.assertEqual(self.compile()[0], 0)
        self.assertEqual(self.log.read_text(encoding="utf-8").count("- mục B"), 1)

    def flaky_second(self, second: Path) -> Any:
        real_unlink = Path.unlink

        def flaky(path: Path, *a: object, **k: object) -> None:
            if path == second:
                raise PermissionError("không xoá được")
            real_unlink(path)

        return unittest.mock.patch.object(Path, "unlink", flaky)

    def test_rollback_restores_exact_bytes_and_only_deleted_fragments(self) -> None:
        """AUD-HAR-841: hoàn tác giữ nguyên byte (CRLF không thành LF) và chỉ viết lại mảnh đã xoá — mảnh chưa xoá (có thể
        chỉ đọc) không bị ghi."""
        crlf = CHANGELOG.replace("\n", "\r\n").encode()
        self.log.write_bytes(crlf)
        first = self.frag("T-A.md", "")
        first.write_bytes(FRAG_OK.replace("\n", "\r\n").encode())
        second = self.frag("T-B.md", "### Added\n- mục B\n")
        second.chmod(0o444)
        self.addCleanup(second.chmod, 0o644)
        with self.flaky_second(second):
            code, out = self.compile()
        self.assertEqual(code, 1, out)
        self.assertIn("đã hoàn tác", out)
        self.assertEqual(self.log.read_bytes(), crlf)
        self.assertEqual(first.read_bytes(), FRAG_OK.replace("\n", "\r\n").encode())
        self.assertEqual(second.read_bytes(), "### Added\n- mục B\n".encode())

    def test_double_fault_keeps_entries_in_the_changelog(self) -> None:
        """AUD-HAR-841: khôi phục mảnh hỏng (lỗi kép) → CHANGELOG chưa hoàn tác, mục của mảnh đã xoá không mất."""
        first = self.frag("T-A.md", FRAG_OK)
        second = self.frag("T-B.md", "### Added\n- mục B\n")
        with self.flaky_second(second), unittest.mock.patch.object(Path, "write_bytes", side_effect=OSError("đầy")):
            with self.assertRaises(OSError):
                PAR._commit_compile(xt, self.log, "x", "merged - mục mới (T-A)\n", [first, second])
        self.assertIn("mục mới (T-A)", self.log.read_text(encoding="utf-8"))

    def test_checks_aggregate_sees_fragments(self) -> None:
        """`xt.py checks` chạy `changelog-check` qua `main` → cũng kiểm mảnh (mảnh hỏng làm mục changelog-check đỏ)."""
        self.frag("T-B.md", "### Misc\n- x\n")
        with unittest.mock.patch.object(xt, "CHECKS_ITEMS", ("changelog-check",)):
            cwd = os.getcwd()
            os.chdir(self.dir)
            self.addCleanup(os.chdir, cwd)
            code, out = run_main("--framework", str(ROOT / "framework"), "checks")
        self.assertEqual(code, 1)
        self.assertIn("changelog.d/T-B.md", out)


class InScopeTest(unittest.TestCase):
    def test_aud_har_687_literal_brackets_and_double_star(self) -> None:
        """AUD-HAR-687: thư mục tên có `[]` so chữ trước glob; `src/**/*.py` chỉ nhận file .py, `**` khớp 0…n đoạn."""
        cases = [
            ("src/[id]/page.tsx", "src/[id]", True),
            ("src/[id]/page.tsx", "src/[id]/", True),
            ("src/x/page.tsx", "src/[id]", False),
            ("src/i/page.tsx", "src/[id]", False),  # AUD-HAR-690: đoạn route là tên thư mục, không phải glob
            ("src/i/page.tsx", "src/[i]", True),  # lớp ký tự thật vẫn là glob
            ("src/x/y.txt", "src/**/*.py", False),
            ("src/y.py", "src/**/*.py", True),
            ("src/a/b/c.py", "src/**/*.py", True),
            ("src/a/b/c", "src/**", True),
            ("src", "src/**", True),
            ("lib/a.py", "src/**/*.py", False),
            ("a/b/c/d.md", "**/d.md", True),
        ]
        for path, scope, want in cases:
            with self.subTest(path=path, scope=scope):
                self.assertEqual(PAR.in_scope(path, scope), want)


class MergedPrScopeTest(ps.Repo):
    """S-420 vế 2 (AUD-HAR-689, T-5321): mục đăng ký mang `pr`/`head` (worker ghi khi mở PR, ghi lại sau mỗi lần đẩy) →
    `loop record` ở cây không đăng ký (cây chính hay worktree phụ — bảng đọc từ state cây chính) so file của PR đã merge
    qua REST với hợp `files:` của `assigned` ở `base` + mảnh changelog; ra ngoài, PR chưa merge, `head` lệch, danh sách
    bị cắt hay REST không đọc được (kể cả không có `gh`) → không tick."""

    PR = 7

    def setUp(self) -> None:
        super().setUp()
        self.heads: dict[int, str] = {}

    def lat(
        self, files: dict[str, str], assigned: list[str] | None = None, name: str = "lat-ab", pr: int = PR
    ) -> tuple[Path, str]:
        """Worktree đăng ký, ghi `files`, commit, worker ghi số PR và head → (worktree, head)."""
        wt = self.worktree(name, assigned or ["T-001", "T-002"])
        git(wt, "config", "user.name", "t")
        git(wt, "config", "user.email", "t@e")
        for rel, text in files.items():
            write(wt / rel, text)
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "lát")
        head = git(wt, "rev-parse", "HEAD")
        self.assertTrue(PAR.note_pr(xt, wt, pr, head))
        self.heads[pr] = head
        return wt, head

    def squash(self, name: str = "lat-ab") -> None:
        git(self.main, "merge", "-q", "--squash", name)
        git(self.main, "commit", "-qm", "squash")

    def rest(
        self,
        names: list[dict[str, str]],
        changed: object = None,
        merged: object = True,
        head: object = None,
        more: dict[int, list[dict[str, str]]] | None = None,
    ) -> unittest.mock._patch[unittest.mock.MagicMock]:
        """Giả `gh api`: `pulls/<N>` trả `merged`, `changed_files`, `head.sha` (bỏ khoá khi "absent"; `head` mặc định là
        head `lat` đã ghi), `pulls/<N>/files` trả danh sách file ở trang 1. `more`: PR khác → danh sách file."""
        prs = {self.PR: names, **(more or {})}

        def meta(pr: int) -> dict[str, object]:
            count = len(prs[pr]) if changed is None or pr != self.PR else changed
            sha = self.heads.get(pr) if head is None or pr != self.PR else head
            pairs = (("merged", merged), ("changed_files", count), ("head", {"sha": sha}))
            return {k: v for k, v in pairs if v != "absent" and v != {"sha": "absent"}}

        def fake(path: str, timeout: float = 0, host: str = "") -> list[object]:
            """Một lần `gh api` (phân trang thật của `_gh_api` chạy bên trên): trang N đọc từ `&page=N`, không khớp
            nhầm `per_page=100`."""
            found = re.fullmatch(r"repos/\{owner\}/\{repo\}/pulls/(\d+)(/files\?per_page=100&page=(\d+))?", path)
            if found is None:
                raise AssertionError(path)
            if found[2] is None:
                return [meta(int(found[1]))]
            return [prs[int(found[1])]] if found[3] == "1" else [[]]

        return unittest.mock.patch.object(xt, "_gh_api_once", side_effect=fake)

    def ticked(self) -> bool:
        return "- [x] `T-001`" in (self.main / PLAN_REL).read_text(encoding="utf-8")

    def test_note_pr_writes_pr_head_branch_and_old_entry_still_reads(self) -> None:
        """Worker mở PR → mục đăng ký có `pr`, `head`, `branch`; trường cũ giữ nguyên; mục cũ không có chúng vẫn đọc được."""
        old = self.worktree("lat-c", ["T-003"])
        _wt, head = self.lat({"src/a/y": "a\n"})
        table = (xt.read_state(self.main) or {})[PAR.STATE_KEY]
        entry = next(e for e in table.values() if e["assigned"] == ["T-001", "T-002"])
        self.assertEqual((entry["pr"], entry["head"], entry["branch"], entry["epoch"]), (self.PR, head, "lat-ab", 1))
        self.assertIsNotNone(PAR._registered_here(xt, old))
        self.assertNotIn("pr", next(e for e in table.values() if e["assigned"] == ["T-003"]))

    def test_note_pr_refused_outside_registered_worktree_or_bad_input(self) -> None:
        """Phân quyền: cây chính, worktree không đăng ký, số PR/head hỏng → False, state không đổi."""
        agent = self.worktree("agent-x")
        wt = self.worktree("lat-a", ["T-001"])
        head = git(wt, "rev-parse", "HEAD")
        before = xt.read_state(self.main)
        for root, pr, sha in (
            (self.main, 1, head),
            (agent, 1, head),
            (wt, 0, head),
            (wt, True, head),
            (wt, 1, "HEAD"),
            (self.tmp, 1, head),
        ):
            with self.subTest(root=root.name, pr=pr, sha=sha):
                self.assertFalse(PAR.note_pr(xt, root, pr, sha))
        self.assertEqual(xt.read_state(self.main), before)

    def test_note_pr_entry_removed_meanwhile_writes_nothing(self) -> None:
        """Mục đăng ký bị gỡ giữa lúc đọc và lúc ghi (trong khoá) → False, không tạo mục mới."""
        wt = self.worktree("lat-a", ["T-001"])
        head = git(wt, "rev-parse", "HEAD")
        real = xt.update_state

        def drop(base: Path, fn: xt.StateFn, retries: int = 3) -> dict[str, object]:
            st = xt.read_state(self.main) or {}
            st[PAR.STATE_KEY] = {}
            xt.write_state(st, self.main)
            return real(base, fn, retries)

        with unittest.mock.patch.object(xt, "update_state", side_effect=drop):
            self.assertFalse(PAR.note_pr(xt, wt, 3, head))
        self.assertEqual((xt.read_state(self.main) or {})[PAR.STATE_KEY], {})

    def test_note_pr_concurrent_worktrees_keep_both(self) -> None:
        """Ca đồng thời: hai worktree ghi số PR cùng lúc (khoá state) → cả hai mục có `pr` của mình."""
        wa, wb = self.worktree("lat-a", ["T-001"]), self.worktree("lat-c", ["T-003"])
        heads = {wa: git(wa, "rev-parse", "HEAD"), wb: git(wb, "rev-parse", "HEAD")}
        code = (
            "import sys; sys.path.insert(0, sys.argv[1]); import xt; "
            "sys.exit(0 if xt.addon('parallel').note_pr(xt, __import__('pathlib').Path(sys.argv[2]), "
            "int(sys.argv[3]), sys.argv[4]) else 1)"
        )
        procs = [
            subprocess.Popen([sys.executable, "-c", code, str(ROOT / "scripts"), str(root), str(pr), heads[root]])
            for root, pr in ((wa, 11), (wb, 12))
        ]
        self.assertEqual([p.wait(timeout=60) for p in procs], [0, 0])
        table = (xt.read_state(self.main) or {})[PAR.STATE_KEY]
        self.assertEqual(sorted(e["pr"] for e in table.values()), [11, 12])

    def test_rest_in_scope_ticks(self) -> None:
        """PR trong phạm vi (hợp `files:` của `assigned`, mảnh theo ID và theo nhánh) → tick."""
        files = {"src/a/y": "a\n", "src/b/y": "b\n", "changelog.d/T-002.md": "x\n", "changelog.d/lat-ab.md": "x\n"}
        self.lat(files)
        self.squash()
        names = [{"filename": n} for n in files]
        with self.rest(names):
            code, _out, ev = self.record(self.main)
        self.assertEqual(code, 0)
        self.assertEqual(ev["pr_scope_outside"], [])
        self.assertEqual(ev["pr_scope"], [self.PR])
        self.assertEqual(ev["scope_outside"], [])  # trường S-419 vẫn gộp vào bằng chứng
        self.assertTrue(self.ticked())

    def test_rest_outside_is_red_and_names_file(self) -> None:
        """File ngoài phạm vi (kể cả tên cũ khi đổi tên) → không tick, nêu file."""
        self.lat({"src/a/y": "a\n"})
        self.squash()
        names = [{"filename": "src/a/y"}, {"filename": "src/c/new", "previous_filename": "src/c/x"}]
        with self.rest(names):
            code, out, ev = self.record(self.main)
        self.assertNotEqual(code, 0)
        self.assertEqual(ev["pr_scope_outside"], ["src/c/new", "src/c/x"])
        self.assertIn("src/c/new, src/c/x", out)
        with self.rest([{"filename": "src/a/y"}, {"filename": PLAN_REL}]):  # PLAN là sổ sách, không thuộc phạm vi PR
            code, out, ev = self.record(self.main)
        self.assertNotEqual(code, 0)
        self.assertEqual(ev["pr_scope_outside"], [PLAN_REL])
        with self.rest(names):
            code, out, ev = self.record(self.main)
        self.assertIn(f"PR #{self.PR}", ev["output_tail"])
        self.assertFalse(self.ticked())

    def test_rest_truncated_or_unknown_count_is_red(self) -> None:
        """Danh sách file bị cắt, hay REST không trả `changed_files` → không tick, nêu lý do."""
        self.lat({"src/a/y": "a\n"})
        self.squash()
        for changed, why in ((3001, "bị cắt"), (2, "bị cắt (1/2"), ("absent", "changed_files")):
            with self.subTest(changed=changed), self.rest([{"filename": "src/a/y"}], changed):
                code, out, _ev = self.record(self.main)
                self.assertNotEqual(code, 0)
                self.assertIn(why, out)
                self.assertFalse(self.ticked())

    def test_rest_pr_not_merged_is_red(self) -> None:
        """REST: `merged` khác `true` (false, thiếu, chuỗi) → không tick, nêu "PR #N chưa merge", dù file trong phạm vi."""
        self.lat({"src/a/y": "a\n"})
        self.squash()
        for merged in (False, "absent", "true", None):
            with self.subTest(merged=merged), self.rest([{"filename": "src/a/y"}], merged=merged):
                code, out, _ev = self.record(self.main)
                self.assertNotEqual(code, 0)
                self.assertIn(f"PR #{self.PR} chưa merge", out)
                self.assertFalse(self.ticked())

    def test_r2_no_gh_or_rest_error_is_red(self) -> None:
        """R2/R2b: không có `gh` (OSError, hết giờ), REST lỗi (403, 404, 5xx) hay thân không phải JSON → không tick, nêu
        lỗi; không có đường git dự phòng (git không chứng minh được PR đã merge), kể cả khi PR chưa merge."""
        self.lat({"src/a/y": "a\n"})
        for exc in (
            xt.PrInputError("không chạy được gh ([Errno 2] No such file or directory: 'gh')"),
            xt.PrInputError("gh api repos/{owner}/{repo}/pulls/7 lỗi: HTTP 403: API rate limit exceeded"),
            ValueError("thân không phải JSON"),
        ):
            with self.subTest(exc=str(exc)), unittest.mock.patch.object(xt, "_gh_api_once", side_effect=exc):
                code, out, ev = self.record(self.main)
                self.assertNotEqual(code, 0)
                self.assertIn(f"không xác minh được PR #{self.PR} đã merge", out)
                self.assertIn(str(exc), out)
                self.assertEqual(ev["pr_scope"], [self.PR])
                self.assertFalse(self.ticked())

    def test_r1_head_moved_after_note_pr_is_red(self) -> None:
        """R1: worker đẩy thêm sau `note_pr` (PR có head mới) → không tick, đòi gọi lại `note_pr`; gọi lại thì tick."""
        wt, _first = self.lat({"src/a/y": "a\n"})
        write(wt / "src" / "a" / "z", "sửa sau review\n")
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "sửa sau review")
        moved = git(wt, "rev-parse", "HEAD")
        self.squash()
        with self.rest([{"filename": "src/a/y"}, {"filename": "src/a/z"}], head=moved):
            code, out, _ev = self.record(self.main)
        self.assertNotEqual(code, 0)
        self.assertIn("head PR khác head đã ghi — gọi lại note_pr", out)
        self.assertFalse(self.ticked())
        self.assertTrue(PAR.note_pr(xt, wt, self.PR, moved))
        with self.rest([{"filename": "src/a/y"}, {"filename": "src/a/z"}], head=moved):
            code, _out, _ev = self.record(self.main)
        self.assertEqual(code, 0)
        self.assertTrue(self.ticked())

    def test_head_missing_or_bad_is_red(self) -> None:
        """`head` trong state thiếu hay không phải SHA (`HEAD`), hoặc REST không trả `head.sha` → không tick."""
        wt, head = self.lat({"src/a/y": "a\n"})
        self.squash()
        gitdir = str(Path(git(wt, "rev-parse", "--absolute-git-dir")).resolve())
        for value, rest_head in ((None, None), ("HEAD", "HEAD"), (head, "absent")):
            st = xt.read_state(self.main) or {}
            entry = st[PAR.STATE_KEY][gitdir]
            entry.pop("head", None) if value is None else entry.update(head=value)
            xt.write_state(st, self.main)
            with self.subTest(value=value), self.rest([{"filename": "src/a/y"}], head=rest_head):
                code, out, _ev = self.record(self.main)
                self.assertNotEqual(code, 0)
                self.assertIn("head PR khác head đã ghi — gọi lại note_pr", out)
                self.assertFalse(self.ticked())

    def test_r3_unregistered_worktree_reads_main_table(self) -> None:
        """R3: worktree phụ không đăng ký (sổ sách) đọc bảng `worktrees` của cây chính và so như ở cây chính."""
        self.lat({"src/a/y": "a\n", "src/c/z": "c\n"})
        self.squash()
        led = self.worktree("ledger")
        names = [{"filename": "src/a/y"}, {"filename": "src/c/z"}]
        with self.rest(names):
            code, out, ev = self.record(led)
        self.assertNotEqual(code, 0)
        self.assertEqual(ev["pr_scope_outside"], ["src/c/z"])
        self.assertIn("src/c/z", out)
        self.assertIn("- [ ] `T-001`", (led / PLAN_REL).read_text(encoding="utf-8"))
        with self.rest(names[:1]):
            code, _out, _ev = self.record(led)
        self.assertEqual(code, 0)
        self.assertIn("- [x] `T-001`", (led / PLAN_REL).read_text(encoding="utf-8"))

    def test_r3_main_state_unreadable(self) -> None:
        """Không đọc được state cây chính: task có mục mang `pr` trong state đang có → đỏ; không có → hành vi S-419."""
        self.lat({"src/a/y": "a\n"})
        led = self.worktree("ledger")
        table = (xt.read_state(self.main) or {})[PAR.STATE_KEY]
        st = {**(xt.read_state(led) or {}), PAR.STATE_KEY: table}
        with unittest.mock.patch.object(xt, "_worktree_entries", return_value=None):
            found = PAR.record_scope(xt, led, st, "T-001")
            plain = PAR.record_scope(xt, led, xt.read_state(led) or {}, "T-001")
        assert found is not None and plain is not None
        self.assertIn("không đọc được state của cây chính", found["red"])
        self.assertEqual(plain["red"], "")
        self.assertNotIn("pr_scope", plain["fields"])
        (self.main / ".autopilot" / "state.json").write_text("{hỏng", encoding="utf-8")
        found = PAR.record_scope(xt, led, st, "T-001")
        assert found is not None
        self.assertIn("không đọc được state của cây chính", found["red"])

    def test_r4_note_pr_false_when_retry_finds_entry_gone(self) -> None:
        """R4: lần áp đầu thấy mục nhưng `rev` lệch, lần áp lại mục đã bị gỡ → False (không còn dấu của lần đầu)."""
        wt = self.worktree("lat-a", ["T-001"])
        head = git(wt, "rev-parse", "HEAD")
        real = xt.update_state
        seen: list[int] = []

        def wrap(base: Path, fn: xt.StateFn, retries: int = 3) -> dict[str, object]:
            def inner(cur: dict[str, object]) -> dict[str, object] | None:
                got = fn(cur)
                if not seen:
                    seen.append(1)
                    st = xt.read_state(self.main) or {}
                    st[PAR.STATE_KEY] = {}
                    st["rev"] = 99
                    xt.write_state(st, self.main)
                return got

            return real(base, inner, retries)

        with unittest.mock.patch.object(xt, "update_state", side_effect=wrap):
            self.assertFalse(PAR.note_pr(xt, wt, 3, head))
        self.assertEqual((xt.read_state(self.main) or {})[PAR.STATE_KEY], {})

    def test_bad_entry_fields_are_red(self) -> None:
        """Mục mang `pr` hỏng, `base` không phải SHA commit, PLAN không đọc được ở `base` → không tick."""
        wt, _head = self.lat({"src/a/y": "a\n"})
        self.squash()
        gitdir = str(Path(git(wt, "rev-parse", "--absolute-git-dir")).resolve())
        git(self.main, "rm", "-q", "--cached", PLAN_REL)
        no_plan = git(self.main, "commit-tree", git(self.main, "write-tree"), "-m", "y")
        git(self.main, "reset", "-q")
        for patch, why in (
            ({"pr": "7"}, "`pr` hỏng"),
            ({"base": "HEAD"}, "không phải SHA commit"),
            ({"base": no_plan}, "không đọc được PLAN.md"),
        ):
            st = xt.read_state(self.main) or {}
            st[PAR.STATE_KEY][gitdir].update({"pr": self.PR, "base": self.base_sha, **patch})
            xt.write_state(st, self.main)
            with self.subTest(why=why), self.rest([{"filename": "src/a/y"}]):
                code, out, _ev = self.record(self.main)
                self.assertNotEqual(code, 0)
                self.assertIn(why, out)
                self.assertFalse(self.ticked())

    def test_plan_unset_in_state_is_red(self) -> None:
        """State không khai `plan` → không đọc được PLAN ở `base` → không tick."""
        self.lat({"src/a/y": "a\n"})
        self.squash()
        st = xt.read_state(self.main) or {}
        st.pop("plan")
        with self.rest([{"filename": "src/a/y"}]):
            found = PAR.record_scope(xt, self.main, st, "T-001")
        assert found is not None
        self.assertIn("không đọc được PLAN", found["red"])

    def test_any_entry_outside_is_red(self) -> None:
        """Hai mục đăng ký (giao lại) cùng giao T-001, PR 7 và PR 8: PR nào ra ngoài (đầu hay cuối) cũng đủ để không tick;
        cả hai trong phạm vi thì tick."""
        self.lat({"src/a/y": "a\n"}, ["T-001"], name="lat-1")
        self.lat({"src/a/z": "a\n"}, ["T-001"], name="lat-2", pr=8)
        self.squash("lat-1")
        inside, outside = [{"filename": "src/a/y"}], [{"filename": "src/a/z"}, {"filename": "README.md"}]
        for first, second, bad in ((inside, outside, 8), (outside, inside, 7)):
            with self.subTest(bad=bad), self.rest(first, more={8: second}):
                code, out, ev = self.record(self.main)
                self.assertNotEqual(code, 0)
                self.assertIn(f"PR #{bad} ngoài phạm vi: README.md", out)
                self.assertEqual(ev["pr_scope"], [7, 8])
                self.assertEqual(ev["pr_scope_outside"], ["README.md"])
                self.assertFalse(self.ticked())
        with self.rest(inside, more={8: inside}):
            code, _out, _ev = self.record(self.main)
        self.assertEqual(code, 0)

    def test_other_task_and_old_state_keep_s419(self) -> None:
        """Task không thuộc mục mang `pr`, và state cũ (mục không có `pr`) → hành vi cũ: không gọi REST, chỉ cảnh báo."""
        self.lat({"src/c/z": "c\n"}, ["T-003"], name="lat-c")
        old = self.worktree("lat-a", ["T-001"])
        write(old / "src" / "b" / "lọt", "b\n")
        git(old, "add", "-A")
        git(old, "commit", "-qm", "lát")
        git(self.main, "merge", "-q", "--ff-only", "lat-a")
        with unittest.mock.patch.object(xt, "_gh_api_once", side_effect=AssertionError("không được gọi")):
            code, _out, ev = self.record(self.main)
        self.assertEqual(code, 0)
        self.assertNotIn("pr_scope", ev)
        self.assertTrue(self.ticked())


class ForeignFragmentsTest(FragmentTest):
    """AUD-HAR-690: `changelog.d/` của scriv/towncrier không phải mảnh của khung."""

    def test_foreign_tool_fragments_are_skipped(self) -> None:
        self.frag("20260101_x.md", "<!--\nmẫu scriv\n-->\n")
        self.assertEqual(self.check()[0], 1)  # đối chứng: không khai công cụ khác → vẫn kiểm
        for name, body in (
            ("pyproject.toml", "[tool.scriv]\nformat = 'md'\n"),
            ("pyproject.toml", "[tool.towncrier]\ndirectory = 'changelog.d'\n[[tool.towncrier.type]]\n"),
            ("towncrier.toml", "[tool.towncrier]\ndirectory = './changelog.d/'\n"),
            ("scriv.ini", ""),
            ("changelog.d/scriv.ini", ""),
            ("setup.cfg", "[scriv]\nfragment_directory = changelog.d/unreleased\n"),
            ("setup.cfg", "[scriv]\nformat = md\n"),
            ("tox.ini", "[tool.scriv]\nformat = md\n"),
        ):
            with self.subTest(name=name, body=body):
                self.addCleanup((self.dir / name).unlink, missing_ok=True)
                (self.dir / name).write_text(body, encoding="utf-8")
                code, out = self.check()
                self.assertEqual(code, 0, out)
                self.assertIn("bỏ qua", out)
                (self.dir / name).unlink()

    def test_config_that_does_not_own_the_folder_is_still_checked(self) -> None:
        """Rà #1417: chữ `[scriv]` trong một chuỗi, hay công cụ khai thư mục khác, không được làm bỏ qua mảnh."""
        self.frag("20260101_x.md", "không có mục\n")
        for name, body in (
            ("pyproject.toml", "[tool.ruff]\n"),
            ("pyproject.toml", "tool = 1\n"),
            ("pyproject.toml", "[tool.scriv\n"),
            ("pyproject.toml", 'd = """\n[tool.scriv]\n"""\n'),
            ("pyproject.toml", "[tool.scriv]\nfragment_directory = 'news'\n"),
            ("pyproject.toml", "[tool]\nscriv = 1\n"),
            ("pyproject.toml", "[[tool.towncrier.type]]\n"),
            ("setup.cfg", "[metadata]\nlong_description =\n    [scriv]\n    abc\n"),
            ("setup.cfg", "[scriv]\nfragment_directory = news\n"),
            ("tox.ini", "[testenv:scriv]\ndeps = scriv\n"),
            ("tox.ini", "không phải ini\n"),
        ):
            with self.subTest(name=name, body=body):
                (self.dir / name).write_text(body, encoding="utf-8")
                self.assertEqual(self.check()[0], 1)
                (self.dir / name).unlink()


class LiteralBracketScopeTest(unittest.TestCase):
    """AUD-HAR-690: đoạn `[tên]`/`[...tên]` (route Next.js) là tên thư mục, không phải lớp ký tự glob."""

    def test_bracket_segment_is_literal(self) -> None:
        self.assertEqual(xt.ROUTE_SEG_RE.pattern, PAR.ROUTE_SEG_RE.pattern)
        for scope, other in (("app/[id]", "app/i/x.ts"), ("app/[...slug]", "app/s/x.ts")):
            with self.subTest(scope):
                self.assertFalse(xt._path_overlap(scope, other))
                self.assertFalse(PAR.in_scope(other, scope))
                self.assertTrue(PAR.in_scope(f"{scope}/page.tsx", scope))
                self.assertTrue(xt._path_overlap(scope, f"{scope}/page.tsx"))
        self.assertTrue(xt._path_overlap("app/[[...slug]]", "app/*/x.ts"))
        self.assertTrue(PAR.in_scope("src/7a.py", "src/[0-9]*"))  # lớp ký tự thật vẫn là glob
        self.assertTrue(xt._path_overlap("src/[a-c].py", "src/b.py"))


if __name__ == "__main__":
    unittest.main()
