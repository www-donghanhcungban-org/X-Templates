# Luật quyết đăng ký trước cho phép đo sản phẩm (T-5843)

> Chốt ngày **2026-12-23, trước mọi lượt đo**. Chưa lượt nào chạy, 0 USD. Chạy thật vẫn khoá theo D-889, cần chủ dự án mở lại và đặt trần USD. Sau lượt đầu tiên không sửa tệp này; muốn đổi luật thì ghi D-NNN mới, nói rõ lượt nào đã chạy, rồi sinh lại bảng.
>
> Mã của luật: [`bench_power.py`](../../scripts/xt_eng/bench_power.py), hàm `decide`. Bộ chạy đo dùng đúng hàm đó. Nền: [R-74, R-75, R-76](../../research/2026-12-23-deep-scan-v3.49.0.md).

## 1. Câu hỏi

Khi agent dựng một sản phẩm mới từ gói mẫu, thêm quy trình của khung có làm việc đó **rẻ hơn mà không kém chất lượng** không?

- **Nhánh A:** gói mẫu thuần.
- **Nhánh B:** cùng gói mẫu, thêm quy trình của khung ở cấu hình mặc định. Tắt Design-First ở nhánh B thì phải ghi rõ B không còn là cấu hình mặc định (D-881).
- Hai nhánh giữ cùng đề, model, công cụ, hạn mức và phiên bản. Đổi chỗ thứ tự chạy A/B giữa các cặp.

## 2. Luật quyết

1. **Chặng 1: bốn cặp trên bốn đề khác nhau.** Trung bình nhân của USD B/A lớn hơn 1,10 thì dừng ngay.
2. **Chặng 2: số cặp tính từ độ phân tán đo ở chặng 1**, trong khoảng 20 đến 30 cặp tính cả chặng 1. Công thức nằm ở `target_pairs`.
3. **Chỉ kết luận ở hai thời điểm:** sau chặng 1 và khi đủ số cặp đã tính. Nhìn số ở giữa rồi dừng khi thấy đẹp sẽ làm tăng xác suất đạt nhầm, nên bộ chạy không in kết luận ở giữa.
4. **Đạt** khi qua cả bốn cổng:
   - không lượt nào của nhánh B có lỗi nghiêm trọng (mất dữ liệu hoặc sai quyền);
   - điểm nghiệm thu ẩn của B không kém A quá 10 điểm phần trăm, kiểm một phía mức 2,5 %;
   - B rẻ hơn A, kiểm t ghép cặp một phía mức 2,5 % trên log của tỉ số USD;
   - mức giảm quan sát ít nhất 15 %.
5. Không đạt cổng nào thì kết luận là **không đạt**, kèm tên cổng. "Không đạt" nghĩa là chưa chứng minh được lợi ích, không phải đã chứng minh là vô ích.

Mức hiệu quả đã khai là **B rẻ hơn 30 % với chất lượng bằng nhau**. Lợi ích nhỏ hơn mức này có thể có thật mà luật không thấy.

## 3. Quy tắc giữ phép đo sạch

- **Mỗi cặp một đề riêng.** Lặp đề làm các cặp phụ thuộc nhau, và mô phỏng dưới đây không phủ trường hợp đó. Muốn dùng ít đề hơn thì phải mô phỏng và đăng ký lại.
- Báo mọi cặp đã chạy. Lượt dở dang hoặc hỏng vẫn tính đủ USD và nhận điểm 0 cho các ca không đạt.
- Lượt thiếu usage làm dừng phép đo. Không ước lượng chi phí.
- Không kết luận theo từng ngành.
- Số phút con người hỗ trợ được ghi và báo, nhưng **không phải cổng**. Ở luật cũ, khi hai nhánh như nhau thì cổng này tự trượt khoảng một nửa số lần.

## 4. Bộ nghiệm thu ẩn thay cho 7 ngày chờ lỗi

Luật cũ chờ 7 ngày xem có lỗi mới. Ứng dụng đo không có người dùng thì không ai gặp lỗi, nên con số gần như luôn là 0 dù mã có lỗi hay không (R-76).

Mỗi đề có một bộ nghiệm thu mà agent dựng không được thấy. Bộ chỉ được dùng sau khi chứng minh nó bắt được lỗi:

