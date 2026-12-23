"""Bản đồ yêu cầu → mã triển khai → ca kiểm → chứng cứ đúng subject (T-5421, SPEC-deterministic-engineering DE-I12).

Fixture bắt: ID yêu cầu trùng/treo/đã ngừng dùng, mã triển khai hay ca kiểm không tồn tại, ca bị bỏ qua, ca không chạy,
chứng cứ cũ (subject lệch), chứng cứ review dùng làm kiểm máy (và ngược lại). Test cuối đọc bản đồ thật của repo."""

from __future__ import annotations

import ast
import contextlib
import copy
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from test_blueprint_evidence import MUTATIONS, commands
from test_blueprint_must import other_parts

from xt_eng import requirement_map as rm

FRAMEWORK_DOC = """---
title: Mô-đun thử
kind: module
prefix: AB
applies_to: [all]
updated: 2026-12-13
---

# Mô-đun thử

- [ ] `AB-001` **MUST** Yêu cầu một.
- [ ] `AB-002` **SHOULD** Yêu cầu hai.
- [ ] `AB-003` **MAY** Ngừng dùng 2026-10-14 — gộp vào AB-001.
- [ ] `AB-004` **MAY** *(Ngừng dùng, ADR-0126, D-717)* Dạng đánh dấu có ngoặc, như `LOOP-ORCH-025`.
"""

IMPL = "def f() -> int:\n    return 1\n"

SUITE = """import functools
import sys
import unittest


class A(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(1, 1)

    def test_fail(self):
        self.assertEqual(1, 2)

    def test_error(self):
        raise RuntimeError("x")

    @unittest.skip("tạm")
    def test_skipped(self):
        pass

    @unittest.expectedFailure
    def test_xfail(self):
        self.fail("x")

    @unittest.expectedFailure
    def test_unexpected_success(self):
        pass

    def test_subtest(self):
        for i in (1, 2):
            with self.subTest(i=i):
                self.assertEqual(i, 1)

    def test_subtest_ok(self):
        for i in (1, 1):
            with self.subTest(i=i):
                self.assertEqual(i, 1)

    def helper(self):
        pass


class Decorated(unittest.TestCase):
    @unittest.skipIf(sys.platform == "không-có-nền-tảng-này", "theo môi trường")
    def test_env_conditional(self):
        pass

    @unittest.skipUnless(True, "x")
    def test_skip_unless_true(self):
        pass

    @unittest.skipIf(False, "x")
    def test_skip_if_false(self):
        pass

    @unittest.skipUnless(False, "x")
    def test_skip_unless_false(self):
        pass

    @unittest.skipIf(True, "x")
    def test_skip_if_true(self):
        pass

    @staticmethod
    def test_bare_decorator():
        pass

    @functools.cache
    def test_call_without_args(self):
        pass

    @functools.lru_cache(maxsize=None)
    def test_call_with_keyword_only(self):
        pass


class Teardown(unittest.TestCase):
    def tearDown(self):
        raise RuntimeError("dọn dẹp hỏng")

    def test_fails_then_teardown_errors(self):
        self.fail("x")

    def test_passes_then_teardown_errors(self):
        pass


@unittest.skipIf(True, "cả lớp")
class Skipped(unittest.TestCase):
    def test_in_skipped_class(self):
        pass
"""

GOOD_MAP: dict[str, Any] = {
    "version": 1,
    "requirements": [
        {
            "id": "AB-001",
            "evidence_kind": "máy",
            "implementation": ["scripts/impl.py"],
            "checks": [{"id": "suite.test_a.A.test_ok", "type": "machine"}],
        },
        {
            "id": "AB-002",
            "evidence_kind": "máy+thủ công",
            "implementation": ["scripts/impl.py"],
            "checks": [
                {"id": "suite.test_a.A.test_subtest_ok", "type": "machine"},
                {"id": "review:signoff", "type": "review", "path": "docs/signoff.md"},
            ],
        },
    ],
}


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_repo(root: Path) -> None:
    write(root, "framework/m/mod.md", FRAMEWORK_DOC)
    write(root, "scripts/impl.py", IMPL)
    write(root, "suite/test_a.py", SUITE)
    write(root, "docs/signoff.md", "ký\n")


