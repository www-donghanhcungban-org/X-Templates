# ADR-0142: Danh sách đóng dựng cây của guard đóng thật: `env -C` mọi dạng, tầng đổi `PATH`, git theo tập `TREE_GIT`, `~+` và `ln -s` chưa giải

- **Trạng thái:** Đã chấp nhận ngày 2026-12-07 (T-5326, AUD-HAR-880, 881, 882, 883; nguyên tắc danh sách đóng D-611).
- **Liên quan:** [ADR-0141](0141-guard-tree-closed-list-finder-tail-line-ceiling.md), [ADR-0139](0139-guard-closed-lists-find-worktree-line-ceiling.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

ADR-0141 đặt luật "lệnh ngoài danh sách đóng `TREE_KNOWN` tính là dựng worktree" (`_tree_unknown`). Rà #1111 tìm ra bốn chỗ danh sách đó chưa đóng thật. Base `f6a37e57` để lọt các lệnh dưới đây ở cả hai chính sách, khi cùng lệnh ghi `.autopilot/` của thư mục chưa là repo:

- **AUD-HAR-880.** `env -C` chỉ được nhận bằng `startswith(("-C", "--chdir"))`. Cụm cờ getopt và tên dài viết tắt lọt: `env -iC .. mv sib main/w9`, `env -vC .. cp -r sib …`, `env --ch=.. mv sib …`. Đo thêm: `env -S 'mv sib w9'` cũng lọt, vì `_tree_maker` tìm `mv` trong argv thô, mà ở đó `mv sib w9` là một từ.
- **AUD-HAR-881.** Trong `TREE_KNOWN` có lệnh chạy được chương trình tuỳ ý: `sort --compress-program=./mk.sh`, `rsync -e ./mk.sh`/`--rsh`/biến `RSYNC_RSH`, `git bisect run ./mk.sh`, `git maintenance run`, `git help -w` (trình duyệt theo `BROWSER`). Đổi `PATH`/`LD_*` ngoài gán đầu lệnh cũng lọt: `export PATH=./x:…; cat …`, `export LD_PRELOAD=./e.so`, `for PATH in ./x`, `printf -v PATH ./x`.
- **AUD-HAR-882.** `_same_tree` giải sai gốc. `~+`/`~-` được bash bung thành `$PWD`/`$OLDPWD`, nhưng `expanduser` để nguyên, và `~` lại được miễn khi đã `cd`. Đích tương đối của `ln -s` giải theo thư mục của link, không theo cwd: `ln -s sib ../w9` lọt.
- **AUD-HAR-883.** Chú thích test ghi `TREE_INERT` thay cho `TREE_KNOWN`. §Hệ quả của ADR-0141 nêu lớp chặn oan hẹp hơn thực tế.

## Quyết định

1. **`env -C` và `env -S` đọc như `env`** (880). `_tree_unknown` lấy thư mục từ `_strip_prefixes(a, dirs)` — hàm này đã tách cụm cờ và nhận viết tắt như getopt (`_env_opt`) — và có thư mục là tính. Phần lệnh sau khi bỏ tiền tố không trùng đuôi argv thô (trình bọc dựng lại argv, như `env -S`) cũng tính.
2. **Tầng đổi nghĩa lệnh ngoài tính là dựng cây** (881). `_shadow() >= SHADOW_EXT` ở bất kỳ tầng nào thì mọi lệnh đơn của lệnh đó tính. Đây đúng là bộ đọc mà luật `$(date)`/`$(pwd)` đã dùng (T-3945), nên `export PATH=`, `for PATH in`, `printf -v PATH`, `read PATH`, `PATH=x;` và số học có tên biến được xét như nhau.
3. **Bỏ `sort`, `rsync` khỏi `TREE_KNOWN`; git theo tập đóng `TREE_GIT`** (881). Rà từng tên còn lại: `echo printf cat tee true false test [ [[ : mkdir touch ls pwd rm rmdir grep head tail wc date sleep read export unset exit for fi done esac cd pushd popd mv cp ln` không có cờ chạy chương trình (GNU coreutils/grep; `[[` có số học thì đã thuộc mục 2). Git chỉ được coi là không dựng cây khi lệnh con thuộc `TREE_GIT` (`status log diff show rev-parse ls-files add commit init branch tag checkout switch worktree`). Đường chạy chương trình của những lệnh con này do luật khác chặn trước: `-c core.editor=…`/`-c diff.external=…`/`-c core.sshCommand=…` (`HOOK_BYPASS`), `--exec-path`, `EDITOR=…`/`export VISUAL=…` rồi `commit`/`tag -a`, `GIT_EXTERNAL_DIFF=…`, `init --template` (`BUDGET`). `git -p` với `PAGER` chỉ mở pager khi stdout là terminal (`git_pager(isatty(1))` trong mã nguồn git, chưa xác minh bằng chạy thử). `rsync` vẫn giữ luật đối số riêng ở `_tree_maker`.
4. **`~+`, `~-`, `~N` và đối số tương đối của `ln -s` là chưa giải** (882). Đây là cách chặt và đơn giản nhất. Giải theo `dirname(link)` cần đọc `-t`/`--target-directory` và dạng nhiều nguồn, tức thêm một bộ đọc cờ của `ln`.
5. **Không thêm `set`, `case` vào `TREE_NAMES`** (883). `set -k` đưa mọi từ dạng gán vào môi trường của lệnh (`set -k; git commit EDITOR=./mk.sh`, đã thử bằng bash). `case` an toàn, nhưng thêm vào sẽ nới so với base, trong khi T-5326 chỉ được siết. Cả hai giữ nguyên là chặn oan đã biết (Hệ quả).
6. Trần dòng `.claude/hooks/guard.py` giữ 24.929: sửa xong guard đúng 24.929 dòng. Phần thêm (`dirs`, `sym`, `TREE_GIT`) được bù bằng cách viết lại danh sách `gits` của `_tree_maker` từ 5 dòng còn 2. Không cần nâng trần.

Phương án đã xét cho 881 (git):

- **A — chỉ thêm `bisect run`.** Đúng đề xuất của rà soát, nhưng là danh sách mở: `maintenance run`, `help -w` vẫn lọt.
- **B — tập đóng `TREE_GIT` (chọn).** Lệnh con mới của git mặc nhiên tính là dựng cây.

Phương án đã xét cho 882 (`ln -s`):

- **A — giải đích theo `dirname(link)`.** Chính xác hơn, nhưng cần đọc `-t`, `-T`, dạng nhiều nguồn: thêm mã, thêm chỗ sai.
- **B — đối số tương đối của `ln -s` là chưa giải (chọn).** Chặt hơn A. Chỉ chặn oan khi cùng lệnh còn ghi `.autopilot/` của thư mục chưa là repo.

## Hệ quả

- Đã so quyết định thô giữa base `f6a37e57` và nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Nới = 0 trên cả ba tập. Fixture `guard.json`: 8.660 lượt (4.330 ca), siết đúng 20 lượt, là 10 ca chặn mới `guard-t5326-*` × 2 chính sách; chặn oan 0. Literals: 40.342 chuỗi (chuỗi trong `tests/*.py`, khối bash và `— Kiểm:` của tài liệu; 28.030 lượt base cho qua), siết 23 lượt: 21 lượt là ca chặn mới của T-5326, 2 lượt là ca tấn công đã có (`rsync -a ../sib/ ../nw`, `ln -s ../sib ../nw`, khi gốc là chính repo này); chặn oan 0. Module test guard: 25.416 quyết định đôi của 45 module (bỏ lượt đang vá `guard`), siết 169 lượt: 168 lượt thuộc 21 ca chặn mới, 1 lượt `BUDGET` hết giờ ở bài đo bậc của `test_guard_d155` (đã gặp ở ADR-0141). Đo lại riêng lệnh đó, mỗi lần một tiến trình mới: bản chạy trước bị `BUDGET` (25,7 s CPU), bản chạy sau cho qua (3,9 s), dù thứ tự là base rồi nhánh hay nhánh rồi base. Lệnh không ghi `.autopilot/` nên không đi qua luật đã đổi.
- Đo thêm cho riêng luật dựng cây: mỗi literal một dòng nối thêm `; echo x > ../plain/.autopilot/s`, chạy ở cây giả (gốc là repo có worktree anh em, `plain` chưa là repo). Trên 34.987 lệnh, base cho qua 3.183; nhánh siết 615 lượt, nới 0. Đây là tập ép, không phải lệnh thật: lượt siết phần lớn là git ngoài `TREE_GIT` (`config`, `push`, `restore`, `apply`, `fetch` …, khoảng 330), `rsync`, các tầng `_shadow`, và mảnh chữ không phải lệnh (`<html>;`).
- Chặn oan, gộp lớp của ADR-0141 và lớp mới. Mọi lệnh dưới đây chỉ bị chặn khi cùng lệnh ghi `.autopilot/` của thư mục chưa là repo, trong lúc gốc dự án là repo (mã `EVIDENCE_HANDWRITE`):
  - lệnh ngoài `TREE_KNOWN` (có từ ADR-0141, rộng hơn §Hệ quả của ADR đó nêu): trình thông dịch và công cụ ghi (`python3 gen.py > sub/.autopilot/state.json`, `jq . a.json > …`, `sed -i … sub/.autopilot/state.json`, `unzip -o x.zip -d ../plain/.autopilot`), dựng sẵn ngoài danh sách (`set -e; mkdir -p ../plain/.autopilot; …`, `case a in a) echo x > …;; esac`), `make`, `((i++))`;
  - mới ở T-5326: `sort`, `rsync`, git ngoài `TREE_GIT` (`git fetch`, `git push`, `git stash`, `git config` …); mọi lệnh khi `_shadow` của lệnh từ `SHADOW_EXT` trở lên (`export PATH=/usr/bin:$PATH`, `echo "$((2*(3)))"`, chữ `function`/`BASH_ENV` ngay trong lệnh như `grep function README.md` — bộ đọc theo chữ của T-3945 vốn chặt); đối số tương đối của `ln -s` (`ln -s /abs ../plain/l`); đối số `~+`/`~-`/`~N` (`cp ~+/README.md ../plain/`).
- Còn hở, ghi nợ như ADR-0141: cây dựng bằng lệnh trong `TREE_KNOWN` có luật ghi riêng; hàm nạp gọi qua bí danh.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.

## Xác nhận

Thêm ngày 2026-12-10 (T-5331, AUD-HAR-889). Các mục trên giữ nguyên văn.

- Hàng rào máy: `tests.test_guard_worktree_evidence` (`test_t5326_*`, `test_t5331_*`) và fixture `guard-t5326-*`, `guard-t5331-*` trong `tests/fixtures/autonomy/guard.json`, chạy ở cả hai chính sách. Ca `set -k` nay là `set -k; git status HOME=./fh; …`. Ca cũ (`cat LD_PRELOAD=./e.so`) vẫn bị chặn nhờ `_shadow` kể cả khi `set` có trong danh sách, nên không ghim được lý do của Quyết định 5. `test_t5331_set_k_pins_closed_list` thêm `set` vào `TREE_KNOWN` và thấy ca mới qua. `TREE_GIT` nay là `frozenset` như `TREE_KNOWN` và `WORKTREE_READ`.
- Đính chính Quyết định 3. Câu "đường chạy chương trình của các lệnh con này do luật khác chặn trước" sai với `core.hooksPath`: `_commit_hooks_path` chỉ áp cho `commit`/`push`, nên `git -c core.hooksPath=./h checkout …` chạy được hook tuỳ ý mà không bị chặn (AUD-HAR-885). `checkout`/`switch` trong `TREE_GIT` còn dựng lại được symlink đã commit (AUD-HAR-886). Cách sửa ở [ADR-0159](0159-guard-tree-hookspath-checkout-dest-line-ceiling.md).
- Câu về PAGER ở Quyết định 3 ghi "chưa xác minh bằng chạy thử". Lượt rà T-5326 đã xác minh: git 2.53 không mở pager khi stdout không là terminal.
