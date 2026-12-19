# SPEC-session-check — Kiểm cấu hình phiên đầu phiên, tự sửa được thì sửa, và chống dừng sớm

| Trường | Giá trị |
|---|---|
| ID tính năng | SESSION-CHECK (T-5281…T-5285) — D-752 |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, ADR-0008 — D-752); chưa có mã |
| Phiên bản | 1.0 — hợp đồng chốt trước task mã; quyết định kiến trúc ở ADR ghi cùng T-5281, spec này không chép lại |
| Chọn model | Phiên chính là model người dùng chọn (chỉ thị 2026-12-06); khung khuyến nghị `top-2` (Sonnet, Terra), không ép. Khác `LOOP-ORCH-019` (Opus → Sonnet, viết code ở Opus): T-5281 sửa luật đó kèm ADR + `CHANGELOG.md`; độc lập reviewer đã có ở bảng tuyến ADR-0110/0132 (diff phiên chính → `reviewer-alt`) |
| Nền | [`session-start.sh`](../../.claude/hooks/session-start.sh) · [`stop-guard.sh`](../../.claude/hooks/stop-guard.sh) · [`model-tiers.json`](../../framework/templates/harness/model-tiers.json) (ADR-0134) · luật `LOOP-ORCH-019`, `LOOP-HARNESS-028`, ADR-0127 |
| Hướng dẫn cho agent | [`docs/ops/SESSION-SETUP.md`](../ops/SESSION-SETUP.md) · hồ sơ mẫu [`session-profile.json`](../../framework/templates/harness/session-profile.json) |
| Nghiên cứu | Tài liệu hook Claude Code (`code.claude.com/docs/en/hooks`, đọc 2026-12-06); mục §5 ghi điều **chưa xác minh** |

## 1. User story
Là chủ dự án, tôi muốn mỗi phiên mới tự đối chiếu cấu hình thật của nó với luật đã chốt (bậc model, effort, chế độ quyền,
tên phiên, settings, `xt.yaml`, trạng thái autopilot), báo lệch ngay dòng đầu, để agent tự sửa phần tự sửa được theo hồ sơ
mẫu và chỉ gọi tôi cho phần chỉ người làm được (`/model`, `/effort`, `/rename`); và để agent không dừng giữa chừng khi
còn việc tự làm được, vì luật đã cho nó tự chủ ở L4.

## 2. Giao ước

### 2.1 Lệnh
| Lệnh | Việc | Exit |
|---|---|---|
| `xt.py session-check [--json] [--payload FILE]` | Đọc payload hook (stdin hoặc `FILE`; thiếu thì dùng biến môi trường `CLAUDE_EFFORT`…), chạy các kiểm §2.2, in khối trạng thái. Chỉ đọc, không đổi gì | 0 (không `--strict`: kể cả lệch) · 1 `--strict` có `FAIL` · 2 hồ sơ sai |
| `xt.py session-check --explain <SC-ID>` | In cách kiểm, ai sửa, lệnh sửa của một kiểm | 0 · 2 ID lạ |

Hook SessionStart (`startup|resume|clear|compact|fork`) gọi `session-check` và ghép khối của nó **lên đầu** `additionalContext`
(trước khối Autopilot); lỗi/thiếu python → hook im, không chặn phiên (fail-open như `session-start.sh`). `xt.py doctor` gọi cùng
mã (một nhà). Ngân sách khối ≤ 1 800 ký tự, nằm trong trần 9 800 của `session-start.sh` (AUD-HAR-461): vượt thì cắt các dòng
`OK`, giữ mọi dòng `WARN`/`FAIL`.

### 2.2 Các kiểm (ID ổn định, không tái sử dụng)
Mức: `OK` · `WARN` (lệch, phiên vẫn chạy) · `FAIL` (lệch luật bất biến) · `UNK` (payload không cho biết — **không** tính là lệch).
Cột "Ai sửa": **A** = agent tự sửa theo §2.4; **H** = chỉ người (lệnh của người dùng, agent không làm thay).

