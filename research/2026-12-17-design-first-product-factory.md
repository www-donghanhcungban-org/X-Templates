# Design-First: prototype giao diện và duyệt thiết kế trước backend

Ngày đối chiếu: **2026-12-17**. Quyết định **D-864, D-865, D-866, D-867**;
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
| Kẹt vòng: task prototype gắn `(ui: yes)` bị chính cổng duyệt giữ | Dựng PLAN mẫu, `loop record` task prototype trả exit 2 khi sổ chưa có bản trình | Thẻ `design: prototype` (D-864) |
| `after: T-NNN` không phải khoá máy đọc (`PLAN_LINK_KEY_RE` chỉ nhận `sau`, `files`) nên bị bỏ qua lặng lẽ; có ở bảy tệp | `git grep` trên bản đầu; phân tích một dòng PLAN mẫu cho `after` rỗng | Sửa tài liệu thành `sau:`, test cấm `after:` trên dòng task của mẫu; chặn bằng máy đã quyết (D-865) nhưng chưa thực thi (T-5729, D-867) |
| Test mới gọi `loop init` hai lần và kỳ vọng sai | `python3 -m unittest tests.test_design_gate` đỏ | Viết lại thành ba test luồng |
| ADR-0168 thiếu dòng `- **Trạng thái:**` | `tests.test_app_loop.AdrsTest.test_real_repo_adrs` đỏ | Viết lại theo mẫu ADR của repo |
| Tài liệu kể các trạng thái `rejected`, `superseded`, `changes_requested`; sổ chỉ có ba | Đọc `STATUSES` | Sửa tài liệu theo máy |
| Tài liệu nói dùng `design-reopen` sau khi duyệt; lệnh chỉ chạy khi đang chờ | Đọc `reopen()` | Sau duyệt: sửa, commit, `design-submit` lại |
| Tài liệu nói "artifact đổi là khoá"; máy chỉ băm một tệp bằng chứng | Đọc `_drift()` | Nói rõ giới hạn; baseline ghi digest của manifest |
| Starter: test đặt ở `tests/` trong khi vitest quét `test/**`; `pnpm test` không chạy chúng | Đọc `vitest.config.ts` | Chuyển vào `test/` |
| Starter: mã giả lập trong `src/`, vào `dist/app.tgz`, bật bằng `?prototype=1` trên production | Đọc `scripts/build.ts`, `src/notes-ui.ts` | Chuyển ra `prototype/` (D-866) |
| Starter: thông báo "Đang đăng nhập…" bị đổi thành "Đang tải ghi chú…" | So `app.js` với `main` | Trả mã sản phẩm về `main` |
| Mẫu DESIGN-OPTIONS: hàng tiêu đề bốn cột, hàng phân cách ba cột | Đọc tệp | Sửa |
| `PROGRESS.md` 8.922 ký tự, trần 8.800 | `xt.py checks` | Rút gọn |

## 3. Dữ kiện từ nguồn sống (đã đọc nguồn, 2026-12-17)

