# PROGRESS.md — Khung X-Templates

> Giai đoạn hiện tại: G8 Vận hành & tiến hoá (khung 3.51.0, pha `harden` — D-136) · Cập nhật: 2026-12-26

## Đang làm

- [D-980](docs/autopilot/PLAN-lean-quality-2026-12-26.md) chưa đo token. [D-983](docs/ops/PROCESS-TRIAL.md) T-5904 chờ D7/D30, chưa mở rộng.
- **Design-First** (ADR-0168, ADR-0169, D-865…D-882; xong 38/39): **mặc định theo chủ** (D-876, D-881), hiệu quả **chưa chứng minh**: [vòng 2](docs/ops/DESIGN-FIRST-BENCH.md) sáu cặp, E1/E2/E3 không đạt, chi phí xây ×1,95 (D-880, đường lùi ở đó); ~85/85 USD (D-877): [PLAN](docs/autopilot/PLAN-design-first-product-factory.md).
- **Chia tải CPU** (T-5335, T-5338, T-5339; ADR-0163, ADR-0164): `loop verify` chạy Gate song song, mỗi nhân một ô dùng chung giữa mọi tiến trình/phiên (`scripts/xt_slots.py`, `XT_SLOTS`), cổng commit và lệnh test nặng cũng giữ ô; Gate nhiễu chạy lại độc quyền. Chia nhỏ nhóm Gate guard: AUD-HAR-929 (D-794).
- **Chương trình chi phí agent** ([PLAN-cost](docs/autopilot/PLAN-cost-efficiency-2026-12-11.md), D-789…D-804): T-5501…T-5511 xong phần dựng (nhập usage, baseline và KPI `docs/ops/COST-BASELINE.md` 8,75 USD/task đến 20/12 (D-911), bộ phân loại tầng, tín hiệu tiến triển `XT_PROGRESS_SIGNALS=observe`, `scripts/xt_toil.py`, `paired_bench.py`). `maxTurns` giữ nguyên (D-790). **Chưa biến nào được nâng mặc định** (D-804); CE-07 **đóng defer** (D-889): `paired_bench` chưa có đường chạy thật (D-802), D-849 chỉ cấp ngân sách (trần 150, tuyệt đối 200 USD); 0 USD đã tiêu.
- [T-5401…5428](docs/ops/DETERMINISTIC-ACCEPTANCE.md) còn 13/14 bất biến một phần, hạn 2027-01-21. Chờ audit và ký harden. [XCE](docs/ops/XCE-OFFLINE.md) dừng P1/P2 theo D-852/853, chủ duyệt mới mở lại.
- Còn mở: T-5760 (đếm `UNK` thật của [session-check](docs/specs/SPEC-session-check.md) §5, cần phiên thật, chờ người); T-5286 (socat/sandbox, sudo), T-5275 cần người. T-5770 xong (D-900): [số đo dhcb](research/2026-12-19-dhcb-3.46.0-apply.md), `doctor` 0→1 lỗi, CI 3 job đỏ (1063 quote Prettier, 1064 `.xtemplates-new`). Đích ([registry](docs/ops/registry.json)): T-5874 ghim dhcb và xboss, T-5875 thử X-Enterprise (D-985); X-Scanner 3.29.0 (D-609), X-Agents loại (D-610).

