# Kiểm tên hàm màu CSS sau #1558

Đợt 1 theo D-1025. Giữ nguyên chuỗi trong thông báo và chỉ so tên hàm theo chữ ASCII để không mở rộng tập tên hợp lệ sang ký tự Unicode gần giống.

- [x] `T-5964` Báo TOK002 với tên hàm màu viết hoa hoặc xen kẽ hoa thường, giữ ngoại lệ allow. (files: scripts/xt_checks/kind_tokens.py, tests/test_check_tokens.py, docs/autopilot/PLAN-harden-css-case.md, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_tokens`
