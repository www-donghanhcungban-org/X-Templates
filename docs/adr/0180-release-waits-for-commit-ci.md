# ADR-0180: Phát hành chờ check `quality` của đúng commit

- **Trạng thái:** Đã chấp nhận ngày 23/12/2026 theo D-939 (T-5802, R-03 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- Bổ sung [ADR-0116](0116-release-app-identity.md) và phần phát hành của [ADR-0068](0068-software-factory-direction.md), không thay ADR nào.

## Bối cảnh và lựa chọn

`release-tag.yml` chạy cùng lúc với CI của lần push và không đọc kết quả CI. 13 trong 14 bản gần nhất được công bố trước khi CI của
commit đó xong; bản 3.49.0 công bố rồi CI của chính commit ấy mới đỏ.

1. Kích hoạt bằng `workflow_run` của CI. Bị loại: chạy sau mọi lần CI, đổi sự kiện nguồn và làm khó chạy lại tay theo SHA.
2. **Chọn:** job `approve` (chỉ đọc) hỏi API sau khi chữ ký GO đã đạt, tối đa 40 phút.
3. Chờ trong job gắn thẻ. Bị loại: job đó có quyền ghi và không dùng trình thông dịch.

## Quyết định

- Đọc lượt mới nhất của workflow CI (`ci.yml`, đổi bằng biến `XT_CI_WORKFLOW`) có đúng `head_sha`, sự kiện `push` hoặc
  `workflow_dispatch`. Lượt `pull_request` chạy trên commit merge tạm nên không tính. Lượt đang chạy lại thì chờ, không đọc check cũ.
- Trong check suite của lượt đó, chỉ nhận check `quality` do app `github-actions` tạo, kết luận `success`.
- Đỏ, huỷ, bỏ qua hoặc vắng check: dừng ngay. Chưa có lượt hoặc chưa xong sau 40 phút: dừng. API lỗi 3 lần liền: dừng. Không có công
  tắc bỏ qua.
- 40 phút hơn gấp đôi P95 của CI `main` (khoảng 17 phút). Trong 500 lượt gần nhất tính tới 23/12/2026 có hai lượt trên
  30 phút (31 và 57 phút). Lượt dài hơn 40 phút thì phát hành dừng, chạy lại khi CI xanh. Trần job là 60 phút.
- Job `approve` thêm `actions: read` và `checks: read`. Job gắn thẻ không thêm quyền.
- Bằng chứng ghi ở tệp mới `<repo>-vX.Y.Z.ci.json`, có attestation riêng. Không thêm khoá vào `.promotion.json`, vì mọi bản khung đã cài
  so tệp đó từng byte và sẽ từ chối bản mới.

## Hệ quả và xác nhận

Phát hành chậm thêm bằng thời gian CI còn lại. Commit không có lượt CI thì không phát hành được; cách xử lý ở
[runbook](../ops/RUNBOOK-PR-STEWARD.md) §4. Dự án đích dùng mẫu `release-tag.yml` cần có job `quality` trong tệp CI, như mẫu `ci.yml`; CI dài
hơn 40 phút thì chạy lại run phát hành sau khi CI xanh. `release-verify` chưa đọc `.ci.json`; ai cần thì kiểm bằng `gh attestation verify`.

Kiểm bằng `python3 -m unittest tests.test_release_contract tests.test_release_assets`. API đối chiếu ngày 23/12/2026 với
<https://docs.github.com/en/rest/checks/runs> và <https://docs.github.com/en/rest/actions/workflow-runs>. Lượt chạy thật của workflow:
chưa xác minh tới lần cắt bản kế.

**Đường lùi:** revert commit này. Các bản đã phát hành và nơi dùng cũ không bị ảnh hưởng.
