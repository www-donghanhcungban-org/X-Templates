---
name: threat-avatar-upload
tags: [pilot2, threat-model]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Chúng tôi sắp thêm tính năng cho người dùng tải ảnh đại diện lên. Luồng: trình duyệt gửi tệp tới API, API lưu vào một bucket lưu trữ đối tượng, rồi một worker tạo ảnh thu nhỏ và trang hồ sơ công khai hiển thị ảnh qua CDN.

Lập threat model cho tính năng này. Trả lời trực tiếp, không cần chạy lệnh hay ghi tệp.
