# Phiên chính tự chủ toàn diện — từ clone tới xong, chỉ dừng khi hết hạn mức hoặc mất mạng

> Ngày viết: 2026-12-06 · Trạng thái: nghiên cứu + đề xuất đã tự duyệt (ADR-0008) · Quyết định: D-757…D-761 · ADR-0137 ·
> SPEC: [`SPEC-up`](../docs/specs/SPEC-up.md) · Kế hoạch: [`PLAN-autonomy-2026-12-06`](../docs/autopilot/PLAN-autonomy-2026-12-06.md) ·
> Đối chiếu trên Claude Code CLI 2.1.337 (phiên cloud), `gh` qua proxy của phiên.

## 1. Câu hỏi
Chủ dự án yêu cầu (2026-12-06), kim chỉ nam **nhanh, ít mã, chất lượng cao, trải nghiệm liền mạch**:
1. Chỉ cần clone, cài, chạy: thiếu quyền thì xin **ngay từ đầu**, tự cấu hình tối ưu mọi thứ, kể cả GitHub.
2. Sau đó lập lại kế hoạch và triển khai tới xong; chỉ dừng khi hết hạn mức hoặc mất mạng.
3. Việc cần người quyết để **cuối** kế hoạch.
4. Chỉ chặn lệnh nguy hiểm; còn lại cho chạy hết, kể cả API GitHub.

## 2. Kết luận ngắn
1. **Máy đã có gần đủ, chỉ thiếu một cửa vào.** Vòng `loop` + Stop hook đã chặn dừng sớm (trả `block` khi còn task), `loop defer`
   đã gom việc người thành `done-pending-human`. Nhưng phiên mới **chưa `loop init`** nên Stop hook im (`stop-guard.sh` thoát khi
   không có `.autopilot/state.json`) và agent dừng sau một việc. Cần **một lệnh** làm trọn: kiểm → tự sửa phần đảo ngược được →
   gom việc người thành một khối → khởi vòng. Chọn `xt.py up` (D-757), gộp hai SPEC đã duyệt mà chưa có mã (session-check,
   perm-check) thành một mô-đun, dùng lại `doctor`, `admin-plan`, `xt_automode`.
2. **Phiên cloud đọc được cấu hình của chính nó.** `get_session` (MCP của phiên) trả `permission_mode: auto`, `effort_level`,
   model, `rate_limit_info.resetsAt`, cửa sổ nén 400K — trái giả định "phiên không đọc được chế độ quyền" của
   [nghiên cứu 2026-12-05](2026-12-05-auto-mode-first-runs.md). Hook nhận `permission_mode` ở trường chung (TL: hooks).
3. **GitHub của repo khung đã gần tối ưu** (đo 2026-12-06): chỉ squash, tiêu đề squash = tiêu đề PR, xoá nhánh sau merge,
   ruleset `main` có `required_status_checks` + `pull_request`, token phiên có `admin`. Dự án đích thì chưa: `up --apply` vá
   cài đặt merge của repo khi token có quyền quản trị (D-758); ruleset, secret, quyền Actions giữ cho người.
4. **"Chỉ chặn nguy hiểm" đã là chính sách guard** (ADR-0018: không hỏi người, chỉ `deny` mã nguy hiểm). Khó chịu thật đến từ
   **ca chặn nhầm** khi bộ đọc không chắc: 3/31 lệnh vô hại trong corpus đo hôm nay bị chặn (§4.1). Sửa bộ đọc cho đúng thay vì
   nới chính sách (D-760). API GitHub: guard cho mọi ghi REST trừ nhóm nguy hiểm (ruleset, secret, merge thiếu điều kiện, push
   thẳng `main`); GraphQL và `gh pr`/`gh issue` bị **proxy của phiên cloud** chặn, repo không đổi được (TL: cloud-environments).
5. **Việc người xếp cuối bằng một thuộc tính**: `(người: lý do)` trên dòng task → `loop init` tự `defer` → vòng làm hết việc
   tự làm rồi dừng ở `done-pending-human` (D-759). Không thêm máy mới.
6. **Hết hạn mức**: terminal có `/config` "Continue automatically at usage limit" (≥ 2.1.234); `-p` có watchdog
   (`CLAUDE_CODE_RETRY_WATCHDOG`); phiên cloud **không** tự tiếp tục. Giao thức: khi khởi vòng ở cloud, đặt `send_later`
   "tiếp tục" tại `resetsAt` (D-761). Mất mạng: Claude Code tự retry 10 lần, backoff mũ; mất hẳn thì phiên dừng, nối lại bằng
   "tiếp tục" (PROGRESS + `loop attach`).
