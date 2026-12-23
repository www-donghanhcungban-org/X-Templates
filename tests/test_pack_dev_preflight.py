"""R-20: `pnpm dev` của gói `web-api-ts` kiểm DB, migration và cổng trước khi mở `node --watch`; `pnpm db:dev` dựng DB dev.

Script TypeScript của starter chạy bằng Node thật (bỏ kiểu sẵn có). Các mô-đun `src/` chạm DB được thay bằng bản giả và
`docker` bằng tệp giả trên PATH, nên không cần cài phụ thuộc, PostgreSQL hay Docker. Thiếu `node` thì đỏ, không bỏ qua.
"""

from __future__ import annotations

import json
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from urllib.parse import urlsplit

PACK = Path(__file__).resolve().parent.parent / "framework/templates/packs/web-api-ts"
STARTER = PACK / "starter"

FAKE_DB = """
export function createDb(url: string) {
  return { url, destroy: async () => {} };
}
"""

FAKE_ROLES = """
import { appendFileSync } from "node:fs";
export async function overPrivileged(db: { url: string }) {
  if (db.url.includes("down")) throw Object.assign(new Error("x " + db.url), { code: "ECONNREFUSED" });
  return new URL(db.url).username === "postgres";
}
export async function ensureAppLogin(owner: { url: string }, appUrl: string) {
  if (appUrl.includes(":ngan@")) throw Object.assign(new Error("Mật khẩu quá ngắn"), { name: "RoleError" });
  appendFileSync("logins", `${owner.url} ${appUrl}\\n`);
}
"""

# Hành vi của "máy chủ" đọc từ URL: tên host chứa `down`, `behind`, `missing` hay `secret`.
FAKE_MIGRATE = """
import { existsSync, writeFileSync } from "node:fs";
export async function pendingMigrations(db: { url: string }) {
  if (db.url.includes("down")) throw Object.assign(new Error("x " + db.url), { code: "ECONNREFUSED" });
  if (db.url.includes("secret")) throw new Error("x " + db.url);
  return db.url.includes("behind") ? ["0005_a", "0006_b"] : [];
}
export async function migrate(db: { url: string }, direction: string) {
  if (db.url.includes("missing") && !existsSync("created")) {
    throw Object.assign(new Error("no database"), { code: "3D000" });
  }
  writeFileSync("migrated", `${direction} ${db.url}`);
  return [];
}
export async function createDatabase(url: string) {
  writeFileSync("created", url);
}
"""

FAKE_DOCKER = """#!{python}
import json, os, sys
from pathlib import Path
state = Path(os.environ["FAKE_DOCKER_STATE"])
args = sys.argv[1:]
with (state / "calls").open("a") as log:
    log.write(json.dumps({{"args": args, "password": os.environ.get("POSTGRES_PASSWORD")}}) + "\\n")
if args[0] == "version" and (state / "daemon-off").exists():
    sys.exit("Cannot connect to the Docker daemon")
if args[:2] == ["container", "inspect"]:
    sys.exit(0 if (state / "container").exists() else 1)
if args[0] == "run":
    if (state / "run-fails").exists():
        sys.exit("port is already allocated")
    (state / "container").touch()
"""


class DevScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.app = self.tmp / "app"
        for sub in ("scripts", "src", "ops/dev"):
            (self.app / sub).mkdir(parents=True)
        for name in ("dev-check.ts", "dev-db.ts", "db-target.ts"):
            shutil.copy(STARTER / "scripts" / name, self.app / "scripts" / name)
        (self.app / "package.json").write_text('{"type": "module"}', encoding="utf-8")
        (self.app / "src/db.ts").write_text(FAKE_DB, encoding="utf-8")
        (self.app / "src/migrate.ts").write_text(FAKE_MIGRATE, encoding="utf-8")
        (self.app / "src/roles.ts").write_text(FAKE_ROLES, encoding="utf-8")
        (self.app / "ops/dev/seed.mjs").write_text(
            'import { writeFileSync } from "node:fs";\n'
            'writeFileSync("seeded", `${process.env.XT_PREVIEW_BUILD} ${process.env.XT_DEMO_OWNER_PASSWORD}`);\n',
            encoding="utf-8",
        )
        self.node = shutil.which("node")
        self.assertIsNotNone(self.node, "cần node trên PATH")

    def run_script(self, name: str, **env: str) -> subprocess.CompletedProcess[str]:
        base = {"PATH": str(self.tmp / "bin"), "HOME": str(self.tmp), "FAKE_DOCKER_STATE": str(self.tmp / "docker")}
        assert self.node is not None
        return subprocess.run(
            [self.node, f"scripts/{name}"],
            cwd=self.app,
            env={**base, **env},
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def fake_docker(self) -> Path:
        state, bin_dir = self.tmp / "docker", self.tmp / "bin"
        state.mkdir(exist_ok=True)
        bin_dir.mkdir(exist_ok=True)
        script = bin_dir / "docker"
        script.write_text(textwrap.dedent(FAKE_DOCKER).format(python=sys.executable), encoding="utf-8")
        script.chmod(script.stat().st_mode | stat.S_IXUSR)
        return state

    def docker_calls(self) -> list[tuple[list[str], str | None]]:
        lines = (self.tmp / "docker/calls").read_text(encoding="utf-8").splitlines()
        return [(call["args"], call["password"]) for call in map(json.loads, lines)]

    def env_file(self) -> dict[str, str]:
        lines = (self.app / ".env").read_text(encoding="utf-8").splitlines()
        return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))

    def assert_one_sentence(self, result: subprocess.CompletedProcess[str], *needles: str) -> None:
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = result.stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, result.stderr)
        for needle in needles:
            self.assertIn(needle, lines[0])


