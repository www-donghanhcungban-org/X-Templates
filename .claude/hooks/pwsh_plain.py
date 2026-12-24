"""Rút gọn lệnh PowerShell trước khi guard đọc: bỏ biểu thức chỉ đọc và phép gán đơn giản (ADR-0184).

Guard coi câu mở đầu bằng `$` là lệnh chỉ biết lúc chạy nên chặn cả `$env:PATH` hay `Where-Object { $_.Length -gt 100 }`.
`plain` thay các phần đó bằng chữ vô hại và giữ nguyên phần còn lại cho guard xét. Không có luật cho qua nào ở đây:

- Biểu thức chỉ đọc: biến, thuộc tính, hằng nối bằng toán tử; không gọi phương thức, không chỉ mục.
- `$x = <lệnh>` thành `<lệnh>` và `$x = <hằng>` bị bỏ chỉ khi MỌI chỗ dùng `$x` là in ra hoặc so sánh. Dùng `$x` làm lệnh,
  đường dẫn hay đưa qua ống tới lệnh khác thì phép gán ở nguyên và guard chặn như cũ (`$c='rm'; & $c`).
- Câu có biến môi trường ở bất kỳ độ sâu nào thì chỉ hai dạng được viết lại, phải khớp cả câu và tên biến phải
  nằm trong danh sách khai sẵn: `$env:X = <hằng>` thành `export X=<hằng>`, `$env:X` (có thể kèm `-split <hằng>`) thành
  `echo $env:X`. Dạng khác, tên khác để nguyên văn cho guard đọc.

Cú pháp ngoài tập con này (backtick, chú thích, `$(…)`, `@(…)`, here-string…) thì trả nguyên văn.

`risk` chặn thêm các câu mà cách đọc như Bash không thấy là nguy hiểm (AUD-SEC-1049): xoá theo ổ đĩa, tệp và biến bí mật đi
tới lệnh đọc hay in, công cụ hệ thống Windows, shell khác. Nó chỉ chặn thêm, không bao giờ cho qua điều guard đã chặn.

Chỉ stdlib; `guard.py` gọi `read`, biên dịch tệp này từ nguồn mỗi lần dùng. Thiếu hoặc lỗi thì guard đọc nguyên văn và chỉ câu
đơn giản được qua.
"""

from __future__ import annotations

import fnmatch
import itertools
import os
import re
from collections import Counter

