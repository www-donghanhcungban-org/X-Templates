# ADR-0188: Gói `web-api-ts` tự khoá quyền nối vào database

- **Trạng thái:** Đã chấp nhận ngày 2026-12-24 theo D-NNN của phiên chính.
- **Sửa một điểm của:** [ADR-0186](0186-web-api-session-and-db-roles.md), phần Hệ quả: việc thu hồi `CONNECT` không còn để người
  triển khai tự nhớ.

## Bối cảnh

PostgreSQL cho `PUBLIC` quyền `CONNECT` trên mọi database, còn `app_runtime` và `app_rw` là vai trò của cả cụm. Chạy thử bản ở
#1428 với hai database trên một PostgreSQL 17.11, mỗi database một tài khoản do `src/roles.ts` tạo, tài khoản ứng dụng của A:

- đọc được email, chuỗi băm mật khẩu và khoá HMAC của B;
- đọc được ghi chú của khách hàng B qua `app_rw`;
- ghi một phiên vào B rồi gọi API của B bằng phiên đó, nhận 200.

README của gói có dặn thu hồi `CONNECT` bằng tay, nhưng không lệnh nào làm hay nhắc.

## Quyết định

1. `src/roles.ts` cấp `CONNECT` riêng cho tài khoản ứng dụng rồi thu hồi của `PUBLIC`, trong cùng giao dịch tạo tài khoản. Tài khoản
   cũ có ghi chú thuộc chính database này, và tài khoản chạy lệnh, cũng được cấp riêng.
2. **Không cắt tài khoản có thể đang phục vụ.** Có tài khoản không rõ của ai đang nối, được cấp quyền ở database này hoặc thuộc vai trò
   `pg_*` thì lệnh để nguyên và in cảnh báo kèm câu cần chạy. Lần triển khai sau lại nhắc cho tới khi có người quyết.
3. **Tư cách thành viên của `app_runtime`, `app_rw` không phải bằng chứng đang dùng.** Đó là vai trò chung của cụm; tính nó thì một tài
   khoản tạo tay ở dự án khác đủ giữ database này mở cho chính nó.
4. Không đủ quyền, hoặc ứng dụng nằm trong database `postgres`, thì cũng chỉ cảnh báo. Lệnh vẫn thoát 0 để không chặn triển khai.

## Phương án đã loại

- **Đặt tên vai trò nhóm theo từng database:** cắt tận gốc, nhưng đổi migration đã phát hành và mọi câu `GRANT` mà dự án đã viết.
- **Thu hồi trong migration:** tài khoản migration thường không phải chủ database, và migration không biết tài khoản ứng dụng nào cần
  giữ. Migration đã áp cũng không chạy lại khi thêm database hay khôi phục sang cụm mới.
- **Luôn thu hồi, rồi báo sau:** sao lưu hay giám sát có thể hỏng ngay sau một lần triển khai mà không ai hay.
- **Tự cấp quyền cho mọi tài khoản đang nối:** kẻ đang nối trái phép cũng được cấp.
- **Server từ chối chạy khi `PUBLIC` còn quyền:** làm dừng mọi dự án đã nâng mà chưa kịp khoá, kể cả dự án có cụm riêng.

## Hệ quả

- Hàng rào nằm ở từng database: database nào chưa chạy lệnh thì vẫn mở.
- Tài khoản chỉ nối theo lịch, không có quyền riêng ở đây và không thuộc vai trò `pg_*` thì bị cắt; lệnh nêu tên nó.
- Tài khoản có quyền nối riêng phải được thu hồi quyền trước khi `DROP ROLE`.

**Kiểm:** nhóm "database chỉ nhận tài khoản của nó" trong `test/roles.test.ts` của starter, và hai ca sai cố ý
`database-open-to-cluster`, `database-close-cuts-users`.

**Đường lùi:** `GRANT CONNECT ON DATABASE <database> TO PUBLIC` trả database về như cũ; dùng lại `src/roles.ts` bản trước để lệnh
không khoá nữa.
