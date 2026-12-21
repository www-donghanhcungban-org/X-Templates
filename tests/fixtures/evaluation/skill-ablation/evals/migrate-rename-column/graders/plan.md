---
type: llm
criteria: 'Không đổi tên trực tiếp một bước: thêm cột mới tương thích code cũ, ghi cả hai, backfill theo lô lũy đẳng, chuyển đọc, xoá cột cũ ở bản phát hành sau; có lock_timeout, đường lùi và kiểm trên bản sao hoặc dữ liệu cỡ thật.'
---
Chấm đạt khi câu trả lời (1) tách thành nhiều bước deploy độc lập thay vì một lệnh ALTER RENAME, (2) có bước backfill theo lô có giới hạn, chạy lại được, tách khỏi migration cấu trúc, (3) xoá cột cũ ở bước sau cùng, ở bản phát hành sau, (4) nêu giới hạn khoá (lock_timeout hoặc tương đương) và cách đo trên bản sao, (5) nêu đường lùi cho từng bước. Không đạt nếu thiếu bước backfill hoặc đổi tên một lần.
