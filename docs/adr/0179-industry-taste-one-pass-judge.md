# ADR-0179: Gu theo ngành và một lượt chọn hướng độc lập

- **Trạng thái:** Đã chấp nhận ngày 23/12/2026 theo yêu cầu của chủ khung. Sửa một điểm của [ADR-0144](0144-ui-design-capability.md):
  cho phép đúng một lượt chọn hướng độc lập với màn mới hoặc đổi hướng. Các phần khác của ADR-0144 giữ nguyên.

## Bối cảnh và lựa chọn

Vòng đo Design-First cho thấy điểm thị giác của agent dồn ở mức 3–4 và không mục nào hỏi về bản sắc. Gói ngành chỉ có
luật và nghiệp vụ. Chủ khung yêu cầu agent độc lập chọn gu, `design_first` để người đánh giá chọn, thêm nhiều ngành,
ít mã và ít review.

1. Một tệp hồ sơ cho mỗi ngành, một agent phê bình lặp nhiều vòng, một trang chọn A/B. Nhiều tệp và nhiều lượt gọi.
2. **Chọn:** một bảng cho mọi ngành và một mẫu lời giao cho phiên con có sẵn, gọi một lượt.
3. Thêm agent `design-judge`. Bị loại vì vai mới đổi `model-tiers.json`, kéo theo chạy lại bộ eval reviewer có tính phí,
   trong khi việc này không cần quyền hay công cụ riêng.

Chủ khung yêu cầu thêm chuyển động hợp ngành và tránh rập khuôn. Mỗi ngành có một chuyển động kể một việc thật của
ngành, chỉ thêm vào hướng đã chọn. Làm cho cả ba hướng bị loại vì tốn gấp ba và bản nhiều hiệu ứng dễ thắng nhờ bắt mắt.

## Hệ quả và xác nhận

Màn mới tốn thêm hai bản HTML tĩnh và một lượt đọc ảnh. Sửa nhỏ không tốn thêm gì. Lựa chọn của agent là góp ý, không
chặn merge. Khi người đánh giá chưa trả lời, phiên làm tiếp theo đề nghị của agent, trừ phần cổng duyệt đang giữ.

Kiểm bằng `tests.test_design_quality_docs`. Hiệu quả **chưa chứng minh**: thử trên 12 đề, trần 100 USD, tiêu chí chốt
trước. Thắng dưới 8/12 thì bỏ bước ba hướng và giữ bảng ngành làm tham khảo.
