"""T-5502 (SPEC-slice-ledger §2.9): nhập usage thật từ transcript của host vào sổ lát — đếm theo `message.id`, chịu định
dạng đổi, không định giá model ngoài bảng, luỹ đẳng, không rò nội dung (fixture tổng hợp có chuỗi mồi)."""

from __future__ import annotations

import argparse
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_cost_ingest as ci
import xt_flow
import xt_slice

CANARY = "SECRET-CANARY-7f3a"
SESSION = f"sess-{CANARY}-id"
PLAN = "# PLAN\n\n### Lát A\n- [ ] `T-0010` Đầu lát A — Gate: `true`\n- [ ] `T-0011` Sau — Gate: `true`\n"
TABLE = {
    "prices": {
        "source": "https://example.test/pricing",
        "as_of": "2026-12-11",
        "order": ["in", "cw5", "cw1h", "cr", "out"],
        "models": {
            "claude-opus-5-5": {"std": [4, 5, 8, 0.2, 20]},
            "claude-haiku-5-5": {
                "std": [0.1, 0.125, 0.2, 0.01, 0.5],
                "long": [0.5, 0.625, 1, 0.05, 2.5],
                "long_over": 100,
            },
        },
    }
}


def usage(inp=1, out=2, cr=0, cw5=0, cw1h=0, **extra):
    raw = {
        "input_tokens": inp,
        "output_tokens": out,
        "cache_read_input_tokens": cr,
        "cache_creation_input_tokens": cw5 + cw1h,
        "cache_creation": {"ephemeral_5m_input_tokens": cw5, "ephemeral_1h_input_tokens": cw1h},
        "speed": "standard",
        "inference_geo": "global",
    }
    return raw | extra


def assistant(mid, use, model="claude-opus-5-5", effort="high", version="2.1.341", content=None, **top):
    msg = {"id": mid, "model": model, "usage": use, "content": content or [{"type": "text", "text": f"nói {CANARY}"}]}
    return {"type": "assistant", "effort": effort, "version": version, "message": msg, "cwd": f"/x/{CANARY}", **top}


def tool_result(tid, content):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": content}]}}


def dump(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in rows), encoding="utf-8")


