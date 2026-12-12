"""T-5412 (SPEC-deterministic-engineering §3, DE-I01/I02/I03): hợp đồng của pilot model merge hữu hạn.

Pilot gồm đặc tả chạy được (`tests/verification/merge/merge_model.py`), cấu hình chạy cùng ranh giới trừu tượng,
assumptions và số trạng thái đã ghi (`config.json`), trace phản ví dụ của từng biến thể sai (`traces/`) và báo cáo
`docs/ops/FORMAL-MERGE-PILOT.md`. Test này bắt: cấu hình bỏ trống (số trạng thái, assumptions, ranh giới), số ghi lệch số
chạy, biến thể sai không bị bắt hoặc trace không phát lại được, báo cáo lệch cấu hình hoặc khai đã chạy TLC khi chưa chạy.
Đáp án (invariant nào phải vỡ) lấy từ ma trận bất biến của tài liệu nguồn, không suy ngược từ mã.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = ROOT / "tests" / "verification" / "merge"
sys.path.insert(0, str(PILOT_DIR))

import merge_model as mm
import pilot

CONFIG = PILOT_DIR / "config.json"
DOC = ROOT / "docs" / "ops" / "FORMAL-MERGE-PILOT.md"
SMALL = mm.Bounds(prs=2, heads=2, base_pushes=1, policies=("strict", "loose"))  # = bounds của config.json
TINY = mm.Bounds(prs=2, heads=2, base_pushes=0, policies=("strict", "loose"))


def load() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(CONFIG.read_text(encoding="utf-8"))
    return data


def quiet_main(argv: list[str]) -> tuple[int, str]:
    """`pilot.main` với stdout gom lại (không lẫn vào log test): (exit code, output)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = pilot.main(argv)
    return rc, buf.getvalue()


def landed_ok(needs_review: bool = False) -> mm.Pr:
    """PR đủ bằng chứng ở đúng head, đã quyết merge dưới `strict` và chưa tụt sau nhánh đích."""
    review = mm.Mark("ok", True) if needs_review else None
    return mm.Pr(needs_review, check=mm.Mark("pass", True), review=review, intent=mm.Intent(True, "strict"))


class ConfigContractTest(unittest.TestCase):
    def test_recorded_config_is_complete(self) -> None:
        self.assertEqual(pilot.validate_config(load()), [])
        self.assertEqual(pilot.bounds_of(load()), SMALL)

    def test_blank_or_missing_fields_are_caught(self) -> None:
        blanks: list[tuple[tuple[str, ...], Any]] = [
            (("assumptions",), []),
            (("abstraction", "modeled"), []),
            (("abstraction", "not_modeled"), []),
            (("results", "dung", "states"), 0),
            (("results", "dung", "edges"), None),
            (("results", "dung", "depth"), -1),
            (("results", "dung", "stuck"), None),
            (("results", "bo_kiem_head", "states"), 0),
            (("results", "bo_kiem_head", "trace_len"), 0),
            (("bounds", "heads"), 0),
            (("tlc", "status"), ""),
            (("tool", "command"), ""),
        ]
        for path, value in blanks:
            with self.subTest(path=path, value=value):
                cfg = load()
                node = cfg
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = value
                errors = pilot.validate_config(cfg)
                self.assertTrue(any(path[-1] in e for e in errors), errors)
                del node[path[-1]]
                self.assertTrue(pilot.validate_config(cfg), f"thiếu {path} phải đỏ")

    def test_blank_assumption_text_or_duplicate_id_is_caught(self) -> None:
        cfg = load()
        cfg["assumptions"][0]["text"] = "  "
        self.assertTrue(any("A1" in e for e in pilot.validate_config(cfg)))
        cfg = load()
        cfg["assumptions"].append(copy.deepcopy(cfg["assumptions"][0]))
        self.assertTrue(any("trùng" in e for e in pilot.validate_config(cfg)))

    def test_every_variant_has_results_and_bad_ones_have_a_trace(self) -> None:
        cfg = load()
        del cfg["results"]["policy_cu"]
        self.assertTrue(any("policy_cu" in e for e in pilot.validate_config(cfg)))
        cfg = load()
        bad = next(v for v in cfg["variants"] if v["expect"])
        del bad["trace"]
        self.assertTrue(any(bad["name"] in e for e in pilot.validate_config(cfg)))
        cfg = load()
        cfg["variants"][1]["expect"] = "INV_KHONG_CO"
        self.assertTrue(pilot.validate_config(cfg))

    def test_tlc_cannot_be_claimed_without_its_own_numbers(self) -> None:
        cfg = load()
        self.assertEqual(cfg["tlc"]["status"], "chưa chạy")
        cfg["tlc"] = {"status": "đã chạy"}
        errors = pilot.validate_config(cfg)
        for key in ("version", "states", "exit_code"):
            self.assertTrue(any(key in e for e in errors), (key, errors))


