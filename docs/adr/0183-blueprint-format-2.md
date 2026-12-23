# ADR-0183: Định dạng blueprint 2, ghi đủ đầu vào của lần ghép

- **Trạng thái:** Đã chấp nhận ngày 2026-12-23 theo D-944 của phiên chính (T-5806, T-5807, T-5808; R-12 đến R-16, R-60 của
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

**5. So trước khi ghi.** `compose` dựng bản mới trong bộ nhớ rồi so với bản cũ:

| Tình huống | Kết quả |
|---|---|
| Mục có trạng thái hoặc ghi chú không còn ở bản mới | Không ghi, nêu ID và cờ bị thiếu, thoát 1 |
| Cặp cũ mất một tệp, hoặc backlog khai tên khác | Như trên; nói rõ không biết đã mất gì |
| Backlog trên đĩa không được khai mà giữ trạng thái riêng | Như trên |
| Dòng có trạng thái mà sai dạng, hoặc cùng ID ghi hai nơi khác nhau | Như trên |
| Đích là tệp có sẵn không phải blueprint | Thoát 2, không cờ nào vượt qua |

`--accept-drop` cho ghi ở bốn dòng đầu. API trả 409 kèm danh sách ID; T-5809 thêm
xác nhận theo đúng danh sách đó, còn khi không biết đã mất gì thì chỉ CLI ghi được.

**6. `compose --refresh`** đọc cấu hình từ bản đang có; cờ truyền kèm thì thắng. ADR-0030 từng loại việc đọc `features` ngầm.
Ở đây người dùng gõ cờ tường minh và lệnh in lại cấu hình đã đọc, nên lý do loại khi đó không còn.

**7. Mục đổi chữ yêu cầu** vẫn về `[ ]`, nhưng ghi chú cũ được giữ sau `· ghi chú cũ:`. Từ khoá đổi thành `Miễn (cũ):`,
`Duyệt (cũ):`, `Kiểm (cũ):`… nên không máy nào nhận là miễn trừ, lời duyệt hay lệnh kiểm.

**8. Ghi cả cặp như một khối** (`scripts/xt_blueprint_pair.py`).

- **Khoá:** `flock` trên chính thư mục chứa cặp tệp, giữ từ lúc đọc cấu hình cũ tới lúc ghi xong. Không có tệp khoá nào để lại.
  Chờ tối đa 30 giây rồi thoát 2. Không có `fcntl`, hoặc hệ tệp không hỗ trợ `flock`, thì không ghi và nói rõ, như ADR-0054.
- **So nguồn:** nội dung hai tệp lúc bắt đầu đọc được so lại ngay trước mỗi lần thay. Khác thì thoát 2, trả lại tệp đã thay,
  giữ phần vừa sửa.
- **Nhật ký** `.BLUEPRINT.md.compose.json` cạnh cặp tệp chứa nội dung cũ và mới kèm băm, ghi trước khi thay tệp nào và xoá khi
  xong. Lỗi giữa chừng thì trả lại bản cũ ngay. Tiến trình chết thì lần `compose` sau làm nốt; nếu backlog hay tệp chính đã bị
  sửa tay từ lúc đó thì chọn phía giữ được phần sửa. Nhật ký hỏng, hoặc hai tệp bị sửa ở hai phía, thì thoát 2 và không đổi gì.
- **Cổng:** `blueprint-status` coi là dòng sai khi còn nhật ký, khi hai tệp khác `compose_id`, hoặc khi chỉ một tệp có khoá đó
  (chết giữa lần nâng từ định dạng 1). Cặp định dạng 1 không có khoá thì không đỏ. `compose` cũng dừng ở cặp lệch như ở cặp
  thiếu tệp, để không âm thầm làm xanh lại.

## Phương án đã loại

- Tệp phụ JSON cạnh blueprint: thêm một tệp có thể mất hoặc lệch, đúng loại lỗi đang sửa.
- Ghi mức gốc vào từng dòng (`SHOULD (MUST@M)`): công cụ cũ không đọc được dòng, và mọi dòng đều đổi trong diff.
- Ghi nguyên lệnh đã chạy: phải phân tích lại chuỗi shell, và đường dẫn trong lệnh chỉ đúng ở máy đã chạy.
- Tự chuyển mục sắp mất vào một phần lưu trữ rồi ghi luôn: tệp phình theo thời gian và người dùng không biết mình quên cờ.
- Vắng cờ thì ngầm giữ giá trị cũ: lệnh cũ của dự án đổi nghĩa mà không báo.
- Cố định thứ tự ghi, tệp nhận mục trước: đúng một chiều đổi quy mô thì sai chiều kia (R-14).
- Tệp khoá riêng: để lại rác trong cây git, xoá nó thì mở lại khe tranh chấp.
- Dùng `state.lock` của `.autopilot/`: blueprint có thể nằm ngoài dự án autopilot, và lần ghép dài hơn hạn chờ của khoá đó.
- `compose_id` ngẫu nhiên mỗi lần ghép: ghép lại không đổi gì vẫn sinh diff.

## Hệ quả và kiểm

- Lần ghép lại đầu tiên sau khi nâng khung làm backlog đổi thứ tự mục. Diff lớn một lần; trạng thái và ghi chú không đổi.
- `framework` nằm trong `compose_id`, nên nâng khung rồi ghép lại thì giá trị đổi dù chữ mục không đổi.
- Script gọi `compose --out` lên blueprint đã đánh dấu mà thiếu cờ nay thoát 1 thay vì 0. Đó là chủ ý.
- Chưa xử lý: chữ tự do ngoài dòng mục và khoá frontmatter riêng của dự án vẫn không được mang sang. Trình soạn thảo không
  dùng khoá này, nên một lần lưu rơi đúng khe rất ngắn giữa phép so cuối và lần đổi tên vẫn có thể bị đè.
- Mục còn `[ ]` mà khung đổi cả chữ lẫn nguồn: máy không biết cuối dòng cũ là nguồn hay ghi chú tự do, nên nêu ID ở stderr
  chứ không dừng.
- `python3 -m unittest tests.test_blueprint_format tests.test_blueprint_diff tests.test_blueprint_pair`.

**Đường lùi:** công cụ 3.49.0 đọc được tệp định dạng 2 vì nó bỏ qua khoá lạ và nhận cùng dạng dòng mục. Ghép lại bằng bản đó
là về định dạng 1, trạng thái giữ nguyên. Phần so trước khi ghi gỡ được riêng bằng cách hoàn tác commit của T-5807.
