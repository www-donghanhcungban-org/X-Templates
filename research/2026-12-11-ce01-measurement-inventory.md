---
title: CE-01 — Kiểm kê đo chi phí agent: số đo thật và khoảng trống công cụ
kind: research
updated: 2026-12-11
---

# CE-01 — Kiểm kê đo chi phí agent

> Lát CE-01 của kế hoạch hiệu quả chi phí agent `research/2026-12-11-agent-cost-efficiency-plan.md` (nhánh
> `docs/agent-cost-efficiency-plan-20261211`, chưa merge lúc viết nên chưa liên kết). Chỉ đọc mã và dữ liệu cục bộ; không sửa mã, PLAN, DECISIONS. Mã đọc ở `7ed6f6accd7f45754b02858f33085ceedc7c96ec`.
> Mọi đề xuất ở §5 là **đề xuất**, không phải quyết định.

## 0. Dữ liệu, lệnh và giới hạn

| Nguồn | Lệnh (exit) | Mẫu |
|---|---|---|
| Sổ vòng `.autopilot/` của worktree chính (chỉ đọc) | `python3 scripts/xt.py loop stats --all --json` (0) | 181 task, 221 lượt Gate |
| Sổ lát `.autopilot/slices/` | `python3 scripts/xt_flow.py --project <worktree chính> --json` (0) | 63 tệp lát, 529 sự kiện |
| Quan sát nén `.autopilot/compactions.jsonl` | đọc bằng công cụ đọc tệp | 14 bản ghi |
| Transcript Claude Code của repo (phiên chính + subagent + agent trong workflow) | script stdlib tổng hợp ở scratchpad, không commit (0) | 966 tệp, 2,05 GB, 466 nghìn dòng, 2026-10-29 → 2026-12-10, host 2.1.309–2.1.341 (14 bản) |

Script chỉ đọc `message.usage`, `message.model`, `message.id`, `isSidechain`, trường `effort` của dòng, `agentType`/`model`/
`effort` ở tệp meta của subagent, tên tool, **độ dài** `tool_result`, và `file_path` của `Read` (quy về đường dẫn tương đối
trong repo, bỏ đường ngoài repo). Không đọc/chép nội dung hội thoại, prompt, kết quả tool, mô tả giao việc; không giữ ID
phiên hay đường dẫn người dùng. `usage` gộp theo `message.id` lấy bản lớn nhất (SPEC-slice-ledger §2.6); 131 `message.id`
lặp giữa hai tệp phiên chính (phiên nối lại) tính một lần; **0** `message.id` trùng giữa phiên chính và subagent.

**Giới hạn — đọc trước khi dùng số:**
- Dữ liệu của **một người, một máy, sáu tuần**, nhiều cấu hình khác nhau (D-780 bỏ review từng PR chỉ từ 2026-12-10; model
  phiên chính đổi giữa Sonnet, Opus, Fable). Là ảnh chụp lịch sử, không phải baseline có đối chứng (T-5218 vẫn là việc đó).
- Phiên đang chạy vẫn ghi thêm: số chụp lúc khoảng 07:00 UTC 2026-12-11, lệch giữa hai lần chạy < 0,1 %.
- **USD là ước tính theo giá API niêm yết, không phải tiền đã trả** (gói thuê bao chỉ báo usage — SPEC-slice-ledger §2.6).
  Bảng giá có nguồn duy nhất trong repo: [`model-tiers.json`](../framework/templates/harness/model-tiers.json) (`as_of`
  2026-11-24, giá vào/ra) + hệ số cache ở [nghiên cứu 25/11](2026-11-25-token-cost-and-recent-anthropic.md) bảng (a): ghi
  5 phút 1,25×, ghi 1 giờ 2×, đọc 0,05× (Opus/Sonnet 5.5), 0,025× (Fable 5.x), 0,1× (Haiku 5.5). Chỉ định giá 4 ID có trong
  bảng; `claude-fable-5-1`, `claude-opus-4-8`, `claude-sonnet-5` = **unknown** (1.564 lượt), tổng USD vì vậy là `partial`.
- Token suy luận: `output_tokens_details.thinking_tokens` có trong transcript; mẫu cho thấy nó nằm trong `output_tokens`
  nhưng SPEC §2.6 vẫn ghi "chưa xác minh" — bảng dưới báo riêng, không cộng thêm.
