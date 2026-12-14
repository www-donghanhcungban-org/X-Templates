# ADR-0165: Guard nhận mọi tên hàm trước `()`, chỉ tin ranh giới thân hàm đơn giản chứng minh được; nới trần dòng của guard thêm 60 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-14 (T-5601, AUD-SEC-1001, AUD-SEC-1002; hai lượt rà độc lập #1227; cổng ký harden D-854).
- **Liên quan:** [ADR-0162](0162-guard-tree-glob-root-dotdot-dyn-key-line-ceiling.md), [ADR-0142](0142-guard-tree-closed-list-really-closed.md), [ADR-0043](0043-size-budget.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Lượt rà cổng ký 2026-12-13 tìm ra hai lỗ 🔴 có từ trước ở luật quét thân hàm (AUD-SEC-660/661):

- **AUD-SEC-1001.** `FUNC_DEF_RE` chỉ nhận tên hàm bắt đầu bằng chữ-số. Bash chạy được hàm tên `.g`, `@g`, `!g`, `~g`, `,g`, `^g`, `]g`, nên `.g() { bash; }; echo '…' | .g` qua ở cả hai chính sách.
- **AUD-SEC-1002.** Luật chỉ xét chiều "thân dùng biến bị gán lại sau định nghĩa". Chiều ngược lại lọt: `g() { t=.claude/settings.json; }; t=out.txt; g; echo x > $t`.

Hai bản sửa đầu đều bị rà độc lập #1227 trả REQUEST CHANGES:

- **Lượt một (head `7e7f4601`):**
  - 🔴 tên đích có nháy (`export 'd=…'`) không thấy;
  - 🟠 mọi `)`/`}` giữa lần gán và lần dùng bị tính là dấu đóng, nên chặn oan `v=$(f)`, `case`, `$((…))`;
  - 🟢 `FUNC_DEF_RE` chạy bậc hai.
- **Lượt hai (head `4890c5ef`):** bản đó đoán ranh giới thân bằng cách đếm `{`/`}` theo hai cách, "sớm nhất" và "muộn nhất". Cả hai cách đều đoán sai được bằng lệnh hợp lệ:
  - `echo {{ ;`, `}{`, `$(date) {`, `arr=( { )` làm phép đếm thêm `{` ở chỗ không phải vị trí lệnh;
  - `>& }`, `[[ … && } ]]`, `arr=(\n}\n)` làm phép đếm nhận `}` không đóng nhóm;
  - `export $'\x74=…'` không được giải mã.

  Ngoài ra, view bỏ dấu nháy còn đọc cả chữ trong nháy đơn và comment như mã, nên chặn oan `echo 'x=2'`, `# n=2`. Đây là lớp lỗi thứ ba nối nhau trên cùng một cách làm, nên đổi thiết kế thay vì vá tiếp từng ca.

`guard.py` đã ở đúng trần 25.459 dòng.

## Quyết định

1. **Tên hàm theo danh sách đóng** (1001, D-611).
   - Tên là mọi từ đứng ngay trước `()`, như `_func_names`. Chỉ trừ từ gán (`a=()`, `a+=()`, `a[0]=()`), vì bash không nhận chúng là định nghĩa hàm.
   - Ranh giới trái là đầu chuỗi, khoảng trắng hay `;&|()<>` và backtick. Không nhận dấu nháy hay `$`, vì tên có nháy hay `$` thì bash báo "not a valid identifier". Nhờ vậy `grep "foo()"` hay `python3 -c "print()"` không còn bị coi là định nghĩa.
   - Phần nhìn trước của từ gán dừng ở ký tự tách, nên regex chạy tuyến tính.
2. **Chỉ tin ranh giới thân hàm khi thân đơn giản chứng minh được** (1002, bảo thủ). `_simple_close` đọc trên view `bare` (chữ nháy, `\x`, comment và `}` của `${…}` đã xoá). Thân `{ … }` là đơn giản khi đủ cả các điều kiện sau:
   - dấu đóng là `}` đầu tiên sau `{` mở thân, đứng sau `;`, `&` đơn hay xuống dòng, và theo sau là ký tự tách;
   - thân không có `{` (ngoài `${`), ngoặc ngoài `$(…)`/`$((…))` một tầng không chứa `;`, backtick, `[[`/`]]`, `<<`, `>&`/`<&` không theo số, `case`/`select`/`coproc`.

   Với thân đơn giản, biến gán trong thân mà còn dùng sau dấu đóng là không biết (`BUDGET`). Các trường hợp còn lại không cố đoán ranh giới; khi đó biến gán sau điểm mở thân mà còn dùng sau lần gán đó là không biết. Các trường hợp đó gồm:
   - thân không chứng minh được là đơn giản;
   - thân từ khoá (`if`, `for`, `((`…);
   - view mà guard bỏ dở (`why`);
   - quá 64 định nghĩa (khi đó xét từ định nghĩa đầu).

   Thân `( … )` chạy ở shell con nên bỏ qua. Định nghĩa được tìm trên `bare`, nên `x()` trong chuỗi nháy không được đếm.
3. **Tên đích viết bằng nháy hay mở rộng là không biết** (rà #1227). `_quoted_decl` đọc theo loại ký tự của `_CodeView`, không dựng lại chữ.
   - Áp cho đối số của `export`/`declare`/`typeset`/`readonly`/`local`/`read`/`mapfile`/`readarray`/`unset`/`printf -v` sau định nghĩa hàm.
   - Nếu phần tên (trước dấu `=` ở mã) của một từ có chữ trong nháy hay `$`/backtick thì guard không đọc chắc tên đích. Ví dụ: `export 't=…'`, `export $'\x74=…'`, `t"x"=1`, `"$n=…"`.
   - Khi đó, nếu sau định nghĩa còn dùng biến, kết quả là `BUDGET`.
   - Giá trị trong nháy (`export X="a b"`) không tính. Chuyển hướng và comment kết thúc phần đọc.
   - View bỏ dấu nháy của bản trước được gỡ, nên `_late_assigned` trở lại đúng như base.
4. **Trần dòng `.claude/hooks/guard.py` nâng thêm 60 dòng, từ 25.459 (ADR-0162) lên 25.519.** Phần thêm gồm:
   - `_body_assigned`, `_assigned_used`, `_simple_close`, `_quoted_decl`;
   - các hằng `FUNC_DEFS_MAX`, `FUNC_BODY_RE`, `SIMPLE_SUBST_RE`, `BODY_AMBIG_RE`, `BODY_END_OK`, `DECL_WORD_RE`;
   - `FUNC_DEF_RE` viết thành nhiều dòng.

   Phần đọc biến dùng được gộp vào `_var_uses`. Số đo là `wc -l` sau sửa.

Phương án đã xét cho trần dòng:

- **A — dời mã sang mô-đun riêng cạnh `guard.py` (ADR-0043).** Bộ cài chỉ chép hook được `settings.json` đăng ký và tệp chúng nạp qua `$(dirname "$0")/…` (`registered_hooks`). Mô-đun Python mới mà `guard.py` nhập sẽ không được chép sang dự án đích. Khi đó guard lỗi lúc nhập, và hook fail-open thì cho qua mọi lệnh. Muốn làm được phải sửa `scripts/install.py` và test bộ cài, ngoài `files:` của task.
- **B — ADR nâng trần (chọn).** Không đổi cách cài.

Phương án đã xét cho 1002:

- **A — có dấu đóng khối bất kỳ giữa lần gán và lần dùng** (lượt một). Chặn oan lệnh lành.
- **B — đoán dấu đóng sớm nhất và muộn nhất bằng đếm `{`/`}`** (lượt hai). Đoán sai được bằng lệnh hợp lệ, xem Bối cảnh.
- **C — chỉ tin thân đơn giản chứng minh được, còn lại coi là không biết (chọn).** Không cần đoán đúng ranh giới trong trường hợp khó. Lối thoát cho lệnh lành bị chặn là viết thân đơn giản hơn, hay ghi script bằng Write rồi chạy.

## Phép đo

So quyết định thô của base `c46c9a69` (guard trùng `d620f9e2`) với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`.

| Tập | Base chặn (mặc định / strict) | Nới | Siết trên lệnh base cho qua |
|---|---|---|---|
| Corpus ADR-0157 dựng lại (49.347 chuỗi: fixture `guard.json`, literal `tests/**/*.py`, khối bash và `Gate:`/`Kiểm:` trong `.md`, giá trị `xt.yaml`) | 15.557 / 15.557 | **0 mặc định; 0 strict** | 24 mặc định; 24 strict |
| Corpus 49k của rà #1227 lượt hai (49.317 chuỗi) | 14.727 / 14.730 | **0 mặc định; 0 strict** | 18 mặc định; 18 strict |
| Corpus 7k của rà #1227 lượt một (7.318 chuỗi) | 4.378 / 4.378 | **0 mặc định; 0 strict** | 7 mặc định; 7 strict |

Mọi lệnh bị siết đều là literal "phải chặn" do chính test của T-5601 viết: PoC, ca đơn vị, fixture.

Ngoài corpus:

- PoC hai lượt rà (`probe.py` của rà #1227 trên `atk1`…`atk4`): mọi lệnh hợp lệ cú pháp đều bị chặn, trừ năm lệnh. Năm lệnh này đều không làm guard sai:
  - `hash -p /usr/bin/rm cat; cat …`: AUD-SEC-1004, có từ trước;
  - `function 'g' {…}` và `"g"() {…}`: bash báo "not a valid identifier", hàm không được định nghĩa;
  - `g() ( cd .claude )` và `g() ( t=… )`: shell con không đổi thư mục hay biến của lời gọi.
- Lệnh lành của rà (`ben1`, `ben2`): không lệnh nào base cho qua mà nhánh chặn.
- Ca biên (`bound`):
  - 65 định nghĩa rồi `echo hi`: `NONE`;
  - 65 `x()` trong chuỗi nháy kép: `NONE`;
  - 65 định nghĩa rồi PoC: `BUDGET`.
- `FUNC_DEF_RE` tuyến tính trên 17 đơn vị lặp (`redos2.py`, kể cả `";a["`, `"$a["`, `" a[x]+"`). `_func_scope_why` tuyến tính trên định nghĩa lồng sâu (`test_func_scope_linear`).
- Hook thật (`e2e.py`): ba PoC lượt hai bị `deny` ở cả hai chính sách.

## Hệ quả

- Các dạng của 1001 và 1002, kể cả PoC của hai lượt rà, bị `BUDGET` ở cả hai chính sách. Hành vi này được giữ bởi:
  - `tests.test_guard_func_digit`:
    - bộ sinh tên từ mọi ký tự ASCII in được, lọc bằng bash thật;
    - 2.268 biến thể gán trong thân;
    - 66 biến thể của PoC lượt hai;
    - 19 lệnh lành;
    - ca đơn vị của `_func_scope_why`;
    - ca đồng thời và ca tuyến tính;
  - `GuardFuncScopeTest`;
  - fixture `guard-sec1001-*`, `guard-sec1002-*`.
- Chặn oan có chủ đích: lệnh có định nghĩa hàm với thân không đơn giản (có `{`, `( )`, `[[`, `case`…), rồi gán và dùng lại biến sau đó. Viết lại: thân đơn giản, hay script ghi bằng Write.
- Còn hở, ghi sổ riêng:
  - biến gán lại trong thân vòng lặp sau lần dùng ở cùng thân (AUD-SEC-1003, T-5607);
  - `hash -p` đổi lệnh mà tên gọi trỏ tới (AUD-SEC-1004, T-5608);
  - biến môi trường do hàm `export` rồi chương trình con đọc (`perl -e '…$ENV{t}…'`), cùng họ AUD-HAR-906 đã ghi nợ.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
