"""Phân tầng cổng tất định (T-5423, DE-I11): bộ phân loại tệp đổi → kiểm critical thêm ở PR, bộ chạy không tính kết quả
chưa xong là xanh, chi phí từng tầng theo §5 của tài liệu nguồn, và bảng `docs/ops/DETERMINISTIC-GATES.md` khớp đăng ký."""

from __future__ import annotations

import contextlib
import io
import json
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_eng import gate_tiers as gt

SHA = "a" * 40
MAPPED = ("scripts/xt_merge_actor.py", "tests/test_merge_actor.py")
GATES_DOC = ROOT / "docs" / "ops" / "DETERMINISTIC-GATES.md"


def ids(sel: gt.Selection) -> list[str]:
    return [c.id for c in sel.checks]


def done(code: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, "", "")


class Clock:
    """Đồng hồ giả: mỗi lần đọc tăng `step` giây."""

    def __init__(self, step: float = 1.0) -> None:
        self.now = 0.0
        self.step = step

    def __call__(self) -> float:
        self.now += self.step
        return self.now


class NormalizeTest(unittest.TestCase):
    def test_relative_posix_paths_pass_and_dot_prefix_is_dropped(self) -> None:
        self.assertEqual(gt.normalize("scripts/xt.py"), "scripts/xt.py")
        self.assertEqual(gt.normalize("./docs/a.md"), "docs/a.md")
        self.assertEqual(gt.normalize("  tài-liệu/ghi chú.md \n"), "tài-liệu/ghi chú.md")

    def test_paths_that_cannot_be_trusted_are_rejected(self) -> None:
        for bad in ("", "   ", "/etc/passwd", "../x.py", "a/../../b", "a\\b.py", "a\x00b"):
            with self.subTest(bad=bad):
                self.assertIsNone(gt.normalize(bad))


class CategoryTest(unittest.TestCase):
    def test_policy_paths_are_the_ones_that_select_or_run_checks(self) -> None:
        for path in (
            "xt.yaml",
            "scripts/dev-task.sh",
            ".github/workflows/ci.yml",
            ".github/rulesets/main.json",
            ".claude/settings.json",
            ".claude/hooks/guard.py",
            ".coveragerc",
            "requirements-dev.txt",
            "ruff.toml",
            ".python-version",
            "tests/shard-weights.json",
            "docs/ops/requirement-map.json",
            "scripts/xt_eng/gate_tiers.py",
            "tests/test_engineering_gate.py",
        ):
            with self.subTest(path=path):
                self.assertEqual(gt.category(path), "policy")

    def test_docs_code_and_unknown(self) -> None:
        cases = {
            "docs/adr/0001-x.md": "docs",
            "framework/00-method/README.md": "docs",
            "README.md": "docs",
            "research/a.json": "docs",
            "changelog.d/T-1.md": "docs",
            "VERSION": "docs",
            "scripts/xt.py": "code",
            "tests/test_xt_core.py": "code",
            "framework/templates/ci.yml": "code",
            ".claude/skills/x/SKILL.md": "docs",
            ".agents/skills/x.toml": "code",
            ".gitignore": "unknown",
            "Makefile": "unknown",
            "khác/tệp.py": "unknown",
        }
        for path, want in cases.items():
            with self.subTest(path=path):
                self.assertEqual(gt.category(path), want)


