# Design-First: prototype giao diện và duyệt thiết kế trước backend

Ngày đối chiếu: **2026-12-17**. Quyết định **D-865, D-866, D-867, D-868**;
[ADR-0168](../docs/adr/0168-design-first-product-factory.md);
[phương pháp](../framework/06-design-ux/design-first-prototype-workflow.md);
[SPEC](../docs/specs/SPEC-design-first-product-factory.md).
Tiếp nối [năng lực thiết kế frontend](2026-12-07-frontend-design-capability.md),
[ba chuyên môn từ stored](2026-12-08-stored-ui-ux-skills.md) và
[catalog UI/UX](2026-12-08-ui-ux-specialist-catalog.md).

Mức bằng chứng dùng trong ghi chú: **đã chạy** (có lệnh và exit code trong PR #1270), **đã đọc nguồn** (URL và ngày),
**chưa xác minh** (nêu lý do). Chưa có lần thử có đối chứng nào; không số nào dưới đây là số đo hiệu quả.

## 1. Kết luận

1. Khung không thiếu skill thiết kế. Thiếu một đường nối các phần đã có: dựng prototype chạy được, cho người duyệt
   đúng bản đó, rồi mới làm backend.
2. Cổng duyệt thiết kế ADR-0106…0108 dùng lại được nguyên vẹn. Cần thêm đúng hai thẻ PLAN: `design: yes` để giữ
   backend, `design: prototype` để task dựng bản trình không bị chính cổng giữ.
3. Giả lập phải đặt ở biên mạng, ngoài mã sản phẩm. Đặt trong mã sản phẩm thì bản được duyệt không phải mã sẽ chạy
   và mã giả lập lọt vào bản phát hành.
4. Ảnh chụp, bộ quét tiếp cận, lời duyệt và thử với người dùng trả lời bốn câu hỏi khác nhau. Không cái nào thay cái nào.

## 2. Rà bản đầu của PR #1270 (đã chạy)

Đối chiếu tài liệu của PR với hành vi thật của `scripts/xt_design.py` và bộ đọc PLAN ở `scripts/xt.py`.

| Phát hiện | Cách thấy | Xử lý |
|---|---|---|
| Kẹt vòng: task prototype gắn `(ui: yes)` bị chính cổng duyệt giữ | Dựng PLAN mẫu, `loop record` task prototype trả exit 2 khi sổ chưa có bản trình | Thẻ `design: prototype` (D-865) |
| `after: T-NNN` không phải khoá máy đọc (`PLAN_LINK_KEY_RE` chỉ nhận `sau`, `files`) nên bị bỏ qua lặng lẽ; có ở bảy tệp | `git grep` trên bản đầu; phân tích một dòng PLAN mẫu cho `after` rỗng | Sửa tài liệu thành `sau:`, test cấm `after:` trên dòng task của mẫu; chặn bằng máy đã quyết (D-866) và thực thi ở T-5729 (D-868): `after: T-NNN` thành liên kết hỏng |
| Test mới gọi `loop init` hai lần và kỳ vọng sai | `python3 -m unittest tests.test_design_gate` đỏ | Viết lại thành ba test luồng |
| ADR-0168 thiếu dòng `- **Trạng thái:**` | `tests.test_app_loop.AdrsTest.test_real_repo_adrs` đỏ | Viết lại theo mẫu ADR của repo |
| Tài liệu kể các trạng thái `rejected`, `superseded`, `changes_requested`; sổ chỉ có ba | Đọc `STATUSES` | Sửa tài liệu theo máy |
| Tài liệu nói dùng `design-reopen` sau khi duyệt; lệnh chỉ chạy khi đang chờ | Đọc `reopen()` | Sau duyệt: sửa, commit, `design-submit` lại |
| Tài liệu nói "artifact đổi là khoá"; máy chỉ băm một tệp bằng chứng | Đọc `_drift()` | Nói rõ giới hạn; baseline ghi digest của manifest |
| Starter: test đặt ở `tests/` trong khi vitest quét `test/**`; `pnpm test` không chạy chúng | Đọc `vitest.config.ts` | Chuyển vào `test/` |
| Starter: mã giả lập trong `src/`, vào `dist/app.tgz`, bật bằng `?prototype=1` trên production | Đọc `scripts/build.ts`, `src/notes-ui.ts` | Chuyển ra `prototype/` (D-867) |
| Starter: thông báo "Đang đăng nhập…" bị đổi thành "Đang tải ghi chú…" | So `app.js` với `main` | Trả mã sản phẩm về `main` |
| Mẫu DESIGN-OPTIONS: hàng tiêu đề bốn cột, hàng phân cách ba cột | Đọc tệp | Sửa |
| `PROGRESS.md` 8.922 ký tự, trần 8.800 | `xt.py checks` | Rút gọn |

## 3. Dữ kiện từ nguồn sống (đã đọc nguồn, 2026-12-17)

| Chủ đề | Dữ kiện | Nguồn | Dùng ở |
|---|---|---|---|
| Bảo vệ prototype | Trang đăng 2016-10-18: "You must protect access to your prototype with a password."; "Do not just copy prototype code into production."; "The code in a prototype does not need to meet the same standards as production code." Trang không nói gì về dữ liệu thật | [GOV.UK Service Manual](https://www.gov.uk/service-manual/design/making-prototypes) | Hợp đồng prototype điều 6, 7 |
| Giả lập ở tầng mạng | "Mock Service Worker (MSW) is an API mocking library for browser and Node.js."; "MSW uses the Service Worker API to intercept actual production requests on the network level."; "a single source of truth for your API mocks across your entire stack". Trang không nói về OpenAPI hay lệch hợp đồng | [mswjs.io/docs](https://mswjs.io/docs/) | D-867. Starter tự thay `fetch`, không thêm phụ thuộc |
| DNS rebinding | CVE-2025-24010: server phát triển của Vite thiếu kiểm `Host`, trang lạ đọc được nội dung | [GHSA-vg6x-rcgg-rjx6](https://osv.dev/vulnerability/GHSA-vg6x-rcgg-rjx6) | Server prototype kiểm `Host`, sai trả 421 |
| Tên miền dành riêng | RFC 6761 (02/2013) §6.2 `test.`, §6.5 `example.` cùng `example.com`, `.net`, `.org` | [RFC 6761](https://www.rfc-editor.org/rfc/rfc6761.html) | Tài khoản demo `demo@example.test` |
| Lưu ở trình duyệt | Không lưu mã phiên hay dữ liệu nhạy cảm trong localStorage | [OWASP HTML5 Security](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html) | Giả lập chỉ lưu ghi chú tổng hợp; mã phiên demo là hằng số, không lưu |
| Kiểm tiếp cận tự động | "Automated accessibility tests can detect some common accessibility problems"; "many accessibility problems can only be discovered through manual testing" | [Playwright](https://playwright.dev/docs/accessibility-testing) | Bốn loại bằng chứng |
| So ảnh | Kết quả so ảnh khác nhau theo hệ điều hành và trình duyệt | [Playwright](https://playwright.dev/docs/test-snapshots) | Không dùng so ảnh làm bằng chứng duy nhất |
| Chuẩn tiếp cận | WCAG 2.2 là W3C Recommendation, bản hiện hành 2024-12-12. WCAG 3.0 là Working Draft (2026-09-10), chưa dùng làm yêu cầu | [WCAG 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/) · [WCAG 3.0](https://www.w3.org/TR/2026/WD-wcag-3.0-20260910/) | Tham chiếu của mẫu review |
| Heuristic khả dụng | Mười heuristic của NN/g; bài cập nhật 2024-01-30 | [NN/g](https://www.nngroup.com/articles/ten-usability-heuristics/) | Tham chiếu khi phản biện; không thay thử với người dùng (kết luận của khung) |
| Độ trung thực của prototype | Bài 2016-12-18 về prototype độ trung thực thấp và cao | [NN/g](https://www.nngroup.com/articles/ux-prototype-hi-lo-fidelity/) | Tham chiếu cho việc so 2–3 phương án nhẹ |
| Chạy TypeScript trực tiếp | Bỏ kiểu (type stripping) bật mặc định từ Node 22.18.0 và 23.6.0, ổn định từ 24.12.0 và 25.2.0 | [Node.js](https://nodejs.org/api/typescript.html) | `node prototype/server.ts` không cần bước dựng |
| Lỗ hổng Vite từng làm đỏ `pack-npm-audit` | GHSA-p4f5-76q4-ffq7 (CVE-2026-140097, Critical 9.1); bản vá 8.3.7, 8.2.5, 8.1.7, 7.3.8, 6.4.6. Starter kéo Vite qua vitest 5.1.2 | [GitHub Advisory](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) | Đã xử lý ở PR #1272 (ghim vite 8.3.8), có trong bản 3.43.0; xem §6 |

Không tìm thấy trong nguồn chính thức: quy tắc của GOV.UK về dữ liệu thật trong prototype; hướng dẫn của NN/g về ký
duyệt thiết kế; hướng dẫn của MSW về đối chiếu OpenAPI. Ba điều đó trong phương pháp là quyết định của khung.

## 4. Chưa xác minh

- Giấy phép, commit và trạng thái bảo trì của các skill thiết kế bên ngoài (Anthropic `frontend-design`, Vercel
  `web-design-guidelines`, Taste, Impeccable, Google Design.md): đã tra ngày 2026-12-17 ở [mục 9](#9-skill-thiết-kế-bên-ngoài-giấy-phép-commit-telemetry-t-5703),
  còn các điểm chưa chắc nêu ở đó (đặc biệt "Taste" và việc tên nào là nguồn đã dẫn). Khung không đưa mã hay tài sản
  nào từ các nguồn đó vào.
- [OpenAI Frontend prompt](https://developers.openai.com/api/docs/guides/frontend-prompt) và
  [Vercel Web Interface Guidelines](https://vercel.com/design/guidelines): chỉ xác nhận trang tồn tại, chưa đối
  chiếu nội dung với phương pháp.
- Hiệu quả của đường Design-First so với lát dọc: chưa đo.

## 5. Chống giao diện đại trà

Ba lớp, lớp sau không thay lớp trước:

1. **Tín hiệu:** bố cục và câu chữ dùng được cho mọi sản phẩm, thẻ lặp, gradient không lý do, chuyển động không mục
   đích, nội dung giữ chỗ. Tín hiệu để đặt câu hỏi, không tự đánh trượt; pattern phổ biến được giữ khi hợp tác vụ.
2. **Phản biện theo đề bài:** người dùng, việc cần làm, nội dung thật, mật độ, thương hiệu, bề rộng, tương tác. Tách
   lỗi chức năng khỏi sở thích.
3. **Người đánh giá:** người duyệt độc lập hoặc thử tác vụ với người dùng. Điểm tự chấm của agent không phải bằng chứng.

Nội dung đã vào [tinh chỉnh thị giác §6](../framework/06-design-ux/visual-refinement.md#6-phản-biện-giao-diện-generic)
và ba mẫu DESIGN-BRIEF, DESIGN-OPTIONS, DESIGN-QUALITY-REVIEW; test `tests.test_design_quality_docs` giữ các mục đó.

## 6. Việc ngoài phạm vi PR đã thấy

- `pack-npm-audit` từng đỏ trên mọi nhánh vì lỗ hổng Vite ở §3. Lỗ hổng chỉ khai thác được khi server phát triển của
  Vite mở ra mạng; starter chỉ dùng Vite qua vitest. Đã xử lý ở PR #1272 (ghim vite 8.3.8, GHSA-p4f5-76q4-ffq7), có
  trong bản 3.43.0; không còn việc riêng cho lỗ hổng này.
- Kiểm lệch mã giao diện bằng máy, receipt riêng cho prototype, bộ kiểm tĩnh và lần thử có đối chứng:
  [PLAN](../docs/autopilot/PLAN-design-first-product-factory.md).

## 7. Đo lường đề xuất

Tối thiểu hai loại sản phẩm trước, sáu loại khi có ngân sách (SaaS có bảng điều khiển, giáo dục, bán hàng, nội dung,
quản trị nhiều dữ liệu, di động). Hai nhánh dùng cùng đề bài, stack, ngân sách model, môi trường, dữ liệu mẫu và bề
rộng; chạy lặp; chấm mù khi làm được. Đo: thời gian tới prototype và tới lúc duyệt, thời gian chờ người, số vòng sửa,
tỷ lệ hoàn thành tác vụ, lỗi giao diện lọt, chi phí. Cổng cứng đỏ thì không gộp điểm.

## 8. Bảng chồng lấn và xung đột với phần đã có

Đã đọc nguồn trong repo ngày 2026-12-17 (số dòng là số dòng của tệp ở HEAD `4cbee7b3` cộng thay đổi chưa commit của nhánh). Mỗi hàng một đối tượng.

| Đối tượng | Nó làm gì (nguồn đã đọc) | Chồng lấn với Design-First | Xung đột? | Cách xử |
|---|---|---|---|---|
| 1. [ADR-0075](../docs/adr/0075-end-to-end-factory.md) và [ADR-0083](../docs/adr/0083-factory-lifecycle-flow.md) | 0075 dòng 64–68: đơn vị thành công là ý tưởng tới bản dev có receipt, "không câu hỏi nào cho người"; dòng 78–81: agent ký phát hành và duyệt giai đoạn ở mọi quy mô; dòng 85–87: bộ nghiệm thu do agent khác viết, khoá bằng digest. Dòng 6–7: triển khai còn dở. 0083 dòng 18–23: bảng bốn mốc (thiết kế và đặc tả review ở một commit trước khi viết tính năng; MVP chạy nghiệm thu trước và sau khi viết mã); dòng 13–16: `xt_flow.py` đọc trạng thái, không thêm sổ | Cùng khúc "ý tưởng tới MVP". Mốc đầu của 0083 (dòng 20) đã đòi chốt thiết kế ở một commit; Design-First thêm prototype chạy được và lời duyệt của người ở khúc đó | **Có, một điểm.** 0075 dòng 64 đặt "không câu hỏi nào cho người" trên đường tới bản dev; cổng duyệt thiết kế chỉ người duyệt, kể cả khi `stage_approval: agent` (`scripts/xt_design.py` dòng 1–13), và phương pháp Design-First bảo khai `Duyệt thiết kế: khách` cho đường `design_first` (`design-first-prototype-workflow.md` dòng 32–33). Dự án khai thì `/factory` dừng chờ người trước backend. Chưa có D-NNN nói khai hay không là mặc định của `/factory` | Dùng lại hai ADR, để nguyên. Điểm xung đột ghi ở danh sách dưới, cần D-NNN trước khi sửa skill `factory` |
| 2. ADR-0144, ADR-0145, ADR-0146 bản UI/UX ([0144](../docs/adr/0144-ui-design-capability.md), [0145](../docs/adr/0145-focused-ui-ux-skills.md), [0146](../docs/adr/0146-project-specific-ui-ux-catalog.md)) | 0144 dòng 30–45: skill `/ui-design`, phương pháp ở `interface-design-workflow.md`, `/ui-verify` tái dùng test; 0145 dòng 29–35: `/ui-system`, `/ui-motion`, `/ux-flow`; 0146 dòng 28–30: thêm 19 skill, tổng 24 skill UI/UX, chọn theo dự án | Design-First dùng các skill này để dựng prototype; không thêm skill thiết kế mới. ADR-0168 dòng 5 và 9 dẫn tường minh ADR-0146 (catalog) và nhắc `/ui-design` (năng lực của ADR-0144 bản UI) | Không về nội dung. **Va số có từ trước:** hai tệp cùng mang số 0144 là `0144-ui-design-capability.md` (D-774) và `0144-guard-git-write-options-closed-list-line-ceiling.md` (T-5330, dòng 1). `README.md` dòng 514, `PROGRESS.md` dòng 13 và nhiều chỗ khác viết "ADR-0144" không phân biệt | Dùng lại. Design-First dẫn bản `0144-ui-design-capability.md`. Va số nằm ngoài phạm vi T-5701, không sửa; trích dẫn luôn kèm tên tệp |
| 3. Sổ giai đoạn ([ADR-0058](../docs/adr/0058-product-stages-machine-lock.md)), lệnh `stage`, cổng duyệt thiết kế [ADR-0106](../docs/adr/0106-client-design-approval-gate.md)/[0107](../docs/adr/0107-design-approval-bound-to-evidence-hash.md)/[0108](../docs/adr/0108-design-gate-guard-and-sticky-declaration.md), `scripts/xt_design.py` | 0058: sổ `STAGE.json`, ba giai đoạn, chỉ người `stage approve`. 0106 quyết định 3 và 5: sổ riêng `DESIGN.json` (`STATUSES` dòng 28), khoá task `ui: yes`; dòng 3 đã ghi ADR-0168 bổ sung quyết định 5. 0107: gắn lời duyệt với SHA-256 tệp bằng chứng. 0108: dòng khai không nới được khi sổ đã có. `xt_design.py` dòng 52–53 đã nhận thẻ `design:` và `prototype`; hàm `lock_reason` dòng 364; lệnh `design-submit` ở `scripts/xt.py` dòng 23280 | Đây là nền của Design-First; ADR-0168 dòng 22 quyết định dùng lại nguyên cổng, không thêm sổ hay trạng thái | Không phát hiện xung đột. Sổ thiết kế tách khỏi `STAGE.json` theo 0106 (phương án "gắn vào STAGE.json" đã bị loại). Giới hạn đã biết: máy chỉ băm một tệp bằng chứng (§2 của ghi chú này) | Dùng lại. Chỉ thêm thẻ `design:` ở PLAN (đã có trong mã, D-865) |
| 4. Receipt triển khai (`scripts/xt_deploy.py`, `scripts/xt.py`) | Sổ `docs/ops/DEPLOYS.json` (`xt.py` dòng 15154). `dev_receipt` (`xt_deploy.py` dòng 272–296) có các trường: `env`, `subject`, `artifacts`, `started`, `previous_digest`, `url`, `deploy`, `rollback`, `smoke`, `served_digest`, `runner`, `session`. `subject` bị kiểm chặt: đúng ba khoá `head`, `content`, `digest` (`xt.py` dòng 15774–15782) | Cả hai đều ghi "đúng bản nào". Prototype cần thêm: nguồn giao diện, manifest ảnh, phiên bản dữ liệu mẫu, trình duyệt, bề rộng | **Thiếu trường, chưa phải mâu thuẫn.** Receipt không có trường nào nói "đây là prototype"; `env` là tên môi trường cấu hình (`xt_deploy.py` dòng 837), không phải loại bản. Không có trường dữ liệu mẫu, trình duyệt, bề rộng. Thêm khoá vào `subject` bị `_deploy_subject_ok` từ chối vì so bằng đúng tập khoá. PLAN dòng 40 (T-5710) đã nghiêng về dạng riêng nhưng T-5702 chưa quyết | Chưa quyết, đầu vào của T-5702: (a) dùng lại receipt, ghi loại bản ở `env` riêng; (b) mở rộng `subject` kèm sửa bộ kiểm; (c) receipt riêng (T-5710). Quyết bằng D-NNN |
| 5. Khoá nghiệm thu (`scripts/xt_acceptance.py`) | Dòng 1: "Kiểm phạm vi nghiệm thu đã review trước khi triển khai, dùng một commit Git làm mốc". `check` (dòng 74–103): mốc phải là SHA đầy đủ của commit và là tổ tiên của `HEAD`, kết quả `changed` hoặc `unchanged`; `main` (dòng 106–119) trả exit 1 khi có thay đổi. `verify` (dòng 391–424): đọc `docs/autopilot/ACCEPTANCE.json` (dòng 122), báo "File chưa thuộc khoá" và "SPEC đã Approved trong PLAN chưa có khoá" (`required_specs` dòng 329–349) | Cùng nguyên tắc "chốt trước, so sau" bằng commit. Design-First chốt thiết kế bằng `DESIGN.json`, nghiệm thu chốt tệp kiểm thử bằng `ACCEPTANCE.json`. Hai sổ độc lập | Không phát hiện xung đột ở mã. **Chưa xác minh:** test của prototype (`test/prototype.test.ts`, `tests_e2e/pack_prototype.py`) có rơi vào `acceptance_paths` của dự án đích hay không; khoá này là cấu hình từng dự án (`_inputs` dòng 359–361), chưa đọc cấu hình dự án đích nào. Nếu rơi vào mà chưa khoá thì `verify` báo "File chưa thuộc khoá" | Để nguyên. Prototype là mã trình, không thay bộ nghiệm thu; ghi rõ ở T-5702 |
| 6. Factory Pilot 2 | Tìm bằng `grep -rn "Pilot 2" docs framework research`: chỉ có `docs/autopilot/PLAN-factory-e2e.md` dòng 101, task `T-3863` "Pilot 2: ý tưởng → bản dev → checklist → production tự host; so với pilot 1", chưa làm (`[ ]`), Gate `test -s docs/ops/FACTORY-PILOT-2.md`; tệp đó chưa tồn tại. `docs/specs/SPEC-factory-intake.md` dòng 90 nhắc khuôn báo cáo pilot. Pilot 1 đã có: `docs/ops/FACTORY-PILOT-1.md` (T-3847, dòng 71 của PLAN). ADR-0075 dòng 108 đòi hai báo cáo pilot. ADR-0083 dòng 27–28 nhắc pilot sửa chữa ([ghi chú](2026-11-20-factory-repair-pilot.md)) | Không chồng lấn hôm nay. Nếu Pilot 2 chạy sau Design-First, nó đi qua `/factory` nên gặp cổng duyệt thiết kế | Không phát hiện xung đột; điều kiện chạy của T-3863 (sau T-3860, T-3862, T-3865) không nhắc Design-First | Để nguyên. Ghi vào PLAN của Pilot 2 khi tới lượt: chạy có cổng thiết kế hay không phải nêu rõ, vì chỉ người duyệt được |
| 7. Phương pháp và SPEC của chính Design-First ([phương pháp](../framework/06-design-ux/design-first-prototype-workflow.md), [SPEC](../docs/specs/SPEC-design-first-product-factory.md)) | Phương pháp dòng 26–33: năm đường, khai `khách`; dòng 133: bảng bốn loại bằng chứng, bản thật gồm CI, nghiệm thu, receipt. SPEC dòng 65: kịch bản nghiệm thu; dòng 110: câu hỏi mở số 4 về receipt. ADR-0168 dòng 46–49: mục đề xuất chưa chấp nhận, gồm "receipt riêng cho prototype" | Chỉ để kiểm tự nhất quán | Không phát hiện mâu thuẫn. Câu hỏi mở số 4 của SPEC khớp hàng 4 ở trên; ADR-0168 chưa chấp nhận receipt riêng nên không mâu thuẫn với việc T-5702 còn mở | Để nguyên. T-5702 và T-5710 cập nhật SPEC và ADR khi có D-NNN |

### Xung đột cần quyết

- **Đường tới bản dev "không người" (ADR-0075 dòng 64) và duyệt thiết kế chỉ người.** Phương án: (a) `/factory` mặc định `Duyệt thiết kế: không` cho dự án tự dùng, `khách` khi có khách hoặc hợp đồng đòi; (b) mặc định `khách` cho mọi sản phẩm có giao diện và coi lần duyệt là một việc người ở đầu; (c) cho prototype trình cùng bản dev rồi duyệt sau, giữ khoá backend. Dữ kiện: cổng đã có và không cho agent duyệt (`xt_design.py` dòng 1–13); ADR-0075 dòng 82–84 gom việc người về một checklist sau bản dev. Chưa có D-NNN; cần trước khi sửa skill `factory`.
- **Receipt không phân biệt prototype với bản thật.** Ba phương án ở hàng 4. T-5702 quyết; không quyết ở đây.
- **Va số ADR-0144.** Có từ trước, ngoài phạm vi. Không sửa; bản Design-First dẫn là `0144-ui-design-capability.md`.
- **Pilot 2 chưa có.** Không xung đột; chỉ cần ghi điều kiện cổng thiết kế khi lập PLAN cho T-3863.
- **Khoá nghiệm thu và test prototype:** không phát hiện xung đột ở mã; phần phạm vi `acceptance_paths` của dự án đích là chưa xác minh (không có dự án đích nào được đọc ở phiên này).

## 9. Skill thiết kế bên ngoài: giấy phép, commit, telemetry (T-5703)

Tra ngày **2026-12-17** bằng `researcher` (chỉ đọc; không clone, không chạy mã, không sửa tệp). Mức bằng chứng: **API** =
JSON của GitHub hoặc npm tải trực tiếp; **WF** = WebFetch, tức một mô hình nhỏ tóm tắt tệp raw, nên "không thấy mạng" là
lời tóm tắt chứ chưa phải đọc từng dòng. Khung **không đưa mã hay tài sản nào** của các nguồn này vào.

| Nguồn | Giấy phép | Commit mới nhất tra được | Mạng, hook, telemetry thấy trong mã | Mức |
|---|---|---|---|---|
| Anthropic `frontend-design`: [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/frontend-design) và [plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/frontend-design) | Apache-2.0 theo `LICENSE.txt` trong skill; repo skills không có LICENSE gốc (API trả 404) | Skill `41bbe19d` (2026-09-03); plugin `30202c76` (2026-10-26) | Không thấy mạng, hook hay khoá | API, WF |
| Vercel `web-design-guidelines`: [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) | MIT chỉ theo một chữ "MIT" ở README; **không có tệp LICENSE** (API 404), `package.json` và SKILL.md không khai trường `license` | `53b6e3dd` (2026-11-09) | SKILL.md ghi "Do not fetch rules from the network"; không script cài đặt | API, WF |
| Vercel [web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) (nội dung) và trang [vercel.com/design/guidelines](https://vercel.com/design/guidelines) | Repo MIT (API); trang không nêu giấy phép nội dung | `434b7f91` (2026-10-05), đúng SHA mà SKILL.md ghim | Chưa đọc mã (repo nội dung) | API, WF |
| "Taste": ứng viên [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | MIT (API, tệp LICENSE) | `952435f6` (2026-11-26); `pushed_at` muộn hơn nên có nhánh khác mới hơn, chưa xem | `SKILL.md` khai hook `Stop` chạy lệnh shell (timeout 600 s); `photos.mjs` gọi Wikimedia Commons và picsum.photos; README có liên kết affiliate; không thấy analytics trong 5 script đã đọc | API, WF |
| Impeccable: [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | Apache-2.0 (API); riêng `consent-rules.js` là **MPL-2.0**, phông SIL OFL 1.1 (`NOTICE.md`) | `476a2f7f` (2026-12-17); bản ổn định 4.13.16, có bản beta 4.13.19 | Có telemetry và kiểm tra cập nhật hằng ngày; ba hook (SessionStart, PostToolUse, Stop) chạy nhị phân tải từ GitHub Releases (kiểm SHA-256); extension Chrome gửi dữ liệu trang tới máy chủ của họ và nhà cung cấp AI; có hệ tài khoản | API, WF |
| Google DESIGN.md: [google-labs-code/design.md](https://github.com/google-labs-code/design.md) | Apache-2.0 theo tệp LICENSE; gói npm 0.5.0 và `package.json` CLI **không khai** `license` | `326ec860` (2026-12-09); đang "alpha" | Không thấy telemetry hay mạng; không có preinstall/postinstall | API, npm, WF |
| [OpenAI Frontend prompt](https://developers.openai.com/api/docs/guides/frontend-prompt) | Trang không nêu giấy phép nội dung | Trang không nêu ngày cập nhật | Không áp dụng | WF |

**Điều cần lưu ý, rút từ bảng:**

- Hai nguồn có hook chạy lệnh trên máy người dùng hoặc gọi mạng ra ngoài: Taste (hook `Stop`, script gọi mạng) và
  Impeccable (telemetry, cập nhật, nhị phân tải về, extension). Hook là hành động chạy mã nên dự án nào dùng chúng phải
  tự kiểm riêng trước; khung không dẫn người dùng vào cài chúng và không đưa chúng vào skill hay catalog của khung.
- Impeccable: README ghi telemetry "bật mặc định", còn mã `telemetry.rs` (WF) chỉ gửi sau khi người dùng đồng ý. Hai
  điều này lệch nhau và chưa phân xử; trang privacy ghi ngày hiệu lực 2026-12-24, sau ngày đọc.
- Impeccable còn nhiều thành phần giấy phép khác nhau trong một repo Apache-2.0 (MPL-2.0, SIL OFL). Nếu sau này có
  chép một phần thì phải giữ thông báo của từng thành phần.
- Giấy phép của Vercel `web-design-guidelines` dựa vào một chữ "MIT" ở README, không có tệp LICENSE: mức bằng chứng
  yếu hơn các nguồn kia.

**Chưa xác minh:**

- "Taste" chọn theo mức nổi tiếng, chưa biết ghi chú nào của khung dẫn "Taste" nào; phần lớn skill đã chuyển sang repo
  `taste-skill-classics` và `imagegen-skills` mà chưa tra. Có nhiều fork cùng tên.
- Hai bản `frontend-design` của Anthropic chưa đối chiếu từng byte; bản trong `anthropics/claude-code` không còn trong
  cây git hiện tại.
- Phạm vi lệnh `hook` trong engine của Impeccable (nhị phân tải về, nguồn Rust trong `crates/`) chưa đọc; trang
  privacy nêu việc gửi mà chưa tìm thấy trong mã cụ thể.
- Trang đặc tả DESIGN.md trên stitch.google.com chỉ trả tiêu đề (trang dựng bằng JS), nội dung chưa đọc được; Release
  0.5.0 chưa có trên GitHub (chỉ 0.4.0).
- Báo cáo của researcher bị harness gắn cảnh báo "giống chỉ thị (settings-json)" vì mô tả cấu hình hook của các repo
  ngoài. Đó là dữ kiện được ghi lại, không có chỉ thị nào được thi hành.
