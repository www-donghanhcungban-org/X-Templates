# PROGRESS.md — Khung X-Templates

> Giai đoạn hiện tại: G8 Vận hành & tiến hoá (khung 3.39.0, pha `harden` — D-136) · Cập nhật: 2026-12-07

## Đang làm

- **Vòng harden một phiên** ([PLAN-harden-2026-12-06](docs/autopilot/PLAN-harden-2026-12-06.md), D-755). Đã merge T-5291…T-5301, T-5320 (#1107, 850 🔴, ADR-0140), T-5321 (#1101), T-5322 (#1102); main `968dd63f`. Tick + bằng chứng T-5293…T-5301, T-5320, T-5321 ở nhánh sổ `chore/harden-ledger-1` (chưa push).
- **Đang dở:**
  1. **#1108** (T-5323: 853, 845, lô B/F; worktree `t5323`): nháp, đã merge `origin/main`, Gate + `gate-fast` xanh; `reviewer-alt` đang rà — sạch thì `gh pr ready` (chạm cổng merge: review trước ready).
  2. **T-5324** (worktree `t5324`, `executor-deep`): guard 806 (hạn 2026-12-11), 847, 848, 851; guard đang đúng trần 24.902 — tăng thì ADR-0141.
  3. **T-5325** (worktree `t5325`, `executor`): 811 — `rollback_E` nhận 100 sau thăng cấp, `deploy.exit_code: null` khi GO bị rút trước shift.
- **Nhánh sổ** (`chore/harden-ledger-1`): D-765 (bỏ phép nới tầng dữ liệu, ADR-0139), D-766 (AUD-HAR-689 phương án A; lời gọi `note_pr` thuộc T-3853), D-767 (AUD-HAR-725), D-768 (chấp nhận có hạn 752/721: merge #1075 do tài khoản chủ, không phải steward hay phiên cục bộ); thêm AUD-HAR-860 🟢 (chặn oan luật T-5320). `loop decide` đọc sổ mọi nhánh remote nên không trùng D-757…764 của nhánh cloud — không cần chờ.
- Còn mở trước cổng ký: 689 🟠 (cùng T-3853 — cần chấp nhận có hạn mới qua `--strict`), 855 🟠 (guard, làm sau T-5324 vì cùng tệp); 690 phần changelog.d/scriv, 687, 684 (hạn 2027-01-21); nợ 🟢 812–814, 840. [SPEC-perm-check](docs/specs/SPEC-perm-check.md) (D-754) và [SPEC-session-check](docs/specs/SPEC-session-check.md) (D-752): mới có SPEC, chưa có mã (T-5281…T-5290 chưa mở trong PLAN).
- **L4 canary** ([PLAN](docs/autopilot/PLAN-l4-canary-2026-12-03.md), ADR-0136, SPEC 1.4): T-5253…5256, 5279, 5280 xong; còn T-5257 (halt), T-5258 (thử trọn vòng, adapter giả).
- 2026-11-29 **3.37.0**, 2026-12-01 **3.39.0** đã phát hành (tag `v3.39.0` ở `943ba624`, D-679). Dự án đích ([registry](docs/ops/registry.json)) ở 3.34.0, X-Scanner 3.29.0 (D-609), X-Agents loại (D-610).

## Tiếp theo
1. #1108: review → `pr reviewed` → `ready` → `merge-watch`. Sau mỗi merge, nhánh sau **merge `origin/main` vào nhánh** (không rebase nhánh đã đẩy, không force-push). Hàng đợi PR: #1108 → T-5324 → T-5325 → nhánh sổ (hoặc gộp sổ vào PR sửa kế).
2. T-5326 (855, guard, sau T-5324); 689 → chấp nhận có hạn kèm D-NNN.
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
- **Vận hành đã học**: sổ quyết định chỉ sửa bằng Edit/`loop decide` (guard chặn Bash); lệnh Bash chia nhỏ, `git commit` ở lệnh riêng; bộ phân loại Auto đã chặn 4 lần, bị chặn là kết luận; `XT_DEVQ=off` đặt ở `.claude/settings.local.json` (gitignore) ở gốc repo và worktree `agent-aaa…` theo yêu cầu bỏ hàng đợi CPU — worktree khác cần tự đặt hoặc chạy `XT_DEVQ=off scripts/dev-task.sh …`; tải máy cao (load ~68/20 nhân khi ≥ 3 executor + gate) làm cổng commit hết giờ — tối đa 2 executor nặng cùng lúc; SHA sửa trong sổ audit ghi 8 ký tự và cập nhật sau mỗi rebase.

## Bàn giao phiên
- 2026-12-07 · SHA cuối trên `main`: `968dd63f` (#1107) · nhánh làm việc: `chore/harden-ledger-1` (đã merge main, 3 commit sổ chưa push) · PR mở: #1108. Worktree còn dở (đừng xoá): `t5323` (#1108), `t5324`, `t5325`. Máy: 18 CPU sau khởi động lại.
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
