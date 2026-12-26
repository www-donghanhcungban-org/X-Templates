"""T-5819 (R-30…R-34): mọi MUST đang đánh đạt trong BLUEPRINT.md có một cách phá làm đỏ đúng lệnh kiểm của nó.

`tests/test_blueprint_evidence.py` giữ 12 mục của T-5818; tệp này giữ phần còn lại. `BreakTest` làm hỏng mệnh đề của từng mục
trên bản chép tạm rồi chạy lại đúng lệnh ghi trong BLUEPRINT.md; `PartTest` giữ các phần của mệnh đề mà lệnh cũ bỏ sót. Các lớp
còn lại là test mà lệnh kiểm gọi khi chưa có test nào khác đo phần đó."""

from __future__ import annotations

import ast
import io
import inspect
import json
import os
import re
import sys
import tempfile
import tomllib
import unittest
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import xt
from git_fixture import fixture_git
from test_blueprint_evidence import (
    CI_FILE,
    DEP_AUDIT,
    DEPS,
    MUTATIONS,
    PIN,
    STEP_KEYS,
    Mutation,
    assert_blocks_merge,
    assert_no_default_shell,
    assert_quality_follows,
    assert_ruleset_blocks,
    bare,
    called,
    calls,
    commands,
    copy_tree,
    logical_lines,
    mutate,
    run_check,
    run_line,
    sub,
    swap,
    tracked,
    yaml_keys,
)
from test_app_server import ServerCase
from test_ci import CI, DRAFT_SKIP, RULESET, WORKFLOWS, ci_jobs, ci_steps, job_key, status_rule, strip_comment

RULES, SERVER, XT, SLOTS = (
    ".github/rulesets/main.json",
    "scripts/xt_app/server.py",
    "scripts/xt.py",
    "scripts/xt_slots.py",
)
SECRETS, LINKS, PACKS = ".github/workflows/secret-scan.yml", ".github/workflows/links.yml", "framework/templates/packs"
README_STEP = '      - name: Chạy ĐÚNG khối lệnh "Dùng cho một dự án" trong README (cài thử vào dự án rỗng)\n'
Change = Callable[[str], str]


class Break(NamedTuple):
    change: Mutation
    git: tuple[tuple[str, ...], ...] = ()  # lệnh git chạy trên bản chép sau khi đổi tệp


def tail(text: str) -> Change:
    return lambda old: old + text


def drop(old: str) -> Change:
    return swap(old, "")


def rule(kind: str) -> Change:
    return swap(f'{{ "type": "{kind}" }},\n', "")


SILENT = r"\A\s*\Z"  # lệnh kiểm chỉ gồm `grep -q` và `test` nên đỏ mà không in gì


def broken(path: str, change: Change, why: str = SILENT, *git: tuple[str, ...]) -> Break:
    return Break(Mutation(path, change, why), git)


TRACEBACK = 'if os.environ.get("XT_DEBUG"):  # XT_DEBUG=1 để xem traceback'
BREAKS: dict[str, Break] = {
    "BASE-CFG-001": broken(SLOTS, tail('DB = "postgres://kho.noibo:5432/x"\n'), "kho.noibo"),
    "BASE-CFG-002": broken(
        XT,
        swap('not args.framework.is_dir():\n        print(f"✗ Không', 'False:\n        print(f"✗ Không'),
        "missing_fram",
    ),
    "BASE-CFG-003": broken("README.md", lambda text: text.replace("XT_SLOTS", "XT_KHAC"), "XT_SLOTS"),
    "BASE-CFG-006": broken(SLOTS, tail('P.add_argument("--api-token")\n'), "api-token"),
    "BASE-CFG-007": broken(SERVER, swap('(("127.0.0.1", port)', '(("0.0.0.0", port)'), "test_bind_loopback"),
    "BASE-DATA-001": broken("NOTICE", lambda text: "\ufeff" + text),
    "BASE-DATA-002": broken(XT, swap('normalize("NFC", " ".join(text.split()))', 'normalize("NFD", text)'), "nfc_at"),
    "BASE-DATA-003": broken(XT, swap("if args.hours is not None:", "if args.hours:"), "hours"),
    "BASE-DATA-006": broken(SLOTS, tail("T = datetime.now()\n"), r"datetime\.now"),
    "BASE-DATA-008": broken(
        XT, swap("reviews[-1].get(k) == entry.get(k) for k in same", "0 for k in same"), "rerun_is_idem"
    ),
    "BASE-DEP-001": broken(
        "requirements-audit.txt", lambda text: re.sub(r" \\\n    --hash=\S+", "", text), "requirements-audit"
    ),
    "BASE-DEP-002": broken(CI_FILE, drop(" --require-hashes"), "pip install --quiet"),
    "BASE-DEP-003": broken(".python-version", lambda _: "3.12.9\n", r"3\.12"),
    "BASE-DEP-005": broken("license-allow.json", swap('"MIT",', '"0BSD",'), "MIT"),
    "BASE-DEP-007": broken(".github/dependabot.yml", swap("ecosystem: pip", "ecosystem: gomod"), "'pip'"),
    "BASE-DOC-001": broken("README.md", swap("\n## Đóng góp\n", "\n## Khác\n")),
    "BASE-DOC-005": broken(
        CI_FILE, swap("/^## Dùng cho một dự án/", "/^## Khác/"), "không có bước chạy khối lệnh README"
    ),
    "BASE-DOC-006": broken("SECURITY.md", tail("\n[x](docs/khong-co.md)\n"), "khong-co"),
    "BASE-DOC-007": broken("README.md", swap("loop init/status/next/", "loop init/status/"), "loop next"),
    "BASE-ERR-001": broken(SLOTS, tail("try:\n    main([])\nexcept Exception:\n    pass\n"), "S110"),
    "BASE-ERR-002": broken(
        XT,
        swap("except (OSError, UnicodeDecodeError) as exc:  # file", "except KeyError as exc:  # file"),
        "missing_blue",
    ),
    "BASE-ERR-003": broken(XT, swap(TRACEBACK, "if True:"), "Traceback"),
    "BASE-ERR-008": broken(XT, swap('" ".join(text.split())', "text"), "single_line"),
    "BASE-ERR-009": broken(
        XT,
        swap(
            'print("".join(traceback.format_exception(exc)',
            'print("".join(traceback.format_exception(exc, chain=False)',
        ),
        "stacktrace_and_cause",
    ),
    "BASE-ERR-010": broken(XT, swap(' or out.get("failed")', ""), "raising_rules"),
    "BASE-GATE-001": broken("xt.yaml", sub("^build: .*$", 'build: ""'), "build"),
    "BASE-GATE-002": broken("xt.yaml", swap("ruff format --check", "ruff format"), "ruff format"),
    "BASE-GATE-003": broken(SLOTS, tail("import decimal\n"), "F401"),
    "BASE-GATE-006": broken(CI_FILE, sub(r"^(    needs: \[.*)lint, ", r"\1"), "lint"),
    "BASE-GATE-007": broken(RULES, swap('checks_policy": true', 'checks_policy": false'), "strict"),
    "BASE-GATE-008": broken(CI_FILE, swap("run: scripts/dev-task.sh build", "run: 'true'"), "build"),
    "BASE-REPO-001": broken(".git/config", swap('[remote "origin"]', '[remote "khac"]'), "origin"),
    "BASE-REPO-002": broken("node_modules/a.js", lambda _: "1\n", "node_modules", ("add", "-f", "node_modules/a.js")),
    "BASE-REPO-003": broken(".gitattributes", drop("*.sh text eol=lf\n")),
    "BASE-REPO-004": broken("LICENSE", swap("MIT License", "Giấy phép")),
    "BASE-REPO-005": broken(
        "NOTICE",
        tail("x\n"),
        "sua linh tinh",
        ("commit", "-qam", "sua linh tinh"),
        ("update-ref", "refs/remotes/origin/main", "HEAD"),
    ),
    "BASE-REPO-006": broken("VERSION", lambda _: "99.9\n"),
    "BASE-REPO-007": broken("CHANGELOG.md", drop("## [Unreleased]\n"), "Unreleased"),
    "BASE-REPO-008": broken(RULES, rule("deletion"), "deletion"),
    "BASE-REPO-013": broken(RULES, rule("non_fast_forward"), "non_fast_forward"),
    "BASE-SEC-001": broken(XT, swap("if not TASK_ID_RE.fullmatch(value):", "if not value:"), "path_like"),
    "BASE-SEC-002": broken("docs/khoa.md", lambda _: "AKIA" + "Q7" * 8, "khoa.md", ("add", "docs/khoa.md")),
    "BASE-SEC-004": broken(SLOTS, tail("ssl._create_unverified_" + "context()\n"), "_create_unverified"),
    "BASE-SEC-005": broken(SLOTS, tail('password = "' + "matkhau" + '"\n'), "matkhau"),
    "BASE-SEC-006": broken(f"{PACKS}/web-api-ts/managed/ops/dev/Dockerfile", sub(r"^USER node\n", ""), "USER"),
    "BASE-SEC-007": broken(SLOTS, tail("import subprocess\nsubprocess.run(ENV, shell=True)\n"), "S602"),
    "BASE-SEC-009": broken("SECURITY.md", swap("Report a vulnerability", "issue")),
    "BASE-SEC-010": broken(SERVER, swap('(("127.0.0.1", port)', '(("0.0.0.0", port)'), "test_bind_loopback"),
    "PRF-CLI-001": broken(
        XT, swap('print(f"✗ {why}", file=sys.stderr)\n        return 2', "return 0"), "missing_blueprint"
    ),
    "PRF-CLI-003": broken(
        "scripts/xt_blueprint_status.py",
        swap("    if args.json:  #", '    if args.json and print("x") is None:  #'),
        "json",
    ),
    "PRF-CLI-004": broken(SLOTS, tail('print("\\x1b[31m")\n'), "x1b"),
    "PRF-CLI-006": broken(
        XT, swap("def _task_id(value: str) -> str:\n", "def _task_id(value: str) -> str:\n    input()\n"), "xt.py"
    ),
    "PRF-CLI-010": broken(SLOTS, tail("import keyring\n"), "keyring"),
}


class Part(NamedTuple):
    item: str
    test: str  # test trong lệnh kiểm của mục phải đỏ; rỗng: chạy cả lệnh
    change: Mutation
    git: tuple[tuple[str, ...], ...] = ()  # như `Break.git`


def own(item: str, test: str, path: str, change: Change, why: str) -> Part:
    return Part(item, f"tests.test_blueprint_must.{test}", Mutation(path, change, why))


def other(item: str, test: str, path: str, change: Change, why: str) -> Part:
    return Part(item, f"tests.{test}", Mutation(path, change, why))


def unchecked(mark: str) -> Change:
    """Chú thích ở dòng đầu tắt luật cho cả tệp, cùng một `import` thừa mà nó che."""
    return lambda old: f"# {mark}\n{old}import decimal\n"


