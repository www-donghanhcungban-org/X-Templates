---
title: Kế hoạch hiệu quả chi phí agent — đo, phân tuyến, context và ngân sách
kind: research
updated: 2026-12-11
---

# Kế hoạch hiệu quả chi phí agent (đề xuất triển khai theo lát)

> Trạng thái: đề xuất trên PR nháp, chưa đăng ký task vào vòng autopilot, chưa đổi mặc định runtime, chưa chạy benchmark trả phí. Căn cứ mã tại `7ed6f6accd7f45754b02858f33085ceedc7c96ec` (2026-12-11). Các nhãn CE-01…08 chỉ là mã ứng viên của tài liệu; khi mở lát thật dùng ID task do repo cấp và quyết định ghi sổ theo quy trình hiện hành.

## 1. Vấn đề và mục tiêu

Quan sát một phiên dài của chủ dự án: tầng thực thi sâu chiếm phần lớn usage subagent, tầng model cao nhất chiếm phần lớn chi phí ước tính, cache chính trúng rất cao nhưng tổng token đọc lại lớn. Đây là tín hiệu ưu tiên điều tra, không phải benchmark có đối chứng. Không lưu ảnh usage, tổng tiền tài khoản, transcript, tên phiên hoặc dữ liệu người dùng trong repo công khai. Chưa biết tỷ lệ usage theo agent là token, lượt hay chi phí; không nhân các tỷ lệ này với tổng USD. Không suy ra context trung bình từ số request main và token gộp main/subagent. Chi phí cache phải tính theo lớp, TTL, nguồn giá và ngày; không lấy cache hit làm đại diện cho hiệu quả kinh tế.

Mục tiêu: cùng workload, cùng tiêu chí nghiệm thu, giảm chi phí trên task nghiệm thu và lượng context phải đọc; không tăng lỗi lọt, không giảm quyền kiểm chứng độc lập. Chỉ số chi phí chuẩn hoá baseline = 100; mục tiêu thử nghiệm 50–65 (giảm 35–50%) là giả thuyết, không phải cam kết. Phân tích nhạy cảm có thể thử chuyển 70% workload đủ điều kiện của tầng sâu xuống tầng mặc định; đây là tham số mô phỏng, không phải chỉ tiêu ép routing. Đo chi phí thật mới quyết định.

## 2. Đối chiếu: giữ nhà hiện tại, không mở việc trùng

| Nhà hiện tại | Dùng lại / khoảng trống cần kiểm |
|---|---|
| [PLAN UACM](../docs/autopilot/PLAN-uacm-2026-11-29.md), [SPEC UACM](../docs/specs/SPEC-uacm.md) | T-5224 mẫu transcript; T-5225/5226 hợp đồng và bất biến; T-5230 quan sát nén/checkpoint; T-5231 giao thức phiên dài, chờ ngân sách chạy thật. Không tạo collector context, checkpoint hay policy nén thứ hai. |
| [SPEC sổ lát](../docs/specs/SPEC-slice-ledger.md) | T-5215, T-5010/5011, T-5228/5229: cost_id, cohort gồm đỏ/huỷ/retry/review, lớp cache, giá có nguồn và ngày, độ phủ. Đo thêm attribution vai và lý do dispatch nếu chưa có; không dựng sổ cost mới. |
| [ADR-0029](../docs/adr/0029-two-executor-tiers-milestone-audit-release-check.md), [ADR-0061](../docs/adr/0061-adaptive-agent-topology.md), [orchestration](../framework/11-autonomous-loop/orchestration-and-subagents.md) | Hai tầng executor, topology mặc định, chuyển cấp, `loop stats` và LOOP-ORCH-020 đã có. Không tạo router thứ hai, không bỏ lần chuyển cấp hợp lệ. |
| [PLAN optimize 26/11 đợt B](../docs/autopilot/PLAN-optimize-2026-11-26-b.md) | T-5039 trần output cổng đỏ; T-5040 giới hạn spawn depth; T-5081 phần hook. Không làm lại; tìm tool output lớn ngoài đường đã xử lý. |
| [ADR-0158](../docs/adr/0158-no-per-pr-review-audit-at-phase-end.md) | D-780 không review từng PR thường, audit cuối pha; D-781 review độc lập PR cực kỳ quan trọng. Giữ cả hai; đo cost vòng đời gồm audit và rework, không chỉ cost trước merge. |
| [PLAN kỹ thuật tất định](../docs/autopilot/PLAN-deterministic-engineering-2026-12-10.md) | T-5401…5428 đã có chương trình 7 lớp; dùng baseline T-5402 và test/property/mutation/E2E theo PLAN đó. Không mở chương trình gate song song. |
| [Nghiên cứu tối ưu token 25/11](2026-11-25-token-cost-and-recent-anthropic.md), [giao thức phiên dài](2026-12-04-long-session-protocol.md) | Kế thừa phương pháp cache-first, đo cùng cohort; xác minh lại giá/khả năng host tại ngày pilot, không ghi cứng TTL/giá theo suy đoán. |

