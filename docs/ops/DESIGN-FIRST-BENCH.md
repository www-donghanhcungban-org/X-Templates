# Đo đối chiếu lát dọc và Design-First (T-5720, T-5721, T-5723; D-869, D-874, D-875)

Ngày đo: **2026-12-17**. Dữ liệu thô: [`design-first-bench-results.json`](design-first-bench-results.json). Công cụ và lời giao nguyên văn: [`design-first-bench/`](design-first-bench/PROMPTS.md). Bộ đề: `tests/fixtures/design_first/` (hai đề holdout, commit `337e35d7`).

## 1. Kết luận

1. **Chưa có bằng chứng đủ để nói Design-First cho giao diện tốt hơn lát dọc.** Trên sáu cặp, điểm sử dụng trung bình là 45,2 (Design-First) so với 41,7 (lát dọc), chênh **+3,5 trên thang 50** (7 %). Design-First hơn ở 5 trong 6 cặp, nhưng hiệu từng cặp dao động từ −7 đến +13; kiểm định hoán vị hai phía cho p = 0,28 và kiểm định dấu hai phía cho p = 0,22. Bỏ lần lượt từng cặp thì hiệu trung bình nằm trong khoảng +1,6 đến +5,6, nên không cặp nào đơn lẻ đảo được dấu, nhưng cũng không đủ để loại trừ nhiễu.
2. **Chức năng không phân biệt hai phương pháp.** Cả 12 bản dựng đạt 5/5 tác vụ ở cả hai bề rộng, theo người chấm độc lập; chênh lệch nằm ở chi tiết trình bày (có ô tìm hay không, thứ tự danh sách, một lỗi CSS thật làm danh sách hiện hai lần ở 1280 px, thông báo lỗi). Người chấm ghi các chi tiết đó là do từng bản dựng tự quyết, không gắn với phương pháp.
3. **Design-First tốn thêm khoảng 43 % chi phí** theo ước tính (6,95 so với 4,87 USD cho sáu bản mỗi nhánh; 18,3 triệu so với 12,9 triệu token, phần lớn là đọc cache). Đây là ước tính theo bảng giá niêm yết, không phải tiền đã trả.
4. **Phép đo này không đo được lợi ích chính của Design-First**: cổng người duyệt trước khi làm backend (đổi hướng sớm, tránh làm lại backend). Không có người duyệt nào trong phép đo, nên một kết luận "không thấy lợi" ở đây không bác bỏ lợi ích đó.
5. **Thử trên hai sản phẩm thật (mục 8) cho cùng chiều, ở mức giai thoại:** Design-First cao hơn +8 (`xboss`) và +4 (`dhcb`), đắt hơn 49–71 %, thay đổi nhiều tệp hơn và để lại lớp giả lập prototype trong sản phẩm. Mỗi sản phẩm một cặp nên không dùng để kiểm định.
6. **Quyết cho T-5727 (đề xuất của vòng 1, đã bị D-876 thay):** giữ `design_first` là tuỳ chọn, không đặt mặc định, và không đưa vào tài liệu câu khẳng định về hiệu quả. Lý do: số đối chiếu không đủ, chi phí cao hơn có số, lợi ích chính chưa đo. Chủ khung đã quyết đặt làm mặc định (D-876); kết quả vòng 2 ở mục 10 và đề xuất lùi ở D-880 đến sau đó.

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

## 10. Vòng 2 — nhánh B′ dùng phương pháp của khung sau khi nâng năng lực (T-5738, T-5739; D-876…D-880)

Ngày đo: **2026-12-17…18**, trên `main` ở `90511743`. Tiêu chí, ngưỡng và điều kiện lùi đã chốt trước ở [`DESIGN-FIRST-PREREG.md`](DESIGN-FIRST-PREREG.md); lời giao nguyên văn ở [`PROMPTS-ROUND2.md`](design-first-bench/PROMPTS-ROUND2.md); dữ liệu thô từng cặp ở [`design-first-bench-round2.json`](design-first-bench-round2.json); số tính bằng `python3 -I docs/ops/design-first-bench/round2_report.py docs/ops/design-first-bench-round2.json`.

