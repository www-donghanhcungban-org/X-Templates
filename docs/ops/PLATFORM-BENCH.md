# Đo theo nền tảng · D-884

Chạy `python3 docs/ops/design-first-bench/platforms.py` từ gốc khung. Công cụ ghép 5 hồ sơ × S/M/L
vào thư mục tạm, rồi dùng [bộ trích](../../framework/templates/task-context.py) trên cả file chính và backlog.
Tín hiệu theo thứ tự bảng. Ở dự án đích có thể truyền ID chính xác, ví dụ
`python3 .xtemplates/framework/templates/task-context.py BLUEPRINT.md BE-API-008`.
Bộ trích thoát 0 khi tìm đủ, 1 khi thiếu ID (stdout vẫn in phần tìm được, stderr nêu ID thiếu), 2 khi không đọc được
tệp hoặc một ID có ở cả hai tệp. Công cụ đo coi thiếu ID là lỗi. Đối chiếu phạm vi thật của dự án trước khi chọn.
Bộ trích không tự xử lý mọi phụ thuộc, không thay blueprint đầy đủ, không nâng hoặc hạ mức.

## Đo ngày 18/12/2026

Số byte UTF-8 đầu vào của hai tệp / đầu ra trích cho một tác vụ mẫu, không thêm ngành.

| Hồ sơ và tín hiệu | S | M | L |
|---|---:|---:|---:|
| static-site · site | 758585 / 2057 | 773499 / 2047 | 772465 / 2050 |
| web-app · save retry | 922549 / 2532 | 941451 / 2502 | 940084 / 2482 |
| mobile-app · mobile | 796373 / 1641 | 812238 / 1641 | 811152 / 1643 |
| desktop-app · desktop | 795418 / 1421 | 811283 / 1421 | 810197 / 1422 |
| api-service · retry | 771414 / 1335 | 787035 / 1325 | 785911 / 1315 |

Tên tệp và số dòng ảnh hưởng kích thước đầu ra. Không suy ra số token đã đọc hoặc mức tiết kiệm tiền.

## So cặp sản phẩm

A là quy trình ở thẻ `v3.44.0` (bản phát hành cuối trước D-883 và D-884; commit riêng của nhánh mất khi gộp
squash nên không dùng làm mốc), B là bản có hai quyết định đó. Ghim commit, model, ngân sách, môi trường, brief và dữ liệu
giống nhau cho mỗi cặp. Chốt yêu cầu đổi trước khi giao. Chấm mù qua UI hoặc client công khai. Lặp cùng đề
thì tăng repeat. Đo thời gian từ khi bắt đầu tác vụ tới kết quả đúng, ghi lỗi và mọi ca thất bại.
Mỗi đề có trọng số bằng nhau. Tách mã sản phẩm, mã sinh và test, đếm theo cùng quy tắc của hai nhánh.
Không tự ước lượng số token khi thiếu transcript.

| ID | Thao tác và điều kiện đạt | Yêu cầu đổi |
|---|---|---|
| news | Tìm bài mới nhất, bài nháp không hiện | Ẩn phần tin khi rỗng |
| services | Mở dịch vụ qua liên kết khi tắt JS | Thay tiêu đề dài gấp ba |
| returns | Lọc phiếu kho, mở và quay lại đúng trang | Thêm lọc trạng thái |
| dispatch | Giao việc, mất phản hồi, gửi lại chỉ một việc | Hiện người nhận |
| field | Mobile ghi hiện trường, ra nền, trở lại đúng nháp | Đổi hướng khi đang nhập |
| calendar | Mobile chọn lịch khi bật chữ lớn | Đổi múi giờ hiển thị |
| editor | Desktop sửa tệp, huỷ đóng không mất dữ liệu | Thêm phím tắt lưu |
| import | Desktop chọn tệp, huỷ và trở về đúng focus | Đổi DPI khi xem trước |
| ticket | Tạo phiếu qua API, gửi lặp cùng khoá chỉ một hàng | Trả lỗi khi khác payload |
| job | Gửi lại job không lặp hiệu ứng | Thêm trường phản hồi tuỳ chọn |

Chạy `python3 docs/ops/design-first-bench/platforms.py --pairs pairs.json`. File là mảng JSON các hàng
`{"case":"news","repeat":1,"a":{...},"b":{...}}`. Hai nhánh đều cần `passed` (boolean), `evidence` (tham chiếu
bằng chứng), số không âm `task_ms`, `errors`, `build_usd`, `change_usd`, `input_tokens`, `product_lines`,
`test_lines`, `generated_lines`, `dependencies` (phụ thuộc trực tiếp). Số chưa đo ghi `null`, không ghi 0 và không bỏ
khoá. Số `null` không vào trung bình và được liệt kê ở `unmeasured`. Cặp có nhánh thất bại vẫn vào trung bình và được
liệt kê ở `failed`. Chênh lệch là B trừ A, trung bình theo đề rồi mới trung bình các đề.
Kiểm tra trực tiếp các tham chiếu trước khi công bố, trình tổng hợp chỉ kiểm định dạng.
Mã 0 khi đủ đề, không ca thất bại và không số nào chưa đo; 1 nếu thiếu đề, có thất bại hoặc còn `null`; 2 nếu đầu vào sai.
Không dùng exit 0 để kết luận B tốt hơn. Chỉ đề xuất mở rộng khi giữ đúng chức năng, lỗi hoặc thời gian giảm
và tổng chi phí cùng lượng mã sản phẩm không tăng, hoặc có quyết định đánh đổi đã duyệt.

Chưa có mười cặp sản phẩm thật. Không gộp phép đo văn bản trên với [hai vòng cũ](DESIGN-FIRST-BENCH.md).
