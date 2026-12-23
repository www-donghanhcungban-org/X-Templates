"""Pilot dự án đích: cài → nâng → lùi trên starter web-api-ts và brownfield có tệp chủ đã sửa (T-5426, DE-I14).

Bốn ô theo research/2026-12-10-deterministic-engineering-plan.md §5 (S/M/L): greenfield S và M (`install.py --new
--pack web-api-ts`, compose theo quy mô), brownfield M và L (fixture `tests/fixtures/deterministic-target/brownfield/`
có AGENTS.md, CLAUDE.md, xt.yaml, BLUEPRINT.md, PROGRESS.md, CI do chủ đã sửa). Mỗi ô chạy `install.py` thật bằng tiến
trình con ở thư mục tạm `xt-dtp-*`: cài bản cũ → (chủ sửa) → nâng bằng bản hiện tại → lùi bằng bản cũ. Bản cũ là bản sao
của khung kèm `old_delta` của `matrix.json` (ADR-0068: lùi bản = cài lại bằng bản khung cũ).

Bất biến DE-I14: tệp do khung quản lý trở về đúng digest sau lùi; tệp chủ giữ nguyên byte (riêng xt.yaml chỉ được nối
thêm dòng chú thích); xung đột được báo bằng `<tệp>.xtemplates-new`; không ghi ngoài thư mục tạm của ô. Khi có bubblewrap,
tiến trình cài chạy trong namespace gắn mọi thứ ngoài thư mục ô ở chế độ chỉ đọc (môi trường tự từ chối ghi); không có thì
chỉ kiểm bằng so sánh trước/sau (báo rõ ở `environment.isolation`).

Báo cáo mỗi ô: môi trường, layout, phiên bản nguồn/đích, digest trước/sau và từng capability với trạng thái `pass` ·
`fail` · `not-run` · `unsupported` · `fixture-only` kèm lý do — không có "xanh giả": ô chưa chạy được ghi `not-run`.
`python3 tests/test_deterministic_target.py --report` in báo cáo JSON; không cờ thì chạy unittest.
"""

from __future__ import annotations

import errno
import fcntl
import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock as mock
from collections.abc import Callable, Iterator
from contextlib import contextmanager, redirect_stderr
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install

FIXTURES = HERE / "fixtures" / "deterministic-target"
HANG = 300  # hạn chống treo của một tiến trình con (giây), không phải trần tốc độ
SOURCE_ITEMS = (
    "framework",
    "research",
    "scripts",
    ".claude",
    ".github",
    "VERSION",
    "xt.yaml",
    "CHANGELOG.md",
    "CHANGELOG-ARCHIVE.md",
)
MIN_VERSION_LINE_RE = re.compile(r"^claude_min_version: \d+\.\d+\.\d+$", re.M)
STATUSES = ("pass", "fail", "not-run", "unsupported", "fixture-only")
PACK = "web-api-ts"
FRAME_RE = re.compile(r'\s*File ".+", line \d+')  # khung của traceback Python
FIXED_DATE = "2026-12-13T00:00:00+00:00"
BUSY = "một lần cài khác đang chạy"
# Tệp tạm của PROGRESS.md mang SHA HEAD của repo dự án: đổi khi cài lại theo trạng thái git, không theo bản khung.
STAMPED = ("PROGRESS.md",)
# Thử tạo một thư mục ngoài ô: mount chỉ đọc trả EROFS (errno 30) → 40; tạo được (không cô lập) → dọn rồi 41.
PROBE_CODE = """import os, sys
path = '/xt-dtp-probe'
try:
    os.mkdir(path)
except OSError as exc:
    sys.exit(40 if exc.errno == 30 else 41)
os.rmdir(path)
sys.exit(41)
"""

# Mutant của installer (chỉ ở bản sao dưới thư mục tạm): `install.py` đúng phải làm pilot đỏ khi bị hỏng theo cách này.
MUTANTS = {
    "overwrite-owner": (
        '    if installed_hash is None:\n        return "updated-new"\n',
        '    if installed_hash is None:\n        return "updated"\n',
    ),
    "rollback-noop": (
        '        return "updated" if yaml_policy_unchanged(current, data, preserve_yaml_policy) else "updated-new"\n',
        '        return "kept"\n',
    ),
}


def load_matrix() -> dict[str, Any]:
    matrix: dict[str, Any] = json.loads((FIXTURES / "matrix.json").read_text(encoding="utf-8"))
    return matrix


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_digests(root: Path, skip: tuple[str, ...] = (".git",)) -> dict[str, str]:
    """Digest từng tệp dưới `root` (không đi theo symlink: nội dung liên kết là mục tiêu của nó); bỏ thư mục `skip` ở gốc."""
    found: dict[str, str] = {}
    for current, dirs, names in os.walk(root):
        here = Path(current)
        if here == root:
            dirs[:] = [d for d in dirs if d not in skip]
        for name in names:
            path = here / name
            rel = path.relative_to(root).as_posix()
            data = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
            found[rel] = hashlib.sha256(data).hexdigest()
    return found


def aggregate(digests: dict[str, str]) -> str:
    """Một digest cho cả tập tệp (đường dẫn + digest, theo thứ tự) — để so trước/sau và ghi vào báo cáo."""
    joined = "\n".join(f"{rel} {digest}" for rel, digest in sorted(digests.items()))
    return hashlib.sha256(joined.encode()).hexdigest()


LOCAL_STATE = (".claude/worktrees", ".claude/settings.local.json", ".autopilot", ".xt-history", ".venv")


def source_ignore(root: Path) -> Callable[[str, list[str]], set[str]]:
    """Bộ lọc `copytree` cho bản sao nguồn khung: bỏ rác sinh ra (`__pycache__`, `node_modules`, `.git`) và trạng thái cục bộ
    bị git bỏ qua (`LOCAL_STATE`, tính từ gốc `root`). `.claude/worktrees/` có thể nặng cả GB — chép nó vào `/tmp` (tmpfs)
    nhiều bản song song làm cổng commit hết chỗ (T-5622); bản cũ nguồn khung chỉ cần tệp khung."""
    generated = shutil.ignore_patterns("__pycache__", "*.pyc", "node_modules", ".git")
    local = {(root / rel).as_posix() for rel in LOCAL_STATE}

    def ignore(directory: str, names: list[str]) -> set[str]:
        skipped = set(generated(directory, names))
        skipped.update(name for name in names if (Path(directory) / name).as_posix() in local)
        return skipped

    return ignore


def copy_source(
    dest: Path, version: str | None, delta: list[dict[str, str]], mutant: str | None = None, root: Path = ROOT
) -> Path:
    """Bản sao khung ở `dest` để chạy `install.py` từ đó (`SRC` = cha của `scripts/`). `delta` biến bản sao thành 'bản cũ',
    `mutant` hỏng cố ý một chỗ của installer (phải khớp đúng một lần — không khớp là lỗi của test, không phải kết quả)."""
    ignore = source_ignore(root)
    dest.mkdir(parents=True)
    for name in SOURCE_ITEMS:
        src = root / name
        if src.is_dir():
            shutil.copytree(src, dest / name, ignore=ignore, symlinks=True)
        elif src.is_file():
            shutil.copy2(src, dest / name)
    for item in delta:
        path = dest / item["path"]
        path.write_text(path.read_text(encoding="utf-8") + item["append"], encoding="utf-8")
    if version is not None:
        (dest / "VERSION").write_text(version + "\n", encoding="utf-8")
    if mutant is not None:
        find, replace = MUTANTS[mutant]
        script = dest / "scripts" / "install.py"
        text = script.read_text(encoding="utf-8")
        if text.count(find) != 1:
            raise AssertionError(f"mutant {mutant}: mẫu cần thay khớp {text.count(find)} lần (phải đúng 1)")
        script.write_text(text.replace(find, replace), encoding="utf-8")
    return dest


