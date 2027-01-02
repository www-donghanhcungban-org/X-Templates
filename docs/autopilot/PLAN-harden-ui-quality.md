# Kế hoạch 3.x · Chất lượng giao diện và chi phí hoàn thành

**D-1043 · 31/12/2026 · kế hoạch triển khai.** Đầu ra đầu tiên là một phép kiểm đáng tin cho giao diện.
Mẫu đầu tiên là [mời thành viên trong web-app-ts](../ops/UI-QUALITY-PILOT.md), có thể thao tác bằng bàn phím
và điện thoại. Chỉ mở rộng khi có số liệu về người dùng, thời gian, số lần sửa và chi phí.

## Lộ trình thực hiện và điểm dừng

| Thứ tự | Kết quả được bàn giao | Điều kiện qua |
|---|---|---|
| 1 · Chốt phạm vi | Đối chiếu kế hoạch cũ và sổ nợ trên main, mở PR nháp cho vòng chọn UI | Mỗi phát hiện có một nơi theo dõi. Giữ nguyên các thay đổi đã gộp. |
| 2 · Triển khai trên khung | Nối PLAN, factory, autopilot và ui-design. Cùng một brief, bảy cách hoàn thành tác vụ, một đề xuất. | Ghi nguồn, phiên bản và giờ kiểm khi thực sự dựng. Thử hồ sơ thiếu bản, trùng tương tác, agent tự chọn và người chọn khác đề xuất. Giữ tương thích sổ cũ. |
| 3 · Cho dùng thử | Vườn Nắng dùng chung dữ liệu mẫu. Ứng dụng cục bộ ưu tiên tìm, đọc và đối chiếu yêu cầu. | Màn hẹp và rộng, bàn phím, giảm chuyển động, lỗi và thử lại, quyền, hoàn tác, đổi tổ chức. Bản thử nằm ngoài mã phát hành. |
| 4 · Kiểm và bàn giao | Kiểm bản cài mới và cổng dự án. Ghi kết quả PR, tệp mở demo và phần chưa xác minh. | Người duyệt giữ quyền chọn A–G. Khi chưa chọn, chỉ tiếp tục việc độc lập. Sau khi chọn, tích hợp một bản, kiểm lại trên dữ liệu và phân quyền của dự án đích. |
| 5 · Trả nợ theo bằng chứng | T-5969…5976 bên dưới, ưu tiên phép kiểm có thể bỏ lọt lỗi và khả năng tiếp cận. | Giữ các mốc nghiệm thu gốc. Tách thử nghiệm cần kho khác hoặc người dùng thật khỏi kết quả kiểm cục bộ. |

PR triển khai vòng chọn gồm bước 1–4 ở kho khung. Các sửa độc lập ở bước 5 theo thứ tự PR của kho.
Chi phí tính trên một luồng được chấp nhận, gồm cả bảy bản, lần làm lại và thời gian review. Dùng chung
fixture và kịch bản kiểm, chỉ đọc lại bằng chứng của bản thay đổi khi lõi chung còn nguyên.

## 1. Nối với công việc hiện tại

**D-1045 bổ sung lần chọn giao diện.** Sau chốt PLAN cho sản phẩm có UI, dùng
[bảy bản tương tác](../../framework/templates/DESIGN-OPTIONS.md) và một lần chọn của chủ dự án.
Demo Vườn Nắng minh họa cách thử trên dữ liệu chung.
Tách chi phí lõi, chi phí từng bản và chi phí kiểm dùng chung khi đo. Chưa trừ nợ tích hợp gói, kiểm quyền thật,
đo token hay đánh giá người dùng dựa vào demo.

**Làm ngay trong phạm vi trả nợ.** Theo [D-1006](PLAN-upgrade-2026-12-27.md) và [D-1011](../../ROADMAP.md),
giữ 3.x, ưu tiên an toàn dữ liệu, sửa kết quả đạt sai, diễn tập nâng và lùi. Giữ nguyên D-881, chính sách review,
ngưỡng CI, quyền merge, phê duyệt của khách hàng và cổng phát hành. Chi ngoài bằng 0 khi chưa có duyệt.
Không phát hành gói mới trong kế hoạch này.

