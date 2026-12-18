# PLAN — Design-First: prototype giao diện và duyệt thiết kế trước backend

> Khởi tạo 2026-12-17. Quyết định: [ADR-0168](../adr/0168-design-first-product-factory.md) (D-865…D-868; phiên chính tự duyệt, ADR-0008). Yêu cầu: [SPEC](../specs/SPEC-design-first-product-factory.md). Phương pháp: [design-first-prototype-workflow.md](../../framework/06-design-ux/design-first-prototype-workflow.md). Nguồn và ngày đọc: [nghiên cứu](../../research/2026-12-17-design-first-product-factory.md).
> Task đã tick là phần PR #1270 giao, có bằng chứng `loop record`. Task còn mở là đề xuất: Gate của chúng trỏ tới test mà chính task phải viết, nên đỏ cho tới khi làm.

## Mục tiêu

- Sản phẩm mới có giao diện: prototype chạy được bằng dữ liệu tổng hợp có trước backend; người duyệt đúng bản đã trình; backend chỉ mở sau đó.
- Không thay G0–G8, không ép đường này cho việc chỉ có API hay sửa lỗi, không chọn một stack cho mọi dự án, không hạ cổng nào.
- Vòng đo 1 (lát 5) chưa đủ để kết luận ([báo cáo](../ops/DESIGN-FIRST-BENCH.md)). Mặc định do chủ quyết (D-876); lời khai "hiệu quả" chỉ theo kết quả vòng 2 và [tiêu chí chốt trước](../ops/DESIGN-FIRST-PREREG.md) (lát 7).

## Ngân sách và điểm dừng

- Lát 0–4 và 6 chỉ dùng công cụ sẵn có và dữ liệu tổng hợp: không tiêu ngân sách ngoài.
- Lát 5 (đo có đối chứng, thử trên sản phẩm thật) **chưa có ngân sách**: cần chủ dự án cấp trước khi chạy; tới lượt mà chưa có thì `loop defer`.
- Không khoá thật, cơ sở dữ liệu thật, thanh toán, email, SMS hay công cụ phân tích trong prototype. Ảnh và bản ghi thao tác không chứa dữ liệu cá nhân.
- Agent không tự ghi lời duyệt thiết kế. Im lặng không phải là duyệt.
- Không đưa skill, gói, font, ảnh, dữ liệu hay mã ngoài vào khi chưa kiểm giấy phép, commit, telemetry và quyền.
- Xét lại cả PLAN ngày 2027-01-21.

## Lát 0 — Đối chiếu với phần đã có