@dataclass
class Run:
    """Kết quả một lệnh: argv, exit, stdout/stderr (`dump()` làm thông điệp khi khẳng định trượt)."""

    argv: list[str]
    exit: int
    out: str
    err: str

    @property
    def text(self) -> str:
        return self.out + self.err

    def dump(self) -> str:
        return f"{' '.join(self.argv)}\nexit={self.exit}\n--- stdout\n{self.out}\n--- stderr\n{self.err}"


def completed(argv: list[str], proc: subprocess.CompletedProcess[str]) -> Run:
    return Run(argv, proc.returncode, proc.stdout, proc.stderr)


@dataclass(frozen=True)
class Isolation:
    """Cách cô lập tiến trình con: `bwrap` (mọi thứ ngoài thư mục ô chỉ đọc — môi trường tự từ chối ghi) hoặc `none`."""

    mode: str
    reason: str

    @classmethod
    def probe(cls) -> Isolation:
        tool = shutil.which("bwrap")
        if tool is None:
            return cls("none", "không có bubblewrap (bwrap) trên PATH — chỉ kiểm bằng so sánh trước/sau")
        base = [tool, "--unshare-user", "--ro-bind", "/", "/"]
        try:
            probe = subprocess.run(
                [*base, sys.executable, "-c", PROBE_CODE], capture_output=True, text=True, timeout=60, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return cls("none", f"bwrap không chạy được: {exc!r}")
        if probe.returncode == 40:
            return cls("bwrap", "bwrap --ro-bind / / + --bind <thư mục ô>: ghi ngoài ô trả EROFS")
        detail = probe.stderr.strip().splitlines()[:1]
        return cls("none", f"bwrap không dựng được namespace chỉ đọc (exit {probe.returncode}) {detail}")

    def wrap(self, argv: list[str], base: Path, shared: Path) -> list[str]:
        """`shared` (chứa bản sao khung) chỉ đọc, `base` (thư mục ô, nằm trong `shared`) ghi được, phần còn lại chỉ đọc."""
        if self.mode != "bwrap":
            return argv
        mounts = ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp"]
        mounts += ["--ro-bind", str(shared), str(shared), "--bind", str(base), str(base)]
        return ["bwrap", "--unshare-user", "--unshare-pid", "--die-with-parent", *mounts, *argv]


def no_gh(shared: Path) -> Path:
    """Thư mục chứa `gh` giả luôn thoát 1. Ở commit phát hành đã gắn thẻ, trình cài gọi `gh attestation verify`: lệnh thật
    cần mạng và ghi trạng thái vào HOME, làm `no-write-outside` đỏ (CI main ở v3.43.0, T-5801)."""
    folder = shared / "no-gh"
    folder.mkdir(parents=True, exist_ok=True)
    stub = folder / "gh"
    stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    stub.chmod(0o755)
    return folder


class Sandbox:
    """Thư mục ô `base` = repo/ + home/ + tmp/. Tiến trình con thấy HOME và TMPDIR trong đây, git không đọc cấu hình máy."""

    def __init__(self, base: Path, isolation: Isolation, shared: Path) -> None:
        self.base, self.isolation, self.shared = base, isolation, shared
        self.repo, self.home, self.tmp = base / "repo", base / "home", base / "tmp"
        for path in (self.repo, self.home, self.tmp):
            path.mkdir(parents=True)
        # COVERAGE_*: CI đo coverage cả tiến trình con (COVERAGE_PROCESS_START) và ghi dữ liệu vào thư mục ngoài ô; trong
        # bwrap thư mục đó chỉ đọc nên mỗi tiến trình con in OSError EROFS với tên tệp ngẫu nhiên (thấy ở CI của #1219).
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE", "XT_", "COVERAGE"))}
        env.update(
            PATH=os.pathsep.join([str(no_gh(shared)), env.get("PATH", os.defpath)]),
            HOME=str(self.home),
            TMPDIR=str(self.tmp),
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_SYSTEM=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CEILING_DIRECTORIES=str(base),
            GIT_AUTHOR_DATE=FIXED_DATE,  # commit của fixture có SHA như nhau ở mọi ô (PROGRESS.md đóng dấu SHA HEAD)
            GIT_COMMITTER_DATE=FIXED_DATE,
            PYTHONDONTWRITEBYTECODE="1",
            XT_SLOTS="0",
            XT_HISTORY="off",
        )
        self.env = env

    def exec(self, argv: list[str]) -> Run:
        full = self.isolation.wrap(argv, self.base, self.shared)
        options: dict[str, Any] = {"cwd": self.base, "env": self.env, "stdin": subprocess.DEVNULL, "encoding": "utf-8"}
        proc = subprocess.run(full, capture_output=True, text=True, timeout=HANG, check=False, **options)
        return completed(argv, proc)

    def spawn(self, argv: list[str]) -> subprocess.Popen[str]:
        options: dict[str, Any] = {"cwd": self.base, "env": self.env, "stdin": subprocess.DEVNULL, "encoding": "utf-8"}
        wrapped = self.isolation.wrap(argv, self.base, self.shared)
        return subprocess.Popen(wrapped, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **options)

    def git(self, *args: str) -> Run:
        ident = ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false"]
        run = self.exec(["git", "-C", str(self.repo), "-c", "core.hooksPath=" + os.devnull, *ident, *args])
        if run.exit != 0:
            raise AssertionError(run.dump())
        return run

    def installer(self, source: Path, label: str | None, *flags: str) -> list[str]:
        label_args = ["--label", label] if label else []
        return [sys.executable, str(source / "scripts" / "install.py"), str(self.repo), *label_args, *flags]

    def install(self, source: Path, label: str | None, *flags: str) -> Run:
        return self.exec(self.installer(source, label, *flags))

    def outside_changes(self) -> list[str]:
        """Dấu vết ghi ngoài repo/ trong thư mục ô: HOME và TMPDIR phải còn trống, không có mục lạ cạnh repo/."""
        problems = [f"mục lạ ở ô: {p.name}" for p in self.base.iterdir() if p.name not in ("repo", "home", "tmp")]
        for area in (self.home, self.tmp):
            problems += [f"{area.name}/{p.name} bị ghi" for p in area.iterdir()]
        return problems


def violations(repo: Path, owner: dict[str, bytes], append_only: tuple[str, ...]) -> list[str]:
    """Tệp chủ đã đổi byte (DE-I14). Riêng `append_only`: byte cũ phải còn nguyên ở đầu tệp, phần nối thêm chỉ là dòng trống
    hoặc dòng chú thích `# …` (xt.yaml nhận khoá mới của khung dạng chú thích), và đúng một khoá có hiệu lực mà installer được
    điền: `claude_min_version: X.Y.Z` (ADR-0184)."""
    found: list[str] = []
    for rel, before in sorted(owner.items()):
        path = repo / rel
        now = path.read_bytes() if path.is_file() else None
        if now == before:
            continue
        if now is None:
            found.append(f"{rel}: bị xoá")
        elif rel not in append_only or not now.startswith(before):
            found.append(
                f"{rel}: đổi byte (sha256 {hashlib.sha256(before).hexdigest()[:12]} → {hashlib.sha256(now).hexdigest()[:12]})"
            )
        elif any(
            line.strip() and not line.lstrip().startswith("#")
            for line in MIN_VERSION_LINE_RE.sub("", now[len(before) :].decode(), count=1).splitlines()
        ):
            found.append(f"{rel}: phần nối thêm có dòng không phải chú thích")
    return found


def manifest_doc(repo: Path) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads((repo / ".xtemplates" / "manifest.json").read_text(encoding="utf-8"))
    return doc


def manifest_files(repo: Path) -> dict[str, str]:
    doc = manifest_doc(repo)
    files: dict[str, str] = {**doc.get("codex_files", {}), **doc["files"]}  # tệp adapter Codex có khoá riêng
    return files


def managed_state(repo: Path, owner: dict[str, bytes]) -> dict[str, str]:
    """Digest tệp do khung quản lý (khoá `files` của manifest) đang có trên đĩa, trừ tệp chủ."""
    state = {}
    for rel in manifest_files(repo):
        path = repo / rel
        if rel not in owner and rel not in STAMPED and path.is_file():
            state[rel] = sha256_file(path)
    return state


def tool_version(argv: list[str]) -> str | None:
    if shutil.which(argv[0]) is None:
        return None
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (
        (proc.stdout or proc.stderr).strip().splitlines()[0]
        if proc.returncode == 0 and (proc.stdout or proc.stderr).strip()
        else None
    )


def environment(isolation: Isolation) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="xt-dtp-env-") as raw:
        probe = Path(raw)
        (probe / "a").write_text("x", encoding="utf-8")
        case_sensitive = not (probe / "A").exists()
        try:
            (probe / "link").symlink_to("a")
            symlinks = (probe / "link").is_symlink()
        except OSError:
            symlinks = False
    return {
        "os": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "git": tool_version(["git", "--version"]),
        "node": tool_version(["node", "--version"]),
        "pnpm": tool_version(["pnpm", "--version"]),
        "isolation": {"mode": isolation.mode, "reason": isolation.reason},
        "case_sensitive_fs": case_sensitive,
        "symlinks": symlinks,
    }