MAX_CHARS = 8000
MAX_ROUNDS = 8  # số vòng loại biến; chuỗi gán dài hơn thì đọc nguyên văn
# Chữ làm bộ đọc này không chắc: thoát, chú thích, biểu thức con, mảng/bảng băm/here-string, `--%`, nháy cong, ống đầu dòng.
BAIL_RE = re.compile(r"""[`#\x00-\x08‘’‚‛“”„–—―]|\$\(|@[({'"]|--%|\n\s*\|""")
# Truy cập biến theo tên hay chạy chữ: không đếm được mọi chỗ dùng biến.
BY_NAME_RE = re.compile(
    r"(?<![\w-])(?:[gsncr]v|clv|(?:get|set|new|clear|remove)-variable|iex|invoke-expression)(?![\w-])"
    r"|(?<!\S)-(?:[opewi]v|outv\w*|pip\w*|(?:error|warning|information)v\w*)(?!\w)"  # `-OutVariable q`: gán không có `$`
    r"|variable:|(?<!\$)(?<!\$\{)env:|environment|executioncontext|scriptblock|psvariable",
    re.I,
)
ENV_READ_RE = re.compile(r"\$env:(\w+)(?:\s+-split\s+(?:'[^']*'|\"[^\"$]*\"))?", re.I)
TOKEN_RE = re.compile(
    r"(?P<space>[^\S\n]+)|(?P<sep>;|\n|&&|\|\|)|(?P<pipe>\|)|(?P<open>[({])|(?P<close>[)}])|(?P<str>'[^']*')"
    r"|(?P<dstr>\"[^\"]*\")|(?P<var>\$(?:\?|(?:env:)?\w+(?:\.\w+)*))|(?P<set>=(?!=))"
    r"|(?P<word>[^\s;|&(){}'\"=$<>]+)|(?P<odd>.)",
    re.S | re.I,
)
NAME_RE = re.compile(r"[$@]\{?(env:|\w+:)?(\w+)", re.I)
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?(?:[kmgt]b)?", re.I)
COMMAND_RE = re.compile(r"(?:\.{1,2}[\\/])?[a-z][\w.\\/-]*", re.I)
COMPARE = "eq ne gt lt ge le like notlike match notmatch contains notcontains in notin replace split".split()
BINARY = frozenset({f"-{p}{op}" for op in COMPARE for p in ("", "c", "i")} | {"-and", "-or", "-xor", "-join", "-f"})
BINARY |= frozenset("+-*/%,")
UNARY = frozenset({"-not", "!"})
WHERE = frozenset({"where-object", "where", "?"})
EACH = frozenset({"foreach-object", "foreach", "%"})
SAY = frozenset({"write-host", "write-output", "echo"})
SINKS = SAY | frozenset(  # nhận giá trị qua ống mà không coi nó là đường dẫn hay lệnh
    """select-object select sort-object sort measure-object measure group-object format-table ft format-list fl
    format-wide out-string out-null out-host convertto-json convertto-csv get-unique""".split()
)
TESTS = frozenset({"if", "elseif", "while", "until"})
CONTROL = TESTS | frozenset({"foreach", "else", "do", "try", "catch", "finally"})
FREE = frozenset({"null", "true", "false"})  # hằng: gán vào `$null` là bỏ kết quả
KEEP = frozenset(
    {"_", "args", "input", "home", "pwd", "ofs", "profile", "confirmpreference", "whatifpreference"}
)  # biến có nghĩa riêng: không đụng phép gán
# Biến môi trường đặt được: chỉ đổi cách in, ngôn ngữ hay môi trường chạy; không nạp mã, không đổi git, gh, hook hay agent.
SET_ENV_RE = re.compile(
    r"env:(?:(?:node|app|rails|rack|flask|django|go|dotnet|aspnetcore)_env(?:ironment)?|ci|debug|port|host|tz|lang|lc_\w+|term"
    r"|log_level|rust_log|rust_backtrace|python(?:ioencoding|utf8|unbuffered|dontwritebytecode|warnings|hashseed)"
    r"|(?:force|no)_color|goos|goarch|cgo_enabled|dotnet_cli_telemetry_optout|(?:vite|next_public|react_app)_\w+)"
)
# Biến in ra được: không chứa bí mật.
SHOW_ENV_RE = re.compile(
    SET_ENV_RE.pattern
    + r"|env:(?:path|pathext|temp|tmp|home|homepath|homedrive|username|userprofile|computername|os|shell"
    r"|appdata|localappdata|programfiles|programdata|systemroot|windir|comspec|processor_architecture|number_of_processors"
    r"|virtual_env|conda_prefix|java_home|node_path|pythonpath|psmodulepath|goroot|gopath)"
)
# Giá trị gán được: tiến trình con đọc biến theo tên, nên không nhận thứ giống tệp ẩn, đường dẫn tuyệt đối hay cờ lệnh.
SAFE_VALUE_RE = re.compile(r"(?![-/])(?!.*(?<!\w)\.)(?!.*\s-)[\w.:/,=+ -]*")


class Node:
    def __init__(self, kind: str, start: int, end: int, text: str) -> None:
        self.kind, self.start, self.end, self.text = kind, start, end, text
        self.kids: list[Node] = []

    @property
    def low(self) -> str:
        return self.text.lower() if self.kind == "word" else ""


def names(text: str) -> list[str]:
    """Tên biến (chữ thường) trong một đoạn; biến môi trường mang tiền tố `env:`, phạm vi khác (`global:`) bị bỏ."""
    return [("env:" if m[1] and m[1].lower() == "env:" else "") + m[2].lower() for m in NAME_RE.finditer(text)]


def parse(text: str) -> list[Node] | None:
    """Cây token: nhóm `(…)` và `{…}` có con; ngoặc lệch → None."""
    stack = [Node("root", 0, len(text), "")]
    for m in TOKEN_RE.finditer(text):
        kind = str(m.lastgroup)
        node = Node(kind, m.start(), m.end(), m[0])
        if kind == "close":
            top = stack.pop()
            if top.text + m[0] not in ("()", "{}"):
                return None
            top.end = m.end()
        elif kind != "space":
            stack[-1].kids.append(node)
            stack += [node] if kind == "open" else []
    return stack[0].kids if len(stack) == 1 else None


def split(nodes: list[Node], kind: str) -> list[list[Node]]:
    out: list[list[Node]] = [[]]
    for node in nodes:
        if node.kind == kind:
            out.append([])
        else:
            out[-1].append(node)
    return out


def _operand(node: Node) -> bool:
    if node.kind == "open":
        return node.text == "(" and pure(node.kids)
    return node.kind in ("var", "dstr", "str") or node.kind == "word" and NUMBER_RE.fullmatch(node.text) is not None


def pure(nodes: list[Node]) -> bool:
    """Biểu thức chỉ đọc: toán hạng xen kẽ toán tử. Câu có biến môi trường không tới đây (`Reader.top`)."""
    want = True
    for node in nodes:
        if want and node.low in UNARY:
            continue
        if not (_operand(node) if want else node.low in BINARY):
            return False
        want = not want
    return bool(nodes) and not want


