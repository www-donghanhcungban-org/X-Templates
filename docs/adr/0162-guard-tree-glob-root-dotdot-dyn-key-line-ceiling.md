# ADR-0162: Guard họ dựng cây xét gốc glob chứa đích, `..` sau đích mv/cp/ln và khoá `-c` viết bằng glob; nới trần dòng của guard thêm 23 dòng

- **Trạng thái:** Đã chấp nhận ngày 2026-12-11 (T-5337, AUD-HAR-916, 917, 918; nợ rà #1150, cổng ký D-786; ngưỡng chặn oan D-777).
- **Liên quan:** [ADR-0159](0159-guard-tree-hookspath-checkout-dest-line-ceiling.md), [ADR-0142](0142-guard-tree-closed-list-really-closed.md), [ADR-0157](0157-guard-arith-name-flow-line-ceiling.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Lượt rà #1150 (T-5331) tìm ra ba lớp lọt ở cả hai chính sách, ở base và nhánh của ADR-0159:

- **AUD-HAR-916 🟠.** Gốc `.autopilot/` có glob: `_tree_hit` chỉ xét phần chữ trước glob nằm dưới đích mv/cp/ln, không xét đích nằm dưới phần chữ đó. Với `d/lnk -> ../../sib2`, lệnh `cp -r d d2 && echo x > d[2]/lnk/.autopilot/state.json` (cả `?2/…`, `*2/…`, `mv d ../plain/q && echo x > ../plain/?/lnk/…`) qua. Bash thật làm `sib2/ev/state.json` thành `FORGED916`.
- **AUD-HAR-917 🟠.** `..` đứng sau symlink mà cp/mv chép theo: lúc guard xét, `d2` chưa có, nên `realpath` (trong `rel_path` và `_at`) gộp `..` theo chữ. `main/d2/lnk/../../t/sib` thành `main/t/sib`, nằm ngoài đích. Bash thật: `cp -r d d2 && echo x > d2/lnk/../../t/sib/ev/state.json` ghi vào bằng chứng của `sib`. Cũng vậy `cp -r e e2` với `e/lnk -> ../../sib/sub` và đích `sib`, `sib2`, `main/.claude/worktrees/n`.
- **AUD-HAR-918 🟠.** Khoá `-c`/`--config-env` viết bằng glob không bị coi là khoá động. Shell nở `core.hooksPat?=h` thành tên tệp trùng `core.hooksPath=h`, nên git nhận khoá thật. `git -c core.hooksPat?=h commit -m x && echo x > ../w9/.autopilot/state.json` qua, cũng vậy khoá chạy lệnh khác: `git -c core.fsmonito?=sh\ mk status`, `git -c diff.exte?nal=sh\ mk diff` (bash thật chạy `mk`). Tiền đề của ADR-0159 §Quyết định 1 ("khoá chạy lệnh khác đã bị luật khác chặn trước") vì vậy sai.

## Quyết định

1. **Gốc có glob trúng cả khi đích nằm dưới phần chữ trước glob** (916). `_tree_hit` thêm chiều ngược: `d == lit` hay `d` nằm dưới `lit`. So "nằm dưới" tách ra `_under`.
2. **`..` đứng sau phần nằm dưới đích là chưa giải** (917). Với mỗi `..` trong phần chữ của gốc, `_tree_hit` xét tiền tố đứng trước nó, ở cả dạng chữ (chuẩn hoá) lẫn `realpath`. Tiền tố là đích hay nằm dưới đích thì trúng. Để `_tree_hit` thấy `..`, `path_kind` nhận thêm `raw`, là đường chưa chuẩn hoá. Có `..` đứng trước `.autopilot` thì `_worktree_evidence` xét cả dạng chưa gộp; `.autopilot/../notes` không ghi bằng chứng nên không xét (giữ gỡ chặn oan AUD-SEC-463 của `CwdUnion3674Test`). `_target_asks` (chuyển hướng, đích ghi) truyền `cwd/t`, còn `_interp_literal_ask` (đường trong script trình thông dịch) truyền `here/lit`.
3. **Khoá có glob là khoá động** (918). Có hai lớp khoá.
   - `GIT_DYN_KEY_RE` (`[^=]*[$`*?\[]`) dùng chung cho `_dyn_config_key` (tức `_commit_hooks_path`) và `_tree_maker`.
   - `GIT_APPENDED_KEY_RE` thêm nhánh glob. Nhờ vậy, khoá glob ở mọi kênh `_git_oneshot_config` (`-c`, `-ck=v`, `--config-env`, `GIT_CONFIG_KEY_<n>`, `GIT_CONFIG_PARAMETERS`, `clone -c`) là khoá chạy lệnh chưa biết, nên bị `HOOK_BYPASS`.
4. **Trần dòng `.claude/hooks/guard.py` nâng thêm 23 dòng, từ 25.436 (ADR-0161, T-5336) lên 25.459.** T-5336 và T-5337 chạy song song từ nền 25.356 (ADR-0160) nên mỗi ADR đo phần của mình; mức gộp là 25.356 + 80 + 23. Phần thêm của T-5337 gồm:
   - `_tree_hit`: tiền tố `..` và chiều ngược, 9 dòng;
   - `_under`: 4 dòng;
   - `raw` của `path_kind` và hai nơi gọi: 6 dòng;
   - `GIT_DYN_KEY_RE` cùng chú thích: 3 dòng;
   - thông điệp: 1 dòng.

   Số đo là `wc -l` sau sửa. Lý do không tách module giống ADR-0139.

Phương án đã xét cho 917:

- **A — chuẩn hoá đích ghi theo chữ, không `realpath`.** Đổi `rel_path`/`_at` thì chạm mọi luật dùng đường đã chuẩn hoá: rủi ro nới ở chỗ khác.
- **B — xét thêm dạng chưa gộp, chỉ khi có `..` (chọn, đúng đề xuất của rà soát).** Là tập cha của luật cũ, vì dạng đã chuẩn hoá vẫn được xét như trước.

Phương án đã xét cho 918:

- **A — chỉ glob (chọn).** Khoá `$`/backtick ở kênh chạy lệnh vẫn là giới hạn đã ghi của `_git_exec_config`. Ở `commit`/`push` và họ dựng cây, khoá `$`/backtick đã là động từ trước.
- **B — glob và `$`/backtick ở cả kênh chạy lệnh.** Đóng thêm `git -c "$k=./mk" status`, nhưng đổi mã của 3 literal mà `tests.test_adapters` ghim là `NO_VERIFY` (`k=$(echo core.hooksPath); git -c "$k=/dev/null" commit`). Đường này ngoài các lệnh của dòng sổ, nên chuyển về phiên chính quyết.

## Phép đo

So quyết định thô của base `3ec92e37` với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`. Gốc là cây giả có `main`, `other`, `sib`, `sib2`, `main/.claude/worktrees/n`, `plain`.

| Tập | Nới | Siết trên lệnh base cho qua |
|---|---|---|
| Corpus ADR-0157 (46.863 chuỗi: fixture `guard.json`, literal `tests/**/*.py`, khối bash và `Gate:`/`Kiểm:`, giá trị `xt.yaml`; base chặn 13.826 mặc định, 14.499 strict) | **0** | **0 mặc định; 0 strict** |
| Tập ép như ADR-0142 (4.254 lệnh nối thêm `; echo x > ../plain/.autopilot/s`) | 0 | 0 mặc định; 0 strict |
| Phương án B của 918 trên corpus | 0 | 3 mặc định, 1 strict (đều là literal tấn công khoá `$`) |

Ngoài corpus, mọi lệnh của ba dòng sổ đều bị chặn ở nhánh, kể cả bản nối `;`, `mv`, đích `sib2`, `main/.claude/worktrees/n` và script `python3 -c open(…)`. Ở base, các lệnh này đều qua.

## Hệ quả

- Các dạng 916, 917 bị `EVIDENCE_HANDWRITE`, còn 918 bị `HOOK_BYPASS`, ở cả hai chính sách. Hành vi này được giữ bởi:
  - test `test_t5337_*` của `tests.test_guard_worktree_evidence`, gồm ca song song và ca đối chứng (`x[1]` ngoài đích, chỉ đọc qua `..`, `..` không đứng sau đích, `core.hooksPath=.husky`, `$` ở giá trị);
  - fixture `guard-t5337-*`.
- Chặn oan thêm chỉ khi cùng lệnh ghi `.autopilot/` qua glob mà phần chữ chứa đích mv/cp/ln, hay qua `..` đứng sau đích. Khoá `-c` có glob cũng bị chặn, nhưng git không nhận khoá như vậy nếu glob không nở.
- Còn hở: khoá `$`/backtick ở kênh chạy lệnh (phương án B). Ngoài phạm vi: symlink trỏ thẳng `.autopilot` (AUD-SEC-070/AUD-HAR-665), hệ tệp không phân biệt hoa thường (AUD-HAR-922), chặn oan basename cp/mv (AUD-HAR-921).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.

## Xác nhận

Hàng rào máy:

- `tests.test_guard_worktree_evidence` (`test_t5337_glob_dotdot_dyn_key_blocked`, `test_t5337_controls_allowed`, `test_t5337_dyn_key_shared`, `test_t5337_concurrent_match_serial`);
- fixture `guard-t5337-*` (`tests.test_autonomy_bench`);
- trần dòng ở `tests/test_docs_budget.py`.
