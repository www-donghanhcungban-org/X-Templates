# ADR-0168: Design-First — prototype giao diện và duyệt thiết kế trước backend; thẻ PLAN `design: yes` và `design: prototype`

- **Trạng thái:** Đã chấp nhận ngày 2026-12-17 (quyết định 1–8; D-865, D-866, D-867, D-868; phiên chính tự duyệt theo ADR-0008, chủ dự án có quyền cuối khi merge PR #1270). Mục [Chưa quyết](#chưa-quyết) còn là đề xuất chờ số đo. Bổ sung quyết định 5 (Khoá) của [ADR-0106](0106-client-design-approval-gate.md).
- **Trạng thái triển khai:** máy khoá (`scripts/xt_design.py`), prototype mẫu của gói `web-api-ts`, phương pháp và mẫu đã có trong PR này; kiểm bằng `tests/test_design_gate.py`, `tests/test_pack_ui.py` và job `pack-acceptance`. **Quyết định 5 đã thực thi** (T-5729, D-868): bộ đọc PLAN báo `after: T-NNN` là liên kết hỏng. Chưa có số đo so sánh với cách làm cũ.
- **Liên quan:** [ADR-0106](0106-client-design-approval-gate.md), [ADR-0107](0107-design-approval-bound-to-evidence-hash.md), [ADR-0108](0108-design-gate-guard-and-sticky-declaration.md) (cổng duyệt thiết kế), [ADR-0075](0075-end-to-end-factory.md) (`/factory`), [ADR-0146](0146-project-specific-ui-ux-catalog.md) (catalog UI/UX); [phương pháp](../../framework/06-design-ux/design-first-prototype-workflow.md); [SPEC](../specs/SPEC-design-first-product-factory.md); [PLAN](../autopilot/PLAN-design-first-product-factory.md); [nghiên cứu](../../research/2026-12-17-design-first-product-factory.md).

## Bối cảnh

`/factory` đưa một ý tưởng tới bản dev bằng các lát dọc UI/API/dữ liệu. Người đặt hàng chỉ thấy giao diện khi backend của lát đã xong, nên phản hồi về bố cục và luồng tới muộn và đắt. Khung đã có đủ năng lực thiết kế (`/ui-design`, `/ui-verify`, catalog ADR-0146) và đã có cổng khách duyệt thiết kế do máy khoá (ADR-0106…0108). Thiếu là một đường nối chúng lại: dựng prototype chạy được trước, cho người duyệt đúng bản đó, rồi mới làm backend.

Đối chiếu cổng hiện có với đường đi này cho thấy ba chỗ hỏng:

1. **Kẹt vòng.** ADR-0106 giữ mọi task `(ui: yes)` tới khi duyệt. Task dựng prototype là task giao diện nên bị giữ; chưa có prototype thì không có gì để trình; chưa trình thì không ai duyệt được.
2. **Backend lọt.** Cổng chỉ giữ task `(ui: yes)`. Task API và dữ liệu không mang thẻ này nên vẫn được giao khi thiết kế chưa duyệt.
3. **Phụ thuộc viết sai khoá bị bỏ qua lặng lẽ.** Máy đọc khoá `sau:`. `(after: T-001)` nằm trong ngoặc nên bị coi là ghi chú, PLAN trông có thứ tự mà thật ra không. Bản đầu của chính PR này mắc lỗi đó ở sáu tài liệu (bảy tệp, tính cả bản gương của skill).

Bản prototype đầu tiên của gói `web-api-ts` còn hai vấn đề: mã giả lập nằm trong `src/` nên vào bản phát hành và bật được bằng `?prototype=1` trên production; test đặt ở thư mục mà `pnpm test` không quét.

## Quyết định

1. **Một đường có tên, không ép cho mọi việc.** `/factory` chọn một trong năm đường (`design_first`, `existing_design_system`, `fast_ui_change`, `non_ui`, `uncertain`) và ghi lý do. `design_first` là mặc định cho sản phẩm mới có giao diện (mở rộng cho mọi việc giao diện không tầm thường bởi [ADR-0169](0169-design-first-default-route.md)). Phương pháp có một nhà: [`design-first-prototype-workflow.md`](../../framework/06-design-ux/design-first-prototype-workflow.md); skill và mẫu chỉ trỏ tới.
2. **Dùng lại cổng ADR-0106…0108.** Không thêm sổ, trạng thái hay lệnh. Sổ `docs/autopilot/DESIGN.json` vẫn có ba trạng thái `none`, `awaiting_approval`, `approved`; chỉ người chạy được `stage approve --design`.
3. **Thẻ `design: yes`** giữ task không phải giao diện nhưng phụ thuộc thiết kế (API, dữ liệu, hạ tầng) cùng cách với `ui: yes`: không vào `loop next`, vào `blocked` của `plan waves`, `loop record` exit 2. Mọi giá trị khác `no` tính là giữ.
4. **Thẻ `design: prototype`** đánh dấu task dựng thứ đem trình. Task này không bị giữ, kể cả khi kèm `ui: yes`. Đây là ngoại lệ duy nhất của ADR-0106 quyết định 5. Hiểu chặt: phải đúng chữ `prototype`; khai lẫn `design: prototype` với `design: yes` thì vẫn giữ (D-865).
5. **`after: T-NNN` là liên kết hỏng.** Bộ đọc PLAN xếp nó cùng nhóm với các lỗi gõ `sau:` và chặn task (fail-closed). `after:` theo sau là chữ thường vẫn là ghi chú hợp lệ (D-866). Phần mã là một biểu thức ở `scripts/xt.py` và chưa nằm trong PR này (D-868): commit chạm tệp đó buộc cổng commit chạy toàn bộ lớp test, vượt hạn 1.200 giây của hook trên máy 4 nhân nơi PR được hoàn thiện. Cho tới khi T-5729 xong, lớp đỡ là: thẻ `design: yes` giữ task backend mà không cần phụ thuộc nào đọc được, và `tests/test_design_gate.py` cấm `after:` trên dòng task của mẫu, phương pháp và PLAN này.
6. **Hợp đồng của prototype** (tám điều ở phương pháp §4): chạy đúng mã giao diện của sản phẩm, giả lập ở biên mạng và bám hợp đồng API có test đối chiếu, chỉ dữ liệu tổng hợp, tự báo mình là prototype, mỗi trạng thái mở được bằng địa chỉ, mã giả lập ngoài bản dựng, server chỉ loopback có kiểm `Host`, chạy được khi chưa có backend.
7. **Bản mẫu ở gói `web-api-ts`** theo đúng hợp đồng đó: thư mục `prototype/` ngoài `src/`, `boot.js` thay `fetch` rồi nạp nguyên `app.js`, `test/prototype.test.ts` đối chiếu `contract/openapi.json`, `tests_e2e/pack_prototype.py` đi hết luồng bằng Chromium (D-867).
8. **Baseline là một tệp bằng chứng.** Mẫu [`DESIGN-BASELINE.md`](../../framework/templates/DESIGN-BASELINE.md) dùng khi thứ đem trình là prototype chạy được; `DESIGN-REVIEW.md` vẫn dùng cho bản vẽ trong công cụ thiết kế. Máy chỉ băm tệp này, nên baseline ghi SHA-256 của manifest ảnh và tệp nguồn.

Không quyết định nào ở đây hạ một cổng bảo mật, quyền riêng tư, tiếp cận, kiểm thử hay phát hành. Duyệt thiết kế không thay kiến trúc, mô hình đe doạ, migration hay cổng G5–G7.

## Phương án đã xét

| Câu hỏi | Phương án bỏ | Vì sao bỏ |
|---|---|---|
| Gỡ kẹt vòng | Bỏ `ui: yes` khỏi task prototype theo quy ước | Không có máy kiểm; người viết PLAN gắn `ui: yes` theo thói quen là kẹt |
| Gỡ kẹt vòng | Cho mọi task `ui: yes` chạy khi sổ chưa có bản trình | Mở toàn bộ task giao diện trước lần trình đầu, trái ADR-0106 |
| Khoá `after:` | Nhận làm bí danh của `sau:` | Hai cách viết cho một khoá; PLAN cũ có `after:` trong ghi chú đổi nghĩa |
| Chỗ đặt giả lập | Nhánh `?prototype=1` trong `app.js` | Mã giả lập vào bản phát hành; bản được duyệt không phải mã sẽ chạy |
| Chỗ đặt giả lập | Server giả trả `/v1` qua mạng | Thêm một tiến trình mà vẫn phải tự giữ khớp hợp đồng |
| Trạng thái duyệt | Bộ trạng thái mới (`rejected`, `superseded`, `changes_requested`) | Trùng ADR-0106 và thêm một chỗ để hai sổ lệch nhau; "yêu cầu sửa" đã biểu diễn được bằng `design-reopen` |
| Tệp bằng chứng | Mỗi bản trình một tệp mới | Máy cố định đường dẫn từ lần trình đầu (ADR-0107); lịch sử đã có ở git và `history` |

## Chưa quyết

Các mục sau là đề xuất trong [PLAN](../autopilot/PLAN-design-first-product-factory.md), chưa có mã và chưa được chấp nhận:

- So bằng máy mã giao diện hiện tại với bản đã duyệt (hiện chỉ có `sources` trong manifest để so tay).
- Receipt riêng cho prototype, tách khỏi receipt triển khai.
- Bộ kiểm tĩnh cho giao diện đại trà. Hiện là phản biện có ngữ cảnh trong [tinh chỉnh thị giác §6](../../framework/06-design-ux/visual-refinement.md#6-phản-biện-giao-diện-generic), không tự đánh trượt.
- Đo có đối chứng trên ít nhất hai loại sản phẩm: thời gian tới prototype, thời gian chờ duyệt, số vòng sửa, lỗi giao diện lọt, chi phí. Chưa có ngân sách.

Chừng nào chưa có số đo, không tài liệu nào của khung được nói đường này nhanh hơn hay cho thiết kế tốt hơn.

## Hệ quả

- Người duyệt thấy giao diện chạy được trước khi backend tồn tại, và bản họ duyệt là đúng mã giao diện sẽ phát hành.
- PLAN của đường `design_first` phải gắn thẻ cho task backend. Task backend quên thẻ thì không bị giữ: máy không đoán task nào là backend.
- Khi T-5729 xong, dự án đích đang có `(after: T-NNN)` trong PLAN sẽ thấy task đó bị chặn sau khi cập nhật khung; sửa thành `sau:`. Trước đó `after:` vẫn bị bỏ qua lặng lẽ như cũ.
- Thêm một vòng chờ người. Trong lúc chờ, agent làm việc không phụ thuộc thiết kế hoặc `loop defer`.
- Giả lập có thể lệch backend ở phần hợp đồng không mô tả (xác thực, giới hạn tần suất, độ trễ thật). Bộ so của starter chỉ kiểm trường bắt buộc và kiểu.

## Đường lùi

Dự án bỏ đường này bằng cách không khai `Duyệt thiết kế: khách` trước khi có sổ: hai thẻ khi đó không có tác dụng. Ở khung: gỡ nhánh `is_prototype` (task prototype bị giữ như `design: yes`, chặt hơn), xoá thư mục `prototype/` của starter; sau T-5729 thì thêm bước trả `PLAN_LINK_LOOSE_RE` về biểu thức cũ. Sổ thiết kế đã ghi không đổi dạng.

## Xác minh

- `python3 -m unittest tests.test_design_gate`: prototype chạy trước khi duyệt, backend chờ; trình lại và đổi tệp bằng chứng thì khoá lại; không khai `khách` thì thẻ không có tác dụng.
- `python3 -m unittest tests.test_design_gate`: dòng task của mẫu, phương pháp và PLAN này không dùng `after:`. Kiểm máy cho quyết định 5 là Gate của T-5729, chưa có.
- `python3 -m unittest tests.test_pack_ui`: mã sản phẩm và bản dựng không chứa mã prototype.
- Trong starter: `pnpm test:prototype`, `python tests_e2e/pack_prototype.py` (job `pack-acceptance`).
