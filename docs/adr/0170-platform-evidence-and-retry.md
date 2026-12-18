# ADR-0170: Phục hồi thao tác và bằng chứng theo nền tảng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-18 theo D-884. Bổ sung [ADR-0168](0168-design-first-product-factory.md).

## Bối cảnh

Khi máy chủ đã ghi và phản hồi 201 không đến trình duyệt, hai lần bấm lưu nối tiếp tạo hai hàng.
Khoá nút chỉ bảo vệ lúc đang gửi. Receipt web cần trình duyệt và các bề rộng, không diễn đạt được lần chạy native.

## Quyết định

1. Dùng giao dịch và khoá trong PostgreSQL hiện có thay vì thêm dịch vụ điều phối. Giữ tương thích với
   client cũ. Giới hạn và thứ tự triển khai ở [gói web](../../framework/templates/packs/web-api-ts/README.md).
2. Giữ receipt web v1 nguyên vẹn. Thêm [manifest native riêng](../../framework/templates/ui-gates/README.md)
   cho báo cáo của runner. Chưa có phép đo thật thì để Not tested. Không thêm cổng.
3. Trích mục từ blueprint theo tác vụ, giữ cả mức và đường dẫn gốc. Đo riêng lượng văn bản, chi phí thực tế
   và kết quả qua [benchmark](../ops/PLATFORM-BENCH.md).

## Hệ quả và đường lùi

Thêm một hàng liên kết cho mỗi ghi chú có khoá. Dùng lại receipt cần giữ cả tệp gốc và digest trong baseline.
Khi lùi, ngừng gọi hai công cụ tự chọn, giữ bằng chứng cũ và lùi gói theo README. Không đổi sổ duyệt.
