# SPEC-slice-ledger — Sổ lát: một định danh nối yêu cầu tới sự cố, số đo đọc từ sổ

| Trường | Giá trị |
|---|---|
| ID tính năng | Mục 12 của đề xuất 2026-11-23 — `T-4008` (SPEC này), `T-4009` (ghi và đọc), `T-4010` (baseline) |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, ADR-0008; PLAN đã duyệt ở D-544) |
| Phiên bản | 1.11 (T-5510: định giá lượt của paired benchmark §2.13; 1.10, T-5506: sự kiện `progress` của tín hiệu tiến triển §2.12; 1.9, T-5509: KPI chi phí theo cửa sổ thời gian §2.11; 1.8, T-5508: thời điểm chạy `run_ts`, gán chi phí theo nhánh và cửa sổ thời gian, ngưỡng độ phủ của KPI §2.10; 1.7, T-5502: nhập usage từ transcript của host §2.9, bảng giá có lớp cache; 1.6, T-5229: §2.6 đã có mã; 1.5, T-5121: nguồn ghi `introduced_by` bằng `--introduced-by` §2.4; 1.4, T-5011: lịch sử xuất §2.7, kết cục lượt `cost` §2.3, mã `partial` §2.4 — schema duyệt ở D-698; 1.3, T-5010: độ phủ loại sự kiện mỗi lát §2.4, `loop record --cost` ghi cả lượt đỏ §2.3; 1.2, T-5228: lớp token cache §2.6; 1.1, T-5215: hợp đồng đo cohort §2.5) |
| Luật sẵn có (không chép lại) | `LOOP-ORCH-020` (chỉ tăng agent khi có số), sổ triển khai `docs/ops/DEPLOYS.json`, `xt_flow.report()` |
| Kế hoạch | [`PLAN-improve-2026-11-23.md`](../autopilot/PLAN-improve-2026-11-23.md) lát 1E |

## 1. User story
Là chủ dự án, tôi muốn biết một lát nghiệp vụ tốn bao nhiêu tiền, bao lâu từ yêu cầu tới production, PR có hay bị xung
đột không và có lỗi nào lọt sau merge không, để quyết tăng agent, đổi cách điều phối hay dừng một hướng **bằng số**, không
bằng cảm giác. Hôm nay `xt_flow.report()` trả `null` cho cả ba số `cost_usd_per_slice`, `ever_conflicted_pr_rate`,
`escaped_after_merge` vì không có nguồn.

## 2. Giao ước

### 2.1 Định danh lát
- `slice` = `<tên PLAN không đuôi>/<ID task đầu của lát>`, ví dụ `PLAN-improve-2026-11-23/T-4003`. Task đầu lấy theo thứ tự
  trong PLAN của tiêu đề lát (`### Lát …`); PLAN không chia lát thì mỗi task là một lát.
- Định danh không đổi khi tick, đổi tên lát hay thêm task sau; task thêm vào lát mang `slice` của lát đó.
- Yêu cầu gốc (`requirement`) là chuỗi tự do do PLAN khai (mục, issue, câu của chủ dự án) — sổ không diễn giải nó.

### 2.2 Nơi lưu
- **Mỗi lát một tệp** `.autopilot/slices/<slice với "/" thay bằng "__">.jsonl`, chỉ nối thêm, một sự kiện một dòng. Không
  có tệp chung nên hai lát song song không ghi đè nhau.
- Sổ là **trạng thái máy theo checkout**, như `.autopilot/runs.jsonl` (D-549): không theo git, nên không làm bẩn cây,
  không sinh nợ review và không đổi vân tay gói ký; guard chặn ghi tay; ghi không xuyên liên kết. Hệ quả: số đo chỉ phản
  ánh các lệnh đã chạy trên checkout đó — `coverage.slices` của báo cáo nói rõ. Sổ không ghi bí mật; giá trị đi qua
  `redact()`.

### 2.3 Sự kiện
Mỗi dòng: `{"schema": 1, "slice", "kind", "at" (UTC ISO 8601, độ lệch `+00:00` hoặc `Z`), "source" (lệnh sinh ra), "ref", "data"}`. Chỉ
ghi từ lệnh đã có — không thêm bước tay cho agent:

| `kind` | Lệnh ghi | `ref` | `data` bắt buộc |
|---|---|---|---|
| `requirement` | `loop init` (mỗi lát còn task mở của PLAN) | ID lát | `text` |
| `task_green` | `loop record` exit 0 | ID task | `head`, `cmd_sha256` |
| `pr` | `pr next` lần đầu thấy PR, rồi mỗi lần head, verdict hoặc `mergeable` đổi | số PR | `verdict`, `head`, `mergeable` |
| `review` | `pr reviewed` | số PR | `why` (lý do gọi: `required`, `immediate`, `suspect`), `confirmed`, `rejected` |
| `merged` | `pr next` thấy PR đã merge hoặc `merge-watch` xác nhận PR đã theo dõi ở đúng head theo [ADR-0212](../adr/0212-watch-slice.md) | số PR | `merge_sha` |
| `artefact` | receipt `deploy` | digest | `name` |
| `deployed` | receipt `deploy` thành công | môi trường | `digest`, `receipt` |
| `incident` | `incident check` | tệp post-mortem | `severity` (`sev1`…`sev4`), `introduced_by` (số PR hoặc `null`) |
| `cost` | `loop record --cost`, `pr reviewed --cost` | `cost_id` duy nhất | `usd` hoặc `tokens` + `price`; từ `loop record` thêm `outcome`, `exit_code` (T-5011); tuỳ chọn `partial` |
| `progress` | hook `post-tool-failure.sh` (tín hiệu bật), `subagent-stop.sh` (tóm tắt lần chạy) qua `xt_progress.py` (T-5506) | mã băm lần chạy (`:<số lời gọi>` với hook lỗi) | `hook`, `mode`, `role`, `calls`, `values`, `fired`, `thresholds` (§2.12) |

Cú pháp `--cost` (một chuỗi, khoá cách nhau dấu phẩy): `id=<cost_id>,usd=<số>` hoặc
`id=<cost_id>,in=<token vào>,out=<token ra>[,price_in=<USD/MTok>,price_out=<USD/MTok>,source=<nguồn giá>,as_of=<YYYY-MM-DD>]`.
Đối số sai (khoá lạ/lặp, số âm hay không hữu hạn, `usd` đi cùng token, ngày sai dạng) → mã thoát 2 trước khi chạy gì; thiếu
một phần giá vẫn ghi (số đo báo `unpriced`, không đoán giá). `loop record` ghi vào lát của task với mọi kết quả của Gate,
kể cả đỏ (T-5010: lượt đỏ vẫn tiêu token, §2.5; thử lại cùng `cost_id` tính một lần); `pr reviewed`
ghi vào lát của `--slice` (mặc định lát của task có bằng chứng mới nhất). Không có lát hay lỗi ghi → cảnh báo stderr, không chặn.
Kết cục lượt (T-5011, D-694): `loop record` ghi `outcome` = `green` (Gate chạy, exit 0), `red` (Gate chạy, exit khác 0),
`refused` (từ chối trước khi chạy Gate, không có bằng chứng mới — vd. phụ thuộc chưa xong, `XT_RECORD_TIMEOUT` sai) hoặc
`cancelled` (lượt bị ngắt, vd. Ctrl-C; ngắt vẫn lan ra) và `exit_code` (null khi `cancelled`). Khoá `partial=1` của `--cost`
ghi `partial: true`: số khai chỉ là một phần chi phí của lượt; `partial=0` hay bỏ khoá = đủ; giá trị khác → mã thoát 2.