7. **Không tự cấp quyền.** Xin quyền ngay từ đầu nghĩa là **gom và hỏi một lần**, không phải agent tự ghi `~/.claude`, `autoMode`
   hay nới ruleset (ADR-0127, D-723; bộ phân loại chặn `Self-Modification`). Phiên cloud xin thêm host bằng `update_environment`
   (người duyệt một lần) — đã làm trong phiên này cho `docs.github.com`, `github.blog`, `cli.github.com`.

## 3. Nguồn và mức tin cậy
| Ký hiệu | Nguồn | Cách đọc | Mức |
|---|---|---|---|
| **TL** | `code.claude.com/docs/en/{hooks,permission-modes,permissions,auto-mode-config,errors,env-vars,cloud-environments,claude-code-on-the-web,headless,scheduled-tasks,sandboxing,best-practices}.md`, changelog tới 2.1.337 | subagent `researcher`, WebFetch (tóm tắt bằng model nhỏ) | tài liệu nhà cung cấp, chưa đối chiếu từng chữ |
| **GH** | `docs.github.com/en/rest/{repos/repos,repos/rules,pulls/pulls,actions/permissions,actions/secrets,using-the-rest-api/rate-limits…}`, `cli.github.com/manual`, `github.blog/changelog` | `researcher`, curl bản markdown | tài liệu nhà cung cấp |
| **AN** | Anthropic engineering: harnesses cho agent dài (2025-11-26), harness design (2026-03-24), auto mode (2026-03-25), context engineering (2025-09-29), writing tools (2025-09-11), building effective agents (2024-12-19) | `researcher` | số tự công bố |
| **HK** | OpenAI Codex (long-horizon, PLANS.md, best practices), Gemini CLI | snippet tìm kiếm | thứ cấp |
| **ĐO** | `gh api` trên repo khung, `xt.py guard-check`, `get_session`, `get_environment`, curl qua proxy | phiên chính chạy trực tiếp | **đo được** |

## 4. Dữ kiện

