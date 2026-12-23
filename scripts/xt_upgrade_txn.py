"""Cài và nâng theo giao dịch (ADR-0187, SPEC-upgrade-by-scale §3): lập kế hoạch schema 2, áp dụng đúng kế hoạch, phục hồi khi
đứt giữa chừng. Chạy bằng `install.py --write-plan | --apply-plan | --recover`; đường cài mặc định không đổi.

Kế hoạch không viết lại luật cài: bộ cài đang có chạy trên một bản chép của dự án rồi so hai cây. Lúc áp dụng làm lại đúng
việc đó, kết quả phải trùng từng thao tác với kế hoạch rồi mới ghi. Journal, bản sao lưu và biên nhận ở `<đích>/.xt-install/`
(tự bỏ qua trong git). Chỉ stdlib."""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

SCHEMA = 2
ENGINE = 1
STATE = ".xt-install"
SKIPPED = frozenset(
    (".git", "node_modules", ".venv", "__pycache__")
)  # không chép, không so; thao tác rơi vào đây thì từ chối
SOURCE_ROOTS = (
    *("framework", "research", "scripts", ".claude/settings.json", ".claude/hooks", ".claude/skills", ".claude/agents"),
    *(".github", "xt.yaml", "VERSION", "CHANGELOG.md", "CHANGELOG-ARCHIVE.md"),
)
HARNESS_ROOTS = (".claude/", ".codex/", ".agents/", ".gemini/", ".cursor/", ".grok/", ".opencode/", ".github/")
PROPOSAL = ".xtemplates-new"
ENVELOPE = {"schema", "engine_version", "source", "target", "options", "operations", "plan_digest"}
TARGET_KEYS = {"root", "git_state", "head", "manifest_before_sha256"}
OPERATION_KEYS = {"id", "depends_on", "kind", "path", "ownership", "before", "after"}
OPTIONS: dict[str, type | tuple[type, ...]] = {
    "force_harness": bool,
    "no_harness": bool,
    "with_github": bool,
    "codex_models": bool,
    "label": (str, type(None)),
    "preset": (str, type(None)),
    "pack": (str, type(None)),
    "harness": list,
}
UNFINISHED = (
    "RECOVERY_REQUIRED",
    "MANUAL_CONFLICT",
    "IO_ERROR",
)  # exit 1; lý do khác là tiền điều kiện chưa đạt, exit 2

Snapshot = dict[str, Any] | None  # None: không có gì ở đường dẫn đó
Operation = dict[str, Any]


class Stop(Exception):
    """Dừng có lý do máy đọc được; `paths` là các đường dẫn liên quan."""

    def __init__(self, reason: str, detail: str, paths: list[str] | None = None) -> None:
        super().__init__(detail)
        self.reason, self.detail, self.paths = reason, detail, paths or []


# --- Ảnh chụp ---


