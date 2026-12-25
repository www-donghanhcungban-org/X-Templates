"""`install.py --layout artifact` (T-5852, ADR-0193): dự án giữ một `xt.pyz` có băm ghim thay cho cây mã công cụ. Cài, nâng,
đổi layout hai chiều, tệp bị sửa, artefact hỏng, và cùng đầu ra với layout `tree`."""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import install
import xt
import xt_layout
import xt_mutate
import xt_pack
import xt_upgrade_txn

TOOLS = ".xtemplates/scripts"
XT = f"{TOOLS}/xt.py"
PYZ = f"{TOOLS}/xt.pyz"
STAMP = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:?\d\d)?")
# Lệnh chỉ đọc chạy ở cả hai layout; mỗi dòng đụng một cách tìm tệp cạnh công cụ (khung, VERSION, app, guard, gốc dự án…).
READ_ONLY = (
    ("--version",),
    ("--help",),
    ("loop", "status"),
    ("doctor", "--offline"),
    ("doctor", "--drift", "--latest", "v0.0.1"),
    ("validate",),
    ("stats",),
    ("find", "đăng nhập"),
    ("list", "profiles"),
    ("session-check",),
    ("perm-check",),
    ("harness-check",),
    ("ci-check",),
    ("app", "--smoke"),
    ("reuse-check",),
    ("blueprint-status",),
    ("compose", "--profile", "không-có"),
    ("static-check", "nfc", "AGENTS.md"),
    ("guard-check", "--", "git push --force"),
    ("guard-check", "--", "ls"),
    ("perf", "trial", "status"),
    ("admin-plan", "--only", "ruleset"),
)


def clean_env(**extra: str) -> dict[str, str]:
    return {k: v for k, v in install.git_env().items() if k not in ("CLAUDE_PROJECT_DIR", "XT_FRAMEWORK")} | extra


def run(cwd: Path, *argv: str, data: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=cwd, env=clean_env(), input=data, capture_output=True, text=True, check=False)


def tool(project: Path, *argv: str) -> subprocess.CompletedProcess[str]:
    return run(project, sys.executable, XT, *argv)


def seen(result: subprocess.CompletedProcess[str], project: Path) -> tuple[int, str]:
    return result.returncode, STAMP.sub("<lúc>", (result.stdout + result.stderr).replace(str(project), "<dự án>"))


def digest(root: Path, below: str = "") -> dict[str, str]:
    files = [p for p in (root / below).rglob("*") if p.is_file() and not {"__pycache__", ".git"} & set(p.parts)]
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def manifest(project: Path) -> dict[str, object]:
    doc = json.loads((project / install.MANIFEST_V2).read_text(encoding="utf-8"))
    assert isinstance(doc, dict)
    return doc


