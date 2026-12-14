"""T-5420 (SPEC-deterministic-engineering §5): khối `diagnostics` máy đọc cho `--json` của static-check, merge-check,
loop status/next — schema ổn định, mã lỗi đóng, giá trị đã che, giới hạn kích thước, backend mất kết nối.

Ghim thêm: chữ in thường và mã thoát của các lệnh cũ không đổi; bộ cài thiếu `xt_diagnostics.py` giữ JSON như trước;
đường lỗi `merge-check --json` giữ đúng dạng guard tự dựng (quyết định, lời báo guard không đổi)."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import install
import xt
import xt_diagnostics as dg
import xt_pack
from test_merge import commit_base_xt, pr
from xt_merge_intent import RepoTarget

NFD = "Tiếng"
TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
CLEAN = xt.redact_feedback


def run_main(*args: str, stdin: str | None = None) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        if stdin is None:
            rc = xt.main(list(args))
        else:
            with unittest.mock.patch.object(sys, "stdin", io.StringIO(stdin)):
                rc = xt.main(list(args))
    return rc, out.getvalue(), err.getvalue()


def no_diagnostics() -> Any:
    """Bộ cài tối giản: không có `xt_diagnostics.py` cạnh `xt.py`."""
    return unittest.mock.patch.object(xt, "_diagnostics", return_value=None)


class ContractTest(unittest.TestCase):
    def test_schema_and_closed_code_list_pinned(self):
        """Đổi tên, bỏ hay thêm mã, đổi loại hay khả năng thử lại là đổi hợp đồng: sửa ở đây có chủ đích, kèm CHANGELOG."""
        self.assertEqual(dg.SCHEMA, "xt.diagnostics/1")
        pinned = {
            "XT-BACKEND-UNAVAILABLE": ("backend", True),
            "XT-BACKEND-MISSING": ("backend", False),
            "XT-BACKEND-REJECTED": ("backend", False),
            "XT-INPUT-INVALID": ("input", False),
            "XT-CHECK-FINDING": ("check", False),
            "XT-CHECK-USAGE": ("usage", False),
            "XT-CHECK-INTERNAL": ("internal", False),
            "XT-CHECK-UNAVAILABLE": ("install", False),
            "XT-POLICY-WAIT": ("policy", True),
            "XT-POLICY-DENIED": ("policy", False),
            "XT-LOOP-VERIFY": ("loop", True),
            "XT-LOOP-BUDGET": ("loop", False),
            "XT-LOOP-BLOCKED": ("loop", False),
            "XT-PLAN-INVALID": ("plan", False),
        }
        self.assertEqual({k: (c.kind, c.retryable) for k, c in dg.CODES.items()}, pinned)
        self.assertTrue(all(c.next for c in dg.CODES.values()))
        with self.assertRaises(TypeError):
            dg.CODES["XT-NEW"] = dg.CODES["XT-INPUT-INVALID"]  # danh sách đóng: không thêm lúc chạy

    def test_unknown_code_is_programming_error(self):
        with self.assertRaisesRegex(ValueError, "mã chẩn đoán lạ"):
            dg.diag("XT-MADE-UP", "p", "a", "b")

    def test_every_error_has_fixed_fields(self):
        env = dg.envelope([dg.diag("XT-INPUT-INVALID", "p", {"b": 1, "a": None}, None)], CLEAN)
        self.assertEqual(set(env), {"schema", "ok", "errors", "truncated", "omitted"})
        item = env["errors"][0]
        self.assertEqual(
            item,
            {
                "code": "XT-INPUT-INVALID",
                "kind": "input",
                "rule": "",
                "path": "p",
                "expected": '{"a": null, "b": 1}',
                "actual": "",
                "next": dg.CODES["XT-INPUT-INVALID"].next,
                "retryable": False,
            },
        )
        self.assertEqual((env["ok"], env["truncated"], env["omitted"]), (False, False, 0))
        self.assertEqual(dg.envelope([], CLEAN), {**dg.head([], [], 0)})
        self.assertTrue(dg.envelope([], CLEAN)["ok"])


class ScrubTest(unittest.TestCase):
    def test_secrets_tokens_and_home_paths_filtered(self):
        raw = f"gh api lỗi: {TOKEN} password=hunter2 https://u:pw@host/x /home/alice/proj/a.md"
        got = dg.scrub(raw, CLEAN)
        for leak in (TOKEN, "hunter2", "u:pw@", "alice"):
            self.assertNotIn(leak, got)
        self.assertIn("/home/<user>/proj/a.md", got)

    def test_control_chars_and_lone_surrogates_replaced(self):
        self.assertEqual(dg.scrub("a\x1b[31m\nb\ud800c", CLEAN), "a?[31m?b?c")

    def test_redact_before_cut_and_length_cap(self):
        # cắt trước thì nửa đầu token (vắt qua chỗ cắt) lộ và không còn dạng che được
        long = "x" * (dg.MAX_FIELD - 12) + " " + TOKEN + " " + "y" * 50
        got = dg.scrub(long, CLEAN)
        self.assertEqual(len(got), dg.MAX_FIELD)
        self.assertTrue(got.endswith("…"))
        self.assertIn("ghp_***", got)
        self.assertNotIn(TOKEN[4:10], got)
        self.assertEqual(dg.scrub("ngắn", CLEAN), "ngắn")


class LimitTest(unittest.TestCase):
    def test_error_count_cap_marks_truncated(self):
        items = [dg.diag("XT-CHECK-FINDING", f"a{i}", "e", "a") for i in range(dg.MAX_ERRORS + 7)]
        env = dg.envelope(items, CLEAN)
        self.assertEqual((len(env["errors"]), env["truncated"], env["omitted"]), (dg.MAX_ERRORS, True, 7))

    def test_byte_cap_is_inclusive(self):
        """AUD-HAR-1050: khối đúng bằng `MAX_BYTES` được giữ; một byte hơn thì bỏ (đột biến `>`→`>=` đỏ)."""
        item = dg.diag("XT-CHECK-FINDING", "a", "e", "a")
        size = len(json.dumps(dg.head([item], [], 0), ensure_ascii=False).encode("utf-8")) + 16
        cost = len(json.dumps(dg._clean_item(item, lambda s: s), ensure_ascii=False).encode("utf-8")) + 2
        for cap, kept in ((size + cost, 1), (size + cost - 1, 0)):
            with self.subTest(cap=cap), unittest.mock.patch.object(dg, "MAX_BYTES", cap):
                self.assertEqual(len(dg.envelope([item], lambda s: s)["errors"]), kept)

    def test_byte_cap_holds_with_largest_fields(self):
        wide = "€" * (dg.MAX_FIELD * 2)  # 3 byte UTF-8 mỗi ký tự, cắt về MAX_FIELD
        items = [dg.diag("XT-CHECK-FINDING", wide, wide, wide, wide, wide) for _ in range(dg.MAX_ERRORS)]
        env = dg.envelope(items, CLEAN)
        self.assertLessEqual(len(json.dumps(env, ensure_ascii=False).encode("utf-8")), dg.MAX_BYTES)
        self.assertTrue(env["truncated"])
        self.assertEqual(env["omitted"], dg.MAX_ERRORS - len(env["errors"]))
        self.assertGreater(len(env["errors"]), 0)


class BackendCodeTest(unittest.TestCase):
    def err(self, msg: str, cause: BaseException | None = None) -> xt.PrInputError:
        exc = xt.PrInputError(msg)
        exc.__cause__ = cause
        return exc

    def test_classification(self):
        timeout = subprocess.TimeoutExpired(["gh"], 30)
        cases = (
            (self.err("không chạy được gh (x)", timeout), True, "XT-BACKEND-UNAVAILABLE"),
            (self.err("x", ConnectionResetError()), True, "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh api repos/o/r lỗi: error connecting to api.github.com"), True, "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh api x lỗi: HTTP 503: Service Unavailable"), True, "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh api x lỗi: HTTP 429 rate limit"), True, "XT-BACKEND-UNAVAILABLE"),
            (self.err("không chạy được gh (No such file)", FileNotFoundError()), True, "XT-BACKEND-MISSING"),
            (self.err("gh api x lỗi: HTTP 404: Not Found"), True, "XT-BACKEND-REJECTED"),
            (self.err("nhánh hiện tại chưa có PR mở"), True, "XT-BACKEND-REJECTED"),
            (self.err("JSON của PR không đọc được: timed out", FileNotFoundError()), False, "XT-INPUT-INVALID"),
        )
        for exc, via, want in cases:
            with self.subTest(msg=str(exc)):
                self.assertEqual(dg.backend_code(exc, via), want)

    def test_network_signature_only_in_gh_stderr_with_word_boundaries(self):
        """AUD-HAR-1045: lời của chính xt.py (tên nhánh có `timeout`) hay mảnh chữ không phải chữ ký mạng."""
        cases = (
            (self.err("không có PR mở cho nhánh fix-timeout"), "XT-BACKEND-REJECTED"),
            (self.err("nhiều PR mở cho nhánh rate-limit-fix — chọn số bằng --pr"), "XT-BACKEND-REJECTED"),
            (self.err("gh api repos/o/fix-timeout/pulls lỗi: HTTP 404: Not Found"), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: HTTP 5000: lạ"), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: HTTP 4291"), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: runtime out of memory"), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: no such hostname"), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: "), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: i/o timeout"), "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh run view 9 lỗi: dial tcp: Temporary failure in name resolution"), "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh api x lỗi: HTTP 502 (https://api.github.com/x)"), "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh api x lỗi: HTTP 429"), "XT-BACKEND-UNAVAILABLE"),
            (self.err("gh api x lỗi: lỗi: timed out"), "XT-BACKEND-UNAVAILABLE"),  # chỉ tách ở "lỗi:" đầu tiên
            # AUD-HAR-1050: gạch nối là một phần tên (nhánh/SHA), không là ranh giới chữ ký mạng
            (self.err("gh api x lỗi: No commit found for SHA: fix-timeout-xyz (HTTP 422)"), "XT-BACKEND-REJECTED"),
            (self.err("gh pr list lỗi: HTTP 404: Not Found head=o:fix-timeout"), "XT-BACKEND-REJECTED"),
            (self.err("gh api x lỗi: rate-limit-fix not found"), "XT-BACKEND-REJECTED"),
            # tách lười ở "lỗi:" đầu tiên: chữ ký trước "lỗi:" thứ hai vẫn thuộc stderr (đột biến `.+` cắt mất nó)
            (self.err("gh api x lỗi: timed out; lỗi: thử lại"), "XT-BACKEND-UNAVAILABLE"),
        )
        for exc, want in cases:
            with self.subTest(msg=str(exc)):
                self.assertEqual(dg.backend_code(exc, True), want)


class Tmp(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.base)}))
        for key in xt.STAGE_AGENT_ENV:
            os.environ.pop(key, None)

    def put(self, name: str, text: str) -> Path:
        path = self.base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class StaticCheckTest(Tmp):
    def test_text_output_and_exit_unchanged(self):
        """Chữ in thường ghim nguyên dạng trước T-5420 (không có chữ `diagnostics`)."""
        rc, out, err = run_main("static-check", "nfc", str(self.base))
        self.assertEqual((rc, out, err), (0, "✓ static-check nfc: không phát hiện.\n", ""))
        self.put("a.md", NFD + "\n")
        rc, out, _ = run_main("static-check", "nfc", str(self.base))
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"^✗ .*a\.md:1: \[NFC001\] .*\n$")
        rc, out, err = run_main("static-check", "khong-co")
        self.assertEqual((rc, out), (2, ""))
        self.assertTrue(err.startswith("✗ static-check khong-co:"))

    def test_json_adds_diagnostics_keeps_old_fields(self):
        self.put("a.md", NFD + "\n")
        rc, out, _ = run_main("static-check", "nfc", str(self.base), "--json")
        doc = json.loads(out)
        self.assertEqual(rc, 1)
        self.assertEqual(list(doc), ["schema", "kind", "checked", "findings", "diagnostics"])
        self.assertEqual((doc["schema"], doc["kind"], doc["findings"][0]["code"]), (1, "nfc", "NFC001"))
        item = doc["diagnostics"]["errors"][0]
        self.assertEqual((item["code"], item["rule"], item["retryable"]), ("XT-CHECK-FINDING", "NFC001", False))
        self.assertTrue(item["path"].endswith("a.md:1"))
        self.assertEqual(item["expected"], "không vi phạm NFC001")
        rc, out, _ = run_main("static-check", "nfc", str(self.base), "--json", "--opt", "ignore=NFC001")
        self.assertEqual((rc, json.loads(out)["diagnostics"]["ok"]), (0, True))

    def test_json_without_module_is_pre_t5420(self):
        self.put("a.md", NFD + "\n")
        with no_diagnostics():
            rc, out, _ = run_main("static-check", "nfc", str(self.base), "--json")
            self.assertEqual((rc, list(json.loads(out))), (1, ["schema", "kind", "checked", "findings"]))
            rc, out, _ = run_main("static-check", "khong-co", "--json")
            self.assertEqual((rc, out), (2, ""))

    def test_json_error_paths_have_codes_exit_unchanged(self):
        rc, out, err = run_main("static-check", "khong-co", "--json")
        self.assertEqual(rc, 2)
        self.assertIn("static-check khong-co", err)  # stderr cũ giữ nguyên
        item = json.loads(out)["diagnostics"]["errors"][0]
        self.assertEqual(
            (item["code"], item["kind"], item["path"]), ("XT-CHECK-USAGE", "usage", "static-check:khong-co")
        )
        with unittest.mock.patch("xt_checks.run_report", side_effect=KeyError(TOKEN)):
            rc, out, _ = run_main("static-check", "nfc", str(self.base), "--json")
        item = json.loads(out)["diagnostics"]["errors"][0]
        self.assertEqual((rc, item["code"], item["actual"]), (2, "XT-CHECK-INTERNAL", "KeyError"))
        with unittest.mock.patch.dict(sys.modules, {"xt_checks": None}):
            rc, out, err = run_main("static-check", "nfc", "--json")
        self.assertEqual((rc, json.loads(out)["diagnostics"]["errors"][0]["code"]), (2, "XT-CHECK-UNAVAILABLE"))
        self.assertIn("không có gói xt_checks", err)
        with unittest.mock.patch.dict(sys.modules, {"xt_checks": None}):
            self.assertEqual(run_main("static-check", "nfc")[:2], (2, ""))  # chữ thường: stdout vẫn rỗng


class MergeCheckTest(Tmp):
    def setUp(self):
        super().setUp()
        self.enterContext(unittest.mock.patch("xt_merge_actor.refresh_base", return_value=""))
        commit_base_xt(self.base, "merge_autonomy: L3\nmerge_hard_exceptions: auto\n")
        self.hot = pr(files=[{"path": "src/payment/charge.py", "additions": 1, "deletions": 0}])

    def check(self, *flags: str, body: dict | None = None) -> tuple[int, str, str]:
        return run_main("merge-check", *flags, "--pr-json", "-", stdin=json.dumps(body or self.hot))

    def test_text_output_unchanged(self):
        rc, out, err = self.check()
        self.assertEqual((rc, err), (1, ""))
        self.assertTrue(out.startswith("REVIEW · PR #7 · làn "))
        self.assertNotIn("diagnostics", out)

    def test_policy_verdicts(self):
        rc, out, _ = self.check("--json")
        doc = json.loads(out)
        self.assertEqual((rc, doc["verdict"]), (1, "review"))
        item = doc["diagnostics"]["errors"][0]
        self.assertEqual((item["code"], item["path"], item["retryable"]), ("XT-POLICY-DENIED", "pr:7", False))
        self.assertEqual(item["expected"], "verdict merge")
        self.assertTrue(item["actual"].startswith("verdict review"))
        self.assertEqual(item["next"], dg.scrub(doc["next"], CLEAN))
        ok = {**self.hot, "xtReviews": [{"head": "abc1234def", "clean": True, "at": "2026-10-19T10:00:00Z"}]}
        rc, out, _ = self.check("--json", body=ok)
        self.assertEqual((rc, json.loads(out)["diagnostics"]), (0, dg.envelope([], CLEAN)))

    def test_wait_is_retryable_never_merge(self):
        env = dg.merge({"verdict": "wait", "pr": "7", "reasons": ["CI đang chạy"], "next": ""}, CLEAN)
        item = env["errors"][0]
        self.assertEqual(
            (item["code"], item["retryable"], item["next"]), ("XT-POLICY-WAIT", True, "chờ rồi chạy lại merge-check")
        )
        self.assertEqual(dg.merge({"verdict": "lạ"}, CLEAN)["errors"][0]["code"], "XT-POLICY-DENIED")

    def test_bad_pr_json_input_code(self):
        rc, out, err = run_main("merge-check", "--json", "--pr-json", "-", stdin="[")
        doc = json.loads(out)
        self.assertEqual((rc, doc["verdict"], doc["reasons"]), (2, "lỗi", ["merge-check không chạy được"]))
        self.assertEqual(doc["diagnostics"]["errors"][0]["code"], "XT-INPUT-INVALID")
        self.assertIn("JSON của PR không đọc được", err)
        rc, out, _ = run_main("merge-check", "--pr-json", "-", stdin="[")
        self.assertEqual((rc, out), (2, ""))


class BackendLossTest(Tmp):
    """gh/mạng mất: không traceback, thoát 2 như cũ, mã riêng thử lại được, verdict không phải merge."""

    def setUp(self):
        super().setUp()
        self.enterContext(unittest.mock.patch.object(xt, "_pr_checkout", return_value=RepoTarget("github.com", "o/r")))

    def gh(self, effect: Any) -> Any:
        real = subprocess.run

        def fake(cmd: Any, *a: Any, **kw: Any) -> Any:
            if list(cmd)[:1] == ["gh"]:
                if isinstance(effect, BaseException):
                    raise effect
                return subprocess.CompletedProcess(cmd, 1, "", effect)
            return real(cmd, *a, **kw)

        return unittest.mock.patch.object(xt.subprocess, "run", side_effect=fake)

    def test_disconnect_variants(self):
        cases = (
            (subprocess.TimeoutExpired(["gh"], 30), "XT-BACKEND-UNAVAILABLE", True),
            ("error connecting to api.github.com\ncheck your internet connection", "XT-BACKEND-UNAVAILABLE", True),
            (f"HTTP 502 Bad Gateway {TOKEN}", "XT-BACKEND-UNAVAILABLE", True),
            (FileNotFoundError("gh"), "XT-BACKEND-MISSING", False),
            ("HTTP 404: Not Found", "XT-BACKEND-REJECTED", False),
        )
        for effect, code, retry in cases:
            with self.subTest(code=code, effect=str(effect)), self.gh(effect):
                rc, out, err = run_main("merge-check", "--pr", "7", "--json")
                doc = json.loads(out)
                self.assertEqual(rc, 2)
                self.assertNotIn("Traceback", err)
                self.assertNotEqual(doc["verdict"], "merge")
                item = doc["diagnostics"]["errors"][0]
                self.assertEqual((item["code"], item["retryable"], item["path"]), (code, retry, "pr:7"))
                self.assertNotIn(TOKEN, out)
        with self.gh("error connecting to api.github.com"):
            rc, out, err = run_main("merge-check", "--pr", "7")
        self.assertEqual((rc, out), (2, ""))
        self.assertTrue(err.startswith("✗ gh api "))
        with self.gh("error connecting"):
            rc, out, _ = run_main("merge-check", "--json")
        self.assertEqual(json.loads(out)["diagnostics"]["errors"][0]["path"], "pr:nhánh hiện tại")

    def test_guard_contract_on_failure_unchanged(self):
        """Guard đọc stdout bất kể mã thoát: đường lỗi phải ra đúng dạng guard tự dựng khi không đọc được JSON."""
        with self.gh(FileNotFoundError("gh")):
            doc = json.loads(run_main("merge-check", "--pr", "7", "--json")[1])
        self.assertEqual({k: doc[k] for k in ("verdict", "reasons")}, dg.GUARD_FAIL)
        with self.gh(FileNotFoundError("gh")), no_diagnostics():
            self.assertEqual(run_main("merge-check", "--pr", "7", "--json")[:2], (2, ""))

    def test_merge_watch_in_process_reader_ignores_error_json(self):
        with self.gh("error connecting"):
            rc, data, err = xt._merge_check_json("7")
        self.assertEqual((rc, list(data)), (2, ["live_selector"]))  # thoát 2: không đọc JSON lỗi như kết quả
        self.assertIn("gh api", err)


class LoopTest(Tmp):
    def write_plan(self, text: str) -> None:
        self.put("docs/autopilot/PLAN.md", text)

    def test_status_text_unchanged_and_json_extended(self):
        self.write_plan("- [ ] `T-001` làm — Gate: `true`\n")
        self.assertEqual(run_main("loop", "init")[0], 0)
        rc, out, _ = run_main("loop", "status")
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("verdict: continue — làm task T-001"))
        self.assertNotIn("diagnostics", out)
        rc, out, _ = run_main("loop", "status", "--json")
        doc = json.loads(out)
        self.assertEqual((rc, doc["verdict"], doc["diagnostics"]["ok"]), (0, "continue", True))
        with no_diagnostics():
            self.assertNotIn("diagnostics", json.loads(run_main("loop", "status", "--json")[1]))

    def test_status_plan_problems_and_verdicts(self):
        self.write_plan(
            "- [ ] `T-001` a (sau: T-002) — Gate: `true`\n"
            "- [ ] `T-002` b (sau: T-001) — Gate: `true`\n"
            "- [ ] `T-003` c (sau: T-404) — Gate: `true`\n"
        )
        run_main("loop", "init")
        doc = json.loads(run_main("loop", "status", "--json")[1])
        codes = [(e["code"], e["path"]) for e in doc["diagnostics"]["errors"]]
        plan = "docs/autopilot/PLAN.md"
        self.assertIn(("XT-PLAN-INVALID", f"{plan}#T-001"), codes)
        self.assertIn(("XT-PLAN-INVALID", f"{plan}#T-003"), codes)
        out = {"cycles": [], "unknown_after": {}, "bad_links": {"T-9": ["files: ?"]}}
        for verdict, code, retry in (
            ("verify", "XT-LOOP-VERIFY", True),
            ("budget", "XT-LOOP-BUDGET", False),
            ("blocked", "XT-LOOP-BLOCKED", False),
            ("tampered", "XT-LOOP-BLOCKED", False),
        ):
            with self.subTest(verdict=verdict):
                env = dg.loop_status({"verdict": verdict, "reason": "r", "task": "T-1"}, out, plan, CLEAN)
                first = env["errors"][0]
                self.assertEqual((first["code"], first["retryable"], first["path"]), (code, retry, f"{plan}#T-1"))
                self.assertEqual(env["errors"][1]["actual"], '["files: ?"]')
        self.assertEqual(dg.loop_status({"verdict": "blocked"}, out, plan, CLEAN)["errors"][0]["path"], plan)
        for verdict in ("continue", "done", "inactive"):
            self.assertEqual(
                dg.loop_status({"verdict": verdict}, out, plan, CLEAN)["errors"][0]["code"], "XT-PLAN-INVALID"
            )

    def test_next_json_and_errors(self):
        rc, out, err = run_main("loop", "next", "--json")
        self.assertEqual(rc, 2)
        self.assertIn("Không đọc được PLAN", err)
        self.assertEqual(json.loads(out)["diagnostics"]["errors"][0]["code"], "XT-PLAN-INVALID")
        self.assertEqual(run_main("loop", "next")[:2], (2, ""))
        self.write_plan("- [ ] `T-001` a — Gate: `true`\n- [ ] `T-003` c (sau: T-404) — Gate: `true`\n")
        run_main("loop", "init")
        rc, out, _ = run_main("loop", "next", "--json")
        doc = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertEqual([e["path"] for e in doc["diagnostics"]["errors"]], ["docs/autopilot/PLAN.md#T-003"])
        self.assertEqual(doc["diagnostics"]["errors"][0]["actual"], '["T-404"]')
        with no_diagnostics():
            self.assertNotIn("diagnostics", json.loads(run_main("loop", "next", "--json")[1]))
            self.assertEqual(run_main("loop", "next", "--json")[0], 0)

    def test_next_locked_stage_json(self):
        self.write_plan("- [ ] `T-001` a — Gate: `true`\n")
        run_main("loop", "init")
        with unittest.mock.patch.object(xt, "stage_plan_problem", return_value=f"giai đoạn khoá {TOKEN}"):
            rc, out, err = run_main("loop", "next", "--json")
        item = json.loads(out)["diagnostics"]["errors"][0]
        self.assertEqual((rc, item["code"], item["retryable"]), (2, "XT-LOOP-BLOCKED", False))
        self.assertNotIn(TOKEN, out)
        self.assertIn("giai đoạn khoá", err)


class PackagingTest(unittest.TestCase):
    def test_module_shipped_by_pack_and_installer(self):
        self.assertIn("xt_diagnostics.py", xt_pack.ARTIFACT_SCRIPTS)
        self.assertIn('"xt_diagnostics.py"', Path(install.__file__).read_text(encoding="utf-8"))
        self.assertIn("scripts/xt_diagnostics.py", (ROOT / "xt.yaml").read_text(encoding="utf-8"))

    def test_addon_loader_returns_module(self):
        self.assertIs(xt._diagnostics(), sys.modules["xt_diagnostics"])


if __name__ == "__main__":
    unittest.main()
