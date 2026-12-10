# ADR-0156: Guard chặn giá trị nhiễm vào biến số nguyên và tên đích động, nới trần dòng của guard thêm 92 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-10 (T-5328, AUD-HAR-855, 860, 870; nguyên tắc danh sách đóng D-611; thứ tự sửa D-770).
- **Liên quan:** [ADR-0140](0140-guard-arith-unknown-source-line-ceiling.md), [ADR-0144](0144-guard-git-write-options-closed-list-line-ceiling.md), [ADR-0063](0063-guard-canonical-subset.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

ADR-0140 (T-5320) đóng nguồn chữ của AUD-HAR-850 nhưng ghi nợ ba chỗ, base `6a958259` vẫn lọt ở cả hai chính sách:

- **AUD-HAR-855 🟠.** Giá trị lấy từ đầu ra lệnh hay từ tệp đi vào biến số nguyên: `x=$(python3 -c "…chr(96)…"); RANDOM=x`, `… declare -i y=x`, `read -r x < f; RANDOM=x`. Tên đích `-v`/`read` lấy từ biến hay tham số vị trí: `test -v "$n"`, `printf -v "$n" 1`, `read -r "$1"`. Bash đánh giá số học (cả chỉ số mảng, nơi backtick chạy) trên giá trị lúc chạy.
- **AUD-HAR-860 🟢.** Nguồn `printf %b`/`-v` được nhận từ chữ trong đối số nháy kép: `xt.py loop decide --why "… printf %b … (( n ))"` bị BUDGET dù không lệnh đơn nào là `printf`.
- **AUD-HAR-870 🟢.** Hàm nạp gọi qua bí danh: `from importlib.machinery import SourceFileLoader as L; L('x', 'scripts/xt.py').load_module()` không bị luật nạp xt trong tiến trình thấy.

## Quyết định

1. **Tên đích động: chặn.** Toán hạng `-v` của `test`/`[`/`[[`, tên của `read`/`mapfile`/`readarray`, `printf -v`, `wait -p` có `$…` hay backtick thì chặn BUDGET, không cần nguồn. Một `$` đứng riêng là chỗ của `<(…)` sau khi tách token, không tính.
2. **Biến số nguyên nhận giá trị khi lệnh có nguồn nhiễm: chặn.** Nguồn nhiễm là thay lệnh `$(…)`, backtick, tham số vị trí (`ARITH_RAW_RE`), hoặc lệnh `read`/`mapfile`/`readarray`. Chỗ nhận (danh sách đóng) là `declare`/`typeset`/`local` có `-i`; gán `RANDOM`/`SRANDOM`/`HISTCMD`/`OPTIND`/`LINENO`/`SECONDS`/`BASH_*` giá trị không phải số (đầu lệnh hay qua `declare`/`export`/`readonly`); hoặc các biến đó là tên đích của `read`/`printf -v`/`for`. Lệnh không có chữ gợi ý (`ARITH_TAINT_HINT_RE`) thì không tách token lần nữa.
3. **`printf` là nguồn chỉ khi ở vị trí tên lệnh.** Vị trí đó là đầu lệnh đơn, sau `(`/`$(`/`{`/`!`, hoặc sau gán, cờ, số, trình bọc (`command`, `builtin`, `env`, `nohup`…), shell, `eval`/`trap` và từ khoá. Guard đọc trên mã ngoài nháy (`bare`). Khi lệnh có shell, `eval`, `trap` hay `source`, guard đọc cả chữ nháy, vì `bash -c "printf …"` chạy chữ đó như mã. Chữ `printf` trong đối số dữ liệu không còn là nguồn.
4. **Bí danh hàm nạp.** `_xt_loader_alias` gom `import … as X`, `from … import f as X` và gán lại `X = mod.f` khi `f` thuộc `XT_INPROC_LOADERS`. Lời gọi `X(…)` được xét như gọi chính hàm gốc. Bí danh của builtin (`from builtins import exec as e`) vào luật `XT_INPROC_BUILTINS`.
5. **Trần dòng `.claude/hooks/guard.py` nâng từ 24.958 lên 25.050 (+92).** Phần thêm gồm hằng và lý do chặn; tách `_arith_esc_why` và chọn vùng đọc `printf`; `_printf_cmd`; `_arith_taint_why`/`_arith_targets`/`_int_sink`/`_int_assign`; `_xt_loader_alias`. Số đo là `wc -l` sau sửa.

Phương án đã xét cho phần `(( x ))` của AUD-HAR-855, tức giá trị nhiễm vào biểu thức số học thường:

- **V — số học nhắc tên cùng biến nhiễm.** ADR-0140 đã đo chặn oan 5/1.448 ở fixture (0,35 %, vượt ngưỡng 0,1 %), ví dụ `while read -r i; do echo $((i*2)); done`, `len="$(wc -c < f)"; (( len > 100 ))`. Không chọn.
- **Chỉ chỗ nhận gán số nguyên (chọn).** Đúng phạm vi PLAN. `read -r x < f; (( x ))` còn hở, ghi nợ AUD-HAR-894.

Về trần dòng, lý do không tách module hay nén mã giống ADR-0139.

## Hệ quả

- So quyết định thô giữa base `6a958259` và nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`, trên 43.639 chuỗi: fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong docs/framework. Kết quả nới 0. Các lệnh base cho qua bị siết 9/29.214 mỗi chính sách (0,031 %). Fixture 0/1.299, docs 0/1.215, literals 9/26.700. Cả 9 đều là tên đích động có chủ ý (`read -r "$n"`, `printf -v "$N" x`, `wait -p "$v"`, `if ! test -v "$n"`…), không có chặn oan ngoài lớp đó.
- Hết chặn oan của AUD-HAR-860: chữ `printf %b`/`-v` trong đối số nháy kép, `echo printf -v x; (( i++ ))`.
- Chặn oan mới chấp nhận được: `declare -i n=$(wc -l < f)` (đầu ra lệnh vào biến số nguyên; guard không biết đầu ra là số); `read -r line < f; RANDOM=$x`.
- Còn hở, đã ghi nợ: giá trị nhiễm vào `(( x ))`, `$((x))`, `let`, `[[ x -eq … ]]`, chỉ số mảng (AUD-HAR-894). `printf` sau trình bọc có toán hạng không phải cờ/số (`env -C dir printf`) không tính là nguồn. Đó là `printf` ngoài, không có `-v`; đầu ra `%b` của nó chỉ đi vào biến qua thay lệnh, và đường này bị mục 2 chặn ở chỗ nhận số nguyên, trừ `(( ))` (cùng nợ AUD-HAR-894).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
