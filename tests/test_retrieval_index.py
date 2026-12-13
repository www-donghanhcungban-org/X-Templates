"""T-5514 (XCE P0): index block theo worktree, tra exact symbol và lexical (BM25 qua FTS5 hoặc stdlib).
Kiểm: token ID và tên ghép; dựng nguội, làm mới ấm theo băm nội dung, sửa dở, tệp xoá/đổi tên, cùng kích thước cùng mtime nhưng
khác nội dung; tệp bị loại không để lại metadata; trùng tên giữa mô-đun; hai backend cho cùng điểm và thứ tự; hoà điểm xếp
theo đường dẫn rồi dòng; không có FTS5 thì dự phòng stdlib; truy vấn rỗng; index rỗng; kết quả không lộ đường dẫn tuyệt đối."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_context import index as ix
from xt_context import search as sr
from xt_context import tokens as tk

ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_CONFIG_NOSYSTEM": "1"}

A_PY = '''\
def parse(text):
    """Phân tích văn bản thành token."""
    return text.split()


def helper_alpha(x):
    return x + 1


class Outer:
    def method(self, a):
        return a

    class Inner:
        def go(self):
            return 1
'''
B_PY = """\
def parse(data):
    return data


def render_report(rows):
    return [str(r) for r in rows]


def unrelated_one():
    return "một"
