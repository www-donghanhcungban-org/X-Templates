import { spawn } from "node:child_process";
import { createServer } from "node:net";
import { once } from "node:events";
import { setTimeout as delay } from "node:timers/promises";
import { afterEach, describe, expect, it } from "vitest";

const children: ReturnType<typeof spawn>[] = [];

afterEach(async () => {
  for (const child of children.splice(0)) {
    if (child.exitCode !== null || child.signalCode !== null) continue;
    const exited = once(child, "exit");
    child.kill("SIGTERM");
    await exited;
  }
});

async function unusedPort(): Promise<number> {
  const server = createServer();
  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  const address = server.address();
  if (!address || typeof address === "string") throw new Error("Không lấy được cổng thử nghiệm");
  const port = address.port;
  await new Promise<void>((resolve, reject) => server.close((error) => (error ? reject(error) : resolve())));
  return port;
}

describe("frontend-only prototype server", () => {
  it("starts without DATABASE_URL and serves only the local prototype surface", async () => {
    const port = await unusedPort();
    const env = { ...process.env, PORT: String(port) };
    delete env.DATABASE_URL;
    const child = spawn(process.execPath, ["src/prototype-server.ts"], {
      cwd: new URL("../", import.meta.url),
      env,
      stdio: "ignore",
    });
    children.push(child);

    const origin = `http://127.0.0.1:${port}`;
    let health: Response | undefined;
    for (let attempt = 0; attempt < 60; attempt += 1) {
      if (child.exitCode !== null) throw new Error(`Prototype server thoát sớm: ${child.exitCode}`);
      try {
        health = await fetch(`${origin}/healthz`);
        break;
      } catch {
        await delay(50);
      }
    }
    expect(health?.status).toBe(200);
    if (!health) throw new Error("Prototype health endpoint chưa sẵn sàng");
    await expect(health.json()).resolves.toMatchObject({ status: "ok", mode: "prototype", data: "synthetic-local" });

    const page = await fetch(`${origin}/?prototype=1`);
    expect(page.status).toBe(200);
    expect(await page.text()).toContain("Chế độ prototype");
    const adapter = await fetch(`${origin}/prototype.js`);
    expect(adapter.status).toBe(200);
    expect(await adapter.text()).toContain("createPrototypeApi");
    const api = await fetch(`${origin}/v1/notes`);
    expect(api.status).toBe(404);
  }, 15000);
});
