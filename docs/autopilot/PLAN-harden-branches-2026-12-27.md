# Đối chiếu nhánh còn dở sau #1513

Giữ chính sách hiện hành (ADR-0194), đối chiếu các nhánh với `ed691c48`.
AUD-SEC-1051 cần kiểm đích ghi thực và giữ lệnh chỉ đọc qua liên kết.
Kiểm cả hai chính sách, đường dẫn tương đối, biến, chuyển thư mục và biến thể tạo liên kết.
Không bật quyền merge mới, không xoá lịch sử, không nới trần hoặc cổng.

- [x] `T-5914` Sửa AUD-SEC-1051 và kiểm hồi quy hai chính sách (cỡ M; files: .claude/hooks/guard.py, tests/test_guard_strict.py, tests/fixtures/autonomy/guard.json) — Gate: `python3 -m unittest tests.test_guard_strict tests.test_green_shell tests.test_green_gh tests.test_signoff2_scripts tests.test_audit_dot4_har`
- [x] `T-5915` Đối chiếu nhánh, ghi căn cứ và phần giữ lại (sau: T-5914; files: PROGRESS.md, docs/ops/BRANCHES-2026-12-27.md) — Gate: `python3 scripts/xt.py checks`