@dataclass
class Sources:
    old: Path
    new: Path
    labels: dict[str, str]


def cap(status: str, reason: str) -> dict[str, str]:
    if status not in STATUSES:
        raise AssertionError(f"trạng thái lạ: {status}")
    return {"status": status, "reason": reason}


def check(ok: bool, good: str, bad: str) -> dict[str, str]:
    return cap("pass", good) if ok else cap("fail", bad)


class Cell:
    """Chạy một ô và dựng báo cáo của nó. `old_source`/`rollback_source` cho phép thay bản cũ bằng bản hỏng (ca âm)."""

    def __init__(
        self,
        spec: dict[str, Any],
        sources: Sources,
        isolation: Isolation,
        base: Path,
        rollback_source: Path | None = None,
    ) -> None:
        self.spec, self.sources, self.isolation = spec, sources, isolation
        self.sb = Sandbox(base, isolation, sources.old.parent)
        self.rollback_source = rollback_source or sources.old
        self.matrix = load_matrix()
        self.steps: list[dict[str, Any]] = []
        self.runs: dict[str, Run] = {}
        self.owner: dict[str, bytes] = {}
        self.states: dict[str, dict[str, str]] = {}
        self.trees: dict[str, dict[str, str]] = {}
        self.owner_problems: dict[str, list[str]] = {}
        self.caps: dict[str, dict[str, str]] = {}

    # ------------------------------------------------------------------ dựng và chạy

    @property
    def greenfield(self) -> bool:
        return bool(self.spec["layout"] == "greenfield")

    @property
    def flags(self) -> list[str]:
        flags: list[str] = self.spec["flags"]
        return flags

    def step(self, name: str, run: Run, source: Path, label: str) -> None:
        self.runs[name] = run
        self.steps.append({"step": name, "exit": run.exit, "source": label, "installer": str(source.name)})

    def materialize_brownfield(self) -> None:
        brown = FIXTURES / "brownfield"
        shutil.copytree(brown / "common", self.sb.repo, symlinks=True, dirs_exist_ok=True)
        shutil.copytree(brown / self.spec["fixture"], self.sb.repo, symlinks=True, dirs_exist_ok=True)
        for rel in self.matrix["owner_crlf"]:
            path = self.sb.repo / rel
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.sb.git("init", "-q", "-b", "main")
        self.sb.git("add", "-A")
        self.sb.git("commit", "-q", "-m", "chore: dự án có sẵn của chủ")
        self.owner = {rel: (self.sb.repo / rel).read_bytes() for rel in tree_digests(self.sb.repo)}

    def first_install(self) -> None:
        labels, old = self.sources.labels, self.sources.old
        if self.greenfield:
            argv = self.sb.installer(
                old, None, "--new", "--pack", PACK, "--idea", "Ghi chú nhóm (pilot)", "--name", "pilot"
            )
            argv += ["--scale", self.spec["scale"]]
            run = self.sb.exec(argv)
        else:
            self.materialize_brownfield()
            run = self.sb.install(old, labels["old"], *self.flags)
        self.step("install", run, old, labels["old"])

    def owner_edit_greenfield(self) -> None:
        """Chủ sửa AGENTS.md và một tệp starter; từ đây starter là của chủ, ghi nhận digest để so sau nâng/lùi."""
        for rel, extra in self.spec["owner_edits"].items():
            path = self.sb.repo / rel
            path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")
        starter = manifest_doc(self.sb.repo)["packs"][PACK]["starter"]
        for rel in {*starter, "AGENTS.md", "xt.yaml"}:
            self.owner[rel] = (self.sb.repo / rel).read_bytes()

    def run(self) -> dict[str, Any]:
        labels = self.sources.labels
        self.first_install()
        if self.runs["install"].exit != 0:
            raise AssertionError(f"ô {self.spec['id']}: cài lần đầu hỏng\n{self.runs['install'].dump()}")
        if self.greenfield:
            self.owner_edit_greenfield()
        self.states["install"] = managed_state(self.sb.repo, self.owner)
        self.trees["install"] = tree_digests(self.sb.repo)
        self.step(
            "upgrade", self.sb.install(self.sources.new, labels["new"], *self.flags), self.sources.new, labels["new"]
        )
        self.states["upgrade"] = managed_state(self.sb.repo, self.owner)
        self.owner_problems["upgrade"] = violations(self.sb.repo, self.owner, tuple(self.matrix["owner_append_only"]))
        self.step(
            "rollback",
            self.sb.install(self.rollback_source, labels["old"], *self.flags),
            self.rollback_source,
            labels["old"],
        )
        self.states["rollback"] = managed_state(self.sb.repo, self.owner)
        self.trees["rollback"] = tree_digests(self.sb.repo)
        self.owner_problems["rollback"] = violations(self.sb.repo, self.owner, tuple(self.matrix["owner_append_only"]))
        self.step(
            "reinstall",
            self.sb.install(self.rollback_source, labels["old"], *self.flags),
            self.rollback_source,
            labels["old"],
        )
        self.trees["reinstall"] = tree_digests(self.sb.repo)
        self.assess()
        return self.report()

    # ------------------------------------------------------------------ chấm capability

    def installed_label(self) -> str:
        return (self.sb.repo / ".xtemplates" / "VERSION").read_text(encoding="utf-8").strip()

    def assess(self) -> None:
        self.caps = {
            "install": self.cap_install(),
            "compose": self.cap_compose(),
            "starter-copy": self.cap_starter(),
            "managed-in-place": self.cap_managed(),
            "conflict-reported": self.cap_conflict(),
            "owner-files-kept": self.cap_owner(),
            "upgrade": self.cap_upgrade(),
            "rollback": self.cap_rollback(),
            "reinstall-idempotent": self.cap_idempotent(),
            "no-write-outside": self.cap_outside(),
            "concurrent-install": cap("not-run", "chỉ kiểm ở ô BF-M (một ô đủ cho cùng installer)"),
            "gate-real-work": self.cap_gate(),
        }
        if self.spec["id"] == "BF-L":
            self.caps["critical-policy-kept"] = self.cap_policy()
            self.caps["adapter-files:codex"] = self.cap_adapter_files()
            self.caps["adapter-live:codex"] = cap(
                "fixture-only", "chỉ kiểm tệp sinh cho Codex; không có host Codex chạy thật trong pilot"
            )

    def cap_install(self) -> dict[str, str]:
        run, repo = self.runs["install"], self.sb.repo
        have = all(
            (repo / rel).exists()
            for rel in (".xtemplates/manifest.json", ".xtemplates/scripts/xt.py", "xt.yaml", "AGENTS.md")
        )
        label_ok = self.installed_label() == self.sources.labels["old"] or self.greenfield
        return check(
            run.exit == 0 and have and label_ok,
            "install.py thoát 0, manifest và công cụ có mặt",
            f"install exit {run.exit} hoặc thiếu tệp\n{run.dump()}",
        )

    def blueprint_head(self) -> str:
        return (self.sb.repo / "BLUEPRINT.md").read_text(encoding="utf-8").split("---\n")[1]

    def cap_compose(self) -> dict[str, str]:
        if not self.greenfield:
            return cap("unsupported", "brownfield: BLUEPRINT.md là của chủ, installer không compose")
        head = self.blueprint_head()
        want = f"scale: {self.spec['scale']}"
        return check(want in head, f"BLUEPRINT.md ghép đúng `{want}`", f"BLUEPRINT.md thiếu `{want}`")

    def pack_lists(self) -> dict[str, Any]:
        packs: dict[str, Any] = manifest_doc(self.sb.repo).get("packs", {})
        return packs.get(PACK, {})

    def cap_starter(self) -> dict[str, str]:
        if PACK not in self.flags:
            return cap("unsupported", "ô này không cài gói (--pack)")
        starter = self.pack_lists().get("starter", [])
        if not self.greenfield:
            ok = starter == [] and (self.sb.repo / "package.json").read_bytes() == self.owner["package.json"]
            return (
                cap("unsupported", "brownfield có package.json: starter không chép, package.json của chủ nguyên byte")
                if ok
                else cap("fail", f"starter brownfield chép {len(starter)} tệp")
            )
        src = ROOT / "framework" / "templates" / "packs" / PACK / "starter"
        same = bool(starter) and all((self.sb.repo / rel).exists() and (src / rel).is_file() for rel in starter)
        return check(same, f"đã chép {len(starter)} tệp starter", "starter thiếu tệp so với bản khung")

    def managed_probe(self) -> tuple[str, str]:
        rel = "ops/dev/compose.yaml"
        base = ROOT / "framework" / "templates" / "packs" / PACK / "managed" / rel
        return rel, base.read_text(encoding="utf-8")

    def cap_managed(self) -> dict[str, str]:
        if PACK not in self.flags:
            return cap("unsupported", "ô này không cài gói (--pack)")
        rel, new_text = self.managed_probe()
        repo = self.sb.repo
        if not self.greenfield:
            proposal = repo / (rel + ".xtemplates-new")
            ok = proposal.is_file() and not (repo / rel).exists()
            return (
                cap("unsupported", "brownfield: managed chỉ thành đề xuất .xtemplates-new, không tự ghi")
                if ok
                else cap("fail", "managed brownfield ghi thẳng vào dự án")
            )
        return check(
            self.greenfield_managed_roundtrip(rel, new_text),
            "managed: bản cũ → bản mới tại chỗ → bản cũ",
            "managed không đổi theo bản khung",
        )

    def greenfield_managed_roundtrip(self, rel: str, new_text: str) -> bool:
        installed, upgraded, rolled = (self.states[k].get(rel) for k in ("install", "upgrade", "rollback"))
        changed = installed is not None and upgraded is not None and installed != upgraded
        current_matches = upgraded == hashlib.sha256(new_text.encode()).hexdigest()
        return changed and current_matches and installed == rolled

    def cap_conflict(self) -> dict[str, str]:
        proposal = self.sb.repo / "AGENTS.md.xtemplates-new"
        reported = (
            "AGENTS.md: giữ file của dự án" in self.runs["upgrade"].text
            or "AGENTS.md: kept-own" in self.runs["upgrade"].text
        )
        # bản khung ở đề xuất phải khớp bản đang cài (bản cũ sau lùi)
        template = (self.sources.old / "framework" / "templates" / "AGENTS.md").read_text(encoding="utf-8")
        body_ok = proposal.is_file() and template.split("---\n", 2)[2].strip() in proposal.read_text(encoding="utf-8")
        return check(
            reported and body_ok,
            "xung đột AGENTS.md: giữ tệp chủ, đề xuất .xtemplates-new theo bản đang cài",
            "xung đột không được báo hoặc đề xuất lệch bản",
        )

    def cap_owner(self) -> dict[str, str]:
        problems = [*self.owner_problems["upgrade"], *self.owner_problems["rollback"]]
        return check(not problems, f"{len(self.owner)} tệp chủ nguyên byte sau nâng và lùi", "; ".join(problems))

    def cap_upgrade(self) -> dict[str, str]:
        run = self.runs["upgrade"]
        ok = run.exit == 0 and self.states["upgrade"] != self.states["install"]
        return check(
            ok,
            f"nâng {self.sources.labels['old']} → {self.sources.labels['new']}: thoát 0, tệp managed đổi",
            f"nâng exit {run.exit} hoặc managed không đổi\n{run.dump()}",
        )

    def cap_rollback(self) -> dict[str, str]:
        run = self.runs["rollback"]
        ok = (
            run.exit == 0
            and self.installed_label() == self.sources.labels["old"]
            and self.states["rollback"] == self.states["install"]
            and not self.tree_drift()
        )
        reason = (
            f"lùi về {self.sources.labels['old']}: digest managed trùng lần cài đầu ({len(self.states['install'])} tệp), "
            "cây tệp chỉ khác ở đề xuất .xtemplates-new"
        )
        failed = f"lùi exit {run.exit} / không về digest cũ: {self.drift()} {self.tree_drift()}\n{run.dump()}"
        return check(ok, reason, failed)

    def tree_drift(self) -> list[str]:
        """Tệp khác giữa cây sau cài bản cũ và sau lùi, trừ đề xuất `.xtemplates-new` và tệp đóng dấu SHA."""
        a, b = self.trees["install"], self.trees["rollback"]
        differing = sorted(rel for rel in {*a, *b} if a.get(rel) != b.get(rel))
        return [rel for rel in differing if not rel.endswith(".xtemplates-new") and rel not in STAMPED]

    def drift(self) -> list[str]:
        a, b = self.states["install"], self.states["rollback"]
        return sorted(rel for rel in {*a, *b} if a.get(rel) != b.get(rel))[:10]

    def cap_idempotent(self) -> dict[str, str]:
        same = self.trees["rollback"] == self.trees["reinstall"]
        return check(
            same and self.runs["reinstall"].exit == 0,
            "cài lại cùng bản: cây tệp không đổi một byte",
            "cài lại làm đổi cây tệp",
        )

    def cap_outside(self) -> dict[str, str]:
        problems = self.sb.outside_changes()
        how = (
            "môi trường chỉ đọc ngoài ô (bwrap)"
            if self.isolation.mode == "bwrap"
            else "so sánh trước/sau (không có bwrap)"
        )
        return check(not problems, f"không ghi ngoài thư mục ô; kiểm bằng {how}", "; ".join(problems))

    def cap_gate(self) -> dict[str, str]:
        if self.greenfield:
            return cap(
                "not-run",
                "Gate thật của starter cần `pnpm install` (mạng) — pilot offline, cây không có node_modules; gate chạy ở T-5411 và CI pack-acceptance",
            )
        return cap("not-run", "fixture brownfield không có Gate thật (make verify chỉ là tên trong tệp chủ)")

    def policy_lines(self, text: str) -> dict[str, str]:
        found = {}
        for line in text.splitlines():
            match = re.match(r"^([a-z_]+):\s*(.*)$", line)
            if match:
                found[match[1]] = match[2]
        return found

    def cap_policy(self) -> dict[str, str]:
        before = self.policy_lines(self.owner["xt.yaml"].decode())
        now = self.policy_lines((self.sb.repo / "xt.yaml").read_text(encoding="utf-8"))
        keys = (
            "merge_autonomy",
            "merge_review",
            "merge_hard_exceptions",
            "delivery_phase",
            "merge_risk_paths",
            "acceptance_paths",
        )
        same = all(before.get(k) is not None and before[k] == now.get(k) for k in keys)
        return check(
            same,
            "chính sách critical của chủ (L1, review required, hard_exceptions human, harden) còn nguyên sau nâng và lùi",
            "khoá chính sách của chủ bị đổi",
        )

    def cap_adapter_files(self) -> dict[str, str]:
        repo = self.sb.repo
        have = (
            (repo / ".codex" / "hooks.json").is_file()
            and any((repo / ".codex" / "agents").glob("*.toml"))
            and any((repo / ".agents" / "skills").glob("*/SKILL.md"))
        )
        return check(
            have, "sinh .codex/hooks.json, .codex/agents/*.toml, .agents/skills/*/SKILL.md", "thiếu tệp adapter Codex"
        )

    # ------------------------------------------------------------------ báo cáo

    def report(self) -> dict[str, Any]:
        statuses = {c["status"] for c in self.caps.values()}
        result = "fail" if "fail" in statuses else "partial" if statuses & {"not-run", "fixture-only"} else "pass"
        owner_after = {rel: hashlib.sha256((self.sb.repo / rel).read_bytes()).hexdigest() for rel in self.owner}
        owner_before = {rel: hashlib.sha256(data).hexdigest() for rel, data in self.owner.items()}
        pack = self.pack_lists()
        return {
            "id": self.spec["id"],
            "result": result,
            "layout": {
                "kind": self.spec["layout"],
                "scale": self.spec["scale"],
                "pack": PACK if PACK in self.flags else None,
                "flags": self.flags,
                "git": True,
                "owner_files": len(self.owner),
                "managed_files": len(self.states["install"]),
                "starter_files": len(pack.get("starter", [])),
            },
            "versions": {"from": self.sources.labels["old"], "to": self.sources.labels["new"]},
            "steps": self.steps,
            "digests": {
                "owner_before": aggregate(owner_before),
                "owner_after_rollback": aggregate(owner_after),
                "owner_changed": sorted(rel for rel in owner_before if owner_before[rel] != owner_after[rel]),
                "managed_install": aggregate(self.states["install"]),
                "managed_upgrade": aggregate(self.states["upgrade"]),
                "managed_rollback": aggregate(self.states["rollback"]),
            },
            "capabilities": self.caps,
        }


