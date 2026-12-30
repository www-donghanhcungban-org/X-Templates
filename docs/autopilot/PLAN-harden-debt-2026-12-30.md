# Trả nợ theo sổ ngày 30/12/2026

Pha harden theo D-1025. Mốc ban đầu `3ae10eca`.

## Phạm vi và thứ tự

Giữ ID ở sổ gốc. Một lỗi có thể vừa thuộc PLAN, vừa có hàng audit và issue.
Không cộng các sổ thành số việc độc lập. Mỗi lát chốt theo ca tái hiện, Gate,
SHA sửa và kiểm lại sổ. Việc tạm chấp nhận vẫn phải xét khi tới hạn.

| Đợt | Mốc đầu | Điều kiện đóng |
|---|---|---|
| 1. Báo đạt sai | T-5960 bên dưới | Ca đối chứng cho từng ID, chạy lại cả nhóm kiểm tĩnh |
| 2. Công cụ tương đương | T-5961 theo yêu cầu bổ sung, cả bảy cấu hình ngoài Claude Code | Kiểm từng công cụ theo hành vi, cả tạo và sửa như Write, lệnh, đường dẫn, matcher, quyền và lỗi. Tách bằng chứng giả lập khỏi phiên thật. Giữ mở mọi ô cần host hay quyền chưa có. |
| 3. Rủi ro có hạn | [Sổ audit](../ops/AUDIT-STATUS.md) có 1 đỏ, 18 cam, 33 xanh chấp nhận | Rà AUD-SEC-406 cùng các hàng mẹ theo ADR-0182, kiểm cách ly T-5776, T-5871, T-5872, T-3853 và đối chiếu sổ T-5879. Theo hạn gốc, không tự gia hạn. |
| 4. Việc thực thi | [OPEN-TASKS](OPEN-TASKS.md) có 22 làm và 26 hoãn | Chạy `python3 scripts/xt_plan_open.py`. Ưu tiên việc mở khoá chuỗi phụ thuộc. T-3853 → T-3862 → T-3863, T-5864 → T-5866, T-5218 → T-5221. Với T-5904 chờ kỳ 02/01 và 25/01. Chỉ chạy pilot trả phí khi có ngân sách được duyệt. |
| 5. Nợ xanh | 314 mở trong 13 nhóm, gồm các ID đợt 1 | HAR 102, SEC 62, DOC 45, TEST 40, CODE 20, XFEAT 13, PERF 10, CI 7, ARCH 5, A11Y 3, DEP 3, DATA 3, CFG 1. Kiểm lại theo nhóm, đóng từng hàng có SHA. |
| 6. Nguồn và đề xuất | [#1554](https://github.com/www-donghanhcungban-org/X-Templates/issues/1554) và [#1348](https://github.com/www-donghanhcungban-org/X-Templates/issues/1348) | `python3 scripts/xt_source_age.py --json` có 114 dòng luật và 34 hạn hỗ trợ quá hạn. Xác minh từng nguồn sống trước đổi ngày. Đánh giá riêng đề xuất công cụ, không tự cài. |
| 7. Git | `python3 scripts/xt.py leftovers --json` có 10 nhánh gần, 14 nhánh cũ, 3 worktree chưa commit | So bản đã squash và nội dung còn riêng. Giữ thay đổi chưa commit ở workflow-find, workflow-product, xt-slot-eof. Không xoá theo tuổi hay ghi đè nhánh của phiên khác. |
| 8. Blueprint và phát hành | [Blueprint](../../BLUEPRINT.md) còn 5 MUST miễn, [backlog](../../BLUEPRINT-BACKLOG.md) 897 SHOULD chưa đạt và 1 miễn | Đối chiếu phạm vi CLI cỡ S, ghi bằng chứng từng mục áp dụng. Không chuyển SHOULD thành bắt buộc. Chạy verify, audit delta, G7 và ký đúng ứng viên trước phát hành. |

## Lát đang thực thi

- [x] `T-5960` AUD-CODE-077…081 và 083. Kiểm dữ liệu rỗng, màu, liên kết, tiêu đề CSV, tệp trùng tên và nội dung bản dịch. Giữ ca hợp lệ và độ phủ nhánh. (files: scripts/xt_checks/, tests/, docs/ops/, CHANGELOG.md, PROGRESS.md, docs/autopilot/) — Gate: `python3 -m unittest tests.test_check_sbom tests.test_check_vex tests.test_check_tokens tests.test_check_llms_txt tests.test_check_srm tests.test_check_credits tests.test_check_i18n tests.test_static_check tests.test_static_check_hardening`
