# Đo đối chiếu lát dọc và Design-First (T-5720, T-5721, T-5723; D-869, D-874, D-875)

Ngày đo: **2026-12-17**. Dữ liệu thô: [`design-first-bench-results.json`](design-first-bench-results.json). Công cụ và lời giao nguyên văn: [`design-first-bench/`](design-first-bench/PROMPTS.md). Bộ đề: `tests/fixtures/design_first/` (hai đề holdout, commit `337e35d7`).

## 1. Kết luận

1. **Chưa có bằng chứng đủ để nói Design-First cho giao diện tốt hơn lát dọc.** Trên sáu cặp, điểm sử dụng trung bình là 45,2 (Design-First) so với 41,7 (lát dọc), chênh **+3,5 trên thang 50** (7 %). Design-First hơn ở 5 trong 6 cặp, nhưng hiệu từng cặp dao động từ −7 đến +13; kiểm định hoán vị hai phía cho p = 0,28 và kiểm định dấu hai phía cho p = 0,22. Bỏ lần lượt từng cặp thì hiệu trung bình nằm trong khoảng +1,6 đến +5,6, nên không cặp nào đơn lẻ đảo được dấu, nhưng cũng không đủ để loại trừ nhiễu.
2. **Chức năng không phân biệt hai phương pháp.** Cả 12 bản dựng đạt 5/5 tác vụ ở cả hai bề rộng, theo người chấm độc lập; chênh lệch nằm ở chi tiết trình bày (có ô tìm hay không, thứ tự danh sách, một lỗi CSS thật làm danh sách hiện hai lần ở 1280 px, thông báo lỗi). Người chấm ghi các chi tiết đó là do từng bản dựng tự quyết, không gắn với phương pháp.
3. **Design-First tốn thêm khoảng 43 % chi phí** theo ước tính (6,95 so với 4,87 USD cho sáu bản mỗi nhánh; 18,3 triệu so với 12,9 triệu token, phần lớn là đọc cache). Đây là ước tính theo bảng giá niêm yết, không phải tiền đã trả.
4. **Phép đo này không đo được lợi ích chính của Design-First**: cổng người duyệt trước khi làm backend (đổi hướng sớm, tránh làm lại backend). Không có người duyệt nào trong phép đo, nên một kết luận "không thấy lợi" ở đây không bác bỏ lợi ích đó.
5. **Thử trên hai sản phẩm thật (mục 8) cho cùng chiều, ở mức giai thoại:** Design-First cao hơn +8 (`xboss`) và +4 (`dhcb`), đắt hơn 49–71 %, thay đổi nhiều tệp hơn và để lại lớp giả lập prototype trong sản phẩm. Mỗi sản phẩm một cặp nên không dùng để kiểm định.
6. **Quyết cho T-5727 (đề xuất):** giữ `design_first` là tuỳ chọn, không đặt mặc định, và không đưa vào tài liệu câu khẳng định về hiệu quả. Lý do: số đối chiếu không đủ, chi phí cao hơn có số, lợi ích chính chưa đo.

## 2. Cách đo (tóm tắt; chi tiết ở PROMPTS.md)

- **Bốn đề, hai vai trò:** một đề tuning (`saas-support-tickets`) chỉ để thử giao thức (pilot); hai đề holdout (`saas-fleet-maintenance` ký hiệu `fleet`, `edu-assignment-feedback` ký hiệu `edu`) làm kết quả báo cáo. Mỗi đề holdout chạy **ba lần**, mỗi lần một cặp (lát dọc, Design-First) → sáu cặp, 12 bản dựng.
- **Cùng mọi thứ trừ phương pháp:** cùng agent `executor`, cùng đề, cùng dữ liệu mẫu, cùng bề rộng 390 và 1280 px, cùng quyền công cụ; ngăn xếp cố định Node 24 chỉ thư viện chuẩn. Hai lời giao chỉ khác đoạn "Phương pháp làm việc".
- **Chấm:** (a) máy đo tất định `probe.py` (tràn ngang, lỗi console, yêu cầu hỏng, cảnh báo `xt_design_lint`); (b) một agent chấm độc lập cho mỗi cặp, chỉ thấy hai bản sao đổi tên ngẫu nhiên `x1`/`x2`, làm năm tác vụ ở hai bề rộng, tự tính đáp án từ dữ liệu, chấm 5 mục sử dụng (a–e) mỗi mục 1–5 ở mỗi bề rộng → tổng tối đa 50.
- **Chi phí:** tính từ transcript của từng subagent, gộp theo `message.id`, giá theo bảng của khung (`model-tiers.json`, ngày 2026-12-11).

## 3. Kết quả

Điểm sử dụng (tối đa 50) và chi phí ước tính (USD) của bản dựng:

