"""Đọc lời gọi tool MCP chạy lệnh hoặc ghi tệp cục bộ thành payload mà hook Bash và hook Edit đã biết xét (ADR-0184).

Không có luật chặn nào ở đây: `pre-mcp-local-guard.sh` đưa từng payload qua `pre-bash-guard.sh`/`pre-edit-guard.sh`, nên tool
MCP chịu đúng luật (và cổng commit) của Bash và Edit. Nhận tool theo hình dạng tham số, thêm tên khi hình dạng chưa đủ rõ.
Giới hạn: server tự đặt tên khoá nên tool có tên và tham số lạ vẫn lọt. Khoá so sau khi bỏ `_`, `-` và chữ hoa. Thêm khoá thì
thêm vào biểu thức lọc của `pre-mcp-local-guard.sh` (test so hai bên). Chỉ stdlib, chạy bằng `py_run` của `_lib.sh`.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from collections.abc import Iterator
from typing import Any

Pairs = list[tuple[str, Any]]  # (khoá đã chuẩn hoá, giá trị) của một object trong tham số
Item = tuple[str, dict[str, Any]]  # ("bash" | "edit", payload cho hook đó)

COMMAND_KEYS = frozenset({"command", "cmd", "commands", "commandline", "shellcommand"})
SCRIPT_KEYS = frozenset({"script"})  # chỉ khi tên tool nói tới shell: `script` của tool trình duyệt là JavaScript
CWD_KEYS = frozenset({"cwd", "workdir", "workingdir", "workingdirectory"})
PATH_KEYS = frozenset(
    {
        "path",
        "filepath",
        "file",
        "notebookpath",
        "targetfile",
        "relativepath",
        "absolutepath",
        "outputpath",
        "pathinproject",
        "uri",
    }
)
NAME_KEYS = frozenset({"filename"})
FOLDER_KEYS = frozenset({"directory", "dir", "folder", "path"})
WHOLE_KEYS = frozenset({"content", "contents", "filetext", "text", "data"})  # cả nội dung tệp, như `Write`
PART_KEYS = frozenset(
    {"newstring", "newstr", "newtext", "newsource", "inserttext", "replace", "replacement", "patch", "diff", "codeedit"}
)
OLD_KEYS = frozenset({"oldstring", "oldstr", "oldtext", "search"})
LIST_KEYS = frozenset({"edits", "changes", "operations"})
SOURCE_KEYS = frozenset({"source", "src", "from", "sourcepath", "oldpath", "frompath"})
DEST_KEYS = frozenset({"destination", "dest", "dst", "to", "destinationpath", "newpath", "topath", "target"})
MOVE_WORDS = frozenset({"move", "rename", "copy"})
DELETE_WORDS = frozenset({"delete", "remove", "unlink", "rmdir", "trash"})
FOLDER_WORDS = frozenset({"directory", "dir", "folder", "rmdir"})
SHELL_WORDS = frozenset(
    {"bash", "sh", "zsh", "shell", "terminal", "console", "powershell", "pwsh", "cmd", "command", "process", "ssh"}
)
PWSH_WORDS = frozenset({"powershell", "pwsh"})
READ_WORDS = frozenset({"explain", "describe", "search", "find", "grep", "lookup"})  # tool mở đầu bằng từ này chỉ đọc
ACT_WORDS = frozenset({"replace", "write", "edit", "run", "exec", "execute"})  # … trừ khi tên còn có động từ ghi/chạy
REMOTE_TOOLS = frozenset({"create_or_update_file", "push_files", "delete_file"})  # `pre-mcp-guard.sh` xét
CARRY = ("session_id", "cwd", "permission_mode")
MAX_ITEMS = 40  # mỗi payload nạp guard một lần


def words(name: str) -> list[str]:
    """Các từ (chữ thường) của tên tool: tách ở ký tự không phải chữ và ở camelCase."""
    return re.findall(r"[a-z]+", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name).lower())


def nodes(value: object) -> Iterator[Pairs]:
    """Mọi object trong tham số, ngoài trước trong sau, theo thứ tự xuất hiện."""
    stack = [value]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            yield [(re.sub(r"[_-]", "", str(k)).lower(), v) for k, v in cur.items()]
            stack.extend(reversed(list(cur.values())))
        elif isinstance(cur, list):
            stack.extend(reversed(cur))


def values(pairs: Pairs, keys: frozenset[str]) -> list[Any]:
    return [v for k, v in pairs if k in keys and v is not None]


def strings(pairs: Pairs, keys: frozenset[str]) -> list[str]:
    return [v for v in values(pairs, keys) if isinstance(v, str) and v.strip()]


def _argv(value: object) -> list[str]:
    """Danh sách đối số (chuỗi, số); có phần tử khác → rỗng."""
    if not isinstance(value, list) or not all(isinstance(v, (str, int, float)) for v in value):
        return []
    return [str(v) for v in value]


def _args(pairs: Pairs) -> str:
    """Đối số tách riêng khỏi lệnh (`args`, `arguments`): danh sách hoặc chuỗi."""
    for value in values(pairs, frozenset({"args", "arguments"})):
        text = value.strip() if isinstance(value, str) else shlex.join(_argv(value))
        if text:
            return f" {text}"
    return ""


def commands(pairs: Pairs, keys: frozenset[str]) -> Iterator[str]:
    """Chữ của lệnh trong một object: chuỗi, danh sách đối số, hoặc `commands` là danh sách câu lệnh chạy lần lượt."""
    for key, value in pairs:
        if key not in keys:
            continue
        argv = _argv(value)
        if key == "commands" and argv:
            yield "\n".join(argv)
            continue
        text = value if isinstance(value, str) else shlex.join(argv)
        if text.strip():
            yield text + _args(pairs)


def local(path: str) -> str:
    """Đường cục bộ của `path`/`uri`; URL tới máy khác → rỗng."""
    path = path.removeprefix("file://")
    return "" if "://" in path else path


def paths(pairs: Pairs) -> list[str]:
    """Các đường có thể là đích ghi: từng khoá đường dẫn, thêm thư mục ghép tên tệp khi tool tách hai phần."""
    names = strings(pairs, NAME_KEYS)
    found = strings(pairs, PATH_KEYS) + names
    found += [os.path.join(d, n) for d in strings(pairs, FOLDER_KEYS) for n in names]
    return [p for p in map(local, found) if p]


def _text(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _edit_list(value: object) -> list[dict[str, str]]:
    """`edits: [{oldText, newText}]` của server → `edits` của MultiEdit."""
    entries = [next(nodes(e)) for e in value if isinstance(e, dict)] if isinstance(value, list) else []
    return [
        {"old_string": "".join(strings(e, OLD_KEYS)), "new_string": "".join(strings(e, PART_KEYS | WHOLE_KEYS))}
        for e in entries
    ]


def new_text(pairs: Pairs) -> dict[str, Any]:
    """Nội dung mới theo khoá của Edit/Write/MultiEdit; object không ghi gì → rỗng."""
    out: dict[str, Any] = {}
    lists = values(pairs, LIST_KEYS)
    edits = [e for v in lists for e in _edit_list(v)]
    if edits:
        out["edits"] = edits
    part = values(pairs, PART_KEYS) + [v for v in lists if isinstance(v, str)]
    whole = values(pairs, WHOLE_KEYS)
    if any(k == "mode" and v == "append" for k, v in pairs):  # nối thêm: không phải cả nội dung tệp
        part, whole = part + whole, []
    if part:
        out["new_string"] = "\n".join(map(_text, part))
        old = strings(pairs, OLD_KEYS)
        out.update({"old_string": "\n".join(old)} if old else {})
    if whole:
        out["content"] = "\n".join(map(_text, whole))
    return out


def file_commands(pairs: Pairs, verbs: list[str]) -> Iterator[str]:
    """Lệnh bash cùng nghĩa của tool chuyển, chép, xoá tệp."""
    named = set(verbs)
    if named & MOVE_WORDS:
        src, dst = strings(pairs, SOURCE_KEYS), strings(pairs, DEST_KEYS)
        if src and dst:
            yield shlex.join([*(["cp", "-r"] if "copy" in named else ["mv"]), *map(os.path.expanduser, src + dst)])
    if named & DELETE_WORDS:
        many = [p for v in values(pairs, frozenset({"paths", "files"})) if isinstance(v, list) for p in v]
        gone = paths(pairs) + [p for p in many if isinstance(p, str) and p]
        tree = bool(named & FOLDER_WORDS) or any(k == "recursive" and v is True for k, v in pairs)
        if gone:
            yield shlex.join(["rm", *(["-r"] if tree else []), *map(os.path.expanduser, gone)])


def is_powershell(name: list[str], pairs: Pairs) -> bool:
    return bool(set(name).union(*map(words, strings(pairs, frozenset({"shell"})))) & PWSH_WORDS)


def bash_payload(carry: dict[str, Any], pairs: Pairs, text: str, powershell: bool) -> dict[str, Any]:
    payload = {**carry, "tool_name": "PowerShell" if powershell else "Bash", "tool_input": {"command": text}}
    for where in strings(pairs, CWD_KEYS)[:1]:
        payload["cwd"] = os.path.join(str(carry.get("cwd") or ""), os.path.expanduser(where))
    return payload


def translate(payload: dict[str, Any]) -> list[Item]:
    """Các payload Bash/Edit tương đương của một lời gọi MCP, bỏ bản trùng; không chạy lệnh hay ghi tệp → rỗng."""
    tool = payload.get("tool_name")
    if not isinstance(tool, str) or not tool.startswith("mcp__"):
        return []
    own = tool.rpartition("__")[2]
    verbs, name = words(own), words(tool[len("mcp__") :])
    if verbs[:1] and verbs[0] in READ_WORDS and not ACT_WORDS & set(verbs):
        return []
    carry = {k: payload[k] for k in CARRY if k in payload}
    keys = COMMAND_KEYS | (SCRIPT_KEYS if SHELL_WORDS & set(name) else frozenset())
    out: list[Item] = []
    for pairs in nodes(payload.get("tool_input")):
        shell = is_powershell(name, pairs)
        out += [("bash", bash_payload(carry, pairs, text, shell)) for text in commands(pairs, keys)]
        if own in REMOTE_TOOLS:
            continue
        out += [("bash", bash_payload(carry, pairs, text, False)) for text in file_commands(pairs, verbs)]
        body = new_text(pairs)
        found = paths(pairs) if body else []
        out += [("edit", {**carry, "tool_name": "Edit", "tool_input": {"file_path": p, **body}}) for p in found]
    return [item for i, item in enumerate(out) if item not in out[:i]]


def main() -> int:
    """stdin = payload của hook; stdout = các trường kết thúc bằng NUL: `<loại>`, `<payload JSON>`…, cuối là `end`, `<số>`.
    stdin không phải lời gọi tool đọc được → chỉ `end` (LOOP-HARNESS-018); lỗi khác ném ra, hook thiếu `end` thì chặn."""
    try:
        payload = json.loads(sys.stdin.buffer.read())
    except ValueError:
        payload = None
    items = translate(payload) if isinstance(payload, dict) else []
    if len(items) > MAX_ITEMS:
        items = [("many", {})]
    fields = [part for kind, item in items for part in (kind, json.dumps(item))]
    sys.stdout.write("".join(f"{part}\0" for part in [*fields, "end", str(len(items))]))
    return 0
