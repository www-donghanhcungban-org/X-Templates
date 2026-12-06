"""`xt.py up` (SPEC-up 1.0, ADR-0137): một lệnh khởi động phiên tự chủ.

Kiểm mọi thứ một vòng autopilot cần để chạy tới xong (UP-01…UP-11), chia việc lệch thành ba khối — agent tự làm, cần
người một lần đầu phiên, việc người cuối kế hoạch — rồi in một dòng "Bước kế". Mặc định chỉ đọc. `--apply` chỉ làm phần
đảo ngược được: `doctor --fix`, cài đặt merge của repo khi có quyền admin (giá trị cũ ghi ra `.autopilot/up/` trước),
`tmp-clean`, `loop init`. Không ghi ruleset, secret, quyền Actions, `~/.claude`, `autoMode` (D-758). Mọi thứ chạm ra ngoài
tiến trình (gh, mạng, đĩa, tiến trình con) đi qua `Probe` để test thay bằng giả.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

OK, INFO, WARN, FAIL, UNK = "OK", "INFO", "WARN", "FAIL", "UNK"
TITLES = {
    "UP-01": "chế độ quyền",
    "UP-02": "công cụ",
    "UP-03": "quyền GitHub",
    "UP-04": "cài đặt merge",
    "UP-05": "ruleset nhánh mặc định",
    "UP-06": "mạng",
    "UP-07": "settings dự án",
    "UP-08": "thư mục tạm",
    "UP-09": "vòng autopilot",
    "UP-10": "kế hoạch",
    "UP-11": "tiếp tục sau hạn mức",
}
AUTONOMOUS_MODES = ("auto", "plan", "bypassPermissions")
MERGE_PROFILE: dict[str, Any] = {  # SPEC-up §2.5, D-758; không đổi allow_auto_merge (ADR-0036)
    "allow_squash_merge": True,
    "allow_merge_commit": False,
    "allow_rebase_merge": False,
    "squash_merge_commit_title": "PR_TITLE",
    "delete_branch_on_merge": True,
}
REQUIRED_HOOKS = ("SessionStart", "PreToolUse", "Stop")
HOSTS_KEY, HOSTS_DEFAULT = "up_hosts", "api.github.com"
HOST_RE = re.compile(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+")
TMP_MIN_FREE = 0.10
OFFLINE = "--offline"  # chi tiết của dòng bỏ qua vì `--offline`; `--brief` gộp chúng thành một dòng
BRIEF_MAX, LINE_MAX = 900, 80
GH_UP_TIMEOUT, REACH_TIMEOUT = 15, 8
CHOOSE_AUTO = (
    "chọn Auto: terminal Shift+Tab hoặc `claude --permission-mode auto`; phiên cloud: bộ chọn chế độ quyền → Auto"
)


@dataclass
class Row:
    id: str
    level: str
    detail: str
    who: str = ""  # A = agent tự làm, H = chỉ người, rỗng = không có việc
    fix: str = ""
    apply: bool = False  # `up --apply` tự làm dòng này
    title: str = ""

    def __post_init__(self) -> None:
        self.title = self.title or TITLES[self.id]


@dataclass
class Probe:
    gh: Callable[[str], tuple[Any, str]]  # đường REST → (giá trị JSON, lỗi)
    reach: Callable[[str], str]  # host → lý do không tới được, rỗng = tới được
    disk: Callable[[str], tuple[int, int]]  # đường → (byte trống, tổng byte)
    run: Callable[[list[str]], int]  # argv → exit code
    env: dict[str, str] = field(default_factory=lambda: dict(os.environ))


@dataclass
class Report:
    rows: list[Row]
    repo: dict[str, Any]
    drift: dict[str, Any]
    plan: str
    plan_human: list[tuple[str, str]]
    live: str


def _gh_call(core: ModuleType) -> Callable[[str], tuple[Any, str]]:
    def call(path: str) -> tuple[Any, str]:
        try:
            vals = core._gh_api_once(path, GH_UP_TIMEOUT)
        except (core.PrInputError, ValueError) as exc:
            return None, str(exc)
        return (vals[0] if vals else None), ""

    return call


def reach(host: str) -> str:
    """Rỗng khi `https://host/` trả lời (kể cả 4xx/5xx — mạng đã tới); không thì lý do. Đi qua HTTPS_PROXY như gh."""
    if not HOST_RE.fullmatch(host):
        return "tên host không hợp lệ"
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://{host}/", method="HEAD"), timeout=REACH_TIMEOUT).close()
    except urllib.error.HTTPError:
        return ""
    except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
        return str(getattr(exc, "reason", exc))
    return ""


def disk(path: str) -> tuple[int, int]:
    usage = shutil.disk_usage(path)
    return usage.free, usage.total


def run(argv: list[str], base: Path) -> int:
    sys.stdout.flush()
    return subprocess.run(argv, cwd=base, stdout=2, check=False).returncode  # stdout con → stderr: `--json` giữ sạch


def default_probe(core: ModuleType, base: Path) -> Probe:
    return Probe(_gh_call(core), reach, disk, lambda argv: run(argv, base))


def _remote(env: dict[str, str]) -> bool:
    return env.get("CLAUDE_CODE_REMOTE") == "true"


def check_mode(mode: str, env: dict[str, str]) -> Row:
    if not mode:
        how = "get_session → permission_mode" if _remote(env) else "payload hook SessionStart hoặc /status"
        return Row("UP-01", UNK, "không biết chế độ", "A" if _remote(env) else "H", f"{how}, rồi `up --mode <M>`")
    if mode in AUTONOMOUS_MODES:
        return Row("UP-01", OK, mode)
    return Row("UP-01", WARN, f"{mode} — vòng tự chủ sẽ dừng chờ duyệt", "H", CHOOSE_AUTO)


def check_tools(core: ModuleType, base: Path, py: tuple[int, ...]) -> Row:
    missing = [n for n in ("git", "gh") if not shutil.which(n)]
    if py < (3, 13):
        missing.insert(0, f"CPython ≥ 3.13 (đang {py[0]}.{py[1]})")
    if missing:
        return Row("UP-02", FAIL, "thiếu " + ", ".join(missing), "H", "cài công cụ thiếu rồi chạy lại")
    if core._git(base, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        return Row(
            "UP-02", WARN, "clone nông — progress-check và G7 cần lịch sử", "A", "git fetch --unshallow --tags origin"
        )
    return Row("UP-02", OK, "python ≥ 3.13, git, gh")


def check_github(probe: Probe) -> tuple[Row, dict[str, Any]]:
    repo, err = probe.gh("repos/{owner}/{repo}")
    if err or not isinstance(repo, dict):
        fix = "`gh auth login` (phiên cloud: kết nối GitHub của phiên) rồi chạy lại"
        return Row("UP-03", FAIL, err or "không đọc được repo", "H", fix), {}
    raw = repo.get("permissions")
    perms: dict[str, Any] = raw if isinstance(raw, dict) else {}
    name = repo.get("full_name", "?")
    if not perms.get("push"):
        return Row(
            "UP-03", FAIL, f"{name}: không có quyền push", "H", "cấp quyền ghi repo cho tài khoản/App của phiên"
        ), {}
    return Row("UP-03", OK, f"{name}: push{', admin' if perms.get('admin') else ''}"), repo


def check_merge(repo: dict[str, Any], xt: str) -> tuple[Row, dict[str, Any]]:
    if not repo:
        return Row("UP-04", UNK, "cần UP-03"), {}
    missing = [k for k in MERGE_PROFILE if k not in repo]
    if missing:
        return Row("UP-04", UNK, "repo không trả " + ", ".join(missing), fix="cần quyền admin để đọc"), {}
    drift = {k: v for k, v in MERGE_PROFILE.items() if repo[k] != v}
    if not drift:
        return Row("UP-04", OK, "khớp hồ sơ squash (SPEC-up §2.5)"), {}
    detail = ", ".join(f"{k}={json.dumps(repo[k])} (hồ sơ {json.dumps(v)})" for k, v in drift.items())
    if repo["permissions"].get("admin"):
        return Row("UP-04", WARN, detail, "A", f"{xt} up --apply", apply=True), drift
    return Row("UP-04", WARN, detail, "H", "chủ repo: Settings → General → Pull Requests theo SPEC-up §2.5"), {}


def check_ruleset(probe: Probe, repo: dict[str, Any], xt: str) -> Row:
    if not repo:
        return Row("UP-05", UNK, "cần UP-03")
    branch = urllib.parse.quote(str(repo.get("default_branch") or "main"), safe="/")
    rules, err = probe.gh(f"repos/{{owner}}/{{repo}}/rules/branches/{branch}")
    if err or not isinstance(rules, list):
        return Row("UP-05", UNK, err or "không đọc được ruleset", fix="chạy lại khi gh đọc được")
    if any(isinstance(r, dict) and r.get("type") == "required_status_checks" for r in rules):
        return Row("UP-05", OK, f"{branch}: có required_status_checks")
    return Row("UP-05", WARN, f"{branch}: không bắt check CI trước merge", "H", f"{xt} admin-plan --script")


def check_network(core: ModuleType, base: Path, probe: Probe) -> Row:
    raw = core._xt_keys(base).get(HOSTS_KEY) or HOSTS_DEFAULT
    hosts = [h for h in re.split(r"[\s,\[\]'\"]+", raw) if h]
    bad = [f"{h} ({why})" for h in hosts if (why := probe.reach(h))]
    if not bad:
        return Row("UP-06", OK, ", ".join(hosts))
    if _remote(probe.env):
        return Row(
            "UP-06", WARN, "không tới: " + ", ".join(bad), "A", "update_environment add_allowed_hosts (người duyệt)"
        )
    return Row("UP-06", WARN, "không tới: " + ", ".join(bad), "H", "mở mạng/proxy tới các host trên")


def check_settings(core: ModuleType, base: Path) -> Row:
    rel = ".claude/settings.json"
    data = core._read_json_obj(base / rel)
    if data is None:
        return Row("UP-07", FAIL, f"không đọc được {rel}", "A", f"`git checkout -- {rel}` hoặc cài lại khung")
    automode = core.addon("automode")
    issues = list(automode.problems(data)) if automode else []
    hooks = data.get("hooks") if isinstance(data.get("hooks"), dict) else {}
    issues += [f"thiếu hook {h}" for h in REQUIRED_HOOKS if not hooks.get(h)]
    if issues:
        return Row("UP-07", WARN, "; ".join(issues), "A", f"sửa {rel} (Edit, lý do trong commit)")
    return Row("UP-07", OK, "hook " + "/".join(REQUIRED_HOOKS))


def check_tmp(probe: Probe, xt: str) -> Row:
    path = tempfile.gettempdir()
    free, total = probe.disk(path)
    ratio = free / total if total else 0.0
    if ratio < TMP_MIN_FREE:
        return Row("UP-08", FAIL, f"{path} còn {ratio:.0%}", "A", f"{xt} tmp-clean", apply=True)
    return Row("UP-08", OK, f"{path} còn {ratio:.0%}")


def check_loop(core: ModuleType, base: Path, live: str, plan: str, xt: str) -> Row:
    if not live:
        fix = (
            f"{xt} up --apply --plan {plan}"
            if plan
            else "lập PLAN (mẫu templates/PLAN.md) rồi `up --apply --plan <PLAN>`"
        )
        return Row("UP-09", WARN, "chưa có vòng đang chạy", "A", fix, apply=bool(plan))
    if core.loop_verdict(base).get("verdict") == "blocked":
        return Row("UP-09", WARN, "vòng BLOCKED", "H", f"`{xt} loop status`, xem lý do rồi `loop unblock`")
    if core.session_mismatch(core.read_state(base) or {}):
        return Row("UP-09", WARN, "vòng gắn phiên khác", "A", f"{xt} loop attach")
    return Row("UP-09", OK, live)


def plan_tasks(core: ModuleType, path: Path) -> tuple[int, list[tuple[str, str]]]:
    """(số task mở tự làm, [(ID, lý do)] task mở có khoá `người:`) của một PLAN."""
    open_ = [t for t in core.parse_plan(path) if t["state"] == " "]
    human = [(t["id"], m[1].strip()) for t in open_ if (m := core.HUMAN_TASK_RE.search(t["rest"]))]
    return len(open_) - len(human), human


def inventory(core: ModuleType, base: Path) -> dict[str, tuple[int, list[tuple[str, str]]]]:
    return {p.relative_to(base).as_posix(): plan_tasks(core, p) for p in sorted(base.glob("docs/autopilot/PLAN*.md"))}


def best_plan(inv: dict[str, tuple[int, list[tuple[str, str]]]]) -> str:
    """PLAN có nhiều task tự làm nhất (hoà → tên sau, thường là đợt mới hơn); không còn task tự làm → rỗng."""
    ranked = sorted((n, name) for name, (n, _) in inv.items() if n)
    return ranked[-1][1] if ranked else ""


def check_plans(inv: dict[str, tuple[int, list[tuple[str, str]]]], plan: str) -> Row:
    own = sum(n for n, _ in inv.values())
    human = sum(len(h) for _, h in inv.values())
    return Row("UP-10", INFO, f"{len(inv)} PLAN, {own} task tự làm, {human} việc người; gợi ý: {plan or '(không)'}")


def check_quota(env: dict[str, str]) -> Row:
    if _remote(env):
        fix = "khởi vòng xong: get_session → send_later 'tiếp tục' tại rate_limit_info.resetsAt + 2 phút (D-761)"
        return Row("UP-11", INFO, "phiên cloud không tự chạy tiếp khi hết hạn mức", "A", fix)
    return Row(
        "UP-11", INFO, "hết hạn mức thì phiên dừng", "H", '/config → bật "Continue automatically at usage limit"'
    )


def collect(core: ModuleType, base: Path, args: argparse.Namespace, mode: str, probe: Probe) -> Report:
    xt = core.xt_cmd(base)
    live = core._live_loop(base)
    inv = inventory(core, base)
    plan = args.plan or (str((core.read_state(base) or {}).get("plan") or "") if live else "") or best_plan(inv)
    rows = [check_mode(mode, probe.env), check_tools(core, base, sys.version_info[:2])]
    repo: dict[str, Any] = {}
    drift: dict[str, Any] = {}
    if args.offline:
        rows += [Row(i, UNK, OFFLINE, fix="chạy lại không --offline") for i in ("UP-03", "UP-04", "UP-05", "UP-06")]
    else:
        github, repo = check_github(probe)
        merge, drift = check_merge(repo, xt)
        rows += [github, merge, check_ruleset(probe, repo, xt), check_network(core, base, probe)]
    rows += [check_settings(core, base), check_tmp(probe, xt), check_loop(core, base, live, plan, xt)]
    rows += [check_plans(inv, plan), check_quota(probe.env)]
    human = plan_tasks(core, base / plan)[1] if plan and (base / plan).is_file() else []
    return Report(rows, repo, drift, plan, human, live)


def blocks(rep: Report) -> tuple[list[str], list[str]]:
    """(Agent tự làm, Cần người — một lần): mọi dòng A/H khác OK, mỗi dòng một việc."""
    todo = [r for r in rep.rows if r.level != OK]
    return [f"{r.id}: {r.fix}" for r in todo if r.who == "A"], [f"{r.id}: {r.fix}" for r in todo if r.who == "H"]


def next_step(rep: Report, xt: str) -> str:
    if any(r.apply for r in rep.rows):
        return f"{xt} up --apply" + (f" --plan {rep.plan}" if rep.plan and not rep.live else "")
    if rep.live:
        return f"{xt} loop status"
    return "lập PLAN (mẫu templates/PLAN.md) rồi `up --apply --plan <PLAN>`"


def _line(r: Row) -> str:
    who = f" [{r.who}]" if r.who and r.level != OK else ""
    return f"  {r.level:<4} {r.id} {r.title}: {r.detail}{who}"


def _clip(text: str) -> str:
    return text if len(text) <= LINE_MAX else text[: LINE_MAX - 1] + "…"


def _header(rep: Report) -> str:
    counts = [f"{sum(r.level == lv for r in rep.rows)} {lv}" for lv in (FAIL, WARN, UNK)]
    return "up — phiên tự chủ (SPEC-up): " + " · ".join(counts)


def render(rep: Report, xt: str) -> str:
    agent, human = blocks(rep)
    out = [_header(rep), *map(_line, rep.rows)]
    for title, items in (
        ("Agent tự làm", agent),
        ("Cần người — một lần, đầu phiên", human),
        (f"Việc người cuối kế hoạch ({rep.plan})", [f"{i}: {why}" for i, why in rep.plan_human]),
    ):
        out += [f"{title}:", *(f"  - {x}" for x in items)] if items else []
    return "\n".join([*out, f"Bước kế: {next_step(rep, xt)}"])


def render_brief(rep: Report, xt: str) -> str:
    """≤ BRIEF_MAX ký tự: giữ mọi dòng WARN/FAIL/UNK và Bước kế; thêm việc người, việc agent, dòng INFO khi còn chỗ."""
    agent, human = blocks(rep)
    keep = [_header(rep), *(_clip(_line(r)) for r in rep.rows if r.level not in (OK, INFO) and r.detail != OFFLINE)]
    if skipped := [r.id for r in rep.rows if r.detail == OFFLINE]:
        keep.append(f"  UNK  {skipped[0]}…{skipped[-1]}: bỏ qua (--offline) — `up` không cờ kiểm GitHub và mạng")
    tail = _clip(f"Bước kế: {next_step(rep, xt)}")
    extra = [f"Cần người: {x}" for x in human] + [f"Agent: {x}" for x in agent]
    extra += [f"Người cuối: {i} — {why}" for i, why in rep.plan_human]
    extra += [_line(r) for r in rep.rows if r.level == INFO]
    for line in map(_clip, extra):
        if len("\n".join([*keep, line, tail])) <= BRIEF_MAX:
            keep.append(line)
    return "\n".join([*keep, tail])


def as_json(rep: Report, xt: str) -> str:
    agent, human = blocks(rep)
    out = {
        "checks": [asdict(r) for r in rep.rows],
        "agent": agent,
        "human": human,
        "plan": rep.plan,
        "plan_human": [{"id": i, "reason": why} for i, why in rep.plan_human],
        "next": next_step(rep, xt),
    }
    return json.dumps(out, ensure_ascii=False)


def _step(name: str, code: int) -> None:
    print(f"{'✓' if code == 0 else '✗'} {name}" + (f" (exit {code})" if code else ""), file=sys.stderr)


def patch_merge(core: ModuleType, base: Path, rep: Report, probe: Probe) -> int:
    """Ghi giá trị cũ ra `.autopilot/up/` TRƯỚC (đường lùi), rồi PATCH đúng các khoá lệch hồ sơ."""
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    before = {k: rep.repo.get(k) for k in rep.drift}
    record = {"repo": rep.repo.get("full_name"), "before": before, "after": rep.drift}
    core.write_atomic(base / ".autopilot" / "up" / f"github-before-{stamp}.json", json.dumps(record, indent=2) + "\n")
    fields = [
        x
        for k, v in rep.drift.items()
        for x in (("-F", f"{k}={json.dumps(v)}") if isinstance(v, bool) else ("-f", f"{k}={v}"))
    ]
    return probe.run(["gh", "api", "--silent", "-X", "PATCH", "repos/{owner}/{repo}", *fields])


def apply(core: ModuleType, base: Path, args: argparse.Namespace, rep: Report, probe: Probe) -> None:
    py = [sys.executable, str(Path(str(core.__file__)).resolve())]
    _step("doctor --fix --offline", probe.run([*py, "doctor", "--fix", "--offline"]))
    if rep.drift:
        _step("cài đặt merge theo hồ sơ (giá trị cũ ở .autopilot/up/)", patch_merge(core, base, rep, probe))
    if any(r.id == "UP-08" and r.level == FAIL for r in rep.rows):
        _step("tmp-clean", probe.run([*py, "tmp-clean"]))
    if args.plan and not rep.live:
        _step(
            f"loop init --plan {args.plan}", probe.run([*py, "loop", "init", "--plan", args.plan, "--single-session"])
        )


def read_payload(src: str) -> dict[str, Any]:
    data = json.loads(sys.stdin.read() if src == "-" else Path(src).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("payload không phải object JSON")
    return data


def command(core: ModuleType, args: argparse.Namespace, probe: Probe | None = None) -> int:
    base = core.project_dir()
    mode = args.mode or ""
    try:
        payload = read_payload(args.payload) if args.payload else {}
    except (OSError, ValueError) as exc:
        print(f"✗ --payload: {exc}", file=sys.stderr)
        return 2
    mode = mode or str(payload.get("permission_mode") or "")
    if args.plan and not (base / args.plan).is_file():
        print(f"✗ --plan: không thấy {args.plan} (đường tính từ gốc dự án)", file=sys.stderr)
        return 2
    probe = probe or default_probe(core, base)
    rep = collect(core, base, args, mode, probe)
    if args.apply:
        apply(core, base, args, rep, probe)
        rep = collect(core, base, args, mode, probe)
    xt = core.xt_cmd(base)
    print(as_json(rep, xt) if args.json else render_brief(rep, xt) if args.brief else render(rep, xt))
    return 1 if any(r.level == FAIL for r in rep.rows) else 0


def add_parsers(sub: Any, core: ModuleType) -> None:
    p = sub.add_parser("up", help="kiểm phiên tự chủ một lần: tự sửa phần đảo ngược được, gom việc người (SPEC-up)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--offline", action="store_true", help="bỏ kiểm cần mạng (UP-03…UP-06 thành UNK)")
    p.add_argument("--brief", action="store_true", help=f"chỉ dòng khác OK và các khối, ≤ {BRIEF_MAX} ký tự")
    p.add_argument("--mode", help="chế độ quyền của phiên (auto, plan, default, …) cho UP-01")
    p.add_argument("--payload", metavar="FILE|-", help="payload JSON của hook (lấy permission_mode)")
    p.add_argument("--apply", action="store_true", help="làm các dòng A: doctor --fix, cài đặt merge, tmp-clean")
    p.add_argument(
        "--plan", metavar="PLAN", help="PLAN gợi ý; với --apply và chưa có vòng → loop init --single-session"
    )
    p.set_defaults(fn=lambda a: command(core, a))
