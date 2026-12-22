# ADR-0176: Khôi phục cài đặt và kiểm chứng số liệu

- **Trạng thái:** Đã chấp nhận ngày 22/12/2026 theo D-924.
- Triển khai trong bản sửa của [đợt rà 22/12](../ops/AUDIT-REPORT-2026-12-22.md).

## Bối cảnh và lựa chọn

Giữ nguyên cách suy ra trạng thái cài từ package.json khiến lần thử lại có thể bỏ mất tệp.
Xóa rồi chép lại starter có thể làm mất chỉnh sửa của dự án. Ghi ý định trong manifest trước khi
chép giúp tiếp tục theo quy tắc chỉ bổ sung tệp thiếu. Chỉ cho tiếp tục khi phiên bản và dấu băm gói khớp.

So trần bằng số thực đã cho 14,11 + 17,99 + 17,90 USD thấp hơn 50 USD. Làm tròn từng dòng tới cent
sẽ mất chi phí token nhỏ. Dùng phân số từ chuỗi số, cộng và so trần trước khi đổi sang số hiển thị.
Tiền đã phát sinh sau điểm dừng vẫn phải tính. Không dùng kết quả này để quyết định tiếp tục chạy.

Giữ import trễ giữa bộ chấm và báo cáo vẫn tạo vòng phụ thuộc. Tách retrieval_core để CLI và
báo cáo cùng dùng bộ chấm, giữ nguyên điểm vào dòng lệnh.

## Hệ quả và xác nhận

Người cài phải giữ bộ cài gốc khi cài dở. Dấu băm phục vụ đối chiếu, không chứng thực nhà phát hành.
Lịch sử JSONL cần flock và quyền đọc ghi. Giữ khóa từ lúc đọc các sự kiện đã có đến khi ghi xong.
Ghi thiếu byte phải hoàn tác phần vừa nối và báo lỗi. Các tiến trình ngoài công cụ phải cùng tuân thủ khóa.

Kiểm bằng tests.test_install_pack, tests.test_flow, tests.test_paired_bench, tests.test_retrieval_eval
và scripts/xt_eng/import_graph.py check. Xem lại khi thêm hệ thống tệp không có flock, cho phép đổi
nguồn giữa các lần cài hoặc mở đường thanh toán thật.
