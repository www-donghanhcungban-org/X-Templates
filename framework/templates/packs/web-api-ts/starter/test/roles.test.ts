// Tài khoản DB của ứng dụng: quyền tối thiểu, không vượt RLS, tách khỏi tài khoản migration (DB-SEC-002, DB-SEC-008).
import { execFile } from "node:child_process";
import { createHash, createHmac, randomBytes, randomUUID } from "node:crypto";
import { sql } from "kysely";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { createUser } from "../src/auth.ts";
import { type Db, withTenant } from "../src/db.ts";
import { ensureAppLogin, overPrivileged, RoleError, scramVerifier } from "../src/roles.ts";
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

function node(file: string, env: NodeJS.ProcessEnv): Promise<{ code: number; out: string }> {
  return new Promise((done) => {
    // Server khởi động được thì không tự thoát: hết giờ là mã -1.
    const opts = { env: { PATH: process.env.PATH, ...env }, timeout: 15_000 };
    execFile(process.execPath, [file], opts, (err, stdout, stderr) =>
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