### 2.4 Số đo (`xt_flow.report()` đọc từ sổ)
Mỗi số là giá trị **hoặc** `null` kèm mã lý do máy đọc trong `coverage.<số>`: `no_source` (chưa có lệnh nào ghi kind cần),
`no_events` (có nguồn, lát chưa có sự kiện), `window_open` (cửa sổ quan sát chưa đóng), `unpriced` (có token, thiếu giá),
`partial` (có giá trị nhưng gồm khoản chỉ đủ một phần, T-5011).
- **Độ phủ dữ liệu mỗi lát** (T-5010) ở `coverage.slices.per_slice` = `{<slice>: {present, missing, ratio}}`: loại sự kiện
  lát đã có và còn thiếu, đủ 9 loại theo thứ tự bảng §2.3. `ratio` = số loại **bắt buộc** đã có / 7 (làm tròn 4 chữ số);
  hai loại tuỳ chọn `review` và `incident` không vào mẫu số vì lát ổn có thể không có chúng (không có sự cố là tin tốt,
  D-694; tập loại tuỳ chọn ở `xt_flow.OPTIONAL_SLICE_KINDS`). Chỉ lát có ít nhất một dòng hợp lệ mới hiện.
- **`cost_usd_per_slice`** = tổng `usd` của các sự kiện `cost` trong lát, mỗi `cost_id` tính **một lần** (ghi lặp không
  đếm trùng). Sự kiện chỉ có `tokens` thì quy đổi bằng `price` = `{usd_per_mtok_in, usd_per_mtok_out, source, as_of}`;
  thiếu `source` hoặc `as_of` → cả số là `null` + `unpriced`, không đoán giá. Có khoản `partial` → giá trị vẫn báo kèm mã
  `partial` (tổng thấp hơn thật, T-5011). `coverage.slices.cost_turns` = `{total, by_outcome, partial}` đếm lượt (mỗi
  `cost_id` một lần) theo `outcome`; sự kiện không mang `outcome` (`pr reviewed`, dòng trước T-5011) đếm là `unrecorded`.
- **Lead time** = `deployed` production đầu tiên − `requirement`, theo đồng hồ. Thời gian các task chạy song song **không
  cộng** thành lead time; tổng thời gian máy (nếu cần) là số riêng.
- **`ever_conflicted_pr_rate`** = số PR của các lát từng có sự kiện `pr` với `mergeable` = `CONFLICTING` / số PR có ít
  nhất một sự kiện `pr`. Không PR nào → `null` + `no_events`.
- **`escaped_after_merge`** = số `incident` có `introduced_by` trỏ PR của lát, trong **14 ngày** sau `merged`, nhóm theo
  `severity`. Còn PR chưa đủ 14 ngày → giá trị phần đã đóng kèm `window_open` cho phần còn mở; chưa PR nào đóng cửa sổ →
  `null` + `window_open`. Nguồn PR gây lỗi (T-5121, D-700): `incident check --introduced-by <số PR>` ghi `introduced_by`
  (chuỗi số, cùng dạng `ref` của `merged`); không khai → `null`, không suy từ văn bản post-mortem (D-665, AUD-HAR-624:
  mẫu POST-MORTEM không có trường PR gây lỗi). Mỗi post-mortem một sự kiện: khai PR sau lần ghi đầu chỉ được cảnh báo.
- **Gán lát** (D-665, AUD-HAR-625, AUD-HAR-626): `pr next` theo lát đã có sự kiện của PR, không thì lát của task có bằng
  chứng mới nhất; `deploy` theo lát có `merged` trùng HEAD, không thì như trên; `incident` theo lát của bằng chứng mới
  nhất. Ngoài vòng autopilot không có lát nên không ghi: lead time và sự cố ghi sau khi vòng tắt bị thiếu. `pr next
  --pr-json` cũng ghi sổ.

### 2.5 Hợp đồng đo theo cohort (T-5215, cho T-5010)
Bổ sung cho §2.4 khi đo baseline hoặc so cohort; không đổi cách ghi sổ ở §2.3.
- **Đơn vị đo** là *task nghiệm thu* (task có Gate máy đã đóng khi `loop record` exit 0), không phải lát; số của lát là tổng
  các task nghiệm thu của nó. Cohort là danh sách task nghiệm thu khai trước khi chạy.
- **Chi phí cohort** gồm mọi lượt tiêu token để đạt task: lượt đỏ, lượt bị huỷ, retry và lượt review (kể cả review sau khi
  đổi base). Lượt không tới được kết quả vẫn tính; bỏ chúng làm số đẹp giả.
- **`cost_id` chống đếm trùng khi phát lại**: một `cost_id` tính một lần dù sự kiện bị phát lại, dù đọc từ sổ lát hay từ
  transcript; hai nguồn trùng `cost_id` thì lấy một.
- **Thiếu cost một lượt**: tổng đầy đủ của cohort là `null`, kèm độ phủ `coverage.cost_cohort` = `{turns_total, turns_costed}`;
  số đã biết ghi riêng là `partial_usd`, không gọi là tổng.
- **`actual` và `estimated` là hai tổng riêng** (số đo thật so với ước tính trước khi chạy); không cộng nhau, và không cộng
  hai khoản khác tiền tệ hay khác đơn vị (USD với token) — khác đơn vị thì giữ hai khoản, không quy đổi ngầm.
- **Phạm vi main/subagent** ghi trên từng sự kiện `cost` (`scope`: `main` hoặc `subagent`); chi phí của subagent đã gộp trong
  lượt gọi của phiên chính thì chỉ tính ở một phạm vi, không cộng hai lần.
- **Episode `ci-triage`** (xử lý CI đỏ ngoài task) là một khoản riêng `ci_triage`; không cộng chồng vào cost của task nghiệm
  thu mà episode đó chạm tới.

### 2.6 Lớp token cache (T-5228, cho T-5229)
Bổ sung cho §2.3 và §2.4; sự kiện `cost` cũ vẫn hợp lệ. Hợp đồng ghi và đọc; T-5229 đã triển khai (`xt_slice.parse_cost`, `xt_slice.normalize_usage`, `xt_flow.cache_hit_rate`). Khoá `--cost` thêm `provider`, `plan`, `price_cr`, `price_cw5`, `price_cw1h`, `price_rs`; số đo mới `cache_tokens`, `cache_hit_rate`.
- **Bốn lớp loại trừ nhau** trong `data` của `cost`, mỗi lớp đếm token một lần: `cache_read` (đọc cache), `cache_write_5m`
  (ghi cache 5 phút), `cache_write_1h` (ghi cache 1 giờ), `reasoning`; cùng `in` (token vào thường) và `out` (token ra) ở §2.3.
  Sổ lưu đúng các số **đã chuẩn hoá** ở bảng dưới, không lưu số thô của nhà cung cấp. Khoá `--cost` mới: `cr`, `cw5`, `cw1h`,
  `rs` (cùng quy tắc đối số của §2.3: lạ/lặp, âm, không hữu hạn → mã thoát 2). Sự kiện nhận `provider` để chọn dòng của bảng.
- **Bảng chuẩn hoá** (trường nào đã gồm trường nào). Nguồn: tra bằng `curl` tới trang tài liệu của nhà cung cấp ngày 2026-12-02
  (`developers.openai.com/api/docs/guides/prompt-caching`, `…/guides/reasoning`;
  `platform.claude.com/docs/en/build-with-claude/prompt-caching`):

