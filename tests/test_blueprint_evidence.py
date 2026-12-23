"""T-5818 (R-30): lệnh `— Kiểm:` của các MUST trong BLUEPRINT.md phải đo đúng mệnh đề của mục.

`MutationTest` làm hỏng mệnh đề của từng mục trên bản chép tạm rồi chạy lại đúng lệnh ghi trong BLUEPRINT.md: chỉ lệnh của mục đó
đỏ, và đỏ vì lý do đã khai. Các lớp còn lại là test mà những lệnh kiểm đó gọi, khi chưa có test nào khác đo mệnh đề."""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import xt
import xt_help_examples
from git_fixture import fixture_git, init_git_fixture
from test_ci import CI, DRAFT_SKIP, RULESET, WORKFLOWS, ci_jobs, ci_steps, job_key, required_checks

from xt_eng import typecheck_scope

RUNBOOK = ROOT / "docs/ops/RUNBOOK-PR-STEWARD.md"
PIN = re.compile(r"^([A-Za-z0-9._-]+)==(\S+)", re.M)


class Mutation(NamedTuple):
    path: str
    change: Callable[[str], str]
    why: str  # biểu thức phải thấy trong đầu ra: đỏ đúng chỗ, không đỏ vì bản chép hỏng


def swap(old: str, new: str) -> Callable[[str], str]:
    return lambda text: text.replace(old, new, 1)


def sub(pattern: str, new: str) -> Callable[[str], str]:
    return lambda text: re.sub(pattern, new, text, count=1, flags=re.M)


# Mỗi mục một cách làm sai mệnh đề mà lệnh kiểm cũ của mục đó vẫn xanh (PRF-CLI-005: lệnh cũ đã đỏ từ T-5816 ở nhánh hỏi git,
# nên đột biến đánh vào nhánh bản cài mà nó chưa phủ).
MUTATIONS: dict[str, Mutation] = {
    # Ghi hỏng ở tệp thứ hai mà không trả lại tệp thứ nhất.
    "BASE-DATA-009": Mutation(
        "scripts/xt_blueprint_pair.py", swap('        _settle(core, folder, tried, ("old",))\n', ""), "CrashTest"
    ),
    # Một tệp khoá không còn được quét lỗ hổng.
    "BASE-DEP-004": Mutation(
        ".github/workflows/dep-audit.yml", swap(" -r requirements-e2e.txt", ""), "requirements-e2e.txt"
    ),
    # Thêm một gói mà không ghi license và lý do ở đâu.
    "BASE-DEP-006": Mutation(
        "requirements-dev.txt", lambda text: text + "goi-chua-khai==1.0.0 \\\n    --hash=sha256:00\n", "goi-chua-khai"
    ),
    "BASE-DOC-003": Mutation(
        "docs/adr/0184-guard-covers-powershell-and-mcp.md",
        sub(r"^## Hệ quả.*$", "## Ghi chú"),
        r"0184-.*thiếu đề mục: hệ quả",
    ),
    "BASE-DOC-004": Mutation(
        "docs/ops/RUNBOOK-PR-STEWARD.md", sub(r"^## 3\. Tắt khẩn và khôi phục$", "## 3. Ghi chú"), "Tắt khẩn"
    ),
    "BASE-ERR-004": Mutation(
        "scripts/xt_distribution.py", swap("urlopen(Request(url), timeout=60)", "urlopen(Request(url))"), "urlopen"
    ),
    "BASE-ERR-007": Mutation(
        "scripts/xt.py", swap("for rx, repl in SECRET_PATTERNS:", "for rx, repl in ():"), "test_redact_common_secrets"
    ),
    # Typecheck thu còn một tệp, vẫn `--strict`.
    "BASE-GATE-004": Mutation(
        "xt.yaml",
        sub(r"^typecheck: .*$", "typecheck: python3 -m mypy --strict --python-version 3.13 scripts/xt.py"),
        r"guard\.py: không nằm trong lệnh typecheck",
    ),
    # CI bỏ một phần mười bộ test mà các job vẫn xanh.
    "BASE-GATE-005": Mutation(
        ".github/workflows/ci.yml", swap("shard: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]", "shard: [1, 2, 3, 4, 5]"), "shard"
    ),
    "PRF-CLI-002": Mutation(
        "scripts/xt_help_examples.py", sub(r'^    "pr next": .*\n', ""), r"'pr next': 'thiếu ví dụ'"
    ),
    "PRF-CLI-005": Mutation(
        "scripts/xt_distribution.py",
        swap("version, commit, date = found.groups()", "version, commit, date = found[1], None, None"),
        "test_version_text_reads_commit_and_date",
    ),
    # `--dry-run` xoá thật.
    "PRF-CLI-007": Mutation(
        "scripts/xt_tmpclean.py", swap("if not dry_run:\n", "if True:\n"), "test_explicit_own_prefix_and_dry_run"
    ),
}


