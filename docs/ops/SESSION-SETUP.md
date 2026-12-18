# SESSION-SETUP — Agent tự đối chiếu và cấu hình lại phiên

Hướng dẫn cho agent ở đầu phiên. Luật gốc không chép ở đây, chỉ dẫn nguồn. Hợp đồng máy: [SPEC-session-check](../specs/SPEC-session-check.md).
Giá trị mong đợi nằm ở [`session-profile.json`](../../framework/templates/harness/session-profile.json) (nhà duy nhất); dự án muốn chỉnh thì
copy thành `.claude/session-profile.json`. Đầu phiên chạy `python3 scripts/xt.py session-check` (dự án đích: `python3 .xtemplates/scripts/xt.py`);
SessionStart đã in sẵn khối Luật lõi (dòng `core_rules` của hồ sơ, cả sau nén) và dòng lệch, `doctor` in SC-05…SC-07. Một kiểm: `session-check --explain SC-NN`; `--strict` cho exit 1 khi có `FAIL`.
Bảng dưới là cách làm tay khi lệnh vắng (bộ cài cũ).

## 1. Đối chiếu (3 phút, làm trước việc đầu tiên)
| Kiểm | Cách xem | Luật |
|---|---|---|
| Bậc model, effort | Khối thông tin phiên; không thấy thì ghi "chưa biết" | Model do người dùng chọn, khung khuyến nghị Sonnet/Terra (`top-2`), không ép; effort cao hơn `effort_max` chỉ tốn chi phí |
| Chế độ quyền | Khối thông tin phiên | ADR-0127: tự hành cần Auto; việc lớn tương tác bắt đầu ở Plan |
| Tên phiên | Dòng "Tên phiên" của SessionStart | `LOOP-HARNESS-028`: `<repo> — <nhánh>` |
| Settings | Đọc `.claude/settings.json` bằng Read | Độ sâu subagent 1, không `defaultMode`, không Agent Teams |
| `xt.yaml` | Đọc khoá `merge_autonomy` | Khớp hồ sơ |
| Autopilot lỗi thời | `python3 scripts/xt.py loop status` | Việc chờ vì điều kiện đã hết (vd `/tmp` đầy) → người chạy `loop resolve --task <ID>`; cả vòng bị chặn → `loop unblock` |
| Sandbox | `python3 scripts/xt.py doctor` | Cảnh báo đã chấp nhận ghi ở `accepted[]` của hồ sơ (`{"id": "SC-09", "until": "YYYY-MM-DD"}`); hết hạn thì báo lại |

Không biết thì ghi **chưa biết**, không đoán và không khai "đúng".

## 2. Ai sửa gì
| Việc | Agent | Chỉ người |
|---|---|---|
| Settings, `xt.yaml` | Sửa (§3) | |
| Việc chờ hay cờ chặn lỗi thời (SC-07) | Chỉ báo kèm lệnh; không tự gỡ chặn của mình (D-896) | `loop resolve --task <ID> --reason …`, `loop unblock --reason …` |
| Tên phiên | Phiên cloud: tool `set_session_title` | CLI: `/rename <tên>` |
| Model, effort | Không đổi; chỉ báo nếu lệch khuyến nghị | `/model`, `/effort` (tuỳ ý) |
| Chế độ quyền | | Bộ chọn chế độ, hoặc `claude --permission-mode auto` |
| Sandbox | Không tự bật | Chọn hướng ở D-NNN rồi bật (xem mục sandbox của SPEC) |

Agent không đổi model, effort, quyền hay tên phiên CLI thay người dùng, và không sửa `settings.json` bằng Bash (guard chặn, D-105).
Dùng Edit/Write và nêu lý do trong commit. Bị chặn là kết luận: không tìm đường khác.

## 3. Cấu hình mẫu để sửa lại
`.claude/settings.json` (phần liên quan):
```json
{
  "env": { "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1" },
  "autoCompactWindow": 500000,
  "attribution": { "commit": "", "pr": "", "sessionUrl": false },
  "permissions": { "ask": [] }
}
```
Không đặt `defaultMode` ở settings dự án (bị bỏ qua và che mặc định người dùng). `xt.yaml`: `merge_autonomy: L4` (D-714, ADR-0136).
Phiên headless: truyền `--permission-mode`, **không** `--bare`.

## 4. Báo người, một lần
Gộp mọi dòng "chỉ người" thành một đoạn ngắn, mỗi dòng kèm lệnh cần gõ. Làm tiếp mọi việc không phụ thuộc cấu hình đó. Việc phụ thuộc cấu hình
bắt buộc (hook thiếu) thì dừng riêng việc đó; model không bao giờ là lý do dừng.

