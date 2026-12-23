// `pnpm dev` chạy tệp này trước `node --watch`: thiếu gì thì nói một câu kèm lệnh sửa rồi thoát, không treo chờ sửa tệp.
import { existsSync } from "node:fs";
import { createServer } from "node:net";

async function portProblem(raw: string): Promise<string | null> {
  const port = Number(raw);
  if (!/^[0-9]+$/.test(raw) || port < 1 || port > 65535) return "PORT phải là số nguyên trong 1…65535.";
  const free = await new Promise<boolean>((resolve) => {
    const probe = createServer();
    probe.once("error", () => resolve(false));
    probe.listen(port, "127.0.0.1", () => probe.close(() => resolve(true)));
  });
  if (free) return null;
  const next = port === 65535 ? port - 1 : port + 1;
  return `Cổng ${port} đang bận: dừng tiến trình đang giữ nó hoặc chạy \`PORT=${next} pnpm dev\`.`;
}

// Câu lỗi không chứa URL hay thông báo gốc của trình điều khiển: cả hai có thể mang mật khẩu.
async function databaseProblem(url: string): Promise<string | null> {
  try {
    const { createDb } = await import("../src/db.ts");
    const { pendingMigrations } = await import("../src/migrate.ts");
    const { overPrivileged } = await import("../src/roles.ts");
    const db = createDb(url, 1);
    try {
      if (await overPrivileged(db)) {
        return "DATABASE_URL đang dùng tài khoản quản trị nên RLS không có tác dụng: chuyển URL đó sang MIGRATION_DATABASE_URL, bỏ DATABASE_URL, rồi chạy `pnpm db:dev`.";
      }
      const pending = await pendingMigrations(db);
      if (pending.length === 0) return null;
      return `Cơ sở dữ liệu còn ${pending.length} migration chưa chạy: chạy \`pnpm migrate up\` rồi \`pnpm dev\`.`;
    } finally {
      await db.destroy();
    }
  } catch (err) {
    const code = (err as { code?: unknown }).code;
    const detail = typeof code === "string" ? ` (${code})` : "";
    return `Không kết nối được PostgreSQL${detail}: chạy \`pnpm db:dev\` rồi \`pnpm dev\`.`;
  }
}

async function devProblem(env: NodeJS.ProcessEnv): Promise<string | null> {
  if (!env.DATABASE_URL)
    return "Chưa có DATABASE_URL: chạy `pnpm db:dev` để dựng cơ sở dữ liệu dev rồi `pnpm dev`.";
  return (await portProblem(env.PORT || "3000")) ?? (await databaseProblem(env.DATABASE_URL));
}

// `.env` do `pnpm db:dev` ghi; biến đã có trong môi trường được giữ nguyên.
if (existsSync(".env")) process.loadEnvFile(".env");
const problem = await devProblem(process.env);
if (problem) {
  console.error(problem);
  process.exitCode = 1;
}
