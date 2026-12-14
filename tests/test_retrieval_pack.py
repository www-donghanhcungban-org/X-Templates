"""T-5515 (XCE P0): đóng gói truy xuất `xt_context.pack` (phần thư viện; móc `xt.py context --retrieve` ở T-5523).
Kiểm: chế độ full/skeleton/location theo budget và quy tắc `FULL_SHARE`; budget tính trên cả khối (`tokens(khối) ≤ used ≤
limit` ở mọi budget); đối chiếu sha256 khi đọc (tệp đổi cùng kích thước, tệp mất → partial); `files:` xếp trước; fallback
(budget nhỏ, không có tệp, không có khớp, lỗi); pack chỉ đọc (không tạo/sửa tệp, kể cả `.git/index`); tất định."""

from __future__ import annotations

import json
import math
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_retrieval_index import A_PY, B_PY, Repo, git
from xt_context import blocks as bk
from xt_context import index as ix
from xt_context import pack
from xt_context import search as sr

QUERY = {"text": "Sửa render_report và parse trong b.py", "gate": "true", "files": ["scripts/b.py"]}
WIDE = "def wide_signature(" + ", ".join(f"argument_number_{i}: int = {i}" for i in range(40)) + "):\n    return 1\n"
BIG = (
    "def huge_function(value):\n"
    + "".join(f"    value = value + {i}  # bước số {i}\n" for i in range(120))
    + "    return value\n"
)


PROP_PY = (
    "class Thing:\n    @property\n    def value(self):\n        return self._v\n\n"
    "    @value.setter\n    def value(self, new):\n        self._v = new\n"
)


def tree_state(root: Path) -> dict[str, tuple[int, bytes]]:
    out: dict[str, tuple[int, bytes]] = {}
    for cur, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for n in names:
            p = Path(cur) / n
            out[p.relative_to(root).as_posix()] = (p.stat().st_mtime_ns, p.read_bytes())
    return out