| Cặp | Đề | Lát dọc | Design-First | B − A | Chi phí A | Chi phí B |
|---|---|---:|---:|---:|---:|---:|
| `fleet-1` | bảo trì đội xe | 48 | 41 | −7 | 0,86 | 1,01 |
| `fleet-2` | bảo trì đội xe | 41 | 42 | +1 | 0,96 | 0,98 |
| `fleet-3` | bảo trì đội xe | 36 | 49 | +13 | 0,59 | 1,10 |
| `edu-1` | nộp bài, nhận xét | 42 | 44 | +2 | 0,64 | 1,22 |
| `edu-2` | nộp bài, nhận xét | 43 | 46 | +3 | 1,08 | 1,29 |
| `edu-3` | nộp bài, nhận xét | 40 | 49 | +9 | 0,74 | 1,35 |
| **Trung bình** | | **41,7** | **45,2** | **+3,5** | **0,81** | **1,16** |

- **Tác vụ:** 12/12 bản đạt 5/5 ở cả 390 và 1280 px.
- **Máy đo tất định:** cả 12 bản khởi động được, không tràn ngang, không lỗi console, không yêu cầu hỏng. Cảnh báo lint (chỉ cảnh báo): nhánh lát dọc 0/6, nhánh Design-First 2/6 (`DL-004`, `DL-008`); quá ít để kết luận.
- **Theo đề:** `fleet` hiệu trung bình +2,3, `edu` +4,7. Chỉ hai đề, nên không nói được điều gì về loại sản phẩm.

## 4. Chi tiêu

Ước tính theo bảng giá niêm yết, chỉ tính các lượt agent (không gồm phiên chính điều phối):

| Khoản | USD |
|---|---:|
| 12 bản dựng chính thức (6 lát dọc 4,87; 6 Design-First 6,95) | 11,82 |
| 6 lượt chấm của các cặp đã dùng | 4,53 |
| Lượt chấm bị vô hiệu (`fleet-2` lần đầu, bản sao mù lỗi) | 0,75 |
| Bản dựng bị dừng nhầm, chạy lại (`fleet-3` nhánh A) | 0,23 |
| Pilot trên đề tuning (hai bản dựng và một lượt chấm) | 2,89 |
| **Tổng** | **20,22** |

Trần D-869 là 100 USD cho lát 5; mức dùng là khoảng 20 %. Không có chi tiêu nào ngoài các lượt agent trong phiên này, không dịch vụ trả phí hay khoá nào ngoài tài khoản đang dùng.

## 5. Hạn chế

1. **Quy mô nhỏ.** Hai đề, ba lần lặp, một người chấm mỗi cặp; các lần lặp cùng đề không độc lập hoàn toàn. Không có hiệu chỉnh cho so sánh nhiều chiều. Khoảng tin cậy rộng hơn nhiều so với chênh trung bình.
2. **Không phải đường chạy của khung.** Ngăn xếp là Node thư viện chuẩn, không phải starter `web-api-ts` (cần `pnpm install` và Postgres, không có trong môi trường đo). Nhánh Design-First được mô tả bằng một đoạn lời giao, không dùng `design-first-prototype-workflow.md`, mẫu `DESIGN-BASELINE.md`, `xt_design_receipt.py` hay cổng `stage design-*`. Phép đo kiểm *ý tưởng* Design-First, không kiểm *đường của khung*.
3. **Một cấu hình mô hình.** Mọi bản dựng dùng cùng một agent cỡ trung; kết quả có thể khác với mô hình khác.
4. **Người chấm là mô hình**, cùng họ với người dựng; thang sử dụng 1–5 do tôi định, mang tính chủ quan; chưa có người thật chấm.
5. **Mù không hoàn hảo.** Mã nguồn và cấu trúc giao diện có thể lộ nhánh; người chấm `fleet-3` đã đọc `server.js` và `public/` của cả hai bản để chọn bộ chọn phần tử. Bản sao mù lọt tệp phụ của người dựng ở một số cặp đã được gỡ trước khi chấm (xem mục 6).
6. **Trần tác vụ.** 12/12 đạt 5/5 nên điểm phân biệt chỉ còn ở năm mục sử dụng.
7. **Đề hở, mỗi bản tự quyết khác nhau** (ví dụ cách tính hạn của xe sau khi hoàn thành hạng mục, có cho nộp lại trước khi chấm hay không, chu kỳ 90 ngày ở một bản). Người chấm được dặn không phạt cách hiểu hợp lý khác, nhưng điều này vẫn làm điểm nhiễu.
8. **Lỗi dữ liệu trong bộ đề `edu` holdout** (phát hiện qua cả sáu bản dựng): đề nói lớp 30 học sinh nhưng dữ liệu có 10; bốn bài nộp có `submitted_at` 2026-12-17, sau `reference_time` 2026-12-10. Hai nhánh thấy cùng dữ liệu nên phép so sánh không bị lệch, nhưng bộ đề cần sửa (xem mục 7).
9. **Chi phí là ước tính** và không gồm phiên chính điều phối.

