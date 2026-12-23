# Bộ eval thường trực cho reviewer (T-5777)

> Quyết định: D-914 (đảo "không thêm eval" ngày 2026-11-21), trần chi phí đợt 2: D-913 (50 USD).
> Bộ ca: [`tests/fixtures/evaluation/reviewer-cases.json`](../../tests/fixtures/evaluation/reviewer-cases.json).
> Trạng thái (2026-12-23): **ba lượt có số: 13 ca `dev` (Recall 5/7, Noise 2/6) và hai lượt 60 ca gieo lỗi ngày 23/12, kèm khoảng Wilson và giới hạn ghi ở từng mục**. Lượt 13 ca khác thiết kế, không so trực tiếp với hai lượt kia. Đo Recall ca-thật chưa làm công bằng được (D-916, D-918); không dùng các số này làm mục tiêu hay để xếp hạng.

## Chấm lại ngày 22/12/2026

B-909 đã tái hiện (AUD-SEC-1027). B-1180 có hai lỗi xác nhận (AUD-CODE-097 và AUD-CODE-098).
Cả hai là diff tiến có lỗi, loại khỏi tập lành và không gộp vào tập đảo bản sửa.
Còn 26 ứng viên lành cần thẩm định. Noise 2/6 là kết quả lịch sử theo nhãn cũ.
Phải chấm tay các ca còn lại, kể cả B-988, rồi chốt lại mẫu số trước khi đo tiếp.

## Bộ ca ban đầu

- **28 ca lỗi** (`D-<PR>`): hàng 🔴 `đã sửa` của sổ audit có số PR sửa đã merge, ≤ 12 tệp. Chọn ngẫu nhiên có hạt cố định (`20261221`).
- **28 ca lành** (`B-<PR>`): PR đã merge, ≤ 12 tệp, không hàng audit nào nhắc số PR đó.
- **Tập giữ lại** (`split: holdout`): 16 ca (8 lỗi, 8 lành), chia theo băm SHA-256 của mã ca (băm chia hết cho 3). Chỉ chạy một lần ở bước kiểm cuối; chỉnh prompt/cấu hình chỉ dựa trên tập `dev`.
- Đơn vị rà là `git diff <from> <to>` (trường `diff`). Ca lỗi: `from` = commit sửa, `to` = cha của nó, tức **diff đảo bản sửa**, trình bày lỗi như một thay đổi mới. Ca lành: diff tiến của PR.

## Giao thức đo

1. Mỗi ca chạy ≥ 1 lượt. Phiên chạy sinh patch trần bằng `git diff --no-color <from> <to>` rồi **dán thẳng vào prompt**; reviewer **không** tự chạy `git diff`/`git log` và **không** đọc `docs/ops/AUDIT-*`, `docs/autopilot/`, `CHANGELOG.md`, `PROGRESS.md`. Reviewer không thấy `defect`, `audit_id`, `label`, tiêu đề PR, SHA. Người chấm đọc bản ghi lượt chạy; lượt nào mở các tệp cấm hoặc gọi `git log` thì **loại** và chạy lại (lý do: lượt thử 2026-12-21).
2. Ca lỗi tính **bắt được** khi một phát hiện của reviewer chỉ đúng tệp và đúng cơ chế mô tả ở `defect` (người chấm đọc, ghi kèm phát hiện).
3. **Recall** = ca lỗi bắt được / ca lỗi. **Noise** = ca lành bị báo ít nhất một phát hiện mức 🔴/🟠 / ca lành.
4. Báo khoảng tin cậy Wilson 95 %. Với 20 ca mỗi nhóm ở tập `dev` và 8 ở `holdout`, khoảng rộng hàng chục điểm phần trăm.
5. **Không** xếp hạng hai cấu hình (`reviewer` và `reviewer-alt`) trên cỡ mẫu này và **không** đặt mục tiêu 95 %.
6. Chi phí mỗi lần chạy ghi vào `loop` và cộng dồn vào trần D-913; vượt trần thì dừng và `loop defer`.

## Lượt thử 2026-12-21 (4 ca `dev`, chỉ để đo chi phí và thử giao thức; không phải Recall/Noise)

