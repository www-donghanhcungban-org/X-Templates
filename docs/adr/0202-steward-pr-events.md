# ADR-0202: Đánh thức PR Steward khi trạng thái trên GitHub thay đổi

- **Trạng thái:** Đã chấp nhận ngày 27/12/2026 theo D-1000. Triển khai trong `pr-events.yml` và `pr-steward.yml`.

## Bối cảnh

Steward nhận kết quả workflow CI và check suite. Review thay đổi hoặc PR rời trạng thái nháp sau khi CI xong có thể phải chờ lượt lịch. [Tài liệu GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) kiểm ngày 27/12/2026 nêu rằng review chạy theo ref merge của PR và workflow_run có thể chạy với quyền ghi.

## Yếu tố quyết định

Cần nhận sự kiện review, trạng thái PR và kết quả bên ngoài. Job chạy theo PR không được cần quyền ghi hoặc bí mật. Mỗi lần merge vẫn ghim SHA hiện tại. Mất một sự kiện vẫn có lịch bù.

## Phương án đã xét

Một workflow duy nhất giảm số lượt chạy. Hai workflow tách quyền theo nguồn kích hoạt.

## Quyết định

Gắn trực tiếp review vào Steward giảm một job nhưng đưa workflow có quyền ghi vào ngữ cảnh PR. Chọn một job riêng với quyền rỗng, không checkout và không tải artifact. Job chỉ kết thúc để GitHub phát workflow_run. Steward trên nhánh mặc định đọc lại trạng thái qua API. Nội dung tín hiệu không quyết định việc merge.

## Hệ quả và xác nhận

Mỗi tín hiệu tốn thêm một lượt Actions. Có thể nhận cả check riêng và check suite cho cùng thay đổi. Giữ nhóm concurrency, kiểm lại head và lịch 10 phút. Sự kiện thiếu liên kết PR có thể khiến Steward xét mọi PR mở.

`python3 -m unittest tests.test_merge.StewardEventsTest` kiểm đường truyền tín hiệu, quyền và sự kiện cũ/lặp. Xem lại khi trong một tuần có PR đủ điều kiện vẫn chờ qua hai lượt lịch hoặc khi chính sách quyền GitHub thay đổi. Có thể hoàn nguyên cả cặp workflow cùng mục cài đặt.
