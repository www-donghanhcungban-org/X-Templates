# Đánh giá rút gọn hướng dẫn agent trùng (T-5425)

> Chương trình: [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5425` (sau T-5422, T-5424) ·
> bộ chạy paired dùng lại: [`paired_bench.py`](../../scripts/xt_eng/paired_bench.py) (T-5510, CE-07) ·
> test: [`test_agent_guidance.py`](../../tests/test_agent_guidance.py) · Gate:
> `python3 -m unittest tests.test_agent_guidance && python3 scripts/xt.py validate && python3 scripts/xt.py autonomy-bench`.
> Báo cáo này chỉ dùng trong repo khung. Ngày đo: 2026-12-13.

## 1. Kết luận

Kết luận: **giữ** nguyên văn bản. Không rút gọn nhóm nào vì hai điều kiện của task đều chưa đạt:

1. **Máy chưa kiểm tương đương toàn phần.** Guard chặn ghi công AI ở commit/PR và in lý do + cách sửa, nhưng không
   chặn khi ghi tên model/URL phiên vào **nội dung tệp**. Câu "nội dung file do review" trong `AGENTS.md` §3 là phần duy
   nhất nói khoảng hở đó; cắt đi làm mất phạm vi luật.
2. **Chưa có số paired.** Bộ chạy T-5510 chưa có biến hướng dẫn và chạy thật còn khoá (D-802); pilot CE-07 theo D-811
   chỉ có biến `context` và luôn ra **chưa đủ dữ kiện** (dưới 6 cặp). D-804 đã quyết: không nâng mặc định khi chưa có số
   CE-07. Không có số thì giữ văn bản (P1).

Khoản tiết kiệm tối đa nếu cắt là 63 token tĩnh (mục 3), không đủ bù rủi ro mất phạm vi luật.

## 2. Ứng viên đã xét

| Nhóm | Nơi lặp | Máy cưỡng chế | Lý do + cách sửa khi bị chặn | Phần máy không kiểm | Kết quả |
|---|---|---|---|---|---|
| Ghi công AI (`LOOP-HARNESS-027`) | `AGENTS.md` §3; `framework/templates/AGENTS.md` §3; nhà `harness-files.md` | Guard `ai_attribution` (commit, `gh pr`, tool MCP ghi PR) khi `xt.yaml` khai `forbid` | Có: ID luật, khoá cấu hình, "bỏ dòng … rồi chạy lại" | Nội dung tệp (Write/Edit) | Giữ: thiếu tương đương ở tệp, chưa có số |
| PR nháp, chỉ PR nhỏ nhất `ready` (`LOOP-STOP-031`) | `AGENTS.md` §3; `framework/templates/AGENTS.md`; `README.md` (loop); `loop-design.md` | Guard chặn `gh pr create` không `--draft` (phần a) khi `merge_queue: fifo` | Có cho phần a | Phần b (`gh pr ready` chỉ PR số nhỏ nhất): guard không chặn, chỉ `pr next` gợi ý | Loại sớm: phần b chưa có máy kiểm |

## 3. Đếm tĩnh (không trả phí)

Đếm byte UTF-8 của đoạn sẽ cắt; token ước lượng = byte / 4 làm tròn lên (quy ước `xt_eng/retrieval_eval.py`). Test
`SummaryTest` ghim các số này với văn bản hiện tại.

| Đoạn | Byte | Token ước lượng |
|---|---|---|
| AGENTS.md §3 | 177 | 45 |
| framework/templates/AGENTS.md §3 | 72 | 18 |
| Tổng | 249 | 63 |

`AGENTS.md` dài 9 590 byte (~2 398 token, nạp mỗi phiên qua `CLAUDE.md`): cắt đoạn trên bớt ~1,9 % mỗi phiên.

## 4. Benchmark paired (chế độ không trả phí)

Lệnh chạy trên worktree tại `origin/main` 350df43e, ngày 2026-12-13, không gọi host, API hay mạng:

| Lệnh | Exit | Kết quả |
|---|---|---|
| `paired_bench.py manifest --host 2.1.0 --out <tạm>` | 0 | Manifest hợp lệ, cohort `T-5406`, `T-5418`, biến khả dụng duy nhất `context`, lịch 4 lượt |
| `paired_bench.py run --manifest <tạm>` (chạy thật) | 2 | TỪ CHỐI: thiếu phê duyệt manifest của chủ dự án (D-795); có phê duyệt vẫn từ chối (D-802) |
| `paired_bench.py run --manifest <tạm> --dry-run` | 0 | Mô phỏng: 0,00 / 50 USD, 0 lượt xong, 4 chờ |
| `paired_bench.py report --manifest <tạm>` | 0 | Mọi biến **chưa đủ dữ kiện**; không biến nào đo hướng dẫn |

Lỗi lọt kiểm lại bằng guard trên payload giả (`MachineEquivalenceTest`): repo khai `forbid` thì commit và `gh pr create`
mang `Claude-Session:` bị chặn với lý do + cách sửa; repo không khai thì cho qua; commit sạch cho qua; ghi cùng chuỗi vào
tệp không bị chặn (khoảng hở); 16 quyết định đồng thời đều `deny`.

## 5. Điều kiện để xét lại

Xét lại khi đủ cả ba: (1) bộ chạy paired có biến hướng dẫn với quyết định mới cho phép chạy thật trong trần; (2) có
≥ 6 cặp cùng acceptance cho thấy chi phí giảm mà Gate xanh lần đầu và lỗi lọt không xấu đi (tiêu chí §6 của kế hoạch
CE); (3) phần nội dung tệp có máy kiểm hoặc văn bản thay thế vẫn nói rõ phạm vi đó. `PairedBenchTest` đỏ khi bộ chạy
có biến hướng dẫn để nhắc chạy lại đánh giá này.
