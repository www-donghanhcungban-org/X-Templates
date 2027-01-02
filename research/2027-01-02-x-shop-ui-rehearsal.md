# T-5991 · Nâng rồi lùi x-shop và so hướng dẫn giao diện

Ngày 2027-01-02. Làm trên bản sao tạm, không đẩy gì lên x-shop. Kết quả tác vụ này tách riêng với
[T-5980](2027-01-01-x-shop-cycle.md).

| Mốc | Giá trị |
|---|---|
| x-shop `master` | `ab51ccf` |
| Khung cũ | 3.51.0 (`12c010c0`) |
| Ứng viên | `main` sau #1618 cộng nhánh T-5989 (`d1688cca`), chưa phát hành |
| Runtime | Node 24.21.0, pnpm 10.28.0. x-shop đòi Node 26, trình cài gói cảnh báo `Unsupported engine` |

## Kết quả

| Phép kiểm | Sau nâng | Sau lùi |
|---|---|---|
| `pnpm test`: domain, storefront, backend | 302, 1.486, 3.626 qua | 302, 1.486, 3.626 qua |
| `pnpm lint`, `pnpm typecheck` | exit 0 | không chạy lại |
| Tích hợp `checkout-submit` trên PostgreSQL 16 và Redis 7.2 | 42 qua | không chạy |
| Tích hợp `catalog-model`, `catalog-search` | 93 qua | không chạy |

- Cài lần hai không đổi tệp nào.
- Mã ứng dụng không đổi. Chỉ đổi `.claude/`, `.xtemplates/`, khoá chú thích trong `xt.yaml` và hai tệp
  `.xtemplates-new`.
- Lùi bằng `git stash push --include-untracked`, sau đó `git status --porcelain` trống.
- Không gọi thanh toán thật. VNPAY trong test dùng cấu hình giả của x-shop.

## So hướng dẫn trước và sau nâng

Cùng một đề (ảnh, giá và giỏ phải cùng biến thể), mỗi bản một agent đọc mã rồi đề xuất. Hai lượt chấm bằng
model nhẹ, không biết nguồn, đảo thứ tự.

| Lượt | Đứng đầu | Điểm bản trước | Điểm bản sau |
|---|---|---|---|
| 1 | Bản trước | 6 | 5 |
| 2 | Bản sau | 6 | 8 |

Câu đứng đầu thắng ở cả hai lượt, nên **chưa phân biệt được** hai bản. Không kết luận bản nâng cho hướng dẫn
giao diện tốt hơn.

## Cùng biến thể trên giao diện chạy thật

`pnpm e2e` trên bản đã nâng, thêm một bài tạm chỉ nằm trong bản sao: 4 ca qua ở desktop và mobile. Chọn
"Đầm lụa hai dây", màu Đỏ, size S:

| Nơi | Giá trị |
|---|---|
| Ảnh trang sản phẩm và ảnh giỏ | cùng tệp `demo/do.svg?view=front` |
| Giá trang sản phẩm và giỏ | 1.150.000 ₫ |
| Yêu cầu thêm vào giỏ | một `variantId`, số lượng 1 |
| Dòng giỏ | "Đỏ / S" |

Chỉ thử một sản phẩm với dữ liệu demo. Chữ thay thế của ảnh trong giỏ không ghi màu. Bài kiểm dùng Chromium
156.0.8078.4 do Playwright của x-shop tải.

## Chỗ hở ở x-shop, mới suy từ mã

Chưa tái hiện bằng test, nên chưa phải lỗi đã xác nhận:

- Ảnh trong giỏ lấy `thumbnail` của backend, có thể không đúng màu đã chọn.
- Server không so giá khách đang thấy khi thêm vào giỏ.
- Đổi màu được trong lúc đang thêm, và phản hồi về chậm có thể hiện dưới màu mới.
- Màu không có ảnh riêng lẫn ảnh chung thì thư viện ảnh hiện ảnh của mọi màu.

## Chưa kiểm

- Toàn bộ `pnpm test:integration` và toàn bộ E2E, CI từ xa.
- E2E trên bản đã lùi. Mã ứng dụng hai bản giống nhau.
