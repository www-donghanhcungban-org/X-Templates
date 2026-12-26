# Rà G7 ngày 26/12/2026

Phạm vi `c00be5dc..eeefbd8d`. Cổng phát hành đếm 182 tệp ngoài tài liệu. Ba lượt đọc độc lập chia theo công cụ và harness, gói mẫu và CI, kiểm thử và tài liệu. Mỗi lỗi dưới đây có lượt tái hiện riêng từ người rà cụm khác.

## Tái hiện và thứ tự sửa

1. 🔴 AUD-HAR-1101. Đăng ký parser của `scripts/xt_postmerge.py`, thay `enabled` bằng True và `run` bằng spy trả Report rỗng. Truyền cả `--dry-run --auto`. Lệnh trả 0 và truyền False cho tham số xem trước. Không xóa thật.
2. 🟠 AUD-HAR-1102. Giả lập 201 PR mở. Đặt nhánh đã có PR merge đúng tip làm base của PR cuối. Cắt phản hồi theo giới hạn 200 của lệnh gh. Chạy `sweep_branches` ở chế độ xem trước thấy nhánh trong danh sách dọn. Bỏ một PR đứng trước thì nhánh được giữ.
3. 🟠 AUD-DATA-027. Trong PGlite rỗng, gọi `restore` với hàm nạp chạy migrate rồi xóa bảng `sign_in_attempts`. Hàm trả danh sách số dòng dù sổ ghi đủ ba migration và truy vấn to_regclass trả null. Giữ đường nâng cấp bản sao trước 0003.
4. 🟠 AUD-CI-062. Giữ socket nghe trên cổng ngẫu nhiên của loopback, truyền cổng đó vào `listening` của `tests_e2e/pack_proxy.py`. Hàm `running` vào thân context trước khi tiến trình con bind thất bại. Chưa có bằng chứng cả bài HTTPS có thể qua sai.

5. 🟢 AUD-TEST-1077. Thay phiếu bằng dấu cách trong mẫu T-5904 vẫn cho kết quả đủ kỳ để xét. Nhóm khung xử lý trước D7.

## Bằng chứng và giới hạn

Hai lượt độc lập dùng PGlite và adapter phiên của gói để tạo phiên trước khi gọi createOrganization. Vai trò chuyển từ trống thành owner, phiên ban đầu vẫn hợp lệ. AUD-HAR-1104 sửa lời chứng trong manifest theo D-991. Dự án phải tự đáp ứng BE-AUTH-004.

Tổng cộng 2 đỏ, 6 cam, 7 xanh. Rà chéo phần còn lại bao gồm 16 tệp công cụ và harness, 112 tệp gói mẫu, framework, CI và E2E, cùng kiểm thử, tài liệu và nghiên cứu. Đối chiếu trọng số của 1.624 lớp, có 25 lớp dùng mặc định. Rà lại các điểm giao giữa quy trình thu bằng chứng, phiên, migration và công cụ khôi phục. T-5913 bổ sung kiểm mẫu thiếu nhóm thử, sửa ba lệnh kiểm trong sổ và ba phụ thuộc đã đóng. Sổ ghi lại giới hạn triển khai của hai ADR. [ADR-0199](../adr/0199-cleanup-ref-transaction.md) nêu giới hạn với checkout song song.

Đối chiếu D-990, ba ca sau đều được hai người rà tái hiện độc lập.

- AUD-HAR-1103. Trong repo tạm của PostMergeTest, checkout nhánh mục tiêu ngay khi spy nhận update-ref. HEAD vẫn trỏ tới nhánh vừa bị xóa.
- AUD-DATA-028. Tạo pg.Client từ URL có tên demo%40stage, so với PGDATABASE của pgEnv. Tên sau giải mã khác nhau. Không kết nối máy chủ.
- AUD-CFG-1010. Dựng transport có requireTLS bật và URL chứa ?requireTLS=false. Đọc cờ thực tế thấy false. Không gửi thư.

T-5859 và T-5874 đã triển khai theo PLAN và README. ADR-0197 và ADR-0198 phản ánh thời điểm quyết định. Thử hủy hai lần trong mẫu thuê bao làm dời ngày mất quyền. SHA thử nghiệm cần thêm mốc tương đương trên main.

Các lượt kiểm riêng chạy 58 ca process và SMTP, kiểm liên kết và 34 cặp màu trên mỗi bộ van-hanh, am, thoang. Tất cả trả 0.

- `python3 scripts/xt.py audit plan --status docs/ops/AUDIT-STATUS.md` trả 0. Mười hai nhóm cần quét lại, CFG không có diff theo bộ lọc. Rà các giao điểm giữa cấu hình, hook, CI và gói mẫu.
- `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --json` trả 0. Có 65 MUST đạt và 5 miễn trừ, không có MUST mở. `loop verify --all` trả 0 với 18 Gate và 69 lệnh blueprint. `release-check` trả 1 vì nợ rà.
- `gh pr checks 1495` cho thấy quality, coverage, gitleaks, dep-audit và pack-npm-audit đạt. Guard từ chối lệnh gitleaks cục bộ do không nhận diện tham số. Chưa biết kết quả quét lại toàn lịch sử tại máy này.
- Chưa đo lại tải và khả năng tiếp cận bằng k6, Lighthouse hoặc axe. Sổ cũ giữ nguyên các hạn và người phụ trách. Kết quả thử nghiệm D7/D30 chưa có dữ liệu đại diện.