## 6. Sự cố của chính phép đo

- Bản sao mù lần đầu chỉ chép `server.js`, `public/`, `sample-data.json`, `brief.md` nên làm rơi `lib/` của một bản dựng; người chấm `fleet-2` lần đầu chỉ chạy được prototype. Kết quả lần đó **bị vô hiệu**, công cụ sửa (chép cả cây trừ tệp lộ phương pháp, thử khởi động trước khi giao), cặp được chấm lại với nhãn ngẫu nhiên mới.
- Bản sao mù của `edu-1` lọt thư mục kiểm thử và tệp `.pid` của người dựng; gỡ và tạo lại trước khi chấm. Hai tệp phụ khác ở `fleet-2` và `edu-3` được gỡ thủ công.
- Một agent dựng ở pilot chạy `pkill -x -n node` (không có lệnh cấm vào lúc đó) và tự nhận là không cần thiết; không xác minh được có dừng nhầm tiến trình của dự án khác hay không (sau đó chỉ thấy tiến trình của chính pilot). Lời giao về sau cấm dừng tiến trình theo tên; các agent đều báo đã dừng đúng PID của mình (lời khai, chưa kiểm độc lập).
- Một bản dựng (`fleet-3` nhánh A) bị dừng sau khoảng một phút do bấm nhầm phím; chạy lại trong thư mục sạch, bản dở không được chấm.
- Cổng mặc định 4173 bị một tiến trình khác trên máy giữ; mọi bản dựng dùng cổng riêng.

## 7. Việc còn lại sau phép đo

- **T-5721 (thử trên ≥ 2 sản phẩm thật):** đã làm ở mục 8 trên hai sản phẩm do chủ chọn (`dhcb`, `xboss`), mỗi sản phẩm một cặp, ở bản sao cách ly; chỉ là thử ở mức giai thoại.
- Sửa dữ liệu mẫu của đề `edu` holdout (đúng 30 học sinh hoặc sửa đề; ngày nộp không sau thời điểm tham chiếu) và cập nhật băm trong `manifest.json`. Các lượt đo ở đây gắn với phiên bản đề ở commit `337e35d7`.
- Muốn một kết luận về hiệu quả: tăng số đề (có đủ sáu loại sản phẩm), số lần lặp, dùng người chấm thật cho một phần mẫu, và chạy nhánh Design-First bằng đúng đường của khung trên starter.

## 8. Thử trên hai sản phẩm thật (T-5721, D-875)

Chủ chọn `dhcb` (ứng dụng học tập React/Vite/Express/Postgres) và `xboss` (quản lý thi công, Next.js/Postgres). Mỗi sản phẩm một cặp: cùng một tính năng giao diện nhỏ, một bản theo lát dọc, một bản theo Design-First, cùng agent dựng, cùng đề, chấm mù bằng agent độc lập chỉ thấy hai địa chỉ đang chạy (không có mã nguồn). Dữ liệu thô: [`design-first-bench-real.json`](design-first-bench-real.json).

**An toàn:** chạy trên bản sao cách ly của commit đã theo dõi (không `.env`, không dữ liệu thật, thư mục làm việc riêng ở ổ `/home`), mỗi nhánh một cơ sở dữ liệu Postgres tổng hợp dùng một lần, chỉ nghe ở `127.0.0.1`; tài khoản demo do README công bố hoặc tự đăng ký `@example.com`. Kho gốc không bị sửa, không có commit, PR hay đẩy nào lên kho của họ. Tính năng chọn không liên quan tiền, xác thực, quyền hay dữ liệu cá nhân.

| Sản phẩm | Tính năng | Lát dọc | Design-First | B − A | Nhất quán A / B (phụ, tối đa 5) | Chi phí A | Chi phí B |
|---|---|---:|---:|---:|---|---:|---:|
| `xboss` | Việc khắc phục HSE (gom theo hạn, người phụ trách, đóng việc) | 40 | 48 | +8 | 4 / 5 | 1,60 | 2,73 |
| `dhcb` | Tổng kết sổ lỗi theo tuần (nguồn, tuần, lỗi lặp nhiều nhất) | 40 | 44 | +4 | 3 / 5 | 2,27 | 3,39 |

