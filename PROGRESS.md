# PROGRESS.md — Khung X-Templates

> Giai đoạn hiện tại: G8 Vận hành & tiến hoá (khung 3.52.0, pha `harden` — D-136) · Cập nhật: 2026-12-29

## Đang làm

- [T-5959](docs/autopilot/PLAN-harden-watch-required.md) theo D-1024 xử lý hai ca dừng sớm sau #1555. [Rà 13 nhóm](docs/ops/AUDIT-REPORT-2026-12-29-watch.md) ở `769b0125`. Chưa ký G7 cho mốc này.

- Đã gộp [T-5958](docs/autopilot/PLAN-harden-watch-draft.md) ở #1555 sau [đợt rà hàng đợi](docs/ops/AUDIT-REPORT-2026-12-29-queues.md). G7 đạt trên `ab28598b` (#1553).

- Đã gộp [FB-018](docs/autopilot/PLAN-harden-fb018.md) và [chờ CPU](docs/autopilot/PLAN-harden-heavy-wait.md). [Đợt trước](docs/ops/AUDIT-REPORT-2026-12-29-delta.md) và [T-5946](research/2026-12-29-gitleaks-main.md) đã có bằng chứng.

- **Tạm dừng mở rộng nâng cấp.** [Lộ trình 90 ngày](ROADMAP.md) và [PLAN T-5941…5946](docs/autopilot/PLAN-harden-owner-2026-12-28.md) theo D-1011, giữ phạm vi [D-1006](docs/autopilot/PLAN-upgrade-2026-12-27.md). [Quét 13 nhóm](docs/ops/AUDIT-REPORT-2026-12-28-full.md) ở `65bd2efa` sau #1534. [Kiểm ghép T-5941…5943](research/2026-12-28-rollback-receipt.md) trên `9832e4a3` sau #1536 và #1537. Đã gộp T-5944 (#1539) và T-5945 (#1540). Trên `33d3ac4c`, `python3 -m unittest tests.test_app_catalog` qua 14 test. Chưa xác nhận hoàn nguyên x-shop hay ký G7. Bản đã phát hành vẫn là 3.52.0.

- [Tra quy trình ngoại tuyến](framework/workflows/README.md) theo D-1003 và D-1004, [ADR-0204](docs/adr/0204-workflow-guides.md). [Đối chiếu 394 việc và 28 hướng dẫn](research/2026-12-27-stored-guides.md). Kiểm truy vấn, bản cài và đường tra cũ bằng `python3 -m unittest tests.test_find tests.test_workflow_catalog tests.test_find_workflow tests.test_skill_routing`. Cần đo thêm với câu hỏi mới ngoài tập đã chỉnh.