**Đường cơ sở.** Tại `5e5e38ea`, [sổ audit](../ops/AUDIT-STATUS.md) có 255 xanh mở và 49 chấp nhận có hạn
(1 đỏ, 15 cam, 33 xanh). Đây là toàn kho. Dòng UI dưới đây là tập ưu tiên trong sổ, không cộng vào tổng.
Chỉ trừ AUD-CFG-009 và AUD-SEC-147 của nhánh riêng khi bản sửa đã gộp và kiểm lại. Đếm lại khi đổi SHA.
Tách số task ở [OPEN-TASKS](OPEN-TASKS.md) khỏi số phát hiện. Không chuyển một khoản chấp nhận thành đã trả vì đến hạn.

**Đã có.** [Kế hoạch nâng các mục yếu](PLAN-weak-areas-2026-12-25.md) đã đánh dấu T-5862 (ba bộ diện mạo),
T-5863 (hộp thư) và T-5884 (bộ nhớ thiết kế). Giữ ID, Gate và nơi ghi tiến độ gốc cho toàn bộ các việc dưới đây.
Không tính một màn hình vẽ thử là bằng chứng một gói đã chạy.

| Mốc đối soát 2027 | Chủ trì và việc đi trước | Kết quả cần có |
|---|---|---|
| 02–10/01 | Điều phối giữ T-5904, T-5270, T-5776 và [hàng đợi nâng cấp](PLAN-harden-owner-2026-12-28.md). Nhóm CI bắt đầu T-5969. | Số D7 hoặc số còn thiếu. Lấy một bản đúng và một bản lỗi chứng minh axe thực chạy. Không chiếm lượt xử lý lỗi nâng, lùi hay bảo mật. |
| 11–21/01 | Chủ an toàn rà 14 bất biến, AUD-SEC-406, cam và nợ review theo hạn sớm hơn. Nhóm UI đối chiếu từng hàng bên dưới, kể cả hàng chưa có hạn riêng. | Ghi hiện trạng, test tái hiện, người giữ và quyết định trước hạn cũ hoặc 21/01, lấy ngày sớm hơn. AUD-XFEAT-067 vẫn theo nhóm tra cứu ngày 12/01. Không đưa câu đã lộ vào mẫu giữ kín. |
| 22–26/01 | Điều phối đọc D-980, T-5904 D30, đối chiếu PR và giá trị đo được. | Báo riêng sửa xong, bác bỏ có bằng chứng, còn mở và chấp nhận. Ngày 26/01 không tự mở phạm vi. |
| 27/01–25/02 | Người duy trì gói và thiết kế xem các phụ thuộc ở mục 3. | Chỉ chạy phần thuộc phạm vi đã mở. Nếu vướng, giữ ID và báo chặn ngay tại mốc cũ. Không tự đổi ngày hay giải ngân. |
| 26/02–27/03 | Chủ từng kho đối chiếu hiệu quả và hoàn nguyên. | Chỉ đi từ x-shop qua xboss rồi hotel-manager theo [điều kiện nâng và lùi](PLAN-harden-owner-2026-12-28.md). Thử giao diện khách sạn có điều kiện riêng của T-5017. |

## 2. Các việc trả nợ chưa có lát riêng

