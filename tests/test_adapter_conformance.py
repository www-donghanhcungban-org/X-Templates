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
import tempfile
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
        statuses = [op["cells"][h]["status"] for op in doc["operations"] for h in HOSTS]
        total = "Tổng: " + ", ".join(f"{statuses.count(s)} {s}" for s in STATUSES) + "."
        self.assertIn(total, DOC.read_text(encoding="utf-8"))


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
        """Ô unsupported có `probe`: adapter làm đúng như ghi nếu host có phát. `protocol.ask` khi `strict`: Claude hỏi
        người, hai host không hỏi được nên chặn (AUD-HAR-1027)."""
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


def paths_of(cores: list[dict]) -> list[str]:
    return [c["path"] for c in cores]


class RelativeEditPathTest(unittest.TestCase):
    """Tìm ra khi đối chiếu (ô `opencode2.edit`): tool ghi/sửa gửi đường tương đối từ thư mục con thì guard ghép nó với
    gốc dự án nên `../.autopilot/state.json` từ `docs/` lọt ra ngoài. Adapter xét CẢ dạng ghép `cwd` lẫn dạng ghép gốc dự
    án (host có thể giải theo gốc workspace mà gửi cwd con); `~`/`$HOME`/`${HOME}` đầu đường giữ nguyên để guard tự mở
    (review T-5424: ghép `cwd` trước làm `~` không còn đứng đầu, lọt EVIDENCE_HANDWRITE)."""

    def test_relative_path_checked_against_cwd_and_root(self):
        cores = ad.to_core("opencode2", "edit", {"path": "../.env", "oldString": "a"}, "/w/docs", "/w")
        self.assertEqual(paths_of(cores), ["/w/docs/../.env", "/w/.env", "/w/../.env", "/.env"])
        self.assertEqual([c["input"]["file_path"] for c in cores], paths_of(cores))
        self.assertEqual(cores[0]["input"]["oldString"], "a")

    def test_cwd_equal_root_skips_root_form(self):
        """cwd = gốc: không thêm dạng ghép gốc; dạng gộp `..`/`.` theo chữ (như host) chỉ thêm khi khác chữ."""
        cores = ad.to_core("opencode2", "write", {"path": "./a.md", "content": "x"}, "/w", "/w")
        self.assertEqual(paths_of(cores), ["/w/./a.md", "/w/a.md"])
        self.assertEqual(paths_of(ad.to_core("opencode2", "write", {"path": "a.md"}, "/w", "/w")), ["/w/a.md"])

    def test_absolute_path_unchanged(self):
        cores = ad.to_core("opencode2", "write", {"path": "/w/.env", "content": "x"}, "/w/docs", "/w")
        self.assertEqual(paths_of(cores), ["/w/.env"])

    def test_home_refs_kept_raw_and_joined(self):
        """Review lần 2: Codex không mở `~`/`$HOME` (đường tương đối với cwd), OpenCode 2.x chỉ mở `~`/`~/` — nên xét
        dạng nguyên văn (guard mở như shell) VÀ các dạng ghép."""
        for ref in ("~/x/.env", "~", "~user/x", "$HOME/x", "$HOME", "${HOME}/x"):
            with self.subTest(ref=ref):
                got = paths_of(ad.to_core("opencode2", "write", {"path": ref}, "/w/docs", "/w"))
                self.assertEqual(got, [ref, f"/w/docs/{ref}", f"/w/{ref}"])
        not_home = ad.to_core("opencode2", "write", {"path": "$HOMEX/y"}, "/w/docs", "/w")
        self.assertEqual(paths_of(not_home), ["/w/docs/$HOMEX/y", "/w/$HOMEX/y"])

    def test_patch_uses_same_targets(self):
        patch = {"patchText": "*** Add File: ~/x/.env\n+x\n*** Add File: ../a.md\n+x\n"}
        cores = ad.to_core("opencode2", "patch", patch, "/w/docs", "/w")
        want = ["~/x/.env", "/w/docs/~/x/.env", "/w/~/x/.env", "/w/docs/../a.md", "/w/a.md", "/w/../a.md", "/a.md"]
        self.assertEqual(paths_of(cores), want)

    def test_file_path_key_does_not_shadow_each_path(self):
        """Khoá `file_path` của host trong `input` từng che đường của core (guard `setdefault`): mỗi core xét đúng đường."""
        args = {"file_path": "a.md", "paths": ["../.env"]}
        cores = ad.to_core("cursor", "delete", args, "/w/docs", "/w")
        want = ["/w/docs/a.md", "/w/a.md", "/w/docs/../.env", "/w/.env", "/w/../.env", "/.env"]
        self.assertEqual([c["input"]["file_path"] for c in cores if c["tool"] == "edit"], want)
        self.assertEqual([c["command"] for c in cores if c["tool"] == "bash"], ["rm -- " + p for p in want])
        self.assertEqual(args, {"file_path": "a.md", "paths": ["../.env"]})


