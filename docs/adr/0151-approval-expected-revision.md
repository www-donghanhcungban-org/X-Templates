# ADR-0151: Ghim revision khi duyệt bản trình sản phẩm

- **Trạng thái:** Quyết định kỹ thuật trong phạm vi PR #1119; triển khai trên nhánh, chờ kiểm chứng.
- **Ngày:** 2026-12-08

## Bối cảnh

[ADR-0150](0150-stage-expected-revision.md) ghim revision khi submit/reopen. Khi trình lại cùng SHA, người đã xem bản
trình trước có thể duyệt nhầm lần trình sau. [Roadmap năm bước](../../research/2026-12-07-autonomous-five-step-workflow.md)
PR-A đòi ghim đúng checkpoint. SHA chỉ xác định mã, không xác định lần trình.

## Quyết định

Giữ lựa chọn cũ khi không khai revision để tương thích; thêm cờ tùy chọn `--expect-revision` cho `stage approve`.
So revision của toàn sổ trong callback đang giữ state.lock, trước khi ghi approve. Khi người duyệt, giữ nguyên nhánh
xác định danh tính và chính sách hiện tại. Khi là phiên agent, kiểm quyền hiện có trước revision; sau đó vẫn kiểm SHA,
cây và tiêu chí theo ADR-0069 và trần hiện có. Revision không cấp quyền, không thay tiêu chí, không là chữ ký.
Không dùng revision STAGE.json cho DESIGN.json: argparse từ chối kết hợp `--design` và `--expect-revision`.

Chưa đổi guard: agent dùng guard hiện hành không được chạy dạng cờ mới. Không thử cách khác để vượt từ chối;
đánh giá mở rộng dạng lệnh có kiểm thử đầy đủ là lát riêng. Không bắt buộc cờ mới cho các caller cũ, không đổi schema,
không thêm reviewer, không bỏ gate. Không coi đây là consent xác thực hoặc khoá xuyên checkout.

## Kiểm chứng và quay lui

Ca hồi quy trình lại cùng SHA, revision cũ, revision hiện hành, SHA sai, quyền agent không có hoặc có và guard vẫn
từ chối dạng mới. Duyệt thiết kế không nhận revision sản phẩm. Revert bỏ cờ và kiểm revision mới; dữ liệu sổ không đổi.
