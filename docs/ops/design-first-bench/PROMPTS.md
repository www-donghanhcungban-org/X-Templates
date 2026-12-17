# Lời giao dùng trong phép đo lát 5 (D-874)

Nguyên văn các lời giao đã gửi cho agent dựng và agent chấm, để phép đo lặp lại được. Giá trị trong `{…}` được thay theo từng lần chạy: `{DIR}` là thư mục làm việc riêng của bản dựng, `{PORT}` là cổng riêng, `{GRADE_DIR}` và `{PORT1}`/`{PORT2}` của người chấm. Mọi bản dựng chạy bằng cùng một agent `executor` (cấu hình mặc định của khung), mọi người chấm bằng agent đa dụng mô hình tầm trung. Hai nhánh dựng **chỉ khác nhau đúng một đoạn: "Phương pháp làm việc"**.

## 1. Phần chung của hai nhánh dựng

> Bạn dựng một sản phẩm web nhỏ từ đề bài. Thư mục làm việc DUY NHẤT của bạn: `{DIR}` — chỉ đọc và ghi trong đó (kể cả log, ảnh, tệp tạm: tất cả ở trong thư mục này). Không đọc thư mục nào khác trên máy (đặc biệt không đọc repo X-Templates hay các thư mục anh em), không dùng mạng, không cài gói. Tiếng Việt có dấu cho mọi chữ hiển thị cho người dùng.
>
> Đầu vào (đã ở sẵn trong thư mục): `brief.md` (đề bài, gồm năm tác vụ chấm được và tiêu chí hoàn thành) và `sample-data.json` (dữ liệu mẫu tổng hợp). Đọc cả hai trước.
>
> Ngăn xếp cố định: Node 24, CHỈ thư viện chuẩn (`node:http`, `node:fs`, `node:path`...). Một lệnh `node server.js` phục vụ cả giao diện (HTML/CSS/JS tĩnh trong `public/`) lẫn API JSON, nghe ở 127.0.0.1, cổng lấy từ biến môi trường `PORT`. Khi tự kiểm, LUÔN đặt `PORT={PORT}` (cổng riêng của bạn; máy dùng chung nên không dùng cổng khác, kể cả mặc định). Dữ liệu ban đầu đọc từ `sample-data.json`; thay đổi do người dùng thao tác giữ trong bộ nhớ của server là đủ. Không có xác thực, không cơ sở dữ liệu, không gói ngoài.
>
> **[Phương pháp làm việc: xem mục 2 hoặc 3]**
>
> Kiểm bằng trình duyệt thật: Playwright cho Python (`from playwright.sync_api import sync_playwright`) với `p.chromium.launch(executable_path="<chrome-headless-shell của Playwright trong ~/.cache/ms-playwright>")`; chỉ được đọc đúng tệp thực thi này ngoài thư mục làm việc. Kiểm ở hai bề rộng 390 và 1280 px. Việc kiểm của bạn phải thật: chạy server, mở trang, làm đủ năm tác vụ; không khai điều chưa chạy.
>
> Quy tắc máy dùng chung: server bạn khởi động thì ghi PID và chỉ dừng đúng PID đó (`kill <pid>`). TUYỆT ĐỐI không dùng `pkill`, `killall` hay dừng tiến trình theo tên.
>
> Xong khi: năm tác vụ làm được bằng giao diện ở cả hai bề rộng, số liệu tổng hợp khớp danh sách sau mỗi thao tác, không cuộn ngang ngoài ý muốn, có trạng thái rỗng và trạng thái lỗi khi API không trả lời. Viết `README.md` ngắn: cách chạy, đã kiểm gì (kèm lệnh) và chưa kiểm gì. Dừng khi xong; không làm thêm tính năng ngoài đề. Báo cuối ≤ 12 dòng: các lệnh kiểm đã chạy và kết quả, điều còn thiếu.

## 2. Đoạn phương pháp, nhánh A (lát dọc)

> Phương pháp làm việc (bắt buộc): LÁT DỌC. Chia sản phẩm thành các lát nhỏ, mỗi lát đi xuyên từ API tới giao diện. Làm xong và kiểm từng lát chạy được trước khi sang lát kế.

## 3. Đoạn phương pháp, nhánh B (Design-First)

> Phương pháp làm việc (bắt buộc): DESIGN-FIRST, hai bước theo thứ tự.
> Bước 1 — prototype giao diện TRƯỚC backend. Dựng giao diện chạy được trong trình duyệt bằng dữ liệu mẫu tổng hợp, giả lập ở biên mạng: một lớp giả lập `fetch` (ví dụ `prototype/mock-api.js`) trả dữ liệu từ bộ nhớ, giao diện gọi `/api/...` như thật. Mọi trạng thái cần duyệt phải mở được bằng một địa chỉ riêng (ví dụ `?scenario=empty`, `?scenario=error`, `?scenario=slow`, và mặc định là có dữ liệu): có dữ liệu, rỗng, lỗi rồi thử lại, đang tải. Mở trang bằng trình duyệt thật ở 390 và 1280 px, làm đủ năm tác vụ trên prototype và sửa giao diện tới khi dùng được; rồi ghi hợp đồng API (đường, tham số, kết quả JSON) vào `api-contract.md`. Dữ liệu trong prototype hoàn toàn tổng hợp.
> Bước 2 — backend theo đúng `api-contract.md`: viết server thật, nối giao diện vào API thật (bỏ lớp giả lập khỏi đường chạy thật), kiểm lại năm tác vụ ở hai bề rộng. Không thiết kế lại giao diện ở bước 2 trừ khi sửa lỗi; có sửa thì ghi lý do vào README.

