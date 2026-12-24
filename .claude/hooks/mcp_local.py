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
import urllib.parse
from collections.abc import Iterator
from typing import Any

Pairs = list[tuple[str, Any]]  # (khoá đã chuẩn hoá, giá trị) của một object trong tham số
Item = tuple[str, dict[str, Any]]  # ("bash" | "edit", payload cho hook đó)


def _set(text: str) -> frozenset[str]:
    return frozenset(text.split())


COMMAND_KEYS = _set("command cmd commands commandline shellcommand")
SCRIPT_KEYS = _set("script")  # chỉ khi tên tool nói tới shell: `script` của tool trình duyệt là JavaScript
CWD_KEYS = _set("cwd workdir workingdir workingdirectory")
FOLDER_KEYS = _set("directory dir folder path")
PATH_KEYS = _set("path filepath file notebookpath targetfile relativepath absolutepath outputpath pathinproject uri")
MANY_KEYS = _set("paths files filepaths")
NAME_KEYS = _set("filename")
WHOLE_KEYS = _set("content contents filetext text data")  # nội dung tệp, như `Write`
PATCH_KEYS = _set("patch diff")  # thân bản vá tự nêu tệp nó sửa, xoá, đổi tên
PART_KEYS = PATCH_KEYS | _set("newstring newstr newtext newsource inserttext repl replace replacement codeedit")
# Dòng nêu tệp của bản vá: dạng `*** Begin Patch`, unified diff, và phần đầu của git (đổi tên, xoá tệp rỗng, tệp nhị phân).
PATCH_LINE_RE = re.compile(
    r"\s*(\*\*\* (?:Add|Update|Delete) File:|\*\*\* Move to:|--- |\+\+\+ |diff --git |deleted file mode|(?:rename|copy) (?:from|to) )(.*)",
    re.S,
)
OLD_KEYS = _set("oldstring oldstr oldtext search needle")
LIST_KEYS = _set("edits edit changes operations")
SOURCE_KEYS = _set("source src from sourcepath oldpath frompath")
DEST_KEYS = _set("destination dest dst to destinationpath newpath topath target targetpath")
NEW_NAME_KEYS = _set("newname")
ACTION_KEYS = _set("mode action operation op type command")  # tool ghép nhiều thao tác nói thao tác ở đây
# Có khoá này (khác null, false) là chỉ ghi một phần tệp: `content` không phải nội dung cuối cùng.
SPOT_KEYS = _set("line startline endline linenumber insertline insertat append offset position")
SPOT_WORDS = _set("append insert replace line lines patch prepend")
WHOLE_WORDS = _set("write create save overwrite new put")
# Chỉ có các từ và khoá này thì `content` chắc là cả tệp; thấy từ hay khoá lạ (`write_to_end`, `flag`) thì xét cả hai cách.
PLAIN_WORDS = WHOLE_WORDS | _set(
    "file files text content contents document notebook to a the or and update fs filesystem"
)
PLAIN_KEYS = (PATH_KEYS | MANY_KEYS | NAME_KEYS | FOLDER_KEYS | WHOLE_KEYS | ACTION_KEYS | CWD_KEYS) | _set(
    "encoding overwrite overwriteexisting createdirs createdirectories createparents createifmissing lineending"
    " description explanation language projectpath"
)
MOVE_WORDS = _set("move rename copy")
DELETE_WORDS = _set("delete remove unlink rmdir trash")
FOLDER_WORDS = _set("directory dir folder rmdir")
SHELL_WORDS = _set("bash sh zsh shell terminal console powershell pwsh cmd command process ssh")
READ_WORDS = _set("explain describe search find grep lookup")  # tool mở đầu bằng từ này chỉ đọc
# … trừ khi tên còn có động từ ghi, chạy, chuyển hay xoá
ACT_WORDS = _set("replace write edit run exec execute") | MOVE_WORDS | DELETE_WORDS
REMOTE_TOOLS = _set("create_or_update_file push_files delete_file")  # ở máy chủ git: `pre-mcp-guard.sh` xét
REMOTE_SCHEMES = _set("http https ftp ftps ws wss s3 gs git ssh data mailto")
POSIX_SHELL_RE = re.compile(r"(?:ba|z|da|k|fi)?sh")
# Dấu hiệu lệnh PowerShell/cmd khi tool không khai shell. Đứng đầu câu: Động-từ-Danh-từ, alias, `&`; ở bất cứ đâu: `$env:`,
# `$x =`, `[Kiểu]::`, `| %`, đường dẫn viết bằng `\`. Lệnh bash thường ngày không có các dấu này.
# Khoảng trắng đầu câu không gồm xuống dòng (đã là một mốc đầu câu): lệnh nhiều dòng trống không tốn theo bình phương.
# Động từ-danh từ: danh từ viết hoa, hoặc cmdlet hay gặp viết thường; `start-dev`, `clear-cache` là tên script thường.
PWSH_HINT_RE = re.compile(
    r"""(?:^|[;|({\n=]|&&)[^\S\n]*(?:&(?!&)|(?:add|clear|compress|convert\w*|copy|disable|enable|expand|export|foreach|format|get|import
    |initialize|invoke|measure|move|new|out|pop|push|register|remove|rename|resolve|restart|select|set|sort|start|stop|tee
    |test|unblock|unregister|where|write)-(?-i:[A-Z])\w*(?![\w-])
    |(?:(?:add|clear|copy|get|move|new|remove|rename|set)-(?:item(?:property)?|content|childitem|location|variable|alias|acl)
    |invoke-(?:expression|webrequest|restmethod|command|item)|(?:start|stop)-(?:process|service|job)|out-file|tee-object
    |(?:foreach|where|select)-object|select-string|(?:expand|compress)-archive|write-(?:host|output))(?![\w-])
    |(?:iex|iwr|irm|icm|del|erase|rd|ri|sc|ni|gc|gci|clc|ren|rni|mi|cpi|sal|saps|copy|move)(?:\.exe)?(?=\s|$))
    |\$env:|(?:^|[;\n{(])[^\S\n]*\$\w+\s*=|\[[\w.]+\]::|\|\s*[%?]\s
    |(?:^|[\s"'=,])(?:[a-z]:|~|\.{1,2}|[\w.-]+)\\{1,2}[\w.]
    |\s-(?:rec[urse]{0,4}|fo[rce]{0,3})(?![\w-])|(?<![\w-])(?:rd|rmdir|del|erase)\s+/[a-z](?![\w/])""",
    re.I | re.X,
)
CMD_DELETE_RE = re.compile(r"(?<![\w-])(rd|rmdir|del|erase)((?:\s+/[a-z](?![\w/]))+)", re.I)  # cờ kiểu cmd: `/s /q`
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


