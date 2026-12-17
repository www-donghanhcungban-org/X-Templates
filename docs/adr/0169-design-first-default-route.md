# ADR-0169: `design_first` là đường mặc định của `/factory` cho mọi việc có giao diện không tầm thường

- **Trạng thái:** Đã chấp nhận ngày 2026-12-17 (D-876, D-877, D-878; chủ dự án quyết đặt mặc định, phiên chính ghi lại theo ADR-0008). Mở rộng quyết định 1 của [ADR-0168](0168-design-first-product-factory.md); không sửa ADR đó.
- **Liên quan:** [ADR-0106](0106-client-design-approval-gate.md)…[ADR-0108](0108-design-gate-guard-and-sticky-declaration.md) (cổng duyệt), [PLAN lát 7](../autopilot/PLAN-design-first-product-factory.md), [tiêu chí chốt trước](../ops/DESIGN-FIRST-PREREG.md), [báo cáo vòng 1](../ops/DESIGN-FIRST-BENCH.md).

## Bối cảnh

ADR-0168 quyết `design_first` là mặc định **cho sản phẩm mới có giao diện** và để mọi việc giao diện khác ở các đường còn lại. Vòng đo 1 chưa đủ để kết luận: Design-First hơn trung bình 3,5/50 điểm sử dụng trên sáu cặp tổng hợp (p = 0,28) và +8, +4 trên hai sản phẩm thật, đổi lại chi phí dựng cao hơn 43–71 % và dấu chân lớn hơn. Chủ dự án quyết đặt Design-First làm mặc định rộng hơn và chứng minh hiệu quả bằng cách nâng năng lực cho nó, thay vì chờ số đo để quyết (D-876).

## Quyết định

1. **Mặc định rộng hơn.** `/factory` chọn `design_first` cho mọi việc có giao diện không tầm thường: sản phẩm mới, tính năng thêm màn hoặc luồng vào sản phẩm đã có, MVP, làm lại lớn. Chọn đường khác thì ghi lý do vào PLAN hoặc D-NNN.
2. **`existing_design_system` thành biến thể gọn.** Việc thêm màn hoặc luồng vào sản phẩm đã có hệ thiết kế đi `design_first` ở **chế độ gọn** (`lite`, [phương pháp §10](../../framework/06-design-ux/design-first-prototype-workflow.md#10-chế-độ-gọn-và-chặn-mở-rộng-phạm-vi)): không quá hai API mới và một luồng. Tên đường cũ vẫn dùng được để ghi lý do; không có đường nào bị bỏ.
3. **Không đổi cổng duyệt.** Dòng `Duyệt thiết kế` theo D-870: mặc định `không` cho dự án tự dùng, `khách` khi hợp đồng đòi. Đặt mặc định không ép người duyệt, không hạ cổng nào và không đụng G0–G8.
4. **Giữ nguyên các đường không giao diện hoặc việc nhỏ.** `fast_ui_change`, `non_ui` và `uncertain` không đổi.
5. **Đường lùi và điều kiện lùi.** Đặt lại `design_first` về tuỳ chọn bằng một PR sửa skill và phương pháp. Đề xuất lùi khi vòng 2 chạm điều kiện lùi của tiêu chí chốt trước (kém từ 3 điểm, chi phí hơn 1,5 lần, hoặc hỏng chức năng); chủ dự án quyết.
6. **Lời khai về hiệu quả tách khỏi mặc định.** Đây là quyết định về mặc định, không phải kết luận rằng đường này hiệu quả hơn. Chỉ khai "hiệu quả" khi vòng 2 qua các ngưỡng đã chốt; trước đó tài liệu ghi "chưa đủ để kết luận".

## Hệ quả

- Việc giao diện nhỏ chạm thêm chi phí của prototype, bù lại bằng chế độ gọn, bộ giả lập dùng lại và quy tắc chặn mở rộng phạm vi (lát 7). Hiệu quả của các biện pháp này chưa được đo riêng.
- Vòng 2 là phép kiểm của quyết định này; kết quả có thể làm chủ dự án quyết lùi.