def literal(nodes: list[Node]) -> str | None:
    """Giá trị của một hằng đứng một mình; không phải hằng → None."""
    if len(nodes) != 1 or nodes[0].kind == "dstr" and "$" in nodes[0].text:
        return None
    text = nodes[0].text
    if nodes[0].kind in ("str", "dstr"):
        return text[1:-1]
    return text if NUMBER_RE.fullmatch(text) else None


def _pure_block(node: Node) -> bool:
    return all(not s or pure(s) for s in split(node.kids, "sep"))


def sink(stage: list[Node]) -> bool:
    """Khâu ống nhận giá trị mà không dùng nó làm đường dẫn hay lệnh; khối của nó chỉ được là biểu thức chỉ đọc."""
    if not stage or stage[0].low not in SINKS | WHERE | EACH:
        return False
    blocks = [n for n in stage[1:] if n.kind == "open"]
    plain_args = all(n.kind in ("word", "str", "var") for n in stage[1:] if n.kind != "open")
    allowed = stage[0].low in WHERE | EACH
    return plain_args and all(allowed and n.text == "{" and _pure_block(n) for n in blocks)


class Reader:
    """Một lượt đọc với tập biến `banned` không được rút gọn; ghi các chỗ thay và số lần dùng vô hại của từng biến."""

    def __init__(self, banned: frozenset[str]) -> None:
        self.banned = banned
        self.edits: list[tuple[int, int, str]] = []
        self.used: Counter[str] = Counter()
        self.assigned: set[str] = set()

    def _use(self, nodes: list[Node]) -> None:
        for node in nodes:
            self.used.update(names(node.text) if node.kind in ("var", "dstr") else [])
            self._use(node.kids)

    def _swap(self, nodes: list[Node], text: str) -> None:
        self.edits.append((nodes[0].start, nodes[-1].end, text))

    def top(self, cmd: str, nodes: list[Node]) -> None:
        """Câu ngoài cùng. Có `env:` ở bất kỳ độ sâu nào: phải khớp nguyên vẹn một dạng đã khai, không thì giữ nguyên."""
        for statement in filter(None, split(nodes, "sep")):
            text = cmd[statement[0].start : statement[-1].end]
            read = ENV_READ_RE.fullmatch(text)
            if read and SHOW_ENV_RE.fullmatch(f"env:{read[1].lower()}"):
                self._use(statement)
                self._swap(statement, f"echo $env:{read[1].upper()}")
            elif "env:" not in text.lower():
                self.statement(statement, True)
            elif len(statement) == 3 and statement[1].kind == "set" and literal(statement[2:]) is not None:
                self.assign(statement)

    def block(self, nodes: list[Node], safe: bool) -> None:
        for statement in split(nodes, "sep"):
            if statement:
                self.statement(statement, safe)

    def statement(self, nodes: list[Node], safe: bool) -> None:
        """`safe`: giá trị câu in ra không đi tới lệnh nào dùng nó làm đường dẫn hay lệnh."""
        if nodes[0].kind == "var" and len(nodes) > 1 and nodes[1].kind == "set":
            self.assign(nodes)
            return
        stages = split(nodes, "pipe")
        if nodes[0].low in CONTROL:
            if len(stages) == 1:
                self.control(nodes, safe)
            return
        flows = safe
        for stage in reversed(stages[1:]):
            head = stage[0].low if stage else ""
            bodies = [n for n in stage if n.text == "{"] if head in WHERE | EACH else []
            for body in bodies if flows else []:  # `? {…} | gc`: khâu sau dùng giá trị nên để nguyên khối
                self.block(body.kids, True)
            flows = flows and sink(stage)
        if flows:
            self.value(stages[0])

    def value(self, stage: list[Node]) -> None:
        """Khâu đầu là biểu thức chỉ đọc → `echo`; là lệnh in → các biến trong nó chỉ được in ra."""
        if not stage:
            return
        if pure(stage) and any(n.kind != "str" for n in stage):
            self._use(stage)
            self._swap(stage, "echo 1")
        elif stage[0].low in SAY and all(n.kind in ("word", "str", "dstr", "var") for n in stage):
            self._use(stage)

    def _claim(self, name: str) -> bool:
        """Ghi nhận phép gán vào `name`; biến có nghĩa riêng hay đã biết là dùng chỗ khác → False."""
        if name in KEEP | self.banned or name.startswith("ps"):
            return False
        self.used[name] += 1
        self.assigned |= {name} - FREE
        return True

    def assign(self, nodes: list[Node]) -> None:
        name, rhs = nodes[0].text[1:].lower(), nodes[2:]
        value = literal(rhs)
        if "." in name or not rhs or not self._claim(name):
            return
        if name.startswith("env:"):
            if value is None or not (SET_ENV_RE.fullmatch(name) and SAFE_VALUE_RE.fullmatch(value)):
                self.assigned.add(name)
                self.used[name] -= 1  # không dịch được: giữ phép gán
            else:
                self._swap(nodes, f"export {name[4:].upper()}='{value}'")
        elif pure(rhs):
            self._use(rhs)
            self._swap(nodes, "echo 1")
        elif COMMAND_RE.fullmatch(rhs[0].low):
            self.edits.append((nodes[0].start, rhs[0].start, ""))
            self.statement(rhs, True)
        else:
            self.used[name] -= 1

    def control(self, nodes: list[Node], safe: bool) -> None:
        if any(n.kind != "open" and n.low not in CONTROL for n in nodes):  # câu khác đi liền sau `}` hay `)`
            return
        for prev, node in zip(nodes, nodes[1:]):
            if node.text == "{":
                self.block(node.kids, safe)
            elif node.text == "(" and prev.low in TESTS and pure(node.kids):
                self._use(node.kids)
                self._swap(node.kids, "1")
            elif node.text == "(" and prev.low == "foreach":
                self.each(prev, node.kids)

    def each(self, word: Node, kids: list[Node]) -> None:
        """`foreach ($f in <nguồn>)` → `if (<nguồn>)`: nguồn và thân đều vẫn được guard đọc."""
        if len(kids) < 3 or kids[0].kind != "var" or kids[1].low != "in":
            return
        if not self._claim(kids[0].text[1:].lower()):
            return
        self._swap([word], "if")
        if pure(kids[2:]):
            self._use(kids[2:])
            self._swap(kids, "1")
        else:
            self.edits.append((kids[0].start, kids[2].start, ""))


