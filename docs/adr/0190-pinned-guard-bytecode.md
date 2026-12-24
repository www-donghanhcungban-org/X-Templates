# ADR-0190: Hook chạy guard từ bytecode có băm ghim ngay trong `_lib.sh`, lệch thì biên dịch từ nguồn

- **Trạng thái:** Đề xuất ngày 2026-12-24 cho T-5827 (R-50, R-51 của [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
  Phiên chính ghi mã quyết định khi duyệt.
- **Thay một phần:** D-307 và ràng buộc "Bộ nạp guard compile từ nguồn" của [ADR-0091](0091-progress-hook-cap-and-split-constraints.md),
  chỉ cho đúng tệp `guard.py` khi hook gọi. Mọi tệp khác và mọi bộ nạp khác vẫn biên dịch từ nguồn.
- **Liên quan:** [ADR-0054](0054-fail-closed-unavailable-state-lock-and-guard-loader.md),
  [ADR-0093](0093-guard-split-order-and-sibling-loader.md), [ADR-0185](0185-hooks-fail-closed-without-guard.md), AUD-SEC-074.

## Bối cảnh

Mỗi lời gọi Bash hay Edit khởi động Python rồi biên dịch 1,5 MB `guard.py`. Hook tốn hơn 500 mili giây trên máy dev, phần lớn là biên dịch.

D-307 bác việc cache vì khoá là băm của nguồn: khoá đó công khai và không nói gì về bytecode, nên ai ghi được cache thì thay được guard
mà git diff không thấy. Lý lẽ này vẫn đúng. Điều mới là bytecode của CPython dựng lại được từng byte, nên băm của chính bytecode ghim
được trong git và ai cũng kiểm được bằng cách biên dịch lại, không cần bí mật để ký.

## Quyết định

1. **Dòng ghim nằm trong `.claude/hooks/_lib.sh`**, giữa hai dấu mốc `guard-pin`, là hằng `PINS` trong mã của bộ nạp `guard_run`. Mỗi bản
   Python khung hỗ trợ (3.13, 3.14, 3.15) có một dòng: khoá Python (`cache_tag`, số magic, `abiflags`, mức tối ưu), cỡ bytecode, băm
   `guard.py`, và băm gộp của cả khoá, băm nguồn và bytecode.
2. **Hook chỉ chạy bytecode khi băm của đúng những byte sắp `unmarshal` khớp dòng ghim.** Nguồn và bytecode đều đọc một lần vào bộ nhớ nên
   không có khe giữa lúc kiểm và lúc chạy. Kho đọc bằng `O_NONBLOCK` và `O_NOFOLLOW` sau `lstat`, không quá cỡ đã ghim. Lệch hay ngoại lệ ở
   bước nào cũng dẫn về biên dịch từ nguồn. Trước khi guard chạy, bộ nạp không chạy tiến trình con và không đọc stdin.
3. **Kho bytecode** ở `~/.cache/x-templates/guard/` (theo `XDG_CACHE_HOME`). Không cần tin nó: sửa kho chỉ làm mất phần nhanh.
   `session-start.sh` chạy `warm` ở nền: dựng bytecode từ nguồn, trùng dòng ghim thì mới đổ. Hook guard không bao giờ ghi kho.
4. **Ở repo khung, khối rỗng hoặc đúng cho `guard.py` hiện tại.** PR sửa `guard.py` thì làm rỗng bằng `python3 scripts/xt_guard_pin.py
   drop`; lúc cắt bản điền lại bằng `write`, cần đủ ba bản Python. Job `checks` của CI dựng lại bằng ba bản vá ghim cứng ở mọi PR rồi so
   từng byte. `release-check` ra NO-GO khi khối rỗng hoặc ghi cho nguồn khác, và bản phát hành phải chờ CI của đúng commit (ADR-0180).
5. **Dự án đích không phải làm gì.** `_lib.sh` đi theo đường cài thường. Dự án sửa `guard.py` thì dòng ghim không khớp nguồn, hook chạy từ
   nguồn, `doctor` không báo gì về dòng ghim. Dự án giữ `_lib.sh` riêng thì bộ cài để bản mới ở `_lib.sh.xtemplates-new` như xưa nay; chưa gộp
   khối ghim thì hook chạy từ nguồn. Riêng `_lib.sh` tự sửa từ 3.49.0 trở về trước phải gộp ngay vì ADR-0185, không phải vì ADR này.

## Vì sao không dùng tệp ghim riêng

Bản đầu đặt dòng ghim ở `.claude/hooks/guard-pin.sh`. Hai vòng tấn công cho thấy tệp riêng tự sinh ra vấn đề của nó:

- **Vòng một:** tạo tệp ghim chưa theo dõi rồi che bằng `.git/info/exclude` thì thay được guard mà `git status` sạch. Bản sửa bắt hook hỏi
  index của git.
- **Vòng hai:** phép hỏi đó mở hai lỗ nặng hơn. Repo lồng ở gốc một dự án con của monorepo chứng nhận được tệp ghim độc. Vỏ bọc `git` có đọc
  stdin thì nuốt payload, guard thấy chuỗi rỗng và cho qua mọi lệnh. Cùng vòng này, `doctor` báo động giả khi `.claude` là symlink hoặc khi
  cài `--no-harness`, và `doctor --drift` đỏ sau đúng bước mà tài liệu yêu cầu.

`_lib.sh` chứa chính bộ nạp. Ai sửa được dòng ghim ở đó thì vốn sửa được bộ nạp, nên bề mặt phải tin bằng trước khi có ADR này, và không cần
git trong hook. Tệp này đã có sẵn luật ghi của guard, chỗ trong manifest, và lệnh khôi phục của `fence.sh`.

## Kết quả đo

`pre-bash-guard.sh` và `pre-edit-guard.sh` chạy trọn, trung vị 21 lần, ba cây hook xen kẽ, CPython 3.15.2 trên WSL2, máy gần như rảnh.

| Lời gọi | `origin/main` | Khối rỗng | Có dòng ghim |
|---|---|---|---|
| Bash `ls -la` | 529 ms | 534 ms | 143 ms |
| Bash lệnh ghép | 562 ms | 558 ms | 172 ms |
| Bash bị chặn | 545 ms | 549 ms | 158 ms |
| Edit | 525 ms | 529 ms | 140 ms |

## Phương án khác đã loại

- **Bắt khối ghim tươi ở mọi PR:** repo khung luôn nhanh, nhưng mọi PR sửa guard xung đột ở cùng ba dòng và máy nào cũng cần ba bản Python.
- **Biên dịch từng hàm ở lần gọi đầu, không có bytecode:** Bash vẫn khoảng 360 đến 460 mili giây.
- **Tiến trình guard thường trú:** thêm socket, vòng đời và trạng thái sống lâu.
- **Commit luôn bytecode:** khoảng 2,5 MB cho mỗi bản Python ở mỗi lần đổi, không ai rà được.

## Hệ quả

- **Repo khung không phải lúc nào cũng nhanh.** Từ lần sửa `guard.py` đầu tiên sau một bản phát hành tới bản kế, khối rỗng và hook chậm như
  cũ. Người hưởng lợi là dự án đích dùng `guard.py` và `_lib.sh` nguyên bản.
- Mỗi bản phát hành có đổi guard cũng đổi `_lib.sh`, nên dự án giữ `_lib.sh` riêng gặp `_lib.sh.xtemplates-new` thường hơn.
- Ngay sau khi cài hoặc nâng bản, hook còn chậm tới lần SessionStart kế.
- Người rà PR cắt bản thấy ba dòng băm không đọc được: phép dựng lại của CI mới là lớp kiểm.

**Chưa làm, tách thành việc sau:** mục tiêu `xt.py --help` dưới 250 mili giây của T-5827. Bytecode không đủ vì thân mô-đun và việc dựng
argparse chiếm phần lớn thời gian còn lại; làm sau khi T-5829 giảm `xt.py`. `xt_adapter.py` (host khác), PermissionRequest và các công cụ
kiểm vẫn nạp guard từ nguồn.

**Giới hạn đã biết:**

- pyc của thư viện chuẩn và trình `python3` trên PATH thuộc người dùng thì sửa được, trước cũng như sau ADR này. Guard cho qua lệnh `cp` vào
  hai chỗ đó. Lớp đỡ là sandbox hệ điều hành (`LOOP-HARNESS-022`).
- Dự án đích không có phép dựng lại. Sửa `_lib.sh` ở đó, dù là bộ nạp hay dòng ghim, chỉ lộ qua git và `doctor --drift` (`modified`). Dòng
  ghim bị đổi khó nhận ra bằng mắt hơn mã bị đổi.
- Bản vá Python mới có thể biên dịch khác: `warm` khi đó không đổ kho và máy đó mất phần nhanh. Không có lời báo nào cho việc này.
- Chưa đo trên Windows, macOS và Python free-threaded. Nền biên dịch khác thì chạy từ nguồn.

**Đường lùi:** ở repo khung, `drop` rồi commit thì mọi bản sau chạy từ nguồn, nhưng `release-check` ra NO-GO tới khi revert commit của ADR này.

**Kiểm:** `python3 -m unittest tests.test_pinned_bytecode`, gồm các ca tấn công còn áp dụng của ba lượt phản biện.
