# Đổi model: thủ tục, giả định và effort khai so với effort thực (T-5779)

> Nguồn dữ liệu: [`model-tiers.json`](../../framework/templates/harness/model-tiers.json) (`eval_gate`, `model_assumptions`). Bộ eval: [REVIEWER-EVAL](REVIEWER-EVAL.md). Quyết định: D-913 (trần chi phí), D-915 (T-5223).

## 1. Điều kiện bắt buộc khi đổi bảng bậc

Đổi `tiers`, `roles` hay ID model ở `vendors` làm vân tay `eval_gate.tiers_sha256` đổi, và test `test_tiers_change_requires_the_reviewer_eval_to_be_rerun` đỏ. Cách gỡ: chạy bộ eval reviewer theo [REVIEWER-EVAL](REVIEWER-EVAL.md) (hoặc ghi lý do chưa chạy được), rồi cập nhật vân tay ở cùng commit. Giá và ngày đọc (`prices`, `as_of`) không đổi vân tay.

## 2. Sổ giả định theo model

`model_assumptions` ghi mỗi hàng rào một mục: nhắc luật lõi sau compaction, chống dừng sớm, trần effort của reviewer, `autoCompactWindow`. Mỗi mục có tệp bằng chứng (test kiểm tồn tại) và việc phải làm khi đổi model.

## 3. Effort khai và effort thực (chốt T-5223, D-915)

Effort khai ở frontmatter agent là mức **yêu cầu**, không phải mức thực mọi lượt. Số đo ghi ở PLAN-measure: `executor-deep` khai medium nhưng chạy high ở 64,8 % lượt; `reviewer-alt` khai xhigh nhưng chạy max ở 69,3 % lượt. Lát này chưa tái đo các số đó.

Không dựng hook Agent ép khớp: trần ADR-0110 được cưỡng chế ở `pr reviewed` và `doctor`, không dựa vào effort khai. Ai cần effort thực phải đọc từ usage, không từ frontmatter.

## 4. Chưa làm

Thêm biến model và effort vào manifest của `paired_bench`: tệp đó nằm ngoài phạm vi lát này, và [COST-BENCH](COST-BENCH.md) là tệp sinh từ mã nên phải đổi cùng generator. Đường chạy thật còn khoá (D-802); làm cùng quyết định mở khoá.
