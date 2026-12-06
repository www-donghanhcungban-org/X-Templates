# ADR-0137: Guard đổi họ `find` và lệnh dựng worktree sang danh sách đóng, nới trần dòng của guard thêm 60 dòng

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

  Tầng lệnh chỉ gồm lệnh không chạy chữ (`TREE_INERT`: `echo`, `printf`, `cat`, `mkdir`…) thì không tính.
- Nâng `LINE_CAPS` của `.claude/hooks/guard.py` từ 24.753 lên 24.813, đúng số đo sau sửa. Trần của các tệp khác giữ nguyên.

Phương án đã xét:

1. **Tách phần mới sang module cạnh `guard.py`.** Guard hiện là một tệp đơn mà trình cài chép nguyên; thêm module đổi hợp đồng cài, đổi cách nạp của hook (fail-open khi thiếu module là lỗ), và đổi danh sách tệp `install.py`. Việc này lớn hơn và rủi ro hơn T-5295, nên để riêng nếu trần còn bị chạm.
2. **Nén mã cho vừa trần.** Gộp dòng ở mã hàng rào bảo mật làm khó rà; hai lần rà độc lập của khung đều dựa vào mã đọc được từng nhánh.
3. **Nới trần bằng ADR theo tiền lệ** (ADR-0103, ADR-0104, ADR-0119). Chọn phương án này.

## Hệ quả

- Guard mới là tập cha của guard cũ ở cả hai chính sách, trừ đúng một ca chặn oan được gỡ: tầng lệnh chỉ in chữ (`echo 'git worktree add' && echo x > ../plain/.autopilot/s`) không còn bị coi là tạo worktree. Đã kiểm bằng cách so quyết định base/nhánh trên corpus `guard.json` (thêm 21 ca `guard-t5295-*`) và bộ sinh biến thể.
- Dạng chặn oan mới, chấp nhận được: `bfs` với biểu thức đứng trước đích (`bfs -name x build -delete`) bị chặn như `find` không đích. Cách viết đúng là đặt đích trước, hoặc `-f ĐÍCH`.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng. Nếu guard còn phải lớn thêm, hướng tách module (phương án 1) cần một ADR cấu trúc.