| Nhà cung cấp | Trường thô | Đã gồm | Chuẩn hoá về lớp loại trừ |
|---|---|---|---|
| Anthropic | `input_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens` (`cache_creation.ephemeral_5m_input_tokens`, `…_1h_…`) | token vào **không** gồm cache; tổng vào = ba trường cộng lại | `in` = `input_tokens`; `cr` = `cache_read_input_tokens`; `cw5`/`cw1h` = hai trường `ephemeral_*` |
| OpenAI | `input_tokens`, `input_tokens_details.cached_tokens`, `input_tokens_details.cache_write_tokens_details` (`ttl_30m_tokens`, `ttl_12h_tokens`), `output_tokens`, `output_tokens_details.reasoning_tokens` | `input_tokens` **gồm** đọc và ghi cache (token thường = vào − đọc − ghi); `cached_tokens` không gồm token tính như ghi; `output_tokens` **gồm** reasoning | `in` = vào − `cached_tokens` − tổng ghi; `cr` = `cached_tokens`; `out` = `output_tokens` − `reasoning_tokens`; `rs` = `reasoning_tokens` |
| Nhà khác | — | chưa xác minh | sổ trả `unknown` cho nhà đó, không đoán |

  OpenAI ghi cache theo TTL 30 phút và 12 giờ, **không** trùng 5 phút và 1 giờ của Anthropic: bản này không ánh xạ hai TTL
  OpenAI vào `cw5`/`cw1h` (chưa có quyết định khớp), nên sự kiện OpenAI có phần ghi cache thì sổ trả `unknown` cho phần đó
  tới khi mở rộng khoá. Phần thinking của Anthropic: trang tài liệu thinking chưa tra, nên chưa xác nhận token suy luận nằm
  trong `output_tokens` — `rs` của Anthropic để trống (chưa xác minh), không tách khỏi `out`.
- **Reasoning không cộng lại**: `reasoning` đã nằm trong token ra thì sổ lưu `out` đã trừ `rs`; tổng token của sự kiện =
  `in` + `cr` + `cw5` + `cw1h` + `out` + `rs`, trong đó `out` là phần đã trừ.
- **Giá theo lớp**: mỗi lớp có giá riêng (`usd_per_mtok_in`, `_cache_read`, `_cache_write_5m`, `_cache_write_1h`, `_out`,
  `_reasoning`), cả bộ giá có `source` và `as_of`. Lớp có token > 0 mà thiếu giá của chính lớp đó → số tiền của sự kiện
  `null` + mã `unpriced` (không mượn giá lớp khác, không đoán); lớp 0 token không cần giá. `reasoning` không có giá riêng
  thì tính theo giá `out` và `source` phải khai điều đó.
- **Tỉ lệ trúng cache** = `sum(cr)` / `sum(in + cr + cw5 + cw1h)` trên **tổng token vào của cohort**; mẫu số này ghi nguyên
  văn trong `coverage.cache_hit_denominator`. Cộng token rồi chia một lần, không lấy trung bình tỉ lệ từng sự kiện. Mẫu số 0
  → `null` + `no_events`.
- **Gói thuê bao chỉ báo usage**: nguồn là gói thuê bao (không phải API tính theo token) thì sổ ghi token và `plan`, `usd` là
  `null`; không quy ra tiền bằng bảng giá API và không cộng vào `cost_usd_per_slice`.
- **Nguồn transcript gộp theo `message.id` rồi mới sinh `cost_id`**: transcript ghi một lượt thành nhiều dòng cùng
  `message.id` với `usage` tích luỹ; lấy bản lớn nhất của mỗi `message.id` rồi sinh `cost_id` từ `message.id` đã gộp. Không
  sinh `cost_id` từ từng dòng (đếm lặp token cache); phát lại cùng `message.id` vẫn một `cost_id` (§2.5).
- **Dòng cũ tương thích**: sự kiện `cost` không có lớp cache vẫn đọc được; các lớp bị coi là *thiếu*, không phải 0.
  `coverage.cache_layers` = `{events_total, events_with_layers}`; tỉ lệ trúng chỉ tính trên các sự kiện có lớp.

### 2.7 Lịch sử xuất qua worktree và phiên (T-5011)
Sổ ở §2.2 mất khi xoá worktree hay đổi máy; lịch sử xuất là bản bền, đọc lại được ở checkout khác.
- **Xuất**: `xt_flow.py --project <checkout> --export-slices <tệp>` gộp mọi sự kiện hợp lệ của sổ checkout vào tệp JSONL
  (tạo 0600 nếu chưa có, chỉ nối thêm, không theo liên kết). Mỗi dòng `{"schema": 1, "event": <sự kiện §2.3 nguyên văn>,
  "origin": {"commit": <HEAD của checkout>, "exported_at"}}`. Sự kiện đã có trong tệp không ghi lại; không đọc được HEAD
  → mã thoát 2, không ghi gì. Stdout là JSON `{out, commit, written, skipped, invalid}`.
- **Định danh sự kiện** = SHA-256 của JSON chuẩn hoá (khoá sắp xếp) của sự kiện: cùng sự kiện từ sổ cục bộ, từ nhiều lần
  xuất hay nhiều tệp lịch sử là một. `cost_id` vẫn chống đếm trùng khoản chi ở §2.4 (hai worktree khai cùng lượt).
- **Đọc**: `--slice-history <tệp>` (lặp được) đọc cùng sổ cục bộ; dòng hỏng (JSON sai, sự kiện không hợp lệ, thiếu commit
  dạng SHA) đếm vào `coverage.invalid_lines`; tệp nêu mà không đọc được → mã thoát 2. `coverage.slices.history` =
  `{files, records, duplicates, commits}`.
- **Đồng thời**. Các lần xuất giữ khóa độc quyền `flock` từ lúc đọc lịch sử tới khi đóng tệp.
  Mỗi dòng dùng một `write` với `O_APPEND`. Nếu thiếu LF thì thêm LF trước bản ghi mới đầu tiên.
  Khi ghi thiếu byte hoặc lỗi ghi, công cụ cắt lại về kích thước trước đợt xuất rồi báo lỗi.
- **CI**: job `checks` xuất sổ của checkout CI thành artefact `slice-history` (tệp rỗng khi không có sự kiện).

### 2.8 Độ phủ quan sát usage (roadmap năm bước, PR-1)
Bổ sung `coverage.slices.cost_observations` (schema 1) cho báo cáo đầy đủ. Đọc các sự kiện hợp lệ đã gộp từ sổ và
lịch sử; không sửa writer, không dùng làm cổng. `recorded_cost_ids` đếm ID khác nhau; `conflicting_payload_ids` đếm ID
có nhiều JSON data chuẩn hoá khác nhau (chỉ báo cần đối chiếu, không khẳng định tính tiền hai lần); `multi_slice_ids`
đếm ID xuất hiện ở nhiều lát, kể cả khi payload giống nhau. ID có payload mâu thuẫn không vào các đếm phía sau.
`partial_ids` đếm khoản tự khai partial; `scope_counts` đếm scope khai main/subagent/unknown, không xác thực quyền
hay quan hệ cha/con; `layer_counts` đếm khoản có số hữu hạn không âm theo từng lớp, kể cả 0; lớp thiếu không coi là 0.
Một ID replay cùng payload chỉ tính một lần. Giữ nguyên các số đo cũ và quy tắc chọn bản ghi của chúng.
`journey_turns_total: null`, `parent_child_overlap_verified: false` vì nguồn hiện tại chưa chứng minh tổng lượt
hoặc quan hệ gộp usage. Không suy tổng toàn hành trình hay tỷ lệ tiết kiệm từ các đếm này. Không trả ID hoặc nội dung
usage gốc mới trong khối này.

