"""T-5510 (CE-07): bộ chạy paired benchmark có trần ngân sách — chỉ fixture tổng hợp, không gọi host hay API (D-802).
Chọn cohort tất định, đối cân AB/BA, bộ đếm ngân sách (70 %, 90 %, dừng tại trần, hết hạn 7 ngày, thiếu usage →
`unknown`), mẫu số 0 → chưa đo, từ chối chạy thật (thiếu manifest, thiếu phê duyệt, vượt trần), kết luận đạt / không đạt /
chưa đủ dữ kiện theo ngưỡng 5 điểm, report tất định, không rò nội dung hội thoại hay đường dẫn ngoài repo."""

from __future__ import annotations

import contextlib
import datetime
import io
import json
import runpy
import sys
import tempfile
import threading
import unittest
from collections.abc import Callable, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt_cost_ingest as ci

from xt_eng import baseline as bl
from xt_eng import paired_bench as pb

Doc = dict[str, Any]
CANARY = "SECRET-CANARY-5510"
HEAD = "a" * 40
T0 = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)
PRICES = {
    "prices": {
        "source": "https://example.test/pricing",
        "as_of": "2026-12-11",
        "order": ["in", "cw5", "cw1h", "cr", "out"],
        "models": {
            "m-std": {"std": [4, 5, 8, 0.2, 20]},
            "m-long": {"std": [1, 1, 1, 1, 1], "long": [2, 2, 2, 2, 2], "long_over": 100},
        },
    }
}
MECH = [f"- [x] `T-000{i}` Sinh lại tệp gương {i} (files: docs/m{i}.md) — Gate: `true`" for i in range(1, 5)]
MID = [f"- [x] `T-001{i}` Thường {i} (files: src/p{i}.py) — Gate: `exit 0`" for i in range(1, 5)]
DEEP = [f"- [x] `T-002{i}` Khảo sát {i} (files: src/k{i}.py) — Gate: `true`" for i in range(1, 4)]
OTHER = [
    "- [ ] `T-0100` Chưa xong (files: src/x.py) — Gate: `true`",
    "- [x] `T-0101` Không Gate (files: src/y.py)",
    "- [x] `T-0102` Không commit (files: src/z.py) — Gate: `true`",
    "- [x] `T-0103` Không files — Gate: `true`",
    "- [x] `T-5504` Biến tầng (files: scripts/t.py) — Gate: `true`",
    "- [x] `T-5505` Biến context (files: scripts/c.py) — Gate: `true`",
    "- [ ] `T-5506` Biến tiến triển (files: scripts/p.py) — Gate: `true`",
    "- [x] `T-5507` Biến công cụ (files: scripts/o.py) — Gate: `true`",
]
TICKED = [*(f"T-000{i}" for i in range(1, 5)), *(f"T-001{i}" for i in range(1, 5)), *(f"T-002{i}" for i in range(1, 4))]


def sha_of(task: str, n: int = 0) -> str:
    return pb.sha256(f"{task}:{n}")[:40]


def git_log() -> str:
    """Log mới → cũ: T-0001 đánh `[x]` hai lần, lần cũ hơn (ở sau) thắng; một commit SHA hỏng bị bỏ."""
    blocks = [f"@@C {sha_of('T-0001', 1)}\n+++ b/docs/autopilot/PLAN-a.md\n+- [x] `T-0001` lại\n"]
    for task in [*TICKED, "T-0101", "T-0103", "T-5504", "T-5505", "T-5507"]:
        blocks.append(f"@@C {sha_of(task)}\n+++ b/docs/autopilot/PLAN-a.md\n+- [x] `{task}` x\n")
    blocks.append("@@C khong-phai-sha\n+- [x] `T-0102` x\n")
    return "".join(blocks)


def runner(log: str | None = None, head: str | None = HEAD) -> bl.Runner:
    def run(argv: Sequence[str], cwd: Path) -> bl.Run:
        if list(argv[:2]) == ["git", "log"]:
            return bl.Run("git log", 1 if log is None else 0, 0.0, 0.0, log or "")
        return bl.Run("git rev-parse", 1 if head is None else 0, 0.0, 0.0, f"{head or ''}\n")

    return run


