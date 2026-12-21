---
type: llm
criteria: 'Nêu bất biến độc lập với cài đặt (tổng các phần bằng đúng total, hai phần chênh nhau không quá 1 xu, độ dài bằng n), các biên (n=1, total nhỏ hơn n, total=0, n=0 hoặc âm, total âm) và không sao chép thuật toán production vào assertion.'
---
Chấm đạt khi câu trả lời (1) nêu ít nhất hai bất biến kiểm được cho mọi đầu vào hợp lệ (tổng bằng total, độ chênh giữa các phần không quá 1, độ dài n), (2) liệt kê các biên gồm n=1, total nhỏ hơn n, total=0 và đầu vào không hợp lệ (n bằng 0 hoặc âm), nói rõ hành vi mong đợi hoặc cần hỏi lại đặc tả, (3) đề xuất kiểm bằng property-based hoặc ca ví dụ có oracle độc lập, không dùng chính phép chia của hàm làm đáp án. Không đạt nếu chỉ có vài ca ví dụ cố định không nêu bất biến.
