# Giao diện mẫu 3.x · Mời đúng người vào đúng tổ chức

**D-1045.** Dùng [vòng A–G](../autopilot/PLAN-harden-ui-quality.md) để thử trước khi tích hợp.

**Đề xuất thử nghiệm D-1043, 31/12/2026.** Người quản lý mở màn hình, biết mình đang ở tổ chức nào,
mời một người với quyền tối thiểu, rồi phân biệt được lời mời đang chờ với người đã được cấp quyền.
Thử trên dữ liệu giả. [Kế hoạch, nợ và điều kiện mở việc](../autopilot/PLAN-harden-ui-quality.md)
quy định khi nào triển khai. Các trị số bên dưới là mục tiêu thử, chưa phải kết quả hay luật mới cho dự án đích.

## 1. Trước khi vẽ

| Quyết định | Cách thực hiện |
|---|---|
| Tác vụ | Ưu tiên kiểm tra danh tính, tổ chức và quyền trước khi gửi. Sau khi gửi, mắt trở về đúng hàng vừa tạo. |
| Một điểm nhận diện | Chọn họa tiết mang ý nghĩa của sản phẩm. Với tổ chức mẫu **Vườn Nắng**, dùng các cánh hoa cắt giấy ôm một mặt trời nhỏ ở mép tiêu đề. Lặp hình cánh hoa ở dấu thương hiệu. Giữ vùng đọc tên, email và quyền phẳng, không đặt chữ lên họa tiết. |
| Phân cấp | Tên tổ chức luôn nhìn thấy cạnh tác vụ. Tiếp theo là tiêu đề, số thành viên và một nút chính. Dùng khoảng cách, độ đậm và căn lề để nhóm hàng. Tránh hàng thẻ số liệu trước danh sách. |
| Nội dung | “Mời thành viên” mở biểu mẫu. Trong biểu mẫu ghi “Mời vào Vườn Nắng”, “Email”, “Quyền”, hậu quả của quyền đã chọn và “Gửi lời mời”. Trạng thái “Chờ nhận lời” không tính vào số thành viên. |
| Khả năng sửa sai | Cho xem lại người nhận và quyền ngay trong biểu mẫu. Hủy không ghi dữ liệu. Chỉ yêu cầu xác nhận thêm khi tăng đặc quyền hoặc có tác động khó đảo ngược. |

## 2. Một cấu trúc, ba sắc thái có sẵn

Bắt đầu từ [globals.css](../../framework/templates/packs/web-app-ts/starter/src/app/globals.css)
và [ba bộ diện mạo](../../framework/templates/packs/web-app-ts/starter/src/app/looks/) của T-5862.
Chọn một bộ cho sản phẩm, giữ nguyên cây thành phần và quyền. Màu mới phải đi qua biến theo vai trò.
Không thêm bộ chọn chủ đề cho người dùng chỉ để trình diễn.

| Bộ | Cảm giác và cách dùng | Chi tiết cần giữ khi đổi bộ |
|---|---|---|
| `am` · mẫu Vườn Nắng | Nền kem, chữ nâu mực, nút đất nung. Cam quýt, vàng và xanh lá dành cho minh họa. Tiêu đề thoáng, góc bo mềm. | Vùng nhập đủ cao, nhãn rõ, minh họa ở biên. Màu cảnh báo chỉ đi với biểu tượng và chữ. |
| `van-hanh` · nhóm nhiều dữ liệu | Hàng gọn, tiêu đề cột thẳng hàng, số dùng chữ số đồng độ rộng. Họa tiết thu nhỏ thành dấu tổ chức. | Có thể quét họ tên, email, quyền và trạng thái trong một lượt. Không thay thứ tự Tab để khớp cách dàn trang. |
| `thoang` · ít tác vụ | Khoảng trắng rộng hơn, ưu tiên tác vụ đầu tiên và hướng dẫn ngắn khi chưa có người khác. | Giữ tên tổ chức cạnh nút, không đẩy hành động chính xuống sau một khối chào mừng. |

**Kích thước thử cho bộ ấm.** Dùng nhịp 4/8/12/16/24/32 px, lề 16 px trên điện thoại và 32 px ở màn rộng.
Tiêu đề 30/38 px, thu về 24/32 khi hẹp. Chữ chính 16/26, phụ 14/21. Dùng font hỗ trợ đủ dấu Việt,
thử cả font dự phòng và tên “Nguyễn Thị Ánh Tuyết”. Nút và ô nhập cao 48 px ở bộ ấm, vùng chạm mục tiêu
ít nhất 44 px. Chữ thường đạt 4,5:1, đường bao thiết yếu và vòng focus đạt 3:1. Kiểm riêng sáng và tối.
Đo ở cỡ chữ mặc định và phóng to 200%. Không cắt dấu, không dùng chiều cao cố định cho hàng nhiều dòng.

