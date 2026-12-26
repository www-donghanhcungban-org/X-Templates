"""Gói `web-app-ts` (ADR-0192): khai báo tài nguyên một lần, mỗi lớp bảo vệ có ca bỏ lớp đó, CI chạy đủ các ca."""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import ssl
import contextlib
import smtplib
import socketserver
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from email.message import EmailMessage
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests"), str(ROOT / "tests_e2e")]
import pack_mutants
import pack_proxy
import smtp_sink
import xt_contrast
import xt_reuse

PACK = ROOT / "framework/templates/packs/web-app-ts"
STARTER = PACK / "starter"
WORKFLOW = ROOT / ".github/workflows/pack-web-app.yml"
LOOKS = ("am", "thoang", "van-hanh")
DEFAULT_LOOK = "van-hanh"
# Bo góc, cỡ chữ, bóng theo thang có sẵn của Tailwind; component phải gọi theo vai trò (`rounded-control`, `text-title`).
LITERAL = re.compile(
    r"\b(?:rounded(?:-[tblrse]{1,2})?-(?:xs|sm|md|lg|[2-4]?xl|full)|rounded(?:-\w+)?-\[|"
    r"text-(?:xs|sm|base|lg|[2-9]?xl)\b|text-\[|shadow-(?:2xs|xs|sm|md|lg|2?xl)\b|"
    r"rounded(?![\w-])|min-h-\d|size-(?:[89]|\d\d)\b)"
)
# Chỗ bắt buộc gọi theo vai trò: đổi về số viết thẳng (`py-3`, `p-6`) thì bộ diện mạo hết tác dụng ở đó.
ROLE_USES = {
    "components/ui/badge.tsx": ("rounded-badge", "text-small"),
    "components/ui/button.tsx": ("min-h-control", "rounded-control"),
    "components/ui/dialog.tsx": ("p-panel", "rounded-panel", "shadow-overlay", "size-control", "text-heading"),
    "components/ui/field.tsx": ("min-h-control", "rounded-control"),
    "components/ui/table.tsx": ("py-row",),
    "app/(auth)/layout.tsx": ("p-panel", "rounded-panel"),
    "app/(app)/[resource]/page.tsx": ("gap-section", "rounded-panel", "shadow-panel", "text-title"),
}
ROLES = (
    "radius-control radius-panel radius-badge spacing-control spacing-row spacing-section spacing-panel "
    "shadow-panel shadow-overlay text-title text-heading text-lead text-small text-body font-title font-sans"
).split()

# Vitest giả: ghi báo cáo có một test đỏ khi tệp `guard.txt` mất chữ `giữ`, mọi test xanh khi còn.
STUB = """
import pathlib, sys
report = pathlib.Path(sys.argv[-1].split("=", 1)[1])
text = pathlib.Path("guard.txt").read_text(encoding="utf-8")
if "treo" in text:
    raise SystemExit(1)
failure = "" if "giữ" in text else "<failure/>"
report.write_text(f'<testsuite><testcase name="lớp được giữ">{failure}</testcase></testsuite>', encoding="utf-8")
"""


class StarterTest(unittest.TestCase):
    def test_session_rotation_is_not_advertised(self):
        self.assertNotIn("BE-AUTH-004", json.loads((PACK / "pack.json").read_text())["controls"])

    def test_one_resource_is_one_short_file(self) -> None:
        """Mốc của T-5849: thêm một tài nguyên dưới 60 dòng, và không tệp nào khác nhắc tên trường của nó."""
        customers = (STARTER / "src/resources/customers.ts").read_text(encoding="utf-8")
        self.assertLess(len(customers.splitlines()), 60)
        fields = re.findall(r"(?m)^    (\w+): ", customers)
        self.assertGreaterEqual(len(fields), 5)
        code = [p for p in (STARTER / "src").rglob("*.ts*") if p.name != "customers.ts"]
        for path in code:
            text = path.read_text(encoding="utf-8")
            for field in ("full_name", "debt", "remark"):
                self.assertIn(field, fields)
                self.assertNotIn(field, text, path.name)

    def test_starter_has_no_reuse_debt(self) -> None:
        parser = argparse.ArgumentParser()
        xt_reuse.register(parser.add_subparsers())
        args = parser.parse_args(["reuse-check", "--root", str(STARTER), "--strict"])
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(args.fn(args), 0, out.getvalue())

    def test_tailwind_scans_source_only(self) -> None:
        """Để mặc định thì Tailwind đọc cả `.data/` đang được ghi và bản dev treo ở bước biên dịch."""
        css = (STARTER / "src/app/globals.css").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'(?m)^@import "tailwindcss".*$', css), ['@import "tailwindcss" source("..");'])

    def test_every_resource_has_a_migration(self) -> None:
        index = (STARTER / "src/resources/index.ts").read_text(encoding="utf-8")
        names = re.findall(r'from "\./(\w+)\.ts"', index)
        migrations = {p.stem[5:] for p in (STARTER / "migrations").glob("*.sql")}
        self.assertLessEqual({name for name in names if name != "define"}, migrations)


