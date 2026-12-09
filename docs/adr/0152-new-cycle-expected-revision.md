# ADR-0152: Ghim revision khi mở chu kỳ sản phẩm mới

- **Trạng thái:** Triển khai đề xuất, chờ CI/review của PR.
- **Ngày:** 2026-12-09

## Bối cảnh

[ADR-0150](0150-stage-expected-revision.md) và [ADR-0151](0151-approval-expected-revision.md)
cho phép ghim ảnh sổ khi trình, mở lại và duyệt một bản MVP. Tuy nhiên `stage new-cycle` vẫn
chỉ xét trạng thái `completed`: phiên cũ nhìn thấy C-001 có thể gửi lệnh muộn sau khi
một phiên khác đã mở và hoàn thành C-002, làm mở nhầm C-003.

## Quyết định

Thêm cờ **tùy chọn** `--expect-revision` vào `stage new-cycle`, dùng cùng revision của
`stage status --json`. So revision dưới `state.lock` ngay trước `_stage_new_cycle`, qua
hàm `_stage_expected` hiện có. Lệnh từ ảnh cũ trả mã 2 mà không ghi sổ; ảnh mới và
quyền/trạng thái hợp lệ hoạt động như cũ. Không thêm schema, quyền hay thay đổi guard.
Caller cũ không truyền cờ vẫn được hỗ trợ để tương thích; vì thế đây **không** phải khóa
bắt buộc, giao dịch exactly-once hay bằng chứng consent. Không mở thêm dạng lệnh được
guard cấp phép cho agent chỉ nhờ cờ mới.

## Kiểm chứng và quay lui

Test CLI kiểm cờ sai không ghi sổ, cờ đúng mở chu kỳ kế, ảnh C-001 cũ không mở được
C-003 sau khi C-002 đã hoàn tất, và ảnh C-002 hiện tại mở C-003. Test chu kỳ cũ
không truyền cờ tiếp tục chạy. Quay lui bằng revert commit; không di trú dữ liệu.
