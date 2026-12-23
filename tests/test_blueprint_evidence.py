"""T-5818 (R-30): lệnh `— Kiểm:` của các MUST trong BLUEPRINT.md phải đo đúng mệnh đề của mục.

`MutationTest` làm hỏng mệnh đề của từng mục trên bản chép tạm rồi chạy lại đúng lệnh ghi trong BLUEPRINT.md: trong 12 mục ở đây chỉ
lệnh của mục đó đỏ, và đỏ vì lý do đã khai. So với mục ngoài nhóm thì có hai chỗ trùng đã biết: đột biến của BASE-DEP-006 làm đỏ cả
BASE-DEP-005, đột biến của BASE-GATE-005 làm đỏ cả BASE-DEP-003. `VariantTest` giữ các cách phá mà vòng rà đã tìm ra. Các lớp còn lại là test mà những lệnh kiểm đó gọi, khi chưa có test nào khác đo mệnh đề."""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import json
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
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import xt
import xt_help_examples
from git_fixture import fixture_git, init_git_fixture
from test_ci import CI, DRAFT_SKIP, RULESET, WORKFLOWS, ci_jobs, ci_steps, flow_list, job_key, required_checks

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


class Variant(NamedTuple):
    item: str
    test: str  # test trong lệnh kiểm của mục phải đỏ; rỗng: chạy cả lệnh
    mutation: Mutation
    also: tuple[Mutation, ...] = ()  # đổi kèm để cách phá không bị bắt vì lý do khác


OWN_TESTS = {
    "BASE-DEP-004": "DependencyAuditTest",
    "BASE-DEP-006": "NewDependencyTest",
    "BASE-DOC-004": "RunbookTest",
    "BASE-ERR-004": "OutboundTimeoutTest",
    "BASE-ERR-007": "RedactionTest",
    "BASE-GATE-004": "StrictTypecheckTest",
    "BASE-GATE-005": "FullSuiteTest",
    "PRF-CLI-002": "HelpEverywhereTest",
}


def own(item: str, path: str, change: Callable[[str], str], why: str, *also: Mutation) -> Variant:
    return Variant(item, f"tests.test_blueprint_evidence.{OWN_TESTS[item]}", Mutation(path, change, why), also)


CI_FILE, DEP_AUDIT = ".github/workflows/ci.yml", ".github/workflows/dep-audit.yml"
DEPS, STEWARD = "docs/ops/DEPENDENCIES.md", "docs/ops/RUNBOOK-PR-STEWARD.md"
SCAN = " -r requirements-e2e.txt\n"  # cuối dòng quét của pip-audit
NEW_PIN = " \\\n    --hash=sha256:00\n"
NO_HELP = swap("argparse.ArgumentParser(", "argparse.ArgumentParser(add_help=False, ")


def licensed(name: str, first: str) -> Mutation:
    """Hàng license hợp lệ cho gói mới, đặt trước hàng của gói `first`: chỉ còn thiếu lý do dùng."""
    return Mutation(DEPS, sub(rf"^(?=\| {first} \| [\d.]+ \|)", f"| {name} | 1.0.0 | MIT | x |\\n"), "")


