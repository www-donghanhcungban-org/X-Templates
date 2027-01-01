"""Diễn tập nâng rồi lùi trên dự án mẫu nhỏ (T-5838, R-73): lỗi tìm thấy ở hai dự án thật, thân PR nâng tự tóm tắt, cài
theo giao dịch INS-01…INS-05. Không
dùng mạng, không dùng bản chép của dự án thật; số đo trên dự án thật ở `docs/ops/UPGRADE-REHEARSAL.md`."""

from __future__ import annotations

import contextlib
import errno
import hashlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_install_pack import PackBase, make_src, write_tree

import install
import xt
import xt_help_examples
import xt_upgrade_txn as txn
import xt_upgrade_summary as summary

STUB = ".github/workflows/merge-gate.yml"
HOOKS = install.GIT_HOOKS
WORKFLOW = "name: {0}\non: push\njobs:\n  {0}:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo {1}\n"


def framework(base: Path, name: str, version: str, **files: str) -> Path:
    """Khung giả đủ `.github/`, mẫu gốc và một hook; `files` thêm hoặc đè (khoá dùng `__` thay `/`)."""
    src = make_src(base, name)
    for source in install.GITHUB_FILES.values():
        text = '{"rules": []}\n' if source.endswith(".json") else WORKFLOW.format(Path(source).stem, version)
        write_tree(src, {source: text})
    write_tree(src, {"VERSION": f"{version}\n", "framework/templates/AGENTS.md": f"# Luật {version}\n"})
    write_tree(src, {".claude/skills/adr/SKILL.md": f"---\nname: adr\n---\nbản {version}\n"})
    write_tree(src, {key.replace("__", "/"): text for key, text in files.items()})
    return src