T-5218 (baseline A) và năng lực host T-5220 là phụ thuộc ngoài; đối chiếu trạng thái thực tế trước khi mở benchmark. Tôn trọng thứ tự harden/cổng ký, không chen vào việc có hạn. Nếu khoảng trống đã có task khác khi tái khảo sát, nối vào task đó thay vì cấp ID mới.

## 3. Bất biến

- Giữ ADR-0009: một phiên autopilot đến khi xong. Không tự `/clear`, tạo phiên, reset vòng/timeout/bộ đếm lỗi, cắt ngang task đang chạy hoặc chủ động nén khi chưa đủ điều kiện UACM. Có thể khuyên bắt đầu context mới giữa các nhiệm vụ độc lập **ngoài** vòng đang hoạt động, sau checkpoint hợp lệ và khi chủ động chọn. Không ép nén để tăng cache hit.
- Giữ SPEC/Gate, scope, stop point, quyền, FIFO, giới hạn đồng thời hiện hành, evidence đúng head, D-780/D-781, audit cuối pha và signoff. Không skip test, hạ coverage/lint/typecheck, dùng kết quả test cũ để thay Gate thật.
- Tiền, tài khoản, auth, phân quyền, mật mã, bí mật, dữ liệu thật và các thay đổi rủi ro/bất định đủ điều kiện ADR-0029 không bị ép xuống tầng thấp. `max_same_failure` giữ nguyên; chuyển cấp theo luật hiện tại; không retry vô hạn, không thay evidence.
- Chỉ đọc số đo cục bộ, không lưu nội dung hội thoại/prompt/tool output thô, token xác thực, đường dẫn người dùng, ID phiên thô. Fixture tổng hợp; dữ liệu động trong nơi được Git bỏ qua; không ghi tay state/evidence.
- Lõi stdlib, CPython >= 3.13, giữ trần dòng/byte hiện hành; nếu thêm module thì kiểm installer, pack, typecheck, coverage. Không thay đổi nhà cung cấp hay mở dịch vụ trả phí; benchmark tiêu tiền chỉ chạy sau khi ngân sách được chủ duyệt.
- Mỗi hành vi mới opt-in, mặc định tắt đến khi đạt tiêu chí; thiếu dữ kiện thì giữ hành vi cũ (không tự nhận clean hoặc giảm yêu cầu review). Tách một biến mỗi pilot; đường lùi khôi phục cấu hình cũ không mất bằng chứng.

## 4. Lộ trình ứng viên, phụ thuộc, phạm vi, Gate

Các lệnh Gate ghi dưới đây là dự kiến cho lúc thực thi lát (lệnh hiện hữu khi có thể; test mới ghi rõ sẽ tạo). Kiểm sự tồn tại, phạm vi ghi, trần và cú pháp ở revision thực tế trước khi cấp ID. Không đánh dấu xong khi chưa có exit code. Từng lát một PR nhỏ; các lát chạm file chung tuần tự. Tối đa hai việc nặng hoặc theo giới hạn repo nếu thấp hơn.

