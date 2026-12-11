"""Hợp đồng SPEC-deterministic-engineering ↔ PLAN-deterministic-engineering (T-5401).

Bắt ID lặp, thiếu chủ (lớp, bất biến, yêu cầu, task), bất biến critical thiếu yêu cầu gắn, lớp không phủ bất biến của nó,
task ngoài PLAN, yêu cầu không có định nghĩa thật.
Hàm `check_contract` thuần: test hồi quy đưa fixture hỏng vào và đòi đúng lỗi; test repo đọc SPEC/PLAN thật."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt

SPEC = ROOT / "docs" / "specs" / "SPEC-deterministic-engineering.md"
PLAN = ROOT / "docs" / "autopilot" / "PLAN-deterministic-engineering-2026-12-10.md"
EVIDENCE_KINDS = {"máy", "thủ công", "máy+thủ công"}
INVARIANT_COUNT = 14
LAYER_COUNT = 7
REQUIREMENTS_MIN, REQUIREMENTS_MAX = 10, 20


def _rows(text: str, first_col: str) -> list[list[str]]:
    """Hàng bảng markdown có ô đầu khớp `first_col` (regex), tách theo `|`."""
    rows: list[list[str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if re.fullmatch(first_col, cells[0]):
            rows.append(cells)
    return rows


def _ids(cell: str, pattern: str) -> list[str]:
    return re.findall(pattern, cell)


def _duplicates(items: list[str]) -> list[str]:
    return sorted({c for c in items if items.count(c) > 1})


def _requirement_errors(row: list[str], defined: set[str]) -> list[str]:
    rid, _inv, owner, kind = row[:4]
    errors = []
    if rid not in defined:
        errors.append(f"{rid}: không có dòng định nghĩa trong framework/")
    if not owner:
        errors.append(f"{rid}: thiếu chủ")
    if kind not in EVIDENCE_KINDS:
        errors.append(f"{rid}: loại bằng chứng `{kind}` ngoài {sorted(EVIDENCE_KINDS)}")
    return errors


def _requirements(spec: str, defined: set[str], mapped: dict[str, set[str]]) -> list[str]:
    """Kiểm bảng yêu cầu critical; ghi vào `mapped` bất biến nào được yêu cầu nào đỡ."""
    reqs = _rows(spec, r"[A-Z]+-[A-Z]+-\d{3}")
    req_ids = [r[0] for r in reqs]
    errors = [f"{rid}: lặp ID yêu cầu" for rid in _duplicates(req_ids)]
    for row in reqs:
        errors += _requirement_errors(row, defined)
        for code in _ids(row[1], r"DE-I\d{2}"):
            if code in mapped:
                mapped[code].add(row[0])
            else:
                errors.append(f"{row[0]}: trỏ bất biến lạ {code}")
    if not REQUIREMENTS_MIN <= len(set(req_ids)) <= REQUIREMENTS_MAX:
        errors.append(f"cần {REQUIREMENTS_MIN}–{REQUIREMENTS_MAX} yêu cầu critical, có {len(set(req_ids))}")
    return errors


def _invariant_errors(row: list[str], mapped: dict[str, set[str]], plan_ids: set[str]) -> list[str]:
    code, _layer, level, owner, tasks = row[:5]
    errors = []
    if not owner:
        errors.append(f"{code}: thiếu chủ")
    if level == "critical" and not mapped.get(code):
        errors.append(f"{code}: bất biến critical chưa gắn yêu cầu nào")
    if level not in {"critical", "thường"}:
        errors.append(f"{code}: mức `{level}` ngoài critical/thường")
    held = _ids(tasks, r"T-\d{4}")
    if not held:
        errors.append(f"{code}: không task nào giữ bằng chứng")
    return errors + [f"{code}: task {t} không có trong PLAN" for t in held if t not in plan_ids]


def _gap_errors(spec: str, plan_ids: set[str]) -> list[str]:
    gaps = _rows(spec, r"T-\d{4}")
    gap_ids = [r[0] for r in gaps]
    errors = [f"{t}: lặp ở bảng đối chiếu chủ" for t in _duplicates(gap_ids)]
    errors += [f"{t}: PLAN có mà bảng đối chiếu chủ thiếu" for t in sorted(plan_ids - set(gap_ids))]
    errors += [f"{t}: bảng đối chiếu chủ có mà PLAN không" for t in sorted(set(gap_ids) - plan_ids)]
    return errors + [f"{row[0]}: thiếu chủ hiện có" for row in gaps if not row[1]]


def _layer_errors(spec: str, invariants: list[list[str]]) -> list[str]:
    """Bảng lớp: đủ L1…L7, mỗi lớp có chủ và bất biến đã biết; lớp chính của mỗi bất biến phải phủ nó."""
    layers = _rows(spec, r"L\d+")
    names = [r[0] for r in layers]
    errors = [f"{n}: lặp lớp" for n in _duplicates(names)]
    expected = {f"L{n}" for n in range(1, LAYER_COUNT + 1)}
    errors += [f"{n}: thiếu lớp" for n in sorted(expected - set(names))]
    errors += [f"{n}: lớp lạ" for n in sorted(set(names) - expected)]
    known = {r[0] for r in invariants}
    covers: dict[str, set[str]] = {}
    for row in layers:
        name, _title, owner, cell = row[:4]
        codes = _ids(cell, r"DE-I\d{2}")
        covers[name] = set(codes)
        if not owner:
            errors.append(f"{name}: thiếu chủ")
        if not codes:
            errors.append(f"{name}: lớp không có bất biến nào")
        errors += [f"{name}: trỏ bất biến lạ {c}" for c in codes if c not in known]
    for row in invariants:
        code, layer = row[0], f"L{row[1]}"
        if layer in covers and code not in covers[layer]:
            errors.append(f"{code}: lớp chính {layer} không liệt kê bất biến này")
    return errors


def check_contract(spec: str, plan_ids: set[str], defined: set[str]) -> list[str]:
    """Danh sách lỗi của hợp đồng; rỗng = đạt."""
    invariants = _rows(spec, r"DE-I\d{2}")
    codes = [r[0] for r in invariants]
    errors = [f"{c}: lặp mã bất biến" for c in _duplicates(codes)]
    if len(set(codes)) != INVARIANT_COUNT:
        errors.append(f"cần đúng {INVARIANT_COUNT} bất biến, có {len(set(codes))}")
    errors += _layer_errors(spec, invariants)
    mapped: dict[str, set[str]] = {c: set() for c in codes}
    errors += _requirements(spec, defined, mapped)
    for row in invariants:
        errors += _invariant_errors(row, mapped, plan_ids)
    return errors + _gap_errors(spec, plan_ids)


def _defined_requirement_ids() -> set[str]:
    found: set[str] = set()
    for path in (ROOT / "framework").rglob("*.md"):
        found.update(re.findall(r"^- \[ \] `([A-Z]+-[A-Z]+-\d{3})`", path.read_text(encoding="utf-8"), re.M))
    return found


_ALL_CODES = ", ".join(f"DE-I{n:02d}" for n in range(1, INVARIANT_COUNT + 1))


class ContractCheckTest(unittest.TestCase):
    """Fixture hỏng: mỗi lỗi bị bắt đúng nội dung (không chỉ "có lỗi")."""

    GOOD_INV = "".join(
        f"| DE-I{n:02d} | 5 | {'critical' if n == 1 else 'thường'} | chủ | T-5401 |\n"
        for n in range(1, INVARIANT_COUNT + 1)
    )
    GOOD_REQ = "".join(
        f"| LOOP-STOP-{n:03d} | {'DE-I01' if n == 1 else 'DE-I02'} | chủ | máy |\n" for n in range(1, 11)
    )
    GOOD_GAP = "| T-5401 | chương trình này | x |\n"
    ALL_CODES = _ALL_CODES
    GOOD_LAYER = "".join(
        f"| L{n} | lớp {n} | chủ lớp | {_ALL_CODES if n == 5 else 'DE-I01'} |\n" for n in range(1, LAYER_COUNT + 1)
    )
    PLAN_IDS = {"T-5401"}
    DEFINED = {f"LOOP-STOP-{n:03d}" for n in range(1, 11)}

    def spec(
        self, inv: str | None = None, req: str | None = None, gap: str | None = None, layer: str | None = None
    ) -> str:
        return (
            (layer if layer is not None else self.GOOD_LAYER)
            + (inv if inv is not None else self.GOOD_INV)
            + (req if req is not None else self.GOOD_REQ)
            + (gap if gap is not None else self.GOOD_GAP)
        )

    def errors(self, **kw: str) -> list[str]:
        return check_contract(self.spec(**kw), self.PLAN_IDS, self.DEFINED)

    def test_good_fixture_passes(self) -> None:
        self.assertEqual(self.errors(), [])

    def test_duplicate_invariant_code(self) -> None:
        errs = self.errors(inv=self.GOOD_INV + "| DE-I03 | 5 | thường | chủ | T-5401 |\n")
        self.assertIn("DE-I03: lặp mã bất biến", errs)

    def test_wrong_invariant_count(self) -> None:
        errs = self.errors(inv=self.GOOD_INV.split("\n", 1)[1])
        self.assertIn(f"cần đúng {INVARIANT_COUNT} bất biến, có {INVARIANT_COUNT - 1}", errs)

    def test_layer_missing_owner_duplicate_missing_and_unknown(self) -> None:
        broken = (
            self.GOOD_LAYER.replace("| L2 | lớp 2 | chủ lớp |", "| L2 | lớp 2 |  |")
            .replace("| L3 | lớp 3 | chủ lớp | DE-I01 |\n", "")
            .replace("| L4 | lớp 4 | chủ lớp | DE-I01 |", "| L4 | lớp 4 | chủ lớp | DE-I99 |")
            .replace("| L6 | lớp 6 | chủ lớp | DE-I01 |", "| L6 | lớp 6 | chủ lớp | chưa có |")
        )
        errs = self.errors(layer=broken + "| L1 | lặp | chủ lớp | DE-I01 |\n| L8 | lạ | chủ lớp | DE-I01 |\n")
        self.assertIn("L2: thiếu chủ", errs)
        self.assertIn("L3: thiếu lớp", errs)
        self.assertIn("L4: trỏ bất biến lạ DE-I99", errs)
        self.assertIn("L6: lớp không có bất biến nào", errs)
        self.assertIn("L1: lặp lớp", errs)
        self.assertIn("L8: lớp lạ", errs)

    def test_primary_layer_must_list_its_invariant(self) -> None:
        errs = self.errors(layer=self.GOOD_LAYER.replace(f"| {self.ALL_CODES} |", "| DE-I01 |"))
        self.assertIn("DE-I02: lớp chính L5 không liệt kê bất biến này", errs)
        self.assertNotIn("DE-I01: lớp chính L5 không liệt kê bất biến này", errs)

    def test_duplicate_requirement_id(self) -> None:
        errs = self.errors(req=self.GOOD_REQ + "| LOOP-STOP-002 | DE-I02 | chủ | máy |\n")
        self.assertIn("LOOP-STOP-002: lặp ID yêu cầu", errs)

    def test_missing_owner_on_requirement_and_invariant(self) -> None:
        errs = self.errors(
            inv=self.GOOD_INV.replace("| DE-I02 | 5 | thường | chủ |", "| DE-I02 | 5 | thường |  |"),
            req=self.GOOD_REQ.replace("| LOOP-STOP-003 | DE-I02 | chủ |", "| LOOP-STOP-003 | DE-I02 |  |"),
        )
        self.assertIn("DE-I02: thiếu chủ", errs)
        self.assertIn("LOOP-STOP-003: thiếu chủ", errs)

    def test_critical_invariant_without_requirement(self) -> None:
        errs = self.errors(req=self.GOOD_REQ.replace("DE-I01", "DE-I02"))
        self.assertIn("DE-I01: bất biến critical chưa gắn yêu cầu nào", errs)

    def test_unknown_invariant_requirement_kind_and_level(self) -> None:
        errs = self.errors(
            inv=self.GOOD_INV.replace("| DE-I03 | 5 | thường |", "| DE-I03 | 5 | khẩn |"),
            req=self.GOOD_REQ.replace(
                "| LOOP-STOP-004 | DE-I02 | chủ | máy |", "| LOOP-STOP-004 | DE-I99 | chủ | đoán |"
            ),
        )
        self.assertIn("LOOP-STOP-004: trỏ bất biến lạ DE-I99", errs)
        self.assertTrue(any(e.startswith("LOOP-STOP-004: loại bằng chứng `đoán`") for e in errs))
        self.assertIn("DE-I03: mức `khẩn` ngoài critical/thường", errs)

    def test_requirement_without_real_definition(self) -> None:
        errs = check_contract(self.spec(), self.PLAN_IDS, self.DEFINED - {"LOOP-STOP-005"})
        self.assertIn("LOOP-STOP-005: không có dòng định nghĩa trong framework/", errs)

    def test_requirement_count_out_of_range(self) -> None:
        errs = self.errors(req=self.GOOD_REQ.split("\n", 2)[2])
        self.assertIn(f"cần {REQUIREMENTS_MIN}–{REQUIREMENTS_MAX} yêu cầu critical, có 8", errs)

    def test_invariant_task_outside_plan_or_missing(self) -> None:
        errs = self.errors(
            inv=self.GOOD_INV.replace(
                "| DE-I04 | 5 | thường | chủ | T-5401 |", "| DE-I04 | 5 | thường | chủ | T-5999 |"
            ).replace("| DE-I05 | 5 | thường | chủ | T-5401 |", "| DE-I05 | 5 | thường | chủ | không có |")
        )
        self.assertIn("DE-I04: task T-5999 không có trong PLAN", errs)
        self.assertIn("DE-I05: không task nào giữ bằng chứng", errs)

    def test_gap_table_drift_both_directions_and_blank_owner(self) -> None:
        errs = check_contract(self.spec(gap="| T-5402 | x | y |\n| T-5402 | x | y |\n"), self.PLAN_IDS, self.DEFINED)
        self.assertIn("T-5402: lặp ở bảng đối chiếu chủ", errs)
        self.assertIn("T-5401: PLAN có mà bảng đối chiếu chủ thiếu", errs)
        self.assertIn("T-5402: bảng đối chiếu chủ có mà PLAN không", errs)
        errs = self.errors(gap="| T-5401 |  | y |\n")
        self.assertIn("T-5401: thiếu chủ hiện có", errs)


class RepoContractTest(unittest.TestCase):
    """SPEC và PLAN thật của repo thoả hợp đồng."""

    def test_repo_spec_and_plan_satisfy_contract(self) -> None:
        tasks = xt.parse_plan(PLAN)
        plan_ids = {t["id"] for t in tasks}
        self.assertEqual(len(plan_ids), len(tasks), "ID task lặp trong PLAN")
        self.assertEqual(check_contract(SPEC.read_text(encoding="utf-8"), plan_ids, _defined_requirement_ids()), [])

    def test_plan_has_28_tasks_in_reserved_range_with_closed_dependencies(self) -> None:
        tasks = xt.parse_plan(PLAN)
        ids = [t["id"] for t in tasks]
        self.assertEqual(ids, [f"T-{n}" for n in range(5401, 5429)])
        for t in tasks:
            with self.subTest(task=t["id"]):
                self.assertTrue(set(t["after"]) <= set(ids), t["after"])
                self.assertEqual(t["bad_links"], [])
                self.assertTrue(t["gate"])

    def test_plan_links_spec_and_spec_links_plan(self) -> None:
        self.assertIn("SPEC-deterministic-engineering.md", PLAN.read_text(encoding="utf-8"))
        self.assertIn(PLAN.name, SPEC.read_text(encoding="utf-8"))

    def test_plan_waves_match_documented_schedule(self) -> None:
        """Tài liệu nguồn: 28 task, trần 3, 13 đợt — đổi phạm vi ghi làm lịch đổi thì phải sửa tài liệu cùng lượt.

        Lịch là của cả chương trình: xếp như mọi task còn mở để tick tiến độ không làm đổi số đợt."""
        plan = xt.plan_waves([{**t, "state": " "} for t in xt.parse_plan(PLAN)], {}, 3)
        self.assertEqual(plan["blocked"], [])
        self.assertEqual(len(plan["waves"]), 13)
        self.assertEqual(sum(len(w["tasks"]) for w in plan["waves"]), 28)


if __name__ == "__main__":
    unittest.main()