### 2.9 Nhập usage từ transcript của host (T-5502, CE-02)
Bổ sung §2.3 (nguồn ghi mới của `cost`), §2.5 (`scope`) và §2.6 (gộp `message.id`); không đổi cách đọc của `xt_flow`. Mã:
`scripts/xt_cost_ingest.py` (stdlib, vào trình cài và `.pyz`). Số đo dựng trên [CE-01](../../research/2026-12-11-ce01-measurement-inventory.md).
- **Lệnh**: `python3 scripts/xt_cost_ingest.py report [--json]` (chỉ đọc, in tổng hợp) và `… ingest [--dry-run] [--json]`
  (ghi `cost` qua `xt.slice_append`, đường ghi chính thức của §2.2; `--dry-run` chỉ đếm). Tuỳ chọn chung `--project DIR`
  (mặc định thư mục hiện tại), `--transcripts DIR`, `--plan <gói>` (gói thuê bao: `usd` `null`, §2.6), `--settle-minutes N`
  (mặc định 30). Không gắn vào `xt.py` (trần dòng `LINE_CAPS`); `xt_flow` đọc kết quả như mọi sự kiện `cost`.
- **Nguồn `transcript`**: thư mục dữ liệu host của dự án, mặc định `~/.claude/projects/<đường dẫn tuyệt đối của --project,
  mọi ký tự không phải chữ-số thay bằng "-">` (quy tắc quan sát trên máy dev 2026-12-11, tài liệu host chưa mô tả); tệp phiên
  chính `<phiên>.jsonl`, subagent `<phiên>/subagents/agent-*.jsonl` + `.meta.json` (cả `…/subagents/workflows/<wf>/agent-*.jsonl` của agent trong workflow). Tài liệu host nói định dạng là nội bộ,
  đổi giữa các bản ([dữ kiện 11/12](../../research/2026-12-11-agent-cost-live-facts.md) §2): bộ đọc chịu dòng hỏng, trường thiếu,
  trường lạ, kiểu sai — đếm vào `bad_lines`/`usage_missing`, không ném, không coi thiếu là 0.
- **Chỉ đọc**: `message.usage`, `message.model`, `message.id`, `type`, `version`, `effort`, `isSidechain`, tên tool của khối
  `tool_use`, **độ dài** văn bản `tool_result`; ở meta: `agentType`, `finished`, `stoppedByUser` và `description` **chỉ để trích
  `T-NNNN`** bằng regex (mô tả không lưu, không in). Không ghi nội dung hội thoại, prompt, kết quả tool, đường dẫn ngoài repo,
  ID phiên thô hay tên thư mục dữ liệu host vào sổ, stdout, stderr. Giá trị liệt kê (vai, model, effort, tên tool, bản host) qua
  regex danh sách trắng; không khớp → `other`; tool MCP gộp thành `mcp`.
- **Đơn vị đếm là `message.id`** (một lần gọi API): nhiều dòng cùng `message.id` gộp một, lấy usage có tổng lớn nhất (§2.6);
  một `message.id` thuộc **một** lần chạy agent — lần chạy gặp trước theo thứ tự đường dẫn tệp — nên phiên chính và subagent
  hay hai tệp của phiên nối lại không đếm trùng.
- **Lớp**: usage Anthropic chuẩn hoá bằng `xt_slice.normalize_usage` thành `in` (vào không cache), `cr`, `cw5`, `cw1h`, `out`;
  `rs` để trống (§2.6). Ghi cache có tổng mà thiếu tách TTL → usage của lượt là thiếu (`usage_missing`).
- **Mỗi sự kiện = một lần chạy agent × model × dải giá**; `ref` = `cost_id` = `tx-` + 20 ký tự đầu SHA-256 của (phiên, tệp agent,
  model, dải) — ổn định nên `ingest` **luỹ đẳng**: `cost_id` đã có trong sổ thì bỏ qua; hai lần nhập đua nhau vẫn tính một lần
  khi đọc (§2.4). Chỉ nhập lần chạy **đã đóng** (meta `finished`/`stoppedByUser` là `true`, hoặc tệp không đổi trong
  `--settle-minutes`): lần chạy còn mở đếm `pending`, lần sau mới ghi. Lần chạy hồi sinh sau khi đã nhập: phần thêm không vào sổ
  (giới hạn đã biết; tổng ở `report` vẫn đủ).
- **`data`**: `tokens` (năm lớp), `provider` `anthropic`, `scope` (`main`/`subagent`), `run` (mã agent = 12 ký tự đầu SHA-256 của
  phiên và tệp, không phải ID thô), `role` (`main` hoặc `agentType` của meta), `model`, `band` (`std`, `long`, `unknown`),
  `messages`, `usage_missing`, `effort` (`{mức: số message.id}` đọc trên dòng — **mức thực chạy**, xem dưới),
  `effort_declared_at_ingest` (trường `effort` của `.claude/agents/<vai>.md` **lúc nhập**, có thể khác lúc chạy; không có → `null`),
  `task`, `host` (bản host lớn nhất gặp trong lần chạy), `tools` (`{tên: số khối tool_use}`) và `tool_result_chars` của cả lần chạy (lặp ở mỗi sự kiện cùng `run`; cộng theo `run`, không theo sự kiện),
  `provenance` = `{tokens, usd}`, kèm `price` khi định giá được, `plan` khi khai `--plan`, `partial: true` khi `usage_missing` > 0.
- **`provenance`**: `tokens` = `measured` (mọi lượt có usage) hoặc `unknown` (có lượt thiếu: tổng là phần đo được, kèm
  `partial`); `usd` = `estimated` (giá bảng × token đo) hoặc `unknown` (model ngoài bảng, dải `unknown`, `--plan`). `unknown`
  không bao giờ thành 0: sự kiện không có `price` → `xt_flow` báo `unpriced` như §2.4.
- **Dải giá** (`band`): `std` = giá thường; `long` = Haiku 5.5 khi prompt của lượt (`in + cr + cw5 + cw1h`) > 100.000 token (mỗi
  lượt xét riêng, theo trang giá); `unknown` = lượt có token mà `usage.speed` khác `standard` hay `inference_geo` khác `global`
  (fast mode, định tuyến Mỹ — có hệ số riêng, không áp) hoặc thiếu hai trường đó.
- **Bảng giá**: khối `prices` của [`model-tiers.json`](../../framework/templates/harness/model-tiers.json) (`source`, `as_of`,
  USD/MTok theo lớp `in`, `cw5`, `cw1h`, `cr`, `out`, dải `long` nếu có). Bản 2026-12-11 đọc từ
  `https://platform.claude.com/docs/en/about-claude/pricing` (bảng chính + "Additional models"), đối chiếu giá vào/ra với các mục
  bậc `as_of` 2026-11-24 của cùng tệp (khớp): Fable 5.2 8/10/16/0,20/40 · Opus 5.5 4/5/8/0,20/20 · Sonnet 5.5 2/2,5/4/0,10/10 ·
  Haiku 5.5 0,10/0,125/0,20/0,01/0,50 (> 100K: 0,50/0,625/1/0,05/2,50) · Fable 5.1 10/12,5/20/0,25/50 · Opus 4.8 5/6,25/10/0,50/25 ·
  Sonnet 5 2/2,5/4/0,20/10 (thứ tự `in`/`cw5`/`cw1h`/`cr`/`out`). Chỉ khớp ID đúng nguyên văn; ID khác → `unknown`. **Thêm giá**:
  đọc trang giá chính thức, thêm mục theo ID đầy đủ với đủ năm lớp, đổi `as_of` và `source` của khối, ghi nguồn và ngày vào
  CHANGELOG; đổi giá không đổi băm bậc (`xt_tiers.canonical` chỉ băm bậc).