# Cách phá khác mà vòng rà T-5818 thấy lệnh kiểm vẫn xanh. Mỗi cách chỉ chạy test được nêu, không chạy lại cả lệnh.
VARIANTS: dict[str, Variant] = {
    "khoá cặp tệp không khoá gì": Variant(
        "BASE-DATA-009",
        "tests.test_blueprint_pair.LockTest.test_busy_lock_times_out",
        Mutation(
            "scripts/xt_blueprint_pair.py", swap("fc.flock(fd, fc.LOCK_EX | fc.LOCK_NB)", "pass"), "test_busy_lock"
        ),
    ),
    "trình cài đè tệp của người dùng": Variant(
        "PRF-CLI-007",
        "tests.test_install.InstallTest.test_does_not_overwrite_user_files",
        Mutation("scripts/install.py", swap("if not dst.exists() or force:", "if True:"), "của tôi"),
    ),
    "ADR đặt tên không có số": Variant(
        "BASE-DOC-003", "", Mutation("docs/adr/ADR-moi.md", lambda _: "# x\n", "ADR-moi.md")
    ),
    "lỗ hổng bị nuốt bằng exit 0": own(
        "BASE-DEP-004", DEP_AUDIT, swap(SCAN, SCAN.replace("\n", " || exit 0\n")), "requirements-dev.txt"
    ),
    "lỗ hổng bị nuốt bằng echo": own(
        "BASE-DEP-004", DEP_AUDIT, swap(SCAN, SCAN.replace("\n", " || echo co-lo-hong\n")), "requirements-dev.txt"
    ),
    "npm chỉ chặn mức critical": own(
        "BASE-DEP-004", DEP_AUDIT, swap("--audit-level=moderate", "--audit-level=critical"), "không có bước quét"
    ),
    "pnpm chỉ chặn mức critical": own(
        "BASE-DEP-004", DEP_AUDIT, swap("--audit-level moderate", "--audit-level critical"), "không có bước quét"
    ),
    "shell của bước nuốt mã thoát": own(
        "BASE-DEP-004",
        DEP_AUDIT,
        sub("^        run: pip-audit", "        shell: bash {0}\n        run: pip-audit"),
        "shell",
    ),
    "ruleset bị tắt": own(
        "BASE-DEP-004",
        ".github/rulesets/main.json",
        swap('"enforcement": "active"', '"enforcement": "disabled"'),
        "active",
    ),
    "bỏ lý do của một gói": own("BASE-DEP-006", DEPS, sub(r"^\| shellcheck-py \| `require.*\n", ""), "shellcheck-py"),
    "bỏ lý do của Playwright": own("BASE-DEP-006", DEPS, sub(r"^\| playwright \| `require.*\n", ""), "playwright"),
    "gói mới trùng chữ trong văn xuôi": own(
        "BASE-DEP-006",
        "requirements-dev.txt",
        lambda text: f"{text}wheel==1.0.0{NEW_PIN}",
        "wheel: chưa ghi lý do",
        licensed("wheel", "ruff"),
    ),
    "gói E2E mới không có lý do": own(
        "BASE-DEP-006",
        "requirements-e2e.txt",
        lambda text: f"{text}leftpad==1.0.0{NEW_PIN}",
        "leftpad: chưa ghi lý do",
        licensed("leftpad", "greenlet"),
    ),
    "license chưa rõ": own(
        "BASE-DEP-006", DEPS, sub(r"^(\| ruff \| [\d.]+ \|) MIT \|", r"\1 Chưa rõ |"), "ruff: license"
    ),
    "phần tắt khẩn chỉ còn đề mục": own(
        "BASE-DOC-004",
        STEWARD,
        lambda text: re.sub(r"(?s)(\n## 3\. Tắt khẩn và khôi phục\n).*?(?=\n## 4)", r"\1", text),
        "gh workflow disable",
    ),
    "bảng triệu chứng rỗng": own(
        "BASE-DOC-004",
        STEWARD,
        lambda text: re.sub(r"(?s)(\| Triệu chứng \|[^\n]*\n\|---[^\n]*\n).*?\n\n", r"\1\n", text),
        "triệu chứng",
    ),
    "lệnh trong bảng không có thật": own(
        "BASE-DOC-004", STEWARD, swap("xt.py pr reviewed --pr <N> --head", "xt.py pr daduyet --khong-co"), "daduyet"
    ),
    "lệnh ở mục 1 không có thật": own(
        "BASE-DOC-004", STEWARD, swap("pr steward --apply", "pr quan-gia --lam-that"), "quan-gia"
    ),
    "communicate không hạn": own(
        "BASE-ERR-004", "scripts/xt.py", swap("communicate(data, timeout=timeout)", "communicate(data)"), "trial_run"
    ),
    "opener mở URL không hạn": own(
        "BASE-ERR-004", "scripts/check-links.py", swap("op.open(req, timeout=timeout)", "op.open(req)"), "check-links"
    ),
    "lệnh đo tài nguyên không hạn": own(
        "BASE-ERR-004", "scripts/xt_resource_baseline.py", swap(", timeout=timeout)\n", ")\n"), "run_sample"
    ),
    "tải Python không hạn": own(
        "BASE-ERR-004", "scripts/dev-task.sh", swap('UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-60}" ', ""), "uv python"
    ),
    "cài gói không hạn": own("BASE-ERR-004", "scripts/dev-task.sh", swap(" --timeout 60 ", " "), "pip install"),
    "gh trong script quyền không hạn": own(
        "BASE-ERR-004", "scripts/xt-perm-setup.sh", swap("timeout=float(sys.argv[1])", "timeout=None"), "quá hạn"
    ),
    "bỏ mẫu che giá trị trong nháy đơn": own("BASE-ERR-007", "scripts/xt.py", swap(r"\1'***'", r"\g<0>"), "nháy đơn"),
    "bỏ một tiền tố khoá": own("BASE-ERR-007", "scripts/xt.py", swap("|sk_live_|", "|"), "sk_live_"),
    "typecheck luôn xanh": own("BASE-GATE-004", "xt.yaml", sub("^(typecheck: .*)$", r"\1 || true"), "đúng một dạng"),
    "typecheck không chạy": own(
        "BASE-GATE-004", "xt.yaml", swap("typecheck: python3", "typecheck: true || python3"), "đúng một dạng"
    ),
    **{
        f"mypy nới bằng {flag}": own(
            "BASE-GATE-004", "xt.yaml", swap("mypy --strict", f"mypy --strict {flag}"), "đúng một dạng"
        )
        for flag in ("--no-check-untyped-defs", "--implicit-reexport", "--implicit-optional", "--no-extra-checks")
    },
    "chú thích tắt mypy cả tệp": own(
        "BASE-GATE-004", ".claude/hooks/guard.py", lambda text: "# mypy: ignore-errors\n" + text, "guard.py"
    ),
    "CI không chạy ở PR vào main": own(
        "BASE-GATE-005",
        CI_FILE,
        swap("pull_request:\n    branches: [main]", "pull_request:\n    branches: [x]"),
        "branches",
    ),
    "CI chỉ chạy lúc đóng PR": own(
        "BASE-GATE-005", CI_FILE, sub(r"^    types: \[.*\]$", "    types: [closed]"), "closed"
    ),
    "test đỏ mà mã thoát 0": own("BASE-GATE-005", "xt.yaml", sub("^(test_unit: .*; fi)$", r"\1 || true"), "test_unit"),
    "lệnh test chỉ chạy năm lớp": own("BASE-GATE-005", "xt.yaml", swap("| xargs", "| head -5 | xargs"), "head -5"),
    "lớp test bị bỏ qua": own(
        "BASE-GATE-005",
        "tests/test_static_check.py",
        swap("class AdrHeadingsKindTest(", '@unittest.skip("tam")\nclass AdrHeadingsKindTest('),
        "AdrHeadingsKindTest",
    ),
    "install.py mất --help": own("PRF-CLI-002", "scripts/install.py", NO_HELP, "install.py"),
    "check-links.py mất --help": own("PRF-CLI-002", "scripts/check-links.py", NO_HELP, "check-links.py"),
    "ví dụ bị đẩy xuống cuối trợ giúp": own(
        "PRF-CLI-002", "scripts/xt_help_examples.py", swap("leaf.description = ", "leaf.epilog = "), "ví dụ"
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
        before = path.read_text(encoding="utf-8") if path.exists() else ""  # đột biến được phép thêm tệp
        after = mutation.change(before)
        if after == before:
            raise AssertionError(f"đột biến không đổi gì ở {mutation.path}: mã đã khác, viết lại đột biến")
        path.unlink(missing_ok=True)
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


class VariantTest(unittest.TestCase):
    def test_each_known_way_around_a_check_is_caught(self) -> None:
        checks = commands()
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-evidence-")))
        base = tmp / "goc"
        base.mkdir()
        copy_tree(base)

        def command(variant: Variant) -> str:
            return f"python3 -m unittest -q {variant.test}" if variant.test else checks[variant.item]

        def broken(row: tuple[int, Variant]) -> tuple[int, str]:
            tree = tmp / str(row[0])
            mutate(base, tree, [row[1].mutation, *row[1].also])
            return run_check(tree, command(row[1]))

        with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
            once = sorted({command(v) for v in VARIANTS.values()})
            intact = dict(zip(once, pool.map(lambda cmd: run_check(base, cmd), once), strict=True))
            results = list(pool.map(broken, enumerate(VARIANTS.values())))
        for (name, variant), (code, out) in zip(VARIANTS.items(), results, strict=True):
            with self.subTest(variant=name, item=variant.item):
                clean = intact[command(variant)]
                self.assertEqual(clean[0], 0, f"bản chưa sửa phải xanh: {clean[1][-3000:]}")
                self.assertIn(variant.test, checks[variant.item].split() + [""], "test không nằm trong lệnh của mục")
                self.assertNotEqual(code, 0, "đột biến làm sai mệnh đề mà lệnh kiểm vẫn xanh")
                self.assertRegex(out, variant.mutation.why)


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
                self.assertNotRegex(body, r"(?m)^\s*(?:- )?(?:if|continue-on-error|shell|defaults):")
        ruleset = json.loads(RULESET.read_text(encoding="utf-8"))
        self.assertEqual(
            (ruleset["enforcement"], ruleset["bypass_actors"], ruleset["conditions"]["ref_name"]["include"]),
            ("active", [], ["~DEFAULT_BRANCH"]),
        )

    def test_every_lockfile_is_scanned(self) -> None:
        """So trọn dòng `run:`: thêm bất cứ gì sau lệnh quét (`|| …`, `; …`, cờ bỏ qua) thì không còn tính là đã quét."""
        steps = [step for job in self.jobs.values() for step in ci_steps(job)]
        runs = {step: found[1] for step in steps if (found := re.search(r"(?m)^\s+run: (\S.*)$", step))}
        pip = [
            r for r in runs.values() if re.fullmatch(r"pip-audit --require-hashes --strict --disable-pip( -r \S+)+", r)
        ]
        scanned = {rel for run in pip for rel in re.findall(r" -r (\S+)", run)}
        pins = {pin for rel in scanned for pin in PIN.findall((ROOT / rel).read_text(encoding="utf-8"))}
        level = "(?:low|moderate|high)"
        for rel in tracked(ROOT):
            path = Path(rel)
            if re.fullmatch(r"requirements.*\.txt", path.name) and rel not in scanned:
                # tệp khoá của gói mẫu: được phép không quét riêng khi mọi ghim của nó đã nằm trong tệp được quét
                with self.subTest(lockfile=rel):
                    self.assertLessEqual(set(PIN.findall((ROOT / rel).read_text(encoding="utf-8"))), pins, rel)
            elif path.name == "package-lock.json":
                want = f"npm audit --package-lock-only --ignore-scripts --audit-level={level} --prefix {path.parent}"
                with self.subTest(lockfile=rel):
                    self.assertTrue([r for r in runs.values() if re.fullmatch(want, r)], f"{rel} không có bước quét")
            elif path.name == "pnpm-lock.yaml":
                here = [r for step, r in runs.items() if f"working-directory: {path.parent}\n" in step]
                with self.subTest(lockfile=rel):
                    hits = [r for r in here if re.fullmatch(f"pnpm audit --audit-level {level}", r)]
                    self.assertTrue(hits, f"{rel} không có bước quét")


def direct_packages(lock: str) -> set[str]:
    """Gói không do gói đã ghim khác kéo theo. Thiếu dòng `# via` thì tính là chọn trực tiếp: thà đòi lý do thừa còn hơn sót."""
    blocks = {b.split("==")[0]: b for b in re.split(r"(?m)^(?=[A-Za-z0-9._-]+==)", lock)[1:]}
    return {
        name
        for name, block in blocks.items()
        if not blocks.keys() & set(re.findall(r"(?m)^    #(?: via)? +([a-z0-9][\w.-]*)$", block))
    }


def table_rows(doc: str, heading: str) -> dict[str, list[str]]:
    """Ô của từng hàng trong bảng dưới một đề mục, khoá là ô đầu."""
    section = re.split(r"(?m)^## ", doc.partition(f"\n## {heading}")[2])[0]
    rows = [[cell.strip() for cell in ln.strip("|").split("|")] for ln in section.splitlines() if ln.startswith("| ")]
    return {row[0]: row for row in rows}


class NewDependencyTest(unittest.TestCase):
    """BASE-DEP-006: gói mới phải có một dòng license và lý do dùng. Repo giữ các dòng đó ở docs/ops/DEPENDENCIES.md, mẫu PR
    nhắc điền; máy không đọc phần mô tả PR."""

    def setUp(self) -> None:
        self.doc = (ROOT / "docs/ops/DEPENDENCIES.md").read_text(encoding="utf-8")
        self.locks = {p.name: p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("requirements-*.txt"))}

    def test_pr_template_asks_for_every_field(self) -> None:
        text = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
        line = next((ln for ln in text.splitlines() if "Phụ thuộc mới" in ln), "")
        for field in ("tên", "license", "lý do", "thay thế đã xét"):
            self.assertIn(field, line)

    def test_every_pinned_package_has_an_accepted_license(self) -> None:
        policy = json.loads((ROOT / "license-allow.json").read_text(encoding="utf-8"))
        excepted = {(e["package"], e["license"]) for e in policy["exceptions"]}
        for lock, text in self.locks.items():
            rows = table_rows(self.doc, f"`{lock}`")
            for name, _ in PIN.findall(text):
                with self.subTest(lock=lock, package=name):
                    self.assertIn(name, rows, "gói đã ghim mà chưa có dòng license")
                    ids = re.split(r" (?:AND|OR) ", rows[name][2].split(" (")[0])
                    bad = [i for i in ids if i not in policy["allow"] and (name, i) not in excepted]
                    self.assertEqual(bad, [], f"{name}: license ngoài license-allow.json")

    def test_every_directly_chosen_package_has_a_reason(self) -> None:
        rows = table_rows(self.doc, "Gói chọn trực tiếp và lý do")
        for lock, text in self.locks.items():
            chosen = direct_packages(text)
            self.assertTrue(chosen, lock)
            for name in sorted(chosen):
                with self.subTest(lock=lock, package=name):
                    self.assertIn(name, rows, f"{name}: chưa ghi lý do dùng")
                    _, where, reason, stdlib = rows[name]
                    self.assertEqual(where, f"`{lock}`")
                    self.assertGreaterEqual(min(len(reason.split()), len(stdlib.split())), 4, "lý do quá ngắn")

    def test_a_package_without_a_known_parent_is_direct(self) -> None:
        lock = "a==1 \\\n    --hash=x\nb==1 \\\n    # via a\nc==1 \\\n    # via\n    #   a\n    #   b\nd==1 \\\n    # via la\n"
        self.assertEqual(direct_packages(lock), {"a", "d"})


def unknown_words(words: list[str]) -> list[str]:
    """Lệnh con và cờ không có thật trong một lệnh `xt.py`; không đòi đủ tham số vì văn xuôi hay trích lệnh rút gọn."""
    node, bad = xt.build_parser(), []
    for word in words:
        choices = next((a.choices for a in node._actions if isinstance(a, argparse._SubParsersAction)), {})
        if word in choices:
            node = choices[word]
        elif choices or (word.startswith("--") and word not in node._option_string_actions):
            bad.append(word)
            break
    return bad


class RunbookTest(unittest.TestCase):
    """BASE-DOC-004: runbook của dịch vụ duy nhất chạy liên tục đủ phần và không lệch workflow, CLI."""

    def setUp(self) -> None:
        self.text = RUNBOOK.read_text(encoding="utf-8")

    def test_has_every_required_part(self) -> None:
        for part in (
            r"^## .*khi nào chạy$",
            r"rollback = revert commit",
            r"^## .*Triệu chứng và chẩn đoán$",
            r"Liên hệ trực: \S",
            r"^Bí mật: ",
        ):
            with self.subTest(part=part):
                self.assertRegex(self.text, re.compile(part, re.M))

    def test_symptom_table_and_emergency_section_have_content(self) -> None:
        head = "| Triệu chứng | Nguyên nhân hay gặp | Xử lý |\n|---|---|---|\n"
        rows = [ln.strip("|").split("|") for ln in self.text.partition(head)[2].partition("\n\n")[0].splitlines()]
        full = [row for row in rows if len(row) >= 3 and all(len(cell.strip()) > 1 for cell in row)]
        self.assertGreaterEqual(len(full), 8, "bảng triệu chứng thiếu hàng")
        stop = self.text.partition("Tắt khẩn và khôi phục\n")[2].partition("\n## ")[0]
        for step in (
            "gh workflow disable pr-steward.yml",
            "gh run cancel",
            "xoá secret `XT_STEWARD_TOKEN`",
            "Khôi phục: `gh workflow enable pr-steward.yml`",
        ):
            with self.subTest(step=step):
                self.assertIn(step, stop, "phần Tắt khẩn và khôi phục thiếu bước")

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

    def test_commands_quoted_in_prose_exist(self) -> None:
        prose = re.sub(r"(?s)```.*?```", "", self.text)
        top = next(a.choices for a in xt.build_parser()._actions if isinstance(a, argparse._SubParsersAction))
        quoted = [span.split() for span in re.findall(r"`([^`\n]+)`", prose)]
        after = [words[i + 1 :] for words in quoted for i, w in enumerate(words) if w.endswith("xt.py")]
        found = [words for words in after if words] + [words for words in quoted if words[0] in top and len(words) > 1]
        self.assertGreaterEqual(len(found), 5)
        for words in found:
            with self.subTest(command=" ".join(words)):
                self.assertEqual(unknown_words(words), [])


NETWORK_CALLS = frozenset({"urlopen", "urlretrieve", "HTTPConnection", "HTTPSConnection", "create_connection"})
OPENER = re.compile(r"\b(?:build_opener|OpenerDirector)\b")
# Hàm chờ có hạn → vị trí của tham số hạn khi truyền không tên; `watch` (xt_resource_baseline) chỉ nhận theo tên.
BOUNDED_WAITS = {"wait": 0, "communicate": 1, "result": 0, "watch": None}
SHELL_NETWORK = re.compile(
    r"(?:^|&& |\|\| |; |\$\()(?:\w+=\S+ )*(?:\S+ -m )?"
    r"(curl|wget|pip install|uv python install|git (?:-C \S+ )?(?:fetch|pull|push|clone))\b"
)


def called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def has_timeout(node: ast.Call, position: int | None = None) -> bool:
    given = [k.value for k in node.keywords if k.arg == "timeout"]
    if position is not None:
        given += node.args[position : position + 1]
    return any(not (isinstance(v, ast.Constant) and v.value is None) for v in given)


def functions(tree: ast.Module) -> Iterator[ast.FunctionDef]:
    yield from (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))


