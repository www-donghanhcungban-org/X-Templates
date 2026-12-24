// Hai tài khoản DB: tài khoản migration (`MIGRATION_DATABASE_URL`) sở hữu bảng; tài khoản ứng dụng (`DATABASE_URL`) chỉ là
// thành viên của `app_runtime` (migration 0007). CLI: `node src/roles.ts` tạo tài khoản ghi trong DATABASE_URL, hoặc đặt
// lại mật khẩu của nó theo URL, rồi khoá database chỉ nhận tài khoản của nó; chạy lại được. Nền tảng tự quản tài khoản thì
// làm tay theo README của gói.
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

const ident = (name: string): string => `"${name.replaceAll('"', '""')}"`;

// PUBLIC còn nối được vào database này không, và người chạy lệnh có đổi được quyền đó không.
async function databaseAccess<T>(tx: Kysely<T>, name: string) {
  const res = await sql<{ db: string; open: boolean; mine: boolean; granted: boolean }>`
    SELECT d.datname AS db, pg_has_role(current_user, d.datdba, 'USAGE') AS mine, EXISTS (
      SELECT FROM aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a
      WHERE a.grantee = 0 AND a.privilege_type = 'CONNECT'
    ) AS open, has_database_privilege(${name}::name, d.oid, 'CONNECT') AS granted
    FROM pg_database d WHERE d.datname = current_database()`.execute(tx);
  const row = res.rows[0];
  if (!row) throw new Error("không đọc được quyền của database hiện tại");
  return row;
}

// Tài khoản đăng nhập được mà chỉ nối vào đây nhờ PUBLIC. `ours`: thuộc database này (theo ghi chú), hoặc đang chạy lệnh.
// `busy`: không rõ của ai nhưng đang nối, hoặc được cấp quyền ở đây, tự nó hay qua một vai trò. Quyền có được nhờ `app_rw`,
// `app_runtime` thì không tính: hai vai trò đó là của cả cụm, nên người ngoài có chúng chính là người cần chặn. Tài khoản
// ghi chú thuộc một database khác đang có thì chắc chắn là người ngoài, không vào nhóm nào.
async function publicGuests<T>(tx: Kysely<T>, name: string) {
  const res = await sql<{ name: string; ours: boolean; busy: boolean }>`
    SELECT r.rolname AS name, r.rolname = session_user OR n.note = ${OWNED_BY} || d.datname AS ours, EXISTS (
      SELECT FROM pg_stat_activity s WHERE s.datid = d.oid AND s.usesysid = r.oid
    ) OR EXISTS (
      SELECT FROM pg_roles g
      WHERE g.rolname NOT IN ('app_rw', 'app_runtime') AND (pg_has_role(r.oid, g.oid, 'USAGE') OR pg_has_role(r.oid, g.oid, 'SET')) AND (
        g.rolname ~ '^pg_' OR EXISTS (
          SELECT FROM pg_shdepend x
          WHERE x.dbid = d.oid AND x.refclassid = 'pg_authid'::regclass AND x.refobjid = g.oid
        )
      )
    ) AS busy
    FROM pg_database d, pg_roles r,
      LATERAL (SELECT coalesce(shobj_description(r.oid, 'pg_authid'), '') AS note) n
    WHERE d.datname = current_database() AND r.rolcanlogin AND NOT r.rolsuper AND r.rolname <> ${name}
      AND NOT EXISTS (
        SELECT FROM pg_database o WHERE o.oid <> d.oid AND n.note = ${OWNED_BY} || o.datname
      ) AND NOT EXISTS (
        SELECT FROM aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a
        WHERE a.grantee <> 0 AND a.privilege_type = 'CONNECT' AND pg_has_role(r.oid, a.grantee, 'USAGE')
      )
    ORDER BY 1`.execute(tx);
  const pick = (keep: (g: (typeof res.rows)[number]) => boolean) => res.rows.filter(keep).map((g) => g.name);
  return {
    ours: pick((g) => g.ours),
    busy: pick((g) => !g.ours && g.busy),
    idle: pick((g) => !g.ours && !g.busy),
  };
}