def commands() -> dict[str, str]:
    return {c["id"]: c["cmd"] for c in xt.blueprint_checks(ROOT / "BLUEPRINT.md")["checks"]}


def child_env() -> dict[str, str]:
    """Bản chép tự là một repo: bỏ biến trỏ về repo gốc, biến của phiên và biến đo coverage (bản chép không được đo)."""
    drop = ("GIT_", "XT_", "COVERAGE_", "CLAUDE_PROJECT_DIR", "PYTHONPATH")
    return {k: v for k, v in os.environ.items() if not k.startswith(drop)}


def run_check(tree: Path, command: str) -> tuple[int, str]:
    done = subprocess.run(
        ["bash", "-o", "pipefail", "-c", command],
        cwd=tree,
        env=child_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=600,  # chống treo
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


def tracked(root: Path) -> list[str]:
    """Tệp git theo dõi cùng tệp mới chưa add (cổng commit chạy trước khi chúng vào index), đường dẫn tương đối."""
    cmd = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=60).stdout
    return [rel for rel in out.split("\0") if rel and (root / rel).is_file()]


def copy_tree(dst: Path) -> None:
    for rel in tracked(ROOT):
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst / rel, follow_symlinks=False)
    init_git_fixture(dst)
    fixture_git(dst, "add", "-A")
    fixture_git(dst, "commit", "-q", "-m", "chore: ban chep")


def mutate(base: Path, dst: Path, mutations: Iterable[Mutation]) -> None:
    """Bản chép bằng liên kết cứng; tệp bị đổi được tạo mới nên bản gốc và các bản khác giữ nguyên."""
    shutil.copytree(base, dst, copy_function=os.link, symlinks=True)
    for mutation in mutations:
        path = dst / mutation.path
        before = path.read_text(encoding="utf-8")
        after = mutation.change(before)
        if after == before:
            raise AssertionError(f"đột biến không đổi gì ở {mutation.path}: mã đã khác, viết lại đột biến")
        path.unlink()
        path.write_text(after, encoding="utf-8")


