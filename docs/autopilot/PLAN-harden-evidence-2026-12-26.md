# PLAN — Sửa các phép kiểm sau rà G7 trên 648a5508

Giữ nguyên mốc đo và các kỳ chờ dữ liệu. Chỉ nhận bằng chứng có đối chứng độc lập. Mỗi sửa đổi chạy ca âm và ca hợp lệ.

- [x] `T-5908` Khóa đáp án feature, mức L4/L5 và danh sách cohort (cỡ M; files: tests/test_process_selection.py, tests/test_process_depth.py, tests/test_process_outcome.py) — Gate: `python3 -m unittest tests.test_process_selection tests.test_process_depth tests.test_process_outcome`
- [x] `T-5909` Đếm đúng lệnh kiểm trong registry (cỡ S; files: scripts/xt_registry_usage.py, tests/test_registry.py) — Gate: `python3 -m unittest tests.test_registry`
- [x] `T-5910` Dừng nhận thư khi mất kết nối (cỡ S; files: tests/smtp_sink.py, tests/test_smtp_sink.py) — Gate: `python3 -m unittest tests.test_smtp_sink`
- [x] `T-5911` Công bố bản sao lưu không ghi đè (cỡ M; files: framework/templates/packs/web-app-ts/, tests/test_pack_web_app.py) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [ ] `T-5912` Chỉ đóng pool một lần (cỡ M; files: framework/templates/packs/web-api-ts/, tests/test_packs.py) — Gate: `python3 -m unittest tests.test_packs`