| ID | Kiểm | Nguồn dữ kiện | Lệch khi | Ai sửa |
|---|---|---|---|---|
| SC-01 | Model phiên chính (chỉ thông tin) | `payload.model` → tra `model-tiers.json` | không bao giờ `WARN`/`FAIL`: phiên chính là model người dùng chọn; ngoài `main.recommended` (mặc định `top-2`: Sonnet, Terra) chỉ ghi chú "khuyến nghị" | H (`/model`, tuỳ ý) |
| SC-02 | Effort | `payload.effort.level` hoặc `$CLAUDE_EFFORT` | vượt `main.effort_max` (`WARN`, chỉ khuyến nghị chi phí) | H (`/effort`) |
| SC-03 | Chế độ quyền | `payload.permission_mode` | không thuộc `main.permission_modes` (mặc định `auto`; `plan` hợp lệ cho việc lớn tương tác) | H (chọn chế độ; phiên cloud: bộ chọn) |
| SC-04 | Tên phiên | `payload.session_title` so `<repo> — <nhánh>` (`LOOP-HARNESS-028`) | khác hoặc trống | A phiên cloud (`set_session_title`) · H CLI (`/rename`) |
| SC-05 | Settings dự án | đọc `.claude/settings*.json` (Read, không script) | `env` thiếu độ sâu subagent 1, có `AGENT_TEAMS` (`LOOP-ORCH-021`), có `defaultMode`, thiếu hook bắt buộc, `ask` không rỗng khi hồ sơ đòi | A (§2.4, qua Edit, kèm lý do commit) |
| SC-06 | `xt.yaml` | đọc khoá `merge_autonomy`, `commit_gate`, `ai_attribution`… | khác `xt_yaml` của hồ sơ | A (Edit) · H riêng `merge_autonomy` (lựa chọn của chủ, D-898) |
| SC-07 | Trạng thái autopilot lỗi thời | `loop status`: việc `blocked` có lý do khớp điều kiện đã hết (vd `/tmp` đầy mà nay còn trống) | còn việc chờ người với lý do kiểm máy được và nay sai | A (`loop unblock --task`) |
| SC-08 | Luật lõi còn nhớ | khối tóm tắt luật lõi (§2.3) có mặt trong ngữ cảnh | `source` = `compact`/`resume` mà khối không được nạp lại (A: hook tự nạp lại); còn `session-start.sh.xtemplates-new` cạnh hook loader nghĩa là hook đang chạy là bản cũ → `WARN` (H: gộp bản mới, AUD-HAR-1065) | A / H |
| SC-09 | Sandbox/doctor | `xt.py doctor` | cảnh báo đã chấp nhận (ghi hạn) thì `OK` kèm hạn; hết hạn → `WARN` | H |

`UNK` luôn kèm cách làm cho biết (vd "model không có trong payload; chạy `/status`"). Một kiểm không đọc được nguồn → `UNK`,
không `FAIL` (fail-open).

### 2.3 Khối tóm tắt luật lõi (chống quên)
Mỗi SessionStart (kể cả `compact`) in tối đa 8 dòng **khẳng định** (không mệnh lệnh — theo khuyến nghị của tài liệu hook), mỗi
dòng có ID luật dẫn nguồn, không chép luật: phiên chính là người điều phối (`LOOP-ORCH-019`/`024`); mặc định tự làm, giao khi
đợt ≥ 2 task độc lập file; bằng chứng trước kết luận (P1); bị chặn là kết luận (`LOOP-STOP-025`); mỗi lát một PR nháp, chỉ PR
số nhỏ nhất `ready`; chờ CI thì làm lát kế; điểm quyết định tự duyệt ghi `loop decide` (ADR-0008); mức tự chủ hiện hành
(`merge_autonomy`). Danh sách dòng đặt ở hồ sơ mẫu (`core_rules`), không hard-code trong hook.

### 2.4 Tự cấu hình lại (agent)
1. Đọc khối trạng thái; mỗi `WARN`/`FAIL` có cột "Ai sửa".
2. Dòng **A**: đối chiếu `docs/ops/SESSION-SETUP.md` §3 và hồ sơ mẫu; sửa bằng **Edit/Write** (guard chặn ghi settings/`.autopilot/` qua
   Bash — D-105, `LOOP-STOP-025`; không đổi công cụ để lách). Chạm cổng/CI/hook thì nêu lý do trong commit (AGENTS.md §3).
