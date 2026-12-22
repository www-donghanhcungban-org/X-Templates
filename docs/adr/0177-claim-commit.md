# ADR-0177: Giờ nhận việc ghi bằng commit nhận việc trên ref lượt

- **Trạng thái:** Đã chấp nhận ngày 22/12/2026 theo D-927. Thay phần Q-1 của [ADR-0124](0124-parallel-files-and-out-of-session-worker.md) (D-696).
- **Đính chính:** 22/12/2026 (T-5795): mỗi lượt tốn thêm hai lời gọi REST (`GET` commit gốc, `POST git/commits`),
  không phải một như ở §Hệ quả; không đổi quyết định.

## Bối cảnh và lựa chọn

ADR-0124 đặt trailer `Xt-Claimed-At` trên commit đầu mà worker đẩy. Worker chết trước commit đó thì lát
không có tuổi nên bị giữ vô hạn. Lượt giao lại đọc trailer của lượt cũ nên quá hạn ngay.

`claim` và giao lại tạo commit rỗng mang trailer trên remote rồi trỏ ref lượt vào đó. Phương án ghi giờ
vào state của cây chính bị loại vì máy khác và bản clone không đọc được.

## Hệ quả và xác nhận

Mỗi lượt tốn thêm một lời gọi REST và ref luôn có ít nhất một commit riêng. Không tạo được commit thì
không tạo ref. Ref cũ không có trailer đọc như trước. Commit nhận việc nằm trên ref `xt/`, không kích CI.

Kiểm bằng `tests.test_worker_queue` và `tests.test_worker_stateful`. Chưa gọi REST GitHub thật vì chưa
lệnh nào gọi `claim` (T-3853); xem lại khi nối.
