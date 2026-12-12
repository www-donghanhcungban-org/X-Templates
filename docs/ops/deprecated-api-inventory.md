# Kiểm kê export, API lỗi thời, entrypoint CLI và caller động (T-5406)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) lớp cấu trúc mã ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5406`. Bộ đo: `scripts/xt_eng/dead_code.py` (chỉ
> stdlib, chỉ báo cáo, exit 0; Gate: `tests.test_dead_code`). Đây là **ảnh chụp có ngày**, không phải sổ: không có test
> nào đối chiếu tệp này với cây hiện tại, chạy lại lệnh dưới để lấy số mới.

## 1. Kết luận

**Không có ứng viên xoá cơ học (`safe` = 0), nên không thử refactor nào.** T-5406 kết thúc bằng inventory có chứng cứ.
Lý do không tự xoá: 23 ứng viên `test-only` đều là hợp đồng/API công khai chỉ có test chạm tới (cần người quyết định
giữ, nối vào lệnh hay xoá cùng test), và các tệp cần sửa (`scripts/xt.py`, `xt_parallel.py`, `xt_checks*`, `guard.py`)
nằm ngoài `files:` của task. Đợt xoá mã chết trước (D-809, #1190) đã lấy hết phần không có người gọi.

- **Mốc:** `origin/main` `8d9f815b` (#1197) cộng mô-đun mới; CPython 3.15.2; 2026-12-12.
- **Lệnh:** `python3 scripts/xt_eng/dead_code.py report` (văn bản) hoặc `… report --json` → exit 0; hai lần `--json` liên tiếp
  trùng byte.
- **Quy mô:** 81 tệp `.py` (dưới `scripts/` và `.claude/hooks/`), 7 629 định nghĩa cấp mô-đun (`def`, `class`, hằng IN HOA).
- **Ứng viên xoá:** 23 (`safe` 0, `dynamic-risk` 0, `test-only` 23). **Giữ vì caller động:** 34. Giữ vì decorator: 0.
  Tra cứu động: 23 vị trí (số đo sau khi gộp T-5419; trước đó 19). Entrypoint: 15. Tệp mồ côi: 0. API đánh dấu lỗi thời: 0 thật (5 lần khớp từ khoá, xem §5).

## 2. Cách phân loại (khớp theo tên, thận trọng)

Một định nghĩa chỉ là ứng viên khi **không** có `.tên`/`from … import tên` ở tệp khác, không có đọc tên ngoài thân
chính nó ở cùng tệp, không có hằng chuỗi/đoạn mã trong chuỗi chứa tên, không có tên trong `xt.yaml`, workflow,
`.claude/settings.json`, `scripts/*.sh`, `.claude/**/*.md`. Khớp theo tên, không giải phạm vi: tên trùng làm kết quả
thận trọng hơn, không nới. Không tính dây chuyền (hàm chỉ được gọi bởi hàm `safe` khác vẫn `used` cho tới khi xoá lượt đầu).
Docstring không tính là nơi gọi. Chi tiết và ranh giới: docstring của mô-đun.

## 3. 23 ứng viên `test-only` (chỉ test dùng; cần người quyết)

Mỗi dòng tái hiện bằng `grep -rnw <tên> scripts .claude/hooks xt.yaml .github`: chỉ ra định nghĩa và lời văn
(docstring/ghi chú), không có lời gọi production.

| Định nghĩa | Bằng chứng | Phương án |
|---|---|---|
| `scripts/xt.py:15166 subject_fingerprint` | grep: định nghĩa + 1 docstring; bản có gạch dưới `_subject_fingerprint` là bản đang chạy; test `test_release_contract`, `test_release_signoff` gọi | (a) giữ làm cổng công khai cho test, (b) đổi test sang `_subject_fingerprint` rồi xoá |
| `scripts/xt.py:19958 perf_load` | grep: định nghĩa + 1 docstring (`perf_samples`, dòng 19971); `tests/test_perf.py` gọi | như trên |
| `scripts/xt_checks_rank.py:181 suite_workflows` | grep: định nghĩa + docstring của `shared_suites` (dòng 144) nói chỉ gọi khi có ≥ 2 check suite, nhưng không có nơi gọi; `tests/test_merge.py` gọi | (a) nối vào đường xếp hạng check, (b) xoá cùng test |
| `scripts/xt_pack.py:217 unclassified` | thêm ở T-5419 (#1199): phép kiểm lúc test cây `scripts/` đã phân loại artefact/repo-khung; chỉ `tests/test_pack.py` và `tests/test_reproducibility.py` gọi, có chủ ý | giữ (hợp đồng test, D-815) |
| `scripts/xt_parallel.py:148 note_pr` | grep: định nghĩa + 3 lời văn (docstring dòng 9, 262, thông báo lỗi dòng 271 bảo "gọi lại note_pr"); **không có nơi nào gọi** ngoài `tests/test_shared_files.py` | **hở nối dây, không phải mã chết**: kiểm S-420 giả định worker gọi `note_pr` khi mở PR; trả về chủ worker (PLAN-guard-split/T-3853) quyết nối hay bỏ |
| `.claude/hooks/guard.py:25169 DANGER_MARKERS` | grep: chỉ dòng định nghĩa; `tests/test_hooks.py` đọc | (a) giữ, (b) test tự dựng `tuple(m for m, _ in REASON_CODES)` rồi xoá |
| 17 hằng `HELP` ở `scripts/xt_checks/kind_*.py` (`ac_trace credits dedup_leak design_evidence design_outcome eval_evidence eval_report i18n llms_txt motion nfc pii_vn sbom srm tokens trace vex`) | `scripts/xt_checks/__init__.py` dòng 1-3 ghi `HELP` là một phần hợp đồng của module loại kiểm; `grep -rn "\.HELP\|\"HELP\"" scripts` rỗng; `tests/test_static_check.py:53` khẳng định `module.HELP` có | (a) giữ như hợp đồng test-only, (b) in `HELP` ở `xt.py static-check --help` rồi nó hết là test-only |

## 4. Caller động (34 định nghĩa giữ, có bằng chứng chuỗi/văn bản)

| Nhóm | Số | Cơ chế gọi | Tái hiện |
|---|---|---|---|
| `xt_deploy` (`print_status`, `deploy_codes`, `canary_*`, `rollback_*`, `run_line`, `cmd_canary`, `cmd_halt`) | 11 | `_xd("tên")` → `getattr(importlib.import_module("xt_deploy"), name)` (`xt.py:22819`) | `grep -n '_xd("' scripts/xt.py` |
| `ROUTES` (8 mô-đun `xt_app/api_*`), `SMOKE` (2) | 10 | `xt_app/server.py:102-118` nạp theo tên gói rồi đọc hằng | `sed -n 100,120p scripts/xt_app/server.py` |
| `doctor` (`xt_automode`, `xt_merge_actor`) | 2 | `getattr(_sibling_imports(mod), "doctor", …)` (`xt.py:6285`) | `grep -n '"doctor"' scripts/xt.py` |
| `NAMES`, `SNIFF` ở `xt_checks/kind_*` | 8 | `xt_checks/__init__.py` đọc thuộc tính theo hợp đồng loại kiểm | `grep -n 'SNIFF\|NAMES' scripts/xt_checks/__init__.py` |
| `check_ruleset_file` | 1 | đoạn mã `python -c` dựng từ chuỗi (`xt_ops_setup.py:607-608`: `from xt_ops_setup import check_ruleset_file`) | `sed -n 600,612p scripts/xt_ops_setup.py` |
| `approved_for_tag` | 1 | workflow (`.github/workflows/*.yml`) | `grep -rn approved_for_tag .github` |
| `review_debt` | 1 | khớp chuỗi là **trùng tên** với hàng `review_debt` của `release-check` (`xt.py:14160`); người gọi thật là lệnh `python3 -c "…xt.review_debt(…)"` trong Gate của PLAN và tài liệu | `grep -rln 'xt.review_debt' docs framework .claude` |

Không có hàm nào chỉ được gọi bằng bảng lệnh mà bị coi là chết: bảng `LOOP_HANDLERS`, `PLAN_HANDLERS`,
`FEEDBACK_HANDLERS` và `set_defaults(fn=…)` đều là phép đọc tên nên hàm trong bảng luôn có tham chiếu `internal`.

## 5. Tra cứu động còn mở (19 vị trí, chỉ ghi lại)

`getattr`/`hasattr` với tên không phải hằng: `guard.py:12468, 22579-22580`, `install.py:3466`, `xt.py:9495, 22819`,
`xt_checks/kind_eval_evidence.py:27`, `xt_parallel.py:403` (phần lớn đọc `argparse.Namespace`, không phải mô-đun).
`import_module` với tên dựng lúc chạy: `xt.py:22813`, `xt_app/server.py:102-118`, `xt_checks/__init__.py:101`.
Bộ nạp theo đường tệp (đích không biết được): `exec` ở `xt.py:2478, 19889`, `xt_adapter.py:70` (nạp `guard.py`). Tệp có
tra cứu tên động (trừ bộ nạp) và mọi tệp nó nhập được hạ từ `safe` xuống `dynamic-risk`; hiện không định nghĩa nào rơi vào đó.

## 6. Entrypoint CLI (15) và API lỗi thời

- **Entrypoint** (tệp `public-entrypoint` theo `typecheck_scope.classify`): `xt.py`, `install.py`, `check-links.py`,
  `.claude/hooks/guard.py`, `xt_acceptance.py`, `xt_adapter.py`, `xt_cost_ingest.py`, `xt_flow.py`, `xt_guard_profile.py`,
  `xt_history.py`, `xt_progress.py`, `xt_resource_baseline.py`, `xt_slots.py`, `xt_tiers.py`, `xt_toil.py`. Mỗi tệp có ít nhất 3
  nơi nhắc tên (chuỗi trong mã production, test, `xt.yaml`, `scripts/dev-task.sh`, workflow, `.claude/**/*.md`); danh sách
  đầy đủ ở `report --json` khoá `entrypoints`. Không tệp nào chỉ chạy tay mà không ai nhắc. "Nơi nhắc tên" khớp tên tệp
  `.py` trong chuỗi, không chứng minh lệnh có chạy.
- **Tệp mồ côi** (không ai nhập, không ai nhắc, không test): 0.
- **API lỗi thời:** `grep -rn 'DeprecationWarning\|@deprecated\|warnings.warn' scripts .claude/hooks --include=*.py` rỗng ngoài
  mô-đun đo. 5 lần khớp từ khoá `legacy`/`deprecated` đều là lời văn về dữ liệu cũ hoặc cấu hình của `git` (`has_project_yaml`,
  `GIT_SAFE_READ`, `codex_models_selected`, `_lit`, `_gh_pr_sub`), mỗi cái còn người gọi: không có API công khai nào đang
  ngừng dùng. Quy ước khung (mục bỏ → `MAY` + "Ngừng dùng") áp dụng cho ID checklist, không phải hàm Python.

## 7. Điểm cần quyết định (không tự chọn)

1. `note_pr` (§3): nối vào đường worker mở PR hay bỏ lời văn và hàm; thuộc chủ worker (T-3853), không thuộc T-5406.
2. 17 hằng `HELP` và `DANGER_MARKERS`: giữ làm hợp đồng test-only, hoặc nối vào đầu ra thật rồi nó hết là ứng viên.
3. `subject_fingerprint`, `perf_load`, `suite_workflows`: giữ cổng công khai hay đổi test sang tên nội bộ rồi xoá.
4. Nếu muốn một refactor cơ học (xoá hàm `safe` rồi chạy lại phải cho diff rỗng), cần một ứng viên `safe`; hiện chưa có,
   nên chưa mở `files:` của `xt.py` hay `guard.py`.