## Tiếp theo
0. **Hoãn có chủ ý (D-859, D-860):** lô `guard.py` kế (AUD-SEC-1044 và 7 hàng hạn 2027-01-21: AUD-HAR-170/186/177/488, AUD-SEC-343/345/348; máy hoá luật `pgrep -f`); T-5275 `blockWritesOutsideWorkingDirectories` (thử trên máy thật, installer chưa gộp khoá này); self-test cách ly XT-H-165; LOOP-HARNESS-031; AUD-SEC-1026 (`invisible-chars` chưa quét Hangul filler và variation selectors, cần D-NNN); câu "mở rộng BASE-GATE-017" cũ ở một ghi chú nghiên cứu.
1. Cắt bản: vân tay cây gắn SHA `HEAD` nên squash-merge làm `loop verify --all` hết hiệu lực — chạy lại trên `main` mới trước `release-sign`; `/tmp` là tmpfs 7,9 GB, thư mục `.claude/worktrees` phình (test chép cả cây) làm cổng commit hết chỗ — dọn bằng `xt.py tmp-clean`, gỡ worktree sạch.
2. CE-07 defer (D-889): T-5511 và T-5425 (D-845) chờ số paired thật, chỉ mở lại khi có quyết định dựng bộ chạy thật.
3. **Hạn**: `chấp nhận` hết hạn 12-15/12-31 đã xử lý (D-860, D-862); 2027-01-20 (7 hàng 🟢); **2027-01-21** (AUD-HAR-927/929, xét lại guard, sandbox Bash opt-in D-331/D-332, AUD-SEC-406/931/943/955/965). Chờ người: T-5275, T-5269/5270 (≥ 2026-12-18), T-5218, T-4007, `XT_STEWARD_TOKEN`, Dependabot security updates (RUNBOOK-PR-STEWARD §1).
4. Giữ cổng: C901 ≤ 10, `mypy --strict`, coverage dòng + nhánh 100 %, `changelog-check`, trần byte (ADR-0043); `scripts/xt.py` 21.265 dòng, đúng trần (mã mới ở mô-đun riêng); không `noqa`/`type: ignore`/pragma; nới trần chỉ bằng ADR.

## Quyết định
> Chi tiết ở `docs/adr/` và `docs/autopilot/DECISIONS.md` (D-NNN); ở đây chỉ giữ điều chưa có nhà khác.
- **D-794** giữ Gate của task guard đã tick (sửa cổng làm mất bằng chứng), ghi đề xuất chia nhỏ thành nợ; **D-795** ngân sách CE-07/CE-08 (150 USD, cohort 8 task, mặc định giữ cũ; **D-811** hạ còn 50 USD, pilot 2 task × 1 biến); **D-796…D-799, D-801, D-803** chấp nhận lựa chọn của executor (đếm task theo tick PLAN, Kiểm `LOOP-ORCH-002` mới, xt_toil, tier_report, đồ thị import, lịch benchmark); **D-800** đã bị **D-802** thay: ký trước, chương trình tất định sau; **D-804** không nâng mặc định biến nào; **D-805** cắt 3.40.0.
- D-752/753 (session-check, sandbox hướng 1, chưa bật), **D-754** (perm-check chỉ đọc; agent không ghi `~/.claude`/`autoMode`, ADR-0127), **D-756** (rollback canary thủ công ghi lý do `manual`).
- Khung = thư viện yêu cầu có ID + ghép blueprint + máy kiểm "xong" (ADR-0001); hook fail-open về luồng, fail-closed về hành động nguy hiểm (ADR-0002). CPython ≥ 3.13, CI 3.15.2 (ADR-0094); PROGRESS chỉ ghi SHA trên `main` (squash-merge). Commit/PR không ghi tên model hay URL phiên (LOOP-HARNESS-027). Autopilot tự duyệt (ADR-0008), một phiên (ADR-0009); merge ghim head; D-780: không review từng PR, ngoại lệ PR cực kỳ quan trọng (D-781).
- **Vận hành đã học**: trước khi mở PR chạy ba phép blueprint hay làm CI đỏ — `git grep` `BASE-DATA-006` (`fromtimestamp(int(x))` khớp regex, gán biến trước), `BASE-GATE-003` (không `type: ignore`/`noqa` kể cả ở test), `BASE-CFG-003` (biến `XT_*` mới phải có trong README); mô-đun `framework/` không liên kết tới `docs/ops/`. Gộp main bằng `xt_toil.py merge-main` (tự gỡ CHANGELOG hai phía dòng đơn, từ chối DECISIONS) và đóng dấu nhóm bằng `xt_toil.py audit-restamp`. GO-NO-GO sửa bằng Write nguyên tệp (guard chặn Edit), ký bằng một lệnh `release-sign` đơn. Phụ thuộc gián tiếp dính CVE làm `pack-npm-audit` đỏ: ghim bản vá đủ tuổi bằng `overrides`; không `pnpm install` trong cây template. Sổ quyết định chỉ sửa bằng Edit/`loop decide`; lệnh Bash chia nhỏ, `git commit` ở lệnh riêng; chờ việc nền bằng vòng có giới hạn, không `sleep` dài hay `pgrep -f`.