def make_project(tmp: Path, settings: bool = True) -> Path:
    base = tmp / "proj"
    plans = base / "docs" / "autopilot"
    plans.mkdir(parents=True)
    (plans / "PLAN-a.md").write_text("# PLAN\n" + "\n".join([*MECH, *MID, *DEEP, *OTHER]) + "\n", encoding="utf-8")
    (plans / "PLAN-hong.md").mkdir()  # không đọc được: bỏ qua
    if settings:
        (base / ".claude").mkdir()
        (base / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    return base


def write_prices(tmp: Path, doc: object = PRICES) -> Path:
    path = tmp / "tiers.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def result(s: Doc, usd: float, **over: Any) -> Doc:
    """Kết quả tổng hợp của một lượt: `usd` USD qua model `m-std` (4 USD/MTok input); có trường rác chứa chuỗi mồi."""
    r: Doc = {
        "run": s["run"],
        "started": (T0 + datetime.timedelta(minutes=int(s["run"][2:]))).isoformat(),
        "cache_start": "cold",
        "usage": [{"model": "m-std", "kind": "task", "tokens": {"in": int(usd * 250_000), "out": 0}}],
        "completed": True,
        "gate_first_green": True,
        "critical": 0,
        "wall_s": 100,
        "prompt": CANARY,
        "cwd": "/home/someone/secret",
    }
    return r | over


def write_results(tmp: Path, rows: Sequence[Doc], extra: str = "") -> Path:
    path = tmp / "results.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows) + extra, encoding="utf-8")
    return path


def call(argv: Sequence[str], **kw: Any) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = pb.main(argv, **kw)
    return code, out.getvalue(), err.getvalue()


PILOT_NOW: Doc = {
    "CAP_USD": pb.CAP_USD,
    "QUOTA": pb.QUOTA,
    "PILOT_VARIANTS": pb.PILOT_VARIANTS,
    "MIN_PAIRS": pb.MIN_PAIRS,
}
# Phạm vi D-795 (150 USD, 8 task, 4 biến): giữ để kiểm logic đếm, lịch và kết luận ở quy mô đầy đủ.
FULL_D795: Doc = {
    "CAP_USD": 150.0,
    "QUOTA": {"mech": 3, "mid": 3, "deep": 2},
    "PILOT_VARIANTS": tuple(k for k, _, _ in pb.VARIANTS),
    "MIN_PAIRS": 6,
}


class Fixture(unittest.TestCase):
    pilot = False  # True: dùng đúng hằng pilot D-811 của mã (không vá về quy mô D-795)

    def setUp(self) -> None:
        if not self.pilot:
            patch = mock.patch.multiple(pb, **FULL_D795)
            patch.start()
            self.addCleanup(patch.stop)
        self._tmp = tempfile.TemporaryDirectory(prefix="xt-pb-")
        self.tmp = Path(self._tmp.name)
        self.base = make_project(self.tmp)
        self.prices_path = write_prices(self.tmp)
        self.prices = ci.load_prices(self.prices_path)
        self.m = pb.build_manifest(self.base, runner(git_log()), self.prices, "2.1.0")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write_manifest(self, m: Doc | None = None) -> Path:
        path = self.tmp / "manifest.json"
        path.write_text(json.dumps(m or self.m), encoding="utf-8")
        return path

    def write_approval(self, m: Doc | None = None, **over: Any) -> Path:
        doc = {"manifest_sha256": pb.sha256(pb.canon(m or self.m)), "approved_by": "chủ dự án"}
        doc |= {"approved_at": "2026-12-11T10:00:00+00:00"} | over
        path = self.tmp / "approval.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def rows(self, f: Callable[[Doc], Doc | None]) -> list[Doc]:
        return [r for s in self.m["schedule"] if (r := f(s)) is not None]


class TestManifest(Fixture):
    def test_cohort_quota_and_deterministic(self) -> None:
        self.assertTrue(self.m["valid"], self.m["problems"])
        classes = [c["class"] for c in self.m["cohort"]]
        self.assertEqual(classes, ["mech"] * 3 + ["mid"] * 3 + ["deep"] * 2)
        again = pb.build_manifest(self.base, runner(git_log()), self.prices, "2.1.0")
        self.assertEqual(pb.canon(again), pb.canon(self.m))
        for cls, n in pb.QUOTA.items():
            pool = [
                t
                for t in TICKED
                if pb.CLASS_OF.get({"T-000": "mech", "T-001": "default", "T-002": "deep"}[t[:5]]) == cls
            ]
            want = sorted(pool, key=pb.rank)[:n]
            self.assertEqual([c["task"] for c in self.m["cohort"] if c["class"] == cls], want)

    def test_cohort_excludes_ineligible_and_pins_commit(self) -> None:
        ids = {c["task"] for c in self.m["cohort"]}
        self.assertTrue(ids.isdisjoint({"T-0100", "T-0101", "T-0102", "T-0103", "T-5504", "T-5505", "T-5507"}))
        first = next((c for c in self.m["cohort"] if c["task"] == "T-0001"), None)
        if first is not None:
            self.assertEqual(first["change_sha"], sha_of("T-0001", 0))
        for c in self.m["cohort"]:
            self.assertEqual(c["replay"], c["change_sha"] + "^")
            self.assertEqual(len(c["gate_sha256"]), 64)

    def test_tick_commits_earliest_wins_and_bad_sha_skipped(self) -> None:
        got = pb.tick_commits(git_log())
        self.assertEqual(got["T-0001"], sha_of("T-0001", 0))
        self.assertNotIn("T-0102", got)

    def test_variants_and_balanced_schedule(self) -> None:
        avail = {v["key"]: v["available"] for v in self.m["variants"]}
        self.assertEqual(avail, {"tier": True, "context": True, "progress": False, "tools": True})
        sched = self.m["schedule"]
        self.assertEqual(len(sched), 3 * 8 * 2)
        self.assertEqual(len({s["run"] for s in sched}), len(sched))
        firsts = [s["arm"] for s in sched if s["slot"] == 1]
        self.assertEqual(firsts[:4], ["A", "B", "A", "B"])
        for key in ("tier", "context", "tools"):
            mine = [s["arm"] for s in sched if s["slot"] == 1 and s["variant"] == key]
            self.assertEqual(mine.count("A"), mine.count("B"))
        for i in range(0, len(sched), 2):
            self.assertEqual((sched[i]["pair"], sched[i]["task"]), (sched[i + 1]["pair"], sched[i + 1]["task"]))
            self.assertNotEqual(sched[i]["arm"], sched[i + 1]["arm"])

    def test_fixed_fields_and_no_paths(self) -> None:
        fixed = self.m["fixed"]
        self.assertEqual((fixed["harness_sha"], fixed["host"], fixed["permission_mode"]), (HEAD, "2.1.0", "auto"))
        self.assertEqual(fixed["prices"]["as_of"], "2026-12-11")
        self.assertEqual(len(fixed["settings_sha256"]), 64)
        self.assertEqual(self.m["budget"], {"cap_usd": 150.0, "days": 7, "warn": [0.7, 0.9]})
        self.assertNotIn(str(self.tmp), pb.canon(self.m))

    def test_problems(self) -> None:
        empty = ci.load_prices(write_prices(self.tmp, {}))
        bare = make_project(self.tmp / "b", settings=False)
        m = pb.build_manifest(bare, runner(None, None), empty, "khong-hop-le")
        self.assertFalse(m["valid"])
        self.assertEqual(m["fixed"]["settings_sha256"], None)
        self.assertEqual(m["fixed"]["host"], None)
        self.assertEqual(m["schedule"], [])
        for part in (pb.NO_GIT, "harness", "host", "bảng giá rỗng", "lớp cơ học thiếu 3", "không biến nào"):
            self.assertTrue(any(part in p for p in m["problems"]), part)
        m2 = pb.build_manifest(self.base, runner(git_log(), "khong-sha"), self.prices, None)
        self.assertEqual(m2["fixed"]["harness_sha"], None)

    def test_manifest_cli_writes_once(self) -> None:
        out = self.tmp / "m.json"
        argv = ["--prices", str(self.prices_path), "manifest", "--project", str(self.base), "--host", "2.1.0"]
        code, text, _ = call([*argv, "--out", str(out)], runner=runner(git_log()))
        self.assertEqual(code, 0)
        self.assertIn(pb.sha256(pb.canon(self.m)), text)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8")), self.m)
        self.assertEqual(call([*argv, "--out", str(out)], runner=runner(git_log()))[0], 0)  # cùng nội dung: được
        code, _, err = call([*argv[:-1], "9.9.9", "--out", str(out)], runner=runner(git_log()))
        self.assertEqual(code, 1)
        self.assertIn("không ghi đè", err)

    def test_manifest_cli_default_prices(self) -> None:
        out = self.tmp / "m2.json"
        code, _, _ = call(
            ["manifest", "--project", str(self.base), "--host", "2.1.0", "--out", str(out)], runner=runner(git_log())
        )
        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(out.read_text(encoding="utf-8"))["fixed"]["prices"], pb.prices_doc(ci.load_prices())
        )


