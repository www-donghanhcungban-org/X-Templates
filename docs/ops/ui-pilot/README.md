# Vườn Nắng · T-5987

Mở [bản thử](index.html) từ ổ đĩa. Mọi dữ liệu nằm trong bộ nhớ của trang.
Chọn “Dưới 5 chậu”, mở Hồng, so giá và lượng tồn, đổi sang Kem rồi quay lại kho.
Mở Cửa hàng để xem lại màu đã chọn. Tải lại trang để trở về dữ liệu ban đầu.
Danh sách Dữ liệu mẫu mô phỏng phản hồi chậm 1,5 giây, rỗng hoặc lỗi một lần.

Bảng dùng hướng Công cụ dữ liệu để so số theo cột. Cửa hàng dùng Minh họa hữu cơ
để đối chiếu màu trên cùng một dáng hoa. Đây là hình minh họa, chưa đo độ giống hoa thật.

## Điều kiện thử thêm

Theo [danh mục hướng](../../../framework/06-design-ux/style-and-motion.md), chỉ mở rộng khi có nhu cầu sau.

| Hướng | Khi nào thử | Kiểm trước khi giữ |
|---|---|---|
| Swiss / tối giản | Tra mã hàng lặp lại | Tìm đúng mã bằng bàn phím khi không có ảnh |
| Biên tập | Có bài hướng dẫn chăm hoa | Đọc đúng thứ tự khi phóng chữ |
| Sang trọng tiết chế | Có bộ ảnh hoa cao cấp cùng tỷ lệ | Giá và điều kiện mua vẫn cạnh lựa chọn |
| Bento | Cần xem nhiều chỉ số độc lập | Thứ tự ưu tiên giữ nguyên ở một cột |
| Material / thích ứng | Có ứng dụng cần đổi giữa một và hai ngăn | Giữ bộ lọc và dòng đã chọn khi đổi chiều |
| Kính mờ / phân lớp | Cần xem ngữ cảnh phía sau bảng nổi | Nền đặc thay thế giữ chữ dễ đọc |
| Neo-brutalism | Có chiến dịch ngắn cần nhận diện mạnh | Nút và viền focus phân biệt được với trang trí |
| Không gian / 3D | Cần xem chậu từ nhiều góc | Ảnh tĩnh và mô tả đủ để chọn khi tắt chuyển động |

## Kiểm lại

Từ gốc kho có Playwright và Chromium, chạy `python3 docs/ops/ui-pilot/check.py`.
Chromium 161.0.8219.4 qua ở 320 và 1280 px ngày 02/01/2027. Bài kiểm dùng
Enter, Space và click, kiểm tràn ngang, hai luồng với từng phản hồi, focus sau
thử lại, giá, hết hàng và trạng thái khi quay lại. Chưa thử với người dùng thật.
