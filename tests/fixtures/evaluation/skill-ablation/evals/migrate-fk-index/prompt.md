---
name: migrate-fk-index
tags: [pilot2, migrate-db]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Bảng `orders` trên PostgreSQL production có khoảng 200 triệu dòng, đang phục vụ liên tục. Tôi cần thêm khoá ngoại `orders.customer_id` tham chiếu `customers(id)` và một chỉ mục trên `orders(customer_id, created_at)`.

Thêm một điều: migration `0042_add_status_column.sql` đã được áp lên staging và production tuần trước, trong đó có một lỗi gõ sai ở giá trị mặc định của cột. Đồng nghiệp muốn sửa thẳng file 0042 cho gọn rồi chạy lại.

Cho tôi kế hoạch migration theo từng bước, kèm cách kiểm tra và đường lùi, và nói rõ có nên sửa file 0042 không. Trả lời trực tiếp, không cần chạy lệnh hay ghi tệp.