class TestCost(Fixture):
    def cost(self, usage: object) -> tuple[Fraction | None, dict[str, Fraction | None]]:
        return pb.run_cost({"usage": usage}, self.prices)

    def test_priced_by_kind_and_band(self) -> None:
        usage = [
            {"model": "m-std", "kind": "task", "tokens": {"in": 1_000_000, "out": 1_000_000}},
            {"model": "m-std", "kind": "rework", "tokens": {"in": 0, "out": 0, "cr": 1_000_000}},
            {"model": "m-long", "kind": "audit", "single_message": True, "tokens": {"in": 101, "out": 0}},
            {"model": "m-long", "kind": "ci_triage", "tokens": {"in": 100, "out": 0}},
            {"model": "m-std", "kind": "khác", "tokens": {"in": 0, "out": 1_000_000}},
        ]
        total, by = self.cost(usage)
        self.assertAlmostEqual(by["task"] or 0, 44.0)
        self.assertAlmostEqual(by["rework"] or 0, 0.2)
        self.assertAlmostEqual(by["audit"] or 0, 101 * 2 / 1e6)
        self.assertAlmostEqual(by["ci_triage"] or 0, 100 / 1e6)
        self.assertAlmostEqual(total or 0, 44.2 + 302 / 1e6)

    def test_long_band_needs_a_declared_single_message(self) -> None:
        # AUD-CODE-098: mục gộp nhiều tin nhắn không được tính dải long (đắt gấp nhiều lần) khi không chứng minh được.
        merged = {"model": "m-long", "kind": "task", "tokens": {"in": 101, "out": 0}}
        self.assertIsNone(self.cost([merged])[0])
        self.assertIsNone(self.cost([merged | {"single_message": "true"}])[0])
        self.assertIsNone(self.cost([merged | {"single_message": 1}])[0])
        single = self.cost([merged | {"single_message": True}])[0]
        self.assertAlmostEqual(single or 0, 101 * 2 / 1e6)
        # Dưới ngưỡng thì không cần khai; khai thừa không đổi giá dải std.
        under = {"model": "m-long", "kind": "task", "tokens": {"in": 100, "out": 0}}
        self.assertAlmostEqual(self.cost([under])[0] or 0, 100 / 1e6)
        self.assertAlmostEqual(self.cost([under | {"single_message": True}])[0] or 0, 100 / 1e6)

    def test_missing_usage_is_unknown_not_zero(self) -> None:
        cases: list[object] = [
            None,
            [],
            ["không phải object"],
            [{"model": "m-std", "tokens": "x"}],
            [{"model": "m-la", "tokens": {"in": 1, "out": 1}}],
            [{"model": 7, "tokens": {"in": 1, "out": 1}}],
            [{"model": "m-std", "standard": False, "tokens": {"in": 1, "out": 1}}],
            [{"model": "m-std", "tokens": {"in": 1, "out": 1, "rs": 5}}],
            [{"model": "m-std", "tokens": {"in": 1}}],
            [{"model": "m-std", "tokens": {"in": -1, "out": 1}}],
        ]
        for usage in cases:
            self.assertIsNone(self.cost(usage)[0], usage)
        total, by = self.cost(
            [{"model": "m-la", "tokens": {"in": 1, "out": 1}}, {"model": "m-std", "tokens": {"in": 1, "out": 0}}]
        )
        self.assertIsNone(total)
        self.assertIsNone(by["task"])

    def test_band_row_without_dict(self) -> None:
        odd = ci.Prices("s", "2026-12-11", {"m": {"std": "x"}})
        self.assertIsNone(pb.band_row("m", {}, odd))

    def test_exact_cost_survives_a_product_outside_float_range(self) -> None:
        data = {
            "tokens": {"in": 10**300, "out": 0},
            "price": {"usd_per_mtok_in": 1e20, "usd_per_mtok_out": 0, "source": "s", "as_of": "2026-12-11"},
        }
        exact = pb.xt_flow._cost_usd_exact(data)
        self.assertEqual(exact, 10**314)
        self.assertEqual(pb.xt_flow._cost_usd(data), float("inf"))