- "Lượt" = `message.id` (một lần gọi API), không phải "turn" của `maxTurns`; quy đổi giữa hai đơn vị chưa xác minh.

## 1. Bảng kiểm kê: trường chi phí hiện có và còn thiếu

| Năng lực | Hiện có (nhà) | Còn thiếu | Nguồn dữ liệu | Lệnh đọc |
|---|---|---|---|---|
| Chi phí theo lát | sự kiện `cost` (`loop record --cost`, `pr reviewed --cost`), `cost_usd_per_slice`, `cost_turns`, `cost_observations` — SPEC-slice-ledger §2.3–2.8 | **0 sự kiện `cost` trong 63 lát** → `no_source`; không có đường tự nhập usage từ transcript vào sổ | khai tay qua `--cost` | `xt_flow.py --json` → `coverage.slices` |
| Lớp cache, tỉ lệ trúng | `xt_slice.normalize_usage`, `xt_flow.cache_hit_rate` (T-5229) | chỉ tính trên sự kiện `cost` (đang 0) → `cache_hit_rate` `null` + `no_events` | như trên | như trên |
| Phạm vi main/subagent | khoá `scope` trong `cost`, `scope_counts` (§2.5, §2.8) | không lệnh nào tự điền; `parent_child_overlap_verified: false` | — | `coverage.slices.cost_observations` |
| Vai/tầng agent | `runs.jsonl` `executor` (do `loop record --executor` khai) | không nối lượt subagent với task; không có vai reviewer/researcher; không có model/effort thực tế | `runs.jsonl` | `loop stats --all --json` (`delegated`, `escalated`) |
| Effort thực tế | `effort` khai ở `.claude/agents/*.md` | không ghi ở sổ nào; meta subagent của host chỉ có `effort` ở 9/914 tệp | transcript (trường `effort` mỗi dòng) | chỉ script ngoài repo |
| Lý do giao việc | bảng topology LOOP-ORCH-020/024, `escalated` ở `loop status` | không có trường lý do có cấu trúc (khai sẵn / chuyển cấp / override); mô tả giao việc là văn bản tự do | — | — |
| Cohort đỏ/huỷ/retry/review | `outcome` của `cost` (T-5011), `failed_runs`, `needs_3_plus` | cost theo `outcome` = 0 vì không có `cost`; lượt review không có chi phí | `runs.jsonl`, sổ lát | `loop stats`, `xt_flow` |
| Quan sát nén | `compactions.jsonl` (T-5230, SPEC-uacm §2) | 6/14 bản ghi `ctx_before`, `hit_since_prev` = `unknown` do `over_byte_cap` (trần 8 MiB, `xt_compact.BYTE_CAP`) | PreCompact | đọc tệp |
| Kích thước tool output | trần output cổng đỏ (T-5039) | không đo kích thước `tool_result` theo tool ở đâu cả | transcript | chỉ script ngoài repo |
| Đọc lặp tệp | — | không có số | transcript | chỉ script ngoài repo |
| Chi phí host tự khai | dòng `cost-state` (`totalCostUSD`) trong transcript phiên chính | không đối chiếu được với ước tính (§2.6) | transcript | chỉ script ngoài repo |

Cấu hình agent thật (`.claude/agents/*.md`): `executor` sonnet/120 lượt · `executor-deep` opus/medium/160 · `executor-mech`
haiku/40 · `explore` haiku/40 · `researcher` sonnet/80 · `reviewer` opus/high/120 · `reviewer-alt` opus/xhigh/120 ·
`acceptance-author` sonnet/80. Mẫu đo T-5224 (PLAN UACM) không để lại script trong `scripts/`.

## 2. Số đo

### 2.1 Theo vai (toàn bộ 966 agent chạy)

