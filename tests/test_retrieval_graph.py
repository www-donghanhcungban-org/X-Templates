"""T-5517 (XCE P1): tín hiệu đồ thị một bước `xt_context.graph` và nối vào `search.lexical(scope=)` / `pack.pack_index(expand=)`.
Kiểm: đọc `git log` (commit hàng loạt, commit một tệp, tệp không phải `.py`, văn bản rỗng), hàng xóm đồng thay đổi và import (chỉ
cạnh chắc, cả hai chiều, trần mỗi hạt giống, không trả lại hạt giống), ghép `append`/`interleave`, giới hạn `scope` của lexical
(điểm không đổi), và `expand` trong `pack_index` (tắt = y nguyên, không lặp block, lý do ghi quan hệ, budget vẫn đúng)."""

from __future__ import annotations

import sys
import unittest
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_retrieval_index import SearchBase
from xt_context import blocks as bk
from xt_context import graph as gr
from xt_context import pack
from xt_context import search as sr


def log(*commits: list[str]) -> str:
    return "".join(f"\x00{i:040d}\n" + "".join(f"{f}\n" for f in files) for i, files in enumerate(commits))


class ParseLogTest(unittest.TestCase):
    def test_counts_pairs_and_skips(self) -> None:
        text = log(
            ["a.py", "b.py", "README.md"],
            ["a.py", "b.py", "c.py"],
            ["only.py"],
            ["docs.md", "x.md"],
            [f"bulk{i}.py" for i in range(gr.COMMIT_CAP + 1)],
        )
        co, seen = gr.parse_log(text)
        self.assertEqual(seen, {"commits": 5, "used": 2, "bulk": 1, "single": 2})
        self.assertEqual(co["a.py"], Counter({"b.py": 2, "c.py": 1}))
        self.assertEqual(co["c.py"], Counter({"a.py": 1, "b.py": 1}))
        self.assertNotIn("README.md", co["a.py"])
        self.assertNotIn("only.py", co)

    def test_cap_is_inclusive_and_configurable(self) -> None:
        text = log(["a.py", "b.py", "c.py"])
        self.assertEqual(gr.parse_log(text, cap=3)[1]["used"], 1)
        self.assertEqual(gr.parse_log(text, cap=2)[1]["bulk"], 1)

    def test_empty_and_shallow(self) -> None:
        self.assertEqual(gr.parse_log(""), ({}, {"commits": 0, "used": 0, "bulk": 0, "single": 0}))
        co, seen = gr.parse_log(log(["a.py", "b.py"]))
        self.assertEqual((seen["commits"], seen["used"], sorted(co)), (1, 1, ["a.py", "b.py"]))

    def test_duplicate_file_lines_count_once(self) -> None:
        co, _ = gr.parse_log(log(["a.py", "a.py", "b.py"]))
        self.assertEqual(co["a.py"], Counter({"b.py": 1}))


class NeighbourTest(unittest.TestCase):
    def test_top_orders_by_count_then_name(self) -> None:
        self.assertEqual(gr.top({"b": 2, "a": 2, "c": 5, "d": 1}, 3), ["c", "a", "b"])
        self.assertEqual(gr.top({}, 3), [])

    def test_cochange_neighbours(self) -> None:
        co, _ = gr.parse_log(
            log(["a.py", "b.py"], ["a.py", "b.py"], ["a.py", "c.py"], ["b.py", "d.py"], ["a.py", "e.py"])
        )
        near = gr.cochange_neighbours(co, ["a.py"], k=2)
        self.assertEqual(sorted(near), ["b.py", "c.py"])
        self.assertEqual(near["b.py"], "đổi cùng a.py trong 2 commit trước đó")
        both = gr.cochange_neighbours(co, ["a.py", "b.py"], k=5)
        self.assertNotIn("a.py", both)
        self.assertNotIn("b.py", both)
        self.assertEqual(gr.cochange_neighbours(co, ["lạ.py"]), {})
        self.assertEqual(gr.cochange_neighbours({}, ["a.py"]), {})

    def test_import_neighbours_only_static_both_directions(self) -> None:
        edges = [
            ("a.py", "b.py", "static"),
            ("c.py", "a.py", "static"),
            ("a.py", "d.py", "deferred"),
            ("a.py", "e.py", "optional"),
            ("f.py", "a.py", "typing"),
            ("a.py", "g.py", "dynamic"),
        ]
        near = gr.import_neighbours(edges, ["a.py"])
        self.assertEqual(sorted(near), ["b.py", "c.py"])
        self.assertEqual(near["c.py"], "import một bước với a.py")

    def test_import_neighbours_cap_and_seeds_excluded(self) -> None:
        edges = [("a.py", f"m{i}.py", "static") for i in range(9)] + [("a.py", "b.py", "static")]
        self.assertEqual(sorted(gr.import_neighbours(edges, ["a.py"], k=3)), ["b.py", "m0.py", "m1.py"])
        self.assertEqual(gr.import_neighbours(edges, ["a.py", "b.py"], k=1), {"m0.py": "import một bước với a.py"})
        self.assertEqual(gr.import_neighbours([], ["a.py"]), {})


