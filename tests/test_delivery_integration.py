"""E2E giao hàng qua CLI thật trong repo git tạm (T-5411, DE-I05).

Luồng đi đủ cài → cấu hình → compose → plan → kiểm → record → đọc evidence, mỗi bước là một tiến trình con
(`install.py`, rồi `xt.py` và `dev-task.sh` của bản đã cài ở `.xtemplates/`) chạy ở thư mục tạm có `git init`. Mỗi bước
lưu exit, task, phạm vi (`scope`) vào `trace`; ca xanh so `trace` và trạng thái cuối với
`tests/fixtures/delivery/expected.json`. Ca Gate đỏ, bằng chứng không khớp và Gate rỗng phải dừng đúng bước: không tick
PLAN, không để lại bằng chứng xanh cho task đó.

Dịch vụ ngoài dùng adapter giả: `gh`/`curl` là shim lỗi đặt đầu PATH (`nonet.make_shims`), mọi lời gọi ghi vào log và
test khẳng định log rỗng — không mạng, không GitHub thật. Môi trường tiến trình con bỏ `GIT_*`/`CLAUDE*`/`XT_*` của
người gọi (khỏi trỏ vào repo khung hay phiên hiện tại); `XT_SLOTS=0` để không chờ ô CPU dùng chung của máy.

Các ca đỏ/lệch/rỗng không dựng lại từ đầu: một repo nền đi thật qua các bước cài → cấu hình → compose → plan → kiểm,
dựng một lần cho cả lớp rồi sao chép cho từng test (trạng thái vòng `.autopilot/` không chứa đường tuyệt đối).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import nonet

FIXTURE = HERE / "fixtures" / "delivery"
# Hạn chống treo của một tiến trình con (giây), không phải trần tốc độ: một bước bình thường xong trong vài giây.
HANG = 240
GATE_T1 = "python3 -m unittest product.check_calc"
GATE_T2 = "python3 -m unittest product.check_fmt"
LINT = "python3 -m compileall -q product"
TEST = "python3 -m unittest product.check_calc product.check_fmt"
VERDICT_RE = re.compile(r"verdict: (\S+)")
TASK_LINE_RE = re.compile(r"^- \[(.)\] `(T-\d+)`", re.M)


class Run:
    """Kết quả một lệnh: argv, exit, stdout/stderr (`dump()` làm thông điệp khi khẳng định trượt)."""

    def __init__(self, argv: list[str], proc: subprocess.CompletedProcess[str]) -> None:
        self.argv, self.exit, self.out, self.err = argv, proc.returncode, proc.stdout, proc.stderr

    def dump(self) -> str:
        return f"{' '.join(self.argv)}\nexit={self.exit}\n--- stdout\n{self.out}\n--- stderr\n{self.err}"

    @property
    def text(self) -> str:
        return self.out + self.err

    @property
    def verdict(self) -> str:
        found = VERDICT_RE.search(self.out)
        return found[1] if found else ""


def ensure(run: Run, code: int = 0) -> Run:
    """Bước phải có exit `code`, không thì ném lỗi kèm toàn bộ đầu ra."""
    if run.exit != code:
        raise AssertionError(f"mong exit {code}\n{run.dump()}")
    return run


class Workspace:
    """Repo tạm + môi trường sạch + `trace` các bước đã chạy."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.repo = root / "repo"
        self.trace: list[dict[str, Any]] = []
        shims, home = root / "shims", root / "home"
        for d in (self.repo, shims, home):
            d.mkdir(parents=True, exist_ok=True)
        self.net_log = nonet.make_shims(shims)
        self.env = self.clean_env(shims, home)

    def clean_env(self, shims: Path, home: Path) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE", "XT_", "NET_SHIM"))}
        env.update(
            PATH=f"{shims}{os.pathsep}{env.get('PATH', '')}",
            NET_SHIM_LOG=str(self.net_log),
            HOME=str(home),
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_SYSTEM=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CEILING_DIRECTORIES=str(self.root),
            PYTHONDONTWRITEBYTECODE="1",
            XT_SLOTS="0",
            XT_HISTORY="off",
        )
        return env

    @classmethod
    def clone(cls, base: Workspace, root: Path) -> Workspace:
        """Bản sao độc lập của `base` (repo + trace) ở `root` cho một test."""
        ws = cls(root)
        shutil.rmtree(ws.repo)
        shutil.copytree(base.repo, ws.repo, symlinks=True)
        ws.trace = json.loads(json.dumps(base.trace))
        return ws

    # ------------------------------------------------------------------ chạy lệnh

    def exec(self, argv: list[str]) -> Run:
        proc = subprocess.run(
            argv,
            cwd=self.repo,
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=HANG,
            check=False,
        )
        return Run(argv, proc)

    def git(self, *args: str) -> Run:
        ident = ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false"]
        return ensure(self.exec(["git", "-c", "core.hooksPath=" + os.devnull, *ident, *args]))

    def step(self, name: str, argv: list[str]) -> Run:
        run = self.exec(argv)
        self.trace.append({"step": name, "exit": run.exit, "task": None, "scope": None})
        return run

    def xt(self, name: str, *args: str) -> Run:
        return self.step(name, [sys.executable, ".xtemplates/scripts/xt.py", *args])

    def note(self, **fields: Any) -> None:
        """Gắn task/scope/verdict vào bước vừa chạy."""
        self.trace[-1].update(fields)

    # ------------------------------------------------------------------ đọc trạng thái

    def path(self, rel: str) -> Path:
        return self.repo / rel

    def evidence_path(self, task: str) -> Path:
        return self.path(f".autopilot/evidence/{task}.json")

    def evidence(self, task: str) -> dict[str, Any]:
        return json.loads(self.evidence_path(task).read_text(encoding="utf-8"))

    def plan_states(self) -> dict[str, str]:
        text = self.path("docs/autopilot/PLAN.md").read_text(encoding="utf-8")
        return {m[2]: m[1] for m in TASK_LINE_RE.finditer(text)}

    def final_state(self) -> dict[str, Any]:
        plan = self.plan_states()
        evidence = {
            task: {k: self.evidence(task)[k] for k in ("task", "schema", "exit_code", "scope", "cmd")}
            for task in sorted(plan)
            if self.evidence_path(task).is_file()
        }
        return {"plan": plan, "evidence": evidence, "verified": self.path(".autopilot/verified.json").is_file()}

    def external_calls(self) -> list[str]:
        """Lời gọi dịch vụ ngoài đã lọt tới adapter giả (shim `gh`/`curl` lỗi, ghi một dòng mỗi lời gọi)."""
        return nonet.calls(self.net_log)

    def offline(self) -> bool:
        return self.external_calls() == []

    # ------------------------------------------------------------------ các bước của luồng

    def init_git(self) -> None:
        self.git("init", "-q", "-b", "main")

    def install(self) -> None:
        self.init_git()
        argv = [sys.executable, str(ROOT / "scripts" / "install.py"), str(self.repo), "--label", "1.0.0"]
        ensure(self.step("install", [*argv, "--no-git-hooks"]))
        for rel in ("xt.yaml", "AGENTS.md", ".claude/hooks/guard.py", ".xtemplates/scripts/xt.py", ".gitignore"):
            if not self.path(rel).is_file():
                raise AssertionError(f"install không tạo {rel}")
        if self.path(".xtemplates/VERSION").read_text(encoding="utf-8").strip() != "1.0.0":
            raise AssertionError("VERSION không theo nhãn")

    def set_key(self, key: str, value: str) -> None:
        """Đặt khoá phẳng của xt.yaml (đúng một dòng `key: …`); `value` rỗng = `""` (để trống)."""
        text = self.path("xt.yaml").read_text(encoding="utf-8")
        line = f"{key}: {value}" if value else f'{key}: ""'
        text, hits = re.subn(rf"^{key}:.*$", lambda _: line, text, flags=re.M)
        if hits != 1:
            raise AssertionError(f"xt.yaml không có đúng một dòng `{key}:` ({hits})")
        self.path("xt.yaml").write_text(text, encoding="utf-8")

    def configure(self, doctor: bool = False) -> None:
        """Điền `lint`/`test` của xt.yaml (mẫu cài để trống) bằng lệnh thật của sản phẩm mẫu."""
        self.set_key("lint", LINT)
        self.set_key("test", TEST)
        if doctor:
            run = ensure(self.xt("configure-check", "doctor"))
            if "0 lỗi" not in run.out:
                raise AssertionError(run.dump())

    def compose(self) -> None:
        ensure(self.xt("compose", "compose", "--profile", "library-sdk", "--scale", "S", "--out", "BLUEPRINT.md"))
        head = self.path("BLUEPRINT.md").read_text(encoding="utf-8").split("---\n")[1]
        if (
            "profile: library-sdk" not in head
            or "scale: S" not in head
            or not self.path("BLUEPRINT-BACKLOG.md").is_file()
        ):
            raise AssertionError("compose không ghi blueprint theo hồ sơ/quy mô đã chọn")

    def plan(self, plan_text: str | None = None) -> None:
        """Đặt mã sản phẩm + PLAN, commit, xếp đợt (`plan waves`), bật vòng (`loop init`)."""
        shutil.copytree(FIXTURE / "product", self.path("product"))
        plan_file = self.path("docs/autopilot/PLAN.md")
        plan_file.parent.mkdir(parents=True, exist_ok=True)
        plan_file.write_text(plan_text or (FIXTURE / "plan.md").read_text(encoding="utf-8"), encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "chore: khởi tạo dự án mẫu")
        waves = ensure(self.xt("plan-waves", "plan", "waves", "--json"))
        tasks = [t for wave in json.loads(waves.out)["waves"] for t in wave["tasks"]]
        self.note(task=tasks[0]["id"] if tasks else None, scope=tasks[0]["files"] if tasks else None)
        ensure(self.xt("loop-init", "loop", "init"))

    def check(self) -> Run:
        """Cổng cục bộ như CI mẫu: `dev-task.sh gate` (lint → test) của dự án; exit do người gọi xét."""
        return self.step("gate-check", ["bash", ".xtemplates/scripts/dev-task.sh", "gate"])

    def ready(self, name: str) -> Run:
        """`loop next --json`: task sẵn sàng đầu tiên và `scope` của nó."""
        run = ensure(self.xt(name, "loop", "next", "--json"))
        ready = json.loads(run.out)["ready"]
        self.note(task=ready[0]["id"] if ready else None, scope=ready[0]["files"] if ready else None)
        return run

    def record(self, task: str, *cmd: str) -> Run:
        """`loop record`, rồi ghi task/scope mà bằng chứng khai (không phải tham số lúc gọi)."""
        run = self.xt(f"record-{task}", "loop", "record", "--task", task, "--", *cmd)
        if self.evidence_path(task).is_file():
            ev = self.evidence(task)
            self.note(task=ev["task"], scope=ev["scope"])
        return run

    def read(self) -> None:
        """Đọc evidence: `loop next` (sẵn sàng), `loop status` (verdict), `loop verify` (giữ hoặc chạy lại Gate)."""
        ensure(self.xt("read-next", "loop", "next"))
        self.note(task=None)
        status = ensure(self.xt("read-status", "loop", "status"))
        self.note(verdict=status.verdict)
        ensure(self.xt("read-verify", "loop", "verify"))

    def status(self) -> Run:
        """`loop status` ngoài `trace` (ca chỉ xét verdict của một lần đọc)."""
        return ensure(self.exec([sys.executable, ".xtemplates/scripts/xt.py", "loop", "status"]))

    def verify(self) -> Run:
        return self.exec([sys.executable, ".xtemplates/scripts/xt.py", "loop", "verify"])

    def build_ready(self, doctor: bool = False) -> None:
        """Cài → cấu hình → compose → plan → kiểm (xanh) → task sẵn sàng."""
        self.install()
        self.configure(doctor=doctor)
        self.compose()
        self.plan()
        ensure(self.check())
        self.ready("ready-before")

    def finish(self) -> None:
        """Hai task xanh theo thứ tự `sau:`."""
        ensure(self.record("T-001", GATE_T1))
        ensure(self.record("T-002", GATE_T2))


class WorkspaceCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-delivery-"))).resolve()
        self.ws = Workspace(self.tmp)

    def assert_offline(self, probes: int = 0) -> None:
        """Không lời gọi ngoài nào, trừ `probes` lần dò bản khung mới nhất của `doctor` (chỉ đọc `gh api …/tags`, adapter
        giả trả lỗi và `doctor` vẫn exit 0 — fail-open)."""
        calls = self.ws.external_calls()
        self.assertEqual(len(calls), probes, calls)
        for call in calls:
            self.assertRegex(call, r"^gh api --hostname \S+ repos/[^/\s]+/[^/\s]+/tags\?per_page=\d+&page=\d+$")


def staged_base() -> Workspace:
    """Repo nền đã đi tới bước 'kiểm' xanh, dựng một lần cho cả module (lần đầu cần tới) và dọn ở cuối module."""
    global _BASE
    if _BASE is None:
        root = Path(tempfile.mkdtemp(prefix="xt-delivery-base-")).resolve()
        unittest.addModuleCleanup(shutil.rmtree, root, ignore_errors=True)
        base = Workspace(root)
        base.build_ready()
        _BASE = base
    return _BASE


_BASE: Workspace | None = None


class GreenFlowTest(WorkspaceCase):
    def test_full_flow_matches_recorded_steps_and_final_state(self) -> None:
        ws = self.ws
        ws.build_ready(doctor=True)
        ws.finish()
        ws.read()
        expected = json.loads((FIXTURE / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(ws.trace, expected["steps"])
        self.assertEqual(ws.final_state(), expected["final"])
        self.assert_offline(probes=1)


class StopsAtTheRightStepTest(WorkspaceCase):
    """Repo nền xanh ở bước 'kiểm'; mỗi ca phá một thứ rồi khẳng định luồng dừng đúng bước, không tick, không xanh giả."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-delivery-"))).resolve()
        self.ws = Workspace.clone(staged_base(), self.tmp)

    def break_calc(self) -> None:
        calc = self.ws.path("product/calc.py")
        source = calc.read_text(encoding="utf-8")
        self.assertIn("a + b", source)
        calc.write_text(source.replace("a + b", "a - b"), encoding="utf-8")

    def test_task_order_follows_after_links(self) -> None:
        ws = self.ws
        run = ws.record("T-002", GATE_T2)  # T-001 chưa xong: phụ thuộc `sau:` chặn, không để lại bằng chứng
        self.assertEqual(run.exit, 2, run.dump())
        self.assertFalse(ws.evidence_path("T-002").exists())
        self.assertEqual(ws.plan_states(), {"T-001": " ", "T-002": " "})
        self.assertIsNone(ws.trace[-1]["task"])
        ensure(ws.record("T-001", GATE_T1))
        self.assertEqual(ws.plan_states(), {"T-001": "x", "T-002": " "})
        ws.ready("ready-after")
        self.assertEqual((ws.trace[-1]["task"], ws.trace[-1]["scope"]), ("T-002", ["product/fmt.py"]))
        self.assertTrue(ws.offline())

    def test_baseline_ran_offline_and_green(self) -> None:
        self.assertTrue(staged_base().offline(), nonet.calls(staged_base().net_log))
        self.assertEqual([s["exit"] for s in self.ws.trace], [0] * len(self.ws.trace))

    # ------------------------------------------------------------------ Gate đỏ

    def test_red_gate_stops_at_record_without_tick_or_green_evidence(self) -> None:
        ws = self.ws
        self.break_calc()
        red = ws.record("T-001", GATE_T1)
        self.assertEqual(red.exit, 1, red.dump())
        self.assertEqual(
            ws.trace[-1], {"step": "record-T-001", "exit": 1, "task": "T-001", "scope": ["product/calc.py"]}
        )
        self.assertEqual(ws.evidence("T-001")["exit_code"], 1)
        self.assertEqual(ws.plan_states(), {"T-001": " ", "T-002": " "})  # không tick
        ws.ready("ready-after-red")  # vẫn là T-001
        self.assertEqual(ws.trace[-1]["task"], "T-001")
        self.assertEqual(ws.status().verdict, "continue")
        blocked = ws.record("T-002", GATE_T2)  # bước kế bị chặn bởi `sau:`, không có bằng chứng cho T-002
        self.assertEqual(blocked.exit, 2, blocked.dump())
        self.assertFalse(ws.evidence_path("T-002").exists())
        self.assertFalse(ws.path(".autopilot/verified.json").exists())
        self.assertTrue(ws.offline())

    def test_red_gate_stops_at_check_before_any_record(self) -> None:
        ws = self.ws
        self.break_calc()
        red = ws.check()
        self.assertEqual(red.exit, 1, red.dump())
        self.assertIn("GATE ĐỎ ở 'test'", red.text)
        self.assertEqual(ws.trace[-1]["step"], "gate-check")
        self.assertEqual(ws.plan_states(), {"T-001": " ", "T-002": " "})
        self.assertFalse(ws.evidence_path("T-001").exists())  # luồng dừng ở 'kiểm': chưa có record nào

    # ------------------------------------------------------------------ bằng chứng không khớp

    def tamper(self, **fields: object) -> None:
        ev = json.loads(self.original)
        ev.update(fields)
        self.ws.evidence_path("T-001").write_text(json.dumps(ev), encoding="utf-8")

    def restore(self) -> None:
        path = self.ws.evidence_path("T-001")
        evidence_dir = path.parent
        if evidence_dir.is_symlink():
            evidence_dir.unlink()
            (evidence_dir.parent / "evidence-real").rename(evidence_dir)
        if path.is_symlink() or path.exists():
            path.unlink()
        path.write_bytes(self.original)

    def link_file(self) -> None:
        path = self.ws.evidence_path("T-001")
        real = self.ws.root / "evidence-outside.json"
        real.write_bytes(self.original)
        path.unlink()
        path.symlink_to(real)

    def link_dir(self) -> None:
        evidence_dir = self.ws.path(".autopilot/evidence")
        real = evidence_dir.parent / "evidence-real"
        evidence_dir.rename(real)
        evidence_dir.symlink_to(real, target_is_directory=True)

    def test_mismatched_evidence_is_refused_when_read(self) -> None:
        ws = self.ws
        ensure(ws.record("T-001", GATE_T1))
        self.original = ws.evidence_path("T-001").read_bytes()
        self.assertEqual(ws.status().verdict, "continue")  # đối chứng: bản gốc không bị từ chối
        cases = {
            "task lạ": (lambda: self.tamper(task="T-009"), "ghi cho task khác (T-009)", "ghi cho task khác (T-009)"),
            "req_rev lệch": (
                lambda: self.tamper(req_rev="0" * 16),
                "ghi cho đoạn spec cũ (req_rev)",
                None,
            ),
            "schema lạ": (lambda: self.tamper(schema=3), "có schema lạ (3, đọc được 2)", "có schema lạ (3"),
            "schema sai kiểu": (lambda: self.tamper(schema="2"), "có schema lạ ('2', đọc được 2)", None),
            "exit_code là bool": (
                lambda: self.tamper(exit_code=True),
                "trường sai dạng exit_code",
                None,
            ),
            "exit_code đỏ": (lambda: self.tamper(exit_code=1), "chưa có bằng chứng xanh", None),
            "tệp là symlink": (self.link_file, "đọc qua liên kết T-001.json", "đọc qua liên kết T-001.json"),
            "thư mục là symlink": (self.link_dir, "đọc qua liên kết evidence", "đọc qua liên kết evidence"),
            "thiếu tệp": (ws.evidence_path("T-001").unlink, "chưa có bằng chứng xanh", None),
        }
        for name, (apply, why_status, why_verify) in cases.items():
            with self.subTest(name):
                apply()
                status = ws.status()
                self.assertEqual(status.verdict, "verify", status.dump())  # bước đọc từ chối, không coi là xong
                self.assertIn(why_status, status.out)
                if why_verify:  # `loop verify` không giữ kết quả cũ: chạy lại Gate, nêu lý do
                    again = ws.verify()
                    self.assertIn(f"[xt] verify T-001: exit 0 ({why_verify}", again.out, again.dump())
                    self.assertNotIn("giữ —", again.out)
                self.restore()
        self.assertEqual(ws.status().verdict, "continue")
        self.assertTrue(ws.offline())

    # ------------------------------------------------------------------ Gate rỗng

    def test_record_with_empty_or_noop_command_never_stands_for_the_gate(self) -> None:
        ws = self.ws
        for command in ("", ":", "true"):
            with self.subTest(command=command):
                ws.record("T-001", command)
                self.assertEqual(ws.plan_states()["T-001"], " ")  # lệnh khác Gate: không tick
                self.assertEqual(ws.status().verdict, "continue")
                self.assertNotEqual(ws.evidence("T-001")["cmd"], GATE_T1)
        plan = ws.path("docs/autopilot/PLAN.md")
        plan.write_text(plan.read_text(encoding="utf-8").replace("- [ ] `T-001`", "- [x] `T-001`"), encoding="utf-8")
        status = ws.status()  # tick tay dựa trên bằng chứng của lệnh rỗng bị từ chối ở bước đọc
        self.assertEqual(status.verdict, "verify", status.dump())
        self.assertIn("bằng chứng chạy lệnh khác", status.out)

    def test_missing_command_after_separator_is_refused(self) -> None:
        run = self.ws.xt("record-no-command", "loop", "record", "--task", "T-001", "--")
        self.assertEqual(run.exit, 2, run.dump())
        self.assertIn("Thiếu lệnh kiểm", run.err)
        self.assertFalse(self.ws.evidence_path("T-001").exists())
        self.assertEqual(self.ws.plan_states()["T-001"], " ")

    def test_plan_task_without_gate_cannot_be_recorded(self) -> None:
        ws = self.ws
        plan = ws.path("docs/autopilot/PLAN.md")
        plan.write_text("# PLAN\n\n- [ ] `T-001` cộng hai số (files: product/calc.py)\n", encoding="utf-8")
        ensure(ws.xt("loop-init-again", "loop", "init", "--force"))
        self.assertEqual(ws.status().verdict, "continue")
        run = ws.xt("record-no-command", "loop", "record", "--task", "T-001", "--")
        self.assertEqual(run.exit, 2, run.dump())
        self.assertFalse(ws.evidence_path("T-001").exists())
        ws.record("T-001", "python3 -c pass")  # lệnh bất kỳ không thay được Gate vắng: không tick
        self.assertEqual(ws.plan_states(), {"T-001": " "})
        plan.write_text(plan.read_text(encoding="utf-8").replace("- [ ] `T-001`", "- [x] `T-001`"), encoding="utf-8")
        status = ws.status()  # tick tay không cứu được task không có Gate máy kiểm
        self.assertEqual(status.verdict, "verify", status.dump())
        self.assertIn("không có Gate máy kiểm", status.out)

    def test_empty_config_gate_is_red_at_check_until_configured(self) -> None:
        ws = self.ws
        ws.set_key("lint", "")
        ws.set_key("test", "")
        warned = ensure(ws.xt("loop-init-again", "loop", "init", "--force"))
        self.assertIn("lint, test rỗng/no-op", warned.err)  # cảnh báo ngay lúc bật vòng, chưa chặn
        steps = (
            ("lint rỗng", ("", ""), "'lint'"),
            ("test rỗng", (LINT, ""), "'test'"),
            ("test no-op", (LINT, "true"), "'test'"),
            ("lint no-op", ("echo ok", TEST), "'lint'"),
        )
        for name, (lint, test), stopped_at in steps:
            with self.subTest(name):
                ws.set_key("lint", lint)
                ws.set_key("test", test)
                run = ws.check()
                self.assertEqual(run.exit, 1, run.dump())
                self.assertIn(f"GATE ĐỎ ở {stopped_at}", run.text)
                self.assertEqual(ws.plan_states(), {"T-001": " ", "T-002": " "})
                self.assertFalse(ws.evidence_path("T-001").exists())
        ws.set_key("lint", LINT)
        ws.set_key("test", TEST)
        self.assertEqual(ws.check().exit, 0)  # đối chứng: điền lệnh thật thì cổng xanh
        self.assertTrue(ws.offline())
