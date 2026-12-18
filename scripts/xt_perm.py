"""PERM-CHECK lõi chỉ đọc: PC-01…PC-05, PC-08 (SPEC-perm-check, D-754, ADR-0171, T-5752).

Mỗi kiểm là một hàm `pcNN(ctx) -> Result` đăng ký ở `CHECKS`; kiểm sau (PC-06, PC-07, PC-09) thêm hàm và một dòng đăng
ký. Không ghi gì, không đổi quyền: mọi lệnh ngoài đi qua MỘT hàm `Ctx.run` (mặc định `run_cmd`, test thay bằng giả).
Không đọc được nguồn → `UNK` kèm cách làm cho biết, không đoán và không tìm đường khác (`LOOP-STOP-025`). Mức tự chủ và
`merge_actor` do bên gọi đọc từ `xt.yaml` (một nhà: `xt.py`) rồi truyền vào.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import xt_automode
import xt_merge_actor

OK, WARN, UNK, FAIL = "OK", "WARN", "UNK", "FAIL"
SEVERITY = (OK, WARN, UNK, FAIL)  # tăng dần; gộp nhiều phần lấy mức nặng nhất
TIMEOUT = 30  # giây cho mỗi lệnh ngoài
AUTONOMOUS_MODES = ("auto", "bypassPermissions", "plan")  # ADR-0127: chế độ không đứng chờ hỏi
SETTINGS = xt_automode.FILES  # (".claude/settings.json", ".claude/settings.local.json")
REQUIRED_DENY = (  # mục `deny` bắt buộc (khớp nguyên văn, như `.claude/settings.json` của khung)
    "Bash(sudo *)",
    "Bash(git push --force *)",
    "Bash(git push -f *)",
    "Bash(rm -rf /*)",
    "Bash(rm -rf ~*)",
    "Read(**/*.pem)",
    "Read(**/*.key)",
    "Read(**/*id_rsa*)",
)
SCOPES = ("repo", "workflow")
STEWARD_KEY = "XT_STEWARD_TOKEN"  # tên secret, không bao giờ đọc giá trị
RULESET = ".github/rulesets/main.json"
TMP_MIN_FREE = 0.10
PY_MIN = (3, 13)
SANDBOX_TOOLS = ("socat", "bwrap")
FIX_REFRESH = "gh auth refresh -s repo,workflow"


@dataclass(frozen=True)
class Run:
    code: int
    out: str
    err: str


@dataclass(frozen=True)
class Result:
    """Một dòng kết quả: `fix` là lệnh sửa (FAIL/WARN) hoặc cách làm cho biết (UNK)."""

    id: str
    level: str
    who: str
    reason: str
    fix: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"id": self.id, "level": self.level, "who": self.who, "reason": self.reason, "fix": self.fix}


Part = tuple[str, str, str]  # (mức, lý do, lệnh sửa)
Runner = Callable[[Sequence[str]], Run]


def run_cmd(argv: Sequence[str]) -> Run:
    """Hàm DUY NHẤT gọi lệnh ngoài: không shell, không stdin, có hạn giờ. Thiếu chương trình → 127, quá hạn → 124."""
    env = dict(os.environ, GH_PROMPT_DISABLED="1", NO_COLOR="1")
    try:
        p = subprocess.run(
            list(argv), capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL, env=env
        )
    except FileNotFoundError:
        return Run(127, "", f"không thấy chương trình `{argv[0]}`")
    except subprocess.TimeoutExpired:
        return Run(124, "", f"`{argv[0]}` quá {TIMEOUT} giây")
    except OSError as exc:
        return Run(126, "", f"`{argv[0]}` không chạy được ({type(exc).__name__})")
    return Run(p.returncode, p.stdout, p.stderr)


@dataclass
class Ctx:
    """Dữ kiện đầu vào: gốc repo, payload hook, mức tự chủ (0–4) và `merge_actor` đã đọc từ xt.yaml."""

    base: Path
    level: int
    merge_actor: str = xt_merge_actor.DEFAULT
    payload: Mapping[str, Any] = field(default_factory=dict)
    run: Runner = run_cmd
    tmp: Path = field(default_factory=lambda: Path(tempfile.gettempdir()))
    python: tuple[int, int] = (sys.version_info[0], sys.version_info[1])
    platform: str = sys.platform
    which: Callable[[str], str | None] = shutil.which
    repo_info: tuple[str, str, str] | None = None  # (slug, nhánh mặc định, lý do lỗi) — đọc một lần


def first_line(text: str) -> str:
    return next((ln.strip() for ln in text.splitlines() if ln.strip()), "")[:200]


def gh_json(ctx: Ctx, args: Sequence[str]) -> tuple[Any, str]:
    """`gh <args>` qua `ctx.run`: (JSON, "") hoặc (None, lý do lấy từ dòng lỗi đầu của gh)."""
    r = ctx.run(["gh", *args])
    if r.code != 0:
        return None, first_line(r.err) or f"`gh {args[0]}` thoát {r.code}"
    try:
        return json.loads(r.out), ""
    except ValueError:
        return None, f"`gh {args[0]}` trả dữ liệu không phải JSON"


def repo(ctx: Ctx) -> tuple[str, str, str]:
    """(owner/repo, nhánh mặc định, "") hoặc ("", "", lý do) — `gh repo view` chạy một lần cho mọi kiểm."""
    if ctx.repo_info is None:
        data, why = gh_json(ctx, ["repo", "view", "--json", "nameWithOwner,defaultBranchRef"])
        info = data if isinstance(data, dict) else {}
        slug = info.get("nameWithOwner")
        ref = info.get("defaultBranchRef")
        branch = ref.get("name") if isinstance(ref, dict) else None
        if isinstance(slug, str) and slug.count("/") == 1 and isinstance(branch, str) and branch:
            ctx.repo_info = (slug, branch, "")
        else:
            ctx.repo_info = ("", "", why or "`gh repo view` thiếu nameWithOwner/defaultBranchRef")
    return ctx.repo_info


def merge(pc: str, who: str, parts: Sequence[Part]) -> Result:
    """Gộp các phần của một kiểm: mức nặng nhất; lý do và lệnh sửa của các phần khác OK (hết OK thì lý do của tất cả)."""
    level = max((p[0] for p in parts), key=SEVERITY.index)
    shown = [p for p in parts if p[0] != OK] or list(parts)
    fixes = dict.fromkeys(p[2] for p in shown if p[2])
    return Result(pc, level, who, "; ".join(p[1] for p in shown), "; ".join(fixes))


# PC-01 — chế độ quyền phiên


def pc01(ctx: Ctx) -> Result:
    mode = ctx.payload.get("permission_mode")
    if not isinstance(mode, str) or not mode:
        how = "chạy từ hook phiên (payload có permission_mode) hoặc xem chế độ ở dòng trạng thái của Claude Code"
        return Result("PC-01", UNK, "H", "payload không có permission_mode", how)
    if mode in AUTONOMOUS_MODES:
        return Result("PC-01", OK, "H", f"chế độ {mode}")
    fix = "chọn Auto: Shift+Tab hoặc `claude --permission-mode auto` (ADR-0127)"
    return Result("PC-01", WARN, "H", f"chế độ {mode[:40]} sẽ dừng chờ hỏi", fix)


# PC-02 — settings dự án


def read_settings(base: Path, rel: str) -> tuple[dict[str, Any] | None, str]:
    """(object, "") · (None, "") khi vắng tệp · (None, lý do) khi không đọc/không phân tích được."""
    path = base / rel
    if not path.is_file():
        return None, ""
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, f"{rel}: không đọc được ({type(exc).__name__})"
    if not isinstance(obj, dict):
        return None, f"{rel}: không phải object JSON"
    return obj, ""


def rules(objs: Mapping[str, dict[str, Any]], key: str) -> set[str]:
    perms = [p for o in objs.values() if isinstance(p := o.get("permissions"), dict)]
    return {r for p in perms if isinstance(lst := p.get(key), list) for r in lst if isinstance(r, str)}


def covers_bash(entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    matcher = entry.get("matcher")
    return matcher in (None, "", "*") or (isinstance(matcher, str) and "Bash" in matcher.split("|"))


def guard_hooked(obj: dict[str, Any]) -> bool:
    """Có hook PreToolUse áp cho Bash mà lệnh gọi guard."""
    hooks = obj.get("hooks")
    entries = hooks.get("PreToolUse") if isinstance(hooks, dict) else None
    if not isinstance(entries, list):
        return False
    cmds = [
        h.get("command")
        for e in entries
        if covers_bash(e) and isinstance(e.get("hooks"), list)
        for h in e["hooks"]
        if isinstance(h, dict)
    ]
    return any(isinstance(c, str) and "guard" in c for c in cmds)


def mode_keys(rel: str, obj: dict[str, Any]) -> list[str]:
    """Khoá chế độ sai chỗ của một tệp: `autoMode`/`defaultMode` (mọi giá trị) và `disableAutoMode: disable`."""
    perms = obj.get("permissions")
    perms = perms if isinstance(perms, dict) else {}
    found = xt_automode.problems(obj)
    if "defaultMode" in perms and perms.get("defaultMode") != "auto":
        found.append("permissions.defaultMode")
    if "disable" in (obj.get("disableAutoMode"), perms.get("disableAutoMode")):
        found.append("disableAutoMode: disable (autopilot cần Auto)")
    return [f"{rel}: {k}" for k in found]


def settings_gaps(objs: Mapping[str, dict[str, Any]]) -> list[str]:
    gaps: list[str] = []
    if "Bash" not in rules(objs, "allow"):
        gaps.append("permissions.allow thiếu `Bash`")
    missing = [d for d in REQUIRED_DENY if d not in rules(objs, "deny")]
    if missing:
        gaps.append("permissions.deny thiếu " + ", ".join(missing))
    ask = rules(objs, "ask")
    if ask:
        gaps.append(f"permissions.ask không rỗng ({len(ask)} mục)")
    if not any(guard_hooked(o) for o in objs.values()):
        gaps.append("không có hook PreToolUse gọi guard cho Bash")
    for rel, obj in objs.items():
        gaps.extend(mode_keys(rel, obj))
    return gaps


def pc02(ctx: Ctx) -> Result:
    objs: dict[str, dict[str, Any]] = {}
    unread: list[str] = []
    for rel in SETTINGS:
        obj, why = read_settings(ctx.base, rel)
        if why:
            unread.append(why)
        elif obj is not None:
            objs[rel] = obj
    if unread:
        return Result("PC-02", UNK, "A", "; ".join(unread), "sửa JSON của tệp settings rồi chạy lại")
    if SETTINGS[0] not in objs:
        return Result("PC-02", FAIL, "A", f"thiếu {SETTINGS[0]}", "khôi phục tệp từ bản cài của khung (install.py)")
    gaps = settings_gaps(objs)
    if gaps:
        fix = "sửa .claude/settings*.json bằng Edit, nêu lý do trong commit (RUNBOOK-AUTO-MODE)"
        return Result("PC-02", FAIL, "A", "; ".join(gaps), fix)
    return Result("PC-02", OK, "A", "settings dự án đủ allow/deny/ask/guard, không khoá chế độ sai chỗ")


# PC-03 — GitHub CLI


def gh_account(ctx: Ctx) -> tuple[dict[str, Any] | None, Part]:
    """Tài khoản `gh` đang dùng: (mục hosts, phần OK) hoặc (None, phần FAIL/UNK)."""
    data, why = gh_json(ctx, ["auth", "status", "--active", "--json", "hosts"])
    hosts = data.get("hosts") if isinstance(data, dict) else None
    if not isinstance(hosts, dict):
        return None, (UNK, f"không đọc được `gh auth status` ({why or 'dạng lạ'})", "cài gh có `auth status --json`")
    active = [
        a for lst in hosts.values() if isinstance(lst, list) for a in lst if isinstance(a, dict) and a.get("active")
    ]
    if not active:
        return None, (FAIL, "gh chưa đăng nhập", "gh auth login")
    acct = active[0]
    login = str(acct.get("login", "?"))[:60]
    if acct.get("state") != "success":
        return None, (FAIL, f"phiên gh của `{login}` lỗi", "gh auth login")
    return acct, (OK, f"gh đăng nhập `{login}`", "")


def scope_part(acct: Mapping[str, Any]) -> Part:
    raw = acct.get("scopes")
    have = {s.strip() for s in raw.split(",")} - {""} if isinstance(raw, str) else set()
    if not have:
        how = "token fine-grained hoặc từ biến môi trường: kiểm quyền Contents và Workflows của token trên GitHub"
        return (UNK, "gh không báo scope của token", how)
    missing = [s for s in SCOPES if s not in have]
    if missing:
        return (FAIL, "token gh thiếu scope " + ", ".join(missing), FIX_REFRESH)
    return (OK, "scope repo, workflow", "")


def push_part(ctx: Ctx, login: str) -> Part:
    slug, _branch, why = repo(ctx)
    if why:
        return (UNK, f"không xác định được repo ({why})", "chạy trong repo có remote GitHub")
    perms, why = gh_json(ctx, ["api", f"repos/{slug}", "--jq", ".permissions"])
    if not isinstance(perms, dict):
        return (UNK, f"không đọc được quyền trên {slug} ({why or 'dạng lạ'})", f"gh api repos/{slug} --jq .permissions")
    if perms.get("push") is True:
        return (OK, f"`{login}` có push trên {slug}", "")
    return (
        FAIL,
        f"`{login}` không có push trên {slug}",
        f"chủ repo cấp quyền Write cho `{login}` (Settings → Collaborators)",
    )


def pc03(ctx: Ctx) -> Result:
    acct, auth = gh_account(ctx)
    if acct is None:
        return merge("PC-03", "H", [auth])
    login = str(acct.get("login", "?"))[:60]
    return merge("PC-03", "H", [auth, scope_part(acct), push_part(ctx, login)])


# PC-04 — máy merge


def secret_names(data: Any, key: str) -> set[str] | None:
    """Tên trong danh sách secret (`gh secret list --json name` là list; API organization-secrets là {secrets: [...]})."""
    items = data.get(key) if key and isinstance(data, dict) else data
    if not isinstance(items, list):
        return None
    return {n for d in items if isinstance(d, dict) and isinstance(n := d.get("name"), str)}


def org_shared(ctx: Ctx, slug: str) -> Part | None:
    """Secret tổ chức chia cho repo: có tên → OK; chủ không phải tổ chức (404/422) → None; lỗi khác → UNK."""
    data, why = gh_json(ctx, ["api", f"repos/{slug}/actions/organization-secrets"])
    names = secret_names(data, "secrets")
    if names is None:
        if "HTTP 404" in why or "HTTP 422" in why:
            return None
        return (UNK, f"không đọc được secret tổ chức ({why or 'dạng lạ'})", "chủ xem Settings → Secrets → Actions")
    return (OK, f"{STEWARD_KEY} là secret tổ chức", "") if STEWARD_KEY in names else None


def pc04(ctx: Ctx) -> Result:
    actor = ctx.merge_actor
    if actor not in xt_merge_actor.ACTORS:
        return Result("PC-04", UNK, "H", f"merge_actor lạ: {actor[:40]}", "đặt merge_actor: steward|session|human")
    if actor != "steward":
        return Result("PC-04", OK, "H", f"merge_actor: {actor} — không cần {STEWARD_KEY}")
    slug, _branch, why = repo(ctx)
    if why:
        return Result("PC-04", UNK, "H", f"không xác định được repo ({why})", "chạy trong repo có remote GitHub")
    data, why = gh_json(ctx, ["secret", "list", "--repo", slug, "--json", "name"])
    names = secret_names(data, "")
    if names is None:
        how = f"cần quyền admin: chủ chạy `gh secret list --repo {slug}`"
        return Result("PC-04", UNK, "H", f"không đọc được danh sách secret ({why or 'dạng lạ'})", how)
    if STEWARD_KEY in names:
        return Result("PC-04", OK, "H", f"có secret {STEWARD_KEY}")
    shared = org_shared(ctx, slug)
    if shared is not None:
        return merge("PC-04", "H", [shared])
    fix = f"gh secret set {STEWARD_KEY} --repo {slug}"
    return Result("PC-04", FAIL, "H", f"merge_actor: steward mà thiếu secret {STEWARD_KEY}", fix)


# PC-05 — ruleset nhánh chính


def parse_rules(data: Any) -> tuple[set[str], bool] | None:
    """(tên check bắt buộc, strict up-to-date) từ list rule dạng `rules/branches/{b}` hoặc `rules` của tệp ruleset."""
    if not isinstance(data, list):
        return None
    names: set[str] = set()
    strict = False
    for rule in data:
        if not isinstance(rule, dict):
            return None
        if rule.get("type") != "required_status_checks":
            continue
        params = rule.get("parameters")
        if not isinstance(params, dict):
            return None
        checks = params.get("required_status_checks")
        if not isinstance(checks, list):
            return None
        strict |= params.get("strict_required_status_checks_policy") is True
        names |= {c["context"] for c in checks if isinstance(c, dict) and isinstance(c.get("context"), str)}
    return names, strict


def classic_checks(ctx: Ctx, slug: str, ref: str) -> tuple[set[str], bool] | str:
    """Bảo vệ nhánh kiểu cũ: 404 = không bảo vệ (rỗng); lỗi khác → lý do."""
    data, why = gh_json(ctx, ["api", f"repos/{slug}/branches/{ref}/protection/required_status_checks"])
    if data is None and "HTTP 404" in why:
        return set(), False
    contexts = data.get("contexts") if isinstance(data, dict) else None
    if not isinstance(contexts, list):
        return f"không đọc được bảo vệ nhánh ({why or 'dạng lạ'})"
    return {c for c in contexts if isinstance(c, str)}, data.get("strict") is True


def live_checks(ctx: Ctx, slug: str, branch: str) -> tuple[set[str], bool] | str:
    """Check bắt buộc đang hiệu lực của nhánh: rules (đọc được với quyền đọc), không có thì bảo vệ kiểu cũ."""
    ref = urllib.parse.quote(branch, safe="")
    data, why = gh_json(ctx, ["api", f"repos/{slug}/rules/branches/{ref}?per_page=100"])
    parsed = parse_rules(data)
    if parsed is None:
        return f"không đọc được rules của nhánh {branch} ({why or 'dạng lạ'})"
    return parsed if parsed[0] else classic_checks(ctx, slug, ref)


def declared_checks(base: Path) -> set[str] | str:
    """Check khai ở `.github/rulesets/main.json` của repo; vắng tệp → rỗng (chỉ đòi có ít nhất một check)."""
    obj, why = read_settings(base, RULESET)
    if why:
        return why
    parsed = parse_rules(obj.get("rules")) if obj is not None else (set(), False)
    return parsed[0] if parsed is not None else f"{RULESET}: `rules` dạng lạ"


def pc05(ctx: Ctx) -> Result:
    slug, branch, why = repo(ctx)
    live = live_checks(ctx, slug, branch) if not why else f"không xác định được repo ({why})"
    want = declared_checks(ctx.base)
    if isinstance(live, str) or isinstance(want, str):
        reason = live if isinstance(live, str) else str(want)
        return Result("PC-05", UNK, "H", reason, f"chủ (admin) chạy `gh api repos/{slug or '{owner}/{repo}'}/rulesets`")
    names, strict = live
    gaps = [] if names else [f"nhánh {branch} không có check bắt buộc"]
    missing = sorted(want - names)
    if missing:
        gaps.append("thiếu check bắt buộc " + ", ".join(missing))
    if ctx.level >= 3 and not strict:
        gaps.append(f"L{ctx.level} cần strict up-to-date")
    if gaps:
        fix = f"chủ (admin) áp {RULESET}: `gh api --method PUT repos/{slug}/rulesets/<id> --input {RULESET}`"
        return Result("PC-05", FAIL, "H", "; ".join(gaps), fix)
    return Result("PC-05", OK, "H", f"nhánh {branch}: {len(names)} check bắt buộc" + (", strict" if strict else ""))


# PC-08 — môi trường


def tmp_part(ctx: Ctx) -> Part:
    try:
        usage = shutil.disk_usage(ctx.tmp)
    except OSError as exc:
        return (UNK, f"không đo được {ctx.tmp} ({type(exc).__name__})", f"df -h {ctx.tmp}")
    free = usage.free / usage.total if usage.total else 0.0
    if free < TMP_MIN_FREE:
        return (FAIL, f"{ctx.tmp} còn {free:.0%} (< {TMP_MIN_FREE:.0%})", "python3 scripts/xt.py tmp-clean")
    return (OK, f"{ctx.tmp} còn {free:.0%}", "")


def python_part(ctx: Ctx) -> Part:
    ver = ".".join(map(str, ctx.python))
    if ctx.python < PY_MIN:
        return (WARN, f"CPython {ver} < 3.13", "cài CPython ≥ 3.13")
    return (OK, f"CPython {ver}", "")


def sandbox_part(ctx: Ctx) -> Part:
    """Sandbox Claude bật trên Linux mà thiếu socat/bubblewrap → phiên chạy ngoài sandbox (LOOP-HARNESS-022)."""
    obj, _why = read_settings(ctx.base, SETTINGS[0])
    sandbox = obj.get("sandbox") if obj is not None else None
    if not (isinstance(sandbox, dict) and sandbox.get("enabled") is True and ctx.platform.startswith("linux")):
        return (OK, "không cần socat/bubblewrap", "")
    missing = [t for t in SANDBOX_TOOLS if ctx.which(t) is None]
    if missing:
        return (WARN, "sandbox bật mà thiếu " + ", ".join(missing), "sudo apt-get install socat bubblewrap")
    return (OK, "socat, bubblewrap có", "")


def pc08(ctx: Ctx) -> Result:
    return merge("PC-08", "A+H", [tmp_part(ctx), python_part(ctx), sandbox_part(ctx)])


CHECKS: dict[str, Callable[[Ctx], Result]] = {
    "PC-01": pc01,
    "PC-02": pc02,
    "PC-03": pc03,
    "PC-04": pc04,
    "PC-05": pc05,
    "PC-08": pc08,
}


def run_all(ctx: Ctx) -> list[Result]:
    """Chạy mọi kiểm theo thứ tự ID; kiểm này đọc lỗi không chặn kiểm khác (S-902, S-907)."""
    return [check(ctx) for check in CHECKS.values()]
