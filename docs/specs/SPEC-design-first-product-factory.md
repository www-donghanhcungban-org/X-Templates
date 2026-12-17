# SPEC-design-first-product-factory — Prototype-first workflow, approval và design evidence

| Trường | Giá trị |
|---|---|
| ID | F-150…F-158 |
| Trạng thái | Draft — chưa duyệt triển khai |
| ADR | ../adr/0168-design-first-product-factory.md |
| Nghiên cứu | ../research/2026-12-17-design-first-product-factory.md |

## 1. Mục tiêu và ngoài phạm vi

Sản phẩm mới có UI có prototype frontend tương tác, dữ liệu giả lập minh bạch và browser evidence trước backend sâu. Khi cần, người có thẩm quyền duyệt đúng revision. Implementation tích hợp phải truy được về baseline và acceptance contract.

Không thay G0–G8; không tự động duyệt thay người; không tuyên bố prototype đạt production; không ép quy trình vào API-only/bugfix; không chọn một stack hoặc SaaS duy nhất.

## 2. Phân loại luồng

- design_first: sản phẩm mới có UI/UX quan trọng, MVP, redesign lớn hoặc hợp đồng yêu cầu duyệt.
- existing_design_system: thêm màn/luồng trong sản phẩm có sẵn; brief gọn, reuse token/pattern.
- fast_ui_change: bug/điều chỉnh cục bộ; sửa và regression theo phạm vi.
- non_ui: API/CLI/backend/library; không tạo prototype.
- uncertain: ghi giả định, discovery nhẹ hoặc hỏi một câu thiết yếu; không tự nâng thành full process.

Route phải ghi lý do và không hạ yêu cầu hợp đồng/blueprint.

## 3. User stories

- F-150: nhận product brief, assumptions, non-goals và MVP scope.
- F-151: so sánh hướng thiết kế khác biệt trước khi chọn.
- F-152: dựng prototype bằng mock adapter/fixture; dữ liệu giả được nhận diện.
- F-153: chạy core journeys trên browser/viewport và xem evidence.
- F-154: yêu cầu sửa, duyệt hoặc từ chối một revision.
- F-155: đóng băng baseline có digest và traceability.
- F-156: chỉ mở backend sâu sau điều kiện duyệt áp dụng; vẫn phải hoàn tất hard gates.
- F-157: integration kiểm design drift hoặc ghi deviation được chấp thuận.
- F-158: paired evaluation cùng brief, ngân sách và môi trường.

## 4. Luồng chuẩn

1. Intake: project/repo, product type, audience, core jobs, risk, stack, constraints, success metric.
2. Discovery: research cho câu hỏi ảnh hưởng quyết định; ghi nguồn, ngày, confidence và open questions.
3. Plan/spec: MVP, journeys, acceptance scenarios, fixtures, permissions, error/recovery states.
4. Art direction: personality, reference provenance, typography, palette, layout, density, imagery, motion, anti-goals. Khi bất định lớn, so 2–3 hướng nhẹ cùng task/data.
5. Design system: inventory hệ hiện có; reuse/extend trước khi tạo mới.
6. Prototype: frontend route/view, mock adapter, deterministic fixtures; tương tác chạy đúng mô tả.
7. Verify: lint/type/build phù hợp, browser interaction, viewport, responsive, a11y, visual critique. Chưa chạy ghi Not tested.
8. Submit: URL/lệnh local, SHA, artifact digest, journeys, limitations, mock-data notice và evidence.
9. Approval: người có thẩm quyền approve/reject/request changes đúng revision nếu policy yêu cầu. Nếu không, ghi not_required và căn cứ.
10. Freeze: baseline manifest immutable; thay đổi tạo revision mới.
11. Engineering: architecture, data model, API contracts, threat model, privacy, migration/rollback; vertical slices thay mock adapter bằng API thật.
12. Integration verify: contract, E2E, design drift, accessibility, performance, product acceptance.

## 5. Mock boundary

Prototype dùng in-memory/local fixture hoặc mock server; khai persistence lifetime và reset behavior. Không kết nối production DB/credentials, payment, email/SMS thật, dữ liệu người dùng thật hoặc external side effects nếu chưa có grant/policy.

Mock endpoint ghi request/response shape và error cases tương ứng SPEC/API draft. Không giả lập bảo mật, authorization, consistency, latency hoặc reliability production. Receipt prototype phải phân biệt rõ environment và synthetic data; tên trường cuối phải khớp schema sau audit.

## 6. Approval và baseline

Approval dùng cơ chế đã có của X-Templates, không tạo state machine thứ hai. Với route `design_first`, mặc định khai `Duyệt thiết kế: khách` trong `PROJECT.md` (người duyệt là chủ dự án/người yêu cầu); chỉ đổi thành `không` khi họ chủ động opt out trước khi có `docs/autopilot/DESIGN.json`, có D-NNN và không trái hợp đồng/policy.

