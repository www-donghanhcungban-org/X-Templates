# Kiểm tên cột SRM sau #1558

Khi tích hợp nhánh cục bộ `c4513b66`, chuyển số việc trùng T-5964 sang T-5966 để giữ ID đã gộp ở #1561. Kiểm lại trên nền #1562.

- [x] `T-5967` D-1031. Kiểm tệp và thư mục Windows, giữ ranh giới root. Phân biệt thẻ HTML với văn bản đã thoát trong bản dịch. (files: scripts/xt_checks/, tests/, docs/ops/, docs/autopilot/, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_llms_txt tests.test_check_i18n tests.test_check_srm tests.test_check_credits`

- [x] `T-5966` D-1030. Kiểm đường dẫn chồng nhau và srcdoc trong giá trị thuộc tính sau #1558. (files: scripts/xt_checks/kind_credits.py, scripts/xt_checks/kind_i18n.py, tests/test_check_credits.py, tests/test_check_i18n.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_credits tests.test_check_i18n`

D-1029. Hai cột `unit_id` và ` unit_id` khiến giá trị sau ghi đè giá trị trước khi đọc CSV. Kiểm cả hai thứ tự và giữ trường hợp tên duy nhất có khoảng trắng.

- [x] `T-5963` Báo SRM000 khi tiêu đề trùng sau chuẩn hoá. (files: scripts/xt_checks/kind_srm.py, tests/test_check_srm.py, docs/autopilot/, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_check_srm`