def calls(node: ast.AST) -> list[ast.Call]:
    return [n for n in ast.walk(node) if isinstance(n, ast.Call)]


def opener_calls(tree: ast.Module) -> list[ast.Call]:
    """`X.open(…)` với X là opener của `urllib`: biến gán từ `build_opener(…)`, tham số kiểu `OpenerDirector`, hay gọi liền."""
    names = {
        ast.unparse(target)
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and OPENER.search(ast.unparse(node.value))
        for target in node.targets
    }
    names |= {
        a.arg for a in ast.walk(tree) if isinstance(a, ast.arg) and a.annotation and OPENER.search(ast.unparse(a))
    }
    return [
        c
        for c in calls(tree)
        if isinstance(c.func, ast.Attribute)
        and c.func.attr == "open"
        and ((owner := ast.unparse(c.func.value)) in names or OPENER.search(owner))
    ]


class OutboundTimeoutTest(unittest.TestCase):
    """BASE-ERR-004: phần `static-check subprocess-timeout` không xét: lời gọi mạng, `Popen` và script shell."""

    trees: dict[str, ast.Module]

    @classmethod
    def setUpClass(cls) -> None:
        files = [*(ROOT / "scripts").rglob("*.py"), *(ROOT / ".claude/hooks").glob("*.py")]
        texts = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in sorted(files)}
        names = re.compile(rf"\b(?:Popen|{'|'.join(sorted(NETWORK_CALLS))})\b|{OPENER.pattern}")
        cls.trees = {rel: ast.parse(text) for rel, text in texts.items() if names.search(text)}

    def test_every_network_call_has_a_timeout(self) -> None:
        found = [(rel, c) for rel, tree in self.trees.items() for c in calls(tree) if called(c) in NETWORK_CALLS]
        opened = [(rel, c) for rel, tree in self.trees.items() for c in opener_calls(tree)]
        self.assertGreaterEqual(len(found), 4)
        self.assertGreaterEqual(len(opened), 1)
        self.assertEqual([f"{rel}:{c.lineno}: {called(c)}" for rel, c in found + opened if not has_timeout(c)], [])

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
            if not any(called(c) in BOUNDED_WAITS and has_timeout(c, BOUNDED_WAITS[called(c)]) for c in inside)
        ]
        self.assertEqual(endless, [])

    def test_only_a_real_timeout_argument_counts(self) -> None:
        for source, bounded in (
            ("p.communicate(data)", False),
            ("p.communicate(data, 5)", True),
            ("p.communicate(timeout=None)", False),
            ("p.wait(5)", True),
            ("p.wait()", False),
        ):
            with self.subTest(source=source):
                call = calls(ast.parse(source))[0]
                self.assertEqual(has_timeout(call, BOUNDED_WAITS[called(call)]), bounded)

    def test_shell_scripts_download_with_a_timeout(self) -> None:
        found = [
            (f"{rel}:{n}: {hit[1]}", line)
            for rel in tracked(ROOT)
            if re.fullmatch(r"(?:scripts|\.claude/hooks)/[\w-]+\.sh", rel)
            for n, line in enumerate((ROOT / rel).read_text(encoding="utf-8").splitlines(), 1)
            if (hit := SHELL_NETWORK.search(line.strip()))
        ]
        self.assertEqual([where.rpartition(": ")[2] for where, _ in found], ["uv python install", "pip install"])
        bounded = re.compile(r"UV_HTTP_TIMEOUT=\S+ uv |pip install --timeout \d")
        self.assertEqual([where for where, line in found if not bounded.search(line)], [])

    def test_gh_in_the_permission_script_is_bounded(self) -> None:
        text = (ROOT / "scripts/xt-perm-setup.sh").read_text(encoding="utf-8")
        wrapper = re.search(r"(?ms)^gh\(\) \{.*?^\}$", text)
        self.assertIsNotNone(wrapper)
        assert wrapper is not None
        self.assertNotRegex(text, r"\b(?:command|exec|env|xargs) gh\b")  # đường vòng qua hàm bọc
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fake = tmp / "gh"
        fake.write_text('#!/bin/sh\n[ "$1" = treo ] && exec sleep 5\nexit 7\n', encoding="utf-8")
        fake.chmod(0o755)
        env = {**child_env(), "PATH": f"{tmp}:{os.environ['PATH']}"}
        for args, code, says in (("treo x", 1, "quá hạn 1 giây"), ("chay x", 7, "")):
            with self.subTest(args=args):
                script = f"{wrapper[0].replace('limit=60', 'limit=1')}\ngh {args}"
                cmd = ["bash", "-c", script]
                done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120, check=False)
                self.assertIn(says, done.stderr, "gh treo mà không báo quá hạn")
                self.assertEqual(done.returncode, code)


