# Nâng cấp sau 3.52.0 · rà ngày 27/12/2026

Mốc `138736ff..9c5dc220`, 68 tệp ngoài tài liệu. Ba lượt độc lập chỉ đọc, tổng hợp sau khi loại mục trùng HAR-814. Không phát hiện đỏ mới, một cam và bốn xanh. Các ID mới trong [sổ](AUDIT-STATUS.md) thuộc phạm vi [D-1006](../autopilot/PLAN-upgrade-2026-12-27.md). Không dời mốc qua mã sửa chưa rà lại.

| Cụm | Phạm vi | Bằng chứng trên mốc gốc, exit 0 |
|---|---|---|
| Hook và adapter | SEC, HAR, TEST, CODE | 9 ca liên kết, A3, trả mô-đun và hạn giờ. Ruff, mypy strict 3.13, ShellCheck. HAR-1114. |
| Steward, cài đặt, chi phí | CI, SEC, ARCH, XFEAT, HAR, DOC, TEST | 43 ca gồm StewardEventsTest, KpiTest, PathGroupsTest và cài pr-events. HAR-1113, 1115 và mục cũ 814. |
| Tra cứu, skill, workflow, dữ liệu đo | DOC, CODE, ARCH, XFEAT, HAR, TEST | 70 ca tra cứu, 47 ca harness và 14 ca field. Hồi quy 238/240 top 3, từ chối 60/60. HAR-1116, 1117. |

**Xác minh đối kháng HAR-1113.** Người rà thêm khoản 100 USD có mã ngoài PLAN vào KpiTest, tỷ lệ tăng từ 54,69% lên 82,32%. Người thứ hai xác nhận đường phân loại qua mã nguồn, hook chặn phép thử bổ sung. Test hồi quy độc lập T-5925 ghi lặp khoản 7 USD và tái hiện 42 thay vì 35 USD đã gán. Kiểm cả số dư chưa gán và tổng sau loại trùng. Không suy rộng số liệu giả thành mức chi thực.

**Mốc A.** Cây ứng viên `6081f6b7` khớp cây merge. Nâng từ `919b2e9b`, cài lại trên bản sao vẫn sạch. Hoàn nguyên commit nâng rồi cài lại ba hook cho cây và nội dung hook khớp bản cũ. Chỉ cài đè bản cũ còn sót pr-events. Hai bản đều qua validate và list profiles. Chưa áp dụng vào kho đích thực.

**Cổng tại 9c5dc220.** `loop verify --all` qua 41 test và 69 lệnh blueprint. `scripts/dev-task.sh gate` exit 0, 60.145 câu lệnh và 20.510 nhánh được phủ, 24 yêu cầu và 106 ca kiểm không có lỗi đối soát. [CI](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52117180146) qua coverage và quality.

**Giới hạn.** Doctor cảnh báo sandbox. Guard chặn Gitleaks toàn lịch sử cục bộ (UNRESOLVED_TARGET), chưa có kết quả quét này. Không đo tải hoặc thử nghiệm trên dữ liệu thật. Chưa đo khoảng thời gian trước khi GitHub tạo run. Kế hoạch xử lý và hạn từng mục nằm trong sổ.
