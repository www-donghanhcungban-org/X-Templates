import { createPrototypeApi } from "./prototype.js";

const element = (id) => document.getElementById(id);
const login = element("login-form");
const editor = element("note-form");
const input = element("note-body");
const list = element("notes-list");
const refresh = element("refresh");
const logout = element("logout");
const resetPrototype = element("reset-prototype");
const status = element("status");
const prototypeMode = new URL(location.href).searchParams.get("prototype") === "1";
const prototypeApi = prototypeMode ? createPrototypeApi(window.localStorage) : null;
const dates = new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium", timeStyle: "short" });
const themeColor = getComputedStyle(document.documentElement).getPropertyValue("--surface-page").trim();
document.querySelector("meta[name=theme-color]")?.setAttribute("content", themeColor);
let session = "";

if (prototypeMode) {
  element("prototype-notice").hidden = false;
  resetPrototype.hidden = false;
  element("email").value = "demo@example.test";
  element("email").readOnly = true;
  element("password").value = "prototype-only";
  element("password").required = false;
  element("password").hidden = true;
  document.querySelector('label[for="password"]').hidden = true;
  element("login-title").textContent = "Trải nghiệm bản demo";
  document.querySelector("#login-panel .subtitle").textContent = "Không cần tài khoản thật. Dữ liệu được giả lập ngay trong trình duyệt.";
  login.querySelector('button[type="submit"]').textContent = "Vào bản demo";
}

function report(message, error = false) {
  status.textContent = message;
  status.classList.toggle("error", error);
}

function setSignedIn(signedIn) {
  element("login-panel").hidden = signedIn;
  element("workspace").hidden = !signedIn;
  logout.hidden = !signedIn;
}

function signOut() {
  session = "";
  editor.reset();
  login.reset();
  if (prototypeMode) {
    element("email").value = "demo@example.test";
    element("password").value = "prototype-only";
  }
  list.replaceChildren();
  element("empty").hidden = true;
  setSignedIn(false);
  element("email").focus();
}

async function request(path, body, token = "") {
  if (prototypeApi) return prototypeApi.request(path, body, token);
  const headers = {};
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
      signOut();
      throw new Error("Phiên đã hết hạn. Hãy đăng nhập lại.");
    }
    if (response.status === 401) throw new Error("Email hoặc mật khẩu chưa đúng.");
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
    report(error instanceof TypeError ? "Mất kết nối. Hãy kiểm tra mạng và tải lại." : error.message, true);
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
  perform(prototypeMode ? "Đang mở bản demo…" : "Đang tải ghi chú…", async () => {
    const { token } = await request("/v1/login", {
      email: element("email").value.trim(),
      password: element("password").value,
    });
    session = token;
    element("password").value = "";
    setSignedIn(true);
    input.focus();
    report("Đang tải ghi chú…");
    await loadNotes();
    report(prototypeMode ? "Đang dùng dữ liệu mẫu trong trình duyệt." : "");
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
    const note = await request("/v1/notes", { body }, session);
    list.prepend(entry(note));
    if (list.children.length > 100) list.lastElementChild.remove();
    element("empty").hidden = true;
    if (input.value.trim() === body) input.value = "";
    input.focus();
    report(prototypeMode ? "Đã lưu vào dữ liệu demo của trình duyệt." : "Đã lưu ghi chú.");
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
resetPrototype.addEventListener("click", () => {
  if (!prototypeApi) return;
  prototypeApi.reset();
  signOut();
  report("Đã đặt lại dữ liệu mẫu.");
});
