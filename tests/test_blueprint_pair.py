"""Ghi cặp blueprint như một khối (ADR-0183 §8, T-5808): tiêm lỗi ở mọi điểm ghi, khoá giữa các tiến trình, khôi phục."""

from __future__ import annotations

import errno
import json
import os
import re
import subprocess
import sys
import unittest
import unittest.mock as mock
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_blueprint_pair as pairs
from test_blueprint_diff import DiffCase, states
from xt_app import api_compose, server

# Tiến trình con chết đột ngột (không chạy finally) ở lần đổi tên thứ N: 1 nhật ký, 2 tệp chính, 3 backlog.
KILL = """
import os, sys
sys.path.insert(0, sys.argv[1])
import xt
at, when, real, seen = int(sys.argv[2]), sys.argv[3], os.replace, []
def replace(a, b):
    seen.append(b)
    if len(seen) == at and when == "before":
        os._exit(9)
    real(a, b)
    if len(seen) == at:
        os._exit(9)
os.replace = replace
sys.exit(xt.main(sys.argv[4:]))
"""
HOLD = """
import fcntl, os, sys
fcntl.flock(os.open(sys.argv[1], os.O_RDONLY), fcntl.LOCK_EX)
print("held", flush=True)
sys.stdin.read()
"""


class PairCase(DiffCase):
    def setUp(self) -> None:
        super().setUp()
        self.journal = pairs.journal_path(self.bp)

    def ready(self, scale: str) -> dict[str, tuple[str, str]]:
        """Cặp ở quy mô `scale`, mọi mục đã đánh dấu kèm bằng chứng riêng."""
        for p in (self.bp, self.bl, self.journal):
            p.unlink(missing_ok=True)
        self.start("--scale", scale)
        return states(self.bp, self.bl)

    def hidden(self) -> list[str]:
        return [p.name for p in self.tmp.iterdir() if p.name.startswith(".")]

    def strict(self) -> tuple[int, list[str]]:
        st = xt.blueprint_status(self.bp)
        with mock.patch("sys.stdout"):
            return xt.main(["blueprint-status", str(self.bp), "--strict"]), st["bad_lines"]

    def argv(self, *args: str) -> list[str]:
        return ["--framework", str(self.fw), "compose", "--out", str(self.bp), *args]


