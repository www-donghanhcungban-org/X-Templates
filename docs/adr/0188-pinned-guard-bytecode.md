# ADR-0188: Hook chạy guard từ bytecode có băm ghim trong git, lệch thì biên dịch từ nguồn

- **Trạng thái:** Đề xuất ngày 2026-12-24 cho T-5827 (R-50, R-51 của [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
  Phiên chính ghi mã quyết định khi duyệt.
- **Thay một phần:** D-307 và ràng buộc "Bộ nạp guard compile từ nguồn" của [ADR-0091](0091-progress-hook-cap-and-split-constraints.md),
  chỉ cho đúng tệp `guard.py` khi hook gọi. Mọi tệp khác và mọi bộ nạp khác vẫn biên dịch từ nguồn.
- **Liên quan:** [ADR-0054](0054-fail-closed-unavailable-state-lock-and-guard-loader.md),
  [ADR-0093](0093-guard-split-order-and-sibling-loader.md), [ADR-0185](0185-hooks-fail-closed-without-guard.md), AUD-SEC-074.

## Bối cảnh

Mỗi lời gọi Bash hay Edit khởi động Python rồi biên dịch 1,5 MB `guard.py`. Trên máy dev, hook tốn khoảng 600 mili giây, trong đó
biên dịch chiếm hơn 400.

D-307 bác việc cache vì khoá là băm của nguồn: khoá đó công khai và không nói gì về bytecode, nên ai ghi được cache thì thay được guard
mà git diff không thấy. Lý lẽ này vẫn đúng. Mọi cache khoá theo băm nguồn, kể cả pyc kiểu checked-hash, vẫn bị loại.

Dữ kiện đã khác:

- **Không cần bí mật để ký.** Bytecode của CPython dựng lại được từng byte: cùng băm qua nhiều lần chạy, nhiều giá trị
  `PYTHONHASHSEED` và ba bản dựng 3.15.2; 3.14.4 và 3.14.6 cũng cùng băm. Băm của chính bytecode vì thế ghim được trong git và ai cũng
  kiểm được bằng cách biên dịch lại.
- **Chi phí đã gấp ba** so với lúc quyết D-307 (khoảng 130 mili giây).
- **"Chỉ cache mới tạo đường ẩn" không đủ.** `python3 -I -S -B` vẫn đọc pyc của thư viện chuẩn. Đổi pyc đó thì guard cũng đổi mà
  không tệp nào của dự án đổi (xem Giới hạn). Điều này không phải lý do nới điều kiện dưới đây.

## Quyết định

1. **Tệp ghim** `.claude/hooks/guard-pin.sh` do git theo dõi. Mỗi bản Python khung hỗ trợ (3.13, 3.14, 3.15) có một dòng: khoá Python
   (`cache_tag`, số magic, `abiflags`, mức tối ưu), cỡ bytecode, băm `guard.py`, và băm gộp của cả khoá, băm nguồn và bytecode. Dòng cũ
   đem đặt dưới nguồn mới thì không khớp.
2. **Hook chỉ chạy bytecode khi băm của đúng những byte sắp `unmarshal` khớp dòng ghim.** Nguồn, tệp ghim và bytecode đều được đọc một
   lần vào bộ nhớ nên không có khe giữa lúc kiểm và lúc chạy. Đọc bằng `O_NONBLOCK` và `O_NOFOLLOW`, chỉ nhận tệp thường, đúng cỡ đã
   ghim và dưới 64 MiB; nền thiếu hai cờ đó thì `lstat` loại liên kết và FIFO. Bất kỳ sai lệch hay ngoại lệ nào, gồm `MemoryError`,
   đều dẫn về biên dịch từ nguồn.
3. **Kho bytecode** ở `~/.cache/x-templates/guard/` (theo `XDG_CACHE_HOME`). Không cần tin nó: sửa kho chỉ làm mất phần nhanh.
   `session-start.sh` đổ kho ở tiến trình nền, chỉ ghi khi dựng ra đúng băm đã ghim. Hook không bao giờ ghi kho. Không ghi được, hoặc
   Python của máy biên dịch khác, thì hook chạy từ nguồn.
4. **Tệp ghim đúng cho nguồn hiện tại hoặc vắng, không có trạng thái cũ.** Một dòng ghim "cũ" có thể là dòng gài sẵn cho bản guard sắp
   phát hành. PR sửa `guard.py` thì xoá tệp ghim bằng `python3 scripts/xt_guard_pin.py drop`; bản phát hành sinh lại bằng `write`, lệnh
   này cần đủ ba bản Python.
5. **Kiểm bằng cách dựng lại.** CI dựng lại cả tệp bằng đủ ba bản Python ở mọi PR rồi so từng byte; dòng thừa, thiếu hay lạ là đỏ, vắng là
   xanh. `release-check` ra NO-GO khi repo khung không có tệp ghim đúng, và bản phát hành phải chờ CI của đúng commit (ADR-0180). `doctor`
   dựng lại dòng của Python đang chạy và so cả tệp với băm trong manifest cài đặt; lệch là lỗi. Bộ kiểm là một tệp, nạp từ nguồn, không
   đọc `__pycache__`.
6. **Bộ cài** xoá tệp ghim cũ trước khi đổi `guard.py`, rồi ghi tệp ghim của bản khung. Dự án giữ `guard.py` riêng thì tệp ghim bị xoá.
   Không bao giờ sinh `guard-pin.sh.xtemplates-new`.
7. **Tên có đuôi `.sh` dù chỉ chứa dữ liệu**, để lệnh khôi phục của `fence.sh` và `xt_adapter.py` nhận nó, và để dòng `*.lock` hay gặp trong
   `.gitignore` không giấu nó. Mọi dòng là chú thích nên chạy nhầm cũng không làm gì. Luật ghi của guard vốn áp cho cả thư mục
   hook, nên tệp ghim chịu đúng luật của `guard.py` mà không phải thêm luật.

## Kết quả đo

`pre-bash-guard.sh` và `pre-edit-guard.sh` chạy trọn, trung vị 21 lần, ba cây hook xen kẽ, CPython 3.15.2 trên WSL2, tải máy 3,6 đến 5.

| Lời gọi | Trước | Sau, không có tệp ghim | Sau, có tệp ghim |
|---|---|---|---|
| Bash `ls -la` | 601 ms | 600 ms | 162 ms |
| Bash lệnh ghép | 653 ms | 659 ms | 225 ms |
| Bash bị chặn | 613 ms | 623 ms | 186 ms |
| Edit | 604 ms | 604 ms | 161 ms |

Mục tiêu 250 mili giây của hook đạt ở trung vị; p90 của lệnh ghép là 276. Quyết định trùng nhau ở toàn bộ 4.816 ca guard của
`autonomy-bench` khi so bytecode ghim với bản biên dịch từ nguồn.

## Phương án đã loại

- **Cho tệp ghim được cũ, chỉ đòi tươi khi cắt bản:** phiên phát triển đỡ phải xoá, nhưng mở đường gài sẵn ở điểm 4.
- **Bắt tệp ghim tươi ở mọi PR:** repo khung luôn nhanh, nhưng mọi PR sửa guard xung đột ở cùng ba dòng và máy nào cũng cần ba bản Python.
- **Biên dịch từng hàm ở lần gọi đầu, không có bytecode:** không thêm bề mặt tin cậy, nhưng Bash vẫn khoảng 360 đến 460 mili giây.
- **Tiến trình guard thường trú:** thêm socket, vòng đời và trạng thái sống lâu.
- **Commit luôn bytecode:** khoảng 2,5 MB cho mỗi bản Python ở mỗi lần đổi, không ai rà được.
- **Tệp ghim riêng cho máy phát triển, không commit:** đúng lỗi D-307, vì git diff không thấy nó.

## Hệ quả

- **Repo khung không phải lúc nào cũng nhanh.** Từ lần sửa `guard.py` đầu tiên sau một bản phát hành tới bản kế, tệp ghim vắng và hook chậm
  như cũ. Từ 2026-12-01 có 32 trên 447 commit sửa `guard.py`, nên phần lớn thời gian phát triển khung là không có. Người hưởng lợi là dự
  án đích dùng guard nguyên bản. Chưa có cách nào cho người phát triển khung cùng hưởng mà vẫn giữ điểm 4.
- Dự án tự sửa `guard.py` thì hook chạy từ nguồn như trước.
- Ngay sau khi cài hoặc nâng bản, hook còn chậm tới lần SessionStart kế.
- Sửa được **cả** tệp ghim lẫn kho thì thay được guard. Tệp ghim hiện trong git diff và CI dựng lại nên việc này lộ như sửa thẳng
  `guard.py`, nhưng người rà chỉ thấy một dòng băm: phép dựng lại mới là lớp chính.
- Bytecode phá mà khớp băm có thể làm sập guard; hook khi đó chặn (ADR-0185) và lời báo nêu tệp ghim.

**Chưa làm:** `xt.py --help` dưới 250 mili giây. Bytecode chỉ đưa nó về khoảng 236 đến 264 vì thân mô-đun và việc dựng argparse chiếm phần còn lại;
Python luôn biên dịch tệp chính nên còn phải tách vỏ. Làm sau khi T-5829 giảm `xt.py`. `xt_adapter.py` (host khác), hộp thoại PermissionRequest và
các công cụ kiểm vẫn nạp guard từ nguồn.

**Giới hạn đã biết:**

- pyc của thư viện chuẩn và trình `python3` trên PATH thuộc người dùng thì sửa được, trước cũng như sau ADR này. Guard cho qua lệnh `cp` vào
  hai chỗ đó. Lớp đỡ là sandbox hệ điều hành (`LOOP-HARNESS-022`).
- Dòng của bản Python mà máy không có thì `doctor` chỉ so qua manifest, và manifest cũng nằm trong dự án. Dự án đích không có job CI dựng lại.
- Bản vá Python mới có thể biên dịch khác: máy đó mất phần nhanh. CI ghim số bản vá để không đỏ vì chuyện này.
- Chưa đo trên Windows, macOS và Python free-threaded. Nền biên dịch khác thì chạy từ nguồn.

**Đường lùi:** xoá `.claude/hooks/guard-pin.sh`: hook về đúng đường cũ, không phải đổi gì khác.

**Kiểm:** `python3 -m unittest tests.test_pinned_bytecode`, gồm mọi ca tấn công của lượt phản biện.
