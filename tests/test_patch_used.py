"""`patch_used` (tests/patch_used.py): vá đúng chỗ thì như `mock.patch.object`, vá nhầm tên thì đỏ ngay."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/patch_used.py
from patch_used import PatchTargetError, patch_used

SOURCE = """\
import subprocess
from os.path import join

LIMIT = 1
AT_DEFINITION = 2
AT_CLASS = 3
UNUSED = 4


def limit():
    return LIMIT


def nested():
    return (lambda: [hidden for _ in (0,)])()


def hidden():
    return "thật"


def default(value=AT_DEFINITION):
    return value


class Holder:
    copied = AT_CLASS

    def run(self):
        return subprocess.run


def tên_việt():
    return TÊN


TÊN = "gốc"
"""


class PatchUsedTest(unittest.TestCase):
    def setUp(self) -> None:
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "mẫu dưới kiểm.py"
        path.write_text(SOURCE, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("patch_used_sample", path)
        assert spec is not None and spec.loader is not None
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_patches_name_read_by_a_function_and_restores(self) -> None:
        with patch_used(self.m, "LIMIT", 9):
            self.assertEqual(self.m.limit(), 9)
        self.assertEqual(self.m.limit(), 1)

    def test_mock_arguments_pass_through(self) -> None:
        with patch_used(self.m, "hidden", side_effect=OSError("x")) as fake, self.assertRaises(OSError):
            self.m.hidden()  # `hidden` được đọc trong lambda/comprehension lồng của `nested`
        fake.assert_called_once_with()

    def test_method_read_and_non_ascii_name(self) -> None:
        with patch_used(self.m.subprocess, "run", None, user=self.m):
            self.assertIsNone(self.m.Holder().run())
        self.assertIs(self.m.Holder().run(), subprocess.run)
        with patch_used(self.m, "TÊN", "mới"):
            self.assertEqual(self.m.tên_việt(), "mới")

    def test_missing_name(self) -> None:
        with self.assertRaisesRegex(PatchTargetError, "không có 'LIMITT'"):
            patch_used(self.m, "LIMITT", 9)
        with self.assertRaisesRegex(PatchTargetError, "không có ''"):
            patch_used(self.m, "", 9)

    def test_name_no_function_reads(self) -> None:
        # chỉ đọc lúc nạp (mặc định tham số, thân lớp), không đọc, hay bản nhập lại không ai gọi: vá là vô nghĩa
        for name in ("UNUSED", "AT_DEFINITION", "AT_CLASS", "join", "Holder"):
            with self.subTest(name=name), self.assertRaisesRegex(PatchTargetError, f"đọc '{name}'"):
                patch_used(self.m, name, 0)

    def test_attribute_of_other_module_not_read(self) -> None:
        with self.assertRaisesRegex(PatchTargetError, "đọc 'call'"):
            patch_used(self.m.subprocess, "call", user=self.m)

    def test_global_read_does_not_count_as_attribute_read(self) -> None:
        other = types.SimpleNamespace(LIMIT=0)  # hàm của `m` đọc toàn cục LIMIT, không đọc `.LIMIT`
        with self.assertRaisesRegex(PatchTargetError, "đọc 'LIMIT'"):
            patch_used(other, "LIMIT", 9, user=self.m)

    def test_target_not_a_module_needs_user(self) -> None:
        with self.assertRaisesRegex(PatchTargetError, "nêu `user=`"):
            patch_used(self.m.Holder, "run")

    def test_module_without_source_file(self) -> None:
        with self.assertRaisesRegex(PatchTargetError, "không có tệp nguồn"):
            with mock.patch.object(sys.modules["patch_used"].inspect, "getsourcefile", return_value=None):
                patch_used(self.m, "LIMIT", 9)


if __name__ == "__main__":
    unittest.main()