- [x] `T-5701` Bảng chồng lấn và xung đột với ADR-0075, ADR-0083, ADR-0144…0146, sổ giai đoạn, receipt triển khai, khoá nghiệm thu và Factory Pilot 2 (files: research/, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [x] `T-5702` Rà trường của receipt triển khai và bằng chứng nghiệm thu: đủ để tách prototype khỏi bản thật chưa; quyết dùng lại hay mở rộng bằng D-NNN (sau: T-5701; files: docs/specs/SPEC-design-first-product-factory.md, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [x] `T-5703` Xác minh giấy phép, commit và telemetry của các skill thiết kế bên ngoài đã dẫn trong nghiên cứu, từ một phiên đọc được các repo đó (files: research/2026-12-17-design-first-product-factory.md, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs`

## Lát 1 — Chọn đường và đề bài thiết kế

- [x] `T-5704` Năm đường (`design_first`, `existing_design_system`, `fast_ui_change`, `non_ui`, `uncertain`) trong skill `/factory`, câu lệnh mẫu cho bộ kiểm định tuyến (files: .claude/skills/factory/SKILL.md, .agents/skills/factory/SKILL.md, tests/test_skill_routing.py) — Gate: `python3 -m unittest tests.test_skill_routing tests.test_skills_spec`
- [x] `T-5705` Mẫu DESIGN-BRIEF thêm bản sắc sản phẩm, lựa chọn nhận diện và điều không làm (files: framework/templates/DESIGN-BRIEF.md) — Gate: `python3 -m unittest tests.test_design_quality_docs`
- [x] `T-5706` Mẫu DESIGN-OPTIONS so khác biệt thực chất về cấu trúc, tương tác và hướng thị giác; chỉ so 2–3 phương án khi hướng mới hoặc còn bất định (files: framework/templates/DESIGN-OPTIONS.md) — Gate: `python3 -m unittest tests.test_design_quality_docs`
- [x] `T-5707` Đo định tuyến giữa `/factory`, `/ui-design`, `/ux-flow`, `/ux-research` trên bộ câu lệnh giữ riêng; chỉ thêm skill khi số đo cho thấy khoảng trống (sau: T-5704; files: tests/test_skill_routing.py) — Gate: `python3 -m unittest tests.test_skill_routing`
- [x] `T-5730` Một nhà cho phương pháp: `design-first-prototype-workflow.md`, skill `/factory` rút gọn và trỏ tới, ADR-0168 và SPEC khớp hành vi máy (sau: T-5704; files: framework/06-design-ux/design-first-prototype-workflow.md, docs/adr/0168-design-first-product-factory.md, docs/specs/SPEC-design-first-product-factory.md) — Gate: `python3 -m unittest tests.test_app_loop tests.test_skills_spec`

## Lát 2 — Prototype chạy được khi chưa có backend

- [x] `T-5708` Hợp đồng prototype và bản mẫu ở gói `web-api-ts`: giả lập ở biên mạng ngoài `src/`, dữ liệu tổng hợp, kịch bản trạng thái, đối chiếu `contract/openapi.json`, không vào bản dựng (files: framework/templates/packs/web-api-ts/starter/prototype/, framework/templates/packs/web-api-ts/starter/test/, tests/test_pack_ui.py) — Gate: `python3 -m unittest tests.test_pack_ui`
- [x] `T-5709` `pnpm prototype` chạy không cần `DATABASE_URL`, chỉ loopback, kiểm `Host`; cài gói vẫn nguyên vẹn (sau: T-5708; files: framework/templates/packs/web-api-ts/starter/package.json, framework/templates/packs/web-api-ts/README.md) — Gate: `python3 -m unittest tests.test_pack_ui tests.test_packs`
- [x] `T-5711` Bài nghiệm thu trình duyệt của prototype: luồng demo, rỗng, lỗi rồi thử lại, đang tải, hai bề rộng, chặn request ra ngoài, ảnh và manifest; chạy thật ở job `pack-acceptance` (sau: T-5709; files: framework/templates/packs/web-api-ts/starter/tests_e2e/pack_prototype.py, .github/workflows/pack-web-api.yml) — Gate: `python3 -m unittest tests.test_pack_ui tests.test_pack_ci_setup`
- [x] `T-5710` Receipt của prototype: commit nguồn, digest manifest, phiên bản dữ liệu mẫu, môi trường, trình duyệt và bề rộng; không dùng chung dạng với receipt triển khai (sau: T-5702, T-5711; files: scripts/xt_design_receipt.py, tests/test_design_receipt.py) — Gate: `python3 -m unittest tests.test_design_receipt`
- [x] `T-5732` Bàn phím, focus và quét tiếp cận cho thanh báo prototype trong bài trình duyệt của gói (sau: T-5711; files: framework/templates/packs/web-api-ts/starter/tests_e2e/pack_prototype.py, tests/test_pack_prototype_a11y.py) — Gate: `python3 -m unittest tests.test_pack_prototype_a11y`

## Lát 3 — Chống giao diện đại trà

- [x] `T-5712` Tín hiệu giao diện đại trà theo ngữ cảnh trong phương pháp tinh chỉnh thị giác: câu hỏi cần đặt, lý do giữ, không tự đánh trượt (files: framework/06-design-ux/visual-refinement.md) — Gate: `python3 -m unittest tests.test_design_quality_docs`
- [x] `T-5713` Mẫu DESIGN-QUALITY-REVIEW thêm phần phản biện: tín hiệu, ngữ cảnh, giữ hay sửa, kiểm báo nhầm (files: framework/templates/DESIGN-QUALITY-REVIEW.md) — Gate: `python3 -m unittest tests.test_design_quality_docs`
- [x] `T-5714` Bộ kiểm tĩnh cho tín hiệu đại trà: mỗi luật có ca dương, ca âm và đường miễn có lý do; mặc định chỉ cảnh báo (sau: T-5712; files: scripts/xt_design_lint.py, tests/test_design_lint.py) — Gate: `python3 -m unittest tests.test_design_lint`

## Lát 4 — Duyệt, baseline và mở khoá backend

- [x] `T-5715` Đường `design_first` dùng lại cổng ADR-0106…0108: khai `Duyệt thiết kế: khách`, ba trạng thái của sổ, lệnh `stage design-*` (files: framework/06-design-ux/design-first-prototype-workflow.md, tests/test_design_gate.py) — Gate: `python3 -m unittest tests.test_design_gate`
- [x] `T-5716` Mẫu `DESIGN-BASELINE.md` cho prototype chạy được: một tệp bằng chứng, digest manifest, luồng và trạng thái mời duyệt, điều chưa chứng minh (sau: T-5715; files: framework/templates/DESIGN-BASELINE.md, framework/templates/README.md) — Gate: `python3 -m unittest tests.test_design_gate`
- [x] `T-5718` Thẻ `(design: yes)` giữ task backend, API, dữ liệu tới khi người duyệt (sau: T-5715; files: scripts/xt_design.py) — Gate: `python3 -m unittest tests.test_design_gate`
- [x] `T-5728` Thẻ `(design: prototype)`: task dựng bản đem trình không bị giữ, kể cả khi kèm `ui: yes`; test luồng đầu-cuối (D-865; sau: T-5718; files: scripts/xt_design.py, tests/test_design_gate.py) — Gate: `python3 -m unittest tests.test_design_gate`
- [x] `T-5729` Bộ đọc PLAN coi `after: T-NNN` là liên kết hỏng; làm trên máy mà cổng commit chạy hết mọi lớp test trong hạn hook (D-866, D-868; files: scripts/xt.py, tests/test_xt_core.py) — Gate: `python3 -m unittest tests.test_xt_core.TaskDagTest.test_after_key_is_a_bad_link`
- [x] `T-5717` Nhận xét của người duyệt thành task hoặc quyết định có mã; mẫu ghi "yêu cầu sửa" khi sổ không có trạng thái từ chối (sau: T-5716; files: framework/templates/DESIGN-BASELINE.md, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [x] `T-5731` Kiểm lệch bằng máy giữa mã giao diện hiện tại và `sources` của manifest đã duyệt (F-157; cần D-NNN chọn băm nguồn, so ảnh hay cả hai; sau: T-5710; files: scripts/xt_design_receipt.py, tests/test_design_receipt.py) — Gate: `python3 -m unittest tests.test_design_receipt`

## Lát 5 — Đo có đối chứng (cần ngân sách)

- [x] `T-5719` Bộ đề tối thiểu hai loại sản phẩm, hướng tới sáu: đề bài, dữ liệu mẫu, bề rộng, giấy phép ghim; tách tập giữ riêng (sau: T-5701; files: tests/fixtures/design_first/, tests/test_design_first_bench.py) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5720` Chạy cặp đối chứng lát dọc cũ và Design-First: cùng đề bài, stack, ngân sách model, môi trường, bề rộng; chấm mù khi làm được (cần người: ngân sách; sau: T-5719; files: docs/ops/DESIGN-FIRST-BENCH.md, tests/test_design_first_bench.py) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5721` Thử trên ít nhất hai sản phẩm thật: ghi kết quả, giới hạn, chỗ hỏng, quyết giữ, sửa hay lùi (cần người: chọn sản phẩm; sau: T-5720; files: docs/ops/DESIGN-FIRST-BENCH.md) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5722` Ghi nhớ thiết kế theo dự án: pattern đã duyệt, đã bác và lỗi tái diễn; không lưu dữ liệu nhạy cảm (sau: T-5721; files: framework/06-design-ux/design-first-prototype-workflow.md, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [x] `T-5723` Chi phí và token của đường Design-First so với lát dọc; chỉ bật mặc định phần có số đối chứng (sau: T-5720; files: docs/ops/DESIGN-FIRST-BENCH.md) — Gate: `python3 -m unittest tests.test_design_first_bench`

## Lát 6 — Tích hợp và phát hành

- [x] `T-5724` Installer, mục lục và ví dụ của các gói khác ngoài `web-api-ts` theo hợp đồng prototype (sau: T-5708; files: scripts/install.py, framework/templates/packs/, tests/test_install_pack.py) — Gate: `python3 -m unittest tests.test_install_pack tests.test_packs`
- [x] `T-5725` Yêu cầu có ID trong module `06-design-ux` cho đường Design-First và ghi chú di trú cho dự án đích (sau: T-5721; files: framework/06-design-ux/design-system-and-tokens.md, CHANGELOG.md) — Gate: `python3 scripts/xt.py validate`
- [x] `T-5726` Rà độc lập cuối chương trình: tài liệu, skill, máy khoá, starter; sổ audit sạch (sau: T-5724, T-5725; files: docs/ops/AUDIT-STATUS.md) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md`
- [x] `T-5727` Cắt bản sau lát 7: mặc định của `/factory` do chủ quyết (D-876, thay cho quyết định dựa trên số lát 5); lời khai về hiệu quả chỉ theo kết quả vòng 2 và tiêu chí chốt trước (sau: T-5726, T-5739; files: VERSION, CHANGELOG.md) — Gate: `python3 scripts/xt.py release-check`

## Lát 7 — Nâng năng lực Design-First và đo lại (D-876, D-877)

Chủ dự án quyết đặt Design-First làm mặc định và chứng minh hiệu quả bằng cách nâng năng lực cho nó. Vòng 1 cho thấy chỗ kém của chính đường này: chi phí cao hơn 43–71 %, dấu chân lớn hơn, lớp giả lập bị để lại trong sản phẩm, và phép đo chạy một đoạn lời giao chứ không phải đường của khung. Lát này sửa các điểm đó, đo lại bằng đường của khung với tiêu chí chốt trước ([DESIGN-FIRST-PREREG](../ops/DESIGN-FIRST-PREREG.md)), và chỉ khai điều đo được. Trần chi: 85 USD cho cả lát 5 và lát 7 (D-877).

- [x] `T-5733` Tiêu chí chốt trước cho vòng đo lại: mẫu, ngưỡng E1–E5, điều kiện lùi, quy tắc giữ phép đo sạch (files: docs/ops/DESIGN-FIRST-PREREG.md, tests/test_design_first_bench.py) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5734` Bộ giả lập biên mạng dùng lại của khung: một tệp nhỏ có công tắc `?scenario=` (có dữ liệu, rỗng, lỗi, chậm, chập chờn), chỉ bật khi cờ tường minh và tắt ở production, để agent không viết lại 190–255 dòng mỗi lần (sau: T-5733; files: framework/templates/prototype-kit/, framework/06-design-ux/design-first-prototype-workflow.md, tests/test_design_first_kit.py) — Gate: `python3 -m unittest tests.test_design_first_kit`
- [x] `T-5735` Chế độ gọn và chặn mở rộng phạm vi: tính năng nhỏ (≤ 2 API) gộp hợp đồng vào một tệp ngắn, đọc trang anh em trước khi dựng, không refactor trang cũ trong lát prototype, ngân sách dấu chân, dừng khi gần trần lượt (sau: T-5734; files: framework/06-design-ux/design-first-prototype-workflow.md, tests/test_design_first_docs.py) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [x] `T-5736` Mặc định ở `/factory`: `design_first` là đường chọn cho mọi việc có giao diện không tầm thường, `existing_design_system` thành biến thể gọn của nó, cổng duyệt giữ theo D-870; ADR-0169 và SPEC khớp (sau: T-5735; files: .claude/skills/factory/SKILL.md, .agents/skills/factory/SKILL.md, docs/adr/, docs/specs/SPEC-design-first-product-factory.md, tests/test_skill_routing.py) — Gate: `python3 -m unittest tests.test_skill_routing tests.test_skills_spec tests.test_design_first_docs`
- [x] `T-5737` Hai đề tổng hợp mới chưa từng dùng, các yêu cầu đổi giữa chừng đã soạn sẵn cho mọi cặp của vòng 2, và **chấm thị giác** (D-878): bộ chụp ảnh từng trạng thái ở hai bề rộng cộng khung hình theo thời gian và video cho chuyển động chính, người chấm xem ảnh và khung hình rồi chấm tiêu chí thị giác và chuyển động có thang riêng; ghi vào tiêu chí chốt trước TRƯỚC khi chạy cặp đầu tiên (sau: T-5736; files: tests/fixtures/design_first/, tests/test_design_first_bench.py) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5738` Chạy vòng 2 (thực hiện: sáu cặp trên đề mới; ba cặp sản phẩm thật bỏ theo D-880): chín cặp (ba trên sản phẩm thật theo D-875, sáu trên đề mới), nhánh B′ theo đường của khung, chấm mù, đo cả yêu cầu đổi giữa chừng; dừng khi tổng ước tính chạm 85 USD (cần người: ngân sách đã cấp ở D-877; sau: T-5737; files: docs/ops/design-first-bench-round2.json) — Gate: `python3 -m unittest tests.test_design_first_bench`
- [x] `T-5739` Báo cáo vòng 2 theo đúng tiêu chí chốt trước: mọi cặp, tiêu chí nào qua hoặc trượt, khai "hiệu quả" hoặc "chưa chứng minh", cập nhật các câu về hiệu quả ở phương pháp, ADR và SPEC cho khớp (sau: T-5738; files: docs/ops/DESIGN-FIRST-BENCH.md, framework/06-design-ux/design-first-prototype-workflow.md) — Gate: `python3 -m unittest tests.test_design_first_bench tests.test_design_first_docs`

## Điều kiện chuyển lát

Lát 0 trước mọi thay đổi dạng receipt (T-5710, T-5731). Lát 5 trước mọi câu khẳng định về hiệu quả của vòng 1. Lát 6 sau khi có kết quả thử trên sản phẩm thật. Lát 7: T-5733 trước mọi lượt đo của vòng 2 và không sửa sau đó; T-5738 sau T-5737; T-5727 sau T-5739.
