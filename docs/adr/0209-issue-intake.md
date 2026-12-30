# ADR-0209: Một hàng đợi bền cho mỗi kho nhận ý tưởng

- **Trạng thái:** Đã chấp nhận ngày 30/12/2026 theo D-1037.
- **Triển khai:** Chưa triển khai. F-113 vẫn Draft.
- Phạm vi [SPEC-factory-intake](../specs/SPEC-factory-intake.md) §2.3, AUD-HAR-392.

## Bối cảnh

Hai lần báo cùng issue có thể cùng thấy kho rảnh. Nhãn không chứng minh ai đã nhận việc.
Trần mỗi lát cũng không chặn tổng chi phí của điều phối, nhiều lát và thử lại vượt dự toán.
Yêu cầu là giữ thứ tự, chống chạy trùng và dừng an toàn khi mất bằng chứng.

## Phương án

1. Chỉ dùng nhãn. Ít hạ tầng nhưng hai lượt có thể cùng nhận một việc.
2. Một bộ điều phối tự host, một sổ SQLite bền trên đĩa cục bộ. Ràng buộc dữ liệu kiểm được
   ngay cả khi hai tiến trình cùng chạy. Mất máy thì dừng nhận việc đến khi phục hồi sổ.
3. Cơ sở dữ liệu dùng chung nhiều máy. Hỗ trợ dự phòng nhưng cần thêm dịch vụ và quản lý quyền.

## Quyết định

Chọn phương án 2 cho một máy. Bộ điều phối là bên duy nhất cấp lượt. Workflow chỉ báo có việc.
Khi khởi động, sau mỗi lần kết thúc và theo lịch, bộ điều phối đọc lại các issue hợp lệ, kể cả
issue đang chờ, để bù sự kiện mất. Dùng khóa duy nhất (ID kho, ID issue), giữ bản ghi cả khi đã xong.
Nhãn phản ánh trạng thái sau commit. Lỗi ghi nhãn không cấp thêm lượt.

Trong một giao dịch `BEGIN IMMEDIATE`, kiểm kho rảnh, hạn mức theo ngày UTC và chọn việc chờ
cũ nhất theo thời điểm vào hàng rồi ID issue. Ghi lượt, mã nhận duy nhất và tăng số lượt ngày
trong cùng giao dịch. Chỉ một bản ghi đang giữ chỗ mỗi kho, kể cả khi chưa rõ kết quả khởi chạy.
Nếu bận thì đọc lại hàng sau khi chờ. Chỉ sau commit mới được gọi bộ chạy với mã nhận đó.
Đọc lại quyền tác giả, nhãn, trạng thái mở, nội dung đã duyệt và chính sách trước khi khởi chạy.
Khi mất phản hồi, phải đối soát mã với bộ chạy trước khi tiếp tục. Không tự cấp lại theo thời gian.
Mất sổ, có hai máy điều phối độc lập hoặc không xác định được chủ lượt thì dừng và báo chủ kho.

Khóa đề xuất `intake_max_usd_micro` là số nguyên dương tính bằng phần triệu USD, thuộc
`HARD_GATED_KEYS`, lấy từ nhánh mặc định đã commit. Thiếu, sai, bằng 0 hoặc không thể cưỡng chế
chi phí tối đa thì không khởi chạy. Giữ trần lúc nhận, chỉ cho giảm trong lượt. Mọi lệnh có phí,
kể cả điều phối, thử lại và worker, phải giữ trước chi phí tối đa theo mã thao tác duy nhất
trong giao dịch. Tổng đã chi và đang giữ không được vượt trần. Áp dụng đồng thời trần worker.
Chỉ hoàn phần chênh sau khi đối soát được chi phí cuối. Không hoàn tự động khi mất phản hồi.
Thiết kế này chưa cấp quyền dùng tiền thật.

## Hệ quả

Kho có thể mất khả năng nhận ý tưởng khi máy điều phối dừng. Chủ vận hành cần sao lưu sổ
và kiểm tra các lượt đang giữ trước khi chuyển máy. Một yêu cầu trùng chỉ tra lại kết quả
của mã thao tác cũ. Nếu số tiền khác với lần đầu, từ chối và yêu cầu đối soát.

## Xác nhận và đường lùi

`python3 research/evidence/intake-claim.py` trả 0. Với hai kết nối tranh một chỗ, một lượt được nhận.
Hai yêu cầu giữ 60 trên 100 đơn vị giả lập chỉ có một thành công, còn 40. Phép thử chỉ đo tính
nguyên tử cục bộ. T-3862 phải kiểm thêm S-209…212, mất phản hồi sau commit, khởi động lại,
quyền bị thu hồi, qua ngày, giới hạn giảm và lỗi đối soát trước khi bật.

Khi lùi, dừng cấp lượt, giữ sổ, đối soát lượt và khoản giữ đang mở rồi quay lại tiếp nhận thủ công.
Xét lại trước khi thêm máy thứ hai. Nguồn [giao dịch SQLite](https://www.sqlite.org/lang_transaction.html)
đã đọc ngày 2026-12-30.
