# ADR-0138: Khoá chỉ người đổi và grant PLAN.md so ba điểm — đáy, đầu PR, đầu nhánh đích

- **Trạng thái:** Đã chấp nhận ngày 2026-12-07 (D-751; T-5296).
- **Bổ sung:** [ADR-0130](0130-merge-actor.md) §3 — luật "PR nới `merge_actor`" nay so cả đầu nhánh đích (AUD-HAR-705) và
  áp cùng cách cho `merge_autonomy` ([ADR-0136](0136-l4-canary-in-fence.md) §5), mọi khoá `HARD_GATED_KEYS`/
  `HARD_GATED_PREFIXES` ([ADR-0020](0020-hard-exceptions-owner-opt-out.md), [ADR-0069](0069-agent-stage-approval.md),
  [ADR-0074](0074-agent-release-signoff.md)) và grant PLAN.md
  ([ADR-0022](0022-production-grants-in-plan.md)). Phần còn lại của các ADR đó giữ nguyên.
- **Trạng thái triển khai:** Đã triển khai — `scripts/xt_merge_actor.py` (`off_target`, `autonomy_raised` nhận `tip`,
  `loosened`); `scripts/xt.py` (`_hard_key_changed`, `_plan_grants_changed` nhận `tip` từ `_touches_hard_key`); test
  `tests/test_merge_actor.py` (bộ sinh biến thể mọi khoá cứng × PR × nhánh đích), `tests/test_merge.py`
  (`test_pr_rest_hard_keys_and_grants_at_target_tip`).
- **Ghi chú 2026-12-07** (AUD-HAR-853, T-5323): "lỗ dời dòng đóng cho mọi khoá chỉ người đổi" ở §Ưu/nhược nói quá — với
  `merge_actor`/`merge_autonomy` (so mức, không so danh sách dòng) vẫn hở khi chủ thêm dòng lỏng hơn nằm trên dòng chặt ở
  nhánh đích sau khi PR tách, rồi PR dời dòng chặt, hoặc xoá nó khi giá trị chặt trùng giá trị vắng (`merge_autonomy: L1`,
  `merge_actor: steward`). Ba điểm cùng mức nên phép so mức không thấy, merge 3 chiều sạch làm dòng lỏng lộ ra. Xoá
  `merge_actor: human` thì không lọt vì vắng = steward, lỏng hơn nên phép so mức đã bắt. T-5323 đóng lỗ bằng luật: khoá
  lặp ở bất kỳ phía nào (đáy, đầu PR, đầu nhánh đích) là cần người (`xt_merge_actor._repeated`). Hệ quả: khi xt.yaml
  của nhánh đích còn khoá lặp, mọi PR chạm xt.yaml cần người tới khi chủ gỡ dòng lặp.

## Bối cảnh và vấn đề
Cổng merge coi PR là ngoại lệ cứng (`hard_key`, luôn người merge) khi dòng khoá chỉ người đổi ở đầu PR khác ở đáy
(merge-base). Phép so hai điểm này hở một đường: PR tách trước khi chủ đổi khoá ở nhánh đích (siết `stage_approval` về
`human`, hạ `merge_autonomy`, gỡ grant), rồi chỉ **dời** dòng khoá cũ. Đáy và đầu PR có cùng danh sách dòng nên không bị bắt;
khi nhánh đích không bật strict up-to-date, merge 3 chiều sạch đưa dòng cũ của PR đè giá trị chủ vừa đặt. Bản sửa
AUD-HAR-705 đã vá cho `merge_actor`; rà sau đó đo được cùng lỗ ở `merge_autonomy` (AUD-HAR-790: đầu nhánh đích `L1`, đáy và
đầu PR `L3` → không nâng) và ở mọi khoá cứng cùng grant (AUD-HAR-808: sau merge 3 chiều `stage_approval` về `agent` mà
`hard_key=False`; đối chứng `merge_actor` → `hard_key=True`).

## Yếu tố quyết định
- Cổng merge (ADR-0018/0096): luật mới chỉ được chặt hơn — không ca nào trước cần người nay thành không.
- Một luật cho danh sách đóng (D-611), không vá từng khoá: khoá cứng thêm sau (`canary_*` theo tiền tố) tự có luật.
- Fail-closed: không đọc được đầu nhánh đích → cần người.
- Không thêm phụ thuộc, chỉ REST contents đã dùng (một lần đọc thêm cho mỗi tệp gác).
- `scripts/xt.py` không tăng dòng (trần `tests/test_docs_budget.py`).