## 5. Sandbox (D-753): luật repo giữ nguyên, tra cứu được, không thoát ra ngoài
Hướng 1: sandbox Bash có sẵn của Claude Code (`bwrap` + `socat` trên WSL2; tài liệu `code.claude.com/docs/en/sandboxing`, đọc 2026-12-06).
- **Luật repo vẫn áp dụng nguyên**: hook guard chạy ngoài sandbox và vẫn chặn trước mọi lệnh; sandbox là lớp thêm ở mức nhân, không thay guard.
- **Tra cứu internet**: `WebFetch`/`WebSearch` không bị sandbox và giữ luật `permissions.allow` hiện có; lệnh Bash chỉ ra được các domain trong allowlist.
- **Khoá thoát ra ngoài**: `allowUnsandboxedCommands: false` (không có đường chạy lại ngoài sandbox) và `Bash(dangerouslyDisableSandbox:true)` ở `deny`.

Cấu hình mẫu (thêm vào `.claude/settings.json`; chỉ bật sau khi cài `socat` và thử, xem điều kiện dưới):
```json
{
  "sandbox": {
    "enabled": true,
    "autoAllowBashIfSandboxed": true,
    "allowUnsandboxedCommands": false,
    "failIfUnavailable": false,
    "excludedCommands": [],
    "filesystem": { "denyRead": ["~/.ssh", "~/.aws", "~/.gnupg"] },
    "network": {
      "allowedDomains": [
        "github.com", "api.github.com", "raw.githubusercontent.com", "objects.githubusercontent.com",
        "pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "endoflife.date",
        "services.nvd.nist.gov", "code.claude.com", "docs.claude.com", "platform.claude.com"
      ]
    }
  },
  "permissions": { "deny": ["Bash(dangerouslyDisableSandbox:true)"] }
}
```
Điều kiện bật (T-5286): (1) người chạy `sudo apt-get install socat` (agent không có `sudo`); (2) thử trong một phiên: `git`, `gh`, `python3` trong venv, `dev-task.sh gate-fast`, `merge-watch` đều chạy trong sandbox, nếu lệnh nào hỏng thì ghi vào `excludedCommands` với mẫu hẹp kèm lý do; (3) sau đó đặt `failIfUnavailable: true`.
Chưa xác minh: Python venv, `gh` đọc `~/.config/gh`, thứ tự PreToolUse hook với bộ phân loại Auto. `github.com` trong allowlist là mở rộng cần thiết cho `git push`/`gh` và có rủi ro domain fronting; guard vẫn chặn push nguy hiểm.

## 6. Quyền L4 (`perm-check`)
Hợp đồng máy: [SPEC-perm-check](../specs/SPEC-perm-check.md) (D-754, [ADR-0171](../adr/0171-perm-check-read-only.md)). Lệnh chỉ đọc, không cấp quyền.
- **Đầu phiên** (cùng lúc với §1): chạy `python3 scripts/xt.py perm-check --fix-plan`; ở dự án đích dùng `python3 .xtemplates/scripts/xt.py`.
  SessionStart và `doctor` đã in sẵn dòng lệch của các kiểm cục bộ (không gọi mạng); `gh`, secret và ruleset (PC-03…PC-05) chỉ chạy ở lệnh này.
- **Khối "Agent tự sửa"**: sửa bằng Edit/Write, nêu lý do trong commit.
- **Khối "Chủ chạy"**: gộp thành **một** đoạn báo người (như §4), rồi làm tiếp việc không phụ thuộc. Script cài do chủ chạy
  ở **terminal riêng** (`scripts/xt-perm-setup.sh`, dự án đích `.xtemplates/scripts/xt-perm-setup.sh`), mặc định chỉ in kế hoạch.
  Agent không chạy `--apply`: guard chặn (DESTROY, ADR-0173); chưa xác minh lệnh `!` có qua PreToolUse không, nên không dùng `!`.
- Việc phụ thuộc quyền còn thiếu: `loop defer --task <ID> --reason "perm: <PC-ID>"`, không `loop block` cả vòng.
- Một kiểm cụ thể: `perm-check --explain PC-NN`. `--strict` cho exit 1 khi có `FAIL` (mặc định luôn 0).
- Bị bộ phân loại chặn (PC-07) là kết luận: không thử lệnh khác cho cùng hiệu ứng.

## 7. Tự chủ ở L4
Còn việc tự làm được thì làm tiếp, không dừng sau một việc. Vòng đã kết thúc mà PLAN còn task tự làm được thì Stop hook chặn
dừng một lần mỗi lượt, tối đa 3 lượt liên tiếp không có `loop record`; lượt 4 báo một lần rồi ngừng nhắc, không defer (SPEC §2.5, D-898). Điểm quyết định tự duyệt ghi `loop decide` (ADR-0008). Điểm dừng bắt buộc
(tiền thật, dữ liệu người dùng thật, khoá thật) vẫn `loop defer`; nhà của chúng là
[`stop-points-and-escalation.md`](../../framework/11-autonomous-loop/stop-points-and-escalation.md).