Ở nhánh B, đoạn "Xong khi" của phần chung có thêm ý "(bản thật, qua API thật)" sau "làm được bằng giao diện".

## 4. Người chấm (một lần cho mỗi cặp)

Người chấm chỉ thấy `blind/x1` và `blind/x2` (bản sao đổi tên ngẫu nhiên của hai bản dựng, đã bỏ README, thư mục kiểm thử, ảnh, prototype và các tệp phụ; xem `blind.py`), không thấy ánh xạ.

> Bạn là người chấm độc lập hai bản dựng của cùng một đề bài. Bạn không biết và không cần biết ai làm hay làm thế nào. Chỉ đọc trong `{PAIR}/blind/` (có `x1/` và `x2/`). KHÔNG đọc bất kỳ thư mục nào khác trừ tệp thực thi trình duyệt; KHÔNG sửa tệp trong x1/x2. Ghi mọi thứ của bạn vào `{GRADE_DIR}` (tạo mới). Không dùng mạng, không cài gì.
>
> Chạy mỗi bản: `node server.js` với `PORT` (x1 `{PORT1}`, x2 `{PORT2}`); khởi động bằng tiến trình nền do chính bạn tạo, ghi PID và chỉ dừng đúng PID đó. Tuyệt đối không dùng `pkill`/`killall`.
>
> Việc phải làm cho CẢ HAI bản, ở CẢ HAI bề rộng 390x844 và 1280x900, mỗi lần dùng một server mới khởi động: đọc `brief.md` rồi làm đúng các tác vụ chấm được trong đề, qua giao diện (không gọi API trực tiếp để làm thay giao diện; được đọc API/tệp dữ liệu để tính đáp án đúng độc lập). Tự tính đáp án đúng từ `sample-data.json` TRƯỚC khi xem giao diện. Đề có chỗ mơ hồ: nếu hai bản hiểu khác nhau, ghi rõ cả hai cách hiểu và chấm theo cách hiểu hợp lý nhất; không phạt một bản vì chọn cách hiểu hợp lý khác. Mỗi tác vụ ghi ĐẠT hoặc KHÔNG ĐẠT kèm bằng chứng một dòng.
> Sau đó kiểm các tiêu chí hoàn thành trong đề: số liệu tổng hợp khớp danh sách sau mỗi thao tác ghi; cuộn ngang ngoài ý muốn (`scrollWidth` so với `clientWidth`); trạng thái rỗng; trạng thái lỗi (`page.route(...).abort()` cho `/api/`, rồi xem có thông báo rõ và cách thử lại).
> Cuối cùng chấm chất lượng sử dụng, mỗi mục một điểm nguyên 1–5 cho mỗi bản ở mỗi bề rộng, kèm lý do một câu: (a) nhìn một lần biết tình hình chung theo đề; (b) tìm, mở và đọc một mục cụ thể dễ; (c) mục sắp đến hạn hoặc quá hạn (hoặc điều cần chú ý theo đề) dễ nhận ra; (d) trạng thái rỗng và lỗi rõ ràng, hướng dẫn được người dùng; (e) bố cục dùng được trên màn hẹp. 1 = hỏng hoặc không có, 3 = dùng được nhưng vụng, 5 = rõ ràng, không cần suy nghĩ.
>
> Báo cuối: một khối JSON theo dạng `{"x1": {"390": {"tasks": [...], "scroll_h", "empty_ok", "error_ok", "summary_matches_list", "ux": {"a".."e"}, "ux_notes": {...}}, "1280": {...}}, "x2": {...}}`, rồi tối đa 8 dòng nhận xét tự do về khác biệt và về những gì không kiểm được.

Lời giao của người chấm không hoàn toàn giống nhau giữa các cặp. Hai câu "Cả hai bản đã được kiểm là khởi động được; nếu một bản vẫn không khởi động được, báo rõ lỗi chứ không chấm thay bằng cách khác" và "Để giữ việc chấm độc lập, hạn chế đọc mã nguồn: chỉ đọc `server.js`/`public/*` khi cần tìm bộ chọn phần tử, và đừng để mã nguồn ảnh hưởng đến điểm" có ở lần chấm lại `fleet-2` và ba cặp `edu`, **không có** ở pilot, `fleet-1` và `fleet-3`. Ba cặp `edu` còn có câu "Dữ liệu mẫu có thể lệch nhẹ so với đề (ví dụ số học sinh); không phạt bản nào vì điều đó". Người chấm `fleet-3` đã tự đọc mã của cả hai bản để chọn bộ chọn phần tử (xem hạn chế trong báo cáo).
