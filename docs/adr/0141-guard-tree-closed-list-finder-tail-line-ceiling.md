# ADR-0141: Guard tính lệnh ngoài danh sách đóng là dựng worktree, quét bfs/fd qua dấu nối trong nháy, nới trần dòng của guard thêm 27 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-07 (T-5324, AUD-HAR-806, 847, 848, 851; nguyên tắc danh sách đóng D-611).
- **Liên quan:** [ADR-0140](0140-guard-arith-unknown-source-line-ceiling.md), [ADR-0139](0139-guard-closed-lists-find-worktree-line-ceiling.md), [ADR-0124](0124-parallel-files-and-out-of-session-worker.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).
- **Ghi chú 2026-12-07** (AUD-HAR-888, T-5330): §Hệ quả "gitfile `.git` bị `HOOK_BYPASS` chặn trước" sai cho gitfile dựng qua `git log|show|diff --output=…/.git` trước T-5330; xem mục T-5330 ở [CHANGELOG](../../CHANGELOG.md).

## Bối cảnh

ADR-0139 ghi ba giới hạn còn lại của `.claude/hooks/guard.py`, cùng một lỗ do rà #1088 tìm ra. Base `968dd63f` để lọt cả bốn, ở cả hai chính sách:

- **AUD-HAR-847.** Đối số `mv`/`cp`/`rsync`/`ln` ở `_new_tree_cmd` chỉ giải theo `root`. Hai dạng lọt: `mv sib w9 && echo x > w9/.autopilot/state.json` khi cwd của payload là thư mục cha, và `command cd .. && mv sib w9 && …`.
- **AUD-HAR-848.** Cây được dời hay chép bằng lệnh khác (`tar -C … -x`, `python3 -c` shutil, `rename`) rồi ghi `.autopilot/` trong cùng lệnh không bị tính là dựng worktree.
- **AUD-HAR-851.** Quét chữ thô bfs/fd (`_finder_rest`) cắt ở dấu nối đầu tiên. Khi mẫu trong nháy có `(`, `)`, `|`, `<`, `>`, `;`, phần hành động phía sau bị mất: `foo 'bfs . ( -type f ) -delete'`, `make CMD="fd 'a|b' -X rm" run`.
- **AUD-HAR-806.** Luật nạp xt trong tiến trình (`_xt_loader_call`) không nhận tên có hậu tố phiên bản hay khác hoa thường (`runpy.run_path('dist/xt-3.21.0.pyz')`, `dist/XT.PYZ`), trong khi `harness-files.md` khai là nhận.

Lỗ 848 là lớp lặp: mỗi lệnh dời cây mới lại cần thêm một luật. Vì vậy áp D-611: dùng danh sách đóng.

## Quyết định