- có ít nhất 5 ca, trong đó có ca nhắm lỗi nghiêm trọng;
- qua hết trên bản tham chiếu;
- chạy trên ít nhất 8 đột biến, tức bản tham chiếu bị cài một lỗi, và bắt được ít nhất 90 %;
- bắt được **mọi** đột biến nghiêm trọng.

Mã băm của bộ được ghim trước lượt đầu. Đổi bộ giữa chừng thì bộ chạy từ chối.

## 5. Mô phỏng

Số cặp tối thiểu và tối đa được chọn bằng chính mô phỏng này, trước khi có dữ liệu thật. Yêu cầu phải đạt: xác suất đạt nhầm không quá 5 % và lực ít nhất 80 %, so bằng biên bất lợi của khoảng Wilson.

<!-- bench_power: đầu phần máy sinh -->

Sinh bằng `python3 scripts/xt_eng/bench_power.py doc`, kiểm bằng `python3 scripts/xt_eng/bench_power.py check`. Hạt giống 5843, 2000 lần thử mỗi ô; trong ngoặc là khoảng Wilson 95 %.

| Tham số của luật | Giá trị |
|---|---:|
| `alpha` | 0,025 |
| `stage1_pairs` | 4 |
| `stage1_stop_ratio` | 1,1 |
| `min_saving` | 0,15 |
| `effect_ratio` | 0,7 |
| `quality_margin` | 0,1 |
| `min_pairs` | 20 |
| `max_pairs` | 30 |
| `size_power` | 0,9 |
| `suite_min_cases` | 5 |
| `suite_min_mutants` | 8 |
| `suite_min_killed` | 0,9 |

Mã băm của luật: `7ceb768b9cbba49300381cada5cf0bcef5754e95598ed5103458b2d6decdbcd0`

| Thế giới giả lập | Yêu cầu với tỉ lệ nói "đạt" | Luật đăng ký | Luật cũ của P2 | Riêng ngưỡng chi phí cũ |
|---|---|---:|---:|---:|
| hai nhánh bằng nhau, phân tán thấp | ≤ 5,0 % | 0,5 % (0,3 %–1,0 %) | 9,2 % (8,1 %–10,6 %) | 19,5 % (17,8 %–21,3 %) |
| hai nhánh bằng nhau, phân tán vừa | ≤ 5,0 % | 2,6 % (2,0 %–3,4 %) | 10,2 % (8,9 %–11,6 %) | 23,3 % (21,5 %–25,2 %) |
| hai nhánh bằng nhau, phân tán cao | ≤ 5,0 % | 2,4 % (1,8 %–3,2 %) | 10,9 % (9,7 %–12,4 %) | 29,6 % (27,7 %–31,7 %) |
| B rẻ hơn 30 % nhưng kém đúng biên chất lượng | ≤ 5,0 % | 2,6 % (2,0 %–3,4 %) | 12,3 % (11,0 %–13,9 %) | 61,8 % (59,6 %–63,9 %) |
| B rẻ hơn 50 % nhưng kém đúng biên chất lượng | ≤ 5,0 % | 1,5 % (1,1 %–2,1 %) | 12,3 % (11,0 %–13,9 %) | 92,6 % (91,4 %–93,7 %) |
| B rẻ hơn 30 %, chất lượng bằng, phân tán thấp | ≥ 80,0 % | 95,7 % (94,7 %–96,5 %) | 26,5 % (24,6 %–28,5 %) | 83,5 % (81,8 %–85,0 %) |
| B rẻ hơn 30 %, chất lượng bằng, phân tán vừa | ≥ 80,0 % | 87,8 % (86,4 %–89,2 %) | 25,6 % (23,7 %–27,5 %) | 79,3 % (77,5 %–81,0 %) |
| độ nhạy: như trên, phân tán cao | chỉ báo | 58,4 % (56,2 %–60,5 %) | 23,5 % (21,7 %–25,5 %) | 73,2 % (71,3 %–75,1 %) |
| độ nhạy: B rẻ hơn 20 %, phân tán thấp | chỉ báo | 79,5 % (77,6 %–81,2 %) | 24,2 % (22,4 %–26,2 %) | 63,1 % (61,0 %–65,2 %) |
| độ nhạy: B rẻ hơn 30 %, 1 % lượt B có lỗi nghiêm trọng | chỉ báo | 75,5 % (73,6 %–77,3 %) | 26,5 % (24,6 %–28,5 %) | 83,5 % (81,8 %–85,0 %) |