def plain(cmd: str) -> str:
    """Lệnh đã rút gọn, hoặc nguyên văn khi có chỗ đọc không chắc."""
    if "$" not in cmd or len(cmd) > MAX_CHARS or BAIL_RE.search(cmd) or BY_NAME_RE.search(cmd):
        return cmd
    if not all(map(str.isascii, names(cmd))):  # PowerShell có thể coi hai chữ khác nhau là một tên (`σ`, `ς`)
        return cmd
    tree = parse(cmd)
    if tree is None:
        return cmd
    total = Counter(names(cmd))
    banned: frozenset[str] = frozenset()
    for _ in range(MAX_ROUNDS):
        reader = Reader(banned)
        try:
            reader.top(cmd, tree)
        except RecursionError:  # ngoặc lồng quá sâu; ném ra ngoài thì guard báo nhầm là tệp này hỏng
            return cmd
        leaked = {n for n in reader.assigned if reader.used[n] < total[n]}
        if not leaked:
            for start, end, text in sorted(reader.edits, reverse=True):
                cmd = cmd[:start] + text + cmd[end:]
            break
        banned |= leaked
    return cmd


# ---- Dấu hiệu nguy hiểm mà ba cách đọc của guard không thấy (AUD-SEC-1049, D-611) ----
# Mọi luật dưới đây là danh sách đóng: dấu hiệu có mặt mà câu không thuộc dạng đã khai là vô hại thì chặn. Lệnh gốc của bash
# (`git`, `curl`, `docker`) không xét ở đây vì guard đã đọc chúng như Bash.
TYPO = str.maketrans(dict.fromkeys("‘’‚‛", "'") | dict.fromkeys("“”„", '"') | dict.fromkeys("–—―", "-"))
LEX_RE = re.compile(
    r"(?P<skip><#.*?(?:#>|\Z)|(?<![^\s;|&(){}])#[^\n]*|`\r?\n|[^\S\n]+)|(?P<end>&&|\|\||[;\n|&(){}<>])"
    r"|(?P<here>@(?P<q>['\"])[^\S\n]*\n.*?(?:\n(?P=q)@|\Z))|(?P<str>'(?:[^']|'')*'?|\"(?:[^\"`]|`.)*\"?)"
    r"|(?P<plus>(?<![\w.\\/`])\+(?=[\s'\"$(]))|(?P<text>`.|(?:(?!\$\{)[^\s;|&(){}<>'\"`])+|\$\{[^{}\s]*\}|.)",
    re.S,
)
LEADS = frozenset({".", "return", "throw", "exit", "=", "in"})
SET_RE = re.compile(r"\$\{?[\w:]+\}?[+?]*=(?!=)")  # `$x=gc .env` viết liền
MAX_NEST = 3
# Biến có nghĩa sẵn: nhắc tới chúng không nối câu này với câu khác.
FIXED_VARS = frozenset("_ env true false null psitem home pwd lastexitcode psversiontable psscriptroot pshome".split())
VAR_RE = re.compile(r"\$\{?(\w+)")
# Alias của PowerShell và danh từ đứng một mình (`content` chạy `Get-Content`) → tên đủ.
FULL_NAMES = dict(
    pair.split(":")
    for pair in """gc:get-content cat:get-content type:get-content content:get-content gci:get-childitem ls:get-childitem
    dir:get-childitem childitem:get-childitem gi:get-item item:get-item sls:select-string cd:set-location sl:set-location
    chdir:set-location pushd:push-location rm:remove-item ri:remove-item rd:remove-item del:remove-item erase:remove-item
    rmdir:remove-item cp:copy-item copy:copy-item cpi:copy-item mv:move-item move:move-item mi:move-item ii:invoke-item
    ipcsv:import-csv epcsv:export-csv fhx:format-hex gp:get-itemproperty tee:tee-object ren:rename-item""".split()
)
GO_THERE = frozenset({"set-location", "push-location"})
TEXT_SEARCH = frozenset({"select-string", "findstr", "rg", "grep", "egrep", "fgrep", "ag"})
# Lệnh chỉ dùng TÊN tệp (liệt kê, in, so) nên nêu `.env` là vô hại; cmdlet khác có dạng Động-từ-Danh-từ thì coi là đọc tệp.
NAMES_ONLY_RE = re.compile(
    r"write-\w+|test-\w+|convert(?:to|from)-(?:json|csv|string\w*)|out-(?:null|host|string)|format-(?:table|list|wide|custom)"
    r"|(?:foreach|where|select|sort|measure|group|compare)-object|get-(?:item|childitem|filehash|acl|date|unique|command|help"
    r"|location|random|process|service|member|variable|host|itemproperty)|(?:split|join|resolve|convert)-path|remove-item"
    r"|(?:set|push|pop)-location|start-sleep"
)
CMDLET_RE = re.compile(r"[a-z]+-[a-z]\w*")
READ_TOOLS = frozenset(
    "xcopy robocopy fc comp more findstr clip expand makecab print esentutl switch cmd powershell pwsh".split()
)
# Công cụ hệ thống Windows → đối số chỉ xem; mọi đối số khác bị chặn.
WINDOWS_TOOLS = {
    **dict.fromkeys(
        """diskpart format cipher takeown mshta wscript cscript rundll32 regsvr32 at runas esentutl bootsect bcdboot
        syskey pcalua conhost logoff msdt installutil regasm regsvcs""".split(),
        "",
    ),
    "vssadmin": r"list .*",
    "wbadmin": r"get .*",
    "diskshadow": "",
    "bcdedit": r"(?:/enum.*)?",
    "reg": r"(?:query|compare) .*",
    "wmic": r"(?!.*\b(?:call|create|delete|set)\b).*\b(?:get|list)\b.*",
    "schtasks": r"(?:/query.*)?",
    "sc": r"(?:query|queryex|qc|getdisplayname)(?: .*)?",
    "net": r"(?:start|share|use|accounts|(?:view|statistics|config|user|localgroup)(?: [^/ ]+)?)?",
    "icacls": r"[^/]*",
    "fsutil": r"fsinfo .*|volume diskfree .*|.* query\w*(?: .*)?",
    "manage-bde": r"-status.*",
    "bitsadmin": r"/(?:list|info).*",
    "certutil": r"-(?:hashfile|dump|verify) .*",
    "forfiles": r"(?!.*/c\b).*",
    "wevtutil": r"(?:el|gl|gli|ep|gp|enum-\w+|get-\w+)(?: .*)?",
    "netsh": r".*\bshow\b.*",
}
ASK_HELP_RE = re.compile(r"/\?|-\?|--?help|/help")
WSL_RE = re.compile(  # hỏi trạng thái, hay một lệnh chỉ in thông tin
    r"(?:--?(?:l|list|status|version|help|v)\b[\w -]*)?|(?:(?:-d|--distribution|-u|--user|--cd) \S+ )*(?:(?:-e|--exec|--) )?"
    r"(?:ls|pwd|whoami|uname|date|df|du|which|hostname|wslpath|id)(?: [\w./:\\-]+)*"
)
CMD_ODD_RE = re.compile(
    r"[\^%!&|<>]"
)  # cmd bỏ `^`, thay `%X%`, và chạy nhiều lệnh: chữ guard đọc không phải chữ cmd chạy
# Biến môi trường có tên giống bí mật; tên trong `SHOW_ENV_RE` thì in được.
HIDDEN_ENV_RE = re.compile(
    r"token|secret|passw|pwd|passphrase|_pass\b|_pat\b|key|cred|auth|cookie|session|private|dsn|conn|webhook|_ur[il]\b|sas\b"
    r"|jwt|signature|cert",
    re.I,
)
ENV_USE_RE = re.compile(r"\$\{?env:(\w+)", re.I)
ENV_PATH_RE = re.compile(r"(?:-\w+:)?(?:[\w.]+\\)?env(?:ironment)?::?[\\/]?([\w*?\[\]-]+)", re.I)
STDIN_FLAG_RE = re.compile(r"--(?:[\w-]*-)?stdin|--with-token")  # `echo $env:X | docker login --password-stdin`
KEPT_FILE_RE = re.compile(
    r"\.env(?:\..*)?|.*\.(?:pem|key|p12|pfx)|.*id_(?:rsa|ed25519).*|\.envrc|\.npmrc|\.pypirc|\.netrc|(?:env|id_\w*)~\d.*"
)
SAMPLE_FILE_RE = re.compile(r".*\.(?:example|sample|template|dist|pub)")
KEPT_SAMPLES = (".env", ".env.local", "a.pem", "a.key", "a.p12", "a.pfx", "id_rsa", "id_ed25519", ".npmrc", ".netrc")
FAR_PATH_RE = re.compile(r"(?:[a-z]:|//|(?:[\w.]+/)?\w+::|[a-z]\w+:(?=/|$)).*")
NEAR_DRIVE_RE = re.compile(r"(?:env|variable|alias|function|temp):.*")
TEMP_PATH_RE = re.compile(r"[a-z]:/(?:users/[^/]+/appdata/local/temp|windows/temp|temp|tmp)/+[^/*?.].*")
BUILT_RE = re.compile(
    r"\+|-(?:[ci]?join|f|b?xor|[ci]?replace)|\[char\].*|.*\.(?:replace|insert|substring|remove|tochararray)", re.I
)
WHY = {
    "tool": "`{}` là công cụ hệ thống Windows, chỉ dạng xem được chạy; việc khác để người dùng tự làm ở terminal",
    "shell": "`{}` chạy lệnh ở shell khác mà guard không đọc chắc; chạy thẳng bằng tool Bash hay PowerShell",
    "delete": "xoá theo ổ đĩa, đường mạng hay provider (`{}`) ngoài dự án; dùng đường dẫn tương đối trong dự án",
    "env": "đưa biến môi trường giống bí mật (`{}`) ra đầu ra; kiểm có hay không thì dùng `Test-Path env:TÊN`, cần giá"
    " trị thì để chương trình tự đọc biến đó",
    "file": "đường dẫn khớp tệp bí mật (`{}`) đi tới lệnh đọc hay chạy tệp; cần tệp khác thì viết nguyên văn tên tệp đó,"
    " chỉ xem có hay không thì dùng `Test-Path`",
    "built": "tên tệp ghép lúc chạy (`{}`) đi tới lệnh đọc tệp; viết đường dẫn nguyên văn",
}