- **Gán task và lát**: `T-NNNN` trích bằng `\bT-[0-9]{3,5}\b` từ `description` của meta subagent; đúng một ID khác nhau → `task`,
  không có → `unattributed`, nhiều → `ambiguous` (không đoán). Lát = `xt.slice_of` của PLAN chứa task (PLAN của vòng đang chạy,
  rồi `docs/autopilot/PLAN-*.md`); task không có trong PLAN nào → `unattributed`. Phiên chính không có task → không ghi sổ, chỉ
  vào `report`. Sự kiện không gán được lát không ghi (sổ là theo lát, §2.2).
- **Giới hạn đọc**: đọc từng dòng theo luồng, không nạp cả tệp; dòng dài hơn 8 MiB bỏ (đếm `oversized_lines`), meta > 1 MiB bỏ.
  Không cần đọc đuôi tệp vì `ingest` cần mọi lượt (đọc đuôi là cách cho quan sát nén §SPEC-uacm, việc khác).
- **`report`** in (stdout JSON với `--json`): tổng token theo lớp, `messages`, `cache_hit_rate` theo mẫu số §2.6 (mẫu số 0 →
  `chưa đo`), theo `role`, `model`, `effort` theo vai, `host` theo bản, `runs` = `{total, closed, pending, attributed,
  unattributed, ambiguous}`, `usd_estimated` = `{value, provenance}` (`partial` khi có token chưa định giá), `bad_lines`,
  `oversized_lines`, `usage_missing`. `ingest` in thêm `written`, `skipped_existing`.
- **Effort trên dòng transcript (kết luận có số, 2026-12-11)**: đơn vị `message.id`, dữ liệu một máy dev 2026-10-29 → 2026-12-11.
  Effort trên dòng **trùng effort khai báo ở `.claude/agents` có hiệu lực lúc chạy**, không phải khai báo hiện hành: `executor-deep`
  khai `high` tới commit đổi sang `medium` (2026-11-27 02:58 UTC) → trước mốc `high` 14.579/14.579, sau mốc `medium` 8.511/8.800
  (96,7 %); `reviewer-alt` khai `max` → `high` (cùng mốc) → `xhigh` (2026-12-05 05:23 UTC) → lần lượt `max` 11.177/11.177, `high`
  2.183/2.270 (96,2 %), `xhigh` 4.105/4.105; `reviewer` không khai rồi `high` → `medium` 273/273 rồi `high` 593/711. Phần lệch
  sau mỗi mốc (289, 87, 118 lượt) **chưa kiểm** nguồn (giả thuyết: checkout chưa cập nhật). Không gắn với bản host: cùng bản
  2.1.330, `reviewer-alt` có `max` 751 và `high` 201 tách theo mốc ngày. 641/641 lần chạy của bốn vai có một mức duy nhất mọi
  lượt (mức chốt lúc giao). Vai không khai effort (`executor`) chạy `medium` 2.271, `high` 64 (khớp luật kế thừa của host, chưa
  đối chiếu từng lượt). Probe có kiểm soát của phiên chính (host 2.1.341): `executor-deep` (khai `medium`, `opus`) → dòng ghi
  `medium`, `claude-opus-5-5`; `explore` (không khai, `haiku`) → `medium`, `claude-haiku-5-5`. Hệ quả: "lệch" `high` 64,8 % và
  `max` 69,3 % ở CE-01 §2.3 là so với khai báo **hiện hành**; meta subagent gần như không có `effort` (9/917) nên sổ lấy effort từ dòng.

### 2.10 Thời điểm chạy và gán chi phí theo nhánh, cửa sổ thời gian (T-5508, CE-02b)
Bổ sung §2.9; cùng bộ nhập `xt_cost_ingest.py` và bộ sinh `scripts/xt_eng/cost_baseline.py`, không có bộ nhập thứ hai. Đọc
thêm ba trường của dòng transcript: `timestamp`, `gitBranch`, `cwd` (hai trường sau **chỉ để trích mã task**, như `description`).
- **`run_ts`** = `{first, last}` (UTC ISO 8601): `timestamp` sớm nhất và muộn nhất của các dòng thuộc các `message.id` của sự
  kiện — thời điểm chạy thật, khác `at` (thời điểm nhập). Không dòng nào có `timestamp` hợp lệ → không có khoá `run_ts`
  (`chưa đo`), không đoán, không thay bằng `at`.
- **Sự kiện đã nhập trước T-5508** (không có `run_ts`): sổ chỉ thêm, nên **không sửa tại chỗ và không ghi sự kiện bổ sung**.
  `cost` thứ hai cùng `cost_id` bị `xt_flow` bỏ (giữ bản sớm nhất) và §2.8 đếm là `conflicting_payload_ids`; `cost` có khoá
  riêng thì cộng tiền hai lần; kind mới đổi `SLICE_KINDS` và mẫu số độ phủ loại sự kiện §2.4 — đổi giao ước của task khác.
  Bộ đọc lấy `run_ts` của sự kiện cũ từ transcript **cùng `cost_id`** lúc đọc (chỉ đọc); transcript đã bị host dọn → `chưa đo`.
  `ingest` đếm `existing_without_run_ts` (sự kiện sổ thiếu `run_ts` mà transcript hiện có).
- **`provenance.task`** trên mỗi sự kiện mới: `direct` (đúng một `T-NNNN` trong mô tả giao việc, §2.9), `branch`, `window`,
  `ambiguous` hoặc `none`. Sự kiện cũ không có khoá: có `task` → `direct`, không → `none`.
- **`branch`**: với lần chạy **không có** `T-NNNN` trong mô tả (phiên chính, subagent không mã), mỗi `message.id` lấy mã từ
  `gitBranch` và `cwd` của dòng bằng `(?:^|[/_.-])[tT]-?([0-9]{3,5})(?=$|[/_.-])` (quy ước nhánh `feat/…-t<ID>`,
  `fix/t<ID>-…`, worktree `t<ID>`) → `T-<số>`. Chỉ giữ mã; tên nhánh và đường dẫn thô không vào bộ nhớ lâu, sổ hay đầu ra.
- **`window`**: cửa sổ của task từ `.autopilot/runs.jsonl` (qua `xt.read_runs`): mở = `started` sớm nhất (thiếu → `finished`),
  đóng = `finished` của lần xanh đầu; chưa xanh → `finished` muộn nhất. Lượt có `timestamp` nằm trong đúng một cửa sổ (biên
  tính cả hai đầu) → task đó.
- **Thứ tự và mơ hồ**: `direct` áp cho cả lần chạy và không bị đè; rồi `branch`, rồi `window`. Hai mã khác nhau từ nhánh/thư
  mục, hai cửa sổ chồng nhau, hoặc nhánh nói A còn cửa sổ duy nhất nói B → `ambiguous`: không ghi sổ, không chia đều.
