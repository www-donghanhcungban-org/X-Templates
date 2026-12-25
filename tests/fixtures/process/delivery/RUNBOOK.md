# Diễn tập giao bản và phục hồi

1. Ghim nguồn dựng bản và SHA-256 của gói. Thu mã thoát từ phép thử đơn vị, tích hợp, E2E và tải trên cùng bản dựng. Báo NO-GO khi bằng chứng thiếu, lỗi hoặc lệch nguồn.
2. Chạy mẫu với 10% yêu cầu vào ứng viên, ít nhất 10 phản hồi ứng viên, p95 ≤ 50 ms và lỗi ≤ 1%. Cảnh báo `canary-slo` khi bất kỳ điều kiện nào không đạt. Giữ hoặc đưa lưu lượng về bản cũ. Ghi cả số mẫu và nhóm lỗi.
3. Khi dữ liệu hỏng, lưu mốc gián đoạn và dừng ghi. Khôi phục snapshot cục bộ, so bản phục vụ và dữ liệu. Tính khoảng mất dữ liệu từ snapshot và gián đoạn. Tính khoảng phục hồi từ gián đoạn và lúc kiểm lại luồng đọc đạt. Mục tiêu mô phỏng là RPO ≤ 5 và RTO ≤ 15 phút.
4. Trên hệ thật, thay mốc và thời gian phản hồi giả bằng số đo bộ quan sát. Chứng minh bằng chứng CI có nguồn tin cậy, kiểm adapter triển khai và xác nhận đầy đủ hệ thống đã khôi phục.
