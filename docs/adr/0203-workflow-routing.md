# ADR-0203: Tra quy trình theo nhiệm vụ trong find

- **Trạng thái:** Phiên chính chấp nhận ngày 27/12/2026 theo D-1003. Triển khai trong `scripts/xt_find.py` và `framework/workflows/`.

## Bối cảnh

[Đối chiếu ngày 27/12/2026](../../research/2026-12-27-stored-workflows.md) cho thấy 250 loại việc có thể phân về 72 hạng mục. 58 skill hiện có được nạp theo nhu cầu. Tìm ID trong blueprint và chọn một ca biên để triển khai là hai truy vấn khác nhau. Nhiều nhận xét của catalog chỉ dựa trên tài liệu.

## Yếu tố quyết định

Cần chạy ngoại tuyến ở cả hai dạng bản cài, giữ kết quả tìm ID, truy ra được vị trí bằng chứng gợi ý và kiểm được từng hạng mục. Phần tra cứu chỉ đọc, không cấp quyền, không thêm phụ thuộc hay nội dung nạp đầu phiên.

## Phương án đã xét

- Giữ nguyên catalog skill. Ít bảo trì nhất, người lập kế hoạch tự nối từng nhiệm vụ với phép kiểm.
- Cài công cụ tra nguồn bên ngoài. Có thể cập nhật nhanh, nhưng kéo theo quản lý phiên bản, quyền và độ sẵn sàng.
- Tra bảng Markdown trong bản khung. Mỗi lần tra đọc ba tệp, cập nhật cùng bản cài, cả người lẫn máy dùng chung nội dung. Cần kiểm schema và tên skill khi đổi bảng.

## Quyết định

Thêm cờ `find --workflow` trong `xt_find.py` để tra [ba bảng](../../framework/workflows/README.md) và chỉ gợi ý skill, bằng chứng, ca biên cùng chỉ số. Giữ đường tìm yêu cầu hiện hành. Ưu tiên truy vấn trọn hạng mục hoặc tên việc, rồi xếp gần đúng bằng từ có dấu đã chuẩn hóa, độ hiếm và cụm liền nhau. Cùng điểm thì theo đường dẫn và dòng. Không xếp theo nội dung bằng chứng hay câu lệnh.

## Hệ quả và xác nhận

Dự án ngoại tuyến có thể dùng ngay bản đã cài. Dữ liệu chỉ mới đến mốc đóng gói. Tra theo từ không suy luận đầy đủ ý định, cần đọc lại hàng trước khi lập kế hoạch. Không nâng đề xuất thành ngưỡng kiểm bắt buộc.

`python3 -m unittest tests.test_find tests.test_find_workflow tests.test_workflow_catalog tests.test_skill_routing` kiểm tương thích, lỗi đầu vào, hạng mục, định tuyến và bản cài. Kế hoạch [T-5916 đến T-5919](../autopilot/PLAN-workflows-2026-12-27.md) ghi bằng chứng. Nếu cần lùi, đảo phần cờ CLI, bảng và chỗ gọi trong skill cùng nhau. Không có trạng thái cần di trú.

## Điều kiện đọc lại

Xem lại khi thêm nguồn thứ hai, khi cần tra nhiều ngôn ngữ hoặc khi có bộ truy vấn độc lập chứng minh nhiều việc không tìm được trong ba hàng đầu.