## Các phương án đã cân nhắc
1. **So ba điểm:** danh sách dòng khoá cứng/grant ở đầu PR phải trùng cả đáy và đầu nhánh đích; khoá có thứ tự
   (`merge_actor`, `merge_autonomy`) so mức hiệu lực với cả hai điểm.
2. **Mô phỏng merge 3 chiều** (`git merge-file` trên ba bản) rồi so kết quả với đầu nhánh đích.
3. **Giữ nguyên hiện trạng,** dựa vào strict up-to-date của ruleset (repo khung có bật; dự án đích chưa chắc).

## Quyết định
Chọn **phương án 1**, một hàm chung `xt_merge_actor.off_target(lines_of, head, tip)` cho mọi danh sách dòng chỉ người đổi
(khoá `HARD_GATED_KEYS`/`HARD_GATED_PREFIXES` qua `_hard_key_lines`, grant qua `_grant_lines`):
1. Đáy khác đầu PR, hoặc đầu PR có khoá lặp/grant trong fence hay nhóm lặp → cần người (như trước).
2. Đầu PR khác đầu nhánh đích hiện tại (đọc theo tên nhánh `base.ref`) → cần người. Vắng tệp ở nhánh đích là danh sách
   rỗng; không đọc được (hay không có tên nhánh) → cần người.
3. `merge_actor`: lỏng hơn đáy **hoặc** đầu nhánh đích → cần người (705). `merge_autonomy`: cao hơn đáy **hoặc** đầu nhánh
   đích (vắng/lạ = L1) → cần người (790). Siết/hạ vẫn không cần người vì hai khoá này.

### Hệ quả
- Tốt: lỗ dời dòng đóng cho mọi khoá chỉ người đổi và grant bằng một luật; khoá cứng thêm sau tự được gác.
- Xấu / đánh đổi chấp nhận: PR cũ chạm `xt.yaml`/PLAN.md mà nhánh đích đã đổi khoá cứng hay grant sau khi PR tách sẽ cần
  người (kể cả khi chủ siết và PR không đè) tới khi cập nhật nhánh — cập nhật nhánh xong ba điểm trùng nhau, máy merge lại
  được. Mỗi PR chạm tệp gác thêm một lần đọc REST.
- Việc phải làm tiếp: không.

### Xác nhận
`python3 -m unittest tests.test_merge_actor tests.test_merge`: bộ sinh biến thể (mọi khoá `HARD_GATED_KEYS` + `canary_*` +
grant × PR dời/sửa dòng khác/xoá/đổi giá trị × nhánh đích bằng/dời/đổi giá trị/xoá khoá/vắng tệp/không đọc được), ca
`autonomy_raised` theo đầu nhánh đích, ca `_pr_rest` thật (probe_move, probe_delete, probe_grant của AUD-HAR-808).

## Ưu / nhược từng phương án
### So ba điểm
- Tốt: đơn giản, xác định, test được bằng REST giả; chỉ thêm điều kiện "hoặc" nên là tập cha của luật cũ.
- Xấu: báo cần người cả khi merge 3 chiều thật ra không đè (PR cũ, chủ đổi khoá ở dòng khác).

### Mô phỏng merge 3 chiều
- Tốt: ít báo thừa hơn.
- Xấu: cần đủ ba blob và công cụ merge khớp đúng thuật toán GitHub dùng; lệch thuật toán là lỗ mới ở cổng merge, khó test.

### Giữ nguyên hiện trạng
- Tốt: không đổi mã.
- Xấu: dự án đích không bật strict up-to-date vẫn hở; đúng là lỗ AUD-HAR-790/808 đang mở.

## Thông tin thêm
- Liên quan: ADR-0130, ADR-0136, ADR-0020, ADR-0022; D-751; AUD-HAR-705, 790, 808 ở `docs/ops/AUDIT-STATUS.md`.
- Thời điểm xem lại: khi GitHub cho đọc kết quả merge thử (`merge_commit_sha` ổn định) đủ tin để so trực tiếp.