class DevCheckTest(DevScriptTest):
    def free_port(self) -> str:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            return str(probe.getsockname()[1])

    def test_ready_database_and_free_port_pass_silently(self) -> None:
        result = self.run_script("dev-check.ts", DATABASE_URL="postgres://ok/x", PORT=self.free_port())
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_env_file_is_read_and_the_environment_wins(self) -> None:
        (self.app / ".env").write_text("DATABASE_URL=postgres://behind/x\n", encoding="utf-8")
        from_file = self.run_script("dev-check.ts", PORT=self.free_port())
        self.assert_one_sentence(from_file, "`pnpm migrate up`")
        from_env = self.run_script("dev-check.ts", DATABASE_URL="postgres://ok/x", PORT=self.free_port())
        self.assertEqual((from_env.returncode, from_env.stderr), (0, ""))

    def test_missing_database_url_names_the_setup_command(self) -> None:
        for env in ({}, {"DATABASE_URL": ""}):
            with self.subTest(env=env):
                result = self.run_script("dev-check.ts", PORT=self.free_port(), **env)
                self.assert_one_sentence(result, "DATABASE_URL", "`pnpm db:dev`")

    def test_busy_port_suggests_another_port(self) -> None:
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            port = busy.getsockname()[1]
            result = self.run_script("dev-check.ts", DATABASE_URL="postgres://ok/x", PORT=str(port))
        self.assert_one_sentence(result, f"Cổng {port}", "`PORT=")

    def test_invalid_port(self) -> None:
        for raw in ("abc", "0", "65536", "１２"):
            with self.subTest(raw=raw):
                result = self.run_script("dev-check.ts", DATABASE_URL="postgres://ok/x", PORT=raw)
                self.assert_one_sentence(result, "PORT")

    def test_unreachable_database_does_not_leak_the_url(self) -> None:
        for host in ("down", "secret"):
            with self.subTest(host=host):
                url = f"postgres://u:hunter2@{host}/x"
                result = self.run_script("dev-check.ts", DATABASE_URL=url, PORT=self.free_port())
                self.assert_one_sentence(result, "PostgreSQL", "`pnpm db:dev`")
                self.assertNotIn("hunter2", result.stderr)

    def test_pending_migrations_name_the_migrate_command(self) -> None:
        result = self.run_script("dev-check.ts", DATABASE_URL="postgres://behind/x", PORT=self.free_port())
        self.assert_one_sentence(result, "2 migration", "`pnpm migrate up`")

    def test_pending_migrations_ask_for_the_admin_account_when_it_is_not_the_one_of_this_database(self) -> None:
        """Với PostgreSQL có sẵn, `.env` chỉ có tài khoản ứng dụng: `pnpm migrate up` trần sẽ bị từ chối quyền."""
        app = "postgres://app:hunter2@behind/x"
        for owner in (None, "", "postgres://postgres:hunter2@behind/khac"):
            with self.subTest(owner=owner):
                env = {} if owner is None else {"MIGRATION_DATABASE_URL": owner}
                result = self.run_script("dev-check.ts", DATABASE_URL=app, PORT=self.free_port(), **env)
                self.assert_one_sentence(result, "MIGRATION_DATABASE_URL", "behind:5432/x", "`pnpm migrate up`")
                self.assertNotIn("hunter2", result.stderr)
        same = "postgres://postgres:p@behind:5432/x"
        result = self.run_script("dev-check.ts", DATABASE_URL=app, MIGRATION_DATABASE_URL=same, PORT=self.free_port())
        self.assert_one_sentence(result, "`pnpm migrate up`")
        self.assertNotIn("MIGRATION_DATABASE_URL", result.stderr)

    def test_owner_account_is_refused_before_serving(self) -> None:
        """R-25: `pnpm dev` bằng tài khoản quản trị thì RLS không có tác dụng, phải nói cách tách tài khoản."""
        url = "postgres://postgres:hunter2@ok/x"
        result = self.run_script("dev-check.ts", DATABASE_URL=url, PORT=self.free_port())
        self.assert_one_sentence(result, "MIGRATION_DATABASE_URL", "`pnpm db:dev`")
        self.assertNotIn("hunter2", result.stderr)

    def test_dev_runs_the_check_before_watch(self) -> None:
        """Lỗi phải thoát khỏi `pnpm dev`: kiểm nằm trước `&&`, ngoài `node --watch` (watch giữ tiến trình chờ)."""
        scripts = json.loads((STARTER / "package.json").read_text(encoding="utf-8"))["scripts"]
        check, watch = scripts["dev"].split(" && ")
        self.assertIn("scripts/dev-check.ts", check)
        self.assertNotIn("--watch", check)
        self.assertIn("--watch", watch)
        self.assertIn("--env-file-if-exists=.env", scripts["migrate"])
        self.assertEqual(scripts["db:dev"], "node scripts/dev-db.ts")
        self.assertNotIn(".env", scripts["start"])


