"""Test cho scripts/xt_app/api_compose.py (SPEC-app §3, T-1931) và `xt.compose_write`."""

from __future__ import annotations

import http.client
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import unittest.mock as mock
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
from xt_app import api_compose, server

FW = ROOT / "framework"
TOKEN = "t0k3n-for-tests_ABCDEFGHIJKLMNOPQRSTUVWXYZ012"
ITEM_LINE = re.compile(r"^- \[ \] `([A-Z0-9-]+)` \*\*MUST\*\*", re.M)


def cli(*args: str, cwd: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "xt.py"), "--framework", str(FW), *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )


def ctx(base: Path, query: Optional[Dict[str, List[str]]] = None, body: Optional[Dict[str, Any]] = None) -> server.Ctx:
    return server.Ctx(xt, base=base, framework=FW, query=query or {}, body=body)


def table(markdown: str, level: str) -> int:
    m = re.search(rf"^\| {level} \| (\d+) \|$", markdown, re.M)
    assert m is not None
    return int(m.group(1))


class OptionsTest(unittest.TestCase):
    def _cli_list(self, what: str) -> List[Tuple[str, str]]:
        out = cli("list", what).stdout
        rows = []
        for line in out.splitlines():
            head, _, _rest = line.rpartition("  (")
            key, _, title = head.partition(" ")
            rows.append((key, title.strip()))
        return rows

    def test_options_match_cli_list(self) -> None:
        status, body = api_compose._options(ctx(ROOT))
        self.assertEqual(status, 200)
        self.assertEqual([(p["slug"], p["title"]) for p in body["profiles"]], self._cli_list("profiles"))
        self.assertEqual([(p["slug"], p["title"]) for p in body["industries"]], self._cli_list("industries"))
        self.assertEqual(body["modules"], [k for k, _ in self._cli_list("modules")])
        self.assertEqual(body["features"], list(xt.FEATURE_FACTS))
        self.assertEqual(body["scales"], ["S", "M", "L"])
        self.assertIn("cli-tool", [p["slug"] for p in body["profiles"]])