class Word:
    """Một từ sau khi bỏ nháy và backtick. `shown`: chữ mà PowerShell còn thay biến (nháy đơn thì không)."""

    def __init__(self, text: str, shown: str, quoted: bool) -> None:
        self.text, self.shown, self.quoted = text, shown, quoted


class Call:
    """Một câu, khâu ống, hay phần trong ngoặc: từ của nó và số của câu ngoài cùng chứa nó."""

    def __init__(self, scope: int, called: bool = False) -> None:
        self.scope, self.called = scope, called  # `called`: đứng sau `&` hoặc `.`, nên từ đầu có nháy vẫn là tên lệnh
        self.words: list[Word] = []
        self.name = ""  # rỗng: biểu thức, không gọi lệnh nào

    def settle(self) -> None:
        """Bỏ các từ đứng trước tên lệnh rồi đọc tên lệnh."""
        words, k = self.words, 0
        if words and not words[0].quoted and (glued := SET_RE.match(words[0].text)):
            words[0].text = words[0].shown = words[0].text[glued.end() :]
        while k < len(words) and not words[k].quoted and (words[k].text.lower() in LEADS or self._target(k)):
            self.called = words[k].text == "."
            k += 1
        self.words = words = words[k:]
        if words and (self.called or not words[0].quoted):
            base = re.split(r"[\\/]", words[0].text.lower())[-1]
            short = re.sub(r"\.(?:exe|com|cmd|bat)$", "", base)
            self.name = FULL_NAMES.get(short, short) if base[:1].isalpha() else ""

    def _target(self, k: int) -> bool:
        """`$x` đứng trước `=` hay `in`: phép gán, `foreach ($x in …)`."""
        after = [w.text.lower() for w in self.words[k + 1 : k + 2]]
        return not self.words[k].text or self.words[k].text[:1] == "$" and after in (["="], ["in"], ["+="])

    def args(self) -> list[str]:
        return [w.text for w in self.words[1:]]


