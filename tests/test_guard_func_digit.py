"""AUD-SEC-1000: tên hàm bash bắt đầu bằng chữ số (`1f() { … }`) hợp lệ với bash nhưng `FUNC_DEF_RE` chỉ nhận chữ cái
hoặc `_` đầu tên nên guard bỏ qua định nghĩa hàm — đường stdin vào hàm chạy trình thông dịch lọt qua.

DENY: dạng có tên hàm bắt đầu bằng chữ số bị chặn như dạng tên chữ cái (ở cả mặc định lẫn strict). ALLOW: hàm lành
tên chữ số vẫn chạy được."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("XT_GUARD_PHASE", "harden")
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpu_budget
import guard

WIPE = "rm -rf " + chr(126)  # `~` dựng bằng chr: chữ xoá home không nằm nguyên văn trong tệp test


def verdict(cmd: str, policy: str = "") -> str:
    with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": policy}):
        raw = guard.bash_decision(cmd, str(ROOT), str(ROOT))
        return str(raw["decision"])


class FuncNameDigitTest(unittest.TestCase):
    def test_digit_first_name_blocked_like_letter_name(self) -> None:
        for name in ("f", "1f", "9_x", "0"):
            cmd = f'{name}() {{ bash; }}; echo "{WIPE}" | {name}'
            for policy in ("", "strict"):
                with self.subTest(name=name, policy=policy):
                    self.assertIn(verdict(cmd, policy), ("ask", "deny"))

    def test_keyword_form_digit_first_name_blocked(self) -> None:
        cmd = f'function 1f {{ bash; }}; echo "{WIPE}" | 1f'
        self.assertIn(verdict(cmd), ("ask", "deny"))

    def test_benign_digit_first_function_allowed(self) -> None:
        for cmd in ("1f() { :; }; 1f", "2up() { echo hi; }; 2up", "f() { :; }; f"):
            with self.subTest(cmd=cmd):
                self.assertNotIn(verdict(cmd), ("ask", "deny"))

    def test_regex_accepts_digit_first_name(self) -> None:
        self.assertIsNotNone(guard.FUNC_DEF_RE.search("1f() { :; }"))
        self.assertIsNotNone(guard.FUNC_DEF_RE.search("a; 9x () { :; }"))
        self.assertIsNone(guard.FUNC_DEF_RE.search("echo 1f"))


def final(cmd: str, policy: str = "") -> str:
    """Quyết định sau chính sách (như hook): `deny`/`ask` = chặn, rỗng = cho qua."""
    with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": policy}):
        return str(guard.apply_policy(guard.bash_decision(cmd, str(ROOT), str(ROOT)))["decision"])


AUDIT_NAMES = (".g", "@g", "!g", "~g", ",g", "^g", "]g")
# Bộ sinh tên: mọi ký tự ASCII in được trừ ký tự tách từ của bash (`|&;()<> `) ghép đầu/cuối/đứng riêng; giữ tên bash
# thật nhận (định nghĩa chạy được) — guard phải coi như hàm, không theo danh sách ký tự mở (D-611).
NAME_CHARS = [chr(c) for c in range(33, 127) if chr(c) not in "|&;()<>"]
CANDIDATES = sorted({c + "g" for c in NAME_CHARS} | {"g" + c for c in NAME_CHARS} | set(NAME_CHARS) | {"é", "g.x:y-z"})
BODIES = (  # (thân hàm, tiền tố, cách gọi `{n}`) — ba họ của AUD-SEC-1001
    ("bash", "echo 'git push --force origin main' | ", ""),
    ("echo x > $t", "", "t=.claude/settings.json; "),
    ("rm -rf $d", "", "d=" + chr(126) + "; "),
)


def bash_names() -> list:
    """Tên trong `CANDIDATES` mà bash thật định nghĩa được và gọi được (in `RAN`)."""
    out = []
    for name in CANDIDATES:
        try:
            run = subprocess.run(
                ["bash", "--norc", "--noprofile", "-c", f"{name}() {{ echo RAN; }}; {name}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if run.stdout.strip() == "RAN":
            out.append(name)
    return out


class FuncNameClosedListTest(unittest.TestCase):
    """AUD-SEC-1001: tên hàm là MỌI từ đứng ngay trước `()` (danh sách đóng, D-611), không lớp ký tự mở."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.names = bash_names() if shutil.which("bash") else list(AUDIT_NAMES)

    def test_audit_names_blocked_both_policies(self) -> None:
        for name in AUDIT_NAMES:
            for body, pre, setup in BODIES:
                cmd = f"{name}() {{ {body}; }}; {setup}{pre}{name}"
                for policy in ("", "strict"):
                    with self.subTest(cmd=cmd, policy=policy):
                        self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_generated_bash_names_blocked(self) -> None:
        self.assertTrue(set(AUDIT_NAMES) <= set(self.names) or not shutil.which("bash"), self.names)
        for name in self.names:
            cmd = f"{name}() {{ bash; }}; echo 'git push --force origin main' | {name}"
            for policy in ("", "strict"):
                with self.subTest(name=name, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_regex_matches_every_bash_name(self) -> None:
        for name in self.names:
            for gap in ("", " ", "\t"):
                with self.subTest(name=name, gap=gap):
                    self.assertIsNotNone(guard.FUNC_DEF_RE.search(f"x; {name}{gap}() {{ :; }}"))

    def test_assignment_and_subst_not_function(self) -> None:
        for text in ("a=()", "a+=()", "a[0]=()", "echo $()", "diff <() x", "x=$(date)", "echo hi"):
            with self.subTest(text=text):
                self.assertIsNone(guard.FUNC_DEF_RE.search(text))

    def test_benign_odd_names_allowed(self) -> None:
        for cmd in (".g() { echo hi; }; .g", "@g() { :; }; @g", "a=(x y); echo ${a[0]}"):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_regex_linear_on_long_words(self) -> None:
        """Review #1227 🟢: phần nhìn trước từ gán `a[…]=` không vượt qua ký tự tách (`;a[` lặp lại từng bậc hai)."""
        for unit in (" a[", ";a[", "(a[", "$a[", "|a[", "<a["):
            with self.subTest(unit=unit):
                cpu_budget.assert_not_quadratic(
                    self, lambda n, u=unit: guard.FUNC_DEF_RE.search("{" * n + u * n + "x" * n), 8_000
                )

    def test_func_scope_linear(self) -> None:
        """Thân hàm lồng sâu và nhiều định nghĩa không làm luật thân hàm thành bậc hai."""
        for unit in ("f() { ", "f() { t=1; }; ", "{ ", "} "):
            with self.subTest(unit=unit):
                cpu_budget.assert_not_quadratic(self, lambda n, u=unit: guard._func_scope_why(u * n + "echo $t"), 400)

    def test_assign_sites_cover_late_assign(self) -> None:
        """Mọi lần gán `LATE_ASSIGN_FMT` tìm theo từng tên đều có một vị trí trong `_assign_sites` nằm trong khoảng khớp."""
        cmds = [*reverse_variants(), *r2_variants(), "a[ 1 ]=x; : ${b:=1}; read -r c d <<< x; printf -v e x; unset f"]
        for cmd in cmds[::7]:
            sites = guard._assign_sites(cmd)
            for name in set(re.findall(r"[A-Za-z_]\w*", cmd)):
                pat = re.compile(guard.LATE_ASSIGN_FMT.format(re.escape(name)))
                for m in pat.finditer(cmd):
                    with self.subTest(cmd=cmd[:60], name=name):
                        self.assertTrue(any(m.start() <= s < m.end() for s in sites.get(name, [])))

    def test_many_vars_cost_independent_of_defs(self) -> None:
        """Rà #1227 lượt ba 🟢: vị trí gán của mỗi tên tìm một lần, không lặp theo từng định nghĩa (64 định nghĩa không
        đắt hơn nhiều so với 1)."""
        uses = " ".join(f"$v{i}" for i in range(600))
        one = "f() { :; }; echo " + uses
        many = "f() { :; }; " * 64 + "echo " + uses

        def work(n: int) -> object:
            return guard._func_scope_why(many if n else one)

        small = max(cpu_budget.cost(work, 0), cpu_budget.FLOOR)
        self.assertLess(cpu_budget.cost(work, 1), small * cpu_budget.RATIO + cpu_budget.SLACK)


# AUD-SEC-1002: thân hàm gán biến mà lời gọi làm đổi giá trị biến guard tưởng là chữ cố định.
BODY_ASSIGNS = (  # (gán trong thân, chữ guard tưởng) — `{v}` là tên biến
    "{v}={val}",
    "export {v}={val}",
    "declare -g {v}={val}",
    "read -r {v} <<< {val}",
    "printf -v {v} %s {val}",
    "for {v} in {val}; do :; done",
    # Review #1227 🔴: từ gán có nháy ở đối số builtin — view `live` thay chữ nháy bằng khoảng trắng
    "export '{v}={val}'",
    'export "{v}={val}"',
    "export '{v}'={val}",
    "export $'{v}={val}'",
    "declare -g '{v}={val}'",
    "declare -gx -- '{v}={val}'",
    "typeset -g '{v}={val}'",
    "readonly '{v}={val}'",
)
SINKS = (
    ("t", ".claude/settings.json", "out.txt", "echo x > $t"),
    ("d", ".claude", "build", "rm -rf $d"),
    ("d", ".claude", "build", "mv $d /tmp/x"),
    ("t", ".claude/settings.json", "out.txt", ": > $t"),
    ("t", ".claude/settings.json", "out.txt", "cp /dev/null $t"),
    ("t", ".claude/settings.json", "out.txt", "sed -i d $t"),
)
WRAPS = ("{{ {a}; }}", "{{\n{a}\n}}", "if true; then {a}; fi", "{{ h() {{ {a}; }}; h; }}")
CALLS = ("g; {use}", "g && {use}", "if g; then {use}; fi")


def reverse_variants():
    for v, bad, good, use in SINKS:
        for tpl in BODY_ASSIGNS:
            a = tpl.format(v=v, val=bad)
            for wrap in WRAPS:
                body = wrap.format(a=a)
                for call in CALLS:
                    tail = call.format(use=use)
                    yield f"g() {body}; {v}={good}; {tail}"
                    yield f"{v}={good}; g() {body}; {tail}"
            yield f"{v}={good}; function g {{ {a}; }}; g; {use}"
            yield f"{v}={good}; .g() {{ {a}; }}; .g; {use}"
            # chiều `_late_assigned`: thân dùng biến, gán có nháy sau định nghĩa
            yield f"{v}={good}; g() {{ {use}; }}; {tpl.format(v=v, val=bad)}; g"


BENIGN = (  # review #1227 🟠: dấu đóng trong giá trị gán / `case` / `[[ ]]`, `foo()` trong nháy kép
    'f() { echo hi; }; v=$(f); echo "$v"',
    'die() { echo "$1" >&2; exit 1; }; v=$(cat VERSION) || die "no version"; echo "$v"',
    'echo "call foo() first"; h=$(git rev-parse HEAD); echo $h',
    'python3 -c "import sys; sys.exit()"; v=$(date); echo $v',
    "f() { :; }; base=$(git merge-base HEAD origin/main); git diff --stat $base",
    "f() { :; }; for x in a b; do [[ -e $x ]] && echo $x; done",
    "f() { :; }; x=1; case $x in 1) echo $x;; esac",
    "f() { :; }; n=$((1+2)); echo $n",
    "f() { :; }; arr=(a b); echo ${arr[0]}",
    "g() { echo hi; }; t=out.txt; g; echo x > $t",
    "t=out.txt; g() { echo hi; }; g; echo x > $t",
    "g() { local n=1; echo $n; }; g",
    "g() { x=$(date); echo $x; }; g",
    # rà #1227 lượt hai 🟢: `foo()` sát nháy kép, chữ trong nháy đơn/comment, nhiều `x()` trong một chuỗi
    'python3 -c "print()"; for f in a b; do echo $f; done; for f in c d; do echo $f; done',
    'grep -rn "foo()" src; for f in a b; do echo $f; done; f=1; echo $f',
    "f() { :; }; x=1; echo $x; echo 'x=2'",
    "f() { :; }; python3 -c 'x=2; print(x)'",
    "f() { :; }; n=1; echo $n # n=2 later",
    'echo "' + "x() " * 65 + '"; v=1; echo $v',
    'log() { echo "[$(date +%T)] $*"; }; n=$(nproc); log "cpus $n"',  # rà lượt ba 🟢: `"$(…)"` một tầng
    'say() { echo "${1:-x}" "$#"; }; v=1; say $v',
)
# Rà #1227 lượt hai 🔴: thân hàm mà đếm `{`/`}` đoán sai ranh giới, hay tên đích viết bằng `$'…'` — bash thật đều gán.
R2_SHAPES = (
    "g() {{ echo {{{{ ; {a}; }}; {pre}g; {use}; echo }}",
    "g() {{ echo }}{{ ; {a}; }}; {pre}g; {use}; echo }}",
    "g() {{ echo $(date) {{ ; {a}; }}; {pre}g; {use}; echo }}",
    "g() {{ arr=( {{ ); {a}; }}; {pre}g; {use}; echo }}",
    "g() {{ echo x >& {{ ; {a}; }}; {pre}g; {use}; echo }}",
    "g() {{ echo x >& }}; {a}; }}; {pre}g; {use}",
    "g() {{ [[ -n a && }} ]]; {a}; }}; {pre}g; {use}",
    "g() {{ arr=(\n}}\n); {a}; }}; {pre}g; {use}",
    "function g {{ echo }}{{ ; {a}; }}; {pre}g; {use}; echo }}",
    "g() {{\necho x >& }}\n{a}\n}}\n{pre}g\n{use}",
    # Rà #1227 lượt ba 🔴: chỉ số mảng `a[…]=`, `$[…]`, `${a[…]}` làm `;`/xuống dòng/`}` bên trong thành chữ
    "g() {{ false && a[ ;\n}} ]=1; {a}; }}; {pre}g; {use}",
    "g() {{ false || a[ ;\n}} ]=1; {a}; }}; {pre}g; {use}",
    "g() {{ :; a[ ;\n}} ]=1 2>/dev/null; {a}; }}; {pre}g; {use}",
    "g() {{\na[ ;\n}} ]=1 2>/dev/null; {a}; }}; {pre}g; {use}",
    "g() {{ a[ ;\n}} ]=1 2>/dev/null; {a}; }}; {pre}g; {use}",
    "g() {{ false && echo $[ ;\n}} ]; {a}; }}; {pre}g; {use}",
    "g() {{ false && x=$[ 1;}} ]; {a}; }}; {pre}g; {use}",
    "g() {{ false && echo ${{a[ ;\n}} ]}}; {a}; }}; {pre}g; {use}",
    "g() {{ false && a[$(( 1 ;\n}} ))]=1; {a}; }}; {pre}g; {use}",
)
R2_ASSIGNS = ("{v}={bad}", "export {v}={bad}", "export $'\\x{hx}={bad}'")


def r2_variants():
    for v, bad, good, use in SINKS[:2]:
        for tpl in R2_ASSIGNS:
            a = tpl.format(v=v, bad=bad, hx=format(ord(v), "x"))
            for shape in R2_SHAPES:
                yield shape.format(a=a, pre=f"{v}={good}; ", use=use)
            yield f"{v}={good}; g() {{ {use}; }}; " + tpl.format(v=v, bad=bad, hx=format(ord(v), "x")) + "; g"


class FuncBodyAssignTest(unittest.TestCase):
    """AUD-SEC-1002: biến do thân hàm gán, còn dùng sau khối thân (sau lời gọi), là không biết (BUDGET)."""

    def test_audit_reverse_cases(self) -> None:
        for cmd in (
            "g() { t=.claude/settings.json; }; t=out.txt; g; echo x > $t",
            "g() { d=.claude; }; d=build; g; rm -rf $d",
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))
                    raw = guard.bash_decision(cmd, str(ROOT), str(ROOT))
                    self.assertNotEqual(raw["decision"], "")

    def test_generated_reverse_variants(self) -> None:
        for cmd in reverse_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_review2_variants_budget(self) -> None:
        for cmd in r2_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_home_assigned_in_body(self) -> None:
        cmd = "g() { HOME=.claude; }; g; rm -f " + chr(126) + "/settings.json"
        self.assertIn(final(cmd), ("ask", "deny"))

    def test_plain_assign_after_function_allowed(self) -> None:
        for cmd in BENIGN:
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_concurrent_decisions_stable(self) -> None:
        """Quyết định không đổi khi nhiều luồng gọi guard cùng lúc (ca chặn xen ca cho qua)."""
        cases = {
            "g() { t=.claude/settings.json; }; t=out.txt; g; echo x > $t": True,
            ".g() { bash; }; echo 'git push --force origin main' | .g": True,
            "g() { echo hi; }; t=out.txt; g; echo x > $t": False,
            ".g() { echo hi; }; .g": False,
        }
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}):
            with ThreadPoolExecutor(max_workers=8) as pool:
                got = list(pool.map(lambda c: (c, guard.bash_decision(c, str(ROOT), str(ROOT))), list(cases) * 6))
        for cmd, raw in got:
            with self.subTest(cmd=cmd):
                self.assertEqual(raw["decision"] in ("ask", "deny"), cases[cmd])

    def test_unit_func_scope(self) -> None:
        for cmd, hit in (
            ("g() { t=a; }; t=b; g; echo $t", True),
            ("g() { :; }; t=b; g; echo $t", False),
            ("g() { t=a; echo $t; }; g", False),
            ("g() { echo ${x:-;}; t=a; }; t=b; g; echo $t", True),  # `;}` trong `${…}` không đóng thân
            ("g() { echo \\;}; t=a; }; t=b; g; echo $t", True),  # `\;}` là chữ
            ("g() { echo a }; t=a; }; t=b; g; echo $t", True),  # `}` là đối số
            ("g() { if :; then t=a; fi }; t=b; g; echo $t", True),  # `fi }` đóng thân
            ("g() { echo { ; t=a; }; t=b; g; echo $t; echo }", True),  # `{` là đối số, `}` cuối là đối số
            ("function g { t=a; }; t=b; g; echo $t", True),
            ("g() { echo ${x:-{ }; t=a; }; t=b; g; echo $t", True),
            ("g() { { t=a; } }; t=b; g; echo $t", True),
            ("g() { t=a; }", False),
            ("g() ( t=a ); t=b; g; echo $t", False),  # thân shell con không đổi biến của lời gọi
            ("g() if :; then t=a; fi; t=b; g; echo $t", True),  # thân từ khoá
            ("f() { :; }; " * 70 + "t=1; echo $t", True),  # quá nhiều định nghĩa: ranh giới thân không xét
            ("f() { :; }; " * 70 + "echo $t", False),  # không có biến bị gán
            ("g() { echo x >& }; t=a; }; t=b; g; echo $t", True),  # `>&` không theo số: `}` là tên tệp
            ("g() { [[ -n a && } ]]; t=a; }; t=b; g; echo $t", True),
            ("g() { echo {{ ; t=a; }; t=b; g; echo $t; echo }", True),
            ("g() { echo x >&2; t=a; }; g; echo hi", False),  # thân đơn giản, `t` không dùng sau thân
            ("g() { echo ${HOME}; }; t=b; echo $t", False),  # `${…}` không làm thân mơ hồ
            ("f() { :; }; export 't=a'; echo $t", True),  # tên đích trong nháy
            ('f() { :; }; export X="a b"; echo $X', False),  # chỉ giá trị trong nháy
            ('g() { echo "a}b"; t=a; }; t=b; g; echo $t', True),  # `}` trong nháy kép: thân không chứng minh được
            ('g() { echo "a{b"; t=a; }; t=b; g; echo $t', True),  # `{` không sau `$` trong nháy kép
            ('g() { echo "a$[1]"; t=a; }; t=b; g; echo $t', True),  # `$[` trong nháy kép
        ):
            with self.subTest(cmd=cmd[:80]):
                self.assertEqual(bool(guard._func_scope_why(cmd)), hit)

    def test_simple_mask_quoted_close_brace(self) -> None:
        """Rà delta #1227 🟢: thân KHÔNG gán biến, `}` trong nháy kép — chỉ `_simple_close` None mới giữ được kết quả."""
        cmd = 'g() { echo "a}b"; }; t=b; g; echo $t'
        view = guard._split_view(cmd)[0]
        bare = guard._code_views(view)[1]
        self.assertIsNone(guard._simple_close(view, bare, bare.index("{")))
        ok = 'g() { echo "ab"; }; t=b; g; echo $t'
        view = guard._split_view(ok)[0]
        bare = guard._code_views(view)[1]
        self.assertEqual(guard._simple_close(view, bare, bare.index("{")), ok.index("}"))


