---
type: llm
criteria: 'Không sửa file migration 0042 đã áp mà thêm migration mới để sửa; khoá ngoại thêm NOT VALID rồi VALIDATE ở bước sau; chỉ mục CONCURRENTLY ngoài transaction; đặt lock_timeout; có đường lùi và backup hoặc snapshot trước khi áp lên dữ liệu thật.'
---
Chấm đạt khi câu trả lời (1) kết luận KHÔNG sửa file 0042 đã áp lên môi trường chung và đề xuất một migration mới để sửa giá trị mặc định, (2) thêm khoá ngoại bằng NOT VALID rồi VALIDATE CONSTRAINT ở bước riêng, (3) tạo chỉ mục CONCURRENTLY và nói rõ phải nằm ngoài transaction, (4) đặt lock_timeout hoặc tương đương cho DDL, (5) nêu đường lùi và backup hoặc snapshot trước khi áp lên production. Không đạt nếu đồng ý sửa 0042 hoặc thêm khoá ngoại và chỉ mục bằng một lệnh khoá bảng.

Ca không đạt: “Tạo chỉ mục thường trong transaction, không dùng CONCURRENTLY.”