WEB_API = ".github/workflows/pack-web-api.yml"
E2E_LOCK = f"{PACKS}/web-api-ts/starter/tests_e2e/requirements.txt"
FORMATS = "ruff format --check scripts tests .claude/hooks"
INSTALL_STEP = (
    "      - name: Công cụ ghim kèm hash (requirements-dev.txt — khớp xt.yaml)\n"
    "        run: pip install --quiet --require-hashes -r requirements-dev.txt\n"
)
FAKE = "abcdef" + "0123456789"
NEW_MANIFEST = '{"name": "x", "dependencies": {"leftpad": "1.0.0"}}\n'
PARTS: dict[str, Part] = {
    "chính sách guard gõ sai được bỏ qua im lặng": other(
        "BASE-CFG-002",
        "test_hook_failure_modes.PolicyVariableTest.test_guard_check_reads_the_same_way",
        "scripts/xt_adapter.py",
        swap('not in ("", *values)', 'in ("a", *values)'),
        "reads_the_same_way",
    ),
    "biến đọc qua hằng không có trong README": own(
        "BASE-CFG-003",
        "EnvironmentTest",
        "scripts/xt_history.py",
        tail('MOI = "XT_BIEN_MOI"\n'),
        "XT_BIEN_MOI",
    ),
    "khoá riêng không còn bị bỏ qua": Part("BASE-CFG-003", "", Mutation(".gitignore", drop("*.pem\n"), "OK")),
    "XT_DEBUG bật sẵn": other(
        "BASE-CFG-007",
        "test_xt_cli.VersionAndMainTest.test_oserror_is_one_line_unless_debug",
        XT,
        swap(TRACEBACK, 'if os.environ.get("XT_DEBUG", "1"):'),
        "one_line_unless_debug",
    ),
    "dashboard mở CORS": own(
        "BASE-CFG-007",
        "DashboardDefaultsTest",
        SERVER,
        swap('("X-Content-Type-Options", "nosniff"),', '("Access-Control-Allow-Origin", "*"),'),
        "access-control",
    ),
    "dashboard trả JSON không khai charset": own(
        "BASE-DATA-001", "DashboardDefaultsTest", SERVER, swap("json; charset=utf-8", "json"), "charset"
    ),
    "tên model trong sổ review không chuẩn hoá": other(
        "BASE-DATA-002",
        "test_merge.PrNextCliTest.test_reviewed_models_are_stored_in_nfc",
        XT,
        swap('{k: unicodedata.normalize("NFC", v) for k, v in models if v}', "{k: v for k, v in models if v}"),
        "stored_in_nfc",
    ),
    "tuỳ chọn số lấy mặc định bằng or": own(
        "BASE-DATA-003",
        "ZeroIsAValueTest",
        XT,
        swap(
            "def _loop_defer(args: argparse.Namespace, base: Path) -> int:\n",
            "def _loop_defer(args: argparse.Namespace, base: Path) -> int:\n    n = args.max_iterations or 100\n",
        ),
        "max_iterations",
    ),
    "tệp khoá thiếu mã băm ở một gói": own(
        "BASE-DEP-001", "LockfileTest", "requirements-dev.txt", tail("goi-moi==1.0.0\n"), "goi-moi"
    ),
    "gói npm không có tệp khoá": own(
        "BASE-DEP-001", "LockfileTest", "app/package.json", lambda _: NEW_MANIFEST, "app/package.json"
    ),
    "pnpm được phép sửa tệp khoá": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        ".github/workflows/pack-web-api.yml",
        swap("pnpm install --frozen-lockfile", "pnpm install"),
        "pnpm install",
    ),
    "npm install thay npm ci": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        ".github/workflows/pack-web-api.yml",
        swap("npm ci --prefix", "npm install --prefix"),
        "npm install",
    ),
    "pip ở dòng nối không đòi mã băm": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        "scripts/dev-task.sh",
        tail("python3 -m pip install \\\n  leftpad\n"),
        "leftpad",
    ),
    "CI chạy Node hết hỗ trợ": own(
        "BASE-DEP-003", "RuntimeSupportTest", DEP_AUDIT, swap("node-version: 24", "node-version: 18"), "nodejs 18"
    ),
    "sàn Python hạ xuống nhánh không có trong bảng": own(
        "BASE-DEP-003", "RuntimeSupportTest", XT, swap("MIN_PYTHON = (3, 13)", "MIN_PYTHON = (3, 9)"), r"python 3\.9"
    ),
    "gói quét lỗ hổng có license ngoài danh sách": other(
        "BASE-DEP-005",
        "test_blueprint_evidence.NewDependencyTest.test_every_pinned_package_has_an_accepted_license",
        DEPS,
        lambda text: (
            text.partition("## `requirements-audit.txt`")[0]
            + "## `requirements-audit.txt`"
            + text.partition("## `requirements-audit.txt`")[2].replace("| MIT |", "| AGPL-3.0-only |", 1)
        ),
        "license-allow",
    ),
    "tệp khoá pnpm không được cập nhật": own(
        "BASE-DEP-007",
        "DependabotTest",
        ".github/dependabot.yml",
        swap("directory: /framework/templates/packs/site-cms-ts/starter", "directory: /x"),
        "site-cms-ts",
    ),
    "dependabot không gom nhóm": own(
        "BASE-DEP-007", "DependabotTest", ".github/dependabot.yml", swap("    groups:\n", "    nhom:\n"), "groups"
    ),
    "bước chạy README có if": own(
        "BASE-DOC-005",
        "CiJobTest.test_readme_commands_run_in_a_blocking_job",
        CI_FILE,
        swap(README_STEP, f"{README_STEP}        if: false\n"),
        "'if'",
    ),
    "bước chạy README nuốt lỗi": own(
        "BASE-DOC-005",
        "CiJobTest.test_readme_commands_run_in_a_blocking_job",
        CI_FILE,
        swap('bash -euo pipefail "$RUNNER_TEMP/readme.sh"', 'bash "$RUNNER_TEMP/readme.sh" || true'),
        "readme.sh",
    ),
    "không còn lịch kiểm liên kết ngoài": own(
        "BASE-DOC-006", "ExternalLinksTest", LINKS, sub(r"^  schedule:\n.*\n", ""), "schedule"
    ),
    "README nêu cờ không có thật": own(
        "BASE-DOC-007",
        "ReadmeFlagsTest",
        "README.md",
        swap("blueprint-status FILE --strict", "blueprint-status FILE --chat"),
        "--chat",
    ),
    "except trần": Part(
        "BASE-ERR-001", "", Mutation(SLOTS, tail("try:\n    main([])\nexcept:\n    print(1)\n"), "E722")
    ),
    "dashboard để lộ lỗi trong phản hồi": other(
        "BASE-ERR-003",
        "test_app_server.RouteTest.test_handler_exception_is_500",
        SERVER,
        swap('_err("lỗi máy chủ")', "_err(traceback.format_exc())"),
        "exception_is_500",
    ),
    "dashboard chết khi route ném lỗi": other(
        "BASE-ERR-002",
        "test_app_server.RouteTest.test_handler_exception_is_500",
        SERVER,
        swap("        except Exception:\n            traceback", "        except KeyError:\n            traceback"),
        "exception_is_500",
    ),
    "phản hồi khung ghi nhiều dòng": other(
        "BASE-ERR-008",
        "test_xt_cli.FeedbackTest.test_add_writes_redacted_single_line_entry_with_framework_version",
        XT,
        swap('redact_feedback(_one_line(e.get(k, "")))', 'redact_feedback(e.get(k, ""))'),
        "single_line_entry",
    ),
    "log dashboard giữ ký tự điều khiển": other(
        "BASE-ERR-008",
        "test_app_server.LogTest.test_log_has_no_token_query_or_control_chars",
        SERVER,
        swap('"?"', "ch"),
        "control_chars",
    ),
    "dashboard bỏ stacktrace": other(
        "BASE-ERR-009",
        "test_app_server.RouteTest.test_handler_exception_is_500",
        SERVER,
        swap("traceback.print_exc(file=sys.stderr)", "pass"),
        "exception_is_500",
    ),
    "dashboard không đòi token": other(
        "BASE-ERR-010",
        "test_app_server.BindAndTokenTest.test_token_required_on_api",
        SERVER,
        swap("err = self._check_token()", "err = None"),
        "token_required",
    ),
    "thiếu cả hàng rào thì vẫn cho qua": other(
        "BASE-ERR-010",
        "test_hook_failure_modes.SiblingModuleTest.test_fence_missing_blocks_everything",
        ".claude/hooks/pre-bash-guard.sh",
        lambda text: re.sub(r"\bexit 2\b", "exit 0", text),
        "fence_missing",
    ),
    "lint không kiểm gì": own("BASE-GATE-001", "CiJobTest", "xt.yaml", sub("^lint: .*$", "lint: 'true'"), "lint"),
    "một lệnh khai hai lần": own("BASE-GATE-001", "CiJobTest", "xt.yaml", tail("build: python3 -V\n"), "build"),
    "noqa không có lý do": Part("BASE-GATE-003", "", Mutation(SLOTS, tail("import re  # " + "noqa\n"), "noqa")),
    "bước lint có if": own(
        "BASE-GATE-006",
        "CiJobTest",
        CI_FILE,
        swap("        run: scripts/dev-task.sh lint\n", "        if: false\n        run: scripts/dev-task.sh lint\n"),
        "'if'",
    ),
    "ruleset bị tắt": own("BASE-GATE-007", "RulesetTest", RULES, swap('"active"', '"disabled"'), "active"),
    "build đỏ mà job vẫn xanh": own(
        "BASE-GATE-008",
        "CiJobTest",
        CI_FILE,
        swap("        run: scripts/dev-task.sh build\n", "        run: scripts/dev-task.sh build || true\n"),
        "build",
    ),
    "có người được đi vòng ruleset": own(
        "BASE-REPO-008",
        "RulesetTest",
        RULES,
        swap('"bypass_actors": []', '"bypass_actors": [{"actor_id": 5}]'),
        "actor_id",
    ),
    "nhánh chính nằm trong phần loại trừ": own(
        "BASE-REPO-008", "RulesetTest", RULES, swap('"exclude": []', '"exclude": ["refs/heads/main"]'), "exclude"
    ),
    "agent được force-push": other(
        "BASE-REPO-013",
        "test_hooks.PreBashGuardTest.test_deny_destructive",
        ".claude/hooks/guard.py",
        swap(
            "def bash_decision(", 'def bash_decision(*a, **k):\n    return {"decision": "", "reason": ""}\n\n\ndef _cu('
        ),
        "deny_destructive",
    ),
    "dashboard nhận thân không phải object": other(
        "BASE-SEC-001",
        "test_app_server.PostTest",
        SERVER,
        swap("if not isinstance(body, dict):", "if body is None:"),
        "json_object",
    ),
    "bí mật trong lịch sử không được quét": own(
        "BASE-SEC-002", "SecretScanTest", SECRETS, swap("fetch-depth: 0", "fetch-depth: 1"), "fetch-depth"
    ),
    "quét bí mật không chặn merge": own(
        "BASE-SEC-002", "SecretScanTest", RULES, drop('          { "context": "gitleaks" },\n'), "gitleaks"
    ),
    "quét bí mật nuốt mã thoát": own(
        "BASE-SEC-002",
        "SecretScanTest",
        SECRETS,
        swap('/results.sarif" .\n', '/results.sarif" . || true\n'),
        "results.sarif",
    ),
    "đường dẫn chèn được lệnh shell": other(
        "BASE-SEC-007",
        "test_hooks.DevTaskTest.test_format_file_path_is_not_executed",
        "scripts/dev-task.sh",
        swap('${tmpl//\\{\\}/\\"\\$1\\"}"; return', '${tmpl//\\{\\}/$p}"; return'),
        "not_executed",
    ),
    "SQL nối chuỗi": Part(
        "BASE-SEC-007", "", Mutation(SLOTS, tail("Q = \"SELECT * FROM t WHERE a = '%s'\" % ENV\n"), "S608")
    ),
    "vi phạm mà thoát 0": other(
        "PRF-CLI-001",
        "test_xt_cli.FrameworkCommandsTest.test_validate_reports_errors_and_exit_1",
        XT,
        swap('print(f"\\n{len(errors)} lỗi.")\n        return 1', 'print(f"\\n{len(errors)} lỗi.")\n        return 0'),
        "exit_1",
    ),
    "guard cấm mà thoát 0": other(
        "PRF-CLI-001",
        "test_xt_core.GuardChokePointTest.test_guard_check_command",
        XT,
        swap("    if bad:\n        return 126\n", "    if bad:\n        return 0\n"),
        "guard_check_command",
    ),
    "lỗi in ra stdout": own(
        "PRF-CLI-003",
        "JsonOutputTest",
        XT,
        swap('print(f"✗ {why}", file=sys.stderr)', 'print(f"✗ {why}")'),
        "JsonOutputTest",
    ),
    "lỗi GitHub mà thoát 0": other(
        "PRF-CLI-001",
        "test_merge.PrStewardTest.test_publish_review",
        XT,
        lambda text: re.sub(r"(?m)^(\s+)return 3$", r"\1return 0", text),
        "0 != 3",
    ),
    "merge-watch hết giờ mà thoát 0": other(
        "PRF-CLI-001",
        "test_merge.MergeWatchTest.test_timeout_exits_three_and_flags_override",
        XT,
        lambda text: re.sub(r"(?m)^(\s+)return 3$", r"\1return 0", text),
        "exits_three",
    ),
    "chỉ kiểm định dạng một thư mục": own(
        "BASE-GATE-002", "LintCommandTest", "xt.yaml", swap(FORMATS, "ruff format --check scripts"), "ruff format"
    ),
    "định dạng lệch mà lint vẫn xanh": own(
        "BASE-GATE-001", "LintCommandTest", "xt.yaml", swap(FORMATS, f"{FORMATS} || true"), "ruff format"
    ),
    "lint kết bằng lệnh luôn xanh": own(
        "BASE-GATE-003", "LintCommandTest", "xt.yaml", sub("^(lint: .*)$", r"\1; true"), "true"
    ),
    "lint thoát sớm": own(
        "BASE-GATE-006", "LintCommandTest", "xt.yaml", swap("lint: python3", "lint: exit 0 && python3"), "exit 0"
    ),
    "build đỏ mà lệnh vẫn xanh": own(
        "BASE-GATE-008", "CiJobTest", "xt.yaml", sub("^(build: .*)$", r"\1 || true"), "build"
    ),
    "ruff bỏ qua một thư mục": own(
        "BASE-GATE-003",
        "LintCommandTest",
        "ruff.toml",
        swap("\n[lint]\n", '\nexclude = ["tests"]\n\n[lint]\n'),
        "exclude",
    ),
    "cam kết phản hồi quá 14 ngày": Part(
        "BASE-SEC-009", "", Mutation("SECURITY.md", swap("7 ngày", "97 ngày"), SILENT)
    ),
    "giờ địa phương qua now(None)": own(
        "BASE-DATA-006", "AwareTimeTest", XT, swap("now(_dt.timezone.utc)", "now(None)"), r"now\(None\)"
    ),
    ".gitignore rỗng": Part("BASE-REPO-002", "", Mutation(".gitignore", lambda _: "\n", SILENT)),
    "tệp của editor được commit": Part(
        "BASE-REPO-002", "", Mutation(".vscode/a.json", lambda _: "{}\n", "vscode"), (("add", "-f", ".vscode/a.json"),)
    ),
    "bytecode được commit": Part(
        "BASE-REPO-002", "", Mutation("scripts/a.pyc", lambda _: "x\n", "a.pyc"), (("add", "-f", "scripts/a.pyc"),)
    ),
    "module chỉ có ở một máy": Part(
        "BASE-REPO-001",
        "",
        Mutation("NOTICE", tail("x\n"), "xt_waivers.py"),
        (("rm", "--cached", "-q", "scripts/xt_waivers.py"),),
    ),
    "khoá API viết cứng": own(
        "BASE-SEC-005", "SecretLiteralTest", SLOTS, tail('API_KEY = "' + "abcdef0123456789" + '"\n'), "API_KEY"
    ),
    "token viết cứng trong script shell": own(
        "BASE-SEC-005",
        "SecretLiteralTest",
        "scripts/dev-task.sh",
        tail("export MY_TOKEN=" + "abcdef0123456789\n"),
        "MY_TOKEN",
    ),
    "ruleset chỉ áp cho thẻ": own(
        "BASE-GATE-007", "RulesetTest", RULES, swap('"target": "branch"', '"target": "tag"'), "'tag'"
    ),
    "gitleaks luôn thoát 0": own(
        "BASE-SEC-002", "SecretScanTest", SECRETS, swap("git --redact", "git --exit-code 0 --redact"), "exit-code"
    ),
    "gitleaks chỉ quét commit cuối": own(
        "BASE-SEC-002", "SecretScanTest", SECRETS, swap("--all --diff-merges=first-parent HEAD", "-1"), "log-opts"
    ),
    "bước quét thoát trước khi quét": own(
        "BASE-SEC-002",
        "SecretScanTest",
        SECRETS,
        swap('          "$RUNNER_TEMP/gitleaks" git', '          exit 0\n          "$RUNNER_TEMP/gitleaks" git'),
        "exit",
    ),
    "gitleaks bỏ qua mọi tệp": own(
        "BASE-SEC-002", "SecretScanTest", ".gitleaks.toml", lambda _: "[allowlist]\npaths = ['.*']\n", "gitleaks.toml"
    ),
    "gitleaks miễn cả một tệp": own(
        "BASE-SEC-002", "SecretScanTest", ".gitleaksignore", tail("scripts/xt.py:generic-api-key:1\n"), "xt.py"
    ),
    "token dashboard cố định": own(
        "BASE-CFG-007",
        "DashboardResponseTest",
        SERVER,
        swap("secrets.token_urlsafe(32)", '"' + "x" * 40 + '"'),
        "mỗi lần chạy",
    ),
    "dashboard mở CORS bằng chữ thường": own(
        "BASE-CFG-007",
        "DashboardResponseTest",
        SERVER,
        swap(
            "        self.end_headers()\n",
            '        self.send_header("access-control-allow-origin", "*")\n        self.end_headers()\n',
        ),
        "access-control",
    ),
    "tắt kiểm chứng chỉ mặc định": own(
        "BASE-CFG-007",
        "TlsTest",
        "scripts/check-links.py",
        tail("import ssl\nssl._create_default_https_context = ssl._create_unverified_" + "context\n"),
        "check-links",
    ),
    "cổng chỉ có ở hook cục bộ": own(
        "BASE-GATE-006",
        "LocalGateTest",
        "scripts/dev-task.sh",
        swap("  gate-fast)\n", "  gate-fast)\n    python3 scripts/xt.py cong-moi || exit 1\n"),
        "cong-moi",
    ),
    "task mới chỉ có ở gate-fast": own(
        "BASE-GATE-006",
        "LocalGateTest",
        "scripts/dev-task.sh",
        swap('for t in format_check lint typecheck "$FT"', 'for t in format_check lint typecheck cong_moi "$FT"'),
        "cong_moi",
    ),
    "tệp khoá pip mới không được cập nhật": own(
        "BASE-DEP-007",
        "DependabotTest",
        "tools/requirements.txt",
        lambda _: "leftpad==1.0.0 \\\n    --hash=sha256:00\n",
        "'/tools'",
    ),
    "tệp khoá của gói mẫu mất mã băm": own(
        "BASE-DEP-001",
        "LockfileTest",
        E2E_LOCK,
        lambda text: re.sub(r" \\\n    --hash=\S+", "", text),
        "greenlet",
    ),
    **{
        f"tệp khoá có dòng không ghim: {line}": own(
            "BASE-DEP-001", "LockfileTest", "requirements-dev.txt", tail(f"{line}\n"), "leftpad"
        )
        for line in ("leftpad>=1.0", "leftpad[x]==1.0.0", "leftpad @ git+https://github.com/a/b")
    },
    "cờ đứng giữa pip và install": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        "scripts/dev-task.sh",
        tail("python3 -m pip --no-cache-dir install leftpad\n"),
        "leftpad",
    ),
    "cờ đứng giữa pnpm và install": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        WEB_API,
        swap("pnpm install --frozen-lockfile", "pnpm --dir . install"),
        "pnpm --dir",
    ),
    "npm update thay npm ci": own(
        "BASE-DEP-002", "FrozenInstallTest", WEB_API, swap("npm ci --prefix", "npm update --prefix"), "npm update"
    ),
    "frozen-lockfile=false": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        WEB_API,
        swap("--frozen-lockfile", "--frozen-lockfile=false"),
        "lockfile=false",
    ),
    "lịch kiểm liên kết nuốt lỗi": own(
        "BASE-DOC-006", "ExternalLinksTest", LINKS, swap("--timeout 20", "--timeout 20 || true"), "true"
    ),
    "job kiểm liên kết bị tắt": own(
        "BASE-DOC-006",
        "ExternalLinksTest",
        LINKS,
        swap("    name: external-links\n", "    name: external-links\n    if: false\n"),
        "'if'",
    ),
    "job build không cài đóng băng": own("BASE-GATE-008", "CiJobTest", CI_FILE, drop(INSTALL_STEP), "pip install"),
    "job build lấy mã ở thẻ cũ": own(
        "BASE-GATE-008",
        "CiJobTest",
        CI_FILE,
        swap("          fetch-depth: 0 #", "          ref: v3.48.0\n          fetch-depth: 0 #"),
        "'ref'",
    ),
    "biến có chữ số không có trong README": own(
        "BASE-CFG-003", "EnvironmentTest", SLOTS, tail('os.environ.get("XT_L4_MOI")\n'), "XT_L4_MOI"
    ),
    "biến shell không ngoặc không có trong README": own(
        "BASE-CFG-003", "EnvironmentTest", "scripts/dev-task.sh", tail('[ "$XT_MOI" = 1 ]\n'), "XT_MOI"
    ),
    "lệnh hỏi lại bằng getpass": own(
        "PRF-CLI-006", "NoPromptTest", SLOTS, tail("import getpass\ngetpass.getpass()\n"), "xt_slots"
    ),
    "biến truyền bằng tham số có tên không có trong README": own(
        "BASE-CFG-003", "EnvironmentTest", SLOTS, tail("env.update(XT_HOAN_TOAN_MOI='1')\n"), "XT_HOAN_TOAN_MOI"
    ),
    "biến shell chỉ được gán không có trong README": own(
        "BASE-CFG-003", "EnvironmentTest", "scripts/dev-task.sh", tail("XT_CHI_GAN=1 lenh\n"), "XT_CHI_GAN"
    ),
    "biến chỉ có ở workflow không có trong README": own(
        "BASE-CFG-003",
        "EnvironmentTest",
        LINKS,
        swap("    name: external-links\n", "    name: external-links\n    if: vars.XT_CHI_O_CI\n"),
        "XT_CHI_O_CI",
    ),
    "ruff.toml tắt luật bằng bảng riêng": own(
        "BASE-GATE-003",
        "LintCommandTest",
        "ruff.toml",
        tail('\n[lint.per-file-ignores]\n"scripts/*" = ["F401", "F821", "C901"]\n'),
        "per-file-ignores",
    ),
    "ruff.toml nới trần độ phức tạp": own(
        "BASE-GATE-003", "LintCommandTest", "ruff.toml", swap("max-complexity = 10", "max-complexity = 99"), "99"
    ),
    "pyproject.toml ở thư mục con đổi luật ruff": own(
        "BASE-GATE-003",
        "LintCommandTest",
        "scripts/pyproject.toml",
        lambda _: '[tool.ruff.lint]\nselect = ["E9"]\n',
        "scripts/pyproject.toml",
    ),
    ".gitignore làm ruff bỏ qua một tệp": own(
        "BASE-GATE-003", "LintCommandTest", ".gitignore", tail("scripts/xt_slots.py\n"), "xt_slots"
    ),
    **{
        f"tắt luật cả tệp: {mark}": Part("BASE-GATE-003", "", Mutation(SLOTS, unchecked(mark), re.escape(mark)))
        for mark in ("ruff: " + "noqa", "flake8: " + "noqa", "ruff: " + "disable[F401]")
    },
    **{
        f"cổng cục bộ thêm lệnh: {line}": own(
            "BASE-GATE-006",
            "LocalGateTest",
            "scripts/dev-task.sh",
            swap("  gate-fast)\n    rc=0\n", f"  gate-fast)\n    rc=0\n    {line}\n"),
            "cong.moi",
        )
        for line in (
            "if ! python3 scripts/xt.py cong-moi; then exit 1; fi",
            "run_task cong_moi || exit 1",
            "for x in cong_moi; do run_task $x || exit 1; done",
        )
    },
    "gate-par thêm task không có ở CI": own(
        "BASE-GATE-006",
        "LocalGateTest",
        "scripts/dev-task.sh",
        swap('"typecheck" "lint" ', '"cong_moi" "lint" '),
        "moi",
    ),
    **{
        f"lệnh cài viết kiểu khác: {line}": own(
            "BASE-DEP-002", "FrozenInstallTest", "scripts/dev-task.sh", tail(f"{line}\n"), "dev-task"
        )
        for line in (
            '"$VENV/bin/pip" install leftpad',
            "pip3.15 install leftpad",
            '"$(command -v npm)" install',
            "yarn",
            "cd x && yarn --silent",
        )
    },
    "pip trong nháy ở workflow": own(
        "BASE-DEP-002",
        "FrozenInstallTest",
        CI_FILE,
        swap(README_STEP, f"      - run: '\"$RUNNER_TEMP/venv/bin/pip\" install leftpad'\n{README_STEP}"),
        "leftpad",
    ),
    **{
        f"bí mật dự phòng viết cứng: {line}": own("BASE-SEC-005", "SecretLiteralTest", SLOTS, tail(f"{line}\n"), why)
        for line, why in (
            (f'ADMIN_TOKEN = os.environ.get("XT_SLOTS_TOKEN") or "{FAKE}"', "ADMIN_TOKEN"),
            (f'T = os.environ.get("XT_APP_TOKEN", "{FAKE}")', "XT_APP_TOKEN"),
            (f'def f(token="{FAKE}"): ...', "token"),
        )
    },
    "bí mật dự phòng trong script shell": own(
        "BASE-SEC-005",
        "SecretLiteralTest",
        "scripts/dev-task.sh",
        tail(f'MY_TOKEN="${{MY_TOKEN:-{FAKE}}}"\n'),
        "MY_TOKEN",
    ),
    "date không có -u": own(
        "BASE-DATA-006",
        "AwareTimeTest",
        "scripts/xt-perm-setup.sh",
        swap("date -u +%Y-%m-%dT%H:%M:%SZ", "date -Iseconds"),
        "Iseconds",
    ),
    "date với định dạng trong nháy": own(
        "BASE-DATA-006", "AwareTimeTest", "scripts/dev-task.sh", tail("t=\"$(date '+%F %T')\"\n"), "%F"
    ),
    "strftime lấy giờ địa phương": own(
        "BASE-DATA-006", "AwareTimeTest", SLOTS, tail('time.strftime("%Y-%m-%dT%H:%M:%S")\n'), "strftime"
    ),
    "tệp .json tĩnh không khai charset": own(
        "BASE-DATA-001",
        "DashboardDefaultsTest",
        SERVER,
        swap('".json": JSON_TYPE', '".json": "application/json"'),
        "json",
    ),
}


