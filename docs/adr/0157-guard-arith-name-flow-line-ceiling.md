# ADR-0157: Guard chặn giá trị nhiễm đi theo tên vào số học thường, nới trần dòng của guard thêm 97 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-10 (T-5333, AUD-HAR-894, 895, 896; thứ tự sửa D-777; nguyên tắc danh sách đóng D-611).
- **Liên quan:** [ADR-0156](0156-guard-arith-taint-sink-line-ceiling.md), [ADR-0140](0140-guard-arith-unknown-source-line-ceiling.md), [ADR-0065](0065-guard-allowlist-dynamic-expansion.md), [ADR-0063](0063-guard-canonical-subset.md).

## Bối cảnh

ADR-0156 (T-5328) chặn giá trị nhiễm khi nó vào biến số nguyên, nhưng để hở biểu thức số học thường. Base `f4324e0c` (origin/main sau khi T-5328 merge, #1145) lọt ở cả hai chính sách:

- **AUD-HAR-894 🔴.** Bash đánh giá lại giá trị của biến nhắc tên trong `(( x ))`, `$((x))`, `let`, `[[ x -eq 0 ]]` và chỉ số mảng. Chỉ số mảng trong giá trị đó chạy được lệnh. Hai dạng tự chứa đã chạy thật trên bash 5.3.9: `o=140; x="$(printf "a[\\${o}touch P\\${o}]")"; (( x ))` và `python3 -c "print('a['+chr(96)+'rm -rf ~'+chr(96)+']')" | { read -r x; (( x )); }`.
- **AUD-HAR-895 🟠.** Chỗ nhận số nguyên qua nameref (`declare -n r=RANDOM; r=x`), tên đích của `getopts`; `select` và glob tên tệp (`for g in a\[*`, `: a\[*; RANDOM=_`, `x=(a\[*)`) là nguồn.
- **AUD-HAR-896 🟢.** Hàm nạp gọi qua đối tượng trung gian: `getattr(runpy, 'run_path')`, `[runpy.run_path][0]`, gán bộ `f, g = runpy.run_path, 1`.

Phương án V của ADR-0140 (số học nhắc tên bất kỳ khi lệnh có nguồn nhiễm bất kỳ) đã đo chặn oan 0,35 % fixture, vượt ngưỡng 0,1 % của D-777.

## Quyết định

1. **Luồng theo tên (AUD-HAR-894).** Chặn BUDGET khi một tên nhắc trong biểu thức số học hay chỉ số mảng mang giá trị nhiễm do chính lệnh gán. Guard dùng lại `_arith_texts` để lấy các biểu thức đó. Tên nhiễm gồm:
   - đích của `read`/`mapfile`/`readarray`/`select`/`getopts` và tên mặc định của chúng (`REPLY`, `MAPFILE`, `OPTARG`);
   - đích `printf -v`;
   - tên được gán giá trị có thay lệnh, backtick hay tham số vị trí;
   - mảng `(…)` có glob;
   - biến `for` trên danh sách như vậy, hoặc không có `in` (lấy `$@`).

   Nhiễm lan qua gán nhắc tên đã nhiễm (`y=$x`, `declare`/`export`) và qua nameref theo hai chiều. Đồ thị lan được duyệt một lượt nên tuyến tính.
2. **Không nhiễm.** Các giá trị sau không làm tên nhiễm:
   - biến chỉ gán số, `$((…))`, độ dài `${#x}`;
   - thay lệnh chỉ ra số, theo danh sách đóng: `nproc`, `echo <số>`, `date +%s`, `getconf _NPROCESSORS_ONLN`, `wc -l/-c/-m/-w < tệp`, nối bằng `||`/`&&`. Giá trị phải là trọn thay lệnh đó, và lệnh không định nghĩa lại tên (`STRICT_REDEF_RE`) hay nhắc `PATH`. `test_fast` của `xt.yaml` dùng `"$(nproc 2>/dev/null || echo 2)"` trong `$((…))`, và harness chạy lệnh đó qua guard (LOOP-STOP-027).
3. **Biến số nguyên (AUD-HAR-895).** Bổ sung vào danh sách của ADR-0156 (giữ nguyên bảng tên khai `-i` của ADR-0156: `-i` gán hằng không là chỗ nhận):
   - `declare/typeset/local -n` trỏ tới biến số nguyên (cả tên khai `-i` trong lệnh) hay tên động là chỗ nhận;
   - tên đích thứ hai của `getopts` là tên đích;
   - `select`/`getopts` là nguồn;
   - glob `*`/`?` ở mã ngoài nháy, ngoài `((…))`, cũng là nguồn.
4. **Hàm nạp qua đối tượng trung gian (AUD-HAR-896).** Khi gán từ biểu thức không phải tên hay thuộc tính đơn, guard tìm tên hàm nạp trong tên, thuộc tính hay chữ của biểu thức. Vị trí hàm được gọi không tính, vì `re.compile(…)` trả về kết quả chứ không phải hàm. Gán bộ ràng buộc mọi tên đích. Lời gọi thẳng trên biểu thức đó (`getattr(runpy, 'run_path')(…)`) cũng được xét.
5. **Cách viết thay trong lý do chặn.** `[ "$n" -gt 9 ]`, `test`, `expr "$n" + 1` và `printf %d` không đánh giá số học; đã thử trên bash 5.3.9 với giá trị `a[$(touch P)]`. Vòng `for … in $(…)` giữ câu gợi ý của AUD-SEC-397.
6. **Trần dòng `.claude/hooks/guard.py` nâng từ 25.067 (ADR-0156) lên 25.164 (+97).** Phần thêm gồm hằng, lý do chặn, `_arith_flow_why`, `_flow_tainted`, `_flow_links`, `_gaps` và `_xt_loader_word`. Số đo là `wc -l` sau sửa. Lý do không tách module giống ADR-0139.

Phương án đã đo trên cùng tập 43.639 chuỗi của ADR-0156 (fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong docs/framework). Phép đo so quyết định thô của base với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Base được đo lại liền trước nhánh, vì luật `xargs rm` phụ thuộc tệp `.pyc` có trong cây. Hai dòng đầu đo trên base `c6bb4e9e` (nhánh T-5328 trước khi merge). Dòng chọn đo lại trên base `f4324e0c` sau khi rebase. Ngoài corpus, guard còn chạy 181 probe so trên cùng base: probe review lượt 1–2 của T-5328, bốn nhóm `printf` (chuyển hướng có nháy, `{`/`!`, trộn nháy, `\command`), `"printf"`/`p\rintf`, và các probe của T-5333. Kết quả nới 0.

| Phương án | Nới | Siết trên lệnh base cho qua (mỗi chính sách) |
|---|---|---|
| V (ADR-0140): số học nhắc tên + nguồn nhiễm bất kỳ | — | 0,35 % fixture (đo ở ADR-0140) |
| Luồng theo tên, chưa có danh sách chỉ-ra-số | 0 | 6/29.205 (0,021 %) |
| **Luồng theo tên + danh sách chỉ-ra-số (chọn; base `f4324e0c`)** | **0** | **3/29.194 (0,010 %)** |

Ba lệnh bị siết đều là luồng nhiễm thật mà guard không biết đầu ra là số:

- `seq 1 3 | while read -r i; do echo $((i*2)); done`;
- `n="$(grep -n foo f | cut -d: -f1)"; sed -n "$((n-25)),$((n+5))p" f`;
- một lệnh kiểm tag cũ trong docs có `t="$(git log …)"; test "$((now - t))" -lt 900`.

Hai lệnh đầu là đối chứng `adr65r2-397-control-*` của AUD-SEC-397 ("cách viết thay chạy được"). Fixture, `tests.test_guard_strict` và `tests.test_guard_signoff5` đổi kỳ vọng sang chặn, kèm cách viết thay bằng `expr`. Hai tệp test này nằm ngoài `files:` ban đầu của T-5333. Không sửa thì cổng commit và CI đỏ, vì chúng ghim đúng hành vi mà quyết định này đổi. Phiên chính chọn phương án sửa kỳ vọng (A), không chọn ngoại lệ "chỉ ra số" cho ống `seq | while read` hay `grep -n | cut` (B): B phải phân tích ống lệnh và có nguy cơ hở (`seq -f` in được chữ tuỳ ý). Hook không chặn sửa ngoài `files:`, nên lý do được ghi ở đây.

Phương án không chọn: nhận bộ lọc số (`[[ $x =~ ^[0-9]+$ ]]`, `${x//[^0-9]/}`). Luật không theo thứ tự lệnh nên không biết bộ lọc chạy trước hay sau. Ngoài ra guard viết lại `${x//p/r}` thành `${x}${x}` trước lượt quét sau, nên bộ lọc không còn thấy được.

## Hệ quả

- Hai dạng tự chứa của AUD-HAR-894, các dạng của 895 và 896 bị BUDGET hay STAGE_APPROVE ở cả hai chính sách. Test và fixture `guard-t5333-*` giữ hành vi này. `tests.test_guard_audit1019.ArithFlowTest` chạy từng dạng trên bash thật trong thư mục tạm: dạng bị chặn tạo được tệp `P`, cách viết thay thì không.
- Còn hở, chấp nhận theo mô hình:
  - luật đọc theo tên trong cùng một lệnh, không theo dõi giá trị qua tệp hay qua lần gọi Bash khác;
  - `cd a\[*/ && RANDOM=${PWD##*/}` chỉ bị chặn vì có glob cùng chỗ nhận số nguyên; luồng qua `PWD` vào `(( ))` không có nguồn nhiễm thì không bị chặn;
  - thay lệnh trong danh sách chỉ-ra-số vẫn tin tên lệnh trên `PATH` của người dùng.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
