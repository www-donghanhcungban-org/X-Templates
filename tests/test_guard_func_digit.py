"""AUD-SEC-1000: tên hàm bash bắt đầu bằng chữ số (`1f() { … }`) hợp lệ với bash nhưng `FUNC_DEF_RE` chỉ nhận chữ cái
hoặc `_` đầu tên nên guard bỏ qua định nghĩa hàm — đường stdin vào hàm chạy trình thông dịch lọt qua.

DENY: dạng có tên hàm bắt đầu bằng chữ số bị chặn như dạng tên chữ cái (ở cả mặc định lẫn strict). ALLOW: hàm lành
tên chữ số vẫn chạy được."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("XT_GUARD_PHASE", "harden")
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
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


if __name__ == "__main__":
    unittest.main()
