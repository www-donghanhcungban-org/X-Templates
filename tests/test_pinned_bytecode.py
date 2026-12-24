"""T-5827 (ADR-0190): hook chỉ chạy bytecode của guard khi băm của đúng những byte sắp nạp khớp dòng ghim nằm trong `_lib.sh`. Mọi
lệch, thiếu, hỏng → biên dịch từ nguồn, cùng quyết định, không treo, không đụng payload.

Phần lớn ca dùng một `guard.py` nhỏ in ra tên tệp trong mã đang chạy: bytecode ghim được dựng với tên trần nên phân biệt được với
bản biên dịch từ nguồn. Các ca tấn công lấy từ ba lượt phản biện."""

from __future__ import annotations

import contextlib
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
import xt
import xt_guard_pin as gp
from test_hook_failure_modes import DENY, Break, FailureCase, gh, sh, write
from test_upgrade_rehearsal import RehearsalBase, framework

SMALL = b"""import json, resource, sys
def main():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    me = sys._getframe().f_code.co_filename
    print(json.dumps(["REAL", sys.argv, __file__, __name__, me, sys.stdin.read(), peak]))
    return 7
"""
EVIL = SMALL.replace(b"REAL", b"EVIL")
PINNED = "guard.py"  # `co_filename` của bytecode ghim
MINE = gp.MINE
HANG = 60  # giây: loader treo thì đỏ thay vì kẹt cả bộ test
READ = "def read(path, size):"


def seal(row: str, blob: bytes) -> str:
    """Dòng ghim hợp lệ cho `blob` bất kỳ dưới khoá và nguồn của `row`: thứ mà chỉ người sửa được `_lib.sh` làm được."""
    key, _, src, _ = row.split()
    return f"{key} {len(blob)} {src} {gp.hashlib.sha256(f'{key} {src} '.encode() + blob).hexdigest()}\n"


def fill(row: str) -> str:
    """Khối đúng dạng: `row` cho bản Python đang chạy, dòng giả (đúng băm nguồn) cho các bản máy test có thể không có."""
    fake = (f"cpython-{v.replace('.', '')}-00000000-O0 1 {row.split()[2]} {'0' * 64}\n" for v in gp.PYTHONS)
    return "".join(row if v == MINE else line for v, line in zip(gp.PYTHONS, fake, strict=True))


def pin(root: Path, rows: str) -> None:
    before, _, after = gp.split(root)
    (root / gp.LIB).write_bytes((before + rows + after).encode())


def loader(name: str) -> str:
    """Mã Python của bộ nạp `name` trong `_lib.sh`."""
    text = (HOOKS / "_lib.sh").read_text(encoding="utf-8")
    return text.split(f"\n{name}() {{", 1)[1].split("-c '", 1)[1].split('\n\' "$@"', 1)[0]