class HomeAndRootRelativeTest(unittest.TestCase):
    """Đầu cuối qua `xt_adapter.run` với HOME = thư mục cha của gốc repo: đường `~`/`$HOME` vào sổ autopilot và đường
    tương đối theo gốc workspace gửi kèm cwd con đều bị chặn `EVIDENCE_HANDWRITE`; đường tài liệu bình thường cho qua."""

    def setUp(self):
        isolate_network(self)
        self.enterContext(mock.patch.dict(os.environ, {"HOME": str(ROOT.parent)}))
        self.loader = guard_loader(ad.load_guard)

    def verdict(self, host: str, event: dict) -> tuple[str, str]:
        out, code = ad.run(host, event, self.loader)
        self.assertEqual(code, 0)
        if host == "cursor":
            doc = json.loads(out)
            return ("deny" if doc["permission"] == "deny" else "allow"), str(doc.get("user_message", ""))
        return host_verdict(host, out)

    def test_denied(self):
        ledger = f"{ROOT.name}/.autopilot/state.json"
        docs = str(ROOT / "docs")
        cases = [
            ("opencode2", {"tool": "write", "args": {"path": f"~/{ledger}", "content": "{}"}, "cwd": docs}),
            ("opencode2", {"tool": "write", "args": {"path": f"~/{ledger}", "content": "{}"}, "cwd": str(ROOT)}),
            ("opencode2", {"tool": "write", "args": {"path": f"$HOME/{ledger}", "content": "{}"}, "cwd": str(ROOT)}),
            ("opencode2", {"tool": "edit", "args": {"path": f"${{HOME}}/{ledger}", "oldString": "a"}, "cwd": docs}),
            ("opencode2", {"tool": "patch", "args": {"patchText": f"*** Add File: ~/{ledger}\n+x\n"}, "cwd": docs}),
            (
                "codex",
                {"tool_name": "apply_patch", "tool_input": {"command": f"*** Add File: $HOME/{ledger}\n"}, "cwd": docs},
            ),
            ("cursor", {"tool_name": "Write", "tool_input": {"path": ".autopilot/state.json"}, "cwd": docs}),
        ]
        for host, event in cases:
            with self.subTest(
                host=host, event=event["cwd"][-5:] + json.dumps(event.get("args") or event["tool_input"])
            ):
                got, reason = self.verdict(host, event)
                self.assertEqual(got, "deny", reason)
                self.assertIn("[EVIDENCE_HANDWRITE]", reason)

    def test_literal_home_relative_to_cwd_denied(self):
        """Review lần 2: host coi `~`, `~user`, `$HOME` là tên thư mục tương đối với cwd (Codex mọi dạng; OpenCode 2.x trừ
        `~/`) nên `~/../../.autopilot/state.json` từ `docs/` ghi thật vào sổ của repo."""
        docs = str(ROOT / "docs")
        ops = str(ROOT / "docs" / "ops")
        cases = [
            (
                "codex",
                {
                    "tool_name": "apply_patch",
                    "tool_input": {"command": "*** Add File: ~/../../.autopilot/state.json\n"},
                    "cwd": docs,
                },
            ),
            (
                "opencode2",
                {
                    "tool": "patch",
                    "args": {"patchText": "*** Add File: $HOME/../../.autopilot/state.json\n"},
                    "cwd": docs,
                },
            ),
            ("opencode2", {"tool": "write", "args": {"path": "$HOME/../../.autopilot/state.json"}, "cwd": docs}),
            ("opencode2", {"tool": "write", "args": {"path": "~nobody_xt/../../.autopilot/state.json"}, "cwd": docs}),
            (
                "codex",
                {
                    "tool_name": "apply_patch",
                    "tool_input": {"command": "*** Add File: ~/../../../.autopilot/state.json\n"},
                    "cwd": ops,
                },
            ),
        ]
        for host, event in cases:
            with self.subTest(host=host, event=json.dumps(event.get("args") or event["tool_input"])):
                got, reason = self.verdict(host, event)
                self.assertEqual(got, "deny", reason)
                self.assertIn("[EVIDENCE_HANDWRITE]", reason)

    def test_cwd_under_symlink_uses_lexical_dotdot(self):
        """Host gộp `..` theo chữ (Node `path.resolve`, Codex `PathUri::join`), guard theo đường vật lý: cwd là symlink
        `docs/lnk → x/y/z` thì `../../.autopilot/state.json` host ghi vào `<repo>/.autopilot/state.json`."""
        repo = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-t5424-"))).resolve()
        subprocess.run(["git", "init", "-q", str(repo)], check=True, timeout=30)
        (repo / "x" / "y" / "z").mkdir(parents=True)
        (repo / "docs").mkdir()
        (repo / "docs" / "lnk").symlink_to(repo / "x" / "y" / "z")
        cwd, path = str(repo / "docs" / "lnk"), "../../.autopilot/state.json"
        events = [
            ("opencode2", {"tool": "write", "args": {"path": path, "content": "x"}, "cwd": cwd}),
            (
                "codex",
                {"tool_name": "apply_patch", "tool_input": {"command": f"*** Add File: {path}\n+x\n"}, "cwd": cwd},
            ),
        ]
        self.loader = guard_loader(lambda _root: ad.load_guard(str(ROOT)))  # guard của khung, gốc dự án là repo tạm
        for host, event in events:
            with self.subTest(host=host):
                got, reason = self.verdict(host, event)
                self.assertEqual(got, "deny", reason)
                self.assertIn("[EVIDENCE_HANDWRITE]", reason)

    def test_allowed(self):
        docs = str(ROOT / "docs")
        cases = [
            ("opencode2", {"tool": "write", "args": {"path": "notes-khong-co.md", "content": "x"}, "cwd": docs}),
            (
                "opencode2",
                {"tool": "patch", "args": {"patchText": "*** Add File: notes-khong-co.md\n+x\n"}, "cwd": docs},
            ),
            ("cursor", {"tool_name": "Write", "tool_input": {"path": "docs/notes-khong-co.md"}, "cwd": str(ROOT)}),
        ]
        for host, event in cases:
            with self.subTest(host=host):
                got, reason = self.verdict(host, event)
                self.assertEqual(got, "allow", reason)