**8 task cho 13 phát hiện đang mở.** #1593 đã sửa AUD-DOC-078, giữ đối chứng về phạm vi axe. Bắt đầu với T-5969. Trên kho tạm, lưu lệnh CI ban đầu, đường dẫn thực của axe và mã thoát.
Chứng minh thiếu tệp thì lỗi và cố tình làm hỏng thanh prototype bị phát hiện. Chỉ sau đó sửa cấu hình.
Ba nhóm dưới đây là các hàng đợi theo chuyên môn. Theo [PLAN tập trung](PLAN-harden-focus-2027-01-01.md)
giữ tối đa hai việc trên toàn kho, một PR đáy, file giao nhau thì xếp nối tiếp.
Dùng lệnh `python3 scripts/xt.py plan waves --plan docs/autopilot/PLAN-harden-ui-quality.md --max 2`
để tìm việc độc lập. Khi thiếu người, nhường chỗ cho việc an toàn và nâng cấp ở mục 1.

| Nhóm công việc ban đầu | Task trong nhóm | Bằng chứng để bàn giao |
|---|---|---|
| 1 | T-5969, T-5972, T-5975 | Job axe có đối chứng âm, báo cáo từ chối thiếu mẫu, kiểm bàn phím và thông báo |
| 2 | T-5970, T-5971, T-5973 | Ca cắt chữ đa nền tảng, nguồn và quyền của job, bộ ca giả lập đúng và sai |
| 3 | T-5974, T-5976 | Điều kiện thiết kế khớp nhau, báo cáo quét theo trạng thái và giao diện sáng tối |

Đây là cách chia khi xếp hàng, không phải rào chờ cả đợt. T-5971 độc lập, có thể lấy sớm. Xếp lại khi đổi tệp.

### CI và trình duyệt · người duy trì CI

- [x] `T-5969` AUD-CI-052. Truyền tệp axe đã ghim của kho khung cho bài thử prototype khi thư mục làm việc là app sinh ra. Kiểm lời gọi CI và ca thiếu tệp, lỗi thật, đối chứng sạch. (files: .github/workflows/pack-web-api.yml, tests/test_pack_prototype_a11y.py, tests/test_pack_ui.py) — Gate: `python3 -m unittest tests.test_pack_prototype_a11y tests.test_pack_ui`
**T-5970, 2027-01-01.** Mã và test đã vào ở #1576; bộ Gate đạt 58/58 trên Linux. Ngày này chạy thêm trên Windows 10.0.26300 (Node v26.7.0, chrome-headless-shell 161.0.8219.4), đạt 58/58; lượt chạy tay, CI chưa có job Windows cho bộ này.

- [x] `T-5970` AUD-TEST-167 và AUD-TEST-169. Ca phần tử giả có nét vẽ cùng chữ bị cắt phải bắt được đột biến dừng sớm. Đo hình học theo font thực. Chạy cùng bộ trên Linux và Windows, giữ ca không cắt. (sau: T-5969; files: tests_e2e/verify_render.test.mjs, framework/templates/ui-gates/verify-render.mjs, tests/test_verify_render.py) — Gate: `node --test tests_e2e/verify_render.test.mjs`
- [x] `T-5971` AUD-CI-017 và AUD-HAR-105. Đối chiếu checkout hiện đã tắt lưu thông tin xác thực, kiểm riêng nguồn, phiên bản, tính toàn vẹn Chromium và quyền cài. Đối soát DEP-002/004, GATE-004/006, SEC-004 với job và lệnh hiện tại. (files: .github/workflows/ci.yml, requirements-e2e.txt, BLUEPRINT.md, docs/ops/DEPENDENCIES.md) — Gate: `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --run`

### Chất lượng bằng chứng · người duy trì Design-First