3. Chạy lại `session-check --strict`; kết quả vào `loop record` nếu đang trong task.
4. Dòng **H**: báo người **một lần**, gộp mọi dòng H thành một đoạn ngắn kèm lệnh cần gõ; **không** tiếp tục việc phụ thuộc cấu hình
   đó (vd SC-05 `FAIL` vì thiếu hook bắt buộc), nhưng làm tiếp mọi việc không phụ thuộc.
5. Không tự nới hồ sơ để cho xanh (AGENTS.md §3: không làm cổng xanh bằng cách nới cấu hình): đổi hồ sơ cần D-NNN.

### 2.5 Chống dừng sớm (Stop hook mở rộng)
`stop-guard.sh` thêm một nhánh: khi `loop status` còn task **tự làm được** (`ready`, không `blocked`/`defer` hợp lệ, không thuộc điểm
dừng "vẫn cần người" của `stop-points-and-escalation.md`) và `stop_hook_active` = false, hook trả `decision: block` kèm `reason`
nêu task kế và lệnh `loop status`. Ràng buộc:
- `stop_hook_active` = true (lượt Stop do chính lần chặn kích) → cho dừng, không đếm: mỗi chuỗi Stop chặn tối đa một lần,
  nên không có vòng vô hạn (Claude Code còn tự ghi đè sau 8 lần chặn liên tiếp).
- Hook nhắc ≤ 3 lượt liên tiếp không có `loop record` mới xen giữa; lượt thứ 4 báo một lần (`systemMessage`) rồi ngừng nhắc
  tới khi có `loop record` mới. Hook **không bao giờ** ghi `defer` (D-898): ba lượt không record thường chỉ là người dùng
  nhắn việc khác, và việc đã defer thì agent không được tự gỡ (D-896).
- Bộ đếm lưu qua lệnh `xt.py loop` (không ghi tay `.autopilot/`).
- Có `loop defer`/`loop block`/`done-pending-human` hợp lệ → cho dừng, không chặn. `loop stop` chỉ có tác dụng khi vòng còn
  bật (vòng đã kết thúc `done` giữ `done`); ở chỗ hook nhắc, lối thoát là `defer`/`block` hoặc hết việc, hay hết 3 lượt.
- Fail-open: không đọc được trạng thái → cho dừng (như hiện nay).

### 2.6 Hồ sơ mẫu `framework/templates/harness/session-profile.json` (schema 1)
Nhà duy nhất của giá trị mong đợi; dự án đích copy rồi chỉnh. Khoá: `main.{recommended,effort_max,permission_modes}`,
`name_pattern`, `settings.{env,forbid_keys,required_hooks}`, `xt_yaml`, `core_rules[]`, `accepted[]` (mục chấp nhận kèm `until`).
Khoá lạ hoặc kiểu sai → exit 2 (không đoán). Giá trị `recommended` là danh sách bậc (`top`/`top-1`/`top-2`/`bottom`) rồi tra `model-tiers.json`, **không** ghi ID model
(`LOOP-HARNESS-027`).

### 2.7 Quan hệ với tự chủ L4
Spec này không đổi chính sách tự chủ (nhà: `framework/11-autonomous-loop/README.md`). Nó làm ba việc: (a) cho agent biết chế độ quyền
của nó có đủ điều kiện hành động tự chủ không (SC-03; model là lựa chọn của người dùng, SC-01 chỉ thông tin); (b) cấm "ngừng sau 1 việc" khi luật cho tự chủ (§2.5); (c) tóm tắt
vùng tự do đã chốt ở §2.3. Mọi điểm dừng bắt buộc vẫn do guard và `stop-points-and-escalation.md` quyết, hook này **không** nới.

## 3. Tiêu chí chấp nhận (test bằng payload giả, không cần phiên thật)

### SC-S01 Phiên đúng cấu hình
- Given payload `model` ở bậc `top-1`, `permission_mode: auto`, `session_title` đúng, settings/`xt.yaml` khớp hồ sơ
- When `session-check` · Then mọi dòng `OK`, exit 0, khối ≤ 1 800 ký tự

### SC-S02 Model do người dùng chọn
- Given payload `model` ở bậc bất kỳ (`top`, `top-1`, `top-2`, `bottom`), hồ sơ `main.recommended: ["top-2"]`
- When `session-check` · Then SC-01 luôn `OK`; ngoài khuyến nghị chỉ thêm ghi chú "khuyến nghị top-2", không `WARN`/`FAIL`, exit 0 kể cả `--strict`

