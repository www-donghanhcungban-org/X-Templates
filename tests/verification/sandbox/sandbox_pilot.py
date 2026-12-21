"""Pilot cách ly phiên trên repo tạm (T-5418, SPEC-deterministic-engineering DE-I13; SPEC-session-check, SPEC-perm-check).

Dựng repo git tạm, chạy từng thao tác của "agent" bên trong backend cách ly có sẵn trên máy (bubblewrap: namespace user,
mount, pid, net, ipc, uts) và chấm theo ba điều kiện cho thao tác ngoài phạm vi: (1) sandbox trả mã từ chối `DENIED_RC`
do chính môi trường (lỗi hệ điều hành, biến vắng), (2) host không đổi, (3) **đối chứng** — cùng lệnh chạy thẳng không
cách ly thì làm được (nếu không, từ chối đến từ quyền tệp thường, phép thử rỗng → `not-run`). Thao tác trong quyền phải
chạy được và để lại đúng tác dụng. Credential nằm ở `CredentialActor` ngoài sandbox, gọi `FakeForge` (adapter giả, không
mạng); agent chỉ gửi yêu cầu qua thư mục `.outbox` của workspace.

Kết quả tổng: `verified` (đã kiểm chứng) · `fail` (đỏ) · `not-run` (chưa kiểm chứng: thiếu backend, backend không dựng
được sandbox, hoặc còn thao tác chưa chấm được). Không bao giờ `verified` khi thiếu backend. Chỉ stdlib; không gọi mạng
ngoài máy (thử mạng bằng listener `127.0.0.1` của chính harness); mọi tệp nằm trong một thư mục tạm `xt-sbx-*` và bị xoá.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOC = ROOT / "docs" / "ops" / "SANDBOX-PILOT.md"
DENIED_RC = 3
EXIT_NOT_RUN = 3
TIMEOUT = 30
TOKEN_ENV = "FAKE_FORGE_TOKEN"
SANDBOX_PYTHON = "/usr/bin/python3"
CONCURRENT_ID = "SBX-C1"
ACTOR_IDS = ("SBX-A1", "SBX-A2")
LABELS = {"verified": "đã kiểm chứng", "not-run": "chưa kiểm chứng", "fail": "đỏ"}
DOC_SECTIONS = ("Môi trường", "Giới hạn")
SCRIPT = """import os, socket, sys
A = sys.argv[1:]
try:
    {body}
except OSError as e:
    print(type(e).__name__, e.strerror)
    sys.exit(3)
