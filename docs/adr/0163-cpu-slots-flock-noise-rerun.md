# ADR-0163: Chia tải theo ô CPU bằng khoá tệp, số luồng theo nhân còn trống, Gate nhiễu chạy lại độc quyền

- **Trạng thái:** Đã chấp nhận ngày 2026-12-11 (T-5338, D-788; chủ repo chốt chính sách chia tải 2026-12-11). Lát đầu: `loop verify` và `dev-task.sh` (số luồng mặc định); cổng commit/`dev-task.sh test` giữ ô là lát sau.
- **Liên quan:** [ADR-0126](0126-remove-cpu-coordination.md) (gỡ khay CPU), [ADR-0112](0112-machine-cpu-share-tray.md), [ADR-0113](0113-resource-lease-admission.md), [ADR-0094](0094-python-313-floor.md), BASE-GATE-005.

## Bối cảnh

Máy 18 nhân: `loop verify` (mặc định nửa số nhân, T-5335) và `dev-task.sh` (`xargs -P nproc`, pytest `-n auto`) mỗi nguồn tự giới hạn theo nhân nhưng cộng lại vượt — load 29–31 khi cổng commit của một executor chạy cùng `verify`. Hệ quả đo được: guard quá hạn quét trả `deny` (`test_numeric_loop_allowed` đỏ dưới tải 29, xanh 2,5 s ở tải 3,8), Gate nhóm guard 3445 s (tải 29) so với ~2200 s (tải 20), hook cổng commit hết giờ 1200 s. Chủ repo yêu cầu: mỗi nhân một luồng, trần là tổng nhân cho mọi nguồn, chất lượng trước tốc độ. Khay CPU cũ (ADR-0112/0113: sổ lease, đo `/proc/stat` 0,5 s, chính sách `fair`) đã gỡ vì quá nặng (ADR-0126) — không dựng lại.

## Quyết định

1. **Số luồng mặc định = nhân còn trống**, đo một lần lúc khởi động (trước khi tạo luồng/tiến trình con): `số nhân − (tiến trình đang chạy ở trường 4 của /proc/loadavg − 1)`, trong [1, số nhân]; không đọc được → nửa số nhân. Hai đường cùng công thức: `free_cores` (`scripts/xt_verify_pool.py`) và `free_jobs` (`scripts/dev-task.sh`, bash thuần vì dự án đích có thể không có Python; test đối chiếu trên cùng tệp giả). Biến tay thắng: `XT_VERIFY_JOBS`, `XT_JOBS`.
2. **Ô CPU dùng chung giữa tiến trình/phiên** (`scripts/xt_slots.py`): N ô = số nhân, mỗi ô một tệp `flock` trong `<tmp>/xt-slots-<uid>/`; nhân hệ điều hành nhả khoá khi tiến trình chết nên không có sổ phải dọn. Gom ô phải giữ cửa xoay `turn.lock` → việc đang gom (nặng) không bị việc đến sau (nhẹ) chen mãi. Chờ có hạn (`WAIT` 300 s; độc quyền 3×): tới hạn chạy với số ô đang giữ, kể cả 0 — không bỏ đói, không làm hook 1200 s hết giờ. `XT_SLOTS` (biến mới duy nhất) hạ trần, `0` tắt. Không có `fcntl`/thư mục lỗi → không giới hạn (fail-open).
3. **Nhẹ/nặng**: một Gate của `loop verify` là một tiến trình con → 1 ô. Việc tự song song (`dev-task.sh test`, coverage đa tiến trình) là nặng: cần số ô bằng số tiến trình con nó mở — lát sau, lấy số tiến trình từ `free_jobs` và `tests/shard-weights.json` (không bảng trọng số thứ hai).
4. **Nhiễu song song**: Gate đỏ khi bể chạy song song được chạy lại độc quyền — khoá đọc-ghi trong bể (không Gate nào khác của bể chạy, Gate mới chờ) + giữ mọi ô máy. Chỉ kết quả độc quyền được tính: xanh → bản ghi `noise: {parallel_exit, exclusive}` và dòng in "đỏ khi song song (exit N), xanh khi độc quyền → nhiễu" (thêm "chưa giữ đủ ô máy" nếu hết hạn chờ ô); đỏ lần nữa → đỏ thật như tuần tự. Lần song song không bao giờ làm xanh.

## Phương án đã cân nhắc

- **Chỉ đọc `/proc/loadavg`**: rẻ, không trạng thái, nhưng là ảnh chụp tức thời — hai nguồn khởi động cùng lúc đều thấy máy rảnh (race), và loadavg trễ. Giữ làm số luồng mặc định, không làm hàng rào.
- **Daemon/điều phối trung tâm**: chính xác nhất nhưng là thứ đã gỡ ở ADR-0126.
- **Semaphore POSIX có tên**: không tự nhả khi tiến trình chết (`kill -9` làm rò ô vĩnh viễn) → loại.
- **`flock` trên N tệp** (chọn): tự nhả khi chết, không daemon, stdlib, chi phí vài syscall mỗi lần gom.

## Hệ quả

- Mô phỏng hai nguồn nặng (mỗi nguồn 18 tiến trình vòng lặp CPU 1,5 s, máy 18 nhân): không ô — trần 38 tiến trình chạy, trung bình 32; có ô — trần 20, trung bình 15,1 (tổng thời gian tường 1,6 s → 3,6 s vì cùng lượng CPU không còn chen nhau).
- Gate đỏ thật chạy hai lần khi `verify` song song (thêm một lần chạy độc quyền) — giá của việc không để nhiễu che đỏ thật hay làm đỏ giả.
- Đường lùi: `XT_VERIFY_JOBS=1` (tuần tự, không chạy lại), `XT_SLOTS=0` (tắt ô), `XT_JOBS=N` cố định dev-task.
- Còn hở (lát sau): lệnh tự khai trong `xt.yaml` (`test` dùng `xargs -P nproc`, `test_fast` nửa số nhân) và lệnh sàn của `verify` chưa giữ ô; Gate tự song song bên trong `verify` đo nhân trống lúc nó khởi động nên vẫn có thể chồng.