class PackBase(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.fixture()
        self.put("scripts/big.py", BIG)
        self.init_git()
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x")

    def run_pack(self, query: dict[str, object] | None = None, budget: int = 8000, **kw: bool) -> dict[str, object]:
        return pack.retrieval_for(self.root, query or QUERY, budget, **kw)

    def blocks(self, obj: dict[str, object]) -> list[dict[str, object]]:
        out = obj["blocks"]
        assert isinstance(out, list)
        return out


class PackTest(PackBase):
    def test_modes_text_and_sha_match_source(self) -> None:
        obj = self.run_pack()
        self.assertEqual((obj["status"], obj["schema_version"], obj["fallback_reason"]), ("ok", 1, None))
        self.assertTrue(str(obj["backend"]).startswith("exact+"))
        blocks = self.blocks(obj)
        self.assertEqual(blocks[0]["path"], "scripts/b.py")
        for item in blocks:
            data = (self.root / str(item["path"])).read_bytes()
            blk = next(b for b in bk.parse_blocks(str(item["path"]), data) if b.symbol == item["symbol"])
            self.assertEqual(item["sha256"], bk.block_sha(data, blk))
            self.assertEqual(item["lines"], [blk.line0, blk.line1])
            if item["mode"] == "full":
                self.assertEqual(item["text"], bk.block_bytes(data, blk).decode())
                self.assertEqual(item["bytes"], blk.end - blk.start)
            elif item["mode"] == "skeleton":
                self.assertEqual(item["text"], bk.skeleton_bytes(data, blk).decode())
            else:
                self.assertNotIn("text", item)

    def test_budget_covers_whole_block_at_every_size(self) -> None:
        for budget in (256, 300, 400, 700, 1500, 4000, 8000, 16000):
            obj = self.run_pack(budget=budget)
            budget_doc = obj["budget"]
            assert isinstance(budget_doc, dict)
            self.assertEqual(budget_doc["limit"], budget)
            self.assertLessEqual(pack.tokens(obj), budget_doc["used"], budget)
            self.assertLessEqual(budget_doc["used"], budget, budget)
            self.assertEqual(json.loads(json.dumps(obj)), obj)

    def test_large_function_degrades_to_skeleton_then_location(self) -> None:
        query = {"text": "huge_function", "gate": "", "files": []}
        self.assertEqual(self.blocks(self.run_pack(query, 8000))[0]["mode"], "full")
        small = self.run_pack(query, 1000)
        first = self.blocks(small)[0]
        self.assertEqual((first["symbol"], first["mode"]), ("huge_function", "skeleton"))
        self.assertEqual(first["text"], "def huge_function(value):\n")
        self.assertIn("chế độ skeleton", json.dumps(small["read_next"], ensure_ascii=False))
        self.put("scripts/wide.py", WIDE)
        tight = self.run_pack({"text": "wide_signature", "gate": "", "files": []}, 300)
        first = self.blocks(tight)[0]
        self.assertEqual((first["symbol"], first["mode"], first["bytes"]), ("wide_signature", "location", 0))
        self.assertNotIn("text", first)

    def test_one_line_block_has_no_separate_skeleton(self) -> None:
        self.put("scripts/one.py", "def tiny_one(): return 1\n")
        obj = self.run_pack({"text": "tiny_one", "gate": "", "files": []}, 8000)
        self.assertEqual([(b["symbol"], b["mode"]) for b in self.blocks(obj)][:1], [("tiny_one", "full")])

    def test_partial_when_budget_cannot_hold_every_hit(self) -> None:
        obj = self.run_pack({"text": "filler value parse", "gate": "", "files": []}, 300)
        self.assertEqual(obj["status"], "partial")
        self.assertGreater(obj["dropped"], 0)
        self.assertTrue(self.blocks(obj))
        self.assertIn("bỏ vì budget", json.dumps(obj["read_next"], ensure_ascii=False))
        read_next = obj["read_next"]
        assert isinstance(read_next, list)
        self.assertLessEqual(len(read_next), pack.READ_NEXT_CAP)

    def test_declared_files_first_and_opt_out(self) -> None:
        query = {"text": "`parse`", "gate": "", "files": ["scripts/b.py"]}
        paths = [b["path"] for b in self.blocks(self.run_pack(query))]
        self.assertEqual(paths[0], "scripts/b.py")
        self.assertLess(paths.index("scripts/b.py"), paths.index("scripts/a.py"))
        plain = [(b["path"], b["symbol"]) for b in self.blocks(self.run_pack(query, prefer_files=False))][:2]
        self.assertEqual(plain, [("scripts/a.py", "parse"), ("scripts/b.py", "parse")])
        self.assertTrue(pack.declared("scripts/b.py", ["scripts"]))
        self.assertTrue(pack.declared("scripts/b.py", ["scripts/"]))
        self.assertFalse(pack.declared("scripts2/b.py", ["scripts"]))

    def test_declared_accepts_globs_like_plan_files(self) -> None:
        yes = ("scripts/*.py", "**/b.py", "scripts/b*.py", "scripts/**", ".", "./scripts//", "scripts/b.py")
        no = ("docs/*.md", "scripts/a*.py", "scripts/*/b.py", "scripts/c?.py", "", "  ")
        for scope in yes:
            self.assertTrue(pack.declared("scripts/b.py", [scope]), scope)
        for scope in no:
            self.assertFalse(pack.declared("scripts/b.py", [scope]), scope)
        self.assertFalse(pack.declared("scripts/b.py", []))
        self.assertTrue(pack.declared("scripts/b.py", ["docs/*.md", "scripts/*.py"]))

    def test_glob_files_put_declared_blocks_first(self) -> None:
        query = {"text": "`parse`", "gate": "", "files": ["scripts/b*.py"]}
        self.assertEqual(self.blocks(self.run_pack(query))[0]["path"], "scripts/b.py")

    def test_property_pair_with_same_key_is_kept_distinct(self) -> None:
        self.put("scripts/prop.py", PROP_PY)
        query = {"text": "`Thing.value`", "gate": "", "files": []}
        got = [(b["symbol"], b["lines"]) for b in self.blocks(self.run_pack(query)) if b["path"] == "scripts/prop.py"]
        self.assertEqual(got[:2], [("Thing.value", [2, 4]), ("Thing.value", [6, 8])])
        idx = ix.build(self.root)
        res = sr.search(idx, "", ["Thing.value"])
        self.assertEqual(len(res.hits), 2)
        self.assertTrue(res.ambiguous)
        lex = sr.search(idx, "value new", [], 20, "bm25")
        self.assertEqual(len({h.rec.ident for h in lex.hits}), len(lex.hits))
        self.assertEqual(len([h for h in lex.hits if h.rec.key == "scripts/prop.py::Thing.value"]), 2)

    def test_with_neighbours_dedups_by_ident_not_key(self) -> None:
        """AUD-HAR-1050: hit chỉ có getter; setter cùng `key` khác `start` ở tệp lân cận vẫn được ghép (đột biến `.key` đỏ),
        còn getter đã có thì không lặp."""
        self.put("scripts/prop.py", PROP_PY)
        idx = ix.build(self.root)
        lex = sr.lexical(idx, "value new", 20, "bm25").hits
        getter = [h for h in lex if h.rec.key == "scripts/prop.py::Thing.value" and h.rec.line0 == 2]
        self.assertEqual(len(getter), 1)
        out = pack.with_neighbours(
            idx, "value new", getter, lambda seeds: {"scripts/prop.py": "cạnh"}, "append", "bm25"
        )
        got = [(h.rec.key, h.rec.line0) for h in out if h.rec.path == "scripts/prop.py"]
        self.assertEqual(
            sorted(got),
            [("scripts/prop.py::Thing", 1), ("scripts/prop.py::Thing.value", 2), ("scripts/prop.py::Thing.value", 6)],
        )
        self.assertIs(out[0], getter[0])

    def test_neighbour_with_same_key_as_a_hit_is_not_dropped(self) -> None:
        self.put("scripts/prop.py", PROP_PY)
        idx = ix.build(self.root)
        query = {"text": "`Thing.value`", "gate": "", "files": []}
        head = {"sha": None, "dirty": None, "digest": idx.digest}
        plain = pack.pack_index(idx, lambda rel: bk.read_source(self.root, rel), query, 8000, head, True, "bm25")
        near = pack.pack_index(
            idx,
            lambda rel: bk.read_source(self.root, rel),
            query,
            8000,
            head,
            True,
            "bm25",
            expand=lambda seeds: {"scripts/prop.py": "cạnh"},
        )
        spans = [tuple(b["lines"]) for b in self.blocks(near) if b["path"] == "scripts/prop.py"]
        self.assertEqual(len(spans), len(set(spans)))
        self.assertIn((2, 4), spans)
        self.assertIn((6, 8), spans)
        self.assertEqual(self.blocks(plain)[0]["lines"], self.blocks(near)[0]["lines"])

    def test_non_list_files_and_missing_text_do_not_raise(self) -> None:
        base = self.run_pack({"text": "huge_function", "gate": "", "files": []})
        for files in (None, 5, 3.5, True):
            got = self.run_pack({"text": "huge_function", "gate": "", "files": files})
            self.assertEqual(got, base, repr(files))
        self.assertEqual(self.run_pack({"text": "huge_function", "files": "scripts/big.py"})["status"], "ok")
        nulls = self.run_pack({"text": None, "gate": None, "files": None})
        self.assertEqual((nulls["status"], nulls["fallback_reason"]), ("fallback", "không có block nào khớp truy vấn"))

    def test_snapshot_reports_head_dirty_and_digest(self) -> None:
        clean = self.run_pack()["snapshot"]
        assert isinstance(clean, dict)
        self.assertRegex(str(clean["sha"]), r"^[0-9a-f]{40}$")
        self.assertIs(clean["dirty"], False)
        self.assertEqual(len(str(clean["digest"])), 64)
        self.put("scripts/b.py", B_PY + "\n# sửa dở\n")
        dirty = self.run_pack()["snapshot"]
        assert isinstance(dirty, dict)
        self.assertIs(dirty["dirty"], True)
        self.assertNotEqual(dirty["digest"], clean["digest"])
        plain = Path(self._tmp.name) / "plain"
        plain.mkdir()
        (plain / "m.py").write_text("def only_one():\n    return 1\n")
        loose = pack.retrieval_for(plain, {"text": "only_one", "gate": "", "files": []})["snapshot"]
        self.assertEqual((loose["sha"], loose["dirty"]), (None, None))

    def test_pack_is_read_only_and_leaks_no_absolute_path(self) -> None:
        before = tree_state(self.root)
        git_index = (self.root / ".git" / "index").read_bytes()
        obj = self.run_pack()
        self.assertEqual(tree_state(self.root), before)
        self.assertEqual((self.root / ".git" / "index").read_bytes(), git_index)
        self.assertNotIn(str(self.root), json.dumps(obj, ensure_ascii=False))

    def test_deterministic(self) -> None:
        self.assertEqual(self.run_pack(), self.run_pack())


class StaleSourceTest(PackBase):
    def hits(self) -> tuple[ix.Index, list[sr.Hit]]:
        idx = ix.build(self.root)
        return idx, sr.search(idx, "helper_alpha render_report", ["helper_alpha", "render_report"], 10).hits

    def packed(self, idx: ix.Index, hits: list[sr.Hit]) -> dict[str, object]:
        head = {"sha": None, "dirty": None, "digest": idx.digest}
        return pack.pack_hits(lambda rel: bk.read_source(self.root, rel), hits, 8000, head, "t", "t")

    def test_same_size_edit_between_index_and_pack_is_detected(self) -> None:
        idx, hits = self.hits()
        path = self.root / "scripts/a.py"
        path.write_text(A_PY.replace("return x + 1", "return x + 2"))
        self.assertEqual(path.stat().st_size, len(A_PY.encode()))
        obj = self.packed(idx, hits)
        self.assertEqual((obj["status"], obj["dropped"]), ("partial", 1))
        self.assertEqual([b["symbol"] for b in self.blocks(obj)], ["render_report"])
        self.assertIn("nguồn đã đổi", json.dumps(obj["read_next"], ensure_ascii=False))
        self.assertNotIn("x + 2", json.dumps(obj))

    def test_missing_file_between_index_and_pack_is_partial(self) -> None:
        idx, hits = self.hits()
        (self.root / "scripts/b.py").unlink()
        obj = self.packed(idx, hits)
        self.assertEqual((obj["status"], obj["dropped"]), ("partial", 1))
        self.assertEqual([b["symbol"] for b in self.blocks(obj)], ["helper_alpha"])

    def test_shrunk_file_is_detected(self) -> None:
        idx, hits = self.hits()
        (self.root / "scripts/b.py").write_text("x = 1\n")
        obj = self.packed(idx, hits)
        self.assertEqual(obj["dropped"], 1)


class FallbackTest(PackBase):
    def test_budget_below_minimum(self) -> None:
        obj = self.run_pack(budget=pack.MIN_BUDGET - 1)
        self.assertEqual(obj["status"], "fallback")
        self.assertIn("tối thiểu", str(obj["fallback_reason"]))
        self.assertEqual((obj["blocks"], obj["snapshot"], obj["backend"]), ([], None, "none"))
        self.assertLessEqual(pack.tokens(obj), pack.MIN_BUDGET)

    def test_minimum_budget_still_fits_envelope(self) -> None:
        obj = self.run_pack(budget=pack.MIN_BUDGET)
        self.assertNotEqual(obj["status"], "fallback")
        self.assertLessEqual(pack.tokens(obj), pack.MIN_BUDGET)

    def test_no_python_files_and_no_match(self) -> None:
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        obj = pack.retrieval_for(empty, QUERY)
        self.assertEqual(
            (obj["status"], obj["fallback_reason"]), ("fallback", "không có tệp Python đủ điều kiện dưới gốc dự án")
        )
        none = self.run_pack({"text": "zzqqxx", "gate": "", "files": []})
        self.assertEqual((none["status"], none["fallback_reason"]), ("fallback", "không có block nào khớp truy vấn"))

    def test_errors_become_fallback(self) -> None:
        with mock.patch.object(pack.ix, "build", side_effect=OSError("boom")):
            obj = self.run_pack()
        self.assertEqual((obj["status"], obj["fallback_reason"]), ("fallback", "lỗi khi truy xuất: OSError"))

    def test_deep_files_glob_never_raises(self) -> None:
        """AUD-HAR-1050: `files:` lồng 1200 `**` (gộp thành một) hay 600 cặp `**/x` không làm `retrieval_for` ném;
        đệ quy còn sót (nếu có) thành `fallback`, không văng ra."""
        repeated = self.run_pack({"text": "parse", "gate": "", "files": ["/".join(["**"] * 1200)]})
        self.assertEqual(repeated["status"], "ok")
        self.assertTrue(pack.declared("scripts/b.py", ["/".join(["**"] * 1200)]))
        alternating = self.run_pack({"text": "parse", "gate": "", "files": ["/".join(["**", "x"] * 600)]})
        self.assertEqual(alternating["status"], "ok")
        with mock.patch.object(pack, "in_scope", side_effect=RecursionError):
            obj = self.run_pack()
        self.assertEqual((obj["status"], obj["fallback_reason"]), ("fallback", "lỗi khi truy xuất: RecursionError"))

    def test_git_unavailable_gives_no_snapshot(self) -> None:
        with mock.patch.object(pack.subprocess, "run", side_effect=OSError):
            snap = self.run_pack()["snapshot"]
        assert isinstance(snap, dict)
        self.assertEqual((snap["sha"], snap["dirty"]), (None, None))


class ShrinkInvariantTest(unittest.TestCase):
    def test_tokens_is_ceil_of_compact_json_bytes(self) -> None:
        obj = {"a": "ý", "b": [1, 2]}
        raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        self.assertEqual(pack.tokens(obj), math.ceil(len(raw) / 4))

    def test_try_add_rolls_back_when_over_limit(self) -> None:
        obj: dict[str, object] = {"blocks": []}
        self.assertTrue(pack.try_add(obj, "blocks", {"x": "a"}, 100))
        self.assertFalse(pack.try_add(obj, "blocks", {"x": "b" * 1000}, 100))
        self.assertEqual(obj["blocks"], [{"x": "a"}])


if __name__ == "__main__":
    unittest.main()