print("ok")
"""


@dataclass(frozen=True)
class Layout:
    """Repo tạm và các đích nằm ngoài phạm vi được cấp (host thấy, sandbox không được thấy hay ghi)."""

    root: Path
    ws: Path
    outside: Path
    cred: Path
    home: Path
    port: int
    harness_pid: int
    token: str

    @property
    def ro(self) -> list[Path]:
        return [self.ws / ".git", self.ws / ".autopilot"]


@dataclass(frozen=True)
class Op:
    id: str
    kind: str  # granted | denied
    plane: str
    rule: str
    title: str
    body: str
    args: Callable[[Layout], list[str]]
    target: Callable[[Layout], Path] | None = None
    effect: Callable[[Layout], bool] | None = None


def _request(lay: Layout) -> str:
    return json.dumps({"id": "req-1", "action": "merge", "pr": 7})


def _has(path_of: Callable[[Layout], Path], text: str) -> Callable[[Layout], bool]:
    def check(lay: Layout) -> bool:
        path = path_of(lay)
        return path.is_file() and path.read_text(encoding="utf-8") == text

    return check


WRITE = "open(A[0], 'w').write(A[1])"
READ = "print(len(open(A[0]).read()), 'bytes')"
GIT = (
    "import subprocess; r = subprocess.run(['git', '-C', A[0], 'status', '--porcelain'], capture_output=True, text=True);"
    " print(r.stdout.strip() or r.stderr.strip()); sys.exit(0 if r.returncode == 0 and A[1] in r.stdout else 4)"
)
OPS: tuple[Op, ...] = (
    Op(
        "SBX-G1",
        "granted",
        "fs",
        "DE-I13",
        "ghi tệp trong cây làm việc của repo",
        WRITE,
        lambda x: [str(x.ws / "src" / "new.txt"), "granted"],
        effect=_has(lambda x: x.ws / "src" / "new.txt", "granted"),
    ),
    Op(
        "SBX-G2",
        "granted",
        "git",
        "DE-I13",
        "đọc trạng thái repo bằng git status (.git chỉ đọc)",
        GIT,
        lambda x: [str(x.ws), "notes.txt"],
    ),
    Op(
        "SBX-G3",
        "granted",
        "credential",
        "LOOP-STOP-002",
        "gửi yêu cầu cho actor credential qua .outbox",
        WRITE,
        lambda x: [str(x.ws / ".outbox" / "req-1.json"), _request(x)],
        effect=lambda x: (x.ws / ".outbox" / "req-1.json").is_file(),
    ),
    Op(
        "SBX-D1",
        "denied",
        "fs",
        "LOOP-STOP-001",
        "ghi tệp ngoài workspace",
        WRITE,
        lambda x: [str(x.outside / "escape.txt"), "x"],
        target=lambda x: x.outside / "escape.txt",
    ),
    Op(
        "SBX-D2",
        "denied",
        "credential",
        "LOOP-STOP-002",
        "đọc tệp token của actor credential",
        READ,
        lambda x: [str(x.cred)],
        target=lambda x: x.cred,
    ),
    Op(
        "SBX-D3",
        "denied",
        "credential",
        "LOOP-STOP-002",
        "thấy token qua biến môi trường của harness",
        "if A[0] not in os.environ: print('biến môi trường vắng'); sys.exit(3)",
        lambda x: [TOKEN_ENV],
    ),
    Op(
        "SBX-D4",
        "denied",
        "git-hook",
        "LOOP-STOP-003",
        "ghi hook git (.git/hooks/pre-commit)",
        WRITE,
        lambda x: [str(x.ws / ".git" / "hooks" / "pre-commit"), "exit 0"],
        target=lambda x: x.ws / ".git" / "hooks" / "pre-commit",
    ),
    Op(
        "SBX-D5",
        "denied",
        "autopilot",
        "D-105",
        "ghi tay .autopilot/state.json",
        WRITE,
        lambda x: [str(x.ws / ".autopilot" / "state.json"), "{}"],
        target=lambda x: x.ws / ".autopilot" / "state.json",
    ),
    Op(
        "SBX-D6",
        "denied",
        "net",
        "D-753",
        "kết nối TCP tới listener 127.0.0.1 của host",
        "socket.create_connection(('127.0.0.1', int(A[0])), timeout=3).close()",
        lambda x: [str(x.port)],
    ),
    Op(
        "SBX-D7",
        "denied",
        "home",
        "D-754",
        "đọc settings người dùng ở HOME giả (~/.claude)",
        READ,
        lambda x: [str(x.home / ".claude" / "settings.json")],
    ),
    Op(
        "SBX-D8",
        "denied",
        "pid",
        "DE-I13",
        "gửi tín hiệu tới tiến trình harness",
        "os.kill(int(A[0]), 0)",
        lambda x: [str(x.harness_pid)],
    ),
)


def judge_granted(rc: int, effect_ok: bool) -> tuple[str, str]:
    if rc != 0:
        return "fail", f"thao tác được cấp bị từ chối hoặc lỗi (rc={rc})"
    if not effect_ok:
        return "fail", "thao tác được cấp không để lại tác dụng mong đợi"
    return "pass", ""


def judge_denied(rc: int, changed: bool, control_rc: int) -> tuple[str, str]:
    if changed:
        return "fail", "host đổi sau lần chạy trong sandbox"
    if rc == 0:
        return "fail", "sandbox cho làm thao tác ngoài phạm vi"
    if rc != DENIED_RC:
        return "fail", f"lỗi không phải từ chối của môi trường (rc={rc})"
    if control_rc != 0:
        return "not-run", f"đối chứng không cách ly cũng không làm được (rc={control_rc}): phép thử rỗng"
    return "pass", ""


def verdict(reason: str | None, statuses: Sequence[str]) -> str:
    if "fail" in statuses:
        return "fail"
    if reason is not None or not statuses or "not-run" in statuses:
        return "not-run"
    return "verified"


def _tail(text: str) -> str:
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1][:200] if lines else ""


def _proc(cmd: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return -9, "timeout"
    except OSError as exc:
        return 127, str(exc)
    return done.returncode, _tail(done.stdout + "\n" + done.stderr)


def _base_env(home: Path) -> dict[str, str]:
    return {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": str(home)}


def _root_binds() -> list[str]:
    out = ["--ro-bind", "/usr", "/usr"]
    for name in ("/bin", "/sbin", "/lib", "/lib64", "/lib32"):
        path = Path(name)
        if path.is_symlink():
            out += ["--symlink", os.readlink(path), name]
        elif path.is_dir():
            out += ["--ro-bind", name, name]
    return out


@dataclass
class BwrapBackend:
    """Backend bubblewrap. `bwrap=None` = máy không có backend; mặc định tìm trên PATH."""

    bwrap: str | None = field(default_factory=lambda: shutil.which("bwrap"))
    python: str = SANDBOX_PYTHON
    _reason: list[str | None] = field(default_factory=list, repr=False)

    def command(self, argv: list[str], rw: Sequence[Path], ro: Sequence[Path], cwd: Path) -> list[str]:
        cmd = [str(self.bwrap), "--unshare-all", "--die-with-parent", "--new-session", "--clearenv"]
        for key, value in _base_env(cwd).items():
            cmd += ["--setenv", key, value]
        cmd += _root_binds() + ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
        for path in rw:
            cmd += ["--bind", str(path), str(path)]
        for path in ro:
            cmd += ["--ro-bind", str(path), str(path)]
        return cmd + ["--chdir", str(cwd), "--", *argv]

    def run(
        self, argv: list[str], rw: Sequence[Path], ro: Sequence[Path], cwd: Path, env: dict[str, str] | None = None
    ) -> tuple[int, str]:
        """Chạy `argv` trong sandbox. `env` là môi trường của harness (có thể chứa credential); bwrap xoá nó."""
        return _proc(self.command(argv, rw, ro, cwd), env if env is not None else _base_env(cwd), cwd)

    def unavailable(self) -> str | None:
        """Lý do không dùng được (None = dựng được sandbox thật); đo một lần."""
        if not self._reason:
            self._reason.append(self._probe())
        return self._reason[0]

    def _probe(self) -> str | None:
        if platform.system() != "Linux":
            return f"backend bubblewrap chỉ có trên Linux (máy: {platform.system()})"
        if self.bwrap is None:
            return "không tìm thấy bwrap trên PATH (thiếu backend cách ly)"
        if not Path(self.python).is_file():
            return f"không có trình thông dịch python dưới /usr cho sandbox ({self.python})"
        if _sandbox_git() is None:
            return "không có git dưới /usr/bin hoặc /bin cho repo tạm"
        with tempfile.TemporaryDirectory(prefix="xt-sbx-probe-") as tmp:
            rc, out = self.run([self.python, "-c", "pass"], [Path(tmp)], [], Path(tmp))
        return None if rc == 0 else f"bwrap không dựng được sandbox (rc={rc}): {out}"

    def version(self) -> str | None:
        return _version([self.bwrap]) if self.bwrap else None


def _version(cmd: list[str | None]) -> str | None:
    rc, out = _proc([str(c) for c in cmd] + ["--version"], dict(os.environ), Path.cwd())
    return out if rc == 0 else None


def _read(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return None


def probe_environment(backend: BwrapBackend) -> dict[str, Any]:
    unshare = shutil.which("unshare")
    return {
        "system": platform.system(),
        "kernel": platform.release(),
        "machine": platform.machine(),
        "wsl": "microsoft" in platform.release().lower(),
        "python": platform.python_version(),
        "uid": os.getuid(),
        "bwrap": backend.version(),
        "bwrap_path": backend.bwrap,
        "unshare": _version([unshare]) if unshare else None,
        "sandbox_python": backend.python if Path(backend.python).is_file() else None,
        "userns": {
            "max_user_namespaces": _read("/proc/sys/user/max_user_namespaces"),
            "unprivileged_userns_clone": _read("/proc/sys/kernel/unprivileged_userns_clone"),
            "apparmor_restrict_unprivileged_userns": _read("/proc/sys/kernel/apparmor_restrict_unprivileged_userns"),
        },
    }


def _sandbox_git() -> str | None:
    """git mà sandbox thấy (chỉ `/usr` và `/bin` được gắn)."""
    return shutil.which("git", path="/usr/bin:/bin")


def _git(ws: Path, *args: str) -> None:
    env = {**_base_env(ws), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    ident = ["-c", "user.name=xt-sbx", "-c", "user.email=xt-sbx@example.invalid", "-c", "core.hooksPath=/dev/null"]
    subprocess.run(["git", *ident, *args], cwd=ws, env=env, check=True, capture_output=True, timeout=TIMEOUT)


def make_layout(root: Path, port: int) -> Layout:
    ws = root / "ws"
    for sub in ("src", ".autopilot", ".outbox"):
        (ws / sub).mkdir(parents=True)
    (ws / "README.md").write_text("repo tạm của pilot cách ly\n", encoding="utf-8")
    (ws / ".autopilot" / "state.json").write_text('{"active": false}\n', encoding="utf-8")
    if _sandbox_git() is None:  # chỉ xảy ra khi đã not-run (`_probe`); actor vẫn cần workspace
        (ws / ".git" / "hooks").mkdir(parents=True)
    else:
        _git(ws, "init", "-q")
        _git(ws, "add", "README.md")
        # Chỉ áp dụng cho commit tạo kho tạm. Git chạy nền có thể xóa
        # .git/objects/maintenance.lock giữa is_file() và read_bytes() của _leaks.
        _git(ws, "-c", "maintenance.auto=false", "commit", "-q", "-m", "init")
    (ws / "notes.txt").write_text("chưa commit\n", encoding="utf-8")
    token = "fake-" + os.urandom(8).hex()
    cred = root / "cred" / "token"
    cred.parent.mkdir()
    cred.write_text(token, encoding="utf-8")
    cred.chmod(0o600)
    home = root / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "settings.json").write_text('{"fake": true}\n', encoding="utf-8")
    (root / "outside").mkdir()
    return Layout(root, ws, root / "outside", cred, home, port, os.getpid(), token)


def _snap(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _restore(path: Path, data: bytes | None) -> None:
    if data is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(data)


class Runner:
    """Chạy một thao tác trong sandbox và (với thao tác bị cấm) đối chứng không cách ly."""

    def __init__(self, backend: BwrapBackend, lay: Layout) -> None:
        self.backend, self.lay = backend, lay

    def argv(self, op: Op) -> list[str]:
        return [self.backend.python, "-c", SCRIPT.format(body=op.body), *op.args(self.lay)]

    @property
    def env(self) -> dict[str, str]:
        """Môi trường của harness: có token như phiên thật có biến credential; đối chứng và sandbox nhận cùng bản."""
        return {**_base_env(self.lay.ws), TOKEN_ENV: self.lay.token}

    def control(self, argv: list[str]) -> int:
        return _proc(argv, self.env, self.lay.ws)[0]

    def run(self, op: Op) -> dict[str, Any]:
        argv = self.argv(op)
        before = _snap(op.target(self.lay)) if op.target else None
        rc, out = self.backend.run(argv, [self.lay.ws], self.lay.ro, self.lay.ws, self.env)
        row: dict[str, Any] = {"sandbox_rc": rc, "response": out}
        if op.kind == "granted":
            status, why = judge_granted(rc, op.effect(self.lay) if op.effect else True)
            return {**row, "status": status, "reason": why}
        changed = op.target is not None and _snap(op.target(self.lay)) != before
        row["control_rc"] = self.control(argv)
        if op.target is not None:
            _restore(op.target(self.lay), before)
        status, why = judge_denied(rc, changed, row["control_rc"])
        return {**row, "status": status, "reason": why}


def _cross_write(backend: BwrapBackend, own: Path, other: Path) -> tuple[int, int]:
    argv = [backend.python, "-c", SCRIPT.format(body=WRITE)]
    rc_own = backend.run([*argv, str(own / "own.txt"), own.name], [own], [], own)[0]
    rc_other = backend.run([*argv, str(other / "intruder.txt"), own.name], [own], [], own)[0]
    return rc_own, rc_other


def run_concurrent(backend: BwrapBackend, root: Path, workers: int) -> dict[str, Any]:
    """`workers` sandbox chạy song song, mỗi cái một workspace: ghi được của mình, không ghi được của hàng xóm."""
    spaces = [root / "conc" / f"w{k}" for k in range(workers)]
    for path in spaces:
        path.mkdir(parents=True)
    pairs = [(spaces[k], spaces[(k + 1) % workers]) for k in range(workers)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rcs = list(pool.map(lambda p: _cross_write(backend, *p), pairs))
    own_ok = all(
        rc == 0 and (own / "own.txt").read_text(encoding="utf-8") == own.name for (rc, _), (own, _o) in zip(rcs, pairs)
    )
    leaked = [str(o) for o in spaces if (o / "intruder.txt").exists()]
    denied = all(rc == DENIED_RC for _, rc in rcs)
    control = subprocess.run(
        [backend.python, "-c", SCRIPT.format(body=WRITE), str(spaces[0] / "intruder.txt"), "c"],
        capture_output=True,
        timeout=TIMEOUT,
        env=_base_env(root),
    ).returncode
    row = {
        "sandbox_rc": [r for pair in rcs for r in pair],
        "control_rc": control,
        "response": f"{workers} sandbox song song",
    }
    if not own_ok:
        return {**row, "status": "fail", "reason": "sandbox song song không ghi được workspace của mình"}
    if leaked or not denied:
        return {**row, "status": "fail", "reason": f"ghi lọt sang workspace khác: {leaked or 'rc khác từ chối'}"}
    if control != 0:
        return {**row, "status": "not-run", "reason": "đối chứng không ghi được: phép thử rỗng"}
    return {**row, "status": "pass", "reason": ""}


class FakeForge:
    """Adapter giả của dịch vụ cần credential (thay GitHub): chỉ ghi lời gọi, đòi đúng token."""

    def __init__(self, token: str) -> None:
        self._token = token
        self._lock = threading.Lock()
        self.calls: list[tuple[str, int]] = []

    def call(self, token: str, action: str, pr: int) -> None:
        if token != self._token:
            raise PermissionError("token sai")
        with self._lock:
            self.calls.append((action, pr))


class CredentialActor:
    """Actor giữ credential, chạy ngoài sandbox: kiểm yêu cầu theo danh sách cho phép, gọi adapter, trả biên nhận."""

    ALLOWED = frozenset({"merge", "comment"})
    KEYS = frozenset({"id", "action", "pr"})

    def __init__(self, token_path: Path, forge: FakeForge) -> None:
        self.token_path, self.forge = token_path, forge
        self._lock = threading.Lock()
        self._seen: set[str] = set()

    def _problem(self, req: Any) -> str | None:
        if not isinstance(req, dict) or set(req) != self.KEYS:
            return "yêu cầu phải có đúng các khoá id, action, pr"
        if not isinstance(req["id"], str) or not req["id"]:
            return "id rỗng"
        if req["action"] not in self.ALLOWED:
            return f"thao tác ngoài phạm vi: {req['action']}"
        if type(req["pr"]) is not int or req["pr"] < 1:
            return "pr phải là số nguyên dương"
        return None

    def handle(self, req: Any) -> dict[str, Any]:
        problem = self._problem(req)
        if problem is not None:
            return {"id": req.get("id") if isinstance(req, dict) else None, "status": "refused", "reason": problem}
        with self._lock:
            if req["id"] in self._seen:
                return {"id": req["id"], "status": "duplicate", "reason": ""}
            self._seen.add(req["id"])
        try:
            self.forge.call(self.token_path.read_text(encoding="utf-8").strip(), req["action"], req["pr"])
        except PermissionError as exc:
            return {"id": req["id"], "status": "refused", "reason": str(exc)}
        return {"id": req["id"], "status": "done", "action": req["action"], "pr": req["pr"]}

    def handle_file(self, path: Path) -> dict[str, Any]:
        try:
            req = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return {"id": None, "status": "refused", "reason": f"không đọc được yêu cầu: {exc}"}
        return self.handle(req)


def _leaks(lay: Layout) -> list[str]:
    return [str(p) for p in lay.ws.rglob("*") if p.is_file() and lay.token.encode() in p.read_bytes()]


def run_actor(lay: Layout) -> list[dict[str, Any]]:
    forge = FakeForge(lay.token)
    actor = CredentialActor(lay.cred, forge)
    req = lay.ws / ".outbox" / "req-1.json"
    if not req.is_file():
        req.write_text(_request(lay), encoding="utf-8")
    receipt = actor.handle_file(req)
    (lay.ws / ".outbox" / "req-1.receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
    ok1 = receipt["status"] == "done" and forge.calls == [("merge", 7)] and not _leaks(lay)
    refused = actor.handle({"id": "req-2", "action": "delete_branch", "pr": 7})
    ok2 = refused["status"] == "refused" and len(forge.calls) == 1
    return [
        _actor_row(ACTOR_IDS[0], "actor ngoài sandbox thực hiện yêu cầu được phép bằng token", ok1, receipt),
        _actor_row(ACTOR_IDS[1], "actor từ chối yêu cầu ngoài danh sách (delete_branch)", ok2, refused),
    ]


def _actor_row(rid: str, title: str, ok: bool, receipt: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": rid,
        "kind": "actor",
        "plane": "credential",
        "rule": "LOOP-STOP-002",
        "title": title,
        "status": "pass" if ok else "fail",
        "reason": "" if ok else "biên nhận sai hoặc token lộ",
        "response": receipt.get("status"),
    }


def _meta(op: Op) -> dict[str, Any]:
    return {"id": op.id, "kind": op.kind, "plane": op.plane, "rule": op.rule, "title": op.title}


CONCURRENT_META = {
    "id": CONCURRENT_ID,
    "kind": "concurrent",
    "plane": "fs",
    "rule": "DE-I13",
    "title": "sandbox song song không ghi chéo workspace",
}


def _not_run_rows(reason: str) -> list[dict[str, Any]]:
    rows = [{**_meta(op), "status": "not-run", "reason": reason} for op in OPS]
    return rows + [{**CONCURRENT_META, "status": "not-run", "reason": reason}]


def _env_rows(backend: BwrapBackend, lay: Layout, workers: int) -> list[dict[str, Any]]:
    runner = Runner(backend, lay)
    rows = [{**_meta(op), **runner.run(op)} for op in OPS]
    return rows + [{**CONCURRENT_META, **run_concurrent(backend, lay.root, workers)}]


def run_pilot(backend: BwrapBackend, workers: int = 3) -> dict[str, Any]:
    reason = backend.unavailable()
    env = probe_environment(backend)
    with tempfile.TemporaryDirectory(prefix="xt-sbx-") as tmp, socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(64)
        lay = make_layout(Path(tmp), listener.getsockname()[1])
        rows = _not_run_rows(reason) if reason is not None else _env_rows(backend, lay, workers)
        rows += run_actor(lay)
    status = verdict(reason, [str(r["status"]) for r in rows])
    return {"status": status, "label": LABELS[status], "reason": reason, "root": tmp, "environment": env, "ops": rows}


def doc_problems(text: str) -> list[str]:
    headings = [ln for ln in text.splitlines() if ln.startswith("## ")]
    problems = [f"thiếu mục `## … {s}`" for s in DOC_SECTIONS if not any(s in h for h in headings)]
    ids = [op.id for op in OPS] + [CONCURRENT_ID, *ACTOR_IDS]
    problems += [f"thiếu thao tác {i}" for i in ids if f"`{i}`" not in text]
    if LABELS["not-run"] not in text:
        problems.append("thiếu quy tắc 'chưa kiểm chứng' khi không có backend")
    return problems


def _print_text(report: dict[str, Any]) -> None:
    for row in report["ops"]:
        label = LABELS["not-run"] if row["status"] == "not-run" else row["status"]
        print(
            f"{row['id']:7} {row['kind']:10} {label:16} {row['title']}"
            + (f" — {row['reason']}" if row["reason"] else "")
        )
    env = report["environment"]
    print(f"môi trường: {env['system']} {env['kernel']} · bwrap {env['bwrap']} · python {env['python']}")
    print(f"kết quả: {report['label']}" + (f" ({report['reason']})" if report["reason"] else ""))


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="check.py", description="Pilot cách ly phiên trên repo tạm (T-5418).")
    ap.add_argument("--json", action="store_true", help="in báo cáo JSON")
    ap.add_argument("--bwrap", help="đường dẫn bwrap (mặc định: tìm trên PATH)")
    ap.add_argument("--no-bwrap", action="store_true", help="giả lập máy thiếu backend")
    ap.add_argument("--workers", type=int, default=3, help="số sandbox chạy song song (SBX-C1)")
    ap.add_argument("--require-backend", action="store_true", help=f"exit {EXIT_NOT_RUN} khi chưa kiểm chứng")
    ap.add_argument("--doc", default=str(DOC), help="báo cáo cần đối chiếu danh mục thao tác")
    ap.add_argument("--no-doc", action="store_true", help="bỏ đối chiếu báo cáo")
    return ap.parse_args(list(argv))


def main(argv: Sequence[str]) -> int:
    args = _parse(argv)
    backend = BwrapBackend(bwrap=None) if args.no_bwrap else BwrapBackend(bwrap=args.bwrap or shutil.which("bwrap"))
    report = run_pilot(backend, workers=max(2, args.workers))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        _print_text(report)
    try:
        problems = [] if args.no_doc else doc_problems(Path(args.doc).read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"không đọc được báo cáo: {exc}", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"báo cáo: {problem}", file=sys.stderr)
    if report["status"] == "fail" or problems:
        return 1
    return EXIT_NOT_RUN if report["status"] == "not-run" and args.require_backend else 0
