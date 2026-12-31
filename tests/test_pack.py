"""P1 (ADR-0097): artefact `.pyz` dựng tất định, kiểm được, chạy được từ zip với đủ lệnh con của hợp đồng."""

from __future__ import annotations

import hashlib
import io
import json
import lzma
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import xt
import xt_pack

GOLDEN = json.loads((ROOT / "tests" / "fixtures" / "contract-surface.json").read_text(encoding="utf-8"))
# Sha256 của artefact dựng từ `fake_scripts()` (đã kiểm giống nhau trên CPython 3.11–3.15): đổi bố cục thì phải đổi.
FAKE_SHA256 = "9232f617cde1fb70a17b749a37725663faf00725ecdeb57263a4a742b255eca0"


def run_pyz(pyz: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(pyz), *args], capture_output=True, text=True, check=False, cwd=ROOT
    )


def choices(text: str) -> set[str]:
    found = re.search(r"\{([a-z0-9,-]+)\}", text)
    return set(found[1].split(",")) if found else set()


class PackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def fake_scripts(self) -> Path:
        s = self.tmp / "scripts"
        (s / "xt_app").mkdir(parents=True)
        (s / "xt.py").write_text("def main():\n    return 0\n", encoding="utf-8")
        (s / "xt_flow.py").write_text("X = 1\n", encoding="utf-8")
        (s / "xt_app" / "__init__.py").write_text("", encoding="utf-8")
        (s / "xt_app" / "server.py").write_text("Y = 2\n", encoding="utf-8")
        (s / "install.py").write_text("# không vào artefact\n", encoding="utf-8")
        (self.tmp / "VERSION").write_text("9.9.9\n", encoding="utf-8")
        return s

    def test_two_builds_have_the_same_sha256_and_bytes(self):
        s = self.fake_scripts()
        a = xt_pack.build(s, self.tmp / "a" / "xt.pyz")
        b = xt_pack.build(s, self.tmp / "b" / "xt.pyz")
        self.assertEqual(a, b)
        self.assertEqual(a, hashlib.sha256((self.tmp / "a" / "xt.pyz").read_bytes()).hexdigest())
        self.assertEqual((self.tmp / "a" / "xt.pyz").read_bytes(), (self.tmp / "b" / "xt.pyz").read_bytes())
        self.assertEqual(list((self.tmp / "a").iterdir()), [self.tmp / "a" / "xt.pyz"])  # không để tệp tạm

    def test_golden_sha256_of_the_fake_tree(self):
        self.assertEqual(xt_pack.build(self.fake_scripts(), self.tmp / "xt.pyz"), FAKE_SHA256)

    def test_layout_is_sorted_stored_and_fixed(self):
        s = self.fake_scripts()
        out = self.tmp / "xt.pyz"
        xt_pack.build(s, out)
        self.assertTrue(out.read_bytes().startswith(xt_pack.SHEBANG))
        with zipfile.ZipFile(out) as z:
            names = [i.filename for i in z.infolist()]
            self.assertEqual(names, sorted(names))
            self.assertEqual(
                names, ["VERSION", "__main__.py", "xt.py", "xt_app/__init__.py", "xt_app/server.py", "xt_flow.py"]
            )
            for i in z.infolist():
                self.assertEqual((i.compress_type, i.date_time), (zipfile.ZIP_STORED, xt_pack.FIXED_TIME))
                self.assertEqual(i.external_attr, xt_pack.FILE_MODE)
        self.assertTrue(out.stat().st_mode & 0o111)

    def test_missing_xt_py_or_strict_modules_are_errors(self):
        s = self.tmp / "empty"
        s.mkdir()
        with self.assertRaises(xt_pack.PackError):
            xt_pack.build_bytes(s)
        full = self.fake_scripts()
        xt_pack.build_bytes(full)  # tuỳ chọn vắng thì được
        with self.assertRaisesRegex(xt_pack.PackError, "thiếu module"):
            xt_pack.build_bytes(full, strict=True)

    def test_version_is_optional(self):
        s = self.fake_scripts()
        (self.tmp / "VERSION").unlink()
        names = [n for n, _ in xt_pack.entries(s)]
        self.assertNotIn("VERSION", names)
        self.assertIn("__main__.py", names)

    def test_symlinks_are_refused(self):
        s = self.fake_scripts()
        outside = self.tmp / "secret.txt"
        outside.write_text("bí mật\n", encoding="utf-8")
        os.symlink(outside, s / "xt_app" / "leak.py")
        with self.assertRaisesRegex(xt_pack.PackError, "liên kết tượng trưng"):
            xt_pack.build_bytes(s)
        (s / "xt_app" / "leak.py").unlink()
        os.symlink(self.tmp / "absent", s / "xt_flow.py.new")
        os.symlink(self.tmp / "absent", s / "xt_scale.py")  # liên kết hỏng của module tuỳ chọn
        with self.assertRaisesRegex(xt_pack.PackError, "liên kết tượng trưng"):
            xt_pack.build_bytes(s)
        link = self.tmp / "out-link.pyz"
        os.symlink(outside, link)
        (s / "xt_scale.py").unlink()
        with self.assertRaisesRegex(xt_pack.PackError, "đích là liên kết"):
            xt_pack.build(s, link)
        self.assertEqual(outside.read_text(encoding="utf-8"), "bí mật\n")

    def test_package_directory_symlink_is_refused(self):
        s = self.fake_scripts()
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / "leak.py").write_text("SECRET = 1\n", encoding="utf-8")
        for p in sorted((s / "xt_app").iterdir()):
            p.unlink()
        (s / "xt_app").rmdir()
        os.symlink(outside, s / "xt_app")
        with self.assertRaisesRegex(xt_pack.PackError, "liên kết tượng trưng"):
            xt_pack.build_bytes(s)

    def strict_scripts(self) -> Path:
        s = self.fake_scripts()
        for name in xt_pack.ARTIFACT_SCRIPTS[1:]:
            (s / name).write_text("X = 1\n", encoding="utf-8")
        (s / "xt_checks").mkdir()
        (s / "xt_checks" / "__init__.py").touch()
        table = s.parent / xt_pack.TABLE_MEMBER  # bản phát hành đòi bảng bậc (AUD-HAR-734)
        table.parent.mkdir(parents=True)
        table.write_text("{}", encoding="utf-8")
        return s

    def test_strict_requires_each_package_directory_and_initializer(self):
        s = self.strict_scripts()
        for pkg in xt_pack.PACKAGES:
            root = s / pkg
            saved = self.tmp / pkg
            root.rename(saved)
            with self.subTest(pkg=pkg, case="absent"), self.assertRaisesRegex(xt_pack.PackError, pkg):
                xt_pack.build_bytes(s, strict=True)
            root.touch()
            with self.subTest(pkg=pkg, case="file"), self.assertRaisesRegex(xt_pack.PackError, pkg):
                xt_pack.build_bytes(s, strict=True)
            root.unlink()
            saved.rename(root)
            (root / "__init__.py").unlink()
            with self.subTest(pkg=pkg, case="initializer"), self.assertRaisesRegex(xt_pack.PackError, "__init__"):
                xt_pack.build_bytes(s, strict=True)
            (root / "__init__.py").touch()

    def test_strict_also_requires_version(self):
        s = self.strict_scripts()
        xt_pack.build_bytes(s, strict=True)
        (self.tmp / "VERSION").unlink()
        with self.assertRaisesRegex(xt_pack.PackError, "VERSION"):
            xt_pack.build_bytes(s, strict=True)
        (self.tmp / "VERSION").write_text("9.9.9\n", encoding="utf-8")
        (s.parent / xt_pack.TABLE_MEMBER).unlink()
        with self.assertRaisesRegex(xt_pack.PackError, "model-tiers.json"):
            xt_pack.build_bytes(s, strict=True)

    def test_failed_build_leaves_no_temp_file(self):
        s = self.fake_scripts()
        out = self.tmp / "dist" / "xt.pyz"
        out.mkdir(parents=True)  # đích là thư mục: os.replace lỗi
        with self.assertRaises(OSError):
            xt_pack.build(s, out)
        self.assertEqual(sorted(p.name for p in (self.tmp / "dist").iterdir()), ["xt.pyz"])
        self.assertEqual(xt_pack.main(["--scripts", str(s), "build", "--out", str(out)]), 2)

    def test_verify_pin_rules(self):
        s = self.fake_scripts()
        out = self.tmp / "xt.pyz"
        pin = xt_pack.build(s, out)
        self.assertEqual(xt_pack.verify(out, s), [])
        self.assertEqual(xt_pack.verify(out, s, pin), [])
        self.assertEqual(xt_pack.verify(out, s, pin.upper()), [])
        for bad in ("", "abc", "g" * 64, pin + "0"):
            with self.subTest(pin=bad), self.assertRaises(xt_pack.PackError):
                xt_pack.verify(out, s, bad)
        raw = bytearray(out.read_bytes())
        raw[-30] ^= 0x01  # một byte trong thư mục trung tâm của zip
        out.write_bytes(bytes(raw))
        errors = xt_pack.verify(out, s, pin)
        self.assertIn("sha256", errors[0])
        self.assertIn("không khớp bản dựng", errors[1])
        self.assertTrue(all(line.startswith("  ") for line in errors[2:]), errors)  # chẩn đoán thụt vào dưới lỗi
        self.assertIn("offset", errors[2])
        self.assertEqual(xt_pack.verify(out, s)[0], errors[1])

    def test_verify_reports_failure_from_each_packaged_command(self):
        s = self.fake_scripts()
        out = self.tmp / "xt.pyz"
        for pkg, arg in (("xt_app", "app"), ("xt_checks", "static-check")):
            with self.subTest(pkg=pkg):
                (s / "xt.py").write_text(f"import sys\ndef main():\n    return 9 if {arg!r} in sys.argv else 0\n")
                pin = xt_pack.build(s, out)
                errors = xt_pack.verify(out, s, pin)
                self.assertTrue(any(pkg in error and "9" in error for error in errors), errors)
                self.assertEqual(xt_pack.main(["--scripts", str(s), "verify", str(out)]), 1)

    def test_verify_smoke_uses_verified_bytes_and_isolated_environment(self):
        s = self.fake_scripts()
        out = self.tmp / "xt.pyz"
        pin = xt_pack.build(s, out)
        data = out.read_bytes()
        launches = []
        run = subprocess.run

        def replace_artifact(scripts):
            out.write_bytes(b"changed after reading")
            return data

        def check_launch(argv, **kwargs):
            archive = Path(argv[3])
            work = Path(kwargs["cwd"])
            self.assertEqual(argv[:3], [sys.executable, "-I", "-S"])
            self.assertNotEqual(archive, out)
            self.assertEqual(archive.read_bytes(), data)
            self.assertEqual(Path(kwargs["env"]["CLAUDE_PROJECT_DIR"]), work)
            self.assertEqual(list(Path(kwargs["env"]["PATH"]).iterdir()), [])
            self.assertGreater(kwargs["timeout"], 0)
            launches.append(argv[4:])
            if "static-check" in argv:
                self.assertTrue((work / argv[-2]).is_file())
            return run(argv, **kwargs)

        with mock.patch.object(xt_pack, "build_bytes", side_effect=replace_artifact):
            with mock.patch.object(subprocess, "run", side_effect=check_launch):
                self.assertEqual(xt_pack.verify(out, s, pin), [])
        self.assertEqual(len(launches), len(xt_pack.PACKAGES))
        self.assertEqual(launches[0], ["--framework", str(self.tmp / "framework"), "app", "--smoke"])
        self.assertEqual(launches[1][:2], ["static-check", "nfc"])
        self.assertEqual(launches[1][-1], "--json")

    def test_verify_reports_smoke_timeout_and_skips_execution_on_mismatch(self):
        s = self.fake_scripts()
        out = self.tmp / "xt.pyz"
        xt_pack.build(s, out)
        with mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("xt.pyz", 1)) as run:
            self.assertTrue(xt_pack.verify(out, s, "0" * 64))
            out.write_bytes(out.read_bytes() + b"x")
            self.assertTrue(xt_pack.verify(out, s))
            run.assert_not_called()
            xt_pack.build(s, out)
            errors = xt_pack.verify(out, s)
            self.assertEqual(errors, [f"{pkg}: lệnh kiểm quá hạn" for pkg in xt_pack.PACKAGES])
        with mock.patch.object(subprocess, "run", side_effect=OSError("launch failed")):
            self.assertEqual(xt_pack.main(["--scripts", str(s), "verify", str(out)]), 1)

    def test_cli_exit_codes(self):
        s = self.fake_scripts()
        out = self.tmp / "dist" / "xt.pyz"
        base = ["--scripts", str(s)]
        self.assertEqual(xt_pack.main([*base, "build", "--out", str(out)]), 0)
        self.assertEqual(xt_pack.main([*base, "verify", str(out)]), 0)
        self.assertEqual(xt_pack.main([*base, "build", "--out", str(out), "--strict"]), 2)
        self.assertEqual(xt_pack.main([*base, "verify", str(self.tmp / "absent.pyz")]), 2)
        self.assertEqual(xt_pack.main([*base, "verify", str(out), "--sha256", ""]), 2)
        self.assertEqual(xt_pack.main([*base, "verify", str(out), "--sha256", "0" * 64]), 1)
        out.write_bytes(out.read_bytes() + b"x")
        self.assertEqual(xt_pack.main([*base, "verify", str(out)]), 1)

    def test_runs_as_a_script_even_with_optimized_docstrings(self):
        s = self.fake_scripts()
        out = self.tmp / "xt.pyz"
        r = subprocess.run(
            [sys.executable, "-OO", str(SCRIPTS / "xt_pack.py"), "--scripts", str(s), "build", "--out", str(out)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual((r.returncode, r.stdout.strip()), (0, hashlib.sha256(out.read_bytes()).hexdigest()))

    def test_real_artifact_has_the_contract_commands_and_version(self):
        out = self.tmp / "xt.pyz"
        xt_pack.build(SCRIPTS, out, strict=True)
        self.assertEqual(xt_pack.verify(out, SCRIPTS), [])
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        r = run_pyz(out, "--version")
        want = f"xt.py {version} (commit không rõ, ngày không rõ)"
        self.assertEqual((r.returncode, r.stdout.strip()), (0, want))
        in_zip = choices(run_pyz(out, "--help").stdout)
        in_tree = choices(
            subprocess.run(
                [sys.executable, "-I", str(SCRIPTS / "xt.py"), "--help"], capture_output=True, text=True, check=False
            ).stdout
        )
        self.assertLessEqual(set(GOLDEN["commands"]), in_zip)
        # khác biệt chỉ là lệnh của repo khung (không thuộc tập cài) hoặc cần tệp tĩnh cạnh mã
        self.assertEqual(in_tree - in_zip, {"derived"}, f"zip thiếu: {sorted(in_tree - in_zip)}")
        for cmd, sub in (("upgrade", "check"), ("perf", "field-check"), ("acceptance", "check")):
            r = run_pyz(out, cmd, "--help")
            self.assertEqual(r.returncode, 0, (cmd, r.stderr))
            self.assertIn(sub, r.stdout + r.stderr)

    def test_real_artifact_runs_state_commands(self):
        out = self.tmp / "xt.pyz"
        xt_pack.build(SCRIPTS, out)
        r = run_pyz(out, "loop", "status")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run_pyz(out, "doctor", "--offline")
        text = r.stdout + r.stderr
        self.assertIn(r.returncode, (0, 1))  # 1 khi thiếu thư mục framework cạnh artefact; không phải lỗi sập
        self.assertIn("artefact .pyz", text)
        self.assertNotIn("xt.pyz/dev-task.sh", text)  # không báo "thiếu" sai chỗ

    def test_real_artifact_runs_perf_trial_and_mutate_guard(self):
        out = self.tmp / "xt.pyz"
        xt_pack.build(SCRIPTS, out)
        r = run_pyz(out, "perf", "trial", "status")
        self.assertNotIn("Not a directory", r.stdout + r.stderr)  # tới được logic thật, không vấp đường zip
        r = run_pyz(out, "mutate-guard", "--guard", str(ROOT / ".claude" / "hooks" / "guard.py"), "--list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip())

    def test_artifact_scripts_match_what_install_copies(self):
        text = (SCRIPTS / "install.py").read_text(encoding="utf-8")
        start = text.index("optional_scripts = (")
        block = text[start : text.index(")", start)]
        listed = {line.strip().strip('",') for line in block.splitlines()[1:] if line.strip().startswith('"')}
        self.assertEqual(set(xt_pack.ARTIFACT_SCRIPTS) - {"xt.py"}, listed)


def make_zip(members, *, prefix=xt_pack.SHEBANG, mode=xt_pack.FILE_MODE, date=xt_pack.FIXED_TIME, comment=b"") -> bytes:
    """Zip thử nghiệm với bố cục của bộ dựng; mỗi tham số đổi đúng một thứ để dựng ca lệch."""
    buf = io.BytesIO()
    buf.write(prefix)
    with warnings.catch_warnings(), zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        warnings.simplefilter("ignore")  # tên trùng chỉ cảnh báo
        for name, data in members:
            info = zipfile.ZipInfo(name, date)
            info.external_attr = mode
            z.writestr(info, data)
        z.comment = comment
    return buf.getvalue()


MEMBERS = [("a.py", b"A = 1\n"), ("b.py", b"B = 2\n")]


class DiagnoseTest(unittest.TestCase):
    """Chẩn đoán khi hai artefact khác byte (T-5419): tên, thứ tự, mode, mtime rồi byte thành viên đầu tiên khác."""

    def diagnose(self, a: bytes, b: bytes) -> str:
        lines = xt_pack.diagnose(a, b, "bản A", "bản B")
        self.assertTrue(lines[0].startswith("byte khác đầu tiên của cả tệp ở offset"), lines)
        return "\n".join(lines[1:])

    def test_identical_bytes_have_no_diagnosis(self):
        self.assertEqual(xt_pack.diagnose(make_zip(MEMBERS), make_zip(MEMBERS)), [])
        self.assertEqual(xt_pack.diagnose(b"", b""), [])

    def test_first_diff_offset(self):
        for a, b, at in (
            (b"abc", b"abc", 3),
            (b"abc", b"xbc", 0),
            (b"abc", b"abx", 2),
            (b"abcdef", b"abcxef", 3),
            (b"abc", b"abcdef", 3),  # tiền tố: khác bắt đầu ở độ dài chuỗi ngắn hơn
            (b"abcdef", b"abc", 3),
            (b"", b"a", 0),
            (b"ab" * 500 + b"x", b"ab" * 500 + b"y", 1000),
        ):
            with self.subTest(a=a[:8], b=b[:8]):
                self.assertEqual(xt_pack._first_diff(a, b), at)
                self.assertEqual(xt_pack._first_diff(b, a), at)

    def test_missing_extra_and_duplicate_members(self):
        text = self.diagnose(make_zip(MEMBERS), make_zip([*MEMBERS, ("c.py", b"C\n")]))
        self.assertIn("thành viên chỉ có ở bản B: c.py", text)
        self.assertNotIn("bản A: ", text)
        text = self.diagnose(make_zip([MEMBERS[0]]), make_zip([MEMBERS[1]]))
        self.assertIn("chỉ có ở bản A: a.py", text)
        self.assertIn("chỉ có ở bản B: b.py", text)
        text = self.diagnose(make_zip([*MEMBERS, MEMBERS[0]]), make_zip(MEMBERS))
        self.assertIn("trùng tên ở bản A", text)
        self.assertNotIn("trùng tên ở bản B", text)
        self.assertIn("trùng tên ở bản B", self.diagnose(make_zip(MEMBERS), make_zip([*MEMBERS, MEMBERS[0]])))

    def test_reordered_members_report_first_position(self):
        text = self.diagnose(make_zip(MEMBERS), make_zip(MEMBERS[::-1]))
        self.assertIn("thứ tự thành viên khác: vị trí 0 là a.py so với b.py", text)
        self.assertNotIn("byte khác đầu tiên ở offset", text)  # nội dung từng thành viên giống nhau

    def test_member_mode_mtime_and_compression(self):
        text = self.diagnose(make_zip(MEMBERS), make_zip(MEMBERS, mode=0o100755 << 16))
        self.assertIn(f"thành viên a.py: external_attr: {xt_pack.FILE_MODE} so với {0o100755 << 16}", text)
        self.assertIn("còn 1 thành viên khác cũng lệch", text)
        text = self.diagnose(make_zip(MEMBERS), make_zip(MEMBERS, date=(2023, 11, 14, 22, 13, 20)))
        self.assertIn("date_time: (1980, 1, 1, 0, 0, 0) so với (2023, 11, 14, 22, 13, 20)", text)
        one = make_zip(MEMBERS[:1])
        buf = io.BytesIO()
        buf.write(xt_pack.SHEBANG)
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            info = zipfile.ZipInfo("a.py", xt_pack.FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = xt_pack.FILE_MODE
            z.writestr(info, MEMBERS[0][1])
        text = self.diagnose(one, buf.getvalue())
        self.assertIn("compress_type: 0 so với 8", text)
        self.assertNotIn("còn ", text)  # chỉ một thành viên lệch

    def test_first_differing_member_byte_and_size(self):
        changed = [("a.py", b"A = 1\n"), ("b.py", b"B = 3\n")]
        text = self.diagnose(make_zip(MEMBERS), make_zip(changed))
        self.assertIn("thành viên b.py: byte khác đầu tiên ở offset 4 (0x32 so với 0x33), kích thước 6 so với 6", text)
        self.assertNotIn("thành viên a.py", text)
        longer = [("a.py", b"A = 1\n"), ("b.py", b"B = 2\n#")]
        text = self.diagnose(make_zip(MEMBERS), make_zip(longer))
        self.assertIn("offset 6 (hết so với 0x23), kích thước 6 so với 7", text)

    def test_difference_outside_the_members(self):
        for name, other in (
            ("tiền tố", make_zip(MEMBERS, prefix=b"#!/usr/bin/python3\n")),
            ("chú thích", make_zip(MEMBERS, comment=b"note")),
        ):
            with self.subTest(name):
                text = self.diagnose(make_zip(MEMBERS), other)
                self.assertIn("giống nhau: lệch ở tiền tố, mục lục trung tâm hay chú thích", text)

    def test_unreadable_zip_still_reports_the_first_offset(self):
        good = make_zip(MEMBERS)
        text = self.diagnose(b"not a zip", good)
        self.assertIn("không đọc được ZIP để so từng thành viên", text)
        flipped = bytearray(good)
        flipped[good.index(b"B = 2") + 4] ^= 1  # nội dung thành viên đổi, CRC cũ → BadZipFile khi đọc
        self.assertIn("không đọc được ZIP", self.diagnose(bytes(flipped), good))

    def test_corrupt_bzip2_member_is_reported_not_raised(self):
        """AUD-HAR-1045: bzip2 hỏng ném OSError; `verify` phải ra mã 1 kèm chẩn đoán, không văng thành mã 2."""
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_BZIP2) as z:
            z.writestr("a.py", b"A = 1\n" * 50)
        raw = bytearray(buf.getvalue())
        raw[raw.index(b"BZh") + 12] ^= 0xFF  # lõi luồng bzip2
        text = self.diagnose(bytes(raw), make_zip([("a.py", b"A = 1\n" * 50)]))
        self.assertIn("không đọc được ZIP để so từng thành viên", text)

    def test_verify_corrupt_bzip2_artifact_exits_one(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_BZIP2) as z:
            z.writestr("a.py", b"A = 1\n" * 50)
        raw = bytearray(buf.getvalue())
        raw[raw.index(b"BZh") + 12] ^= 0xFF
        bad = tmp / "bad.pyz"
        bad.write_bytes(bytes(raw))
        with (
            mock.patch.object(xt_pack, "build_bytes", return_value=make_zip(MEMBERS)),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()) as err,
        ):
            code = xt_pack.main(["verify", str(bad)])
        self.assertEqual(code, 1, err.getvalue())
        self.assertIn("không đọc được ZIP", err.getvalue())

    def test_declared_size_over_cap_is_not_decompressed(self):
        """AUD-HAR-1045: zip nhỏ khai thành viên khổng lồ (bom) không được giải nén; chặn theo kích thước khai báo."""
        bomb = io.BytesIO()
        with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("a.py", b"\0" * 5000)
        small = make_zip([("a.py", b"A = 1\n")])
        for first, second, label in ((bomb.getvalue(), small, "A"), (small, bomb.getvalue(), "B")):
            with self.subTest(label), mock.patch.object(xt_pack, "MAX_DIAG_BYTES", 1000):
                with mock.patch.object(zipfile.ZipFile, "read", side_effect=AssertionError("đã giải nén")):
                    lines = xt_pack.diagnose(first, second, "A", "B")
            self.assertIn("vượt trần 1000", "\n".join(lines))
            self.assertIn("không đọc được ZIP để so từng thành viên", "\n".join(lines))

    def test_cap_counts_only_shared_members_and_total_size(self):
        big = [("a.py", b"x" * 600), ("b.py", b"y" * 600)]
        with mock.patch.object(xt_pack, "MAX_DIAG_BYTES", 1000):
            lines = xt_pack.diagnose(make_zip(big), make_zip(big[::-1]), "A", "B")
            self.assertIn("vượt trần 1000", "\n".join(lines))  # 1200 B tổng
            lines = xt_pack.diagnose(make_zip(big), make_zip([("a.py", b"x" * 599)]), "A", "B")
            self.assertNotIn("vượt trần", "\n".join(lines))  # b.py chỉ có ở một bên: không giải nén, không tính
            exact = [("a.py", b"x" * 1000)]  # đúng bằng trần: vẫn so (đột biến `>`→`>=` đỏ)
            lines = xt_pack.diagnose(make_zip(exact), make_zip([("a.py", b"x" * 999 + b"y")]), "A", "B")
            self.assertNotIn("vượt trần", "\n".join(lines))
            self.assertIn("byte khác đầu tiên ở offset 999", "\n".join(lines))

    @staticmethod
    def lying_zip(method: int, real: int, declared: int = 1000) -> bytes:
        """Thành viên nén thật `real` byte 0 nhưng mục lục khai `file_size=declared` kèm CRC của `declared` byte 0."""
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", method) as z:
            z.writestr("a.py", bytes(real))
        raw = bytearray(buf.getvalue())
        cd = raw.index(b"PK\x01\x02")
        struct.pack_into("<I", raw, cd + 16, zlib.crc32(bytes(declared)))
        struct.pack_into("<I", raw, cd + 24, declared)
        return bytes(raw)

    def test_lying_declared_size_is_never_decompressed_unbounded(self):
        """AUD-HAR-1048: khai `file_size` nhỏ để lọt trần; bzip2/lzma giải nén cả khối nên không được đụng tới bộ giải nén."""
        other = make_zip([("a.py", bytes(1000))])
        for method, decomp in ((zipfile.ZIP_BZIP2, "bz2.BZ2Decompressor"), (zipfile.ZIP_LZMA, "lzma.LZMADecompressor")):
            bomb = self.lying_zip(method, 4 << 20)
            with self.subTest(method), mock.patch(decomp, side_effect=AssertionError("đã giải nén")):
                for first, second in ((bomb, other), (other, bomb)):
                    text = "\n".join(xt_pack.diagnose(first, second, "A", "B"))
                    self.assertIn(f"nén kiểu {method} (chỉ đọc 0/8): không giải nén", text)
                    self.assertIn("không đọc được ZIP để so từng thành viên", text)

    def test_lying_deflate_member_reads_at_most_the_declared_size(self):
        """ZIP_DEFLATED vẫn đọc (zlib có `max_length`): đếm byte đọc ra thật, không vượt kích thước khai báo."""
        bomb = self.lying_zip(zipfile.ZIP_DEFLATED, 4 << 20)
        seen: list[int] = []
        real_read = zipfile.ZipExtFile.read

        def counting(fp: zipfile.ZipExtFile, n: int = -1) -> bytes:
            data = real_read(fp, n)
            seen.append(len(data))
            return data

        with mock.patch.object(zipfile.ZipExtFile, "read", counting):
            text = "\n".join(xt_pack.diagnose(bomb, make_zip([("a.py", b"x")]), "A", "B"))
        self.assertLessEqual(sum(seen), 1000 + 1)  # đối chiếu 1 byte "x"
        self.assertTrue(seen and max(seen) <= xt_pack.DIAG_CHUNK)
        self.assertIn("kích thước 1000 so với 1", text)

    def test_real_decompressed_bytes_have_a_running_cap(self):
        with mock.patch.object(xt_pack, "MAX_DIAG_BYTES", 1000), mock.patch.object(xt_pack, "DIAG_CHUNK", 100):
            budget = [1000]
            with zipfile.ZipFile(io.BytesIO(make_zip([("a.py", b"x" * 1000)]))) as z:
                self.assertEqual(len(xt_pack._read_member(z, z.getinfo("a.py"), budget, "A")), 1000)
                self.assertEqual(budget, [0])
                with self.assertRaisesRegex(xt_pack.DiagnoseTooLarge, "vượt trần 1000"):
                    xt_pack._read_member(z, z.getinfo("a.py"), [999], "A")

    def test_verify_lying_bzip2_artifact_exits_one_without_decompressing(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        bad = tmp / "bomb.pyz"
        bad.write_bytes(self.lying_zip(zipfile.ZIP_BZIP2, 4 << 20))
        with (
            mock.patch.object(xt_pack, "build_bytes", return_value=make_zip([("a.py", bytes(1000))])),
            mock.patch("bz2.BZ2Decompressor", side_effect=AssertionError("đã giải nén")),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()) as err,
        ):
            code = xt_pack.main(["verify", str(bad)])
        self.assertEqual(code, 1, err.getvalue())
        self.assertIn("không giải nén", err.getvalue())

    def test_lzma_error_is_reported_not_raised(self):
        """AUD-HAR-1050: LZMAError không là con của OSError; `compare` phải ra mã 1, không traceback."""
        self.assertIn(lzma.LZMAError, xt_pack.ZIP_ERRORS)
        with mock.patch.object(xt_pack, "_read_member", side_effect=lzma.LZMAError("Corrupt input data")):
            text = "\n".join(xt_pack.diagnose(make_zip(MEMBERS), make_zip(MEMBERS[::-1]), "A", "B"))
        self.assertIn("không đọc được ZIP để so từng thành viên: Corrupt input data", text)

    def test_optional_errors_skip_modules_missing_from_the_build(self):
        """Bản dựng thiếu mô-đun (zstd ở 3.13) hoặc thiếu tên lớp: bỏ qua mục đó, các mục còn lại vẫn nạp."""
        table = (("no_such_module_xt", "Boom"), ("lzma", "NoSuchError"), ("lzma", "LZMAError"))
        self.assertEqual(xt_pack.optional_errors(table), (lzma.LZMAError,))
        self.assertEqual(xt_pack.optional_errors(()), ())

    def test_compare_cli(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        a, b = tmp / "a.pyz", tmp / "b.pyz"
        a.write_bytes(make_zip(MEMBERS))
        b.write_bytes(make_zip(MEMBERS))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(xt_pack.main(["compare", str(a), str(b)]), 0)
        self.assertEqual((out.getvalue().strip(), err.getvalue()), ("✓ giống từng byte", ""))
        b.write_bytes(make_zip(MEMBERS[::-1]))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(xt_pack.main(["compare", str(a), str(b)]), 1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn(f"{a} so với {b}", err.getvalue())
        self.assertIn("thứ tự thành viên khác", err.getvalue())
        with redirect_stderr(io.StringIO()):
            self.assertEqual(xt_pack.main(["compare", str(a), str(tmp / "absent.pyz")]), 2)


class TreeClassificationTest(unittest.TestCase):
    """Cây `scripts/` phải khớp phân loại của bộ dựng: mô-đun mới không lặng lẽ rơi khỏi artefact và bộ cài."""

    def test_real_tree_is_fully_classified(self):
        self.assertEqual(xt_pack.unclassified(SCRIPTS), [])

    def test_new_and_stale_names_are_reported(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "xt.py").write_text("", encoding="utf-8")
        (tmp / "xt_new.py").write_text("", encoding="utf-8")
        (tmp / "xt_app").mkdir()
        (tmp / "xt_app" / "__init__.py").write_text("", encoding="utf-8")
        (tmp / "xt_newpkg").mkdir()
        (tmp / "xt_newpkg" / "__init__.py").write_text("", encoding="utf-8")
        (tmp / "static").mkdir()  # thư mục không phải gói (không có __init__.py) không tính
        (tmp / "install.py").write_text("", encoding="utf-8")
        report = xt_pack.unclassified(tmp)
        self.assertIn("chưa xếp loại: xt_new.py", report)
        self.assertIn("chưa xếp loại: xt_newpkg", report)
        self.assertNotIn("chưa xếp loại: xt_app", report)
        self.assertIn("đã xếp loại nhưng không còn trong cây: xt_flow.py", report)
        self.assertIn("đã xếp loại nhưng không còn trong cây: xt_eng", report)
        self.assertEqual([line for line in report if "xt.py" in line or "install" in line or "static" in line], [])


class ArtifactHelpersTest(unittest.TestCase):
    """Các hàm của xt.py nhận ra mã anh em ở trong artefact (ADR-0097)."""

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.pyz = self.tmp / "tool.pyz"
        with zipfile.ZipFile(self.pyz, "w") as z:
            z.writestr("xt_flow.py", "VALUE = 41\n")
            z.writestr("VERSION", "7.7.7\n")
        xt._zip_names.cache_clear()
        self.addCleanup(xt._zip_names.cache_clear)

    def at(self, path: Path):
        return mock.patch.object(xt, "SCRIPT_DIR", path)

    def test_directory_layout_is_unchanged(self):
        (self.tmp / "xt_flow.py").write_text("VALUE = 1\n", encoding="utf-8")
        with self.at(self.tmp):
            self.assertFalse(xt.in_artifact())
            self.assertTrue(xt.sibling_exists("xt_flow.py"))
            self.assertFalse(xt.sibling_exists("xt_field.py"))
            self.assertIsNone(xt.artifact_member("xt_flow.py"))

    def test_invalid_utf8_version(self):
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        version = self.tmp / "VERSION"
        version.write_bytes(b"1.0.0\xff")
        with self.at(scripts):
            self.assertEqual(xt.framework_version(), "unknown")
        version.write_bytes(b"1.2.3")
        with zipfile.ZipFile(self.pyz, "w") as archive:
            archive.writestr("VERSION", b"7.7.7\xff")
        with self.at(self.pyz):
            self.assertEqual(xt.framework_version(), "unknown")

    def test_zip_layout_finds_members(self):
        with self.at(self.pyz):
            self.assertTrue(xt.in_artifact())
            self.assertTrue(xt.sibling_exists("xt_flow.py"))
            self.assertFalse(xt.sibling_exists("xt_field.py"))
            self.assertEqual(xt.artifact_member("VERSION"), b"7.7.7\n")
            self.assertIsNone(xt.artifact_member("absent.py"))
            self.assertEqual(xt.framework_version(), "7.7.7")

    def test_corrupt_zip_has_no_members(self):
        bad = self.tmp / "bad.pyz"
        bad.write_bytes(b"not a zip")
        with self.at(bad):
            self.assertFalse(xt.sibling_exists("xt_flow.py"))
            self.assertIsNone(xt.artifact_member("VERSION"))

    def test_member_with_a_broken_compression_has_no_content(self):
        # AUD-HAR-842 (2): phương thức nén lạ/dữ liệu nén hỏng → như không có mục, không làm sập `import xt`.
        for exc in (zlib.error("bad"), NotImplementedError("method"), RuntimeError("encrypted")):
            with self.subTest(exc=type(exc).__name__), self.at(self.pyz):
                with mock.patch.object(zipfile.ZipFile, "read", side_effect=exc):
                    self.assertIsNone(xt.artifact_member("VERSION"))

    def corrupt(self, needle: bytes) -> Path:
        """Bản sao của zip với một byte của nội dung `needle` bị đổi (sai CRC, tiêu đề vẫn đọc được)."""
        raw = bytearray(self.pyz.read_bytes())
        raw[raw.index(needle)] ^= 0x01
        bad = self.tmp / "bad-member.pyz"
        bad.write_bytes(bytes(raw))
        return bad

    def test_corrupt_member_is_missing_not_a_crash_and_never_falls_back_to_disk(self):
        (self.tmp / "VERSION").write_text("1.1.1\n", encoding="utf-8")  # VERSION cạnh zip không được thay thế
        with self.at(self.corrupt(b"7.7.7")):
            self.assertIsNone(xt.artifact_member("VERSION"))
            self.assertEqual(xt.framework_version(), "unknown")
            found = xt._doctor_scripts()
        self.assertEqual([f.level for f in found], ["warn", "error"])

    def test_corrupt_module_raises_instead_of_reading_the_disk(self):
        import types

        bad = self.corrupt(b"VALUE = 41")
        with self.at(bad), self.assertRaisesRegex(OSError, "thiếu hoặc hỏng"):
            xt._exec_source(bad / "xt_flow.py", types.ModuleType("m"))

    def test_self_source_and_entry(self):
        with zipfile.ZipFile(self.pyz, "a") as z:
            z.writestr("xt.py", "MAIN = 1\n")
        xt._zip_names.cache_clear()
        with self.at(self.pyz):
            self.assertEqual(xt.self_source(), b"MAIN = 1\n")
            self.assertEqual(xt.self_entry(), str(self.pyz))
        self.assertEqual(xt.self_source(), Path(xt.__file__).read_bytes())
        self.assertTrue(xt.self_entry().endswith("xt.py"))

    def test_exec_source_reads_sibling_from_zip(self):
        import types

        mod = types.ModuleType("m")
        with self.at(self.pyz):
            xt._exec_source(self.pyz / "xt_flow.py", mod)
        self.assertEqual(mod.VALUE, 41)

    def test_doctor_says_it_skips_checks_that_need_siblings_on_disk(self):
        with self.at(self.pyz):
            found = xt._doctor_scripts()
        self.assertEqual([(f.level, "artefact .pyz" in f.msg) for f in found], [("warn", True)])


if __name__ == "__main__":
    unittest.main()