class CrashTest(PairCase):
    """R-14: chết hoặc lỗi giữa hai lần thay tệp từng làm mất 404 trạng thái mà cổng vẫn xanh."""

    def test_killed_at_every_write_point(self) -> None:
        for old, new in (("M", "S"), ("S", "M")):
            for at in (1, 2, 3):
                for when in ("before", "after"):
                    with self.subTest(old=old, new=new, at=at, when=when):
                        want = self.ready(old)
                        cmd = [sys.executable, "-c", KILL, str(ROOT / "scripts"), str(at), when]
                        r = subprocess.run([*cmd, *self.argv("--refresh", "--scale", new)], capture_output=True)
                        self.assertEqual(r.returncode, 9, r.stderr)
                        rc, bad = self.strict()
                        logged = self.journal.exists()
                        self.assertEqual((logged, rc, bool(bad)), ((at, when) != (1, "before"), int(logged), logged))
                        rc, _, err = self.compose("--refresh")
                        self.assertEqual(rc, 0, err)
                        self.assertEqual("đã hoàn tất" in err, logged, err)  # nhật ký ghi xong là đủ để làm tiếp
                        self.assertEqual(states(self.bp, self.bl), want)
                        self.assertEqual((self.strict(), self.hidden()), ((0, []), []))

    def test_read_only_files_are_still_replaced(self) -> None:
        """Tệp 0444 vẫn thay được vì thư mục ghi được; mở lại bằng O_RDWR từng làm lệnh dừng giữa chừng."""
        want = self.ready("S")
        for p in (self.bp, self.bl):
            p.chmod(0o444)
        rc, _, err = self.compose("--refresh", "--scale", "M")
        self.assertEqual(rc, 0, err)
        self.assertEqual([p.stat().st_mode & 0o777 for p in (self.bp, self.bl)], [0o444, 0o444])
        self.assertEqual((states(self.bp, self.bl), self.hidden()), (want, []))

    def failing(self, at: int, forever: bool) -> Any:
        """`write_atomic` báo hết đĩa ở lần thứ `at` (và mọi lần sau nếu `forever`)."""
        real, calls = xt.write_atomic, []

        def write(path: Path, text: str, keep_mode: bool = False) -> None:
            calls.append(path)
            if len(calls) == at or (forever and len(calls) > at):
                raise OSError(errno.ENOSPC, "No space left on device")
            real(path, text, keep_mode)

        return mock.patch.object(xt, "write_atomic", write)

    def test_disk_full_at_every_write_point(self) -> None:
        for old, new in (("M", "S"), ("S", "M")):
            for at in (1, 2, 3):
                with self.subTest(old=old, new=new, at=at):
                    self.ready(old)
                    before = self.snapshot()
                    with self.failing(at, forever=False):
                        rc, out, err = self.compose("--refresh", "--scale", new)
                    self.assertEqual((rc, out), (2, ""))
                    self.assertIn("No space left on device", err)
                    self.assertEqual((self.snapshot(), self.hidden()), (before, []))

    def test_rollback_fails_too_then_next_run_recovers(self) -> None:
        for old, new in (("M", "S"), ("S", "M")):
            with self.subTest(old=old, new=new):
                want = self.ready(old)
                with self.failing(3, forever=True):
                    self.assertEqual(self.compose("--refresh", "--scale", new)[0], 2)
                self.assertTrue(self.journal.exists())
                rc, bad = self.strict()
                self.assertEqual(rc, 1)
                self.assertIn("dừng giữa chừng", bad[0])
                rc, _, err = self.compose("--refresh")
                self.assertEqual(rc, 0, err)
                self.assertIn("⚠ lần ghép trước dừng giữa chừng — đã hoàn tất BLUEPRINT.md, BLUEPRINT-BACKLOG.md", err)
                self.assertEqual((states(self.bp, self.bl), self.hidden()), (want, []))

    def test_first_compose_rolls_back_to_nothing(self) -> None:
        with self.failing(3, forever=False):
            self.assertEqual(self.compose("--profile", "web-app")[0], 2)
        self.assertEqual((self.snapshot(), self.hidden()), ({}, []))

    def test_unchanged_pair_is_not_rewritten(self) -> None:
        self.ready("S")
        self.assertEqual(self.compose("--refresh")[0], 0)
        with self.failing(1, forever=True):
            self.assertEqual(self.compose("--refresh")[0], 0)

    def test_file_mode_is_kept(self) -> None:
        self.ready("S")
        self.bp.chmod(0o644)
        self.assertEqual(self.compose("--refresh", "--scale", "M")[0], 0)
        self.assertEqual(self.bp.stat().st_mode & 0o777, 0o644)


class SourceChangedTest(PairCase):
    """R-16: đánh dấu đúng lúc đang ghép từng bị nuốt."""

    def during(self, step: int, action: Callable[[], None]) -> Any:
        """Chạy `action` ngay trước lần ghi thứ `step` (1 nhật ký, 2 tệp chính, 3 backlog)."""
        real, calls = pairs._require_same, []

        def check(before: dict[Path, bytes | None]) -> None:
            calls.append(before)
            if len(calls) == step:
                action()
            real(before)

        return mock.patch.object(pairs, "_require_same", check)

    def test_edit_while_composing_is_kept(self) -> None:
        for path in (self.bp, self.bl):
            for step in (1, 2, 3):
                for scale in ("M", "S"):  # đổi quy mô, và ghép lại cùng cấu hình
                    if step == 3 and path == self.bp:
                        continue  # tệp chính đã thay xong: sửa sau đó là sửa trên bản mới
                    if step == 2 and path == self.bl:
                        continue  # backlog được so lại ở bước 3
                    with self.subTest(path=path.name, step=step, scale=scale):
                        self.ready("S")
                        self.edit(self.bp, "- [x]", "* [x]")  # để ghép cùng cấu hình vẫn có gì đó phải ghi
                        self.edit(self.bl, "- [x]", "* [x]")
                        want = self.snapshot()
                        want[path.name] += b"chu them luc dang ghep\n"
                        with self.during(
                            step, lambda p=path: p.write_bytes(p.read_bytes() + b"chu them luc dang ghep\n")
                        ):
                            rc, out, err = self.compose("--refresh", "--scale", scale)
                        self.assertEqual((rc, out), (2, ""))
                        self.assertIn(f"{path.name} vừa bị sửa trong lúc ghép", err)
                        self.assertEqual((self.snapshot(), self.hidden()), (want, []))

    def test_backlog_edit_counts_when_merging_into_one_file(self) -> None:
        self.ready("S")
        with self.during(1, lambda: self.bl.write_text("khác\n", encoding="utf-8")):
            rc, _, err = self.compose("--refresh", "--full")
        self.assertEqual(rc, 2)
        self.assertIn("BLUEPRINT-BACKLOG.md vừa bị sửa", err)