def _unquote(kind: str, text: str) -> tuple[str, str]:
    """(chữ thật, chữ còn được thay biến) của một mẩu."""
    if kind == "here":
        return text[2:-2], text[2:-2] if text[1] == '"' else ""
    if kind != "str":
        return (text.removeprefix("`"),) * 2
    body = text[1:-1] if len(text) > 1 and text[-1] == text[0] else text[1:]
    return (body.replace("''", "'"), "") if text[0] == "'" else (re.sub(r"`(.)", r"\1", body, flags=re.S),) * 2


def _join(call: Call, piece: Word, fresh: bool) -> None:
    """Nối mẩu vào từ đang đọc, hay mở từ mới. `'.e' + 'nv'` là một từ."""
    words = call.words
    if len(words) > 1 and piece.quoted and words[-1].text == "+" and words[-2].quoted:
        words.pop()
        fresh = False
    if fresh or not words:
        words.append(piece)
    else:
        words[-1].text += piece.text
        words[-1].shown += piece.shown


def calls(text: str) -> list[Call]:
    """Mọi câu ở mọi độ sâu, theo thứ tự xuất hiện. Sau `)` đọc tiếp câu ngoài."""
    out, outer, scope, fresh = [Call(0)], list[Call](), 0, True
    here = out[0]
    for m in LEX_RE.finditer(text):
        kind = str(m.lastgroup)
        if kind == "end":
            scope += m[0] in (";", "\n", "&&", "||") and not outer
            if m[0] in "({":
                outer.append(here)
            here = outer.pop() if m[0] in ")}" and outer else Call(scope, m[0] == "&")
            out.append(here)
        elif kind != "skip":
            _join(here, Word(*_unquote(kind, m[0]), quoted=kind in ("here", "str")), fresh or kind == "plus")
        fresh = kind in ("skip", "end", "plus")
    found = list({id(call): call for call in out if call.words}.values())
    for call in found:
        call.settle()
    return found