**Kết luận: chưa chứng minh. Claim "hiệu quả" cần E1 và E6 và (E2 hoặc E3) và E4 và E5; vòng 2 đạt E4, E5, E6 và trượt E1, E2, E3.** Điều kiện lùi "chi phí xây > 1,5 lần" bị chạm.

Nhánh A là lát dọc; nhánh B′ dùng phương pháp, bộ prototype-kit, chế độ gọn §10 và cổng duyệt `không` (D-870) của khung, nhưng **chưa phải đường của khung theo chữ** (hạn chế 6 bên dưới: lời giao thêm hai chỉ dẫn). Sáu cặp tổng hợp: hai đề holdout mới (`saas-warehouse-returns` ký hiệu `wh`, `edu-class-attendance` ký hiệu `ed`) × ba lần, mỗi cặp có một yêu cầu đổi giữa chừng. Chấm mù độc lập, chức năng/sử dụng và thị giác (ảnh chụp, khung hình) do hai agent khác nhau, nhãn chỉ mở sau khi cả hai điểm đã lưu.

| Cặp | Sử dụng A / B′ (50) | Thị giác A / B′ (25) | Chi phí xây A / B′ (USD) | Chi phí đổi A / B′ | Dòng mã đầu A / B′ |
|---|---:|---:|---:|---:|---:|
| wh-1 | 47 / 43 | 19 / 20 | 0,52 / 1,03 | 0,54 / 0,82 | 571 / 638 |
| wh-2 | 47 / 40 | 17 / 18 | 0,49 / 0,90 | 0,52 / 0,76 | 593 / 571 |
| wh-3 | 39 / 45 | 19 / 16 | 0,51 / 1,33 | 0,55 / 0,99 | 493 / 509 |
| ed-1 | 44 / 47 | 17 / 23 | 0,77 / 1,63 | 1,07 / 1,62 | 836 / 954 |
| ed-2 | 44 / 46 | 17 / 21 | 0,84 / 1,32 | 1,16 / 1,40 | 784 / 759 |
| ed-3 | 40 / 44 | 20 / 19 | 0,83 / 1,30 | 0,79 / 1,36 | 711 / 691 |

| Tiêu chí | Ngưỡng | Số đo | Kết quả |
|---|---|---|---|
| E1 sử dụng | B′−A ≥ +2/50 và B′ ≥ A ở ≥ 2/3 số cặp | trung bình **+0,67**, B′ ≥ A ở 4/6; p = 0,81 (hoán vị hai phía) | **không đạt** |
| E2 chi phí xây | B′/A ≤ 1,25 | **1,95** (trung bình tỷ lệ) và 1,90 (tỷ lệ tổng), xấu nhất 2,61 | **không đạt** |
| E3 chi phí đổi | B′/A ≤ 0,75 | **1,54** và 1,50, xấu nhất 1,80 | **không đạt** |
| E4 dấu chân | dòng sản phẩm ≤ 1,15 lần, 0 tệp giả lập chưa cách ly | 1,03 (bản đầu), 1,02 (bản cuối); 0 tệp | đạt |
| E5 chức năng | mọi bản dựng đạt mọi tác vụ ở hai bề rộng | 12/12 bản đạt, 3/3 điểm đổi, không hồi quy | đạt (đề chỉ có 4 tác vụ, xem dưới) |
| E6 thị giác | B′−A ≥ +1 và B′ ≥ A ở ≥ 2/3 số cặp | trung bình **+1,33**, B′ ≥ A ở 4/6; p = 0,41 | đạt, nhưng không có ý nghĩa thống kê |

