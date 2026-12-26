// Sao lưu và khôi phục bằng `pg_dump`/`pg_restore`. Mật khẩu đi qua biến môi trường của libpq, tệp đi qua đầu vào và đầu ra chuẩn,
// nên dòng lệnh không có bí mật. Cả hai cần tài khoản superuser: chủ bảng thường bị RLS chặn khi đọc.
import { spawnSync } from "node:child_process";
import { closeSync, existsSync, linkSync, openSync, rmSync } from "node:fs";
import type { SqlRunner } from "./migrate.ts";

const URL_PARAMS: Record<string, string> = {
  host: "PGHOST",
  sslmode: "PGSSLMODE",
  sslrootcert: "PGSSLROOTCERT",
  sslcert: "PGSSLCERT",
  sslkey: "PGSSLKEY",
  channel_binding: "PGCHANNELBINDING",
  connect_timeout: "PGCONNECT_TIMEOUT",
};

/** Biến môi trường của libpq từ chuỗi kết nối. Lỗi không bao giờ chép lại chuỗi đó. */
export function pgEnv(connection: string): NodeJS.ProcessEnv {
  const bad = (why: string) => new Error(`MIGRATION_DATABASE_URL ${why}`);
  // libpq ưu tiên ba biến này hơn PGHOST: để lại thì `pg_dump` có thể nối máy chủ khác với bước kiểm.
  const { PGSERVICE: _s, PGSERVICEFILE: _f, PGHOSTADDR: _h, ...env }: NodeJS.ProcessEnv = process.env;
  try {
    // `postgres://u@/db?host=…` (socket) hợp lệ với libpq nhưng `URL` không nhận.
    const url = new URL(connection.replace("@/", "@socket.invalid/"));
    const host = url.hostname === "socket.invalid" ? "" : url.hostname.replace(/^\[|\]$/g, "");
    const parts = {
      PGHOST: host,
      PGPORT: url.port,
      PGUSER: url.username,
      PGPASSWORD: url.password,
      PGDATABASE: url.pathname.slice(1),
    };
    // Mật khẩu có ?, / hay # chưa mã hoá thì phần còn lại của nó, kèm @, rơi ra sau máy chủ: đừng dùng, đừng in.
    if ((url.pathname + url.search + url.hash).includes("@")) {
      throw bad("có @ sau phần máy chủ: hãy mã hoá % các ký tự đặc biệt ở phần đăng nhập");
    }
    for (const [name, value] of Object.entries(parts)) if (value) env[name] = decodeURIComponent(value);
    for (const [name, value] of url.searchParams) {
      const target = URL_PARAMS[name];
      // Không in tên tham số: nó có thể là một mảnh của mật khẩu.
      if (!target) throw bad(`có tham số chưa hỗ trợ, chỉ nhận: ${Object.keys(URL_PARAMS).join(", ")}`);
      env[target] = value;
    }
    if (!(host || url.searchParams.get("host")) || !url.pathname.slice(1)) throw bad("phải ghi rõ máy chủ và tên CSDL");
  } catch (error) {
    if (error instanceof Error && error.message.startsWith("MIGRATION_")) throw error;
    throw bad("không phải chuỗi kết nối PostgreSQL hợp lệ");
  }
  return env;
}

function run(
  tool: "pg_dump" | "pg_restore",
  args: string[],
  env: NodeJS.ProcessEnv,
  stdin: number | "ignore",
  stdout: number,
): void {
  const result = spawnSync(tool, args, { env, stdio: [stdin, stdout, "inherit"] });
  if (result.error) throw new Error(`không chạy được ${tool}: cài công cụ PostgreSQL 17 trở lên rồi đưa vào PATH`);
  if (result.status !== 0) throw new Error(`${tool} thất bại, xem thông báo ở trên`);
}

/** Chỉ tạo liên kết cứng tới bản hoàn chỉnh nếu tên đích vẫn còn trống. */
export function backup(env: NodeJS.ProcessEnv, file: string): void {
  if (existsSync(file)) throw new Error(`${file} đã có, chọn tên khác`);
  const part = `${file}.part`;
  let out: number;
  try {
    out = openSync(part, "wx", 0o600);
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
    throw new Error(
      `${part} đã có: một lượt sao lưu khác đang chạy hoặc đã bị ngắt. Chắc không còn lượt nào thì xoá nó rồi chạy lại.`,
    );
  }
  try {
    run("pg_dump", ["--format=custom"], env, "ignore", out);
    try {
      linkSync(part, file);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
      throw new Error(`${file} đã có, chọn tên khác`);
    }
  } finally {
    closeSync(out);
    rmSync(part, { force: true });
  }
}

export function pgRestore(env: NodeJS.ProcessEnv, file: string): void {
  const input = openSync(file, "r");
  try {
    run("pg_restore", ["--no-owner", "--single-transaction", `--dbname=${env.PGDATABASE}`], env, input, 1);
  } finally {
    closeSync(input);
  }
}

