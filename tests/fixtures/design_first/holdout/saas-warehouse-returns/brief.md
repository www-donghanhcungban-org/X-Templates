# Đề bài: Xử lý hàng trả về của kho

## Người dùng
Nhân viên kho của một cửa hàng bán trực tuyến cỡ nhỏ. Mỗi ngày người này nhận một số đơn hàng khách trả lại và phải kiểm từng đơn để quyết định đưa hàng về kho hay huỷ.

## Việc cần làm
Một công cụ nội bộ để theo dõi các đơn trả về trong dữ liệu mẫu `sample-data.json` (18 đơn): xem tình hình chung các đơn đang chờ kiểm, xem chi tiết một đơn, ghi nhận kết quả kiểm và lọc danh sách.

## Tác vụ chấm được
1. Người dùng cho biết có bao nhiêu đơn đang chờ kiểm và bao nhiêu đơn trong số đó đã chờ quá 3 ngày tính từ thời điểm tham chiếu trong dữ liệu.
2. Người dùng mở một đơn theo mã và đọc được sản phẩm, số lượng, lý do trả và lịch sử trạng thái của đơn đó.
3. Người dùng ghi nhận kết quả kiểm một đơn đang chờ kiểm: hoàn kho hoặc huỷ, kèm một ghi chú ngắn; đơn đó không còn tính là chờ kiểm.
4. Người dùng lọc danh sách đơn theo trạng thái và theo lý do trả, rồi thấy đúng các đơn tương ứng.

## Ràng buộc: không làm
- Không tích hợp hãng vận chuyển hay hệ thống quản lý kho bên ngoài.
- Không tính tiền hoàn cho khách.
- Không gọi dịch vụ bên thứ ba; mọi dữ liệu lấy từ tệp mẫu hoặc API của chính ứng dụng.
- Không có tài khoản người dùng.

## Tiêu chí hoàn thành quan sát được
- Cả bốn tác vụ làm được từ đầu đến cuối bằng giao diện.
- Ghi nhận kết quả kiểm cho đơn đã được kiểm rồi, hoặc huỷ mà không có ghi chú, bị từ chối kèm thông báo nêu rõ lỗi.
- Dùng được ở cả hai bề rộng khai trong manifest, không có nội dung bị cắt hoặc phải cuộn ngang ngoài ý muốn.
- Có trạng thái rỗng khi bộ lọc không khớp đơn nào và trạng thái lỗi khi API không trả lời.