- **Đơn vị sự kiện và `cost_id`**: lần chạy có mã trong mô tả giữ đúng §2.9 (một sự kiện mỗi model × dải, `cost_id` không đổi,
  nên `ingest` chạy lại vẫn luỹ đẳng). Lần chạy không mã tách theo model × dải × `provenance.task` × task; phần `branch`,
  `window`, `ambiguous` có `cost_id` = SHA-256 như §2.9 nối thêm `<provenance>:<task>`; phần `none` giữ `cost_id` §2.9.
  `ingest` ghi phần `branch`/`window` có task trong PLAN, của lần chạy đã đóng, vào lát của task (như §2.9).
- **Ổn định khi chạy lại**: nhánh là dữ liệu tĩnh của transcript; cửa sổ chỉ nới ra (runs.jsonl chỉ thêm) nên lượt đã gán
  `window` A có thể thành `ambiguous` về sau nhưng không thành task khác — không đếm hai lần; sổ giữ lần gán đầu (giới hạn đã
  biết). Cửa sổ là thời gian chạy Gate, không phải thời gian làm task (trung vị dưới một phút trên dữ liệu máy dev
  2026-12-11) và chỉ có ở task từng `loop record`: lớp `window` phủ ít.
- **Báo cáo**: `report`/`ingest` in thêm `by_provenance` = `{<provenance>: {groups, runs, tokens, usd_estimated}}`,
  `events_planned_by_provenance`, `run_ts_missing` (nhóm không có `run_ts`). Baseline chi phí báo độ phủ (USD, token, lần
  chạy) và KPI chi phí trên task hoàn thành theo ba lớp cộng dồn `direct`, `direct+branch`, `direct+branch+window` (gồm phần
  gán được nhưng chưa nhập sổ — độ phủ dự kiến sau `ingest`), phần `ambiguous`, và chi phí rework = khoản của task đã xong có
  `run_ts.first` sau lần xanh đầu của task trong runs.jsonl.
- **Ngưỡng dùng KPI** (D-792): KPI chi phí trên mỗi task hoàn thành của một lớp chỉ được dùng để quyết đổi mặc định khi độ phủ
  USD của lớp đó (`coverage.layer.<lớp>.usd_share`) **≥ 70 %**; dưới ngưỡng KPI là cận dưới, chỉ để báo. Đổi ngưỡng cần quyết
  định mới.
- **Riêng tư** như §2.9: không ghi, không in nội dung, đường dẫn, tên nhánh hay ID phiên thô; chỉ mã task, thời điểm và số.

### 2.11 KPI chi phí theo cửa sổ thời gian (T-5509, CE-03b, D-793)
KPI chính của baseline chi phí (`scripts/xt_eng/cost_baseline.py`, cùng bộ đọc `xt_cost_ingest`, không có bộ đo thứ hai). Lý do:
độ phủ gán từng task chỉ 32,1 % USD vì phiên chính điều phối nhiều task cùng lúc (D-793); KPI theo cửa sổ không cần gán.
- **Tử số** = tổng chi phí ước tính (§2.4/§2.6) của **mọi** khoản — sổ và transcript, gồm phiên chính, lần chạy chưa gán,
  review, retry, rework — chạy trong cửa sổ. Khoản có transcript được chia theo từng `message.id` (thời điểm `timestamp` đầu,
  trọng số USD ước tính của lượt; model ngoài bảng giá: token; mọi trọng số 0: bằng nhau), vì phiên chính kéo dài nhiều ngày
  (máy dev 2026-12-11: 595/1.173 USD phiên chính nằm ở nhóm dài hơn 24 giờ, dài nhất 86 giờ). Khoản không có transcript nằm
  trọn ở thời điểm chạy của nó (`run_ts.first`, `at` của `loop record`). Phần **không có thời điểm chạy** báo riêng
  (`window.untimed.*`), không vào tử số; khoản chưa định giá đếm `unpriced`, không tính 0.
- **Mẫu số** = số task hoàn thành trong cửa sổ, chỉ từ git: lần đầu dòng ``- [x] `T-NNNN` `` được thêm vào một PLAN
  (`docs/**/PLAN*.md`, `PLAN*.md`) ở commit first-parent của `main`, thời điểm là thời điểm commit (`%ct`, lúc vào `main`);
  mỗi task một lần (chuyển PLAN vào lưu trữ, bỏ rồi đánh lại không đếm lại). Không đọc `runs.jsonl`. Mã task trong tiêu đề
  commit không dùng: tiêu đề nêu cả task mới thêm, task huỷ (`docs(plan): … thêm T-…`), và đa số PR cũ không nêu mã.
- **Cửa sổ** đóng hai đầu, cắt vào khoảng có dữ liệu chi phí (thời điểm chạy sớm nhất → muộn nhất; ngoài khoảng đó tử số
  không biết nên mẫu số cũng không đếm): toàn bộ; từng tuần ISO (thứ Hai 00:00 UTC); từng vòng = PLAN, từ commit đầu chạm
  PLAN trên `main` đến lần hoàn thành muộn nhất của task trong PLAN (task còn `[ ]` không kéo dài vòng, vì PLAN bỏ dở sẽ thành
  cửa sổ mở mãi; PLAN không có task `[x]` không có vòng). Các vòng chồng nhau; mỗi cửa sổ tự đủ (mọi chi phí, mọi task trong
  nó), không cộng các vòng với nhau. Tuần kèm p50 và p90 (hạng gần nhất, p90 cần ≥ 10 tuần). Mẫu số 0 → `chưa đo`; không đọc được git → `chưa đo` kèm lý do.
- **Giới hạn**: cửa sổ ngắn nhiễu — task kéo dài qua nhiều cửa sổ nên chi phí và lúc xong rơi vào hai tuần khác nhau; đóng sổ
  hàng loạt dồn mẫu số vào một tuần. **Chỉ so trước và sau trên cửa sổ đủ dài, ≥ 2 vòng mỗi bên**; số tuần chỉ để thấy độ
  nhiễu. Đầu khoảng dữ liệu là nơi transcript của checkout chính còn trên máy (host dọn transcript cũ; phiên mở ở worktree có
  thư mục transcript riêng), không phải lúc dự án bắt đầu. Task `[x]` mà không làm vẫn vào mẫu số. Ngưỡng độ phủ §2.10 áp cho
  KPI gán từng task, không áp cho KPI theo cửa sổ (tử số đã là tổng). Bảng phân tách theo vai, model, lớp cache, lớp gán, điểm
  nóng giữ nguyên.
- **Riêng tư** như §2.9: từ git chỉ đọc thời điểm commit, tên tệp PLAN và mã task của dòng `[x]`; không đọc nội dung khác.

### 2.12 Tín hiệu tiến triển (T-5506, CE-06, D-790)
`scripts/xt_progress.py` tính bốn tín hiệu tất định trên lời gọi tool + kết quả trong transcript của đúng agent (subagent:
`<phiên>/subagents/agent-<id>.jsonl`), không có trạng thái riêng. Thứ tự lời gọi là thứ tự `tool_use`; lời gọi chưa có kết quả bỏ.
- `repeat`: số lần liên tiếp cùng tool + đối số chuẩn hoá (Bash: lệnh gộp khoảng trắng; tool khác: JSON đối số bỏ
  `description`, `timeout`, `run_in_background`) cho cùng kết quả mà không sửa tệp nào giữa các lần.
- `same_failure`: cùng lệnh kiểm (`TRIAGE_LOCAL_GATE_RE`) đỏ cùng chữ ký (`failure_signature` của `loop record`, bỏ dòng
  `Exit code N` của host) qua các lần sửa tệp khác nhau; đỏ lại mà chưa sửa gì không tăng; xanh đặt lại.
