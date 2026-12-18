# ADR-0172: Lõi kiểm cấu hình phiên chỉ đọc (`xt_session.py`, SESSION-CHECK)

- **Trạng thái:** Đã chấp nhận ngày 2026-12-18 theo D-752 (T-5756, trước là T-5281). Hợp đồng ở [SPEC-session-check](../specs/SPEC-session-check.md) bản 1.0.
- **Liên quan:** [ADR-0171](0171-perm-check-read-only.md) (cùng khuôn kiểm) · [ADR-0134](0134-model-tiers-from-pinned-table.md) (bảng bậc model) · [ADR-0127](0127-auto-mode-three-layers.md) (chế độ quyền) · `LOOP-HARNESS-028`, `LOOP-STOP-025`.

## Bối cảnh

Phiên mới không tự biết nó có đúng cấu hình đã chốt không: chế độ quyền, effort, tên phiên, mức tự chủ ở `xt.yaml`. SPEC-session-check định nghĩa chín kiểm SC-01…SC-09 và hồ sơ mẫu [`session-profile.json`](../../framework/templates/harness/session-profile.json), để quyết định kiến trúc cho ADR đi cùng task mã đầu tiên. Task này làm SC-01…SC-04 và SC-06. SC-05, SC-07, SC-09, phần nối vào `xt.py`/SessionStart/`doctor`, khối luật lõi (SC-08) và Stop hook là task sau.

## Yếu tố quyết định

- Chỉ đọc: không ghi tệp, không gọi lệnh ngoài, không gọi mạng. SessionStart không chặn được phiên, nên lõi chỉ báo.
- Phiên chính là model người dùng chọn (chỉ thị chủ 2026-12-06). Khung khuyến nghị, không ép.
- Payload không cho biết thì báo `UNK` kèm cách cho biết, không đoán (SPEC §5: nhiều trường chưa chắc có ở SessionStart).
- `scripts/xt.py` đã chạm trần dòng (T-5016). Kiểm sau phải thêm vào được mà không sửa kiểm trước.

## Quyết định

1. **Mô-đun riêng `scripts/xt_session.py`, chỉ stdlib, cùng khuôn ADR-0171.** Mỗi kiểm là hàm `scNN(ctx) -> Result` đăng ký ở `CHECKS` theo thứ tự ID, kèm một dòng ở `EXPLAIN` cho `--explain`. `Result` có `id`, mức `OK`/`WARN`/`UNK`/`FAIL`, người sửa `A`/`H`, lý do và lệnh sửa (hoặc cách cho biết với `UNK`, hoặc ghi chú với `OK`). `render` dựng khối ≤ 1 800 ký tự, vượt thì bỏ dòng `OK` từ cuối và giữ mọi dòng khác. `exit_code` trả 1 chỉ khi `--strict` có `FAIL`.
2. **Bên gọi đưa mọi đầu vào.** `Ctx` nhận hồ sơ đã kiểm, bảng bậc, payload hook, biến môi trường, tên repo, nhánh và khoá `xt.yaml` đã đọc. Mô-đun không có bộ đọc YAML thứ hai và không tự gọi `git`; `xt.py` đọc theo luật sẵn có khi nối vào (T-5757).
3. **Hồ sơ kiểm chặt, không đoán.** `parse_profile` đòi đúng các khoá của SPEC §2.6; khoá lạ, thiếu khoá, kiểu sai, `schema` khác 1, `effort_max` ngoài `low…max`, `name_pattern` dùng biến khác `{repo}`/`{branch}`, quá 8 `core_rules` hay bậc `recommended` không có trong `model-tiers.json` đều ném `ProfileError` nêu khoá; lệnh trả exit 2 và không in khối. Hai điểm SPEC để ngỏ, chốt ở đây:
   - `settings.forbid_env` là khoá tuỳ chọn. Hồ sơ mẫu đã có nó (biến Agent Teams, `LOOP-ORCH-021`); SPEC §2.6 liệt kê thiếu.
   - Mục `accepted[]` có `id` và `until` (dạng `YYYY-MM-DD`), `reason` tuỳ chọn. SC-09 dùng ở task sau.