class LookTest(unittest.TestCase):
    """Ba bộ diện mạo (T-5862): component đọc token theo vai trò, các bộ chỉ khác giá trị, đổi bộ sửa một dòng."""

    def look(self, name: str) -> str:
        return (STARTER / f"src/app/looks/{name}.css").read_text(encoding="utf-8")

    def css(self, path: str) -> str:
        return re.sub(r"/\*.*?\*/", "", (STARTER / "src/app" / path).read_text(encoding="utf-8"), flags=re.S)

    def declared(self, name: str) -> tuple[list[str], list[str]]:
        """Tên token khai ở khối sáng và khối tối của một bộ."""
        light, dark = self.css(f"looks/{name}.css").split("@media", 1)
        found = [sorted(re.findall(r"(?m)^\s*(--[\w-]+)\s*:", part)) for part in (light, dark)]
        return found[0], found[1]

    def test_globals_wires_every_token_to_a_role(self) -> None:
        css = self.css("globals.css")
        tokens = set(self.declared(DEFAULT_LOOK)[0])
        looks = "".join(self.css(f"looks/{name}.css") for name in LOOKS)
        self.assertEqual(set(re.findall(r"var\((--[\w-]+)\)", css)) - tokens, set(), "tên không bộ nào khai")
        self.assertEqual(tokens - set(re.findall(r"var\((--[\w-]+)", css + looks)), set(), "token không ai đọc")
        theme = re.search(r"@theme inline \{(.*?)\n\}", css, flags=re.S)
        assert theme
        self.assertEqual(set(ROLES) - set(re.findall(r"(?m)^\s*--([\w-]+?)\s*:", theme[1])), set())
        coarse = re.search(r"@media \(pointer: coarse\) \{\s*:root \{([^}]*)\}", css)
        assert coarse
        for floor, value in (("--control-floor", "2.75rem"), ("--body-floor", "1rem")):
            self.assertIn(f"{floor}: {value};", coarse[1])
            self.assertIn(f"var({floor}, ", theme[1])

    def test_brand_font_is_a_look_token(self) -> None:
        self.assertIn("--font-sans: var(--body-font);", self.css("globals.css"))
        for name in ("am", DEFAULT_LOOK):
            self.assertIn("--title-font: var(--body-font);", self.css(f"looks/{name}.css"), name)

    def test_empty_lift_keeps_composed_box_shadow(self) -> None:
        """Tailwind ghép bóng và viền `ring-*` vào một `box-shadow`; `none` làm hỏng cả khai báo."""
        for name in LOOKS:
            self.assertNotRegex(self.css(f"looks/{name}.css"), r"--lift-[\w-]+:\s*none", name)

    def test_components_name_roles_not_sizes(self) -> None:
        for name, classes in ROLE_USES.items():
            text = (STARTER / "src" / name).read_text(encoding="utf-8")
            for cls in classes:
                with self.subTest(f"{name} {cls}"):
                    self.assertRegex(text, rf"(?<![\w-]){cls}(?![\w-])")
        for path in (STARTER / "src").rglob("*.tsx"):
            with self.subTest(path.name):
                self.assertEqual(LITERAL.findall(path.read_text(encoding="utf-8")), [])

    def test_one_import_line_picks_one_of_three_looks(self) -> None:
        self.assertEqual(sorted(p.stem for p in (STARTER / "src/app/looks").glob("*")), sorted(LOOKS))
        css = (STARTER / "src/app/globals.css").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'(?m)^@import "\./looks/([\w-]+)\.css";', css), [DEFAULT_LOOK])

    def test_looks_differ_only_in_token_values(self) -> None:
        shapes = {}
        for name in LOOKS:
            css = re.sub(r"/\*.*?\*/", "", self.look(name), flags=re.S)
            selectors = {found.strip() for found in re.findall(r"([^{};]+)\{", css)}
            self.assertEqual(selectors, {":root", "@media (prefers-color-scheme: dark)"}, name)
            declared = re.findall(r"(?m)^\s*([\w-]+)\s*:", css)
            self.assertEqual({item for item in declared if not item.startswith("--")}, {"color-scheme"}, name)
            shapes[name] = self.declared(name)
        self.assertEqual(shapes["am"], shapes[DEFAULT_LOOK])
        self.assertEqual(shapes["thoang"], shapes[DEFAULT_LOOK])

    def test_every_look_passes_contrast_in_both_themes(self) -> None:
        pairs = (STARTER / "src/app/contrast-pairs.txt").read_text(encoding="utf-8")
        for name in LOOKS:
            with self.subTest(name):
                rows, missing = xt_contrast.contrast_check(self.look(name), pairs)
                self.assertEqual([row for row in rows if row["status"] != "ok"], [])
                self.assertEqual(missing, [])
                self.assertEqual({row["theme"] for row in rows}, {"light", "dark"})
                self.assertGreaterEqual(len(rows), 2 * len(xt_contrast.read_contrast_pairs(pairs)))

    def test_ci_checks_contrast_of_every_look_and_renders_the_other_two(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("for look in src/app/looks/*.css; do", text)
        self.assertIn('contrast "$look" --pairs src/app/contrast-pairs.txt', text)
        others = " ".join(name for name in LOOKS if name != DEFAULT_LOOK)
        self.assertIn(f"for look in {others}; do", text)
        self.assertIn("verify-render.mjs", text)
        self.assertIn("--themes light,dark --strict", text)
        # `export` không sang bước khác, mà bản production thiếu một biến này là không khởi động.
        for step in text.split("- name: "):
            if "node .next/standalone/server.js &" in step:
                self.assertIn("SMTP_URL=", step)
                self.assertIn("MAIL_FROM=", step)


class MutantTest(unittest.TestCase):
    def test_every_case_removes_one_layer_and_names_a_real_test(self) -> None:
        tests = "\n".join(p.read_text(encoding="utf-8") for p in (STARTER / "test").glob("*.ts"))
        names = set(re.findall(r'\bit\("([^"]+)"', tests))
        cases = pack_mutants.load(PACK)
        listed = json.loads((PACK / "mutants.json").read_text(encoding="utf-8"))["mutants"]
        self.assertEqual(len(cases), len(listed), "id trùng")
        self.assertGreaterEqual(len(cases), 15)
        for mid, case in cases.items():
            with self.subTest(mid):
                source = (STARTER / case["file"]).read_text(encoding="utf-8")
                self.assertEqual(source.count(case["find"]), 1)
                self.assertNotEqual(case["find"], case["replace"])
                self.assertIn(case["expect_fail"], names)

    def sweep(self, *cases: tuple[str, str]) -> tuple[list[str], str]:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / "stub.py").write_text(STUB, encoding="utf-8")
        (base / "guard.txt").write_text("giữ một\n", encoding="utf-8")
        mutants = [
            {"id": f"ca-{n}", "file": "guard.txt", "find": find, "replace": new, "expect_fail": "lớp được giữ"}
            for n, (find, new) in enumerate(cases)
        ]
        (base / "mutants.json").write_text(json.dumps({"mutants": mutants}), encoding="utf-8")
        with (
            mock.patch.object(pack_mutants, "VITEST", (sys.executable, str(base / "stub.py"))),
            redirect_stdout(io.StringIO()) as out,
        ):
            code = pack_mutants.main(["sweep", str(base), str(base)])
            problems = pack_mutants.sweep(base, base)
        self.assertEqual(code, 1 if problems else 0)
        self.assertEqual((base / "guard.txt").read_text(encoding="utf-8"), "giữ một\n", "tệp phải về nguyên bản")
        self.assertFalse((base / "junit.xml").exists())
        return problems, out.getvalue()

    def test_sweep_runs_only_the_named_test(self) -> None:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / "guard.txt").write_text("giữ", encoding="utf-8")
        case = {"id": "a", "file": "guard.txt", "find": "giữ", "replace": "bỏ", "expect_fail": "đủ (cả hai) a.b"}
        (base / "mutants.json").write_text(json.dumps({"mutants": [case]}), encoding="utf-8")
        with mock.patch.object(pack_mutants.subprocess, "run") as run, redirect_stdout(io.StringIO()):
            pack_mutants.sweep(base, base)
        self.assertEqual(run.call_args.args[0][-3:-1], ["-t", r"đủ \(cả hai\) a\.b"])

    def test_sweep_accepts_only_caught_cases(self) -> None:
        self.assertEqual(self.sweep(("giữ", "bỏ"))[0], [])
        problems, out = self.sweep(("giữ", "bỏ"), ("một", "hai"), ("giữ", "treo"), ("không có", "x"))
        self.assertEqual(len(problems), 3)
        self.assertIn("ca-1 SỐNG SÓT", problems[0])
        self.assertIn("ca-2: vitest không ghi báo cáo", problems[1])
        self.assertIn("xuất hiện 0 lần", problems[2])
        self.assertIn("✓ ca-0", out)

    def test_ci_runs_both_databases_every_case_and_the_production_flow(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("\npermissions:\n  contents: read\n", text)
        self.assertNotIn("secrets.", text)
        for command in (
            "--new --pack web-app-ts",
            "reuse-check --strict",
            "dev-task.sh gate-par",
            'TEST_DATABASE_URL="$ADMIN_URL" pnpm test\n',
            'pack_mutants.py sweep framework/templates/packs/web-app-ts "$APP"',
            "grep -F startup_refused",
            'grep -F "Thiếu SMTP_URL"',
            'smtp_sink.py" 2525 "$RUNNER_TEMP/mail"',
            'tests_e2e/app_flow.py --url http://127.0.0.1:3000 --mail "$RUNNER_TEMP/mail"',
            'pnpm db:backup "$RUNNER_TEMP/app.dump"',
            'pnpm db:restore "$RUNNER_TEMP/app.dump"',
            'diff "$RUNNER_TEMP/old.txt" "$RUNNER_TEMP/new.txt"',
        ):
            with self.subTest(command):
                self.assertIn(command, text)
        image = re.compile(r"image: (postgres:\S+)")
        other = (ROOT / ".github/workflows/pack-web-api.yml").read_text(encoding="utf-8")
        self.assertEqual(image.findall(text), image.findall(other))

    def test_mail_sink_writes_the_same_form_as_the_dev_mailbox(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        body = "Mở liên kết này.\n.dòng có dấu chấm đầu\nhttp://localhost/x?token=abc\n"
        mail = EmailMessage()
        mail["From"], mail["To"], mail["Subject"] = "gui@example.com", "an@example.com", "Đặt mật khẩu"
        mail.set_content(body)
        session = type("Session", (smtp_sink.Session,), {"folder": folder})
        with socketserver.ThreadingTCPServer(("127.0.0.1", 0), session) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            with smtplib.SMTP("127.0.0.1", server.server_address[1], timeout=30) as client:
                client.send_message(mail)
            server.shutdown()
        (written,) = folder.iterdir()
        self.assertEqual(written.read_text(encoding="utf-8"), f"Tới: an@example.com\nTiêu đề: Đặt mật khẩu\n\n{body}")


class ProxyTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "đối chiếu socket bằng procfs")
    def test_listener_racing_startup_must_belong_to_child(self):
        with socketserver.TCPServer(("127.0.0.1", 0), socketserver.BaseRequestHandler, False) as server:
            server.allow_reuse_address = True
            server.server_bind()
            port = server.server_address[1]
            ready = pack_proxy.listening(port)
            server.server_activate()
            ready(os.getpid())
            with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(RuntimeError, str(port)):
                with pack_proxy.running([sys.executable, "-c", "import time; time.sleep(2)"], Path(tmp) / "log", ready):
                    self.fail("tiến trình con không hề mở cổng")

    def test_busy_port_is_not_ready(self):
        with socketserver.TCPServer(("127.0.0.1", 0), socketserver.BaseRequestHandler) as server:
            port = server.server_address[1]
            with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(RuntimeError, str(port)):
                with pack_proxy.running(
                    [sys.executable, "-c", "import time; time.sleep(1)"],
                    Path(tmp) / "app.log",
                    pack_proxy.listening(port),
                ):
                    self.fail("nhận nhầm cổng của tiến trình khác")

    """T-5868: Caddyfile dùng được ngay; bài kiểm sau proxy đỏ khi cấu hình sai, đỏ đúng lý do."""

    CADDYFILE = PACK / "managed/ops/prod/Caddyfile"
    WORKFLOW = ROOT / ".github/workflows/pack-proxy.yml"

    def test_every_wrong_setup_changes_one_place_and_names_a_real_check(self) -> None:
        cases = pack_proxy.load_cases(PACK)
        config = self.CADDYFILE.read_text(encoding="utf-8")
        for case in cases:
            with self.subTest(case["id"]):
                if "find" in case:
                    self.assertEqual(config.count(case["find"]), 1)
                    self.assertNotEqual(case["find"], case["replace"])
                else:
                    self.assertTrue(case.get("env") or case.get("servers"))
                self.assertIn(case["expect_fail"], pack_proxy.CHECKS)
                self.assertTrue(case["evidence"])
        self.assertEqual({case["expect_fail"] for case in cases}, set(pack_proxy.CHECKS), "lớp nào cũng có ca sai")
        required = {"proxy-tin-moi-nguon", "proxy-bo-host", "proxy-cdn-chung-bo-dem", "proxy-cdn-khong-strict"}
        self.assertLessEqual(required, {case["id"] for case in cases})

    def test_the_shipped_config_keeps_public_certificates_and_tells_how_to_run_it(self) -> None:
        lines = self.CADDYFILE.read_text(encoding="utf-8").splitlines()
        note = "\n".join(line for line in lines if line.startswith("#"))
        directives = "\n".join(line for line in lines if not line.startswith("#"))
        # Bài kiểm chạy với `local_certs` nên che mất phần chứng chỉ: tệp phát hành không được tự chọn nơi cấp.
        self.assertNotRegex(directives, r"(?m)^\s*(tls|local_certs|auto_https|acme_ca|cert_issuer|import)\b")
        for line in pack_proxy.CDN_SERVERS.splitlines():
            self.assertIn(line.split()[0], note)
        readme = (PACK / "README.md").read_text(encoding="utf-8")
        for text in (note, readme):
            self.assertIn("cap_net_bind_service", text)

    def fake_run(self, caught: set[str]) -> tuple[int, list[str], list[tuple[str, str]]]:
        """`main()` thật với máy chủ, bài kiểm và danh sách ca giả; `caught` là các ca làm bài kiểm đỏ."""
        project = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (project / "ops/prod").mkdir(parents=True)
        (project / "ops/prod/Caddyfile").write_text("gốc", encoding="utf-8")
        current, ran, sites = [""], [], []

        @contextlib.contextmanager
        def site(stack, config, app_env, servers=""):
            (stack.work / "app.log").touch()
            current[0] = config
            sites.append((config, servers))
            yield

        def check(stack) -> None:
            ran.append(current[0])
            if current[0] in caught:
                raise AssertionError("dấu hiệu")

        cases = [{"id": n, "find": "gốc", "replace": n, "expect_fail": "bài", "evidence": "dấu"} for n in ("a", "b")]
        refuse = mock.Mock(**{"return_value.wrap_socket.side_effect": ssl.SSLCertVerificationError})
        argv = ["pack_proxy.py", "--project", str(project), "--caddy", "caddy", "--database-url", "x"]
        with (
            mock.patch.object(pack_proxy, "site", site),
            mock.patch.object(pack_proxy, "CHECKS", {"bài": check}),
            mock.patch.object(pack_proxy, "load_cases", lambda pack: cases),
            mock.patch.object(pack_proxy, "running", lambda *a, **k: contextlib.nullcontext()),
            mock.patch.object(pack_proxy.ssl, "create_default_context", refuse),
            mock.patch.object(pack_proxy.socket, "create_connection"),
            mock.patch.object(sys, "argv", argv),
            redirect_stdout(io.StringIO()),
        ):
            return pack_proxy.main(), ran, sites

    def test_a_surviving_wrong_setup_fails_the_job(self) -> None:
        code, ran, sites = self.fake_run({"a", "b"})
        self.assertEqual((code, ran), (0, ["gốc", "a", "b"]))
        self.assertEqual(sites, [("gốc", ""), ("gốc", pack_proxy.CDN_SERVERS), ("a", ""), ("b", "")])
        for caught in (set(), {"a"}, {"b"}):
            with self.subTest(caught=caught):
                self.assertEqual(self.fake_run(caught)[0], 1)
        with self.assertRaises(AssertionError):
            self.fake_run({"gốc", "a", "b"})

    def test_the_proxy_check_never_skips_verification_or_swallows_failure(self) -> None:
        script = (ROOT / "tests_e2e/pack_proxy.py").read_text(encoding="utf-8")
        for bypass in (
            "ignore_https_errors",
            "ignore-certificate",
            "_create_unverified",
            "CERT_NONE",
            "check_hostname",
        ):
            self.assertNotIn(bypass, script)
        workflow = self.WORKFLOW.read_text(encoding="utf-8")
        for bypass in ("continue-on-error", "|| true", "set +e"):
            self.assertNotIn(bypass, workflow)

    def test_a_wrong_setup_counts_only_when_red_for_its_own_reason(self) -> None:
        def red() -> None:
            raise AssertionError("không bị giới hạn")

        def broken() -> None:
            raise OSError("Caddy chết")

        judge = pack_proxy.judge
        self.assertEqual(judge(red, "không bị giới hạn", lambda: ""), "")
        self.assertIn("SỐNG SÓT", judge(lambda: None, "x", lambda: ""))
        self.assertIn("vì lý do khác", judge(red, "does not match", lambda: ""))
        self.assertEqual(judge(red, "does not match", lambda: "origin does not match"), "", "lý do nằm ở log ứng dụng")
        with self.assertRaises(OSError):
            judge(broken, "x", lambda: "")

    def test_ci_runs_the_shipped_config_with_the_pinned_image(self) -> None:
        text = self.WORKFLOW.read_text(encoding="utf-8")
        image = re.findall(r"CADDY_IMAGE: (caddy:[\d.]+@sha256:[0-9a-f]{64})\n", text)
        self.assertEqual(len(image), 1)
        self.assertIn(image[0], self.CADDYFILE.read_text(encoding="utf-8"))
        self.assertIn("\npermissions:\n  contents: read\n", text)
        self.assertNotIn("secrets.", text)
        for used in re.findall(r"uses: (\S+)", text):
            self.assertRegex(used, r"@[0-9a-f]{40}\Z")
        self.assertIn('tests_e2e/pack_proxy.py --project "$APP" --caddy "$RUNNER_TEMP/caddy"', text)
        for watched in ("framework/templates/packs/web-app-ts/**", "tests_e2e/pack_proxy.py"):
            self.assertEqual(text.count(f"      - {watched}\n"), 2, "cả pull_request và push")
        postgres = re.compile(r"image: (postgres:\S+)")
        self.assertEqual(postgres.findall(text), postgres.findall(WORKFLOW.read_text(encoding="utf-8")))
        steward = (ROOT / ".github/workflows/pr-steward.yml").read_text(encoding="utf-8")
        self.assertIn("\n      - pack-proxy\n", steward)


if __name__ == "__main__":
    unittest.main()
