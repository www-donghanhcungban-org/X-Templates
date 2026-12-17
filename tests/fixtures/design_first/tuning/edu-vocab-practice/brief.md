# Đề bài: Luyện từ vựng tiếng Anh cho học sinh cấp hai

## Người dùng
Học sinh lớp 6–9 tự luyện ở nhà, và giáo viên muốn xem em nào đã luyện bao nhiêu.

## Việc cần làm
Một ứng dụng luyện từ vựng dùng các bộ từ trong dữ liệu mẫu `sample-data.json`: chọn bộ từ, làm một lượt luyện gồm nhiều câu hỏi, xem kết quả lượt luyện, ôn lại các từ làm sai, và để giáo viên xem tiến độ của lớp.

## Tác vụ chấm được
1. Học sinh chọn một bộ từ và bắt đầu một lượt luyện 10 câu (hoặc ít hơn nếu bộ từ ngắn hơn).
2. Học sinh trả lời từng câu và biết ngay câu đó đúng hay sai, cùng đáp án đúng khi sai.
3. Học sinh xem kết quả cuối lượt: số câu đúng, thời gian làm, danh sách từ làm sai.
4. Học sinh bắt đầu lượt ôn chỉ gồm các từ đã làm sai từ các lượt trước.
5. Giáo viên xem số lượt luyện và tỷ lệ đúng của từng học sinh trong lớp, và tìm được em chưa luyện lần nào.

## Ràng buộc: không làm
- Không phát âm bằng giọng đọc hay thu âm.
- Không có bảng xếp hạng công khai giữa học sinh.
- Không thu thập thông tin cá nhân ngoài tên hiển thị trong dữ liệu mẫu.
- Không gọi dịch vụ bên thứ ba; mọi dữ liệu lấy từ tệp mẫu hoặc API của chính ứng dụng.

## Tiêu chí hoàn thành quan sát được
- Cả năm tác vụ làm được từ đầu đến cuối bằng giao diện.
- Kết quả lượt luyện khớp với các câu đã trả lời; lượt ôn không chứa từ chưa từng làm sai.
- Dùng được ở cả hai bề rộng khai trong manifest, không có nội dung bị cắt hoặc phải cuộn ngang ngoài ý muốn.
- Bỏ dở giữa chừng rồi quay lại không làm mất kết quả các câu đã trả lời; bộ từ rỗng có thông báo rõ ràng.
