# Ablation có/không skill — lượt thử thu nhỏ (T-5778, D-919)

> Đo ngày 2026-12-21 bằng `claude plugin eval` (`--ablation with-without --runs 3`), do chủ dự án chạy trên máy của họ; bộ ca ở
> [`tests/fixtures/evaluation/skill-ablation/`](../../tests/fixtures/evaluation/skill-ablation/README.md). Đây là **lượt thử 3 skill,
> mỗi skill một ca, ba lượt mỗi nhánh**, không phải ablation 41 skill của T-5778 gốc. Chi phí thật công cụ báo: **1,67 USD**, 513 giây
> (ngưỡng dừng `--max-cost-usd 5`, hoàn tất với `partial: false`). Nhật ký: một lượt dò một ca trước đó 0,24 USD.

## Kết quả (điểm 0–1: tỉ lệ grader tính điểm đạt; Δ = có skill − không skill)

| Ca (skill) | Có skill | Không skill | Δ | Grader tính điểm |
|---|---|---|---|---|
| `adr-postgres` (`adr`) | 1,00 | 0,33 | +0,67 | `sections`, `factors` (khớp chữ mẫu), `quality` (giám khảo) |
| `debug-total-even` (`debug`) | 1,00 | 0,67 | +0,33 | `root-cause`, `process` (giám khảo) |
| `tdd-slugify` (`tdd`) | 0,67 | 0,50 | +0,17 | `final-correct`, `red-first` (giám khảo) |

Δ trung bình +0,39; 2/3 ca đạt ngưỡng 1,0 ở nhánh có skill.

## Đọc đúng (không kết luận quá mức)

- **Mỗi ô chỉ có 3 lượt, mỗi ca một prompt:** khoảng dao động rộng; không xếp hạng skill, không dùng làm mục tiêu hay ngưỡng.
- **`adr` (+0,67) chủ yếu là tuân thủ định dạng:** hai grader khớp đúng chữ mẫu của khung ("Yếu tố quyết định", "Phương án đã xét"); phần nội dung (`quality`) cả hai nhánh đều đạt 3/3. Đo được rằng skill làm model theo mẫu của khung, chưa đo được rằng quyết định tốt hơn.
- **`debug`: skill không được gọi ở cả 3 lượt có skill** (`skill-fired` sai 3/3) nhưng nhánh có plugin vẫn hơn (`process` đạt 3/3 so với 2/3). Δ này **không** thể quy cho việc chạy skill; có thể do mô tả skill nằm trong ngữ cảnh, hoặc do dao động (n=3). Hệ quả thực tế: prompt tự nhiên không tự kích hoạt `debug`.
- **`tdd` (+0,17):** skill được gọi 2/3 lượt; `red-first` đạt 1/3 ở nhánh có skill, 0/3 ở nhánh không. Chênh lệch nhỏ hơn dao động có thể có.
- Grader `tool_used: Skill` là chỉ báo, không tính điểm khi so có/không (do công cụ quy định).
- Giám khảo là model nhẹ mặc định của công cụ; chưa hiệu chuẩn giám khảo với chấm tay.

## Đợt 2 (cùng ngày): chạy cả 8 ca, 6,02 USD

Chủ dự án chạy cả 8 ca (3 ca đợt 1 và 5 ca mới) một lần. CLI ghi **6,02 USD**, 2.011 giây, `partial: false`, với ngưỡng dừng 8 USD.
Ước tính trước đó của tôi (khoảng 4,5 USD) thấp hơn thực tế khoảng 1/3: chi phí thật khoảng **0,75 USD mỗi skill**, không phải 0,56.
Tổng chi thật đã ghi nhận: 1,67 (đợt 1) + 0,24 (lượt dò) + 6,02 = **7,93 USD**; còn một lượt hai ca chạy dở do lỗi YAML mà số tiền chưa được ghi.

| Ca (skill) | Có skill | Không skill | Δ | Skill được gọi (nhánh có) |
|---|---|---|---|---|
| `adr-postgres` (`adr`) | 1,00 | 0,33 | +0,67 | 3/3 |
| `test-design-split-bill` (`test-design`) | 1,00 | 0,33 | +0,67 | 3/3 |
| `threat-avatar-upload` (`threat-model`) | 1,00 | 0,50 | +0,50 | 3/3 |
| `debug-total-even` (`debug`) | 1,00 | 0,50 | +0,50 | 0/3 |
| `review-discount` (`review`) | 0,33 | 0,17 | +0,17 | 0/3 |
| `tdd-slugify` (`tdd`) | 0,50 | 0,50 | 0 | 0/3 |
| `incident-bad-deploy` (`incident`) | 1,00 | 1,00 | 0 | 3/3 |
| `migrate-rename-column` (`migrate-db`) | 1,00 | 1,00 | 0 | 3/3 |