def local(path: str) -> list[str]:
    """Các đường cục bộ mà `path`/`uri` có thể chỉ tới; URL tới máy khác → rỗng. `file:` giải mã `%2E` và bỏ `/` trước ổ
    đĩa. Lược đồ lạ đứng trước đường dẫn: server có thể bỏ lược đồ hoặc coi cả chuỗi là đường dẫn, nên xét cả hai."""
    scheme, sep, rest = path.partition("://")
    if path[:5].lower() == "file:":  # bỏ cả phần máy chủ `localhost`
        rest = urllib.parse.unquote(path[5:]).removeprefix("//").removeprefix("localhost")
        return [re.sub(r"^/(?=[a-z]:)", "", rest, flags=re.I)]
    if not sep or not re.fullmatch(r"[a-z][a-z0-9+.-]*", scheme, re.I):
        return [path]
    if scheme.lower() in REMOTE_SCHEMES:
        return [path] if ".." in path.split("/") else []
    return [urllib.parse.unquote(rest), path]


def paths(pairs: Pairs) -> list[str]:
    """Các đường có thể là đích ghi: từng khoá đường dẫn, thêm thư mục ghép tên tệp khi tool tách hai phần."""
    names = strings(pairs, NAME_KEYS)
    found = strings(pairs, PATH_KEYS) + names
    found += [os.path.join(d, n) for d in strings(pairs, FOLDER_KEYS) for n in names]
    return [p for f in found for p in local(f) if p]


