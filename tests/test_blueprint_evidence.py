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
import textwrap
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
from test_ci import (
    CI,
    DRAFT_SKIP,
    RULESET,
    WORKFLOWS,
    ci_jobs,
    ci_steps,
    flow_list,
    job_key,
    required_checks,
    strip_comment,
)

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


def own(item: str, path: str, change: Callable[[str], str], why: str, *also: Mutation, method: str = "") -> Variant:
    test = f"tests.test_blueprint_evidence.{OWN_TESTS[item]}" + (method and f".{method}")
    return Variant(item, test, Mutation(path, change, why), also)


CI_FILE, DEP_AUDIT = ".github/workflows/ci.yml", ".github/workflows/dep-audit.yml"
DEPS, STEWARD = "docs/ops/DEPENDENCIES.md", "docs/ops/RUNBOOK-PR-STEWARD.md"
SCAN = " -r requirements-e2e.txt\n"  # cuối dòng quét của pip-audit
NEW_PIN = " \\\n    --hash=sha256:00\n"
TYPECHECK_RUN = "        run: scripts/dev-task.sh typecheck\n"
SHARD_RUN = '        run: scripts/dev-task.sh test-shard "$SHARD" 10 "$RUNNER_TEMP/cov"\n'
COMBINE_RUN = '        run: scripts/dev-task.sh test-combine "$RUNNER_TEMP/cov"\n'
FIRST_CLASS = "class LevelTest(Fixture):\n"  # một lớp của tests/test_support_matrix.py
SAMPLE_TEST = (
    "import unittest\n\n\nclass ATest(unittest.TestCase):\n    def test_a(self) -> None:\n        self.fail()\n"
)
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
    "README của bản cài bị ghi thẳng": Variant(
        "BASE-DATA-009",
        "tests.test_install_atomic.InstallInterruptedWriteTest.test_disk_full_while_writing_the_version_keeps_the_old_one",
        Mutation(
            "scripts/install.py",
            swap(
                'write_bytes_atomic(xt_dir / "README.md", readme.encode())',
                '(xt_dir / "README.md").write_text(readme, encoding="utf-8")',
            ),
            "README.md",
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
    "lỗ hổng bị nuốt ở dòng nối": own(
        "BASE-DEP-004", DEP_AUDIT, swap(SCAN, f"{SCAN}          || true\n"), "requirements-dev.txt"
    ),
    "shell mặc định của workflow quét nuốt mã thoát": own(
        "BASE-DEP-004", DEP_AUDIT, swap("\njobs:\n", "\ndefaults:\n  run:\n    shell: bash {0}\n\njobs:\n"), "defaults"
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
    "cài gói bỏ hạn có sẵn của pip": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        swap("pip install --quiet", "pip install --timeout 0 --quiet"),
        "pip inst",
    ),
    "cài gói bỏ hạn của pip qua biến môi trường": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        swap('"$VENV/bin/python3" -m pip install', 'PIP_TIMEOUT=0 "$VENV/bin/python3" -m pip install'),
        "pip install",
    ),
    "biến môi trường bỏ hạn của pip ở dòng khác": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        swap("set -uo pipefail\n", "set -uo pipefail\nexport PIP_DEFAULT_TIMEOUT=0\n"),
        "PIP_DEFAULT_TIMEOUT",
    ),
    "cờ bỏ hạn của pip ở dòng nối": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        swap("pip install --quiet", "pip install \\\n        --timeout 0 --quiet"),
        "pip install",
    ),
    "pip tách khỏi install bằng dòng nối": own(
        "BASE-ERR-004", "scripts/dev-task.sh", swap("-m pip install", "-m pip \\\n install --timeout 0"), "pip install"
    ),
    "cờ bỏ hạn của pip nằm trong mảng": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        swap("set -uo pipefail\n", "set -uo pipefail\nPIP_ARGS=(--timeout 0)\n"),
        "PIP_ARGS",
    ),
    "hạn của pip bị bỏ trong pip.conf": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        lambda text: text + "printf '[global]\\ntimeout = 0\\n' > ~/.config/pip/pip.conf\n",
        r"pip\.conf",
    ),
    "hạn của uv bị đặt lại ở dòng khác": own(
        "BASE-ERR-004",
        "scripts/dev-task.sh",
        swap("set -uo pipefail\n", "set -uo pipefail\nexport UV_HTTP_TIMEOUT=99999999\n"),
        "99999999",
    ),
    "tải Python với hạn bằng 0": own(
        "BASE-ERR-004", "scripts/dev-task.sh", swap("${UV_HTTP_TIMEOUT:-60}", "${UV_HTTP_TIMEOUT:-0}"), "uv python"
    ),
    "gh trong script quyền không hạn": own(
        "BASE-ERR-004", "scripts/xt-perm-setup.sh", swap("timeout=float(sys.argv[1])", "timeout=None"), "quá hạn"
    ),
    "curl sau if không hạn": own(
        "BASE-ERR-004", "scripts/dev-task.sh", lambda text: text + "if curl -fsS https://x; then :; fi\n", "curl"
    ),
    "gh ngoài script quyền không hạn": own(
        "BASE-ERR-004", "scripts/dev-task.sh", lambda text: text + "gh api repos/x/y\n", "'gh'"
    ),
    "chờ không hạn đứng cạnh chờ có hạn": own(
        "BASE-ERR-004",
        "scripts/xt.py",
        swap(
            "            out, err = proc.communicate(",
            "            proc.wait()\n            out, err = proc.communicate(",
        ),
        "trial_run",
    ),
    "hạn chờ người trả lời thành vô tận": own(
        "BASE-ERR-004", "scripts/xt-perm-setup.sh", swap("limit=900", "limit=9999999"), "9999999"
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
    "chú thích bỏ kiểm kiểu cả tệp": own(
        "BASE-GATE-004", ".claude/hooks/guard.py", lambda text: f"# type: {'ignore'}\n{text}", "guard.py"
    ),
    "hàm được miễn kiểm kiểu": own(
        "BASE-GATE-004",
        "scripts/check-links.py",
        lambda text: text + "\n\n@typing.no_type_check\ndef x() -> int:\n    return ''\n",
        "check-links.py",
    ),
    "bước typecheck có if": own(
        "BASE-GATE-004", CI_FILE, swap(TYPECHECK_RUN, f"        if: false\n{TYPECHECK_RUN}"), "'if'"
    ),
    "bước typecheck chỉ còn trong chú thích": own(
        "BASE-GATE-004",
        CI_FILE,
        swap(TYPECHECK_RUN, "        # run: scripts/dev-task.sh typecheck\n        run: 'true'\n"),
        "không có bước nào chạy đúng",
    ),
    "bước typecheck nuốt lỗi ở dòng nối": own(
        "BASE-GATE-004",
        CI_FILE,
        swap(TYPECHECK_RUN, f"{TYPECHECK_RUN}          || true\n"),
        "không có bước nào chạy đúng",
    ),
    "shell mặc định của cả workflow nuốt mã thoát": own(
        "BASE-GATE-004", CI_FILE, swap("\njobs:\n", "\ndefaults:\n  run:\n    shell: bash {0}\n\njobs:\n"), "defaults"
    ),
    "quality không luôn chạy": own("BASE-GATE-004", CI_FILE, swap("if: ${{ always() }}", "if: success()"), "always"),
    "quality không đỏ khi job con đỏ": own(
        "BASE-GATE-004", CI_FILE, swap("              sys.exit(1)\n", "              pass  # sys.exit(1)\n"), "failure"
    ),
    "quality bỏ bước xét kết quả": own(
        "BASE-GATE-005",
        CI_FILE,
        swap("name: Mọi job con phải `success`\n", "name: Mọi job con phải `success`\n        if: false\n"),
        "'if'",
        method="test_ci_runs_the_suite_on_every_pr_to_main",
    ),
    "bước test có if": own(
        "BASE-GATE-005",
        CI_FILE,
        swap(SHARD_RUN, f"        if: github.event_name == 'push'\n{SHARD_RUN}"),
        "'if'",
        method="test_ci_runs_the_suite_on_every_pr_to_main",
    ),
    "bước gộp coverage có if": own(
        "BASE-GATE-005",
        CI_FILE,
        swap(COMBINE_RUN, f"        if: false\n{COMBINE_RUN}"),
        "'if'",
        method="test_ci_runs_the_suite_on_every_pr_to_main",
    ),
    "ma trận bỏ một shard": own(
        "BASE-GATE-005",
        CI_FILE,
        swap("8, 9, 10]\n", "8, 9, 10]\n        exclude: [{shard: 3}]\n"),
        "exclude",
        method="test_ci_runs_the_suite_on_every_pr_to_main",
    ),
    "lớp test tự bỏ qua trong setUp": own(
        "BASE-GATE-005",
        "tests/test_support_matrix.py",
        swap(FIRST_CLASS, FIRST_CLASS + "    def setUp(self) -> None:\n        self.skipTest('tam')\n\n"),
        "test_support_matrix.py: setUp",
        method="test_no_test_is_skipped_unconditionally",
    ),
    "lớp test tự bỏ qua trong setUpClass": own(
        "BASE-GATE-005",
        "tests/test_support_matrix.py",
        swap(
            FIRST_CLASS,
            FIRST_CLASS
            + "    @classmethod\n    def setUpClass(cls) -> None:\n        raise unittest.SkipTest('tam')\n\n",
        ),
        "test_support_matrix.py: setUpClass",
        method="test_no_test_is_skipped_unconditionally",
    ),
    "tệp test nằm ở thư mục con không được nạp": own(
        "BASE-GATE-005",
        "tests/sub/test_a.py",
        lambda _: SAMPLE_TEST,
        r"tests\.sub\.test_a\.ATest",
        method="test_the_listing_names_every_test_class",
    ),
    "tệp test đặt tên không được nạp": own(
        "BASE-GATE-005",
        "tests/check_a.py",
        lambda _: SAMPLE_TEST,
        r"tests\.check_a\.ATest",
        method="test_the_listing_names_every_test_class",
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
        path.parent.mkdir(exist_ok=True)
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
            with tempfile.TemporaryDirectory(dir=tmp, prefix=item) as work:
                only, others = Path(work) / "rieng", Path(work) / "con-lai"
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
            with tempfile.TemporaryDirectory(dir=tmp) as work:
                tree = Path(work) / str(row[0])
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
                named = [word for word in checks[variant.item].split() if f"{variant.test}.".startswith(f"{word}.")]
                self.assertTrue(named or not variant.test, "test không nằm trong lệnh của mục")
                self.assertNotEqual(code, 0, "đột biến làm sai mệnh đề mà lệnh kiểm vẫn xanh")
                self.assertRegex(out, variant.mutation.why)


def bare(text: str) -> str:
    """YAML bỏ dòng trống và dòng chỉ có chú thích."""
    return re.sub(r"(?m)^\s*(?:#.*)?\n", "", text)


def yaml_keys(text: str, indent: int) -> set[str]:
    """Mọi khoá ở đúng mức thụt, kể cả khoá đặt trong nháy và khoá gộp `<<`."""
    return set(re.findall(rf"""(?m)^ {{{indent}}}["']?([^\s"'#-][^"':\n]*)["']?\s*:""", text))


def run_line(step: str) -> str:
    """Lệnh của `run:` một dòng; rỗng khi không có, hay khi dòng sau thụt sâu hơn (YAML nối nó vào cùng lệnh)."""
    found = re.search(r"(?m)^ {8}run: (\S.*)$(?!\n {9})", bare(f"        {step}"))
    return strip_comment(found[1]) if found else ""


def assert_no_default_shell(case: unittest.TestCase, workflow: str) -> None:
    case.assertNotRegex(
        workflow, r"""(?m)^["']?defaults\b""", "shell mặc định của workflow đổi được cách tính mã thoát"
    )


def assert_ruleset_blocks(case: unittest.TestCase, *checks: str) -> None:
    ruleset = json.loads(RULESET.read_text(encoding="utf-8"))
    case.assertEqual(
        (
            ruleset["target"],
            ruleset["enforcement"],
            ruleset["bypass_actors"],
            ruleset["conditions"]["ref_name"]["include"],
        ),
        ("branch", "active", [], ["~DEFAULT_BRANCH"]),
    )
    case.assertLessEqual(set(checks), set(required_checks(RULESET)))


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
        assert_ruleset_blocks(self, *(job_key(body, "name") for body in self.jobs.values()))
        assert_no_default_shell(self, self.text)
        for name, body in self.jobs.items():
            with self.subTest(job=name):
                self.assertNotRegex(body, r"""(?m)^\s*(?:- )?["']?(?:if|continue-on-error|shell|defaults)["']?:""")

    def test_every_lockfile_is_scanned(self) -> None:
        """So trọn dòng `run:`: thêm bất cứ gì sau lệnh quét (`|| …`, `; …`, cờ bỏ qua) thì không còn tính là đã quét."""
        steps = [step for job in self.jobs.values() for step in ci_steps(job)]
        runs = {step: run_line(step) for step in steps}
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
KILLS = frozenset({"kill", "killpg", "_stop_group"})
# Vị trí đứng đầu một lệnh shell: đầu dòng, sau dấu ngăn, sau từ khoá hay lệnh bọc; rồi mới tới lệnh ra mạng.
SHELL_NETWORK = re.compile(
    r"(?:^|[;&|({`!]|\b(?:if|then|elif|else|while|until|do|time|exec|command|env|xargs|sudo)\s)\s*"
    r"(?:\w+=\S+ )*(?:\S+ -m )?(?:/\S*/)?"
    r"(curl|wget|gh|(?:uv )?pip3? install|uv (?:python install|sync)|git (?:-C \S+ )?(?:fetch|pull|push|clone))(?=\s|$)"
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


def endless_waits(node: ast.AST, killed: bool = False) -> list[int]:
    """Dòng của lời chờ không hạn mà trước nó, trong cùng khối hay khối bao ngoài, chưa có lệnh giết tiến trình."""
    found: list[int] = []
    for _, value in ast.iter_fields(node):
        dead = killed  # mỗi nhánh (`body`, `handlers`, `orelse`, `finalbody`) tính lại từ đầu
        for child in value if isinstance(value, list) else [value]:
            if not isinstance(child, ast.AST):
                continue
            if isinstance(child, ast.Call) and (name := called(child)) in ("wait", "communicate"):
                found += [child.lineno] if not dead and not has_timeout(child, BOUNDED_WAITS[name]) else []
            found += endless_waits(child, dead)
            dead = dead or (isinstance(child, ast.Expr | ast.With) and any(called(c) in KILLS for c in calls(child)))
    return found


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


def logical_lines(text: str) -> Iterator[tuple[int, str]]:
    """(số dòng đầu, câu lệnh) của mã shell: bỏ chú thích, dòng kết thúc bằng `\\` đọc liền với dòng sau."""
    start, held = 0, ""
    for n, raw in enumerate(text.splitlines(), 1):
        start = start if held else n
        line = held + strip_comment(raw).strip()
        if line.endswith("\\"):
            held = line[:-1].rstrip() + " "
        else:
            held = ""
            yield start, line
    if held:
        yield start, held.rstrip()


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
        unkilled = [
            f"{rel}:{line}: {f.name}"
            for rel, tree in self.trees.items()
            for f in functions(tree)
            if any(called(c) == "Popen" for c in calls(f))
            for line in endless_waits(f)
        ]
        self.assertEqual(unkilled, [], "chờ không hạn mà chưa giết tiến trình")

    def test_an_endless_wait_is_allowed_only_after_a_kill(self) -> None:
        for source, lines in (
            ("p.wait()\np.wait(timeout=5)", [1]),
            ("p.kill()\np.wait()", []),
            ("with quiet():\n    os.killpg(p.pid, 9)\nif x:\n    p.wait()", []),
            ("if x:\n    p.kill()\np.wait()", [3]),
            ("try:\n    p.wait(5)\nexcept E:\n    p.kill()\nelse:\n    p.communicate()", [6]),
        ):
            with self.subTest(source=source):
                self.assertEqual(endless_waits(ast.parse(source)), lines)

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
        lines = [
            (rel, n, line)
            for rel in tracked(ROOT)
            if re.fullmatch(r"(?:scripts|\.claude/hooks)/[\w-]+\.sh", rel)
            for n, line in logical_lines((ROOT / rel).read_text(encoding="utf-8"))
        ]
        found = [
            (f"{rel}:{n}: {hit[1]}", line)
            for rel, n, line in lines
            if (hit := SHELL_NETWORK.search(line))
            and (rel, hit[1]) != ("scripts/xt-perm-setup.sh", "gh")  # có hàm bọc riêng, test dưới đo
        ]
        self.assertEqual([where.rpartition(": ")[2] for where, _ in found], ["uv python install", "pip install"])
        # pip có sẵn hạn 15 giây và 5 lần thử lại; đặt cờ hay biến ở đây sẽ đè cấu hình pip của máy, hoặc bỏ mất hạn
        uv = r'UV_HTTP_TIMEOUT="\$\{UV_HTTP_TIMEOUT:-[1-9][0-9]*\}" uv '
        bounded = re.compile(uv + r"|^(?!.*(?i:timeout|retries)).*pip install ")
        self.assertEqual([where for where, line in found if not bounded.search(line)], [])
        # hạn của pip còn bỏ được từ dòng khác: đặt biến, trỏ sang tệp cấu hình khác, hay ghi cấu hình
        off = re.compile(
            r"\bPIP_(?:DEFAULT_TIMEOUT|TIMEOUT|RETRIES|CONFIG_FILE)\b|\bpip3? config\b|\bpip\.conf\b"
            r"|(?:^|[\s(\"'])--(?:default-)?(?:timeout|retries)\b"
        )
        self.assertEqual([f"{rel}:{n}: {line}" for rel, n, line in lines if off.search(line)], [])
        # uv đọc biến môi trường: đặt nó ở dòng khác thì `${UV_HTTP_TIMEOUT:-60}` nhận giá trị đó
        far = [f"{rel}:{n}: {line}" for rel, n, line in lines if re.search(r"\bUV_\w*TIMEOUT\b", line)]
        self.assertEqual([line for line in far if not re.search(uv, line)], [])

    def test_continued_shell_lines_are_read_as_one(self) -> None:
        text = "a \\\n  b # chú thích\nc\\\n\\\nd\n\ne \\"
        self.assertEqual(list(logical_lines(text)), [(1, "a b"), (3, "c d"), (6, ""), (7, "e")])

    def test_gh_in_the_permission_script_is_bounded(self) -> None:
        text = (ROOT / "scripts/xt-perm-setup.sh").read_text(encoding="utf-8")
        wrapper = re.search(r"(?ms)^gh\(\) \{.*?^\}$", text)
        self.assertIsNotNone(wrapper)
        assert wrapper is not None
        self.assertEqual(re.findall(r"limit=(\S+)", wrapper[0]), ["60", "900"])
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
            "curl -u": "curl -u " + f"admin:{body} x",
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


JOB_KEYS = {"name", "if", "needs", "runs-on", "timeout-minutes", "strategy", "steps"}
STEP_KEYS = {"name", "run", "env"}


def assert_blocks_merge(case: unittest.TestCase, workflow: str, name: str, command: str) -> None:
    """Job có đúng một bước chạy `command`, bước đó luôn chạy và đỏ thì job đỏ; job đỏ thì `quality`, required check của
    main, đỏ theo. Khoá YAML nào ngoài danh sách (`if`, `shell`, `continue-on-error`…) đều bị từ chối."""
    jobs = ci_jobs(workflow)
    body = bare(jobs[name])
    assert_no_default_shell(case, workflow)
    case.assertEqual(yaml_keys(body, 4) - JOB_KEYS, set(), name)
    case.assertIn(job_key(body, "if"), ("", DRAFT_SKIP))
    steps = [step for step in ci_steps(body) if run_line(step) == command]
    case.assertEqual(len(steps), 1, f"{name}: không có bước nào chạy đúng `{command}`, hoặc có hơn một")
    case.assertEqual(yaml_keys(f"        {steps[0]}", 8) - STEP_KEYS, set(), f"{name}: bước chạy `{command}`")
    assert_quality_follows(case, bare(jobs["quality"]), name)
    assert_ruleset_blocks(case, "quality")


def assert_quality_follows(case: unittest.TestCase, quality: str, child: str) -> None:
    """Chạy đúng kịch bản của `quality` với kết quả giả của job con, thay vì tìm chữ trong kịch bản."""
    needs = flow_list(job_key(quality, "needs"))
    case.assertIn(child, needs)
    case.assertEqual(job_key(quality, "name"), "quality")
    case.assertEqual(job_key(quality, "if"), "${{ always() }}")  # bị bỏ qua thì GitHub tính required check là đạt
    case.assertEqual(yaml_keys(quality, 4) - JOB_KEYS, {"env"})
    case.assertIn("    env:\n      RESULTS: ${{ toJSON(needs) }}\n    steps:\n", quality)
    step = f"        {ci_steps(quality)[-1]}"
    case.assertEqual(yaml_keys(step, 8), {"name", "run"}, "quality: bước xét kết quả")
    script = textwrap.dedent(step.partition("        run: |\n")[2])
    for result, code in (("success", 0), ("failure", 1), ("cancelled", 1), ("skipped", 1)):
        results = json.dumps({job: {"result": result if job == child else "success"} for job in needs})
        cmd, env = ["bash", "-e", "-c", script], {**os.environ, "RESULTS": results}
        done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120, check=False)
        case.assertEqual(done.returncode, code, f"{child}={result}: {done.stdout}{done.stderr}")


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
        # `# mypy: …` đổi cấu hình cho cả tệp; chú thích bỏ kiểm kiểu đứng riêng ở đầu tệp thì mypy bỏ qua cả tệp
        inline = re.compile(r"^\s*(?:#\s*(?:mypy:|type:\s*ignore)|@(?:\w+\.)*no_type_check)", re.M)
        self.assertEqual([p.name for p in files if inline.search(p.read_text(encoding="utf-8"))], [])

    def test_ci_requires_the_typecheck_job(self) -> None:
        assert_blocks_merge(self, CI.read_text(encoding="utf-8"), "typecheck", "scripts/dev-task.sh typecheck")


def turned_off(tree: ast.Module) -> list[str]:
    """Hàm chuẩn bị hoặc hàm test luôn tự bỏ qua: `skipTest`/`SkipTest` nằm thẳng trong thân, không dưới điều kiện nào.
    Thân của cả tệp cũng tính: `raise SkipTest` ở đó làm mất mọi lớp."""
    found = []
    for node in ast.walk(tree):
        name = getattr(node, "name", "cả tệp")
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if not re.match(r"test|setUp|asyncSetUp", name):
                continue
        elif not isinstance(node, ast.Module):
            continue
        for stmt in node.body:
            if isinstance(stmt, ast.Raise | ast.Expr) and re.match(
                r"(?:raise )?(?:\w+\.)*(?:skipTest|SkipTest)\b", ast.unparse(stmt)
            ):
                found.append(name)
    return found


class FullSuiteTest(unittest.TestCase):
    """BASE-GATE-005: CI chạy mọi lớp test ở mỗi PR."""

    def test_the_listing_names_every_test_class(self) -> None:
        listed = run_check(ROOT, xt._xt_keys(ROOT)["test_list"])
        self.assertEqual(listed[0], 0, listed[1][-2000:])
        written = {
            f"{'.'.join(Path(rel).with_suffix('').parts)}.{node.name}"
            for rel in tracked(ROOT)
            if re.fullmatch(r"tests/(?!fixtures/).+\.py", rel)  # fixtures: dự án mẫu làm dữ liệu cho test khác
            and "class " in (text := (ROOT / rel).read_text(encoding="utf-8"))
            for node in ast.parse(text).body
            if isinstance(node, ast.ClassDef)
            and node.bases  # lớp không kế thừa gì là khuôn, chạy qua lớp con
            and any(
                isinstance(f, ast.FunctionDef | ast.AsyncFunctionDef) and f.name.startswith("test") for f in node.body
            )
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
        found += [
            f"{n}: {name}" for n, text in texts.items() if "kipTest" in text for name in turned_off(ast.parse(text))
        ]
        self.assertEqual(found, [])

    def test_only_an_unconditional_skip_counts_as_turned_off(self) -> None:
        for source, names in (
            ("raise unittest.SkipTest('x')", ["cả tệp"]),
            ("def setUpModule():\n    raise SkipTest", ["setUpModule"]),
            ("async def test_a(self):\n    self.skipTest('x')", ["test_a"]),
            ("def test_a(self):\n    if root:\n        self.skipTest('x')", []),
            ("def helper():\n    raise SkipTest", []),
        ):
            with self.subTest(source=source):
                self.assertEqual(turned_off(ast.parse(source)), names)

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
        for name, command in (
            ("test", 'scripts/dev-task.sh test-shard "$SHARD" 10 "$RUNNER_TEMP/cov"'),
            ("coverage", 'scripts/dev-task.sh test-combine "$RUNNER_TEMP/cov"'),
        ):
            with self.subTest(job=name):
                assert_blocks_merge(self, text, name, command)
        strategy = ci_jobs(text)["test"].partition("    strategy:\n")[2].partition("    steps:\n")[0]
        self.assertEqual(yaml_keys(strategy, 8), {"shard"}, "ma trận chỉ có shard, không exclude hay include")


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