**Chuyển động.** Mở vùng mời trong 160–200 ms, đưa focus vào email ngay khi sẵn sàng. Sau khi gửi,
nhấn nhẹ nền hàng mới khoảng 600 ms rồi tan, đồng thời giữ chữ “Chờ nhận lời”. Khi giảm chuyển động,
đổi trạng thái tức thì. Không bắt người dùng chờ hiệu ứng, không tự cuộn qua thông báo lỗi.

### Từ một màn đẹp đến nhiều sản phẩm có bản sắc

Giữ lại hành vi, cách phục hồi lỗi, quy ước focus, quy tắc chữ và phép đo. Mỗi sản phẩm chọn lại bố cục,
giọng văn và chất liệu hình ảnh theo việc người dùng cần làm. Không có sẵn ảnh thì thử bố cục chỉ dùng chữ
và hình khối. Với tài sản có nguồn, ghi quyền sử dụng, điểm lấy nét, cách cắt và văn bản thay thế ngay ở nơi quản lý.

| Trường hợp | Điểm hút mắt đầu tiên | Thử khi thu hẹp hoặc gặp lỗi |
|---|---|---|
| Quản trị nhóm · T-5864 | Tổ chức và hành động mời. Đồ họa chỉ nằm ở biên, thu gọn khi cần quét danh sách dài. | Bỏ họa tiết vẫn hiểu đúng nhóm và quyền. Tên dài không đẩy trạng thái ra khỏi màn. |
| Trang giới thiệu · T-5060 | Một tiêu đề cụ thể, một ảnh có chủ thể lệch trục và động từ chỉ việc tiếp theo. Đặt bằng chứng uy tín sát lời mời hành động. | Dùng vùng cắt dọc riêng trên điện thoại. Khi ảnh lỗi hoặc tải chậm, tiêu đề và liên kết vẫn dùng được, khung ảnh giữ kích thước. |
| Đặt phòng · chỉ khi mở T-5017 | Hình phòng và tổng giá ở bước chọn. Khi tới bước xác nhận, ưu tiên ngày, số đêm, phụ phí và chính sách hủy. | Giá và ngày không bị thanh cố định che. Khi phòng hết, giữ bộ lọc và nêu lựa chọn thay thế. Kịch bản thực tế do chủ kho chốt. |

Chỉ trích thành phần dùng chung sau khi thấy cùng nhu cầu ở nơi thứ hai. Lưu biến thể bằng ví dụ chạy được
và một kịch bản kiểm ngắn. Lần sau, tra theo tác vụ, chọn một ví dụ gần nhất, đưa vào ngữ cảnh phần khác biệt.
Chỉ so hai phương án khi quyết định ảnh hưởng bố cục hoặc luồng. Dùng cùng nội dung và dữ liệu để tránh chấm nhầm
chất lượng ảnh thành chất lượng tương tác.

## 3. Bố cục và tương tác

- **Rộng, thử 1280 px.** Vùng nội dung tối đa 1120 px. Khi mở biểu mẫu, danh sách còn khoảng hai phần ba,
  cột mời 320–360 px ở bên phải. Nếu tên dài làm mất cột quyền, chuyển sớm sang một cột. Hàng dùng avatar
  chữ cái, họ tên, email, vai trò và trạng thái. Bảng có tiêu đề và đầu cột. Không nhân đôi danh sách trong DOM.
- **Hẹp, thử 768, 390 và 320 px.** Chuyển thành dòng xếp dọc có nhãn. Nút mời ngay dưới tổ chức.
  Mở biểu mẫu trong luồng đọc, trước danh sách. Cho email xuống dòng và giữ nút gửi trên phần không bị bàn phím
  che khi cuộn tới. Không giấu quyền hoặc tổ chức trong tooltip. Khi đóng đưa focus về nút mở.
- **Hành trình chuẩn.** Mở mời → nhập địa chỉ → gửi với quyền mặc định `viewer`. Đổi sang `staff` là thao tác
  tùy chọn, giải thích quyền theo chính sách thật. Không cấp `owner` bằng lối tắt này. Đo số thao tác thực tế
  riêng với số bước agent. Nếu đã có lời mời, chỉ đến hàng đó sau khi kiểm quyền, tránh gửi trùng.
- **Dữ liệu thử.** Hai tổ chức giả, mỗi bên có chủ, một tên xuất hiện ở cả hai với vai trò khác nhau.
  Thử tổ chức chỉ có chủ, danh sách 6 và 200 dòng, tên dài, email dài, lời mời chờ và hết hạn.
  Chỉ dùng địa chỉ miền `.example` và hộp thư cục bộ. Không đưa địa chỉ thật, URL phiên hay mã mời vào ảnh và log.