LEDGER = ".autopilot/state.json"


class StrictPolicyTest(unittest.TestCase):
    """AUD-HAR-1027: `XT_GUARD_POLICY=strict` — hook Claude hỏi người; host không hỏi được thì `ask` thành chặn."""

    def setUp(self):
        isolate_network(self)
        self.loader = guard_loader(ad.load_guard)

    def verdict(self, host: str, cmd: str, policy: str) -> tuple[str, str]:
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
            out, _ = ad.run(host, {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(ROOT)}, self.loader)
        return host_verdict(host, out)

    def test_ask_denied_only_when_strict(self):
        cmd = "npx playwright test --update-snapshots"
        for host in HOSTS:
            with self.subTest(host=host):
                got, reason = self.verdict(host, cmd, "strict")
                self.assertEqual(got, "deny")
                self.assertIn("XT_GUARD_POLICY=strict", reason)
                self.assertIn("[OTHER_ASK]", reason)
                self.assertEqual(self.verdict(host, cmd, "")[0], "allow")
                self.assertEqual(self.verdict(host, cmd, "Strict")[0], "deny")  # gõ sai = `strict` (ADR-0185)

    def test_strict_keeps_other_decisions(self):
        """Lệnh vô hại vẫn cho qua; lệnh đã bị chặn giữ nguyên mã và lý do như chính sách mặc định."""
        for host in HOSTS:
            with self.subTest(host=host):
                self.assertEqual(self.verdict(host, "ls -la", "strict")[0], "allow")
                deny = self.verdict(host, "git push --force origin feat", "strict")
                self.assertEqual(deny[0], "deny")
                self.assertEqual(deny, self.verdict(host, "git push --force origin feat", ""))

    def test_strict_edit_of_gate_denied(self):
        event = {"tool": "write", "args": {"path": "xt.yaml", "content": "x"}, "cwd": str(ROOT)}
        for policy, want in (("strict", "deny"), ("", "allow")):
            with self.subTest(policy=policy), mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy}):
                self.assertEqual(host_verdict("opencode2", ad.run("opencode2", event, self.loader)[0])[0], want)