Agent commit `DESIGN-BASELINE.md` theo `framework/templates/DESIGN-BASELINE.md`, rồi chạy `stage design-submit --evidence <tệp>`. `xt_design` ghi `docs/autopilot/DESIGN.json`, gắn SHA commit và SHA-256 nội dung tệp bằng chứng. Người duyệt chạy ngoài phiên agent `stage approve --design --sha <SHA> --note <note>`; `stage design-check --json` xác minh. `xt_design` chỉ cho người duyệt thiết kế, kể cả khi `stage_approval: agent`. Sổ DESIGN đã có là sticky theo ADR-0108.

Mọi task backend/API/database/infra trong PLAN phải gắn `(design: yes)` và khai `after: <ID-task-prototype>` trực tiếp hoặc qua phụ thuộc bắc cầu. `xt_design` giữ task `(ui: yes)` và `(design: yes)` trực tiếp trong `loop next`, `plan waves`, `loop record`; `after:` bảo đảm thứ tự và chặn phụ thuộc. Task backend độc lập không được giao trước khi duyệt nếu ảnh hưởng prototype/contract.

Không suy consent từ việc xem URL, reaction hoặc im lặng. Artifact đổi sau approval làm `stage design-check` fail do hash drift; dùng `stage design-reopen --reason`, tạo revision mới và trình lại. Baseline cũ và lịch sử trong DESIGN.json được giữ.

## 7. Acceptance scenarios

- S-001: webapp mới có UI → design_first.
- S-002: API-only → không prototype.
- S-003: sửa nhãn nhỏ → không tạo 2–3 options.
- S-004: có design system → inventory/reuse trước.
- S-005: dữ liệu giả được nhận biết.
- S-006: production credentials/side effects/real-user data bị chặn hoặc defer.
- S-007: thiếu browser → Not tested, không visual pass.
- S-008: thiếu viewport bắt buộc → không tuyên bố responsive pass toàn diện.
- S-009: changes requested → task ID và revision mới; baseline cũ giữ nguyên.
- S-010: duyệt A, code thay B → B không kế thừa approval A.
- S-011: agent tự tạo human approval → từ chối.
- S-012: backend unlock thiếu threat model/API/data contract → hard gate fail.
- S-013: integration thay layout → deviation có rationale/evidence/approval phù hợp.
- S-014: pixel diff pass nhưng keyboard interaction fail → overall fail.
- S-015: critique score cao nhưng task trial fail → không accepted.
- S-016: paired benchmark lệch brief/viewport/budget → inconclusive.
- S-017: task backend có `(design: yes)` khi `Duyệt thiết kế: khách` → bị giữ ở `loop next`, `plan waves` và `loop record` cho tới khi human approval hợp lệ.
- S-018: task `design: no` hoặc không có tag không bị giữ bởi design gate; task API-only/fast path không bị route nhầm.

## 8. Evidence model

Tách prototype_evidence (browser, screenshots, interaction trace, fixture, build SHA), design_approval_evidence (authority, revision, decision, timestamp), production_evidence (CI, security, data, migration, E2E, release/rollback) và user_evaluation_evidence (protocol, task success, errors, timing, sample limits, consent/privacy).

Không loại evidence nào thay thế loại khác. Screenshot không chứng minh usability; prototype không chứng minh backend; agent critique không chứng minh human acceptance.

## 9. Pilot metrics

Time-to-runnable-prototype, time-to-approved-design, engineering lead time, rework loops, task completion/error/recovery, visual/UX rubric, escaped UI defects, model/tool cost và approval wait. Ghi sample, môi trường, uncertainty và Not tested. Không đặt mục tiêu cải thiện trước baseline.

## 10. Bảo vệ

Synthetic data; artifact access/retention/cleanup; license kiểm trước khi dùng asset; browser automation theo domain policy; reduced motion, keyboard, zoom, locale và IME; giữ hard gates.

## 11. Open questions

1. **Đã quyết:** reuse `docs/autopilot/DESIGN.json`/`xt_design` và `stage design-submit|approve --design|design-check`; không tạo approval state machine thứ hai.
2. Receipt hiện tại có đủ environment/artifact digest/fixture metadata để phân biệt prototype với production không?
3. **Đã quyết:** baseline chính là `DESIGN-BASELINE.md` đã commit và được `DESIGN.json` hash; ảnh/binary lớn có thể ở artifact store nếu ghi URI, SHA-256, access và retention.
4. Benchmark tối thiểu, reviewer độc lập và ngân sách?
5. Browser/visual tools nào có thật trên từng harness?

Mỗi câu hỏi chặn phải có D-NNN trước implementation task tương ứng. SPEC cần review đối kháng và acceptance lock độc lập.
