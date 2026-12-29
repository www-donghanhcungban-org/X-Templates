# Đối chiếu việc còn dở ngày 29/12/2026

Theo D-1017, đối chiếu từng đầu nhánh với lịch sử của `9eef0357` và từng bản nháp
với bản đã gộp. Giữ nguyên ref, quyền và nội dung của các worktree khác.

- [x] `T-5952` Ghi chứng cứ cho 25 mục, kiểm tra tra cứu quy trình, liên kết và phạm vi bảo vệ của hook. (files: docs/ops/BRANCHES-2026-12-27.md, PROGRESS.md, docs/autopilot/DECISIONS.md, docs/autopilot/PLAN-harden-leftovers.md) — Gate: `python3 -m unittest tests.test_find_workflow tests.test_workflow_catalog tests.test_guard_strict.LinkedTargetTest tests.test_hook_matchers.DoctorCoverageTest`