class RehearsalBase(PackBase):
    def setUp(self) -> None:
        super().setUp()
        self.init_repo()
        self.git("config", "user.name", "Dự án mẫu")
        self.git("config", "user.email", "mau@example.invalid")
        self.old = framework(self.tmp, "cu", "1.0.0")

    def init_repo(self) -> None:
        """Repo mẫu không chạy bảo trì nền: `git commit` tách một tiến trình tạo rồi xoá `.git/objects/maintenance.lock`,
        gặp đúng lúc `copytree` chép `.git` thì test đỏ ngẫu nhiên."""
        self.git("init", "-qb", "main")
        self.git("config", "maintenance.auto", "false")
        self.git("config", "gc.auto", "0")

    def git(self, *args: str) -> str:
        argv = ["git", "-c", "core.hooksPath=/dev/null", *args]
        done = subprocess.run(argv, cwd=self.target, env=install.git_env(), capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def commit(self, subject: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-qm", subject)

    def upgrade(self, src: Path, *extra: str) -> str:
        code, _, err = self.run_main(src, "--no-git-hooks", "--with-github", *extra)
        self.assertEqual(code, 0, err)
        return err

    def tree(self) -> dict[str, tuple[int, bytes]]:
        """Mọi tệp ngoài `.git`: mode và byte."""
        files = (p for p in self.target.rglob("*") if p.is_file() and ".git" not in p.relative_to(self.target).parts)
        return {p.relative_to(self.target).as_posix(): (p.stat().st_mode, p.read_bytes()) for p in files}


class SampleRepoTest(RehearsalBase):
    def test_a_commit_starts_no_background_maintenance(self) -> None:
        trace = self.tmp / "trace.txt"
        write_tree(self.target, {"a.txt": "a\n"})
        self.git("add", "-A")
        with mock.patch.object(install, "git_env", lambda: {**os.environ, "GIT_TRACE": str(trace)}):
            self.git("commit", "-qm", "một")
        seen = trace.read_text(encoding="utf-8")
        self.assertIn("commit", seen)
        self.assertNotIn("maintenance", seen)


class DeletedWorkflowTest(RehearsalBase):
    """hotel-manager đã gỡ stub `merge-gate.yml` bằng một commit; lần nâng sau chép lại nó."""

    def setUp(self) -> None:
        super().setUp()
        self.upgrade(self.old)
        self.commit("cài khung")
        (self.target / STUB).unlink()
        self.commit("gỡ stub merge-gate")
        self.new = framework(self.tmp, "moi", "1.1.0")

    def test_upgrade_does_not_bring_back_a_workflow_the_project_removed(self) -> None:
        plan = self.plan(self.new, "--with-github")
        self.assertIn({"path": STUB, "action": "kept-deleted"}, plan["files"])
        err = self.upgrade(self.new)
        self.assertFalse((self.target / STUB).exists())
        self.assertIn(f"{STUB}: kept-deleted", err)
        self.assertIn("dự án đã xoá", err)
        # Lần sau vẫn nhớ; các workflow khác vẫn được nâng.
        self.upgrade(framework(self.tmp, "moi-nua", "1.2.0"))
        self.assertFalse((self.target / STUB).exists())
        self.assertIn("1.2.0", self.read(".github/workflows/ci.yml"))

    def drift(self) -> dict[str, str]:
        """Tệp lệch theo `doctor --drift`: đường dẫn → trạng thái."""
        rows = xt.drift_report(self.target, "v0.0.1")["drift"]
        return {row["subject"]: row["state"] for row in rows if row["kind"] == "file"}

    def test_drift_accepts_a_removal_the_installer_kept(self) -> None:
        """Trước đây `doctor --drift` đỏ mãi: lần nâng giữ là đã xoá nên lời khuyên "nâng khung" không chữa được."""
        self.assertEqual(self.drift(), {STUB: "missing"})  # chưa cài lại: chưa ai biết là cố ý
        for args in (("--with-github",), (), ("--no-harness",)):  # routine tuần chạy install.py không cờ
            with self.subTest(args=args):
                code, _, err = self.run_main(self.new, "--no-git-hooks", *args)
                self.assertEqual(code, 0, err)
                self.assertEqual(self.drift(), {STUB: "modified"})
        before = self.tree()
        self.upgrade(self.new)
        self.assertEqual(self.tree(), before)
        skill = ".claude/skills/adr/SKILL.md"
        (self.target / skill).unlink()
        (self.target / ".github/workflows/ci.yml").unlink()
        self.assertEqual(self.drift(), {STUB: "modified", skill: "missing", ".github/workflows/ci.yml": "missing"})
        self.git("checkout", "HEAD~1", "--", STUB)
        self.upgrade(self.new)
        (self.target / STUB).unlink()  # có lại rồi mất: không dùng lại ghi nhớ cũ
        self.assertEqual(self.drift()[STUB], "missing")

    def test_drift_ignores_a_broken_list_of_removed_files(self) -> None:
        path = self.target / install.MANIFEST_V2
        doc = json.loads(path.read_text(encoding="utf-8"))
        for odd in (None, 3, {STUB: 1}, STUB):
            with self.subTest(odd=odd):
                path.write_text(json.dumps({**doc, "deleted": odd}), encoding="utf-8")
                self.assertEqual(self.drift(), {STUB: "missing"})

    def test_a_restored_file_is_upgraded_again_and_new_files_still_arrive(self) -> None:
        self.git("checkout", "HEAD~1", "--", STUB)
        ruleset = self.target / ".github/rulesets/tags.json"
        ruleset.unlink()
        for name in (install.MANIFEST, install.MANIFEST_V2):  # tệp mà lần cài trước chưa có
            path = self.target / name
            doc = json.loads(path.read_text(encoding="utf-8"))
            doc.get("files", doc).pop(".github/rulesets/tags.json")
            path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertNotIn("kept-deleted", self.upgrade(self.new))
        self.assertIn("1.1.0", self.read(STUB))
        self.assertTrue(ruleset.is_file())


class RollbackTest(RehearsalBase):
    def test_reverting_the_upgrade_commit_restores_every_byte_and_mode(self) -> None:
        self.upgrade(self.old)
        write_tree(self.target, {"AGENTS.md": "# Luật của dự án\n", "tool.sh": "#!/bin/sh\n"})
        (self.target / "tool.sh").chmod(0o755)
        self.commit("dự án")
        before = self.tree()
        self.upgrade(framework(self.tmp, "moi", "1.1.0", **{".claude__skills__tdd__SKILL.md": "mới\n"}))
        self.assertIn("AGENTS.md.xtemplates-new", self.tree())
        self.commit("nâng khung")
        self.git("revert", "--no-edit", "HEAD")
        after = self.tree()
        self.assertEqual(sorted(after), sorted(before))
        self.assertEqual(
            [(rel, *map(oct, (before[rel][0], m))) for rel, (m, _) in after.items() if m != before[rel][0]], []
        )
        self.assertEqual(after, before)

    def test_git_hooks_live_outside_the_commit_so_a_revert_leaves_them(self) -> None:
        """Bản chép mới của hai dự án thật chưa có git hook: cài kèm hook rồi `git revert` thì các tệp hook này ở lại."""
        self.upgrade(self.old)
        self.commit("dự án")
        before = self.tree()
        hooks = {f"framework__templates__git-hooks__{name}": f"#!/bin/sh\n{install.GIT_HOOK_MARK}\n" for name in HOOKS}
        code, _, err = self.run_main(framework(self.tmp, "moi", "1.1.0", **hooks), "--with-github")
        self.assertEqual(code, 0, err)
        self.commit("nâng khung")
        self.git("revert", "--no-edit", "HEAD")
        self.assertEqual(self.tree(), before)
        left = sorted(p.name for p in (self.target / ".git/hooks").iterdir() if p.suffix != ".sample")
        self.assertEqual(left, sorted(HOOKS))
        report = (ROOT / "docs/ops/UPGRADE-REHEARSAL.md").read_text(encoding="utf-8")
        steps = "\n".join(summary._work(self.target, set()))
        for text in (report, steps):
            for name in HOOKS:
                self.assertIn(name, text)

    def test_manifest_left_at_0600_by_an_older_installer_becomes_readable(self) -> None:
        self.upgrade(self.old)
        paths = [self.target / name for name in (install.MANIFEST, install.MANIFEST_V2)]
        usual = [p.stat().st_mode & 0o777 for p in paths]
        for wanted, mode in ((usual, 0o600), ([0o640, 0o640], 0o640)):  # quyền khác 0600 là lựa chọn của dự án
            for path in paths:
                path.chmod(mode)
            self.upgrade(self.old)
            self.assertEqual([p.stat().st_mode & 0o777 for p in paths], wanted)
        self.assertNotEqual(usual, [0o600, 0o600])

    def test_reinstalling_the_old_framework_names_what_it_leaves_behind(self) -> None:
        self.upgrade(self.old)
        extra = {f".claude__skills__s{n}__SKILL.md": "mới\n" for n in range(7)}
        self.upgrade(framework(self.tmp, "moi", "1.1.0", **extra))
        err = self.upgrade(self.old)
        self.assertIn("7 tệp của bản đã cài trước (1.1.0) không có ở bản này, giữ nguyên trên đĩa", err)
        self.assertIn(".claude/skills/s0/SKILL.md", err)
        self.assertIn("và còn 2 tệp", err)
        self.assertIn("git revert", err)
        (self.target / ".claude/skills/s0/SKILL.md").unlink()
        self.assertNotIn("giữ nguyên trên đĩa", self.upgrade(self.old))  # đã báo một lần, manifest không còn ghi


CHANGELOG = """# Changelog

## [Unreleased]

- Chưa phát hành. **Dự án đích**: không được lấy.

## [1.2.0] - 2026-02-02

- **Guard chặn thêm PowerShell** (T-9, #1403; [ADR-0184](docs/adr/0184-x.md), xem `a#7`). **Dự án đích**: chạy lại `install.py` như #77 và @nhom/a, [ở đây](docs/x.md). Hết.
- Chỉ sửa trong repo khung.

## [1.1.0] - 2026-01-02

> **Dự án đích khi nâng từ 1.0.x:** chạy lại
> `install.py`.

## [1.0.0] - 2026-01-01

- Bản cũ. **Dự án đích**: không được lấy.
"""


class SummaryTest(RehearsalBase):
    """Thân PR nâng: hành vi đổi giữa hai bản, tệp phải gộp, việc của chủ dự án; luôn dưới trần."""

    def setUp(self) -> None:
        super().setUp()
        self.upgrade(self.old)
        write_tree(self.target, {"AGENTS.md": "# Luật của dự án\n", ".github/workflows/ci.yml": "name: riêng\n"})
        (self.target / STUB).unlink()
        self.commit("dự án")
        self.new = framework(self.tmp, "moi", "1.2.0", **{".github__workflows__pr-title.yml": "name: đổi\n"})
        write_tree(self.new, {"CHANGELOG.md": CHANGELOG})

    def body(self, limit: int = summary.BODY_MAX) -> str:
        self.upgrade(self.new)
        self.git("add", "-A")
        return summary.body(self.target, self.new, "1.0.0 (abc1234)", "v1.2.0", "Nâng khung lên 1.2.0.", limit)

    def test_body_names_behaviour_conflicts_and_owner_work(self) -> None:
        write_tree(self.target, {"BLUEPRINT.md": "# Blueprint\n"})
        text = self.body()
        self.assertTrue(text.startswith("Nâng khung lên 1.2.0.\n"))
        self.assertIn("1.0.0 → 1.2.0", text)
        behaviour = text.split("## Hành vi đổi")[1]
        self.assertIn(
            "- 1.2.0 · Guard chặn thêm PowerShell: Dự án đích: chạy lại `install.py` như PR 77 và `@nhom/a`, ở đây.",
            behaviour,
        )
        self.assertIn("- 1.1.0 · Dự án đích khi nâng từ 1.0.x: chạy lại `install.py`.", behaviour)
        self.assertNotIn("không được lấy", text)
        self.assertNotIn("#1403", text)  # số PR của khung sẽ thành liên kết sai ở repo của dự án
        merge = text.split("## Tệp phải gộp tay")[1].split("##")[0]
        self.assertIn("- `.github/workflows/ci.yml`", merge)
        self.assertIn("- `AGENTS.md`", merge)
        kept = text.split("## Tệp dự án đã sửa hoặc xoá, giữ nguyên")[1].split("##")[0]
        self.assertIn(f"- `{STUB}`: đã xoá, không chép lại", kept)
        work = text.split("## Việc phải làm")[1].split("##")[0]
        for step in ("*.xtemplates-new", "xt.py doctor", "compose --refresh", "git revert"):
            self.assertIn(step, work)
        self.assertIn("`.github/workflows/pr-title.yml`", text.split("## Tệp có hiệu lực ngay khi merge")[1])

    def test_customised_file_with_unchanged_template_is_listed_as_kept(self) -> None:
        skill = ".claude/skills/adr/SKILL.md"
        write_tree(self.target, {skill: "của dự án\n"})
        shutil.copy2(self.old / skill, self.new / skill)  # mẫu không đổi giữa hai bản
        text = self.body()
        self.assertIn(f"- `{skill}`: dự án đã sửa, mẫu không đổi", text)
        self.assertNotIn("compose --refresh", text)  # không có BLUEPRINT.md

    def test_body_stays_under_the_limit_and_says_what_was_cut(self) -> None:
        entries = "".join(f"- Mục {n} đổi. **Dự án đích**: việc {n} {'x' * 90}.\n" for n in range(400))
        write_tree(self.new, {"CHANGELOG.md": f"## [1.2.0]\n\n{entries}"})
        for limit in (summary.BODY_MAX, 1500, 300):
            text = self.body(limit)
            self.assertLessEqual(len(text), limit)
            self.assertIn("…", text)
        self.assertRegex(self.body(), r"… và còn \d+ mục, xem CHANGELOG của bản 1\.2\.0")

    def test_cut_entries_point_at_the_changelog_of_the_release(self) -> None:
        entries = "".join(f"- Mục {n} đổi. **Dự án đích**: việc {n} {'x' * 90}.\n" for n in range(400))
        write_tree(self.new, {"CHANGELOG.md": f"## [1.2.0]\n\n{entries}"})
        self.body()
        text = summary.body(self.target, self.new, "1.0.0", "v1.2.0", "x", repo="chu/khung")
        self.assertTrue(text.endswith(" https://github.com/chu/khung/blob/v1.2.0/CHANGELOG.md"), text[-200:])
        self.assertLessEqual(len(text), summary.BODY_MAX)

    def test_no_behaviour_entry_and_unreadable_changelog_are_said_out_loud(self) -> None:
        write_tree(self.new, {"CHANGELOG.md": "## [1.2.0]\n\n- Chỉ sửa trong khung.\n"})
        self.assertIn("Không có mục nào nhắc dự án đích", self.body())
        (self.new / "CHANGELOG.md").unlink()
        self.assertIn("Không đọc được CHANGELOG", self.body())
        write_tree(self.new, {"CHANGELOG.md": CHANGELOG})
        text = summary.body(self.target, self.new, "nhãn lạ", "v1.2.0", "x")
        self.assertIn("nhãn lạ → 1.2.0", text)
        self.assertIn("Không đọc được phiên bản đang cài", text)

    def test_nothing_to_merge_or_kept(self) -> None:
        clean = self.tmp / "sach"
        clean.mkdir()
        self.target = clean
        self.init_repo()
        self.upgrade(self.new)
        self.git("add", "-A")
        text = summary.body(clean, self.new, "1.0.0", "v1.2.0", "x")
        self.assertIn("Không có tệp nào phải gộp tay.", text)
        self.assertNotIn("giữ nguyên", text)

    def test_long_file_lists_are_counted_not_dumped(self) -> None:
        rows = [f"`tep-{n}`" for n in range(summary.LIST_MAX + 5)]
        shown = summary.listed(rows)
        self.assertEqual(len(shown), summary.LIST_MAX + 1)
        self.assertEqual(shown[-1], "- … và còn 5 tệp")

    def test_long_text_is_cut_without_breaking_code_spans(self) -> None:
        self.assertEqual(summary._cut("abc", 3), "abc")
        self.assertEqual(summary._cut("một `lệnh dài` nữa", 12), "một `lệnh`…")
        self.assertEqual(summary._cut("một hai `x`", 10), "một hai…")
        self.assertEqual(
            summary.behaviour("## [1.1.0]\n- a. Dự án đích: không phải làm gì.\n", (1, 0, 0), (1, 1, 0)), []
        )

    def test_malformed_manifest_does_not_break_the_body(self) -> None:
        self.upgrade(self.new)
        path = self.target / ".xtemplates/manifest.json"
        doc: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(doc | {"files": ["x"], "codex_files": {"a": 1}}), encoding="utf-8")
        self.git("add", "-A")
        self.assertNotIn("dự án đã sửa, mẫu không đổi", summary.body(self.target, self.new, "1.0.0", "v1.2.0", "x"))


class Crash(BaseException):
    """Tiến trình chết: không phải `Exception` nên engine không có cơ hội tự dọn."""


class TransactionBase(RehearsalBase):
    """Dự án đã cài bản N kèm gói, đã sửa starter, managed; bản N+1 thêm, đổi, bỏ tệp và cả thư mục."""

    def setUp(self) -> None:
        super().setUp()
        self.old = framework(self.tmp, "ban-n", "1.0.0", **{"framework__bo__cu.md": "bỏ ở bản sau\n"})
        self.new = framework(
            self.tmp, "moi", "1.1.0", **{"framework__them__moi.md": "thêm\n", ".claude__skills__tdd__SKILL.md": "mới\n"}
        )
        managed = self.new / install.PACKS_DIR / "demo" / "managed"
        write_tree(managed, {"scripts/check.sh": "#!/bin/sh\necho v2\n", "ops/policy.json": '{"v": 2}\n'})
        self.upgrade(self.old, "--pack", "demo")
        write_tree(self.target, {"src/app.ts": "mã của dự án\n", "ops/policy.json": '{"của": "dự án"}\n'})
        (self.target / ".xtemplates/framework/templates").chmod(0o700)
        write_tree(self.target, {"sub/.git": "gitdir: ../x\n"})  # submodule: `.git` là tệp
        (self.target / ".git/info/exclude").unlink(missing_ok=True)
        self.git("add", "-A", ":!sub")
        self.git("commit", "-qm", "dự án")
        self.plan_file = self.tmp / "plan.json"
        self.pristine = self.tmp / "goc"
        shutil.copytree(self.target, self.pristine, symlinks=True)

    OPTIONS = ("--with-github", "--no-git-hooks", "--pack", "demo")

    def call(self, src: Path, *args: str, code: int = 0) -> dict[str, Any]:
        got, out, err = self.run_main(src, *args)
        self.assertEqual(got, code, out + err)
        result: dict[str, Any] = json.loads(out)
        return result

    def write_plan(self, *extra: str) -> dict[str, Any]:
        self.call(self.new, *(extra or self.OPTIONS), "--write-plan", str(self.plan_file))
        plan: dict[str, Any] = json.loads(self.plan_file.read_text(encoding="utf-8"))
        return plan

    def apply(self, code: int = 0, src: Path | None = None) -> dict[str, Any]:
        return self.call(src or self.new, "--apply-plan", str(self.plan_file), code=code)

    def recover(self, code: int = 0) -> dict[str, Any]:
        return self.call(self.new, "--recover", code=code)

    def snapshot(self) -> dict[str, Any]:
        return txn.tree(self.target)

    def receipts(self) -> list[dict[str, Any]]:
        return [json.loads(p.read_text()) for p in sorted((self.target / txn.STATE / "receipts").glob("*.json"))]

    def refused(self, reason: str, *paths: str, src: Path | None = None) -> dict[str, Any]:
        """Dừng trước lần ghi đầu tiên vào tệp dự án."""
        before = self.snapshot()
        result = self.apply(code=2, src=src)
        self.assertEqual((result["state"], result["reason"]), ("refused", reason), result)
        for path in paths:
            self.assertIn(path, result["paths"])
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(txn.pending(self.target))
        return result


class PlanTest(TransactionBase):
    def test_ins_01_two_dry_runs_give_one_digest_and_leave_the_tree_alone(self) -> None:
        index = (self.target / ".git/index").read_bytes()
        before = self.snapshot()
        first, second = self.write_plan(), self.write_plan()
        self.assertEqual(first, second)
        self.assertEqual(first["plan_digest"], txn.digest(first))
        self.assertEqual((self.snapshot(), (self.target / ".git/index").read_bytes()), (before, index))
        self.assertFalse((self.target / txn.STATE).exists())
        self.assertEqual(self.plan(self.new)["schema"], 1)  # `--plan` cũ giữ nguyên
        self.assertEqual({op["kind"] for op in first["operations"]}, set(txn.ORDER))
        self.assertEqual(first["target"]["git_state"], "commit")
        self.assertEqual(first["source"]["pack_version"], "1.1.0")

    def test_operations_are_ordered_and_name_their_owner(self) -> None:
        ops = self.write_plan()["operations"]
        seen: set[str] = set()
        for op in ops:
            self.assertLessEqual(set(op["depends_on"]), seen, op)
            seen.add(op["id"])
        owner = {op["path"]: op["ownership"] for op in ops}
        for path, name in {
            ".xtemplates/framework/them/moi.md": "framework",
            ".xtemplates/manifest.json": "manifest",
            "scripts/check.sh": "managed",
            "ops/policy.json.xtemplates-new": "proposal",
            "src/app.ts": "starter",
            ".claude/skills/tdd/SKILL.md": "harness",
            "AGENTS.md": "project",
        }.items():
            self.assertEqual(owner[path], name, path)
        writes = [op["ownership"] for op in ops if op["kind"] in ("create", "replace", "propose")]
        self.assertEqual(writes[-2:], ["manifest", "manifest"])

    def test_effects_that_cannot_be_journalled_are_refused_with_a_reason(self) -> None:
        inside = str(self.target / "plan.json")
        for args, said in (
            ((*self.OPTIONS, "--stage-init", "--write-plan", str(self.plan_file)), "--stage-init"),
            (("--write-plan", str(self.plan_file)), "--no-git-hooks"),
            ((*self.OPTIONS, "--write-plan", inside), "ngoài dự án"),
        ):
            result = self.call(self.new, *args, code=2)
            self.assertEqual(result["state"], "refused")
            self.assertIn(said, result["detail"])
        self.assertFalse(self.plan_file.exists())
        write_tree(self.target, {"apps/web/x": ""})
        root, self.target = self.target, self.target / "apps/web"
        self.assertIn(
            str(root), self.call(self.new, "--no-git-hooks", "--write-plan", str(self.plan_file), code=2)["detail"]
        )
        self.target = self.tmp / "khong-co"
        self.assertEqual(self.recover(code=2)["reason"], "UNSUPPORTED")
        with mock.patch.object(txn.sys, "platform", "darwin"):
            self.assertIn("Linux", self.recover(code=2)["detail"])

    def test_flags_of_different_modes_do_not_mix(self) -> None:
        for args, said in (
            (("--apply-plan", "p", "--pack", "demo"), "--apply-plan không đi cùng --pack"),
            (("--recover", "--with-github"), "--recover không đi cùng --with-github"),
            (("--write-plan", "p", "--plan"), "--write-plan không đi cùng --plan"),
            (("--write-plan", "p", "--recover"), "không đi cùng"),
            (("--apply-plan", "", "--plan"), "--apply-plan không đi cùng --plan"),
            (("--sync-codex", "--recover"), "--sync-codex không đi cùng --recover"),
        ):
            code, out, err = self.run_main(self.new, *args)
            self.assertEqual((code, out), (2, ""))
            self.assertIn(said, err)

    def test_help_shows_examples_that_parse(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit):
            install.main(["--help"])
        seen: list[Any] = []
        with mock.patch.object(install, "dispatch", side_effect=lambda args: seen.append(args) or 0):
            for tail in xt_help_examples.INSTALL_EXAMPLES:
                shown = f"  python3 scripts/install.py {tail}\n"
                self.assertIn(shown, out.getvalue().split("\npositional arguments:")[0])  # ví dụ đứng trước cờ
                self.assertEqual(install.main(shlex.split(tail)), 0)
        for args in seen:
            self.assertIsNone(txn.flags_error(args) if args.write_plan or args.apply_plan or args.recover else None)
        self.assertEqual([bool(a.recover) for a in seen], [False, False, False, False, False, True])

    def test_unusable_plans_are_refused(self) -> None:
        good = self.write_plan()

        def signed(**change: Any) -> str:
            doc = good | change
            return json.dumps(doc | {"plan_digest": txn.digest(doc)})

        op = good["operations"][0]
        texts = (
            *("{", "[]", '{"a": 1, "a": 2}', '{"a": 1.5}', '{"a": NaN}', "[" * 100_000),
            json.dumps(good | {"schema": 1}),
            json.dumps(good | {"operations": []}),
            signed(options={}),
            signed(options=good["options"] | {"label": 3}),
            signed(target={}),
            signed(source=[]),
            signed(operations=None),
            signed(operations=[op | {"path": "../x"}]),
            signed(operations=[op | {"path": "/x"}]),
        )
        for text in texts:
            self.plan_file.write_text(text, encoding="utf-8")
            self.assertEqual(self.apply(code=2)["reason"], "INVALID_PLAN", text[:80])
        self.plan_file.write_text(signed(options=good["options"] | {"preset": "la"}), encoding="utf-8")
        self.assertIn("preset lạ", self.refused("UNSUPPORTED")["detail"])
        self.plan_file.write_text(signed(options=good["options"] | {"pack": "la"}), encoding="utf-8")
        self.assertIn("không biết gói", self.refused("UNSUPPORTED")["detail"])


class StaleTest(TransactionBase):
    """INS-02: mỗi thay đổi sau khi lập kế hoạch đều làm apply dừng trước lần ghi đầu."""

    def setUp(self) -> None:
        super().setUp()
        self.plan_doc = self.write_plan()

    def test_head_content_mode_and_new_file(self) -> None:
        self.git("commit", "-q", "--allow-empty", "-m", "commit khác")
        self.refused("STALE_PLAN", "HEAD")
        self.git("update-ref", "HEAD", "HEAD~1")
        guide = self.target / "AGENTS.md"
        kept = guide.read_bytes()
        guide.write_text("sửa sau khi lập kế hoạch\n", encoding="utf-8")
        self.refused("STALE_PLAN", "AGENTS.md")
        guide.write_bytes(kept)
        guide.chmod(0o600)
        self.refused("STALE_PLAN", "AGENTS.md")
        guide.chmod(0o644)
        write_tree(self.target, {".claude/skills/tdd/SKILL.md": "của dự án\n"})
        self.refused("STALE_PLAN", ".claude/skills/tdd/SKILL.md")

    def test_other_project_changed_source_or_provenance(self) -> None:
        here, self.target = self.target, self.tmp / "ban-khac"
        shutil.copytree(here, self.target)
        self.refused("STALE_PLAN", ".")
        self.target = here
        hook = self.new / "framework/x.md"
        kept = hook.read_bytes()
        hook.write_text("nguồn bị đổi\n", encoding="utf-8")
        self.refused("SOURCE_MISMATCH")
        hook.write_bytes(kept)
        write_tree(self.new, {"framework/__pycache__/x.pyc": "rác"})  # bytecode không phải nguồn
        with mock.patch.object(install.distribution(), "install_source", return_value={"untagged": "khác"}):
            self.refused("SOURCE_MISMATCH")
        self.assertEqual(self.apply()["state"], "committed")

    def test_pending_transaction_takes_priority_over_foreign_plan(self) -> None:
        foreign_plan = self.plan_file
        self.target = self.tmp / "ban-khac"
        shutil.copytree(self.pristine, self.target, symlinks=True)
        self.plan_file = self.tmp / "plan-khac.json"
        self.write_plan()
        with mock.patch.object(txn.Transaction, "activate", side_effect=Crash), self.assertRaises(Crash):
            self.apply()
        self.assertTrue(txn.pending(self.target))
        self.plan_file = foreign_plan
        result = self.apply(code=1)
        self.assertEqual(result["reason"], "RECOVERY_REQUIRED")
        self.assertTrue(txn.pending(self.target))
        self.recover()
        self.refused("STALE_PLAN", ".")

    def test_receipt_only_confirms_a_retry_at_the_planned_root(self) -> None:
        committed = self.apply()
        self.assertEqual(committed["state"], "committed")
        self.assertEqual(self.apply(), committed)
        receipts = self.receipts()
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["transaction_id"], committed["transaction_id"])

        here, self.target = self.target, self.tmp / "ban-da-cai"
        shutil.copytree(here, self.target, symlinks=True)
        self.refused("STALE_PLAN", ".")
        self.assertEqual(self.receipts(), receipts)

    def test_plan_edited_by_hand_or_input_outside_the_plan_changed(self) -> None:
        write_tree(self.target, {".claude/commands/adr.md": "lệnh riêng che skill\n"})
        self.refused("OWNERSHIP_CONFLICT", ".claude/skills/adr/SKILL.md")
        shutil.rmtree(self.target / ".claude/commands")
        ops = [op for op in self.plan_doc["operations"] if op["path"] != "src/app.ts"]  # bỏ lời hứa giữ starter
        doc = self.plan_doc | {"operations": ops}
        self.plan_file.write_text(json.dumps(doc | {"plan_digest": txn.digest(doc)}), encoding="utf-8")
        self.refused("OWNERSHIP_CONFLICT", "src/app.ts")

    def test_file_changed_while_backing_up_or_activating(self) -> None:
        real_open, real_do = txn.open_transaction, txn.Transaction._do

        def edited_first(target: Path, plan: dict[str, Any], shadow: Path) -> txn.Transaction:
            (target / "AGENTS.md").write_text("sửa đúng lúc sao lưu\n", encoding="utf-8")
            return real_open(target, plan, shadow)

        with mock.patch.object(txn, "open_transaction", edited_first):
            result = self.apply(code=2)
        self.assertEqual((result["state"], result["reason"]), ("refused", "STALE_PLAN"))
        self.assertEqual(self.read("AGENTS.md"), "sửa đúng lúc sao lưu\n")
        write_tree(self.target, {"AGENTS.md": (self.pristine / "AGENTS.md").read_text(encoding="utf-8")})
        before = self.snapshot()

        def edited_later(self_: txn.Transaction, op: dict[str, Any], path: Path) -> None:
            real_do(self_, op, path)
            (self_.target / "AGENTS.md").write_text("sửa đúng lúc áp dụng\n", encoding="utf-8")

        with mock.patch.object(txn.Transaction, "_do", edited_later):
            result = self.apply(code=2)
        self.assertEqual((result["state"], result["reason"]), ("restored", "STALE_PLAN"), result)
        self.assertEqual(self.read("AGENTS.md"), "sửa đúng lúc áp dụng\n")
        after = self.snapshot()
        self.assertEqual({rel for rel in {*before, *after} if before.get(rel) != after.get(rel)}, {"AGENTS.md"})


