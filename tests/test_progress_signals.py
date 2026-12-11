"""T-5506 (CE-06, D-790, SPEC-slice-ledger §2.12): tín hiệu tiến triển tất định trên dòng sự kiện công cụ — lặp vô ích,
cùng chữ ký lỗi qua các lần sửa, đọc lặp, đứng yên; chỉ báo (sổ lát, gợi ý opt-in), không dừng, fail-open."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_progress as xp

CANARY = "NỘI-DUNG-MỒI-7f3a"
REPO = "/home/u/repo"
PLAN = "### Lát A\n- [ ] `T-0042` việc — Gate: `true`\n- [ ] `T-0043` việc khác — Gate: `true`\n"
GATE = "python3 -m unittest tests.test_a"


def call(name: str, inp: dict[str, Any], text: str = "ok", error: bool = False) -> xp.Call:
    return xp.make_call(name, inp, error, text)


def bash(cmd: str, text: str = "ok", error: bool = False) -> xp.Call:
    return call("Bash", {"command": cmd, "description": CANARY}, text, error)


def read(path: str, **window: Any) -> xp.Call:
    return call("Read", {"file_path": path, **window}, f"nội dung {path}")


def edit(path: str, n: int, error: bool = False) -> xp.Call:
    return call("Edit", {"file_path": path, "old_string": str(n), "new_string": str(n + 1)}, "ok", error)


def fail(sig: str) -> xp.Call:
    return bash(GATE, f"Exit code 1\nFAIL: {sig}\nAssertionError ở dòng 12", True)


def futile_loop() -> list[xp.Call]:
    return [bash("git status --short", "M a.py")] * 6


def same_failure() -> list[xp.Call]:
    out: list[xp.Call] = []
    for i in range(3):
        out += [fail("test_x"), edit(f"{REPO}/a.py", i)]
    return out[:-1]


def repeat_reads() -> list[xp.Call]:
    """Sau Bash đọc lại là hợp lệ (tệp có thể đã đổi); hai lần đọc sau đó cùng đoạn, không gì xen giữa → đọc lặp 2."""
    return [read(f"{REPO}/a.py"), bash("ls"), read(f"{REPO}/a.py"), read(f"{REPO}/b.py")] + [read(f"{REPO}/a.py")] * 2


def slow_progress() -> list[xp.Call]:
    """Mỗi lần sửa làm đổi chữ ký lỗi, cuối cùng xanh — tiến triển chậm nhưng thật."""
    out: list[xp.Call] = []
    for i in range(8):
        out += [read(f"{REPO}/m{i}.py"), edit(f"{REPO}/a.py", i), fail(f"test_{'abcdefgh'[i]}")]
    return [*out, edit(f"{REPO}/a.py", 99), bash(GATE, "OK")]


def long_valid() -> list[xp.Call]:
    """200+ lời gọi hợp lệ: đọc nhiều tệp khác nhau, sửa, Gate đổi kết quả, chờ Gate nền nhiều lần cùng output."""
    out: list[xp.Call] = [read(f"{REPO}/f{i}.py") for i in range(60)]  # pha định hướng dài
    for i in range(10):
        out += [read(f"{REPO}/g{i}_{j}.py", offset=j) for j in range(8)]
        out += [edit(f"{REPO}/g{i}.py", i), bash(GATE + " &", "chạy nền")]
        out += [bash("sleep 200; echo .", ".")] * 6 + [call("Read", {"file_path": "/tmp/x/gate.log"}, "đang chạy")] * 4
        out += [bash(GATE, "OK" if i % 2 else f"Exit code 1\nFAIL: t{i}", i % 2 == 0)]
    return out


def stall() -> list[xp.Call]:
    return [edit(f"{REPO}/a.py", 0), *(call("Grep", {"pattern": f"p{i}"}, "x") for i in range(90))]


class SignalTableTest(unittest.TestCase):
    """Bảng ca: tín hiệu bật đúng chỗ; tiến triển chậm thật và việc dài hợp lệ không bị báo (dương giả 0)."""

    CASES = (
        ("vòng lặp vô ích", futile_loop, ["repeat"]),
        ("lỗi cùng chữ ký qua các lần sửa", same_failure, ["same_failure"]),
        ("đọc lặp tệp chưa đổi", repeat_reads, ["reread"]),
        ("đứng yên sau thay đổi", stall, ["stall"]),
        ("tiến triển chậm nhưng thật", slow_progress, []),
        ("việc dài hợp lệ nhiều lượt", long_valid, []),
        ("rỗng", list, []),
    )

    def test_table(self) -> None:
        for name, build, want in self.CASES:
            with self.subTest(name):
                t = xp.track(build())
                self.assertEqual(xp.fired(t.peak), want, t.peak)

    def test_long_valid_is_long(self) -> None:
        self.assertGreater(len(long_valid()), 200)

    def test_repeat_needs_same_result_and_no_edit(self) -> None:
        t = xp.track([bash("cat x", "1"), bash("cat x", "2"), bash("cat x", "2")])
        self.assertEqual(t.now["repeat"], 2)
        t = xp.track([bash("cat x"), edit(f"{REPO}/x", 0), bash("cat x")])
        self.assertEqual(t.now["repeat"], 1)
        self.assertEqual(xp.track([bash("cat  x"), bash("cat x  ")]).now["repeat"], 2)  # khoảng trắng chuẩn hoá

    def test_failed_edit_is_not_a_change(self) -> None:
        t = xp.track([bash("cat x"), edit(f"{REPO}/x", 0, error=True), bash("cat x")])
        self.assertEqual((t.now["repeat"], t.epoch), (2, 0))

    def test_same_failure_without_edit_does_not_count_and_green_resets(self) -> None:
        t = xp.track([fail("a"), fail("a"), fail("a")])
        self.assertEqual((t.now["same_failure"], t.now["repeat"]), (1, 3))
        t = xp.track([fail("a"), edit(f"{REPO}/a", 0), fail("b"), edit(f"{REPO}/a", 1), fail("b")])
        self.assertEqual(t.now["same_failure"], 2)
        t = xp.track([*same_failure(), bash(GATE, "OK")])
        self.assertEqual((t.now["same_failure"], t.peak["same_failure"]), (0, 3))

    def test_reread_resets_after_edit_and_not_after_bash(self) -> None:
        t = xp.track([*repeat_reads(), edit(f"{REPO}/a.py", 0), read(f"{REPO}/a.py")])
        self.assertEqual((t.now["reread"], t.peak["reread"]), (0, 2))
        t = xp.track([read(f"{REPO}/a.py"), bash("make"), read(f"{REPO}/a.py"), read(f"{REPO}/a.py", offset=5)])
        self.assertEqual(t.peak["reread"], 0)  # sau Bash, khác đoạn: không phải đọc lặp

    def test_stall_counts_only_after_first_change(self) -> None:
        t = xp.track([call("Grep", {"pattern": f"p{i}"}) for i in range(150)])
        self.assertEqual(t.peak["stall"], 0)
        t = xp.track([*stall(), bash(GATE, "OK"), bash(GATE, "OK"), call("Glob", {"pattern": "*"})])
        self.assertEqual((t.now["stall"], t.peak["stall"]), (2, 90))

    def test_wait_calls_never_repeat_or_stall(self) -> None:
        waits = [
            bash("sleep 9; echo .", "."),
            bash("timeout 170 tail --pid=1 -f /dev/null; echo rc=$?", "rc=0"),
            bash("until grep -q x f; do :; done", ""),
            call("ReadNotifications", {}, "không có"),
            call("Read", {"file_path": "/tmp/a/out.log"}, "đang chạy"),
        ]
        for w in waits:
            with self.subTest(w.tool):
                self.assertTrue(w.wait)
                t = xp.track([edit(f"{REPO}/a", 0), *[w] * 50])
                self.assertEqual((t.peak["repeat"], t.peak["stall"], t.now["repeat"]), (1, 0, 0))  # 1 = lần sửa
        self.assertFalse(bash("timeout 300 python3 -m unittest tests.x").wait)  # lệnh kiểm không phải chờ
        self.assertFalse(call("Bash", {"command": 3}).wait)
        self.assertFalse(call("Grep", {"pattern": "sleep"}).wait)
        self.assertFalse(call("Read", {"offset": 1}).wait)

    def test_wait_lets_next_check_repeat_again(self) -> None:
        t = xp.track(
            [bash("grep OK log"), bash("sleep 60"), bash("grep OK log"), bash("sleep 60"), bash("grep OK log")]
        )
        self.assertEqual(t.peak["repeat"], 1)


class CallTest(unittest.TestCase):
    def test_make_call_hashes_only(self) -> None:
        c = call("Bash", {"command": f"echo {CANARY}", "timeout": 5}, f"kết quả {CANARY}", True)
        self.assertNotIn(CANARY, json.dumps([c.tool, c.key, c.result, c.sig, c.window]))
        self.assertEqual((c.gate, c.sig), (False, None))
        self.assertEqual(xp.make_call("Bash", "rác", False, "").path, None)
        self.assertEqual(call("mcp__x__y", {}).tool, "mcp")
        self.assertEqual(call("NotebookEdit", {"notebook_path": "/n.ipynb"}).path, "/n.ipynb")
        self.assertEqual(call("Read", {"file_path": 5}).path, None)
        # Bash không có `command` chuẩn hoá theo JSON; `description` không đổi khoá
        self.assertEqual(call("Bash", {"x": 1, "description": "a"}).key, call("Bash", {"x": 1}).key)

    def test_signature_ignores_host_exit_line_and_digits(self) -> None:
        a = bash(GATE, "Exit code 1\nFAIL: t\nline 10", True)
        b = bash(GATE, "FAIL: t\nline 99", True)
        self.assertEqual(a.sig, b.sig)
        self.assertNotEqual(a.sig, bash(GATE, "FAIL: khác", True).sig)

    def test_mode(self) -> None:
        for env, want in (
            ({}, "observe"),
            ({xp.ENV: " WARN "}, "warn"),
            ({xp.ENV: "off"}, "off"),
            ({xp.ENV: "x"}, "off"),
        ):
            self.assertEqual(xp.mode(env), want, env)

    def test_text(self) -> None:
        self.assertEqual(xp._text("a"), "a")
        self.assertEqual(xp._text([{"text": "a"}, {"type": "image"}, "rác", {"text": 1}, {"text": "b"}]), "a\nb")
        self.assertEqual(xp._text(None), "")

    def test_advice_and_fired(self) -> None:
        values = {"repeat": 7, "same_failure": 0, "reread": 0, "stall": 95}
        names = xp.fired(values)
        self.assertEqual(names, ["repeat", "stall"])
        text = xp.advice(values, names)
        self.assertIn("7 lần", text)
        self.assertIn("95 lời gọi", text)
        self.assertIn("chuyển cấp", text)
        self.assertIn("không dừng", text)
        self.assertEqual(xp.fired({}), [])


def use(bid: str, name: str, inp: object) -> dict[str, Any]:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": bid, "name": name, "input": inp}]}}


def res(bid: str, text: object, error: bool = False) -> dict[str, Any]:
    block = {"type": "tool_result", "tool_use_id": bid, "content": text, **({"is_error": True} if error else {})}
    return {"type": "user", "message": {"content": [block]}}


def lines(*recs: object) -> bytes:
    return b"".join((r if isinstance(r, bytes) else json.dumps(r, ensure_ascii=False).encode()) + b"\n" for r in recs)


class ParseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, True))

    def write(self, data: bytes) -> Path:
        p = self.tmp / "t.jsonl"
        p.write_bytes(data)
        return p

    def test_parse_pairs_uses_with_results_and_skips_garbage(self) -> None:
        data = lines(
            use("a", "Bash", {"command": "ls"}),
            res("a", [{"type": "text", "text": "x"}]),
            use("b", "Read", {"file_path": f"{REPO}/ü.py"}),  # chưa có kết quả: bỏ
            b'not json "tool_use"',
            b'{"tool_result"',  # JSON cụt
            b'["tool_use"]',
            {"type": "user", "message": "tool_result"},
            {"type": "user", "message": {"content": "tool_result"}},
            {"type": "assistant", "message": {"content": ["tool_use", {"type": "tool_use", "id": 1}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": 2}, {"type": "text"}]}},
            res("c", "kết quả mồ côi"),
            use("a", "Bash", {"command": "khác"}),  # id lặp: giữ lần đầu
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "chỉ chữ"}]}},
        )
        calls, seen = xp.parse(xp.tail_lines(self.write(data), None))
        self.assertEqual([c.tool for c in calls], ["Bash"])
        self.assertEqual(seen, {"a"})
        self.assertEqual(calls[0].key, call("Bash", {"command": "ls"}).key)

    def test_tail_skips_partial_first_line_and_oversized(self) -> None:
        good = lines(use("a", "Bash", {"command": "ls"}), res("a", "x"))
        p = self.write(lines({"pad": "y" * 50}) + good)
        self.assertEqual(list(xp.tail_lines(p, len(good) + 5)), good.splitlines(keepends=True))
        big = b"z" * 900 + b"\n"
        p = self.write(big + good + b"q" * 900)  # dòng cuối quá trần, không xuống dòng
        self.assertEqual(list(xp.tail_lines(p, None, cap=300)), good.splitlines(keepends=True))
        self.assertEqual(list(xp.tail_lines(self.tmp, None)), [])  # thư mục
        self.assertEqual(list(xp.tail_lines(self.tmp / "thiếu", 10)), [])
        self.assertEqual(xp.parse(xp.tail_lines(self.write(b""), None)), ([], set()))


class HookTest(unittest.TestCase):
    """`on_hook`/`hook_main`: ghi sổ khi bật (observe), gợi ý opt-in (warn), tắt (off), fail-open; chỉ băm và số."""

    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.base, True))
        (self.base / "docs" / "autopilot").mkdir(parents=True)
        (self.base / "docs" / "autopilot" / "PLAN-x.md").write_text(PLAN, encoding="utf-8")
        self.session = self.base / "host" / "s1.jsonl"
        self.sub = self.session.with_suffix("") / "subagents" / "agent-ag1.jsonl"
        self.sub.parent.mkdir(parents=True)
        self.session.write_text("", encoding="utf-8")

    def transcript(self, calls: list[tuple[str, dict[str, Any], str, bool]], desc: str = "T-0042 việc") -> None:
        recs: list[object] = []
        for i, (name, inp, text, err) in enumerate(calls):
            recs += [use(f"u{i}", name, inp), res(f"u{i}", text, err)]
        self.sub.write_bytes(lines(*recs))
        meta = self.sub.with_name("agent-ag1.meta.json")
        meta.write_text(json.dumps({"agentType": "executor", "description": f"{desc} {CANARY}"}), encoding="utf-8")

    def payload(self, **extra: Any) -> dict[str, Any]:
        return {
            "session_id": "s1",
            "agent_id": "ag1",
            "agent_type": "executor",
            "transcript_path": str(self.session),
            "cwd": f"/x/{CANARY}",
            "tool_name": "Bash",
            "tool_use_id": "now",
            "tool_input": {"command": GATE},
            "error": f"Exit code 1\nFAIL: test_x {CANARY}\nAssertionError ở dòng 12",
            **extra,
        }

    def loop(self) -> list[tuple[str, dict[str, Any], str, bool]]:
        out: list[tuple[str, dict[str, Any], str, bool]] = []
        for i in range(2):
            out.append(
                ("Bash", {"command": GATE}, f"Exit code 1\nFAIL: test_x {CANARY}\nAssertionError ở dòng 12", True)
            )
            out.append(("Edit", {"file_path": f"{REPO}/a.py", "old_string": str(i), "new_string": "b"}, "ok", False))
        return out

    def ledger(self) -> list[dict[str, Any]]:
        folder = self.base / ".autopilot" / "slices"
        rows = []
        for f in sorted(folder.glob("*.jsonl")) if folder.is_dir() else []:
            rows += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
        return rows

    def raw_ledger(self) -> str:
        folder = self.base / ".autopilot" / "slices"
        return "".join(f.read_text(encoding="utf-8") for f in folder.glob("*.jsonl")) if folder.is_dir() else ""

    def test_observe_records_fired_signal_without_output(self) -> None:
        self.transcript(self.loop())
        out = xp.on_hook("failure", self.payload(), self.base, "observe")
        self.assertEqual(out, "")
        (ev,) = self.ledger()
        self.assertEqual((ev["kind"], ev["slice"], ev["source"]), ("progress", "PLAN-x/T-0042", "xt_progress"))
        self.assertEqual(ev["data"]["fired"], ["same_failure"])
        self.assertEqual((ev["data"]["values"]["same_failure"], ev["data"]["calls"]), (3, 5))
        self.assertEqual(
            (ev["data"]["hook"], ev["data"]["mode"], ev["data"]["role"]), ("failure", "observe", "executor")
        )
        self.assertTrue(ev["ref"].endswith(":5"))
        self.assertNotIn(CANARY, self.raw_ledger())
        self.assertNotIn(REPO, self.raw_ledger())

    def test_warn_merges_advice_into_triage_context(self) -> None:
        self.transcript(self.loop())
        prior = json.dumps(
            {"hookSpecificOutput": {"hookEventName": "PostToolUseFailure", "additionalContext": "TRIAGE"}}
        )
        out = json.loads(xp.on_hook("failure", self.payload(), self.base, "warn", prior))
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(ctx.startswith("TRIAGE\nTín hiệu tiến triển"))
        self.assertIn("cùng chữ ký lỗi 3 lần", ctx)
        self.assertEqual(len(self.ledger()), 1)

    def test_merge_variants(self) -> None:
        for prior in (
            "",
            "not json",
            "[1]",
            '{"hookSpecificOutput": 1}',
            '{"hookSpecificOutput": {"additionalContext": ""}}',
        ):
            got = json.loads(xp.merge(prior, "GỢI Ý"))
            self.assertEqual(got["hookSpecificOutput"]["additionalContext"], "GỢI Ý", prior)
            self.assertEqual(got["hookSpecificOutput"]["hookEventName"], "PostToolUseFailure")

    def test_quiet_when_nothing_fired_off_or_no_transcript(self) -> None:
        self.transcript(self.loop()[:1])
        self.assertEqual(xp.on_hook("failure", self.payload(), self.base, "warn"), "")
        self.transcript(self.loop())
        self.assertEqual(xp.on_hook("failure", self.payload(), self.base, "off"), "")
        no_path = {k: v for k, v in self.payload().items() if k != "transcript_path"}
        self.assertEqual(xp.on_hook("failure", no_path, self.base, "warn"), "")
        self.assertEqual(xp.on_hook("failure", self.payload(transcript_path=""), self.base, "warn"), "")
        self.assertEqual(self.ledger(), [])

    def test_payload_call_not_double_counted(self) -> None:
        self.transcript(self.loop())
        self.assertEqual(xp.on_hook("failure", self.payload(tool_use_id="u2"), self.base, "warn"), "")  # u2 đã có

    def test_stop_records_peak_summary_even_without_signal(self) -> None:
        self.transcript([("Read", {"file_path": f"{REPO}/a.py"}, "x", False)])
        self.assertEqual(xp.on_hook("stop", self.payload(agent_type="plugin:executor-deep"), self.base, "warn"), "")
        (ev,) = self.ledger()
        self.assertEqual((ev["data"]["hook"], ev["data"]["fired"], ev["data"]["role"]), ("stop", [], "executor-deep"))
        self.assertEqual(len(ev["ref"]), 12)

    def test_stop_empty_transcript_and_unattributable_runs_write_nothing(self) -> None:
        self.sub.write_bytes(b"")
        xp.on_hook("stop", self.payload(), self.base, "observe")
        self.transcript([("Read", {"file_path": "a"}, "x", False)], desc="T-0042 và T-0043")  # hai task
        xp.on_hook("stop", self.payload(), self.base, "observe")
        self.transcript([("Read", {"file_path": "a"}, "x", False)], desc="T-9999")  # ngoài PLAN
        xp.on_hook("stop", self.payload(), self.base, "observe")
        self.assertEqual(self.ledger(), [])

    def test_task_from_workdir_and_main_session(self) -> None:
        self.session.write_bytes(lines(use("m", "Read", {"file_path": "a"}), res("m", "x")))
        d = {"session_id": "s1", "transcript_path": str(self.session), "cwd": "/w/t0043"}
        xp.on_hook("stop", d, self.base, "observe")
        (ev,) = self.ledger()
        self.assertEqual((ev["slice"], ev["data"]["role"]), ("PLAN-x/T-0042", "main"))  # T-0043 cùng lát với T-0042

    def test_transcript_of(self) -> None:
        self.assertEqual(
            xp.transcript_of({"agent_transcript_path": "/a.jsonl", "transcript_path": "/b"}), Path("/a.jsonl")
        )
        self.assertEqual(
            xp.transcript_of({"transcript_path": "/s/x.jsonl", "agent_id": "q"}), Path("/s/x/subagents/agent-q.jsonl")
        )
        self.assertEqual(xp.transcript_of({"transcript_path": "/s/x.jsonl", "agent_id": "../q"}), Path("/s/x.jsonl"))
        self.assertEqual(xp.transcript_of({"transcript_path": "/s/x.jsonl", "agent_id": ""}), Path("/s/x.jsonl"))
        self.assertIsNone(xp.transcript_of({"transcript_path": 3}))

    def test_hook_main_fail_open(self) -> None:
        self.transcript(self.loop())
        env = {xp.ENV: "warn", "XT_PROGRESS_PRIOR": ""}
        self.assertIn("Tín hiệu", xp.hook_main("failure", self.base, json.dumps(self.payload()), env))
        for stdin in ("", "[1]", "null", "not json {"):
            self.assertEqual(xp.hook_main("failure", self.base, stdin, env), "", stdin)
        with unittest.mock.patch.object(xp, "on_hook", side_effect=OSError("hỏng")):
            self.assertEqual(xp.hook_main("failure", self.base, "{}", env), "")
        self.assertEqual(xp.hook_main("failure", self.base, json.dumps(self.payload()), {xp.ENV: "off"}), "")

    def test_ledger_write_failure_is_silent(self) -> None:
        self.transcript(self.loop())
        (self.base / ".autopilot").write_text("không phải thư mục", encoding="utf-8")
        self.assertEqual(xp.on_hook("failure", self.payload(), self.base, "observe"), "")


class ScanAndCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, True))
        sub = self.root / "s1" / "subagents"
        sub.mkdir(parents=True)
        recs: list[object] = []
        for i in range(6):
            recs += [use(f"a{i}", "Bash", {"command": "git status"}), res(f"a{i}", "M a.py")]
        recs += [use("g", "Bash", {"command": GATE}), res("g", "OK")]
        (sub / "agent-a.jsonl").write_bytes(lines(*recs))
        (sub / "agent-b.jsonl").write_bytes(lines(use("g", "Bash", {"command": GATE}), res("g", "FAIL", True)))
        (sub / "agent-c.jsonl").write_bytes(lines(use("r", "Read", {"file_path": "a"}), res("r", "x")))
        (self.root / "s1.jsonl").write_bytes(b"")  # phiên chính không có lời gọi: bỏ

    def test_scan_groups_by_outcome(self) -> None:
        got = xp.scan(self.root)
        self.assertEqual(sorted(got), ["subagent.green", "subagent.nogate", "subagent.red", "thresholds"])
        green = got["subagent.green"]
        self.assertEqual(
            (green["runs"], green["fired_runs"], green["repeat"]["max"], green["repeat"]["fired"]), (1, 1, 6, 1)
        )
        self.assertEqual(got["subagent.red"]["fired_runs"], 0)
        self.assertEqual(xp._pct([], 0.5), 0)
        self.assertEqual(xp._pct([3, 1, 2], 0.99), 3)

    def run_main(self, argv: list[str], stdin: str = "", tty: bool = False) -> tuple[int, str, str]:
        out, err, fake = io.StringIO(), io.StringIO(), io.StringIO(stdin)
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            unittest.mock.patch.object(fake, "isatty", return_value=tty),
            unittest.mock.patch.object(sys, "stdin", fake),
        ):
            code = xp.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_main(self) -> None:
        code, out, _ = self.run_main(["scan", "--transcripts", str(self.root)])
        self.assertEqual((code, json.loads(out)["thresholds"]), (0, xp.THRESHOLDS))
        code, _, err = self.run_main(["scan", "--project", str(self.root), "--transcripts", str(self.root / "không")])
        self.assertEqual(code, 2)
        self.assertIn("transcript", err)
        with unittest.mock.patch.object(xp.ingest, "default_transcripts", return_value=self.root):
            self.assertEqual(self.run_main(["scan"])[0], 0)
        self.assertEqual(self.run_main(["hook", "stop"], "rác"), (0, "", ""))
        self.assertEqual(self.run_main(["hook", "failure"], tty=True), (0, "", ""))
        with unittest.mock.patch.object(xp, "hook_main", return_value="{}"):
            self.assertEqual(self.run_main(["hook", "failure", "--project", str(self.root)], "{}"), (0, "{}\n", ""))

    def test_script_entrypoint(self) -> None:
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "xt_progress.py"), "scan", "--transcripts", str(self.root)],
            capture_output=True,
            text=True,
            timeout=120,
            env={k: v for k, v in os.environ.items() if k != xp.ENV},
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("subagent.green", r.stdout)


class RegistrationTest(unittest.TestCase):
    """Mô-đun vào trình cài, `.pyz` và `typecheck`; sổ lát nhận loại `progress` (tuỳ chọn, không vào mẫu số độ phủ)."""

    def test_registered(self) -> None:
        import xt_flow
        import xt_pack

        self.assertIn('"xt_progress.py"', (ROOT / "scripts" / "install.py").read_text(encoding="utf-8"))
        self.assertIn("xt_progress.py", xt_pack.ARTIFACT_SCRIPTS)
        self.assertIn("scripts/xt_progress.py", (ROOT / "xt.yaml").read_text(encoding="utf-8"))
        self.assertIn("progress", xt.SLICE_KINDS)
        self.assertIn("progress", xt_flow.OPTIONAL_SLICE_KINDS)
        self.assertEqual(xp.THRESHOLDS["same_failure"], xt.MAX_SAME_FAILURE)

    def test_readme_documents_env(self) -> None:
        self.assertIn(xp.ENV, (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
