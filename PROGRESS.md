# PROGRESS.md — Khung X-Templates

> Giai đoạn hiện tại: G8 Vận hành & tiến hoá (khung 3.53.0, pha `harden` — D-136) · Cập nhật: 2027-01-01

## Đang làm

- [Kế hoạch dồn sức cho chu trình x-shop](docs/autopilot/PLAN-harden-focus-2027-01-01.md) đã duyệt (D-1047), T-5982 đã quyết (D-1048…D-1050), thứ tự theo [phân loại mục xanh](docs/ops/AUDIT-TRIAGE-2027-01-01.md). Xong T-5977, T-5978, T-5981, T-5983, bỏ T-5979. [T-5980](research/2027-01-01-x-shop-cycle.md): một bản sao x-shop đủ chu trình với v3.53.0.

- Sau #1589 (`4f0865ae`), [sổ rà G7](docs/ops/AUDIT-REPORT-2026-12-31-delta.md) ghi nhận bảy nhóm tới `f5d2fd5c`. Còn 260 xanh mở. Đã chấp nhận 1 đỏ, 15 cam và 33 xanh. Tiếp tục rà thay đổi sau mốc này trước khi ký G7. AUD-TEST-160 và 161 đã có trên `main`.

- HAR-618 đã sửa qua #1575 và #1577 theo [ADR-0210](docs/adr/0210-ci-evidence.md), D-1038. Khi không có check bắt buộc, chỉ job kiểm mã đã khai ở nhánh đích mới được tính. Hai ca G4 trả `human`. Sổ audit còn 285 xanh mở và 1 đỏ, 16 cam, 33 xanh đã chấp nhận. Chưa phát hành thay đổi. Trước nâng cấp, xem [hướng dẫn chọn job](framework/11-autonomous-loop/stop-points-and-escalation.md#chọn-job-kiểm-mã).

- [Rà lại cả 19 mục đỏ và cam](docs/ops/AUDIT-REPORT-2026-12-30-recheck.md) sau #1571 (`3282dd6c`). HAR-392 đã chốt thiết kế ở [ADR-0209](docs/adr/0209-issue-intake.md), chưa bật F-113. Còn 1 đỏ, 17 cam và 294 xanh mở. HAR-622 qua 9 ca Git Bash thật, thiếu tên ngắn 8.3 ở kho tạm.

- Trả nợ sau #1568 (`6c5282d1`). Đối chiếu 11 mục tài liệu với lệnh, kiểm thử và lịch sử sửa. Còn 294 mục xanh mở, 1 đỏ và 18 cam chấp nhận có hạn. HAR-479 đã có bước cảnh báo ở #1569, còn bước đổi mặc định theo D-551.

