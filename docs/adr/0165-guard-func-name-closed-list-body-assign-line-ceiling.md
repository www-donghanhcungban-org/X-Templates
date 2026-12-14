# ADR-0165: Guard nhận mọi tên hàm trước `()`, xét biến do thân hàm gán theo khoảng thân; nới trần dòng của guard thêm 39 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-14 (T-5601, AUD-SEC-1001, AUD-SEC-1002; rà độc lập #1227; cổng ký harden D-854).
- **Liên quan:** [ADR-0162](0162-guard-tree-glob-root-dotdot-dyn-key-line-ceiling.md), [ADR-0142](0142-guard-tree-closed-list-really-closed.md), [ADR-0043](0043-size-budget.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Lượt rà cổng ký 2026-12-13 tìm ra hai lỗ 🔴 có từ trước ở luật quét thân hàm (AUD-SEC-660/661):

- **AUD-SEC-1001.** `FUNC_DEF_RE` chỉ nhận tên hàm bắt đầu bằng chữ-số. Bash chạy được hàm tên `.g`, `@g`, `!g`, `~g`, `,g`, `^g`, `]g`, nên `.g() { bash; }; echo '…' | .g` qua ở cả hai chính sách.
- **AUD-SEC-1002.** Luật chỉ xét chiều "thân dùng biến bị gán lại sau định nghĩa". Chiều ngược lại lọt: `g() { t=.claude/settings.json; }; t=out.txt; g; echo x > $t`.

Bản sửa đầu (#1227, head `7e7f4601`) bị rà độc lập trả REQUEST CHANGES:

- 🔴 tên đích tìm trên view `live`, nơi chữ trong nháy đơn đã thành khoảng trắng, nên `export 'd=.claude'`, `declare -g 't=…'`, `export $'t=…'` vẫn lọt (cả ở chiều `_late_assigned`);
- 🟠 luật "có dấu đóng khối giữa lần gán và lần dùng" bắt cả `)` của `x=$(…)`, `case`, `$((…))`, `arr=(…)` và `]]`, nên chặn oan lệnh lành;
- 🟢 phần nhìn trước từ gán trong `FUNC_DEF_RE` vượt qua ký tự tách, chạy bậc hai trên `";a[" * n`.

`guard.py` đã ở đúng trần 25.459 dòng.

## Quyết định

1. **Tên hàm theo danh sách đóng** (1001, D-611). Tên là mọi từ đứng ngay trước `()`, như `_func_names`. Chỉ trừ từ gán (`a=()`, `a+=()`, `a[0]=()`), vì bash không nhận chúng là định nghĩa hàm. Phần nhìn trước của từ gán dừng ở ký tự tách, nên regex chạy tuyến tính.
2. **Biến do thân hàm gán xét theo khoảng thân** (1002). Mỗi định nghĩa hàm có thân `{ … }` được xét riêng, tối đa 64 định nghĩa; quá số này thì coi là không biết.
   - Dấu đóng của thân tính hai lần trên view `bare` (chữ ngoài nháy, `${…}` và ký tự thoát đã xoá):
     - dấu đóng sớm nhất bash có thể nhận: chỉ mở nhóm ở vị trí lệnh, đóng ở mọi `}` đứng riêng;
     - dấu đóng muộn nhất: mọi `{ ` mở nhóm, chỉ đóng sau `;`/`&`/xuống dòng.
   - Biến gán trong khoảng tới dấu đóng muộn nhất mà còn dùng sau dấu đóng sớm nhất là không biết (`BUDGET`). Không thấy dấu đóng thì xét mọi chỗ sau thân.
   - Thân `( … )` chạy ở shell con nên bỏ qua. Thân từ khoá (`if`, `for`…) xét mọi chỗ sau định nghĩa.
   - `)`/`}` trong giá trị gán, `case`, `[[ ]]` không còn được tính là dấu đóng. `foo()` trong nháy kép không có thân nên cũng không tính.
3. **Tên đích tìm cả trên chữ đã bỏ dấu nháy** (rà #1227). View `deq` có cùng độ dài lệnh, dấu `'`/`"` được thay bằng ký tự rỗng. `LATE_ASSIGN_FMT` tìm trên cả `live` lẫn `deq`, ở cả `_body_assigned` lẫn `_late_assigned`.
4. **Trần dòng `.claude/hooks/guard.py` nâng thêm 39 dòng, từ 25.459 (ADR-0162) lên 25.498.** Phần thêm gồm `_body_assigned`, `_group_close` cùng các hằng `FUNC_DEFS_MAX`/`FUNC_BODY_RE`/`GROUP_TOK_RE`/`QUOTE_CHAR_RE`, `_assigned`, view `deq` và `FUNC_DEF_RE` viết thành nhiều dòng. Phần đọc biến dùng được gộp vào `_var_uses`, dùng chung với `_late_assigned`. Số đo là `wc -l` sau sửa.

Phương án đã xét cho trần dòng:

- **A — dời mã sang mô-đun riêng cạnh `guard.py` (ADR-0043).** Bộ cài chỉ chép hook được `settings.json` đăng ký và tệp chúng nạp qua `$(dirname "$0")/…` (`registered_hooks`). Mô-đun Python mới mà `guard.py` nhập sẽ không được chép sang dự án đích. Khi đó guard lỗi lúc nhập, và hook fail-open thì cho qua mọi lệnh. Muốn làm được phải sửa `scripts/install.py` và test bộ cài, ngoài `files:` của task. Rủi ro hở hàng rào lớn hơn lợi ích.
- **B — ADR nâng trần (chọn).** Mã mới nằm cạnh luật cũ mà nó mở rộng. Không đổi cách cài.

Phương án đã xét cho 1002:

- **A — có dấu đóng khối bất kỳ giữa lần gán và lần dùng** (bản đầu). Đơn giản, nhưng chặn oan lệnh lành (rà #1227 🟠).
- **B — khoảng thân theo dấu đóng sớm nhất và muộn nhất (chọn).** Là tập cha của chiều "thân gán, dùng sau thân" cho mọi cách bash có thể đọc dấu đóng. Đó là cách hiểu chặt hơn khi chưa chắc.

## Phép đo

So quyết định thô của base `c46c9a69` (guard trùng `d620f9e2`) với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`.

| Tập | Base chặn (mỗi chính sách) | Nới | Siết trên lệnh base cho qua |
|---|---|---|---|
| Corpus ADR-0157 (49.317 chuỗi: fixture `guard.json`, literal `tests/**/*.py`, khối bash và `Gate:`/`Kiểm:` trong `.md`, giá trị `xt.yaml`) | 15.556 | **0 mặc định; 0 strict** | 18 mặc định; 18 strict |
| Corpus của rà #1227 (7.318 chuỗi) | 4.378 | **0 mặc định; 0 strict** | 7 mặc định; 7 strict |

Mọi lệnh bị siết đều là literal tấn công hay ca "phải chặn" do chính test của T-5601 viết. 13 lệnh lành của test "không chặn oan" trả `NONE` ở cả hai chính sách, gồm 9 lệnh rà #1227 nêu.
Ngoài corpus:

- 88 lệnh tấn công của rà #1227 đều bị chặn, trừ 9 lệnh còn `NONE` ở cả base lẫn nhánh: 8 dạng vòng lặp (AUD-SEC-1003) và 1 dạng biến môi trường đọc bởi chương trình con.
- `bash_decision` trên `echo "…;a[…"` dài 48 KB chạy bằng base.
- `FUNC_DEF_RE` tuyến tính trên `" a["`, `";a["`, `"(a["`, `"$a["`, `"|a["`, `"<a["` lặp lại.

## Hệ quả

- Các dạng của 1001 và 1002 bị `BUDGET` ở cả hai chính sách. Hành vi này được giữ bởi:
  - `tests.test_guard_func_digit`: bộ sinh tên từ mọi ký tự ASCII in được, lọc bằng bash thật; bộ sinh 2.268 biến thể gán trong thân; 13 lệnh lành; ca đồng thời; ca tuyến tính;
  - `GuardFuncScopeTest`;
  - fixture `guard-sec1001-*`, `guard-sec1002-*`.
- Còn hở, ghi sổ riêng:
  - biến gán lại trong thân vòng lặp sau lần dùng ở cùng thân (AUD-SEC-1003, T-5607);
  - biến môi trường do hàm `export` rồi chương trình con đọc (`perl -e '…$ENV{t}…'`), cùng họ AUD-HAR-906 đã ghi nợ.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