def _patch_file(mark: str, rest: str) -> str:
    """Đường dẫn trên một dòng nêu tệp: bỏ ngày giờ sau tab, nháy, và tiền tố `a/`, `b/` của diff."""
    if mark == "diff --git ":  # `a/x b/x`: hai nửa cùng tên; đổi tên thì đã có dòng `rename`, `copy`
        rest = rest.strip()[: len(rest.strip()) // 2]
    path = rest.split("\t")[0].strip().strip('"')
    return path if mark.startswith("***") else re.sub(r"^[ab]/", "", path)


def patch_files(text: str) -> tuple[list[str], list[str]]:
    """(tệp được ghi, tệp bị xoá hay chuyển đi) nêu trong thân bản vá."""
    wrote: list[str] = []
    gone: list[str] = []
    last = ""  # tệp của dòng ngay trước
    for hit in filter(None, map(PATCH_LINE_RE.match, text.split("\n"))):
        mark, path = hit[1], _patch_file(hit[1], hit[2])
        if mark == "deleted file mode" or path == "/dev/null" and mark == "+++ ":
            gone.append(last)
            continue
        if mark == "*** Move to:":
            gone.append(last)
        elif mark in ("*** Delete File:", "rename from "):
            gone.append(path)
        if mark not in ("*** Delete File:", "rename from ", "copy from ", "--- "):
            wrote.append(path)
        last = path
    return [p for p in dict.fromkeys(wrote) if p], [p for p in dict.fromkeys(gone) if p]


def patched(pairs: Pairs) -> tuple[list[str], list[str]]:
    """`patch_files` của mọi bản vá trong một object, thêm đường ghép với thư mục mà lời gọi nêu."""
    bodies = [patch_files(text) for text in strings(pairs, PATCH_KEYS)]
    bases = ["", *strings(pairs, CWD_KEYS | FOLDER_KEYS)]
    wrote, gone = ([os.path.join(b, p) for b in bases for body in bodies for p in body[i]] for i in (0, 1))
    return wrote, gone


def _text(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _edit_list(value: object) -> list[dict[str, str]]:
    """`edits: [{oldText, newText}]` (hay một object) của server → `edits` của MultiEdit."""
    entries = [next(nodes(e)) for e in (value if isinstance(value, list) else [value]) if isinstance(e, dict)]
    return [
        {"old_string": "".join(strings(e, OLD_KEYS)), "new_string": "".join(strings(e, PART_KEYS | WHOLE_KEYS))}
        for e in entries
    ]


def _coverage(pairs: Pairs, verbs: set[str], plain: bool) -> str:
    """`content` là gì: `part` (chèn, nối, thay một đoạn), `whole` (ghi đè cả tệp), `both` khi không chắc. `plain`: lời gọi
    bao ngoài chỉ có khoá của `PLAIN_KEYS`."""
    said = {k for k, v in pairs if v is not None and v is not False}
    if verbs & SPOT_WORDS or said & SPOT_KEYS:
        return "part"
    return "whole" if plain and verbs & WHOLE_WORDS and verbs <= PLAIN_WORDS and said <= PLAIN_KEYS else "both"


def new_text(pairs: Pairs, verbs: set[str], plain: bool) -> list[dict[str, Any]]:
    """Nội dung mới theo khoá của Edit/Write/MultiEdit, mỗi cách hiểu một bản; object không ghi gì → rỗng."""
    out: dict[str, Any] = {}
    lists = values(pairs, LIST_KEYS)
    edits = [e for v in lists for e in _edit_list(v)]
    if edits:
        out["edits"] = edits
    part = values(pairs, PART_KEYS) + [v for v in lists if isinstance(v, str)]
    whole = values(pairs, WHOLE_KEYS)
    old = strings(pairs, OLD_KEYS)
    kind = _coverage(pairs, verbs, plain) if whole else "part"
    if part or whole and kind != "whole":
        out["new_string"] = "\n".join(map(_text, part + (whole if kind != "whole" else [])))
        out.update({"old_string": "\n".join(old)} if old else {})
    found = [out] if out else []
    if whole and kind != "part":
        found.append({"content": "\n".join(map(_text, whole))})
    return found


def _moved(pairs: Pairs) -> list[str]:
    """[nguồn…, đích] của lời gọi chuyển hay chép; thiếu một đầu → rỗng."""
    src = strings(pairs, SOURCE_KEYS) or strings(pairs, PATH_KEYS)
    dst = strings(pairs, DEST_KEYS)
    dst = dst or [os.path.join(os.path.dirname(s), n) for s in src[:1] for n in strings(pairs, NEW_NAME_KEYS)]
    return [p for f in src + dst for p in local(f)] if src and dst else []


def file_commands(pairs: Pairs, verbs: set[str]) -> Iterator[str]:
    """Lệnh bash cùng nghĩa của tool chuyển, chép, xoá tệp."""
    if verbs & MOVE_WORDS:
        moved = _moved(pairs)
        if moved:
            yield shlex.join([*(["cp", "-r"] if "copy" in verbs else ["mv"]), *map(os.path.expanduser, moved)])
    if verbs & DELETE_WORDS:
        many = [p for v in values(pairs, MANY_KEYS) if isinstance(v, list) for p in v if isinstance(p, str)]
        folders = [] if strings(pairs, NAME_KEYS) else strings(pairs, FOLDER_KEYS - PATH_KEYS)
        gone = paths(pairs) + [p for f in folders + many for p in local(f) if p]
        tree = verbs & FOLDER_WORDS or folders or any(k == "recursive" and v is True for k, v in pairs)
        if gone:
            yield shlex.join(["rm", *(["-r"] if tree else []), *map(os.path.expanduser, gone)])


def readings(name: str, pairs: Pairs, text: str) -> list[tuple[str, str]]:
    """(tool dựng sẵn, lệnh) phải xét: PowerShell khi tên tool hay `shell` nói vậy; không biết shell mà lệnh có dấu hiệu
    PowerShell/cmd thì cả hai. Cờ `/s /q` của cmd bỏ khỏi bản PowerShell, kẻo bị đọc thành đường dẫn."""
    shells = [re.split(r"[\\/]", s)[-1].lower().removesuffix(".exe") for s in strings(pairs, _set("shell"))]
    known = [re.sub(r"[^a-z]", "", s) for s in [name.lower(), *shells]]
    if any("powershell" in s or "pwsh" in s for s in known):
        return [("PowerShell", text)]
    posix = any(POSIX_SHELL_RE.fullmatch(s) for s in shells)
    if posix or not PWSH_HINT_RE.search(text):
        return [("Bash", text)]
    return [("Bash", text), ("PowerShell", CMD_DELETE_RE.sub(r"\1", text))]


def bash_payload(carry: dict[str, Any], pairs: Pairs, text: str, tool: str, folder: bool) -> dict[str, Any]:
    """`folder`: tool chạy lệnh không khai `cwd` thì `directory`, `path`… là thư mục chạy."""
    payload = {**carry, "tool_name": tool, "tool_input": {"command": text}}
    where = strings(pairs, CWD_KEYS) or (strings(pairs, FOLDER_KEYS) if folder else [])
    for path in [p for w in where for p in local(w)][:1]:
        payload["cwd"] = os.path.join(str(carry.get("cwd") or ""), os.path.expanduser(path))
    return payload


def _actions(pairs: Pairs) -> set[str]:
    """Động từ của tool ghép nhiều thao tác: `mode: "delete"`, `command: "rename"`; cả câu lệnh thì không."""
    inner = [p for v in values(pairs, ACTION_KEYS) if isinstance(v, dict) for p in next(nodes(v))]
    said = [s for s in strings(pairs + inner, ACTION_KEYS) if re.fullmatch(r"[\w+-]+", s)]
    return {{"a": "append", "w": "write"}.get(w, w) for s in said for w in words(s)}


def _on_forge(server: str, own: str, pairs: Pairs) -> bool:
    """Tool ghi tệp ở máy chủ git, không phải trên đĩa: server mang tên git, hoặc lời gọi nêu `owner` và `repo`."""
    return own in REMOTE_TOOLS and ("git" in server.lower() or {"owner", "repo"} <= {k for k, _ in pairs})


def file_items(carry: dict[str, Any], pairs: Pairs, verbs: set[str], plain: bool) -> list[Item]:
    """Payload cho phần ghi, chuyển, xoá tệp của một object trong tham số."""
    wrote, gone = patched(pairs)
    texts = [*file_commands(pairs, verbs), *([shlex.join(["rm", *gone])] if gone else [])]
    bodies = new_text(pairs, verbs, plain)
    found = [*paths(pairs), *wrote] if bodies else []
    calls: list[Item] = [("bash", bash_payload(carry, pairs, text, "Bash", False)) for text in texts]
    calls += [
        ("edit", {**carry, "tool_name": "Edit", "tool_input": {"file_path": p, **b}}) for p in found for b in bodies
    ]
    return calls


def translate(payload: dict[str, Any]) -> list[Item]:
    """Các payload Bash/Edit tương đương của một lời gọi MCP, bỏ bản trùng; không chạy lệnh hay ghi tệp → rỗng."""
    tool = payload.get("tool_name")
    if not isinstance(tool, str) or not tool.startswith("mcp__"):
        return []
    server, _, own = tool[len("mcp__") :].rpartition("__")
    verbs = words(own)
    if verbs[:1] and verbs[0] in READ_WORDS and not ACT_WORDS & set(verbs):
        return []
    carry = {k: payload[k] for k in CARRY if k in payload}
    keys = COMMAND_KEYS | (SCRIPT_KEYS if SHELL_WORDS & set(words(f"{server} {own}")) else frozenset())
    objects = list(nodes(payload.get("tool_input")))
    outer = objects[0] if objects else []
    # `options: {shell, cwd}`: khoá của lời gọi bao ngoài, kể cả trong object con; không lấy từ danh sách (câu lệnh khác)
    near = outer + [p for _, v in outer if isinstance(v, dict) for p in next(nodes(v))]
    near = [(k, v) for k, v in near if k in CWD_KEYS | {"shell"}]
    plain = {k for k, v in outer if v is not None and v is not False and not isinstance(v, list)} <= PLAIN_KEYS
    forge, top = _on_forge(server, own, outer), set(verbs) | _actions(outer)
    out: list[Item] = []
    for pairs in objects:
        for text in commands(pairs, keys):
            place = pairs + near  # khoá của chính nó trước
            read = readings(server + own, place, text)
            out += [("bash", bash_payload(carry, place, said, shell, True)) for shell, said in read]
        if not forge:
            out += file_items(carry, pairs, top | _actions(pairs), plain)
    return list({json.dumps(item): item for item in out}.values())


def main() -> int:
    """stdin = payload của hook; stdout = các trường kết thúc bằng NUL: `<loại>`, `<payload JSON>`…, cuối là `end`, `<số>`.
    stdin không phải lời gọi tool đọc được → chỉ `end` (LOOP-HARNESS-018); lỗi khác ném ra, hook thiếu `end` thì chặn."""
    raw = sys.stdin.buffer.read()
    try:
        payload = json.loads(raw)
    except ValueError:
        if b'"tool' in raw:  # lời gọi tool mà đọc không được: để hook chặn (ADR-0185)
            raise
        payload = None
    items = translate(payload) if isinstance(payload, dict) else []
    if len(items) > MAX_ITEMS:
        items = [("many", {})]
    fields = [part for kind, item in items for part in (kind, json.dumps(item))]
    sys.stdout.write("".join(f"{part}\0" for part in [*fields, "end", str(len(items))]))
    return 0
