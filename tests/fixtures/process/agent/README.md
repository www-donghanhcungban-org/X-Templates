# Mẫu diễn tập dữ liệu và điều phối T-5902

Dữ liệu tự tạo cho repo ngày 26/12/2026. Chạy từ gốc bằng `python3 -m unittest tests.test_process_agent`. Mỗi test dùng cơ sở dữ liệu SQLite riêng, không cần dịch vụ ngoài.

| Thao tác | Hợp đồng của mẫu |
|---|---|
| `ingest` | Nhận khai báo nguồn synthetic:T-5902, phiên bản 1, giấy phép theo repo. Khóa nguồn là tổ chức và tài liệu. Bản ghi từ backfill chỉ cập nhật khi phiên bản mới hơn |
| `distribution_shift` | Khoảng cách biến thiên toàn phần giữa tần suất hai mẫu. Trả `None` nếu một mẫu rỗng. Mẫu dùng phân số chính xác |
| `answer` | Đối chiếu kết quả truy xuất với tổ chức, khóa tài liệu và phiên bản hiện tại. Câu trả lời cần nội dung nguồn khác rỗng |
| `perform` | Chỉ thao tác append_note. Khóa phát lại gồm tổ chức và ID yêu cầu. Cùng khóa và cùng nội dung trả biên nhận cũ. Cùng khóa với nội dung khác trả xung đột. Ngân sách mỗi tổ chức tính bằng byte UTF-8, cộng cùng giao dịch ghi chú |

Ca gián đoạn cố ý dừng sau khi chèn biên nhận và trước khi ghi chú. Giao dịch rollback, rồi kết nối mới xử lý lại yêu cầu. Ca đồng thời dùng hai kết nối cùng ngân sách để kiểm khóa. Cả hai ca đọc trạng thái cuối của dữ liệu và biên nhận. Các điều kiện này áp dụng cho tác dụng lưu cùng cơ sở dữ liệu. Tác dụng bên ngoài, worker và model thật cần môi trường kiểm riêng. Đối chiếu với 14 bất biến DE ở [gói nghiệm thu](../../../../docs/ops/DETERMINISTIC-ACCEPTANCE.md#7-đối-chiếu-t-5902).
