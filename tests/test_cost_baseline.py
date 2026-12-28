"""T-5503 (CE-03): baseline chi phí agent — KPI chi phí / task hoàn thành trên fixture tổng hợp (retry, huỷ, rework, task
không có chi phí, mơ hồ, chưa định giá), mẫu số 0 → `chưa đo`, null không thành 0, bộ kiểm `check` của baseline.py,
tất định, không rò chuỗi mồi, đối chiếu hai thước đo executor-deep."""

from __future__ import annotations

import contextlib
import datetime
import io
import json
import runpy
import sys
import subprocess
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt_cost_ingest as ci

from xt_eng import baseline as bl
from xt_eng import cost_baseline as cb

SHA = "c" * 40
CANARY = "SECRET-CANARY-5503"
SESSION = f"sess-{CANARY}"
PRICE = {
    "usd_per_mtok_in": 4,
    "usd_per_mtok_cache_read": 0.2,
    "usd_per_mtok_cache_write_5m": 5,
    "usd_per_mtok_out": 20,
    "source": "https://example.test/pricing",
    "as_of": "2026-12-11",
}  # thiếu giá ghi 1 giờ: lớp 0 token không cần giá
TABLE = {
    "prices": {
        "source": "https://example.test/pricing",
        "as_of": "2026-12-11",
        "order": ["in", "cw5", "cw1h", "cr", "out"],
        "models": {"claude-opus-5-5": {"std": [4, 5, 8, 0.2, 20]}},
    }
}
PLAN_A = (
    "# PLAN A\n\n### Lát A\n"
    "- [x] `T-0010` Sâu (exec: deep) — Gate: `true`\n"
    "- [x] `T-0011` Thường — Gate: `true`\n"
    "- [x] `T-0012` Không có chi phí — Gate: `true`\n"
    "- [ ] `T-0013` Còn mở — Gate: `true`\n"
)
PLAN_B = "# PLAN B\n- [x] `T-0020` Chuyển cấp — Gate: `true`\n- [x] `T-0021` Ghi đè — Gate: `true`\n"
PLAN_C = "# PLAN C\n- [x] `T-0030` Chỉ khoản chưa định giá — Gate: `true`\n"
SL_A = "PLAN-a/T-0010"


def out_tokens(usd: float, cr: int = 0) -> dict[str, int]:
    """Token ra đúng `usd` theo giá Opus 5.5 (20 USD/MTok), cộng đọc cache `cr`."""
    return {"in": 0, "cr": cr, "cw5": 0, "cw1h": 0, "out": int(usd * 50_000)}


def cost(
    ref: str, data: dict[str, object], *, sl: str = SL_A, source: str = ci.SOURCE, at: str = "2026-12-11T09:00:00+00:00"
) -> dict[str, object]:
    return {"schema": 1, "slice": sl, "kind": "cost", "at": at, "source": source, "ref": ref, "data": data}


def ingest(task: object, role: str, run: str, tokens: dict[str, int], **kw: object) -> dict[str, object]:
    data: dict[str, object] = {"task": task, "role": role, "run": run, "tokens": tokens, "scope": "subagent"}
    data |= {"model": "claude-opus-5-5", "price": PRICE}
    data.update(kw)
    return {k: v for k, v in data.items() if v is not None}


def usage(out: int) -> dict[str, object]:
    return {
        "input_tokens": 0,
        "output_tokens": out,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0},
        "speed": "standard",
        "inference_geo": "global",
    }


def assistant(mid: str, usd: float, model: str = "claude-opus-5-5") -> dict[str, object]:
    msg = {
        "id": mid,
        "model": model,
        "usage": usage(int(usd * 50_000)),
        "content": [{"type": "text", "text": CANARY}],
    }
    return {"type": "assistant", "effort": "high", "version": "2.1.341", "message": msg, "cwd": f"/home/{CANARY}"}


