# Kiểm đầu vào ghi công sau #1558

- [x] `T-5968` D-1032. Kiểm tên khác hoa thường và đường qua liên kết trên Windows. (files: scripts/xt_checks/kind_credits.py, tests/test_check_credits.py, docs/autopilot/, docs/ops/, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_credits`

Đợt 1 theo D-1025. Đếm đường dẫn tuyệt đối riêng biệt, giữ cách viết đầu tiên khi báo lỗi. Hai vị trí khác nhau cần hai dòng ghi công kể cả khi trùng hậu tố nhiều thành phần.

- [x] `T-5965` Kiểm đầu vào lặp và hậu tố mơ hồ của CRD001. (files: scripts/xt_checks/kind_credits.py, tests/test_check_credits.py, docs/autopilot/PLAN-harden-credits-overlap.md, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_credits`
