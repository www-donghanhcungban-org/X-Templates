# Kiểm tên cột SRM sau #1558

- [x] `T-5964` D-1030. Kiểm đường dẫn chồng nhau và srcdoc trong giá trị thuộc tính sau #1558. (files: scripts/xt_checks/kind_credits.py, scripts/xt_checks/kind_i18n.py, tests/test_check_credits.py, tests/test_check_i18n.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_credits tests.test_check_i18n`

D-1029. Hai cột `unit_id` và ` unit_id` khiến giá trị sau ghi đè giá trị trước khi đọc CSV. Kiểm cả hai thứ tự và giữ trường hợp tên duy nhất có khoảng trắng.

- [x] `T-5963` Báo SRM000 khi tiêu đề trùng sau chuẩn hoá. (files: scripts/xt_checks/kind_srm.py, tests/test_check_srm.py, docs/autopilot/, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_srm`