class SelectTest(unittest.TestCase):
    def test_policy_change_runs_every_check(self) -> None:
        for path in ("xt.yaml", ".github/workflows/ci.yml", "scripts/xt_eng/gate_tiers.py"):
            with self.subTest(path=path):
                sel = gt.select(["docs/a.md", path], "danh sách", MAPPED)
                self.assertTrue(sel.broad)
                self.assertEqual(ids(sel), [c.id for c in gt.CHECKS])
                self.assertIn(f"đổi cấu hình chọn kiểm: {path}", sel.reasons)

    def test_docs_change_adds_requirement_evidence_only_for_framework_ids(self) -> None:
        sel = gt.select(["docs/adr/0001-x.md", "README.md"], "danh sách", MAPPED)
        self.assertFalse(sel.broad)
        self.assertEqual(ids(sel), ["REQ-MAP"])  # sàn luôn chạy: không bao giờ rỗng
        self.assertEqual(sel.paths, (("docs/adr/0001-x.md", "docs"), ("README.md", "docs")))
        sel = gt.select(["framework/11-autonomous-loop/README.md"], "danh sách", MAPPED)
        self.assertEqual(ids(sel), ["REQ-MAP", "REQ-EVIDENCE"])
        self.assertIn("REQ-EVIDENCE ← framework/11-autonomous-loop/README.md", sel.reasons)

    def test_mapped_implementation_or_test_selects_evidence(self) -> None:
        for path in MAPPED:
            with self.subTest(path=path):
                self.assertEqual(ids(gt.select([path], "danh sách", MAPPED)), ["REQ-MAP", "REQ-EVIDENCE"])
        self.assertEqual(ids(gt.select(["scripts/xt_deploy.py"], "danh sách", MAPPED)), ["REQ-MAP"])

    def test_unclassifiable_files_fall_to_the_stricter_tier_not_to_empty(self) -> None:
        for paths in (["Makefile"], ["scripts/xt.py", ".gitignore"], ["/abs/x.py"], ["../ra-ngoài.py"], [" "]):
            with self.subTest(paths=paths):
                sel = gt.select(paths, "danh sách", MAPPED)
                self.assertTrue(sel.broad)
                self.assertEqual(ids(sel), [c.id for c in gt.CHECKS])
                self.assertTrue(any(r.startswith("không phân loại được: ") for r in sel.reasons), sel.reasons)

    def test_unknown_or_empty_change_set_is_broad(self) -> None:
        sel = gt.select(None, "không có base PR", MAPPED)
        self.assertEqual((sel.broad, sel.reasons, sel.paths), (True, ("không có base PR",), ()))
        sel = gt.select([], "danh sách", MAPPED)
        self.assertTrue(sel.broad)
        self.assertIn("tập tệp đổi rỗng → chạy mọi kiểm", sel.reasons)

    def test_unreadable_requirement_map_is_broad(self) -> None:
        sel = gt.select(["scripts/xt_deploy.py"], "danh sách", None)
        self.assertTrue(sel.broad)
        self.assertIn("không đọc được bản đồ requirement → chạy mọi kiểm", sel.reasons)

    def test_every_check_is_reachable_by_its_own_triggers(self) -> None:
        """Chọn thiếu: mỗi kiểm critical được chọn khi tệp kích hoạt của nó đổi (không kiểm nào chỉ chạy được khi rộng)."""
        for check in gt.CHECKS:
            with self.subTest(check=check.id):
                probe = [t.replace("*", "x.md") for t in check.triggers] + (list(MAPPED) if check.from_map else [])
                self.assertTrue(check.always or probe, check.id)
                self.assertIn(check.id, ids(gt.select(probe or ["docs/a.md"], "danh sách", MAPPED)))

    def test_selection_with_no_registered_check_is_empty_and_never_green(self) -> None:
        sel = gt.select(["docs/a.md"], "danh sách", MAPPED, checks=())
        self.assertEqual(sel.checks, ())
        self.assertFalse(gt.green(sel.checks, []))