- `reread`: số lần đọc lặp thật (`read_kind` = `repeat` của §2.9/T-5505) cùng tệp từ lần sửa tệp đó gần nhất.
- `stall`: số lời gọi liên tiếp kể từ thay đổi gần nhất (sửa tệp thành công, kết quả lệnh kiểm đổi: lần đầu, xanh↔đỏ, chữ
  ký khác); chỉ đếm sau thay đổi đầu tiên (pha định hướng đọc nhiều là hợp lệ).
- **Lời gọi chờ** việc nền (tool chờ, Bash có `sleep`/`wait`/`until`/`watch`/`tail -f`/`--pid` mà không phải lệnh kiểm, `Read`
  trong thư mục tạm) không tính vào `repeat`/`stall` và coi như thế giới có thể đã đổi: chờ Gate nền theo lượt ≤ 4 phút là đúng
  luật, không phải vòng lặp vô ích.
- **Ngưỡng** (≥): `repeat` 5, `same_failure` 3 (= `max_same_failure`, LOOP-ORCH-014), `reread` 2, `stall` 90. Chọn bằng
  `xt_progress.py scan` trên 846 lần chạy có lời gọi tool của máy dev (2026-12-11, 52 phiên chính, 794 subagent; lớp theo lệnh kiểm cuối:
  657 xanh, 32 đỏ, 157 không có lệnh kiểm). Đỉnh ở lần chạy xanh (coi mọi lần chạy xanh là đang tiến triển thật, cách đếm chặt):
  `repeat` 16 ở một phiên chính (chờ dọn đĩa bằng lệnh không có từ khoá chờ), subagent ≤ 4; `same_failure` 1 (737 lần lệnh
  kiểm đỏ, chỉ 1 lần lặp cùng chữ ký); `reread` 0; `stall` 87 → dương giả **1/657** lần chạy xanh (0,15 %). Trước khi tách
  lời gọi chờ: 22 lần chạy xanh bị báo, mọi chuỗi dài là chờ Gate nền.
- **Chế độ** `XT_PROGRESS_SIGNALS`: `observe` (mặc định) chỉ ghi sổ; `warn` (opt-in) thêm gợi ý vào `additionalContext` của
  hook lỗi — đổi cách tiếp cận, tách việc, xin chuyển cấp; `off` (hay giá trị lạ) = hành vi cũ, không đọc transcript. Không
  chế độ nào dừng agent, khởi động lại, cắt Gate, chặn `SubagentStop` hay đổi `maxTurns`; đổi mặc định sang `warn` cần ADR.
- **Ghi sổ**: hook lỗi ghi khi có tín hiệu bật (giá trị sau lời gọi vừa đỏ, đọc ≤ 4 MiB cuối transcript); `SubagentStop` ghi
  đỉnh của cả lần chạy. Lát theo mã task trong mô tả giao việc (meta subagent) rồi thư mục làm việc; không đúng một task có
  trong PLAN → không ghi. Lỗi, payload rác, thiếu transcript → không làm gì, hook vẫn exit 0 và giữ output cũ.
- **Riêng tư** như §2.9: chỉ băm đối số/kết quả, tên tín hiệu, số đếm, vai, mã băm (phiên, agent); không nội dung, đường dẫn.

### 2.13 Định giá lượt của paired benchmark (T-5510, CE-07, D-795)
`scripts/xt_eng/paired_bench.py` định giá mỗi mục usage của một lượt bằng bảng giá §2.9 (`load_prices`, dải `std`/`long`)
và công thức §2.4/§2.6 (`xt_flow._cost_usd`); không có bộ đo thứ hai. Model ngoài bảng, fast mode, khoá token lạ hay thiếu
`in`/`out` → lượt `unknown`, không tính 0; bộ đếm ngân sách dừng nhận lượt mới ngay sau lượt `unknown` (không còn đảm bảo
trần). Từ git chỉ đọc SHA commit và mã task của dòng `[x]` (như §2.11). Cách chạy, trần và tiêu chí:
[COST-BENCH](../ops/COST-BENCH.md).

## 3. Ca biên (Given/When/Then)
- Given hai lát chạy song song, When cả hai ghi sự kiện, Then mỗi lát một tệp, không merge conflict ở sổ.
- Given cùng `cost_id` ghi hai lần (thử lại), Then `cost_usd_per_slice` tính một lần.
- Given sự kiện `cost` chỉ có `tokens` và `price` thiếu `as_of`, Then số là `null` và `coverage.cost_usd_per_slice` =
  `unpriced`.
- Given hai task song song, mỗi task 3 giờ, lát xong sau 3 giờ, Then lead time là 3 giờ, không phải 6.
- Given sự cố `sev2` 20 ngày sau merge, Then không tính vào `escaped_after_merge` của lát đó.
- Given PR merge 3 ngày trước, chưa có sự cố, Then `escaped_after_merge` là `null` + `window_open`, không phải 0.
- Given dòng sổ hỏng (JSON sai, thiếu khoá, `at` không có múi giờ), Then bỏ dòng đó, đếm vào `coverage.invalid_lines`,
  không làm hỏng các số khác.
- (T-5215) Given task nghiệm thu đỏ hai lần rồi xanh, mỗi lượt có cost, Then chi phí task gồm cả ba lượt.
- (T-5215) Given sự kiện `cost` cùng `cost_id` phát lại từ hai nguồn, Then chi phí tính một lần.
- (T-5215) Given một trong bốn lượt của cohort không có cost, Then tổng đầy đủ là `null`, `coverage.cost_cohort` =
  `{turns_total: 4, turns_costed: 3}` và `partial_usd` là tổng ba lượt có số.
- (T-5215) Given cohort có khoản `estimated` 2,0 USD và `actual` 1,5 USD, Then báo hai tổng riêng, không có tổng 3,5.
- (T-5215) Given khoản USD và khoản chỉ có token không giá, Then giữ hai khoản, không cộng.
- (T-5215) Given cost của subagent đã gộp trong lượt gọi của phiên chính, Then chỉ tính ở một phạm vi.
- (T-5215) Given episode `ci-triage` chạm task nghiệm thu T, Then cost episode nằm ở `ci_triage`, không cộng vào cost của T.
- (T-5228, CACHE-04) Given một lượt Anthropic `input_tokens`=100, `cache_read`=900, ghi cache 5 phút=50, Then sổ ghi `in`=100,
  `cr`=900, `cw5`=50 và tổng vào là 1050, không phải 100.
- (T-5228) Given một lượt OpenAI `input_tokens`=12000, `cached_tokens`=4000, ghi cache 7000, Then `in`=1000 (12000 − 4000 −
  7000), không coi 12000 là token thường.
- (T-5228) Given OpenAI `output_tokens`=1186 gồm `reasoning_tokens`=1024, Then `out`=162, `rs`=1024 và tổng ra 1186, không phải 2210.
- (T-5228, `unknown`) Given nhà cung cấp chưa tra, hoặc phần ghi cache OpenAI theo TTL 30 phút/12 giờ, Then sổ trả `unknown`
  cho nhà/phần đó, không ánh xạ vào `cw5`/`cw1h`, không đoán.
- (T-5228, `unpriced`) Given lớp `cr` có 900 token nhưng bộ giá thiếu giá đọc cache, Then số tiền của sự kiện là `null` +
  `unpriced`; Given bộ giá thiếu `as_of`, Then cũng `null` + `unpriced`.
