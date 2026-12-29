# Chờ CI nháp theo check bắt buộc

Pha harden theo D-1024, giữ nguyên cổng merge và hạn chờ của ADR-0208.

- [x] `T-5959` Kiểm ghim ứng dụng, huỷ toàn bộ lượt nháp và thiếu check thật. (files: scripts/xt.py, scripts/xt_checks_rank.py, tests/test_merge.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_merge tests.test_ci.QualityAggregateTest`
