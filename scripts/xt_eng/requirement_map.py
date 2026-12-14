"""Bản đồ yêu cầu → mã triển khai → ca kiểm → chứng cứ đúng subject (T-5421, SPEC-deterministic-engineering DE-I12).
Chỉ stdlib, chỉ dùng trong repo khung. Dùng lại bộ đọc khung của `xt.py validate` (`xt.load_docs`: cùng định nghĩa mục
checklist), không có bộ phân tích ID thứ hai.

Bản đồ (`docs/ops/requirement-map.json`, `version` 1) liệt kê mỗi yêu cầu: `id` (dòng định nghĩa thật trong `framework/`),
`evidence_kind` (`máy` | `thủ công` | `máy+thủ công`, đúng chữ của SPEC §4), `implementation` (đường dẫn tệp mã) và
`checks`: ca `machine` (ID dạng unittest `module.Lớp.ca`, module là đường dẫn tệp tính từ gốc repo) hoặc
`review` (`id` tự do, `path` là nơi người ký ghi kết quả). Chứng cứ review không bao giờ thay kiểm máy và ngược lại.

`check` (không chứng cứ) kiểm cấu trúc, bắt: ID yêu cầu trùng (RM001), treo (RM002) hay đã ngừng dùng (RM003); thiếu hay
treo mã triển khai (RM004/RM005); không có ca (RM006), ca trùng (RM007), ca máy không tìm thấy trong tệp test (RM008), ca
bị `skip`/`expectedFailure` ngay trong mã (RM009), đường dẫn review treo (RM010); loại bằng chứng khai `máy` mà chỉ có ca
review (RM011) hay khai `thủ công` mà chỉ có ca máy (RM012).

`collect` chạy mọi ca máy trong một tiến trình con và ghi chứng cứ (`status` passed/failed/skipped/not_run/timeout,
`source` machine, `subject`). `check --evidence` đối chiếu thêm: thiếu bản ghi (ca không chạy, RM021), trạng thái không
phải passed (RM022), subject lệch (chứng cứ cũ, RM023), nguồn sai loại (RM024), bản ghi treo hay trùng (RM025/RM026).

`subject` của một yêu cầu là sha256 của các tệp triển khai và tệp test của ca máy (đường dẫn + sha256 từng tệp): đổi mã
hay test thì chứng cứ cũ không còn đúng subject. Tệp ghi nhận review không nằm trong subject (ký xong mới sửa nó được).
Chứng cứ review do người ký thêm bằng tay (`source: review`); `collect` chỉ ghi ca máy; `--machine-only` bỏ qua ca review."""

from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import importlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from types import TracebackType
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt

SCHEMA: Final = 1
DEFAULT_MAP: Final = "docs/ops/requirement-map.json"
KINDS: Final = ("máy", "thủ công", "máy+thủ công")
CHECK_TYPES: Final = ("machine", "review")
STATUSES: Final = ("passed", "failed", "skipped", "not_run", "timeout")
SOURCES: Final = ("machine", "review")
UNCONDITIONAL: Final = frozenset({"skip", "expectedFailure"})
CONDITIONAL: Final = frozenset({"skipIf", "skipUnless"})
DEPRECATED_PREFIX: Final = "Ngừng dùng"
DEFAULT_TIMEOUT: Final = 900

ExcInfo = tuple[type[BaseException], BaseException, TracebackType] | tuple[None, None, None]
Node = ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef


class MapError(ValueError):
    """Bản đồ (hay khung) không đọc được hoặc sai dạng."""


class EvidenceError(ValueError):
    """Tệp chứng cứ sai dạng."""


@dataclass(frozen=True)
class Check:
    id: str
    type: str
    path: str


@dataclass(frozen=True)
class Requirement:
    id: str
    kind: str
    implementation: tuple[str, ...]
    checks: tuple[Check, ...]


@dataclass(frozen=True)
class Problem:
    code: str
    requirement: str
    check: str
    message: str

    @property
    def text(self) -> str:
        who = f"{self.requirement} {self.check}" if self.check else self.requirement
        return f"{self.code} {who}: {self.message}"


