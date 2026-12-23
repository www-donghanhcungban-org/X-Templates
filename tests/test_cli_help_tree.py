"""T-5817 (PRF-CLI-004): mọi lệnh lá của `xt.py` có ví dụ trong `--help`, và ví dụ phân tích được bằng chính parser."""

from __future__ import annotations

import argparse
import io
import re
import shlex
import sys
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import xt
import xt_help_examples

# Chữ giữ chỗ: ví dụ phải chép chạy được sau khi đổi giá trị thật, không phải mẫu cú pháp.
PLACEHOLDER = re.compile(r"<[^>]*>|…|\.\.\.|\[[^\]]*\]")


def examples(leaf: argparse.ArgumentParser) -> list[str]:
    """Các dòng lệnh trong khối `ví dụ:` ở đầu phần mô tả (tới dòng trống đầu tiên)."""
    block = (leaf.description or "").partition("ví dụ:\n")[2].split("\n\n")[0]
    return [line.strip() for line in block.splitlines() if line.strip()]


def problems(parser: argparse.ArgumentParser) -> dict[str, str]:
    """Đường lệnh → lý do ví dụ không đạt. Chỉ `parse_args`, không chạy lệnh."""
    found: dict[str, str] = {}
    for path, leaf in xt_help_examples.leaves(parser):
        lines = examples(leaf)
        if not lines:
            found[path] = "thiếu ví dụ"
        takes_args = any(not isinstance(a, argparse._HelpAction) for a in leaf._actions)
        for line in lines:
            words = shlex.split(line)
            head = ["xt.py", *path.split()]
            if words[: len(head)] != head:
                found[path] = f"ví dụ không phải của lệnh này: {line}"
            elif takes_args and len(words) == len(head):
                found[path] = f"ví dụ không có đối số: {line}"
            elif PLACEHOLDER.search(line):
                found[path] = f"ví dụ còn chữ giữ chỗ: {line}"
            else:
                sink = io.StringIO()
                try:
                    with redirect_stdout(sink), redirect_stderr(sink):
                        parser.parse_args(words[1:])
                except SystemExit:
                    found[path] = f"ví dụ không parse được: {sink.getvalue().strip()}"
    return found


class HelpTreeTest(unittest.TestCase):
    def test_every_leaf_command_has_a_parsable_example(self):
        self.assertEqual(problems(xt.build_parser()), {})

    def test_the_walk_reaches_nested_and_optional_commands(self):
        paths = {path for path, _ in xt_help_examples.leaves(xt.build_parser())}
        self.assertLessEqual({"stats", "pr next", "perf trial start", "acceptance amend", "perm-check"}, paths)
        self.assertNotIn("perf trial", paths)

    def test_table_has_no_row_for_a_command_that_is_gone(self):
        paths = {path for path, _ in xt_help_examples.leaves(xt.build_parser())}
        self.assertEqual(sorted(set(xt_help_examples.EXAMPLES) - paths), [])

    def test_dropping_one_example_turns_exactly_that_command_red(self):
        for path in xt_help_examples.EXAMPLES:
            table = {k: v for k, v in xt_help_examples.EXAMPLES.items() if k != path}
            with self.subTest(path=path), unittest.mock.patch.object(xt_help_examples, "EXAMPLES", table):
                leaf = dict(xt_help_examples.leaves(xt.build_parser()))[path]
                self.assertEqual(examples(leaf), [])

    def test_checker_names_each_kind_of_bad_example(self):
        for tail, why in (
            (None, "thiếu ví dụ"),
            ("", "không có đối số"),
            ("--pr <N>", "chữ giữ chỗ"),
            ("--khong-co 1", "không parse được"),
        ):
            table = dict(xt_help_examples.EXAMPLES)
            if tail is None:
                del table["pr next"]
            else:
                table["pr next"] = tail
            with self.subTest(tail=tail), unittest.mock.patch.object(xt_help_examples, "EXAMPLES", table):
                found = problems(xt.build_parser())
                self.assertEqual(list(found), ["pr next"])
                self.assertIn(why, found["pr next"])
        parser = xt.build_parser()
        dict(xt_help_examples.leaves(parser))["stats"].description = "ví dụ:\n  xt.py checks"
        self.assertIn("không phải của lệnh này", problems(parser)["stats"])

    def test_exit_codes_stay_below_the_example(self):
        leaf = dict(xt_help_examples.leaves(xt.build_parser()))["perf trial log"]
        self.assertRegex(leaf.format_help(), r"(?s)ví dụ:\n  xt\.py perf trial log --check\n.*--check.*\n\nmã thoát: 0")

    def test_parser_still_builds_without_the_table_module(self):
        """`xt.py` chép lẻ: thiếu bảng thì chỉ mất ví dụ."""
        real = xt.sibling_exists
        with unittest.mock.patch.object(xt, "sibling_exists", lambda n: n != "xt_help_examples.py" and real(n)):
            leaf = dict(xt_help_examples.leaves(xt.build_parser()))["stats"]
        self.assertEqual(examples(leaf), [])


if __name__ == "__main__":
    unittest.main()
