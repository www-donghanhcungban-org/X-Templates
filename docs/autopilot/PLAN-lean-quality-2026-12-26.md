# PLAN — Ít mã và ít lượt đọc cho một tính năng đạt nghiệm thu

> Duyệt D-980 ngày 26/12/2026. Đối tượng là người làm khung và dự án đích. Thử trong bốn tuần, đánh giá lại ngày 23/01/2027.
> Ưu tiên chất lượng, sau đó đến sự đơn giản, lượng mã, lượt rà, token và chi phí. Không đạt điều kiện chất lượng thì lùi riêng thay đổi dù tiết kiệm được bao nhiêu.
> Ngân sách đợt đầu 40 vòng, 4 giờ, mỗi Gate 1.200 giây, dịch vụ mới 0 USD. Không đổi mặc định về review, quyền merge, thiết kế hoặc quy mô dự án.

## Điều kiện giữ thay đổi

So với cùng luồng và dữ liệu giả ở SHA gốc. Đính kết quả vào PR hiện có. Thiếu bằng chứng thì chưa mở rộng.

| Mặt cần giữ | Phép thử trước và sau | Dừng hoặc lùi khi |
|---|---|---|
| Đúng nghiệp vụ và an toàn | Chạy nguyên bộ nghiệm thu, ca âm, phân quyền, cô lập dữ liệu và thử phục hồi khi liên quan | Sai quyền, mất dữ liệu, lỗi nghiêm trọng hoặc mất ca kiểm |
| Kiểm thử | Giữ mọi cổng, đối chiếu coverage dòng và nhánh, số ca bỏ qua và phạm vi kiểm | Giảm coverage, hạ ngưỡng, lược test hoặc thu hẹp tập mã được đo. Khung giữ 100% cả hai |
| Hiệu năng | Cùng máy, dữ liệu, số lượt và trạng thái cache. Kiểm ngân sách của đích và p95 luồng bị chạm | Vượt ngân sách hoặc chậm hơn ngoài độ dao động đã đo trước. Chưa có mốc thì đo trước |
| UI/UX | Cùng tác vụ trên màn hình nhỏ và lớn, bàn phím, focus, trạng thái tải, rỗng, lỗi và thử lại | Mất thao tác, tăng bước bắt buộc, giảm khả năng truy cập hoặc tỷ lệ hoàn tất |
| Bảo trì và mở rộng | Tính cả phần dùng chung, thử thêm biến thể thứ ba, so độ phức tạp và nợ dùng lại theo từng tệp | Tăng nợ, buộc sửa nơi gọi cũ, thêm cờ riêng từng nơi hoặc chuyển mã sang cấu hình dài hơn |
| Vận hành | Ghi tỷ lệ mở lại, lỗi lọt và công sửa sau 7 ngày, kiểm lại sau 30 ngày | Tăng lỗi hoặc công sửa. Dừng ngay khi có sự cố nghiêm trọng |

Giữ mọi lần rà bắt buộc theo D-780, D-781, quyết định của `pr next` và audit cuối pha. Ở khung không tự thêm reviewer cho PR thường. Mỗi đích giữ chính sách riêng.

## Lát đầu ở khung