- [x] `T-5972` AUD-CODE-088. Trong lần đo mới, khóa số cặp tối thiểu và mẫu số tác vụ trước khi xem kết quả. Bắt thiếu cặp, tách lỗi chỉ ở A, chỉ ở B và cả hai. Đọc lại vòng 2 phải cho cùng kết luận cũ. (files: docs/ops/design-first-bench/, tests/test_design_first_bench.py) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5973` AUD-TEST-1050, AUD-TEST-1051 và AUD-DOC-353. Kiểm lớp giả lập phục vụ trực tiếp và nạp qua mô-đun. Đối chứng tên trong chú thích, Object.prototype, đường dẫn test và dữ liệu hợp lệ. Dùng bộ mẫu đường dẫn cho UX-DS-026 và tách giới hạn phép kiểm tĩnh. (sau: T-5972; files: docs/ops/design-first-bench/, tests/test_design_first_bench.py, tests/test_design_first_docs.py, framework/06-design-ux/design-system-and-tokens.md) — Gate: `python3 -m unittest tests.test_design_first_bench tests.test_design_first_docs`
- [x] `T-5974` AUD-DOC-346. Ghi đính chính ở chỉ mục ADR và tài liệu hiện hành, truy nguồn số dòng, đồng bộ điều kiện đường gọn giữa phương pháp, SPEC và skill. Kiểm hai biên một luồng với hai và ba API. Giữ lịch sử quyết định. (sau: T-5973; files: docs/adr/, docs/specs/SPEC-design-first-product-factory.md, framework/06-design-ux/design-first-prototype-workflow.md, .claude/skills/factory/SKILL.md, .agents/skills/factory/SKILL.md, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs tests.test_skill_routing`

### Khả năng tiếp cận · người duy trì ứng dụng X-Templates cục bộ

**Tiến độ D-1044, nhánh cục bộ.** Ưu tiên T-5975 trong phần việc giao diện. So với `a86fa6e3` trên cùng dự án
tạm của `tests_e2e/test_app_e2e.py`, Chromium 390 × 900, nền tối, giảm chuyển động và truy vấn `BASE-SEC`,
đỉnh kết quả đầu tiên chuyển từ 814 xuống 379 px tính từ mép trên cửa sổ. Ô tìm cao từ 21 lên 45 px.
Đo bằng `getBoundingClientRect().top` ở dòng kết quả đầu và `offsetHeight` trên `#cat-q` sau khi có kết quả.
Trên máy tính 1360 × 900, cùng truy vấn ở nền sáng, vị trí tương ứng là 260 và 291 px. Cả hai vẫn nằm
trong nửa trên. Chưa đo thời gian hoàn thành với người thật. Thử tìm thẳng từ Tổng quan và mở hướng dẫn tại chỗ
bằng `python3 -m unittest tests_e2e.test_app_e2e.ScreensTest`. Vẫn cần kiểm với trình đọc màn hình, đối chiếu
bằng chứng của từng khoản và mốc đã gộp trước khi đóng. Thay đổi cách trình bày không thay cổng nâng cấp.

**T-5975, 2027-01-01.** Phần mã và E2E ở #1603. Task còn mở vì chưa ghi kết quả với trình đọc màn hình thật.

**T-5975, 2027-01-02 · D-1055.** Trên Debian 13, Firefox ESR 153.9.0, Orca 48.1, dùng Xvfb và AT-SPI,
máy chủ thật với dự án tạm trong container không có mạng ngoài. Ghi văn bản Orca gửi đến Speech Dispatcher
trước khi tổng hợp âm thanh. Không đánh giá phát âm, người dùng thật, NVDA hay VoiceOver.
Từ Tổng quan, nhấn Tab ba lần, Enter mở Thư viện, Tab tới ô tìm. Nhập `b`, đợi gợi ý rồi nhập `ase-sec`.
Tab qua bộ lọc tới Nền tảng chung, Enter mở nhóm, Tab tới mục đầu, Enter hai lần cách nhau ba giây.

| Phiên bản giao diện | Lời đọc quan sát được |
|---|---|
| `d98d05db` trước #1603 | Thiếu gợi ý khi nhập một ký tự. Orca đọc cả nội dung nhiều yêu cầu sau tìm và sau khi mở module. |
| `cb582643` | Có gợi ý. Khi tìm `base`, AT-SPI nhận câu báo 200 mục nhưng Orca có lượt bỏ qua cả câu này và câu báo 17 mục của module. |
| Bản sửa | Một câu mở màn, gợi ý khi vào ô và một lần sau `b`, một câu “27 mục: Kết quả cho “base-sec””, một câu “17 mục: Cấu hình, biến môi trường và bí mật” cho mỗi lần Enter. |

