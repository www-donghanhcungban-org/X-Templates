# X-Templates · Lộ trình 90 ngày từ 28/12/2026 đến 27/03/2027

**Quyết định D-1011. Giữ dòng 3.x. Tạm dừng mở rộng nâng cấp.** Việc đầu tiên là chứng minh một nhóm đã dùng
X-Templates có thể nâng khung, tiếp tục làm việc và quay về bản cũ mà giữ nguyên thay đổi riêng.
Đợt rà đã tái hiện ba trường hợp báo thành công sai. [Báo cáo và giới hạn kiểm tra](docs/ops/AUDIT-REPORT-2026-12-28-full.md)
ghi mốc ban đầu. [PLAN thực hiện](docs/autopilot/PLAN-harden-owner-2026-12-28.md) ghi thứ tự PR và cách nghiệm thu.

## Ưu tiên sản phẩm · UI/UX

Theo D-1044, dành một luồng đại diện cho từng thay đổi giao diện quan trọng. Người dùng cần nhận ra
sản phẩm qua nội dung và bố cục, thấy ngay việc chính, hoàn thành được cả trên điện thoại và sửa sai
mà không mất công đã làm. Với việc tinh chỉnh, lưu cùng một tác vụ trước và sau, chọn một đại lượng
như số thao tác thừa, vị trí kết quả đầu hoặc thời gian phục hồi. Đánh giá độ hoàn thiện từ ảnh và thao tác
trong lần kiểm sẵn có.

Theo D-1045, mỗi dự án có UI dành một lần chọn sau chốt PLAN. Dựng [bảy bản tương tác A–G](framework/templates/DESIGN-OPTIONS.md),
so cùng tác vụ, đề xuất một và chờ chủ dự án chọn. Dùng lại quyết định đã có cho các lát tiếp theo.

Trong giai đoạn trả nợ, ưu tiên [Thư viện và Tổng quan](docs/autopilot/PLAN-harden-ui-quality.md)
trong phần việc UI, song song với nâng cấp khi đủ nguồn lực. Tiếp theo là [luồng thành viên](docs/ops/UI-QUALITY-PILOT.md)
trên gói ứng dụng và luồng đọc trên trang giới thiệu. Mỗi luồng cần thể hiện được chất riêng của sản phẩm.
Giữ ưu tiên phục hồi, phân quyền và dữ liệu. Đánh giá riêng lỗi lọt, chi phí và số lần sửa trước khi nhân rộng.

Theo D-1047, [kế hoạch dồn sức](docs/autopilot/PLAN-harden-focus-2027-01-01.md) xếp chu trình nâng và lùi x-shop
trước việc giao diện, và tạm không thêm `feat` vào khung cho tới khi lượt đó có kết quả.

## Sản phẩm cần cải thiện cho ai

| Người dùng | Việc họ cần làm trọn vẹn | Kết quả phải nhìn thấy |
|---|---|---|
| Người duy trì kho đã cài khung | Xem trước phần sẽ đổi, nâng một lần, chạy lại và lùi khi cần | Tệp riêng nguyên vẹn, báo đúng kho và phiên bản, biết ngay bước nào cần người xử lý |
| Kỹ sư tiếp quản dự án | Từ một triệu chứng, tìm đúng hướng dẫn, sửa và chạy phép kiểm phù hợp | Ví dụ về cô lập dữ liệu giữa các tenant phải dẫn tới kiểm phân quyền. Khi thiếu thông tin, công cụ cần nêu điều còn thiếu |
| Người quyết định phát hành | Xem bằng chứng gắn với đúng bản và biết chi phí cho một việc đạt nghiệm thu | Thấy cả lượt hỏng, chi phí chưa gán, các miễn trừ, đường lùi và người nhận rủi ro |

**Chỉ số chính** là số lượt hoàn tất đủ chu trình nâng, cài lại, kiểm nghiệp vụ, lùi và kiểm lại trên tổng số lượt
đã bắt đầu với cùng ứng viên. Ghi riêng thành công, lỗi và bị chặn. Đổi SHA thì mở dòng mới, giữ nguyên lịch sử.
Ứng viên v3.53.0 (`0114cb11`): [1/1 lượt đủ chu trình trên bản sao x-shop](research/2027-01-01-x-shop-cycle.md), 0 lỗi, 0 bị chặn.
Ứng viên cũ `7a636bd3`: [0/1, dừng trước commit](research/2026-12-28-upgrade-x-shop.md).
Chạy thử chỉ xem kế hoạch cài đặt không tính vào mẫu. Một lần xác nhận nhầm đích, mất tệp, tăng quyền ngoài dự kiến
hoặc không thể phục hồi là đủ để ngừng nhân rộng.

## Ba mốc chủ dự án cần quyết định