class MapPathsTest(unittest.TestCase):
    def write(self, doc: Any) -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "docs" / "ops").mkdir(parents=True)
        text = doc if isinstance(doc, str) else json.dumps(doc)
        (tmp / gt.MAP).write_text(text, encoding="utf-8")
        return tmp

    def test_implementation_and_every_module_prefix_of_machine_cases(self) -> None:
        repo = self.write(
            {
                "requirements": [
                    {
                        "implementation": ["scripts/a.py"],
                        "checks": [
                            {"id": "tests.test_a.Lớp.ca", "type": "machine"},
                            {"id": "review:x", "type": "review", "path": "docs/ops/AUDIT-STATUS.md"},
                        ],
                    }
                ]
            }
        )
        self.assertEqual(gt.map_paths(repo), ("scripts/a.py", "tests/test_a.py", "tests/test_a/Lớp.py"))

    def test_broken_maps_give_none(self) -> None:
        for doc in (
            "{",
            [],
            {"requirements": {}},
            {"requirements": [1]},
            {"requirements": [{"implementation": "a.py", "checks": []}]},
            {"requirements": [{"implementation": [1], "checks": []}]},
            {"requirements": [{"implementation": [], "checks": [1]}]},
            {"requirements": [{"implementation": [], "checks": [{"id": 1, "type": "machine"}]}]},
        ):
            with self.subTest(doc=doc):
                self.assertIsNone(gt.map_paths(self.write(doc)))
        with tempfile.TemporaryDirectory() as empty:
            self.assertIsNone(gt.map_paths(Path(empty)))

    def test_real_map_is_readable_and_covers_its_tests(self) -> None:
        paths = gt.map_paths(ROOT)
        self.assertIsNotNone(paths)
        assert paths is not None
        self.assertIn("scripts/xt_merge_actor.py", paths)
        self.assertIn("tests/test_merge_actor.py", paths)