def _flat(path: str) -> str:
    """Đường dẫn chữ thường, `\\` thành `/`; `/c/x` của Git Bash thành `c:/x`; bỏ cờ `-Path:` và provider `FileSystem::`."""
    path = re.sub(r"^-\w+:(?=.)", "", path.strip().lower().replace("\\", "/"))
    path = re.sub(r"^(?:[\w.]+/)?filesystem::", "", path)
    return re.sub(r"^/([a-z])(?=/|$)", r"\1:", path)


def _far(path: str, enter: bool) -> bool:
    """Đường có ổ đĩa, UNC hay provider mà không nằm dưới dự án, thư mục tạm. `enter`: chỉ chuyển tới, nên gốc dự án được."""
    flat = _flat(path).rstrip("/") + "/"
    if not FAR_PATH_RE.fullmatch(flat) or NEAR_DRIVE_RE.fullmatch(flat):
        return False
    home = _flat(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).rstrip("/") + "/"
    inside = flat.startswith(home) and (enter or flat != home) or TEMP_PATH_RE.fullmatch(flat)
    return ".." in flat.split("/") or not inside


def _kept(word: str) -> bool:
    """Từ là đường dẫn tới tệp bí mật, hay glob khớp một tệp như thế (`.e*`); `*` trần thì không."""
    name = re.split(r"[/=]", _flat(word).removesuffix("::$data"))[-1].rstrip(". ")
    if not set(name) & set("*?["):
        return bool(KEPT_FILE_RE.fullmatch(name)) and not SAMPLE_FILE_RE.fullmatch(name)
    return name not in ("*", "*.*") and any(fnmatch.fnmatchcase(sample, name) for sample in KEPT_SAMPLES)


def _without_pattern(args: list[str]) -> list[str]:
    """Đối số của lệnh tìm, bỏ mẫu tìm: giá trị của `-Pattern`, không có thì từ vị trí đầu. `'a', 'b'` là một danh sách."""
    given = [k + (":" not in a) for k, a in enumerate(args) if a.lower().startswith("-patt")]
    first = [k for k, a in enumerate(args) if a[:1] not in ("-", "/") and args[max(k - 1, 0)][:2].lower() != "-p"]
    start = (given or first or [len(args)])[0]
    end = start + 1
    while args[end - 1 : end] and args[end - 1].endswith(","):
        end += 1
    return args[:start] + args[end:]


def _paths(call: Call) -> list[str]:
    """Đối số có thể là đường dẫn: bỏ mẫu tìm, tệp của `--env-file` (chương trình tự nạp) và giá trị của `Test-Path`."""
    if call.name.startswith("test-"):
        return []
    args = _without_pattern(call.args()) if call.name in TEXT_SEARCH else call.args()
    if call.name in ("cmd", "powershell", "pwsh"):
        args = " ".join(args).split()
    args = [part for arg in args for part in arg.split(",")]
    named = [("" if k == 0 else args[k - 1].lower(), a) for k, a in enumerate(args)]
    return [a for flag, a in named if flag not in ("--env-file", "-exclude") and not a.startswith("--env-file=")]


def _reads(call: Call) -> bool:
    cmdlet = CMDLET_RE.fullmatch(call.name) and not NAMES_ONLY_RE.fullmatch(call.name)
    return bool(cmdlet) or call.name in READ_TOOLS


def _native(call: Call) -> bool:
    """Chương trình thường: guard đọc lời gọi như Bash. Shell con thì không, vì nó in lại chữ nhận được."""
    return call.name not in ("", "echo", "cmd", "powershell", "pwsh") and not CMDLET_RE.fullmatch(call.name)


