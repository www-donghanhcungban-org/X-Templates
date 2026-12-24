# Phân tầng cổng tất định (T-5423)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) DE-I11 ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5423` · nguồn: §5 "Cách đo và điều kiện bật cổng"
> của [tài liệu nghiên cứu](../../research/2026-12-10-deterministic-engineering-plan.md#5-cách-đo-và-điều-kiện-bật-cổng).
> Mã: [`gate_tiers.py`](../../scripts/xt_eng/gate_tiers.py) (bộ phân loại và bộ chạy tầng `critical`) · test:
> `tests/test_engineering_gate.py`, `tests/test_ci.py`. Báo cáo này chỉ dùng trong repo khung.

## 1. Tầng

| Tầng | Chạy ở đâu | Nội dung | Ngân sách |
|---|---|---|---|
| fast | `scripts/dev-task.sh gate-fast` (cổng commit, `commit_gate: fast`) | format, lint, typecheck, lớp test liên quan tệp đổi | giữ nhẹ: không kiểm nào của tầng `critical`, không bench, không mutation |
| PR | CI `quality` = mọi job con của `ci.yml` (build, typecheck, lint, test 10 shard, coverage, compat-py313, checks, app-e2e, critical) | toàn bộ bộ test với coverage dòng + nhánh 100 % và các kiểm khung; ngoài `quality`, ruleset còn đòi `protection-guard`, `gitleaks`, `dep-audit`, `pack-npm-audit` | mỗi job ≤ 10 phút |
| critical | khoá `critical` của `xt.yaml`: job CI `critical` và bước cuối của `dev-task.sh gate` | kiểm THÊM theo tệp đổi (§2) | tổng `cost_s` ≤ 120 s, tổng hạn giờ ≤ 480 s |
| scheduled | workflow định kỳ (`mutation.yml`, `feedback-routine.yml`, `links.yml`; `codeql.yml`, `dep-audit.yml`, `secret-scan.yml` chạy định kỳ và cả ở PR) | kiểm đắt hoặc phụ thuộc nguồn ngoài, giá trị tại revision đã chạy | theo từng workflow |
| release | `xt.py release-check` (G7), `dev-task.sh gate` cục bộ trước cắt bản (ADR-0056) | điều kiện cắt bản và ký | — |

Tệp đổi chỉ dùng để **thêm** kiểm; không job bắt buộc nào bị bỏ theo tệp đổi, ruleset và `quality` giữ nguyên tập
required check. Chi phí là số đo một lần (máy dev 18 CPU, CPython 3.15.2, 2026-12-13, máy rảnh), không phải ngưỡng
giây lúc chạy (BASE-GATE-005); p50/p95 trên runner chưa đủ mẫu (§5 nguồn đòi ≥ 59 run cho p95).

## 2. Bộ phân loại của tầng `critical`

- **Rộng (chạy mọi kiểm của tầng):** không biết tập tệp đổi (cục bộ, push, dispatch, payload sự kiện lạ, base không phải
  SHA đầy đủ, git lỗi), tập tệp đổi rỗng, đổi tệp cấu hình chọn hay chạy kiểm (`POLICY`: `xt.yaml`, `dev-task.sh`,
  `.github/`, hook và settings của `.claude/`, cấu hình coverage/ruff/Python, `requirements-*.txt`, trọng số shard, bản đồ
  requirement, chính `gate_tiers.py` và test của nó), tệp không phân loại được (đường dẫn tuyệt đối, có `..`, ngoài các
  nhóm đã biết), bản đồ requirement không đọc được.
- **Theo tệp đổi:** kiểm `always` (sàn, để lựa chọn không bao giờ rỗng) cộng kiểm có tệp kích hoạt khớp.
- **Không bao giờ xanh khi chưa xong:** chọn rỗng, thiếu kết quả của một kiểm đã chọn, `failed`, `timeout` (hết hạn giờ
  của kiểm, kể cả giữa các bước) hay `not_run` (bị ngắt) đều làm tầng đỏ.
- Tệp đổi của PR lấy từ base SHA của sự kiện `pull_request` (`GITHUB_EVENT_PATH`), so `base...HEAD` không đổi tên.

## 3. Kiểm → tầng → chứng cứ → chi phí → trạng thái

| Kiểm | Tầng | Chứng cứ | Nơi chạy | Chi phí (đo) | Trạng thái / lý do |
|---|---|---|---|---|---|
| `REQ-MAP` cấu trúc bản đồ requirement | critical | T-5421 (#1213), `tests.test_requirement_map`, AUD-HAR-1024 | job `critical` (sàn, luôn chạy), `gate` | 3,0 s | nối: sàn của tầng; cũng chạy trong job test qua `RepoMapTest` |
| `REQ-EVIDENCE` chứng cứ máy đúng subject của bản đồ requirement (`collect` + `check --evidence --machine-only`) | critical | T-5421 (#1213), AUD-HAR-1024, D-837 | job `critical` khi đổi `framework/`, tệp triển khai hay tệp test của bản đồ | 45,4 s (`collect` 43,8 s, đo 2026-12-24 sau khi thêm 12 MUST của BLUEPRINT.md, T-5819) | nối: bắt ca máy bị skip hay không chạy mà job test vẫn xanh; ca review không đếm là kiểm máy, người ký ghi lúc ký (D-837) nên dùng `--machine-only` |
| Lint, validate, link, ruff, shellcheck (`dev-task.sh lint`) | fast | sẵn có (T-5402 baseline) | `gate-fast`, job `lint` | trong baseline T-5402 | nối (có sẵn) |
| Typecheck mypy strict (`dev-task.sh typecheck`) | fast | sẵn có, phạm vi đối chiếu ở T-5405; T-5603 (AUD-HAR-1039) thêm `scripts/xt_context` (7 tệp) vào lệnh | `gate-fast`, job `typecheck` | đo 2026-12-14, cache lạnh, 18 CPU, `mypy --strict` đúng lệnh `xt.yaml`: 88 tệp 13,5 s → 95 tệp 18,0 s (chênh +4,5 s, lẫn nhiễu tải; riêng `xt_context` 1,6 s); cổng đầy đủ 1 083,5 s (T-5402) chỉ chịu thêm cỡ đó, xa mức +60 s đặt làm ngưỡng xem lại so với hạn hook 1 200 s | nối (có sẵn); sửa cổng không nới ngưỡng, không skip: trước đó gói `xt_context` chỉ được mypy thấy gián tiếp qua import |
| Test toàn bộ + coverage 100 % dòng/nhánh, compat-py313 trên nhánh tên `main` | PR | sẵn có | job `test`, `coverage`, `compat-py313` | full gate cục bộ 1 083,5 s (T-5402) | nối (có sẵn) |
| autonomy-bench, blueprint-status, ghép blueprint, lệnh README | PR | T-5407 (hàm quyết định merge), T-5408, T-5413, T-5416, T-5417 (bench chạy hàm thật) | job `checks` | bench 41,9 s | nối (có sẵn) |
| Ranh giới B-ENTRY / B-POLICY-IO | PR | T-5404, D-813, `RepoBoundaryTest` | job test (`tests.test_architecture_graph.RepoBoundaryTest` đỏ khi có vi phạm) | 4,7 s | nối qua test; CLI `boundaries.py check` vẫn chỉ báo cáo; chưa vào fast vì `test-select` chỉ chọn lớp nhắc tệp đổi; D-813 đòi `import_graph.py baseline` giữ khoá `boundary_*` trước khi nối CLI, tệp đó ngoài phạm vi T-5423 |
| Đồ thị import, SCC mới (`import_graph.py check`) | chưa nối | T-5403, D-801 | — | 1,9 s | chưa nối: thiết kế chỉ báo cáo (luôn exit 0), chưa có quyết định coi SCC hay cạnh mới là đỏ |
| Phạm vi typecheck, coverage, manifest (`typecheck_scope.py report`) | chưa nối | T-5405, D-814 | — | 0,1 s | chưa nối: chỉ có `report` (luôn exit 0). Từ T-5603 (AUD-HAR-1039, 1041) bản quét repo thật có 0 phát hiện (trước đó 16: 7 `typecheck` của `xt_context` và 9 `manifest-install`, trong đó 7 của `xt_context` và 2 của `xt_history.py`/`xt_resource_baseline.py`, đều là báo giả vì chúng chỉ ở repo khung): phân loại dev-only đọc `xt_pack.REPO_ONLY_*` thay danh sách chép tay, lệnh mypy cắt ở `&&`, `omit`/`include` theo glob coverage (`*` không đi qua `/`); `RepoTest` ghim 0 phát hiện `typecheck` và `manifest-install`. Nối thành cổng đỏ còn chờ quyết định coi phát hiện là đỏ |
| Kiểm kê API lỗi thời (`dead_code.py`) | chưa nối | T-5406, D-817 | — | không đo | chưa nối: là kiểm kê, không có hợp đồng đạt/đỏ |
| Property có seed (`tests.test_policy_properties`) | PR | T-5409, D-818 | job test; fast khi `test-select` chọn | 0,5 s | nối qua test (có sẵn) |
| Mutation guard (`mutate-guard --jobs 4`) | scheduled | T-5410, AUD-HAR-1015 | `mutation.yml` hằng tuần | khoảng 15 phút, 36 mutant (cục bộ) | nối (có sẵn); chú thích "~4 phút" trong `mutation.yml` lệch (AUD-HAR-1015), tệp ngoài phạm vi |
| Mutation hàm quyết định merge (`xt_mutate.measure`) | chưa nối | T-5410, D-827, D-828, AUD-HAR-1014 | — | khoảng 30 s (D-828) | chưa nối: D-828 chờ vá `GAP-HOLD-STALE-KEYS`; kiểm 2026-12-13: AUD-HAR-1014 còn mở, `tests/test_merge_actor.py` chưa khẳng định khoá `pr`/`base_stale` cho verdict `human` |
| E2E CLI repo tạm (`tests.test_delivery_integration`) | PR | T-5411 | job test | trong job test | nối qua test (có sẵn) |
| Model merge hữu hạn (`tests/verification/merge/check.py`) | PR | T-5412, D-819 | job test (`tests.test_merge_model_contract` gọi `check.py`) | 16,6 s CLI, 32 s cả lớp | nối qua test; TLC chưa chạy (D-819) nên phần TLC của DE-I02 chưa kiểm chứng |
| Đối chiếu model với hàm thật (`conformance.py --check`) | PR | T-5413, D-825 | job test (`tests.test_merge_model_conformance`) | 3,3 s | nối qua test (có sẵn) |
| Mô phỏng worker và canary | PR | T-5414, T-5415, D-824, D-833, D-834 | job test (`tests.test_worker_stateful`, `tests.test_deploy_simulation`) | khoảng 21 s (`test_deploy_simulation`) | nối qua test; khoảng trống của worker G1, G2, G5 thuộc T-3853; của canary G3, G5 thuộc PLAN-l4-canary |
| Evidence v2 và nguồn CI tin cậy | PR | T-5416, T-5417, D-835 | job test, autonomy-bench | trong job test | nối qua test (có sẵn) |
| Cách ly sandbox (`tests/verification/sandbox/check.py`) | chưa nối | T-5418, D-838, D-839, AUD-HAR-1025 | — | 0,5 s | chưa nối: thiếu backend cho exit 0 `not-run`, nối vào CI sẽ thành xanh giả; `--require-backend` chờ xác minh runner (D-838, T-5427) |
| Tái lập bản dựng (`tests.test_reproducibility`) | PR | T-5419, D-815 | job test | trong job test | nối qua test (có sẵn) |
| Chẩn đoán JSON (`tests.test_diagnostics`) | PR | T-5420, D-831, D-832 | job test | trong job test | nối qua test (có sẵn) |
| Áp dụng feedback (`feedback enforce check/run/revert`) | PR | T-5422, D-842, D-843, AUD-HAR-1030 | job test (`tests.test_feedback_enforcement.RealReportTest` chạy `run` và `revert` trên báo cáo thật) | `check` 1,0 s, `run` 14,7 s, `revert` 14,6 s, lớp 30,7 s | nối qua test; không thêm vào `critical` vì sẽ chạy hai lần; vào fast chỉ khi `test-select` chọn lớp này |
| Kiểm feedback định kỳ (`feedback routine-check`) | scheduled | sẵn có | `feedback-routine.yml` hằng tuần | không đo | nối (có sẵn) |
| Cổng cắt bản (`release-check`, full gate cục bộ) | release | ADR-0056, T-5427, T-5428 | cục bộ trước cắt bản, `release-tag.yml` | full gate 1 083,5 s (T-5402) | nối (có sẵn) |

## 4. Giới hạn

- Chi phí là một mẫu trên máy dev, chưa có số trên runner; job `critical` mới chưa có run CI nào tại thời điểm viết.
- Tầng `critical` hiện chỉ có hai kiểm vì các kiểm khác của chương trình đã nằm trong job test (chạy lại ở `critical` chỉ
  tăng chi phí). Thêm kiểm mới là thêm một `Check` vào `CHECKS`, kèm hàng ở bảng §3 (test đối chiếu).
- Kiểm "chưa nối" mở lại khi điều kiện ở cột lý do đạt; quyết định thuộc phiên chính (`loop decide`).
