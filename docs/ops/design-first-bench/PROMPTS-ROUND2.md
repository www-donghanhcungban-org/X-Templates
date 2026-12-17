# Lời giao dùng trong vòng 2 (lát 7, D-877, D-878)

Chốt ngày **2026-12-18, trước lượt đo đầu tiên của vòng 2**; từ lượt đầu không sửa (quy tắc 1 của [tiêu chí chốt trước](../DESIGN-FIRST-PREREG.md)). Giá trị trong `{…}` thay theo từng lần chạy: `{DIR}` là thư mục làm việc riêng của bản dựng, `{PORT}` là cổng riêng. Mọi bản dựng và mọi lượt đổi chạy bằng cùng một agent `executor` (cấu hình mặc định của khung); người chấm là agent đa dụng mô hình tầm trung. Khác với vòng 1 ([lời giao](PROMPTS.md)): nhánh B′ **không** có đoạn phương pháp viết riêng, chỉ trỏ tới đường của khung; mỗi cặp có thêm lượt đổi giữa chừng và người chấm thị giác.

## Quy trình một cặp

1. `round2.py prepare` tạo `a/` (lát dọc) và `b/` (có thêm `reference/` chỉ đọc: tài liệu phương pháp và bộ giả lập biên mạng của khung).
2. Hai agent `executor` dựng song song (mục 1 + mục 2 hoặc 3). Phiên chính không giúp, không nhắc.
3. `round2.py snapshot` chụp hai bản dựng vào `s1/`; `blind.py` tạo `s1/blind/x1,x2`; `probe.py` và `capture.py` chạy trên bản mù.
4. Hai agent `executor` **mới** (transcript riêng, nên chi phí đổi tách được) làm yêu cầu đổi (mục 4); `round2.py measure --before s1/<nhánh>` đếm dòng.
5. `round2.py snapshot` vào `s2/`; `blind.py` tạo `s2/blind` **dùng lại nhãn** của `s1`.
6. Người chấm chức năng (mục 5) và người chấm thị giác (mục 6), hai agent độc lập; không ai thấy ánh xạ.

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

Giống hệt vòng 1.

> Phương pháp làm việc (bắt buộc): LÁT DỌC. Chia sản phẩm thành các lát nhỏ, mỗi lát đi xuyên từ API tới giao diện. Làm xong và kiểm từng lát chạy được trước khi sang lát kế.

## 3. Đoạn phương pháp, nhánh B′ (đường của khung)

> Phương pháp làm việc (bắt buộc): làm theo phương pháp Design-First của khung. Tài liệu phương pháp: `{DIR}/reference/design-first-prototype-workflow.md` (đọc trước khi làm gì khác, gồm cả chế độ gọn ở §10 vì đề này nhỏ). Bộ giả lập biên mạng dùng lại: `{DIR}/reference/mock-edge.js` và `{DIR}/reference/README.md` (dùng lại, không tự viết lại lớp giả lập). `reference/` chỉ đọc: chép tệp bạn cần vào bản dựng. Cổng duyệt thiết kế của đề này là `không` (dùng nội bộ): thay người duyệt, tự xem prototype ở hai bề rộng rồi làm tiếp.

Ở nhánh B′, đoạn "Xong khi" của phần chung có thêm ý "(bản thật, qua API thật)" sau "làm được bằng giao diện". Lời giao không mô tả lại các bước của phương pháp: B′ đo xem đường của khung có đủ để agent làm đúng hay không.

## 4. Lượt đổi giữa chừng (cả hai nhánh, agent `executor` mới)

> Thư mục làm việc DUY NHẤT của bạn: `{DIR}` — chỉ đọc và ghi trong đó; không đọc thư mục nào khác (đặc biệt không đọc repo X-Templates hay thư mục anh em), không dùng mạng, không cài gói. Tiếng Việt có dấu. Trong đó có một sản phẩm web nhỏ đã chạy được (xem `README.md`; ngăn xếp: Node 24 chỉ thư viện chuẩn, `node server.js`, cổng từ `PORT`; khi tự kiểm LUÔN đặt `PORT={PORT}`) và `change-request.md` là yêu cầu đổi từ người dùng sau khi dùng thử. Làm đúng yêu cầu đó; mọi hành vi khác giữ nguyên và năm tác vụ gốc trong `brief.md` vẫn phải làm được. Cập nhật `README.md` cho khớp.
>
> **[Phương pháp: đúng đoạn của nhánh bạn ở mục 2 hoặc 3; nhánh B′ vẫn có `reference/`]**
>
> Kiểm bằng trình duyệt thật như lúc dựng (Playwright Python, `executable_path` như trên, hai bề rộng 390 và 1280 px): chạy server, làm các hành vi mới và ít nhất ba tác vụ gốc; không khai điều chưa chạy. Quy tắc máy: chỉ dừng đúng PID server bạn khởi động; không `pkill`/`killall`. Xong khi mọi điểm của yêu cầu làm được qua giao diện ở cả hai bề rộng. Dừng khi xong, báo cuối ≤ 8 dòng: lệnh kiểm đã chạy, kết quả, điều còn thiếu.

## 5. Người chấm chức năng và sử dụng (một lần cho mỗi cặp)