class RecoverTest(PairCase):
    """Tệp bị sửa tay sau khi lần ghép trước chết: giữ phần sửa, không đoán khi không chắc."""

    def crash(self, old: str, new: str, at: int = 3) -> None:
        self.ready(old)
        cmd = [sys.executable, "-c", KILL, str(ROOT / "scripts"), str(at), "before"]
        r = subprocess.run([*cmd, *self.argv("--refresh", "--scale", new)], capture_output=True)
        self.assertEqual(r.returncode, 9, r.stderr)

    def add(self, path: Path, item: str) -> None:
        with path.open("a", encoding="utf-8") as f:
            f.write(f"\n- [x] `{item}` **SHOULD** mục riêng — Bằng chứng: a.txt\n")

    def test_edited_new_side_goes_forward(self) -> None:
        self.crash("M", "S")
        self.add(self.bp, "HM-X-001")  # tệp chính đã là bản mới, backlog còn bản cũ
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertIn("đã hoàn tất", err)
        got = states(self.bp, self.bl)
        self.assertEqual((got["HM-X-001"][0], got["BE-API-001"][0]), ("x", "x"))

    def test_edited_old_side_goes_back(self) -> None:
        self.crash("M", "S")
        self.add(self.bl, "HM-X-001")  # backlog cũ có phần sửa mới: ghi đè nó là mất, nên đưa tệp chính về bản cũ
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertIn("đã quay lại bản trước của", err)
        got = states(self.bp, self.bl)
        self.assertEqual((got["HM-X-001"][0], got["BE-API-001"][0]), ("x", "x"))
        self.assertEqual(xt.blueprint_config(self.bp).scale, "M")

    def test_edited_on_both_sides_stops(self) -> None:
        self.crash("M", "S")
        self.add(self.bp, "HM-X-001")
        self.add(self.bl, "HM-X-002")
        before, kept = self.snapshot(), self.journal.read_bytes()
        for args in (("--refresh",), ("--refresh", "--accept-drop")):
            rc, out, err = self.compose(*args)
            self.assertEqual((rc, out), (2, ""))
            self.assertIn("không tự ghép lại được", err)
            self.assertEqual((self.snapshot(), self.journal.read_bytes()), (before, kept))

    def test_same_compose_id_keeps_everything(self) -> None:
        """Ghép lại cùng cấu hình: hai tệp vốn cùng một lần ghép, phần sửa sau đó được giữ nguyên."""
        self.ready("S")
        self.edit(self.bp, "- [x]", "* [x]")
        self.edit(self.bl, "- [x]", "* [x]")
        cmd = [sys.executable, "-c", KILL, str(ROOT / "scripts"), "3", "before"]
        self.assertEqual(subprocess.run([*cmd, *self.argv("--refresh")], capture_output=True).returncode, 9)
        self.add(self.bl, "HM-X-001")
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertIn("giữ nguyên", err)
        self.assertEqual({s for s, _ in states(self.bp, self.bl).values()}, {"x"})

    def test_deleted_file_stops(self) -> None:
        self.crash("M", "S")
        self.bl.unlink()
        self.assertEqual(self.compose("--refresh")[0], 2)

    def test_broken_journal_is_not_guessed(self) -> None:
        self.crash("M", "S")
        good = json.loads(self.journal.read_text(encoding="utf-8"))
        rows = [pairs.Row("../x.md", None, "a")]
        cases = (
            "{",
            "[]",
            "{}",
            json.dumps({**good, "schema": 2}),
            json.dumps({**good, "sha256": "0" * 64}),
            json.dumps({**good, "files": [["a"]]}),
            json.dumps({"schema": 1, "sha256": pairs._digest(rows), "files": rows}),
        )
        before = self.snapshot()
        for text in cases:
            with self.subTest(text=text[:40]):
                self.journal.write_text(text, encoding="utf-8")
                rc, out, err = self.compose("--refresh", "--accept-drop")
                self.assertEqual((rc, out), (2, ""))
                self.assertIn("hỏng nên không biết cặp tệp đang ở đâu", err)
                self.assertEqual((self.snapshot(), self.journal.read_text(encoding="utf-8")), (before, text))
        self.assertFalse((self.tmp.parent / "x.md").exists())

    def test_only_own_temp_files_are_cleaned(self) -> None:
        self.ready("S")
        junk = [".BLUEPRINT.md.abcd_123.tmp", ".BLUEPRINT-BACKLOG.md.abcd1234.tmp", f"{self.journal.name}x"]
        other = [".BLUEPRINT.md.notes.tmp", ".KHAC.md.abcd1234.tmp", junk.pop()]
        for name in junk + other:
            (self.tmp / name).write_text("x", encoding="utf-8")
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertEqual(sorted(self.hidden()), sorted(other))


