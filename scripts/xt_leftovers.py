"""`xt.py leftovers` (ADR-0200): việc còn dở của dự án, để phiên mới nối vào kế hoạch. Chỉ đọc, không fetch, không xoá.

Quét: PR đang mở, nhánh (ở máy và ref theo dõi `origin`) còn commit chưa vào nhánh mặc định, worktree khác còn thay đổi,
stash và phiên Claude Code khác đang chạy trong dự án. "Đã merge" xét theo nội dung chứ không theo tên nhánh: commit nằm
trong nhánh mặc định hoặc head của PR đã merge, hoặc gộp vào nhánh mặc định không đổi gì (`git merge-tree`).

Hook SessionStart gọi `--hook`; tắt bằng `session_leftovers: off` ở xt.yaml. Nguồn nào không đọc được thì ghi rõ, không
coi là "không còn gì".
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Optional

import xt_postmerge as pm

CONFIG_KEY = "session_leftovers"
CALL_LIMIT = 6  # giây cho mỗi lời gọi: cả hook SessionStart có 20 giây
MAX_REFS = 60  # nhánh mới nhất được xét; phần còn lại chỉ đếm
STALE_DAYS = 30  # nhánh chỉ có trên origin và cũ hơn chừng này ngày: hook gộp thành một dòng
HOOK_MAX = 1400  # ký tự của khối ở hook
HEAD = "===== Việc còn dở từ trước (xt.py leftovers) ====="
RULE = (
    "Khi nhận yêu cầu đầu tiên: lập kế hoạch cho yêu cầu đó trước rồi nối các mục dưới vào sau; mục chạm cùng tệp hoặc "
    "đang chặn thì xếp trước. Báo người dùng một câu. Không đụng việc của phiên đang chạy; xem nội dung trước khi xoá."
)
Rows = list[dict[str, Any]]


@dataclass
class Found:
    pulls: list[str] = field(default_factory=list)
    branches: list[str] = field(default_factory=list)
    worktrees: list[str] = field(default_factory=list)
    stale: list[str] = field(default_factory=list)
    stashes: list[str] = field(default_factory=list)
    sessions: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def items(self) -> list[str]:
        return self.sessions + self.pulls + self.worktrees + self.branches + self.stashes + self.stale

    def brief(self) -> list[str]:
        old = len(self.stale)
        tail = [f"{old} nhánh cũ hơn {STALE_DAYS} ngày chỉ còn trên origin, chưa merge"] if old else []
        return self.sessions + self.pulls + self.worktrees + self.branches + self.stashes + tail


def _run(root: Path, *argv: str) -> tuple[int, str]:
    try:
        done = subprocess.run(
            list(argv),
            cwd=root,
            env=pm._process_env(argv[0] == "git"),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=CALL_LIMIT,
        )
    except (OSError, subprocess.SubprocessError):
        return 127, ""
    return done.returncode, done.stdout.strip()


def _git(root: Path, *args: str) -> tuple[int, str]:
    return _run(root, "git", *args)


def _rows(root: Path, *argv: str) -> Optional[Rows]:
    """Mảng JSON các object; lỗi hay dạng lạ → None."""
    rc, out = _run(root, *argv)
    try:
        data = json.loads(out) if rc == 0 else None
    except ValueError:
        return None
    return data if isinstance(data, list) and all(isinstance(row, dict) for row in data) else None


def _short(value: object, limit: int) -> str:
    """Một dòng, bỏ ký tự điều khiển: tên nhánh, tiêu đề PR đi thẳng vào ngữ cảnh."""
    text = " ".join("".join(c if c.isprintable() else " " for c in str(value or "")).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _count(root: Path, *revs: str) -> int:
    rc, out = _git(root, "rev-list", "--count", "--ignore-missing", *revs)
    return int(out) if rc == 0 and out.isdigit() else -1


def _pending(root: Path, base: str, tip: str, heads: list[str]) -> tuple[int, bool]:
    """(số commit chưa merge và chưa nằm trong PR nào, có xung đột với nhánh mặc định không); 0 = không còn gì,
    -1 = không đọc được. `heads`: head của PR đã merge hoặc đang mở."""
    count = _count(root, tip, "--not", base, *heads)
    if count == 0:
        return 0, False
    rc, out = _git(root, "merge-tree", "--write-tree", base, tip)
    if rc == 0 and out == _git(root, "rev-parse", f"{base}^{{tree}}")[1]:
        return 0, False
    return count, rc == 1


def _pull_lines(root: Path, pulls: Rows, tips: dict[str, str]) -> list[str]:
    lines = []
    for pull in sorted(pulls, key=lambda p: int(p.get("number") or 0)):
        fork = pull.get("isCrossRepository") is not False
        branch, head = str(pull.get("headRefName") or ""), str(pull.get("headRefOid") or "")
        # Tiêu đề PR từ fork là chữ của người ngoài: không đưa vào ngữ cảnh của agent.
        title = "từ fork, tự mở xem" if fork else f"{_short(pull.get('title'), 90)} · nhánh {_short(branch, 60)}"
        line = f"PR #{pull.get('number')}{' (nháp)' if pull.get('isDraft') else ''}: {title}"
        tip = "" if fork else tips.get(branch, "")
        if tip and tip != head and _git(root, "cat-file", "-e", head)[0] == 0:
            ahead = _count(root, tip, "--not", head)
            line += f" · {ahead} commit ở máy chưa đẩy" if ahead > 0 else ""
        lines.append(line)
    return lines


def _refs(root: Path) -> list[tuple[str, str, int, bool]]:
    """(tên, SHA, giờ commit, chỉ có trên origin), mới nhất trước; nhánh có ở cả hai nơi thì lấy bản ở máy."""
    form = "--format=%(objectname) %(committerdate:unix) %(refname)"
    rc, out = _git(root, "for-each-ref", "--sort=-committerdate", form, "refs/heads", "refs/remotes/origin")
    found: dict[str, tuple[str, str, int, bool]] = {}
    for line in out.splitlines() if rc == 0 else []:
        tip, when, ref = line.split(" ", 2)
        remote = ref.startswith("refs/remotes/origin/")
        name = ref.removeprefix("refs/remotes/origin/" if remote else "refs/heads/")
        if name != "HEAD" and (name not in found or not remote):
            found[name] = (name, tip, int(when), remote)
    return list(found.values())


def _branch_lines(
    root: Path, base: str, refs: list[tuple[str, str, int, bool]], heads: list[str]
) -> tuple[list[str], list[str]]:
    """(nhánh cần xem, nhánh cũ chỉ còn trên origin)."""
    fresh: list[str] = []
    stale: list[str] = []
    current = _git(root, "branch", "--show-current")[1]
    # `merge-tree` của nhánh cũ mất khoảng 0,1 giây mỗi lần nên chạy song song.
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        states = list(pool.map(lambda ref: _pending(root, f"refs/remotes/origin/{base}", ref[1], heads), refs))
    for (name, _, when, remote), (count, conflict) in zip(refs, states, strict=True):
        if count == 0:
            continue
        days = max(0, int(time.time()) - when) // 86400
        size = f"{count} commit chưa merge" if count > 0 else "không đếm được commit"
        where = "chỉ trên origin, " if remote else "đang đứng, " if name == current else ""
        (stale if remote and days > STALE_DAYS else fresh).append(
            f"Nhánh {_short(name, 60)}: {where}{size}, chưa có PR, {days} ngày{', xung đột' if conflict else ''}"
        )
    return fresh, stale


def _worktree_lines(root: Path, rows: list[dict[str, str]], here: Path) -> list[str]:
    lines = []
    for row in rows:
        path = Path(row.get("worktree", ""))
        if path.resolve() == here or not path.is_dir():
            continue
        dirty = len(_git(path, "status", "--porcelain")[1].splitlines())
        orphan = 0 if row.get("branch") else _count(root, row.get("HEAD", ""), "--not", "--branches", "--remotes")
        parts = [f"{dirty} tệp chưa commit"] if dirty else []
        parts += [f"{orphan} commit không thuộc nhánh nào"] if orphan > 0 else []
        if parts:
            lines.append(f"Worktree {_short(path, 90)}: {', '.join(parts)}")
    return lines


def _session_lines(rows: Rows, roots: list[Path], current: str) -> list[str]:
    lines = []
    for row in rows:
        cwd = row.get("cwd")
        if not isinstance(cwd, str) or (current and row.get("sessionId") == current):
            continue
        if any(Path(cwd).resolve().is_relative_to(root) for root in roots):
            label = _short(row.get("name") or row.get("sessionId"), 60)
            state = _short(row.get("status") or row.get("state"), 20) or "không rõ"
            lines.append(f"Phiên đang chạy {label} ({state}) ở {_short(cwd, 90)}")
    return lines


def _pull_query(root: Path, state: str, *extra: str) -> Optional[Rows]:
    target = pm._origin(root)
    if target is None:
        return None
    fields = "number,title,headRefName,headRefOid,isDraft,isCrossRepository" if state == "open" else "headRefOid"
    limit = str(pm.OPEN_LIMIT)
    command = ("gh", "pr", "list", "--repo", target.qualified, "--state", state, "--limit", limit, "--json", fields)
    return _rows(root, *command, *extra)


def scan(root: Path, current: str = "") -> Found:
    found, base = Found(), pm.default_branch(root)
    with ThreadPoolExecutor(max_workers=3) as pool:
        open_job = pool.submit(_pull_query, root, "open")
        merged_job = pool.submit(_pull_query, root, "merged", "--base", base or "main")
        session_job = pool.submit(_rows, root, "claude", "agents", "--json")
        pulls, merged, sessions = open_job.result(), merged_job.result(), session_job.result()
    refs = _refs(root)
    if pulls is None:
        found.notes.append("không đọc được PR đang mở (`gh`): nhánh có PR vẫn hiện là chưa có PR")
    found.pulls = _pull_lines(root, pulls or [], {name: tip for name, tip, _, remote in refs if not remote})
    busy = {str(p.get("headRefName")) for p in pulls or [] if p.get("isCrossRepository") is False}
    heads = [str(p.get("headRefOid")) for p in [*(merged or []), *(pulls or [])] if p.get("headRefOid")]
    if base:
        left = [ref for ref in refs if ref[0] not in busy | {base}]
        found.branches, found.stale = _branch_lines(root, base, left[:MAX_REFS], heads)
        if len(left) > MAX_REFS:
            found.notes.append(f"còn {len(left) - MAX_REFS} nhánh cũ hơn chưa xét")
    else:
        found.notes.append("không xác định được nhánh mặc định của origin: chưa xét nhánh")
    trees = pm._worktree_rows(root) or []
    here = Path(_git(root, "rev-parse", "--show-toplevel")[1] or root).resolve()
    found.worktrees = _worktree_lines(root, trees, here)
    stashes = _git(root, "stash", "list", "--format=%gd %cs %gs")[1].splitlines()
    if stashes:
        found.stashes = [f"Stash: {len(stashes)} mục, mới nhất {_short(stashes[0], 90)}"]
    if sessions is None:
        found.notes.append("không đọc được danh sách phiên (`claude agents --json`)")
    roots = [here, *(Path(row["worktree"]).resolve() for row in trees if row.get("worktree"))]
    found.sessions = _session_lines(sessions or [], roots, current)
    return found


def render(found: Found) -> str:
    items = found.items()
    lines = [f"leftovers: {len(items)} việc còn dở"] + [f"- {item}" for item in items]
    return "\n".join(lines + [f"ghi chú: {note}" for note in found.notes])


def hook_text(found: Found, tool: str) -> str:
    """Khối ≤ `HOOK_MAX` ký tự theo dòng nguyên vẹn; không còn gì dở → rỗng."""
    items = found.brief()
    if not items:
        return ""
    lines, more = [HEAD, RULE], f"… còn {{}} mục: `{tool} leftovers`"
    room = HOOK_MAX - sum(len(line) + 1 for line in lines) - len(more) - 4
    for index, item in enumerate([*(f"- {i}" for i in items), *(f"({note})" for note in found.notes)]):
        if len(item) + 1 > room:
            lines.append(more.format(len(items) + len(found.notes) - index))
            break
        lines.append(item)
        room -= len(item) + 1
    return "\n".join(lines)


def _payload() -> dict[str, Any]:
    try:
        data = json.loads(sys.stdin.read())
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _hook(core: ModuleType, root: Path) -> str:
    """Chỉ chạy khi công cụ nằm trong chính dự án; sau compaction bỏ qua vì phiên đang giữa việc."""
    payload = _payload()
    off = str(core._xt_keys(root).get(CONFIG_KEY) or "").strip().lower() == "off"
    if off or payload.get("source") == "compact" or not Path(core.SCRIPT_DIR).resolve().is_relative_to(root.resolve()):
        return ""
    tool = Path(core.SCRIPT_DIR).resolve().relative_to(root.resolve()) / "xt.py"
    return hook_text(scan(root, str(payload.get("session_id") or "")), f"python3 {tool}")


def command(core: ModuleType, args: argparse.Namespace) -> int:
    root = Path(core.project_dir())
    if args.hook:
        text = _hook(core, root)
    elif args.json:
        text = json.dumps(asdict(scan(root)), ensure_ascii=False, indent=2)
    else:
        text = render(scan(root))
    if text:
        print(text)
    return 0


def add_parsers(sub: Any, core: ModuleType) -> None:
    p = sub.add_parser("leftovers", help="việc còn dở: PR mở, nhánh chưa merge, worktree, stash, phiên khác (ADR-0200)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="in JSON")
    mode.add_argument("--hook", action="store_true", help="khối cho hook SessionStart (đọc payload ở stdin)")
    p.set_defaults(fn=lambda a: command(core, a))
