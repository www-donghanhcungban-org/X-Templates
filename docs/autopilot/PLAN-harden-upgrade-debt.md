# Trả nợ nâng cấp · D-1006

Pha harden, mốc 9c5dc220. Theo [kế hoạch tổng](PLAN-upgrade-2026-12-27.md).
Giữ nguyên quyền, chỉ dùng dữ liệu giả. Giữ nguyên tổng chi sau loại trùng.

- [x] `T-5925` Khi sổ có mã không thuộc PLAN hiện hành hoặc lưu trữ, chuyển chi phí sang chưa gán, kể cả khi trùng bản ghi. (files: scripts/xt_eng/cost_baseline.py, tests/test_cost_baseline.py) — Gate: `python3 -m unittest tests.test_cost_baseline`
- [x] `T-5926` Khi đổi tên giữa cấu hình và PLAN, xét cả hai chốt. Khi workflow mới xếp hàng, chặn merge dù lần trước xanh. Đối chiếu bảng trigger với Steward. (files: scripts/xt.py, scripts/xt_checks_rank.py, tests/test_merge.py, framework/11-autonomous-loop/stop-points-and-escalation.md) — Gate: `python3 -m unittest tests.test_merge`

Đối chiếu bổ sung tại `e48512ee` cho `scripts/xt_merge_actor.py` và `tests/test_merge_target_binding.py` bằng `python3 -m unittest tests.test_merge_actor tests.test_merge_target_binding`, 60 ca qua. Hạn chế HAR-812 còn mở khi GitHub chưa trả lần chạy mới sau cả hai lần đọc.

### AUD-HAR-812 · quan sát trực tiếp ngày 27/12/2026

Trên [PR #1522](https://github.com/www-donghanhcungban-org/X-Templates/pull/1522), sự kiện `ready_for_review`
trong `issues/1522/events` có mốc 16:49:39 UTC. Đọc `actions/runs?head_sha=3126ef575aacbc41832e6aa10fc28560dd14615e&per_page=100`
bằng `gh api`, lọc tên CI, sự kiện pull_request. Cả ba lần đọc trả 0. Giờ nhận dưới đây lấy từ `now` khi xử lý JSON tại máy.

| Giờ nhận UTC | Lượt CI quan sát được | Trạng thái |
|---|---|---|
| 16:49:32.804 | [52140284522](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52140284522) | Nháp đang chờ |
| 16:49:44.976 | 52140284522 | Chỉ thấy lượt nháp đang chạy |
| 16:49:50.790 | [52140323070](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52140323070) và 52140284522 | Lượt mới đang chờ, lượt nháp đã kết thúc |

GitHub ghi lượt mới được tạo lúc 16:49:41 UTC. Máy thấy lượt này sau khoảng 12 giây tính từ sự kiện,
trong khoảng chờ kiểm lại 30 giây của T-5926. Độ trễ mạng, thời điểm gửi yêu cầu và sai lệch đồng hồ
chưa được tách riêng. Mẫu này xác nhận lần đọc đầu có thể thiếu lượt mới. Chưa tái hiện nhánh trả `fix`
giả khi cả hai lần đọc đều thiếu lượt mới, nên giữ mục này mở.

## Đối soát công cụ audit sau #1520

- [x] `T-5934` AUD-HAR-1115 nhận workflow của các gói starter và managed trong cả danh sách CI và nhóm cần quét lại. Từ chối tệp ví dụ ngoài cấu trúc pack. (files: scripts/xt.py, tests/test_xt_cli.py) — Gate: `python3 -m unittest tests.test_xt_cli.PathGroupsTest`
- [x] `T-5935` AUD-CODE-027 khi sổ thiếu cột mức độ và có dòng nợ review, báo lỗi audit qua CLI, giữ chặn và không văng traceback. (sau: T-5934; files: scripts/xt.py, tests/test_next_step.py) — Gate: `python3 -m unittest tests.test_next_step`