| Lát | Phụ thuộc, phạm vi ứng viên | Đầu ra và nghiệm thu |
|---|---|---|
| CE-01 P0 — inventory đo | Bắt đầu sau kiểm tra ưu tiên harden. Chỉ đọc SPEC-slice-ledger, SPEC-uacm, `scripts/xt_slice.py`, `scripts/xt_flow.py`, `scripts/xt_compact.py`, `loop stats`, PLAN và nghiên cứu. Tài liệu đo tại research/. | Bảng trường hiện có, còn thiếu, nguồn dữ liệu, revision, phiên bản host, cohort/độ phủ; kiểm attribution main/subagent, lượt aggregate vs riêng, khả năng biết model/effort thật, task và dispatch reason. Dùng fixture không chứa secret. Gate: `python3 scripts/check-links.py && python3 scripts/xt.py validate`. |
| CE-02 P0 — attribution theo task/vai | Sau CE-01; chỉ mở phần chưa có trong sổ lát. SPEC-slice-ledger, xt_slice/xt_flow và test tương ứng; CLI chỉ khi cần, không tăng trần xt.py. | Schema tương thích dòng cũ: role/tier thực tế, effort thực tế nếu nguồn cho phép, dispatch reason, scope, cost provenance, measured/estimated/unknown; không quy chi phí gộp main cho agent, không đếm trùng cost_id/message.id, bao gồm lượt đỏ/huỷ/retry và audit. Test dòng cũ, source thiếu, replays, nhiều agent/parent aggregate, provider/TTL không khớp, dữ liệu bí mật không xuất hiện. Gate: `python3 -m unittest tests.test_flow tests.test_slice_ledger && scripts/dev-task.sh typecheck`. |
| CE-03 P0 — baseline A / bản đồ điểm nóng | Sau CE-01/02 nếu cần và T-5218; dùng manifest cohort, T-5224/5229/5230/5231, T-5402. Chỉ tổng hợp bằng chứng được phép; không đưa transcript lên repo. | Tách chi phí theo task/role, nguyên nhân deep (khai sẵn, chuyển cấp, override, chưa biết), cache read/write theo TTL, output, số lượt, thời gian, Gate; lấy ≥2 vòng có thể so sánh, phân tầng workload, có lượt không thành công. Báo cáo numerator/denominator, độ phủ, missing/unknown, nguồn giá. Gate: `python3 -m unittest tests.test_flow tests.test_slice_ledger tests.test_compaction_invariants && python3 scripts/check-links.py` và kiểm manifest/replay. Nếu chưa đủ mẫu chỉ báo thiếu, không đổi policy. |
| CE-04 P1 — routing quan sát rồi pilot | Sau CE-03. Đọc ADR-0029/0061, `loop status`, PLAN, agent descriptions; thử fixture trên repo tạm trước. | Bổ sung lý do phân tầng có cấu trúc vào đường dispatch hiện hữu nếu thiếu: mechanical có mẫu+Gate; normal rõ SPEC; deep khi khó/bất định/rủi ro cao hoặc chuyển cấp hợp lệ. Ghi lý do self/delegation/override; không đổi verdict hiện tại ở chế độ quan sát. Chỉ sửa task bị phân loại sai đã có bằng chứng; pilot đề xuất Sonnet-first (tầng mặc định) cho việc đủ điều kiện, không hạ tier bảo mật. Test table-driven các ca deep hợp lệ, 2 lần đỏ, lỗi chữ ký lần 3, spec hở, cơ học không đủ điều kiện, protected, override và unknown. Gate: `python3 -m unittest tests.test_xt_loop tests.test_plan_files && python3 scripts/xt.py autonomy-bench`. |
| CE-05 P1 — context tối thiểu | Sau CE-03; phối hợp UACM và phần handoff đã có trong Revision 4. Chọn một đường tool output có số đo, agent prompt hoặc handoff; không chạm raw transcript. | Handoff chỉ task/SPEC/Gate, file scope, diff/evidence, giả thuyết đã loại, lý do cấp; hạn chế đọc lặp. Output log dài lưu cục bộ, trả tóm tắt có exit code, số dòng bị cắt, chỉ dẫn truy xuất phần cần; không giấu lỗi hay thay Gate. Kiểm ca log lớn, lỗi giữa log, redaction, timeout, đọc lại được; so token theo task. Cân nhắc TTL 5m/1h chỉ theo host hỗ trợ và công thức tổng chi phí; không đổi default. Gate: `python3 -m unittest tests.test_hook_gate_output tests.test_hook_precompact_output tests.test_compaction_invariants && python3 scripts/xt.py validate`. |
| CE-06 P1 — budget/turn pilot | Sau CE-03, CE-04, CE-05. Cấu hình agent nguồn, mirror nếu host hỗ trợ, test liên quan; không sửa file gương bằng tay. | Thử trần executor 120→60 và executor-deep 160→80 riêng trên workload đủ điều kiện, không coi là default mới. Chạm trần phải trả trạng thái chưa xong + diff/evidence/giả thuyết, không tự khởi động lại; cùng lỗi giữ luật dừng hiện hành. Trần reviewer 120 giữ trong pilot đầu; chỉ thử 60/80 riêng nếu chứng minh không giảm khả năng bắt lỗi và INCONCLUSIVE không tăng. Budget cảnh báo trước ngưỡng, không cắt Gate đang chạy hay bypass protected; hard stop áp tại ranh giới hợp lệ nếu được phê duyệt, không reset trạng thái. Kiểm host thiếu năng lực → giữ cũ. Gate: `python3 -m unittest tests.test_compaction_invariants tests.test_xt_loop tests.test_hooks tests.test_docs_budget && python3 scripts/xt.py validate`; khi đổi gương, chạy kiểm installer/pack/mirror tương ứng. |
| CE-07 P1 — paired benchmark và audit | Sau CE-04/05/06; ngân sách và cohort thật được chủ duyệt; dùng giao thức T-5231, baseline T-5218, T-5402. | So A/B từng biến rồi kết hợp nếu từng biến đạt; giữ commit, SPEC, quyền, Gate, workload/risk mix, phiên bản host và giá; chạy trên branch/repo tạm, random hoặc đối cân thứ tự, phân biệt cache nguội/ấm; đo mọi lượt gồm rework, CI triage riêng và audit cuối pha. Dùng test hồi quy, property/mutation/E2E của PLAN kỹ thuật tất định; không thay review độc lập D-781. Lưu manifest và report tái lập; Gate: `scripts/dev-task.sh gate`, `python3 scripts/xt.py autonomy-bench` cùng audit/signoff hiện hành; không tự chạy release thật. |
| CE-08 P2 — quyết định rollout/rollback | Sau CE-07 đạt tiêu chí §6 và cổng ký harden; quyết định ghi sổ, ADR nếu đổi policy, nguồn agent/mirror, docs và test theo scope đã chốt. | Chọn giữ cũ, rollout opt-in hoặc nâng mặc định từng biến; chỉ canary dự án đích khi chủ duyệt (D-610), không upgrade hàng loạt. Cùng quality gates và chỉ số trước/sau; lỗi critical hoặc mất evidence → dừng pilot, quay mặc định cũ, sửa và chạy lại Gate. Gate: `scripts/dev-task.sh gate`, `python3 scripts/xt.py release-check --json` ở pha thích hợp; review/audit theo ADR-0158. |

