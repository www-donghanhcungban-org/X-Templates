"""T-5427: gói nghiệm thu 7 lớp (`docs/ops/DETERMINISTIC-ACCEPTANCE.md`) khớp SPEC, PLAN và sổ audit.

Gói không phải kết luận pha (cổng ký harden làm sau); test này chỉ giữ cho dữ liệu của gói đúng và không tự xanh: mỗi bảng được
đối chiếu với nguồn của nó, và bộ kiểm có ca âm (sửa gói một chỗ thì phải đỏ đúng chỗ đó).
"""

from __future__ import annotations

import re
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = "docs/ops/DETERMINISTIC-ACCEPTANCE.md"
SPEC = "docs/specs/SPEC-deterministic-engineering.md"
PLAN = "docs/autopilot/PLAN-deterministic-engineering-2026-12-10.md"
LEDGER = "docs/ops/AUDIT-STATUS.md"
DECISIONS = "docs/autopilot/DECISIONS.md"
VERDICTS = {"đủ", "một phần", "chưa kiểm chứng"}
OWNER_DONE = "cổng ký harden"
# Biên số của chương trình (AUD-HAR-1004…1036 ghi ở T-5403…T-5428 và 617…620 kế thừa); thành viên lấy từ sổ, không liệt kê tay.
PROGRAM_DEBT_NUMBERS = (range(617, 621), range(1004, 1037))
FIXED_IN_PROGRAM = {"AUD-HAR-1026", "AUD-HAR-1033"}
TASK_RE = re.compile(r"T-54\d\d")


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table(text: str, heading: str) -> list[list[str]]:
    """Các hàng dữ liệu của bảng markdown đầu tiên sau dòng `heading` (bỏ tiêu đề cột và dòng kẻ)."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(heading))
    rows: list[list[str]] = []
    for line in lines[start + 1 :]:
        if line.startswith("|"):
            rows.append(cells(line))
        elif rows:
            break
    return rows[2:]


def plan_tasks(plan: str) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for line in plan.splitlines():
        m = re.match(r"- \[(.)\] `(T-54\d\d)` ", line)
        if not m:
            continue
        gate = re.search(r"Gate: `([^`]*)`", line)
        after = re.search(r"\(sau: ([^;)]*)", line)
        out[m.group(2)] = {
            "done": "xong" if m.group(1) == "x" else "chờ",
            "gate": gate.group(1) if gate else "-",
            "after": after.group(1) if after else "-",
        }
    return out


def ledger_rows(ledger: str) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for line in ledger.splitlines():
        m = re.match(r"\| (AUD-HAR-\d+) \| (\S+) \| ([^|]+?) \| (.*)", line)
        if not m:
            continue
        deadline = re.search(r"hạn: (\d{4}-\d\d-\d\d)", line)
        owner = re.search(r"chủ: ([^·|]+)", line)
        out[m.group(1)] = {
            "level": m.group(2),
            "status": m.group(3),
            "deadline": deadline.group(1) if deadline else "-",
            "owner": owner.group(1).strip() if owner else "-",
        }
    return out


def spec_invariants(spec: str) -> dict[str, tuple[str, str, set[str]]]:
    out: dict[str, tuple[str, str, set[str]]] = {}
    for row in table(spec, "Bảng bất biến"):
        if re.fullmatch(r"DE-I\d\d", row[0]):
            out[row[0]] = (row[1], row[2], set(TASK_RE.findall(row[4])))
    return out


def check_invariants(doc: str, spec: str, plan: str, debts: set[str]) -> list[str]:
    problems: list[str] = []
    expected = spec_invariants(spec)
    tasks = plan_tasks(plan)
    rows = {r[0]: r for r in table(doc, "## 2.")}
    if set(rows) != set(expected):
        problems.append(f"bất biến lệch SPEC: {sorted(set(rows) ^ set(expected))}")
    for code, (layer, level, want) in expected.items():
        row = rows.get(code)
        if row is not None:
            problems += check_row(code, row, (layer, level, want), tasks, debts)
    return problems


def check_row(
    code: str,
    row: list[str],
    spec_row: tuple[str, str, set[str]],
    tasks: dict[str, dict[str, str]],
    debts: set[str],
) -> list[str]:
    layer, level, want = spec_row
    problems: list[str] = []
    if (row[1], row[2]) != (layer, level):
        problems.append(f"{code}: lớp/mức lệch SPEC")
    if set(TASK_RE.findall(row[3])) != want:
        problems.append(f"{code}: task lệch SPEC")
    if row[6] not in VERDICTS:
        problems.append(f"{code}: kết luận lạ {row[6]!r}")
    linked = set(re.findall(r"AUD-HAR-\d+", row[7]))
    if linked - debts:
        problems.append(f"{code}: nợ không có ở §5 {sorted(linked - debts)}")
    if row[6] == "đủ" and linked:
        problems.append(f"{code}: kết luận đủ nhưng còn nợ")
    if row[6] == "một phần" and not linked:
        problems.append(f"{code}: một phần mà không có nợ có chủ")
    if not row[4].strip("- ") or not row[5].strip("- "):
        problems.append(f"{code}: thiếu ca dương hoặc ca âm")
    return problems + check_prs(code, row[3], tasks)


def check_prs(code: str, cell: str, tasks: dict[str, dict[str, str]]) -> list[str]:
    problems: list[str] = []
    for task, pr in re.findall(r"(T-54\d\d)(?: \(#(\d+)\))?", cell):
        done = tasks.get(task, {}).get("done") == "xong"
        if done and task != "T-5428" and not pr:
            problems.append(f"{code}: {task} đã xong mà thiếu PR")
        if not done and pr:
            problems.append(f"{code}: {task} chưa xong mà có PR")
    return problems


def check_tasks(doc: str, plan: str) -> list[str]:
    problems: list[str] = []
    tasks = plan_tasks(plan)
    rows = {r[0]: r for r in table(doc, "## 3.")}
    if set(rows) != set(tasks):
        problems.append(f"task lệch PLAN: {sorted(set(rows) ^ set(tasks))}")
    for name, want in tasks.items():
        row = rows.get(name)
        if row is None:
            continue
        if row[1] != want["done"] or row[4] != want["gate"].join(["`", "`"]) or row[3] != want["after"]:
            problems.append(f"{name}: trạng thái, nhánh phụ thuộc hoặc Gate lệch PLAN")
        if want["done"] == "xong" and name != "T-5428" and not re.fullmatch(r"#\d+", row[2]):
            problems.append(f"{name}: thiếu số PR")
    return problems + check_pr_numbers(doc)


def check_pr_numbers(doc: str) -> list[str]:
    by_task = {r[0]: r[2] for r in table(doc, "## 3.")}
    problems: list[str] = []
    for row in table(doc, "## 2."):
        for task, pr in re.findall(r"(T-54\d\d) \(#(\d+)\)", row[3]):
            if by_task.get(task) != f"#{pr}":
                problems.append(f"{row[0]}: PR của {task} lệch §3")
    return problems


def program_debts(ledger: dict[str, dict[str, str]]) -> set[str]:
    """Nợ chưa sửa của chương trình, lấy từ sổ: mã `AUD-HAR-n` có `n` trong biên chương trình và chưa kết thúc."""
    return {
        code
        for code, row in ledger.items()
        if any(int(code.rsplit("-", 1)[1]) in span for span in PROGRAM_DEBT_NUMBERS)
        and row["status"] not in ("đã sửa", "bác bỏ")
    }


def check_debts(doc: str, ledger: dict[str, dict[str, str]], plan: str) -> list[str]:
    problems: list[str] = []
    tasks = plan_tasks(plan)
    listed: set[str] = set()
    for code, level, status, deadline, owner in (r[:5] for r in table(doc, "## 5.")):
        listed.add(code)
        row = ledger.get(code)
        if row is None:
            problems.append(f"{code}: không có trong sổ")
            continue
        if (level, status, deadline) != (row["level"], row["status"], row["deadline"]):
            problems.append(f"{code}: mức, trạng thái hoặc hạn lệch sổ")
        if not row["owner"].startswith(owner) or owner in {"", "-"}:
            problems.append(f"{code}: chủ lệch sổ")
        if TASK_RE.fullmatch(owner) and tasks.get(owner, {}).get("done") == "xong":
            problems.append(f"{code}: chủ {owner} đã xong, phải chuyển cho cổng ký")
        if level == "🟠" and not valid_date(deadline):
            problems.append(f"{code}: 🟠 không có hạn hợp lệ")
    open_ids = program_debts(ledger)
    if open_ids - listed:
        problems.append(f"nợ chưa vào §5: {sorted(open_ids - listed)}")
    fixed_text = doc.split("Đã sửa trong chương trình", 1)[-1]
    problems += [f"{c}: đã sửa mà gói không ghi" for c in sorted(FIXED_IN_PROGRAM) if c not in fixed_text]
    return problems


def valid_date(text: str) -> bool:
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def check_gate_files(doc: str) -> list[str]:
    problems: list[str] = []
    for row in table(doc, "## 3."):
        for module in re.findall(r"tests\.(test_\w+)", row[4]):
            if not (ROOT / "tests" / f"{module}.py").exists():
                problems.append(f"{row[0]}: thiếu tests/{module}.py")
        for path in re.findall(r"python3 ((?:scripts|tests)/[\w/.-]+\.py)", row[4]):
            if not (ROOT / path).exists():
                problems.append(f"{row[0]}: thiếu {path}")
    return problems


def check_costs(doc: str, decisions: str) -> list[str]:
    rows = {r[0]: r for r in table(doc, "## 4.")}
    problems = [
        f"thiếu hàng chi phí {name}" for name in ("Job CI `critical`", "Benchmark trả phí CE-07") if name not in rows
    ]
    paid = rows.get("Benchmark trả phí CE-07", ["", "", ""])[1]
    if not re.search(r"chưa chạy|đã chạy", paid):
        problems.append("CE-07: phải ghi chưa chạy hoặc đã chạy")
    if not re.search(r"### D-849 .*", decisions) or "150" not in decisions.split("### D-849", 1)[-1][:1500]:
        problems.append("D-849 (mở khoá CE-07, trần 150 USD) không có ở sổ quyết định")
    return problems


def all_problems(doc: str, spec: str, plan: str, ledger: str, decisions: str) -> list[str]:
    rows = ledger_rows(ledger)
    debts = {r[0] for r in table(doc, "## 5.")}
    return [
        *check_invariants(doc, spec, plan, debts),
        *check_tasks(doc, plan),
        *check_debts(doc, rows, plan),
        *check_gate_files(doc),
        *check_costs(doc, decisions),
    ]


class RealPackageTest(unittest.TestCase):
    def test_the_real_package_has_no_problems(self) -> None:
        problems = all_problems(read(DOC), read(SPEC), read(PLAN), read(LEDGER), read(DECISIONS))
        self.assertEqual(problems, [])

    def test_all_fourteen_invariants_and_both_tiers_of_cases_are_present(self) -> None:
        rows = table(read(DOC), "## 2.")
        self.assertEqual([r[0] for r in rows], [f"DE-I{n:02d}" for n in range(1, 15)])
        self.assertTrue(all(r[4] and r[5] for r in rows))

    def test_every_critical_invariant_cites_a_machine_test(self) -> None:
        for row in table(read(DOC), "## 2."):
            if row[2] == "critical":
                self.assertRegex(row[4] + row[5], r"tests\.test_|autonomy-bench|bubblewrap", row[0])


class NegativeCaseTest(unittest.TestCase):
    """Sửa gói hoặc nguồn một chỗ thì bộ kiểm phải nêu đúng chỗ đó."""

    def setUp(self) -> None:
        self.doc, self.spec, self.plan = read(DOC), read(SPEC), read(PLAN)
        self.ledger, self.decisions = read(LEDGER), read(DECISIONS)

    def problems(self, **over: str) -> list[str]:
        sources = {
            "doc": self.doc,
            "spec": self.spec,
            "plan": self.plan,
            "ledger": self.ledger,
            "decisions": self.decisions,
        }
        sources.update(over)
        return all_problems(**sources)

    def expect(self, needle: str, **over: str) -> None:
        found = self.problems(**over)
        self.assertTrue(any(needle in p for p in found), f"{needle!r} không có trong {found}")

    def test_dropping_an_invariant_row_is_caught(self) -> None:
        line = next(x for x in self.doc.splitlines() if x.startswith("| DE-I14 |"))
        self.expect("bất biến lệch SPEC", doc=self.doc.replace(line + "\n", ""))

    def test_unknown_verdict_is_caught(self) -> None:
        self.expect(
            "kết luận lạ", doc=self.doc.replace("| một phần | AUD-HAR-1011 |", "| xong hết | AUD-HAR-1011 |", 1)
        )

    def test_full_verdict_with_open_debt_is_caught(self) -> None:
        self.expect(
            "kết luận đủ nhưng còn nợ", doc=self.doc.replace("| một phần | AUD-HAR-1011 |", "| đủ | AUD-HAR-1011 |", 1)
        )

    def test_partial_verdict_without_debt_is_caught(self) -> None:
        self.expect("một phần mà không có nợ", doc=self.doc.replace("| đủ | - |", "| một phần | - |", 1))

    def test_pr_number_not_matching_the_task_table_is_caught(self) -> None:
        self.expect("PR của T-5408 lệch", doc=self.doc.replace("T-5408 (#1200)", "T-5408 (#1)", 1))

    def test_gate_text_drifting_from_the_plan_is_caught(self) -> None:
        self.expect(
            "T-5402: trạng thái, nhánh phụ thuộc hoặc Gate lệch PLAN",
            plan=self.plan.replace("tests.test_engineering_baseline", "tests.test_x", 1),
        )

    def test_unticked_task_shown_as_done_is_caught(self) -> None:
        self.expect("T-5402: trạng thái", plan=self.plan.replace("- [x] `T-5402`", "- [ ] `T-5402`", 1))

    def test_debt_with_wrong_deadline_or_level_is_caught(self) -> None:
        self.expect(
            "AUD-HAR-618: mức, trạng thái hoặc hạn lệch sổ",
            doc=self.doc.replace(
                "| AUD-HAR-618 | 🟠 | chấp nhận | 2027-01-21 |", "| AUD-HAR-618 | 🟠 | chấp nhận | 2027-02-01 |", 1
            ),
        )

    def test_debt_owned_by_a_finished_task_is_caught(self) -> None:
        self.expect(
            "đã xong, phải chuyển cho cổng ký",
            doc=self.doc.replace(
                "| AUD-HAR-1024 | 🟢 | mở | - | cổng ký harden |", "| AUD-HAR-1024 | 🟢 | mở | - | T-5423 |", 1
            ),
        )

    def test_open_debt_missing_from_the_package_is_caught(self) -> None:
        line = next(x for x in self.doc.splitlines() if x.startswith("| AUD-HAR-1031 |"))
        self.expect("nợ chưa vào §5", doc=self.doc.replace(line + "\n", ""))

    def test_debt_added_after_the_package_is_demanded_from_the_ledger(self) -> None:
        """AUD-HAR-1043: AUD-HAR-1036 (và 1035) có trong sổ nên phải có ở §5; không còn danh sách cố định."""
        for code in ("AUD-HAR-1035", "AUD-HAR-1036"):
            with self.subTest(code):
                line = next(x for x in self.doc.splitlines() if x.startswith(f"| {code} |"))
                self.expect("nợ chưa vào §5", doc=self.doc.replace(line + "\n", ""))

    def test_program_debts_follow_the_ledger(self) -> None:
        row = {"level": "🟢", "deadline": "-", "owner": "-"}
        ledger = {
            "AUD-HAR-616": {**row, "status": "mở"},
            "AUD-HAR-617": {**row, "status": "chấp nhận"},
            "AUD-HAR-1003": {**row, "status": "mở"},
            "AUD-HAR-1004": {**row, "status": "mở"},
            "AUD-HAR-1026": {**row, "status": "đã sửa"},
            "AUD-HAR-1036": {**row, "status": "mở"},
            "AUD-HAR-1037": {**row, "status": "mở"},
        }
        self.assertEqual(program_debts(ledger), {"AUD-HAR-617", "AUD-HAR-1004", "AUD-HAR-1036"})

    def test_missing_gate_test_module_is_caught(self) -> None:
        self.expect("thiếu tests/test_nao_do.py", doc=self.doc.replace("tests.test_plan_files", "tests.test_nao_do", 1))

    def test_cost_row_must_state_whether_the_paid_benchmark_ran(self) -> None:
        self.expect("CE-07: phải ghi", doc=self.doc.replace("chưa chạy; chủ duyệt", "để sau; chủ duyệt", 1))

    def test_missing_decision_for_unlocking_the_benchmark_is_caught(self) -> None:
        self.expect("D-849", decisions=self.decisions.replace("### D-849", "### D-9849", 1))

    def test_critical_invariant_without_evidence_text_is_caught(self) -> None:
        doc = self.doc.replace("| một phần | AUD-HAR-1025 |", "| một phần | AUD-HAR-9999 |", 1)
        self.expect("nợ không có ở §5", doc=doc)


if __name__ == "__main__":
    unittest.main()
