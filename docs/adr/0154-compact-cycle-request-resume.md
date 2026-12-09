# ADR-0154: Trạng thái gọn giữ dấu request mở chu kỳ

- **Trạng thái:** Đề xuất; chờ CI và review trước khi merge.
- **Ngày:** 2026-12-09

## Bối cảnh

[ADR-0153](0153-new-cycle-request-id.md) cho phép `stage new-cycle` nhận request-id và revision nguồn
để retry an toàn trong cùng checkout. `/factory` cần tiếp tục sau ngắt phiên nhưng
`xt_flow.py --compact` chưa trả metadata đã lưu trong sự kiện `init` của chu kỳ hiện tại.
Nếu chỉ dựa vào stage và HEAD, caller có thể sinh ID mới hoặc lấy nhầm ID chu kỳ trước.

## Quyết định

Thêm trường `stage_cycle_request` vào JSON compact schema 1, gồm đúng
`cycle`, `request_id`, `reason`, `expected_revision` từ sự kiện `init` mở **chu kỳ hiện tại**.
Nếu sổ vắng, cycle mở theo định dạng cũ không ghi ID, hoặc được `adopt`, trả `null`.
Dùng duyệt ngược lịch sử đã được `read_stage` xác thực, dừng ở sự kiện mở chu kỳ hiện tại;
không tổng hợp Gate/PR/số đo hoặc gọi remote. Tái đọc toàn sổ trước khi trả ảnh như hiện có,
không thay đổi writer hay schema STAGE, và không dùng metadata làm phép duyệt hoặc consent.

Đồng bộ hai bản `/factory`: thông tin này chỉ phục vụ đối chiếu lần mở chu kỳ đang có.
Mục tiêu sản phẩm mới cần request-id mới sau khi được chốt, không tái dùng ID từ chu kỳ trước.
Không bảo đảm tính nguyên tử liên máy, không tự phát lại lệnh ghi từ snapshot.

## Kiểm chứng và quay lui

Test compact cho sổ vắng, cycle C-001 không có metadata, C-002 mở bằng request-id,
C-002 hoàn tất vẫn nhận cùng metadata, và C-003 mở kiểu cũ không kế thừa C-002.
Giữ `user_step: null` và `remote_authority_verified: false`, đọc chỉ một ảnh, không đổi sổ.
Revert chỉ xóa field và hướng dẫn; dữ liệu STAGE.json giữ nguyên.
