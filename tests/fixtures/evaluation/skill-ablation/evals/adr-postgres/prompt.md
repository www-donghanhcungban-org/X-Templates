---
name: adr-postgres
tags: [pilot, adr]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Chúng tôi vừa chốt dùng PostgreSQL thay vì MongoDB cho dịch vụ đặt phòng khách sạn. Lý do: đặt phòng cần giao dịch ACID để không bán trùng phòng, cả đội đã quen SQL, và báo cáo doanh thu cần join nhiều bảng. MongoDB hấp dẫn ở chỗ schema linh hoạt khi thêm loại phòng mới.

Soạn bản ghi quyết định kiến trúc để lưu lại quyết định này. Trả toàn bộ nội dung bản ghi ngay trong câu trả lời, không cần ghi tệp.
