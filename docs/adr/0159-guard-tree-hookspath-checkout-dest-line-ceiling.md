# ADR-0159: Guard họ dựng cây tính `core.hooksPath` một lần, `checkout`/`switch` và ghi dưới đích mv/cp/ln; nới trần dòng của guard thêm 16 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-10 (T-5331, AUD-HAR-885, 886, 887, 889; nợ rà T-5326; nguyên tắc danh sách đóng D-611; thứ tự task D-770).
- **Liên quan:** [ADR-0142](0142-guard-tree-closed-list-really-closed.md), [ADR-0141](0141-guard-tree-closed-list-finder-tail-line-ceiling.md), [ADR-0139](0139-guard-closed-lists-find-worktree-line-ceiling.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Luật dựng cây (`_new_tree_cmd`, ADR-0139/0141/0142) chặn ghi `.autopilot/` của thư mục chưa là repo khi cùng lệnh có thể dựng ra ở đó một worktree cùng `git-common-dir`. Lượt rà T-5326 tìm ra ba lớp lọt ở cả hai chính sách, có từ trước base `013baf55`:

- **AUD-HAR-885.** `core.hooksPath` đặt qua `git -c`/`--config-env` làm `checkout`/`switch` chạy hook tuỳ ý: `git -c core.hooksPath=./h checkout -b zz && echo x > ../w9/.autopilot/state.json`. Hook `post-checkout` chạy `cp -r ../sib ../w9` dựng ra `w9` có `git-common-dir` trùng cây chính. `_commit_hooks_path` chỉ áp cho `commit`/`push`. Quyết định 3 của ADR-0142 nói đường này do luật khác chặn trước, nhưng câu đó sai.
- **AUD-HAR-886.** `git checkout`/`switch` dựng lại symlink đã commit: nhánh `symb` chứa `lnk -> ../sib`, rồi `git checkout symb -- lnk && echo x > lnk/.autopilot/state.json` ghi thẳng vào bằng chứng của `sib`.
- **AUD-HAR-887.** `_same_tree` chỉ xét chính đối số của mv/cp, không xét nội dung cây được dời hay chép: `mv d d2 && echo x > d2/lnk/.autopilot/state.json` (với `d/lnk -> ../../sib`), `cp -r .claude ../w9 && echo x > ../w9/worktrees/n/.autopilot/state.json` (worktree lồng có gitfile tuyệt đối), `cp -r .. /tmp/xt-copy && echo x > /tmp/xt-copy/sib/.autopilot/state.json`.
- **AUD-HAR-889 🟢.** Ca `set -k` của test không ghim đúng lý do; `TREE_GIT` là `set` sửa được; ADR-0142 thiếu mục Xác nhận.

## Quyết định

1. **`-c`/`--config-env` đặt `core.hooksPath` tính là dựng cây ở mọi lệnh con** (885). `_tree_maker` đọc tuỳ chọn toàn cục của mỗi lệnh git (`_git_globals`: `-c k=v`, `-ck=v`, `--config-env[=]k=VAR`). Khoá `core.hooksPath` (không phân biệt hoa thường, kể cả dạng không `=`) hay khoá có `$`/backtick chưa giải thì tính. Khoá chạy lệnh khác (`core.fsmonitor`, `include.path`…) và `GIT_CONFIG_*` đầu lệnh đã bị luật khác chặn trước (`HOOK_BYPASS`, `_shadow`).
2. **Bỏ `checkout`, `switch` khỏi `TREE_GIT`** (886). Hai lệnh con này ghi cây làm việc theo nội dung đã commit, kể cả symlink. `restore` vốn ngoài tập. `TREE_GIT` thành `frozenset` (889).
3. **Ghi dưới đối số của mv/cp/ln là chưa giải** (887). `_tree_maker` không còn trả bool mà trả danh sách: `["/"]` khi lệnh chắc dựng cây (mọi luật cũ), còn không thì đường thật (`realpath`, theo gốc và mọi thư mục của `TREE_CWDS`) của mọi đối số mv/cp/ln. `_tree_hit` chặn khi gốc `.autopilot/` chưa là repo nằm dưới một đường đó, hay đường đó nằm dưới `<gốc>/.git`. Thành phần có glob của gốc coi như khớp mọi tên. Cờ `-t DIR`/`--target-directory` tính là dựng cây, vì đích nằm trong cờ. Danh sách đích được nhớ cùng khoá `CWDS_MEMO` của `_new_tree_cmd`, nên mỗi đích `.autopilot/` chỉ so chuỗi, không phân tích lại lệnh.
4. **Ca `set -k` của test là `set -k; git status HOME=./fh; …`** (889). `test_t5331_set_k_pins_closed_list` thêm `set` vào `TREE_KNOWN` và thấy ca này qua, tức ca ghim đúng lý do "`set` ngoài danh sách". ADR-0142 có thêm mục Xác nhận, phần cũ giữ nguyên văn.
5. **Trần dòng `.claude/hooks/guard.py` nâng từ 25.237 (ADR-0157) lên 25.253 (+16).** Phần thêm là `_tree_hit` (8 dòng), đọc `-c`/`--config-env` (2 dòng), nhánh trả `["/"]` (1 dòng) và docstring của `_tree_maker`/`_new_tree_cmd` (5 dòng). Số đo là `wc -l` sau sửa. Lý do không tách module giống ADR-0139.

Phương án đã xét cho 887:

- **A — giải nội dung cây nguồn.** Ánh xạ gốc dưới đích về đường tương ứng trong nguồn rồi đọc `git-common-dir` ở đó. Chính xác hơn, nhưng phải theo ngữ nghĩa đích của `cp`/`mv` (thư mục có sẵn hay chưa, nhiều nguồn, `-T`), và nguồn có thể vừa được lệnh trước tạo ra.
- **B — ghi dưới đối số là chưa giải (chọn, đúng đề xuất của rà soát).** Chặt hơn A, ít mã. Chỉ chặn oan khi cùng lệnh còn ghi `.autopilot/` của thư mục chưa là repo nằm dưới đối số mv/cp/ln.
- **C — chỉ khi nguồn là thư mục.** Hẹp hơn B, nhưng `mv gitfile ../plain/.git` (nguồn là tệp) cũng dựng được worktree, và nguồn chưa tồn tại lúc guard xét thì không biết là gì.

Phương án đã xét cho 885:

- **A — chỉ `core.hooksPath` và khoá động (chọn).** Khoá chạy lệnh khác đã bị chặn ở mọi lệnh (`_git_exec_config`).
- **B — mọi `-c`/`--config-env`.** Chặn oan cả `git -c core.pager=cat log` mà không đóng thêm đường nào.

## Phép đo

So quyết định thô của base `013baf55` với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Tập chuỗi theo ADR-0157 lấy từ cây base (không gồm chuỗi do task này viết): fixture `guard.json`, literal của `tests/**/*.py`, dòng của khối bash và `Gate:`/`Kiểm:` trong docs/framework và các tệp `.md` ở gốc, cùng giá trị của `xt.yaml` — 43.945 chuỗi. Base cho qua 30.660 chuỗi ở chính sách mặc định và 29.976 ở strict.

| Tập | Nới | Siết trên lệnh base cho qua |
|---|---|---|
| **Chuỗi nguyên văn, gốc là cây của nhánh (chọn)** | **0** | **0/30.660 (0 %) mặc định; 0/29.976 (0 %) strict**; 0 chuỗi đổi mã quyết định |
| Tập ép như ADR-0142: mỗi chuỗi nối thêm `; echo x > ../plain/.autopilot/s`, gốc là repo có worktree anh em và lồng | 0 | 92/3.183 mặc định; 85/3.116 strict |

Tập ép không phải lệnh thật; nó cho thấy lớp bị siết. 75 lượt là `git checkout`/`switch`, 12 lượt ghi dưới đối số mv/cp/ln hay dùng `-t DIR` (gồm các ca tấn công đã có của T-5295/T-5324 như `mv sib w9`, và hai đối chứng cũ ở §Hệ quả), 5 lượt là `core.hooksPath` qua `-c`/`--config-env` của các ca AUD-SEC-352/383 (`git -c core.hooksPath=/dev/null commit`). Ngoài corpus, guard chạy 96 probe của task này (tên lệnh viết `\`/nháy/đường dẫn, `$'…'`, chỉ số mảng, `${a[@]}`, hàm, glob, `~`, `-t`): nới 0.

## Hệ quả

- Các dạng của 885, 886, 887 bị `EVIDENCE_HANDWRITE` ở cả hai chính sách, kể cả tên lệnh viết `\`/nháy/đường dẫn, sau trình bọc (`command`, `nice`), trong `( … )`, nối bằng `;`/`||`, gốc có glob, `~`. Test `test_t5331_*` của `tests.test_guard_worktree_evidence` (gồm ca song song) và fixture `guard-t5331-*` giữ hành vi này.
- Đổi kỳ vọng hai đối chứng cũ, vì chúng ghi đúng vào đích vừa dời: `mv ../other ../nw && echo x > ../nw/.autopilot/s` (NEW_TREE_ALLOWED) và `mv plain w9 && echo x > w9/.autopilot/state.json` (T-5324, fixture `guard-t5324-control-mv-plain`). Đối chứng mới ghi ra ngoài mọi đích; hai lệnh cũ nằm trong danh sách chặn.
- Chặn oan thêm, chỉ khi cùng lệnh ghi `.autopilot/` của thư mục chưa là repo: `git checkout`/`switch`, git có `-c core.hooksPath`, ghi dưới đối số mv/cp/ln, `cp -t`/`mv -t`.
- Còn hở, ghi nợ như ADR-0142: cây dựng bằng lệnh trong `TREE_KNOWN` có luật ghi riêng; hàm nạp gọi qua bí danh. Đường của gốc và đích được giải bằng `realpath` lúc guard chạy, không theo symlink mà chính lệnh tạo sau đó (symlink tạo bằng `ln` thì đối số `ln` đã là đích).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.

## Xác nhận

Hàng rào máy: `tests.test_guard_worktree_evidence` (`test_t5331_tree_makers_blocked`, `test_t5331_controls_allowed`, `test_t5331_set_k_pins_closed_list`, `test_t5331_concurrent_dests_match_serial`), fixture `guard-t5331-*` (`tests.test_autonomy_bench` đòi mỗi dòng 🔴/🟠 `đã sửa` có ca), trần dòng ở `tests/test_docs_budget.py`.