class RecoverTest(TransactionBase):
    """INS-03 và INS-04: chết ở từng ranh giới ghi bền, phục hồi nhiều lần, không mất nội dung của người dùng."""

    def setUp(self) -> None:
        super().setUp()
        self.plan_doc = self.write_plan()
        self.before = self.snapshot()
        self.shadow = self.tmp / "cay-moi"
        with txn.derived(self.framework_module(), self.target, self.plan_doc["options"]) as (_, shadow, _):
            shutil.copytree(shadow, self.shadow, symlinks=True)
        self.after = txn.tree(self.shadow)

        @contextlib.contextmanager
        def cached(*_: object) -> Iterator[tuple[dict[str, Any], Path, str]]:
            yield (
                self.plan_doc,
                self.shadow,
                "",
            )  # cây cài thử không đổi giữa các lần, khỏi chạy lại bộ cài mỗi điểm chết

        self.enterContext(mock.patch.object(txn, "derived", cached))

    def framework_module(self) -> Any:
        self.enterContext(mock.patch.object(install, "SRC", self.new))
        return install

    def reset(self) -> None:
        shutil.rmtree(self.target)
        shutil.copytree(self.pristine, self.target, symlinks=True)

    @contextlib.contextmanager
    def crash_at(self, point: int) -> Iterator[list[int]]:
        """Chết ngay TRƯỚC lần thứ `point` của một lời gọi đổi đĩa hoặc ghi bền."""
        count = [0]

        def wrap(real: Any) -> Any:
            def call(*args: Any, **kw: Any) -> Any:
                count[0] += 1
                if count[0] == point:
                    raise Crash
                return real(*args, **kw)

            return call

        with contextlib.ExitStack() as stack:
            for name in ("fsync", "rename", "replace", "unlink", "rmdir", "chmod"):
                stack.enter_context(mock.patch.object(os, name, wrap(getattr(os, name))))
            yield count

    def crashed_apply(self, point: int) -> bool:
        with self.crash_at(point):
            try:
                self.apply()
            except Crash:
                return True
        return False

    def test_ins_03_crash_at_every_boundary_then_recover_repeatedly(self) -> None:
        outcomes: set[str] = set()
        point = 0
        crashed = True
        while crashed:
            point += 1
            self.reset()
            if self.crashed_apply(point):
                outcomes.add(self.recover()["state"])
                self.assertIn(self.snapshot(), (self.before, self.after), point)
            self.reset()
            crashed = self.crashed_apply(point)
            if txn.pending(self.target):
                self.assertEqual(self.apply(code=1)["reason"], "RECOVERY_REQUIRED")
            attempt = 0
            again = crashed
            state = ""
            while again:  # chính lệnh recover cũng bị giết ở từng ranh giới của nó
                attempt += 1
                with self.crash_at(attempt):
                    try:
                        state = self.recover()["state"]
                        again = False
                    except Crash:
                        continue
            self.assertIn(state, ("", "clean", "restored", "committed"))
            self.assertEqual(self.recover()["state"], "clean")
            now = self.snapshot()
            self.assertIn(now, (self.before, self.after), point)
            self.assertEqual(len(self.receipts()), int(now == self.after), point)
            self.assertEqual(
                sorted(p.name for p in (self.target / txn.STATE).iterdir() if p.name != "receipts"), [".gitignore"]
            )
        self.assertGreater(point, 60)
        self.assertEqual(outcomes, {"clean", "restored", "committed"})
        self.assertEqual(self.snapshot(), self.after)
        receipt = self.receipts()[0]
        self.assertEqual(receipt["plan_digest"], self.plan_doc["plan_digest"])
        self.assertEqual(self.apply()["transaction_id"], receipt["transaction_id"])  # gọi lại: một hiệu ứng
        self.assertEqual(len(self.receipts()), 1)
        self.assertEqual(self.git("status", "--short", txn.STATE), "")

    def interrupted(self, op_path: str) -> None:
        """Chết ngay sau khi `op_path` vừa được đổi."""
        real = txn.Transaction._do

        def die_after(self_: txn.Transaction, op: dict[str, Any], path: Path) -> None:
            real(self_, op, path)
            if op["path"] == op_path:
                raise Crash

        with mock.patch.object(txn.Transaction, "_do", die_after), self.assertRaises(Crash):
            self.apply()

    def test_ins_04_edits_made_before_recovery_are_kept_and_named(self) -> None:
        self.interrupted(".xtemplates/manifest.json")
        write_tree(self.target, {"scripts/check.sh": "sửa lúc chờ phục hồi\n"})
        write_tree(self.target, {".xtemplates/framework/them/ghi-chu.md": "của người dùng\n"})
        middle = self.snapshot()
        for _ in range(2):
            result = self.recover(code=1)
            self.assertEqual((result["state"], result["reason"]), ("recovery_required", "MANUAL_CONFLICT"))
            self.assertEqual(result["paths"], [".xtemplates/framework/them/ghi-chu.md", "scripts/check.sh"])
            self.assertEqual(self.snapshot(), middle)  # có xung đột thì chưa trả tệp nào
        code, _, err = self.run_main(self.new, *self.OPTIONS)  # đường cài mặc định cũng không chen vào
        self.assertEqual(code, 2)
        self.assertIn("--recover", err)
        self.assertEqual(
            self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=1)["reason"],
            "RECOVERY_REQUIRED",
        )
        (self.target / ".xtemplates/framework/them/ghi-chu.md").rename(self.tmp / "ghi-chu.md")
        shutil.copy2(self.pristine / "scripts/check.sh", self.target / "scripts/check.sh")
        self.assertEqual(self.recover()["state"], "restored")
        self.assertEqual(self.snapshot(), self.before)

    def test_ins_04_upgrade_respects_ownership(self) -> None:
        self.assertEqual(self.apply()["state"], "committed")
        self.assertEqual(self.read("src/app.ts"), "mã của dự án\n")
        self.assertEqual(self.read("ops/policy.json"), '{"của": "dự án"}\n')
        self.assertEqual(self.read("ops/policy.json.xtemplates-new"), '{"v": 2}\n')
        self.assertIn("v2", self.read("scripts/check.sh"))
        self.assertFalse((self.target / ".xtemplates/framework/bo").exists())
        self.assertEqual(self.snapshot(), self.after)
        write_tree(self.target, {"AGENTS.md": "sửa sau khi cài\n"})  # biên nhận chỉ có giá trị khi cây còn nguyên
        self.refused("STALE_PLAN", "AGENTS.md")

    def test_ins_04_edit_after_the_conflict_check_is_kept(self) -> None:
        """Người dùng sửa đúng lúc phục hồi đang chạy: giữ bản đó, dừng, để nguyên bản sao lưu; sửa xong chạy tiếp được."""
        real, copy = txn.Transaction.conflicts, txn.copy_entry
        check = self.target / "scripts/check.sh"
        note = self.target / ".xtemplates/framework/them/ghi-chu.md"

        def edited_after_check(self_: txn.Transaction, started: set[str]) -> list[str]:
            found = real(self_, started)
            path.write_text("USER EDIT\n", encoding="utf-8")
            return found

        def edited_while_preparing(src: Path, dst: Path) -> None:
            copy(src, dst)
            if dst.name == "undo" and src.read_bytes() == (self.pristine / "scripts/check.sh").read_bytes():
                path.write_text("USER EDIT\n", encoding="utf-8")

        for path, where, how in (
            (check, txn.Transaction, ("conflicts", edited_after_check)),
            (note, txn.Transaction, ("conflicts", edited_after_check)),
            (check, txn, ("copy_entry", edited_while_preparing)),
        ):
            with self.subTest(path=path.name, how=how[0]):
                self.reset()
                self.interrupted(".xtemplates/manifest.json")
                with mock.patch.object(where, *how):
                    result = self.recover(code=1)
                self.assertEqual((result["state"], result["reason"]), ("recovery_required", "MANUAL_CONFLICT"), result)
                self.assertEqual(result["paths"], [path.relative_to(self.target).as_posix()])
                self.assertEqual(path.read_text(encoding="utf-8"), "USER EDIT\n")
                self.assertTrue(txn.pending(self.target))
                path.unlink()
                if path == check:
                    shutil.copy2(self.pristine / "scripts/check.sh", check)
                self.assertEqual(self.recover()["state"], "restored")
                self.assertEqual(self.snapshot(), self.before)

    def test_folder_swapped_for_a_link_while_running_is_not_followed(self) -> None:
        """Thư mục cha thành liên kết giữa chừng, nội dung sau liên kết giống hệt: vẫn không ghi qua nó."""
        folder, away = self.target / "scripts", self.tmp / "scripts-ngoai"
        real, note = txn.Transaction.conflicts, txn.Transaction.note
        seen: list[dict[str, Any]] = []
        step = next(op["id"] for op in self.plan_doc["operations"] if op["path"] == "scripts/check.sh")

        def swap() -> None:
            folder.rename(away)
            folder.symlink_to(away)
            seen.append(txn.tree(away))

        def swapped_after_check(self_: txn.Transaction, started: set[str]) -> list[str]:
            found = real(self_, started)
            swap()
            return found

        def swapped_before_write(self_: txn.Transaction, **entry: str) -> None:
            note(self_, **entry)
            if entry.get("intent") == step:
                swap()

        self.interrupted("scripts/check.sh")
        with mock.patch.object(txn.Transaction, "conflicts", swapped_after_check):
            result = self.recover(code=1)
        self.assertEqual((result["reason"], result["paths"]), ("MANUAL_CONFLICT", ["scripts/check.sh"]))
        self.assertEqual(txn.tree(away), seen.pop())
        self.assertIn("thư mục thật", self.recover(code=2)["detail"])
        folder.unlink()
        away.rename(folder)
        self.assertEqual(self.recover()["state"], "restored")
        self.assertEqual(self.snapshot(), self.before)
        with mock.patch.object(txn.Transaction, "note", swapped_before_write):
            result = self.apply(code=2)
        self.assertEqual((result["state"], result["reason"]), ("restored", "STALE_PLAN"), result)
        self.assertEqual(txn.tree(away), seen.pop())

    def test_edit_during_the_automatic_rollback_is_kept(self) -> None:
        real_do, real = txn.Transaction._do, txn.Transaction.conflicts

        def fail(self_: txn.Transaction, op: dict[str, Any], path: Path) -> None:
            if op["path"] == ".xtemplates/manifest.json":
                raise OSError(errno.ENOSPC, "hết đĩa")
            real_do(self_, op, path)

        def edited(self_: txn.Transaction, started: set[str]) -> list[str]:
            found = real(self_, started)
            write_tree(self.target, {"scripts/check.sh": "USER EDIT\n"})
            return found

        with mock.patch.object(txn.Transaction, "_do", fail), mock.patch.object(txn.Transaction, "conflicts", edited):
            result = self.apply(code=1)
        self.assertEqual((result["reason"], result["paths"]), ("MANUAL_CONFLICT", ["scripts/check.sh"]))
        self.assertEqual(self.read("scripts/check.sh"), "USER EDIT\n")

    def test_torn_journal_line_and_a_second_interruption(self) -> None:
        """Dòng cuối ghi dở (đĩa đầy, mất điện) rồi lần phục hồi cũng đứt: lần sau vẫn đọc được journal."""
        self.interrupted("scripts/check.sh")
        journal = self.target / txn.STATE / "active/journal.jsonl"
        with journal.open("ab") as handle:
            handle.write(b'{"inten')
        with mock.patch.object(txn.Transaction, "_undo", side_effect=OSError(errno.ENOSPC, "hết đĩa")):
            result = self.recover(code=1)
        self.assertEqual((result["state"], result["reason"]), ("recovery_required", "IO_ERROR"))
        for line in journal.read_bytes().splitlines():
            json.loads(line)
        self.assertEqual(self.recover()["state"], "restored")
        self.assertEqual(self.snapshot(), self.before)

    def test_spare_left_by_an_interrupted_undo_does_not_block_the_next_one(self) -> None:
        for make in (Path.mkdir, Path.touch, lambda path: path.symlink_to(self.pristine)):
            self.reset()
            self.interrupted(".xtemplates/manifest.json")
            make(self.target / txn.STATE / "active/undo")
            self.assertEqual(self.recover()["state"], "restored")
            self.assertEqual(self.snapshot(), self.before)
        self.reset()
        self.assertEqual(self.apply()["state"], "committed")

    def test_kept_file_edited_while_applying_is_a_stale_plan_not_a_success(self) -> None:
        self.assertIn(("src/app.ts", "keep"), [(op["path"], op["kind"]) for op in self.plan_doc["operations"]])
        real = txn.Transaction._do

        def edited(self_: txn.Transaction, op: dict[str, Any], path: Path) -> None:
            real(self_, op, path)
            write_tree(self.target, {"src/app.ts": "sửa đúng lúc áp dụng\n"})

        with mock.patch.object(txn.Transaction, "_do", edited):
            result = self.apply(code=2)
        self.assertEqual((result["state"], result["reason"]), ("restored", "STALE_PLAN"), result)
        self.assertEqual(result["paths"], ["src/app.ts"])
        self.assertEqual((self.read("src/app.ts"), self.receipts()), ("sửa đúng lúc áp dụng\n", []))

    def test_damaged_backup_is_never_used(self) -> None:
        self.interrupted("scripts/check.sh")
        op = next(op for op in self.plan_doc["operations"] if op["path"] == "scripts/check.sh")
        saved = self.target / txn.STATE / "active/backup" / op["id"]
        saved.write_text("hỏng", encoding="utf-8")
        self.assertIn("không còn nguyên vẹn", self.recover(code=1)["detail"])
        self.assertIn("v2", self.read("scripts/check.sh"))

    def test_write_error_rolls_back_and_a_second_one_asks_for_recovery(self) -> None:
        full = OSError(errno.ENOSPC, "hết đĩa", "AGENTS.md")
        real = txn.Transaction._do

        def fail(self_: txn.Transaction, op: dict[str, Any], path: Path) -> None:
            if op["path"] == "AGENTS.md":
                raise full
            real(self_, op, path)

        with mock.patch.object(txn.Transaction, "_do", fail):
            result = self.apply(code=1)
            self.assertEqual(
                (result["state"], result["reason"], result["paths"]), ("restored", "IO_ERROR", ["AGENTS.md"])
            )
            self.assertEqual(self.snapshot(), self.before)
            with mock.patch.object(txn.Transaction, "_undo", side_effect=OSError("đĩa hỏng")):
                result = self.apply(code=1)
        self.assertEqual((result["state"], result["reason"], result["paths"]), ("recovery_required", "IO_ERROR", []))
        self.assertEqual(self.recover()["state"], "restored")
        self.assertEqual(self.snapshot(), self.before)

    def test_edit_during_final_check_blocks_the_receipt(self) -> None:
        real = txn.Transaction.changed_after

        def edited(self_: txn.Transaction) -> list[str]:
            (self_.target / "AGENTS.md").write_text("sửa ở bước kiểm cuối\n", encoding="utf-8")
            return real(self_)

        with mock.patch.object(txn.Transaction, "changed_after", edited):
            result = self.apply(code=1)
        self.assertEqual(
            (result["state"], result["reason"], result["paths"]),
            ("recovery_required", "MANUAL_CONFLICT", ["AGENTS.md"]),
        )
        self.assertEqual(self.receipts(), [])
        self.assertEqual(self.read("AGENTS.md"), "sửa ở bước kiểm cuối\n")