class MutationTest(unittest.TestCase):
    def test_each_mutation_turns_exactly_its_own_check_red(self) -> None:
        """Mỗi lệnh chạy ba lần: bản nguyên vẹn (xanh), bản chỉ có đột biến của mục (đỏ), bản có mọi đột biến TRỪ của mục
        (xanh). Lượt thứ ba chứng minh không đột biến nào khác làm lệnh này đỏ, thay cho chạy đủ mọi cặp."""
        checks = {key: cmd for key, cmd in commands().items() if key in MUTATIONS}
        self.assertEqual(sorted(checks), sorted(MUTATIONS))
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-evidence-")))
        base = tmp / "goc"
        base.mkdir()
        copy_tree(base)

        def changed(item: str) -> tuple[tuple[int, str], tuple[int, str]]:
            only, others = tmp / f"{item}-rieng", tmp / f"{item}-con-lai"
            mutate(base, only, [MUTATIONS[item]])
            mutate(base, others, [m for key, m in MUTATIONS.items() if key != item])
            return run_check(only, checks[item]), run_check(others, checks[item])

        with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
            # bản gốc chạy trước: các bản chép sau dùng lại bytecode đã dịch, chỉ dịch lại tệp bị đổi
            intact = list(pool.map(lambda item: run_check(base, checks[item]), checks))
            results = dict(zip(checks, zip(intact, pool.map(changed, checks), strict=True), strict=True))
        for item, (clean, (broken, rest)) in results.items():
            with self.subTest(item=item):
                self.assertEqual(clean[0], 0, f"bản chưa sửa phải xanh: {clean[1][-3000:]}")
                self.assertNotEqual(broken[0], 0, "đột biến làm sai mệnh đề mà lệnh kiểm vẫn xanh")
                self.assertRegex(broken[1], MUTATIONS[item].why)
                self.assertEqual(rest[0], 0, f"đột biến của mục khác làm lệnh này đỏ: {rest[1][-3000:]}")

    def test_a_mutation_that_changes_nothing_is_an_error(self) -> None:
        """Mã đổi chữ thì phép thay không còn trúng: phải báo, không được tính là đã đo."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-evidence-")))
        (tmp / "goc").mkdir()
        (tmp / "goc" / "a.txt").write_text("x\n", encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "không đổi gì ở a.txt"):
            mutate(tmp / "goc", tmp / "moi", [Mutation("a.txt", swap("y", "z"), "")])


class DependencyAuditTest(unittest.TestCase):
    """BASE-DEP-004: mọi tệp khoá được quét ở mỗi PR và hằng tuần, có lỗ hổng thì chặn merge."""

    def setUp(self) -> None:
        self.text = (WORKFLOWS / "dep-audit.yml").read_text(encoding="utf-8")
        self.jobs = ci_jobs(self.text)

    def test_runs_on_every_pr_and_at_least_weekly(self) -> None:
        self.assertRegex(self.text, r"(?m)^  pull_request:\s*\n  \S")  # không lọc theo nhánh hay đường dẫn
        crons = re.findall(r'(?m)^    - cron: "(\S+) (\S+) (\S+) (\S+) (\S+)"', self.text)
        self.assertTrue([c for c in crons if c[2:4] == ("*", "*")], "không có lịch chạy ít nhất mỗi tuần một lần")

    def test_a_finding_blocks_merge(self) -> None:
        required = required_checks(RULESET)
        for name, body in self.jobs.items():
            with self.subTest(job=name):
                self.assertIn(job_key(body, "name"), required)
                self.assertNotRegex(body, r"(?m)^\s*(?:- )?(?:if|continue-on-error):")
                self.assertNotRegex(body, r"\|\| *(?:true|:)|--ignore-registry-errors|--ignore-vuln")

    def test_every_lockfile_is_scanned(self) -> None:
        body = self.jobs["dep-audit"]
        scan = next(line for line in body.splitlines() if "run: pip-audit" in line and "cyclonedx" not in line)
        self.assertIn("--require-hashes --strict", scan)
        scanned = set(re.findall(r" -r (\S+)", scan))
        pins = {pin for rel in scanned for pin in PIN.findall((ROOT / rel).read_text(encoding="utf-8"))}
        steps = [step for job in self.jobs.values() for step in ci_steps(job)]
        for rel in tracked(ROOT):
            path = Path(rel)
            if re.fullmatch(r"requirements.*\.txt", path.name) and rel not in scanned:
                # tệp khoá của gói mẫu: được phép không quét riêng khi mọi ghim của nó đã nằm trong tệp được quét
                with self.subTest(lockfile=rel):
                    self.assertLessEqual(set(PIN.findall((ROOT / rel).read_text(encoding="utf-8"))), pins, rel)
            elif path.name in ("package-lock.json", "pnpm-lock.yaml"):
                tool = "npm audit " if path.name == "package-lock.json" else "pnpm audit "
                with self.subTest(lockfile=rel):
                    hits = [s for s in steps if f"run: {tool}" in s and re.search(rf"[ =]{path.parent}$", s, re.M)]
                    self.assertTrue(hits, f"{rel} không có bước quét")


class NewDependencyTest(unittest.TestCase):
    """BASE-DEP-006: gói mới phải có một dòng license và lý do dùng. Repo giữ các dòng đó ở docs/ops/DEPENDENCIES.md, mẫu PR
    nhắc điền; máy không đọc phần mô tả PR."""

    def test_pr_template_asks_for_every_field(self) -> None:
        text = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
        line = next((ln for ln in text.splitlines() if "Phụ thuộc mới" in ln), "")
        for field in ("tên", "license", "lý do", "thay thế đã xét"):
            self.assertIn(field, line)

    def test_every_pinned_package_is_recorded(self) -> None:
        doc = (ROOT / "docs/ops/DEPENDENCIES.md").read_text(encoding="utf-8")
        prose = "\n".join(ln for ln in doc.splitlines() if not ln.startswith("|"))
        for lock in sorted(ROOT.glob("requirements-*.txt")):
            with self.subTest(lock=lock.name):
                table = re.split(r"(?m)^## ", doc.partition(f"\n## `{lock.name}`")[2])[0]
                rows = re.findall(r"(?m)^\| ([A-Za-z0-9._-]+) \| [^|\n]+ \| [A-Z][^|\n]* \|", table)
                text = lock.read_text(encoding="utf-8")
                names = {name for name, _ in PIN.findall(text)}
                self.assertEqual(sorted(names - set(rows)), [], "gói đã ghim mà chưa có dòng license")
                # gói chọn trực tiếp (dòng "Sinh lại") cần lý do bằng chữ, không chỉ một hàng trong bảng
                for direct in re.findall(r"([a-z0-9-]+)==[A-Z]\b", text.replace("\\n", " ")):
                    self.assertTrue(direct in prose, f"{direct}: chưa ghi lý do dùng")


class RunbookTest(unittest.TestCase):
    """BASE-DOC-004: runbook của dịch vụ duy nhất chạy liên tục đủ phần và không lệch workflow, CLI."""

    def setUp(self) -> None:
        self.text = RUNBOOK.read_text(encoding="utf-8")

    def test_has_every_required_part(self) -> None:
        for part in (
            r"^## .*khi nào chạy$",
            r"rollback = revert commit",
            r"^## .*Triệu chứng và chẩn đoán$",
            r"^\| Triệu chứng \| Nguyên nhân hay gặp \| Xử lý \|$",
            r"^## .*Tắt khẩn và khôi phục$",
            r"Liên hệ trực: \S",
            r"^Bí mật: ",
        ):
            with self.subTest(part=part):
                self.assertRegex(self.text, re.compile(part, re.M))

    def test_names_every_secret_and_variable_of_the_services(self) -> None:
        used = {
            name
            for flow in ("pr-steward.yml", "release-tag.yml")
            for name in re.findall(r"\b(?:secrets|vars)\.([A-Z_]+)", (WORKFLOWS / flow).read_text(encoding="utf-8"))
        }
        self.assertIn("XT_STEWARD_TOKEN", used)
        self.assertEqual(sorted(name for name in used if f"`{name}`" not in self.text), [])

    def test_commands_exist(self) -> None:
        found = [
            line.split("#")[0].split()[2:]
            for block in re.findall(r"(?s)```bash\n(.*?)```", self.text)
            for line in block.splitlines()
            if line.startswith("python3 scripts/xt.py ")
        ]
        self.assertGreaterEqual(len(found), 3)
        for words in found:
            with self.subTest(command=" ".join(words)):
                xt.build_parser().parse_args([w.replace("<N>", "1") for w in words])
        for flow in re.findall(r"gh workflow (?:run|enable|disable) ([\w-]+\.yml)", self.text):
            self.assertTrue((WORKFLOWS / flow).is_file(), flow)


NETWORK_CALLS = frozenset({"urlopen", "HTTPConnection", "HTTPSConnection", "create_connection"})
BOUNDED_WAITS = frozenset({"wait", "communicate", "result"})
# Công cụ đo của repo khung chạy lệnh do người gõ và chờ tới khi lệnh xong; chưa có cờ đặt hạn.
UNBOUNDED_POPEN = ["scripts/xt_resource_baseline.py: run_sample"]


def called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def has_timeout(node: ast.Call, positional: bool = False) -> bool:
    given = [k.value for k in node.keywords if k.arg == "timeout"] or (node.args if positional else [])
    return any(not (isinstance(v, ast.Constant) and v.value is None) for v in given)


def functions(tree: ast.Module) -> Iterator[ast.FunctionDef]:
    yield from (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))


def calls(node: ast.AST) -> list[ast.Call]:
    return [n for n in ast.walk(node) if isinstance(n, ast.Call)]


class OutboundTimeoutTest(unittest.TestCase):
    """BASE-ERR-004: phần `static-check subprocess-timeout` không xét, là lời gọi mạng và `Popen`."""

    def setUp(self) -> None:
        files = [*(ROOT / "scripts").rglob("*.py"), *(ROOT / ".claude/hooks").glob("*.py")]
        texts = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in sorted(files)}
        names = re.compile(rf"\b(?:Popen|{'|'.join(sorted(NETWORK_CALLS))})\b")
        self.trees = {rel: ast.parse(text) for rel, text in texts.items() if names.search(text)}

    def test_every_network_call_has_a_timeout(self) -> None:
        found = [(rel, c) for rel, tree in self.trees.items() for c in calls(tree) if called(c) in NETWORK_CALLS]
        self.assertGreaterEqual(len(found), 4)
        self.assertEqual([f"{rel}:{c.lineno}: {called(c)}" for rel, c in found if not has_timeout(c)], [])

    def test_every_popen_is_waited_on_with_a_limit(self) -> None:
        opened = [
            (f"{rel}: {f.name}", calls(f))
            for rel, tree in self.trees.items()
            for f in functions(tree)
            if any(called(c) == "Popen" for c in calls(f))
        ]
        self.assertGreaterEqual(len(opened), 8)
        endless = [
            name
            for name, inside in opened
            if not any(called(c) in BOUNDED_WAITS and has_timeout(c, True) for c in inside)
        ]
        self.assertEqual(endless, UNBOUNDED_POPEN)


class StrictTypecheckTest(unittest.TestCase):
    """BASE-GATE-004: mypy strict phủ mọi tệp Python của khung, không có tệp cấu hình nào nới lỏng."""

    def test_every_module_is_under_mypy_strict(self) -> None:
        self.assertTrue(typecheck_scope.typecheck_scope(ROOT).strict)
        found = [f"{f.path}: {f.detail}" for f in typecheck_scope.scan(ROOT).findings if f.check == "typecheck"]
        self.assertEqual(found, [])

    def test_nothing_relaxes_strict(self) -> None:
        for name in ("mypy.ini", ".mypy.ini", "setup.cfg", "pyproject.toml"):
            self.assertFalse((ROOT / name).exists(), f"{name} có thể nới mypy")
        command = xt._xt_keys(ROOT)["typecheck"]
        self.assertNotRegex(
            command, r"--(?:allow|no-strict|no-warn|ignore|follow-imports|disable-error|exclude|config)"
        )


class FullSuiteTest(unittest.TestCase):
    """BASE-GATE-005: CI chạy mọi lớp test ở mỗi PR."""

    def test_the_listing_names_every_test_class(self) -> None:
        listed = run_check(ROOT, xt._xt_keys(ROOT)["test_list"])
        self.assertEqual(listed[0], 0, listed[1][-2000:])
        written = {
            f"tests.{path.stem}.{node.name}"
            for path in (ROOT / "tests").glob("test_*.py")
            for node in ast.parse(path.read_text(encoding="utf-8")).body
            if isinstance(node, ast.ClassDef)
            and node.bases  # lớp không kế thừa gì là khuôn, chạy qua lớp con
            and any(isinstance(f, ast.FunctionDef) and f.name.startswith("test_") for f in node.body)
        }
        self.assertGreater(len(written), 1000)
        self.assertEqual(sorted(written - set(listed[1].split())), [])

    def test_ci_runs_the_suite_on_every_pr_to_main(self) -> None:
        text = CI.read_text(encoding="utf-8")
        trigger = re.sub(r"(?m)^\s*#.*\n", "", text.partition("\n  pull_request:\n")[2].partition("\n\n")[0])
        self.assertNotRegex(trigger, r"\bpaths(?:-ignore)?:")
        jobs = ci_jobs(text)
        for name in ("test", "coverage"):
            with self.subTest(job=name):
                self.assertNotIn("continue-on-error", jobs[name])
                self.assertIn(job_key(jobs[name], "if"), ("", DRAFT_SKIP))
                self.assertIn(name, job_key(jobs["quality"], "needs"))
        self.assertIn("quality", required_checks(RULESET))


def parsers(parser: argparse.ArgumentParser, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], bool]]:
    """(đường lệnh, thiếu tham số thì phải báo lỗi) của mọi lệnh và nhóm lệnh."""
    groups = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    needed = [a for a in parser._actions if a.required]
    yield path, bool(needed) or any(g.required for g in parser._mutually_exclusive_groups)
    for group in groups:
        for name, child in group.choices.items():
            yield from parsers(child, (*path, name))


class HelpEverywhereTest(unittest.TestCase):
    """PRF-CLI-002: `--help` ở mọi lệnh và nhóm lệnh; thiếu tham số thì in cách dùng, thoát khác 0, không treo."""

    def answer(self, parser: argparse.ArgumentParser, *argv: str) -> tuple[object, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stop:
            parser.parse_args(argv)
        return stop.exception.code, out.getvalue(), err.getvalue()

    def test_help_and_missing_arguments(self) -> None:
        parser = xt.build_parser()
        tree = list(parsers(parser))
        self.assertGreater(len(tree), len(xt_help_examples.EXAMPLES))
        for path, needs in tree:
            with self.subTest(command=" ".join(path)):
                code, out, _ = self.answer(parser, *path, "--help")
                self.assertEqual((code, out[:6]), (0, "usage:"))
                if needs:
                    code, out, err = self.answer(parser, *path)
                    self.assertEqual((code, out, err[:6]), (2, "", "usage:"))

    def test_bare_command_does_not_wait_for_stdin(self) -> None:
        reader, writer = os.pipe()  # đầu ghi vẫn mở: lệnh nào đọc stdin thì sẽ treo
        try:
            cmd = [sys.executable, str(ROOT / "scripts/xt.py")]
            done = subprocess.run(cmd, stdin=reader, capture_output=True, text=True, timeout=120, check=False)
        finally:
            os.close(reader)
            os.close(writer)
        self.assertEqual((done.returncode, done.stderr[:6]), (2, "usage:"))


if __name__ == "__main__":
    unittest.main()
