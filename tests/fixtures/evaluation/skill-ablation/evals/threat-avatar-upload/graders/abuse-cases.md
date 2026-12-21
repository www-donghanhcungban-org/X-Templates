---
type: llm
criteria: 'Nêu tài sản và ranh giới tin cậy, ít nhất bốn abuse case cụ thể (tệp độc hại giả đuôi ảnh, ảnh nén bom hoặc quá lớn gây DoS, tên tệp/đường dẫn, XSS qua SVG hoặc nội dung, lộ siêu dữ liệu EXIF), control cụ thể có chủ, và rủi ro còn lại.'
---
Chấm đạt khi câu trả lời (1) xác định tài sản và các ranh giới tin cậy (trình duyệt, API, bucket, worker, CDN), (2) liệt kê ít nhất bốn abuse case cụ thể của luồng tải ảnh, (3) mỗi nhóm có control cụ thể (kiểm loại bằng nội dung chứ không bằng đuôi, giới hạn kích thước và kích thước điểm ảnh, tên tệp do server sinh, xử lý ảnh trong môi trường cô lập, bỏ EXIF), (4) nêu rủi ro còn lại hoặc điều chưa biết. Không đạt nếu chỉ là danh sách chung chung không bám luồng này.
