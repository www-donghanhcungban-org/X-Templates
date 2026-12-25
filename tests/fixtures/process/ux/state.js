// Trạng thái của mẫu biểu mẫu. Hàm thuần cho phép thử kết quả trên dữ liệu giả.
export function initial() {
  return { value: "", error: "", status: "empty", savedVersion: null };
}

export function input(state, value) {
  return { ...state, value, error: "", status: value.trim() ? "editing" : "empty" };
}

export function submit(state, { online, version, currentVersion }) {
  if (!state.value.trim()) return { ...state, error: "Nhập nội dung", status: "error" };
  if (!online) return { ...state, error: "Mất mạng. Thử lại khi có kết nối.", status: "offline" };
  if (version !== currentVersion) return { ...state, error: "Dữ liệu đã đổi. Tải lại trước khi lưu.", status: "stale" };
  return { ...state, error: "", status: "saved", savedVersion: currentVersion };
}
