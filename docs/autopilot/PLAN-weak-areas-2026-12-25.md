# PLAN — Nâng các mục còn yếu tới trần của công nghệ hiện tại

> Lập 2026-12-25 theo yêu cầu của chủ dự án; duyệt D-972. Bằng chứng: [hồ sơ](../../research/2026-12-25-weak-areas-ceiling.md).

## Mục tiêu

Mỗi mục yếu đo ngày 2026-12-25 có việc cụ thể và phép đo. Chỗ công nghệ chưa vượt được thì ghi rõ, không khai đã đạt.

**Không làm:** tệp đính kèm, passkey cho `web-api-ts`, bộ chấm gu bằng model, tách `xt.py` cho gọn, compat 3.13 chạy tập chọn (sáu việc bị phản biện loại, lý do ở hồ sơ).

## Ngân sách

- Số vòng: 120 · Chi phí dịch vụ ngoài: 0 USD khi chủ chưa duyệt · Timeout Gate: 1200 giây
- Tối đa ba việc cùng lúc. Mỗi PR báo số dòng khung thêm và bớt, không tính test.

## Việc

### Đợt 1: nhanh và chắc

- [x] `T-5854` Ca đột biến `web-api-ts` chỉ chạy khi chính gói đó đổi (cỡ S; files: tests/pack_mutants.py, tests/test_packs.py) — Gate: `python3 -m unittest tests.test_packs`
- [x] `T-5855` Nhớ kết quả biên dịch guard trong cùng tiến trình (cỡ S; files: scripts/xt.py, scripts/xt_adapter.py) — Gate: `python3 -m unittest tests.test_adapters tests.test_pinned_bytecode`
- [x] `T-5856` Cache 1 giờ riêng cho `executor-deep` (cỡ S; files: .claude/agents/executor-deep.md) — Gate: `python3 -m unittest tests.test_codex_harness`
- [x] `T-5857` Thu gọn bảng skill của repo khung về dưới 8.000 ký tự (cỡ S; files: .claude/settings.json) — Gate: `python3 -m unittest tests.test_skill_routing`
- [x] `T-5858` Tắt tool PowerShell mặc định, `doctor` báo khi bật lại (cỡ S; files: .claude/settings.json, scripts/xt_perm.py) — Gate: `python3 -m unittest tests.test_hook_matchers tests.test_doctor`
- [x] `T-5859` Dọn sổ nợ theo bằng chứng, nhắc `pr next` để ghi `merged` (cỡ S; files: docs/ops/AUDIT-STATUS.md, scripts/xt_merge_intent.py, tests/test_merge.py, docs/adr/0197-merge-watch-reminder.md, CHANGELOG.md) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict`
- [x] `T-5860` `web-app-ts`: khoá đăng nhập theo tài khoản, cookie `__Host-` (cỡ S; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [x] `T-5861` `web-api-ts`: giới hạn đăng nhập theo IP, đúng sau proxy (cỡ S; files: framework/templates/packs/web-api-ts/) — Gate: `python3 -m unittest tests.test_packs`

### Đợt 2: gói mã đủ cho sản phẩm thật

- [x] `T-5862` `web-app-ts`: token theo vai trò, nhãn trạng thái, ba bộ diện mạo (cỡ M; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [x] `T-5863` `web-app-ts`: xác minh email và quên mật khẩu chung một luồng (cỡ L; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [ ] `T-5864` `web-app-ts`: màn thành viên, lời mời, đổi tổ chức (cỡ M; sau: T-5863; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [ ] `T-5865` `web-app-ts`: trường quan hệ, khoá ngoại ghép giữ cô lập tổ chức (cỡ M; sau: T-5862; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [ ] `T-5866` `web-app-ts`: TOTP và mã dự phòng cho chủ tổ chức, hạn phiên khi không dùng (cỡ L; sau: T-5864; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [x] `T-5867` `web-app-ts`: lệnh sao lưu và khôi phục, CI đọc lại được dữ liệu (cỡ M; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [x] `T-5868` `web-app-ts` chạy sau Caddy HTTPS trong CI, hai cấu hình sai phải đỏ (cỡ M; sau: T-5860; files: framework/templates/packs/web-app-ts/, .github/workflows/) — Gate: `python3 -m unittest tests.test_ci`
- [x] `T-5869` `web-api-ts`: tắt êm khi nhận SIGTERM, biến `HOST` (cỡ S; files: framework/templates/packs/web-api-ts/) — Gate: `python3 -m unittest tests.test_packs`

### Đợt 3: bảo mật và nợ

- [ ] `T-5870` Đo sandbox thật thay cho đọc khai báo, quyết lại AUD-SEC-406 (cỡ M; files: scripts/xt_session.py, docs/adr/) — Gate: `python3 -m unittest tests.test_doctor`
- [ ] `T-5871` Lô guard dưới trần dòng: AUD-SEC-1051, 126, 127; AUD-HAR-488 ở PR riêng (cỡ M; files: .claude/hooks/guard.py) — Gate: `python3 -m unittest tests.test_guard_fuzz`
- [x] `T-5872` Dự án khai rõ check nào kiểm mã; bản đầu chỉ cảnh báo (cỡ M; files: scripts/, framework/templates/xt.yaml) — Gate: `python3 -m unittest tests.test_merge_context`

  D-1038 thay bước chỉ cảnh báo bằng yêu cầu xác nhận thủ công khi thiếu bằng chứng.
  #1575 và #1577 đã triển khai [ADR-0210](../adr/0210-ci-evidence.md). Ngày 31/12 trên
  `019e2640`, Gate thoát 0 và G4 trong `python3 research/evidence/ci-evidence-identity-repro.py`
  trả `human` khi chỉ có `pr-title` xanh. Mẫu `xt.yaml` khai `merge_code_checks: quality`.


### Đợt 4: dự án thật

- [ ] `T-5873` Gộp ba chiều tự động khi nâng; đo trước, gộp sạch dưới một nửa thì dừng (cỡ M; files: scripts/xt_upgrade_txn.py) — Gate: `python3 -m unittest tests.test_upgrade_rehearsal`
- [x] `T-5874` `registry sync` đọc bản và blueprint thật, đo độ trễ theo ngày (cỡ M; files: scripts/xt_registry_usage.py, docs/ops/registry.json) — Gate: `python3 -m unittest tests.test_registry`
- [ ] `T-5875` Ghép blueprint cho một dự án mẫu rồi đo, đạt mới làm tiếp bảy dự án (D-964) (cỡ L; files: docs/ops/registry.json) — Gate: `python3 -m unittest tests.test_registry`

### Đợt 5: chất lượng agent và thiết kế

[D-1043](PLAN-harden-ui-quality.md) ghép T-5864 và T-5880…5883 vào [luồng mời thành viên](../ops/UI-QUALITY-PILOT.md).
Giữ Gate và ID tại đây. Trong phạm vi D-1006, ưu tiên T-5969…5976 để trả nợ kiểm giao diện.

- [x] `T-5876` Bộ đo skill có được gọi không, gộp vào T-5778 (cỡ M; files: tests/fixtures/evaluation/skill-ablation/) — Gate: `python3 -m unittest tests.test_skill_routing`
- [ ] `T-5877` Viết lại 24 mô tả skill: có vế `Dùng khi`, có trần độ dài (cỡ M; sau: T-5876; files: .claude/skills/) — Gate: `python3 -m unittest tests.test_skill_routing`
- [ ] `T-5878` Đo tiền mất vì hết cache và giả lập ngưỡng nén (cỡ M; files: scripts/xt_eng/) — Gate: `python3 -m unittest tests.test_cost_baseline`
- [ ] `T-5879` Đo giá trị của review: phát hiện đúng trên mỗi USD, lỗi lọt sau merge (cỡ S; files: docs/ops/) — Gate: `python3 -m unittest tests.test_cost_baseline`
- [ ] `T-5880` Design-First dựng thẳng trên mã thật, một điểm xem sớm; tách tài liệu (cỡ M; files: docs/adr/, .claude/skills/factory/SKILL.md) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [ ] `T-5881` `web-app-ts`: màn chờ và lệnh nạp dữ liệu mẫu để xem sớm (cỡ S; sau: T-5863; files: framework/templates/packs/web-app-ts/) — Gate: `python3 -m unittest tests.test_pack_web_app`
- [ ] `T-5882` Bài kiểm thao tác theo tệp JSON, dùng lại cho mọi màn (cỡ M; files: framework/templates/ui-gates/) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [ ] `T-5883` Vòng xem ảnh tối đa hai lượt, giữ bản tốt nhất; ảnh theo vùng chỉ khi đo thắng (cỡ M; files: .claude/skills/ui-design/SKILL.md) — Gate: `python3 -m unittest tests.test_skill_routing`
- [x] `T-5884` Hồ sơ gu lấy từ chính sửa đổi của chủ, thu hẹp câu nói quá (cỡ S; files: framework/templates/DESIGN-MEMORY.md, framework/06-design-ux/industry-taste.md) — Gate: `python3 -m unittest tests.test_design_first_docs`
- [ ] `T-5885` Dò luật thừa trong guard bằng mẫu 30 hàm; dưới 300 dòng thì đóng (cỡ M; files: research/evidence/) — Gate: `python3 -m unittest tests.test_mutate_guard`

Việc đã có ở PLAN khác, làm tiếp tại đó: T-5058, T-5059, T-5060 (`site-cms-ts`), T-5851 (`reuse-check` ở dự án web), T-5853 (`--layout artifact`).

## Việc cần chủ dự án

| Việc | Nếu chưa trả lời |
|---|---|
| Duyệt và merge PR nâng ở các repo đích | Dự án ở lại bản cũ |
| Chấm mù 46 cặp màn, khoảng 100 USD tiền model | Không khai được rằng giao diện đẹp hơn |
| Vòng đo 3 của Design-First, khoảng 40–60 USD | Giữ mặc định, ghi là chưa chứng minh |
| Đo skill có được gọi không, tối đa 10 USD, chủ chạy lệnh | Hiệu quả của việc viết lại mô tả ghi là chưa đo |
| GitHub App để máy tự merge PR nâng | Người merge từng PR |
| Hạ ngưỡng nén 500K xuống 400K (D-779) | Giữ 500K |