@dataclass(frozen=True)
class Record:
    requirement: str
    check: str
    status: str
    source: str
    subject: str


@dataclass(frozen=True)
class Case:
    path: str
    scope: tuple[str, ...]


# --------------------------------------------------------------------------- đọc bản đồ và chứng cứ


def _shape(
    value: Any, what: str, keys: tuple[str, ...], err: type[ValueError], optional: tuple[str, ...] = ()
) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise err(f"{what} phải là object")
    if missing := [k for k in keys if k not in value]:
        raise err(f"{what} thiếu khoá {', '.join(missing)}")
    if extra := sorted(set(value) - set(keys) - set(optional)):
        raise err(f"{what} có khoá lạ {', '.join(map(str, extra))}")
    return value


def _text(value: Any, what: str, err: type[ValueError]) -> str:
    if not isinstance(value, str) or not value.strip():
        raise err(f"{what} phải là chuỗi không rỗng")
    return value


def _rel_path(value: Any, what: str) -> str:
    text = _text(value, what, MapError)
    pure = PurePosixPath(text)
    if pure.is_absolute() or ".." in pure.parts:
        raise MapError(f"{what} phải là đường dẫn tương đối trong repo: {text}")
    return text


def _list(value: Any, what: str) -> list[Any]:
    if not isinstance(value, list):
        raise MapError(f"{what} phải là danh sách")
    return value


def _version(doc: Mapping[str, Any], err: type[ValueError]) -> None:
    if type(doc["version"]) is not int or doc["version"] != SCHEMA:
        raise err(f"version phải là {SCHEMA}")


def _check(value: Any, where: str) -> Check:
    row = _shape(value, where, ("id", "type"), MapError, ("path",))
    kind = row["type"]
    if kind not in CHECK_TYPES:
        raise MapError(f"{where}: type phải thuộc {list(CHECK_TYPES)}")
    if (kind == "review") != ("path" in row):
        raise MapError(f"{where}: chỉ ca review có path, và ca review bắt buộc có path")
    path = _rel_path(row["path"], f"{where}.path") if kind == "review" else ""
    return Check(_text(row["id"], f"{where}.id", MapError), kind, path)


def _requirement(value: Any, where: str) -> Requirement:
    row = _shape(value, where, ("id", "evidence_kind", "implementation", "checks"), MapError)
    if row["evidence_kind"] not in KINDS:
        raise MapError(f"{where}: evidence_kind phải thuộc {list(KINDS)}")
    impl = tuple(
        _rel_path(p, f"{where}.implementation") for p in _list(row["implementation"], f"{where}.implementation")
    )
    checks = tuple(_check(c, f"{where}.checks[{i}]") for i, c in enumerate(_list(row["checks"], f"{where}.checks")))
    return Requirement(_text(row["id"], f"{where}.id", MapError), row["evidence_kind"], impl, checks)


def parse_map(doc: Any) -> tuple[Requirement, ...]:
    """Đọc bản đồ; sai dạng → `MapError`. ID trùng không phải lỗi dạng: `structure_problems` báo."""
    top = _shape(doc, "bản đồ", ("version", "requirements"), MapError)
    _version(top, MapError)
    rows = _list(top["requirements"], "requirements")
    return tuple(_requirement(row, f"requirements[{i}]") for i, row in enumerate(rows))


def parse_evidence(doc: Any) -> list[Record]:
    top = _shape(doc, "tệp chứng cứ", ("version", "records"), EvidenceError)
    _version(top, EvidenceError)
    if not isinstance(top["records"], list):
        raise EvidenceError("records phải là danh sách")
    return [_record(row, f"records[{i}]") for i, row in enumerate(top["records"])]


