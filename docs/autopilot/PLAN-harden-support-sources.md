# Trả nợ nguồn hạn hỗ trợ theo #1554

Đợt 6 của kế hoạch trả nợ ngày 30/12/2026. D-1028. Kiểm dữ liệu thật theo từng nhánh. Giữ ngày cũ khi chưa xác minh lại được nguồn lịch sử.

- [x] `T-5962` Kiểm chỉ dẫn theo dõi EOL ở IaC, bảo trì, quản lý rủi ro. Dùng API v1 và phân biệt thời gian bảo trì với ngày hết hỗ trợ. (files: framework/15-operations/, framework/17-product-project/, docs/autopilot/, CHANGELOG.md, PROGRESS.md, BLUEPRINT-BACKLOG.md) — Gate: `python3 scripts/xt.py validate`

Đối chiếu trực tiếp ngày 30/12/2026 theo các liên kết tại từng mục. `python3 scripts/xt_source_age.py` trả 0, số tham chiếu hạn hỗ trợ quá hạn giảm từ 34 xuống 28. Dòng catalog lịch sử trong tài liệu bảo trì chưa có bản đọc lại nên vẫn giữ ngày cũ. Còn 114 tham chiếu luật.
