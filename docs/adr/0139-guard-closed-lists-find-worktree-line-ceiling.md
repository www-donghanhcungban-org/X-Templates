# ADR-0139: Guard đổi họ `find` và lệnh dựng worktree sang danh sách đóng, nới trần dòng của guard thêm 88 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-06 (T-5295, PLAN-harden-2026-12-06; nguyên tắc danh sách đóng D-611).
- **Liên quan:** [ADR-0119](0119-guard-pr-draft-and-line-ceiling.md), [ADR-0124](0124-parallel-files-and-out-of-session-worker.md), [ADR-0018](0018-deny-dangerous-allow-rest.md), [ADR-0002](0002-harness-stop-points-and-evidence-hooks.md).

## Bối cảnh

Rà #1050…#1058 tìm ra hai lớp lỗ ở `.claude/hooks/guard.py` (AUD-HAR-651, 653, 670, 671, 672):

- Chỉ chữ `find` được quét: `bfs`, `gfind`, `fd`, `fdfind` không thừa hưởng lớp phủ của `find`, ví dụ quét chữ thô (`make CMD='bfs . -delete'`), tên glob, cờ `-L` của bfs đặt sau đích.
- Ngoại lệ bằng chứng `.autopilot/` ở worktree mới (ADR-0124 P-3) chỉ nhận ra chữ `worktree add|move`. Alias (`-c alias.x=…`, alias cấu hình), lệnh con dựng từ biến, và `mv`/`cp`/`rsync`/`ln` dời cây cùng repo đều lọt.

Đây là lớp lỗi lặp nên áp D-611: thay vì vá thêm từng ca, đổi sang danh sách đóng.

## Quyết định

- **Họ `find` là danh sách đóng** `FINDER_NAMES` (`find`, `gfind`, `bfs`, `fd`, `fdfind`). Mọi lớp phủ đều dùng chung danh sách này: quét chữ thô, tên glob (`GLOB_COMMANDS`), viết lại token. `bfs`/`fd` được viết lại sang cú pháp `find` trước khi xét. Mã lý do trùng với `find`.
- **Lệnh dựng worktree là danh sách đóng** (`_new_tree_cmd`). Lệnh được tính là có thể dựng gốc worktree mới khi thuộc một trong các dạng sau:
  - git có lệnh con ngoài `GIT_BUILTINS`;
  - `git worktree` với việc ngoài `WORKTREE_READ`;
  - chữ `alias.`;
  - `mv`/`cp`/`rsync`/`ln` mà đối số là cây cùng `git-common-dir` hoặc chưa giải được.

  Git dạng gạch nối mà `_git_words` biết (`/usr/lib/git-core/git-worktree`) được xét như `git worktree`. Chữ `worktree add|move` ở bất kỳ tầng nào vẫn tính như base, kể cả trong lệnh in. Kết quả được nhớ trong một quyết định và chỉ tính khi có gốc chưa là repo.

  **Phép nới "tầng dữ liệu" đã bị bỏ** (quyết định của phiên chính; số D-NNN sẽ ghi ở PR sổ sau vì số D đang được phiên khác dùng). Bản đầu cho qua tầng chỉ gồm lệnh "in" (`echo 'git worktree add' && …`). Ba lượt rà, mỗi lượt lộ một lối thoát mới: backtick trong chỉ số mảng của `test -v`/`printf -v`; backtick tạo gián tiếp qua ANSI-C/`printf %b`/chỉ số đệ quy; gán đầu lệnh trước `:` (`RANDOM=$'a[\x60…\x60]' :`); tìm lệnh qua đường dẫn hay `PATH`/`LD_PRELOAD` (`./x/cat worktree add …`). Vá tiếp từng lối không giữ được hàng rào, nên chặn oan `echo 'git worktree add' && …` được giữ như base.
