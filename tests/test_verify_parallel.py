"""T-5335 (D-788): `loop verify` chạy các nhóm Gate cùng lúc (`xt_verify_pool`, `XT_VERIFY_JOBS`).

Gate giả là script bash thật (mỗi Gate một tiến trình con qua `run_gate_shell`) ghi mốc thời gian vào thư mục tạm NGOÀI
repo (không làm đổi vân tay cây). Chồng thời gian chứng minh bằng hành vi (Gate A chỉ xanh khi thấy Gate B đã xong trong
lúc A còn chạy) và so mốc tương đối — không ngưỡng giây cứng (`BASE-GATE-005`)."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_slots
import xt_verify_pool as vp
from test_xt_cli import TmpDirCase, run_main

# $1 thư mục mốc · $2 tên · $3 exit · $4 số lượt ngủ 0,1 s · $5 (tuỳ chọn) tên Gate phải xong trước khi hết lượt chờ
GATE_SH = """set -u
# đóng dấu TRƯỚC khi tạo tệp: `date > tệp` tạo tệp trước, Gate chờ thấy tệp sớm hơn dấu của chính nó
m="$1"; t=$(date +%s%N); echo "$t" > "$m/$2.start"; echo "gate $2"
w="${5:-}"; case "$w" in ""|*.start) ;; *) w="$w.end" ;; esac  # chờ Gate kia xong, hay chỉ chờ nó bắt đầu
i=0
while [ "$i" -lt "$4" ]; do
  if [ -n "$w" ] && [ -e "$m/$w" ]; then break; fi
  sleep 0.1; i=$((i + 1))