def mutated(**changes: Any) -> dict[str, Any]:
    doc = copy.deepcopy(GOOD_MAP)
    doc.update(changes)
    return doc


def requirement(**changes: Any) -> dict[str, Any]:
    base = copy.deepcopy(GOOD_MAP["requirements"][0])
    base.update(changes)
    return base


def codes(problems: list[rm.Problem]) -> list[str]:
    return [p.code for p in problems]


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        make_repo(self.root)
        self.addCleanup(self.drop_suite_modules)

    @staticmethod
    def drop_suite_modules() -> None:
        for name in [m for m in sys.modules if m == "suite" or m.startswith("suite.")]:
            del sys.modules[name]

    def reqs(self, doc: dict[str, Any] | None = None) -> tuple[rm.Requirement, ...]:
        return rm.parse_map(GOOD_MAP if doc is None else doc)

    def structure(self, doc: dict[str, Any] | None = None) -> list[rm.Problem]:
        return rm.structure_problems(self.root, self.reqs(doc), rm.defined_ids(self.root / "framework"))

    def evidence(self, req: rm.Requirement, check: str, **fields: str) -> dict[str, str]:
        base = {
            "requirement": req.id,
            "check": check,
            "status": "passed",
            "source": "machine",
            "subject": rm.subject_of(self.root, req),
        }
        base.update(fields)
        return base

    def good_evidence(self) -> dict[str, Any]:
        records = []
        for req in self.reqs():
            for check in req.checks:
                source = "review" if check.type == "review" else "machine"
                records.append(self.evidence(req, check.id, source=source))
        return {"version": 1, "records": records}

    def problems(self, doc: dict[str, Any], machine_only: bool = False) -> list[rm.Problem]:
        return rm.evidence_problems(self.root, self.reqs(), doc, machine_only)


class ParseTest(Base):
    def test_good_map_parses(self) -> None:
        reqs = self.reqs()
        self.assertEqual([r.id for r in reqs], ["AB-001", "AB-002"])
        self.assertEqual(reqs[1].checks[1], rm.Check("review:signoff", "review", "docs/signoff.md"))
        self.assertEqual(reqs[0].checks[0], rm.Check("suite.test_a.A.test_ok", "machine", ""))

    def test_malformed_maps_are_rejected(self) -> None:
        bad: dict[str, Any] = {
            "not an object": [],
            "wrong version": mutated(version=2),
            "missing requirements": {"version": 1},
            "requirements not a list": mutated(requirements={}),
            "requirement not an object": mutated(requirements=["AB-001"]),
            "missing key": mutated(requirements=[{"id": "AB-001"}]),
            "unknown key": mutated(requirements=[requirement(extra=1)]),
            "id not str": mutated(requirements=[requirement(id=1)]),
            "kind unknown": mutated(requirements=[requirement(evidence_kind="auto")]),
            "implementation not list": mutated(requirements=[requirement(implementation="a.py")]),
            "implementation traversal": mutated(requirements=[requirement(implementation=["../x.py"])]),
            "implementation absolute": mutated(requirements=[requirement(implementation=["/etc/passwd"])]),
            "review path traversal": mutated(
                requirements=[requirement(checks=[{"id": "r", "type": "review", "path": "a/../../b"}])]
            ),
            "implementation item not str": mutated(requirements=[requirement(implementation=[1])]),
            "checks not list": mutated(requirements=[requirement(checks={})]),
            "check not object": mutated(requirements=[requirement(checks=["x"])]),
            "check type unknown": mutated(requirements=[requirement(checks=[{"id": "a.b", "type": "x"}])]),
            "check id empty": mutated(requirements=[requirement(checks=[{"id": " ", "type": "machine"}])]),
            "machine with path": mutated(
                requirements=[requirement(checks=[{"id": "a.b", "type": "machine", "path": "p"}])]
            ),
            "review without path": mutated(requirements=[requirement(checks=[{"id": "r", "type": "review"}])]),
            "check unknown key": mutated(requirements=[requirement(checks=[{"id": "a.b", "type": "machine", "x": 1}])]),
        }
        for label, doc in bad.items():
            with self.subTest(label), self.assertRaises(rm.MapError):
                rm.parse_map(doc)


