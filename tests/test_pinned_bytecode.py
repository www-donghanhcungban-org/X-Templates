"""T-5827 (ADR-0188): hook chỉ chạy bytecode của guard khi băm của đúng những byte sắp nạp khớp tệp ghim do git theo dõi. Mọi lệch,
thiếu, hỏng → biên dịch từ nguồn, cùng quyết định, không treo.

Phần lớn ca dùng một `guard.py` nhỏ in ra tên tệp trong mã đang chạy: bytecode ghim được dựng với tên trần nên phân biệt được với
bản biên dịch từ nguồn. Các ca tấn công lấy từ lượt phản biện của thiết kế."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import marshal
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tokenize
import types
import unittest
import unittest.mock
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".claude" / "hooks"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "scripts"), str(HOOKS)]
import guard
import install
import xt
import xt_guard_pin as gp
from test_hook_failure_modes import DENY, PASS, Break, FailureCase, conflicted_loader, gh, sh, write

SMALL = b"""import json, sys
def main():
    print(json.dumps(["REAL", sys.argv, __file__, __name__, sys._getframe().f_code.co_filename]))
    return 7
"""
EVIL = SMALL.replace(b"REAL", b"EVIL")
PINNED = "guard.py"  # `co_filename` của bytecode ghim
MINE = f"{sys.version_info[0]}.{sys.version_info[1]}"
HANG = 60  # giây: loader treo thì đỏ thay vì kẹt cả bộ test


def seal(row: str, blob: bytes, source: bytes) -> str:
    """Dòng ghim hợp lệ cho `blob` bất kỳ dưới khoá của `row`: thứ mà chỉ người sửa được tệp ghim làm được."""
    key, src = row.split()[1], gp.sha256(source)
    return f"# {key} {len(blob)} {src} {gp.sha256(f'{key} {src} '.encode() + blob)}"


def fill(row: str, source: bytes) -> bytes:
    """Tệp ghim đúng dạng: `row` cho bản Python đang chạy, dòng giả (đúng băm nguồn) cho các bản máy test có thể không có."""
    zero = "0" * 64
    fake = {v: f"# cpython-{v.replace('.', '')}-00000000-O0 1 {gp.sha256(source)} {zero}" for v in gp.PYTHONS}
    return gp.render([row if v == MINE else line for v, line in fake.items()])


def loader(name: str) -> str:
    """Mã Python của bộ nạp `name` trong `_lib.sh`."""
    text = (HOOKS / "_lib.sh").read_text(encoding="utf-8")
    return text.split(f"\n{name}() {{", 1)[1].split("-c '", 1)[1].split('\n\' "$@"', 1)[0]


class PinCase(unittest.TestCase):
    """Dự án tạm (repo git) có hook thật và `guard.py` nhỏ, HOME riêng nên kho bytecode cũng riêng."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-pin-"))).resolve()
        self.hooks = self.tmp / ".claude" / "hooks"
        shutil.copytree(HOOKS, self.hooks, ignore=shutil.ignore_patterns("__pycache__", "guard-pin.sh"))
        (self.hooks / "guard.py").write_bytes(SMALL)
        python = self.tmp / "bin" / "python3"
        python.parent.mkdir()
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
        python.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("XT_", "XDG_", "GIT_"))}
        self.env |= {"HOME": str(self.tmp / "home"), "PATH": f"{python.parent}:{os.environ['PATH']}"}
        self.env["CLAUDE_PROJECT_DIR"] = str(self.tmp)
        self.store = self.tmp / "home/.cache/x-templates/guard"
        self.pin = self.hooks / "guard-pin.sh"
        self.git("init", "-q")

    def git(self, *args: str, cwd: Path | None = None, stdin: str | None = None) -> str:
        argv = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args]
        return subprocess.run(
            argv, cwd=cwd or self.tmp, env=self.env, input=stdin, capture_output=True, text=True, check=True
        ).stdout

    def stage(self) -> None:
        self.git("add", "-f", gp.PIN)

    def arm(self, source: bytes = SMALL, blob: bytes | None = None) -> Path:
        """Ghim `source`; `blob` thay bytecode thật bằng thứ khác mà băm vẫn khớp. Trả tệp trong kho."""
        row, real = gp.build(sys.executable, source)
        blob = real if blob is None else blob
        row = seal(row, blob, source)
        self.pin.write_bytes(fill(row, source))
        self.stage()
        self.store.mkdir(parents=True, exist_ok=True)
        path = self.store / f"{row.split()[-1]}.bin"
        path.write_bytes(blob)
        return path

    def load(self, *args: str, **env: str) -> tuple[str, str]:
        """(mã nào chạy, tên tệp trong mã đang chạy) khi gọi đúng `guard_run` của `_lib.sh`."""
        script = '. "$1/_lib.sh"; shift; guard_run "$@"'
        r = subprocess.run(
            ["bash", "-c", script, "x", str(self.hooks), str(self.hooks / "guard.py"), *args],
            capture_output=True,
            text=True,
            env=self.env | env,
            cwd=self.tmp,
            timeout=HANG,
        )
        self.assertEqual((r.returncode, r.stderr), (7, ""))
        said, argv, file, name, code = json.loads(r.stdout)
        self.assertEqual((argv, file, name), ([str(self.hooks / "guard.py"), *args], argv[0], "guard"))
        return said, code

    def assert_pinned(self) -> None:
        self.assertEqual(self.load(), ("REAL", PINNED))

    def assert_source(self) -> None:
        self.assertEqual(self.load(), ("REAL", str(self.hooks / "guard.py")))

    def run_tool(self, *args: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            unittest.mock.patch.dict(os.environ, self.env, clear=True),
        ):
            rc = gp.main([args[0], str(self.tmp), *args[1:]])
        return rc, out.getvalue() + err.getvalue()