Khi thử riêng với `base`, ghim vùng thông báo trong khung nhìn giúp Orca đọc câu báo 200 mục.
Chỉ ghim vị trí vẫn có thể mất câu khi mở module. Tách thêm 180 ms để danh sách và tiêu điểm cập nhật trước
đã cho đủ cả hai lần đọc. Đây là kết quả trên tổ hợp đã thử. E2E kiểm vị trí, chuyển trạng thái rỗng, câu lặp,
điều khiển, tiêu điểm khi thử lại và tên vùng bảng.

- [x] `T-5975` AUD-A11Y-002 và AUD-A11Y-003. Giữ bản sửa của #1407. Kiểm thông báo ngắn một lần, tiêu điểm khi tải lại, mục catalog hiện tại, gợi ý tìm dưới hai ký tự và chọn nhiều, nhãn bảng, kích thước đích. Ghi kết quả bàn phím và trình đọc màn hình. (files: scripts/app/, tests/test_app_static.py, tests_e2e/test_app_e2e.py) — Gate: `python3 -m unittest discover -s tests_e2e -t .`
- [x] `T-5976` AUD-A11Y-001. Giữ đính chính AUD-DOC-078 của #1593. Bổ sung sáng, tối, PR có dữ liệu giả, thiếu Blueprint, lỗi, chi tiết mở. Ghi số luật thật sự chạy và mọi mức vi phạm, chặn critical và serious như hiện hành. Đính chính phạm vi đã đo. (sau: T-5975; files: tests_e2e/test_app_e2e.py, tests/test_app_static.py, CHANGELOG.md) — Gate: `python3 -m unittest discover -s tests_e2e -t .`

**Điều kiện đóng từng ID.** Gate ở dòng task là kiểm tra lặp lại tối thiểu. Phải có bước tái hiện trên mốc cũ,
ca tốt, ca xấu, SHA/PR đã gộp và bằng chứng riêng cho phần không chạy bằng Gate đó. Ví dụ, unittest không chứng minh
job CI đã dùng axe, Linux không đại diện Windows và axe không chứng minh trình đọc màn hình đọc đúng. Chưa đủ
thì giữ mở. Nếu lỗi đã được sửa trước, ghi mốc và đối chứng thay cho sửa trùng. Tuân thủ quy ước cập nhật
CHANGELOG, trường updated, chỉ mục và ADR khi đổi công cụ hay quy tắc. Đồng bộ sổ trong cùng commit khi đánh dấu.

### Nợ liên quan giữ chủ và hạn cũ

| Phát hiện | Nơi xử lý và điều kiện |
|---|---|
| AUD-TEST-172 | Trước 21/01 xác nhận lại sáu câu sai, giữ làm hồi quy. T-5877 chờ T-5778 và mẫu chưa dùng. Chưa đổi mô tả hoặc thêm skill theo chính bộ sáu câu. |
| AUD-TEST-1048, AUD-DOC-345 | Trước vòng đo mới hoặc hạn 12/03 và 05/03 tương ứng, xét lại theo T-5972. Rà mù cả tệp và đường dẫn, khóa số tác vụ theo đề, giữ riêng vòng cũ. |
| AUD-HAR-599, AUD-DOC-365 | Khi kiểm T-5882, không tính thư mục không có đầu vào là đạt. Đối chiếu cả hành vi và bằng chứng thủ công của từng MUST liên quan, rà DOC-365 trước hạn 20/02. Một màn không đóng cả nhóm đa nền tảng. |
| AUD-SEC-104, AUD-HAR-153, AUD-HAR-166 | Khi thu bằng chứng không lưu URL có token. Kiểm SHA và cả mã giao diện dùng chung. Thiếu mốc so hoặc thay phụ thuộc thì thu lại bằng chứng. Rà HAR-166 trước 12/03. Đây là biện pháp cho lần thử, lỗi gốc vẫn theo sổ. |
| AUD-CODE-020, AUD-HAR-1081 | Thử lỗi PLAN sai UTF-8 khác lỗi thiếu tệp, phân biệt Compose bận với Blueprint không hợp lệ. Đối chứng CLI/API khi trả HAR-1081 trước hạn 20/02. |
| AUD-ARCH-003, AUD-PERF-002, AUD-PERF-014 | Khi kiểm app đo chờ theo route, tách thời gian gh và dùng dữ liệu PR cục bộ cho E2E. Để tách hàm dùng chung và thay đổi smoke ở lát bảo trì riêng. |

