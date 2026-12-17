# Đề bài: Lịch bảo trì đội xe giao hàng

## Người dùng
Điều phối viên của một đội xe giao hàng nội thành 12 xe. Người này cần biết xe nào sắp đến hạn bảo dưỡng và ghi nhận khi việc bảo dưỡng xong.

## Việc cần làm
Một công cụ nội bộ để theo dõi xe và các hạng mục bảo dưỡng trong dữ liệu mẫu `sample-data.json`: xem tình trạng chung của đội xe, xem lịch sử một xe, lên lịch một hạng mục mới và đánh dấu hoàn thành.

## Tác vụ chấm được
1. Người dùng cho biết có bao nhiêu xe đang quá hạn bảo dưỡng và bao nhiêu xe đến hạn trong 14 ngày tới tính từ thời điểm tham chiếu trong dữ liệu.
2. Người dùng mở một xe theo biển số và đọc được các hạng mục đã làm của xe đó, mới nhất trước.
3. Người dùng lên lịch một hạng mục bảo dưỡng mới cho một xe, gồm loại việc và ngày dự kiến.
4. Người dùng đánh dấu một hạng mục đã hoàn thành kèm số km đọc được; xe đó thôi bị tính là quá hạn nếu không còn hạng mục quá hạn nào khác.
5. Người dùng lọc đội xe theo trạng thái (quá hạn, sắp đến hạn, ổn) và thấy đúng các xe tương ứng.

## Ràng buộc: không làm
- Không tích hợp định vị xe hay thiết bị gắn xe.
- Không tính chi phí hay thanh toán nhà xưởng.
- Không gọi dịch vụ bên thứ ba; mọi dữ liệu lấy từ tệp mẫu hoặc API của chính ứng dụng.
- Không có tài khoản người dùng.

## Tiêu chí hoàn thành quan sát được
- Cả năm tác vụ làm được từ đầu đến cuối bằng giao diện.
- Ngày và số km nhập sai (ngày quá khứ khi lên lịch, km nhỏ hơn lần đọc trước) bị từ chối kèm thông báo nêu rõ lỗi.
- Dùng được ở cả hai bề rộng khai trong manifest, không có nội dung bị cắt hoặc phải cuộn ngang ngoài ý muốn.
- Có trạng thái rỗng cho xe chưa có hạng mục nào và trạng thái lỗi khi API không trả lời.
