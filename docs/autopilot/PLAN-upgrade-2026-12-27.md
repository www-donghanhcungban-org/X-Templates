# X-Templates | Kế hoạch nâng cấp 30 ngày

**28/12/2026 – 26/01/2027** · Bản đề xuất ngày 27/12/2026 · Mốc tham chiếu [29f38148](https://github.com/www-donghanhcungban-org/X-Templates/tree/29f38148) · Bản phát hành hiện có v3.52.0

## 1. Quyết định đề xuất

Tiếp tục trên dòng 3.x. Ưu tiên đưa bản sửa đã có trên main tới dự án đích, đo chi phí thật sự quy được cho từng việc và kiểm soát phạm vi Agent được phép tác động. Chỉ xét 4.0 nếu có thay đổi phá tương thích kèm đường chuyển đổi. Chưa ấn định số phiên bản hay ngày phát hành.

Giữ chính sách review, merge và quyền thực thi hiện hành trong giai đoạn đo. Không mua dịch vụ mới. Chạy thử trên bản sao cách ly, dùng dữ liệu giả. Chủ dự án quyết định việc áp dụng ở từng kho, thay đổi quyền và phát hành. Các mã A–H dưới đây chỉ dùng để theo dõi đề xuất, không thay thế ID trong sổ hiện hành.

## Phạm vi bắt buộc từ 27/12 · D-1006

Theo dõi [lộ trình 90 ngày](../../ROADMAP.md) và [hàng đợi thực hiện sau lần quét 28/12](PLAN-harden-owner-2026-12-28.md).
Đính chính cách đọc bảng blueprint bên dưới theo [báo cáo đối soát](../ops/AUDIT-REPORT-2026-12-28-full.md).

Chỉ làm nâng cấp và trả nợ cho đến khi hoàn tất cả hai. Mốc 26/01 là lần đối soát, không tự đóng phần chưa xong. Số dưới đây chốt tại `9c5dc220`, trước phát hiện mới của đợt rà. Lấy cả dòng phát sinh sau mốc trong các sổ liên kết. Không cộng các sổ thành số lỗi vì một task có thể sửa nhiều phát hiện và một phát hiện có thể đã có task.

| Nguồn và phạm vi | Mốc kiểm và người phụ trách | Điều kiện trả nợ |
|---|---|---|
| [Sổ audit](../ops/AUDIT-STATUS.md) gồm 323 mở và 52 chấp nhận có hạn (1 đỏ, 18 cam, 33 xanh). Trong đó có 32 dòng ghi nợ-review. | A và F, chủ từng dòng. Ưu tiên đỏ, cam và nợ review. Kiểm lại trước hạn cũ hoặc 21/01, lấy ngày sớm hơn. | Tái hiện, sửa kèm kiểm hồi quy và PR hoặc bác bỏ có bằng chứng. Chấp nhận có hạn vẫn còn nợ. Kiểm bằng `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict`. |
| [Task còn hiệu lực](OPEN-TASKS.md) gồm 23 làm, 25 hoãn. Giữ cả task ở PLAN lưu trữ. | Chủ từng PLAN kiểm hàng tuần từ 28/12. T-5270 và T-5776 trước 10/01. Xét cả hạn sau tháng 1 ở H, không tự gia hạn. | Chạy đúng Gate gốc, sửa PLAN và sổ cùng commit. Dòng bị chặn ghi rõ phụ thuộc và chủ mở khóa. `python3 scripts/xt_plan_open.py --check` kiểm đối soát. |
| [Blueprint](../../BLUEPRINT.md) có 0 MUST mở, 5 MUST miễn, 896 SHOULD mở, 2 SHOULD miễn và 0 MAY mở. [14 bất biến](../ops/DETERMINISTIC-ACCEPTANCE.md) còn 13 một phần. | F, người duy trì từng nhóm phân loại tính áp dụng trước 21/01. | Kiểm lại miễn trừ, ghép mục áp dụng vào task hiện có hoặc bổ sung Gate. Kiểm `blueprint-status BLUEPRINT.md --strict --run` và từng tiêu chí DE. |
| [Bàn giao](../../PROGRESS.md), [nhánh cũ](../ops/BRANCHES-2026-12-27.md), mọi dòng mới của `xt.py leftovers` và nợ rà từ mốc ký | A kiểm SHA và chủ trước 31/12, H đối chiếu lại trên cây cuối. | Đối chiếu patch, kết quả merge và bằng chứng. Bảo toàn thay đổi riêng. Rà lại diff đến SHA cuối, gồm PR sửa. |
| Đo chi phí, tải, Design-First, D-980, D-983, XT-H-165, LOOP-HARNESS-031, AUD-SEC-1026, sandbox, token Steward, Dependabot và dhcb#1599 | B, C, F, G theo lịch dưới. Chủ kho quyết định phần cần quyền hoặc dữ liệu thật. | Lưu số đo theo SHA và kỳ quan sát. Việc chờ chủ hoặc chưa đủ ngày vẫn để mở, không cấp quyền thay chủ. |

Phân công 375 dòng audit theo mã nhóm. Người duy trì harness nhận HAR 132 và CI 7. Nhóm an toàn nhận SEC 81, DEP 3 và CFG 1. Nhóm công cụ nhận CODE 22, ARCH 5, DATA 4 và PERF 11. Nhóm nghiệm thu nhận TEST 43, DOC 51, XFEAT 12 và A11Y 3. Hàng chưa có chủ cụ thể do phiên chính điều phối. Đối soát bảy mục HAR 771, 812, 813, 814, 849, 852, 854 trước 31/12. HAR 926 đã sửa ở #1519.

Mỗi tuần đối chiếu ID đầu kỳ, thêm mới, đã sửa, bác bỏ và còn lại theo từng sổ. Nếu thiếu nguồn lực, giữ nguyên phạm vi và lùi lịch phần chưa làm. Chỉ kết thúc khi đã nghiệm thu nâng cấp và không còn nợ chưa giải quyết, kể cả mục hoãn và chấp nhận có hạn.

## 2. Lịch triển khai và tiêu chí hoàn tất

| Mốc | Ưu tiên và phụ trách đề xuất | Việc phải bàn giao | Điều kiện chuyển bước |
|---|---|---|---|
| 28–31/12 | A · P0 · người duy trì khung | Chốt SHA, bản cài, trạng thái CI và danh sách nợ. Đối soát 8 mục xanh đến hạn 31/12. Kiểm tra lại các thay đổi sau v3.52.0, đặc biệt #1513 và #1514. | Mỗi mục có kết quả, bằng chứng và chủ xử lý. Bản ứng viên cài mới, nâng, cài lại hook và quay lui được trên bản sao. |
| 28/12–03/01 | B · P0 · người phụ trách đo lường | Tái lập báo cáo chi phí sau #1512. Kiểm PLAN hiện hành, lưu trữ, trùng và thiếu liên kết. Ghi D7 cho T-5904 vào 02/01 nếu có dữ liệu đại diện. | Tổng USD gán được và chưa gán khớp tổng sau loại trùng. Thiếu số liệu thì giữ trạng thái chờ và ghi lý do. |
| 04–10/01 | C · P0 · người phụ trách harness | Xử lý T-5270 và T-5776. Tách kiểm thử XT-H-165, đo độ trễ hook, tái hiện thông báo khi subagent bị chặn và xác định nguyên nhân nén ngữ cảnh. | Có lệnh tái hiện, kết quả chạy riêng và chạy đổi thứ tự. Ghi rõ môi trường nào chưa chạy được. |
| 04–12/01 | D · P1 · người phụ trách tìm kiếm | Khóa bộ câu hỏi mới trước khi sửa thuật toán. So sánh bản gốc với từng thay đổi ở mục 4. | Giữ nguyên khả năng tìm chính xác 394 việc. Chỉ nhận cải tiến vượt tiêu chí trên tập giữ kín. |
| 11–17/01 | E · P1 · người duy trì CLI | Chọn một nhóm lệnh ít phụ thuộc trong xt.py dựa trên số điểm gọi, thời gian chạy và độ phủ test. Tách một module thí điểm. | CLI, JSON, mã thoát, đường cài và thao tác ghi giữ nguyên. Nếu không chứng minh được lợi ích thì dừng sau thí điểm. Không tách guard.py theo ADR-0189. |
| 04–21/01 | F · P0 · người phụ trách an toàn và chủ kho | Rà 14 bất biến DE, ưu tiên nhóm critical. Hoàn tất phép đo T-3709 trước 20/01. Chốt quyết định sandbox theo D-331/D-332 ngày 21/01. | Mỗi bất biến có bằng chứng máy hoặc nợ ghi rõ chủ, ảnh hưởng và việc bị chặn. Không mở rộng quyền tự động khi chưa chứng minh cách ly và phục hồi. |
| 18–25/01 | G · P1 · người phụ trách tích hợp | Chạy thử bản ứng viên cố định tại dự án đại diện sau A. Đánh giá D-980 ngày 23/01. Thu D30 của D-983 ngày 25/01. | Tách số liệu theo từng thử nghiệm và SHA. D30 của D-983 không thay thế thời gian quan sát riêng của bản nâng cấp. |
| 26/01 | H · Chủ kho và người phụ trách phát hành | Quyết định theo từng thay đổi, tổng hợp CI, nghiệm thu, chi phí, lỗi lọt, kết quả phục hồi và nợ. | Phát hành phần đủ bằng chứng, giữ thử nghiệm phần thiếu dữ liệu hoặc lùi phần gây hồi quy. |

**Nếu thiếu nguồn lực**, giữ A, B, C, F và các kỳ đo đã cam kết. Hoãn E trước, sau đó hoãn tối ưu thuật toán D nhưng giữ bộ đo gốc. Không chờ hết 30 ngày mới xét phát hành riêng bản sửa cần thiết đã qua cổng hiện hành.

## 3. Cắt phạm vi PR

| Thứ tự | Thay đổi độc lập | Phụ thuộc và phép kiểm |
|---|---|---|
| 1 | Kiểm bản cài ứng viên, nâng cấp và phục hồi | Chốt mốc A. Dùng bản phát hành và ứng viên riêng, giữ chỉnh sửa chủ dự án, kiểm hook và workflow được cài đúng. |
| 2 | Đối soát chi phí và phát hiện thiếu dữ liệu | B. Tái sử dụng bộ đọc hiện có, báo riêng chi phí ước tính và thanh toán nếu có. Không ghi nội dung transcript hay khóa truy cập. |
| 3 | Kiểm thử cách ly và số đo hook | C. Không trộn sửa chính sách quyền với thay đổi kiểm thử. |
| 4 | Bộ đo tìm kiếm tiếng Việt | D. Công bố cách chấm và kết quả gốc trước PR 5. |
| 5 | Cải thiện xếp hạng ngoại tuyến | Sau PR 4. Thử từ đồng nghĩa trước, sau đó mới thử BM25 nếu cần. Không gọi LLM khi tra. |
| 6 | Tách một nhóm lệnh CLI | E. So sánh đầu ra trước và sau trên cùng bộ dữ liệu. Có thể hoàn nguyên độc lập. |
| 7 | Bằng chứng DE và quyết định sandbox | F. Tách từng bản sửa hành vi theo nhóm rủi ro. Mỗi sửa nghiêm trọng có kiểm lại phạm vi bị ảnh hưởng. |
| 8 | Báo cáo thử nghiệm và hồ sơ phát hành | G, H. Chỉ gom thay đổi đã qua kiểm tra. Ghi rõ SHA ứng viên và SHA đã thử. |

Đây là các gói công việc dự kiến. Tái sử dụng PR đang mở nếu trùng phạm vi. Khi đưa vào repo, đối soát PLAN và OPEN-TASKS trong cùng commit, chạy `python3 scripts/xt_plan_open.py --check`.

## 4. Cách đo và ngưỡng đề xuất

### Chi phí, thời gian và chất lượng

- Ghép cặp theo repo, loại việc, mức rủi ro, model và tiêu chí nghiệm thu. Dùng tối thiểu 10 cặp trên mỗi dự án trong ba dự án cho quyết định mở rộng. Nếu không đủ, công bố số mẫu và giữ kết luận ở mức thử nghiệm.
- Độ phủ chi phí = USD có liên kết task hợp lệ / tổng USD quan sát sau loại trùng. Mốc lịch sử sau D-780 là 39,80% đến 20/12. Dưới 70% ở một trong hai nhóm thì chưa kết luận tiết kiệm. Mục tiêu 90%.
- So sánh USD ước tính trên một việc được nghiệm thu, tính cả lần thử lỗi, sửa lại và review liên quan. Đối chiếu thêm tổng USD chưa gán. Mục tiêu giảm 25%. Theo dõi trung vị token mở phiên và thời gian từ lúc nhận việc đến merge, mục tiêu giảm tương ứng 40% và 25%.
- Với review, ghi chi phí từng lượt, số phát hiện xác nhận, số bị bác, mức độ và lỗi lọt sau merge. Thử mô phỏng việc gộp review rủi ro thấp trên lịch sử trước. Mức 10–15% chi phí review là mục tiêu thử, không dùng làm trần cứng. Giữ kiểm độc lập cho thay đổi quyền, dữ liệu và bản sửa nghiêm trọng.
- Dừng mở rộng nếu có lỗi nghiêm trọng mới, sai quyền, mất dữ liệu, mất ca kiểm hoặc không phục hồi được. Không suy diễn không có lỗi từ mẫu nhỏ. Công bố riêng các ca chưa đủ thời gian quan sát.

### Tìm kiếm

Khóa 300 câu mới, gồm 240 câu thuộc phạm vi và 60 câu ngoài phạm vi. Chia đều thành tập phát triển và tập giữ kín, phân tầng theo nhóm, gồm tiếng Việt không dấu, mô tả triệu chứng, đầu ra mong muốn và thuật ngữ viết tắt. Gán trước các nhóm đúng được chấp nhận. Người tinh chỉnh chỉ xem tập phát triển.

- Trên 120 câu đúng phạm vi giữ kín, ít nhất 108 câu có nhóm đúng trong ba kết quả đầu. Báo thêm Top 1 và tỷ lệ trả rỗng.
- Trên 30 câu ngoài phạm vi giữ kín, ít nhất 27 câu được từ chối hoặc yêu cầu làm rõ thay vì khẳng định sai.
- Tìm đúng 394/394 tên việc ở vị trí đầu. Theo dõi độ trễ p95 trên cùng máy, không tăng quá 20% so với bản gốc.
- Sau khi đã dùng tập giữ kín để sửa, đánh dấu nó thành tập hồi quy và lập tập mới cho lần đánh giá tiếp theo.

## 5. Thử ở dự án đích và quay lui

1. Xác minh lại phiên bản trên nhánh mặc định trước khi thử. Ưu tiên bản sao x-shop 3.51.0, tiếp đến xboss 3.51.0 để kiểm tính lặp lại. Dùng hotel-manager 3.34.0 để kiểm đường nâng xa nếu phiên bản còn phù hợp. Kiểm tra PR đang mở để tránh tạo bản nâng trùng.
2. Ghi SHA, phiên bản, danh sách tệp do khung quản lý và chỉnh sửa riêng. Chụp trạng thái sạch, chạy bộ kiểm của dự án trước khi nâng. Ghi nhận lỗi có sẵn.
3. Cài ứng viên đã ghim SHA, kiểm hook, cấu hình, CI, một hành trình nghiệp vụ và lần cài lại. Đối chiếu phạm vi thay đổi. Thử quay lui bằng hoàn nguyên commit nâng khung trên bản sao, cài lại hook phiên bản trước rồi chạy lại cùng bộ kiểm.
4. Nếu sai quyền, mất chỉnh sửa riêng, phát sinh lỗi nghiêm trọng hoặc quay lui thất bại, dừng ở kho đó và chặn lan rộng. Không tự merge, cấp token hay thay đổi production.
5. Khi có đủ kết quả, đề xuất mở từng PR đích kèm bằng chứng trước/sau và cách lùi. Chưa cần duy trì thêm nhánh LTS trong đợt này.

## 6. Hồ sơ quyết định cuối kỳ

Ngày 28/12, [diễn tập x-shop](../../research/2026-12-28-upgrade-x-shop.md) dừng trước commit. Chưa nghiệm thu quay lui nên chưa chuyển sang xboss.

Mỗi thay đổi ghi một dòng gồm SHA trước/sau, repo, số mẫu, kiểm tra đã chạy và chưa chạy, USD/task, token, thời gian, vấn đề phát hiện, kết quả quay lui, người quyết định và ngày xem lại. Tách kết luận kỹ thuật khỏi quyết định áp dụng trên dự án đích.

- **Giữ và đề xuất phát hành** khi kiểm tra hiện hành đạt, có bằng chứng phù hợp với mục tiêu và đã diễn tập quay lui.
- **Tiếp tục thử** khi an toàn nhưng thiếu quan sát, thiếu dữ liệu chi phí hoặc kết quả chưa ổn định.
- **Hoàn nguyên** khi có hồi quy quyền, dữ liệu hoặc nghiệp vụ. Tách phần còn tốt để xét độc lập.

## Tài liệu đối chiếu

[Tiến độ](https://github.com/www-donghanhcungban-org/X-Templates/blob/29f38148/PROGRESS.md) · [Sổ task](https://github.com/www-donghanhcungban-org/X-Templates/blob/29f38148/docs/autopilot/OPEN-TASKS.md) · [D-980](https://github.com/www-donghanhcungban-org/X-Templates/blob/29f38148/docs/autopilot/PLAN-lean-quality-2026-12-26.md) · [D-983](https://github.com/www-donghanhcungban-org/X-Templates/blob/29f38148/docs/ops/PROCESS-TRIAL.md) · [Nghiệm thu DE](https://github.com/www-donghanhcungban-org/X-Templates/blob/29f38148/docs/ops/DETERMINISTIC-ACCEPTANCE.md) · [Chi phí](https://github.com/www-donghanhcungban-org/X-Templates/blob/29f38148/docs/ops/COST-BASELINE.md)
