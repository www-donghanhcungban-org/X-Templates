# ADR-0158: Bỏ review từng PR, dồn rà soát độc lập về audit cuối pha

- **Trạng thái:** Đã chấp nhận ngày 2026-12-10 (D-780; chủ repo yêu cầu trực tiếp).
- **Liên quan:** [ADR-0062](0062-review-once-risk-tiers.md) (review 1 lần), [ADR-0079](0079-green-check-merge.md) (`merge_review: optional`), [ADR-0080](0080-harden-drain-then-signoff.md) (nợ rà trả ở cổng ký), [ADR-0095](0095-immediate-effect-early-review.md) (lớp tác động tức thì), [ADR-0110](0110-reviewer-effort-ceiling-and-routing.md) (tuyến reviewer).

## Bối cảnh

`merge_review` của repo đã là `optional`, nhưng lớp "tác động tức thì" (ADR-0095: `.claude/hooks/`, `.claude/settings.json`, workflow, `xt.yaml`…) vẫn đòi một lượt `reviewer`/`reviewer-alt` ở head trước khi `pr next` cho `gh pr ready`. Lượt rà của PR #1147 (T-5333) tốn khoảng 14 phút và 196 nghìn token của reviewer, rồi thêm khoảng hai giờ và 260 nghìn token để sửa các phát hiện. Chủ repo quyết định (2026-12-10): review và review-alt từng PR quá tốn kém; chỉ cần test và CI qua là được merge; rà soát độc lập dồn về audit cuối pha.

## Quyết định

1. `xt.yaml` đặt `immediate_review: off`. Khoá này ADR-0095 đã dự liệu; chỉ giá trị `off` đã commit ở nhánh đích mới có hiệu lực, nên PR đặt khoá vẫn cần đúng một lượt review (không tự miễn).
2. Từ khi khoá có hiệu lực ở `main`: PR không còn đòi review ở head. Điều kiện merge là CI xanh, `merge-check` = `merge` ở đúng head và `CHANGELOG.md` khi đổi mục/ID/công cụ. Không đổi guard, không hạ ngưỡng cổng, không nới `merge_hard_exceptions`.
3. `reviewer`/`reviewer-alt` chỉ gọi ở audit cổng ký cuối pha harden (ADR-0080, `PLAN-harden` §Cổng ký) hoặc khi chủ yêu cầu. Phát hiện ghi sổ `docs/ops/AUDIT-STATUS.md` theo ADR-0062: 🔴 sửa, 🟠/🟢 ghi nợ có hạn.
4. Phiên chính vẫn tự rà diff trước khi mở PR và chạy test liên quan; bằng chứng là lệnh và exit code (P1), không phải lời khai.

## Hệ quả

- Giảm chi phí và thời gian mỗi PR chạm guard/cổng; lỗi như AUD-HAR-901…904 (bắt được ở review #1147) giờ chỉ lộ ở audit cuối pha hoặc ở CI. Rủi ro này chủ repo chấp nhận; bù bằng test hồi quy kèm mỗi sửa và audit cuối pha bắt buộc trước `release-sign`.
- PR sửa guard đã merge có thể mang lỗ hở tới audit: khi audit tìm thấy 🔴 thì sửa ở PR riêng trước ký.
- Đường lùi: xoá khoá `immediate_review` khỏi `xt.yaml` (vắng = `on`) và khôi phục đoạn review từng PR trong `AGENTS.md` §3, §8.
