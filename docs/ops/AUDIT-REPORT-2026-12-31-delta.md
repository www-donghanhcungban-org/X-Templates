# Rà thay đổi trước G7 ngày 31/12/2026

Tại `f5d2fd5c`, G7 ghi nhận 38 tệp ngoài tài liệu. `audit plan` yêu cầu rà
ARCH, SEC, CODE, TEST, XFEAT từ `1a688782`, HAR từ `aa62ad3f` và DOC từ
`facd0d39`. Giữ mức rút gọn. Sáu nhóm còn lại giữ mốc cũ.

## Phạm vi và bằng chứng

- ARCH, SEC, CODE và XFEAT. Rà độc lập đường đi của chính sách gộp từ
  guard, ứng dụng, hàng đợi và steward đến `_merge_eval`. Cấu hình đọc
  từ commit đích. Khi có check bắt buộc, kiểm ứng dụng và trạng thái bỏ
  qua vẫn áp dụng. Đối chiếu job `quality` trong mẫu với hai tệp cấu hình.
  Cụm này chạy 26 ca trên Linux, exit 0.
- HAR, SEC và TEST. Cụm thứ hai rà hook, danh sách biến môi trường deploy,
  hai tệp bằng chứng, 12 tệp test Python và một tệp kiểm trình duyệt.
  14 ca hồi quy và 3 ca luồng qua. ShellCheck và mô phỏng tranh lượt
  bằng SQLite trả 0. CI #1576 qua verify-render.
- DOC. Đối chiếu hướng dẫn ghép lại blueprint, đo hiệu năng, quy trình
  steward và điều kiện nhận job kiểm mã với SPEC và thay đổi CLI.
  `blueprint-status BLUEPRINT.md --json` trả 0, 65 MUST đã làm,
  5 miễn trừ, không có MUST mở. Quyết định tiếp nhận issue ở ADR-0209
  chưa bật F-113.

## Xác minh đối kháng và sửa

AUD-CODE-119 (cam) mở rộng ca AUD-HAR-1111. Trên Git Windows, xoá thư
mục worktree nhưng giữ hồ sơ quản trị làm nhánh khác đã gộp bị giữ lại.
Git ghi dấu / trong gitdir còn đường dẫn native dùng dấu gạch ngược.
Ca `test_missing_worktree_preserves_branch_and_checks_admin_state` thất bại
trên Windows. Ca độc lập `test_windows_gitdir_keeps_exact_case` thất bại
trên Linux trước sửa. Sau D-1039, cả hai qua trên Python Windows. Vẫn
so byte toàn đường dẫn, yêu cầu duy nhất một bản ghi và giữ kiểm tra
rebase, bisect.

Sau #1580, `git diff --exit-code 97e9b59b 13955f9a --stat` trả 0. Cây đã gộp
trùng với bản sửa đã kiểm. Mốc rà chung vẫn là `f5d2fd5c`. Các thay đổi
sau mốc này cần được tính trong lần rà kế tiếp.

## Giới hạn

`doctor --json` trả 0 kèm cảnh báo sandbox có thể không hoạt động nếu thiếu
công cụ. Chưa xác minh tên ngắn 8.3 của HAR-622. Không đo lại hiệu năng,
không kiểm lại URL ngoài và không chạy hệ thống nhận issue thật.