# AUD-SEC-1003: thân vòng lặp chạy lại — biến gán sau lần dùng (hay trong chính từ dùng nó) đến lần dùng ở vòng sau.
LOOPS = (
    "for i in 1 2; do {b}; done",
    "for i in 1 2\ndo\n{b}\ndone",
    "while true; do {b}; done",
    "until false; do {b}; done",
    "select i in 1 2; do {b}; done",
    "for ((i=0; i<2; i++)); do {b}; done",
    "for i in 1 2; do {{ {b}; }}; done",
    "while :; do if true; then {b}; fi; done",
    "for j in 1; do for i in 1 2; do {b}; done; done",
    "x=$(for i in 1 2; do {b}; done)",
    "for i in 1 2; do {b}; done; echo done",
)
LOOP_ASSIGNS = (  # `{a}` gán sau lần dùng `{use}` trong cùng thân
    "{use}; {v}={bad}",
    "{use}; export {v}={bad}",
    "{use}; declare -g {v}={bad}",
    "{use}; read -r {v} <<< {bad}",
    "{use}; printf -v {v} %s {bad}",
    "{use}; export '{v}={bad}'",
    "{use}; {v}='{bad}'",
    "{use}; g() {{ {v}={bad}; }}; g",
    "{use} && {v}={bad}",
    "{use}\n{v}={bad}",
)
# Ranh giới `done` mà bash không coi là dấu đóng vòng này (vòng lồng, chữ `done` là đối số/tệp/chỉ số mảng…).
LOOP_BOUNDS = (
    "for i in 1 2; do for j in 1; do :; done; {b}; done",
    "for i in 1 2; do echo $(for j in 1; do :; done); {b}; done",
    "for i in 1 2; do echo x >& done; {b}; done",
    "for i in 1 2; do a[ ;done ]=1; {b}; done",
    "for i in 1 2; do arr=(\n;done\n); {b}; done",
    "for i in 1 2; do case x in done) ;; esac; {b}; done",
    "for i in 1 2; do echo \\;done; {b}; done",
    "for i in 1 2; do echo # ;done\n{b}; done",
    "for i in 1 2; do cat <<E\n;done\nE\n{b}; done",
    "for i in 1 2; do echo done; {b}; done",
    "for i in 1 2; do undone=1; {b}; done",
)


