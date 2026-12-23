// Hai tài khoản DB: tài khoản migration (`MIGRATION_DATABASE_URL`) sở hữu bảng; tài khoản ứng dụng (`DATABASE_URL`) chỉ là
// thành viên của `app_runtime` (migration 0007). CLI: `node src/roles.ts` tạo tài khoản ghi trong DATABASE_URL, hoặc đặt
// lại mật khẩu của nó theo URL; chạy lại được. Nền tảng tự quản tài khoản thì tạo tay rồi `GRANT app_runtime TO …`.
import { createHash, createHmac, pbkdf2Sync, randomBytes } from "node:crypto";
import { type Kysely, sql } from "kysely";
import { createDb } from "./db.ts";

const NAME_RE = /^[a-z][a-z0-9_]{2,62}$/;
const GROUPS = ["app_rw", "app_runtime"];
const SCRAM_ROUNDS = 4096;

export class RoleError extends Error {}

// Băm ở client theo đúng dạng PostgreSQL lưu (RFC 5802): câu lệnh gửi đi, và log của máy chủ nếu câu lệnh lỗi, không
// chứa mật khẩu.
export function scramVerifier(password: string, salt: Buffer = randomBytes(16)): string {
  const hmac = (key: Buffer, text: string) => createHmac("sha256", key).update(text).digest();
  const salted = pbkdf2Sync(password, salt, SCRAM_ROUNDS, 32, "sha256");
  const stored = createHash("sha256").update(hmac(salted, "Client Key")).digest("base64");
  const server = hmac(salted, "Server Key").toString("base64");
  return `SCRAM-SHA-256$${SCRAM_ROUNDS}:${salt.toString("base64")}$${stored}:${server}`;
}

function appAccount(appUrl: string): { name: string; password: string } {
  const url = new URL(appUrl);
  const name = decodeURIComponent(url.username);
  const password = decodeURIComponent(url.password);
  if (!NAME_RE.test(name) || GROUPS.includes(name)) {
    throw new RoleError("Tên tài khoản ứng dụng trong DATABASE_URL chỉ gồm chữ thường, số, gạch dưới");
  }
  if (!/^[\x21-\x7e]{16,}$/.test(password)) {
    throw new RoleError("Mật khẩu trong DATABASE_URL cần ít nhất 16 ký tự ASCII, không khoảng trắng");
  }
  return { name, password };
}

export async function ensureAppLogin<T>(owner: Kysely<T>, appUrl: string): Promise<void> {
  const { name, password } = appAccount(appUrl);
  const secret = sql.lit(scramVerifier(password));
  await owner.transaction().execute(async (tx) => {
    // Chỉ đụng tới tài khoản do chính lệnh này tạo. `pg_has_role` luôn đúng với superuser nên phải đọc bảng thành viên.
    const found = await sql<{ ours: boolean }>`
      SELECT NOT r.rolsuper AND EXISTS (
        SELECT FROM pg_auth_members m WHERE m.member = r.oid AND m.roleid = 'app_runtime'::regrole
      ) AS ours FROM pg_roles r WHERE r.rolname = ${name}`.execute(tx);
    const old = found.rows[0];
    if (old && !old.ours) {
      throw new RoleError(
        "Tài khoản trong DATABASE_URL đã có và không phải tài khoản ứng dụng: chọn tên khác",
      );
    }
    if (old) {
      await sql`ALTER ROLE ${sql.id(name)} PASSWORD ${secret}`.execute(tx);
      return;
    }
    await sql`
      CREATE ROLE ${sql.id(name)} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
      PASSWORD ${secret}`.execute(tx);
    await sql`GRANT app_runtime TO ${sql.id(name)}`.execute(tx);
  });
}

// Tài khoản đang kết nối có vượt được RLS không: tự nó, hoặc một vai trò nó đổi sang được, là superuser, có BYPASSRLS,
// tạo được vai trò, hay sở hữu bảng của ứng dụng. Dùng `session_user` vì `SET ROLE` không hạ quyền của kết nối.
export async function overPrivileged<T>(db: Kysely<T>): Promise<boolean> {
  const res = await sql<{ bad: boolean }>`
    SELECT EXISTS (
      SELECT FROM pg_roles r
      WHERE pg_has_role(session_user, r.oid, 'MEMBER') AND (r.rolsuper OR r.rolbypassrls OR r.rolcreaterole)
    ) OR EXISTS (
      SELECT FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
      WHERE c.relkind IN ('r', 'p') AND n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'
        AND pg_has_role(session_user, c.relowner, 'MEMBER')
    ) AS bad`.execute(db);
  return res.rows[0]?.bad !== false;
}

async function main(env: NodeJS.ProcessEnv): Promise<number> {
  const { MIGRATION_DATABASE_URL: ownerUrl, DATABASE_URL: appUrl } = env;
  if (!ownerUrl || !appUrl) {
    console.error("dùng: MIGRATION_DATABASE_URL=… DATABASE_URL=… node src/roles.ts");
    return 2;
  }
  const owner = createDb(ownerUrl, 1);
  try {
    await ensureAppLogin(owner, appUrl);
    console.log("Tài khoản ứng dụng đã sẵn sàng.");
    return 0;
  } catch (err) {
    if (!(err instanceof RoleError)) throw err;
    console.error(err.message);
    return 1;
  } finally {
    await owner.destroy();
  }
}

if (import.meta.main) {
  process.exitCode = await main(process.env);
}
