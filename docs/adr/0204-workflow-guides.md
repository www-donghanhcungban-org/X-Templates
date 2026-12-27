# ADR-0204: Tra hướng dẫn theo tình huống và gắn vào việc

- **Trạng thái:** Phiên chính chấp nhận ngày 27/12/2026 theo D-1004. Triển khai trong `scripts/xt_find.py` và [bảng hướng dẫn](../../framework/workflows/guides.md).

## Bối cảnh

[Đo trên mốc 06d9669e](../../research/2026-12-27-stored-guides.md) cho thấy `find --workflow` không khớp mô tả dài của 127 tình huống mới. Cờ này ưu tiên tên việc cụ thể theo [ADR-0203](0203-workflow-routing.md). 28 nhóm thực hành trong kho tham khảo cắt ngang 72 hạng mục và 58 skill của khung.

## Yếu tố quyết định

Chạy ngoại tuyến trên cả hai kiểu cài. Giữ giao ước cũ khi không dùng cờ mới. Truy được lý do khớp và vị trí nguồn. Không thêm quyền, cài phụ thuộc hoặc tăng số skill thường trực.

## Phương án đã xét

- Giữ nguyên hiện trạng. Người dùng phải tự rút từ khóa và ghép các bước kiểm.
- Nhập gói skill bên ngoài. Có nhiều chi tiết nhưng trùng tên việc, cần bảo trì cả mã phụ trợ, nguồn và quyền.
- Viết bảng chỉ dẫn theo nhóm và đọc khi yêu cầu. Có thể kiểm liên kết với mọi việc, phải theo dõi tên hạng mục, từ đồng nghĩa và chỗ nhập nhằng.

## Quyết định

Thêm `find --guide` để khớp mã nhóm hoặc cộng số từ của các cụm dấu hiệu khác nhau, ưu tiên mã đầy đủ. Chỉ đọc cột dấu hiệu khi tìm gần đúng. Hai nhóm bằng điểm giữ thứ tự tệp. Khi kết hợp `--workflow --guide`, tìm theo việc như cũ rồi gắn hướng dẫn theo skill được chỉ định hoặc hạng mục. Không áp điểm của mô tả dài để xếp lại việc.

## Hệ quả và xác nhận

Dữ liệu vẫn đọc được khi không có công cụ. Một mô tả có thể phù hợp nhiều nhóm. Không dùng kết quả để cấp quyền hoặc tự chọn hành động. Mã nhóm là khóa tra, không đại diện cho plugin được cài. Bảng hỏng hoặc thiếu tuyến cần dùng báo lỗi, còn đường tra cũ độc lập với bảng mới.

[Kế hoạch T-5920 đến T-5923](../autopilot/PLAN-stored-guides-2026-12-27.md) và các bài kiểm tra trong `tests/test_workflow_catalog.py`, `tests/test_find_workflow.py` bảo vệ cả hai kiểu cài, dạng JSON, các trường hợp không khớp, hỏng bảng và liên kết tới skill. Có thể đảo phần cờ, bảng, tài liệu và các chỗ gọi trong cùng thay đổi mà không di trú trạng thái.

## Điều kiện đọc lại

Xét lại khi tiếp nhận danh mục thứ hai hoặc khi một bộ tình huống độc lập cho thấy cách khớp cụm từ làm bỏ sót nhóm quan trọng. Đánh giá lựa chọn và kết quả thực thi riêng.
