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

## Chuyển động · T-5988

[motion.js](motion.js) dùng lại được cho cả kho và cửa hàng. Nơi gọi ghi trạng thái cuối vào DOM trước rồi
mới phát hoạt ảnh, nên huỷ lúc nào cũng còn đúng dữ liệu, focus và ảnh tĩnh. Đổi đích bắt đầu từ giá trị
đang hiển thị. Bật giảm chuyển động giữa chừng sẽ huỷ mọi lượt đang chạy.

Ánh xạ đủ 14 nhóm của [danh mục](../../../framework/06-design-ux/style-and-motion.md):

| Tương tác | Ca chạy hoặc lý do không áp dụng |
|---|---|
| Rê, nhấn, focus | Nút lún nhẹ khi nhấn, viền phím hiện ngay |
| Toggle, chọn tab | Chỉ báo trượt giữa Kho hàng và Cửa hàng, đổi ba lần liên tiếp |
| Menu, popover | Không áp dụng: chỉ có ô chọn gốc của trình duyệt |
| Dialog, drawer, sheet | Không áp dụng: chưa có lớp phủ |
| Accordion | Không áp dụng: không có vùng thu gọn |
| Đổi trang, phóng chi tiết | Nội dung vào khi đổi khu vực, focus ở tiêu đề ngay |
| Danh sách, sắp xếp | Bảng vào theo cả nhóm khi lọc, lọc tiếp khi đang vào |
| Kéo thả, vuốt | Không áp dụng: không có thứ tự để sắp |
| Tải, tiến độ | Khung giữ chỗ tĩnh và chữ, rời màn thì bỏ phản hồi cũ. Không có tiến độ thật để vẽ thanh |
| Lỗi, thành công, hoàn tác | Thông báo lỗi xuất hiện nhẹ, thử lại trả focus. Chưa có thao tác ghi để hoàn tác |
| Biểu đồ, bộ đếm | Không áp dụng: không có biểu đồ, tồn kho hiện giá trị cuối |
| Cuộn, parallax, ghim | Không áp dụng: trang ngắn, không kể chuyện theo cuộn |
| Carousel, video nền | Không áp dụng: một hình cho mỗi sản phẩm |
| SVG, canvas, hạt, 3D | Màu hoa nội suy, đổi đích giữa chừng từ màu đang hiện |

`python3 docs/ops/ui-pilot/check_motion.py --record docs/ops/ui-pilot/evidence` thử huỷ, đổi đích và giảm
chuyển động giữa chừng, rồi lưu video và trace ở 320 và 1280 px. Thư mục đó chỉ nằm trên máy chạy.
Qua ngày 02/01/2027 với Chromium 161.0.8219.4. Chưa đo khung hình trên thiết bị thật, chưa thử với người dùng.

## Đánh giá hai luồng · T-5989

Thang 0–2 của [UI-QUALITY-PILOT](../UI-QUALITY-PILOT.md). Người dựng tự chấm trên ảnh 320 và 1280 px, nên
không phải chấm mù hay chấm độc lập và không dùng để kết luận bản này đẹp hơn bản khác.

| Mặt | Kho | Cửa hàng | Ghi chú |
|---|---|---|---|
| Thứ bậc | 2 | 2 | Đã sửa nút quay lại từng tô đậm như màu đang chọn |
| Chữ tiếng Việt | 2 | 2 | Dấu đủ, không cắt |
| Nhịp bố cục | 2 | 1 | Đã tách nút lọc khỏi tên bảng. Ở 320 px hình chiếm nhiều, giá nằm thấp |
| Bản sắc | 1 | 1 | Chữ và màu có chủ đề, bố cục còn phổ thông |
| Phản hồi tương tác | 2 | 2 | Theo kịch bản thao tác, chưa có người thử |

Kho 9/10, cửa hàng 8/10, không mặt nào bằng 0. Bản thử không có giao diện tối nên chỉ chấm nền sáng.

`python3 docs/ops/ui-pilot/evidence.py docs/ops/ui-pilot/evidence/t5989` chạy thao tác, chụp 12 ảnh, quay
2 video, ghi log. Sau đó kiểm bằng [render-evidence.py](../../../framework/templates/ui-gates/render-evidence.py)
với `--root docs/ops/ui-pilot` và `--source` cho `index.html`, `pilot.js`, `motion.js`, `motion.css`.

## Kiểm lại

Từ gốc kho có Playwright và Chromium, chạy `python3 docs/ops/ui-pilot/check.py`.
Chromium 161.0.8219.4 qua ở 320 và 1280 px ngày 02/01/2027. Bài kiểm dùng
Enter, Space và click, kiểm tràn ngang, hai luồng với từng phản hồi, focus sau
thử lại, giá, hết hàng và trạng thái khi quay lại. Chưa thử với người dùng thật.
