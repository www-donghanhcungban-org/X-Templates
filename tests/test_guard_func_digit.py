"""AUD-SEC-1000: tên hàm bash bắt đầu bằng chữ số (`1f() { … }`) hợp lệ với bash nhưng `FUNC_DEF_RE` chỉ nhận chữ cái
hoặc `_` đầu tên nên guard bỏ qua định nghĩa hàm — đường stdin vào hàm chạy trình thông dịch lọt qua.

DENY: dạng có tên hàm bắt đầu bằng chữ số bị chặn như dạng tên chữ cái (ở cả mặc định lẫn strict). ALLOW: hàm lành
tên chữ số vẫn chạy được."""

from __future__ import annotations

import os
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
        cpu_budget.assert_not_quadratic(self, lambda n: guard.FUNC_DEF_RE.search("{" * n + " a[" * n + "x" * n), 20_000)


# AUD-SEC-1002: thân hàm gán biến mà lời gọi làm đổi giá trị biến guard tưởng là chữ cố định.
BODY_ASSIGNS = (  # (gán trong thân, chữ guard tưởng) — `{v}` là tên biến
    "{v}={val}",
    "export {v}={val}",
    "declare -g {v}={val}",
    "read -r {v} <<< {val}",
    "printf -v {v} %s {val}",
    "for {v} in {val}; do :; done",
)
SINKS = (("t", ".claude/settings.json", "out.txt", "echo x > $t"), ("d", ".claude", "build", "rm -rf $d"))
WRAPS = ("{{ {a}; }}", "{{\n{a}\n}}", "if true; then {a}; fi")


def reverse_variants():
    for v, bad, good, use in SINKS:
        for tpl in BODY_ASSIGNS:
            a = tpl.format(v=v, val=bad)
            for wrap in WRAPS:
                body = wrap.format(a=a)
                yield f"g() {body}; {v}={good}; g; {use}"
                yield f"{v}={good}; g() {body}; g; {use}"
                yield f"{v}={good}; function g {{ {a}; }}; g; {use}"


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

    def test_home_assigned_in_body(self) -> None:
        cmd = "g() { HOME=.claude; }; g; rm -f " + chr(126) + "/settings.json"
        self.assertIn(final(cmd), ("ask", "deny"))

    def test_plain_assign_after_function_allowed(self) -> None:
        for cmd in (
            "g() { echo hi; }; t=out.txt; g; echo x > $t",
            "t=out.txt; g() { echo hi; }; g; echo x > $t",
            "g() { local n=1; echo $n; }; g",
        ):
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

    def test_unit_body_assigned(self) -> None:
        live = "g() { t=a; }; t=b; g; echo $t"
        self.assertTrue(guard._body_assigned(live, live, live.index("{")))
        live = "g() { :; }; t=b; g; echo $t"
        self.assertFalse(guard._body_assigned(live, live, live.index("{")))
        live = "g() { t=a; echo $t; }; g"
        self.assertFalse(guard._body_assigned(live, live, live.index("{")))


if __name__ == "__main__":
    unittest.main()
