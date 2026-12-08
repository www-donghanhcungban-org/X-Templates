---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-08
decision-makers: Phạm vi đã phê duyệt ở PR #1119
---

# ADR-0149: Độ phủ quan sát usage trước khi gộp chi phí toàn hành trình

- **Trạng thái:** Chấp nhận theo phạm vi đã phê duyệt ở PR #1119; thực thi trên nhánh, chưa merge.

## Bối cảnh

[Roadmap năm bước](../../research/2026-12-07-autonomous-five-step-workflow.md) PR-1 yêu cầu đo usage gồm retry/hủy và tránh
cộng chồng cha/con. [Sổ lát](../specs/SPEC-slice-ledger.md) đã có cost_id và nguồn lịch sử, nhưng chưa có mẫu số tổng lượt
hoặc quan hệ usage bao gồm giữa các ID. Số liệu cũ chọn bản ghi sớm nhất; hai payload khác nhau vẫn có thể dùng cùng ID.

## Quyết định

Thêm khối đọc `cost_observations` schema 1 theo SPEC §2.8. So sánh với cách cộng toàn bộ khoản hoặc giả định mọi subagent
độc lập: không chọn hai cách đó vì chưa có chứng cứ. Đếm ID một lần, tách payload mâu thuẫn và attribution nhiều lát,
chỉ báo scope/lớp usage tự khai của ID không mâu thuẫn. Giữ số liệu cũ để tương thích, không thay nguồn ghi. Không dùng
khối này để kết luận chi phí đầy đủ, quyền, chất lượng hay bỏ cổng. Phần quan hệ cha/con và mẫu số toàn hành trình cần
nguồn ghi có hợp đồng ở lát sau.

## Kiểm chứng và đường lùi

Test nguồn rỗng, replay qua lát, xung đột payload, scope/lớp thiếu hoặc sai, partial, đảo thứ tự và trường hợp số nguyên
vượt miền float. Test báo cáo đầy đủ có trường mới; giữ các test số đo cũ. Compact flow không dựng khối này. Không thêm
dependency hoặc thay installer vì module hiện có. Revert lát này chỉ bỏ trường quan sát và kiểm số hữu hạn, không đổi sổ.
