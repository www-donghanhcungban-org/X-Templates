"""Bài e2e của khung vá starter `web-api-ts` bằng chuỗi neo. Starter đổi mà neo lệch thì chỉ job nặng của CI mới đỏ
(PR #1292: `0006_note_requests` trùng số migration của bài sửa chữa, danh sách bảng RLS và import `sql` đổi). Test này
áp cả ba vòng của `factory_lifecycle.py` lên bản chép starter, không cần pnpm, PostgreSQL hay Chromium."""

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests_e2e import factory_lifecycle

STARTER = ROOT / "framework/templates/packs/web-api-ts/starter"
IMPORT_RE = re.compile(r'^import \* as (m\d{4}) from "\./migrations/(\w+)\.ts";$', re.M)


class FactoryLifecycleAnchorsTest(unittest.TestCase):
    def scaffold(self):
        app = Path(self.enterContext(tempfile.TemporaryDirectory())) / "app"
        for part in ("src", "test", "scripts"):
            shutil.copytree(STARTER / part, app / part)
        return app

    def test_three_iterations_apply_to_the_current_starter(self):
        """Neo ở server.ts, migrate.ts, notes-ui.ts và slice.test.ts khớp đúng một chỗ; số migration nối sau starter."""
        app = self.scaffold()
        own = sorted(path.name for path in (app / "src/migrations").iterdir())
        for stage in (1, 2, 3):
            factory_lifecycle.add_iteration(app, stage)
        names = sorted(path.name for path in (app / "src/migrations").iterdir())
        last = int(own[-1][:4])
        self.assertEqual(
            [name for name in names if name not in own],
            [f"{last + 1:04d}_repairs.ts", f"{last + 2:04d}_repair_history.ts", f"{last + 3:04d}_repair_queue.ts"],
        )
        self.assertEqual(len({name[:4] for name in names}), len(names), "hai migration trùng số")
        migrate = (app / "src/migrate.ts").read_text(encoding="utf-8")
        imports = IMPORT_RE.findall(migrate)
        self.assertEqual(len({alias for alias, _ in imports}), len(imports), "trùng tên import trong migrate.ts")
        self.assertEqual(sorted(module + ".ts" for _, module in imports), names)
        for alias, module in imports:
            self.assertEqual(migrate.count(f'"{module}": {alias},'), 1)
        server = (app / "src/server.ts").read_text(encoding="utf-8")
        self.assertEqual(server.count(factory_lifecycle.SQL_IMPORT), 1)
        self.assertEqual(server.count("const repairRoute: Handler"), 1)
        self.assertIn("resolved_at=now() WHERE status='open' AND id=", server)
        self.assertIn('new HttpError(409, "already_resolved")', server)
        self.assertIn('"notes", "repair_members", "repairs"]', (app / "test/slice.test.ts").read_text(encoding="utf-8"))
        self.assertIn('["/repairs.js", "repairs.js", "text/javascript"]', (app / "src/notes-ui.ts").read_text())
        self.assertTrue((app / "scripts/seed-repairs.mjs").is_file())

    def test_handlers_only_use_names_the_starter_server_defines(self):
        """handlers.ts chèn vào server.ts của app: tên nó mượn phải còn trong starter."""
        server = (STARTER / "src/server.ts").read_text(encoding="utf-8")
        handlers = (ROOT / "tests_e2e/repairs/handlers.ts").read_text(encoding="utf-8")
        for name in ("Handler", "principal", "readJson", "text", "withTenant", "HttpError", "UUID_RE", "sql"):
            self.assertRegex(handlers, rf"\b{name}\b")
            self.assertRegex(
                server,
                rf"(?m)^(import .*\b{name}\b|(async )?function {name}\b|const {name}\b|class {name}\b|type {name}\b)",
            )

    def test_server_runs_with_the_application_account(self):
        """T-5815: starter từ chối phục vụ /v1 bằng tài khoản quản trị. Migration và dữ liệu mẫu dùng tài khoản quản trị,
        server dùng tài khoản riêng của từng database."""
        admin = "postgres://postgres:qu%40n@127.0.0.1:5432/postgres"
        urls = [factory_lifecycle.database_urls(admin, name) for name in ("xt_repair_ab", "xt_repair_ab_sim")]
        for name, env in zip(("xt_repair_ab", "xt_repair_ab_sim"), urls, strict=True):
            owner, app = urlsplit(env["MIGRATION_DATABASE_URL"]), urlsplit(env["DATABASE_URL"])
            self.assertEqual((owner.username, owner.password), ("postgres", "qu%40n"))
            self.assertEqual((owner.path, app.path, app.hostname, app.port), (f"/{name}",) * 2 + ("127.0.0.1", 5432))
            self.assertEqual(app.username, name + "_app")
            self.assertRegex(app.password or "", r"^[0-9a-f]{32,}$")
        with mock.patch.object(factory_lifecycle, "run") as run:
            factory_lifecycle.migrate(Path("/app"), urls[0])
        self.assertEqual(
            [call.args[1:] for call in run.call_args_list],
            [(["node", "src/migrate.ts", "up"], urls[0]), (["node", "src/roles.ts"], urls[0])],
        )
        seed = (ROOT / "tests_e2e/repairs/seed.mjs").read_text(encoding="utf-8")
        self.assertIn("createDb(process.env.MIGRATION_DATABASE_URL)", seed)

    def test_product_commits_run_the_commit_gate_inside_an_agent_session(self):
        """Hook pre-commit của khung bỏ qua cổng khi có CLAUDECODE, nên bài chạy trong phiên agent từng xanh còn CI đỏ."""
        hook = (ROOT / "framework/templates/git-hooks/pre-commit").read_text(encoding="utf-8")
        self.assertIn("${CLAUDECODE:-}", hook)
        output = Path(self.enterContext(tempfile.TemporaryDirectory())) / "report.json"
        ambient = {
            "PATH": "/bin",
            "CLAUDECODE": "1",
            "GIT_DIR": "/x",
            "PGDATABASE": "x",
            "PG_TOOLS_CONTAINER": "id",
            "MIGRATION_DATABASE_URL": "postgres://other@db.example/x",
            "DATABASE_URL": "postgres://postgres@127.0.0.1:5432/postgres",
        }
        with (
            mock.patch.dict(factory_lifecycle.os.environ, ambient, clear=True),
            mock.patch.object(sys, "argv", ["factory_lifecycle.py", "--output", str(output)]),
            mock.patch.object(factory_lifecycle, "run"),
            mock.patch.object(factory_lifecycle, "drop_database"),
            mock.patch.object(factory_lifecycle, "pilot", return_value={}) as pilot,
            mock.patch("builtins.print"),
        ):
            factory_lifecycle.main()
        env = pilot.call_args.args[1]
        self.assertNotIn("CLAUDECODE", env)
        self.assertNotIn("GIT_DIR", env)
        self.assertEqual((env["PATH"], env["PG_TOOLS_CONTAINER"]), ("/bin", "id"))
        self.assertRegex(env["PGDATABASE"], "^xt_repair_")
        self.assertEqual(urlsplit(env["MIGRATION_DATABASE_URL"]).hostname, "127.0.0.1")

    def test_sql_import_is_added_once_when_the_starter_lacks_it(self):
        app = self.scaffold()
        server = app / "src/server.ts"
        text = server.read_text(encoding="utf-8")
        self.assertEqual(text.count(factory_lifecycle.SQL_IMPORT + "\n"), 1)
        server.write_text(text.replace(factory_lifecycle.SQL_IMPORT + "\n", ""), encoding="utf-8")
        factory_lifecycle.add_iteration(app, 1)
        self.assertEqual(server.read_text(encoding="utf-8").count(factory_lifecycle.SQL_IMPORT), 1)

    def test_rollback_fixture_still_finds_exactly_one_create_handler(self):
        """pack_rollback.py đổi mã trả về của đúng một handler tạo ghi chú để dựng bản B hỏng."""
        good = "return [201, note];"
        self.assertIn(f'b"{good}"', (ROOT / "tests_e2e/pack_rollback.py").read_text(encoding="utf-8"))
        self.assertEqual((STARTER / "src/server.ts").read_text(encoding="utf-8").count(good), 1)