| Chủ đề | Dữ kiện | Nguồn | Dùng ở |
|---|---|---|---|
| Bảo vệ prototype | Trang đăng 2016-10-18: "You must protect access to your prototype with a password."; "Do not just copy prototype code into production."; "The code in a prototype does not need to meet the same standards as production code." Trang không nói gì về dữ liệu thật | [GOV.UK Service Manual](https://www.gov.uk/service-manual/design/making-prototypes) | Hợp đồng prototype điều 6, 7 |
| Giả lập ở tầng mạng | "Mock Service Worker (MSW) is an API mocking library for browser and Node.js."; "MSW uses the Service Worker API to intercept actual production requests on the network level."; "a single source of truth for your API mocks across your entire stack". Trang không nói về OpenAPI hay lệch hợp đồng | [mswjs.io/docs](https://mswjs.io/docs/) | D-866. Starter tự thay `fetch`, không thêm phụ thuộc |
| DNS rebinding | CVE-2025-24010: server phát triển của Vite thiếu kiểm `Host`, trang lạ đọc được nội dung | [GHSA-vg6x-rcgg-rjx6](https://osv.dev/vulnerability/GHSA-vg6x-rcgg-rjx6) | Server prototype kiểm `Host`, sai trả 421 |
| Tên miền dành riêng | RFC 6761 (02/2013) §6.2 `test.`, §6.5 `example.` cùng `example.com`, `.net`, `.org` | [RFC 6761](https://www.rfc-editor.org/rfc/rfc6761.html) | Tài khoản demo `demo@example.test` |
| Lưu ở trình duyệt | Không lưu mã phiên hay dữ liệu nhạy cảm trong localStorage | [OWASP HTML5 Security](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html) | Giả lập chỉ lưu ghi chú tổng hợp; mã phiên demo là hằng số, không lưu |
| Kiểm tiếp cận tự động | "Automated accessibility tests can detect some common accessibility problems"; "many accessibility problems can only be discovered through manual testing" | [Playwright](https://playwright.dev/docs/accessibility-testing) | Bốn loại bằng chứng |
| So ảnh | Kết quả so ảnh khác nhau theo hệ điều hành và trình duyệt | [Playwright](https://playwright.dev/docs/test-snapshots) | Không dùng so ảnh làm bằng chứng duy nhất |
| Chuẩn tiếp cận | WCAG 2.2 là W3C Recommendation, bản hiện hành 2024-12-12. WCAG 3.0 là Working Draft (2026-09-10), chưa dùng làm yêu cầu | [WCAG 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/) · [WCAG 3.0](https://www.w3.org/TR/2026/WD-wcag-3.0-20260910/) | Tham chiếu của mẫu review |
| Heuristic khả dụng | Mười heuristic của NN/g; bài cập nhật 2024-01-30 | [NN/g](https://www.nngroup.com/articles/ten-usability-heuristics/) | Tham chiếu khi phản biện; không thay thử với người dùng (kết luận của khung) |
| Độ trung thực của prototype | Bài 2016-12-18 về prototype độ trung thực thấp và cao | [NN/g](https://www.nngroup.com/articles/ux-prototype-hi-lo-fidelity/) | Tham chiếu cho việc so 2–3 phương án nhẹ |
| Chạy TypeScript trực tiếp | Bỏ kiểu (type stripping) bật mặc định từ Node 22.18.0 và 23.6.0, ổn định từ 24.12.0 và 25.2.0 | [Node.js](https://nodejs.org/api/typescript.html) | `node prototype/server.ts` không cần bước dựng |
| Lỗ hổng Vite đang làm đỏ `pack-npm-audit` | GHSA-p4f5-76q4-ffq7 (CVE-2026-140097, Critical 9.1); bản vá 8.3.7, 8.2.5, 8.1.7, 7.3.8, 6.4.6. Starter kéo Vite qua vitest 5.1.2 | [GitHub Advisory](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) | Ngoài phạm vi PR #1270; xem §6 |

Không tìm thấy trong nguồn chính thức: quy tắc của GOV.UK về dữ liệu thật trong prototype; hướng dẫn của NN/g về ký
duyệt thiết kế; hướng dẫn của MSW về đối chiếu OpenAPI. Ba điều đó trong phương pháp là quyết định của khung.

## 4. Chưa xác minh

- Giấy phép, commit và trạng thái bảo trì của các skill thiết kế bên ngoài (Anthropic `frontend-design`, Vercel
  `web-design-guidelines`, Taste, Impeccable, Google Design.md): phiên này chỉ đọc được repo của khung, không đọc được
  các repo đó. Ba ghi chú tháng 12 dẫn ở đầu tệp là nguồn đã có trong repo. PR này không đưa mã hay tài sản nào từ
  các nguồn đó vào.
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

- `pack-npm-audit` đỏ trên mọi nhánh vì lỗ hổng Vite ở §3. Lỗ hổng chỉ khai thác được khi server phát triển của Vite
  mở ra mạng; starter chỉ dùng Vite qua vitest. PR Dependabot nâng Vite đang đỏ ở `pack-acceptance`, cần xử lý riêng.
- Kiểm lệch mã giao diện bằng máy, receipt riêng cho prototype, bộ kiểm tĩnh và lần thử có đối chứng:
  [PLAN](../docs/autopilot/PLAN-design-first-product-factory.md).

## 7. Đo lường đề xuất

Tối thiểu hai loại sản phẩm trước, sáu loại khi có ngân sách (SaaS có bảng điều khiển, giáo dục, bán hàng, nội dung,
quản trị nhiều dữ liệu, di động). Hai nhánh dùng cùng đề bài, stack, ngân sách model, môi trường, dữ liệu mẫu và bề
rộng; chạy lặp; chấm mù khi làm được. Đo: thời gian tới prototype và tới lúc duyệt, thời gian chờ người, số vòng sửa,
tỷ lệ hoàn thành tác vụ, lỗi giao diện lọt, chi phí. Cổng cứng đỏ thì không gộp điểm.
