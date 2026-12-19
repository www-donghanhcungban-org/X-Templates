# PLAN — Xử lý hết việc build còn mở, cắt bản, áp dụng vào dự án đích và đo (2026-12-18)

> Khởi tạo 2026-12-18 theo yêu cầu của chủ dự án ("xử lý hết rồi cắt bản"; "áp dụng vào dự án đích cụ thể rồi đo luôn"). Duyệt: D-891 (phiên chính tự duyệt, ADR-0008). Lý do có PLAN riêng: Gate `release-check` của task cắt bản đã tick ở PLAN cũ làm `loop verify --all` tự khoá (xem PLAN-release-3.45.0).

## Tóm tắt (≤ 30 dòng)

- **Gồm (build):** kill switch `deploy halt` và thử trọn vòng canary bằng adapter giả (T-5257/T-5258 cũ, SPEC-l4-canary); `perm-check` (T-5287…T-5290 cũ, SPEC-perm-check, D-754); `session-check` (T-5281…T-5285 cũ, SPEC-session-check, D-752).
- **Không gồm — việc cần người, `loop defer`:** T-5286 (cài `socat`, bật sandbox: cần `sudo`, bị chặn), T-5275 (thử `blockWritesOutsideWorkingDirectories` trên máy thật, đổi settings người dùng), T-5269/T-5270 (cần số liệu chạy thật ≥ 2026-12-18), T-5218, T-4007, `XT_STEWARD_TOKEN`; CE-07 đã đóng (D-889).
- **Sau build:** audit delta → cắt bản (quy trình bốn PR ở PROGRESS §Bàn giao) → áp dụng vào dự án đích và đo (T-5770, phạm vi chọn bằng D-NNN, không tiêu tiền thật).
- Mỗi task một PR, PR luôn mở nháp, chỉ PR số nhỏ nhất `gh pr ready`; sau squash-merge chạy lại `loop verify --all`. `guard.py` và `xt.py` ở đúng trần dòng: mã mới vào mô-đun riêng (`xt_perm.py`, `xt_session.py`), chạm guard chỉ khi SPEC bắt buộc và có ADR nâng trần.
- Ánh xạ ID cũ: T-5750=T-5257 · T-5751=T-5258 · T-5752…T-5755=T-5287…T-5290 · T-5756…T-5760=T-5281…T-5285. Tick ID cũ ở PLAN gốc khi task mới xong, ghi PR.

## Ngân sách

- Số vòng: `--single-session` · Chi phí dịch vụ ngoài: 0 USD · Timeout Gate: 1200 giây · Hạn xét lại: 2027-01-21.

## Việc

### Đợt 1 — kill switch và thử canary (SPEC-l4-canary §2.5, S-811…S-813)
- [x] `T-5750` `xt.py deploy halt --env E` làm thật thay stub `cmd_halt`: đang `canary` → `rollback_E` về 0 %, ghi `halted` (`by` theo `XT_ACTOR`), hỏng thì `halt_failed` + `current` null + `unknown: true` + exit 1; không canary → exit 2, không đổi gì; không cần `grant-check`; test S-811, S-812, S-813 (guard không chặn `deploy halt` ở mọi chế độ quyền). Chạm guard chỉ khi test S-813 đỏ (files: scripts/xt_deploy.py, tests/test_deploy_canary.py, tests/test_deploy_simulation.py, tests/fixtures/simulation/canary_schedules.json, docs/specs/SPEC-l4-canary.md, docs/autopilot/PLAN-l4-canary-2026-12-03.md, CHANGELOG.md; exec: deep; topo: review) — Gate: `python3 -m unittest tests.test_deploy_canary tests.test_deploy_simulation` (đổi từ `tests.test_hooks`, D-893: `test_hooks` 724 test chạy ~26 phút, vượt timeout Gate 1200 giây, mà task không chạm guard/hook; ca S-813 nằm trong `test_deploy_canary`; CI vẫn chạy `test_hooks` đầy đủ)
- [x] `T-5751` thử trọn vòng bằng adapter giả: canary đạt → thăng cấp; SLO vượt → tự quay lui; `unknown` → không thăng cấp; kill switch giữa chừng. Bằng chứng ở `research/`; `xt_flow` khối `autonomy` đọc số lần can thiệp và lỗi lọt (sau: T-5750; files: research/, scripts/xt_flow.py, tests/test_flow.py, CHANGELOG.md; topo: review) — Gate: `python3 -m unittest tests.test_flow tests.test_deploy_canary && python3 scripts/xt.py validate`