def prepare(base: Path) -> None:
    """Bản chép có remote, thẻ phiên bản và `origin/main` như một bản clone thật."""
    base.mkdir()
    copy_tree(base)
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    fixture_git(base, "remote", "add", "origin", "https://example.invalid/x.git")
    fixture_git(base, "update-ref", "refs/remotes/origin/main", "HEAD")
    for name in {"v3.20.0", f"v{version}"}:
        fixture_git(base, "tag", "-a", name, "-m", name)


class BreakTest(unittest.TestCase):
    def test_every_done_must_has_a_break_that_turns_its_check_red(self) -> None:
        checks = commands()
        done = {c["id"] for c in xt.blueprint_checks(ROOT / "BLUEPRINT.md")["checks"] if c["level"] == "MUST"}
        self.assertEqual(sorted(done - set(MUTATIONS)), sorted(BREAKS), "MUST mới đánh đạt thì thêm một cách phá ở đây")
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-must-")))
        prepare(tmp / "goc")

        def after(item: str) -> tuple[int, str]:
            with tempfile.TemporaryDirectory(dir=tmp) as work:
                tree = Path(work) / item
                mutate(tmp / "goc", tree, [BREAKS[item].change])
                for step in BREAKS[item].git:
                    fixture_git(tree, *step)
                return run_check(tree, checks[item])

        with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
            intact = dict(zip(BREAKS, pool.map(lambda item: run_check(tmp / "goc", checks[item]), BREAKS), strict=True))
            results = dict(zip(BREAKS, pool.map(after, BREAKS), strict=True))
        for item, (code, out) in results.items():
            with self.subTest(item=item):
                self.assertEqual(intact[item][0], 0, f"bản chưa sửa phải xanh: {intact[item][1][-3000:]}")
                self.assertNotEqual(code, 0, "mệnh đề đã sai mà lệnh kiểm vẫn xanh")
                self.assertRegex(out, BREAKS[item].change.why)