class LockTest(PairCase):
    def test_processes_take_turns(self) -> None:
        """Sáu tiến trình thật ghép xen kẽ S và M trên cùng cặp: không mất trạng thái, cặp luôn khớp."""
        want = self.ready("S")
        cmd = [sys.executable, str(ROOT / "scripts" / "xt.py")]
        procs = [
            subprocess.Popen(
                [*cmd, *self.argv("--refresh", "--scale", s)], stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            for s in "MSMSMS"
        ]
        for p in procs:
            _, err = p.communicate()
            self.assertEqual(p.returncode, 0, err.decode())
        self.assertEqual((states(self.bp, self.bl), self.strict(), self.hidden()), (want, (0, []), []))

    def test_busy_lock_times_out(self) -> None:
        self.ready("S")
        before = self.snapshot()
        with subprocess.Popen(
            [sys.executable, "-c", HOLD, str(self.tmp)], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as p:
            assert p.stdout is not None
            self.assertEqual(p.stdout.readline(), b"held\n")
            with mock.patch.object(pairs, "LOCK_TIMEOUT", 0.12):
                rc, out, err = self.compose("--refresh", "--scale", "M")
            p.communicate(b"")
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("tiến trình khác đang ghép ở", err)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.compose("--refresh", "--scale", "M")[0], 0)  # chủ khoá chết thì khoá tự nhả

    def test_no_lock_support_writes_nothing(self) -> None:
        def flock(code: int) -> Any:
            fake = mock.Mock(LOCK_EX=2, LOCK_NB=4)
            fake.flock.side_effect = OSError(code, "flock")
            return mock.patch.object(xt, "_fcntl", return_value=fake)

        cases = (
            (mock.patch.object(xt, "_fcntl", return_value=None), "không có fcntl"),
            (flock(errno.ENOLCK), "không hỗ trợ flock"),
            (flock(errno.EBADF), "không hỗ trợ flock"),
            (flock(errno.EIO), "flock"),
        )
        for patched, says in cases:
            with self.subTest(says=says), patched:
                rc, out, err = self.compose("--profile", "web-app")
                self.assertEqual((rc, out, self.snapshot()), (2, "", {}))
                self.assertIn(says, err)
                body = {"profile": "web-app", "scale": "S"}
                if "flock" != says:
                    status, res = api_compose._blueprint(
                        server.Ctx(xt, base=self.tmp, framework=self.fw, query={}, body=body)
                    )
                    self.assertEqual(status, 400)
                    self.assertIn(says, res["error"])

    def test_failed_command_leaves_no_new_folder(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_xt("--profile", "khong-co", "--scale", "S", "--out", self.tmp / "a" / "b" / "B.md")
        self.assertFalse((self.tmp / "a").exists())
        self.assertEqual(self.run_xt("--profile", "web-app", "--out", self.tmp / "a" / "b" / "B.md")[0], 0)

    def test_folder_that_cannot_be_synced(self) -> None:
        real = os.fsync

        def fsync(fd: int) -> None:
            if os.path.isdir(f"/proc/self/fd/{fd}") or os.fstat(fd).st_mode & 0o040000:
                raise OSError(errno.EINVAL, "fsync")
            real(fd)

        with mock.patch.object(os, "fsync", fsync):
            self.assertEqual(self.compose("--profile", "web-app")[0], 0)


class StatusTest(PairCase):
    def test_strict_is_red_for_pair_from_two_runs(self) -> None:
        self.ready("M")
        old = self.bl.read_text(encoding="utf-8")
        self.assertEqual(self.strict(), (0, []))
        self.assertEqual(self.compose("--refresh", "--scale", "S")[0], 0)
        self.bl.write_text(old, encoding="utf-8")  # đúng trạng thái R-14: chính S, backlog M
        rc, bad = self.strict()
        self.assertEqual(rc, 1)
        self.assertIn("`compose_id` lệch", bad[0])
        # không có nhật ký để khôi phục: ghép lại không được âm thầm làm xanh
        self.refuse("--refresh", says=("hai lần ghép khác nhau", "khôi phục từ git"))
        self.assertEqual(self.compose("--refresh", "--accept-drop")[0], 0)
        self.assertEqual(self.strict()[1], [])

    def test_format_1_pair_is_not_red(self) -> None:
        self.ready("S")

        def strip(path: Path) -> None:
            text = re.sub(r"^compose_id: .*\n", "", path.read_text(encoding="utf-8"), flags=re.M)
            path.write_text(text, encoding="utf-8")

        strip(self.bl)
        self.assertIn("`compose_id` lệch", self.strict()[1][0])  # một bên định dạng 2: chết giữa lần nâng định dạng
        strip(self.bp)
        self.assertEqual(self.strict(), (0, []))
        self.assertEqual(self.compose("--refresh")[0], 0)

    def test_missing_main_file_is_still_listed(self) -> None:
        self.assertEqual(xt.blueprint_files(self.bp), [self.bp])
        self.assertEqual(xt.blueprint_checks(self.bp), {"checks": [], "unchecked_must": []})

    def test_single_file_has_nothing_to_compare(self) -> None:
        self.ready("S")
        self.assertEqual(self.compose("--refresh", "--full")[0], 0)
        self.assertEqual(self.strict(), (0, []))


class UnsureNoteTest(PairCase):
    def test_open_items_with_new_text_and_source_are_named(self) -> None:
        api = self.fw / "08-backend" / "api.md"
        text = api.read_text(encoding="utf-8")
        api.write_text(text.replace("test contract.", "test contract. · Nguồn: RFC 9457"), encoding="utf-8")
        self.assertEqual(self.compose("--profile", "web-app")[0], 0)
        self.edit(self.bl, "Nguồn: RFC 9457", "Nguồn: RFC 9457 đang làm ở nhánh x")
        api.write_text(text.replace("test contract.", "test khác. · Nguồn: RFC 7807"), encoding="utf-8")
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0)
        self.assertIn("ghi chú không từ khoá", err)
        self.assertIn(" (1): BE-API-001", err)
        self.assertNotIn("ghi chú không từ khoá", self.compose("--refresh")[2])


class SettleTest(unittest.TestCase):
    def test_side_without_previous_file(self) -> None:
        row = pairs.Row("a.md", None, "---\ncompose_id: aa\n---\n")
        self.assertEqual(pairs._side(row, None), ({"old"}, True))
        self.assertEqual(pairs._side(row, "---\ncompose_id: aa\n---\nsửa"), ({"new"}, False))
        self.assertEqual(pairs._side(row, "lạ"), (set(), False))


if __name__ == "__main__":
    unittest.main()
