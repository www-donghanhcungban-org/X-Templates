"""Họ lệnh và băm cho nhật ký quyết định của guard (`.autopilot/guard-log.jsonl`, T-5825).

Họ lệnh luôn ghép từ chữ khai sẵn trong tệp này: chương trình, lệnh con hay động từ ngoài danh sách thành `khác`. Vì vậy
đối số, đường dẫn, giá trị biến và bí mật trần không vào nhật ký được, kể cả khi bộ tách lệnh đọc sai. Băm cùng dạng với
`xt_denials.digest` nên nối được với sổ từ chối của Auto và nhận ra lời gọi thử lại y nguyên.

`guard.py` biên dịch tệp này từ nguồn mỗi lần dùng và chỉ khi dự án có `.autopilot/`. Thiếu hoặc lỗi thì nhật ký ghi dòng
không có hai trường này; quyết định của guard không đổi. Chỉ stdlib.
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex
from typing import Any

MAX_CHARS = 4000  # họ lệnh nằm ở đầu lệnh; bộ tách từ của shlex đọc từng ký tự
OTHER = "khác"
EDIT = "sửa tệp"
SETUP = frozenset({"cd", "export", "set"})  # câu chuẩn bị trước lệnh chính: đọc câu kế
PUNCTUATION = ";&|()<>\n"
COMMENT_RE = re.compile(r"^[ \t]*#.*$", re.M)
ASSIGN_RE = re.compile(r"[A-Za-z_]\w*\+?=", re.ASCII)
VALUE_FLAGS = frozenset({"-C", "-c", "-R", "--repo", "--git-dir", "--work-tree"})  # cờ nuốt từ kế trước lệnh con
_PACKAGE = (
    "add audit build ci create dlx exec init install lint outdated publish remove run start test typecheck update"
)
_PYTHON = """autonomy-bench.py build check-links.py coverage guard.py http.server install.py json.tool mypy pip pytest ruff
    unittest venv xt.py xt_pr_queue.py xt_toil.py"""
_SUBCOMMANDS = {  # chương trình có lệnh con → lệnh con được ghi
    "git": """add am apply archive bisect blame branch checkout cherry-pick clean clone commit config describe diff fetch
        filter-branch format-patch gc grep init log ls-files ls-remote ls-tree merge merge-base mv notes pull push rebase
        reflog remote reset restore rev-list rev-parse revert rm show stash status submodule switch symbolic-ref tag
        update-index update-ref worktree""",
    "gh": "alias api auth cache extension gist issue label pr project release repo ruleset run search secret variable workflow",
    "npm": _PACKAGE,
    "pnpm": _PACKAGE,
    "yarn": _PACKAGE,
    "bun": _PACKAGE,
    "python": _PYTHON,
    "python3": _PYTHON,
    "uv": "add build lock pip publish remove run sync tool venv",
    "pip": "download freeze install list show uninstall",
    "cargo": "add bench build check clippy fmt install publish run test update",
    "go": "build env fmt generate get install list mod run test tool vet",
    "docker": "build buildx compose cp exec image images kill login logs network ps pull push rm rmi run stop system volume",
    "podman": "build compose cp exec images kill login logs ps pull push rm rmi run stop system volume",
    "kubectl": "apply config create delete describe drain exec get logs patch port-forward rollout scale",
    "helm": "install list repo rollback template uninstall upgrade",
    "terraform": "apply destroy fmt import init output plan state validate workspace",
    "aws": "cloudformation ec2 ecs eks iam lambda logs rds s3 s3api sts",
    "gcloud": "app auth builds compute config container projects run sql storage",
    "az": "account acr aks group keyvault login storage vm webapp",
    "systemctl": "daemon-reload disable enable restart start status stop",
}
SUBCOMMANDS = {name: frozenset(words.split()) for name, words in _SUBCOMMANDS.items()}
PROGRAMS = frozenset(  # chương trình (cả cmdlet PowerShell, chữ thường) và từ khoá shell chỉ ghi tên
    """[ [[ apt apt-get awk base64 basename bash brew bunx cat chmod chown cmp command corepack cp curl cut date dd deno df
    diff dig dirname dnf dropdb du echo env eval exec false fd file find for gawk gitleaks grep gunzip gzip head hostname id
    if ip jq kill killall less ln ls lsof make mkdir mkfs mktemp mongosh mount mv mypy mysql nano nc node nohup npx openssl
    perl php pgrep pkill printenv printf ps psql pwd pwsh pytest read readlink realpath redis-cli rg rm rmdir rsync ruby ruff
    scp sed seq sh sha256sum shellcheck shred sleep sort source sqlite3 ssh sshpass stat sudo su tail tar tee test time
    timeout top touch tr tree true truncate tsc type ulimit umask uname uniq unlink unzip vim wait wc wget which while whoami
    xargs yq zip zsh
    clear-content copy-item export-csv foreach-object format-list format-table get-childitem get-command get-content
    get-item get-location get-process get-service invoke-expression invoke-restmethod invoke-webrequest join-path measure-object
    move-item new-item out-file remove-item rename-item resolve-path select-object select-string set-content set-item
    set-location sort-object start-process stop-process test-path where-object write-host write-output""".split()
)
MCP_VERBS = frozenset(
    """add close comment copy create delete disable edit enable execute fetch find fork get insert list merge move patch push
    query read remove rename replace request resolve run search send set submit trash trigger unlink update write""".split()
)


def program(word: str, fold: bool) -> str:
    """Tên chương trình không kèm thư mục và đuôi `.exe`; `fold`: PowerShell không phân biệt hoa thường."""
    return (word.lower() if fold else word).rsplit("/", 1)[-1].removesuffix(".exe")


def subcommand(words: list[str]) -> str:
    """Từ đầu tiên không phải cờ sau tên chương trình (`git -C dir push`, `python3 -m unittest`); không có → rỗng."""
    skip = False
    for word in words:
        if skip or word.startswith("-"):
            skip = not skip and word in VALUE_FLAGS
            continue
        return word.rsplit("/", 1)[-1]
    return ""


def sentences(text: str) -> list[list[str]]:
    """Các câu lệnh đầu của `text`, mỗi câu là các từ, bỏ dòng chú thích và phép gán đứng trước. Nháy không đóng thì dừng ở
    chỗ đọc được."""
    lexer = shlex.shlex(COMMENT_RE.sub("", text[:MAX_CHARS]), posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    out: list[list[str]] = [[]]
    try:
        for word in lexer:
            if set(word) <= set(PUNCTUATION):
                out.append([])
            elif out[-1] or not ASSIGN_RE.match(word):
                out[-1].append(word)
    except ValueError:
        pass
    return [words for words in out if words]


def shell_family(text: str, powershell: bool = False) -> str:
    """Họ của lệnh chính: chương trình và lệnh con trong danh sách. Câu chuẩn bị (`cd …`) bị bỏ qua khi còn câu sau."""
    found = sentences(text.replace("\\", "/") if powershell else text)
    if not found:
        return OTHER
    words = next((s for s in found if program(s[0], powershell) not in SETUP), found[0])
    name = program(words[0], powershell)
    known = SUBCOMMANDS.get(name)
    if known is None:
        return name if name in PROGRAMS | SETUP else OTHER
    sub = subcommand(words[1:])
    if not sub:
        return name
    return f"{name} {sub if sub in known else OTHER}"


def mcp_family(tool: str) -> str:
    """`mcp <động từ>`: động từ trong danh sách đứng đầu tiên ở tên tool, bỏ tên máy chủ."""
    words = re.split(r"[^a-z]+", re.sub(r"(?<=[a-z])(?=[A-Z])", "_", tool.rsplit("__", 1)[-1]).lower())
    return f"mcp {next((w for w in words if w in MCP_VERBS), OTHER)}"


def family(mode: str, tool: str, tool_input: object) -> str:
    """Họ của một lời gọi theo chế độ guard (`bash`, `edit`, `mcp`)."""
    if mode == "edit":
        return EDIT
    if mode == "mcp":
        return mcp_family(tool)
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    return shell_family(command, tool.lower() == "powershell") if isinstance(command, str) else OTHER


def digest(tool: str, tool_input: object) -> str:
    """Như `xt_denials.digest` (test so hai bên): 16 ký tự hex của SHA-256 trên tên tool và đầu vào."""
    try:
        raw = json.dumps([tool, tool_input], sort_keys=True, ensure_ascii=False, default=str)
    except (ValueError, RecursionError):
        raw = repr(tool)
    return hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:16]


def line(row: dict[str, Any], payload: object) -> str:
    """Dòng JSON của nhật ký: `row` mà guard dựng, thêm `family` và `digest` của lời gọi trong `payload`."""
    call = payload if isinstance(payload, dict) else {}
    name, given = call.get("tool_name"), call.get("tool_input")
    tool = name[:120] if isinstance(name, str) and name else "?"
    return json.dumps({**row, "family": family(str(row["mode"]), tool, given), "digest": digest(tool, given)})
