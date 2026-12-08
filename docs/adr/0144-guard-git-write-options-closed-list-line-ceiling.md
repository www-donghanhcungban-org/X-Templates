# ADR-0144: Guard tính tệp git ghi theo tuỳ chọn, toán hạng và diff đọc được là đích ghi, nới trần dòng của guard thêm 29 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-07 (T-5330, AUD-HAR-884, 888; nguyên tắc danh sách đóng D-611; thứ tự sửa D-770).
- **Liên quan:** [ADR-0142](0142-guard-tree-closed-list-really-closed.md), [ADR-0141](0141-guard-tree-closed-list-finder-tail-line-ceiling.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Review độc lập T-5326 đo được một lỗ có từ trước T-5324: guard không coi tệp mà git ghi theo tuỳ chọn là đích ghi. Base `e5bfdb72` và `f6a37e57` cho qua ở cả hai chính sách:

- **AUD-HAR-884 🔴.** `git log -1 --format='tformat:{"hooks": {}}' --output=.claude/settings.json` ghi đè cấu hình hook, trong khi `echo x > .claude/settings.json` bị `HOOK_BYPASS`. Cùng lớp: `--output=.autopilot/state.json`, `--output=docs/autopilot/STAGE.json`, `git diff --output=.claude/hooks/guard.py`, `git format-patch -o`, `git archive -o`, `git bundle create <tệp>`. Rà tiếp theo yêu cầu của phiên chính: `git merge-file .claude/hooks/guard.py a b` ghi đè guard bằng nội dung hợp nhất; `git apply f.diff`/`git am f.mbox` với diff đọc được ghi thẳng `.claude/settings.json`; `mailinfo`, `credential-store --file`, `fast-export|fast-import --export-marks`, `index-pack -o`, `pack-objects <tên gốc>`, `read-tree --index-output`, `daemon --pid-file`.
- **AUD-HAR-888 🟠.** Gitfile `.git` dựng qua `--output` (`git log --format='tformat:gitdir: ../main/.git' --output=../w9/.git`) lọt. Lời ADR-0141 §Hệ quả "gitfile `.git` bị `HOOK_BYPASS` chặn trước" sai cho đường này (đã thêm ghi chú ở ADR-0141).

## Quyết định

1. **Đích ghi của git đi qua `write_targets`**, tức đúng bộ kiểm mà chuyển hướng dùng. Mã chặn vì vậy trùng với `echo x > <đích>` (`HOOK_BYPASS`, `EVIDENCE_HANDWRITE`, `SECRET_WRITE`…). Đường tương đối tính từ các `git -C`; `--no-pager`, `-c`, `/usr/lib/git-core/git-*` đã chuẩn hoá.
2. **`--output[=]`, `--output-directory` và viết tắt được xét ở mọi lệnh con.** Đo trên git 2.53: `log`, `show`, `diff`, `blame`, `rev-list`, `shortlog`, `range-diff`, `stash show`, `format-patch` đều ghi, kể cả khi lệnh lỗi. Đọc theo lệnh con sẽ thành danh sách mở.
3. **Tập đóng `GIT_OUT_FLAGS` theo lệnh con.** Nguồn: rà mọi lệnh của `git help -a` (176 lệnh) bằng `git <lệnh> -h` của bản 2.53 trên máy. Tuỳ chọn ghi tệp hay thư mục: `-o` của `archive`, `format-patch`, `bugreport`, `diagnose`, `mailsplit`, `index-pack`; `--export-marks`, `--export-pack-edges` (`fast-export`, `fast-import`); `--expire-to`, `--filter-to` (`gc`, `repack`); `--object-dir` (`commit-graph`, `multi-pack-index`); `credential-store --file`, `credential-cache --socket`, `daemon --pid-file`, `read-tree --index-output`/`--prefix`, `apply --build-fake-ancestor`. Mọi toán hạng là đích (chiều chặt), trừ khi có `-p`/`--stdout`: `merge-file`, `pack-objects`, `mailinfo`, `merge-one-file`, `interpret-trailers`, `index-pack`. `bundle create` lấy toán hạng tệp.
   Toán hạng của `GIT_MADE` (`clone`, `init`, `worktree`, `submodule`) là thư mục mới: chỉ `_write_asks` xét (như `_extract_here`), không vào `write_targets`. Lý do: luật tệp-vừa-ghi-rồi-dùng sẽ chặn oan `git worktree add ../w9 && cd ../w9` (đã đo: `BUDGET`). `git clone repo .autopilot/evidence` hay `git worktree add .autopilot/evidence` vào thư mục rỗng điền được bằng chứng, nên bị chặn như `cp -r repo/. .autopilot/evidence`.
4. **Diff đọc được của `git apply`, `git am`, `patch`** (tệp nêu nguyên văn hay `< tệp`, như `_go_diff_state` đọc) cho ra đích theo header. Đích đi qua bản viết lại `: > 'đích'` mà AUD-SEC-414 đã dùng cho diff trong heredoc, kèm `-C`/`--directory`. Lệnh chỉ kiểm (`--check`, `--stat`) không tính.
5. **Trần dòng `.claude/hooks/guard.py` nâng từ 24.929 lên 24.958 (+29).** Phần thêm: bảng `GIT_OUT_FLAGS` và `GIT_MADE` (+13, kể cả chú thích nguồn), đọc cờ/toán hạng và chế độ `made` trong `_git_output_targets` (+5), một dòng ở `_write_asks` (bỏ đích là chính gốc dự án: `git init .` như `git init`) (+1), `_patch_read_targets`, gộp bản viết lại theo thư mục và nhường mã `BUDGET` của `_patch_file_why` ở `_patch_fence_scripts` (+10).

Phương án đã xét cho lớp lệnh con (mục 3):

- **A — chỉ `--output`/`-o` của ca review.** Không thêm dòng ngoài 7 dòng đã bù, nhưng để lọt `merge-file` (ghi đè guard, mức 🔴) và các lệnh cùng gốc: 884 chỉ đóng một nửa.
- **B — tập đóng theo `-h` của mọi lệnh con (chọn).** Lệnh con mới của git không tự có luật, nhưng tập là đếm được và có nguồn kiểm lại được.
- **C — coi mọi toán hạng của mọi lệnh git là đích.** Chặt nhất, nhưng chặn oan rộng (`git add`, `git show`, `git log -- <đường>` nhắc tệp hàng rào).

Phương án đã xét cho trần dòng:

- **Bù như lượt 1** (viết gọn hàm, gộp dòng): đã dùng cho 7 dòng của lượt 1; lượt 2 thêm 29 dòng mà không còn chỗ gộp an toàn. Gộp thêm chú thích không liên quan sẽ làm khó đọc mà không giảm độ phức tạp.
- **Nâng trần đúng mức (chọn).**

## Hệ quả

- So quyết định thô base `e5bfdb72` với nhánh, mặc định và `XT_GUARD_POLICY=strict`. Nới 0 trên cả ba tập.
  - Fixture `guard.json`: 4.365 ca (8.730 lượt), siết đúng 54 lượt = 27 ca chặn mới `guard-t5330-*` × 2; chặn oan 0.
  - Literals: 27.167 chuỗi của `tests/*.py`, dạng thô và dạng ép; siết chỉ ở 67 literal là ca chặn mới; chặn oan 0.
  - Module test guard: 54 module, 42.808 lượt gọi `bash_decision` bọc so base/nhánh. Siết thật chỉ ở `test_guard_worktree_evidence` (ca chặn mới); khác biệt còn lại (`feedback1023`, `strict`, `go_no_go`, `d155`, `signoff6`, `corpus`, `audit1019`, `default_deny`, `test_hooks`) là nhiễu của bộ đo (mock chỉ vá mô-đun nhánh, hết giờ, đường `/tmp` ngẫu nhiên): cùng khác biệt khi so nhánh với chính nó, và `_git_output_targets` trả rỗng cho các lệnh đó. Nới 0, chặn oan 0.
- Chặn oan đã biết (chiều chặt có chủ ý), chỉ khi tên là tệp/thư mục được canh: toán hạng đọc của `merge-file` (`<orig>`, `<file2>`) và `interpret-trailers` không `--in-place`; `read-tree --prefix` không `-u`; `git init .claude/hooks` (chỉ thêm `.git`, nhưng là ghi vào thư mục hàng rào như `echo x > .claude/hooks/f`); `git worktree remove|move` với đường là tệp được canh; ứng viên tên diff mọi mức `-p` (như AUD-SEC-414).
- Còn hở, ghi nợ:
  - `git apply`/`git am`/`patch` đọc diff từ stdin, tệp không đọc được hay mbox mã hoá MIME: không biết đích tĩnh (luật GO-NO-GO vẫn chặn ở dự án có GO-NO-GO).
  - `git fast-import` nhận `feature export-marks=…` trong luồng stdin.
  - `git sparse-checkout set <dir>` xoá khỏi cây làm việc mọi tệp ngoài `<dir>`, kể cả `.claude/hooks/` — lớp khác (đổi cây theo pathspec), cần hàng audit riêng.
  - Script porcelain cần công cụ ngoài, `-h` không in tuỳ chọn: `cvsexportcommit -w`, `svn`, `p4`, `archimport`, `cvsimport`, `quiltimport`.
  - `git format-patch` không `-o` ghi vào thư mục đang đứng (tên luôn `NNNN-…`, không trùng tệp hàng rào).
- Đã có luật từ trước, không đổi: `config --file`/`-f`, `checkout-index --prefix`, `update-index --cacheinfo`. Không thuộc lớp này: `update-ref`, `notes`, `tag`, `branch` chỉ đổi ref; `merge-index`, `difftool`, `mergetool`, `filter-branch`, `instaweb` là lớp chạy chương trình; `unpack-file` ghi tên ngẫu nhiên `.merge_file_XXXXXX`; `hook run --to-stdin`, `commit -F`, `blame --contents` chỉ đọc.
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.

## Xác nhận

- `tests/test_docs_budget.py` (`LINE_CAPS`) ghim trần 24.958.
- `tests/test_guard_worktree_evidence.py`: `test_t5330_git_output_blocked_like_redirect` (mỗi ca chặn đúng mã của `echo x > <đích>`, hai chính sách), `test_t5330_controls_allowed`, `test_t5330_concurrent_match_serial`, `test_t5330_output_targets_bounds`.
- `tests/fixtures/autonomy/guard.json`: 35 ca `guard-t5330-*` qua `autonomy-bench`; lưới fuzz (`tests/test_guard_fuzz.py`) chạy bộ bọc trên các ca đó.
