// Tài khoản DB của ứng dụng: quyền tối thiểu, không vượt RLS, tách khỏi tài khoản migration (DB-SEC-002, DB-SEC-008).
import { execFile, spawn } from "node:child_process";
import { createHash, createHmac, randomBytes, randomUUID } from "node:crypto";
import { type Kysely, sql } from "kysely";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { createUser } from "../src/auth.ts";
import { createDb, type Db, withTenant } from "../src/db.ts";
import { migrate } from "../src/migrate.ts";
import {
  canEnterTenant,
  ensureAppLogin,
  ensureGroups,
  overPrivileged,
  RoleError,
  scramVerifier,
} from "../src/roles.ts";
import { admin, call, dbUrl, dropDatabase, type Fresh, freshDatabase, seedTenant, serve } from "./helpers.ts";

let fresh: Fresh;
let db: Db;
let owner: Db;

beforeAll(async () => {
  ({ db, owner } = fresh = await freshDatabase());
});

afterAll(async () => {
  await dropDatabase(fresh);
});

const withUser = (user: string, password: string): string => {
  const url = new URL(dbUrl(fresh.name));
  url.username = user;
  url.password = password;
  return url.toString();
};

function node(
  file: string,
  env: NodeJS.ProcessEnv,
  ...args: string[]
): Promise<{ code: number; out: string }> {
  return new Promise((done) => {
    // Server khởi động được thì không tự thoát: hết giờ là mã -1.
    const opts = { env: { PATH: process.env.PATH, ...env }, timeout: 15_000 };
    execFile(process.execPath, [file, ...args], opts, (err, stdout, stderr) =>
      done({ code: typeof err?.code === "number" ? err.code : err ? -1 : 0, out: stdout + stderr }),
    );
  });
}