- [ ] `T-5886` LOOP-CTX-005, LOOP-CTX-004. Khi giao việc từ PLAN, dùng gói context có ID, phạm vi và Gate. Thiếu ID thì tìm theo yêu cầu, thiếu file thì kiểm lại phạm vi, không tự bỏ kiểm tra. Kiểm cả mẫu giao ngắn và ca thiếu thông tin (cỡ S; files: .claude/skills/autopilot/SKILL.md, .agents/skills/autopilot/SKILL.md, framework/templates/PLAN.md, tests/test_xt_cli.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_xt_cli.ContextPackTest tests.test_skills_spec`

## Thứ tự thực hiện

1. Tuần 1. Thử lát đầu. Đồng bộ sổ theo T-5874 trước khi xếp hàng nâng. Đọc phiên bản và blueprint trên nhánh nhận, lưu ngày và SHA, ghi chưa biết nếu thiếu quyền. Không đánh dấu hoàn thành từ số lệnh.
2. Tuần 2. T-5851 thử mốc dùng lại ở hai dự án dưới đây. Mỗi thay đổi một PR. Lặp có chủ đích trong học liệu cần được phân loại khi chọn tệp, vẫn giữ phép đo gốc.
3. Tuần 2–3. T-5878 và T-5879 đo cache, chi phí rà và lỗi lọt. Kiểm nơi gọi chỉ đọc exit của `release-check`. Dùng lại `states` và `promotion`, xác nhận đúng SHA, nội dung, CI và môi trường. Thử từ chối và chờ ký đều chặn triển khai. Tách mục đã tick, có lệnh, đã chạy, duyệt tay, miễn và chưa xác minh. Không dùng lệnh luôn xanh.
4. Tuần 3. T-5875 thử AI-Launch sau khi đủ phiên bản. T-5853 diễn tập nâng và lùi layout trên bản sao X-System-in4, so thời gian, số tệp và tùy biến. T-5880 thử xem sớm trên mã thật. Chưa mở vòng trả phí.
5. Tuần 4. So từng cặp, giữ cục bộ khi cả hai cặp của dự án đạt và đủ bằng chứng. Có kết quả trái chiều thì đo thêm. D-964 mở rộng từng 2–3 nơi sau khi mẫu đạt.

Việc đã có giữ tại [PLAN ít mã](PLAN-less-code-2026-12-25.md) và [PLAN các điểm yếu](PLAN-weak-areas-2026-12-25.md). Không tạo thêm hệ thống truy xuất hay dashboard.

## Mốc và thử nghiệm ở dự án đích

Ngày 26/12, chạy `python3 scripts/xt.py reuse-check --root <bản-sao> --json` bằng khung `14751d2a`. Cả hai exit 0 và chưa có mốc. RC-005 đếm cả hai phía khối trùng, không phải số dòng có thể xóa.

| Mẫu | Điểm chọn | Nghiệm thu cụ thể |
|---|---|---|
| xboss `1d3d837d` · 3.277 dòng lặp trên 932 tệp quét | Phần chuẩn hóa dữ liệu giấy phép ở environment và kickoff | Tạo, sửa, ngày trống, lỗi lưu. Giữ endpoint và ghi chú riêng, quyền không đổi |
| dhcb `42d7aa8a` · 3.999 dòng lặp trên 1.749 tệp quét, 2.402 dòng trong gói học lập trình | Tải báo cáo ở AdminIntakePanel và AdminUsagePanel | Giữ lựa chọn 14 và 180 ngày riêng, kiểm phản hồi đảo thứ tự, 403, mất mạng và thử lại |

Đối chiếu 17 tệp VERSION trên GitHub ngày 26/12 với [sổ](../ops/registry.json) ở `14751d2a`. xboss, x-shop, X-Enterprise đã ở 3.51.0 và dhcb ở 3.50.0. Trong 526 MUST đã tick chưa ghi lệnh ở tám blueprint gốc, hotel-manager có 322 và X-Scanner có 189. Ưu tiên kiểm mẫu hai nơi, giữ ngoại lệ D-938. Không suy ra chất lượng từ tỷ lệ tick.

- x-shop thử thông báo thanh toán mô phỏng gửi lặp. X-Enterprise kiểm tính di động của lệnh. X-Company thử ca âm cho lệnh gắn nhiều ID. english-center-manager thử tranh chỗ cuối. X-Advisor kiểm hợp đồng công khai và hạn miễn.
- Sau AI-Launch, thử lần lượt dhcb và X-System-in4, X-typing và Xgold cùng Dhcb-Tools, rồi Sales-Hunter và X-Studio. Mỗi nơi một luồng chính và một ca âm trên checkout sạch. stored giữ harness theo D-964.

## Cách đo

Chọn trước sáu cặp việc liên tiếp cùng loại, rủi ro, công cụ và tiêu chí trong từng repo, hai cặp mỗi nơi ở khung, xboss và dhcb. Mỗi lần đổi một biến. Ghi cả thất bại và sửa lại. Dùng giá cùng kỳ và tách token đầu vào mới, cache ghi/đọc, đầu ra, agent phụ và rà. Tính tổng từng nhóm chia số tính năng nghiệm thu, mẫu số 0 ghi chưa xác định. Chưa gán được 70% chi phí ở cả hai phía thì chưa kết luận về chi phí.

Mục tiêu thử là giảm 30% token đầu vào mới, 20% dòng sản phẩm thêm hoặc sửa và 25% token rà tùy chọn nếu trước có phát sinh. Tính thêm dòng xóa và chênh lệch ròng, tách test và mã sinh. Hai lát dọn mã phải giảm dòng viết tay ròng. Không tăng token ra, chi phí gồm audit phân bổ, thời gian đến nghiệm thu hoặc số lỗi. Báo từng cặp và trung vị theo repo. Không dùng số byte làm số token hoặc suy rộng từ sáu cặp.

Nguồn nội bộ: [chi phí](../ops/COST-BASELINE.md), [thử nghiệm thiết kế](../ops/DESIGN-FIRST-BENCH.md), [quyết định](DECISIONS.md).
