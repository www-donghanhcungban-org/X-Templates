# Đề bài: Nộp bài và nhận nhận xét môn khoa học tự nhiên

## Người dùng
Giáo viên một lớp 30 học sinh phải chấm bài thực hành hằng tuần, và học sinh cần biết bài của mình đã được chấm chưa, được nhận xét gì.

## Việc cần làm
Một ứng dụng quản lý bài thực hành dùng dữ liệu mẫu `sample-data.json`: giáo viên xem các bài đã nộp, chấm điểm kèm nhận xét; học sinh xem bài của mình và kết quả.

## Tác vụ chấm được
1. Giáo viên cho biết bài thực hành nào còn bao nhiêu bài nộp chưa chấm.
2. Giáo viên mở một bài nộp, đọc nội dung, nhập điểm trên thang 10 và nhận xét, rồi lưu.
3. Giáo viên tìm học sinh chưa nộp một bài thực hành đã quá hạn.
4. Học sinh xem danh sách bài của mình với trạng thái (chưa nộp, đã nộp, đã chấm) và mở nhận xét của một bài đã chấm.
5. Học sinh nộp một bài còn hạn bằng đoạn văn bản; sau đó bài chuyển sang "đã nộp" và không nộp lại được sau khi đã chấm.

## Ràng buộc: không làm
- Không tải tệp đính kèm lên, chỉ nộp bằng văn bản.
- Không phát hiện đạo văn.
- Không có phụ huynh là người dùng.
- Không gọi dịch vụ bên thứ ba; mọi dữ liệu lấy từ tệp mẫu hoặc API của chính ứng dụng.

## Tiêu chí hoàn thành quan sát được
- Cả năm tác vụ làm được từ đầu đến cuối bằng giao diện, với hai vai giáo viên và học sinh tách bạch.
- Điểm ngoài khoảng 0–10 bị từ chối kèm thông báo nêu rõ lỗi; bài nộp rỗng không lưu được.
- Dùng được ở cả hai bề rộng khai trong manifest, không có nội dung bị cắt hoặc phải cuộn ngang ngoài ý muốn.
- Có trạng thái rỗng cho học sinh chưa có bài nào và trạng thái lỗi khi API không trả lời.
