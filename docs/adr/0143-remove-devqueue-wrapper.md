# ADR-0143: Gỡ lớp bọc hàng đợi DevQueue (`XT_DEVQ`) khỏi `dev-task.sh`

- **Trạng thái:** Đã chấp nhận ngày 2026-12-07 (T-5332, D-771, chủ dự án yêu cầu).
- **Liên quan:** [ADR-0126](0126-remove-cpu-coordination.md) (gỡ điều phối CPU trong repo; cùng hướng: để hệ điều hành chia CPU).

## Bối cảnh
PR #1073 (commit `67b53a7b`, 2026-12-05) thêm vào `scripts/dev-task.sh` một lớp bọc: task nặng tự chạy lại qua `devq run` khi có `devq` và daemon trả lời, điều khiển bằng `XT_DEVQ`, `XT_DEVQ_MEMORY`, `XT_DEVQ_TIMEOUT`, `DEVQUEUE_JOB_ID`. Máy dev đã đặt `XT_DEVQ=off` ở `.claude/settings.local.json` theo yêu cầu bỏ hàng đợi. Chủ dự án chốt gỡ hẳn ngày 2026-12-07 (D-771). Tính năng chưa có trong bản phát hành nào (bản cuối 3.39.0, 2026-12-01) và fail-open: không có `devq` thì chạy thẳng.

## Quyết định
Gỡ hết:
1. `scripts/dev-task.sh`: khối chú thích, khối `case "$TASK"` xếp hàng qua `devq run`, các biến `XT_DEVQ`, `XT_DEVQ_MEMORY`, `XT_DEVQ_TIMEOUT` và nhánh `DEVQUEUE_JOB_ID`. Task nặng chạy thẳng như trước #1073.
2. Xoá `tests/test_dev_task_devq.py` và `tests/conftest.py` (chỉ đặt `XT_DEVQ=off`).
3. Tài liệu: `README.md` (danh sách biến), `docs/ops/SESSION-SETUP.md`, `docs/specs/SPEC-perm-check.md` (PC-08, bản 1.1), mục #1073 trong `CHANGELOG.md`.

## Phương án đã cân
- **Giữ biến làm no-op kèm cảnh báo một bản.** Bỏ: tính năng chưa phát hành và fail-open nên không ai phụ thuộc; giữ lại chỉ thêm bề mặt phải bảo trì.
- **Gỡ song song cùng các task guard đang làm.** Bỏ: chủ dự án yêu cầu làm sau khi các task đó xong.

## Hệ quả
- Dự án đích cài khung từ main trong khoảng 2026-12-05…07 sẽ thôi xếp hàng task nặng; biến `XT_DEVQ*` còn đặt thì vô hại (không ai đọc).
- Nhiều phiên chạy gate cùng lúc cạnh tranh qua scheduler của hệ điều hành, như sau ADR-0126.

## Xác nhận
`ARC-ADR-010`: `tests/test_dev_task_parallel.py` và `bash -n scripts/dev-task.sh` giữ hành vi chạy thẳng; `git grep -i devq` chỉ còn ở sổ audit, DECISIONS, PLAN, CHANGELOG, ADR này và liên kết tới ADR này (SPEC-perm-check). Không thêm hàng rào mới: mã đã gỡ, không còn gì để kiểm.

## Đường lùi
`git revert` PR gỡ này.