def install_failures(text: str) -> list[str]:
    """Dòng lỗi thật trong đầu ra của một lần cài: traceback ở đầu dòng, dòng `✗` không phải báo đích bận, dòng nhắc tệp
    tạm `framework.tmp` (lỗi đua cũ). Không quét chuỗi "File exists"/"Traceback" ở bất kỳ đâu: cài lại lên đích đã có in
    các bước "Dự án đích" của CHANGELOG, văn xuôi tuỳ ý nên có thể chứa các từ đó mà không phải lỗi."""
    found = []
    for line in text.splitlines():
        failed = line.startswith("[install] ✗") and BUSY not in line
        trace = "Traceback (most recent call last)" in line or FRAME_RE.match(line) or "[Errno " in line
        if failed or trace or "framework.tmp" in line:
            found.append(line)
    return found


def new_failures(text: str, base: Path, baseline: str, baseline_base: Path) -> list[str]:
    """Dòng lỗi của `text` mà lần cài tuần tự chuẩn (`baseline`) không có — chỉ cái do chạy song song mới tính; cảnh báo
    của môi trường (có cả ở lần tuần tự) không làm ca đồng thời đỏ. Đường dẫn ô được chuẩn hoá trước khi so."""
    known = {line.replace(str(baseline_base), "<ô>") for line in install_failures(baseline)}
    return [line for line in install_failures(text) if line.replace(str(base), "<ô>") not in known]


