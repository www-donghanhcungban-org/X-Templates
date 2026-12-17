import { createServer } from "node:http";
import { serveNotesUi } from "./notes-ui.ts";

const port = Number(process.env.PORT ?? 4173);
if (!Number.isSafeInteger(port) || port < 1 || port > 65535) {
  throw new Error("PORT phải là số nguyên trong 1…65535");
}

const server = createServer((req, res) => {
  let pathname: string;
  try {
    pathname = new URL(req.url ?? "/", "http://localhost").pathname;
  } catch {
    res.writeHead(400, { "cache-control": "no-store" }).end();
    return;
  }

  if (req.method === "GET" && pathname === "/healthz") {
    res.writeHead(200, {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
    });
    res.end(JSON.stringify({ status: "ok", mode: "prototype", data: "synthetic-local" }));
    return;
  }
  if (serveNotesUi(req.method, pathname, res)) return;
  res.writeHead(404, {
    "content-type": "text/plain; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
  }).end("Not found");
});

server.listen(port, "127.0.0.1", () => {
  console.log(`Prototype local tại http://127.0.0.1:${port}/?prototype=1 (chỉ dữ liệu giả lập trong trình duyệt)`);
});