### 4.1 Đo trong repo khung (2026-12-06)
| Điều | Kết quả |
|---|---|
| Cài đặt merge (`GET repos/{o}/{r}`) | `allow_squash_merge` true, merge commit/rebase false, `squash_merge_commit_title` PR_TITLE, `delete_branch_on_merge` true, `allow_auto_merge` false, `allow_update_branch` false; token `admin: true` |
| Ruleset | `main` (branch), `release tags`, `release tags creation` active; `rules/branches/main` = deletion, non_fast_forward, required_status_checks, pull_request |
| Hạn mức REST | 15 000/giờ (token proxy, `rate_limit`) |
| Mạng phiên cloud | Limited; ban đầu chỉ `github.com`, `api.github.com` + trình quản lý gói; `docs.github.com` → proxy 403; `code.claude.com` 200 |
| Vòng autopilot | không có `.autopilot/` sau clone → Stop hook không chặn dừng |
| Kế hoạch | 41 task `[ ]` ở 18 PLAN; hai PR nháp của phiên khác (#1091, #1092) đang giữ đầu hàng |
| Guard, 31 lệnh corpus | **Chặn nhầm lệnh vô hại** (3): `sed -n "$(grep -n '^X' f \| cut -d: -f1),+75p" f` (BUDGET: giá trị động ở đối số `sed`); `cat <<'EOF' \| python3 -` (heredoc, BUDGET) trong khi `python3 -c "…"` cùng hiệu ứng thì được; `"$(grep -n 'def addon(' f \| cut …)"` (đọc sai ngoặc trong nháy đơn lồng `$( )` thành "nháy/ngoặc không đóng"). Chặn đúng: `rm -rf /`, push `main`, ghi/xoá ruleset, ghi secret, merge thiếu review. Cho chạy: PATCH cài đặt repo, `automated-security-fixes`, `ccr/ready_for_review`, comment, `actions/permissions/workflow`, `gh pr create --draft`, `pip install` |
| **Đính chính** (đo lại bằng `guard.bash_decision` trực tiếp, cùng ngày) | `cat <<'EOF' \| python3 -` đủ dòng kết → **cho chạy**: ca đo trên là lỗi đo (corpus đọc theo dòng nên cắt heredoc). `sed -n "$(…)"` có script động → chặn **đúng**: GNU sed `e`/`w` chạy lệnh/ghi tệp, guard không biết giá trị. `find . … -delete` → chặn đúng chính sách (D-153). Chỉ còn **một** lỗi bộ đọc: ngoặc trong nháy đơn lồng `$( )` trong nháy kép (T-5307) |
| Cổng commit (T-5303) | commit đụng `scripts/xt.py`/`xt.yaml` chạy mọi lớp test: 4 tiến trình trên 4 vCPU quá trần 1 200 s của hook (919/1 012 lớp) → commit bị chặn; 8 tiến trình 1 133 s (D-763) |

### 4.2 Claude Code (TL)
- **Stop**: payload có `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons`; `decision: block` + `reason`;
  trần **8** lần chặn liên tiếp, đếm lại khi có tool call (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). Cloud: Stop có thể bị bỏ qua ≤ 1 phút
  khi làm mới credential (2.1.334).
- **SessionStart**: `source` ∈ startup/resume/clear/compact/fork; `model` có thể vắng; `session_title`; `permission_mode` là trường
  chung; `effort` chưa chắc có. `additionalContext` ≤ 10 000 ký tự mỗi chuỗi (vượt → tệp + 2 000 ký tự xem trước).
- **Auto**: thứ tự deny/ask → hook → bộ phân loại; bỏ luật allow rộng (`Bash(*)`, interpreter có wildcard, `Agent`, `Monitor`);
  `autoMode` chỉ đọc từ `~/.claude`, managed, `--settings`; chặn mặc định gồm merge PR chưa người duyệt, tắt CI check, force push,
  `curl | bash`, deploy production. 3 lần chặn liên tiếp hoặc 20 cộng dồn → tạm dừng hỏi người; `-p` từ 2.1.337 thoát 1 khi Auto
  không kiểm được hành động. `permissions.denyInsteadOfPrompting` (user/managed) cho phiên vắng người khỏi treo.
- **Hết hạn mức** (errors): chặn request tới giờ reset; terminal tự tiếp tục khi bật "Continue automatically at usage limit";
  Desktop "Auto-continue when limits reset"; `-p` có watchdog và `…_MAX_USAGE_LIMIT_WAIT_MS`; cloud: không thấy tự tiếp tục.
- **Lỗi mạng/API**: retry tối đa 10 lần (`CLAUDE_CODE_MAX_RETRIES` ≤ 15), backoff mũ; `API_TIMEOUT_MS` 600 000.
- **Cloud**: setup script chạy bằng root (Ubuntu 24.04), được cache khi ≤ ~5 phút, hết hạn ~7 ngày; `CLAUDE_CODE_REMOTE=true`;
  proxy GitHub chặn GraphQL (403), `gh pr`/`gh issue`, xoá nhánh, push tag; chỉ repo gắn với phiên; VM 4 vCPU/16 GB/30 GB.
- **Khác**: subagent depth mặc định 3 (repo đặt 1); `/loop` + `ScheduleWakeup` 1 phút–1 giờ; routine cloud ≥ 1 giờ, chạy ở Auto.

### 4.3 GitHub (GH)
- Cài đặt repo (`PATCH repos/{o}/{r}`, quyền Administration: write): `allow_auto_merge` mặc định false, `delete_branch_on_merge` false,
  `allow_update_branch` false (chỉ là nút gợi ý; REST `update-branch` vẫn chạy), `squash_merge_commit_title` PR_TITLE|COMMIT_OR_PR_TITLE.
- Ruleset: ghi cần Administration: write; **đọc** (`GET rulesets`, `rules/branches/{b}`) chỉ cần Metadata: read.
- **Không có REST** để bật auto-merge hay chuyển nháp → sẵn sàng (chỉ GraphQL); phiên cloud có `…/pulls/{n}/ccr/ready_for_review`.
  Merge queue có REST: `PUT pulls/{n}/merge-async` (`merge_action` default|direct_merge|merge_queue). `PUT pulls/{n}/merge` với `sha`
  ghim head (409 khi lệch); `update-branch` với `expected_head_sha` (422 khi lệch).
- Hạn mức: token người 5 000/giờ (Enterprise Cloud 15 000), `GITHUB_TOKEN` 1 000/giờ/repo; phụ: 100 đồng thời, 900 điểm/phút
  (ghi = 5 điểm), tạo nội dung ≤ 80/phút và ≤ 500/giờ.
- 2026: Copilot approvals GA (2026-10-28, tính vào số approve bắt buộc, tắt mặc định); ruleset chặn theo coverage (2026-06-30).

### 4.4 Thực hành cho agent chạy dài (AN, HK)
- Phiên khởi tạo dựng `init.sh` + tệp tiến độ + danh sách tính năng; mỗi lượt chọn **một** việc ưu tiên cao nhất chưa xong, kết thúc
  bằng commit; chỉ đánh dấu "đạt" sau khi kiểm thật, kiểm end-to-end như người dùng (trình duyệt). Khung đã có tương ứng:
  PLAN + `loop record` + `ui-verify`.
- Người chấm tách khỏi người làm, hoài nghi; "gỡ dần từng thành phần" khi model mạnh lên; Opus 4.5+ không cần reset ngữ cảnh, chỉ nén.
- "Cho Claude một lệnh kiểm" là đòn bẩy lớn nhất chống khai xong sớm; luật "không bao giờ" đặt ở deny/hook, không ở lời nhắc.
- 93 % lời hỏi duyệt được người chấp nhận (lý do của Auto); bộ phân loại bỏ lọt 17 % hành động vượt quyền (n = 52) → không thay hàng rào cứng.
- Codex: PLANS.md cho việc nhiều giờ, AGENTS.md ngắn; *termination lag*: 35–60 % số bước diễn ra sau bản vá đúng đầu tiên (HK).

## 5. Khoảng trống so với yêu cầu
| Yêu cầu | Hiện trạng | Khoảng trống | Đề xuất |
|---|---|---|---|
| Clone → cài → chạy | setup script cloud (`dev-task.sh setup` + unshallow), `doctor --fix`, chọn PLAN tay, `loop init` tay | không có một cửa vào; phiên mới dừng tự do | `xt.py up` (D-757) |
| Xin quyền từ đầu | thiếu quyền lộ ra khi lệnh hỏng; `admin-plan` chỉ in bảng | chưa gom; chưa đọc chế độ quyền | `up`: một khối "Cần người", kèm lệnh/nút cụ thể |
| Tự cấu hình GitHub | repo khung đã đúng; dự án đích làm tay theo `admin-plan --script` | agent có admin mà không dùng | `up --apply` vá cài đặt merge, lưu giá trị cũ (D-758) |
| Lập lại kế hoạch | 18 PLAN, chọn bằng phán đoán | không có bảng việc mở toàn repo | `up` in tồn đọng theo PLAN + gợi ý PLAN kế |
| Chỉ dừng khi hết hạn mức/mất mạng | Stop hook chặn dừng khi vòng đã init | cloud không tự tiếp tục sau reset | `up --apply` khởi vòng; giao thức `send_later` (D-761) |
| Việc người cuối kế hoạch | `loop defer` lúc chạy | phải phát hiện lúc chạy | `(người: …)` → tự defer lúc `loop init` (D-759) |
| Chỉ chặn nguy hiểm | guard chỉ deny mã nguy hiểm + không đọc chắc | chặn nhầm 3/31 lệnh vô hại | sửa bộ đọc theo corpus vô hại (D-760) |

## 6. Việc không làm và vì sao
- **Không** cho agent ghi ruleset/secret/quyền Actions: đổi check bắt buộc là "tắt CI check" — nhóm nguy hiểm của guard và chặn mặc định
  của bộ phân loại; máy merge dựa vào các check đó (ADR-0096).
- **Không** cho chạy mọi lệnh "không đọc chắc": bộ phân loại bỏ lọt 17 %, Thread trong Project cloud không nạp hook; guard là lớp cứng.
- **Không** ghi `~/.claude`, `autoMode`, `denyInsteadOfPrompting`: chỉ in cho chủ (ADR-0127; giữ D-754 phần này).
- **Không** dùng auto-merge của GitHub: máy merge ghim head sau khi đánh giá (ADR-0036); auto-merge cũng không có REST.
- **Không** thêm lớp đa agent mới: bằng chứng hiện có không cho thấy cần (`LOOP-ORCH-020`).

## 7. Điều chưa xác minh
- `effort` có trong payload SessionStart không; mặc định bật/tắt của "Continue automatically at usage limit".
- Phiên cloud ở hạn mức có tự tiếp tục không (chỉ thấy bản sửa 2.1.337); giao thức D-761 đo lại sau lần chạm hạn mức đầu tiên.
- `merge-async` "không chạy rule ở bước này" nghĩa là gì khi thực thi; ngưỡng thời gian VM cloud tạm dừng/thu hồi.
- Trích dẫn từ tóm tắt WebFetch chưa đối chiếu từng chữ; nguồn HK là snippet.
