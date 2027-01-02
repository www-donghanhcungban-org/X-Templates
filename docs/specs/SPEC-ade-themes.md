# SPEC-ADE-THEMES — Orbital Studio

**Trạng thái:** Draft · 02/01/2027. Chủ dự án chốt phong cách viễn tưởng Orbital Studio và chọn nhóm 05–08 (Cryo, Lunar, Void, Titan) để đưa vào PR. Bốn palette bên dưới là phạm vi đề xuất phát triển, không phải bản app đã hoạt động. Cryo là mặc định đề xuất; các concept 01–04 để tham khảo, chưa thuộc phạm vi triển khai.

- [SPEC-ADE](SPEC-ade-living-blueprint.md), [ADR-0215](../adr/0215-ade-native-desktop.md), [PLAN ADE](../autopilot/PLAN-ade-living-blueprint-2027-01-02.md).
- Design Theatre là một chế độ tạo/duyệt sản phẩm: preview Desktop/Tablet/Mobile, pin feedback theo revision, reel so sánh A–G, Claude Code/Codex, duyệt thiết kế (không phải quyền build/merge/release). Living Blueprint map vẫn là chế độ riêng.

## 1. Bộ theme đề xuất

Cùng layout, nội dung, chức năng, ngữ nghĩa Gate, mật độ và kích thước; chỉ thay vỏ ADE. Không đổi CSS/theme, ảnh, màu hoặc trạng thái của sản phẩm trong preview. Theme ID là khóa ổn định theo phiên bản, không dùng tên hiển thị làm ID.

| ID | Hiển thị | Nền | Panel | Chữ chính | Chữ phụ | Accent | Accent phụ |
|---|---|---|---|---|---|---|---|
| cryo | 05 Cryo — phòng lab băng/bạc, mặc định đề xuất | #101B29 | #1D2D43 | #F2F8FF | #C1CEDF | #92DFFF | #AFC9EE |
| lunar | 06 Lunar — ánh trăng sáng | #EFF3F9 | #FFFFFF | #172438 | #41536D | #4C3FB7 | #14688A |
| void | 07 Void — tối giản, ít hiệu ứng | #080A0C | #15191E | #F2F4F7 | #B0BBCA | #9CB5CC | #CBD6E2 |
| titan | 08 Titan — gunmetal/đồng | #171616 | #292522 | #FAF2E8 | #D5C3B3 | #F0B381 | #FFCE93 |

Các giá trị là design token đề xuất, cần kiểm ở control/state thực, không chỉ bảng màu. Giữ màu trạng thái ngữ nghĩa tách theme: pass, waiting, fail, unknown, disabled; dùng icon + text cùng màu. Nền/nét trang trí không được làm giảm độ đọc. Chữ trên nút accent phải có foreground tương phản phù hợp, không lấy mặc định chữ trắng.

Đối chiếu tĩnh ngày 02/01/2027: tỷ lệ tương phản nhỏ nhất giữa bốn màu chữ/chữ phụ/accent/accent phụ và hai màu nền/panel theo công thức luminance tương đối sRGB lần lượt là Cryo 8,23:1; Lunar 5,58:1; Void 8,32:1; Titan 8,30:1. Đây chỉ là tám cặp màu mỗi theme, chưa đo text trên nút, opacity, focus, ảnh nền, trạng thái hay UI thật.

## 2. Kiến trúc native theme pack

Dùng Avalonia ResourceDictionary/ThemeVariant (C#/.NET 10 LTS) với catalog manifest có `id, display_name, version, mode, tokens, background_ref, reduced_motion` và schema đóng. Một bộ view/template, không fork 4 XAML khác nhau. Token semantic cho surface/foreground/muted/border/focus/accent/state và spacing, type, hit target; theme chỉ thay resource được phép. Không cho theme pack tùy chạy code, command, network, URL từ ngoài, hoặc thay policy/credentials. Tài nguyên ảnh tĩnh được đóng gói và duyệt nguồn, tùy chọn tắt hoàn toàn; không video hoặc chuyển động liên tục làm nền. Theme high-contrast hệ thống/override phải có ưu tiên; reduced motion tồn tại độc lập.

Theme Picker/preview cùng một fixture cho bốn theme đã chọn; chọn, quay lại mặc định, lưu lựa chọn local từng người/máy, khôi phục sau restart và khi theme cũ không còn. Chuyển theme không gọi agent/model, không sửa PLAN/evidence, không restart worker, không thay layout, không đổi dữ liệu hay approval. Trạng thái lỗi load theme: fallback tĩnh và báo, không mất phiên. Bật/tắt nền, độ sáng hiệu ứng, tôn trọng setting OS. Không thêm theme store/download từ xa vào MVP.

## 3. Preview và test design-first

Dùng [Vườn Nắng offline fixture](../ops/ui-pilot/README.md) tại mốc main khảo sát (hoặc dữ liệu DHCB minh họa). Luồng low stock → chọn Hồng còn 3 → Kem hết hàng → quay lại inventory. So hai revision đã đóng băng A/B trước khi mở rộng reel; A–G là sức chứa/đích design, không tự chi bảy model calls. Preview là frame capture cùng engine/viewport/target, mở browser disposable riêng để tương tác khi cần; chưa hứa ba WebView nhúng, overlay hoặc physical device. Pin feedback giữ source/candidate hash, journey/state, engine, viewport/DPI, capture time, stable element ID/label và normalized bounds. Đổi revision → stale pin, không tự reattach/approve. Các receipt 320/1280 của fixture không phải tablet hoặc ADE host acceptance. Đảo vị trí A/B khi đánh giá người dùng.

## 4. Acceptance theme (đề xuất)

- TH-01: Bốn ID đã chọn hợp lệ, theme switch nhanh, không reload worker/call model; trạng thái, diff, pin, approval, preview source hash giữ nguyên.
- TH-02: Chữ thường đạt tương phản tối thiểu 4.5:1, chữ lớn và biên control/focus cần thiết ≥3:1 theo ngưỡng dự án; không chỉ đo swatch, đo hover/selected/error, tất cả theme. Đo thực tế trước khi tuyên bố tuân thủ.
- TH-03: Native keyboard, screen reader, IME Việt, 100/150/200% DPI; zoom/canvas và pin có đường list tương đương; reduced motion, high contrast và tắt background.
- TH-04: Mở/chuyển 4 theme khi stream event/log với fixture 100/1.000 node, đo p95 UI, CPU/RSS/VRAM, cold/warm. So Cryo/Void, không suy rằng theme native nhanh khi chưa đo; nền tĩnh mặc định.
- TH-05: Lưu/khôi phục lựa chọn, theme hỏng/thiếu asset fallback mặc định không mất phiên. Không có request mạng hoặc code chạy từ theme pack.
- TH-06: Ảnh tham chiếu 8 bộ chỉ minh họa; triển khai 05–08. Duyệt thiết kế độc lập với build/Gate, và giữ điều kiện release. Không chạy kiểm thử tấn công bị giới hạn, giữ Gate hiện hành, ghi blocker nếu không thể kiểm hợp lệ.

Nguồn kỹ thuật: [Avalonia cross-platform](https://docs.avaloniaui.net/docs/fundamentals/cross-platform-architecture), [custom rendering](https://docs.avaloniaui.net/docs/graphics-animation/custom-rendering), [accessibility](https://docs.avaloniaui.net/docs/app-development/accessibility). Đọc ngày 02/01/2027; phiên bản runtime/theme API ghim ở P0.
