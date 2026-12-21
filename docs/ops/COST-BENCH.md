# Paired benchmark chi phí (T-5510, CE-07; D-795, D-802)

> Máy sinh — không sửa tay. Sinh: `python3 scripts/xt_eng/paired_bench.py doc --out docs/ops/COST-BENCH.md`; kiểm: `python3 scripts/xt_eng/paired_bench.py check docs/ops/COST-BENCH.md`. Mã: `scripts/xt_eng/paired_bench.py`; test: `tests/test_paired_bench.py` (fixture tổng hợp, không tốn ngân sách).

## 1. Cách chạy

1. `python3 scripts/xt_eng/paired_bench.py manifest --project <checkout> --host <phiên bản host> --out <tệp>`: ghi manifest **trước** khi chạy, không ghi đè manifest khác nội dung.
2. Chủ dự án duyệt: tệp JSON `{"manifest_sha256", "approved_by", "approved_at"}` (sha256 của manifest dạng chuẩn, thời điểm UTC).
3. `python3 scripts/xt_eng/paired_bench.py run --manifest <tệp> --results <kết quả.jsonl> --dry-run`: mô phỏng bộ đếm trên kết quả tổng hợp, không gọi host hay API.
4. `python3 scripts/xt_eng/paired_bench.py run --manifest <tệp> --approval <tệp>` (chạy thật): từ chối khi thiếu manifest hợp lệ, thiếu phê duyệt, vượt trần hay hết hạn; **đường chạy thật chưa nối** (D-802: cần quyết định mới và manifest chủ duyệt).
5. `python3 scripts/xt_eng/paired_bench.py report --manifest <tệp> --results <kết quả.jsonl>`: report tái lập (Markdown + khối JSON).

Kết quả một lượt (JSONL, một dòng một lượt): `run`, `started` (UTC), `cache_start` (`cold`/`warm`), `usage` (danh sách `{model, kind: task|rework|ci_triage|audit, tokens: {in, cr, cw5, cw1h, out}, single_message?}`; mục có prompt vượt `long_over` của model chỉ tính dải long khi khai `single_message: true` (một mục = một tin nhắn), nếu không là `unknown`), `completed`, `gate_first_green`, `critical`, `wall_s`. Trường khác bị bỏ qua; không ghi nội dung hội thoại, prompt, tool output, đường dẫn ngoài repo hay ID phiên.

## 2. Trần và dừng

- Trần 50 USD theo bảng giá `framework/templates/harness/model-tiers.json` (khối `prices`), thời hạn 7 ngày tính từ lượt bắt đầu sớm nhất; cảnh báo 70 % và 90 %.
- Dừng nhận lượt mới khi: tổng đã tính chạm trần, hết hạn, hay một lượt thiếu usage / không định giá được (`unknown`, không ước lượng). Lý do dừng ghi trong report; không cấp thêm ngân sách tự động.

## 3. Ràng buộc

- Cohort pilot (D-811) 2 task lớp vừa theo bộ phân loại T-5504 (D-795 là 8 task: 3 cơ học, 3 vừa, 2 sâu); chỉ task đã `[x]` có Gate máy; chọn tất định bằng sha256(`T-5510/D-795`, mã task). Bỏ task của chính các biến và T-5510.
- Biến pilot: T-5505 đường context, một cặp A/B mỗi task, một lượt, thứ tự đối cân AB/BA xen kẽ, tối đa 4 lượt (~38 USD ở 9,41 USD/lượt). T-5504 tầng sâu, T-5506 tiến triển, T-5507 công cụ tất định ngoài phạm vi, cần quyết định mới; biến chưa có trên `main` không có lượt.
- Giữ cố định: commit phát lại, sha256 Gate, harness (SHA checkout), chế độ quyền, phiên bản host, bảng giá (nguồn, ngày, sha256). Cache: mọi lượt `cold` (repo tạm, phiên mới); lượt khác chế độ bị loại khỏi so sánh.
- Repo tạm: mỗi lượt một repo tạm sinh từ `replay` (cha của commit đánh `[x]`), harness lấy từ `harness_sha`; nhánh B = harness nguyên, nhánh A = harness hoàn tác commit của biến; không chạy trên checkout chính hay production.
- Không thay review độc lập D-781; không tự chạy phát hành thật.

## 4. Tiêu chí kết luận (§6 kế hoạch CE)

- **đạt**: USD/task hoàn thành của B thấp hơn A, Gate xanh lần đầu không giảm quá 5 điểm, không lỗi critical mới, p90 wall time không tăng quá 10 %, và khoảng bootstrap 95 % của tỉ lệ USD B/A (2000 lần lấy lại cặp, PRNG splitmix64 hạt cố định) nằm dưới 1.
- **không đạt**: vi phạm một điều kiện chất lượng, hay chi phí không giảm.
- **chưa đủ dữ kiện** (kết luận hợp lệ): thiếu cặp, usage `unknown`, mẫu số 0, chưa có kết quả Gate hay khoảng bootstrap chạm 1, hay cohort dưới 6 cặp (pilot D-811 luôn ở trường hợp này). Xanh lần đầu kèm khoảng Wilson 95 %; mẫu nhỏ không tuyên bố thắng.

## 5. Kết quả hiện tại

**Chưa chạy.** 0 lượt, 0 USD đã tiêu; chạy thật còn khoá, cần quyết định mới và manifest chủ duyệt (D-802).
