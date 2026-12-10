# ADR-0160: Guard xét số học của shell con với tên nhiễm của lệnh ngoài, gấp hằng chuỗi tên hàm nạp; nới trần dòng của guard thêm 103 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-10 (T-5334, AUD-HAR-906, 908; nợ rà #1147, cổng ký D-783; ngưỡng chặn oan D-777).
- **Liên quan:** [ADR-0157](0157-guard-arith-name-flow-line-ceiling.md), [ADR-0159](0159-guard-tree-hookspath-checkout-dest-line-ceiling.md), [ADR-0063](0063-guard-canonical-subset.md).

## Bối cảnh

ADR-0157 để hở hai lớp, ghi nợ theo D-778:

- **AUD-HAR-906 🟠.** Shell con đọc biến môi trường. `export x="$(cat f)"; bash -c '(( x ))'` và `x="$(cat f)"; export x; bash -c 'echo $((x))'` qua ở cả hai chính sách. Thân `bash -c` được quét riêng, không thấy tên nhiễm của lệnh ngoài. Với `f` chứa `a[$(touch P)]`, bash 5.3.9 tạo `P`.
- **AUD-HAR-908 🟢.** Tên hàm nạp ghép bằng hằng chuỗi: `getattr(runpy, 'run_' + 'path')` qua vì `_xt_loader_word` chỉ so chữ nguyên.

## Quyết định

