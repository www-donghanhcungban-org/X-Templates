"""T-5625: trần `pr rethink` (ADR-0061) — vị từ hết trần dùng chung cho `pr next`, `pr rethink` (ngoài và trong khoá),
`pr debt` (AUD-CODE-033); thông báo hết trần nêu nguồn trần thực dùng khi nhánh đích chặt hơn cây (AUD-HAR-176)."""

from __future__ import annotations

import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_rethink

TREE = "xt.yaml max_rethink"


class ExhaustedTest(unittest.TestCase):
    def test_boundary_table(self) -> None:
        """cap 0 = không trần; cap = số lần đã dùng là HẾT (đảo `<=` thành `<` thì đỏ); PR cắt bản miễn."""
        for cap, used, release, want in (
            (0, 0, False, False),
            (0, 9, False, False),
            (1, 0, False, False),
            (1, 1, False, True),
            (3, 3, None, True),
            (2, 1, False, False),
            (1, 2, False, True),
            (1, 1, True, False),
            (1, 5, {"x": 1}, False),
        ):
            with self.subTest(cap=cap, used=used, release=release):
                self.assertIs(xt_rethink.exhausted(cap, used, release), want)
        self.assertTrue(xt_rethink.exhausted(1, 1))  # mặc định: không phải PR cắt bản

    def test_every_caller_uses_shared_predicate(self) -> None:
        """`pr next` (sổ gộp) và lần ghi trong khoá (sổ cục bộ) cùng gọi một vị từ — không còn bản chép."""
        rec = {"reviews": [], "rethinks": [{"at": "x"}, "rác"]}
        with unittest.mock.patch.object(xt_rethink, "exhausted", wraps=xt_rethink.exhausted) as spy:
            xt.pr_next({"pr": "7", "head": "a" * 40, "release": True}, False, rec, 1)
            spy.assert_called_with(1, 1, True)
            full: list[int] = []
            self.assertIsNone(xt_rethink.append({"decision": "D-002"}, 1, full)(rec))
            spy.assert_called_with(1, 1)
        self.assertEqual(full, [1])
        grown = xt_rethink.append({"decision": "D-002"}, 2, [])(rec)
        self.assertEqual(grown and grown["rethinks"], [{"at": "x"}, {"decision": "D-002"}])  # bỏ phần tử hỏng
        self.assertEqual(xt_rethink.append({"d": 1}, 1, [])({"rethinks": "hỏng"}), {"rethinks": [{"d": 1}]})


class LimitSourceTest(unittest.TestCase):
    def test_source_named_when_base_branch_is_stricter(self) -> None:
        for work, committed, found, want in (
            (3, 1, True, (1, "max_rethink ở origin/dev là 1 < cây làm việc 3 — dùng 1")),
            (0, 2, True, (2, "max_rethink ở origin/dev là 2 < cây làm việc 0 (không trần) — dùng 2")),
            (3, 1, False, (1, "origin/dev không khai max_rethink hợp lệ (mặc định 1) < cây làm việc 3 — dùng 1")),
            (1, 3, True, (1, TREE)),
            (2, 2, True, (2, TREE)),
            (2, 0, True, (2, TREE)),
            (0, 0, True, (0, TREE)),
        ):
            with self.subTest(work=work, committed=committed, found=found):
                self.assertEqual(tuple(xt_rethink.limit(work, committed, "dev", found)), want)

    def test_error_names_source(self) -> None:
        lim = xt_rethink.limit(3, 1, "main", True)
        self.assertEqual(
            xt_rethink.cap_error("7", 1, lim),
            "✗ PR #7 đã dùng 1/1 lần `pr rethink` (max_rethink ở origin/main là 1 < cây làm việc 3 — dùng 1, ADR-0061)"
            " — tách PR nhỏ hơn hoặc đóng, ghi sổ phần đã học; không mở thêm lượt",
        )

    def test_pr_limit_reads_tree_and_base_branch(self) -> None:
        for committed, want in (
            ({"max_rethink": "1"}, (1, "max_rethink ở origin/dev là 1 < cây làm việc 3 — dùng 1")),
            (
                {"max_rethink": "x"},
                (1, "origin/dev không khai max_rethink hợp lệ (mặc định 1) < cây làm việc 3 — dùng 1"),
            ),
            ({"max_rethink": "5"}, (3, TREE)),
        ):
            with (
                self.subTest(committed=committed),
                unittest.mock.patch.object(xt, "_xt_keys", return_value={"max_rethink": "3"}),
                unittest.mock.patch.object(xt, "_pr_policy_ref", return_value="abc") as ref,
                unittest.mock.patch.object(xt, "_committed_xt_keys", return_value=committed) as ck,
            ):
                self.assertEqual(tuple(xt.pr_rethink_limit(Path("."), {"baseRefName": "dev"})), want)
                self.assertEqual(xt.pr_rethink_cap(Path("."), {"baseRefName": "dev"}), want[0])
                ref.assert_called_with(Path("."), "dev")
                ck.assert_called_with(Path("."), "abc")
        with (
            unittest.mock.patch.object(xt, "_xt_keys", return_value={}),
            unittest.mock.patch.object(xt, "_pr_policy_ref", return_value=None) as ref,
            unittest.mock.patch.object(xt, "_committed_xt_keys", return_value={}),
        ):
            self.assertEqual(tuple(xt.pr_rethink_limit(Path("."), {})), (1, TREE))  # thiếu nhánh đích → main
            ref.assert_called_with(Path("."), "main")


if __name__ == "__main__":
    unittest.main()