class ModelTest(unittest.TestCase):
    def test_correct_model_keeps_every_invariant_and_can_always_land(self) -> None:
        """Phạm vi nhỏ hơn bản ghi (0 commit ngoài) để test nhanh; phạm vi đầy đủ do `check.py` duyệt (CheckScriptTest)."""
        run = mm.explore(TINY, mm.Variant("dung"), liveness=True)
        self.assertEqual(run.violation, ())
        self.assertEqual(run.stuck, 0)
        self.assertGreater(run.states, run.initial)

    def test_each_removed_guard_breaks_its_invariant(self) -> None:
        """Đáp án ở phạm vi đã ghi; biến thể sai dừng sớm nên rẻ. `expect: null` duyệt hết không gian: để `check.py`."""
        for spec in load()["variants"]:
            if spec["expect"] is None:
                continue
            with self.subTest(spec["name"]):
                run = mm.explore(SMALL, pilot.variant_of(spec))
                self.assertIn(spec["expect"], run.violation)
                self.assertEqual(run.trace[0][0], "init")
                self.assertEqual(mm.violated(run.trace[-2][1], SMALL), ())  # trạng thái ngay trước còn giữ

    def test_saved_traces_replay_under_their_variant_only(self) -> None:
        cfg = load()
        bounds = pilot.bounds_of(cfg)
        for spec in cfg["variants"]:
            if spec["expect"] is None:
                continue
            with self.subTest(spec["name"]):
                steps = json.loads((PILOT_DIR / spec["trace"]).read_text(encoding="utf-8"))["steps"]
                final = mm.replay(steps, bounds, pilot.variant_of(spec))
                self.assertIn(spec["expect"], mm.violated(final, bounds))
                # Cùng chuỗi thao tác trên model đúng: hoặc có bước không bật được, hoặc không vỡ invariant nào.
                try:
                    good = mm.replay(steps, bounds, mm.Variant("dung"))
                except mm.ReplayError:
                    continue
                self.assertEqual(mm.violated(good, bounds), ())

    def test_replay_rejects_a_tampered_step(self) -> None:
        cfg = load()
        spec = next(v for v in cfg["variants"] if v["expect"])
        steps = json.loads((PILOT_DIR / spec["trace"]).read_text(encoding="utf-8"))["steps"]
        steps[1]["action"] = "push(PR9)"
        with self.assertRaises(mm.ReplayError):
            mm.replay(steps, pilot.bounds_of(cfg), pilot.variant_of(spec))
        steps = json.loads((PILOT_DIR / spec["trace"]).read_text(encoding="utf-8"))["steps"]
        steps[-1]["state"]["ext"] = 1 - steps[-1]["state"]["ext"]
        with self.assertRaises(mm.ReplayError):
            mm.replay(steps, pilot.bounds_of(cfg), pilot.variant_of(spec))

    def test_two_prs_decided_together_under_strict(self) -> None:
        """Ca đồng thời: hai PR cùng quyết merge ở cùng base. PR0 merge trước → PR1 tụt sau: model đúng giữ PR1 (bị từ
        chối), biến thể bỏ strict cho PR1 vào với cây chưa kiểm (vỡ INV_STRICT). Dưới `loose` PR1 được phép vào."""
        both = mm.State(ext=0, policy="strict", prs=(landed_ok(), landed_ok(True)))
        after = dict(mm.successors(both, SMALL, mm.Variant("dung")))["merge(PR0)"]
        self.assertTrue(after.prs[1].behind)
        steps = dict(mm.successors(after, SMALL, mm.Variant("dung")))
        self.assertNotIn("merge(PR1)", steps)
        self.assertIsNone(steps["merge(PR1)→giữ"].prs[1].landed)
        loose_steps = dict(mm.successors(after, SMALL, mm.Variant("bo_strict", strict=False)))
        self.assertIn("INV_STRICT", mm.violated(loose_steps["merge(PR1)"], SMALL))
        relaxed = after._replace(policy="loose")
        allowed = dict(mm.successors(relaxed, SMALL, mm.Variant("dung")))
        self.assertIsNotNone(
            allowed["merge(PR1)"].prs[1].landed
        )  # quyết ở strict, merge lúc loose: kiểm lại theo loose
        self.assertEqual(mm.violated(allowed["merge(PR1)"], SMALL), ())

    def test_review_rule_allows_and_denies(self) -> None:
        """Phân quyền D-781: PR cần review chỉ vào khi review `ok` ở đúng head; PR không cần review vào không cần dấu."""
        variant = mm.Variant("dung")
        plain = mm.Pr(False, check=mm.Mark("pass", True))
        self.assertTrue(mm.evidence_ok(plain, "strict", variant))
        for review in (None, mm.Mark("ok", False), mm.Mark("changes", True)):
            with self.subTest(review=review):
                self.assertFalse(mm.evidence_ok(plain._replace(needs_review=True, review=review), "strict", variant))
        self.assertTrue(mm.evidence_ok(plain._replace(needs_review=True, review=mm.Mark("ok", True)), "loose", variant))

    def test_pin_alone_is_not_distinguishable_because_merge_is_atomic(self) -> None:
        """Ranh giới (A2): model coi merge là nguyên tử với lần kiểm lại; bỏ riêng ghim head không vỡ invariant nào."""
        stale = landed_ok()._replace(intent=mm.Intent(False, "strict"))
        state = mm.State(ext=0, policy="strict", prs=(stale, mm.Pr(False)))
        self.assertIn("merge(PR0)→giữ", dict(mm.successors(state, SMALL, mm.Variant("dung"))))
        unpinned = dict(mm.successors(state, SMALL, mm.Variant("bo_ghim_rieng", pin_head=False)))
        self.assertEqual(mm.violated(unpinned["merge(PR0)"], SMALL), ())

    def test_type_ok_catches_out_of_bound_and_non_canonical_states(self) -> None:
        good = mm.State(ext=0, policy="strict", prs=(mm.Pr(False), mm.Pr(True)))
        self.assertEqual(mm.violated(good, SMALL), ())
        bad = [
            good._replace(ext=2),
            good._replace(policy="khac"),
            good._replace(prs=(mm.Pr(False, h=2), mm.Pr(True))),
            good._replace(prs=(mm.Pr(False, review=mm.Mark("ok", True)), mm.Pr(True))),
            good._replace(prs=(mm.Pr(False, check=mm.Mark("xanh", True)), mm.Pr(True))),
            good._replace(prs=(mm.Pr(False, h=1, landed=mm.Landed(None, None, False, "strict")), mm.Pr(True))),
            good._replace(prs=(mm.Pr(False),)),
        ]
        for state in bad:
            with self.subTest(state=state):
                self.assertIn("TYPE_OK", mm.violated(state, SMALL))

    def test_state_json_round_trip(self) -> None:
        state = mm.State(
            ext=1,
            policy="loose",
            prs=(
                landed_ok(True)._replace(h=1, behind=True),
                mm.Pr(False, landed=mm.Landed(mm.Mark("pass", False), None, True, "strict")),
            ),
        )
        self.assertEqual(mm.from_json(json.loads(json.dumps(mm.render(state)))), state)

    def test_variant_rejects_unknown_recheck(self) -> None:
        with self.assertRaises(ValueError):
            mm.Variant("x", recheck="sometimes")