| Tình huống | Người dùng thấy và làm được | Điều kiểm tra được |
|---|---|---|
| Chờ / chưa có ai khác | Giữ tiêu đề và chiều cao dự kiến. “Chỉ có bạn trong nhóm” cùng nút mời khi có quyền. | Không nháy màn rỗng khi đang tải. Không đọc lại toàn danh sách qua vùng thông báo. |
| Email sai hoặc đã có | Nêu cách sửa cạnh ô, giữ bản nhập và quyền. Nếu hợp lệ theo quyền xem, chỉ tới thành viên trong chính tổ chức. | Liên kết lỗi với ô, focus đúng vị trí. Không tiết lộ tài khoản ngoài tổ chức. |
| Đang gửi / bấm hai lần | Nút đổi thành “Đang gửi…”, chặn gửi lặp. | Gửi đồng thời từ hai phiên vẫn chỉ có một lời mời hiệu lực cho cùng đích. |
| Máy chủ nhận, mất phản hồi | “Chưa xác nhận được kết quả” và “Kiểm tra lại”. Giữ bản nhập trong phiên. | Đọc lại trước khi thử gửi. Mô phỏng mất phản hồi sau khi ghi, không tạo thư thứ hai. |
| Thành công / mở lại | Hiện lời mời chờ và quyền, thông báo ngắn một lần. Tải lại vẫn thấy hàng. | Chưa tăng số thành viên. Chỉ nhận bằng đúng email đã xác minh, liên kết chưa hết hạn và chưa dùng. |
| Đổi tổ chức / mất quyền | Đóng bản nháp của tổ chức cũ, giải thích, cho tải lại đúng nhóm. | Đảo thứ tự hai phản hồi. Không hiện dữ liệu cũ ở nhóm mới. Máy chủ từ chối ghi sai tổ chức, kể cả gọi thẳng. |
| Quản trị đặc quyền | Giải thích khi không thể bỏ chủ cuối cùng. Tách thao tác nhạy cảm khỏi mời thông thường. | Hai yêu cầu đồng thời không làm mất chủ cuối. Kiểm phiên sau khi nâng quyền theo giới hạn của [gói](../../framework/templates/packs/web-app-ts/README.md). |

## 4. Nghiệm thu một lần, dùng lại bằng chứng

1. **Chốt trước khi dựng.** Tái dùng brief, SPEC, [quy trình thiết kế hiện hành](../../framework/06-design-ux/design-first-prototype-workflow.md)
   và [bộ nhớ thiết kế](../../framework/templates/DESIGN-MEMORY.md). Chỉ nạp đoạn liên quan tới tác vụ, một ảnh tham chiếu có
   quyền sử dụng và thành phần gần nhất. Phân biệt sở thích đã được chủ xác nhận với giả thuyết. Mỗi yêu cầu sửa về gu
   cần ví dụ trước/sau và phạm vi tái dùng. Không biến một nhận xét cục bộ thành luật toàn khung.
2. **Một đường kiểm cho hành vi.** T-5882 dùng kịch bản JSON tối đa 4.000 ký tự, chọn theo vai trò và nhãn.
   Thử bốn lỗi gieo có chủ đích trên bản sao gồm nút gửi vô tác dụng, gửi trùng, hàng mất sau tải lại và hiện phản hồi
   nhầm tổ chức. Phải bắt 4/4, bản đúng phải qua. Máy chủ vẫn có kiểm thử quyền riêng. T-5864 cần review độc lập.
3. **Tách hiển thị khỏi nghiệp vụ.** Dùng [verify-render](../../framework/templates/ui-gates/verify-render.mjs) cho kiểm tra có sẵn.
   Chạy luồng đủ ở bộ chính, kiểm tương phản và bố cục hai bộ kia. Mọi PR UI kiểm vùng đổi tại 390 và 1280, sáng và tối.
   Thêm 320, 768, phóng to và giảm chuyển động khi chạm bố cục chung hoặc trước khi lấy mẫu làm chuẩn. Kiểm thật bằng bàn
   phím và một trình đọc màn hình trước khi công nhận mẫu, ghi thiết bị và trình duyệt. Thiếu môi trường ghi “chưa kiểm”.
4. **Xem ảnh tối đa hai lượt cho tinh chỉnh.** Lần đầu xem toàn cảnh cùng trạng thái lỗi. Chỉ sửa khi nêu được vị trí,
   tác động và điều mong đợi. Lần hai đối chiếu cùng dữ liệu, kích thước, font và trạng thái. Giữ bản tốt nhất vượt đủ
   kiểm bắt buộc. Nếu vẫn lỗi, mở việc tái hiện, không coi hết lượt là đạt. Lưu ảnh và log ngoài ngữ cảnh AI, trả về sai khác.
