# PLAN — Phiên chính tự chủ: một lệnh khởi động, việc người cuối kế hoạch, guard chỉ chặn nguy hiểm

> Duyệt: D-762 (phiên chính tự duyệt, ADR-0008) · Spec: [SPEC-up](../specs/SPEC-up.md) 1.0 · Nghiên cứu:
> [2026-12-06-autonomous-main-session](../../research/2026-12-06-autonomous-main-session.md) · Quyết định D-757…D-761 · ADR-0137 · Pha `build`, quy mô S.

## Mục tiêu
Clone → cài → `xt.py up --apply --plan <PLAN>` là đủ để phiên tự kiểm, tự sửa phần đảo ngược được, hỏi người **một lần**, khởi vòng
và chạy tới hết việc; việc cần người tự xếp cuối; guard thôi chặn nhầm lệnh vô hại. Chỉ số: số lệnh vô hại bị chặn trong corpus
(đo 2026-12-06: 3/31) về 0, corpus nguy hiểm giữ 100 % chặn; phiên mới có vòng chạy sau một lệnh.

## Ngân sách
- Số vòng theo `--single-session`. Timeout mỗi Gate 1200 giây. Chi phí dịch vụ ngoài 0. Tối đa 3 việc cùng lúc, `files:` không giao.
- PR: mỗi lát một PR nháp trên nhánh của phiên; chỉ mở khi PR đáy của hàng (hiện #1091, #1092 của phiên khác) đã merge (`LOOP-STOP-031`).

## Task

### Lát 1 — nghiên cứu, quyết định, hợp đồng
- [x] `T-5302` nghiên cứu, D-757…D-762, ADR-0137, SPEC-up 1.0, PLAN này; SPEC-session-check/perm-check ghi "lệnh riêng thay bởi SPEC-up" (files: research/2026-12-06-autonomous-main-session.md, docs/specs/SPEC-up.md, docs/specs/SPEC-session-check.md, docs/specs/SPEC-perm-check.md, docs/adr/0137-one-command-session-start.md, docs/autopilot/DECISIONS.md, docs/autopilot/PLAN-autonomy-2026-12-06.md, CHANGELOG.md) — Gate: `python3 scripts/xt.py checks && python3 -m unittest tests.test_docs_budget`

### Lát 2 — một lệnh khởi động
- [x] `T-5303` thuộc tính `(người: lý do)`: `loop init` tự `defer` task mở có khoá này (SPEC-up §2.6, ca U-09); mẫu PLAN thêm mục cuối "Việc cần người" (sau: T-5302; files: scripts/xt.py, framework/templates/PLAN.md, tests/test_xt_loop.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_xt_loop`
- [x] `T-5304` `xt.py up` chỉ đọc: UP-01…UP-11, `--json`, `--offline`, `--brief`, `--mode`, `--payload` (ca U-01…U-03, U-06, U-07, U-09…U-12); dòng README §Công cụ, `typecheck` ở xt.yaml, `optional_scripts` của install.py, danh sách `.pyz` (sau: T-5303; files: scripts/xt_up.py, scripts/xt.py, tests/test_up.py, README.md, xt.yaml, scripts/install.py, scripts/xt_pack.py, CHANGELOG.md; topo: review) — Gate: `python3 -m unittest tests.test_up tests.test_xt.CliContractTest`
- [x] `T-5305` `xt.py up --apply`: `doctor --fix --offline`, PATCH cài đặt merge kèm tệp giá trị cũ, `tmp-clean`, `loop init --plan` (ca U-04, U-05, U-08) (sau: T-5304; files: scripts/xt_up.py, tests/test_up.py, CHANGELOG.md; topo: review) — Gate: `python3 -m unittest tests.test_up`
- [x] `T-5306` nối vào phiên: SessionStart chạy `up --offline --brief` với payload khi chưa có vòng (trong trần 9 800 ký tự); README autopilot Pha 0, SESSION-SETUP, skill `/autopilot` bước 0 và CLAUDE.md trỏ về `up`; giao thức `send_later` sau hạn mức ở phiên cloud (D-761) (sau: T-5305; files: .claude/hooks/session-start.sh, framework/11-autonomous-loop/README.md, docs/ops/SESSION-SETUP.md, .claude/skills/autopilot/SKILL.md, CLAUDE.md, tests/test_hooks.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_hooks tests.test_docs_budget`

### Lát 3 — guard chỉ chặn nguy hiểm
- [x] `T-5307` sửa ca bộ đọc chặn nhầm: ngoặc trong nháy bên trong `$( )` (D-764 thu hẹp D-760 — heredoc vào stdin `python3` vốn cho chạy, script `sed` động chặn đúng); ca vô hại (phải cho chạy) cạnh biến thể nguy hiểm (phải chặn) ở corpus guard (sau: T-5302; files: .claude/hooks/guard.py, tests/test_guard_corpus.py, docs/autopilot/DECISIONS.md, CHANGELOG.md; exec: deep; topo: review) — Gate: `python3 -m unittest tests.test_guard_corpus tests.test_guard_fuzz tests.test_green_shell tests.test_green_gh tests.test_signoff2_scripts tests.test_audit_dot4_har`

### Việc cần người (cuối kế hoạch — `loop init` tự defer)
- [ ] `T-5308` xác nhận giao thức tiếp tục sau hạn mức: phiên cloud chạm hạn mức thật rồi tự nối nhờ `send_later` (D-761); ghi kết quả vào nghiên cứu §7 (người: cần một lần chạm hạn mức thật và chủ xác nhận phiên đã tự nối; sau: T-5306; files: research/2026-12-06-autonomous-main-session.md) — Gate: `grep -q "D-761: đã đo" research/2026-12-06-autonomous-main-session.md`

Việc cần người ở PLAN khác (giữ ID, không chép): T-5275 (chặn ghi ngoài thư mục làm việc — thử trên máy chủ), T-5269/T-5270
(≥ 2026-12-18, số 14 ngày), T-5218 (ngân sách token), T-4007; `XT_STEWARD_TOKEN`, Dependabot security updates (RUNBOOK-PR-STEWARD §1).