4. **Bảng bậc dựng bằng `xt_tiers.build`**, không đọc lại cấu trúc bảng lần nữa. Bậc tra theo ID hoặc bí danh nguyên văn, ID có đuôi ngày, tiền tố nhà cung cấp, đuôi `[1m]`, hoặc bí danh đứng thành từ (`Opus 5.5`). Bảng hỏng thì SC-01 báo `UNK`. Lõi không đòi băm ghim của ADR-0134: SC-01 chỉ thông tin, không quyết quyền gì.
5. **Mức từng kiểm:**
   - SC-01 không bao giờ `WARN`/`FAIL`. Trong `main.recommended` là `OK`. Ngoài khuyến nghị hay model lạ vẫn `OK`, chỉ ghi chú "khuyến nghị top-2 (`/model`, tuỳ ý)". Thiếu `model` là `UNK`.
   - SC-02 đọc `payload.effort.level` (hoặc `effort` là chuỗi), rồi `CLAUDE_EFFORT`, rồi `CLAUDE_CODE_EFFORT_LEVEL`. Vượt `effort_max` là `WARN` (chỉ chi phí). Giá trị lạ hoặc vắng là `UNK`.
   - SC-03 ngoài `main.permission_modes` là `WARN`, cùng mức PC-01 (ADR-0171): phiên vẫn chạy, chỉ dừng chờ hỏi.
   - SC-04 vắng khoá `session_title` là `UNK` (payload không cho biết). Có khoá mà trống hoặc khác `<repo> — <nhánh>` là `WARN`. Người sửa là `A` (`set_session_title`) khi `CLAUDE_CODE_REMOTE=true`, còn lại `H` (`/rename`). Không biết repo hoặc nhánh (detached) là `UNK`.
   - SC-06 mỗi khoá `xt_yaml` của hồ sơ khác hoặc vắng ở `xt.yaml` là `WARN`, người sửa `A`; đổi `merge_autonomy` kèm D-NNN.

## Phương án đã xét

| Câu hỏi | Phương án bỏ | Vì sao bỏ |
|---|---|---|
| Nơi đặt mã | Thêm vào `xt.py` | Vượt trần dòng (T-5016) |
| Model ngoài khuyến nghị | `WARN` | Trái chỉ thị chủ: model là lựa chọn của người dùng; `WARN` làm agent báo lặp lại vô ích |
| Tên phiên vắng trong payload | `WARN` như "trống" | Payload SessionStart chưa chắc có trường này (SPEC §5); báo lệch khi không biết là đoán |
| Đọc `xt.yaml`, `git` trong lõi | Mô-đun tự đọc | Thành nhà thứ hai của luật đọc khoá; khó giả trong test |
| Bảng bậc | Đòi băm ghim như trần reviewer | Dự án đích sửa bảng của mình là hợp lệ cho mục đích thông tin; ghim chỉ cần ở chỗ quyết quyền |

## Hệ quả và đường lùi

- Chưa có lệnh hay hook nào gọi mô-đun. `xt.py session-check`, `--explain`, ghép SessionStart và `doctor` là T-5757 (đã làm, xem cập nhật bên dưới).
- Lời văn `LOOP-ORCH-019` (Opus → Sonnet) và hàng chọn model ở SPEC còn lệch nhau; ADR này không sửa luật đó (T-5757 đã sửa, xem bên dưới).
- Lùi: xoá `scripts/xt_session.py` và test, bỏ một dòng ở `install.py`, `xt_pack.py` và lệnh `typecheck`. Không có cấu hình phải khôi phục.
- **Cập nhật 2026-12-19 (T-5757), ghi điều đã làm, không đổi quyết định trên:**
  - Đã nối: `xt.py session-check [--json] [--strict] [--payload FILE] [--explain SC-ID] [--hook]`; `doctor` chạy SC-05, SC-06, SC-07 (mức `warn`, không đổi exit — như D-895); SessionStart in dòng lệch (`FAIL`, `WARN` rồi `UNK`) ≤ 1 800 ký tự. Phần nối (`make_ctx`) đọc mọi dữ kiện bằng hàm của `xt.py` (`_xt_keys`, `read_state`, `_git`, `_doctor_sandbox`, `xt_cmd`); các hàm kiểm vẫn không đọc gì.
  - Khối phiên của SessionStart xếp **sau** PROGRESS, trước khối quyền, chỉ lấy chỗ còn trong 9 800 ký tự theo dòng nguyên. Lệch SPEC §2.1 ("lên đầu") để giữ ngân sách mục ưu tiên của ADR-0125, cùng cách D-895 làm với khối quyền.
  - SC-05 đọc `.claude/settings.json` rồi `.claude/settings.local.json` (tệp sau đè `env`); thiếu hook bắt buộc là `FAIL`, `env` lệch, khoá cấm (ở gốc hoặc `permissions`) và biến cấm là `WARN`. Hồ sơ schema 1 không có khoá cho "`ask` không rỗng" của SPEC; PC-02 (ADR-0171) đã kiểm điều đó.
  - SC-07 đọc state như `loop status` (`read_state`): việc `deferred` và cờ `blocked` cả vòng. Lý do kiểm máy được: `/tmp` hoặc đĩa đầy (nay còn ≥ 10 %, ngưỡng PC-08) và thiếu `socat`/`bwrap`/`shellcheck`/`gh` (nay có trên PATH). Lệnh gợi ý là `loop resolve --task <ID> --reason …` cho việc chờ, `loop unblock --reason …` cho cả vòng; người sửa là `H` (D-896): gỡ việc chờ hay cờ chặn của chính agent là tự nới giám sát. Hai điểm lệch SPEC: SPEC ghi người sửa `A`, và lệnh `loop unblock --task` mà SPEC nêu không tồn tại.
  - SC-09 dùng `accepted[]` như đã chốt ở quyết định 3 (`{id: "SC-09", until, reason?}`), không đổi định dạng. Hạn tính cả ngày `until` theo ngày UTC. Hết hạn hoặc chưa chấp nhận là `WARN`, người sửa `H`.
  - Hồ sơ đọc ở `.claude/session-profile.json` của dự án nếu có, vắng thì dùng mẫu của khung. SPEC §2.6 chỉ nói "copy rồi chỉnh" mà không nêu chỗ đặt.
  - `LOOP-ORCH-019` đã sửa theo hàng "Chọn model" của SPEC: phiên chính là model người dùng chọn, khung khuyến nghị `top-2`, không ép.

