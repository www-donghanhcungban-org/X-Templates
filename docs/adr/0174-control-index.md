# ADR-0174: Chỉ mục ID theo commit

- **Trạng thái:** Đã chấp nhận ngày 2026-12-20 theo D-912 của phiên chính.
- **Triển khai:** Đang thực hiện trong T-5782, kiểm bằng `tests.test_control_index`.

## Bối cảnh

Ngày 20/12/2026, [đợt đối chiếu stored](../../research/2026-12-19-stored-delta-xt-h-168-171.md)
ghi nhận bên đọc dùng bản 3.37.0. Tại `f8da0d9e`, `xt.load_docs` tìm thấy 2.905 ID riêng biệt trong 141 tệp.
Đối chiếu bằng bản cài cũ có thể báo thiếu ID đã có trên nhánh chính.

## Yếu tố quyết định

- Tra được mọi ID, kể cả mục ngừng dùng, tại đúng commit đã chọn.
- Dùng được ngoại tuyến với một tệp JSON và không cần cài bộ công cụ.
- CI phát hiện cả ID thiếu, thừa và chuyển tệp.

## Phương án đã xét

1. Giữ nguyên cách đọc Markdown. Kho không tăng kích thước nhưng bên đọc phải đồng bộ bộ phân tích.
2. Sinh tệp trong cây Git. Mỗi lần đổi ID cần sinh lại, đổi lại dữ liệu và định nghĩa đi cùng một commit.
3. Sinh khi phát hành. Không thêm diff vào PR nhưng người dùng không tra được commit giữa hai bản phát hành.

## Quyết định

Chọn phương án 2 với [hợp đồng đọc và cách sinh](../../framework/README.md#chỉ-mục-id)
dùng chung bộ đọc của khung.

## Hệ quả

Tệp đầu tiên chiếm 69.934 byte. Mỗi ID chỉ dẫn về tài liệu gốc. Người đọc cần lấy tài liệu cùng SHA để biết
mức, điều kiện áp dụng và trạng thái ngừng dùng. Không nhúng SHA của chính commit vào tệp vì nó phụ thuộc nội dung tệp.

## Xác nhận

`python3 -m unittest tests.test_control_index` so từng byte với kết quả sinh lại và từ chối tập ID rỗng hoặc trùng.
`python3 scripts/xt.py validate` kiểm quy ước tài liệu nguồn.

## Điều kiện đọc lại

Xét lại hợp đồng nếu có bên đọc cần tra mức áp dụng ngoại tuyến hoặc cần thay cấu trúc JSON.
