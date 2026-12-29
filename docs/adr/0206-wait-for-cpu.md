# ADR-0206: Chờ đủ CPU trước khi chạy việc nặng

- **Trạng thái:** Đã chấp nhận ngày 29/12/2026 theo D-1014. Đã triển khai ở T-5950.
- Điều chỉnh cách chờ trong [ADR-0163](0163-cpu-slots-flock-noise-rerun.md) và [ADR-0164](0164-heavy-commands-hold-cpu-slots.md).

## Bối cảnh và tiêu chí

Chủ dự án yêu cầu cả khung lẫn dự án đích chờ máy rảnh. Ngày 29/12/2026, phép thử với đồng hồ giả
cho thấy sau hạn 300 giây, yêu cầu bốn ô nhận ba. Khi nhận 0/2 ô, Bash vẫn chạy một luồng.
Hai dự án đặt `TMPDIR` riêng còn có thể giữ cùng lúc hai bộ khoá độc lập.
Tiêu chí gồm đủ ô trước khi chạy, tính cả tải ngoài khi đo được, nhả khi huỷ và tránh việc con chờ cha.

## Phương án đã xét

- Giữ hạn 300 giây và 900 giây cho lượt chạy lại giúp giới hạn thời gian xếp hàng nhưng cho chạy khi máy bận.
- Đợi đủ khoá và kiểm tra tải ngay trước khi chạy có thể làm hàng đợi dài. Cách này dùng lại khoá tệp,
  giữ thứ tự khi đang gom và dùng được cho mọi dự án cài cùng công cụ.

## Quyết định

Chọn phương án thứ hai. Các tiến trình cùng người dùng và cùng hệ thống tệp POSIX dùng
`/tmp/xt-slots-<uid>`, trùng vị trí mặc định cũ trên Linux. Chỉ phép thăm dò truyền thời hạn.
Linux có `/proc/loadavg` thì số nhân toàn máy trừ số tác vụ đang chạy khác phải đủ cho số ô yêu cầu.
Không đọc được thì dựa vào khoá. Số ô vẫn chịu trần của tiến trình và `XT_SLOTS`.

`dev-task.sh` dùng chung mã trong khung và bản cài. Build, lint, kiểm kiểu, test, kiểm sàn,
critical và E2E chờ theo `XT_JOBS` hoặc mọi ô. Shard lấy tối đa số mục, đo trọng số và gộp coverage
lấy một ô. `gate-par` giữ chung cho cả nhóm. Trong `loop verify`, mỗi Gate dùng một ô và truyền
`XT_JOBS=1` cho cây con. Lượt chạy lại độc quyền và lệnh sàn chờ mọi ô.

## Hệ quả và kiểm chứng

Thời gian đợi có thể vượt hạn của bên gọi. Giữ nguyên hạn hook. Nếu huỷ thì dừng và nhả khoá.
Lỗi mở khoá hay phản hồi thiếu từ tiến trình giữ ô làm lệnh thất bại. Giữ đường tương thích của
ADR-0164 khi thiếu công cụ và giữ `XT_SLOTS=0` cho cây con. Tải ngoài có thể thay đổi sau lần đo.
Các bản cũ dùng `TMPDIR` riêng cần nâng cấp để cùng hàng đợi.

Chạy Gate trong [PLAN](../autopilot/PLAN-harden-heavy-wait.md) để kiểm đồng hồ giả, lỗi và ngắt,
hai bản chạy với `TMPDIR` khác nhau, tải ngoài, tác vụ lồng và thứ tự nhả ô trước lần chạy lại.
Xem lại khi có tiến trình chờ sau khi máy đã rảnh hoặc cần phối hợp giữa nhiều máy.
Đường lùi là hoàn tác riêng thay đổi điều phối.
