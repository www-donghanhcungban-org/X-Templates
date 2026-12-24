"""Hook vòng đời phiên (SessionStart, Stop, TaskCompleted, progress, triage) và bằng chứng của `guard.py`."""

from __future__ import annotations

import concurrent.futures
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
import unittest.mock as mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/hooks_support.py
from git_fixture import fixture_git, init_git_fixture
from patch_used import patch_used
from hooks_support import HOOKS, ROOT, run_hook


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class SessionStartUtf8Test(unittest.TestCase):
    def test_session_start_utf8_cut_is_valid(self):
        # AUD-HAR-011: head -c từng cắt giữa ký tự UTF-8 tiếng Việt (trần 8192 byte, AUD-HAR-461).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        body = "\n".join(f"- dòng {i}: Đang làm việc dở với tiếng Việt có dấu ạ ễ ữ" for i in range(1200))
        pad = ""
        while (("# PROGRESS" + pad + "\n## Đang làm\n" + body).encode()[8192] & 0xC0) != 0x80:
            pad += "x"  # đặt mốc 8192 byte rơi GIỮA một ký tự nhiều byte
        (tmp / "PROGRESS.md").write_text("# PROGRESS" + pad + "\n## Đang làm\n" + body + "\n", encoding="utf-8")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp))
        r = subprocess.run(
            ["bash", str(HOOKS / "session-start.sh")], input=b"{}", capture_output=True, env=env, timeout=60
        )
        self.assertEqual(r.returncode, 0)
        ctx = json.loads(r.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"]  # strict decode
        # AUD-HAR-461: additionalContext > 10 000 ký tự bị Claude Code thay bằng đường dẫn tệp + 2 000 ký tự đầu;
        # hook hứa ≤ 9 800 (AUD-TEST-145).
        self.assertLessEqual(len(ctx), 9800)
        self.assertIn("Luật vận hành", ctx)
        self.assertIn("Đang làm", ctx)
        self.assertFalse(any("\ud800" <= ch <= "\udfff" or ch == "\ufffd" for ch in ctx), "ký tự UTF-8 bị cắt dở")

    def test_session_start_total_stays_within_hook_cap(self):
        # AUD-HAR-461: PROGRESS đúng trần (thân ASCII, 1 byte/ký tự) cộng khối Git dài vẫn ≤ 10 000 ký tự:
        # vượt thì Claude Code thay cả chuỗi bằng đường dẫn tệp + 2 000 ký tự đầu.
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        init_git_fixture(tmp)
        for i in range(3):
            (tmp / f"f{i}").write_text("x", encoding="utf-8")
            fixture_git(tmp, "add", f"f{i}")
            fixture_git(tmp, "commit", "-q", "-m", f"c{i} " + "dài " * 100)
        head = "# PROGRESS\n## Đang làm\n"
        (tmp / "PROGRESS.md").write_text(head + "a" * (xt.PROGRESS_MAX_CHARS - len(head)) + "\n", encoding="utf-8")
        # Autopilot đang chạy: `loop status` giả in > 2 400 ký tự, verdict ở đầu và checkpoint ở cuối (F1/F2 của review #728).
        (tmp / ".autopilot").mkdir()
        (tmp / ".autopilot" / "state.json").write_text("{}", encoding="utf-8")
        (tmp / "scripts").mkdir()
        lines = ["verdict: continue"] + [f"chờ người: việc {i} " + "đ" * 120 for i in range(30)] + ["checkpoint: CUỐI"]
        (tmp / "scripts" / "xt.py").write_text(
            "def main():\n    print(" + repr("\n".join(lines)) + ")\n    return 0\n", encoding="utf-8"
        )
        ctxs = []
        for lang in ("C", "C.UTF-8"):  # F3: ngân sách không được phụ thuộc locale
            env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp), LC_ALL=lang)
            r = subprocess.run(
                ["bash", str(HOOKS / "session-start.sh")], input=b"{}", capture_output=True, env=env, timeout=60
            )
            self.assertEqual(r.returncode, 0)
            ctxs.append(json.loads(r.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(ctxs[0], ctxs[1])
        ctx = ctxs[0]
        self.assertLessEqual(len(ctx), 9800)
        self.assertIn("===== Git =====", ctx)
        self.assertIn("Luật vận hành", ctx)
        self.assertIn("## Đang làm", ctx)
        self.assertIn("verdict: continue", ctx)
        self.assertIn("checkpoint: CUỐI", ctx)  # F2: đuôi `loop status` còn sau khi cắt giữa
        self.assertIn("đã cắt phần cuối PROGRESS.md", ctx)  # F4: cắt PROGRESS phải có dấu

    def test_session_start_progress_caps_match_progress_check(self):
        # ACC-120-6 (ADR-0125): hai trần ký tự của hook bằng hằng của `progress-check` (một số, hai nơi).
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        hook = (HOOKS / "session-start.sh").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"PROGRESS_LIMIT_CHARS=(\d+)", hook), [str(xt.PROGRESS_MAX_CHARS)])
        self.assertEqual(re.findall(r"PROGRESS_PRIORITY_CHARS=(\d+)", hook), [str(xt.PROGRESS_PRIORITY_MAX_CHARS)])
        self.assertNotIn("PROGRESS_LIMIT=", hook)  # bước cắt byte cũ đã bỏ

    # --- T-5120 / ADR-0125: thứ tự ưu tiên mục khi thiếu chỗ ---------------------------------------------------------

    QD_LINE = "[mục Quyết định không nạp vì thiếu chỗ — đọc PROGRESS.md]"
    CUT = "[đã cắt phần cuối PROGRESS.md — đọc cả tệp]"

    def _git_env(self, tmp: Path, name: int, log: int) -> None:
        """Repo có nhánh và remote `origin` dài `name` ký tự ASCII, 3 commit (log ≈ `log` ký tự sau `utf8_head`)."""
        fixture_git(tmp, "init", "--template=", "-q", "-b", "b" * name)
        for key, value in (("core.hooksPath", os.devnull), ("commit.gpgsign", "false")):
            fixture_git(tmp, "config", key, value)
        fixture_git(tmp, "remote", "add", "origin", f"https://example.invalid/o/{'r' * name}.git")
        for i in range(3):
            (tmp / f"f{i}").write_text("x", encoding="utf-8")
            fixture_git(tmp, "add", f"f{i}")
            fixture_git(tmp, "commit", "-q", "-m", "m" * log)
        (tmp / ".xtemplates" / "framework").mkdir(parents=True)  # dòng luật dài hơn của dự án đích

    def _worst_case(self, tmp: Path) -> None:
        # Ca xấu nhất của SPEC mục 9.1: khối Autopilot 2 400 ký tự, nhánh và repo 200 byte, log 1 200 byte.
        self._git_env(tmp, 200, 2000)
        (tmp / ".autopilot").mkdir()
        (tmp / ".autopilot" / "state.json").write_text("{}", encoding="utf-8")
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "xt.py").write_text(
            "def main():\n    print(" + repr("v" * 12000) + ")\n    return 0\n", encoding="utf-8"
        )

    @staticmethod
    def _priority_size(text: str) -> int:
        # Cùng phép đo của `xt.py progress-check` (ADR-0125): dòng 1 + mỗi mục ưu tiên (tiêu đề + thân) + một xuống dòng.
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        sizes = [len("\n".join([f"## {n}", *b])) + 1 for n, b in xt.progress_sections(text) if n != "Quyết định"]
        return len(text.split("\n", 1)[0]) + 1 + sum(sizes)

    def _progress(self, priority: int, decisions: int) -> tuple[str, dict[str, str]]:
        """PROGRESS tiếng Việt: phần ưu tiên đo đúng `priority` ký tự, thân mục Quyết định `decisions` ký tự."""
        body = {"Đang làm": "- việc dở ệ\n" * 40, "Tiếp theo": "", "Quyết định": "đ" * decisions + "\n"}
        body["Bàn giao phiên"] = "- Commit cuối: `abc1234` · nhánh ữ\n" * 10

        def build() -> str:
            return "# PROGRESS — thử\n" + "".join(f"## {n}\n{b}\n" for n, b in body.items())

        body["Tiếp theo"] = "1. việc kế ạ\n" * 5
        body["Tiếp theo"] += "ễ" * (priority - self._priority_size(build()) - 1) + "\n"
        text = build()
        self.assertEqual(self._priority_size(text), priority)
        return text, {n: f"## {n}\n{b}" for n, b in body.items()}

    def test_session_start_worst_case_keeps_priority_sections(self):
        # ACC-120-1: ca xấu nhất, phần ưu tiên đúng trần, Quyết định 3 000 ký tự → ≤ 10 000, ba mục ưu tiên còn nguyên
        # từng ký tự, mục Quyết định là dòng thay thế, không dấu cắt.
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self._worst_case(tmp)
        text, sec = self._progress(xt.PROGRESS_PRIORITY_MAX_CHARS, 3000)
        (tmp / "PROGRESS.md").write_text(text, encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertLessEqual(len(ctx), 9800)
        block = ctx.split("===== Autopilot =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(len(block), 2400)  # khối Autopilot ở mức tối đa thật
        self.assertIn("r" * 200 + " — " + "b" * 200, ctx)  # dòng gợi ý tên phiên lặp lại repo và nhánh
        for name in ("Đang làm", "Tiếp theo", "Bàn giao phiên"):
            self.assertIn(sec[name], ctx)
        self.assertIn("## Quyết định\n" + self.QD_LINE + "\n## Bàn giao phiên", ctx)
        self.assertNotIn("đđđ", ctx)
        self.assertNotIn(self.CUT, ctx)

    def test_session_start_full_progress_without_autopilot_is_not_cut(self):
        # ACC-120-2: Autopilot tắt, phần Git tham chiếu (nhánh và repo 40 ký tự, log 3 dòng ~300 ký tự), PROGRESS đúng
        # PROGRESS_MAX_CHARS → nạp nguyên, không cắt, không dòng thay thế.
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self._git_env(tmp, 40, 91)
        text, _ = self._progress(xt.PROGRESS_PRIORITY_MAX_CHARS, 0)
        text = text.replace("## Bàn giao phiên", "đ" * (xt.PROGRESS_MAX_CHARS - len(text)) + "\n## Bàn giao phiên")
        text = text.replace("đ\n## Bàn giao phiên", "\n## Bàn giao phiên", 1)
        self.assertEqual(len(text), xt.PROGRESS_MAX_CHARS)
        (tmp / "PROGRESS.md").write_text(text, encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertIn(text.rstrip("\n"), ctx)
        self.assertNotIn(self.QD_LINE, ctx)
        self.assertNotIn(self.CUT, ctx)
        self.assertLessEqual(len(ctx), 9800)

    def test_session_start_priority_overflow_cuts_tail_of_next(self):
        # ACC-120-3: phần ưu tiên vượt trần 500 ký tự (ca xấu nhất) → Đang làm và Bàn giao còn nguyên, Tiếp theo cắt đuôi
        # kèm dấu cắt, mục Quyết định là dòng thay thế, tổng ≤ 10 000.
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self._worst_case(tmp)
        text, sec = self._progress(xt.PROGRESS_PRIORITY_MAX_CHARS + 500, 3000)
        (tmp / "PROGRESS.md").write_text(text, encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertLessEqual(len(ctx), 9800)
        self.assertTrue(ctx.startswith("===== PROGRESS.md (trạng thái phiên trước) =====\n# PROGRESS — thử\n"))
        self.assertIn(sec["Đang làm"], ctx)
        self.assertIn(sec["Bàn giao phiên"], ctx)
        self.assertNotIn(sec["Tiếp theo"], ctx)
        self.assertIn("## Tiếp theo\n1. việc kế ạ\n", ctx)
        self.assertIn("ễ\n" + self.CUT + "\n## Quyết định\n" + self.QD_LINE + "\n## Bàn giao phiên", ctx)
        self.assertEqual(ctx.count(self.CUT), 1)

    def test_session_start_oversized_kept_sections_fall_back_to_tail_cut(self):
        # ADR-0125 bước 3: Đang làm + Bàn giao tự vượt ngân sách (cắt Tiếp theo không đủ) → cắt từ cuối như cũ, một dấu.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        text = "# P\n## Đang làm\n" + "ệ" * 6000 + "\n## Tiếp theo\n- kế\n## Bàn giao phiên\n" + "ữ" * 6000 + "\n"
        (tmp / "PROGRESS.md").write_text(text, encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertLessEqual(len(ctx), 9800)
        self.assertIn("## Tiếp theo\n- kế\n## Bàn giao phiên\n", ctx)
        self.assertEqual(ctx.count(self.CUT), 1)
        self.assertIn("ữ\n" + self.CUT + "\n\n", ctx)

    def test_session_start_huge_decisions_keeps_handover(self):
        # Review #1007 🔴: mục Quyết định 20 000 ký tự (> 35 200 byte) từng bị chặn byte trước bước ưu tiên → mất mục Bàn
        # giao mà không có dấu cắt. Nay bước ghép thấy cả tệp: Quyết định thành dòng trỏ tệp, Bàn giao còn nguyên.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        handover = "## Bàn giao phiên\n- Commit cuối: `abc1234`"
        text = "# P\n## Đang làm\n- dở\n## Tiếp theo\n- kế\n## Quyết định\n" + "đ" * 20000 + "\n" + handover + "\n"
        (tmp / "PROGRESS.md").write_text(text, encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertLessEqual(len(ctx), 9800)
        self.assertIn("## Quyết định\n" + self.QD_LINE + "\n" + handover + "\n\n", ctx)
        self.assertNotIn(self.CUT, ctx)

    def test_session_start_crlf_progress_is_normalised(self):
        # CRLF (soạn trên Windows): hook bỏ "\r" để phép đo khớp `progress-check` (splitlines không đếm "\r").
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PROGRESS.md").write_bytes("# P\r\n## Đang làm\r\n- dở\r\n".encode())
        ctx = self._session_ctx(tmp)
        self.assertIn("# P\n## Đang làm\n- dở\n", ctx)
        self.assertNotIn("\r", ctx)

    def test_session_start_perm_block_only_takes_room_left(self):
        # T-5755: khối Quyền xếp sau PROGRESS, chỉ lấy chỗ còn trong 9 800 theo dòng nguyên vẹn (không lấn ngân sách
        # ADR-0125); ca xấu nhất (`test_session_start_worst_case_keeps_priority_sections`) thì bỏ cả khối.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        rows = ["===== Quyền (perm-check) ====="] + [f"L{i:03d}" + "x" * 95 for i in range(40)]
        (tmp / "scripts").mkdir()
        printed = "\n".join(rows)
        (tmp / "scripts" / "xt.py").write_text(  # chỉ `perm-check` in; `session-check` im (khối phiên có test riêng)
            f"import sys\ndef main():\n    print({printed!r} if 'perm-check' in sys.argv else '')\n    return 0\n",
            encoding="utf-8",
        )
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n" + "a" * 7500 + "\n", encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertLessEqual(len(ctx), 9800)
        self.assertIn("a" * 7500, ctx)  # PROGRESS còn nguyên
        block = ctx.split("\n\n===== Quyền (perm-check) =====\n", 1)[1].split("\n")
        self.assertTrue(0 < len(block) < 27, len(block))  # utf8_head giữ ≤ 27 dòng; chỗ trống chỉ đủ một phần
        self.assertEqual(block, rows[1 : len(block) + 1])  # dòng nguyên vẹn, đúng thứ tự, khối ở cuối
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n" + "a" * 9600 + "\n", encoding="utf-8")
        self.assertNotIn("Quyền", self._session_ctx(tmp))  # PROGRESS cắt đúng trần: không còn chỗ → bỏ cả khối

    def test_session_start_session_block_before_perm_in_room_left(self):
        # T-5757 (SPEC-session-check §2.1): khối Phiên rồi khối Quyền, cả hai sau PROGRESS, chỉ lấy chỗ còn trong 9 800 theo
        # dòng nguyên vẹn; khối Phiên lấy trước nên khối Quyền chỉ còn phần dư (lệch SPEC "lên đầu" có chủ ý — ADR-0125).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        sess = ["===== Session check (`x session-check`) ====="] + [f"S{i:03d}" + "s" * 95 for i in range(17)]
        perm = ["===== Quyền (perm-check) ====="] + [f"P{i:03d}" + "p" * 95 for i in range(8)]
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "xt.py").write_text(
            "import sys\ndef main():\n"
            f"    print({chr(10).join(sess)!r} if 'session-check' in sys.argv else {chr(10).join(perm)!r})\n"
            "    return 0\n",
            encoding="utf-8",
        )
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n" + "a" * 7000 + "\n", encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertLessEqual(len(ctx), 9800)
        self.assertIn("a" * 7000, ctx)
        tail = ctx.split("\n\n" + sess[0] + "\n", 1)[1]
        self.assertTrue(tail.startswith("\n".join(sess[1:]) + "\n\n" + perm[0] + "\n"))  # khối Phiên đủ, đứng trước
        kept = tail.split(perm[0] + "\n", 1)[1].split("\n")
        self.assertTrue(0 < len(kept) < 8, len(kept))  # khối Quyền chỉ còn phần dư
        self.assertEqual(kept, perm[1 : len(kept) + 1])

    def _session_ctx(self, tmp: Path) -> str:
        # AUD-TEST-147: GIT_CEILING_DIRECTORIES chặn git tìm repo ở thư mục cha của TMPDIR (khối Git dài làm ctx chạm trần).
        r = subprocess.run(
            ["bash", str(HOOKS / "session-start.sh")],
            input=b"{}",
            capture_output=True,
            env=dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp), GIT_CEILING_DIRECTORIES=str(tmp.parent)),
            timeout=60,
        )
        self.assertEqual(r.returncode, 0)
        return json.loads(r.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"]

    def test_session_start_marks_8kb_cut_without_autopilot(self):
        # AUD-HAR-471: PROGRESS vượt ngân sách (12 000 ký tự, không mục Tiếp theo) bị cắt phải có dấu (ADR-0125 bước 3).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n" + "word " * 2400 + "\n", encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertIn("đã cắt phần cuối PROGRESS.md", ctx)
        self.assertLessEqual(len(ctx), 9800)

    def test_session_start_keeps_head_of_long_checkpoint_line(self):
        # AUD-HAR-471: dòng cuối của `loop status` dài hơn phần còn lại thì giữ phần đầu của nó, không mất cả dòng.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / ".autopilot").mkdir()
        (tmp / ".autopilot" / "state.json").write_text("{}", encoding="utf-8")
        (tmp / "scripts").mkdir()
        lines = ["verdict: continue"] + [f"chờ người: việc {i}" for i in range(12)] + ["checkpoint: ĐẦU " + "x" * 3000]
        (
            tmp / "scripts" / "xt.py"
        ).write_text(  # chỉ `loop status` in: khối session-check/perm-check (T-5757) không chép lại
            "import sys\ndef main():\n    print(" + repr("\n".join(lines)) + " if 'loop' in sys.argv else '')\n"
            "    return 0\n",
            encoding="utf-8",
        )
        ctx = self._session_ctx(tmp)
        self.assertIn("verdict: continue", ctx)
        self.assertIn("checkpoint: ĐẦU", ctx)
        self.assertNotIn("x" * 2400, ctx)

    def _autopilot_ctx(self, tmp: Path, lines: list[str]) -> str:
        (tmp / ".autopilot").mkdir()
        (tmp / ".autopilot" / "state.json").write_text("{}", encoding="utf-8")
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "xt.py").write_text(
            "def main():\n    print(" + repr("\n".join(lines)) + ")\n    return 0\n", encoding="utf-8"
        )
        return self._session_ctx(tmp)

    def test_session_start_long_first_line_keeps_checkpoint_and_progress(self):
        # AUD-HAR-473: dòng đầu của `loop status` (verdict + lý do dán nguyên văn) không có trần độ dài; khối Autopilot
        # phải vẫn ≤ 2 400, còn dòng checkpoint, PROGRESS và tổng ≤ 9 800.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n- việc dở\n", encoding="utf-8")
        lines = ["verdict: blocked — " + "x" * 9000, "  · checkpoint trước nén: đang ở T-1"]
        ctx = self._autopilot_ctx(tmp, lines)
        block = ctx.split("===== Autopilot =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertLessEqual(len(block), 2400)
        self.assertIn("verdict: blocked", block)
        # AUD-TEST-147: dấu cắt giữa cũng chứa "…" nên phải kiểm riêng dòng đầu của khối.
        self.assertTrue(block.split("\n", 1)[0].endswith("…"))
        self.assertIn("đang ở T-1", ctx)
        self.assertIn("## Đang làm", ctx)
        self.assertLessEqual(len(ctx), 9800)

    def test_session_start_single_long_line_is_cut_with_marker(self):
        # AUD-HAR-473: vòng bị chặn với lý do dài và không có dòng phụ — `loop status` chỉ một dòng; cắt đúng trần,
        # có "…", không in dấu "đã cắt giữa" (không có đoạn giữa) và không lặp lại dòng.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n- việc dở\n", encoding="utf-8")
        ctx = self._autopilot_ctx(tmp, ["verdict: blocked — " + "x" * 12000])
        block = ctx.split("===== Autopilot =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(len(block), 2400)
        self.assertTrue(block.endswith("…"))
        self.assertNotIn("đã cắt giữa", block)
        self.assertIn("## Đang làm", ctx)
        self.assertLessEqual(len(ctx), 9800)

    def test_session_start_many_deferred_lines_keep_checkpoint(self):
        # AUD-HAR-473, AUD-DOC-330: 16 việc chờ người (lý do 140 ký tự) gộp thành một dòng verdict hơn 2 400 ký tự — vượt
        # trần 1 200 của dòng đầu. Dòng dựng đúng định dạng `loop status` thật (`xt.py` `_with_pending_human`, `verdict: …`).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n- việc dở\n", encoding="utf-8")
        items = "; ".join(f"T-{i:02d} (" + "đ" * 140 + ")" for i in range(16))
        first = f"verdict: done-pending-human — mọi việc tự làm được đã xong; chờ người 16 việc: {items}"
        self.assertGreater(len(first), 2400)
        ctx = self._autopilot_ctx(tmp, [first, "  · checkpoint trước nén: đang ở T-9"])
        self.assertIn("đang ở T-9", ctx)
        self.assertIn("## Đang làm", ctx)
        self.assertLessEqual(len(ctx), 9800)

    def test_session_start_checkpoint_head_survives_medium_pending_lines(self):
        # AUD-TEST-146: kịch bản AUD-HAR-471 đúng nghĩa — 12 dòng chờ người ~118 ký tự đẩy đầu dòng checkpoint ra ngoài
        # nửa sau; cắt giữa (hook cũ) làm mất `đang ở T-4120`.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        lines = ["verdict: continue"] + [f"chờ người: việc {i} " + "đ" * 100 for i in range(12)]
        lines.append("  · checkpoint trước nén: đang ở T-4120 " + "y" * 4000)
        ctx = self._autopilot_ctx(tmp, lines)
        block = ctx.split("===== Autopilot =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertIn("đang ở T-4120", block)
        self.assertTrue(block.endswith("…"))  # đuôi dòng checkpoint bị cắt phải có dấu
        self.assertLessEqual(len(block), 2400)

    def test_session_start_last_line_that_fits_exactly_is_not_cut(self):
        # AUD-HAR-475: dòng cuối dài đúng phần còn lại (2 400 − dòng đầu − dấu cắt) vừa khít, không bị cắt oan một ký tự.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        mark = "\n[… đã cắt giữa …]\n"
        last = "b" * (2400 - len("v") - len(mark))
        ctx = self._autopilot_ctx(tmp, ["v", "m" * 100, last])
        block = ctx.split("===== Autopilot =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(block, "v" + mark + last)

    def test_session_start_extra_tail_lines_count_their_newline(self):
        # AUD-TEST-148: các dòng nối thêm phía trước dòng cuối phải tính ký tự xuống dòng giữa chúng. Với dòng đầu `v`,
        # dòng giữa 100 ký tự, dòng 2 379 ký tự rồi dòng `c`: đuôi chỉ còn vừa `c` (hai dòng đuôi sẽ dài 2 401).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        mark = "\n[… đã cắt giữa …]\n"
        ctx = self._autopilot_ctx(tmp, ["v", "m" * 100, "b" * 2379, "c"])
        block = ctx.split("===== Autopilot =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(block, "v" + mark + "c")

    def test_session_start_loads_progress_above_old_byte_cap_whole(self):
        # AUD-TEST-146 thay bởi ADR-0125: PROGRESS 8 500 B không autopilot — tổng còn dưới ngân sách; hook không còn
        # bước cắt 8 KB nên nạp nguyên, không dấu cắt.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n" + "word " * 1700 + "\n", encoding="utf-8")
        ctx = self._session_ctx(tmp)
        self.assertIn("word " * 1699 + "word", ctx)
        self.assertNotIn("đã cắt phần cuối PROGRESS.md", ctx)
        self.assertLess(len(ctx), 9800)

    def test_session_start_long_branch_is_marked_and_not_hinted(self):
        # AUD-HAR-471: nhánh dài hơn 200 byte bị cắt có "…" và không gợi ý tên phiên bằng tên đã cắt.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        init_git_fixture(tmp)
        fixture_git(tmp, "checkout", "-q", "-b", "x" * 240)
        ctx = self._session_ctx(tmp)
        self.assertIn("x" * 200 + "…", ctx)
        self.assertNotIn("x" * 201, ctx)
        self.assertNotIn("đặt ngay nếu phiên chưa mang tên này", ctx)

    def test_session_start_reads_nfd_progress_sections(self):
        # PROGRESS.md dạng NFD (macOS): awk so byte nên từng chỉ còn dòng tiêu đề, mất cả 4 mục.
        import unicodedata

        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        text = "# PROGRESS\n## Đang làm\n- việc A\n## Bàn giao phiên\n- SHA abc\n## Ghi chú\n- bỏ qua\n"
        (tmp / "PROGRESS.md").write_text(unicodedata.normalize("NFD", text), encoding="utf-8")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp))
        r = subprocess.run(
            ["bash", str(HOOKS / "session-start.sh")], input="{}", capture_output=True, text=True, env=env
        )
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("## Đang làm\n- việc A", ctx)
        self.assertIn("- SHA abc", ctx)
        self.assertNotIn("bỏ qua", ctx)


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class StopAndSessionTest(unittest.TestCase):
    def test_stop_guard_inactive_allows_stop(self):
        # Dự án tạm chưa `loop init` — không dùng ROOT, vì autopilot có thể đang bật trên chính repo này.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "xt.py", tmp / "scripts" / "xt.py")
        code, out, _ = run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)
        self.assertEqual((code, out.strip()), (0, ""))

    def test_stop_guard_blocks_when_loop_active(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "scripts").mkdir()
        for module in (
            "xt.py",
            "xt_merge_queue.py",
            "xt_merge_intent.py",
            "xt_merge_actor.py",
            "xt_automode.py",
            "xt_review_ceiling.py",
            "xt_slice.py",
        ):
            shutil.copy(ROOT / "scripts" / module, tmp / "scripts" / module)
        (tmp / "docs" / "autopilot").mkdir(parents=True)
        (tmp / "docs" / "autopilot" / "PLAN.md").write_text("- [ ] `T-001` việc — Gate: `true`\n", encoding="utf-8")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp))
        subprocess.run(
            [sys.executable, str(tmp / "scripts" / "xt.py"), "loop", "init"], check=True, env=env, capture_output=True
        )
        code, out, _ = run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_stop_hint_next_step(self):
        """T-3550 (ADR-0052 §5): vòng kết thúc (done) → Stop hook cho dừng kèm `systemMessage` gợi ý bước kế từ
        `next-step` (mục tiêu theo `delivery_phase`); không `decision`, không ghi gì thêm. Lỗi tính gợi ý → cho dừng im."""
        cases = (("build", "build-until-clean"), ("harden", "harden-to-signoff"), ("", "harden-to-signoff"))
        for phase, objective in cases:  # vắng `delivery_phase` = harden như mọi nơi (review #326)
            with self.subTest(phase):
                tmp = self.project_with_loop(f"delivery_phase: {phase}\n" if phase else "")
                env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp))
                cmd = [
                    sys.executable,
                    str(tmp / "scripts" / "xt.py"),
                    "loop",
                    "record",
                    "--task",
                    "T-001",
                    "--",
                    "true",
                ]
                subprocess.run(cmd, check=True, env=env, capture_output=True)  # khớp Gate → tick, đợt done
                code, out, _ = run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)
                data = json.loads(out)
                self.assertEqual((code, sorted(data)), (0, ["systemMessage"]))
                self.assertIn(f"[autopilot] vòng đã dừng — bước kế ({objective}): ", data["systemMessage"])
                self.assertIn(f"loop next-step --objective {objective} --prs <JSON pr next>", data["systemMessage"])
                st = json.loads((tmp / ".autopilot" / "state.json").read_text(encoding="utf-8"))
                self.assertEqual((st["active"], st["final_verdict"]["verdict"]), (False, "done"))
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        err = io.StringIO()
        with (
            patch_used(xt, "next_step_facts", side_effect=OSError("hỏng")),
            contextlib.redirect_stderr(err),
        ):
            self.assertEqual(xt.stop_hint(tmp), "")
        self.assertIn("không tính được gợi ý next-step: OSError: hỏng", err.getvalue())

    def test_stop_hint_stage_one_is_build(self):
        """Review #338: `delivery_phase: harden` (preset safe) ở giai đoạn 1 — vòng là build tới trình MVP, gợi ý Stop hook
        dùng `build-until-clean` để khoá `/complete` không che lý do dừng thật (`loop block`, hết ngân sách)."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        step = {"action": "blocked", "reason": "cần chủ dự án"}
        cases = (({"stage": 1}, "build-until-clean"), ({"stage": 2}, "harden-to-signoff"), (None, "harden-to-signoff"))
        for led, objective in (*cases, (xt.StageError("hỏng"), "harden-to-signoff")):
            with (
                self.subTest(objective=objective, led=led),
                patch_used(xt, "_xt_keys", return_value={"delivery_phase": "harden"}),
                patch_used(xt, "read_stage", side_effect=[led]),
                patch_used(xt, "read_state", return_value={}),
                patch_used(xt, "next_step_facts") as facts,
                patch_used(xt, "next_step", return_value=step),
            ):
                self.assertIn(f"({objective}): blocked — cần chủ dự án", xt.stop_hint(ROOT))
                self.assertEqual(facts.call_args.args[-1], objective)
        err = io.StringIO()
        with (  # lỗi đọc ngoài StageError (sổ, xt.yaml không UTF-8): gợi ý trống, một dòng stderr (review #338/#340)
            patch_used(xt, "_xt_keys", side_effect=UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid")),
            contextlib.redirect_stderr(err),
        ):
            self.assertEqual(xt.stop_hint(ROOT), "")
        self.assertIn("UnicodeDecodeError", err.getvalue())

    def project_with_loop(self, xt_yaml: str = "") -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "scripts").mkdir()
        for module in (
            "xt.py",
            "xt_merge_queue.py",
            "xt_merge_intent.py",
            "xt_merge_actor.py",
            "xt_automode.py",
            "xt_review_ceiling.py",
            "xt_slice.py",
        ):
            shutil.copy(ROOT / "scripts" / module, tmp / "scripts" / module)
        (tmp / "docs" / "autopilot").mkdir(parents=True)
        (tmp / "docs" / "autopilot" / "PLAN.md").write_text("- [ ] `T-001` việc — Gate: `true`\n", encoding="utf-8")
        if xt_yaml:
            (tmp / "xt.yaml").write_text(xt_yaml, encoding="utf-8")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp))
        cmd = [sys.executable, str(tmp / "scripts" / "xt.py"), "loop", "init", "--single-session"]
        subprocess.run(cmd, check=True, env=env, capture_output=True)
        return tmp

    def test_pre_compact_checkpoint_reaches_session_start_after_compact(self):
        # ADR-0009: PreCompact ghi vị trí; SessionStart(compact) nạp lại qua `loop status`. Không bao giờ chặn nén.
        tmp = self.project_with_loop()
        code, out, err = run_hook("pre-compact.sh", {"hook_event_name": "PreCompact", "trigger": "auto"}, tmp)
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn('"decision"', out)  # stdout = chỉ dẫn tóm tắt (T-5040), không bao giờ chặn nén
        st = json.loads((tmp / ".autopilot" / "state.json").read_text(encoding="utf-8"))
        self.assertEqual((st["checkpoint"]["trigger"], st["checkpoint"]["task"]), ("auto", "T-001"))
        code, out, _ = run_hook("session-start.sh", {"hook_event_name": "SessionStart", "source": "compact"}, tmp)
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("checkpoint trước nén", ctx)
        self.assertIn("chế độ một phiên", ctx)

    def test_stop_hook_session_bound_session_start_warns_after_clear(self):
        # T-2522: /clear đổi CLAUDE_CODE_SESSION_ID → SessionStart phải nhắc `loop attach`, không để vòng dừng im lặng.
        tmp = self.project_with_loop()
        sf = tmp / ".autopilot" / "state.json"
        st = json.loads(sf.read_text(encoding="utf-8"))
        sf.write_text(json.dumps({**st, "session_id": "aaaa-cu"}), encoding="utf-8")

        def ctx(sid: str) -> str:
            code, out, _ = run_hook("session-start.sh", {"source": "clear"}, tmp, {"CLAUDE_CODE_SESSION_ID": sid})
            self.assertEqual(code, 0)
            return json.loads(out)["hookSpecificOutput"]["additionalContext"]

        self.assertIn("vòng gắn phiên khác", ctx("bbbb-moi"))
        self.assertIn("loop attach", ctx("bbbb-moi"))
        self.assertNotIn("vòng gắn phiên khác", ctx("aaaa-cu"))

    def test_pre_compact_never_blocks_when_xt_breaks(self):
        tmp = self.project_with_loop()
        (tmp / "scripts" / "xt.py").write_text('import sys\nprint(\'{"decision": "block"}\')\nsys.exit(2)\n')
        code, out, _ = run_hook("pre-compact.sh", {"trigger": "manual"}, tmp)
        self.assertEqual((code, out), (0, ""))

    def test_pre_compact_fail_open_when_state_lock_unusable(self):
        # T-3559: checkpoint ghi qua `update_state`; khoá không dùng được → không chặn compaction, state giữ nguyên,
        # một dòng `hook-checkpoint.log` (stderr của hook bị bỏ).
        tmp = self.project_with_loop()
        lock = tmp / ".autopilot" / "state.lock"
        lock.unlink()
        lock.mkdir()  # mở khoá lỗi I/O (EISDIR)
        sf = tmp / ".autopilot" / "state.json"
        before = sf.read_text(encoding="utf-8")
        code, out, _ = run_hook("pre-compact.sh", {"hook_event_name": "PreCompact", "trigger": "auto"}, tmp)
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(sf.read_text(encoding="utf-8"), before)
        log = (tmp / ".autopilot" / "hook-checkpoint.log").read_text(encoding="utf-8")
        self.assertIn("bỏ checkpoint: IsADirectoryError", log)

    def test_pre_compact_checkpoint_bumps_rev(self):
        tmp = self.project_with_loop()
        sf = tmp / ".autopilot" / "state.json"
        rev = json.loads(sf.read_text(encoding="utf-8"))["rev"]
        code, out, _ = run_hook("pre-compact.sh", {"trigger": "manual"}, tmp)
        self.assertEqual(code, 0)
        self.assertNotIn('"decision"', out)  # stdout là chỉ dẫn tóm tắt, không bao giờ chặn nén
        st = json.loads(sf.read_text(encoding="utf-8"))
        self.assertEqual((st["rev"], st["checkpoint"]["trigger"]), (rev + 1, "manual"))

    def assert_stop_fails_open(self, tmp: Path, why: str) -> None:
        """Còn việc (T-001 mở) nhưng không ghi được state → Stop hook cho dừng (exit 0, không `block`), không đổi state,
        ghi một dòng `hook-stop.log` (ADR-0052 §2, T-3538)."""
        sf = tmp / ".autopilot" / "state.json"
        before = sf.read_text(encoding="utf-8")
        code, out, _ = run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(sf.read_text(encoding="utf-8"), before)
        self.assertIn(f"cho dừng, không ghi state: {why}", (tmp / ".autopilot" / "hook-stop.log").read_text("utf-8"))

    def test_stop_hook_fail_open_when_state_lock_unusable(self):
        tmp = self.project_with_loop()
        lock = tmp / ".autopilot" / "state.lock"
        lock.unlink()  # `loop init` đã tạo file khoá (ghi qua `update_state`, T-3559)
        lock.mkdir()  # mở khoá lỗi I/O (EISDIR)
        self.assert_stop_fails_open(tmp, "IsADirectoryError")

    def test_stop_hook_fail_open_when_state_lock_busy(self):
        # Tiến trình khác giữ khoá suốt: hook chờ hết timeout (5 s) rồi cho dừng — không kẹt phiên.
        tmp = self.project_with_loop()
        holder = (
            "import fcntl, os, sys\nfd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o600)\n"
            "fcntl.flock(fd, fcntl.LOCK_EX)\nprint('held', flush=True)\nsys.stdin.read()\n"
        )
        lock = tmp / ".autopilot" / "state.lock"
        p = subprocess.Popen([sys.executable, "-c", holder, str(lock)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.addCleanup(p.wait, 30)
        self.addCleanup(p.stdin.close)
        self.addCleanup(p.stdout.close)
        self.assertEqual(p.stdout.readline().strip(), b"held")
        self.assert_stop_fails_open(tmp, "StateLockTimeout")

    def test_session_start_outputs_context(self):
        code, out, _ = run_hook("session-start.sh", {"hook_event_name": "SessionStart"})
        self.assertEqual(code, 0)
        j = json.loads(out)
        self.assertEqual(j["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("AGENTS.md", j["hookSpecificOutput"]["additionalContext"])
        self.assertLess(len(j["hookSpecificOutput"]["additionalContext"].encode()), 12_000)

    def test_session_start_suggests_session_name(self):
        # LOOP-HARNESS-028: "<Tên repo> — <tên nhánh>"; repo lấy từ remote origin, không có thì tên thư mục.
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        git = ["git", "-C", str(tmp), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
        for args in (["init", "-q", "-b", "main"], ["commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run([*git, *args], check=True, capture_output=True)

        def ctx() -> str:
            code, out, _ = run_hook("session-start.sh", {"hook_event_name": "SessionStart"}, tmp)
            self.assertEqual(code, 0)
            return json.loads(out)["hookSpecificOutput"]["additionalContext"]

        self.assertIn(f'Tên phiên: "{tmp.name} — <nhánh>" — tạo nhánh làm việc', ctx())
        subprocess.run([*git, "checkout", "-q", "-b", "feat/dat-ten-phien"], check=True)
        subprocess.run([*git, "remote", "add", "origin", "https://github.com/o/My-Repo.git/"], check=True)
        self.assertIn('Tên phiên: "My-Repo — feat/dat-ten-phien" — đặt ngay', ctx())
        subprocess.run([*git, "remote", "set-url", "origin", "git@github.com:o/other"], check=True)
        self.assertIn('Tên phiên: "other — feat/dat-ten-phien"', ctx())

    def test_session_start_perm_block(self):
        # T-5755 (SPEC-perm-check §3.1): SessionStart in dòng lệch của kiểm quyền cục bộ (payload ở stdin), ≤ 900 ký tự;
        # không lệch → không có khối; dự án đích trỏ `.xtemplates/scripts/xt.py`. HOME tạm: không đọc ~/.claude thật.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / ".claude").mkdir()
        shutil.copy(ROOT / ".claude" / "settings.json", tmp / ".claude" / "settings.json")
        (tmp / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        home = {"HOME": str(tmp)}

        def ctx(mode: str) -> str:
            code, out, _ = run_hook(
                "session-start.sh", {"hook_event_name": "SessionStart", "permission_mode": mode}, tmp, home
            )
            self.assertEqual(code, 0)
            return json.loads(out)["hookSpecificOutput"]["additionalContext"]

        self.assertNotIn("===== Quyền (perm-check) =====", ctx("auto"))
        (tmp / ".claude" / "settings.json").write_text('{"permissions": {"defaultMode": "auto"}}', encoding="utf-8")
        text = ctx("default")
        block = text.split("===== Quyền (perm-check) =====\n", 1)[1].split("\n\n", 1)[0]
        self.assertIn("PC-01 WARN [H]: chế độ default", block)
        self.assertIn("PC-02 FAIL [A]:", block)
        self.assertIn("`python3 scripts/xt.py perm-check --fix-plan`", block)
        self.assertNotIn("PC-03", block)  # kiểm gọi mạng không chạy ở SessionStart
        self.assertLessEqual(len(block) + len("===== Quyền (perm-check) =====\n"), 900)
        self.assertIn("Luật vận hành", text)
        (tmp / "scripts").unlink()
        (tmp / ".xtemplates").mkdir()
        (tmp / ".xtemplates" / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        self.assertIn("`python3 .xtemplates/scripts/xt.py perm-check --fix-plan`", ctx("default"))

    def test_session_start_session_check_block(self):
        # T-5757 (SPEC-session-check §2.1): SessionStart in dòng lệch của session-check (payload ở stdin): WARN trước UNK,
        # không dòng OK, ≤ 1 800 ký tự; dự án đích trỏ `.xtemplates/scripts/xt.py`. HOME tạm: không đọc ~/.claude thật.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / ".claude").mkdir()
        shutil.copy(ROOT / ".claude" / "settings.json", tmp / ".claude" / "settings.json")
        (tmp / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        head = "===== Session check (`python3 scripts/xt.py session-check`) =====\n"

        def ctx(payload: dict) -> str:
            code, out, _ = run_hook(
                "session-start.sh", {"hook_event_name": "SessionStart", **payload}, tmp, {"HOME": str(tmp)}
            )
            self.assertEqual(code, 0)
            return json.loads(out)["hookSpecificOutput"]["additionalContext"]

        block = ctx({"permission_mode": "default"}).split(head, 1)[1].split("\n\n", 1)[0]
        self.assertTrue(block.startswith("SC-03 WARN [H] chế độ default"), block)
        self.assertIn("SC-01 UNK [H] payload không có model", block)
        self.assertNotIn(" OK ", block)
        self.assertLessEqual(len(head) + len(block), 1800)
        (tmp / "scripts").unlink()
        (tmp / ".xtemplates").mkdir()
        (tmp / ".xtemplates" / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        self.assertIn("`python3 .xtemplates/scripts/xt.py session-check`", ctx({}))

    def test_stop_guard_nudges_when_loop_ended_with_work_left(self):
        # SC-S08/SC-S09/SC-S10 (SPEC-session-check §2.5, T-5759, D-898): vòng đã kết thúc `done` mà PLAN có thêm task
        # `[ ]`. Chuỗi thật của Claude Code: mỗi lượt người dùng là Stop `false` (hook chặn) rồi Stop `true` (cho dừng,
        # không đếm). Chặn ≤ 3 lượt không có `loop record`, lượt 4 báo một lần, sau đó im; không bao giờ ghi `deferred`.
        # Vòng kết thúc `stopped` → cho dừng; xt.py hỏng → cho dừng (fail-open). Vòng đang bật giữ hành vi cũ (test khác).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        (tmp / "docs" / "autopilot").mkdir(parents=True)
        (tmp / "docs" / "autopilot" / "PLAN.md").write_text("- [ ] `T-001` việc — Gate: `true`\n", encoding="utf-8")
        (tmp / ".autopilot").mkdir()
        sf = tmp / ".autopilot" / "state.json"
        ended = {"active": False, "plan": "docs/autopilot/PLAN.md", "final_verdict": {"verdict": "done", "reason": "x"}}
        sf.write_text(json.dumps(ended), encoding="utf-8")
        self.assertEqual(run_hook("stop-guard.sh", {"stop_hook_active": True}, tmp)[:2], (0, ""))
        for n in (1, 2, 3):
            code, out, _ = run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)
            self.assertEqual((code, json.loads(out)["decision"]), (0, "block"))
            self.assertIn(f"Nhắc lượt {n}/3", json.loads(out)["reason"])
            self.assertEqual(run_hook("stop-guard.sh", {"stop_hook_active": True}, tmp)[:2], (0, ""))  # cùng chuỗi
        code, out, _ = run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)
        self.assertEqual((code, sorted(json.loads(out))), (0, ["systemMessage"]))  # báo ngừng nhắc, cho dừng
        for _ in range(2):  # các lượt sau: im, cho dừng
            self.assertEqual(run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)[:2], (0, ""))
        self.assertNotIn("deferred", json.loads(sf.read_text(encoding="utf-8")))
        sf.write_text(json.dumps({**ended, "final_verdict": {"verdict": "stopped", "reason": "người dừng"}}), "utf-8")
        self.assertEqual(run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)[:2], (0, ""))
        sf.write_text(json.dumps(ended), encoding="utf-8")
        (tmp / "scripts").unlink()
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "xt.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        self.assertEqual(run_hook("stop-guard.sh", {"stop_hook_active": False}, tmp)[:2], (0, ""))

    def test_session_start_core_rules_after_compact(self):
        # SC-S06 (SPEC-session-check §2.3, T-5758): `source: compact` → khối Luật lõi có trong additionalContext, đứng trước
        # khối Phiên, dòng lấy từ `core_rules` của hồ sơ; python3 hỏng → hook vẫn exit 0, không khối (fail-open).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / ".claude").mkdir()
        shutil.copy(ROOT / ".claude" / "settings.json", tmp / ".claude" / "settings.json")
        (tmp / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        rules = json.loads((ROOT / "framework/templates/harness/session-profile.json").read_text("utf-8"))["core_rules"]
        payload = {"hook_event_name": "SessionStart", "source": "compact", "permission_mode": "default"}
        code, out, _ = run_hook("session-start.sh", payload, tmp, {"HOME": str(tmp)})
        self.assertEqual(code, 0)
        text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(text), 9800)
        core = text.split("===== Luật lõi (merge_autonomy ", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(core.split("\n")[1:], [f"- {r}" for r in rules])
        self.assertLess(text.index("===== Luật lõi"), text.index("===== Session check"))
        self.assertNotIn("SC-08", text)  # settings của khung gọi session-start.sh mọi nguồn: SC-08 OK, không in
        (tmp / "PROGRESS.md").write_text("# PROGRESS\n## Đang làm\n" + "a" * 9600 + "\n", encoding="utf-8")
        code, out, _ = run_hook("session-start.sh", payload, tmp, {"HOME": str(tmp)})
        text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(text), 9800)
        self.assertNotIn("Luật lõi", text)  # PROGRESS chạm trần: không còn chỗ → bỏ cả khối (ADR-0125, D-896)
        (tmp / "PROGRESS.md").unlink()
        (tmp / "scripts").unlink()
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "xt.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        code, out, _ = run_hook("session-start.sh", payload, tmp, {"HOME": str(tmp)})
        self.assertEqual(code, 0)
        self.assertNotIn("Luật lõi", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_session_start_multibyte_blocks_keep_whole_lines(self):
        # D-898 (h): khối Luật lõi (≤ 1 200 ký tự) và khối Phiên (≤ 1 800) nhiều chữ 3 byte vượt lưới byte cũ 5 400 → dòng
        # cuối khối Phiên bị cắt giữa chừng. Mỗi dòng trong ngữ cảnh phải là dòng nguyên của `session-check --hook`.
        # (e): hồ sơ riêng sai → một dòng báo, không im lặng.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / ".claude").mkdir()
        shutil.copy(ROOT / ".claude" / "settings.json", tmp / ".claude" / "settings.json")
        (tmp / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
        git = ["git", "-C", str(tmp), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "init", "-q", "-b", "x"], check=True, capture_output=True)
        doc = json.loads((ROOT / "framework/templates/harness/session-profile.json").read_text("utf-8"))
        doc.update(core_rules=["ễ" * 140] * 8, name_pattern="ễ" * 300 + " {repo} {branch}")
        (tmp / ".claude" / "session-profile.json").write_text(json.dumps(doc), encoding="utf-8")
        payload = {"hook_event_name": "SessionStart", "permission_mode": "default", "session_title": "y"}
        env = {"HOME": str(tmp), "CLAUDE_PROJECT_DIR": str(tmp)}
        full = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt.py"), "session-check", "--hook"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=tmp,
            env={**os.environ, **env},
            check=True,
        ).stdout
        self.assertGreater(len(full.encode("utf-8")), 5400)  # ca tái hiện: vượt lưới byte cũ
        code, out, _ = run_hook("session-start.sh", payload, tmp, {"HOME": str(tmp)})
        self.assertEqual(code, 0)
        text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        sess = text.split("===== Session check", 1)[1].split("\n\n", 1)[0]
        whole = set(full.splitlines())
        for line in sess.splitlines()[1:]:
            self.assertIn(line, whole)
        self.assertIn("SC-01 UNK", sess)  # dòng cuối (UNK) còn nguyên
        doc["extra"] = 1
        (tmp / ".claude" / "session-profile.json").write_text(json.dumps(doc), encoding="utf-8")
        code, out, _ = run_hook("session-start.sh", payload, tmp, {"HOME": str(tmp)})
        text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("session-profile.json sai → chạy `python3 scripts/xt.py session-check`", text)
        self.assertNotIn("Luật lõi", text)

    def test_auto_format_noop(self):
        code, out, _ = run_hook("auto-format.sh", {"tool_input": {"file_path": str(ROOT / "README.md")}})
        self.assertEqual((code, out.strip()), (0, ""))


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class EvidenceHooksBase(unittest.TestCase):
    """AUTO-02 (T-1514, D-068): TaskCompleted đòi bằng chứng xanh cho `T-NNN` trong subject khi vòng đang bật;
    SubagentStop chặn báo cáo executor thiếu lệnh + exit code; guard PreToolUse `onFailure: block` (LOOP-DESIGN-010).
    Lớp gốc dùng chung, không có test: ca chia ở `EvidenceHooksTest`, `TaskCompletedHookPassTest`,
    `EvidenceHooksStopInstallTest` để lớp nặng nhất không chặn shard CI."""

    PLAN = "- [ ] `T-001` việc một — Gate: `true`\n- [ ] `T-002` việc hai — Gate: `test -f ok.txt`\n"

    def project(self, init: bool = True) -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "xt.py", tmp / "scripts" / "xt.py")
        (tmp / "docs" / "autopilot").mkdir(parents=True)
        (tmp / "docs" / "autopilot" / "PLAN.md").write_text(self.PLAN, encoding="utf-8")
        if init:
            self.xt(tmp, "loop", "init", "--single-session")
        return tmp

    def xt(self, base: Path, *args: str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(base))
        cmd = [sys.executable, str(base / "scripts" / "xt.py"), *args]
        return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)

    def completed(self, base: Path, subject: object) -> tuple[int, str, str]:
        payload = {"hook_event_name": "TaskCompleted", "task_id": "1", "task_subject": subject}
        return run_hook("task-completed.sh", payload, base)


class EvidenceHooksTest(EvidenceHooksBase):
    """TaskCompleted chặn tới khi có bằng chứng xanh đúng Gate (cả id ngoài PLAN)."""

    def test_task_completed_hook_blocks_until_green_evidence(self):
        base = self.project()
        code, out, err = self.completed(base, "Làm T-001 và T-002")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("TaskCompleted bị chặn (AUTO-02)", err)
        self.assertIn("T-001 đã tick nhưng chưa có bằng chứng xanh", err)
        self.assertIn("T-002", err)
        self.assertEqual(self.xt(base, "loop", "record", "--task", "T-001", "--", "true").returncode, 0)
        code, _, err = self.completed(base, "Làm T-001 và T-002")
        self.assertEqual(code, 2)
        self.assertNotIn("task T-001", err)
        self.assertIn("T-002", err)
        self.assertEqual(self.completed(base, "Xong T-001"), (0, "", ""))
        # Bằng chứng đỏ, hoặc chạy lệnh khác Gate trong PLAN → vẫn chặn (cùng `_verdict_task` của Stop hook).
        self.assertNotEqual(self.xt(base, "loop", "record", "--task", "T-002", "--", "test -f ok.txt").returncode, 0)
        code, _, err = self.completed(base, "T-002")
        self.assertEqual(code, 2)
        self.assertIn("T-002", err)
        (base / "ok.txt").write_text("x\n", encoding="utf-8")
        self.assertEqual(self.xt(base, "loop", "record", "--task", "T-002", "--", "true").returncode, 0)
        code, _, err = self.completed(base, "T-002")
        self.assertEqual(code, 2)
        self.assertIn("bằng chứng chạy lệnh khác", err)
        self.assertEqual(self.xt(base, "loop", "record", "--task", "T-002", "--", "test -f ok.txt").returncode, 0)
        self.assertEqual(self.completed(base, "T-001, T-002 xong")[0], 0)

    def test_task_completed_hook_id_outside_plan_needs_green_evidence(self):
        base = self.project()
        code, _, err = self.completed(base, "Phụ T-0999")
        self.assertEqual(code, 2)
        self.assertIn("T-0999 chưa có bằng chứng xanh", err)
        self.assertEqual(self.xt(base, "loop", "record", "--task", "T-0999", "--", "true").returncode, 0)
        self.assertEqual(self.completed(base, "Phụ T-0999")[0], 0)


class TaskCompletedHookPassTest(EvidenceHooksBase):
    """TaskCompleted cho qua khi vòng tắt, không có id task, hoặc hook hỏng (fail-open)."""

    def test_task_completed_hook_passes_when_inactive_or_no_task_id(self):
        base = self.project(init=False)  # chưa `loop init`: không phải vòng autopilot → không chặn
        self.assertEqual(self.completed(base, "Làm T-001"), (0, "", ""))
        base = self.project()
        for subject in ("Đọc tài liệu", "", None, 7, "AT-001x", "T-01"):
            self.assertEqual(self.completed(base, subject), (0, "", ""), subject)
        self.assertEqual(self.xt(base, "loop", "stop").returncode, 0)
        self.assertEqual(self.completed(base, "Làm T-001"), (0, "", ""))

    def test_task_completed_hook_fail_open(self):
        base = self.project()
        for payload in ("", "not json {", "[1, 2]", json.dumps({"subject": 5})):
            self.assertEqual(run_hook("task-completed.sh", payload, base), (0, "", ""), payload)
        # Khoá cũ `subject` (không có `task_subject`) vẫn được đọc.
        self.assertEqual(run_hook("task-completed.sh", {"subject": "T-001"}, base)[0], 2)
        (base / "scripts" / "xt.py").write_text("raise SystemExit(3)\n", encoding="utf-8")  # xt.py hỏng
        self.assertEqual(self.completed(base, "T-001"), (0, "", ""))
        (base / "scripts" / "xt.py").unlink()  # thiếu xt.py
        self.assertEqual(self.completed(base, "T-001"), (0, "", ""))


class EvidenceHooksStopInstallTest(EvidenceHooksBase):
    """SubagentStop đòi lệnh + exit code trong báo cáo executor; hook đăng ký và được `install.py` chép."""

    def stop(self, payload: dict | str) -> tuple[int, str]:
        code, out, _ = run_hook("subagent-stop.sh", payload)
        return code, out

    def test_subagent_stop_hook_blocks_executor_without_exit_code(self):
        for agent in ("executor", "executor-deep", "xtemplates:executor"):
            code, out = self.stop({"agent_type": agent, "last_assistant_message": "Đã sửa xong, test xanh."})
            self.assertEqual(code, 0)
            d = json.loads(out)
            self.assertEqual(d["decision"], "block")
            self.assertIn("lệnh + exit code", d["reason"])

    def test_subagent_stop_hook_allows_report_with_exit_code(self):
        for msg in (
            "`python3 -m unittest` → exit 0",
            "Lệnh: make test (exit code: 1)",
            "ruff check — Exit Code 0",
            "`bash -n x.sh` rc=0",
            "pytest exit_code=2",
            "gate: exit status 0",
            "unittest: mã thoát 0",
        ):
            self.assertEqual(self.stop({"agent_type": "executor", "last_assistant_message": msg}), (0, ""), msg)

    def test_subagent_stop_hook_ignores_other_agents_and_second_stop(self):
        msg = "Đã sửa xong."
        for payload in (
            {"agent_type": "reviewer", "last_assistant_message": msg},
            {"agent_type": "researcher", "last_assistant_message": msg},
            {"last_assistant_message": msg},
            {"agent_type": "executor", "last_assistant_message": msg, "stop_hook_active": True},  # chặn một lần
            {"agent_type": "executor", "last_assistant_message": "   "},  # không có báo cáo, không transcript
            {"agent_type": "executor", "agent_transcript_path": "/khong/co.jsonl"},
            "",
            "not json {",
            "[1]",
        ):
            self.assertEqual(self.stop(payload), (0, ""), payload)

    def test_subagent_stop_hook_reads_last_assistant_turn_from_transcript(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        tr = tmp / "agent.jsonl"

        def turn(text: str) -> str:
            return json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})

        lines = [
            turn("Chạy `true` → exit 0"),
            "rác {",
            json.dumps({"type": "user", "message": {"content": "exit 0"}}),
            json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash"}]}}),
            json.dumps({"type": "assistant", "message": "lạ"}),
            json.dumps([1]),
            turn("Báo cáo: đã sửa, mọi thứ xanh."),
        ]
        tr.write_text("\n".join(lines) + "\n", encoding="utf-8")
        payload = {"agent_type": "executor", "agent_transcript_path": str(tr)}
        self.assertEqual(json.loads(self.stop(payload)[1])["decision"], "block")
        tr.write_text("\n".join([*lines, turn("Lệnh `make` exit 0")]) + "\n", encoding="utf-8")
        self.assertEqual(self.stop(payload), (0, ""))
        tr.write_text("\n".join(lines[1:6]) + "\n", encoding="utf-8")  # không có lượt chữ nào → không chặn
        self.assertEqual(self.stop(payload), (0, ""))

    def handback_env(self) -> tuple[dict, Path]:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        return {"TMPDIR": str(tmp)}, tmp / f"xt-handback-{os.getuid()}"

    @staticmethod
    def handback(env: dict, agent_id: object = "a1", message: object = "x", **extra) -> tuple[int, str]:
        payload = {
            "session_id": "s1",
            "agent_id": agent_id,
            "agent_type": "executor",
            "tool_name": "SubagentHandback",
            "tool_input": {"message": message},
            **extra,
        }
        code, out, _ = run_hook("subagent-handback.sh", payload, extra_env=env)
        return code, out

    def stop_env(self, env: dict, **payload) -> tuple[int, str]:
        code, out, _ = run_hook("subagent-stop.sh", {"session_id": "s1", "agent_id": "a1", **payload}, extra_env=env)
        return code, out

    def test_subagent_stop_prefers_handback_report_over_closing_text(self):
        """T-5262: ở Auto báo cáo là `SubagentHandback.tool_input.message`; `last_assistant_message` chỉ là lời kết."""
        env, base = self.handback_env()
        self.assertEqual(self.handback(env, message="`make test` → exit 0"), (0, ""))
        self.assertEqual(len(list(base.glob("*.json"))), 1)
        self.assertEqual(base.stat().st_mode & 0o777, 0o700)
        self.assertEqual(next(base.glob("*.json")).stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.stop_env(env, agent_type="executor", last_assistant_message="Đã nộp báo cáo."), (0, ""))
        self.assertEqual(list(base.iterdir()), [])  # đọc xong xoá
        # Hand-back thiếu exit code thì chặn dù lời kết có exit code.
        self.assertEqual(self.handback(env, message="Đã sửa xong, test xanh."), (0, ""))
        code, out = self.stop_env(env, agent_type="executor-deep", last_assistant_message="xong, exit 0")
        self.assertEqual((code, json.loads(out)["decision"]), (0, "block"))
        self.assertEqual(list(base.iterdir()), [])

    def test_subagent_stop_without_handback_falls_back_to_last_message(self):
        env, base = self.handback_env()
        code, out = self.stop_env(env, agent_type="executor", last_assistant_message="Đã sửa xong.")
        self.assertEqual(json.loads(out)["decision"], "block")
        self.assertEqual(self.stop_env(env, agent_type="executor", last_assistant_message="`true` exit 0"), (0, ""))
        # Hand-back của phiên khác hoặc agent khác không dùng nhầm.
        self.assertEqual(self.handback(env, agent_id="a2", message="exit 0"), (0, ""))
        self.assertEqual(
            json.loads(self.stop_env(env, agent_type="executor", last_assistant_message="xong")[1])["decision"], "block"
        )
        self.assertEqual(len(list(base.glob("*.json"))), 1)
        # Tệp hỏng: không dùng, vẫn xoá, rơi về `last_assistant_message`.
        self.assertEqual(self.handback(env, message="exit 0"), (0, ""))
        mine = set(base.glob("*.json"))
        for f in mine:
            f.write_text("rác {", encoding="utf-8")
        code, out = self.stop_env(env, agent_type="executor", last_assistant_message="xong")
        self.assertEqual(json.loads(out)["decision"], "block")
        self.assertEqual(len(list(base.glob("*.json"))), 1)  # còn tệp của a2

    def test_subagent_stop_handback_keeps_block_once_and_ignores_others(self):
        env, base = self.handback_env()
        self.assertEqual(self.handback(env, message="xong"), (0, ""))
        self.assertEqual(self.stop_env(env, agent_type="executor", stop_hook_active=True), (0, ""))  # chặn một lần
        self.assertFalse(list(base.glob("*.json")))  # lượt thứ hai vẫn dọn tệp
        for kwargs in (
            {"agent_type": "reviewer"},
            {"tool_name": "Bash"},
            {"agent_id": ""},
            {"agent_id": 3},
            {"message": "   "},
            {"message": ["exit 0"]},
            {"tool_input": "exit 0"},
        ):
            agent_id = kwargs.pop("agent_id", "a1")
            message = kwargs.pop("message", "xong")
            self.assertEqual(self.handback(env, agent_id, message, **kwargs), (0, ""), kwargs)
        self.assertFalse(base.exists() and list(base.glob("*.json")))
        for payload in ("", "not json {", "[1]"):
            self.assertEqual(run_hook("subagent-handback.sh", payload, extra_env=env)[:2], (0, ""), payload)

    def test_subagent_handback_refuses_unsafe_dir(self):
        env, base = self.handback_env()
        base.mkdir(mode=0o755)
        base.chmod(0o755)  # quyền rộng: không ghi, không đọc
        self.assertEqual(self.handback(env, message="exit 0"), (0, ""))
        self.assertEqual(list(base.iterdir()), [])
        (base / "x.json").write_text("{}", encoding="utf-8")
        code, out = self.stop_env(env, agent_type="executor", last_assistant_message="xong")
        self.assertEqual(json.loads(out)["decision"], "block")
        shutil.rmtree(base)
        other = base.parent / "khac"
        other.mkdir(mode=0o700)
        base.symlink_to(other)  # symlink: bỏ qua
        self.assertEqual(self.handback(env, message="exit 0"), (0, ""))
        self.assertEqual(list(other.iterdir()), [])
        code, out = self.stop_env(env, agent_type="executor", last_assistant_message="xong")
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_subagent_handback_concurrent_agents_keep_separate_reports(self):
        env, base = self.handback_env()
        ids = [f"a{i}" for i in range(8)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            got = list(pool.map(lambda a: self.handback(env, a, f"{a}: `true` exit 0"), ids))
        self.assertEqual(got, [(0, "")] * len(ids))
        self.assertEqual(len(list(base.glob("*.json"))), len(ids))
        self.assertFalse(list(base.glob(".tmp-*")))
        for a in ids:
            code, out, _ = run_hook(
                "subagent-stop.sh",
                {"session_id": "s1", "agent_id": a, "agent_type": "executor", "last_assistant_message": "xong"},
                extra_env=env,
            )
            self.assertEqual((code, out), (0, ""), a)
        self.assertEqual(list(base.iterdir()), [])

    # T-5277: hình transcript thật của subagent (đọc 2026-12-06): việc giao tiếp sau hand-back và thông báo nền đều là lượt
    # `user` có `isMeta`; lần chạy sau nhận ra qua lời gọi tool của assistant đứng sau lời gọi `SubagentHandback`.
    COORD = "The coordinator sent a message while you were working:\nSửa thêm mục 🔴."
    NOTICE = "[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated background-task event."
    FRESH = "Đã sửa, test xanh."  # báo cáo lưu THIẾU exit code: dùng nó thì chặn, bỏ nó thì rơi về lời kết có exit 0
    EXIT_OK = "`true` → exit 0"

    @staticmethod
    def iso(offset: float) -> str:
        t = time.time() + offset
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + f".{int(t * 1000) % 1000:03d}Z"

    @staticmethod
    def user(content: object, ts: object = None, **extra) -> str:
        return json.dumps({"type": "user", "timestamp": ts, "message": {"content": content}, **extra})

    @staticmethod
    def call(tid: object, name: str = "SubagentHandback", ts: object = None) -> str:
        part = {"type": "tool_use", "name": name, "id": tid}
        return json.dumps({"type": "assistant", "timestamp": ts, "message": {"content": [part]}})

    def result(self, tid: str) -> str:
        return self.user([{"type": "tool_result", "tool_use_id": tid}], self.iso(0))

    @staticmethod
    def said(text: str) -> str:
        return json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})

    def first_run(self, tid: str = "toolu_A") -> list[str]:
        return [
            self.user("Làm T-1", self.iso(-3600)),
            self.call("toolu_r", "Read", self.iso(-3500)),
            self.result("toolu_r"),
            self.call(tid, ts=self.iso(-60)),
            self.result(tid),
        ]

    def stop_with(self, env: dict, tr: object, last: str) -> str | None:
        """Quyết định của SubagentStop: "block", None (cho dừng); hook crash/im lặng cũng là None."""
        code, out = self.stop_env(
            env, agent_type="executor", last_assistant_message=last, agent_transcript_path=str(tr)
        )
        self.assertEqual(code, 0)
        return json.loads(out)["decision"] if out else None

    def test_subagent_stop_ignores_stale_handback_from_previous_run(self):
        """T-5277: bản lưu của lần chạy trước cùng `agent_id` (SubagentStop không chạy để dọn, rồi resume) không được dùng:
        báo cáo cũ có exit 0, lần sau kết bằng lời thiếu exit code → phải chặn."""
        env, base = self.handback_env()
        tr = base.parent / "agent.jsonl"
        resumed = [
            *self.first_run(),
            self.user(self.COORD, self.iso(-30), isMeta=True),
            self.call("toolu_b", "Bash", self.iso(-20)),
            self.result("toolu_b"),
            self.said("Đã sửa thêm."),
        ]
        cases = {
            "coordinator rồi Bash": resumed,
            "hand-back sau mang id khác": [*self.first_run(), self.call("toolu_B"), self.result("toolu_B")],
            "byte lạ chỉ hỏng dòng của nó": ["\udcff{", *resumed],
        }
        for title, lines in cases.items():
            self.assertEqual(self.handback(env, message=self.EXIT_OK, tool_use_id="toolu_A"), (0, ""))
            tr.write_text("\n".join(lines) + "\n", encoding="utf-8", errors="surrogateescape")
            self.assertEqual(self.stop_with(env, tr, "Đã sửa thêm, xanh."), "block", title)
            self.assertFalse(list(base.glob("*.json")), title)  # bản cũ vẫn bị dọn
        # Bản lưu không có `tool_use_id`: lời gọi tool mang giờ sau `saved_at` (cả giờ không múi, hiểu là UTC).
        naive = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() + 1800))
        for ts, tz in ((self.iso(1800), "UTC"), (naive, "Asia/Ho_Chi_Minh"), (naive, "America/Los_Angeles")):
            self.assertEqual(self.handback(env, message=self.EXIT_OK), (0, ""))
            tr.write_text("\n".join([*self.first_run(), self.call("toolu_b", "Bash", ts)]) + "\n", encoding="utf-8")
            self.assertEqual(self.stop_with({**env, "TZ": tz}, tr, "xong"), "block", (ts, tz))
        # `tool_use_id` rỗng trong bản lưu coi như không có id: rơi về so giờ.
        self.assertEqual(self.handback(env, message="x"), (0, ""))
        rec = {"message": self.EXIT_OK, "saved_at": time.time(), "tool_use_id": ""}
        next(base.glob("*.json")).write_text(json.dumps(rec), encoding="utf-8")
        self.assertEqual(self.stop_with(env, tr, "xong"), "block")

    def test_subagent_stop_keeps_fresh_handback(self):
        """Đối chứng: bản lưu của chính lần này vẫn được dùng — báo cáo lưu thiếu exit code nên phải chặn dù lời kết có
        exit 0 (hook crash hay bỏ oan bản lưu đều cho kết quả khác)."""
        env, base = self.handback_env()
        tr = base.parent / "agent.jsonl"
        noise = [
            "rác {",
            "[1]",
            "null",
            "5",
            json.dumps({"type": "assistant", "message": "lạ"}),
            json.dumps({"type": "assistant", "message": {"content": "chữ"}}),
            json.dumps({"type": "assistant", "message": {"content": ["x", {"type": "text", "text": "y"}]}}),
        ]
        fresh = [
            *self.first_run("toolu_B"),
            *noise,
            self.user(self.NOTICE, self.iso(30), isMeta=True),
            self.user(self.COORD, self.iso(40)),
            self.said("Đã nộp báo cáo."),
        ]
        cases = {
            "thông báo nền sau hand-back": fresh,
            "lời gọi chưa ghi kịp vào transcript": [*self.first_run("toolu_A")[:3], *noise],
            "id cũ có rồi nhưng id mới chưa ghi kịp": [*self.first_run("toolu_A"), self.call("toolu_b", "Bash")],
        }
        for title, lines in cases.items():
            tr.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.assertEqual(self.handback(env, message=self.FRESH, tool_use_id="toolu_B"), (0, ""))
            self.assertEqual(self.stop_with(env, tr, self.EXIT_OK), "block", title)
        # Đối chứng của người rà: thông báo nền đến sau hand-back mới, báo cáo có exit 0 → không chặn.
        tr.write_text("\n".join(fresh) + "\n", encoding="utf-8")
        self.assertEqual(self.handback(env, message=self.EXIT_OK, tool_use_id="toolu_B"), (0, ""))
        self.assertIsNone(self.stop_with(env, tr, "xong"))
        # Không `tool_use_id`: chỉ lời gọi tool mang giờ hợp lệ sau `saved_at` mới làm bản lưu cũ.
        tr.write_text(
            "\n".join(
                [
                    *self.first_run("toolu_B"),
                    self.call("t1", "Bash", "không phải giờ"),
                    self.call("t2", "Bash", 5),
                    self.call("t3", "Bash"),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        self.assertEqual(self.handback(env, message=self.FRESH, tool_use_id=""), (0, ""))
        self.assertNotIn("tool_use_id", json.loads(next(base.glob("*.json")).read_text(encoding="utf-8")))
        self.assertEqual(self.stop_with(env, tr, self.EXIT_OK), "block")
        # Bản lưu định dạng cũ (không `saved_at`, hoặc giá trị không phải số): lời gọi về sau không làm nó cũ.
        tr.write_text("\n".join([*self.first_run(), self.call("t9", "Bash", self.iso(1800))]) + "\n", encoding="utf-8")
        for rec in (
            {"message": self.FRESH},
            {"message": self.FRESH, "saved_at": True},
            {"message": self.FRESH, "saved_at": "1"},
        ):
            self.assertEqual(self.handback(env, message="x"), (0, ""))
            next(base.glob("*.json")).write_text(json.dumps(rec), encoding="utf-8")
            self.assertEqual(self.stop_with(env, tr, self.EXIT_OK), "block", rec)
        # Lời gọi mang đúng giờ lưu chưa phải "sau giờ lưu".
        tr.write_text(self.call("t9", "Bash", "2026-01-01T00:00:00Z") + "\n", encoding="utf-8")
        self.assertEqual(self.handback(env, message="x"), (0, ""))
        next(base.glob("*.json")).write_text(json.dumps({"message": self.FRESH, "saved_at": 1767225600.0}), "utf-8")
        self.assertEqual(self.stop_with(env, tr, self.EXIT_OK), "block")

    def test_subagent_stop_keeps_handback_when_transcript_unreadable(self):
        """Không có bằng chứng bản lưu cũ → giữ như T-5262 (fail-open); FIFO không bên ghi không làm hook treo."""
        env, base = self.handback_env()
        fifo = base.parent / "fifo.jsonl"
        os.mkfifo(fifo)
        for path in (base.parent / "khong-co.jsonl", base.parent, fifo, os.devnull, "", "a\x00b"):
            self.assertEqual(self.handback(env, message=self.FRESH, tool_use_id="toolu_A"), (0, ""))
            self.assertEqual(self.stop_with(env, path, self.EXIT_OK), "block", path)
        self.assertFalse(list(base.glob("*.json")))

    def test_subagent_stop_fallback_does_not_hang_on_fifo_transcript(self):
        """AUD-HAR-749: báo cáo rỗng → đọc dự phòng transcript; FIFO không bên ghi không được treo hook."""
        env, base = self.handback_env()
        fifo = base.parent / "fifo.jsonl"
        os.mkfifo(fifo)
        hung = []

        def release() -> None:  # mở được bên ghi = có hook đang treo ở `open` bên đọc; đóng ngay để nó đọc EOF
            with contextlib.suppress(OSError):
                os.close(os.open(fifo, os.O_WRONLY | os.O_NONBLOCK))
                hung.append(fifo)

        watchdog = threading.Timer(15, release)
        watchdog.start()
        self.addCleanup(watchdog.cancel)
        for path in (fifo, base.parent, base.parent / "khong-co.jsonl", os.devnull):
            self.assertIsNone(self.stop_with(env, path, ""), path)
            self.assertEqual(hung, [], path)

    def test_subagent_handback_concurrent_resume_keeps_agents_apart(self):
        """Đồng thời: agent resume (bản cũ có exit 0, bỏ → chặn) không làm hỏng agent chạy mới song song (bản thiếu exit
        code, giữ → chặn); mọi agent đều phải chặn, crash cho ra kết quả khác."""
        env, base = self.handback_env()
        ids = [f"a{i}" for i in range(6)]

        def save(a: str) -> tuple[int, str]:
            return self.handback(env, a, self.EXIT_OK if int(a[1:]) % 2 else self.FRESH, tool_use_id=f"t-{a}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(save, ids)), [(0, "")] * len(ids))

        def run(a: str) -> tuple[int, str]:
            tr = base.parent / f"{a}.jsonl"
            lines = self.first_run(f"t-{a}")
            if int(a[1:]) % 2:  # agent lẻ: resume, làm tiếp, kết thiếu exit code
                lines += [self.user(self.COORD, self.iso(-5), isMeta=True), self.call(f"b-{a}", "Bash")]
            tr.write_text("\n".join(lines) + "\n", encoding="utf-8")
            last = "xong" if int(a[1:]) % 2 else self.EXIT_OK
            payload = {"session_id": "s1", "agent_id": a, "agent_type": "executor", "last_assistant_message": last}
            code, out, _ = run_hook("subagent-stop.sh", {**payload, "agent_transcript_path": str(tr)}, extra_env=env)
            return code, json.loads(out)["decision"] if out else ""

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(run, ids)), [(0, "block")] * len(ids))
        self.assertEqual([p.name for p in base.iterdir()], [])

    def start(self, env: dict, payload: dict | str) -> tuple[int, str, str]:
        return run_hook("subagent-start.sh", payload, extra_env=env)

    def test_subagent_start_drops_handback_of_previous_run_without_tool_calls(self):
        """AUD-HAR-750/751(a): lần chạy sau cùng `agent_id` kết thúc không gọi tool nào — transcript chỉ thêm lượt `isMeta`
        rồi lời kết, không có bằng chứng bản lưu cũ. `SubagentStart` xoá bản lưu theo session + agent nên lời kết thiếu
        exit code bị chặn, không dùng nhầm báo cáo cũ có exit 0."""
        env, base = self.handback_env()
        tr = base.parent / "agent.jsonl"
        tr.write_text(
            "\n".join([*self.first_run(), self.user(self.COORD, self.iso(-5), isMeta=True), self.said("Đã xem.")])
            + "\n",
            encoding="utf-8",
        )
        start = {"session_id": "s1", "agent_id": "a1", "agent_type": "executor", "hook_event_name": "SubagentStart"}
        self.assertEqual(self.handback(env, message=self.EXIT_OK, tool_use_id="toolu_A"), (0, ""))
        self.assertIsNone(self.stop_with(env, tr, "Đã xem."))  # không có SubagentStart: bản cũ lọt (giới hạn T-5277)
        self.assertEqual(self.handback(env, message=self.EXIT_OK, tool_use_id="toolu_A"), (0, ""))
        self.assertEqual(self.start(env, start), (0, "", ""))
        self.assertFalse(list(base.glob("*.json")))
        self.assertEqual(self.stop_with(env, tr, "Đã xem."), "block")
        # Đối chứng: hand-back của chính lần chạy sau SubagentStart vẫn được dùng.
        self.assertEqual(self.start(env, start), (0, "", ""))  # không có bản lưu: im lặng, exit 0
        self.assertEqual(self.handback(env, message=self.EXIT_OK, tool_use_id="toolu_C"), (0, ""))
        self.assertIsNone(self.stop_with(env, tr, "Đã xem."))

    def test_subagent_start_only_touches_its_own_session_and_agent(self):
        env, base = self.handback_env()
        self.assertEqual(self.handback(env, "a2", "exit 0"), (0, ""))
        self.assertEqual(self.handback(env, "a1", "exit 0", session_id="s2"), (0, ""))
        for payload in (
            {"session_id": "s1", "agent_id": "a1"},  # không có bản lưu của s1/a1
            {"session_id": "s1", "agent_id": ""},
            {"session_id": "s1", "agent_id": 3},
            {"session_id": "s1"},
            "",
            "not json {",
            "[1]",
        ):
            self.assertEqual(self.start(env, payload), (0, "", ""), payload)
        self.assertEqual(len(list(base.glob("*.json"))), 2)
        self.assertEqual(self.start(env, {"session_id": "s2", "agent_id": "a1", "agent_type": "reviewer"}), (0, "", ""))
        self.assertEqual(len(list(base.glob("*.json"))), 1)  # mọi loại agent: chỉ đúng khoá session + agent

    def test_subagent_start_fail_open_on_unsafe_dir_and_missing_python(self):
        env, base = self.handback_env()
        self.assertEqual(self.start(env, {"session_id": "s1", "agent_id": "a1"}), (0, "", ""))  # chưa có thư mục
        self.assertFalse(base.exists())  # không tạo thư mục
        other = base.parent / "khac"
        other.mkdir(mode=0o700)
        key = hashlib.sha256(b"s1\0a1").hexdigest()
        (other / f"{key}.json").write_text("{}", encoding="utf-8")
        base.symlink_to(other)  # symlink: không đi theo
        self.assertEqual(self.start(env, {"session_id": "s1", "agent_id": "a1"}), (0, "", ""))
        self.assertTrue((other / f"{key}.json").exists())
        base.unlink()
        base.mkdir(mode=0o755)
        base.chmod(0o755)  # quyền rộng: không đụng
        (base / f"{key}.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.start(env, {"session_id": "s1", "agent_id": "a1"}), (0, "", ""))
        self.assertTrue((base / f"{key}.json").exists())
        base.chmod(0o700)
        (base / f"{key}.json").unlink()
        (base / f"{key}.json").mkdir()  # không phải tệp: unlink lỗi → vẫn exit 0
        self.assertEqual(self.start(env, {"session_id": "s1", "agent_id": "a1"}), (0, "", ""))
        bin_dir = base.parent / "bin"  # PATH chỉ có bash và cat: thiếu python3 → bỏ qua
        bin_dir.mkdir()
        for tool in ("bash", "cat"):
            (bin_dir / tool).symlink_to(shutil.which(tool) or tool)
        self.assertEqual(self.start({**env, "PATH": str(bin_dir)}, {"session_id": "s1", "agent_id": "a1"}), (0, "", ""))

    def test_subagent_start_concurrent_agents_clear_only_their_own(self):
        env, base = self.handback_env()
        ids = [f"a{i}" for i in range(8)]
        for a in ids:
            self.assertEqual(self.handback(env, a, f"{a}: exit 0"), (0, ""))
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            got = list(pool.map(lambda a: self.start(env, {"session_id": "s1", "agent_id": a}), ids[::2]))
        self.assertEqual(got, [(0, "", "")] * 4)
        left = {p.name for p in base.glob("*.json")}
        self.assertEqual(left, {hashlib.sha256(f"s1\0{a}".encode()).hexdigest() + ".json" for a in ids[1::2]})

    def test_subagent_start_hook_registered_fail_open(self):
        s = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        h = s["hooks"]["SubagentStart"][0]["hooks"][0]
        self.assertEqual(h["type"], "command")
        self.assertIn("/.claude/hooks/subagent-start.sh", h["command"])
        self.assertNotIn("onFailure", h)  # ADR-0002: lỗi thì cho chạy
        self.assertNotIn("matcher", s["hooks"]["SubagentStart"][0])  # mọi loại agent

    def test_subagent_stop_hook_and_task_completed_hook_registered(self):
        s = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        for event, name in (("TaskCompleted", "task-completed.sh"), ("SubagentStop", "subagent-stop.sh")):
            h = s["hooks"][event][0]["hooks"][0]
            self.assertEqual(h["type"], "command")
            self.assertIn(f"/.claude/hooks/{name}", h["command"])
        # LOOP-DESIGN-010: guard chặn lệnh nguy hiểm fail-closed — hook lỗi/hết giờ thì Claude Code chặn tool.
        for g in s["hooks"]["PreToolUse"]:
            self.assertEqual([h.get("onFailure") for h in g["hooks"]], ["block"] * len(g["hooks"]), g.get("matcher"))
        for event in ("Stop", "SessionStart", "PreCompact", "TaskCompleted", "SubagentStop"):  # fail-open về luồng
            self.assertNotIn("onFailure", s["hooks"][event][0]["hooks"][0], event)

    def test_install_copies_hooks_fresh(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import install

        target = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, target, True)
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(install.main([str(target), "--label", "test"]), 0)
        for name in ("task-completed.sh", "subagent-stop.sh"):
            f = target / ".claude" / "hooks" / name
            self.assertEqual(f.read_bytes(), (HOOKS / name).read_bytes(), name)
            self.assertTrue(os.access(f, os.X_OK), name)
        s = json.loads((target / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertIn("task-completed.sh", s["hooks"]["TaskCompleted"][0]["hooks"][0]["command"])
        self.assertIn("subagent-stop.sh", s["hooks"]["SubagentStop"][0]["hooks"][0]["command"])
        # Hook đã cài chạy được ở dự án đích (xt.py ở `.xtemplates/scripts/`): vòng chưa bật → không chặn.
        code, out, _ = run_hook("task-completed.sh", {"task_subject": "T-001"}, target)
        self.assertEqual((code, out), (0, ""))

    def test_install_copies_hooks_merges_events_and_on_failure(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import install

        # `resolve()`: `merge_hooks` gọi thẳng — helper (`parent_symlink`) cần gốc đã resolve như `install()` làm; TMPDIR
        # dưới symlink (macOS `/var → /private/var`) thì bản chưa resolve thành `skipped-symlink` (AUD-SEC-655)
        target = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, target, True)
        ours = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        old = json.loads(json.dumps(ours))  # bản khung cũ: chưa có hai sự kiện mới, chưa có onFailure
        del old["hooks"]["TaskCompleted"], old["hooks"]["SubagentStop"]
        for g in old["hooks"]["PreToolUse"]:
            for h in g["hooks"]:
                h.pop("onFailure", None)
        old["hooks"]["PreToolUse"][1]["hooks"][0]["onFailure"] = "continue"  # dự án tự đặt → giữ
        old["hooks"]["PreToolUse"].append({"matcher": "Read", "hooks": [{"type": "command", "command": "riêng.sh"}]})
        (target / ".claude").mkdir()
        (target / ".claude" / "settings.json").write_text(json.dumps(old), encoding="utf-8")
        report: dict = {}
        self.assertEqual(
            install.merge_hooks(ROOT / ".claude" / "settings.json", target / ".claude" / "settings.json", {}, report),
            "merged-hooks",
        )
        s = json.loads((target / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(s["hooks"]["TaskCompleted"], ours["hooks"]["TaskCompleted"])
        self.assertEqual(s["hooks"]["SubagentStop"], ours["hooks"]["SubagentStop"])
        got = [h.get("onFailure") for g in s["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertEqual(got, ["block", "continue", "block", "block", None])
        self.assertEqual({h["event"] for h in report["hooks_added"]}, {"TaskCompleted", "SubagentStop"})
        changed = [m for m in report["hooks_matcher_updated"] if "onFailure" in m]
        self.assertEqual([m["onFailure"] for m in changed], ["block", "block", "block"])
        self.assertTrue(all(m["event"] == "PreToolUse" for m in changed))
        report = {}  # chạy lại: không còn gì để gộp
        install.merge_hooks(ROOT / ".claude" / "settings.json", target / ".claude" / "settings.json", {}, report)
        self.assertEqual((report["hooks_added"], report["hooks_matcher_updated"]), ([], []))


class TriageLocalTest(unittest.TestCase):
    """TD-5 (T-1822): `xt.py loop triage-local` cho hook PostToolUseFailure — lệnh Bash cổng/Gate đỏ → ≤ 20 dòng lỗi đã
    che bí mật làm `additionalContext`; lệnh khác, payload rác, lỗi → im lặng, luôn exit 0 (fail-open)."""

    def setUp(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import xt

        self.xt = xt

    def run_cli(self, stdin: str, tty: bool = False) -> tuple[int, str]:
        out = io.StringIO()
        fake = io.StringIO(stdin)
        fake.isatty = lambda: tty  # type: ignore[method-assign]  # giả isatty để thử nhánh TTY
        with (
            contextlib.redirect_stdout(out),
            patch_used(sys, "stdin", fake, user=self.xt),
            mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(ROOT)}),
        ):
            code = self.xt.main(["loop", "triage-local"])
        return code, out.getvalue()

    def ctx(self, payload: dict | str) -> str | None:
        code, out = self.run_cli(payload if isinstance(payload, str) else json.dumps(payload))
        self.assertEqual(code, 0)
        if not out.strip():
            return None
        d = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(d["hookEventName"], "PostToolUseFailure")
        return str(d["additionalContext"])

    @staticmethod
    def payload(cmd: str, response: object, **extra: object) -> dict:
        return {"tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": response, **extra}

    def test_triage_local_live_error_format(self):
        """Payload đúng tài liệu sống: `error` = `Exit code N` + output; dòng `Exit code` không vào bằng chứng."""
        err = "Exit code 1\nFAIL: test_x (tests.test_a.T)\nAssertionError: 1 != 2"
        ctx = self.ctx({"tool_name": "Bash", "tool_input": {"command": "python3 -m unittest t"}, "error": err})
        assert ctx is not None
        self.assertIn("AssertionError: 1 != 2", ctx)
        self.assertNotIn("Exit code 1", ctx)

    def test_triage_local_classifies_gate_failure(self):
        log = "Ran 3 tests\nFAIL: test_x (tests.test_a.T)\nAssertionError: 1 != 2\nFAILED (failures=1)\n"
        ctx = self.ctx(self.payload("python3 -m unittest tests.test_a", log))
        assert ctx is not None
        self.assertIn("loại test", ctx)
        self.assertIn("AssertionError: 1 != 2", ctx)
        self.assertIn("không skip", ctx)
        for cmd in (
            "scripts/dev-task.sh gate-fast",
            "python3 scripts/xt.py loop record --task T-001 -- make",
            "python3 scripts/xt.py loop verify",
            "pytest -q",
            "npm test",
            "pnpm run test",
            "cargo test",
            "ruff check .",
        ):
            self.assertIsNotNone(self.ctx(self.payload(cmd, log)), cmd)

    def test_triage_local_reads_dict_response_and_error_field(self):
        resp = {"stdout": "scripts/x.py:3:1: E501 line too long\n", "stderr": "Found 1 error.\n", "exit_code": 1}
        ctx = self.ctx(self.payload("ruff check scripts", resp))
        assert ctx is not None
        self.assertIn("loại lint", ctx)
        self.assertIn("E501", ctx)
        ctx = self.ctx(
            {
                "tool_name": "Bash",
                "tool_input": {"command": "mypy --strict x.py"},
                "error": "x.py:1: error: Incompatible types [assignment]",
            }
        )
        assert ctx is not None
        self.assertIn("loại type", ctx)

    def test_triage_local_redacts_and_caps_lines(self):
        token = "ghp_" + "A" * 36
        log = "\n".join(f"FAILED tests/t.py::test_{i} - token={token} " + "x" * 400 for i in range(40))
        ctx = self.ctx(self.payload("pytest", log + "\nruff: would reformat a.py"))
        assert ctx is not None
        self.assertNotIn(token, ctx)
        self.assertIn("cũng khớp", ctx)  # lint thắng test, test vẫn được nhắc
        lines = ctx.splitlines()
        self.assertLessEqual(len(lines), 20)
        self.assertLessEqual(len(ctx), 10_000)
        self.assertTrue(all(len(line) <= 305 for line in lines))

    def test_triage_local_secret_category_prints_no_log_line(self):
        ctx = self.ctx(self.payload("scripts/dev-task.sh gate", "gitleaks: 2 leaks found\nAKIA_FAKE_SECRET_LINE"))
        assert ctx is not None
        self.assertIn("loại secret", ctx)
        self.assertNotIn("AKIA_FAKE_SECRET_LINE", ctx)
        self.assertNotIn("| ", ctx)

    def test_triage_local_unknown_and_infra_hints(self):
        ctx = self.ctx(self.payload("make test", "lỗi lạ không khớp mẫu\nexit 2"))
        assert ctx is not None
        self.assertIn("loại unknown", ctx)
        self.assertIn("lỗi lạ không khớp mẫu", ctx)
        ctx = self.ctx(self.payload("npm test", "npm ERR! ECONNRESET"))
        assert ctx is not None
        self.assertIn("chạy lại một lần", ctx)

    def test_triage_local_silent_when_not_gate_or_garbage(self):
        log = "AssertionError"
        for payload in (
            self.payload("ls -la", log),  # không phải cổng
            self.payload("git status", log),
            {**self.payload("pytest", log), "tool_name": "Edit"},
            self.payload("pytest", log, is_interrupt=True),  # người ngắt, không phải đỏ
            {"tool_name": "Bash", "tool_input": "pytest", "tool_response": log},
            {"tool_name": "Bash", "tool_input": {"command": 1}, "tool_response": log},
            self.payload("pytest", ""),
            self.payload("pytest", "   \n"),
            # Định dạng sống (docs hooks §PostToolUseFailure): `error` mở đầu `Exit code N` — riêng dòng đó không phải output
            {"tool_name": "Bash", "tool_input": {"command": "grep -n mypy xt.yaml"}, "error": "Exit code 1"},
            {"tool_name": "Bash", "tool_input": {"command": "pytest"}, "error": "Exit code 2\n  \n"},
            self.payload("pytest", 42),
            self.payload("pytest", {"stdout": None}),
            "",
            "not json {",
            "[1]",
            "null",
        ):
            self.assertIsNone(self.ctx(payload), payload)

    def test_triage_local_tty_stdin_is_silent(self):
        self.assertEqual(self.run_cli("rác", tty=True), (0, ""))

    def test_triage_local_cli_subprocess(self):
        data = json.dumps(self.payload("pytest", "FAILED a.py::t - AssertionError"))
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt.py"), "loop", "triage-local"],
            input=data,
            capture_output=True,
            text=True,
            timeout=60,
            env=dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT)),
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("loại test", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])


class ProgressSignalsHookTest(unittest.TestCase):
    """T-5506 (CE-06, SPEC-slice-ledger §2.12): `post-tool-failure.sh` và `subagent-stop.sh` gọi `xt_progress.py` bằng
    payload giả — `observe` (mặc định) chỉ ghi sổ, `warn` gộp gợi ý vào JSON của triage, `off`/thiếu mô-đun = hành vi cũ;
    không bao giờ chặn, quyết định AUTO-02 của SubagentStop giữ nguyên."""

    GATE = "python3 -m unittest tests.test_a"
    ERR = "Exit code 1\nFAIL: test_x (tests.test_a.T)\nAssertionError: 1 != 2"
    CANARY = "NỘI-DUNG-MỒI-51be"

    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        (self.base / "scripts").mkdir()
        for name in ("xt.py", "xt_progress.py", "xt_cost_ingest.py", "xt_slice.py"):
            shutil.copy(ROOT / "scripts" / name, self.base / "scripts" / name)
        (self.base / "docs" / "autopilot").mkdir(parents=True)
        (self.base / "docs" / "autopilot" / "PLAN-x.md").write_text("- [ ] `T-0042` việc — Gate: `true`\n", "utf-8")
        self.session = self.base / "host" / "s1.jsonl"
        self.agent = self.session.with_suffix("") / "subagents" / "agent-ag1.jsonl"
        self.agent.parent.mkdir(parents=True)
        self.session.write_text("", encoding="utf-8")
        meta = {"agentType": "executor", "description": f"T-0042 {self.CANARY}"}
        self.agent.with_name("agent-ag1.meta.json").write_text(json.dumps(meta), encoding="utf-8")

    def transcript(self, edits: int) -> None:
        """Lệnh kiểm đỏ cùng chữ ký, xen `edits` lần sửa khác nhau (lần đỏ cuối là payload của hook)."""
        recs: list[dict] = []
        for i in range(edits):
            use = {"type": "tool_use", "id": f"g{i}", "name": "Bash", "input": {"command": self.GATE}}
            edit = {
                "type": "tool_use",
                "id": f"e{i}",
                "name": "Edit",
                "input": {"file_path": "/r/a.py", "old_string": str(i)},
            }
            recs += [
                {"type": "assistant", "message": {"content": [use]}},
                {
                    "type": "user",
                    "message": {
                        "content": [
                            {"type": "tool_result", "tool_use_id": f"g{i}", "content": self.ERR, "is_error": True}
                        ]
                    },
                },
                {"type": "assistant", "message": {"content": [edit]}},
                {
                    "type": "user",
                    "message": {"content": [{"type": "tool_result", "tool_use_id": f"e{i}", "content": "ok"}]},
                },
            ]
        self.agent.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")

    def failure(self, mode: str) -> tuple[int, str, str]:
        payload = {
            "session_id": "s1",
            "agent_id": "ag1",
            "agent_type": "executor",
            "transcript_path": str(self.session),
            "tool_name": "Bash",
            "tool_use_id": "now",
            "tool_input": {"command": self.GATE},
            "error": self.ERR,
        }
        return run_hook("post-tool-failure.sh", payload, self.base, {"XT_PROGRESS_SIGNALS": mode})

    def stop(self, mode: str, report: str) -> tuple[int, str, str]:
        payload = {
            "session_id": "s1",
            "agent_id": "ag1",
            "agent_type": "executor",
            "transcript_path": str(self.session),
            "agent_transcript_path": str(self.agent),
            "last_assistant_message": report,
        }
        return run_hook("subagent-stop.sh", payload, self.base, {"XT_PROGRESS_SIGNALS": mode})

    def ledger(self) -> list[dict]:
        folder = self.base / ".autopilot" / "slices"
        files = sorted(folder.glob("*.jsonl")) if folder.is_dir() else []
        return [json.loads(x) for f in files for x in f.read_text(encoding="utf-8").splitlines()]

    def test_failure_hook_observe_warn_off(self) -> None:
        self.transcript(edits=2)
        code, off_out, _ = self.failure("off")
        self.assertEqual(code, 0)
        self.assertIn("loại test", json.loads(off_out)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.ledger(), [])
        code, out, _ = self.failure("observe")
        self.assertEqual((code, out), (0, off_out))  # mặc định: output triage y nguyên, chỉ ghi sổ
        (ev,) = self.ledger()
        self.assertEqual(
            (ev["kind"], ev["slice"], ev["data"]["fired"]), ("progress", "PLAN-x/T-0042", ["same_failure"])
        )
        code, out, _ = self.failure("warn")
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(code, 0)
        self.assertTrue(ctx.startswith(json.loads(off_out)["hookSpecificOutput"]["additionalContext"]))
        self.assertIn("Tín hiệu tiến triển", ctx)
        self.assertNotIn(
            self.CANARY, (self.base / ".autopilot" / "slices").joinpath("PLAN-x__T-0042.jsonl").read_text("utf-8")
        )

    def test_failure_hook_quiet_without_signal_or_module(self) -> None:
        self.transcript(edits=1)  # mới hai lần đỏ: chưa bật
        _, off_out, _ = self.failure("off")
        self.assertEqual(self.failure("warn")[1], off_out)
        self.transcript(edits=2)
        (self.base / "scripts" / "xt_progress.py").unlink()
        self.assertEqual(self.failure("warn"), (0, off_out, ""))
        self.assertEqual(self.ledger(), [])

    def test_subagent_stop_records_summary_and_keeps_auto02(self) -> None:
        self.transcript(edits=3)
        code, out, _ = self.stop("warn", "đã xong, chạy test → exit 0")
        self.assertEqual((code, out), (0, ""))  # tín hiệu bật vẫn không in, không chặn
        (ev,) = self.ledger()
        self.assertEqual((ev["data"]["hook"], ev["data"]["fired"]), ("stop", ["same_failure"]))
        code, out, _ = self.stop("observe", "đã xong")  # thiếu exit code: AUTO-02 chặn như cũ, một JSON
        self.assertEqual((code, json.loads(out)["decision"]), (0, "block"))
        self.assertEqual(len(self.ledger()), 2)
        self.assertEqual(self.stop("off", "xong → exit 0"), (0, "", ""))
        self.assertEqual(len(self.ledger()), 2)


if __name__ == "__main__":
    unittest.main()
