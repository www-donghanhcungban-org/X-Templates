# PLAN — Hiệu quả chi phí agent: đo trước, rồi phân tuyến, context, trần lượt (CE-01…06 mở, CE-07/08 chờ ngân sách)

> Duyệt D-789 (phiên chính tự duyệt, ADR-0008; chủ repo yêu cầu 2026-12-11 "nghiên cứu thêm và tối ưu rồi triển khai luôn"). Gốc: [kế hoạch CE](../../research/2026-12-11-agent-cost-efficiency-plan.md) · số đo thật [CE-01](../../research/2026-12-11-ce01-measurement-inventory.md) · dữ kiện nguồn sống [giá, cache, cấu hình subagent](../../research/2026-12-11-agent-cost-live-facts.md). Spec nằm ở [SPEC-slice-ledger](../specs/SPEC-slice-ledger.md) và [SPEC-uacm](../specs/SPEC-uacm.md): task đầu của chuỗi (T-5502) bổ sung spec trước khi viết mã.

## Mục tiêu

- Có **số trong sổ** để quyết: sổ lát hiện 0 sự kiện `cost` trên 63 lát nên `cost_usd_per_slice` là `no_source`; số đo CE-01 phải lấy từ 966 tệp transcript bằng script rời. Đưa usage thật vào sổ, nối lần chạy agent với task, rồi mới đổi phân tuyến, context, trần lượt.
- Điểm nóng theo CE-01 (chi phí ước tính, mẫu một chủ trong sáu tuần, không đối chứng): executor-deep 39,0 %, reviewer-alt 27,5 %, phiên chính 25,7 %, executor 1,0 %; subagent ghi 100 % cache 5 phút; `effort` trong transcript lệch `effort` khai báo (executor-deep `high` 64,8 % khi khai `medium`; reviewer-alt `max` 69,3 % khi khai `xhigh`); 44,7 % lần Read trong repo là đọc lại cùng tệp trong một agent; bảy kết quả tool trên một triệu ký tự chiếm 60,7 % ký tự tool output.
- Mục tiêu giả thuyết (không cam kết): chi phí trên task nghiệm thu ≤ 85 % baseline (pilot 1), stretch ≤ 65 %, chất lượng giữ nguyên (Gate xanh lần đầu không giảm quá 5 điểm, không lỗi critical mới).
- Mọi hành vi mới **opt-in, mặc định tắt** đến khi đạt tiêu chí; thiếu dữ kiện thì giữ hành vi cũ. Không đổi quyền, Gate, FIFO, D-780/D-781, audit cuối pha.

## Ngân sách

- CE-02…06 chỉ dùng dữ liệu cục bộ và fixture tổng hợp; **không tiêu ngân sách ngoài**, không chạy benchmark trả phí. CE-07 (paired benchmark) và CE-08 (đổi mặc định) cần chủ duyệt trần USD/token/giờ và cohort trước khi mở; chưa mở ở PLAN này (`loop defer` khi tới).
- Số vòng `--single-session` = max(40, 8 × task chưa làm). `XT_RECORD_TIMEOUT` 1800 cho Gate thường; `loop verify` chạy nhóm Gate song song (T-5335, `XT_VERIFY_JOBS`).
- Tối đa 2 việc nặng cùng lúc, `files:` đôi một không giao; mỗi PR nháp, chỉ PR số nhỏ nhất `ready` (`LOOP-STOP-031`).

## Hạn

Không có hạn thật. Hạn trong sổ audit áp trước (2026-12-15, 2026-12-31, 2027-01-21).

## Quyền riêng tư và ràng buộc dữ liệu

Chỉ đọc usage, tên model/tool, độ dài kết quả tool, mã agent và `T-NNNN` trích từ mô tả giao việc. **Không** lưu hay chép nội dung hội thoại, prompt, tool output, đường dẫn ngoài repo, token xác thực, ID phiên thô vào repo. Dữ liệu động ở nơi Git bỏ qua. Định dạng transcript của host là nội bộ và đổi giữa các bản: bộ đọc chịu trường thiếu, ghi phiên bản host, thiếu thì `unknown`, mẫu số 0 thì "chưa đo", không phải 0.

## Ủy quyền production

- grant: payments | mode=sandbox | max_per_txn=0 | refund=false
- grant: data_delete | hard_delete=false | max_rows=100
- grant: data_export | pii=false | max_rows=10000
- grant: outbound_messages | live=false | max_per_hour=0
- grant: auth_crypto | custom_crypto=false
- grant: secrets | read_values=false

Mọi pilot dùng repo tạm và adapter giả; không nâng dòng `grant` nào.

## Task

