# ADR-0137: Một lệnh `xt.py up` khởi động phiên tự chủ; việc người đánh dấu `người:` và xếp cuối vòng

- **Trạng thái:** Chấp nhận (phiên chính tự duyệt, ADR-0008)
- **Trạng thái triển khai:** Chưa triển khai — T-5303…T-5306 ([PLAN](../autopilot/PLAN-autonomy-2026-12-06.md))
- **Ngày:** 2026-12-06
- **Quyết định:** D-757, D-758, D-759, D-761 · Nghiên cứu: [2026-12-06-autonomous-main-session](../../research/2026-12-06-autonomous-main-session.md)
- **Thay một phần:** D-754 (phần "script cài do chủ chạy" của SPEC-perm-check cho cài đặt merge GitHub). Không thay ADR-0127: agent
  vẫn không ghi `~/.claude`, managed settings, `autoMode`.

## Bối cảnh
Chủ dự án muốn clone, cài, chạy là đủ: thiếu quyền thì hỏi ngay từ đầu, tự cấu hình (kể cả GitHub), lập lại kế hoạch, làm tới xong,
chỉ dừng khi hết hạn mức hoặc mất mạng, việc cần người để cuối. Đo 2026-12-06: phiên mới không có `.autopilot/state.json` nên Stop
hook không chặn dừng sớm; thiếu quyền chỉ lộ ra khi lệnh hỏng; có 18 PLAN mở mà không lệnh nào gom; hai SPEC kiểm phiên/quyền đã
duyệt nhưng tách làm ba lệnh và chưa có mã.

## Quyết định
1. **Một cửa vào**: `xt.py up` (mô-đun `scripts/xt_up.py`) chạy các kiểm UP-01…UP-11 của [SPEC-up](../specs/SPEC-up.md), mặc định
   chỉ đọc, in ba khối: việc agent tự làm, việc cần người (một lần, đầu phiên), việc người cuối kế hoạch; cuối là lệnh bước kế.
   `up --apply` làm các dòng agent được làm rồi khởi vòng khi có `--plan`. Lệnh riêng `session-check`/`perm-check` không làm nữa;
   ID kiểm cũ được dẫn ở SPEC-up §2.2.
2. **Ranh giới ghi của `up --apply`**: chỉ việc đảo ngược được và siết chứ không nới — `doctor --fix`, cài đặt merge của repo
   (chỉ squash, tiêu đề squash = tiêu đề PR, xoá nhánh sau merge; ghi giá trị cũ trước), `tmp-clean`, `loop init`. Không ghi ruleset,
   secret, quyền Actions, `~/.claude`, `autoMode` — ghi ruleset là đổi check bắt buộc mà máy merge dựa vào (ADR-0096).
3. **Việc người là thuộc tính của task**: `(người: lý do)` → `loop init` đặt task vào `deferred`; vòng dùng máy sẵn có
   (`plan_ready` bỏ qua, `done-pending-human` gom, `loop resolve` trả lại).
4. **Phiên cloud tự nối sau hạn mức** bằng `send_later` tại `resetsAt` (giao thức, không mã — D-761).

## Hệ quả
- Tốt: một lệnh, một khối hỏi người; Stop hook có vòng để chặn dừng sớm ngay từ đầu; ít mã (dùng lại `doctor`, `admin-plan`,
  `xt_automode`, `defer`).
- Xấu: `up --apply` gọi `gh api` bên trong tiến trình Python nên guard không thấy lệnh PATCH — bù bằng phạm vi ghi cố định trong
  mã đã review, test, và tệp giá trị cũ. Thêm một mô-đun tuỳ chọn phải có trong `install.py`/`.pyz`.
- Đường lùi: gỡ `xt_up.py` và dòng đăng ký; bỏ nhánh `người:` ở `loop init`; PATCH lại giá trị cũ từ `.autopilot/up/`.