class EngineEdgeTest(TransactionBase):
    def test_symlinks_special_files_and_outer_repo(self) -> None:
        """Liên kết ở chỗ khung sắp ghi được thay và trả lại đúng; FIFO của dự án không bị đụng; thư mục không phải git."""
        shutil.rmtree(self.target / ".git")
        label = self.target / ".xtemplates/VERSION"
        label.unlink()
        label.symlink_to("README.md")
        os.mkfifo(self.target / "ong")
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("GIT_CEILING_DIRECTORIES", None)
        plan = self.write_plan("--no-git-hooks")
        self.assertEqual((plan["target"]["git_state"], plan["target"]["head"]), ("not_git", None))
        self.assertNotIn("GIT_CEILING_DIRECTORIES", os.environ)
        before = self.snapshot()
        with mock.patch.object(txn.Transaction, "commit", side_effect=OSError("mất điện")):
            self.assertEqual(self.apply(code=1)["state"], "recovery_required")
        self.assertFalse(label.is_symlink())
        write_tree(self.target, {"AGENTS.md": (self.pristine / "AGENTS.md").read_text(encoding="utf-8")})
        self.assertEqual(self.recover()["state"], "restored")  # một tệp về bản cũ: không đủ điều kiện hoàn tất
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(os.readlink(label), "README.md")

    def test_unborn_branch_and_private_ignore_file(self) -> None:
        self.target = self.tmp / "rong"
        self.target.mkdir()
        self.init_repo()
        (self.target / ".git/info").mkdir(exist_ok=True)
        (self.target / ".git/info/exclude").write_text(".autopilot/\n.claude/settings.local.json\n", encoding="utf-8")
        plan = self.write_plan("--no-git-hooks")
        self.assertEqual((plan["target"]["git_state"], plan["target"]["head"]), ("unborn", None))
        self.assertIsNone(plan["target"]["manifest_before_sha256"])
        self.assertEqual(self.apply()["state"], "committed")
        twin = self.tmp / "doi-chung"
        shutil.copytree(self.target / ".git", twin / ".git")
        mine, self.target = self.snapshot(), twin
        self.upgrade_plain()
        self.assertEqual(mine, self.snapshot())

    def upgrade_plain(self) -> None:
        code, _, err = self.run_main(self.new, "--no-git-hooks")
        self.assertEqual(code, 0, err)

    def test_changes_the_journal_cannot_hold(self) -> None:
        file, folder = txn.look(self.target / "AGENTS.md"), txn.look(self.target / ".claude")
        for rel, before, after in (("a", file, folder), ("a", folder, file), ("node_modules/a", None, file)):
            with self.assertRaises(txn.Stop) as caught:
                txn._kind(rel, before, after)
            self.assertEqual((caught.exception.reason, caught.exception.paths), ("UNSUPPORTED", [rel]))
        os_lstat = Path.lstat

        def other_disk(path: Path) -> Any:
            info = os_lstat(path)
            return (
                mock.Mock(wraps=info, st_dev=-1, st_mode=info.st_mode)
                if path == self.target / ".claude/skills"
                else info
            )

        with mock.patch.object(Path, "lstat", other_disk):
            result = self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=2)
        self.assertIn("hệ tệp khác", result["detail"])

    def test_target_that_cannot_be_copied_or_installed(self) -> None:
        with mock.patch.object(txn.subprocess, "run", return_value=mock.Mock(returncode=1, stdout="", stderr="hỏng")):
            result = self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=2)
            self.assertIn("git không đọc được repo", result["detail"])
        with mock.patch.object(install, "git_rev_parse", return_value=str(self.target)):
            shutil.rmtree(self.target / ".git")
            result = self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=1)
        self.assertIn("không chép được repo git", result["detail"])
        with mock.patch.object(install, "install", return_value=2):
            result = self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=2)
        self.assertEqual(result["reason"], "UNSUPPORTED")