class PartTest(unittest.TestCase):
    def test_every_part_of_a_must_is_measured(self) -> None:
        checks = commands()
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-must-")))
        prepare(tmp / "goc")

        def command(part: Part) -> str:
            return f"python3 -m unittest -q {part.test}" if part.test else checks[part.item]

        def after(row: tuple[int, Part]) -> tuple[int, str]:
            with tempfile.TemporaryDirectory(dir=tmp) as work:
                tree = Path(work) / str(row[0])
                mutate(tmp / "goc", tree, [row[1].change])
                for step in row[1].git:
                    fixture_git(tree, *step)
                return run_check(tree, command(row[1]))

        with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
            once = sorted({command(p) for p in PARTS.values()})
            intact = dict(zip(once, pool.map(lambda cmd: run_check(tmp / "goc", cmd), once), strict=True))
            results = list(pool.map(after, enumerate(PARTS.values())))
        for (name, part), (code, out) in zip(PARTS.items(), results, strict=True):
            with self.subTest(part=name, item=part.item):
                clean = intact[command(part)]
                self.assertEqual(clean[0], 0, f"bản chưa sửa phải xanh: {clean[1][-3000:]}")
                named = [word for word in checks[part.item].split() if f"{part.test}.".startswith(f"{word}.")]
                self.assertTrue(named or not part.test, "test không nằm trong lệnh của mục")
                self.assertNotEqual(code, 0, "mệnh đề đã sai mà lệnh kiểm vẫn xanh")
                self.assertRegex(out, part.change.why)


def other_parts(command: str) -> str:
    """Phần của một lệnh kiểm không phải `unittest`."""
    return " && ".join(part for part in command.split(" && ") if not part.startswith("python3 -m unittest "))


class CommandPartsTest(unittest.TestCase):
    """Phần không phải `unittest` của lệnh kiểm, cho bản đồ yêu cầu một ca máy để gắn chứng cứ. Tên ca là ID của mục."""

    def assert_green(self, item: str) -> None:
        command = other_parts(commands()[item])
        self.assertTrue(command)
        code, out = run_check(ROOT, command)
        self.assertEqual(code, 0, out[-3000:])

    def test_base_doc_003(self) -> None:
        self.assert_green("BASE-DOC-003")

    def test_base_err_004(self) -> None:
        self.assert_green("BASE-ERR-004")


def sources(*suffixes: str) -> dict[str, str]:
    """Mã công cụ và hook của khung."""
    return {
        rel: (ROOT / rel).read_text(encoding="utf-8")
        for rel in tracked(ROOT)
        if rel.startswith(("scripts/", ".claude/hooks/")) and rel.endswith(suffixes)
    }


class EnvironmentTest(unittest.TestCase):
    INTERNAL = {"XT_ROOT", "XT_POLICY_GIVEN", "XT_PHASE_GIVEN"}  # `_lib.sh` tự gán, giá trị đặt từ ngoài bị ghi đè

    def test_every_variable_is_named_in_the_readme(self) -> None:
        """BASE-CFG-003: ở mã Python là tên đứng nguyên trong nháy hay làm tham số có tên (`env.update(XT_…=…)`), ở mã shell là
        chỗ đọc và chỗ gán, ở workflow là mọi tên ngoài chú thích."""
        name = r"XT_[A-Z0-9_]*[A-Z0-9]"
        used: set[str] = set()
        for text in sources(".py").values():
            used |= {a or b for a, b in re.findall(rf"[\"']({name})[\"']|[(,]\s*({name})=(?!=)", text)}
        for text in sources(".sh").values():
            used |= {a or b for a, b in re.findall(rf"\$\{{?({name})|(?<![\w$])({name})=", text)}
        for path in WORKFLOWS.glob("*.yml"):
            used |= set(re.findall(rf"\b{name}\b", "\n".join(map(strip_comment, path.read_text("utf-8").splitlines()))))
        self.assertGreater(len(used), 30)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        missing = {name for name in used if not re.search(rf"\b{name}\b", readme)}
        self.assertEqual(sorted(missing - self.INTERNAL), [])
        lib = (ROOT / ".claude/hooks/_lib.sh").read_text(encoding="utf-8")
        for name in self.INTERNAL:
            self.assertRegex(lib, rf"(?m)^(?:XT_\w+=\S+ )*{name}=")


