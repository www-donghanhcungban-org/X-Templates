# Đề bài: Theo dõi phiếu hỗ trợ khách hàng

## Người dùng
Nhóm hỗ trợ khách hàng 4–6 người của một công ty phần mềm nhỏ. Trưởng nhóm muốn biết tình hình chung; nhân viên muốn biết việc của mình.

## Việc cần làm
Một công cụ nội bộ để xem và xử lý các phiếu hỗ trợ trong dữ liệu mẫu `sample-data.json`: nắm số phiếu theo trạng thái và mức ưu tiên, tìm một phiếu cụ thể, nhận phiếu về mình và đổi trạng thái, và nhận ra phiếu sắp quá hạn phản hồi.

## Tác vụ chấm được
1. Người dùng cho biết có bao nhiêu phiếu đang mở và bao nhiêu phiếu mức "khẩn" chưa có người nhận.
2. Người dùng tìm phiếu theo một từ trong tiêu đề hoặc theo tên khách và mở được nội dung phiếu đó.
3. Người dùng nhận một phiếu chưa có người xử lý về cho mình; sau đó phiếu hiện đúng người nhận.
4. Người dùng chuyển một phiếu từ "đang xử lý" sang "đã giải quyết" và thấy số liệu tổng hợp đổi theo.
5. Người dùng chỉ ra các phiếu đã quá hạn phản hồi tại thời điểm tham chiếu ghi trong dữ liệu.

## Ràng buộc: không làm
- Không đăng nhập thật, không phân quyền theo vai trò.
- Không gửi email hay thông báo ra ngoài.
- Không gọi dịch vụ bên thứ ba; mọi dữ liệu lấy từ tệp mẫu hoặc API của chính ứng dụng.
- Không có tính năng tạo báo cáo xuất tệp.

## Tiêu chí hoàn thành quan sát được
- Cả năm tác vụ làm được từ đầu đến cuối bằng giao diện, không phải sửa dữ liệu bằng tay.
- Số liệu tổng hợp luôn khớp với danh sách phiếu sau mỗi thao tác.
- Dùng được ở cả hai bề rộng khai trong manifest, không có nội dung bị cắt hoặc phải cuộn ngang ngoài ý muốn.
- Trạng thái rỗng (không có phiếu khớp) và trạng thái lỗi khi API không trả lời đều có thông báo rõ ràng.
