# ADR-0183: Định dạng blueprint 2, ghi đủ đầu vào của lần ghép

- **Trạng thái:** Đã chấp nhận ngày 2026-12-23 theo D-944 của phiên chính (T-5806, R-12 và R-60 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- Bổ sung [ADR-0012](0012-blueprint-by-scale-and-task-iteration-cap.md) (hai tệp) và [ADR-0030](0030-essential-items-not-capped-at-m.md) (`--feature`);
  không thay điều nào của hai ADR đó.

## Bối cảnh

Frontmatter của `BLUEPRINT.md` thiếu ba đầu vào của lần ghép: có `--include-may` hay không, một tệp hay hai tệp, và phiên
bản khung. Vì vậy:

- không máy nào ghép lại đúng cấu hình cũ được; quên một cờ là mất trạng thái (R-12);
- không biết blueprint đã cũ so với khung đang cài (R-11);
- không phát hiện được hai tệp thuộc hai lần ghép khác nhau (R-14);
- backlog trộn mọi mục SHOULD, nên không thấy mục nào sẽ thành MUST khi lên quy mô (R-60).

Năm task của đợt này đều cần thêm dữ liệu vào tệp. Đổi định dạng từng lần thì dự án đích phải ghép lại năm lần.

## Quyết định

**1. Khoá frontmatter.** Tệp chính thêm năm khoá, backlog thêm ba khoá có dấu `✓`:

| Khoá | Giá trị | Backlog |
|---|---|---|
| `format` | `2` | ✓ |
| `framework` | `VERSION` của khung đang ghép; không đọc được thì bỏ khoá | ✓ |
| `include_may` | `true` hoặc `false` | |
| `layout` | `split` (hai tệp) hoặc `single` (`--full`) | |
| `compose_id` | 12 ký tự hex | ✓ |

`compose_id` là băm SHA-256 rút gọn của cấu hình, phiên bản khung và tập (ID, mức, chữ quy phạm). Nó không gồm ngày, trạng
thái hay gốc liên kết. Cùng đầu vào ra cùng giá trị; hai tệp có giá trị khác nhau là cặp lệch.

**2. Backlog ba phần.** `## Bắt buộc khi lên M`, `## Bắt buộc khi lên L`, `## Tuỳ chọn`. Phần của mỗi mục tính bằng chính
`effective_level`, nên gồm cả sàn theo loại tài liệu và mục thiết yếu của `--feature`; không đọc chuỗi `MUST@M`. Phần rỗng
thì bỏ. Dòng mục giữ nguyên dạng, công cụ cũ vẫn đọc được. Bản một tệp giữ thứ tự cũ.

**3. Tệp định dạng 1 vẫn đọc được.** `include_may` suy từ có mục MAY của khung hay không, `layout` suy từ khoá `backlog`.
Mọi nơi cần cấu hình cũ gọi `blueprint_config` của `scripts/xt_blueprint.py`. Lần ghép kế ghi ra định dạng 2; không có
bước chuyển đổi riêng.

**4. Hạn miễn trừ.** Cú pháp chốt:

```text
— Miễn: <lý do> · Duyệt: "<lời chủ dự án>" <ngày> · Hạn: YYYY-MM-DD
```

ADR này chỉ chốt chữ viết. Chưa máy nào kiểm `Hạn` (T-5820 làm).

## Phương án đã loại

- Tệp phụ JSON cạnh blueprint: thêm một tệp có thể mất hoặc lệch, đúng loại lỗi đang sửa.
- Ghi mức gốc vào từng dòng (`SHOULD (MUST@M)`): công cụ cũ không đọc được dòng, và mọi dòng đều đổi trong diff.
- Ghi nguyên lệnh đã chạy: phải phân tích lại chuỗi shell, và đường dẫn trong lệnh chỉ đúng ở máy đã chạy.
- `compose_id` ngẫu nhiên mỗi lần ghép: ghép lại không đổi gì vẫn sinh diff.

## Hệ quả và kiểm

- Lần ghép lại đầu tiên sau khi nâng khung làm backlog đổi thứ tự mục. Diff lớn một lần; trạng thái và ghi chú không đổi.
- `framework` nằm trong `compose_id`, nên nâng khung rồi ghép lại thì giá trị đổi dù chữ mục không đổi.
- `python3 -m unittest tests.test_blueprint_format`.

**Đường lùi:** công cụ 3.49.0 đọc được tệp định dạng 2 vì nó bỏ qua khoá lạ và nhận cùng dạng dòng mục. Ghép lại bằng bản đó
là về định dạng 1, trạng thái giữ nguyên.
