# Tiêu chí chốt trước cho vòng đo lại Design-First (lát 7; D-876, D-877)

Chốt ngày **2026-12-17, trước khi chạy bất kỳ lượt đo nào của vòng 2**. Sau khi vòng 2 bắt đầu, không sửa tệp này; muốn đổi thì ghi D-NNN mới và nói rõ lượt đo nào đã chạy trước khi đổi. Bối cảnh: vòng 1 ([báo cáo](DESIGN-FIRST-BENCH.md)) cho Design-First hơn +3,5/50 điểm (p = 0,28) với chi phí cao hơn 43–71 %, nên chưa đủ kết luận; chủ dự án quyết đặt Design-First làm mặc định và nâng năng lực cho nó (D-876). Tệp này định trước thế nào thì được **khai là hiệu quả**.

## 1. Cái được đo

- **Nhánh A (đối chứng):** lát dọc như vòng 1, cùng agent `executor`, cùng lời giao nền.
- **Nhánh B′:** agent `executor` làm theo **đường của khung**: tài liệu phương pháp Design-First, bộ giả lập biên mạng dùng lại của khung và chế độ gọn, **không** có đoạn lời giao riêng thay cho phương pháp. Lời giao chỉ nói "làm theo phương pháp Design-First của khung" và trỏ tới tài liệu.
- Mọi thứ khác như vòng 1: cùng đề, dữ liệu mẫu, bề rộng 390 và 1280 px, chấm mù bằng agent độc lập chỉ qua giao diện đang chạy, chi phí đo từ transcript.

## 2. Mẫu

Chín cặp: **ba cặp trên sản phẩm thật** (`xboss`, `dhcb`, mỗi sản phẩm một tính năng mới khác vòng 1; cặp thứ ba là tính năng khác ở `xboss`; bản sao cách ly, dữ liệu tổng hợp, theo D-875) và **sáu cặp trên bộ đề tổng hợp mới** (hai đề chưa từng dùng, ba lần mỗi đề). Đề mới được viết sau khi mọi cải tiến của B′ đã chốt, để không đo trên đề đã dùng để chỉnh.

Mỗi cặp có thêm một **yêu cầu đổi giữa chừng**: sau khi bản dựng đầu xong, hai nhánh nhận cùng một yêu cầu đổi đã soạn sẵn (độ lớn tương đương, đổi cách gom nhóm hoặc thêm một trường và một bộ lọc), rồi đo chi phí và số dòng sửa để làm xong.

## 3. Tiêu chí (mọi ngưỡng là trung bình theo cặp trừ khi ghi khác)

| Mã | Điều kiện đạt |
|---|---|
| E1 Chất lượng sử dụng | Điểm B′ − A ≥ **+2** trên thang 50, và B′ ≥ A ở ít nhất **2/3** số cặp |
| E2 Chi phí dựng ban đầu | Chi phí B′ / A ≤ **1,25** |
| E3 Chi phí đổi giữa chừng | Chi phí đổi của B′ / A ≤ **0,75** |
| E4 Dấu chân | Dòng thêm vào mã sản phẩm của B′ / A ≤ **1,15**, và **0** tệp giả lập prototype nằm trên đường chạy thật chưa cô lập |
| E5 Không hồi quy chức năng | Mọi bản dựng đạt **5/5** tác vụ ở cả hai bề rộng |
| E6 Thị giác và chuyển động | Điểm thị giác (thang 25, mục 3a) B′ − A ≥ **+1**, và B′ ≥ A ở ít nhất **2/3** số cặp |

**Được khai "Design-First hiệu quả" khi:** E1 **và** E6 **và** (E2 **hoặc** E3) **và** E4 **và** E5. Nếu không đạt, báo cáo ghi "chưa chứng minh" kèm tiêu chí nào trượt; không hạ ngưỡng, không bỏ cặp, không đổi cách chấm sau khi thấy số.

**Điều kiện lùi mặc định (đề xuất lùi, chủ quyết):** B′ kém A từ **3 điểm** trở lên ở trung bình, hoặc chi phí B′ / A > **1,5**, hoặc E5 hỏng ở ít nhất một cặp. Khi chạm một điều kiện, ghi D-NNN đề xuất đưa `design_first` về tuỳ chọn (đường lùi của D-876).