- **Rút gọn** (chủ duyệt 2026-12-26): hook mở phiên (ADR-0201) và tệp này xong; đã tách `autonomy-bench` khỏi `scripts/xt.py` (D-994: `perf trial` phải ở lại); ba sổ lớn từ 2.827 còn khoảng 1.020 KB, phần cũ ở tệp lưu trữ cạnh đó. Không tách `guard.py` (ADR-0189).
- **G7 cho 3.52.0** (D-999). Đã gỡ cờ chặn T-5913 (#1496), [rà lại các bản sửa](docs/ops/AUDIT-REPORT-2026-12-27-delta.md) và dời mốc đến `138736ff` (#1506). Hồ sơ ký ở #1507. G7 chấp nhận có hạn 1 đỏ và 19 cam. Chưa đo lại tải.
- [T-5401…5428](docs/ops/DETERMINISTIC-ACCEPTANCE.md): 13/14 bất biến một phần, hạn 2027-01-21.
- Chưa chứng minh hiệu quả: Design-First ([số đo](docs/ops/DESIGN-FIRST-BENCH.md), đường lùi D-880); [chi phí agent](docs/ops/COST-BASELINE.md), chưa biến nào được nâng mặc định (D-804); [D-980](docs/autopilot/PLAN-lean-quality-2026-12-26.md) chưa đo token.

## Tiếp theo
1. Task mở và hạn ở [OPEN-TASKS](docs/autopilot/OPEN-TASKS.md). T-5270 và T-5776 đến hạn 2027-01-10. Đối chiếu [kế hoạch nâng cấp](docs/autopilot/PLAN-upgrade-2026-12-27.md) trước khi mở việc mới.
2. **Nợ audit theo hạn** còn HAR-812 và HAR-849 hạn 2026-12-31. [Đã đo lúc tạo lượt CI](research/2026-12-27-upgrade-ci.md). [T-5932](docs/autopilot/PLAN-harden-scan-debt.md) chờ môi trường được phép so toàn bộ corpus giữa hai bản guard. Tiếp theo là nhóm hạn 2027-01-21 cùng đợt xét lại guard và sandbox (D-331, D-332). Xem [sổ audit](docs/ops/AUDIT-STATUS.md).
3. [Đã đối chiếu 23 nhánh và hai worktree tại 9eef0357](docs/ops/BRANCHES-2026-12-27.md) (D-1017). Khi `xt.py leftovers` báo lại, so SHA và mã blob trước khi làm tiếp. Giữ PowerShell tắt và không mở quyền merge liên repo.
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
- 2026-12-28 · [Rà #1531–1532](docs/ops/AUDIT-REPORT-2026-12-28-upgrade.md) theo D-1010. [Thử x-shop](research/2026-12-28-upgrade-x-shop.md) dừng trước commit, chưa chứng minh hoàn nguyên. Dùng TMPDIR riêng khi chạy cổng. T-5946 chờ môi trường quét lịch sử. Đối chiếu 25 mục leftovers ở báo cáo, giữ hai worktree có tệp riêng.
- 2026-12-28 · #1523–1526 đã gộp đến `d6816d4b`. [T-5936…5938](docs/autopilot/PLAN-harden-delta-2026-12-28.md) theo D-1009 qua 3 Gate và 69 lệnh blueprint. Cây #1527 sau gộp khớp bản đã rà. Mốc mới áp dụng cho ARCH, SEC, CODE, TEST, DOC, XFEAT và HAR.
- 2026-12-27 · #1520 (`a4ef432e`) đã gộp kế hoạch trả nợ, đối soát chi phí và sửa cách xét merge. [T-5930 và T-5931](docs/autopilot/PLAN-harden-workflow-debt.md) kiểm bảng trống, phân biệt “bị mất” với “bí mật” và giữ hai cách đặt dấu “khóa”, “khoá”.
- 2026-12-27 · `main` tại `f9c8495e` (#1518) đã có [phép đo T-3709](research/evidence/guard-compile-cost/result.json). [T-5924](docs/autopilot/PLAN-harden-guard-isolation.md) (D-1005) khôi phục mô-đun và hạn giờ sau khi adapter xét lệnh. `python3 -m unittest tests.test_hook_failure_modes tests.test_hooks` và thứ tự ngược đều qua 106 test. A3 qua cả khi checkout trong `/tmp` (AUD-HAR-926).
- 2026-12-27 · Đã phát hành [v3.52.0](https://github.com/www-donghanhcungban-org/X-Templates/releases/tag/v3.52.0) từ `919b2e9b` (#1507). `python3 scripts/xt.py release-verify --tag v3.52.0` trả 0, attestation hợp lệ.
- 2026-12-26 · `main` tại `5dfd039e` (#1496, T-5913), sau đó #1497 (D-993), #1498 (ADR-0200, phiên mới tự quét việc còn dở), #1499 (ADR-0201), #1500 (D-994, tách `autonomy-bench`), #1501 (dời phần cũ của ba sổ), #1502 (`c7877651`, dọn worktree không còn xoá tệp chưa theo dõi, nợ rà G7), rồi PR của nhánh `fix/guard-log-gate-rows` ([số đo guard và Auto](research/2026-12-26-denials-report.md)). Đã dọn 9 worktree, 10 stash, 30 nhánh cục bộ. Bản mới nhất: 3.51.0.
- **Sandbox**: không commit khi còn lệnh nền chạy trong sandbox, tệp giữ chỗ `.vscode` làm cổng đỏ giả. Chạy cổng với `env -u GIT_SSH_COMMAND`. Bash không ghi được `.claude/skills`, `.claude/hooks`: dùng Edit.
- **Cắt bản**: GO-NO-GO nháp (tệp ngoài tài liệu vào trước mốc) → dời mốc quét, điền `subject` → `loop verify --all` trên `main` mới (squash-merge làm vân tay cũ hết hiệu lực) → `release-sign` đứng một mình (còn `loop defer` chờ người thì agent không ký) → ghi PROGRESS. Gate task cắt bản dùng `release-verify --tag` (D-899). `release-check` chạy ở worktree chính, cần `fetch --unshallow --tags`. Sửa `guard.py` thì `xt_guard_pin.py drop`; trước khi cắt bản chạy `write` với đủ ba bản Python (ADR-0190).
- `/tmp` là tmpfs 7,9 GB: đầy thì `xt.py tmp-clean`. Sao lưu `.autopilot/` trước khi gỡ worktree.