class ChangedPathsTest(unittest.TestCase):
    def event(self, doc: Any) -> dict[str, str]:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(Path(tmp.name).unlink)
        tmp.write(doc if isinstance(doc, str) else json.dumps(doc))
        tmp.close()
        return {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": tmp.name}

    def test_pr_base_reads_only_a_full_sha_of_a_pull_request_event(self) -> None:
        self.assertEqual(gt.pr_base(self.event({"pull_request": {"base": {"sha": SHA}}})), SHA)
        for env in (
            {},
            {"GITHUB_EVENT_NAME": "push", "GITHUB_EVENT_PATH": "/x"},
            {"GITHUB_EVENT_NAME": "pull_request"},
            {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": "/không/có.json"},
            self.event("{"),
            self.event([]),
            self.event({"pull_request": []}),
            self.event({"pull_request": {"base": "x"}}),
            self.event({"pull_request": {"base": {"sha": "abc1234"}}}),
            self.event({"pull_request": {"base": {"sha": 7}}}),
        ):
            with self.subTest(env=env):
                self.assertIsNone(gt.pr_base(env))

    def git(self, out: str = "", code: int = 0, exc: BaseException | None = None) -> mock.Mock:
        if exc is not None:
            return mock.Mock(side_effect=exc)
        return mock.Mock(return_value=subprocess.CompletedProcess([], code, out, ""))

    def test_diff_against_pr_base(self) -> None:
        env = self.event({"pull_request": {"base": {"sha": SHA}}})
        git = self.git("scripts/xt.py\0docs/ghi chú.md\0")
        paths, why = gt.changed_paths(ROOT, env, git)
        self.assertEqual(paths, ["scripts/xt.py", "docs/ghi chú.md"])
        self.assertIn(SHA[:12], why)
        argv = git.call_args.args[0]
        self.assertEqual(argv[-1], f"{SHA}...HEAD")
        self.assertIn("--no-renames", argv)
        self.assertIn("-z", argv)

    def test_no_base_or_git_failure_means_unknown(self) -> None:
        paths, why = gt.changed_paths(ROOT, {}, self.git())
        self.assertIsNone(paths)
        self.assertIn("không có base PR", why)
        env = self.event({"pull_request": {"base": {"sha": SHA}}})
        for git in (
            self.git(code=128),
            self.git(exc=OSError("không có git")),
            self.git(exc=subprocess.TimeoutExpired("git", 60)),
        ):
            with self.subTest(git=git):
                paths, why = gt.changed_paths(ROOT, env, git)
                self.assertIsNone(paths)
                self.assertIn("không lấy được tệp đổi", why)

    def test_real_git_diff_in_a_temporary_repository(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="xt-gate-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        run = ["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        (tmp / "a.md").write_text("1\n", encoding="utf-8")
        subprocess.run([*run, "add", "-A"], check=True)
        subprocess.run([*run, "commit", "-qm", "a"], check=True)
        base = subprocess.run([*run, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        (tmp / "tệp mới.py").write_text("x = 1\n", encoding="utf-8")
        subprocess.run([*run, "add", "-A"], check=True)
        subprocess.run([*run, "commit", "-qm", "b"], check=True)
        env = self.event({"pull_request": {"base": {"sha": base}}})
        paths, _ = gt.changed_paths(tmp, env)
        self.assertEqual(paths, ["tệp mới.py"])


class RunTest(unittest.TestCase):
    CHECK = gt.Check("C1", "một", (("{py}", "-c", "pass"), ("{py}", "{tmp}/x")), cost_s=1.0, timeout_s=10)
    OTHER = gt.Check("C2", "hai", (("{py}", "-c", "pass"),), cost_s=1.0, timeout_s=10)

    def run_with(self, runner: Any, checks: Sequence[gt.Check] = (CHECK,), clock: Any = None) -> list[gt.Result]:
        with contextlib.redirect_stdout(io.StringIO()):
            return gt.run_checks(tuple(checks), ROOT, runner=runner, clock=clock or Clock())

    def test_all_steps_pass_with_placeholders_substituted(self) -> None:
        runner = mock.Mock(return_value=done())
        results = self.run_with(runner)
        self.assertEqual([(r.id, r.status) for r in results], [("C1", "passed")])
        first, second = (c.args[0] for c in runner.call_args_list)
        self.assertEqual(first, [sys.executable, "-c", "pass"])
        self.assertTrue(second[1].endswith("/x") and "xt-gate-" in second[1], second)
        self.assertEqual(runner.call_args.kwargs["cwd"], ROOT)
        self.assertTrue(gt.green((self.CHECK,), results))

    def test_failed_step_stops_the_check_but_not_the_others(self) -> None:
        runner = mock.Mock(side_effect=[done(3), done()])
        results = self.run_with(runner, (self.CHECK, self.OTHER))
        self.assertEqual([(r.id, r.status, r.detail) for r in results][0], ("C1", "failed", "bước 1: exit 3"))
        self.assertEqual(results[1].status, "passed")
        self.assertEqual(runner.call_count, 2)
        self.assertFalse(gt.green((self.CHECK, self.OTHER), results))

    def test_timeout_and_unstartable_step_are_not_green(self) -> None:
        for effect, status, detail in (
            (subprocess.TimeoutExpired("x", 1), "timeout", "bước 1: quá 10 s"),
            (OSError("không chạy được"), "failed", "bước 1: không chạy được (OSError)"),
        ):
            with self.subTest(status=status):
                results = self.run_with(mock.Mock(side_effect=effect))
                self.assertEqual([(r.status, r.detail) for r in results], [(status, detail)])
                self.assertFalse(gt.green((self.CHECK,), results))

    def test_budget_spent_before_a_later_step_is_a_timeout(self) -> None:
        runner = mock.Mock(return_value=done())
        results = self.run_with(runner, clock=Clock(step=6.0))
        self.assertEqual([(r.status, r.detail) for r in results], [("timeout", "bước 2: quá 10 s")])
        self.assertEqual(runner.call_count, 1)
        self.assertLessEqual(runner.call_args.kwargs["timeout"], 10)

    def test_interrupted_run_marks_the_rest_not_run(self) -> None:
        runner = mock.Mock(side_effect=KeyboardInterrupt)
        results = self.run_with(runner, (self.CHECK, self.OTHER))
        self.assertEqual([(r.id, r.status) for r in results], [("C1", "not_run"), ("C2", "not_run")])
        self.assertFalse(gt.green((self.CHECK, self.OTHER), results))

    def test_missing_or_extra_results_are_not_green(self) -> None:
        ok = gt.Result("C1", "passed", 1.0)
        self.assertFalse(gt.green((self.CHECK, self.OTHER), [ok]))  # chọn hai, xong một
        self.assertFalse(gt.green((), []))  # shard rỗng
        self.assertTrue(gt.green((self.CHECK,), [ok]))


class CostTest(unittest.TestCase):
    """§5: chi phí đo được theo tầng, không thành ngưỡng giây cứng lúc chạy (BASE-GATE-005) — chỉ đối chiếu số đã đo."""

    def test_critical_tier_fits_its_budget_and_the_ci_job(self) -> None:
        self.assertLessEqual(sum(c.cost_s for c in gt.CHECKS), gt.TIER_BUDGET_S["critical"])
        self.assertLessEqual(sum(c.timeout_s for c in gt.CHECKS), gt.JOB_LIMIT_S)
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        job = ci.split("\n  critical:\n", 1)[1].split("\n  quality:\n", 1)[0]
        found = re.search(r"(?m)^    timeout-minutes: (\d+)$", job)
        self.assertIsNotNone(found)
        assert found is not None
        self.assertGreaterEqual(int(found.group(1)) * 60, gt.JOB_LIMIT_S + 60)

    def test_each_check_has_measured_cost_and_room_before_timeout(self) -> None:
        self.assertEqual(len({c.id for c in gt.CHECKS}), len(gt.CHECKS))
        for check in gt.CHECKS:
            with self.subTest(check=check.id):
                self.assertGreater(check.cost_s, 0)
                self.assertGreaterEqual(check.timeout_s, 2 * check.cost_s)
                self.assertTrue(check.steps and all(step for step in check.steps))
        self.assertTrue(any(c.always for c in gt.CHECKS))  # sàn: lựa chọn không bao giờ rỗng

    def test_fast_tier_stays_light(self) -> None:
        """Cổng commit (gate-fast) không gọi tầng critical hay kiểm nặng; tầng critical chỉ ở `gate` và CI."""
        src = (ROOT / "scripts" / "dev-task.sh").read_text(encoding="utf-8")
        fast = src.split("\n  gate-fast)\n", 1)[1].split("\n  test-shard)\n", 1)[0]
        self.assertIn('for t in format_check lint typecheck "$FT"; do', fast)
        self.assertNotIn("critical", fast)
        yaml = (ROOT / "xt.yaml").read_text(encoding="utf-8")
        for key in ("lint", "typecheck", "test_fast"):
            line = re.search(rf"(?m)^{key}: (.*)$", yaml).group(1)
            for heavy in ("gate_tiers", "requirement_map", "autonomy-bench", "feedback enforce", "mutate-guard"):
                with self.subTest(key=key, heavy=heavy):
                    self.assertNotIn(heavy, line)
        self.assertRegex(yaml, r"(?m)^critical: python3 scripts/xt_eng/gate_tiers\.py run$")


class CliTest(unittest.TestCase):
    def changed(self, text: str) -> str:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
        self.addCleanup(Path(tmp.name).unlink)
        tmp.write(text)
        tmp.close()
        return tmp.name

    def call(self, *argv: str, env: dict[str, str] | None = None) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gt.main(list(argv), env=env or {})
        return code, out.getvalue()

    def test_select_text_and_json(self) -> None:
        name = self.changed("docs/a.md\n\nscripts/xt_merge_actor.py\n")
        code, text = self.call("select", "--repo", str(ROOT), "--changed", name)
        self.assertEqual(code, 0)
        self.assertIn("REQ-EVIDENCE ← scripts/xt_merge_actor.py", text)
        self.assertIn("tầng critical: 2 kiểm (theo tệp đổi)", text)
        code, text = self.call("select", "--repo", str(ROOT), "--changed", name, "--json")
        doc = json.loads(text)
        self.assertEqual(doc["checks"], ["REQ-MAP", "REQ-EVIDENCE"])
        self.assertEqual(doc["broad"], False)
        self.assertEqual(doc["paths"], {"docs/a.md": "docs", "scripts/xt_merge_actor.py": "code"})
        code, text = self.call("select", "--repo", str(ROOT))
        self.assertIn("(rộng)", text)

    def test_unreadable_changed_list_exits_two(self) -> None:
        code, text = self.call("select", "--changed", "/không/có/tệp.txt")
        self.assertEqual(code, 2)
        self.assertIn("không đọc được danh sách tệp đổi", text)

    def test_run_green_red_and_summary(self) -> None:
        name = self.changed("docs/a.md\n")
        with mock.patch.object(gt.subprocess, "run", return_value=done()) as run:
            code, text = self.call("run", "--repo", str(ROOT), "--changed", name)
        self.assertEqual((code, run.call_count), (0, 1))
        self.assertIn("REQ-MAP passed", text)
        self.assertIn("critical XANH: 1/1 kiểm", text)
        with mock.patch.object(gt.subprocess, "run", return_value=done(1)):
            code, text = self.call("run", "--repo", str(ROOT), "--changed", name)
        self.assertEqual(code, 1)
        self.assertIn("critical ĐỎ", text)
        self.assertIn("bước 1: exit 1", text)

    def test_run_with_empty_registry_is_red(self) -> None:
        name = self.changed("docs/a.md\n")
        with mock.patch.object(gt, "CHECKS", ()):
            code, text = self.call("run", "--repo", str(ROOT), "--changed", name)
        self.assertEqual(code, 1)
        self.assertIn("critical ĐỎ: 0/0 kiểm", text)

    def test_default_env_and_script_entry(self) -> None:
        name = self.changed("docs/a.md\n")
        argv = ["gate_tiers.py", "select", "--changed", name, "--json"]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as stop:
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "gate_tiers.py"), run_name="__main__")
        self.assertEqual(stop.exception.code, 0)
        self.assertEqual(json.loads(out.getvalue())["checks"], ["REQ-MAP"])
        with mock.patch.dict(gt.os.environ, {"GITHUB_EVENT_NAME": "push"}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gt.main(["select"]), 0)


class GatesDocTest(unittest.TestCase):
    """Bảng `docs/ops/DETERMINISTIC-GATES.md`: mỗi kiểm critical đăng ký có hàng `nối`, mỗi pilot T-5403…T-5422 có hàng."""

    def rows(self) -> list[list[str]]:
        text = GATES_DOC.read_text(encoding="utf-8").split("\n## 3. ", 1)[1].split("\n## ", 1)[0]
        return [
            [cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in text.splitlines()
            if line.startswith("| ") and not line.startswith("| Kiểm |")
        ]

    def test_every_registered_check_has_a_wired_critical_row(self) -> None:
        rows = self.rows()
        for check in gt.CHECKS:
            with self.subTest(check=check.id):
                row = next(r for r in rows if f"`{check.id}`" in r[0])
                self.assertEqual(row[1], "critical")
                self.assertTrue(row[5].startswith("nối"), row)

    def test_every_pilot_has_a_row_with_tier_evidence_cost_and_reason(self) -> None:
        rows = self.rows()
        self.assertTrue(all(len(r) == 6 and all(r) for r in rows), [r for r in rows if len(r) != 6 or not all(r)])
        text = " ".join(r[2] for r in rows)
        for n in range(5403, 5423):
            with self.subTest(task=n):
                self.assertIn(f"T-{n}", text)
        tiers = {r[1] for r in rows}
        self.assertLessEqual(tiers, {"fast", "PR", "critical", "scheduled", "release", "chưa nối"})
        pending = [r for r in rows if r[1] == "chưa nối"]
        self.assertTrue(pending and all(not r[5].startswith("nối") for r in pending))


if __name__ == "__main__":
    unittest.main()
