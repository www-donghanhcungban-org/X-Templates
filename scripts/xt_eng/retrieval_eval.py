"""Bộ chấm truy xuất mã ngoại tuyến của XCE (T-5512; D-806, D-807). Chỉ stdlib, chỉ dùng trong repo khung; không gọi mô hình,
mạng hay API (0 USD). Giao ước: `docs/specs/SPEC-context-retrieval.md`.

1. `manifest`: dựng bộ dữ liệu 24 task lịch sử (8 sửa, 8 review, 8 CI triage) từ lịch sử first-parent tới `--upto`, ghi hai
   tệp tách nhau: `tasks.json` là đầu vào duy nhất của bộ truy xuất (snapshot, query, nhóm, tập) và `labels.json` chứa nhãn
   any/full suy tất định từ diff sau sửa cùng caller/test ngoài diff, kèm provenance. Không ghi đè tệp khác nội dung.
2. `baseline`: chạy A0 (`context --symbols` trên snapshot) và A1 (tìm lexical rồi đọc tệp) ở budget 2k/8k/16k token ước
   tính; chấm recall-any, recall-full, precision byte, số task đủ block; macro theo task và lớp, có tử/mẫu. Mẫu số 0 hay task
   thiếu nhãn ghi `chưa đo`, không bao giờ 0 giả.
3. `check`: kiểm bộ dữ liệu (task thiếu nhãn, khoá lạ, lộ diff tương lai, snapshot không phải cha, nhãn trỏ ra ngoài
   snapshot hay lệch nguồn, truy vấn không có ở snapshot) và `baseline.json` khớp bản máy sinh.

Dữ liệu không chép nội dung tệp mã: chỉ SHA, đường dẫn tương đối, định danh symbol, khoảng byte/dòng và sha256. Không in đường
dẫn tuyệt đối. Tất định: cùng repo và `--upto` cho cùng tệp."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, TypeGuard

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt
import xt_guard_profile as gp

from xt_eng import baseline as bl
from xt_eng import cost_baseline as cb
from xt_eng import paired_bench as pb

Doc = dict[str, Any]
SCHEMA: Final = 1
TASK: Final = "T-5512"
SEED: Final = "T-5512/D-807"
BUDGETS: Final = (2000, 8000, 16000)
BYTES_PER_TOKEN: Final = 4
CLASSES: Final = ("fix", "review", "ci")
QUOTA: Final = {"fix": 8, "review": 8, "ci": 8}
LETTER: Final = {"fix": "F", "review": "R", "ci": "C"}
SPLITS: Final = ("tune", "eval")
FILE_CAP: Final = 6  # tối đa số task cùng tệp chính, để tệp lớn không chiếm hết bộ dữ liệu
MAX_SRC_FILES: Final = 3
MAX_CHANGED: Final = 300
MAX_FULL: Final = 12
REF_CAP: Final = 3
MAX_TESTS: Final = 10
SCOPE: Final = ("scripts/", ".claude/hooks/", "tests/")
REGULAR: Final = frozenset({"100644", "100755"})
SECRET_RE: Final = re.compile(r"(?i)(secret|credential|passw|^\.env|\.pem$|\.key$)")
PLAN_RE: Final = re.compile(r"(^|/)PLAN[^/]*\.md$")
HUNK_RE: Final = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
WORD_RE: Final = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
CAMEL_RE: Final = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+")
STOP: Final = frozenset(
    "the and for with from into that this then none true false self return import class async await def "
    "files gate python python3 unittest tests test scripts check docs autopilot plan json path theo trong thanh".split()
)
DEFS: Final = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
TASK_KEYS: Final = frozenset({"id", "class", "split", "group", "snapshot", "query"})
QUERY_KEYS: Final = {
    "fix": frozenset({"plan", "task", "text", "files", "gate"}),
    "review": frozenset({"subject", "paths", "hunks"}),
    "ci": frozenset({"tests"}),
}
NEEDS: Final = ("full", "any")
NOT_MEASURED: Final = bl.NOT_MEASURED
ESTIMATOR: Final = "token ước tính = ceil(byte UTF-8 / 4), tính cả metadata mỗi mục; không phải usage của host"
ARMS: Final = {
    "A0": "`context --symbols` (symbols_for) trên snapshot: vị trí định nghĩa cấp tệp của tệp khai, không thân hàm",
    "A1": "tìm lexical (số token truy vấn có trong tệp) rồi đọc nguyên tệp theo hạng tới hết budget, tệp cuối cắt ở dòng",
}
TRACE: Final = "trace đọc của Explore ở snapshot lịch sử không có: phần trace của A0 chưa đo"
DIFF_ARGS: Final = ("diff", "--unified=0", "--no-color", "--no-ext-diff", "-M")
DATA_DIR: Final = "research/data/xce"
CMD: Final = "python3 scripts/xt_eng/retrieval_eval.py"


@dataclass(frozen=True)
class Block:
    """Một định nghĩa (hàm, method, lớp) của tệp Python: khoảng byte nửa mở [start, end) gồm decorator tới hết dòng cuối,
    dòng 1-based [line0, line1], `head` = byte sau dòng có từ khoá def/class, `line` = dòng của từ khoá."""

    path: str
    symbol: str
    kind: str
    start: int
    end: int
    head: int
    line0: int
    line1: int
    line: int
    node: ast.stmt = field(compare=False, repr=False)

    @property
    def key(self) -> str:
        return f"{self.path}::{self.symbol}"


@dataclass
class FileDiff:
    old: str | None = None
    new: str | None = None
    old_ranges: list[tuple[int, int]] = field(default_factory=list)
    new_ranges: list[tuple[int, int]] = field(default_factory=list)
    changed: int = 0
    body: bool = False


@dataclass
class Commit:
    sha: str
    parents: tuple[str, ...]
    order: int
    subject: str = ""
    files: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Picked:
    cls: str
    commit: Commit
    query: Doc
    full: list[Block]
    extra: list[Block]
    primary: str
    notes: Doc
    refs: list[tuple[Block, str]] = field(default_factory=list)

    def keys(self) -> frozenset[str]:
        return frozenset(b.key for b in [*self.full, *self.extra, *(r for r, _ in self.refs)])

    def full_keys(self) -> frozenset[str]:
        return frozenset(b.key for b in self.full)


@dataclass(frozen=True)
class Item:
    """Một mục trả cho agent: `location` (không nội dung), `skeleton` hay `full` (nội dung là byte [cs, ce) của nguồn)."""

    path: str
    symbol: str | None
    mode: str
    cs: int
    ce: int
    tokens: int


@dataclass(frozen=True)
class Label:
    path: str
    symbol: str
    need: str
    start: int
    end: int
    head: int


# --- Nguồn Python: block, khoảng byte/dòng -------------------------------------------------------------------------


def source_ok(data: bytes) -> bool:
    """Văn bản đọc được: không NUL (binary), UTF-8 hợp lệ, không CR đơn lẻ (dòng của `ast` sẽ lệch)."""
    if b"\0" in data or b"\r" in data.replace(b"\r\n", b""):
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def line_ends(data: bytes) -> list[int]:
    """ends[k] = byte ngay sau ký tự xuống dòng của dòng k+1 (dòng cuối không xuống dòng: hết tệp)."""
    ends = [m.end() for m in re.finditer(rb"\n", data)]
    if not ends or ends[-1] != len(data):
        ends.append(len(data))
    return ends


def _kind(node: ast.stmt) -> str:
    if isinstance(node, ast.ClassDef):
        return "class"
    return "async" if isinstance(node, ast.AsyncFunctionDef) else "def"


def _collect(body: list[ast.stmt], prefix: str, path: str, ends: list[int], out: list[Block]) -> None:
    for node in body:
        if not isinstance(node, DEFS):
            continue
        first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
        last = node.end_lineno or node.lineno
        start = ends[first - 2] if first > 1 else 0
        end, head = ends[last - 1], ends[node.lineno - 1]
        out.append(Block(path, prefix + node.name, _kind(node), start, end, head, first, last, node.lineno, node))
        if isinstance(node, ast.ClassDef):
            _collect(node.body, f"{prefix}{node.name}.", path, ends, out)


def parse_blocks(path: str, data: bytes) -> list[Block]:
    """Hàm, method, lớp lồng trong lớp (không xuống thân hàm); tệp không phân tích được → rỗng."""
    try:
        tree = ast.parse(data)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    out: list[Block] = []
    _collect(tree.body, "", path, line_ends(data), out)
    return out


def own_names(b: Block) -> frozenset[str]:
    """Tên được đọc trong phần riêng của block (lớp: bỏ thân method, đã tính ở block method)."""
    node = b.node
    roots: list[ast.AST] = [node]
    if isinstance(node, ast.ClassDef):
        roots = [*node.decorator_list, *node.bases, *node.keywords, *(s for s in node.body if not isinstance(s, DEFS))]
    names: set[str] = set()
    for r in roots:
        for x in ast.walk(r):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load):
                names.add(x.id)
            elif isinstance(x, ast.Attribute):
                names.add(x.attr)
    return frozenset(names)


def innermost(blocks: list[Block], line: int, strict: bool) -> Block | None:
    """Block trong cùng chứa `line`; `strict` (điểm chèn) loại dòng cuối của block: chèn sau dòng cuối là anh em mới."""
    hit = [b for b in blocks if b.line0 <= line and (line < b.line1 if strict else line <= b.line1)]
    return max(hit, key=lambda b: (b.line0, b.symbol.count("."))) if hit else None


def changed_blocks(blocks: list[Block], ranges: list[tuple[int, int]]) -> tuple[set[Block], int]:
    """(block bị chạm, số hunk không nằm trong block nào). Hunk `-a,0` là điểm chèn sau dòng a."""
    out: set[Block] = set()
    miss = 0
    for a, n in ranges:
        lines = range(a, a + n) if n else range(a, a + 1)
        found = {b for x in lines if (b := innermost(blocks, x, not n)) is not None}
        miss += not found
        out |= found
    return out, miss


def eligible(mode: str, kind: str, path: str) -> bool:
    """Chỉ regular file `.py` trong phạm vi, không symlink/submodule, không tên nhạy cảm, không thoát gốc."""
    name = path.rsplit("/", 1)[-1]
    parts = path.split("/")
    safe = ".." not in parts and not path.startswith("/") and not SECRET_RE.search(name)
    return kind == "blob" and mode in REGULAR and path.startswith(SCOPE) and path.endswith(".py") and safe


def is_src(path: str) -> bool:
    return path.endswith(".py") and path.startswith(SCOPE) and not path.startswith("tests/")


# --- Git ----------------------------------------------------------------------------------------------------------


def _tree(out: bytes) -> dict[str, str]:
    files: dict[str, str] = {}
    for rec in out.split(b"\0"):
        meta, _, raw = rec.partition(b"\t")
        parts = meta.decode("ascii", "replace").split()
        path = raw.decode("utf-8", "replace")
        if len(parts) == 3 and eligible(parts[0], parts[1], path):
            files[path] = parts[2]
    return files


def _batch(out: bytes, count: int) -> list[bytes | None]:
    """Tách output `git cat-file --batch` theo thứ tự yêu cầu; đối tượng thiếu hay không phải blob → None."""
    res: list[bytes | None] = []
    pos = 0
    for _ in range(count):
        nl = out.find(b"\n", pos)
        head = out[pos:nl].split() if nl >= 0 else []
        if len(head) == 3 and head[2].isdigit():
            size = int(head[2])
            res.append(out[nl + 1 : nl + 1 + size] if head[1] == b"blob" else None)
            pos = nl + 2 + size
        else:
            res.append(None)
            pos = nl + 1 if nl >= 0 else len(out)
    return res


class Repo:
    """Đọc snapshot qua git (không checkout, không đụng working tree); cache theo SHA và id blob."""

    def __init__(self, base: Path) -> None:
        self.base = base
        self._obj: dict[str, bytes | None] = {}
        self._trees: dict[str, dict[str, str] | None] = {}
        self._blocks: dict[tuple[str, str], list[Block]] = {}
        self._names: dict[tuple[str, str], list[tuple[str, frozenset[str]]]] = {}
        self._refs: dict[str, dict[str, list[str]]] = {}
        self._low: dict[tuple[str, str], str] = {}

    def git(self, *args: str, data: bytes | None = None) -> bytes | None:
        """Bỏ biến `GIT_*` của môi trường (hook `pre-commit` đặt `GIT_DIR`, `GIT_INDEX_FILE`): gốc luôn là `base`."""
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        try:
            done = subprocess.run(
                ["git", "-c", "core.quotePath=false", *args],
                cwd=self.base,
                input=data,
                capture_output=True,
                check=False,
                env=env,
            )
        except OSError:
            return None
        return done.stdout if done.returncode == 0 else None

    def objects(self, names: Sequence[str]) -> list[bytes | None]:
        need = [n for n in dict.fromkeys(names) if n not in self._obj]
        if need:
            out = self.git("cat-file", "--batch", data="".join(f"{n}\n" for n in need).encode()) or b""
            self._obj.update(zip(need, _batch(out, len(need)), strict=True))
        return [self._obj[n] for n in names]

    def tree(self, sha: str) -> dict[str, str]:
        if sha not in self._trees:
            out = self.git("ls-tree", "-r", "-z", "--full-tree", sha)
            self._trees[sha] = None if out is None else _tree(out)
        return self._trees[sha] or {}

    def source(self, sha: str, path: str) -> bytes | None:
        oid = self.tree(sha).get(path)
        data = self.objects([oid])[0] if oid else None
        return data if data is not None and source_ok(data) else None

    def blocks(self, sha: str, path: str) -> list[Block]:
        key = (path, self.tree(sha).get(path, ""))
        if key not in self._blocks:
            data = self.source(sha, path)
            self._blocks[key] = [] if data is None else parse_blocks(path, data)
        return self._blocks[key]

    def lower(self, sha: str, path: str) -> str:
        """Đường dẫn + nội dung viết thường cho A1; tệp không đọc được (binary, không UTF-8) → rỗng, A1 không đọc nó."""
        key = (path, self.tree(sha).get(path, ""))
        if key not in self._low:
            data = self.source(sha, path)
            self._low[key] = "" if data is None else f"{path}\n{data.decode('utf-8')}".lower()
        return self._low[key]

    def names(self, sha: str, path: str) -> list[tuple[str, frozenset[str]]]:
        key = (path, self.tree(sha).get(path, ""))
        if key not in self._names:
            self._names[key] = [(b.key, own_names(b)) for b in self.blocks(sha, path)]
        return self._names[key]

    def refs(self, sha: str) -> dict[str, list[str]]:
        """Tên → khoá các block có tham chiếu tên đó, trên toàn phạm vi của snapshot."""
        if sha not in self._refs:
            tree = self.tree(sha)
            self.objects(sorted(set(tree.values())))
            idx: dict[str, set[str]] = {}
            for path in sorted(tree):
                for key, names in self.names(sha, path):
                    for n in names:
                        idx.setdefault(n, set()).add(key)
            self._refs[sha] = {n: sorted(v) for n, v in idx.items()}
        return self._refs[sha]

    def block(self, sha: str, key: str) -> Block:
        path, symbol = key.split("::", 1)
        return next(b for b in self.blocks(sha, path) if b.symbol == symbol)


# --- Lịch sử và diff ----------------------------------------------------------------------------------------------


def parse_log(text: str) -> list[Commit]:
    commits: list[Commit] = []
    for line in text.splitlines():
        if line.startswith("@@C "):
            sha, *parents = line[4:].split()
            commits.append(Commit(sha, tuple(parents), len(commits)))
        elif line.startswith("@@S ") and commits:
            commits[-1].subject = line[4:].strip()
        elif line and commits:
            parts = line.split("\t")
            commits[-1].files.append((parts[0][:1], parts[-1]))
    return commits


def _diff_path(raw: str, prefix: str) -> str | None:
    raw = raw.rstrip("\t")
    return None if raw == "/dev/null" else raw.removeprefix(prefix)


def _diff_line(cur: FileDiff, line: str) -> None:
    m = HUNK_RE.match(line)
    if m:
        cur.old_ranges.append((int(m[1]), int(m[2] or "1")))
        cur.new_ranges.append((int(m[3]), int(m[4] or "1")))
        cur.body = True
    elif cur.body:
        cur.changed += line[:1] in ("+", "-")
    elif line.startswith(("--- ", "rename from ")):
        cur.old = _diff_path(line.split(" ", 2)[-1] if line[0] == "r" else line[4:], "a/")
    elif line.startswith(("+++ ", "rename to ")):
        cur.new = _diff_path(line.split(" ", 2)[-1] if line[0] == "r" else line[4:], "b/")


def parse_diff(text: str) -> list[FileDiff]:
    out: list[FileDiff] = []
    for line in text.splitlines():
        if line.startswith("diff --git "):
            out.append(FileDiff())
        elif out:
            _diff_line(out[-1], line)
    return out


def plan_ticks(text: str) -> list[tuple[str, str]]:
    """(PLAN, task) của mọi dòng `[x]` được thêm trong diff PLAN."""
    out: list[tuple[str, str]] = []
    path = ""
    for line in text.splitlines():
        if line.startswith("--- "):
            path = _diff_path(line[4:], "a/") or ""
        elif m := cb.TICK_RE.match(line):
            out.append((path, m[1]))
    return out


def pre_ok(c: Commit) -> bool:
    src = [p for s, p in c.files if s in ("M", "R") and is_src(p)]
    return len(c.parents) == 1 and 0 < len(src) <= MAX_SRC_FILES


def touches_plan(c: Commit) -> bool:
    return any(PLAN_RE.search(p) for _, p in c.files)


# --- Query theo lớp task (chỉ dữ kiện có ở thời điểm truy vấn) ---------------------------------------------------------


def fix_query(repo: Repo, c: Commit) -> Doc | str:
    """Dòng task chưa tick trong PLAN ở snapshot (cha), đúng một task được đánh `[x]` ở commit."""
    raw = repo.git(*DIFF_ARGS, c.parents[0], c.sha, "--", *cb.PLAN_SPECS) or b""
    ticks = plan_ticks(raw.decode("utf-8", "replace"))
    if len({t for _, t in ticks}) != 1:
        return "không đúng một task được đánh [x]"
    plan, tid = ticks[0]
    blob = repo.objects([f"{c.parents[0]}:{plan}"])[0] or b""
    tasks = xt._parse_plan_lines(blob.decode("utf-8", "replace").splitlines())
    task = next((t for t in tasks if t["id"] == tid and t["state"] == " "), None)
    if task is None:
        return "dòng task chưa có ở snapshot"
    return {"plan": plan, "task": tid, "text": task["rest"].strip(), "files": list(task["files"]), "gate": task["gate"]}


def review_query(c: Commit, diffs: list[FileDiff]) -> Doc:
    """Tiêu đề PR, mọi đường dẫn đổi và vị trí hunk phía cũ (không nội dung): đúng phần reviewer có trong tay."""
    hunks = [
        {"path": d.old, "old": [a, n]} for d in diffs if d.old and d.old.startswith(SCOPE) for a, n in d.old_ranges
    ]
    return {"subject": c.subject, "paths": sorted({p for _, p in c.files}), "hunks": hunks}


def ci_query(repo: Repo, c: Commit, diffs: list[FileDiff]) -> Doc | str:
    """Tên test bị thêm/sửa ở commit (test đỏ trên mã cũ — tín hiệu CI có trước khi sửa); không nội dung test."""
    tests: set[str] = set()
    for d in diffs:
        path = d.new or ""
        data = repo.objects([f"{c.sha}:{path}"])[0] if path.startswith("tests/") else None
        if data is None or not source_ok(data):
            continue
        touched, _ = changed_blocks(parse_blocks(path, data), [r for r in d.new_ranges if r[1]])
        tests |= {b.key for b in touched if b.symbol.rsplit(".", 1)[-1].startswith("test")}
    return {"tests": sorted(tests)[:MAX_TESTS]} if tests else "không có test bị thêm hay sửa"


def make_query(repo: Repo, cls: str, c: Commit, diffs: list[FileDiff]) -> Doc | str:
    if cls == "fix":
        return fix_query(repo, c)
    return ci_query(repo, c, diffs) if cls == "ci" else review_query(c, diffs)


# --- Nhãn -------------------------------------------------------------------------------------------------------------


def diff_labels(repo: Repo, sha: str, cls: str, diffs: list[FileDiff]) -> tuple[list[Block], list[Block], int]:
    """(full: block nguồn bị sửa, any thêm: block test bị sửa — trừ lớp ci vì test là truy vấn, số hunk ngoài block)."""
    full: set[Block] = set()
    extra: set[Block] = set()
    miss = 0
    for d in diffs:
        if d.old is None or d.old not in repo.tree(sha) or (cls == "ci" and d.old.startswith("tests/")):
            continue
        found, m = changed_blocks(repo.blocks(sha, d.old), d.old_ranges)
        miss += m
        (extra if d.old.startswith("tests/") else full).update(found)
    return sorted(full, key=_pos), sorted(extra - full, key=_pos), miss


def _pos(b: Block) -> tuple[str, int, str]:
    return b.path, b.start, b.symbol


def evaluate(repo: Repo, cls: str, c: Commit) -> Picked | str:
    parent = c.parents[0]
    raw = repo.git(*DIFF_ARGS, parent, c.sha, "--", "*.py")
    if raw is None:
        return "không đọc được diff"
    diffs = parse_diff(raw.decode("utf-8", "replace"))
    if sum(d.changed for d in diffs) > MAX_CHANGED:
        return f"diff Python quá {MAX_CHANGED} dòng"
    query = make_query(repo, cls, c, diffs)
    if isinstance(query, str):
        return query
    full, extra, miss = diff_labels(repo, parent, cls, diffs)
    if not full or len(full) > MAX_FULL:
        return f"số block nguồn bị sửa ngoài 1..{MAX_FULL}"
    srcs = [d for d in diffs if d.old in {b.path for b in full}]
    primary = min(srcs, key=lambda d: (-d.changed, d.old or "")).old or ""
    renamed = sorted([d.old, d.new] for d in diffs if d.old and d.new and d.old != d.new)
    notes: Doc = {"unlabeled_hunks": miss, "renamed": renamed, "refs_skipped": []}
    return Picked(cls, c, query, full, extra, primary, notes)


def add_refs(repo: Repo, p: Picked) -> None:
    """Caller/test ngoài diff tham chiếu tên block bị sửa: thêm làm nhãn any khi ≤ REF_CAP block, quá thì ghi lý do bỏ."""
    sha = p.commit.parents[0]
    idx = repo.refs(sha)
    have = set(p.keys())
    for b in p.full:
        name = b.symbol.rsplit(".", 1)[-1]
        users = [k for k in idx.get(name, []) if k not in have]
        if len(users) > REF_CAP:
            p.notes["refs_skipped"].append({"via": b.key, "blocks": len(users)})
            continue
        for k in users:
            have.add(k)
            p.refs.append((repo.block(sha, k), b.key))


def label_doc(repo: Repo, sha: str, b: Block, need: str, source: str, via: str | None = None) -> Doc:
    data = repo.source(sha, b.path) or b""
    doc: Doc = {
        "path": b.path,
        "symbol": b.symbol,
        "kind": b.kind,
        "need": need,
        "source": source,
        "lines": [b.line0, b.line1],
        "bytes": [b.start, b.end],
        "head": b.head,
        "sha256": hashlib.sha256(data[b.start : b.end]).hexdigest(),
    }
    return doc | ({"via": via} if via else {})


# --- Chọn, nhóm, tách tập -------------------------------------------------------------------------------------------


def pools(commits: list[Commit]) -> dict[str, list[Commit]]:
    ok = [c for c in commits if pre_ok(c)]
    plan = [c for c in ok if touches_plan(c)]
    rest = [c for c in ok if not touches_plan(c)]
    return {"fix": plan, "ci": rest, "review": rest}


def pick_class(repo: Repo, cls: str, pool: list[Commit], want: int, st: Doc) -> list[Picked]:
    """Duyệt ứng viên theo hạng sha256(seed, lớp, SHA) tới khi đủ `want`; ghi số đã xét và lý do loại."""
    got: list[Picked] = []
    rejected: Counter[str] = Counter()
    examined = 0
    for c in sorted(pool, key=lambda c: pb.sha256(f"{SEED}:{cls}:{c.sha}")):
        if len(got) >= want:
            break
        if c.sha in st["used"]:
            continue
        examined += 1
        res = evaluate(repo, cls, c)
        if isinstance(res, Picked) and st["per_file"][res.primary] >= st["cap"]:
            res = "trần số task mỗi tệp chính"
        if isinstance(res, str):
            rejected[res] += 1
            continue
        st["per_file"][res.primary] += 1
        st["used"].add(c.sha)
        got.append(res)
    st["stats"][cls] = {
        "pool": len(pool),
        "examined": examined,
        "picked": len(got),
        "short": want - len(got),
        "rejected": dict(sorted(rejected.items())),
    }
    return got


def _find(root: list[int], i: int) -> int:
    while root[i] != i:
        i = root[i]
    return i


def group_roots(picked: list[Picked]) -> list[int]:
    """Nhóm thay đổi: hai task cùng nhóm khi block bị sửa của task này là nhãn (any/full) của task kia."""
    root = list(range(len(picked)))
    for i, a in enumerate(picked):
        for j in range(i + 1, len(picked)):
            b = picked[j]
            if a.full_keys() & b.keys() or b.full_keys() & a.keys():
                root[_find(root, i)] = _find(root, j)
    return [_find(root, i) for i in range(len(picked))]


def assign_splits(picked: list[Picked], gid: list[str]) -> dict[str, str]:
    """Cả nhóm về một phía; nhóm duyệt theo hạng băm, vào phía đang ít task cùng lớp hơn (hoà → tune)."""
    members: dict[str, list[Picked]] = {}
    for p, g in zip(picked, gid, strict=True):
        members.setdefault(g, []).append(p)
    counts: dict[str, Counter[str]] = {s: Counter() for s in SPLITS}
    out: dict[str, str] = {}
    for g in sorted(members, key=lambda g: pb.sha256(f"{SEED}:{g}:" + ",".join(p.commit.sha for p in members[g]))):
        need = Counter(p.cls for p in members[g])
        side = min(SPLITS, key=lambda s: (sum(counts[s][k] for k in need), SPLITS.index(s)))
        counts[side].update(need)
        out[g] = side
    return out


def assemble(
    repo: Repo, upto: str, picked: list[Picked], stats: Doc, quota: dict[str, int], cap: int
) -> tuple[Doc, Doc]:
    picked = sorted(picked, key=lambda p: (CLASSES.index(p.cls), -p.commit.order))
    seq: Counter[str] = Counter()
    ids: list[str] = []
    for p in picked:
        seq[p.cls] += 1
        ids.append(f"XCE-{LETTER[p.cls]}{seq[p.cls]:02d}")
    roots = group_roots(picked)
    names = {r: f"G{n:02d}" for n, r in enumerate(dict.fromkeys(roots), 1)}
    gid = [names[r] for r in roots]
    side = assign_splits(picked, gid)
    tasks, labels = [], []
    for tid, p, g in zip(ids, picked, gid, strict=True):
        sha = p.commit.parents[0]
        tasks.append({"id": tid, "class": p.cls, "split": side[g], "group": g, "snapshot": sha, "query": p.query})
        docs = [label_doc(repo, sha, b, "full", "diff") for b in p.full]
        docs += [label_doc(repo, sha, b, "any", "diff") for b in p.extra]
        docs += [
            label_doc(repo, sha, b, "any", "test" if b.path.startswith("tests/") else "caller", v) for b, v in p.refs
        ]
        labels.append({"id": tid, "change": p.commit.sha, "primary": p.primary, "notes": p.notes, "labels": docs})
    rules = {"seed": SEED, "quota": quota, "file_cap": cap, "max_src_files": MAX_SRC_FILES, "max_changed": MAX_CHANGED}
    rules |= {"max_full": MAX_FULL, "ref_cap": REF_CAP, "max_tests": MAX_TESTS, "scope": list(SCOPE)}
    head = {"schema": SCHEMA, "task": TASK, "upto": upto}
    tasks_doc = head | {"budgets": list(BUDGETS), "estimator": ESTIMATOR, "tasks": tasks}
    return tasks_doc, head | {"rules": rules, "selection": stats, "labels": labels}


def build_manifest(
    repo: Repo, upto: str, quota: dict[str, int] | None = None, cap: int = FILE_CAP
) -> tuple[Doc, Doc] | None:
    quota = quota or QUOTA
    head = (repo.git("rev-parse", "--verify", "-q", f"{upto}^{{commit}}") or b"").decode().strip()
    log = repo.git("log", "--first-parent", "-M", "--name-status", "--format=@@C %H %P%n@@S %s", head) if head else None
    if log is None:
        return None
    st: Doc = {"used": set(), "per_file": Counter(), "cap": cap, "stats": {}}
    picked: list[Picked] = []
    for cls, pool in pools(parse_log(log.decode("utf-8", "replace"))).items():
        picked += pick_class(repo, cls, pool, quota.get(cls, 0), st)
    for p in picked:
        add_refs(repo, p)
    return assemble(repo, head, picked, st["stats"], quota, cap)


# --- Bộ truy xuất baseline (chỉ đọc tasks.json, không bao giờ đọc nhãn) ------------------------------------------------


def tokens(n: int) -> int:
    return -(-n // BYTES_PER_TOKEN)


def make_item(path: str, symbol: str | None, mode: str, cs: int, ce: int) -> Item:
    meta = len(f"{path}\t{symbol or ''}\t{cs}-{ce}\n".encode())
    return Item(path, symbol, mode, cs, ce, tokens(meta + ce - cs))


def a0_files(task: Doc) -> list[str]:
    q = task["query"]
    if task["class"] == "fix":
        return list(q["files"])
    if task["class"] == "review":
        return list(q["paths"])
    return list(dict.fromkeys(t.split("::", 1)[0] for t in q["tests"]))


def a0_rank(repo: Repo, task: Doc) -> list[Item]:
    """A0 = đúng `xt_guard_profile.symbols_for` (đường `context --symbols`) chạy trên bản sao snapshot của tệp khai."""
    sha = task["snapshot"]
    files = [f for f in a0_files(task) if f in repo.tree(sha)]
    with tempfile.TemporaryDirectory(prefix="xt-xce-") as tmp:
        root = Path(tmp)
        for f in files:
            data = repo.source(sha, f)
            if data is not None:
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                (root / f).write_bytes(data)
        syms = gp.symbols_for(root, files)
    items: list[Item] = []
    for f in files:
        top = {(b.symbol, b.line): b for b in repo.blocks(sha, f) if "." not in b.symbol}
        found = [top.get((e["name"], e["line"])) for e in syms.get(f, [])]
        items += [make_item(f, b.symbol, "location", b.start, b.start) for b in found if b is not None]
    return items


def query_text(task: Doc) -> str:
    q = task["query"]
    if task["class"] == "fix":
        return str(q["text"])
    if task["class"] == "review":
        return " ".join([q["subject"], *q["paths"], *(h["path"] for h in q["hunks"])])
    return " ".join(q["tests"])


def query_tokens(text: str) -> list[str]:
    out: set[str] = set()
    for w in WORD_RE.findall(text):
        for t in (w, *w.split("_"), *CAMEL_RE.findall(w)):
            low = t.lower()
            if len(low) >= 3 and low not in STOP:
                out.add(low)
    return sorted(out)


def a1_rank(repo: Repo, task: Doc) -> list[Item]:
    """A1 = grep rồi đọc: hạng tệp theo số token truy vấn khác nhau có trong đường dẫn + nội dung (hoà → đường dẫn)."""
    sha = task["snapshot"]
    toks = query_tokens(query_text(task))
    scored = sorted((-s, p) for p in repo.tree(sha) if (s := sum(t in repo.lower(sha, p) for t in toks)))
    return [make_item(p, None, "full", 0, len(repo.source(sha, p) or b"")) for _, p in scored]


def partial(it: Item, data: bytes, left: int) -> Item | None:
    """Phần đầu tệp vừa budget còn lại, cắt ở cuối dòng; không vừa dòng nào → None."""
    meta = len(f"{it.path}\t\t0-{it.ce}\n".encode())
    cut = data.rfind(b"\n", 0, max(left * BYTES_PER_TOKEN - meta, 0)) + 1
    return make_item(it.path, None, "full", 0, cut) if cut else None


def fit(repo: Repo, sha: str, items: Iterable[Item], budget: int) -> list[Item]:
    """Lấy theo thứ tự tới mục đầu tiên không vừa; mục đọc tệp không vừa thì lấy phần đầu vừa budget rồi dừng."""
    out: list[Item] = []
    left = budget
    for it in items:
        if it.tokens > left:
            part = partial(it, repo.source(sha, it.path) or b"", left) if it.mode == "full" else None
            out += [part] if part else []
            break
        out.append(it)
        left -= it.tokens
    return out


# --- Chấm ---------------------------------------------------------------------------------------------------------


def labels_of(entry: Doc) -> list[Label]:
    return [Label(d["path"], d["symbol"], d["need"], d["bytes"][0], d["bytes"][1], d["head"]) for d in entry["labels"]]


def any_hit(it: Item, lb: Label) -> bool:
    """Thấy block: đúng định danh, hoặc nội dung trả về phủ từ đầu block tới hết dòng def/class."""
    return it.path == lb.path and (it.symbol == lb.symbol or (it.cs <= lb.start and it.ce >= lb.head))


def full_hit(it: Item, lb: Label) -> bool:
    return it.path == lb.path and it.mode == "full" and it.cs <= lb.start and it.ce >= lb.end


def merged(labels: list[Label]) -> dict[str, list[tuple[int, int]]]:
    spans: dict[str, list[tuple[int, int]]] = {}
    for lb in sorted(labels, key=lambda x: (x.path, x.start, x.end)):
        cur = spans.setdefault(lb.path, [])
        if cur and lb.start <= cur[-1][1]:
            cur[-1] = (cur[-1][0], max(cur[-1][1], lb.end))
        else:
            cur.append((lb.start, lb.end))
    return spans


def score_task(labels: list[Label], items: list[Item]) -> Doc:
    full = [lb for lb in labels if lb.need == "full"]
    a = sum(any(any_hit(i, lb) for i in items) for lb in labels)
    f = sum(any(full_hit(i, lb) for i in items) for lb in full)
    spans = merged(labels)
    rel = sum(max(0, min(i.ce, e) - max(i.cs, s)) for i in items for s, e in spans.get(i.path, []))
    content = sum(i.ce - i.cs for i in items)
    return {
        "any": [a, len(labels)],
        "full": [f, len(full)],
        "precision": [rel, content],
        "complete": a == len(labels) and f == len(full),
        "items": len(items),
        "tokens": sum(i.tokens for i in items),
    }


def ratio(num: int, den: int) -> float | str:
    return round(num / den, 4) if den else NOT_MEASURED


def cell(rows: list[Doc | None]) -> Doc:
    """Tử/mẫu cộng dồn và macro (trung bình tỉ lệ từng task có mẫu > 0); không có mẫu → `chưa đo`."""
    have = [r for r in rows if r is not None]
    out: Doc = {"tasks": len(rows), "missing_labels": len(rows) - len(have)}
    for k in ("any", "full", "precision"):
        num, den = sum(r[k][0] for r in have), sum(r[k][1] for r in have)
        per = [r[k][0] / r[k][1] for r in have if r[k][1]]
        macro = round(sum(per) / len(per), 4) if per else NOT_MEASURED
        out[k] = {"num": num, "den": den, "micro": ratio(num, den), "macro": macro, "n": len(per)}
    done = sum(r["complete"] for r in have)
    out["complete"] = {"num": done, "den": len(have), "rate": ratio(done, len(have))}
    return out


def build_baseline(repo: Repo, tasks_doc: Doc, labels_doc: Doc) -> Doc:
    lab = {e["id"]: labels_of(e) for e in labels_doc["labels"] if e["labels"]}
    rows: list[Doc] = []
    cells: list[Doc] = []
    for arm, rank in (("A0", a0_rank), ("A1", a1_rank)):
        ranked = {t["id"]: rank(repo, t) for t in tasks_doc["tasks"]}  # bộ truy xuất chỉ nhận task, không nhận nhãn
        for budget in BUDGETS:
            res: dict[str, Doc | None] = {}
            for t in tasks_doc["tasks"]:
                items = fit(repo, t["snapshot"], ranked[t["id"]], budget)
                res[t["id"]] = score_task(lab[t["id"]], items) if t["id"] in lab else None
                head = {"arm": arm, "budget": budget, "task": t["id"], "class": t["class"], "split": t["split"]}
                rows.append(head | (res[t["id"]] or {"labels": NOT_MEASURED}))
            for split in ("all", *SPLITS):
                for cls in ("all", *CLASSES):
                    sel = [t for t in tasks_doc["tasks"] if split in ("all", t["split"]) and cls in ("all", t["class"])]
                    head = {"arm": arm, "budget": budget, "split": split, "class": cls}
                    cells.append(head | cell([res[t["id"]] for t in sel]))
    return {
        "schema": SCHEMA,
        "task": TASK,
        "upto": tasks_doc["upto"],
        "data_sha256": {"tasks": pb.sha256(pb.canon(tasks_doc)), "labels": pb.sha256(pb.canon(labels_doc))},
        "estimator": ESTIMATOR,
        "budgets": list(BUDGETS),
        "arms": dict(ARMS),
        "trace": TRACE,
        "command": f"{CMD} baseline --write",
        "cells": cells,
        "rows": rows,
    }


def _fmt(m: Doc) -> str:
    v = m["macro"]
    return f"{m['num']}/{m['den']} (macro {v if isinstance(v, str) else f'{v:.2f}'})"


def render_summary(rep: Doc) -> str:
    lines = [
        f"upto {rep['upto'][:12]} · {rep['estimator']}",
        "| Nhánh | Budget | Tập | Lớp | Task (thiếu nhãn) | Recall-any | Recall-full | Precision byte | Đủ block |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in rep["cells"]:
        done = f"{c['complete']['num']}/{c['complete']['den']}"
        lines.append(
            f"| {c['arm']} | {c['budget']} | {c['split']} | {c['class']} | {c['tasks']} ({c['missing_labels']}) |"
            f" {_fmt(c['any'])} | {_fmt(c['full'])} | {_fmt(c['precision'])} | {done} |"
        )
    return "\n".join([*lines, f"- {rep['trace']}"]) + "\n"


# --- Kiểm bộ dữ liệu ------------------------------------------------------------------------------------------------


def task_errors(t: object) -> list[str]:
    if not isinstance(t, dict) or set(t) != TASK_KEYS:
        return [f"task {t.get('id') if isinstance(t, dict) else '?'}: khoá khác {sorted(TASK_KEYS)} (nhãn có thể lộ)"]
    tid, q = t["id"], t["query"]
    checks = (
        (t["class"] not in CLASSES, "lớp không hợp lệ"),
        (t["split"] not in SPLITS, "tập không hợp lệ"),
        (not (isinstance(t["snapshot"], str) and pb.SHA_RE.fullmatch(t["snapshot"])), "snapshot không phải SHA"),
        (
            not isinstance(q, dict) or frozenset(q) != QUERY_KEYS.get(t["class"], frozenset()),
            "query khác khoá của lớp (có thể lộ nhãn)",
        ),
    )
    return [f"{tid}: {why}" for bad, why in checks if bad]


def _ints(v: object, n: int) -> TypeGuard[list[int]]:
    return isinstance(v, list) and len(v) == n and all(isinstance(x, int) and not isinstance(x, bool) for x in v)


def label_errors(tid: str, lb: object) -> list[str]:
    if not isinstance(lb, dict):
        return [f"{tid}: nhãn không phải object"]
    path, sym = str(lb.get("path")), lb.get("symbol")
    span, lines, head = lb.get("bytes"), lb.get("lines"), lb.get("head")
    checks = (
        (not eligible("100644", "blob", path), f"nhãn trỏ ra ngoài snapshot: {path}"),
        (not isinstance(sym, str) or not sym, "nhãn thiếu symbol"),
        (lb.get("need") not in NEEDS, "nhãn có `need` khác full/any"),
        (not (_ints(span, 2) and isinstance(head, int) and 0 <= span[0] < head <= span[1]), "khoảng byte hỏng"),
        (not (_ints(lines, 2) and 1 <= lines[0] <= lines[1]), "khoảng dòng hỏng"),
    )
    return [f"{tid}: {why}" for bad, why in checks if bad]


def structure_errors(t: Doc, lab: Doc) -> list[str]:
    tasks, entries = t.get("tasks"), lab.get("labels")
    if t.get("schema") != SCHEMA or lab.get("schema") != SCHEMA or not isinstance(tasks, list):
        return ["tasks.json/labels.json sai schema"]
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return ["labels.json thiếu danh sách nhãn"]
    errs = [e for x in tasks for e in task_errors(x)]
    if errs:
        return errs
    ids = [x["id"] for x in tasks]
    have = {e.get("id"): e for e in entries}
    errs += [f"{i}: id lặp" for i, n in Counter(ids).items() if n > 1]
    errs += [f"{i}: thiếu nhãn" for i in ids if not (have.get(i) or {}).get("labels")]
    errs += [f"{i}: nhãn cho task không có" for i in sorted(set(have) - set(ids), key=str)]
    for e in entries:
        errs += [m for lb in e.get("labels") or [] for m in label_errors(str(e.get("id")), lb)]
    return errs


def leak_errors(t: Doc, lab: Doc) -> list[str]:
    """SHA của commit thay đổi (tương lai của chính task) không được xuất hiện trong query của task đó. SHA này có thể là
    snapshot của task khác về sau — đó là quá khứ của task kia, hợp lệ."""
    query = {x["id"]: pb.canon(x["query"]) for x in t["tasks"]}
    out = []
    for e in lab["labels"]:
        change = str(e.get("change") or "")
        if len(change) < 7 or change[:7] in query.get(e["id"], ""):
            out.append(f"{e['id']}: query chứa SHA commit thay đổi hay nhãn thiếu `change` (lộ diff tương lai)")
    return out


def plan_errors(repo: Repo, task: Doc) -> list[str]:
    q = task["query"]
    blob = repo.objects([f"{task['snapshot']}:{q['plan']}"])[0] or b""
    rows = xt._parse_plan_lines(blob.decode("utf-8", "replace").splitlines())
    if any(r["id"] == q["task"] and r["state"] == " " and r["rest"].strip() == q["text"] for r in rows):
        return []
    return [f"{task['id']}: truy vấn không có nguyên văn ở PLAN của snapshot (lộ tương lai)"]


def span_errors(repo: Repo, task: Doc, lb: Doc) -> list[str]:
    sha, path = task["snapshot"], lb["path"]
    if path not in repo.tree(sha):
        return [
            f"{task['id']}: nhãn trỏ ra ngoài snapshot: {path}::{lb['symbol']} (tệp đổi tên, xoá hay ngoài phạm vi)"
        ]
    data = repo.source(sha, path) or b""
    s, e = lb["bytes"]
    if hashlib.sha256(data[s:e]).hexdigest() != lb.get("sha256") or e > len(data):
        return [f"{task['id']}: nhãn lệch nguồn ở snapshot: {path}::{lb['symbol']}"]
    return []


def git_errors(repo: Repo, t: Doc, lab: Doc) -> list[str]:
    by = {e["id"]: e for e in lab["labels"]}
    errs: list[str] = []
    for task in t["tasks"]:
        e = by[task["id"]]
        parent = (repo.git("rev-parse", "--verify", "-q", f"{e['change']}^1") or b"").decode().strip()
        if parent != task["snapshot"]:
            errs.append(f"{task['id']}: snapshot không phải cha first-parent của commit thay đổi")
        errs += [m for lb in e["labels"] for m in span_errors(repo, task, lb)]
        errs += plan_errors(repo, task) if task["class"] == "fix" else []
    return errs


def load_data(data: Path) -> tuple[Doc | None, Doc | None]:
    return pb.load_json(data / "tasks.json"), pb.load_json(data / "labels.json")


def check_errors(repo: Repo, data: Path) -> list[str]:
    t, lab = load_data(data)
    if t is None or lab is None:
        return ["thiếu hay hỏng tasks.json/labels.json"]
    errs = structure_errors(t, lab)
    if errs:
        return errs
    errs = leak_errors(t, lab) + git_errors(repo, t, lab)
    if pb.load_json(data / "baseline.json") != build_baseline(repo, t, lab):
        errs.append(f"baseline.json lệch bản máy sinh — chạy lại `{CMD} baseline --write`")
    return errs


# --- CLI ----------------------------------------------------------------------------------------------------------


def dump(doc: Doc) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def refuse(errs: list[str], code: int) -> int:
    for e in errs:
        print(f"LỖI: {e}", file=sys.stderr)
    return code


def data_dir(args: argparse.Namespace) -> Path:
    return Path(args.project) / Path(args.data)


def cmd_manifest(args: argparse.Namespace) -> int:
    built = build_manifest(Repo(Path(args.project)), args.upto)
    if built is None:
        return refuse(["không đọc được lịch sử git tới `--upto`"], 2)
    out = data_dir(args)
    texts = {"tasks.json": dump(built[0]), "labels.json": dump(built[1])}
    clash = [n for n, text in texts.items() if (out / n).is_file() and (out / n).read_text(encoding="utf-8") != text]
    if clash:
        return refuse([f"{n} đã có và khác nội dung — không ghi đè" for n in clash], 1)
    out.mkdir(parents=True, exist_ok=True)
    for n, text in texts.items():
        (out / n).write_text(text, encoding="utf-8")
    stats = built[1]["selection"]
    got = ", ".join(f"{c} {stats[c]['picked']}/{built[1]['rules']['quota'][c]}" for c in CLASSES if c in stats)
    print(f"{len(built[0]['tasks'])} task ({got}); tasks sha256 {pb.sha256(pb.canon(built[0]))}")
    return 0


def cmd_baseline(args: argparse.Namespace) -> int:
    t, lab = load_data(data_dir(args))
    if t is None or lab is None:
        return refuse(["thiếu hay hỏng tasks.json/labels.json"], 2)
    errs = structure_errors(t, lab)
    if errs:
        return refuse(errs, 2)
    rep = build_baseline(Repo(Path(args.project)), t, lab)
    if args.write:
        (data_dir(args) / "baseline.json").write_text(dump(rep), encoding="utf-8")
    sys.stdout.write(render_summary(rep))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    errs = check_errors(Repo(Path(args.project)), data_dir(args))
    if errs:
        return refuse(errs, 1)
    print("OK")
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="xt_eng.retrieval_eval", description="Bộ chấm truy xuất mã ngoại tuyến (T-5512).")
    ap.add_argument("--project", default=".", help="checkout chứa lịch sử git (mặc định thư mục hiện tại)")
    ap.add_argument(
        "--data", default=DATA_DIR, help=f"thư mục bộ dữ liệu, tương đối với --project (mặc định {DATA_DIR})"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    mf = sub.add_parser("manifest", help="dựng tasks.json + labels.json từ lịch sử git, không ghi đè")
    mf.add_argument("--upto", default="HEAD", help="commit cuối của lịch sử dùng để chọn task (ghi SHA vào dữ liệu)")
    bs = sub.add_parser("baseline", help="chấm A0/A1 ở budget 2k/8k/16k")
    bs.add_argument("--write", action="store_true", help="ghi baseline.json vào thư mục dữ liệu")
    sub.add_parser("check", help="kiểm bộ dữ liệu và baseline.json")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.cmd == "manifest":
        return cmd_manifest(args)
    return cmd_baseline(args) if args.cmd == "baseline" else cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
