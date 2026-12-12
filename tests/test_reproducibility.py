"""T-5419 (DE-I08, ADR-0097): tái lập artefact `.pyz` — hai thư mục sạch cho cùng byte, bất biến theo đường dẫn, múi giờ,
mtime, quyền tệp nguồn, `SOURCE_DATE_EPOCH` và phiên bản CPython; sai một byte thì bị bắt và chẩn đoán đúng thành viên.
Phạm vi được phép tuyên bố tái lập: docs/ops/REPRODUCIBILITY.md."""

from __future__ import annotations

import functools
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import install
import xt_pack

PACKER = SCRIPTS / "xt_pack.py"
# 2023-11-14 22:13:20 UTC; 0 là biên dưới (trước 1980 là lỗi ở đường `writestr(tên)` của CPython 3.14+); 2100 là biên trên.
EPOCHS = ("1700000000", "0", "4102444800")
# Chuỗi TZ kiểu POSIX: không phụ thuộc cơ sở dữ liệu múi giờ của máy.
ZONES = ("ICT-7", "PST8PDT")
NO_SDE = ("SOURCE_DATE_EPOCH", "TZ")
SDE_PROBE = (
    "import io, json, os, sys, time, zipfile\n"
    "b = io.BytesIO()\n"
    "with zipfile.ZipFile(b, 'w') as z:\n"
    "    z.writestr('a', b'x')\n"
    "print(json.dumps({'version': list(sys.version_info[:2]), 'date': list(zipfile.ZipFile(b).infolist()[0].date_time),\n"
    "                  'now': list(time.gmtime()[:6])}))\n"
)


