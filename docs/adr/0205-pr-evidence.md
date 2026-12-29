# ADR-0205: Đọc đồng thời bằng chứng của một PR

- **Trạng thái:** Đã chấp nhận ngày 29/12/2026 theo D-1013. Đã triển khai trong `xt_merge_intent.read_evidence` và `xt._pr_rest_details` ở T-5949.

## Bối cảnh và tiêu chí

[FB-018](https://github.com/www-donghanhcungban-org/X-Enterprise/blob/6565e13/docs/xtemplates-feedback/FB-018.md)
ghi nhận hook hết hạn sau 15 giây. Cần giảm thời gian đợi mà vẫn đọc đúng máy chủ,
giữ ghim SHA, kiểm chính sách nhánh đích, bằng chứng CI và điều kiện ngay trước khi ghi.

## Phương án đã xét

- Đọc tuần tự dễ theo dõi nhưng cộng dồn chi phí mạng. Tăng hạn hook kéo dài thời gian đợi và còn phụ thuộc hạn của bên gọi.
- Đọc đồng thời giảm thời gian chờ nhưng cần giới hạn số tiến trình và tách ngữ cảnh từng truy vấn.

## Quyết định

Chọn tối đa bốn luồng cho mỗi lần đọc. Sau khi xác minh PR và làm mới nhánh đích, chạy chuỗi so sánh commit song song
  với review, kiểm tra CI, trạng thái commit, danh sách tệp, dấu rà và luật nhánh. Mỗi việc sao chép ngữ cảnh riêng để giữ
  máy chủ GitHub. Truy vấn workflow cần kết quả check-run và các trang của một danh sách vẫn đọc theo thứ tự.

## Hệ quả và kiểm chứng

Số tiến trình đồng thời tăng. Lỗi đọc truyền về nơi gọi theo hợp đồng cũ. Phải chờ cả nhóm kết thúc, nên mạng chậm
vẫn có thể làm hook hết hạn và chặn gộp. Nếu hạn mức API bị ảnh hưởng, đo lại và cân nhắc giảm số luồng.

Trên Windows, chạy `merge-check --pr 173 --json` trong X-Enterprise với phiên agent, cùng head `9c58df2`.
Đo bằng đồng hồ đơn điệu quanh `xt.main` và từng lần gọi Git hoặc GitHub CLI, đơn vị giây.
PR đã gộp trước khi đo. Cả hai lần trả `closed`, exit 1, cùng SHA và phạm vi rà. Không gọi lệnh gộp.

| Bước | Tuần tự ở f77aaa97 | Đồng thời |
|---|---:|---:|
| Đọc PR | 0,88 | 1,50 |
| Git fetch | 1,21 | 1,34 |
| Review, check-run, status, workflow | 0,85 / 0,80 / 0,96 / 0,94 | 0,81 / 0,85 / 0,80 / 0,84 |
| Tệp, bình luận, luật nhánh | 0,95 / 0,71 / 0,92 | 0,80 / 0,80 / 0,79 |
| Đọc hai commit | 0,81 / 0,66 | 0,91 / 0,90 |
| Năm lượt so sánh | 0,74 / 0,96 / 1,09 / 0,78 / 0,81 | 0,72 / 0,76 / 0,86 / 0,94 / 0,80 |
| Toàn lệnh sau khi nạp mô-đun | 16,37 | 10,51 |

Một lượt đồng thời khác mất 10,21 giây. Gọi trực tiếp `guard.merge_check` với ngân sách 15 giây
trả `closed` sau 9,73 giây, đúng SHA. Mẫu nhỏ chưa cho biết p95 hay thời gian toàn hook.
Chạy `python3 -m unittest tests.test_merge` để kiểm chờ mạng, máy chủ riêng, CI đỏ, thiếu chứng cứ và đổi head.
