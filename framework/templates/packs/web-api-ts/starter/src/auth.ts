// Mật khẩu: scrypt (node:crypto) với muối ngẫu nhiên; phiên: token ngẫu nhiên 32 byte, DB chỉ lưu sha256 của token.
import { createHash, randomBytes, randomUUID, scrypt as scryptCb, timingSafeEqual } from "node:crypto";
import { promisify } from "node:util";
import { sql } from "kysely";
import type { Db } from "./db.ts";
import { accountRef, clearAttempts, countAttempt, type LoginPolicy } from "./login-limit.ts";

type Cost = { N: number; r: number; p: number; maxmem: number };
const scrypt = promisify(scryptCb) as (pw: string, salt: Buffer, len: number, opts: Cost) => Promise<Buffer>;
const KEY_LEN = 32;
// Tham số ghi trong chuỗi hash (`scrypt$N=…,r=…,p=…$muối$khoá`): tăng cost sau này không phá hash cũ.
// Mặc định N=2^17, r=8, p=1 (OWASP Password Storage Cheat Sheet).
const COST = { N: 2 ** 17, r: 8, p: 1 };
const MAXMEM = 256 * 1024 * 1024;
export const SESSION_HOURS = 12;

export async function hashPassword(password: string): Promise<string> {
  const salt = randomBytes(16);
  const key = await scrypt(password, salt, KEY_LEN, { ...COST, maxmem: MAXMEM });
  const params = `N=${COST.N},r=${COST.r},p=${COST.p}`;
  return `scrypt$${params}$${salt.toString("base64url")}$${key.toString("base64url")}`;
}

function parseCost(params: string): Cost | null {
  const m = /^N=(\d+),r=(\d+),p=(\d+)$/.exec(params);
  if (!m) return null;
  const [N, r, p] = [Number(m[1]), Number(m[2]), Number(m[3])];
  return N >= 2 ** 14 && N <= 2 ** 20 && r >= 1 && r <= 32 && p >= 1 && p <= 16
    ? { N, r, p, maxmem: MAXMEM }
    : null;
}

export async function verifyPassword(password: string, stored: string): Promise<boolean> {
  const [scheme, params, salt, key] = stored.split("$");
  const cost = parseCost(params ?? "");
  if (scheme !== "scrypt" || !cost || !salt || !key) {
    return false;
  }
  const want = Buffer.from(key, "base64url");
  const got = await scrypt(password, Buffer.from(salt, "base64url"), want.length, cost);
  return got.length === want.length && timingSafeEqual(got, want);
}

function tokenHash(token: string): string {
  return createHash("sha256").update(token).digest("hex");
}

export interface Principal {
  userId: string;
  tenantId: string;
}

// Mật khẩu giả để so khi email không tồn tại — thời gian trả lời không lộ email nào có thật.
const DUMMY = `scrypt$N=${COST.N},r=${COST.r},p=${COST.p}$${randomBytes(16).toString("base64url")}$${randomBytes(KEY_LEN).toString("base64url")}`;

export type LoginResult =
  | { outcome: "success"; accountRef: string; userId: string; token: string; draftScope: string }
  | { outcome: "failure"; accountRef: string; lockSeconds: number } // > 0: chính lần thử này làm tài khoản bị khoá
  | { outcome: "locked"; accountRef: string; retryAfterS: number };

export async function login(
  db: Db,
  email: string,
  password: string,
  policy: LoginPolicy,
): Promise<LoginResult> {
  const address = email.trim().toLowerCase();
  const ref = await accountRef(db, address);
  const attempt = await countAttempt(db, ref, policy);
  if (!attempt.allowed) {
    return { outcome: "locked", accountRef: ref, retryAfterS: attempt.waitSeconds };
  }
  const user = await db
    .selectFrom("users")
    .select(["id", "tenant_id", "password_hash"])
    .where("email", "=", address)
    .executeTakeFirst();
  // Chuỗi có nửa cặp thay thế không băm được đúng chuỗi đã gửi (Node đổi thành U+FFFD): không bao giờ khớp (D-898).
  const ok = (await verifyPassword(password, user?.password_hash ?? DUMMY)) && password.isWellFormed();
  if (!user || !ok) {
    return { outcome: "failure", accountRef: ref, lockSeconds: attempt.startsLock ? policy.lockSeconds : 0 };
  }
  await clearAttempts(db, ref);
  // Dọn phiên hết hạn của chính user này (AUD-SEC-532) TRƯỚC khi ghi phiên mới — dọn lỗi thì chưa có phiên mồ côi;
  // bảng không phình theo số lần đăng nhập; user không đăng nhập lại thì dọn bằng `purgeExpiredSessions` theo lịch.
  await db
    .deleteFrom("sessions")
    .where("user_id", "=", user.id)
    .where("expires_at", "<=", sql<Date>`now()`)
    .execute();
  const token = randomBytes(32).toString("base64url");
  await db
    .insertInto("sessions")
    .values({
      token_hash: tokenHash(token),
      user_id: user.id,
      tenant_id: user.tenant_id,
      // Một nguồn giờ (DB) cho cấp hạn, kiểm hạn và dọn: lệch giờ app/DB không làm phiên hết hạn sớm/muộn.
      expires_at: sql<Date>`now() + make_interval(hours => ${SESSION_HOURS})`,
    })
    .execute();
  const draftScope = createHash("sha256").update(`${user.tenant_id}:${user.id}`).digest("hex");
  return { outcome: "success", accountRef: ref, userId: user.id, token, draftScope };
}

// Huỷ đúng phiên của token này; phiên khác của cùng tài khoản giữ nguyên (BE-AUTH-004). Trả id người dùng, hoặc null khi
// phiên không còn (đã đăng xuất, đã dọn).
export async function logout(db: Db, token: string): Promise<string | null> {
  const row = await db
    .deleteFrom("sessions")
    .where("token_hash", "=", tokenHash(token))
    .returning("user_id")
    .executeTakeFirst();
  return row?.user_id ?? null;
}

// Dọn mọi phiên hết hạn (chạy định kỳ, vd cron/worker); trả số phiên đã xoá. Hạn so bằng đồng hồ của DB.
export async function purgeExpiredSessions(db: Db): Promise<number> {
  const res = await db.deleteFrom("sessions").where("expires_at", "<=", sql<Date>`now()`).executeTakeFirst();
  return Number(res.numDeletedRows);
}

export async function authenticate(db: Db, token: string): Promise<Principal | null> {
  const row = await db
    .selectFrom("sessions")
    .select(["user_id", "tenant_id"])
    .where("token_hash", "=", tokenHash(token))
    .where("expires_at", ">", sql<Date>`now()`)
    .executeTakeFirst();
  return row ? { userId: row.user_id, tenantId: row.tenant_id } : null;
}

export async function createUser(db: Db, tenantId: string, email: string, password: string): Promise<string> {
  // Nửa cặp thay thế bị đổi thành U+FFFD trước khi băm: nhiều mật khẩu khác nhau cho cùng một hash (D-898).
  if (!password.isWellFormed()) {
    throw new RangeError("password must be well-formed UTF-16 (no lone surrogates)");
  }
  const id = randomUUID();
  await db
    .insertInto("users")
    .values({
      id,
      tenant_id: tenantId,
      email: email.trim().toLowerCase(),
      password_hash: await hashPassword(password),
    })
    .execute();
  return id;
}