class DocContractTest(unittest.TestCase):
    def test_doc_matches_config(self) -> None:
        self.assertEqual(pilot.doc_errors(load(), DOC.read_text(encoding="utf-8")), [])

    def test_doc_missing_count_assumption_or_tlc_status_is_caught(self) -> None:
        cfg, text = load(), DOC.read_text(encoding="utf-8")
        states = f"{cfg['results']['dung']['states']:,}".replace(",", " ")
        cuts = [states, cfg["assumptions"][0]["id"], "chưa chạy TLC"]
        for cut in cuts:
            with self.subTest(cut=cut):
                self.assertIn(cut, text)
                self.assertTrue(pilot.doc_errors(cfg, text.replace(cut, "…")))

    def test_framework_modules_do_not_link_the_pilot_report(self) -> None:
        hits = [
            str(p.relative_to(ROOT))
            for p in sorted((ROOT / "framework").rglob("*.md"))
            if "FORMAL-MERGE-PILOT" in p.read_text(encoding="utf-8", errors="replace")
        ]
        self.assertEqual(hits, [])


class CheckScriptTest(unittest.TestCase):
    def test_check_script_is_green_on_the_recorded_pilot(self) -> None:
        done = subprocess.run(
            [sys.executable, str(PILOT_DIR / "check.py")], capture_output=True, text=True, timeout=600, check=False
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("chưa chạy TLC", done.stdout)

    def test_update_rewrites_results_and_traces_then_check_detects_drift(self) -> None:
        cfg = load()
        cfg["bounds"]["base_pushes"] = 0  # phạm vi nhỏ hơn: số khác số đã ghi
        with tempfile.TemporaryDirectory(prefix="xt-merge-model-") as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            args = ["--config", str(path), "--no-doc"]
            rc, out = quiet_main(args)
            self.assertEqual(rc, 1)
            self.assertIn("results.dung: số ghi", out)
            # Phạm vi nhỏ hơn: `khong_kiem_lai` vỡ INV_HEAD trước INV_STRICT → --update từ chối ghi kết quả trái đáp án.
            rc, out = quiet_main([*args, "--update"])
            self.assertEqual(rc, 1)
            self.assertIn("khong_kiem_lai: mong đợi INV_STRICT", out)
            self.assertFalse((Path(tmp) / "traces").exists())
            self.assertEqual(cfg["variants"][5]["name"], "khong_kiem_lai")
            cfg["variants"][5]["expect"] = "INV_HEAD"
            path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(quiet_main([*args, "--update"])[0], 0)
            self.assertTrue((Path(tmp) / "traces" / "bo_kiem_head.json").is_file())
            self.assertEqual(quiet_main(args)[0], 0)
            fresh = json.loads(path.read_text(encoding="utf-8"))
            self.assertLess(fresh["results"]["dung"]["states"], load()["results"]["dung"]["states"])
            trace = Path(tmp) / fresh["variants"][1]["trace"]
            trace.write_text(trace.read_text(encoding="utf-8").replace('"init"', '"khoi"'), encoding="utf-8")
            rc, out = quiet_main(args)
            self.assertEqual(rc, 1)
            self.assertIn("bo_kiem_head.json: trace đã lưu lệch", out)

    def test_unreadable_input_and_table_mode(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-merge-model-") as tmp:
            self.assertEqual(quiet_main(["--config", str(Path(tmp) / "vang.json")])[0], 2)
        rc, out = quiet_main(["--table"])
        self.assertEqual(rc, 0)
        self.assertIn("\n".join(pilot.results_table(load())), out)


if __name__ == "__main__":
    unittest.main()