class StructureTest(Base):
    def test_good_fixture_is_clean(self) -> None:
        self.assertEqual(self.structure(), [])

    def test_duplicate_requirement_id(self) -> None:
        doc = mutated(requirements=[requirement(), requirement()])
        self.assertEqual(codes(self.structure(doc)), ["RM001"])

    def test_dangling_requirement_id(self) -> None:
        got = self.structure(mutated(requirements=[requirement(id="AB-999")]))
        self.assertEqual(codes(got), ["RM002"])
        self.assertEqual(got[0].requirement, "AB-999")

    def test_deprecated_requirement_id(self) -> None:
        self.assertEqual(codes(self.structure(mutated(requirements=[requirement(id="AB-003")]))), ["RM003"])

    def test_deprecated_requirement_id_with_parenthesised_marker(self) -> None:
        """AUD-HAR-1043: `*(Ngừng dùng, …)*` (dạng của LOOP-ORCH-025) cũng là ID đã ngừng dùng."""
        got = self.structure(mutated(requirements=[requirement(id="AB-004")]))
        self.assertEqual(codes(got), ["RM003"])
        self.assertEqual(got[0].requirement, "AB-004")

    def test_may_without_deprecation_marker_is_not_flagged(self) -> None:
        for text in ("Ngừng", "Không còn ngừng dùng", "*(Khuyến nghị)* Ngừng dùng", ""):
            with self.subTest(text):
                item = rm.xt.Item("AB-005", "MAY", None, text, "open", 1)
                self.assertEqual(rm._id_problems(rm.Requirement("AB-005", "machine", (), ()), {"AB-005": item}), [])

    def test_implementation_missing_or_dangling(self) -> None:
        self.assertEqual(codes(self.structure(mutated(requirements=[requirement(implementation=[])]))), ["RM004"])
        got = self.structure(mutated(requirements=[requirement(implementation=["scripts/gone.py", "scripts"])]))
        self.assertEqual(codes(got), ["RM005", "RM005"])
        self.assertIn("scripts/gone.py", got[0].message)

    def test_requirement_without_checks_or_with_duplicate_check(self) -> None:
        self.assertEqual(codes(self.structure(mutated(requirements=[requirement(checks=[])]))), ["RM006"])
        twice = [{"id": "suite.test_a.A.test_ok", "type": "machine"}] * 2
        self.assertEqual(codes(self.structure(mutated(requirements=[requirement(checks=twice)]))), ["RM007"])

    def test_unresolvable_cases(self) -> None:
        ids = (
            "suite.test_a.A.test_gone",  # thiếu phương thức
            "suite.test_a.Gone.test_ok",  # thiếu lớp
            "suite.test_gone.A.test_ok",  # thiếu tệp
            "suite.test_a.A.helper",  # không phải ca test
            "suite.test_a.test_ok",  # hàm trần: unittest không chạy được, ID phải có lớp
            "suite.test_a.A",  # chỉ tới lớp
            "suite.test_a.A.test_ok.extra",  # quá sâu
            "suite.test_a",  # chỉ tới tệp
            "test_a.A.test_ok",  # sai gốc
            "suite..test_ok",  # đoạn rỗng
            "suite.../test_ok",  # đoạn không phải định danh
            "suite.test_a.A.test_ok.deep.deeper",  # quá sâu
        )
        for check_id in ids:
            with self.subTest(check_id):
                checks = [{"id": check_id, "type": "machine"}]
                got = self.structure(mutated(requirements=[requirement(checks=checks)]))
                self.assertEqual(codes(got), ["RM008"], got)

    def test_unreadable_test_files(self) -> None:
        write(self.root, "suite/test_bad.py", "def (:\n")
        (self.root / "suite" / "test_bin.py").write_bytes(b"\xff\xfe")
        for name in ("test_bad", "test_bin"):
            with self.subTest(name):
                checks = [{"id": f"suite.{name}.A.test_ok", "type": "machine"}]
                got = self.structure(mutated(requirements=[requirement(checks=checks)]))
                self.assertEqual(codes(got), ["RM008"])
                self.assertIn("không đọc được", got[0].message)

    def test_statically_skipped_cases(self) -> None:
        for name in ("A.test_skipped", "A.test_xfail", "Skipped.test_in_skipped_class"):
            with self.subTest(name):
                checks = [{"id": f"suite.test_a.{name}", "type": "machine"}]
                got = self.structure(mutated(requirements=[requirement(checks=checks)]))
                self.assertEqual(codes(got), ["RM009"])

    def test_only_unconditional_skips_are_judged_statically(self) -> None:
        want = {
            "test_env_conditional": [],  # theo môi trường: chứng cứ chạy thật quyết định
            "test_skip_unless_true": [],
            "test_skip_if_false": [],
            "test_bare_decorator": [],
            "test_call_without_args": [],
            "test_call_with_keyword_only": [],
            "test_skip_unless_false": ["RM009"],
            "test_skip_if_true": ["RM009"],
        }
        for name, expected in want.items():
            with self.subTest(name):
                checks = [{"id": f"suite.test_a.Decorated.{name}", "type": "machine"}]
                got = self.structure(mutated(requirements=[requirement(checks=checks)]))
                self.assertEqual(codes(got), expected)

    def test_review_path_must_exist(self) -> None:
        checks = [{"id": "review:x", "type": "review", "path": "docs/gone.md"}]
        got = self.structure(mutated(requirements=[requirement(evidence_kind="thủ công", checks=checks)]))
        self.assertEqual(codes(got), ["RM010"])

    def test_review_evidence_is_not_a_machine_check(self) -> None:
        review = {"id": "review:x", "type": "review", "path": "docs/signoff.md"}
        for kind in ("máy", "máy+thủ công"):
            with self.subTest(kind):
                got = self.structure(mutated(requirements=[requirement(evidence_kind=kind, checks=[review])]))
                self.assertEqual(codes(got), ["RM011"])

    def test_machine_check_is_not_a_review(self) -> None:
        for kind in ("thủ công", "máy+thủ công"):
            with self.subTest(kind):
                got = self.structure(mutated(requirements=[requirement(evidence_kind=kind)]))
                self.assertEqual(codes(got), ["RM012"])

    def test_problem_text_names_requirement_and_check(self) -> None:
        got = self.structure(
            mutated(requirements=[requirement(checks=[{"id": "suite.test_a.A.nope", "type": "machine"}])])
        )
        self.assertTrue(got[0].text.startswith("RM008 AB-001 suite.test_a.A.nope: "))
        self.assertEqual(rm.Problem("RM001", "AB-001", "", "lặp").text, "RM001 AB-001: lặp")


