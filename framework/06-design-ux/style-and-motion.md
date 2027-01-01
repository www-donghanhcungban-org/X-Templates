---
title: Chọn phong cách và nghiệm thu hiệu ứng theo tác vụ
kind: method
updated: 2027-01-01
---

# Chọn phong cách và nghiệm thu hiệu ứng theo tác vụ

## Từ mục tiêu đến cấu trúc

Trong [brief](../templates/DESIGN-BRIEF.md), ghi việc người dùng cần hoàn thành, thông tin cần thấy
trước khi quyết định và sai sót đắt nhất. Giữ quy ước [theo ngành](industry-taste.md). Chọn một hướng
chính cho cấu trúc, ghi rõ phần nào được phép phá nhịp và lý do. Với sản phẩm đã có hệ thiết kế,
dùng bảng để nhận diện và mở rộng ngôn ngữ sẵn có. Các hướng dưới đây là gợi ý thực hành.

| Hướng | Bối cảnh và cấu trúc | Chi tiết tạo bản sắc | Dấu hiệu cần sửa |
|---|---|---|---|
| Swiss / tối giản | Tra cứu, công cụ chuyên môn. Căn chữ theo lưới, chia nhóm bằng khoảng cách | Một họ chữ, tương phản cỡ và độ đậm, đường phân cách mảnh | Bỏ nhãn đến mức phải rê chuột mới hiểu |
| Biên tập | Tạp chí, báo cáo. Tiêu đề, lời dẫn, thân bài và chú thích có nhịp riêng | Serif hỗ trợ dấu Việt, ảnh tràn cột có chủ ý | Tiêu đề dài che lời dẫn hoặc đảo thứ tự đọc |
| Sang trọng tiết chế | Thời trang, lưu trú. Ảnh chủ đạo, khoảng nghỉ rộng, giá và điều kiện gần hành động | Chất liệu thật, tỷ lệ ảnh nhất quán, chuyển ảnh dịu | Chữ mảnh chìm trên ảnh hoặc phải cuộn mới thấy giá |
| Công cụ dữ liệu | Vận hành, tài chính. Bộ lọc gần bảng, số thẳng hàng, chi tiết cạnh danh sách | Chữ số đều chiều ngang, nhấn ngoại lệ theo ngữ nghĩa | Hàng đổi vị trí khi đọc hoặc mất lựa chọn sau lọc |
| Bento | Tổng quan nhiều nguồn. Khối lớn cho quyết định chính, nhóm phụ theo quan hệ | Nhịp ô thay đổi theo tầm quan trọng | Mọi ô ngang vai hoặc thứ tự mobile sai ưu tiên |
| Material / thích ứng | Ứng dụng đa thiết bị. Phân lớp theo điều hướng, đổi một cột thành danh sách và chi tiết | Hình dạng và lớp trạng thái theo vai trò | Đổi chiều màn hình làm mất bản nháp |
| Kính mờ / phân lớp | Bản đồ, trình phát. Dành độ trong cho thanh công cụ nổi | Viền tách lớp, nền đặc thay thế khi tắt hiệu ứng | Đổi ảnh nền làm mất nhãn hoặc tiêu điểm |
| Neo-brutalism | Sự kiện, chiến dịch. Mảng màu phẳng, chữ lớn, viền mạnh | Bóng lệch dịch nhẹ khi nhấn | Trang trí giống nút hoặc mọi thứ cùng kêu gọi chú ý |
| Minh họa hữu cơ | Học tập, hướng dẫn. Minh họa giải thích bước khó cạnh lời dẫn | Đường cong và bảng màu theo chủ đề | Hình đẩy lỗi hoặc nút tiếp tục khỏi vùng nhìn |
| Không gian / 3D | Xem sản phẩm, mô phỏng. Vật thể là nội dung, điều khiển ở lớp ổn định | Ánh sáng, góc nhìn và tỷ lệ có chủ đích | Thiếu ảnh tĩnh, góc nhìn đặt sẵn hoặc cách thao tác bằng phím |

Chốt [token](design-system-and-tokens.md) theo vai trò. Ghi độ rộng cột, khoảng cách trong và giữa nhóm,
cấp chữ, cách cắt ảnh, lớp nền, viền, màu hành động và trạng thái. Thử tên tiếng Việt dài, số âm,
ảnh lỗi và dữ liệu trống. Khi thu hẹp, ưu tiên thứ tự đọc và hành động chính trước khi giảm khoảng cách.
Đổi sáng/tối theo vai trò màu. Kiểm từng nền kề và [điều kiện tiếp cận](accessibility.md).

## Chọn chuyển động theo điều người dùng cần hiểu

Với mỗi hiệu ứng được dùng, ghi tác nhân, trạng thái đầu và cuối, thuộc tính, token thời lượng và
đường cong, cách ngắt, kết quả khi giảm chuyển động và phép thử. Dùng [quy tắc chuyển động](motion-and-visual-quality.md)
và [vòng đời tương tác](interaction-motion-workflow.md) để triển khai. Chọn phản hồi ngắn cho việc lặp lại,
dành chuyển động biểu cảm cho thời điểm đáng chú ý. Nếu bỏ hiệu ứng mà thông tin rõ hơn, bỏ hiệu ứng.

