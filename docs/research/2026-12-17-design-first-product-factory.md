# Nghiên cứu Design-First Product Factory và giảm AI Slop cho X-Templates

**Ngày:** 2026-12-17. **Repo:** X-Templates và stored.  
**Bằng chứng:** đọc tài liệu/nguồn và đối chiếu thiết kế; chưa chạy upstream tools, chưa benchmark sản phẩm.

## 1. Kết luận điều hành

X-Templates đã có /ui-design, /ui-verify, /ux-flow, /ui-system, /ui-motion, specialist research/measure/experiment, DESIGN-BRIEF, DESIGN-OPTIONS, DESIGN-QUALITY-REVIEW, 24 skill UI/UX, lifecycle G0–G8 và Factory E2E. Không nên giải quyết vấn đề bằng cách tiếp tục thêm skill.

Khoảng trống chiến lược: đưa năng lực hiện có thành luồng Design-First cho sản phẩm mới có UI; tách frontend prototype khỏi backend thật; quản lý approval/baseline; chứng minh chất lượng thẩm mỹ/usability bằng evidence độc lập.

## 2. Kiểm kê X-Templates

| Năng lực | Hiện trạng đọc được | Khoảng trống |
|---|---|---|
| Lifecycle | G0–G8, G4 design, G5 scaffold, G6 build, G7 release | Ánh xạ Design-First như workflow con |
| Factory | Ý tưởng → MVP/dev preview → submit/approval → complete | MVP hiện có thể là lát dọc UI/API/data; cần frontend-only route |
| UI design | /ui-design, brief/options, interface design workflow | Taste rationale và prototype-first routing |
| Specialists | 24 skill UI/UX theo ADR-0146 | Không thêm specialist nếu không có eval chứng minh |
| Verification | /ui-verify, render checks, E2E/a11y, rubric | Tách visual/interaction evidence khỏi usability/production |
| Approval | Stage approval và design approval cho khách | Tham chiếu đúng prototype revision/baseline digest |
| Design system | Tokens, component contracts, drift, /ui-system | Baseline manifest có provenance, không tạo SSOT thứ hai |
| Research | /ux-research, /ux-measure, /ux-experiment | Dùng theo nhu cầu, không giả lập nghiên cứu người dùng |
| Delivery | Receipt, acceptance lock, release-check, rollback | Prototype receipt không bị hiểu là production receipt |

Nguồn đã đọc: framework/00-method/lifecycle.md; .claude/skills/factory/SKILL.md; docs/autopilot/PLAN-factory-e2e.md; framework/06-design-ux/README.md; framework/06-design-ux/interface-design-workflow.md; ADR-0144…0146; PROGRESS.md; CHANGELOG.md.

PROGRESS ghi ADR-0144…0146 đã merge 2026-12-08 và Factory Pilot 2 còn mở tại mốc đọc. Phải xác minh HEAD main trước từng lát.

## 3. stored — mục 06 UI/UX và FACTORY.md

### Taste/art direction
- Taste Skill: brief, reference images, art direction, browser check, variance/motion/density. Catalog ghi browser claim chưa kiểm mã ở snapshot; chưa có benchmark độc lập.
- Anthropic frontend-design: subject matter, typography, layout, critique.
- Impeccable: extend/refresh/redesign và scope control.
- Refactoring UI: hierarchy, typography, spacing, color, density; chắt lọc theo ngữ cảnh, không thành preset.
- UI UX Pro Max: retrieval theo domain/stack; không làm nguồn sự thật.

### Design system và agent UI
- Google Design.md: design system artifact dễ đọc cho agent và linter; học contract/tokens/provenance.
- shadcn/ui, Base UI, Radix, Mantine, MUI, Storybook: chọn theo stack, ownership, a11y, maintenance và license.
- Penpot/Figma: dùng khi cần handoff trực quan; không bắt buộc mọi dự án.

### Visual craft và verification
- diagram-design: HTML/SVG, verifier, adversarial fixtures, geometry/a11y. Rule cần negative tests.
- Anatomy: skill + kit + audit + browser capture + eval.
- Hallmark/anti-slop: tham khảo theme/anti-pattern gates; chú ý false positives, browser availability và claims chỉ cảnh báo.
- Storybook: component isolation khi quy mô/design system xứng đáng.

