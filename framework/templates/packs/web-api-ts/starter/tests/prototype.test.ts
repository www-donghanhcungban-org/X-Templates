import { describe, expect, it } from "vitest";
import { createPrototypeApi, PROTOTYPE_TOKEN } from "../src/notes-ui/prototype.js";

class MemoryStorage {
  #values = new Map<string, string>();

  getItem(key: string): string | null {
    return this.#values.get(key) ?? null;
  }

  setItem(key: string, value: string): void {
    this.#values.set(key, value);
  }
}

describe("frontend-only prototype adapter", () => {
  it("serves deterministic synthetic notes without a backend", async () => {
    const api = createPrototypeApi(new MemoryStorage());
    const { token } = await api.request("/v1/login", { email: "demo@example.test" });
    const { notes } = await api.request("/v1/notes", null, token);
    expect(token).toBe(PROTOTYPE_TOKEN);
    expect(notes).toHaveLength(2);
    expect(notes.every((note) => note.id.startsWith("demo-note-"))).toBe(true);
  });

  it("rejects note access without the prototype session", async () => {
    const api = createPrototypeApi(new MemoryStorage());
    await expect(api.request("/v1/notes", null)).rejects.toThrow("Phiên demo không hợp lệ");
  });

  it("persists created notes in the supplied browser storage only", async () => {
    const storage = new MemoryStorage();
    const api = createPrototypeApi(storage);
    const { token } = await api.request("/v1/login", { email: "demo@example.test" });
    const created = await api.request("/v1/notes", { body: "Ghi chú thử nghiệm" }, token);
    const reloaded = createPrototypeApi(storage);
    const { notes } = await reloaded.request("/v1/notes", null, token);
    expect(notes.some((note) => note.id === created.id && note.body === "Ghi chú thử nghiệm")).toBe(true);
  });

  it("rejects empty notes and restores the fixture on reset", async () => {
    const api = createPrototypeApi(new MemoryStorage());
    const { token } = await api.request("/v1/login", { email: "demo@example.test" });
    await expect(api.request("/v1/notes", { body: "  " }, token)).rejects.toThrow("Nội dung ghi chú không hợp lệ");
    api.reset();
    const { notes } = await api.request("/v1/notes", null, token);
    expect(notes).toHaveLength(2);
  });
});
