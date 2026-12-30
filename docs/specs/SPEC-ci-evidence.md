# Bằng chứng CI khi không có check bắt buộc

Thiết kế đã duyệt ngày 30/12/2026 theo [ADR-0210](../adr/0210-ci-evidence.md).
Phần cấu hình dưới đây chưa phát hành.

## Hợp đồng

Khi đã đọc được ruleset và danh sách bắt buộc rỗng, lấy `merge_code_checks` từ
`xt.yaml` của dự án tại commit nhánh đích đã xác minh. Giá trị là chuỗi tên check
đầy đủ phân cách bằng dấu phẩy, bỏ khoảng trắng hai đầu từng tên. So khớp chính xác,
phân biệt hoa thường, không giải glob. Tên chứa dấu phẩy chưa hỗ trợ.
Không dùng bản của PR, dữ liệu tự khai trong JSON hay tệp chưa commit để bổ sung tên.

Chỉ qua bước này nếu có ít nhất một check xanh khớp tên và job cuối không thuộc
danh mục loại trừ. Thiếu khóa, danh sách rỗng, sai kiểu, phần tử rỗng hoặc không
có job phù hợp thì trả `human`, nêu nhánh và khóa cần kiểm tra. Lỗi đọc nhánh hay
ruleset trả `wait`. Giữ thứ tự xử lý CI đỏ, đang chạy và check bắt buộc hiện tại.
Các cổng review, ghim head và điều kiện gộp khác vẫn áp dụng.

## Nghiệm thu trước khi bật

Chạy cùng dữ liệu giả qua `merge-check`, `pr next`, hàng đợi và steward.
Với mỗi ca bị chặn, xác nhận không phát lệnh gộp.

| Dữ liệu khi không có check bắt buộc | Kết quả bước CI |
|---|---|
| Chỉ job tự đặt tên xanh, thiếu cấu hình | human |
| Chỉ PR khai tên hoặc sửa tệp cục bộ để thêm tên | human |
| Nhánh đích khai `CI / test`, chỉ `test` xanh | human |
| Khai trùng tên job phụ `CI / pr-title` | human |
| Khai `CI / test`, đúng job xanh và không có lỗi khác | qua |
| Job khớp bị bỏ qua, chỉ job phụ xanh | human |
| Đọc nhánh đích thất bại | wait |

Chạy đối chứng với ruleset có check bắt buộc, kể cả sai ứng dụng, để chứng minh
khóa mới không hạ điều kiện. Trước phát hành, cập nhật mẫu cài đặt và hướng dẫn
nâng cấp bằng tên job thật của từng mẫu. Kiểm kho cũ thiếu khóa dừng có chỉ dẫn.
