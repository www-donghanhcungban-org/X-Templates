"""T-5338 (ADR-0163): ô CPU dùng chung bằng `flock` (`scripts/xt_slots.py`) — thư mục ô giả trong thư mục tạm, không
đụng ô thật của máy. Không ngưỡng giây cứng: chờ/hết hạn chứng minh bằng số ô gom được và thứ tự sự kiện."""

from __future__ import annotations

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
        self.assertTrue(sl.slot_dir().name.startswith("xt-slots-"))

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

    def test_disabled_or_no_fcntl_is_unlimited(self) -> None:
        off = sl.acquire(4, root=self.dir, total=0)
        self.assertEqual((off.count, off.exclusive), (0, True))
        self.assertFalse(self.dir.exists())
        with unittest.mock.patch.dict(sys.modules, {"fcntl": None}):
            self.assertIsNone(sl._fcntl())
            self.assertEqual(sl.acquire(1, root=self.dir, total=4).total, 0)
        with unittest.mock.patch.dict(os.environ, {sl.ENV: "2"}):
            self.assertEqual(self.take(5, total=None).count, 2)

    def test_slot_dir_errors_fail_open_and_release(self) -> None:
        self.dir.parent.joinpath("slots").write_text("tệp, không phải thư mục", encoding="utf-8")
        with unittest.mock.patch("sys.stderr") as err:
            held = sl.acquire(1, root=self.dir, total=4)
        self.assertEqual((held.count, held.total), (0, 0))
        self.assertIn("ô CPU: bỏ giới hạn", "".join(c.args[0] for c in err.write.call_args_list))
        self.dir.unlink()
        self.dir.mkdir()
        (self.dir / "slot-1.lock").mkdir()  # mở ô thứ hai lỗi giữa chừng → ô đầu đã gom được nhả
        with unittest.mock.patch("sys.stderr"):
            self.assertEqual(sl.acquire(2, root=self.dir, total=2).total, 0)
        (self.dir / "slot-1.lock").rmdir()
        self.assertEqual(self.take(2, total=2).count, 2)


if __name__ == "__main__":
    unittest.main()
