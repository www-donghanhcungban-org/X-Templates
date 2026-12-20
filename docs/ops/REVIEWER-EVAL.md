# Bộ eval thường trực cho reviewer (T-5777)

> Quyết định: D-914 (đảo "không thêm eval" ngày 2026-11-21), trần chi phí đợt 2: D-913 (50 USD).
> Bộ ca: [`tests/fixtures/evaluation/reviewer-cases.json`](../../tests/fixtures/evaluation/reviewer-cases.json).
> Trạng thái: **đã dựng bộ ca; chưa chạy reviewer nên chưa có số Recall/Noise** (không công bố số nào ở đây).

## Bộ ca

- **28 ca lỗi** (`D-<PR>`): hàng 🔴 `đã sửa` của sổ audit có số PR sửa đã merge, ≤ 12 tệp. Chọn ngẫu nhiên có hạt cố định (`20261221`).
- **28 ca lành** (`B-<PR>`): PR đã merge, ≤ 12 tệp, không hàng audit nào nhắc số PR đó.
- **Tập giữ lại** (`split: holdout`): 16 ca (8 lỗi, 8 lành), chia theo băm SHA-256 của mã ca (băm chia hết cho 3). Chỉ chạy một lần ở bước kiểm cuối; chỉnh prompt/cấu hình chỉ dựa trên tập `dev`.
- Đơn vị rà là `git diff <from> <to>` (trường `diff`). Ca lỗi: `from` = commit sửa, `to` = cha của nó, tức **diff đảo bản sửa**, trình bày lỗi như một thay đổi mới. Ca lành: diff tiến của PR.

## Giao thức đo

1. Mỗi ca chạy ≥ 1 lượt, reviewer chỉ thấy diff và tên tệp, **không** thấy `defect`, `audit_id`, `label`, tiêu đề PR.
2. Ca lỗi tính **bắt được** khi một phát hiện của reviewer chỉ đúng tệp và đúng cơ chế mô tả ở `defect` (người chấm đọc, ghi kèm phát hiện).
3. **Recall** = ca lỗi bắt được / ca lỗi. **Noise** = ca lành bị báo ít nhất một phát hiện mức 🔴/🟠 / ca lành.
4. Báo khoảng tin cậy Wilson 95 %. Với 20 ca mỗi nhóm ở tập `dev` và 8 ở `holdout`, khoảng rộng hàng chục điểm phần trăm.
5. **Không** xếp hạng hai cấu hình (`reviewer` và `reviewer-alt`) trên cỡ mẫu này và **không** đặt mục tiêu 95 %.
6. Chi phí mỗi lần chạy ghi vào `loop` và cộng dồn vào trần D-913; vượt trần thì dừng và `loop defer`.

## Giới hạn

- Diff đảo bản sửa khác diff gốc đưa lỗi vào: có thể có phần ngữ cảnh khác, và bản sửa đôi khi kèm test/tài liệu làm lộ ý đồ. Ca lỗi vì vậy có thể dễ hơn thực tế; Recall là **cận trên** của ca thật.
- Mô tả lỗi lấy từ sổ audit nên thiên về lỗi mà audit đã tìm ra, chưa phủ lỗi nằm ngoài tầm audit.
- Ca lành "không bị audit nhắc" không bảo đảm PR không có lỗi; Noise đo báo động giả so với sổ, không so với sự thật.
- Cùng một repo và cùng giai đoạn: kết quả không suy ra cho dự án đích.
