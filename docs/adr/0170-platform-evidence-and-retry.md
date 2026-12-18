# ADR-0170: Phục hồi thao tác và bằng chứng theo nền tảng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-18 theo D-884; cách xử lý tranh chấp, đường lùi và độ chặt của công cụ theo D-885, D-886, D-887. Bổ sung [ADR-0168](0168-design-first-product-factory.md).
- **Liên quan:** [gói web](../../framework/templates/packs/web-api-ts/README.md) · [manifest native](../../framework/templates/ui-gates/README.md) · [benchmark theo nền tảng](../ops/PLATFORM-BENCH.md) · yêu cầu `ARC-INT-001`, `ARC-INT-002`, `BE-API-008`, `DB-TX-004`, `FE-STATE-003`.

## Bối cảnh

Khi máy chủ đã ghi và phản hồi 201 không đến trình duyệt, hai lần bấm lưu nối tiếp tạo hai hàng.
Khoá nút chỉ bảo vệ lúc đang gửi. Receipt web cần trình duyệt và các bề rộng, không diễn đạt được lần chạy native.

## Yếu tố quyết định

- Một lần bấm lưu chỉ tạo một ghi chú, kể cả khi phản hồi mất, hai yêu cầu chạy cùng lúc hoặc phiên hết hạn giữa chừng.
- Không thêm dịch vụ hay phụ thuộc mà dự án đích phải vận hành. Client cũ còn chạy.
- Bằng chứng native không mượn dạng của receipt web. Chưa đo thì phải nói là chưa đo.
- Không thêm cổng: phần mới là công cụ tự chọn.

## Quyết định

1. Dùng giao dịch và khoá trong PostgreSQL hiện có thay vì thêm dịch vụ điều phối. Giữ tương thích với
   client cũ. Server tra khoá trước, thử advisory lock của giao dịch, tra lại rồi chèn; khoá chính là rào cuối (D-885).
   Hợp đồng, giới hạn và thứ tự triển khai ở [gói web](../../framework/templates/packs/web-api-ts/README.md).
2. Giữ receipt web v1 nguyên vẹn. Thêm [manifest native riêng](../../framework/templates/ui-gates/README.md)
   cho báo cáo của runner. Chưa có phép đo thật thì để Not tested. Không thêm cổng.
3. Trích mục từ blueprint theo tác vụ, giữ cả mức và đường dẫn gốc. Đo riêng lượng văn bản, chi phí thực tế
   và kết quả qua [benchmark](../ops/PLATFORM-BENCH.md).
4. Ba công cụ từ chối đầu vào thiếu hoặc mơ hồ thay vì đọc lỏng, và tách "thiếu mục" khỏi "đầu vào sai" bằng mã thoát (D-887).

## Phương án đã xét

| Câu hỏi | Phương án bỏ | Vì sao bỏ |
|---|---|---|
| Nơi giữ khoá gửi lại | Dịch vụ lưu khoá riêng | Thêm một thành phần phải vận hành; khoá và ghi chú không còn chung một giao dịch |
| Hai yêu cầu cùng khoá | Lấy advisory lock trước rồi mới tra | Lần gửi lại của yêu cầu đã xong nhận 409 oan khi yêu cầu khác còn giữ khoá; trùng khoá chính ở mức cô lập cao hơn thành 500 |
| Hai yêu cầu cùng khoá | Chèn `ON CONFLICT` rồi chờ ở khoá chính | Không trả được 409 mà `BE-API-008` đòi; yêu cầu chờ giữ kết nối của pool |
| Thời hạn lưu khoá | Xoá khoá sau 24 giờ | Ghi chú mẫu bất biến, hàng khoá không nhân đôi nội dung; thêm việc dọn theo lịch khi chưa có nhu cầu. Mở sửa/xoá thì xét lại |
| Bằng chứng native | Mở rộng receipt web v1 | Receipt web gắn với trình duyệt và bề rộng; đổi dạng làm hỏng receipt đã phát hành |
| Bằng chứng native | Cổng mới chặn khi thiếu manifest | Công cụ không chạy runner và `result` là lời khai của người chạy; cổng dựa trên lời khai không chặn được gì thật |
| Ngữ cảnh theo tác vụ | Nạp cả blueprint | Blueprint cỡ M/L vượt một lần đọc của agent; lượng chữ không phải thước đo kết quả nên vẫn đo riêng |
| Lùi ứng dụng qua `0006` | Cho `migrate up` của ảnh cũ bỏ qua migration nó không biết | Nới luật khởi động của mọi dự án đích mà chưa có bài e2e lùi qua ranh migration (D-886) |

## Hệ quả và đường lùi

- Thêm một hàng liên kết cho mỗi ghi chú có khoá, không có thời hạn lưu: lệch có chủ ý so với `ARC-INT-001` và mức 24 giờ của `BE-API-008`, ghi ở README gói.
- Dùng lại receipt cần giữ cả tệp gốc và digest trong baseline. Manifest native là lời khai có băm, không phải kết quả máy tự đo.
- Lùi công cụ: ngừng gọi hai công cụ tự chọn, giữ bằng chứng cũ. Không đổi sổ duyệt.
- Lùi gói web: `0006` chỉ thêm bảng nên mã cũ chạy được trên lược đồ mới, nhưng bản dev chạy `migrate up` lúc khởi động và từ chối DB có migration mà ảnh không biết. Lùi qua `0006` vì vậy là: hạ client, chạy `migrate down` bằng mã mới (mất lịch sử khoá, ghi chú giữ nguyên), rồi mới `deploy rollback`. Hành vi được ghim ở `test/slice.test.ts` của starter; bản dev chưa có lệnh gói bước này.

## Xác nhận

`test/note-requests.test.ts`, `test/contract.test.ts` và hai ca sai cố ý `retry-lookup`, `retry-cross-user` của gói; `tests/test_platform_delivery.py` cho ba công cụ. Bài e2e Docker lùi qua ranh migration chưa có.
