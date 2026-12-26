# PLAN — Giữ nhánh khi bằng chứng merge không còn đúng

Rà G7 trên 648a5508. Xác minh kho theo origin và quan hệ tổ tiên không dùng lịch sử thay thế. Chỉ xóa đúng SHA đã kiểm, giữ khi trạng thái đổi. Đối chứng bằng kho tạm và dữ liệu PR giả.

- [x] `T-5906` Chặn xóa nhánh theo sai kho, sai lịch sử hoặc sai SHA (cỡ L; files: scripts/xt_postmerge.py, tests/test_postmerge.py, CHANGELOG.md, docs/ops/AUDIT-STATUS.md, tests/fixtures/autonomy/scope.json) — Gate: `python3 -m unittest tests.test_postmerge`
