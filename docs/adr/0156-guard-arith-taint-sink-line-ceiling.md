# ADR-0156: Guard chặn giá trị nhiễm vào biến số nguyên và tên đích động, nới trần dòng của guard thêm 109 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-10 (T-5328, AUD-HAR-855, 860, 870; nguyên tắc danh sách đóng D-611; thứ tự sửa D-770).
- **Liên quan:** [ADR-0140](0140-guard-arith-unknown-source-line-ceiling.md), [ADR-0144](0144-guard-git-write-options-closed-list-line-ceiling.md), [ADR-0063](0063-guard-canonical-subset.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

ADR-0140 (T-5320) đóng nguồn chữ của AUD-HAR-850 nhưng ghi nợ ba chỗ, base `6a958259` vẫn lọt ở cả hai chính sách:

- **AUD-HAR-855 🟠.** Giá trị lấy từ đầu ra lệnh hay từ tệp đi vào biến số nguyên: `x=$(python3 -c "…chr(96)…"); RANDOM=x`, `… declare -i y=x`, `read -r x < f; RANDOM=x`. Tên đích `-v`/`read` lấy từ biến hay tham số vị trí: `test -v "$n"`, `printf -v "$n" 1`, `read -r "$1"`. Bash đánh giá số học (cả chỉ số mảng, nơi backtick chạy) trên giá trị lúc chạy.
- **AUD-HAR-860 🟢.** Nguồn `printf %b`/`-v` được nhận từ chữ trong đối số nháy kép: `xt.py loop decide --why "… printf %b … (( n ))"` bị BUDGET dù không lệnh đơn nào là `printf`.
- **AUD-HAR-870 🟢.** Hàm nạp gọi qua bí danh: `from importlib.machinery import SourceFileLoader as L; L('x', 'scripts/xt.py').load_module()` không bị luật nạp xt trong tiến trình thấy.

## Quyết định

1. **Tên đích động: chặn.** Các tên đích sau có `$…` hay backtick thì chặn BUDGET, không cần nguồn: toán hạng `-v` của `test`/`[`/`[[`; tên của `read`/`mapfile`/`readarray`; `wait -p`; `printf -v`, chỉ khi `-v` đứng trước chuỗi định dạng, vì printf của bash chỉ nhận cờ ở đó (`printf '%q ' grep -v "$pat"` là dữ liệu). Một `$` đứng riêng là chỗ của `<(…)` sau khi tách token, không tính.
2. **Biến số nguyên nhận giá trị khi lệnh có nguồn nhiễm: chặn.** Nguồn nhiễm là thay lệnh `$(…)`, backtick, tham số vị trí (`ARITH_RAW_RE`), hoặc lệnh `read`/`mapfile`/`readarray`. Chỗ nhận là danh sách đóng:
   - `declare`/`typeset`/`local` có `-i`;
   - gán `RANDOM`/`SRANDOM`/`HISTCMD`/`OPTIND`/`LINENO`/`SECONDS`/`BASH_*` giá trị không phải số, ở đầu lệnh hay qua `declare`/`export`/`readonly`;
   - các biến đó làm tên đích của `read`/`printf -v`/`for`.

   Lệnh không có chữ gợi ý (`ARITH_TAINT_HINT_RE`) thì không tách token lần nữa.
3. **`printf` là nguồn chỉ khi ở vị trí tên lệnh.** Vị trí đó là:
   - đầu lệnh đơn;
   - sau `(`/`$(`/`{`/`!`, hoặc sau `)` của mẫu `case`;
   - sau gán, cờ, số, chuyển hướng đặt trước tên lệnh kèm toán hạng (`2>/dev/null printf`, `x=1 >f printf`), trình bọc (`command`, `builtin`, `env`, `nohup`…), shell, `eval`/`trap`, `coproc` hay từ khoá.

   Guard đọc trên mã ngoài nháy (`bare`). Khi lệnh có shell, `eval`, `trap` hay `source`, guard đọc cả chữ nháy, vì `bash -c "printf …"` chạy chữ đó như mã. Chữ `printf` trong đối số dữ liệu không còn là nguồn.
4. **Bí danh hàm nạp.** `_xt_loader_alias` chỉ gom bí danh có nguồn là hàm nạp (`XT_INPROC_LOADERS`) hay builtin nạp mã (`XT_INPROC_BUILTINS`). Các dạng được gom: `import … as X`, `from … import f as X` (cả `from builtins import exec as e`), gán lại `X = mod.f`, `e = exec`, `e = builtins.exec`. Bảng có nhiều giá trị và giữ tên gốc. Lời gọi `X(…)` bị xét khi bất kỳ ràng buộc nào của `X` là hàm nạp. Vì vậy `import os as run_path; from runpy import run_path; run_path(…)` không che được tên, và thứ tự dựng bảng không đổi kết quả.
5. **Trần dòng `.claude/hooks/guard.py` nâng từ 24.958 lên 25.067 (+109).** Phần thêm gồm:
   - hằng và lý do chặn;
   - tách `_arith_esc_why` và chọn vùng đọc `printf`;
   - `_printf_cmd` (cả bỏ qua chuyển hướng);
   - `_arith_taint_why`/`_arith_targets`/`_int_sink`/`_int_assign`;
   - `_xt_loader_alias` cùng bảng nhiều giá trị.

   Số đo là `wc -l` sau sửa.

Phương án đã xét cho phần `(( x ))` của AUD-HAR-855, tức giá trị nhiễm vào biểu thức số học thường:

- **V — số học nhắc tên cùng biến nhiễm.** ADR-0140 đã đo chặn oan 5/1.448 ở fixture (0,35 %, vượt ngưỡng 0,1 %), ví dụ `while read -r i; do echo $((i*2)); done`, `len="$(wc -c < f)"; (( len > 100 ))`. Không chọn ở lát này.
- **Chỉ chỗ nhận gán số nguyên (chọn).** Đúng phạm vi PLAN. Phần `(( x ))` còn hở, ghi AUD-HAR-894 (🔴, cần task riêng).

Về trần dòng, lý do không tách module hay nén mã giống ADR-0139.

## Hệ quả

- **Lần đo đầu bỏ sót hai chỗ nới.** Bản đầu (`85b387d5`) so trên corpus ra nới 0, nhưng review độc lập vẫn tìm ra hai chỗ nới so với base mà corpus không có ca:
  - `printf` sau chuyển hướng hay sau `)` của mẫu `case` không còn tính là nguồn, ví dụ `o=140; 2>/dev/null printf -v x "a[\\${o}rm -rf ~\\${o}]"; RANDOM=x`;
  - bí danh `import os as run_path` che tên hàm nạp thật.

  Cả hai đã sửa ở mục 3 và 4, có test và fixture `guard-t5328-r2-*`.
- **Đo lại sau sửa.** So quyết định thô base `6a958259`/nhánh ở cả mặc định lẫn `XT_GUARD_POLICY=strict`, đo lại base cùng lúc vì vài quyết định phụ thuộc trạng thái máy. Tập đo gồm 43.639 chuỗi: fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong docs/framework. Kết quả: nới 0.
  - Lệnh base cho qua bị siết 9/29.208 mỗi chính sách (0,031 %): fixture 0/1.295, docs 0/1.215, literals 9/26.698.
  - Cả 9 đều là tên đích động có chủ ý (`read -r "$n"`, `printf -v "$N" x`, `wait -p "$v"`, `if ! test -v "$n"`…).
  - Corpus không chứng minh được nới 0 cho mọi dạng. Các dạng review nêu được giữ bằng test riêng.
- Hết chặn oan của AUD-HAR-860: chữ `printf %b`/`-v` trong đối số nháy kép, `echo printf -v x; (( i++ ))`.
- Chặn oan mới chấp nhận được: `declare -i n=$(wc -l < f)` (đầu ra lệnh vào biến số nguyên; guard không biết đầu ra là số); `read -r line < f; RANDOM=$x`.
- Còn hở, đã ghi nợ:
  - **AUD-HAR-894 🔴**, mục mở cần task riêng: giá trị nhiễm vào `(( x ))`, `$((x))`, `let`, `[[ x -eq … ]]`, chỉ số mảng. Có hai dạng tự chứa chạy lệnh giấu thật trên bash 5.3.9: `o=140; x="$(printf "a[\\${o}touch P\\${o}]")"; (( x ))` (chuỗi định dạng printf tự giải `\NNN`) và `python3 -c "print('a['+chr(96)+'rm -rf ~'+chr(96)+']')" | { read -r x; (( x )); }`.
  - **AUD-HAR-895 🟠**, cùng lớp 855 nằm ngoài danh sách: nameref `declare -n r=RANDOM`, tên đích `getopts`, `select` là nguồn, glob tên tệp độc.
  - **AUD-HAR-896 🟢**, phần còn hở của 870: `getattr(runpy, 'run_path')`, `[runpy.run_path][0]`, gán bộ `f, g = runpy.run_path, 1`.
  - `printf` sau trình bọc có toán hạng không phải cờ/số (`env -C dir printf`) không tính là nguồn. Đó là `printf` ngoài, không có `-v`.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
