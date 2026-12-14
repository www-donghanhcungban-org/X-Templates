# PLAN — Hardening X-Templates: trả nợ audit delta cổng ký (48cc9b7..d620f9e2)

> Duyệt: D-854 (phiên chính tự duyệt, ADR-0008). Mốc `d620f9e2`. Pha `harden`, quy mô S.

## Mục tiêu

- `release-check` NO-GO ở hai hàng: `verify` (chưa kiểm lại cuối trên cây hiện tại) và `review_debt` (160 tệp đổi sau SHA quét `48cc9b7`).
- Bốn lô `reviewer-alt` xhigh chỉ đọc đã rà delta (2026-12-13): guard/CI/harness (2 🔴 có từ trước), Context Engine (7 🟢), `xt_eng` (3 🟠, 12 🟢), mô-đun lõi (4 🟢 + 1 🟢 cũ). Đã ghi sổ `AUDIT-STATUS.md` (AUD-SEC-1001/1002, AUD-HAR-1037…1045).
- Xong khi: mọi 🔴/🟠 `đã sửa` có bằng chứng, 🟢 `đã sửa` hoặc `chấp nhận` có hạn + D-NNN, rồi `loop verify --all`, `release-check` GO, ký.
- Không làm: pilot trả phí CE-07 (giữ D-849 ở PLAN-cost), mở lại P1/P2 của Context Engine (D-852/D-853).

## Ngân sách

- Số vòng theo `--single-session`. Timeout mỗi Gate 1200 giây (`XT_RECORD_TIMEOUT`). Chi phí dịch vụ ngoài 0. Tối đa 3 việc cùng lúc, `files:` đôi một không giao (ADR-0135); mỗi PR nháp, chỉ PR số nhỏ nhất `ready` (`LOOP-STOP-031`).
- `guard.py` ở đúng trần 25.459 dòng: T-5601 phải kèm ADR nâng trần (hoặc dời mã sang mô-đun riêng, ADR-0043) và số đo nới 0 ở hai chính sách.

## Task

### Lát 1 — 🔴 guard (PR chạm guard: rà độc lập ở head trước merge, D-782)

- [x] `T-5601` 🔴 AUD-SEC-1001, AUD-SEC-1002: guard — `FUNC_DEF_RE` nhận tên hàm theo danh sách đóng (mọi từ đứng ngay trước `()` như `_func_names`, D-611) và `_func_scope_why` coi biến do thân hàm gán, còn dùng sau lời gọi, là không biết (BUDGET); test đỏ trước khi sửa cho `.g`/`@g`/`!g`/`~g`/`,g`/`^g`/`]g` và hai ca chiều ngược, kèm bộ sinh biến thể, số đo nới 0 ở mặc định và `strict`; ADR nâng trần dòng (nguồn: audit:AUD-SEC-1001; files: .claude/hooks/guard.py, tests/test_hooks.py, tests/test_guard_func_digit.py, tests/fixtures/autonomy/, docs/adr/, docs/ops/AUDIT-STATUS.md, CHANGELOG.md; topo: review; exec: deep) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit`
- [ ] `T-5607` 🔴 AUD-SEC-1003: guard — biến gán lại trong thân vòng lặp (`for`/`while`/`until`/`select`, cả qua hàm định nghĩa trong vòng) sau lần dùng ở cùng thân là không biết (BUDGET): vòng sau dùng giá trị gán lại; test đỏ trước khi sửa cho `d=build; for i in 1 2; do rm -rf $d; d=.claude; done`, dạng `while true`, `cp /dev/null $t` và dạng hàm trong vòng, kèm bộ sinh biến thể (dạng vòng × dạng gán, cả có nháy × đích) và ca không chặn oan (gán trước dùng trong cùng vòng), số đo nới 0 ở mặc định và `strict`; guard ở trần dòng sau T-5601 nên cần ADR nâng trần hoặc dời mã sang mô-đun riêng (ADR-0043; mô-đun mới phải được bộ cài chép theo) (nguồn: audit:AUD-SEC-1003; files: .claude/hooks/guard.py, tests/test_hooks.py, tests/test_guard_func_digit.py, tests/fixtures/autonomy/, tests/test_docs_budget.py, docs/adr/, docs/ops/AUDIT-STATUS.md, CHANGELOG.md; topo: review; exec: deep) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [ ] `T-5608` 🔴 AUD-SEC-1004: guard — `hash -p ĐƯỜNG TÊN` (và mọi dạng `hash` có đối số gán) trong lệnh làm mọi tên lệnh đứng sau là không biết (BUDGET), danh sách đóng theo D-611, không chỉ khi kết hợp thay lệnh (AUD-SEC-875/895) hay danh sách chỉ-ra-số (AUD-HAR-905); test đỏ trước khi sửa cho `hash -p /usr/bin/rm cat; cat .claude/settings.json`, kèm bộ sinh biến thể (dạng `hash -p`/`hash -p --`/sau `&&`/trong hàm × lệnh đích × chính sách) và ca không chặn oan (`hash -r`, `hash` không đối số, `hash -t git`), số đo nới 0 ở mặc định và `strict`; guard ở trần dòng sau T-5601 nên cần ADR nâng trần hoặc dời mã sang mô-đun riêng (ADR-0043; mô-đun mới phải được bộ cài chép theo) (nguồn: audit:AUD-SEC-1004; files: .claude/hooks/guard.py, tests/test_hooks.py, tests/test_guard_func_digit.py, tests/fixtures/autonomy/, tests/test_docs_budget.py, docs/adr/, docs/ops/AUDIT-STATUS.md, CHANGELOG.md; topo: review; exec: deep) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`