describe("tài khoản ứng dụng", () => {
  it("không phải superuser, không vượt RLS, không sở hữu bảng nào", async () => {
    const attrs = await sql`
      SELECT rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication, rolcanlogin
      FROM pg_roles WHERE rolname = session_user`.execute(db);
    expect(attrs.rows).toEqual([
      {
        rolsuper: false,
        rolbypassrls: false,
        rolcreaterole: false,
        rolcreatedb: false,
        rolreplication: false,
        rolcanlogin: true,
      },
    ]);
    const owned = await sql`SELECT relname FROM pg_class WHERE relowner = session_user::regrole`.execute(db);
    expect(owned.rows).toEqual([]);
    expect(await overPrivileged(db)).toBe(false);
    expect(await overPrivileged(owner)).toBe(true);
  });

  it("quên withTenant thì bị từ chối quyền; RLS vẫn lọc theo tenant khi đổi vai trò", async () => {
    const a = await seedTenant(owner, "a");
    const b = await seedTenant(owner, "b");
    await withTenant(db, a.id, (tx) =>
      tx.insertInto("notes").values({ body: "x", created_by: a.userId }).execute(),
    );
    for (const table of ["notes", "note_requests", "jobs", "job_effects"]) {
      await expect(sql`SELECT * FROM ${sql.table(table)}`.execute(db)).rejects.toMatchObject({
        code: "42501",
      });
    }
    expect(await withTenant(db, b.id, (tx) => tx.selectFrom("notes").selectAll().execute())).toEqual([]);
    expect(await withTenant(db, a.id, (tx) => tx.selectFrom("notes").selectAll().execute())).toHaveLength(1);
  });

  it("chỉ có đúng các quyền luồng đăng nhập cần", async () => {
    const grants = await sql<{ t: string; p: string }>`
      SELECT c.relname AS t, string_agg(p, ',' ORDER BY p) AS p
      FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace,
        unnest(ARRAY['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE', 'REFERENCES', 'TRIGGER']) AS p
      WHERE c.relkind = 'r' AND n.nspname = 'public' AND has_table_privilege(session_user, c.oid, p)
      GROUP BY 1 ORDER BY 1`.execute(db);
    expect(Object.fromEntries(grants.rows.map((r) => [r.t, r.p]))).toEqual({
      kysely_migration: "SELECT",
      login_attempts: "DELETE,INSERT,SELECT,UPDATE",
      login_ref_key: "SELECT",
      sessions: "DELETE,INSERT,SELECT",
    });
    const t = await seedTenant(owner, "grants");
    const denied = [
      () => createUser(db, t.id, "tu-tao@example.test", "mat-khau-dai"),
      () => sql`UPDATE users SET password_hash = 'x'`.execute(db),
      () => sql`SELECT * FROM tenants`.execute(db),
      () => sql`CREATE TABLE cua_toi (id int)`.execute(db),
      () => sql`UPDATE login_ref_key SET key = key`.execute(db),
      () => sql`CREATE ROLE them_vai_tro`.execute(db),
    ];
    for (const run of denied) await expect(run()).rejects.toMatchObject({ code: "42501" });
  });

  it("chạy lại thì đặt mật khẩu mới; không đụng tài khoản có sẵn của người khác", async () => {
    const name = `${fresh.name}_app`;
    const verifier = async () =>
      (
        await sql<{ v: string }>`SELECT rolpassword AS v FROM pg_authid WHERE rolname = ${name}`.execute(
          owner,
        )
      ).rows[0]?.v ?? "";
    const before = await verifier();
    expect(before).toMatch(/^SCRAM-SHA-256\$4096:/);
    await ensureAppLogin(owner, fresh.url);
    expect(await verifier()).not.toBe(before);

    const admins = new URL(dbUrl(fresh.name)).username;
    const taken = `x_${randomBytes(6).toString("hex")}`;
    await admin(`CREATE ROLE ${taken} NOLOGIN`);
    try {
      for (const user of [admins, taken, "app_rw", "app_runtime", "Hoa_Thuong", "a b"]) {
        await expect(ensureAppLogin(owner, withUser(user, "p".repeat(20))), user).rejects.toThrow(RoleError);
      }
    } finally {
      await admin(`DROP ROLE ${taken}`);
    }
    for (const weak of ["", "ngan", "có dấu dài hơn mười sáu"]) {
      await expect(ensureAppLogin(owner, withUser("moi_tinh", weak)), weak).rejects.toThrow(RoleError);
    }
  });

  it("không đổi mật khẩu của tài khoản đang thuộc database khác trên cùng cụm", async () => {
    const [far, gone] = [await freshDatabase(), await freshDatabase()];
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    const name = `w_${randomBytes(6).toString("hex")}`;
    const at = (database: string, password: string) => {
      const url = new URL(dbUrl(database));
      url.username = name;
      url.password = password;
      return url.toString();
    };
    const verifier = async () =>
      (
        await sql<{ v: string }>`SELECT rolpassword AS v FROM pg_authid WHERE rolname = ${name}`.execute(
          owner,
        )
      ).rows[0]?.v;
    const note = async () =>
      (
        await sql<{ v: string | null }>`
          SELECT shobj_description(oid, 'pg_authid') AS v FROM pg_roles WHERE rolname = ${name}`.execute(
          owner,
        )
      ).rows[0]?.v;
    try {
      await ensureAppLogin(gone.owner, at(gone.name, "a".repeat(20)));
      const before = await verifier();
      await expect(ensureAppLogin(far.owner, at(far.name, "b".repeat(20)))).rejects.toThrow(
        `đang thuộc database ${gone.name}`,
      );
      expect(await verifier()).toBe(before);
      // Database cũ không còn (đã xoá hay đổi tên) thì tài khoản chuyển sang database mới được.
      await dropDatabase(gone);
      await ensureAppLogin(far.owner, at(far.name, "b".repeat(20)));
      expect(await verifier()).not.toBe(before);
      await expect(ensureAppLogin(owner, at(fresh.name, "c".repeat(20)))).rejects.toThrow(RoleError);
      expect(warn).not.toHaveBeenCalled();
      // Quản trị gỡ ghi chú là chủ ý chuyển. Ghi chú do người khác viết thì giữ nguyên, và phải nói ra vì khi đó không còn
      // gì chặn database khác đổi mật khẩu của tài khoản này.
      await admin(`COMMENT ON ROLE ${name} IS 'nhóm thanh toán'`);
      await ensureAppLogin(owner, at(fresh.name, "c".repeat(20)));
      expect(await note()).toBe("nhóm thanh toán");
      const said = warn.mock.calls.map((args) => args.join(" "));
      expect(said).toEqual([expect.stringContaining(`Cảnh báo: tài khoản ${name} `)]);
      expect(said[0]).not.toMatch(/\n|c{20}|thanh toán/);
      await admin(`COMMENT ON ROLE ${name} IS NULL`);
      await ensureAppLogin(owner, at(fresh.name, "c".repeat(20)));
      expect([await note(), warn.mock.calls.length]).toEqual([`xt-app-db=${fresh.name}`, 1]);
    } finally {
      warn.mockRestore();
      await dropDatabase(far);
      await admin(`DROP DATABASE IF EXISTS ${gone.name}`);
      await admin(`DROP ROLE IF EXISTS ${name}`);
    }
  });

  // `pg_restore` chạy khi cụm chưa có hai vai trò thì bỏ qua mọi câu GRANT cho chúng mà vẫn khôi phục xong dữ liệu.
  it("bản khôi phục mất quyền: báo lỗi thay vì nói đã sẵn sàng, không để lại tài khoản dở dang", async () => {
    const lost = [
      ["REVOKE USAGE ON SCHEMA app FROM app_rw", "GRANT USAGE ON SCHEMA app TO app_rw"],
      [
        "REVOKE SELECT ON kysely_migration FROM app_runtime",
        "GRANT SELECT ON kysely_migration TO app_runtime",
      ],
    ];
    for (const [revoke = "", grant = ""] of lost) {
      await sql.raw(revoke).execute(owner);
      try {
        await expect(ensureAppLogin(owner, withUser("moi_tinh", "p".repeat(20))), revoke).rejects.toThrow(
          /mất quyền/,
        );
        const made = await sql`SELECT FROM pg_roles WHERE rolname = 'moi_tinh'`.execute(owner);
        expect(made.rows).toEqual([]);
      } finally {
        await sql.raw(grant).execute(owner);
      }
      await ensureAppLogin(owner, fresh.url);
    }
  });

  // PostgreSQL được quản lý không cấp superuser. Từ bản 16, tài khoản CREATEROLE tạo `app_runtime` thì tự thành thành
  // viên ADMIN của nó.
  it("không đặt lại mật khẩu của tài khoản migration, kể cả khi nó không phải superuser", async () => {
    const id = randomBytes(6).toString("hex");
    const [name, mig, password] = [`t_${id}`, `mig_${id}`, randomBytes(16).toString("hex")];
    await admin(`CREATE ROLE ${mig} LOGIN CREATEROLE PASSWORD '${password}'`);
    await admin(`GRANT app_runtime, app_rw TO ${mig} WITH ADMIN TRUE, INHERIT FALSE, SET FALSE`);
    await admin(`CREATE DATABASE ${name} OWNER ${mig}`);
    const url = (user: string, pass: string) => {
      const u = new URL(dbUrl(name));
      u.username = user;
      u.password = pass;
      return u.toString();
    };
    const own = createDb(url(mig, password), 1);
    const app = createDb(url(`${mig}_app`, password), 1);
    try {
      await migrate(own as unknown as Kysely<unknown>, "up");
      await expect(ensureAppLogin(own, url(mig, "m".repeat(20)))).rejects.toThrow(RoleError);
      const stored = sql<{ v: string }>`SELECT rolpassword AS v FROM pg_authid WHERE rolname = ${mig}`;
      const before = (await stored.execute(owner)).rows[0]?.v;
      await expect(ensureAppLogin(owner, url(mig, "m".repeat(20)))).rejects.toThrow(RoleError);
      expect((await stored.execute(owner)).rows[0]?.v).toBe(before);
      await ensureAppLogin(own, url(`${mig}_app`, password));
      await ensureAppLogin(own, url(`${mig}_app`, password));
      expect([await overPrivileged(app), await canEnterTenant(app)]).toEqual([false, true]);
      // Thiếu CREATEROLE: một câu chỉ cách sửa thay cho lỗi gốc của PostgreSQL.
      await admin(`ALTER ROLE ${mig} NOCREATEROLE`);
      await expect(ensureAppLogin(own, url(`${mig}_moi`, password))).rejects.toThrow(/không đủ quyền/);
    } finally {
      await Promise.all([own.destroy(), app.destroy()]);
      await admin(`DROP DATABASE ${name}`);
      await admin(`DROP ROLE IF EXISTS ${mig}_app`);
      await admin(`DROP ROLE ${mig}`);
    }
  });

  it("nhận ra mọi tài khoản tự tạo vượt được hàng rào", async () => {
    const role = `y_${randomBytes(6).toString("hex")}`;
    await admin(`CREATE ROLE ${role} LOGIN PASSWORD 'mat-khau-tam-thoi'`);
    const conn = createDb(withUser(role, "mat-khau-tam-thoi"), 1);
    const fn = "FUNCTION app.current_tenant()";
    const [me, db0] = ["CURRENT_USER", `DATABASE ${fresh.name}`];
    try {
      await sql`GRANT app_runtime TO ${sql.id(role)}`.execute(owner);
      expect(await overPrivileged(conn)).toBe(false);
      const cases = [
        [`ALTER ${db0} OWNER TO ${role}`, `ALTER ${db0} OWNER TO ${me}`],
        [`ALTER SCHEMA public OWNER TO ${role}`, "ALTER SCHEMA public OWNER TO pg_database_owner"],
        [`ALTER SCHEMA app OWNER TO ${role}`, `ALTER SCHEMA app OWNER TO ${me}`],
        [`ALTER ${fn} OWNER TO ${role}`, `ALTER ${fn} OWNER TO ${me}`],
        [`ALTER ROLE ${role} REPLICATION`, `ALTER ROLE ${role} NOREPLICATION`],
        ...[
          "execute_server_program",
          "read_server_files",
          "write_server_files",
          "read_all_data",
          "write_all_data",
        ].map((r) => [`GRANT pg_${r} TO ${role}`, `REVOKE pg_${r} FROM ${role}`]),
      ];
      for (const [grant = "", undo = ""] of cases) {
        await sql.raw(grant).execute(owner);
        expect(await overPrivileged(conn), grant).toBe(true);
        await expect(ensureAppLogin(owner, withUser(role, "p".repeat(20))), grant).rejects.toThrow(RoleError);
        await sql.raw(undo).execute(owner);
        expect(await overPrivileged(conn), undo).toBe(false);
      }
    } finally {
      await conn.destroy();
      await admin(`DROP ROLE ${role}`);
    }
  });

  // Vai trò là của cả cụm mà các file test chạy song song, nên giả cụm mới bằng cách đổi tên rồi lùi transaction.
  it("tạo lại vai trò nhóm và quan hệ giữa chúng khi cụm mới chưa có", async () => {
    const settled = new Error("lùi");
    const link = sql<{ i: boolean; s: boolean }>`
      SELECT inherit_option AS i, set_option AS s FROM pg_auth_members
      WHERE roleid = 'app_rw'::regrole AND member = 'app_runtime'::regrole`;
    const run = owner.transaction().execute(async (tx) => {
      await sql`ALTER ROLE app_rw RENAME TO x_rw_cu`.execute(tx);
      await sql`ALTER ROLE app_runtime RENAME TO x_runtime_cu`.execute(tx);
      await ensureGroups(tx);
      expect((await link.execute(tx)).rows).toEqual([{ i: false, s: true }]);
      await sql`REVOKE app_rw FROM app_runtime`.execute(tx);
      await ensureGroups(tx);
      expect((await link.execute(tx)).rows).toEqual([{ i: false, s: true }]);
      throw settled;
    });
    await expect(run).rejects.toBe(settled);
  });

  it("mật khẩu băm đúng chuẩn SCRAM-SHA-256 và có muối ngẫu nhiên", () => {
    // Véc-tơ của RFC 7677 §3: mật khẩu `pencil`, 4096 vòng. Kiểm chữ ký máy chủ của lượt trao đổi trong RFC.
    const salt = Buffer.from("W22ZaJ0SNY7soEsUEjb6gQ==", "base64");
    const parts = /^SCRAM-SHA-256\$4096:(.+)\$(.+):(.+)$/.exec(scramVerifier("pencil", salt));
    expect(parts?.[1]).toBe(salt.toString("base64"));
    const nonce = "rOprNGfwEbeRWgbNEkqO%hvYDpWUa2RaTCAfuxFIlj)hNlF$k0";
    const message = `n=user,r=rOprNGfwEbeRWgbNEkqO,r=${nonce},s=${salt.toString("base64")},i=4096,c=biws,r=${nonce}`;
    const signature = createHmac("sha256", Buffer.from(parts?.[3] ?? "", "base64")).update(message);
    expect(signature.digest("base64")).toBe("6rriTRBi23WpRR/wtup+mMhUZUn/dB5nLTJRsjl95G4=");
    // Bằng chứng phía client trong RFC phải khớp StoredKey.
    const proof = Buffer.from("dHzbZapWIk4jUhN+Ute9ytag9zjfMHgsqmmiz7AndVQ=", "base64");
    const stored = Buffer.from(parts?.[2] ?? "", "base64");
    const clientSignature = createHmac("sha256", stored).update(message).digest();
    const clientKey = Buffer.from(proof.map((byte, i) => byte ^ (clientSignature[i] ?? 0)));
    expect(createHash("sha256").update(clientKey).digest("base64")).toBe(parts?.[2]);
    expect(scramVerifier("pencil")).not.toBe(scramVerifier("pencil"));
  });
});