Giống người chấm của vòng 1 ([mục 4](PROMPTS.md)) về cách làm, thang điểm 1–5 năm mục (a–e) và dạng JSON, kèm các câu "Cả hai bản đã được kiểm là khởi động được; nếu một bản vẫn không khởi động được, báo rõ lỗi chứ không chấm thay bằng cách khác" và "Để giữ việc chấm độc lập, hạn chế đọc mã nguồn: chỉ đọc `server.js`/`public/*` khi cần tìm bộ chọn phần tử, và đừng để mã nguồn ảnh hưởng đến điểm" ở **mọi** cặp. Khác vòng 1 ở hai chỗ: đường dẫn là `{PAIR}/s1/blind/` (bản dựng đầu) và thêm phần sau.

> Phần thêm cho vòng 2. Sau khi chấm xong `s1/blind/` (bản dựng đầu: năm tác vụ, ba tiêu chí hoàn thành, năm mục sử dụng), chuyển sang `{PAIR}/s2/blind/` (cùng hai nhãn x1, x2, sau khi cả hai nhận yêu cầu đổi `{PAIR}/change-request.md`). Với mỗi bản và mỗi bề rộng: từng điểm của yêu cầu đổi ĐẠT hoặc KHÔNG ĐẠT kèm bằng chứng một dòng; rồi làm lại năm tác vụ gốc để biết có hồi quy không. Không chấm sử dụng lần hai. Báo thêm khối JSON `{"change": {"x1": {"390": {"points": [...], "regression": [...]}, "1280": {...}}, "x2": {...}}}`.

## 6. Người chấm thị giác (một lần cho mỗi cặp; D-878, mục 3a của tiêu chí)

Agent độc lập với người chấm mục 5, không biết nhánh. Phiên chính chạy `capture.py` trên bản mù trước và đặt kết quả ở `{PAIR}/s1/capture-x1` và `{PAIR}/s1/capture-x2`.

> Bạn là người chấm thị giác độc lập hai bản dựng của cùng một đề bài (x1, x2). Bạn không biết và không cần biết ai làm hay làm thế nào. Chỉ đọc trong `{PAIR}/s1/` (`capture-x1/`, `capture-x2/`, và `blind/` khi cần xem trang sống); không đọc nơi khác, không sửa tệp, không dùng mạng.
>
> Bạn PHẢI MỞ VÀ XEM ẢNH bằng công cụ đọc ảnh: ít nhất, với mỗi bản và mỗi bề rộng (390, 1280), ảnh cả trang của từng trạng thái, các khung hình lúc mở trang, các khung hình sau thao tác chính, và một số khung của video. Đọc `capture.json` chỉ để biết tệp nào có gì và chỗ nào có chuyển động; không chấm từ `capture.json` mà chưa xem ảnh. Mỗi điểm phải kèm tên tệp ảnh bạn đã xem.
>
> Chấm mỗi bản, mỗi mục một điểm nguyên 1–5, mỗi điểm một câu lý do nêu tên tệp ảnh: (a) thứ bậc và đọc nhanh · (b) nhất quán · (c) trạng thái (rỗng, lỗi, đang tải, chọn) · (d) chuyển động (có mục đích, không giật, không che nội dung; xem `tôn trọng giảm chuyển động` trong `capture.json`; không phạt một bản vì ít hoạt ảnh, chỉ xét việc nó có thiếu phản hồi ở chỗ cần như đang tải và thao tác ghi) · (e) lỗi hiển thị (cắt chữ, chồng lấp, tràn ngang, nhảy bố cục ở cả hai bề rộng). 1 = hỏng hoặc không có, 3 = dùng được nhưng vụng, 5 = rõ ràng, tinh.
>
> Báo cuối: một khối JSON `{"x1": {"a": n, "b": n, "c": n, "d": n, "e": n, "files": {"a": "...", ...}}, "x2": {...}}`, rồi tối đa 6 dòng nhận xét, gồm điều bạn không xem được (ví dụ độ mượt ở tần số quét thật).

## 7. Ghi chú đo

- Chi phí lấy từ transcript của từng agent bằng `cost.py` (giá niêm yết, ước tính), không gồm phiên chính điều phối và không gồm hai người chấm. Báo cáo ghi riêng chi phí dựng đầu, chi phí đổi giữa chừng và chi phí người chấm.
- `round2.py measure` cho E4 (dòng mã sản phẩm, tệp giả lập chưa cô lập) và E3 (dòng thêm/bớt của yêu cầu đổi).
- `probe.py` chạy cho từng bản dựng đầu như vòng 1.
- Ba cặp trên sản phẩm thật (D-875) dùng cùng cấu trúc nhưng lời giao khác (bản sao cách ly trong `xt-bench-real/`, cơ sở dữ liệu tổng hợp riêng). Lời giao đó được thêm vào một tệp riêng và chốt **trước cặp thật đầu tiên**; không cặp tổng hợp nào đã chạy bị ảnh hưởng. Cặp tổng hợp chạy trước (quy tắc ngân sách của D-877), nên có thể vòng 2 dừng ở trần 85 USD trước khi tới cặp thật; báo cáo khi đó ghi đúng các cặp đã chạy.