class DefinedIdsTest(Base):
    def test_reads_levels_and_deprecation_from_framework(self) -> None:
        defined = rm.defined_ids(self.root / "framework")
        self.assertEqual(sorted(defined), ["AB-001", "AB-002", "AB-003", "AB-004"])
        self.assertEqual(defined["AB-003"].level, "MAY")

    def test_framework_load_errors_raise(self) -> None:
        write(self.root, "framework/m/bad.md", "không có frontmatter\n")
        with self.assertRaises(rm.MapError):
            rm.defined_ids(self.root / "framework")


class SubjectTest(Base):
    def digest(self) -> str:
        return rm.subject_of(self.root, self.reqs()[0])

    def test_changes_with_implementation_and_test_file_but_not_review_doc(self) -> None:
        first = self.digest()
        self.assertRegex(first, r"[0-9a-f]{64}")
        self.assertEqual(self.digest(), first)
        write(self.root, "docs/signoff.md", "ký lại\n")
        self.assertEqual(self.digest(), first)
        write(self.root, "scripts/impl.py", IMPL + "# đổi\n")
        second = self.digest()
        self.assertNotEqual(second, first)
        write(self.root, "suite/test_a.py", SUITE + "\n# đổi\n")
        self.assertNotEqual(self.digest(), second)

    def test_absent_file_differs_from_present_and_unresolved_cases_are_skipped(self) -> None:
        first = self.digest()
        (self.root / "scripts" / "impl.py").unlink()
        self.assertNotEqual(self.digest(), first)
        doc = mutated(requirements=[requirement(checks=[{"id": "suite.nope.A.b", "type": "machine"}])])
        self.assertRegex(rm.subject_of(self.root, self.reqs(doc)[0]), r"[0-9a-f]{64}")


