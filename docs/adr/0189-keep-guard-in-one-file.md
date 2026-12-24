# ADR-0189: Giữ `guard.py` một tệp, dừng lộ trình tách

- **Trạng thái:** Đã chấp nhận ngày 2026-12-24 theo D-960 của phiên chính (T-5831; R-53 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- **Thay:** phần `guard.py` của [ADR-0090](0090-split-guard-and-xt-monoliths.md) và mục 1 của
  [ADR-0093](0093-guard-split-order-and-sibling-loader.md) (thứ tự tách), cùng D-695. Phần `xt.py` của ADR-0090 giữ nguyên. Mục 3 và 4 của
  ADR-0093 vẫn là điều kiện nếu sau này có ai tách.

## Bối cảnh

ADR-0090 muốn tách `guard.py` để dễ bảo trì. Sau một tháng chưa lát mã nào được làm. T-5831 định đổi thứ tự: bộ nạp, cụm MCP, cụm Edit, sau cùng
mới tới lõi, vì hồ sơ quét ghi cụm MCP khoảng 425 dòng và cụm Edit khoảng 2.468 dòng.

Đo lại ngày 2026-12-24 trên cây cú pháp của `guard.py` (26.342 dòng) cho thấy hai con số đó là **bao đóng**, tức gồm cả hàm mà luật Bash cũng
dùng. Phần chỉ MCP và Edit dùng nhỏ hơn nhiều:

| Phần | Dòng |
|---|---|
| Chỉ MCP dùng | 140 |
| Chỉ Edit dùng | 220 |
| Hai cụm dùng chung, Bash không dùng | 125 |
| **Tách được** | **485 (1,8 %)** |

Phiên chính đo lại bằng một script khác và ra 458 dòng (1,7 %).

Ba dữ kiện nữa:

- **Tách không bớt xung đột.** Từ 2026-11-24 có 47 commit sửa `guard.py`: 6 commit đụng ba phần trên, không commit nào chỉ đụng chúng.
- **Tách không nhanh hơn.** Biên dịch ba phần đó mất khoảng 7,5 trên 434 mili giây.
- **Cụm từ xa (`git`, `gh`, `push`) mà D-695 chọn** cần dời lõi 389 định nghĩa trước, kéo theo 73 chỗ vá trong test, trên đúng tệp giữ hàng rào.

## Quyết định

1. Không tách `guard.py`. Mọi luật ở một tệp; trần dòng giữ nguyên, nới trần vẫn cần ADR.
2. Mã phụ trợ mà thiếu nó thì quyết định của guard không lỏng đi (như `guard_log.py`, `pwsh_plain.py`) vẫn đặt ở tệp riêng cạnh guard. **Luật thì không**
   được nạp bằng `_beside`: hàm đó nuốt mọi lỗi thành `None`, nên thiếu tệp là mất luật mà không ai biết.
3. Đóng T-5831 và T-3987…T-3990 là không làm. Giữ `scripts/xt_guard_profile.py` để đo lại.

## Hệ quả

- `guard.py` vẫn lớn và khó đọc. Mục tiêu bảo trì của ADR-0090 cho tệp này không đạt; ADR này nhận điều đó thay vì để năm task treo.
- Hàng rào không có thêm bộ nạp, danh sách cài, kiểu lệch phiên bản hay ca hỏng nào.
- Giảm thời gian hook đi theo đường khác (T-5827).

## Phương án đã loại

- **Tách ba phần, nạp ngay:** đúng ADR-0093, nhưng mọi lời gọi Bash cũng nạp luật Edit và MCP, đổi lấy 1,8 % số dòng.
- **Tách ba phần, nạp theo chế độ:** Bash không trả giá, nhưng thêm một đường hỏng phải kiểm ở mọi nơi nạp guard, cùng lợi ích 1,8 %.
- **Dời phần chỉ Bash dùng (khoảng 21.700 dòng) sang tệp khác:** cách duy nhất làm Edit và MCP nhanh khi không có bytecode ghim. Phải rà phần lớn chỗ vá
  trong test, chưa chứng minh được quyết định không đổi, và tệp mới vẫn gần 22.000 dòng.

**Mở lại khi:** có bộ phân tích cú pháp shell thật thay phần lõi, hoặc có cụm luật mới từ 1.000 dòng mà lõi không dùng chung.

**Giới hạn phép đo:** đồ thị theo tên toàn cục, không thấy tên đọc động. Hai cách đo lệch nhau 27 dòng, không đổi kết luận.

**Đường lùi:** quyết định mới; không có mã nào để hoàn lại.
