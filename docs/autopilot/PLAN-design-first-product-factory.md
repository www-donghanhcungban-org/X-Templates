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

- [ ] `T-5701` Đối chiếu ADR-0075, ADR-0083, ADR-0144…0146, lifecycle, stage ledger, receipt, acceptance lock, UI gates và Factory Pilot 2; lập bảng overlap/conflict/consumer — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5702` Xác minh schema/consumer stage approval, deploy receipt, artifact digest, acceptance evidence, UI review; quyết định reuse/extend bằng D-NNN — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5703` Đối chiếu upstream Taste, Anthropic frontend-design, Impeccable, Google Design.md, Vercel, W3C/Playwright/NNG ở version hiện hành; kiểm license/telemetry/permission/trigger — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).

## Lát 1 — Factory routing và design contract

- [ ] `T-5704` SPEC route design_first, existing_design_system, fast_ui_change, non_ui, uncertain; cập nhật Factory routing và prompt eval — Gate: `python3 -m unittest tests.test_skill_routing tests.test_skills_spec`.
- [ ] `T-5705` Nâng Product/Design Brief với audience, jobs, domain, content/data, brand, viewport, success metric, assumptions, anti-goals — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5706` Mở rộng art-direction rationale/Design Options; 2–3 hướng nhẹ chỉ khi hướng mới/bất định cao — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5707` Nối Factory với /ui-design, /ux-flow, /ux-research theo tín hiệu; không thêm skill nếu chưa có khoảng trống — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).

## Lát 2 — Frontend-only Prototype Engine

- [ ] `T-5708` Định nghĩa prototype contract, mock adapter, deterministic fixtures, route/state/interaction coverage, reset/persistence, API-shape mapping và production boundary — Gate: `cd framework/templates/packs/web-api-ts/starter && pnpm test:prototype`.
- [ ] `T-5709` Nâng preview path để chạy prototype độc lập backend trên stack hỗ trợ; không ép framework mới — Gate: `cd framework/templates/packs/web-api-ts/starter && pnpm typecheck && pnpm test:prototype`.
- [ ] `T-5710` Tạo prototype receipt có source SHA, artifact digest, fixture revision, environment, browser/viewport và smoke — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5711` Browser acceptance cho core journeys, viewport, keyboard, responsive, loading/empty/error/success/recovery — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).

## Lát 3 — Anti-Slop và Visual Quality

- [ ] `T-5712` Taxonomy anti-pattern theo ngữ cảnh; rule có rationale, severity, waiver và fixtures dương/âm — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5713` Visual critique report gồm vùng/viewport/state, evidence, brief criterion, impact, recommendation, confidence và Pass/Fail/Not tested/N/A — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5714` Kết hợp browser interaction, screenshot regression, accessibility và human critique — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).

## Lát 4 — Approval, baseline và backend unlock

- [ ] `T-5715` Tái sử dụng `xt_design`/`docs/autopilot/DESIGN.json` và `stage design-submit`, human-only `stage approve --design`, `stage design-check`; route Design-First mặc định khai `Duyệt thiết kế: khách` — Gate: `python3 -m unittest tests.test_design_gate` (đã có cơ chế và test hiện hành; PR bổ sung route/template).
- [ ] `T-5716` Thêm `framework/templates/DESIGN-BASELINE.md` làm evidence file đã commit, liên kết brief/SPEC, source SHA, artifact digest, tokens/components, viewport/browser và evidence; `DESIGN.json` khóa SHA-256 — Gate: `python3 -m unittest tests.test_design_gate` (bổ sung fixture kiểm template trong PR).
- [ ] `T-5717` Feedback thành task/decision có ID; quản lý changes_requested/superseded/re-approval — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5718` Mở rộng `xt_design` với `(design: yes)` để giữ backend/API/database/infra trực tiếp; `(ui: yes)` tiếp tục định tuyến specialist; task backend phải khai `after: <prototype-task>` — Gate: `python3 -m unittest tests.test_design_gate`.

## Lát 5 — Benchmark và learning

- [ ] `T-5719` Eval corpus tối thiểu sáu archetype, brief/fixtures/viewport/license pin và held-out split — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5720` Paired benchmark baseline/candidate cùng brief, stack, model budget, environment và viewport; blind review nếu khả thi — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5721` Pilot ít nhất hai archetype; ghi kết quả, giới hạn, thất bại, adopt/adjust/rollback — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5722` Project-scoped Design Memory cho approved/rejected patterns và regressions; không lưu dữ liệu nhạy cảm — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5723` Đo token/cost/context và quality-adjusted cost; chỉ bật mặc định phần có paired evidence — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).

## Lát 6 — Tích hợp và phát hành

- [ ] `T-5724` Cập nhật Factory, method, skill metadata/mirrors, docs index, installer và examples — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5725` Cập nhật blueprint/modules và migration theo ID ổn định — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5726` Full validation, acceptance, security/privacy, browser/E2E và release-check; audit docs/skill/guard/receipt — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).
- [ ] `T-5727` Trình GO/NO-GO, phát hành và rollback; rollout opt-in/canary trước khi cân nhắc default — Gate: `python3 scripts/xt.py validate` (implementation task must add and run its dedicated positive/negative tests before merge).

## Điều kiện chuyển lát

Lát 0 trước schema/state/receipt; SPEC và Lát 1 trước prototype code; Lát 2 trước approval baseline; Lát 3 trước anti-slop CI gate; Lát 4 trước backend unlock; Lát 5 trước default rollout hoặc tuyên bố cải thiện; Lát 6 sau pilot và review.
