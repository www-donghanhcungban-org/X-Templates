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
   hữu database, lược đồ, bảng. Database có thể chưa nối được lúc khởi động, nên `/v1` chỉ phục vụ sau khi tài khoản được kiểm
   đạt một lần; `/readyz` kiểm lại mỗi lần gọi, kèm việc đổi sang được `app_rw`.
3. **`POST /v1/logout` xoá đúng phiên của token gửi lên.** Gọi lại vẫn nhận 200. Giao diện xoá phiên trên máy trước rồi mới gọi
   máy chủ; gọi hỏng thì nói rõ phiên chưa bị huỷ.
4. **Đếm lần thử trong PostgreSQL, trước khi so mật khẩu, bằng một câu lệnh.** Mười lần trong 15 phút thì khoá 15 phút. Email
   không có tài khoản cũng bị đếm và khoá như email có thật. Lần thử lúc đang khoá không kéo dài khoá. Cấu hình có trần: khoá
   tối đa một giờ, và không cặp giá trị nào cho quá 1000 lần đoán mỗi ngày (mặc định 960).
   **Thiết bị đã từng đăng nhập đúng được đếm riêng** (OWASP gọi là device cookies): server phát mã có chữ ký gắn với tài khoản,
   client gửi lại ở lần sau. Người lạ làm khoá tài khoản thì chủ tài khoản vẫn vào được từ máy quen. Chữ ký gồm cả chuỗi băm mật
   khẩu hiện tại, nên đổi mật khẩu là huỷ mọi mã đã phát. Thiếu bước này thì người từng biết mật khẩu gom sẵn bao nhiêu mã cũng
   được rồi dò tiếp sau khi chủ đổi mật khẩu (đo với 25 mã: 250 lần đoán trong một cửa sổ, không lần nào bị chặn).
5. **Khoá HMAC của mã tham chiếu nằm trong DB** (`login_ref_key`, sinh ngẫu nhiên lúc migrate). Mã này dùng làm khoá đếm và ghi
   log thay cho email.
6. **Nhật ký là dòng JSON ra stdout**, chỉ gồm giá trị do máy chủ sinh hoặc đã qua danh sách cho phép.

## Phương án đã loại

- **Đặt khoá HMAC ở biến môi trường:** đúng kiểu thường gặp, nhưng thêm một bí mật bắt buộc cho mọi dự án, và hai tiến trình đặt
  lệch nhau thì bộ đếm tách đôi mà không ai biết. Để trong DB thì người đọc được khoá cũng đã đọc được bảng `users`, tức không mất
  thêm gì; người chỉ đọc log vẫn không dò được email.
- **Khoá luỹ tiến** (1, 2, 4… phút): cho ít lần đoán hơn, nhưng sau vài lần thì kẻ tấn công chỉ cần một lần sai mỗi chu kỳ để giữ
  người dùng ở ngoài. Khoá cố định bắt họ gửi lại đủ mười lần.
- **Khoá tới khi quản trị mở:** cho người lạ quyền khoá bất kỳ ai. Trần 100 lần sai liên tiếp của NIST SP 800-63B-4 rơi vào
  đúng chỗ này khi áp cho lần thử của người lạ, nên gói không làm và ghi là độ lệch.
- **Chỉ trông vào giới hạn theo IP ở proxy để chống khoá oan:** đo với cấu hình mặc định, khoảng 12 yêu cầu mỗi 15 phút là đủ giữ
  một tài khoản bị khoá gần như liên tục. Không giới hạn theo IP nào dùng được lại thấp hơn mức đó.
- **Cookie HttpOnly cho mã thiết bị:** kín hơn trước XSS, nhưng API của gói dùng Bearer và giao diện gửi `credentials: "omit"`. Mã bị
  lộ chỉ cho thêm một bộ đếm, không cho phiên.
- **Hạn dùng hoặc trần số mã cho mỗi tài khoản:** sau khi mã gắn với mật khẩu, chỉ người đang biết mật khẩu mới xin được mã mới, mà
  người đó không cần đoán. Hạn dùng bắt thêm cơ chế gia hạn; trần số mã thì cần bảng lưu và cho người biết mật khẩu đẩy máy của chủ
  ra ngoài.
- **Kiểm vai trò bằng tài liệu, không chặn khởi động:** cấu hình sai không có triệu chứng nào cho tới khi lộ dữ liệu.
- **Ghi nhật ký vào bảng:** cần thời hạn lưu và quyền chỉ thêm (`SEC-LOG-007`), thuộc về dự án. Stdout để kho log của dự án thu.

## Hệ quả

- Dự án đích tự gộp phần starter theo README của gói. Phần managed (compose, seed, adapter preview) vẫn chạy với starter cũ.
- Cần PostgreSQL 16 trở lên vì `GRANT … WITH INHERIT FALSE`; gói hỗ trợ 17.
- `app_runtime` là vai trò của cả cụm: hai dự án dùng chung cụm thì tài khoản của dự án này nối được database của dự án kia trừ khi
  thu hồi `CONNECT`.
- **Còn hở:** kẻ gửi đều đặn mười lần sai mỗi 15 phút vẫn giữ được tài khoản bị khoá đối với thiết bị mới. Giới hạn theo IP không
  chặn được. Muốn đóng nốt cần đường vào không dùng mật khẩu, thuộc về dự án.
- Mỗi mã thiết bị bị lộ cho kẻ tấn công thêm một hạn mức đoán tới khi mật khẩu đổi. Xoay `login_ref_key` huỷ mã của mọi tài khoản.
- Vai trò nhóm không nằm trong bản sao lưu; `src/roles.ts` dựng lại chúng trên cụm mới, **trước** khi khôi phục. Khôi phục trước thì các
  câu `GRANT` đã mất: lệnh dừng và yêu cầu khôi phục lại, không tự cấp lại quyền vì nó không biết dự án đã cấp những gì.
- Mỗi database một tài khoản ứng dụng. `src/roles.ts` ghi tên database vào ghi chú của tài khoản để không đổi nhầm mật khẩu của môi
  trường khác trên cùng cụm.
- Phiên chỉ mở khi mật khẩu vừa so vẫn là mật khẩu hiện tại. Giao dịch đổi mật khẩu do dự án viết cần khoá bảng `sessions` như README
  hướng dẫn thì mới không sót phiên nào; `app_runtime` không có quyền khoá hàng `users` nên gói không tự đóng được khe này.
- Nhật ký mới đủ một phần `SEC-LOG-001`, nên `pack.json` không khai ID đó.
- Mỗi lần đăng nhập thêm vài câu lệnh ngắn, nhỏ so với scrypt.

**Kiểm:** `test/session.test.ts`, `test/roles.test.ts` của starter và 20 ca sai cố ý trong `mutants.json`.

**Đường lùi:** `node src/migrate.ts down` hai lần rồi dùng lại ảnh cũ; hai migration chỉ thêm bảng và quyền. Chỉ muốn về một tài
khoản thì phải lùi cả mã, vì server mới từ chối tài khoản sở hữu bảng.
