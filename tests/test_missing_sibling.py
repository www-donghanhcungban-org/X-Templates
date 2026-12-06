"""AUD-HAR-761: thiếu mô-đun anh em `xt_*` (cài dở) → exit 2 kèm lời nhắc cài lại khung, không traceback exit 1."""

import argparse
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_xt_cli import xt


def run_with(error: BaseException) -> tuple[int, str]:
    def boom(_args: argparse.Namespace) -> int:
        raise error

    parser = mock.Mock()
    parser.parse_args.return_value = argparse.Namespace(cmd="deploy", drift=False, framework=".", fn=boom)
    err = io.StringIO()
    with (
        mock.patch.object(xt, "build_parser", return_value=parser),
        redirect_stdout(io.StringIO()),
        redirect_stderr(err),
    ):
        return xt.main([]), err.getvalue()


class MissingSiblingTest(unittest.TestCase):
    def test_missing_xt_module_exits_2_with_reinstall_hint(self):
        for name in ("xt_deploy", "xt_ops_setup", "xt_release_ops"):
            with self.subTest(name=name):
                rc, err = run_with(ModuleNotFoundError(f"No module named {name!r}", name=name))
                self.assertEqual(rc, 2)
                self.assertIn(f"thiếu mô-đun {name}", err)
                self.assertIn("cài lại khung", err)

    def test_other_missing_modules_still_raise(self):
        for name in ("numpy", None):
            with self.subTest(name=name), self.assertRaises(ModuleNotFoundError):
                run_with(ModuleNotFoundError("x", name=name))

    def test_xt_debug_keeps_the_traceback(self):
        with mock.patch.dict(xt.os.environ, {"XT_DEBUG": "1"}), self.assertRaises(ModuleNotFoundError):
            run_with(ModuleNotFoundError("No module named 'xt_deploy'", name="xt_deploy"))

    def test_real_deploy_command_without_xt_deploy(self):
        """Giả thiếu tệp thật: `_xd` nạp `xt_deploy` mà import ném ModuleNotFoundError."""
        real = xt.importlib.import_module

        def fake(name: str, *a: object) -> object:
            if name == "xt_deploy":
                raise ModuleNotFoundError("No module named 'xt_deploy'", name="xt_deploy")
            return real(name, *a)

        def call(_args: argparse.Namespace) -> int:
            return int(xt._xd("anything"))

        parser = mock.Mock()
        parser.parse_args.return_value = argparse.Namespace(cmd="deploy", drift=False, framework=".", fn=call)
        err = io.StringIO()
        with (
            mock.patch.object(xt, "build_parser", return_value=parser),
            mock.patch.object(xt.importlib, "import_module", fake),
            redirect_stderr(err),
        ):
            self.assertEqual(xt.main([]), 2)
        self.assertIn("xt_deploy", err.getvalue())


if __name__ == "__main__":
    unittest.main()