def leaked(lines: list[str], limit: int = 600) -> str:
    """Các dòng lỗi nối lại, cắt ≤ `limit` ký tự — để đọc được trên CI."""
    return "\n".join(lines)[:limit]


def concurrent_capability(
    spec: dict[str, Any], sources: Sources, isolation: Isolation, base: Path, workers: int = 3
) -> dict[str, str]:
    """Nhiều `install.py` cùng lúc vào một đích: mỗi tiến trình chỉ được thoát 0 hoặc 2 với thông báo bận, ít nhất một thành
    công, không còn lỗi tệp tạm "File exists", và cây tệp cuối trùng lần cài tuần tự."""
    reference = Cell(spec, sources, isolation, base / "tuan-tu")
    reference.materialize_brownfield()
    baseline = reference.sb.install(sources.old, sources.labels["old"], *spec["flags"])
    racing = Cell(spec, sources, isolation, base / "dong-thoi")
    racing.materialize_brownfield()
    argv = racing.sb.installer(sources.old, sources.labels["old"], *spec["flags"])
    procs = [racing.sb.spawn(argv) for _ in range(workers)]
    outputs = [(p.communicate()[0], p.returncode) for p in procs]
    codes = sorted(code for _, code in outputs)
    texts = "\n".join(out for out, _ in outputs)
    problems = []
    if any(code not in (0, 2) for code in codes) or 0 not in codes:
        problems.append(f"exit {codes}")
    if any(code == 2 and BUSY not in out for out, code in outputs):
        problems.append("exit 2 không kèm thông báo bận")
    extra = new_failures(texts, racing.sb.base, baseline.text, reference.sb.base)
    if extra:
        problems.append(f"lỗi tệp tạm/traceback lọt ra: {leaked(extra)}")
    if tree_digests(racing.sb.repo) != tree_digests(reference.sb.repo):
        problems.append("cây tệp cuối khác lần cài tuần tự")
    return check(
        not problems,
        f"{workers} tiến trình song song: exit {codes}, bên thua nói rõ đang bận, cây cuối = tuần tự",
        "; ".join(problems),
    )


