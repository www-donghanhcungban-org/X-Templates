---
title: Mã thật ở các dự án dùng khung và công nghệ để viết ít mã hơn
kind: research
updated: 2026-12-25
---

# Mã thật ở các dự án dùng khung và công nghệ để viết ít mã hơn (2026-12-25)

> Yêu cầu của chủ dự án: nghiên cứu khung, các dự án và nguồn ngoài, rồi nâng khung để viết ít mã hơn, chất lượng cao, bảo mật, đẹp, ít phải rà và đúng
> kiến trúc. Lượt [quét ngày 23/12](2026-12-23-deep-scan-v3.49.0.md) soi bên trong khung; lượt này soi **mã sản phẩm**. Kế hoạch đi kèm:
> [PLAN-less-code-2026-12-25](../docs/autopilot/PLAN-less-code-2026-12-25.md).

## 1. Kết luận

1. **Khung mạnh ở luật và máy kiểm, yếu ở mã dùng lại.** Không dự án web nào dùng bộ component mà khung khuyên (shadcn/ui trên Base UI). Mỗi dự án tự viết lại
   nút, bảng, form, đăng nhập, nhật ký, hàng đợi.
2. **Gói khởi đầu lệch với thực tế.** 7 trên 8 ứng dụng web dùng React 19, 6 trong số đó dùng Next.js 16. Gói `web-api-ts` cho giao diện HTML/JS/CSS
   thuần, nên dự án sinh từ gói (`english-center-manager`) có một tệp `app.js` 1.798 dòng.
3. **Có component dùng chung chưa đủ, phải có máy giữ.** `xboss` có `Button` nhưng 3 tệp dùng, 136 tệp tự viết `<button>`.
4. **Khung chép quá nhiều mã vào dự án.** Khoảng 1,25 triệu dòng mã khung nằm ở 19 repo. `X-System-in4` có 717 dòng sản phẩm và 74.431 dòng khung.

## 2. Cách đo

- Bản chép nông nhánh mặc định của 21 repo, ngày 2026-12-25. Chỉ đọc.
- "Mã khung" là tệp mã trong `.xtemplates`, `.claude`, `.agents`, `.codex`. "Mã sản phẩm" bỏ thêm test, tài liệu, tệp sinh ra.
- Năm loại nợ đo bằng `xt.py reuse-check` ([ADR-0191](../docs/adr/0191-reuse-ratchet.md)). Bộ đo đọc theo mẫu văn bản nên số là gần đúng.

## 3. Tám ứng dụng web

| Dự án | Nền | Dòng sản phẩm | Điều khiển thô | Màu cứng | Dòng vượt trần 500 | Dòng trong khối trùng |
|---|---|---:|---:|---:|---:|---:|
| dhcb | Vite, React 19 | 390.380 | 1.028 | 8.184 | 11.690 | 3.951 |
| xboss | Next 16 | 206.207 | 1.594 | 10.671 | 25.964 | 3.277 |
| x-shop | Next 16, Medusa | 76.451 | 29 | 2 | 351 | 165 |
| hotel-manager | Next 16 | 72.586 | 17 | 2 | 0 | 80 |
| X-Company | Next 16 | 60.611 | 61 | 0 | 0 | 94 |
| X-Workspace | Next 16 | 32.179 | 82 | 0 | 0 | 120 |
| english-center-manager | HTML và JS thuần | 11.280 | không đo | 0 | không đo | 38 |
| Xgold | Next 16 | 11.080 | 61 | 37 | 542 | 58 |

- Hai dự án lớn nhất gánh gần hết nợ giao diện. Bốn dự án mới hơn gần sạch.
- **Không có mã trùng giữa các dự án web** (0 khối 10 dòng). Các dự án không chép của nhau mà viết lại từ đầu, nên một lỗi phải sửa ở nhiều nơi. Đăng nhập là
  ví dụ: hai dự án dùng `better-auth`, `x-shop` dựa vào Medusa, `dhcb`, `xboss`, `X-Company` và `english-center-manager` có mã đăng nhập riêng.

## 4. Nguồn ngoài (đọc 2026-12-25)

| Mục | Bản ổn định | Ý nghĩa với khung |
|---|---|---|
| [Next.js](https://nextjs.org/blog) | 16.5.3, LTS tới cuối 2028 | Nền mà đa số dự án web đang dùng |
| [shadcn](https://ui.shadcn.com/docs/changelog) | CLI 4.24.1; Base UI là mặc định từ 7/2026 | Có registry riêng, skill và MCP cho agent |
| [Base UI](https://base-ui.com/react/overview/releases) | 1.10.0 | Hộp thoại, chọn, thực đơn có sẵn bàn phím và focus |
| [Better Auth](https://github.com/better-auth/better-auth/security/advisories) | 1.7.32 | Bớt mã đăng nhập, đổi lại phải cập nhật nhanh: nhiều lỗ hổng trong 2026 |
| [Drizzle](https://github.com/drizzle-team/drizzle-orm/releases) | 0.45.4; 1.0 còn thử nghiệm | Chưa nên chọn cho gói mới |
| [Kysely](https://github.com/kysely-org/kysely/releases/latest) | 0.29.10 | Đã có ở gói cũ và ở `hotel-manager` |
| [ZenStack](https://github.com/zenstackhq/zenstack/releases/latest) | 3.10.5 | Sinh CRUD và quyền từ schema. Bản này vừa sửa lỗi cho phép và từ chối sai, nên không giao quyền truy cập cho nó |
| [PGlite](https://www.npmjs.com/package/@electric-sql/pglite) | 0.6.4 | PostgreSQL chạy trong tiến trình, bỏ được Docker khi dev và test |
| [TypeScript](https://devblogs.microsoft.com/typescript/) | 7.1.2 | Bản native |

**Plugin của Claude Code vẫn chưa thay được cách chép harness.** [Tài liệu](https://code.claude.com/docs/en/plugins/loading) nói phiên cloud không nạp
marketplace do repo khai. Điều kiện xét lại của ADR-0097 chưa xảy ra, nên đường giảm mã chép vẫn là artefact `.pyz` (pha P5).

**An ninh:** `hotel-manager` đang ở `better-auth` 1.7.9. Các lỗ nghiêm trọng đã vá ở 1.7.7; còn lại GHSA-q747-mqgr-4gh7 (số điện thoại, vá ở 1.7.16), mã
không thấy dùng tính năng này. Dự án đã có PR nâng (#189, #191).

## 5. Hướng chọn

1. **Máy giữ việc dùng lại** ở mọi dự án, kể cả dự án cũ (T-5848).
2. **Gói `web-app-ts`** đúng nền đang dùng, trong đó khai một tài nguyên một lần thì có bảng, form, kiểm quyền, kiểm dữ liệu, nhật ký (T-5849, T-5850).
3. **Bật cổng ở dự án thật** rồi dọn dần nơi nợ lớn (T-5851).
4. **Ngừng chép mã khung** bằng artefact (T-5852).

## 6. Giới hạn

- Chưa đo chi phí hay thời gian làm một tính năng trước và sau. Số dòng là thước đo thay thế.
- Đếm dòng theo tên tệp cho từng chủ đề (đăng nhập, nhật ký…) không đủ chính xác nên không đưa vào bảng.
- Phần nguồn ngoài đọc qua trang tóm tắt; phiên bản npm đã tra lại ở registry.
