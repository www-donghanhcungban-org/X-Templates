"""T-5513 (XCE P0): trích block nguồn Python từ worktree — `scripts/xt_context/blocks.py`.
Kiểm: khoảng byte/dòng round-trip (Unicode, CRLF, BOM, decorator nhiều dòng, async, lớp lồng, tệp không xuống dòng cuối),
sha256 đúng đoạn nguồn, skeleton; tệp bị loại (binary, CR đơn lẻ, không UTF-8, lỗi cú pháp, quá lớn, FIFO, symlink tệp và
symlink thư mục cha ra ngoài gốc, tên nhạy cảm, đường dẫn không sạch) không có block và không rò đường dẫn tuyệt đối;
mã thật của repo cho khoảng byte/dòng nhất quán."""

from __future__ import annotations

import ast
import os
import re
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_context import blocks as bk

SAMPLE = '''\
import functools


@functools.cache
@functools.lru_cache(
    maxsize=2,
)
def deco(x):
    return x


async def coro():
    return "ý nghĩa"


class Outer:
    """Lớp."""

    VALUE = 1

    @staticmethod
    def method(a):
        def inner():
            return a

        return inner

    class Inner:
        async def go(self):
            return 1


def last():
    return 2'''


def lines_of(data: bytes) -> list[bytes]:
    return re.findall(rb"[^\n]*\n|[^\n]+", data)