- **Chức năng:** cả bốn bản đạt 5/5 tác vụ ở 390 và 1280 px; số liệu và logic giống hệt nhau trong từng cặp. Tôi chạy lại `tsc` (xboss) và `npm run typecheck` (dhcb) trên cả bốn bản, exit 0.
- **Điểm:** Design-First hơn ở cả hai sản phẩm (+8 và +4, trung bình +6). Hai điểm dữ liệu không đủ để kiểm định gì; chỉ nhất quán về chiều với mục 3.
- **Chi phí:** Design-First đắt hơn 71 % (xboss) và 49 % (dhcb) ở bản dựng, cùng chiều với phép đo tổng hợp (+43 %). Tổng chi cho phần sản phẩm thật ước tính 12,24 USD (9,99 bản dựng, 2,24 chấm, 0,01 tra cứu); cả lát 5 khoảng 32,46 USD trên trần 100.
- **Dấu chân trên sản phẩm:** nhánh Design-First thay đổi nhiều hơn: `xboss` 8 tệp +1.416 dòng so với 7 tệp +912 (thêm một API mới và để lại lớp giả lập `_prototype/mock-api.ts` 255 dòng trong sản phẩm, chỉ bật khi có `?scenario=` và không ở production); `dhcb` 14 tệp +1.312/−36 so với 8 tệp +886/−4 (đụng sâu hơn vào trang Sổ lỗi, thêm một dòng cho allowlist test giao diện, sinh lại `FEATURE-MAP`, và để lại `_prototype/mockApi.ts`). Khi dùng trên sản phẩm thật cần quy tắc rõ về dọn hoặc cô lập lớp giả lập trước khi hợp nhất.
- **Giới hạn của nhánh dựng:** ở `dhcb`, nhánh Design-First chạm trần 120 lượt theo thông báo của hệ thống trước khi báo cáo; tôi cho chạy tiếp một lần chỉ để chốt và báo cáo (agent nói nó đã xong và chỉ xác nhận). Nhánh lát dọc xong trong giới hạn. Chi phí ở bảng đã gồm lượt chốt.
- **Điểm chấm nêu ra:** ở `xboss`, bản Design-First nổi bật hơn ở nhìn một lần, việc quá hạn và giữ khung trang khi API lỗi lúc tải (bản lát dọc mất cả thanh trên và menu); ở `dhcb`, bản Design-First đặt màn trong đúng nhánh điều hướng của Sổ lỗi và có hai cột ở 1280, bản lát dọc dùng đúng đường đề ghi nhưng nút quay lại và thanh bên không khớp nhánh Sổ lỗi. Người chấm ghi các khác biệt này là chi tiết trình bày, không phải khác biệt về chức năng.
- **Phát hiện về sản phẩm:** `dhcb` thiếu tuyến dev `/api/mistakes` ở `apps/dhcb/vite.config.ts`, nên ở môi trường dev Sổ lỗi hiện lặng lẽ chỉ dùng localStorage (cả hai bản dựng đều phải thêm một dòng để màn mới đọc được dữ liệu). Chưa báo cho chủ sản phẩm; kho gốc không đổi.
- **Không kiểm được:** vai trò chỉ xem ở `xboss` (các tài khoản demo đều đóng được việc), tiếng Anh ở `dhcb`, điều hướng bàn phím và trình đọc màn hình, `npm run build`, bộ test và e2e đầy đủ của hai sản phẩm, tương phản bằng công cụ, và khả năng hợp nhất thật vào kho của họ (không tạo PR).
- **Giới hạn của chính phép thử:** mỗi sản phẩm một cặp, một tính năng, một người chấm là mô hình; mù chỉ ở mức giao diện (tên đường dẫn và bố cục có thể lộ nhánh); đề do tôi viết nên có thể thiên về điều tôi hình dung; lượt đo cho thấy đường Design-First dùng phiên bản mô tả bằng lời giao, không phải đường của khung.

**Quyết định cho T-5721 (giữ, sửa hay lùi): giữ `design_first` là tuỳ chọn, không đổi mặc định.** Số đối chiếu trên sản phẩm thật cùng chiều với phép đo tổng hợp (điểm cao hơn, chi phí cao hơn, dấu chân lớn hơn) nhưng quá ít để nâng lên mặc định. Việc cần làm tiếp (không làm trong lát này): quy tắc dọn hoặc cô lập lớp giả lập prototype khi hợp nhất vào sản phẩm thật (đưa vào T-5722/T-5725), và báo lỗi tuyến dev của `dhcb` cho chủ sản phẩm.

## 9. Tái hiện

`design-first-bench/`: `probe.py` (máy đo), `blind.py` (bản sao mù), `cost.py` (chi phí từ transcript), `aggregate.py` (gộp ra JSON), `PROMPTS.md` (lời giao). Cần Node 24, Playwright cho Python và một Chromium tương thích; `probe.py` đọc đường tới tệp thực thi từ biến môi trường `XT_E2E_CHROMIUM`.
