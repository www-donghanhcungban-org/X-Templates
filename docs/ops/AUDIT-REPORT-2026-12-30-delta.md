# Rà sau #1560 ngày 30/12/2026

`python3 scripts/xt.py audit plan` trả 0 tại `aa62ad3f`. So với `626d980b`
có 36 tệp đổi. Sáu nhóm không có tệp cần quét lại. Giữ mức rút gọn của
[lần rà trước](AUDIT-REPORT-2026-12-29-watch.md).

- ARCH, SEC, XFEAT và HAR. Đối chiếu đường chuyển thao tác xoá và đổi tên
  thành kiểm đường ghi và kiểm gỡ nguồn. Bộ adapter và conformance chạy
  77 ca, exit 0, bỏ qua một ca. Bảy cấu hình còn thiếu phiên thật.
- DOC. Đối chiếu hướng dẫn thao tác tệp và phạm vi bằng chứng T-5961,
  T-5962. Còn 28 tham chiếu hạn hỗ trợ và 114 tham chiếu luật cần kiểm lại.
- CODE và TEST. Rà độc lập 18 tệp mã và kiểm thử. Tám bộ kiểm tĩnh và
  tương đương công cụ qua 266 ca, exit 0. Phát hiện hai lỗi cam và một lỗi
  xanh trên dữ liệu ngoài bộ kiểm cũ.

## Tái hiện và kiểm lại

1. AUD-CODE-114. Với tiêu đề `variant,unit_id, unit_id`, cho năm mã lặp ở
   hai nhóm, cột cuối chứa mã riêng. Bộ kiểm không báo giao nhau. T-5963
   yêu cầu SRM000 ở cả hai thứ tự cột.
2. AUD-CODE-115. Đưa cùng ảnh vào danh sách hai lần, bảng ghi tên ảnh
   một lần. CRD001 báo sai. T-5964 giữ kiểm hai ảnh khác thư mục cùng tên.
3. AUD-CODE-116. Đặt chữ `srcdoc = value` trong title của iframe. LOC005
   báo sai cả khi có dấu nháy mã hoá. Kiểm đối chứng thêm thuộc tính thật.

Các ca mới đỏ trước sửa. Sau sửa ở `7ecaa44e`, hai Gate của
[kế hoạch](../autopilot/PLAN-harden-srm-header.md) và
`scripts/dev-task.sh gate-fast` trả 0. Rà lại độc lập chạy riêng
`python3 -B -m unittest tests.test_check_i18n.HtmlTest` qua 9 ca.
Trên mốc main, `loop verify --all` trả 0 cho một Gate và 69 lệnh blueprint.
`release-check` trả 1 vì còn nợ rà. Cần kiểm lại sau gộp.
