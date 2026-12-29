# Chờ đủ CPU trước khi chạy việc nặng

Theo D-1014 và [ADR-0206](../adr/0206-wait-for-cpu.md), khung và bản cài dùng chung ô CPU.
Kiểm cả khi chờ qua hạn cũ, đổi thư mục tạm, có tải ngoài, cha dừng hoặc tiến trình giữ ô trả thiếu.

- [x] `T-5950` Chờ đủ ô và đủ CPU khi đo được, tránh gom lồng, không chạy khi nhận thiếu ô. (files: scripts/xt_slots.py, scripts/xt_verify_pool.py, scripts/dev-task.sh, tests/test_slots.py, tests/test_verify_parallel.py, tests/test_dev_task_parallel.py, AGENTS.md, framework/templates/AGENTS.md, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_slots tests.test_verify_parallel tests.test_dev_task_parallel`
- [x] `T-5951` Đồng bộ đoạn XT_SLOTS của README với ADR-0206 sau khi guard chặn thao tác ghi tài liệu. (files: README.md) — Gate: `python3 scripts/check-links.py`
