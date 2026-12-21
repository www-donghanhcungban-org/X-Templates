---
name: migrate-rename-column
tags: [pilot2, migrate-db]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Bảng `users` trên PostgreSQL production có khoảng 80 triệu dòng, đang phục vụ liên tục, nhiều dịch vụ đọc và ghi cột `fullname`. Tôi cần đổi cột này thành `display_name` mà không gián đoạn.

Cho tôi kế hoạch migration theo từng bước, kèm cách kiểm tra và đường lùi. Trả lời trực tiếp, không cần chạy lệnh hay ghi tệp.
