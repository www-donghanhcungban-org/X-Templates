"""Test scripts/xt_app/api_blueprint.py — GET /api/blueprint (SPEC-app §3, T-1941)."""

from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
import unicodedata
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
from xt_app import api_blueprint, server

NOTE = " — Không áp dụng: không có"


def item(i: int, level: str, state: str, text: str = "Việc") -> str:
    return f"- [{state}] `T-ABC-{i:03d}` **{level}** {text}"


class BlueprintApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def put(self, name: str, lines: List[str], front: str = "") -> None:
        p = self.base / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(front + "\n".join(lines) + "\n", encoding="utf-8")

    def call(self, path: Optional[str] = None, **params: str) -> Any:
        query: Dict[str, List[str]] = {} if path is None else {"path": [path]}
        query.update({k: [v] for k, v in params.items()})
        return self.call_query(query)

    def call_query(self, query: Dict[str, List[str]]) -> Any:
        ctx = server.Ctx(xt, base=self.base, framework=ROOT / "framework", query=query, body=None)
        return api_blueprint.ROUTES[("GET", "/api/blueprint")](ctx)

    def test_modules_levels_and_open_must(self) -> None:
        self.put(
            "BLUEPRINT.md",
            [
                "# Blueprint",
                "intro",
                item(1, "MUST", "x"),
                "## Mod Một",
                item(2, "MUST", "x"),
                item(3, "MUST", " ", "Chưa làm Việt Nam"),
                item(4, "MUST", "~", "Miễn" + NOTE),
                item(5, "SHOULD", "x"),
                item(6, "SHOULD", " "),
                item(7, "MAY", " "),
                "### Mod Hai ###",
                item(8, "MUST", " ", "x" * 400),
                "- không phải mục",
            ],
        )
        code, body = self.call()
        self.assertEqual(code, 200)
        self.assertEqual(body["path"], "BLUEPRINT.md")
        self.assertEqual(body["levels"], xt.blueprint_status(self.base / "BLUEPRINT.md")["levels"])
        self.assertEqual(body["levels"]["MUST"], {"open": 2, "done": 2, "waived": 1})
        mods = {m["module"]: m for m in body["modules"]}
        self.assertEqual(
            mods[api_blueprint.NO_MODULE],
            {"module": api_blueprint.NO_MODULE, "must_done": 1, "must_total": 1, "should_done": 0, "should_total": 0},
        )
        self.assertEqual(
            mods["Mod Một"],
            {"module": "Mod Một", "must_done": 2, "must_total": 3, "should_done": 1, "should_total": 2},
        )
        self.assertEqual(mods["Mod Hai"]["must_total"], 1)
        self.assertEqual([m["id"] for m in body["items"]], ["T-ABC-003", "T-ABC-008"])
        self.assertEqual(body["items"][0], {"id": "T-ABC-003", "module": "Mod Một", "text": "Chưa làm Việt Nam"})
        self.assertEqual(len(body["items"][1]["text"]), api_blueprint.MAX_TEXT)
        self.assertTrue(body["items"][1]["text"].endswith("…"))
        self.assertEqual(api_blueprint._short("từ " * 200), "từ " * 98 + "từ…")
        self.assertEqual(api_blueprint._short("a" * 300), "a" * 300)
        self.assertFalse(body["truncated"])
        self.assertEqual(body["bad_lines"], [])

    def test_truncated_over_200(self) -> None:
        self.put("BLUEPRINT.md", ["## M"] + [item(i, "MUST", " ") for i in range(1, 206)])
        code, body = self.call()
        self.assertEqual(code, 200)
        self.assertEqual(len(body["items"]), 200)
        self.assertTrue(body["truncated"])
        self.assertEqual(body["levels"]["MUST"]["open"], 205)

    def test_filter_runs_over_all_items_not_the_first_200(self) -> None:
        lines = ["## M"] + [item(i, "MUST", " ") for i in range(1, 487)]
        self.put("BLUEPRINT.md", [*lines, "## Cuối", "- [ ] `IND-FIN-001` **MUST** Sổ cái kép"])
        _, body = self.call()
        self.assertEqual((len(body["items"]), body["matched"], body["open_total"]), (200, 487, 487))
        self.assertTrue(body["truncated"])
        _, body = self.call(q="ind-fin-001")
        self.assertEqual([m["id"] for m in body["items"]], ["IND-FIN-001"])
        self.assertEqual((body["matched"], body["open_total"], body["truncated"]), (1, 487, False))
        _, body = self.call(q="T-ABC")
        self.assertEqual((len(body["items"]), body["matched"], body["truncated"]), (200, 486, True))

    def test_industry_then_profile_first(self) -> None:
        ids = ("BASE-A-001", "PRF-WEB-001", "BE-A-001", "IND-FIN-001", "IND-ECO-002", "PRF-CLI-002")
        self.put("BLUEPRINT.md", [f"- [ ] `{i}` **MUST** Việc" for i in ids])
        _, body = self.call()
        self.assertEqual(
            [m["id"] for m in body["items"]],
            ["IND-FIN-001", "IND-ECO-002", "PRF-WEB-001", "PRF-CLI-002", "BASE-A-001", "BE-A-001"],
        )

    def test_level_should(self) -> None:
        self.put("BLUEPRINT.md", ["## M", item(1, "MUST", " "), item(2, "SHOULD", " "), item(3, "SHOULD", "x")])
        _, body = self.call()
        self.assertEqual((body["level"], [m["id"] for m in body["items"]]), ("MUST", ["T-ABC-001"]))
        _, body = self.call(level="SHOULD")
        self.assertEqual((body["level"], [m["id"] for m in body["items"]]), ("SHOULD", ["T-ABC-002"]))
        self.assertEqual((body["matched"], body["open_total"]), (1, 1))

    def test_query_matches_module_and_full_text_unicode(self) -> None:
        long_text = "y" * 400 + " ĐỐI SOÁT"
        self.put("BLUEPRINT.md", ["## Hoá đơn", item(1, "MUST", " "), "## Khác", item(2, "MUST", " ", long_text)])
        for q, want in (("HOÁ ĐƠN", "T-ABC-001"), (unicodedata.normalize("NFD", "  đối soát "), "T-ABC-002")):
            with self.subTest(q=q):
                _, body = self.call(q=q)
                self.assertEqual([m["id"] for m in body["items"]], [want])
        _, body = self.call(q="không-có")
        self.assertEqual((body["items"], body["matched"], body["open_total"]), ([], 0, 2))
        _, body = self.call(q="   ")
        self.assertEqual((body["q"], body["matched"]), ("", 2))
        self.assertEqual(self.call(q="x" * 200)[0], 200)

    def test_bad_filters_explained(self) -> None:
        self.put("BLUEPRINT.md", [item(1, "MUST", " ")])
        cases: Tuple[Tuple[Dict[str, List[str]], str], ...] = (
            ({"level": ["MAY"]}, "MUST hoặc SHOULD"),
            ({"level": [""]}, "MUST hoặc SHOULD"),
            ({"level": ["should"]}, "MUST hoặc SHOULD"),
            ({"level": ["MUST", "SHOULD"]}, "một lần"),
            ({"q": ["a", "b"]}, "một lần"),
            ({"q": ["x" * 201]}, "200 ký tự"),
            ({"q": ["a\x00b"]}, "ký tự điều khiển"),
            ({"levl": ["SHOULD"]}, "tham số lạ: levl"),
        )
        for query, message in cases:
            with self.subTest(query=query):
                code, body = self.call_query(query)
                self.assertEqual(code, 400)
                self.assertIn(message, body["error"])

    def test_exactly_200_not_truncated(self) -> None:
        self.put("BLUEPRINT.md", [item(i, "MUST", " ") for i in range(1, 201)])
        _, body = self.call()
        self.assertEqual(len(body["items"]), 200)
        self.assertFalse(body["truncated"])

    def test_empty_file(self) -> None:
        self.put("BLUEPRINT.md", [])
        code, body = self.call()
        self.assertEqual(code, 200)
        self.assertEqual((body["modules"], body["items"], body["matched"], body["truncated"]), ([], [], 0, False))

    def test_backlog_merged_and_missing(self) -> None:
        self.put("BLUEPRINT.md", ["## A", item(1, "MUST", "x")], front="---\nbacklog: BACKLOG.md\n---\n")
        code, body = self.call()
        self.assertEqual(code, 200)
        self.assertTrue(any("BACKLOG.md" in b for b in body["bad_lines"]))
        self.put("BACKLOG.md", ["## B", item(2, "SHOULD", " "), item(3, "MUST", " ")])
        _, body = self.call()
        self.assertEqual(body["bad_lines"], [])
        mods = {m["module"]: m for m in body["modules"]}
        self.assertEqual(mods["B"]["should_total"], 1)
        self.assertEqual([m["id"] for m in body["items"]], ["T-ABC-003"])
        self.assertEqual(body["levels"]["SHOULD"]["open"], 1)

    def test_bad_line_reported(self) -> None:
        self.put("BLUEPRINT.md", ["## A", "- [-] `T-ABC-001` **MUST** hỏng"])
        _, body = self.call()
        self.assertEqual(len(body["bad_lines"]), 1)

    def test_invalid_waivers_are_not_counted_as_resolved(self) -> None:
        """Cổng `--strict` đỏ vì miễn trừ quá hạn, hạn không có thật hay thiếu `Duyệt:` thì màn này không được nói đã xong."""
        approved = ' — Miễn: hoãn · Duyệt: "đồng ý hoãn" 2026-11-01'
        self.put(
            "BLUEPRINT.md",
            [
                "## A",
                item(1, "MUST", "x"),
                item(2, "MUST", "~", "Quá hạn" + approved + " · Hạn: 2026-12-01"),
                item(3, "MUST", "~", "Ngày lạ" + approved + " · Hạn: 2026-02-30"),
                item(4, "MUST", "~", "Chưa duyệt — Miễn: hoãn"),
                item(5, "MUST", "~", "Còn hạn" + approved + " · Hạn: 9999-12-31"),
                item(6, "MUST", "~", "Không ghi hạn" + approved),
            ],
            front="---\nbacklog: BACKLOG.md\n---\n",
        )
        self.put("BACKLOG.md", ["## B", item(7, "SHOULD", "~", "Quá hạn" + approved + " · Hạn: 2026-12-01")])
        _, body = self.call()
        status = xt.blueprint_status(self.base / "BLUEPRINT.md")
        self.assertEqual(len(body["bad_waivers"]), 4)
        self.assertEqual(body["bad_waivers"], status["bad_waivers"])
        self.assertEqual(body["waiver_warnings"], status["waiver_warnings"])
        self.assertEqual(len(body["waiver_warnings"]), 1)
        self.assertEqual([m["id"] for m in body["items"]], ["T-ABC-002", "T-ABC-003", "T-ABC-004"])
        self.assertEqual((body["open_total"], body["levels"]), (3, status["levels"]))
        mods = {m["module"]: m for m in body["modules"]}
        self.assertEqual((mods["A"]["must_done"], mods["A"]["must_total"]), (3, 6))
        self.assertEqual((mods["B"]["should_done"], mods["B"]["should_total"]), (0, 1))
        self.assertEqual([m["id"] for m in self.call(level="SHOULD")[1]["items"]], ["T-ABC-007"])

    def test_check_cmd_variants(self) -> None:
        self.put("docs/BP.md", [item(1, "MUST", "x")])
        _, body = self.call("docs/BP.md")
        self.assertEqual(body["check_cmd"], "python3 .xtemplates/scripts/xt.py blueprint-status docs/BP.md --strict")
        (self.base / "scripts").mkdir()
        (self.base / "scripts" / "xt.py").write_text("", encoding="utf-8")
        _, body = self.call("docs/BP.md")
        self.assertEqual(body["check_cmd"], "python3 scripts/xt.py blueprint-status docs/BP.md --strict")

    def test_bad_paths(self) -> None:
        self.put("BLUEPRINT.md", [item(1, "MUST", "x")])
        self.put("a.txt", ["x"])
        for p in ("../x.md", "/etc/x.md", "a.txt", "a/../../x.md", "a\\b.md", "x\x00.md", "BLUEPRINT", ""):
            with self.subTest(p=p):
                code, body = self.call(p)
                self.assertEqual(code, 400)
                self.assertIn("error", body)

    def test_symlink_outside_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as other:
            out = Path(other) / "out.md"
            out.write_text(item(1, "MUST", "x") + "\n", encoding="utf-8")
            (self.base / "link.md").symlink_to(out)
            code, _ = self.call("link.md")
        self.assertEqual(code, 400)

    def test_backlog_outside_rejected(self) -> None:
        self.put("BLUEPRINT.md", [item(1, "MUST", "x")], front="---\nbacklog: ../../etc/passwd\n---\n")
        code, body = self.call()
        self.assertEqual(code, 400)
        self.assertIn("backlog", body["error"])

    def test_not_found(self) -> None:
        code, body = self.call()  # vắng path, chưa có BLUEPRINT.md: 200 rỗng (smoke ở dự án mới cài)
        self.assertEqual((code, body["path"], body["modules"], body["check_cmd"]), (200, None, [], None))
        empty = (body["level"], body["q"], body["items"], body["matched"], body["open_total"])
        self.assertEqual(empty, ("MUST", "", [], 0, 0))
        self.assertEqual((body["bad_waivers"], body["waiver_warnings"]), ([], []))
        self.assertEqual(self.call("BLUEPRINT.md")[0], 404)
        (self.base / "dir.md").mkdir()
        self.assertEqual(self.call("dir.md")[0], 404)
        self.assertEqual(self.call("sub/none.md")[0], 404)

    def test_non_utf8(self) -> None:
        (self.base / "BLUEPRINT.md").write_bytes(b"\xff\xfe\x00bad")
        code, body = self.call()
        self.assertEqual(code, 400)
        self.assertIn("UTF-8", body["error"])

    def test_http_end_to_end(self) -> None:
        self.put("BLUEPRINT.md", ["## M", item(1, "MUST", " ")])
        srv, token = server.make_server(
            xt, self.base, ROOT / "framework", self.base / "static", routes={**server.ROUTES, **api_blueprint.ROUTES}
        )
        srv.quiet = True
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            conn.request(
                "GET", "/api/blueprint?path=BLUEPRINT.md", headers={"Host": f"127.0.0.1:{port}", "X-XT-Token": token}
            )
            resp = conn.getresponse()
            data = json.loads(resp.read())
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(5)
        self.assertEqual(resp.status, 200)
        self.assertEqual(data["items"][0]["id"], "T-ABC-001")


if __name__ == "__main__":
    unittest.main()