### Phương pháp
Áp dụng stored/METHOD.md: phân biệt docs-read, code-read, checks-run, reproduced; pin SHA, license, ngày, callsite và giới hạn. Không dùng stars/install counts hoặc số lượng rule làm bằng chứng chất lượng. Không vendor code/assets/datasets/presets khi chưa có quyết định và license review.

## 4. Nguồn ngoài cần giữ

- OpenAI Frontend Prompt Instructions: https://developers.openai.com/api/docs/guides/frontend-prompt
- Anthropic frontend-design: https://github.com/anthropics/claude-plugins-official/tree/main/plugins/frontend-design
- Vercel Web Interface Guidelines: https://vercel.com/design/guidelines
- Vercel Agent Skills web-design-guidelines: https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines
- W3C WCAG 2.2: https://www.w3.org/TR/WCAG22/
- WAI-ARIA APG: https://www.w3.org/WAI/ARIA/apg/
- Playwright visual snapshots: https://playwright.dev/docs/test-snapshots
- Playwright accessibility testing: https://playwright.dev/docs/accessibility-testing
- Nielsen Norman Group usability heuristics: https://www.nngroup.com/articles/ten-usability-heuristics/
- GOV.UK validation pattern: https://design-system.service.gov.uk/patterns/validation/

Các URL là reference, cần kiểm phiên bản/trạng thái và pin SHA trước tích hợp. Báo cáo không tuyên bố đã chạy upstream tools hoặc tái lập benchmark.

## 5. Nguyên tắc chống AI Slop

1. Static heuristics: generic layout/copy, arbitrary gradients, repetitive cards, inconsistent typography/icons, purposeless motion, placeholder content. Cảnh báo phải chỉ vùng/lý do; có rationale/waiver; không cấm tuyệt đối.
2. Contextual critique: đối chiếu brief, user job, content, domain, density, brand, accessibility, viewport và interaction. Tách lỗi chức năng khỏi sở thích.
3. Human/user evaluation: review độc lập/task trial khi cần; self-score không phải user evidence.

Art direction cần audience, product personality, visual direction, typography rationale, palette semantics, layout rationale, density, imagery provenance, motion intent, signature element và anti-goals. Với hướng mới có bất định, so 2–3 phương án nhẹ dùng cùng task/content.

## 6. Workflow đề xuất

Discovery → scope/acceptance → UX research (khi cần) → art direction → design system inventory/reuse → frontend-only prototype → browser interaction/viewport/a11y/critique → approval nếu yêu cầu → immutable baseline → architecture/backend → vertical-slice integration → full QA → acceptance/release → learning.

Task nhỏ giữ fast path; API-only không prototype; dữ liệu thật/side effect vẫn theo stop points và grant hiện hành.

## 7. Lộ trình

Lát 0 audit overlap; Lát 1 factory routing/product contract; Lát 2 prototype contract/mock adapter/receipt; Lát 3 anti-slop heuristics và critique; Lát 4 approval/baseline/backend unlock; Lát 5 paired benchmark/pilot; Lát 6 migration/integration/release.

## 8. Benchmark

Tối thiểu sáu archetype: SaaS/dashboard, education, e-commerce, content/marketing, admin/data-heavy, mobile. Baseline và candidate dùng cùng brief, stack, model budget, environment, fixtures và viewport. Dùng nhiều lần chạy độc lập; blind review nếu khả thi.

Đo task completion, time-on-task, error/recovery; product fit, visual identity, hierarchy, consistency, content; accessibility/responsive; prototype success/escaped defects; time-to-prototype/approval/engineering; model/tool cost và rework. Không gộp điểm nếu hard gate fail.

## 9. Rủi ro

Over-process → route theo task/scale. Generic design → rationale + provenance + critique. Anti-slop false positives → heuristic cảnh báo. Mock drift → contract tests. Screenshot false confidence → interaction/a11y/task trial. Context bloat → retrieval theo task. Supply chain → pin/license/telemetry/permission. Privacy → synthetic data và retention/access controls.

## 10. Giới hạn bằng chứng

Đã đọc tài liệu X-Templates và stored ở các đường dẫn nêu trên. Chưa chạy upstream tools, chưa cài skill ngoài, chưa kiểm toàn bộ upstream ở SHA mới nhất, chưa benchmark hoặc usability study. Rubric, routing và metric là đề xuất cần pilot.