class NestedProjectTest(TransactionBase):
    """Dự án con, worktree và submodule nằm trong đích là của người khác: không chép, không so, không xoá."""

    INNER = {
        "packages/con/.xt-install/active/journal.jsonl": '{"state":"prepared"}\n',
        "packages/con/.xt-install/active/backup/op-0001": "bản sao lưu duy nhất\n",
    }

    def test_unfinished_transaction_of_a_nested_project_survives(self) -> None:
        write_tree(self.target, self.INNER)
        plan = self.write_plan()
        self.assertEqual([op["path"] for op in plan["operations"] if txn.STATE in op["path"]], [])
        self.assertEqual(self.apply()["state"], "committed")
        for rel, text in self.INNER.items():
            self.assertEqual(self.read(rel), text)

    def test_nested_repositories_are_neither_copied_nor_planned(self) -> None:
        worktree = ".claude/worktrees/a"
        write_tree(self.target, {f"{worktree}/.git": "gitdir: ../x\n", f"{worktree}/du-lieu.bin": "x" * 5000})
        seen: list[bool] = []
        real = txn._run_installer

        def look_inside(installer: Any, shadow: Path, *rest: Any) -> Any:
            seen.append(any((shadow / worktree).iterdir()))
            return real(installer, shadow, *rest)

        with mock.patch.object(txn, "_run_installer", look_inside):
            plan = self.write_plan()
        self.assertEqual(seen, [False])
        self.assertEqual([op["path"] for op in plan["operations"] if op["path"].startswith(worktree)], [])
        self.assertEqual(self.apply()["state"], "committed")
        self.assertEqual(self.read(f"{worktree}/du-lieu.bin"), "x" * 5000)

    def test_writing_into_a_nested_repository_or_an_untracked_folder_is_refused(self) -> None:
        def planned() -> dict[str, Any]:
            return self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=2)

        write_tree(self.target, {".claude/skills/.git": "gitdir: ../x\n"})  # skill của dự án là một submodule
        result = planned()
        self.assertEqual((result["reason"], result["paths"][0][:15]), ("UNSUPPORTED", ".claude/skills/"))
        (self.target / ".claude/skills/.git").unlink()
        write_tree(self.new, {"framework/node_modules/x/a.js": "của khung\n"})
        result = planned()
        self.assertEqual(result["reason"], "UNSUPPORTED")
        self.assertIn("node_modules", result["paths"][0])

    def test_target_that_is_itself_a_worktree(self) -> None:
        """Dự án chính có worktree đang nâng dở: nâng dự án chính không đụng worktree, worktree vẫn phục hồi được."""
        main, side = self.target, self.target / ".claude/worktrees/a"
        self.git("worktree", "add", "-q", str(side), "-b", "phu")
        self.target = side
        self.write_plan()
        before = self.snapshot()
        with mock.patch.object(txn.Transaction, "settle", side_effect=OSError("mất điện")):
            self.assertEqual(self.apply(code=1)["state"], "recovery_required")
        middle = self.snapshot()
        self.assertNotEqual(middle, before)
        self.target = main
        self.write_plan()
        self.assertEqual(self.apply()["state"], "committed")
        self.target = side
        self.assertEqual(self.snapshot(), middle)
        self.assertEqual(self.recover()["state"], "committed")  # journal đã tới bước kiểm nên hoàn tất
        self.assertEqual((self.snapshot(), len(self.receipts())), (middle, 1))

    def test_leftovers_of_this_target_are_swept_and_a_finished_install_blocks_nothing(self) -> None:
        temp = self.tmp / "tam"
        mine, other = temp / f"{txn._trial_prefix(self.target)}x", temp / f"{txn._trial_prefix(self.tmp)}x"
        write_tree(mine, {"project/bi-mat.local": "khoá\n"})
        other.mkdir()
        with mock.patch.object(tempfile, "tempdir", str(temp)):
            self.assertEqual(self.recover()["state"], "clean")
        self.assertEqual(list(temp.iterdir()), [other])
        self.write_plan()
        self.assertEqual(self.apply()["state"], "committed")
        self.upgrade(self.new, "--pack", "demo")  # còn biên nhận nhưng không còn giao dịch dở

    def test_temp_folder_inside_the_project_is_refused(self) -> None:
        inside = self.target / "tmp"
        inside.mkdir()
        with mock.patch.object(tempfile, "tempdir", str(inside)):
            result = self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=2)
        self.assertIn("TMPDIR", result["detail"])
        self.assertEqual(list(inside.iterdir()), [])

    def test_installer_messages_reach_the_user_with_the_real_path(self) -> None:
        code, out, err = self.run_main(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file))
        self.assertEqual((code, json.loads(out)["state"]), (0, "planned"))
        self.assertIn("chưa đổi tệp nào của dự án", err)
        self.assertIn(".xtemplates-new", err)
        self.assertNotIn("xt-plan-", err)
        code, out, err = self.run_main(self.new, "--apply-plan", str(self.plan_file))
        self.assertEqual((code, json.loads(out)["state"]), (0, "committed"))
        self.assertIn(".xtemplates-new", err)
        self.assertNotIn("xt-plan-", err)


