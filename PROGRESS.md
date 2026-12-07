# PROGRESS.md — Khung X-Templates

> Giai đoạn hiện tại: G8 Vận hành & tiến hoá (khung 3.39.0, pha `harden` — D-136) · Cập nhật: 2026-12-06

## Đang làm

- 2026-12-06 **Vòng harden một phiên** ([PLAN-harden-2026-12-06](docs/autopilot/PLAN-harden-2026-12-06.md), D-755, trần 88 vòng; `loop init` đã chạy). `release-check` vẫn **NO-GO** (`audit` 61 lỗi strict, `verify`, `review_debt`); 🔴 AUD-HAR-800 đã đóng (#1091). Xong: T-5291 (#1090: 705/709), T-5292 (#1091: 800–805, 763, 770, 809, 810), T-5298 (#1092: 722–726); #1089 (SPEC-perm-check + PLAN) merge.
- 2026-12-07 merge thêm: #1093 (T-5293), #1094 (T-5300), #1095 (T-5299), #1096 (T-5297), #1097 (T-5294); main `a9656b7a`.
- **Đang dở:**
  1. **#1098** (T-5296: 706, 707, 710, 711, 790, 808; ADR-0138; nợ 853 🟠, 854 🟢) đã merge `828c1ce7`.
  2. **#1099** (T-5295, guard find/worktree, ADR-0139; 846 đã sửa; 850 🔴 mở có từ trước → T-5320): review sạch lượt 4 ở `5205a860` (0 ca nới so với base ở cả hai chính sách), đã `ready`, `merge-watch` nền.
  3. **T-5301** (worktree `t5301`, nhánh `fix/t5301-labels`, head `f510652d`, chưa push): 742, 753, 755, 756, 761, 762, 765 đã sửa; 689 → T-5321 (phương án A); thêm T-5320, T-5321 vào PLAN. Review APPROVE ở `586411a0`, chờ xác nhận commit sửa 🟢. Sau khi #1099 merge: merge `origin/main`, PR nháp, review, ready.
- **PR sổ cuối đợt** cần: D-NNN cho (a) bỏ phép nới tầng dữ liệu của guard (ADR-0139), (b) AUD-HAR-689 phương án A, (c) AUD-HAR-725, (d) chấp nhận 752/721 — chờ nhánh `claude/agent-autonomous-session-3xe6w2` (D-757…764, ADR-0137) merge để tránh trùng số; sửa lời hàng 850 (dạng `{a[…]}>` guard đã chặn BUDGET, bỏ dẫn tệp scratchpad); 3 ca `guard-t5295r3-assign-*` thêm `POSIXLY_CORRECT=1`.
- Còn mở sau các task: AUD-HAR-752, 721 (🟠/🟢, **chấp nhận có hạn + D-NNN ở cổng ký**, không tái hiện được hoặc chỉ ảnh hưởng `merge_review: required`); 690 phần changelog.d/scriv, 687, 684 (hạn 2027-01-21); nợ mới 806–808, 811 (sửa chữ: đường cổng SLO lùi nhận percent 100), 812–814, 840. [SPEC-perm-check](docs/specs/SPEC-perm-check.md) (D-754) và [SPEC-session-check](docs/specs/SPEC-session-check.md) (D-752): mới có SPEC, chưa có mã (T-5281…T-5290 chưa mở trong PLAN).
- **L4 canary** ([PLAN](docs/autopilot/PLAN-l4-canary-2026-12-03.md), ADR-0136, SPEC 1.4): T-5253…5256, 5279, 5280 xong; còn T-5257 (halt), T-5258 (thử trọn vòng, adapter giả).
- 2026-11-29 **3.37.0**, 2026-12-01 **3.39.0** đã phát hành (tag `v3.39.0` ở `943ba624`, D-679). Dự án đích ([registry](docs/ops/registry.json)) ở 3.34.0, X-Scanner 3.29.0 (D-609), X-Agents loại (D-610).

## Tiếp theo
1. Theo dõi #1098 tới khi merge; sau mỗi merge, các nhánh sau phải **merge `origin/main` vào nhánh** (không rebase nhánh đã đẩy, không force-push).
2. T-5301 → PR. Rồi T-5320 (850 🔴, hạn 2026-12-15) và T-5321 (689, `exec: deep`).
3. Ghi nợ: `pr reviewed --head` nhận SHA không tồn tại (đã gặp ở #1093).
4. Cổng ký (PLAN-harden §Cổng ký): `audit delta`, trả nợ review theo lô (`reviewer-alt` song song), chấp nhận có hạn các mục không sửa được kèm D-NNN, `loop verify --all`, `release-check --json`, `signoff-package` → `GO-NO-GO.md` → `release-sign`.
5. Hạn: **2026-12-11** (705/709 — đã sửa #1090), 2026-12-15 (752, 790, 801–803, 808), 2026-12-31 (nợ 🟢 nhiều mục), **2027-01-21** (xét lại guard, sandbox Bash opt-in D-331/D-332, AUD-SEC-406/931/943/955/965). Chờ người: T-5275, T-5269/5270 (≥ 2026-12-18), T-5218, T-4007, `XT_STEWARD_TOKEN`, Dependabot security updates (RUNBOOK-PR-STEWARD §1).
6. Giữ cổng: C901 ≤ 10, `mypy --strict`, coverage dòng + nhánh 100 %, `changelog-check`, trần byte (ADR-0043); `scripts/xt.py` ~23578 dòng, trần 23626 (mã mới ở mô-đun riêng); không `noqa`/pragma; nới trần chỉ bằng ADR.

## Quyết định
> Chi tiết ở `docs/adr/` và `docs/autopilot/DECISIONS.md` (D-NNN); ở đây chỉ giữ điều chưa có nhà khác.
- D-752/753 (session-check, sandbox hướng 1, chưa bật), **D-754** (perm-check chỉ đọc; script cài do chủ chạy; agent/trình cài **không** ghi `~/.claude` hay `autoMode`, ADR-0127), **D-755** (PLAN-harden 11 task theo chủ đề), **D-756** (rollback canary thủ công ghi lý do `manual`, thiếu biên nhận ghim thì exit 2, chặn `XT_CANARY_*` ở `deploy_env_pass`).
- **Chưa ghi D-NNN** (ghi ở PR sổ cuối đợt): AUD-HAR-725 (dự án đích để trống `tmp_prefix` thì `tmp-clean` từ chối exit 2, không ngầm dùng `xt-`; T-5298 đã merge); chấp nhận 752/721.
- Khung = thư viện yêu cầu có ID + ghép blueprint + máy kiểm "xong" (ADR-0001); hook fail-open về luồng, fail-closed về hành động nguy hiểm (ADR-0002). CPython ≥ 3.13, CI 3.15.2 (ADR-0094); PROGRESS chỉ ghi SHA trên `main` (squash-merge). Commit/PR không ghi tên model hay URL phiên (LOOP-HARNESS-027).
- Autopilot tự duyệt (ADR-0008), một phiên (ADR-0009); merge ghim head (ADR-0027/0036); guard không hỏi người (ADR-0018/0019); reviewer top-1 xhigh nhận `clean` với mọi người viết (ADR-0132); 🔴 sửa trong PR, 🟠/🟢 ghi nợ (ADR-0062).
- **Vận hành đã học**: sổ quyết định chỉ sửa bằng Edit/`loop decide` (guard chặn Bash); lệnh Bash chia nhỏ, `git commit` ở lệnh riêng; bộ phân loại Auto đã chặn 4 lần, bị chặn là kết luận; `XT_DEVQ=off` đặt ở `.claude/settings.local.json` (gitignore) ở gốc repo và worktree `agent-aaa…` theo yêu cầu bỏ hàng đợi CPU — worktree khác cần tự đặt hoặc chạy `XT_DEVQ=off scripts/dev-task.sh …`; tải máy cao (load ~68/20 nhân khi ≥ 3 executor + gate) làm cổng commit hết giờ — tối đa 2 executor nặng cùng lúc; SHA sửa trong sổ audit ghi 8 ký tự và cập nhật sau mỗi rebase.

## Bàn giao phiên
- 2026-12-07 · SHA cuối trên `main`: `a9656b7a` (#1097) · nhánh làm việc: `chore/harden-ledger-1` (chậm hơn `main`) · PR mở: #1099. Worktree còn dở (đừng xoá): `t5295` (#1099), `t5301` (chưa push).
- `loop status` (chạy lại để thấy trạng thái mới; bản trước còn ghi T-5291 vì ô tick nằm ở nhánh chưa merge): verdict continue, vòng harden bật, chờ việc nền đã hết hạn. Bộ phân loại Auto từ chối 4 lần (gần nhất 2026-12-06T07:00:28Z).
- Cần người quyết: (a) chấp nhận có hạn AUD-HAR-752/721 và ghi D-NNN (phiên chính tự duyệt được, ADR-0008); (b) đã xong: người dùng bảo tiếp tục ngày 2026-12-07; (c) T-5287…T-5290 (perm-check) có giao `executor-deep` không.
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