class RedactionTest(unittest.TestCase):
    """BASE-ERR-007: mỗi loại bí mật có một chuỗi giả, ghép lúc chạy để gitleaks không thấy literal giống bí mật."""

    BODY = "Ab1" * 12
    PREFIXES = (
        *("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_", "xoxa-", "xoxb-", "xoxp-", "xoxr-", "sk_live_"),
        *("sk_test_", "rk_live_", "rk_test_", "sk-", "glpat-", "AIza", "npm_", "hf_", "pypi-AgE", "AKIA", "ASIA"),
    )

    def samples(self) -> dict[str, str]:
        begin, body = "-----BEGIN " + "PRIVATE KEY-----", self.BODY
        return {
            "khối PEM": f"{begin}\n{body}\n",
            "nháy kép": f'password: "hai {body}"',
            "nháy đơn": f"password: 'hai {body}'",
            "bearer": f"Authorization: Bearer {body}",
            "cờ lệnh": f"deploy --passphrase {body}",
            "mật khẩu trong URL": f"redis://:{body}@cache",
            "khoá làm user trong URL": f"https://{body}@sentry.io/1",
            "curl -u": f"curl -u admin:{body} x",
            "mysql -p": f"mysql -u root -p{body} db",
            "JWT": f"eyJ{body}.{body}.{body}",
            "phép gán": f"TOKEN={body}",
            **{
                prefix: f"x {prefix}{body.upper()[:16] if prefix in ('AKIA', 'ASIA') else body} y"
                for prefix in self.PREFIXES
            },
        }

    def leaks(self) -> list[str]:
        return [name for name, text in self.samples().items() if self.BODY[:9].upper() in xt.redact(text).upper()]

    def test_every_kind_of_secret_is_masked(self) -> None:
        self.assertEqual(self.leaks(), [])

    def test_every_redaction_rule_is_needed_by_a_sample(self) -> None:
        """Bỏ một luật che bất kỳ thì phải có mẫu lộ: luật mới thêm mà không có mẫu cũng đỏ."""
        for i, (rule, _) in enumerate(xt.SECRET_PATTERNS):
            rest = (*xt.SECRET_PATTERNS[:i], *xt.SECRET_PATTERNS[i + 1 :])
            with self.subTest(rule=rule.pattern[:60]), mock.patch.object(xt, "SECRET_PATTERNS", rest):
                self.assertNotEqual(self.leaks(), [])
        with mock.patch.object(xt, "SECRET_RE", re.compile("(?!)()()")):
            self.assertNotEqual(self.leaks(), [])


