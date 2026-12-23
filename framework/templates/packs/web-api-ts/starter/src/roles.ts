// Hai tài khoản DB: tài khoản migration (`MIGRATION_DATABASE_URL`) sở hữu bảng; tài khoản ứng dụng (`DATABASE_URL`) chỉ là
// thành viên của `app_runtime` (migration 0007). CLI: `node src/roles.ts` tạo tài khoản ghi trong DATABASE_URL, hoặc đặt
// lại mật khẩu của nó theo URL; chạy lại được. Nền tảng tự quản tài khoản thì tạo tay rồi `GRANT app_runtime TO …`.
import { createHash, createHmac, pbkdf2Sync, randomBytes } from "node:crypto";
import { type Kysely, sql } from "kysely";
import { createDb } from "./db.ts";

const NAME_RE = /^[a-z][a-z0-9_]{2,62}$/;
const GROUPS = ["app_rw", "app_runtime"];
const SCRAM_ROUNDS = 4096;
// Ghi chú trên tài khoản (COMMENT ON ROLE) cho biết nó thuộc database nào: vai trò là của cả cụm.
const OWNED_BY = "xt-app-db=";

// Thông báo của lỗi này do mã ở đây viết, không chứa mật khẩu: người gọi in nguyên văn được.
export class RoleError extends Error {
  override name = "RoleError";
}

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

// Vai trò `me` có vượt được hàng rào của ứng dụng không: tự nó, hoặc một vai trò nó là thành viên, là superuser, có
// BYPASSRLS, tạo được vai trò, chép được cả cụm, đọc ghi mọi bảng, chạm tới máy chủ, hay sở hữu database, lược đồ, bảng
// hoặc hàm mà RLS dựa vào. Chủ database cũng là chủ lược đồ `public` (qua pg_database_owner), nên xoá được bảng ở đó.
const HAZARD = sql<boolean>`(
  EXISTS (
    SELECT FROM pg_roles r WHERE pg_has_role(me.oid, r.oid, 'MEMBER') AND (
      r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolreplication OR r.rolname IN (
        'pg_read_all_data', 'pg_write_all_data',
        'pg_execute_server_program', 'pg_read_server_files', 'pg_write_server_files'
      )
    )
  ) OR EXISTS (
    SELECT FROM pg_database d WHERE d.datname = current_database() AND pg_has_role(me.oid, d.datdba, 'MEMBER')
  ) OR EXISTS (
    SELECT FROM pg_namespace n
    WHERE n.nspname IN ('public', 'app') AND pg_has_role(me.oid, n.nspowner, 'MEMBER')
  ) OR EXISTS (
    SELECT FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'app' AND pg_has_role(me.oid, p.proowner, 'MEMBER')
  ) OR EXISTS (
    SELECT FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'p') AND n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'
      AND pg_has_role(me.oid, c.relowner, 'MEMBER')
  )
)`;

// Hai vai trò nhóm và quan hệ giữa chúng là của cả cụm nên bản sao lưu của database không mang theo. Tạo lại phần còn
// thiếu ở đây: trên cụm mới, migration 0001 và 0007 đã ghi là đã áp nên không chạy lại (DB-SEC-002).
export async function ensureGroups<T>(tx: Kysely<T>): Promise<void> {
  await sql`
    DO $$ BEGIN
      IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_rw') THEN CREATE ROLE app_rw NOLOGIN; END IF;
    EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL;
    END $$;
    DO $$ BEGIN
      IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_runtime') THEN
        CREATE ROLE app_runtime NOLOGIN;
      END IF;
    EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL;
    END $$;
    DO $$ BEGIN
      IF NOT EXISTS (
        SELECT FROM pg_auth_members
        WHERE roleid = 'app_rw'::regrole AND member = 'app_runtime'::regrole AND set_option
      ) THEN
        GRANT app_rw TO app_runtime WITH INHERIT FALSE, SET TRUE;
      END IF;
    EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL;
    END $$;
  `.execute(tx);
}

// `pg_restore` bỏ qua câu GRANT cho vai trò chưa có mà vẫn khôi phục xong dữ liệu. Migration ghi là đã áp nên không cấp
// lại: phải dừng ở đây, không báo sẵn sàng. Database trống thì chưa có gì để kiểm.
async function requireGrants<T>(tx: Kysely<T>): Promise<void> {
  const res = await sql<{ ok: boolean }>`
    SELECT has_table_privilege('app_runtime', c.oid, 'SELECT')
      AND coalesce(has_schema_privilege('app_rw', to_regnamespace('app')::oid, 'USAGE'), false) AS ok
    FROM pg_class c WHERE c.oid = to_regclass('public.kysely_migration')`.execute(tx);
  if (res.rows[0]?.ok === false) {
    throw new RoleError(
      "Database đã có bảng nhưng vai trò app_runtime hoặc app_rw chưa có quyền. Còn migration chưa áp thì chạy `node src/migrate.ts up` trước; không còn thì bản khôi phục đã mất quyền, cần khôi phục lại vào một database trống theo mục “Khôi phục sang cụm mới” trong README của gói",
    );
  }
}