| Vai | Chạy | Lượt | cache_read | ghi 5 phút | ghi 1 giờ | out (thinking) | Tổng token | Trúng cache | USD ước tính |
|---|---|---|---|---|---|---|---|---|---|
| executor-deep | 205 | 23.337 | 3,922 B | 119,7 M | 0 | 17,2 M (6,4 M) | 4,059 B | 0,9704 | 1.727,8 (39,0 %) |
| reviewer-alt | 327 | 17.552 | 2,074 B | 66,0 M | 0 | 25,2 M (16,9 M) | 2,165 B | 0,9692 | 1.220,8 (27,5 %) partial |
| phiên chính | 52 | 16.040 | 4,955 B | 0 | 41,4 M | 9,6 M (2,2 M) | 5,006 B | 0,9917 | 1.138,7 (25,7 %) partial |
| agent trong workflow | 221 | 1.775 | 0,222 B | 10,0 M | 0 | 2,3 M | 0,234 B | 0,9567 | 148,8 partial |
| general-purpose | 22 | 1.912 | 0,230 B | 7,9 M | 0 | 0,9 M | 0,239 B | 0,9668 | 106,6 |
| executor | 74 | 2.335 | 0,109 B | 8,8 M | 0 | 1,3 M | 0,119 B | 0,9257 | 45,4 (1,0 %) |
| reviewer | 33 | 984 | 0,054 B | 2,6 M | 0 | 0,6 M | 0,057 B | 0,9540 | 35,0 |
| researcher | 18 | 216 | 9,5 M | 1,3 M | 0 | 0,3 M | 11,1 M | 0,8839 | 7,2 |
| executor-mech | 4 | 97 | 3,8 M | 0,3 M | 0 | 0,07 M | 4,2 M | 0,9214 | 0,12 |
| explore (+ Explore có sẵn) | 2 | 59 | 3,9 M | 0,1 M | 0 | 0,04 M | 4,1 M | — | 0,98 |
| **Tổng** | **966** | **64.376** | **11,587 B** | **217,2 M** | **41,4 M** | **57,6 M (27,1 M)** | **11,904 B** | **0,9782** | **4.435,7 partial** |

- Tỉ lệ trúng theo mẫu số SPEC §2.6: `sum(cr) / sum(in + cr + cw5 + cw1h)` = 11.587.486.326 / 11.846.223.328 = **0,9782**.
  Token vào thường (`in`) chỉ 164 nghìn — gần như mọi token vào đều qua cache.
- **USD theo lớp** (phần định giá được): đọc cache 2.013 (45,4 %) · ghi 5 phút 1.052 (23,7 %) · ghi 1 giờ 262 (5,9 %) ·
  ra 1.107 (25,0 %) · vào thường 0,5. Trúng cache 97,8 % nhưng đọc cache vẫn là khoản lớn nhất, ghi cache là 29,6 %.
- **TTL ghi cache tách theo vai**: phiên chính ghi 100 % loại 1 giờ; mọi subagent ghi 100 % loại 5 phút.
- Theo model: Opus 5.5 8,30 B token, 3.554 USD (80 % phần định giá); Sonnet 5.5 2,69 B, 441; Fable 5.2 0,70 B, 439;
  Haiku 5.5 5,9 M, 0,22.

### 2.2 Phân bố mỗi agent chạy (token tổng; USD ước tính; lượt API)

| Vai | n | Token trung vị | p90 | max | USD trung vị / p90 | Lượt trung vị / p90 |
|---|---|---|---|---|---|---|
| phiên chính | 52 | 29,0 M | 155,2 M | 1.426 M | 5,90 / 41,06 | 157 / 633 |
| executor-deep | 205 | 12,66 M | 46,09 M | 131,7 M | 6,06 / 17,24 | 103 / 203 |
| reviewer-alt | 326 | 5,28 M | 14,52 M | 49,0 M | 3,24 / 7,76 | 51 / 88 |
| general-purpose | 22 | 5,27 M | 15,84 M | 66,0 M | 2,49 / 6,32 | 59 / 139 |
| reviewer | 33 | 1,20 M | 3,19 M | 9,1 M | 0,85 / 1,63 | 28 / 46 |
| executor | 74 | 1,00 M | 4,13 M | 7,9 M | 0,49 / 1,18 | 26 / 62 |
| executor-mech | 4 | 0,94 M | 1,25 M | 1,2 M | 0,03 / 0,03 | 23 / 30 |
| researcher | 18 | 0,27 M | 1,49 M | 1,7 M | 0,26 / 0,78 | 8 / 26 |

Một `executor-deep` chạy trung vị tốn **12,6× token, 12,4× USD** của một `executor` (mẫu khác nhau về độ khó, không so cùng
việc). Phiên có subagent: 33/52, số subagent mỗi phiên trung vị 12, p90 49, max 298.