- **Cập nhật 2026-12-19 (T-5758), ghi điều đã làm, không đổi quyết định trên:**
  - Khối luật lõi (SPEC §2.3) dựng từ `core_rules` của hồ sơ và `merge_autonomy` của `xt.yaml`, ≤ 1 200 ký tự theo dòng nguyên; in ở mọi nguồn SessionStart (SPEC: "mỗi SessionStart"). Khối đứng trước khối Phiên, cùng luật chỗ còn lại sau PROGRESS (D-896), nên ca xấu nhất của ADR-0125 vẫn bỏ cả khối.
  - SC-08 không thấy được ngữ cảnh của mô hình. Nó kiểm điều kiện để khối được nạp lại: hồ sơ có `core_rules` và settings có mục SessionStart gọi `session-start.sh` với matcher phủ `resume` và `compact` (vắng, rỗng, `*` hoặc regex khớp trọn). Thiếu là `WARN`, người sửa `A` theo SPEC. Ở `--hook`, lượt đã in khối thì SC-08 ghi "đã nạp lại sau compact/resume".
- **Cập nhật 2026-12-19 (T-5759), ghi điều đã làm, không đổi quyết định trên:**
  - Nhánh chống dừng sớm (SPEC §2.5) chỉ chạy khi vòng **không bật**. Vòng đang bật đã bị chặn dừng mỗi lượt còn việc và cố ý không xét `stop_hook_active` (D-677: trong vòng một phiên gần như mọi lượt Stop do hook kích). Áp "`stop_hook_active` true → cho dừng" và trần 3 lần vào vòng đang bật sẽ phá chế độ một phiên, nên không áp.
  - Vòng kết thúc `stopped` (`loop stop`) được tính như `defer`/`block`: dừng có chủ đích và có lý do ghi lại. Lượt Stop của phiên khác phiên đã gắn vẫn bỏ qua (`_stop_skip`, T-2522).
  - "Có `loop record` mới xen giữa" đo bằng số dòng `runs.jsonl`. Bộ đếm `stop_nudge` ở state, ghi bằng `update_state` trong tiến trình `xt.py loop hook-stop`. Defer dùng `_defer_apply` như `loop defer`; bị từ chối (task đang lỗi lặp) thì vẫn cho dừng.

## Xác nhận

Test `tests/test_session_check.py` dùng hồ sơ mẫu và bảng bậc thật của khung, payload giả: phủ dòng và nhánh 100 % mô-đun, gồm SC-S01, SC-S02, SC-S03 và SC-S07. Chưa xác minh bằng phiên thật: SessionStart có `effort`, `permission_mode`, `model`, `session_title` hay không, tên biến môi trường effort và `CLAUDE_CODE_REMOTE` (SPEC §5; đo ở T-5285).
