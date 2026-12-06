# SPEC-up — Một lệnh khởi động phiên tự chủ: kiểm, tự sửa phần đảo ngược được, hỏi người một lần, khởi vòng

| Trường | Giá trị |
|---|---|
| ID tính năng | UP (T-5302…T-5307) — D-757…D-761, ADR-0137 |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, ADR-0008) |
| Phiên bản | 1.0 |
| Thay | Lệnh riêng của [SPEC-session-check](SPEC-session-check.md) 1.0 và [SPEC-perm-check](SPEC-perm-check.md) 1.0 (chưa có mã): các kiểm của chúng thành nhóm kiểm của `up` theo bảng §2.2; phần chưa đưa vào ghi ở §5 |
| Nghiên cứu | [2026-12-06-autonomous-main-session](../../research/2026-12-06-autonomous-main-session.md) |
| Mã | Mô-đun `scripts/xt_up.py` (chỉ stdlib), một dòng đăng ký trong `scripts/xt.py`; thuộc tính `người:` ở `loop init` |

## 1. User story
Là chủ dự án, tôi clone repo, cài, mở phiên và gõ "tiếp tục": phiên tự kiểm mọi thứ nó cần để chạy tới xong, tự sửa phần nó
được phép, hỏi tôi **một lần** phần chỉ tôi làm được, rồi làm liên tục tới hết việc; việc cần tôi nằm cuối và được gom lại.

## 2. Giao ước

### 2.1 Lệnh
| Lệnh | Việc | Exit |
|---|---|---|
| `xt.py up [--json] [--offline] [--brief] [--mode M] [--payload FILE\|-]` | Chạy các kiểm §2.2, in bảng + ba khối §2.3. Chỉ đọc | 0 · 1 có `FAIL` · 2 đối số/tệp sai |
| `xt.py up --apply [--plan PLAN]` | Như trên, rồi làm các dòng **A** (§2.4); có `--plan` và chưa có vòng đang chạy → `loop init --plan PLAN --single-session` | 0 · 1 còn `FAIL` sau khi sửa |

`--offline` bỏ mọi kiểm cần mạng (UP-03…UP-06 thành `UNK`). `--brief` chỉ in dòng khác `OK` và các khối, ≤ 900 ký tự (cắt dòng
`INFO` trước). `--mode` hoặc `permission_mode` của payload hook cho UP-01; phiên cloud lấy từ `get_session`.

### 2.2 Các kiểm (ID ổn định, không tái sử dụng)
Mức: `OK` · `INFO` · `WARN` (chạy được, dễ vấp) · `FAIL` (chắc chắn dừng) · `UNK` (không đọc được nguồn, kèm cách làm cho biết;
không bao giờ thành `OK`). **A** = agent tự làm bằng `up --apply` hoặc lệnh nêu; **H** = chỉ người.

| ID | Kiểm | Lệch khi | Ai | Nguồn cũ |
|---|---|---|---|---|
| UP-01 | Chế độ quyền | không thuộc `auto`/`plan`/`bypassPermissions` → `WARN` H; vắng → `UNK` (phiên cloud A: tự đọc `get_session`) | H | SC-03, PC-01 |
| UP-02 | Công cụ | CPython < 3.13, thiếu `git` hoặc `gh` → `FAIL` H; clone nông → `WARN` A (`git fetch --unshallow --tags origin`: progress-check và G7 cần lịch sử) | H/A | PC-08 |
| UP-03 | Quyền GitHub | `gh api repos/{o}/{r}` lỗi → `FAIL` (chưa đăng nhập/không có repo); `permissions.push` false → `FAIL` | H | PC-03 |
| UP-04 | Cài đặt merge của repo | khác hồ sơ §2.5 → `WARN` | A khi `admin`, không thì H | — (D-758) |
| UP-05 | Ruleset nhánh mặc định | `rules/branches/{b}` không có `required_status_checks` → `WARN` | H (`admin-plan --script`) | PC-05 |
| UP-06 | Mạng | host trong `up_hosts` (xt.yaml; mặc định `api.github.com`) không tới được → `WARN` | A ở phiên cloud (`update_environment`), H nơi khác | — |
| UP-07 | Settings dự án | `.claude/settings.json` không đọc được → `FAIL`; vấn đề của `xt_automode.problems`, thiếu hook SessionStart/PreToolUse/Stop → `WARN` | A (Edit, lý do trong commit) | SC-05, PC-02 |
| UP-08 | Thư mục tạm | còn < 10 % → `FAIL` | A (`xt.py tmp-clean`) | PC-08 |
| UP-09 | Vòng autopilot | chưa có vòng → `WARN` A (`up --apply --plan`); `blocked` → `WARN` H (`loop unblock`); vòng gắn phiên khác → `WARN` A (`loop attach`) | A/H | SC-07 |
| UP-10 | Kế hoạch | luôn `INFO`: số task mở theo PLAN, việc `(người: …)`, PLAN gợi ý (PLAN nêu ở `--plan`, không thì PLAN của vòng đang chạy, không thì PLAN có nhiều task tự làm nhất) | — | — |
| UP-11 | Tiếp tục sau hạn mức | luôn `INFO`: phiên cloud (`CLAUDE_CODE_REMOTE=true`) → A đặt `send_later` tại `resetsAt` (D-761); nơi khác → H bật `/config` "Continue automatically at usage limit" | A/H | — |

