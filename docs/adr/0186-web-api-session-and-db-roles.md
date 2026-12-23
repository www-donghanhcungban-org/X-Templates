# ADR-0186: Gói `web-api-ts` tách tài khoản DB, huỷ phiên ở máy chủ và giới hạn đăng nhập theo tài khoản

- **Trạng thái:** Đề xuất ngày 2026-12-23 (T-5815; R-25 của [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)),
  chờ phiên chính ghi quyết định.
- **Bổ sung:** [ADR-0068](0068-software-factory-direction.md) (gói sản phẩm có starter và phần managed).

## Bối cảnh

Starter là mã mà dự án đích chép về làm nền, nên thiếu sót ở đây nhân ra mọi dự án. Đo trên PostgreSQL 17 trước khi sửa:

- Nút Đăng xuất chỉ xoá phiên trong trình duyệt. Token cũ vẫn đọc được ghi chú tới 12 giờ (`BE-AUTH-004`).
- Mười hai lần sai mật khẩu liên tiếp đều được trả lời bình thường (`BE-AUTH-003`, `SEC-WEB-012`).
- Không có dòng log nào khi đăng nhập (`SEC-LOG-001`).
- Ứng dụng nối bằng `postgres`. RLS chỉ có tác dụng trong `withTenant`; truy vấn quên hàm đó đọc được mọi tenant
  (`DB-SEC-002`, `DB-SEC-008`).

## Quyết định

1. **Hai tài khoản DB.** `MIGRATION_DATABASE_URL` là tài khoản sở hữu bảng, `DATABASE_URL` là tài khoản của ứng dụng. Migration
   `0007` tạo vai trò nhóm `app_runtime` với đúng quyền luồng đăng nhập cần. Vai trò này là thành viên `app_rw` nhưng không kế
   thừa quyền, nên quên `withTenant` thì bị từ chối quyền. `src/roles.ts` tạo tài khoản có mật khẩu; migration không chứa mật
   khẩu, và câu lệnh gửi đi chỉ mang bản băm SCRAM.
2. **Chạy sai tài khoản thì dừng.** Server không khởi động khi tài khoản là superuser, có `BYPASSRLS`, tạo được vai trò hoặc sở
   hữu bảng. `/readyz` kiểm lại, vì database có thể chưa nối được lúc khởi động.
3. **`POST /v1/logout` xoá đúng phiên của token gửi lên.** Gọi lại vẫn nhận 200. Giao diện xoá phiên trên máy trước rồi mới gọi
   máy chủ; gọi hỏng thì nói rõ phiên chưa bị huỷ.
4. **Đếm lần thử trong PostgreSQL, trước khi so mật khẩu, bằng một câu lệnh.** Mười lần trong 15 phút thì khoá 15 phút. Email
   không có tài khoản cũng bị đếm và khoá như email có thật. Lần thử lúc đang khoá không kéo dài khoá. Cấu hình có trần: 100
   lần và một giờ.
5. **Khoá HMAC của mã tham chiếu nằm trong DB** (`login_ref_key`, sinh ngẫu nhiên lúc migrate). Mã này dùng làm khoá đếm và ghi
   log thay cho email.
6. **Nhật ký là dòng JSON ra stdout**, chỉ gồm giá trị do máy chủ sinh hoặc đã qua danh sách cho phép.

## Phương án đã loại

- **Đặt khoá HMAC ở biến môi trường:** đúng kiểu thường gặp, nhưng thêm một bí mật bắt buộc cho mọi dự án, và hai tiến trình đặt
  lệch nhau thì bộ đếm tách đôi mà không ai biết. Để trong DB thì người đọc được khoá cũng đã đọc được bảng `users`, tức không mất
  thêm gì; người chỉ đọc log vẫn không dò được email.
- **Khoá luỹ tiến** (1, 2, 4… phút): cho ít lần đoán hơn, nhưng sau vài lần thì kẻ tấn công chỉ cần một lần sai mỗi chu kỳ để giữ
  người dùng ở ngoài. Khoá cố định bắt họ gửi lại đủ mười lần.
- **Khoá tới khi quản trị mở:** cho người lạ quyền khoá bất kỳ ai.
- **Kiểm vai trò bằng tài liệu, không chặn khởi động:** cấu hình sai không có triệu chứng nào cho tới khi lộ dữ liệu.
- **Ghi nhật ký vào bảng:** cần thời hạn lưu và quyền chỉ thêm (`SEC-LOG-007`), thuộc về dự án. Stdout để kho log của dự án thu.

## Hệ quả

- Dự án đích tự gộp phần starter theo README của gói. Phần managed (compose, seed, adapter preview) vẫn chạy với starter cũ.
- Cần PostgreSQL 16 trở lên vì `GRANT … WITH INHERIT FALSE`; gói hỗ trợ 17.
- `app_runtime` là vai trò của cả cụm: hai dự án dùng chung cụm thì tài khoản của dự án này nối được database của dự án kia trừ khi
  thu hồi `CONNECT`.
- Khoá theo tài khoản vẫn bị lợi dụng để làm phiền: kẻ gửi đều đặn mười lần sai mỗi 15 phút giữ được người dùng ở ngoài phần lớn
  thời gian. Lớp đỡ là giới hạn theo IP ở proxy, gói chưa có.
- Mỗi lần đăng nhập thêm vài câu lệnh ngắn, nhỏ so với scrypt.

**Kiểm:** `test/session.test.ts`, `test/roles.test.ts` của starter và 11 ca sai cố ý trong `mutants.json`.

**Đường lùi:** `node src/migrate.ts down` hai lần rồi dùng lại ảnh cũ; hai migration chỉ thêm bảng và quyền. Chỉ muốn về một tài
khoản thì phải lùi cả mã, vì server mới từ chối tài khoản sở hữu bảng.
