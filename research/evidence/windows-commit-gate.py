"""HAR-622. Chạy từ gốc kho trong Git Bash bằng Python Windows."""

import ctypes
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.test_hooks_commit_gate import HOOKS, CommitGateWorktreeBase


class WindowsGate(CommitGateWorktreeBase):
    def test_git_bash(self):
        self.assertEqual(sys.platform, "win32")
        short = ctypes.create_unicode_buffer(32768)
        self.assertTrue(ctypes.windll.kernel32.GetShortPathNameW(str(self.proj), short, len(short)))
        roots = {
            "backslash": str(self.proj),
            "slash": self.proj.as_posix(),
            "case": str(self.proj).swapcase(),
        }
        if "~" in short.value:
            roots["short"] = short.value
        else:
            print("Volume chưa cấp tên 8.3 cho fixture", flush=True)
        checkouts = (self.proj, self.inner, self.outer)
        for name, root in roots.items():
            for checkout in checkouts:
                with self.subTest(root=name, checkout=checkout.name):
                    for tree in checkouts:
                        (tree / "gate-ran").unlink(missing_ok=True)
                    payload = {"cwd": str(checkout), "tool_input": {"command": "git commit -m fixture"}}
                    result = subprocess.run(
                        ["bash", (HOOKS / "pre-bash-guard.sh").as_posix()],
                        input=json.dumps(payload),
                        env=dict(os.environ, CLAUDE_PROJECT_DIR=root, XT_MIN_TESTS="0"),
                        cwd=checkout,
                        capture_output=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=120,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual([tree for tree in checkouts if (tree / "gate-ran").exists()], [checkout])
                    self.assertIn("GATE XANH", result.stderr)
                    print(name, checkout.name, "OK", flush=True)


if __name__ == "__main__":
    unittest.main()