**Đọc kết quả.** Về chất lượng, B′ không kém lát dọc (sử dụng +0,67, thị giác +1,33), nhưng mức chênh nhỏ so với dao động giữa các cặp (hiệu từng cặp từ −7 đến +6 ở sử dụng) nên không loại trừ được nhiễu; E6 qua ngưỡng điểm trung bình mà p = 0,41. Về chi phí, nhánh B′ đắt gần gấp đôi ở bản dựng và ~1,5 lần ở lượt đổi: mọi cặp đều đắt hơn, không có cặp nào ngoại lệ. Lập luận "đắt hơn lúc dựng nhưng rẻ hơn lúc đổi" (E3) **bị bác** trên mẫu này: lượt đổi cũng đắt hơn ở cả sáu cặp. Đây là kết quả đo, không phải kết luận rằng đường này không bao giờ có lợi: lợi ích chính (cổng người duyệt trước backend) vẫn chưa đo (mục 1.4).

**Số liệu không đo được hoặc chưa tin được:**
- Điểm thị giác chấm từ ảnh chụp và khung hình, không phải video; chưa dựng được trạng thái rỗng và phản hồi sau khi ghi ở vài cặp; độ mượt và đường cong chuyển động không đánh giá được. Chấm bằng agent, chưa có người thật.
- E5 trong tiêu chí ghi "5/5 tác vụ", lời giao đã chốt ghi "năm tác vụ", mà cả hai đề vòng 2 chỉ có **4 tác vụ chấm được**. Cả hai nhánh nhận cùng lời giao; tôi đọc E5 là "mọi tác vụ của đề (4/4)" (D-879).
- Chi phí là ước tính theo giá niêm yết từ transcript, không phải tiền đã trả.

