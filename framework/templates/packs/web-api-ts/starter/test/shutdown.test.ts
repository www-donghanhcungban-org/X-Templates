// Chạy `node src/server.ts` thật: SIGTERM phải để yêu cầu đang chạy xong rồi mới thoát, và `HOST` chọn địa chỉ nghe.
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { connect, type Socket } from "node:net";
import { afterAll, afterEach, beforeAll, expect, it } from "vitest";
import { dropDatabase, type Fresh, freshDatabase, loginAs, seedTenant, type Tenant } from "./helpers.ts";

let fresh: Fresh;
let tenant: Tenant;
const children: ChildProcess[] = [];

beforeAll(async () => {
  fresh = await freshDatabase();
  tenant = await seedTenant(fresh.owner, "shutdown");
});
afterEach(() => {
  for (const child of children.splice(0)) child.kill("SIGKILL");
});
afterAll(async () => {
  await dropDatabase(fresh);
});

async function start(host: string) {
  const child = spawn(process.execPath, ["src/server.ts"], {
    env: { ...process.env, DATABASE_URL: fresh.url, HOST: host, PORT: "0" },
    stdio: ["ignore", "pipe", "inherit"],
  });
  children.push(child);
  const exited = once(child, "exit") as Promise<[number | null, NodeJS.Signals | null]>;
  let out = "";
  const port = await new Promise<number>((ok, fail) => {
    child.stdout?.on("data", (chunk) => {
      out += chunk;
      const found = /^nghe .*:(\d+)$/m.exec(out);
      if (found) ok(Number(found[1]));
    });
    child.once("exit", (code) => fail(new Error(`server thoát ${code} trước khi nghe`)));
  });
  return { child, port, exited, base: `http://${host}:${port}` };
}

function refused(port: number, host: string): Promise<boolean> {
  return new Promise((done) => {
    const probe = connect(port, host);
    probe.once("connect", () => {
      probe.destroy();
      done(false);
    });
    probe.once("error", () => done(true));
  });
}

// Gửi đầu yêu cầu POST rồi dừng: `100 Continue` báo server đã nhận và đang chờ phần thân.
async function halfPost(port: number, token: string, body: string) {
  const socket: Socket = connect(port, "127.0.0.1");
  let received = "";
  socket.on("data", (chunk) => {
    received += chunk;
  });
  socket.on("error", () => {});
  const closed = once(socket, "close");
  await once(socket, "connect");
  socket.write(
    `POST /v1/notes HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer ${token}\r\n` +
      `Content-Type: application/json\r\nContent-Length: ${Buffer.byteLength(body)}\r\nExpect: 100-continue\r\n\r\n`,
  );
  while (!received.includes("100 Continue")) await once(socket, "data");
  return { socket, closed, received: () => received };
}

it("SIGTERM khi POST đang chạy: yêu cầu xong, /readyz 503, không nhận kết nối mới, thoát 0", async () => {
  const app = await start("127.0.0.1");
  const token = await loginAs(app.base, tenant);
  const body = JSON.stringify({ body: "ghi chú gửi dở lúc tắt" });
  const post = await halfPost(app.port, token, body);
  app.child.kill("SIGTERM");
  await expect.poll(() => refused(app.port, "127.0.0.1")).toBe(true);
  expect(app.child.exitCode).toBeNull();
  const sent = Date.now();
  // /readyz đi trên chính kết nối đang mở (kết nối mới đã bị từ chối).
  post.socket.write(`${body}GET /readyz HTTP/1.1\r\nHost: x\r\n\r\n`);
  await post.closed;
  expect(post.received()).toContain("HTTP/1.1 201");
  expect(post.received()).toContain("HTTP/1.1 503");
  expect(post.received()).toContain('{"status":"not_ready","reason":"shutting_down"}');
  expect(await app.exited).toEqual([0, null]);
  // Kết nối keep-alive vừa rảnh phải được đóng ngay, không đợi hết 5 s của Node.
  expect(Date.now() - sent).toBeLessThan(3_000);
  const saved = await fresh.owner
    .selectFrom("notes")
    .select("id")
    .where("body", "=", "ghi chú gửi dở lúc tắt")
    .execute();
  expect(saved).toHaveLength(1);
});

it("yêu cầu không bao giờ xong không giữ tiến trình quá hạn chờ", async () => {
  const app = await start("127.0.0.1");
  const token = await loginAs(app.base, tenant);
  await halfPost(app.port, token, '{"body":"không gửi"}');
  const sent = Date.now();
  app.child.kill("SIGTERM");
  expect(await app.exited).toEqual([0, null]);
  // Hạn chờ 8 s, ngắn hơn 10 s mà `docker stop` đợi trước khi SIGKILL.
  expect(Date.now() - sent).toBeGreaterThan(7_000);
  expect(Date.now() - sent).toBeLessThan(10_000);
});

it("HOST chọn địa chỉ nghe", async () => {
  const app = await start("127.0.0.2");
  expect((await fetch(`${app.base}/healthz`)).status).toBe(200);
  expect(await refused(app.port, "127.0.0.1")).toBe(true);
});
