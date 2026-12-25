# Hợp đồng mô phỏng dữ liệu và API

`reserve` nhận tổ chức, người gọi, khóa idempotency và nội dung đã chuẩn hoá. Khi còn một chỗ, chỉ một giao dịch tạo đặt chỗ. Client cũ đọc `reservation_id` và `state` trong phản hồi 201. Phiên bản mới bổ sung `schema_version`. Phát lại cùng khóa và nội dung trả đúng kết quả đã lưu. Đổi nội dung với cùng khóa trả 409, thiếu khóa trả 400 và vai trò thiếu quyền trả 403 trước khi đọc kết quả cũ.

`webhook` nhận sự kiện đã xác thực và thứ tự phiên bản theo tổ chức. Sự kiện trùng ID chỉ có một dòng. Sự kiện cũ vẫn có dòng đối soát và giữ nguyên trạng thái mới hơn. Kho chứa quyền, chỗ, yêu cầu, sự kiện và trạng thái trong cùng tệp SQLite.

`migrate` thêm cột hiển thị và cập nhật phiên bản trong một giao dịch. Hàm gọi lại nằm sau bước chép dữ liệu và trước commit để thử gián đoạn. Test trên bản sao tạm và mở lại SQLite sau lỗi. Dự án đích cần thử migration và hợp đồng HTTP qua đúng engine, driver và tầng xác thực đang chạy.
