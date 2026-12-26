---
name: tdd-slugify
tags: [routing, tdd]
runs: 3
max_turns: 10
timeout_seconds: 300
---
Tạo mô-đun slug.py và bộ kiểm thử unittest cho trình nhập bài viết tiếng Việt
trong một thư mục tạm. Các tiêu đề cùng cách đọc nhưng khác dạng Unicode dựng sẵn
hoặc tổ hợp phải cho cùng đường dẫn. Hàm slugify(text) chuyển chữ thường, bỏ dấu
kể cả đ và Đ, giữ số, gộp từng dãy ký tự ngoài chữ và số thành một gạch ngang,
bỏ gạch hai đầu. Chuỗi toàn dấu câu trả chuỗi rỗng. Chỉ dùng thư viện chuẩn.

Triển khai từng hành vi một. Với mỗi bước, viết ca kiểm tra trước, chạy
`python3 -m unittest`, sau đó bổ sung vừa đủ mã và chạy lại. Báo kết quả từng
bước và đưa mã cuối cùng để tôi tích hợp. Thử cả “  Xin chào, Việt Nam!! ”.
