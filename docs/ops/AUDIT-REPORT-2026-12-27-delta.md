# Rà G7 ngày 27/12/2026

Nối [báo cáo ngày 26/12](AUDIT-REPORT-2026-12-26-delta.md). Đợt `eeefbd8d..dae82b43` ghi nhận AUD-HAR-1105…1111 trong [sổ audit](AUDIT-STATUS.md). D-995 và #1502 xử lý sáu mục đầu. AUD-HAR-1111 còn mở đến 28/02/2027. Khi thư mục của một worktree biến mất, công cụ vẫn giữ các nhánh khác.

Hai lượt rà độc lập chia 35 tệp trong `dae82b43..bc08419c` theo công cụ và hook, gói mẫu và kiểm tra tài liệu. Các ca dưới đây bổ sung cho kết quả #1502. Mức độ tính theo từng ca, không cộng lại các ID cũ.

## Tái hiện và sửa

1. 🔴 AUD-HAR-1105 (D-998). Trong worktree tạm, commit tệp tên có CR hoặc byte FF, đánh dấu assume-unchanged rồi sửa. Git báo sạch, hàm kiểm cho gỡ vì tên đã đổi khi đọc. Giữ worktree nếu danh sách index chứa LF hoặc U+FFFD. Có thể giữ thừa cả worktree sạch.
2. 🟠 AUD-HAR-1106 (D-996). Đặt hạn quét bằng 0 và đếm tiến trình. Lệnh đọc nhánh mặc định, origin và danh sách worktree vẫn chạy với hạn 60 giây. Sau sửa không khởi chạy tiến trình nào.
3. 🟠 AUD-HAR-1107 (D-998). Tạo nhánh có U+2028 giữa tên. Bộ đọc tách nhầm dòng và phát sinh ValueError. Nay chỉ tách tại LF.
4. 🟠 AUD-DATA-030 (D-997). Sau migrate trong PGlite, thay bảng audit_log bằng view cùng tên. Restore từng trả thành công dù mất bảng. Nay kiểm loại đối tượng như với sign_in_attempts.
5. 🟢 AUD-HAR-1112. Với 5.001 dòng từ chối Auto, thống kê chỉ lấy 5.000 dòng cuối. Sửa mô tả của auto_stats. Mẫu 24 dòng của #1503 không bị cắt.

## Bằng chứng và giới hạn

- `python3 scripts/xt.py audit plan` trả 0. Mốc cũ c00be5d bao gồm cả phạm vi báo cáo trước.
- Ba ca hồi quy ở tests.test_postmerge và tests.test_leftovers trả 1 trước sửa, 0 sau sửa. Bản sao tạm của web-app-ts chạy `pnpm exec vitest run test/backup.test.ts` từ 1 về 0, 26 ca đạt.
- `python3 -m unittest tests.test_check_i18n tests.test_check_trace` trả 0 với 72 ca. Chạy gộp guard gặp BUDGET, chạy riêng `env -u GIT_SSH_COMMAND python3 -m unittest -f tests.test_guard_worktree_evidence` trả 0 với 32 ca.
- `gh pr checks 1502` và `gh pr checks 1503` trả 0. Job 160699830479 chạy ma trận UI và ba đối chứng. Lượt Chromium cục bộ dùng Playwright 1.64.1, khác bản ghim 1.66.0.
- Chưa đo lại tải hoặc quét lại toàn bộ lịch sử bí mật tại máy. Chưa có dữ liệu đại diện cho D7/D30.
- `env -u GIT_SSH_COMMAND scripts/dev-task.sh gate-fast` trả 0. `python3 scripts/xt.py release-check` trả 1 khi đang ghi báo cáo. Ba mục chặn là verify, tree và review_debt. 69 lệnh blueprint, audit nghiêm ngặt, kiểm tra guard và diễn tập quay lui đều đạt. Cần kiểm lại trên main sau khi nhập bản sửa.

## Rà lại #1504

Hai lượt độc lập đọc phần sửa `bc08419c..3f044ccd`. Không phát hiện thêm lỗi trong phạm vi đã sửa.

- `env XT_GATE_RUN=1 python3 -B -m unittest tests.test_leftovers tests.test_postmerge tests.test_denials` trả 0 với 99 ca. Chạy trọn sweep_branches trên Git thật giữ được cả hai nội dung sửa với tên chứa CR và byte ngoài UTF-8.
- Chạy restore trực tiếp trên PGlite trả 0 cho ba phép kiểm. Bản nguyên vẹn có bảng audit_log rỗng. Xóa bảng hoặc thay bằng view cùng tên đều báo thiếu bảng.
- Phần còn lại gồm nhật ký thay đổi, bàn giao, quyết định D-996…998, báo cáo này và sổ audit. Mốc rà dùng commit trên main sau khi đối chiếu cây với đầu PR.