def make_sources(base: Path) -> Sources:
    matrix = load_matrix()
    labels = matrix["labels"]
    old = copy_source(base / "khung-cu", labels["old"], matrix["old_delta"])
    return Sources(old=old, new=ROOT, labels=labels)


def run_matrix(base: Path, with_concurrency: bool = True) -> dict[str, Any]:
    """Chạy bốn ô, trả báo cáo `schema: 1` {environment, cells}."""
    isolation = Isolation.probe()
    sources = make_sources(base)
    matrix = load_matrix()
    cells = []
    for spec in matrix["cells"]:
        cell = Cell(spec, sources, isolation, base / spec["id"].lower())
        report = cell.run()
        if spec["id"] == "BF-M" and with_concurrency:
            report["capabilities"]["concurrent-install"] = concurrent_capability(
                spec, sources, isolation, base / "dong-thoi"
            )
        cells.append(report)
    return {"schema": 1, "environment": environment(isolation), "cells": cells}


@contextmanager
def held_lock(directory: Path) -> Iterator[None]:
    """Giữ khoá độc quyền trên thư mục như một lần cài đang chạy dở (flock theo mô tả tệp mở: tiến trình khác thấy bận)."""
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def mutant_sources(base: Path, name: str, as_old: bool) -> tuple[Sources, Path | None]:
    """Bản khung với installer bị hỏng cố ý: làm bản 'cũ' (cài lần đầu) hoặc chỉ làm nguồn của bước lùi."""
    matrix = load_matrix()
    labels = matrix["labels"]
    broken = copy_source(base / f"khung-{name}", labels["old"], matrix["old_delta"], mutant=name)
    if as_old:
        return Sources(old=broken, new=ROOT, labels=labels), None
    return Sources(old=make_sources(base).old, new=ROOT, labels=labels), broken


class PilotCase(unittest.TestCase):
    """Nền chung: thư mục tạm `xt-dtp-*` của lớp, dọn ở cuối."""

    @classmethod
    def workspace(cls) -> Path:
        path = Path(tempfile.mkdtemp(prefix="xt-dtp-"))
        cls.addClassCleanup(shutil.rmtree, path, True)
        return path


class PilotMatrixTest(PilotCase):
    """Chạy cả bốn ô một lần cho lớp, rồi kiểm báo cáo từng phần."""

    report: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_matrix(cls.workspace())
        cls.cells = {cell["id"]: cell for cell in cls.report["cells"]}

    def test_every_cell_reports_the_expected_capabilities(self) -> None:
        for spec in load_matrix()["cells"]:
            with self.subTest(cell=spec["id"]):
                actual = {name: c["status"] for name, c in self.cells[spec["id"]]["capabilities"].items()}
                self.assertEqual(actual, spec["capabilities"], self.cells[spec["id"]]["capabilities"])

    def test_no_green_without_a_reason_and_not_run_never_counts_as_pass(self) -> None:
        for cell in self.report["cells"]:
            statuses = {c["status"] for c in cell["capabilities"].values()}
            self.assertLessEqual(statuses, set(STATUSES))
            for name, item in cell["capabilities"].items():
                self.assertTrue(item["reason"].strip(), f"{cell['id']}/{name} thiếu lý do")
            self.assertEqual(cell["result"], "partial", cell["id"])  # có not-run (Gate thật) → chưa bao giờ 'pass'

    def test_report_names_environment_layout_and_versions(self) -> None:
        env = self.report["environment"]
        for key in ("os", "python", "git", "node", "pnpm", "isolation", "case_sensitive_fs", "symlinks"):
            self.assertIn(key, env)
        self.assertIn(env["isolation"]["mode"], ("bwrap", "none"))
        self.assertEqual(self.report["schema"], 1)
        for cell in self.report["cells"]:
            labels = load_matrix()["labels"]
            self.assertEqual(cell["versions"], {"from": labels["old"], "to": labels["new"]})
            self.assertEqual(cell["layout"]["scale"], cell["id"][-1])
            self.assertEqual([s["step"] for s in cell["steps"]], ["install", "upgrade", "rollback", "reinstall"])
            self.assertEqual({s["exit"] for s in cell["steps"]}, {0})

    def test_digests_before_and_after_per_cell(self) -> None:
        for cell in self.report["cells"]:
            digests = cell["digests"]
            with self.subTest(cell=cell["id"]):
                self.assertEqual(digests["managed_install"], digests["managed_rollback"])
                self.assertNotEqual(digests["managed_install"], digests["managed_upgrade"])
                # tệp chủ: chỉ xt.yaml (nối chú thích khoá mới) được khác; còn lại giữ nguyên byte
                changed = [] if cell["layout"]["kind"] == "greenfield" else ["xt.yaml"]
                self.assertEqual(digests["owner_changed"], changed)

    def test_brownfield_cells_have_their_layout_facts(self) -> None:
        bf_m, bf_l = self.cells["BF-M"]["layout"], self.cells["BF-L"]["layout"]
        self.assertEqual((bf_m["owner_files"], bf_m["starter_files"], bf_m["pack"]), (8, 0, PACK))
        self.assertEqual((bf_l["owner_files"], bf_l["starter_files"], bf_l["pack"]), (8, 0, None))
        self.assertGreater(self.cells["GF-S"]["layout"]["starter_files"], 40)


class AppendedKeysTest(PilotCase):
    def test_only_the_min_version_key_may_be_appended_live(self) -> None:
        repo, before = self.workspace(), b"test: make test\n"
        for added, clean in (
            ("# lint: x\nclaude_min_version: 2.1.200\n", True),
            ("claude_min_version: 2.1.200\nclaude_min_version: 2.1.201\n", False),
            ("claude_min_version: moi\n", False),
            ("lint: true\n", False),
        ):
            with self.subTest(added=added):
                (repo / "xt.yaml").write_bytes(before + added.encode())
                self.assertEqual(violations(repo, {"xt.yaml": before}, ("xt.yaml",)) == [], clean)


