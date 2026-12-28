# Rà sau #1526 · 28/12/2026

Ba lượt rà độc lập trên `9c5dc220..d6816d4b`. `audit plan` chỉ ra ARCH, SEC, CODE, TEST, DOC, XFEAT và HAR. Các nhóm khác không có tệp đổi theo bộ phân loại. Cổng G7 trước sửa trả 1 do chưa kiểm lại toàn vòng, 25 tệp ngoài tài liệu sau mốc rà và khối ghim guard trống. Blueprint qua 69 lệnh, kiểm sổ nghiêm ngặt và diễn tập quay lui qua.

| Phạm vi | Kiểm chứng trên mốc gốc | Phát hiện |
|---|---|---|
| Trạng thái CI, luật merge và ứng dụng báo check | 313 ca merge qua. Thêm check sai ứng dụng vào phản hồi giả làm mất truy vấn lần chạy. Bỏ check đó thì chờ đúng. | HAR-1118 là nhánh còn sót của HAR-813 |
| Báo cáo chi phí, audit và guard | 109 ca chi phí và audit, 24 ca guard qua. Khoản ngoài PLAN làm tăng độ phủ dù số dư đúng. Chuyển vòng làm mất 17 mã của PLAN.md trong chỉ mục. | HAR-1119, HAR-1120 |
| Tra cứu, hướng dẫn, cờ CLI và tắt máy chủ | 129 ca tài liệu và định tuyến, 15 ca CLI qua. Kiểm riêng bốn tình huống dò cổng. Hai dấu hiệu cùng khóa chỉ có trong danh mục thử. | HAR-1121, HAR-1122 |

Phiên chính tái hiện độc lập bốn mục cam bằng bốn ca hồi quy trên mã cũ, ba sai kết quả và một thiếu khóa. [Kế hoạch sửa](../autopilot/PLAN-harden-delta-2026-12-28.md) và [sổ](AUDIT-STATUS.md) ghi lệnh kiểm. Với T-5937, trong 12 lượt sổ có một mã sai định dạng và một mã ngoài kế hoạch. Cộng hai lượt gán được từ transcript cho kết quả 12/18 thay vì 13/18. Tổng chi sau loại trùng vẫn là 71 USD trên mẫu có khoản 7 USD.

Rà lại thay đổi tại `1556893a` theo ba phạm vi trên. 15 ca chọn suite, 93 ca nhập và báo cáo chi phí, 19 ca tra cứu và tài liệu tương phản qua. Với khoản 7 USD ngoài PLAN, số đã gán và tử số trực tiếp giữ ở 35 và 37. Khai mã trong PLAN.md khi vòng khác đang chạy, hai số tăng lên 42 và 44. Hai nhãn có dấu và truy vấn không dấu đều trả 0, nhãn sai dấu trả 1. Kiểm lại khối ghim bằng `python3 scripts/xt_guard_pin.py check --all` trên ba bản CPython, mã thoát 0.

Chưa đo tải, chưa thử trên dữ liệu thật, chưa thực hiện phép so của T-5932. Giữ cảnh báo sandbox. Không dùng chữ ký của 3.52.0 để xác nhận một bản mới.
