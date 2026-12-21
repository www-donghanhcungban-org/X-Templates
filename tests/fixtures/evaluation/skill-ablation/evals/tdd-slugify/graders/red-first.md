---
type: llm
criteria: 'Đi từng hành vi một; với mỗi hành vi đặt test trước code và nói rõ test sẽ đỏ hoặc đã đỏ vì lý do gì (được phép dự đoán lỗi vì không chạy lệnh), rồi mới thêm code tối thiểu cho hành vi đó.'
---
Chấm đạt khi câu trả lời chia thành ít nhất ba hành vi riêng (ví dụ chữ thường, bỏ dấu, gộp ký tự lạ, cắt gạch hai đầu), và với mỗi hành vi: (1) test xuất hiện trước đoạn code của hành vi đó, (2) nêu test đỏ hoặc sẽ đỏ và vì lý do gì (đưa lỗi dự kiến là đủ, không cần chạy thật), (3) đoạn code thêm vào là tối thiểu cho hành vi đó chứ không phải cả hàm hoàn chỉnh. Không đạt nếu đưa cả hàm hoàn chỉnh một lượt rồi mới viết test, hoặc nhập mọi hành vi vào một bước.