**10 chạy tốn nhất** (USD ước tính): 7 phiên chính (337,1 · 161,2 · 78,3 · 69,6 · 48,8 · 41,1 · 37,7; model chủ đạo Opus 5.5
ở 5, Sonnet 5.5 ở 2) và 3 `executor-deep` (44,3 · 36,5 · 36,0; Opus 5.5, effort dòng `high`). Phiên chính lớn nhất: 1,43 B
token, 2.827 lượt.

Theo tuần (USD ước tính, ngày bắt đầu chạy): W44 201 · W45 667 · W46 271 · W47 1.534 · W48 542 · W49 820 · W50 399.

### 2.3 Effort và model thực tế so với khai báo

| Vai | Khai trong `.claude/agents` | Trường `effort` trên dòng assistant của transcript (số dòng) |
|---|---|---|
| executor-deep | opus / medium | high 30.217 (64,8 %) · medium 16.397 |
| reviewer-alt | opus / xhigh | max 25.859 (69,3 %) · xhigh 7.492 · high 3.982 |
| reviewer | opus / high | high 1.063 · medium 708 |
| executor | sonnet / — | medium 4.187 · high 117 |

Model theo lượt API khớp khai báo ở `executor-deep` (100 % Opus 5.5), `executor` (100 % Sonnet 5.5), `executor-mech`/
`explore` (Haiku 5.5); `reviewer-alt` có 1.375 lượt Fable 5.x và 148 lượt Opus 4.8. Ý nghĩa
chính xác của trường `effort` trên dòng transcript **chưa xác minh** từ tài liệu host; nếu đúng là effort áp dụng thì
`executor-deep` và `reviewer-alt` chạy cao hơn khai báo phần lớn thời gian. Thinking chiếm 47,1 % token ra toàn bộ, 67,1 %
ở `reviewer-alt`.

### 2.4 Tool output và đọc lặp

- 79.765 `tool_result`, 333,97 triệu ký tự. Bash 89,0 % (58.386 kết quả; trung vị 487, p90 4.274 ký tự; 1.631 kết quả
  > 10 nghìn), Read 9,5 % (5.689; trung vị 2.398, p90 15.230; 882 > 10 nghìn), WebFetch 0,7 %.
- 7 kết quả > 1 triệu ký tự chiếm 202,7 triệu (60,7 %) — kích thước **ghi trong transcript**; phần thật sự vào context
  chưa xác minh (host có thể cắt hoặc lưu ra tệp trước khi gửi). Bỏ 7 kết quả đó: phần 10 nghìn – 1 triệu ký tự là 48,3 triệu / 131,3
  triệu (36,8 %). Phiên chính: 94,8 % ký tự tool_result nằm ở kết quả > 10 nghìn; subagent: 37,7 %.
- `Read` trong repo: 3.660 lần, 2.023 cặp (agent chạy, tệp) khác nhau → **1.637 lần đọc lại cùng tệp trong cùng một agent
  (44,7 %)**: phiên chính 54,3 %, `executor-deep` 46,7 %, `reviewer-alt` 40,8 %, `executor` 25,0 %. Tệp đọc lại nhiều nhất:
  `scripts/xt.py` 453, `.claude/hooks/guard.py` 433, `CHANGELOG.md` 83, `scripts/install.py` 58, `tests/test_hooks.py` 52,
  `docs/ops/AUDIT-STATUS.md` 45. Đếm cả đọc phân trang (`offset`/`limit`) của tệp lớn — một phần là đọc hợp lệ từng đoạn,
  chưa tách. 2.033 lần `Read` ngoài repo bị bỏ khỏi đếm.

### 2.5 Sổ của khung

- `loop stats --all`: 181 task, 221 lượt Gate (10 đỏ), xanh lần đầu 96,1 %, giao việc 6,6 % (12/181), chuyển cấp 0,
  thời gian tới xanh trung vị 0 giờ, P95 0,35 giờ. Trong cùng thời kỳ transcript có 205 lượt `executor-deep` và 327 lượt
  `reviewer-alt` — **sổ vòng không thấy phần lớn chi phí subagent** (audit, review, chạy ngoài `loop record`).
- `xt_flow`: `cost_usd_per_slice` `null` + `no_source`; `cache_tokens`, `cache_hit_rate` `null` + `no_events`;
  `cost_observations.recorded_cost_ids` 0.
