# ADR-0197: Nhắc ghi sổ khi thấy PR đã merge

- **Trạng thái:** Phiên chính chấp nhận ngày 2026-12-26.
- **Triển khai:** Đang thực hiện ở T-5859.

## Bối cảnh và vấn đề

Ngày 26/12/2026, tại `7168bb2d`, [AUD-HAR-627](../ops/AUDIT-STATUS.md) ghi nhận một thiếu sót khi đo thời gian giao việc. Nếu người gọi dừng ở `merge-watch`, sổ lát có thể thiếu sự kiện `merged`. Nhánh đóng của [finish_watch](../../scripts/xt_merge_intent.py) không gọi `_watch_pr_next`. Hai ca trong `MergeWatchTest` tái hiện thiếu lời nhắc cho số PR và URL.

## Yếu tố quyết định

Giữ nguyên mã thoát, số lần gọi API và phạm vi kho đã theo dõi. Chỉ nhắc một lần cho PR đã merge. Giữ [ADR-0102](0102-merge-intent.md) và xử lý dọn cục bộ của [ADR-0196](0196-cleanup-after-merge.md).

## Phương án đã cân nhắc

1. Giữ nguyên hiện trạng. Không tốn thêm dòng đầu ra nhưng dễ bỏ sót bước ghi sổ.
2. In lệnh cụ thể. Tốn một dòng, dùng lại bước ghi sổ hiện có và giữ quyền quyết định ở người gọi.
3. Tự gọi lại API hoặc ghi bù. Giảm thao tác nhưng cần bảo đảm tính đúng của đích, thời gian và SHA khi mất mạng, đồng thời thay đổi hợp đồng theo dõi.

## Quyết định

Chọn phương án 2 theo T-5859 và D-943. Khi PR đã merge, nhắc chạy `xt.py pr next --pr` với URL chuẩn đã ghim nếu có, nếu không thì dùng số PR từ kết quả. Không dùng tên nhánh nhập ban đầu làm lệnh gợi ý.

### Hệ quả

Chưa thể kết luận sổ đã đủ từ lời nhắc. Giữ nợ AUD-HAR-627 và hạn cũ. Nếu còn PR đã merge thiếu sự kiện khi đối soát T-5879, xét lại cơ chế bù riêng. Lùi bằng cách gỡ dòng nhắc và test tương ứng, giữ nguyên dữ liệu.

### Xác nhận

`python3 -m unittest tests.test_merge.MergeWatchTest tests.test_merge_context tests.test_slice_ledger_e2e` kiểm số PR, URL, PR đóng không merge, số lần gọi, trạng thái quan sát và đường ghi sổ hiện có.