### SC-S03 Payload thiếu trường
- Given payload không có `model`, `effort`, `permission_mode`
- When `session-check` · Then các kiểm tương ứng `UNK` (không `WARN`/`FAIL`), exit 0

### SC-S04 Settings lệch tự sửa được
- Given `.claude/settings.json` có `defaultMode`
- When `session-check` · Then SC-05 `WARN`, ai sửa = A, nêu khoá và đoạn mẫu trong SESSION-SETUP §3

### SC-S05 Việc chờ lỗi thời
- Given việc `blocked` vì `/tmp` đầy, nay `/tmp` trống
- When `session-check` · Then SC-07 `WARN` nêu `loop unblock --task <ID>`

### SC-S06 Sau nén vẫn nhớ luật
- Given `source: compact`
- When SessionStart · Then khối §2.3 có mặt trong `additionalContext`

### SC-S07 Hồ sơ sai
- Given `session-profile.json` có khoá lạ hoặc `recommended` có bậc không có trong `model-tiers.json`
- When `session-check` · Then exit 2 nêu khoá, không in khối đoán mò

### SC-S08 Stop hook không vòng vô hạn
- Given còn task `ready` tự làm được, chuỗi thật mỗi lượt Stop `false` rồi Stop `true`, 3 lượt nhắc không có `loop record` xen giữa
- When Stop · Then `stop_hook_active` true → cho dừng ngay, không đếm; lượt thứ 4 báo ngừng nhắc rồi cho dừng; không bao
  giờ ghi `defer` (D-898)

### SC-S09 Stop hook tôn trọng điểm dừng
- Given mọi task còn lại `blocked`/`defer`/chờ người
- When Stop · Then không chặn

### SC-S10 Fail-open
- Given `python3` thiếu hoặc `xt.py` lỗi
- When SessionStart/Stop · Then hook không in, không chặn, phiên chạy bình thường

## 4. Ngoài phạm vi
Đổi model/effort/tên phiên thay người dùng; chặn phiên cấu hình sai (SessionStart không chặn được — §5); sửa chính sách tự chủ;
đo chi phí token; đa host (Codex/Gemini: hồ sơ giữ `vendors` của `model-tiers.json`, hook riêng host làm sau).

## 5. Điều chưa xác minh (nghiên cứu 2026-12-06, `code.claude.com/docs/en/hooks`)
- SessionStart có `effort` và `permission_mode` hay không (trang liệt kê là trường chung nhưng chỉ nêu ở vài event) → mã coi là
  tuỳ chọn và rơi về `UNK`; T-5281 chạy một phiên thật để ghi kết quả vào SPEC (1.1).
- `model` ở SessionStart "không phải lúc nào cũng gửi" → SC-01 có thể `UNK`; phương án bổ sung đọc `effort`/model ở PreToolUse
  chỉ làm nếu số đo cho thấy `UNK` thường xuyên (đo bằng cờ ở `session-check --json`, `LOOP-ORCH-020`).
- Mục "SessionStart decision control" của tài liệu không đọc được đầy đủ → không dựa vào `decision`/`continue` ở SessionStart.
- Trang không ghi ngày cập nhật; đọc lại trước khi cắt bản.

## 6. Kế hoạch (task)
T-5281 hồ sơ mẫu + `session-check` lõi (SC-01…04, 06) + ADR · T-5282 SC-05/07/09 + ghép SessionStart + `doctor` ·
T-5283 khối luật lõi §2.3 + SC-08 · T-5284 Stop hook §2.5 · T-5285 đo `UNK` thật, cập nhật §5 · T-5286 sandbox (D-753, [SESSION-SETUP](../ops/SESSION-SETUP.md) §5): cài `socat`, thử, bật, SC-09 đọc `sandbox.enabled`. Mỗi task: test payload giả (mục §3),
C901 ≤ 10, `mypy --strict`, coverage 100 %, đổi `CHANGELOG.md`; `scripts/xt.py` đang ở trần dòng nên mã mới đặt ở module riêng
(`xt_session.py`, chỉ stdlib).