- [x] `T-5501` CE-01 kiểm kê đo: bảng trường chi phí hiện có và còn thiếu, số đo thật theo vai, model, lớp cache, đọc lặp, tool output lớn, khoảng trống đã xác nhận (nguồn: research/2026-12-11-ce01-measurement-inventory.md; files: research/2026-12-11-ce01-measurement-inventory.md, research/2026-12-11-agent-cost-live-facts.md; exec: self) — Gate: `python3 scripts/check-links.py && python3 scripts/xt.py validate`
- [ ] `T-5502` CE-02 đưa usage thật vào sổ lát và nối lần chạy agent với task. Bổ sung SPEC-slice-ledger trước (nguồn `transcript`, đơn vị đếm `message.id` để không đếm trùng, lớp cache 5 phút và 1 giờ, provenance `measured`/`estimated`/`unknown`, vai và model thật của từng lần chạy, `effort` ghi trong transcript tách khỏi effort khai báo, mã agent, `T-NNNN` trích từ mô tả giao việc). Mô-đun mới `scripts/xt_cost_ingest.py` (stdlib, không tăng `xt.py`; đăng ký install/pack nếu dự án đích dùng) đọc transcript chính và `subagents/*.jsonl`, chỉ trường usage, model, effort, tên tool, độ dài kết quả tool; ghi sự kiện `cost` vào sổ lát; lệnh dán vào `loop stats`/`slice` hiện có. Thử một probe có kiểm soát để xác định `effort` trong transcript nghĩa là gì (khai báo, mức phiên hay mức thực chạy) và ghi vào SPEC. Kiểm: đếm không trùng, thiếu trường, host đổi định dạng, mẫu số 0, không rò nội dung (fixture tổng hợp có chuỗi mồi không được xuất hiện ở đầu ra), 100 % dòng và nhánh (sau: T-5501; nguồn: research/2026-12-11-ce01-measurement-inventory.md; files: docs/specs/SPEC-slice-ledger.md, scripts/xt_cost_ingest.py, scripts/xt_slice.py, scripts/install.py, scripts/xt_pack.py, xt.yaml, tests/test_cost_ingest.py, tests/test_slice_ledger.py, tests/test_pack.py, tests/test_install.py, tests/shard-weights.json, README.md, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_cost_ingest tests.test_slice_ledger tests.test_slice_ledger_e2e tests.test_docs_budget tests.test_pack tests.test_install`
- [ ] `T-5503` CE-03 baseline A và bản đồ điểm nóng từ sổ lát: báo cáo máy sinh (không tay) tách chi phí theo vai, model, lớp cache, nguyên nhân dùng tầng sâu (khai sẵn, chuyển cấp, ghi đè, chưa biết), số lượt, trung vị và p90, độ phủ; lấy ≥ 2 vòng so sánh được; nêu rõ tiền thật chưa biết (thuê bao hay API). Ghi `docs/ops/COST-BASELINE.md` bằng bộ sinh, kiểm bằng mẫu số như T-5402 (sau: T-5502, T-5402; nguồn: research/2026-12-11-agent-cost-efficiency-plan.md; files: scripts/xt_eng/cost_baseline.py, docs/ops/COST-BASELINE.md, tests/test_cost_baseline.py, xt.yaml, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_cost_baseline tests.test_engineering_baseline`
- [ ] `T-5504` CE-04 phân tuyến, giai đoạn quan sát: ghi lý do phân tầng có cấu trúc vào đường giao việc hiện có (cơ học có mẫu và Gate, thường rõ SPEC, sâu khi khó hoặc bất định hoặc rủi ro cao hoặc chuyển cấp hợp lệ), tách "sâu khai sẵn" khỏi "chuyển cấp" và "ghi đè", không đổi verdict. Đo trên sổ T-5502: tỷ lệ sâu và phần có thể hạ tầng theo luật hiện hành; chỉ đề xuất đổi mặc định khi có số (sau: T-5503; nguồn: ADR-0029, ADR-0061; files: framework/11-autonomous-loop/orchestration-and-subagents.md, scripts/xt_cost_ingest.py, tests/test_cost_ingest.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_cost_ingest tests.test_docs_budget`
- [ ] `T-5505` CE-05 context tối thiểu cho giao việc: mẫu giao việc chỉ gồm task/SPEC/Gate, phạm vi tệp, diff hoặc bằng chứng, giả thuyết đã loại, lý do chọn tầng; chỉ dẫn "không đọc lại tệp đã đọc trong cùng agent trừ phân trang" ở nguồn agent; log dài lưu cục bộ và trả tóm tắt có exit code, số dòng bị cắt, cách truy xuất; đo đọc lặp và tool output lớn trước và sau trên cùng fixture (sau: T-5503; nguồn: research/2026-12-11-ce01-measurement-inventory.md; files: .claude/agents/executor.md, .claude/agents/executor-deep.md, .claude/agents/executor-mech.md, framework/11-autonomous-loop/orchestration-and-subagents.md, tests/test_cost_ingest.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_cost_ingest tests.test_model_tiers tests.test_codex_harness tests.test_docs_budget`
- [ ] `T-5506` CE-06 thử trần lượt và effort theo biến riêng, opt-in, tắt mặc định: executor 120→60 và executor-deep 160→80 (`maxTurns`), `effort` thấp hơn một bậc cho việc cơ học; chạm trần trả trạng thái chưa xong kèm diff, bằng chứng, giả thuyết, không tự khởi động lại; cùng lỗi giữ luật dừng hiện hành; mirror agent sinh bằng công cụ, không sửa tay. Chỉ cấu hình và test, không chạy benchmark trả phí (sau: T-5504, T-5505; nguồn: research/2026-12-11-agent-cost-live-facts.md; files: .claude/agents/executor.md, .claude/agents/executor-deep.md, framework/11-autonomous-loop/orchestration-and-subagents.md, tests/test_model_tiers.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_model_tiers tests.test_codex_harness tests.test_docs_budget`
