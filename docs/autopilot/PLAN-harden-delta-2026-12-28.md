# Rà sau #1526 · D-1009

Mốc d6816d4b. Dùng dữ liệu giả, không thay quyền hay hạ ngưỡng. Sửa bốn lỗi của cùng đợt rà D-1006 trước khi dời mốc.

- [x] `T-5936` Giữ chờ khi có suite mới dù check cùng tên sai app. (files: scripts/xt_checks_rank.py, tests/test_merge.py) — Gate: `python3 -m unittest tests.test_merge tests.test_merge_actor tests.test_merge_target_binding`
- [x] `T-5937` Loại mã lạ khỏi độ phủ mọi lớp và nhận PLAN.md sau khi đổi vòng. (files: scripts/xt_eng/cost_baseline.py, scripts/xt_cost_ingest.py, tests/test_cost_baseline.py) — Gate: `python3 -m unittest tests.test_cost_baseline tests.test_cost_ingest`
- [x] `T-5938` Không làm mất dấu hiệu đồng khóa bỏ dấu, không cộng điểm trùng. (files: scripts/xt_find.py, tests/test_find_workflow.py) — Gate: `python3 -m unittest tests.test_find_workflow tests.test_workflow_catalog`
