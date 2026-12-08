---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-08
decision-makers: Phạm vi đã phê duyệt ở PR #1119
---

# ADR-0150: Ghim revision sổ giai đoạn khi trình và mở lại

- **Trạng thái:** Chấp nhận theo phạm vi đã phê duyệt ở PR #1119; thực thi trên nhánh, chưa merge.

## Bối cảnh

[ADR-0058](0058-product-stages-machine-lock.md) ghi lịch sử giai đoạn vào STAGE.json. PR #1125 đã từ chối bằng chứng
trình khi sổ đổi trong preflight, nhưng phiên tiếp tục từ ảnh cũ có thể gọi lại lệnh với sổ mới, kể cả khi mã nguồn cùng SHA.
[Roadmap năm bước](../../research/2026-12-07-autonomous-five-step-workflow.md) PR-A cần expected cycle/stage/revision.

## Quyết định

Thay vì chỉ so cycle/stage/HEAD (không nhận biết submit/reopen cùng SHA), trả trường JSON bổ sung `revision` từ
`stage status --json`: SHA-256 của JSON sổ với khóa sắp xếp, dùng mặc định serialize của Python; sổ vắng trả null.
`stage submit` và `stage reopen` nhận cờ tùy chọn `--expect-revision`: khác ảnh hiện tại thì exit 2.
Submit kiểm trước preflight và tiếp tục giữ so toàn sổ dưới state.lock của #1125; reopen kiểm revision trong
callback update_stage dưới state.lock. Bỏ cờ giữ tương thích. Revision không là chữ ký, quyền duyệt, bằng chứng
chất lượng hay receipt; không xác minh quyền từ xa và không khóa giữa các checkout. Không thay đổi approve
(kể cả duyệt thiết kế), guard hoặc schema. Ghim approval, request-id, amendment và consent xác thực là lát riêng.

## Kiểm chứng và quay lui

Test sổ vắng, thứ tự khóa, revision sai trước preflight (không gọi proof), đúng revision, đổi revision khi reopen
và trình lại cùng SHA, từ chối reopen cũ mà không đổi sổ, đường đối chứng. Giữ nguyên các test preflight cũ.
Không thêm dependency hoặc module cần installer. Revert chỉ bỏ cờ/trường đọc; sổ cũ và mới cùng schema.