### Lát 2 — 🟠 xt_eng và cổng kiểu

- [ ] `T-5602` 🟠 AUD-HAR-1037, 1038, 1040: `dead_code` chỉ quét tệp do git theo dõi (hoặc loại `.claude/worktrees`), `feedback_enforcement._clone` chỉ chép tệp đích cộng `tests`, kiểm đường dẫn đích không thoát khỏi thư mục tạm (symlink), bắt `OSError`/`shutil.Error` trả mã lỗi có thông điệp, đối chứng nhận lỗi `setUpClass`/import (nguồn: audit:AUD-HAR-1037; files: scripts/xt_eng/dead_code.py, scripts/xt_eng/feedback_enforcement.py, tests/test_dead_code.py, tests/test_feedback_enforcement.py, docs/ops/AUDIT-STATUS.md, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_dead_code tests.test_feedback_enforcement`
- [ ] `T-5603` 🟠 AUD-HAR-1039, 1041: thêm `scripts/xt_context` vào lệnh `typecheck` của `xt.yaml` (đo thời gian cổng trước, ghi số), `typecheck_scope` đọc `xt_pack.REPO_ONLY_*`, tách đường dẫn mypy trước `&&`, `glob_match` theo ngữ nghĩa coverage, cập nhật `DETERMINISTIC-GATES.md` (sửa cổng: nêu lý do trong commit, không nới) (sau: T-5602; nguồn: audit:AUD-HAR-1039; files: xt.yaml, scripts/xt_eng/typecheck_scope.py, tests/test_typecheck_scope.py, docs/ops/DETERMINISTIC-GATES.md, docs/ops/AUDIT-STATUS.md, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_typecheck_scope tests.test_engineering_gate && python3 -m mypy --strict scripts/xt_context`

### Lát 3 — 🟢 gom theo mô-đun

- [ ] `T-5604` 🟢 AUD-HAR-1042, 1043: `import_graph` ghi `import_module` qua bí danh vào `unresolved`/cạnh, `optional` chỉ khi handler bắt `ImportError`, render SCC đúng; `dead_code` kiểm mồ côi theo import thật; RM003 nhận `*(Ngừng dùng, …)*`; `RepoBoundaryTest` truyền `base`; `DEBT_IDS` lấy từ sổ (nguồn: audit:AUD-HAR-1042; files: scripts/xt_eng/import_graph.py, scripts/xt_eng/requirement_map.py, tests/test_architecture_graph.py, tests/test_requirement_map.py, tests/test_deterministic_acceptance.py, docs/ops/AUDIT-STATUS.md, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_architecture_graph tests.test_requirement_map tests.test_deterministic_acceptance`
- [ ] `T-5605` 🟢 AUD-HAR-1044: Context Engine — định danh block theo `(path, start)`, `source_counts` so đoạn byte của nhãn, `pack.declared` nhận glob như `files:` của PLAN, đọc nguồn bằng `dir_fd` + `O_NOFOLLOW`, `retrieval_for` không ném, sửa assert tự so (nguồn: audit:AUD-HAR-1044; files: scripts/xt_context/, scripts/xt_eng/retrieval_report.py, scripts/xt_eng/retrieval_eval.py, tests/test_retrieval_blocks.py, tests/test_retrieval_pack.py, tests/test_retrieval_eval.py, docs/ops/AUDIT-STATUS.md, CHANGELOG.md; số đo `XCE-OFFLINE.md` phải không đổi) — Gate: `python3 -m unittest tests.test_retrieval_blocks tests.test_retrieval_pack tests.test_retrieval_eval tests.test_retrieval_index tests.test_retrieval_graph && python3 scripts/xt_eng/retrieval_eval.py check docs/ops/XCE-OFFLINE.md`
- [ ] `T-5606` 🟢 AUD-HAR-1045: `NETWORK_RE` có ranh giới từ và chỉ khớp stderr của gh, `diagnose` bắt `OSError` (exit 1 như bản base) và so kích thước/CRC trước khi giải nén cùng trần, ID `AUD-…` không nhận số 0 đứng đầu, sửa docstring `not_run_shadows` cho đúng hành vi (nguồn: audit:AUD-HAR-1045; files: scripts/xt_diagnostics.py, scripts/xt_pack.py, scripts/xt_checks_rank.py, scripts/xt.py, tests/test_diagnostics.py, tests/test_pack.py, tests/test_xt_core.py, docs/ops/AUDIT-STATUS.md, CHANGELOG.md; `xt.py` có trần byte: mã mới ở mô-đun riêng) — Gate: `python3 -m unittest tests.test_diagnostics tests.test_pack tests.test_xt_core`

### Lát 4 — sửa theo các lượt rà (thêm sau, để truy vết; nội dung ở CHANGELOG)

- [x] `T-5609` 🔴 AUD-SEC-1006, 1007: guard — `BASH_CMDS`, gán có điều kiện (D-856; #1239) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5610` 🔴 AUD-SEC-1003, 1006…1008, 🟠 1009: guard — rà độc lập head `e50309c8` (#1239) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5611` 🔴 AUD-SEC-1010: guard — rà lượt hai (#1239) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5612` 🔴 AUD-SEC-1011…1013: guard — rà lượt ba, gán qua builtin không chắc (#1239) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5613` 🔴 AUD-SEC-1014…1016: guard — rà lượt bốn, fail-closed khi lỗi nội bộ (#1239) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5614` 🔴 AUD-SEC-1017, 1019, 🟠 1018: guard — rà lượt năm (#1239) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5615` 🔴 AUD-SEC-1021, 1022: guard — từ gán có nháy, gán trong `${…}` nhiều dòng (#1241) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5616` 🔴 AUD-SEC-1023: guard — `$[…]` cũ (#1241) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5617` 🔴 AUD-SEC-1023: guard — `$[` trong nháy kép (#1241) — Gate: `python3 -m unittest tests.test_hooks tests.test_guard_func_digit tests.test_docs_budget`
- [x] `T-5618` `LOOP-STOP-032`: quét PR mở sau mỗi 5 PR (#1242) — Gate: `scripts/dev-task.sh gate-fast`
- [x] `T-5620` 🟠 AUD-HAR-1048, 1049, 🟢 1050, 1051: rà delta cổng ký lô B (Context Engine) và lô C (chẩn đoán/pack/tài liệu) — zip khai sai kích thước, thứ tự nhãn P1, ngoại lệ retrieval, tài liệu (files: scripts/xt_pack.py, scripts/xt_diagnostics.py, scripts/xt_parallel.py, scripts/xt_context/, scripts/xt_eng/retrieval_eval.py, tests/, docs/, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_diagnostics tests.test_pack tests.test_retrieval_blocks tests.test_retrieval_pack tests.test_retrieval_eval tests.test_retrieval_index tests.test_retrieval_graph tests.test_audit_ledger_truth tests.test_docs_budget && python3 -m unittest tests.test_xt_core && python3 scripts/xt_eng/retrieval_eval.py check docs/ops/XCE-OFFLINE.md`

## Cổng ký (sau khi mọi task `[x]`)

- `loop verify --all`, `audit check --strict`, `release-check --json` → `loop next-step --objective harden-to-signoff` → GO-NO-GO, `release-sign` (ADR-0074).