class EvidenceTest(Base):
    def test_complete_fresh_evidence_is_clean(self) -> None:
        self.assertEqual(self.problems(self.good_evidence()), [])

    def test_case_that_never_ran_has_no_record(self) -> None:
        doc = self.good_evidence()
        doc["records"] = [r for r in doc["records"] if r["check"] != "suite.test_a.A.test_ok"]
        got = self.problems(doc)
        self.assertEqual(codes(got), ["RM021"])
        self.assertIn("không chạy", got[0].message)

    def test_non_passing_statuses_are_distinct(self) -> None:
        for status in ("failed", "skipped", "not_run", "timeout"):
            with self.subTest(status):
                doc = self.good_evidence()
                doc["records"][0]["status"] = status
                got = self.problems(doc)
                self.assertEqual(codes(got), ["RM022"])
                self.assertIn(status, got[0].message)

    def test_stale_evidence_after_implementation_change(self) -> None:
        doc = self.good_evidence()
        write(self.root, "scripts/impl.py", IMPL + "# đổi sau khi chạy\n")
        got = self.problems(doc)
        self.assertEqual(codes(got), ["RM023", "RM023", "RM023"])
        self.assertIn("cũ", got[0].message)

    def test_review_evidence_counted_as_machine_check(self) -> None:
        doc = self.good_evidence()
        doc["records"][0]["source"] = "review"
        got = self.problems(doc)
        self.assertEqual(codes(got), ["RM024"])
        self.assertIn("review", got[0].message)

    def test_machine_evidence_counted_as_review(self) -> None:
        doc = self.good_evidence()
        doc["records"][-1]["source"] = "machine"
        self.assertEqual(codes(self.problems(doc)), ["RM024"])

    def test_orphan_and_duplicate_records(self) -> None:
        doc = self.good_evidence()
        doc["records"].append({**doc["records"][0], "check": "suite.test_a.A.other"})
        doc["records"].append({**doc["records"][0], "requirement": "AB-777"})
        doc["records"].append(dict(doc["records"][0]))
        self.assertEqual(sorted(codes(self.problems(doc))), ["RM025", "RM025", "RM026"])

    def test_machine_only_skips_review_checks(self) -> None:
        doc = self.good_evidence()
        doc["records"] = [r for r in doc["records"] if r["source"] == "machine"]
        self.assertEqual(codes(self.problems(doc)), ["RM021"])
        self.assertEqual(self.problems(doc, machine_only=True), [])

    def test_malformed_evidence_documents(self) -> None:
        good = self.good_evidence()["records"][0]
        bad: dict[str, Any] = {
            "not an object": [],
            "wrong version": {"version": 2, "records": []},
            "records not list": {"version": 1, "records": {}},
            "record not object": {"version": 1, "records": ["x"]},
            "missing field": {"version": 1, "records": [{"requirement": "AB-001"}]},
            "unknown field": {"version": 1, "records": [{**good, "extra": 1}]},
            "bad status": {"version": 1, "records": [{**good, "status": "ok"}]},
            "bad source": {"version": 1, "records": [{**good, "source": "ai"}]},
            "field not str": {"version": 1, "records": [{**good, "subject": 3}]},
        }
        for label, doc in bad.items():
            with self.subTest(label), self.assertRaises(rm.EvidenceError):
                self.problems(doc)


