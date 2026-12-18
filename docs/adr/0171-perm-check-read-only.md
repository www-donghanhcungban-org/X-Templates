# ADR-0171: Lõi kiểm quyền L4 chỉ đọc (`xt_perm.py`, PERM-CHECK)

- **Trạng thái:** Đã chấp nhận ngày 2026-12-18 theo D-754 (T-5752, trước là T-5287). Hợp đồng ở [SPEC-perm-check](../specs/SPEC-perm-check.md) bản 1.1.
- **Liên quan:** [ADR-0127](0127-auto-mode-three-layers.md) (ba lớp quyền) · [ADR-0130](0130-merge-actor.md) (`merge_actor`) · [ADR-0143](0143-remove-devqueue-wrapper.md) (PC-08 bỏ tệp khoá hàng đợi) · `LOOP-STOP-023`, `LOOP-STOP-025`.

## Bối cảnh

Ở `merge_autonomy: L4` phiên dừng vì một khoá thiếu mà không ai biết: token `gh` thiếu scope, secret steward chưa đặt, ruleset thiếu check, `/tmp` đầy. SPEC-perm-check định nghĩa chín kiểm PC-01…PC-09 và để quyết định kiến trúc cho ADR đi cùng task mã đầu tiên. Task này làm PC-01…PC-05 và PC-08; PC-06, PC-07, PC-09, script cài và phần nối vào `xt.py`/`doctor`/SessionStart là task sau.

## Yếu tố quyết định

- Chỉ đọc: không ghi tệp, không đổi quyền, không gọi API ghi. Đây không được thành đường để agent tự cấp quyền.
- Không đọc được thì báo `UNK` kèm cách cho biết. Không đoán `PASS` hay `FAIL`, không thử đường khác.
- `scripts/xt.py` đã chạm trần dòng (T-5016). Lệnh ngoài phải giả được trong test, không gọi mạng.
- Kiểm sau phải thêm vào được mà không sửa kiểm trước.

## Quyết định

1. **Mô-đun riêng `scripts/xt_perm.py`, chỉ stdlib.** Mỗi kiểm là một hàm nhỏ `pcNN(ctx) -> Result` đăng ký ở `CHECKS` theo thứ tự ID. `Result` có `id`, mức `OK`/`WARN`/`UNK`/`FAIL` (theo §3.2 của SPEC), người sửa `A`/`H`/`A+H`, lý do và lệnh sửa (hoặc cách cho biết với `UNK`). Một kiểm nhiều phần (PC-03, PC-08) gộp theo mức nặng nhất `OK < WARN < UNK < FAIL`. Kiểm đọc lỗi không chặn kiểm khác.
2. **Một cửa cho lệnh ngoài.** Mọi lệnh `gh` đi qua `Ctx.run`, mặc định `run_cmd`: không shell, không stdin, `GH_PROMPT_DISABLED=1`, hạn 30 giây. Thiếu chương trình trả 127, quá hạn 124. `gh repo view` chỉ chạy một lần cho mọi kiểm. Test thay `Ctx.run` bằng bảng giả và kiểm rằng chỉ có lệnh đọc được gọi.
3. **Bên gọi đọc cấu hình.** `Ctx` nhận mức tự chủ (0–4) và `merge_actor`. Các giá trị này do `xt.py` đọc từ `xt.yaml` theo luật sẵn có: giá trị chặt hơn giữa cây làm việc và nhánh đích. Mô-đun không có bộ đọc YAML thứ hai. Khi nối vào, `xt.py` chỉ thêm dòng đăng ký lệnh.
4. **Nguồn dữ kiện từng kiểm**, chọn theo kết quả lệnh thật ở mục Xác nhận:
   - PC-01 đọc `payload.permission_mode`. `auto`, `bypassPermissions` và `plan` là `OK`; giá trị khác là `WARN`; thiếu là `UNK`.
   - PC-02 đọc hợp của `.claude/settings.json` và `.claude/settings.local.json`. Kiểm `allow` có `Bash`, tám mục `deny` khớp nguyên văn (`sudo`, hai dạng force-push, hai dạng `rm -rf`, `*.pem`, `*.key`, `*id_rsa*`), `ask` rỗng và có hook `PreToolUse` cho Bash gọi guard. Cũng kiểm khoá chế độ sai chỗ qua `xt_automode.problems`. Mọi `defaultMode` ở settings dự án đều là lỗi, không chỉ giá trị `auto`. `disableAutoMode: "disable"` là lỗi dù ở gốc hay trong `permissions`.
   - PC-03 dùng `gh auth status --active --json hosts`: lấy tài khoản đang dùng, `state`, `scopes`; không lấy token. Quyền push lấy từ `gh api repos/{o}/{r} --jq .permissions`. Chuỗi scope rỗng (token fine-grained hoặc biến môi trường) là `UNK`, không phải `FAIL`.
   - PC-04 chỉ đọc tên secret bằng `gh secret list --json name`. Repo không có `XT_STEWARD_TOKEN` thì xem thêm `repos/{o}/{r}/actions/organization-secrets`: trả 404 hoặc 422 (chủ không phải tổ chức) là `FAIL`, lỗi khác là `UNK`.
   - PC-05 dùng `repos/{o}/{r}/rules/branches/{b}` thay cho danh sách `rulesets`, vì nó trả rule đang hiệu lực, có cả ruleset tổ chức, và chỉ cần quyền đọc. Không có check thì đọc bảo vệ nhánh kiểu cũ `branches/{b}/protection/required_status_checks`; 404 nghĩa là không bảo vệ. Check phải có lấy từ `.github/rulesets/main.json` của repo. Từ L3 trở lên còn đòi strict up-to-date.
   - PC-08 kiểm `/tmp` còn ≥ 10 % (dưới mức đó là `FAIL`, sửa bằng `xt.py tmp-clean`) và CPython ≥ 3.13 (thấp hơn là `WARN`). Khi `sandbox.enabled` trên Linux, thiếu `socat` hoặc `bwrap` là `WARN`.