"""
C_PY = "def parse_blocks(source):\n    return list(source)\n\n\ndef count_files(root):\n    return len(root)\n"
FILLER = "".join(f"def filler_{i}(value):\n    return value + {i}\n\n\n" for i in range(12))


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env=ENV)


class Repo(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name).resolve()
        self.root = self.base / "repo"
        self.root.mkdir()

    def put(self, rel: str, text: str | bytes) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode() if isinstance(text, str) else text)

    def init_git(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")

    def fixture(self) -> None:
        self.put("scripts/a.py", A_PY)
        self.put("scripts/b.py", B_PY)
        self.put("tools/c.py", C_PY)
        self.put("tools/filler.py", FILLER)


class TokenTest(unittest.TestCase):
    def test_compound_and_parts(self) -> None:
        self.assertEqual(tk.terms("parse_blocks"), ["parse", "blocks", "parseblocks"])
        self.assertEqual(tk.terms("HTTPServer"), ["http", "server", "httpserver"])
        self.assertEqual(tk.terms("BASE-GATE-003"), ["base", "gate", "003", "basegate003"])
        self.assertEqual(tk.terms("T-5514"), ["5514", "t5514"])
        self.assertEqual(tk.terms("Outer.method"), ["outer", "method", "outermethod"])
        self.assertEqual(tk.terms("loop2"), ["loop", "loop2"])

    def test_stop_short_and_non_ascii_are_dropped(self) -> None:
        self.assertEqual(tk.terms("self return x None ý"), [])
        self.assertEqual(tk.terms(""), [])

    def test_only_ascii_alnum_tokens(self) -> None:
        for t in tk.terms("Tên_hàm-Tiếng.Việt parseBlocks"):
            self.assertRegex(t, r"^[a-z0-9]+$")

    def test_query_terms_dedupe_order_and_limit(self) -> None:
        self.assertEqual(tk.query_terms("parse parse blocks"), ["parse", "blocks"])
        self.assertEqual(len(tk.query_terms(" ".join(f"word{i}x" for i in range(60)))), 40)
        self.assertEqual(tk.query_terms("a b c", limit=1), [])
        self.assertEqual(tk.term_counts("parse parse")["parse"], 2)


class IndexTest(Repo):
    def test_git_worktree_cold_build(self) -> None:
        self.fixture()
        self.put("scripts/secret_store.py", "def leak():\n    return 1\n")
        self.put("scripts/broken.py", "def (:\n")
        self.put("scripts/bin.py", b"def f():\n    return 1\n\0")
        self.put(".gitignore", "ignored/\n")
        self.put("ignored/skip.py", "def skipped():\n    return 1\n")
        os.symlink(self.root / "scripts" / "a.py", self.root / "scripts" / "link.py")
        self.init_git()
        self.put("scripts/untracked.py", "def newer():\n    return 1\n")
        idx = ix.build(self.root)
        self.assertEqual(
            sorted(idx.files),
            ["scripts/a.py", "scripts/b.py", "scripts/untracked.py", "tools/c.py", "tools/filler.py"],
        )
        self.assertEqual(idx.stats["rejected"], 4)
        self.assertEqual(idx.stats["parsed"], 5)
        self.assertEqual(idx.stats["files"], 5)
        self.assertEqual(idx.stats["blocks"], len(idx.blocks))
        keys = {b.key for b in idx.blocks}
        self.assertIn("scripts/a.py::Outer.Inner.go", keys)
        self.assertNotIn("scripts/secret_store.py::leak", keys)
        self.assertNotIn("ignored/skip.py::skipped", keys)
        self.assertNotIn(str(self.root), repr(idx.stats) + "".join(sorted(keys)))
        self.assertEqual(ix.build(self.root).digest, idx.digest)

    def test_block_records_carry_ranges_hash_and_field_lengths(self) -> None:
        self.fixture()
        idx = ix.build(self.root)
        rec = next(b for b in idx.blocks if b.key == "scripts/a.py::Outer.method")
        data = (self.root / "scripts/a.py").read_bytes()
        self.assertEqual(data[rec.start : rec.end].decode().splitlines()[0], "    def method(self, a):")
        self.assertEqual(rec.name, "method")
        self.assertEqual(len(rec.sha256), 64)
        self.assertEqual(rec.lengths[0], 3)  # trường symbol: outer, method, outermethod
        self.assertTrue(rec.counts)

    def test_warm_refresh_reuses_unchanged_and_reparses_dirty_edit(self) -> None:
        self.fixture()
        self.init_git()
        cold = ix.build(self.root)
        warm = ix.build(self.root, cold)
        self.assertEqual((warm.stats["reused"], warm.stats.get("parsed", 0)), (4, 0))
        self.assertEqual(warm.digest, cold.digest)
        self.put("scripts/b.py", B_PY + "\n\ndef added():\n    return 1\n")
        edited = ix.build(self.root, warm)
        self.assertEqual((edited.stats["reused"], edited.stats["parsed"]), (3, 1))
        self.assertNotEqual(edited.digest, cold.digest)
        self.assertIn("scripts/b.py::added", {b.key for b in edited.blocks})
        self.assertIs(edited.files["scripts/a.py"], cold.files["scripts/a.py"])

    def test_same_size_same_mtime_different_content_is_detected(self) -> None:
        self.put("m.py", "def f():\n    return 1\n")
        before = ix.build(self.root)
        stat = (self.root / "m.py").stat()
        self.put("m.py", "def f():\n    return 2\n")
        os.utime(self.root / "m.py", ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertEqual((self.root / "m.py").stat().st_size, stat.st_size)
        after = ix.build(self.root, before)
        self.assertEqual(after.stats["parsed"], 1)
        self.assertNotEqual(after.digest, before.digest)
        self.assertNotEqual(after.files["m.py"].blocks[0].sha256, before.files["m.py"].blocks[0].sha256)

    def test_deleted_and_renamed_files(self) -> None:
        self.fixture()
        self.init_git()
        cold = ix.build(self.root)
        (self.root / "scripts/b.py").unlink()  # còn trong git index nhưng đã xoá khỏi đĩa
        gone = ix.build(self.root, cold)
        self.assertNotIn("scripts/b.py", gone.files)
        self.assertEqual((gone.stats["removed"], gone.stats["rejected"]), (1, 1))
        os.rename(self.root / "tools/c.py", self.root / "tools/renamed.py")
        moved = ix.build(self.root, gone)
        self.assertIn("tools/renamed.py", moved.files)
        self.assertNotIn("tools/c.py", moved.files)
        self.assertEqual(moved.files["tools/renamed.py"].sha256, cold.files["tools/c.py"].sha256)
        self.assertEqual({b.name for b in moved.files["tools/renamed.py"].blocks}, {"parse_blocks", "count_files"})
        self.assertNotEqual(moved.digest, gone.digest)

    def test_walk_fallback_without_git_skips_cache_dirs_and_symlinks(self) -> None:
        self.fixture()
        self.put("node_modules/x.py", "def n():\n    return 1\n")
        self.put("scripts/__pycache__/y.py", "def p():\n    return 1\n")
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "o.py").write_text("def o():\n    return 1\n")
        os.symlink(outside, self.root / "linked")
        idx = ix.build(self.root)
        self.assertEqual(sorted(idx.files), ["scripts/a.py", "scripts/b.py", "tools/c.py", "tools/filler.py"])

    def test_git_unavailable_or_failing_falls_back_to_walk(self) -> None:
        self.fixture()
        with mock.patch.object(ix.subprocess, "run", side_effect=OSError):
            self.assertEqual(len(ix.list_files(self.root)), 4)
        with mock.patch.object(ix.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 1)):
            self.assertEqual(len(ix.list_files(self.root)), 4)
        self.assertEqual(len(ix.list_files(self.root)), 4)  # thư mục không phải repo: git thoát khác 0

    def test_file_cap_and_foreign_previous(self) -> None:
        self.fixture()
        with mock.patch.object(ix, "MAX_FILES", 2):
            idx = ix.build(self.root)
        self.assertEqual((idx.stats["files"], idx.stats["over_cap"]), (2, 2))
        other = self.base / "other"
        other.mkdir()
        (other / "scripts").mkdir()
        (other / "scripts" / "a.py").write_text(A_PY)
        again = ix.build(other, idx)
        self.assertEqual(again.stats["parsed"], 1)
        self.assertNotIn("reused", again.stats)

    def test_custom_lister_and_empty_root(self) -> None:
        self.fixture()
        idx = ix.build(self.root, lister=lambda _root: ["scripts/a.py", "../escape.py", "nope.py"])
        self.assertEqual(sorted(idx.files), ["scripts/a.py"])
        self.assertEqual(idx.stats["rejected"], 2)
        empty = ix.build(self.base / "repo" / "tools" / "none")
        self.assertEqual((empty.files, empty.blocks), ({}, []))


class SearchBase(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.fixture()
        self.idx = ix.build(self.root)


class ExactTest(SearchBase):
    def keys(self, query: str) -> list[str]:
        return [h.rec.key for h in sr.exact(self.idx, query).hits]

    def test_key_symbol_and_suffix(self) -> None:
        self.assertEqual(self.keys("scripts/a.py::Outer.method"), ["scripts/a.py::Outer.method"])
        self.assertEqual(self.keys("Outer.Inner.go"), ["scripts/a.py::Outer.Inner.go"])
        self.assertEqual(self.keys("Inner.go"), ["scripts/a.py::Outer.Inner.go"])
        self.assertEqual(self.keys("go"), ["scripts/a.py::Outer.Inner.go"])
        self.assertEqual(self.keys("method"), ["scripts/a.py::Outer.method"])

    def test_name_collision_across_modules_is_ordered_and_flagged(self) -> None:
        res = sr.exact(self.idx, "parse")
        self.assertEqual([h.rec.key for h in res.hits], ["scripts/a.py::parse", "scripts/b.py::parse"])
        self.assertTrue(res.ambiguous)
        self.assertEqual([h.rank for h in res.hits], [1, 2])
        self.assertEqual(res.backend, "exact")
        self.assertIn("2 định nghĩa", res.reason)

    def test_class_order_symbol_before_suffix(self) -> None:
        self.put("scripts/z.py", "class Box:\n    def parse(self):\n        return 1\n")
        idx = ix.build(self.root)
        got = [(h.rec.key, h.reason) for h in sr.exact(idx, "parse").hits]
        self.assertEqual([k for k, _ in got], ["scripts/a.py::parse", "scripts/b.py::parse", "scripts/z.py::Box.parse"])
        self.assertEqual([r for _, r in got][-1], "khớp chính xác (suffix)")
        self.assertEqual([r for _, r in got][0], "khớp chính xác (symbol)")

    def test_unknown_and_case_sensitive(self) -> None:
        res = sr.exact(self.idx, "Parse")
        self.assertEqual((res.hits, res.ambiguous), ([], False))
        self.assertEqual(res.reason, "không có định nghĩa trùng tên")
        self.assertFalse(sr.exact(self.idx, "arse").hits)
        self.assertFalse(sr.exact(self.idx, "").hits)


class LexicalTest(SearchBase):
    def test_both_backends_give_same_scores_and_order(self) -> None:
        for query in ("parse blocks source", "helper alpha", "render report rows", "outer method inner go"):
            a = sr.lexical(self.idx, query, 50, "fts5")
            b = sr.lexical(self.idx, query, 50, "bm25")
            self.assertEqual((a.backend, b.backend), ("fts5", "bm25"), query)
            self.assertEqual([h.rec.key for h in a.hits], [h.rec.key for h in b.hits], query)
            for x, y in zip(a.hits, b.hits, strict=True):
                self.assertAlmostEqual(x.score, y.score, places=9)
            self.assertTrue(a.hits)

    def test_symbol_match_outranks_body_match_and_reason_names_fields(self) -> None:
        res = sr.lexical(self.idx, "render_report", 5)
        self.assertEqual(res.hits[0].rec.key, "scripts/b.py::render_report")
        self.assertEqual(res.hits[0].rank, 1)
        self.assertIn("symbol:render", res.hits[0].reason)
        self.assertIn("symbol:renderreport", res.hits[0].reason)

    def test_compound_name_matches_parts(self) -> None:
        keys = [h.rec.key for h in sr.lexical(self.idx, "parse blocks", 3).hits]
        self.assertEqual(keys[0], "tools/c.py::parse_blocks")

    def test_ties_break_by_path_then_line(self) -> None:
        self.put("pkg/one.py", "def twin(x):\n    return x\n\n\ndef twin2(x):\n    return x\n")
        self.put("pkg/two.py", "def twin(x):\n    return x\n")
        idx = ix.build(self.root)
        for be in ("fts5", "bm25"):
            keys = [h.rec.key for h in sr.lexical(idx, "twin", 10, be).hits]
            self.assertEqual(keys[:2], ["pkg/one.py::twin", "pkg/two.py::twin"], be)

    def test_limit_and_auto_backend_reason(self) -> None:
        res = sr.lexical(self.idx, "parse value rows data", 2)
        self.assertEqual(len(res.hits), 2)
        self.assertEqual((res.backend, res.reason), ("fts5", "FTS5 khả dụng"))
        self.assertTrue(sr.fts5_available())

    def test_explicit_bm25(self) -> None:
        res = sr.lexical(self.idx, "parse", 3, "bm25")
        self.assertEqual((res.backend, res.reason), ("bm25", "BM25 stdlib theo yêu cầu"))

    def test_no_fts5_falls_back_to_stdlib_bm25(self) -> None:
        with mock.patch.object(sr, "FTS_TABLE", "create virtual table d using no_such_module(a)"):
            self.assertFalse(sr.fts5_available())
            res = sr.lexical(self.idx, "render report", 3)
        self.assertEqual(res.backend, "bm25")
        self.assertEqual(res.reason, "SQLite không có FTS5: dùng BM25 stdlib")
        self.assertEqual(res.hits[0].rec.key, "scripts/b.py::render_report")

    def test_sqlite_connect_failure_means_unavailable(self) -> None:
        with mock.patch.object(sr.sqlite3, "connect", side_effect=sqlite3.OperationalError("x")):
            self.assertFalse(sr.fts5_available())

    def test_empty_query_and_empty_index(self) -> None:
        res = sr.lexical(self.idx, "the and self ý")
        self.assertEqual((res.backend, res.hits), ("none", []))
        empty = ix.build(self.base / "nothing")
        res = sr.lexical(empty, "parse")
        self.assertEqual((res.backend, res.reason), ("none", "index không có block nào"))

    def test_term_in_every_block_gets_floor_idf(self) -> None:
        self.assertEqual(sr.idf(1, 1), sr.EPS)
        self.assertGreater(sr.idf(10, 1), 0)

    def test_results_do_not_leak_absolute_paths(self) -> None:
        res = sr.lexical(self.idx, "parse blocks", 10)
        text = repr([(h.rec.key, h.reason) for h in res.hits])
        self.assertNotIn(str(self.root), text)


class SearchTest(SearchBase):
    def test_identifiers_pick_code_like_names(self) -> None:
        text = (
            "Sửa `alpha` và `beta gamma` trong parse_blocks, Outer.method, BlockRec; xem scripts/a.py::Outer.go. Thôi."
        )
        self.assertEqual(
            sr.identifiers(text),
            ["alpha", "beta", "gamma", "parse_blocks", "Outer.method", "BlockRec", "scripts/a.py::Outer.go"],
        )
        self.assertEqual(sr.identifiers("chỉ chữ thường bình thường"), [])

    def test_search_puts_exact_first_without_duplicates(self) -> None:
        res = sr.search(self.idx, "parse blocks source", symbols=["parse_blocks", "missing_name", "parse"], limit=10)
        keys = [h.rec.key for h in res.hits]
        self.assertEqual(keys[:3], ["tools/c.py::parse_blocks", "scripts/a.py::parse", "scripts/b.py::parse"])
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual([h.rank for h in res.hits], list(range(1, len(keys) + 1)))
        self.assertTrue(res.ambiguous)
        self.assertEqual(res.backend, "exact+fts5")
        self.assertTrue(res.reason.startswith("3 exact; "))

    def test_search_limit_and_bm25_backend_name(self) -> None:
        res = sr.search(self.idx, "parse", symbols=[], limit=2, backend="bm25")
        self.assertEqual((len(res.hits), res.backend, res.ambiguous), (2, "exact+bm25", False))
        none = sr.search(self.idx, "the", symbols=["Outer"], limit=5)
        self.assertEqual([h.rec.key for h in none.hits], ["scripts/a.py::Outer"])
        self.assertEqual(none.backend, "exact+none")


if __name__ == "__main__":
    unittest.main()
