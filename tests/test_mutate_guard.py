"""`xt.py mutate-guard` (T-3655, AUD-TEST-051): đột biến chính sách guard bằng stdlib, mỗi mutant một tiến trình con.

Guard giả nhỏ trong thư mục tạm: bộ test mạnh giết mọi mutant (exit 0), bộ test yếu để mutant sống (exit 1), bộ test đỏ
từ đầu hay không có chỗ đột biến → exit 2; test treo khi chính sách đổi → hết giờ = bị giết."""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_mutate as mu

FAKE_GUARD = '''
def decide(x):
    """Quyết định giả: rỗng → deny; "ok" → cho qua; còn lại → ask."""
    if not x:
        return "deny"
    n = -1
    if 0 < n < 2:
        return "khác"
    return "" if x == "ok" and x is not None else "ask"


def policy(x):
    return decide(x) in ("deny",) or False


def other():
    return "deny"
'''

STRONG = """
import unittest
import fakeguard as g


class T(unittest.TestCase):
    def test_all(self):
        self.assertEqual(g.decide(None), "deny")
        self.assertEqual(g.decide("ok"), "")
        self.assertEqual(g.decide("z"), "ask")
        self.assertIs(g.policy(None), True)
        self.assertIs(g.policy("z"), False)
"""

WEAK = """
import unittest
import fakeguard as g


class T(unittest.TestCase):
    def test_deny(self):
        self.assertEqual(g.decide(None), "deny")
"""

RED = """
import unittest


class T(unittest.TestCase):
    def test_red(self):
        self.fail("đỏ sẵn")
"""

HANG = """
import time
import unittest
import fakeguard as g


class T(unittest.TestCase):
    def test_hang_when_changed(self):
        if g.decide("ok") != "":
            time.sleep(30)
        self.assertEqual(g.decide(None), "deny")
        self.assertEqual(g.decide("z"), "ask")
        self.assertIs(g.policy(None), True)
        self.assertIs(g.policy("z"), False)
"""


class MutateGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.guard = self.tmp / "fakeguard.py"
        self.guard.write_text(FAKE_GUARD, encoding="utf-8")
        for name, body in (("t_strong", STRONG), ("t_weak", WEAK), ("t_red", RED), ("t_hang", HANG)):
            (self.tmp / f"{name}.py").write_text(textwrap.dedent(body), encoding="utf-8")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.tmp)}
        cmd = [sys.executable, str(ROOT / "scripts" / "xt.py"), "mutate-guard", "--guard", str(self.guard), *args]
        return subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=300)

    def test_sites_only_inside_target_functions(self):
        m = mu.GuardMutator(["decide", "policy"])
        m.visit(ast.parse(FAKE_GUARD))
        # decide: `not`, 'deny', Eq, IsNot, And, '', 'ask'; policy: 'deny', In, Or — `0 < n < 2` (hai phép so), `-1`,
        # chữ không phải quyết định ('khác', 'ok', docstring) và mọi thứ trong other() không đột biến
        self.assertEqual(len(m.sites), 10, m.sites)
        self.assertIn("bỏ `not`", m.sites[0])
        self.assertIn("And → Or", m.sites[4])
        r = self.run_cli("--functions", "decide,policy", "--tests", "t_strong", "--list")
        self.assertEqual((r.returncode, len(r.stdout.splitlines())), (0, 10), r.stderr)

    def test_strong_tests_kill_every_mutant(self):
        r = self.run_cli("--functions", "decide,policy", "--tests", "t_strong", "--jobs", "2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("10 mutant · giết 10 · sống 0", r.stdout)

    def test_weak_tests_leave_survivors(self):
        r = self.run_cli("--functions", "decide,policy", "--tests", "t_weak", "--json")
        self.assertEqual(r.returncode, 1, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["mutants"], 10)
        self.assertTrue(data["survived"])
        self.assertEqual(len(data["outcomes"]), 10)
        r = self.run_cli("--functions", "decide,policy", "--tests", "t_weak")
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stdout, r"✗ sống — dòng \d+: ")

    def test_red_baseline_or_no_sites_is_error(self):
        r = self.run_cli("--functions", "decide", "--tests", "t_red")
        self.assertEqual(r.returncode, 2)
        self.assertIn("đỏ hoặc treo khi CHƯA đột biến", r.stderr)
        r = self.run_cli("--functions", "khong_co", "--tests", "t_strong")
        self.assertEqual(r.returncode, 2)
        self.assertIn("không có chỗ đột biến", r.stderr)

    def test_hanging_mutant_counts_as_killed(self):
        r = self.run_cli("--functions", "decide,policy", "--tests", "t_hang", "--timeout", "8", "--json")
        data = json.loads(r.stdout)
        self.assertIn("timeout", data["outcomes"])
        self.assertEqual((r.returncode, data["survived"]), (0, []), r.stderr)

    def test_weekly_workflow_runs_mutate_guard(self):
        body = (ROOT / ".github" / "workflows" / "mutation.yml").read_text(encoding="utf-8")
        self.assertRegex(body, r"schedule:\n\s+- cron: \"[\d*]+ [\d*]+ \* \* [0-6]\"")
        self.assertIn("python3 scripts/xt.py mutate-guard", body)
        self.assertIn("persist-credentials: false", body)

    def test_default_targets_exist_in_real_guard(self):
        m = mu.GuardMutator(mu.MUTATE_FUNCS)
        m.visit(ast.parse((ROOT / ".claude" / "hooks" / "guard.py").read_text(encoding="utf-8")))
        self.assertGreater(len(m.sites), 20)