def _tool_why(call: Call) -> str:
    """Công cụ hệ thống Windows và shell khác: chỉ dạng xem đã khai được chạy."""
    args = " ".join(call.args()).strip().lower()
    if ASK_HELP_RE.fullmatch(args):
        return ""
    if call.name == "setx":
        shown = [a for a in call.args() if a[:1] != "/"][:1]
        return "" if shown and SET_ENV_RE.fullmatch("env:" + shown[0].lower()) else WHY["tool"].format("setx")
    if call.name in WINDOWS_TOOLS:
        return "" if re.fullmatch(WINDOWS_TOOLS[call.name], args, re.S) else WHY["tool"].format(call.name)
    odd = call.name == "wsl" and not WSL_RE.fullmatch(args) or call.name == "cmd" and CMD_ODD_RE.search(args)
    return WHY["shell"].format(call.name) if odd else ""


def _env_why(call: Call, after: list[Call]) -> str:
    """Biến giống bí mật ở câu in, biểu thức hay cmdlet. Đưa cho lệnh gốc thì guard đã xét như Bash."""
    if call.name in ("remove-item", "test-path"):
        return ""
    names = [m[1] for w in call.words if (m := ENV_PATH_RE.fullmatch(w.text))]
    fed = [c for c in after if any(map(STDIN_FLAG_RE.fullmatch, c.args()))]
    used = [n for w in call.words for n in ENV_USE_RE.findall(w.shown)]
    names += [] if _native([call, *fed][-1]) else used
    hidden = (n for n in names if HIDDEN_ENV_RE.search(n) and not SHOW_ENV_RE.fullmatch("env:" + n.lower()))
    return next((WHY["env"].format(n) for n in hidden), "")


def _delete_why(found: list[Call]) -> str:
    """Có lệnh xoá trong lệnh: đích của nó, và mọi thư mục mà lệnh chuyển tới, không được ở ngoài dự án."""
    if not any(call.name == "remove-item" for call in found):
        return ""
    near = [call for call in found if call.name in GO_THERE | {"remove-item"}]
    spots = ((a, call.name in GO_THERE) for call in near for arg in call.args() for a in arg.split(","))
    return next((WHY["delete"].format(a) for a, enter in spots if _far(a, enter)), "")


def _file_why(scope: list[Call]) -> str:
    """Trong một câu ngoài cùng: tên tệp bí mật hay tên ghép lúc chạy đi tới lệnh đọc tệp."""
    last = max((k for k, call in enumerate(scope) if _reads(call)), default=-1)
    if last < 0:
        return ""
    spots = [w.text for call in scope if not call.name for w in call.words] + [p for c in scope for p in _paths(c)]
    if kept := next(filter(_kept, spots), ""):
        return WHY["file"].format(kept)
    if scope[last].name in TEXT_SEARCH or not _open_input(scope[last]):
        return ""
    built = (w.text for call in scope[:last] for w in call.words if BUILT_RE.fullmatch(w.text))
    return next((WHY["built"].format(x) for x in built), "")


def _open_input(call: Call) -> bool:
    """Lệnh đọc không nêu tệp nguyên văn: tên tệp tới từ ống hay biến."""
    return all(a[:1] in ("-", "$") for a in call.args())


def _nested(call: Call, depth: int) -> str:
    """Thân của `powershell -c …` được xét như lệnh ngoài."""
    args = call.args()
    at = next((k for k, a in enumerate(args) if a[:2].lower() == "-c"), -1)
    return risk(" ".join(args[at + 1 :]), depth + 1) if call.name in ("powershell", "pwsh") and at >= 0 else ""


def risk(cmd: str, depth: int = 0) -> str:
    """Lý do chặn kèm cách viết lại, hoặc rỗng."""
    if depth > MAX_NEST:
        return WHY["shell"].format("powershell")
    found = calls(cmd.translate(TYPO))
    for k, call in enumerate(found):
        head = call.words[0] if call.words else Word("", "", True)
        if (call.called or not head.quoted) and _kept(head.text):  # `. .env`
            return WHY["file"].format(head.text)
        if why := _tool_why(call) or _env_why(call, found[k + 1 : k + 2]) or _nested(call, depth):
            return why
    # Có biến thường thì tên tệp có thể đi từ câu này sang câu khác: xét cả lệnh như một câu.
    loose = any(m[1].lower() not in FIXED_VARS for call in found for w in call.words for m in VAR_RE.finditer(w.shown))
    scopes = [found] if loose else [list(part) for _, part in itertools.groupby(found, lambda call: call.scope)]
    return _delete_why(found) or next(filter(None, map(_file_why, scopes)), "")


def read(cmd: str) -> str:
    """Điều guard cần biết về một lệnh PowerShell: chữ đã rút gọn, và sau dấu NUL là lý do chặn nếu có."""
    why = risk(cmd)
    return plain(cmd) + ("\0" + why if why else "")
