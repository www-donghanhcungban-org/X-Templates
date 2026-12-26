# ADR-0201: Dựng ngữ cảnh đầu phiên trong một module Python

- **Trạng thái:** Đã chấp nhận ngày 2026-12-26 theo yêu cầu rút gọn hook của chủ repo.
- **Liên quan:** [ADR-0125](0125-progress-char-caps-and-section-priority.md) (ngân sách), [ADR-0190](0190-pinned-guard-bytecode.md) (bytecode), [ADR-0200](0200-session-leftovers.md).

## Bối cảnh

`session-start.sh` dài 191 dòng, một nửa là Python nhúng trong chuỗi bash nên không kiểm kiểu, không lint và không đo độ phủ được. Mỗi khối lại khởi động một Python và biên dịch lại cả `xt.py`.

## Quyết định

1. Mọi việc dựng nội dung nằm ở `.claude/hooks/session_context.py`. `session-start.sh` chỉ kiểm Python, chạy nền hai bước dọn và gọi module.
2. Module nạp `xt.py` một lần từ nguồn, không ghi và không tin bytecode, rồi chạy bốn lệnh chỉ đọc trong cùng tiến trình.
3. Thứ tự khối, ngân sách và câu chữ giữ nguyên.
4. Module hỏng hay thiếu thì hook in một câu nhắc đọc `PROGRESS.md` và `AGENTS.md`, vẫn thoát 0.

## Phương án đã loại

- Giữ Python nhúng trong bash và chỉ gom lại: vẫn không kiểm kiểu, không đo độ phủ được.
- Thêm một lệnh con vào `xt.py`: tệp đã đúng trần dòng, và `xt.py` hỏng thì mất cả ngữ cảnh thay vì chỉ mất vài khối.
- Lưu bytecode của `xt.py` để nạp nhanh hơn: chỉ bớt khoảng 0,3 giây, đổi lại phải tin tệp trong thư mục agent ghi được (AUD-SEC-074).

## Hệ quả

- Đo ba lượt xen kẽ ngày 2026-12-26 ở kho khung: nội dung hai bản giống từng ký tự, trung vị 2,47 giây (cũ) và 2,42 giây (mới). Lợi ích là đọc và kiểm được, không phải tốc độ.
- Một lệnh treo làm cả khối ngữ cảnh treo theo tới hạn 20 giây của hook, như trước.
- Dự án đã sửa `session-start.sh` giữ bản của mình; bản cũ vẫn chạy vì không phụ thuộc module mới.
- Đường lùi: hoàn nguyên commit này, không có dữ liệu phải chuyển.