## Phương án đã xét

| Câu hỏi | Phương án bỏ | Vì sao bỏ |
|---|---|---|
| Nơi đặt mã | Thêm vào `xt.py` | Vượt trần dòng (T-5016); nới trần cần ADR riêng mà không có lợi gì |
| Ruleset | `GET repos/{o}/{r}/rulesets` rồi từng `rulesets/{id}` | Danh sách không có `rules`, cần thêm N lần gọi; bỏ sót ruleset tổ chức; rule hiệu lực đã có ở `rules/branches` |
| Đăng nhập `gh` | Phân tích chữ của `gh auth status` | Chữ dành cho người, có dòng che token; `--json hosts` (gh 2.95.0) có `state` và `scopes` mà không lộ token |
| Cấu hình | Mô-đun tự đọc `xt.yaml` | Thành nhà thứ hai của luật đọc khoá, bỏ mất luật "giá trị chặt hơn với nhánh đích" |
| Thiếu secret repo | `FAIL` ngay | Secret tổ chức chia cho repo cũng dùng được trong workflow; báo `FAIL` lúc đó là sai |

## Hệ quả và đường lùi

- PC-02 khớp `deny` nguyên văn. Dự án đích viết luật tương đương bằng cú pháp khác sẽ bị `FAIL`; lệnh sửa chỉ ra mục thiếu.
- PC-04 không đọc secret của environment. Steward đặt token ở environment thì PC-04 báo `FAIL`; ghi lại khi có trường hợp thật.
- PC-05 không đối chiếu `integration_id`. Một app khác đăng check cùng tên vẫn tính là có (lệch có chủ ý: SPEC chỉ đòi tên check).
- Lùi: xoá `scripts/xt_perm.py` và test. Chưa có lệnh hay hook nào gọi mô-đun, nên không có cấu hình phải khôi phục.

## Xác nhận

Lệnh chỉ đọc chạy ngày 2026-12-18 với gh 2.95.0, trên repo khung và một repo công khai không có quyền (SPEC §5):