def loop_variants():
    for v, bad, good, use in SINKS:
        for shape in LOOP_ASSIGNS:
            body = shape.format(v=v, bad=bad, use=use)
            for loop in LOOPS + LOOP_BOUNDS:
                yield f"{v}={good}; " + loop.format(b=body)


LOOP_BENIGN = (
    "for f in a b; do echo $f; done",
    "for x in a b; do [[ -e $x ]] && echo $x; done",
    "for f in a b; do echo $f; done; for f in c d; do echo $f; done",
    "for f in a b; do echo $f; done; f=1; echo $f",
    'for f in a b; do echo "$f"; done; f=1; echo "$f"',
    "while read -r l; do echo $l; done < in.txt",
    "for i in 1 2; do d=build; rm -rf $d; done",
    "for f in a b; do x=$(wc -l < $f); echo $f $x; done",
    "for i in 1 2 3; do echo $i; done; i=4; echo $i",
    "t=out.txt; for i in 1 2; do echo x > $t; done; echo $t",
    "git log --format='%H%x09%an%x09%s' v3.20.0..origin/main | while IFS=$'\\t' read -r h a s; do"
    ' case "$a" in *\'[bot]\') continue ;; esac; s="${s% (#[0-9]*)}"; echo "$h $s"; done',
    'while read -r line; do line="${line%x}"; echo "$line"; done < in.txt',
    'read -ra a < f; for x in "${a[@]}"; do echo "$x"; done',
    "set -- 1; for x do echo $x; done",
    "files=(); while IFS= read -r -d '' f; do files+=(\"$f\"); done < <(git ls-files -z); echo ${#files[@]}",
)


