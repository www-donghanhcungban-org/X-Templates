# Đối chiếu lại 19 khoản đỏ và cam ngày 30/12/2026

Mốc đầu `aef2f69c`. Đọc cùng [sổ audit](AUDIT-STATUS.md). Rà ngay theo yêu cầu của chủ kho.
Các phép thử dưới đây chỉ xác nhận phạm vi đã chạy. Giữ các ngày xét lại cũ làm dấu kiểm soát nếu chưa đủ bằng chứng.

| ID | Kết quả rà và phần còn thiếu |
|---|---|
| SEC-406 🔴 | Máy Linux có bwrap và socat. Lệnh `bwrap --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --unshare-net --die-with-parent /usr/bin/true` trả 0. Chưa chứng minh sandbox bắt buộc ở mọi phiên. Bốn ca tên đã biết đã đạt trước #1569. Còn tên dựng lúc chạy. |
| SEC-126, SEC-127 | Sổ vẫn ghi giới hạn theo dõi biến qua shell con và khi giá trị thay đổi. Chưa có bằng chứng thu hẹp hai nhóm này. Cần kiểm hồi quy ở cả hai chế độ theo T-5871. |
| SEC-740 | Bộ chuẩn trước #1569 đạt 5.051 ca. Chưa có mẫu lệnh lành đủ đại diện của dự án dùng stack khác để kết luận về chặn oan. |
| SEC-912, SEC-1020 | Cần biên cách ly lúc chạy để giới hạn tác động của thư mục ghi được trong đường tìm lệnh. Không suy từ việc khởi động bwrap thành bảo đảm cho cả harness. |
| DATA-011 | Kiểm thử MigrationIndexTest đạt. Migration 0005 đã phát hành vẫn là ngoại lệ. Giữ nguyên tệp đã áp, còn thiếu thử khóa trên PostgreSQL và đường nâng cho bảng có dữ liệu. |
| HAR-392 | [ADR-0209](../adr/0209-issue-intake.md) xác định ai lấy việc và cách giữ chi phí. Phép thử SQLite hai kết nối đạt. F-113 vẫn Draft, kiểm triển khai thuộc T-3862. |
| HAR-479 | #1569 thêm cảnh báo dùng chung bộ lọc. Chưa chuyển mặc định dev trước bản cảnh báo theo D-551. |
| HAR-488 | Hai bộ kiểm verdict qua. Ngoại lệ tắt auto-merge có cờ kho vẫn cần đối chiếu chính xác danh tính kho trước khi thay đổi guard. |
| HAR-618 | `python3 -I research/evidence/ci-evidence-identity-repro.py` trả 0. Ca G4 với riêng pr-title trả human. Danh mục tên loại trừ không xác nhận được check do dự án tự đặt. Cần hợp đồng khai check kiểm mã và hành vi khi thiếu danh sách. |
| HAR-622 | Đã tái hiện trên Git Bash bằng [phép thử Windows](../../research/evidence/windows-commit-gate.py). Chưa đủ tên 8.3 trong kho tạm để xác nhận toàn bộ. |
| HAR-627 | Sau #1569 và #1570 đã chạy `pr next` để ghi sổ. Đường chỉ chạy `merge-watch` vẫn cần đối chiếu sự kiện theo T-5879. |
| HAR-689 | `rg 'note_pr\(' scripts` chỉ tìm thấy định nghĩa trong xt_parallel.py. Kiểm thử so phạm vi đạt, còn thiếu nơi gọi sau khi đẩy ở T-3853. |
| HAR-752 | Kiểm thử review và ràng buộc kho đạt. Không có thêm bằng chứng về đường merge lịch sử #1075. |
| TEST-1048, DOC-345 | Kiểm thử Design-First qua. Không sửa tiêu chí đã chạy ở vòng 2. Trước vòng mới phải kiểm bản mù, số tác vụ từng đề và chốt đề thật. |
| SEC-1030, SEC-1031 | [Astro 7.5.5](https://registry.npmjs.org/astro/7.5.5) vẫn ghim get-tsconfig 5.0.0-beta.7 và dùng compiler-rs ^0.6.0. [Binding WASM 0.6.0](https://registry.npmjs.org/@astrojs%2fcompiler-binding-wasm32-wasi/0.6.0) ghim core và runtime 2.0.0-beta.3. Kiểm trực tiếp npm ngày 30/12. Chưa có bản tương thích bỏ ghim trong dải đã kiểm. |

## Số đo T-5879

Tại 2026-12-30 11:20 UTC, `xt_flow.slice_metrics` trên sổ cục bộ cho `escaped_after_merge`
gồm 90 PR đã hết cửa sổ 14 ngày, 75 PR chưa đủ thời gian và không có sự cố liên kết trong
`by_severity`. Sổ chưa chứng minh đủ sự kiện merge. Không kết luận không có lỗi lọt.

`python3 scripts/xt_eng/cost_baseline.py generate --no-transcripts` trả 0. Trong 339 khoản
được gán, chi phí ước tính hai vai rà lần lượt 11,87 và 220,22 USD. Toàn bộ 1.481,71 USD trong nhóm nằm ở mục
`unrecorded`. Không có tử số phát hiện đã xác nhận cùng phạm vi để tính phát hiện đúng/USD.
Giữ T-5879 mở. `python3 -m unittest tests.test_cost_baseline` qua 53 ca.

## Tái kiểm

Chạy trên cây gốc của đợt đối chiếu với các tệp đề xuất HAR-392. Tổng 258 kiểm thử đạt, mã thoát 0.

```sh
python3 -m unittest tests.test_packs.MigrationIndexTest tests.test_slice_ledger_e2e tests.test_shared_files tests.test_design_first_bench tests.test_merge_verdict_codes tests.test_merge_verdict_corpus tests.test_immediate_effect_review tests.test_merge_target_binding
```
