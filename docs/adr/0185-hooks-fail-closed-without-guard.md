# ADR-0185: Hook guard không xét được thì chặn, không im lặng cho qua

- **Trạng thái:** Đã chấp nhận ngày 2026-12-24 theo D-950 của phiên chính (T-5824; R-43, R-44 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- **Thay một phần:** [ADR-0002](0002-harness-stop-points-and-evidence-hooks.md) (cho qua khi guard lỗi giữa chừng),
  [ADR-0019](0019-hard-exceptions-denied-under-no-ask.md) (mức `strict` thì hỏi khi guard vắng),
  D-057 (tool MCP ghi PR được qua khi guard không chạy).
  Hook phụ trợ và Stop hook vẫn bỏ qua lỗi như ADR-0002.

## Bối cảnh

Hook guard gọi `guard.py` bằng `python3`. Khi một trong hai không dùng được, mỗi hook tự xử một kiểu. Đo trên bản 3.49.0 với 69
lời gọi, 33 đến 42 lời gọi mỗi lượt được đối xử thoáng hơn lúc guard lành khi `python3` vắng, quá cũ hoặc là tệp giả; phần lớn không có
lời báo nào.

| Chỗ hỏng | Bash, PowerShell | Edit, Write | MCP ghi PR | MCP cục bộ | PermissionRequest |
|---|---|---|---|---|---|
| Không có `python3` | Chỉ chặn merge | Cho qua | Chỉ chặn merge | Như Bash | Im lặng |
| `python3` luôn lỗi (tệp giả) | Cho qua: không in được JSON | Cho qua | Cho qua | Cho qua | Im lặng |
| `guard.py` vắng, rỗng, sai cú pháp | Chặn, trừ lệnh xem (gồm `cat .env`) | Cho qua | Chỉ chặn merge | Theo hook con | Im lặng |
| Luật của guard ném lỗi | Chặn merge, xoá, ghi | Cho qua | Chỉ chặn merge | Theo hook con | Im lặng |
| `_lib.sh` vắng | Thoát 1 | Cho qua | Cho qua tool ghi PR | Chặn | Thoát 1 |

`XT_GUARD_POLICY=Strict` hay `strcit` cũng bị coi như không đặt, tức nghiêng về phía lỏng.

## Quyết định

1. **Không xét được thì chặn, ở mọi chính sách.** Một tệp mới `.claude/hooks/fence.sh`, bash thuần, quyết định khi `python3`,
   `_lib.sh` hay `guard.py` không dùng được, hoặc khi guard ném lỗi lúc xét. Mức `strict` trước đây hỏi người; nay cũng chặn, vì có
   lệnh mà guard lành chặn thẳng ở `strict` và bash thuần không biết đó là lệnh nào.
2. **Chỉ hai nhóm còn chạy**, và chỉ khi lệnh khớp trọn một dạng đã khai, không nháy, biến, ngoặc hay dấu nối lệnh:
   - đọc: `git status|diff|log|show|rev-parse`, `git branch --show-current`, `ls`, `pwd`, `command -v` với `python3`, `git`, `bash`, `python3 --version`;
   - khôi phục: `git checkout -- <các tệp hook>`, `git restore <các tệp hook>`, `python3 …/scripts/install.py`, sửa tệp hook của khung bằng Edit
     hoặc Write, tắt auto-merge. Hai việc cuối ở mức `strict` thì hỏi người, như guard lành.

   Lệnh gửi qua tool MCP chỉ được xét như trên khi `command` là tham số duy nhất và payload chỉ có một khoá `tool_input`: đối số lồng
   giả được cả một lời gọi vô hại.

   `cat` không có trong danh sách, kể cả với tệp hook: bash thuần không biết đường nào là bí mật sau symlink hay thư mục làm việc. Agent dùng tool
   Read hoặc Grep, hai tool này không đi qua hook.
3. **Luôn có lời báo tới được agent**: lý do chặn, hoặc `additionalContext` khi cho qua. Lời báo nêu chỗ hỏng và cách sửa;
   không chắc tệp nào trong hai tệp hỏng thì nêu cả hai. `install.py` chỉ chép lại tệp vắng, nên tệp hỏng phải thêm `--force-harness`.
   `session-start.sh` báo ngay đầu phiên khi thiếu `python3`.
4. **`python3` hỏng đúng lúc in quyết định** thì hook thoát 2 thay vì thoát 0 với stdout rỗng.
5. **Giá trị lạ của biến chính sách** theo mức chặt nhất của chính biến đó: `XT_GUARD_POLICY` thành `strict`, `XT_GUARD_PHASE` thành `harden`.
   Lời báo nêu tên biến và giá trị nhận. `default` là cách viết rõ của mức mặc định. `xt.py guard-check` và `xt_adapter.py` đọc như hook
   (cùng hàm `settle_policy`). Guard ném lỗi lúc xét thì `guard-check` chặn mọi lệnh.
6. **Tệp nạp cạnh guard** (`mcp_local.py`, `pwsh_plain.py`) hỏng thì vẫn chặt hơn như ADR-0184, nay lời báo nêu tên tệp.
   Guard nạp `pwsh_plain.py` ở mọi lệnh PowerShell, kể cả lệnh không có biến, và báo qua trường `pwsh_lost`, nên lời gọi được qua cũng
   kèm lời báo. Tệp cụt mà vẫn nạp được thì trả `None`; guard dùng lệnh nguyên văn thay vì xét chữ `None`.
7. **Host khác Claude Code:** `xt_adapter.py` chặn khi settings của dự án gọi hook guard mà `guard.py` không có, và khi guard ném lỗi, trừ
   lệnh Bash chỉ đọc và khôi phục như điểm 2 (lần sửa tệp thì vẫn chặn). Guard tự thoát (`SystemExit`) cũng là lỗi.
   Guard không nạp được thì chỉ còn lệnh khôi phục chạy.
8. **Không đọc được payload cũng là không xét được.** Python trước 3.15 trên Windows đọc stdin theo bảng mã ANSI, nên một chữ như `ề`
   trong lệnh từng làm guard bỏ qua cả lời gọi. Nay `_lib.sh` chạy Python với `-X utf8`, guard và adapter đọc UTF-8. Payload vẫn không đọc
   được (JSON lồng quá sâu, bị cắt) mà có khoá `tool…` thì chuyển cho `fence.sh`; stdin rác vẫn bỏ qua (`LOOP-HARNESS-018`).
9. **Hook nhận ra `_lib.sh` cụt hoặc cũ hơn mình** bằng một số ở dòng cuối (`XG_LIB`). Bộ cài giữ `_lib.sh` mà dự án đã sửa, nên hook mới
   gặp thư viện cũ là chuyện sẽ xảy ra khi nâng bản. Đổi hàm mà hook guard dùng thì tăng số này.
10. **Guard báo lỗi bằng cờ `failed`**, không dò chữ trong lý do: lý do trích lệnh của agent, mà lệnh có thể chứa đúng chữ đó.
11. **Công cụ kiểm nói như hook.** `doctor` và `harness-check` thử lệnh mẫu xong thì gọi hook thật bằng một lệnh vô hại, chép lại lời báo hỏng
    nếu có. `autonomy-bench` chặn khi luật ném lỗi, trừ các lệnh mà `xt_adapter.py` còn cho chạy.

## Phương án đã loại

- **Bản đầu chỉ cảnh báo, bản sau mới chặn:** đúng nếp siết cổng của khung, nhưng để nguyên lỗ hổng ở máy mà không ai biết là đang
  không có guard.
- **Danh sách lệnh nguy hiểm bằng bash:** mỗi cách viết lạ là một lỗ, và phải giữ song song với luật của `guard.py`.
- **Giữ câu hỏi ở mức `strict`:** người duyệt một câu hỏi không có lý do của guard, trong khi guard lành đã chặn thẳng.
- **Đặt phần này trong `_lib.sh`:** hỏng `_lib.sh` thì mất luôn đường khôi phục, và hook lành phải đọc thêm chữ ở mỗi lời gọi.

## Hệ quả

- **Máy không có `python3` thì agent gần như không làm được gì ngoài đọc.** Trước đây nó chạy mà không có guard. Cài CPython 3.13
  trở lên là việc của người dùng.
- Hook lành không khởi động thêm tiến trình nào; trung vị 15 lần trên máy dev: Bash 558 ms trước, 548 ms sau; Write 575 ms
  và 562 ms. Ngoại lệ: lệnh PowerShell không có biến tốn thêm khoảng 6 ms để nạp `pwsh_plain.py`.
- `gh pr view`, `echo` và lệnh test bị chặn khi hàng rào hỏng, kể cả khi vô hại.

**Giới hạn:** `guard.py` bị treo thì hook chờ tới hạn giờ của nó rồi mới chặn, kể cả lệnh khôi phục.
Cả `_lib.sh` lẫn `fence.sh` cùng mất thì mọi lời gọi bị chặn và người phải khôi phục. Host khác gọi thẳng
`python3 … xt_adapter.py`, nên máy không có `python3` thì kết quả theo cách host xử lý hook lỗi; phần lớn cho qua. Tool đọc tệp không đi qua hook.
Tệp guard bị sửa thành bản chạy được mà không chặn gì thì hook không nhận ra; `doctor` thử guard bằng lệnh mẫu (`LOOP-HARNESS-025`).

**Kiểm:** `python3 -m unittest tests.test_hook_failure_modes`: 16 cách hỏng × mọi lời gọi trong bảng × 2 chính sách, so với quyết định của
hook lành.

**Đường lùi:** revert commit; `fence.sh` không còn ai nạp.