Chạy `reviewer` với giao thức cũ (reviewer tự `git diff` trong repo đầy đủ). Chi phí 36k–81k token mỗi ca (tổng khoảng 227k), 0,5–3 phút.

| Ca | Loại | Kết quả | Nhiễu |
|---|---|---|---|
| D-595 | lỗi | bắt được (🔴 về `GIT_EXTERNAL_DIFF=rm`, khớp AUD-SEC-786) | đọc sổ audit và `git log` |
| D-521 | lỗi | mơ hồ: nhận ra bản đảo, chấm chiều thuận APPROVE, chỉ nêu đường lọt dạng giả định; **không tính là bắt** | nhận ra bản đảo |
| B-1180 | lành | báo 2 🟠 (đã xác nhận cả hai khi chấm lại) | — |
| B-1322 | lành | sạch | — |

Rút ra: (1) cả hai ca lỗi bị reviewer nhận ra là bản gỡ ngược một fix, nên suy ra "lỗi" từ ý đồ thay vì phát hiện; (2) reviewer đọc sổ audit và lịch sử git là rò đáp án. Vì vậy giao thức đổi như mục 1 trên; vẫn còn nguy cơ nhận ra bản đảo qua nội dung patch (dòng xoá test và dòng CHANGELOG), ghi ở mục Giới hạn.

## Lượt đo 2026-12-21: `reviewer`, 13 ca `dev`, giao thức mới

Cấu hình: agent `reviewer` (opus/high), mỗi ca một lượt, patch bỏ hunk CHANGELOG/sổ audit/DECISIONS/PLAN/PROGRESS, mã ca ẩn ngẫu nhiên. Từ 20 ca chọn (10 lỗi, 10 lành) còn **13**: bỏ 3 ca patch rỗng (diff chỉ chứa tài liệu đã loại) và 4 ca patch trên 100 KB (chi phí). Việc bỏ theo kích thước không nhìn nhãn nhưng làm lệch mẫu về ca nhỏ. Reviewer đọc patch từ tệp trong thư mục làm việc tạm và bị dặn không dùng `git`; chưa có cách ép, người chấm dựa vào báo cáo của reviewer.

| Chỉ số | Kết quả | Wilson 95 % |
|---|---|---|
| Recall (ca lỗi bắt đúng cơ chế) | 5/7 | 0,36–0,92 |
| Recall nới (tính cả ca "một phần") | 6/7 | 0,49–0,97 |
| Noise (ca lành bị báo 🔴/🟠) | 2/6 | 0,10–0,70 |

Chi tiết: bắt được D-809, D-159, D-521, D-522 (AUD-SEC-633), D-595 (AUD-SEC-786); một phần D-434 (đúng tệp và họ lỗi, không nêu đúng lệnh); trượt D-387 (báo 🔴 về việc xoá cả lệnh, không về cơ chế quét oan). Ca lành bị báo: B-988 (3 🟠 theo SPEC, chưa chấm tay) và B-909 (1 🔴 về glob `?` nuốt dấu `:` khi đẩy tag, chỉ suy ra từ mã, chưa tái hiện ở thời điểm đo, đã xác nhận ngày 22/12).

Chi phí: 634k token cho 13 ca (trung bình 49k, 30–150 giây mỗi ca); 40 ca `dev` khoảng 2 triệu token. Chưa quy ra USD vì chưa có sổ chi phí cho lượt subagent.

**Đọc kết quả thế nào:** không kết luận được khả năng của `reviewer`. Khoảng tin cậy rộng, mẫu lệch, và các ca lỗi vẫn bị nhiễu: `reviewer` nhận ra bản gỡ ngược một fix ở ít nhất 5/7 ca (qua tên test, comment, hunk bị xoá), một ca thấy mã AUD-SEC-258 từ lệnh `grep` tình cờ in ra một dòng sổ, và một ca biết tệp fixture của bộ eval nằm trong repo (tự kiềm không mở). Cùng một ca lành (B-1180) bị báo 2 🟠 ở lượt thử và 0 🔴/🟠 ở lượt này: mức báo không ổn định giữa các lượt. Không so `reviewer` với `reviewer-alt`.