## 5. Định nghĩa KPI, chi phí và thu thập

| KPI | Mẫu số / cách đo |
|---|---|
| Chi phí/task nghiệm thu | Tổng chi phí cohort đủ độ phủ (mọi attempt, retry, huỷ, review/audit phân bổ hợp lệ, rework) / số task nghiệm thu duy nhất. Nếu 0 task hoặc thiếu chi phí: null + lý do; báo số task lỗi/chưa xong. Báo actual và estimated riêng, thuê bao chỉ usage nếu không có USD thực. |
| Chi phí/PR merge | Tổng cohort tương ứng / PR merge duy nhất; công việc chung chưa phân bổ báo riêng. Không dùng để thay KPI task. |
| Tỷ lệ deep và chuyển cấp | Task dùng deep ít nhất một lần / task được dispatch; chuyển cấp / task đủ điều kiện theo thống kê hiện có. Tách deep khai sẵn, chuyển cấp, override và unknown; bổ sung số lượt agent và chi phí attribution có căn cứ. |
| Context/attempt | Token input không cache, cache read, write theo TTL, output/reasoning không trùng; trung vị/p90 theo task và vai; tỉ lệ hit theo đúng mẫu số SPEC. Không suy ra từ ký tự. Báo tổng read tuyệt đối. |
| Chất lượng | Tỷ lệ Gate xanh lần đầu, task nghiệm thu/đăng ký, lỗi hậu merge trên PR có cửa sổ quan sát đóng, severity, rework cost, review finding có tái hiện, INCONCLUSIVE và audit coverage. Ghi riêng lỗi critical. |
| Thời gian | API nếu có nguồn đo, wall time/task và time-to-merge; báo median/p90, độ phủ, không cộng thời gian song song thành wall time. |

Tái dùng SPEC-slice-ledger: chi phí ước tính = tổng (token từng lớp × giá cùng lớp / 1.000.000), chỉ dùng khi provider/plan/TTL/source/as_of phù hợp. Không cộng reasoning hai lần; phân biệt chi phí gộp và từng agent. Khoản không định giá được là unknown/unpriced; không ép thành 0. Bản ghi có phiên bản schema, commit, thời gian, đơn vị, nguồn và độ phủ; không lưu nội dung thô. Không dựng dashboard/sổ thứ hai nếu báo cáo hiện có đủ.

## 6. Thiết kế phép thử và tiêu chí quyết định (ngưỡng đề xuất)