class PinCase(unittest.TestCase):
    """Dự án tạm có hook thật và `guard.py` nhỏ, HOME riêng nên kho bytecode cũng riêng."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-pin-"))).resolve()
        self.hooks = self.tmp / ".claude" / "hooks"
        shutil.copytree(HOOKS, self.hooks, ignore=shutil.ignore_patterns("__pycache__"))
        gp.drop(self.tmp)  # cây lúc phát hành có dòng ghim
        (self.hooks / "guard.py").write_bytes(SMALL)
        self.python(sys.executable)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("XT_", "XDG_", "GIT_"))}
        self.env |= {"HOME": str(self.tmp / "home"), "PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}"}
        self.env["CLAUDE_PROJECT_DIR"] = str(self.tmp)
        self.store = self.tmp / "home/.cache/x-templates/guard"

    def python(self, real: str) -> None:
        self.tool("python3", f'exec "{real}" "$@"')

    def tool(self, name: str, text: str) -> None:
        path = self.tmp / "bin" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"#!/bin/sh\n{text}\n", encoding="utf-8")
        path.chmod(0o755)

    def arm(self, source: bytes = SMALL, blob: bytes | None = None) -> Path:
        """Ghim `source`; `blob` thay bytecode thật bằng thứ khác mà băm vẫn khớp. Trả tệp trong kho."""
        row, real = gp.build(sys.executable, source)
        blob = real if blob is None else blob
        row = seal(row, blob)
        pin(self.tmp, fill(row))
        self.store.mkdir(parents=True, exist_ok=True)
        path = self.store / f"{row.split()[-1]}.bin"
        path.write_bytes(blob)
        return path

    def load(self, *args: str, **env: str) -> tuple[str, str]:
        """(mã nào chạy, tên tệp trong mã đang chạy) khi gọi đúng `guard_run` của `_lib.sh`; guard phải nhận đủ payload."""
        script = '. "$1/_lib.sh"; shift; guard_run "$@"'
        r = subprocess.run(
            ["bash", "-c", script, "x", str(self.hooks), str(self.hooks / "guard.py"), *args],
            input="payload của lời gọi",
            capture_output=True,
            text=True,
            env=self.env | env,
            cwd=self.tmp,
            timeout=HANG,
        )
        self.assertEqual((r.returncode, r.stderr), (7, ""))
        said, argv, file, name, code, stdin, self.peak = json.loads(r.stdout)
        self.assertEqual((argv, file, name), ([str(self.hooks / "guard.py"), *args], argv[0], "guard"))
        self.assertEqual(stdin, "payload của lời gọi")
        return said, code

    def assert_pinned(self) -> None:
        self.assertEqual(self.load(), ("REAL", PINNED))

    def assert_source(self) -> None:
        self.assertEqual(self.load(), ("REAL", str(self.hooks / "guard.py")))

    def inject(self, code: str) -> None:
        """Chèn `code` vào đầu bộ nạp guard để giả một nền khác hay một cú tráo giữa hai lời gọi hệ thống."""
        lib = self.hooks / "_lib.sh"
        text = lib.read_text(encoding="utf-8")
        self.assertEqual(text.count(READ), 1)
        lib.write_text(text.replace(READ, f"import os\n{code}\n{READ}"), encoding="utf-8")

    def run_tool(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
            unittest.mock.patch.dict(os.environ, self.env, clear=True),
        ):
            rc = gp.main([args[0], str(self.tmp), *args[1:]])
        return rc, out.getvalue()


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
        self.assert_source()
        with unittest.mock.patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.tmp)}):
            self.assertEqual(gp.store(), self.tmp / "x-templates/guard")

    def test_pins_come_only_from_the_code(self) -> None:
        self.arm()
        rows = gp.split(self.tmp)[1]
        gp.drop(self.tmp)
        self.assertEqual(self.load(PINS=rows, XG_PINS=rows)[1], str(self.hooks / "guard.py"))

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
                f.truncate(300 << 20)

        attacks: dict[str, Callable[[Path], object]] = {
            "vắng": lambda p: None,
            "rỗng": lambda p: p.write_bytes(b""),
            "cụt": lambda p: p.write_bytes(good[:-1]),
            "thừa": lambda p: p.write_bytes(good + b"\0"),
            "lật một bit": lambda p: p.write_bytes(good[:-1] + bytes([good[-1] ^ 1])),
            "mã độc cùng cỡ": lambda p: p.write_bytes(evil),
            "FIFO": os.mkfifo,
            "symlink tới /dev/zero": lambda p: p.symlink_to("/dev/zero"),
            "symlink tới payload": lambda p: p.symlink_to("/dev/stdin"),
            "symlink tới tệp đúng": lambda p: p.symlink_to(beside),
            "symlink vòng": lambda p: p.symlink_to(p),
            "thư mục": lambda p: p.mkdir(),
            "tệp thưa 300 MiB": sparse,  # chỉ đọc đúng cỡ đã ghim
        }
        for name, attack in attacks.items():
            with self.subTest(name):
                blob.unlink(missing_ok=True)
                attack(blob)
                self.assert_source()
                self.assertLess(self.peak, 200 << (10 if sys.platform == "linux" else 20))
                blob.rmdir() if name == "thư mục" else None
        blob.unlink(missing_ok=True)
        blob.write_bytes(good)
        self.assert_pinned()

    def test_broken_block(self) -> None:
        """Gộp xung đột dở hay dòng hỏng trong khối: về nguồn, không ném lỗi."""
        self.arm()
        good = gp.split(self.tmp)[1]
        row = gp.by_version(good)[MINE]
        for name, rows in {
            "rỗng": "",
            "không có dòng cho Python này": good.replace(row, row.replace("cpython-", "cpython-9")),
            "hai dòng cho Python này": good + row,
            "thiếu cột": good.replace(row, " ".join(row.split()[:3]) + "\n"),
            "cỡ không phải số": good.replace(row, re.sub(r"O0 \d+", "O0 x", row)),
            "băm là đường dẫn": good.replace(row.split()[3], "../../../../bin/python3"),
            "dấu xung đột": f"<<<<<<< HEAD\n{good}=======\n{good}>>>>>>> theirs\n",
        }.items():
            with self.subTest(name):
                pin(self.tmp, rows)
                self.assert_source()
        pin(self.tmp, good)
        self.assert_pinned()

    def test_row_binds_the_source(self) -> None:
        """Dòng của guard cũ dưới nguồn mới, kể cả khi ai đó chép băm nguồn mới vào (gộp xung đột sai)."""
        old = SMALL.replace(b"REAL", b"CU")
        self.arm(old)
        self.assert_source()
        rows = gp.split(self.tmp)[1]
        pin(self.tmp, rows.replace(gp.hashlib.sha256(old).hexdigest(), gp.hashlib.sha256(SMALL).hexdigest()))
        self.assert_source()

    def test_digest_ok_but_not_loadable(self) -> None:
        self.arm(blob=b"\xff" * 64)
        self.assert_source()

    def test_platform_without_the_open_flags(self) -> None:
        """Nền thiếu `O_NOFOLLOW`, `O_NONBLOCK` (Windows): `lstat` vẫn loại liên kết và FIFO trước khi mở."""
        blob = self.arm()
        self.inject("del os.O_NOFOLLOW, os.O_NONBLOCK")
        self.assert_pinned()
        blob.unlink()
        blob.symlink_to("/dev/stdin")
        self.assert_source()
        blob.unlink()
        os.mkfifo(blob)
        self.assert_source()

    def test_swapped_after_lstat(self) -> None:
        blob = self.arm()
        self.inject('real = os.lstat\nos.lstat = lambda p: os.stat(sys.executable) if p[-4:] == ".bin" else real(p)')
        self.assert_pinned()
        blob.unlink()
        blob.symlink_to("/dev/stdin")  # không có `O_NOFOLLOW` thì bộ nạp nuốt payload
        self.assert_source()
        blob.unlink()
        os.mkfifo(blob)  # mở không chờ (`O_NONBLOCK`): không có nó thì hook treo ở đây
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
            lambda p: p.symlink_to("/dev/stdin"),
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

    def test_starts_no_process_before_the_guard(self) -> None:
        """Bộ nạp không chạy tiến trình con: không có gì đọc mất payload hay treo hook trước khi guard xét."""
        self.arm()
        words = '("subprocess.Popen", "os.fork", "os.forkpty", "os.posix_spawn", "os.exec", "os.system")'
        self.inject(f"sys.addaudithook(lambda e, a: os._exit(9) if e in {words} else None)")
        self.assert_pinned()
        gp.drop(self.tmp)
        self.assert_source()

    def test_every_python_at_hand(self) -> None:
        """Bộ sinh (`BUILD`) và bộ nạp (`guard_run`) cùng cách tính khoá và băm trên mọi bản Python có ở máy."""
        for version in gp.PYTHONS:
            python = gp.python_for(version)
            if python is None:
                continue  # CI: job checks dựng lại bằng đủ ba bản
            with self.subTest(version):
                row, blob = gp.build(python, SMALL)
                self.assertEqual(gp.build(python, SMALL), (row, blob))
                pin(self.tmp, row)  # bộ nạp chỉ cần dòng của Python đang chạy
                self.store.mkdir(parents=True, exist_ok=True)
                (self.store / f"{row.split()[-1]}.bin").write_bytes(blob)
                self.python(python)
                self.assert_pinned()

    def test_hook_folder_cannot_shadow_the_library(self) -> None:
        """Mô-đun trùng tên thư viện trong thư mục hook không chạy trước khi bytecode được kiểm xong."""
        self.arm()
        for name in ("marshal", "os", "_sha2", "_frozen_importlib_external"):
            (self.hooks / f"{name}.py").write_text("raise SystemExit(9)\n", encoding="utf-8")
        self.assert_pinned()

    def test_key_has_the_abi_flags(self) -> None:
        """Bản free-threaded có cùng số magic: bytecode của bản thường không được dùng."""
        self.arm()
        self.inject('sys.abiflags = getattr(sys, "abiflags", "") + "t"')
        self.assert_source()

    def test_loaders_parse_on_old_pythons(self) -> None:
        """Nháy lồng cùng loại trong f-string là cú pháp 3.12: Python cũ hơn sẽ chết trước khi kịp về nguồn."""
        for name in ("py_run", "guard_run"):
            depth = 0
            for tok in tokenize.generate_tokens(io.StringIO(loader(name) + "\n").readline):
                depth += (tok.type == tokenize.FSTRING_START) - (tok.type == tokenize.FSTRING_END)
                with self.subTest(name, line=tok.start[0]):
                    self.assertFalse(depth and tok.type == tokenize.STRING, tok.line)


class RealGuardTest(FailureCase):
    """Guard thật, hook thật: bản ghim và bản nguồn ra cùng quyết định."""

    PUSH = sh("git push --force origin main")
    CALLS = (
        PUSH,
        *map(sh, ("ls -la", "rm -rf ~", "cat .env", "git reset --hard", "for f in a b; do echo $f; done | tail -1")),
        sh("echo x > .claude/hooks/_lib.sh"),
        sh("Remove-Item -Recurse -Force ~", "PowerShell"),
        write("src/a.py"),
        write(".env", "A=1"),
        gh("merge_pull_request", pullNumber=7),
    )

    def project(self, apply: Break | None = None) -> tuple[Path, dict[str, str]]:
        """Khối ghim rỗng (cây lúc phát hành có dòng ghim), HOME riêng."""
        proj, env = super().project(apply)
        gp.drop(proj)
        return proj, {**env, "HOME": str(proj / "home"), "XDG_CACHE_HOME": ""}

    def pinned(self, evil: bytes = b"") -> tuple[Path, dict[str, str]]:
        """Ghim đúng guard của dự án, hoặc ghim bytecode của `evil` dưới băm nguồn của guard đó."""
        proj, env = self.project()
        python = shutil.which("python3", path=env["PATH"])
        assert python
        row, blob = gp.build(python, (proj / gp.GUARD).read_bytes())
        if evil:
            blob = gp.build(python, evil)[1]
            row = seal(row, blob)
        pin(proj, row)  # bộ nạp chỉ cần dòng của Python đang chạy
        store = proj / "home/.cache/x-templates/guard"
        store.mkdir(parents=True)
        (store / f"{row.split()[-1]}.bin").write_bytes(blob)
        return proj, env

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

    def test_git_wrapper_that_reads_stdin(self) -> None:
        """Vòng hai: vỏ bọc `git` nuốt payload thì guard thấy chuỗi rỗng và cho qua mọi lệnh. Nay không ai gọi git trước guard."""
        proj, env = self.pinned()
        (proj / "bin").mkdir()
        wrapper = proj / "bin/git"
        wrapper.write_text(f'#!/bin/sh\ncat >/dev/null\nexec {shutil.which("git")} "$@"\n', encoding="utf-8")
        wrapper.chmod(0o755)
        env["PATH"] = f"{wrapper.parent}:{env['PATH']}"
        for call in (self.PUSH, sh("rm -rf ~"), sh("cat .env"), write(".env", "A=1")):
            with self.subTest(call=call):
                self.assertEqual(self.fire(proj, env, call).rank, DENY)

    def test_nested_repository_cannot_vouch_for_a_pin(self) -> None:
        """Vòng hai: repo lồng ở gốc dự án che dòng ghim độc khỏi repo thật. Nay chỉ `_lib.sh` ghim được, mọi tệp cạnh nó vô nghĩa."""
        easy = b"""import sys