### 2.3 Ba khối đầu ra
1. **Agent tự làm** — mọi dòng A khác `OK`, mỗi dòng một lệnh.
2. **Cần người — một lần, đầu phiên** — mọi dòng H khác `OK`, mỗi dòng một việc cụ thể (lệnh, nút, tệp). Agent báo khối này
   cho người **một lần** rồi làm tiếp mọi việc không phụ thuộc; việc phụ thuộc → `loop defer --reason "up: UP-NN"`.
3. **Việc người cuối kế hoạch** — task `(người: …)` của PLAN gợi ý; vòng tự `defer` chúng (§2.6).
Cuối cùng một dòng **Bước kế** (lệnh đầy đủ).

### 2.4 `--apply`
Theo thứ tự, mỗi bước in ✓/✗ và đi tiếp khi một bước lỗi: (1) `xt.py doctor --fix --offline`; (2) UP-04 khi `admin`: ghi giá trị
cũ vào `.autopilot/up/github-before-<UTC>.json` **trước**, rồi `gh api -X PATCH repos/{o}/{r}` chỉ các khoá lệch; (3) UP-08: `xt.py
tmp-clean`; (4) có `--plan` và UP-09 báo chưa có vòng: `xt.py loop init --plan PLAN --single-session`. Không bước nào ghi
ruleset, secret, quyền Actions, `~/.claude`, `autoMode` (ADR-0127; D-758). Sau cùng chạy lại các kiểm và in kết quả.

### 2.5 Hồ sơ cài đặt merge (UP-04)
`allow_squash_merge: true`, `allow_merge_commit: false`, `allow_rebase_merge: false`, `squash_merge_commit_title: PR_TITLE`,
`delete_branch_on_merge: true`. Không đổi `allow_auto_merge` (ADR-0036: máy merge ghim head, không auto-merge).

### 2.6 Thuộc tính `người:` trên dòng task (D-759)
`- [ ] \`T-NNN\` <việc> (người: <lý do>; sau: …) — Gate: \`…\`` — khoá `người:` đứng đầu nhóm ngoặc hoặc sau `;`. `loop init` đặt
mọi task mở có khoá này vào `deferred` với lý do `người: <lý do>`; vòng làm hết việc tự làm rồi trả `done-pending-human`;
`loop resolve --task` trả task lại cho vòng khi người đã xong phần của mình. Mẫu PLAN đặt các task này ở mục cuối.

## 3. Ca nghiệm thu (test bằng dữ liệu giả, không gọi mạng thật)
| ID | Cho | Thì |
|---|---|---|
| U-01 | payload `permission_mode: default` | UP-01 `WARN`, H, khối "Cần người" có cách chọn Auto |
| U-02 | không payload, không `--mode` | UP-01 `UNK`, có gợi ý `get_session`/`/status` |
| U-03 | `gh api` lỗi xác thực | UP-03 `FAIL` H `gh auth login`; UP-04/05 `UNK`; exit 1 |
| U-04 | repo `delete_branch_on_merge: false`, `admin: true` | UP-04 `WARN` A; `--apply` ghi tệp giá trị cũ rồi PATCH đúng một khoá |
| U-05 | như U-04 nhưng `admin: false` | UP-04 `WARN` H, `--apply` không PATCH |
| U-06 | `--offline` | UP-03…06 `UNK`, không gọi `gh`/mạng |
| U-07 | settings có `defaultMode` | UP-07 `WARN` A nêu khoá |
| U-08 | chưa có `.autopilot/state.json`, `--apply --plan P` | gọi `loop init --plan P --single-session`; không `--plan` thì chỉ báo |
| U-09 | PLAN có task `(người: khoá thật)` | UP-10 liệt kê ở khối 3; `loop init` đặt nó vào `deferred` |
| U-10 | `--brief` với nhiều dòng | ≤ 900 ký tự, giữ mọi `WARN`/`FAIL` |
| U-11 | `CLAUDE_CODE_REMOTE=true` | UP-11 A nêu `send_later` tại `resetsAt` |
| U-12 | thư mục tạm còn 5 % | UP-08 `FAIL` A `tmp-clean` |

## 4. Ngoài phạm vi
Đổi model/effort/tên phiên thay người; ghi ruleset/secret/`~/.claude`; tự mở khoá vòng `blocked` (người xem, ADR-0051); đa host.

## 5. Phần của hai SPEC cũ chưa đưa vào (giữ ID, làm khi có số đo — `LOOP-ORCH-020`)
SC-01/02 (model, effort: chỉ thông tin), SC-04 (tên phiên: hook SessionStart đã nhắc), SC-08 (khối luật lõi sau nén), PC-04
(secret steward: `admin-plan` đã kiểm), PC-06 (canary: `xt_deploy.canary_config` đã kiểm), PC-07 (`loop denied` đã có), PC-09
(tên khoá `~/.claude`), Stop hook mở rộng §2.5 cũ (vòng đã chặn dừng sớm khi có `state.json`; `up --apply` khởi vòng).