def assert_blocks_merge(case: unittest.TestCase, jobs: dict[str, str], name: str) -> None:
    """Job đỏ thì `quality`, required check của main, đỏ theo."""
    case.assertNotRegex(jobs[name], r"(?m)^\s*(?:- )?(?:continue-on-error|shell|defaults):")
    case.assertIn(job_key(jobs[name], "if"), ("", DRAFT_SKIP))
    case.assertIn(name, job_key(jobs["quality"], "needs"))
    case.assertIn("quality", required_checks(RULESET))


class StrictTypecheckTest(unittest.TestCase):
    """BASE-GATE-004: mypy strict phủ mọi tệp Python của khung, không có cấu hình nào nới lỏng, CI chạy đúng lệnh đó."""

    def test_every_module_is_under_mypy_strict(self) -> None:
        self.assertTrue(typecheck_scope.typecheck_scope(ROOT).strict)
        found = [f"{f.path}: {f.detail}" for f in typecheck_scope.scan(ROOT).findings if f.check == "typecheck"]
        self.assertEqual(found, [])

    def test_nothing_relaxes_strict(self) -> None:
        for name in ("mypy.ini", ".mypy.ini", "setup.cfg", "pyproject.toml"):
            self.assertFalse((ROOT / name).exists(), f"{name} có thể nới mypy")
        shape = r"python3 -m mypy --strict --python-version \d\.\d+(?: [\w.][\w./-]*)+"
        command = xt._xt_keys(ROOT)["typecheck"]
        self.assertTrue(
            re.fullmatch(shape, command), f"chỉ nhận đúng một dạng lệnh, không thêm cờ hay toán tử: {command}"
        )
        files = [*(ROOT / "scripts").rglob("*.py"), *(ROOT / ".claude/hooks").glob("*.py")]
        inline = re.compile(r"^\s*#\s*mypy:", re.M)  # chú thích `# mypy: …` đổi cấu hình cho cả tệp
        self.assertEqual([p.name for p in files if inline.search(p.read_text(encoding="utf-8"))], [])

    def test_ci_requires_the_typecheck_job(self) -> None:
        assert_blocks_merge(self, ci_jobs(CI.read_text(encoding="utf-8")), "typecheck")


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

    def test_no_test_is_skipped_unconditionally(self) -> None:
        """Bỏ qua theo điều kiện máy (`skipIf(shutil.which(…))`) là hợp lệ; bỏ hẳn thì không."""
        off = re.compile(
            r"(?:unittest\.)?(?:skip\(|skip$|expectedFailure|skipIf\((?:True|1)\b|skipUnless\((?:False|0)\b)",
            re.M,
        )
        texts = {p.name: p.read_text(encoding="utf-8") for p in sorted((ROOT / "tests").glob("test_*.py"))}
        found = [
            f"{name}: {node.name}"
            for name, text in texts.items()
            if re.search(r"(?m)^\s*@", text) and off.search(text)
            for node in ast.walk(ast.parse(text))
            if isinstance(node, ast.ClassDef | ast.FunctionDef)
            and any(off.match(ast.unparse(d)) for d in node.decorator_list)
        ]
        self.assertEqual(found, [])

    def test_a_failing_class_fails_every_command(self) -> None:
        """So trọn lệnh trong xt.yaml: thêm `|| true`, `| head` hay bớt một đoạn đều đỏ."""
        keys = xt._xt_keys(ROOT)
        unit = 'python3 -m unittest "$1"'
        cover = "python3 -m coverage"
        gather = f"{cover} combine -q && {cover} report --fail-under=100"
        for key, want in {
            "test": 'xt_full_jobs="${XT_JOBS:-$(nproc 2>/dev/null || echo 2)}" && d="$(mktemp -d)" && '
            f'export COVERAGE_FILE="$d/.coverage" && {cover} erase && {keys["test_list"]} | '
            f'xargs -r -P "$xt_full_jobs" -n 1 {cover} run -m unittest && {gather}; rc=$?; rm -rf "$d"; exit $rc',
            "test_unit": f'if [ -n "${{XT_COV_DIR:-}}" ]; then COVERAGE_FILE="$XT_COV_DIR/.coverage" {cover} run -m '
            f'unittest "$1"; else {unit}; fi',
            "test_combine": f'export COVERAGE_FILE="$XT_COV_DIR/.coverage" && {gather}',
        }.items():
            with self.subTest(key=key):
                self.assertEqual(keys[key], want, key)

    def test_ci_runs_the_suite_on_every_pr_to_main(self) -> None:
        text = CI.read_text(encoding="utf-8")
        trigger = re.sub(r"(?m)^\s*#.*\n", "", text.partition("\n  pull_request:\n")[2])
        trigger = re.split(r"(?m)^ {0,2}\S", trigger)[0]
        self.assertEqual(re.findall(r"(?m)^    (\S+?):", trigger), ["branches", "types"])
        self.assertIn("    branches: [main]\n", trigger)
        types = flow_list(trigger.partition("types:")[2])
        self.assertLessEqual({"opened", "synchronize", "reopened", "ready_for_review"}, set(types), types)
        jobs = ci_jobs(text)
        for name in ("test", "coverage"):
            with self.subTest(job=name):
                assert_blocks_merge(self, jobs, name)
        self.assertRegex(jobs["coverage"], r'\n        run: scripts/dev-task\.sh test-combine "\$RUNNER_TEMP/cov"\n')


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

    def assert_example_first(self, out: str) -> None:
        """Dòng cách dùng, rồi ví dụ, rồi mới tới danh sách cờ."""
        flags = re.search(r"(?m)^(?:options|positional arguments):$", out)
        self.assertIsNotNone(flags)
        assert flags is not None
        self.assertIn("ví dụ:\n", out[: flags.start()], "ví dụ phải đứng trước danh sách cờ")

    def test_help_and_missing_arguments(self) -> None:
        parser = xt.build_parser()
        tree = list(parsers(parser))
        self.assertGreater(len(tree), len(xt_help_examples.EXAMPLES))
        for path, needs in tree:
            with self.subTest(command=" ".join(path)):
                code, out, _ = self.answer(parser, *path, "--help")
                self.assertEqual((code, out[:6]), (0, "usage:"))
                self.assert_example_first(out)
                if needs:
                    code, out, err = self.answer(parser, *path)
                    self.assertEqual((code, out, err[:6]), (2, "", "usage:"))

    def test_every_script_in_the_readme_answers_help(self) -> None:
        """Các lệnh ngoài `xt.py` mà README nêu; mô-đun nội bộ khác không thuộc phần công bố."""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        names = sorted(set(re.findall(r"\bscripts/([\w-]+\.(?:py|sh))", readme)) | {"xt-perm-setup.sh"})
        self.assertLessEqual({"install.py", "check-links.py", "dev-task.sh", "xt.py"}, set(names))
        for name in names:
            with self.subTest(script=name):
                runner = "bash" if name.endswith(".sh") else sys.executable
                cmd = [runner, str(ROOT / "scripts" / name), "--help"]
                done = subprocess.run(
                    cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120, check=False
                )
                self.assertEqual(done.returncode, 0, f"{name}: {done.stderr[-500:]}")
                if name.endswith(".sh"):
                    self.assertTrue(done.stdout.startswith("ví dụ:\n"), name)
                else:
                    self.assert_example_first(done.stdout)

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