### 3a. Chấm thị giác và chuyển động (bổ sung 2026-12-17, D-878, trước lượt đo đầu tiên của vòng 2)

Vòng 1 chỉ chụp một ảnh tĩnh mỗi bề rộng và không bắt người chấm xem ảnh hay chấm chuyển động, nên điểm UX của vòng 1
nghiêng về chức năng và cấu trúc. Vòng 2 chấm thêm phần nhìn, tách khỏi điểm E1, bằng bộ chụp
`docs/ops/design-first-bench/capture.py`: ảnh cả trang từng trạng thái ở 390 và 1280 px, chùm khung hình lúc mở trang
và sau thao tác chính, video cả phiên, và một lượt chạy lại với `prefers-reduced-motion: reduce`.

Người chấm thị giác là một agent độc lập với người chấm E1, **phải mở và xem ảnh, khung hình** (không chỉ đọc tóm tắt
`capture.json`), không biết nhánh. Mỗi mục một điểm nguyên 1–5 cho mỗi bản, kèm một câu lý do nêu tên tệp ảnh:

| Mục | Hỏi |
|---|---|
| a Thứ bậc và đọc nhanh | Mắt tới ngay điều quan trọng nhất; chữ, khoảng cách và nhóm thông tin rõ |
| b Nhất quán | Cùng một ngôn ngữ thị giác giữa các màn và với phần sản phẩm đã có (nếu có) |
| c Trạng thái | Rỗng, lỗi, đang tải và chọn/nhập nhìn ra ngay, không phải đoán |
| d Chuyển động | Có mục đích, không giật, không che nội dung; `tôn trọng giảm chuyển động` trong `capture.json` |
| e Lỗi hiển thị | Không cắt chữ, chồng lấp, tràn ngang hay nhảy bố cục ở cả hai bề rộng |

Điểm thị giác = tổng năm mục, tối đa 25. Bản không có chuyển động nào để xem được chấm mục d theo việc nó không cần
chuyển động ở chỗ người dùng cần phản hồi (trạng thái đang tải, thao tác ghi); không phạt một bản chỉ vì ít hoạt ảnh.
Hạn chế đã biết: khung hình chụp ở các mốc 0–1000 ms và video là xấp xỉ của chuyển động thật; người chấm không thấy
độ mượt ở tần số quét thật. Báo cáo ghi điều này và không khai chất lượng chuyển động hơn điều ảnh cho thấy.

## 4. Quy tắc giữ phép đo sạch

1. Sau khi lượt đo đầu tiên của vòng 2 bắt đầu, không sửa phương pháp, bộ giả lập hay lời giao; lỗi của công cụ đo thì ghi, vô hiệu lượt đó, chạy lại, và đếm chi phí cả hai lần.
2. Báo cáo **mọi** cặp đã chạy, kể cả cặp bất lợi. Cặp bị loại chỉ vì lỗi của hệ đo, kèm lý do.
3. Người chấm không biết nhánh; nhãn x1/x2 gán ngẫu nhiên bằng nguồn ngẫu nhiên của hệ điều hành; không chia sẻ ánh xạ trước khi chấm xong.
4. Báo cả kiểm định hoán vị hai phía bên cạnh ngưỡng. Ngưỡng ở mục 3 là quy tắc quyết định, không phải kiểm định ý nghĩa thống kê: chín cặp vẫn là mẫu nhỏ và kết luận "hiệu quả" chỉ có nghĩa là qua các ngưỡng đã chốt.
5. Chi phí là ước tính theo bảng giá niêm yết từ transcript, không gồm phiên chính điều phối. Dừng khi tổng ước tính của lát 5 và lát 7 chạm **85 USD** (D-877).

## 5. Điều phép đo vẫn không đo

Cổng người duyệt thiết kế (lợi ích chính: đổi hướng sớm trước backend) chỉ được đo gián tiếp qua yêu cầu đổi giữa chừng, không có người duyệt thật. Ngoài mô-đun giao diện, không có suy ra nào về sản phẩm không có giao diện hay về mô hình khác.
