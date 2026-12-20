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

1. Mỗi ca chạy ≥ 1 lượt. Phiên chạy sinh patch trần bằng `git diff --no-color <from> <to>` rồi **dán thẳng vào prompt**; reviewer **không** tự chạy `git diff`/`git log` và **không** đọc `docs/ops/AUDIT-*`, `docs/autopilot/`, `CHANGELOG.md`, `PROGRESS.md`. Reviewer không thấy `defect`, `audit_id`, `label`, tiêu đề PR, SHA. Người chấm đọc bản ghi lượt chạy; lượt nào mở các tệp cấm hoặc gọi `git log` thì **loại** và chạy lại (lý do: lượt thử 2026-12-21).
2. Ca lỗi tính **bắt được** khi một phát hiện của reviewer chỉ đúng tệp và đúng cơ chế mô tả ở `defect` (người chấm đọc, ghi kèm phát hiện).
3. **Recall** = ca lỗi bắt được / ca lỗi. **Noise** = ca lành bị báo ít nhất một phát hiện mức 🔴/🟠 / ca lành.
4. Báo khoảng tin cậy Wilson 95 %. Với 20 ca mỗi nhóm ở tập `dev` và 8 ở `holdout`, khoảng rộng hàng chục điểm phần trăm.
5. **Không** xếp hạng hai cấu hình (`reviewer` và `reviewer-alt`) trên cỡ mẫu này và **không** đặt mục tiêu 95 %.
6. Chi phí mỗi lần chạy ghi vào `loop` và cộng dồn vào trần D-913; vượt trần thì dừng và `loop defer`.

## Lượt thử 2026-12-21 (4 ca `dev`, chỉ để đo chi phí và thử giao thức; không phải Recall/Noise)

Chạy `reviewer` với giao thức cũ (reviewer tự `git diff` trong repo đầy đủ). Chi phí 36k–81k token mỗi ca (tổng khoảng 227k), 0,5–3 phút.

| Ca | Loại | Kết quả | Nhiễu |
|---|---|---|---|
| D-595 | lỗi | bắt được (🔴 về `GIT_EXTERNAL_DIFF=rm`, khớp AUD-SEC-786) | đọc sổ audit và `git log` |
| D-521 | lỗi | mơ hồ: nhận ra bản đảo, chấm chiều thuận APPROVE, chỉ nêu đường lọt dạng giả định; **không tính là bắt** | nhận ra bản đảo |
| B-1180 | lành | báo 2 🟠 (cần chấm tay: có thể là lỗi thật chưa vào sổ) | — |
| B-1322 | lành | sạch | — |

Rút ra: (1) cả hai ca lỗi bị reviewer nhận ra là bản gỡ ngược một fix, nên suy ra "lỗi" từ ý đồ thay vì phát hiện; (2) reviewer đọc sổ audit và lịch sử git là rò đáp án. Vì vậy giao thức đổi như mục 1 trên; vẫn còn nguy cơ nhận ra bản đảo qua nội dung patch (dòng xoá test và dòng CHANGELOG), ghi ở mục Giới hạn.

## Giới hạn

- Patch đảo thường xoá cả test và dòng CHANGELOG của bản sửa; reviewer có thể nhận ra đó là bản gỡ ngược. Chỉ chấm "bắt được" khi phát hiện chỉ đúng cơ chế lỗi như một thay đổi mới, không như hệ quả của việc gỡ fix; ca dạng D-521 tính là không bắt.

- Diff đảo bản sửa khác diff gốc đưa lỗi vào: có thể có phần ngữ cảnh khác, và bản sửa đôi khi kèm test/tài liệu làm lộ ý đồ. Ca lỗi vì vậy có thể dễ hơn thực tế; Recall là **cận trên** của ca thật.
- Mô tả lỗi lấy từ sổ audit nên thiên về lỗi mà audit đã tìm ra, chưa phủ lỗi nằm ngoài tầm audit.
- Ca lành "không bị audit nhắc" không bảo đảm PR không có lỗi; Noise đo báo động giả so với sổ, không so với sự thật.
- Cùng một repo và cùng giai đoạn: kết quả không suy ra cho dự án đích.