| Kỳ đối soát | Kết quả muốn đạt | Bằng chứng để đi tiếp | Nếu chưa đạt |
|---|---|---|---|
| **Ngày 1–30** · 28/12–26/01 | Tin được kết quả nâng và lùi | Ba ca sai bị từ chối, đối chứng hợp lệ vẫn qua. Một bản sao x-shop hoàn tất đủ chu trình. Kiểm từng khoản đỏ, cam và hạn cũ trong [sổ](docs/ops/AUDIT-STATUS.md). | Giữ bản phát hành hiện tại. Cách ly lỗi có trước, ghi chủ và ngày xét lại cho từng trở ngại. Chưa chuyển sang xboss. |
| **Ngày 31–60** · 27/01–25/02 | Kiểm khả năng lặp lại và chi phí ở kho khác | Nếu qua mốc đầu, lần lượt thử trên bản sao xboss và một kho nâng xa như hotel-manager sau khi xác minh lại bản nguồn. Mục tiêu lũy kế 3/3 kho có lần nâng và lùi thành công cùng ứng viên, không còn hồi quy chưa xử lý. Báo cả tỷ lệ theo lượt. | Giữ phạm vi ở các kho đã kiểm. Mỗi lần lỗi sinh một ca hồi quy. Chưa đủ mẫu thì tiếp tục thu số, giữ nguyên mặc định. |
| **Ngày 61–90** · 26/02–27/03 | Chọn cải tiến đáng duy trì trên 3.x | So chi phí, thời gian, tỷ lệ mở lại và lỗi lọt trên ít nhất 10 cặp việc tương đương mỗi kho, đủ 3 kho. Kiểm lại các hạn tháng 2 và tháng 3. Chủ kho chọn giữ, lùi hay thử thêm cho từng thay đổi. | Công bố phần chưa chứng minh. Không lấy số liệu của một kho đại diện cho ba kho. Duy trì đường nâng cũ còn hoạt động. |

Đây là **mốc đánh giá**, không hẹn ngày phát hành. [D-1006 và kế hoạch 30 ngày](docs/autopilot/PLAN-upgrade-2026-12-27.md)
vẫn chi phối phạm vi đến khi xong cả nâng cấp và trả nợ. Các hạn sớm hơn trong [sổ task](docs/autopilot/OPEN-TASKS.md)
vẫn có hiệu lực. Khi một mốc bị chặn, tiếp tục các việc độc lập về bằng chứng, khả năng phục hồi và nợ đến hạn.

## Chọn việc đầu tư tiếp

1. **Bắt buộc.** Sửa các kết luận sai, bảo toàn dữ liệu và quyền. Đối chiếu 14 [bất biến nghiệm thu](docs/ops/DETERMINISTIC-ACCEPTANCE.md).
   Nghĩa vụ chờ quyền thực, chi phí thật hoặc dữ liệu thật do chủ kho quyết định. Phát hành cần G7 trên đúng cây và quyết định riêng.
2. **Ưu tiên tiếp theo.** Giảm công sức tiếp quản và nghiệm thu. Theo [phương pháp đo](docs/autopilot/PLAN-upgrade-2026-12-27.md),
   mục tiêu giảm 25% chi phí trên việc đạt, 25% thời gian đến merge và 40% token mở phiên. Tách ước tính khỏi thanh toán.
   Nếu một bên gán được dưới 70% chi phí, chưa kết luận tiết kiệm. Mục tiêu độ phủ là 90%. Không đánh đổi lỗi nghiêm trọng lấy tốc độ.
3. **Thử có đối chứng.** Cải thiện tra cứu tiếng Việt khi đã khóa bộ câu hỏi mới. Đo cả tìm đúng và biết từ chối.
   Đưa câu đã lộ vào bộ hồi quy. Chỉ thay mặc định nếu qua ngưỡng ở mục 4 của kế hoạch 30 ngày.
   [Design-First](docs/ops/DESIGN-FIRST-BENCH.md) cần có số riêng về việc hoàn tất và sửa lại trước khi ưu tiên thêm.
   [Kế hoạch UI/UX D-1043](docs/autopilot/PLAN-harden-ui-quality.md) nối nợ kiểm giao diện với T-5864 và T-5880…5883.
   Trả nợ trước, giữ mặc định khi chưa đủ bằng chứng.
4. **Chưa đầu tư.** Phiên bản 4.0, thêm gói sản phẩm, mở quyền merge liên kho, bật lại PowerShell, mua dịch vụ hay tách lớn mã lõi.
   Mỗi đề xuất mới phải chỉ ra người dùng đang bị chặn, bằng chứng, phương án lùi và việc sẽ nhường chỗ. Xét 4.0 khi buộc phá tương thích.

## Nhịp điều hành

Mỗi tuần người điều phối chốt SHA, đối soát từng sổ theo số đầu kỳ, mới, đã xử lý và còn lại. Đếm theo ID trong từng sổ.
Giữ riêng việc bị chặn và nợ đã chấp nhận có hạn. Ghi kết quả và liên kết bằng chứng vào [PROGRESS](PROGRESS.md).
Đến mỗi mốc, chủ dự án xem lại thứ tự ưu tiên và quyết định áp dụng theo từng kho. Đổi phạm vi phải ghi quyết định và chi phí cơ hội.
