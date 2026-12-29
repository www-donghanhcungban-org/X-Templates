# Rà sau khi gộp T-5941 đến T-5945

Ngày 29/12/2026, hai lượt rà độc lập chỉ đọc bao phủ 21 tệp trong `65bd2efa..49e13ed4`.
Một lượt rà mã và test, lượt kia rà tài liệu và tệp ghim. Giữ mức rút gọn của
[13 nhóm](AUDIT-REPORT-2026-12-28-full.md). Trên cây trước sửa, `python3 scripts/xt.py loop verify --all`
trả 0 cho 5 Gate và 69 lệnh blueprint. Hai ca dưới đây giải thích vì sao vẫn cần sửa theo D-1012.

## Hai phát hiện cam

- **AUD-DATA-032** (DATA, CODE, TEST, XFEAT, ARCH). Tạo kế hoạch A, ngắt giao dịch B sau khi tạo
  journal, rồi áp A vào B. Trên `49e13ed4` CLI trả 2 thay vì 1. Tại `4aee9879` trình cài kiểm journal,
  gốc rồi biên nhận theo [đặc tả](../specs/SPEC-upgrade-by-scale.md). Ca mới nhận
  `RECOVERY_REQUIRED` trước và `STALE_PLAN` sau phục hồi. Chạy lại độc lập 6 test StaleTest đạt.
- **AUD-DOC-380** (DOC, DEP, CI, CFG). Test mô phỏng thiếu thư viện xác nhận script dừng ngoài CI.
  `4aee9879` thêm bước cài cho máy dev Linux được hỗ trợ. Không thay ghim, quyền hay hành vi CI.
  Chưa cài gói hệ thống thật trên máy dev.

## Đối chiếu sổ và hiệu năng

**AUD-HAR-1125** (HAR, DOC). #1539 sửa lý do miễn và mô tả Chromium. Lệnh
`python3 scripts/xt.py release-verify --tag v3.52.0` trả 0. Danh sách tài sản thiếu
`checksums.txt`, nên [PRF-CLI-008](../../BLUEPRINT-BACKLOG.md) vẫn chưa đạt.
#1540 sửa dữ liệu cũ trên dashboard, 14 test danh mục đạt. Đã đồng bộ ba hàng trong [sổ](AUDIT-STATUS.md).

**AUD-PERF-040** (PERF, A11Y). Đo hàm lấy danh mục, không đo trình duyệt. Mỗi bản chạy trong
một tiến trình Python riêng trên cùng máy, tại gốc checkout. Dùng `ctx(Path("framework").resolve())`
từ `tests.test_app_catalog`. Lặp 11 lần, mỗi lần xoá `api_catalog._CACHE`, gọi `api_catalog._catalog(ctx)`
hai lần liên tiếp, đo từng lần bằng `perf_counter_ns`. Cả 44 phản hồi đều có 22 nhóm.

| Bản | Trung vị nạp đầu | Trung vị đọc lại |
|---|---:|---:|
| ad9b5898 | 72,61 ms | 3,53 ms |
| 49e13ed4 | 79,16 ms | 4,30 ms |

Đọc lại tăng 0,77 ms trong mẫu này, vẫn nhanh hơn nạp đầu khoảng 18 lần. Máy có tải khác.
Chưa đo p95, tải đồng thời hoặc khả năng tiếp cận giao diện.

**SEC**. T-5946 vẫn chờ môi trường được phép quét lịch sử. Không suy rộng kết quả sang x-shop,
không ký G7 hoặc phát hành trong đợt này.