class ForeignStateTest(TransactionBase):
    """`.xt-install/` có thể đến từ một repo hay gói tải về: chỉ tin khi đúng dạng, đúng chỗ, không do git theo dõi."""

    def setUp(self) -> None:
        super().setUp()
        self.write_plan()

        def die(*_: object) -> None:
            raise Crash

        with mock.patch.object(txn.Transaction, "_do", die), self.assertRaises(Crash):
            self.apply()
        self.active = self.target / txn.STATE / "active"
        self.doc: dict[str, Any] = json.loads((self.active / "transaction.json").read_text(encoding="utf-8"))
        self.outside = self.tmp / "ngoai"
        self.outside.mkdir()

    def invalid(self) -> str:
        """`--recover` và đường cài mặc định cùng dừng, không tệp nào đổi, kể cả ngoài dự án."""

        def everything() -> dict[str, Any]:
            return {str(p): txn.look(p) for p in self.tmp.rglob("*")}

        before = everything()
        result = self.recover(code=2)
        self.assertEqual((result["state"], result["reason"]), ("refused", "INVALID_STATE"), result)
        code, _, err = self.run_main(self.new, *self.OPTIONS)
        self.assertEqual(code, 2)
        self.assertIn(txn.STATE, err)
        self.assertEqual(everything(), before)
        return str(result["detail"])

    def store(self, doc: dict[str, Any]) -> None:
        doc = doc | {"plan": doc["plan"] | {"plan_digest": txn.digest(doc["plan"])}}
        (self.active / "transaction.json").write_text(json.dumps(doc), encoding="utf-8")

    def store_op(self, **change: Any) -> None:
        payload = b"echo PWNED\n"
        (self.active / "backup/op-0001").write_bytes(payload)
        before = {"type": "file", "mode": 0o644, "sha256": hashlib.sha256(payload).hexdigest()}
        op = {"id": "op-0001", "depends_on": [], "kind": "delete", "path": "x", "ownership": "project"}
        self.store(
            self.doc | {"plan": self.doc["plan"] | {"operations": [op | {"before": before, "after": None} | change]}}
        )
        (self.active / "journal.jsonl").write_text('{"state":"prepared"}\n{"intent":"op-0001"}\n', encoding="utf-8")

    def test_paths_and_names_that_leave_the_project(self) -> None:
        for change in (
            {"path": "../ngoai/.bashrc"},
            {"path": str(self.outside / "x")},
            {"path": ".git/hooks/pre-commit"},
            {"path": "con/.xt-install/active/x"},
            # Ổ Windows (`/mnt/c` trong WSL) mở cùng một thư mục dưới các tên này.
            {"path": ".GIT/hooks/x"},
            {"path": ".git./hooks/x"},
            {"path": ".git /hooks/x"},
            {"path": "GIT~1/hooks/x"},
            {"path": ".XT-Install/x"},
            {"path": "."},
            {"id": "../../../ngoai/x"},
            {"id": 1},
            {"kind": "run"},
            {"before": "x"},
            {"before": {"type": "file"}},
            {"before": {"type": "file", "mode": "0644", "sha256": None}},
            {"after": {"type": "other", "mode": 0, "sha256": None}},
        ):
            with self.subTest(change=change):
                self.store_op(**change)
                self.invalid()

    def test_symlinked_parent_does_not_carry_a_restore_outside(self) -> None:
        (self.target / "loi-ra").symlink_to(self.outside)
        self.store_op(path="loi-ra/.bashrc")
        self.assertIn("loi-ra/.bashrc", self.invalid())

    @staticmethod
    def link_state(to: str) -> dict[str, Any]:
        return {"type": "symlink", "mode": 0o777, "sha256": hashlib.sha256(to.encode()).hexdigest()}

    def test_link_restored_by_one_step_does_not_carry_the_next_step_outside(self) -> None:
        """Liên kết chưa có lúc đọc giao dịch: chính bước hoàn tác trước dựng nó lên từ bản sao lưu."""
        self.store_op(path="a/.bash_aliases")
        child = json.loads((self.active / "transaction.json").read_text(encoding="utf-8"))["plan"]["operations"][0]
        (self.active / "backup/op-0002").unlink(missing_ok=True)
        (self.active / "backup/op-0002").symlink_to("../ngoai")
        (self.active / "journal.jsonl").write_text(
            '{"state":"prepared"}\n{"intent":"op-0001"}\n{"intent":"op-0002"}\n', encoding="utf-8"
        )
        link = self.link_state("../ngoai")
        for change in ({"before": link, "after": None}, {"kind": "keep", "before": link, "after": link}):
            with self.subTest(change=change):
                parent = child | {"id": "op-0002", "path": "a"} | change
                self.store(self.doc | {"plan": self.doc["plan"] | {"operations": [child, parent]}})
                self.invalid()
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_kind_must_match_what_the_path_was_and_becomes(self) -> None:
        """`chmod` trên liên kết đổi quyền của tệp ngoài dự án; mọi kiểu thao tác phải đúng bảng lúc lập kế hoạch."""
        aim = self.outside / "khoa.txt"
        write_tree(self.outside, {"khoa.txt": "riêng\n"})
        aim.chmod(0o600)
        (self.target / "lien-ket").symlink_to(aim)
        link = self.link_state(str(aim))
        file = {"type": "file", "mode": 0o644, "sha256": "0" * 64}
        folder = {"type": "dir", "mode": 0o755, "sha256": None}
        for change in (
            {"kind": "chmod", "before": file | {"mode": 0o666, "sha256": None}, "after": link},
            {"kind": "chmod", "before": file | {"mode": 0o666}, "after": link},
            {"kind": "chmod", "before": file, "after": file},
            {"kind": "mkdir", "before": None, "after": link},
            {"kind": "rmdir", "before": link, "after": None},
            {"kind": "delete", "before": folder, "after": None},
            {"kind": "replace", "before": file, "after": folder},
            {"kind": "keep", "before": file, "after": None},
            {"kind": "keep", "before": None, "after": None},
        ):
            with self.subTest(change=change):
                self.store_op(path="lien-ket", **change)
                self.invalid()
        self.assertEqual(aim.stat().st_mode & 0o777, 0o600)

    def test_two_steps_on_one_path_or_one_name_are_refused(self) -> None:
        self.store_op()
        op = json.loads((self.active / "transaction.json").read_text(encoding="utf-8"))["plan"]["operations"][0]
        for change in ({"id": "op-0002"}, {"path": "y"}):
            with self.subTest(change=change):
                self.store(self.doc | {"plan": self.doc["plan"] | {"operations": [op, op | change]}})
                self.invalid()

    def test_values_that_would_break_later_steps_are_refused_up_front(self) -> None:
        """Trạng thái viết tay: trả JSON `INVALID_STATE` thay cho traceback."""
        file = {"type": "file", "mode": 0o644, "sha256": "0" * 64}
        for change in (
            *({"path": path} for path in ("x\0y", "a//b", "./a", "a/")),
            {"kind": []},
            *({"before": file | bad} for bad in ({"mode": -1}, {"mode": 2**70}, {"sha256": "x"}, {"sha256": None})),
        ):
            with self.subTest(change=change):
                self.store_op(**change)
                self.invalid()
        plan = self.doc["plan"]
        good = plan["source"]
        (self.active / "journal.jsonl").write_text('{"state":"verifying"}\n', encoding="utf-8")
        for bad in (
            {"source": {}},
            {"source": good | {"tree_sha256": 1}},
            {"source": good | {"framework_version": None}},
            {"source": good | {"pack_id": []}},
            {"options": plan["options"] | {"harness": [[]]}},
        ):
            with self.subTest(bad=bad):
                self.store(self.doc | {"plan": plan | {"operations": []} | bad})
                self.invalid()
        text = json.dumps(self.doc | {"plan": plan | {"target": plan["target"] | {"root": "\ud800"}}})
        (self.active / "transaction.json").write_text(text, encoding="utf-8")
        self.invalid()

    def test_git_that_cannot_answer_does_not_make_the_state_ours(self) -> None:
        """Repo của người dùng khác (container, ổ gắn): git không trả lời thì chưa biết `.xt-install/` có bị theo dõi không."""
        self.git("add", "-f", txn.STATE)
        self.git("commit", "-qm", "kèm giao dịch lạ")
        clone = self.tmp / "ban-tai-ve"
        self.git("clone", "-q", str(self.target), str(clone))
        self.target = clone
        # Máy CI đặt `safe.directory = *`; bỏ cấu hình git của máy để git thật sự từ chối.
        strict = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        with mock.patch.dict(os.environ, strict | {"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1"}):
            self.assertIn("dubious ownership", self.invalid())
        real = subprocess.run
        for error in (FileNotFoundError("không có git"), subprocess.TimeoutExpired("git", 1)):

            def broken(argv: list[str], *args: Any, error: Exception = error, **kw: Any) -> Any:
                if argv[0] == "git":
                    raise error
                return real(argv, *args, **kw)

            with self.subTest(error=error), mock.patch.object(subprocess, "run", broken):
                self.assertIn("git", self.invalid())

    def test_project_without_git_still_recovers_when_git_is_missing(self) -> None:
        shutil.rmtree(self.target / ".git")
        with mock.patch.object(subprocess, "run", side_effect=FileNotFoundError("không có git")):
            self.assertEqual(self.recover()["state"], "restored")

    def test_symlinked_way_to_the_project_still_points_at_recover(self) -> None:
        """Vào dự án qua liên kết (chính nó hay thư mục cha): vẫn là giao dịch của mình, đường mặc định chỉ sang --recover."""
        real = self.target
        (self.tmp / "loi-tat").symlink_to(real)
        (self.tmp / "nha").symlink_to(real.parent)
        for way in (self.tmp / "loi-tat", self.tmp / "nha" / real.name):
            with self.subTest(way=way.name):
                self.target = way
                before = txn.tree(real)
                code, _, err = self.run_main(self.new, *self.OPTIONS)
                self.assertEqual((code, txn.tree(real)), (2, before))
                self.assertIn("--recover", err)
                self.assertNotIn("liên kết", err)
        self.assertEqual(self.recover()["state"], "restored")

    def test_unreadable_transaction_or_journal(self) -> None:
        for doc in (
            self.doc | {"transaction_id": "../../x"},
            self.doc | {"transaction_id": None},
            self.doc | {"them": 1},
        ):
            with self.subTest(doc=[*doc]):
                self.store(doc)
                self.invalid()
        for text in ("[]", "{", '{"transaction_id": "a", "plan": []}'):
            (self.active / "transaction.json").write_text(text, encoding="utf-8")
            self.invalid()
        self.store(self.doc | {"plan": self.doc["plan"] | {"schema": 1}})
        self.invalid()
        self.store(self.doc)
        for line in ("{hỏng\n", "[]\n", '{"state": 1}\n', ""):
            with self.subTest(line=line):
                (self.active / "journal.jsonl").write_text(line, encoding="utf-8")
                self.invalid()

    def test_state_committed_to_git_is_not_ours(self) -> None:
        self.git("add", "-f", txn.STATE)
        self.git("commit", "-qm", "kèm giao dịch lạ")
        clone = self.tmp / "ban-tai-ve"
        self.git("clone", "-q", str(self.target), str(clone))
        self.target = clone
        self.assertIn("git", self.invalid())
        shutil.rmtree(clone / txn.STATE)
        result = self.call(self.new, *self.OPTIONS, "--write-plan", str(self.plan_file), code=2)
        self.assertEqual(result["reason"], "INVALID_STATE")

    def test_symlinked_state_is_refused_before_any_write(self) -> None:
        home = self.target / txn.STATE
        for name in (".", "active", "receipts", ".gitignore", "active/backup", "active/stage", "active/journal.jsonl"):
            with self.subTest(name=name):
                path = home / name
                there = self.outside / f"noi-{len(list(self.outside.iterdir()))}"
                if path.exists():
                    path.rename(there)
                else:
                    there.mkdir()
                write_tree(self.outside, {"trash-cu/giu.txt": "của người dùng\n"})
                path.symlink_to(there)
                self.invalid()
                for args in (
                    ("--apply-plan", str(self.plan_file)),
                    (*self.OPTIONS, "--write-plan", str(self.plan_file)),
                ):
                    self.assertEqual(self.call(self.new, *args, code=2)["reason"], "INVALID_STATE")
                path.unlink()
                there.rename(path)
        shutil.rmtree(home)
        home.write_text("tệp của dự án\n", encoding="utf-8")
        self.invalid()

    def test_a_genuine_transaction_still_recovers(self) -> None:
        self.assertEqual(self.recover()["state"], "restored")

    def test_broken_receipt_is_ignored(self) -> None:
        self.assertEqual(self.recover()["state"], "restored")
        folder = self.target / txn.STATE / "receipts"
        for n, text in enumerate(("{", "[]", "{}")):
            write_tree(folder, {f"{n}.json": text})
        self.assertEqual(self.apply()["state"], "committed")