class FaithfulSourceTest(PilotCase):
    def test_unmodified_copy_installs_exactly_like_the_real_installer(self) -> None:
        """Bản sao khung (nguồn của 'bản cũ') chỉ khác thật ở `old_delta`: không delta thì cài ra đúng cây tệp của bản gốc."""
        base = self.workspace()
        isolation = Isolation.probe()
        copy = copy_source(base / "ban-sao", "3.40.0", [])
        spec = next(c for c in load_matrix()["cells"] if c["id"] == "BF-M")
        trees: list[dict[str, str]] = []
        manifests: list[dict[str, Any]] = []
        for source in (copy, ROOT):
            cell = Cell(
                spec, Sources(old=copy, new=ROOT, labels=load_matrix()["labels"]), isolation, base / source.name
            )
            cell.materialize_brownfield()
            run = cell.sb.install(source, "3.40.0", *spec["flags"])
            self.assertEqual(run.exit, 0, run.dump())
            trees.append(tree_digests(cell.sb.repo))
            manifests.append({k: v for k, v in manifest_doc(cell.sb.repo).items() if k != "source"})
        # chỉ `source` của manifest (SHA git của nguồn; bản sao không có .git) được khác
        for tree in trees:
            tree.pop(".xtemplates/manifest.json")
        self.assertEqual(trees[0], trees[1])
        self.assertEqual(manifests[0], manifests[1])


class SourceCopyScopeTest(PilotCase):
    """T-5622: bản sao nguồn khung không chép trạng thái cục bộ bị git bỏ qua (nặng cả GB trong `.claude/worktrees/`)."""

    def make_root(self, base: Path) -> Path:
        root = base / "goc"
        files = {
            "scripts/xt.py": "print('khung')\n",
            "scripts/__pycache__/xt.pyc": "rac",
            ".claude/settings.json": "{}\n",
            ".claude/settings.local.json": "{}\n",
            ".claude/worktrees/x/big.bin": "B" * 40_000,
            ".claude/worktrees/x/.claude/hooks/guard.py": "g\n",
            ".autopilot/state.json": "{}\n",
            ".venv/lib/mod.py": "v\n",
            "framework/tên-có-dấu/đặc-tả.md": "# Đặc tả\n",
            "framework/worktrees/giu.md": "tên trùng nhưng không ở gốc .claude\n",
            "VERSION": "3.41.0\n",
        }
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    def test_copy_skips_local_state_and_keeps_tracked_files(self) -> None:
        base = self.workspace()
        root = self.make_root(base)
        copy = copy_source(base / "ban-sao", None, [], root=root)
        found = set(tree_digests(copy))
        self.assertEqual(
            found,
            {
                "scripts/xt.py",
                ".claude/settings.json",
                "framework/tên-có-dấu/đặc-tả.md",
                "framework/worktrees/giu.md",
                "VERSION",
            },
        )
        self.assertLess(sum(p.stat().st_size for p in copy.rglob("*") if p.is_file()), 1_000)

    def test_empty_optional_items_and_missing_local_state_copy_cleanly(self) -> None:
        base = self.workspace()
        root = base / "goc"
        (root / "scripts").mkdir(parents=True)
        (root / "scripts" / "a.py").write_text("x\n", encoding="utf-8")
        copy = copy_source(base / "ban-sao", "1.0.0", [], root=root)
        self.assertEqual(set(tree_digests(copy)), {"scripts/a.py", "VERSION"})
        self.assertEqual((copy / "VERSION").read_text(encoding="utf-8"), "1.0.0\n")

    def test_copy_source_of_the_real_tree_has_no_worktrees(self) -> None:
        copy = copy_source(self.workspace() / "ban-sao", None, [])
        self.assertFalse((copy / ".claude" / "worktrees").exists())
        self.assertTrue((copy / "scripts" / "install.py").is_file())


class NegativeCaseTest(PilotCase):
    """Ca âm: installer hỏng cố ý phải làm pilot đỏ — pilot không phải con dấu cao su."""

    def run_cell(self, mutant: str, as_old: bool) -> dict[str, Any]:
        base = self.workspace()
        sources, rollback = mutant_sources(base, mutant, as_old)
        spec = next(c for c in load_matrix()["cells"] if c["id"] == "BF-M")
        return Cell(spec, sources, Isolation.probe(), base / "bf-m", rollback_source=rollback).run()

    def test_installer_that_overwrites_owner_files_turns_the_cell_red(self) -> None:
        report = self.run_cell("overwrite-owner", as_old=True)
        self.assertEqual(report["result"], "fail")
        owner = report["capabilities"]["owner-files-kept"]
        self.assertEqual(owner["status"], "fail")
        self.assertIn("AGENTS.md: đổi byte", owner["reason"])
        self.assertIn("AGENTS.md", report["digests"]["owner_changed"])

    def test_rollback_that_does_not_restore_managed_files_turns_the_cell_red(self) -> None:
        report = self.run_cell("rollback-noop", as_old=False)
        self.assertEqual(report["result"], "fail")
        self.assertEqual(report["capabilities"]["rollback"]["status"], "fail")
        self.assertIn(".claude/hooks/session-start.sh", report["capabilities"]["rollback"]["reason"])
        self.assertEqual(report["capabilities"]["owner-files-kept"]["status"], "pass")  # lỗi chỉ ở nhánh lùi

    def test_mutant_that_does_not_apply_is_a_test_error_not_a_result(self) -> None:
        base = self.workspace()
        with mock.patch.dict(MUTANTS, {"khong-khop": ("không có trong install.py", "x")}):
            with self.assertRaisesRegex(AssertionError, "khớp 0 lần"):
                copy_source(base / "khung", None, [], mutant="khong-khop")

    def test_violation_detector_flags_each_way_of_losing_an_owner_file(self) -> None:
        repo = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-dtp-")))
        owner = {"AGENTS.md": b"cua chu\n", "xt.yaml": b"lint: x\n", "gone.md": b"x\n", "BLUEPRINT.md": b"b\n"}
        for rel, data in owner.items():
            (repo / rel).write_bytes(data)
        self.assertEqual(violations(repo, owner, ("xt.yaml",)), [])
        (repo / "AGENTS.md").write_bytes(b"mau cua khung\n")
        (repo / "gone.md").unlink()
        (repo / "BLUEPRINT.md").write_bytes(b"b\n\n")
        found = violations(repo, owner, ("xt.yaml",))
        self.assertEqual([f.split(":")[0] for f in found], ["AGENTS.md", "BLUEPRINT.md", "gone.md"])
        self.assertIn("bị xoá", found[2])

    def test_xt_yaml_may_only_gain_comment_lines(self) -> None:
        repo = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-dtp-")))
        owner = {"xt.yaml": b"lint: x\n"}
        path = repo / "xt.yaml"
        path.write_text("lint: x\n\n# khoá mới\n# merge_queue: fifo\n", encoding="utf-8")
        self.assertEqual(violations(repo, owner, ("xt.yaml",)), [])
        path.write_bytes(b"lint: x\nlint: y\n")
        self.assertIn("không phải chú thích", violations(repo, owner, ("xt.yaml",))[0])
        path.write_bytes(b"lint: z\n")
        self.assertIn("đổi byte", violations(repo, owner, ("xt.yaml",))[0])

    def test_install_failure_detector_ignores_changelog_prose_but_not_real_failures(self) -> None:
        """Cài lại lên đích đã có in các bước "Dự án đích" của CHANGELOG (văn xuôi tuỳ ý, có thể nhắc "Traceback" hay
        "File exists"); đó không phải lỗi. Lỗi thật: traceback ở đầu dòng, dòng `✗` không phải báo bận, hay tệp tạm."""
        prose = (
            "[install] Bước làm tay từ CHANGELOG (3.39.0 → 3.39.0):\n"
            "[install]   - không còn lỗi `File exists` hay Traceback thô khi cài song song\n"
            f"[install] ✗ {BUSY} vào /tmp/x — chờ\n"
        )
        self.assertEqual(install_failures(prose), [])
        real = (
            "Traceback (most recent call last):\n"
            "[install] ✗ install dừng giữa chừng khi ghi /x/.xtemplates/framework.tmp: File exists\n"
            "[install]   Khôi phục: chạy lại; framework.tmp còn\n"
        )
        self.assertEqual(len(install_failures(real)), 3)
        self.assertLessEqual(len(leaked(install_failures(real), 50)), 50)
        warned = (
            "[install] ⚠ sổ giai đoạn: Traceback (most recent call last):\n"
            '  File "/x/xt.py", line 9, in <module>\n'
            "OSError: [Errno 17] File exists: '/x/y'\n"
        )
        self.assertEqual(len(install_failures(warned)), 3)

    def test_concurrency_only_counts_failures_that_the_sequential_install_lacks(self) -> None:
        """Cảnh báo của môi trường (có cả ở lần cài tuần tự) không làm ca đồng thời đỏ; lỗi chỉ có khi song song thì đỏ."""
        base, seq = Path("/tmp/xt-dtp-a/dong-thoi"), Path("/tmp/xt-dtp-a/tuan-tu")
        env_warning = "[install] ⚠ sổ giai đoạn: Traceback (most recent call last):"
        racing = f"{env_warning}\n[install] ✗ lỗi ghi {base}/repo/.xtemplates/framework.tmp: File exists\n"
        baseline = f"{env_warning}\n"
        found = new_failures(racing, base, baseline, seq)
        self.assertEqual(found, [f"[install] ✗ lỗi ghi {base}/repo/.xtemplates/framework.tmp: File exists"])
        self.assertEqual(new_failures(baseline, base, baseline, seq), [])

    def test_status_vocabulary_is_closed(self) -> None:
        with self.assertRaisesRegex(AssertionError, "trạng thái lạ"):
            cap("green", "xanh giả")