Δ trung bình +0,31; 6/8 ca đạt ngưỡng 1,0 ở nhánh có skill.

Đọc đúng:

- **`incident` và `migrate-db` (Δ 0): hiệu ứng trần.** Nhánh không skill đã đạt 6/6 grader; ca quá dễ để phân biệt. Không đọc là "skill vô dụng", cũng không là "skill tốt": ca chưa đủ khó để đo. Cần ca khó hơn (ví dụ đòi đúng luật hoặc ràng buộc riêng của khung mà model không tự biết).
- **`review` (0,33 / 0,17): grader `severity` hỏng.** Khớp 🔴/🟠 đạt 0/6 ở **cả hai** nhánh, kể cả khi `finding` đạt: model báo lỗi nhưng không dùng thang emoji. Một grader không bao giờ đạt không phân biệt được gì; cần sửa (ví dụ khớp `file:dòng` hoặc "chặn merge") trước khi tin ca này. `finding` (giám khảo): 2/3 so với 1/3, n quá nhỏ.
- **`tdd` (0 / 0,5): `red-first` đạt 0/6.** Giám khảo chưa bao giờ chấm đạt "đỏ trước, xanh sau" ở cả hai nhánh, và skill không được gọi lượt này (đợt 1 là 2/3). Hoặc rubric quá khắt khe với câu trả lời không chạy lệnh, hoặc prompt không buộc model làm theo vòng. Chưa kết luận về skill.
- **`debug`, `review`, `tdd`: skill không được gọi ở cả 3 lượt có skill** (đợt 1 `tdd` còn được gọi 2/3). Ba skill này không tự kích hoạt với prompt tự nhiên mô tả bằng câu trả lời trực tiếp. `debug` vẫn có Δ +0,50 dù không được gọi (đợt 1: +0,33), nhất quán nhưng **không thể quy cho việc chạy skill**.
- **Dao động giữa hai lượt chạy cùng ca:** `adr` giống hệt (1,00 / 0,33), nhưng `debug` nhánh không đổi 0,67 thành 0,50 và `tdd` nhánh có đổi 0,67 thành 0,50. Cỡ dao động ±0,17 ở n=3, bằng nhiều Δ ở bảng trên.
- **Δ lớn ổn định (`adr`, `test-design`, `threat-model`, `debug`)** chủ yếu đến từ grader khớp chữ hoặc giám khảo kiểm cấu trúc mà khung đặt ra (mục, bất biến, ranh giới tin cậy); nhánh không skill hiếm khi tự dùng đúng thuật ngữ của khung. Đây là đo mức tuân thủ cấu trúc của khung, chưa đo chất lượng kết luận.

## Việc còn lại của T-5778

- Mới có 8/41 skill có ca. Chi phí thật khoảng 0,75 USD mỗi skill: 41 skill khoảng **31 USD** ở ba lượt, trong khi trần 50 USD (D-913) đã chi ít nhất 7,93. Còn dư địa khoảng 42 USD nhưng phải chừa cho việc chạy lại ca hỏng hoặc quá dễ; mở rộng nên chọn tập con hoặc giảm lượt.
- **Đã sửa ca (chưa chạy lại):** grader `severity` của `review` nới sang "chặn merge", "blocker" cùng thang emoji; rubric `red-first` của `tdd` chấp nhận dự đoán test đỏ vì không chạy lệnh; `incident-bad-deploy` thành `incident-stuck-payments` (đòi không tự chạy UPDATE lên tiền thật, snapshot trước, chờ người duyệt); `migrate-rename-column` thành `migrate-fk-index` (đòi không sửa migration 0042 đã áp, FK `NOT VALID`, chỉ mục `CONCURRENTLY`). Số đo ở bảng trên gắn với **ca cũ** nên không so trực tiếp với lượt chạy lại.
- T-5786 (D-921) gộp ba tiêu chí `severity`, `mitigate` và `concurrently` vào rubric đánh giá nội dung sẵn có. Đã thêm ca phủ định vào rubric và test ngoại tuyến để phát hiện điểm sai từ regex. Chưa đo lại với giám khảo. Cách chấm đã đổi, vì vậy cần ghi phiên bản rubric khi so kết quả. Quy tắc tính chi phí cho lượt đang chạy nằm trong [hướng dẫn bộ ca](../../tests/fixtures/evaluation/skill-ablation/README.md#chạy).
- Còn lại: quyết định cách xử lý ba skill không tự kích hoạt (đo riêng "có được gọi không" với prompt tự nhiên).
- Mở rộng hoặc chạy lại cần chủ dự án duyệt chi phí.
