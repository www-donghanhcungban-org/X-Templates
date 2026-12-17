# Đề bài: Điểm danh lớp học

## Người dùng
Giáo viên chủ nhiệm một lớp 24 học sinh. Người này điểm danh mỗi buổi học và cần biết học sinh nào vắng nhiều để nhắn gia đình.

## Việc cần làm
Một công cụ nội bộ để điểm danh và theo dõi chuyên cần trong dữ liệu mẫu `sample-data.json` (24 học sinh, 10 buổi đã điểm danh): xem tình hình chung của lớp, xem chuyên cần của một học sinh, điểm danh buổi mới và sửa một bản ghi đã lưu.

## Tác vụ chấm được
1. Người dùng cho biết có bao nhiêu học sinh vắng từ 2 buổi trở lên trong 4 tuần gần nhất tính từ thời điểm tham chiếu trong dữ liệu.
2. Người dùng mở một học sinh và đọc được lịch sử điểm danh của em đó, buổi mới nhất trước.
3. Người dùng điểm danh một buổi mới: chọn có mặt, vắng hoặc trễ cho từng học sinh rồi lưu; buổi đó xuất hiện trong lịch sử.
4. Người dùng sửa một bản ghi đã lưu kèm lý do sửa; số liệu chung của lớp được cập nhật theo.

## Ràng buộc: không làm
- Không gửi tin nhắn hay thông báo cho gia đình.
- Không tính điểm chuyên cần hay xếp loại.
- Không gọi dịch vụ bên thứ ba; mọi dữ liệu lấy từ tệp mẫu hoặc API của chính ứng dụng.
- Không có tài khoản người dùng.

## Tiêu chí hoàn thành quan sát được
- Cả bốn tác vụ làm được từ đầu đến cuối bằng giao diện.
- Điểm danh thiếu học sinh nào đó, hoặc sửa bản ghi mà không có lý do, bị từ chối kèm thông báo nêu rõ lỗi.
- Dùng được ở cả hai bề rộng khai trong manifest, không có nội dung bị cắt hoặc phải cuộn ngang ngoài ý muốn.
- Có trạng thái rỗng cho học sinh chưa có buổi nào và trạng thái lỗi khi API không trả lời.
