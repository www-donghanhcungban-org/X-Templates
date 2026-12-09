# ADR-0155: Kiểm tính toàn vẹn lịch sử nghiệm thu khi đọc

- **Trạng thái:** Đề xuất trên nhánh, chờ CI và review.
- **Ngày:** 2026-12-09

## Bối cảnh

Reader `ACCEPTANCE.json` kiểm chặt khoá, file, testcase nhưng chỉ đối chiếu tập các
sự kiện `lock` với ID. Hai sự kiện `lock` trùng không bị phát hiện. Một sự kiện `amend`
thiếu quyết định, người rà, lý do hoặc bản trước vẫn có thể được đếm.

## Quyết định

Giữ schema 1 và writer `acceptance lock/amend` hiện có. Reader xác nhận mỗi khoá có
đúng một sự kiện `lock`, đến trước mọi `amend`. Mỗi `amend` có quyết định `D-NNN`
không lặp trên cùng khoá, reviewer không rỗng khớp actor, lý do không rỗng, snapshot
trước đó cùng ID, `locked_at` khớp sự kiện ngay trước và tác giả khác reviewer,
timestamp hợp lệ. Timestamp của sự kiện cuối mỗi khoá phải khớp `locked_at` của hàng hiện tại. Bản `lock` gốc không cần
trường mới; sổ do writer hiện hành tạo vẫn hợp lệ.

Đây chỉ là kiểm **nhất quán nội bộ**, không xác thực danh tính GitHub, consent hoặc
chứng minh reviewer là instance độc lập. Timestamp chỉ có độ chính xác một giây, nên
so thời điểm cuối không phát hiện được mọi thao tác bị xóa trong cùng giây; không
tuyên bố đây là chứng cứ chống sửa lịch sử có tính mật mã. Sổ cũ thiếu metadata
`amend` sẽ bị từ chối để người phụ trách rà lại, không tự bịa nguồn hay hạ gate.

## Kiểm chứng và quay lui

Test khoá/amend thật qua CLI, lock lặp/thiếu, amend đến sớm, dữ liệu sai/mất ở từng
trường, quyết định lặp, trường hợp bỏ amend cuối với timestamp khác và lỗi fail-closed
ở `check --json`. Chạy CI và branch coverage đầy đủ trước merge.
Rollback bằng revert code; không thay đổi byte sổ cũ.
