---
title: Dữ kiện nguồn sống cho tối ưu chi phí agent — giá, cache, cấu hình subagent, giảm context, trần ngân sách
kind: research
updated: 2026-12-11
---

# Dữ kiện nguồn sống cho tối ưu chi phí agent (xác minh 2026-12-11)

> Đầu vào cho [kế hoạch hiệu quả chi phí agent](2026-12-11-agent-cost-efficiency-plan.md) (P2: xác minh từ nguồn sống, ghi ngày). Chỉ tài liệu chính thức Anthropic: `platform.claude.com/docs` (API) và `code.claude.com/docs` (Claude Code), đọc bằng công cụ fetch trả nội dung đã qua model tóm tắt nên **con số dùng làm luật phải đối chiếu lại bằng mắt trước khi ghi vào SPEC/ADR**. Không có dữ kiện nào thuộc dự án hay người dùng. Giá có `as_of` 2026-12-11; ghi vào SPEC phải kèm nguồn và ngày như SPEC-slice-ledger đòi.

## 1. Giá API (USD / triệu token) và lớp cache

Nguồn: <https://platform.claude.com/docs/en/about-claude/pricing>, ID model theo <https://platform.claude.com/docs/en/models/overview>.

| Model | Input | Ghi cache 5m | Ghi cache 1h | Đọc cache | Output |
|---|---|---|---|---|---|
| Fable 5.2 (`claude-fable-5-2`) | 8 | 10 | 16 | 0,20 | 40 |
| Opus 5.5 (`claude-opus-5-5`) | 4 | 5 | 8 | 0,20 | 20 |
| Sonnet 5.5 (`claude-sonnet-5-5`) | 2 | 2,50 | 4 | 0,10 | 10 |
| Haiku 5.5 (`claude-haiku-5-5`), prompt ≤ 100K | 0,10 | 0,125 | 0,20 | 0,01 | 0,50 |
| Haiku 5.5, prompt > 100K (mỗi request tính riêng, gồm token cache) | 0,50 | 0,625 | 1 | 0,05 | 2,50 |

- Quy tắc nhân: ghi 5m = 1,25× input, ghi 1h = 2×, đọc cache = 0,1× với đa số model; ngoại lệ 0,025× (Fable 5.2) và 0,05× (Opus 5.5, Sonnet 5.5). Hoà vốn: cache 5m sau 1 lần đọc, cache 1h sau 2 lần đọc.
- Tỉ lệ giữa các tầng trên cùng cache đọc: Opus 5.5 ≈ 2× Sonnet 5.5; Fable 5.2 ≈ 2× Opus 5.5 ở input và output. Input không cache của Fable 5.2 gấp 4× Sonnet 5.5.
- Batch giảm 50 % input và output (cộng dồn với cache); fast mode đắt gấp đôi (Fable 5.2 16/80, Opus 5.5 8/40), không dùng được cùng Batch. `inference_geo: "us"` nhân 1,1×. Tokenizer từ Claude 4.7 trở đi tạo thêm khoảng 30 % token trên cùng văn bản.
- Cache mặc định 5 phút, làm mới miễn phí mỗi lần dùng; 1 giờ qua `cache_control: {"type":"ephemeral","ttl":"1h"}`, mục TTL dài đứng trước mục TTL ngắn.