class MergeTest(unittest.TestCase):
    def test_policies(self) -> None:
        self.assertEqual(gr.merge([1, 2, 3], [9, 8], "append"), [1, 2, 3, 9, 8])
        self.assertEqual(gr.merge([1, 2, 3], [9, 8], "interleave"), [1, 9, 2, 8, 3])
        self.assertEqual(gr.merge([1], [9, 8, 7], "interleave"), [1, 9, 8, 7])
        self.assertEqual(gr.merge([], [], "interleave"), [])

    def test_unknown_policy(self) -> None:
        with self.assertRaises(ValueError):
            gr.merge([1], [2], "random")
        self.assertEqual(gr.POLICIES, ("append", "interleave"))


class ScopeTest(SearchBase):
    def test_scope_limits_files_and_keeps_scores(self) -> None:
        full = sr.lexical(self.idx, "parse source rows", 50, "bm25")
        scoped = sr.lexical(self.idx, "parse source rows", 50, "bm25", scope={"scripts/b.py"})
        self.assertTrue(scoped.hits)
        self.assertEqual({h.rec.path for h in scoped.hits}, {"scripts/b.py"})
        scores = {h.rec.key: h.score for h in full.hits}
        for h in scoped.hits:
            self.assertEqual(h.score, scores[h.rec.key])

    def test_empty_scope_and_default(self) -> None:
        self.assertEqual(sr.lexical(self.idx, "parse", 5, "bm25", scope=set()).hits, [])
        self.assertEqual(
            [h.rec.key for h in sr.lexical(self.idx, "parse", 5, "bm25").hits],
            [h.rec.key for h in sr.lexical(self.idx, "parse", 5, "bm25", scope=None).hits],
        )


class ExpandTest(SearchBase):
    QUERY = {"text": "parse source", "gate": "", "files": []}
    NEAR = "scripts/a.py::parse"

    def setUp(self) -> None:
        super().setUp()
        patch = mock.patch.object(pack, "MAX_HITS", 2)  # hit chính: c.py::parse_blocks, b.py::parse
        patch.start()
        self.addCleanup(patch.stop)

    def run_pack(
        self, expand: pack.Expander | None, policy: str = "interleave", budget: int = 8000
    ) -> dict[str, object]:
        head = {"sha": "x", "dirty": False, "digest": self.idx.digest}
        return pack.pack_index(
            self.idx, lambda rel: bk.read_source(self.root, rel), self.QUERY, budget, head, True, "bm25", expand, policy
        )

    def items(self, doc: dict[str, object]) -> list[dict[str, str]]:
        blocks = doc["blocks"]
        assert isinstance(blocks, list)
        return blocks

    def keys(self, doc: dict[str, object]) -> list[str]:
        return [f"{b['path']}::{b['symbol']}" for b in self.items(doc)]

    def test_off_or_empty_is_identity(self) -> None:
        base = self.run_pack(None)
        self.assertEqual(self.keys(base), ["tools/c.py::parse_blocks", "scripts/b.py::parse"])
        self.assertEqual(self.run_pack(lambda seeds: {}), base)

    def test_neighbour_blocks_join_with_reason(self) -> None:
        seen: list[list[str]] = []

        def expand(seeds: Sequence[str]) -> dict[str, str]:
            seen.append(list(seeds))
            return {"scripts/a.py": "đổi cùng tools/c.py trong 3 commit trước đó"}

        doc = self.run_pack(expand)
        self.assertEqual(self.keys(doc), ["tools/c.py::parse_blocks", self.NEAR, "scripts/b.py::parse"])
        item = next(b for b in self.items(doc) if b["path"] == "scripts/a.py")
        self.assertTrue(item["reason"].startswith("đổi cùng tools/c.py trong 3 commit trước đó; lexical:"))
        self.assertEqual(seen, [["tools/c.py", "scripts/b.py"]])

    def test_policy_changes_position(self) -> None:
        def expand(seeds: Sequence[str]) -> dict[str, str]:
            return {"scripts/a.py": "lân cận"}

        keys = {p: self.keys(self.run_pack(expand, p)) for p in gr.POLICIES}
        self.assertEqual(keys["append"], ["tools/c.py::parse_blocks", "scripts/b.py::parse", self.NEAR])
        self.assertEqual(keys["interleave"], ["tools/c.py::parse_blocks", self.NEAR, "scripts/b.py::parse"])

    def test_no_duplicate_when_neighbour_is_already_a_hit(self) -> None:
        keys = self.keys(self.run_pack(lambda seeds: {"scripts/b.py": "lân cận", "scripts/a.py": "lân cận"}))
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn(self.NEAR, keys)

    def test_budget_invariant_with_expand(self) -> None:
        for budget in (256, 400, 600, 1500, 8000):
            doc = self.run_pack(lambda seeds: {"scripts/a.py": "lân cận"}, budget=budget)
            budget_doc = doc["budget"]
            assert isinstance(budget_doc, dict)
            self.assertLessEqual(pack.tokens(doc), budget_doc["used"])
            self.assertLessEqual(budget_doc["used"], budget)

    def test_neighbour_without_lexical_match_adds_nothing(self) -> None:
        base = self.run_pack(None)
        self.assertEqual(self.run_pack(lambda seeds: {"tools/filler.py": "lân cận"}), base)


if __name__ == "__main__":
    unittest.main()