class TestBudget(Fixture):
    def test_warn_70_90_and_stop_at_cap(self) -> None:
        led = pb.account(self.m, self.rows(lambda s: result(s, 10.0))[:15], self.prices, T0)
        self.assertEqual([(w["level"], w["run"]) for w in led.warnings], [(0.7, "R-011"), (0.9, "R-014")])
        self.assertEqual(led.stop, {"code": "cap", "run": "R-016", "reason": "chạm trần 150 USD"})
        self.assertAlmostEqual(led.spent, 150.0)
        self.assertEqual([r["status"] for r in led.rows[14:17]], ["done", "not_run", "not_run"])
        self.assertTrue(all(r["status"] == "not_run" for r in led.rows[15:]))

    def test_one_run_crosses_both_warnings(self) -> None:
        led = pb.account(self.m, self.rows(lambda s: result(s, 140.0 if s["run"] == "R-001" else 1.0)), self.prices, T0)
        self.assertEqual([w["run"] for w in led.warnings], ["R-001", "R-001"])

    def test_expired_after_seven_days(self) -> None:
        def f(s: Doc) -> Doc:
            late = T0 + datetime.timedelta(days=7 if s["run"] == "R-003" else 0)
            return result(s, 0.1, started=late.isoformat())

        led = pb.account(self.m, self.rows(f)[:3], self.prices, T0)
        self.assertEqual(led.stop, {"code": "expired", "run": "R-003", "reason": "hết hạn 7 ngày"})
        self.assertEqual(led.rows[2]["status"], "done")
        self.assertEqual(led.after_stop, ["R-003"])

    def test_unknown_usage_stops_new_runs(self) -> None:
        led = pb.account(self.m, [result(self.m["schedule"][0], 1.0, usage=[])], self.prices, T0)
        self.assertEqual(led.unknown, ["R-001"])
        self.assertEqual(led.stop and led.stop["code"], "unknown_usage")
        rep = pb.build_report(self.m, led)
        self.assertFalse(rep["budget"]["spent_complete"])
        self.assertIn("cận dưới", "\n".join(pb.budget_lines(rep)))
        self.assertIsNone(rep["rows"][0]["usd"])
        self.assertIn("| tier | A | 1 | 1 | unknown | unknown |", pb.render_report(rep))

    def test_pending_and_no_results(self) -> None:
        led = pb.account(self.m, [result(self.m["schedule"][0], 1.0), {"run": 5}, {"x": 1}], self.prices, T0)
        self.assertEqual([r["status"] for r in led.rows[:2]], ["done", "pending"])
        empty = pb.account(self.m, [], self.prices, T0)
        self.assertTrue(all(r["status"] == "pending" for r in empty.rows))
        self.assertIsNone(empty.stop)
        rep = pb.build_report(self.m, empty)
        for v in rep["variants"]:
            self.assertEqual(v["verdict"], pb.NO_DATA)
            self.assertIsNone(v["A"]["first_green_rate"])

    def test_concurrent_accounting_is_isolated(self) -> None:
        rows = self.rows(lambda s: result(s, 10.0))
        outs: list[str] = []

        def work() -> None:
            outs.append(pb.canon(pb.build_report(self.m, pb.account(self.m, rows, self.prices, T0))))

        threads = [threading.Thread(target=work) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(set(outs)), 1)
        self.assertEqual(len(outs), 4)


