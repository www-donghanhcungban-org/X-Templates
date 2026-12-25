# ADR-1. Tra cứu khi ngắt kết nối

Chọn tài liệu lưu cục bộ vì luồng tra cứu phải tiếp tục khi mạng mất. Cân nhắc đọc chỉ qua mạng, phương án này cần hạ tầng lưu trữ ít hơn nhưng không đạt R-001. Khi không thể khôi phục bản cục bộ, điều phối tổng đài chuyển sang tài liệu in và ghi nhận thời gian gián đoạn.

Sơ đồ luồng cho mẫu là nhân viên trực → tra cứu cục bộ → tệp hướng dẫn. Tra cứu cục bộ → dịch vụ gợi ý là phụ thuộc tùy chọn. Bản mẫu mô phỏng trạng thái gợi ý, chưa gọi dịch vụ thật.