class ScopedMutationTest(unittest.TestCase):
    """T-5822: đột biến theo dòng đổi và lấy mẫu có hạt giống — chỉ báo cáo, có trần thời gian."""

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.guard = self.tmp / "fakeguard.py"
        self.guard.write_text(FAKE_GUARD, encoding="utf-8")
        for name, body in (("t_strong", STRONG), ("t_weak", WEAK), ("t_red", RED), ("t_hang", HANG)):
            (self.tmp / f"{name}.py").write_text(textwrap.dedent(body), encoding="utf-8")
        self.enterContext(
            mock.patch.dict(os.environ, {k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
        )
        self.core = types.SimpleNamespace(project_dir=lambda: self.tmp)
        self.git("init", "-qb", "main")
        self.git("add", "fakeguard.py")
        self.git("commit", "-qm", "gốc")
        self.git("checkout", "-qb", "việc")

    def git(self, *args: str) -> None:
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args]
        subprocess.run(cmd, cwd=self.tmp, check=True, capture_output=True)

    def edit(self, old: str, new: str) -> None:
        self.guard.write_text(self.guard.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")

    def cli(self, *args: str, tests: str = "t_strong") -> tuple[int, str]:
        parser = argparse.ArgumentParser()
        mu.add_parsers(parser.add_subparsers(), self.core)
        parsed = parser.parse_args(["mutate-guard", "--guard", str(self.guard), "--tests", tests, "--jobs", "2", *args])
        out = io.StringIO()
        critical = {"fakeguard.py": ("guard", (tests,))}
        with mock.patch.object(mu, "CRITICAL", critical), contextlib.redirect_stdout(out):
            with contextlib.redirect_stderr(out):
                code = parsed.fn(parsed)
        return code, out.getvalue()

    def report(self, *args: str, tests: str = "t_strong") -> dict:
        code, out = self.cli(*args, "--json", tests=tests)
        self.assertEqual(code, 0, out)
        return json.loads(out.splitlines()[-1])

    def test_only_mutants_on_changed_lines(self):
        self.edit('return decide(x) in ("deny",) or False', 'return decide(x) in ("deny", ) or False')
        data = self.report("--changed-since", "main")
        self.assertEqual((data["sites"], data["mutants"], data["unvisited"]), (11, 3, 0), data)
        self.assertEqual((data["killed"], data["survived"], data["timeout"], data["error"]), (3, [], [], []))

    def test_multiline_expression_and_pure_deletion_are_covered(self):
        self.edit(
            'return "" if x == "ok" and x is not None else "ask"',
            'return ("" if x == "ok"\n        and x is not None else "ask")',
        )
        self.git("commit", "-qam", "nhiều dòng")
        self.git("branch", "-qf", "main")
        self.edit("        and x is not None else", "        else")
        data = self.report("--changed-since", "main")
        self.assertGreater(data["mutants"], 0, data)
        self.git("commit", "-qam", "bớt")
        self.git("branch", "-qf", "main")
        self.edit('    """Quyết định giả: rỗng → deny; "ok" → cho qua; còn lại → ask."""\n', "")
        data = self.report("--changed-since", "main")
        self.assertEqual(data["mutants"], 1, data)  # chỗ sát hunk chỉ xoá

    def test_survivors_are_reported_and_only_strict_fails(self):
        self.edit('else "ask"', 'else  "ask"')
        code, out = self.cli("--changed-since", "main", tests="t_weak")
        self.assertEqual(code, 0, out)
        self.assertIn("✗ sống — fakeguard.py: dòng", out)
        code, out = self.cli("--changed-since", "main", "--strict", tests="t_weak")
        self.assertEqual(code, 1, out)

    def test_nothing_changed_or_untracked_critical_file(self):
        code, out = self.cli("--changed-since", "main")
        self.assertEqual(code, 0, out)
        self.assertIn("0 đột biến", out)
        self.guard.unlink()
        self.assertEqual(self.report("--changed-since", "main")["mutants"], 0)

    def test_bad_reference_and_red_baseline_are_errors(self):
        for ref in ("không-có", "--output=x"):
            code, out = self.cli(f"--changed-since={ref}")
            self.assertEqual(code, 2, out)
        self.assertFalse((self.tmp / "x").exists())
        self.edit('else "ask"', 'else  "ask"')
        code, out = self.cli("--changed-since", "main", tests="t_red")
        self.assertEqual(code, 2, out)
        self.assertIn("chưa đột biến", out)

    def test_sample_is_reproducible_from_the_printed_seed(self):
        first = self.report("--sample", "4", "--seed", "7")
        again = self.report("--sample", "4", "--seed", "7")
        self.assertEqual((first["seed"], first["mutants"], first["sites"]), (7, 4, 11))
        self.assertEqual(first["selected"], again["selected"])
        code, out = self.cli("--sample", "500", tests="t_weak")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"hạt giống \d+")
        self.assertIn("11 đột biến", out)

    def test_sample_covers_the_whole_file_including_module_level(self):
        self.edit("def other():", 'DEFAULT = "allow"\n\n\ndef other():')
        data = self.report("--sample", "100", "--seed", "1")
        self.assertEqual(data["mutants"], 12, data)

    def test_sample_must_be_positive_and_sites_must_exist(self):
        code, out = self.cli("--sample", "0")
        self.assertEqual(code, 2, out)
        self.guard.write_text("x = 1\n", encoding="utf-8")
        code, out = self.cli("--sample", "3")
        self.assertEqual(code, 2, out)

    def test_budget_reports_what_was_not_examined(self):
        data = self.report("--sample", "5", "--seed", "1", "--budget", "0")
        self.assertEqual((data["mutants"], data["unvisited"], data["killed"]), (5, 5, 0))
        code, out = self.cli("--sample", "5", "--budget", "0")
        self.assertIn("hết giờ (0 s): còn 5 đột biến chưa xét", out)

    def test_mutant_cut_off_by_the_budget_is_not_counted_as_killed(self):
        calls = []

        def fake(cmd, root, timeout):
            calls.append(timeout)
            return "survived" if len(calls) == 1 else "timeout"

        with mock.patch.object(mu, "_outcome", fake):
            data = self.report("--sample", "3", "--seed", "1", "--budget", "60", "--jobs", "1")
        self.assertEqual((data["unvisited"], data["timeout"]), (3, []), data)
        self.assertTrue(all(0 < t <= 60 for t in calls), calls)

    def test_mutated_main_guard_cannot_pass_as_survived(self):
        script = self.tmp / "tool.py"
        script.write_text('import sys\nif __name__ != "__main__":\n    sys.exit(0)\n', encoding="utf-8")
        self.assertEqual(mu.run_one(script, ["*"], -1, ["t_strong"], self.tmp), mu.RUNNER_ERROR)

    def test_workflow_runs_scoped_modes_report_only(self):
        body = (ROOT / ".github" / "workflows" / "mutation.yml").read_text(encoding="utf-8")
        self.assertIn('--changed-since "$BASE"', body)
        self.assertRegex(body, r"--sample \d+ --seed \"\$SEED\" --budget \d+")
        self.assertNotIn("--strict", body)
        self.assertIn("fetch-depth: 0", body)
        for path in mu.CRITICAL:
            self.assertIn(f"- {path}\n", body)

    def test_critical_targets_exist_with_their_tests(self):
        for path, (_, tests) in mu.CRITICAL.items():
            self.assertTrue((ROOT / path).is_file(), path)
            for name in tests:
                self.assertTrue((ROOT / f"{name.replace('.', '/')}.py").is_file(), name)


if __name__ == "__main__":
    unittest.main()
