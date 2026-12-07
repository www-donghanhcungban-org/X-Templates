# ADR-0140: Guard chặn chuỗi chưa biết đi vào số học/chỉ số mảng, nới trần dòng của guard thêm 61 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-07 (T-5320, AUD-HAR-850; nguyên tắc danh sách đóng D-611).
- **Liên quan:** [ADR-0139](0139-guard-closed-lists-find-worktree-line-ceiling.md), [ADR-0119](0119-guard-pr-draft-and-line-ceiling.md), [ADR-0063](0063-guard-canonical-subset.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Rà T-5295 lượt 2–3 (AUD-HAR-850) cho thấy bash đánh giá chỉ số mảng và biểu thức số học trên chuỗi có được lúc chạy. Các chỗ đó gồm `-v` của `test`/`[`/`[[`/`printf`, tên đích của `read`/`declare`, `(( x ))`, `$((x))`, `let`, `[[ x -eq 0 ]]`, `declare -i`, gán vào `RANDOM`/`OPTIND`/…, `a=([x]=1)` và `for ((…))`. Vì vậy backtick dựng gián tiếp vẫn chạy được lệnh: ANSI-C `$'\x60'`, `\140`, `\U00000060`, `\x{160}`, `\540`, hay `printf '%b'`, `echo -e`, backtick chữ gán vào biến, `$` ghép với `(`. Luật `STRICT_RAW` (AUD-SEC-249) chỉ khớp chữ thô nên không thấy các dạng này. Base `730f1334` cũng để lọt, ở cả hai chính sách.

Đây là lớp lỗi lặp lần thứ tư (AUD-SEC-249 → AUD-HAR-846 → AUD-HAR-850), nên áp D-611: dùng danh sách đóng, không vá thêm từng ca.

## Quyết định

Thêm `_arith_source_why` vào tập con chuẩn (`_strict_why`, mã BUDGET, cả hai chính sách):

1. **Thoát dựng ký tự mã: chặn ở mọi nơi.** Áp cho dãy thoát dựng ra `` ` ``, `$`, `(`, `{`, `[`, `]` (`\xHH`, `\x{…}` lấy byte cuối, `\uHHHH`, `\UHHHHHHHH`, octal `\nnn` mod 256 và `\0nnn` của `%b`/`echo -e`), không xét nguồn hay ngữ cảnh. Cách đọc từng dạng đã thử trên bash 5.3.9.
2. **Nguồn chữ cùng ngữ cảnh: chặn.** Nguồn gồm backtick ở bất kỳ đâu, vì mọi backtick sống đã bị chặn từ trước; `$` dạng chữ (trong nháy đơn, `\$`, comment, thân heredoc có nháy); lệnh `printf` có `%b`/`-v`. Lệnh bị chặn khi có thêm ngữ cảnh số học/chỉ số thuộc danh sách đóng `ARITH_CTX_RE` + `ARITH_SEG_RES`. Riêng với `printf`, ngữ cảnh phải nằm ở lệnh đơn khác. Tên đích của `read`/`declare`/… chỉ tính là ngữ cảnh khi có mở rộng `$`.
3. Nâng `LINE_CAPS` của `.claude/hooks/guard.py` từ 24.841 lên 24.902, đúng số đo sau sửa (+61 dòng). Trần của các tệp khác giữ nguyên.

Phương án đã xét (đo chặn oan trên các lệnh base cho qua ở chính sách mặc định: corpus 5.344, literals 18.552, fixture 1.448):

- **A — chỉ xét nguồn ANSI-C.** Chặn khi `$'…'` sau khi giải có backtick hoặc `$(`, cộng thêm `printf %b`/`-v` cùng ngữ cảnh. Chặn oan 2/5.344 ở corpus (0,037 %: `sh -c $'echo $(date)'`) và 2/18.552 ở literals (`printf '%s\n' $'it\'s ok $(date)#tag'`). Phương án này không đóng các dạng chữ thường: `x='`'; test -v "a[${x}…${x}]"`, `read -r x <<< '`'`, `test -v 'a['$'\x24''(…)]'`, `x='$('; RANDOM="a[${x}…)]"`.
- **B — thoát dựng ký tự mã + nguồn chữ cùng ngữ cảnh (chọn).** Chặn oan 0 ở corpus, literals và fixture. Phương án này đóng mọi dạng liệt kê ở AUD-HAR-850 và cả các dạng chữ thường nói trên.
- **V — số học nhắc tên biến cùng biến nhiễm** (`_ifs_tainted`: `$(…)`, `read`). Chặn oan 5/1.448 ở fixture (0,35 %, vượt ngưỡng 0,1 %), ví dụ `while read -r i; do echo $((i*2)); done`, `len="$(wc -c < f)"; (( len > 100 ))`. Không chọn; phần còn hở được ghi nợ.

Về trần dòng, lý do không tách module hay nén mã giống ADR-0139.

## Hệ quả

- Đã so quyết định thô giữa base `730f1334` và nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Kết quả: nới = 0, ngoại lệ mới = 0 trên fixture `guard.json`, corpus (27.402 lượt), literals/worktree/family (39.081 lượt) và 2.354 probe của các lượt rà. Trên 587 lệnh thật trích từ `— Kiểm:` và khối bash của BLUEPRINT/framework/docs, số lệnh bị siết là 0. `[`/`test … -eq` không tính là ngữ cảnh: bash 5.3 không đánh giá số học ở đó, đã thử thật. Chỉ số `a[i]=` chỉ xét ở mã ngoài nháy, vì lớp ký tự regex trong nháy kép (`"XT_[A-Z]"`) không phải chỉ số. Bốn ca fixture `guard-t5295r2-*` đổi mã từ `EVIDENCE_HANDWRITE` sang `BUDGET` vì nay bị chặn sớm hơn.
- Chặn oan mới, chấp nhận được:
  - mọi dãy thoát dựng `` ` `` `$` `(` `{` `[` `]` ở bất kỳ đâu, ví dụ `grep -P '\x60' f`, `printf '\x24'`, `echo -e '\x5b'`;
  - `printf -v n %s 3; (( n > 2 ))`;
  - backtick hay `$` dạng chữ cùng ngữ cảnh số học/chỉ số ở cùng lệnh, ví dụ `(( i++ )) # giá $5`, `git commit -m '…`x`…' && (( n++ ))`.
- Còn hở, đã ghi nợ: giá trị từ đầu ra lệnh hoặc tệp đi vào số học (`x=$(python3 -c …chr(96)…); RANDOM=x`, `read -r x < f; (( x ))`); tên đích lấy từ biến môi trường hoặc tham số vị trí (`test -v "$n"`).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
