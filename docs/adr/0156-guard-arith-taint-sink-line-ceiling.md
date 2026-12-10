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
   - gán giá trị không phải số cho `RANDOM`/`SRANDOM`/`HISTCMD`/`OPTIND`/`LINENO`/`SECONDS`/`BASH_*`, hay cho tên được khai `declare`/`typeset`/`local -i` ở bất kỳ đâu trong lệnh. Gán ở đây gồm cả gán đầu lệnh lẫn qua `declare`/`export`/`readonly`, kể cả ngay trong câu khai (`declare -i y=x`, `local -i y; y=$x`). Khai `-i` với giá trị hằng (`declare -i count=0`) không phải chỗ nhận;
   - các biến đó làm tên đích của `read`/`printf -v`/`for`.

   Lệnh không có chữ gợi ý (`ARITH_TAINT_HINT_RE`) thì không tách token lần nữa.
3. **Nguồn `printf` đọc trên mã, không trên chữ trong nháy.** Luật của base (từ `printf` theo sau khoảng trắng, `(`, `!`, `{` hay đầu lệnh đơn) được giữ, nhưng áp lên mã ngoài nháy (`bare`) thay cho `live`.
   - Khi lệnh có shell, `eval`, `trap` hay `source`, guard đọc cả chữ nháy, vì `bash -c "printf …"` chạy chữ đó như mã.
   - Tên lệnh viết có nháy hay `\` (`"printf"`, `'printf'`, `p\rintf`) được nhận qua token: `_ifs_head` của lệnh đơn phải là `printf`. Nếu lệnh đơn không tách token được (chuỗi bị cắt ở `;` nằm trong nháy), mọi dạng `p…r…i…n…t…f` xen nháy hay `\` đều tính là nguồn. Đây là chiều chặt.
   - Chỉ chữ `printf` nằm trong đối số nháy (`--why "… printf %b …"`) không còn là nguồn.

   Bản đầu tự viết bộ quét "vị trí tên lệnh" trên `bare` và cho qua khi không chứng minh được, nên nới so với base. Cách mới không còn bộ quét đó.
4. **Bí danh hàm nạp.** `_xt_loader_alias` chỉ gom bí danh có nguồn là hàm nạp (`XT_INPROC_LOADERS`) hay builtin nạp mã (`XT_INPROC_BUILTINS`). Các dạng được gom: `import … as X`, `from … import f as X` (cả `from builtins import exec as e`), gán lại `X = mod.f`, `e = exec`, `e = builtins.exec`. Bảng có nhiều giá trị và giữ tên gốc. Lời gọi `X(…)` bị xét khi bất kỳ ràng buộc nào của `X` là hàm nạp. Vì vậy `import os as run_path; from runpy import run_path; run_path(…)` không che được tên, và thứ tự dựng bảng không đổi kết quả.
5. **Trần dòng `.claude/hooks/guard.py` nâng từ 24.958 lên 25.067 (+109).** Phần thêm gồm:
   - hằng và lý do chặn;
   - tách `_arith_esc_why` và chọn vùng đọc `printf`;
   - `_printf_cmd`;
   - `_arith_taint_why`/`_arith_targets`/`_int_decls`/`_int_sink`/`_int_name`;
   - `_xt_loader_alias` cùng bảng nhiều giá trị.

   Số đo là `wc -l` sau sửa.

Phương án đã xét cho phần `(( x ))` của AUD-HAR-855, tức giá trị nhiễm vào biểu thức số học thường:

- **V — số học nhắc tên cùng biến nhiễm.** ADR-0140 đã đo chặn oan 5/1.448 ở fixture (0,35 %, vượt ngưỡng 0,1 %), ví dụ `while read -r i; do echo $((i*2)); done`, `len="$(wc -c < f)"; (( len > 100 ))`. Không chọn ở lát này.
- **Chỉ chỗ nhận gán số nguyên (chọn).** Đúng phạm vi PLAN. Phần `(( x ))` còn hở, ghi AUD-HAR-894 (🔴, cần task riêng).

Về trần dòng, lý do không tách module hay nén mã giống ADR-0139.

## Hệ quả

- **Hai lượt đo trên corpus đều bỏ sót chỗ nới.** Corpus đo không có ca cho các dạng này; review độc lập tìm ra chúng.
  - Bản đầu (`100da9b2`) không tính `printf` sau chuyển hướng hay sau `)` của mẫu `case` là nguồn, và để bí danh `import os as run_path` che tên hàm nạp.
  - Bản sửa lượt một (`c6bb4e9e`) vẫn để lọt `printf` sau toán hạng chuyển hướng có nháy, sau từ chứa `{`/`!`, sau từ trộn nháy và sau trình bọc viết với `\`, ví dụ `o=140; 2>'/dev/null' printf -v x "a[\\${o}rm -rf ~\\${o}]"; RANDOM=x`.

  Mục 3 và 4 hiện hành đóng các dạng trên. Test `ArithTaintSinkTest` sinh tổ hợp: 21 tiền tố × 6 chỗ nhận, cộng 4 cách viết tên lệnh. Fixture `guard-t5328-r2-*`/`r3-*` giữ các dạng này. Mục 3 đóng luôn dạng có từ trước base: `"printf" -v …`, `p\rintf -v …`.
- **Đo lại sau sửa lượt hai.** So quyết định thô base `ee4228a5`/nhánh, mặc định và `XT_GUARD_POLICY=strict`, base đo cùng lúc. Tập đo gồm 43.639 chuỗi: fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong docs/framework.
  - Trên tập này, không lệnh nào base chặn mà nhánh cho qua.
  - Lệnh base cho qua bị siết 9/29.208 mỗi chính sách (0,031 %): fixture 0/1.295, docs 0/1.215, literals 9/26.698. Cả 9 đều là tên đích động có chủ ý (`read -r "$n"`, `printf -v "$N" x`, `wait -p "$v"`, `if ! test -v "$n"`…).
  - Probe của hai lượt review chỉ ra một lệnh base chặn mà nhánh cho qua, đúng lớp 860 có chủ ý: chữ `printf %b` trong đối số nháy kép (`git log --format="%h (x) printf %b"; (( n++ ))`).
  - Tập đo không chứng minh được với mọi dạng lệnh rằng không lệnh nào base chặn mà nhánh cho qua.
- Hết chặn oan của AUD-HAR-860, nhưng chỉ khi chữ `printf` nằm trong đối số có nháy. `echo printf -v x; (( i++ ))` vẫn bị chặn như base.
- Chặn oan mới chấp nhận được: `declare -i n=$(wc -l < f)` (đầu ra lệnh vào biến số nguyên; guard không biết đầu ra là số); `read -r line < f; RANDOM=$x`; lệnh đơn không tách token được mà có `p…r…i…n…t…f` xen nháy/`\` cùng `%b`/`-v`.
- Còn hở, đã ghi nợ:
  - **AUD-HAR-894 🔴**, mục mở cần task riêng: giá trị nhiễm vào `(( x ))`, `$((x))`, `let`, `[[ x -eq … ]]`, chỉ số mảng. Có hai dạng tự chứa chạy lệnh giấu thật trên bash 5.3.9: `o=140; x="$(printf "a[\\${o}touch P\\${o}]")"; (( x ))` (chuỗi định dạng printf tự giải `\NNN`) và `python3 -c "print('a['+chr(96)+'rm -rf ~'+chr(96)+']')" | { read -r x; (( x )); }`.
  - **AUD-HAR-895 🟠**, cùng lớp 855 nằm ngoài danh sách: nameref `declare -n r=RANDOM`, tên đích `getopts`, `select` là nguồn, glob tên tệp độc.
  - **AUD-HAR-896 🟢**, phần còn hở của 870: `getattr(runpy, 'run_path')`, `[runpy.run_path][0]`, gán bộ `f, g = runpy.run_path, 1`.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
