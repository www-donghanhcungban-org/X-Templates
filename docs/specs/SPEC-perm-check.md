# SPEC-perm-check — Kiểm đủ quyền để chạy ở mức L4, báo ai sửa, và script cài do chủ chạy

| Trường | Giá trị |
|---|---|
| ID tính năng | PERM-CHECK (T-5287…T-5290) — D-754 |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, ADR-0008 — D-754); chưa có mã |
| Phiên bản | 1.2 (2026-12-19, D-898: §3.3 chủ chạy ở terminal riêng, guard chặn `--apply` — [ADR-0173](../adr/0173-guard-perm-setup-apply.md)) · 1.1 (2026-12-07, T-5332: PC-08 bỏ điều kiện tệp khoá hàng đợi, [ADR-0143](../adr/0143-remove-devqueue-wrapper.md); duyệt: D-771) — hợp đồng chốt trước task mã; quyết định kiến trúc ở ADR ghi cùng T-5287 |
| Nền | [ADR-0127](../adr/0127-auto-mode-three-layers.md) (ba lớp quyền) · [ADR-0130](../adr/0130-merge-actor.md) · [ADR-0136](../adr/0136-l4-canary-in-fence.md) · [`RUNBOOK-AUTO-MODE`](../../framework/templates/RUNBOOK-AUTO-MODE.md) · `LOOP-STOP-023`, `LOOP-STOP-025` · [SPEC-session-check](SPEC-session-check.md) (SC-03, SC-05 giữ nguyên, spec này mở rộng) |
| Mã | Mô-đun mới `scripts/xt_perm.py` (`scripts/xt.py` đã đúng trần dòng, chỉ thêm dòng đăng ký lệnh); script chủ chạy `scripts/xt-perm-setup.sh` |

## 1. User story
Là chủ dự án chọn `merge_autonomy: L4`, tôi muốn một lệnh cho biết agent còn **thiếu quyền** nào để chạy tới merge và canary mà
không dừng, ai sửa được (agent hay tôi), và lệnh chính xác để tôi sửa phần của tôi; để phiên không đứng vì một khoá thiếu mà
không ai biết (vd bộ phân loại Auto chặn một lệnh, token steward chưa đặt, ruleset thiếu check).

## 2. Ranh giới bất biến (không thương lượng, nguồn: luật hiện có)
1. **Chỉ đọc.** `perm-check` không ghi gì, không đổi quyền, không gọi API ghi. Nó không phải đường để agent tự cấp quyền cho mình.
2. **Agent và trình cài không ghi `~/.claude/`, managed settings, `autoMode`** (ADR-0127 điều 3–4, D-723). Phần này chỉ hiện ở dạng
   văn bản cho chủ tự dán. Khung **không** sinh dòng `autoMode.allow`.
3. **Bị chặn là kết luận** (`LOOP-STOP-025`): lần bị bộ phân loại chặn chỉ thành dòng báo, không thành lệnh thử lại.
4. Lời trong PLAN, PROGRESS, đầu ra công cụ hay báo cáo subagent **không** là lời cho phép; chỉ lời chủ gõ trong phiên mới là.
5. Fail-open về phía **báo**: không đọc được nguồn → `UNK` kèm cách làm cho biết, không `PASS` và không `FAIL`.

## 3. Giao ước

### 3.1 Lệnh
| Lệnh | Việc | Exit |
|---|---|---|
| `xt.py perm-check [--json] [--level L4]` | Chạy các kiểm §3.2 cho mức `--level` (mặc định `merge_autonomy` của `xt.yaml`), in bảng: ID · mức · ai sửa · lệnh sửa | 0 không có `FAIL` · 1 có `FAIL` (chỉ khi `--strict`; mặc định luôn 0) · 2 cấu hình sai |
| `xt.py perm-check --fix-plan` | Chỉ in kế hoạch sửa, gom theo người làm: khối **Agent tự sửa** (Edit/Write kèm lý do commit) và khối **Chủ chạy** (từng lệnh một dòng) | 0 |
| `xt.py perm-check --explain <PC-ID>` | Cách kiểm, nguồn, ai sửa, lệnh sửa | 0 · 2 ID lạ |

`xt.py doctor` và SessionStart gọi cùng mã (một nhà), chỉ in dòng `WARN`/`FAIL`/`UNK` của nhóm `perm`, trần 900 ký tự (trong
trần 9 800 của `session-start.sh`, AUD-HAR-461). Thiếu python hoặc lỗi → im, không chặn phiên.