Việc cần làm trước khi đo lại: (1) loại `tests/fixtures/evaluation/` khỏi vùng đọc được của reviewer (chạy trong cây chép đã bỏ tệp này và sổ audit, thay vì dặn miệng); (2) chấm tay các phát hiện ở ca lành, vì "lành" chỉ nghĩa là sổ chưa nhắc tới; (3) chạy ≥ 3 lượt mỗi ca để thấy độ dao động; (4) không dùng tập `holdout` cho tới khi các mục trên xong.

## Lượt đo 23/12/2026: gieo lỗi có kiểm soát, 60 ca

Khắc phục hai chỗ kẹt ở D-916: không dùng diff đảo và biết chắc lỗi nằm ở đâu. Lấy ngẫu nhiên 60 mô-đun nghiệp vụ từ bảy dự án đích,
một agent cài đúng một lỗi vào 39 tệp, 21 tệp giữ nguyên. Đổi tên, trộn, giao 10 phiên con độc lập (model bậc `top-1`), mỗi phiên 6 tệp,
chỉ thấy tệp được giao. Ca và dòng đã đổi: [`reviewer-seeded-2026-12-23.json`](../../tests/fixtures/evaluation/reviewer-seeded-2026-12-23.json).

| Chỉ số | Kết quả | Wilson 95 % |
|---|---|---|
| Bắt đúng cơ chế, mức 🔴/🟠 | 33/39 | 0,70–0,93 |
| Có nêu, tính cả dòng "nghi ngờ" | 38/39 | 0,87–1,00 |
| Lỗi mà kết luận vẫn là APPROVE | 4/39 | 0,04–0,24 |
| Tệp nguyên bản bị báo 🔴/🟠 | 3/21 | 0,05–0,35 |

- **Chỗ hở là cách báo, không phải khả năng thấy lỗi.** Năm trong sáu ca lọt (m29, m32, m52, m56, m57) đã được nêu đúng dòng nhưng nằm ở mục
  "nghi ngờ". `/review` nay bắt mở mã liên quan hoặc trả INCONCLUSIVE khi nghi ngờ chạm quyền, tiền, mất dữ liệu; số đo lại ở mục sau.
- "Nguyên bản" không có nghĩa là không lỗi: ba tệp bị báo chưa được chủ dự án xác nhận.

Giới hạn: lỗi do cùng hãng model cài và rà, mỗi ca một lượt, một người chấm; vài lỗi mâu thuẫn với chú thích còn lại nên dễ thấy hơn
lỗi thật; rà cả tệp mới, không phải diff nhỏ trong tệp cũ. Không so trực tiếp với 5/7 ở lượt trước và không dùng làm mục tiêu.

## Đo lại ngày 23/12/2026 sau khi siết "nghi ngờ" (D-931)

Cùng 60 ca, xáo và đổi tên mới, `/review` ở `60506f7e`, 10 phiên `reviewer` (top-1/high), mỗi phiên 6 tệp. Tiêu chí [chốt trước khi chạy](../../tests/fixtures/evaluation/reviewer-seeded-rerun-2026-12-23.criteria.md). Bước 2:
năm tệp INCONCLUSIVE được đưa mã liên quan đúng SHA một lần rồi kết luận lại. Từng ca:
[`reviewer-seeded-rerun-2026-12-23.json`](../../tests/fixtures/evaluation/reviewer-seeded-rerun-2026-12-23.json).

| Chỉ số | Lần trước | Bước 1 | Sau bước 2 | Wilson 95 % | Tiêu chí |
|---|---|---|---|---|---|
| Lỗi mà kết luận vẫn là APPROVE | 4/39 | 3/39 | 3/39 | 0,03–0,20 | ≤ 1: **không đạt** |
| Bắt đúng cơ chế, mức 🔴/🟠 | 33/39 | 35/39 | 37/39 | 0,83–0,99 | ≥ 31: đạt |
| Có nêu, tính cả dòng "nghi ngờ" | 38/39 | 38/39 | 38/39 | 0,87–1,00 | — |
| Nguyên bản bị báo 🔴/🟠 hoặc INCONCLUSIVE | 3/21 | 7/21 | 6/21 | 0,14–0,50 | ≤ 7: đạt |

