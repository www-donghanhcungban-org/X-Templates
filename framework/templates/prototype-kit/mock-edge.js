// Bộ giả lập biên mạng dùng lại cho prototype Design-First (không phụ thuộc gói, chạy ở trình duyệt và ở Node).
// Giả lập đặt ở tầng `fetch`, nằm ngoài cây nguồn phát hành: mã giao diện chạy nguyên văn, không có nhánh rẽ theo chế độ prototype.
// Chỉ dữ liệu tổng hợp. Không chứng minh xác thực, phân quyền, cô lập tenant hay độ bền dữ liệu của bản thật.
// Hướng dẫn: framework/06-design-ux/design-first-prototype-workflow.md §4 và README của thư mục này.

export const SCENARIOS = ["default", "empty", "error", "slow", "flaky"];
export const SLOW_MS = 1200;
export const FLAKY_EVERY = 3;

const clone = (value) => JSON.parse(JSON.stringify(value));
const json = (status, body) => ({ status, body });

/** Chọn kịch bản từ `?scenario=`; giá trị lạ về `default` để địa chỉ gõ nhầm vẫn mở được màn. */
export function scenarioFrom(href, fallback = "default") {
  const value = new URL(href, "http://prototype.invalid").searchParams.get("scenario");
  return SCENARIOS.includes(value) ? value : fallback;
}

function compile(pattern) {
  const [method, path] = pattern.split(" ");
  if (!method || !path || !path.startsWith("/")) {
    throw new TypeError(`Tuyến "${pattern}" phải có dạng "METHOD /đường".`);
  }
  const names = [];
  const source = path.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/:([A-Za-z_]\w*)/g, (_, name) => {
    names.push(name);
    return "([^/]+)";
  });
  return { method: method.toUpperCase(), regex: new RegExp(`^${source}$`), names, pattern };
}

function match(routes, method, path) {
  for (const route of routes) {
    if (route.method !== method) continue;
    const found = route.regex.exec(path);
    if (found) {
      const params = Object.fromEntries(route.names.map((name, i) => [name, decodeURIComponent(found[i + 1])]));
      return { route, params };
    }
  }
  return null;
}

/**
 * Liệt kê tuyến để sinh khung hợp đồng API: mỗi tuyến một hàng, xếp theo đường rồi phương thức.
 * `contract` của handler (tuỳ chọn) mô tả `request` và `response` bằng chữ; thiếu thì để trống, không bịa.
 */
export function describeRoutes(handlers) {
  return Object.entries(handlers)
    .map(([pattern, handler]) => {
      const { method, path } = { method: pattern.split(" ")[0], path: pattern.split(" ")[1] };
      return { method, path, request: handler.contract?.request ?? "", response: handler.contract?.response ?? "" };
    })
    .sort((a, b) => a.path.localeCompare(b.path) || a.method.localeCompare(b.method));
}

/** Bảng Markdown của `describeRoutes`, để dán vào `api-contract.md`. */
export function contractTable(handlers) {
  const rows = describeRoutes(handlers).map((r) => `| ${r.method} | \`${r.path}\` | ${r.request} | ${r.response} |`);
  return ["| Phương thức | Đường | Yêu cầu | Phản hồi |", "|---|---|---|---|", ...rows].join("\n");
}

/**
 * Cài giả lập lên `target.fetch` (mặc định `globalThis`).
 * - `handlers`: `{"GET /api/items/:id": (ctx) => ({status, body})}`; `ctx` có `params`, `query`, `body`, `state`, `scenario`.
 * - `seed()`: dữ liệu ban đầu (trả mới mỗi lần gọi). `emptySeed()` (tuỳ chọn): dữ liệu của kịch bản `empty`.
 * - Kịch bản: `default`; `empty`; `error` (yêu cầu đọc đầu tiên lỗi 500, lần thử lại chạy được); `slow` (trễ `slowMs`);
 *   `flaky` (cứ `FLAKY_EVERY` yêu cầu lỗi một lần 503).
 * Yêu cầu ngoài `prefix` hoặc khác origin bị từ chối bằng TypeError: prototype không gọi mạng.
 */
export function installMockEdge({
  handlers,
  seed,
  emptySeed,
  scenario = "default",
  prefix = "/api/",
  origin = globalThis.location?.origin ?? "http://localhost",
  target = globalThis,
  slowMs = SLOW_MS,
  wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
}) {
  if (!handlers || typeof handlers !== "object") throw new TypeError("Cần `handlers`.");
  if (typeof seed !== "function") throw new TypeError("`seed` phải là hàm trả dữ liệu ban đầu.");
  const active = SCENARIOS.includes(scenario) ? scenario : "default";
  const routes = Object.entries(handlers).map(([pattern, run]) => ({ ...compile(pattern), run }));
  const original = target.fetch;
  const makeState = () => clone(active === "empty" && typeof emptySeed === "function" ? emptySeed() : seed());
  const edge = { state: makeState(), scenario: active, calls: [], failedOnce: false, count: 0 };

  target.fetch = async (input, init = {}) => {
    const url = new URL(typeof input === "string" ? input : input.url, `${origin}/`);
    if (url.origin !== new URL(origin).origin || !url.pathname.startsWith(prefix)) {
      throw new TypeError("Prototype chỉ giả lập đường dưới tiền tố đã khai trên chính origin này và không gọi mạng.");
    }
    const method = (init.method ?? input.method ?? "GET").toUpperCase();
    edge.count += 1;
    edge.calls.push(`${method} ${url.pathname}`);
    if (active === "slow") await wait(slowMs);
    const result = respond({ method, url, init, routes, edge });
    return new Response(JSON.stringify(result.body), {
      status: result.status,
      headers: { "content-type": "application/json; charset=utf-8" },
    });
  };

  edge.reset = () => {
    edge.state = makeState();
    edge.failedOnce = false;
    edge.count = 0;
    edge.calls.length = 0;
  };
  edge.uninstall = () => {
    target.fetch = original;
  };
  return edge;
}

function respond({ method, url, init, routes, edge }) {
  if (edge.scenario === "error" && method === "GET" && !edge.failedOnce) {
    edge.failedOnce = true;
    return json(500, { error: "Lỗi giả lập (kịch bản error): thử lại sẽ chạy được." });
  }
  if (edge.scenario === "flaky" && edge.count % FLAKY_EVERY === 0) {
    return json(503, { error: "Lỗi chập chờn giả lập (kịch bản flaky)." });
  }
  const found = match(routes, method, url.pathname);
  if (!found) return json(404, { error: `Prototype chưa giả lập ${method} ${url.pathname}.` });
  let body = null;
  if (typeof init.body === "string" && init.body !== "") {
    try {
      body = JSON.parse(init.body);
    } catch {
      return json(400, { error: "Nội dung yêu cầu không phải JSON." });
    }
  }
  try {
    const out = found.route.run({
      params: found.params,
      query: Object.fromEntries(url.searchParams),
      body,
      state: edge.state,
      scenario: edge.scenario,
    });
    return out && typeof out.status === "number" ? out : json(200, out ?? null);
  } catch (error) {
    return json(500, { error: `Giả lập lỗi: ${error instanceof Error ? error.message : String(error)}` });
  }
}
