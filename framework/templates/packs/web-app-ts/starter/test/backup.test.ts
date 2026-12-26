// Sao lưu và khôi phục. `pg_dump`/`pg_restore` ở đây là bản giả ghi lại nó được gọi thế nào; lượt đi về bằng công cụ thật trên
// hai cụm PostgreSQL nằm ở CI của khung.
import { spawnSync } from "node:child_process";
import { chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { PGlite } from "@electric-sql/pglite";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { backup, checkRestored, pgEnv, pgRestore, restore } from "../src/server/backup.ts";
import { migrate, type SqlRunner } from "../src/server/migrate.ts";

const PASSWORD = "mật khẩu/bí@mật";
const URL_WITH_PASSWORD = `postgres://quan%20tri:${encodeURIComponent(PASSWORD)}@127.0.0.1:1/c%C6%A1_s%E1%BB%9F?sslmode=disable`;

let folder: string;
beforeEach(() => {
  folder = mkdtempSync(path.join(os.tmpdir(), "backup-"));
});
afterEach(() => {
  vi.unstubAllEnvs();
  rmSync(folder, { recursive: true });
});

const at = (name: string): string => path.join(folder, name);
const read = (name: string): string => readFileSync(at(name), "utf8");

/** Đặt một công cụ giả lên PATH: ghi đối số và biến môi trường, rồi chạy `body`. */
function fakeTool(name: "pg_dump" | "pg_restore", body: string): void {
  writeFileSync(at(name), `#!/bin/sh\nprintf '%s\\n' "$@" > '${at("argv")}'\nenv > '${at("env")}'\n${body}\n`);
  chmodSync(at(name), 0o700);
  vi.stubEnv("PATH", `${folder}:${process.env.PATH}`);
}

describe("kết nối", () => {
  it("chuỗi kết nối đi qua biến môi trường của libpq", () => {
    expect(pgEnv(URL_WITH_PASSWORD)).toMatchObject({
      PGHOST: "127.0.0.1",
      PGPORT: "1",
      PGUSER: "quan tri",
      PGPASSWORD: PASSWORD,
      PGDATABASE: "cơ_sở",
      PGSSLMODE: "disable",
    });
    expect(pgEnv("postgres://u@[::1]/d").PGHOST).toBe("::1");
    expect(pgEnv("postgres://u@/d?host=%2Fvar%2Frun").PGHOST).toBe("/var/run");
  });

  it("chuỗi kết nối sai thì báo lỗi, không in lại chuỗi đó", () => {
    for (const url of [
      `không phải địa chỉ ${PASSWORD}`,
      "postgres://u:bimat@/d",
      "postgres://u:bimat@may",
      "postgres://u:bimat@may/d?la=1",
      // Mật khẩu chưa mã hoá %: `URL` đọc phần trước dấu ?, /, # thành cổng, phần sau thành tham số, tên CSDL hay mảnh.
      "postgres://admin:2026?bimat@may/d",
      "postgres://admin:?bimat@may/d",
      "postgres://admin:12/bimat@may/d",
      "postgres://admin:12#bimat@may/d",
      "postgres://u@may/d?bimat=1",
    ]) {
      let message = "";
      try {
        pgEnv(url);
      } catch (error) {
        message = JSON.stringify({ ...(error as Error), text: (error as Error).message });
      }
      expect(message, url).toMatch(/MIGRATION_DATABASE_URL/);
      expect(message).not.toMatch(/bimat|mật khẩu/);
    }
  });

  it("bỏ biến của libpq có thể dẫn sang máy chủ khác", () => {
    for (const name of ["PGSERVICE", "PGSERVICEFILE", "PGHOSTADDR"]) vi.stubEnv(name, "khac");
    const env = pgEnv(URL_WITH_PASSWORD);
    expect([env.PGSERVICE, env.PGSERVICEFILE, env.PGHOSTADDR]).toEqual([undefined, undefined, undefined]);
  });

  const cli = (args: string[], url: string, node: string[] = []) =>
    spawnSync(process.execPath, [...node, "scripts/db-copy.ts", ...args], {
      encoding: "utf8",
      env: { ...process.env, MIGRATION_DATABASE_URL: url },
    });

  it("máy chủ có nhiều địa chỉ đều không nối được thì vẫn nói vì sao", () => {
    writeFileSync(
      at("dns.cjs"),
      `const dns = require("node:dns");
const lookup = dns.lookup;
const both = [{ address: "127.0.0.1", family: 4 }, { address: "127.0.0.2", family: 4 }];
dns.lookup = (host, options, done) => (host === "hai.invalid" ? done(null, both) : lookup(host, options, done));
`,
    );
    const run = cli(["restore", at("a.dump")], "postgres://u@hai.invalid:1/d", ["--require", at("dns.cjs")]);
    expect(run.status).toBe(1);
    expect(run.stderr).toMatch(/ECONNREFUSED 127\.0\.0\.1:1.*ECONNREFUSED 127\.0\.0\.2:1/);
    expect(run.stderr).not.toContain("    at ");
  });

  it("hiểu dấu -- của pnpm; thừa đối số hay tên tệp bắt đầu bằng - thì không sao lưu", () => {
    fakeTool("pg_dump", "echo du-lieu");
    expect(cli(["backup", "--", at("a.dump")], URL_WITH_PASSWORD).status).toBe(0);
    expect(read("a.dump")).toBe("du-lieu\n");
    rmSync(at("argv"));
    for (const args of [["backup"], ["backup", at("b"), at("c")], ["backup", "--", "-b"], ["backup", "--la", at("b")]]) {
      expect(cli(args, URL_WITH_PASSWORD).status, args.join(" ")).toBe(2);
    }
    expect(existsSync(at("argv"))).toBe(false);
  });

  it("lệnh không in mật khẩu hay chuỗi kết nối, kể cả khi không nối được", () => {
    fakeTool("pg_dump", "exit 1");
    for (const command of ["backup", "restore", "xoa"]) {
      const run = spawnSync(process.execPath, ["scripts/db-copy.ts", command, at("a.dump")], {
        encoding: "utf8",
        env: { ...process.env, MIGRATION_DATABASE_URL: URL_WITH_PASSWORD },
      });
      expect(run.status, command).not.toBe(0);
      const output = run.stdout + run.stderr;
      expect(output).not.toBe("");
      expect(output).not.toContain(PASSWORD);
      expect(output).not.toContain(encodeURIComponent(PASSWORD));
      expect(output).not.toContain("postgres://");
    }
  });
});

describe("sao lưu", () => {
  it("giữ tệp đích được tạo trong khi pg_dump đang chạy", () => {
    fakeTool("pg_dump", `echo khac > '${at("a.dump")}'`);
    expect(() => backup(pgEnv(URL_WITH_PASSWORD), at("a.dump"))).toThrow(/đã có/);
    expect(read("a.dump")).toBe("khac\n");
    expect(existsSync(at("a.dump.part"))).toBe(false);
  });

  it("tệp sao lưu chỉ chủ đọc được; mật khẩu không nằm trên dòng lệnh", () => {
    fakeTool("pg_dump", "echo du-lieu");
    backup(pgEnv(URL_WITH_PASSWORD), at("a.dump"));
    expect(read("a.dump")).toBe("du-lieu\n");
    expect(statSync(at("a.dump")).mode & 0o777).toBe(0o600);
    expect(read("argv")).toBe("--format=custom\n");
    expect(read("env")).toContain(`PGPASSWORD=${PASSWORD}\n`);
  });

  it("không đè tệp có sẵn", () => {
    fakeTool("pg_dump", "echo moi");
    writeFileSync(at("a.dump"), "cu");
    expect(() => backup(pgEnv(URL_WITH_PASSWORD), at("a.dump"))).toThrow(/đã có/);
    expect(read("a.dump")).toBe("cu");
  });

  it("còn tệp .part thì từ chối, giữ nguyên nó và nói cách xử lý", () => {
    fakeTool("pg_dump", "echo moi");
    writeFileSync(at("a.dump.part"), "dang ghi");
    expect(() => backup(pgEnv(URL_WITH_PASSWORD), at("a.dump"))).toThrow(/a\.dump\.part đã có.*xoá/);
    expect([read("a.dump.part"), existsSync(at("a.dump"))]).toEqual(["dang ghi", false]);
  });

  it("pg_dump lỗi hay không có thì không để lại tệp", () => {
    fakeTool("pg_dump", "echo nua; exit 1");
    expect(() => backup(pgEnv(URL_WITH_PASSWORD), at("a.dump"))).toThrow(/pg_dump/);
    vi.stubEnv("PATH", at("trong"));
    expect(() => backup(pgEnv(URL_WITH_PASSWORD), at("a.dump"))).toThrow(/không chạy được pg_dump/);
    expect([existsSync(at("a.dump")), existsSync(at("a.dump.part"))]).toEqual([false, false]);
  });

  it("pg_restore đọc tệp qua đầu vào, khôi phục trọn trong một giao dịch", () => {
    fakeTool("pg_restore", `cat > '${at("stdin")}'`);
    writeFileSync(at("a.dump"), "du-lieu");
    pgRestore(pgEnv(URL_WITH_PASSWORD), at("a.dump"));
    expect(read("stdin")).toBe("du-lieu");
    expect(read("argv")).toBe("--no-owner\n--single-transaction\n--dbname=cơ_sở\n");
    expect(() => pgRestore(pgEnv(URL_WITH_PASSWORD), at("khong-co"))).toThrow(/khong-co/);
  });
});

/** Luôn là cụm nhúng riêng: chỉ cụm mới tinh mới chưa có hai vai trò. */
async function emptyDb(): Promise<SqlRunner & { close(): Promise<void> }> {
  const pglite = await PGlite.create();
  return {
    exec: async (text) => void (await pglite.exec(text)),
    rows: async (text) => (await pglite.query<Record<string, unknown>>(text)).rows,
    close: () => pglite.close(),
  };
}

/** Thay cho `pg_restore`: dựng lược đồ và một dòng dữ liệu. */
async function load(db: SqlRunner): Promise<void> {
  await migrate(db);
  await db.exec(`INSERT INTO organizations (id, name) VALUES ('00000000-0000-4000-8000-000000000001', 'Huế');
    INSERT INTO customers (org_id, full_name, phone, status, debt)
    VALUES ('00000000-0000-4000-8000-000000000001', 'Lê Ánh', '0900', 'active', 1)`);
}

describe("khôi phục", () => {
  it("dựng vai trò trước khi nạp, nạp xong thì đếm dòng từng bảng", async () => {
    const db = await emptyDb();
    try {
      await db.exec("SET idle_session_timeout = '2s'");
      const counts = await restore(db, async () => {
        // Kết nối kiểm tra rảnh suốt lúc nạp: không để máy chủ cắt nó.
        expect(await db.rows("SHOW idle_session_timeout")).toEqual([{ idle_session_timeout: "0" }]);
        const roles = await db.rows("SELECT rolname FROM pg_roles WHERE rolname IN ('app_rw', 'app_auth') AND NOT rolcanlogin");
        expect(roles).toHaveLength(2);
        await load(db);
      });
      expect(counts).toEqual(expect.arrayContaining(["customers: 1", "organizations: 1", "user: 0"]));
    } finally {
      await db.close();
    }
  });

  it("CSDL đã có dữ liệu thì từ chối, không chạm vào", async () => {
    for (const sql of [
      "CREATE TABLE cu (id int)",
      "CREATE SCHEMA khac",
      "CREATE TYPE muc AS ENUM ('a')",
      "CREATE FUNCTION f() RETURNS int LANGUAGE sql AS 'SELECT 1'",
    ]) {
      const db = await emptyDb();
      try {
        await db.exec(sql);
        const nap = vi.fn();
        await expect(restore(db, nap), sql).rejects.toThrow(/đã có dữ liệu/);
        expect(nap).not.toHaveBeenCalled();
      } finally {
        await db.close();
      }
    }
  });

  it("bản khôi phục mất cô lập hoặc sai quyền thì báo lỗi", async () => {
    const db = await emptyDb();
    try {
      await expect(
        restore(db, () => load(db).then(() => db.exec("ALTER TABLE customers NO FORCE ROW LEVEL SECURITY"))),
      ).rejects.toThrow(/customers: RLS/);
      await db.exec("ALTER TABLE customers FORCE ROW LEVEL SECURITY");
      await checkRestored(db);
      const breaks: [string, string, RegExp][] = [
        ["ALTER TABLE customers DISABLE ROW LEVEL SECURITY", "ALTER TABLE customers ENABLE ROW LEVEL SECURITY", /customers: RLS/],
        ["REVOKE SELECT ON customers FROM app_rw", "GRANT SELECT ON customers TO app_rw", /customers: quyền/],
        ["GRANT SELECT ON customers TO app_auth", "REVOKE SELECT ON customers FROM app_auth", /customers: quyền/],
        ["GRANT UPDATE ON audit_log TO app_rw", "REVOKE UPDATE ON audit_log FROM app_rw", /audit_log: quyền/],
        ['REVOKE SELECT ON "session" FROM app_auth', 'GRANT SELECT ON "session" TO app_auth', /session: quyền/],
        ["GRANT SELECT ON members TO app_rw", "REVOKE SELECT ON members FROM app_rw", /members: quyền/],
        ["ALTER ROLE app_rw BYPASSRLS", "ALTER ROLE app_rw NOBYPASSRLS", /app_rw: vai trò/],
        [
          "DROP POLICY customers_same_org ON customers",
          "CREATE POLICY customers_same_org ON customers USING (org_id = app.current_org()) WITH CHECK (org_id = app.current_org())",
          /customers: RLS/,
        ],
        ["GRANT DELETE ON audit_log TO app_rw", "REVOKE DELETE ON audit_log FROM app_rw", /audit_log: quyền/],
        ["GRANT TRUNCATE ON audit_log TO app_rw", "REVOKE TRUNCATE ON audit_log FROM app_rw", /audit_log: quyền/],
        ["GRANT TRUNCATE ON customers TO app_rw", "REVOKE TRUNCATE ON customers FROM app_rw", /customers: quyền/],
        ["GRANT TRUNCATE ON customers TO app_auth", "REVOKE TRUNCATE ON customers FROM app_auth", /customers: quyền/],
        [
          "ALTER TABLE customers RENAME org_id TO o; ALTER TABLE audit_log RENAME org_id TO o",
          "ALTER TABLE customers RENAME o TO org_id; ALTER TABLE audit_log RENAME o TO org_id",
          /không có bảng nghiệp vụ nào/,
        ],
        ["GRANT INSERT ON customers TO app_auth", "REVOKE INSERT ON customers FROM app_auth", /customers: quyền/],
        ['REVOKE DELETE ON "session" FROM app_auth', 'GRANT DELETE ON "session" TO app_auth', /session: quyền/],
        ["REVOKE INSERT ON organizations FROM app_auth", "GRANT INSERT ON organizations TO app_auth", /organizations: quyền/],
        ['GRANT TRUNCATE ON "user" TO app_auth', 'REVOKE TRUNCATE ON "user" FROM app_auth', /user: quyền/],
        ["GRANT INSERT, UPDATE ON members TO app_rw", "REVOKE INSERT, UPDATE ON members FROM app_rw", /members: quyền/],
        ["ALTER ROLE app_auth BYPASSRLS", "ALTER ROLE app_auth NOBYPASSRLS", /app_auth: vai trò/],
        ['ALTER TABLE "account" RENAME TO khac', 'ALTER TABLE khac RENAME TO "account"', /account: quyền/],
      ];
      for (const [broken, fixed, message] of breaks) {
        await db.exec(broken);
        await expect(checkRestored(db), broken).rejects.toThrow(message);
        await db.exec(fixed);
      }
      await checkRestored(db);
    } finally {
      await db.close();
    }
  });

  it("bảng có trigger, phân vùng, chính sách cần thêm ngữ cảnh hay chỉ cho đọc không bị báo sai", async () => {
    const db = await emptyDb();
    try {
      const rls = (
        table: string,
      ) => `ALTER TABLE ${table} ENABLE ROW LEVEL SECURITY; ALTER TABLE ${table} FORCE ROW LEVEL SECURITY;
        CREATE POLICY p ON ${table} USING (org_id = app.current_org()) WITH CHECK (org_id = app.current_org());
        GRANT SELECT, INSERT ON ${table} TO app_rw;`;
      const counts = await restore(db, async () => {
        await load(db);
        await db.exec(`CREATE FUNCTION phone_ok() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
            IF NEW.phone IS NULL THEN RAISE EXCEPTION 'thiếu số điện thoại'; END IF; RETURN NEW; END $$;
          CREATE TRIGGER phone_ok BEFORE INSERT ON customers FOR EACH ROW EXECUTE FUNCTION phone_ok();
          CREATE TABLE visits (org_id uuid NOT NULL, at timestamptz NOT NULL) PARTITION BY RANGE (at);
          CREATE TABLE visits_2026 PARTITION OF visits FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');
          CREATE TABLE notes (org_id uuid NOT NULL, author uuid DEFAULT current_setting('app.none')::uuid);
          ${rls("visits")} ${rls("visits_2026")} ${rls("notes")} REVOKE INSERT ON notes FROM app_rw;
          CREATE POLICY mine ON notes AS RESTRICTIVE FOR SELECT USING (current_setting('app.none') <> '')`);
      });
      expect(counts).toEqual(expect.arrayContaining(["customers: 1", "notes: 0", "visits: 0"]));
    } finally {
      await db.close();
    }
  });
});
