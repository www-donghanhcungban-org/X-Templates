# Trả nợ nâng cấp · D-1006

Pha harden, mốc 9c5dc220. Theo [kế hoạch tổng](PLAN-upgrade-2026-12-27.md).
Giữ nguyên quyền, chỉ dùng dữ liệu giả. Giữ nguyên tổng chi sau loại trùng.

- [x] `T-5925` Khi sổ có mã không thuộc PLAN hiện hành hoặc lưu trữ, chuyển chi phí sang chưa gán, kể cả khi trùng bản ghi. (files: scripts/xt_eng/cost_baseline.py, tests/test_cost_baseline.py) — Gate: `python3 -m unittest tests.test_cost_baseline`
- [x] `T-5926` Khi đổi tên giữa cấu hình và PLAN, xét cả hai chốt. Khi workflow mới xếp hàng, chặn merge dù lần trước xanh. Đối chiếu bảng trigger với Steward. (files: scripts/xt.py, scripts/xt_checks_rank.py, tests/test_merge.py, framework/11-autonomous-loop/stop-points-and-escalation.md) — Gate: `python3 -m unittest tests.test_merge`

Đối chiếu bổ sung tại `e48512ee` cho `scripts/xt_merge_actor.py` và `tests/test_merge_target_binding.py` bằng `python3 -m unittest tests.test_merge_actor tests.test_merge_target_binding`, 60 ca qua. Hạn chế HAR-812 còn mở khi GitHub chưa trả lần chạy mới sau cả hai lần đọc.

## Đối soát công cụ audit sau #1520

- [x] `T-5934` AUD-HAR-1115 nhận workflow của các gói starter và managed trong cả danh sách CI và nhóm cần quét lại. Từ chối tệp ví dụ ngoài cấu trúc pack. (files: scripts/xt.py, tests/test_xt_cli.py) — Gate: `python3 -m unittest tests.test_xt_cli.PathGroupsTest`
- [x] `T-5935` AUD-CODE-027 khi sổ thiếu cột mức độ và có dòng nợ review, báo lỗi audit qua CLI, giữ chặn và không văng traceback. (sau: T-5934; files: scripts/xt.py, tests/test_next_step.py) — Gate: `python3 -m unittest tests.test_next_step`