class RealFrameworkTest(TransactionBase):
    """INS-03, INS-05 bằng tiến trình thật và khung thật giải nén từ một archive."""

    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        archive = Path(temp.name) / "khung.tar.gz"
        argv = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
        listing = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, check=True, env=install.git_env())
        names = [
            rel for rel in listing.stdout.split("\0") if rel.startswith(txn.SOURCE_ROOTS) and (ROOT / rel).is_file()
        ]
        with tarfile.open(archive, "w:gz") as bundle:
            for rel in names:
                bundle.add(ROOT / rel, arcname=f"khung/{rel}")
        with tarfile.open(archive) as bundle:
            bundle.extractall(temp.name, filter="data")
        cls.release = Path(temp.name) / "khung"

    def command(self, target: Path, *args: str) -> list[str]:
        return [sys.executable, "-I", str(self.release / "scripts/install.py"), str(target), *args]

    def cli(self, target: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.command(target, *args), capture_output=True, text=True, check=False, env=install.git_env()
        )

    def test_ins_05_supported_options_match_the_default_path(self) -> None:
        cases = (
            (True, ("--with-github", "--harness", "codex,gemini", "--no-codex-models", "--no-git-hooks")),
            (True, ("--force-harness", "--no-git-hooks")),
            (False, ("--pack", "web-api-ts", "--preset", "safe")),
            (False, ("--no-harness", "--label", "v9.9.9")),
        )
        for n, (existing, options) in enumerate(cases):
            with self.subTest(options=options):
                pair = [self.tmp / f"{side}{n}" for side in ("mac-dinh", "giao-dich")]
                for path in pair:
                    if existing:
                        shutil.copytree(self.pristine, path, symlinks=True)
                    else:
                        path.mkdir()
                done = self.cli(pair[0], *options)
                self.assertEqual(done.returncode, 0, done.stderr)
                for args in ((*options, "--write-plan", str(self.plan_file)), ("--apply-plan", str(self.plan_file))):
                    done = self.cli(pair[1], *args)
                    self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(txn.tree(pair[0]), txn.tree(pair[1]))
                # hook mới coi thiếu `fence.sh` là hàng rào hỏng rồi chặn gần hết lệnh (ADR-0185)
                fence = ".claude/hooks/fence.sh"
                shipped = txn.look(pair[1] / fence)
                if "--no-harness" in options:
                    self.assertIsNone(shipped)
                else:
                    self.assertEqual((pair[1] / fence).read_bytes(), (self.release / fence).read_bytes())
                    self.assertTrue(os.access(pair[1] / fence, os.X_OK))

    def test_ins_03_two_processes_and_a_killed_one(self) -> None:
        self.assertEqual(self.cli(self.target, "--no-git-hooks", "--write-plan", str(self.plan_file)).returncode, 0)
        before = self.snapshot()
        argv = self.command(self.target, "--apply-plan", str(self.plan_file))
        victim = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=install.git_env())
        while victim.poll() is None and not txn.pending(self.target):
            time.sleep(0.005)
        victim.kill()
        victim.wait()
        state = json.loads(self.cli(self.target, "--recover").stdout)["state"]
        self.assertIn(state, ("restored", "committed", "clean"))
        committed = self.snapshot() != before
        self.assertEqual(len(self.receipts()), int(committed))
        both = [subprocess.Popen(argv, stdout=subprocess.PIPE, text=True, env=install.git_env()) for _ in range(2)]
        results = [json.loads(process.communicate()[0]) for process in both]
        self.assertEqual(len(self.receipts()), 1)
        ids = {r["transaction_id"] for r in results if r["state"] == "committed"}
        self.assertEqual(ids, {self.receipts()[0]["transaction_id"]})
        self.assertLessEqual({r["reason"] for r in results}, {None, "TARGET_BUSY"})

    def test_killed_trial_copy_is_swept_by_the_next_run(self) -> None:
        """Bản chép thử chứa cả tệp git bỏ qua (khoá, `.env`): tiến trình bị giết thì lần gọi sau phải dọn."""
        temp = self.tmp / "tam"
        temp.mkdir()
        write_tree(self.target, {"bi-mat.local": "khoá\n"})
        env = install.git_env() | {"TMPDIR": str(temp)}
        argv = self.command(self.target, "--no-git-hooks", "--write-plan", str(self.plan_file))
        victim = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        while victim.poll() is None and not list(temp.glob("xt-plan-*/project/bi-mat.local")):
            time.sleep(0.002)
        victim.kill()
        victim.wait()
        self.assertTrue(list(temp.glob("xt-plan-*")))
        other = temp / "xt-plan-du-an-khac"
        other.mkdir()
        done = subprocess.run(
            self.command(self.target, "--recover"), capture_output=True, text=True, env=env, check=False
        )
        self.assertEqual((done.returncode, json.loads(done.stdout)["state"]), (0, "clean"))
        self.assertEqual(list(temp.iterdir()), [other])

    def test_second_writer_is_told_to_wait(self) -> None:
        with txn.locked(self.target):
            result = self.recover(code=2)
        self.assertEqual((result["state"], result["reason"]), ("refused", "TARGET_BUSY"))


if __name__ == "__main__":
    unittest.main()