| Tương tác | Chuyển động có mục đích | Khi giảm chuyển động | Thử gây gián đoạn |
|---|---|---|---|
| Rê, nhấn, focus | Đổi nền, nhấn chìm nhẹ, viền phím hiện ngay | Nền và viền tức thì | Rê ra khi giữ nút, chuyển sang Tab |
| Toggle, chọn tab | Chỉ báo trượt tới mục chọn | Đánh dấu trực tiếp | Đổi ba lần trước khi kết thúc, kiểm nội dung và trạng thái đọc |
| Menu, popover | Mở từ điểm neo, mờ dần khi đóng | Hiện trực tiếp | Escape rồi mở lại, kiểm focus và vùng bắt trỏ |
| Dialog, drawer, sheet | Nền dịu xuống, lớp mới đi từ cạnh liên quan | Lớp phủ tĩnh | Đóng khi đang mở, kiểm cuộn nền và trả focus |
| Accordion | Mở rộng theo nội dung thật | Bật tắt trực tiếp | Ảnh tải muộn, đổi cỡ chữ, thu lại khi focus bên trong |
| Đổi trang, phóng chi tiết | Nối cùng đối tượng giữa hai bố cục | Đổi trang trực tiếp | Back giữa chừng, kiểm vị trí cuộn và ID |
| Danh sách, sắp xếp | Dịch hàng theo khóa ổn định, xuất hiện lần lượt theo nhóm nhỏ | Cập nhật nguyên nhóm | Lọc tiếp khi hàng đang rời, kiểm thứ tự đọc |
| Kéo thả, vuốt | Theo tay rồi ổn định tại đích | Đặt trực tiếp bằng nút thay thế | Hủy con trỏ hoặc Escape, kiểm thứ tự cũ |
| Tải, tiến độ | Khung giữ chỗ và thanh theo tiến độ thật | Khung tĩnh, chữ báo tiến độ | Mạng chậm rồi thử lại, bỏ phản hồi cũ |
| Lỗi, thành công, hoàn tác | Làm nổi vùng thay đổi, thông báo xuất hiện nhẹ | Chữ và biểu tượng tĩnh | Gửi lặp, sửa lỗi rồi hoàn tác, kiểm số lần ghi |
| Biểu đồ, bộ đếm | Nội suy cùng đại lượng và cùng thang | Giá trị cuối và bảng dữ liệu | Đổi đơn vị giữa chừng, bỏ nội suy khi khác nghĩa |
| Cuộn, parallax, ghim | Dẫn mắt qua các bước kể chuyện | Bố cục tuyến tính, bỏ dịch lớp | Nhảy tới neo, zoom và cuộn ngược, kiểm tiêu đề bị che |
| Carousel, video nền | Chuyển cảnh theo lựa chọn, có nút dừng | Ảnh đại diện, phát theo yêu cầu | Dừng rồi chuyển tab và quay lại, giữ trạng thái dừng |
| SVG, canvas, hạt, 3D | Vẽ diễn tiến hoặc xoay vật thể theo thao tác | Hình cuối và mô tả tương đương | Ẩn trang, tháo component, kiểm vòng vẽ và tài nguyên |

## Ví dụ xuyên luồng và bằng chứng

Trang danh mục cao cấp dùng ảnh lớn và nhịp biên tập. Khi chọn biến thể, giữ vị trí tên, giá và
nút mua. Chỉ thay ảnh sau khi ảnh mới sẵn sàng. Khi chọn A rồi B mà A về sau, ảnh, giá, nhãn và
dữ liệu gửi đều phải thuộc B. Nếu B lỗi, báo lỗi tại vùng ảnh và giữ tên B rõ ràng. Không để ảnh A
mang nhãn B. Trên màn hẹp đưa lựa chọn và giá về cùng nhóm. Sang thanh toán, giữ chữ và màu thương hiệu,
bỏ chuyển cảnh trang trí để người dùng soát đơn. Khi quay lại, phục hồi lựa chọn và vị trí đọc.

So với bản tĩnh có cùng nội dung, thử tìm giá, đổi biến thể, sửa lỗi và quay lại bằng phím và cảm ứng.
Ghi lần chọn sai, bước bị chặn và thời gian hoàn tất từng việc. Đặt tiêu chí trước khi thử theo
[đánh giá tác vụ](task-flow-evaluation.md). Nếu người thử nhầm biến thể, sửa quan hệ ảnh và nhãn trước
khi tinh chỉnh easing. Tách nhận xét thẩm mỹ khỏi kết quả thao tác.

Lưu ảnh cùng dữ liệu ở màn rộng và hẹp, sáng và tối, video lúc ngắt và lúc giảm chuyển động,
trace trên thiết bị đại diện khi nghi giật. Xem chi phí layout, paint và khung hình chậm tại đúng thời điểm.
Ghi môi trường, phiên bản, kết quả từng ca và phần chưa thử vào [phiếu đánh giá](../templates/DESIGN-QUALITY-REVIEW.md).
Ảnh cuối không chứng minh chuyển động liên tục. Kiểm tĩnh không chứng minh vùng nhấn thực tế.

## Cơ sở tham khảo

Đối chiếu ngày 2027-01-01. [Carbon](https://carbondesignsystem.com/elements/motion/overview/) phân biệt
chuyển động phục vụ thao tác và biểu cảm. [W3C](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
giải thích cách giảm chuyển động do tương tác. [web.dev](https://web.dev/articles/animations-guide)
hướng dẫn kiểm chi phí dựng hình. Hai bảng trên là đề xuất thực hành của khung, chưa có thử nghiệm so sánh từng phong cách.
