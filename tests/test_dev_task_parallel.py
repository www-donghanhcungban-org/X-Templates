"""T-3708 (D-367, D-369): lệnh test TỰ DÒ của `scripts/dev-task.sh` — pytest có xdist chạy song song
(`python3 -P -m pytest -q -n <JOBS>`) trừ khi cấu hình tắt xdist; unittest giữ `discover -s tests` tuần tự như cũ;
`XT_JOBS` chọn số tiến trình (1 = `pytest -q`, trần 4×số nhân); không đặt hoặc rác → số nhân còn trống (`free_jobs`,
T-5338 — cùng công thức `free_cores` của xt_verify_pool.py, đối chiếu trên /proc/loadavg giả). Lệnh khai báo trong
xt.yaml không đổi.
Dự án giả trong thư mục tạm, PATH chỉ gồm công cụ cần thiết (không lọt pytest/ruff của máy), xdist giả qua PYTHONPATH;
"không có xdist" = `python3 -S` (che site-packages của máy) và không có xdist giả."""

from __future__ import annotations

import os
import py_compile
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Dict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt_slots
import xt_verify_pool as vp
from test_verify_parallel import FALLBACK_TEXTS, FREE_CASES, write_loadavg

ROOT = Path(__file__).resolve().parent.parent
TOOLS = "bash sh dirname basename grep sed awk tail head mktemp mkdir tee rm cat xargs getconf sort ls sleep touch env"
NPROC = 2  # `nproc` giả → trần XT_JOBS = 8
MANY = 4096  # `nproc` giả cho mặc định `free_jobs` (T-5338)
FAKE_PYTEST = '#!/bin/sh\necho "PYTEST-ARGS: $*"\nexit "${FAKE_PYTEST_RC:-0}"\n'
# `python3 -P -m pytest` (có xdist): module giả trên PYTHONPATH — in dấu khác lệnh `pytest` trên PATH để biết lệnh nào
# chạy; nạp các mô-đun pytest thật nạp sớm (`_pytest`, `pluggy`, `argparse` — giả hoặc stdlib) để lộ mô-đun gốc che chúng;
# exit theo FAKE_PYTEST_RC (mặc định 0) để giả bộ test đỏ.
FAKE_PYTEST_MODULE = (
    "import os\nimport sys\n\nimport _pytest\nimport argparse\nimport pluggy\n\n"
    'print("PYTEST-MODULE-ARGS: " + " ".join(sys.argv[1:]))\nsys.exit(int(os.environ.get("FAKE_PYTEST_RC", "0")))\n'
)
SHADOW = "raise SystemExit(0)\n"  # mô-đun ở gốc che pytest: nếu được nạp, lệnh test exit 0 — xanh giả
OK_MODULE = "import unittest\n\n\nclass A(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
HINT = "cài pytest-xdist để chạy test song song"
ENV_CMD = "sh -c 'echo J=${XT_JOBS:-vắng} S=${XT_SLOTS:-vắng}'"  # lệnh test giả in hai biến ô CPU (T-5339)
FUNCS = (r"^ncpu\(\) \{[^\n]*\}$", r"^free_jobs\(\) \{.*?^\}$")  # hàm bash cắt từ dev-task.sh (test đối chiếu)


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class DevTaskParallelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.tmp / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "dev-task.sh", self.tmp / "scripts" / "dev-task.sh")
        (self.tmp / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
        self.bin = self.tmp / ".bin"
        self.bin.mkdir()
        for tool in TOOLS.split():
            path = shutil.which(tool)
            if path:
                (self.bin / tool).symlink_to(path)
        self.script(self.bin / "nproc", f"#!/bin/sh\necho {NPROC}\n")
        self.python(site=True)
        self.pypath = self.tmp / ".py"
        self.pypath.mkdir()

    @staticmethod
    def script(path: Path, body: str) -> None:
        path.write_text(body, encoding="utf-8")
        path.chmod(0o755)

    def python(self, site: bool, no_p: bool = False) -> None:
        flag = "" if site else " -S"  # -S: không nạp site-packages → xdist thật của máy (nếu có) không thấy được
        # no_p: giả python3 < 3.11 — không biết `-P` (CPython: "Unknown option", exit 2).
        old = 'case "$1" in -P) echo "Unknown option: -P" >&2; exit 2 ;; esac\n' if no_p else ""
        self.script(self.bin / "python3", f'#!/bin/sh\n{old}exec "{sys.executable}"{flag} "$@"\n')

    def pytest(self, xdist: bool) -> None:
        self.script(self.bin / "pytest", FAKE_PYTEST)
        (self.pypath / "pytest.py").write_text(FAKE_PYTEST_MODULE, encoding="utf-8")
        (self.pypath / "pluggy.py").write_text("", encoding="utf-8")
        (self.pypath / "_pytest").mkdir(exist_ok=True)
        (self.pypath / "_pytest" / "__init__.py").write_text("", encoding="utf-8")
        if xdist:
            (self.pypath / "xdist").mkdir(exist_ok=True)
            (self.pypath / "xdist" / "__init__.py").write_text("", encoding="utf-8")
        self.python(site=False)  # xdist chỉ từ PYTHONPATH giả

    def dt(self, *args: str, jobs: str | None = None, **extra: str) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": str(self.bin),
            "HOME": str(self.tmp),
            "PYTHONPATH": str(self.pypath),
            "CLAUDE_PROJECT_DIR": str(self.tmp),
            **extra,
        }
        env.update({k: v for k, v in os.environ.items() if k.startswith("COVERAGE")})  # coverage subprocess của cổng
        if jobs is not None:
            env["XT_JOBS"] = jobs
        cmd = [shutil.which("bash") or "bash", str(self.tmp / "scripts" / "dev-task.sh"), *args]
        return subprocess.run(cmd, capture_output=True, text=True, cwd=self.tmp, env=env, timeout=120)

    def ran(self, r: subprocess.CompletedProcess[str]) -> str:
        m = re.search(r"^\[dev-task\] run \[test\]: (.*)$", r.stderr, re.M)
        self.assertIsNotNone(m, r.stderr)
        return m.group(1) if m else ""

    def many_cpus(self) -> None:
        """`nproc` giả rất lớn: số nhân còn trống (`free_jobs`, T-5338) luôn ≥ 2 dù máy thật đang tải → `-n N` tất định."""
        self.script(self.bin / "nproc", f"#!/bin/sh\necho {MANY}\n")

    def free_n(self, r: subprocess.CompletedProcess[str]) -> int:
        """N của `-n N` mặc định: `nproc` giả trừ số tiến trình đang chạy thật (≪ 1000) — không phải `auto`, không phải
        dự phòng nửa số nhân (máy Linux có /proc/loadavg)."""
        m = re.fullmatch(r"python3 -P -m pytest -q -n ([0-9]+)", self.ran(r))
        self.assertIsNotNone(m, r.stderr)
        n = int(m.group(1)) if m else 0
        self.assertTrue(MANY - 1000 <= n <= MANY, n)
        return n

    def make_tests(self, **mods: str) -> None:  # không đặt tên `test…`: unittest sẽ gom hàm phụ thành test
        d = self.tmp / "tests"
        d.mkdir(exist_ok=True)
        for name, body in mods.items():
            (d / f"{name}.py").write_text(body, encoding="utf-8")

    # --- pytest ---------------------------------------------------------------------------------------------------
    def test_pytest_with_xdist_runs_n_jobs(self):
        """Có xdist → `python3 -P -m pytest`: cùng interpreter vừa tìm thấy xdist (pytest trên PATH có thể là pipx/venv
        khác không có xdist → `-n` lỗi "unrecognized arguments")."""
        self.pytest(xdist=True)
        self.many_cpus()
        for jobs in (None, "3", "8", "abc", "0"):
            with self.subTest(jobs=jobs):
                r = self.dt("test", jobs=jobs)
                self.assertEqual(r.returncode, 0, r.stderr)
                n = self.free_n(r) if jobs in (None, "abc", "0") else int(jobs)
                self.assertEqual(self.ran(r), f"python3 -P -m pytest -q -n {n}")
                self.assertIn(f"PYTEST-MODULE-ARGS: -q -n {n}", r.stdout)
                self.assertNotIn("PYTEST-ARGS", r.stdout)  # không chạy pytest trên PATH
                self.assertNotIn(HINT, r.stderr)
                self.assertNotIn("vượt trần", r.stderr)
        self.assertIn("XT_JOBS='abc' không phải số nguyên dương", self.dt("test", jobs="abc").stderr)

    def test_pytest_default_one_free_core_is_sequential(self):
        """T-5338: một nhân → nhân còn trống luôn 1 (chính tiến trình đo được trừ, sàn 1) → `pytest -q`, không `-n`."""
        self.pytest(xdist=True)
        self.script(self.bin / "nproc", "#!/bin/sh\necho 1\n")
        r = self.dt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.ran(r), "pytest -q")
        self.assertIn("PYTEST-ARGS: -q\n", r.stdout)

    def test_pytest_jobs_above_cap_is_capped(self):
        self.pytest(xdist=True)
        for jobs in ("9", "100000", "999999"):
            with self.subTest(jobs=jobs):
                r = self.dt("test", jobs=jobs)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.ran(r), f"python3 -P -m pytest -q -n {4 * NPROC}")
                self.assertEqual(r.stderr.count(f"XT_JOBS={jobs} vượt trần 4×số nhân — dùng {4 * NPROC}"), 1, r.stderr)

    def test_pytest_jobs_one_is_sequential(self):
        for xdist in (True, False):
            with self.subTest(xdist=xdist):
                self.pytest(xdist=xdist)
                r = self.dt("test", jobs="1")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.ran(r), "pytest -q")
                self.assertIn("PYTEST-ARGS: -q\n", r.stdout)
                self.assertNotIn(HINT, r.stderr)  # đã chọn tuần tự: không gợi ý

    def test_pytest_without_xdist_hints_once(self):
        self.pytest(xdist=False)
        (self.tmp / "xt.yaml").write_text('lint: "true | cat"\ntypecheck: ""\nbuild: ""\n', encoding="utf-8")
        for task in ("test", "gate", "gate-par"):
            with self.subTest(task=task):
                r = self.dt(task)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.ran(r), "pytest -q")
                self.assertIn("PYTEST-ARGS: -q\n", r.stdout + r.stderr)
                self.assertEqual(r.stderr.count(HINT), 1, r.stderr)

    def test_pytest_xdist_disabled_by_config_runs_plain(self):
        """Cấu hình tắt xdist có chủ ý → `pytest -q` như cũ, không `-n` (pytest sẽ lỗi "unrecognized arguments"), không
        gợi ý cài xdist."""
        cases = {
            "pyproject addopts": (
                "pyproject.toml",
                "[project]\nname = 'x'\n[tool.pytest.ini_options]\naddopts = \"-p no:xdist\"\n",
                {},
            ),
            "pytest.ini": ("pytest.ini", "[pytest]\naddopts = -p no:xdist\n", {}),
            "setup.cfg": ("setup.cfg", "[tool:pytest]\naddopts = -pno:xdist\n", {}),
            "tox.ini": ("tox.ini", "[pytest]\naddopts = -p no:xdist\n", {}),
            "autoload env": (None, "", {"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}),
            "addopts env": (None, "", {"PYTEST_ADDOPTS": "-q -p no:xdist"}),
        }
        for xdist in (True, False):
            for name, (cfg, body, env) in cases.items():
                with self.subTest(xdist=xdist, case=name):
                    self.pytest(xdist=xdist)
                    path = self.tmp / cfg if cfg else None
                    old = path.read_text(encoding="utf-8") if path and path.exists() else None
                    if path:
                        path.write_text(body, encoding="utf-8")
                    r = self.dt("test", **env)
                    if path and old is None:
                        path.unlink()
                    elif path and old is not None:
                        path.write_text(old, encoding="utf-8")
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertEqual(self.ran(r), "pytest -q")
                    self.assertIn("PYTEST-ARGS: -q\n", r.stdout)
                    self.assertNotIn(HINT, r.stderr)

    def test_pytest_root_module_shadowing_is_not_false_green(self):
        """D-371, review #446: `python3 -m` thêm cwd vào `sys.path` → mô-đun ở gốc trùng tên mô-đun pytest nạp (`pytest`,
        `xdist`, `_pytest`, `pluggy`, `argparse`; tệp, gói hay `.pyc` trần) chạy thay pytest — bộ test đỏ ra exit 0. `-P`
        không thêm cwd: pytest thật chạy, đỏ vẫn đỏ; dò xdist cũng không bị `xdist.py` ở gốc đánh lừa."""
        self.pytest(xdist=True)
        self.many_cpus()

        def pyc(p: Path) -> None:
            src = self.tmp / ".shadow_src.py"
            src.write_text(SHADOW, encoding="utf-8")
            py_compile.compile(str(src), cfile=str(p), doraise=True)
            src.unlink()

        for name, make in (
            ("pytest.py", lambda p: p.write_text(SHADOW, encoding="utf-8")),
            ("xdist.py", lambda p: p.write_text(SHADOW, encoding="utf-8")),
            ("pytest", lambda p: (p.mkdir(), (p / "__init__.py").write_text(SHADOW, encoding="utf-8"))),
            ("_pytest", lambda p: (p.mkdir(), (p / "__init__.py").write_text(SHADOW, encoding="utf-8"))),
            ("pluggy.py", lambda p: p.write_text(SHADOW, encoding="utf-8")),
            ("argparse.py", lambda p: p.write_text(SHADOW, encoding="utf-8")),
            ("pytest.pyc", pyc),
        ):
            with self.subTest(shadow=name):
                path = self.tmp / name
                make(path)
                try:
                    r = self.dt("test", FAKE_PYTEST_RC="1")
                finally:
                    shutil.rmtree(path) if path.is_dir() else path.unlink()
                self.assertEqual(r.returncode, 1, r.stderr)  # đỏ thật, không xanh giả
                n = self.free_n(r)
                self.assertEqual(self.ran(r), f"python3 -P -m pytest -q -n {n}")
                self.assertIn(f"PYTEST-MODULE-ARGS: -q -n {n}", r.stdout)
        (self.tmp / "conftest.py").write_text("", encoding="utf-8")  # cấu hình pytest hợp lệ: vẫn song song
        r = self.dt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.ran(r), f"python3 -P -m pytest -q -n {self.free_n(r)}")

    def test_pytest_python_without_safe_path_runs_plain(self):
        """python3 < 3.11 không có `-P` → `pytest -q` không `-n` như trước #444, log lý do (trừ XT_JOBS=1)."""
        self.pytest(xdist=True)
        self.python(site=False, no_p=True)
        for jobs in (None, "1"):
            with self.subTest(jobs=jobs):
                r = self.dt("test", jobs=jobs)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.ran(r), "pytest -q")
                self.assertIn("PYTEST-ARGS: -q\n", r.stdout)
                self.assertNotIn(HINT, r.stderr)
                self.assertEqual(r.stderr.count("không có '-P'"), 0 if jobs == "1" else 1, r.stderr)

    def test_pytest_empty_autoload_env_is_not_disabled(self):
        self.pytest(xdist=True)
        self.many_cpus()
        r = self.dt("test", PYTEST_DISABLE_PLUGIN_AUTOLOAD="", PYTEST_ADDOPTS="-q")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.ran(r), f"python3 -P -m pytest -q -n {self.free_n(r)}")

    def test_declared_test_command_unchanged(self):
        self.pytest(xdist=True)
        (self.tmp / "xt.yaml").write_text("test: python3 -c 'print(\"DECL\")'\n", encoding="utf-8")
        r = self.dt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.ran(r), "python3 -c 'print(\"DECL\")'")
        self.assertNotIn("PYTEST-ARGS", r.stdout)

    # --- unittest: discover tuần tự như cũ (D-369) -----------------------------------------------------------------
    def test_unittest_keeps_sequential_discover(self):
        self.make_tests(test_a=OK_MODULE)
        for jobs in (None, "1", "4", "abc"):
            with self.subTest(jobs=jobs):
                r = self.dt("test", jobs=jobs)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.ran(r), "python3 -m unittest discover -s tests")
                self.assertNotIn("xargs", r.stderr)
                self.assertNotIn(HINT, r.stderr)

    def test_unittest_setupclass_skip_is_green(self):
        """S1 của review #444: setUpClass ném SkipTest — discover xanh (bộ chia theo module cũ ra exit 5)."""
        self.make_tests(
            test_a=OK_MODULE,
            test_integ="import unittest\n\n\nclass Integ(unittest.TestCase):\n    @classmethod\n"
            "    def setUpClass(cls):\n        raise unittest.SkipTest('no docker')\n\n"
            "    def test_x(self):\n        pass\n",
        )
        r = self.dt("test", jobs="4")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("skipped=1", r.stderr)

    def test_unittest_contract_class_from_other_module_is_red(self):
        """S11 của review #444: lớp test sinh từ module phụ (contract) — discover chạy nó và đỏ đúng lỗi (bộ chia theo
        module cũ bỏ sót lớp → xanh giả)."""
        (self.tmp / "stores.py").write_text(
            "class Mem:\n    def __init__(self):\n        self.d = {}\n\n    def put(self, k, v):\n"
            "        self.d[k] = v\n\n    def get(self, k):\n        return self.d[k]\n\n\n"
            "class Broken(Mem):\n    def get(self, k):\n        return None\n",
            encoding="utf-8",
        )
        self.make_tests(
            contract="import unittest\n\n\ndef contract_for(cls):\n    class C(unittest.TestCase):\n"
            "        def test_roundtrip(self):\n            s = cls()\n            s.put('k', 1)\n"
            "            self.assertEqual(s.get('k'), 1)\n\n    C.__name__ = cls.__name__ + 'Contract'\n    return C\n",
            test_stores="from contract import contract_for\nfrom stores import Broken, Mem\n\n"
            "MemContract = contract_for(Mem)\nBrokenContract = contract_for(Broken)\n",
        )
        r = self.dt("test", jobs="4")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("Ran 2 tests", r.stderr)
        self.assertIn("FAILED (failures=1)", r.stderr)

    def test_unittest_import_error_is_red(self):
        self.make_tests(test_a=OK_MODULE, test_broken="import khong_co_module_nay\n")
        r = self.dt("test")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("khong_co_module_nay", r.stderr)

    def test_unittest_no_tests_is_red_like_before(self):
        self.make_tests(helper="X = 1\n")
        r = self.dt("test")
        self.assertEqual(r.returncode, 5, r.stderr)
        self.assertIn("Ran 0 tests", r.stderr)

    def test_detected_commands_pass_guard(self):
        """Dự án đích có xt.py + guard cạnh dev-task.sh → lệnh tự dò qua `guard-check` (LOOP-STOP-027): lệnh mới được
        chạy ở cả chính sách mặc định lẫn strict; guard vẫn sống (lệnh khai báo bị cấm → 126, không chạy)."""
        shutil.copy(ROOT / "scripts" / "xt.py", self.tmp / "scripts" / "xt.py")
        shutil.copytree(ROOT / ".claude" / "hooks", self.tmp / ".claude" / "hooks")
        self.make_tests(test_a=OK_MODULE)
        for policy in ("default", "strict"):
            with self.subTest(policy=policy):
                r = self.dt("test", XT_GUARD_POLICY=policy)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.ran(r), "python3 -m unittest discover -s tests")
                (self.tmp / "xt.yaml").write_text("test: git push --force origin main\n", encoding="utf-8")
                try:
                    r = self.dt("test", XT_GUARD_POLICY=policy)
                    self.assertEqual(r.returncode, 126, r.stderr)
                finally:
                    (self.tmp / "xt.yaml").unlink(missing_ok=True)
        self.pytest(xdist=True)
        for policy in ("default", "strict"):
            with self.subTest(policy=policy, runner="pytest"):
                r = self.dt("test", jobs="3", XT_GUARD_POLICY=policy)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("PYTEST-MODULE-ARGS: -q -n 3", r.stdout)

    # --- T-5339 (D-791, ADR-0164): lệnh nặng giữ ô CPU dùng chung qua `xt_slots.py hold` ---------------------------------
    # Cô lập khoá và chỉ số tải của máy thử, kể cả khi tiến trình cha đang giữ mọi ô.

    def slots(self, test_cmd: str = ENV_CMD, **keys: str) -> Path:
        src = (ROOT / "scripts" / "xt_slots.py").read_text(encoding="utf-8")
        self.assertIn('SLOT_BASE = Path("/tmp")', src)
        src = src.replace('SLOT_BASE = Path("/tmp")', 'SLOT_BASE = Path.home() / ".t"')
        src = src.replace('LOADAVG = "/proc/loadavg"', 'LOADAVG = "absent"')
        (self.tmp / "scripts" / "xt_slots.py").write_text(src, encoding="utf-8")
        yaml = {"test": test_cmd, **keys}
        (self.tmp / "xt.yaml").write_text("".join(f"{k}: {v}\n" for k, v in yaml.items()), encoding="utf-8")
        self.tmpdir = self.tmp / ".t"
        self.tmpdir.mkdir(exist_ok=True)
        return self.tmpdir / f"xt-slots-{os.getuid()}"

    def sdt(self, *args: str, **extra: str) -> subprocess.CompletedProcess[str]:
        return self.dt(*args, **{"TMPDIR": str(self.tmpdir), "XT_SLOTS": "2", **extra})

    def free(self, root: Path, wait: float = 0.2) -> int:
        with xt_slots.acquire(2, wait=wait, root=root, total=2) as h:
            return h.count

    def test_heavy_task_holds_slots_and_releases(self) -> None:
        root = self.slots()
        r = self.sdt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("J=2 S=0", r.stdout)  # XT_JOBS = số ô giữ; cây con không gom lồng
        self.assertRegex(r.stderr, r"ô CPU: giữ 2/2 ô \(muốn mọi\), chờ [0-9.]+ s → XT_JOBS=2")
        self.assertEqual(self.free(root), 2)  # đã nhả
        r = self.sdt("test", jobs="1")  # người dùng đặt XT_JOBS → muốn đúng chừng đó
        self.assertIn("J=1 S=0", r.stdout)
        self.assertIn("giữ 1/2 ô (muốn 1)", r.stderr)
        r = self.sdt("gate")  # gate: chỉ `test` giữ ô
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.count("ô CPU: giữ"), 1)

    def test_fail_open_without_slots(self) -> None:
        """XT_SLOTS=0 (tắt/tổ tiên đã giữ), thiếu mô-đun, lệnh no-op → chạy như trước, không đặt biến."""
        self.slots()
        r = self.sdt("test", XT_SLOTS="0")
        self.assertEqual((r.returncode, "ô CPU" in r.stderr), (0, False), r.stderr)
        self.assertIn("J=vắng S=0", r.stdout)
        (self.tmp / "scripts" / "xt_slots.py").unlink()
        r = self.sdt("test")
        self.assertEqual((r.returncode, "ô CPU" in r.stderr), (0, False), r.stderr)
        self.assertIn("J=vắng S=2", r.stdout)
        self.slots(test_cmd="true")
        r = self.sdt("test")
        self.assertEqual((r.returncode, "ô CPU" in r.stderr), (0, False), r.stderr)

    def test_incomplete_grant_or_dead_holder_never_starts_task(self) -> None:
        self.slots(test_list="echo a", test_unit=ENV_CMD)
        helper = self.bin / "py-hong"
        for line in ("0 0 0.0", "0 2 300", "1 2 300", "2 x 0", "3 2 0", ""):
            with self.subTest(line=line):
                self.script(helper, f'#!/bin/sh\necho "{line}"\nexit 1\n')
                r = self.sdt("test", XT_FRAMEWORK_PYTHON=str(helper))
                self.assertNotEqual(r.returncode, 0, r.stderr)
                self.assertNotIn("J=", r.stdout)
        r = self.sdt("test-shard", "1", "1", XT_FRAMEWORK_PYTHON=str(helper))
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("J=", r.stdout)

    def test_other_heavy_tasks_use_the_same_slots(self) -> None:
        self.slots(build=ENV_CMD, typecheck=ENV_CMD, lint=ENV_CMD, critical=ENV_CMD, test_floor=ENV_CMD, e2e=ENV_CMD)
        for task, count in (("gate", 6), ("e2e", 1)):
            with self.subTest(task=task):
                r = self.sdt(task)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.count("J=2 S=0"), count, r.stderr)
        r = self.sdt("gate-par")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.count("ô CPU: giữ"), 1)
        self.assertEqual(r.stderr.count("J=1 S=0"), 2, r.stderr)
        self.assertEqual(r.stderr.count("J=2 S=0"), 4, r.stderr)
        self.slots(test_combine=ENV_CMD)
        r = self.sdt("test-combine", str(self.tmpdir))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("J=1 S=0", r.stdout)

    def test_pytest_detected_uses_held_slots(self) -> None:
        self.slots()
        (self.tmp / "xt.yaml").unlink()
        self.pytest(xdist=True)
        self.python(site=True)  # python3 thật cho `hold`; xdist giả vẫn trên PYTHONPATH
        r = self.sdt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.ran(r), "python3 -P -m pytest -q -n 2")

    def test_gate_par_respects_budget_across_groups(self) -> None:
        for budget, expected in ((1, [1, 1, 1]), (2, [1, 1, 2]), (3, [1, 1, 1]), (6, [1, 1, 4])):
            with self.subTest(budget=budget):
                # Giả lập sáu nhân để kiểm cùng hợp đồng trên máy CI nhỏ.
                self.slots(typecheck=ENV_CMD, lint=ENV_CMD)
                script = self.tmp / "scripts" / "xt_slots.py"
                script.write_text(script.read_text().replace("os.process_cpu_count()", "6"))
                r = self.sdt("gate-par", XT_SLOTS=str(budget))
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual([int(x) for x in re.findall(r"^J=(\d+) S=0$", r.stderr, re.M)], expected, r.stderr)

    def test_gate_par_one_slot_finishes_each_group_before_the_next(self) -> None:
        self.slots(
            typecheck="sleep 0.2 && touch first", lint="test -f first && touch second", test_cmd="test -f second"
        )
        r = self.sdt("gate-par", XT_SLOTS="1")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_gate_par_two_slots_waits_for_both_and_keeps_first_error(self) -> None:
        self.slots(
            typecheck="sleep 0.2 && touch typed && exit 3",
            lint="touch linted && exit 5",
            build="test -f typed && test -f linted && touch built",
        )
        r = self.sdt("gate-par")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertTrue((self.tmp / "built").exists(), r.stderr)
        self.assertIn("J=2 S=0", r.stderr)

    def test_windows_holder_uses_byte_locks_without_fcntl(self) -> None:
        self.slots()
        script = self.tmp / "scripts" / "xt_slots.py"
        standin = """
sys.modules["fcntl"] = None
crt = types.ModuleType("msvcrt")
crt.LK_NBLCK = 2
def lock(fd, mode, length):
    assert (mode, length) == (2, 1)
    with open("locks", "a") as f:
        f.write("x")
crt.locking = lock
sys.modules["msvcrt"] = crt
"""
        script.write_text(
            script.read_text().replace('if __name__ == "__main__":', standin + '\nif __name__ == "__main__":')
        )
        r = self.sdt("test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("J=2 S=0", r.stdout)
        self.assertEqual((self.tmp / "locks").read_text(), "xxx")

    def test_shard_wants_at_most_its_ids(self) -> None:
        self.slots(test_list="sh -c 'echo a'", test_unit=ENV_CMD)  # một id → muốn 1 ô dù tổng 2
        r = self.sdt("test-shard", "1", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("giữ 1/2 ô (muốn 1)", r.stderr)
        self.assertIn("J=1 S=0", r.stdout)

    def test_two_heavy_sources_never_overlap_beyond_total(self) -> None:
        """Hai lệnh nặng cùng lúc, mỗi lệnh muốn mọi ô (2): lệnh sau chờ lệnh trước nhả rồi mới chạy — tổng ô đang
        dùng không vượt tổng nhân; lệnh sau không bị bỏ đói (chạy đủ 2 ô ngay khi được nhả)."""
        marks = self.tmp / "marks"
        marks.mkdir()
        work = (
            'python3 -c \'import os,time; d=os.environ["M"]; p=str(os.getpid()); open(d+"/s"+p,"w").write('
            'str(time.time())); time.sleep(1); open(d+"/e"+p,"w").write(str(time.time())); '
            'print("J="+os.environ["XT_JOBS"])\''
        )
        self.slots(test_cmd=work)
        env = self.env(TMPDIR=str(self.tmpdir), XT_SLOTS="2", M=str(marks))
        cmd = [shutil.which("bash") or "bash", str(self.tmp / "scripts" / "dev-task.sh"), "test"]
        procs = [
            subprocess.Popen(cmd, cwd=self.tmp, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        ]
        time.sleep(0.3)
        target = self.tmp / "target"
        target.mkdir()
        shutil.copytree(self.tmp / "scripts", target / ".xtemplates" / "scripts")
        shutil.copy(self.tmp / "xt.yaml", target)
        dest = [cmd[0], str(target / ".xtemplates" / "scripts" / "dev-task.sh"), "test"]
        env = {**env, "TMPDIR": str(target), "CLAUDE_PROJECT_DIR": str(target)}
        procs.append(
            subprocess.Popen(dest, cwd=target, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        )
        outs = [p.communicate(timeout=120) for p in procs]
        self.assertEqual([p.returncode for p in procs], [0, 0], outs)
        self.assertEqual([o[0].strip() for o in outs], ["J=2", "J=2"])
        spans = sorted(
            (float((marks / f"s{p}").read_text()), float((marks / f"e{p}").read_text()))
            for p in {f.name[1:] for f in marks.iterdir()}
        )
        self.assertEqual(len(spans), 2)
        self.assertLessEqual(spans[0][1], spans[1][0])  # không chồng: 2 + 2 > 2 ô

    def test_slots_released_when_interrupted(self) -> None:
        """Bash của dev-task chết giữa lệnh (TERM của hook hết giờ, `kill -9`) → ống tới `hold` đóng → ô nhả ngay."""
        root = self.slots(test_cmd="python3 -c 'import time; print(\"chạy\", flush=True); time.sleep(60)'")
        cmd = [shutil.which("bash") or "bash", str(self.tmp / "scripts" / "dev-task.sh"), "test"]
        for sig in (signal.SIGTERM, signal.SIGKILL):
            with self.subTest(sig=sig):
                env = self.env(TMPDIR=str(self.tmpdir), XT_SLOTS="2")
                p = subprocess.Popen(
                    cmd,
                    cwd=self.tmp,
                    env=env,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self.addCleanup(self.killpg, p.pid)
                self.assertEqual(p.stdout.readline().strip() if p.stdout else "", "chạy")
                self.assertEqual(self.free(root), 0)  # đang giữ
                os.kill(p.pid, sig)  # chỉ bash; lệnh con (sleep) còn sống
                p.wait(timeout=30)
                self.assertEqual(self.free(root, wait=20), 2)
                self.killpg(p.pid)
                if p.stdout:
                    p.stdout.close()

    @staticmethod
    def killpg(pgid: int) -> None:
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def env(self, **extra: str) -> Dict[str, str]:
        return {
            "PATH": str(self.bin),
            "HOME": str(self.tmp),
            "PYTHONPATH": str(self.pypath),
            "CLAUDE_PROJECT_DIR": str(self.tmp),
            "XT_HISTORY": "off",
            **extra,
        }


@unittest.skipIf(shutil.which("bash") is None, "cần bash")
class FreeJobsParityTest(unittest.TestCase):
    """T-5338: `free_jobs` của dev-task.sh (bash thuần, đọc /proc/loadavg) và `free_cores` của xt_verify_pool.py cho
    cùng số trên cùng /proc/loadavg giả và cùng số nhân — hàm bash được cắt nguyên văn từ dev-task.sh, chạy với `nproc`
    giả trên PATH; tệp giả truyền qua `$1` (không thêm biến môi trường mới)."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        src = (ROOT / "scripts" / "dev-task.sh").read_text(encoding="utf-8")
        funcs = [re.search(pattern, src, re.M | re.S) for pattern in FUNCS]
        self.assertTrue(all(funcs), FUNCS)
        self.body = "\n".join(m.group(0) for m in funcs if m) + '\nfree_jobs "$1"\n'
        (self.tmp / "bin").mkdir()

    def bash(self, cpus: int, path: Path) -> str:
        DevTaskParallelTest.script(self.tmp / "bin" / "nproc", f"#!/bin/sh\necho {cpus}\n")
        cmd = [shutil.which("bash") or "bash", "-uo", "pipefail", "-c", self.body, "_", str(path)]
        r = subprocess.run(cmd, capture_output=True, text=True, env={"PATH": str(self.tmp / "bin")}, timeout=30)
        self.assertEqual((r.returncode, r.stderr), (0, ""), path)
        return r.stdout

    def test_same_jobs_as_python_on_fake_loadavg(self) -> None:
        cases = [(text, cpus) for text, cpus, _ in FREE_CASES]
        cases += [(text, cpus) for text in FALLBACK_TEXTS for cpus in (18, 7, 1)]
        for text, cpus in cases:
            with self.subTest(text=text, cpus=cpus):
                path = write_loadavg(self.tmp, text)
                want = vp.free_cores(cpus, str(path))
                self.assertEqual(self.bash(cpus, path), str(want))
        for text, cpus, want in FREE_CASES:  # đúng số mong đợi, không chỉ khớp nhau
            with self.subTest(expected=text):
                self.assertEqual(self.bash(cpus, write_loadavg(self.tmp, text)), str(want))

    def test_missing_file_falls_back_to_half(self) -> None:
        for cpus, want in ((18, "9"), (7, "3"), (1, "1")):
            with self.subTest(cpus=cpus):
                self.assertEqual(self.bash(cpus, self.tmp / "khong-co"), want)
                self.assertEqual(self.bash(cpus, self.tmp), want)  # thư mục: không đọc được
                self.assertEqual(vp.free_cores(cpus, str(self.tmp / "khong-co")), int(want))

    def test_real_proc_loadavg_in_range(self) -> None:
        got = int(self.bash(4096, Path("/proc/loadavg")))
        self.assertTrue(1 <= got <= 4096, got)


if __name__ == "__main__":
    unittest.main()