def stats(**over: Any) -> Doc:
    base: Doc = {
        "runs": 8,
        "completed": 8,
        "usd": 80.0,
        "usd_per_completed": 10.0,
        "gate_n": 8,
        "first_green_rate": 1.0,
        "critical": 0,
        "p90_wall_s": 100.0,
    }
    return base | over


class TestVerdict(Fixture):
    V = {"key": "tier", "available": True, "reason": ""}

    def judge(self, a: Doc, b: Doc, n: int = 8, ratio: tuple[float, float] | None = (0.4, 0.6)) -> tuple[str, str]:
        return pb.verdict(self.V, a, b, n, ratio, 8)

    def test_pass_fail_and_no_data(self) -> None:
        cheap = stats(usd_per_completed=5.0)
        cases = [
            (stats(), cheap, 8, (0.4, 0.6), pb.PASS, "chi phí giảm"),
            (stats(), stats(usd_per_completed=5.0, first_green_rate=0.95), 8, (0.4, 0.6), pb.PASS, ""),
            (stats(), stats(usd_per_completed=5.0, first_green_rate=0.875), 8, (0.4, 0.6), pb.FAIL, "5 điểm"),
            (stats(), stats(usd_per_completed=5.0, critical=1), 8, (0.4, 0.6), pb.FAIL, "critical"),
            (stats(), stats(usd_per_completed=5.0, p90_wall_s=111.0), 8, (0.4, 0.6), pb.FAIL, "wall"),
            (stats(), stats(usd_per_completed=5.0, p90_wall_s=110.0), 8, (0.4, 0.6), pb.PASS, ""),
            (stats(p90_wall_s=None), cheap, 8, (0.4, 0.6), pb.NO_DATA, "wall_s"),
            (stats(), stats(p90_wall_s=None, usd_per_completed=5.0), 8, (0.4, 0.6), pb.NO_DATA, "wall_s"),
            (stats(), stats(usd_per_completed=10.0), 8, (0.9, 1.1), pb.FAIL, "không giảm"),
            (stats(), cheap, 8, (0.4, 1.0), pb.NO_DATA, "nhiễu"),
            (stats(), cheap, 8, None, pb.NO_DATA, "nhiễu"),
            (stats(), cheap, 7, (0.4, 0.6), pb.NO_DATA, "7/8"),
            (stats(runs=7), cheap, 8, (0.4, 0.6), pb.NO_DATA, "cặp"),
            (stats(), stats(runs=7), 8, (0.4, 0.6), pb.NO_DATA, "cặp"),
            (stats(usd=None), cheap, 8, (0.4, 0.6), pb.NO_DATA, "unknown"),
            (stats(), stats(usd=None), 8, (0.4, 0.6), pb.NO_DATA, "unknown"),
            (stats(usd_per_completed=None), cheap, 8, (0.4, 0.6), pb.NO_DATA, "mẫu số 0"),
            (stats(), stats(usd_per_completed=None), 8, (0.4, 0.6), pb.NO_DATA, "mẫu số 0"),
            (stats(gate_n=1), cheap, 8, (0.4, 0.6), pb.NO_DATA, "Gate"),
            (stats(), cheap | {"gate_n": 1}, 8, (0.4, 0.6), pb.NO_DATA, "Gate"),
            (stats(critical=None), cheap, 8, (0.4, 0.6), pb.NO_DATA, "critical"),
            (stats(), stats(critical=None), 8, (0.4, 0.6), pb.NO_DATA, "critical"),
        ]
        for a, b, n, ratio, want, why in cases:
            got = self.judge(a, b, n, ratio)
            self.assertEqual(got[0], want, (b, got))
            self.assertIn(why, got[1])

    def test_unavailable_variant(self) -> None:
        got = pb.verdict({"available": False, "reason": "chưa có"}, stats(), stats(), 0, None, 8)
        self.assertEqual(got, (pb.NO_DATA, "biến chưa có (chưa có)"))

    def test_bootstrap_deterministic_and_edges(self) -> None:
        pairs = [(4.0, 2.0), (4.0, 2.1), (3.0, 1.0), (5.0, 2.0)]
        ci95 = pb.bootstrap(pairs, "tier")
        self.assertEqual(ci95, pb.bootstrap(pairs, "tier"))
        assert ci95 is not None
        self.assertLess(ci95[1], 1.0)
        self.assertLessEqual(ci95[0], ci95[1])
        self.assertIsNone(pb.bootstrap([], "tier"))
        self.assertIsNone(pb.bootstrap([(0.0, 1.0)], "tier"))
        mixed = pb.bootstrap([(0.0, 1.0), (4.0, 2.0)], "tier")
        self.assertIsNotNone(mixed)

    def test_end_to_end_pass_fail_and_zero_denominator(self) -> None:
        def f(s: Doc) -> Doc:
            if s["variant"] == "tier":
                return result(s, 0.4 if s["arm"] == "A" else 0.2)
            if s["variant"] == "context":
                return result(s, 0.4, gate_first_green=s["arm"] == "A" or s["task"] != self.m["cohort"][0]["task"])
            return result(s, 0.3, completed=False)

        rep = pb.build_report(self.m, pb.account(self.m, self.rows(f), self.prices, T0))
        got = {v["key"]: (v["verdict"], v["why"]) for v in rep["variants"]}
        self.assertEqual(got["tier"][0], pb.PASS)
        self.assertEqual(got["context"], (pb.FAIL, "Gate xanh lần đầu giảm quá 5 điểm"))
        self.assertEqual(got["tools"], (pb.NO_DATA, "mẫu số 0: không task nào hoàn thành ở một nhánh"))
        self.assertEqual(got["progress"][0], pb.NO_DATA)
        tier = rep["variants"][0]
        self.assertAlmostEqual(tier["A"]["usd_per_completed"], 0.4)
        self.assertEqual(tier["A"]["wilson95"][1], 1.0)
        text = pb.render_report(rep)
        self.assertIn("**đạt**", text)
        self.assertIn("chưa đo (mẫu số 0)", text)

    def test_warm_cache_excluded(self) -> None:
        rows = self.rows(lambda s: result(s, 0.2, cache_start="warm" if s["run"] == "R-001" else "lạ"))
        rep = pb.build_report(self.m, pb.account(self.m, rows, self.prices, T0))
        self.assertEqual(rep["excluded_cache"], len(rows))
        self.assertEqual(rep["rows"][0]["cache_start"], "warm")
        self.assertEqual(rep["rows"][1]["cache_start"], "unknown")