class Fixture(unittest.TestCase):
    """Dự án tạm có PLAN và định nghĩa agent; thư mục transcript tạm có tên chứa chuỗi mồi."""

    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.base = tmp / "proj"
        (self.base / "docs" / "autopilot").mkdir(parents=True)
        (self.base / "docs" / "autopilot" / "PLAN-x.md").write_text(PLAN, encoding="utf-8")
        agents = self.base / ".claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "executor.md").write_text("---\nname: executor\neffort: medium\n---\nthân\n", encoding="utf-8")
        (agents / "reviewer.md").write_text("không có frontmatter", encoding="utf-8")
        self.root = tmp / f"host-{CANARY}"
        self.prices_file = tmp / "tiers.json"
        self.prices_file.write_text(json.dumps(TABLE), encoding="utf-8")
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.base)}))

    def sub(self, name: str, rows: list, meta: dict | str) -> Path:
        path = self.root / SESSION / "subagents" / f"agent-{name}.jsonl"
        dump(path, rows)
        text = meta if isinstance(meta, str) else json.dumps(meta)
        path.with_name(f"agent-{name}.meta.json").write_text(text, encoding="utf-8")
        return path

    def standard(self) -> None:
        """Phiên chính + một subagent executor gán `T-0010`; `m1` lặp ba dòng (usage tích luỹ) và lặp ở subagent."""
        tool = [{"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": CANARY}}]
        dump(
            self.root / f"{SESSION}.jsonl",
            [
                {"type": "summary", "summary": CANARY},
                assistant("m1", usage(inp=1, out=1, cr=100)),
                assistant("m1", usage(inp=1, out=5, cr=100, cw1h=10)),
                assistant("m1", usage(inp=1, out=9, cr=100, cw1h=10)),
                '{"type": "assistant", hỏng ' + CANARY,
                tool_result("tu0", CANARY * 2),
            ],
        )
        self.sub(
            "a1",
            [
                assistant("m1", usage(inp=1, out=9, cr=100, cw1h=10)),
                assistant("m2", usage(inp=2, out=4, cr=900, cw5=50), effort="medium", content=tool),
                assistant("m2", usage(inp=2, out=4, cr=900, cw5=50), effort="medium", content=tool),
                tool_result("tu1", [{"type": "text", "text": "abcd"}, {"type": "image"}]),
                tool_result("tu1", "lặp"),
                assistant("m3", None, effort="medium", unknown_field={"x": CANARY}),
            ],
            {"agentType": "executor", "description": f"Làm T-0010 {CANARY} rồi báo", "finished": True},
        )

    def args(self, command="report", **kw) -> argparse.Namespace:
        base = {
            "command": command,
            "project": str(self.base),
            "transcripts": str(self.root),
            "prices": str(self.prices_file),
            "plan": None,
            "settle_minutes": 30.0,
            "dry_run": False,
            "json": True,
        }
        return argparse.Namespace(**(base | kw))

    def call(self, command="report", now=None, **kw) -> tuple[int, dict, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ci.run(self.args(command, **kw), now)
        return code, json.loads(out.getvalue()) if out.getvalue() else {}, out.getvalue() + err.getvalue()

    def costs(self) -> list[dict]:
        return [ev for ev in xt_slice.events(xt, self.base) if ev["kind"] == "cost"]

    def written_text(self) -> str:
        state = xt.state_dir(self.base)
        return "".join(p.read_text(encoding="utf-8") for p in state.rglob("*") if p.is_file()) if state.is_dir() else ""


class CountTest(Fixture):
    def test_message_id_counted_once_across_lines_and_main_and_subagent(self):
        self.standard()
        code, out, _ = self.call()
        self.assertEqual(code, 0)
        self.assertEqual(out["messages"], 3)
        # m1 thuộc phiên chính (gặp trước), usage bản lớn nhất; m2 một lần; m3 thiếu usage
        self.assertEqual(out["tokens"], {"in": 3, "cr": 1000, "cw5": 50, "cw1h": 10, "out": 13, "total": 1076})
        self.assertEqual(out["by_role"]["main"]["messages"], 1)
        self.assertEqual(out["by_role"]["executor"]["messages"], 2)
        self.assertEqual(out["cache_hit_rate"], round(1000 / 1063, 6))
        self.assertEqual(out["usage_missing"], 1)
        self.assertEqual(out["bad_lines"], 1)
        self.assertEqual(out["effort_by_role"], {"executor": {"medium": 2}, "main": {"high": 1}})
        self.assertEqual(out["host"], {"2.1.341": 3})
        self.assertEqual(
            out["runs"], {"total": 2, "closed": 1, "pending": 1, "attributed": 1, "unattributed": 0, "ambiguous": 0}
        )

    def test_larger_usage_later_replaces_and_smaller_does_not(self):
        dump(
            self.root / f"{SESSION}.jsonl",
            [
                assistant("m1", usage(out=9)),
                assistant("m1", usage(out=1)),
                assistant("m2", None),
                assistant("m2", usage()),
            ],
        )
        _, out, _ = self.call()
        self.assertEqual(out["tokens"]["out"], 11)
        self.assertEqual(out["usage_missing"], 0)

    def test_zero_denominator_is_not_measured(self):
        dump(self.root / f"{SESSION}.jsonl", [assistant("m1", usage(inp=0, out=3))])
        _, out, _ = self.call()
        self.assertEqual(out["cache_hit_rate"], "chưa đo")
        self.assertEqual(out["by_model"]["claude-opus-5-5"]["cache_hit_rate"], "chưa đo")

    def test_empty_root_reports_unknown_usd(self):
        self.root.mkdir()
        _, out, _ = self.call()
        self.assertEqual((out["messages"], out["usd_estimated"]), (0, {"value": None, "provenance": "unknown"}))
        self.assertEqual(out["cache_hit_rate"], "chưa đo")


class FormatTest(Fixture):
    def test_host_format_changes_are_counted_not_fatal(self):
        rows = [
            '["assistant"]',
            '{"type": "system", "note": "assistant"}',
            '{"type": "assistant", "message": "chuỗi"}',
            '{"type": "assistant", "message": {"model": "claude-opus-5-5"}}',
            '{"type": "user", "message": "tool_result"}',
            '{"type": "user", "message": {"content": [1, {"type": "text", "x": "tool_result"}]}}',
            "[" * 100000 + '"assistant"',
            assistant("m1", usage() | {"input_tokens": True}),
            assistant("m2", usage() | {"cache_creation": None}, model=None, effort=None, version="bản-lạ"),
            assistant("m3", usage(), model="Model Lạ!", effort="turbo", content="không phải danh sách"),
        ]
        dump(self.root / f"{SESSION}.jsonl", rows)
        _, out, _ = self.call()
        self.assertEqual(out["bad_lines"], 4)
        self.assertEqual(out["messages"], 3)
        self.assertEqual(out["usage_missing"], 1)  # m1 (kiểu bool); m2 ghi cache 0 nên vẫn đọc được
        self.assertEqual(set(out["by_model"]), {"claude-opus-5-5", "unknown", "other"})
        self.assertEqual(out["effort_by_role"]["main"], {"high": 1, "unknown": 1, "other": 1})
        self.assertEqual(out["host"], {"2.1.341": 2, "unknown": 1})

    def test_cache_write_without_ttl_split_is_missing_usage(self):
        raw = usage(cw5=5)
        del raw["cache_creation"]
        self.assertIsNone(ci.normalize(raw))
        self.assertIsNone(ci.normalize("x"))
        self.assertEqual(
            ci.normalize(usage(inp=1, out=2, cr=3, cw5=4, cw1h=5)), {"in": 1, "cr": 3, "cw5": 4, "cw1h": 5, "out": 2}
        )

    def test_meta_variants(self):
        big = self.root / "big.meta.json"
        big.parent.mkdir(parents=True)
        big.write_bytes(b" " * (ci.META_CAP + 1))
        self.assertEqual(ci.read_meta(big), {})
        bad = self.root / "bad.meta.json"
        bad.write_text("{", encoding="utf-8")
        self.assertEqual(ci.read_meta(bad), {})
        lst = self.root / "list.meta.json"
        lst.write_text("[]", encoding="utf-8")
        self.assertEqual(ci.read_meta(lst), {})
        self.assertEqual(ci.read_meta(self.root / "missing.meta.json"), {})

    def test_tool_names_and_result_lengths(self):
        content = [
            {"type": "tool_use", "id": "a", "name": "Read"},
            {"type": "tool_use", "id": "b", "name": "mcp__srv_" + CANARY},
            {"type": "tool_use", "id": "c", "name": "tên lạ"},
            {"type": "tool_use", "id": "a", "name": "Read"},
            "chuỗi",
        ]
        rows = [assistant("m1", usage(), content=content), tool_result("a", 5), tool_result("b", CANARY)]
        self.sub("t", rows, {"agentType": "executor", "description": "T-0010", "finished": True})
        self.call("ingest")
        data = self.costs()[0]["data"]
        self.assertEqual(data["tools"], {"Read": 1, "mcp": 1, "other": 1})
        self.assertEqual(data["tool_result_chars"], len(CANARY))

    def test_streaming_skips_oversized_lines_without_loading_file(self):
        path = self.root / f"{SESSION}.jsonl"
        big = json.dumps(assistant("big", usage(), content=[{"type": "text", "text": "x" * 5000}]))
        dump(path, [assistant("m1", usage()), big, assistant("m2", usage())])
        with path.open("a", encoding="utf-8") as fh:
            fh.write("y" * 5000)  # dòng cuối quá trần, không có xuống dòng
        scan = ci.Scan()
        run = ci.Run("k", "main", "main", frozenset(), True)
        with (
            unittest.mock.patch.object(Path, "read_bytes", side_effect=AssertionError("nạp cả tệp")),
            unittest.mock.patch.object(Path, "read_text", side_effect=AssertionError("nạp cả tệp")),
        ):
            ci.scan_file(path, run, scan, cap=2000)
        self.assertEqual((sorted(scan.msgs), scan.oversized_lines), (["m1", "m2"], 2))
        self.assertEqual(list(ci.iter_lines(path, cap=2000))[1], None)

    def test_group_keeps_newest_host(self):
        run = ci.Run("k", "main", "main", frozenset(), True)
        group = ci.Group(run, "m", "std")
        for host in ("2.1.9", "2.1.10", "2.1.2", None):
            group.add(ci.Msg(run, "m", "high", host, None, True))
        self.assertEqual((group.host, group.usage_missing, group.messages), ("2.1.10", 4, 4))

    def test_unreadable_file_is_counted(self):
        folder = self.root / "dir.jsonl"
        folder.mkdir(parents=True)
        scan = ci.Scan()
        ci.scan_file(folder, ci.Run("k", "main", "main", frozenset(), True), scan)
        self.assertEqual(scan.unreadable_files, 1)

    def test_closed_rules(self):
        path = self.root / "f.jsonl"
        dump(path, [])
        mtime = path.stat().st_mtime
        self.assertTrue(ci._closed({"finished": True}, path, 60, mtime))
        self.assertTrue(ci._closed({"stoppedByUser": True}, path, 60, mtime))
        self.assertFalse(ci._closed({"finished": False}, path, 60, mtime + 59))
        self.assertTrue(ci._closed({}, path, 60, mtime + 60))
        self.assertFalse(ci._closed({}, self.root / "missing", 0, mtime))

    def test_labels(self):
        self.assertEqual(ci._host("2.1.341"), "2.1.341")
        self.assertIsNone(ci._host(3))
        self.assertEqual(ci._label(None, ci.ROLE_RE), "unknown")
        self.assertEqual(ci._label(f"/x/{CANARY}", ci.ROLE_RE), "other")
        self.assertEqual(ci.project_slug(Path("/a/b.c_d")), "-a-b-c-d")
        self.assertEqual(ci.default_transcripts(Path("/a/b")), Path.home() / ".claude" / "projects" / "-a-b")


class PriceTest(Fixture):
    def test_out_of_table_model_is_unknown_and_slice_cost_is_unpriced(self):
        rows = [assistant("m1", usage(cr=10), model="claude-x-9")]
        self.sub("u", rows, {"agentType": "executor", "description": "T-0010", "finished": True})
        _, out, _ = self.call("ingest")
        data = self.costs()[0]["data"]
        self.assertNotIn("price", data)
        self.assertEqual(data["provenance"], {"tokens": "measured", "usd": "unknown", "task": "direct"})
        self.assertEqual(out["usd_estimated"], {"value": None, "provenance": "unknown"})
        self.assertEqual(xt_flow.cost_per_slice(xt_slice.events(xt, self.base)), (None, "unpriced"))

    def test_priced_event_feeds_slice_metrics(self):
        self.standard()
        code, out, _ = self.call("ingest")
        self.assertEqual((code, out["written"], out["skipped_existing"], out["write_failed"]), (0, 1, 0, 0))
        (event,) = self.costs()
        self.assertEqual(event["slice"], "PLAN-x/T-0010")
        self.assertEqual(event["source"], "xt_cost_ingest")
        self.assertRegex(event["ref"], r"^tx-[0-9a-f]{20}$")
        data = event["data"]
        self.assertEqual(data["tokens"], {"in": 2, "cr": 900, "cw5": 50, "cw1h": 0, "out": 4})
        self.assertEqual(
            (data["task"], data["role"], data["scope"], data["model"], data["band"]),
            ("T-0010", "executor", "subagent", "claude-opus-5-5", "std"),
        )
        self.assertEqual((data["messages"], data["usage_missing"], data["partial"]), (2, 1, True))
        self.assertEqual(data["effort"], {"medium": 2})
        self.assertEqual(data["effort_declared_at_ingest"], "medium")
        self.assertEqual(data["provenance"], {"tokens": "unknown", "usd": "estimated", "task": "direct"})
        self.assertNotIn("run_ts", data)  # fixture không có `timestamp`: không đoán, không thay bằng `at`
        self.assertEqual(data["price"]["as_of"], "2026-12-11")
        self.assertRegex(data["run"], r"^[0-9a-f]{12}$")
        usd, why = xt_flow.cost_per_slice(xt_slice.events(xt, self.base))
        self.assertEqual(usd, {"PLAN-x/T-0010": round((2 * 4 + 900 * 0.2 + 50 * 5 + 4 * 20) / 1e6, 6)})
        self.assertEqual(why, "partial")
        self.assertEqual(xt_flow.cache_hit_rate(xt_slice.events(xt, self.base)), (round(900 / 952, 6), ""))
        self.assertEqual(out["usd_estimated"]["provenance"], "estimated")

    def test_haiku_long_band_and_fast_mode_unknown(self):
        rows = [
            assistant("m1", usage(cr=50), model="claude-haiku-5-5"),
            assistant("m2", usage(cr=500), model="claude-haiku-5-5"),
            assistant("m3", usage(speed="fast")),
            assistant("m4", usage(inp=0, out=0, speed=None)),
        ]
        self.sub("h", rows, {"agentType": "executor", "description": "T-0011", "finished": True})
        _, out, _ = self.call("ingest")
        bands = sorted((e["data"]["model"], e["data"]["band"], "price" in e["data"]) for e in self.costs())
        expect = [
            ("claude-haiku-5-5", "long", True),
            ("claude-haiku-5-5", "std", True),
            ("claude-opus-5-5", "std", True),
            ("claude-opus-5-5", "unknown", False),
        ]
        self.assertEqual(bands, expect)
        self.assertEqual(self.costs()[0]["slice"], "PLAN-x/T-0010")
        self.assertEqual(out["usd_estimated"]["provenance"], "partial")

    def test_subscription_plan_has_no_usd(self):
        self.standard()
        _, out, _ = self.call("ingest", plan="max")
        data = self.costs()[0]["data"]
        self.assertEqual((data["plan"], data["provenance"]["usd"]), ("max", "unknown"))
        self.assertNotIn("price", data)
        self.assertEqual(out["usd_estimated"]["value"], None)

    def test_price_table_validation(self):
        p = self.prices_file
        cases = {
            "missing": None,
            "bad json": "{",
            "no block": {},
            "order": {"prices": TABLE["prices"] | {"order": ["out", "in", "cw5", "cw1h", "cr"]}},
            "source": {"prices": TABLE["prices"] | {"source": ""}},
            "as_of": {"prices": TABLE["prices"] | {"as_of": "11/12/2026"}},
        }
        for name, doc in cases.items():
            with self.subTest(name):
                p.unlink(missing_ok=True)
                if doc is not None:
                    p.write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")
                self.assertEqual(ci.load_prices(p), ci.Prices())
        rows = {
            "ok": {"std": [1, 2, 3, 4, 5]},
            "bool": {"std": [True, 2, 3, 4, 5]},
            "neg": {"std": [-1, 2, 3, 4, 5]},
            "short": {"std": [1, 2]},
            "notdict": [1, 2, 3, 4, 5],
            "long-no-over": {"std": [1, 2, 3, 4, 5], "long": [1, 2, 3, 4, 5]},
            "long-bool-over": {"std": [1, 2, 3, 4, 5], "long": [1, 2, 3, 4, 5], "long_over": True},
        }
        p.write_text(json.dumps({"prices": TABLE["prices"] | {"models": rows}}), encoding="utf-8")
        got = ci.load_prices(p).models
        self.assertEqual(sorted(got), ["long-bool-over", "long-no-over", "ok"])
        self.assertNotIn("long", got["long-no-over"])
        p.write_text(json.dumps({"prices": TABLE["prices"] | {"models": []}}), encoding="utf-8")
        self.assertEqual(ci.load_prices(p).models, {})
        self.assertIsNone(ci._price_row([1, 2, 3, 4, float("inf")]))

    def test_framework_table_prices_match_tier_prices(self):
        """Giá vào/ra của khối `prices` khớp giá bậc đã có trong cùng tệp (đối chiếu trước khi ghi, §2.9)."""
        table = ci.load_prices()
        self.assertEqual(table.as_of, "2026-12-11")
        doc = json.loads(ci.TABLE.read_text(encoding="utf-8"))
        for tier in ("bottom", "top-2", "top-1", "top"):
            item = doc["vendors"]["anthropic"][tier]
            first = item["price"].split(" ")[0].split("/")
            row = table.models[item["id"]]["std"]
            self.assertEqual((row["in"], row["out"]), (float(first[0]), float(first[1])))


class AttributionTest(Fixture):
    def test_task_id_extracted_without_rest_of_description(self):
        self.assertEqual(ci.task_ids(f"Làm T-1234 {CANARY}"), frozenset({"T-1234"}))
        self.assertEqual(ci.task_ids("T-12 và XT-1234x"), frozenset())
        self.assertEqual(ci.task_ids(None), frozenset())

    def test_ambiguous_unattributed_and_pending(self):
        meta = {"agentType": "executor", "finished": True}
        self.sub("amb", [assistant("a", usage())], meta | {"description": "T-0010 và T-0011"})
        self.sub("none", [assistant("b", usage())], meta | {"description": "không có ID"})
        self.sub("gone", [assistant("c", usage())], meta | {"description": "T-9999"})
        self.sub(
            "open", [assistant("d", usage())], {"agentType": "reviewer", "description": "T-0011", "finished": False}
        )
        self.sub("badmeta", [assistant("e", usage())], "{")
        _, out, _ = self.call("ingest")
        self.assertEqual(
            out["runs"], {"total": 5, "closed": 3, "pending": 2, "attributed": 0, "unattributed": 2, "ambiguous": 1}
        )
        self.assertEqual(out["written"], 0)
        _, out, _ = self.call("ingest", now=10**12)  # đủ lâu: lần chạy mở thành đã đóng
        self.assertEqual(out["written"], 1)
        data = self.costs()[0]["data"]
        self.assertIsNone(data["effort_declared_at_ingest"])  # reviewer.md không có frontmatter
        self.assertEqual(self.costs()[0]["slice"], "PLAN-x/T-0010")

    def test_state_plan_first_and_unreadable_plan(self):
        other = self.base / "plans" / "PLAN-y.md"
        other.parent.mkdir()
        other.write_text("- [ ] `T-0010` khác\n", encoding="utf-8")
        state = xt.state_dir(self.base)
        state.mkdir()
        (state / "state.json").write_text(json.dumps({"plan": "plans/PLAN-y.md"}), encoding="utf-8")
        (self.base / "docs" / "autopilot" / "PLAN-z.md").mkdir()
        index = ci.plan_index(self.base)
        self.assertEqual(index["T-0010"], other)
        self.assertEqual(index["T-0011"].name, "PLAN-x.md")

    def test_event_without_single_task_or_missing_agent_file(self):
        run = ci.Run("k", "nobody", "subagent", frozenset({"T-1", "T-2"}), True)
        group = ci.Group(run, "claude-opus-5-5", "std")
        data = ci.event_data(group, ci.Prices(), ci.declared_effort(self.base, "nobody", {}), None)
        self.assertNotIn("task", data)
        self.assertIsNone(data["effort_declared_at_ingest"])
        self.assertNotIn("partial", data)


class IngestTest(Fixture):
    def test_idempotent_and_dry_run_writes_nothing(self):
        self.standard()
        _, out, _ = self.call("ingest", dry_run=True)
        self.assertEqual(out["events_planned"], 1)
        self.assertNotIn("written", out)
        self.assertEqual(self.costs(), [])
        self.call("ingest")
        _, out, _ = self.call("ingest")
        self.assertEqual((out["written"], out["skipped_existing"]), (0, 1))
        self.assertEqual(len(self.costs()), 1)

    def test_write_failure_exit_1(self):
        self.standard()
        with unittest.mock.patch.object(xt, "slice_append", return_value=False):
            code, out, _ = self.call("ingest")
        self.assertEqual((code, out["write_failed"]), (1, 1))

    def test_canary_never_leaks(self):
        self.standard()
        for kw in ({}, {"dry_run": True}):
            _, _, text = self.call("ingest", **kw)
            self.assertNotIn(CANARY, text)
        self.assertNotIn(CANARY, self.written_text())
        self.assertTrue(self.written_text())
        env = {**os.environ, "HOME": str(self.root.parent)}
        cmd = [sys.executable, str(ROOT / "scripts" / "xt_cost_ingest.py"), "report", "--transcripts", str(self.root)]
        r = subprocess.run([*cmd, "--project", str(self.base)], capture_output=True, text=True, env=env, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(CANARY, r.stdout + r.stderr)
        self.assertEqual(json.loads(r.stdout)["messages"], 3)
        r = subprocess.run([*cmd, "--project", str(self.base / "nope")], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(CANARY, r.stdout + r.stderr)

    def test_main_argument_errors_and_default_table(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(ci.main(["report", "--settle-minutes", "nan"]), 2)
            self.assertEqual(ci.main(["report", "--settle-minutes", "-1"]), 2)
            self.assertEqual(ci.main(["report", "--project", str(self.base), "--transcripts", str(self.root)]), 2)
        self.root.mkdir()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = ci.main(["report", "--project", str(self.base), "--transcripts", str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["prices"]["as_of"], "2026-12-11")


def ts(hhmm: str, day: str = "2026-12-11", zone: str = "Z") -> str:
    return f"{day}T{hhmm}:00.123{zone}"


def at(hhmm: str) -> str:
    return f"2026-12-11T{hhmm}:00+00:00"


class WorkdirTest(Fixture):
    """T-5508 (§2.10): `run_ts`, gán theo nhánh/thư mục làm việc và cửa sổ runs.jsonl, mơ hồ không ép, không rò."""

    def runs(self) -> None:
        rows = [
            {"task": "T-0010", "exit_code": 0, "started": at("08:00"), "finished": at("08:10")},
            {"task": "T-0010", "exit_code": 1, "started": at("09:00"), "finished": at("09:05")},  # sau xanh: không nới
            {"task": "T-0011", "exit_code": 1, "started": at("08:05"), "finished": at("08:20")},
            {"task": "T-0011", "exit_code": 0, "finished": at("08:30")},  # thiếu `started`: lấy `finished`
            {"task": "T-0099", "exit_code": 1, "started": at("10:00"), "finished": at("10:10")},  # chưa xanh
            {"task": "T-0099", "exit_code": 1, "started": at("10:20"), "finished": at("10:40")},
            {"task": "T-0012", "exit_code": 0, "finished": "không phải ngày"},
            {"task": "X-1", "exit_code": 0, "finished": at("08:00")},
        ]
        state = xt.state_dir(self.base)
        state.mkdir(exist_ok=True)
        (state / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def test_windows_from_runs(self):
        self.runs()
        wins = ci.task_windows(xt.read_runs(self.base))
        got = [(w.task, w.start.strftime("%H:%M"), w.end.strftime("%H:%M")) for w in wins]
        self.assertEqual(
            got, [("T-0010", "08:00", "08:10"), ("T-0011", "08:05", "08:30"), ("T-0099", "10:00", "10:40")]
        )
        self.assertEqual(ci.task_windows([{"task": 5, "finished": at("08:00")}]), [])

    def test_covering_inclusive_bounds_and_sweep(self):
        self.runs()
        wins = ci.task_windows(xt.read_runs(self.base))
        times = [xt._deploy_utc(at(h)) for h in ("07:59", "08:00", "08:07", "08:25", "08:30", "08:31", "10:40")]
        cover = ci.covering([t for t in times if t is not None], wins)
        self.assertEqual(
            [sorted(cover[t]) for t in times if t is not None],
            [[], ["T-0010"], ["T-0010", "T-0011"], ["T-0011"], ["T-0011"], [], ["T-0099"]],
        )

    def test_run_ts_first_last_and_non_utc_ignored(self):
        rows = [
            assistant("m1", usage(), timestamp=ts("09:30")),
            assistant("m1", usage(), timestamp=ts("09:00")),
            assistant("m2", usage(), timestamp=ts("09:10", zone="+07:00")),  # không phải UTC: bỏ
            assistant("m3", usage()),
        ]
        self.sub("a", rows, {"agentType": "executor", "description": "T-0010", "finished": True})
        self.call("ingest")
        (event,) = self.costs()
        self.assertEqual(
            event["data"]["run_ts"],
            {"first": "2026-12-11T09:00:00.123000+00:00", "last": "2026-12-11T09:30:00.123000+00:00"},
        )

    def test_branch_attribution_writes_only_task_code(self):
        rows = [
            assistant("m1", usage(), gitBranch=f"feat/{CANARY}-t0011", cwd=f"/w/{CANARY}/t0011", timestamp=ts("12:00")),
            assistant("m2", usage(), gitBranch="main", cwd=f"/w/{CANARY}/T-0011/scripts", timestamp=ts("12:05")),
        ]
        dump(self.root / f"{SESSION}.jsonl", rows)
        code, out, text = self.call("ingest", now=10**12)
        self.assertEqual(code, 0)
        (event,) = self.costs()
        data = event["data"]
        self.assertEqual(
            (event["slice"], data["task"], data["provenance"]["task"]), ("PLAN-x/T-0010", "T-0011", "branch")
        )
        self.assertEqual((data["scope"], data["messages"]), ("main", 2))
        self.assertEqual(out["events_planned_by_provenance"], {"direct": 0, "branch": 1, "window": 0})
        self.assertEqual(out["by_provenance"]["branch"]["runs"], 1)
        for leak in (CANARY, "feat/", "/w/", "scripts"):
            self.assertNotIn(leak, text)
            self.assertNotIn(leak, self.written_text())

    def test_direct_not_overridden_and_cost_id_unchanged(self):
        rows = [assistant("m1", usage(), gitBranch="fix/t0011-x", timestamp=ts("08:07"))]
        path = self.sub("d", rows, {"agentType": "executor", "description": "Làm T-0010", "finished": True})
        self.runs()
        self.call("ingest")
        (event,) = self.costs()
        self.assertEqual((event["data"]["task"], event["data"]["provenance"]["task"]), ("T-0010", "direct"))
        run = ci.Run(path.relative_to(self.root).as_posix(), "executor", "subagent", frozenset({"T-0010"}), True)
        self.assertEqual(event["ref"], ci.Group(run, "claude-opus-5-5", "std", prov="direct", task="T-0010").cost_id)
        self.assertEqual(event["ref"], ci.Group(run, "claude-opus-5-5", "std").cost_id)  # công thức §2.9

    def test_ambiguous_is_not_split_and_window_attributes(self):
        self.runs()
        rows = [
            assistant("a1", usage(), gitBranch="feat/x-t0010", cwd="/w/t0011", timestamp=ts("12:00")),  # hai mã
            assistant("a2", usage(), timestamp=ts("08:07")),  # hai cửa sổ chồng
            assistant("a3", usage(), gitBranch="feat/x-t0010", timestamp=ts("08:25")),  # nhánh A, cửa sổ B
            assistant("w1", usage(out=7), timestamp=ts("08:25")),
            assistant("w2", usage(out=7), timestamp=at("08:30")),  # đúng biên đóng: tính
            assistant("n1", usage(), timestamp=ts("08:31")),
            assistant("n2", usage()),
            assistant("b1", usage(), gitBranch="feat/x-t0010", timestamp=ts("08:03")),  # nhánh A, cửa sổ A
            assistant("o1", usage(), timestamp=ts("10:30")),  # cửa sổ task chưa xanh, ngoài PLAN: không ghi
        ]
        dump(self.root / f"{SESSION}.jsonl", rows)
        _, out, _ = self.call("ingest", now=10**12)
        got = sorted((e["data"]["provenance"]["task"], e["data"]["task"], e["data"]["messages"]) for e in self.costs())
        self.assertEqual(got, [("branch", "T-0010", 1), ("window", "T-0011", 2)])
        prov = out["by_provenance"]
        self.assertEqual((prov["ambiguous"]["groups"], prov["none"]["groups"], prov["window"]["groups"]), (1, 1, 2))
        self.assertEqual(prov["ambiguous"]["tokens"], 9)
        self.assertEqual(out["run_ts_missing"], 0)  # n2 không có thời điểm nhưng nhóm `none` có n1
        self.assertEqual(out["written"], 2)

    def test_old_event_without_run_ts_is_not_rewritten(self):
        self.sub(
            "a", [assistant("m1", usage(), timestamp=ts("09:00"))], {"agentType": "executor", "description": "T-0010"}
        )
        sid, cid, data = self.planned()
        old = {k: v for k, v in data.items() if k != "run_ts"}
        self.assertTrue(xt.slice_append(self.base, sid, "cost", ci.SOURCE, cid, old))
        _, out, _ = self.call("ingest", dry_run=True, now=10**12)
        self.assertEqual(out["existing_without_run_ts"], 1)
        _, out, _ = self.call("ingest", now=10**12)
        self.assertEqual((out["written"], out["skipped_existing"], out["existing_without_run_ts"]), (0, 1, 1))
        self.assertEqual(len(self.costs()), 1)
        self.assertNotIn("run_ts", self.costs()[0]["data"])  # sổ chỉ thêm: không sửa tại chỗ
        self.assertTrue(xt.slice_append(self.base, sid, "cost", ci.SOURCE, cid, data))  # lặp có `run_ts` (đua)
        self.assertTrue(xt.slice_append(self.base, sid, "merged", "pr next", "7", {"merge_sha": "a" * 40}))
        self.assertEqual(ci.ledger_costs(self.base), {cid: True})

    def planned(self) -> tuple[str, str, dict]:
        scan = ci.scan_root(self.root, 0.0, 10**12)
        prices = ci.load_prices(self.prices_file)
        grouped = ci.groups(scan, prices)
        (event,) = ci.plan_writes(self.base, scan, grouped, prices, None).events
        return event

    def test_concurrent_ingest_counts_once(self):
        """Hai `ingest` chạy cùng lúc: đọc lại mỗi `cost_id` một lần (§2.4), tổng tiền không nhân đôi."""
        self.standard()
        rows = [assistant("m9", usage(out=3), gitBranch="feat/x-t0011", timestamp=ts("12:00"))]
        dump(self.root / f"{SESSION}-2.jsonl", rows)
        os.utime(self.root / f"{SESSION}-2.jsonl", (0, 0))
        os.utime(self.root / f"{SESSION}.jsonl", (0, 0))
        cmd = [sys.executable, str(ROOT / "scripts" / "xt_cost_ingest.py"), "ingest", "--json"]
        cmd += ["--project", str(self.base), "--transcripts", str(self.root), "--prices", str(self.prices_file)]
        procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
        outs = [p.communicate(timeout=60) for p in procs]
        self.assertEqual([p.returncode for p in procs], [0, 0], outs)
        for so, se in outs:
            self.assertNotIn(CANARY, so + se)
        refs = [e["ref"] for e in self.costs()]
        self.assertEqual(len(set(refs)), 2)  # direct T-0010 (subagent) và branch T-0011 (phiên thứ hai)
        events = xt_slice.events(xt, self.base)
        self.assertEqual(len(xt_flow._costs(events)), len(set(refs)))


CWD = f"/x/{CANARY}"


def use(tid, name, **inp):
    return {"type": "tool_use", "id": tid, "name": name, "input": inp}


class ReadTest(Fixture):
    """T-5505 (CE-05): đọc lặp cùng tệp trong một lần chạy và cỡ tool output — chỉ số và đường tương đối trong thư mục
    làm việc; cùng định nghĩa CE-01 (`reread` = lần đọc trừ lần đọc đầu mỗi cặp lần chạy × tệp)."""

    def calls(self, blocks, name="a", role="executor"):
        rows = [assistant(f"{name}{i}", usage(), content=[b]) for i, b in enumerate(blocks)]
        self.sub(name, rows, {"agentType": role, "description": "T-0010", "finished": True})

    def test_kinds_split_paging_edit_bash_and_true_repeat(self):
        f = f"{CWD}/src/a.py"
        self.calls(
            [
                use("r1", "Read", file_path=f),  # first
                use("r2", "Read", file_path=f),  # repeat: không đổi gì giữa hai lần
                use("r3", "Read", file_path=f, offset=200, limit=100),  # paged
                use("r3", "Read", file_path=f, offset=200, limit=100),  # cùng id lặp ở dòng khác: đếm một lần
                use("b1", "Bash", command=CANARY),
                use("r4", "Read", file_path=f),  # after_bash
                use("e1", "Edit", file_path=f),
                use("r5", "Read", file_path=f, offset=200, limit=100),  # after_edit
                use("r6", "Read", file_path=f, offset=200, limit=100),  # repeat
                use("w1", "Write", file_path=f"{CWD}/khác.py"),  # sửa tệp khác không làm mới tệp này
                use("r7", "Read", file_path=f, offset=200, limit=100),  # repeat
                use("r8", "Read", file_path="/etc/hosts"),  # outside
                use("r9", "Read", file_path=f"{CWD}/../{CANARY}.md"),  # thoát thư mục: outside
                use("r10", "Read", file_path="tương-đối.md"),  # không tuyệt đối: outside
                use("r11", "Read", file_path=f"{CWD}/tài-liệu {CANARY}.md"),  # trong repo, tên lạ: đếm, in `other`
                use("r12", "Read"),  # thiếu input: outside
            ]
        )
        _, out, text = self.call()
        reads = out["reads"]
        want = {"first": 2, "paged": 1, "after_edit": 1, "after_bash": 1, "repeat": 3, "outside": 4}
        self.assertEqual({k: reads[k] for k in want}, want)
        self.assertEqual((reads["in_repo"], reads["reread"]), (8, 6))
        self.assertEqual((reads["reread_share"], reads["repeat_share"]), (0.75, 0.375))
        self.assertEqual(reads["by_role"]["executor"]["reread"], 6)
        self.assertEqual([r["path"] for r in reads["top_files"]], ["src/a.py", "other"])
        self.assertEqual(reads["top_files"][0]["repeat"], 3)
        self.assertNotIn(CANARY, text)  # cwd, tên tệp lạ, lệnh Bash không lộ

    def test_runs_are_separate_and_empty_is_not_measured(self):
        self.root.mkdir()
        _, out, _ = self.call()
        self.assertEqual(out["reads"]["reread_share"], "chưa đo")
        self.assertEqual((out["reads"]["top_files"], out["tool_output"]["over_1m"]["chars_share"]), ([], "chưa đo"))
        f = f"{CWD}/b.md"
        self.calls([use("x1", "Read", file_path=f)], name="a")
        self.calls([use("y1", "Read", file_path=f)], name="b", role="reviewer")
        _, out, _ = self.call()
        self.assertEqual((out["reads"]["first"], out["reads"]["reread"]), (2, 0))  # mỗi lần chạy đọc đầu một lần
        self.assertEqual(sorted(out["reads"]["by_role"]), ["executor", "reviewer"])

    def test_rel_path_edges(self):
        self.assertEqual(ci.rel_path(f"{CWD}/a/./b.py", CWD + "/"), "a/b.py")
        self.assertEqual(ci.rel_path(f"{CWD}/a/../../x", CWD), None)
        self.assertIsNone(ci.rel_path(f"{CWD}x/a.py", CWD))  # tiền tố chuỗi không phải thư mục
        self.assertIsNone(ci.rel_path("/a.py", "tương-đối"))
        self.assertIsNone(ci.rel_path(None, CWD))
        self.assertEqual(ci.rel_path(f"{CWD}/" + "a/" * 3000 + "b", CWD), "other")  # quá dài: không in

    def test_tool_output_bands(self):
        blocks = [use(t, "Bash", command="x") for t in ("t1", "t2", "t3", "t4")]
        rows = [assistant(f"m{i}", usage(), content=[b]) for i, b in enumerate(blocks)]
        rows += [tool_result("t1", "a" * 5), tool_result("t2", "a" * 10_001), tool_result("t3", "Ổ" * 1_000_001)]
        rows += [tool_result("t3", "lặp"), tool_result("t4", [{"type": "text", "text": "b" * 10_000}])]
        dump(self.root / f"{SESSION}.jsonl", rows)
        _, out, _ = self.call()
        total = 5 + 10_001 + 1_000_001 + 10_000
        self.assertEqual((out["tool_output"]["results"], out["tool_output"]["chars"]), (4, total))
        self.assertEqual(
            out["tool_output"]["over_10k"], {"results": 1, "chars": 10_001, "chars_share": round(10_001 / total, 6)}
        )
        self.assertEqual(out["tool_output"]["over_1m"]["results"], 1)  # ngưỡng là "lớn hơn": đúng 10 000 không tính
        self.assertEqual(out["tool_output"]["over_1m"]["chars_share"], round(1_000_001 / total, 6))

    def test_concurrent_reports_agree(self):
        """Hai `report` song song trên cùng transcript cho cùng số đọc lặp (bộ đếm không có trạng thái dùng chung)."""
        f = f"{CWD}/c.py"
        self.calls([use("r1", "Read", file_path=f), use("r2", "Read", file_path=f)])
        cmd = [sys.executable, str(ROOT / "scripts" / "xt_cost_ingest.py"), "report", "--json"]
        cmd += ["--project", str(self.base), "--transcripts", str(self.root), "--prices", str(self.prices_file)]
        procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
        outs = [p.communicate(timeout=60) for p in procs]
        self.assertEqual([p.returncode for p in procs], [0, 0], outs)
        reads = [json.loads(so)["reads"] for so, _ in outs]
        self.assertEqual(reads[0], reads[1])
        self.assertEqual(reads[0]["repeat"], 1)


if __name__ == "__main__":
    unittest.main()