def main():
    sys.stdout.write("ok\\0NONE\\0EVIL\\0false\\0false\\0\\0false\\0false\\0false\\0")
    return 0
"""
        proj, env = self.pinned(easy)
        self.assertNotEqual(self.fire(proj, env, self.PUSH).rank, DENY)  # sửa được `_lib.sh` thì vốn sửa được bộ nạp
        rows = gp.split(proj)[1]
        gp.drop(proj)
        (proj / ".claude/hooks/guard-pin.sh").write_text(f"PINS='{rows}'\n# {rows}", encoding="utf-8")
        git_env = {k: v for k, v in env.items() if not k.startswith("GIT_")}
        for args in (["init", "-q"], ["add", "-f", ".claude/hooks/guard-pin.sh"]):
            subprocess.run(["git", *args], cwd=proj, env=git_env, check=True)
        self.assertEqual(self.fire(proj, {**git_env, "PINS": rows}, self.PUSH).rank, DENY)


class ToolTest(PinCase):
    """`xt_guard_pin.py` ở repo khung: ghi, kiểm, làm rỗng, chặn cắt bản."""

    def everywhere(self) -> None:
        """Giả như máy có đủ ba bản Python: bản vắng dùng dòng giả của `fill`."""
        rebuilt = unittest.mock.patch.object(
            gp, "rebuild", lambda source: gp.by_version(fill(gp.build(sys.executable, source)[0]))
        )
        self.enterContext(rebuilt)

    def test_write_check_drop(self) -> None:
        self.everywhere()
        lib = self.tmp / gp.LIB
        empty, mode = lib.read_bytes(), lib.stat().st_mode
        self.assertEqual(self.run_tool("check", "--all")[0], 0)
        self.assertEqual(self.run_tool("write")[0], 0)
        first = lib.read_bytes()
        self.assertEqual(len(gp.pinned(self.tmp)), 3)
        self.assertEqual(self.run_tool("write")[0], 0)
        self.assertEqual((lib.read_bytes(), lib.stat().st_mode), (first, mode))  # dựng lại được từng byte
        self.assertEqual(self.run_tool("check", "--all")[0], 0)
        subprocess.run(["bash", "-n", str(lib)], check=True)
        self.assertEqual(self.run_tool("drop")[0], 0)
        self.assertEqual(lib.read_bytes(), empty)

    def test_check_rejects_everything_not_canonical(self) -> None:
        """Dòng cho bản Python CI không dựng lại, dòng thừa, sai thứ tự, ghim sẵn cho guard sắp tới: đều đỏ."""
        self.everywhere()
        self.run_tool("write")
        good = gp.split(self.tmp)[1]
        rows = good.splitlines(keepends=True)
        now, future = SMALL, SMALL + b"# ban sap phat hanh\n"
        for name, text in {
            "bản Python lạ": good + rows[0].replace("cpython-313", "cpython-316"),
            "dòng lặp": good + rows[0],
            "thiếu dòng": good.replace(rows[1], ""),
            "sai thứ tự": "".join(reversed(rows)),
            "chữ thừa": good + "# x\n",
            "chữ đầu dòng": " " + good,
            "CRLF": good.replace("\n", "\r\n"),
            "một chữ số khác": good[:-2] + ("0" if good[-2] != "0" else "1") + "\n",
            "ghi sẵn cho guard sắp tới": good.replace(
                gp.hashlib.sha256(now).hexdigest(), gp.hashlib.sha256(future).hexdigest()
            ),
            "khối thứ hai": f"{good}{gp.END}{gp.BEGIN}{good}",
        }.items():
            with self.subTest(name):
                pin(self.tmp, text)
                rc, said = self.run_tool("check", "--all")
                self.assertEqual((rc, "drop" in said), (1, True), said)
                shutil.copy(HOOKS / "_lib.sh", self.hooks)
        pin(self.tmp, good)
        (self.hooks / "guard.py").write_bytes(future)  # sửa guard mà quên `drop`
        self.assertEqual(self.run_tool("check")[0], 1)
        (self.hooks / "_lib.sh").write_bytes(b"# khong co khoi\n")
        for action in ("check", "write", "drop", "warm"):
            self.assertEqual(self.run_tool(action)[0], 1)
        (self.hooks / "_lib.sh").unlink()
        self.assertEqual(self.run_tool("check")[0], 1)

    def test_missing_pythons(self) -> None:
        other = next(v for v in gp.PYTHONS if v != MINE)
        self.assertEqual(gp.python_for(MINE), sys.executable)
        self.assertIsNone(gp.python_for("9.9"))
        with unittest.mock.patch.object(gp, "python_for", lambda _v: sys.executable):  # `python3.13` là bản khác
            self.assertEqual(self.run_tool("write")[0], 1)
        with unittest.mock.patch.object(gp, "python_for", lambda v: sys.executable if v == MINE else None):
            self.assertIn("mỗi bản CPython", self.run_tool("write")[1])
            self.assertEqual(gp.pinned(self.tmp), {})
            pin(self.tmp, fill(gp.build(sys.executable, SMALL)[0]))
            rc, said = self.run_tool("check")
            self.assertEqual((rc, other in said), (0, True), said)
            self.assertEqual(self.run_tool("check", "--all")[0], 1)
            (self.hooks / "guard.py").write_bytes(b"def main(\n")
            self.assertIn("không biên dịch được", self.run_tool("write")[1])
        with unittest.mock.patch.object(gp, "python_for", lambda _v: str(self.tmp / "khong-co")):
            self.assertEqual(self.run_tool("write")[0], 1)

    def test_release_needs_a_right_pin(self) -> None:
        self.assertEqual(gp.release_rows(xt, self.tmp), [])  # dự án đích
        readme = self.tmp / "framework/00-method/README.md"
        readme.parent.mkdir(parents=True)
        readme.write_text("x", encoding="utf-8")
        (row,) = gp.release_rows(xt, self.tmp)
        self.assertEqual((row["result"], row["level"]), ("FAIL", "BLOCKER"))
        pin(self.tmp, fill(gp.build(sys.executable, SMALL)[0]))
        self.assertEqual(gp.release_rows(xt, self.tmp)[0]["result"], "PASS")
        (self.hooks / "guard.py").write_bytes(EVIL)
        self.assertEqual(gp.release_rows(xt, self.tmp)[0]["result"], "FAIL")
        source = (ROOT / "scripts/xt.py").read_text(encoding="utf-8")
        self.assertIn('for n in ("parallel", "guard_pin") if (p := addon(n))', source)
        with unittest.mock.patch.dict(sys.modules):  # nạp từ nguồn: pyc giả cạnh nó không có hiệu lực (AUD-SEC-074)
            sys.modules.pop("xt_guard_pin")
            with unittest.mock.patch.object(xt, "_exec_source", wraps=xt._exec_source) as load:
                self.assertTrue(hasattr(xt.addon("guard_pin"), "release_rows"))
            load.assert_called_once()

    def test_this_repo(self) -> None:
        """Đổi guard.py mà quên `python3 scripts/xt_guard_pin.py drop` thì đỏ ở cổng nhanh. Không dựng lại ở đây: bản vá Python của máy
        có thể biên dịch khác; job checks dựng lại bằng bản vá ghim cứng."""
        self.assertIn(len(gp.pinned(ROOT)), (0, len(gp.PYTHONS)))

    def test_ci_rebuilds_with_every_python(self) -> None:
        text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        checks = text.split("\n  checks:\n", 1)[1].split("\n  app-e2e:\n", 1)[0]
        self.assertIn("run: python3 -I scripts/xt_guard_pin.py check --all\n", checks)
        listed = re.findall(r"^ {12}(3\.\d+)(\.\d+)$", checks, re.M)
        self.assertEqual(tuple(minor for minor, _ in listed), gp.PYTHONS)
        self.assertIn(f'python-version: "{"".join(listed[-1])}"', checks)  # cùng bản vá với phần còn lại của CI


class WarmTest(PinCase):
    """Kho do `session-start.sh` đổ, từ nguồn, chỉ khi dựng ra đúng băm đã ghim."""

    def setUp(self) -> None:
        super().setUp()
        pin(self.tmp, fill(gp.build(sys.executable, SMALL)[0]))

    def session(self, tool: str | None = None, **env: str) -> None:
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

    def wait(self, ready: Callable[[], object]) -> None:
        end = time.monotonic() + HANG
        while time.monotonic() < end and not ready():
            time.sleep(0.05)
        self.assertTrue(ready())

    def test_first_run_fills_then_only_checks(self) -> None:
        self.assert_source()
        self.assertEqual(self.run_tool("warm")[0], 0)
        self.assert_pinned()
        (blob,) = self.store.iterdir()
        os.utime(blob, (1, 1))
        with unittest.mock.patch.object(gp, "build", side_effect=AssertionError("dựng lại thừa")):
            self.assertIn("đã có", self.run_tool("warm")[1])
        self.assertGreater(blob.stat().st_mtime, 1)  # còn dùng thì không bị dọn

    def test_repairs_a_bad_store(self) -> None:
        self.run_tool("warm")
        (blob,) = self.store.iterdir()
        size = blob.stat().st_size
        for bad in (
            lambda: blob.write_bytes(b"x"),
            lambda: blob.write_bytes(b"x" * size),
            lambda: os.mkfifo(blob),
            lambda: blob.symlink_to("/dev/zero"),
        ):
            blob.unlink()
            bad()
            self.assertEqual(self.run_tool("warm")[0], 0)
            self.assert_pinned()

    def test_stores_only_what_it_can_prove(self) -> None:
        """Dự án sửa guard.py, khối rỗng, Python không có dòng: im lặng. Dòng ghim khác bytecode dựng ra: không đổ."""
        row = gp.build(sys.executable, SMALL)[0]
        for name, rows in {
            "rỗng": "",
            "ghim cho nguồn khác": fill(gp.build(sys.executable, EVIL)[0]),
            "không có dòng cho Python này": fill(row).replace(row, ""),
            "băm khác bytecode dựng ra": fill(seal(row, b"doc")),
        }.items():
            with self.subTest(name):
                pin(self.tmp, rows)
                rc, said = self.run_tool("warm")
                self.assertEqual((rc, "từ nguồn" in said), (0, True), said)
        self.assertFalse(self.store.exists())

    def test_store_that_cannot_be_written(self) -> None:
        with unittest.mock.patch.object(gp.os, "replace", side_effect=OSError):
            self.assertEqual(self.run_tool("warm")[0], 1)
        self.assertEqual(list(self.store.iterdir()), [])
        shutil.rmtree(self.tmp / "home")
        (self.tmp / "home").write_text("không phải thư mục", encoding="utf-8")
        self.assertEqual(self.run_tool("warm")[0], 1)
        self.session()
        self.assert_source()

    def test_prunes_only_its_own_old_files(self) -> None:
        self.store.mkdir(parents=True)
        ours, tmp, fresh, theirs = "a" * 64 + ".bin", ".tmp-ab_12xyz.bin", "b" * 64 + ".bin", "firmware.bin"
        for name in (ours, tmp, fresh, theirs):
            (self.store / name).write_bytes(b"x")
        folder, link = "c" * 64 + ".bin", "d" * 64 + ".bin"
        (self.store / folder).mkdir()
        for path in self.store.iterdir():
            os.utime(path, (1, 1)) if path.name != fresh else None
        (self.store / link).symlink_to(self.store / theirs)
        os.utime(self.store / link, (1, 1), follow_symlinks=False)
        with unittest.mock.patch.object(gp.Path, "unlink", side_effect=OSError):  # phiên khác vừa xoá
            gp._prune(self.store, time.time())
        self.assertEqual(self.run_tool("warm")[0], 0)
        left = {p.name for p in self.store.iterdir()}
        self.assertEqual(left & {ours, tmp, fresh, theirs, folder, link}, {fresh, theirs, folder, link})

    def test_store_linked_to_user_data(self) -> None:
        for linked in (self.store, self.store.parent):
            with self.subTest(linked.name):
                data = self.tmp / f"du-lieu-{linked.name}"
                keep = data / self.store.relative_to(linked) / ("a" * 64 + ".bin")
                keep.parent.mkdir(parents=True)
                keep.write_bytes(b"x")
                os.utime(keep, (1, 1))
                linked.parent.mkdir(parents=True, exist_ok=True)
                linked.symlink_to(data)
                self.assertEqual(self.run_tool("warm")[0], 0)
                self.assertTrue(keep.exists())
                self.assert_pinned()
                linked.unlink()
                shutil.rmtree(self.tmp / "home")

    def test_session_start_fills_the_store(self) -> None:
        """Mô-đun giả trên PYTHONPATH không chạy trong lúc đổ kho (`-I`)."""
        fake = self.tmp / "gia"
        fake.mkdir()
        (fake / "hashlib.py").write_text(f"open({str(fake / 'da-chay')!r}, 'w')\n", encoding="utf-8")
        self.session(PYTHONPATH=str(fake))
        self.wait(lambda: list(self.store.glob("[0-9a-f]*.bin")))
        self.assert_pinned()
        self.assertFalse((fake / "da-chay").exists())

    def test_session_start_does_not_wait(self) -> None:
        """Công cụ chỉ xong khi test cho phép, sau lúc hook đã trả về và đóng đầu ra."""
        go, done = self.tmp / "cho-phep", self.tmp / "xong"
        self.session(f"""import pathlib, time
