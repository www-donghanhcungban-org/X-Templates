# ADR-0213: Mức nghiệm thu nâng cao cho giao diện

- **Trạng thái:** Chấp nhận theo D-1051, ngày 2027-01-01.

## Bối cảnh

[Kết quả đối chiếu](../../research/2027-01-01-ui-enhanced.md) cho thấy bộ kiểm thư viện và
axe chưa đủ để phân biệt đích thao tác đạt mục tiêu dự án với đích chỉ qua kiểm tra mặc định.

## Quyết định

Chỉ đổi hướng dẫn sẽ để lọt các cặp màu khai ngưỡng cũ và nút quá nhỏ.
Chọn nâng đồng thời [yêu cầu](../../framework/06-design-ux/accessibility.md), skill, mẫu, bộ kiểm token
và phép đo sau khi dựng. Phân loại chữ lớn và UI tường minh, không suy từ giá trị ngưỡng cũ.
Giữ phép thử cả hai theme, kiểm riêng các trạng thái và kết quả chưa đo được.
Trích dẫn pháp lý và mức công bố WCAG tách riêng khỏi yêu cầu nội bộ.

## Hệ quả

Dự án cũ phải rà lại file cặp, bảng màu và vùng nhấn khi nâng cấp. Xem lại các điều khiển
không đo được bằng máy trên thiết bị thật. Nếu đổi chính sách, cập nhật cả các phép thử biên
và ví dụ mẫu trong cùng thay đổi.
