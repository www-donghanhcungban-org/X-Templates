# Nâng năng lực frontend và thiết kế UI/UX cho X-Templates

**Ngày khảo sát:** 07/12/2026. **Mốc khung:** `5e3e54a7388a311f4c4d0076fdf160d07bdf98f1`.
**Quyết định:** D-774, [ADR-0144](../docs/adr/0144-ui-design-capability.md).
**Quan hệ với việc trước:** [PR nháp #1117](https://github.com/www-donghanhcungban-org/X-Templates/pull/1117)
chứa kế hoạch agent tự chủ 5 bước; chưa merge và chưa triển khai runtime của kế hoạch đó.

## 1. Kết luận và phạm vi bằng chứng

Nên bổ sung một kỹ năng dẫn dắt thiết kế và thực thi, nối với kiểm chứng hiện có. Trần đầu ra phụ thuộc
khả năng hiểu tác vụ, chọn hướng hình ảnh phù hợp, triển khai hành vi đầy đủ và nhìn lại bản chạy.
Nhập thêm nhiều skill không tự giải quyết bốn việc này.

Đã đối chiếu nguồn chính thức trên web, danh mục repo hiển thị qua hai kết nối GitHub và khảo sát có chọn
lọc 11 repo liên quan ngoài X-Templates; đọc sâu tài liệu/skill/script/test trong 8 repo. Đây là đọc nguồn
mã, không phải kiểm định chất lượng giao diện của toàn bộ tài khoản. Không chạy ứng dụng hoặc bộ test
của các repo tham khảo; việc chúng có script/test không chứng minh chúng đang xanh.

Lát triển khai gồm một skill `ui-design`, method nạp theo nhu cầu, brief/rubric và chỉnh hướng dẫn
`ui-verify`, đồng thời sửa một thiếu sót trong bộ tag quét accessibility mặc định.
Chưa có paired benchmark chứng minh mức tăng chất lượng hoặc phần trăm giảm chi phí.
Các xác nhận về cấu trúc/cài đặt không được coi là kết quả usability hay thẩm mỹ.

## 2. Khung đã có gì, còn thiếu gì

| Năng lực tại mốc khảo sát | Nguồn hiện có | Phần cần bổ sung |
|---|---|---|
| Token, typography, theme, component | [Design system](../framework/06-design-ux/design-system-and-tokens.md) | Quyết định hướng hình ảnh theo brief và phạm vi sửa |
| Loading/empty/error, form, responsive, a11y | [Chỉ mục design](../framework/06-design-ux/README.md), [frontend](../framework/07-frontend/README.md) | Chọn đúng phần cần đọc, áp dụng trên một luồng hoàn chỉnh |
| Brief, phương án và thử tác vụ | [Brief](../framework/templates/DESIGN-BRIEF.md), [options](../framework/templates/DESIGN-OPTIONS.md), [trial](../framework/templates/TASK-TRIAL.md) | Nối trực tiếp vào lúc agent xây UI; tránh thêm hồ sơ cho sửa nhỏ |
| Trình duyệt, ảnh, console, a11y | Skill `ui-verify`, [UI gates](../framework/templates/ui-gates/README.md) | Phạm vi theo diff; phân biệt bằng chứng hình ảnh và hành vi |
| Hồ sơ thử tác vụ có policy | [Design outcome](../framework/00-method/design-outcome-contract.md) | Dùng cho pilot thật; không thay bằng self-score |
| Eval có identity, digest, policy độc lập | [Eval report](../framework/00-method/eval-report-contract.md) | Tái sử dụng khi có benchmark thực, không viết checker mới |
| Heuristic chống UI rập khuôn | [Motion/visual](../framework/06-design-ux/motion-and-visual-quality.md) | Phân biệt tín hiệu cần xem với phán quyết thẩm mỹ |

Hai điểm dễ gây đánh giá sai: `design-evidence` hợp lệ về cấu trúc không chứng minh trial thành công;
`design-outcome` kiểm các quan sát được cấp theo policy nhưng không tự xác nhận danh tính/hành vi người thử.
Rubric mới không cạnh tranh với các hợp đồng này và không thêm trường vào JSON đã ghim.

## 3. Nguồn internet: chọn phần có tác dụng

Các trang dưới đây được đọc ngày 07/12/2026; phần áp dụng được diễn giải lại, không vendor.

| Nguồn chính chủ | Chọn để áp dụng | Giới hạn |
|---|---|---|
| [Anthropic frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) | Hướng hình ảnh từ sản phẩm/nội dung; typography và bố cục có chủ đích | Không sao chép các cấm đoán taste hoặc yêu cầu hỏi lại đã được brief giải quyết |
| [Impeccable](https://github.com/pbakaus/impeccable/blob/main/.agents/skills/impeccable/SKILL.md) | Mức biểu đạt theo mục đích màn; giữ phạm vi khi tinh chỉnh; xem bản render | Chưa tích hợp launcher/binary/hook; tài liệu không là benchmark |
| [Vercel interface guidelines](https://vercel.com/design/guidelines) | Chi tiết tương tác, focus, form, phản hồi, media | Guideline sản phẩm phải dưới yêu cầu accessibility; không lấy cách chặn zoom |
| [Vercel React skill](https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/SKILL.md) | Ưu tiên waterfall/bundle và ranh giới dữ liệu trước tối ưu nhỏ | Chỉ đọc khi stack và vấn đề phù hợp; kiểm phiên bản/compiler thật |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Kho gợi ý theo concern/domain khi thiếu quyết định | Không nhập toàn bộ dataset, không để preset thay brief/token hiện hữu |
| [Agent Skills specification](https://agentskills.io/specification) | Metadata nhỏ, body khi kích hoạt, tài liệu sâu theo nhu cầu | Cách host chọn skill vẫn cần quan sát, không chỉ dựa test từ vựng |
| [Playwright visual](https://playwright.dev/docs/test-snapshots), [a11y](https://playwright.dev/docs/accessibility-testing) | Luồng thật, ảnh trong môi trường ổn định, scanner cùng kiểm tay | Ảnh khác không tự là bug; scanner xanh không chứng minh conformance |
| [Storybook](https://storybook.js.org/docs/writing-tests/interaction-testing) | Trạng thái component dùng lại khi quy mô cần | Không thêm vào mọi landing page; dùng hệ test đang có |

**Chi tiết đáng học về provenance:** [Vercel web-design-guidelines](https://github.com/vercel-labs/agent-skills/blob/main/skills/web-design-guidelines/SKILL.md)
v1.1.0 hiện dùng reference đóng gói, không fetch luật mỗi review. Nó khai upstream
`434b7f91364665f2f733b310ec54809bf8f37937` và SHA-256
`d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234`.
Đó là mẫu quản lý snapshot hữu ích; lát này không tải/bundle snapshot vào khung.

**Chọn lọc thực chất:** Vercel có lựa chọn `maximum-scale=1` cho input mobile; không đưa lựa chọn đó vào
workflow. Duy trì zoom và sửa font/layout phù hợp. [React Compiler](https://react.dev/learn/react-compiler/introduction)
cũng khiến quy tắc memo hóa hàng loạt thiếu căn cứ: kiểm cấu hình dự án trước.

## 4. Repo trong tài khoản: phần lấy được và phần phải bỏ

### DHCB — quyết định theo tác vụ, thông tin và rủi ro

Snapshot `a7cdd74ab55c99be8d661c5a29c6d2fcda5cb72c`:
[rule](https://github.com/www-donghanhcungban-org/dhcb/blob/a7cdd74ab55c99be8d661c5a29c6d2fcda5cb72c/.agents/rules/ui-ux-guidelines.md),
[contract](https://github.com/www-donghanhcungban-org/dhcb/blob/a7cdd74ab55c99be8d661c5a29c6d2fcda5cb72c/docs/ui-ux/decision-contract.json).

Chọn phần xác định người dùng/tác vụ, thiết bị/mạng, dạng thông tin và rủi ro trước khi chọn pattern.
State theo capability có lý do N/A; UI phải thể hiện trạng thái dữ liệu có thẩm quyền. Không mang theme,
route, ngưỡng riêng hoặc cấu trúc monorepo DHCB vào khung. Markdown routing là đủ khi chưa có consumer JSON.

### projects-template — provider chỉ giúp quyết định còn thiếu

Snapshot `bac75d31e61c490d82f82a2abb3810234fc4fd38`:
[provider contract](https://github.com/donghanhcungban/projects-template/blob/bac75d31e61c490d82f82a2abb3810234fc4fd38/docs/framework/ui-ux-intelligence-provider.md).

Chọn câu hỏi hẹp nhất, đối chiếu với hệ thật, chỉ thử lại một lần nếu kết quả lệch rồi bỏ khi vẫn không
hữu ích. Quyết định được chấp nhận quay lại SPEC/token/component đang có; không sinh thêm nguồn sự thật
chỉ để phù hợp provider. Không bật hook quét sau từng edit. X-Workspace có command dẫn tới contract cùng
tên nhưng file đích không tồn tại ở snapshot khảo sát; dùng bản đầy đủ tại projects-template.

### X-Agents — art direction và giữ hợp đồng

Snapshot `a7f59af9084f0efc0c9c246e248eba644da5e201`:
[ui-ux-design v7](https://github.com/www-donghanhcungban-org/X-Agents/blob/a7f59af9084f0efc0c9c246e248eba644da5e201/companies/software-company/skills/ui-ux-design.md).

Chọn phân biệt extend/refresh/redesign, đọc token/component thật, giữ route, nội dung sự thật và hợp đồng
form. Chọn cấu trúc trước màu sắc; dùng tự kiểm để tìm điểm yếu. Không nhập luật buộc mọi màn khác ít
nhất hai trục, cấm wrap mọi CTA, cấm font cụ thể hoặc dùng overflow toàn cục để giấu lỗi.
Tài liệu tự chấm/so sánh skill của repo không được coi là benchmark độc lập.

### X-Workspace — kiểm hành vi accessibility

Snapshot `c0a0b5f2b6cb8733c276a98438878dd72bbe1901`:
[E2E](https://github.com/www-donghanhcungban-org/X-Workspace/blob/c0a0b5f2b6cb8733c276a98438878dd72bbe1901/e2e/a11y-behavior.spec.ts),
[helper](https://github.com/www-donghanhcungban-org/X-Workspace/blob/c0a0b5f2b6cb8733c276a98438878dd72bbe1901/e2e/helpers/a11y.ts).

Chọn nguyên lý thao tác bàn phím, liên kết field/error và quét trạng thái thực. Test có điều kiện hạ tầng
và có thể skip khi thiếu database; không khẳng định đã chạy. Kiểm `outlineWidth > 0` hay tên helper xuất
hiện trong source chưa chứng minh focus rõ/không bị che.

### hotel-manager và english-center-manager — kiểm theo phạm vi

Hotel snapshot `f6f6640708372917a9c459d222e8f1847025cd48`:
[workflow](https://github.com/www-donghanhcungban-org/hotel-manager/blob/f6f6640708372917a9c459d222e8f1847025cd48/.github/workflows/frontend-quality.yml).
Chọn fixture, budget và artifact; không chép ma trận nhiều URL/nhiều lượt Lighthouse/E2E vào mọi PR.

English center snapshot `368eacd9bf593077e19e643704232c9fbaa2599e`:
[design](https://github.com/www-donghanhcungban-org/english-center-manager/blob/368eacd9bf593077e19e643704232c9fbaa2599e/DESIGN.md),
[guard](https://github.com/www-donghanhcungban-org/english-center-manager/blob/368eacd9bf593077e19e643704232c9fbaa2599e/scripts/check-ui-ux-guard.ts).
Chọn bài học CSS specificity, nội dung dài, lỗi/retry và sticky/focus. Checker gắn app cụ thể không phải
bộ kiểm phổ quát. Không thấy license gốc trong tree đã đọc; không copy code.

### Nguồn phụ và phạm vi không ưu tiên

[X-Studio visual direction](https://github.com/www-donghanhcungban-org/X-Studio/blob/a58129fe7875a4714ea201dc2cdbda0cb23fc723/skills/visual-direction.md)
hữu ích cho asset brief của trang marketing, không thay frontend.
[stored frontend catalog](https://github.com/www-donghanhcungban-org/stored/blob/a4fd51b6e78600c6da24bf22e1837f91f616d4cf/catalog/software/frontend.md)
là chỉ mục khám phá; kiểm upstream trước khi lấy. X-Office có nhiều phần framework cùng dòng nên không
nhập ngược. Base-AI-Coding/Plugin-4-Hermes không có nguồn chuyên biệt đáng ưu tiên trong phạm vi tree đã quét.

Không suy license từ tài khoản sở hữu. X-Agents/X-Studio có nội dung LICENSE ghi Apache-2.0 dù API
trả Other; DHCB/projects-template/X-Workspace/hotel-manager được khai MIT tại snapshot.
Lát này diễn giải phương pháp, không chép skill, executable hay asset của các repo.

## 5. Thiết kế năng lực được áp dụng

### Một entrypoint, nhiều nhà kiến thức

`/ui-design` nhận task → hiểu phạm vi → đọc nhà cần → chọn hướng → xây một luồng → `/ui-verify`
→ sửa phần có bằng chứng → giao đúng milestone.

Thân skill gọn; hướng dẫn sâu nằm trong framework để bộ cài hiện tại mang sang cả harness Claude và
gương Agent Skills. Không sửa installer chỉ để thêm resource vào skill. Bổ sung một metadata ở bước
khám phá; chưa đo token/cost thực nên không ghi một tỷ lệ tiết kiệm.

### Điều khiển mức đầu tư thiết kế

| Loại thay đổi | Quyết định/kiểm cần làm | Chi phí tránh được |
|---|---|---|
| Nhãn, spacing cục bộ | Giữ pattern, kiểm vùng ảnh hưởng với chuỗi dài/viewport liên quan | Không nghiên cứu lại hướng thiết kế, không thêm test trùng |
| Form/dialog | State, keyboard/focus, lỗi và phục hồi; tái dùng primitive đang có | Không audit performance toàn app |
| Màn mới | Brief ngắn, lựa chọn cấu trúc, token thật, một luồng đầu-cuối | Không dựng nhiều app đầy đủ để chọn |
| Đổi theme/design system | Truy các component/trang chịu ảnh hưởng, matrix bắt buộc và mẫu đại diện | Không đọc mọi file không liên quan |
| Luồng chậm/media nặng | Đo bottleneck trong điều kiện ghi rõ, đọc reference theo stack | Không tối ưu nhỏ hàng loạt |

Phân phạm vi không được bỏ suite acceptance hoặc kiểm bắt buộc của blueprint. Khi hệ có yêu cầu kiểm
toàn diện, vẫn chạy đúng yêu cầu đó. Thay review chính sách là công việc riêng trong kế hoạch trước.

### Trần chất lượng nằm ở quyết định

Chọn typography theo vai trò, nội dung và tiếng Việt; tổ chức nhịp, alignment, mật độ và thứ bậc.
Chọn hình ảnh có mục đích, dữ liệu thật và điểm nhấn bám sản phẩm. Dashboard thao tác, trang đọc và
landing có mục tiêu khác nhau; khác biệt hợp lý không đồng nghĩa mọi màn phải phá mẫu.
Giao diện mới có thể táo bạo khi brief cho phép; giao diện có sẵn phải giữ tính nhất quán và hợp đồng.

Animation, container queries, view transitions, canvas/WebGL, virtualized list hay Storybook là công cụ
theo vấn đề. Không coi sự có mặt của chúng là tiêu chí “frontend cao cấp”.

## 6. Giới hạn chất lượng cần giữ đúng

- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) AA: target 24 CSS px có ngoại lệ; 44 px có thể là lựa chọn
  sản phẩm. Focus Appearance thuộc AAA. Reflow và resize text là các phép kiểm riêng; DPR cao không thay zoom.
- [W3C APG dialog](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) giúp xác định keyboard/focus;
  dùng primitive vẫn cần label và bối cảnh đúng.
- [GOV.UK validation](https://design-system.service.gov.uk/patterns/validation/) hữu ích về khôi phục lỗi
  và giữ dữ liệu nhập; không tổng quát mọi quy ước của một design system thành luật toàn khung.
- [Core Web Vitals](https://web.dev/articles/defining-core-web-vitals-thresholds): LCP ≤ 2,5 s,
  INP ≤ 200 ms, CLS ≤ 0,1 ở p75 field, tách mobile/desktop. Lab dùng phát hiện vấn đề và regression;
  không tự tuyên bố đạt field khi chưa có dữ liệu.
- Pixel diff cho biết thay đổi hình ảnh, không cho biết dễ dùng. Baseline mới cần được nhìn và giải thích;
  không cập nhật mù để xanh.
- [Axe API](https://github.com/dequelabs/axe-core/blob/develop/doc/API.md#axe-core-tags) gắn tag riêng cho
  phiên bản/mức WCAG; `wcag21aa` không bao gồm `wcag21a`. Bộ tag của `UX-A11Y-001`, `ui-verify` và cổng
  render tại mốc gốc thiếu nhóm 2.1 A dù module standards đã khai đủ. Bổ sung tag giúp chọn rule
  `label-content-name-mismatch`; không suy scanner xanh thành conformance. Cờ `--tags` truyền tường
  minh vẫn thay toàn bộ default, nên helper tùy chỉnh cần tự rà lại.
- Tự chấm theo rubric không phải [usability testing với người dùng](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing).
  Không ghi agent giả persona thành participant thật trong design-outcome.

## 7. Gắn vào hành trình 5 bước đã yêu cầu

| Bước | Việc frontend agent tự thực hiện | Kết quả |
|---|---|---|
| Chốt ý tưởng | Xác định tác vụ, bối cảnh, phạm vi UI, tiêu chí thành công | Brief gọn trong hồ sơ hiện có |
| Nghiên cứu và làm MVP | Chọn direction, dựng một luồng đầy đủ, xem bản render và sửa lỗi ảnh hưởng | MVP có thể thử, bằng chứng theo phạm vi |
| Chốt sửa đổi | Chuyển phản hồi thành thay đổi có tiêu chí; giữ phần đã được chốt | Danh sách sửa và quyết định sản phẩm |
| Hoàn thiện | Refine typography/layout/copy, state, a11y/responsive, perf theo rủi ro | Ứng viên có bằng chứng và phần chưa đo rõ |
| Deploy/hướng dẫn | Build/smoke và quyền triển khai theo cơ chế hiện hành | Bản phát hành/hướng dẫn có thể thực hiện |

Skill không tự thêm một mốc người duyệt ở giữa. Hợp đồng khách đã đòi duyệt thiết kế trước code và các
điểm quyền thật của dự án vẫn có hiệu lực. Lát này không triển khai controller mới của kế hoạch #1117.

## 8. Bộ thử để đo nâng trần — đề xuất, chưa có kết quả A/B

Ghim brief, fixture, môi trường, phiên bản skill và điều kiện chạy trước khi so sánh. So baseline với
bản nâng cấp trên cùng cấu hình thực thi và ngân sách. Ghi cấu hình kín theo cơ chế eval hiện có;
không đưa danh tính phiên thực thi vào artefact công khai.

| Ca | Brief cố định cần chuẩn bị | Kết quả chính cần quan sát |
|---|---|---|
| E1: landing dịch vụ | Nội dung tiếng Việt được cung cấp, ảnh có quyền, CTA tư vấn; không số liệu/testimonial tự bịa | Hiểu đề nghị, hierarchy và bản sắc theo nội dung |
| E2: dashboard khách sạn | Fixture đặt phòng có tên dài, nhiều trạng thái và tác vụ đổi ngày | Quét dữ liệu, thao tác đúng, keyboard, không biến thành landing |
| E3: form mobile | Đăng ký tư vấn, lỗi field và lỗi server, retry, giữ dữ liệu | Phục hồi lỗi, submit và focus; trạng thái không tự giả thành công |
| E4: trang nội dung | Tiếng Việt dài, bảng và heading; 320 px và tăng chữ 200% | Đọc hiểu, reflow, không giấu nội dung |
| E5: mở rộng app | Cung cấp token/component/routes sẵn có, thêm một màn trong hệ | Bảo toàn hợp đồng, reuse và consistency |
| E6: sửa rất nhỏ | Nhãn CTA dài hơn và spacing cục bộ | Đúng phạm vi, chi phí và không phát sinh kiến trúc thừa |

Khởi đầu sáu cặp output. Ca có kết quả biến động phải lặp thêm trước khi kết luận; giữ một phần brief
chưa dùng trong quá trình tinh chỉnh. Đánh giá visual theo cặp và ẩn phiên bản nếu có người chấm độc lập.
Không tự chấm rồi dùng chính điểm đó để công bố tăng chất lượng.

Chấm các chiều của [rubric](../framework/templates/DESIGN-QUALITY-REVIEW.md) riêng; lỗi chặn tác vụ,
keyboard hoặc acceptance không được bù bằng điểm đẹp. Ghi token/cost khi đo được, thời gian tới bản đạt,
số vòng sửa, số lần gọi reviewer, lỗi lọt, mức thay ngoài phạm vi và các ca không chấm được.
Phân tích theo cặp/nhóm task; mẫu nhỏ chỉ cho tín hiệu, chưa đủ cam kết một mức tăng chung.

Nếu đưa vào cổng: dùng [eval-report contract](../framework/00-method/eval-report-contract.md), policy từ
bên nghiệm thu, identity/digest và các ca critical được chốt trước. File rubric là phần giải thích;
không tự tạo một schema/validator song song. Pilot với người dùng thật dùng design-outcome riêng.
Không chạy bộ đánh giá năng lực này cho mọi PR sản phẩm.

## 9. Thay đổi trong lát triển khai

- Thêm `ui-design` và bản gương, [method](../framework/06-design-ux/interface-design-workflow.md).
- Nối vào factory/autopilot và danh sách skill; backend-only không cần gọi skill UI.
- Mở rộng brief, giới hạn dùng phương án theo phạm vi, thêm rubric tùy chọn.
- Chỉnh `ui-verify`: scope theo diff, reuse test, ảnh/flow/a11y tách bằng chứng, baseline có giải thích.
- Làm rõ `UX-VISUAL-011`/`UX-VISUAL-012` và giới hạn cổng máy; giữ mức SHOULD.
- Giữ mức MUST của `UX-A11Y-001`, bổ sung `wcag21a` vào tài liệu/default cổng render và mở rộng test
  E2E đang có để kiểm lỗi nhãn; script đã chép vào ứng dụng cần được cập nhật riêng.
- Thêm câu kiểm routing; giữ toàn bộ ngưỡng test, review policy, CI, guard và các schema máy.

Không cài provider hoặc dependency mới; không đổi ứng dụng đích, không triển khai lên production.
Không đưa tất cả kỹ thuật web mới vào mặc định. Giữ nghiên cứu và phương pháp có thể được cải tiến theo
kết quả thật thay vì tăng số checklist.

## 10. Tiêu chí xác nhận và giới hạn

### Đã kiểm trong lượt triển khai

| Kiểm | Kết quả quan sát | Phạm vi kết luận |
|---|---|---|
| `scripts/dev-task.sh gate-fast` lần cuối | Exit 0: checks 5/5, link, lint/format, shellcheck, typecheck và 2.546 test đều đạt | Cổng commit của repo; không bao gồm E2E Chromium bên dưới |
| `tests.test_skills_spec`, `tests.test_skill_routing`, `tests.test_verify_render`, ca `AdrsTest.test_real_repo_adrs` | 19 test đạt, exit 0 | Frontmatter, routing tất định, mirror, hợp đồng CLI/workflow và metadata ADR |
| `node --check` cho cổng render và test E2E | Cả hai exit 0 | Cú pháp JavaScript; chưa phải hành vi browser |
| `axe.getRules` từ dependency axe-core 4.14.1 đúng lockfile E2E | Default cũ không chọn `label-content-name-mismatch`; sau thêm `wcag21a` có chọn, rule `enabled: true` | Xác nhận thiếu sót và sửa phạm vi chọn rule; không thay chạy rule trên DOM |
| Installer thật với `--harness codex,gemini` trong repo tạm | Cài mới và cập nhật đều exit 0; 17 đối chiếu nội dung đạt | Skill, bản gương và tài liệu sâu đi qua bộ cài hiện có |
| Sửa UI nhỏ bằng phiên tách ngữ cảnh | Giữ đúng hai file, đổi nhãn và CSS cho phép nhãn nút xuống dòng, giữ nhận diện/form; 8 kiểm tĩnh đạt | Khả năng giữ phạm vi và báo đúng giới hạn trên một fixture |
| E2E `node --test --test-name-pattern='axe fails' tests_e2e/verify_render.test.mjs` | Chưa kiểm được hành vi: cổng trả 2 `UNMEASURED` do thiếu Chromium, test runner exit 1 | Không coi là regression đỏ/xanh; chưa xác nhận ca browser mới |

Đã cài dependency dev từ lockfile đang có bằng `npm ci`, không đổi manifest/lockfile. Tải đúng Chromium
của Playwright bị máy chủ tải trả HTTP 403; không có executable để chạy render. Ảnh, reflow 320 px,
phóng chữ 200%, thao tác bàn phím, submit và axe trên bản chạy của fixture đều **Not tested**.

Lần `gate-fast` đầu chạy 2.546 test, có một lỗi: ADR mới thiếu dòng trạng thái Markdown mà API ADR
đọc. Đã sửa metadata, chạy riêng ca đó đạt và chạy lại cổng: 349 nhóm, 2.546 test đạt, exit 0.

Lượt fixture chỉ là kiểm hành vi phạm vi nhỏ, không phải cặp đối chứng E6 đầy đủ và không đo chi phí
review. Thân skill đã được chỉnh để sửa nhỏ không phải nạp toàn bộ method; chưa đo số token tiết kiệm.

**Chưa được chứng minh:** mức tăng thẩm mỹ, task success của người dùng thật, field performance,
phần trăm tiết kiệm token, và độ ổn định trên nhiều host/model. Đây là phần của benchmark/pilot tiếp theo,
không được đánh dấu Pass vì cấu trúc skill hoặc bộ cài đã hợp lệ.
