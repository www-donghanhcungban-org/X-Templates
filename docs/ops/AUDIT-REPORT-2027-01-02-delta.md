# Rà delta 2027-01-02

**Kết quả:** 0 đỏ, 8 cam, 3 xanh đang mở. Phạm vi `f5d2fd5c..ae435651`.

Ba `reviewer` chỉ đọc rà theo module (giao diện; harness và CI; tài liệu và skill). Một `reviewer-alt` khác tái
hiện mười phát hiện cam: tái hiện được cả mười, hạ hai phát hiện tài liệu xuống xanh. Phát hiện về shard do
phiên chính đọc từ log CI.

## Phát hiện

| ID | Mức | Trạng thái | Tóm tắt | Bằng chứng | Gate | Ghi chú |
|---|---|---|---|---|---|---|
| AUD-A11Y-020 | 🟠 | mở | verify-render: focus bị thanh cố định che khi Tab thật nhưng --strict vẫn đạt | đo được: tab.mjs: a15, a16 bị che; cổng in 0 vi phạm (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_verify_render` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-A11Y-021 | 🟠 | mở | verify-render đo 4,5/3 trong khi accessibility.md trỏ cổng này kiểm 7/4,5 | đo được: trang #757575 và #949494 qua --strict (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_verify_render` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-A11Y-022 | 🟠 | mở | verify-render: phóng chữ 200 % có vùng chưa đo nhưng --strict vẫn đạt | đo được: ZOOM cut=0 manual_regions=1, exit 0 (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_verify_render` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-TEST-1080 | 🟠 | mở | render-evidence bỏ qua nguồn trong manifest không được khai --source | đo được: nguồn đổi, exit 0 (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_check_design_evidence` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-TEST-1081 | 🟠 | mở | render-evidence nhận ảnh sai theme đuôi .PNG và một ảnh cho nhiều trạng thái | đo được: exit 0 ở cả hai ca (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_check_design_evidence` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-DOC-381 | 🟠 | mở | Mặc định plan waves là 2, tài liệu và skill factory ghi 3 hoặc 4 | đo được: PLAN 3 task xếp đợt 2; README:437, factory/SKILL.md:24 (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_plan_open` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-HAR-1133 | 🟠 | mở | CHANGELOG không nêu WF-GIT-022 và hook reference-transaction chặn nhánh | đo được: grep không ra dòng nào; 79e69731 không sửa CHANGELOG (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 scripts/xt.py checks` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-HAR-1134 | 🟠 | mở | Hai nhánh bot còn mở là đủ chặn tạo nhánh làm việc; thông báo không chỉ lối ra | đo được: test_hook.py exit 128 với 2 nhánh bot (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_install` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-DOC-382 | 🟢 | mở | README và --help của contrast còn cú pháp [min N] và ngưỡng cũ | đo được: min 3 exit 1 (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_ui_gates` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-DOC-383 | 🟢 | mở | README, harness-files và loop-design còn ghi L3 là mặc định | đo được: templates/xt.yaml: L4 (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 scripts/check-links.py` | chủ: phiên chính · hạn: 2027-01-21 |
| AUD-TEST-1082 | 🟢 | mở | Shard CI sát giới hạn 10 phút; test 9/10 bị huỷ ở 10 phút 24 | đo được: #1620 job 164973003206 (docs/ops/AUDIT-REPORT-2027-01-02-delta.md) | `python3 -m unittest tests.test_ci_shard` | chủ: phiên chính · hạn: 2027-01-21 |

## Chưa rà

PERF chưa đo nên giữ mốc cũ. Chưa chạy E2E app, pack starter, trình đọc màn hình, sandbox thật, Windows.
Xanh nghi ngờ, chưa tái hiện: `xt_sandbox_probe.py` mất bằng chứng khi hết giờ, bản cài artifact không có đường
chạy phép thử, đích bấm đo 24 px thay vì 48 px, bộ dò giả lập của bench khi phục vụ từ thư mục gốc.

## Kế hoạch sửa

1. `verify-render.mjs`: focus, phóng chữ, ngưỡng tương phản (có dòng CHANGELOG vì cổng chặt hơn).
2. `render-evidence.py`: nguồn trong manifest, nhận dạng theo nội dung, ảnh trùng.
3. CHANGELOG, thông báo của hook nhánh, mặc định `plan waves`, tài liệu L4 và `contrast`.
4. Cân trọng số shard, không nới giới hạn thời gian.
