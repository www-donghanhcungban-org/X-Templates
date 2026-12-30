# ADR-0210: Xác định bằng chứng kiểm mã khi kho không có check bắt buộc

- **Trạng thái:** Đã chấp nhận ngày 30/12/2026 theo D-1038.
- **Triển khai:** Một phần. Đã xử lý tên ghép trong nhánh sửa HAR-618. Chưa bật danh sách cho phép.
- Phạm vi [SPEC bằng chứng CI](../specs/SPEC-ci-evidence.md), AUD-HAR-618.

## Bối cảnh

Ngày 30/12/2026, hai ca chỉ có `CI / pr-title` hoặc `CI / reusable / CodeQL` xanh
đều trả `merge`. [Phép thử G4](../../research/evidence/ci-evidence-identity-repro.py)
kiểm tên đơn. Dự án còn có thể đặt tên riêng cho job chỉ kiểm tiêu đề.

## Yếu tố quyết định

Một job phụ xanh không đủ để gộp. PR không được tự thay chính sách cho chính nó.
CLI, hàng đợi và steward cần cùng quyết định trên cùng bằng chứng.

## Phương án

1. Giữ danh mục loại trừ. Chi phí nâng cấp thấp, nhưng tên mới cần sửa công cụ từng lần.
2. Đọc danh sách cho phép ở nhánh đích khi không có check bắt buộc.
   Chủ kho cần khai một lần và cập nhật khi đổi tên job. Có thể kiểm bằng dữ liệu giả.

## Quyết định

Chọn phương án 2 để tên mới chưa được xác nhận không tự trở thành bằng chứng kiểm mã.

## Hệ quả

Kho chưa khai có thể phải gộp thủ công sau nâng cấp. Cần công bố cách chuyển đổi
trước bản đổi mặc định. Tên job không tự chứng minh nguồn phát hành hay nội dung job.
Giữ các phép kiểm nguồn, ứng dụng, head và trạng thái đang có.

## Xác nhận

`tests.test_merge.MergeDecisionTest` bảo vệ phần tên ghép. Các ca nghiệm thu còn lại
ở SPEC chưa có hàng rào. Giữ HAR-618 mở đến khi các đường gộp đều qua.

## Điều kiện đọc lại

Xem lại khi có hai nguồn phát check cùng tên trong kho áp dụng hoặc có đường gộp
không đi qua `_merge_eval` mà vẫn có quyền ghi.
