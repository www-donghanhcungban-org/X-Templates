# SPEC-l4-canary — Phát hành canary: bậc lên một phần, cổng SLO, kill switch

| Trường | Giá trị |
|---|---|
| ID tính năng | L4-CANARY (T-5253…T-5258) — D-715, D-739 |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, ADR-0008 — D-739) |
| Phiên bản | 1.11 (2026-12-23: `halt_failed` giữ `served_percent`, AUD-HAR-1060) — hợp đồng chốt trước task mã; quyết định kiến trúc ở [ADR-0136](../adr/0136-l4-canary-in-fence.md), spec này không chép lại |
| Nền | [SPEC-factory-deploy](SPEC-factory-deploy.md) (sổ, quyền, trình tự `deploy run`) · `xt_field.py` (số đo field) |
| Kế hoạch | [PLAN-l4-canary](../autopilot/PLAN-l4-canary-2026-12-03.md) T-5254…T-5258 |

## 1. User story
Là chủ dự án đặt mức L4, tôi muốn bản mới lên production một phần lưu lượng trước, máy tự đọc số đo thật rồi thăng cấp hoặc
quay lui, và có một nút dừng ai bấm cũng được, để lỗi lọt chỉ chạm một phần người dùng và không cần ai trực mà vẫn không
có quyền mới nào ngoài thăng cấp canary.

## 2. Giao ước

### 2.1 Khoá `xt.yaml` (phẳng; trống = canary tắt, `deploy run` chạy như SPEC-factory-deploy)
Mọi khoá dưới đây thuộc `HARD_GATED_KEYS` (ADR-0136 §2). Cổng SLO đọc chúng ở `xt.yaml` **đã commit trên nhánh chính**, không
đọc từ cây làm việc.

| Khoá | Nghĩa |
|---|---|
| `canary_envs` | Môi trường có canary, cách nhau khoảng trắng; mỗi tên phải nằm trong `deploy_envs`; `dev` không được khai (không cần) |
| `canary_percent` | Số nguyên 1–50: phần lưu lượng cho bản mới. Ngoài khoảng hoặc không phải số → exit 2 |
| `canary_window_minutes` | Số nguyên 1–1440: thời gian quan sát tối thiểu trước khi cổng SLO được quyết |
| `canary_slo_p95_ms` | Số dương: trần p95 (ms) của bản canary |
| `canary_slo_error_pct` | Số trong (0, 100]: trần tỉ lệ lỗi (%) của bản canary |
| `canary_slo_min_requests` | Số nguyên ≥ 1: số yêu cầu tối thiểu trong cửa sổ để số đo có nghĩa |
| `canary_shift_<env>` | Lệnh đặt phần lưu lượng cho bản mới; nhận `XT_CANARY_PERCENT`, `XT_DEPLOY_DIGEST`; exit 0 = đã đặt |
| `canary_metrics_<env>` | Lệnh in JSON số đo của **bản canary** trong cửa sổ (§2.4); trống → cổng rỗng (exit 2) |

Khung không biết bộ cân tải hay hệ giám sát nào: mọi thứ nằm trong lệnh của dự án (như §2.1 của SPEC-factory-deploy).
`canary_*` có `canary_envs` nhưng thiếu khoá bắt buộc nào → `deploy run` exit 2, nêu khoá.
`canary_envs` có giá trị mà tên sai (không khớp `[a-z][a-z0-9]{0,15}`, ngoài `deploy_envs`, là `dev`) hoặc có khoá `canary_*`
không thuộc bảng trên → `deploy run` exit 2 ở mọi mức và mọi môi trường, trước khi đụng đích (khoá thêm sau phải được khung
nhận ra trước khi có hiệu lực). Mọi khoá có tiền tố `canary_` được gác như `HARD_GATED_KEYS` (qua `HARD_GATED_PREFIXES`, gác theo tiền tố).
`canary_shift_<env>`/`canary_metrics_<env>` với `<env>` không thuộc `canary_envs` cũng exit 2 như vậy (S-819, AUD-HAR-803).

