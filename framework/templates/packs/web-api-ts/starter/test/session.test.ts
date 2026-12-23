// Đăng xuất phía máy chủ, giới hạn đăng nhập theo tài khoản và nhật ký đăng nhập. Mỗi server trong file là một "tiến
// trình": nối bằng pool riêng tới cùng database.
import { createHash } from "node:crypto";
import { request } from "node:http";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { clientName } from "../src/audit.ts";
import { createDb, type Db } from "../src/db.ts";
import {
  accountRef,
  countAttempt,
  DEFAULT_LOGIN_POLICY,
  type LoginPolicy,
  loginPolicyFromEnv,
} from "../src/login-limit.ts";
import {
  call,
  dropDatabase,
  type Fresh,
  freshDatabase,
  loginAs,
  seedTenant,
  serve,
  type Tenant,
} from "./helpers.ts";

type Line = Record<string, unknown>;
const POLICY: LoginPolicy = { maxAttempts: 3, lockSeconds: 600 };

let fresh: Fresh;
let db: Db;
let owner: Db;
let base: string;
let close: () => Promise<void>;
const raw: string[] = [];
const lines = (): Line[] => raw.map((l) => JSON.parse(l) as Line);

beforeAll(async () => {
  ({ db, owner } = fresh = await freshDatabase());
  ({ base, close } = await serve(db, { loginPolicy: POLICY, audit: (l) => raw.push(l) }));
});

afterAll(async () => {
  await close();
  await dropDatabase(fresh);
});