**Việc không làm đúng như đã chốt hoặc có lỗi công cụ (ghi nguyên văn, không xoá):**
1. Ba cặp trên sản phẩm thật **không chạy** (D-880): đề của chúng chưa chốt trước lúc thấy số tổng hợp nên chỉ có giá trị thăm dò (D-879), và ba cặp thêm không thể đưa tỷ lệ xây từ 1,95 xuống ≤ 1,25. Mẫu thực tế là 6 cặp, không phải 9.
2. Bản mù từng **lộ** thông tin nhánh trước khi người chấm nào thấy: thư mục `docs/`, tệp `DESIGN-BRIEF.md` và `evidence/` (wh-2), các tệp kiểm tra ở gốc của nhánh A và thư mục `e2e/` của B′ (ed-2, ed-3). Đã sửa công cụ (`blind.py` chỉ giữ danh sách gốc được phép) và dựng lại bản mù trước lúc chấm. Dấu vết còn lại ở B′: `package.json` có script `prototype`, `lib/` và `src/` cần để chạy.
3. **Quy tắc đếm dòng E4 đổi giữa vòng** (tệp kiểm tra ở gốc từng bị đếm vào mã sản phẩm của nhánh A); số của wh-1…wh-3 đã đo lại bằng công cụ cuối cùng và chênh nhau không đổi chiều kết luận. Số cũ bị thay thế (D-879).
4. Thư mục của người chấm wh-1 từng chứa ánh xạ nhãn và ảnh chụp bản dựng; người chấm chỉ được dặn đọc `capture-x*/` và `blind/`. Từ wh-2 các tệp đó đặt trong thư mục `private/`.
5. Người chấm chức năng wh-3 tự khai đã đọc `server.js`, `app.js` và chênh lệch s1→s2 để lấy bộ chọn phần tử.
6. Nhánh B′ của ed-1 dùng chế độ gọn dù có 6 API, vượt ngân sách khai ~7 % ở lượt đổi; nhánh B′ của wh-2 vượt ngân sách của đề (~1490 dòng gồm cả kiểm thử và tài liệu); nhánh B′ của ed-2 gõ lệnh `kill` với một PID không phải của nó (không thấy hại). Lời giao B′ bảo dùng chế độ gọn "vì đề này nhỏ" trong khi đề là sản phẩm mới mà §10 của phương pháp dành cho việc nhỏ trên sản phẩm đã có: nhánh B′ vì vậy chưa phải đường của khung theo chữ. Chỉ dẫn lệch thứ hai của lời giao B′ là "thay người duyệt, tự xem prototype": đúng với điều phương pháp §2 bước 7 quy định cho dự án khai `không`, nhưng khung chỉ nêu điều đó ở bản sửa sau vòng 2, nên lúc đo nó là chỉ dẫn thêm.
7. Bản rà độc lập T-5726 (`reviewer-alt`, opus xhigh) tìm thấy 1 🔴 và 10 🟠; 🔴 (dòng `Duyệt thiết kế: khách` ở skill, phương pháp, SPEC) và lệnh Kiểm của `UX-DS-026` đã sửa ở #1288; các lỗi của `prototype-kit/mock-edge.js` (mã 204, đầu vào `Request`/`URL`) bị **khoá đến hết vòng 2** vì bộ giả lập là một phần của phương pháp được đo, đã sửa ở PR ngay sau vòng 2 (không áp ngược lên các bản dựng đã đo). Máy dò giả lập của E4 cũng được mở rộng ở PR đó và chạy lại trên 12 bản dựng cuối: cùng kết quả, 0 tệp chưa cô lập. Bản rà delta sau đó (`reviewer-alt`, REQUEST CHANGES) tìm thêm 1 🔴 (skill và phương pháp vẫn bảo mọi dự án chạy `stage design-submit`, làm dòng khai `không` dính thành `khách`) và 4 🟠; đã sửa ở PR kế, kèm ba hạn chế 8–10 dưới đây mà bản rà nêu là báo cáo bỏ sót.
8. **Máy đo tất định `probe.py` chỉ chạy ở một cặp (wh-1)**, trái lời giao đã chốt ("chạy cho từng bản dựng đầu như vòng 1"). Hệ quả: ở ed-3 người chấm ghi `scroll_h = true` cho cả hai bản trong khi nói rõ không bản nào cuộn ngang, và tôi đọc ngược nghĩa trường đó; phép đo tràn ngang tất định lẽ ra cho kết quả này. E5 "12/12" vì vậy dựa một phần vào lời người chấm chứ không phải máy đo.
9. **Phiên chính từng đọc lại kết quả của người chấm** ở ba nhóm chỗ: dòng KHÔNG ĐẠT của wh-1 do bộ đếm của người chấm đọc nhầm (tôi chấm lại ĐẠT sau khi kiểm riêng), trường `scroll_h` của ed-3 (mục 8), và các lần giả lập trạng thái rỗng của người chấm làm hiện thừa trường tổng ở ed-1 và ed-3 (tôi coi không phải lỗi bản dựng; ở ed-2 người chấm tự sửa mock và kiểm lại). Mọi chỗ đã ghi trong `notes` của từng cặp ở tệp dữ liệu thô.
10. **Sáu cặp là hai đề × ba lần, không độc lập hoàn toàn**: kiểm định hoán vị coi chúng là sáu mẫu độc lập nên p có thể quá lạc quan. Nhánh B′ cũng dùng 5–7 tệp so với 4 tệp của lát dọc ở mọi cặp dù số dòng mã tương đương (×1,03).

**Chi:** vòng 2 khoảng **38,9 USD** ước tính (11,47 bản dựng, 11,58 lượt đổi, 10,21 chấm, 5,64 rà độc lập), cộng ~33 ở lát 5 là ~72 USD trên trần 85 (D-877).

**Quyết định (D-880):** đề xuất đưa `design_first` về tuỳ chọn vì điều kiện lùi chi phí bị chạm; **chủ quyết định**, và mặc định hiện hành (D-876, ADR-0169) giữ nguyên đến khi chủ quyết. Câu 6 của mục 1 ("giữ tuỳ chọn") là đề xuất của vòng 1, đã bị D-876 thay; vòng 2 không đảo ngược hướng của đề xuất đó.