### 2.2 Lệnh
| Lệnh | Việc | Exit |
|---|---|---|
| `xt.py deploy run --env E` | Môi trường E thuộc `canary_envs`: chạy trình tự §2.3 thay cho bước 4–5 của SPEC-factory-deploy §2.3 | 0 `promoted` · 1 `rolled_back`/`halted`/hỏng · 2 từ chối trước khi chạy · 126 guard cấm |
| `xt.py deploy canary --env E [--json]` | Đọc số đo, quyết bước kế của canary đang chạy (`promote` hoặc `rollback` hoặc `wait`); chỉ ghi sổ khi quyết `promote`/`rollback` | 0 · 1 · 2 |
| `xt.py deploy halt --env E` | Kill switch (§2.5) | 0 `halted` · 1 `halt_failed` · 2 không có canary đang chạy (kể cả sau `halt_failed`) hoặc từ chối trước khi chạy · 3 khoá điều phối vẫn bận sau khi chờ tới `XT_DEPLOY_TIMEOUT` giây (lệnh deploy khác, ở env bất kỳ, đang giữ khoá; chạy lại `deploy halt`) · 126 lệnh adapter bị guard cấm |
| `xt.py deploy status [--env E] [--json]` | Thêm trạng thái canary vào sổ; chỉ đọc | 0 · 2 sổ hỏng |
| `xt.py deploy rollback --env E` | Đang `canary` hoặc `halt_failed`: lùi theo đường canary về bản cũ (§2.6), không về `previous` | 0 · 1 · 2 |

`deploy canary --json` in một object (D-750): `env`; `decision` ∈ {`wait`, `hold`, `promote`, `rollback`}; `state` ∈
{`canary`, `promoted`, `rolled_back`, `rollback_failed`}; `reason` (một giá trị của §2.4 hoặc `null`); `metrics` (`{"requests",
"errors", "p95_ms"}` đã kiểm, `null` khi không đọc hoặc không đọc được); `receipt` (biên nhận của lần thăng cấp/quay lui
theo SPEC-factory-deploy, `null` khi `wait`/`hold`). Exit 0 khi `wait`/`hold`/`promoted`, 1 khi `rolled_back`/`rollback_failed`.
`hold` (dưới L4, số đo đạt) in lời nhắc: không có lệnh thăng cấp riêng — nâng `merge_autonomy` lên L4 rồi gọi lại
`deploy canary` trước `2 × canary_window_minutes`; quá hạn thì lần gọi sau quay lui `expired` (§2.7).

### 2.3 Trình tự canary của `deploy run`
1. Bước 1–3 của SPEC-factory-deploy §2.3 (ứng viên, quyền, guard) giữ nguyên, kể cả điều kiện HEAD nằm trong nhánh chính
   của remote; thêm: `canary_*` đọc từ nhánh chính (§2.1). Lệnh `canary_shift_E` và `canary_metrics_E` qua `guard-check`.
2. Chạy `deploy_E`, `smoke_E`, `digest_E` như SPEC-factory-deploy bước 4–5, nhưng ở trạng thái **một phần**: bản mới phục
   vụ 0% cho tới khi smoke và digest đạt. Hỏng → bước quay lui của SPEC-factory-deploy §2.3 bước 6.
3. Kiểm lại quyền, rồi ghi **ý định** vào sổ trước khi đẩy lưu lượng (AUD-HAR-1019): biên nhận cài, `state: canary`,
   `current` = `null` + `unknown: true`, `previous` = bản cũ; không ghi được thì không chạy `canary_shift_E`, quay lui.
   Chạy `canary_shift_E` với `XT_CANARY_PERCENT` = `canary_percent`. Exit ≠ 0 → quay lui; lùi hỏng thì canary giữ mở. Đạt →
   thay ý định bằng `state: canary`, `started`, `percent`, `window_minutes`, `current` = bản cũ. Tiến trình chết giữa chừng:
   `deploy run`/`deploy canary` exit 2; gỡ bằng `deploy rollback` hoặc `deploy halt`, cả hai theo đường canary.
4. **Chưa thăng cấp:** `deploy run` kết thúc ở `canary` (exit 0 chỉ khi đã vào canary; chưa phải "đã phát hành"). Bản cũ
   vẫn là `current`; `canary` là bản mới đang chạy một phần. Thăng cấp chỉ qua `deploy canary` (§2.4) khi cửa sổ đã đủ.
5. Một môi trường tối đa **một** canary đang chạy; `deploy run` thứ hai khi đang `canary` hoặc `halt_failed` → exit 2, kể cả
   khi env đã bỏ khỏi `canary_envs` (sau `halt_failed` bản mới có thể còn nhận lưu lượng: gỡ bằng `deploy rollback` trước; D-898).
