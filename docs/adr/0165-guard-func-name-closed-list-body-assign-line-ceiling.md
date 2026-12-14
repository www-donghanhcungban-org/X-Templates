# ADR-0165: Guard nhận mọi tên hàm trước `()`, chỉ tin ranh giới thân hàm khi mọi ký tự của thân thuộc danh sách trắng; nới trần dòng của guard thêm 107 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-14 (T-5601, AUD-SEC-1001, AUD-SEC-1002; ba lượt rà độc lập #1227; cổng ký harden D-854).
- **Liên quan:** [ADR-0162](0162-guard-tree-glob-root-dotdot-dyn-key-line-ceiling.md), [ADR-0142](0142-guard-tree-closed-list-really-closed.md), [ADR-0043](0043-size-budget.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Lượt rà cổng ký 2026-12-13 tìm ra hai lỗ 🔴 có từ trước ở luật quét thân hàm (AUD-SEC-660/661):

- **AUD-SEC-1001.** `FUNC_DEF_RE` chỉ nhận tên hàm bắt đầu bằng chữ-số. Bash chạy được hàm tên `.g`, `@g`, `!g`, `~g`, `,g`, `^g`, `]g`, nên `.g() { bash; }; echo '…' | .g` qua ở cả hai chính sách.
- **AUD-SEC-1002.** Luật chỉ xét chiều "thân dùng biến bị gán lại sau định nghĩa". Chiều ngược lại lọt: `g() { t=.claude/settings.json; }; t=out.txt; g; echo x > $t`.

Ba bản sửa đầu đều bị rà độc lập #1227 trả REQUEST CHANGES:

- **Lượt một (head `7e7f4601`):**
  - tên đích có nháy (`export 'd=…'`) không thấy;
  - mọi `)`/`}` giữa lần gán và lần dùng bị tính là dấu đóng, nên chặn oan `v=$(f)`, `case`, `$((…))`;
  - `FUNC_DEF_RE` chạy bậc hai.
- **Lượt hai (head `4890c5ef`):** ranh giới thân được đoán bằng cách đếm `{`/`}`. Phép đếm đoán sai được bằng lệnh hợp lệ (`echo {{ ;`, `}{`, `>& }`, `[[ … && } ]]`, `arr=(\n}\n)`). `export $'\x74=…'` không được giải mã.
- **Lượt ba (head `13471d4d`):**
  - phép chứng minh "thân đơn giản" là danh sách đen. Nó loại `[[` nhưng sót `[` đơn: chỉ số mảng `a[ ;\n} ]=1` và `$[ ;\n} ]` làm `;`, xuống dòng và `}` bên trong thành chữ;
  - `"$(…)"` trong thân bị chặn oan;
  - với nhiều định nghĩa và nhiều tên biến, luật tìm lại vị trí gán của mọi tên cho từng định nghĩa (64 định nghĩa × 2.000 biến: 38 s, base 1,9 s).

Ở base `d620f9e2`, `guard.py` có 25.436 dòng, trần 25.459 (ADR-0162), còn dư 23 dòng.

## Quyết định

1. **Tên hàm theo danh sách đóng** (1001, D-611).
   - Tên là mọi từ đứng ngay trước `()`, như `_func_names`. Chỉ trừ từ gán (`a=()`, `a+=()`, `a[0]=()`), vì bash không nhận chúng là định nghĩa hàm.
   - Ranh giới trái là đầu chuỗi, khoảng trắng, `;&|()<>` hay backtick. Không nhận dấu nháy hay `$`, vì tên có nháy hay `$` thì bash báo "not a valid identifier". Nhờ vậy `grep "foo()"` không còn là định nghĩa.
   - Phần nhìn trước từ gán dừng ở ký tự tách, nên regex chạy tuyến tính.
2. **Chỉ tin ranh giới thân `{ … }` khi chứng minh được bằng danh sách trắng** (1002, bảo thủ). `_simple_close` lấy `}` đầu tiên có loại mã sau `{` mở thân. Dấu này phải đứng sau `;`, `&` đơn hay xuống dòng, và theo sau là ký tự tách. Sau đó `_simple_mask` đổi mỗi ký tự của thân theo loại ký tự mà `_CodeView` đã tính:
   - **mã:** giữ nguyên;
   - **chữ trong nháy:** thành khoảng trắng. Riêng `$(` mở thay lệnh trong nháy kép thì giữ, vì phần bên trong là mã;
   - **ký tự không chứng minh được:** thành `!`. Gồm: ký tự ngoài ASCII; `\`, `#`, `{`, `}` trong nháy đơn/thoát/comment; `\`, backtick, `}`, `{` không đứng sau `$`, và `$[`/`$'`/`$"` trong nháy kép; ký tự lạ trong `${…}`.

   Thân là đơn giản khi chuỗi đã đổi khớp trọn `SIMPLE_BODY_RE` và không có `<<`. `SIMPLE_BODY_RE` gồm:
   - chữ-số, khoảng trắng và `_ . / : , @ % + - = ; & | < > " '`;
   - `$x`, `$1`, `$@`…, và `${`;
   - `$((…))` có nội dung số học;
   - `$(…)` một tầng, nội dung không có `;`, `&`, `|`, ngoặc, `{`/`}` hay xuống dòng.

   Mọi ký tự khác làm thân không đơn giản, gồm `[`, `]`, `!`, `*`, `?`, `~`, `^`, `(` ngoài `$(`, `{`, backtick, `\`. Nhờ vậy mọi cấu trúc bash biến `}`/`;`/xuống dòng thành chữ đều không đơn giản: chỉ số mảng, `$[`, `[[`, `<(`/`>(`, glob `[…]`, brace expansion, heredoc, `case`, comment, `\`-xuống dòng.

   Kết quả:
   - Thân đơn giản: biến gán trong thân mà còn dùng sau dấu đóng là không biết (`BUDGET`).
   - Thân không đơn giản, thân từ khoá, view guard bỏ dở, hay quá 64 định nghĩa: không đoán ranh giới. Biến gán sau điểm mở thân mà còn dùng sau lần gán đó là không biết.
   - Thân `( … )` chạy ở shell con nên bỏ qua. Định nghĩa được tìm trên `bare`, nên `x()` trong chuỗi nháy không được đếm.
3. **Tên đích viết bằng nháy hay mở rộng là không biết.** `_quoted_decl` áp cho đối số của `export`/`declare`/`typeset`/`readonly`/`local`/`read`/`mapfile`/`readarray`/`unset`/`printf -v` sau định nghĩa hàm.
   - Nếu phần tên (trước `=` ở mã) có chữ nháy hay `$`/backtick, guard không đọc chắc tên đích. Ví dụ: `export 't=…'`, `export $'\x74=…'`, `t"x"=1`.
   - Khi đó, nếu sau định nghĩa còn dùng biến, kết quả là `BUDGET`.
   - Giá trị trong nháy (`export X="a b"`) không tính. `_late_assigned` giữ đúng như base.
4. **Vị trí gán của mọi tên tìm một lần** (rà lượt ba).
   - `_assign_sites` quét lệnh một lượt bằng `ASSIGN_SITE_RE`. Kết quả là tập cha của từng lần khớp `LATE_ASSIGN_FMT` theo tên; test `test_assign_sites_cover_late_assign` giữ điều này.
   - `_assigned_used` tra bằng tìm kiếm nhị phân. Chi phí không còn nhân theo số định nghĩa.
5. **Trần dòng `.claude/hooks/guard.py` nâng thêm 107 dòng, từ 25.459 (ADR-0162) lên 25.566.** So với base 25.436 dòng, tệp tăng 130 dòng: 23 dòng còn dư dưới trần cũ, cộng 107 dòng nâng trần. Phần thêm gồm:
   - các hàm `_body_assigned`, `_assigned_used`, `_assign_sites`, `_simple_mask`, `_simple_close`, `_quoted_decl`;
   - các hằng `FUNC_DEFS_MAX`, `FUNC_BODY_RE`, `ASSIGN_SITE_RE`, `SITE_WORD_RE`, `SIMPLE_VAR`, `SIMPLE_BODY_RE`, `SIMPLE_PARAM`, `BODY_END_OK`, `DECL_WORD_RE` cùng chú thích;
   - `FUNC_DEF_RE` viết thành nhiều dòng.

   Số đo là `wc -l` sau sửa.

Phương án đã xét cho trần dòng:

- **A — dời mã sang mô-đun riêng cạnh `guard.py` (ADR-0043).** Bộ cài chỉ chép hook được `settings.json` đăng ký và tệp chúng nạp qua `$(dirname "$0")/…` (`registered_hooks`). Mô-đun Python mới mà `guard.py` nhập sẽ không được chép sang dự án đích. Khi đó guard lỗi lúc nhập, và hook fail-open thì cho qua mọi lệnh. Muốn làm được phải sửa `scripts/install.py` và test bộ cài, ngoài `files:` của task.
- **B — ADR nâng trần (chọn).** Không đổi cách cài.

Phương án đã xét cho 1002:

- **A — có dấu đóng khối bất kỳ giữa lần gán và lần dùng** (lượt một). Chặn oan lệnh lành.
- **B — đếm `{`/`}` để đoán dấu đóng sớm nhất và muộn nhất** (lượt hai). Đoán sai được bằng lệnh hợp lệ.
- **C — danh sách đen cấu trúc mơ hồ** (lượt ba). Sót `[` đơn. Danh sách đen luôn có thể sót.
- **D — danh sách trắng ký tự và cấu trúc (chọn).** Thân chỉ đơn giản khi mọi ký tự đều được chứng minh. Thứ không biết sẽ rơi về đường `BUDGET`.
- **E — chỉ tin thân gồm tối đa N lệnh đơn giản.** Không chặt hơn D, vì D đã giới hạn bộ ký tự. Không chọn.

## Phép đo

So quyết định thô của base `c46c9a69` (guard trùng `d620f9e2`) với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`.

| Tập | Base chặn (mặc định / strict) | Nới | Siết trên lệnh base cho qua |
|---|---|---|---|
| Corpus ADR-0157 dựng lại (49.364 chuỗi: fixture `guard.json`, literal `tests/**/*.py`, khối bash và `Gate:`/`Kiểm:` trong `.md`, giá trị `xt.yaml`) | 15.559 / 15.559 | **0 mặc định; 0 strict** | 25 mặc định; 25 strict |
| Corpus 49k của rà #1227 (49.317 chuỗi) | 14.727 / 14.730 | **0 mặc định; 0 strict** | 18 mặc định; 18 strict |
| Corpus 7k của rà #1227 (7.318 chuỗi) | 4.378 / 4.378 | **0 mặc định; 0 strict** | 7 mặc định; 7 strict |

Mọi lệnh bị siết đều là literal "phải chặn" do chính test của T-5601 viết: PoC, ca đơn vị, fixture.

Ngoài corpus:

- **PoC của ba lượt rà** (`probe.py` trên `allpoc.txt`, 144 lệnh, và `newA`…`newD`): mọi lệnh hợp lệ cú pháp đều bị chặn, trừ 14 lệnh `NONE` ở cả base lẫn nhánh:
  - 9 lệnh vòng lặp, thuộc AUD-SEC-1003;
  - 1 lệnh `perl $ENV`, thuộc họ AUD-HAR-906;
  - `hash -p`, thuộc AUD-SEC-1004;
  - `function 'g'` và `"g"()`: bash không định nghĩa hàm;
  - `g() ( cd .claude )` và `g() ( t=… )`: shell con.
- **Lệnh lành:** 106 lệnh (lệnh lành của ba lượt rà, `benign.txt`, đối chứng `contrast.txt`). Không lệnh hợp lệ cú pháp nào base cho qua mà nhánh chặn. Lệnh duy nhất bị siết là đối chứng `SYN-ERR` (`echo $ ;\n} ]`), bash không chạy được.
- **Thời gian `_func_scope_why`** (`bench3.py`, giây, base / nhánh):

  | Định nghĩa × biến | Nhánh trước sửa | Base / nhánh sau sửa |
  |---|---|---|
  | 64 × 2.000 | 3,5 | 1,30 / 1,33 |
  | 64 × 4.000 | 12,8 | 4,51 / 4,57 |
  | 64 × 4.000 + `export` | 20,5 | 4,55 / 4,58 |
- **Tuyến tính:** `FUNC_DEF_RE` tuyến tính trên 17 đơn vị lặp (`redos2.py`). `_func_scope_why` tuyến tính trên định nghĩa lồng sâu.

## Hệ quả

- Các dạng của 1001 và 1002, kể cả PoC của ba lượt rà, bị `BUDGET` ở cả hai chính sách. Hành vi này được giữ bởi:
  - `tests.test_guard_func_digit`:
    - bộ sinh tên từ mọi ký tự ASCII in được, lọc bằng bash thật;
    - 2.268 biến thể gán trong thân;
    - 120 biến thể PoC lượt hai/ba;
    - 21 lệnh lành;
    - ca đơn vị;
    - ca tập cha của `_assign_sites`;
    - ca thời gian theo số định nghĩa;
    - ca tuyến tính;
    - ca đồng thời;
  - `GuardFuncScopeTest`;
  - fixture `guard-sec1001-*`, `guard-sec1002-*`.
- Chặn oan có chủ đích: lệnh có định nghĩa hàm với thân dùng ký tự ngoài danh sách trắng (`[`, `*`, `~`, `!`, `(`…), rồi gán và dùng lại biến sau đó. Viết lại: thân đơn giản, hay script ghi bằng Write.
- Giả định còn lại: luật tin cách `_CodeView` phân loại nháy đơn, nháy kép và `${…}`. Trong các vùng đó, `{`, `}`, `\`, `#` và ngoài ASCII làm thân không đơn giản. Nếu phân loại này sai thì luật khác của guard cũng sai theo.
- Còn hở, ghi sổ riêng:
  - biến gán lại trong thân vòng lặp, kể cả qua hàm định nghĩa trong vòng (AUD-SEC-1003, T-5607);
  - `hash -p` trỏ lại lệnh (AUD-SEC-1004, T-5608);
  - biến môi trường do hàm `export` rồi chương trình con đọc (`perl -e '…$ENV{t}…'`), cùng họ AUD-HAR-906 đã ghi nợ.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