def _record(value: Any, where: str) -> Record:
    keys = ("requirement", "check", "status", "source", "subject")
    row = _shape(value, where, keys, EvidenceError)
    for key in keys:
        _text(row[key], f"{where}.{key}", EvidenceError)
    if row["status"] not in STATUSES:
        raise EvidenceError(f"{where}: status phải thuộc {list(STATUSES)}")
    if row["source"] not in SOURCES:
        raise EvidenceError(f"{where}: source phải thuộc {list(SOURCES)}")
    return Record(*(row[k] for k in keys))


def defined_ids(framework: Path) -> dict[str, xt.Item]:
    """ID → mục checklist thật, đọc bằng cùng bộ đọc của `xt.py validate`."""
    docs, errors = xt.load_docs(framework)
    if errors:
        raise MapError("khung không đọc được: " + "; ".join(errors[:3]))
    return {item.id: item for doc in docs for item in doc.items}


# --------------------------------------------------------------------------- tìm ca kiểm trong mã


def locate(repo: Path, check_id: str) -> Case | None:
    """Tệp test dài nhất khớp tiền tố của ID (`a.b.C.m` → `a/b.py` + `(C, m)`); ID có đoạn không phải định danh → None."""
    parts = check_id.split(".")
    if not all(p.isidentifier() for p in parts):
        return None
    for n in range(len(parts) - 1, 0, -1):
        rel = "/".join(parts[:n]) + ".py"
        if (repo / rel).is_file():
            return Case(rel, tuple(parts[n:]))
    return None


def _parse(repo: Path, case: Case) -> ast.Module | str:
    try:
        return ast.parse((repo / case.path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return f"không đọc được {case.path}"


def _walk(tree: ast.Module, case: Case) -> list[Node] | str:
    name, method = case.scope
    owner = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name), None)
    if owner is None:
        return f"không có lớp {name} trong {case.path}"
    func = next(
        (n for n in owner.body if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name == method), None
    )
    if func is None:
        return f"không có ca {name}.{method} trong {case.path}"
    if not method.startswith("test"):
        return f"{method} không phải ca test (tên phải bắt đầu bằng test)"
    return [owner, func]


def _load_case(repo: Path, check_id: str) -> list[Node] | str:
    """Chuỗi nút (lớp, ca) của ca máy, hoặc lý do không tìm thấy."""
    case = locate(repo, check_id)
    if case is None:
        return "không có tệp test khớp tiền tố của ID"
    if len(case.scope) != 2:
        return "ID phải có dạng module.Lớp.ca (unittest không chạy hàm trần)"
    tree = _parse(repo, case)
    return tree if isinstance(tree, str) else _walk(tree, case)


def _always_skips(deco: ast.expr) -> bool:
    """`skip`/`expectedFailure`, hoặc `skipIf(True)`/`skipUnless(False)` với điều kiện hằng; điều kiện theo môi trường
    (`skipIf(shutil.which("bash") is None)`) chưa kết luận được từ mã: chứng cứ chạy thật quyết định."""
    if not isinstance(deco, ast.Call):
        return ast.unparse(deco).rsplit(".", 1)[-1] in UNCONDITIONAL
    name = ast.unparse(deco.func).rsplit(".", 1)[-1]
    if name in UNCONDITIONAL:
        return True
    cond = deco.args[0] if deco.args else None
    if name not in CONDITIONAL or not isinstance(cond, ast.Constant):
        return False
    return bool(cond.value) == (name == "skipIf")


def _skips(node: Node) -> bool:
    return any(_always_skips(deco) for deco in node.decorator_list)


# --------------------------------------------------------------------------- kiểm cấu trúc


def _id_problems(req: Requirement, defined: Mapping[str, xt.Item]) -> list[Problem]:
    item = defined.get(req.id)
    if item is None:
        return [Problem("RM002", req.id, "", "không có dòng định nghĩa trong framework/ (ID treo)")]
    if item.level == "MAY" and item.text.lstrip("*( ").startswith(DEPRECATED_PREFIX):
        return [Problem("RM003", req.id, "", "ID đã ngừng dùng, không còn là yêu cầu")]
    return []


