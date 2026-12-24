# ADR-0188: Gói `web-api-ts` tự khoá quyền nối vào database

- **Trạng thái:** Đã chấp nhận ngày 2026-12-24 theo D-959 của phiên chính.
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

1. `src/roles.ts` cấp `CONNECT` riêng cho tài khoản ứng dụng rồi thu hồi của `PUBLIC`. Bước này chạy
   sau khi tài khoản đã tạo xong, chỉ chờ khoá 3 giây mỗi lần và khoảng 13 giây cho cả bước, nên không làm hỏng lần triển khai. Quyền cấp cho `app_rw`, `app_runtime` cũng bị thu hồi, vì với hàng rào này chúng tương đương `PUBLIC`.
2. **Không cắt tài khoản có thể đang phục vụ.** Có tài khoản không rõ của ai đang nối, hoặc có quyền riêng ở database này, thì lệnh
   để nguyên và in cảnh báo kèm câu cần chạy. Lần triển khai sau lại nhắc cho tới khi có người quyết.
3. **Tư cách thành viên của `app_runtime`, `app_rw` không phải bằng chứng đang dùng.** Đó là vai trò chung của cụm; tính nó thì một tài
   khoản tạo tay ở dự án khác đủ giữ database này mở cho chính nó.
4. **Giám sát và sao lưu được giữ qua `pg_monitor`, `pg_read_all_data`**, không qua từng tài khoản. Hai vai trò đó do quản trị cụm cấp.
   Xét từng tài khoản thì cụm nào có giám sát cũng không bao giờ khoá được.
5. **Mọi thay đổi đều nêu tên.** Tài khoản được giữ nhờ ghi chú, tài khoản bị cắt, và tài khoản có vai trò của gói mà vẫn vào được sau
   khi khoá. Tài khoản ghi chú thuộc database khác chỉ được nêu khi có dấu hiệu dùng ở đây, để cụm nhiều dự án không ra danh sách dài.
6. Không đủ quyền, hoặc ứng dụng nằm trong database `postgres`, thì cũng chỉ cảnh báo. Lệnh vẫn thoát 0 để không chặn triển khai.

## Phương án đã loại

- **Đặt tên vai trò nhóm theo từng database:** cắt tận gốc, nhưng đổi migration đã phát hành và mọi câu `GRANT` mà dự án đã viết.
- **Thu hồi trong migration:** tài khoản migration thường không phải chủ database, và migration không biết tài khoản ứng dụng nào cần
  giữ. Migration đã áp cũng không chạy lại khi thêm database hay khôi phục sang cụm mới.
- **Luôn thu hồi, rồi báo sau:** sao lưu hay giám sát có thể hỏng ngay sau một lần triển khai mà không ai hay.
- **Tự cấp quyền cho mọi tài khoản đang nối:** kẻ đang nối trái phép cũng được cấp.
- **Chỉ tin ghi chú khi tài khoản đang nối:** tiến trình cũ có nhóm kết nối rảnh sẽ bị cắt giữa lúc đổi tài khoản.
- **Xếp hàng bằng khoá tư vấn:** ai nối được vào database cũng giữ được khoá đó. Đã thử: tài khoản của dự án khác giữ khoá thì lệnh hết
  giờ sau 15 giây và không khoá được database.
- **Server từ chối chạy khi `PUBLIC` còn quyền:** làm dừng mọi dự án đã nâng mà chưa kịp khoá, kể cả dự án có cụm riêng.

## Hệ quả

- Hàng rào nằm ở từng database: database nào chưa chạy lệnh thì vẫn mở.
- **Còn hở, có nêu tên:** người tạo được vai trò trên cụm (tài khoản migration của dự án khác) giả được ghi chú và được giữ lại ở lần
  khoá đầu. Đóng hẳn thì mỗi dự án cần một cụm riêng, hoặc quản trị giữ `CREATEROLE`.
- **Còn hở, có cảnh báo:** tài khoản lạ đang nối, hoặc từng tạo một đối tượng ở đây, làm lệnh không khoá cho tới khi có người quyết.
- Ứng dụng dùng tài khoản tạo tay mà nhóm kết nối đang rảnh thì bị cắt ở lần nối kế tiếp; lệnh nêu tên nó.
- **Còn hở, có cảnh báo:** ai có một quyền trên database (`PUBLIC` luôn còn `TEMPORARY`) thì giữ được dòng quyền của nó bằng một giao dịch
  để mở. Khi đó chưa khoá được lần đầu và chưa cấp được cho tài khoản mới; lệnh nêu phiên đang giữ, hoặc nói không xác định được. Database đã khoá thì triển
  khai lại không bị ảnh hưởng. Không thu hồi `TEMPORARY` vì tài khoản hợp lệ có thể đang dùng bảng tạm.
- Tài khoản có quyền nối riêng phải được thu hồi quyền trước khi `DROP ROLE`.
- Hai lần chạy cùng lúc trên một database thì bên gặp "tuple concurrently updated" tự chạy lại.

**Kiểm:** nhóm "database chỉ nhận tài khoản của nó" trong `test/roles.test.ts` của starter, và hai ca sai cố ý
`database-open-to-cluster`, `database-close-cuts-users`.

**Đường lùi:** `GRANT CONNECT ON DATABASE <database> TO PUBLIC` trả database về như cũ; dùng lại `src/roles.ts` bản trước để lệnh
không khoá nữa.