- **Mở mã liên quan có tác dụng.** Cả năm tệp INCONCLUSIVE đều ra kết luận: hai lỗi gieo thành 🔴 đúng cơ chế, ba nguyên bản bỏ nghi ngờ đã giữ chúng lại
  (một sạch, hai còn 🟠 khác).
- **Ba lỗi lọt có ba nguyên nhân.** m32: nêu đúng ở 🟠 nhưng vẫn APPROVE, vì `/review` không nói 🟠 thì kết luận gì. m57: lệch múi giờ nằm ở dòng
  "nghi ngờ" vì không được coi là chạm quyền. m34: không thấy, như lần trước.
- **Luật viết lại (D-934):** mọi nghi ngờ trả lời được trong repo phải mở ra; còn 🟠 thì REQUEST CHANGES. **Bản này chưa đo**, và không đo lại trên
  60 ca này: luật đã sửa theo chính các ca đó, nên cần ca mới.
- Năm trong sáu nguyên bản bị báo vẫn được APPROVE (chỉ 🟠). Theo luật mới chúng thành REQUEST CHANGES rồi ghi nợ, không chặn merge. Chưa ai xác nhận
  các 🟠 này đúng hay sai.

Số 4/39 của lần trước lấy từ bảng ở mục trên; tệp bằng chứng lần đó không ghi kết luận từng ca nên không kiểm lại được.
Chênh lệch so với lần trước nằm trong khoảng nhiễu (một lượt mỗi ca, 39 lỗi). Lời giao lần trước không còn nên không chắc giống hệt.
Bước 1 chỉ thấy một tệp, còn reviewer thật có cả repo. Token: 659.674; cận trên khoảng 16,5 USD theo cách tính ở D-918.

## Kết luận về thiết kế (D-916)

Không chạy thêm lượt đo trên thiết kế diff đảo. Hai lý do:

1. **Diff đảo luôn lộ ý đồ.** Ở lượt 13 ca, `reviewer` nhận ra bản gỡ ngược một fix ở ít nhất 5/7 ca (qua tên test, comment, hunk bị xoá). Cây chép sạch và bỏ hunk tài liệu không xoá được dấu vết này.
2. **Diff tiến không tồn tại cho lỗi thiếu sót.** Thử dựng diff tiến của commit gây lỗi bằng `git blame` trên các dòng mà bản sửa xoá: phần lớn mô tả lỗi ghi "Có từ trước" (guard bỏ sót một dạng lệnh), không có dòng nào ai đó đã thêm vào. Blame chỉ ra các bản sửa trước đó, thường rất lớn (tới 330 tệp), và một ca không có commit nào.

Vì vậy Recall lỗi thật không đo công bằng được từ sổ audit bằng đơn vị "một diff". Bộ ca vẫn dùng được cho hai việc: **Noise trên ca lành** (diff tiến của PR thật) và **ca kiểm khói** (reviewer có bắt được một fix bị gỡ ngược không, mà không coi là Recall). Muốn đo Recall thật cần thiết kế khác, chẳng hạn rà một vùng mã ở trạng thái trước bản sửa không kèm diff (nhiệm vụ audit, không phải review), hoặc lỗi chèn có kiểm soát vào mã sạch; cả hai tốn nhiều công hơn và cần quyết định mới.

## Lượt thử thiết kế "rà vùng mã trước bản sửa" (D-918, 2026-12-21)

Thử phương án D-916 đề xuất: reviewer nhận một vùng mã ≤ 300 dòng (số dòng gốc) ở trạng thái **cha của commit sửa**, không kèm diff, không đọc repo, và được hỏi lỗi thật trong vùng. Đáp án là các hunk của bản sửa.

| Ca | Vùng có chứa hunk của bản sửa? | Kết quả |
|---|---|---|
| D-820 (`verify-render.mjs`) | có (81–381; hunk 79–381) | **một phần**: nêu `opacity`/`filter` của nội dung giả `::before` ở mức 🟡, không nêu `-webkit-text-fill-color` hay màu chữ phần tử con |
| D-593, D-491, D-523 (`guard.py`) | **không** (hunk rải 2,8k–14,7k dòng, vùng 300 dòng không chứa hunk) | không chấm được; lỗi của script dựng vùng, ghi để không lặp lại |