## Bàn giao phiên
- 2026-12-26 · `main` tại `1cd6efef`. [Kế hoạch củng cố bằng chứng](docs/autopilot/PLAN-harden-evidence-2026-12-26.md) đã merge T-5908…T-5911 (#1491…#1494). T-5912 đi cùng bản ghi này, kiểm SIGTERM lặp khi đang đóng pool. G7 còn chờ rà và ký. T-5904 chờ dữ liệu D7/D30.
- #1486…#1490 · [Số đo](docs/ops/TARGETS.md), tách lệnh, giữ D-985/986, sửa dọn nhánh (D-987). Chỉ làm trong X-Templates.

| PR merge trong 7 ngày (từ 2026-12-19) | Giá trị |
|---|---|
| PR đã merge | 153 |
| Lead time mở → merge (trung vị · P95) | 0.31 giờ · 2.17 giờ |
| Run CI `pull_request` mỗi PR (trung vị · P95 · tổng) | 2 · 5 · 384 |
| Run `failure` · `cancelled` (tỉ lệ) | 64 · 155 (57%) |
| PR làn chuẩn (`xt-standard-lane`) | 0 |
| PR revert | 0 |
| Push (head SHA riêng biệt) mỗi PR (trung vị · P95 · tổng) | 1 · 3 · 233 |
| PR xanh ngay lần push đầu | 8/153 (5%) |
| Run `cancelled` cùng SHA với run khác | 145 |

- T-5859 còn nợ AUD-HAR-627.
- 2026-12-25 · SHA `main` trước PR ký: `c00be5dc` (#1456). **3.51.0** (D-969) chờ chủ repo ký [GO-NO-GO](docs/ops/GO-NO-GO-2026-12-25-v3.51.0.md) §5. Sau đó theo [PLAN ít mã hơn](docs/autopilot/PLAN-less-code-2026-12-25.md) (D-968): T-5851 bật `reuse-check` ở dự án web, T-5853 thử `--layout artifact` ở một dự án thật.
- 2026-12-24 · **3.50.0 phát hành** (#1446, #1447), chủ repo ký. Sau đó: ghép blueprint cho tám dự án (D-964), hai lỗ guard ở nhánh `fix/guard-350-links`, `fix/guard-350-orange` (D-967).
- 2026-12-24 · **[PLAN nâng cấp](docs/autopilot/PLAN-comprehensive-upgrade-2026-12-23.md) đã nghiệm thu** (#1408…#1440). Chưa đạt: phút máy CI giảm 25 %, `--help` ≤ 250 ms (D-963). Sửa `guard.py` thì `xt_guard_pin.py drop`; trước khi cắt bản chạy `write` với đủ ba bản Python (ADR-0190).
- 2026-12-23 · **3.49.0 phát hành** (thẻ `v3.49.0`, #1406); nợ sổ audit (D-936) do PLAN nâng cấp làm (D-937).
- 2026-12-23 · **3.48.0 phát hành** (#1401). `/review` viết lại (D-934), cần ca mới để đo. Trong sandbox: chạy cổng với `env -u GIT_SSH_COMMAND`; gộp `main` có đổi `.claude/hooks` thì làm ở clone trong `$TMPDIR`.
- 2026-12-20 · **3.47.0 phát hành** (thẻ `v3.47.0` ở `fbaefc1d`, #1341…#1346, D-907…909): T-5760 là nợ AUD-HAR-1067; sao lưu `.autopilot/` trước khi gỡ worktree. [PLAN-measure](docs/autopilot/PLAN-measure-2026-12-19.md) (D-904): còn T-5775/5776 (dữ liệu), T-5781 xong (chưa có ID 3D) và T-5777…5780 (D-916). D-903 giữ `merge-watch` chỉ đọc. Cần người quyết: dhcb#1599 (nháp) merge hay đóng.
- Cắt bản: cắt bản kèm GO-NO-GO nháp → (tệp ngoài tài liệu như PLAN phải vào trước mốc) → dời mốc quét, điền `subject` → agent ký (`release-sign` đứng một mình, không `cd &&`; còn `loop defer` chờ người thì agent không ký) → ghi PROGRESS. Gate task cắt bản dùng `release-verify --tag` (D-899), không `release-check` (tự khoá `verify --all`). `release-tag.yml` gắn thẻ khi PR ký merge. Container mới: `scripts/dev-task.sh setup`; `release-check` chạy ở worktree chính (nơi có sổ máy), G7 cần `fetch --unshallow --tags`.