describe("chạy sai tài khoản", () => {
  it("server từ chối khởi động bằng tài khoản quản trị, /readyz báo 503", async () => {
    const refused = await node("src/server.ts", { DATABASE_URL: dbUrl(fresh.name), PORT: "0" });
    expect(refused.code).toBe(2);
    expect(refused.out).toContain("node src/roles.ts");
    const { base, close } = await serve(owner);
    try {
      const r = await call(base, "GET", "/readyz");
      expect(r).toEqual({ status: 503, json: { status: "not_ready", reason: "database" } });
    } finally {
      await close();
    }
  });

  it("server mở cổng khi chưa nối được database vẫn không phục vụ /v1 bằng tài khoản quản trị", async () => {
    const t = await seedTenant(owner, "vet");
    const { base, close } = await serve(owner);
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      const body = { email: t.email, password: t.password };
      for (const _ of [1, 2]) expect((await call(base, "POST", "/v1/login", body)).status).toBe(500);
      expect(String(log.mock.calls[0]?.[0])).toContain("node src/roles.ts");
      expect((await call(base, "GET", "/healthz")).status).toBe(200);
      const saved = await owner.selectFrom("sessions").where("user_id", "=", t.userId).selectAll().execute();
      expect(saved).toEqual([]);
    } finally {
      log.mockRestore();
      await close();
    }
  });

  it("lần kiểm tài khoản lúc khởi động bị lỗi thì nói ra log", async () => {
    const env = { PATH: process.env.PATH, PORT: "0", DATABASE_URL: "postgres://postgres:x@127.0.0.1:1/none" };
    const child = spawn(process.execPath, ["src/server.ts"], { env });
    let out = "";
    await new Promise<void>((done) => {
      const read = (chunk: Buffer) => {
        out += chunk;
        if (out.includes("nghe :")) done();
      };
      child.stdout.on("data", read);
      child.stderr.on("data", read);
      child.once("exit", () => done());
    });
    child.kill();
    expect(out).toContain("nghe :");
    expect(out).toContain("Chưa kiểm được tài khoản trong DATABASE_URL");
  });

  it("/readyz báo 503 khi tài khoản không đổi sang được app_rw", async () => {
    const role = `z_${randomBytes(6).toString("hex")}`;
    await admin(`CREATE ROLE ${role} LOGIN PASSWORD 'mat-khau-tam-thoi'`);
    await sql`GRANT SELECT ON kysely_migration TO ${sql.id(role)}`.execute(owner);
    const conn = createDb(withUser(role, "mat-khau-tam-thoi"), 1);
    const { base, close } = await serve(conn);
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      expect((await call(base, "GET", "/readyz")).status).toBe(503);
      await sql`GRANT app_runtime TO ${sql.id(role)}`.execute(owner);
      expect((await call(base, "GET", "/readyz")).status).toBe(200);
    } finally {
      log.mockRestore();
      await close();
      await conn.destroy();
      await sql`REVOKE ALL ON kysely_migration FROM ${sql.id(role)}`.execute(owner);
      await admin(`DROP ROLE ${role}`);
    }
  });

  it("migration bằng tài khoản ứng dụng: một câu nêu MIGRATION_DATABASE_URL, không có stack", async () => {
    const wrong = await node("src/migrate.ts", { DATABASE_URL: fresh.url }, "up");
    expect(wrong.code).toBe(1);
    expect(wrong.out.trim().split("\n")).toHaveLength(1);
    expect(wrong.out).toContain("MIGRATION_DATABASE_URL");
  });

  it("lệnh tạo tài khoản: thiếu biến, sai tên và chạy đúng", async () => {
    const MIGRATION_DATABASE_URL = dbUrl(fresh.name);
    expect((await node("src/roles.ts", { MIGRATION_DATABASE_URL })).code).toBe(2);
    const wrong = await node("src/roles.ts", {
      MIGRATION_DATABASE_URL,
      DATABASE_URL: withUser("app_rw", "p".repeat(20)),
    });
    expect([wrong.code, wrong.out.includes("ppp"), wrong.out.includes("\n    at ")]).toEqual([
      1,
      false,
      false,
    ]);
    const right = await node("src/roles.ts", { MIGRATION_DATABASE_URL, DATABASE_URL: fresh.url });
    expect(right).toEqual({ code: 0, out: "Tài khoản ứng dụng đã sẵn sàng.\n" });
    const ghost = randomUUID();
    expect(await withTenant(db, ghost, (tx) => tx.selectFrom("notes").selectAll().execute())).toEqual([]);
  });
});
