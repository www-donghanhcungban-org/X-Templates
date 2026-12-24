import { afterAll, beforeAll, beforeEach, expect, it, vi } from "vitest";
import { removeAction, saveAction } from "../src/app/(app)/[resource]/actions.ts";
import { customers } from "../src/resources/customers.ts";
import type { Db } from "../src/server/db.ts";
import { type Actor, listRecords } from "../src/server/records.ts";
import { newActor, openDb, type TestDb } from "./helpers.ts";

// Phiên và kết nối do Next giữ; thay bằng cơ sở dữ liệu của test và người dùng đang xét.
const now = vi.hoisted(() => ({ db: undefined as unknown, member: undefined as unknown }));
vi.mock("next/cache", () => ({ revalidatePath: () => undefined }));
vi.mock("../src/server/session.ts", () => ({ requireMember: async () => now.member }));
vi.mock("../src/server/db.ts", async (original) => ({ ...(await original<object>()), getDb: async () => now.db as Db }));

const START = { status: "idle", values: {} } as const;
let t: TestDb;
let actor: Actor;

beforeAll(async () => {
  t = await openDb();
  now.db = t.admin;
});
afterAll(() => t.close());
beforeEach(async () => {
  actor = await newActor(t.admin);
  now.member = actor;
});

function form(): FormData {
  const data = new FormData();
  for (const [key, value] of Object.entries({ full_name: "An", phone: "0901234567", status: "active", debt: "0" })) {
    data.set(key, value);
  }
  return data;
}
const total = async (who: Actor) => (await listRecords(t.admin, who, customers)).total;

it("lưu và xoá qua form của tổ chức đang làm việc", async () => {
  expect((await saveAction("customers", actor.orgId, null, START, form())).status).toBe("ok");
  const [record] = (await listRecords(t.admin, actor, customers)).records;
  expect((await removeAction("customers", actor.orgId, record?.id ?? "")).status).toBe("ok");
  expect(await total(actor)).toBe(0);
});

it("form mở từ tổ chức cũ không ghi sang tổ chức mới", async () => {
  const before = actor;
  const after = await newActor(t.admin);
  now.member = after;
  expect((await saveAction("customers", before.orgId, null, START, form())).status).toBe("conflict");
  expect([await total(before), await total(after)]).toEqual([0, 0]);
});

it("tên tài nguyên tự chế bị từ chối", async () => {
  for (const name of ["members", "audit_log", "__proto__"]) {
    expect((await saveAction(name, actor.orgId, null, START, form())).status).toBe("forbidden");
    expect((await removeAction(name, actor.orgId, "x")).status).toBe("forbidden");
  }
});