Claude Code ([prompt-caching](https://code.claude.com/docs/en/prompt-caching)): TTL 1h mặc định chỉ cho hội thoại **chính** khi dùng gói subscription còn hạn mức; API key hoặc nhà cung cấp đám mây là 5m. **Subagent, compaction, workflow, teammate, fork, tiêu đề phiên mặc định 5m.** Biến chỉnh: `CLAUDE_CODE_PROMPT_CACHE_TTL`/`promptCacheTtl` (hội thoại chính), `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`/`subagentPromptCacheTtl` (phần còn lại), `ENABLE_PROMPT_CACHING_1H=1` (cả hai), `FORCE_PROMPT_CACHING_5M=1` (ép 5m, ưu tiên cao nhất); frontmatter subagent có `experimental.cacheTtl` (`5m`/`1h`, từ v2.1.248).

## 2. Claude Code: cấu hình subagent và nguồn usage

Nguồn: [sub-agents](https://code.claude.com/docs/en/sub-agents), [model-config](https://code.claude.com/docs/en/model-config), [agent-sdk/subagents](https://code.claude.com/docs/en/agent-sdk/subagents), [costs](https://code.claude.com/docs/en/costs), [agent-sdk/cost-tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking).

| Dữ kiện | Giá trị |
|---|---|
| `model` frontmatter | `sonnet`, `opus`, `haiku`, `fable`, ID đầy đủ hoặc `inherit`; mặc định theo hội thoại sinh ra nó |
| Thứ tự chọn model subagent | (1) tham số `model` mỗi lần gọi (chỉ alias) → (2) trường `model` trong định nghĩa → (3) `CLAUDE_CODE_SUBAGENT_MODEL` → (4) model hội thoại chính. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (v2.1.257) ép mọi subagent, bỏ qua trường `model` |
| `effort` frontmatter | `low`/`medium`/`high`/`xhigh`/`max`. Không có thì: `CLAUDE_CODE_EFFORT_LEVEL` → effort cha → `CLAUDE_CODE_SUBAGENT_EFFORT`; cùng model chính thì chạy ở mức phiên |
| `maxTurns` | chạm trần → đầu ra đánh dấu "partial" (v2.1.246), resume được |
| Trường khác | `background`, `isolation: worktree`, `autoCompactWindow` (≥ 100000, v2.1.296), `omitClaudeMd`, `permissionMode`, `memory`, `skills`, `experimental.cacheTtl`; trường lạ bị bỏ qua im lặng |
| Độ sâu lồng, đồng thời | mặc định tối đa 3 tầng (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, `1` = tắt lồng); ≥ 20 subagent cùng lúc (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`) |
| Thinking | subagent kế thừa cấu hình phiên chính, không chỉnh riêng |
| Usage theo subagent ở CLI | tài liệu không mô tả bảng chi phí riêng từng subagent; có `/usage` (khối Attribution gán tỷ lệ cho skill/subagent/plugin/MCP, khối Session có `Usage by model`); dòng `Prompt cache (main)` chỉ tính hội thoại chính, **không gồm subagent** |
| Usage theo subagent ở SDK | `modelUsage` chia theo model (gồm subagent): input, output, cache read, cache creation, `costUSD`, `costBasis`; `usage` **không** tính token trong subagent; thông điệp trong subagent có `parent_tool_use_id`; USD là ước tính phía client |
| Tách cache 5m/1h | `usage.cache_creation.ephemeral_5m_input_tokens` / `ephemeral_1h_input_tokens` |
| Transcript JSONL | chính: `~/.claude/projects/<project>/<session>.jsonl`; subagent: `…/<session>/subagents/agent-<id>.jsonl` + `.meta.json`; xoá sau `cleanupPeriodDays` (mặc định 30). **Tài liệu nói định dạng là nội bộ, đổi giữa các bản** — bộ đọc phải chịu trường thiếu |

## 3. Giảm context phía host và API

| Tính năng | Giá trị chính | Nguồn |
|---|---|---|
| Tool-result clearing (context editing) | `clear_tool_uses_20250919`, beta `context-management-2025-06-27`; mặc định `trigger` 100.000 input token, `keep` 3 cặp gần nhất; xoá làm mất cache tiền tố nên đặt `clear_at_least` | [context-editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) |
| Compaction phía server | `compact_20260112`, beta `compact-2026-01-12`, `trigger` mặc định 150.000 (tối thiểu 50.000), `pause_after_compaction`, `instructions`; cộng usage qua `usage.iterations` | [compaction-threshold](https://platform.claude.com/docs/en/build-with-claude/compaction-threshold) |
| Compaction theo yêu cầu | beta `compact-2026-09-04`, giữ nguyên văn các lượt gần nhất, chạy nền | [compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) |
| Memory tool | `memory_20250818`, chạy phía client, dùng được cùng context editing | [memory-tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool) |
| Prompt caching tự động | một `cache_control` top-level, breakpoint dời theo hội thoại; ngưỡng tối thiểu 512 token (họ 5.x); khớp tiền tố tuyệt đối; request song song trượt cache; đổi định nghĩa tool mất toàn bộ cache | [prompt-caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) |
| Hành vi cache trong Claude Code | mỗi model có cache riêng (đổi model là mất cache); đổi effort giữa phiên mất cache trừ Fable 5.1+, Opus 5.5, Sonnet 5.5, Haiku 5.5; `/compact` và auto-compact xây lại cache | [prompt-caching (Claude Code)](https://code.claude.com/docs/en/prompt-caching) |
| Auto-compact Claude Code | cửa sổ 1M gốc: `auto` = 400K, compact ≈ 367K; cấu hình `/autocompact`, `autoCompactWindow` (≥ 100K), `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, hoặc từng subagent | [model-config](https://code.claude.com/docs/en/model-config) |

## 4. Chọn model và effort

- Effort tác động lên **mọi token đầu ra** (văn bản, tham số tool, thinking); effort thấp gộp thao tác vào ít tool call hơn; là tín hiệu hành vi, không phải trần cứng ([effort](https://platform.claude.com/docs/en/build-with-claude/effort)). `xhigh` dành cho tác vụ dài có ngân sách hàng triệu token; `max` thường đắt hơn `xhigh` mà lợi ích nhỏ.
- Khuyến nghị API: Opus 5.5 mặc định `medium`; Sonnet 5.5 cho coding agentic đã đặc tả rõ bắt đầu `medium`, tác vụ khó/dài `high`; Haiku 5.5 bắt đầu `medium` (`low` dễ bỏ bước kiểm trong prompt agent dài); Fable 5.2 bắt đầu `high`, lên `xhigh` chỉ khi đo được lợi ích, xuống thấp khi eval giữ được chất lượng. Mức `low` được mô tả là hợp cho việc kiểu subagent.
- Trang giá ("Use appropriate models") khuyên bắt đầu Opus 5.5, rồi thử effort thấp hơn, Sonnet 5.5 hoặc Haiku 5.5 và **so chi phí trên mỗi tác vụ hoàn thành**; Claude Code ([costs](https://code.claude.com/docs/en/costs)): Opus cho coding nhiều bước, Sonnet cho việc nhẹ phạm vi rõ, subagent đơn giản `model: haiku`.
- Không tắt được thinking trên Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable ở Claude Code.
- **Chưa khớp**: trang API ghi Fable 5.2 và Sonnet 5.5 mặc định `high`; bản tóm tắt trang model-config của Claude Code ghi cả bốn model mặc định `medium` trong Claude Code. Cần đọc lại bảng "Effort levels" ở model-config trước khi dùng làm luật.

## 5. Trần ngân sách

| Cơ chế | Hành vi | Nguồn |
|---|---|---|
| `--max-budget-usd` / `maxBudgetUsd` | chỉ print mode; dừng khi **ước tính** chạm trần (có thể vượt); chi phí subagent tính vào; chạm trần thì spawn subagent mới thất bại `Budget limit reached`, subagent nền bị dừng; SDK: subtype `error_max_budget_usd` | [cli-reference](https://code.claude.com/docs/en/cli-reference), [cost-tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking) |
| `--max-turns` / `maxTurns` | CLI print mode không giới hạn mặc định; subagent: partial + resume | cli-reference, sub-agents |
| Task budget (API) | `output_config.task_budget`, beta `task-budgets-2026-03-13`, tối thiểu 20.000 token, **chỉ là gợi ý cho model, không phải trần cứng**; **không hỗ trợ trong Claude Code** | [task-budgets](https://platform.claude.com/docs/en/build-with-claude/task-budgets) |
| Trần cấp tổ chức | workspace spend limits (Console), usage credits kèm spend limit (Team/Enterprise) | costs |

## 6. Điều chưa xác minh và cảnh báo

- Chưa xác minh: lệnh `/cost` còn tồn tại hay gộp vào `/usage`; **danh sách trường usage trong JSONL** (đọc thẳng một transcript cục bộ là cách duy nhất, xem CE-01); hành vi khi `--max-turns` của phiên chính chạm trần; phần cuối các trang prompt-caching (56K ký tự), compaction-threshold ("Current limitations"), context-editing (2,7K ký tự); compaction theo yêu cầu; session budgets của Managed Agents.
- Context editing, compaction, task budgets là **beta** (tên header và loại edit có ngày, dễ đổi).
- Giá USD của Claude Code/SDK là ước tính cục bộ; trần `--max-budget-usd` dựa trên ước tính đó.
- Chi phí ẩn khi đổi cấu hình giữa phiên: đổi model, effort (trên một số model), fast mode hay tập tool/MCP làm mất cache; `/compact` sau thời gian rảnh lớn hơn TTL xử lý lại toàn bộ lịch sử như input không cache.

## 7. Ý nghĩa cho các lát CE (nhận định, chưa quyết)

- Cache của subagent mặc định 5m còn hội thoại chính có thể 1h: loop chờ subagent chạy nền lâu hơn 5 phút khiến cache subagent nguội; giá ghi 1h = 2× nên chỉ lợi khi ≥ 2 lần đọc lại trong giờ → biến `subagentPromptCacheTtl` là ứng viên pilot riêng cho CE-06, đo trước.
- Chênh giá giữa tầng (Opus 5.5 gấp 2× Sonnet 5.5 mọi lớp, Fable 5.2 gấp 2–4× Opus 5.5) làm phân tuyến executor-deep → executor là đòn lớn nhất đã có số; effort thấp hơn trong cùng model rẻ hơn mà **không mất cache** ở các model 5.5.
- Trần tiền `--max-budget-usd` chỉ dùng được ở `claude -p`; phiên tương tác dùng `maxTurns` theo agent và kỷ luật phiên, không có trần tiền cứng.
- Bộ đọc transcript phải coi định dạng là không ổn định (SPEC-uacm đã có mẫu T-5224): chịu thiếu trường, ghi phiên bản host.