class Tree(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve() / "repo"
        (self.root / "pkg").mkdir(parents=True)
        self.outside = Path(self._tmp.name).resolve() / "outside"
        self.outside.mkdir()

    def put(self, rel: str, data: bytes) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


class ParseTest(unittest.TestCase):
    def blocks(self, data: bytes) -> dict[str, bk.Block]:
        return {b.symbol: b for b in bk.parse_blocks("a.py", data)}

    def test_symbols_kinds_and_nesting(self) -> None:
        b = self.blocks(SAMPLE.encode())
        self.assertEqual(list(b), ["deco", "coro", "Outer", "Outer.method", "Outer.Inner", "Outer.Inner.go", "last"])
        self.assertEqual(
            {k: v.kind for k, v in b.items()},
            {
                "deco": "def",
                "coro": "async",
                "Outer": "class",
                "Outer.method": "def",
                "Outer.Inner": "class",
                "Outer.Inner.go": "async",
                "last": "def",
            },
        )
        self.assertNotIn("Outer.method.inner", b)
        self.assertEqual(b["Outer.method"].key, "a.py::Outer.method")

    def test_ident_is_path_and_start_so_property_pairs_stay_distinct(self) -> None:
        data = b"class C:\n    @property\n    def v(self):\n        return 1\n\n    @v.setter\n    def v(self, x):\n        pass\n"
        getter, setter = (b for b in bk.parse_blocks("a.py", data) if b.symbol == "C.v")
        self.assertEqual(getter.key, setter.key)
        self.assertNotEqual(getter.ident, setter.ident)
        self.assertEqual((getter.ident, setter.ident), (("a.py", getter.start), ("a.py", setter.start)))

    def test_round_trip_byte_and_line_ranges(self) -> None:
        for data in (SAMPLE.encode(), SAMPLE.replace("\n", "\r\n").encode(), b"\xef\xbb\xbf" + SAMPLE.encode()):
            ls = lines_of(data)
            for blk in bk.parse_blocks("a.py", data):
                self.assertEqual(b"".join(ls[blk.line0 - 1 : blk.line1]), bk.block_bytes(data, blk), blk.symbol)
                self.assertEqual(blk.start, sum(map(len, ls[: blk.line0 - 1])))
                self.assertEqual(blk.end, sum(map(len, ls[: blk.line1])))
                self.assertLessEqual(blk.start, blk.head)
                self.assertLessEqual(blk.head, blk.end)

    def test_decorators_belong_to_block_and_skeleton_stops_at_keyword_line(self) -> None:
        data = SAMPLE.encode()
        deco = self.blocks(data)["deco"]
        self.assertEqual((deco.line0, deco.line, deco.line1), (4, 8, 9))
        self.assertTrue(bk.block_bytes(data, deco).startswith(b"@functools.cache\n@functools.lru_cache("))
        self.assertEqual(bk.skeleton_bytes(data, deco).splitlines()[-1], b"def deco(x):")
        self.assertEqual(bk.block_sha(data, deco), bk.sha256_of(bk.block_bytes(data, deco)))

    def test_unicode_crlf_bom_and_missing_final_newline(self) -> None:
        data = "\ufeffdef f():\r\n    return 'ý'\r\n\r\ndef g():\r\n    return 'ế'".encode()
        b = self.blocks(data)
        self.assertEqual(b["f"].start, 0)
        self.assertEqual(
            bk.block_bytes(data, b["f"]), b"\xef\xbb\xbfdef f():\r\n    return '" + "ý".encode() + b"'\r\n"
        )
        self.assertEqual(b["g"].end, len(data))
        self.assertEqual(bk.block_bytes(data, b["g"]).decode(), "def g():\r\n    return 'ế'")

    def test_unparsable_and_empty(self) -> None:
        self.assertEqual(bk.parse_blocks("e.py", b""), [])
        self.assertEqual(bk.parse_blocks("e.py", b"x = 1\n"), [])
        self.assertEqual(bk.parse_blocks("e.py", b"def (:\n"), [])
        self.assertEqual(bk.parse_blocks("e.py", b"x = 1\0"), [])

    def test_source_ok_and_line_ends(self) -> None:
        for bad in (b"a\0b", b"a\rb", b"\xff\xfe"):
            self.assertFalse(bk.source_ok(bad))
        self.assertTrue(bk.source_ok("a\r\nb ý".encode()))
        self.assertEqual(bk.line_ends(b""), [0])
        self.assertEqual(bk.line_ends(b"a\nb"), [2, 3])
        self.assertEqual(bk.line_ends(b"a\n"), [2])


class PathRules(unittest.TestCase):
    def test_sensitive_checks_every_component(self) -> None:
        for rel in ("scripts/secret_store.py", "a/credentials/x.py", "passwords.py", ".env.py", "k.key", "x/.pem"):
            self.assertTrue(bk.sensitive(rel), rel)
        for rel in ("scripts/xt.py", "tests/test_x.py", "envelope.py"):
            self.assertFalse(bk.sensitive(rel), rel)

    def test_safe_rel(self) -> None:
        for good in ("a.py", "scripts/xt_context/blocks.py"):
            self.assertTrue(bk.safe_rel(good), good)
        for bad in ("", "/etc/x.py", "../x.py", "a/../x.py", "a//b.py", "./a.py", "a\\b.py", "a\0.py", "a.txt", "a/"):
            self.assertFalse(bk.safe_rel(bad), repr(bad))


class ReadTest(Tree):
    def test_reads_regular_python_file(self) -> None:
        self.put("pkg/m.py", SAMPLE.encode())
        got = bk.file_blocks(self.root, "pkg/m.py")
        assert got is not None
        data, blocks = got
        self.assertEqual(data, SAMPLE.encode())
        self.assertEqual(blocks[0].path, "pkg/m.py")
        self.assertEqual(len(blocks), 7)

    def test_valid_file_without_definitions_gives_empty_list(self) -> None:
        self.put("pkg/c.py", b"X = 1\n")
        self.assertEqual(bk.file_blocks(self.root, "pkg/c.py"), (b"X = 1\n", []))

    def test_rejected_content_has_no_blocks(self) -> None:
        cases = {
            "pkg/bin.py": b"def f():\n    return 1\n\0",
            "pkg/cr.py": b"def f():\r    return 1\r",
            "pkg/latin.py": b"def f():\n    return '\xe9'\n",
            "pkg/broken.py": b"def (:\n",
        }
        for rel, data in cases.items():
            self.put(rel, data)
            self.assertIsNone(bk.file_blocks(self.root, rel), rel)

    def test_missing_and_directory_and_unsafe_paths(self) -> None:
        (self.root / "pkg" / "d.py").mkdir()
        for rel in ("pkg/none.py", "pkg/d.py", "../outside/x.py", "/abs.py", "pkg/note.txt", "pkg/secret_x.py"):
            self.assertIsNone(bk.read_source(self.root, rel), rel)
        self.put("pkg/secret_x.py", b"def f():\n    return 1\n")
        self.put("pkg/.env.py", b"def f():\n    return 1\n")
        self.assertIsNone(bk.read_source(self.root, "pkg/secret_x.py"))
        self.assertIsNone(bk.read_source(self.root, "pkg/.env.py"))

    def test_symlink_file_and_parent_directory_are_refused(self) -> None:
        (self.outside / "x.py").write_bytes(b"def leak():\n    return 1\n")
        os.symlink(self.outside / "x.py", self.root / "pkg" / "link.py")
        os.symlink(self.outside, self.root / "linkdir")
        self.put("pkg/real.py", b"def ok():\n    return 1\n")
        os.symlink(self.root / "pkg" / "real.py", self.root / "pkg" / "inside.py")
        for rel in ("pkg/link.py", "linkdir/x.py", "pkg/inside.py"):
            self.assertIsNone(bk.file_blocks(self.root, rel), rel)
        self.assertIsNotNone(bk.file_blocks(self.root, "pkg/real.py"))

    def test_parent_swapped_for_symlink_between_check_and_open_is_refused(self) -> None:
        """TOCTOU: ngay trước lần mở đầu tiên, thư mục cha bị thay bằng symlink ra ngoài; không được đọc tệp ngoài gốc."""
        self.put("pkg/m.py", b"def mine():\n    return 1\n")
        (self.outside / "m.py").write_bytes(b"def leak():\n    return 2\n")
        real_open = os.open
        swapped: list[bool] = []

        def swap_then_open(*args: Any, **kwargs: Any) -> int:
            if not swapped:
                swapped.append(True)
                os.rename(self.root / "pkg", self.root / "pkg_real")
                os.symlink(self.outside, self.root / "pkg")
            return real_open(*args, **kwargs)

        with mock.patch.object(bk.os, "open", side_effect=swap_then_open):
            self.assertIsNone(bk.read_source(self.root, "pkg/m.py"))
        self.assertTrue(swapped)

    def test_symlinked_root_itself_is_followed_but_components_are_not(self) -> None:
        self.put("pkg/m.py", b"X = 1\n")
        alias = self.root.parent / "alias"
        os.symlink(self.root, alias)
        self.assertEqual(bk.read_source(alias, "pkg/m.py"), b"X = 1\n")

    @unittest.skipUnless(hasattr(os, "O_PATH") and hasattr(os, "geteuid"), "cần O_PATH (Linux)")
    def test_traverse_only_directory_is_readable(self) -> None:
        """AUD-HAR-1050: thư mục giữa đường chỉ có quyền x (0o311) vẫn đi qua được như `open()` thường."""
        if os.geteuid() == 0:
            self.skipTest("root bỏ qua quyền thư mục")
        self.put("pkg/m.py", b"X = 1\n")
        (self.root / "pkg").chmod(0o311)
        self.addCleanup((self.root / "pkg").chmod, 0o755)
        self.assertEqual((self.root / "pkg" / "m.py").read_bytes(), b"X = 1\n")
        self.assertEqual(bk.read_source(self.root, "pkg/m.py"), b"X = 1\n")
        with mock.patch.object(bk, "DIR_FLAGS", os.O_RDONLY | os.O_DIRECTORY):
            self.assertIsNone(bk.read_source(self.root, "pkg/m.py"))  # cách cũ đòi quyền đọc thư mục

    def test_platform_without_dir_fd_refuses_instead_of_falling_back(self) -> None:
        self.put("pkg/m.py", b"X = 1\n")
        with mock.patch.object(bk, "DIR_FD_OK", False):
            self.assertIsNone(bk.read_source(self.root, "pkg/m.py"))

    def test_fifo_does_not_block_and_is_refused(self) -> None:
        os.mkfifo(self.root / "pkg" / "pipe.py")
        self.assertIsNone(bk.read_source(self.root, "pkg/pipe.py"))

    def test_size_cap_is_exclusive_of_limit(self) -> None:
        body = b"def f():\n    return 1\n"
        self.put("pkg/fit.py", body)
        with mock.patch.object(bk, "MAX_BYTES", len(body)):
            self.assertEqual(bk.read_source(self.root, "pkg/fit.py"), body)
        with mock.patch.object(bk, "MAX_BYTES", len(body) - 1):
            self.assertIsNone(bk.read_source(self.root, "pkg/fit.py"))

    def test_large_file_is_read_in_chunks(self) -> None:
        body = b"X = 1\n" * 40000
        self.put("pkg/big.py", body)
        self.assertEqual(bk.read_source(self.root, "pkg/big.py"), body)

    def test_os_errors_return_none(self) -> None:
        self.put("pkg/m.py", b"X = 1\n")
        with mock.patch.object(bk.os, "open", side_effect=PermissionError):
            self.assertIsNone(bk.read_source(self.root, "pkg/m.py"))
        with mock.patch.object(bk.os, "read", side_effect=OSError):
            self.assertIsNone(bk.read_source(self.root, "pkg/m.py"))

    def test_no_absolute_path_in_results(self) -> None:
        self.put("pkg/m.py", SAMPLE.encode())
        got = bk.file_blocks(self.root, "pkg/m.py")
        assert got is not None
        self.assertNotIn(str(self.root), repr([(b.path, b.symbol, b.key) for b in got[1]]))


class RealRepoTest(unittest.TestCase):
    def test_top_level_blocks_of_framework_scripts_are_self_consistent(self) -> None:
        checked = 0
        for path in sorted((ROOT / "scripts").glob("*.py")) + sorted((ROOT / "scripts" / "xt_context").glob("*.py")):
            rel = path.relative_to(ROOT).as_posix()
            got = bk.file_blocks(ROOT, rel)
            assert got is not None, rel
            data, blocks = got
            ls = lines_of(data)
            for blk in blocks:
                chunk = bk.block_bytes(data, blk)
                self.assertEqual(b"".join(ls[blk.line0 - 1 : blk.line1]), chunk, f"{rel}::{blk.symbol}")
                if "." not in blk.symbol:
                    ast.parse(textwrap.dedent(chunk.decode()))
                checked += 1
        self.assertGreater(checked, 500)


if __name__ == "__main__":
    unittest.main()