### Đợt 2 — perm-check (SPEC-perm-check, D-754; chỉ đọc, không ghi `~/.claude`/`autoMode`)
- [x] `T-5752` ADR mới và `scripts/xt_perm.py`: PC-01…PC-05, PC-08; hàm lấy dữ liệu qua `gh` có thể giả; `UNK` khi không đọc được, không đoán (files: docs/adr/, scripts/xt_perm.py, tests/test_perm_check.py, CHANGELOG.md; exec: deep; topo: review) — Gate: `python3 -m unittest tests.test_perm_check`
- [x] `T-5753` PC-06, PC-07, PC-09 (đọc `.autopilot/denials.jsonl` qua `xt_denials.py`, tên khoá settings người dùng nếu đọc được, nếu không `UNK`) (sau: T-5752; files: scripts/xt_perm.py, tests/test_perm_check.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_perm_check`
- [x] `T-5754` `xt-perm-setup.sh` (không cờ: in kế hoạch, exit 0; `--apply` ghi tệp giá trị cũ trước khi đổi; không bao giờ mở `~/.claude/` để ghi) và `--fix-plan` (không có dòng `autoMode.allow`, lệnh `gh` đúng cú pháp), S-910, S-911 (sau: T-5753; files: scripts/xt-perm-setup.sh, scripts/xt_perm.py, tests/test_perm_check.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_perm_check && shellcheck scripts/xt-perm-setup.sh`
- [x] `T-5755` nối SESSION-SETUP, `doctor`, SessionStart (gỡ nhánh gọi là đường lùi) (sau: T-5754; files: docs/ops/SESSION-SETUP.md, scripts/xt.py, .claude/hooks/session-start.sh, tests/test_perm_check.py, CHANGELOG.md; topo: review) — Gate: `python3 -m unittest tests.test_perm_check tests.test_doctor tests.test_hooks.SessionStartUtf8Test && python3 scripts/xt.py perm-check` (đổi từ `tests.test_hooks` đầy đủ và `xt.py doctor`, D-895: `test_hooks` 724 test chạy ~26 phút, vượt timeout Gate 1200 giây, task chỉ chạm `session-start.sh` nên lấy lớp `SessionStartUtf8Test`; `xt.py doctor` thoát 1 khi vòng autopilot chạy mà máy chưa bật sandbox, việc cần sudo của người ở T-5286, không liên quan task, nên kiểm nối dây bằng `tests.test_doctor` và lệnh `perm-check`; CI vẫn chạy `test_hooks` đầy đủ)

### Đợt 3 — session-check (SPEC-session-check, D-752)
- [x] `T-5756` hồ sơ mẫu + `session-check` lõi (SC-01…04, SC-06) + ADR (files: docs/adr/, scripts/xt_session.py, tests/test_session_check.py, CHANGELOG.md; exec: deep; topo: review) — Gate: `python3 -m unittest tests.test_session_check`
- [x] `T-5757` SC-05/07/09, ghép SessionStart và `doctor` (sau: T-5756; files: scripts/xt_session.py, scripts/xt.py, .claude/hooks/session-start.sh, tests/test_session_check.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_session_check tests.test_doctor tests.test_hooks.SessionStartUtf8Test` (đổi từ `tests.test_hooks` đầy đủ, D-896: ~26 phút, vượt timeout Gate 1200 giây; task chạm `session-start.sh` nên lấy lớp session-start; CI vẫn chạy đầy đủ)
- [x] `T-5758` khối luật lõi §2.3 và SC-08 (sau: T-5757; files: scripts/xt_session.py, tests/test_session_check.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_session_check`
- [x] `T-5759` Stop hook §2.5 (sau: T-5758; files: .claude/hooks/stop-guard.sh, tests/test_hooks.py, CHANGELOG.md; topo: review) — Gate: `python3 -m unittest tests.test_session_check tests.test_hooks.StopAndSessionTest` (đổi từ `tests.test_hooks` đầy đủ, D-897: ~26 phút, vượt timeout Gate 1200 giây; task chạm Stop hook và `session-start.sh`, lớp liên quan là `StopAndSessionTest`; CI vẫn chạy đầy đủ)
- [ ] `T-5760` đo `UNK` thật trên một phiên thật, cập nhật SPEC §5 (sau: T-5759; files: docs/specs/SPEC-session-check.md, research/, CHANGELOG.md) — Gate: `python3 scripts/xt.py validate`

### Đợt 4 — audit delta, cắt bản, áp dụng và đo
- [x] `T-5761` `/audit delta` cho toàn đợt: 🔴/🟠 sửa ngay, 🟢 ghi sổ có chủ và hạn (sau: T-5759; files: docs/ops/AUDIT-STATUS.md, tests/fixtures/autonomy/scope.json; T-5760 chờ người nên không chặn audit) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md`
- [x] `T-5762` cắt bản theo bốn PR (cắt kèm GO-NO-GO nháp → dời mốc quét + `subject:` → agent ký + PROGRESS → thẻ khi PR ký merge) (sau: T-5761; files: VERSION, CHANGELOG.md, docs/ops/) — Gate: `python3 scripts/xt.py release-verify --tag v3.46.0` (D-899: đổi từ `release-check`, vì Gate đó của task đã tick làm `loop verify --all` tự khoá; `release-verify` chạy sau khi gắn thẻ nên không vòng; bằng chứng `release-check` GO nằm ở GO-NO-GO)
- [x] `T-5770` áp dụng bản mới vào dự án đích trong `docs/ops/registry.json` và đo (sau: T-5762; files: docs/ops/registry.json, research/, docs/ops/) — Gate: `python3 scripts/xt.py validate`

## Việc cần người (`loop defer`, không tự làm)

- T-5286 (cài `socat`, bật sandbox: `sudo`), T-5275 (đổi settings người dùng, thử trên máy thật), T-5269/T-5270 (số liệu chạy thật), T-5218, T-4007, `XT_STEWARD_TOKEN`.
