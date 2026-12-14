# ADR-0166: Guard coi biến gán lại trong thân vòng lặp là không biết, chặn `hash` ngoài danh sách đóng, đọc tên đích dính option, `BASH_CMDS` và gán có điều kiện; nới trần dòng của guard

- **Trạng thái:** Đã chấp nhận ngày 2026-12-14 (T-5607…T-5613; AUD-SEC-1003…1016; cổng ký harden D-854; D-856).
- **Liên quan:** [ADR-0165](0165-guard-func-name-closed-list-body-assign-line-ceiling.md), [ADR-0043](0043-size-budget.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

ADR-0165 ghi lại các lỗ còn hở sau T-5601. Ở base `d620f9e2` và sau T-5601 (`a95aac2a`), cả hai chính sách đều cho qua (`NONE`):

- **AUD-SEC-1003 (🔴).** Thân vòng lặp chạy nhiều lần. Biến gán ở cuối thân được lần dùng ở vòng sau thấy, còn guard tính theo giá trị gán trước vòng: `d=build; for i in 1 2; do rm -rf $d; d=.claude; done`. Dạng `while`/`until`, hàm định nghĩa trong vòng, và gán trong cùng lệnh với lần dùng (`t=…json.bak; for i in 1 2 3 4; do t=${t%?}; done; rm $t`) cũng lọt.
- **AUD-SEC-1004 (🔴).** `hash -p /usr/bin/rm cat; cat .claude/settings.json`: `hash -p ĐƯỜNG TÊN` trỏ `cat` sang `rm` trong cùng shell; guard quyết định theo tên `cat`.
- **AUD-SEC-1005 (🟠).** Tên đích dính cụm option (`read -at`, `wait -pt`): `g(){ read -at < p; }; t=out.txt; g; echo x > $t`, cả `t=out.txt; read -at < p; echo x > $t` và `d=build; wait -pd; rm -rf $d`. `_assign_sites`/`LATE_ASSIGN_FMT` ghi `at` thay vì `t`; `_dyn_assigned`/`_name_slots` bỏ mọi từ bắt đầu bằng `-`.
- **AUD-SEC-1006 (🔴).** `BASH_CMDS[cat]=/usr/bin/rm; cat .claude/settings.json` — cùng hiệu ứng `hash -p`.
- **AUD-SEC-1007 (🔴).** Gán có điều kiện được coi là gán chắc: `d=.claude; false && d=build; rm -rf $d` (guard tin `build`, bash giữ `.claude`); `if true; then d=.claude; else d=build; fi; rm -rf $d`.

Ở `a95aac2a`, `guard.py` có 25.566 dòng, bằng trần của ADR-0165.

## Quyết định

1. **Vùng vòng lặp** (1003, bảo thủ, D-611). Mỗi từ khoá `for`/`while`/`until`/`select` ở mã mở một vùng.
   - Vùng kết thúc ở `done` chỉ khi chứng minh được bằng cùng danh sách trắng của thân hàm (`_simple_close(…, "done")`): `done` mã đầu tiên sau từ khoá, đứng sau `;`/`&` đơn/xuống dòng, theo sau là ký tự tách; mọi ký tự từ từ khoá tới `done` thuộc `SIMPLE_BODY_RE`, không `<<`; không có từ khoá vòng nào khác trong vùng (vòng lồng).
   - Không chứng minh được (thân có `[`, `(`, `{`, glob, `case`, comment, heredoc, vòng lồng, view guard bỏ dở, quá 64 vòng…): vùng kéo tới hết lệnh.
2. **Biến không biết trong vùng** (`BUDGET`) khi:
   - có lần gán sau lần dùng đầu;
   - lần gán cuối trước lần dùng đầu không cách nó bằng `;`, xuống dòng, `&&`, `||` — gán trong cùng lệnh với lần dùng (`t=${t%?}`, `for x in a; do y=${y}$x; done`) mang giá trị vòng trước. Trừ tên gán lại chắc chắn đầu mỗi vòng: biến của `for`/`select NAME`, tên của `read` khi `read` (cờ trong `-r`/`-s`/`-e`, có thể kèm `IFS=…`) là cả điều kiện `while`;
   - có builtin gán với tên đích viết bằng nháy (`_quoted_decl`) bắt đầu từ lệnh của lần dùng đầu tới hết vùng.
   - `${a[@]}`/`${#a[@]}`/`${a[i]}` là đọc, không tính là vị trí gán; `${a[0]:=…}` vẫn là gán.
3. **`hash` theo danh sách đóng** (1004, D-611). `_hash_why` (lớp danh sách trắng): `hash` chỉ qua khi mọi đối số là cờ `-[dlrt]+`, `--` hay tên trơn không `/`. Còn lại → `BUDGET`: `-p` (cả dính `-p/usr/bin/rm`, gộp `-lp`/`-rp`/`-tp`), đường dẫn, đối số có nháy hay mở rộng, và lệnh có chữ `hash` (sau khi bỏ nháy/`\`, giải `$'…'`) mà không tách được token. Tên lệnh nhận qua `_ifs_head` (sau `builtin`/`command`, tên có nháy/`\`, trong `{ … }` và thân hàm).
4. **Tên đích dính option** (1005, danh sách đóng). `_assign_sites` ghi mọi đuôi bắt đầu bằng chữ cái/`_` của cụm option sau builtin gán (tập cha mọi tên bash có thể đọc từ cụm); cụm dài hơn 64 ký tự ghi `*` (mọi tên, đọc qua `_named`). `LATE_ASSIGN_FMT` nhận `-\w*TÊN`. `_dyn_assigned` và `_name_slots` thêm tên dính theo `IFS_OPT_TARGETS` (`_cluster_target`: chữ đầu tiên ăn toán hạng — `read -a`, `printf -v`, `wait -p`). `wait` vào danh sách builtin gán.
5. **`BASH_CMDS`** (1006, D-611). `_bash_cmds_why` chỉ tin đọc trơn `$BASH_CMDS` và `${#?!?BASH_CMDS[…]}` đóng ngay; mọi lần nhắc khác sau khi bỏ nháy/`\` và giải `$'…'` (gán, `+=`, `declare -A`, `printf -v`/`read` vào nó, `${…:=…}`, nameref `declare -n r=BASH_CMDS`) → `BUDGET`. Tên dựng động: base chỉ `BUDGET` dạng `printf -v`/`read`; T-5610 thêm `_decl_name_why` (mục 8).
6. **Gán có điều kiện** (1007, bảo thủ, D-856). `_maybe_assign_why` xét chỗ gán `NAME=`/`NAME+=`/`NAME[…]=` ở mã. Chỗ gán chỉ chắc khi: ở tầng ngoài (không trong `$(…)`); là `NAME=` trơn đứng đầu câu lệnh (đầu chuỗi, sau `;` không phải `;;`, sau xuống dòng — danh sách đóng T-5612: gán qua builtin `export`/`declare`/`typeset`/`readonly`/`local` không bao giờ chắc, vì builtin có thể không gán: `enable -n`, `set -k`/`-o keyword`, chuyển hướng hỏng `</nonexistent`, cờ lạ, `local` ngoài hàm; gán trơn vẫn gán trong cả ba trường hợp, đã thử bằng bash thật); đứng trước mọi khối/ngoặc/từ khoá điều khiển đầu tiên ở tầng ngoài (`(`, `{`, `if`…`fi`, `case`, vòng; `$(`/`${` không tính); dấu tách kế ở tầng ngoài là `;`, xuống dòng, `&&`, `||` (không `|`, `|&`, `&` nền). Biến có từ hai chỗ gán mà một chỗ không chắc và còn được dùng sau chỗ đó → `BUDGET`. Một chỗ gán duy nhất (`[ -f a ] && x=1; echo $x`), `local x` không giá trị, gán qua `read`/`printf -v` (luật khác xét) không tính.
7. **Trần dòng `.claude/hooks/guard.py` nâng 170 dòng, từ 25.566 (ADR-0165) lên 25.736** (`wc -l` sau sửa): +63 dòng T-5607 (`_loop_reassigned`, `_loop_definite`, `_loop_late`, tham số `word` của `_simple_close`, tham số `end` của `_quoted_decl`, các hằng `LOOP_*`, `ELEM_READ_RE`), +40 dòng T-5608 (`_hash_why`, `HASH_*`, `_named`, `CLUSTER_MAX`, nhánh cụm option ở `_assign_sites`/`_dyn_assigned`/`_name_slots`), +67 dòng T-5609 (`_bash_cmds_why`, `_maybe_assign_why`, `_sure_site`, `_write_sites`, các hằng `BASH_CMDS_RE`, `MAYBE_*`). T-5610 nâng tiếp — xem mục 9.
8. **Rà độc lập head `e50309c8` (T-5610, bảo thủ, D-611).**
   - **Chuỗi chạy lại** (1003/1007): vùng vòng có `bash`/`sh`/`source`/`.`/`xargs`/`eval` mà có biến gán trong vùng (trừ tên gán lại chắc đầu vòng) → `BUDGET` (`export d=build; for i in 1 2; do bash -c 'rm -rf "$d"'; d=.claude; done`). Lệnh có các từ đó: lần dùng biến của 1007 tính cả trong nháy đơn.
   - **Biến `for`/`select`** (1007) là chỗ gán khi biến đã có `NAME=` trước; chắc chỉ khi `for` đứng đầu câu lệnh như mục 6 và mỗi từ danh sách, đọc trên chữ GỐC (không trên dạng đã che nháy), thuộc danh sách đóng `[A-Za-z0-9_./+-]+` — không `$`, nháy, `\`, glob `*?[`, `{`, `(`, backtick (T-5612: `"$@"` rỗng, glob rỗng với `nullglob`; danh sách rỗng thì biến giữ giá trị cũ). `select` không bao giờ chắc.
   - **Gán qua builtin và `true &&` không chắc** (1007/1010/1011/1012, T-5612 thay cách vá từng ca của T-5610/T-5611): bỏ ngoại lệ `true &&`/`: &&` (`enable -n :`, hàm trùng tên); bỏ danh sách builtin "chắc" và luật chữ `enable` của T-5611 (thừa khi builtin đã không chắc). Có `readonly` hay cờ `-r` ở `declare`/`typeset`/`local`: mọi chỗ gán không chắc (gán vào biến chỉ-đọc hỏng).
   - **Đầu câu lệnh sau xuống dòng** (1014, T-5613, danh sách đóng): xuống dòng chỉ mở câu lệnh mới khi ký tự có nghĩa đứng trước (bỏ khoảng trắng, dòng trống, comment) là `;` (không `;;`) hoặc thuộc `[\w.,/:@%+=~\]-]` (cuối một từ thường); sau `&&`/`||`/`|`/`|&`/`!`/`)` … là nối tiếp → không chắc. Có `<<` trước chỗ gán → không chắc (heredoc giữa chừng).
   - **Biến `for` cần đuôi `done` sạch** (1015, T-5613): chỉ chắc khi `_loop_close` chứng minh được `done` và từ sau `done` tới `;`/xuống dòng/hết lệnh chỉ là khoảng trắng — không ống (`| cat`: shell con), nền (`&`), chuyển hướng (`</nonexistent`: vòng không chạy), `&&`.
   - **Từ danh sách `for` có `\`** (1016, T-5613, có từ base): `_loop_globs` dùng từ lệnh làm chuỗi thay thế của `re.sub`, nên `a\ .claude` làm `re` ném lỗi và hook fail-open (`d="a .claude"`, `rm -rf $d` xoá `.claude`). Sửa: thay thế nguyên văn (`lambda`); vòng có từ chứa `\` → không biết (`LOOP_BSLASH_RE`); `_failure_decision` thêm một nhánh: guard lỗi với lệnh có `rm`/`mv`/`cp`/`dd`/`tee`/`sed`/`find`/… hoặc `>` → `deny BUDGET` (ADR-0002: fail-closed về hành động nguy hiểm; lệnh khác vẫn fail-open về luồng).
   - **`_decl_name_why`** (1006/1008/1009): `export`/`declare`/`typeset`/`readonly`/`local` có tên đích viết bằng nháy/mở rộng (`declare "${n}CMDS[cat]=…"`, `export "PATH=…"`); `declare`/`typeset`/`local` có cờ chứa `l`/`c`/`u` (cả gộp `-lx`, `+l`); `compgen` có cờ chứa `V` (bash 5.3 gán mảng theo tên, cả `-Vt`, `-dV`) → `BUDGET` dù biến có được dùng sau hay không.
   - **Chặn oan cũ gỡ** (🟠): vòng `for` có danh sách chữ/glob (`for f in *.md`) nay chứng minh `done` bằng thân sau `do` (`_loop_close`); `$(`/`${` ở tầng ngoài không còn là khối.
9. **Trần dòng nâng tiếp 56 dòng, từ 25.736 lên 25.792** (T-5610: `_decl_name_why`, `DECL_PUNCT_RE`, `_loop_close`, `DYN_DECL_RE`, `CASE_ATTR_RE`, `COMPGEN_V_RE`, `MAYBE_DECL_OK`, `MAYBE_RO_RE`, `MAYBE_FOR_*`, `LOOP_PLAIN_HEAD_RE`, nhánh chuỗi chạy lại ở `_loop_late`, tham số `rx` của `_quoted_decl`). T-5611 nâng thêm 5 dòng (25.797); T-5612 gỡ vòng lùi qua builtin/cờ của `_sure_site`, `MAYBE_DECL_OK`, `MAYBE_ENABLE_RE`, nên trần hạ về 25.776. T-5613 nâng 22 dòng, lên 25.798 (`MAYBE_WORD_END_RE`, `MAYBE_DONE_TAIL_RE`, `LOOP_BSLASH_RE`, `FAIL_WRITE_RE`/`FAIL_WRITE_WHY`, nhánh mới ở `_sure_site`, `_maybe_assign_why`, `_failure_decision`).

Phương án đã xét cho 1007 (D-856): **A (chọn)** — như trên, chấp nhận hai chặn oan có chủ đích; B — chỉ coi gán trong `if`/`case` là "có thể" khi biến có giá trị chắc trước khối: còn lọt `if c; then d=.claude; else d=build; fi; rm -rf $d`; C — để 1007 thành task riêng có phân tích nhánh: giữ lỗ mở. Muốn cho qua `if/else` gán đủ hai nhánh phải phân tích nhánh `if` — đoán cú pháp, trái D-611.

Phương án đã xét cho 1003:

- **A — mọi biến vừa dùng vừa gán trong vùng vòng → `BUDGET`.** Chặn oan cả biến vòng (`for f in a b; do echo $f; done` nếu vùng tới hết lệnh có `f=1`) và mẫu `while read … s; do s="${s%…}"` đang ghim ở fixture `aud811-ctl-read-trim`.
- **B — đoán `done` bằng đếm cặp từ khoá.** Đoán sai được bằng chữ `done` làm đối số, tên tệp (`>& done`), chỉ số mảng, `case`, vòng lồng. Trái D-611.
- **C — danh sách trắng như thân hàm, vùng không chứng minh được kéo tới hết lệnh; chỉ "gán sau lần dùng" và "gán cùng lệnh" (chọn).** Tên gán lại chắc chắn đầu mỗi vòng chỉ nhận theo danh sách đóng hai dạng.

Phương án cho trần dòng như ADR-0165 (dời mã sang mô-đun riêng cần sửa `scripts/install.py`, ngoài `files:` của task): chọn nâng trần.

## Phép đo

So quyết định sau chính sách của base `d620f9e2` với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`.

| Tập | Base chặn (mặc định / strict) | Nới | Siết trên lệnh base cho qua |
|---|---|---|---|
| Corpus ADR-0157 dựng lại từ nhánh (49.431 chuỗi) | 14.724 / 14.727 | **0 mặc định; 0 strict** | 39 mặc định; 39 strict |
| Corpus 7k của rà #1227 (7.318 chuỗi) | 4.378 / 4.378 | **0 mặc định; 0 strict** | 7 mặc định; 7 strict |
| Sau T-5608: corpus dựng lại (49.512 chuỗi) | 14.737 / 14.740 | **0 mặc định; 0 strict** | 80 mặc định; 80 strict |
| Sau T-5608: corpus 7k (7.318 chuỗi) | 4.378 / 4.378 | **0 mặc định; 0 strict** | 8 mặc định; 8 strict |
| Sau T-5609: corpus dựng lại (49.558 chuỗi) | 14.739 / 14.742 | **0 mặc định; 0 strict** | 96 mặc định; 96 strict |
| Sau T-5609: corpus 7k (7.318 chuỗi) | 4.378 / 4.378 | **0 mặc định; 0 strict** | 9 mặc định; 9 strict |
| Sau T-5610, base `370e98ca` (T-5606): corpus dựng lại (49.317 chuỗi) | 14.736 / 14.739 | **0 mặc định; 0 strict** | 41 mặc định; 41 strict |
| Sau T-5610, base `370e98ca`: corpus 7k (7.318 chuỗi) | 4.385 / 4.385 | **0 mặc định; 0 strict** | 7 mặc định; 7 strict |

Sau T-5610, lệnh bị siết thêm (so `370e98ca`) là literal "phải chặn" của test, chuỗi văn xuôi không phải lệnh (`export\s+async…`, đoạn mô tả có `for … .`), và chặn oan có chủ đích: builtin gán có tên viết bằng nháy (`export 'A=1'`, `declare -a 'a=([k]=v)'`, `export "$N"=1`). Bản nháp coi `local` trong `/usr/local/bin` là builtin và khoảng trắng trong `export x="$(cat f)"` là tách từ; bản chọn bỏ cả hai. 213 PoC của các lượt rà: 4 lệnh `NONE` như trước (`perl $ENV`, AUD-HAR-906; thân `( … )`; một ca `SYN-ERR`; hàm gọi trước định nghĩa). PoC của rà T-5610: mọi lệnh bị chặn trừ hai đối chứng bash thật cho kết quả lành (`d''=.claude` không phải phép gán; `x=.claude; for x in build; do :; done; rm -rf $x` xoá `build`). Fuzz: hai biến thể `and` của đối chứng AUD-SEC-790/829 (`true && d=build; …`) thành chặn oan có chủ đích, ghi ở `INTENDED_BUDGET` của `tests/test_guard_fuzz.py`. `_decl_name_why` chạy cuối lớp danh sách trắng và bỏ qua từ nháy chỉ có dấu câu (`';'`, `"|"` — bash không nhận làm tên), để luật D-415 giữ mã cũ (`typeset -x ';' HOME=.claude; …` vẫn `HOOK_BYPASS`).

Sau T-5609 mọi lệnh bị siết thêm là literal "phải chặn" của test T-5601…5609, trừ hai literal dữ liệu test cùng lớp chặn oan có chủ đích của D-856: `g() ( t=a ); t=b; g; echo $t` (ca đơn vị của `_func_scope_why`) và một script `gh` giả gán `last=` trong `case`. Nối mảng `a+=(…)` không tính là chỗ gán (luật mảng xét), nên đối chứng `og-388-control-ifs-newline-read` vẫn qua. Trong 106 lệnh lành của rà #1227, ngoài đối chứng `SYN-ERR`, chỉ hai lệnh (mỗi lệnh có hai bản) của D-856 bị siết; tập này không có mẫu gán dự phòng thường gặp (`rc=0; cmd || rc=1`), mà rà T-5610 chỉ ra là cũng bị siết — ghi ở Hệ quả. Bản nháp tính cả tên sau `local`/`read`/`printf -v` là chỗ gán nên chặn oan `f() { local x; x=$(date); echo "$x"; }; f` và `printf -v s %s x; echo ${s#$p}`; bản chọn chỉ tính `NAME=` ở mã.

Sau T-5608, ngoài literal "phải chặn" của T-5601/5607/5608 và các literal `hash -p` có sẵn (`trap 'hash -p /x d' DEBUG`, `nice -n 5 hash -p /x date`), chỉ ba chuỗi văn xuôi trong test có chữ `hash` theo sau là từ tiếng Việt (`hash nội dung lệch`) bị siết — đối số ngoài ASCII không thuộc danh sách đóng. Bản nháp coi đối số vị trí của `wait` là tên đích nên chặn oan `wait "$a"`; bản chọn chỉ nhận `-p`.

Mọi lệnh bị siết là literal "phải chặn" do test của T-5601 và T-5607 viết (PoC, ca đơn vị, fixture). Bản nháp đầu (chưa có tên gán lại chắc chắn đầu vòng, chưa coi `${a[@]}` là đọc, quét tên trong nháy từ đầu vòng) siết thêm 5 lệnh lành của corpus, gồm fixture đối chứng `aud811-ctl-read-trim`; bản chọn không siết lệnh nào trong số đó.

Ngoài corpus:

- **106 lệnh lành của ba lượt rà #1227** (`r4-ben-all.txt`): không lệnh hợp lệ cú pháp nào base cho qua mà nhánh chặn (lệnh duy nhất bị siết vẫn là đối chứng `SYN-ERR` của ADR-0165).
- **PoC của ba lượt rà** (`allpoc.txt`, 144 lệnh): 9 lệnh vòng lặp từng `NONE` nay bị chặn; còn 6 lệnh `NONE` ở cả base lẫn nhánh: `perl $ENV` (AUD-HAR-906), `hash -p` (AUD-SEC-1004, T-5608), `"g"()`/`function 'g'` (bash không định nghĩa hàm), hai thân `( … )` (shell con).

## Hệ quả

- Dạng của 1003 bị `BUDGET` ở cả hai chính sách, giữ bởi `tests.test_guard_func_digit.LoopReassignTest` (ca dòng sổ, 1.320 biến thể sinh = 6 đích × 10 dạng gán × 22 dạng vòng/ranh giới `done` giả, vòng lành, ca đơn vị, ca tuyến tính, ca đồng thời), `GuardFuncScopeTest` và fixture `guard-sec1003-*`.
- Chặn oan có chủ đích: vòng mà biến dùng rồi gán lại trong cùng vòng (bộ đếm `i=$((i+1))`; base đã `BUDGET` dạng `[ $i -lt 3 ]`); gán trong cùng lệnh với lần dùng mà tên không gán lại chắc chắn đầu vòng; vòng có thân không chứng minh được mà biến dùng trong vòng bị gán lại ở sau vòng. Viết lại: gán trước lần dùng ở lệnh riêng, đổi tên biến, hoặc ghi script bằng Write.
- 1004 và 1005 giữ bởi `HashPathTest` (92 biến thể sinh, 10 lệnh lành, ca đơn vị, ca đồng thời), `OptionClusterTest` (168 biến thể sinh, cụm cờ lành, ca `_assign_sites`/`_dyn_assigned`), `GuardFuncScopeTest` và fixture `guard-sec1004-*`, `guard-sec1005-*`. Chặn oan có chủ đích: `hash` với đường dẫn hay đối số có nháy/mở rộng.
- Rà T-5610 (1003/1006/1007/1008/1009) giữ bởi `ReviewT5610Test` (biến thể sinh: 4 dạng chuỗi chạy lại × 5 shell × 6 đích, 4 dạng biến `for` × 6 đích, 9 builtin hỏng × 6 đích, `enable -n`, `readonly`, 4 dạng tên động × 7 builtin, 5 dạng thuộc tính × 6 cờ, 5 dạng `compgen -V`; lệnh lành; chặn oan có chủ đích; ca đơn vị `_decl_name_why`; ca đồng thời) và fixture `guard-sec1003-runner-loop-deny`, `guard-sec1006-dyn-declare-deny`, `guard-sec1007-*` (T-5610), `guard-sec1008-*`, `guard-sec1009-*` cùng hai đối chứng.
- 1006 và 1007 giữ bởi `MaybeAssignTest` (44 biến thể `BASH_CMDS` = 11 dạng × 4 lệnh đích, 78 biến thể gán có điều kiện = 13 dạng × 6 đích, lệnh lành, ca chặn oan có chủ đích khẳng định `BUDGET`, ca đơn vị), `GuardFuncScopeTest` và fixture `guard-sec1006-*`, `guard-sec1007-*`.
- **Chặn oan có chủ đích (D-856):** `x=1; { x=2; }; echo $x` và `if [ -f a ]; then x=1; else x=2; fi; echo $x` — hai lệnh trong 106 lệnh lành của rà #1227, cùng hình với lỗ `if c; then d=.claude; else d=build; fi; rm -rf $d`. Cũng vậy: biến gán lại trong thân hàm, trong khối, hay sau từ khoá điều khiển khi đã có chỗ gán khác.
- **Chặn oan có chủ đích thêm ở T-5613:** vòng `for` gán lại biến đã có giá trị mà đuôi `done` có ống/chuyển hướng (`done > >(cat)`, `done | sort`) hoặc `&&`; dòng mới sau `)`/`}` hay sau heredoc; vòng `for` có từ chứa `\`; lệnh ghi/xoá làm guard lỗi nội bộ (trước đây cho qua).
- **Chặn oan có chủ đích thêm ở T-5612:** gán lại qua builtin khi biến đã có giá trị (`x=1; export x=2; echo $x`, `x=1; declare -g x=2`) — viết lại `x=2; export x`; vòng `for` có danh sách mở rộng (`f=x; for f in $list; …; echo $f`). Chữ `enable` không còn liên quan (comment/chuỗi có `enable` không bị chặn).
- **Chặn oan có chủ đích thêm ở T-5610** (cùng hình với lỗ, không phân biệt được nếu không mô phỏng giá trị): gán dự phòng `rc=0; cmd || rc=1; echo $rc`, `x=0; [ -f f ] && x=1`, `v=$(cat VERSION) || v=0.0.0; echo $v`, `status=ok; grep -q err log && status=fail` (bash giữ giá trị trước khi vế trước đúng/sai, như `x=.claude; false && x=build`); `x=1; true && x=2`; `local x=…`/`declare -A x=…` khi biến đã có giá trị; `export "PATH=$PATH:/x"`, `export "PATH"`; mọi `declare -l`/`-c`/`-u`; `compgen -V`; vòng có chuỗi chạy lại mà có biến gán trong vòng (`for i in 1 2; do n=$i; sh -c 'echo hi'; done`). Viết lại: `v=$(cat VERSION 2>/dev/null); v=${v:-0.0.0}`, `cmd; rc=$?`, tên trơn không nháy, chữ đã đổi sẵn, gán ngoài vòng hay ghi script bằng Write. Viết lại: gán chắc một lần (`x=$(…)`), hoặc tên biến khác cho mỗi nhánh. Ràng buộc "không siết 106 lệnh lành" áp dụng cho mọi lệnh khác.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
