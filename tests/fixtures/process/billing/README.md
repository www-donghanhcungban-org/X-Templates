# Hợp đồng thuê bao cho dữ liệu tổng hợp

Mẫu chạy một thuê bao trên một tiến trình. Giá định bằng đơn vị tiền nhỏ nhất. `quote` chốt gói, mã tiền tệ, số tiền và kỳ theo mốc UTC. Gói mới bắt đầu tại lần thanh toán thành công. Gia hạn lỗi giữ kỳ đã thanh toán. Hủy chặn truy cập từ đúng mốc hủy. Sự kiện thành công đến sau hủy không nối lại kỳ. Dùng mốc khác nhau cho từng sự kiện nghiệp vụ của cùng thuê bao.

Sổ phát hiện khóa thông báo phát lại và ngăn ghi thu lần hai cùng hóa đơn. Hoàn tiền có khóa riêng, phải tham chiếu khoản đã thu, cho phép hoàn một phần với tổng không vượt khoản thu. Số thu ròng chỉ cộng các khoản cùng tiền tệ. Hoàn tiền cập nhật sổ tài chính và hủy cập nhật quyền sử dụng, mỗi thao tác có bằng chứng riêng.

T-5903 có thể nhập `Subscription` và dùng đồng hồ dữ liệu tổng hợp để quan sát phản hồi, quyền và biến động sổ. Khi nối nhà cung cấp thật, dùng định danh nghiệp vụ, thời điểm có thứ tự và bằng chứng thanh toán đã xác thực. Sổ trong bộ nhớ chỉ thử hợp đồng ở một tiến trình.