- A: hành vi hiện hành. B1: routing đã xác nhận, chỉ đổi workload đủ điều kiện. B2: giảm tool output/handoff, giữ routing. B3: thử trần lượt, giữ các biến khác. B4: chỉ kết hợp biến đã đạt. Cùng tập task, phân tầng cơ học/thường/sâu/protected, đủ ca đỏ/huỷ, cùng SPEC/Gate và ngân sách; không chạy workload thật trên production. T-5231 dùng chuỗi 20 task làm điểm bắt đầu; ≥2 vòng có thể so sánh, công bố n và khoảng bất định; mẫu nhỏ không tuyên bố thắng.
- Pilot mục tiêu 1: chi phí/task ≤ 85% baseline với chi phí đủ độ phủ, hoặc giảm rõ token khi không có USD đáng tin; mục tiêu 2 (stretch) ≤ 65%, sau kết hợp ≤ 50–65% nếu bằng chứng cho phép. Báo chi phí trung vị và p90, không lựa cherry-pick task. Mức 70% chuyển tầng và 30% giảm context chỉ là kịch bản mô phỏng, không áp quota.
- Chất lượng là điều kiện trước chi phí: mọi Gate bắt buộc giữ nguyên; không vi phạm bất biến/protected, không có lỗi critical mới, không mất evidence/điểm dừng, D-781 và audit vẫn thực hiện. Tỷ lệ nghiệm thu/Gate xanh lần đầu không giảm quá 5 điểm phần trăm, p90 wall time/task không tăng quá 10%, lỗi/rework và INCONCLUSIVE không tăng đáng kể so với A (cùng cửa sổ quan sát). Các ngưỡng pilot là đề xuất cần chốt, không thay ngưỡng chất lượng repo; nếu không đủ mẫu hay không thể phân biệt nhiễu thì chưa đổi mặc định.
- Ngân sách: CE-01…06 chỉ dùng fixture, dữ liệu được phép và công cụ hiện có, không mua dịch vụ ngoài. Trước CE-07 chủ duyệt trần USD/token/giờ và cohort; ước lượng theo LOOP-CTX-019 (hệ số dự phòng 1,5 nếu áp dụng), ghi thời hạn; cảnh báo 70%, 90% và dừng nhận task mới tại trần ở điểm hợp lệ. Không cấp ngân sách mới tự động, không vượt trần để lấy số đẹp. Hạn harden hiện có ưu tiên; không tự lập hạn giả.
- Rollback: dừng tại bất kỳ vi phạm chất lượng/quyền/secret/evidence, vượt budget, hoặc mất khả năng attribution; khôi phục profile cũ, giữ dữ liệu đo và bằng chứng, ghi lý do, chạy lại Gate. Không tự merge hay release.

## 7. Trình tự đăng ký và quyết định

1. Xác nhận CE-01 là lát khảo sát riêng, không đăng ký lại T-5224…5231 hay T-5401…5428. Nếu đủ dữ kiện và không cản harden, cấp ID thật bằng quy trình repo, ghi quyết định và SPEC phù hợp; không ghi tay D-NNN hoặc state. Chỉ mở CE-02 khi phát hiện khoảng trống xác thực.
2. Chốt benchmark với chủ dự án trước khi tiêu ngân sách; ưu tiên dữ liệu hiện hữu. Khi baseline chưa sẵn, làm phần fixture/đối chiếu không tác dụng phụ, không đổi model/effort/context.
3. Sau mỗi lát: bằng chứng lệnh+exit, report, PR nháp nhỏ, theo `pr next`; chỉ chuyển ready/merge theo Gate và FIFO. D-780/D-781 giữ nguyên, audit cuối pha không bỏ. Sau cổng ký harden mới xét rollout thay đổi hành vi diện rộng.

## 8. Trạng thái của PR tài liệu

Chỉ đề xuất roadmap và tiêu chí nghiệm thu, không triển khai collector, router, hook, cấu hình agent hoặc sửa PLAN đang chạy. Các test/gate ở §4 là việc sẽ thực hiện tại lát tương ứng; PR tài liệu cần kiểm `python3 scripts/check-links.py`, `python3 scripts/xt.py validate` và cổng commit/CI hiện hành. Không có kết quả Gate local trong PR này; CI/chủ repo phải xác nhận trước khi merge. Không tạo thêm ADR cho điều đã có quyết định, không cấp ID task khi chưa đối chiếu sổ ở revision triển khai.
