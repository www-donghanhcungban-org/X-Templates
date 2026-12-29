# ADR-0207: Chia ô CPU giữa các nhóm và dừng hàng đợi khi huỷ

- **Trạng thái:** Đã chấp nhận ngày 29/12/2026 theo D-1018 và D-1019.

Bổ sung [ADR-0206](0206-wait-for-cpu.md)
và [ADR-0205](0205-pr-evidence.md). Phạm vi gồm công cụ của khung và bản cài dự án đích.

## Bối cảnh

[Bốn phép tái hiện](../ops/AUDIT-REPORT-2026-12-29-queues.md) cho thấy hai ràng buộc cần
kiểm ở cả cấp nhóm và cấp tác vụ. Tổng số tiến trình được phân không vượt số ô giữ.
Khi người dùng ngắt, công cụ phải bỏ việc đang chờ trước khi đợi lượt đang chạy kết thúc.

## Phương án đã xét

Giữ một đường chạy không khoá khi thiếu fcntl sẽ cho việc nặng chạy dù máy bận.
Chạy tuần tự mọi nhóm sẽ bỏ phí các ô đã giữ. Chỉ huỷ Future chưa nhận sẽ để luồng
đã nhận việc tiếp tục chờ khoá. Do đó cần phối hợp huỷ ở cả hàng đợi và bước giữ ô.

## Quyết định

- Trên Windows, Python có
  [msvcrt.locking](https://docs.python.org/3.13/library/msvcrt.html#msvcrt.locking).
  Dùng LK_NBLCK cho byte đầu kể cả ở tệp trống. Theo
  [tài liệu Microsoft](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/locking?view=msvc-170),
  EACCES khi gọi hàm này báo tranh khoá. Đã đối chiếu hai nguồn ngày 29/12/2026.
  Lỗi mở tệp hoặc lỗi I/O vẫn dừng lệnh. Thư mục `.xt-slots` trong hồ sơ người dùng
  được chia sẻ giữa các dự án dùng Python Windows. Giữ flock và đường dẫn cũ trên POSIX.
  Hai môi trường dùng khoá riêng. Điều kiện ghi state của CLI vẫn theo ADR-0054.
- Với một ô, chạy từng nhóm của gate-par.
  Với hai ô, kiểm kiểu và lint mỗi nhóm một ô rồi giao cả hai cho chuỗi build và test.
  Từ ba ô, hai nhóm đầu mỗi nhóm một ô, nhóm cuối nhận phần còn lại. Lệnh tự tạo
  thêm tiến trình phải tôn trọng XT_JOBS. Giữ thứ tự log và mã lỗi đầu tiên theo nhóm.
- Đóng bể luồng theo mặc định sẽ lấy tiếp việc đang chờ. Khi thoát bể, báo ngừng
  chờ ô và huỷ các Future chưa chạy trước khi chờ luồng kết thúc. Kiểm lại cờ khi
  vừa nhận ô, kể cả lần chạy lại độc quyền. Yêu cầu mạng và Gate đã bắt đầu vẫn có
  thể chạy đến hạn riêng. Giữ nguyên tiêu chí và thứ tự ghép bằng chứng PR.

## Hệ quả

[T-5953 và T-5954](../autopilot/PLAN-harden-cpu-cancel.md) kiểm ngân sách 1, 2, 3, 6 ô,
thư viện Windows mô phỏng, sự cố khoá, ngắt khi chờ ô và huỷ truy vấn chưa bắt đầu.
Hoàn tác bản sửa và dùng WSL2 với gate tuần tự khi cần. Xem lại khi đổi cách chia nhóm,
cần chia tải xuyên WSL hoặc cần dừng cả cây tiến trình đã chạy.