def _impl_problems(repo: Path, req: Requirement) -> list[Problem]:
    if not req.implementation:
        return [Problem("RM004", req.id, "", "không khai mã triển khai")]
    return [
        Problem("RM005", req.id, "", f"mã triển khai không phải tệp: {path}")
        for path in req.implementation
        if not (repo / path).is_file()
    ]


def _machine_problems(repo: Path, req: Requirement, check: Check) -> list[Problem]:
    loaded = _load_case(repo, check.id)
    if isinstance(loaded, str):
        return [Problem("RM008", req.id, check.id, loaded)]
    if any(_skips(node) for node in loaded):
        return [Problem("RM009", req.id, check.id, "ca bị skip/expectedFailure trong mã, không chứng minh gì")]
    return []


def _check_problems(repo: Path, req: Requirement) -> list[Problem]:
    if not req.checks:
        return [Problem("RM006", req.id, "", "không có ca kiểm nào")]
    out: list[Problem] = []
    for i, check in enumerate(req.checks):
        if any(prev.id == check.id for prev in req.checks[:i]):
            out.append(Problem("RM007", req.id, check.id, "ca kiểm lặp trong cùng yêu cầu"))
        elif check.type == "machine":
            out += _machine_problems(repo, req, check)
        elif not (repo / check.path).is_file():
            out.append(Problem("RM010", req.id, check.id, f"đường dẫn review không phải tệp: {check.path}"))
    return out


def _kind_problems(req: Requirement) -> list[Problem]:
    if not req.checks:
        return []
    machine = any(c.type == "machine" for c in req.checks)
    review = any(c.type == "review" for c in req.checks)
    out: list[Problem] = []
    if req.kind != "thủ công" and not machine:
        out.append(Problem("RM011", req.id, "", f"khai `{req.kind}` nhưng không có ca máy: review không thay kiểm máy"))
    if req.kind != "máy" and not review:
        out.append(
            Problem("RM012", req.id, "", f"khai `{req.kind}` nhưng không có ca review: kiểm máy không thay người ký")
        )
    return out


def structure_problems(repo: Path, reqs: Sequence[Requirement], defined: Mapping[str, xt.Item]) -> list[Problem]:
    """Mọi lỗi cấu trúc của bản đồ, theo thứ tự yêu cầu; rỗng = sạch."""
    out: list[Problem] = []
    for i, req in enumerate(reqs):
        if any(prev.id == req.id for prev in reqs[:i]):
            out.append(Problem("RM001", req.id, "", "ID yêu cầu lặp trong bản đồ"))
        out += _id_problems(req, defined) + _impl_problems(repo, req) + _check_problems(repo, req) + _kind_problems(req)
    return out


# --------------------------------------------------------------------------- subject và chứng cứ