def write_lines(path: Path, rows: Sequence[object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def fake_runner(argv: Sequence[str], cwd: Path) -> bl.Run:
    return bl.Run(" ".join(argv), 0, 0.0, 0.0, SHA + "\n")


class Project:
    """Dự án tạm: ba PLAN, sổ lát, runs.jsonl, state; thư mục transcript tạm (tên có chuỗi mồi)."""

    def __init__(self, tmp: Path) -> None:
        self.base = tmp / "proj"
        plans = self.base / "docs" / "autopilot"
        plans.mkdir(parents=True)
        for name, text in (("a", PLAN_A), ("b", PLAN_B), ("c", PLAN_C)):
            (plans / f"PLAN-{name}.md").write_text(text, encoding="utf-8")
        (plans / "PLAN-hong.md").mkdir()  # PLAN không đọc được: bỏ qua, không ném
        self.state = self.base / ".autopilot"
        write_lines(self.state / "state.json", [])
        (self.state / "state.json").write_text(json.dumps({"plan": "docs/autopilot/PLAN-b.md"}), encoding="utf-8")
        self.root = tmp / f"host-{CANARY}"
        self.prices = tmp / "tiers.json"
        self.prices.write_text(json.dumps(TABLE), encoding="utf-8")

    def runs(self) -> None:
        def row(task: str, code: int, finished: str | None, executor: str | None = None) -> dict[str, object]:
            return {"task": task, "exit_code": code, "finished": finished, "executor": executor}

        write_lines(
            self.state / "runs.jsonl",
            [
                row("T-0011", 1, "2026-12-10T11:00:00+00:00"),  # đỏ sau lần xanh đầu = rework
                row("T-0011", 0, "2026-12-10T10:00:00+00:00"),
                row("T-0010", 1, None),
                row(
                    "T-0010", 1, "2026-12-10T08:00:00+00:00", "executor-deep"
                ),  # đỏ của tầng sâu: không tính chuyển cấp
                row("T-0010", 0, "2026-12-10T09:00:00+00:00"),
                row("T-0020", 1, "2026-12-09T01:00:00+00:00", "executor"),
                row("T-0020", 1, "2026-12-09T02:00:00+00:00"),
                row("T-0020", 0, "2026-12-09T03:00:00+00:00"),
            ],
        )

    def ledger(self, v_cost_id: str = "tx-v") -> None:
        c1 = cost("c1", ingest("T-0010", "executor-deep", "r1", out_tokens(10, cr=10_000_000)))  # 10 + 2 USD
        rows = [
            c1,
            c1,  # ghi lặp cùng `cost_id`: tính một lần
            cost("c2", ingest("T-0010", "executor-deep", "r2", out_tokens(5))),  # retry tầng sâu
            cost("c3", ingest("T-0010", "reviewer", "r3", out_tokens(2))),
            cost("c4", ingest("T-0011", "executor", "r4", out_tokens(3), outcome="cancelled")),  # huỷ
            cost(
                "c5",
                {"usd": 4.0, "outcome": "red", "exit_code": 1, "task": "T-0011"},
                source="loop record",
                at="2026-12-10T12:00:00+00:00",
            ),  # đỏ sau khi xong: rework
            cost("c6", ingest("T-0030", "executor", "r6", {"out": 10}, model="other", price=None), sl="PLAN-c/T-0030"),
            cost("c7", ingest("T-0013", "executor-deep", "r7", out_tokens(1))),  # task chưa xong: ngoài KPI
            cost(v_cost_id, ingest("T-0020", "executor-deep", "r8", out_tokens(6)), sl="PLAN-b/T-0020"),
            cost("c9", ingest("T-0021", "executor-deep", "r9", out_tokens(2)), sl="PLAN-b/T-0021"),
            cost(
                "c10", ingest("T-0099", "executor-deep", "r10", out_tokens(1), plan="max")
            ),  # thuê bao, task ngoài PLAN
            cost(
                "c11", ingest("oops", "executor", "r11", {"in": True, "out": -5}, price=None)
            ),  # T-ID hỏng, token hỏng
            cost("c12", ingest("T-0013", "executor", "r12", {"out": 0}, price=None)),  # 0 token: 0 thật
            {
                "schema": 1,
                "slice": SL_A,
                "kind": "merged",
                "at": "2026-12-11T10:00:00+00:00",
                "source": "pr next",
                "ref": "7",
                "data": {},
            },
        ]
        slices = self.state / "slices"
        for sl in sorted({str(r["slice"]) for r in rows}):
            write_lines(slices / (sl.replace("/", "__") + ".jsonl"), [r for r in rows if r["slice"] == sl])
        (slices / "PLAN-x__T-1.jsonl").write_text("không phải json\n", encoding="utf-8")

    def sub(self, name: str, agent: str, desc: str, rows: Sequence[object]) -> Path:
        path = self.root / SESSION / "subagents" / f"agent-{name}.jsonl"
        write_lines(path, rows)
        meta = {"agentType": agent, "description": desc, "finished": True}
        path.with_name(f"agent-{name}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return path

    def transcripts(self) -> str:
        """Phiên chính 20 USD; năm subagent: không T-ID, mơ hồ, ngoài PLAN, chưa nhập, đã nhập (token lớn hơn sổ)."""
        write_lines(self.root / f"{SESSION}.jsonl", [assistant("m0", 20)])
        self.sub("x", "executor-deep", f"không có mã {CANARY}", [assistant("mx", 5)])
        self.sub("y", "reviewer-alt", "T-0010 và T-0011", [assistant("my", 1)])
        self.sub("z", "executor", "Làm T-9999", [assistant("mz", 1)])
        self.sub("w", "executor-deep", "Làm T-0010", [assistant("mw", 2)])
        self.sub("v", "executor-deep", "Làm T-0020", [assistant("mv", 8)])
        scan = ci.scan_root(self.root, 0.0, 0.0)
        return next(g.cost_id for g in ci.groups(scan, ci.Prices()) if g.run.key.endswith("agent-v.jsonl"))

    def full(self) -> None:
        self.runs()
        self.ledger(self.transcripts())


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.p = Project(tmp)
        self.tmp = tmp

    def build(self, tx: bool = True, runner: bl.Runner = fake_runner) -> dict[str, Any]:
        return cb.build(self.p.base, self.p.root if tx else None, ci.load_prices(self.p.prices), runner)

    def idx(self, rep: dict[str, Any]) -> dict[str, dict[str, Any]]:
        return {str(m["name"]): m for m in rep["metrics"]}


class KpiTest(Base):
    def setUp(self) -> None:
        super().setUp()
        self.p.full()
        self.rep = self.build()
        self.m = self.idx(self.rep)

    def test_archiving_plan_preserves_cost_index(self) -> None:
        plans = self.p.base / "docs/autopilot"
        archive = self.p.base / "docs/archive/autopilot"
        archive.mkdir(parents=True)
        before = cb.task_index(self.p.base)
        (plans / "PLAN-a.md").rename(archive / "PLAN-a.md")
        (archive / "PLAN-0.md").write_text(PLAN_C, encoding="utf-8")
        self.assertEqual(cb.task_index(self.p.base), before)
        self.assertEqual(self.idx(self.build()), self.m)

    def test_numerator_and_denominator(self) -> None:
        k = self.m["kpi.usd_per_completed_task"]
        # T-0010: 12 + 5 + 2 (retry + review), T-0011: 3 (huỷ) + 4 (rework), T-0020: 6, T-0021: 2, T-0030: chưa định giá
        self.assertEqual(k["numerator_usd"], 34.0)
        self.assertEqual(k["denominator"], 5)
        self.assertEqual(k["value"], 6.8)
        self.assertEqual(k["completed_tasks"], 6)
        self.assertEqual(k["unpriced"], 1)
        self.assertEqual(k["status"], bl.MEASURED)
        self.assertEqual(self.m["kpi.completed_tasks_without_cost"]["value"], 1)  # T-0012
        self.assertEqual(self.m["kpi.completed_tasks_without_cost"]["denominator"], 6)

    def test_breakdown(self) -> None:
        self.assertEqual(self.m["kpi.task_usd.p50"]["value"], 6.0)  # [2, 6, 7, 19]
        self.assertEqual(self.m["kpi.task_usd.p90"]["reason"], "dưới 10 mẫu")
        self.assertEqual(self.m["kpi.outcome.cancelled.usd"]["value"], 3.0)
        self.assertEqual(self.m["kpi.outcome.red.usd"]["value"], 4.0)
        self.assertEqual(self.m["kpi.outcome.green.usd"]["value"], 0.0)  # nhóm rỗng của tập đã biết: 0 thật
        self.assertEqual(self.m["kpi.role.reviewer.usd"]["value"], 2.0)
        self.assertEqual(self.m["kpi.retry_tasks"]["value"], 1)  # T-0010: hai lần chạy tầng sâu
        self.assertEqual(self.m["kpi.retry_usd_share"]["value"], round(19 / 34, 4))
        self.assertEqual(self.m["kpi.usd_per_merged_pr"]["value"], 26.0)  # lát A: T-0010 + T-0011, PR #7
        self.assertEqual(self.m["round.PLAN-a.usd_per_completed_task"]["value"], 13.0)
        self.assertEqual(self.m["round.PLAN-b.usd_per_completed_task"]["value"], 4.0)
        self.assertIsNone(self.m["round.PLAN-c.usd_per_completed_task"]["value"])

    def test_rework(self) -> None:
        self.assertEqual(self.m["rework.task_rate"]["value"], round(1 / 3, 4))
        self.assertEqual(self.m["rework.red_runs"]["value"], 1)
        self.assertEqual(self.m["rework.usd"]["value"], 4.0)
        self.assertEqual(self.m["rework.usd"]["denominator"], 1)

    def test_coverage_and_unattributed(self) -> None:
        total = 35 + 20 + 5 + 1 + 1 + 2
        self.assertEqual(self.m["coverage.usd_attributed_share"]["value"], round(35 / total, 4))
        self.assertEqual(self.m["unattributed.main.usd"]["value"], 20.0)
        self.assertEqual(self.m["unattributed.ambiguous.usd"]["value"], 1.0)
        self.assertEqual(self.m["unattributed.not_in_plan.usd"]["value"], 1.0)
        self.assertEqual(self.m["unattributed.not_ingested.usd"]["value"], 2.0)
        self.assertEqual(self.m["unattributed.no_task.usd"]["value"], 5.0)
        self.assertEqual(self.m["reconcile.ledger_vs_transcript_tokens"]["value"], 0.75)  # sổ 6 USD, transcript 8 USD

    def test_balance_after_deduplication(self) -> None:
        # c1 trùng, c10 có mã ngoài PLAN và có khoản chưa định giá.
        assigned, missing, total, unpriced = (
            self.m[f"balance.{key}"]["value"] for key in ("assigned", "unassigned", "total", "unpriced")
        )
        self.assertEqual((assigned, missing, total), (35, 29, 64))
        self.assertEqual(assigned + missing, total)
        self.assertGreater(unpriced, 0)
        self.assertIn("Khoản thiếu giá", cb.render(self.rep))
        self.assertIsNone(self.idx(self.build(tx=False))["balance.total"]["value"])

    def test_priced_ledger_task_outside_plans_is_unattributed_once(self) -> None:
        event = cost("unknown-priced", {"usd": 7.0, "task": "T-9999"}, source="loop record")
        path = self.p.state / "slices" / "PLAN-a__T-0010.jsonl"
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event) + "\n")
            stream.write(json.dumps(event) + "\n")
        metrics = self.idx(self.build())
        self.assertEqual(metrics["balance.assigned"]["value"], 35)
        self.assertEqual(metrics["balance.unassigned"]["value"], 36)
        self.assertEqual(metrics["balance.total"]["value"], 71)
        self.assertEqual(metrics["unattributed.not_in_plan.usd"]["value"], 8)
        for layer in cb.ATTR_LAYERS:
            for unit in ("usd", "runs"):
                key = f"coverage.layer.{layer}.{unit}_share"
                self.assertLess(metrics[key]["value"], self.m[key]["value"])

    def test_default_plan_survives_switch_to_named_plan(self) -> None:
        default = self.p.base / "docs/autopilot/PLAN.md"
        default.write_text(PLAN_B.replace("T-0020", "T-0099"), encoding="utf-8")
        index = ci.plan_index(self.p.base)
        self.assertEqual(index["T-0099"], default)
        self.assertEqual(index["T-0021"].name, "PLAN-b.md")
        tasks = cb.task_index(self.p.base)
        self.assertIn("T-0099", tasks)
        metrics = self.idx(self.build())
        for layer in cb.ATTR_LAYERS:
            key = f"coverage.layer.{layer}.tokens_share"
            self.assertGreater(metrics[key]["value"], self.m[key]["value"])

    def test_deep_causes(self) -> None:
        self.assertEqual(self.m["deep.cause.declared.runs"]["value"], 2)
        self.assertEqual(self.m["deep.cause.declared.usd"]["value"], 17.0)
        self.assertEqual(self.m["deep.cause.escalated.usd"]["value"], 6.0)
        self.assertEqual(self.m["deep.cause.override.usd"]["value"], 3.0)  # T-0013 + T-0021
        self.assertEqual(self.m["deep.cause.unknown.runs"]["value"], 3)  # x, w, T-0099

    def test_deep_share_two_measures(self) -> None:
        deep_usd, sub_usd, total_usd = 12 + 5 + 1 + 6 + 2 + 5 + 2, 33 + 2 + 3 + 1 + 1, 64
        deep_tok = 10_000_000 + 50_000 * (deep_usd - 2 + 1)  # 2 USD là đọc cache; + T-0099 (thuê bao: token, không USD)
        sub_tok = deep_tok + 50_000 * 7 + 10
        self.assertEqual(self.m["deep.share_subagent.usd"]["value"], round(deep_usd / sub_usd, 4))
        self.assertEqual(self.m["deep.share_total.usd"]["value"], round(deep_usd / total_usd, 4))
        self.assertEqual(self.m["deep.share_subagent.tokens"]["value"], round(deep_tok / sub_tok, 4))
        self.assertEqual(self.m["deep.share_total.tokens"]["value"], round(deep_tok / (sub_tok + 1_000_000), 4))
        self.assertEqual(self.m["deep.share_subagent.runs"]["value"], round(8 / 15, 4))

    def test_roles_models_layers(self) -> None:
        self.assertEqual(self.m["role.main.usd"]["value"], 20.0)
        self.assertEqual(self.m["role.unknown.usd"]["value"], 4.0)  # `loop record` không mang vai
        self.assertEqual(self.m["role.executor-deep.run_usd.p50"]["value"], 5.0)  # [1, 2, 2, 5, 5, 6, 12]
        self.assertEqual(self.m["model.other.usd"]["status"], bl.NOT_MEASURED)
        self.assertEqual(self.m["layer.cr.tokens"]["value"], 10_000_000)
        self.assertEqual(self.m["layer.cr.usd"]["value"], 2.0)
        self.assertEqual(self.m["host.total_cost_usd"]["status"], bl.NOT_MEASURED)
        self.assertIn("T-0010", self.rep["dims"]["hot_task"])
        self.assertNotIn("(không có PLAN)", self.rep["dims"]["hot_plan"])
        self.assertIn("not_in_plan.executor-deep", self.rep["dims"]["hot_unattributed"])
        self.assertIn("main.main", self.rep["dims"]["hot_unattributed"])

    def test_report_validates_and_hides_canary(self) -> None:
        text = cb.render(self.rep)
        self.assertEqual(bl.validate_report(bl.load_report(text)), [])
        self.assertNotIn(CANARY, text)
        self.assertNotIn(str(self.tmp), text)
        self.assertNotIn("r10", text)  # mã lần chạy không vào báo cáo
        self.assertIn("6,80 (+1 khoản chưa định giá)", text)

    def test_deterministic(self) -> None:
        self.assertEqual(cb.render(self.build()), cb.render(self.build()))


class NullTest(Base):
    def test_no_ledger_means_not_measured(self) -> None:
        rep = self.build(tx=False)
        for m in rep["metrics"]:
            self.assertIsNone(m["value"], m["name"])
            self.assertEqual(m["status"], bl.NOT_MEASURED)
        self.assertEqual(self.idx(rep)["kpi.usd_per_completed_task"]["reason"], cb.NO_LEDGER)
        self.assertEqual(bl.validate_report(rep), [])
        self.assertIn("không có (mọi số cần tổng", cb.render(rep))

    def test_without_transcripts_totals_not_measured(self) -> None:
        self.p.runs()
        self.p.ledger()
        rep = self.build(tx=False)
        m = self.idx(rep)
        self.assertEqual(m["coverage.usd_attributed_share"]["reason"], cb.NO_TOTAL)
        self.assertIsNone(m["deep.share_subagent.tokens"]["value"])
        self.assertEqual(m["kpi.usd_per_completed_task"]["value"], 6.8)
        self.assertIn("chưa đo được thước nào", cb.render(rep))

    def test_zero_denominator_not_zero(self) -> None:
        self.p.ledger()
        for name in ("a", "b", "c"):
            path = self.p.base / "docs" / "autopilot" / f"PLAN-{name}.md"
            path.write_text(path.read_text(encoding="utf-8").replace("[x]", "[ ]"), encoding="utf-8")
        m = self.idx(self.build(tx=False))
        k = m["kpi.usd_per_completed_task"]
        self.assertEqual((k["value"], k["denominator"], k["reason"]), (None, 0, "mẫu số 0"))
        self.assertIsNone(m["rework.usd"]["value"])
        self.assertEqual(m["rework.usd"]["reason"], cb.NO_TIMED)

    def test_add_reasons(self) -> None:
        out = cb.Out(bl.Context(SHA, "3.13.0"), True, True)
        out.add("a", None, 3, "USD")
        out.add("b", 1.0, 2, "USD", note="")
        self.assertEqual(out.metrics[0]["reason"], "không có dữ liệu")
        self.assertNotIn("note", out.metrics[1])
        self.assertEqual(out.metrics[1]["samples"], 2)
        cb.add_dist(out, "d", [float(n) for n in range(1, 11)], "USD")
        self.assertEqual(out.metrics[-1]["value"], 9.0)
        cb.add_dist(out, "e", [], "USD")
        self.assertEqual(out.metrics[-1]["reason"], "mẫu số 0")

    def test_small_helpers(self) -> None:
        self.assertEqual(cb._num("x"), 0.0)
        self.assertEqual(cb._tokens([1]), {})
        self.assertEqual(cb.pricing({"plan": "max", "usd": 3}), (None, None))
        self.assertEqual(cb.pricing({"tokens": {"out": 0}}), (0.0, None))
        self.assertEqual(cb.pricing({"usd": 2}), (2.0, None))
        h = cb.History()
        when = datetime.datetime(2026, 12, 10, tzinfo=datetime.timezone.utc)
        item = cb.Item("i", "executor", "subagent", "m", "r", {}, 1.0, None, "T-1", at=when)
        self.assertFalse(cb._is_rework(item, h))
        h.first_green["T-1"] = when
        self.assertFalse(cb._is_rework(item, h))
        self.assertTrue(
            cb._is_rework(cb.Item("i", "e", "s", "m", "r", {}, 1.0, None, "T-1", at=when + datetime.timedelta(1)), h)
        )
        self.assertFalse(cb._is_rework(cb.Item("i", "e", "s", "m", "r", {}, 1.0, None, "T-1"), h))

    def test_closest_and_fmt(self) -> None:
        def m(v: float) -> dict[str, object]:
            return {"status": bl.MEASURED, "value": v, "unit": "tỉ lệ"}

        self.assertIn("tái hiện bởi `a`", cb._closest({"a": m(0.6), "b": m(0.2)}, ["a", "b"], 0.59))
        self.assertIn("không tái hiện; gần nhất là `b`", cb._closest({"a": m(0.9), "b": m(0.3)}, ["a", "b"], 0.39))
        self.assertEqual(cb.fmt(None), "—")
        self.assertEqual(cb.fmt({"status": bl.MEASURED, "value": 1234567, "unit": "token"}), "1 234 567")


class CheckTest(Base):
    def test_check_rejects_missing_provenance(self) -> None:
        self.p.full()
        rep = json.loads(json.dumps(self.build()))
        rep["metrics"][0].pop("sha")
        rep["metrics"][1]["denominator"] = None
        next(m for m in rep["metrics"][2:] if m["status"] == bl.MEASURED)["exit"] = "x"
        bad = next(m for m in rep["metrics"] if m["status"] == bl.NOT_MEASURED)
        bad["value"] = 0
        errs = bl.validate_report(rep)
        self.assertTrue(any("thiếu SHA" in e for e in errs))
        self.assertTrue(any("bỏ trống mẫu số" in e for e in errs))
        self.assertTrue(any("exit code" in e for e in errs))
        self.assertTrue(any("thiếu dữ liệu không được ghi thành số" in e for e in errs))
        for m in rep["metrics"]:
            m.pop("command")
        self.assertTrue(any("thiếu lệnh" in e for e in bl.validate_report(rep)))


class CliTest(Base):
    def call(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cb.main(argv, fake_runner)
        return code, out.getvalue(), err.getvalue()

    def test_generate_twice_identical_and_check(self) -> None:
        self.p.full()
        args = [
            "generate",
            "--project",
            str(self.p.base),
            "--transcripts",
            str(self.p.root),
            "--prices",
            str(self.p.prices),
        ]
        first, second = self.tmp / "1.md", self.tmp / "2.md"
        self.assertEqual(self.call([*args, "--out", str(first)])[0], 0)
        self.assertEqual(self.call([*args, "--out", str(second)])[0], 0)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertEqual(self.call(["check", str(first)]), (0, "OK\n", ""))
        code, out, _ = self.call([*args])
        self.assertEqual((code, out), (0, first.read_text(encoding="utf-8")))
        first.write_text("không có khối json", encoding="utf-8")
        code, _, err = self.call(["check", str(first)])
        self.assertEqual(code, 1)
        self.assertIn("LỖI", err)

    def test_default_sources(self) -> None:
        missing = self.tmp / "không-có"
        code, out, _ = self.call(["generate", "--project", str(self.p.base), "--transcripts", str(missing)])
        self.assertEqual(code, 0)
        self.assertIn(cb.NO_LEDGER, out)
        with mock.patch.object(ci, "default_transcripts", return_value=missing):
            self.assertEqual(self.call(["generate", "--project", str(self.p.base)])[0], 0)
        self.assertEqual(self.call(["generate", "--project", str(self.p.base), "--no-transcripts"])[0], 0)

    def test_module_entry(self) -> None:
        self.p.full()
        report = self.tmp / "r.md"
        self.assertEqual(
            self.call(["generate", "--project", str(self.p.base), "--no-transcripts", "--out", str(report)])[0], 0
        )
        argv = ["cost_baseline.py", "check", str(report)]
        with (
            mock.patch.object(sys, "argv", argv),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(SystemExit) as ctx,
        ):
            runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "cost_baseline.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


class AttributionLayerTest(Base):
    """T-5508 (SPEC-slice-ledger §2.10): độ phủ và KPI theo lớp gán, rework theo thời điểm chạy, sự kiện cũ không ghi bù."""

    def setUp(self) -> None:
        super().setUp()
        self.p.full()
        v = next(self.p.root.glob("*/subagents/agent-v.jsonl"))  # khoản sổ `tx-v` (T-0020) thiếu `run_ts`
        write_lines(v, [assistant("mv", 8) | {"timestamp": "2026-12-09T05:00:00Z"}])  # sau lần xanh đầu 03:00
        branch = f"feat/{CANARY}-t0011"
        write_lines(
            self.p.root / f"{SESSION}-2.jsonl",
            [
                assistant("b1", 10) | {"gitBranch": branch, "timestamp": "2026-12-10T10:30:00Z"},  # rework T-0011
                assistant("w1", 4) | {"timestamp": "2026-12-09T02:00:00Z"},  # cửa sổ T-0020
                assistant("a1", 3) | {"gitBranch": "feat/x-t0010", "cwd": "/w/t0011"},  # hai mã: mơ hồ
                assistant("n1", 1),
            ],
        )
        self.rep = self.build()
        self.m = self.idx(self.rep)

    def value(self, name: str) -> object:
        return self.m[name]["value"]

    def test_coverage_by_layer(self) -> None:
        total = 64 + 18
        self.assertEqual(self.value("coverage.layer.direct.usd_share"), round(37 / total, 4))
        self.assertEqual(self.value("coverage.layer.direct_branch.usd_share"), round(47 / total, 4))
        self.assertEqual(self.value("coverage.layer.direct_branch_window.usd_share"), round(51 / total, 4))
        self.assertEqual(self.m["coverage.layer.direct.usd_share"]["denominator_usd"], total)
        self.assertEqual(self.value("coverage.ambiguous.usd"), round(4 / total, 4))  # a1 (3) + `y` hai mã trong mô tả
        # 12 lượt sổ có 10 task hợp lệ (c10 ngoài PLAN, c11 sai mã). Thêm 6 lượt transcript.
        self.assertEqual(self.value("coverage.layer.direct.runs_share"), round(11 / 18, 4))  # thêm w
        self.assertEqual(
            self.value("coverage.layer.direct_branch_window.runs_share"), round(12 / 18, 4)
        )  # thêm phiên 2
        # phiên chính 20 + phần `none` 1 + phần mơ hồ 3 của phiên 2
        self.assertEqual(self.value("unattributed.main.usd"), 24.0)

    def test_kpi_and_rework_by_layer(self) -> None:
        self.assertEqual(self.value("kpi.layer.direct.usd_per_completed_task"), 7.2)
        self.assertEqual(self.value("kpi.layer.direct_branch.usd_per_completed_task"), 9.2)
        self.assertEqual(self.value("kpi.layer.direct_branch_window.usd_per_completed_task"), 10.0)
        self.assertEqual(
            (self.value("kpi.layer.direct.rework_usd"), self.m["kpi.layer.direct.rework_usd"]["denominator"]), (10.0, 2)
        )
        self.assertEqual(self.value("kpi.layer.direct_branch.rework_usd"), 20.0)
        self.assertEqual(self.m["kpi.layer.direct_branch_window.rework_usd"]["denominator"], 4)
        self.assertEqual(self.value("rework.usd"), 10.0)  # KPI chính: c5 + `tx-v` (thời điểm lấy từ transcript)
        self.assertEqual(self.value("kpi.usd_per_completed_task"), 6.8)  # KPI chính chỉ gồm khoản đã nhập sổ
        self.assertEqual(self.rep["sources"]["ledger"]["run_ts"], {"own": 1, "from_transcript": 1, "missing": 10})

    def test_render_layers_and_privacy(self) -> None:
        text = cb.render(self.rep)
        self.assertIn("### Độ nhạy theo lớp gán", text)
        self.assertIn("dưới ngưỡng: KPI là cận dưới", text)
        self.assertIn("1 lấy từ transcript", text)
        self.assertEqual(bl.validate_report(bl.load_report(text)), [])
        for leak in (CANARY, "feat/", "/w/", str(self.tmp)):
            self.assertNotIn(leak, text)

    def test_helpers(self) -> None:
        when = "2026-12-10T00:00:00+00:00"
        self.assertEqual(cb.run_at({"source": ci.SOURCE, "data": {"run_ts": {"first": when}}}), ci.utc(when))
        self.assertIsNone(cb.run_at({"source": ci.SOURCE, "data": {"run_ts": when}}))
        self.assertEqual(cb.ledger_prov({"provenance": {"task": "branch"}}, "T-1"), "branch")
        self.assertEqual(cb.ledger_prov({"provenance": "x"}, "T-1"), "direct")
        self.assertEqual(cb.ledger_prov({"provenance": {"task": "window"}}, None), "none")
        out = {"status": bl.MEASURED, "value": cb.COVERAGE_MIN}
        self.assertIn("đạt ngưỡng", cb._verdict(out))
        self.assertIn("chưa đo", cb._verdict({"status": bl.NOT_MEASURED}))


def ep(when: str) -> str:
    """Giây epoch (định dạng `%ct` của git) của một thời điểm UTC."""
    return str(int(datetime.datetime.fromisoformat(when + "+00:00").timestamp()))


GIT_LOG = "\n".join(
    [  # git log --first-parent main -p: mới nhất trước
        f"@@C {ep('2026-12-10T13:00:00')}",  # sau khoản muộn nhất: ngoài mọi cửa sổ
        "+++ b/docs/autopilot/PLAN-b.md",
        "+- [x] `T-0021` Ghi đè",
        f"@@C {ep('2026-12-09T00:00:00')}",  # chuyển PLAN-a vào lưu trữ: đánh lại, giữ lần sớm nhất
        "+++ b/docs/archive/autopilot/PLAN-a.md",
        "+- [x] `T-0010` Sâu",
        f"@@C {ep('2026-12-08T00:00:00')}",
        "+++ b/docs/autopilot/PLAN-b.md",
        "+- [x] `T-0020` Chuyển cấp",
        "@@C không-phải-số",  # thời điểm hỏng: bỏ cả commit
        "+++ b/docs/autopilot/PLAN-z.md",
        "+- [x] `T-0777` Bỏ",
        f"@@C {ep('2026-12-02T00:00:00')}",
        "--- a/docs/autopilot/PLAN-old.md",
        "+++ /dev/null",
        "-- [x] `T-0005` Xoá",
        "+++ b/docs/autopilot/PLAN-note.md",  # PLAN không có task nào `[x]`, không còn trong cây: không có vòng
        "+ghi chú",
        f"@@C {ep('2026-12-01T00:00:00')}",
        "+++ b/docs/autopilot/PLAN-a.md",
        "+- [x] `T-0010` Sâu",
        "+- [x] `T-0011` Thường",
        "+- [ ] `T-0013` Còn mở",
        f"@@C {ep('2026-11-20T00:00:00')}",
        "+++ b/docs/autopilot/PLAN-b.md",
        "+- [ ] `T-0020` Chuyển cấp",
        "+++ b/docs/autopilot/PLAN-old.md",
        "+- [x] `T-0004` Trước dữ liệu",
        "",
    ]
)


def git_runner(log: str, code: int = 0) -> bl.Runner:
    def run(argv: Sequence[str], cwd: Path) -> bl.Run:
        if tuple(argv) == cb.GIT_LOG:
            return bl.Run(" ".join(argv), code, 0.0, 0.0, log)
        return fake_runner(argv, cwd)

    return run


def at(row: dict[str, object], when: str | None) -> dict[str, object]:
    return row | {"timestamp": when + "Z"} if when else row


class WindowTest(Base):
    """T-5509 (D-793, SPEC-slice-ledger §2.11): KPI theo cửa sổ — tử số gồm phiên chính chia theo thời điểm từng lượt,
    mẫu số là task đánh `[x]` trên `main`, phần không có thời điểm báo riêng, mẫu số 0 → `chưa đo`."""

    def setUp(self) -> None:
        super().setUp()
        self.p.runs()
        self.p.ledger()  # chỉ `c5` (`loop record`, 4 USD lúc 2026-12-10T12:00) có thời điểm; còn lại không
        unpriced = assistant("mq", 1, model="claude-x-9")
        write_lines(
            self.p.root / f"{SESSION}.jsonl",
            [
                at(assistant("m1", 10), "2026-11-30T10:00:00"),
                at(assistant("m2", 6), "2026-12-03T10:00:00"),
                at(assistant("m3", 4), "2026-12-08T09:00:00"),
                assistant("m4", 2),  # không có thời điểm: 2/22 phiên chính ngoài tử số
            ],
        )
        self.p.sub("u", "executor", "Làm T-0011", [at(assistant("mu", 3), "2026-12-01T00:00:00")])
        self.p.sub("o", "explore", "không mã", [at(assistant("mo", 0), "2026-12-02T00:00:00")])  # 0 token
        self.p.sub("q", "executor", "không mã", [at(unpriced, "2026-12-04T00:00:00")])  # model ngoài bảng giá
        self.rep = self.build(runner=git_runner(GIT_LOG))
        self.m = self.idx(self.rep)

    def win(self, key: str) -> dict[str, Any]:
        return self.m[f"window.{key}.usd_per_completed_task"]

    def test_all_window(self) -> None:
        m = self.win("all")
        # 10 + 6 + 4 (phiên chính có thời điểm) + 3 (`u`) + 4 (`c5`); task: T-0010, T-0011, T-0020 (T-0021 sau dữ liệu)
        self.assertEqual((m["numerator_usd"], m["denominator"], m["value"]), (27.0, 3, 9.0))
        self.assertEqual((m["start"], m["end"]), ("2026-11-30T10:00:00+00:00", "2026-12-10T12:00:00+00:00"))
        self.assertEqual((m["items"], m["unpriced"]), (5, 1))
        self.assertEqual(self.rep["sources"]["git_main"], {"read": True, "completed_tasks": 5, "plans": 4})

    def test_untimed_reported_apart(self) -> None:
        # sổ không có thời điểm: 12 + 5 + 2 + 3 + 6 + 1 + 2 = 31 (c6, c10, c11 chưa định giá) + 2 USD của `m4`
        self.assertEqual(self.m["window.untimed.usd"]["value"], 33.0)
        self.assertEqual(self.m["window.untimed.usd"]["unpriced"], 3)
        self.assertEqual(self.m["window.untimed.items"]["value"], 12)
        priced = 27 + 33  # mọi khoản định giá được = phần trong cửa sổ toàn bộ + phần không có thời điểm
        self.assertEqual(priced, self.m["window.all.usd_per_completed_task"]["numerator_usd"] + 33)

    def test_weeks_and_spread(self) -> None:
        self.assertEqual(self.rep["dims"]["weeks"], ["2026-W49", "2026-W50"])
        w49, w50 = self.win("week.2026-W49"), self.win("week.2026-W50")
        self.assertEqual((w49["numerator_usd"], w49["denominator"], w49["value"]), (19.0, 2, 9.5))
        self.assertEqual((w50["numerator_usd"], w50["denominator"], w50["value"]), (8.0, 1, 8.0))
        self.assertEqual(w49["end"], "2026-12-06T23:59:59.999999+00:00")
        self.assertEqual(self.m["window.week.usd_per_completed_task.p50"]["value"], 8.0)
        self.assertEqual(self.m["window.week.usd_per_completed_task.p90"]["reason"], "dưới 10 mẫu")

    def test_rounds(self) -> None:
        self.assertEqual(self.rep["dims"]["window_rounds"], ["PLAN-b", "PLAN-a"])  # PLAN-old trước dữ liệu: bỏ
        b, a = self.win("round.PLAN-b"), self.win("round.PLAN-a")
        self.assertEqual((b["value"], b["start"]), (9.0, "2026-11-30T10:00:00+00:00"))
        # PLAN-a: lần hoàn thành muộn nhất là lần đầu của T-0010, T-0011 (đánh lại khi lưu trữ không kéo dài vòng);
        # `T-0013` còn `[ ]` không giữ vòng mở. Cửa sổ một thời điểm: `u` 3 USD, hai task.
        self.assertEqual((a["numerator_usd"], a["denominator"], a["value"]), (3.0, 2, 1.5))
        self.assertEqual(a["end"], "2026-12-01T00:00:00+00:00")

    def test_render(self) -> None:
        text = cb.render(self.rep)
        self.assertIn("## 1. KPI chính: chi phí trên task hoàn thành theo cửa sổ", text)
        self.assertIn(
            "| toàn bộ dữ liệu | 2026-11-30T10:00Z | 2026-12-10T12:00Z | 9,00 (+1 khoản chưa định giá) |", text
        )
        self.assertIn("| tuần `2026-W50` |", text)
        self.assertIn("| vòng `PLAN-a` |", text)
        self.assertIn("5 task từng được đánh `[x]` trên 4 PLAN", text)
        self.assertIn("## 2. KPI gán từng task", text)
        self.assertEqual(bl.validate_report(bl.load_report(text)), [])
        for leak in (CANARY, str(self.tmp), "T-0777"):
            self.assertNotIn(leak, text)
        self.assertEqual(text, cb.render(self.build(runner=git_runner(GIT_LOG))))

    def test_git_unreadable(self) -> None:
        rep = self.build(runner=git_runner("", code=128))
        m = self.idx(rep)["window.all.usd_per_completed_task"]
        self.assertEqual((m["value"], m["denominator"], m["reason"]), (None, 0, cb.NO_GIT))
        self.assertEqual(rep["dims"]["window_rounds"], [])
        self.assertIn(f"{cb.NO_GIT} — mọi KPI theo cửa sổ là `chưa đo`", cb.render(rep))

    def test_parse_ticks(self) -> None:
        t = cb.parse_ticks(GIT_LOG)
        self.assertEqual(t.done["T-0010"], (datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc), "PLAN-a"))
        self.assertNotIn("T-0777", t.done)
        self.assertNotIn("T-0005", t.done)
        self.assertEqual(sorted(t.touched), ["PLAN-a", "PLAN-b", "PLAN-note", "PLAN-old"])
        self.assertEqual(cb.parse_ticks(f"@@C {10**30}\n+++ b/PLAN.md\n+- [x] `T-0001` x\n").done, {})
        self.assertFalse(cb.Ticks().ok)
        skew = "\n".join(  # ngày commit không đơn điệu theo thứ tự log: vẫn giữ lần sớm nhất
            [f"@@C {ep('2026-12-01T00:00:00')}", "+++ b/PLAN-a.md", "+- [x] `T-0001` x"]
            + [f"@@C {ep('2026-12-05T00:00:00')}", "+++ b/PLAN-b.md", "+- [x] `T-0001` x"]
        )
        self.assertEqual(cb.parse_ticks(skew).done["T-0001"][1], "PLAN-a")


class WindowUnitTest(unittest.TestCase):
    """Ca biên của KPI theo cửa sổ không cần dự án tạm."""

    utc = datetime.timezone.utc
    day = datetime.datetime(2026, 12, 9, 12, tzinfo=utc)

    def item(self, usd: float | None, when: datetime.datetime | None, spread: cb.Spread = ()) -> cb.Item:
        return cb.Item("i", "main", "main", "m", "r", {}, usd, None, at=when, spread=spread)

    def out(self) -> cb.Out:
        return cb.Out(bl.Context(SHA, "3.13.0"), True, True)

    def test_no_timed_items(self) -> None:
        out = self.out()
        dims = cb.window_metrics(out, [self.item(2.0, None)], cb.Ticks(ok=True))
        idx = {m["name"]: m for m in out.metrics}
        self.assertEqual(dims, {"weeks": [], "window_rounds": []})
        self.assertEqual(idx["window.all.usd_per_completed_task"]["reason"], cb.NO_TIMED)
        self.assertEqual(idx["window.untimed.usd"]["value"], 2.0)

    def test_zero_denominator_and_unpriced(self) -> None:
        span = cb.Span("w", self.day, self.day)
        out = self.out()
        self.assertIsNone(cb.window_metric(out, "a", span, [self.item(5.0, self.day)], cb.Ticks(ok=True)))
        ticks = cb.Ticks(ok=True, done={"T-1": (self.day, "PLAN-a")})
        self.assertIsNone(cb.window_metric(out, "b", span, [self.item(None, self.day)], ticks))
        self.assertEqual(cb.window_metric(out, "c", span, [], ticks), None)
        a, b, c = out.metrics
        self.assertEqual((a["value"], a["reason"], a["numerator_usd"]), (None, cb.NO_DONE, 5.0))
        self.assertEqual((b["reason"], b["unpriced"]), (cb.NO_WIN_PRICE, 1))
        self.assertEqual((c["reason"], c.get("items")), (cb.NO_WIN_ITEMS, None))  # 0 khoản: không phải 0 USD

    def test_share_by_message(self) -> None:
        later = self.day + datetime.timedelta(days=3)
        it = self.item(8.0, self.day, ((self.day, 3.0), (later, 1.0), (None, 4.0)))
        self.assertEqual(cb.share(it, cb.Span("d", self.day, self.day)), 3 / 8)
        self.assertEqual(cb.share(it, None), 0.5)
        self.assertEqual(cb.share(self.item(1.0, None), cb.Span("d", self.day, self.day)), 0.0)

    def test_round_spans_end_at_last_completion(self) -> None:
        early = self.day - datetime.timedelta(days=2)
        done = {"T-1": (early, "PLAN-a"), "T-2": (self.day, "PLAN-a")}
        ticks = cb.Ticks(ok=True, done=done, touched={"PLAN-a": early, "PLAN-c": early})  # PLAN-c: không task nào `[x]`
        self.assertEqual(cb.round_spans(ticks), [cb.Span("PLAN-a", early, self.day)])

    def test_week_label_crosses_year(self) -> None:
        lo = datetime.datetime(2026, 12, 30, tzinfo=self.utc)
        weeks = cb.week_spans(lo, lo + datetime.timedelta(days=6))
        self.assertEqual([w.key for w in weeks], ["2026-W53", "2027-W01"])

    def test_read_ticks_real_git(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plan = repo / "docs" / "autopilot" / "PLAN-a.md"
            plan.parent.mkdir(parents=True)

            def git(*argv: str, when: str = "2026-12-01T00:00:00+00:00") -> None:
                env = {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when, "HOME": tmp, "PATH": "/usr/bin:/bin"}
                ident = ("-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false")
                subprocess.run(["git", *ident, *argv], cwd=repo, env=env, check=True, capture_output=True)

            git("init", "-q", "-b", "main")
            plan.write_text("- [ ] `T-0010` Việc\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-q", "-m", "plan")
            plan.write_text("- [x] `T-0010` Việc\n", encoding="utf-8")
            git("commit", "-q", "-am", "xong", when="2026-12-02T03:04:05+07:00")
            ticks = cb.read_ticks(repo, bl.run_cmd)
        self.assertTrue(ticks.ok)
        when = datetime.datetime(2026, 12, 1, 20, 4, 5, tzinfo=self.utc)
        self.assertEqual(ticks.done, {"T-0010": (when, "PLAN-a")})
        self.assertEqual(ticks.touched, {"PLAN-a": datetime.datetime(2026, 12, 1, tzinfo=self.utc)})


class ObserveTest(unittest.TestCase):
    """T-5842: quan sát theo dải ngữ cảnh mỗi tin nhắn và chi phí mỗi task ở dự án sản phẩm, chỉ từ số trong transcript."""

    UNTIL = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        prices = self.tmp / "tiers.json"
        prices.write_text(json.dumps(TABLE), encoding="utf-8")
        self.price_file = prices
        self.prices = ci.load_prices(prices)

    def msg(self, mid: str, when: str | None, cr: int, usd_out: float, model: str = "claude-opus-5-5") -> object:
        row = assistant(mid, usd_out, model)
        message = row["message"]
        assert isinstance(message, dict)
        message["usage"] = usage(int(usd_out * 50_000)) | {"cache_read_input_tokens": cr}
        return at(row, when)

    def root(self) -> Path:
        """Phiên chính: 10K, 600K và một tin ngoài bảng giá; subagent: 60K; tin trễ, không thời điểm, 0 token bị loại."""
        root = self.tmp / f"host-{CANARY}"
        write_lines(
            root / f"{SESSION}.jsonl",
            [
                self.msg("a", "2026-12-01T00:00:00", 10_000, 1),
                self.msg("b", "2026-12-02T00:00:00", 600_000, 2),
                self.msg("c", "2026-12-08T00:00:00", 600_000, 1, "claude-x-9"),
                self.msg("late", "2026-12-12T00:00:00", 600_000, 9),
                self.msg("untimed", None, 600_000, 9),
                self.msg("zero", "2026-12-03T00:00:00", 0, 0),
            ],
        )
        write_lines(root / SESSION / "subagents" / "agent-s.jsonl", [self.msg("s", "2026-12-08T00:00:00", 60_000, 0.5)])
        return root

    def report(self, *sources: cb.Source, runner: bl.Runner | None = None) -> dict[str, Any]:
        return cb.observe(sources, self.prices, self.UNTIL, runner or git_runner(GIT_LOG))

    def test_bands_split_messages_by_prompt(self) -> None:
        m = {x["name"]: x for x in self.report(cb.Source("p", self.tmp, (self.root(),)))["metrics"]}
        self.assertEqual([m[f"observe.p.band.{i}.messages"]["value"] for i in range(6)], [1, 1, 0, 0, 0, 2])
        low, high = m["observe.p.band.0.usd_per_message"], m["observe.p.band.5.usd_per_message"]
        self.assertEqual((low["value"], low["denominator"]), (1.002, 1))  # 1 USD ra + 10K đọc cache × 0,2/MTok
        self.assertEqual((high["value"], high["denominator"], high["unpriced"]), (2.12, 1, 1))
        self.assertEqual(m["observe.p.band.5.cache_read_usd_per_message"]["value"], 0.12)
        self.assertEqual(m["observe.p.band.1.subagent_usd_per_message"]["value"], 0.512)
        self.assertEqual(m["observe.p.band.1.main_usd_per_message"]["reason"], cb.NO_BAND)
        self.assertEqual(m["observe.p.band.2.usd_per_message"]["reason"], cb.NO_BAND)
        self.assertEqual(m["observe.p.band.5.usd_share"]["value"], round(2.12 / 3.634, 4))

    def test_band_edges(self) -> None:
        self.assertEqual([cb.band_index(n) for n in (0, 49_999, 50_000, 199_999, 200_000, 500_000)], [0, 0, 1, 2, 3, 5])

    def test_cost_per_task_and_dropped_messages(self) -> None:
        rep = self.report(cb.Source("p", self.tmp, (self.root(), self.root())))  # hai thư mục trùng: đếm một lần
        m = {x["name"]: x for x in rep["metrics"]}["observe.p.usd_per_completed_task"]
        # cửa sổ 1/12 → 8/12: T-0010, T-0011, T-0020 hoàn thành
        self.assertEqual((m["numerator_usd"], m["denominator"], m["value"]), (3.634, 3, 1.2113))
        self.assertEqual(m["unpriced"], 1)
        self.assertEqual(rep["projects"][0]["dropped"], {"empty": 1, "untimed": 1})
        self.assertEqual(rep["projects"][0]["messages"], 4)
        self.assertEqual(rep["projects"][0]["folders"], 2)

    def test_no_transcript_is_said_not_invented(self) -> None:
        rep = self.report(cb.Source("vắng", self.tmp, (self.tmp / "không-có",)), cb.Source("rỗng", self.tmp, ()))
        self.assertEqual({x["status"] for x in rep["metrics"]}, {bl.NOT_MEASURED})
        self.assertEqual({x["reason"] for x in rep["metrics"]}, {cb.NO_TOTAL})
        text = cb.render_observed(rep)
        self.assertIn("không có dữ liệu", text)
        self.assertEqual(cb.section_errors(text), [])

    def test_project_without_ticks_or_prices(self) -> None:
        src = cb.Source("p", self.tmp, (self.root(),))
        for runner, why in ((git_runner(""), cb.NO_DONE), (git_runner("", code=128), cb.NO_GIT)):
            m = {x["name"]: x for x in self.report(src, runner=runner)["metrics"]}
            self.assertEqual(m["observe.p.usd_per_completed_task"]["reason"], why)
        self.prices = ci.Prices()
        rep = self.report(src)
        m = {x["name"]: x for x in rep["metrics"]}
        self.assertEqual(m["observe.p.usd_per_completed_task"]["reason"], cb.NO_PRICE)
        self.assertEqual(m["observe.p.band.0.usd_per_message"]["reason"], cb.NO_PRICE)
        self.assertEqual(m["observe.p.band.0.usd_share"]["reason"], cb.NO_PRICE)
        self.assertIn("không đủ hai dải định giá được", cb.render_observed(rep))

    def test_ref_is_used_for_sha_and_history(self) -> None:
        seen: list[tuple[str, ...]] = []

        def runner(argv: Sequence[str], cwd: Path) -> bl.Run:
            seen.append(tuple(argv))
            return bl.Run("git", 0, 0.0, 0.0, SHA + "\n")

        cb.observe([cb.Source("p", self.tmp, ())], self.prices, self.UNTIL, runner, ref="origin/main")
        self.assertIn(("git", "rev-parse", "origin/main"), seen)
        self.assertIn(tuple("origin/main" if a == "main" else a for a in cb.GIT_LOG), seen)

    def test_render_is_observation_and_private(self) -> None:
        text = cb.render_observed(self.report(cb.Source("p", self.tmp, (self.root(),))))
        self.assertIn("quan sát, không phải nhân quả", text)
        self.assertIn("| < 50K | 1 | 0 | 1,00 | 27,6 % | 1,002 | 0,002 | 1,002 | — |", text)
        self.assertIn("gấp 2,1 lần", text)
        for leak in (CANARY, str(self.tmp), "claude-", "sess-"):
            self.assertNotIn(leak, text)

    def test_section_errors(self) -> None:
        text = cb.render_observed(self.report(cb.Source("p", self.tmp, (self.root(),))))
        self.assertEqual(cb.section_errors("# Báo cáo không có mục này\n"), [])
        self.assertEqual(cb.section_errors("x\n\n" + text), [])
        drift = cb.section_errors(text.replace("| < 50K | 1 | 0 | 1,00 |", "| < 50K | 1 | 0 | 0,01 |"))
        self.assertEqual(drift, [cb.DRIFT])
        broken = text.replace('"status": "đã đo"', '"status": "lạ"', 1)
        self.assertIn("trạng thái lạ", cb.section_errors(broken)[0])
        self.assertIn("không đọc được", cb.section_errors(cb.OBS_HEAD + "\n")[0])
        self.assertEqual(cb.section_errors(cb.OBS_HEAD + '\n```json\n{"metrics": []}\n```\n')[-1], "không có số đo nào")
        no_dims = json.dumps(
            {"schema": 1, "host": {"nproc": 0}, "metrics": self.report(cb.Source("p", self.tmp, ()))["metrics"]}
        )
        self.assertEqual(cb.section_errors(f"{cb.OBS_HEAD}\n```json\n{no_dims}\n```\n"), [cb.DRIFT])

    def cli(self, *argv: str, runner: bl.Runner | None = None) -> tuple[int, str]:
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()) as out:
            code = cb.main(["observe", "--prices", str(self.price_file), *argv], runner or git_runner(GIT_LOG))
        return code, out.getvalue() + err.getvalue()

    def test_cli_splices_and_replaces(self) -> None:
        doc = self.tmp / "doc.md"
        doc.write_text("# Đầu\n\nNội dung cũ\n", encoding="utf-8")
        args = ["--project", f"p={self.tmp}", "--transcripts", f"p={self.root()}", "--until", "2026-12-12T00:00:00Z"]
        self.assertEqual(self.cli(*args, "--into", str(doc))[0], 0)
        first = doc.read_text(encoding="utf-8")
        self.assertTrue(first.startswith("# Đầu\n\nNội dung cũ\n\n" + cb.OBS_HEAD))
        self.assertEqual(self.cli(*args, "--into", str(doc))[0], 0)
        self.assertEqual(doc.read_text(encoding="utf-8"), first)  # chạy lại: thay mục cũ, không chèn thêm
        code, text = self.cli(*args)
        self.assertEqual((code, first.endswith(text)), (0, True))

    def test_generate_keeps_the_observed_section(self) -> None:
        doc = self.tmp / "doc.md"
        generate = ["generate", "--project", str(self.tmp), "--no-transcripts", "--prices", str(self.price_file)]
        generate += ["--out", str(doc)]
        self.assertEqual(cb.main(generate, git_runner(GIT_LOG)), 0)
        fresh = doc.read_text(encoding="utf-8")
        args = ["--project", f"p={self.tmp}", "--transcripts", f"p={self.root()}", "--until", "2026-12-12T00:00:00Z"]
        self.assertEqual(self.cli(*args, "--into", str(doc))[0], 0)
        both = doc.read_text(encoding="utf-8")
        self.assertTrue(both.startswith(fresh.rstrip("\n")))
        self.assertEqual(cb.main(generate, git_runner(GIT_LOG)), 0)
        self.assertEqual(doc.read_text(encoding="utf-8"), both)

    def test_cli_refuses_bad_input(self) -> None:
        good = ["--project", f"p={self.tmp}", "--until", "2026-12-12T00:00:00Z"]
        for argv, why in (
            ([*good, "--transcripts", "q=/x"], "không có --project"),
            ([*good[:2], "--until", "hôm qua"], "--until"),
        ):
            code, text = self.cli(*argv)
            self.assertEqual(code, 2)
            self.assertIn(why, text)
        code, text = self.cli(*good, runner=git_runner_no_sha)
        self.assertEqual(code, 2)
        self.assertIn("thiếu SHA", text)
        for bad in ("p", "=x", "p q=x", "p="):
            with self.assertRaises(SystemExit):
                self.cli("--project", bad, "--until", "2026-12-12T00:00:00Z")

    def test_check_command_covers_section(self) -> None:
        saved = ROOT / "docs" / "ops" / "COST-BASELINE.md"
        text = saved.read_text(encoding="utf-8")
        self.assertIn(cb.OBS_HEAD, text)
        copy = self.tmp / "copy.md"
        copy.write_text(text + "thêm tay\n", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cb.main(["check", str(copy)]), 1)
        self.assertIn(cb.DRIFT, err.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cb.main(["check", str(saved)]), 0)


def git_runner_no_sha(argv: Sequence[str], cwd: Path) -> bl.Run:
    return bl.Run(" ".join(argv), 128, 0.0, 0.0, "")


class SavedReportTest(unittest.TestCase):
    def test_saved_report_passes_check(self) -> None:
        path = ROOT / "docs" / "ops" / "COST-BASELINE.md"
        self.assertEqual(bl.check_report(path), [])
        text = path.read_text(encoding="utf-8")
        self.assertNotIn("/home/", text)
        self.assertIn('"task": "T-5503"', text)


if __name__ == "__main__":
    unittest.main()
