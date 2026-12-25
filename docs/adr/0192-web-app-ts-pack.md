# ADR-0192: Gói `web-app-ts` — khai báo tài nguyên một lần trên Next.js và PostgreSQL

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 theo D-968 của phiên chính (T-5849, T-5850). Mục 5 được thay bởi [ADR-0195](0195-web-app-inbox-first.md).
- **Liên quan:** [ADR-0068](0068-software-factory-direction.md) (gói sản phẩm), [ADR-0168](0168-design-first-product-factory.md) (prototype),
  [ADR-0186](0186-web-api-session-and-db-roles.md) (tài khoản cơ sở dữ liệu), [ADR-0191](0191-reuse-ratchet.md) (`reuse-check`).

## Bối cảnh

Đo ngày 2026-12-25 ([hồ sơ](../../research/2026-12-25-next-level-less-code.md)): 7 trên 8 ứng dụng web dùng khung chạy React 19, 6 chạy Next.js 16. Gói duy
nhất cho ứng dụng nghiệp vụ là `web-api-ts` với giao diện HTML thuần, nên dự án mới phải tự dựng lại nút, form, bảng, quyền và phiên. Một màn quản lý ở
`X-Workspace` tốn 518 dòng giao diện. Giữa các dự án không có khối mã trùng nào, tức là mỗi nơi tự viết một kiểu.

## Quyết định

1. **Khai báo là nguồn duy nhất.** Một tệp trong `src/resources/` khai trường, vai trò và ô tìm. Danh sách, form, kiểm dữ liệu, quyền, nhật ký và câu SQL tạo bảng đều đọc
   từ đó. Không sinh mã giao diện: một trang và một form dùng chung cho mọi tài nguyên.
2. **Bảng sinh thành migration có commit**, không tự sửa cơ sở dữ liệu lúc chạy. Test so bảng thật với khai báo.
3. **Cô lập tổ chức ở PostgreSQL** bằng RLS bật và ép, vai trò `app_rw` đặt trong giao dịch. Ứng dụng từ chối khởi động bằng tài khoản đọc được mọi tổ chức.
4. **PostgreSQL nhúng cho dev và test** (PGlite). Người mới chạy hai lệnh là có ứng dụng thật, không cần Docker. CI chạy cùng bộ test trên PostgreSQL 17.
5. **Better Auth cho đăng nhập**, không tự viết băm mật khẩu và phiên. Tổ chức và vai trò do ứng dụng giữ, chưa dùng plugin `organization` vì gói chưa gửi email nên lời mời
   không xác minh được chủ hộp thư.
6. **Base UI cho hộp thoại**, component còn lại là HTML gốc có token. Không chép thư viện component vào dự án.
7. **Mỗi lớp bảo vệ có một ca bỏ lớp đó** ở `mutants.json`. CI chạy hết trong một job vì mỗi ca chỉ mất vài giây.

## Phương án đã xét

- **Thêm giao diện React vào `web-api-ts`:** gói đó có worker, hợp đồng OpenAPI và bản dev Compose. Gộp vào làm cả hai khó hiểu. Loại.
- **shadcn/ui:** chép vài nghìn dòng component vào dự án, trái với mục tiêu ít mã. Không dự án nào của chủ repo đang dùng. Loại.
- **Khung quản trị dựng sẵn (Refine, React Admin, Payload):** nhanh lúc đầu, nhưng quyền và cô lập tổ chức nằm ở tầng ứng dụng, giao diện khó theo thương hiệu. Loại.
- **Drizzle hoặc Prisma:** thêm một nơi khai lược đồ thứ hai. Kysely đã được Better Auth dùng và có sẵn kết nối PGlite. Loại.

## Hệ quả

- Thêm một tài nguyên thường mất khoảng 20 dòng khai báo cùng một migration sinh sẵn.
- Màn có bố cục riêng vẫn phải viết tay, dùng lại hàm đọc ghi và component. Khai báo cố ý không có quan hệ, tệp đính kèm hay phép tính.
- Nâng Next.js, Better Auth là việc của dự án sau khi cài. Repo khung có Dependabot và quét lỗ hổng cho lockfile mẫu.
- Bản dev phải giới hạn nơi Tailwind quét ở `src/`: để mặc định thì nó đọc cả `.data/` đang được ghi và bước biên dịch không kết thúc.

## Đường lùi

Gói chỉ chép vào repo sạch, nên bỏ gói không ảnh hưởng dự án đã cài. Hoàn lại commit này là đủ.
