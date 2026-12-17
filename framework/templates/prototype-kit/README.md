---
title: Bộ giả lập biên mạng cho prototype Design-First
kind: template
updated: 2026-12-17
---

# Bộ giả lập biên mạng (prototype-kit)

> Một tệp JavaScript không phụ thuộc gói để dựng prototype Design-First nhanh mà vẫn đúng hợp đồng của phương pháp
> ([§4](../../06-design-ux/design-first-prototype-workflow.md#4-hợp-đồng-của-prototype)): giả lập ở tầng `fetch`,
> **ngoài cây nguồn phát hành**, mã giao diện chạy nguyên văn. Lý do tồn tại: phép đo vòng 1 cho thấy mỗi lần agent tự viết
> lại lớp giả lập (190–255 dòng) và để nó lại trong mã sản phẩm. Gói `web-api-ts` có bản riêng của mẫu này
> (`starter/prototype/`); bộ này dành cho dự án không có gói.

## Gồm gì

| Tệp | Việc |
|---|---|
| `mock-edge.js` | `installMockEdge`, `scenarioFrom`, `describeRoutes`, `contractTable`; năm kịch bản `default`, `empty`, `error`, `slow`, `flaky` |
| `mock-edge.test.mjs` | Test hành vi, chạy bằng `node --test` (Node ≥ 20, không cần cài gói) |

## Dùng

Chép hai tệp vào thư mục `prototype/` **ngoài `src/`** của dự án (không vào bản dựng phát hành), rồi viết hai tệp của riêng
màn đang làm: `handlers.js` (tuyến giả lập) và điểm vào prototype.

```js
// prototype/handlers.js — dữ liệu tổng hợp và tuyến, bám hợp đồng API đang soạn
export const seed = () => ({ items: [{ id: "1", name: "Mục mẫu" }] });
export const emptySeed = () => ({ items: [] });
export const handlers = {
  "GET /api/items": ({ state }) => ({ items: state.items }),
  "POST /api/items": ({ state, body }) => {
    const item = { id: String(state.items.length + 1), name: body.name };
    state.items.push(item);
    return { status: 201, body: item };
  },
};
handlers["GET /api/items"].contract = { request: "—", response: "{ items: Item[] }" };

// prototype/boot.js — nạp trước mã giao diện, rồi nạp điểm vào thật của sản phẩm
import { installMockEdge, scenarioFrom } from "./mock-edge.js";
import { emptySeed, handlers, seed } from "./handlers.js";
installMockEdge({ handlers, seed, emptySeed, scenario: scenarioFrom(location.href) });
await import("/src/main.js"); // điểm vào thật, không sửa
```

- **Mỗi trạng thái cần duyệt có một địa chỉ:** `?scenario=empty`, `?scenario=error`, `?scenario=slow`, `?scenario=flaky`;
  không có tham số là `default`. Kịch bản `error` làm yêu cầu đọc đầu tiên lỗi rồi thử lại chạy được.
- **Khung hợp đồng:** `contractTable(handlers)` in bảng Markdown các tuyến để dán vào `api-contract.md`; mô tả yêu cầu và
  phản hồi lấy từ `handler.contract` nếu có, thiếu thì để trống (không bịa). Hợp đồng vẫn là việc viết tay, bộ này chỉ bỏ
  phần gõ lại danh sách tuyến.
- **Cùng một kịch bản kiểm cho bản giả lập và bản thật:** viết một bài trình duyệt nhận địa chỉ gốc làm tham số
  (`?scenario=…` cho prototype, địa chỉ backend thật cho bước nối), đừng viết hai bộ.
- **Server render (ví dụ Next.js):** `fetch` phía server không bị chặn bởi tệp này. Dùng một server giả riêng nghe ở
  loopback và đổi địa chỉ API qua cấu hình dev, hoặc chặn ở trình duyệt bằng `page.route`. Chưa thử trong khung này.

## Trước khi hợp nhất vào sản phẩm đang chạy

Xoá thư mục `prototype/`, hoặc chỉ bật nó bằng cờ tường minh và tắt ở production, và ghi D-NNN
([§6](../../06-design-ux/design-first-prototype-workflow.md#6-sau-khi-duyệt)). Chạy `node --test` ở thư mục này để kiểm
bộ giả lập còn đúng.

## Không chứng minh

Xác thực, phân quyền, cô lập tenant, độ bền dữ liệu, hiệu năng, bảo mật của bản thật; hành vi của backend khi dữ liệu thật
khác dữ liệu mẫu.