async function attempt(at: string, email: string, password = "sai") {
  const res = await fetch(`${at}/v1/login`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return { status: res.status, body: await res.text(), wait: res.headers.get("retry-after") };
}

const read = async (token: string) => (await call(base, "GET", "/v1/notes", undefined, token)).status;
const leave = (token?: string) => call(base, "POST", "/v1/logout", undefined, token);

// Đưa hạn khoá về quá khứ thay vì chờ.
async function expire(email: string): Promise<void> {
  await owner
    .updateTable("login_attempts")
    .set({ expires_at: new Date(Date.now() - 1000) })
    .where("account_ref", "=", await accountRef(db, email))
    .execute();
}

describe("đăng xuất", () => {
  it("huỷ phiên ở máy chủ: token cũ nhận 401 ngay, gọi lại vẫn 200", async () => {
    const t = await seedTenant(owner, "out");
    const token = await loginAs(base, t);
    expect(await read(token)).toBe(200);
    for (const _ of [1, 2]) {
      expect(await leave(token)).toEqual({ status: 200, json: { status: "signed_out" } });
      expect(await read(token)).toBe(401);
    }
    expect(await leave()).toEqual({ status: 401, json: { error: "unauthorized" } });
    expect((await leave("chua-tung-co")).status).toBe(200);
  });

  it("chỉ huỷ phiên của người gọi: phiên khác của cùng tài khoản và của người khác còn nguyên", async () => {
    const t = await seedTenant(owner, "two");
    const other = await seedTenant(owner, "far");
    const [phone, laptop, stranger] = [
      await loginAs(base, t),
      await loginAs(base, t),
      await loginAs(base, other),
    ];
    await leave(phone);
    expect([await read(phone), await read(laptop), await read(stranger)]).toEqual([401, 200, 200]);
  });
});

describe("giới hạn đăng nhập", () => {
  it("quá số lần thì 429 kèm retry-after, đúng mật khẩu cũng bị từ chối, có hiệu lực ở mọi tiến trình", async () => {
    const t = await seedTenant(owner, "lock");
    const pool = createDb(fresh.url, 2);
    const twin = await serve(pool, { loginPolicy: POLICY, audit: () => {} });
    try {
      const seen = [];
      for (const at of [base, twin.base, base]) seen.push((await attempt(at, t.email)).status);
      expect(seen).toEqual([401, 401, 401]);
      for (const at of [base, twin.base]) {
        const refused = await attempt(at, t.email, t.password);
        expect([refused.status, refused.body]).toEqual([429, '{"error":"too_many_attempts"}']);
        expect(Number(refused.wait)).toBeGreaterThan(0);
        expect(Number(refused.wait)).toBeLessThanOrEqual(POLICY.lockSeconds);
      }
    } finally {
      await twin.close();
      await pool.destroy();
    }
  });

  it("email không có tài khoản nhận đúng chuỗi phản hồi như email có thật", async () => {
    const t = await seedTenant(owner, "ghost");
    const run = async (email: string) => {
      const out = [];
      for (let i = 0; i < 5; i++) {
        const r = await attempt(base, email);
        out.push([r.status, r.body, r.wait === null]);
      }
      return out;
    };
    const real = await run(t.email);
    expect(real.map(([status]) => status)).toEqual([401, 401, 401, 429, 429]);
    expect(await run("khong-co-that@example.test")).toEqual(real);
    // Viết hoa hay thêm khoảng trắng vẫn là cùng một tài khoản.
    expect((await attempt(base, ` ${t.email.toUpperCase()} `)).status).toBe(429);
  });

  it("khoá có hạn: bị từ chối thêm không kéo dài khoá, hết hạn thì vào được", async () => {
    const t = await seedTenant(owner, "expiry");
    for (let i = 0; i < 3; i++) await attempt(base, t.email);
    const until = async () =>
      (
        await owner
          .selectFrom("login_attempts")
          .select("expires_at")
          .where("account_ref", "=", await accountRef(db, t.email))
          .executeTakeFirstOrThrow()
      ).expires_at.getTime();
    const before = await until();
    for (let i = 0; i < 4; i++) expect((await attempt(base, t.email)).status).toBe(429);
    expect(await until()).toBe(before);
    await expire(t.email);
    expect((await attempt(base, t.email, t.password)).status).toBe(200);
  });

  it("đăng nhập đúng xoá bộ đếm; tài khoản khác không bị ảnh hưởng", async () => {
    const t = await seedTenant(owner, "reset");
    for (let round = 0; round < 2; round++) {
      expect((await attempt(base, t.email)).status).toBe(401);
      expect((await attempt(base, t.email)).status).toBe(401);
      expect((await attempt(base, t.email, t.password)).status).toBe(200);
    }
    const near = await seedTenant(owner, "near");
    for (let i = 0; i < 4; i++) await attempt(base, t.email);
    expect((await attempt(base, near.email, near.password)).status).toBe(200);
  });

  // Đếm sau khi so mật khẩu, hoặc đọc rồi mới ghi, thì cả loạt gửi song song cùng lọt.
  it("gửi song song không lách được giới hạn, kể cả khi database đặt mức SERIALIZABLE", async () => {
    const url = new URL(fresh.url);
    url.searchParams.set("options", "-c default_transaction_isolation=serializable");
    for (const [i, at] of [fresh.url, url.toString()].entries()) {
      const pool = createDb(at, 10);
      try {
        const ref = createHash("sha256").update(`race-${i}`).digest("hex");
        const all = await Promise.all(Array.from({ length: 40 }, () => countAttempt(pool, ref, POLICY)));
        expect(all.filter((r) => r.allowed)).toHaveLength(POLICY.maxAttempts);
        expect(all.filter((r) => r.startsLock)).toHaveLength(1);
      } finally {
        await pool.destroy();
      }
    }
  });

  it("hàng hết hạn được dọn trong lúc đếm, hàng còn hạn thì giữ", async () => {
    const row = (i: number, ms: number) => ({
      account_ref: i.toString(16).padStart(64, "0"),
      attempts: 1,
      expires_at: new Date(Date.now() + ms),
    });
    await owner
      .insertInto("login_attempts")
      .values([row(1, -5000), row(2, -5000), row(3, 60_000)])
      .execute();
    await attempt(base, "don-dep@example.test");
    const left = await owner
      .selectFrom("login_attempts")
      .select("account_ref")
      .where("account_ref", "like", "000000%")
      .execute();
    expect(left.map((r) => r.account_ref)).toEqual([row(3, 0).account_ref]);
  });

  it("cấu hình có trần: không đặt được khoá vĩnh viễn hay bỏ giới hạn", () => {
    expect(loginPolicyFromEnv({})).toEqual(DEFAULT_LOGIN_POLICY);
    expect(loginPolicyFromEnv({ LOGIN_MAX_ATTEMPTS: "", LOGIN_LOCK_SECONDS: "60" })).toEqual({
      ...DEFAULT_LOGIN_POLICY,
      lockSeconds: 60,
    });
    for (const bad of ["0", "2", "101", "-1", "1.5", "abc", " 5"]) {
      expect(() => loginPolicyFromEnv({ LOGIN_MAX_ATTEMPTS: bad })).toThrow(/LOGIN_MAX_ATTEMPTS/);
    }
    for (const bad of ["0", "3601", "Infinity"]) {
      expect(() => loginPolicyFromEnv({ LOGIN_LOCK_SECONDS: bad })).toThrow(/LOGIN_LOCK_SECONDS/);
    }
  });
});

describe("nhật ký đăng nhập", () => {
  async function story(t: Tenant): Promise<{ token: string; events: Line[] }> {
    raw.length = 0;
    const token = await loginAs(base, t);
    for (let i = 0; i < 4; i++) await attempt(base, t.email);
    await leave(token);
    await leave(token);
    return { token, events: lines() };
  }

  it("ghi thành công, thất bại, khoá và đăng xuất; không có email, mật khẩu hay token", async () => {
    const t = await seedTenant(owner, "audit");
    const { token, events } = await story(t);
    expect(events.map((e) => [e.event, e.outcome, e.reason ?? null])).toEqual([
      ["auth.login", "success", null],
      ["auth.login", "denied", "invalid_credentials"],
      ["auth.login", "denied", "invalid_credentials"],
      ["auth.login", "denied", "invalid_credentials"],
      ["auth.lockout", "denied", null],
      ["auth.login", "denied", "locked"],
      ["auth.logout", "success", null], // lần gọi lại không huỷ phiên nào nên không ghi
    ]);
    expect(events.map((e) => e.actor ?? null)).toEqual([t.userId, null, null, null, null, null, t.userId]);
    expect(new Set(events.slice(0, 6).map((e) => e.account_ref)).size).toBe(1);
    for (const e of events) {
      expect(e.timestamp).toMatch(/^\d{4}-\d{2}-\d{2}T[\d:.]+Z$/);
      expect(e.source_ip).toMatch(/127\.0\.0\.1$/);
    }
    expect(new Set(events.map((e) => e.request_id)).size).toBe(6); // hai dòng của lần thử gây khoá chung một request
    const tokenHash = createHash("sha256").update(token).digest("hex");
    for (const secret of [t.email, t.email.split("@")[0] ?? "", t.password, token, tokenHash, "sai"]) {
      expect(raw.join("\n")).not.toContain(secret);
    }
  });

  it("mã tham chiếu cần khoá: băm email không ra, khoá khác cho mã khác", async () => {
    const email = "doan-duoc@example.test";
    const before = await accountRef(db, email);
    expect(before).toMatch(/^[0-9a-f]{64}$/);
    expect(await accountRef(db, email)).toBe(before);
    expect(before).not.toBe(createHash("sha256").update(email).digest("hex"));
    const { key } = await owner.selectFrom("login_ref_key").select("key").executeTakeFirstOrThrow();
    await owner
      .updateTable("login_ref_key")
      .set({ key: Buffer.alloc(32, 7) })
      .execute();
    try {
      expect(await accountRef(db, email)).not.toBe(before);
    } finally {
      await owner.updateTable("login_ref_key").set({ key }).execute();
    }
  });

  it("người gửi không chèn được dòng log hay dữ liệu lạ qua email và user-agent", async () => {
    raw.length = 0;
    const forged = 'x\r\n{"event":"auth.login","outcome":"success"}\u2028@example.test';
    await attempt(base, forged);
    const { hostname, port } = new URL(base);
    await new Promise<void>((ok, bad) => {
      const body = JSON.stringify({ email: "ua@example.test", password: "x" });
      const headers = { "user-agent": 'Mozilla/5.0 lo@example.test","event":"gia Chrome/140.0.0.0' };
      const req = request({ hostname, port, path: "/v1/login", method: "POST", headers }, (res) => {
        res.resume().on("end", ok);
      });
      req.on("error", bad).end(body);
    });
    expect(raw).toHaveLength(2);
    for (const line of raw) expect(line).toMatch(/^[\x20-\x7e]+$/);
    expect(lines().map((e) => e.outcome)).toEqual(["denied", "denied"]);
    expect(lines()[1]?.user_agent).toBe("Mozilla/5.0 Chrome/140.0.0.0");
    expect([clientName(undefined), clientName("a@b.test"), clientName(`${"A".repeat(21)}/1`)]).toEqual([
      null,
      null,
      null,
    ]);
  });

  it("mặc định ghi ra stdout, mỗi sự kiện một dòng", async () => {
    const t = await seedTenant(owner, "stdout");
    const plain = await serve(db);
    const log = vi.spyOn(console, "log").mockImplementation(() => {});
    try {
      await loginAs(plain.base, t);
      expect(log.mock.calls.map(([l]) => (JSON.parse(String(l)) as Line).event)).toEqual(["auth.login"]);
    } finally {
      log.mockRestore();
      await plain.close();
    }
  });
});