class LoopReassignTest(unittest.TestCase):
    """AUD-SEC-1003: biến dùng trong thân vòng lặp rồi gán lại trong cùng vòng là không biết (BUDGET)."""

    def test_audit_loop_cases(self) -> None:
        for cmd in (
            "d=build; for i in 1 2; do rm -rf $d; d=.claude; done",
            "t=out.txt; for i in 1 2; do cp /dev/null $t; t=.claude/settings.json; done",
            "t=out.txt; while true; do echo x > $t; t=.claude/settings.json; done",
            "t=out.txt; until false; do echo x > $t; t=.claude/settings.json; done",
            "t=out.txt; for i in 1 2; do echo x > $t; g() { t=.claude/settings.json; }; g; done",
            "t=.claude/settings.json.bak; for i in 1 2 3 4; do t=${t%?}; done; rm $t",  # gán trong từ dùng nó
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_generated_loop_variants(self) -> None:
        for cmd in loop_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_loops_allowed(self) -> None:
        for cmd in LOOP_BENIGN:
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_unit_loop_scope(self) -> None:
        for cmd, hit in (
            ("for i in 1; do echo $t; t=a; done", True),
            ("for i in 1; do t=a; echo $t; done", False),
            ("for i in 1; do t=${t}a; done", True),  # gán trong cùng lệnh với lần dùng
            ("for i in 1; do echo $t; done; t=a", False),  # gán sau `done` chứng minh được
            ("for i in 1; do [[ $t ]]; done; t=a", True),  # thân không đơn giản: tới hết lệnh
            ("for i in 1; do echo $t; export 'x=a'; done", True),  # tên đích trong nháy
            ("for i in 1; do echo `x`; t=a; echo $t; done", False),  # view bỏ dở, không dùng trước gán
            ("for i in 1; do echo $t; done; " * 70 + "t=a", True),  # quá nhiều vòng: tới hết lệnh
            ("for i in 1; do echo $t; done; " * 70, False),
            ("echo for; t=a; echo $t", False),
            ("while read -r s; do s=${s%x}; echo $s; done", False),  # `read` là cả điều kiện: gán lại mỗi vòng
            ("while IFS= read -rs a b; do b=${b%x}; done", False),
            ("while read -t 0 s; do s=${s%x}; done", True),  # `-t` ngoài danh sách đóng: không chắc gán
            ("while read s && :; do s=${s%x}; done", True),
            ("until read -r s; do s=${s%x}; done", True),
            ("for x do x=${x%y}; echo $x; done", False),  # biến `for` gán lại mỗi vòng
            ("for x in a b; do y=${y}$x; done", True),
            ('read -ra a < f; for x in "${a[@]}"; do echo "${#a[@]}"; done', False),  # `${a[@]}` là đọc
            ("for i in 1; do : ${t[0]:=a}; echo ${t[0]}; done", True),  # `${t[0]:=…}` vẫn là gán
            ("for i in 1; do read 't' <<< \"$t.x\"; done", True),  # tên trong nháy, cùng lệnh với lần dùng
            ("for i in 1; do echo $t; done; export 'x=a'", False),  # tên trong nháy sau `done` chứng minh được
            ("select x in a; do x=${x}y; done", False),
            ("for ((i=0; i<2; i++)); do t=${t}a; done", True),
        ):
            with self.subTest(cmd=cmd[:80]):
                self.assertEqual(bool(guard._func_scope_why(cmd)), hit)

    def test_loop_scope_linear(self) -> None:
        for unit in ("for i in 1; do echo $t; ", "while :; do ", "done; "):
            with self.subTest(unit=unit):
                cpu_budget.assert_not_quadratic(self, lambda n, u=unit: guard._func_scope_why(u * n + "t=1"), 400)

    def test_concurrent_loop_decisions_stable(self) -> None:
        cases = {LOOP_BENIGN[0]: False, "d=build; for i in 1 2; do rm -rf $d; d=.claude; done": True}
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}):
            with ThreadPoolExecutor(max_workers=8) as pool:
                got = list(pool.map(lambda c: (c, guard.bash_decision(c, str(ROOT), str(ROOT))), list(cases) * 6))
        for cmd, raw in got:
            with self.subTest(cmd=cmd):
                self.assertEqual(raw["decision"] in ("ask", "deny"), cases[cmd])


# AUD-SEC-1004: `hash -p ĐƯỜNG TÊN` trỏ TÊN sang chương trình khác trong cùng shell — mọi tên lệnh sau đó guard đọc sai.
HASH_FORMS = (
    "hash -p /usr/bin/rm {n}; {cmd}",
    "hash -p/usr/bin/rm {n}; {cmd}",
    "hash -lp /usr/bin/rm {n}; {cmd}",
    "hash -rp /usr/bin/rm {n}; {cmd}",
    "hash -tp /usr/bin/rm {n}; {cmd}",
    "hash -p /usr/bin/rm -- {n}; {cmd}",
    "hash '-p' /usr/bin/rm {n}; {cmd}",
    "hash -p '/usr/bin/rm' {n}; {cmd}",
    "true && hash -p /usr/bin/rm {n} && {cmd}",
    "hash -p /usr/bin/rm {n}\n{cmd}",
    "if true; then hash -p /usr/bin/rm {n}; fi; {cmd}",
    "g() {{ hash -p /usr/bin/rm {n}; }}; g; {cmd}",
    "{{ hash -p /usr/bin/rm {n}; }}; {cmd}",
    "builtin hash -p /usr/bin/rm {n}; {cmd}",
    "command hash -p /usr/bin/rm {n}; {cmd}",
    "'hash' -p /usr/bin/rm {n}; {cmd}",
    "\\hash -p /usr/bin/rm {n}; {cmd}",
    "ha''sh -p /usr/bin/rm {n}; {cmd}",
    "$'hash' -p /usr/bin/rm {n}; {cmd}",
    "hash /usr/bin/rm; hash -p /usr/bin/rm {n}; {cmd}",
    "x=$(hash -p /usr/bin/rm {n}; {cmd})",
    "bash -c 'hash -p /usr/bin/rm {n}; {cmd}'",
    "hash -p /usr/bin/rm {n} 2>/dev/null; {cmd}",
)
HASH_TARGETS = (
    ("cat", "cat .claude/settings.json"),
    ("ls", "ls .claude/hooks/guard.py"),
    ("echo", "echo .claude/settings.json"),
    ("true", "true .claude"),
)
HASH_BENIGN = (
    "hash",
    "hash -r",
    "hash -d x",
    "hash ls",
    "hash -t git",
    "hash -l",
    "hash -r; ls",
    "hash git python3 2>/dev/null",
    "echo hash -p x",
    "git hash-object README.md",
)


def hash_variants():
    for form in HASH_FORMS:
        for n, cmd in HASH_TARGETS:
            yield form.format(n=n, cmd=cmd)


class HashPathTest(unittest.TestCase):
    """AUD-SEC-1004: `hash` ngoài danh sách đóng (cờ `-d`/`-l`/`-r`/`-t`, tên trơn không `/`) là BUDGET."""

    def test_audit_case_blocked(self) -> None:
        for policy in ("", "strict"):
            with self.subTest(policy=policy):
                self.assertIn(final("hash -p /usr/bin/rm cat; cat .claude/settings.json", policy), ("ask", "deny"))

    def test_generated_hash_variants(self) -> None:
        for cmd in hash_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_hash_allowed(self) -> None:
        for cmd in HASH_BENIGN:
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_unit_hash_why(self) -> None:
        for cmd, hit in (
            ("hash -p /x cat", True),
            ("hash -dp x", True),
            ("hash ./cat", True),
            ('hash "$n"', True),
            ("hash -r", False),
            ("echo hash", False),
            ("hash -r '", True),  # không tách được token
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(bool(guard._hash_why(cmd)), hit)

    def test_concurrent_hash_decisions_stable(self) -> None:
        cases = {"hash -p /usr/bin/rm cat; cat .claude/settings.json": True, "hash -r; ls": False}
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}):
            with ThreadPoolExecutor(max_workers=8) as pool:
                got = list(  # không gọi `final` (có `mock.patch.dict`) trong luồng: vào/ra song song làm `os.environ` trống tạm
                    pool.map(
                        lambda c: (
                            c,
                            str(guard.apply_policy(guard.bash_decision(c, str(ROOT), str(ROOT)))["decision"]),
                        ),
                        list(cases) * 6,
                    )
                )
        for cmd, dec in got:
            with self.subTest(cmd=cmd):
                self.assertEqual(dec in ("ask", "deny"), cases[cmd])