done
t=$(date +%s%N)
echo "$t" > "$m/$2.end"
if [ -n "$w" ] && [ ! -e "$m/$w" ]; then exit 7; fi
exit "$3"
"""


# (nội dung /proc/loadavg giả, số nhân, số luồng) — dùng chung với test đối chiếu bash `free_jobs` của dev-task.sh
FREE_CASES: List[Tuple[str, int, int]] = [
    ("0.10 0.20 0.30 1/400 9\n", 18, 18),  # rảnh: chỉ chính tiến trình đo đang chạy
    ("0.00 0.00 0.00 0/400 9\n", 18, 18),  # 0 (không đếm được chính mình) → không âm
    ("29.0 30.1 31.2 40/900 9\n", 18, 1),  # đầy máy (tải 29–31)
    ("9 9 9 19/900 9\n", 18, 1),  # 18 tiến trình khác: vừa đủ đầy → 1
    ("9 9 9 18/900 9\n", 18, 1),
    ("9 9 9 17/900 9\n", 18, 2),
    ("9 9 9 10/900 9\n", 18, 9),  # một nửa
    ("1 1 1 3/5 7", 4, 2),  # không có xuống dòng
    ("1 1 1 010/5 7\n", 18, 9),  # số 0 đứng đầu: thập phân, không bát phân
    (" \t1 1 1 \t3/5 7\n", 8, 6),  # khoảng trắng/tab đầu và giữa
    ("1 1 1 5/9 7\nrác 0/0\n", 8, 4),  # chỉ dòng đầu
    ("1 1 1 999999999/9 7\n", 18, 1),
    ("1 1 1 1/1 7\n", 1, 1),
]
# trường 4 không phải `số/số` hoặc thiếu → dự phòng nửa số nhân
FALLBACK_TEXTS = [
    "",
    "\n",
    "rác",
    "1 1 1\n3/5 7\n",
    "1 1 1 -3/100 7\n",
    "1 1 1 +3/100 7\n",
    "1 1 1 3 7\n",
    "1 1 1 3/ 7\n",
    "1 1 1 /100 7\n",
    "1 1 1 3/100x 7\n",
    "1 1 1 1234567890/9 7\n",
    "1 1 1 ３/100 7\n",
    "1 1 1 3\udcff/100 7\n",  # byte 0xff không phải UTF-8/ASCII (surrogateescape)
]


def write_loadavg(d: Path, text: str) -> Path:
    """Ghi /proc/loadavg giả vào `d` (byte lạ qua surrogateescape)."""
    path = d / "loadavg"
    path.write_bytes(text.encode("utf-8", "surrogateescape"))
    return path


class PoolUnitTest(unittest.TestCase):
    """Hàm thuần của `xt_verify_pool`: số luồng, thứ tự, lỗi."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def loadavg(self, text: str) -> Path:
        return write_loadavg(self.tmp, text)

    def test_free_cores_from_fake_loadavg(self) -> None:
        """T-5338: số nhân trừ tiến trình đang chạy (trường 4, không kể chính mình), trong [1, số nhân]."""
        for text, cpus, want in FREE_CASES:
            with self.subTest(text=text, cpus=cpus):
                self.assertEqual(vp.free_cores(cpus, str(self.loadavg(text))), want)

    def test_free_cores_fallback_half_when_unreadable(self) -> None:
        for text in FALLBACK_TEXTS:
            for cpus, want in ((18, 9), (7, 3), (1, 1), (0, 1), (-4, 1)):
                with self.subTest(text=text, cpus=cpus):
                    self.assertEqual(vp.free_cores(cpus, str(self.loadavg(text))), want)
        self.assertEqual(vp.free_cores(18, str(self.tmp / "khong-co")), 9)  # không phải Linux: không có tệp
        self.assertEqual(vp.free_cores(18, str(self.tmp)), 9)  # thư mục: OSError

    def test_free_cores_default_cpus_is_process_cpu_count(self) -> None:
        path = str(self.loadavg("0.00 0.00 0.00 1/100 7\n"))
        for cpus, want in ((None, 1), (6, 6)):
            with unittest.mock.patch.object(os, "process_cpu_count", return_value=cpus):
                self.assertEqual(vp.free_cores(loadavg=path), want, cpus)
        real = vp.free_cores()  # /proc/loadavg thật (hoặc dự phòng): luôn trong [1, số nhân]
        self.assertTrue(1 <= real <= (os.process_cpu_count() or 1), real)

    def test_verify_jobs_env(self) -> None:
        with unittest.mock.patch.object(vp, "free_cores", return_value=7):
            self.assertEqual(vp.default_jobs(), 7)
            self.assertEqual(vp.verify_jobs({}), 7)
            with unittest.mock.patch.dict(os.environ, {vp.ENV: "3"}):
                self.assertEqual(vp.verify_jobs(), 3)
            with unittest.mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(vp.verify_jobs(), 7)
        with unittest.mock.patch.object(vp, "free_cores", return_value=1):  # biến tay thắng cả khi máy đầy
            self.assertEqual(vp.verify_jobs({vp.ENV: "12"}), 12)
        self.assertEqual(vp.verify_jobs({vp.ENV: "1"}), 1)
        self.assertEqual(vp.verify_jobs({vp.ENV: " 12 "}), 12)
        for bad in ("0", "-2", "abc", "", "1.5"):
            with unittest.mock.patch("sys.stderr") as err:
                self.assertIsNone(vp.verify_jobs({vp.ENV: bad}), bad)
            text = "".join(c.args[0] for c in err.write.call_args_list)
            self.assertIn("XT_VERIFY_JOBS phải là số nguyên dương", text)

    def test_ordered_sequential_runs_in_calling_thread(self) -> None:
        me = threading.get_ident()
        for jobs, items in ((1, [1, 2, 3]), (8, [5]), (4, [])):
            got = list(vp.ordered(lambda x: (x, threading.get_ident()), items, jobs))
            self.assertEqual(got, [(x, me) for x in items])

    def test_ordered_parallel_keeps_order_when_later_item_finishes_first(self) -> None:
        second_done = threading.Event()
        finished: List[int] = []

        def work(x: int) -> Tuple[int, int]:
            if x == 0:  # chỉ xong khi phần tử 1 đã xong — tuần tự thì hết lượt chờ và trả cờ False
                self.assertTrue(second_done.wait(30))
            finished.append(x)
            if x == 1:
                second_done.set()
            return x, threading.get_ident()

        got = list(vp.ordered(work, [0, 1, 2], 3))
        self.assertEqual([x for x, _ in got], [0, 1, 2])
        self.assertLess(finished.index(1), finished.index(0))
        self.assertNotIn(threading.get_ident(), {t for _, t in got})

    def test_ordered_reraises_error_at_its_position(self) -> None:
        def work(x: int) -> int:
            if x == 1:
                raise ValueError("hỏng")
            return x

        for jobs in (1, 3):
            seen: List[int] = []
            with self.assertRaisesRegex(ValueError, "hỏng"):
                for x in vp.ordered(work, [0, 1, 2], jobs):
                    seen.append(x)
            self.assertEqual(seen, [0], jobs)

    def test_collect_prints_lines_in_order(self) -> None:
        with unittest.mock.patch("builtins.print") as out:
            got = vp.collect(lambda x: ({"n": x}, f"dòng {x}"), [2, 0, 1], 3)
        self.assertEqual(got, [{"n": 2}, {"n": 0}, {"n": 1}])
        self.assertEqual([c.args[0] for c in out.call_args_list], ["dòng 2", "dòng 0", "dòng 1"])


