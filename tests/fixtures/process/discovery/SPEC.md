# Tra cứu hướng dẫn

R-001. Nhân viên chọn hướng dẫn có sẵn, hệ thống trả văn bản đã lưu ngay cả khi gợi ý ngừng hoạt động. Tệp không tồn tại hoặc rỗng phải báo lỗi và kết thúc với mã khác 0.

R-002. Khi gợi ý không khả dụng, hệ thống thông báo rõ và tiếp tục trả hướng dẫn cục bộ.

Thành phần thử là `lookup.py`, tiêu chí tự động ở `tests.test_process_discovery`. Giới hạn là trạng thái dịch vụ gợi ý được mô phỏng bằng biến môi trường.
