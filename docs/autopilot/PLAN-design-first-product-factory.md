# PLAN-design-first-product-factory — Design-First Product Factory & Design Intelligence

> Khởi tạo 2026-12-17. ADR đề xuất: ../adr/0168-design-first-product-factory.md. SPEC: ../specs/SPEC-design-first-product-factory.md. Task đều là đề xuất; chưa hoàn tất/triển khai.

## Tóm tắt

- Mục tiêu: prototype frontend tương tác trước backend sâu cho sản phẩm mới có UI; approval và baseline theo policy; chất lượng chứng minh bằng evidence.
- Không thay G0–G8; không ép Design-First vào bug/API-only; không vendor hàng loạt; không chọn một stack toàn cục.
- Giữ hard gates; prototype evidence khác production evidence; agent không tự ký human approval; prototype dùng synthetic data.
- Metrics: time-to-runnable-prototype, time-to-approved-design, engineering lead time, rework loops, task success/error/recovery, escaped UI defects, cost/task và approval wait.
- PROGRESS ghi ADR-0144…0146 đã merge; Factory Pilot 2 còn mở tại mốc đọc 2026-12-17. Xác minh lại main trước từng lát.

## Ngân sách và điểm dừng

- Tối đa hai vòng sửa/task trước rethink theo policy PR.
- Chưa cấp ngân sách benchmark/provider; dùng công cụ hiện có và synthetic data; dịch vụ trả phí cần grant.
- Review lại 2027-01-21.
- Không production credentials/DB, payment, email/SMS, analytics hoặc side effects trong prototype.
- Không screenshot/trace chứa dữ liệu cá nhân hoặc dữ liệu trẻ em.
- Không tự duyệt thay người; im lặng không phải approval.
- Không vendor skill/package/font/image/dataset/code ngoài khi chưa kiểm license, SHA, telemetry, security và quyền.
- Không nới hard gates; thiếu browser ghi Not tested.

## Lát 0 — Audit

- [ ] T-5701 Đối chiếu ADR-0075, ADR-0083, ADR-0144…0146, lifecycle, stage ledger, receipt, acceptance lock, UI gates và Factory Pilot 2; lập bảng overlap/conflict/consumer — Gate: xt.py validate + audit report có permalink/SHA.
- [ ] T-5702 Xác minh schema/consumer stage approval, deploy receipt, artifact digest, acceptance evidence, UI review; quyết định reuse/extend bằng D-NNN — Gate: fixture chứng minh prototype receipt không đọc như production receipt.
- [ ] T-5703 Đối chiếu upstream Taste, Anthropic frontend-design, Impeccable, Google Design.md, Vercel, W3C/Playwright/NNG ở version hiện hành; kiểm license/telemetry/permission/trigger — Gate: claim có nguồn pin, mức kiểm và giới hạn.

## Lát 1 — Factory routing và design contract

- [ ] T-5704 SPEC route design_first, existing_design_system, fast_ui_change, non_ui, uncertain — Gate: positive/negative routing eval, API-only và bugfix không route nhầm.
- [ ] T-5705 Nâng Product/Design Brief với audience, jobs, domain, content/data, brand, viewport, success metric, assumptions, anti-goals — Gate: fixtures thiếu trường theo route fail; non-UI không bị bắt.
- [ ] T-5706 Mở rộng art-direction rationale/Design Options; 2–3 hướng nhẹ chỉ khi hướng mới/bất định cao — Gate: eval phân biệt hướng khác nhau thật với đổi màu/bo góc.
- [ ] T-5707 Nối Factory với /ui-design, /ux-flow, /ux-research theo tín hiệu; không thêm skill nếu chưa có khoảng trống — Gate: routing, mirror và factory fixtures xanh.

## Lát 2 — Frontend-only Prototype Engine