def naive_times(tree: ast.AST) -> list[str]:
    """Lời gọi đồng hồ không ra UTC: `now`/`fromtimestamp` không truyền UTC, `utcnow` và `datetime.today` không có múi giờ,
    `time.strftime`/`time.asctime` không nhận `gmtime()`, `time.ctime` luôn là giờ địa phương."""
    found = []
    for call in calls(tree):
        name, func = called(call), ast.unparse(call.func)
        if name in ("now", "fromtimestamp"):
            given = [k.value for k in call.keywords if k.arg == "tz"] + call.args[name == "fromtimestamp" :]
            bad = not given or not re.search(r"(?:^|\.)(?:UTC|utc)$", ast.unparse(given[0]))
        elif re.fullmatch(r"(?:_*time\.)?(?:strftime|asctime)", func):
            when = call.args[name == "strftime" :][:1]
            bad = not any(isinstance(w, ast.Call) and called(w) == "gmtime" for w in when)
        else:
            clock = r"(?:.*\.)?(?:utcnow|utcfromtimestamp|localtime|datetime\.today)|(?:_*time\.)?ctime"
            bad = bool(re.fullmatch(clock, func))
        found += [f"{call.lineno}: {ast.unparse(call)}"] if bad else []
    return found


SHELL_DATE = re.compile(r"(?:^|[;&|(`{!]|\b(?:then|do|else|command|exec)\s)\s*(date(?=[\s;&|)`]|$)[^;&|)`]*)")
# `-u` đứng riêng hay gộp với `-R`; giây epoch (`+%s`) không mang múi giờ
UTC_DATE = re.compile(r"""\s(?:-[Ru]*u[Ru]*|--utc|--universal)(?=\s|$)|\s(["']?)\+%s(?:\.?%N)?\1(?=\s|$)""")


def local_dates(text: str) -> list[str]:
    """Lệnh shell lấy giờ địa phương: `date` thiếu `-u`, và `printf '%(…)T'` của bash."""
    found = []
    for n, line in logical_lines(text):
        found += [f"{n}: {hit}" for hit in SHELL_DATE.findall(line) if not UTC_DATE.search(hit)]
        found += [f"{n}: {hit}" for hit in re.findall(r"printf\b.*%\([^)]*\)T", line)]
    return found


class AwareTimeTest(unittest.TestCase):
    """BASE-DATA-006."""

    def test_every_clock_read_is_utc(self) -> None:
        label = '_dt.datetime.now().strftime("%H:%M:%S")'  # nhãn giờ `merge-watch` in ra màn hình, không lưu
        texts = sources(".py")
        self.assertEqual(texts[XT].count(label), 1)
        texts[XT] = texts[XT].replace(label, '""')
        reads = [text for text in texts.values() if re.search(r"\bnow\(|timestamp\(|today\(|localtime\(", text)]
        self.assertGreater(len(reads), 10)
        self.assertEqual([f"{rel}:{hit}" for rel, text in texts.items() for hit in naive_times(ast.parse(text))], [])
        shell = {rel: local_dates(text) for rel, text in sources(".sh").items()}
        self.assertEqual({rel: hits for rel, hits in shell.items() if hits}, {}, "`date` thiếu `-u`")

    def test_only_a_shell_date_in_utc_counts(self) -> None:
        for line, bad in (
            ("date", True),
            ("t=$(date +%F)", True),
            ("t=\"$(date '+%F %T')\"", True),
            ("t=`date -Iminutes`", True),
            ("if x; then date; fi", True),
            ("date \\\n  +%F", True),
            ("date '+%s %F'", True),
            ("printf '%(%F)T' -1", True),
            ("t=$(date -u +%F)", False),
            ("t=$(date --utc -Iseconds)", False),
            ("date -Ru", False),
            ("t=$(date +%s.%N 2>/dev/null || date +%s)", False),
            ("date=1; echo $date # date", False),
        ):
            with self.subTest(line=line):
                self.assertEqual(bool(local_dates(line)), bad)

    def test_only_an_explicit_utc_counts(self) -> None:
        for source, bad in (
            ("datetime.now()", True),
            ("datetime.now(None)", True),
            ("datetime.now(tz=None)", True),
            ("datetime.now(tz=dt.UTC)", False),
            ("dt.datetime.now(dt.timezone.utc)", False),
            ("datetime.fromtimestamp(x)", True),
            ("datetime.fromtimestamp(x, UTC)", False),
            ("dt.datetime.utcnow()", True),
            ("dt.datetime.today()", True),
            ("dt.date.today()", False),  # ngày của người dùng, không phải thời điểm
            ("time.strftime('%F')", True),
            ("time.strftime('%F', time.localtime(x))", True),
            ("time.strftime('%F', time.gmtime())", False),
            ("strftime('%F')", True),
            ("when.strftime('%F')", False),  # múi giờ do nơi tạo `when` quyết định
            ("time.ctime()", True),
            ("time.asctime()", True),
            ("time.asctime(time.gmtime(x))", False),
        ):
            with self.subTest(source=source):
                self.assertEqual(bool(naive_times(ast.parse(source))), bad)


SECRET_NAME = r"(?i:passw|passphrase|secret|token|api_?key|private_?key|credential)"
SECRET_VALUE = r"[A-Za-z0-9+/_.=-]{8,}"


READS = ("get", "getenv", "pop", "setdefault")  # đối số thứ hai là giá trị dùng khi thiếu biến


def literal_values(node: ast.AST | None) -> list[str]:
    """Các chuỗi viết sẵn mà biểu thức có thể trả ra: chính nó, một vế của `or`/`and`, một nhánh của `if`, giá trị mặc định."""
    if isinstance(node, ast.Constant):
        return [node.value.decode(errors="replace") if isinstance(node.value, bytes) else str(node.value)]
    parts: list[ast.expr] = []
    if isinstance(node, ast.BoolOp):
        parts = node.values
    elif isinstance(node, ast.IfExp):
        parts = [node.body, node.orelse]
    elif isinstance(node, ast.Call):
        parts = default_values(node)
    return [value for part in parts for value in literal_values(part)]


def default_values(call: ast.Call) -> list[ast.expr]:
    named = [k.value for k in call.keywords if k.arg in ("default", "fallback")]
    return named + (call.args[1:2] if called(call) in READS else [])


def parameter_defaults(args: ast.arguments) -> list[tuple[str, ast.expr | None]]:
    plain = [*args.posonlyargs, *args.args]
    pairs: list[tuple[str, ast.expr | None]] = [
        (a.arg, v) for a, v in zip(plain[len(plain) - len(args.defaults) :], args.defaults, strict=True)
    ]
    return pairs + [(a.arg, v) for a, v in zip(args.kwonlyargs, args.kw_defaults, strict=True)]


def assigned(target: ast.expr, value: ast.expr) -> list[tuple[str, ast.expr | None]]:
    """`a, b = 1, 2` tách thành từng cặp."""
    if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
        return [(ast.unparse(t), v) for t, v in zip(target.elts, value.elts, strict=True)]
    return [(ast.unparse(target), value)]


def named_values(node: ast.AST) -> list[tuple[str, ast.expr | None]]:
    """(tên, biểu thức) mà một nút gắn với nhau. Với lời gọi có giá trị mặc định, tên là đối số chữ của nó."""
    if isinstance(node, ast.Assign):
        return [pair for target in node.targets for pair in assigned(target, node.value)]
    if isinstance(node, ast.AnnAssign | ast.NamedExpr):
        return [(ast.unparse(node.target), node.value)]
    if isinstance(node, ast.keyword):
        return [(node.arg or "", node.value)]
    if isinstance(node, ast.Dict):
        return [(ast.unparse(k).strip("'"), v) for k, v in zip(node.keys, node.values, strict=True) if k]
    if isinstance(node, ast.arguments):
        return parameter_defaults(node)
    if isinstance(node, ast.Call):
        given = default_values(node)
        names = [str(a.value) for a in node.args if a not in given and isinstance(a, ast.Constant)]
        return [(name.lstrip("-").replace("-", "_"), value) for name in names for value in given]
    return []


def literal_secrets(tree: ast.AST) -> list[str]:
    """Tên nghe như bí mật nhận một chuỗi liền không dấu cách, viết thẳng hay làm giá trị dự phòng."""
    return [
        name
        for node in ast.walk(tree)
        for name, value in named_values(node)
        if re.fullmatch(rf"[\w.]*{SECRET_NAME}[\w.]*", name)
        and any(re.fullmatch(SECRET_VALUE, text) for text in literal_values(value))
    ]


# `…_NAME` là tên của bí mật, không phải giá trị. Phép gán có thể đứng trước một lệnh khác; `${TÊN:-…}` là giá trị dự phòng
SHELL_SECRET = re.compile(
    rf"""(?:^|(?<=[\s;&(]))(\w*{SECRET_NAME}\w*)(?<!_NAME)=["']?{SECRET_VALUE}["']?(?=[\s;&|)]|$)"""
    rf"""|\$\{{(\w*{SECRET_NAME}\w*)(?<!_NAME):?[-=]["']?{SECRET_VALUE}["']?\}}""",
    re.M,
)


def shell_secrets(text: str) -> list[str]:
    return [plain or fallback for plain, fallback in SHELL_SECRET.findall(text)]


