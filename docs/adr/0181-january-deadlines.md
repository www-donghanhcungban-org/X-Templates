# ADR-0181: Ba hạn 21/01/2027 của gói mẫu và dự án đích

- **Trạng thái:** Đã chấp nhận ngày 2026-12-23 theo D-938 của phiên chính (T-5800, R-02 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- Gia hạn ngoại lệ của [ADR-0175](0175-cms-astro-wasm-prerelease.md) (chỉ đổi hạn, giữ nguyên các bản ghim).

## Bối cảnh

Ba việc cùng hết hạn ngày 2027-01-21, trùng với hạn của 137 hàng nợ audit:

1. gói `web-api-ts` hết `support_until`;
2. ngoại lệ giữ lõi 3.29.0 của X-Scanner (D-609);
3. ngoại lệ phụ thuộc tiền phát hành của gói `site-cms-ts`.

Trước ADR này không có máy nào báo trước cho dự án đích khi gói sắp hết hỗ trợ.

Dữ kiện tra ngày 2026-12-23:

- `astro` 7.5.3 (ra ngày 2026-12-21) vẫn ghim `get-tsconfig` 5.0.0-beta.7 và `@astrojs/compiler-rs` ^0.6.0. Binding WASM
  0.6.0 vẫn ghim hai gói emnapi 2.0.0-beta.3. `@emnapi/core` mới có 2.0.0-rc.1; bản ổn định vẫn là 1.11.3.
- X-Scanner vẫn đặt trần 1.048.576 byte mỗi tệp trong `scripts/_commit-guard.sh`. `xt.py` hiện 1.276.314 byte, `guard.py`
  1.493.912 byte. Commit gần nhất của repo đó là 2026-11-20.
- Gói `web-api-ts` đang được `pack-web-api.yml` kiểm ở mỗi PR liên quan và có dự án đích dùng thật.

## Quyết định

| Việc | Hạn mới | Điều kiện kết thúc sớm |
|---|---|---|
| `web-api-ts` tiếp tục được hỗ trợ; hàng nợ AUD-DATA-011 theo cùng hạn | 2027-06-30 | CI của gói đỏ quá 14 ngày, hoặc có bộ chạy migration ngoài giao dịch thì thay index của migration 0005 |
| X-Scanner giữ lõi 3.29.0 | 2027-04-30 | `xt.py` và `guard.py` cùng xuống dưới 1 MiB, hoặc X-Scanner tự miễn hai đường dẫn đó |
| Ba bản ghim beta của `site-cms-ts` (AUD-SEC-1030, AUD-SEC-1031) | 2027-03-02, bằng `support_until` của gói | Astro ra bản không ghim beta, hoặc có advisory cho một trong ba gói |

`doctor` cảnh báo khi gói đã cài còn 45 ngày hỗ trợ trở xuống, và khi đã hết.

## Phương án đã loại

- Dời cả ba tới cùng một ngày mới. Sẽ tạo lại đúng tình huống dồn hạn này.
- Ngừng hỗ trợ `web-api-ts` đúng hạn. Gói là đường khởi tạo mặc định của khung và chưa có gói thay.
- Ép emnapi về 1.x và `get-tsconfig` về 4.x. Vẫn đi ngoài hợp đồng phiên bản của Astro, như ADR-0175 đã phân tích.

## Hệ quả và kiểm

- Ba hạn cách nhau ít nhất hai tháng.
- `python3 -m unittest tests.test_packs tests.test_pack_support` kiểm hạn gói khớp hàng nợ và cảnh báo của `doctor`.
- `python3 scripts/xt.py registry --strict` đỏ khi ngoại lệ X-Scanner quá hạn.

**Đường lùi:** đổi lại ngày trong `pack.json`, `registry.json` và hàng nợ tương ứng.