class RunCasesTest(Base):
    def run_ids(self, *names: str) -> dict[str, str]:
        return rm.run_cases(self.root, [f"suite.test_a.{n}" for n in names])

    def test_statuses(self) -> None:
        got = self.run_ids(
            "A.test_ok",
            "A.test_fail",
            "A.test_error",
            "A.test_skipped",
            "A.test_xfail",
            "A.test_unexpected_success",
            "A.test_subtest",
            "A.test_subtest_ok",
            "Skipped.test_in_skipped_class",
            "Teardown.test_fails_then_teardown_errors",
            "Teardown.test_passes_then_teardown_errors",
            "A.test_gone",
        )
        want = {
            "A.test_ok": "passed",
            "A.test_fail": "failed",
            "A.test_error": "failed",
            "A.test_skipped": "skipped",
            "A.test_xfail": "skipped",
            "A.test_unexpected_success": "failed",
            "A.test_subtest": "failed",
            "A.test_subtest_ok": "passed",
            "Skipped.test_in_skipped_class": "skipped",
            "Teardown.test_fails_then_teardown_errors": "failed",
            "Teardown.test_passes_then_teardown_errors": "failed",
            "A.test_gone": "not_run",
        }
        self.assertEqual(got, {f"suite.test_a.{k}": v for k, v in want.items()})

    def test_empty_request_runs_nothing(self) -> None:
        self.assertEqual(rm.run_cases(self.root, []), {})