class ComposeTest(unittest.TestCase):
    def test_counts_match_cli(self) -> None:
        args = ["--profile", "web-app", "--scale", "M", "--industry", "fintech", "--feature", "oauth"]
        args += ["--feature", "pii", "--add", "13-ai-engineering/*"]
        res = cli("compose", *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        q = {"profile": ["web-app"], "scale": ["M"], "industry": ["fintech"], "feature": ["oauth", "pii"]}
        q["add"] = ["13-ai-engineering/*"]
        status, body = api_compose._compose(ctx(ROOT, q))
        self.assertEqual(status, 200, body)
        self.assertEqual(body["markdown"], res.stdout)
        self.assertFalse(body["truncated"])
        self.assertEqual(body["counts"]["MUST"], table(res.stdout, "MUST"))
        self.assertEqual(body["counts"]["SHOULD"], table(res.stdout, "SHOULD"))
        self.assertEqual(body["counts"]["MAY"], 0)  # như CLI mặc định: không --include-may
        self.assertEqual(body["counts"]["MUST"], len(ITEM_LINE.findall(res.stdout)))
        promoted = re.search(r"lên MUST ở quy mô M \(.*?\): (.*)$", res.stderr, re.M)
        self.assertIsNotNone(promoted)
        assert promoted is not None
        self.assertEqual(body["promoted"], promoted.group(1).split(", "))

    def test_smoke_query(self) -> None:
        status, body = api_compose._compose(ctx(ROOT, parse_qs(api_compose.SMOKE["/api/compose"])))
        self.assertEqual(status, 200)
        self.assertGreater(body["counts"]["MUST"], 0)
        self.assertEqual(body["promoted"], [])

    def test_truncate_on_char_boundary(self) -> None:
        with mock.patch.object(api_compose, "MAX_MARKDOWN", 5):
            self.assertEqual(api_compose._truncate("ăăă"), ("ăă", True))  # 6 byte, cắt giữa ký tự thứ 3
            self.assertEqual(api_compose._truncate("ăă"), ("ăă", False))
            self.assertEqual(api_compose._truncate(""), ("", False))

    def test_truncated_preview(self) -> None:
        with mock.patch.object(api_compose, "MAX_MARKDOWN", 1001):
            status, body = api_compose._compose(ctx(ROOT, {"profile": ["cli-tool"], "scale": ["S"]}))
        self.assertEqual(status, 200)
        self.assertTrue(body["truncated"])
        self.assertLessEqual(len(body["markdown"].encode("utf-8")), 1001)
        self.assertGreater(body["counts"]["MUST"], 0)  # đếm trên bản đủ

    def test_bad_params(self) -> None:
        cases: List[Dict[str, List[str]]] = [
            {"scale": ["S"]},
            {"profile": ["cli-tool"]},
            {"profile": ["cli-tool", "web-app"], "scale": ["S"]},
            {"profile": [""], "scale": ["S"]},
            {"profile": ["cli-tool"], "scale": ["X"]},
            {"profile": ["khong-co"], "scale": ["S"]},
            {"profile": ["cli-tool"], "scale": ["S"], "industry": ["khong-co"]},
            {"profile": ["cli-tool"], "scale": ["S"], "add": ["99-khong/co"]},
            {"profile": ["cli-tool"], "scale": ["S"], "add": [""]},
            {"profile": ["cli-tool"], "scale": ["S"], "feature": ["bay"]},
        ]
        for q in cases:
            with self.subTest(q=q):
                status, body = api_compose._compose(ctx(ROOT, q))
                self.assertEqual(status, 400)
                self.assertTrue(body["error"])

    def test_value_error_is_400(self) -> None:
        fake = mock.Mock()
        fake.SCALES = xt.SCALES
        fake.compose_split.side_effect = ValueError("hỏng")
        c = server.Ctx(fake, base=ROOT, framework=FW, query={"profile": ["x"], "scale": ["S"]}, body=None)
        self.assertEqual(api_compose._compose(c), (400, {"error": "hỏng"}))


class BlueprintPostTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.base = self.root / "proj"
        self.base.mkdir()

    def post(self, **body: Any) -> Tuple[int, Dict[str, Any]]:
        return api_compose._blueprint(ctx(self.base, body=body))

    def test_write_matches_cli_and_keeps_ticks(self) -> None:
        status, res = self.post(profile="cli-tool", scale="S", industry=[], add=[], feature=[], out="BLUEPRINT.md")
        self.assertEqual(status, 200, res)
        self.assertEqual(
            res,
            {"written": ["BLUEPRINT.md", "BLUEPRINT-BACKLOG.md"], "kept": 0, "dropped": 0, "stale": 0, "removed": []},
        )
        cli_dir = self.root / "cli"
        cli_dir.mkdir()
        self.assertEqual(
            cli("compose", "--profile", "cli-tool", "--scale", "S", "--out", "BLUEPRINT.md", cwd=cli_dir).returncode, 0
        )
        for name in ("BLUEPRINT.md", "BLUEPRINT-BACKLOG.md"):
            self.assertEqual((self.base / name).read_bytes(), (cli_dir / name).read_bytes())
        # Tick một mục, đổi chữ một mục đã tick (→ stale), rồi ghép lại.
        bp = self.base / "BLUEPRINT.md"
        text = bp.read_text(encoding="utf-8")
        ids = ITEM_LINE.findall(text)
        first, second = ids[0], ids[1]
        text = text.replace(f"- [ ] `{first}`", f"- [x] `{first}`", 1)
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if line.startswith(f"- [ ] `{second}`"):
                lines[i] = f"- [x] `{second}` **MUST** Yêu cầu cũ đã khác. — Bằng chứng: a.txt"
            elif line.startswith(f"- [x] `{first}`"):
                lines[i] = line + " — Kiểm: `true`"
        bp.write_text("\n".join(lines), encoding="utf-8")
        status, res = self.post(profile="cli-tool", scale="S")
        self.assertEqual(status, 200, res)
        self.assertEqual((res["kept"], res["stale"], res["dropped"]), (1, 1, 0))
        after = bp.read_text(encoding="utf-8")
        self.assertRegex(after, rf"- \[x\] `{first}` .*— Kiểm: `true`")
        self.assertRegex(after, rf"- \[ \] `{second}` .*— Cũ \(rev [0-9a-f]{{8}}, trước đó \[x\]\)")
        # Lần ba cùng tham số: cùng nội dung (idempotent, S-006).
        self.assertEqual(self.post(profile="cli-tool", scale="S")[0], 200)
        self.assertEqual(bp.read_text(encoding="utf-8"), after)

    def test_subdir_out(self) -> None:
        (self.base / "real").mkdir()
        (self.base / "inside").symlink_to(self.base / "real")
        status, res = self.post(profile="cli-tool", scale="S", out="docs/BP.md")
        self.assertEqual((status, res["written"]), (200, ["docs/BP.md", "docs/BP-BACKLOG.md"]))
        status, res = self.post(profile="cli-tool", scale="S", out="inside/./BP.md")
        self.assertEqual((status, res["written"]), (200, ["real/BP.md", "real/BP-BACKLOG.md"]))

    def test_bad_requests_write_nothing(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "t.md").write_text("ngoài\n", encoding="utf-8")
        (self.base / "lnk.md").symlink_to(outside / "t.md")
        (self.base / "B.md").write_text("", encoding="utf-8")
        (self.base / "B-BACKLOG.md").symlink_to(outside / "t.md")
        (self.base / "dir.md").mkdir()
        (self.base / "out").symlink_to(outside)
        before = sorted(p.name for p in self.base.iterdir())
        ok = {"profile": "cli-tool", "scale": "S"}
        cases: List[Dict[str, Any]] = [
            {**ok, "out": "../x.md"},
            {**ok, "out": "a/../../x.md"},
            {**ok, "out": "/tmp/x.md"},
            {**ok, "out": "x.txt"},
            {**ok, "out": ".hidden.md"},
            {**ok, "out": ".autopilot/x.md"},
            {**ok, "out": "a\\b.md"},
            {**ok, "out": "a\x00.md"},
            {**ok, "out": 5},
            {**ok, "out": "lnk.md"},
            {**ok, "out": "B.md"},
            {**ok, "out": "dir.md"},
            {**ok, "out": "out/x.md"},
            {**ok, "extra": True},
            {**ok, "industry": "fintech"},
            {**ok, "add": [1]},
            {**ok, "feature": [None]},
            {"scale": "S"},
            {"profile": 3, "scale": "S"},
            {"profile": "cli-tool", "scale": "XL"},
            {"profile": "cli-tool"},
            {**ok, "profile": "khong-co"},
            {**ok, "industry": ["khong-co"]},
            {**ok, "add": ["99-x/y"]},
            {**ok, "feature": ["bay"]},
        ]
        for body in cases:
            with self.subTest(body=body):
                status, res = self.post(**body)
                self.assertEqual(status, 400)
                self.assertTrue(res["error"])
        self.assertEqual(sorted(p.name for p in self.base.iterdir()), before)
        self.assertEqual((outside / "t.md").read_text(encoding="utf-8"), "ngoài\n")
        self.assertEqual(sorted(p.name for p in outside.iterdir()), ["t.md"])
        self.assertEqual(api_compose._blueprint(ctx(self.base, body=None))[0], 400)

    def test_overwrite_only_blueprint_files(self) -> None:
        """AUD-SEC-103 (ADR-0038 §2): app chỉ ghi blueprint — `.md` có sẵn mà không phải blueprint (README, AGENTS, ADR…)
        hay backlog đích không phải backlog blueprint → 400, không file nào đổi."""
        (self.base / "README.md").write_text("# Tài liệu người dùng\n", encoding="utf-8")
        (self.base / "docs").mkdir()
        (self.base / "docs" / "notes.md").write_text("---\nkind: note\n---\nghi chú\n", encoding="utf-8")
        (self.base / "BP.md").write_text("", encoding="utf-8")
        (self.base / "X-BACKLOG.md").write_text("việc riêng\n", encoding="utf-8")
        (self.base / "bin.md").write_bytes(b"\xff\xfe")
        before = {p: p.read_bytes() for p in self.base.rglob("*.md")}
        for out in ("README.md", "docs/notes.md", "BP.md", "X.md", "bin.md"):
            with self.subTest(out=out):
                status, res = self.post(profile="cli-tool", scale="S", out=out)
                self.assertEqual(status, 400, res)
                self.assertIn("blueprint", res["error"])
        self.assertEqual({p: p.read_bytes() for p in self.base.rglob("*.md")}, before)
        # Blueprint đã có (và backlog của nó) ghi lại được như cũ.
        self.assertEqual(self.post(profile="cli-tool", scale="S", out="BLUEPRINT.md")[0], 200)
        self.assertEqual(self.post(profile="cli-tool", scale="S", out="BLUEPRINT.md")[0], 200)

    def test_concurrent_posts_keep_tick(self) -> None:
        self.assertEqual(self.post(profile="cli-tool", scale="S")[0], 200)
        bp = self.base / "BLUEPRINT.md"
        text = bp.read_text(encoding="utf-8")
        first = ITEM_LINE.findall(text)[0]
        bp.write_text(text.replace(f"- [ ] `{first}`", f"- [x] `{first}`", 1), encoding="utf-8")
        results: List[Tuple[int, Dict[str, Any]]] = []

        def worker() -> None:
            results.append(self.post(profile="cli-tool", scale="S"))

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(60)
        self.assertEqual([s for s, _ in results], [200] * 4)
        self.assertEqual({r["kept"] for _, r in results}, {1})
        self.assertIn(f"- [x] `{first}`", bp.read_text(encoding="utf-8"))
        self.assertEqual([p.name for p in self.base.iterdir() if p.name.endswith(".tmp")], [])


class ProjectCase(unittest.TestCase):
    """Một thư mục dự án tạm; `post`/`options` gọi thẳng handler."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.base = self.root / "proj"
        self.base.mkdir()
        self.bp = self.base / "BLUEPRINT.md"
        self.backlog = self.base / "BLUEPRINT-BACKLOG.md"

    def compose_cli(self, *args: str) -> None:
        res = cli("compose", *args, "--out", "BLUEPRINT.md", cwd=self.base)
        self.assertEqual(res.returncode, 0, res.stderr)

    def post(self, **body: Any) -> Tuple[int, Dict[str, Any]]:
        return api_compose._blueprint(ctx(self.base, body=body))

    def options(self) -> Dict[str, Any]:
        status, body = api_compose._options(ctx(self.base))
        self.assertEqual(status, 200)
        return body

    def files(self) -> Dict[str, bytes]:
        return {p.name: p.read_bytes() for p in self.base.iterdir() if p.is_file()}

    def tick(self, item: str) -> None:
        text = self.bp.read_text(encoding="utf-8")
        self.assertIn(f"- [ ] `{item}`", text)
        self.bp.write_text(text.replace(f"- [ ] `{item}`", f"- [x] `{item}`", 1), encoding="utf-8")


class CurrentConfigTest(ProjectCase):
    """R-10: form mở bằng cấu hình của blueprint đang có, không âm thầm dùng mặc định."""

    def test_no_blueprint_no_error(self) -> None:
        for content in (None, "", " \n"):
            with self.subTest(content=content):
                if content is not None:
                    self.bp.write_text(content, encoding="utf-8")
                got = self.options()
                self.assertEqual((got["current"], got["current_error"]), (None, None))

    def test_reads_every_input_of_compose(self) -> None:
        self.compose_cli(
            *["--profile", "web-app", "--scale", "M", "--industry", "fintech", "--add", "13-ai-engineering/*"],
            *["--feature", "pii", "--feature", "oauth", "--include-may", "--full"],
        )
        got = self.options()
        self.assertIsNone(got["current_error"])
        self.assertEqual(
            got["current"],
            {
                "profile": "web-app",
                "scale": "M",
                "industry": ["fintech"],
                "add": ["13-ai-engineering/*"],
                "feature": [f for f in xt.FEATURE_FACTS if f in ("pii", "oauth")],
                "include_may": True,
                "layout": "single",
            },
        )

    def test_reads_default_split(self) -> None:
        self.compose_cli("--profile", "cli-tool", "--scale", "S")
        current = self.options()["current"]
        self.assertEqual((current["layout"], current["include_may"], current["industry"]), ("split", False, []))

    def assert_unreadable(self, fragment: str) -> None:
        got = self.options()
        self.assertIsNone(got["current"])
        self.assertIn(fragment, got["current_error"])

    def test_foreign_file(self) -> None:
        self.bp.write_text("# Ghi chú của tôi — tiếng Việt\n", encoding="utf-8")
        self.assert_unreadable("blueprint")

    def test_binary_file(self) -> None:
        self.bp.write_bytes(b"\xff\xfe\x00")
        self.assert_unreadable("blueprint")

    def test_missing_scale(self) -> None:
        self.bp.write_text("---\nkind: blueprint\nprofile: cli-tool\n---\n", encoding="utf-8")
        self.assert_unreadable("quy mô")

    def test_backlog_without_main(self) -> None:
        self.compose_cli("--profile", "cli-tool", "--scale", "S")
        self.bp.unlink()
        self.assert_unreadable("BLUEPRINT-BACKLOG.md")

    def test_symlink(self) -> None:
        (self.root / "t.md").write_text("x", encoding="utf-8")
        self.bp.symlink_to(self.root / "t.md")
        self.assert_unreadable("symlink")

    def test_io_error(self) -> None:
        self.bp.write_text("x", encoding="utf-8")
        with mock.patch.object(Path, "read_bytes", side_effect=PermissionError("cấm đọc")):
            self.assert_unreadable("cấm đọc")


class PreviewConfigTest(unittest.TestCase):
    def preview(self, **extra: List[str]) -> Tuple[int, Dict[str, Any]]:
        return api_compose._compose(ctx(ROOT, {"profile": ["cli-tool"], "scale": ["S"], **extra}))

    def test_include_may_and_single_match_cli(self) -> None:
        res = cli("compose", "--profile", "cli-tool", "--scale", "S", "--include-may", "--full")
        with mock.patch.object(api_compose, "MAX_MARKDOWN", 8 * 1024 * 1024):  # bản đủ mọi mức vượt trần xem trước
            status, body = self.preview(include_may=["true"], layout=["single"])
        self.assertEqual(status, 200, body)
        self.assertEqual(body["markdown"], res.stdout)
        self.assertGreater(body["counts"]["MAY"], 0)

    def test_bad_values(self) -> None:
        cases: List[Dict[str, List[str]]] = [
            {"include_may": ["1"]},
            {"include_may": ["true", "false"]},
            {"layout": ["both"]},
            {"layout": [""]},
        ]
        for q in cases:
            with self.subTest(q=q):
                self.assertEqual(self.preview(**q)[0], 400)


class DropConfirmTest(ProjectCase):
    """409 kèm danh sách ID; chỉ xác nhận đúng danh sách đó mới ghi."""

    base_body = {"profile": "web-app", "scale": "S"}

    def setUp(self) -> None:
        super().setUp()
        self.compose_cli("--profile", "web-app", "--scale", "S")
        plain = set(ITEM_LINE.findall(self.bp.read_text(encoding="utf-8")))
        self.compose_cli("--profile", "web-app", "--scale", "S", "--industry", "fintech")
        only = [i for i in ITEM_LINE.findall(self.bp.read_text(encoding="utf-8")) if i not in plain]
        self.first, self.second = only[0], only[1]
        self.tick(self.first)

    def test_conflict_writes_nothing(self) -> None:
        before = self.files()
        status, res = self.post(**self.base_body)
        self.assertEqual(status, 409, res)
        self.assertEqual(res["removed"], [self.first])
        self.assertEqual([i for loss in res["losses"] for i in loss["ids"]], [self.first])
        self.assertIn("--industry fintech", res["losses"][0]["why"])
        self.assertRegex(res["confirm"], r"^[0-9a-f]{64}$")
        self.assertEqual(self.files(), before)

    def test_confirm_writes_and_reports_removed(self) -> None:
        token = self.post(**self.base_body)[1]["confirm"]
        status, res = self.post(**self.base_body, confirm=token)
        self.assertEqual(status, 200, res)
        self.assertEqual(res["removed"], [self.first])
        self.assertNotIn(self.first, self.bp.read_text(encoding="utf-8"))

    def test_wrong_or_boolean_confirm(self) -> None:
        before = self.files()
        for confirm, expected in (
            ("0" * 64, 409),
            ("", 409),
            ("ă", 409),
            (True, 400),
            (None, 400),
            ([self.first], 400),
        ):
            with self.subTest(confirm=confirm):
                self.assertEqual(self.post(**self.base_body, confirm=confirm)[0], expected)
        for flag in ("accept_drop", "force"):
            self.assertEqual(self.post(**self.base_body, **{flag: True})[0], 400)
        self.assertEqual(self.files(), before)

    def test_list_changed_after_confirm(self) -> None:
        token = self.post(**self.base_body)[1]["confirm"]
        self.tick(self.second)
        before = self.files()
        status, res = self.post(**self.base_body, confirm=token)
        self.assertEqual(status, 409, res)
        self.assertEqual(sorted(res["removed"]), sorted([self.first, self.second]))
        self.assertNotEqual(res["confirm"], token)
        self.assertEqual(self.files(), before)

    def test_missing_backlog_cannot_be_confirmed(self) -> None:
        self.backlog.unlink()
        before = self.files()
        status, res = self.post(**self.base_body)
        self.assertEqual((status, res["confirm"]), (409, None))
        self.assertEqual(self.post(**self.base_body, confirm="None")[0], 409)
        self.assertEqual(self.files(), before)

    def test_foreign_target_has_no_confirm(self) -> None:
        token = self.post(**self.base_body)[1]["confirm"]
        self.backlog.write_text("việc riêng\n", encoding="utf-8")
        before = self.files()
        status, res = self.post(**self.base_body, confirm=token)
        self.assertEqual(status, 400, res)
        self.assertNotIn("confirm", res)
        self.assertEqual(self.files(), before)

    def test_body_include_may_and_layout(self) -> None:
        for body in ({"include_may": "true"}, {"include_may": 1}, {"layout": "both"}, {"layout": None}):
            with self.subTest(body=body):
                self.assertEqual(self.post(**self.base_body, **body)[0], 400)
        status, res = self.post(**self.base_body, industry=["fintech"], include_may=True, layout="single")
        self.assertEqual(status, 200, res)
        self.assertEqual(res["written"], ["BLUEPRINT.md"])
        current = self.options()["current"]
        self.assertEqual((current["include_may"], current["layout"]), (True, "single"))


class CommandTest(unittest.TestCase):
    """Lệnh tương đương chạy thật bằng shell ở dự án đích và repo khung, ra cùng byte với đường API."""

    CONFIG: Dict[str, Any] = {
        "profile": "web-app",
        "scale": "M",
        "industry": ["fintech"],
        "add": ["13-ai-engineering/*"],
        "feature": ["oauth", "pii"],
    }

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def install(self, name: str, sub: str) -> Path:
        """Dự án tạm có `scripts/` + `framework/` dưới `sub` (`.xtemplates`: dự án đích; "": repo khung)."""
        base = self.root / name
        skip = shutil.ignore_patterns("__pycache__")
        for part in ("scripts", "framework"):
            shutil.copytree(ROOT / part, base / sub / part, ignore=skip)
        shutil.copy(ROOT / "VERSION", base / sub / "VERSION")
        # Cờ để glob trong `--add` nở ra nếu lệnh không trích dẫn.
        (base / "13-ai-engineering").mkdir()
        (base / "13-ai-engineering" / "x.md").write_text("", encoding="utf-8")
        return base

    def check(self, sub: str, script: str, framework: Optional[str] = None, **extra: Any) -> str:
        bases = [self.install(n, sub) for n in ("api", "cmd")]
        config = {**self.CONFIG, **extra}
        fws = [b / sub / "framework" for b in bases]
        if framework:
            fws = [Path(shutil.copytree(f, b / framework)) for f, b in zip(fws, bases)]
        q = {k: v if isinstance(v, list) else [str(v).lower() if isinstance(v, bool) else v] for k, v in config.items()}
        status, prev = api_compose._compose(server.Ctx(xt, base=bases[0], framework=fws[0], query=q, body=None))
        self.assertEqual(status, 200, prev)
        command = prev["command"]
        self.assertTrue(command.startswith(f"python3 {script} "), command)
        status, res = api_compose._blueprint(server.Ctx(xt, base=bases[0], framework=fws[0], query={}, body=config))
        self.assertEqual(status, 200, res)
        # `--framework` tuyệt đối trỏ vào dự án "api": đổi sang bản sao của dự án "cmd".
        run = subprocess.run(
            ["bash", "-c", command.replace(str(bases[0]), str(bases[1]))],
            capture_output=True,
            text=True,
            cwd=bases[1],
            check=False,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        for name in res["written"]:
            self.assertEqual((bases[1] / name).read_bytes(), (bases[0] / name).read_bytes())
        return command

    def test_target_project(self) -> None:
        command = self.check(".xtemplates", ".xtemplates/scripts/xt.py")
        self.assertNotIn("--framework", command)
        self.assertIn("'13-ai-engineering/*'", command)

    def test_framework_repo_single_include_may(self) -> None:
        command = self.check("", "scripts/xt.py", include_may=True, layout="single")
        self.assertNotIn("--framework", command)
        self.assertIn("--include-may --full", command)

    def test_custom_framework_path_is_quoted(self) -> None:
        command = self.check(".xtemplates", ".xtemplates/scripts/xt.py", framework="khung có 'nháy' $HOME")
        self.assertIn("--framework", command)


class ComposeWriteTest(unittest.TestCase):
    def test_full_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "BP.md"
            res = xt.compose_write(FW, "cli-tool", [], "S", False, out, full=True, quiet=True)
            self.assertEqual(res["written"], [out])
            self.assertFalse((Path(tmp) / "BP-BACKLOG.md").exists())
            self.assertEqual((res["kept"], res["dropped"], res["stale"], res["promoted"]), (0, 0, 0, []))


class HttpTest(unittest.TestCase):
    def test_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            routes = {**server.ROUTES, **api_compose.ROUTES}
            srv, token = server.make_server(xt, base, FW, static_root=base, token=TOKEN, routes=routes)
            srv.quiet = True
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                host = f"127.0.0.1:{srv.server_address[1]}"

                def call(method: str, target: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
                    conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=30)
                    data = json.dumps(payload).encode("utf-8") if payload is not None else None
                    conn.putrequest(method, target, skip_host=True)
                    conn.putheader("Host", host)
                    conn.putheader("X-XT-Token", token)
                    if data is not None:
                        conn.putheader("Content-Type", "application/json")
                        conn.putheader("Content-Length", str(len(data)))
                    conn.endheaders(data)
                    resp = conn.getresponse()
                    out = (resp.status, json.loads(resp.read().decode("utf-8")))
                    conn.close()
                    return out

                status, opts = call("GET", "/api/compose/options")
                self.assertEqual(status, 200)
                self.assertIn("cli-tool", [p["slug"] for p in opts["profiles"]])
                status, prev = call("GET", "/api/compose?" + api_compose.SMOKE["/api/compose"])
                self.assertEqual(status, 200)
                self.assertIn("# Blueprint dự án", prev["markdown"])
                status, res = call(
                    "POST", "/api/blueprint", {"profile": "cli-tool", "scale": "S", "out": "BLUEPRINT.md"}
                )
                self.assertEqual((status, res["written"]), (200, ["BLUEPRINT.md", "BLUEPRINT-BACKLOG.md"]))
                self.assertTrue((base / "BLUEPRINT.md").is_file())
                status, res = call("POST", "/api/blueprint", {"profile": "cli-tool", "scale": "S", "out": "../x.md"})
                self.assertEqual(status, 400)
                self.assertFalse((base.parent / "x.md").exists())
            finally:
                srv.shutdown()
                srv.server_close()
                thread.join(5)


if __name__ == "__main__":
    unittest.main()