- `rules/branches/main` trả list rule. Rule `required_status_checks` có `parameters.strict_required_status_checks_policy` và `required_status_checks[].context` kèm `integration_id`. Repo công khai không có quyền push vẫn đọc được (exit 0).
- `gh api repos/{o}/{r}/rulesets` chỉ trả `id`, `name`, `target`, `enforcement`, `source_type`, không có `rules`.
- `gh secret list` khi thiếu quyền thoát 1: `HTTP 403: You must have repository read permissions or have the repository secrets fine-grained permission`. PC-04 báo `UNK`.
- `branches/main/protection/required_status_checks` khi không bảo vệ kiểu cũ: `HTTP 404 Branch not protected`.
- `actions/organization-secrets` ở repo của tài khoản không phải tổ chức: `HTTP 422 Validation Failed`.
- `gh auth status --active --json hosts` khi chưa đăng nhập thoát **0** với `{"hosts":{}}` (thông báo ra stderr). Vì vậy PC-03 xét `hosts`, không xét mã thoát.
- (T-5753) Lược đồ dòng của `.autopilot/denials.jsonl` đọc từ `scripts/xt_denials.py` (`build`, `read`): `schema` = 1, `at` là ISO 8601 UTC có múi giờ (`now_iso`), `session`, `agent`, `agent_type`, `mode`, `tool`, `kind` (`verdict`/`no_verdict`/`unavailable`), `label` đã che, `program`, `digest`; không có nội dung lệnh. `read` nuốt lỗi I/O và trả rỗng, nên PC-07 tự kiểm tệp có mà không đọc được (`UNK`).
- (T-5753) Đọc tên khoá `~/.claude/settings.json` từ phiên (Bash, `python3` gọi `pc09`) ngày 2026-12-18: đọc được, không bị chặn. Đầu ra chỉ có mức và việc có hay không ba khoá `disableAutoMode`, `autoMode.environment`, `permissions.denyInsteadOfPrompting`, không có giá trị.
- (T-5754) Cú pháp lệnh `gh` trong `--fix-plan` và `xt-perm-setup.sh` đối chiếu `gh <lệnh> --help` của gh 2.95.0 ngày 2026-12-18: `gh auth refresh -s`/`-h`, `gh auth login -s`, `gh api -X/--method`, `--input`, `-q/--jq`, `gh repo view --json isInOrganization,viewerPermission` có thật. `gh secret … --help` bị guard chặn nên không đọc; cú pháp `gh secret list --json name` lấy từ lệnh thật ở trên, `gh secret set NAME --repo R` (đọc giá trị từ stdin) chưa xác minh bằng lệnh thật.
- (D-898, rà độc lập lô B, 2026-12-19) Mức tự chủ của `make_ctx` đọc nhánh đích từ `refs/remotes/origin/HEAD` (git cục bộ, không mạng; vắng thì `origin/main` như cũ, không có remote thì L1 kèm lý do ở đầu báo cáo và khoá `level_note` của `--json`). PC-05 ở L3+ với ruleset khai `strict_required_status_checks_policy: false` (tệp mẫu, BASE-GATE-007) vẫn `FAIL`; lời sửa bảo sửa tệp thành `true` trước rồi mới áp, không in lệnh `POST` riêng (script áp tự tạo ruleset khi chưa có). PC-07 chỉ `FAIL` khi chuỗi liên tiếp thuộc `payload.session_id` hiện tại, phiên khác là `WARN`. PC-04 đọc secret tổ chức bằng `gh api --paginate --slurp` (list các trang, `gh api --help` của gh 2.95.0); `xt-perm-setup.sh` liệt kê ruleset bằng `--paginate` và lọc `source_type == "Repository"` (chạy chỉ đọc trên repo khung ngày 2026-12-19: ba ruleset `Repository`, exit 0), từ chối đối số thừa (exit 2), không ghi tệp đường lùi xuyên symlink, và dừng bước secret khi không có `XT_STEWARD_TOKEN` lẫn TTY.

Chưa xác minh bằng lệnh thật: `state` khác `success` khi token hết hạn; vị trí chính thức của `disableAutoMode` (nên kiểm cả hai chỗ). Test: `tests/test_perm_check.py` phủ dòng và nhánh 100 % mô-đun, gồm các ca S-901…S-904, S-907 và S-909.
