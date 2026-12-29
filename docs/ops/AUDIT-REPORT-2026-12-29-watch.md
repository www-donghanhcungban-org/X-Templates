# Rà 13 nhóm sau #1555 ngày 29/12/2026

## Đối chiếu sau khi gộp #1556

`audit plan` ở `626d980b` chọn ARCH, SEC, CODE, TEST, DOC, XFEAT và HAR.
Sáu nhóm còn lại không có tệp đổi. `git diff --exit-code 336a283d 626d980b`
trả 0. Hai tệp mã và kiểm thử khớp phần đã rà độc lập. PLAN đánh dấu
T-5959, scope dẫn hai ID đến MergeWatchTest vì corpus chỉ xét quyết định
của cổng. CI qua cả lượt đầy đủ sau khi lượt nháp bị huỷ.
`python3 scripts/xt.py loop verify --all` trên main trả 0 cho Gate T-5959
và 69 lệnh blueprint. G7 trước khi cập nhật sổ chỉ còn nợ rà năm tệp.

## Phạm vi ban đầu

`audit plan` ở `769b0125` nhận diện 2.048 tệp. So với `28566ea6` có 12 tệp đổi.
Giữ mức rút gọn và các giới hạn của [lần rà trước](AUDIT-REPORT-2026-12-28-full.md).

- ARCH, CODE, TEST, CI, XFEAT và HAR. Rà độc lập đường đi từ ruleset qua
  phân loại check đến quyết định chờ. Đối chiếu tên lượt đầy đủ, đường dẫn
  workflow và SHA trên GitHub. Gate T-5958 qua 267 ca nhưng hai ca REST
  bổ sung dưới đây thất bại trên mã cũ.
- SEC và CFG. `gitleaks detect --redact --no-banner --log-opts=--all --source .`
  trả 0 trên 1.674 commit, không phát hiện bí mật. Cảnh báo sandbox của
  `doctor` còn nguyên. Lượt rà này chưa đo cô lập khi thiếu công cụ hệ thống.
- DOC. Đối chiếu README, ADR-0208 và PLAN với hành vi khi GitHub trả dữ liệu
  từng phần. Cả 69 lệnh blueprint qua trong `release-check`. Lần kiểm đầu
  chưa đạt G7 vì cây thay đổi, thiếu xác minh cuối và còn nợ rà.

- PERF, A11Y, DEP và DATA. Bộ kiểm `test_perf_trial`, `test_pack_prototype_a11y`,
  `test_pack_audit_exceptions`, `test_process_data`, `test_pack_dev_preflight`,
  `test_pack_ci_setup` và `test_app_catalog` qua 222 ca khi chạy lại.
  Lượt đầu gặp SystemExit ở test_candidate_in_tree_path_dir_tampered khi mã đang
  thay đổi. Chạy riêng trả 0. Chưa xác định nguyên nhân. Chưa đo tải thực,
  thử trình đọc màn hình hay đối chiếu cơ sở dữ liệu lỗ hổng trực tuyến.

## Hai lỗi cam

1. AUD-HAR-1131. Ghim quality cho app 15368, thêm quality đỏ từ app 99.
   Cổng loại check ngoài ruleset nhưng watch dừng ở fix.
2. AUD-HAR-1132. Huỷ cả quality và protection-guard bắt buộc ở lượt nháp.
   Watch dừng ở human trước khi thấy lượt đầy đủ.

[T-5959](../autopilot/PLAN-harden-watch-required.md) dùng cùng dữ kiện với cổng.
Thiếu check thật hoặc sai app vẫn phải dừng. Các ca dùng dữ liệu giả.
Hai kiểm thử mới đỏ trước sửa. Sau sửa, 15 ca MergeWatchTest và Gate T-5959 trả 0.
Rà độc lập sau sửa chạy lại 15 ca trên và 67 ca ở sáu lớp kiểm quyết định
gộp, nguồn bằng chứng, lượt CI, trạng thái và tổng hợp quality. Cả hai lệnh
và `git diff HEAD --check` trả 0. Không phát hiện thêm lỗi trong phần sửa.