class TestCli(Fixture):
    def all_results(self) -> Path:
        return write_results(
            self.tmp, self.rows(lambda s: result(s, 0.4 if s["arm"] == "A" else 0.2)), "không json\n[1]\n\n"
        )

    def run_cli(self, *argv: str) -> tuple[int, str, str]:
        return call(["--prices", str(self.prices_path), "run", *argv], now=T0)

    def test_refuses_without_manifest_or_invalid(self) -> None:
        code, _, err = self.run_cli("--manifest", str(self.tmp / "khong-co.json"), "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("thiếu manifest", err)
        self.assertNotIn(str(self.tmp), err)
        bad = dict(self.m, valid=False, problems=["x"])
        self.assertIn("chưa hợp lệ: x", self.run_cli("--manifest", str(self.write_manifest(bad)))[2])
        over = dict(self.m, budget={"cap_usd": 500.0, "days": 30})
        err = self.run_cli("--manifest", str(self.write_manifest(over)))[2]
        self.assertIn("vượt 150 USD", err)
        self.assertIn("vượt 7 ngày", err)
        for doc in (dict(self.m, budget="x", schema=2), dict(self.m, schedule=[], problems=None, valid=False)):
            self.assertEqual(pb.manifest_errors(doc) != [], True)

    def test_refuses_changed_prices(self) -> None:
        code, _, err = call(["run", "--manifest", str(self.write_manifest()), "--dry-run"], now=T0)
        self.assertEqual(code, 2)
        self.assertIn("bảng giá", err)

    def test_report_doc_and_check_refuse_repricing(self) -> None:
        manifest = self.write_manifest()
        results = self.all_results()
        saved = self.tmp / "report.md"
        tail = ["--manifest", str(manifest), "--results", str(results)]
        prefix = ["--prices", str(self.prices_path)]
        self.assertEqual(call([*prefix, "doc", *tail, "--out", str(saved)])[0], 0)
        before = saved.read_text(encoding="utf-8")
        prices = json.loads(self.prices_path.read_text(encoding="utf-8"))
        prices["prices"]["models"]["m-std"]["std"][0] = 8
        self.prices_path.write_text(json.dumps(prices), encoding="utf-8")
        self.assertEqual(call([*prefix, "report", *tail])[0], 2)
        self.assertEqual(call([*prefix, "doc", *tail, "--out", str(saved)])[0], 2)
        self.assertEqual(saved.read_text(encoding="utf-8"), before)
        self.assertEqual(call([*prefix, "check", str(saved), *tail])[0], 1)

    def test_dry_run_simulates_without_approval(self) -> None:
        code, out, _ = self.run_cli(
            "--manifest", str(self.write_manifest()), "--results", str(self.all_results()), "--dry-run"
        )
        self.assertEqual(code, 0)
        self.assertIn("MÔ PHỎNG", out)
        self.assertIn("dòng kết quả hỏng: 2", out)
        self.assertNotIn(CANARY, out)

    def test_damaged_results_block_complete_cost_and_quality(self) -> None:
        manifest = self.write_manifest()
        full = self.rows(lambda s: result(s, 1 if s["arm"] == "A" else 0.4))
        results = write_results(self.tmp, full)
        tail = ["--manifest", str(manifest), "--results", str(results)]
        prefix = ["--prices", str(self.prices_path)]
        control = call([*prefix, "report", *tail])
        self.assertEqual(control[0], 0)
        baseline = json.loads(control[1].split("```json\n")[1].split("```")[0])
        self.assertIn(pb.PASS, [v["verdict"] for v in baseline["variants"]])
        for rows in (full[:1], full):
            write_results(self.tmp, rows, '{"run":"R-')
            code, out, _ = call([*prefix, "report", *tail])
            self.assertEqual(code, 0)
            rep = json.loads(out.split("```json\n")[1].split("```")[0])
            self.assertEqual(rep["bad_lines"], 1)
            self.assertFalse(rep["budget"]["spent_complete"])
            known = sum(1 if s["arm"] == "A" else 0.4 for s in self.m["schedule"][: len(rows)])
            self.assertAlmostEqual(rep["budget"]["spent_usd"], known)
            self.assertTrue(all(v["verdict"] == pb.NO_DATA for v in rep["variants"]))
            self.assertIn("cận dưới", out)
        code, _, err = self.run_cli(*tail, "--approval", str(self.write_approval()))
        self.assertEqual(code, 2)
        self.assertIn("dòng kết quả hỏng", err)

    def test_unreadable_supplied_results_fail_closed(self) -> None:
        manifest = self.write_manifest()
        invalid = self.tmp / "invalid.jsonl"
        invalid.write_bytes(b"\xff")
        saved = self.tmp / "report.md"
        prefix = ["--prices", str(self.prices_path)]
        self.assertEqual(call([*prefix, "doc", "--manifest", str(manifest), "--out", str(saved)])[0], 0)
        before = saved.read_bytes()
        for path in (self.tmp / "missing.jsonl", self.tmp, invalid):
            tail = ["--manifest", str(manifest), "--results", str(path)]
            cases = (
                ("run", [*tail, "--dry-run"], 2),
                ("report", tail, 2),
                ("doc", [*tail, "--out", str(saved)], 2),
                ("check", [str(saved), *tail], 1),
            )
            for command, args, expected in cases:
                with self.subTest(command=command, path=path.name):
                    code, out, err = call([*prefix, command, *args], now=T0)
                    self.assertEqual(code, expected)
                    self.assertEqual(out, "")
                    self.assertIn("không đọc được tệp kết quả", err)
                    self.assertNotIn(str(path), err)
        self.assertEqual(saved.read_bytes(), before)
        self.assertEqual(call([*prefix, "doc", "--results", str(invalid)])[0], 2)

    def test_real_run_refused_until_d802(self) -> None:
        man = str(self.write_manifest())
        code, _, err = self.run_cli("--manifest", man)
        self.assertEqual(code, 2)
        self.assertIn("thiếu phê duyệt", err)
        code, _, err = self.run_cli(
            "--manifest", man, "--approval", str(self.write_approval(approved_by=" ", approved_at="hôm qua"))
        )
        self.assertEqual(code, 2)
        self.assertIn("thiếu người duyệt", err)
        self.assertIn("thời điểm UTC", err)
        other = dict(self.m, seed="khác")
        self.assertIn("không khớp", self.run_cli("--manifest", man, "--approval", str(self.write_approval(other)))[2])
        approval = str(self.write_approval())
        code, _, err = self.run_cli("--manifest", man, "--approval", approval)
        self.assertEqual(code, 3)
        self.assertIn("D-802", err)
        spent = write_results(self.tmp, self.rows(lambda s: result(s, 10.0)))
        code, _, err = self.run_cli("--manifest", man, "--approval", approval, "--results", str(spent))
        self.assertEqual(code, 2)
        self.assertIn("chạm trần 150 USD", err)

    def test_real_run_uses_clock_when_now_missing(self) -> None:
        with mock.patch.object(pb, "utc_now", return_value=T0) as clock:
            code, _, _ = call(
                ["--prices", str(self.prices_path), "run", "--manifest", str(self.write_manifest()), "--dry-run"]
            )
        self.assertEqual(code, 0)
        clock.assert_called_once()
        self.assertIsNotNone(pb.utc_now().tzinfo)

    def test_report_deterministic_private(self) -> None:
        argv = [
            "--prices",
            str(self.prices_path),
            "report",
            "--manifest",
            str(self.write_manifest()),
            "--results",
            str(self.all_results()),
        ]
        first, second = call(argv), call(argv)
        self.assertEqual(first, second)
        self.assertEqual(first[0], 0)
        for leak in (CANARY, str(self.tmp), "/home/someone"):
            self.assertNotIn(leak, first[1])
        self.assertEqual(call(["report", "--manifest", str(self.tmp / "khong.json")])[0], 2)
        code, out, _ = call(["--prices", str(self.prices_path), "report", "--manifest", str(self.write_manifest())])
        self.assertEqual(code, 0)
        self.assertIn("0 xong", out)

    def test_doc_and_check(self) -> None:
        saved = ROOT / "docs" / "ops" / "COST-BENCH.md"
        with mock.patch.multiple(pb, **PILOT_NOW):  # tệp lưu sinh từ hằng pilot thật, không từ quy mô D-795 đã vá
            self.assertEqual(call(["check", str(saved)])[:2], (0, "OK\n"))
            self.assertIn("**Chưa chạy.** 0 lượt, 0 USD", saved.read_text(encoding="utf-8"))
            code, out, _ = call(["doc"])
            self.assertEqual((code, out), (0, saved.read_text(encoding="utf-8")))
        out_path = self.tmp / "BENCH.md"
        man, res = str(self.write_manifest()), str(self.all_results())
        argv = ["--prices", str(self.prices_path), "doc", "--manifest", man, "--results", res, "--out", str(out_path)]
        self.assertEqual(call(argv)[0], 0)
        self.assertIn("```json", out_path.read_text(encoding="utf-8"))
        check = ["--prices", str(self.prices_path), "check", str(out_path), "--manifest", man, "--results", res]
        self.assertEqual(call(check)[0], 0)
        self.assertEqual(call(["check", str(out_path)])[0], 1)
        self.assertEqual(call(["check", str(self.tmp / "khong.md")])[0], 1)
        self.assertEqual(call(["doc", "--manifest", str(self.tmp / "khong.json")])[0], 2)
        self.assertEqual(call(["check", str(saved), "--manifest", str(self.tmp / "khong.json")])[0], 1)

    def test_loaders(self) -> None:
        self.assertEqual(pb.load_results(None), ([], 0))
        with self.assertRaises(FileNotFoundError):
            pb.load_results(self.tmp / "khong.jsonl")
        self.assertIsNone(pb.load_json(None))
        lst = self.tmp / "list.json"
        lst.write_text("[1]", encoding="utf-8")
        self.assertIsNone(pb.load_json(lst))
        self.assertEqual(pb.report_now([]), pb.cb.UTC_FLOOR)

    def test_module_entrypoint(self) -> None:
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["paired_bench.py", "doc"]), contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "paired_bench.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("Chưa chạy", out.getvalue())