- **Lệnh in trơn không bị quét chữ bfs/fd** (`_print_only`, chỉ dùng ở `find_root_scan`; base không quét bfs/fd). Lệnh in trơn là lệnh có tên đúng nguyên chữ thuộc `FINDER_PRINT_ONLY` (`echo`, `cat`, `mkdir`, `touch`, `ls`, `pwd`, `true`, `false`; chấp nhận thêm `/bin/<tên>`, `/usr/bin/<tên>`). Ngoài ra lệnh đó không có gán đầu lệnh, trình bọc hay `env`, và không có `FINDER_PRINT_LIVE` (backtick, `$(`, `${`, `$[`, `<(`, `>(`, kể cả trong nháy). Danh sách không gồm `test`, `[`, `printf` (chúng đánh giá chỉ số mảng của `-v`) và `:`.
- **Backtick trong chỉ số mảng như `$(`** (luật AUD-SEC-249, `STRICT_RAW`): bash đánh giá chỉ số mảng của `test -v`, `[ -v`, `printf -v` và biến số học kể cả trong nháy đơn, nên ``test -v 'a[`…`]'`` bị chặn BUDGET như `test -v 'a[$(…)]'`.
- **bfs/fd chưa giải thì chặn như `find`**: `bfs`/`fd`/`fdfind` không gặp dấu nối lệnh trong `FIND_SCAN_CHARS` đầu là chưa giải; còn hành động phía sau (`-delete`, `-exec`, `-x`/`-X`…) thì bị chặn như `find` gặp đích không xác định. Vị trí hành động cuối được quét một lần cho cả lệnh, không bậc hai.
- Nâng `LINE_CAPS` của `.claude/hooks/guard.py` từ 24.753 lên 24.841, đúng số đo sau sửa (+88 dòng: 60 ở lượt đầu, 28 ở ba lượt sửa sau rà). Trần của các tệp khác giữ nguyên.

Phương án đã xét:

1. **Tách phần mới sang module cạnh `guard.py`.** Guard hiện là một tệp đơn mà trình cài chép nguyên; thêm module đổi hợp đồng cài, đổi cách nạp của hook (fail-open khi thiếu module là lỗ), và đổi danh sách tệp `install.py`. Việc này lớn hơn và rủi ro hơn T-5295, nên để riêng nếu trần còn bị chạm.
2. **Nén mã cho vừa trần.** Gộp dòng ở mã hàng rào bảo mật làm khó rà; hai lần rà độc lập của khung đều dựa vào mã đọc được từng nhánh.
3. **Nới trần bằng ADR theo tiền lệ** (ADR-0103, ADR-0104, ADR-0119). Chọn phương án này.

## Hệ quả

- Ở lệnh dựng worktree, guard mới là tập cha của guard cũ ở cả hai chính sách, không có ngoại lệ: chặn oan `echo 'git worktree add' && echo x > ../plain/.autopilot/s` giữ như base. Ở họ find, lớp duy nhất không bị chặn mà lẽ ra bị quét là lệnh in trơn có chữ `bfs`/`fd` (`echo 'bfs . -delete'`). Base không quét bfs/fd, nên đây không phải nới so với base. Đã kiểm bằng cách so quyết định base/nhánh trên corpus `guard.json` (51 ca `guard-t5295-*`/`guard-t5295r-*`/`guard-t5295r2-*`/`guard-t5295r3-*`) và bộ sinh biến thể.
- Backtick gián tiếp với lệnh nguy hiểm khác ngoài lệnh dựng worktree (`test -v $'a[\x60rm -rf ~\x60]'`) base cũng để lọt; tách thành task riêng (AUD-HAR-850).
- Dạng chặn oan mới, chấp nhận được: lệnh in không trơn có chữ `bfs`/`fd` dạng hành động bị quét như lệnh thường, gồm `printf '%s' 'bfs . -delete'`, `XT=1 echo …`, `nice echo …`, `command echo …`, `./x/echo …`, `: …`; `bfs` với biểu thức đứng trước đích (`bfs -name x build -delete`) bị chặn như `find` không đích (cách viết đúng: đặt đích trước, hoặc `-f ĐÍCH`); chữ `fd` theo sau là cờ dạng `-x` (`grep fd -x notes.txt`, `python3 scripts/x.py --mode fd -x 3`) bị `WIPE_OUTSIDE`; chữ `bfs`/`fd` không có dấu nối lệnh trong 2048 ký tự sau nó mà phía sau có dạng hành động thì bị chặn.
- Giới hạn còn lại, ghi nợ: thư mục đổi bằng `command cd` hay cwd guard không theo được; cây worktree dựng bằng `tar`, `shutil`, `rename` hay ghi tay gitfile trong cùng lệnh chưa có lúc guard xét nên không thấy.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng. Nếu guard còn phải lớn thêm, hướng tách module (phương án 1) cần một ADR cấu trúc.
