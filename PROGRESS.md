# PROGRESS.md — Khung X-Templates

> Giai đoạn hiện tại: G8 Vận hành & tiến hoá (khung 3.39.0, pha `harden` — D-136) · Cập nhật: 2026-12-08

## Đang làm

- **Mở rộng catalog theo dự án** (D-776, [ADR-0146](docs/adr/0146-project-specific-ui-ux-catalog.md), bổ sung vào PR #1117 theo yêu cầu chủ dự án ngày 2026-12-08): thêm 19 specialist và 19 method, tổng 40 skill/24 UI/UX; [catalog](framework/06-design-ux/skill-catalog.md), [phạm vi nguồn và bằng chứng](research/2026-12-08-ui-ux-specialist-catalog.md). Bổ sung Figma/native, research/analytics/A-B, a11y/content, chart/diagram, illustration/brand/presentation, marketing/demo/store/rebuild/reference. Giữ gate/schema/quyền/reviewer; chưa merge/phát hành.
- **Bổ sung từ stored mục 06** (D-775, [ADR-0145](docs/adr/0145-focused-ui-ux-skills.md), cùng PR #1117): thêm `ui-system`, `ui-motion`, `ux-flow`, mirror và bốn method nạp theo nhiệm vụ; [nguồn, lựa chọn và bằng chứng](research/2026-12-08-stored-ui-ux-skills.md). Không đổi gate/schema/reviewer; chưa merge/phát hành.
- **Nâng năng lực frontend/UI/UX** (D-774, [ADR-0144](docs/adr/0144-ui-design-capability.md), từ nhánh `feat/frontend-design-capability-20261207` vào PR #1117): đã triển khai `ui-design`, nối `ui-verify`, method/brief/rubric và sửa tag a11y; [nghiên cứu và bằng chứng](research/2026-12-07-frontend-design-capability.md). Giữ nội dung kế hoạch 5 bước hiện có của PR; chưa merge/phát hành. Browser E2E và paired benchmark còn chưa xác nhận.
- **Vòng harden một phiên** ([PLAN-harden-2026-12-06](docs/autopilot/PLAN-harden-2026-12-06.md), D-755). Đã merge T-5291…T-5301, T-5320 (#1107, 850 🔴, ADR-0140), T-5321 (#1101), T-5322 (#1102); main `968dd63f`. Tick + bằng chứng T-5293…T-5301, T-5320, T-5321 ở nhánh sổ `chore/harden-ledger-1` (chưa push).
- **Đang dở:**
  1. **#1108** (T-5323) đã merge `41642557`; nợ rà → AUD-HAR-861…867 (861/862 🟠 → T-5327, worktree `t5327`, dòng PLAN chưa commit).
  2. **T-5324** (worktree `t5324`, `executor-deep`): guard 806 (hạn 2026-12-11), 847, 848, 851; ADR-0141 nâng trần guard; đang chốt.
  3. **T-5325** (worktree `t5325`): 811 xong cục bộ (`served_percent`, `deploy.exit_code: null`), Gate xanh — PR nháp, review rồi ready.
- **Nhánh sổ** (`chore/harden-ledger-1`): D-765 (bỏ phép nới tầng dữ liệu, ADR-0139), D-766 (AUD-HAR-689 phương án A; lời gọi `note_pr` thuộc T-3853), D-767 (AUD-HAR-725), D-768 (chấp nhận có hạn 752/721: merge #1075 do tài khoản chủ, không phải steward hay phiên cục bộ), D-769 (chấp nhận có hạn 689); thêm AUD-HAR-860 🟢 (chặn oan luật T-5320). `loop decide` đọc sổ mọi nhánh remote nên không trùng D-757…764 của nhánh cloud — không cần chờ.
- Còn mở trước cổng ký: 855 🟠 (guard, T-5326 sau T-5324 vì cùng tệp), 861/862 🟠 (T-5327); 690 phần changelog.d/scriv, 687, 684 (hạn 2027-01-21); nợ 🟢 812–814, 840. [SPEC-perm-check](docs/specs/SPEC-perm-check.md) (D-754) và [SPEC-session-check](docs/specs/SPEC-session-check.md) (D-752): mới có SPEC, chưa có mã (T-5281…T-5290 chưa mở trong PLAN).
- **L4 canary** ([PLAN](docs/autopilot/PLAN-l4-canary-2026-12-03.md), ADR-0136, SPEC 1.4): T-5253…5256, 5279, 5280 xong; còn T-5257 (halt), T-5258 (thử trọn vòng, adapter giả).
- 2026-11-29 **3.37.0**, 2026-12-01 **3.39.0** đã phát hành (tag `v3.39.0` ở `943ba624`, D-679). Dự án đích ([registry](docs/ops/registry.json)) ở 3.34.0, X-Scanner 3.29.0 (D-609), X-Agents loại (D-610).

## Tiếp theo
1. PR sổ → T-5325 (review trước ready) → T-5324 → T-5327. Sau mỗi merge, nhánh sau **merge `origin/main` vào nhánh** (không rebase nhánh đã đẩy, không force-push).
2. T-5326 (855, guard, sau T-5324).
3. Ghi nợ: `pr reviewed --head` nhận SHA không tồn tại (đã gặp ở #1093).
4. Cổng ký (PLAN-harden §Cổng ký): `audit delta`, trả nợ review theo lô (`reviewer-alt` song song), chấp nhận có hạn các mục không sửa được kèm D-NNN, `loop verify --all`, `release-check --json`, `signoff-package` → `GO-NO-GO.md` → `release-sign`.
5. Hạn: **2026-12-11** (806), 2026-12-15 (790, 801–803, 808), 2026-12-31 (nợ 🟢 nhiều mục), **2027-01-21** (xét lại guard, sandbox Bash opt-in D-331/D-332, AUD-SEC-406/931/943/955/965). Chờ người: T-5275, T-5269/5270 (≥ 2026-12-18), T-5218, T-4007, `XT_STEWARD_TOKEN`, Dependabot security updates (RUNBOOK-PR-STEWARD §1).
6. Giữ cổng: C901 ≤ 10, `mypy --strict`, coverage dòng + nhánh 100 %, `changelog-check`, trần byte (ADR-0043); `scripts/xt.py` ~23578 dòng, trần 23626 (mã mới ở mô-đun riêng); không `noqa`/pragma; nới trần chỉ bằng ADR.

## Quyết định
> Chi tiết ở `docs/adr/` và `docs/autopilot/DECISIONS.md` (D-NNN); ở đây chỉ giữ điều chưa có nhà khác.
- D-752/753 (session-check, sandbox hướng 1, chưa bật), **D-754** (perm-check chỉ đọc; script cài do chủ chạy; agent/trình cài **không** ghi `~/.claude` hay `autoMode`, ADR-0127), **D-755** (PLAN-harden 11 task theo chủ đề), **D-756** (rollback canary thủ công ghi lý do `manual`, thiếu biên nhận ghim thì exit 2, chặn `XT_CANARY_*` ở `deploy_env_pass`).
- **D-765…D-768** (nhánh sổ, chưa merge): xem mục Đang làm.
- Khung = thư viện yêu cầu có ID + ghép blueprint + máy kiểm "xong" (ADR-0001); hook fail-open về luồng, fail-closed về hành động nguy hiểm (ADR-0002). CPython ≥ 3.13, CI 3.15.2 (ADR-0094); PROGRESS chỉ ghi SHA trên `main` (squash-merge). Commit/PR không ghi tên model hay URL phiên (LOOP-HARNESS-027).
- Autopilot tự duyệt (ADR-0008), một phiên (ADR-0009); merge ghim head (ADR-0027/0036); guard không hỏi người (ADR-0018/0019); reviewer top-1 xhigh nhận `clean` với mọi người viết (ADR-0132); 🔴 sửa trong PR, 🟠/🟢 ghi nợ (ADR-0062).
- **Vận hành đã học**: sổ quyết định chỉ sửa bằng Edit/`loop decide` (guard chặn Bash); lệnh Bash chia nhỏ, `git commit` ở lệnh riêng; bộ phân loại Auto đã chặn 4 lần, bị chặn là kết luận; hàng đợi tác vụ nặng của `dev-task.sh` đã gỡ (ADR-0143), task chạy thẳng; tải máy cao (load ~68/20 nhân khi ≥ 3 executor + gate) làm cổng commit hết giờ — tối đa 2 executor nặng cùng lúc; SHA sửa trong sổ audit ghi 8 ký tự và cập nhật sau mỗi rebase.

## Bàn giao phiên
- 2026-12-07 · SHA cuối trên `main`: `41642557` (#1108) · nhánh làm việc: `chore/harden-ledger-1` (PR sổ) · Worktree còn dở (đừng xoá): `t5324`, `t5325`, `t5327`. Máy: 18 CPU sau khởi động lại.
- `loop status`: verdict continue, vòng gắn phiên này (`loop attach`). Bộ phân loại Auto từ chối 5 lần (gần nhất 2026-12-06T17:27:01Z).
- Cần người quyết: T-5287…T-5290 (perm-check) có giao `executor-deep` không.
- Số đo PR (`pr stats --days 7`, đo 2026-12-06):

| PR merge trong 7 ngày (từ 2026-11-29) | Giá trị |
|---|---|
| PR đã merge | 153 |
| Lead time mở → merge (trung vị · P95) | 0.22 giờ · 3.75 giờ |
| Run CI `pull_request` mỗi PR (trung vị · P95 · tổng) | 1 · 4 · 272 |
| Run `failure` · `cancelled` (tỉ lệ) | 32 · 32 (24%) |
| PR làn chuẩn (`xt-standard-lane`) | 34 |
| PR revert | 0 |
| Push (head SHA riêng biệt) mỗi PR (trung vị · P95 · tổng) | 1 · 3 · 253 |
| PR xanh ngay lần push đầu | 107/153 (70%) |
| Run `cancelled` cùng SHA với run khác | 11 |

- Container mới: `scripts/dev-task.sh setup`; trước khi đẩy `gate-fast`, CI là cổng đầy đủ. Cắt bản: CPython 3.15.2 (`dev-task.sh bootstrap`), ký `python3 scripts/xt.py release-sign --note …`; `release-check` chạy ở worktree sạch, G7 cần `fetch --unshallow --tags`.
