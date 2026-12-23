"""T-5844: bộ chạy đo sản phẩm, thử bằng agent giả (tệp Python, 0 USD). Thiếu usage, vượt trần hay sai băm bộ nghiệm thu thì từ
chối và không ghi kết quả; không có đường chạy trả phí mặc định."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import runpy
import shlex
import shutil
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt
import xt_cost_ingest as ci

from xt_eng import bench_power as bp
from xt_eng import paired_bench as pb
from xt_eng import product_bench as pr

BRIEFS = (
    "holdout/saas-warehouse-returns",
    "holdout/edu-class-attendance",
    "holdout/saas-fleet-maintenance",
    "holdout/edu-assignment-feedback",
)
PRICES = {
    "prices": {
        "source": "https://example.test/pricing",
        "as_of": "2026-12-11",
        "order": ["in", "cw5", "cw1h", "cr", "out"],
        "models": {"fake-model": {"std": [4, 5, 8, 0.2, 20]}},
    }
}
# Agent giả: argv = <chế độ> <thư mục bộ nghiệm thu>; 1 USD = 50 000 token ra.
AGENT = """
import json, os, pathlib, subprocess, sys, time
mode, suite = sys.argv[1], pathlib.Path(sys.argv[2])
arm = os.environ["XT_BENCH_ARM"]
pathlib.Path("app.txt").write_text("mo ghi huy quyen luu", encoding="utf-8")
pathlib.Path("env.json").write_text(json.dumps({k: v for k, v in os.environ.items() if k.startswith("XT_BENCH")}))
pathlib.Path("seen.json").write_text(json.dumps(sorted(p.name for p in pathlib.Path(".").iterdir())))
print("nhật ký riêng của agent", file=sys.stderr)
usd = {"over": 3, "b_dear": 2 if arm == "B" else 1}.get(mode, 1)
usage = [{"model": "la" if mode == "unpriced" else "fake-model", "tokens": {"in": 0, "out": usd * 50000}}]
if mode == "nousage":
    usage = []
if mode == "tamper":
    (suite / "run.py").write_text("print('{}')", encoding="utf-8")
if mode == "slow":
    time.sleep(600)
if mode == "child":
    code = "import pathlib,time; time.sleep(600)"
    child = subprocess.Popen([sys.executable, "-c", code])
    pathlib.Path("child.pid").write_text(str(child.pid))
if mode == "garbage":
    print("không phải JSON")
else:
    print(json.dumps({"finished": mode != "half", "usage": usage}))
