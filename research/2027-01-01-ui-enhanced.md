# Đối chiếu UI/UX ngày 2027-01-01

Phạm vi là chính sách, quy trình lựa chọn, skill, token, mẫu giao diện, công cụ kiểm và cách lưu bằng chứng.
Quy tắc áp dụng nằm ở [accessibility.md](../framework/06-design-ux/accessibility.md). D-1051.

## Nguồn và giới hạn

- [Danh mục Knowns UI](https://knowns-ui.com/components) có 478 URL sau khi loại thẻ trùng.
  Trong 314 mục miễn phí, 244 tên khớp registry v0.20.0 và 70 thuộc Agent CLI. 12 mục miễn phí có biến thể trả phí.
  [29 kỹ năng](https://knowns-ui.com/skills) gồm 16 gói có mã chạy và 13 hướng dẫn.
- [Registry công khai](https://github.com/knowns-dev/knowns-ui/blob/543d172cff873f8ac4d1358ef87c6bc495e167cc/registry.json)
  có 301 tên, 530 đường dẫn tệp khác nhau. So với [v0.18.0](https://github.com/knowns-dev/knowns-ui/blob/365d27e121b21fd0077788fcb11b3f5508ac174e/registry.json)
  thêm math, dither-seasons, app-card, compare-table và listing-editor. Ghi nguồn và lưu diff khi nhập mã vì URL phụ thuộc có thể đổi.
- [stored](https://github.com/www-donghanhcungban-org/stored/blob/c2506f7fafae253029abe661b6ed90d59b71dfd4/data/projects.json)
  có 341 hồ sơ mục 06 trong 2.859 bản ghi. Kho đánh dấu 291 hồ sơ đọc tài liệu và 50 đọc mã.
  Có 105 thư viện, 56 hồ sơ skill, 50 công cụ thiết kế, 21 bộ kiểm và 15 hồ sơ giao diện agent.
  Không suy ra đã chạy các gói này từ nhãn của kho.

## Thử lại trước khi chọn thành phần

Chromium 161, chữ gốc 16 px, thu phóng 100%, giảm chuyển động. Dò elementFromPoint theo chiều dọc
qua tâm nút tại [Button](https://knowns-ui.com/docs/button) và [Approval Prompt](https://knowns-ui.com/docs/approval-prompt).
Mỗi ô dưới đây là chiều cao tính bằng CSS px.

| Điều khiển | Rộng 1366, chuột | Rộng 390, mô phỏng cảm ứng |
|---|---:|---:|
| Save changes và Secondary | 32 | 40 |
| Large | 36 | 44 |
| Approve và Deny | 32 | 44 |

Cả 10 phép đo đều dưới mục tiêu nội bộ cho web. Chưa thử trên máy thật, chưa đánh giá toàn thư viện.
Khi nhập thành phần, kiểm lại lớp kích thước ghi đè, nhãn tiếng Việt dài, tương phản và vùng nhận trỏ sau khi dựng.
[Phép đo màu của stored](https://github.com/www-donghanhcungban-org/stored/blob/c2506f7fafae253029abe661b6ed90d59b71dfd4/skills/kho-thiet-ke-ui/scripts/tuong_phan.py)
và [hướng dẫn của Knowns](https://github.com/knowns-dev/knowns-ui/blob/543d172cff873f8ac4d1358ef87c6bc495e167cc/skills/knu-accessibility/SKILL.md)
chưa kiểm hết các ngưỡng nâng cao của khung.

## Những gì cần giữ khi chuyển giao

- Chọn vai trò màu theo ngữ cảnh, kiểm token lẫn trạng thái dựng thật. So sánh màu trước khi làm tròn.
- Kiểm điều hướng, phóng chữ, thao tác thay kéo, giảm chuyển động, lỗi và hồi phục xuyên luồng.
- [Run store](https://github.com/knowns-dev/knowns-ui/blob/543d172cff873f8ac4d1358ef87c6bc495e167cc/registry/knowns/lib/knowns/run.ts)
  gom nhiều góc nhìn vào một nguồn sự kiện. Yêu cầu cùng ID có thể thay bản ghi đã duyệt.
  Giữ thẩm quyền ở máy chủ, thử gửi lặp, sai quyền, hủy và kết quả một phần.
- Với [dịch vụ công tại Việt Nam](https://mst.gov.vn/dich-vu-cong-truc-tuyen-chuyen-tu-co-dich-vu-sang-su-dung-thuc-chat-197261202110042236.htm)
  đối chiếu toàn văn TCVN 14656:2026 theo phạm vi. Dùng [ISO 9241-222:2026](https://www.iso.org/standard/88373.html)
  để tự đánh giá quy trình. Chưa kiểm từng điều khoản trả phí.