class ConcurrentInstallTest(PilotCase):
    """Hai lần cài cùng đích: khoá thư mục đích làm kết quả tất định (T-5426)."""

    def brownfield(self) -> Cell:
        spec = next(c for c in load_matrix()["cells"] if c["id"] == "BF-M")
        base = self.workspace()
        cell = Cell(spec, make_sources(base), Isolation.probe(), base / "bf-m")
        cell.materialize_brownfield()
        return cell

    def test_install_into_a_target_held_by_another_install_is_refused_and_writes_nothing(self) -> None:
        cell = self.brownfield()
        before = tree_digests(cell.sb.repo)
        flags = cell.flags
        with held_lock(cell.sb.repo):
            run = cell.sb.install(cell.sources.old, "3.39.0", *flags)
        self.assertEqual(run.exit, 2, run.dump())
        self.assertIn(BUSY, run.text)
        self.assertEqual(tree_digests(cell.sb.repo), before)  # không ghi gì, kể cả .xtemplates/
        retry = cell.sb.install(cell.sources.old, "3.39.0", *flags)  # khoá nhả → chạy lại bình thường
        self.assertEqual(retry.exit, 0, retry.dump())
        self.assertEqual(violations(cell.sb.repo, cell.owner, ("xt.yaml",)), [])

    def test_parallel_installs_end_in_the_same_tree_as_one_install(self) -> None:
        spec = next(c for c in load_matrix()["cells"] if c["id"] == "BF-M")
        base = self.workspace()
        sources = make_sources(base)
        result = concurrent_capability(spec, sources, Isolation.probe(), base / "song-song")
        self.assertEqual(result["status"], "pass", result["reason"])


class SandboxEnvironmentTest(unittest.TestCase):
    def test_child_processes_do_not_inherit_coverage_or_session_variables(self) -> None:
        """CI đặt COVERAGE_PROCESS_START/COVERAGE_FILE ra ngoài ô; trong bwrap chúng làm mỗi tiến trình con in OSError EROFS."""
        base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-dtp-")))
        leaked = {"COVERAGE_PROCESS_START": "x", "COVERAGE_FILE": "y", "GIT_DIR": "z", "XT_SLOTS": "9", "CLAUDE_X": "w"}
        with mock.patch.dict(os.environ, leaked):
            sandbox = Sandbox(base, Isolation.probe(), base / "shared")
        self.assertEqual([k for k in sandbox.env if k.startswith(("COVERAGE", "CLAUDE"))], [])
        self.assertNotIn("GIT_DIR", sandbox.env)
        self.assertEqual(sandbox.env["XT_SLOTS"], "0")


class InstallLockTest(unittest.TestCase):
    """`install.install_lock`: khoá không chặn, tự nhả khi đóng/chết tiến trình, không khoá được thì như cũ."""

    def setUp(self) -> None:
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-dtp-")))

    def test_second_holder_sees_busy_until_the_first_leaves(self) -> None:
        with install.install_lock(self.dir) as first:
            self.assertTrue(first)
            with install.install_lock(self.dir) as second:
                self.assertFalse(second)
        with install.install_lock(self.dir) as again:
            self.assertTrue(again)

    def test_unopenable_target_is_not_locked_so_the_target_error_still_comes_from_install(self) -> None:
        with install.install_lock(self.dir / "khong-co") as free:
            self.assertTrue(free)

    def test_filesystem_without_flock_installs_as_before(self) -> None:
        with mock.patch.object(install.fcntl, "flock", side_effect=OSError(errno.ENOLCK, "no locks")):
            with install.install_lock(self.dir) as free:
                self.assertTrue(free)

    def test_write_error_inside_the_lock_still_reports_how_to_recover_and_releases_it(self) -> None:
        err = io.StringIO()
        failure = OSError(errno.ENOSPC, "disk full", str(self.dir / "tep"))
        with mock.patch.object(install, "install", side_effect=failure), redirect_stderr(err):
            self.assertEqual(install.main([str(self.dir), "--label", "t"]), 1)
        self.assertIn("install dừng giữa chừng khi ghi", err.getvalue())
        with install.install_lock(self.dir) as free:
            self.assertTrue(free)

    def test_main_refuses_a_busy_target_with_exit_2(self) -> None:
        err = io.StringIO()
        with held_lock(self.dir), redirect_stderr(err):
            code = install.main([str(self.dir), "--label", "t"])
        self.assertEqual(code, 2)
        self.assertIn(BUSY, err.getvalue())
        self.assertIn(str(self.dir), err.getvalue())
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), [])


if __name__ == "__main__":
    if "--report" in sys.argv:
        with tempfile.TemporaryDirectory(prefix="xt-dtp-") as raw:
            print(json.dumps(run_matrix(Path(raw)), ensure_ascii=False, indent=2))
    else:
        unittest.main()
