# ADR-0195: Gói `web-app-ts` — chủ hộp thư mới đặt được mật khẩu

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 theo D-968 của phiên chính (T-5863). Thay mục 5 của [ADR-0192](0192-web-app-ts-pack.md).
- **Liên quan:** [ADR-0186](0186-web-api-session-and-db-roles.md) (khoá đăng nhập theo tài khoản, dùng lại ở T-5860).

## Bối cảnh

ADR-0192 chọn Better Auth nhưng gói chưa gửi email. Hệ quả: không có quên mật khẩu, màn đăng ký cho biết email nào đã có tài khoản, và ai cũng đăng ký được bằng
email của người khác. Cấu hình xác minh thường gặp (đăng ký kèm mật khẩu rồi gửi thư xác minh) vẫn hở: kẻ xấu đặt mật khẩu trước, chủ hộp thư bấm xác minh, và
mật khẩu của kẻ xấu thành mật khẩu thật. Đã dựng lại lỗi này trên Better Auth 1.7.30.

## Yếu tố quyết định

- Mật khẩu chỉ có sau khi chủ hộp thư mở thư.
- Câu trả lời không cho biết email có tài khoản hay không, cả nội dung lẫn thời gian.
- Người mới chạy được ngay ở máy, không cần tài khoản dịch vụ hay Docker.
- Form công khai không thành công cụ dội thư vào người khác.

## Quyết định

1. **Đăng ký và quên mật khẩu là một việc.** Cả hai màn chỉ hỏi email rồi gửi một liên kết dùng một lần, hạn một giờ, tới màn đặt mật khẩu. Người mới khai họ tên ở
   màn đó. Đăng ký kèm mật khẩu bị tắt; tài khoản chưa xác minh không đăng nhập được.
2. **Trả lời trước, làm sau.** Máy chủ chỉ đếm lượt rồi trả lời. Tìm tài khoản, tạo tài khoản, tạo mã và gửi thư chạy sau khi đã trả lời. Đường
   `/request-password-reset` của thư viện bị tắt vì nó làm những việc đó trong lúc trả lời và không qua bộ đếm.
3. **Giới hạn thư:** mỗi hộp thư 3 thư, mỗi địa chỉ mạng 20 thư trong một giờ, đếm trong PostgreSQL bằng bộ đếm của khoá đăng nhập. Hạn đếm tính từ thư cuối và bằng hạn của liên
   kết, nên người lạ xin hết lượt thì chủ vẫn còn liên kết dùng được trong hộp thư.
4. **Đặt mật khẩu xong** thì email được ghi là đã xác minh, mọi phiên cũ bị huỷ, các liên kết còn lại bị bỏ, và bộ đếm của tài khoản về không vì các lần đoán trước là đoán
   mật khẩu cũ. Trình duyệt vừa đặt thành máy quen, nên người lạ khoá lại ngay cũng không chặn được chủ. Số thư của hộp thư đó cũng đếm lại từ đầu, vì các
   thư trước không còn dùng được. Better Auth xoá phiên trước khi ghi mật khẩu mới, và đăng nhập hay đổi mật khẩu đang chạy vẫn tin chuỗi băm đã đọc từ trước. Vì
   vậy gói xoá phiên thêm một lần sau khi ghi, từ chối lượt đăng nhập mà chuỗi băm đã đổi giữa chừng, và chỉ đổi mật khẩu khi chuỗi băm cũ còn nguyên.
5. **Gửi bằng SMTP qua Nodemailer.** Ra khỏi máy là bắt buộc TLS. Production thiếu cấu hình thì không khởi động. Bản dev ghi thư vào `.data/mail/` và in ra terminal.

Better Auth vẫn giữ băm mật khẩu và phiên. Tổ chức và vai trò vẫn do ứng dụng giữ, như ADR-0192.

## Phương án đã xét

- **Giữ nguyên, không gửi thư:** không có đường quên mật khẩu và không chặn được chiếm trước. Loại.
- **Đăng ký kèm mật khẩu rồi gửi thư xác minh:** hai loại thư, thêm một màn, và còn lỗ chiếm trước ở trên. Loại.
- **Đăng nhập bằng liên kết hay mã trong thư, bỏ mật khẩu:** ít mã hơn, nhưng mỗi lần đăng nhập phụ thuộc máy chủ thư. Loại cho mặc định.
- **Gọi API HTTP của một nhà gửi thư:** khoá dự án vào một nhà. SMTP thì nhà nào cũng nhận. Loại.

## Hệ quả

- Không gửi được thư thì không ai đăng ký hay đặt lại mật khẩu được. `pnpm mail:test` gửi thử; nhật ký ghi `mail_failed` kèm mã lỗi, không ghi email.
- Email gõ vào form tạo ra một dòng tài khoản chưa có mật khẩu dù không ai mở thư.
- Dự án đã cài gói phải tự chuyển và cho tài khoản cũ đặt lại mật khẩu: README của gói có các bước.
- Trả lời giống nhau không che được kênh khác, ví dụ kẻ xấu đọc được hộp thư hay nhật ký.

## Xác nhận

`test/inbox.test.ts` và `test/mail.test.ts` của gói, cùng các ca bỏ từng lớp ở `mutants.json`. `tests_e2e/app_flow.py` đi hết đăng ký và quên mật khẩu trên Chromium; CI chạy nó với
bản production gửi thư qua SMTP tới `tests/smtp_sink.py`.

## Đường lùi

Gói chỉ chép vào repo sạch. Hoàn lại commit này thì dự án mới dùng luồng cũ; không có migration nên dữ liệu không phải lùi.