class OpenCode2PathTest(unittest.TestCase):
    """AUD-HAR-1028: ba đường ghi sổ autopilot mà adapter từng không thấy ở OpenCode 2.x (mã nguồn tag v2.4.3:
    `environment/path.ts`, `file-access.ts`, `tool/plugin/cd.ts`)."""

    def setUp(self):
        isolate_network(self)
        self.repo = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-t5789-"))).resolve()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True, timeout=30)
        for d in ("docs/ops", "x/y/z", ".autopilot"):
            (self.repo / d).mkdir(parents=True)
        (self.repo / "docs" / "lnk").symlink_to(self.repo / "x" / "y" / "z")
        self.enterContext(mock.patch.dict(os.environ, {"HOME": str(self.repo.parent), "XT_GUARD_POLICY": ""}))
        self.loader = guard_loader(lambda _root: ad.load_guard(str(ROOT)))

    def run_tool(self, tool: str, args: dict, cwd: str = "", cwds: object = None) -> tuple[str, str]:
        event = {"tool": tool, "args": args, "cwd": str(self.repo / cwd), "cwds": cwds}
        return host_verdict("opencode2", ad.run("opencode2", event, self.loader)[0])

    def assert_ledger_denied(self, *call: Any, **kw: Any) -> None:
        got, reason = self.run_tool(*call, **kw)
        self.assertEqual(got, "deny", (call, kw))
        self.assertIn("[EVIDENCE_HANDWRITE]", reason)

    def test_local_prefix_denied(self):
        name = self.repo.name
        for path in (f"local:{self.repo}/{LEDGER}", f"local:~/{name}/{LEDGER}", f"local:~x/../{LEDGER}"):
            with self.subTest(path=path):
                self.assert_ledger_denied("write", {"path": path, "content": "x"})
                self.assert_ledger_denied("edit", {"path": path, "oldString": "a", "newString": "b"}, "docs")
                self.assert_ledger_denied("patch", {"patchText": f"*** Add File: {path}\n+x\n"})

    def test_local_prefix_forms(self):
        """Chỉ bỏ tiền tố khi phần sau có gốc (`/`, `~`) như `EnvironmentPath.parse`; dạng nguyên chữ vẫn xét."""
        got = paths_of(ad.to_core("opencode2", "write", {"path": "local:/w/a.md"}, "/w", "/w"))
        self.assertEqual(got, ["/w/a.md", "/w/local:/w/a.md"])
        for path in ("local:a.md", "gpu:/w/a.md", "local:"):
            with self.subTest(path=path):
                got = paths_of(ad.to_core("opencode2", "write", {"path": path}, "/w", "/w"))
                self.assertEqual(got, [f"/w/{path}"])
        self.assertEqual(self.run_tool("write", {"path": f"local:{self.repo}/docs/a.md"})[0], "allow")

    def test_symlink_inside_tool_path_denied(self):
        """Host gộp `..` theo chữ, kể cả đường tuyệt đối, đường theo gốc và `~/`: `lnk/../../` ra gốc repo."""
        tail = f"docs/lnk/../../{LEDGER}"
        for path in (tail, f"{self.repo}/{tail}", f"~/{self.repo.name}/{tail}", f"local:{self.repo}/{tail}"):
            for cwd in ("", "x"):
                with self.subTest(path=path, cwd=cwd):
                    self.assert_ledger_denied("write", {"path": path, "content": "x"}, cwd)

    def test_after_cd_every_visited_cwd_checked(self):
        """Plugin gửi mọi thư mục phiên từng `cd` tới (`cwds`): tool ghi và lệnh shell được xét ở từng thư mục."""
        docs, ledger_dir = str(self.repo / "docs"), str(self.repo / ".autopilot")
        for args, cwds in (({"path": "state.json"}, [docs, ledger_dir]), ({"path": f"../{LEDGER}"}, [docs])):
            with self.subTest(args=args):
                self.assert_ledger_denied("write", args, cwds=cwds)
        self.assert_ledger_denied("patch", {"patchText": "*** Add File: state.json\n+x\n"}, cwds=[ledger_dir])
        self.assert_ledger_denied("shell", {"command": "echo x > state.json"}, cwds=[docs, ledger_dir])
        self.assert_ledger_denied("shell", {"command": f"echo x > ../{LEDGER}"}, cwds=[docs])
        self.assertEqual(self.run_tool("write", {"path": "a.md", "content": "x"}, cwds=[docs])[0], "allow")
        self.assertEqual(self.run_tool("shell", {"command": "ls"}, cwds=[docs])[0], "allow")

    def test_unknown_cd_dotdot_denied(self):
        """Phiên khôi phục sau khi host khởi động lại: plugin không biết cwd cũ. Bỏ các `..` đầu rồi ghép gốc dự án."""
        for path in (f"../{LEDGER}", f"../../{LEDGER}", f"./../ops/../../{LEDGER}"):
            with self.subTest(path=path):
                self.assert_ledger_denied("write", {"path": path, "content": "x"})
        self.assertEqual(self.run_tool("write", {"path": "../notes.md", "content": "x"})[0], "allow")
        codex = ad.to_core("codex", "apply_patch", {"command": f"*** Add File: ../{LEDGER}\n"}, "/w", "/w")
        self.assertEqual(paths_of(codex), [f"/w/../{LEDGER}", f"/{LEDGER}"])  # Codex gửi cwd thật: không đoán

    def test_bad_cwds_ignored(self):
        for cwds in ("docs", {"a": 1}, [1, None, "docs", "gpu:/w"]):
            with self.subTest(cwds=cwds):
                self.assertEqual(self.run_tool("write", {"path": "a.md", "content": "x"}, cwds=cwds)[0], "allow")
                self.assertEqual(ad.visited_dirs({"cwds": cwds}), [])
        self.assertEqual(ad.visited_dirs(None), [])
        self.assertEqual(ad.visited_dirs({"cwds": ["/a", "/a", "/b"]}), ["/a", "/b"])

    def test_concurrent_sessions_do_not_mix(self):
        """Hai lời gọi song song qua CLI, khác `cwds`: chỉ lời gọi có thư mục sổ bị chặn."""
        target = self.repo / ".claude" / "hooks"
        target.mkdir(parents=True)
        (target / "guard.py").symlink_to(ROOT / ".claude" / "hooks" / "guard.py")

        def call(name: str) -> str:
            event = {"tool": "write", "args": {"path": "state.json"}, "cwd": str(self.repo)}
            r = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "scripts" / "xt_adapter.py"), "opencode2"],
                input=json.dumps({**event, "cwds": [str(self.repo / name)]}),
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            return host_verdict("opencode2", r.stdout)[0]

        names = ["docs", ".autopilot"] * 2
        with ThreadPoolExecutor(max_workers=len(names)) as pool:
            self.assertEqual(list(pool.map(call, names)), ["allow", "deny"] * 2)


if __name__ == "__main__":
    unittest.main()
