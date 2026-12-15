# ADR-0167: Hàng merge — PR BEHIND chỉ được miễn "kẹt" khi cập nhật nhánh dẫn tới `merge`

- **Trạng thái:** Đã chấp nhận ngày 2026-12-15 (T-5628; AUD-CODE-071; D-862). Thay thế một câu của [ADR-0105](0105-merge-queue-by-pr-number.md) §Kẹt.
- **Liên quan:** [ADR-0105](0105-merge-queue-by-pr-number.md), [ADR-0079](0079-green-check-merge.md), `LOOP-STOP-031`.

## Bối cảnh

ADR-0105 ghi: "PR có verdict thô `update` (BEHIND) không bao giờ KẸT". Ruleset `strict` làm mọi PR còn lại ở trạng thái BEHIND sau mỗi lần merge, và verdict thô `update` che verdict sau khi cập nhật nhánh. Hệ quả (AUD-CODE-071, 🟠): một PR nhỏ cần review bắt buộc (verdict sau cập nhật là `review`) hoặc đang chờ (`wait`) mà BEHIND thì đứng đầu hàng vô hạn, hạn `merge_queue_stall_minutes` (120 phút) không áp, các PR số lớn hơn không bao giờ tới lượt. Test `test_merge_candidate_that_needs_update_never_stalls` khoá đúng hành vi sai này.

## Quyết định

1. PR BEHIND chỉ được miễn KẸT khi bản "đã cập nhật nhánh" (CLEAN hoá) có verdict `merge`: lúc đó bước kế là cập nhật rồi merge, không có gì phải chờ ngoài hàng.
2. PR BEHIND mà bản CLEAN hoá có verdict `review` hay `wait` chịu hạn KẸT như mọi PR: quá `merge_queue_stall_minutes` thì ra hàng, trước hạn vẫn giữ chỗ.
3. Phần còn lại của ADR-0105 (thứ tự FIFO theo số PR, các verdict ra hàng, TTL khi đọc lỗi) không đổi.

## Hệ quả

- Hàng không còn bị một PR BEHIND chờ review chặn quá hạn; PR số lớn hơn tới lượt sau tối đa 120 phút.
- Chạm cổng merge: `scripts/xt_merge_queue.py`; test `test_only_a_candidate_that_merges_after_update_never_stalls` khoá cả hai nhánh (`review`/`wait` BEHIND quá 120 phút thì ra hàng, 80 phút thì còn giữ).
- Dự án đích nhận qua cập nhật khung (`xt.py` và mô-đun cài cùng); không phải làm gì.

## Đường lùi

Hoàn nguyên commit sửa `xt_merge_queue.py` và test; ADR-0105 giữ nguyên nội dung gốc.
