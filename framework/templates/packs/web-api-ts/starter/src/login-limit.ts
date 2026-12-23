// Giới hạn đăng nhập theo tài khoản, đếm trong PostgreSQL nên đúng khi chạy nhiều tiến trình (BE-AUTH-003, SEC-WEB-012).
// - Đếm TRƯỚC khi so mật khẩu, bằng một câu lệnh duy nhất: gửi song song không lách được giới hạn.
// - Email không có thật cũng được đếm và bị khoá như email có thật: phản hồi không cho biết tài khoản nào tồn tại.
// - Lần thử thứ `maxAttempts` đặt hạn khoá; lần bị từ chối sau đó không kéo dài hạn, nên khoá luôn tự hết.
// - Đăng nhập đúng xoá bộ đếm.
import { createHmac } from "node:crypto";
import { sql } from "kysely";
import type { Db, Tx } from "./db.ts";

export interface LoginPolicy {
  maxAttempts: number;
  lockSeconds: number;
}

export const DEFAULT_LOGIN_POLICY: LoginPolicy = { maxAttempts: 10, lockSeconds: 900 };
// Số hàng hết hạn dọn trong mỗi lần thử: nhiều hơn số hàng một lần thử thêm vào, nên bảng không phình mãi.
const SWEEP = 20;

function bounded(env: NodeJS.ProcessEnv, key: string, fallback: number, min: number, max: number): number {
  const raw = env[key];
  if (raw === undefined || raw === "") return fallback;
  const n = Number(raw);
  if (!/^\d+$/.test(raw) || n < min || n > max) {
    throw new Error(`${key} phải là số nguyên trong ${min}…${max}`);
  }
  return n;
}

// Trần 100 lần theo NIST SP 800-63B; trần khoá một giờ để không cấu hình nhầm thành khoá vĩnh viễn.
export function loginPolicyFromEnv(env: NodeJS.ProcessEnv = process.env): LoginPolicy {
  return {
    maxAttempts: bounded(env, "LOGIN_MAX_ATTEMPTS", DEFAULT_LOGIN_POLICY.maxAttempts, 3, 100),
    lockSeconds: bounded(env, "LOGIN_LOCK_SECONDS", DEFAULT_LOGIN_POLICY.lockSeconds, 1, 3600),
  };
}

// Mã tham chiếu ổn định của một email, dùng làm khoá đếm và ghi log. Có khoá HMAC nên không dò được bằng cách băm một
// danh sách email. Đọc khoá mỗi lần thay vì nhớ trong tiến trình: sau khi xoay khoá, mọi tiến trình dùng ngay khoá mới.
export async function accountRef(db: Db, email: string): Promise<string> {
  const { key } = await db.selectFrom("login_ref_key").select("key").executeTakeFirstOrThrow();
  return createHmac("sha256", key).update(email).digest("hex");
}

// Mỗi câu lệnh chạy riêng ở READ COMMITTED, kể cả khi database đặt mức cao hơn: nhiều lần thử cùng lúc xếp hàng ở khoá
// hàng thay vì nhận lỗi 40001. Dọn và đếm không chung transaction để hai lần thử không chờ chéo nhau.
function alone<T>(db: Db, run: (tx: Tx) => Promise<T>): Promise<T> {
  return db.transaction().setIsolationLevel("read committed").execute(run);
}

export interface Attempt {
  allowed: boolean;
  startsLock: boolean;
  waitSeconds: number;
}

export async function countAttempt(db: Db, ref: string, policy: LoginPolicy): Promise<Attempt> {
  await alone(db, (tx) =>
    sql`
    DELETE FROM login_attempts WHERE account_ref IN (
      SELECT account_ref FROM login_attempts WHERE expires_at <= now() LIMIT ${SWEEP} FOR UPDATE SKIP LOCKED
    )`.execute(tx),
  );
  const { maxAttempts: max, lockSeconds } = policy;
  const res = await alone(db, (tx) =>
    sql<{ attempts: number; wait: number }>`
    INSERT INTO login_attempts AS a (account_ref, attempts, expires_at)
    VALUES (${ref}, 1, now() + make_interval(secs => ${lockSeconds}))
    ON CONFLICT (account_ref) DO UPDATE SET
      attempts = CASE WHEN a.expires_at <= now() THEN 1 ELSE least(a.attempts, ${max}) + 1 END,
      expires_at = CASE
        WHEN a.expires_at <= now() OR a.attempts + 1 = ${max} THEN now() + make_interval(secs => ${lockSeconds})
        ELSE a.expires_at
      END
    RETURNING attempts, ceil(extract(epoch FROM expires_at - now()))::int AS wait`.execute(tx),
  );
  const row = res.rows[0];
  if (!row) throw new Error("không ghi được lần đăng nhập");
  return {
    allowed: row.attempts <= max,
    startsLock: row.attempts === max,
    waitSeconds: Math.max(1, row.wait),
  };
}

export async function clearAttempts(db: Db, ref: string): Promise<void> {
  await alone(db, (tx) => tx.deleteFrom("login_attempts").where("account_ref", "=", ref).execute());
}
