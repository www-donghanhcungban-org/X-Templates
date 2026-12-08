# ADR-0152: Request-ID chống lặp khi mở lại giai đoạn

- **Trạng thái:** Ứng viên kỹ thuật, chưa qua cổng và chưa merge.
- **Ngày:** 2026-12-09

## Bối cảnh

[ADR-0150](0150-stage-expected-revision.md) ghim revision khi submit/reopen;
[ADR-0151](0151-approval-expected-revision.md) ghim khi approve. Retry sau khi
đã ghi nhưng chưa nhận được kết quả có thể gặp revision cũ. PR-A trong
[roadmap năm bước](../../research/2026-12-07-autonomous-five-step-workflow.md)
cần định danh thao tác và biên nhận để phân biệt retry với yêu cầu mới.

## Quyết định

Lát đầu chỉ nhận `--request-id` ở `stage reopen`, bắt buộc có revision đầy đủ.
Ràng buộc ID (1–64 ký tự ASCII) với thao tác reopen, revision và reason.
Ghi metadata schema 1 vào chính event reopen trong giao dịch `update_stage`,
không tạo sổ hoặc đường ghi riêng. Giữ validation và khóa đang có.
Cùng ID/nội dung đã ghi: trả receipt JSON chỉ ra event cũ, `replayed: true`,
không ghi lại. ID trùng khác nội dung hoặc metadata sai: từ chối.
ID mới: kiểm revision và trạng thái hiện tại như trước. Không trả thành công
nếu ghi lỗi. `current_revision` phản ánh ảnh lúc đọc, không phải kết quả lịch sử.
Lệnh không có ID giữ nguyên hành vi. Thiếu module khi có ID: exit 2.

Không mở rộng quyền hoặc guard, không cấp quyền consent, không đổi DESIGN.json,
không nhận ID ở submit/approve; không bảo đảm chống lặp qua nhiều checkout.
Reader cũ vẫn đọc sự kiện reopen như trước, validation metadata hiện chỉ trong
đường request-ID. Đưa helper vào installer, zipapp, typecheck. Rút gọn docstring
ở core giữ trần 23626 dòng, không sửa hành vi tương ứng hoặc nới cổng.

## Kiểm chứng và quay lui

Kiểm thử cô lập 17 ca, có đồng thời, ghi lỗi, metadata hỏng, retry sau trình lại
cùng SHA và đầu ra CLI. Thêm test CLI thật cho replay và thiếu addon; chưa chạy
trên checkout đầy đủ. Cần kiểm Ruff, mypy, installer, zipapp, guard, gate-fast
và CI trước khi merge. Revert bỏ cờ; không xóa biên nhận đã ghi. Không dùng API
hoặc đường ghi khác để vượt guard.