// PostgreSQL mặc định cho mọi tài khoản nối vào mọi database của cụm (quyền CONNECT của PUBLIC), còn `app_runtime` là vai
// trò của cả cụm: để nguyên thì tài khoản ứng dụng của dự án bên cạnh đọc được `users` và tự ghi phiên vào đây. Cấp quyền
// nối riêng cho tài khoản của database này rồi thu hồi của PUBLIC. Không chắc thì không cắt ai: trả lời cảnh báo kèm lệnh.
async function closeToCluster<T>(tx: Kysely<T>, name: string): Promise<string[]> {
  const { db, open, mine, granted } = await databaseAccess(tx, name);
  const allow = (names: string[]) =>
    `GRANT CONNECT ON DATABASE ${ident(db)} TO ${names.map(ident).join(", ")}`;
  const close = `REVOKE CONNECT ON DATABASE ${ident(db)} FROM PUBLIC`;
  if (mine) await sql.raw(allow([name])).execute(tx);
  if (!open) {
    if (mine || granted) return [];
    return [
      `Cảnh báo: tài khoản ${name} chưa nối được vào database ${db}. Nhờ chủ database chạy:\n  ${allow([name])};`,
    ];
  }
  const { ours, busy, idle } = await publicGuests(tx, name);
  const left = (why: string) => [
    `Cảnh báo: mọi tài khoản trên cụm PostgreSQL này vẫn nối được vào database ${db}, vì ${why}. Khoá lại bằng tài khoản chủ database:\n  ${allow([name, ...ours])};\n  ${close};`,
  ];
  const inUse = busy.length
    ? `các tài khoản sau đang dùng database này mà chưa có quyền nối riêng: ${busy.map(ident).join(", ")}. Tài khoản nào cần thì cấp GRANT CONNECT cho nó trước khi khoá`
    : "";
  if (!mine) return left(inUse || "tài khoản migration không phải chủ database");
  if (db === "postgres") return left("đây là database quản trị chung; nên đặt ứng dụng ở database riêng");
  if (inUse) return left(inUse);
  if (ours.length) await sql.raw(allow(ours)).execute(tx);
  await sql.raw(close).execute(tx);
  if ((await databaseAccess(tx, name)).open) {
    return [
      `Cảnh báo: database ${db} vẫn mở cho mọi tài khoản trên cụm vì một tài khoản khác đã cấp CONNECT cho PUBLIC. Thu hồi bằng chính tài khoản đó: ${close};`,
    ];
  }
  if (!idle.length) return [];
  return [
    `Đã khoá database ${db}: các tài khoản sau không còn nối vào được: ${idle.map(ident).join(", ")}. Tài khoản nào cần thì cấp lại bằng GRANT CONNECT ON DATABASE ${ident(db)} TO <tài khoản>.`,
  ];
}

// Trả các dòng cần nói với người chạy.
async function createOrReset<T>(tx: Kysely<T>, name: string, password: string): Promise<string[]> {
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
  const notes = await closeToCluster(tx, name);
  // Ghi chú của người khác thì giữ nguyên, và phải nói ra vì khi đó không đánh dấu được tài khoản thuộc database nào.
  if (old?.note && !old.note.startsWith(OWNED_BY)) {
    return [
      `Cảnh báo: tài khoản ${name} đã có ghi chú khác nên gói không ghi được nó thuộc database nào; chạy lệnh này cho database khác trên cùng cụm vẫn đổi được mật khẩu của nó (xem “Giới hạn đã biết” trong README của gói)`,
      ...notes,
    ];
  }
  const here = await sql<{ db: string }>`SELECT current_database() AS db`.execute(tx);
  await sql`COMMENT ON ROLE ${sql.id(name)} IS ${sql.lit(OWNED_BY + here.rows[0]?.db)}`.execute(tx);
  return notes;
}

export async function ensureAppLogin<T>(owner: Kysely<T>, appUrl: string): Promise<void> {
  const { name, password } = appAccount(appUrl);
  try {
    const notes = await owner.transaction().execute((tx) => createOrReset(tx, name, password));
    for (const note of notes) console.warn(note);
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