- [ ] T-5708 Định nghĩa prototype contract, mock adapter, deterministic fixtures, route/state/interaction coverage, reset/persistence, API-shape mapping và production boundary — Gate: negative fixtures chặn credentials, side effects, real-user data.
- [ ] T-5709 Nâng preview path để chạy prototype độc lập backend trên stack hỗ trợ; không ép framework mới — Gate: clean install/build/preview smoke.
- [ ] T-5710 Tạo prototype receipt có source SHA, artifact digest, fixture revision, environment, browser/viewport và smoke — Gate: sai digest, stale receipt, thiếu browser và nhầm production đều fail-closed.
- [ ] T-5711 Browser acceptance cho core journeys, viewport, keyboard, responsive, loading/empty/error/success/recovery — Gate: interaction/focus/viewport failure làm test fail.

## Lát 3 — Anti-Slop và Visual Quality

- [ ] T-5712 Taxonomy anti-pattern theo ngữ cảnh; rule có rationale, severity, waiver và fixtures dương/âm — Gate: không có aesthetic hard-ban thiếu context/negative tests.
- [ ] T-5713 Visual critique report gồm vùng/viewport/state, evidence, brief criterion, impact, recommendation, confidence và Pass/Fail/Not tested/N/A — Gate: không Pass khi thiếu evidence.
- [ ] T-5714 Kết hợp browser interaction, screenshot regression, accessibility và human critique — Gate: pixel diff pass nhưng interaction/a11y fail vẫn overall fail.

## Lát 4 — Approval, baseline và backend unlock

- [ ] T-5715 Tái sử dụng stage approval hoặc subtype sau audit; ghi authority, revision, timestamp, decision, note — Gate: agent không tạo human approval; view/silence không approve.
- [ ] T-5716 Immutable baseline manifest liên kết brief/SPEC, SHA, digest, tokens/components, viewport/browser, evidence và approval — Gate: sửa sau duyệt tạo revision mới.
- [ ] T-5717 Feedback thành task/decision có ID; quản lý changes_requested/superseded/re-approval — Gate: feedback tồn tại qua restart/retry.
- [ ] T-5718 Backend-unlock condition chỉ cho route cần approval; vẫn yêu cầu architecture/data/API/threat model và hard gates — Gate: approval không bypass G4/G5/G7.

## Lát 5 — Benchmark và learning

- [ ] T-5719 Eval corpus tối thiểu sáu archetype, brief/fixtures/viewport/license pin và held-out split — Gate: manifest hợp lệ, không asset thiếu quyền.
- [ ] T-5720 Paired benchmark baseline/candidate cùng brief, stack, model budget, environment và viewport; blind review nếu khả thi — Gate: lệch điều kiện là inconclusive.
- [ ] T-5721 Pilot ít nhất hai archetype; ghi kết quả, giới hạn, thất bại, adopt/adjust/rollback — Gate: raw evidence/digest và reviewer độc lập.
- [ ] T-5722 Project-scoped Design Memory cho approved/rejected patterns và regressions; không lưu dữ liệu nhạy cảm — Gate: provenance/retention, không ghi đè baseline.
- [ ] T-5723 Đo token/cost/context và quality-adjusted cost; chỉ bật mặc định phần có paired evidence — Gate: so với baseline cũ.

## Lát 6 — Tích hợp và phát hành

- [ ] T-5724 Cập nhật Factory, method, skill metadata/mirrors, docs index, installer và examples — Gate: installer repo tạm, mirror equality, links/routing xanh.
- [ ] T-5725 Cập nhật blueprint/modules và migration theo ID ổn định — Gate: compose không mất trạng thái hoặc hạ MUST.
- [ ] T-5726 Full validation, acceptance, security/privacy, browser/E2E và release-check; audit docs/skill/guard/receipt — Gate: required checks pass, 0 blocker, evidence đúng SHA.
- [ ] T-5727 Trình GO/NO-GO, phát hành và rollback; rollout opt-in/canary trước khi cân nhắc default — Gate: release/migration/rollback evidence.

## Điều kiện chuyển lát

Lát 0 trước schema/state/receipt; SPEC và Lát 1 trước prototype code; Lát 2 trước approval baseline; Lát 3 trước anti-slop CI gate; Lát 4 trước backend unlock; Lát 5 trước default rollout hoặc tuyên bố cải thiện; Lát 6 sau pilot và review.