- Luật đăng ký: **đạt**.
- Luật cũ của P2: **bị từ chối**, 7 lý do; đạt nhầm 9,2 % (biên trên 10,6 %) > 5,0 % ở thế giới 'hai nhánh bằng nhau, phân tán thấp'; đạt nhầm 10,2 % (biên trên 11,6 %) > 5,0 % ở thế giới 'hai nhánh bằng nhau, phân tán vừa'; đạt nhầm 10,9 % (biên trên 12,4 %) > 5,0 % ở thế giới 'hai nhánh bằng nhau, phân tán cao'; đạt nhầm 12,3 % (biên trên 13,9 %) > 5,0 % ở thế giới 'B rẻ hơn 30 % nhưng kém đúng biên chất lượng'; đạt nhầm 12,3 % (biên trên 13,9 %) > 5,0 % ở thế giới 'B rẻ hơn 50 % nhưng kém đúng biên chất lượng'; lực 26,5 % (biên dưới 24,6 %) < 80,0 % ở thế giới 'B rẻ hơn 30 %, chất lượng bằng, phân tán thấp'; lực 25,6 % (biên dưới 23,7 %) < 80,0 % ở thế giới 'B rẻ hơn 30 %, chất lượng bằng, phân tán vừa'.
- Riêng ngưỡng chi phí cũ: **bị từ chối**, 6 lý do; đạt nhầm 19,5 % (biên trên 21,3 %) > 5,0 % ở thế giới 'hai nhánh bằng nhau, phân tán thấp'; đạt nhầm 23,3 % (biên trên 25,2 %) > 5,0 % ở thế giới 'hai nhánh bằng nhau, phân tán vừa'; đạt nhầm 29,6 % (biên trên 31,7 %) > 5,0 % ở thế giới 'hai nhánh bằng nhau, phân tán cao'; đạt nhầm 61,8 % (biên trên 63,9 %) > 5,0 % ở thế giới 'B rẻ hơn 30 % nhưng kém đúng biên chất lượng'; đạt nhầm 92,6 % (biên trên 93,7 %) > 5,0 % ở thế giới 'B rẻ hơn 50 % nhưng kém đúng biên chất lượng'; lực 79,3 % (biên dưới 77,5 %) < 80,0 % ở thế giới 'B rẻ hơn 30 %, chất lượng bằng, phân tán vừa'.

<!-- bench_power: cuối phần máy sinh -->

## 6. Giới hạn

- **Độ phân tán là giả định.** "Phân tán" là độ lệch chuẩn của log tỉ số USD trong một cặp. Vòng 1 của [phép đo Design-First](DESIGN-FIRST-BENCH.md) cho 0,28, vòng 2 cho 0,19, mỗi vòng sáu cặp trên đề nhỏ. Mô phỏng dùng 0,3 và 0,5 cho lực vì sản phẩm lớn hơn có thể dao động mạnh hơn. Độ lệch 0,12 của điểm nghiệm thu chưa có số đo nào.
- **Phân tán cao thì thiếu lực.** Ở mức 0,8 luật vẫn không đạt nhầm quá 5 %, nhưng dễ bỏ lỡ lợi ích thật.
- **Cổng lỗi nghiêm trọng làm giảm lực.** Chỉ một lượt B hỏng là không đạt. Đây là chọn lựa an toàn, và dòng độ nhạy cho thấy cái giá.
- **Luật cũ được mô phỏng theo giả định của tệp này:** mỗi lượt đạt với xác suất 85 %, B kém chất lượng thì xác suất đó giảm đúng bằng mức kém, số phút hỗ trợ hai nhánh như nhau, lỗi lọt bằng 0. Giả định khác cho số khác, nhưng thiếu lực vẫn còn vì cổng số phút hỗ trợ.
- Mô phỏng chỉ nói luật quyết đúng bao nhiêu lần nếu thế giới như khai. Nó **không** phải bằng chứng khung có hiệu quả.