def _file_digest(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return "absent"


def subject_of(repo: Path, req: Requirement) -> str:
    """sha256 của (đường dẫn, sha256 tệp) của mã triển khai và tệp test các ca máy; tệp vắng có dấu `absent`."""
    tests = (case.path for c in req.checks if c.type == "machine" and (case := locate(repo, c.id)) is not None)
    digest = hashlib.sha256()
    for path in sorted({*req.implementation, *tests}):
        digest.update(f"{path}\0{_file_digest(repo / path)}\n".encode())
    return digest.hexdigest()


def _evidence_for(req: Requirement, check: Check, rec: Record | None, subject: str) -> list[Problem]:
    if rec is None:
        what = "ca không chạy" if check.type == "machine" else "chưa có chứng cứ review"
        return [Problem("RM021", req.id, check.id, f"không có bản ghi chứng cứ ({what})")]
    out: list[Problem] = []
    if rec.status != "passed":
        out.append(Problem("RM022", req.id, check.id, f"trạng thái {rec.status}, không phải passed"))
    if rec.subject != subject:
        out.append(Problem("RM023", req.id, check.id, "chứng cứ cũ: subject lệch mã triển khai/test hiện tại"))
    if rec.source != ("review" if check.type == "review" else "machine"):
        why = (
            "chứng cứ review không thay được kiểm máy"
            if check.type == "machine"
            else "kết quả chạy máy không thay được chứng cứ review của người"
        )
        out.append(Problem("RM024", req.id, check.id, f"nguồn {rec.source} sai loại ca {check.type}: {why}"))
    return out


def _index(
    records: Sequence[Record], reqs: Sequence[Requirement]
) -> tuple[dict[tuple[str, str], Record], list[Problem]]:
    known = {(r.id, c.id) for r in reqs for c in r.checks}
    by_key: dict[tuple[str, str], Record] = {}
    out: list[Problem] = []
    for rec in records:
        key = (rec.requirement, rec.check)
        if key not in known:
            out.append(Problem("RM025", rec.requirement, rec.check, "bản ghi chứng cứ treo: không có trong bản đồ"))
        elif key in by_key:
            out.append(Problem("RM026", rec.requirement, rec.check, "bản ghi chứng cứ lặp"))
        else:
            by_key[key] = rec
    return by_key, out


def evidence_problems(repo: Path, reqs: Sequence[Requirement], doc: Any, machine_only: bool = False) -> list[Problem]:
    """Đối chiếu chứng cứ với bản đồ; tệp chứng cứ sai dạng → `EvidenceError`."""
    by_key, out = _index(parse_evidence(doc), reqs)
    for req in reqs:
        subject = subject_of(repo, req)
        for check in req.checks:
            if not (machine_only and check.type == "review"):
                out += _evidence_for(req, check, by_key.get((req.id, check.id)), subject)
    return out


# --------------------------------------------------------------------------- chạy ca


class _Recorder(unittest.TestResult):
    """Ghi trạng thái từng ca; `failed` dính (lỗi ở subtest hay tearDown không bị `passed` ghi đè)."""

    def __init__(self) -> None:
        super().__init__()
        self.status: dict[str, str] = {}

    def _set(self, test: unittest.TestCase, status: str) -> None:
        if self.status.get(test.id()) != "failed":
            self.status[test.id()] = status

    def addSuccess(self, test: unittest.TestCase) -> None:
        self._set(test, "passed")

    def addFailure(self, test: unittest.TestCase, err: ExcInfo) -> None:
        super().addFailure(test, err)
        self._set(test, "failed")

    def addError(self, test: unittest.TestCase, err: ExcInfo) -> None:
        super().addError(test, err)
        self._set(test, "failed")

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        self._set(test, "skipped")

    def addExpectedFailure(self, test: unittest.TestCase, err: ExcInfo) -> None:
        super().addExpectedFailure(test, err)
        self._set(test, "skipped")

    def addUnexpectedSuccess(self, test: unittest.TestCase) -> None:
        super().addUnexpectedSuccess(test)
        self._set(test, "failed")

    def addSubTest(self, test: unittest.TestCase, subtest: unittest.TestCase, err: ExcInfo | None) -> None:
        super().addSubTest(test, subtest, err)
        if err is not None:
            self._set(test, "failed")


def run_cases(repo: Path, ids: Sequence[str]) -> dict[str, str]:
    """Chạy các ca trong tiến trình này (gốc repo ở `sys.path`); ca không chạy tới được = `not_run`."""
    if not ids:
        return {}
    sys.path.insert(0, str(repo))
    importlib.invalidate_caches()
    recorder = _Recorder()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromNames(list(ids))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            suite.run(recorder)
    finally:
        sys.path.remove(str(repo))
    return {i: recorder.status.get(i, "not_run") for i in ids}


def _read_statuses(path: Path, ids: Sequence[str]) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = None
    got = data if isinstance(data, dict) else {}
    return {i: got[i] if got.get(i) in STATUSES else "not_run" for i in ids}


def _run_subprocess(repo: Path, ids: Sequence[str], timeout: int) -> dict[str, str]:
    """Một tiến trình con cho mọi ca (test nặng hay làm bẩn tiến trình); hết giờ → `timeout`, hỏng → `not_run`."""
    if not ids:
        return {}
    with tempfile.TemporaryDirectory(prefix="xt-reqmap-") as tmp:
        result = Path(tmp) / "result.json"
        cmd = [sys.executable, "-I", str(Path(__file__).resolve()), "run-cases", "--repo", str(repo)]
        cmd += ["--result", str(result), *ids]
        try:
            done = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            return {i: "timeout" for i in ids}
        return _read_statuses(result, ids) if done.returncode == 0 else {i: "not_run" for i in ids}


def collect(repo: Path, reqs: Sequence[Requirement], timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    """Chạy mọi ca máy tìm thấy trong mã và trả tệp chứng cứ; ca máy không tìm thấy ghi `not_run` (không chạy giả)."""
    machine = [(r, c) for r in reqs for c in r.checks if c.type == "machine"]
    runnable = sorted({c.id for _, c in machine if not isinstance(_load_case(repo, c.id), str)})
    statuses = _run_subprocess(repo, runnable, timeout)
    records = [
        {
            "requirement": r.id,
            "check": c.id,
            "status": statuses.get(c.id, "not_run"),
            "source": "machine",
            "subject": subject_of(repo, r),
        }
        for r, c in machine
    ]
    return {"version": SCHEMA, "records": records}


# --------------------------------------------------------------------------- CLI


def _load_map(path: Path) -> tuple[Requirement, ...]:
    return parse_map(json.loads(path.read_text(encoding="utf-8")))


def _cmd_check(args: argparse.Namespace, repo: Path, reqs: tuple[Requirement, ...]) -> int:
    problems = structure_problems(repo, reqs, defined_ids(repo / "framework"))
    if args.evidence:
        doc = json.loads(args.evidence.read_text(encoding="utf-8"))
        problems += evidence_problems(repo, reqs, doc, args.machine_only)
    checks = sum(len(r.checks) for r in reqs)
    print(f"Bản đồ yêu cầu: {len(reqs)} yêu cầu, {checks} ca kiểm, {len(problems)} vấn đề")
    for problem in problems:
        print(problem.text)
    return 1 if problems else 0


def _cmd_collect(args: argparse.Namespace, repo: Path, reqs: tuple[Requirement, ...]) -> int:
    text = json.dumps(collect(repo, reqs, args.timeout), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="xt_eng.requirement_map", description="Bản đồ yêu cầu → ca kiểm → chứng cứ (T-5421)."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, text in (
        ("check", "kiểm cấu trúc bản đồ (và chứng cứ nếu có)"),
        ("collect", "chạy ca máy, ghi chứng cứ"),
    ):
        p = sub.add_parser(name, help=text)
        p.add_argument("--repo", type=Path, default=Path.cwd())
        p.add_argument("--map", type=Path, help=f"bản đồ (mặc định <repo>/{DEFAULT_MAP})")
        if name == "check":
            p.add_argument("--evidence", type=Path, help="tệp chứng cứ cần đối chiếu")
            p.add_argument("--machine-only", action="store_true", help="bỏ qua ca review khi đối chiếu chứng cứ")
        else:
            p.add_argument("--out", type=Path, help="ghi tệp chứng cứ (mặc định in ra stdout)")
            p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="giây cho toàn bộ ca máy")
    run = sub.add_parser("run-cases", help="nội bộ: chạy ca trong tiến trình này, ghi kết quả ra tệp")
    run.add_argument("--repo", type=Path, required=True)
    run.add_argument("--result", type=Path, required=True)
    run.add_argument("ids", nargs="*")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.cmd == "run-cases":
        args.result.write_text(json.dumps(run_cases(args.repo.resolve(), args.ids)), encoding="utf-8")
        return 0
    repo = args.repo.resolve()
    try:
        reqs = _load_map(args.map or repo / DEFAULT_MAP)
        return (_cmd_check if args.cmd == "check" else _cmd_collect)(args, repo, reqs)
    except (OSError, ValueError) as exc:
        detail = str(exc) if isinstance(exc, MapError | EvidenceError) else type(exc).__name__
        print(f"LỖI: không đọc được bản đồ hay chứng cứ ({detail})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
