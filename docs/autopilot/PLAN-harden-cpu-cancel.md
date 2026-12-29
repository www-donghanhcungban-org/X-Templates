# Chờ CPU và dừng hàng đợi khi huỷ

Theo D-1018 và D-1019, xử lý bốn phát hiện trong [báo cáo sau #1549](../ops/AUDIT-REPORT-2026-12-29-queues.md).
Giữ đủ ô khi xử lý việc nặng và ngừng nhận việc mới trước khi đợi việc đang chạy kết thúc.

- [x] `T-5953` Dùng khoá tệp Windows khi thiếu fcntl và chia ô giữa các nhóm gate-par. (files: scripts/xt_slots.py, scripts/dev-task.sh, tests/test_slots.py, tests/test_dev_task_parallel.py, tests/test_hooks.py, docs/adr/0207-cpu-and-cancel.md; exec: deep) — Gate: `python3 -m unittest tests.test_slots tests.test_dev_task_parallel tests.test_hooks.DevTaskGateParTest`
- [x] `T-5954` Huỷ hàng đợi đọc PR, Gate chờ ô và lần chạy lại khi ngắt bể luồng. (files: scripts/xt_verify_pool.py, scripts/xt_merge_intent.py, tests/test_verify_parallel.py, tests/test_merge.py, tests/fixtures/autonomy/scope.json, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_verify_parallel tests.test_merge.MergeRequiredEvidenceTest`