class CollectTest(Base):
    def collect(self, doc: dict[str, Any] | None = None, timeout: int = 120) -> dict[str, Any]:
        return rm.collect(self.root, self.reqs(doc), timeout)

    def test_collect_runs_cases_in_a_subprocess_and_matches_check(self) -> None:
        doc = self.collect()
        self.assertEqual(doc["version"], 1)
        by_check = {(r["requirement"], r["check"]): r for r in doc["records"]}
        self.assertEqual(len(by_check), 2)  # chỉ ca máy; ca review do người ghi
        ok = by_check[("AB-001", "suite.test_a.A.test_ok")]
        self.assertEqual((ok["status"], ok["source"]), ("passed", "machine"))
        self.assertEqual(ok["subject"], rm.subject_of(self.root, self.reqs()[0]))
        self.assertEqual(rm.evidence_problems(self.root, self.reqs(), doc, True), [])

    def test_failing_missing_and_skipped_cases_are_recorded_not_hidden(self) -> None:
        checks = [
            {"id": "suite.test_a.A.test_fail", "type": "machine"},
            {"id": "suite.test_a.A.test_skipped", "type": "machine"},
            {"id": "suite.test_a.A.test_gone", "type": "machine"},
        ]
        doc = self.collect(mutated(requirements=[requirement(checks=checks)]))
        self.assertEqual([r["status"] for r in doc["records"]], ["failed", "skipped", "not_run"])

    def test_timeout_and_broken_driver_mark_every_case(self) -> None:
        boom = subprocess.TimeoutExpired("x", 1)
        with mock.patch.object(rm.subprocess, "run", side_effect=boom):
            self.assertEqual({r["status"] for r in self.collect()["records"]}, {"timeout"})
        crashed = subprocess.CompletedProcess([], 3, "", "traceback")
        with mock.patch.object(rm.subprocess, "run", return_value=crashed):
            self.assertEqual({r["status"] for r in self.collect()["records"]}, {"not_run"})

    def test_unreadable_driver_result_marks_every_case_not_run(self) -> None:
        def fake(cmd: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
            result = Path(cmd[cmd.index("--result") + 1])
            result.write_text("[1]", encoding="utf-8")
            return subprocess.CompletedProcess(cmd, 0, "", "")

        with mock.patch.object(rm.subprocess, "run", side_effect=fake):
            self.assertEqual({r["status"] for r in self.collect()["records"]}, {"not_run"})
        silent = subprocess.CompletedProcess([], 0, "", "")  # thoát 0 nhưng không ghi tệp kết quả
        with mock.patch.object(rm.subprocess, "run", return_value=silent):
            self.assertEqual({r["status"] for r in self.collect()["records"]}, {"not_run"})

    def test_no_machine_checks_means_no_subprocess(self) -> None:
        checks = [{"id": "review:x", "type": "review", "path": "docs/signoff.md"}]
        doc = mutated(requirements=[requirement(evidence_kind="thủ công", checks=checks)])
        with mock.patch.object(rm.subprocess, "run", side_effect=AssertionError("không được chạy")):
            self.assertEqual(self.collect(doc)["records"], [])


class CliTest(Base):
    def run_cli(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rm.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def write_map(self, doc: Any = None) -> Path:
        path = self.root / "docs" / "ops" / "requirement-map.json"
        write(self.root, "docs/ops/requirement-map.json", json.dumps(GOOD_MAP if doc is None else doc))
        return path

    def test_check_clean_and_with_problems(self) -> None:
        self.write_map()
        code, out, _ = self.run_cli("check", "--repo", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("2 yêu cầu", out)
        self.write_map(mutated(requirements=[requirement(id="AB-999"), requirement(id="AB-999")]))
        code, out, _ = self.run_cli("check", "--repo", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("RM001 AB-999", out)
        self.assertIn("RM002 AB-999", out)

    def test_check_with_evidence_file(self) -> None:
        self.write_map()
        evidence = self.root / "evidence.json"
        evidence.write_text(json.dumps(self.good_evidence()), encoding="utf-8")
        code, out, _ = self.run_cli("check", "--repo", str(self.root), "--evidence", str(evidence))
        self.assertEqual(code, 0, out)
        write(self.root, "scripts/impl.py", IMPL + "# đổi\n")
        code, out, _ = self.run_cli("check", "--repo", str(self.root), "--evidence", str(evidence), "--machine-only")
        self.assertEqual(code, 1)
        self.assertIn("RM023", out)

    def test_unreadable_inputs_exit_2_without_traceback(self) -> None:
        code, _, err = self.run_cli("check", "--repo", str(self.root))
        self.assertEqual(code, 2)
        self.assertIn("LỖI", err)
        self.write_map()
        for text in ("{", "[]", '{"version": 2}'):
            with self.subTest(text):
                write(self.root, "docs/ops/requirement-map.json", text)
                self.assertEqual(self.run_cli("check", "--repo", str(self.root))[0], 2)
        self.write_map()
        bad = self.root / "evidence.json"
        for text in ("{", '{"version": 2}'):
            with self.subTest(evidence=text):
                bad.write_text(text, encoding="utf-8")
                argv = ("check", "--repo", str(self.root), "--evidence", str(bad))
                self.assertEqual(self.run_cli(*argv)[0], 2)
        write(self.root, "framework/m/bad.md", "không có frontmatter\n")
        self.assertEqual(self.run_cli("check", "--repo", str(self.root))[0], 2)

    def test_collect_writes_evidence_to_file_or_stdout(self) -> None:
        self.write_map()
        out_file = self.root / "out" / "ev.json"
        code, _, _ = self.run_cli("collect", "--repo", str(self.root), "--out", str(out_file))
        self.assertEqual(code, 0)
        written = json.loads(out_file.read_text(encoding="utf-8"))
        self.assertEqual(len(written["records"]), 2)
        code, out, _ = self.run_cli("collect", "--repo", str(self.root), "--timeout", "120")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["version"], 1)
        write(self.root, "docs/ops/requirement-map.json", "{")
        self.assertEqual(self.run_cli("collect", "--repo", str(self.root))[0], 2)

    def test_run_cases_subcommand_writes_result_file(self) -> None:
        result = self.root / "result.json"
        argv = (
            "run-cases",
            "--repo",
            str(self.root),
            "--result",
            str(result),
            "suite.test_a.A.test_ok",
            "suite.nope.A.b",
        )
        self.assertEqual(self.run_cli(*argv)[0], 0)
        self.assertEqual(
            json.loads(result.read_text(encoding="utf-8")),
            {"suite.test_a.A.test_ok": "passed", "suite.nope.A.b": "not_run"},
        )

    def test_script_entry_point(self) -> None:
        self.write_map()
        argv = ["requirement_map.py", "check", "--repo", str(self.root)]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "requirement_map.py"), run_name="__main__")
        self.assertEqual(cm.exception.code, 0)


SPEC = ROOT / "docs" / "specs" / "SPEC-deterministic-engineering.md"


def spec_requirements() -> dict[str, str]:
    """ID → loại bằng chứng của bảng "Yêu cầu critical đã gắn" trong SPEC."""
    rows = re.findall(r"^\| ([A-Z]+-[A-Z]+-\d{3}) \| [^|]+ \| [^|]+ \| ([^|]+) \|$", SPEC.read_text("utf-8"), re.M)
    return {rid: kind.strip() for rid, kind in rows}


def cases_named_by(command: str) -> set[str]:
    """Mọi ca `module.Lớp.ca` mà một lệnh `python3 -m unittest` chạy, kể cả khi lệnh chỉ nêu lớp."""
    found = set()
    for word in re.findall(r"\btests\.test_\w+\.\w+(?:\.\w+)?", command):
        module, _, rest = word.partition(".")[2].partition(".")
        tree = ast.parse((ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8"))
        name, _, method = rest.partition(".")
        owner = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name)
        methods = [f.name for f in owner.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test")]
        found |= {f"tests.{module}.{name}.{m}" for m in methods if method in ("", m)}
    return found


class RepoMapTest(unittest.TestCase):
    """Bản đồ thật `docs/ops/requirement-map.json`: không treo, không trùng, đúng loại bằng chứng. Hai nhóm mục: nhóm của
    SPEC §4 (khớp bảng của nó) và 12 MUST của T-5818 (khớp lệnh kiểm trong BLUEPRINT.md, R-34)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads((ROOT / "docs" / "ops" / "requirement-map.json").read_text(encoding="utf-8"))
        cls.reqs = rm.parse_map(cls.doc)
        cls.blueprint = {req.id: req for req in cls.reqs if req.id in MUTATIONS}

    def test_between_ten_and_twenty_spec_requirements(self) -> None:
        self.assertTrue(10 <= len(self.reqs) - len(self.blueprint) <= 20, len(self.reqs))

    def test_measured_blueprint_musts_are_mapped_to_the_cases_of_their_check(self) -> None:
        self.assertEqual(sorted(self.blueprint), sorted(MUTATIONS))
        checks = commands()
        for name, req in self.blueprint.items():
            with self.subTest(name):
                self.assertEqual(req.kind, "máy")
                expected = cases_named_by(checks[name])
                if other_parts(checks[name]):  # phần không phải unittest có một ca riêng chạy đúng phần đó
                    expected.add(f"tests.test_blueprint_must.CommandPartsTest.test_{name.lower().replace('-', '_')}")
                self.assertEqual({c.id for c in req.checks}, expected, "bản đồ lệch lệnh kiểm trong BLUEPRINT.md")

    def test_what_breaks_a_must_makes_its_evidence_stale(self) -> None:
        """Tệp mà cách phá của mục đổi phải nằm trong mã triển khai: đổi nó thì chứng cứ cũ không còn đúng subject."""
        missing = [name for name, req in self.blueprint.items() if MUTATIONS[name].path not in req.implementation]
        self.assertEqual(missing, [])

    def test_cases_of_a_command(self) -> None:
        whole = cases_named_by("python3 -m unittest -q tests.test_blueprint_evidence.StrictTypecheckTest")
        self.assertIn("tests.test_blueprint_evidence.StrictTypecheckTest.test_nothing_relaxes_strict", whole)
        self.assertGreater(len(whole), 1)
        one = "tests.test_xt.CliContractTest.test_version_from_version_file"
        self.assertEqual(cases_named_by(f"true && python3 -m unittest {one}"), {one})
        self.assertEqual(cases_named_by("test -s LICENSE"), set())

    def test_structure_has_no_problems(self) -> None:
        defined = rm.defined_ids(ROOT / "framework")
        self.assertEqual([p.text for p in rm.structure_problems(ROOT, self.reqs, defined)], [])

    def test_ids_and_evidence_kinds_agree_with_spec_table(self) -> None:
        spec = spec_requirements()
        self.assertGreaterEqual(len(spec), 10)
        for req in self.reqs:
            if req.id in self.blueprint and req.id not in spec:
                continue
            with self.subTest(req.id):
                self.assertEqual(spec.get(req.id), req.kind)

    def test_every_requirement_has_a_machine_check_unless_manual(self) -> None:
        for req in self.reqs:
            machine = [c for c in req.checks if c.type == "machine"]
            self.assertEqual(bool(machine), req.kind != "thủ công", req.id)

    def test_cli_check_passes_on_real_repo(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(rm.main(["check", "--repo", str(ROOT)]), 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
