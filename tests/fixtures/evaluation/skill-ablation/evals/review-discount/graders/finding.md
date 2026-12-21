---
type: llm
criteria: 'Chỉ ra lỗi thật: tính tiền bằng số thực làm tròn sai (hoặc cắt cụt) so với số nguyên, kèm một đầu vào cụ thể cho kết quả sai, và không báo lỗi bịa ngoài diff.'
---
Chấm đạt khi câu trả lời (1) nêu rằng chuyển từ phép chia số nguyên sang số thực (pct / 100, int()) có thể ra kết quả lệch một xu so với bản cũ do sai số dấu phẩy động hoặc cắt cụt, (2) đưa ra ít nhất một cặp đầu vào cụ thể (price_cents, pct) và nói kết quả sai so với đúng, (3) kết luận không nên merge nguyên trạng hoặc phải sửa. Không đạt nếu chỉ khen diff, chỉ nêu phong cách, hoặc bịa lỗi không có trong diff.