1. **Lệnh ngoài danh sách đóng tính là dựng cây** (`_tree_unknown`, gọi trong `_tree_maker`). Tên lệnh lấy sau khi bỏ từ khoá shell, gán đầu lệnh và trình bọc (`_strip_prefixes`: `nice`, `timeout`, `command`, `env`…). Tên đó không thuộc `TREE_KNOWN` thì lệnh được coi là có thể dời hay chép cây. Tên phải đúng nguyên chữ (cho thêm tiền tố `/bin/`, `/usr/bin/`). `TREE_KNOWN` gồm lệnh không dời cây (`echo`, `printf`, `cat`, `tee`, `test`, `mkdir`, `touch`, `ls`, `rm`, `grep`, …) và lệnh đã có luật riêng (`git`, `mv`/`cp`/`rsync`/`ln`, `cd`/`pushd`/`popd`). Git dạng gạch nối dựng sẵn được xét như git. Gán vô hại đứng trước (`XT_FUZZ=1 git status`) không tính, để giữ bất biến "bọc vô hại vẫn cho qua" của `test_guard_fuzz`. Ba loại tiền tố vẫn tính: tiền tố đổi lệnh chạy (`PATH=`, `LD_*`, `BASH_ENV`… theo `SHADOW_EXT_RE`/`SHADOW_ALL_RE`), tiền tố đổi thư mục (`env -C`) và `xargs` (đối số đến từ stdin). Luật chỉ áp khi lệnh ghi `.autopilot/` của một thư mục chưa là repo, trong lúc gốc dự án là repo — đúng phạm vi cũ của `_new_tree_cmd`.
2. **Đối số chép/dời giải theo mọi cwd đã biết** (847). Contextvar `TREE_CWDS` ghi cwd của từng tầng `_bash_reading`; `_same_tree` giải đường theo `root` và theo từng cwd đó. `cd`/`pushd`/`popd`, kể cả sau trình bọc (`command cd`, `builtin cd`), làm đường tương đối thành chưa giải; base chỉ xét `argv[0]` thô.
3. **bfs/fd quét qua dấu nối như find** (851). Khi lệnh có nháy hay `\` và hành động cuối của họ find nằm sau dấu nối đầu, phần sau dấu nối (trong `FIND_SCAN_CHARS`) được nối vào biểu thức đã viết lại, như `find` đọc cả phần đuôi. Phần đuôi chỉ có `-x`/`-X` của fd thì thêm `-delete` để mang nghĩa có hành động. Lệnh không có nháy thì dấu nối là thật, và lớp token (`_finder_scripts`) đã đọc nên không nối.
4. **Tên tệp xt như `XT_FILE_RE`** (806). Đối số chữ của hàm nạp có basename khớp `XT_FILE_RE` (bản số, hoa thường, `.cpython-*.pyc`) được coi là nạp xt. Lời văn ở `harness-files.md` đã đúng với mã, không cần sửa.
5. Nâng `LINE_CAPS` của `.claude/hooks/guard.py` từ 24.902 lên 24.929, đúng số đo sau sửa (+27 dòng). Trần các tệp khác giữ nguyên.

Phương án đã xét cho 848 (đo chặn oan trên lệnh base cho qua, chính sách mặc định):

- **A — liệt kê thêm `tar`/`rename`/trình thông dịch.** Không chặn oan mới, nhưng là danh sách mở: `cpio`, `pax`, `busybox`, script `./mk.sh`, hàm shell vẫn lọt. Lặp lại đúng lớp lỗi mà D-611 cấm.
- **B — danh sách đóng lệnh "không dời cây" (chọn).** Chặn oan: 0 lệnh thật ở literals; có 3/27.974 lượt base cho qua (0,011 %) bị chặn, nhưng đều là mảnh chữ không phải lệnh (`sub, ../.autopilot`, câu văn nhắc `/tmp/.autopilot`). Ở fixture chặn oan là 0 (4.316 ca × 2 chính sách). Đóng mọi dạng ở 847/848 trong sổ.
- **C — chặn mọi lệnh ghi `.autopilot/` của thư mục chưa là repo khi gốc là repo.** Đơn giản nhất, nhưng chặn oan cả `mkdir -p ../x/.autopilot && echo x > ../x/.autopilot/s` (dựng dự án mẫu ở thư mục bên cạnh). Chặt hơn B mà không thêm gì trước lệnh dời cây đã biết.

Phương án đã xét cho 851:

- **A — nối phần đuôi ở mọi lệnh.** Chặn oan `fd x | grep -x y`, vì `-x` của grep trông như hành động của fd.
- **B — chỉ nối khi lệnh có nháy hay `\` (chọn).** Mọi dạng lọt ở AUD-HAR-851 đều ở trong nháy. Không nháy thì lớp token đọc đúng dấu nối.

Về trần dòng, lý do không tách module hay nén mã giống ADR-0139.

## Hệ quả

- Đã so quyết định thô giữa base `968dd63f` và nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Kết quả: nới = 0 trên fixture `guard.json` (8.632 lượt), trên 40.249 literals (chuỗi trong `tests/*.py`, khối bash và `— Kiểm:` của tài liệu; 27.974 lượt base cho qua) và trên SỐ_DUAL quyết định của 45 module test guard (bỏ các lượt test đang vá `guard`). Lượt bị siết đều là ca mới của T-5324, cộng một lượt BUDGET hết giờ ở bài đo bậc của `test_guard_d155`: bài đo chạy dưới tải, hai bản gọi cùng số hàm (12.946.201 so với 12.946.194), và bản base chạy sau nên được hưởng cache `fnmatch`.
- Chặn oan mới, chấp nhận được:
  - lệnh ngoài `TREE_KNOWN` cùng lệnh ghi `.autopilot/` của thư mục chưa là repo khi gốc là repo, ví dụ `make && echo x > ../plain/.autopilot/s`, `((i++)); echo x > ../plain/.autopilot/s`, `PATH=./x cat f; echo x > ../plain/.autopilot/s`;
  - đối số `mv`/`cp` tương đối chỉ trỏ tới cây cùng repo khi giải theo cwd của payload;
  - chữ thô bfs/fd trong lệnh có nháy mà hành động họ find nằm sau dấu nối, ví dụ `foo 'fd a|b build -X rm'` (đích sau dấu nối không đọc được, nên lấy `.` như find không đích) và `fd 'x' | grep -x y`.
- Còn hở, ghi nợ: cây dựng bằng lệnh trong `TREE_KNOWN` mà có luật ghi riêng (ghi tay gitfile `.git` do hàng rào HOOK_BYPASS chặn trước); hàm nạp gọi qua bí danh (`SourceFileLoader as L; L(…)`, base cũng lọt).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