5. **Chấp nhận theo tác vụ.** Dùng [design-outcome](../../framework/00-method/design-outcome-contract.md) khi có thử người dùng
   thật. Khóa điều kiện, người thử ẩn danh và mốc kiểm trước khi đo. Ghi cả lượt thất bại, cần hỗ trợ, thời gian p95 và lỗi.
   Kịch bản tự động không thay cho kết quả thử người. Chỉ thay mốc ảnh chuẩn khi có lý do thiết kế và đối chiếu ảnh cũ.

### Cách chấm độc lập và quyết định

Cho người chấm xem hai bản cùng nội dung, đảo trái phải, giấu tên nhánh. Chấm riêng **thứ bậc, chữ tiếng Việt,
nhịp bố cục, bản sắc và phản hồi tương tác**, mỗi mặt 0–2. Mức 0 khi cản tác vụ hoặc gây hiểu nhầm, 1 khi dùng được
nhưng còn điểm phải sửa, 2 khi rõ ràng trên cả hai cỡ. Ghi vùng cụ thể và lý do. Ngưỡng đề xuất cho mẫu đầu là
8/10, không mặt nào bằng 0, không có lỗi chặn. Ví dụ, nếu cần mở menu mới biết đang mời vào đâu thì thứ bậc bằng 0.
Ảnh tĩnh không đủ đánh giá phản hồi, cần thực hiện thao tác. Không suy ra “đẹp hơn” từ điểm một màn.

| Thử nghiệm | Đối chứng và điều kiện đề xuất trước khi chạy |
|---|---|
| Ảnh theo vùng, T-5883 | Cùng 20 lỗi gieo và 10 trang sạch, so với ảnh toàn trang. Chỉ dùng nếu bắt ít nhất bằng đối chứng, không lọt lỗi toàn trang nghiêm trọng, số báo nhầm không tăng, token ảnh giảm ít nhất 25%. Không đạt thì giữ toàn trang. |
| Dựng trên mã thật, T-5880 | Giữ đường mặc định làm A. B chỉ đổi cách dựng trên cùng đề, dữ liệu, người thực hiện tương đương và một yêu cầu đổi đã khóa. Đếm chi phí cả lượt hỏng và làm lại. Không đổi thêm đồng thời cách xem ảnh hay review. |
| Mở rộng | Theo [lộ trình](../../ROADMAP.md), ít nhất 10 cặp việc tương đương mỗi kho trên ba kho để xét hiệu quả quy trình. Tách số việc UI khỏi tổng. Kế hoạch chấm gu 46 cặp là phép đo khác, còn chờ ngân sách ở [PLAN gốc](../autopilot/PLAN-weak-areas-2026-12-25.md). |

**Ca cài lỗi và đối chứng giữ nguyên (T-5986).** Bốn tình huống của
[nghiên cứu mục 06](../../research/2027-01-01-stored-ui-skills.md), mỗi tình huống một bản lỗi và một bản đúng,
ghim ở [taste-cases.json](design-first-bench/taste-cases.json). Chạy lại bằng
`python3 -I docs/ops/design-first-bench/taste_cases.py run <tệp kết quả>`. Người chấm là lượt model không có công cụ,
không thấy khoá, mỗi ca một lượt, thứ tự được đảo.

[Lượt 02/01/2027](design-first-bench/taste-pilot-2027-01-02.json) dùng `claude-sonnet-5-6`, ba lần lặp, 24 lượt:
bỏ lọt 0/12, sửa oan 0/60, không có mẫu thiếu, tổng 95 giây, 42.895 token vào, 5.072 token ra, khoảng 0,15 USD.
Điểm chạm trần nên bộ này **chưa phân biệt được** hai phiên bản hướng dẫn. Người chấm đọc mã nguồn, chưa xem bản
dựng. Lỗi cài khá lộ và tên phần tử được cho sẵn. Trước khi so ở T-5989 và T-5990 cần ca khó hơn; chưa suy ra hiệu
quả của skill nào.

**Một dòng bằng chứng cho mỗi lần thử** trong hồ sơ sẵn có của task. Ghi kho, SHA, ID, phiên bản công cụ, biến thể,
kịch bản, cỡ màn hình, trạng thái, kết quả, ảnh trước/sau, lỗi, lần sửa, số lượt gọi công cụ, lượt review, phút tới nghiệm thu,
token vào/ra/cache/ảnh, chi phí gán được và chưa gán. Không lưu bí mật. Nếu không đo được một trường, ghi rõ thiếu.
Tỷ lệ đạt lần đầu = số việc qua ngay lần giao đầu / tổng việc đã giao lần đầu. Chi phí trên việc đạt = tổng chi phí
của cả nhóm thử kể cả lượt hỏng / số việc đạt. Mẫu số bằng 0 thì chưa có kết quả.
