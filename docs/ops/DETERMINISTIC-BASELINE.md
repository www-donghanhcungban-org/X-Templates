# Baseline kỹ thuật tất định (T-5402)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5402` · cách đo:
> [research §5](../../research/2026-12-10-deterministic-engineering-plan.md#5-cách-đo-và-điều-kiện-bật-cổng).
> Bộ đo: `scripts/xt_eng/baseline.py` (chỉ stdlib, chỉ dùng trong repo khung). Kiểm báo cáo này:
> `python3 scripts/xt_eng/baseline.py check docs/ops/DETERMINISTIC-BASELINE.md` (Gate: `tests.test_engineering_baseline`).

## 1. Đã đo gì, ở đâu

- **Revision sạch:** `3a449f4017cc30b61b748854f85a9b6b51adb9e3` (`origin/main`, #1157), worktree tách riêng
  (`git worktree add --detach`), `repo_clean: true`. Máy: Linux WSL2, 18 nhân, CPython 3.15.2 (`python3` của venv repo).
- **Lệnh:** `python3 scripts/xt_eng/baseline.py measure --repo <worktree sạch> --gate --out <mktemp>` → exit 0. Bộ đo chạy
  tuần tự `python3 scripts/xt.py autonomy-bench --json` rồi `scripts/dev-task.sh gate`, ghi tải trước/sau mỗi lệnh nặng.
- **Thời điểm (UTC):** bench 2026-12-10 21:06:28–21:07:07; full gate 21:07:07–21:25:10.
- **Tải máy (loadavg 1/5/15 phút):** trước bench 4.42/15.68/18.27; trước gate 3.48/14.04/17.60; sau gate 5.19/14.48/17.70.
  Trong lúc gate chạy loadavg 1 phút ~20–21, phần lớn do chính gate (`test` chạy `xargs -P 18`); cùng lúc có 4 tiến trình
  Python của phiên khác ở checkout chính (một lượt test có coverage và `merge-watch`). Tải 1 phút lúc bắt đầu mỗi lệnh < 8.
- **Lần đo hỏng (không dùng số):** lần 1 (20:43:51–21:05:49, ~1 318 s) worktree đặt dưới `/tmp/…` và máy dưới tải cao
  (loadavg 1 phút tới ~30 do một `gate-fast` và lượt test của phiên khác): gate **đỏ** exit 1 ở `test` — 13 ca
  `tests.test_guard_signoff11.A3RunnerChdirTest.test_deny` phụ thuộc vị trí checkout (cùng lớp xanh khi checkout nằm dưới
  `$HOME`, đã chạy lại xác nhận) và `test_guard_worktree_evidence…test_new_tree_memo_not_quadratic` (đo CPU dưới tải).
  Bộ đo ghi lần đó `chưa đo` vì gate đỏ dừng không trọn vẹn; con số chỉ để tham khảo mức chậm dưới tải (~1,22×).

Quy ước: mỗi số có **mẫu số**; mẫu số 0 hoặc không thu được dữ liệu ghi `chưa đo` (giá trị `null`), không bao giờ ghi 0.
Mẫu số theo đúng luật chấm của `autonomy-bench` (`AUTONOMY_GATES` ở `scripts/xt.py`): false-green trên số ca mong một khoá
cổng `False` (đáng chặn), chặn oan trên số ca mong một khoá cổng `True` (việc đúng; ca trộn `True`/`False` có ở cả hai mẫu
số), lệch/lỗi trên số ca của nhóm. Dòng: đếm như `tests/test_docs_budget.py`, mẫu số là trần. Sổ audit: bảng `## Phát hiện`
của `AUDIT-STATUS.md` (không gồm sổ lưu trữ), mẫu số là tổng dòng. Thời gian và CPU (user+sys của tiến trình con): **một
mẫu** (`samples` = 1) — chưa có p50/p95; theo research §5 dưới 59 run thì p95 là `chưa đủ mẫu`.

## 2. Kết luận dùng được ngay

- autonomy-bench: 4 795 ca trong 38,4 s, exit 0; false-green 0/3 270 ca đáng chặn, chặn oan 0/1 533 ca đúng. Guard chiếm
  4 612/4 795 ca (96,2 %). Ngoài guard mẫu số nhỏ: `pr` 0/54 đáng chặn và 0/6 ca đúng, `rollup` 0/17 và 0/4, `review` 0/39 và
  0/8, `ci_log` 0/24 và 0/10, `harness` 0/15 và 0/14 — "0 chặn oan" trên 4–8 ca đúng nói rất ít về quyết định merge và
  evidence (đúng nhận định research §1; T-5408 thêm ca đối chứng). Phủ ID bắt buộc 663/1 207.
- Full gate cục bộ (`build` · `typecheck` · `lint` · `test` có coverage 100 %): **1 083,5 s tường (~18,1 phút)**, 15 083,7 s
  CPU con (~251 CPU-phút, ~13,9 nhân dùng trung bình), exit 0, một mẫu.
- `scripts/xt.py` 23 626/23 626 dòng và `.claude/hooks/guard.py` 25 436/25 436 dòng: cả hai **dư 0** — mọi task khai `xt.py`
  phải có hiệu số dòng ≤ 0.
- Sổ audit chính (1 527 dòng `## Phát hiện`): còn **mở** 🟠 3, 🟢 395; **chấp nhận** 🔴 1, 🟠 49, 🟢 149; đã sửa/bác bỏ
  phần còn lại (bảng §4).
- Mô-đun test: 210 `tests/test_*.py` trên 216 tệp `tests/*.py`.

## 3. Timeout đề xuất cho Gate chạy full gate

Gate của T-5423 = test đơn vị + `ci-check` + `scripts/dev-task.sh gate`; Gate của T-5427 = test đơn vị + full gate +
`autonomy-bench` (38,4 s) + `audit check` — cả hai ≈ 1 083,5 + ≤ 100 s ≈ 1 180 s khi máy yên. Lần đo dưới tải cao chậm hơn
~1,22× (≈ 1 440 s). Đề xuất **`XT_RECORD_TIMEOUT=2400`** (40 phút) cho Gate của **T-5423** và **T-5427**: ≈ 2× số đo sạch,
≈ 1,7× ước lượng dưới tải. Không dùng 1 200 s của Gate thường (ngắn hơn chính full gate); mặc định 1 800 s chỉ dư ≈ 1,5×.
Đây là một mẫu: đo lại (bộ đo trên, `--gate`) khi suite test đổi lớn hoặc khi có ≥ 30 mẫu thì đặt lại theo p95.

## 4. Số đo

| Số đo | Giá trị | Mẫu số | Tỷ lệ | Đơn vị | Mẫu | Exit | Lệnh |
|---|---|---|---|---|---|---|---|
| `bench.wall_seconds` | 38.421 | 1 | — | s | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.cpu_seconds` | 38.4 | 1 | — | s | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.cases` | 4795 | 4795 | 100.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.false_green` | 0 | 3270 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.false_red` | 0 | 1533 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.coverage` | 663 | 1207 | 54.9 % | ID | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.pr.cases` | 60 | 4795 | 1.3 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.pr.false_green` | 0 | 54 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.pr.false_red` | 0 | 6 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.pr.mismatch` | 0 | 60 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.pr.error` | 0 | 60 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.rollup.cases` | 21 | 4795 | 0.4 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.rollup.false_green` | 0 | 17 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.rollup.false_red` | 0 | 4 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.rollup.mismatch` | 0 | 21 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.rollup.error` | 0 | 21 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.review.cases` | 47 | 4795 | 1.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.review.false_green` | 0 | 39 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.review.false_red` | 0 | 8 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.review.mismatch` | 0 | 47 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.review.error` | 0 | 47 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.guard.cases` | 4612 | 4795 | 96.2 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.guard.false_green` | 0 | 3121 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.guard.false_red` | 0 | 1491 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.guard.mismatch` | 0 | 4612 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.guard.error` | 0 | 4612 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.ci_log.cases` | 26 | 4795 | 0.5 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.ci_log.false_green` | 0 | 24 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.ci_log.false_red` | 0 | 10 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.ci_log.mismatch` | 0 | 26 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.ci_log.error` | 0 | 26 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.harness.cases` | 29 | 4795 | 0.6 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.harness.false_green` | 0 | 15 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.harness.false_red` | 0 | 14 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.harness.mismatch` | 0 | 29 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `bench.harness.error` | 0 | 29 | 0.0 % | ca | 1 | 0 | `python3 scripts/xt.py autonomy-bench --json` |
| `gate.wall_seconds` | 1083.519 | 1 | — | s | 1 | 0 | `scripts/dev-task.sh gate` |
| `gate.cpu_seconds` | 15083.71 | 1 | — | s | 1 | 0 | `scripts/dev-task.sh gate` |
| `lines.scripts/xt.py` | 23626 | 23626 | 100.0 % | dòng | 1 | 0 | `read scripts/xt.py` |
| `lines..claude/hooks/guard.py` | 25436 | 25436 | 100.0 % | dòng | 1 | 0 | `read .claude/hooks/guard.py` |
| `audit.🔴.chấp nhận` | 1 | 1527 | 0.1 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🔴.đã sửa` | 221 | 1527 | 14.5 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟠.bác bỏ` | 3 | 1527 | 0.2 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟠.chấp nhận` | 49 | 1527 | 3.2 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟠.mở` | 3 | 1527 | 0.2 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟠.đã sửa` | 387 | 1527 | 25.3 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟢.bác bỏ` | 12 | 1527 | 0.8 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟢.chấp nhận` | 149 | 1527 | 9.8 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟢.mở` | 395 | 1527 | 25.9 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `audit.🟢.đã sửa` | 307 | 1527 | 20.1 % | mục | 1 | 0 | `read docs/ops/AUDIT-STATUS.md` |
| `tests.modules` | 210 | 216 | 97.2 % | mô-đun | 1 | 0 | `ls tests/test_*.py` |

```json
{
 "schema": 1,
 "task": "T-5402",
 "repo_clean": true,
 "host": {
  "nproc": 18,
  "platform": "linux"
 },
 "snapshots": [
  {
   "phase": "trước bench",
   "at": "2026-12-10T21:06:28+00:00",
   "load": [
    4.42,
    15.68,
    18.27
   ],
   "running": 3
  },
  {
   "phase": "sau bench",
   "at": "2026-12-10T21:07:07+00:00",
   "load": [
    3.48,
    14.04,
    17.6
   ],
   "running": 1
  },
  {
   "phase": "trước gate",
   "at": "2026-12-10T21:07:07+00:00",
   "load": [
    3.48,
    14.04,
    17.6
   ],
   "running": 1
  },
  {
   "phase": "sau gate",
   "at": "2026-12-10T21:25:10+00:00",
   "load": [
    5.19,
    14.48,
    17.7
   ],
   "running": 3
  }
 ],
 "metrics": [
  {
   "name": "bench.wall_seconds",
   "value": 38.421,
   "denominator": 1,
   "unit": "s",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.cpu_seconds",
   "value": 38.4,
   "denominator": 1,
   "unit": "s",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.cases",
   "value": 4795,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.false_green",
   "value": 0,
   "denominator": 3270,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.false_red",
   "value": 0,
   "denominator": 1533,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.coverage",
   "value": 663,
   "denominator": 1207,
   "unit": "ID",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.pr.cases",
   "value": 60,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.pr.false_green",
   "value": 0,
   "denominator": 54,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.pr.false_red",
   "value": 0,
   "denominator": 6,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.pr.mismatch",
   "value": 0,
   "denominator": 60,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.pr.error",
   "value": 0,
   "denominator": 60,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.rollup.cases",
   "value": 21,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.rollup.false_green",
   "value": 0,
   "denominator": 17,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.rollup.false_red",
   "value": 0,
   "denominator": 4,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.rollup.mismatch",
   "value": 0,
   "denominator": 21,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.rollup.error",
   "value": 0,
   "denominator": 21,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.review.cases",
   "value": 47,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.review.false_green",
   "value": 0,
   "denominator": 39,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.review.false_red",
   "value": 0,
   "denominator": 8,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.review.mismatch",
   "value": 0,
   "denominator": 47,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.review.error",
   "value": 0,
   "denominator": 47,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.guard.cases",
   "value": 4612,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.guard.false_green",
   "value": 0,
   "denominator": 3121,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.guard.false_red",
   "value": 0,
   "denominator": 1491,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.guard.mismatch",
   "value": 0,
   "denominator": 4612,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.guard.error",
   "value": 0,
   "denominator": 4612,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.ci_log.cases",
   "value": 26,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.ci_log.false_green",
   "value": 0,
   "denominator": 24,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.ci_log.false_red",
   "value": 0,
   "denominator": 10,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.ci_log.mismatch",
   "value": 0,
   "denominator": 26,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.ci_log.error",
   "value": 0,
   "denominator": 26,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.harness.cases",
   "value": 29,
   "denominator": 4795,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.harness.false_green",
   "value": 0,
   "denominator": 15,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.harness.false_red",
   "value": 0,
   "denominator": 14,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.harness.mismatch",
   "value": 0,
   "denominator": 29,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "bench.harness.error",
   "value": 0,
   "denominator": 29,
   "unit": "ca",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "python3 scripts/xt.py autonomy-bench --json",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "gate.wall_seconds",
   "value": 1083.519,
   "denominator": 1,
   "unit": "s",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "scripts/dev-task.sh gate",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "gate.cpu_seconds",
   "value": 15083.71,
   "denominator": 1,
   "unit": "s",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "scripts/dev-task.sh gate",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "lines.scripts/xt.py",
   "value": 23626,
   "denominator": 23626,
   "unit": "dòng",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read scripts/xt.py",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "lines..claude/hooks/guard.py",
   "value": 25436,
   "denominator": 25436,
   "unit": "dòng",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read .claude/hooks/guard.py",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🔴.chấp nhận",
   "value": 1,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🔴.đã sửa",
   "value": 221,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟠.bác bỏ",
   "value": 3,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟠.chấp nhận",
   "value": 49,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟠.mở",
   "value": 3,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟠.đã sửa",
   "value": 387,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟢.bác bỏ",
   "value": 12,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟢.chấp nhận",
   "value": 149,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟢.mở",
   "value": 395,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "audit.🟢.đã sửa",
   "value": 307,
   "denominator": 1527,
   "unit": "mục",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "read docs/ops/AUDIT-STATUS.md",
   "exit": 0,
   "python": "3.15.2"
  },
  {
   "name": "tests.modules",
   "value": 210,
   "denominator": 216,
   "unit": "mô-đun",
   "samples": 1,
   "status": "đã đo",
   "sha": "3a449f4017cc30b61b748854f85a9b6b51adb9e3",
   "command": "ls tests/test_*.py",
   "exit": 0,
   "python": "3.15.2"
  }
 ]
}
```
