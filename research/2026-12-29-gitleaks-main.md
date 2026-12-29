# Phạm vi quét Gitleaks ngày 29/12/2026

[Lượt CI trên main](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52430947144)
chạy sau khi gộp PR #1544 tại `933baa47bfa105ff0eabcdc898a4d2cd485c3ad7`.
Bước quét lịch sử bằng Gitleaks 8.30.1 đạt (exit 0).
[Workflow](../.github/workflows/secret-scan.yml) dùng `fetch-depth: 0`,
`--redact --no-banner` và `--log-opts='--all --diff-merges=first-parent HEAD'`.

Kết quả áp dụng cho HEAD và các ref có trên runner. Khi đối chiếu trước khi viết báo cáo,
`git branch --no-merged origin/main` liệt kê năm nhánh cục bộ. Lượt CI không chứng minh
đã quét mọi ref của máy dev. [T-5946](../docs/autopilot/PLAN-harden-owner-2026-12-28.md)
vẫn mở vì guard chặn lệnh cục bộ. Không lưu nội dung phát hiện hay giá trị bí mật.
