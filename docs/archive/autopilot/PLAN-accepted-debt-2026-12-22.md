# PLAN — Đóng nợ đỏ và cam đang `chấp nhận` (gộp vào 3.48.0)

## Tóm tắt

Chủ repo yêu cầu ngày 2026-12-22 (D-926): sửa đỏ và cam trước, gộp vào 3.48.0. Lô A không chạm `guard.py`. Lô B (`guard.py`) cần ADR nâng trần và rà độc lập. Không nới cổng, không hạ ngưỡng. Mỗi phát hiện có test hồi quy đỏ trước khi sửa.

Giữ `chấp nhận` (không đóng bằng mã): giới hạn phân tích tĩnh (AUD-SEC-126, 127, 373, 374, 406, 519, 522, 740, 832, 912, 913, 1020), chờ upstream (AUD-SEC-1030, 1031), cần Windows (AUD-HAR-622), tính năng chưa xây (AUD-HAR-391, 392, 689), việc đã thành lịch sử (AUD-HAR-221, AUD-TEST-1048, AUD-DOC-345).

## Việc

- [x] `T-5788` Giao việc song song: từ chối lượt cũ sau khi giao lại, tính tuổi theo giờ nhận của lượt hiện tại (AUD-HAR-1006, 1008, 1009) (files: scripts/xt_parallel.py, tests/test_parallel_scope.py, tests/test_worker_stateful.py) — Gate: `python3 -m unittest tests.test_parallel_scope tests.test_worker_stateful`
- [x] `T-5789` Adapter Codex/OpenCode: chính sách strict chặn thay vì cho qua, bắt đường dẫn `local:` (AUD-HAR-1027, 1028) (files: scripts/xt_adapter.py, tests/test_adapters.py, tests/test_adapter_conformance.py) — Gate: `python3 -m unittest tests.test_adapters tests.test_adapter_conformance`
- [x] `T-5790` Triển khai: ghi ý định canary trước khi chuyển lưu lượng, sửa danh sách biến môi trường (AUD-HAR-1019, 479, 480) (files: scripts/xt_deploy.py, tests/test_deploy_canary.py, tests/test_deploy_env.py, tests/test_deploy_env_allowlist.py) — Gate: `python3 -m unittest tests.test_deploy_canary tests.test_deploy_env tests.test_deploy_env_allowlist`
- [x] `T-5791` Gói mẫu: bộ kiểm ngoại lệ phụ thuộc đỏ khi không đọc được giá trị (AUD-DEP-037) (files: framework/templates/packs/web-api-ts/, tests/test_pack_audit_exceptions.py) — Gate: `python3 -m unittest tests.test_pack_audit_exceptions`
- [x] `T-5792` Bằng chứng CI và cổng merge: khoá check thêm suite, so đường dẫn không phân biệt hoa thường; `validate --stale` đọc đủ ngày nguồn; runbook dùng GitHub App (AUD-HAR-617, 487, AUD-DOC-228, AUD-CI-044) (files: scripts/xt.py, scripts/xt_checks_rank.py, tests/test_merge.py, tests/test_xt.py, docs/ops/RUNBOOK-PR-STEWARD.md) — Gate: `python3 -m unittest tests.test_merge tests.test_xt`
- [x] `T-5793` Lô `guard.py` sau ADR nâng trần (AUD-HAR-595, 596, 600, 601, 452, 453, 488, 615, 924, AUD-SEC-128, 518) (sau: T-5792) (files: .claude/hooks/guard.py, tests/test_hooks.py, docs/adr/) — Gate: `python3 -m unittest tests.test_hooks`
- [x] `T-5795` Lỗi tìm ra khi rà #1392…#1396: adapter đọc thư mục chạy lệnh của mọi host, sửa đỏ oan của bộ kiểm ngoại lệ, sửa chữ tài liệu (AUD-HAR-1072) (files: scripts/xt_adapter.py, tests/test_adapters.py, tests/test_pack_audit_exceptions.py) — Gate: `python3 -m unittest tests.test_adapters tests.test_pack_audit_exceptions`
- [x] `T-5794` Đóng hàng trong sổ audit, rà độc lập, dời mốc quét và lập lại GO-NO-GO 3.48.0 (sau: T-5788, T-5789, T-5790, T-5791, T-5793, T-5795) (files: docs/ops/, PROGRESS.md) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict`