## 3. Dùng lại kế hoạch triển khai đã có

Dưới đây là **thứ tự kỹ thuật đề xuất** sau khi được phép mở rộng. Các ngày là hạn đối soát của task gốc,
không phải ngày bắt đầu tự động. Nếu chưa mở phạm vi, giải quyết các phát hiện độc lập ở mục 2 và ghi rõ trở ngại.
Không đợi xong việc cần chủ duyệt để tiếp tục các phép kiểm độc lập.

| Việc đã đăng ký | Cách ghép và điều kiện qua |
|---|---|
| T-5864 · 01/02 | Ghim ma trận quyền và test âm trước khi triển khai. Dùng dữ liệu thử có sẵn để đi từ danh sách tới mời, nhận, đổi tổ chức và mở lại. Giữ kiểm riêng T-5865 ngày 05/02, T-5866 chờ T-5864 và chủ trì bảo mật. Không gộp thay đổi quyền với đổi màu. |
| T-5880 · 10/02 | Sau T-5974, mô tả biến thể dựng trực tiếp trên mã thật với một lần xem sớm. Giữ quy trình mặc định và điều kiện duyệt. Chỉ dùng biến thể khi được cho phép, còn lại theo đường cũ. |
| [T-5060](PLAN-site-cms-2026-11-26.md) · 12/02 | Đối chứng trang giới thiệu. Một ảnh chủ đạo có nguồn, một lời kêu gọi hành động, thứ tự đọc rõ ở mobile. Giữ đầy đủ phép thử quản trị tin, CSP, CSRF, SEO và bốn nhóm Lighthouse của PLAN gốc. Không sao chép bố cục quản trị sang trang công khai. |
| T-5881 · 15/02 | Sau T-5863, tạo bộ dữ liệu cục bộ tái lập cho danh sách và bốn trạng thái. Kiểm từ chối chạy ngoài dev và từ chối cơ sở dữ liệu không phải mẫu. Không có cờ mô phỏng trong bản phát hành. Chạy lại mẫu T-5864 bằng dữ liệu này. |
| T-5882 · 20/02 | Dùng lại kết quả T-5969, T-5970 cho hiển thị. Chỉ viết phần kiểm thao tác còn thiếu. Chạy bản đúng, bốn bản cài lỗi và thử mở phiên mới theo [tiêu chí mẫu](../ops/UI-QUALITY-PILOT.md). |
| T-5878, T-5879 · 20/02 và T-5883 · 25/02 | Đếm token kể cả cache, lượt công cụ và phút review trên cùng nhóm việc. Đo ảnh toàn cảnh trước khi thử theo vùng. Lỗi có thể bắt lại chuyển thành kiểm tự động. Giữ review độc lập cho tiền, quyền, tài khoản và dữ liệu thật. |
| [T-5017](PLAN-harden-2026-11-24.md) · 12/03 | Đang hoãn. Cần chủ mở khóa và các tiền đề gốc gồm T-5020. Không dùng mockup, dữ liệu tổng hợp hoặc một lần nâng kho thay cho người thử, CI ở đích, biên nhận phát hành và lùi. |

### 3.1. Nối chuẩn giao diện nâng cao vào các việc đã đăng ký

