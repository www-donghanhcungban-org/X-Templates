# Cách ly các lần kiểm guard

D-1005, pha harden. Trên 29f38148, kiểm A3 dưới /tmp có 13 lỗi và chạy
test lỗi hook trước PreBashGuardTest có 5 lỗi. Mục tiêu là 0 lỗi ở cả hai
vị trí và cả hai thứ tự. Giữ chính sách, hạn giờ, các lệnh thử và cổng CI.
Đọc thẳng mã nguồn như cũ, kiểm cả khi đã có mô-đun khác và khi nạp dở.

- [x] `T-5924` Khi adapter nạp guard của dự án, kết thúc hoặc gặp lỗi đều trả lại mô-đun ban đầu. Khi đổi chỗ checkout, A3 vẫn kiểm thư mục cha ngoài dự án và ngoài vùng tạm (AUD-HAR-926). (files: scripts/xt_adapter.py, tests/test_adapters.py, tests/test_guard_signoff11.py, docs/autopilot/DECISIONS.md, docs/ops/AUDIT-STATUS.md, CHANGELOG.md, PROGRESS.md) — Gate: `python3 -m unittest tests.test_adapters.AdapterHostTest tests.test_guard_signoff11.A3RunnerChdirTest tests.test_hooks.PreBashGuardTest`
