---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-08
decision-makers: Phạm vi đã phê duyệt ở PR #1119
---

# ADR-0148: Ảnh chụp gọn để tiếp tục dòng công việc

- **Trạng thái:** Chấp nhận theo phạm vi đã phê duyệt ở PR #1119; thực thi trên nhánh, chưa merge.

## Bối cảnh

[Roadmap năm bước](../../research/2026-12-07-autonomous-five-step-workflow.md) §12 (PR-1) cần ảnh chụp gọn đọc offline. Agent tiếp tục phiên không luôn cần lịch sử Gate, lát, lead time và số đo đủ mức tự chủ. Không được suy ra checkpoint sản phẩm, đồng ý của người dùng hay quyền remote từ số thứ tự stage.

## Quyết định

Thêm `xt_flow.py --compact` (JSON schema 1, mode compact). Cùng bộ đọc đầu vào và `next_action` với báo cáo đầy đủ; giữ kiểm sổ giai đoạn đổi giữa lần đọc, kiểm release đã bind và xử lý lỗi hiện hữu. Không gọi GitHub để xác minh quyền, không ghi sổ, không tổng hợp thống kê Gate/lát/tự chủ, không nhận `--merged-prs`, `--slice-history`, `--solo`. Vẫn đọc các sổ cần thiết cho quyết định, kể cả deploy và trial; chưa phải cache hay snapshot nguyên tử.

Trả HEAD, stage/submission, thông tin vòng, verdict, số MUST mở, tình trạng audit và bước kế. Audit thiếu hoặc lỗi không được diễn giải thành không có việc mở: `audit_open: null`, kèm `audit_present` và `audit_errors`. `user_step: null`, `product_decision: unknown`, `remote_authority_verified: false` cho đến khi có nguồn checkpoint phù hợp. Không dùng ảnh chụp như receipt, phê duyệt hoặc phép bỏ cổng. Lệnh có tác dụng vẫn kiểm quyền và ứng viên sống như cũ.

## Hệ quả và kiểm chứng

Không đổi báo cáo đầy đủ hoặc chính sách review/merge/deploy. Chỉ tách đầu vào dùng chung, không thêm schema sổ hay dependency. Test so quyết định hai chế độ, từ chối cờ lịch sử, audit thiếu/hỏng/hợp lệ, giữ nguyên file và không gọi kiểm quyền remote. Chưa đo chi phí hoặc tốc độ trên pilot thật. Quay lui bằng revert lát này, không thay dữ liệu. Checkpoint/amendment, usage toàn hành trình và receipt theo phạm vi là các lát sau.
