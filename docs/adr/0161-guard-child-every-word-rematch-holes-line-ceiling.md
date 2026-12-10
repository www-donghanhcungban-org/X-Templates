# ADR-0161: Guard đọc mọi từ và heredoc của shell con như mã, miễn khoá `-A` theo từ khai, `BASH_REMATCH` và chỗ thay lúc chạy là nhiễm; nới trần dòng của guard thêm 80 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-11 (T-5336, AUD-HAR-912, 913, 914, 915; nợ rà #1154, cổng ký D-786; ngưỡng chặn oan D-777).
- **Liên quan:** [ADR-0160](0160-guard-env-child-arith-const-fold-line-ceiling.md), [ADR-0157](0157-guard-arith-name-flow-line-ceiling.md), [ADR-0063](0063-guard-canonical-subset.md).

## Bối cảnh

Rà độc lập cổng ký (D-786) trên #1154 bắt bốn lỗ của luật luồng nhiễm theo tên (ADR-0157, ADR-0160). Mọi dạng dưới đây qua ở base `3ec92e37`, cả hai chính sách. Trong thư mục tạm có `f` chứa `a[$(touch P)]`, bash 5.3.9 chạy chúng thì tạo `P`.

- **AUD-HAR-912 🔴.** `_decl_names(heads, "A")` gom mọi tên từng khai `-A` ở bất kỳ đâu rồi bỏ khoá `[k]=` của mọi `m=(…)` cùng tên: `read -r x < f; (declare -A m); m=(["x"]=1)`, sau `unset m`, trong thân `bash -c`, trong hàm. Cờ `+A` cũng được miễn dù không làm mảng kết hợp.
- **AUD-HAR-913 🔴.** `BASH_REMATCH` không là tên nhiễm: `[[ "$(cat f)" =~ .* ]]; (( BASH_REMATCH ))`, `$(( BASH_REMATCH[1] ))`, `let BASH_REMATCH`, `export x=$BASH_REMATCH; bash -c '(( x ))'`.
- **AUD-HAR-914 🟠.** `_child_code` chỉ đọc từ có nháy/`\`, bỏ từ dạng gán, lồng tới 3 tầng: `bash -c RANDOM=x` (cả `OPTIND`, `HISTCMD`, `SRANDOM`), tiền tố `nohup|command|exec|timeout`, `env -S '…'`, `eval '…'`, `echo RANDOM=x | bash`, `bash <<< RANDOM=x`, heredoc `let x`/`declare -i n=x`, `y=$(bash -c 'let x')`, `echo "$(bash -c 'let x')"`, 4 tầng `bash -c`.
- **AUD-HAR-915 🟠.** Chỗ thay lúc chạy không được coi là tên động: `xargs -I{} bash -c 'let {}'`, `-I%`, `printf 'let %s\n' x | bash`, `find … -exec bash -c 'let {}' \;`.

## Quyết định

1. **Khoá mảng kết hợp theo từ khai (912).** Khoá `[k]=` chỉ là chuỗi trong `(…)` là giá trị của chính từ `declare|typeset|local -…A… NAME=(…)` (`ARITH_ASSOC_RE`; mọi cờ đứng giữa đều dạng `-`). Không miễn theo tên trên cả lệnh. Phép so chạy trên chữ bỏ nháy, theo vị trí, một lượt.
2. **`BASH_REMATCH` là đích gán (913).** Mỗi lệnh đơn có từ `=~` thêm cạnh lan `BASH_REMATCH ← các từ đứng trước =~` (`_rematch_links`). Đồ thị lan của ADR-0157 xử lý phần còn lại: vế trái có thay lệnh, hay nhắc tên nhiễm, thì `BASH_REMATCH` (cả `[n]`) nhiễm.
3. **Mã của shell con (914).**
   - Lệnh có tên shell (`SHELLS`), `eval`, `source` hay `.` ở bất kỳ đâu trên dạng bỏ nháy (`CHILD_SHELL_RE`): mọi từ là mã, cả từ trần và từ dạng gán. Thân heredoc cũng là mã. Không đòi tên shell đứng đầu lệnh, nên `nohup`, `command`, `exec`, `timeout`, `env -S`, ống vào shell, `xargs sh -c` đều tính.
   - Ngoài shell vẫn giữ luật cũ: từ có nháy/`\` là mã, từ gán và từ trần là dữ liệu. Commit có thông điệp heredoc (`git commit -m "$(cat <<'EOF' … EOF)"`) vì thế không bị đọc như mã.
   - Chữ trong `$(…)`, `<(…)`, `>(…)` và backtick của mọi từ luôn là mã (`_substs`; ngoặc cân, không xét nháy). Cách này không qua `_dequote` (bỏ nháy làm dính `"$(bash -c 'let x')"`).
   - Lồng không cắt ở 3 tầng. Tới `CHILD_DEPTH` = 32 tầng, hay tổng chữ xét vượt 64 × độ dài lệnh + 4 KiB, thì `ScanTooComplex` (chặn BUDGET, không đoán).
   - Mảnh `["k"]=v)` do tách token cắt ở `(` không đọc như mã: gán mảng đã xét trên chữ bỏ nháy (giữ miễn khoá của quyết định 1).
4. **Chỗ thay lúc chạy (915).** Khi lệnh có nguồn nhiễm (`CHILD_TAINT_RE`: thay lệnh, backtick, tham số vị trí, `read`/`mapfile`/`select`/`getopts`/`for`), mỗi thân shell con có chỗ thay được xét thêm một bản thay chỗ đó bằng `_` (`_child_holes`). `_` nhiễm khi lệnh có nguồn (ADR-0157). Chỗ thay gồm `{}` khi có `xargs`/`parallel`/`find -exec|-execdir|-ok|-okdir`; `%s`/`%b`/`%q` khi có `printf`; replace-str của `xargs -I R`/`-iR`/`--replace=R`.
5. **Trần dòng `.claude/hooks/guard.py` nâng từ 25.356 (ADR-0160) lên 25.436 (+80).** Phần thêm gồm `_child_code` viết lại, `_child_data`, `_child_split`, `_here_texts`, `_substs`, `_paren_end`, `_child_holes`, `_rematch_links` và hằng `ARITH_ASSOC_RE`, `CHILD_*`, `XARGS_REPL_RE`. Số đo là `wc -l` sau sửa. Lý do không tách module giống ADR-0139.

Phương án đã xét cho 914:

- **A — mọi từ của mọi lệnh là mã, không xét có shell.** Chặt nhất, nhưng thông điệp commit, chữ `echo` hay giá trị gán thường thành lệnh đơn giả (`read`, `let`). Rủi ro chặn oan cao hơn mà không chặn thêm dạng nào: muốn chạy mã thì lệnh phải có shell, `eval` hay `source`.
- **B — chỉ thân của lệnh có đầu là shell (`_ifs_head` ∈ `SHELLS`).** Hở với `nohup`/`timeout`/`env -S`, ống vào shell, `xargs`/`find -exec` (đã loại ở ADR-0160).
- **C — mọi từ là mã khi tên shell/`eval`/`source` có ở bất kỳ đâu trên dạng bỏ nháy (chọn).**

## Phép đo

So quyết định thô của base `3ec92e37` với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Tập chuỗi theo ADR-0157 lấy từ cây base, không gồm chuỗi do task này viết: fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong `docs/`, `framework/` và các tệp `.md` ở gốc, cùng giá trị của `xt.yaml`. Tổng cộng 53.156 chuỗi.

| Phương án | Nới | Siết trên lệnh base cho qua |
|---|---|---|
| **Quyết định 1–4, phương án C cho 914 (chọn)** | **0** | **0/39.013 (0 %) mặc định; 0/38.156 (0 %) strict** |

Không chuỗi nào đổi quyết định thô (cả mã chặn) giữa base và nhánh. Phương án A của 914 không đo riêng, vì C đã chặn mọi dạng của dòng sổ. Lượt đo chạy trên guard trùng từng byte với `guard.py` của commit sửa 915. Ngoài corpus, guard chạy các tệp probe của review #1154 cùng ca của task này: nới 0 ở hai chính sách, không dạng nào qua mà tạo `P`.

Ngoài corpus, mọi dạng trong bốn dòng sổ bị chặn ở nhánh, ở hai chính sách, và đều qua ở base. Mỗi dạng trong `RUNS` của `AssocKeyScopeTest`, `RematchTaintTest`, `ChildBodyCodeTest`, `ChildHoleTest` chạy trên bash 5.3.9 tạo `P`; đối chứng thì không.

## Hệ quả

- Các dạng của 912–915 bị BUDGET ở cả hai chính sách. `tests.test_guard_audit1019` (bốn lớp trên, dùng chung `_BashRunsMixin`) chạy từng dạng trên bash thật. `test_unsplittable_body_keeps_text_only` đổi theo luật mới: có shell thì từ gán cũng là mã. Fixture `guard-t5336-*`.
- Còn hở, chấp nhận theo mô hình:
  - script ngoài (`bash s.sh`, `make`) đọc biến môi trường — như ADR-0160;
  - chỗ thay lúc chạy khi lệnh không có nguồn nhiễm theo `CHILD_TAINT_RE` (giá trị chỉ đến từ môi trường có trước lệnh).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