6. **Giao ước adapter (D-749):** ở đường canary — bước 2 của `deploy run`, `deploy canary`, `deploy halt` và `deploy rollback` khi
   đang `canary` hoặc `halt_failed` — `deploy_E`/`smoke_E`/`digest_E`/`rollback_E` nhận thêm `XT_DEPLOY_MODE=canary` và `XT_CANARY_PERCENT` (phần
   lưu lượng của bản mới: `canary_percent`, 100 sau khi `canary_shift_E` 100% đạt); `deploy run` theo đường thường không bao giờ nhận hai biến này. Nghĩa: `deploy_E` cài bản mới **cạnh**
   bản cũ với 0% lưu lượng chung; `smoke_E`/`digest_E` kiểm bản mới (sau thăng cấp: bản phục vụ trọn); `rollback_E` đưa phần
   của bản mới về 0 và để bản cũ phục vụ trọn. Sau khi `rollback_E` exit 0, `smoke_E`/`digest_E` chạy **không kèm** hai biến
   này, như đường thường: chúng kiểm bản phục vụ trọn (bản cũ), và khung đòi digest đó bằng bản quay về (AUD-HAR-809). Đường thường không có hai biến này; khung lọc chúng khỏi môi trường thừa kế
   và `deploy_env_pass` không được khai tên `XT_CANARY_*`. Lần triển khai đầu (chưa có `current`) không qua canary (D-747).

### 2.4 Cổng SLO (`deploy canary`)
- **Số đọc:** `canary_metrics_E` in một JSON `{"digest", "requests", "errors", "p95_ms", "window": {"from", "to"}}`, cùng
  hình dạng với số đo field của `xt_field.py`. Khung kiểm `digest` = bản canary, `window` nằm trong cửa sổ canary và phủ
  trọn `canary_window_minutes`, `requests` ≥ `canary_slo_min_requests`.
- **Quyết định (theo thứ tự, điều đầu đúng thì dừng):**
  1. Chưa đủ `canary_window_minutes` kể từ `started` → `wait` (không ghi sổ).
  2. Lệnh hỏng, quá `XT_DEPLOY_TIMEOUT`, JSON sai hình, `digest` khác, cửa sổ không phủ đủ, hoặc `requests` quá ít →
     `unknown` → **`rollback`** (không đọc được số = không thăng cấp, ADR-0136 §3).
  3. `p95_ms` > `canary_slo_p95_ms` hoặc `errors/requests*100` > `canary_slo_error_pct` → `rollback`.
  4. Còn lại → `promote`: chạy `canary_shift_E` với 100%, rồi `smoke_E` và `digest_E`; đạt → `promoted`, `current` = bản mới,
     `previous` = bản cũ; không đạt → `rollback`.
- **Quá hạn:** canary ở `canary` quá `2 × canary_window_minutes` mà chưa ai gọi `deploy canary` → lần gọi sau coi là
  `unknown` → `rollback`. Máy không tự gọi; việc gọi định kỳ thuộc pipeline/steward của dự án.
- **Rollback:** chạy `rollback_E`, `smoke_E`, `digest_E` như SPEC-factory-deploy bước 6; ghi `state: rolled_back` kèm
  `reason` ∈ {`slo_p95`, `slo_error`, `unknown_metrics`, `shift_failed`, `smoke_failed`, `expired`}; `manual` khi
  `deploy rollback` lùi canary (§2.6).
- Ngưỡng không đổi trong lúc canary chạy: `deploy canary` đọc lại `xt.yaml` ở nhánh chính; giá trị khác lúc `started` →
  `unknown` → `rollback` (đổi ngưỡng giữa chừng không cứu được bản đang đỏ).

