"""`merge-check --repo`: PR ở repo khác repo của phiên (ADR-0195).

Hai lớp luật, lớp nào không đọc chắc được thì không cho merge:
- repo của phiên phải khai repo đích ở khoá `merge_repos`, ở cả cây làm việc lẫn `xt.yaml` của nhánh chính trên GitHub;
- luật merge là của repo đích, đọc từ `xt.yaml` ở nhánh đích của PR trên GitHub. Bản đọc được dựng thành một dự án tạm rồi
  chạy đúng đường quyết định của `merge-check`, nên không có bộ luật thứ hai và không tệp nào ở máy ảnh hưởng kết quả.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
import urllib.parse
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Any

from xt_acceptance import LEDGER
from xt_merge_actor import check_verdict, effective
from xt_merge_actor import error as actor_error
from xt_merge_intent import MergeIntent, RepoTarget, at_host
from xt_merge_queue import gate, stall_minutes
from xt_policy_types import ActorFacts, actor_from

KEY = "merge_repos"
OWNER = r"[A-Za-z0-9](?:[A-Za-z0-9_-]*[A-Za-z0-9])?"
NAME = r"(?!\.{1,2}\Z)[A-Za-z0-9_.-]+"
SLUG = re.compile(rf"{OWNER}/{NAME}")
ENTRY = re.compile(rf"{OWNER}/(?:\*|{NAME})")
NUMBER = re.compile(r"[1-9][0-9]{0,9}")
# Giá trị rỗng = mặc định của `merge-check`, luôn là phía chặt.
CHOICES = {
    "merge_autonomy": ("L0", "L1", "L2", "L3", "L4"),
    "merge_hard_exceptions": ("human", "auto"),
    "merge_review": ("optional", "required"),
    "merge_queue": ("fifo", "off"),
    "immediate_review": ("on", "off"),
    "delivery_phase": ("build", "harden"),
    "pr_title_check": ("on", "off"),
}
LAW_KEYS = {*CHOICES, KEY, "merge_actor", "merge_queue_stall_minutes", "merge_risk_paths"}
LAW_KEYS |= {"acceptance_paths", "review_identity"}
# Dòng trông như khoá luật: tên `merge_…` bất kỳ hoặc khoá đã biết, kể cả khi trước hay sau tên có khoảng trắng, nháy, ngoặc,
# ký tự vô hình.
LAW_LINE = re.compile(rf"[^\w#]*(merge[_-][\w-]*|{'|'.join(sorted(LAW_KEYS))})[^\w:-]*:", re.I)
# Bộ đọc `xt.yaml` đã commit giữ BOM nên không thấy khoá ở dòng đầu, và PR đổi khoá đó không bị giữ cho người merge. Vì vậy
# tệp có BOM thì không dùng, ở cả hai phía; gỡ BOM ở đây là cho hiệu lực một khoá chưa ai duyệt.
BOM = "\ufeff"


def _key_names(core: ModuleType, text: str) -> list[str]:
    return [m[1] for m in map(core.YAML_KEY_RE.match, text.splitlines()) if m]


def _listed(core: ModuleType, text: str, slug: str) -> bool:
    """`slug` (chữ thường) khớp `merge_repos` của `text`. Tệp có BOM, khoá lặp hay một phần tử hỏng thì không cho repo nào."""
    if text.startswith(BOM):
        return False
    raw = core._yaml_keys(text).get(KEY, "") if _key_names(core, text).count(KEY) == 1 else ""
    entries = [entry.strip() for entry in raw.split(",")]
    if not all(ENTRY.fullmatch(entry) for entry in entries):  # so trước khi hạ chữ thường: U+212A hạ thành `k` ASCII
        return False
    return bool({slug, slug.split("/")[0] + "/*"} & {entry.lower() for entry in entries})


def _require_listed(core: ModuleType, session: RepoTarget, slug: str) -> None:
    base = core.project_dir()
    disk = base / "xt.yaml"
    if not disk.is_file() or not _listed(core, disk.read_text(encoding="utf-8"), slug):
        raise core.PrInputError(f"{KEY} trong xt.yaml của phiên không cho {slug}")
    with at_host(core.PR_READ_HOST, session.host):
        text = core._contents_read(session.path, core.project_prefix() + "xt.yaml", None)[0]
    if not text or not _listed(core, text, slug):
        raise core.PrInputError(
            f"{KEY} ở nhánh chính của {session.repo} trên GitHub không cho {slug}, hoặc không đọc được"
        )


def law_error(core: ModuleType, text: str) -> str:
    """Lý do không dùng được luật merge của repo đích ('' = dùng được): BOM, khoá lạ, lặp, giá trị lạ, dòng bộ đọc phẳng bỏ qua."""
    if text.startswith(BOM):
        return "tệp có BOM ở đầu"
    keys, names = core._yaml_keys(text), _key_names(core, text)
    for line in text.splitlines():
        if (m := LAW_LINE.match(line)) and (m[1] not in LAW_KEYS or m[1] not in _key_names(core, line)):
            return f"khoá lạ hoặc viết sai dạng: {m[1]}"
    if twice := sorted(key for key in LAW_KEYS if names.count(key) > 1):
        return f"khoá lặp: {', '.join(twice)}"
    if wrong := [key for key, allowed in CHOICES.items() if keys.get(key, "") not in ("", *allowed)]:
        return f"giá trị lạ ở {', '.join(wrong)}"
    if (stall := keys.get("merge_queue_stall_minutes", "")) and stall_minutes(stall) is None:
        return "giá trị lạ ở merge_queue_stall_minutes"
    return actor_error(keys) or ""


def _law_files(core: ModuleType, target: RepoTarget, branch: str) -> dict[str, str]:
    """Tệp luật của repo đích ở đầu nhánh đích, chỉ đọc qua REST."""
    ref = urllib.parse.quote(f"refs/heads/{branch}", safe="/")
    with at_host(core.PR_READ_HOST, target.host):
        text = core._contents_read(target.path, "xt.yaml", ref)[0]
        ledger, absent = core._contents_read(target.path, LEDGER, ref)
    if not text:
        raise core.PrInputError(f"{target.repo} không có xt.yaml ở {branch}, hoặc không đọc được")
    if ledger is None:
        raise core.PrInputError(f"không đọc được {LEDGER} ở {branch} của {target.repo}")
    if why := law_error(core, text):
        raise core.PrInputError(f"xt.yaml ở {branch} của {target.repo}: {why}")
    return {"xt.yaml": text, **({} if absent else {LEDGER: ledger})}


@contextmanager
def mirror(core: ModuleType, target: RepoTarget, branch: str) -> Iterator[None]:
    """Dự án tạm mà cây làm việc và `origin/<branch>` chỉ chứa luật vừa đọc của repo đích; `project_dir()` trỏ vào nó."""
    files = _law_files(core, target, branch)
    stream = f"commit refs/remotes/origin/{branch}\ncommitter xt <xt@localhost> 0 +0000\ndata 0\n"
    stream += "".join(f"M 100644 inline {name}\ndata {len(t.encode())}\n{t}\n" for name, t in files.items())
    before = os.environ.get("CLAUDE_PROJECT_DIR")
    with tempfile.TemporaryDirectory(prefix="xt-merge-repos-") as tmp:
        base, env = Path(tmp).resolve(), core._go_git_env()
        (base / "xt.yaml").write_text(files["xt.yaml"], encoding="utf-8", newline="")
        core._git(base, "init", "-q", "--template=", env=env)
        if core._git(base, "fast-import", "--quiet", env=env, stdin=stream).returncode != 0:
            raise core.PrInputError(f"không dựng được bản luật của {target.repo} ở nhánh {branch}")
        os.environ["CLAUDE_PROJECT_DIR"] = str(base)
        try:
            yield
        finally:
            os.environ.pop("CLAUDE_PROJECT_DIR")
            if before is not None:
                os.environ["CLAUDE_PROJECT_DIR"] = before


def _target_branch(core: ModuleType, target: RepoTarget, number: str) -> tuple[MergeIntent, str]:
    """(ý định merge, nhánh đích). Đọc KHÔNG kèm `--hostname`: `gh pr merge --repo owner/repo` cũng dùng host mặc định đó,
    nên phản hồi phải mang đúng host của phiên."""
    pull = core._gh_one(f"{target.path}/pulls/{number}")
    intent = MergeIntent.from_pull(pull)
    if intent is None or (intent.target, intent.pr) != (target, int(number)):
        raise core.PrInputError(f"PR trả về không khớp host, repo hoặc số đã yêu cầu ({target.pull_url(number)})")
    branch = str(pull["base"].get("ref") or "")
    if not branch or not branch.isprintable() or " " in branch:
        raise core.PrInputError(f"PR #{number} không có nhánh đích hợp lệ")
    return intent, branch


def _decide(core: ModuleType, target: RepoTarget, number: str) -> dict[str, Any]:
    intent, branch = _target_branch(core, target, number)
    with mirror(core, target, branch):
        pr = core._pr_rest(number, local_check=False, target=target)
        if pr.get("live_intent") != intent._asdict() or pr.get("baseRefName") != branch:
            raise core.PrInputError(f"PR #{number} vừa đổi trong lúc kiểm")
        d, notes = core._merge_eval(pr, refresh=False)
        d = core.derived_steward_only(gate(core, pr, d, ""))
        actor = actor_from(effective(core, pr))
    d = check_verdict(d, ActorFacts(actor, actor == "steward"))
    # `next`, `next_rest`, `ready_do` của `merge-check` trỏ vào repo của phiên: thay hết bằng lệnh nêu rõ repo.
    d = {k: v for k, v in d.items() if k not in ("next_rest", "ready_do")}
    again = f"làm ở {target.repo}, rồi chạy lại merge-check --pr {number} --repo {target.repo}"
    pinned = f"gh pr merge {number} --repo {target.repo} --squash --match-head-commit {intent.expected_head}"
    return {**d, "next": pinned if d["verdict"] == "merge" else again, "notes": notes}


def check(core: ModuleType, args: argparse.Namespace) -> dict[str, Any]:
    """Quyết định `merge-check` cho PR `args.pr` của `args.repo`. `cross_repo` False: repo của phiên, guard dùng luật cũ."""
    if args.pr_json or not NUMBER.fullmatch(args.pr or "") or not SLUG.fullmatch(args.repo):
        raise core.PrInputError("--repo cần dạng owner/repo, --pr là một số, và không đi cùng --pr-json")
    slug, session = args.repo.lower(), core._pr_checkout()
    if slug == session.repo:
        return {**_refusal("repo của phiên: chạy merge-check không kèm --repo"), "cross_repo": False}
    _require_listed(core, session, slug)
    return {**_decide(core, RepoTarget(session.host, slug), args.pr), "cross_repo": True}


def _refusal(why: str) -> dict[str, Any]:
    """Không có `hard`: guard đọc thành không xác minh được."""
    return {"verdict": "lỗi", "reasons": [why], "cross_repo": True}


def run(core: ModuleType, args: argparse.Namespace) -> int:
    """Exit 0 chỉ khi verdict là `merge`; 2 khi không kiểm được."""
    try:
        d = check(core, args)
    except (core.PrInputError, OSError, ValueError) as exc:
        d = _refusal(str(exc))
    if args.json:
        print(json.dumps(d, ensure_ascii=False))
    elif "hard" in d:
        show(d, d["notes"], core.PHASE_DEFER_NOTE)
    else:
        print(f"LỖI · {'; '.join(d['reasons'])}")
    return 0 if d["verdict"] == "merge" else 1 if "hard" in d else 2


def show(d: dict[str, Any], notes: list[str], deferred: str) -> None:
    """Bản chữ của `merge-check`, chung cho repo của phiên và repo khác."""
    print(f"{d['verdict'].upper()} · PR #{d['pr']} · làn {d['lane']}")
    late = [f"{deferred} — chưa có review sạch ở head"] if d["review_deferred"] else []
    for reason in [*d["reasons"], *late, *notes]:
        print(f"  - {reason}")
    if d["next"]:
        print(f"→ {d['next']}")