- (T-5228) Given lớp `cw1h` = 0 và bộ giá không có giá `cw1h`, Then không `unpriced`.
- (T-5228, `no_events`) Given cohort chưa có token vào nào (mẫu số 0), Then tỉ lệ trúng là `null` + `no_events`, không phải 0.
- (T-5228) Given hai sự kiện: 900 đọc trên 1000 vào, và 0 đọc trên 9000 vào, Then tỉ lệ trúng là 900/10000 = 0,09 (theo tổng
  token), không phải trung bình 0,45, và `coverage.cache_hit_denominator` nêu mẫu số.
- (T-5228) Given nguồn là gói thuê bao, Then ghi token và `plan`, `usd` là `null`, không cộng vào `cost_usd_per_slice`.
- (T-5228) Given transcript có ba dòng cùng `message.id` với `usage` tích luỹ, Then một `cost_id` từ `message.id` với usage lớn
  nhất; phát lại cả ba dòng vẫn một `cost_id`.
- (T-5228) Given sự kiện `cost` cũ chỉ có `in`/`out` cạnh một sự kiện có lớp cache, Then đọc được cả hai,
  `coverage.cache_layers` = `{events_total: 2, events_with_layers: 1}` và tỉ lệ trúng chỉ tính trên sự kiện có lớp.

- (T-5011) Given hai worktree cùng xuất vào một tệp lịch sử, một trong hai xuất lại, và cả hai khai cùng `cost_id`, When
  checkout mới đọc `--slice-history`, Then mỗi sự kiện và mỗi `cost_id` tính một lần, `history.commits` là HEAD của hai worktree.
- (T-5011) Given worktree đọc sổ của nó cùng lịch sử đã chứa sổ đó, Then không đếm trùng (`history.duplicates` = số dòng đó).
- (T-5011) Given lượt `loop record --cost` bị từ chối trước Gate, Then `cost` có `outcome` `refused`, `exit_code` 2; bị ngắt
  giữa lượt, Then `cancelled`, `exit_code` null.
- (T-5011) Given một khoản `partial=1`, Then `cost_usd_per_slice` vẫn có giá trị, `null_or_partial` = `partial`.

- (T-5502) Given ba dòng cùng `message.id` trong tệp subagent và cùng `message.id` ở tệp phiên chính, Then `messages` = 1 và
  token tính một lần ở lần chạy gặp trước.
- (T-5502) Given model `claude-x-9` ngoài bảng giá, Then sự kiện có `tokens`, không có `price`, `provenance.usd` = `unknown`,
  `cost_usd_per_slice` = `null` + `unpriced` — không phải 0.
- (T-5502) Given dòng JSON hỏng, dòng thiếu `usage`, trường lạ, Then đếm `bad_lines`/`usage_missing`, phần còn lại vẫn nhập.
- (T-5502) Given transcript chưa có lượt nào có token vào, Then `cache_hit_rate` = `chưa đo`.
- (T-5502) Given `ingest` chạy hai lần, Then lần hai `written` = 0, sổ không có `cost_id` trùng.
- (T-5502) Given mô tả giao việc chứa `T-1234` và chữ bí mật, Then sổ có `task` = `T-1234`, không có chữ nào khác của mô tả;
  chuỗi mồi trong nội dung, đường dẫn, ID phiên không xuất hiện ở stdout, stderr hay sổ.

- (T-5508) Given lượt có `timestamp` 09:00 và 09:30, Then sự kiện có `run_ts` = `{first: 09:00, last: 09:30}`; Given không
  dòng nào có `timestamp`, Then không có `run_ts` và rework theo chi phí của khoản đó là `chưa đo`.
- (T-5508) Given phiên chính trên nhánh `feat/x-t1234` trong thư mục chứa chuỗi mồi, Then sự kiện có `task` = `T-1234`,
  `provenance.task` = `branch`; chuỗi mồi, tên nhánh và đường dẫn không xuất hiện ở stdout, stderr hay sổ.
- (T-5508) Given subagent có `T-0010` trong mô tả chạy trên nhánh `…-t0011`, Then gán `direct` `T-0010`, `cost_id` như §2.9.
- (T-5508) Given lượt nằm trong cửa sổ của hai task, hoặc nhánh nói A mà cửa sổ duy nhất nói B, Then `ambiguous`, không ghi sổ.
- (T-5508) Given sự kiện cũ không có `run_ts` và transcript cùng `cost_id` còn, When `ingest` lại, Then không ghi thêm,
  `existing_without_run_ts` = 1, và baseline lấy thời điểm từ transcript.

- (T-5509) Given phiên chính 22 USD có lượt ở hai tuần và một lượt không có `timestamp`, Then mỗi tuần nhận đúng phần USD của
  lượt trong tuần, 2 USD vào `window.untimed.usd`, không vào tử số.
- (T-5509) Given task đánh `[x]` ở PLAN rồi PLAN chuyển vào lưu trữ, Then task tính một lần ở lần đánh sớm nhất; Given dòng
  `[x]` ở commit sau khoản chi muộn nhất, Then không vào mẫu số.
- (T-5509) Given cửa sổ không có task hoàn thành, hoặc git không đọc được, Then KPI cửa sổ là `chưa đo` kèm lý do, không phải 0.

- (T-5506) Given cùng lệnh Bash cho cùng kết quả 5 lần liền không sửa tệp, Then `repeat` bật; Given cùng lệnh kiểm đỏ cùng
  chữ ký ba lần, mỗi lần sau một lần sửa tệp khác, Then `same_failure` bật; Given đọc cùng đoạn của tệp chưa đổi ba lần, Then
  `reread` bật.
- (T-5506) Given việc tiến triển chậm (mỗi lần sửa đổi chữ ký lỗi, rồi xanh) hoặc việc dài hợp lệ 200 lời gọi đọc tệp khác nhau
  xen sửa và chờ Gate nền, Then không tín hiệu nào bật.
- (T-5506) Given transcript thiếu, rỗng, dòng hỏng, Unicode, payload rác, hay `XT_PROGRESS_SIGNALS=off`, Then không ghi sổ,
  hook giữ output cũ và exit 0; Given `warn` và tín hiệu bật, Then gợi ý gộp vào `additionalContext` của triage-local.

## 4. Không làm
- Không đo năng suất từng agent hay xếp hạng người; không gửi số ra ngoài repo.
- Không thêm bước ghi tay cho agent; không đọc lại API GitHub để dựng lịch sử cũ (baseline là việc của `T-4010`).
- Không dùng số trong sổ làm cổng merge hay cổng ký ở bản này.

## 5. Kiểm
- `T-4009`: `python3 -m unittest tests.test_slice_ledger tests.test_factory_metrics` phủ mọi ca ở §3 và mỗi mã `null`.
- `T-5502`: `python3 -m unittest tests.test_cost_ingest` phủ mọi ca (T-5502) ở §3, 100 % dòng và nhánh của `xt_cost_ingest.py`.
- `T-5508`: `python3 -m unittest tests.test_cost_ingest tests.test_cost_baseline` phủ mọi ca (T-5508) ở §3, 100 % dòng và nhánh
  của `xt_cost_ingest.py` và `xt_eng/cost_baseline.py`.
- `T-5509`: `python3 -m unittest tests.test_cost_baseline` phủ mọi ca (T-5509) ở §3, 100 % dòng và nhánh của
  `xt_eng/cost_baseline.py`.
- `T-5506`: `python3 -m unittest tests.test_progress_signals` phủ mọi ca (T-5506) ở §3, 100 % dòng và nhánh của
  `xt_progress.py`; ca hook ở `tests.test_hooks`.
- `T-4010`: baseline 20 PR theo cùng định nghĩa §2.4, mỗi số kèm lệnh và ngày.