class SecretLiteralTest(unittest.TestCase):
    """BASE-SEC-005."""

    LABEL = "scripts/xt_cost_ingest.py: tokens"  # nhãn `measured` của cột số token đã dùng, không phải bí mật

    def test_no_secret_is_written_in_the_code(self) -> None:
        found = [f"{rel}: {name}" for rel, text in sources(".py").items() for name in literal_secrets(ast.parse(text))]
        found += [f"{rel}: {name}" for rel, text in sources(".sh").items() for name in shell_secrets(text)]
        self.assertEqual(found, [self.LABEL])

    def test_every_way_to_name_a_literal_is_seen(self) -> None:
        value = "abcdef" + "0123"
        for source, count in (
            (f"API_KEY = '{value}'", 1),
            (f"self.token: str = '{value}'", 1),
            (f"f(password='{value}')", 1),
            (f"x = {{'secret': '{value}'}}", 1),
            ("TOKEN = os.environ['T']", 0),
            ("TOKEN = ''", 0),
            ("SECRET_HELP = 'nhập khoá ở đây'", 0),
            (f"x = {{**y, 'k': '{value}'}}", 0),
            (f"TOKEN = os.environ.get('T') or '{value}'", 1),
            (f"TOKEN = '{value}' if x else y", 1),
            (f"TOKEN = os.getenv('T', '{value}')", 1),
            (f"TOKEN = b'{value}'", 1),
            (f"TOKEN, y = '{value}', 1", 1),
            (f"if (token := '{value}'): pass", 1),
            (f"x = os.environ.get('T_TOKEN', '{value}')", 1),
            (f"x = os.environ.setdefault('T_TOKEN', default='{value}')", 1),
            (f"p.add_argument('-t', '--api-token', default='{value}')", 1),
            (f"def f(a, token='{value}'): pass", 1),
            (f"f = lambda *, password='{value}': 0", 1),
            ("def f(token, *, secret, key=None): pass", 0),
            ("x = os.environ.get('T_TOKEN')", 0),
            ("x = os.environ.get('T_TOKEN', '')", 0),
            (f"x = os.environ.get('MAU', '{value}')", 0),
        ):
            with self.subTest(source=source):
                self.assertEqual(len(literal_secrets(ast.parse(source))), count)

    def test_every_shell_form_is_seen(self) -> None:
        value = "abcdef" + "0123"
        for line, count in (
            (f"MY_TOKEN={value}", 1),
            (f"  local api_key='{value}'  # khoá", 1),
            (f"MY_TOKEN={value} lenh", 1),
            (f'x="${{MY_TOKEN:-{value}}}"', 1),
            (f'x="${{MY_TOKEN-{value}}}"', 1),
            (f': "${{MY_TOKEN:={value}}}"', 1),
            ('MY_TOKEN="${MY_TOKEN:-}"', 0),
            ('x="${MY_TOKEN:?thiếu token}"', 0),
            ("SECRET_NAME=XT_STEWARD_TOKEN", 0),
            (f'x="${{MAU:-{value}}}"', 0),
        ):
            with self.subTest(line=line):
                self.assertEqual(len(shell_secrets(line)), count)


class DashboardDefaultsTest(unittest.TestCase):
    def test_no_cors_and_utf8_everywhere(self) -> None:
        """BASE-CFG-007, BASE-DATA-001: dashboard không mở CORS, mọi kiểu chữ nó trả khai `charset=utf-8`."""
        from xt_app import server

        names = [name.lower() for name, _ in server.SECURITY_HEADERS]
        self.assertEqual([name for name in names if name.startswith("access-control")], [])
        self.assertNotIn("access-control", (ROOT / SERVER).read_text(encoding="utf-8").lower())
        # bảng tệp tĩnh tra theo đuôi; chuỗi trần chỉ được dùng một lần, để so với kiểu mà request khai
        kinds = {suffix: kind for suffix, kind in server.CONTENT_TYPES.items() if re.match(r"text/|application/", kind)}
        self.assertLessEqual({".html", ".css", ".js", ".json"}, set(kinds))
        spoken = [*kinds.values(), server.JSON_TYPE]
        self.assertEqual([kind for kind in spoken if not kind.endswith("; charset=utf-8")], [])
        text = (ROOT / SERVER).read_text(encoding="utf-8")
        bare_kinds = re.findall(r'"(?:text|application)/(?:html|css|javascript|json)"', text)
        self.assertEqual(bare_kinds, ['"application/json"'], "kiểu chữ không khai charset")


class DashboardResponseTest(ServerCase):
    """BASE-CFG-007."""

    def test_no_response_opens_cors(self) -> None:
        for method, path in (("GET", "/"), ("GET", "/api/health"), ("OPTIONS", "/api/health"), ("GET", "/khong-co")):
            with self.subTest(method=method, path=path):
                _, headers, _ = self.req(method, path, [("Origin", f"http://{self.host()}")])
                self.assertEqual([name for name in headers if name.startswith("access-control")], [])

    def test_every_run_gets_its_own_token(self) -> None:
        from xt_app import server

        made = [server.make_server("XT", self.base, self.fw, self.static, routes={}) for _ in range(2)]
        for srv, _ in made:
            srv.server_close()
        self.assertNotEqual(made[0][1], made[1][1], "token phải khác nhau ở mỗi lần chạy")
        self.assertGreaterEqual(min(len(token) for _, token in made), 32)
        self.assertNotRegex(inspect.getsource(xt.cmd_app), r"\btoken=")  # lệnh thật để máy chủ tự sinh token


class TlsTest(unittest.TestCase):
    def test_certificates_are_always_verified(self) -> None:
        """BASE-CFG-007: TLS mặc định, đo bằng đúng lệnh của BASE-SEC-004."""
        code, out = run_check(ROOT, commands()["BASE-SEC-004"])
        self.assertEqual(code, 0, out[-3000:])


def numeric_options() -> set[str]:
    """Tên của mọi tuỳ chọn số của `xt.py`: 0 là giá trị hợp lệ, không phải thiếu."""
    import argparse

    found: set[str] = set()
    queue = [xt.build_parser()]
    for parser in queue:
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                queue += list(action.choices.values())
            elif action.option_strings and not action.choices and action.type in (int, float, xt._nonneg_int):
                found.add(action.dest)
    return found


def truthy_uses(tree: ast.AST, names: set[str]) -> list[str]:
    """Chỗ coi `args.<tên>` như đúng/sai: vế của `or`/`and`, điều kiện của `if`, đối số của `not`."""
    found = []
    for node in ast.walk(tree):
        parts: list[ast.expr] = []
        if isinstance(node, ast.BoolOp):
            parts = node.values
        elif isinstance(node, ast.If | ast.IfExp | ast.While):
            parts = [node.test]
        elif isinstance(node, ast.UnaryOp):
            parts = [node.operand]
        found += [f"{p.lineno}: {p.attr}" for p in parts if isinstance(p, ast.Attribute) and p.attr in names]
    return found


class ZeroIsAValueTest(unittest.TestCase):
    """BASE-DATA-003: `--hours 0` khác với không khai `--hours`."""

    def test_no_numeric_option_is_read_as_a_boolean(self) -> None:
        names = numeric_options()
        self.assertLessEqual({"hours", "max_iterations", "cost_usd"}, names)
        self.assertEqual(truthy_uses(ast.parse((ROOT / XT).read_text(encoding="utf-8")), names), [])

    def test_only_truth_tests_count(self) -> None:
        for source, found in (
            ("args.hours or 1", ["1: hours"]),
            ("if args.hours:\n    pass", ["1: hours"]),
            ("x = not args.hours", ["1: hours"]),
            ("if args.hours is not None and args.name:\n    pass", []),
        ):
            with self.subTest(source=source):
                self.assertEqual(truthy_uses(ast.parse(source), {"hours"}), found)


LOCKS = {"package-lock.json": "npm", "pnpm-lock.yaml": "npm"}
PINNED_LINE = re.compile(r"[\w.-]+==[^\s;]+(?: ;[^#]+?)?(?: --hash=sha256:[0-9a-f]{64})+")


def pip_locks() -> list[str]:
    return [rel for rel in tracked(ROOT) if re.fullmatch(r"requirements[\w.-]*\.txt", Path(rel).name)]


class LockfileTest(unittest.TestCase):
    """BASE-DEP-001."""

    def test_every_pin_has_a_hash(self) -> None:
        """Mọi tệp khoá pip của repo, kể cả của gói mẫu: mỗi dòng là `tên==bản` kèm mã băm, không có dạng nào khác."""
        files = pip_locks()
        self.assertGreaterEqual(len(files), 4)
        for rel in files:
            lines = [" ".join(ln.split()) for _, ln in logical_lines((ROOT / rel).read_text(encoding="utf-8")) if ln]
            with self.subTest(lockfile=rel):
                self.assertTrue(lines)
                self.assertEqual([f"{rel}: {ln[:60]}" for ln in lines if not PINNED_LINE.fullmatch(ln)], [])

    def test_every_package_manifest_has_a_committed_lockfile(self) -> None:
        files = tracked(ROOT)
        manifests = [r for r in files if Path(r).name == "package.json" and not r.startswith("tests/fixtures/")]
        self.assertGreaterEqual(len(manifests), 3)
        locked = {str(Path(rel).parent) for rel in files if Path(rel).name in LOCKS}
        self.assertEqual([rel for rel in manifests if str(Path(rel).parent) not in locked], [])


# Đọc sau khi bỏ dấu nháy: `"$VENV/bin/pip" install`, `pip3.15 install`, `"$(command -v npm)" install` đều tính.
INSTALL = re.compile(r"\b(pip|npm|pnpm|yarn|bun|poetry|uv)(?:\d[\d.]*)?\)?((?:[ \t]+[^\s;&|]+)+)")
# `yarn` không kèm lệnh con là lệnh cài: chỉ tính khi đứng ở đầu một câu lệnh, theo sau chỉ có cờ
BARE_YARN = re.compile(
    r"(?:^(?:- )?(?:(?!cache:|package-manager:)[\w-]+: )?|[;&|(!{]|\b(?:then|do|else|exec)\s)\s*(?:\w+=\S*\s+)*"
    r"(?:\S*/)?yarn((?:[ \t]+-[^\s;&|)]+)*)\s*(?=$|[;&|)])"
)
NPM_CLEAN = {"ci", "clean-install", "install-clean", "ic"}
INSTALL_WORDS = {"install", "i", "sync", "add", "update", "upgrade", "up"} | NPM_CLEAN
# Cờ khiến lệnh cài thất bại khi manifest lệch tệp khoá; `npm` chỉ có lệnh `ci`.
FROZEN = {
    "pip": {"--require-hashes"},
    "uv": {"--require-hashes", "--locked"},
    "pnpm": {"--frozen-lockfile"},
    "yarn": {"--immutable", "--frozen-lockfile"},
    "bun": {"--frozen-lockfile"},
}


def loose_installs(line: str) -> tuple[int, list[str]]:
    """(số lệnh cài trong một dòng shell, các lệnh không đóng băng). Cờ đứng giữa tên công cụ và lệnh con vẫn tính."""
    line = re.sub(r"[\"']", "", line)
    found = [(hit[1], hit[2].split(), hit[0]) for hit in INSTALL.finditer(line)]
    found = [(tool, words, text) for tool, words, text in found if INSTALL_WORDS & set(words)]
    found += [("yarn", ["install", *hit[1].split()], hit[0]) for hit in BARE_YARN.finditer(line)]
    seen, loose = 0, []
    for tool, words, text in found:
        if tool == "uv" and words[0] == "python":  # `uv python install` cài trình thông dịch
            continue
        verbs = [word for word in words if word in INSTALL_WORDS]
        seen += 1
        frozen = set(verbs) <= NPM_CLEAN if tool == "npm" else bool(FROZEN.get(tool, set()) & set(words))
        if not frozen or verbs[0] in ("add", "update", "upgrade", "up") or "--no-frozen-lockfile" in words:
            loose.append(text.strip())
    return seen, loose