sys.exit(1 if mode == "crash" else 0)
"""
SUITE = """
import json, pathlib, sys
app = pathlib.Path(sys.argv[1]) / "app.txt"
text = app.read_text(encoding="utf-8").split() if app.is_file() else []
print(json.dumps({w: w in text for w in ("mo", "ghi", "huy", "quyen", "luu")}))
"""
PY = (sys.executable, "-I", "-S")  # khởi động nhẹ: bộ nghiệm thu chạy một tiến trình mỗi đột biến
WORDS = ("mo", "ghi", "huy", "quyen", "luu")


def make_suite(root: Path) -> Path:
    """Bộ nghiệm thu năm ca; tám đột biến, mỗi đột biến thiếu một từ (một chức năng)."""
    mutants = {f"m{i}": WORDS[i % 5] in ("quyen", "luu") for i in range(8)}
    root.mkdir(parents=True)
    (root / "run.py").write_text(SUITE, encoding="utf-8")
    for name, words in [("reference", WORDS)] + [
        (f"mutants/m{i}", tuple(w for w in WORDS if w != WORDS[i % 5])) for i in range(8)
    ]:
        (root / name).mkdir(parents=True)
        (root / name / "app.txt").write_text(" ".join(words), encoding="utf-8")
    doc = {
        "command": [*PY, "run.py"],
        "cases": {w: w in ("quyen", "luu") for w in WORDS},
        "mutants": mutants,
    }
    (root / "suite.json").write_text(json.dumps(doc), encoding="utf-8")
    return root


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.suite = make_suite(self.tmp / "suite")
        self.agent = self.tmp / "agent.py"
        self.agent.write_text(AGENT, encoding="utf-8")
        self.prices = self.tmp / "prices.json"
        self.prices.write_text(json.dumps(PRICES), encoding="utf-8")
        self.manifest = self.tmp / "manifest.json"
        self.approval = self.tmp / "approval.json"
        self.results = self.tmp / "results.jsonl"
        self.work = self.tmp / "work"

    def cli(self, *argv: str) -> tuple[int, str]:
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
            code = pr.main(["--prices", str(self.prices), *argv])
        return code, out.getvalue()

    def make(
        self, mode: str = "ok", cap: str = "100", each: str = "2", timeout: str = "60", *extra: str
    ) -> tuple[int, str]:
        pairs = [x for b in BRIEFS for x in ("--pair", f"{b}={self.suite}")]
        agent = shlex.join([*PY, str(self.agent), mode, str(self.suite)])
        budget = ["--cap-usd", cap, "--run-cap-usd", each, "--run-timeout", timeout]
        return self.cli(
            "manifest", *pairs, "--agent", agent, "--host", "2.1.0", *budget, "--out", str(self.manifest), *extra
        )

    def approve(self, **change: object) -> None:
        sha = pb.sha256(pb.canon(json.loads(self.manifest.read_text(encoding="utf-8"))))
        doc = {
            "manifest_sha256": sha,
            "approved_by": "chủ",
            "approved_at": "2026-12-23T00:00:00Z",
            "decision": "D-9999",
        }
        self.approval.write_text(json.dumps(doc | change), encoding="utf-8")

    def ready(self, mode: str = "ok", **kw: str) -> None:
        code, text = self.make(mode, **kw)
        self.assertEqual(code, 0, text)
        self.approve()

    def run_bench(self, cap: str | None = "100", runs: int = 1) -> tuple[int, str]:
        extra = ["--cap-usd", cap] if cap else []
        files = ["--manifest", str(self.manifest), "--results", str(self.results)]
        return self.cli(
            "run", *files, "--approval", str(self.approval), "--work", str(self.work), "--max-runs", str(runs), *extra
        )

    def report(self) -> tuple[int, str]:
        return self.cli("report", "--manifest", str(self.manifest), "--results", str(self.results))

    def rows(self, path: Path | None = None) -> list[dict[str, Any]]:
        path = path or self.results
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def spend(self) -> list[dict[str, Any]]:
        return self.rows(pr.spend_path(self.results))

    def refused(self, got: tuple[int, str], why: str) -> None:
        self.assertEqual(got[0], 2, got[1])
        self.assertIn("TỪ CHỐI", got[1])
        self.assertIn(why, got[1])


class RunTest(Base):
    def test_fake_agent_end_to_end_stops_when_b_is_dearer(self) -> None:
        self.ready("b_dear")
        code, text = self.run_bench(runs=20)
        self.assertEqual(code, 0, text)
        self.assertEqual(text.count("xong lượt"), 8)  # bốn cặp rồi luật dừng, không chạy tiếp dù còn lượt
        self.assertIn(f"**{bp.STOP}**", text)
        rows = self.rows()
        self.assertEqual(
            [(r["pair"], r["arm"]) for r in rows[:4]], [("P-01", "A"), ("P-01", "B"), ("P-02", "B"), ("P-02", "A")]
        )
        self.assertEqual({r["usd"] for r in rows if r["arm"] == "B"}, {2.0})
        self.assertEqual({(r["quality"], r["critical"], r["finished"]) for r in rows}, {(1.0, False, True)})
        self.assertIn("Đã tiêu 12.00 / 100 USD; 4 cặp xong", text)
        self.assertEqual(self.run_bench()[1].count("xong lượt"), 0)

    def test_no_comparison_before_the_rule_allows(self) -> None:
        self.ready()
        code, text = self.run_bench(runs=2)
        self.assertEqual(code, 0, text)
        self.assertIn("Chưa kết luận", text)
        self.assertNotIn("| P-01 |", text)
        self.assertEqual(self.report()[1], text.split("\n", 2)[2])

    def test_agent_sees_its_arm_but_not_the_suite(self) -> None:
        starter, process = self.tmp / "starter", self.tmp / "process"
        (starter / "lib").mkdir(parents=True)
        (starter / "lib" / "goi.js").write_text("x", encoding="utf-8")
        process.mkdir()
        (process / "QUY-TRINH.md").write_text("x", encoding="utf-8")
        code, text = self.make("ok", "100", "2", "60", "--starter", str(starter), "--process", str(process))
        self.assertEqual(code, 0, text)
        self.approve()
        self.assertEqual(self.run_bench(runs=2)[0], 0)
        a, b = self.work / "P-01A-001" / "P-01" / "a", self.work / "P-01B-002" / "P-01" / "b"
        seen_a, seen_b = (json.loads((d / "seen.json").read_text(encoding="utf-8")) for d in (a, b))
        self.assertLessEqual({"brief.md", "sample-data.json", "lib"}, set(seen_a) & set(seen_b))
        self.assertEqual({"reference", "QUY-TRINH.md"} & set(seen_a), set())
        self.assertLessEqual({"reference", "QUY-TRINH.md"}, set(seen_b))
        env = json.loads((a / "env.json").read_text(encoding="utf-8"))
        self.assertEqual(env, {"XT_BENCH_RUN": "P-01A-001", "XT_BENCH_ARM": "A", "XT_BENCH_RUN_CAP_USD": "2.0"})
        self.assertIn("nhật ký riêng", (self.work / "P-01A-001" / "agent.log").read_text(encoding="utf-8"))
        self.assertNotIn("nhật ký riêng", self.results.read_text(encoding="utf-8"))

    def test_unfinished_run_still_counts(self) -> None:
        for mode in ("half", "crash"):
            with self.subTest(mode):
                for path in (self.manifest, self.results, pr.spend_path(self.results)):
                    path.unlink(missing_ok=True)
                self.work = self.tmp / f"work-{mode}"
                self.ready(mode)
                self.assertEqual(self.run_bench()[0], 0)
                self.assertEqual([(r["finished"], r["usd"]) for r in self.rows()], [(False, 1.0)])


class RefusalTest(Base):
    """Mỗi ca: exit 2, nêu lý do, tệp kết quả không có dòng nào."""

    def test_missing_usage_writes_nothing_and_blocks_later_runs(self) -> None:
        for mode in ("nousage", "unpriced", "garbage"):
            with self.subTest(mode):
                for path in (self.manifest, pr.spend_path(self.results)):
                    path.unlink(missing_ok=True)
                self.work = self.tmp / f"work-{mode}"
                self.ready(mode)
                self.refused(self.run_bench(), "thiếu usage")
                self.assertFalse(self.results.exists())
                self.assertEqual([r["state"] for r in self.spend()], ["start"])
                self.refused(self.run_bench(), "không rõ số tiền")  # tiền đã ra mà không biết bao nhiêu: dừng hẳn
                self.assertEqual(len(self.spend()), 1)
                self.refused(self.report(), "không rõ số tiền")

    def test_over_run_cap_writes_nothing_but_money_is_remembered(self) -> None:
        self.ready("over")
        self.refused(self.run_bench(), "vượt trần")
        self.assertFalse(self.results.exists())
        self.assertEqual(self.spend()[-1]["usd"], 3.0)
        self.assertIn("Đã tiêu 3.00", self.report()[1])

    def test_total_cap_is_reserved_before_the_run(self) -> None:
        self.ready(cap="2.5")
        self.assertEqual(self.run_bench(cap="2.5")[0], 0)
        self.refused(self.run_bench(cap="2.5"), "có thể vượt trần 2.5 USD")  # đã tiêu 1, trần lượt 2
        self.assertEqual((len(self.rows()), len(self.spend())), (1, 2))  # không gọi agent: sổ chi không thêm dòng

    def test_suite_changed_before_run(self) -> None:
        self.ready()
        (self.suite / "run.py").write_text(SUITE + "\n# nới\n", encoding="utf-8")
        self.refused(self.run_bench(), "sai băm bộ nghiệm thu")
        self.assertFalse(self.results.exists())
        self.assertEqual(self.spend(), [])  # từ chối trước khi tốn tiền

    def test_suite_changed_by_the_agent(self) -> None:
        self.ready("tamper")
        self.refused(self.run_bench(), "sai băm bộ nghiệm thu sau khi agent chạy")
        self.assertFalse(self.results.exists())
        self.assertEqual(self.spend()[-1]["usd"], 1.0)

    def test_starter_changed(self) -> None:
        starter = self.tmp / "starter"
        starter.mkdir()
        self.assertEqual(self.make("ok", "100", "2", "60", "--starter", str(starter))[0], 0)
        self.approve()
        (starter / "moi.js").write_text("x", encoding="utf-8")
        self.refused(self.run_bench(), "sai băm gói mẫu")
        shutil.rmtree(starter)
        self.refused(self.run_bench(), "không có thư mục starter")

    def test_starter_must_not_overwrite_the_brief(self) -> None:
        starter = self.tmp / "starter"
        starter.mkdir()
        (starter / "brief.md").write_text("đề dễ hơn", encoding="utf-8")
        self.assertEqual(self.make("ok", "100", "2", "60", "--starter", str(starter))[0], 0)
        self.approve()
        self.refused(self.run_bench(), "trùng tên khi chép vào bản dựng: brief.md")
        self.assertEqual(self.spend(), [])

    def test_timeout_stops_the_agent(self) -> None:
        self.ready("slow", timeout="0.5")
        self.refused(self.run_bench(), "thiếu usage")
        self.assertFalse(self.results.exists())

    def test_leftover_children_are_stopped(self) -> None:
        self.ready("child")
        self.assertEqual(self.run_bench()[0], 0)
        pid = (self.work / "P-01A-001" / "P-01" / "a" / "child.pid").read_text(encoding="utf-8")
        stat = Path(f"/proc/{pid}/stat")
        self.assertTrue(not stat.exists() or stat.read_text(encoding="utf-8").rsplit(")", 1)[1].split()[0] == "Z")

    def test_agent_command_that_does_not_exist(self) -> None:
        self.ready()
        m = json.loads(self.manifest.read_text(encoding="utf-8"))
        m["agent"] = [str(self.tmp / "khong-co")]
        self.manifest.write_text(json.dumps(m), encoding="utf-8")
        self.approve()
        self.refused(self.run_bench(), "không chạy được lệnh")

    def test_second_runner_is_refused(self) -> None:
        self.ready()
        with pr.only_runner(self.results):
            self.refused(self.run_bench(), "một bộ chạy khác")
        self.assertEqual(self.spend(), [])
        with mock.patch.object(xt, "_fcntl", return_value=None):
            self.refused(self.run_bench(), "không có flock")

    def test_out_of_briefs(self) -> None:
        self.ready()
        code, text = self.run_bench(runs=20)
        self.refused((code, text), "hết cặp trong manifest")
        self.assertEqual(len(self.rows()), 8)


class ApprovalTest(Base):
    """Không có đường chạy trả phí mặc định."""

    def test_every_missing_permission_refuses_without_calling_the_agent(self) -> None:
        self.ready()
        self.refused(self.run_bench(cap=None), "--cap-usd phải khai")
        self.refused(self.run_bench(cap="101"), "--cap-usd phải khai và khớp")
        for change, why in (
            ({"manifest_sha256": "0" * 64}, "không khớp sha256"),
            ({"approved_by": " "}, "thiếu người duyệt"),
            ({"decision": "D-889"}, "mở lại phép đo trả phí"),
            ({"decision": None}, "mở lại phép đo trả phí"),
        ):
            self.approve(**change)
            self.refused(self.run_bench(), why)
        self.approval.unlink()
        self.refused(self.run_bench(), "thiếu phê duyệt")
        self.assertFalse(self.work.exists())
        self.assertEqual(self.spend(), [])

    def test_agent_and_caps_have_no_default(self) -> None:
        pairs = ["--pair", f"{BRIEFS[0]}={self.suite}", "--host", "2.1.0", "--out", str(self.manifest)]
        full = {"--agent": "x", "--cap-usd": "1", "--run-cap-usd": "1", "--run-timeout": "1"}
        for missing in full:
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as err:
                pr.main(["manifest", *pairs, *(x for k, v in full.items() if k != missing for x in (k, v))])
            self.assertIn(missing, err.getvalue())

    def test_pair_argument(self) -> None:
        for bad in ("chi-co-de", "=x"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                pr.main(["manifest", "--pair", bad])


class ManifestTest(Base):
    def test_manifest_is_not_overwritten(self) -> None:
        self.ready()
        self.refused(self.make(), "không ghi đè")

    def test_budget_must_be_explicit_and_sane(self) -> None:
        self.refused(self.make(cap="0"), "phải là số dương")
        self.refused(self.make(cap="nan"), "phải là số dương")
        self.refused(self.make(cap="1", each="2"), "lớn hơn trần tổng")
        self.assertFalse(self.manifest.exists())

    def test_bad_manifests(self) -> None:
        self.ready()
        good = json.loads(self.manifest.read_text(encoding="utf-8"))
        prices = ci.load_prices(self.prices)
        self.assertEqual(pr.manifest_errors(good, prices), [])
        self.assertIn("đúng schema", pr.manifest_errors(None, prices)[0])
        self.assertIn("đúng schema", pr.manifest_errors(good | {"task": "T-1"}, prices)[0])
        for change, why in (
            ({"rule_sha256": "x"}, "luật quyết đã đổi"),
            ({"prices": {}}, "bảng giá khác"),
            ({"agent": []}, "không khai lệnh agent"),
            ({"pairs": good["pairs"][:3]}, "ít nhất 4 cặp"),
            ({"pairs": [*good["pairs"], good["pairs"][0]]}, "một đề riêng"),
            ({"pairs": [1]}, "thiếu trường"),
        ):
            self.assertIn(why, " ".join(pr.manifest_errors(good | change, prices)))
        self.assertIn("bảng giá rỗng", " ".join(pr.manifest_errors(good, ci.Prices())))
        self.manifest.write_text("hỏng", encoding="utf-8")
        self.refused(self.report(), "thiếu manifest")

    def test_brief_stays_inside_the_fixture_set(self) -> None:
        with self.assertRaisesRegex(pr.Refused, "ngoài bộ đề"):
            pr.brief_root("../../..")


class SuiteTest(Base):
    def check(self) -> str:
        return pr.verify_suite(self.suite, self.tmp / "log")

    def test_good_suite_and_stable_hash(self) -> None:
        self.assertEqual(self.check(), pr.tree_sha(self.suite))

    def test_suite_that_misses_mutants_is_refused(self) -> None:
        for i in range(8):
            shutil.copy(self.suite / "reference" / "app.txt", self.suite / "mutants" / f"m{i}" / "app.txt")
        with self.assertRaisesRegex(pr.Refused, "bắt được 0,0 % đột biến"):
            self.check()

    def test_suite_that_changes_itself_is_refused(self) -> None:
        extra = "\npathlib.Path('dem.txt').write_text('x')\n"
        (self.suite / "run.py").write_text(SUITE + extra, encoding="utf-8")
        with self.assertRaisesRegex(pr.Refused, "tự đổi nội dung"):
            self.check()

    def test_broken_suite_is_not_a_zero_score(self) -> None:
        for body in ("import sys; sys.exit(1)", "print('{\"mo\": true}')", "print('[]')", "print('hỏng')"):
            (self.suite / "run.py").write_text(body, encoding="utf-8")
            with self.assertRaisesRegex(pr.Refused, "không trả đủ kết quả"):
                self.check()

    def test_bad_suite_file(self) -> None:
        good = json.loads((self.suite / "suite.json").read_text(encoding="utf-8"))
        for change, why in (
            ({"command": []}, "command"),
            ({"cases": {"a": 1}}, "cases"),
            ({"mutants": {"../x": True}}, "cases"),
        ):
            (self.suite / "suite.json").write_text(json.dumps(good | change), encoding="utf-8")
            with self.assertRaisesRegex(pr.Refused, why):
                self.check()

    def test_tree_sha_sees_names_content_and_links(self) -> None:
        root = self.tmp / "cay"
        (root / "a").mkdir(parents=True)
        (root / "a" / "x").write_text("1", encoding="utf-8")
        seen = {pr.tree_sha(root)}
        (root / "a" / "x").write_text("2", encoding="utf-8")
        seen.add(pr.tree_sha(root))
        (root / "a" / "x").rename(root / "a" / "y")
        seen.add(pr.tree_sha(root))
        os.symlink("a", root / "lien-ket")
        seen.add(pr.tree_sha(root))
        self.assertEqual(len(seen), 4)


class RecordTest(Base):
    """Sổ và kết quả đã ghi: dòng hỏng, dòng của manifest khác, dòng thiếu số đều bị từ chối."""

    def setUp(self) -> None:
        super().setUp()
        self.ready()
        self.m = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.sha = pb.sha256(pb.canon(self.m))

    def row(self, pair: dict[str, Any], arm: str, usd: float) -> dict[str, Any]:
        base = {"manifest_sha256": self.sha, "pair": pair["pair"], "arm": arm, "suite_sha256": pair["suite_sha256"]}
        return base | {"usd": usd, "quality": 1.0, "critical": False}

    def test_bad_result_rows(self) -> None:
        good = self.row(self.m["pairs"][0], "A", 1.0)
        for change, why in (
            ({"manifest_sha256": "x"}, "manifest khác"),
            ({"suite_sha256": "x"}, "sai băm"),
            ({"usd": 0}, "thiếu số"),
            ({"quality": 1.5}, "thiếu số"),
            ({"critical": None}, "thiếu số"),
            ({"arm": "C"}, "thiếu số"),
            ({"pair": None}, "thiếu số"),
        ):
            self.results.write_text(json.dumps(good | change) + "\n", encoding="utf-8")
            self.refused(self.report(), why)
        self.results.write_text("hỏng\n", encoding="utf-8")
        self.refused(self.report(), "dòng hỏng")
        self.results.unlink()
        self.results.mkdir()
        self.refused(self.report(), "không đọc được")

    def test_bad_spend_rows(self) -> None:
        pr.append(pr.spend_path(self.results), {"manifest_sha256": self.sha, "attempt": "x", "state": "lạ"})
        self.refused(self.report(), "dòng không hợp lệ")

    def test_final_report_uses_the_registered_rule(self) -> None:
        pairs = [self.m["pairs"][0] | {"pair": f"P-{i:02d}", "order": ["A", "B"]} for i in range(1, bp.MIN_PAIRS + 1)]
        big = copy.deepcopy(self.m) | {"pairs": pairs}
        rows = [self.row(p, arm, usd) for p in pairs for arm, usd in (("A", 1.0), ("B", 0.6))]
        text = "\n".join(pr.status_lines(big, rows, Fraction(32)))
        self.assertIn(f"**{bp.PASS}**", text)
        self.assertIn("| P-20 | 1.00 | 0.60 | 100,0 % | 100,0 % |", text)
        self.assertIsNone(pr.next_run(big, rows))
        rows[-1]["critical"] = True
        self.assertIn("nghiêm trọng", "\n".join(pr.status_lines(big, rows, Fraction(32))))


class LoaderTest(unittest.TestCase):
    def test_round2_is_the_design_first_tool(self) -> None:
        self.assertEqual(pr.round2().FIXTURES, ROOT / "tests" / "fixtures" / "design_first")
        with mock.patch.object(pr.importlib.util, "spec_from_file_location", return_value=None):
            with self.assertRaises(ImportError):
                pr.round2()

    def test_no_model_command_or_address_in_source(self) -> None:
        source = (ROOT / "scripts" / "xt_eng" / "product_bench.py").read_text(encoding="utf-8")
        for word in ("http" + "://", "https" + "://", "claude -p", "api_key"):
            self.assertNotIn(word, source)

    def test_module_entry(self) -> None:
        path = str(ROOT / "scripts" / "xt_eng" / "product_bench.py")
        with (
            mock.patch.object(sys, "argv", [path, "--help"]),
            mock.patch.object(sys, "path", list(sys.path)),
            mock.patch.object(sys, "dont_write_bytecode", sys.dont_write_bytecode),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(SystemExit) as caught,
        ):
            runpy.run_path(path, run_name="__main__")
        self.assertEqual(caught.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