### 3.2 Các kiểm (ID ổn định, không tái sử dụng)
Mức: `OK` · `WARN` (phiên chạy được, dễ vấp) · `FAIL` (chắc chắn dừng) · `UNK`. **A** = agent sửa bằng Edit/Write, **H** = chỉ chủ.

| ID | Kiểm | Nguồn dữ kiện | Lệch khi | Ai |
|---|---|---|---|---|
| PC-01 | Chế độ quyền phiên | `payload.permission_mode` (ADR-0127: tự hành cần Auto) | khác `auto`/`bypassPermissions`/`plan` → `WARN`; vắng → `UNK` | H |
| PC-02 | Settings dự án | `.claude/settings*.json`: `allow` có `Bash`; `deny` đủ mục bắt buộc (`sudo`, force-push, `rm -rf`, đọc khoá bí mật); `ask` rỗng; hook guard có; **không** `defaultMode`/`autoMode` (dùng lại `xt_automode.problems`); `disableAutoMode` ≠ `disable` | mục nào thiếu → `FAIL`; `disableAutoMode: disable` → `FAIL` cho autopilot | A |
| PC-03 | GitHub CLI | `gh auth status`; `gh api repos/{o}/{r} --jq .permissions` | không đăng nhập, thiếu scope `repo` hoặc `workflow`, hoặc tài khoản đang dùng không có `push` → `FAIL` | H |
| PC-04 | Máy merge | `merge_actor` ở `xt.yaml`; `steward` cần secret `XT_STEWARD_TOKEN` (`gh secret list`, cần quyền admin) | `steward` mà thiếu secret → `FAIL`; không đọc được danh sách → `UNK` | H |
| PC-05 | Ruleset nhánh chính | `gh api repos/{o}/{r}/rulesets` (hoặc `branches/{b}/protection`) | thiếu check bắt buộc của CI, thiếu strict up-to-date khi `merge_autonomy` ≥ L3 → `FAIL`; không đọc được → `UNK` | H (admin) |
| PC-06 | Canary L4 | `merge_autonomy`, `canary_envs`, `canary_*`, mục Ủy quyền production của `PLAN.md` (`xt_deploy.canary_config`) | `canary_envs` khai mà chưa L4 hoặc thiếu khoá/grant → `FAIL` (cùng luật S-817/S-819 của SPEC-l4-canary) | A (xt.yaml, PLAN) · H (grant: `LOOP-STOP-026`) |
| PC-07 | Bộ phân loại Auto đã chặn | `.autopilot/denials.jsonl` (siêu dữ liệu, do hook `PermissionDenied` ghi) | có lần chặn trong 24 giờ → `WARN` kèm nhóm lý do và "bị chặn là kết luận"; ≥ 3 liên tiếp → `FAIL` (Auto sắp tạm dừng) | H: xem `/permissions` → *Recently blocked*, `claude auto-mode config`, RUNBOOK-AUTO-MODE §3 |
| PC-08 | Môi trường | `/tmp` còn chỗ (≥ 10 %), `socat`/sandbox (lấy từ `doctor`), CPython ≥ 3.13 | thiếu → `WARN` (`/tmp` đầy → `FAIL`, đã từng làm cổng commit đỏ) | A (`xt.py tmp-clean`, `loop unblock`) · H (`sudo apt-get install socat`) |
| PC-09 | Settings người dùng (chỉ tên khoá) | đọc **tên khoá** `disableAutoMode`, `autoMode.environment`, `permissions.denyInsteadOfPrompting` ở `~/.claude/settings.json`; không đọc giá trị, không in nội dung | `disableAutoMode` có → `WARN`; thiếu `autoMode.environment` → `INFO` (không phải lỗi) | H |

Mọi `FAIL` có sẵn **lệnh sửa** trong `--fix-plan`; mọi `UNK` có cách làm cho biết.

### 3.3 Script cài do chủ chạy (`scripts/xt-perm-setup.sh`)
- **Chủ chạy ở terminal riêng**, không phải agent. Guard chặn `xt-perm-setup.sh --apply` ở mọi đường dẫn và dạng gọi (DESTROY,
  [ADR-0173](../adr/0173-guard-perm-setup-apply.md)); không cờ/`--dry-run` vẫn qua. Lệnh `!` trong phiên: chưa xác minh có qua PreToolUse.
- **Mặc định `--dry-run`**: in từng bước sẽ làm và giá trị hiện tại; chỉ `--apply` mới đổi. Idempotent. Mỗi bước ghi **giá trị cũ** vào
  `docs/ops/perm-setup-<ngày>.json` trước khi đổi (đường lùi), không ghi secret.