// Trả false khi tài khoản mang ghi chú không phải của gói, nên không đánh dấu được nó thuộc database nào.
async function createOrReset<T>(tx: Kysely<T>, name: string, password: string): Promise<boolean> {
  await ensureGroups(tx);
  await requireGrants(tx);
  const secret = sql.lit(scramVerifier(password));
  // Chỉ đụng tới tài khoản ứng dụng. Đọc bảng thành viên vì `pg_has_role` luôn đúng với superuser; bỏ tư cách chỉ có
  // ADMIN vì PostgreSQL 16+ tự gán nó cho tài khoản migration có CREATEROLE khi tài khoản đó tạo `app_runtime`.
  const found = await sql<{ ours: boolean; note: string | null; elsewhere: string | null }>`
    SELECT me.rolname <> session_user AND NOT ${HAZARD} AND EXISTS (
      SELECT FROM pg_auth_members m
      WHERE m.member = me.oid AND m.roleid = 'app_runtime'::regrole AND (m.inherit_option OR m.set_option)
    ) AS ours, shobj_description(me.oid, 'pg_authid') AS note, (
      SELECT d.datname FROM pg_database d
      WHERE d.datname <> current_database() AND shobj_description(me.oid, 'pg_authid') = ${OWNED_BY} || d.datname
    ) AS elsewhere FROM pg_roles me WHERE me.rolname = ${name}`.execute(tx);
  const old = found.rows[0];
  if (old && !old.ours) {
    throw new RoleError(
      "Tài khoản trong DATABASE_URL đã có và không phải tài khoản riêng của ứng dụng: chọn tên khác",
    );
  }
  // Database kia (ví dụ production cùng cụm với staging) sẽ mất kết nối nếu mật khẩu bị đổi ở đây.
  if (old?.elsewhere) {
    throw new RoleError(
      `Tài khoản trong DATABASE_URL đang thuộc database ${old.elsewhere} trên cùng cụm: mỗi database cần tài khoản riêng, chọn tên khác`,
    );
  }
  if (old) {
    await sql`ALTER ROLE ${sql.id(name)} PASSWORD ${secret}`.execute(tx);
  } else {
    await sql`
      CREATE ROLE ${sql.id(name)} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
      PASSWORD ${secret}`.execute(tx);
    await sql`GRANT app_runtime TO ${sql.id(name)}`.execute(tx);
  }
  if (old?.note && !old.note.startsWith(OWNED_BY)) return false; // ghi chú của người khác thì giữ nguyên
  const here = await sql<{ db: string }>`SELECT current_database() AS db`.execute(tx);
  await sql`COMMENT ON ROLE ${sql.id(name)} IS ${sql.lit(OWNED_BY + here.rows[0]?.db)}`.execute(tx);
  return true;
}

export async function ensureAppLogin<T>(owner: Kysely<T>, appUrl: string): Promise<void> {
  const { name, password } = appAccount(appUrl);
  try {
    const marked = await owner.transaction().execute((tx) => createOrReset(tx, name, password));
    if (!marked) {
      console.warn(
        `Cảnh báo: tài khoản ${name} đã có ghi chú khác nên gói không ghi được nó thuộc database nào; chạy lệnh này cho database khác trên cùng cụm vẫn đổi được mật khẩu của nó (xem “Giới hạn đã biết” trong README của gói)`,
      );
    }
  } catch (err) {
    if ((err as { code?: unknown }).code !== "42501") throw err;
    throw new RoleError(
      "Tài khoản ở MIGRATION_DATABASE_URL không đủ quyền tạo vai trò: nhờ quản trị chạy các lệnh ở mục “Quyền của tài khoản migration” trong README của gói",
    );
  }
}

// Tài khoản đang kết nối có vượt được hàng rào không. Dùng `session_user` vì `SET ROLE` không hạ quyền của kết nối.
export async function overPrivileged<T>(db: Kysely<T>): Promise<boolean> {
  const res = await sql<{ bad: boolean }>`
    SELECT ${HAZARD} AS bad FROM pg_roles me WHERE me.rolname = session_user`.execute(db);
  return res.rows[0]?.bad !== false;
}

// `withTenant` cần đổi sang được `app_rw`; vai trò chưa có thì câu lệnh ném lỗi.
export async function canEnterTenant<T>(db: Kysely<T>): Promise<boolean> {
  const res = await sql<{ ok: boolean }>`SELECT pg_has_role(session_user, 'app_rw', 'SET') AS ok`.execute(db);
  return res.rows[0]?.ok === true;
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