- Nén: 14 lần (đều `auto`); 8 có `ctx_before` từ 222.742 đến 366.793 token (trung vị 327.048), `hit_since_prev` 0,990–
  0,996; 6 `unknown` (`over_byte_cap`).
- Host tự khai `totalCostUSD` ở 41 phiên chính: tổng 2.365,9; ước tính của tài liệu cho cùng 41 phiên: 1.063,8 (chỉ phiên
  chính) hoặc 4.008,3 (gồm subagent). Không khớp cách nào; host tính phạm vi/giá nào **chưa xác minh** — không dùng số host
  làm tiền thật.

## 3. Khoảng trống đã xác nhận

1. **Sổ chi phí rỗng**: hợp đồng đủ (SPEC-slice-ledger §2.3–2.8) nhưng 0 sự kiện `cost`; mọi KPI chi phí của kế hoạch là
   `no_source`. Không có lệnh nhập usage từ transcript theo `message.id` (§2.6 đã định nghĩa cách gộp).
2. **Attribution main/subagent và task**: transcript tách được vai (tệp meta `agentType`), không trùng `message.id` giữa cha
   và con, kết quả tool `Agent` ở phiên cha chỉ 3/616 mang `usage` — tức là không cộng trùng nhưng cũng không có tổng ở
   cha. Không có liên kết agent chạy → task/PR/lát.
3. **Effort thực tế không được ghi**: meta host gần như trống `effort` (9/914); trường dòng cho thấy lệch khai báo (§2.3).
4. **Lý do giao việc**: không có trường có cấu trúc; `escalated` = 0 trong khi có 205 lượt `executor-deep`, nên deep đang
   được khai sẵn hoặc gọi ngoài vòng — không phân biệt được.
5. **Cohort đỏ/huỷ/retry/review**: `outcome` chỉ có khi có `cost`; 7 subagent `stoppedByUser`, 1 `revived` không nối được
   với task.
6. **Tool output lớn**: không công cụ nào đo; Bash là 89 % ký tự.
7. **Đọc lặp**: 44,7 % `Read` trong repo là đọc lại; chưa đo.
8. **Quan sát nén mất số ở phiên dài**: 43 % bản ghi `unknown` vì trần 8 MiB đọc từ đầu tệp.

## 4. Chưa đo được

Chi phí tiền thật (thuê bao vs API); chi phí theo task nghiệm thu (thiếu liên kết, §3.2); lý do dispatch (chỉ có văn bản tự
do, không đọc theo quy tắc riêng tư); phần tool output thật sự vào context; wall time theo vai; chất lượng (lỗi lọt, rework)
gắn với chi phí; so sánh có đối chứng giữa tầng.

## 5. Đề xuất thứ tự ưu tiên (đề xuất, không quyết)

1. **CE-02 trước mọi pilot**: nhập usage transcript vào sổ lát theo §2.6 (`cost_id` = `message.id`, `scope`, vai, model,
   effort dòng) và nối agent chạy với task — không có nó thì §3.1, 3.2, 3.4 vẫn `no_source`. Kèm nới cách đọc của
   `xt_compact` (đọc đuôi thay vì từ đầu) để hết `over_byte_cap` — chỉ đề xuất, cần SPEC.
2. **`executor-deep`** (39 % USD ước tính, trung vị 12,7 M token/chạy, effort dòng `high` ở 65 % dù khai `medium`): xác minh
   ý nghĩa trường effort rồi mới xét routing (CE-04) — có thể là cấu hình, không phải phân tầng.
3. **`reviewer-alt`** (27,5 %, 67 % token ra là thinking, effort dòng `max` 69 %): đo lại sau D-780 (từ 2026-12-10) trước khi
   đổi; W50 còn 112 USD.
4. **Ghi cache 5 phút ở subagent** (1.052 USD, 23,7 %): mỗi subagent dựng lại prefix; giảm số subagent mỗi việc và giữ
   handoff tối thiểu (CE-05) trước khi nghĩ tới TTL.
5. **Đọc lặp `scripts/xt.py`, `guard.py`** và tool output Bash lớn: CE-05, sau khi có số theo task.

Tái lập: chạy lại hai lệnh ở §0 trên worktree chính và một script stdlib cùng quy tắc trích ở §0 (gộp `message.id`, chỉ
trường số). Mọi số trên là tổng gộp; không lưu transcript hay dữ liệu thô trong repo.
