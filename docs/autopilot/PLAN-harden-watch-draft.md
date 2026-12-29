# Theo dõi CI sau khi PR rời trạng thái nháp

Pha harden theo D-1023 và [ADR-0208](../adr/0208-watch-draft.md). Giữ nguyên giới hạn
chờ, kết luận của `merge-check` và `pr next`, quyền, job và điều kiện của CI.

- [x] `T-5958` AUD-HAR-812 kiểm nhiều lần chỉ thấy lỗi CI nháp, lỗi thật cùng lúc, lượt đầy đủ, sai PR hoặc SHA và hết hạn. (files: scripts/xt.py, scripts/xt_checks_rank.py, tests/test_merge.py, .github/workflows/ci.yml, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_merge tests.test_ci.QualityAggregateTest`