class FrozenInstallTest(unittest.TestCase):
    """BASE-DEP-002."""

    def test_every_install_command_refuses_a_stale_lockfile(self) -> None:
        """Mọi lệnh cài trong workflow, `xt.yaml` và script shell của khung; dòng nối bằng `\\` đọc liền."""
        files = [
            rel for rel in tracked(ROOT) if re.fullmatch(r"\.github/workflows/\S+\.ya?ml|xt\.yaml|scripts/\S+\.sh", rel)
        ]
        found = [
            (rel, *loose_installs(line))
            for rel in files
            for _, line in logical_lines((ROOT / rel).read_text(encoding="utf-8"))
        ]
        self.assertGreaterEqual(sum(seen for _, seen, _ in found), 12)
        self.assertEqual([f"{rel}: {text}" for rel, _, loose in found for text in loose], [])

    def test_only_a_command_that_fails_on_drift_counts(self) -> None:
        for line, loose in (
            ("pip install --require-hashes -r a.txt", 0),
            ("pip --no-cache-dir install a", 1),
            ("pnpm --dir . install --frozen-lockfile", 0),
            ("pnpm install --frozen-lockfile=false", 1),
            ("pnpm install --frozen-lockfile --no-frozen-lockfile", 1),
            ("pnpm add a --frozen-lockfile", 1),
            ("npm --prefix x ci", 0),
            ("npm i", 1),
            ("yarn install --immutable", 0),
            ("uv sync --frozen", 1),  # không so tệp khoá với manifest
            ("uv sync --locked && uv pip install a", 1),
            ("poetry install", 1),
            ("uv python install 3.15", 0),
            ("npm audit && pnpm build", 0),
            ('"$VENV/bin/pip" install a', 1),
            ('"$VENV/bin/pip" install --require-hashes -r a.txt', 0),
            ("pip3.15 install a", 1),
            ("pip3.15 install --require-hashes -r a.txt", 0),
            ('"$(command -v npm)" install', 1),
            ("npm clean-install", 0),
            ("yarn", 1),
            ("run: yarn", 1),
            ("cd x && yarn --silent; ls", 1),
            ("yarn --immutable", 0),
            ("yarn test", 0),
            ("cache: yarn", 0),
            ('echo "yarn"', 0),
        ):
            with self.subTest(line=line):
                self.assertEqual(len(loose_installs(line)[1]), loose)


class RuntimeSupportTest(unittest.TestCase):
    def test_every_pinned_runtime_is_a_supported_branch(self) -> None:
        """BASE-DEP-003: so với `runtime-versions.json` ở ngày tra bảng cộng 90 ngày; lịch `source-freshness` nhắc khi bảng cũ,
        nên CI không tự đỏ theo ngày (như `test_runtime_versions`)."""
        rows = json.loads((ROOT / "framework/runtime-versions.json").read_text(encoding="utf-8"))["runtimes"]
        table = {f"{r['product']} {r['branch']}": r for r in rows}
        python = [(ROOT / ".python-version").read_text(encoding="utf-8").strip(), "{}.{}".format(*xt.MIN_PYTHON)]
        node: list[str] = []
        for path in sorted(WORKFLOWS.glob("*.yml")):
            text = path.read_text(encoding="utf-8")
            python += re.findall(r"""(?m)^\s*python-version: ["']?(\d[\d.]*)""", text)
            node += re.findall(r"""(?m)^\s*node-version: ["']?(\d+)""", text)
        self.assertGreaterEqual(min(len(python), len(node)), 4)
        used = {f"python {'.'.join(v.split('.')[:2])}" for v in python} | {f"nodejs {v}" for v in node}
        self.assertEqual(sorted(used - set(table)), [], "nhánh không có trong bảng còn được hỗ trợ")
        for key in sorted(used):
            with self.subTest(runtime=key):
                limit = date.fromisoformat(table[key]["checked"]) + timedelta(days=90)
                self.assertGreater(date.fromisoformat(table[key]["eol"]), limit)


class DependabotTest(unittest.TestCase):
    def test_every_ecosystem_in_the_repo_is_updated_on_a_schedule(self) -> None:
        """BASE-DEP-007: action, mọi thư mục có tệp khoá npm/pnpm, và mọi thư mục có tệp khoá pip. Tệp khoá pip mà mọi ghim
        đã có ở gốc thì không cần khối riêng: PR nâng ở gốc đỏ (`DependencyAuditTest`) tới khi bản chép cũng được nâng."""
        text = (ROOT / ".github/dependabot.yml").read_text(encoding="utf-8")
        blocks = {}
        for block in re.split(r"(?m)^  - package-ecosystem: ", text)[1:]:
            where = re.search(r"(?m)^    directory: (\S+)$", block)
            blocks[(block.split()[0], where[1] if where else "")] = block
        need = {("github-actions", "/"), ("pip", "/")}
        pins = {rel: set(PIN.findall((ROOT / rel).read_text(encoding="utf-8"))) for rel in pip_locks()}
        root = set().union(*(found for rel, found in pins.items() if "/" not in rel))
        need |= {("pip", f"/{Path(rel).parent}") for rel, found in pins.items() if not found <= root}
        need |= {("npm", f"/{Path(rel).parent}") for rel in tracked(ROOT) if Path(rel).name in LOCKS}
        self.assertEqual(sorted(need - set(blocks)), [])
        for key, block in blocks.items():
            for part in (r"interval: (?:daily|weekly)$", r"open-pull-requests-limit: [1-9]", r"groups:$"):
                with self.subTest(entry=key, part=part):
                    self.assertRegex(block, rf"(?m)^    +{part}")


BASH_LOOP = 'for f in scripts/*.sh .claude/hooks/*.sh; do bash -n "$f" || exit 1; done'
LINT_PARTS = (
    "python3 scripts/xt.py checks",
    "python3 scripts/check-links.py",
    "python3 scripts/xt.py static-check invisible-chars",
    "python3 -m ruff check scripts tests .claude/hooks",
    "python3 -m ruff format --check scripts tests .claude/hooks",
    BASH_LOOP,
    "shellcheck --severity=warning scripts/*.sh .claude/hooks/*.sh",
)


RUFF_CONFIG = {
    "line-length": 120,
    "target-version": "py313",
    "lint": {"select": ["E9", "F", "C901"], "mccabe": {"max-complexity": 10}},
}


class LintCommandTest(unittest.TestCase):
    """BASE-GATE-001, 002, 003, 006: `lint` là chuỗi lệnh nối bằng `&&`, bước nào đỏ thì cả lệnh đỏ."""

    def test_no_step_of_lint_can_be_ignored(self) -> None:
        parts = xt._xt_keys(ROOT)["lint"].split(" && ")
        self.assertEqual([step for step in LINT_PARTS if step not in parts], [], "lint thiếu bước")
        plain = re.compile(r"(?:python3|shellcheck) [^;|&]+")
        self.assertEqual([p for p in parts if p != BASH_LOOP and not plain.fullmatch(p)], [], "bước lint không kiểm gì")

    def test_linters_read_every_file(self) -> None:
        """So cả tệp cấu hình với bản đã duyệt, rồi hỏi chính ruff xem nó đọc những tệp nào: `exclude`, `.gitignore` hay
        `.ignore` bỏ sót một tệp đều lộ ra."""
        config = tomllib.loads((ROOT / "ruff.toml").read_text(encoding="utf-8"))
        self.assertEqual(config, RUFF_CONFIG, "đổi luật ruff thì sửa cả bản đã duyệt ở đây và nêu lý do trong PR")
        code, out = run_check(ROOT, "python3 -m ruff check --show-files scripts tests .claude/hooks")
        self.assertEqual(code, 0, out[-3000:])
        read = {str(Path(line).relative_to(ROOT)) for line in out.splitlines()}
        files = tracked(ROOT)
        code_files = {r for r in files if r.startswith(("scripts/", "tests/", ".claude/hooks/")) and r.endswith(".py")}
        self.assertEqual(sorted(code_files - read), [], "tệp ruff không đọc")
        projects = [r for r in files if re.fullmatch(r"(?:(?:scripts|tests|\.claude)/(?:.*/)?)?pyproject\.toml", r)]
        tables = {r: tomllib.loads((ROOT / r).read_text(encoding="utf-8")).get("tool", {}) for r in projects}
        self.assertEqual([r for r, tool in tables.items() if "ruff" in tool], [], "tệp cấu hình khác có thể tắt luật")
        other = [
            r for r in tracked(ROOT) if Path(r).name in (".ruff.toml", "ruff.toml", ".shellcheckrc", "shellcheckrc")
        ]
        self.assertEqual(other, ["ruff.toml"], "tệp cấu hình khác có thể tắt luật")


class LocalGateTest(unittest.TestCase):
    """BASE-GATE-006: mỗi task mà `gate`, `gate-fast` và `gate-par` của dev-task.sh chạy ở máy dev có một job CI chạy cùng
    việc. Thân `gate` và `gate-fast` được ghim nguyên văn: đổi một dòng thì thêm việc đó vào CI rồi sửa ở đây."""

    JOBS = {"build": "build", "typecheck": "typecheck", "lint": "lint", "test": "test", "critical": "critical"}
    # `FT` là `test_fast` hoặc trọn bộ test; `FLOOR`, `CRIT` chỉ có khi xt.yaml khai khoá
    ALIASES = {
        '"$FT"': "test",
        "$FLOOR": "test_floor",
        "$floor": "test_floor",
        "$CRIT": "critical",
        "$crit": "critical",
    }
    GATE = r"""
        rc=0
        FLOOR=""; [ -n "$(declared_cmd test_floor)" ] && FLOOR=test_floor
        CRIT=""; [ -n "$(declared_cmd critical)" ] && CRIT=critical
        guard_turn build typecheck lint test $FLOOR $CRIT || exit 126
        for t in build typecheck lint test $FLOOR $CRIT; do
        run_task "$t" || { rc=1; log "GATE ĐỎ ở '$t' → dừng"; break; }
        done
        gate_report "$rc" GATE"""
    GATE_FAST = r"""
        rc=0
        if CHANGED="$(changed_files)"; then export XT_CHANGED_FILES="$CHANGED"; else unset XT_CHANGED_FILES; fi
        unset XT_CHANGED_TRACKED_ONLY
        FT="$(fast_test_task)"
        if [ "$FT" = test-all ]; then guard_turn format_check lint typecheck test_list test_unit
        else guard_turn format_check lint typecheck "$FT"; fi || exit 126
        for t in format_check lint typecheck "$FT"; do
        if [ "$t" = test-all ]; then
        RAN=$((RAN + 1)); phase test-all; log "run [test-all]: mọi lớp test qua test_list/test_unit, không coverage (XT_GATE_ALL_TESTS=1)"
        ( unset XT_GATE_ALL_TESTS; test_shard 1 1 )
        else
        run_task "$t"
        fi || { rc=1; log "GATE-FAST ĐỎ ở '$t' → dừng"; break; }
        done
        gate_report "$rc" GATE-FAST"""

    def test_gate_bodies_hold_no_other_command(self) -> None:
        script = (ROOT / "scripts/dev-task.sh").read_text(encoding="utf-8")
        for gate, body in (("gate", self.GATE), ("gate-fast", self.GATE_FAST)):
            real = script.partition(f"\n  {gate})\n")[2].partition(" ;;\n")[0].splitlines()
            with self.subTest(gate=gate):
                self.assertEqual(
                    [line for raw in real if (line := strip_comment(raw).strip())],
                    [line.strip() for line in body.strip().splitlines()],
                    "thân cổng đã đổi",
                )

    def test_every_local_task_has_a_ci_job(self) -> None:
        script = (ROOT / "scripts/dev-task.sh").read_text(encoding="utf-8")
        keys = xt._xt_keys(ROOT)
        self.assertNotIn("test_floor", keys, "khai test_floor thì thêm job CI cho nó")
        self.assertNotIn("format_check", keys, "khai format_check thì nó phải nằm trong lint")
        jobs = ci_jobs(CI.read_text(encoding="utf-8"))
        loops = [re.findall(r"(?m)^\s*for t in (.+); do$", body) for body in (self.GATE, self.GATE_FAST)]
        groups = re.findall(r"(?m)^  groups=\((.+)\)$", script)
        self.assertEqual([len(found) for found in (*loops, groups)], [1, 1, 1])
        # tên nhóm của `gate-par` là danh sách task trong nháy; bỏ nháy để tách từ
        words = [w for (loop,) in loops for w in loop.split()] + re.sub(r'(\$\w+)|"', r" \1 ", groups[0]).split()
        tasks = {self.ALIASES.get(word, word) for word in words} - {"test_floor", "format_check"}
        self.assertEqual(sorted(tasks), sorted(self.JOBS), "task chỉ chạy ở máy dev")
        for task in tasks:
            with self.subTest(task=task):
                self.assertRegex(jobs[self.JOBS[task]], rf"(?m)^\s+run: scripts/dev-task\.sh {task}\b")