class DevDbTest(DevScriptTest):
    def logins(self) -> list[tuple[str, ...]]:
        """Các lần tạo tài khoản ứng dụng: (URL quản trị, URL ứng dụng)."""
        return [tuple(line.split(" ")) for line in (self.app / "logins").read_text(encoding="utf-8").splitlines()]

    def test_without_docker_one_sentence_and_nothing_written(self) -> None:
        (self.tmp / "bin").mkdir()
        self.assert_one_sentence(self.run_script("dev-db.ts"), "Docker", "DATABASE_URL", "`pnpm db:dev`")
        self.assertFalse((self.app / ".env").exists())

    def test_daemon_off(self) -> None:
        (self.fake_docker() / "daemon-off").touch()
        self.assert_one_sentence(self.run_script("dev-db.ts"), "Docker", "`pnpm db:dev`")
        self.assertFalse((self.app / ".env").exists())

    def test_docker_run_failure_is_reported(self) -> None:
        (self.fake_docker() / "run-fails").touch()
        self.assert_one_sentence(self.run_script("dev-db.ts"), "port is already allocated", "`pnpm db:dev`")

    def test_creates_loopback_database_then_reuses_it(self) -> None:
        self.fake_docker()
        (self.app / ".env").write_text("# của dự án\nOTHER=1", encoding="utf-8")
        first = self.run_script("dev-db.ts")
        self.assertEqual(first.returncode, 0, first.stderr)
        values = self.env_file()
        url = urlsplit(values["DATABASE_URL"])
        self.assertEqual((url.hostname, url.path), ("127.0.0.1", "/xt_preview"))
        owner_url = urlsplit(values["MIGRATION_DATABASE_URL"])
        self.assertEqual((owner_url.netloc.split("@")[1], owner_url.path), (url.netloc.split("@")[1], url.path))
        self.assertEqual(owner_url.username, "postgres")
        self.assertRegex(url.username or "", r"^xt_app_[0-9a-f]{10}$")  # ứng dụng không dùng tài khoản quản trị
        self.assertGreaterEqual(len(url.password or ""), 32)
        self.assertNotEqual(url.password, owner_url.password)
        self.assertEqual(self.logins(), [(values["MIGRATION_DATABASE_URL"], values["DATABASE_URL"])])
        password = owner_url.password or ""
        self.assertGreaterEqual(len(password), 32)
        self.assertEqual(values["OTHER"], "1")
        self.assertEqual(stat.S_IMODE((self.app / ".env").stat().st_mode), 0o600)
        args, sent = next(c for c in self.docker_calls() if c[0][0] == "run")
        self.assertIn(f"127.0.0.1:{url.port}:5432", args)
        self.assertEqual(sent, password)
        self.assertNotIn(password, " ".join(args))
        self.assertIn("@sha256:", args[-1])
        self.assertTrue((self.app / "migrated").read_text(encoding="utf-8").startswith("up postgres://"))
        owner = values["XT_DEMO_OWNER_PASSWORD"]
        self.assertEqual((self.app / "seeded").read_text(encoding="utf-8"), f"1 {owner}")
        self.assertNotEqual(owner, values["XT_DEMO_GUEST_PASSWORD"])
        self.assertIn("`pnpm dev`", first.stdout)
        self.assertNotIn(owner, first.stdout + first.stderr)
        self.assertNotIn(password, first.stdout + first.stderr)
        self.assertNotIn(url.password or "-", first.stdout + first.stderr)

        before = (self.app / ".env").read_bytes()
        second = self.run_script("dev-db.ts")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual((self.app / ".env").read_bytes(), before)
        verbs = [args[0] for args, _ in self.docker_calls()]
        self.assertEqual((verbs.count("run"), verbs.count("start")), (1, 1))

    def test_existing_server_needs_no_docker_and_creates_the_database(self) -> None:
        (self.tmp / "bin").mkdir()
        result = self.run_script("dev-db.ts", MIGRATION_DATABASE_URL="postgres://u:p@missing:5432/mine")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("MIGRATION_DATABASE_URL", result.stdout)  # không tự ghi mật khẩu quản trị của máy chủ có sẵn
        self.assertEqual((self.app / "created").read_text(encoding="utf-8"), "postgres://u:p@missing:5432/mine")
        self.assertFalse((self.app / "seeded").exists())  # seed chỉ cho xt_preview trên máy này
        values = self.env_file()
        self.assertEqual(list(values), ["DATABASE_URL"])
        self.assertRegex(values["DATABASE_URL"], r"^postgres://xt_app_[0-9a-f]{10}:[0-9a-f]{48}@missing:5432/mine$")
        self.assertEqual(self.logins(), [("postgres://u:p@missing:5432/mine", values["DATABASE_URL"])])

    def test_app_account_chosen_by_the_user_is_kept(self) -> None:
        (self.tmp / "bin").mkdir()
        env = {"MIGRATION_DATABASE_URL": "postgres://u:p@h/mine", "DATABASE_URL": "postgres://app:q@h/mine"}
        result = self.run_script("dev-db.ts", **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.logins(), [(env["MIGRATION_DATABASE_URL"], env["DATABASE_URL"])])
        self.assertFalse((self.app / ".env").exists())

    def test_generated_app_url_follows_the_migration_database(self) -> None:
        """Đổi MIGRATION_DATABASE_URL sang máy chủ khác thì `pnpm dev` phải mở đúng database vừa dựng."""
        (self.tmp / "bin").mkdir()
        (self.app / ".env").write_text("OTHER=1\n", encoding="utf-8")
        for target in ("first:5432/a", "second:5433/b$&", "second:5433/b$&"):
            result = self.run_script("dev-db.ts", MIGRATION_DATABASE_URL=f"postgres://u:p@{target}")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.env_file()["DATABASE_URL"].split("@", 1)[1], target)
            self.assertEqual(self.logins()[-1][1], self.env_file()["DATABASE_URL"])
        self.assertEqual((self.app / ".env").read_text(encoding="utf-8").count("DATABASE_URL="), 1)
        self.assertEqual(self.env_file()["OTHER"], "1")
        self.assertEqual(self.logins()[-1], self.logins()[-2])  # cùng database thì giữ nguyên tài khoản
        # Mỗi database một tài khoản: src/roles.ts từ chối tài khoản đang thuộc database khác trên cùng cụm.
        self.assertEqual(len({urlsplit(app).username for _, app in self.logins()}), 2)

    def test_app_url_written_by_the_user_for_another_database_stops_before_migrating(self) -> None:
        (self.tmp / "bin").mkdir()
        app = "postgres://app:hunter2@old/mine"
        owner = "postgres://u:hunter3@new/mine"
        for from_env in (True, False):
            with self.subTest(from_env=from_env):
                (self.app / ".env").write_text("" if from_env else f"DATABASE_URL={app}\n", encoding="utf-8")
                env = {"DATABASE_URL": app} if from_env else {}
                result = self.run_script("dev-db.ts", MIGRATION_DATABASE_URL=owner, **env)
                self.assert_one_sentence(result, "old:5432/mine", "new:5432/mine", "`pnpm db:dev`")
                self.assertNotIn("hunter", result.stderr)
                self.assertFalse((self.app / "migrated").exists())

    def test_loopback_names_are_the_same_server(self) -> None:
        (self.tmp / "bin").mkdir()
        env = {
            "MIGRATION_DATABASE_URL": "postgres://u:p@localhost/m",
            "DATABASE_URL": "postgres://app:q@127.0.0.1:5432/m",
        }
        result = self.run_script("dev-db.ts", **env)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reason_from_the_role_module_reaches_the_user(self) -> None:
        (self.tmp / "bin").mkdir()
        env = {"MIGRATION_DATABASE_URL": "postgres://u:p@h/mine", "DATABASE_URL": "postgres://app:ngan@h/mine"}
        self.assert_one_sentence(self.run_script("dev-db.ts", **env), "Mật khẩu quá ngắn", "`pnpm db:dev`")
        source = (STARTER / "src/roles.ts").read_text(encoding="utf-8")
        self.assertIn('override name = "RoleError";', source)

    def test_only_the_app_url_asks_for_the_admin_one(self) -> None:
        (self.tmp / "bin").mkdir()
        result = self.run_script("dev-db.ts", DATABASE_URL="postgres://u:hunter2@h/mine")
        self.assert_one_sentence(result, "MIGRATION_DATABASE_URL", "`pnpm db:dev`")
        self.assertNotIn("hunter2", result.stderr)
        self.assertFalse((self.app / "migrated").exists())

    def test_env_file_of_the_previous_version_is_split(self) -> None:
        """`.env` cũ để tài khoản quản trị của container ở DATABASE_URL: đổi đúng dòng đó, thêm tài khoản ứng dụng."""
        (self.fake_docker() / "container").touch()
        old = "postgres://postgres:oldpass@127.0.0.1:5555/xt_preview"
        (self.app / ".env").write_text(f"OTHER=1\nXT_DEV_DB_CONTAINER=mine\nDATABASE_URL={old}\n", encoding="utf-8")
        result = self.run_script("dev-db.ts")
        self.assertEqual(result.returncode, 0, result.stderr)
        values = self.env_file()
        self.assertEqual((values["MIGRATION_DATABASE_URL"], values["OTHER"]), (old, "1"))
        self.assertRegex(
            values["DATABASE_URL"], r"^postgres://xt_app_[0-9a-f]{10}:[0-9a-f]{48}@127.0.0.1:5555/xt_preview$"
        )
        self.assertEqual([args[-1] for args, _ in self.docker_calls() if args[0] == "start"], ["mine"])

    def test_existing_server_unreachable(self) -> None:
        (self.tmp / "bin").mkdir()
        (self.app / "src/migrate.ts").write_text(
            "export async function migrate() { throw Object.assign(new Error('hunter2'), { code: 'ECONNREFUSED' }); }\n"
            "export async function createDatabase() {}\n",
            encoding="utf-8",
        )
        result = self.run_script("dev-db.ts", MIGRATION_DATABASE_URL="postgres://u:hunter2@h/mine")
        self.assert_one_sentence(result, "ECONNREFUSED", "`pnpm db:dev`")
        self.assertNotIn("hunter2", result.stderr)

    def test_image_matches_preview_compose(self) -> None:
        compose = (PACK / "managed/ops/dev/compose.yaml").read_text(encoding="utf-8")
        image = next(line.split("image: ", 1)[1] for line in compose.splitlines() if "image: postgres:" in line)
        self.assertIn(image, (STARTER / "scripts/dev-db.ts").read_text(encoding="utf-8"))