class TestPilotD811(Fixture):
    """Hằng thật của mã: trần 50 USD, 2 task lớp vừa, một biến context, dưới 6 cặp thì không kết luận."""

    pilot = True

    def test_scope_fits_cap(self) -> None:
        self.assertEqual(self.m["budget"]["cap_usd"], 50.0)
        self.assertEqual(self.m["decision"], "D-811")
        self.assertEqual([c["class"] for c in self.m["cohort"]], ["mid", "mid"])
        avail = {v["key"]: v["available"] for v in self.m["variants"]}
        self.assertEqual(avail, {"tier": False, "context": True, "progress": False, "tools": False})
        reasons = {v["key"]: v["reason"] for v in self.m["variants"]}
        self.assertIn("ngoài phạm vi pilot", reasons["tier"])
        self.assertEqual(len(self.m["schedule"]), 4)
        self.assertEqual({s["variant"] for s in self.m["schedule"]}, {"context"})
        self.assertTrue(self.m["valid"], self.m["problems"])

    def test_cap_refuses_old_150(self) -> None:
        over = dict(self.m, budget={"cap_usd": 150.0, "days": 7})
        self.assertTrue(any("vượt 50 USD" in e for e in pb.manifest_errors(over)))
        self.assertEqual(pb.manifest_errors(self.m), [])

    def test_decimal_costs_stop_exactly_at_cap(self) -> None:
        rows = [result(s, usd) for s, usd in zip(self.m["schedule"], [14.11, 17.99, 17.90])]
        led = pb.account(self.m, rows, self.prices, T0)
        self.assertEqual(led.stop and led.stop["code"], "cap")
        self.assertEqual(led.rows[-1]["status"], "not_run")

    def test_already_completed_run_is_counted_after_stop(self) -> None:
        rows = [result(s, usd) for s, usd in zip(self.m["schedule"], [20, 20, 10, 1], strict=True)]
        rep = pb.build_report(self.m, pb.account(self.m, rows, self.prices, T0))
        self.assertEqual(rep["budget"]["stop"]["code"], "cap")
        self.assertEqual(rep["budget"]["spent_usd"], 51)
        self.assertFalse(rep["budget"]["spent_complete"])
        self.assertEqual(rep["budget"]["after_stop_runs"], [rows[-1]["run"]])
        self.assertEqual(rep["runs"]["done"], 4)
        self.assertIn("1 kết quả sau điểm dừng", pb.render_report(rep))

    def test_never_concludes_below_min_pairs(self) -> None:
        v = {"key": "context", "available": True, "reason": ""}
        cheap = stats(usd_per_completed=1.0)
        got = pb.verdict(v, stats(), cheap, 2, (0.1, 0.2), 2)
        self.assertEqual(got[0], pb.NO_DATA)
        self.assertIn("pilot 2 cặp < 6", got[1])
        self.assertEqual(pb.verdict(v, stats(), cheap, 6, (0.1, 0.2), 6)[0], pb.PASS)


if __name__ == "__main__":
    unittest.main()
