# ADR-0208: Theo dõi lỗi của lượt CI nháp

- **Trạng thái:** Đã chấp nhận ngày 29/12/2026 theo D-1023.
- **Triển khai:** [T-5958](../autopilot/PLAN-harden-watch-draft.md) bổ sung
  [ADR-0021](0021-merge-watch-after-opening-pr.md).

## Bối cảnh

Ở [#1522](../autopilot/PLAN-harden-upgrade-debt.md), API còn trả lượt nháp sau
khi PR đã sẵn sàng. Ngày 29/12, ở #1553, [lượt nháp](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52509453502)
có `quality` đỏ. [Lượt đầy đủ](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52509467214)
trên cùng commit đạt. Thời điểm tạo hai lượt cách nhau 5 giây. Chưa có cận trên
cho thời gian đến khi API trả lượt mới.

## Yếu tố quyết định

Giữ nguyên kết luận của cổng gộp, số truy vấn mỗi lượt, hạn chờ và lỗi từ nguồn khác.

## Phương án đã xét

Giữ một lần đọc lại như T-5926 hoặc tăng số lần đều có thể dừng sớm khi API chậm.
Đọc thêm lịch sử sự kiện tốn một truy vấn và cần so thời điểm giữa hai nguồn.
Đặt tên riêng cho lượt nháp dùng được phản hồi sẵn có, với chi phí giữ đồng bộ tên.

## Quyết định

Đặt [tên lượt chạy](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#run-name)
theo số PR và SHA khi CI chạy trên bản nháp. Dùng `display_title` và mã suite từ
[danh sách lượt chạy](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-repository)
để nhận ra lượt này. Đã tra hai nguồn ngày 29/12/2026. Chỉ `merge-watch` chờ thêm
khi lỗi CI thuộc lượt nháp tương ứng. Mỗi lần vẫn xét lại toàn bộ điều kiện.

## Hệ quả

Tên lượt chạy chỉ có thể kéo dài thời gian chờ trong hạn đã đặt. Nếu thiếu dữ liệu,
giữ cách đọc lại của T-5926. Khi hết hạn vẫn chưa thấy lượt mới, báo hết thời gian.
Không đổi tên job, quyền workflow, kết quả từng check hay điều kiện gộp.

## Xác nhận

`MergeWatchTest` kiểm cả kết quả trực tiếp của cổng và kết quả qua vòng chờ.

## Điều kiện đọc lại

Xét lại khi đổi tên workflow, API đổi trường tên lượt hoặc lượt nháp bắt đầu chạy đủ CI.