**D-1051…1053 · 01/01/2027 · PR nháp #1610.** [Đo mẫu](../../research/2027-01-01-ui-enhanced.md)
và [đọc mười kho](../../research/2027-01-01-stored-ui-skills.md) dẫn tới hai việc cần chứng minh.
Người dùng phải đọc và thao tác được trên mẫu sinh ra. Người thiết kế phải phân biệt được bản có ích
với bản chỉ đổi diện mạo. Bản nháp nối [10 hướng và 14 nhóm hiệu ứng](../../framework/06-design-ux/style-and-motion.md)
vào skill hiện có. Chưa chứng minh hiệu quả. Giữ nguyên vòng chọn của dự án và các điều kiện ở mục 1.

Ưu tiên T-5975 trong phần UI. T-5976 đã gộp ở #1609. Khi T-5975 chờ thiết bị, làm phép kiểm
độc lập nếu còn chỗ sau nợ có hạn. Dùng lại mẫu T-5864, dữ liệu T-5881 và kiểm thao tác T-5882 khi có.
Dành chỗ cho hai luồng đối chứng trước khi nhân rộng thư viện. Không thay hạn gốc, không cấp quyền
chạy trên dữ liệu thật. Hạn trong [sổ mở](OPEN-TASKS.md) là mốc kiểm lại. Mỗi lát một PR.

#### Kiểm sai lệch và xây mẫu

- [x] `T-5984` Theo ADR-0213, phân vai cặp màu, kiểm biên và chặn khai ngưỡng thấp. Ghi đường chuyển đổi cú pháp cũ. Sửa đồng thời ba diện mạo và hai pack web, chứng minh ca 5,39 và 3,97 bị bắt theo đúng vai trò. (files: scripts/xt_contrast.py, tests/test_ui_gates.py, tests/test_pack_web_app.py, tests/test_pack_prototype_a11y.py, framework/templates/packs/, framework/06-design-ux/design-system-and-tokens.md) — Gate: `python3 -m unittest tests.test_ui_gates tests.test_pack_web_app tests.test_pack_prototype_a11y`
- [x] `T-5985` Đo vùng nhận trỏ hai chiều, focus khi có lớp phủ, chữ dài và phóng to trên bản dựng cả hai theme. Thử nút bị che, icon quá hẹp và ca không đo được. Tách kết quả axe, phép đo và phần cần kiểm tay. (sau: T-5984; files: framework/templates/ui-gates/verify-render.mjs, tests_e2e/verify_render.test.mjs, tests/test_verify_render.py) — Gate: `node --test tests_e2e/verify_render.test.mjs`
- [x] `T-5986` Ghim trước brief, ca cài lỗi và đối chứng giữ nguyên của nghiên cứu mục 06. Giấu nguồn, đảo thứ tự, thử phát hiện bỏ lọt và sửa oan. Ghi riêng thời gian, token và mẫu chưa đủ. (files: docs/ops/UI-QUALITY-PILOT.md, tests/test_design_first_bench.py, docs/ops/design-first-bench/) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [ ] `T-5987` Xây mẫu component chạy được cho bảng vận hành và chọn biến thể trên cửa hàng, dữ liệu giả dùng chung. Thử màn hẹp, rộng, rỗng, tải chậm, lỗi, thử lại và quay lại. Ghi điều kiện áp dụng từng hướng còn lại trước khi mở rộng. (sau: T-5985, T-5986; files: docs/ops/ui-pilot/, tests/test_pack_ui.py) — Gate: `python3 -m unittest tests.test_pack_ui`
- [ ] `T-5988` Tạo mẫu chuyển động tái dùng cho hai luồng, ánh xạ 14 nhóm vào ca chạy hoặc lý do không áp dụng. Thử hủy, đổi đích và giảm chuyển động giữa chừng, giữ đúng dữ liệu, focus và ảnh tĩnh. Lưu video và trace. (sau: T-5987; files: docs/ops/ui-pilot/, tests/test_check_motion.py, framework/06-design-ux/interaction-motion-workflow.md) — Gate: `python3 -m unittest tests.test_check_motion`

