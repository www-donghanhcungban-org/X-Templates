# ADR-0199: Kiểm HEAD khi dọn nhánh

- **Trạng thái:** Đã chấp nhận ngày 2026-12-26 theo D-992. T-5913 triển khai tại `scripts/xt_postmerge.py` và `tests/test_postmerge.py`. Bổ sung [ADR-0196](0196-cleanup-after-merge.md).

## Bối cảnh

Giữa lúc liệt kê worktree và xóa ref có thể có checkout. Chỉ kiểm SHA không phát hiện việc chuyển nhánh tới cùng commit. Thử dựng lại ref sau khi xóa cho thấy người dùng có thể đã tạo commit không có cha.

## Quyết định

Mỗi worktree đã biết có một giao dịch Git giữ khóa HEAD. Giao dịch tại worktree hiện hành kiểm thêm SHA nhánh cần xóa. Chỉ gửi lệnh commit cho giao dịch này sau khi kiểm lại danh sách worktree dưới khóa. Khi không xác minh được, giữ nhánh. Giữ nhật ký dựng lại. Cờ xem trước và cờ tự động loại trừ nhau. Nếu danh sách PR mở chạm trần 200 thì chưa thể xác nhận nhánh rảnh.

## Phương án đã xét

[Tài liệu git update-ref](https://git-scm.com/docs/git-update-ref) (đọc 2026-12-26) mô tả cách kiểm ref tượng trưng và khóa các ref trong giao dịch. Thử nghiệm dùng kho Git tạm. Không chọn khóa tự tạo vì công cụ khác không tham gia giao thức. Không dựa vào bước phục hồi sau xóa để ngăn mất cha.

## Hệ quả và đường lùi

Khóa ref không điều phối toàn bộ lệnh checkout. Trên kho tạm, một checkout đã phân giải tên rồi chờ khóa có thể ghi HEAD sau khi giao dịch kết thúc. Worktree mới cũng có thể xuất hiện sau lần liệt kê. Không chạy dọn đồng thời với đổi nhánh hay tạo worktree. Ở kho có tác nhân Git chạy độc lập, đặt `cleanup_after_merge: off` và chỉ dọn khi kho rảnh. Khi Git thiếu hỗ trợ giao dịch cần thiết, nhánh có thể tích lại. Xem xét lại khi có cách điều phối cả vòng đời checkout.
