"""Áp dụng phản hồi (`xt.py feedback`) cho lỗi lịch sử đã sửa: bản ghi enforcement có kiểm chứng (T-5422, LOOP-FB-006).
Chỉ stdlib, chỉ dùng trong repo khung. Không import `xt.py` (ranh giới B-ENTRY): hàm che dữ liệu `redact` do `xt.py`
truyền vào, nên mô-đun này không có bộ che thứ hai.

Báo cáo (`docs/ops/ENFORCEMENT-REPORT.md`) gồm các khối `## ENF-NNN · <ID sổ audit>` rồi các dòng `- Nhãn: giá trị`
(một dòng mỗi trường, đúng thứ tự `FIELDS`, dạng chính tắc của `render_record`). Mỗi khối ghi một lỗi lịch sử đã sửa:
triệu chứng, nguyên nhân, lớp chịu trách nhiệm, regression, đối chứng (ca hợp lệ không bị chặn oan), cách gỡ bản sửa và
bằng chứng (lệnh + exit code).

`check` kiểm cấu trúc, không chạy test: thiếu trường hay khối (FE001, FE002), trùng (FE003), lớp/loại lạ (FE004), hàng sổ
không phải 🔴/🟠 `đã sửa` hay lệch mức (FE005), ID test không tìm thấy (FE006), regression trùng đối chứng hay test bị
`skip`/`expectedFailure` (FE007), bằng chứng thiếu lệnh/exit hay không nhắc cả hai test (FE008), dữ liệu chưa qua `redact`
(FE009), cách gỡ bản sửa sai dạng hay không khớp đúng một chỗ (FE010), quá ít lớp (FE011), khối không đúng dạng chính tắc
(FE012). `run` chạy regression + đối chứng thật (FE021, FE023). `revert` sao chép cây vào thư mục tạm, gỡ bản sửa theo
`Gỡ sửa` rồi chạy lại: regression phải đỏ do assertion, đối chứng phải còn xanh (FE022, FE023); lỗi dựng bản sao tạm (hết chỗ, tệp không đọc được, đích thoát khỏi thư mục tạm) là FE024."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Final

Redact = Callable[[str], str]

DEFAULT_REPORT: Final = "docs/ops/ENFORCEMENT-REPORT.md"
LEDGER: Final = "docs/ops/AUDIT-STATUS.md"
LEDGER_OLD: Final = "docs/ops/AUDIT-STATUS-ARCHIVE.md"  # dòng `đã sửa` cũ dời sang đây (T-3651)
FIELDS: Final = (
    ("ledger", "Sổ"),
    ("level", "Mức"),
    ("layer", "Lớp"),
    ("kind", "Loại"),
    ("symptom", "Triệu chứng"),
    ("cause", "Nguyên nhân"),
    ("regression", "Regression"),
    ("control", "Đối chứng"),
    ("revert", "Gỡ sửa"),
    ("evidence", "Bằng chứng"),
    ("reason", "Lý do chọn"),
)
LABELS: Final = {label: key for key, label in FIELDS}
LAYERS: Final = ("static-check", "hook", "merge", "ci", "loop")
KINDS: Final = ("cong-cu", "hook-chan-nham", "hook-lot", "muc-sai", "tai-lieu")  # tập con của `xt.FEEDBACK_KINDS`
LEVELS: Final = ("🔴", "🟠")
FIXED: Final = "đã sửa"
MIN_RECORDS: Final = 5
MIN_LAYERS: Final = 4
TIMEOUT: Final = 600
WORKERS: Final = 4
SKIPS: Final = frozenset(("skip", "expectedFailure"))
HEAD_RE: Final = re.compile(r"^## (ENF-\d{3}) · (\S+)$")
LINE_RE: Final = re.compile(r"^- ([^:]+): (.*)$")
LEDGER_RE: Final = re.compile(r"^\| (AUD-[A-Z0-9]+-\d+) \| (\S+) \| ([^|]+?) \|", re.M)
EVIDENCE_RE: Final = re.compile(r"`([^`]+)` → exit (\d+)")
RESULT_RE: Final = re.compile(r"^(FAIL|ERROR): (.+)$", re.M)
NOT_GREEN_RE: Final = re.compile(r"skipped=|expected failures=|unexpected successes=")
COPY_ALWAYS: Final = "tests"
SKIP_COPY: Final = frozenset((".git", "node_modules"))


@dataclass(frozen=True)
class Finding:
    code: str
    record: str
    message: str


@dataclass(frozen=True)
class Record:
    id: str
    heading_ledger: str
    fields: dict[str, str]
    block: str


@dataclass(frozen=True)
class Outcome:
    code: int
    output: str
    timed_out: bool


def one_line(text: str) -> str:
    return " ".join(text.splitlines())


def render_record(rec_id: str, fields: dict[str, str], redact: Redact) -> str:
    """Dạng chính tắc của một khối: mọi trường gộp một dòng và qua `redact` trước khi lưu (LOOP-FB-003)."""
    head = f"## {rec_id} · {redact(one_line(fields.get('ledger', '')))}"
    lines = [f"- {label}: {redact(one_line(fields[key]))}" for key, label in FIELDS if fields.get(key)]
    return "\n".join([head, "", *lines])


def parse_report(text: str) -> list[Record]:
    """Các khối `## ENF-NNN · <sổ>` theo thứ tự xuất hiện; một tiêu đề `## ` khác kết thúc khối."""
    heads: list[tuple[str, str]] = []
    bodies: list[list[str]] = []
    open_block = False
    for line in text.splitlines():
        head = HEAD_RE.match(line)
        if head:
            heads.append((head[1], head[2]))
            bodies.append([line])
            open_block = True
        elif line.startswith("## "):
            open_block = False
        elif open_block:
            bodies[-1].append(line)
    return [_record(h, lines) for h, lines in zip(heads, bodies, strict=True)]


def _record(head: tuple[str, str], lines: list[str]) -> Record:
    fields: dict[str, str] = {}
    for line in lines[1:]:
        found = LINE_RE.match(line)
        if found and found[1] in LABELS:
            fields[LABELS[found[1]]] = found[2]
    return Record(head[0], head[1], fields, "\n".join(lines).rstrip())


def read_ledger(root: Path) -> dict[str, tuple[str, str]]:
    """Hàng sổ audit → `{ID: (mức, trạng thái)}`; thiếu tệp thì rỗng (mọi hàng sẽ báo FE005)."""
    try:
        text = (root / LEDGER).read_text(encoding="utf-8")
        old = root / LEDGER_OLD
        text += "\n" + old.read_text(encoding="utf-8") if old.is_file() else ""
    except OSError:
        return {}
    return {m[1]: (m[2], m[3]) for m in LEDGER_RE.finditer(text)}


def _decorator_name(node: ast.expr) -> str:
    target = node.func if isinstance(node, ast.Call) else node
    if isinstance(target, ast.Attribute):
        return target.attr
    return target.id if isinstance(target, ast.Name) else ""


def _skipped(node: ast.ClassDef | ast.FunctionDef) -> bool:
    return any(_decorator_name(d) in SKIPS for d in node.decorator_list)


def resolve_test(root: Path, test_id: str) -> Finding | None:
    """None nếu `module.Lớp.ca` có thật trong tệp test (module là đường dẫn tính từ gốc repo) và không bị skip/xfail
    tĩnh; ngược lại FE006 (không tìm thấy) hay FE007 (skip/expectedFailure), trường `record` để trống."""
    parts = test_id.split(".")
    if len(parts) < 3 or not all(p.isidentifier() for p in parts):
        return Finding("FE006", "", f"{test_id!r}: không đúng dạng module.Lớp.ca")
    path = root.joinpath(*parts[:-2]).with_suffix(".py")
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return Finding("FE006", "", f"{test_id}: không đọc được {path.relative_to(root).as_posix()}")
    cls = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == parts[-2]), None)
    body = cls.body if cls else []
    case = next((n for n in body if isinstance(n, ast.FunctionDef) and n.name == parts[-1]), None)
    if cls is None or case is None:
        return Finding("FE006", "", f"{test_id}: không có lớp hay ca này trong tệp test")
    if _skipped(cls) or _skipped(case):
        return Finding("FE007", "", f"{test_id}: bị skip/expectedFailure trong mã")
    return None


def parse_revert(raw: str) -> tuple[str, str, str] | None:
    """`["đường dẫn", "đoạn cũ", "đoạn thay"]` (JSON một dòng); sai dạng, đường dẫn tuyệt đối/có `..` hay không đổi gì → None."""
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not (isinstance(data, list) and len(data) == 3 and all(isinstance(x, str) for x in data)):
        return None
    path = PurePosixPath(data[0])
    if not data[0] or path.is_absolute() or ".." in path.parts or path.parts[0] in SKIP_COPY:
        return None
    if not data[1] or data[1] == data[2]:
        return None
    return data[0], data[1], data[2]


def _missing(rec: Record) -> list[Finding]:
    found = [Finding("FE002", rec.id, f"thiếu trường {label}") for key, label in FIELDS if not rec.fields.get(key)]
    if rec.fields.get("ledger") and rec.fields["ledger"] != rec.heading_ledger:
        found.append(Finding("FE002", rec.id, "ID sổ ở tiêu đề khác dòng Sổ"))
    return found


def _closed_sets(rec: Record) -> list[Finding]:
    found = []
    for key, allowed in (("layer", LAYERS), ("kind", KINDS)):
        if rec.fields.get(key) and rec.fields[key] not in allowed:
            found.append(Finding("FE004", rec.id, f"{key} {rec.fields[key]!r} ngoài {', '.join(allowed)}"))
    return found


def _ledger_row(rec: Record, ledger: dict[str, tuple[str, str]]) -> list[Finding]:
    row = ledger.get(rec.heading_ledger)
    if row is None:
        return [Finding("FE005", rec.id, f"{rec.heading_ledger} không có hàng trong {LEDGER}")]
    found = []
    if row[0] not in LEVELS or row[1] != FIXED:
        found.append(Finding("FE005", rec.id, f"{rec.heading_ledger} là {row[0]} {row[1]!r}, cần 🔴/🟠 {FIXED!r}"))
    if rec.fields.get("level") and rec.fields["level"] != row[0]:
        found.append(Finding("FE005", rec.id, f"Mức {rec.fields['level']} lệch sổ ({row[0]})"))
    return found


def _tests(root: Path, rec: Record) -> list[Finding]:
    reg, ctl = rec.fields.get("regression", ""), rec.fields.get("control", "")
    found = []
    for test in filter(None, (reg, ctl)):
        if bad := resolve_test(root, test):
            found.append(Finding(bad.code, rec.id, bad.message))
    if reg and reg == ctl:
        found.append(Finding("FE007", rec.id, "regression và đối chứng là cùng một test"))
    return found


def _evidence(rec: Record) -> list[Finding]:
    reg, ctl = rec.fields.get("regression", ""), rec.fields.get("control", "")
    entries = EVIDENCE_RE.findall(rec.fields.get("evidence", ""))
    green = any(code == "0" and reg in cmd and ctl in cmd for cmd, code in entries)
    red = any(code == "0" and "feedback enforce revert" in cmd for cmd, code in entries)
    if not entries:
        return [Finding("FE008", rec.id, "bằng chứng cần dạng `lệnh` → exit N")]
    if not (green and red):
        return [
            Finding(
                "FE008", rec.id, "cần một lệnh exit 0 chạy cả regression và đối chứng, và một `feedback enforce revert`"
            )
        ]
    return []


def _revert_spec(root: Path, rec: Record) -> list[Finding]:
    raw = rec.fields.get("revert", "")
    if not raw:
        return []
    spec = parse_revert(raw)
    if spec is None:
        return [Finding("FE010", rec.id, 'Gỡ sửa cần JSON ["đường dẫn", "đoạn cũ", "đoạn thay"] hợp lệ')]
    try:
        count = (root / spec[0]).read_text(encoding="utf-8").count(spec[1])
    except OSError:
        return [Finding("FE010", rec.id, f"Gỡ sửa: không đọc được {spec[0]}")]
    return (
        [] if count == 1 else [Finding("FE010", rec.id, f"đoạn cũ xuất hiện {count} lần trong {spec[0]}, cần đúng 1")]
    )


def _hygiene(rec: Record, redact: Redact) -> list[Finding]:
    found = []
    if any(redact(line) != line for line in rec.block.splitlines()):
        found.append(
            Finding("FE009", rec.id, "còn dữ liệu chưa che (bí mật hay đường dẫn home): chạy lại qua render_record")
        )
    if render_record(rec.id, rec.fields, redact) != rec.block:
        found.append(Finding("FE012", rec.id, "khối không đúng dạng chính tắc (thứ tự, dòng thừa hay nhiều dòng)"))
    return found


def check_record(root: Path, rec: Record, ledger: dict[str, tuple[str, str]], redact: Redact) -> list[Finding]:
    return [
        *_missing(rec),
        *_closed_sets(rec),
        *_ledger_row(rec, ledger),
        *_tests(root, rec),
        *_evidence(rec),
        *_revert_spec(root, rec),
        *_hygiene(rec, redact),
    ]


def _duplicates(records: Sequence[Record]) -> list[Finding]:
    found = []
    for i, rec in enumerate(records):
        before = records[:i]
        if any(r.id == rec.id for r in before):
            found.append(Finding("FE003", rec.id, "ID khối trùng khối trước"))
        if any(r.heading_ledger == rec.heading_ledger for r in before):
            found.append(Finding("FE003", rec.id, f"{rec.heading_ledger} đã có khối khác"))
    return found


def _coverage(records: Sequence[Record]) -> list[Finding]:
    found = []
    if len(records) < MIN_RECORDS:
        found.append(Finding("FE001", "", f"chỉ {len(records)} bản ghi, cần ≥ {MIN_RECORDS}"))
    layers = {r.fields.get("layer") for r in records if r.fields.get("layer") in LAYERS}
    if len(layers) < MIN_LAYERS:
        found.append(Finding("FE011", "", f"chỉ {len(layers)} lớp khác nhau, cần ≥ {MIN_LAYERS}"))
    return found


def check_report(root: Path, text: str, redact: Redact) -> list[Finding]:
    records = parse_report(text)
    ledger = read_ledger(root)
    found = [*_coverage(records), *_duplicates(records)]
    for rec in records:
        found += check_record(root, rec, ledger, redact)
    return found


def run_unittest(cwd: Path, ids: Sequence[str], timeout: int = TIMEOUT) -> Outcome:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(
            [sys.executable, "-m", "unittest", *ids],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return Outcome(-1, "", True)
    return Outcome(done.returncode, done.stderr + done.stdout, False)


def _tail(output: str, redact: Redact, n: int = 12) -> str:
    return " | ".join(redact(output).strip().splitlines()[-n:])


def run_green(root: Path, rec: Record, redact: Redact, timeout: int = TIMEOUT) -> list[Finding]:
    """Regression và đối chứng phải chạy thật và xanh, không có ca bị skip/xfail lúc chạy."""
    out = run_unittest(root, [rec.fields["regression"], rec.fields["control"]], timeout)
    if out.timed_out:
        return [Finding("FE023", rec.id, f"quá {timeout}s")]
    if out.code != 0:
        return [Finding("FE021", rec.id, f"exit {out.code}: {_tail(out.output, redact)}")]
    if NOT_GREEN_RE.search(out.output):
        return [Finding("FE021", rec.id, "có ca bị skip/expectedFailure lúc chạy, không phải bằng chứng xanh")]
    return []


def _fill_level(src: Path, dst: Path, skip: frozenset[str]) -> None:
    """Tệp thường được chép thật (AUD-HAR-1046): Python giải liên kết khi tính `sys.path[0]` và `__file__`, nên script
    anh em là liên kết sẽ nạp mã gốc chưa gỡ sửa. Thư mục con và liên kết sẵn có vẫn là liên kết về bản gốc."""
    for entry in src.iterdir():
        if entry.name in skip:
            continue
        if entry.is_file() and not entry.is_symlink():
            shutil.copy2(entry, dst / entry.name)
        else:
            (dst / entry.name).symlink_to(entry)


def _clone(root: Path, dest: Path, target: PurePosixPath) -> None:
    """Cây thử (AUD-HAR-1038): `tests` được chép cả cây; mỗi thư mục dọc đường tới tệp đích `target` (gồm cấp gốc) là
    thư mục thật có tệp thường chép thật, thư mục con là liên kết về bản gốc (trừ `.git`). Không chép thư mục con nào
    ngoài đường đi (vd `.claude/worktrees`). Lỗi I/O ném ra cho người gọi (`OSError`, gồm `shutil.Error`)."""
    shutil.copytree(root / COPY_ALWAYS, dest / COPY_ALWAYS, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    walk = target.parts if target.parts[0] != COPY_ALWAYS else ()  # đích trong `tests` đã nằm trong bản chép
    src, dst, skip = root, dest, SKIP_COPY | {COPY_ALWAYS}
    for part in walk[:-1]:
        _fill_level(src, dst, skip | {part})
        src, dst, skip = src / part, dst / part, frozenset()
        dst.mkdir()
    _fill_level(src, dst, skip | set(walk[-1:]))
    for name in walk[-1:]:
        shutil.copy2(src / name, dst / name)


def _write_reverted(root: Path, dest: Path, spec: tuple[str, str, str]) -> None:
    """Dựng cây thử rồi ghi bản đã gỡ sửa; đích phải nằm trong `dest` sau khi giải liên kết (AUD-HAR-1040), không thì
    `ValueError`. Gỡ liên kết trước khi ghi để không bao giờ ghi xuyên về bản gốc."""
    path, old, new = spec
    _clone(root, dest, PurePosixPath(path))
    target = dest / path
    if not target.resolve().is_relative_to(dest.resolve()):
        raise ValueError("đường dẫn đích thoát ra ngoài thư mục tạm")
    changed = target.read_text(encoding="utf-8").replace(old, new)
    target.unlink()
    target.write_text(changed, encoding="utf-8")


def _revert_verdict(rec: Record, output: str, redact: Redact) -> list[Finding]:
    """Regression phải đỏ do assertion; mọi kết quả đỏ khác (đối chứng, `setUpClass`, lỗi import) làm đối chứng hỏng."""
    reg = rec.fields["regression"]
    results = RESULT_RE.findall(output)
    red = [desc for kind, desc in results if kind == "FAIL" and f"({reg})" in desc]
    if not red:
        return [Finding("FE022", rec.id, f"gỡ sửa mà regression không đỏ do assertion: {_tail(output, redact)}")]
    if len(results) > len(red):
        return [Finding("FE022", rec.id, "gỡ sửa làm đối chứng đỏ: đối chứng không tách được ca hợp lệ")]
    return []


def run_revert(root: Path, rec: Record, redact: Redact, timeout: int = TIMEOUT) -> list[Finding]:
    """Gỡ bản sửa trong bản sao tạm: regression phải đỏ do assertion (`FAIL`), đối chứng không được đỏ."""
    spec = parse_revert(rec.fields["revert"])
    if spec is None:
        return [Finding("FE010", rec.id, "Gỡ sửa sai dạng")]
    with tempfile.TemporaryDirectory(prefix="xt-enf-") as tmp:
        try:
            _write_reverted(root, Path(tmp), spec)
        except (OSError, ValueError) as exc:  # `shutil.Error` là con của `OSError`; ValueError gồm UnicodeDecodeError
            return [Finding("FE024", rec.id, redact(f"không dựng được bản sao tạm: {one_line(str(exc))}"))]
        out = run_unittest(Path(tmp), [rec.fields["regression"], rec.fields["control"]], timeout)
    if out.timed_out:
        return [Finding("FE023", rec.id, f"quá {timeout}s")]
    return _revert_verdict(rec, out.output, redact)


def _select(records: Sequence[Record], only: Sequence[str]) -> list[Record]:
    return [r for r in records if not only or r.id in only]


def _unknown_only(records: Sequence[Record], only: Sequence[str]) -> list[str]:
    known = {r.id for r in records}
    return [i for i in only if i not in known]


def _emit(findings: Sequence[Finding], total: int, as_json: bool, mode: str) -> int:
    if as_json:
        data = [{"code": f.code, "record": f.record, "message": f.message} for f in findings]
        print(json.dumps({"mode": mode, "records": total, "ok": not findings, "findings": data}, ensure_ascii=False))
    else:
        for f in findings:
            print(f"✗ [{f.code}] {f.record or '-'}: {f.message}")
        print(f"{'✗' if findings else '✓'} enforcement {mode}: {total} bản ghi, {len(findings)} lỗi")
    return 1 if findings else 0


def cli(root: Path, report: str, mode: str, as_json: bool, redact: Redact, only: Sequence[str] = ()) -> int:
    """`mode`: `check` (cấu trúc), `run` (kèm chạy regression + đối chứng), `revert` (kèm gỡ bản sửa). 0 sạch, 1 có lỗi,
    2 không đọc được báo cáo hay `--only` lạ."""
    try:
        text = (root / report).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"✗ không đọc được {report}: {exc.strerror}", file=sys.stderr)
        return 2
    records = parse_report(text)
    if bad := _unknown_only(records, only):
        print(f"✗ --only: không có {', '.join(bad)} trong báo cáo", file=sys.stderr)
        return 2
    findings = check_report(root, text, redact)
    if findings or mode == "check":
        return _emit(findings, len(records), as_json, mode)
    step = run_green if mode == "run" else run_revert
    chosen = _select(records, only)
    with ThreadPoolExecutor(max_workers=min(WORKERS, len(chosen) or 1)) as pool:
        results = list(pool.map(lambda r: step(root, r, redact), chosen))
    return _emit([f for part in results for f in part], len(records), as_json, mode)
