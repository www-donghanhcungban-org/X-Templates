# Hợp đồng dữ liệu giả

`Access.request` nhận phiên, tổ chức, ID và thao tác. Hai tổ chức dùng cùng ID. Phiên cũ trả 401 sau đổi quyền hoặc thu hồi. Vai trò thiếu quyền trả 403, kể cả khi đã có cache. Sau khi có quyền đọc đúng tổ chức, tài nguyên vắng mặt trả 404 và tài nguyên hiện diện trả 200. Ghi qua vai trò editor làm bản đọc kế tiếp phản ánh nội dung mới. Log của mẫu gồm loại và mã kết quả.

`package_allowed` nhận byte gói và phiếu đã được xác minh ở bên ngoài mô hình. Mẫu kiểm danh tính kho, trình dựng và digest khớp byte. Chứng minh chữ ký và danh tính thật cần chạy qua công cụ của pipeline dự án.
