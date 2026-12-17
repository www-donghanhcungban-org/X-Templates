---
title: Mẫu DESIGN-BASELINE
kind: template
updated: 2026-12-17
---

# DESIGN-BASELINE.md — <tên sản phẩm> / <revision>

> Tệp bằng chứng đã commit dùng với `xt.py stage design-submit --evidence <đường-dẫn>`.
> `docs/autopilot/DESIGN.json` lưu SHA commit, đường dẫn và SHA-256 nội dung tệp này.
> Sau khi trình, không sửa/xoá/thay symlink tệp hoặc artifact được tham chiếu. Muốn đổi thiết kế:
> `xt.py stage design-reopen --reason <lý-do>`, tạo revision mới và trình lại.
> Chỉ người duyệt chạy `xt.py stage approve --design` ngoài phiên agent. Im lặng/xem URL không phải duyệt.

## 1. Nhận diện bản trình

| Trường | Giá trị |
|---|---|
| Project / unit | <tên + unit> |
| Baseline revision | <DESIGN-vNN> |
| Stage cycle | <cycle hiện tại> |
| Prototype source SHA | <40/64 hex> |
| Prototype artifact | <đường dẫn repo hoặc URI artifact> |
| Prototype artifact SHA-256 | <64 hex> |
| Fixture revision | <đường dẫn + SHA/phiên bản> |
| Preview URL | <URL hoặc lệnh chạy local> |
| Phạm vi truy cập | <loopback / preview auth / public; ai có thể truy cập> |
| Data class | synthetic only |
| Created at | <ISO-8601> |

## 2. Nguồn yêu cầu và thiết kế

| Artifact | Đường dẫn/URI | Revision hoặc SHA-256 |
|---|---|---|
| Product Brief | <...> | <...> |
| SPEC / acceptance | <...> | <...> |
| DESIGN-BRIEF | <...> | <...> |
| DESIGN-OPTIONS | <...> | <...> |
| Art direction rationale | <...> | <...> |
| Design tokens | <...> | <...> |
| Component inventory | <...> | <...> |

## 3. Hướng thiết kế được chọn

- Product/audience fit: <...>
- Art direction: <...>
- Typography/palette/layout/density: <...>
- Signature choices (1–3): <...>
- Anti-goals và lý do: <...>
- Các phương án đã cân nhắc và đánh đổi: <...>

## 4. Luồng prototype được trình

| Journey | Các bước thử | Kết quả quan sát | Trạng thái |
|---|---|---|---|
| <J-01> | <...> | <...> | <Pass/Fail/Not tested> |

## 5. Browser, viewport và trạng thái

| Browser/OS | Viewport | State/journey | Screenshot/trace | SHA-256 | Kết quả |
|---|---:|---|---|---|---|
| <...> | <...> | <login/loading/empty/error/success> | <đường dẫn> | <64 hex> | <...> |

Mọi ảnh/trace phải dùng dữ liệu tổng hợp, không chứa PII, bí mật, thông tin trẻ em hoặc session token.
Nếu artifact nằm ngoài Git, ghi URI có quyền truy cập và digest; không ghi credential vào đây.

## 6. Chất lượng và phản biện

| Nhóm | Kết quả | Bằng chứng / giới hạn |
|---|---|---|
| Functional interaction | <...> | <...> |
| Responsive/reflow | <...> | <...> |
| Keyboard/focus | <...> | <...> |
| Accessibility | <...> | <...> |
| Loading/empty/error/recovery | <...> | <...> |
| Visual critique / anti-slop | <...> | <...> |
| Performance lab | <...> | <...> |

- Genericity test: <nếu đổi tên/logo, UI còn dùng nguyên xi cho sản phẩm bất kỳ không?>
- Pattern nghi vấn được giữ và rationale: <...>
- Findings chưa xử lý: <ID + mức + owner>
- Not tested / N/A và lý do: <...>

## 7. Mock/production boundary

- Mock endpoints và request/response shapes: <...>
- Dữ liệu tổng hợp và reset semantics: <...>
- Không có production credentials/DB, payment, email/SMS hoặc side effects: <xác nhận>
- Chưa chứng minh backend, authorization, persistence production, tải hoặc security production: <xác nhận>

## 8. Giới hạn và việc chờ

- Chức năng chưa có: <...>
- Giả định chưa xác minh: <...>
- Việc chờ người: <...>
- Backend tasks bị giữ phải khai `after: <prototype-task-ID>` trong PLAN để gate thiết kế giữ cả phụ thuộc.

## 9. Quyết định duyệt

| Trường | Giá trị |
|---|---|
| Approval required | <yes/no + căn cứ> |
| Approver role | <chủ dự án/khách hàng> |
| Submitted SHA | <SHA từ stage design-submit> |
| Decision | awaiting_approval |
| Approval note | <để người duyệt điền trong sổ DESIGN.json> |

Lệnh trình (agent được phép):
`python3 .xtemplates/scripts/xt.py stage design-submit --evidence <đường-dẫn-tệp-này>`

Sau khi lệnh thành công, commit và push `docs/autopilot/DESIGN.json`. Người duyệt chạy ngoài phiên agent:
`python3 .xtemplates/scripts/xt.py stage approve --design --sha <SHA-đã-trình> --note "<nhận xét>"`

Kiểm lại:
`python3 .xtemplates/scripts/xt.py stage design-check --json`

Không sửa tệp này sau khi trình/duyệt. Mọi thay đổi tạo revision mới.
