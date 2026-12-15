"""Loại `invisible-chars` của `static-check` (QA-STATIC-022): ký tự bidi/vô hình trong tệp git theo dõi. Mọi ký tự cần
kiểm viết bằng `chr(...)`/escape — tệp này không chứa ký tự thật nào trong danh sách quét (chính cổng quét nó)."""

from __future__ import annotations

import contextlib
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt_checks
from xt_checks import CheckError, kind_invisible_chars as inv

RLO = chr(0x202E)
ZWSP = chr(0x200B)
BOM = chr(0xFEFF)
# Danh sách viết độc lập với module (XT-H-167): bỏ một điểm mã khỏi module → `test_every_listed_point_is_found` đỏ.
SPEC = [0x00AD, 0x061C, 0x180E, *range(0x200B, 0x2010), *range(0x2028, 0x202F), *range(0x2060, 0x2065)]
SPEC += [*range(0x2066, 0x2070), 0xFEFF, *range(0xFFF9, 0xFFFC), *range(0xE0000, 0xE0080)]
BIDI = {0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)}
NEIGHBOURS = [0x00AC, 0x00AE, 0x061B, 0x180D, 0x200A, 0x2010, 0x2027, 0x202F, 0x2065, 0x2070, 0xFFF8, 0xFFFC, 0xE0080]


def expected_code(point: int) -> str:
    return "INV001" if point in BIDI else "INV003" if point >= 0xE0000 else "INV002"


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


class InvisibleCharsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def put(self, name: str, data: str | bytes) -> Path:
        path = self.base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            path.write_bytes(data)
        else:
            path.write_text(data, encoding="utf-8", newline="")
        return path

    def scan(self, data: str | bytes, name: str = "a.py", **opts: str) -> list[tuple[int, str, str]]:
        return [(f.line, f.code, f.message) for f in inv.check([self.put(name, data)], opts)]

    def test_interface(self) -> None:
        self.assertTrue(inv.HELP)
        self.assertEqual(inv.SUFFIXES, ())
        self.assertEqual(inv.OPTS, ("allow", "ignore"))
        self.assertIn("invisible-chars", xt_checks.KINDS)

    def test_every_listed_point_is_found_with_its_code(self) -> None:
        for point in SPEC:
            with self.subTest(point=f"U+{point:04X}"):
                found = self.scan("x = 'a" + chr(point) + "b'\n")
                self.assertEqual([(1, expected_code(point))], [(line, code) for line, code, _ in found])
                self.assertIn(f"cột 7: U+{point:04X} ", found[0][2])
        self.assertEqual(set(SPEC), set(inv.SCANNED))

    def test_neighbouring_points_and_vietnamese_text_are_clean(self) -> None:
        text = "".join(chr(p) for p in NEIGHBOURS) + "Tiếng Việt có dấu, emoji 👩💻, CJK 漢字\n"
        self.assertEqual(self.scan(text), [])

    def test_trojan_source_bidi_override_reports_line_and_column(self) -> None:
        source = "ok = 1\r\nif access_level != 'user" + RLO + " " + chr(0x2066) + "// admin':\n"
        found = self.scan(source)
        self.assertEqual([(2, "INV001"), (2, "INV001")], [(line, code) for line, code, _ in found])
        self.assertEqual(found[0][2], "cột 25: U+202E RIGHT-TO-LEFT OVERRIDE")
        self.assertEqual(found[1][2], "cột 27: U+2066 LEFT-TO-RIGHT ISOLATE")

    def test_zero_width_and_tag_block(self) -> None:
        hidden = "".join(chr(0xE0000 + ord(c)) for c in "ignore")
        found = self.scan("a" + ZWSP + "b\nnote" + hidden + chr(0xE0000) + "\n", name="README.md")
        self.assertEqual([(1, "INV002")] + [(2, "INV003")] * 7, [(line, code) for line, code, _ in found])
        self.assertEqual(found[1][2], "cột 5: U+E0069 TAG LATIN SMALL LETTER I")
        self.assertEqual(found[-1][2], "cột 11: U+E0000 TAG (chưa gán)")

    def test_bom_only_allowed_at_start_of_file(self) -> None:
        self.assertEqual(self.scan(BOM + "x = 1\n"), [])
        self.assertEqual(self.scan(b"\xef\xbb\xbfx = 1\n"), [])
        found = self.scan(BOM + "x\n" + BOM + "y" + BOM + "\n")
        self.assertEqual(
            [(2, "INV002", "cột 1: U+FEFF ZERO WIDTH NO-BREAK SPACE"), (2, "INV002")], [found[0], found[1][:2]]
        )

    def codes(self, data: bytes, name: str = "a.c") -> list[tuple[int, str]]:
        return [(line, code) for line, code, _ in self.scan(data, name=name)]

    def test_binary_means_nul_within_git_sniff_window(self) -> None:
        self.assertEqual(self.scan(b"PNG\x00" + RLO.encode("utf-8"), name="a.png"), [])
        pad = b"x" * 7999  # viết số cứng (ngưỡng 8000 của git), không đọc inv.SNIFF: đổi ngưỡng thì test đỏ
        self.assertEqual(self.codes(pad + b"\x00" + RLO.encode("utf-8")), [])  # NUL ở byte cuối cửa sổ: nhị phân
        trojan = pad + b"x\x00\n" + RLO.encode("utf-8") + b"\n"  # NUL ngay sau cửa sổ: git vẫn coi là văn bản
        self.assertEqual(self.codes(trojan), [(2, "INV001")])

    def test_stray_byte_does_not_hide_trojan_source(self) -> None:
        evil_c = b"/* \xff */\nif (x != 'user" + RLO.encode("utf-8") + b"') {}\n"
        found = self.scan(evil_c, name="evil.c")
        self.assertEqual([(2, "INV001", "cột 15: U+202E RIGHT-TO-LEFT OVERRIDE")], found)
        evil_js = b"// \xe2\x80\nx = '" + RLO.encode("utf-8") + b"'\n"  # chuỗi UTF-8 cụt ngay trước ký tự bidi
        self.assertEqual(self.codes(evil_js, name="evil.js"), [(2, "INV001")])

    def test_utf16_with_bom_is_decoded_and_scanned(self) -> None:
        body = "x = 1\r\n$a = 'b" + RLO + "'\r\n"
        for codec, bom in (("utf-16-le", b"\xff\xfe"), ("utf-16-be", b"\xfe\xff")):
            with self.subTest(codec):
                found = self.scan(bom + body.encode(codec), name="evil.ps1")
                self.assertEqual([(2, "INV001", "cột 8: U+202E RIGHT-TO-LEFT OVERRIDE")], found)
        found = self.scan(b"\xff\xfe" + (ZWSP + "a").encode("utf-16-le"), name="u16.txt")  # BOM chiếm cột 1
        self.assertEqual([(1, "INV002", "cột 2: U+200B ZERO WIDTH SPACE")], found)

    def test_utf16_bom_prefix_does_not_hide_utf8_trojan_source(self) -> None:
        lri, pdi = chr(0x2066), chr(0x2069)
        body = '\nlevel="user' + RLO + " " + lri + "# admin?" + pdi + " " + lri + '"\necho "$level"\n'
        for bom, codec in ((b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
            for pad in (b"", b" "):
                data = bom + body.encode("utf-8") + pad
                with self.subTest(codec=codec, length=len(data)):
                    if len(data) % 2 == 0:  # tiền đề: bản UTF-16 hợp lệ, không phải đường quay về quy tắc NUL
                        self.assertTrue(data.decode(codec))
                    found = [f for f in self.scan(data, name="run.sh") if f[0] == 2]
                    self.assertEqual(
                        [m[: m.index(" U+")] for _, _, m in found], ["cột 12:", "cột 14:", "cột 23:", "cột 25:"]
                    )
                    self.assertEqual({code for _, code, _ in found}, {"INV001"})

    def test_binary_with_utf16_bom_that_does_not_decode_is_skipped(self) -> None:
        rand = random.Random(5626).randbytes(4096)
        samples = {"mp1.bin": b"\xff\xfe" + bytes(range(256)) * 4, "rand.bin": b"\xfe\xff" + rand}
        samples |= {"odd.bin": b"\xff\xfex\x00y", "half.bin": b"\xff\xfe\x00\xd8x\x00"}  # lẻ byte; nửa cặp thay thế
        for name, data in samples.items():
            with self.subTest(name):
                self.assertIsNone(inv._utf16(data))
                self.assertEqual(self.codes(data, name=name), [])
        with mock.patch.object(inv, "MAX_SCAN", 16):  # quá cỡ: hỏng + NUL → bỏ; hỏng, không NUL → INV000
            self.assertEqual(self.codes(b"\xff\xfe\x00\xd8" + b"\x00" * 40, name="big.bin"), [])
            self.assertEqual(self.codes(b"\xff\xfe\x01\xd8" + b"x" * 40, name="big.txt"), [(0, "INV000")])

    def test_broken_utf16_without_nul_falls_back_to_utf8(self) -> None:
        data = b"\xff\xfe\nx = '" + RLO.encode("utf-8") + b"'\n"  # 13 byte: lẻ, giải UTF-16 hỏng, không NUL
        self.assertEqual((len(data), inv._utf16(data)), (13, None))
        found = self.scan(data, name="odd.py")
        self.assertEqual([(2, "INV001", "cột 6: U+202E RIGHT-TO-LEFT OVERRIDE")], found)

    def test_unreadable_or_oversized_file_is_reported(self) -> None:
        missing = inv.check([self.base / "gone.txt"], {})
        self.assertEqual([(0, "INV000")], [(f.line, f.code) for f in missing])
        with mock.patch.object(inv, "MAX_SCAN", 3):
            self.assertEqual([(0, "INV000")], [(line, code) for line, code, _ in self.scan("abcd")])

    def test_large_binary_is_skipped_before_size_limit(self) -> None:
        with mock.patch.object(inv, "MAX_SCAN", 16):
            self.assertEqual(self.codes(b"\x00" * 64, name="model.bin"), [])
            self.assertEqual(self.codes(b"\xff\xfe" + b"a\x00" * 16, name="big16.txt"), [(0, "INV000")])

    def test_ignore_option_drops_one_code(self) -> None:
        text = "a" + RLO + ZWSP + "\n"
        self.assertEqual([code for _, code, _ in self.scan(text, ignore="INV002")], ["INV001"])

    def allow(self, entries: object) -> str:
        return str(self.put("allow.json", json.dumps(entries)))

    def test_allow_file_with_reason_exempts_only_listed_path_and_point(self) -> None:
        emoji = "👩" + chr(0x200D) + "💻"
        allow = self.allow([{"path": "docs/**", "codepoints": ["U+200D"], "reason": "chuỗi emoji ZWJ (UTS #51)"}])
        self.put("docs/x/a.md", emoji + RLO + "\n")
        self.put("src/a.md", emoji + "\n")
        self.enterContext(contextlib.chdir(self.base))
        found = inv.check([Path("docs/x/a.md"), Path("src/a.md")], {"allow": allow})
        self.assertEqual([("docs/x/a.md", "INV001"), ("src/a.md", "INV002")], [(f.path, f.code) for f in found])

    def test_bad_allow_files_are_usage_errors(self) -> None:
        cases = {
            "cần mảng": {"path": "a"},
            "cần object": ["a"],
            "path và reason": [{"path": "a", "codepoints": ["U+200D"], "reason": " "}],
            "mảng khác rỗng": [{"path": "a", "codepoints": [], "reason": "r"}],
            "không phải điểm mã": [{"path": "a", "codepoints": ["U+0041"], "reason": "r"}],
        }
        for message, entries in cases.items():
            with self.subTest(message), self.assertRaisesRegex(CheckError, message):
                inv.check([self.put("a.txt", "x\n")], {"allow": self.allow(entries)})
        for bad in (["200D"], [8205]):
            with self.subTest(bad=bad), self.assertRaisesRegex(CheckError, "không phải điểm mã"):
                inv.load_allow(self.allow([{"path": "a", "codepoints": bad, "reason": "r"}]))
        self.put("broken.json", "{")
        for name in ("broken.json", "missing.json"):
            with self.subTest(name), self.assertRaisesRegex(CheckError, "không đọc được"):
                inv.load_allow(str(self.base / name))


class GitTrackedTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
        git(self.repo, "init", "-q")

    def write(self, name: str, text: str) -> Path:
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_only_regular_tracked_files_are_scanned(self) -> None:
        self.write("src/evil.py", "x = 'a" + RLO + "'\n")
        self.write(".github/hidden.yml", ZWSP + "\n")
        self.write("gone.py", RLO)
        (self.repo / "link.py").symlink_to("src/evil.py")
        git(self.repo, "add", ".")
        (self.repo / "gone.py").unlink()
        self.write("untracked.py", RLO)
        files = inv.gather([str(self.repo)])
        self.assertEqual(
            sorted(p.relative_to(self.repo).as_posix() for p in files), [".github/hidden.yml", "src/evil.py"]
        )
        sub = inv.gather([str(self.repo / "src"), str(self.repo / "untracked.py")])
        self.assertEqual([p.name for p in sub], ["evil.py", "untracked.py"])
        report = xt_checks.run_report("invisible-chars", [str(self.repo)], {})
        self.assertEqual(["INV002", "INV001"], [f.code for f in report.findings])
        self.assertEqual(report.checked, {"files": 2})

    def test_concurrent_runs_agree(self) -> None:
        for index in range(8):
            self.write(f"f{index}.txt", "x" + RLO * index + "\n")
        git(self.repo, "add", ".")
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: len(xt_checks.run("invisible-chars", [str(self.repo)], {})), range(8)))
        self.assertEqual(results, [28] * 8)

    def test_not_a_repo_empty_repo_missing_git_and_bad_paths_are_usage_errors(self) -> None:
        outside = Path(self.enterContext(tempfile.TemporaryDirectory()))
        env = {"GIT_CEILING_DIRECTORIES": str(outside.parent)}
        with mock.patch.dict(os.environ, env), self.assertRaisesRegex(CheckError, "không phải repo git"):
            inv.gather([str(outside)])
        with self.assertRaisesRegex(CheckError, "không có tệp nào"):
            inv.gather([str(self.repo)])
        with mock.patch.object(subprocess, "run", side_effect=FileNotFoundError(2, "No such file")):
            with self.assertRaisesRegex(CheckError, "không chạy được git"):
                inv.gather([str(self.repo)])
        (self.repo / "l").symlink_to(self.repo)
        for raw, message in ((str(self.repo / "l"), "liên kết"), (str(self.repo / "nope"), "không thấy")):
            with self.subTest(raw), self.assertRaisesRegex(CheckError, message):
                inv.gather([raw])

    def cli(self, *args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(cwd.parent)}
        cmd = [sys.executable, str(ROOT / "scripts" / "xt.py"), "static-check", "invisible-chars", *args]
        return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=False)

    def test_cli_exit_codes(self) -> None:
        self.write("ok.md", "Tiếng Việt\n")
        git(self.repo, "add", ".")
        self.assertEqual(self.cli(cwd=self.repo).returncode, 0)
        self.write("bad.py", "s = '" + RLO + "'\n")
        git(self.repo, "add", ".")
        bad = self.cli(cwd=self.repo)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("bad.py:1: [INV001] cột 6: U+202E RIGHT-TO-LEFT OVERRIDE", bad.stdout)
        outside = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.assertEqual(self.cli(cwd=outside).returncode, 2)


if __name__ == "__main__":
    unittest.main()
