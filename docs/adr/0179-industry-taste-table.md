# ADR-0179: Gu theo ngành là bảng tham khảo, không thêm bước chọn hướng bằng agent

- **Trạng thái:** Đã chấp nhận ngày 23/12/2026. [ADR-0144](0144-ui-design-capability.md) giữ nguyên.

## Bối cảnh và lựa chọn

Gói ngành chỉ có luật và nghiệp vụ, không nói gì về mật độ, màu, chữ hay chuyển động. Chủ khung yêu cầu agent độc lập chọn gu, thêm
nhiều ngành, chuyển động hợp ngành, ít mã và ít review.

1. Bảng ngành, cộng bước dựng ba hướng của một màn và một phiên con độc lập chọn một lượt. Đã viết và thử.
2. **Chọn:** chỉ giữ bảng ngành và điều kiện kiểm chuyển động làm tham khảo.
3. Mỗi ngành một tệp, agent phê bình nhiều vòng. Bị loại vì nhiều lượt gọi.

Phương án 1 được thử trên 12 ngành với tiêu chí chốt trước ([nhật ký](../ops/INDUSTRY-TASTE-PREREG.md)): dưới 8/12 thì bỏ. Người đánh giá
chọn nó 6/12, tức ngang cách cũ, trong khi mỗi màn tốn thêm hai bản HTML và một lượt đọc ảnh.

## Hệ quả và xác nhận

Không thêm bước, agent hay mẫu mới vào `/ui-design`. Agent so mù cùng 12 cặp chọn phương án 1 cả 12 lần, chỉ trùng người đánh giá 6/12, nên
lựa chọn của agent không được dùng thay người khi chọn gu.

Kiểm bằng `tests.test_design_quality_docs`. Bảng ngành và chuyển động riêng chưa có bằng chứng làm giao diện tốt hơn khi dùng một mình.
