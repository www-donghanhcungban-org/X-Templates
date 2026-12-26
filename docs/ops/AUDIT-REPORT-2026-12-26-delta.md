# Rà G7 ngày 26/12/2026

Phạm vi `c00be5dc..eeefbd8d`. Cổng phát hành đếm 182 tệp ngoài tài liệu. Ba lượt đọc độc lập chia theo công cụ và harness, gói mẫu và CI, kiểm thử và tài liệu. Mỗi lỗi dưới đây có lượt tái hiện riêng từ người rà cụm khác.

## Tái hiện và thứ tự sửa

1. 🔴 AUD-HAR-1101. Đăng ký parser của `scripts/xt_postmerge.py`, thay `enabled` bằng True và `run` bằng spy trả Report rỗng. Truyền cả `--dry-run --auto`. Lệnh trả 0 và truyền False cho tham số xem trước. Không xóa thật.
2. 🟠 AUD-HAR-1102. Giả lập 201 PR mở. Đặt nhánh đã có PR merge đúng tip làm base của PR cuối. Cắt phản hồi theo giới hạn 200 của lệnh gh. Chạy `sweep_branches` ở chế độ xem trước thấy nhánh trong danh sách dọn. Bỏ một PR đứng trước thì nhánh được giữ.
3. 🟠 AUD-DATA-027. Trong PGlite rỗng, gọi `restore` với hàm nạp chạy migrate rồi xóa bảng `sign_in_attempts`. Hàm trả danh sách số dòng dù sổ ghi đủ ba migration và truy vấn to_regclass trả null. Giữ đường nâng cấp bản sao trước 0003.
4. 🟠 AUD-CI-062. Giữ socket nghe trên cổng ngẫu nhiên của loopback, truyền cổng đó vào `listening` của `tests_e2e/pack_proxy.py`. Hàm `running` vào thân context trước khi tiến trình con bind thất bại. Chưa có bằng chứng cả bài HTTPS có thể qua sai.

5. 🟢 AUD-TEST-1077. Thay phiếu bằng dấu cách trong mẫu T-5904 vẫn cho kết quả đủ kỳ để xét. Nhóm khung xử lý trước D7.

## Bằng chứng và giới hạn

Các lượt kiểm riêng chạy 58 ca process và SMTP, kiểm liên kết và 34 cặp màu trên mỗi bộ van-hanh, am, thoang. Tất cả trả 0.

- `python3 scripts/xt.py audit plan --status docs/ops/AUDIT-STATUS.md` trả 0. Mười hai nhóm cần quét lại, CFG không có diff theo bộ lọc. Rà các giao điểm giữa cấu hình, hook, CI và gói mẫu.
- `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --json` trả 0. Có 65 MUST đạt và 5 miễn trừ, không có MUST mở. `loop verify --all` trả 0 với 18 Gate và 69 lệnh blueprint. `release-check` trả 1 vì nợ rà.
- `gh pr checks 1495` cho thấy quality, coverage, gitleaks, dep-audit và pack-npm-audit đạt. Guard từ chối lệnh gitleaks cục bộ do không nhận diện tham số. Chưa biết kết quả quét lại toàn lịch sử tại máy này.
- Chưa đo lại tải và khả năng tiếp cận bằng k6, Lighthouse hoặc axe. Sổ cũ giữ nguyên các hạn và người phụ trách. Kết quả thử nghiệm D7/D30 chưa có dữ liệu đại diện.