- [G7 v3.53.0](docs/ops/GO-NO-GO-2026-12-30-v3.53.0.md) đã ký và phát hành tại `0114cb11` (#1567, D-1033). Đầu kỳ trả nợ có 1 đỏ và 18 cam đã chấp nhận, 306 xanh mở. Sổ PLAN có 22 việc làm và 26 việc hoãn. HAR-1111 (D-1034) đã qua 34 test trong `tests.test_postmerge`. Chưa xác nhận hoàn nguyên x-shop.

- [Trả nợ](docs/autopilot/PLAN-harden-debt-2026-12-30.md) theo D-1025. T-5960 ở #1558. [T-5961](docs/autopilot/PLAN-harden-tool-parity.md) ở #1559, bảy cấu hình còn cần phiên thật. [T-5962](docs/autopilot/PLAN-harden-support-sources.md) còn 28 nguồn hạn hỗ trợ và 114 nguồn luật quá hạn.

- Đã gộp T-5958 và T-5959 ở #1555–1556. [Đối chiếu](docs/ops/AUDIT-REPORT-2026-12-29-watch.md) ở #1557, đã kiểm lại HAR-812.

- Đã gộp [FB-018](docs/autopilot/PLAN-harden-fb018.md) và [chờ CPU](docs/autopilot/PLAN-harden-heavy-wait.md). [Đợt trước](docs/ops/AUDIT-REPORT-2026-12-29-delta.md) và [T-5946](research/2026-12-29-gitleaks-main.md) đã có bằng chứng.

- **Tạm dừng mở rộng nâng cấp.** [Lộ trình 90 ngày](ROADMAP.md) và [PLAN T-5941…5946](docs/autopilot/PLAN-harden-owner-2026-12-28.md) theo D-1011, giữ phạm vi [D-1006](docs/autopilot/PLAN-upgrade-2026-12-27.md). [Quét 13 nhóm](docs/ops/AUDIT-REPORT-2026-12-28-full.md) ở `65bd2efa` sau #1534. [Kiểm ghép T-5941…5943](research/2026-12-28-rollback-receipt.md) trên `9832e4a3` sau #1536 và #1537. Đã gộp T-5944 (#1539) và T-5945 (#1540). Trên `33d3ac4c`, `python3 -m unittest tests.test_app_catalog` qua 14 test.

- [Tra quy trình ngoại tuyến](framework/workflows/README.md) theo D-1003 và D-1004, [ADR-0204](docs/adr/0204-workflow-guides.md). [Đối chiếu 394 việc và 28 hướng dẫn](research/2026-12-27-stored-guides.md). Kiểm truy vấn, bản cài và đường tra cũ bằng `python3 -m unittest tests.test_find tests.test_workflow_catalog tests.test_find_workflow tests.test_skill_routing`. Cần đo thêm với câu hỏi mới ngoài tập đã chỉnh.

- **Rút gọn** (chủ duyệt 2026-12-26): hook mở phiên (ADR-0201) và tệp này xong; đã tách `autonomy-bench` khỏi `scripts/xt.py` (D-994: `perf trial` phải ở lại); ba sổ lớn từ 2.827 còn khoảng 1.020 KB, phần cũ ở tệp lưu trữ cạnh đó. Không tách `guard.py` (ADR-0189).
- [T-5401…5428](docs/ops/DETERMINISTIC-ACCEPTANCE.md): 13/14 bất biến một phần, hạn 2027-01-21.
- Chưa chứng minh hiệu quả: Design-First ([số đo](docs/ops/DESIGN-FIRST-BENCH.md), đường lùi D-880); [chi phí agent](docs/ops/COST-BASELINE.md), chưa biến nào được nâng mặc định (D-804); [D-980](docs/autopilot/PLAN-lean-quality-2026-12-26.md) chưa đo token.

## Tiếp theo
1. [Task và hạn](docs/autopilot/OPEN-TASKS.md) · T-5270, T-5776 trước 10/01. Giữ [D-1006](docs/autopilot/PLAN-upgrade-2026-12-27.md). [PLAN UI](docs/autopilot/PLAN-harden-ui-quality.md) xong T-5969…5974 và T-5976 (#1609). Ưu tiên T-5975 (chưa thử trình đọc màn hình). Nối T-5984…5991 ở §3.1 theo D-1051…1053 (#1610), bắt đầu bằng màu và đối chứng giao diện rập khuôn.
2. **Nợ audit theo hạn** đã đối chiếu [T-5932](research/2026-12-31-guard-parity.md) cho HAR-849. Tiếp theo là nhóm hạn 2027-01-21 cùng đợt xét lại guard và sandbox (D-331, D-332). Xem [sổ audit](docs/ops/AUDIT-STATUS.md).
3. [Mốc đối chiếu cũ tại 3ae10eca](docs/ops/BRANCHES-2026-12-27.md) (D-1017). Ngày 30/12 sau dọn nhánh cục bộ, `xt.py leftovers` báo 29 mục gồm 8 worktree và 21 nhánh từ xa. Giữ bản nháp, so SHA và mã blob trước khi làm tiếp. Giữ PowerShell tắt và không mở quyền merge liên repo.
4. Hoãn có chủ ý (D-859, D-860) gồm self-test cách ly XT-H-165, LOOP-HARNESS-031, AUD-SEC-1026. CE-07 đóng (D-889).
5. **Chờ người**: T-5275, T-5286, T-5760, T-5218, T-4007, T-5875, `XT_STEWARD_TOKEN`, Dependabot security updates (RUNBOOK-PR-STEWARD §1), dhcb#1599. T-5904 chờ số D7/D30 ([thử nghiệm](docs/ops/PROCESS-TRIAL.md)).
6. Giữ cổng: C901 ≤ 10, `mypy --strict`, coverage 100 %, trần byte (ADR-0043); `scripts/xt.py` không quá 20.709 dòng; không `noqa`/`type: ignore`/pragma.

## Quyết định
> Chi tiết ở `docs/adr/` và `docs/autopilot/DECISIONS.md` (D-NNN); ở đây chỉ giữ điều chưa có nhà khác.
- **D-794** giữ Gate của task guard đã tick (sửa cổng làm mất bằng chứng), ghi đề xuất chia nhỏ thành nợ; **D-795** ngân sách CE-07/CE-08 (150 USD, cohort 8 task, mặc định giữ cũ; **D-811** hạ còn 50 USD, pilot 2 task × 1 biến); **D-796…D-799, D-801, D-803** chấp nhận lựa chọn của executor (đếm task theo tick PLAN, Kiểm `LOOP-ORCH-002` mới, xt_toil, tier_report, đồ thị import, lịch benchmark); **D-800** đã bị **D-802** thay: ký trước, chương trình tất định sau; **D-804** không nâng mặc định biến nào; **D-805** cắt 3.40.0.
- D-752/753 (session-check, sandbox hướng 1, chưa bật), **D-754** (perm-check chỉ đọc; agent không ghi `~/.claude`/`autoMode`, ADR-0127), **D-756** (rollback canary thủ công ghi lý do `manual`).
- Khung = thư viện yêu cầu có ID + ghép blueprint + máy kiểm "xong" (ADR-0001); hook fail-open về luồng, fail-closed về hành động nguy hiểm (ADR-0002). CPython ≥ 3.13, CI 3.15.2 (ADR-0094); PROGRESS chỉ ghi SHA trên `main` (squash-merge). Commit/PR không ghi tên model hay URL phiên (LOOP-HARNESS-027). Autopilot tự duyệt (ADR-0008), một phiên (ADR-0009); merge ghim head; D-780: không review từng PR, ngoại lệ PR cực kỳ quan trọng (D-781).
- **Vận hành đã học**: trước khi mở PR chạy ba phép blueprint hay làm CI đỏ — `git grep` `BASE-DATA-006` (`fromtimestamp(int(x))` khớp regex, gán biến trước), `BASE-GATE-003` (không `type: ignore`/`noqa` kể cả ở test), `BASE-CFG-003` (biến `XT_*` mới phải có trong README); mô-đun `framework/` không liên kết tới `docs/ops/`. Gộp main bằng `xt_toil.py merge-main` (tự gỡ CHANGELOG hai phía dòng đơn, từ chối DECISIONS) và đóng dấu nhóm bằng `xt_toil.py audit-restamp`. GO-NO-GO sửa bằng Write nguyên tệp (guard chặn Edit), ký bằng một lệnh `release-sign` đơn. Phụ thuộc gián tiếp dính CVE làm `pack-npm-audit` đỏ: ghim bản vá đủ tuổi bằng `overrides`; không `pnpm install` trong cây template. Sổ quyết định chỉ sửa bằng Edit/`loop decide`; lệnh Bash chia nhỏ, `git commit` ở lệnh riêng; chờ việc nền bằng vòng có giới hạn, không `sleep` dài hay `pgrep -f`.

## Bàn giao phiên
- 2026-12-30 · `main` tại `0114cb11` (#1567). [Thử x-shop](research/2026-12-28-upgrade-x-shop.md) dừng trước commit. Giữ nguyên hook và dùng TMPDIR riêng khi kiểm lại. Xem [lịch sử](CHANGELOG.md) và [số đo guard](research/2026-12-26-denials-report.md).
- **Sandbox**: không commit khi còn lệnh nền chạy trong sandbox, tệp giữ chỗ `.vscode` làm cổng đỏ giả. Chạy cổng với `env -u GIT_SSH_COMMAND`. Bash không ghi được `.claude/skills`, `.claude/hooks`: dùng Edit.
- **Cắt bản**: GO-NO-GO nháp (tệp ngoài tài liệu vào trước mốc) → dời mốc quét, điền `subject` → `loop verify --all` trên `main` mới (squash-merge làm vân tay cũ hết hiệu lực) → `release-sign` đứng một mình (còn `loop defer` chờ người thì agent không ký) → ghi PROGRESS. Gate task cắt bản dùng `release-verify --tag` (D-899). `release-check` chạy ở worktree chính, cần `fetch --unshallow --tags`. Sửa `guard.py` thì `xt_guard_pin.py drop`; trước khi cắt bản chạy `write` với đủ ba bản Python (ADR-0190).
- `/tmp` là tmpfs 7,9 GB: đầy thì `xt.py tmp-clean`. Sao lưu `.autopilot/` trước khi gỡ worktree.
