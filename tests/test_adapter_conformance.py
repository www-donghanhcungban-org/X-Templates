"""Đối chiếu adapter hook (ADR-0082) với giao thức hook của hợp đồng công khai (ADR-0097 mục 4) — T-5424.

Ma trận `tests/fixtures/adapters/conformance-matrix.json`: mỗi thao tác × host một ô `parity|unsupported|not-run|live`.
Tham chiếu là hook Claude Code (`guard.py bash|edit|mcp` với payload Claude, chính sách mặc định hoặc `strict`); ô
`parity` chạy sự kiện host qua `xt_adapter.run` và đòi cùng quyết định, cùng mã lý do. Ô `live` đòi tệp chụp từ host thật.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
import unittest.mock as mock
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_adapter as ad

sys.path.insert(0, str(ROOT / "tests"))
from nonet import guard_loader, isolate_network

MATRIX = ROOT / "tests" / "fixtures" / "adapters" / "conformance-matrix.json"
DOC = ROOT / "docs" / "ops" / "ADAPTER-CONFORMANCE.md"
CODEX_HOOKS = ROOT / "framework" / "templates" / "harness" / "codex-hooks.json"
HOSTS = ("codex", "opencode2")
STATUSES = ("parity", "unsupported", "not-run", "live")
RUNS = ("parity", "live")
SCOPES = ("shared", "protocol", *HOSTS)


def expand(value: Any) -> Any:
    """Thay `{root}` bằng gốc repo trong mọi chuỗi của fixture."""
    if isinstance(value, str):
        return value.replace("{root}", str(ROOT))
    if isinstance(value, list):
        return [expand(v) for v in value]
    if isinstance(value, dict):
        return {k: expand(v) for k, v in value.items()}
    return value


def load_matrix() -> dict:
    return expand(json.loads(MATRIX.read_text(encoding="utf-8")))


def cell_problems(op_id: str, host: str, cell: dict) -> list[str]:
    """Lỗi hình dạng của một ô: trạng thái lạ, ô chạy thiếu sự kiện, ô không chạy thiếu lý do, `live` thiếu tệp chụp."""
    where = f"{op_id}/{host}"
    status = cell.get("status")
    if status not in STATUSES:
        return [f"{where}: trạng thái lạ {status!r}"]
    if status in RUNS:
        problems = [] if isinstance(cell.get("event"), dict) else [f"{where}: ô {status} thiếu `event`"]
        return problems + (live_problems(where, cell) if status == "live" else [])
    problems = [] if cell.get("why") else [f"{where}: ô {status} thiếu `why`"]
    return problems + ([f"{where}: ô {status} không được có `event`"] if "event" in cell else [])


def live_problems(where: str, cell: dict) -> list[str]:
    path = ROOT / str(cell.get("evidence") or "")
    if not cell.get("evidence") or not path.is_file():
        return [f"{where}: ô live thiếu tệp `evidence`"]
    captured = json.loads(path.read_text(encoding="utf-8")).get("captured_from_host")
    return [] if captured is True else [f"{where}: tệp evidence không có `captured_from_host: true`"]


def scope_problems(op: dict) -> list[str]:
    """Thao tác chung: không ô nào unsupported. Thao tác riêng của host H: ô H chạy được, host khác unsupported."""
    scope, cells = op.get("scope"), op.get("cells", {})
    status = {h: cells.get(h, {}).get("status") for h in HOSTS}
    if scope not in SCOPES:
        return [f"{op.get('id')}: phạm vi lạ {scope!r}"]
    if scope == "shared" and "unsupported" in status.values():
        return [f"{op['id']}: thao tác chung mà có host unsupported"]
    if scope in HOSTS and (status[scope] not in RUNS or any(status[h] != "unsupported" for h in HOSTS if h != scope)):
        return [f"{op['id']}: thao tác riêng của {scope} phải chạy ở {scope}, unsupported ở host khác"]
    return []


def matrix_problems(doc: dict) -> list[str]:
    """Mọi lỗi của ma trận; rỗng = hợp lệ. Đòi ≥ 1 thao tác chung parity ở cả hai host và ≥ 1 thao tác riêng mỗi host."""
    problems: list[str] = []
    ops = doc.get("operations", [])
    for op in ops:
        cells = op.get("cells", {})
        problems += [f"{op.get('id')}/{h}: thiếu ô" for h in HOSTS if h not in cells]
        problems += [p for h in HOSTS if h in cells for p in cell_problems(str(op.get("id")), h, cells[h])]
        problems += scope_problems(op)
    shared = [op for op in ops if op.get("scope") == "shared"]
    if not any(all(op["cells"].get(h, {}).get("status") in RUNS for h in HOSTS) for op in shared):
        problems.append("không có thao tác chung nào chạy được ở cả hai host")
    problems += [f"không có thao tác riêng của {h}" for h in HOSTS if not any(op.get("scope") == h for op in ops)]
    return problems


def host_verdict(host: str, out: str) -> tuple[str, str]:
    """(allow|deny, lý do) từ stdout của adapter theo giao thức host."""
    doc = json.loads(out) if out else {}
    if host == "codex":
        body = doc.get("hookSpecificOutput", {})
        return ("deny" if body.get("permissionDecision") == "deny" else "allow"), str(
            body.get("permissionDecisionReason", "")
        )
    return ("deny" if doc.get("decision") == "deny" else "allow"), str(doc.get("reason", ""))


def reference_verdict(guard: Any, op: dict) -> tuple[str, str]:
    """(deny|ask|allow, mã) của hook Claude Code cho các payload tham chiếu: deny đầu tiên thắng, rồi ask. `strict` như
    `guard.main` khi `XT_GUARD_POLICY=strict`: không qua chính sách mặc định."""
    strict = op.get("env", {}).get("XT_GUARD_POLICY") == "strict"
    seen: list[tuple[str, str]] = []
    for ref in op["reference"]:
        out = guard._rule_decision(ref["mode"], ref["payload"], str(ROOT))
        out = out if strict else guard.apply_policy(out)
        seen.append((str(out.get("decision") or ""), str(out.get("code") or "")))
    for want in ("deny", "ask"):
        hit = next((code for decision, code in seen if decision == want), None)
        if hit is not None:
            return want, hit
    return "allow", ""


def codex_matcher() -> re.Pattern[str]:
    doc = json.loads(CODEX_HOOKS.read_text(encoding="utf-8"))
    return re.compile(doc["hooks"]["PreToolUse"][0]["matcher"])


def doc_rows() -> dict[str, list[str]]:
    """Bảng ma trận trong tài liệu: dòng `| \\`id\\` | phạm vi | tham chiếu | codex | opencode2 |`."""
    rows: dict[str, list[str]] = {}
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*`([a-z0-9_.]+)`\s*\|(.*)\|\s*$", line)
        if m:
            rows[m.group(1)] = [c.strip() for c in m.group(2).split("|")]
    return rows


class MatrixShapeTest(unittest.TestCase):
    def test_fixture_matrix_is_valid(self):
        doc = load_matrix()
        self.assertEqual(doc["schema"], 1)
        self.assertEqual(sorted(doc["statuses"]), sorted(STATUSES))
        self.assertEqual(sorted(doc["hosts"]), sorted(HOSTS))
        self.assertEqual(matrix_problems(doc), [])

    def test_no_live_cell_without_captured_payload(self):
        """Chưa có payload chụp từ host thật (research 2026-11-19 §7, opencode2-execute-before.json) → không ô nào live."""
        doc = load_matrix()
        self.assertFalse(any(doc["hosts"][h]["captured"] for h in HOSTS))
        statuses = [c["status"] for op in doc["operations"] for c in op["cells"].values()]
        self.assertNotIn("live", statuses)

    def test_validator_rejects_bad_cells(self):
        """Ca bị từ chối: trạng thái lạ, ô chạy thiếu sự kiện, ô không chạy thiếu lý do hoặc kèm sự kiện, live không có
        tệp chụp hoặc tệp không đánh dấu chụp thật."""
        event = {"tool": "shell", "args": {"command": "ls"}}
        bad = {
            "parity-no-event": {"status": "parity"},
            "weird": {"status": "maybe"},
            "not-run-no-why": {"status": "not-run"},
            "unsupported-with-event": {"status": "unsupported", "why": "x", "event": event},
            "live-no-evidence": {"status": "live", "event": event},
            "live-missing-file": {
                "status": "live",
                "event": event,
                "evidence": "tests/fixtures/adapters/khong-co.json",
            },
            "live-not-captured": {"status": "live", "event": event, "evidence": str(MATRIX.relative_to(ROOT))},
        }
        for name, cell in bad.items():
            with self.subTest(cell=name):
                self.assertTrue(cell_problems("op", "codex", cell))
        captured = MATRIX.parent / "xt-test-captured.json"
        self.addCleanup(captured.unlink, missing_ok=True)
        captured.write_text('{"captured_from_host": true}', encoding="utf-8")
        live = {"status": "live", "event": event, "evidence": str(captured.relative_to(ROOT))}
        self.assertEqual(cell_problems("op", "codex", live), [])

    def test_validator_rejects_bad_scopes(self):
        run = {"status": "parity", "event": {}}
        off = {"status": "unsupported", "why": "x"}
        cases = {
            "phạm vi lạ": {"id": "a", "scope": "khac", "cells": {"codex": run, "opencode2": run}},
            "chung có unsupported": {"id": "a", "scope": "shared", "cells": {"codex": run, "opencode2": off}},
            "riêng không chạy ở host": {"id": "a", "scope": "codex", "cells": {"codex": off, "opencode2": off}},
            "riêng mà host khác chạy": {"id": "a", "scope": "codex", "cells": {"codex": run, "opencode2": run}},
        }
        for name, op in cases.items():
            with self.subTest(case=name):
                self.assertTrue(scope_problems(op))
        self.assertEqual(
            scope_problems({"id": "a", "scope": "protocol", "cells": {"codex": off, "opencode2": off}}), []
        )

    def test_validator_needs_shared_and_unique_ops(self):
        problems = matrix_problems({"operations": [{"id": "a", "scope": "protocol", "cells": {"codex": {}}}]})
        self.assertIn("a/opencode2: thiếu ô", problems)
        self.assertIn("không có thao tác chung nào chạy được ở cả hai host", problems)
        self.assertIn("không có thao tác riêng của codex", problems)
        self.assertIn("không có thao tác riêng của opencode2", problems)

    def test_doc_table_matches_matrix(self):
        """docs/ops/ADAPTER-CONFORMANCE.md lặp đúng trạng thái từng ô và quyết định tham chiếu (đổi fixture → sửa bảng)."""
        rows = doc_rows()
        doc = load_matrix()
        self.assertEqual(sorted(rows), sorted(op["id"] for op in doc["operations"]))
        for op in doc["operations"]:
            with self.subTest(op=op["id"]):
                scope, ref, codex, opencode2 = rows[op["id"]][:4]
                self.assertEqual(scope, op["scope"])
                self.assertEqual(ref, op["expect"])
                self.assertEqual([codex, opencode2], [op["cells"][h]["status"] for h in HOSTS])


class ParityTest(unittest.TestCase):
    def setUp(self):
        isolate_network(self)  # merge-check giả: không gọi gh thật
        self.loader = guard_loader(ad.load_guard)
        self.doc = load_matrix()

    def run_op(self, host: str, op: dict, event: dict) -> tuple[str, str]:
        with mock.patch.dict(os.environ, op.get("env", {})):
            out, code = ad.run(host, event, self.loader)
        self.assertEqual(code, 0)
        return host_verdict(host, out)

    def test_reference_matches_expectation(self):
        guard = self.loader(str(ROOT))
        for op in self.doc["operations"]:
            with self.subTest(op=op["id"]):
                self.assertEqual(reference_verdict(guard, op)[0], op["expect"])

    def test_parity_cells_match_claude_reference(self):
        """Ô parity: cùng quyết định với hook Claude và lý do mang đúng mã của guard; sự kiện Codex khớp matcher của mẫu
        `codex-hooks.json` (không khớp thì hook không chạy — parity giả)."""
        guard = self.loader(str(ROOT))
        matcher = codex_matcher()
        for op in self.doc["operations"]:
            want, ref_code = reference_verdict(guard, op)
            for host in HOSTS:
                cell = op["cells"][host]
                if cell["status"] not in RUNS:
                    continue
                with self.subTest(op=op["id"], host=host):
                    if host == "codex":
                        self.assertRegex(cell["event"]["tool_name"], matcher)
                    got, reason = self.run_op(host, op, cell["event"])
                    self.assertEqual(got, want, reason)
                    if want == "deny":
                        self.assertIn(f"[{ref_code}]", reason)

    def test_unsupported_probes_record_adapter_behaviour(self):
        """Ô unsupported có `probe`: adapter làm đúng như ghi nếu host có phát. `protocol.ask` cho qua ở cả hai host —
        khác tham chiếu Claude (hỏi người) khi `strict`; xem câu hỏi mở ở ADAPTER-CONFORMANCE.md."""
        probes = 0
        for op in self.doc["operations"]:
            for host in HOSTS:
                cell = op["cells"][host]
                if "probe" not in cell:
                    continue
                probes += 1
                with self.subTest(op=op["id"], host=host):
                    self.assertEqual(cell["status"], "unsupported")
                    self.assertEqual(self.run_op(host, op, cell["probe"])[0], cell["probe_expect"])
        self.assertEqual(probes, 4)

    def test_concurrent_cli_runs_agree(self):
        """Hai host gọi adapter cùng lúc qua CLI (tiến trình riêng, như host thật): mỗi lời gọi ra quyết định của chính
        nó, không lẫn nhau — cả ca chặn lẫn ca cho qua."""
        ops = {op["id"]: op for op in self.doc["operations"]}
        jobs = [
            (h, ops[i]["cells"][h]["event"], ops[i]["expect"]) for i in ("shell.deny", "shell.allow") for h in HOSTS
        ]

        def call(job: tuple[str, dict, str]) -> tuple[str, str]:
            host, event, _ = job
            r = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "scripts" / "xt_adapter.py"), host],
                input=json.dumps(event),
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(ROOT),
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            return host_verdict(host, r.stdout)

        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            results = list(pool.map(call, jobs))
        self.assertEqual([v for v, _ in results], [want for _, _, want in jobs])


class RelativeEditPathTest(unittest.TestCase):
    """Tìm ra khi đối chiếu (ô `opencode2.edit`): tool ghi/sửa gửi đường tương đối từ thư mục con thì adapter phải ghép với
    `cwd` như nhánh patch — trước đây guard ghép với gốc dự án nên `../.autopilot/state.json` từ `docs/` lọt ra ngoài."""

    def test_relative_path_joined_with_cwd(self):
        cores = ad.to_core("opencode2", "edit", {"path": "../.env", "oldString": "a"}, "/w/docs", "/w")
        self.assertEqual(cores[0]["path"], "/w/docs/../.env")
        self.assertEqual(cores[0]["input"]["file_path"], "/w/docs/../.env")
        self.assertEqual(cores[0]["input"]["oldString"], "a")

    def test_absolute_path_unchanged(self):
        cores = ad.to_core("opencode2", "write", {"path": "/w/.env", "content": "x"}, "/w/docs", "/w")
        self.assertEqual([c["path"] for c in cores], ["/w/.env"])

    def test_file_path_key_does_not_shadow_each_path(self):
        """Khoá `file_path` của host trong `input` từng che đường của core (guard `setdefault`): mỗi core xét đúng đường."""
        args = {"file_path": "a.md", "paths": ["../.env"]}
        cores = ad.to_core("cursor", "delete", args, "/w/docs", "/w")
        self.assertEqual([c["input"]["file_path"] for c in cores], ["/w/docs/a.md", "/w/docs/../.env"])
        self.assertEqual(args, {"file_path": "a.md", "paths": ["../.env"]})


if __name__ == "__main__":
    unittest.main()
