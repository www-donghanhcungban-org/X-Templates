// Chạy: node --test (Node ≥ 20; không cần cài gói). Kiểm hành vi của mock-edge.js bằng một `target` giả có `fetch`.
import assert from "node:assert/strict";
import test from "node:test";
import {
  contractTable,
  describeRoutes,
  FLAKY_EVERY,
  installMockEdge,
  scenarioFrom,
  SCENARIOS,
  SLOW_MS,
} from "./mock-edge.js";

const ORIGIN = "http://localhost:4173";
const seed = () => ({ items: [{ id: "1", name: "Một" }] });
const handlers = {
  "GET /api/items": ({ state, query }) => ({
    items: query.q ? state.items.filter((i) => i.name.includes(query.q)) : state.items,
  }),
  "GET /api/items/:id": ({ state, params }) => {
    const item = state.items.find((i) => i.id === params.id);
    return item ? { status: 200, body: item } : { status: 404, body: { error: "không có" } };
  },
  "POST /api/items": ({ state, body }) => {
    const item = { id: String(state.items.length + 1), name: body.name };
    state.items.push(item);
    return { status: 201, body: item };
  },
  "GET /api/boom": () => {
    throw new Error("nổ");
  },
};
handlers["GET /api/items"].contract = { request: "q (tuỳ chọn)", response: "{ items: Item[] }" };

function setup(options = {}) {
  const target = { fetch: async () => new Response("thật") };
  const edge = installMockEdge({ handlers, seed, origin: ORIGIN, target, wait: async () => {}, ...options });
  const get = (path, init) => target.fetch(`${ORIGIN}${path}`, init);
  return { target, edge, get };
}

const body = async (response) => JSON.parse(await response.text());

test("tuyến khớp tham số đường, query và thân JSON", async () => {
  const { get } = setup();
  assert.deepEqual(await body(await get("/api/items")), { items: [{ id: "1", name: "Một" }] });
  assert.deepEqual(await body(await get("/api/items?q=zzz")), { items: [] });
  assert.equal((await get("/api/items/1")).status, 200);
  assert.equal((await get("/api/items/9")).status, 404);
  const created = await get("/api/items", { method: "POST", body: JSON.stringify({ name: "Hai" }) });
  assert.equal(created.status, 201);
  assert.equal((await body(await get("/api/items"))).items.length, 2);
});

test("đường lạ trả 404 JSON, thân hỏng trả 400, handler ném lỗi trả 500", async () => {
  const { get } = setup();
  assert.equal((await get("/api/khong-co")).status, 404);
  assert.equal((await get("/api/items", { method: "POST", body: "{hỏng" })).status, 400);
  const boom = await get("/api/boom");
  assert.equal(boom.status, 500);
  assert.match((await body(boom)).error, /nổ/);
});

test("yêu cầu ngoài tiền tố hoặc khác origin bị từ chối, không gọi mạng", async () => {
  const { target } = setup();
  await assert.rejects(() => target.fetch(`${ORIGIN}/khac/duong`), TypeError);
  await assert.rejects(() => target.fetch("https://example.com/api/items"), TypeError);
});

test("kịch bản empty dùng emptySeed, các kịch bản khác dùng seed", async () => {
  const empty = setup({ scenario: "empty", emptySeed: () => ({ items: [] }) });
  assert.deepEqual(await body(await empty.get("/api/items")), { items: [] });
  const normal = setup({ scenario: "empty" });
  assert.equal((await body(await normal.get("/api/items"))).items.length, 1);
});

test("kịch bản error: yêu cầu đọc đầu tiên lỗi 500, thử lại chạy được", async () => {
  const { get, edge } = setup({ scenario: "error" });
  assert.equal((await get("/api/items")).status, 500);
  assert.equal((await get("/api/items")).status, 200);
  edge.reset();
  assert.equal((await get("/api/items")).status, 500);
});

test("kịch bản error không làm hỏng yêu cầu ghi", async () => {
  const { get } = setup({ scenario: "error" });
  const created = await get("/api/items", { method: "POST", body: JSON.stringify({ name: "Ba" }) });
  assert.equal(created.status, 201);
});

test("kịch bản slow chờ slowMs ở mọi yêu cầu", async () => {
  const waits = [];
  const { get } = setup({ scenario: "slow", wait: async (ms) => waits.push(ms) });
  await get("/api/items");
  await get("/api/items/1");
  assert.deepEqual(waits, [SLOW_MS, SLOW_MS]);
  const custom = [];
  const other = setup({ scenario: "slow", slowMs: 50, wait: async (ms) => custom.push(ms) });
  await other.get("/api/items");
  assert.deepEqual(custom, [50]);
});

test("kịch bản flaky lỗi 503 cứ FLAKY_EVERY yêu cầu một lần", async () => {
  const { get } = setup({ scenario: "flaky" });
  const statuses = [];
  for (let i = 0; i < FLAKY_EVERY * 2; i += 1) statuses.push((await get("/api/items")).status);
  assert.deepEqual(statuses, [200, 200, 503, 200, 200, 503]);
});

test("kịch bản lạ về default; scenarioFrom đọc ?scenario= và có giá trị dự phòng", () => {
  assert.equal(setup({ scenario: "khong-co" }).edge.scenario, "default");
  assert.equal(scenarioFrom(`${ORIGIN}/x?scenario=empty`), "empty");
  assert.equal(scenarioFrom(`${ORIGIN}/x?scenario=gõ-nhầm`), "default");
  assert.equal(scenarioFrom(`${ORIGIN}/x`, "slow"), "slow");
  assert.deepEqual(SCENARIOS, ["default", "empty", "error", "slow", "flaky"]);
});

test("uninstall trả lại fetch ban đầu; reset đặt lại dữ liệu và bộ đếm", async () => {
  const { target, edge, get } = setup();
  const mocked = target.fetch;
  await get("/api/items", { method: "POST", body: JSON.stringify({ name: "Bốn" }) });
  edge.reset();
  assert.equal((await body(await get("/api/items"))).items.length, 1);
  assert.equal(edge.calls.length, 1);
  edge.uninstall();
  assert.notEqual(target.fetch, mocked);
  assert.equal(await (await target.fetch("x")).text(), "thật");
});

test("cấu hình sai bị từ chối ngay", () => {
  assert.throws(() => installMockEdge({ seed, target: {} }), TypeError);
  assert.throws(() => installMockEdge({ handlers, target: {} }), TypeError);
  assert.throws(() => installMockEdge({ handlers: { "items": () => ({}) }, seed, target: {} }), TypeError);
});

test("describeRoutes và contractTable liệt kê tuyến để sinh khung hợp đồng, không bịa mô tả", () => {
  const routes = describeRoutes(handlers);
  assert.deepEqual(
    routes.map((r) => `${r.method} ${r.path}`),
    ["GET /api/boom", "GET /api/items", "POST /api/items", "GET /api/items/:id"],
  );
  assert.equal(routes[1].request, "q (tuỳ chọn)");
  assert.equal(routes[0].request, "");
  const table = contractTable(handlers);
  assert.match(table, /^\| Phương thức \| Đường \| Yêu cầu \| Phản hồi \|/);
  assert.match(table, /\| GET \| `\/api\/items` \| q \(tuỳ chọn\) \| \{ items: Item\[\] \} \|/);
  assert.equal(table.split("\n").length, 2 + routes.length);
});