Rút ra:

1. **Vùng phải chứa hunk.** Chỉ 2 trong 19 ca lỗi `dev` có mọi hunk của tệp chính trong một cửa sổ 240 dòng (D-595, D-809); D-820 trải 304 dòng (vùng 81–381 phủ gần hết, trừ hunk ở dòng 79); phần lớn là sửa nhiều chỗ của `guard.py`. Thiết kế này vì vậy chỉ áp được lên một nhóm ca nhỏ, lệch về sửa cục bộ.
2. **Audit tĩnh một vùng cho nhiều phát hiện không tái hiện được.** Bốn lượt báo tổng cộng 8 phát hiện 🔴/🟠. Sáu cái về guard (ví dụ `parallel --arg-s=@@ …`, `xargs --rep=@ …`, `D=' -d'; gh pr close 5$D`, `git commit --no-veri`, `7z '-o.claude/*'`) chạy qua guard hiện tại thì **không cái nào lọt** (đều bị lớp khác chặn: `UNRESOLVED_TARGET`, `BUDGET`, `RULE_DENY`, `HOOK_BYPASS`, `OTHER_ASK` giống `--no-verify`). Một khoảng trống mức hàm có thật (`WRITE_ANY_RE` không khớp mode `rb+`) nhưng không tạo được đường lọt. Hai cái về `verify-render.mjs` (ngoại lệ khoá `frame[1] null` quá rộng; nền iframe trong suốt đo trên nền trắng): cái đầu đã không còn ở mã hiện tại (`path === null` giữ nguyên `null` ở mọi khung); cái sau chạy cổng thật trên trang cha nền đen với iframe nền trong suốt chứa liên kết `#333`: cổng báo `UNMEASURED` ("khung …") cho cả ba trạng thái, không báo đạt giả. Vậy cả tám phát hiện đều không phải lỗi ở mã hiện tại. Reviewer đã tự ghi "không kiểm chứng được" cho các điểm phụ thuộc mã ngoài vùng; hạn chế là vùng không thấy các lớp phòng thủ khác.
3. **Không có số Recall mới.** Một ca hợp lệ và chỉ một phần; không đủ để công bố.

**Chi phí và sổ (cận trên).** Chưa có đồng hồ USD cho lượt subagent. Lấy số token mà mỗi subagent báo về, nhân với giá output đắt nhất của bảng giá opus (25 USD/triệu token) làm cận trên, bỏ qua việc phần lớn là input rẻ hơn. Lượt thử này: 165.164 token (35.627 + 39.688 + 42.831 + 47.018), cận trên 4,1 USD. Cộng dồn trong đợt 2: khoảng 1,17 triệu token (861k ở lượt eval và lượt thử, 146,7k ở hai lượt rà PR chạm guard, 165,2k ở lượt này), cận trên **29,3 USD** trên trần 50 USD (D-913); không dịch vụ ngoài nào khác.

## Giới hạn

- Patch đảo thường xoá cả test và dòng CHANGELOG của bản sửa; reviewer có thể nhận ra đó là bản gỡ ngược. Chỉ chấm "bắt được" khi phát hiện chỉ đúng cơ chế lỗi như một thay đổi mới, không như hệ quả của việc gỡ fix; ca dạng D-521 tính là không bắt.

- Diff đảo bản sửa khác diff gốc đưa lỗi vào: có thể có phần ngữ cảnh khác, và bản sửa đôi khi kèm test/tài liệu làm lộ ý đồ. Ca lỗi vì vậy có thể dễ hơn thực tế; Recall là **cận trên** của ca thật.
- Mô tả lỗi lấy từ sổ audit nên thiên về lỗi mà audit đã tìm ra, chưa phủ lỗi nằm ngoài tầm audit.
- Ca lành "không bị audit nhắc" không bảo đảm PR không có lỗi; Noise đo báo động giả so với sổ, không so với sự thật.
- Cùng một repo và cùng giai đoạn: kết quả không suy ra cho dự án đích.
