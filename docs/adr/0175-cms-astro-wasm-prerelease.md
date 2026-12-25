# ADR-0175: Ngoại lệ có hạn cho phụ thuộc tiền phát hành của Astro CMS

- **Trạng thái:** Đã chấp nhận ngày 2026-12-21 theo D-922 của phiên chính, hạn 2027-01-21; hạn thay bởi [ADR-0181](0181-january-deadlines.md) (2027-03-02). Từ 2026-12-25 lockfile ở `astro@7.5.2`: ngoại lệ `get-tsconfig` áp cho bản này theo D-970.
- **Triển khai:** T-5787 kiểm bằng `tests.test_packs`.

## Bối cảnh

Astro 7.5.1 và 7.5.2 khai `@astrojs/compiler-rs ^0.6.0`. Bản 0.6.0 của trình biên dịch kéo binding
WASM tùy chọn cùng phiên bản. Binding ghim chính xác `@emnapi/core` và `@emnapi/runtime` ở
`2.0.0-beta.3`. Bản ổn định của hai gói emnapi thuộc dòng 1.x. Việc override xuống 1.x sẽ đi ngoài
hợp đồng của binding, dù peer range của `@napi-rs/wasm-runtime` chấp nhận 1.x.
Cả hai bản Astro cũng ghim `get-tsconfig@5.0.0-beta.7`. Bản ổn định của gói này là 4.14.8.

## Yếu tố quyết định

- Giữ đúng hợp đồng phiên bản trình biên dịch do Astro khai.
- Giữ binding WASM tùy chọn để các môi trường thiếu binding native vẫn có đường chạy.
- Giới hạn ngoại lệ BASE-DEP-019 đến đúng các gói, phiên bản và nhánh phụ thuộc đã biết.

## Phương án đã xét

1. Override emnapi về 1.x và `get-tsconfig` về 4.x. Loại beta nhưng đi ngoài các phiên bản mà trình biên dịch và Astro hỗ trợ.
2. Hạ Astro về dòng 7.4 để dùng compiler-rs 0.5.x. Phải kiểm lại tương thích của gói CMS và vẫn cần kiểm riêng các phụ thuộc tiền phát hành của Astro.
3. Giữ phiên bản và lockfile hiện tại, ghi ngoại lệ có hạn và thêm kiểm tra ngoại tuyến. Giữ đường chạy upstream và phát hiện khi ngoại lệ lan sang nhánh khác.

## Quyết định

Chọn phương án 3 theo D-922. Đến hết **2027-01-21**, lockfile của `site-cms-ts` có hai ngoại lệ BASE-DEP-019.

- Cho phép `@emnapi/core@2.0.0-beta.3` và `@emnapi/runtime@2.0.0-beta.3` dưới
  `@astrojs/compiler-binding-wasm32-wasi@0.6.0` và peer snapshot tương ứng của `@napi-rs/wasm-runtime@1.3.0`.
- Cho phép `get-tsconfig@5.0.0-beta.7` dưới `astro@7.5.1`.

Kiểm tra lỗ hổng vẫn giữ nguyên.

Nguồn registry xác minh ngày 2026-12-21 gồm [Astro 7.5.1](https://registry.npmjs.org/astro/7.5.1),
[Astro 7.5.2](https://registry.npmjs.org/astro/7.5.2),
[binding WASM 0.6.0](https://registry.npmjs.org/@astrojs%2fcompiler-binding-wasm32-wasi/0.6.0) và
dist-tags của [emnapi core](https://registry.npmjs.org/-/package/@emnapi%2fcore/dist-tags) và
[emnapi runtime](https://registry.npmjs.org/-/package/@emnapi%2fruntime/dist-tags),
cùng dist-tags của [get-tsconfig](https://registry.npmjs.org/-/package/get-tsconfig/dist-tags).

## Hệ quả

- Giữ nguyên chuỗi phụ thuộc của upstream, tránh ghim sai ABI.
- Môi trường dùng fallback WASM tiếp tục nhận hai bản emnapi beta và Astro tiếp tục dùng `get-tsconfig` beta.
- Chủ trì đợt harden rà lại khi binding chuyển sang emnapi ổn định, khi Astro chuyển sang `get-tsconfig` ổn định
  hoặc khi có advisory. Chậm nhất đến hạn phải bỏ ngoại lệ sau khi nâng bản, hoặc đánh giá lại bằng ADR mới.

## Xác nhận

`python3 -m unittest tests.test_packs` kiểm tra toàn bộ phiên bản tiền phát hành đã phân giải và các cạnh snapshot tương ứng.
Cài `pnpm install --frozen-lockfile` trong bản sao starter để kiểm tra hợp đồng cài đặt.