FAKE_NODE = """#!/bin/sh
echo "$1 ${2:-} app=${DATABASE_URL:-} owner=${MIGRATION_DATABASE_URL:-} demo=${XT_DEMO_OWNER_PASSWORD:-}" >> calls
"""


class PreviewStartTest(unittest.TestCase):
    """Lệnh khởi động bản dev trong compose: server không nhận tài khoản quản trị; starter đã chép trước đây vẫn chạy."""

    def start(self, roles: str | None) -> list[str]:
        app = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (app / "bin").mkdir()
        (app / "src").mkdir()
        if roles is not None:
            (app / "src/roles.ts").write_text(roles, encoding="utf-8")
        node = app / "bin/node"
        node.write_text(FAKE_NODE, encoding="utf-8")
        node.chmod(0o755)
        compose = (PACK / "managed/ops/dev/compose.yaml").read_text(encoding="utf-8")
        block = compose.split("      - |\n", 1)[1].split("\nvolumes:", 1)[0]
        script = textwrap.dedent(block).replace("$$", "$")  # Compose đổi `$$` thành `$`
        env = {
            "PATH": f"{app / 'bin'}:/usr/bin:/bin",
            "DATABASE_URL": "app",
            "MIGRATION_DATABASE_URL": "own",
            "XT_DEMO_OWNER_PASSWORD": "demo",
        }
        subprocess.run(["sh", "-ec", script], cwd=app, env=env, check=True, timeout=60)
        return (app / "calls").read_text(encoding="utf-8").splitlines()

    def test_server_starts_without_the_owner_account(self) -> None:
        self.assertEqual(
            self.start((STARTER / "src/roles.ts").read_text(encoding="utf-8")),
            [
                "src/migrate.ts up app=app owner=own demo=demo",
                "src/roles.ts  app=app owner=own demo=demo",
                "ops/dev/seed.mjs  app=app owner=own demo=demo",
                "src/server.ts  app=app owner= demo=",
            ],
        )

    def test_starter_copied_before_the_split_still_starts(self) -> None:
        unrelated = 'export const ROLES = ["admin", "staff"] as const;\n'  # tên tệp hay gặp, không phải của gói
        for roles in (None, unrelated):
            with self.subTest(roles=roles):
                self.assertEqual(
                    self.start(roles),
                    [
                        "src/migrate.ts up app=own owner=own demo=demo",
                        "ops/dev/seed.mjs  app=own owner=own demo=demo",
                        "src/server.ts  app=own owner= demo=",
                    ],
                )

    def test_adapter_supplies_every_compose_variable(self) -> None:
        compose = (PACK / "managed/ops/dev/compose.yaml").read_text(encoding="utf-8")
        adapter = (PACK / "managed/scripts/dev-preview.mjs").read_text(encoding="utf-8")
        for name in re.findall(r"\$\{(\w+)", compose):
            with self.subTest(name):
                self.assertIn(f"    {name}: ", adapter)


if __name__ == "__main__":
    unittest.main()