def look(path: Path) -> Snapshot:
    """Loại, mode và SHA-256 của đúng đường dẫn này, không đi theo liên kết."""
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    mode = stat.S_IMODE(info.st_mode)
    if stat.S_ISREG(info.st_mode):
        return {"type": "file", "mode": mode, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    if stat.S_ISLNK(info.st_mode):
        return {"type": "symlink", "mode": mode, "sha256": hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()}
    return {"type": "dir" if stat.S_ISDIR(info.st_mode) else "other", "mode": mode, "sha256": None}


def tree(root: Path) -> dict[str, Snapshot]:
    out: dict[str, Snapshot] = {}
    for folder, dirs, files in os.walk(root):
        here = Path(folder)
        dirs[:] = [name for name in dirs if name not in SKIPPED and not (here == root and name == STATE)]
        for name in (*dirs, *files):
            if name not in SKIPPED:
                out[(here / name).relative_to(root).as_posix()] = look(here / name)
    return out


def canonical(doc: object) -> bytes:
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(plan: dict[str, Any]) -> str:
    return hashlib.sha256(canonical({k: v for k, v in plan.items() if k != "plan_digest"})).hexdigest()


def source_digest(src: Path) -> str:
    """Mã băm mọi tệp mà bộ cài đọc: đường dẫn, bit chạy, nội dung. Tính trên cây đã giải nén, không trên tệp `.tar.gz`."""
    rows = []
    for name in SOURCE_ROOTS:
        root = src / name
        for path in [root] if root.is_file() else sorted(root.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                info = os.access(path, os.X_OK), hashlib.sha256(path.read_bytes()).hexdigest()
                rows.append([path.relative_to(src).as_posix(), *info])
    return hashlib.sha256(canonical(rows)).hexdigest()


# --- Lập kế hoạch ---


def git_state(installer: ModuleType, target: Path) -> tuple[str, str | None]:
    top = installer.git_rev_parse(target, "--show-toplevel")
    if top is None:
        if (target / ".git").exists():
            raise Stop("UNSUPPORTED", "có .git nhưng git không đọc được repo; chạy `git status` ở đích để xem lỗi")
        return "not_git", None
    if Path(top).resolve() != target:
        raise Stop("UNSUPPORTED", f"đích nằm trong repo git {top}; kế hoạch schema 2 chỉ nhận gốc repo")
    head = installer.git_rev_parse(target, "--verify", "--quiet", "HEAD")
    return ("commit" if head else "unborn"), head


def _unwanted(folder: str, names: list[str]) -> set[str]:
    """Phần không chép: thư mục bỏ qua, journal, và tệp đặc biệt (thiết bị, FIFO, socket)."""
    here = Path(folder)
    special = {name for name in names if _special(here / name)}
    return special | (SKIPPED | {STATE}).intersection(names)


def _special(path: Path) -> bool:
    mode = path.lstat().st_mode
    return not (stat.S_ISREG(mode) or stat.S_ISLNK(mode) or stat.S_ISDIR(mode))


def _copy_project(installer: ModuleType, target: Path, shadow: Path, state: str) -> None:
    """Bản chép để chạy thử. Repo git: `clone --shared` cho cùng HEAD và nhánh mà không chạm `.git` của dự án."""
    if state != "not_git":
        argv = ["git", "clone", "--quiet", "--shared", "--no-checkout", "--template=", "--", str(target), str(shadow)]
        done = subprocess.run(argv, capture_output=True, text=True, timeout=300, check=False, env=installer.git_env())
        if done.returncode:
            raise Stop("IO_ERROR", f"không chép được repo git để lập kế hoạch: {done.stderr.strip()}")
        exclude = target / (installer.git_rev_parse(target, "--git-path", "info/exclude") or "")
        if exclude.is_file():
            (shadow / ".git" / "info").mkdir(exist_ok=True)
            shutil.copyfile(exclude, shadow / ".git" / "info" / "exclude")
    shutil.copytree(target, shadow, symlinks=True, ignore=_unwanted, dirs_exist_ok=True)


def _run_installer(installer: Any, shadow: Path, options: dict[str, Any], pack: dict[str, Any] | None) -> None:
    said = io.StringIO()
    installer.CODEX_MODELS = options["codex_models"]
    ceiling = os.environ.get("GIT_CEILING_DIRECTORIES")
    os.environ["GIT_CEILING_DIRECTORIES"] = str(shadow.parent)  # thư mục tạm có thể nằm trong một repo khác
    try:
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(said):
            code = installer.install(
                shadow,
                options["force_harness"],
                options["no_harness"],
                options["label"],
                options["with_github"],
                options["preset"],
                adapters=options["harness"],
                no_git_hooks=True,
                pack=pack,
                done_hint=False,
            )
    finally:
        if ceiling is None:
            del os.environ["GIT_CEILING_DIRECTORIES"]
        else:
            os.environ["GIT_CEILING_DIRECTORIES"] = ceiling
    if code:
        raise Stop("UNSUPPORTED", said.getvalue().strip())


def _kind(rel: str, before: Snapshot, after: Snapshot) -> str:
    types = (before["type"] if before else None, after["type"] if after else None)
    if any(part in SKIPPED for part in Path(rel).parts):
        raise Stop("UNSUPPORTED", f"{rel}: bộ cài muốn ghi vào thư mục mà kế hoạch không theo dõi", [rel])
    match types:
        case (None | "file" | "symlink", "file"):
            return "propose" if rel.endswith(PROPOSAL) else "create" if before is None else "replace"
        case ("file" | "symlink", None):
            return "delete"
        case (None, "dir"):
            return "mkdir"
        case ("dir", None):
            return "rmdir"
        case ("dir", "dir"):
            return "chmod"
    raise Stop("UNSUPPORTED", f"{rel}: đổi {types[0]} thành {types[1]} chưa ghi được vào journal", [rel])


class Owners:
    """Ai sở hữu một đường dẫn, và những tệp khung biết nhưng giữ nguyên."""

    def __init__(self, installer: ModuleType, target: Path, pack: dict[str, Any] | None) -> None:
        self.installer = installer
        self.starter = {rel for rel, _ in installer.pack_tree(pack["id"], "starter")} if pack else set()
        self.managed = {rel for rel, _ in installer.pack_tree(pack["id"], "managed")} if pack else set()
        self.managed |= installer.pack_managed_paths(target)
        for record in installer.recorded_packs(target).values():
            listed = record.get("starter") if isinstance(record, dict) else None
            self.starter |= {rel for rel in listed or [] if isinstance(rel, str)}
        doc = installer.load_manifest_doc(target)
        groups = [doc.get(key) for key in ("files", "codex_files")]
        self.known = self.starter | self.managed | {rel for g in groups if isinstance(g, dict) for rel in g}

    def of(self, rel: str) -> str:
        if rel in (self.installer.MANIFEST, self.installer.MANIFEST_V2):
            return "manifest"
        rules = (
            ("proposal", rel.endswith(PROPOSAL)),
            ("framework", rel == ".xtemplates" or rel.startswith(".xtemplates/")),
            ("starter", rel in self.starter),
            ("managed", rel in self.managed),
            ("harness", f"{rel}/".startswith(HARNESS_ROOTS)),
        )
        return next((name for name, hit in rules if hit), "project")


ORDER = {"mkdir": 0, "create": 1, "replace": 1, "propose": 1, "delete": 3, "chmod": 4, "rmdir": 5, "keep": 6}


def _sort_key(op: Operation) -> tuple[int, int, str]:
    """Tạo thư mục từ ngoài vào, ghi tệp, manifest sau cùng trong nhóm ghi, rồi xoá tệp và thư mục từ trong ra."""
    depth = op["path"].count("/")
    return (
        2 if op["ownership"] == "manifest" else ORDER[op["kind"]],
        -depth if op["kind"] == "rmdir" else 0,
        op["path"],
    )


def _link(ops: list[Operation]) -> None:
    """Đánh số và nối phụ thuộc: tệp chờ thư mục cha được tạo, manifest chờ mọi thao tác ghi, xoá thư mục chờ con của nó."""
    ids: dict[str, str] = {}
    written: list[str] = []
    for n, op in enumerate(ops, 1):
        op["id"] = f"op-{n:04d}"
        parent = ids.get(str(Path(op["path"]).parent))
        op["depends_on"] = [parent] if parent else []
        if op["ownership"] == "manifest" and written:
            op["depends_on"] = [written[-1]]
        if op["kind"] == "rmdir":
            op["depends_on"] = [ids[rel] for rel in ids if str(Path(rel).parent) == op["path"]]
        if op["kind"] != "keep":
            ids[op["path"]] = op["id"]
            written.append(op["id"])


def operations(target: Path, shadow: Path, owners: Owners) -> list[Operation]:
    old, new = tree(target), tree(shadow)
    ops: list[Operation] = []
    device = target.lstat().st_dev
    for rel in sorted(old.keys() | new.keys()):
        before, after = old.get(rel), new.get(rel)
        if before is not None and before["type"] == "other" and after is None:
            continue  # tệp đặc biệt của dự án, không chép và không đụng
        if before != after:
            ops.append({"kind": _kind(rel, before, after), "path": rel, "before": before, "after": after})
            home = next(p for p in (target / rel).parents if p.exists())
            if home.lstat().st_dev != device:
                raise Stop("UNSUPPORTED", f"{rel}: nằm trên hệ tệp khác gốc dự án", [rel])
        elif rel in owners.known and before is not None and before["type"] != "dir":
            ops.append({"kind": "keep", "path": rel, "before": before, "after": after})
    for op in ops:
        op["ownership"] = owners.of(op["path"])
    ops.sort(key=_sort_key)
    _link(ops)
    return ops


@contextlib.contextmanager
def derived(installer: ModuleType, target: Path, options: dict[str, Any]) -> Iterator[tuple[dict[str, Any], Path]]:
    """Kế hoạch tính từ nguồn và đích lúc này, cùng cây đã cài thử chứa mọi byte sẽ ghi."""
    state, head = git_state(installer, target)
    try:
        pack = installer.load_pack(options["pack"]) if options["pack"] else None
    except ValueError as exc:
        raise Stop("UNSUPPORTED", f"--pack: {exc}") from exc
    problem = (
        installer.target_error(target, options["with_github"])
        or installer.pack_resume_error(target, pack)
        or installer.harness_hosts_error(options["harness"])
        or (None if options["preset"] in (None, *installer.INSTALL_PRESETS) else f"preset lạ: {options['preset']}")
    )
    if problem:
        raise Stop("UNSUPPORTED", problem)
    with tempfile.TemporaryDirectory(prefix="xt-plan-") as work:
        shadow = Path(work).resolve() / "project"
        _copy_project(installer, target, shadow, state)
        _run_installer(installer, shadow, options, pack)
        version = installer.source_version()
        manifest = look(target / installer.MANIFEST_V2)
        plan: dict[str, Any] = {
            "schema": SCHEMA,
            "engine_version": ENGINE,
            "source": {
                "framework_version": version,
                "pack_id": options["pack"],
                "pack_version": version if pack else None,  # gói phát hành cùng khung, chưa có phiên bản riêng
                "tree_sha256": source_digest(installer.SRC),
                "provenance": installer.load_manifest_doc(shadow).get("source"),
            },
            "target": {
                "root": str(target),
                "git_state": state,
                "head": head,
                "manifest_before_sha256": manifest["sha256"] if manifest else None,
            },
            "options": options,
            "operations": operations(target, shadow, Owners(installer, target, pack)),
        }
        plan["plan_digest"] = digest(plan)
        yield plan, shadow


# --- Đọc kế hoạch ---


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    doc = dict(pairs)
    if len(doc) != len(pairs):
        raise ValueError("khoá trùng")
    return doc


def _no_float(text: str) -> object:
    raise ValueError(f"số không nguyên: {text}")


def _plan_problem(doc: object) -> str | None:
    if not isinstance(doc, dict) or set(doc) != ENVELOPE or doc["schema"] != SCHEMA or doc["engine_version"] != ENGINE:
        return "không phải kế hoạch schema 2 của bộ cài này"
    if doc["plan_digest"] != digest(doc):
        return "plan_digest không khớp nội dung"
    options, target, ops = doc["options"], doc["target"], doc["operations"]
    if not isinstance(options, dict) or set(options) != set(OPTIONS):
        return "options sai khoá"
    if not all(isinstance(options[key], kind) for key, kind in OPTIONS.items()):
        return "options sai kiểu"
    if not isinstance(target, dict) or set(target) != TARGET_KEYS or not isinstance(doc["source"], dict):
        return "target hoặc source sai khoá"
    rows = ops if isinstance(ops, list) else [None]
    if any(not isinstance(op, dict) or set(op) != OPERATION_KEYS or not _inside(op["path"]) for op in rows):
        return "operations sai dạng hoặc có đường dẫn ra ngoài dự án"
    return None


def _inside(rel: object) -> bool:
    return isinstance(rel, str) and bool(rel) and not rel.startswith("/") and ".." not in Path(rel).parts


def read_plan(path: Path) -> dict[str, Any]:
    try:
        doc = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_duplicates,
            parse_float=_no_float,
            parse_constant=_no_float,
        )
    except (OSError, ValueError, RecursionError) as exc:
        raise Stop("INVALID_PLAN", f"không đọc được kế hoạch: {exc}") from exc
    problem = _plan_problem(doc)
    if problem:
        raise Stop("INVALID_PLAN", problem)
    plan: dict[str, Any] = doc
    return plan


# --- Ghi bền ---


def sync_dir(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_durable(path: Path, data: bytes, mode: int = 0o600) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
        os.fchmod(handle.fileno(), mode)
        handle.flush()
        os.fsync(handle.fileno())


def copy_entry(src: Path, dst: Path) -> None:
    """Chép một tệp hay liên kết cùng mode, ghi bền."""
    if src.is_symlink():
        os.symlink(os.readlink(src), dst)
    else:
        write_durable(dst, src.read_bytes(), stat.S_IMODE(src.stat().st_mode))


# --- Giao dịch ---


class Transaction:
    """Giao dịch đang mở ở `.xt-install/active`: kế hoạch, journal chỉ nối thêm, bản chờ ghi và bản sao lưu."""

    def __init__(self, target: Path) -> None:
        self.target = target
        self.home = target / STATE
        self.active = self.home / "active"
        doc = json.loads((self.active / "transaction.json").read_text(encoding="utf-8"))
        self.id: str = doc["transaction_id"]
        self.plan: dict[str, Any] = doc["plan"]
        self.ops: list[Operation] = [op for op in self.plan["operations"] if op["kind"] != "keep"]
        self.receipt = self.home / "receipts" / f"{self.id}.json"

    def note(self, **entry: str) -> None:
        with (self.active / "journal.jsonl").open("ab") as handle:
            handle.write(canonical(entry) + b"\n")
            handle.flush()
            os.fsync(handle.fileno())

    def notes(self, key: str) -> set[str]:
        """Giá trị `key` đã ghi bền; dòng cuối chưa có xuống dòng là ghi dở nên bỏ."""
        lines = (self.active / "journal.jsonl").read_bytes().split(b"\n")[:-1]
        return {entry[key] for entry in map(json.loads, lines) if key in entry}

    def activate(self) -> None:
        for op in self.ops:
            path = self.target / op["path"]
            if look(path) != op["before"]:
                raise Stop("STALE_PLAN", "tệp đổi trong lúc áp dụng", [op["path"]])
            self.note(intent=op["id"])
            self._do(op, path)
            sync_dir(path.parent)
        self.note(state="verifying")

    def _do(self, op: Operation, path: Path) -> None:
        staged = self.active / "stage" / op["id"]
        match op["kind"]:
            case "mkdir":
                os.rename(staged, path)
            case "delete":
                path.unlink()
            case "chmod":
                path.chmod(op["after"]["mode"])
            case "rmdir":
                _remove_dir(path)
            case _:
                os.replace(staged, path)

    def changed_after(self) -> list[str]:
        """Đường dẫn không còn đúng dấu vết sau cài."""
        ops = self.plan["operations"]
        return [op["path"] for op in ops if look(self.target / op["path"]) != op["after"]]

    def commit(self) -> str:
        if not self.receipt.exists():
            manifest = next(
                (op["after"] for op in self.plan["operations"] if op["path"].endswith("/manifest.json")), None
            )
            self.receipt.parent.mkdir(exist_ok=True)
            doc = {
                "transaction_id": self.id,
                "plan_digest": self.plan["plan_digest"],
                "tree_sha256": self.plan["source"]["tree_sha256"],
                "manifest_after_sha256": manifest["sha256"] if manifest else None,
                "state": "committed",
                "verified_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            }
            draft = self.active / "receipt.json"
            write_durable(draft, json.dumps(doc, indent=2, sort_keys=True).encode("utf-8") + b"\n", 0o644)
            os.replace(draft, self.receipt)
            sync_dir(self.receipt.parent)
        return self.close("committed")

    def close(self, state: str) -> str:
        """Ghi bền trạng thái cuối rồi mới dọn bản sao lưu."""
        self.note(state=state)
        trash = self.home / f"trash-{self.id}"
        os.rename(self.active, trash)
        sync_dir(self.home)
        shutil.rmtree(trash)
        return state

    def conflicts(self, started: set[str]) -> list[str]:
        """Đường dẫn đã đụng tới mà nay khác cả hai dấu vết, và tệp lạ nằm trong thư mục do giao dịch tạo."""
        ours = {op["path"] for op in self.ops}
        out = []
        for op in self.ops:
            if op["id"] not in started:
                continue
            path = self.target / op["path"]
            now = look(path)
            if now not in (op["before"], op["after"]):
                out.append(op["path"])
            elif op["kind"] == "mkdir" and now is not None:
                names = (f"{op['path']}/{name}" for name in os.listdir(path) if name != "__pycache__")
                out += [rel for rel in names if rel not in ours]
        return sorted(out)

    def roll_back(self) -> str:
        started = self.notes("intent")
        found = self.conflicts(started)
        if found:
            raise Stop(
                "MANUAL_CONFLICT",
                f"tệp bị sửa ngoài giao dịch nên không đè; bản cũ ở {self.active / 'backup'}. Đưa tệp về bản cũ hoặc bản "
                "mới, chuyển tệp lạ ra chỗ khác, rồi chạy lại --recover",
                found,
            )
        self.note(state="restoring")
        self.receipt.unlink(missing_ok=True)
        for op in reversed(self.ops):
            if op["id"] in started:
                self._undo(op, self.target / op["path"])
        return self.close("restored")

    def _undo(self, op: Operation, path: Path) -> None:
        before = op["before"]
        if look(path) == before:
            return
        spare = self.active / "undo"
        match op["kind"]:
            case "mkdir":
                _remove_dir(path)
            case "chmod":
                path.chmod(before["mode"])
            case "rmdir":
                spare.mkdir(exist_ok=True)
                spare.chmod(before["mode"])
                os.rename(spare, path)
            case _ if before is None:
                path.unlink()
            case _:
                spare.unlink(missing_ok=True)
                copy_entry(self.active / "backup" / op["id"], spare)
                if look(spare) != before:
                    raise Stop("MANUAL_CONFLICT", "bản sao lưu không còn nguyên vẹn, không dùng để đè", [op["path"]])
                os.replace(spare, path)
        sync_dir(path.parent)

    def settle(self) -> str:
        """Đưa giao dịch dở về `committed` hoặc `restored`; gọi lại bao nhiêu lần cũng ra cùng kết quả."""
        states = self.notes("state")
        for final in ("restored", "committed"):
            if final in states:
                return self.close(final)
        if "verifying" in states and "restoring" not in states and not self.changed_after():
            return self.commit()
        return self.roll_back()


def _remove_dir(path: Path) -> None:
    shutil.rmtree(path / "__pycache__", ignore_errors=True)  # bytecode không nằm trong ảnh chụp
    path.rmdir()


def sweep(home: Path) -> None:
    """Dọn phần chưa mở thành giao dịch hoặc đã xong; `active` và biên nhận không bị đụng."""
    for pattern in ("prepare-*", "trash-*"):
        for path in home.glob(pattern):
            shutil.rmtree(path)


def open_transaction(target: Path, plan: dict[str, Any], shadow: Path) -> Transaction:
    """Chuẩn bị xong hết ở `prepare-*` rồi mới đổi tên thành `active`: đứt trước đó thì coi như chưa có gì xảy ra."""
    home = target / STATE
    home.mkdir(exist_ok=True)
    write_durable(home / ".gitignore", b"*\n", 0o644)
    sweep(home)
    transaction_id = uuid.uuid4().hex
    work = home / f"prepare-{transaction_id}"
    for name in ("stage", "backup"):
        (work / name).mkdir(parents=True)
    for op in plan["operations"]:
        if op["kind"] == "mkdir":
            (work / "stage" / op["id"]).mkdir()
            (work / "stage" / op["id"]).chmod(op["after"]["mode"])
        elif op["kind"] in ("create", "replace", "propose"):
            copy_entry(shadow / op["path"], work / "stage" / op["id"])
        if op["kind"] in ("replace", "propose", "delete") and op["before"]:
            saved = work / "backup" / op["id"]
            copy_entry(target / op["path"], saved)
            if look(saved) != op["before"]:
                raise Stop("STALE_PLAN", "tệp đổi trong lúc sao lưu", [op["path"]])
    write_durable(work / "transaction.json", canonical({"transaction_id": transaction_id, "plan": plan}))
    write_durable(work / "journal.jsonl", canonical({"state": "prepared"}) + b"\n")
    for folder in (work / "stage", work / "backup", work):
        sync_dir(folder)
    os.rename(work, home / "active")
    sync_dir(home)
    return Transaction(target)


@contextlib.contextmanager
def locked(target: Path) -> Iterator[None]:
    """Cùng khoá `flock` trên thư mục đích với đường cài mặc định, nên hai đường không bao giờ ghi cùng lúc."""
    fd = os.open(target, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Stop("TARGET_BUSY", "một lần cài khác đang chạy vào đích này") from exc
        yield
    finally:
        os.close(fd)


def pending(target: Path) -> bool:
    return (target / STATE / "active").is_dir()


def _committed(target: Path, plan: dict[str, Any]) -> str | None:
    """Mã giao dịch đã cài đúng kế hoạch này và đích còn nguyên dấu vết sau cài."""
    for path in sorted((target / STATE / "receipts").glob("*.json")):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        same = receipt["plan_digest"] == plan["plan_digest"]
        if same and all(look(target / op["path"]) == op["after"] for op in plan["operations"]):
            return str(receipt["transaction_id"])
    return None


def _check_target(installer: ModuleType, target: Path, plan: dict[str, Any]) -> None:
    if plan["target"]["root"] != str(target):
        raise Stop("STALE_PLAN", f"kế hoạch lập cho {plan['target']['root']}", ["."])
    if [*git_state(installer, target)] != [plan["target"]["git_state"], plan["target"]["head"]]:
        raise Stop("STALE_PLAN", "HEAD của dự án đã đổi từ lúc lập kế hoạch", ["HEAD"])
    moved = [op["path"] for op in plan["operations"] if look(target / op["path"]) != op["before"]]
    if moved:
        raise Stop("STALE_PLAN", "tệp đã đổi từ lúc lập kế hoạch; giữ nguyên, hãy lập lại", moved)


def _check_derived(plan: dict[str, Any], fresh: dict[str, Any]) -> None:
    if plan["source"] != fresh["source"]:
        raise Stop("SOURCE_MISMATCH", "nguồn khung khác lúc lập kế hoạch")
    if plan["operations"] != fresh["operations"]:
        rows = [{canonical(op): op["path"] for op in doc["operations"]} for doc in (plan, fresh)]
        paths = sorted({rows[i][key] for i, j in ((0, 1), (1, 0)) for key in rows[i].keys() - rows[j].keys()})
        raise Stop("OWNERSHIP_CONFLICT", "thao tác suy từ nguồn và đích lúc này khác kế hoạch; hãy lập lại", paths)


def apply(installer: ModuleType, target: Path, plan: dict[str, Any]) -> dict[str, Any]:
    if pending(target):
        raise Stop("RECOVERY_REQUIRED", "còn một giao dịch dở; chạy --recover trước")
    done = _committed(target, plan)
    if done:
        return {"state": "committed", "transaction_id": done}
    if source_digest(installer.SRC) != plan["source"].get("tree_sha256"):
        raise Stop("SOURCE_MISMATCH", "tệp của khung khác lúc lập kế hoạch")
    _check_target(installer, target, plan)
    with derived(installer, target, plan["options"]) as (fresh, shadow):
        _check_derived(plan, fresh)
        transaction = open_transaction(target, plan, shadow)
    why: dict[str, Any] = {}
    try:
        transaction.activate()
    except (Stop, OSError) as exc:
        why = _reason(exc)
    try:
        state = transaction.settle()
        return {"state": state, "transaction_id": transaction.id, **(why if state == "restored" else {})}
    except (Stop, OSError) as exc:
        return {"state": "recovery_required", "transaction_id": transaction.id, **_reason(exc)}


def recover(target: Path) -> dict[str, Any]:
    if not pending(target):
        sweep(target / STATE)
        return {"state": "clean", "transaction_id": None}
    transaction = Transaction(target)
    digest_ = transaction.plan["plan_digest"]
    try:
        return {"state": transaction.settle(), "transaction_id": transaction.id, "plan_digest": digest_}
    except Stop as exc:
        found = {"state": "recovery_required", "transaction_id": transaction.id, "plan_digest": digest_}
        return found | _reason(exc)


def _reason(exc: Stop | OSError) -> dict[str, Any]:
    if isinstance(exc, Stop):
        return {"reason": exc.reason, "detail": exc.detail, "paths": exc.paths}
    return {"reason": "IO_ERROR", "detail": str(exc), "paths": [str(exc.filename)] if exc.filename else []}


# --- Dòng lệnh ---


def flags_error(args: argparse.Namespace) -> str | None:
    """Ba chế độ loại trừ nhau. `--apply-plan` và `--recover` lấy mọi lựa chọn từ kế hoạch nên không nhận cờ nào khác."""
    modes = [flag for flag in ("write_plan", "apply_plan", "recover") if getattr(args, flag) not in (None, False)]
    allowed = {"target", *modes[:1]}
    if modes[0] == "write_plan":
        allowed |= {"force_harness", "no_harness", "label", "with_github", "preset", "harness", "pack"}
        allowed |= {"codex_models", "no_git_hooks", "stage_init"}
    extra = [name for name, value in vars(args).items() if name not in allowed and value not in (None, False, "")]
    shown = ", ".join(f"--{name.replace('_', '-')}" for name in extra)
    return f"--{modes[0].replace('_', '-')} không đi cùng {shown}" if extra else None


def write_plan(installer: ModuleType, target: Path, args: argparse.Namespace, hosts: list[str]) -> dict[str, Any]:
    path = Path(args.write_plan).resolve()
    if path.is_relative_to(target):
        raise Stop("INVALID_PLAN", "tệp kế hoạch phải nằm ngoài dự án đích")
    if args.stage_init:
        raise Stop("UNSUPPORTED", "--stage-init ghi sổ giai đoạn ngoài journal; chạy `xt.py stage init` sau khi cài")
    if installer.git_hooks_plan(target, args.no_harness, args.no_git_hooks)["action"] != "skipped":
        raise Stop("UNSUPPORTED", "git hook nằm ngoài cây dự án nên chưa ghi được vào journal; thêm --no-git-hooks")
    if pending(target):
        raise Stop("RECOVERY_REQUIRED", "còn một giao dịch dở; chạy --recover trước")
    options = {
        "force_harness": args.force_harness,
        "no_harness": args.no_harness,
        "with_github": args.with_github,
        "codex_models": bool(installer.CODEX_MODELS),
        "label": args.label,
        "preset": args.preset,
        "pack": args.pack,
        "harness": hosts,
    }
    with derived(installer, target, options) as (plan, _shadow):
        data = json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    installer.write_bytes_atomic(path, data.encode("utf-8"))
    counts: dict[str, int] = {}
    for op in plan["operations"]:
        counts[op["kind"]] = counts.get(op["kind"], 0) + 1
    return {"state": "planned", "plan_digest": plan["plan_digest"], "operations": counts}


def _execute(installer: ModuleType, target: Path, args: argparse.Namespace, hosts: list[str]) -> dict[str, Any]:
    if sys.platform != "linux":
        raise Stop("UNSUPPORTED", "cài theo giao dịch mới kiểm trên Linux; hãy dùng đường cài mặc định")
    if not target.is_dir():
        raise Stop("UNSUPPORTED", f"không phải thư mục: {target}")
    with locked(target):
        if args.recover:
            return recover(target)
        if args.write_plan is not None:
            return write_plan(installer, target, args, hosts)
        plan = read_plan(Path(args.apply_plan))
        try:
            return {"plan_digest": plan["plan_digest"], **apply(installer, target, plan)}
        except (Stop, OSError) as exc:
            return {"state": "refused", "plan_digest": plan["plan_digest"], **_reason(exc)}


def run(installer: ModuleType, args: argparse.Namespace, hosts: list[str]) -> int:
    """In một JSON: `state`, `reason`, `plan_digest`, `transaction_id`. Thoát 0 = trạng thái cuối đã kiểm; 1 = lỗi ghi hoặc còn
    giao dịch dở; 2 = tiền điều kiện chưa đạt."""
    result: dict[str, Any] = {"reason": None, "plan_digest": None, "transaction_id": None}
    try:
        result |= _execute(installer, Path(args.target).resolve(), args, hosts)
    except (Stop, OSError) as exc:
        result |= {"state": "refused", **_reason(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["reason"] is None else 1 if result["reason"] in UNFINISHED else 2