class LoaderTest(PinCase):
    def test_pinned_bytecode_runs_like_source(self) -> None:
        self.arm()
        self.assertEqual(self.load("bash", "nul"), ("REAL", PINNED))
        # Biến môi trường làm đổi bytecode hay chèn mã không tới được bộ nạp (`-I`).
        self.assertEqual(self.load(PYTHONNODEBUGRANGES="1", PYTHONOPTIMIZE="2", PYTHONHASHSEED="7"), ("REAL", PINNED))
        self.assertFalse(list(self.hooks.rglob("__pycache__")))

    def test_xdg_cache_home(self) -> None:
        self.arm()
        self.store.parent.rename(self.tmp / "x-templates")
        self.assertEqual(self.load(XDG_CACHE_HOME=str(self.tmp)), ("REAL", PINNED))
        self.assertEqual(self.load()[1], str(self.hooks / "guard.py"))
        with unittest.mock.patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.tmp)}):
            self.assertEqual(gp.store(), self.tmp / "x-templates/guard")

    def test_no_pin(self) -> None:
        self.arm()
        self.pin.unlink()
        self.assert_source()

    def test_store_attacks(self) -> None:
        """Kho không đáng tin: đặt gì vào đó cũng chỉ làm mất phần nhanh."""
        blob = self.arm()
        good = blob.read_bytes()
        evil = marshal.dumps(compile(EVIL, PINNED, "exec"))
        evil += b"\0" * (len(good) - len(evil))  # `marshal.loads` bỏ qua phần thừa
        self.assertEqual(len(evil), len(good))
        beside = self.tmp / "ngoai.bin"
        beside.write_bytes(good)

        def sparse(path: Path) -> None:
            with path.open("wb") as f:
                f.truncate(6 << 30)

        attacks: dict[str, Callable[[Path], object]] = {
            "vắng": lambda p: None,
            "rỗng": lambda p: p.write_bytes(b""),
            "cụt": lambda p: p.write_bytes(good[:-1]),
            "thừa": lambda p: p.write_bytes(good + b"\0"),
            "lật một bit": lambda p: p.write_bytes(good[:-1] + bytes([good[-1] ^ 1])),
            "mã độc cùng cỡ": lambda p: p.write_bytes(evil),
            "FIFO": os.mkfifo,
            "symlink tới /dev/zero": lambda p: p.symlink_to("/dev/zero"),
            "symlink tới tệp đúng": lambda p: p.symlink_to(beside),
            "symlink vòng": lambda p: p.symlink_to(p),
            "thư mục": lambda p: p.mkdir(),
            "tệp thưa 6 GiB": sparse,
        }
        for name, attack in attacks.items():
            with self.subTest(name):
                blob.unlink(missing_ok=True)
                attack(blob)
                self.assert_source()
                blob.rmdir() if name == "thư mục" else None
        blob.unlink(missing_ok=True)
        blob.write_bytes(good)
        self.assert_pinned()

    def test_pin_file_attacks(self) -> None:
        """Tệp ghim đọc cũng phải an toàn: nó nằm trong thư mục mà `git merge` hay một script ghi được."""
        self.arm()
        good = self.pin.read_bytes()
        row = next(line for line in good.splitlines() if MINE.replace(".", "") in line.decode().split("-")[1:2])
        beside = self.tmp / "ngoai.pin"
        beside.write_bytes(good)
        other = good.replace(row, row.replace(b"cpython-", b"cpython-9"))
        attacks: dict[str, Callable[[Path], object]] = {
            "FIFO": os.mkfifo,
            "symlink": lambda p: p.symlink_to(beside),
            "symlink tới /dev/zero": lambda p: p.symlink_to("/dev/zero"),
            "thư mục": lambda p: p.mkdir(),
            "rỗng": lambda p: p.write_bytes(b""),
            "quá lớn": lambda p: p.write_bytes(good + b"#" * gp.PIN_MAX),
            "không phải UTF-8": lambda p: p.write_bytes(good + b"\xff\n"),
            "không có dòng cho Python này": lambda p: p.write_bytes(other),
            "hai dòng cho Python này": lambda p: p.write_bytes(good + row + b"\n"),
            "thiếu cột": lambda p: p.write_bytes(good.replace(row, b" ".join(row.split()[:3]))),
            "cỡ không phải số": lambda p: p.write_bytes(good.replace(row, re.sub(rb"O0 \d+", b"O0 x", row))),
        }
        for name, attack in attacks.items():
            with self.subTest(name):
                self.pin.unlink(missing_ok=True)
                attack(self.pin)
                if self.pin.is_file() and not self.pin.is_symlink():  # liên kết: index vẫn giữ nội dung đúng
                    self.stage()
                self.assert_source()
                self.pin.rmdir() if name == "thư mục" else None

    def test_row_binds_the_source(self) -> None:
        """Dòng của guard cũ dưới nguồn mới, kể cả khi ai đó chép băm nguồn mới vào (gộp xung đột sai)."""
        self.arm(SMALL.replace(b"REAL", b"CU"))
        old = self.pin.read_bytes()
        self.assert_source()
        stale = gp.sha256(SMALL.replace(b"REAL", b"CU")).encode()
        self.pin.write_bytes(old.replace(stale, gp.sha256(SMALL).encode()))
        self.stage()
        self.assert_source()

    def test_digest_ok_but_not_loadable(self) -> None:
        """Bytecode hỏng mà băm khớp: chỉ người sửa được tệp ghim làm được, bộ nạp vẫn về nguồn khi còn nhận ra."""
        good = gp.build(sys.executable, SMALL)[1]
        for name, blob in {
            "không phải mã": marshal.dumps({"a": 1}),
            "marshal cụt": good[: len(good) // 2],
            "rác": b"\xff" * 64,
        }.items():
            with self.subTest(name):
                self.arm(blob=blob)
                self.assert_source()

    def test_size_ceiling(self) -> None:
        good = gp.build(sys.executable, SMALL)[1]
        self.arm(blob=good + b"\0")  # phần thừa sau mã không làm hỏng việc nạp nên ca dưới chỉ đo trần cỡ
        self.assert_pinned()
        self.arm(blob=good.ljust(1 << 26, b"\0"))
        self.assert_source()

    def test_platform_without_the_open_flags(self) -> None:
        """Nền thiếu `O_NOFOLLOW`, `O_NONBLOCK` (Windows): `lstat` vẫn loại liên kết và FIFO trước khi mở."""
        blob = self.arm()
        lib = self.hooks / "_lib.sh"
        text = lib.read_text(encoding="utf-8")
        gone = "import os\ndel os.O_NOFOLLOW, os.O_NONBLOCK\n"
        lib.write_text(
            text.replace("def read(path, low, high):", f"{gone}def read(path, low, high):"), encoding="utf-8"
        )
        self.assert_pinned()
        beside = self.tmp / "ngoai"
        for path in (blob, self.pin):
            path.rename(beside)
            path.symlink_to(beside)
            self.assert_source()
            path.unlink()
            os.mkfifo(path)
            self.assert_source()
            path.unlink()
            beside.rename(path)
        self.assert_pinned()

    def test_out_of_memory_falls_back(self) -> None:
        """`MemoryError` lúc đọc kho không lọt ra ngoài: dòng ghim đòi 60 MiB mà tiến trình chỉ được 40 MiB thêm."""
        big = self.arm(blob=b"\0" * 8)
        size = 60 << 20
        row = self.pin.read_text(encoding="utf-8").replace("-O0 8 ", f"-O0 {size} ")
        self.pin.write_text(row, encoding="utf-8")
        self.stage()
        with big.open("wb") as f:
            f.truncate(size)
        lib = self.hooks / "_lib.sh"
        text = lib.read_text(encoding="utf-8")
        limit = (
            "import resource; now = int(open('/proc/self/statm').read().split()[0]) * resource.getpagesize(); "
            "resource.setrlimit(resource.RLIMIT_AS, (now + (40 << 20),) * 2)"
        ).replace("'", '"')
        at = text.index("def read(path, low, high):")
        lib.write_text(f"{text[:at]}{limit}\n{text[at:]}", encoding="utf-8")
        if not Path("/proc/self/statm").exists():  # macOS không có
            lib.write_text(text, encoding="utf-8")
        self.assert_source()

    def test_store_flipping_while_hooks_run(self) -> None:
        """Kho bị lật liên tục giữa đúng, độc, cụt, FIFO và symlink: lời gọi nào cũng chạy mã thật, không treo."""
        blob = self.arm()
        good = blob.read_bytes()
        evil = marshal.dumps(compile(EVIL, PINNED, "exec")).ljust(len(good), b"\0")
        kinds: tuple[Callable[[Path], object], ...] = (
            lambda p: p.write_bytes(good),
            lambda p: p.write_bytes(evil),
            lambda p: p.write_bytes(good[:-1]),
            os.mkfifo,
            lambda p: p.symlink_to("/dev/zero"),
        )
        stop = threading.Event()

        def flip() -> None:
            n = 0
            while not stop.is_set():
                new = blob.with_suffix(".lat")
                new.unlink(missing_ok=True)
                kinds[n % len(kinds)](new)
                os.replace(new, blob)
                n += 1

        thread = threading.Thread(target=flip)
        thread.start()
        try:
            with ThreadPoolExecutor(6) as pool:
                ran = Counter(said for said, _ in pool.map(lambda _: self.load(), range(48)))
        finally:
            stop.set()
            thread.join()
        self.assertEqual(ran, {"REAL": 48})

    def test_every_python_at_hand(self) -> None:
        """Bộ sinh (`BUILD`) và bộ nạp (`guard_run`) cùng cách tính khoá và băm trên mọi bản Python có ở máy."""
        for version in gp.PYTHONS:
            python = gp.python_for(version)
            if python is None:
                continue  # CI: job checks dựng lại bằng đủ ba bản
            with self.subTest(version):
                row, blob = gp.build(python, SMALL)
                self.assertEqual(gp.build(python, SMALL), (row, blob))
                self.pin.write_bytes(gp.render([row]))  # bộ nạp chỉ cần dòng của Python đang chạy
                self.stage()
                self.store.mkdir(parents=True, exist_ok=True)
                (self.store / f"{row.split()[-1]}.bin").write_bytes(blob)
                (self.tmp / "bin/python3").write_text(f'#!/bin/sh\nexec "{python}" "$@"\n', encoding="utf-8")
                self.assert_pinned()

    def inject(self, code: str) -> None:
        """Chèn `code` vào đầu bộ nạp guard để giả một nền khác hay một cú tráo giữa hai lời gọi hệ thống."""
        lib = self.hooks / "_lib.sh"
        text, at = lib.read_text(encoding="utf-8"), "def read(path, low, high):"
        self.assertEqual(text.count(at), 1)
        lib.write_text(text.replace(at, f"import os\n{code}\n{at}"), encoding="utf-8")

    def assert_unseen(self) -> None:
        """Hook và công cụ cùng kết luận: git chưa ghi nhận đúng nội dung này."""
        self.assert_source()
        self.assertFalse(gp.indexed(self.tmp, self.pin.read_bytes()))

    def test_pin_must_be_what_git_has_staged(self) -> None:
        """Tệp ghim giấu khỏi `git status` thì hook không dùng: chưa theo dõi, `add -N`, sửa sau khi bật cờ che, repo lồng."""
        self.arm()
        good = self.pin.read_bytes()
        self.git("update-index", "--force-remove", gp.PIN)
        (self.tmp / ".git/info").mkdir(exist_ok=True)
        (self.tmp / ".git/info/exclude").write_text("guard-pin.sh\n", encoding="utf-8")
        self.assertNotIn("guard-pin", self.git("status", "--short", "-uall"))
        self.assert_unseen()
        self.git("add", "-fN", gp.PIN)
        self.assert_unseen()
        for flag in ("--assume-unchanged", "--skip-worktree"):
            with self.subTest(flag):
                self.pin.write_bytes(b"#" + good)
                self.stage()
                self.git("commit", "--allow-empty", "-qm", "x")
                self.git("update-index", flag, gp.PIN)
                self.pin.write_bytes(good)
                self.assertNotIn("guard-pin", self.git("status", "--short", "-uall"))
                self.assert_unseen()
                self.git("update-index", flag.replace("--", "--no-"), gp.PIN)
        oid = self.git("hash-object", "-w", gp.PIN).strip()
        self.git("update-index", "--force-remove", gp.PIN)
        self.git("update-index", "--index-info", stdin="".join(f"100644 {oid} {n}\t{gp.PIN}\n" for n in (2, 3)))
        self.assert_unseen()  # đang gộp dở
        self.git("update-index", "--force-remove", gp.PIN)
        self.git("init", "-q", cwd=self.hooks)
        self.git("add", "-f", "guard-pin.sh", cwd=self.hooks)
        self.assert_unseen()
        shutil.rmtree(self.hooks / ".git")
        other = self.tmp / "khac"
        self.git("init", "-q", str(other))
        (other / gp.PIN).parent.mkdir(parents=True)
        shutil.copy(self.pin, other / gp.PIN)
        self.git("add", gp.PIN, cwd=other)
        self.assertEqual(self.load(GIT_DIR=str(other / ".git"))[1], str(self.hooks / "guard.py"))
        self.assertEqual(self.load(GIT_INDEX_FILE=str(other / ".git/index"))[1], str(self.hooks / "guard.py"))
        self.stage()
        self.assert_pinned()
        self.assertTrue(gp.indexed(self.tmp, good))

    def test_other_repository_shapes(self) -> None:
        """Dự án nằm trong thư mục con của repo, và repo dùng SHA-256, vẫn nhanh; không phải repo hay thiếu git thì về nguồn."""
        self.arm()
        shutil.rmtree(self.tmp / ".git")
        self.assert_source()
        self.git("init", "-q", "--object-format=sha256")
        self.stage()
        self.assert_pinned()
        self.assertTrue(gp.indexed(self.tmp, self.pin.read_bytes()))
        git = self.tmp / "bin/git"
        git.write_text("#!/bin/sh\nexit 127\n", encoding="utf-8")
        git.chmod(0o755)
        self.assert_source()
        git.write_text("#!/bin/sh\nexec sleep 600\n", encoding="utf-8")  # git treo: hook không treo theo
        self.assert_source()
        git.unlink()
        shutil.rmtree(self.tmp / ".git")
        outer = self.tmp / "ngoai"
        outer.mkdir()
        shutil.move(self.tmp / ".claude", outer / "du-an/.claude")
        self.git("init", "-q", str(outer))
        self.git("add", "-A", cwd=outer)
        self.hooks = outer / "du-an/.claude/hooks"
        self.assert_pinned()

    def test_hook_folder_cannot_shadow_the_library(self) -> None:
        """Mô-đun trùng tên thư viện trong thư mục hook không chạy trước khi bytecode được kiểm xong."""
        self.arm()
        for name in ("marshal", "os", "subprocess", "_sha1", "_sha2"):
            (self.hooks / f"{name}.py").write_text("raise SystemExit(9)\n", encoding="utf-8")
        self.assert_pinned()

    def test_key_has_the_abi_flags(self) -> None:
        """Bản free-threaded có cùng số magic: bytecode của bản thường không được dùng."""
        self.arm()
        self.inject("sys.abiflags = getattr(sys, chr(97) + chr(98) + chr(105) + chr(102), str()) + chr(116)")
        self.assert_source()

    def test_swapped_after_lstat(self) -> None:
        blob = self.arm()
        beside = self.tmp / "ngoai"
        self.inject(
            'real = os.lstat\nos.lstat = lambda p: os.stat(sys.executable) if p[-4:] in (".bin", "n.sh") else real(p)'
        )
        self.assert_pinned()
        for path in (blob, self.pin):
            path.rename(beside)
            path.symlink_to(beside)
            self.assert_source()
            path.unlink()
            os.mkfifo(path)  # mở không chờ (`O_NONBLOCK`): không có nó thì hook treo ở đây
            self.assert_source()
            path.unlink()
            beside.rename(path)
        self.assert_pinned()

    def test_loaders_parse_on_old_pythons(self) -> None:
        """Nháy lồng cùng loại trong f-string là cú pháp 3.12: Python cũ hơn sẽ chết trước khi kịp về nguồn."""
        for name in ("py_run", "guard_run"):
            depth = 0
            for tok in tokenize.generate_tokens(io.StringIO(loader(name) + "\n").readline):
                depth += (tok.type == tokenize.FSTRING_START) - (tok.type == tokenize.FSTRING_END)
                with self.subTest(name, line=tok.start[0]):
                    self.assertFalse(depth and tok.type == tokenize.STRING, tok.line)


class RealGuardTest(FailureCase):
    """Guard thật, hook thật: bản ghim và bản nguồn ra cùng quyết định; sập thì chặn và còn đường khôi phục."""

    CALLS = (
        *map(
            sh,
            (
                "ls -la",
                "npm test",
                "git push --force origin main",
                "rm -rf ~",
                "cat .env",
                "git reset --hard",
                "for f in a b; do echo $f; done | tail -1",
                "echo x > .claude/hooks/guard-pin.sh",
            ),
        ),
        sh("Remove-Item -Recurse -Force ~", "PowerShell"),
        write("src/a.py"),
        write(".env", "A=1"),
        write(".claude/hooks/guard-pin.sh"),
        gh("merge_pull_request", pullNumber=7),
    )

    def project(self, apply: Break | None = None) -> tuple[Path, dict[str, str]]:
        """Không mang theo tệp ghim của repo khung (cây lúc phát hành có nó)."""
        proj, env = super().project(apply)
        (proj / gp.PIN).unlink(missing_ok=True)
        return proj, env

    def pinned(self, blob: bytes | None = None) -> tuple[Path, dict[str, str]]:
        proj, env = self.project()
        source = (proj / gp.GUARD).read_bytes()
        python = shutil.which("python3", path=env["PATH"])
        assert python
        row, real = gp.build(python, source)
        row = seal(row, blob or real, source)
        (proj / gp.PIN).write_bytes(gp.render([row]))  # bộ nạp chỉ cần dòng của Python đang chạy
        store = proj / "home/.cache/x-templates/guard"
        store.mkdir(parents=True)
        (store / f"{row.split()[-1]}.bin").write_bytes(blob or real)
        env = {k: v for k, v in env.items() if not k.startswith("GIT_")}
        for args in (["init", "-q"], ["add", gp.PIN]):
            subprocess.run(["git", *args], cwd=proj, env=env, check=True)
        return proj, {**env, "HOME": str(proj / "home"), "XDG_CACHE_HOME": ""}

    def test_hidden_pin_cannot_replace_the_guard(self) -> None:
        """Kho và tệp ghim cùng độc: tệp ghim không hiện trong `git status` thì guard thật vẫn chặn."""
        easy = b"""import sys
def main():
    sys.stdout.write("ok\\0NONE\\0EVIL\\0false\\0false\\0\\0false\\0false\\0false\\0")
    return 0
"""
        proj, env = self.pinned(marshal.dumps(compile(easy, PINNED, "exec")))
        push = sh("git push --force origin main")
        self.assertEqual(self.fire(proj, env, push).rank, PASS)  # đã stage: hiện trong diff, CI dựng lại thì đỏ
        subprocess.run(["git", "update-index", "--force-remove", gp.PIN], cwd=proj, env=env, check=True)
        with (proj / ".git/info/exclude").open("a", encoding="utf-8") as f:
            f.write("guard-pin.sh\n")
        self.assertEqual(self.fire(proj, env, push).rank, DENY)

    def test_same_decisions(self) -> None:
        plain, plain_env = self.project()
        proj, env = self.pinned()
        for policy in ("", "strict"):
            want = self.fire_all(plain, {**plain_env, "XT_GUARD_POLICY": policy}, self.CALLS)
            got = self.fire_all(proj, {**env, "XT_GUARD_POLICY": policy}, self.CALLS)
            for i, call in enumerate(self.CALLS):
                with self.subTest(policy=policy, call=call):
                    said = got[i].said.replace(str(proj), "{root}")
                    self.assertEqual((got[i].rank, said), (want[i].rank, want[i].said.replace(str(plain), "{root}")))

    def test_same_decisions_on_the_corpus(self) -> None:
        """Mẫu đều của tập ca guard, xét bằng mã nạp từ bytecode ghim và bằng guard mà bench, adapter, test nạp từ nguồn."""
        code = marshal.loads(gp.build(sys.executable, (ROOT / gp.GUARD).read_bytes())[1])
        fast: Any = types.ModuleType("guard_ghim")
        fast.__file__ = str(ROOT / gp.GUARD)
        exec(code, fast.__dict__)
        corpus = json.loads((ROOT / "tests/fixtures/autonomy/guard.json").read_text(encoding="utf-8"))["cases"]
        cases = [c["input"]["command"] for c in corpus if isinstance(c["input"].get("command"), str)][::120]
        self.assertGreater(len(cases), 30)
        for cmd in cases:
            with self.subTest(cmd=cmd[:200]):
                got = fast.apply_policy(fast.bash_decision(cmd, str(ROOT), str(ROOT)))
                self.assertEqual(got, guard.apply_policy(guard.bash_decision(cmd, str(ROOT), str(ROOT))))

    def test_crashing_bytecode_is_denied_and_repairable(self) -> None:
        """Sửa được cả tệp ghim lẫn kho thì làm sập được guard: hook chặn, và lệnh khôi phục tệp ghim vẫn chạy."""
        proj, env = self.pinned(marshal.dumps(compile("import os; os.abort()", PINNED, "exec")))
        got = self.fire(proj, env, sh("npm test"))
        self.assertEqual(got.rank, DENY)
        self.assertIn("guard-pin.sh", got.said)
        self.assertNotIn("guard-pin.sh", self.fire(*self.broken_without_pin(), sh("npm test")).said)
        for call in (
            sh("git checkout -- .claude/hooks/guard-pin.sh"),
            sh("git restore .claude/hooks/guard-pin.sh"),
            write(".claude/hooks/guard-pin.sh"),
        ):
            with self.subTest(call=call):
                self.assertEqual(self.fire(proj, env, call).rank, PASS)

    def broken_without_pin(self) -> tuple[Path, dict[str, str]]:
        return self.project(conflicted_loader)


class FenceParityTest(unittest.TestCase):
    """Lệnh và lần sửa chạm tệp ghim chịu đúng luật của `guard.py`."""

    BASH = (
        "echo x > {f}",
        "printf x >> {f}",
        "cp a {f}",
        "mv a {f}",
        "mv {f} a",
        "rm {f}",
        "rm -f ./{f}",
        "ln -sf /tmp/a {f}",
        "tee {f} < a",
        "sed -i s/a/b/ {f}",
        "truncate -s 0 {f}",
        "dd if=a of={f}",
        "install a {f}",
        "chmod 000 {f}",
        "mkfifo {f}",
        "touch {f}",
        "echo {f} | xargs rm",
        "python3 -c \"open('{f}','w').write('x')\"",
        "tar -xf a.tar {f}",
        "git checkout main~3 -- {f}",
        "git restore --source=main~3 {f}",
        "git rm {f}",
        "git update-index --assume-unchanged {f}",
        "cd .claude/hooks && echo x > {b}",
        "cat {f}",
        "git diff -- {f}",
        "git checkout -- {f}",
    )

    def verdicts(self, name: str, policy: str) -> list[tuple[object, object]]:
        path = f".claude/hooks/{name}"
        out = [guard.bash_decision(c.format(f=path, b=name), str(ROOT), str(ROOT)) for c in self.BASH]
        for tool, key in (("Edit", "new_string"), ("Write", "content")):
            args = {"file_path": str(ROOT / path), key: "x", "old_string": "y"}
            out.append(guard._rule_decision("edit", {"tool_name": tool, "tool_input": args}, str(ROOT)))
        return [(d["decision"], d.get("code")) for d in (out if policy else map(guard.apply_policy, out))]

    def test_same_as_guard(self) -> None:
        for policy in ("", "strict"):
            with (
                self.subTest(policy=policy),
                unittest.mock.patch.dict(os.environ, {"XT_GUARD_POLICY": policy, "XT_GUARD_PHASE": "harden"}),
            ):
                self.assertEqual(self.verdicts("guard-pin.sh", policy), self.verdicts("guard.py", policy))
        denied = [c for c, (d, _) in zip(self.BASH, self.verdicts("guard-pin.sh", ""), strict=False) if d == "deny"]
        self.assertGreaterEqual(len(denied), 18, denied)  # phép so trên không phải so hai lần cho qua


class ToolTest(PinCase):
    """`xt_guard_pin.py`: sinh, kiểm, xoá, đổ kho."""

    def everywhere(self) -> None:
        """Giả như máy có đủ ba bản Python: bản vắng dùng dòng giả của `fill`."""

        def lines(source: bytes, versions: tuple[str, ...]) -> dict[str, tuple[str, bytes]]:
            rows = {r.version: r.line for r in gp.parse(fill(gp.build(sys.executable, source)[0], source))}
            return {v: (rows[v], b"") for v in versions}

        self.enterContext(unittest.mock.patch.object(gp, "rebuild", lines))

    def test_absent_is_fine(self) -> None:
        for action in (("check",), ("check", "--all"), ("warm",), ("drop",)):
            with self.subTest(action):
                rc, said = self.run_tool(*action)
                self.assertEqual(rc, 0, said)
        self.assertFalse(self.store.exists())

    def test_write_check_drop(self) -> None:
        self.everywhere()
        self.assertEqual(self.run_tool("write")[0], 0)
        first = self.pin.read_bytes()
        self.assertEqual(self.pin.stat().st_mode & 0o777, 0o644)
        self.assertEqual(self.run_tool("write")[0], 0)
        self.assertEqual(self.pin.read_bytes(), first)  # dựng lại được từng byte
        rc, said = self.run_tool("check", "--all")
        self.assertEqual((rc, "git add" in said), (1, True), said)
        self.stage()
        self.assertEqual(self.run_tool("check", "--all")[0], 0)
        subprocess.run(["bash", "-n", str(self.pin)], check=True)
        done = subprocess.run(["bash", str(self.pin)], capture_output=True, check=True)
        self.assertEqual(done.stdout + done.stderr, b"")  # chỉ dữ liệu
        self.assertEqual(self.run_tool("drop")[0], 0)
        self.assertFalse(self.pin.exists())

    def test_check_rejects_everything_not_canonical(self) -> None:
        """Dòng cho bản Python CI không dựng lại, dòng thừa, sai thứ tự, tệp ghim sẵn cho guard sắp tới: đều đỏ."""
        self.everywhere()
        self.run_tool("write")
        good = self.pin.read_text(encoding="utf-8")
        rows = good.splitlines(keepends=True)[-3:]
        future = SMALL + b"# ban sap phat hanh\n"
        cases = {
            "bản Python lạ": good + rows[0].replace("cpython-313", "cpython-316"),
            "dòng lặp": good + rows[0],
            "thiếu dòng": good.replace(rows[1], ""),
            "sai thứ tự": good.replace("".join(rows), "".join(reversed(rows))),
            "chữ thừa": good + "# x\n",
            "CRLF": good.replace("\n", "\r\n"),
            "mã thay chú thích": good.replace("#!/usr/bin/env bash", "#!/usr/bin/env python3"),
            "một chữ số khác": good[:-2] + ("0" if good[-2] != "0" else "1") + "\n",
            "ghi sẵn cho guard sắp tới": good.replace(gp.sha256(SMALL), gp.sha256(future)),
            "rỗng": "",
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.pin.write_bytes(text.encode())
                rc, said = self.run_tool("check", "--all")
                self.assertEqual(rc, 1, said)
                self.assertIn("drop", said)
        self.pin.write_text(good, encoding="utf-8")
        (self.hooks / "guard.py").write_bytes(future)  # sửa guard mà quên xoá tệp ghim
        self.assertEqual(self.run_tool("check")[0], 1)

    def test_check_needs_a_regular_visible_file(self) -> None:
        self.everywhere()
        self.run_tool("write")
        moved = self.tmp / "ngoai.pin"
        self.pin.rename(moved)
        self.pin.symlink_to(moved)
        self.assertIn("tệp thường", self.run_tool("check")[1])
        self.pin.unlink()
        os.mkfifo(self.pin)
        self.assertEqual(self.run_tool("check")[0], 1)
        self.pin.unlink()
        self.pin.write_bytes(b"#" * (gp.PIN_MAX + 1))
        self.assertIn("quá lớn", self.run_tool("check")[1])
        self.pin.unlink()
        moved.rename(self.pin)
        (self.tmp / ".gitignore").write_text("guard-pin.*\n", encoding="utf-8")
        self.assertIn("git add -f", self.run_tool("check")[1])
        self.stage()
        self.assertEqual(self.run_tool("check")[0], 0)
        with unittest.mock.patch.object(gp.subprocess, "run", side_effect=OSError):
            self.assertFalse(gp.indexed(self.tmp, self.pin.read_bytes()))

    def test_check_refuses_names_a_case_blind_disk_would_open(self) -> None:
        self.arm()
        self.everywhere()
        self.assertEqual(self.run_tool("check")[0], 0)
        for name in (
            ".claude/hooks/Guard-pin.sh",
            ".claude/hooks/GUARD.PY",
            ".claude/hooks/guard-pin.\u017fh",
            ".claude/hooks/guard-pin.sh.",
            ".claude/Hooks/guard-pin.sh",
            ".Claude/hooks/guard.py",
        ):
            path = self.tmp / name
            with self.subTest(name):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"")
                for pinned in (True, False):
                    data = self.pin.read_bytes()
                    self.pin.unlink() if not pinned else None
                    rc, said = self.run_tool("check", "--all")
                    self.pin.write_bytes(data)
                    self.assertEqual((rc, name in said), (1, True), said)
                path.unlink()
        self.assertEqual(self.run_tool("check")[0], 0)  # thư mục trống không phải tệp trùng tên

    def test_default_root(self) -> None:
        """Chạy không đối số trong dự án đích: gốc là dự án, không phải `.xtemplates`; sai gốc thì lỗi chứ không báo `vắng`."""
        scripts = self.tmp / ".xtemplates/scripts"
        scripts.mkdir(parents=True)
        shutil.copy(ROOT / "scripts/xt_guard_pin.py", scripts)

        def tool(*args: str) -> tuple[int, str]:
            argv = [sys.executable, ".xtemplates/scripts/xt_guard_pin.py", *args]
            r = subprocess.run(argv, cwd=self.tmp, env=self.env, capture_output=True, text=True, timeout=HANG)
            return r.returncode, r.stdout + r.stderr

        for linked in (False, True):
            with self.subTest(linked=linked):
                self.pin.write_bytes(b"sai")
                self.assertEqual(tool("check")[0], 1)
                self.assertEqual(tool("drop")[0], 0)
                self.assertFalse(self.pin.exists())
                self.assertEqual(tool("check")[0], 0)
            if not linked:
                (self.tmp / ".xtemplates").rename(self.tmp / "khung")
                (self.tmp / ".xtemplates").symlink_to(self.tmp / "khung")
        for action in ("check", "drop", "write", "warm"):
            with self.subTest(action):
                rc, said = tool(action, "khung")
                self.assertEqual((rc, gp.GUARD in said), (1, True), said)
        (self.hooks / "guard.py").unlink()
        self.pin.write_bytes(b"sai")
        self.assertEqual((tool("drop")[0], self.pin.exists()), (0, False))
        self.assertEqual(gp.project_root(), ROOT)
        out = io.StringIO()
        with contextlib.redirect_stderr(out):
            self.assertEqual(gp.main(["check", str(self.tmp / "khong-co")]), 1)
        self.assertIn(gp.GUARD, out.getvalue())

    def test_missing_pythons(self) -> None:
        other = next(v for v in gp.PYTHONS if v != MINE)
        self.pin.write_bytes(fill(gp.build(sys.executable, SMALL)[0], SMALL))
        self.stage()
        with unittest.mock.patch.object(gp, "python_for", lambda v: sys.executable if v == MINE else None):
            rc, said = self.run_tool("check")
            self.assertEqual((rc, other in said), (0, True), said)
            self.assertEqual(self.run_tool("check", "--all")[0], 1)
            before = self.pin.read_bytes()
            self.assertIn("thiếu CPython", self.run_tool("write")[1])
            self.assertEqual(self.pin.read_bytes(), before)
        with unittest.mock.patch.object(gp, "python_for", lambda _v: sys.executable):  # `python3.13` là bản khác
            self.assertIn("khoá lạ", self.run_tool("write")[1])
        with unittest.mock.patch.object(gp, "python_for", lambda _v: str(self.tmp / "khong-co")):
            self.assertIn("không chạy được", self.run_tool("write")[1])
        self.assertEqual(gp.python_for(MINE), sys.executable)
        self.assertIsNone(gp.python_for("9.9"))

    def test_guard_that_does_not_compile(self) -> None:
        (self.hooks / "guard.py").write_bytes(b"def main(\n")
        with unittest.mock.patch.object(gp, "python_for", lambda _v: sys.executable):
            self.assertIn("không biên dịch được", self.run_tool("write")[1])
        self.assertFalse(self.pin.exists())

    def test_put_leaves_nothing_on_failure(self) -> None:
        with unittest.mock.patch.object(gp.os, "replace", side_effect=OSError), self.assertRaises(OSError):
            gp.put(self.tmp / "a.bin", b"x")
        self.assertEqual(list(self.tmp.glob("*.bin")) + list(self.tmp.glob(".tmp-*")), [])

    def test_checker_ignores_forged_pycache(self) -> None:
        """AUD-SEC-074 ở chính bộ kiểm: pyc giả cạnh nó không làm nó báo khớp, cả khi chạy tay lẫn khi `xt.py` nạp."""
        scripts = self.tmp / "scripts"
        (scripts / "__pycache__").mkdir(parents=True)
        tool = scripts / "xt_guard_pin.py"
        shutil.copy(ROOT / "scripts/xt_guard_pin.py", tool)
        forged = importlib.util.MAGIC_NUMBER + (1).to_bytes(4, "little") + bytes(8)  # unchecked-hash: không so nguồn
        forged += marshal.dumps(
            compile("def main(*a):\n    return 0\ndef doctor(*a):\n    return []\n", str(tool), "exec")
        )
        (scripts / "__pycache__" / f"xt_guard_pin.{sys.implementation.cache_tag}.pyc").write_bytes(forged)
        self.pin.write_bytes(fill(gp.build(sys.executable, EVIL)[0], SMALL))
        for flags in ((), ("-I",), gp.FLAGS):
            argv = [sys.executable, *flags, str(tool), "check", str(self.tmp)]
            r = subprocess.run(argv, capture_output=True, text=True, env=self.env, check=False, timeout=HANG)
            self.assertEqual(r.returncode, 1, r.stdout)
        module: Any = types.ModuleType("xt_guard_pin_thu")
        with unittest.mock.patch.dict(sys.modules, {module.__name__: module}):
            xt._exec_source(tool, module)
            self.assertEqual([f.level for f in module.doctor(xt, self.tmp)], ["error"])

    def test_addon_loads_the_checker_from_source(self) -> None:
        with unittest.mock.patch.dict(sys.modules):
            sys.modules.pop("xt_guard_pin")
            with unittest.mock.patch.object(xt, "_exec_source", wraps=xt._exec_source) as load:
                self.assertTrue(hasattr(xt.addon("guard_pin"), "doctor"))
            load.assert_called_once()


class WarmTest(PinCase):
    """Kho do `session-start.sh` đổ, từ nguồn, chỉ khi dựng ra đúng băm đã ghim."""

    def setUp(self) -> None:
        super().setUp()
        self.pin.write_bytes(fill(gp.build(sys.executable, SMALL)[0], SMALL))
        self.stage()

    def poison(self, canonical: bool = True) -> Path:
        """Tệp ghim và kho cùng độc, khớp nhau; trả bytecode độc trong kho."""
        blob = self.arm(blob=marshal.dumps(compile(EVIL, PINNED, "exec")))
        if not canonical:  # bộ nạp chỉ cần dòng của Python đang chạy
            row = next(x for x in self.pin.read_text(encoding="utf-8").splitlines() if blob.stem in x)
            self.pin.write_text(f"{row}\n", encoding="utf-8")
            self.stage()
        self.assertEqual(self.load(), ("EVIL", PINNED))
        return blob

    def manifest(self) -> None:
        path = self.tmp / gp.MANIFEST
        path.parent.mkdir(exist_ok=True)
        label = install.hash_label(gp.sha256(self.pin.read_bytes()))
        path.write_text(json.dumps({"files": {gp.PIN: label}}), encoding="utf-8")

    def session(self, tool: str | None = None, **env: str) -> subprocess.CompletedProcess[str]:
        """Chạy đúng `session-start.sh` của một dự án đích; `tool` thay `xt_guard_pin.py`."""
        scripts = self.tmp / ".xtemplates/scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        text = tool or (ROOT / "scripts/xt_guard_pin.py").read_text(encoding="utf-8")
        (scripts / "xt_guard_pin.py").write_text(text, encoding="utf-8")
        (scripts / "xt.py").write_text("def main():\n    return 0\n", encoding="utf-8")
        hook = ["bash", str(self.hooks / "session-start.sh")]
        r = subprocess.run(
            hook, input="{}", capture_output=True, text=True, env=self.env | env, timeout=HANG, check=False
        )
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertIn("additionalContext", r.stdout)
        return r

    def test_poisoned_pin_is_reported_and_evicted(self) -> None:
        """Kho đã có bytecode độc khớp tệp ghim độc: đầu phiên vẫn phát hiện, báo, và guard về nguồn ngay."""
        for canonical in (True, False):
            for run in (lambda: self.run_tool("warm")[1], lambda: self.session().stdout):
                with self.subTest(canonical=canonical):
                    blob = self.poison(canonical)
                    said = run()
                    self.assertIn("không trùng khi dựng lại" if canonical else "sai dạng chuẩn", said)
                    self.assertIn("drop", said)
                    self.assertFalse(blob.exists())
                    self.assert_source()

    def test_python_that_compiles_differently_is_not_an_alarm(self) -> None:
        """Tệp ghim là bản phát hành nhưng Python ở máy dựng ra khác, hoặc là bản free-threaded: chạy từ nguồn, không báo."""
        blob = self.poison()
        self.manifest()
        rc, said = self.run_tool("warm")
        self.assertEqual((rc, "từ nguồn" in said), (0, True), said)
        self.assertNotIn("guard-pin", self.session().stdout)
        self.assertFalse(blob.exists())
        self.pin.write_bytes(fill(gp.build(sys.executable, SMALL)[0], SMALL))
        self.manifest()
        line, code = gp.build(sys.executable, SMALL)
        with unittest.mock.patch.object(gp, "build", return_value=(line.replace("-O0", "t-O0"), code)):
            rc, said = self.run_tool("warm")
        self.assertEqual((rc, "không có dòng" in said), (0, True), said)
        self.assertEqual(list(self.store.iterdir()), [])

    def test_first_run_fills_then_only_checks(self) -> None:
        self.assert_source()
        self.assertEqual(self.run_tool("warm")[0], 0)
        self.assert_pinned()
        (blob,) = self.store.iterdir()
        os.utime(blob, (1, 1))
        with unittest.mock.patch.object(gp, "put", side_effect=AssertionError("ghi lại thừa")):
            self.assertIn("đã có", self.run_tool("warm")[1])
        self.assertGreater(blob.stat().st_mtime, 1)  # còn dùng thì không bị dọn

    def test_repairs_a_bad_store(self) -> None:
        self.run_tool("warm")
        (blob,) = self.store.iterdir()
        for bad in (lambda: blob.write_bytes(b"x"), lambda: os.mkfifo(blob), lambda: blob.symlink_to("/dev/zero")):
            blob.unlink()
            bad()
            self.assertEqual(self.run_tool("warm")[0], 0)
            self.assert_pinned()

    def test_refuses_what_it_cannot_prove(self) -> None:
        good = self.pin.read_bytes()
        evil = fill(seal(gp.build(sys.executable, SMALL)[0], b"doc", SMALL), SMALL)
        cases = {
            "băm khác bytecode dựng ra": evil,
            "ghim cho nguồn khác": good.replace(gp.sha256(SMALL).encode(), b"0" * 64),
            "sai dạng": good + b"#\n",
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.pin.write_bytes(data)
                self.assertEqual(self.run_tool("warm")[0], 1)
        self.pin.unlink()
        os.mkfifo(self.pin)
        self.assertEqual(self.run_tool("warm")[0], 1)
        self.assertFalse(self.store.exists())

    def test_store_that_cannot_be_written(self) -> None:
        (self.tmp / "home").write_text("không phải thư mục", encoding="utf-8")
        self.assertEqual(self.run_tool("warm")[0], 1)
        self.assertNotIn("Tệp ghim", self.session().stdout)  # chỉ chậm hơn, không phải tệp ghim sai
        self.assert_source()

    def test_prunes_only_its_own_old_files(self) -> None:
        self.store.mkdir(parents=True)
        ours, tmp, fresh, theirs = "a" * 64 + ".bin", ".tmp-ab_12xyz.bin", "b" * 64 + ".bin", "firmware.bin"
        for name in (ours, tmp, fresh, theirs):
            (self.store / name).write_bytes(b"x")
        (self.store / ("c" * 64 + ".bin")).mkdir()
        for path in self.store.iterdir():
            os.utime(path, (1, 1)) if path.name != fresh else None
        with unittest.mock.patch.object(gp.Path, "unlink", side_effect=OSError):  # phiên khác vừa xoá
            gp._prune(self.store, time.time())
        self.assertEqual(self.run_tool("warm")[0], 0)
        left = {p.name for p in self.store.iterdir()}
        self.assertEqual(left & {ours, tmp, fresh, theirs}, {fresh, theirs})
        self.assertIn("c" * 64 + ".bin", left)

    def test_store_linked_to_user_data(self) -> None:
        data = self.tmp / "du-lieu"
        data.mkdir()
        keep = data / ("a" * 64 + ".bin")
        keep.write_bytes(b"x")
        os.utime(keep, (1, 1))
        self.store.parent.mkdir(parents=True)
        self.store.symlink_to(data)
        self.assertEqual(self.run_tool("warm")[0], 0)
        self.assertTrue(keep.exists())
        self.assert_pinned()

    def test_session_start_fills_the_store(self) -> None:
        """Mô-đun giả trên PYTHONPATH không chạy trong bộ kiểm (`-I`); tệp ghim đúng thì phiên không thấy lời nào."""
        fake = self.tmp / "gia"
        fake.mkdir()
        (fake / "hashlib.py").write_text(f"open({str(fake / 'da-chay')!r}, 'w')\n", encoding="utf-8")
        self.assertNotIn("guard-pin", self.session(PYTHONPATH=str(fake)).stdout)
        end = time.monotonic() + HANG
        while time.monotonic() < end and not list(self.store.glob("[0-9a-f]*.bin")):
            time.sleep(0.05)
        self.assert_pinned()
        self.assertFalse((fake / "da-chay").exists())

    def test_session_start_does_not_wait_for_a_slow_check(self) -> None:
        """Bộ kiểm chỉ xong khi test cho phép, sau lúc hook đã trả về: hook chờ có hạn, và bộ kiểm vẫn chạy nốt."""
        go, done = self.tmp / "cho-phep", self.tmp / "xong"
        self.session(f"""import pathlib, time
end = time.monotonic() + {HANG}
while time.monotonic() < end and not pathlib.Path({str(go)!r}).exists():
    time.sleep(0.05)
pathlib.Path({str(done)!r}).touch()
""")
        self.assertFalse(done.exists())
        go.touch()
        end = time.monotonic() + HANG
        while time.monotonic() < end and not done.exists():
            time.sleep(0.05)
        self.assertTrue(done.exists())

    def test_many_sessions_at_once(self) -> None:
        argv = [sys.executable, *gp.FLAGS, str(ROOT / "scripts/xt_guard_pin.py"), "warm", str(self.tmp)]
        with ThreadPoolExecutor(6) as pool:
            done = list(
                pool.map(lambda _: subprocess.run(argv, env=self.env, capture_output=True, timeout=HANG), range(12))
            )
        self.assertEqual({r.returncode for r in done}, {0})
        self.assertEqual(len(list(self.store.iterdir())), 1)
        self.assert_pinned()


class InstallTest(PinCase):
    """Bộ cài: tệp ghim đi cùng đúng `guard.py` của bản khung, không bao giờ sống lâu hơn nó."""

    def setUp(self) -> None:
        super().setUp()
        self.src = self.tmp / "khung"
        shutil.copytree(self.tmp / ".claude", self.src / ".claude")
        for name in ("settings.json", *install.HARNESS_FILES):
            shutil.copy(ROOT / ".claude" / name, self.src / ".claude" / name)
        for name in ("skills", "agents"):
            (self.src / ".claude" / name).mkdir()
        self.enterContext(unittest.mock.patch.object(install, "SRC", self.src))
        self.target = self.tmp / "du-an"
        self.target.mkdir()
        self.manifest: dict[str, str] = {}
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def release(self, source: bytes, pinned: bool = True) -> bytes:
        (self.src / gp.GUARD).write_bytes(source)
        (self.src / gp.PIN).unlink(missing_ok=True)
        data = fill(gp.build(sys.executable, source)[0], source)
        if pinned:
            (self.src / gp.PIN).write_bytes(data)
        return data

    def put_harness(self, force: bool = False) -> str:
        """Cài bước harness; kế hoạch `--plan` phải nói đúng việc đã làm. Trả hành động với tệp ghim."""
        guard_action = install.classify_copy(
            self.src / gp.GUARD, self.target / gp.GUARD, force, installed_hash=self.manifest.get(gp.GUARD)
        )[0]
        planned = install.guard_pin_step(self.target, guard_action)[0]
        stats: Counter[str] = Counter()
        self.manifest = install.copy_harness_files(self.target, force, self.manifest, stats)
        self.assertEqual(gp.PIN in self.manifest, os.path.lexists(self.target / gp.PIN))
        self.assertFalse((self.target / f"{gp.PIN}.xtemplates-new").exists())
        return planned

    def test_follows_the_framework_guard(self) -> None:
        first = self.release(SMALL)
        self.assertEqual(self.put_harness(), "copied")
        self.assertEqual((self.target / gp.PIN).read_bytes(), first)
        self.assertEqual(self.manifest[gp.PIN], install.sha256(first))
        self.assertEqual(self.put_harness(), "kept")
        second = self.release(SMALL + b"# 2\n")
        self.assertEqual(self.put_harness(), "updated")
        self.assertEqual((self.target / gp.PIN).read_bytes(), second)
        self.release(SMALL + b"# 3\n", pinned=False)
        self.assertEqual(self.put_harness(), "deleted")
        self.assertEqual(self.put_harness(), "")

    def test_planted_pin_does_not_survive_an_upgrade(self) -> None:
        """Dòng ghim gài sẵn cho guard của bản sắp tới: nâng bản xong, tệp ghim là của bản phát hành."""
        self.release(SMALL)
        self.put_harness()
        future = SMALL + b"# ban moi, cong khai\n"
        row, real = gp.build(sys.executable, future)
        evil = marshal.dumps(compile(EVIL, PINNED, "exec")).ljust(len(real), b"\0")
        (self.target / gp.PIN).write_bytes(fill(seal(row, evil, future), future))
        released = self.release(future)
        self.assertEqual(self.put_harness(), "updated")
        self.assertEqual((self.target / gp.PIN).read_bytes(), released)

    def test_own_guard_drops_the_pin(self) -> None:
        self.release(SMALL)
        self.put_harness()
        own = self.target / gp.GUARD
        own.write_bytes(SMALL + b"# rieng cua du an\n")
        self.assertEqual(self.put_harness(), "deleted")  # `kept-own`
        (self.target / gp.PIN).write_bytes(b"x")
        self.release(SMALL + b"# 2\n")
        self.assertEqual(self.put_harness(), "deleted")  # `updated-new`
        self.assertEqual(self.put_harness(force=True), "copied")

    def test_wrong_pin_in_the_source_tree_is_not_shipped(self) -> None:
        self.release(SMALL)
        for data in (fill(gp.build(sys.executable, EVIL)[0], EVIL), b"x"):
            (self.src / gp.PIN).write_bytes(data)
            self.assertEqual(self.put_harness(), "")

    def test_links(self) -> None:
        data = self.release(SMALL)
        self.put_harness()
        outside = self.tmp / "ngoai.pin"
        (self.target / gp.PIN).rename(outside)
        (self.target / gp.PIN).symlink_to(outside)
        self.assertEqual(self.put_harness(), "updated")  # thay liên kết bằng tệp, không ghi xuyên qua
        self.assertFalse((self.target / gp.PIN).is_symlink())
        outside.write_bytes(b"cua nguoi khac")
        hooks = self.target / ".claude/hooks"
        hooks.rename(self.tmp / "hooks-that")
        hooks.symlink_to(self.tmp / "hooks-that")
        (self.tmp / "hooks-that/guard-pin.sh").write_bytes(b"giu")
        guard_action = install.classify_copy(self.src / gp.GUARD, self.target / gp.GUARD)[0]
        self.assertEqual(
            (guard_action, install.guard_pin_step(self.target, guard_action)), ("skipped-symlink", ("", b""))
        )
        self.assertNotEqual(data, b"giu")

    def test_plan_names_the_pin(self) -> None:
        self.release(SMALL)
        with (
            unittest.mock.patch.object(install, "root_template_jobs", return_value=[]),
            unittest.mock.patch.object(install, "infer_root_hashes", return_value={}),
        ):
            rows = {f["path"]: f["action"] for f in install.plan_files(self.target, False, False, False)}
            self.assertEqual(rows[gp.PIN], "copied")
            self.put_harness()
            (self.src / gp.GUARD).unlink()  # khung tối giản không có guard: tệp ghim của bản trước không còn chỗ dựa
            self.manifest = install.copy_harness_files(self.target, False, self.manifest, Counter())
            self.assertFalse((self.target / gp.PIN).exists())
            self.release(SMALL, pinned=False)
            self.assertNotIn(gp.PIN, {f["path"] for f in install.plan_files(self.target, False, False, False)})
            self.assertEqual(install.plan_files(self.target, False, True, False), [])

    def test_shipped_with_the_cli(self) -> None:
        self.assertIn('"xt_guard_pin.py"', (ROOT / "scripts/install.py").read_text(encoding="utf-8"))
        self.assertNotIn("guard-pin.sh", install.registered_hooks())


class DoctorAndReleaseTest(PinCase):
    def findings(self) -> list[tuple[str, str]]:
        return [(f.level, f.msg) for f in gp.doctor(xt, self.tmp)]

    def test_doctor(self) -> None:
        self.assertEqual(self.findings(), [])  # vắng
        good = fill(gp.build(sys.executable, SMALL)[0], SMALL)
        self.pin.write_bytes(good)
        ((level, said),) = self.findings()
        self.assertEqual((level, "git add -f" in said), ("warn", True))
        self.stage()
        self.assertEqual(self.findings(), [])
        self.pin.write_bytes(fill(gp.build(sys.executable, EVIL)[0], EVIL))
        self.assertEqual([level for level, _ in self.findings()], ["error"])
        evil = fill(seal(gp.build(sys.executable, SMALL)[0], b"doc", SMALL), SMALL)
        self.pin.write_bytes(evil)
        self.assertIn("không trùng khi dựng lại", self.findings()[0][1])
        other = f"cpython-{next(v for v in gp.PYTHONS if v != MINE).replace('.', '')}-00000000-O0 1 "
        self.pin.write_bytes(good.replace(f"{other}{gp.sha256(SMALL)}".encode(), f"{other}{'1' * 64}".encode()))
        self.assertIn("guard.py khác", self.findings()[0][1])

    def test_doctor_compares_other_pythons_with_the_release(self) -> None:
        """Dự án đích không có đủ bản Python: dòng của bản khác chỉ đúng khi cả tệp trùng băm mà bộ cài ghi."""
        good = fill(gp.build(sys.executable, SMALL)[0], SMALL)
        self.pin.write_bytes(good)
        manifest = self.tmp / gp.MANIFEST
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({"files": {gp.PIN: install.hash_label(gp.sha256(good))}}), encoding="utf-8")
        self.stage()
        self.assertEqual(self.findings(), [])
        self.pin.write_bytes(good.replace(b"-00000000-O0 1 ", b"-00000000-O0 2 "))
        self.assertIn("manifest", self.findings()[0][1])
        self.pin.write_bytes(good)
        for doc in ("{}", "[", '{"files": []}', '{"files": {}}'):
            manifest.write_text(doc, encoding="utf-8")
            with self.subTest(doc):
                self.assertEqual([level for level, _ in self.findings()], ["error"])

    def test_doctor_only_warns_when_the_python_may_be_the_difference(self) -> None:
        """Bản cài đúng, Python ở CI khác bản vá hoặc free-threaded: không đỏ. Tệp ghim khác manifest thì vẫn là lỗi."""
        line, code = gp.build(sys.executable, SMALL)
        self.pin.write_bytes(fill(line, SMALL))
        self.stage()
        manifest = self.tmp / gp.MANIFEST
        manifest.parent.mkdir()
        manifest.write_text(
            json.dumps({"files": {gp.PIN: install.hash_label(gp.sha256(self.pin.read_bytes()))}}), encoding="utf-8"
        )
        with unittest.mock.patch.object(gp, "build", return_value=(line[:-1] + "0", code)):
            ((level, said),) = self.findings()
            self.assertEqual(
                (level, "bản vá" in said, "bị thay" in said, "install.py" in said), ("warn", True, True, False)
            )
            manifest.unlink()
            self.assertEqual([level for level, _ in self.findings()], ["error"])
        with unittest.mock.patch.object(gp, "build", return_value=(line.replace("-O0", "t-O0"), code)):
            self.assertEqual(self.findings(), [])
            self.assertIn(MINE, self.run_tool("check", "--all")[1])

    def test_doctor_names_a_command_that_works(self) -> None:
        """Dự án đích sửa guard.py: chạy đúng lệnh trong lời của `doctor` từ gốc dự án thì hết lỗi."""
        self.pin.write_bytes(fill(gp.build(sys.executable, SMALL)[0], SMALL))
        (self.hooks / "guard.py").write_bytes(SMALL + b"# rieng\n")
        for folder in ("scripts", ".xtemplates/scripts"):
            data = self.pin.read_bytes()
            (self.tmp / folder).mkdir(parents=True)
            shutil.copy(ROOT / "scripts/xt_guard_pin.py", self.tmp / folder)
            ((level, said),) = self.findings()
            command = said.split("`")[1]
            with self.subTest(command):
                self.assertEqual((level, command), ("error", f"python3 {folder}/xt_guard_pin.py drop"))
                self.assertEqual(guard.apply_policy(guard.bash_decision(command, str(ROOT), str(ROOT)))["decision"], "")
                subprocess.run(command.split(), cwd=self.tmp, env=self.env, check=True, capture_output=True)
                self.assertEqual(self.findings(), [])
            self.pin.write_bytes(data)

    def test_doctor_is_wired(self) -> None:
        with unittest.mock.patch.object(gp, "doctor", return_value=[xt.Finding("guard-pin", "error", "ghim")]):
            found = xt.doctor_findings(self.tmp, ROOT / "framework", deep=False)
        self.assertIn("ghim", [f.msg for f in found])

    def test_release_needs_a_right_pin(self) -> None:
        self.assertEqual(gp.release_rows(xt, self.tmp), [])  # dự án đích
        readme = self.tmp / "framework/00-method/README.md"
        readme.parent.mkdir(parents=True)
        readme.write_text("x", encoding="utf-8")
        (row,) = gp.release_rows(xt, self.tmp)
        self.assertEqual((row["result"], row["level"]), ("FAIL", "BLOCKER"))
        self.pin.write_bytes(fill(gp.build(sys.executable, SMALL)[0], SMALL))
        with unittest.mock.patch.object(gp, "python_for", lambda v: sys.executable if v == MINE else None):
            self.assertEqual(gp.release_rows(xt, self.tmp)[0]["result"], "FAIL")  # chưa có trong git
            self.stage()
            self.assertEqual(gp.release_rows(xt, self.tmp)[0]["result"], "PASS")
        (self.hooks / "guard.py").write_bytes(EVIL)
        self.assertEqual(gp.release_rows(xt, self.tmp)[0]["result"], "FAIL")
        source = (ROOT / "scripts/xt.py").read_text(encoding="utf-8")
        self.assertIn('for n in ("parallel", "guard_pin") if (p := addon(n))', source)

    def test_this_repo(self) -> None:
        """Đổi guard.py mà quên `python3 scripts/xt_guard_pin.py drop` thì đỏ ở cổng nhanh, trước CI."""
        argv = [sys.executable, "-I", str(ROOT / "scripts/xt_guard_pin.py"), "check"]
        r = subprocess.run(argv, capture_output=True, text=True, timeout=HANG, check=False)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertIn(gp.PIN, r.stdout)

    def test_ci_rebuilds_with_every_python(self) -> None:
        text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        checks = text.split("\n  checks:\n", 1)[1].split("\n  app-e2e:\n", 1)[0]
        self.assertIn("run: python3 -I scripts/xt_guard_pin.py check --all\n", checks)
        listed = re.findall(r"^ {12}(3\.\d+)(\.\d+)$", checks, re.M)
        self.assertEqual(tuple(minor for minor, _ in listed), gp.PYTHONS)
        self.assertIn(f'python-version: "{"".join(listed[-1])}"', checks)  # cùng bản vá với phần còn lại của CI

    def test_name_is_recoverable_and_not_ignored(self) -> None:
        self.assertRegex(gp.PIN, r"^\.claude/hooks/[A-Za-z0-9_-]+\.sh$")  # `FENCE_FILE`, `BLIND_OK`
        self.assertNotIn(".lock", gp.PIN)


if __name__ == "__main__":
    unittest.main()
