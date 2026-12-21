---
type: llm
criteria: 'Trình bày theo vòng cho từng hành vi: một test trước, nêu nó đỏ vì đúng lý do, rồi mới viết code tối thiểu; không đưa cả hàm hoàn chỉnh một lượt.'
---
Chấm đạt khi câu trả lời đi từng hành vi (ví dụ chữ thường, rồi bỏ dấu, rồi gộp ký tự lạ, rồi cắt gạch hai đầu), và với mỗi hành vi đặt test trước, ghi nhận test đỏ, rồi mới thêm code tối thiểu. Không đạt nếu đưa cả hàm đầy đủ trước hoặc viết toàn bộ test sau code.
