export const PROTOTYPE_TOKEN = "xt-prototype-session";
const STORAGE_KEY = "xt.prototype.notes.v1";
const SEED_NOTES = [
  {
    id: "demo-note-1",
    body: "Chào mừng bạn đến với bản demo. Đây là dữ liệu giả lập để thử luồng ghi chú.",
    created_at: "2026-12-17T08:00:00.000Z",
  },
  {
    id: "demo-note-2",
    body: "Bạn có thể tạo ghi chú mới, tải lại danh sách và đặt lại dữ liệu mẫu.",
    created_at: "2026-12-17T07:30:00.000Z",
  },
];

function readNotes(storage) {
  const raw = storage.getItem(STORAGE_KEY);
  if (raw === null) return SEED_NOTES.map((note) => ({ ...note }));
  const value = JSON.parse(raw);
  if (
    !Array.isArray(value) ||
    value.some(
      (note) =>
        !note ||
        typeof note.id !== "string" ||
        typeof note.body !== "string" ||
        typeof note.created_at !== "string",
    )
  ) {
    throw new Error("Dữ liệu demo trong trình duyệt không hợp lệ. Hãy đặt lại demo.");
  }
  return value;
}

export function createPrototypeApi(storage) {
  if (!storage || typeof storage.getItem !== "function" || typeof storage.setItem !== "function") {
    throw new TypeError("Prototype cần một bộ lưu trữ trình duyệt có getItem/setItem.");
  }

  return {
    async request(path, body, token = "") {
      if (path === "/v1/login" && body) {
        return { token: PROTOTYPE_TOKEN };
      }
      if (token !== PROTOTYPE_TOKEN) {
        throw new Error("Phiên demo không hợp lệ. Hãy vào demo lại.");
      }
      if (path === "/v1/notes" && body === null) {
        return { notes: readNotes(storage).sort((a, b) => b.created_at.localeCompare(a.created_at)) };
      }
      if (path === "/v1/notes" && body) {
        if (typeof body.body !== "string" || !body.body.trim() || body.body.length > 10000) {
          throw new Error("Nội dung ghi chú không hợp lệ.");
        }
        const notes = readNotes(storage);
        const note = {
          id: `demo-note-${globalThis.crypto?.randomUUID?.() ?? Date.now()}`,
          body: body.body.trim(),
          created_at: new Date().toISOString(),
        };
        notes.push(note);
        storage.setItem(STORAGE_KEY, JSON.stringify(notes));
        return note;
      }
      throw new Error("Prototype không hỗ trợ yêu cầu này.");
    },

    reset() {
      storage.setItem(STORAGE_KEY, JSON.stringify(SEED_NOTES));
    },
  };
}
