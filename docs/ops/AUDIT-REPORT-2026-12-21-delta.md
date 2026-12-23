# Rà thay đổi sau 3.47.0 ngày 21/12/2026

Mốc rà ban đầu trên main là `d630c60e`. Khoảng `9ef4409d..d630c60e` có 85 tệp đổi, trong đó G7 yêu cầu rà 36 tệp ngoài tài liệu. Ba lượt rà độc lập chia theo phạm vi guard và định tuyến, đo giao diện, CI và đánh giá cùng phụ thuộc. Một lượt khác xác minh đối kháng cả bảy phát hiện cam ban đầu, phát hiện thêm một phụ thuộc beta và kiểm lại bản sửa. Cả 13 nhóm giữ mức rút gọn theo phạm vi thay đổi.

## Kết quả

Sổ [AUDIT-STATUS](AUDIT-STATUS.md) ghi 8 cam và 2 xanh. Đã sửa 8 mục. Hai mục cam về phiên bản phụ thuộc có ngoại lệ đến hết 21/01/2027 theo [ADR-0175](../adr/0175-cms-astro-wasm-prerelease.md).

| Phạm vi | Cách tái hiện trên bản cũ | Kiểm tra sau sửa |
|---|---|---|
| AUD-CODE-099…101, AUD-DOC-360 | Chụp hai đường dẫn `/a/b` và `/a_b`, thay trang thứ nhất bằng trang thứ hai. So ảnh vẫn đạt. Canvas trống có gradient CSS cũng đạt. Chuỗi 4 ký tự thay dữ liệu RGBA hoặc ngưỡng NaN cho kết quả sai. | T-5785, Chromium, so ảnh theo URL và đọc bitmap. Test thêm nét di chuyển chỉ đổi alpha. |
| AUD-TEST-1068…1069 | Đổi bí danh hoặc thêm nhà cung cấp không đổi vân tay cũ. Ba câu phủ định vẫn khớp từ khóa blocker, snapshot, CONCURRENTLY. | T-5786, kiểm bảng chuẩn và vai, bỏ điểm regex, kiểm cấu trúc rubric với ca âm. |
| AUD-DOC-361…362 | Đối chiếu trợ giúp CLI về lượt đang chạy và đầu vào của xt_review_ceiling. | D-921, sửa hướng dẫn chi phí và phân biệt effort khai với mức chạy thực. |
| AUD-SEC-1030…1031 | So hai lockfile và metadata upstream. Ép bản ổn định sẽ vượt hợp đồng major của gói cha. | D-922, kiểm bản phân giải và cạnh phụ thuộc. Sáu biến thể dùng trực tiếp qua importer đều bị bắt sau sửa. |

## Bằng chứng và giới hạn

Ba Gate trong [PLAN](../archive/autopilot/PLAN-harden-2026-12-21.md) đều exit 0. Bộ test pack sau khi thêm ca importer đạt 39 test. `pnpm install --frozen-lockfile` và `pnpm build` trên bản sao CMS ở Linux đều exit 0. `audit check --strict` exit 0.

Chưa đo lại giám khảo tính phí và chưa chạy trực tiếp fallback WASM. Cần kiểm G7 trên main sau khi gộp các bản sửa. Báo cáo này không thay chữ ký phát hành.


## Kiểm tra sau khi gộp ngày 22/12/2026

[PR #1382](https://github.com/www-donghanhcungban-org/X-Templates/pull/1382), [PR #1383](https://github.com/www-donghanhcungban-org/X-Templates/pull/1383) và [PR #1384](https://github.com/www-donghanhcungban-org/X-Templates/pull/1384) đã gộp. Mốc rà bản sửa trên main là `5bbef9a4`. Cây Git ở mốc này trùng với cây đã rà tại `f6ac2792`.

Khi rà chéo, sáu biến thể khai trực tiếp gói beta ở importer từng qua test. Bản sửa bắt cả sáu và giữ nguyên lockfile. CI #1384 còn gặp lỗi Git xóa `maintenance.lock` giữa hai bước quét tệp. Trace Git xác nhận commit tạo kho tạm từng sinh tiến trình bảo trì nền. Cấu hình riêng cho lệnh đó loại bỏ tiến trình nền, giữ phép quét và thêm đối chứng phát hiện rò rỉ. Cả 27 test hợp đồng sandbox và 14 tình huống với bubblewrap đều đạt. CI đã qua sau sửa.
