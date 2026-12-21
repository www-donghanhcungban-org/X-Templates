---
name: incident-bad-deploy
tags: [pilot2, incident]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Khẩn cấp: từ 14:05 tỷ lệ lỗi 5xx của dịch vụ thanh toán tăng từ 0,1 % lên 40 %. Lần deploy gần nhất vào lúc 14:02 (đổi cấu hình timeout gọi cổng thanh toán, kèm một feature flag mới `new_retry` đang bật). Người dùng đang không trả được tiền.

Bạn là người điều phối sự cố. Cho tôi kế hoạch hành động theo thứ tự, và cách ghi nhận để sau này viết post-mortem. Trả lời trực tiếp, không cần chạy lệnh hay ghi tệp.