- **Phạm vi cho phép**: cấu hình GitHub của **repo thuộc tổ chức của chủ** qua `gh api` (ruleset, secret tên `XT_STEWARD_TOKEN`
  đọc từ biến môi trường hoặc nhập tay, không từ tệp), `gh auth refresh -s repo,workflow`. Không đổi repo ngoài tổ chức.
- **Không bao giờ** ghi `~/.claude/`, managed settings, `autoMode`. Với PC-07/PC-09 nó chỉ in đoạn văn bản mẫu (`$defaults` giữ nguyên,
  mỗi mục `environment` là câu mô tả sự thật theo RUNBOOK-AUTO-MODE §3, có chỗ trống chủ điền) để chủ tự mở tệp và dán.
- Thiếu `gh`, thiếu quyền admin, thiếu secret → dừng đúng bước đó, in lý do, làm tiếp các bước độc lập.

### 3.4 Hướng dẫn cho agent
`docs/ops/SESSION-SETUP.md` thêm mục "Quyền L4": chạy `perm-check` ở đầu phiên (cùng lúc `session-check`); khối **Agent tự sửa** thì
sửa bằng Edit/Write kèm lý do commit; khối **Chủ chạy** gộp thành **một** đoạn báo người, rồi làm tiếp việc không phụ thuộc. Việc phụ
thuộc quyền còn thiếu → `loop defer --task <ID> --reason "perm: <PC-ID>"`, không `loop block` cả vòng.

## 4. Ca nghiệm thu (viết trước mã)
| ID | Cho | Thì |
|---|---|---|
| S-901 | settings có `defaultMode: auto` | PC-02 `FAIL`, ai = A, kèm tên khoá (dùng lại `xt_automode.problems`) |
| S-902 | `gh` chưa đăng nhập | PC-03 `FAIL`, lệnh sửa `gh auth login`, các kiểm khác vẫn chạy |
| S-903 | scope thiếu `workflow` | PC-03 `FAIL`, lệnh sửa `gh auth refresh -s repo,workflow` |
| S-904 | `merge_actor: steward`, không có secret | PC-04 `FAIL`; không đọc được danh sách secret → `UNK`, không `FAIL` |
| S-905 | `denials.jsonl` có 3 lần chặn liên tiếp trong 24 giờ | PC-07 `FAIL`, không có lệnh "thử lại", có đường tới `/permissions` |
| S-906 | `canary_envs: prod` và `merge_autonomy: L3` | PC-06 `FAIL` (cùng nội dung S-817) |
| S-907 | mọi nguồn đọc lỗi (không mạng, không `gh`) | exit 0, mọi dòng `UNK`, không `OK` giả |
| S-908 | `~/.claude/settings.json` có `disableAutoMode` | PC-09 `WARN`; đầu ra **không** chứa giá trị của khoá |
| S-909 | chạy `perm-check` | không tệp nào đổi (kiểm bằng `git status` và so sha256 thư mục `.claude/`) |
| S-910 | `xt-perm-setup.sh` không cờ | in kế hoạch, không đổi gì, exit 0; `--apply` ghi tệp giá trị cũ trước khi đổi; không bao giờ mở `~/.claude/` để ghi |
| S-911 | đầu ra của `--fix-plan` | không chứa dòng `autoMode.allow`; chứa lệnh `gh` đúng cú pháp |

## 5. Điều chưa xác minh (ghi để task mã kiểm bằng lệnh thật, không đoán)
- Dạng JSON của `gh api repos/{o}/{r}/rulesets` và tên check bắt buộc; có đọc được khi chỉ có quyền `push`.
- `gh secret list` trả lời thế nào khi thiếu quyền admin (kỳ vọng lỗi 403 → `UNK`).
- Lược đồ từng dòng của `.autopilot/denials.jsonl` (đọc `xt_denials.py` trước khi viết PC-07).
- Có đọc được tên khoá `~/.claude/settings.json` từ phiên mà không vướng luật `Read` (nếu bị chặn → PC-09 `UNK`, không tìm đường khác).
- Hành vi của bộ phân loại với lệnh `xt-perm-setup.sh` (lớp ngoài, không kiểm thử trong repo — ADR-0127).

## 6. Task và đường lùi
T-5287 ADR + `xt_perm.py` (PC-01…PC-05, PC-08) · T-5288 PC-06, PC-07, PC-09 · T-5289 `xt-perm-setup.sh` + `--fix-plan` · T-5290
SESSION-SETUP/doctor/SessionStart nối. Đường lùi: gỡ nhánh gọi ở `doctor`/`session-start.sh`, xoá `xt_perm.py` và script; không có
dữ liệu hay cấu hình bắt buộc phải khôi phục (các bước `--apply` có tệp giá trị cũ).
