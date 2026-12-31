# ADR-0211: Tra đính chính từ chỉ mục quyết định

- **Trạng thái:** Đã chấp nhận theo D-1041 ngày 31/12/2026.
- **Triển khai:** Bảng đối chiếu tại `9a706f95`. Kiểm tra liên kết ở `DecisionIndexTest`.

## Bối cảnh

Ngày 31/12/2026, trên `7f8cd24f`, trợ giúp `python3 scripts/xt.py perf compare --help`
không có cờ chọn schema từng được nêu ở ADR-0052. Ma trận chạy Python 3.13 trong
[CI](../../.github/workflows/ci.yml) cũng đã khác ước tính ở ADR-0094.
Người đọc theo số cũ cần biết phần nào đã được thay thế.

## Yếu tố quyết định

Giữ được bằng chứng tại thời điểm ra quyết định, tra được từ số cũ và kiểm được đích liên kết.

## Các phương án

1. Sửa từng bản đã chấp nhận. Dễ đọc tại chỗ nhưng làm mất dấu nội dung đã duyệt.
2. Dùng [chỉ mục quyết định](../design-decisions.md) để dẫn tới phần thay thế.
   Người đọc cần mở thêm chỉ mục khi bắt đầu từ một tệp cũ.

## Quyết định

Chọn phương án 2. Đặt số cũ ở cột đầu, nêu phạm vi thay đổi và dẫn tới quyết định sau.
Khi đính chính một ví dụ CLI hoặc chi phí CI, dẫn tới lệnh hoặc cấu hình đã kiểm và ghi mốc đo.

## Hệ quả và xác nhận

Giữ nguyên ADR lịch sử. Chạy `python3 -m unittest tests.test_readme_released_tag.DecisionIndexTest`
để kiểm các liên kết ngược của DOC-058 và DOC-077, sau đó chạy `python3 scripts/check-links.py`.
Các kiểm tra này xác nhận đường dẫn. Người duy trì vẫn cần đối chiếu ý nghĩa với mã.

## Điều kiện đọc lại

Xem lại khi có một báo cáo tái hiện được về liên kết trỏ đúng tệp nhưng sai phần thay thế,
hoặc khi thay đổi vị trí chỉ mục. Có thể hoàn nguyên bảng và kiểm thử cùng nhau.