#### Kiểm bằng chứng và thử ở dự án đích

- [ ] `T-5989` Đánh giá hai luồng theo T-5986. Gắn ảnh, video, log với phiên bản và trạng thái. Bác ảnh cũ, tệp rỗng, sai theme và bản dựng lỗi. Chạy kiểm thao tác ngoài kiểm schema. (sau: T-5988; files: tests/test_check_design_evidence.py, framework/templates/ui-gates/, docs/ops/ui-pilot/) — Gate: `python3 -m unittest tests.test_check_design_evidence`
- [ ] `T-5990` So skill trước và sau #1610 theo T-5989. Kiểm đường gọi cho 10 phong cách, sửa nhỏ, chỉ nhận xét và thiếu brief. Đối chiếu kỹ năng hệ thống, motion và verify với ADR-0213. Chỉ giữ thay đổi có bằng chứng, đồng bộ hai bản skill. (sau: T-5989; files: .claude/skills/, .agents/skills/, tests/test_skill_routing.py, tests/test_design_quality_docs.py) — Gate: `python3 -m unittest tests.test_skill_routing tests.test_design_quality_docs`
- [ ] `T-5991` Trên bản sao x-shop, so trước và sau khi nâng, đảo thứ tự trả lời A/B, kiểm cùng ID ở ảnh, giá, API và giỏ. Chạy test đích, cài lại rồi lùi và kiểm diff. Không gọi thanh toán thật. Ghi kết quả tác vụ riêng với T-5980. (sau: T-5990; files: research/, tests/test_upgrade_rehearsal.py) — Gate: `python3 -m unittest tests.test_upgrade_rehearsal`

Gate trên từng dòng là kiểm hồi quy tối thiểu. Chỉ đóng sau khi có bằng chứng đầu ra tương ứng
theo mục 2. Nếu phải đổi công cụ, cập nhật ADR, test, chỉ mục và changelog trong lát liên quan.
Áp dụng điều kiện dừng dưới đây cho cả lần thử trên bản sao.

## 4. Quyết định cuối kỳ

Theo [ROADMAP](../../ROADMAP.md) và [phép đo T-5904](../ops/PROCESS-TRIAL.md), đối chiếu ít nhất 10 cặp mỗi kho
trên ba kho. Mục tiêu giảm 25% chi phí trên việc đạt, 25% thời gian đến merge, 40% token mở phiên. Tỷ lệ gán chi phí
dưới 70% ở một nhánh thì chưa kết luận, đích 90%. So riêng tỷ lệ đạt lần đầu, số bước, lượt review, lỗi lọt và mở lại.
Không cộng token mở phiên với tổng token để tuyên bố tiết kiệm hai lần. Không mặc định giảm review nếu lỗi lọt tăng.

- **Giữ và đề xuất mở rộng** khi đạt các ngưỡng đã chốt, tác vụ và thẩm mỹ đạt [tiêu chí](../ops/UI-QUALITY-PILOT.md), không có hồi quy nghiêm trọng, đủ bằng chứng hoàn nguyên. Tiếp theo chỉ thử mẫu có nhu cầu lặp lại ở dự án khác.
- **Thử tiếp** nếu thiếu người thử, thiếu dữ liệu đo hoặc chi phí giảm nhưng tỷ lệ hoàn thành giảm. Giữ nguyên mặc định. [Sáu cặp vòng 2](../ops/DESIGN-FIRST-BENCH.md) chưa chứng minh hiệu quả.
- **Dừng và lùi** khi sai quyền, rò dữ liệu, gửi trùng, hỏng tác vụ chính hoặc không hoàn nguyên được. Dừng nhân rộng, lùi riêng thay đổi gây lỗi trên bản sao, giữ ca tái hiện và mở lại ID. Không ghi đè ảnh chuẩn để xóa sai khác.
