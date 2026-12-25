# PLAN — Tinh gọn công việc và hoàn thiện quy trình phát triển sản phẩm

Đợt đầu đo lượng mã và lượt đọc cho một tính năng đạt nghiệm thu (D-980). Phần **Mở rộng theo D-981** bên dưới gộp 18 việc tiếp theo từ G0 đến G8, gồm SEO, GEO, AEO, ASO, chuyển đổi, giữ chân và hỗ trợ. Xem [kết quả khảo sát và giới hạn phép đo](../../research/2026-12-26-process-depth.md).

> Duyệt D-980 ngày 26/12/2026. Đối tượng là người làm khung và dự án đích. Thử trong bốn tuần, đánh giá lại ngày 23/01/2027.
> Ưu tiên chất lượng, sau đó đến sự đơn giản, lượng mã, lượt rà, token và chi phí. Không đạt điều kiện chất lượng thì lùi riêng thay đổi dù tiết kiệm được bao nhiêu.
> Ngân sách đợt đầu 40 vòng, 4 giờ, mỗi Gate 1.200 giây, dịch vụ mới 0 USD. Không đổi mặc định về review, quyền merge, thiết kế hoặc quy mô dự án.

## Điều kiện giữ thay đổi

So với cùng luồng và dữ liệu giả ở SHA gốc. Đính kết quả vào PR hiện có. Thiếu bằng chứng thì chưa mở rộng.

| Mặt cần giữ | Phép thử trước và sau | Dừng hoặc lùi khi |
|---|---|---|
| Đúng nghiệp vụ và an toàn | Chạy nguyên bộ nghiệm thu, ca âm, phân quyền, cô lập dữ liệu và thử phục hồi khi liên quan | Sai quyền, mất dữ liệu, lỗi nghiêm trọng hoặc mất ca kiểm |
| Kiểm thử | Giữ mọi cổng, đối chiếu coverage dòng và nhánh, số ca bỏ qua và phạm vi kiểm | Giảm coverage, hạ ngưỡng, lược test hoặc thu hẹp tập mã được đo. Khung giữ 100% cả hai |
| Hiệu năng | Cùng máy, dữ liệu, số lượt và trạng thái cache. Kiểm ngân sách của đích và p95 luồng bị chạm | Vượt ngân sách hoặc chậm hơn ngoài độ dao động đã đo trước. Chưa có mốc thì đo trước |
| UI/UX | Cùng tác vụ trên màn hình nhỏ và lớn, bàn phím, focus, trạng thái tải, rỗng, lỗi và thử lại | Mất thao tác, tăng bước bắt buộc, giảm khả năng truy cập hoặc tỷ lệ hoàn tất |
| Bảo trì và mở rộng | Tính cả phần dùng chung, thử thêm biến thể thứ ba, so độ phức tạp và nợ dùng lại theo từng tệp | Tăng nợ, buộc sửa nơi gọi cũ, thêm cờ riêng từng nơi hoặc chuyển mã sang cấu hình dài hơn |
| Vận hành | Ghi tỷ lệ mở lại, lỗi lọt và công sửa sau 7 ngày, kiểm lại sau 30 ngày | Tăng lỗi hoặc công sửa. Dừng ngay khi có sự cố nghiêm trọng |

Giữ mọi lần rà bắt buộc theo D-780, D-781, quyết định của `pr next` và audit cuối pha. Ở khung không tự thêm reviewer cho PR thường. Mỗi đích giữ chính sách riêng.

## Lát đầu ở khung