class VerifyParallelTest(TmpDirCase):
    """`loop verify` thật trên repo tạm: song song cho cùng kết quả với tuần tự, giữ thứ tự, chạy chồng thời gian."""

    def setUp(self) -> None:
        super().setUp()
        self.repo, self.marks = self.tmp / "repo", self.tmp / "marks"
        self.repo.mkdir()
        self.marks.mkdir()
        self.script = self.tmp / "gate.sh"
        self.script.write_text(GATE_SH, encoding="utf-8")
        env = {"CLAUDE_PROJECT_DIR": str(self.repo), "XT_RECORD_TIMEOUT": "60"}
        self.enterContext(unittest.mock.patch.dict(os.environ, env))
        os.environ.pop(vp.ENV, None)
        os.environ.pop(xt_slots.ENV, None)
        os.environ.pop(xt_slots.JOBS, None)  # cổng commit giữ ô đặt XT_JOBS cho cả bộ test (T-5339)
        self.slots = self.tmp / "slots"  # ô giả: không tranh ô thật của máy
        self.enterContext(unittest.mock.patch.object(xt_slots, "slot_dir", return_value=self.slots))
        self.enterContext(unittest.mock.patch.object(xt_slots, "LOADAVG", str(self.tmp / "absent")))
        for args in (["init", "-q", "-b", "main"], ["commit", "-q", "--allow-empty", "-m", "c"]):
            subprocess.run(
                ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                check=True,
                capture_output=True,
            )

    def gate(self, name: str, code: int = 0, ticks: int = 0, after: str = "") -> str:
        return f"bash {self.script} {self.marks} {name} {code} {ticks} {after}".rstrip()

    def init(self, gates: List[Tuple[str, str]]) -> None:
        plan = "".join(f"- [x] `{tid}` việc — Gate: `{g}`\n" for tid, g in gates)
        (self.repo / "docs" / "autopilot").mkdir(parents=True, exist_ok=True)
        (self.repo / "docs" / "autopilot" / "PLAN.md").write_text(plan, encoding="utf-8")
        subprocess.run(["git", "-C", str(self.repo), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
            + ["commit", "-q", "-m", "plan"],
            check=True,
        )
        self.assertEqual(run_main("loop", "init", "--force")[0], 0)

    def verify(self, jobs: str, *args: str) -> Tuple[int, List[str], Dict[str, Any]]:
        for f in self.marks.iterdir():
            f.unlink()
        with unittest.mock.patch.dict(os.environ, {vp.ENV: jobs}):
            rc, out, err = run_main("loop", "verify", *args)
        rec = json.loads((self.repo / ".autopilot" / "verified.json").read_text(encoding="utf-8"))
        return rc, [ln for ln in out.splitlines() if ln.startswith("[xt] verify ")], rec

    def stamp(self, name: str, edge: str) -> int:
        return int((self.marks / f"{name}.{edge}").read_text(encoding="utf-8"))

    def test_parallel_matches_sequential_exit_kept_timeout(self) -> None:
        os.environ["XT_RECORD_TIMEOUT"] = "3"
        self.init(
            [
                ("T-001", self.gate("a")),
                ("T-002", self.gate("b", 3)),
                ("T-003", self.gate("c")),  # giữ: evidence khớp (giả lập) → không chạy
                ("T-004", self.gate("d", 0, 600)),  # quá giờ → 124
                ("T-005", self.gate("e", 0) + " && echo 'Ran 0 tests'"),  # xanh giả → 5
                ("T-006", self.gate("a")),  # cùng lệnh T-001: một lần
                ("T-007", self.gate("f", 1)),
            ]
        )

        def stale(t: Dict[str, Any], base: Path) -> str:
            return "" if t["id"] == "T-003" else "evidence cũ"

        runs = {}
        for jobs in ("1", "4"):
            with unittest.mock.patch.object(xt, "evidence_stale", side_effect=stale):
                runs[jobs] = self.verify(jobs)
            self.assertFalse((self.marks / "c.start").exists(), jobs)
        (rc1, lines1, rec1), (rc4, lines4, rec4) = runs["1"], runs["4"]
        self.assertEqual((rc1, rc4), (1, 1))
        self.assertEqual(lines1, lines4)
        self.assertEqual(
            [(r["task"], r["exit_code"], r.get("kept", False)) for r in rec4["results"]],
            [("T-001", 0, False), ("T-002", 3, False), ("T-003", 0, True), ("T-004", 124, False)]
            + [("T-005", 5, False), ("T-007", 1, False)],
        )
        for key in ("results", "stable", "ok", "mode", "fingerprint", "blueprint", "gate_floor", "gate_floor_runs"):
            self.assertEqual(rec1[key], rec4[key], key)
        self.assertEqual((rec4["stable"], rec4["ok"], rec4["mode"]), (True, False, "changed"))
        self.assertFalse(any("noise" in r for r in rec4["results"]))  # đỏ thật (đỏ cả lần độc quyền) vẫn đỏ, không che

    def noisy_plan(self) -> None:
        """T-001 đỏ khi thấy dấu `busy` của T-002 (chạy cùng lúc) — tuần tự hay độc quyền thì xanh."""
        busy = self.marks / "busy"
        noisy = self.tmp / "noisy.sh"
        noisy.write_text(
            f'i=0; while [ "$i" -lt 20 ] && [ ! -e "{busy}" ]; do sleep 0.1; i=$((i + 1)); done\n[ ! -e "{busy}" ]\n',
            encoding="utf-8",
        )
        maker = self.tmp / "busy.sh"
        maker.write_text(f'touch "{busy}"; sleep 1; rm -f "{busy}"\n', encoding="utf-8")
        self.init([("T-001", f"bash {noisy}"), ("T-002", f"bash {maker}")])

    def test_noise_rerun_alone_counts_only_exclusive_result(self) -> None:
        self.noisy_plan()
        rc1, lines1, rec1 = self.verify("1", "--all")
        self.assertEqual((rc1, [r["exit_code"] for r in rec1["results"]]), (0, [0, 0]))
        rc, lines, rec = self.verify("2", "--all")
        self.assertEqual(rc, 0, lines)
        self.assertEqual(rec["results"][0]["noise"], {"parallel_exit": 1, "exclusive": True})
        self.assertEqual([r["exit_code"] for r in rec["results"]], [0, 0])
        self.assertEqual(
            lines,
            [
                "[xt] verify T-001: exit 0 (--all; đỏ khi song song (exit 1), xanh khi độc quyền → nhiễu)",
                "[xt] verify T-002: exit 0 (--all)",
            ],
        )

    def test_noise_rerun_and_floor_wait_for_all_slots(self) -> None:
        os.environ[xt_slots.ENV] = "2"
        other = self.enterContext(xt_slots.acquire(1, root=self.slots, total=2, wait=0))
        events = []

        def release(_seconds):
            events.append("nhả")
            other.release()
            self.assertLess(len(events), 6)

        def run(gate):
            events.append(gate)
            return (1 if len(events) == 1 else 0), ""

        tasks = [[{"id": "T-001", "gate": "chạy"}], [{"id": "T-002", "gate": "giữ"}]]
        with (
            unittest.mock.patch.object(time, "sleep", side_effect=release),
            unittest.mock.patch("sys.stdout", io.StringIO()),
        ):
            rec = vp.verify_groups(tasks, {"T-001": "--all", "T-002": ""}, run, lambda s: s, 2)
            self.assertEqual(rec[0]["noise"], {"parallel_exit": 1, "exclusive": True})
            self.assertEqual(events, ["chạy", "nhả", "chạy"])
            other = self.enterContext(xt_slots.acquire(1, root=self.slots, total=2, wait=0))
            with vp.whole_machine(True):
                self.assertEqual(events[-1], "nhả")
                self.assertEqual(os.environ[xt_slots.JOBS], "2")

    def test_interrupt_stops_waiting_gates_and_exclusive_retry(self) -> None:
        from concurrent.futures import Future, ThreadPoolExecutor

        groups = [[{"id": name, "gate": name}] for name in ("first", "other", "queued")]
        why = {group[0]["id"]: "test" for group in groups}
        shutdown = ThreadPoolExecutor.shutdown
        os.environ[xt_slots.ENV] = "2"
        for retry in (False, True):
            with self.subTest(retry=retry):
                blocked, closing = threading.Event(), threading.Event()
                started = []
                other = self.enterContext(xt_slots.acquire(1 if retry else 2, wait=0, root=self.slots, total=2))

                def run(gate):
                    started.append(gate)
                    return (1 if retry and len(started) == 1 else 0), ""

                def pause(_seconds):
                    blocked.set()
                    self.assertTrue(closing.wait(30))

                def interrupt(*args):
                    self.assertTrue(blocked.wait(30))
                    raise KeyboardInterrupt

                def close(pool, *args, **kwargs):
                    other.release()
                    closing.set()
                    shutdown(pool, *args, **kwargs)

                # Lần chạy lại chỉ tranh ô với tiến trình ngoài, nhóm còn lại dùng bằng chứng đã ghi.
                reasons = {**why, "other": "", "queued": ""} if retry else why
                with (
                    unittest.mock.patch.object(xt_slots.time, "sleep", side_effect=pause),
                    unittest.mock.patch.object(Future, "result", interrupt),
                    unittest.mock.patch.object(ThreadPoolExecutor, "shutdown", close),
                    self.assertRaises(KeyboardInterrupt),
                ):
                    vp.verify_groups(groups, reasons, run, str, 2)
                self.assertEqual(started, ["first"] if retry else [])
                self.assertEqual(os.environ[xt_slots.ENV], "2")
                with sl_free(self.slots) as held:
                    self.assertEqual(held.count, 2)

    def test_turns_alone_waits_for_shared_and_blocks_new(self) -> None:
        turns, events = vp.Turns(), []
        started = threading.Event()

        def shared(tag: str) -> None:
            with turns.shared():
                started.set()
                time.sleep(0.2)
                events.append(tag)

        def alone() -> None:
            with turns.alone():
                time.sleep(0.2)
                events.append("riêng")

        threads = [threading.Thread(target=shared, args=("chung-1",)), threading.Thread(target=alone)]
        threads[0].start()
        self.assertTrue(started.wait(5))
        threads[1].start()
        while not turns.alone_on:  # riêng đã xếp hàng (chờ chung-1 xong)
            time.sleep(0.01)
        threads.append(threading.Thread(target=shared, args=("chung-2",)))  # đến sau: không chen trước riêng
        threads[2].start()
        for t in threads:
            t.join()
        self.assertEqual(events, ["chung-1", "riêng", "chung-2"])

    def test_parallel_overlaps_and_prints_in_task_order(self) -> None:
        # T-002 chờ T-001 bắt đầu, T-001 chờ T-002 xong (≤ 300 lượt 0,1 s): chỉ xanh khi hai Gate chạy cùng lúc, dù máy
        # đang tải nặng và một bên khởi động chậm.
        self.init([("T-001", self.gate("slow", 0, 300, "fast")), ("T-002", self.gate("fast", 0, 300, "slow.start"))])
        rc, lines, rec = self.verify("2", "--all")
        self.assertEqual(rc, 0, lines)
        self.assertEqual(lines, ["[xt] verify T-001: exit 0 (--all)", "[xt] verify T-002: exit 0 (--all)"])
        self.assertEqual([r["task"] for r in rec["results"]], ["T-001", "T-002"])
        self.assertTrue(rec["ok"] and rec["stable"] and rec["mode"] == "all")
        # khoảng chạy chồng nhau: mỗi Gate bắt đầu trước khi Gate kia kết thúc; nhanh xong trước chậm
        self.assertLess(self.stamp("slow", "start"), self.stamp("fast", "end"))
        self.assertLess(self.stamp("fast", "start"), self.stamp("slow", "end"))
        self.assertLess(self.stamp("fast", "end"), self.stamp("slow", "end"))

    def test_jobs_1_runs_one_after_another(self) -> None:
        self.init([("T-001", self.gate("slow", 0, 5, "fast")), ("T-002", self.gate("fast", 0, 1))])
        rc, lines, rec = self.verify("1", "--all")
        self.assertEqual(rc, 1)
        self.assertEqual(lines, ["[xt] verify T-001: exit 7 (--all)", "[xt] verify T-002: exit 0 (--all)"])
        self.assertEqual([r["exit_code"] for r in rec["results"]], [7, 0])
        self.assertLessEqual(self.stamp("slow", "end"), self.stamp("fast", "start"))

    def test_invalid_jobs_exit_2_runs_nothing(self) -> None:
        self.init([("T-001", self.gate("a"))])
        for bad in ("0", "-1", "abc", ""):
            with unittest.mock.patch.dict(os.environ, {vp.ENV: bad}):
                rc, out, err = run_main("loop", "verify", "--all")
            self.assertEqual((rc, out), (2, ""), bad)
            self.assertIn("XT_VERIFY_JOBS phải là số nguyên dương", err)
            self.assertFalse((self.repo / ".autopilot" / "verified.json").exists())
            self.assertFalse((self.marks / "a.start").exists())

    def test_floor_holds_whole_machine_after_pool(self) -> None:
        """T-5339: lệnh sàn chạy SAU bể (bể đã nhả hết ô), giữ mọi ô; lệnh thấy XT_JOBS = số ô giữ, XT_SLOTS=0; lệnh
        trùng Gate vừa chạy hoặc trùng lệnh sàn trước bỏ; không lệnh nào → không gom ô."""
        os.environ[xt_slots.ENV] = "2"
        env_cmd = 'echo "J=${XT_JOBS:-vắng} S=${XT_SLOTS:-vắng}"'
        floor = [("test", env_cmd), ("coverage", env_cmd), ("lint", "bash -c 'exit 3'"), ("typecheck", "true x")]
        gates = [{"gate": "true x"}]
        out = io.StringIO()
        with (
            unittest.mock.patch.object(xt, "gate_floor_commands", return_value=floor),
            unittest.mock.patch("sys.stdout", out),
        ):
            runs = xt._verify_floor(self.repo, gates, 30)
        self.assertEqual([(r["key"], r["exit_code"]) for r in runs], [("test", 0), ("lint", 3)])
        self.assertIn("J=2 S=0", runs[0]["output_tail"])
        self.assertIn("[xt] verify sàn Gate: giữ 2/2 ô CPU, chờ ", out.getvalue())
        self.assertEqual(os.environ[xt_slots.ENV], "2")  # trả lại sau khi xong
        self.assertNotIn("XT_JOBS", os.environ)
        with sl_free(self.slots) as h:
            self.assertEqual(h.count, 2)  # đã nhả
        with unittest.mock.patch.object(xt, "gate_floor_commands", return_value=[("typecheck", "true x")]):
            with unittest.mock.patch("sys.stdout", io.StringIO()) as quiet:
                self.assertEqual(xt._verify_floor(self.repo, gates, 30), [])
        self.assertNotIn("ô CPU", quiet.getvalue())

    def test_pool_gates_see_slots_off(self) -> None:
        """T-5339: Gate trong bể thấy XT_SLOTS=0 (bể đã tính ô cho chúng — dev-task.sh lồng không chờ ô của bể); XT_JOBS
        giới hạn một luồng theo số ô của mỗi Gate. Ra khỏi bể trả lại."""
        os.environ[xt_slots.ENV] = "3"
        seen: List[Tuple[str, str]] = []

        def run(gate: str) -> Tuple[int, str]:
            seen.append((os.environ.get(xt_slots.ENV, "vắng"), os.environ.get("XT_JOBS", "vắng")))
            return 0, ""

        tasks = [[{"id": f"T-00{i}", "gate": f"g{i}"}] for i in range(3)]
        why = {f"T-00{i}": "--all" for i in range(3)}
        with unittest.mock.patch("sys.stdout", io.StringIO()):
            vp.verify_groups(tasks, why, run, lambda s: s, 2)
        self.assertEqual(seen, [("0", "1")] * 3)
        self.assertNotIn(xt_slots.JOBS, os.environ)
        self.assertEqual(os.environ[xt_slots.ENV], "3")

    def test_whole_machine_disabled_slots_keeps_jobs(self) -> None:
        os.environ[xt_slots.ENV] = "0"
        with unittest.mock.patch("sys.stdout", io.StringIO()) as out, vp.whole_machine(True):
            self.assertNotIn("XT_JOBS", os.environ)
        self.assertIn("giữ 0/0 ô CPU", out.getvalue())


def sl_free(root: Path) -> xt_slots.Held:
    return xt_slots.acquire(2, wait=0.2, root=root, total=2)


if __name__ == "__main__":
    unittest.main()
