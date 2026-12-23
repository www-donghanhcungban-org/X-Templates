# ADR-0182: Gộp nợ guard về năm hàng mẹ, mỗi hàng có điều kiện mở lại

- **Trạng thái:** Đã chấp nhận ngày 2026-12-23 theo D-943 của phiên chính (T-5799, R-01 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- **Thay một phần:** chỉ hạn 2027-01-21 của [ADR-0067](0067-guard-static-limit-layered-defense.md). Ba điều kiện (a), (b),
  (c) để được ghi `chấp nhận` giữ nguyên.

## Bối cảnh

144 hàng nợ `chấp nhận` hết hạn từ 2027-01-20 đến 2027-01-31, 137 hàng cùng một ngày. Đợt trước dời hạn cả lô mà không
xét từng hàng. Ngày 2026-12-23 cả 144 hàng được tái hiện lại trên mã hiện tại; 12 đề nghị đóng hẳn có người thứ hai phản biện, 3 đề nghị bị bác và giữ lại.

Kết quả cho thấy phần lớn hàng của guard là nhiều biểu hiện của ít nguyên nhân: guard đọc chuỗi lệnh, không đọc tệp lúc
chạy và không phân tích cú pháp thật. Vá từng dạng sinh ra dạng mới (ADR-0061, ADR-0067).

## Quyết định

Hàng cùng nguyên nhân chuyển `bác bỏ` với ghi chú `gộp vào <ID>`; dòng cũ ở lại nên lệnh tái hiện không mất. Năm hàng mẹ:

| Hàng mẹ | Nguyên nhân | Hạn |
|---|---|---|
| AUD-SEC-406 🔴 | Nội dung chỉ biết lúc chạy: tên dựng, tệp được nạp, script có sẵn | 2027-02-26 |
| AUD-SEC-1020 🟠 | Guard suy hiệu ứng từ chữ, không từ cú pháp | 2027-03-31 |
| AUD-SEC-740 🟠 | Chặn oan có chủ đích: không chứng minh được an toàn thì chặn | 2027-03-19 |
| AUD-SEC-912 🟠 | Ghi ngoài repo vào `PATH`, `HOME`, tệp khởi động | 2027-03-19 |
| AUD-PERF-013 🟢 | Chi phí quét: tính lại cùng kết quả con nhiều lần | 2027-03-05 |

Hai nhóm nhỏ gộp vào hàng đã có: AUD-SEC-576 (chữ số dính dấu chuyển hướng) và AUD-HAR-351 (nơi khai credential helper).

- Hàng giữ lại phải ghi điều kiện **kiểm được** khiến nó phải mở lại. Không nhận "xét lại sau".
- Mức của hàng mẹ không thấp hơn mức cao nhất của hàng được gộp vào.
- AUD-SEC-406 không được gia hạn lần nữa chỉ bằng đổi ngày. Tới 2027-02-26 phải có một trong hai: kết quả thử sandbox trên
  máy thật (T-5286, T-5275, cần chủ dự án), hoặc quyết định rằng chạy không người trực chỉ được phép trong container. Hiện
  `doctor` đã báo lỗi khi không có sandbox lẫn container.

## Phương án đã loại

- Dời cả lô thêm 90 ngày: lặp lại lỗi cũ, không hàng nào được kiểm.
- Sửa từng dạng trong `guard.py`: tệp ở đúng trần dòng, và mỗi vòng rà lại lộ dạng mới.
- Hạ mức để đóng: giấu rủi ro thật.

## Hệ quả và kiểm

- Không ngày nào có quá 15 hàng cùng hạn.
- `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict --today 2027-02-01` phải thoát 0.
- Các hàng guard sửa được bằng ít dòng (AUD-SEC-126, 127, 347, 348, AUD-HAR-488) có hạn 2027-02-05, làm cùng lô guard kế.

**Đường lùi:** đổi trạng thái hàng con về `chấp nhận`; nội dung cũ còn nguyên trong sổ.
