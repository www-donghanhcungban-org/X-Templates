---
status: proposed
implementation-status: plan-only
date: 2026-12-17
decision-makers: Chủ dự án + phiên nghiên cứu
---

# ADR-0168: Design-First Product Factory và Design Intelligence

## Bối cảnh

X-Templates đã có lifecycle G0–G8, /factory, /ui-design, /ui-verify, UX/UI specialist catalog, DESIGN-BRIEF, DESIGN-OPTIONS, DESIGN-QUALITY-REVIEW, preview, stage approval và deployment receipt. ADR-0144…0146 đã bổ sung năng lực thiết kế; ADR-0075 đã xây đường từ ý tưởng tới bản dev.

Khoảng trống không phải thiếu skill tổng quát. Factory hiện vẫn có thể triển khai lát MVP dọc UI/API/data trước khi trình bản dev; chưa có route chuẩn cho prototype frontend độc lập trước backend sâu. Quyết định thẩm mỹ, kiểm soát AI-slop và bằng chứng trải nghiệm cần được nối thành chuỗi có thể kiểm lại.

Nghiên cứu: ../research/2026-12-17-design-first-product-factory.md

## Quyết định đề xuất

1. /factory tiếp tục là orchestrator. Dự án mới có UI chọn nhánh Design-First; API-only, bug fix, bảo trì và task nhỏ giữ fast path.
2. Trước backend sâu, tạo prototype frontend tương tác bằng mock adapter và synthetic fixtures. Prototype không giả vờ là production.
3. Tách prototype evidence khỏi production evidence. Prototype không chứng minh backend, bảo mật production, persistence hoặc khả năng chịu tải.
4. Giữ /ui-design làm entrypoint thiết kế và prototype chức năng. Chỉ thêm skill mới nếu routing eval chứng minh khoảng trống.
5. Reuse cổng thiết kế có sẵn: `Duyệt thiết kế: khách` → `stage design-submit` → người chạy `stage approve --design` → `stage design-check`; sổ `docs/autopilot/DESIGN.json` và hash nội dung bằng chứng do `xt_design` quản lý. Không tạo approval state machine thứ hai. Route Design-First mặc định yêu cầu người duyệt; chỉ opt out trước khi có DESIGN ledger và có quyết định ghi nhận.
6. Dùng `DESIGN-BASELINE.md` đã commit làm evidence file; `DESIGN.json` gắn SHA commit và SHA-256 nội dung. Artifact/ảnh ngoài Git phải có URI, digest và retention. Không sửa baseline sau trình/duyệt; dùng design-reopen và revision mới.
7. Phát triển Design Intelligence theo sáu lớp: product understanding, creative/art direction, design system, frontend craft, quality verification, learning/evaluation.
8. Dùng tag `(design: yes)` cho backend/API/database/infra phải chờ duyệt; `xt_design` giữ task trực tiếp, còn `after:` giữ thứ tự prototype → backend. `(ui: yes)` vẫn dành cho task giao diện và specialist routing.
9. Chống AI slop bằng static heuristics, contextual critique và human/user evaluation. Không dùng blacklist phong cách, self-score hoặc screenshot diff làm bằng chứng duy nhất.
10. Nguồn ngoài phải qua kiểm source/version, license, telemetry, permission và dependency. stored tiếp tục là kho nghiên cứu; không vendor hàng loạt.
11. Không hạ cổng security, privacy, accessibility, testing, release, approval hoặc guardrails.

## Mô hình vòng đời

Request → Discovery → Scope/Acceptance → UX Research (khi cần) → Art Direction → Design System/Interaction Spec → Frontend Prototype → Browser QA/Critique → Design Approval (nếu yêu cầu) → Design Baseline → Architecture/Backend → Integration → Full QA → Product Acceptance → Release → Learning.

G0–G8 vẫn là lifecycle cấp dự án. Đây là workflow con, không phải lifecycle thứ hai.

## Cổng và trạng thái

- Prototype: draft → previewed → changes_requested | submitted.
- Design approval: not_required | awaiting_approval | approved | rejected | superseded.
- Baseline chỉ đóng băng từ đúng artifact đã trình; ghi source SHA, digest, SPEC revision, token/component revision, viewport matrix và receipt.
- Duyệt thiết kế luôn là human-only qua `stage approve --design`, kể cả khi `stage_approval: agent`; không suy duyệt từ im lặng.
- Feedback tạo task/decision có provenance. Thay đổi sau duyệt tạo revision mới.
- Mọi task backend phụ thuộc prototype task bằng `after:` để `xt_design` giữ phụ thuộc bắc cầu cho tới khi duyệt. Không tạo khóa backend thứ hai; vẫn cần architecture, threat model, API/data contracts và hard gates G5–G7.

## Chống AI Slop

- Brief nêu audience, tác vụ, domain, nội dung/dữ liệu đại diện, brand constraints, viewport và tiêu chí thành công.
- Với hướng mới hoặc redesign có bất định, so 2–3 hướng nhẹ về cấu trúc/interaction/art direction; không cần ba prototype hoàn chỉnh.
- Typography, palette, layout, density, imagery và motion phải có rationale liên kết brief.
- Anti-pattern chỉ cảnh báo có ngữ cảnh, giải thích và có waiver/rationale; không cấm tuyệt đối gradient, card, font hoặc layout.
- Visual critique gắn vùng/viewport/state, ảnh hoặc thao tác, tác động và khuyến nghị. Self-score không phải acceptance evidence.
- Screenshot regression, accessibility automation, browser interaction và human review bổ trợ nhau.
- Human review bắt buộc theo policy, rủi ro, hợp đồng hoặc yêu cầu chủ dự án.

## Ngoài phạm vi

Không chọn frontend framework, design system, browser provider, visual AI model hoặc SaaS toàn cục. Không bắt buộc Figma, Storybook, Playwright hay external MCP nếu repo/runner không có hoặc không cần.

## Hệ quả và rủi ro

Lợi ích: nhìn thấy trải nghiệm sớm; giảm xây sai; traceability từ brief tới baseline và implementation.

Chi phí: prototype/review có thể kéo dài lead time; mock API có thể lệch contract; visual quality không thể đánh giá hoàn toàn tự động; screenshot có rủi ro dữ liệu; thêm skill/rule có thể tăng context và xung đột routing.

## Điều kiện chấp nhận

1. Audit overlap với ADR-0075, ADR-0083, ADR-0144…0146, ADR-0058/0069 và G0–G8.
2. SPEC chốt state, artifact, quyền duyệt, mock/production boundary và negative cases.
3. Pilot ít nhất hai archetype UI, có baseline và eval manifest.
4. Đo quality, time, cost, defects và approval wait; không tuyên bố cải thiện trước khi có số.
5. Gate chứng minh prototype evidence không thể bị hiểu thành production readiness.

## Xác minh và đường lùi

Kiểm routing, skill mirror, docs links, parser ADR, PLAN syntax và consumers. Pilot có baseline không dùng Design Intelligence và candidate dùng workflow mới. Có thể tắt route Design-First theo project policy; giữ nguyên Factory MVP hiện hành và mọi hard gate. Xem lại nếu lead time tăng mà task success/acceptance không cải thiện.