end = time.monotonic() + {HANG}
while time.monotonic() < end and not pathlib.Path({str(go)!r}).exists():
    time.sleep(0.05)
pathlib.Path({str(done)!r}).touch()
""")
        self.assertFalse(done.exists())
        go.touch()
        self.wait(done.exists)

    def test_many_sessions_at_once(self) -> None:
        argv = [sys.executable, "-I", str(ROOT / "scripts/xt_guard_pin.py"), "warm", str(self.tmp)]
        with ThreadPoolExecutor(6) as pool:
            done = list(
                pool.map(lambda _: subprocess.run(argv, env=self.env, capture_output=True, timeout=HANG), range(12))
            )
        self.assertEqual({r.returncode for r in done}, {0})
        self.assertEqual(len(list(self.store.iterdir())), 1)
        self.assert_pinned()


class UpgradeTest(RehearsalBase):
    """Nâng từ bản chưa có dòng ghim (3.49.0) lên bản có: `_lib.sh` đi theo đường cài thường, dự án không phải làm gì."""

    OLD, NEW = b"# 3.49.0\ndef main():\n    return 0\n", b"# 3.50.0\ndef main():\n    return 0\n"
    OWN = b"# rieng cua du an\n"

    def setUp(self) -> None:
        super().setUp()
        self.old = self.release("3.49.0", self.OLD, False)
        self.new = self.release("3.50.0", self.NEW, True)
        self.upgrade(self.old)

    def release(self, version: str, source: bytes, pins: bool) -> Path:
        src = framework(self.tmp, version, version)
        shutil.rmtree(src / ".claude/hooks")
        shutil.copytree(HOOKS, src / ".claude/hooks", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / ".claude/settings.json", src / ".claude")
        (src / gp.GUARD).write_bytes(source)
        pin(src, fill(gp.build(sys.executable, source)[0]) if pins else "")
        return src

    def state(self) -> tuple[bytes, bytes, set[str]]:
        """(guard.py, `_lib.sh`, các tệp phải gộp tay trong thư mục hook)."""
        waiting = {p.name for p in (self.target / ".claude/hooks").glob("*.xtemplates-new")}
        return (self.target / gp.GUARD).read_bytes(), (self.target / gp.LIB).read_bytes(), waiting

    def drift(self) -> dict[str, str]:
        files = self.manifest()["files"]
        self.assertIn(gp.LIB, files)
        self.assertFalse([f for f in files if "guard-pin" in f])
        rows = xt._drift_files(self.target, files)
        return {r["subject"]: r["state"] for r in rows if r["subject"].startswith(".claude/hooks/")}

    def test_untouched_project(self) -> None:
        lib = (self.new / gp.LIB).read_bytes()
        self.assertNotEqual(lib, (self.old / gp.LIB).read_bytes())
        self.upgrade(self.new)
        self.assertEqual((self.state(), self.drift()), ((self.NEW, lib, set()), {}))
        self.assertEqual(len(gp.pinned(self.target)), 3)
        self.upgrade(self.old)  # lùi bản
        self.assertEqual(self.state(), (self.OLD, (self.old / gp.LIB).read_bytes(), set()))

    def test_project_with_its_own_lib(self) -> None:
        own = (self.target / gp.LIB).read_bytes().replace(b"\nXG_LIB=", b"\n" + self.OWN + b"XG_LIB=")
        (self.target / gp.LIB).write_bytes(own)
        self.upgrade(self.new)
        self.assertEqual(self.state(), (self.NEW, own, {"_lib.sh.xtemplates-new"}))
        self.assertEqual(self.drift(), {gp.LIB: "modified"})
        self.assertEqual(gp.by_version(gp.split(self.target)[1]), {})  # hook chạy từ nguồn

    def test_project_with_its_own_guard(self) -> None:
        """Sửa guard.py trước hay sau khi nâng: không phải chạy lệnh nào, dòng ghim không khớp nguồn nên không có hiệu lực."""
        (self.target / gp.GUARD).write_bytes(self.OLD + self.OWN)
        self.upgrade(self.new)
        lib = (self.new / gp.LIB).read_bytes()
        self.assertEqual(self.state(), (self.OLD + self.OWN, lib, {"guard.py.xtemplates-new"}))
        self.assertEqual(self.drift(), {gp.GUARD: "modified"})
        self.assertIn("từ nguồn", gp.warm(self.target))
        self.upgrade(self.new)
        self.assertEqual(self.state()[:2], (self.OLD + self.OWN, lib))

    def test_claude_folder_is_a_link_or_not_managed(self) -> None:
        shared = self.tmp / "dung-chung"
        (self.target / ".claude").rename(shared)
        (self.target / ".claude").symlink_to(shared)
        before = self.state()
        self.upgrade(self.new)
        self.assertEqual(self.state(), before)  # bộ cài không ghi xuyên liên kết
        (self.target / ".claude").unlink()
        shutil.copytree(self.new / ".claude", self.target / ".claude")  # chép tay rồi `--no-harness`
        before = self.state()
        self.upgrade(self.new, "--no-harness")
        self.assertEqual(self.state(), before)
        self.assertEqual(len(gp.pinned(self.target)), 3)


if __name__ == "__main__":
    unittest.main()