@functools.cache
def interpreters() -> dict[tuple[int, int, int], str]:
    """CPython chạy được trên máy này theo (major, minor, micro): chính trình chạy test, `python3.13…15` trên PATH và các
    đường dẫn ở `XT_REPRO_PYTHONS` (ngăn bằng `os.pathsep`). Ứng viên không chạy được thì bị loại khỏi ma trận."""
    extra = [p for p in os.environ.get("XT_REPRO_PYTHONS", "").split(os.pathsep) if p]
    named = [shutil.which(f"python3.{minor}") for minor in (13, 14, 15)]
    found: dict[tuple[int, int, int], str] = {}
    for candidate in (sys.executable, *named, *extra):
        if not candidate:
            continue
        probe = subprocess.run(
            [candidate, "-I", "-c", "import sys; print(*sys.version_info[:3])"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0:
            major, minor, micro = (int(n) for n in probe.stdout.split())
            found.setdefault((major, minor, micro), candidate)
    return found


def clean_env(**extra: str) -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in NO_SDE} | extra


def write_inputs(dst: Path, *, mtime_base: int, spread: int, decoys: bool) -> Path:
    """Thư mục sạch chỉ có đầu vào đã khai của bộ dựng (đọc từ `entries` của chính nó), mtime từng tệp = base + spread × thứ
    tự; `decoys`: thêm tệp ngoài đầu vào (không được ảnh hưởng artefact) và đặt quyền thực thi cho mọi tệp nguồn."""
    kept = (xt_pack.TABLE_MEMBER, "VERSION")
    paths = []
    for name, data in xt_pack.entries(SCRIPTS, strict=True):
        if name == "__main__.py":
            continue
        path = dst / (name if name in kept else f"scripts/{name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        paths.append(path)
    if decoys:
        (dst / "scripts" / "install.py").write_text("# ngoài artefact\n", encoding="utf-8")
        (dst / "scripts" / "xt_eng").mkdir()
        (dst / "scripts" / "xt_eng" / "baseline.py").write_text("X = 1\n", encoding="utf-8")
        cache = dst / "scripts" / "xt_app" / "__pycache__"
        cache.mkdir()
        (cache / "server.cpython-313.pyc").write_bytes(b"\0\1\2")
        for path in paths:
            path.chmod(0o755)
    for i, path in enumerate(paths):
        os.utime(path, (mtime_base + spread * i, mtime_base + spread * i))
    return dst / "scripts"


class Builds(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def build(self, python: str, scripts: Path, out: Path, packer: Path = PACKER, **env: str) -> str:
        """Dựng bằng tiến trình con (`-I`) và trả sha256 in ra; mã thoát khác 0 là lỗi của test."""
        run = subprocess.run(
            [python, "-I", str(packer), "--scripts", str(scripts), "build", "--out", str(out), "--strict"],
            capture_output=True,
            text=True,
            check=False,
            cwd=self.tmp,
            env=clean_env(**env),
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        digest = run.stdout.strip()
        self.assertEqual(digest, hashlib.sha256(out.read_bytes()).hexdigest())
        return digest

    def assert_fixed_layout(self, pyz: Path) -> None:
        with zipfile.ZipFile(pyz) as z:
            for info in z.infolist():
                self.assertEqual(
                    (info.date_time, info.external_attr, info.compress_type),
                    (xt_pack.FIXED_TIME, xt_pack.FILE_MODE, zipfile.ZIP_STORED),
                    info.filename,
                )


class CleanRebuildTest(Builds):
    """Hai thư mục sạch khác đường dẫn, mtime, quyền, TZ và `SOURCE_DATE_EPOCH` cho cùng sha256 và cùng byte."""

    def test_two_clean_directories_give_identical_bytes(self):
        first = write_inputs(self.tmp / "one", mtime_base=1_000_000_000, spread=0, decoys=False)
        second = write_inputs(self.tmp / "deep" / "er" / "two", mtime_base=1_700_000_000, spread=997, decoys=True)
        a = self.build(sys.executable, first, self.tmp / "out" / "a.pyz")
        b = self.build(sys.executable, second, self.tmp / "other" / "b.pyz", SOURCE_DATE_EPOCH="1700000000", TZ="ICT-7")
        self.assertEqual(a, b)
        data = (self.tmp / "out" / "a.pyz").read_bytes()
        self.assertEqual(data, (self.tmp / "other" / "b.pyz").read_bytes())
        self.assertEqual(xt_pack.diagnose(data, (self.tmp / "other" / "b.pyz").read_bytes()), [])
        self.assertEqual(data, xt_pack.build_bytes(SCRIPTS, strict=True))  # và bằng bản dựng từ cây đang làm việc
        self.assert_fixed_layout(self.tmp / "out" / "a.pyz")

    def test_digest_is_the_pin_that_verify_accepts(self):
        scripts = write_inputs(self.tmp / "in", mtime_base=1_500_000_000, spread=7, decoys=True)
        pin = self.build(sys.executable, scripts, self.tmp / "xt.pyz")
        self.assertEqual(xt_pack.verify(self.tmp / "xt.pyz", SCRIPTS, pin), [])

    def test_umask_does_not_change_bytes(self):
        scripts = write_inputs(self.tmp / "in", mtime_base=1_500_000_000, spread=0, decoys=False)
        digests = []
        for mask in (0o000, 0o077):
            old = os.umask(mask)
            self.addCleanup(os.umask, old)
            digests.append(xt_pack.build(scripts, self.tmp / f"{mask}.pyz", strict=True))
        self.assertEqual(digests[0], digests[1])
        self.assertTrue((self.tmp / "63.pyz").stat().st_mode & 0o111)  # umask 0o077 vẫn chmod 755

    def test_one_changed_byte_is_detected_and_pinned_to_its_member(self):
        first = write_inputs(self.tmp / "one", mtime_base=1_000_000_000, spread=0, decoys=False)
        second = write_inputs(self.tmp / "two", mtime_base=1_000_000_000, spread=0, decoys=False)
        victim = second / "xt_flow.py"
        raw = bytearray(victim.read_bytes())
        raw[0] ^= 1  # đúng một byte, cùng kích thước
        victim.write_bytes(bytes(raw))
        a = self.build(sys.executable, first, self.tmp / "a.pyz")
        b = self.build(sys.executable, second, self.tmp / "b.pyz")
        self.assertNotEqual(a, b)
        lines = xt_pack.diagnose((self.tmp / "a.pyz").read_bytes(), (self.tmp / "b.pyz").read_bytes(), "a", "b")
        self.assertEqual(len(lines), 2, lines)
        self.assertRegex(lines[1], r"^thành viên xt_flow\.py: byte khác đầu tiên ở offset 0 \(0x.. so với 0x..\)")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(xt_pack.main(["compare", str(self.tmp / "a.pyz"), str(self.tmp / "b.pyz")]), 1)
        self.assertIn("xt_flow.py", err.getvalue())

    def test_member_diagnosis_for_missing_module_and_changed_version(self):
        first = write_inputs(self.tmp / "one", mtime_base=1_000_000_000, spread=0, decoys=False)
        second = write_inputs(self.tmp / "two", mtime_base=1_000_000_000, spread=0, decoys=False)
        (second.parent / "VERSION").write_text("0.0.0-other\n", encoding="utf-8")
        a = self.build(sys.executable, first, self.tmp / "a.pyz")
        b = self.build(sys.executable, second, self.tmp / "b.pyz")
        self.assertNotEqual(a, b)
        text = "\n".join(xt_pack.diagnose((self.tmp / "a.pyz").read_bytes(), (self.tmp / "b.pyz").read_bytes()))
        self.assertIn("thành viên VERSION: byte khác đầu tiên", text)
        (second / "xt_slots.py").unlink()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(xt_pack.main(["--scripts", str(second), "build", "--out", str(self.tmp / "c.pyz")]), 0)
        text = "\n".join(xt_pack.diagnose((self.tmp / "a.pyz").read_bytes(), (self.tmp / "c.pyz").read_bytes()))
        self.assertIn("thành viên chỉ có ở A: xt_slots.py", text)


class InterpreterMatrixTest(Builds):
    """CPython 3.13 so với 3.14 trở lên: `writestr(tên)` đọc `SOURCE_DATE_EPOCH` từ 3.14, bộ dựng không được phụ thuộc."""

    def test_probe_runs_on_at_least_the_current_interpreter(self):
        self.assertIn(tuple(sys.version_info[:3]), interpreters())

    def test_writestr_honours_source_date_epoch_only_from_3_14(self):
        """Tiền đề của ca hồi quy: nếu CPython đổi hành vi này lần nữa, test này đỏ trước khi bản dựng lệch."""
        for version, python in interpreters().items():
            for zone in ZONES:
                with self.subTest(version=version, zone=zone):
                    run = subprocess.run(
                        [python, "-I", "-c", SDE_PROBE],
                        capture_output=True,
                        text=True,
                        check=False,
                        env=clean_env(SOURCE_DATE_EPOCH="1700000000", TZ=zone),
                    )
                    self.assertEqual(run.returncode, 0, run.stderr)
                    probe = json.loads(run.stdout)
                    self.assertEqual(tuple(probe["version"]), version[:2])
                    # Chỉ kiểm epoch có được đọc (năm 2023 thay vì năm hiện tại): 3.14.4 đổi sang giờ địa phương
                    # (ngày 14 hoặc 15 theo TZ), 3.14.6 giữ UTC — múi giờ không phải tiền đề của ca hồi quy.
                    honoured = probe["date"][:3] in ([2023, 11, 14], [2023, 11, 15])
                    self.assertEqual(honoured, version[:2] >= (3, 14), probe)

    def test_pack_bytes_are_independent_of_interpreter_epoch_and_zone(self):
        scripts = write_inputs(self.tmp / "in", mtime_base=1_600_000_000, spread=13, decoys=False)
        expected = hashlib.sha256(xt_pack.build_bytes(SCRIPTS, strict=True)).hexdigest()
        for version, python in interpreters().items():
            variants = [{}, *({"SOURCE_DATE_EPOCH": e, "TZ": z} for e in EPOCHS for z in ZONES)]
            for env in variants:
                with self.subTest(version=version, env=env):
                    out = self.tmp / f"{'.'.join(map(str, version))}-{len(env)}-{env.get('SOURCE_DATE_EPOCH')}.pyz"
                    self.assertEqual(self.build(python, scripts, out, **env), expected)
                    self.assert_fixed_layout(out)


class GitArchiveRebuildTest(Builds):
    """Hai lần giải nén riêng của cùng `git archive HEAD` (đầu vào đã khai của bộ dựng), mỗi bản dựng bằng chính bộ dựng
    đã commit: chứng cứ kiểm chứng ở nguồn đã đóng băng, không phụ thuộc thay đổi chưa commit của cây làm việc."""

    def extract(self, dst: Path, mtime: int) -> Path:
        tar = subprocess.run(
            ["git", "archive", "--format=tar", "HEAD", "--", "scripts", "VERSION", xt_pack.TABLE_MEMBER],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        self.assertEqual(tar.returncode, 0, tar.stderr)
        dst.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as bundle:
            bundle.extractall(dst, filter="data")
        for path in dst.rglob("*"):
            os.utime(path, (mtime, mtime))
        return dst / "scripts"

    def test_two_extractions_of_head_rebuild_to_the_same_digest(self):
        first = self.extract(self.tmp / "clean-1", 1_000_000_000)
        second = self.extract(self.tmp / "x" / "clean-2", 1_800_000_000)
        a = self.build(sys.executable, first, self.tmp / "a" / "xt.pyz", first / "xt_pack.py")
        b = self.build(
            sys.executable,
            second,
            self.tmp / "b" / "xt.pyz",
            second / "xt_pack.py",
            SOURCE_DATE_EPOCH="1700000000",
            TZ="PST8PDT",
        )
        self.assertEqual(a, b)
        self.assertEqual((self.tmp / "a" / "xt.pyz").read_bytes(), (self.tmp / "b" / "xt.pyz").read_bytes())
        self.assert_fixed_layout(self.tmp / "a" / "xt.pyz")


class TreeInstallerManifestTest(Builds):
    """Cây `scripts/`, bộ cài và artefact cùng khớp phân loại (`ARTIFACT_SCRIPTS`, `PACKAGES`, `REPO_ONLY_*`)."""

    def members(self) -> dict[str, bytes]:
        return dict(xt_pack.entries(SCRIPTS, strict=True))

    def test_artifact_members_are_exactly_the_tree_minus_repo_only(self):
        self.assertEqual(xt_pack.unclassified(SCRIPTS), [])
        tree = {p.name for p in SCRIPTS.glob("xt*.py")} - set(xt_pack.REPO_ONLY_SCRIPTS)
        for pkg in xt_pack.PACKAGES:
            tree |= {p.relative_to(SCRIPTS).as_posix() for p in (SCRIPTS / pkg).rglob("*.py")}
        packaged = {n for n in self.members() if n.endswith(".py") and n != "__main__.py"}
        self.assertEqual(packaged, tree)

    def test_installer_copies_the_same_bytes_as_the_artifact_holds(self):
        xt_dir = self.tmp / ".xtemplates"
        xt_dir.mkdir()
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            install.install_framework(xt_dir, "repro")
        installed = {
            p.relative_to(xt_dir / "scripts").as_posix(): p.read_bytes()
            for p in (xt_dir / "scripts").rglob("*.py")
            if p.name != "check-links.py"
        }
        packaged = {n: d for n, d in self.members().items() if n.endswith(".py") and n != "__main__.py"}
        self.assertEqual(sorted(installed), sorted(packaged))
        self.assertEqual([n for n in packaged if installed[n] != packaged[n]], [])
        table = xt_dir / "framework" / "templates" / "harness" / "model-tiers.json"
        self.assertEqual(table.read_bytes(), self.members()[xt_pack.TABLE_MEMBER])


if __name__ == "__main__":
    unittest.main()
