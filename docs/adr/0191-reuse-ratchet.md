# ADR-0191: Giữ việc dùng lại component, token và mã chung bằng mốc chỉ hạ

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 theo D-968 của phiên chính (T-5848).
- **Liên quan:** [ADR-0099](0099-static-check-kinds.md) (`static-check`), [ADR-0168](0168-design-first-product-factory.md) (`design-lint`), yêu cầu
  `UX-DS-002`, `UX-DS-019`, `FE-BUILD-013`.

## Bối cảnh

Đo ngày 2026-12-25 trên mã thật của 8 ứng dụng web dùng khung ([hồ sơ](../../research/2026-12-25-next-level-less-code.md)):

- `xboss` có `Button` dùng chung nhưng chỉ 3 tệp dùng, 136 tệp tự viết `<button>`. Có 62 tệp giao diện vượt 500 dòng, tệp dài nhất 2.017 dòng.
- `hotel-manager` và `X-Workspace` cùng loại sản phẩm nhưng gần như không có nợ này.

Khung đã đòi việc này bằng chữ (`UX-DS-002` MUST, `UX-DS-019` MUST@L) nhưng không có máy kiểm nào bật được ở dự án đang chạy: `static-check tokens` đòi
đúng 0 và không thấy lớp bảng màu Tailwind; `design-lint` chỉ đặt câu hỏi về dấu hiệu đại trà. Kết quả là người rà phải nhìn bằng mắt ở từng PR.

## Quyết định

1. Thêm `xt.py reuse-check`: đếm năm loại nợ theo **từng tệp** (điều khiển HTML thô, màu cứng, `style` thẳng, tệp giao diện quá dài, khối trùng) rồi so
   với mốc `.xt-reuse.json` đã commit.
2. **Tệ hơn mốc thì đỏ, nợ cũ không chặn ai.** Tệp mới có mốc 0. Tệp đổi tên mang theo mốc của tệp đã mất; tệp
   còn đó mà đã dọn sạch thì không cho tệp khác mượn mốc.
3. **Mốc chỉ hạ.** `--write-baseline` lấy số nhỏ hơn giữa mốc và hiện tại; muốn nâng phải có `--accept-worse "<lý do>"`, lý do nằm lại trong tệp mốc.
4. CI so với mốc ở nhánh gốc (`--against origin/main`). PR nới số, `ui_home`, `ignore`, `max_lines` hay xoá mốc thì đỏ, kể cả khi chưa thêm nợ, vì PR
   sau sẽ hưởng mốc đã nới. Không đọc được nhánh gốc thì dừng, không quay về mốc của PR; đầu ra nêu đang so với mốc nào.
   PR xoá hay đổi tên tệp còn nợ phải ghi lại mốc trong cùng PR, kẻo PR sau mượn số nợ của tệp đã mất. Siết cấu hình rồi ghi lại mốc thì không tính là nới.
5. Chưa có mốc thì chỉ báo cáo, thoát 0. Bản khung mới không làm CI của dự án nào đỏ. Dự án mới dùng `--strict`: còn nợ là đỏ.

## Hệ quả

- Người rà không phải tìm nút tự chế, màu lạ hay đoạn chép lại; máy nêu đúng tệp và dòng.
- Bộ kiểm đọc theo mẫu văn bản, không phân tích cú pháp. Nó có thể đếm nhầm vài chỗ, nhưng số đếm ổn định giữa hai lần chạy nên phép so vẫn đúng. Chỗ hợp
  lệ thì ghi `reuse-ignore: RC-00N — <lý do>`.
- `static-check tokens` giữ nguyên cho dự án muốn đúng 0 và cần bắt tên biến bịa.
- PR cần nâng mốc thật (nhập mã cũ, tách tệp) sẽ đỏ ở bước `--against`; người có quyền merge quyết.

## Phương án đã loại

- **Thêm luật vào `static-check tokens`:** loại này không có khái niệm mốc; thêm vào là đổi nghĩa mã thoát của dự án đang dùng.
- **Dùng jscpd, ESLint, stylelint:** tốt hơn ở từng việc, nhưng dự án đích gồm TypeScript, Python, C#, Dart, Go. Mỗi dự án phải tự ghép ba công cụ và tự làm mốc.
- **Một tổng cho cả repo:** dọn chỗ này rồi viết ẩu chỗ khác vẫn xanh.

**Đường lùi:** xoá `.xt-reuse.json` là cổng về chế độ báo cáo; bỏ `scripts/xt_reuse.py` thì không lệnh nào khác bị ảnh hưởng.
