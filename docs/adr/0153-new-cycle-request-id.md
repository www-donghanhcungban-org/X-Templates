# ADR-0153: Idempotent retry khi mở chu kỳ sản phẩm

- **Trạng thái:** Đề xuất, chờ CI/review của PR.
- **Ngày:** 2026-12-09

## Bối cảnh

[ADR-0152](0152-new-cycle-expected-revision.md) chặn `new-cycle` từ revision cũ. Nhưng nếu lần gọi
đã thành công và kết nối mất trước khi caller nhận kết quả, retry với cùng revision bị từ chối
dù tác vụ đã ghi xong. [Roadmap năm bước](../../research/2026-12-07-autonomous-five-step-workflow.md)
PR-A cần request-id có thể tiếp tục qua phiên.

## Quyết định

Giữ API cũ. Thêm **tùy chọn** `stage new-cycle --reason TEXT --request-id ID --expect-revision REV`.
ID 1–64 ký tự ASCII chữ/số, theo sau có thể gồm `._:-`; cờ request-id yêu cầu revision SHA-256
của sổ `completed` đã quan sát. Kiểm và ghi dưới `state.lock` hiện có: lượt đầu so revision
rồi mở chu kỳ; gắn `request_id` và `expected_revision` vào sự kiện `init` của chu kỳ mới
trong `STAGE.json`. Khi retry cùng ID/lý do/revision, **không tạo sự kiện mới**, trả status
sổ hiện tại; ID đã dùng với payload khác thì exit 2, giữ nguyên sổ. ID mới với revision cũ
vẫn bị từ chối. Reader kiểm metadata và ID trùng trong toàn lịch sử; dữ liệu schema 1 cũ không
có trường mới tiếp tục hợp lệ, không di trú hay đổi thẩm quyền.

Caller phải lưu bộ ba ID/lý do/revision nguồn vào bàn giao phiên **trước** lần gọi đầu. Khi mất phản hồi,
đọc lại sổ để quan sát nhưng thử lại chính bộ ba đã lưu, kể cả khi sổ nay ở chu kỳ kế. Không tạo
ID mới để bỏ qua từ chối revision cũ hoặc đổi lý do trên cùng ID; nếu có xung đột, dừng xác minh.
`/factory` sử dụng cú pháp này ở mốc mở chu kỳ; các nhánh duyệt của agent vẫn giữ guard như cũ.

Không tuyên bố trả lại nguyên văn phản hồi ban đầu: khi chu kỳ đã tiến triển, retry chỉ trả
status mới nhất. `update_stage` có thể ghi lại cùng nội dung khi replay, nhưng không thay
revision hay tăng lịch sử. Không có exactly-once xuyên checkout/host, không chứng minh consent
hoặc tự cấp quyền duyệt. Không mở cú pháp mới trong guard; nơi guard từ chối vẫn bị từ chối,
không dùng công cụ khác để né.

## Kiểm chứng và quay lui

Test CLI: không có revision, ID sai, revision sai, mở lần đầu, replay, payload xung đột, ID mới
với revision cũ, replay sau khi chu kỳ kế tiếp đã hoàn thành. Test reader: metadata hợp lệ/
không hợp lệ và ID trùng. Module phải nằm trong installer, zipapp và typecheck nghiêm.
Toàn CI và gate bắt buộc xác nhận đúng SHA trước merge. Revert code/module và giữ reader
hỗ trợ sổ có metadata đã ghi khi có dự án dùng tính năng; không tự động xóa lịch sử.