class LayoutCase(unittest.TestCase):
    """Mỗi lớp cài sẵn một dự án mỗi layout; ca nào sửa thì sửa trên bản chép."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.home = Path(cls.enterClassContext(tempfile.TemporaryDirectory())).resolve()
        cls.made = {}
        for layout in xt_layout.LAYOUTS:
            project = cls.home / layout
            project.mkdir()
            code, said = cls.put(project, "--layout", layout)
            assert code == 0, said
            cls.made[layout] = project

    @staticmethod
    def put(project: Path, *flags: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = install.main([str(project), "--label", "3.0.0", "--no-git-hooks", *flags])
        return code, out.getvalue() + err.getvalue()

    def copy(self, layout: str) -> Path:
        project = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.home))).resolve() / "app"
        shutil.copytree(self.made[layout], project, symlinks=True)
        return project


class InstallLayoutTest(LayoutCase):
    def test_artifact_keeps_one_archive_and_only_the_listed_files(self) -> None:
        project = self.made["artifact"]
        code = {p.relative_to(project / TOOLS).as_posix() for p in (project / TOOLS).rglob("*.py")}
        self.assertEqual(code, {"xt.py", "check-links.py", *xt_layout.ON_DISK})
        self.assertFalse((project / TOOLS / "xt_app").exists() or (project / TOOLS / "xt_checks").exists())
        self.assertEqual((project / PYZ).read_bytes(), xt_pack.build_bytes(SCRIPTS))

        def lines(where: Path) -> int:
            return sum(len(p.read_text(encoding="utf-8").splitlines()) for p in (where / TOOLS).rglob("*.py"))

        self.assertLess(lines(project) * 8, lines(self.made["tree"]))

    def test_manifest_records_the_layout_and_every_tool_file(self) -> None:
        for layout, project in self.made.items():
            with self.subTest(layout):
                self.assertEqual(manifest(project)["tool"]["layout"], layout)
                recorded = {rel: install.manifest_hash(v) for rel, v in manifest(project)["tool"]["files"].items()}
                self.assertEqual(recorded, digest(project, TOOLS))
                self.assertEqual(recorded, xt_layout.expected(ROOT, layout))

    def test_default_is_tree_and_later_installs_keep_the_layout(self) -> None:
        fresh = self.home / "fresh"
        fresh.mkdir()
        self.assertEqual(self.put(fresh)[0], 0)
        self.assertEqual(digest(fresh), digest(self.made["tree"]))
        for layout in xt_layout.LAYOUTS:
            with self.subTest(layout):
                project = self.copy(layout)
                before = digest(project)
                self.assertEqual(self.put(project)[0], 0)
                self.assertEqual(digest(project), before)

    def test_upgrade_replaces_the_archive_and_only_the_pin_line_of_the_launcher(self) -> None:
        project = self.copy("artifact")
        old = (project / XT).read_text(encoding="utf-8").splitlines()
        source = self.home / "newer"
        ignore = shutil.ignore_patterns("__pycache__", "node_modules", "packs")
        for name in ("scripts", "framework", ".claude", ".github"):
            shutil.copytree(ROOT / name, source / name, ignore=ignore)
        for name in ("VERSION", "CHANGELOG.md", "CHANGELOG-ARCHIVE.md", "xt.yaml"):
            shutil.copy2(ROOT / name, source / name)
        (source / "scripts/xt_find.py").write_text("raise ImportError\n", encoding="utf-8")
        with mock.patch.object(install, "SRC", source):
            code, said = self.put(project)
        self.assertEqual(code, 0, said)
        new = (project / XT).read_text(encoding="utf-8").splitlines()
        moved = [line for line, was in zip(new, old, strict=True) if line != was]
        self.assertEqual(moved, [f'SHA256 = "{hashlib.sha256((project / PYZ).read_bytes()).hexdigest()}"'])
        with zipfile.ZipFile(project / PYZ) as archive:
            self.assertEqual(archive.read("xt_find.py"), b"raise ImportError\n")

    def test_reinstall_repairs_a_damaged_archive(self) -> None:
        project = self.copy("artifact")
        good = digest(project)
        (project / PYZ).write_bytes(b"hong")
        self.assertEqual(self.put(project)[0], 0)
        self.assertEqual(digest(project), good)

    def test_new_project_with_the_artifact_layout(self) -> None:
        project = self.home / "moi"
        argv = ["--new", "--pack", "web-api-ts", "--idea", "Sổ ghi chú", "--layout", "artifact"]
        out = io.StringIO()
        with contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
            code = install.main([str(project), *argv])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(manifest(project)["tool"]["layout"], "artifact")
        listed = run(project, "git", "ls-files", TOOLS).stdout.splitlines()
        self.assertIn(PYZ, listed)
        self.assertEqual(run(project, "git", "status", "--porcelain").stdout, "")
        self.assertEqual(tool(project, "doctor", "--offline").returncode, 0)


class SwitchLayoutTest(LayoutCase):
    def test_round_trip_returns_the_same_tree(self) -> None:
        for first, second in (("tree", "artifact"), ("artifact", "tree")):
            with self.subTest(first=first):
                project = self.copy(first)
                self.assertEqual(self.put(project, "--layout", second)[0], 0)
                self.assertEqual(digest(project), digest(self.made[second]))
                self.assertEqual(self.put(project, "--layout", first)[0], 0)
                self.assertEqual(digest(project), digest(self.made[first]))

    def test_bytecode_beside_removed_code_goes_away(self) -> None:
        project = self.copy("tree")
        for folder in ("", "/xt_app"):
            (project / f"{TOOLS}{folder}/__pycache__").mkdir(exist_ok=True)
            (project / f"{TOOLS}{folder}/__pycache__/x.pyc").write_bytes(b"x")
        self.assertEqual(self.put(project, "--layout", "artifact")[0], 0)
        self.assertFalse((project / TOOLS / "xt_app").exists() or (project / TOOLS / "__pycache__").exists())

    def test_edited_tool_file_stops_the_switch_before_any_write(self) -> None:
        for layout, other, rel in (
            ("tree", "artifact", f"{TOOLS}/xt_app/server.py"),
            ("tree", "artifact", XT),
            ("artifact", "tree", PYZ),
            ("artifact", "tree", f"{TOOLS}/xt_flow.py"),
        ):
            with self.subTest(rel=rel, layout=layout):
                project = self.copy(layout)
                with (project / rel).open("ab") as handle:
                    handle.write(b"# du an sua\n")
                before = digest(project)
                for flags in ((), ("--plan",)):
                    code, said = self.put(project, "--layout", other, *flags)
                    self.assertEqual(code, 2)
                    self.assertIn(rel, said)
                    self.assertIn("git checkout", said)
                self.assertEqual(digest(project), before)

    def test_linked_folder_is_never_followed(self) -> None:
        project = self.copy("tree")
        outside = project.parent / "ngoai"
        (project / TOOLS / "xt_app").rename(outside)
        (project / TOOLS / "xt_app").symlink_to(outside)
        before = digest(outside)
        code, said = self.put(project, "--layout", "artifact")
        self.assertEqual(code, 2, said)
        self.assertEqual(digest(outside), before)

    def test_unknown_files_stay_and_are_named(self) -> None:
        project = self.copy("tree")
        own = project / TOOLS / "xt_app" / "cua_du_an.txt"
        own.write_text("giữ\n", encoding="utf-8")
        code, said = self.put(project, "--layout", "artifact")
        self.assertEqual(code, 0, said)
        self.assertEqual(own.read_text(encoding="utf-8"), "giữ\n")
        self.assertIn("còn xt_app không phải của bản khung này", said)
        before = digest(project)
        code, said = self.put(
            project, "--layout", "tree"
        )  # `tree` thay cả thư mục nên phải dừng, không xoá tệp vừa giữ
        self.assertEqual((code, digest(project)), (2, before))
        self.assertIn("xt_app/cua_du_an.txt", said)

    def test_own_files_on_the_way_stop_the_switch(self) -> None:
        for layout, other, name in (
            ("artifact", "tree", "xt_find.py"),
            ("artifact", "tree", "xt_app"),
            ("tree", "artifact", "xt.pyz"),
            ("tree", "artifact", ".gitattributes"),
            ("tree", "artifact", "app/views/cua-toi.js"),
        ):
            with self.subTest(layout, name=name):
                project = self.copy(layout)
                (project / TOOLS / name).write_text("của dự án\n", encoding="utf-8")
                before = digest(project)
                plan = project.parent / "plan.json"
                for flags in ((), ("--plan",), ("--write-plan", str(plan))):
                    code, said = self.put(project, "--layout", other, *flags)
                    self.assertEqual(code, 2, flags)
                    self.assertIn(f"{TOOLS}/{name}", said)
                    self.assertIn("ra ngoài .xtemplates/", said)
                self.assertFalse(plan.exists())
                shutil.rmtree(project / ".xt-install", ignore_errors=True)
                self.assertEqual(digest(project), before)

    def test_own_links_in_a_replaced_folder_stop_the_switch(self) -> None:
        for name in ("app/lien-ket", "app/views/thu-muc"):
            with self.subTest(name):
                project = self.copy("tree")
                (project / TOOLS / name).symlink_to(project.parent)
                code, said = self.put(project, "--layout", "artifact")
                self.assertEqual(code, 2)
                self.assertIn(f"{TOOLS}/{name}", said)
        project = self.copy("artifact")
        (project / TOOLS / "xt_checks").symlink_to("khong-co")
        code, said = self.put(project, "--layout", "tree")
        self.assertEqual(code, 2)
        self.assertIn(f"{TOOLS}/xt_checks", said)

    def test_install_from_before_hashes_were_recorded(self) -> None:
        for layout, other in (("tree", "artifact"), ("artifact", "tree")):
            with self.subTest(layout):
                project = self.copy(layout)
                doc = manifest(project)
                del doc["tool"]
                (project / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
                edited = project / TOOLS / "xt_flow.py"
                good = edited.read_bytes()
                edited.write_bytes(good + b"# ban cu\n")
                code, said = self.put(project, "--layout", other)
                self.assertEqual(code, 2)
                self.assertIn("chưa ghi băm", said)
                edited.write_bytes(good)
                self.assertEqual(json.loads(self.put(project, "--plan")[1])["layout"], layout)
                self.assertEqual(self.put(project, "--layout", other)[0], 0)
                self.assertEqual(digest(project, TOOLS), digest(self.made[other], TOOLS))

    def test_interrupted_switch_can_be_repeated(self) -> None:
        cases = [(a, b, known) for a, b in (("tree", "artifact"), ("artifact", "tree")) for known in (True, False)]
        for layout, other, known in cases:
            with self.subTest(layout, known=known):
                project = self.copy(layout)
                if not known:  # bản cài từ trước khi manifest ghi băm
                    doc = manifest(project)
                    del doc["tool"]
                    (project / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
                with mock.patch.object(xt_layout, "settle", side_effect=OSError(28, "hết đĩa")):
                    self.assertEqual(self.put(project, "--layout", other)[0], 1)
                self.assertEqual(tool(project, "--version").returncode, 0)
                self.assertEqual(self.put(project, "--layout", other)[0], 0)
                self.assertEqual(digest(project), digest(self.made[other]))

    def test_cut_switch_then_a_plain_install_cleans_up(self) -> None:
        for layout, other in (("tree", "artifact"), ("artifact", "tree")):
            with self.subTest(layout):
                project = self.copy(layout)
                with mock.patch.object(xt_layout, "settle", side_effect=OSError(28, "hết đĩa")):
                    self.assertEqual(self.put(project, "--layout", other)[0], 1)
                code, said = self.put(project)
                self.assertEqual(code, 0)
                self.assertNotIn("không phải của bản khung", said)
                self.assertNotIn("sẽ thay", said)
                self.assertEqual(digest(project), digest(self.made[layout]))

    def test_leftover_archive_after_going_back_does_not_choose_the_layout(self) -> None:
        """Cài lại bản khung chưa biết layout: cây mã về đĩa, manifest mất khoá `tool`, `xt.pyz` cũ còn nguyên."""
        for stale in (b"", b"ban cu"):
            with self.subTest(stale=stale):
                project = self.copy("tree")
                doc = manifest(project)
                del doc["tool"]
                (project / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
                shutil.copy2(self.made["artifact"] / PYZ, project / PYZ)
                if stale:
                    (project / PYZ).write_bytes(stale)
                code, said = self.put(project)
                self.assertEqual((code, manifest(project)["tool"]["layout"]), (0, "tree"))
                self.assertEqual((project / PYZ).exists(), bool(stale))
                self.assertEqual("còn xt.pyz" in said, bool(stale))

    def test_recorded_hash_of_a_missing_file_is_ignored(self) -> None:
        for layout in xt_layout.LAYOUTS:
            with self.subTest(layout):
                project = self.copy(layout)
                doc = manifest(project)
                doc["tool"]["files"] |= {f"{TOOLS}/xt_vang.py": "", f"{TOOLS}/xt_vang2.py": "sha256:"}
                (project / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
                self.assertEqual(self.put(project)[0], 0)
                self.assertEqual(digest(project), digest(self.made[layout]))

    def test_same_layout_upgrade_names_what_it_replaces(self) -> None:
        for layout in xt_layout.LAYOUTS:
            with self.subTest(layout):
                project = self.copy(layout)
                self.assertNotIn("sẽ thay", self.put(project)[1])
                for name in ("xt_flow.py", "app/cua-toi.js"):
                    (project / TOOLS / name).write_text("dự án\n", encoding="utf-8")
                for flags in (("--plan",), ()):
                    code, said = self.put(project, *flags)
                    self.assertEqual(code, 0)
                    self.assertIn(
                        f"thay 2 tệp công cụ dự án đã sửa hoặc tự thêm: {TOOLS}/app/cua-toi.js, {TOOLS}/xt_f", said
                    )
                self.assertEqual(digest(project), digest(self.made[layout]))

    def test_a_warning_names_a_few_files_when_line_endings_changed_everywhere(self) -> None:
        project = self.copy("tree")
        for path in (project / TOOLS).glob("*.py"):
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        code, said = self.put(project)
        line = next(line for line in said.splitlines() if "sẽ thay" in line)
        self.assertEqual((code, line.count(TOOLS)), (0, xt_layout.NAMED))
        self.assertRegex(line, r" và \d+ tệp khác$")

    def test_manifest_cannot_point_outside_the_tool_folder(self) -> None:
        project = self.copy("tree")
        doc = manifest(project)
        (project / "of-project.py").write_text("x = 1\n", encoding="utf-8")
        stolen = hashlib.sha256(b"x = 1\n").hexdigest()
        doc["tool"]["files"] |= {"of-project.py": stolen, f"{TOOLS}/../../of-project.py": stolen, XT: 5}
        (project / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
        self.assertEqual(self.put(project, "--layout", "artifact")[0], 0)
        self.assertTrue((project / "of-project.py").is_file())

    def test_broken_source_is_reported_before_any_write(self) -> None:
        project = self.copy("artifact")
        before = digest(project)
        bad = self.home / "launcher.py"
        bad.write_text("SHA256 = ''\n", encoding="utf-8")
        with mock.patch.object(xt_layout, "LAUNCHER", bad):
            code, said = self.put(project)
        self.assertEqual(code, 2)
        self.assertIn("dòng ghim", said)
        self.assertEqual(digest(project), before)

    def test_clone_of_a_repo_that_forces_crlf_still_runs(self) -> None:
        project = self.copy("artifact")
        (project / ".gitattributes").write_text("* text eol=crlf\n", encoding="utf-8")
        user = ("-c", "user.name=an", "-c", "user.email=an@example.invalid")
        for argv in (("init", "-qb", "main"), ("add", "-A"), (*user, "commit", "-qm", "dau")):
            done = run(project, "git", *argv)
            self.assertEqual(done.returncode, 0, done.stderr)
        clone = project.parent / "clone"
        self.assertEqual(run(project.parent, "git", "clone", "-q", str(project), str(clone)).returncode, 0)
        self.assertIn(b"\r\n", (clone / "AGENTS.md").read_bytes())
        self.assertEqual(digest(clone, TOOLS), digest(project, TOOLS))
        done = tool(clone, "--version")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_git_revert_of_the_switch_brings_the_old_layout_back(self) -> None:
        project = self.copy("tree")

        def git(*argv: str) -> str:
            done = run(project, "git", "-c", "user.name=an", "-c", "user.email=an@example.invalid", *argv)
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout

        git("init", "-qb", "main", "--template=")
        git("config", "maintenance.auto", "false")
        for step in (None, "artifact"):
            if step:
                self.assertEqual(self.put(project, "--layout", step)[0], 0)
            git("add", "-A")
            git("commit", "-qm", f"layout {step}")
        git("revert", "--no-edit", "HEAD")
        self.assertEqual(digest(project), digest(self.made["tree"]))
        self.assertEqual(tool(project, "loop", "status").returncode, 0)


class TransactionLayoutTest(LayoutCase):
    def engine(self, project: Path, *flags: str) -> tuple[int, dict[str, object]]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = install.main([str(project), *flags])
        return code, json.loads(out.getvalue())

    def test_plan_apply_switches_like_the_default_path(self) -> None:
        for layout, other in (("tree", "artifact"), ("artifact", "tree")):
            with self.subTest(layout):
                project = self.copy(layout)
                plan = project.parent / "plan.json"
                flags = ("--no-git-hooks", "--label", "3.0.0", "--layout", other, "--write-plan", str(plan))
                self.assertEqual(self.engine(project, *flags)[0], 0)
                self.assertEqual(digest(project), digest(self.made[layout]))
                code, result = self.engine(project, "--apply-plan", str(plan))
                self.assertEqual((code, result["state"]), (0, "committed"))
                shutil.rmtree(project / ".xt-install")
                self.assertEqual(digest(project), digest(self.made[other]))

    def test_cut_switch_recovers_to_the_old_layout(self) -> None:
        project = self.copy("tree")
        plan = project.parent / "plan.json"
        flags = ("--no-git-hooks", "--label", "3.0.0", "--layout", "artifact", "--write-plan", str(plan))
        self.assertEqual(self.engine(project, *flags)[0], 0)
        act = xt_upgrade_txn.Transaction._do

        def cut(self: xt_upgrade_txn.Transaction, op: dict[str, object], path: Path) -> None:
            if op["path"] == f"{TOOLS}/xt_find.py":
                raise KeyboardInterrupt
            act(self, op, path)

        with mock.patch.object(xt_upgrade_txn.Transaction, "_do", cut), self.assertRaises(KeyboardInterrupt):
            self.engine(project, "--apply-plan", str(plan))
        self.assertNotEqual(digest(project, TOOLS), digest(self.made["tree"], TOOLS))
        self.assertEqual(self.engine(project, "--recover")[1]["state"], "restored")
        self.assertEqual(digest(project, TOOLS), digest(self.made["tree"], TOOLS))
        self.assertEqual(tool(project, "--version").returncode, 0)

    def test_plan_with_an_unknown_layout_is_refused(self) -> None:
        project = self.copy("tree")
        plan = project.parent / "plan.json"
        self.assertEqual(self.engine(project, "--no-git-hooks", "--write-plan", str(plan))[0], 0)
        doc = json.loads(plan.read_text(encoding="utf-8"))
        self.assertIsNone(doc["options"]["layout"])
        doc["options"]["layout"] = "lạ"
        doc["plan_digest"] = xt_upgrade_txn.digest(doc)
        plan.write_text(json.dumps(doc), encoding="utf-8")
        code, result = self.engine(project, "--apply-plan", str(plan))
        self.assertEqual((code, result["state"]), (2, "refused"))
        self.assertIn("layout lạ", result["detail"])


class SameBehaviourTest(LayoutCase):
    def same(self, *argv: str, data: str = "") -> tuple[int, str]:
        def one(layout: str) -> tuple[int, str]:
            return seen(run(self.made[layout], *argv, data=data), self.made[layout])

        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(one, xt_layout.LAYOUTS)
        self.assertEqual(first, second)
        return first

    def test_read_only_commands_match_the_tree(self) -> None:
        codes = {}
        for argv in READ_ONLY:
            with self.subTest(argv):
                codes[argv] = self.same(sys.executable, XT, *argv)[0]
        self.assertEqual(codes[("guard-check", "--", "git push --force")], 126)
        self.assertEqual(codes[("validate",)], 0)
        self.assertEqual(codes[("app", "--smoke")], 0)

    def test_files_run_by_path_match_the_tree(self) -> None:
        for argv in (
            ("xt_flow.py", "--json"),
            ("xt_flow.py", "--github-summary"),
            ("xt_progress.py", "--help"),
            ("xt_cost_ingest.py", "--help"),
            ("xt_slots.py",),
            ("xt_adapter.py", "codex"),
            ("xt_guard_pin.py", "--help"),
            ("xt_ledger_backup.py", "--help"),
            ("xt_release_ci.py",),
            ("check-links.py",),
        ):
            with self.subTest(argv):
                self.same(sys.executable, "-I", "-B", f"{TOOLS}/{argv[0]}", *argv[1:], data="{}")

    def test_hooks_load_the_launcher_like_the_tree(self) -> None:
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "python3 -m unittest"}, "error": "FAILED"})
        code, said = self.same("bash", ".claude/hooks/post-tool-failure.sh", data=payload)
        self.assertEqual(code, 0)
        self.assertIn("triage", said)
        self.assertEqual(self.same("bash", ".claude/hooks/pre-compact.sh", data="{}")[0], 0)
        self.assertEqual(self.same("bash", f"{TOOLS}/dev-task.sh", "gate-fast")[0], 0)

    def test_owner_script_snippet_finds_the_module(self) -> None:
        import xt_ops_setup

        doc = {"items": [{"id": "ruleset", "status": xt_ops_setup.MISSING}]}
        script = xt_ops_setup.owner_script(doc)
        snippet = script.split("<<'PY'\n")[1].split("PY\n")[0]
        ruleset = str(ROOT / "framework/templates/ruleset-main.json")
        code, said = self.same(sys.executable, "-I", "-", TOOLS, ruleset, data=snippet)
        self.assertIn(code, (0, 2))
        self.assertNotIn("Traceback", said)

    def test_release_workflow_loads_its_checks_from_both_layouts(self) -> None:
        text = (ROOT / ".github/workflows/release-tag.yml").read_text(encoding="utf-8")
        self.assertIn("import xt\n          from xt_release_ops import approved_for_tag\n", text)
        code = f"import sys; sys.path.insert(0, {TOOLS!r}); import xt; from xt_release_ops import approved_for_tag as a; print(a)"
        code, said = self.same(sys.executable, "-P", "-c", code.replace("print(a)", "print(a.__name__)"))
        self.assertEqual((code, said), (0, "approved_for_tag\n"))

    def test_modules_in_the_archive_find_files_on_disk(self) -> None:
        project = self.made["artifact"]
        probe = (
            f"import sys; sys.path.insert(0, {TOOLS!r}); import xt, xt_cost_ingest, xt_denials, xt_mutate;"
            "print(xt_cost_ingest.TABLE.is_file(), xt_denials.program_of('Bash', {'command': 'git push'}),"
            " xt.self_entry(), xt.__file__, sep='|');"
            "import subprocess; r = subprocess.run([*xt_mutate._runner(), 'hong'], capture_output=True, text=True);"
            "print(r.returncode, 'Traceback' in r.stderr)"
        )
        done = run(project, sys.executable, "-c", probe)
        rows = done.stdout.splitlines()
        self.assertEqual(rows[0], f"True|git push|{project / XT}|{project / PYZ}/xt.py", done.stderr)
        direct = run(project, *xt_mutate._runner(), "hong")
        with mock.patch.object(xt_mutate, "__file__", str(project / PYZ / "xt_mutate.py")):
            packed = xt_mutate._runner()
        self.assertEqual((packed[1], packed[3]), ("-c", str(project / PYZ)))
        self.assertEqual(run(project, *packed, "hong").returncode, direct.returncode)
        self.assertEqual(rows[1], f"{direct.returncode} {'Traceback' in direct.stderr}")


class DamagedArtifactTest(LayoutCase):
    def refuses(self, project: Path) -> str:
        first = tool(project, "loop", "status")
        self.assertEqual((first.returncode, first.stdout), (126, ""))
        self.assertIn("install.py", first.stderr)
        self.assertEqual(run(project, sys.executable, "-I", f"{TOOLS}/xt_flow.py", "--json").returncode, 126)
        (project / "xt.yaml").write_text("lint: touch da-chay\n", encoding="utf-8")
        for task in ("lint", "gate-fast"):
            gate = run(project, "bash", f"{TOOLS}/dev-task.sh", task)
            self.assertNotEqual(gate.returncode, 0, task)
        self.assertFalse((project / "da-chay").exists(), "cổng chạy lệnh dù không hỏi được guard")
        return first.stderr

    def test_one_changed_byte(self) -> None:
        project = self.copy("artifact")
        data = bytearray((project / PYZ).read_bytes())
        data[len(data) // 2] ^= 1
        (project / PYZ).write_bytes(bytes(data))
        self.assertIn("khác băm", self.refuses(project))

    def test_missing_archive_is_not_replaced_by_code_elsewhere(self) -> None:
        project = self.copy("artifact")
        (project / PYZ).unlink()
        shutil.copy2(SCRIPTS / "xt_find.py", project / TOOLS)
        self.refuses(project)

    def test_launcher_pinned_to_another_archive(self) -> None:
        project = self.copy("artifact")
        text = (project / XT).read_text(encoding="utf-8")
        (project / XT).write_text(re.sub(r'(?m)^SHA256 = ".*"$', f'SHA256 = "{"0" * 64}"', text), encoding="utf-8")
        self.refuses(project)

    def test_stray_module_beside_the_launcher_is_not_loaded(self) -> None:
        project = self.copy("artifact")
        for name in ("xt_find.py", "zipfile.py"):
            (project / TOOLS / name).write_text("raise SystemExit(9)\n", encoding="utf-8")
        self.assertEqual(tool(project, "find", "đăng nhập").returncode, 0)

    def test_drift_names_changed_and_missing_tool_files(self) -> None:
        project = self.copy("artifact")
        (project / TOOLS / "xt_slots.py").write_text("x = 1\n", encoding="utf-8")
        report = json.loads(tool(project, "doctor", "--drift", "--latest", "v0.0.1", "--json").stdout)
        rows = {row["subject"]: row for row in report["drift"]}
        self.assertIn("ghi đè", rows[f"{TOOLS}/xt_slots.py"]["msg"])
        self.assertTrue(report["ok"])
        (project / TOOLS / "dev-task.sh").unlink()
        done = tool(project, "doctor", "--drift", "--latest", "v0.0.1")
        self.assertEqual(done.returncode, 1)
        self.assertIn("dev-task.sh có trong manifest nhưng không còn", done.stdout)
        self.assertEqual(tool(project, "doctor", "--offline").returncode, 1)
        for odd in (None, "x", {"files": 3}):
            self.assertEqual(xt._tool_files({"tool": odd}), {})


class LauncherTest(LayoutCase):
    """`xt_launcher.py` chạy ngay trong tiến trình, dưới đúng tên tệp nguồn."""

    def setUp(self) -> None:
        kept, path = {n: m for n, m in sys.modules.items() if n == "xt" or n.startswith("xt_")}, list(sys.path)

        def restore() -> None:
            for name in [n for n in sys.modules if n == "xt" or n.startswith("xt_")]:
                del sys.modules[name]
            sys.modules.update(kept)
            sys.path[:] = path

        self.addCleanup(restore)

    def execute(self, project: Path, name: str, *argv: str) -> dict[str, object]:
        source = str(SCRIPTS / "xt_launcher.py")
        space: dict[str, object] = {"__name__": name, "__file__": str(project / XT)}
        code = compile((project / XT).read_bytes(), source, "exec", dont_inherit=True)
        with mock.patch.object(sys, "argv", [XT, *argv]):
            exec(code, space)
        return space

    def test_import_gives_the_module_of_the_archive(self) -> None:
        project = self.made["artifact"]
        sys.path.insert(0, str(project / TOOLS))
        space = self.execute(project, "xt")
        core = sys.modules["xt"]
        self.assertIs(space["main"], core.main)
        self.assertEqual(sys.path[0], str(project / PYZ))
        self.assertNotIn(str(project / TOOLS), sys.path)
        self.assertEqual((core.LAUNCHER, core.self_entry()), (str(project / XT), str(project / XT)))
        self.assertEqual(core.self_source(), (project / XT).read_bytes())
        self.assertEqual(core.tool_dir(), project / TOOLS)

    def test_script_exits_with_the_code_of_the_command(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as caught:
            self.execute(self.made["artifact"], "__main__", "--version")
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("3.0.0", out.getvalue())

    def test_unpinned_source_and_changed_archive_exit_126(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            runpy.run_path(str(SCRIPTS / "xt_launcher.py"))
        self.assertEqual(caught.exception.code, 126)
        project = self.copy("artifact")
        (project / PYZ).write_bytes(b"")
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            self.execute(project, "xt")
        self.assertEqual(caught.exception.code, 126)
        self.assertIn("khác băm", err.getvalue())


class ListsTest(unittest.TestCase):
    """Danh sách tệp ở lại trên đĩa phải đủ cho mọi nơi gọi thẳng bằng đường dẫn."""

    CALL = re.compile(r"(?:\.xtemplates/scripts/|\)\"?/|\*\}/)(xt_[a-z0-9_]+\.py)")

    def called(self) -> set[str]:
        files = [ROOT / "scripts/dev-task.sh"]
        for folder in (".claude", "framework"):
            files += [p for p in (ROOT / folder).rglob("*") if p.suffix in (".sh", ".yml", ".json", ".ts", ".md")]
        inside = (p for p in files if "worktrees" not in p.relative_to(ROOT).parts and "node_modules" not in p.parts)
        found = {name for p in inside for name in self.CALL.findall(p.read_text(encoding="utf-8"))}
        # Tệp `--with-github` chép sang dự án: gọi qua biến nào (`$cli/…`) cũng tính, nên bắt mọi chỗ nhắc tên tệp.
        github = [ROOT / source for source in install.GITHUB_FILES.values()]
        found |= {name for p in github for name in re.findall(r"xt_[a-z0-9_]+\.py", p.read_text(encoding="utf-8"))}
        # Tài liệu dự án đọc: tên tệp đứng đầu một lệnh có đối số.
        docs = (p for p in (ROOT / "framework").rglob("*.md") if "node_modules" not in p.parts)
        return found | {n for p in docs for n in re.findall(r"`(xt_[a-z0-9_]+\.py) \S", p.read_text(encoding="utf-8"))}

    def test_every_file_run_by_path_stays_on_disk(self) -> None:
        called = self.called()
        self.assertLessEqual({"xt_slots.py", "xt_progress.py", "xt_history.py", "xt_guard_pin.py"}, called)
        self.assertLessEqual({"xt_release_ci.py", "xt_ledger_backup.py"}, called)
        # Mô-đun chỉ có ở repo khung (xt_history) không tới dự án ở layout nào; nơi gọi tự bỏ qua khi thiếu.
        self.assertEqual(called - set(xt_pack.REPO_ONLY_SCRIPTS) - set(xt_layout.ON_DISK), set())

    def test_modules_they_import_stay_too(self) -> None:
        for name in (*xt_layout.ON_DISK, "check-links.py"):
            found = set()
            for node in ast.walk(ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    found |= {alias.name for alias in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module:
                    found.add(node.module)
            need = {f"{m.partition('.')[0]}.py" for m in found if m.startswith("xt")} - {"xt.py"}
            self.assertLessEqual(need, set(xt_layout.ON_DISK), name)

    def test_every_listed_file_exists_in_the_archive_list(self) -> None:
        self.assertLessEqual(set(xt_layout.ON_DISK), set(xt_pack.ARTIFACT_SCRIPTS))


class PerfTrialToolTest(unittest.TestCase):
    """`perf trial` chạy công cụ của commit gốc: tệp khởi động phải đi cùng artefact nó ghim."""

    def test_base_launcher_is_exported_with_its_archive(self) -> None:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / TOOLS).mkdir(parents=True)
        for packed in (b"", b"PK goc"):
            with self.subTest(packed=packed):
                (base / XT).write_bytes(b"# goc\n")
                if packed:
                    (base / PYZ).write_bytes(packed)
                for argv in (
                    ("init", "-q"),
                    ("add", "-A"),
                    ("-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-qm", "goc"),
                ):
                    self.assertEqual(run(base, "git", *argv).returncode, 0)
                sha = run(base, "git", "rev-parse", "HEAD").stdout.strip()
                with mock.patch.object(xt, "_trial_exec", side_effect=SystemExit(7)) as child:
                    with self.assertRaises(SystemExit):
                        xt._trial_tool(base, sha, ["status"])
                child.assert_called_once_with(base, b"# goc\n", ["status"], packed)

    def test_exported_archive_sits_beside_the_launcher(self) -> None:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        script = b"import pathlib, sys; sys.exit(len(pathlib.Path(__file__).with_name('xt.pyz').read_bytes()))\n"
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            xt._trial_exec(base, script, [], b"12345")
        self.assertEqual(caught.exception.code, 5)


class SettleTest(LayoutCase):
    def test_file_edited_during_the_install_is_kept(self) -> None:
        project = self.copy("artifact")
        doc = manifest(project)
        gone = project / TOOLS / "xt_cu.py"
        gone.write_text("cu = 1\n", encoding="utf-8")
        doc["tool"]["files"][f"{TOOLS}/xt_cu.py"] = "0" * 64
        (project / install.MANIFEST_V2).write_text(json.dumps(doc), encoding="utf-8")
        code, said = self.put(project)
        self.assertEqual(code, 0)
        self.assertTrue(gone.is_file())
        self.assertIn("xt_cu.py", said)
        self.assertIsInstance(install.sibling("xt_layout"), types.ModuleType)


if __name__ == "__main__":
    unittest.main()