### 2.5 Kill switch (`deploy halt`)
- Chạy được bởi người và agent, **không** cần `grant-check` hay HEAD ở nhánh chính; guard luôn cho chạy (nhóm "chỉ giảm
  rủi ro", ADR-0136 §4). Không nhận tham số nào ngoài `--env`.
- Việc làm: đang `canary` → đặt phần lưu lượng về 0 bằng `rollback_E` (không dùng `canary_shift_E`, không phụ thuộc cấu
  hình canary), ghi `state: halted`, `by` (`human|agent` theo `XT_ACTOR` hoặc phiên). Sau `halted`: môi trường không nhận
  canary mới cho tới khi `deploy run` kế tiếp có HEAD ở nhánh chính; `halted` được tính là một lần can thiệp.
- `halt` hỏng (rollback không đạt) → `state: halt_failed`, `current` = `null` + `unknown: true`, exit 1 → `loop block`.
- Không đang `canary` → exit 2, không làm gì (không lùi bản `current` đang phục vụ).
- Khoá điều phối dùng chung mọi env: đang bị giữ thì halt chờ tối đa `XT_DEPLOY_TIMEOUT` giây rồi đọc lại sổ dưới khoá
  (§4 Song song); hết trần → exit 3 (§2.2), không làm gì. Cấu hình adapter đọc trước khoá phải trùng `xt.yaml` ở nhánh
  mặc định của origin (như `deploy rollback`, AUD-HAR-757).
- **Giới hạn (D-898):** halt chỉ chạy trên checkout chính (không phải linked worktree) có artifact của lần deploy đã lưu ở
  `.git/xt-preview/<env>/artifacts`; máy hoặc runner khác không có bản lưu → exit 2, phải dừng canary bằng tay ở đích.
  `by` chỉ là lớp chặn khai nhầm, không phải bằng chứng ai bấm: agent gỡ được dấu phiên (vd `env -u CLAUDECODE …`, guard
  không chặn) thì sổ ghi `human`. `deploy rollback` lùi canary ghi `by: null` (không ghi người bấm).

### 2.6 Sổ triển khai (mở rộng schema 1, không đổi trường cũ)
- `envs.<E>.canary`: `null` hoặc `{"state": "canary"|"promoted"|"rolled_back"|"halted"|"halt_failed", "subject": {…}, "percent",
  "window_minutes", "started", "decided", "reason", "by", "thresholds": {"p95_ms", "error_pct", "min_requests"}}`.
- `thresholds` chụp lúc `started` (§2.4 so lại). `events` thêm `kind: "canary"` cho mỗi chuyển trạng thái; vẫn giữ 50 sự
  kiện mới nhất, `canary` đang chạy không bao giờ bị cắt.
- Không ghi đầu ra lệnh hay số đo thô, chỉ ghi `requests`, `errors`, `p95_ms` đã kiểm và quyết định.
- Số đo chỉ nằm ở sự kiện `kind: "canary"` (nối thêm, không sửa); object `canary` giữ chín trường trên cộng đúng một trường tuỳ chọn `served_percent` (bên dưới), không thêm trường số đo (D-742).
  `percent` trong object là 1…50 khi `canary`, và 100 khi `promoted`.
- Trường tùy chọn `served_percent` (số nguyên đúng 100; vắng = hành vi cũ; chỉ hợp lệ khi `state` là `canary` hoặc `halt_failed`): ghi vào sổ ngay
  sau khi `canary_shift_E` 100% trả 0 ở thăng cấp, trước smoke, bằng một lần ghi sổ nguyên tử, nên thăng cấp bị ngắt vẫn để lại
  dấu. `percent` vẫn là phần cấu hình; `rollback_E` nhận `XT_CANARY_PERCENT` = `served_percent` khi có, nếu không thì `percent`.
  Shift 100% hỏng thì không ghi (giữ `canary_percent`). Khi canary sang `promoted`/`rolled_back`/`halted` khoá bị bỏ, ở cả object lẫn
  sự kiện `kind: canary`; halt hỏng thì giữ khoá vì đích vẫn phục vụ 100%, để `deploy rollback` sau đó gửi đúng phần. Sổ có
  khoá ở trạng thái khác hai trạng thái trên bị từ chối. AUD-HAR-811, AUD-HAR-875, AUD-HAR-876, AUD-HAR-879.
- `deploy rollback --env E` vẫn chạy khi `canary.state` là `canary`: ghi `canary.state` = `rolled_back` kèm `reason` trong cùng bản ghi sổ
  với lần quay lui, để S-810 không chặn nhầm các lần `deploy run` sau (D-743). `deploy halt` vẫn là kill switch riêng (S-811).
  Bản quay về là `current` (bản cũ vẫn phục vụ phần lớn lưu lượng), không phải `previous`; khi lần lùi trước hỏng để
  `current` null thì là `previous` (dấu `unknown` đã ghi bản đó). Không cần `previous` có sẵn; lùi đạt thì `current` giữ bản
  cũ, `previous` giữ nguyên (null nếu nó trùng bản quay về), `reason` = `manual`; lùi hỏng giữ canary mở để gọi lại (D-748).

### 2.7 Quan hệ với mức tự chủ (ADR-0136 §5)
- Canary tự thăng cấp chỉ chạy khi mức hiệu lực là L4. `deploy canary` ở mức hiệu lực < L4: lệnh vẫn đọc số và ghi quyết định
  `rollback` nếu đỏ, nhưng **không** tự `promote` (in "cần người thăng cấp") — hạ mức không làm mất khả năng lùi.
- `deploy run --env E` ở mức hiệu lực < L4 mà `canary_envs` có `E`: exit 2 trước mọi tác động lên đích (không lệnh nào chạy, sổ không đổi),
  lời nhắc bỏ `canary_envs` hoặc nâng `merge_autonomy` lên L4 — không lặng lẽ lên thẳng 100% (D-741). `deploy rollback` không bị chặn.
- **Dưới L4 mà khai `canary_envs` (AUD-HAR-762; hành vi của mã, không phải đường cũ):** "dưới L4" gồm L0–L3, thiếu khoá
  `merge_autonomy` (mã dùng L1) và giá trị không hợp lệ (mã dùng L1). Env thuộc `canary_envs` → exit 2 như trên (S-817,
  `test_below_l4_a_declared_canary_env_refuses_before_touching_the_target`: L3, L0, giá trị sai). Env **không** thuộc
  `canary_envs` vẫn đi đường cũ ở mọi mức (S-816, `test_env_outside_canary_envs_keeps_the_old_path`); `canary_envs` sai
  hay khoá `canary_*` lạ → exit 2 ở mọi mức (§2.1). Không có đường nào lên thẳng 100% cho env đã khai canary.
- **PR đổi khoá `canary_*` (AUD-HAR-765):** mọi khoá `canary_*` thuộc `HARD_GATED_KEYS`/`HARD_GATED_PREFIXES` nên PR đổi chúng
  là ngoại lệ cứng thuộc `UNWAIVABLE`: `merge_hard_exceptions: auto` **không** miễn, verdict `human` ở L3 và L4 (khoá tự
  miễn cho chính PR đổi nó thì chốt vô nghĩa). Dòng "vẫn tự merge" ở ADR-0136 §Hệ quả là sai so với mã; điều đúng là điều
  này. Chứng minh: `test_canary_key_pr_needs_a_human_even_with_hard_auto_at_l4` (PR đổi `canary_percent` 10→20),
  `test_hard_keys_and_grants_against_target_tip` (mọi khoá cứng và tiền tố `canary_`).
- Khối `autonomy` của `xt_flow` đọc `halted`, `rolled_back` và lỗi lọt từ sổ để tính mức hiệu lực (T-5258); spec này chỉ
  định nghĩa dữ liệu, không định nghĩa cách hạ mức.

## 3. Tiêu chí chấp nhận

### S-801 Canary lên được, chưa thăng cấp
- Given `canary_envs: prod`, đủ khoá `canary_*`, mọi điều kiện quyền của SPEC-factory-deploy, `smoke`/`digest` đạt, `canary_shift_prod` exit 0
- When `deploy run --env prod` · Then exit 0; `canary.state` = `canary`, `percent` = `canary_percent`; `current` vẫn là bản cũ

### S-802 Số đo đạt thì thăng cấp
- Given S-801 xong, mức hiệu lực L4, đủ cửa sổ, `canary_metrics` đạt mọi ngưỡng
- When `deploy canary --env prod` · Then `promoted`; `current` = bản mới, `previous` = bản cũ; `canary_shift` gọi với 100

### S-803 Quá ngưỡng thì quay lui
- Given như S-802 nhưng `p95_ms` > `canary_slo_p95_ms` · When `deploy canary` · Then `rolled_back`, `reason` = `slo_p95`, `current` vẫn là bản cũ
- And Given `errors/requests` > `canary_slo_error_pct` · Then `reason` = `slo_error`

### S-804 `unknown` không thăng cấp (Scenario Outline)
- Given đủ cửa sổ, `canary_metrics` `<lỗi>` · When `deploy canary` · Then `rolled_back`, `reason` = `unknown_metrics`
- Examples: lệnh exit ≠ 0 · quá `XT_DEPLOY_TIMEOUT` · JSON sai hình · `digest` khác bản canary · `window` không phủ đủ · `requests` < `canary_slo_min_requests`

### S-805 Chưa đủ cửa sổ
- Given canary chạy chưa đủ `canary_window_minutes` · When `deploy canary` · Then `wait`, sổ không đổi, exit 0

### S-806 Quá hạn
- Given canary chạy quá `2 × canary_window_minutes` mà chưa có quyết định · When `deploy canary` · Then `rollback`, `reason` = `expired`

### S-807 Ngưỡng đổi giữa chừng
- Given canary đang chạy; `xt.yaml` ở nhánh chính đổi `canary_slo_p95_ms` sau `started` · When `deploy canary` · Then `rolled_back`, `reason` = `unknown_metrics`

### S-808 Ngưỡng đọc từ nhánh chính
- Given nhánh chưa merge nới `canary_slo_p95_ms` trong cây làm việc · When `deploy run`/`deploy canary` · Then dùng giá trị ở nhánh chính; không dùng giá trị trong cây làm việc

### S-809 Thiếu khoá hoặc khoá sai
- Given `canary_envs` có giá trị nhưng thiếu khoá bắt buộc, `canary_percent` = 0 hoặc 51, hoặc `canary_metrics_prod` trống · When `deploy run --env prod` · Then exit 2 nêu khoá, không lệnh nào chạy

### S-810 Một canary mỗi môi trường
- Given đang `canary` · When `deploy run --env prod` lần hai · Then exit 2
- And Given `halt_failed` (kể cả khi `prod` đã bỏ khỏi `canary_envs`) · Then exit 2, lời nhắc `deploy rollback`, không lệnh nào chạy (D-898)

### S-811 Kill switch
- Given đang `canary` · When `deploy halt --env prod` (người hoặc agent, không có `grant`) · Then `halted`, `rollback_prod` đã chạy, `canary_shift` không gọi, `current` là bản cũ
- And Given không có canary · Then exit 2, `current` không đổi

### S-812 Kill switch hỏng
- Given đang `canary`, `rollback_prod` exit 1 · When `deploy halt` · Then `halt_failed`, `current` = `null` kèm `unknown: true`, exit 1

### S-813 Guard
- Given `canary_shift_prod` hoặc `canary_metrics_prod` chứa lệnh nhóm máy chặn · When `deploy run` · Then exit 126 trước khi chạy gì
- And When Write/Edit/Bash ghi tay `envs.prod.canary` trong `docs/ops/DEPLOYS.json` · Then guard chặn
- And `deploy halt` không bị guard chặn ở mọi chế độ quyền

### S-814 Hạ mức không mất khả năng lùi
- Given mức hiệu lực < L4, canary đang chạy với số đo đỏ · When `deploy canary` · Then `rolled_back`
- And Given số đo xanh · Then không `promote`, in "cần người thăng cấp"

### S-815 Quyền production giữ nguyên
- Given không có `grant` cho `prod`, hoặc HEAD chưa nằm trong nhánh chính của remote · When `deploy run --env prod` với `canary_envs: prod` · Then exit 2 như SPEC-factory-deploy S-108; không có đường canary nào bỏ qua điều kiện đó

### S-816 Môi trường không khai canary
- Given `canary_envs` trống (vắng, `~`, `null`, `[]`) và không có khoá `canary_*` nào khác · When `deploy run` · Then hành vi y hệt SPEC-factory-deploy (không `canary_*` nào được đọc)

### S-819 Khai canary nhưng `canary_envs` trống
- Given `canary_envs` trống nhưng có khoá `canary_*` khác (kể cả tên sai như `canary_env`, `canary-envs`, hay `canary_shift_<env>` của env ngoài `canary_envs`) · When `deploy run` ở bất kỳ env · Then exit 2 trước mọi tác động lên đích, lời nhắc xoá mọi khoá `canary_*` để tắt canary hoặc sửa `canary_envs` (D-746)

### S-817 Dưới L4 mà đã khai canary
- Given mức hiệu lực < L4 và `canary_envs: prod` · When `deploy run --env prod` · Then exit 2, không lệnh nào chạy, sổ không đổi, lời nhắc nêu hai cách gỡ

### S-818 Rollback khi đang canary
- Given `canary.state` = `canary` · When `deploy rollback --env prod` · Then rollback chạy, `canary.state` = `rolled_back` kèm `reason`, và `deploy run --env prod` kế tiếp không bị S-810 chặn
- And Given A lên bằng đường cũ (`previous` null) rồi canary B · Then rollback exit 0, phục vụ A (R1b)
- And Given Z → A → canary B · Then rollback phục vụ A, không phải Z; `previous` vẫn là Z (R2)

## 4. Ca biên
| Nhóm | Ca | Hành vi | Scenario |
|---|---|---|---|
| Rỗng/null | `canary_metrics` in `{}` hoặc rỗng | `unknown` → quay lui | S-804 |
| Rỗng/null | `requests` = 0 | `unknown` (không chia cho 0) | S-804 |
| Cực đại | `canary_percent` = 50 | Cho phép; 51 → exit 2 | S-809 |
| Cực đại | `canary_window_minutes` = 1440 | Cho phép; quá hạn tính theo 2880 phút | S-806 |
| Trùng lặp | `deploy canary` gọi hai lần sau khi đã `promoted` | Lần hai exit 2 "không có canary đang chạy" | S-811 |
| Song song | `deploy halt` lúc `deploy canary` (hay lệnh deploy bất kỳ) đang chạy | Khoá điều phối chung; bên giữ khoá trước quyết, `deploy halt` chờ tối đa `XT_DEPLOY_TIMEOUT` rồi đọc lại sổ; hết trần exit 3 | S-811 |
| Mất mạng | Không đọc được nhánh chính của remote | Production exit 2 (như SPEC-factory-deploy) | S-815 |
| Thời gian | `started`, `decided`, `window` | UTC ISO 8601; so cửa sổ theo giờ máy chạy lệnh, số đo ngoài khoảng bị loại | S-804 |
| Quyền | Agent tự đặt `canary_*` ở nhánh rồi tự thăng cấp | Khoá thuộc `HARD_GATED_KEYS`; cổng đọc nhánh chính, nên vô hiệu | S-808 |
| Tiền/đơn vị | `p95_ms` là mili giây, `errors` là số đếm | Đơn vị khác bị coi là JSON sai hình | S-804 |

## 5. Dữ liệu
Mở rộng `DEPLOYS.json` theo §2.6; `schema` giữ 1 (trường mới là tuỳ chọn, bản đọc cũ bỏ qua). `deploy status --json`
thêm `canary` cho từng môi trường.

## 6. Lỗi
| Khi nào | Exit | Thông điệp |
|---|---|---|
| Thiếu hoặc sai `canary_*`, đã có canary, không có canary để `halt`/`canary`, thiếu điều kiện production, sổ hỏng | 2 | một dòng, nêu khoá/điều kiện |
| Quay lui hoặc `halt` hỏng, canary quay lui | 1 | kết quả (`rolled_back`/`halt_failed`) và lý do |
| `deploy halt`: khoá điều phối vẫn bận sau trần chờ | 3 | "khoá điều phối đang bận" kèm số giây đã chờ |
| Guard cấm | 126 | mã luật của guard |

## 7. Phi chức năng
`deploy status` ≤ 300 ms. Mã trong `scripts/xt_deploy.py` (không vào `xt.py`, đang đúng trần dòng); chỉ stdlib. Lệnh của dự
án chạy theo cùng quy tắc môi trường và trần thời gian của SPEC-factory-deploy §2.1; số đo thô đi thẳng ra terminal khi dự án
cần, không lưu vào sổ.

## 8. Hành vi AI
Agent không tự đặt hay nới `canary_*`, không tự viết `envs.<E>.canary`, không tự nâng mức tự chủ. Agent bấm `deploy halt`
bất cứ lúc nào thấy canary đỏ mà cổng chưa quyết. `halt_failed` hoặc `rollback_failed` trên production là bế tắc thật:
`loop block`, không thử cách khác cho cùng hiệu ứng.

## 9. Đo lường
`deploy status --json`: số canary, tỉ lệ `promoted`/`rolled_back`/`halted`, thời gian `started` → `decided`; `xt_flow` khối
`autonomy` đọc số lần can thiệp (`halted`) và lỗi lọt (T-5258).

## 10. Câu hỏi mở
- [x] L4 có nới quyền merge không? — D-739: không; chỉ thăng cấp canary tự động (ADR-0136).
- [x] `unknown` xử ra sao? — D-739: không thăng cấp, quay lui.
- [x] Ngưỡng đọc ở đâu? — D-739: `xt.yaml` đã commit trên nhánh chính; đổi giữa chừng → quay lui.
- [x] Ai gọi cổng SLO theo chu kỳ? — D-739: pipeline/steward của dự án (`deploy canary`); khung không tự chạy nền. Quá `2 × cửa sổ` thì lần gọi sau quay lui.
- [ ] Số đo theo từng vùng/tenant thay cho số gộp — [không chặn] — sau pilot; cần dự án thật.
- [ ] Canary nhiều bậc (5% → 25% → 100%) — [không chặn] — một bậc đủ cho L4 đầu; thêm bậc cần ADR.

## 11. DoR / DoD
- DoR: spec này Approved; ADR-0136 đã merge; SPEC-factory-deploy và `xt_deploy.py` ở `main`.
- DoD: S-801…S-819 có test xanh (`tests/test_deploy_canary.py`); ca guard S-813 và S-814 vào `autonomy-bench`; mẫu `xt.yaml`,
  `harness-files.md`, `stop-points-and-escalation.md` (hàng L4), CHANGELOG cập nhật; không đổi nghĩa `release-check` hay
  exit code của `deploy` với dự án chưa khai `canary_envs`.

## Thay đổi
| Phiên bản | Ngày | Gì | Duyệt |
|---|---|---|---|
| 1 | 2026-12-05 | tạo theo ADR-0136: khoá `canary_*`, trình tự, cổng SLO, kill switch, sổ, S-801…S-816 | D-739 |
| 1.1 | 2026-12-06 | dưới L4 mà khai `canary_envs` → exit 2 (S-817); số đo chỉ ở sự kiện, `percent` 100 khi `promoted`; rollback khi đang canary ghi `rolled_back` (S-818) | D-741, D-742, D-743 |
| 1.2 | 2026-12-06 | làm rõ §2.1: `canary_envs` sai hoặc khoá `canary_*` lạ → exit 2 ở mọi mức; gác theo tiền tố (rà #1079, AUD-HAR-758, AUD-HAR-754) | D-744 |
| 1.3 | 2026-12-06 | `canary_envs` trống mà có khoá `canary_*` khác → exit 2 (S-819), S-816 hẹp lại cho dự án không có khoá canary nào (rà #1082 🟠-1) | D-746 |
| 1.4 | 2026-12-06 | rollback khi đang canary lùi về `current`, không cần `previous`, `reason` `manual` (S-818, R1b/R2); giao ước `XT_DEPLOY_MODE`/`XT_CANARY_PERCENT` (§2.3 bước 6); khoá `canary_*_<env>` ngoài `canary_envs` → exit 2; đầu ra JSON `deploy canary` và lời nhắc `hold` (§2.2) — rà #1084; sau `rollback_E` đạt, smoke/digest không kèm biến canary (rà #1091, AUD-HAR-809) | D-748, D-749, D-750 |
| 1.5 | 2026-12-07 | §2.7 nói rõ dưới L4 mà khai `canary_envs` (exit 2 ở env khai, đường cũ ở env không khai) và PR đổi khoá `canary_*` luôn `human` dù `merge_hard_exceptions: auto` (T-5301; AUD-HAR-762, AUD-HAR-765) | D-741, ADR-0138 |
| 1.6 | 2026-12-07 | `served_percent` tùy chọn ở sổ canary: `rollback_E` sau thăng cấp 100% nhận 100 (§2.6; AUD-HAR-811, T-5325) | D-741 (chỉ duyệt khung rollback; `served_percent` được duyệt từ 1.7) |
| 1.7 | 2026-12-07 | `served_percent` là số nguyên 100, chỉ khi đang `canary`, ghi ngay sau shift 100% đạt (trước smoke) và bỏ ở `promoted`/`rolled_back`; `deploy.exit_code` null chỉ khi `result` là `rolled_back`/`rollback_failed`; câu "đúng chín trường" sửa theo trường tuỳ chọn (§2.6; rà #1110, AUD-HAR-875…879, T-5329) | D-773 |
| 1.8 | 2026-12-18 | bảng §2.2: `deploy halt` thoát 1 khi `halt_failed`, 126 khi lệnh adapter bị guard cấm; `deploy rollback` sau `halt_failed` lùi theo đường canary như khi đang `canary` để bản mới không còn nhận lưu lượng (T-5750) | D-892 |
| 1.9 | 2026-12-19 | `deploy run` sau `halt_failed` → exit 2 (S-810, kể cả khi env đã bỏ canary), đường thường không nhận biến canary; `deploy halt` chờ khoá điều phối tới `XT_DEPLOY_TIMEOUT` rồi đọc lại sổ, hết trần exit 3; halt so cấu hình đã đọc với nhánh mặc định; giới hạn artifact/checkout và `by` ở §2.5; `deploy rollback` lùi canary ghi `by: null`; §2.3 bước 6 thêm `halt_failed` (rà độc lập lô A) | D-898 |
| 1.10 | 2026-12-22 | §2.3 bước 3: ghi ý định canary và biên nhận cài vào sổ trước `canary_shift_E`; không ghi được thì không đẩy lưu lượng; crash sau shift thì `rollback`/`halt` đi đường canary (T-5790, AUD-HAR-1019) | D-926 |
