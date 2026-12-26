# ADR-0198: Ghim phiên bản và blueprint theo cùng commit của nhánh nhận

- **Trạng thái:** Phiên chính chấp nhận ngày 2026-12-26 (D-984).
- **Triển khai:** Chưa triển khai T-5874.

## Bối cảnh

Ngày 26/12/2026, hai bản sao thử nâng cấp có HEAD tách rời. Đọc
`.xtemplates/VERSION` bằng `git show` ở từng mốc cho kết quả sau.
Các ref dưới đây là dữ liệu cục bộ, chưa xác minh độ mới trên máy chủ.

| Dự án | HEAD thử nâng | origin/main cục bộ | Phiên bản ở hai mốc | Blueprint trên origin/main |
|---|---|---|---|---|
| dhcb | `42d7aa8ac2b06905b70c417695255e6f32180c30` | `e30abbf94e1a721e34bbbedc2f73a4cbec684e4d` | 3.50.0 và 3.40.0 | Không có BLUEPRINT.md ở gốc |
| xboss | `1d3d837d1fcf6cef82c8591b435a5568aca26d03` | `10745a7d0d58fcaa5884b82dee65b9f644936665` | 3.51.0 và 3.34.0 | Có BLUEPRINT.md và BLUEPRINT-BACKLOG.md |

## Yếu tố quyết định

- Một lần đọc phải tái hiện được từ tên repo, nhánh, SHA đầy đủ và ngày quan sát.
- Hoạt động ngoại tuyến, không đổi nhánh hay chạy lệnh trong blueprint của đích.
- Giữ dữ liệu triển khai và cách xét ngưỡng hiện có.

## Phương án

1. Giữ sổ thủ công. Không tốn công đổi CLI nhưng khó truy lại commit đã đọc.
2. Đọc cây đang mở. Ít thao tác nhưng cả hai ca trên đều ghi nhận bản thử quá sớm.
3. Đọc đối tượng Git tại một SHA đã ghim. Cần ref cục bộ đã cập nhật và kiểm tra lỗi đọc.

## Quyết định

Chọn phương án 3 cho T-5874 theo [D-984](../autopilot/DECISIONS.md).
Đối chiếu origin với repo đã khai, phân giải nhánh nhận một lần rồi đọc VERSION,
blueprint và backlog ở cùng SHA. Dùng lại khoá và cách ghi nguyên tử của
`registry pull`. Tách việc lấy dữ liệu khỏi thay đổi ngưỡng theo ngày.

## Hệ quả

Nếu thiếu ref hoặc không đọc được dữ liệu, báo chưa xác định và giữ nguyên
sổ cũ. Chỉ kết luận vắng blueprint khi đã đọc thành công cây Git.
Ngày quan sát không cho biết lần fetch gần nhất.

## Xác nhận

Chưa có hàng rào tự động cho lệnh mới. T-5874 cần kiểm bằng clone có HEAD
khác nhánh nhận, ref thiếu, blueprint hỏng và hai lần đồng bộ cùng dữ liệu.
Kiểm cả trường hợp lần đọc sau lỗi không ghi dở sổ.

## Điều kiện đọc lại

Xét lại khi dự án đích đầu tiên nhận bản qua nhiều nhánh cùng lúc hoặc
không lưu phiên bản và blueprint trong cùng kho Git.