- [x] `T-5886` LOOP-CTX-005, LOOP-CTX-004. Khi giao việc từ PLAN, dùng gói context có ID, phạm vi và Gate. Thiếu ID thì tìm theo yêu cầu, thiếu file thì kiểm lại phạm vi, không tự bỏ kiểm tra. Kiểm cả mẫu giao ngắn và ca thiếu thông tin (cỡ S; files: .claude/skills/autopilot/SKILL.md, .agents/skills/autopilot/SKILL.md, framework/templates/PLAN.md, tests/test_xt_cli.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_xt_cli.ContextPackTest tests.test_skills_spec`

## Thứ tự thực hiện

1. Tuần 1. Thử lát đầu. Đồng bộ sổ theo T-5874 trước khi xếp hàng nâng. Đọc phiên bản và blueprint trên nhánh nhận, lưu ngày và SHA, ghi chưa biết nếu thiếu quyền. Không đánh dấu hoàn thành từ số lệnh.
2. Tuần 2. T-5851 thử mốc dùng lại ở hai dự án dưới đây. Mỗi thay đổi một PR. Lặp có chủ đích trong học liệu cần được phân loại khi chọn tệp, vẫn giữ phép đo gốc.
3. Tuần 2–3. T-5878 và T-5879 đo cache, chi phí rà và lỗi lọt. Kiểm nơi gọi chỉ đọc exit của `release-check`. Dùng lại `states` và `promotion`, xác nhận đúng SHA, nội dung, CI và môi trường. Thử từ chối và chờ ký đều chặn triển khai. Tách mục đã tick, có lệnh, đã chạy, duyệt tay, miễn và chưa xác minh. Không dùng lệnh luôn xanh.
4. Tuần 3. T-5875 thử AI-Launch sau khi đủ phiên bản. T-5853 diễn tập nâng và lùi layout trên bản sao X-System-in4, so thời gian, số tệp và tùy biến. T-5880 thử xem sớm trên mã thật. Chưa mở vòng trả phí.
5. Tuần 4. So từng cặp, giữ cục bộ khi cả hai cặp của dự án đạt và đủ bằng chứng. Có kết quả trái chiều thì đo thêm. D-964 mở rộng từng 2–3 nơi sau khi mẫu đạt.

Việc đã có giữ tại [PLAN ít mã](PLAN-less-code-2026-12-25.md) và [PLAN các điểm yếu](PLAN-weak-areas-2026-12-25.md). Không tạo thêm hệ thống truy xuất hay dashboard.

## Mốc và thử nghiệm ở dự án đích

Ngày 26/12, chạy `python3 scripts/xt.py reuse-check --root <bản-sao> --json` bằng khung `14751d2a`. Cả hai exit 0 và chưa có mốc. RC-005 đếm cả hai phía khối trùng, không phải số dòng có thể xóa.

| Mẫu | Điểm chọn | Nghiệm thu cụ thể |
|---|---|---|
| xboss `1d3d837d` · 3.277 dòng lặp trên 932 tệp quét | Phần chuẩn hóa dữ liệu giấy phép ở environment và kickoff | Tạo, sửa, ngày trống, lỗi lưu. Giữ endpoint và ghi chú riêng, quyền không đổi |
| dhcb `42d7aa8a` · 3.999 dòng lặp trên 1.749 tệp quét, 2.402 dòng trong gói học lập trình | Tải báo cáo ở AdminIntakePanel và AdminUsagePanel | Giữ lựa chọn 14 và 180 ngày riêng, kiểm phản hồi đảo thứ tự, 403, mất mạng và thử lại |

Đối chiếu 17 tệp VERSION trên GitHub ngày 26/12 với [sổ](../ops/registry.json) ở `14751d2a`. xboss, x-shop, X-Enterprise đã ở 3.51.0 và dhcb ở 3.50.0. Trong 526 MUST đã tick chưa ghi lệnh ở tám blueprint gốc, hotel-manager có 322 và X-Scanner có 189. Ưu tiên kiểm mẫu hai nơi, giữ ngoại lệ D-938. Không suy ra chất lượng từ tỷ lệ tick.

- x-shop thử thông báo thanh toán mô phỏng gửi lặp. X-Enterprise kiểm tính di động của lệnh. X-Company thử ca âm cho lệnh gắn nhiều ID. english-center-manager thử tranh chỗ cuối. X-Advisor kiểm hợp đồng công khai và hạn miễn.
- Sau AI-Launch, thử lần lượt dhcb và X-System-in4, X-typing và Xgold cùng Dhcb-Tools, rồi Sales-Hunter và X-Studio. Mỗi nơi một luồng chính và một ca âm trên checkout sạch. stored giữ harness theo D-964.

## Cách đo

Chọn trước sáu cặp việc liên tiếp cùng loại, rủi ro, công cụ và tiêu chí trong từng repo, hai cặp mỗi nơi ở khung, xboss và dhcb. Mỗi lần đổi một biến. Ghi cả thất bại và sửa lại. Dùng giá cùng kỳ và tách token đầu vào mới, cache ghi/đọc, đầu ra, agent phụ và rà. Tính tổng từng nhóm chia số tính năng nghiệm thu, mẫu số 0 ghi chưa xác định. Chưa gán được 70% chi phí ở cả hai phía thì chưa kết luận về chi phí.

Mục tiêu thử là giảm 30% token đầu vào mới, 20% dòng sản phẩm thêm hoặc sửa và 25% token rà tùy chọn nếu trước có phát sinh. Tính thêm dòng xóa và chênh lệch ròng, tách test và mã sinh. Hai lát dọn mã phải giảm dòng viết tay ròng. Không tăng token ra, chi phí gồm audit phân bổ, thời gian đến nghiệm thu hoặc số lỗi. Báo từng cặp và trung vị theo repo. Không dùng số byte làm số token hoặc suy rộng từ sáu cặp.

Nguồn nội bộ: [chi phí](../ops/COST-BASELINE.md), [thử nghiệm thiết kế](../ops/DESIGN-FIRST-BENCH.md), [quyết định](DECISIONS.md).

## Mở rộng theo D-981 · từ nhu cầu đến ngừng dịch vụ

[Hồ sơ đo, nguồn và ca thử](../../research/2026-12-26-process-depth.md) · [Hạn và người chặn](OPEN-TASKS.md) · [Vòng đời](../../framework/00-method/lifecycle.md). Các tham chiếu §1…4 trong task dưới đây trỏ vào hồ sơ. Đợt này bổ sung cho D-980. Mục tiêu là mỗi hạng mục áp dụng có đường từ nhu cầu đến bằng chứng và phục hồi, bao gồm cả kênh tìm thấy sản phẩm, trải nghiệm sau mua và kết thúc sử dụng.

**Lịch đề xuất.** Giữ nguyên thử nghiệm 26/12–23/01 và ngân sách đợt đầu. Từ 24/01/2027 bắt đầu T-5887 trên mốc mới, kể cả khi kết quả D-980 chưa đủ để mở rộng. Đến 06/02 chốt phạm vi, đến 06/03 ưu tiên các rủi ro P0, đến 20/03 hoàn tất thử từng kênh, 27/03 thử tích hợp, 03/04 và 26/04 đọc lại ngày 7 và 30 nếu thử đúng lịch. Ngày 30/04 xét mở rộng. Trượt lịch thì dời lần đọc theo ngày chạy thật, ghi lại hạn và lý do, không rút ngắn kỳ đo. Đợt sau dự kiến tối đa 72 vòng, mỗi Gate 1.200 giây, 0 USD dịch vụ ngoài. Hết ngân sách thì ghi phần còn treo và ước lượng lại theo số vòng thực tế.

**Điều phối.** Phiên chính giữ ma trận và quyết định phạm vi. Người thực hiện từng task giữ phép thử và chứng cứ trong PR. Chủ sản phẩm chịu trách nhiệm nguồn nội dung và chỉ số, người vận hành giữ diễn tập và mốc sau phát hành. Tối đa ba việc độc lập, một lát một PR. Trước mỗi lát đối chiếu diff và các task còn mở, cập nhật phạm vi khi cần tách nhỏ. Hạn trong sổ là mốc xét lại nếu đang bị chặn. Trường `sau` ghi đủ phụ thuộc, sổ chỉ nêu một chặn đại diện.

| Việc đã có | Dùng lại ở đợt này | Khi chưa có kết quả |
|---|---|---|
| T-5886, T-5874/5875, T-5851/5853 | Ngữ cảnh, phiên bản đích, dùng lại mã, nâng và lùi | Chỉ thử trên fixture cục bộ. Chưa đưa đích thật vào kết luận |
| T-5859, T-5864…5866, T-5870…5873, T-5885 | Nợ, phiên và tenant, sandbox, guard, kiểm CI và nâng | Tách bằng chứng mô phỏng khỏi máy thật, giữ nợ và mốc cũ |
| T-5876…5879, T-5880…5884 | Chi phí, hiệu quả rà, chất lượng thiết kế, thử thao tác | Dùng lại cùng phép đo khi khớp. Thiếu dữ liệu ghi chưa xác định |
| [Nghiệm thu kỹ thuật](../ops/DETERMINISTIC-ACCEPTANCE.md), [Design-First](../ops/DESIGN-FIRST-BENCH.md) | Kế thừa kết luận và đường lùi. Kiểm lại theo SHA khi thay đổi | Không mở lại thử nghiệm trả phí, không chuyển kết luận một phần thành đủ |

### Quy tắc nghiệm thu cho từng lát

1. T-5887 lập mốc từ tài liệu và ID, gồm cả workflow, template và skill được gọi. Một dòng cho mỗi quy trình, liên kết các ID cùng nhà, lập danh sách ID chưa được ánh xạ. Ghi riêng mục ngừng dùng, không áp dụng có lý do, miễn có hạn và chưa xác minh. Đối soát trên SHA đang xét và giải thích chênh lệch với 2.905 ID gốc.
2. Mỗi dòng có 12 phần dùng lại từ spec và bằng chứng hiện hữu. G0–G2 xác định điều kiện áp dụng, đầu vào, phân tích và quyết định. G3–G5 ghi thiết kế và trình tự triển khai. G6–G7 ghi ca biên, kiểm thử, điều kiện nghiệm thu và chứng cứ. G8 ghi cách phục hồi và chỉ số cải tiến. Liên kết đến nguồn thay vì sao chép yêu cầu.
3. Chấm theo mức cao nhất có chứng cứ liên tục. L0 xác nhận thiếu sau khi rà, L1 có yêu cầu, L2 có luồng và đầu ra, L3 làm lại được với ví dụ và tiêu chí, L4 có kiểm máy phát hiện ca sai và diễn tập phục hồi, L5 có hiệu quả lặp lại trong môi trường đại diện và theo dõi suy giảm. Ghi rõ phần cần người thử. Mức chưa biết tách khỏi L0.
4. P0 khi có nguy cơ mất dữ liệu, sai quyền, tiền, nghĩa vụ bắt buộc, hành động ngoài quyền, hỏng luồng chính hoặc không thể lùi. P1 cho trải nghiệm, khả năng tìm thấy và vận hành còn lại. P2 cho tối ưu kênh tự chọn. Nâng lên P0 theo tác động từng dự án. Mục tiêu mọi quy trình áp dụng ≥ L3, P0 ≥ L4, chỉ xét L5 cho tác động đã đo. Báo tử số đạt trên toàn bộ áp dụng, số chưa phân loại riêng. Chưa phân loại hết thì chưa kết luận bao phủ.
5. Lệnh Gate dưới đây là **đầu ra phải xây trong từng lát**. Viết ca đỏ trước, ưu tiên gọi lại bộ kiểm hiện có, tránh tạo bộ máy chấm mới. Test phải làm hỏng đầu ra có chủ đích và phát hiện đúng sai lệch. Kiểm tên tệp hoặc tìm chuỗi đơn thuần không đủ. Đính SHA, cấu hình, dữ liệu giả, lệnh, exit, đầu ra đã lọc và lần lùi. Chạy thêm cổng hiện hành, kể cả build/test gói nếu chạm starter. Đổi mục, công cụ, cấu trúc hay nghĩa vụ đích thì mở rộng phạm vi PR theo quy ước CHANGELOG, ADR và phát hành trước khi sửa. Không tự thêm cổng bắt buộc cho dự án đích.

### A. Đo và chọn đúng việc

- [x] `T-5887` Độ sâu. G0–G8 lập ma trận từ ID, quy trình không có ID và bằng chứng sẵn có. Bắt thiếu hàng, trùng, miễn hết hạn, sai SHA và kiểm tay gắn nhầm đã chạy (cỡ M; files: docs/ops/PROCESS-DEPTH.md, tests/test_process_depth.py) — Gate: `python3 -m unittest tests.test_process_depth`
- [x] `T-5888` Phạm vi. G1 kiểm 378 tổ hợp theo §1 hồ sơ, 14 ca hồ sơ, 8 ca ngành và feature theo §2. Bắt sai mức, mất ghi chú khi ghép lại và ép SEO cho CLI (cỡ M; sau: T-5887; files: framework/00-method/composition.md, tests/fixtures/process/selection/, tests/test_process_selection.py) — Gate: `python3 -m unittest tests.test_process_selection`
- [x] `T-5889` Quyền và chuẩn. G2–G8 nối nguồn, ngày hiệu lực, pháp vực, giấy phép và chủ dữ liệu với thao tác. Thử thiếu căn cứ, rút đồng ý, xóa, hạn lưu và ngoại lệ có chứng cứ (cỡ M; sau: T-5887; files: framework/16-compliance-privacy/, framework/04-standards/, tests/test_process_privacy.py) — Gate: `python3 -m unittest tests.test_process_privacy`

### B. Khép luồng sản phẩm và kỹ thuật

- [x] `T-5890` Nhu cầu và kiến trúc. G0–G5 nối vấn đề, phân khúc, lựa chọn thay thế, KPI, ưu tiên, chi phí, giả định và ADR tới spec, sơ đồ, mẫu chạy sạch và tài liệu. Thử yêu cầu mâu thuẫn, thiếu cấu hình và phụ thuộc ngừng hoạt động (cỡ M; sau: T-5887; files: framework/17-product-project/discovery-and-requirements.md, framework/05-architecture/, framework/templates/PROJECT.md, tests/test_process_discovery.py) — Gate: `python3 -m unittest tests.test_process_discovery`
- [x] `T-5891` An toàn. G4–G7 ánh xạ đe doạ sang test vai trò, cô lập tổ chức, thu hồi phiên, bí mật trong log và nguồn gốc gói. Chứng minh từ chối sau khi đổi quyền, không rò qua cache (cỡ L; exec: deep; sau: T-5889; files: framework/12-security/, framework/08-backend/authn-authz.md, tests/fixtures/process/access/, tests/test_process_access.py) — Gate: `python3 -m unittest tests.test_process_access`
- [ ] `T-5892` Dữ liệu và API. G4–G8 thử consumer cũ, tranh chỗ cuối, webhook trùng hoặc đảo thứ tự, retry sau mất mạng và migration gián đoạn. So bản ghi, sự kiện và quyền sau khôi phục (cỡ L; exec: deep; sau: T-5891; files: framework/08-backend/api-design.md, framework/09-database/, tests/fixtures/process/data/, tests/test_process_data.py) — Gate: `python3 -m unittest tests.test_process_data`
- [ ] `T-5893` Giao và phục hồi. G5–G8 nối test đơn vị, tích hợp, E2E, tải, CI, nguồn bản dựng và diễn tập canary. Cài lỗi vào bản sao, kiểm NO-GO, cảnh báo, lùi, RPO/RTO, SLO và tài liệu trực (cỡ L; exec: deep; sau: T-5892; files: framework/10-workflow/, framework/14-testing-quality/, framework/15-operations/backup-and-disaster-recovery.md, tests/test_process_delivery.py) — Gate: `python3 -m unittest tests.test_process_delivery`
- [x] `T-5894` Trải nghiệm. G3–G7 nối nghiên cứu, thương hiệu, nội dung, token, trạng thái UI đến hành vi. Thử màn nhỏ/lớn, bàn phím, đọc màn hình, mất mạng, lỗi form, cache cũ và p95. Giữ bản ghi thử tay riêng (cỡ M; sau: T-5890; files: framework/06-design-ux/task-flow-evaluation.md, framework/07-frontend/forms-and-validation.md, tests/fixtures/process/ux/, tests/test_process_ux.py) — Gate: `python3 -m unittest tests.test_process_ux`

### C. Tìm kiếm, phân phối và tăng trưởng

- [ ] `T-5895` SEO kỹ thuật. G4–G7 thử static-site, web-app công khai và riêng, CLI đối chứng. Dựng HTML và kiểm bảng URL §4, đổi slug, canonical sai, nháp lọt, sitemap thiếu và trang riêng trả dữ liệu (cỡ M; sau: T-5888, T-5891; files: framework/07-frontend/rendering-and-routing.md, framework/templates/packs/site-cms-ts/starter/test/, tests/fixtures/process/search/, tests/test_process_search.py) — Gate: `python3 -m unittest tests.test_process_search`
- [ ] `T-5896` SEO nội dung, AEO và GEO. G3–G8 thực hiện ví dụ trang giá §4. Kiểm nguồn, thực thể, liên kết ngoài, chính sách từng bot, trích sai điều kiện, dữ liệu báo cáo thiếu và mẫu số 0. Tách điểm chất lượng câu trả lời khỏi khả năng xuất hiện (cỡ M; sau: T-5895; files: framework/17-product-project/metrics-and-analytics.md, tests/fixtures/process/answers/, tests/test_process_answers.py) — Gate: `python3 -m unittest tests.test_process_answers`
- [ ] `T-5897` Địa phương và danh mục. G4–G7 kiểm địa điểm, locale hai chiều, sản phẩm, ảnh, video theo §4. Bắt sai giờ, mất liên kết ngược, giá hoặc tồn lệch và thiếu ảnh đại diện, thử làm mới cache (cỡ M; sau: T-5895; files: framework/18-cross-cutting/i18n-and-l10n.md, framework/03-industries/ecommerce.md, tests/fixtures/process/catalog/, tests/test_process_catalog.py) — Gate: `python3 -m unittest tests.test_process_catalog`
- [ ] `T-5898` ASO và mạng xã hội. G4–G8 đối chiếu mô tả, ảnh kho, thẻ chia sẻ, locale và deep link với bản thực. Bắt ảnh hứa sai, URL hỏng, thiếu ứng dụng và cộng nhầm lượt xem khác kênh (cỡ M; sau: T-5894, T-5895; files: framework/06-design-ux/store-screenshot-workflow.md, tests/fixtures/process/store/, tests/test_process_store.py) — Gate: `python3 -m unittest tests.test_process_store`
- [ ] `T-5899` Marketing, CRO và giữ chân. G0–G8 thử chiến dịch giả từ thông điệp tới kích hoạt, D7 và hủy nhận tin. Kiểm schema, ngẫu nhiên hóa, đối chứng, cỡ mẫu, sự kiện trùng, lệch phân nhóm, rút quyền và thử nghiệm thiếu lực thống kê (cỡ M; sau: T-5896, T-5898; files: framework/06-design-ux/ux-experiment-workflow.md, framework/06-design-ux/product-measurement-workflow.md, tests/fixtures/process/growth/, tests/test_process_growth.py) — Gate: `python3 -m unittest tests.test_process_growth`
- [ ] `T-5900` Giá và doanh thu. G3–G8 mô phỏng giá theo tiền tệ và thời điểm, dùng thử, đổi gói, gia hạn lỗi, hủy và hoàn tiền. Đối soát sổ, quyền và thông báo đến muộn. Chặn cấp hoặc thu hai lần (cỡ L; exec: deep; sau: T-5892, T-5897; files: framework/03-industries/saas-multitenant.md, framework/18-cross-cutting/units-time-and-money.md, tests/fixtures/process/billing/, tests/test_process_billing.py) — Gate: `python3 -m unittest tests.test_process_billing`

### D. Vận hành và kiểm chứng cuối

- [ ] `T-5901` Hỗ trợ và vòng đời. G7–G8 diễn tập tiếp nhận, phân tuyến, phản hồi, mở lại, sửa tài liệu, nâng và ngừng dịch vụ. Thử kênh lỗi, khách API cũ, xuất và xóa dữ liệu, bản sao hết hạn. Đo công hỗ trợ và tài nguyên mỗi tác vụ (cỡ M; sau: T-5893, T-5894; files: framework/15-operations/maintenance-and-lifecycle.md, framework/17-product-project/handover-and-stakeholders.md, tests/fixtures/process/support/, tests/test_process_support.py) — Gate: `python3 -m unittest tests.test_process_support`
- [ ] `T-5902` AI, dữ liệu và điều phối. G2–G8 kiểm nguồn dữ liệu, backfill, lệch phân phối, truy xuất sai, thiếu căn cứ, giới hạn công cụ, chi phí và khởi động lại. Đối chiếu cả 14 bất biến DE, giữ trạng thái chưa chạy (cỡ L; exec: deep; sau: T-5891; files: framework/13-ai-engineering/evaluation.md, docs/ops/DETERMINISTIC-ACCEPTANCE.md, tests/fixtures/process/agent/, tests/test_process_agent.py) — Gate: `python3 -m unittest tests.test_process_agent`
- [ ] `T-5903` Thử tích hợp. G6–G8 chạy ba hành trình dưới đây trên bản sao sạch. Kiểm lỗi liên tầng, so từng cặp với mốc, ghi cả mẫu hỏng, lùi và thử lại (cỡ L; exec: deep; sau: T-5899, T-5900, T-5901, T-5902; files: docs/ops/PROCESS-TRIAL.md, tests/fixtures/process/trial/, tests/test_process_trial.py) — Gate: `python3 -m unittest tests.test_process_trial`
- [ ] `T-5904` Quyết định mở rộng. G8 đối soát sau 7 và 30 ngày, đối chiếu toàn bộ ma trận và nợ. Bắt thiếu kỳ, bỏ mẫu xấu hoặc suy rộng từ fixture. Công bố giữ, lùi hoặc chưa kết luận cho từng quy trình (cỡ M; sau: T-5903; files: docs/ops/PROCESS-DEPTH.md, docs/ops/PROCESS-TRIAL.md, tests/test_process_outcome.py) — Gate: `python3 -m unittest tests.test_process_outcome`

### Ba hành trình và điều kiện kết thúc

| Bản sao hoặc fixture | Đường chính | Ca phải phát hiện và cách lùi |
|---|---|---|
| Site bài viết song ngữ | Tìm → đọc nguồn → đổi ngôn ngữ → hoàn tất tác vụ | Nháp xuất hiện hoặc câu trả lời dẫn giá cũ. Rút bản lỗi, dựng lại, kiểm URL, cache và nguồn |
| Web bán thuê bao | Trang giá → đăng ký → trả tiền giả → đổi gói → hỗ trợ → hủy | Callback trùng sau hủy, sai quyền hoặc ghi nhận sau từ chối. Dừng phát, phát lại sổ giả, đối soát và thu hồi |
| Dịch vụ nội bộ kèm CLI và agent | Nhập dữ liệu → truy vấn đúng phạm vi → xuất báo cáo → nâng và lùi | Mất kết nối giữa lượt, quyền vừa bị rút, lặp tác dụng hoặc nạp luật marketing ngoài phạm vi. Khôi phục mốc, kiểm đầu ra và chi phí |

T-5903 ghim trước một cặp cũ/mới cho mỗi hành trình, cùng dữ liệu, máy, điều kiện và tiêu chí ở đầu PLAN. Chỉ đổi quy trình đang đánh giá, tách khỏi sáu cặp D-980. Thử lại từ bản sao sạch và giữ mọi lần sai. Bất kỳ ca âm lọt, lỗi nghiêm trọng hoặc giảm chất lượng đều dừng mở rộng phần liên quan, lùi riêng và mở ca hồi quy. T-5904 báo chi phí trên tính năng đạt, thời gian, tỷ lệ mở lại, sự cố, độ sâu và nợ theo chủ/hạn. Chỉ mở rộng từng 2–3 đích theo D-964 sau khi đạt mức mục tiêu, qua điều kiện giữ, đủ hai kỳ đọc và có bằng chứng đại diện. Thiếu quyền, mẫu nhỏ, chỉ có fixture hoặc chưa có số thật thì giữ phạm vi thử. Kết quả tìm kiếm, AI trích dẫn, doanh thu và tăng trưởng là đầu ra quan sát theo kênh, không dùng làm Gate phát hành.