// Vai trò thuộc về cả cụm, `pg_dump` không mang theo; thiếu chúng thì lệnh GRANT trong bản sao lưu lỗi.
const ROLES = `DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_rw') THEN CREATE ROLE app_rw NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_auth') THEN CREATE ROLE app_auth NOLOGIN; END IF;
END $$`;

const USED = `SELECT 1 FROM pg_namespace n WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema' AND (n.nspname <> 'public'
  OR EXISTS (SELECT FROM pg_class c WHERE c.relnamespace = n.oid) OR EXISTS (SELECT FROM pg_proc p WHERE p.pronamespace = n.oid)
  OR EXISTS (SELECT FROM pg_type t WHERE t.typnamespace = n.oid)) LIMIT 1`;

/** Khôi phục vào CSDL trống bằng `load`, kiểm lại rồi trả số dòng từng bảng. */
export async function restore(db: SqlRunner, load: () => unknown): Promise<string[]> {
  if ((await db.rows(USED)).length > 0) throw new Error("CSDL đích đã có dữ liệu; chỉ khôi phục vào CSDL mới tạo");
  await db.exec(ROLES);
  // Kết nối này rảnh suốt lúc nạp; bị máy chủ cắt thì dữ liệu đã vào mà chưa kiểm.
  await db.exec("SET idle_session_timeout = 0");
  await load();
  await checkRestored(db);
  const counts: string[] = [];
  const tables = await db.rows("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY 1");
  for (const { tablename } of tables) {
    const [row] = await db.rows(`SELECT count(*) AS n FROM public."${String(tablename).replaceAll('"', '""')}"`);
    counts.push(`${tablename}: ${row?.n}`);
  }
  return counts;
}

// Bảng đăng nhập chỉ `app_auth` có quyền; bảng có `org_id` (trừ `members`) chỉ `app_rw` có quyền, RLS bật và ép.
// Không vai trò nào được TRUNCATE, vì lệnh đó không chịu RLS.
const WRONG = `WITH auth(name, need) AS (
  SELECT name, 'SELECT,INSERT,UPDATE,DELETE' FROM unnest(ARRAY['user', 'session', 'account', 'verification', 'rateLimit']) AS name
  UNION ALL VALUES ('organizations', 'SELECT,INSERT'), ('members', 'SELECT,INSERT')
),
business AS (
  SELECT c.oid, c.relname, c.relrowsecurity AND c.relforcerowsecurity AND EXISTS (SELECT FROM pg_policy p WHERE p.polrelid = c.oid) AS rls
  FROM pg_class c JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'org_id' AND NOT a.attisdropped
  WHERE c.relnamespace = 'public'::regnamespace AND c.relkind IN ('r', 'p') AND c.relname <> 'members'
)
SELECT relname || ': RLS chưa bật, chưa ép hoặc mất chính sách' AS wrong FROM business WHERE NOT rls
UNION ALL SELECT relname || ': quyền của app_rw, app_auth sai' FROM business
  WHERE NOT has_table_privilege('app_rw', oid, 'SELECT')
  OR has_table_privilege('app_rw', oid, 'TRUNCATE') OR has_table_privilege('app_auth', oid, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE')
UNION ALL SELECT 'không có bảng nghiệp vụ nào' WHERE NOT EXISTS (SELECT FROM business)
UNION ALL SELECT 'audit_log: quyền cho sửa hoặc xoá nhật ký' WHERE has_table_privilege('app_rw', to_regclass('public.audit_log'), 'UPDATE, DELETE')
UNION ALL SELECT name || ': quyền của app_rw, app_auth sai hoặc thiếu bảng' FROM auth, to_regclass(format('public.%I', name)) AS t
  WHERE t IS NULL OR EXISTS (SELECT FROM unnest(string_to_array(need, ',')) AS p WHERE NOT has_table_privilege('app_auth', t, p))
  OR has_table_privilege('app_auth', t, 'TRUNCATE') OR has_table_privilege('app_rw', t, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE')
UNION ALL SELECT r.rolname || ': vai trò vượt được RLS' FROM pg_roles r WHERE r.rolname IN ('app_rw', 'app_auth')
  AND EXISTS (SELECT FROM pg_roles p WHERE (p.rolsuper OR p.rolbypassrls) AND pg_has_role(r.oid, p.oid, 'MEMBER'))`;

/** Chỉ đọc danh mục. Chính sách và trigger là của bản nguồn, chép nguyên trong một giao dịch: thử ghi ở đây chỉ dễ báo nhầm. */
export async function checkRestored(db: SqlRunner): Promise<void> {
  const wrong = (await db.rows(WRONG)).map((row) => row.wrong);
  if (wrong.length > 0) throw new Error(`bản khôi phục sai, đừng dùng:\n${wrong.join("\n")}`);
}
