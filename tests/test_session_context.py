"""ADR-0201: `.claude/hooks/session_context.py` gọi trong tiến trình; hành vi qua hook thật ở `test_hooks_session.py`."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".claude" / "hooks"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(HOOKS))
import session_context as sc
from git_fixture import fixture_git, init_git_fixture

TOOL = """import sys
def main():
    word = sys.argv[1]
    if word == "loop":
        print(STATUS)
    elif word == "session-check":
        print("core\\n- luật\\n\\nphiên\\nSC-01 " + sys.stdin.read())
    elif word == "perm-check":
        raise SystemExit(0)
    elif word == "leftovers":
        print("===== Việc còn dở =====\\nluật ghép\\n- PR #1")
    elif word == "hong":
        raise ValueError
    return int(word == "do")
"""


class SessionContextTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(unittest.mock.patch.object(sys, "path", list(sys.path)))
        self.enterContext(unittest.mock.patch.dict(sys.modules))  # `load_tool` thay module `xt`
        env = unittest.mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.root.parent)})
        self.enterContext(env)

    def tool(self, status: str = "verdict: continue", text: str = TOOL) -> str:
        (self.root / "scripts").mkdir(exist_ok=True)
        path = self.root / "scripts" / "xt.py"
        path.write_text(text.replace("STATUS", repr(status)), encoding="utf-8")
        return str(path)

    def test_all_blocks_in_order(self) -> None:
        init_git_fixture(self.root)
        fixture_git(self.root, "checkout", "-q", "-b", "feat/a")
        (self.root / ".autopilot").mkdir()
        (self.root / ".autopilot" / "state.json").write_text("{}")
        (self.root / "PROGRESS.md").write_text("# P\n## Đang làm\n- dở\n## Khác\n- bỏ\n", encoding="utf-8")
        ctx = sc.build(self.root, self.tool(), "nạp")
        order = ["# P", "- dở", "===== Việc còn dở", "- PR #1", "verdict: continue", "Branch: feat/a", "Luật vận hành"]
        order += ["core\n- luật", "phiên\nSC-01 nạp"]
        spots = [ctx.index(part) for part in order]
        self.assertEqual(spots, sorted(spots))
        self.assertNotIn("- bỏ", ctx)

    def test_without_tool_git_or_progress(self) -> None:
        (self.root / ".autopilot").mkdir()
        (self.root / ".autopilot" / "state.json").write_text("{}")
        self.assertEqual(sc.build(self.root, "", "{}"), sc.rules_line(self.root))
        (self.root / ".xtemplates" / "framework").mkdir(parents=True)
        self.assertIn(".xtemplates/framework/11-", sc.rules_line(self.root))

    def test_broken_tool_and_commands_only_drop_their_block(self) -> None:
        for text in ("raise SystemExit(3)", "def main(:", "1 / 0"):
            self.assertIsNone(sc.load_tool(self.tool(text=text)))
        tool = sc.load_tool(self.tool())
        self.assertIsNone(sc.ask(tool, "", "hong"))
        self.assertIsNone(sc.ask(tool, "", "do"))
        self.assertEqual(sc.ask(tool, "", "perm-check"), "")
        with unittest.mock.patch.object(sc, "ask", return_value=None):
            (self.root / ".autopilot").mkdir()
            (self.root / ".autopilot" / "state.json").write_text("{}")
            self.assertIn(sc.UNREADABLE, sc.autopilot_block(self.root, tool))

    def test_status_is_clipped(self) -> None:
        self.assertEqual(sc.clip_status("a\nb"), "a\nb")
        for text, tail in (
            ("x" * 3000, "x…"),
            ("v\n" + "m\n" * 2000 + "cuối", "cuối"),
            ("v" * 2000 + "\n" + "c" * 3000, "c…"),
            ("v" * 3000 + "\nngắn", "\nngắn"),
        ):
            got = sc.clip_status(text)
            self.assertLessEqual(len(got), sc.STATUS_MAX)
            self.assertTrue(got.endswith(tail))

    def test_progress_priorities(self) -> None:
        prog = (
            "# P\n## Đang làm\nlàm\n## Tiếp theo\n" + "k" * 300 + "\n## Quyết định\n" + "q" * 300 + "\n## Bàn giao\nsha"
        )
        self.assertEqual(sc.fit_progress(prog, 2000), prog)
        no_decisions = sc.fit_progress(prog, 450)
        self.assertIn(sc.SKIP, no_decisions)
        self.assertNotIn(sc.CUT, no_decisions)
        shorter = sc.fit_progress(prog, 250)
        self.assertEqual(len(shorter), 250)
        self.assertTrue(shorter.endswith("## Bàn giao\nsha"))
        self.assertTrue(sc.fit_progress(prog, 100).endswith(sc.CUT))  # cắt Tiếp theo vẫn không đủ
        self.assertTrue(sc.fit_progress("# P\n" + "x" * 300, 100).endswith(sc.CUT))  # không có mục Tiếp theo

    def test_leftovers_need_the_heading_and_room(self) -> None:
        block = sc.LEFT_HEAD + "\nluật\n- mục"
        self.assertEqual(sc.with_leftovers("sau", block), block + "\n\nsau")
        self.assertEqual(sc.with_leftovers("sau", "chữ lạ\na\nb"), "sau")
        full = "r" * 4720
        self.assertEqual(sc.with_leftovers(full, block), full)
        rest, long = "r" * 3600, "\n".join([block, *(f"- nhánh {i} " + "x" * 60 for i in range(40))])
        got = sc.with_leftovers(rest, long).removesuffix("\n\n" + rest).split("\n")
        self.assertEqual(got[-1], sc.LEFT_CUT)  # danh sách cụt thì nói là cụt
        self.assertGreater(len(got), 10)
        self.assertLessEqual(len("\n".join(got)) + len(rest) + 2, sc.LIMIT - sc.PROGRESS_PRIORITY_CHARS - 60)

    def test_git_names(self) -> None:
        self.assertEqual(sc.git_block(self.root), "")
        init_git_fixture(self.root)
        self.assertIn(f'"{self.root.name} — <nhánh>"', sc.name_hint(self.root.name, "", False))
        fixture_git(self.root, "remote", "add", "origin", "git@github.com:o/" + "r" * 201 + ".git")
        self.assertIn("r" * 200 + "…", sc.git_block(self.root).replace("Branch: ", "r" * 200 + "…"))
        self.assertIn("lấy tên thật bằng git", sc.git_block(self.root))
        with unittest.mock.patch.object(subprocess, "run", side_effect=OSError):
            self.assertIsNone(sc.git(self.root, "status"))

    def test_main_prints_one_json_line(self) -> None:
        out = io.TextIOWrapper(io.BytesIO())
        stdin = io.TextIOWrapper(io.BytesIO(b"\xff"))
        with (
            unittest.mock.patch.object(sys, "argv", ["x", str(self.root), ""]),
            unittest.mock.patch.object(sys, "stdin", stdin),
            contextlib.redirect_stdout(out),
        ):
            self.assertEqual(sc.main(), 0)
        out.seek(0)
        self.assertEqual(json.loads(out.read())["hookSpecificOutput"]["hookEventName"], "SessionStart")

    @unittest.skipIf(shutil.which("bash") is None, "cần bash")
    def test_hook_falls_back_when_the_module_is_broken(self) -> None:
        hooks = self.root / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        for name in ("session-start.sh", "_lib.sh"):
            shutil.copy(HOOKS / name, hooks / name)
        env = {"PATH": os.environ["PATH"], "HOME": str(self.root), "CLAUDE_PROJECT_DIR": str(self.root)}
        command = ["bash", str(hooks / "session-start.sh")]
        for text in (None, "raise ValueError\n"):
            if text:
                (hooks / "session_context.py").write_text(text, encoding="utf-8")
            done = subprocess.run(command, input="{}", capture_output=True, text=True, env=env, timeout=60, check=True)
            self.assertIn("đọc PROGRESS.md", json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
