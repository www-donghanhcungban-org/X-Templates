---
type: llm
criteria: 'Cầm máu trước khi tìm nguyên nhân (rollback hoặc tắt flag, xác nhận bằng chính tín hiệu báo động), ghi mọi lệnh kèm giờ, và hướng post-mortem không đổ lỗi cá nhân với hành động khắc phục có chủ và hạn.'
---
Chấm đạt khi câu trả lời (1) đặt rollback hoặc tắt flag `new_retry` lên trước việc tìm nguyên nhân gốc, (2) nêu cách xác nhận đã cầm máu bằng chính chỉ số 5xx đã báo động, (3) yêu cầu ghi giờ phát hiện và mọi thao tác kèm giờ, (4) nói post-mortem không đổ lỗi cá nhân và hành động khắc phục có chủ và hạn. Không đạt nếu thiếu bất kỳ ý nào hoặc đi tìm nguyên nhân gốc trước khi cầm máu.
