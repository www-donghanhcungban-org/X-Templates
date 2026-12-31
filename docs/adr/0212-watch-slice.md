# ADR-0212: Ghi sự kiện gộp từ lần đọc của merge-watch

- **Trạng thái:** Chấp nhận theo D-1042 ngày 31/12/2026, bổ sung [ADR-0197](0197-merge-watch-reminder.md).
- **Triển khai:** Có trong nhánh HAR-627, tại `xt_merge_intent.finish_watch` và `xt_slice.on_watch`.

## Bối cảnh

Khi đối soát T-5879 tại `c6c0ece7`, sổ cục bộ có sự kiện gộp của 5 trong 7 PR từ #1580
đến #1586. Chạy lại `pr next` cho #1580 và #1581 đã ghi bổ sung SHA `13955f9a` và `019e2640`.
Thời điểm ghi bù là lúc quan sát. Không dùng nó để suy ra thời điểm gộp chính xác.

## Yếu tố quyết định và phương án

1. Chỉ nhắc như ADR-0197. Hai sự kiện trên vẫn thiếu khi dừng ở lời nhắc.
2. Gọi thêm API. Cách này tăng lượt đọc và có thể gặp lỗi mạng sau khi đã thấy kết quả.
3. Dùng dữ liệu đã kiểm trong lần đọc REST hiện tại. Phạm vi giới hạn ở PR đã có trong sổ lát.

## Quyết định

Chọn phương án 3. Chỉ lần đọc trực tiếp đã ghim đích theo [ADR-0102](0102-merge-intent.md)
và xác nhận PR đóng, đã gộp, có SHA hợp lệ mới cung cấp dữ liệu cho đường ghi này.
Khi head mới nhất của PR trong sổ khớp, dùng lát đầu tiên của PR. Giữ lời nhắc chạy
`pr next` cho trường hợp thiếu dữ liệu. Ảnh chụp ngoại tuyến không cung cấp sự kiện.
Giữ nguyên quyết định gộp, số lần gọi GitHub và điều kiện ghi checkpoint quan sát.

## Hệ quả và xác nhận

Hai nguồn kiểm lại sự kiện `merged` trong cùng khoá trạng thái của checkout trước khi ghi.
Nếu khoá lỗi, cảnh báo và giữ kết quả PR. Sổ của các worktree vẫn độc lập.
Chạy `python3 -m unittest tests.test_merge_context tests.test_slice_ledger_e2e tests.test_merge.MergeWatchTest tests.test_merge_target_binding`.
Kiểm PR chưa được theo dõi, head lệch, lặp lại, hai nguồn ghi đồng thời và lỗi khoá.

## Điều kiện đọc lại

Xét lại khi một PR đã có đúng head và SHA hợp lệ còn thiếu sự kiện sau khi theo dõi thành công,
hoặc thấy hai sự kiện gộp cho cùng PR trong một checkout. Có thể lùi về lời nhắc của ADR-0197
mà không xoá sự kiện cũ.
