const element = (id) => document.getElementById(id);
const login = element("login-form");
const editor = element("note-form");
const input = element("note-body");
const list = element("notes-list");
const refresh = element("refresh");
const logout = element("logout");
const status = element("status");
const dates = new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium", timeStyle: "short" });
const themeColor = getComputedStyle(document.documentElement).getPropertyValue("--surface-page").trim();
document.querySelector("meta[name=theme-color]")?.setAttribute("content", themeColor);
let session = "";
let owner = "";
let pending = null;
let draft = null;

function report(message, error = false) {
  status.textContent = message;
  status.classList.toggle("error", error);
}

function setSignedIn(signedIn) {
  element("login-panel").hidden = signedIn;
  element("workspace").hidden = !signedIn;
  logout.hidden = !signedIn;
  // Phản hồi đi cùng biểu mẫu đang dùng, kể cả khi danh sách dài.
  (signedIn ? editor : login).after(status);
}

function signOut(expired = false) {
  draft = expired && owner && input.value ? { owner, value: input.value, pending } : null;
  pending = null;
  owner = "";
  session = "";
  editor.reset();
  login.reset();
  list.replaceChildren();
  element("empty").hidden = true;
  setSignedIn(false);
  element("email").focus();
}

async function request(path, body, token = "", key = "") {
  const headers = {};
  if (key) headers["Idempotency-Key"] = key;
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(path, {
    method: body ? "POST" : "GET",
    headers,
    body: body ? JSON.stringify(body) : undefined,
    credentials: "omit",
    redirect: "error",
  });
  if (!response.ok) {
    if (response.status === 401 && token && session === token) {
      signOut(true);
      throw new Error(
        draft
          ? "Phiên đã hết hạn. Đăng nhập lại cùng tài khoản trong tab này để khôi phục bản nháp."
          : "Phiên đã hết hạn. Hãy đăng nhập lại.",
      );
    }
    if (response.status === 401) throw new Error("Email hoặc mật khẩu chưa đúng.");
    if (response.status === 409) throw new Error("Đang xử lý ghi chú trước. Hãy thử lại sau.");
    if (response.status === 503) throw new Error("Dịch vụ đang bận. Vui lòng thử lại sau.");
    throw new Error("Yêu cầu chưa hoàn tất. Vui lòng thử lại.");
  }
  return response.json();
}

function entry(note) {
  const row = document.createElement("li");
  const time = document.createElement("time");
  time.dateTime = note.created_at;
  time.textContent = dates.format(new Date(note.created_at));
  const content = document.createElement("p");
  content.textContent = note.body;
  row.dataset.id = note.id;
  row.append(time, content);
  return row;
}

async function loadNotes() {
  const { notes } = await request("/v1/notes", null, session);
  list.replaceChildren(...notes.map(entry));
  element("empty").hidden = notes.length !== 0;
}

// Một thao tác tại mỗi thời điểm để lần tải lại cũ không ghi đè ghi chú vừa lưu.
async function perform(message, task) {
  const buttons = document.querySelectorAll("button");
  if (refresh.disabled) return;
  const focused = document.activeElement;
  for (const button of buttons) button.disabled = true;
  report(message);
  try {
    await task();
  } catch (error) {
    report(
      error instanceof TypeError && pending
        ? "Chưa xác nhận được lần lưu. Thử lưu lại cùng nội dung trong tab này hoặc tải lại danh sách để kiểm tra."
        : error instanceof TypeError
          ? "Mất kết nối. Hãy kiểm tra mạng và tải lại."
          : error.message,
      true,
    );
  } finally {
    for (const button of buttons) button.disabled = false;
    if (
      document.activeElement === document.body &&
      focused instanceof HTMLButtonElement &&
      !focused.closest("[hidden]")
    ) {
      focused.focus();
    }
  }
}

login.addEventListener("submit", (event) => {
  event.preventDefault();
  perform("Đang đăng nhập…", async () => {
    const { token, draftScope } = await request("/v1/login", {
      email: element("email").value.trim(),
      password: element("password").value,
    });
    session = token;
    owner = draftScope;
    const restore = owner && draft?.owner === owner;
    if (restore) {
      input.value = draft.value;
      pending = draft.pending;
    }
    draft = null;
    element("password").value = "";
    setSignedIn(true);
    input.focus();
    report("Đang tải ghi chú…");
    await loadNotes();
    report(restore ? "Đã khôi phục bản nháp." : "");
  });
});

editor.addEventListener("submit", (event) => {
  event.preventDefault();
  const body = input.value.trim();
  if (!body) {
    report("Hãy nhập nội dung ghi chú.", true);
    input.focus();
    return;
  }
  perform("Đang lưu ghi chú…", async () => {
    if (pending?.body !== body) pending = { body, key: crypto.randomUUID() };
    const note = await request("/v1/notes", { body }, session, pending.key);
    pending = null;
    const previous = Array.from(list.children).find((row) => row.dataset.id === note.id);
    if (!previous) list.prepend(entry(note));
    if (list.children.length > 100) list.lastElementChild.remove();
    element("empty").hidden = true;
    if (input.value.trim() === body) input.value = "";
    input.focus();
    report("Đã lưu ghi chú.");
  });
});

refresh.addEventListener("click", () =>
  perform("Đang tải ghi chú…", async () => {
    await loadNotes();
    report("Đã tải lại danh sách.");
  }),
);
logout.addEventListener("click", () => {
  signOut();
  report("Đã đăng xuất.");
});