1. **Chữ có nháy/`\` đọc như mã (906).** `_child_code` bỏ nháy từng từ có nháy/`\` của lệnh và tách nó thành lệnh đơn, lồng tới 3 tầng. Lệnh đơn và chữ thân được cộng vào tập lệnh mà `_arith_taint_why`/`_arith_flow_why` xét. Vì vậy luật luồng theo tên của ADR-0157 (`_flow_tainted`, `_flow_links`, chỗ nhận số nguyên) áp chung cho lệnh ngoài và thân shell con, không chép logic. Áp cho thân `bash -c`/`sh -c`, `\bash`, `'bash'`, `b\ash`, `command`/`nohup`/`env`, `find -exec sh -c`, `echo '…' | bash`, thân ghép nháy `'(''( x )'')'`, `$'…'`, lồng `bash -c "bash -c '…'"`. Biểu thức số học còn được lấy trên dạng bỏ nháy/`\` của cả lệnh (`_plain_text`), nên heredoc vào shell cũng tính.
   - Từ gán (`NAME=…`) không đọc như mã: giá trị là dữ liệu. Thân bỏ nháy mà không tách được (`ScanTooComplex`, vd heredoc dở sau bỏ nháy) chỉ còn chữ thân, không làm cả lệnh thành quá phức tạp.
   - Mọi từ gán của lệnh đơn là cạnh lan, kể cả sau `env` (`env x="$(cat f)" bash -c …`).
   - **Không đòi tên phải được `export`.** Biến thừa kế từ môi trường (đã export từ trước) mà lệnh gán lại thì shell con vẫn thấy giá trị mới; guard không biết môi trường lúc chạy. `set -a` cũng export mọi gán. Đòi `export` sẽ hở, nên luật chặn khi tên nhiễm được nhắc trong số học của thân, có export hay không.
2. **Gấp hằng chuỗi trước khi so tên hàm nạp (908).** `_xt_loader_word` duyệt cây biểu thức từ con lên cha (`_fold_str`, `_fold_binop`, `_fold_call`) và gấp:
   - chữ, `+` hai hằng;
   - `%` khi mẫu chỉ có `%s`/`%%`;
   - f-string không đặc tả định dạng, chuyển đổi chỉ `!s`;
   - `'…'.join([hằng…])`;
   - `'…'.format(hằng…)` khi mẫu chỉ có `{}`/`{N}`.

   Đặc tả độ rộng (`'%*d' % (10**9, 1)`, `f'{x:>1000000000}'`) không gấp, để tránh nổ bộ nhớ. Chuỗi gấp dài hơn 256 ký tự không lưu: phép gấp không bỏ chữ của toán hạng, nên chuỗi dài không thành tên hàm nạp. Duyệt một lượt nên tuyến tính.
3. **Trần dòng `.claude/hooks/guard.py` nâng từ 25.253 (ADR-0159) lên 25.356 (+103).** Phần thêm là `_child_code`, `_flow_texts`, `_fold_str`, `_fold_binop`, `_fold_call`, `_safe_format` và hằng `QUOTE_CHARS_RE`, `ARITH_KEY_RE`, `FOLD_PCT_RE`, `FOLD_FMT_RE`. Số đo là `wc -l` sau sửa. Lý do không tách module giống ADR-0139.

Phương án đã xét cho 906:

- **A — chỉ khi tên được `export`/`declare -x`/gán đầu lệnh/`env`/`set -a`.** Hẹp hơn nhưng hở với biến đã có trong môi trường, vì gán lại thì shell con thấy giá trị mới.
- **B — chỉ khi đầu lệnh là shell (`_ifs_head` ∈ `SHELLS`).** Hở với `find -exec sh -c`, `xargs sh -c`, ống vào shell, heredoc.
- **C — mọi chữ có nháy đọc như mã, không đòi export (chọn).** Chặt nhất. Số đo dưới đây cho thấy chặn oan nằm trong ngưỡng 0,1 % của D-777.

## Phép đo

So quyết định thô của base `cf73166a` (guard trùng nhánh `docs/signoff-accept-debts`) với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Tập chuỗi theo ADR-0157 lấy từ cây base, không gồm chuỗi do task này viết: fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong `docs/`, `framework/` và các tệp `.md` ở gốc, cùng giá trị của `xt.yaml`. Tổng cộng 46.863 chuỗi. Base cho qua 32.092 chuỗi ở mỗi chính sách.

| Phương án | Nới | Siết trên lệnh base cho qua |
|---|---|---|
| C, bản đầu (khoá mảng kết hợp tính là số học) | 0 | 1/32.092 (0,003 %) mỗi chính sách |
| **C + khoá `[k]=` của mảng khai `-A` là chuỗi (chọn)** | **0** | **0/32.086 (0 %) mặc định; 0/32.086 (0 %) strict** |

Bản đầu siết `declare -A m=(["a"]=1); export PATH="$HOME/bin:$PATH"; read -r a b < f; echo "$a"`, một literal mà `GuardMatrixTest` ghim là qua. Với mảng kết hợp, khoá là chuỗi. Bản chọn bỏ khoá `[k]=` khỏi chữ bỏ nháy khi tên mảng được khai `-A` trong lệnh (`_decl_names(…, "A")`). Giá trị trong mảng vẫn xét. Với mảng chỉ số, `read -r x < f; m=(["x"]=1)` chạy được lệnh giấu trên bash 5.3.9, và base cho qua (lỗ có từ trước, nay bị chặn). Lượt đo bản chọn chạy cùng lúc với cổng commit. Base chỉ cho qua 32.086 chuỗi, thay vì 32.092 ở lượt trước, vì máy tải cao làm hết ngân sách thời gian. Với các chuỗi base chặn do hết giờ, phép so vẫn đếm nới nếu nhánh cho qua, và kết quả là 0.

Ngoài corpus, mọi dạng 906 và 908 trong `ArithEnvChildTest` và `XtFileFormsGuardTest` bị chặn ở nhánh. Ở base, `export x="$(cat f)"; bash -c '(( x ))'` và các biến thể `env`/`set -a`/`\bash`/`find -exec`/ống đều qua. Năm dạng `getattr(runpy, <ghép hằng>)` cũng qua. Mỗi dạng 906 trong `RUNS` chạy trên bash 5.3.9 đều tạo `P`.

## Hệ quả

- Các dạng của 906 và 908 bị BUDGET hay STAGE_APPROVE ở cả hai chính sách. `tests.test_guard_audit1019.ArithEnvChildTest` chạy từng dạng 906 trên bash thật: dạng bị chặn tạo được `P`, đối chứng thì không. `tests.test_hooks.XtFileFormsGuardTest` giữ các dạng 908. Fixture `guard-t5334-*`: 46 ca.
- Còn hở, chấp nhận theo mô hình:
  - script ngoài (`bash s.sh`, `make`, `npm run`) đọc biến môi trường. Guard không đọc tệp lúc chạy;
  - tên hàm nạp đi qua biến chuỗi (`n = 'run_path'; getattr(runpy, n)`). Base cũng cho qua, ngoài phạm vi AUD-HAR-908.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