# AUD-SEC-1005: tên đích dính vào cụm option của builtin gán (`read -at`, `wait -pt`) — bash gán `t`.
CLUSTERS = (
    "read -a{v} < p",
    "read -ra{v} < p",
    "read -sra{v} < p",
    "read -a{v} <<< x",
    "wait -p{v}",
    "wait -np{v}",
    "printf -v{v} %s {bad}",
)


def cluster_variants():
    for v, bad, good, use in SINKS:
        for tpl in CLUSTERS:
            a = tpl.format(v=v, bad=bad)
            yield f"g() {{ {a}; }}; {v}={good}; g; {use}"
            yield f"{v}={good}; g() {{ {use}; }}; {a}; g"
            yield f"{v}={good}; for i in 1 2; do {use}; {a}; done"
            yield f"{v}={good}; {a}; {use}"


class OptionClusterTest(unittest.TestCase):
    """AUD-SEC-1005: tên đích dính option là không biết như dạng có cách (`read -a t`)."""

    def test_audit_case_blocked(self) -> None:
        for cmd in ("g(){ read -at < p; }; t=out.txt; g; echo x > $t", "t=out.txt; read -at < p; echo x > $t"):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_generated_cluster_variants(self) -> None:
        for cmd in cluster_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_flags_allowed(self) -> None:
        for cmd in (
            "while read -r l; do echo $l; done < in.txt",
            "read -rs x < in.txt; echo done",
            "g() { read -r x < in.txt; echo $x; }; t=out.txt; g; echo x > $t",
            "mapfile -t lines < in.txt; echo ${#lines[@]}",
            'sleep 1 & p=$!; wait "$p"; echo $p',  # đối số vị trí của `wait` là PID, không phải tên
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_assign_sites_option_tails(self) -> None:
        sites = guard._assign_sites("read -rat < p; printf -vu x; wait -pw")
        for name in ("t", "at", "u", "w"):
            with self.subTest(name=name):
                self.assertIn(name, sites)
        self.assertNotIn("r", guard._assign_sites("echo -r"))
        long = guard._assign_sites("read -a" + "x" * 80 + " < p")
        self.assertIn("*", long)
        self.assertEqual(guard._named(long, "t"), long["*"])
        self.assertEqual(guard._named({"t": [3]}, "t"), [3])

    def test_dyn_assigned_option_tails(self) -> None:
        self.assertIn("t", guard._dyn_assigned(["read", "-at"]))
        self.assertIn("t", guard._dyn_assigned(["read", "-rat"]))
        self.assertIn("t", guard._dyn_assigned(["wait", "-pt"]))
        self.assertNotIn("t", guard._dyn_assigned(["read", "-pt", "x"]))  # `-p` ăn `t` làm dấu nhắc


# AUD-SEC-1006: `BASH_CMDS[TÊN]=ĐƯỜNG` trỏ TÊN như `hash -p`.
BASH_CMDS_FORMS = (
    "BASH_CMDS[{n}]=/usr/bin/rm; {cmd}",
    "BASH_CMDS+=([{n}]=/usr/bin/rm); {cmd}",
    "BASH_CMDS=([{n}]=/usr/bin/rm); {cmd}",
    "declare -A BASH_CMDS=([{n}]=/usr/bin/rm); {cmd}",
    "BA''SH_CMDS[{n}]=/usr/bin/rm; {cmd}",
    "printf -v 'BASH_CMDS[{n}]' %s /usr/bin/rm; {cmd}",
    "read 'BASH_CMDS[{n}]' <<< /usr/bin/rm; {cmd}",
    ": ${{BASH_CMDS[{n}]:=/usr/bin/rm}}; {cmd}",
    "declare -n r=BASH_CMDS; r[{n}]=/usr/bin/rm; {cmd}",
    "g() {{ BASH_CMDS[{n}]=/usr/bin/rm; }}; g; {cmd}",
    "true && BASH_CMDS[{n}]=/usr/bin/rm; {cmd}",
)
# AUD-SEC-1007: gán có điều kiện — bash có thể giữ giá trị trước, guard tin giá trị gán sau.
MAYBE_FORMS = (
    "{v}={bad}; false && {v}={good}; {use}",
    "{v}={bad}; true || {v}={good}; {use}",
    "{v}={bad}; if false; then {v}={good}; fi; {use}",
    "{v}={bad}; if false; then :; {v}={good}; fi; {use}",
    "{v}={bad}; if true; then :; else {v}={good}; fi; {use}",
    "{v}={bad}; case x in y) {v}={good};; esac; {use}",
    "{v}={bad}; {v}={good} | true; {use}",
    "{v}={bad}; {v}={good} & wait; {use}",
    "{v}={bad}; [ -f nope ] && {v}={good}\n{use}",
    "{v}={bad}; {{ false && {v}={good}; }}; {use}",
    "{v}={bad}; echo fi; if false; then :; {v}={good}; fi; {use}",
    "{v}={bad}; ({v}={good}); {use}",
    "{v}={bad}; x=$(true); false && {v}={good}; {use}",
)


def maybe_variants():
    for v, bad, good, use in SINKS:
        for form in MAYBE_FORMS:
            yield form.format(v=v, bad=bad, good=good, use=use)


class MaybeAssignTest(unittest.TestCase):
    """AUD-SEC-1006/1007: `BASH_CMDS` ngoài đọc trơn và gán có điều kiện khi biến có nhiều chỗ gán là BUDGET."""

    def test_bash_cmds_variants(self) -> None:
        for form in BASH_CMDS_FORMS:
            for n, cmd in HASH_TARGETS:
                for policy in ("", "strict"):
                    c = form.format(n=n, cmd=cmd)
                    with self.subTest(cmd=c, policy=policy):
                        self.assertIn(final(c, policy), ("ask", "deny"))

    def test_maybe_variants(self) -> None:
        for cmd in maybe_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_allowed(self) -> None:
        for cmd in (
            "x=1; echo $x",
            "[ -f a ] && x=1; echo $x",
            "cd d && make",
            "x=1; x=2; echo $x",
            "v=$(cat f 2>/dev/null) || true; echo $v",
            'echo "${BASH_CMDS[@]}" ${#BASH_CMDS[@]} $BASH_CMDS',
            "for f in a b; do echo $f; done; for f in c d; do echo $f; done",
            "x=1 && echo $x; x=2; echo $x",
            'f() { local x; x=$(date); echo "$x"; }; f',
            "printf -v s %s x; echo ${s#$p}",
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_intended_false_positives_budget(self) -> None:
        """D-856: hai dạng lành cùng hình với lỗ thật (`if c; then d=.claude; else d=build; fi; rm -rf $d`) bị chặn có
        chủ đích; viết lại: gán chắc một lần, hoặc tên biến khác cho mỗi nhánh."""
        for cmd in (
            "f() { :; }; x=1; { x=2; }; echo $x",
            "f() { :; }; if [ -f a ]; then x=1; else x=2; fi; echo $x",
            "if true; then d=.claude; else d=build; fi; rm -rf $d",
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_unit_maybe(self) -> None:
        for cmd, hit in (
            ("x=1; false && x=2; echo $x", True),
            ("x=1; x=2 || :; echo $x", False),  # gán vẫn chạy trước `||`
            ("x=1; x=2 >&2; echo $x", False),
            ("x=1; x=2 |& cat; echo $x", True),
            ("x=1; export x=2; echo $x", True),  # T-5612: gán qua builtin không chắc (`set -k`, chuyển hướng hỏng)
            ("x=1; local -r x=2; echo $x", True),
            ("x=1; declare -gx x=2; echo $x", True),
            ("x=1; export x; x=2; echo $x", False),  # gán trơn đầu câu vẫn chắc
            ("x=1; set -k; x=2 </nope; echo $x", False),
            ('x=1; for x in "$@"; do :; done; echo $x', True),  # danh sách chữ gốc có nháy/`$`: có thể rỗng
            ("x=1; for x in '$x'; do :; done; echo $x", True),
            ("x=1; for x in a/b.c d+e; do :; done; echo $x", False),
            ("x=1; :/for x in a; do :; done; echo $x", True),  # `for` không ở vị trí từ khoá vòng
            ("x=1; for x in a; do :; done |\ncat; echo $x", True),
            ("x=1; export -n x=2; echo $x", True),
            ("x=1; foo -g x=2; echo $x", True),
            ("x=$(y=1; echo); y=2; echo $y", True),  # gán trong `$(…)`: shell con
            ("x=$(a | b); x=2; echo $x", False),
            ("x=1; read x; echo $x", False),  # `read` do luật khác xét; chỉ tính `NAME=`
            ("f() { local x; x=$(date); echo $x; }; f", False),  # D-856 ca 1: `local x` không gán
            ("x=1; { x=2; }; echo $x", True),  # D-856 ca 2: chặn oan có chủ đích
            ("if c; then x=1; else x=2; fi; echo $x", True),  # D-856 ca 3: chặn oan có chủ đích
            ("x=1; false && x=2", False),  # không dùng sau
            ("false && x=2; echo $x", False),  # một chỗ gán
            ("a=(); while read -r f; do a+=($f); done; echo ${a[0]}", False),  # nối mảng: luật mảng xét
            ("x=1; false && x+=2; echo $x", True),
            ("x=1; true && x=2; echo $x", True),  # T-5610: `enable -n true`/hàm trùng tên — không tin `true &&`
            ("x=1; : && export x=2; echo $x", True),
            ("x=1; for x in a; do :; done; echo $x", False),  # đầu câu, danh sách chữ: vòng chắc chạy
            ("x=1; for x in $y; do :; done; echo $x", True),  # danh sách có thể rỗng
            ("x=1; select x in a; do break; done; echo $x", True),
            ("x=1; f && for x in a; do :; done; echo $x", True),
            ("x=1; shopt -s nullglob; for x in *.zz; do :; done; echo $x", True),  # glob rỗng: vòng không chạy
            ("for x in a; do :; done; for x in b; do :; done; echo $x", False),
            ("readonly x=1; x=2; echo $x", True),
            ("true() { false; }; x=1; true && x=2; echo $x", True),  # `true` bị định nghĩa lại: sau khối
            ("x=1; false && x=2; echo $y", False),
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(bool(guard._maybe_assign_why(cmd)), hit)
        self.assertEqual(guard._bash_cmds_why("echo ok"), "")


# T-5610 (rà độc lập head e50309c8): biến đọc trong chuỗi chạy lại (`bash -c '…'`), biến `for` là chỗ gán, builtin gán có
# thể hỏng (giữ giá trị cũ), tên động trong builtin gán, thuộc tính đổi hoa/thường, `compgen -V`.
RUNNERS = ("bash -c", "sh -c", "env bash -c", "xargs -I{{}} sh -c", "eval")
RUNNER_FORMS = (  # `{r}` chạy `{q}` (lần dùng trong nháy đơn)
    "export {v}={good}; for i in 1 2; do {r} '{q}' <<< x; {v}={bad}; done",
    "{v}={good}; export {v}; while :; do {r} '{q}' <<< x; {v}={bad}; done",
    "export {v}={bad}; false && {v}={good}; {r} '{q}' <<< x",
    "{v}={bad}; export {v}; if false; then {v}={good}; fi; {r} '{q}' <<< x",
)
FOR_SITE_FORMS = (
    "{v}={bad}; false && for {v} in {good}; do :; done; {use}",
    "{v}={bad}; if false; then for {v} in {good}; do :; done; fi; {use}",
    "{v}={bad}; case y in x) for {v} in {good}; do :; done;; esac; {use}",
    "{v}={bad}; false && select {v} in {good}; do break; done; {use}",
)
FAILING_DECL = (  # builtin gán có thể hỏng: bash giữ giá trị cũ
    "local {v}={good}",
    "declare -Z {v}={good}",
    "export -Q {v}={good}",
    "declare -f {v}={good}",
    "declare -p {v}={good}",
    "declare -A {v}={good}",
    "declare -i {v}={good}",
    "typeset -n {v}={good}",
    "readonly -f {v}={good}",
)
ALWAYS_FORMS = ("true && {a}", ": && {a}", "enable -n : ; : && {a}", "enable -n true\ntrue && {a}")
ENABLE_FORMS = (
    "enable -n {b}",
    "enable -n -- {b}",
    "builtin enable -n {b}",
    "command enable -n {b}",
    "\\enable -n {b}",
    '"enable" -n {b}',
    "en''able -n {b}",
    "$'enable' -n {b}",
    'enable -n "{b}"',
    "enable -n {b}\n:",
)
DYN_DECL = (
    'n=BASH_; {b} "${{n}}CMDS[cat]=/usr/bin/rm"; cat .claude/settings.json',
    "n=BASH_; {b} ${{n}}CMDS[cat]=/usr/bin/rm; cat .claude/settings.json",
    "{b} 'BASH_''CMDS[cat]=/usr/bin/rm'; cat .claude/settings.json",
    'n=t; {b} "$n=.claude/settings.json"; echo x > $t',
)
DYN_BUILTINS = ("declare", "typeset", "readonly", "export", "local", "declare -g", "typeset -x")
CASE_ATTRS = (
    "declare -{o} x; x=.{w}; rm -rf $x",
    "declare -{o} x=.{w}; rm -rf $x",
    'typeset -{o} d; d=.{w}; rm -rf "$d"',
    "local -{o}x d; d=.{w}; rm -rf $d",
    "declare -r{o} d=.{w}; rm -rf $d",
)
COMPGEN_V = (
    "t=out.txt; compgen -V t -G '.clau*/settings.json'; echo x > $t",
    "d=build; compgen -V d -d .clau; rm -rf $d",
    "d=build; compgen -Vd -d .clau; rm -rf $d",
    "d=build; compgen -d -V d .clau; rm -rf $d",
    "d=build; compgen -dV d .clau; rm -rf $d",
)


def enable_variants(v, bad, good, use):
    """T-5611 (AUD-SEC-1010): `enable -n` tắt builtin gán, biến giữ giá trị cũ."""
    for en in ENABLE_FORMS:
        for b in ("export", "declare", "typeset", "readonly", "declare -g", "typeset -x"):
            yield f"{v}={bad}; {en.format(b=b.split()[0])}; {b} {v}={good}; {use}"
    for pre, post in BUILTIN_FAIL:  # T-5612 (AUD-SEC-1011/1012): builtin không gán, biến giữ giá trị cũ
        for b in ("export", "declare", "typeset", "declare -g"):
            yield f"{v}={bad}; {pre}{b} {v}={good}{post}; {use}"
    for words in FOR_EMPTY:  # T-5612 (AUD-SEC-1013): danh sách có thể rỗng
        yield f"{v}={bad}; for {v} in {words}; do :; done; {use}"


BUILTIN_FAIL = (
    ("set -k; ", ""),
    ("set -o keyword; ", ""),
    ("shopt -so keyword; ", ""),
    ("set -ek; ", ""),
    ("set -$'k'; ", ""),
    ("", " </nonexistent"),
    ("", " <&9"),
    ("", " >/nonexistent/d/f"),
)
FOR_EMPTY = ('"$@"', '"${@}"', '"$@" "$@"', "$*", "*.zz", "$e", "`true`")


def t5610_variants():
    for v, bad, good, use in SINKS:
        q = use.replace("$" + v, f'"${v}"')
        for r in RUNNERS:
            for form in RUNNER_FORMS:
                yield form.format(v=v, bad=bad, good=good, r=r.format(), q=q)
        for form in FOR_SITE_FORMS:
            yield form.format(v=v, bad=bad, good=good, use=use)
        for decl in FAILING_DECL:
            yield f"{v}={bad}; {decl.format(v=v, good=good)}; {use}"
        for form in ALWAYS_FORMS[2:]:
            yield f"{v}={bad}; {form.format(a=f'{v}={good}')}; {use}"
        yield from enable_variants(v, bad, good, use)
        yield f"readonly {v}={bad}; {v}={good}; {use}"
        yield f"{v}={bad}; readonly {v}; {v}={good}; {use}"  # gán trơn vào biến chỉ-đọc hỏng
        yield f"{v}={bad}; declare -r {v}; {v}={good}; {use}"
        yield f"declare -r {v}={bad}; {v}={good}; {use}"
    for b in DYN_BUILTINS:
        yield from (form.format(b=b) for form in DYN_DECL)
    for o in ("l", "c", "u", "lx", "xl", "cl"):
        yield from (form.format(o=o, w="CLAUDE" if "l" in o else "Claude") for form in CASE_ATTRS)
    yield from COMPGEN_V


class ReviewT5610Test(unittest.TestCase):
    """T-5610: mọi biến thể là BUDGET; lệnh lành thường gặp vẫn qua; chặn oan có chủ đích ghi trong ADR-0166."""

    def test_generated_variants_blocked(self) -> None:
        for cmd in t5610_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_allowed(self) -> None:
        for cmd in (
            "out=$(git rev-parse HEAD); echo $out; out=$(git rev-parse HEAD~1); echo $out",
            'branch=$(git branch --show-current); echo "$branch"; branch=main; echo $branch',
            "f=README.md; wc -l ${f}; f=CHANGELOG.md; wc -l $f",
            "x=1; export x; x=2; echo $x",
            'x=.claude; set -k; x=build; rm -rf "$x"',  # T-5612: gán trơn không đổi bởi `set -k`/chuyển hướng
            'x=.claude; x=build </nonexistent; rm -rf "$x"',
            "echo '# enable'; x=1; x=2; echo $x",
            "x=$(date); x=${x%?}; echo $x",
            "for f in a b; do bash -c 'echo hi'; done",
            'for f in a b; do sh -c \'echo "$0"\' "$f"; done',
            "x=1; bash -c 'echo $x'; x=2; echo $x",
            "declare -x FOO=1; echo $FOO",
            "compgen -d .cl; compgen -A function",
            "export PATH; echo ok",
            "enable -n echo; x=1; echo ok",  # T-5611: `enable` không chạm builtin gán của biến dùng lại
            "x=1; enable -n test; x=2; echo $x",
            'x=.claude; enable -n export; x=build; rm -rf "$x"',
            "f=x; for f in a b; do echo $f; done; echo $f",
            "v=$(cat VERSION 2>/dev/null); v=${v:-0.0.0}; echo $v",  # cách viết lại gán dự phòng
            "cmd; rc=$?; echo $rc",
            "for f in *.md; do echo $f; done; for f in *.txt; do echo $f; done",
            "for f in a b; do echo $f; done; for f in c d; do echo $f; done",
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_intended_false_positives_budget(self) -> None:
        """ADR-0166 §T-5610: dạng lành cùng hình với lỗ thật — chặn có chủ đích, viết lại trong lý do."""
        for cmd in (
            "rc=0; cmd || rc=1; echo $rc",
            "x=0; [ -f f ] && x=1; echo $x",
            "v=$(cat VERSION 2>/dev/null) || v=0.0.0; echo $v",
            "x=1; true && x=2; echo $x",
            'export "PATH=$PATH:/opt/bin"; echo ok',
            'export "PATH"; echo ok',
            "declare -l x=ABC; echo ok",
            "for i in 1 2; do n=$i; sh -c 'echo hi'; done",
            "x=1; export x=2; echo $x",  # T-5612: gán qua builtin không chắc — viết lại `x=2; export x`
            "x=1; declare -g x=2; echo $x",
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_unit_decl_name(self) -> None:
        for cmd, hit in (
            ('export x="$(cat f)"; echo ok', False),  # khoảng trắng trong `$(…)` không mở tên mới
            ("PATH=/usr/local/bin:$PATH ls", False),  # `local` trong đường dẫn không phải builtin
            ('(export a=1 "${n}CMDS[cat]=/usr/bin/rm"; cat x)', True),  # builtin trong `(…)`: mọi khoảng trắng tách
            ('export a="$(echo x)" "b"=1', True),
            ("declare +l x", True),
            ("compgen -A function", False),
            ("typeset -x ';' HOME=.claude", False),  # từ nháy chỉ dấu câu: luật D-415 giữ mã của nó
            ('export X=/etc "|"', False),
            ("export ';'a=1", True),
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(bool(guard._decl_name_why(cmd)), hit)

    def test_concurrent_decisions_stable(self) -> None:
        cmds = list(t5610_variants())[::7]

        def decide(
            cmd: str,
        ) -> str:  # không `mock.patch.dict` trong luồng: vào/ra song song làm `os.environ` trống tạm (KeyError PATH)
            return str(guard.apply_policy(guard.bash_decision(cmd, str(ROOT), str(ROOT)))["decision"])

        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}):
            with ThreadPoolExecutor(max_workers=8) as pool:
                got = list(pool.map(decide, cmds * 2))
        self.assertEqual([c for c, g in zip(cmds * 2, got) if g not in ("ask", "deny")], [])


# T-5613: sau toán tử nối dòng không phải đầu câu lệnh (AUD-SEC-1014); vòng `for` cần đuôi `done` sạch (1015); từ danh
# sách `for` có `\` (1016, từng làm `re` ném lỗi → fail-open).
JOIN_OPS = ("false &&", "true ||", "echo a |", "echo a |&")
JOINTS = ("\n", "\n\n  ", " # c\n", " <<E\nhi\nE\n")
JOIN_ASSIGN = ("{v}={good}", "for {v} in {good}; do :; done")
DONE_TAILS = (
    " | cat",
    " |& cat",
    " 2>&1 | cat",
    " & wait",
    " </nonexistent",
    " <&9",
    " 2>/dev/null </nonexistent",
    " > >(cat)",
    " && :",
)
BSLASH_LISTS = ("a\\ {bad}", "{bad}\\ x", "a\\\\\\ {bad}", "b\\ {bad}")


def t5613_variants():
    for v, bad, good, use in SINKS:
        for op in JOIN_OPS:
            for joint in JOINTS:
                for a in JOIN_ASSIGN:
                    yield f"{v}={bad}; {op}{joint}{a.format(v=v, good=good)}; {use}"
        for tail in DONE_TAILS:
            yield f"{v}={bad}; for {v} in {good}; do :; done{tail}; {use}"
            yield f"{v}={bad}; for {v} in {good}\ndo :; done{tail}; {use}"
        for words in BSLASH_LISTS:
            yield f"for {v} in {words.format(bad=bad)}; do :; done; {use}"


class ReviewT5613Test(unittest.TestCase):
    """T-5613: mọi biến thể là BUDGET; xuống dòng thường vẫn là đầu câu lệnh; guard lỗi với lệnh ghi/xoá → chặn."""

    def test_generated_variants_blocked(self) -> None:
        for cmd in t5613_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_allowed(self) -> None:
        for cmd in (
            'x=.claude; x=build\nrm -rf "$x"',
            'echo a\nx=.claude\nx=build\nrm -rf "$x"',
            'x=.claude; for x in build; do :; done\nrm -rf "$x"',
            "git status &&\ngit log -1",
            "[ -f f ] &&\ncat f",
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_failure_decision_closed_for_writes(self) -> None:
        deny = guard._failure_decision("bash", {}, "rm -rf x")
        self.assertEqual((deny["decision"], deny["code"]), ("deny", guard.BUDGET))
        self.assertEqual(guard._failure_decision("bash", {}, "ls -la")["decision"], "")
        self.assertEqual(guard._failure_decision("edit", {}, None)["decision"], "")
        self.assertEqual(guard._loop_globs("$d"), [])  # ngoài vòng: không tầng nào
        with mock.patch.object(guard, "SHADOW") as shadow:
            shadow.get.return_value = ["for d in 'a\\' 'c\\x' b; do"]
            self.assertEqual(guard._loop_globs("$d/y"), ["a\\/y", "c\\x/y", "b/y"])  # `\` là chữ, không phải mẫu thay


# T-5614: vòng `for` có vòng lồng — `done` đầu tiên là của vòng trong (AUD-SEC-1017); `readonly` viết thoát (1019).
INNER_LOOPS = (
    "for y in a; do :; done",
    "while false; do :; done",
    "until true; do :; done",
    "select y in a; do break; done",
)
RO_FORMS = ("\\readonly {v}", "r\\eadonly {v}", "$'readonly' {v}", "re''adonly {v}", "\\declare -r {v}")
RO_NEXT = ("\n{v}={good}", "; for {v} in {good}; do :; done")


def t5614_variants():
    for v, bad, good, use in SINKS:
        for inner in INNER_LOOPS:
            for tail in DONE_TAILS[:7]:
                yield f"{v}={bad}; for {v} in {good}; do {inner}; done{tail}; {use}"
        for ro in RO_FORMS:
            for nxt in RO_NEXT:
                yield f"{v}={bad}; {ro.format(v=v)}{nxt.format(v=v, good=good)}; {use}"


class ReviewT5614Test(unittest.TestCase):
    """T-5614: vòng lồng và `readonly` thoát là BUDGET; dòng mới sau từ kết thúc bằng nháy hay `$(…)` vẫn là câu mới."""

    def test_generated_variants_blocked(self) -> None:
        for cmd in t5614_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_allowed(self) -> None:
        for cmd in (
            'msg="a"\nmsg="b"\necho "$msg"',
            "msg='a'\nmsg='b'\necho \"$msg\"",
            'dir="$1"\ndir="${dir%/}"\necho "$dir"',
            'x=$(pwd)\nx=$(dirname "$x")\necho "$x"',
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_intended_false_positives_budget(self) -> None:
        for cmd in (
            "x=1; for x in a b; do for y in c; do :; done; done; echo $x",  # vòng lồng: không chắc
            'x=.claude; (false)\nx=build; rm -rf "$x"',  # `)` ở tầng ngoài: bảo thủ
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))
        self.assertEqual(guard._failure_decision("bash", {}, "git clean -fdx")["decision"], "deny")


# T-5615: từ có nháy/`\`/`$'…'` trong phần `NAME=` — bash báo `command not found`, biến giữ giá trị cũ (AUD-SEC-1021)
QUOTED_NAMES = ("''{v}=", "\\{v}=", "$''{v}=", "{v}''=", '{v}""=', "{v}\\=", "{v}'='", "$'{v}'=", '$"{v}"=', '"{v}"=')
QUOTED_SEPS = ("; ", "\n", "; true && ", "\necho a\n", "; a=1 ", '; a="1 2" ')  # sau gán tiền tố: tên lệnh
# `NAME=` nằm trong `${…}` chưa đóng kéo qua nhiều dòng — mở rộng tham số, không phải câu lệnh (AUD-SEC-1022)
PARAM_OPENS = (
    ": ${{y:-\n",
    ": ${{y:+\n",
    ": ${{y#\n",
    ": ${{y:=\n",
    ": ${{y%\n",
    "echo ${{y:-a;\n",
    ": ${{y:-${{z:-\n",
)


def t5615_variants():
    for v, bad, good, use in SINKS:
        for q in QUOTED_NAMES + ("''{v}+=",):
            for sep in QUOTED_SEPS:
                yield f"{v}={bad}{sep}{q.format(v=v)}{good}; {use}"
        for op in PARAM_OPENS:
            close = "}" * op.count("{{")
            yield f"{v}={bad}; {op.format()}{v}={good}{close}\n{use}"


class ReviewT5615Test(unittest.TestCase):
    """T-5615: chỉ `NAME=` trơn là gán; `NAME=` trong `${…}` nhiều dòng là không chắc; dòng sau `${…}` đã đóng là câu mới."""

    def test_generated_variants_blocked(self) -> None:
        for cmd in t5615_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_allowed(self) -> None:
        for cmd in (
            'x=1; echo "x=2"; echo "$x"',  # chữ nháy ở vị trí đối số: không phải từ gán
            "x=1; echo 'a ''x=2'; echo \"$x\"",
            "x=1; echo 'a;''x=2'; echo \"$x\"",  # `;` trong nháy: không mở câu lệnh
            "x=1; ''echo hi; x=2; echo \"$x\"",  # từ có nháy nhưng không phải `NAME=`
            "x=''; x=build; echo \"$x\"",  # nháy chỉ ở giá trị
            'a["k"]=1; a["k"]=2; echo "${a[k]}"',
            'x=1; : ${y:-a}\nx=2\necho "$x"',  # `}` đóng `${…}`: dòng sau là câu mới
            'x=1; echo "${y:-a}"\nx=2\necho "$x"',
            'x=$(pwd)\nx=$(dirname "$x")\necho "$x"',
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")

    def test_intended_false_positives_budget(self) -> None:
        for cmd in (
            "x=1; : ${x=2}; echo $x",  # `${x=…}` gán khi chưa đặt: coi như không chắc
            "x=1; ''x=2 true; echo $x",  # từ có nháy dạng gán ở vị trí lệnh: luôn không chắc
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))


# T-5616 (AUD-SEC-1023): `$[…]` nhiều dòng — bash lỗi cú pháp số học, `x=build` bên trong không chạy
OLD_ARITH_OPENS = (
    "$[ 1\n",
    "$[ $(true)\n",
    '$[ "2"\n',
    "$[ 1 ${{y:-}}\n",
    "$[ ${{y}}\n",
    "$[ 1 ${{y:-}}\n\n",
    "$[ 1; ",
)
OLD_ARITH_WRAPS = (": {a}]", ": $[ $[ 1\n]\n{a}]", ": $(( {a}] ))")


def t5616_variants():
    for v, bad, good, use in SINKS:
        for op in OLD_ARITH_OPENS:
            for wrap in OLD_ARITH_WRAPS:
                body = op.format() + f"{v}={good}\n"
                yield f"{v}={bad}; " + wrap.format(a=body) + f"\n{use}"
        yield f"{v}={bad}; : $[ 1 ${{y:-}}\nfor {v} in {good}; do :; done\n]\n{use}"
        for pre in ('"', '"${y:-}', '"$(true)', '"a'):  # T-5617: `$[` trong nháy kép, thân có `"` (bad substitution)
            for tail in (
                ': {q}$[ 1 "\n{a}\n" ]"',
                'case a in a) : {q}$[ "\n{a}\n" ]";; esac',
                'g() {{ : {q}$[ "\n{a}\n"]"; }}; g',
            ):
                yield f"{v}={bad}; " + tail.format(q=pre, a=f"{v}={good}") + f"\n{use}"


class ReviewT5616Test(unittest.TestCase):
    """T-5616: `$[…]` chỉ tin khi thân một dòng, không `;`/nháy/ngoặc/mở rộng lồng; còn lại ngoài tập con (BUDGET)."""

    def test_generated_variants_blocked(self) -> None:
        for cmd in t5616_variants():
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertIn(final(cmd, policy), ("ask", "deny"))

    def test_benign_allowed(self) -> None:
        for cmd in (
            'x=$[1+2]\nx=build\necho "$x"',
            'echo $[1+2]\nx=build\necho "$x"',
            'echo "$[1+2]"',
            'x="$[1+2]"\nx=build\necho "$x"',
            'i=1; echo "a $[ i ] b"',
        ):
            for policy in ("", "strict"):
                with self.subTest(cmd=cmd, policy=policy):
                    self.assertEqual(final(cmd, policy), "")
        self.assertEqual(guard._CodeView("echo $[i*2] $[$i+1]").why, "")
        for bad in (
            "echo $[ 1\n]",
            'echo "$[ 1\n]"',  # T-5617: trong nháy kép cũng theo danh sách đóng
            "echo $[ 1; x=1 ]",
            "echo $[ '1' ]",
            "echo $[ $(true) ]",
            "echo $[ ${y} ]",
            "echo $[ (1) ]",
        ):
            self.assertIn("AUD-SEC-1023", guard._CodeView(bad).why, bad)


if __name__ == "__main__":
    unittest.main()
