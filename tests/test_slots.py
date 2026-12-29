"""T-5338 (ADR-0163): ô CPU dùng chung bằng `flock` (`scripts/xt_slots.py`) — thư mục ô giả trong thư mục tạm, không
đụng ô thật của máy. Không ngưỡng giây cứng: chờ/hết hạn chứng minh bằng số ô gom được và thứ tự sự kiện."""

from __future__ import annotations

import errno
import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_slots as sl

HOLDER = """import sys, time
sys.path.insert(0, sys.argv[1])
import xt_slots
from pathlib import Path
h = xt_slots.acquire(int(sys.argv[3]), wait=5, root=Path(sys.argv[2]), total=int(sys.argv[3]))
print(h.count, flush=True)
time.sleep(600)
"""


class SlotsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory())) / "slots"
        self.enterContext(unittest.mock.patch.object(sl, "POLL", 0.02))

    def take(self, want: int, total: Optional[int] = 4, wait: float = 0.2) -> sl.Held:
        held = sl.acquire(want, wait=wait, root=self.dir, total=total)
        self.addCleanup(held.release)
        return held

    def test_slot_count_env(self) -> None:
        with unittest.mock.patch.object(os, "process_cpu_count", return_value=18):
            for raw, want in ((None, 18), ("4", 4), (" 4 ", 4), ("99", 18), ("0", 0), ("abc", 18), ("-1", 18)):
                with self.subTest(raw=raw):
                    self.assertEqual(sl.slot_count({} if raw is None else {sl.ENV: raw}), want)
            self.assertEqual(sl.slot_count({sl.ENV: "３"}), 18)  # chữ số không ASCII
            with unittest.mock.patch.dict(os.environ, {sl.ENV: "3"}):
                self.assertEqual(sl.slot_count(), 3)
        with unittest.mock.patch.object(os, "process_cpu_count", return_value=None):
            self.assertEqual(sl.slot_count({}), 1)
        with unittest.mock.patch.object(os, "getuid", return_value=71, create=True):
            self.assertEqual(sl.slot_dir().name, "xt-slots-71")

    def test_two_sources_never_exceed_total(self) -> None:
        a = self.take(3)
        b = self.take(3)  # chỉ còn 1 ô: hết hạn → chạy với 1, không vượt tổng
        self.assertEqual((a.count, b.count), (3, 1))
        self.assertFalse(a.exclusive or b.exclusive)
        self.assertEqual(self.take(1).count, 0)  # đầy: việc nhẹ hết hạn vẫn được chạy với 0 ô
        a.release()
        d = self.take(4)
        self.assertEqual(d.count, 3)
        b.release()
        d.release()
        with self.take(4) as c:
            self.assertTrue(c.exclusive)
        self.assertEqual(c.count, 0)  # ra khỏi `with` → nhả

    def test_many_threads_hold_at_most_total(self) -> None:
        peak: List[int] = []
        active = [0]
        lock = threading.Lock()

        def work() -> None:
            with sl.acquire(2, wait=30, root=self.dir, total=4) as h:
                self.assertEqual(h.count, 2)
                with lock:
                    active[0] += h.count
                    peak.append(active[0])
                time.sleep(0.05)
                with lock:
                    active[0] -= h.count

        threads = [threading.Thread(target=work) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(peak), 6)
        self.assertLessEqual(max(peak), 4)

    def test_heavy_waits_until_slots_free(self) -> None:
        small = self.take(2)
        events: List[str] = []

        def free_later() -> None:
            time.sleep(0.2)
            events.append("nhả")
            small.release()

        threading.Thread(target=free_later).start()
        with sl.acquire(4, wait=30, root=self.dir, total=4) as heavy:
            events.append("nặng chạy")
            self.assertEqual(heavy.count, 4)
        self.assertEqual(events, ["nhả", "nặng chạy"])

    def test_default_wait_survives_old_deadline_and_partial_grant(self) -> None:
        other = self.take(1)
        clock = [0]

        def tick(_seconds):
            clock[0] += 1000
            if clock[0] == 2000:
                other.release()
            self.assertLess(clock[0], 3000)

        with (
            unittest.mock.patch.object(os, "cpu_count", return_value=4),
            unittest.mock.patch("builtins.open", unittest.mock.mock_open(read_data="0 0 0 1/50 9")),
            unittest.mock.patch.object(time, "monotonic", side_effect=lambda: clock[0]),
            unittest.mock.patch.object(time, "sleep", side_effect=tick),
            sl.acquire(4, root=self.dir, total=4) as held,
        ):
            self.assertEqual(held.count, 4)
            self.assertEqual(clock[0], 2000)

    def test_external_load_must_leave_room_for_requested_jobs(self) -> None:
        readings = iter(("4/50", "3/50", "2/50"))  # máy 3 nhân, chỉ lần cuối còn đủ 2 nhân
        with (
            unittest.mock.patch.object(os, "cpu_count", return_value=3),
            unittest.mock.patch("builtins.open", side_effect=lambda *a, **kw: io.StringIO(f"0 0 0 {next(readings)} 9")),
            unittest.mock.patch.object(time, "sleep") as pause,
            sl.acquire(2, root=self.dir, total=2) as held,
        ):
            self.assertEqual((held.count, pause.call_count), (2, 2))

    def test_wait_interrupted_releases_turn_and_partial_grant(self) -> None:
        other = self.take(1)
        with (
            unittest.mock.patch.object(time, "sleep", side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            sl.acquire(4, root=self.dir, total=4)
        other.release()
        self.assertEqual(self.take(4, wait=0).count, 4)

    def test_slot_directory_shared_across_project_temp_dirs(self) -> None:
        with (
            unittest.mock.patch.object(tempfile, "tempdir", str(self.dir)),
            unittest.mock.patch.object(os, "getuid", return_value=71, create=True),
        ):
            self.assertEqual(sl.slot_dir(), Path("/tmp") / "xt-slots-71")

    def test_turnstile_blocks_newcomers_until_deadline(self) -> None:
        """Việc nặng đang gom giữ cửa xoay: việc nhẹ đến sau không chen được dù còn ô trống; hết hạn → 0 ô, vẫn chạy."""
        self.dir.mkdir()
        fc = sl._fcntl()
        assert fc is not None
        turn = sl._try_lock(fc, self.dir / "turn.lock")
        self.assertIsNotNone(turn)
        self.assertEqual(self.take(1).count, 0)
        os.close(turn or 0)
        self.assertEqual(self.take(1).count, 1)

    def test_dead_process_releases_slots(self) -> None:
        cmd = [sys.executable, "-c", HOLDER, str(ROOT / "scripts"), str(self.dir), "4"]
        child = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        self.assertEqual(child.stdout.readline().strip() if child.stdout else "", "4")
        self.assertEqual(self.take(1).count, 0)
        child.kill()
        child.wait()
        if child.stdout:
            child.stdout.close()
        self.assertEqual(self.take(4).count, 4)

    def test_disabled_or_no_lock_module_is_unlimited(self) -> None:
        off = sl.acquire(4, root=self.dir, total=0)
        self.assertEqual((off.count, off.exclusive), (0, True))
        self.assertFalse(self.dir.exists())
        with unittest.mock.patch.dict(sys.modules, {"fcntl": None, "msvcrt": None}):
            self.assertIsNone(sl._fcntl())
            self.assertEqual(sl.acquire(1, root=self.dir, total=4).total, 0)
        with unittest.mock.patch.dict(os.environ, {sl.ENV: "2"}):
            self.assertEqual(self.take(5, total=None).count, 2)

    def test_slot_dir_errors_stop_work_and_release(self) -> None:
        self.dir.parent.joinpath("slots").write_text("tệp, không phải thư mục", encoding="utf-8")
        with self.assertRaises(OSError):
            sl.acquire(1, root=self.dir, total=4)
        self.dir.unlink()
        self.dir.mkdir()
        (self.dir / "slot-1.lock").mkdir()  # mở ô thứ hai lỗi giữa chừng → ô đầu đã gom được nhả
        with self.assertRaises(OSError):
            sl.acquire(2, root=self.dir, total=2)
        (self.dir / "slot-1.lock").rmdir()
        self.assertEqual(self.take(2, total=2).count, 2)

    def test_windows_byte_locks_wait_and_do_not_mask_errors(self) -> None:
        crt = unittest.mock.Mock(spec=["locking", "LK_NBLCK"], LK_NBLCK=2)
        busy = PermissionError(errno.EACCES, "đang giữ")
        crt.locking.side_effect = [None, busy, None]  # cửa, ô đang bận, lấy lại ô
        with (
            unittest.mock.patch.dict(sys.modules, {"fcntl": None, "msvcrt": crt}),
            unittest.mock.patch.object(time, "sleep") as pause,
            unittest.mock.patch.object(sl, "LOADAVG", "absent"),
            sl.acquire(1, root=self.dir, total=1) as held,
        ):
            self.assertEqual(held.count, 1)
            pause.assert_called_once()
            self.assertEqual([c.args[1:] for c in crt.locking.call_args_list], [(2, 1)] * 3)
            crt.locking.side_effect = OSError(errno.EIO, "ổ đĩa")
            with self.assertRaises(OSError):
                sl.acquire(1, root=self.dir, total=1, wait=0)
            with self.assertRaises(OSError):
                os.fstat(crt.locking.call_args.args[0])

    def test_slot_dir_without_uid_uses_profile(self) -> None:
        with (
            unittest.mock.patch.object(os, "getuid", None, create=True),
            unittest.mock.patch.object(Path, "home", return_value=self.dir),
        ):
            self.assertEqual(sl.slot_dir(), self.dir / ".xt-slots")

    def test_dead_orderer_stops_waiting(self) -> None:
        """`alive()` sai (bên đặt — bash cha của `hold` — đã chết): thôi chờ cửa xoay lẫn chờ ô, không đợi tới hạn."""
        calls: List[str] = []

        def dead(where: str) -> bool:
            calls.append(where)
            return False

        other = self.take(4)
        late = sl.acquire(2, wait=30, root=self.dir, total=4, alive=lambda: dead("ô"))
        self.assertEqual((late.count, calls), (0, ["ô"]))  # hỏi một lần rồi thôi, không chờ tới hạn
        fc = sl._fcntl()
        assert fc is not None
        turn = sl._try_lock(fc, self.dir / "turn.lock")
        self.addCleanup(os.close, turn or 0)
        other.release()
        self.assertEqual(sl.acquire(2, wait=30, root=self.dir, total=4, alive=lambda: dead("cửa")).count, 0)
        self.assertEqual(calls, ["ô", "cửa"])


class NestedTest(unittest.TestCase):
    def test_sets_and_restores(self) -> None:
        env = {sl.JOBS: "7", "KHÁC": "x"}
        with sl.nested(3, env):
            self.assertEqual((env[sl.ENV], env[sl.JOBS]), ("0", "3"))
        self.assertEqual(env, {sl.JOBS: "7", "KHÁC": "x"})  # XT_SLOTS vắng trước → xoá
        env = {sl.ENV: "5"}
        with self.assertRaises(RuntimeError), sl.nested(None, env):
            self.assertEqual(env, {sl.ENV: "0"})  # không đặt jobs → không chạm XT_JOBS
            raise RuntimeError
        self.assertEqual(env, {sl.ENV: "5"})  # lỗi trong khối vẫn trả lại
        with unittest.mock.patch.dict(os.environ, {sl.ENV: "2"}):
            with sl.nested():
                self.assertEqual(os.environ[sl.ENV], "0")
            self.assertEqual(os.environ[sl.ENV], "2")


class HoldTest(unittest.TestCase):
    """`xt_slots.py hold N` — tiến trình giữ ô cho `dev-task.sh` (T-5339): in `giữ tổng giây_chờ`, giữ tới EOF stdin."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.dir = self.tmp / "slots"
        self.enterContext(unittest.mock.patch.object(sl, "slot_dir", return_value=self.dir))
        self.enterContext(unittest.mock.patch.object(sl, "LOADAVG", str(self.tmp / "absent")))
        self.enterContext(unittest.mock.patch.object(sl, "POLL", 0.02))
        self.enterContext(unittest.mock.patch.dict(os.environ, {sl.ENV: "2"}))

    def free(self) -> int:
        with sl.acquire(2, wait=0.1, root=self.dir, total=2) as h:
            return h.count

    def test_hold_prints_then_holds_until_eof(self) -> None:
        seen: List[int] = []

        class Stdin(io.BytesIO):
            def read(inner, *a: object) -> bytes:  # đọc trong lúc `hold` còn giữ ô
                seen.append(self.free())
                return b""

        out = io.StringIO()
        self.assertEqual(sl.hold(0, out, Stdin()), 0)  # 0 = mọi ô
        held, total, waited = out.getvalue().split()
        self.assertEqual((held, total, seen), ("2", "2", [0]))
        self.assertGreaterEqual(float(waited), 0.0)
        self.assertEqual(self.free(), 2)  # ra khỏi hold → nhả

    def test_hold_parent_gone_stops_waiting(self) -> None:
        blocker = sl.acquire(2, wait=0.1, root=self.dir, total=2)
        self.addCleanup(blocker.release)
        out = io.StringIO()
        with unittest.mock.patch.object(os, "getppid", side_effect=[100] + [1] * 50):  # cha chết → nhận nuôi
            self.assertEqual(sl.hold(1, out, io.BytesIO()), 1)
        self.assertEqual(out.getvalue(), "")

    def test_windows_hold_stops_waiting_when_stdin_writer_closes(self) -> None:
        native = sys.platform == "win32"
        out = io.StringIO()
        reader, writer = os.pipe()
        with (
            os.fdopen(reader, "rb") as stdin,
            os.fdopen(writer, "wb") as requester,
            sl.acquire(1, wait=0, root=self.dir, total=2) as blocker,
            unittest.mock.patch.object(os, "getppid", return_value=100),
        ):
            self.assertEqual(blocker.count, 1)
            if not native:
                crt = unittest.mock.Mock(get_osfhandle=lambda fd: fd)
                win = unittest.mock.Mock(get_last_error=lambda: 109)
                win.WinDLL.return_value.PeekNamedPipe.side_effect = lambda *_args: not requester.closed
                modules = {"ctypes": win, "msvcrt": crt}
                self.enterContext(
                    unittest.mock.patch.object(sl.importlib, "import_module", side_effect=modules.__getitem__)
                )
                self.enterContext(unittest.mock.patch.object(sys, "platform", "win32"))

            def close_requester(_seconds: float) -> None:
                self.assertFalse(requester.closed, "hold vẫn đợi sau khi bên giữ đầu ghi rời đi")
                requester.close()

            with unittest.mock.patch.object(time, "sleep", side_effect=close_requester) as pause:
                self.assertEqual(sl.hold(2, out, stdin), 1)
            pause.assert_called_once()
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(self.free(), 1)  # cửa xoay và ô đã gom dở được nhả

    def test_windows_pipe_probe_handles_other_inputs_and_errors(self) -> None:
        self.assertIsNone(sl._windows_pipe_alive(io.BytesIO()))
        with tempfile.TemporaryFile() as regular:
            self.assertIsNone(sl._windows_pipe_alive(regular))
        reader, writer = os.pipe()
        crt = unittest.mock.Mock(get_osfhandle=lambda fd: fd)
        win = unittest.mock.Mock()
        win.WinDLL.return_value.PeekNamedPipe.return_value = 0
        win.get_last_error.side_effect = [232, 233, 5]
        win.WinError.side_effect = lambda code: PermissionError(code, "bị từ chối")
        modules = {"ctypes": win, "msvcrt": crt}
        with (
            os.fdopen(reader, "rb") as stdin,
            os.fdopen(writer, "wb"),
            unittest.mock.patch.object(sl.importlib, "import_module", side_effect=modules.__getitem__),
        ):
            alive = sl._windows_pipe_alive(stdin)
            assert alive is not None
            self.assertFalse(alive())
            self.assertFalse(alive())
            with self.assertRaises(PermissionError):
                alive()

    def test_hold_disabled_reports_zero_total(self) -> None:
        out = io.StringIO()
        with unittest.mock.patch.dict(os.environ, {sl.ENV: "0"}):
            self.assertEqual(sl.hold(3, out, io.BytesIO(), alive=lambda: True), 0)
        self.assertEqual(out.getvalue().split()[:2], ["0", "0"])

    def test_main_usage_interrupt_and_broken_pipe(self) -> None:
        with unittest.mock.patch("sys.stderr") as err:
            for argv in ([], ["hold"], ["hold", "x"], ["hold", "-1"], ["hold", "３"], ["giữ", "1"], ["hold", "1", "2"]):
                with self.subTest(argv=argv):
                    self.assertEqual(sl.main(argv), 2)
        self.assertIn("dùng: xt_slots.py hold N", "".join(c.args[0] for c in err.write.call_args_list))
        for exc, code in ((KeyboardInterrupt, 130), (BrokenPipeError, 1)):
            with self.subTest(exc=exc), unittest.mock.patch.object(sl, "hold", side_effect=exc):
                self.assertEqual(sl.main(["hold", "1"]), code)
        with unittest.mock.patch.object(sl, "hold", return_value=0) as h:
            self.assertEqual(sl.main(["hold", "4"]), 0)
        self.assertEqual(h.call_args.args[0], 4)

    def test_cli_process_holds_until_stdin_closes(self) -> None:
        env = {**os.environ, sl.ENV: "2"}
        script = ROOT / "scripts" / "xt_slots.py"
        result = subprocess.run(
            [sys.executable, str(script), "hold", "0"],
            input="",
            capture_output=True,
            text=True,
            env={**env, sl.ENV: "0"},
            check=True,
        )
        self.assertEqual(result.stdout.split()[:2], ["0", "0"])
        launch = (
            "import sys, pathlib; sys.path.insert(0, sys.argv[1]); import xt_slots as sl; "
            "sl.slot_dir = lambda: pathlib.Path(sys.argv[2]); sl.LOADAVG = 'absent'; sys.exit(sl.main(['hold','0']))"
        )
        cmd = [sys.executable, "-c", launch, str(script.parent), str(self.dir)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
        self.addCleanup(p.kill)
        line = p.stdout.readline().split() if p.stdout else []
        self.assertEqual(line[:2], ["2", "2"])
        self.assertEqual(self.free(), 0)  # tiến trình giữ mọi ô
        if p.stdin:
            p.stdin.close()  # = bash cha xong việc hoặc chết
        self.assertEqual(p.wait(timeout=30), 0)
        if p.stdout:
            p.stdout.close()
        self.assertEqual(self.free(), 2)


if __name__ == "__main__":
    unittest.main()