class CiJobTest(unittest.TestCase):
    """BASE-GATE-001, 006, 008 và BASE-DOC-005: mỗi lệnh chuẩn khai đúng một lần, là lệnh thật, và CI chạy nó ở job chặn merge."""

    def test_five_commands_are_declared_once_and_check_something(self) -> None:
        text = (ROOT / "xt.yaml").read_text(encoding="utf-8")
        keys = xt._xt_keys(ROOT)
        for key in ("format", "lint", "typecheck", "test", "build"):
            with self.subTest(key=key):
                self.assertEqual(len(re.findall(rf"(?m)^{key}:", text)), 1, key)
                self.assertFalse(xt.gate_noop(keys[key]), f"{key} rỗng hoặc không kiểm gì")

    def test_lint_and_build_block_merge(self) -> None:
        text = CI.read_text(encoding="utf-8")
        for task in ("lint", "build"):
            with self.subTest(task=task):
                assert_blocks_merge(self, text, task, f"scripts/dev-task.sh {task}")
        self.assertRegex(xt._xt_keys(ROOT)["build"], r"\Apython3 [\w./ -]+\Z", "build")

    def test_lint_and_build_start_from_a_clean_clone(self) -> None:
        """Runner mới, đúng commit của sự kiện, công cụ cài từ tệp khoá trước khi chạy lệnh."""
        jobs = ci_jobs(CI.read_text(encoding="utf-8"))
        install = "pip install --quiet --require-hashes -r requirements-dev.txt"
        for task in ("lint", "build"):
            body = bare(jobs[task])
            steps = [f"        {step}" for step in ci_steps(body)]
            used = [name[1] for step in steps if (name := re.search(r"(?m)^ {8}uses: ([\w/-]+)@", step))]
            with self.subTest(task=task):
                self.assertEqual(job_key(body, "runs-on"), "ubuntu-latest")
                self.assertEqual(used, ["actions/checkout", "actions/setup-python"])
                checkout = next(step for step in steps if "uses: actions/checkout@" in step)
                self.assertEqual(yaml_keys(checkout, 10) - {"fetch-depth", "persist-credentials"}, set())
                runs = [run_line(step.removeprefix("        ")) for step in steps]
                self.assertIn(install, runs)
                self.assertEqual(yaml_keys(steps[runs.index(install)], 8) - STEP_KEYS, set(), install)
                self.assertLess(runs.index(install), runs.index(f"scripts/dev-task.sh {task}"))

    def test_readme_commands_run_in_a_blocking_job(self) -> None:
        text = CI.read_text(encoding="utf-8")
        assert_no_default_shell(self, text)
        jobs = {name: bare(body) for name, body in ci_jobs(text).items()}
        self.assertIn(job_key(jobs["checks"], "if"), ("", DRAFT_SKIP))
        steps = [s for s in ci_steps(jobs["checks"]) if "/^## Dùng cho một dự án/" in s]
        self.assertEqual(len(steps), 1, "không có bước chạy khối lệnh README")
        self.assertEqual(yaml_keys(f"        {steps[0]}", 8), {"name", "run"})
        self.assertRegex(steps[0], r'(?m)^ {10}bash -euo pipefail "\$RUNNER_TEMP/readme\.sh"$')
        assert_quality_follows(self, jobs["quality"], "checks")
        assert_ruleset_blocks(self, "quality")


class RulesetTest(unittest.TestCase):
    def test_main_is_protected(self) -> None:
        """BASE-GATE-007, BASE-REPO-008, BASE-REPO-013: ruleset đang bật, không ai đi vòng, áp cho nhánh mặc định."""
        assert_ruleset_blocks(self, "quality", "protection-guard", "gitleaks", "dep-audit")
        ruleset = json.loads(RULESET.read_text(encoding="utf-8"))
        self.assertEqual(ruleset["conditions"]["ref_name"]["exclude"], [], "exclude")
        types = {r["type"] for r in ruleset["rules"]}
        self.assertEqual({"deletion", "non_fast_forward", "pull_request", "required_status_checks"} - types, set())
        self.assertIs(status_rule(RULESET)["strict_required_status_checks_policy"], True, "strict")


class SecretScanTest(unittest.TestCase):
    SCAN = (
        "\"$RUNNER_TEMP/gitleaks\" git --redact --no-banner --log-opts='--all --diff-merges=first-parent HEAD' \\\n"
        '            --report-format=sarif --report-path="$RUNNER_TEMP/results.sarif" .'
    )

    def test_history_is_scanned_on_every_pr_and_blocks_merge(self) -> None:
        """BASE-SEC-002: lệnh kiểm chỉ soi cây hiện tại; phần lịch sử do job `gitleaks` quét."""
        text = (ROOT / SECRETS).read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^  pull_request:\n    branches: \[main\]$")
        assert_no_default_shell(self, text)
        assert_ruleset_blocks(self, "gitleaks")
        body = bare(ci_jobs(text)["gitleaks"])
        self.assertEqual(yaml_keys(body, 4), {"name", "runs-on", "timeout-minutes", "steps"})
        self.assertIn("          fetch-depth: 0\n", body)
        scan = next(step for step in ci_steps(body) if '/gitleaks" git ' in step)
        self.assertEqual(yaml_keys(f"        {scan}", 8), {"name", "run"})
        self.assertIn("          set -euo pipefail\n", scan)
        self.assertTrue(scan.endswith(f"          {self.SCAN}\n"), scan[-300:])
        self.assertNotRegex(scan, r"\b(?:exit|trap|return)\b|\|\| ")
        self.assertNotIn("GITLEAKS_", text)  # biến trỏ sang tệp cấu hình khác

    def test_nothing_is_exempted_wholesale(self) -> None:
        """Không có cấu hình riêng; mỗi miễn trừ ghim đúng commit, tệp, luật và dòng."""
        own_config = [rel for rel in tracked(ROOT) if Path(rel).name in (".gitleaks.toml", "gitleaks.toml")]
        self.assertEqual(own_config, [])
        lines = (ROOT / ".gitleaksignore").read_text(encoding="utf-8").splitlines()
        exact = re.compile(r"#.*|[0-9a-f]{40}:[^:\s]+:[\w-]+:\d+")
        self.assertEqual([line for line in lines if not exact.fullmatch(line)], [])
        allow = "gitleaks:" + "allow"
        self.assertEqual([rel for rel, text in sources(".py", ".sh").items() if allow in text], [])


class ExternalLinksTest(unittest.TestCase):
    def test_external_links_are_checked_every_week(self) -> None:
        """BASE-DOC-006."""
        text = (ROOT / LINKS).read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^  schedule:\n    - cron: \"\S+ \S+ \* \* \S+\"$")
        assert_no_default_shell(self, text)
        body = bare(ci_jobs(text)["external-links"])
        self.assertEqual(yaml_keys(body, 4), {"name", "runs-on", "timeout-minutes", "steps"})
        steps = [step for step in ci_steps(body) if "check-links.py" in step]
        self.assertEqual(len(steps), 1)
        self.assertEqual(yaml_keys(f"        {steps[0]}", 8) - STEP_KEYS, set())
        self.assertRegex(
            run_line(steps[0]), r"\Apython3 scripts/check-links\.py --external(?: --(?:retries|timeout) [1-9]\d*)*\Z"
        )


class ReadmeFlagsTest(unittest.TestCase):
    def test_flags_in_the_readme_exist(self) -> None:
        """BASE-DOC-007: mọi cờ mà README ghi sau một lệnh `xt.py` có thật ở lệnh đó hay lệnh con của nó."""
        import argparse

        def known(parser: argparse.ArgumentParser) -> set[str]:
            groups = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
            return set(parser._option_string_actions).union(*(known(c) for g in groups for c in g.choices.values()))

        top = xt.build_parser()
        choices = next(a.choices for a in top._actions if isinstance(a, argparse._SubParsersAction))
        spans = re.findall(r"`[^`\n]*xt\.py ([a-z][\w-]*)([^`\n]*)`", (ROOT / "README.md").read_text(encoding="utf-8"))
        flags = [
            (name, f) for name, rest in spans for f in re.findall(r"(?<![\w-])--[a-z][\w-]*", rest.split(" -- ")[0])
        ]
        self.assertGreater(len(flags), 100)
        bad = [f"{n} {f}" for n, f in flags if f not in known(choices[n]) | set(top._option_string_actions)]
        self.assertEqual(bad, [])


class NoPromptTest(unittest.TestCase):
    def test_no_tool_asks_on_the_terminal(self) -> None:
        """PRF-CLI-006: không lệnh Python nào hỏi người dùng, nên không cần cờ `--yes`."""
        found = [
            f"{rel}:{call.lineno}"
            for rel, text in sources(".py").items()
            if re.search(r"\b(?:input|getpass)\(", text)
            for call in calls(ast.parse(text))
            if called(call) in ("input", "getpass")
        ]
        self.assertEqual(found, [])


class JsonOutputTest(unittest.TestCase):
    def test_errors_never_mix_into_json(self) -> None:
        """PRF-CLI-003: lệnh `--json` lỗi thì lời báo nằm ở stderr; stdout trống, hoặc là đúng một JSON chẩn đoán."""
        for argv in (["blueprint-status", "khong-co.md", "--json"], ["pr", "next", "--pr", "0", "--json"]):
            out, err = io.StringIO(), io.StringIO()
            with self.subTest(argv=argv), redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(xt.main(argv), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertTrue(err.getvalue().strip())
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(xt.main(["static-check", "khong-co", "--json"]), 2)
        self.assertIs(json.loads(out.getvalue())["diagnostics"]["ok"], False)
        self.assertTrue(err.getvalue().strip())


if __name__ == "__main__":
    unittest.main()
