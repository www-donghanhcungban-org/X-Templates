# OPEN-TASKS: sổ đối soát task mở của các PLAN

> Mỗi task mở của mọi `docs/autopilot/PLAN-*.md` có đúng một hàng (PLAN nâng cấp đang chạy không tính). Lập 2026-12-23
> (T-5796). Máy giữ: `python3 scripts/xt_plan_open.py --check`; liệt kê kèm tuổi: `python3 scripts/xt_plan_open.py`.

- **Nhóm:** `làm` (còn sống, có hạn) · `hoãn` (còn sống, chờ người chặn; hạn là ngày xét lại) · `bỏ` (không làm; PLAN
  ghi `[~]` kèm `— Bỏ:`, hàng ở lại làm dấu vết, không cần hạn).
- **Người chặn:** `không`, `chủ` (chủ dự án) hoặc ID task phải xong trước.
- Tick hay bỏ một task thì sửa hàng của nó trong cùng commit; PLAN mới có task chưa xong thì thêm hàng.

| ID | PLAN | Nhóm | Hạn | Người chặn | Lý do |
|---|---|---|---|---|---|
| T-1690 | [PLAN-3.11-audit-delta.md](../archive/autopilot/PLAN-3.11-audit-delta.md) | bỏ | - | không | đợt audit 3.11 đã bị các đợt sau thay; sổ quét tới a1d756dc |
| T-1691 | [PLAN-3.11-audit-delta.md](../archive/autopilot/PLAN-3.11-audit-delta.md) | bỏ | - | không | 3.49.0 đã ký GO và phát hành (#1406) |
| T-1745 | [PLAN-3.12-lean.md](../archive/autopilot/PLAN-3.12-lean.md) | bỏ | - | không | bản 3.11.1 đã cũ; đích trong `docs/ops/registry.json` ở 3.29.0 tới 3.48.0 |
| T-1834 | [PLAN-3.13-next-level.md](PLAN-3.13-next-level.md) | hoãn | 2027-02-12 | chủ | `merge-gate.yml` còn trong cây; chủ phải gỡ context khỏi ruleset sống trước |
| T-5221 | [PLAN-aef-2026-11-29.md](PLAN-aef-2026-11-29.md) | hoãn | 2027-03-05 | T-5218 | chưa có `docs/specs/SPEC-placement.md`; cần số cohort của T-5218 |
| T-5275 | [PLAN-auto-mode-2026-12-04.md](PLAN-auto-mode-2026-12-04.md) | hoãn | 2027-02-19 | chủ | phải thử trên máy thật (D-860, PROGRESS §Tiếp theo) |
| T-5269 | [PLAN-auto-mode-2026-12-04.md](PLAN-auto-mode-2026-12-04.md) | làm | 2027-01-10 | không | mốc 14 ngày đã qua; sổ từ chối thật ở checkout chính trong WSL; chưa có báo cáo trong `research/` |
| T-5270 | [PLAN-auto-mode-2026-12-04.md](PLAN-auto-mode-2026-12-04.md) | làm | 2027-01-10 | không | mới làm một phần (`research/2026-12-05-auto-mode-first-runs.md`) |
| T-5523 | [PLAN-context-retrieval-2026-12-11.md](PLAN-context-retrieval-2026-12-11.md) | hoãn | 2027-03-31 | chủ | D-853 defer; chỉ mở lại khi có ranker cấp block do chủ duyệt hoặc bộ dữ liệu mới |
| T-5518 | [PLAN-context-retrieval-2026-12-11.md](PLAN-context-retrieval-2026-12-11.md) | hoãn | 2027-03-31 | chủ | D-852, D-853: dừng P1/P2; điều kiện mở lại như T-5523 |
| T-5519 | [PLAN-context-retrieval-2026-12-11.md](PLAN-context-retrieval-2026-12-11.md) | hoãn | 2027-03-31 | chủ | D-853 defer; điều kiện mở lại như T-5523 |
| T-5520 | [PLAN-context-retrieval-2026-12-11.md](PLAN-context-retrieval-2026-12-11.md) | hoãn | 2027-03-31 | chủ | D-853 defer; ranker cấp block này cần chủ duyệt |
| T-5521 | [PLAN-context-retrieval-2026-12-11.md](PLAN-context-retrieval-2026-12-11.md) | hoãn | 2027-03-31 | chủ | D-853 defer; không mở pilot trả phí |
| T-5522 | [PLAN-context-retrieval-2026-12-11.md](PLAN-context-retrieval-2026-12-11.md) | hoãn | 2027-03-31 | chủ | D-853 defer; đi sau pilot của T-5521 |
| T-5213 | [PLAN-eval-ceiling-2026-11-29.md](../archive/autopilot/PLAN-eval-ceiling-2026-11-29.md) | bỏ | - | không | 3.37.0 đã cắt; `VERSION` hiện 3.49.0 |
| T-3853 | [PLAN-factory-e2e.md](PLAN-factory-e2e.md) | làm | 2027-02-12 | không | lát 1 và 2 đã có (`scripts/xt_worker.py`: `next` xét `files:`, `status` có `Xt-Claimed-At`); còn `reassign`, `stop`, `loop run --worktree`, hàng đợi nhiều dự án; AUD-HAR-689 (cam) chờ nó |
| T-3862 | [PLAN-factory-e2e.md](PLAN-factory-e2e.md) | hoãn | 2027-03-12 | T-3853 | chưa có `tests/test_intake.py` |
| T-3863 | [PLAN-factory-e2e.md](PLAN-factory-e2e.md) | hoãn | 2027-03-12 | T-3862 | chưa có `docs/ops/FACTORY-PILOT-2.md` |
| T-5760 | [PLAN-finish-2026-12-18.md](PLAN-finish-2026-12-18.md) | hoãn | 2027-02-19 | chủ | cần một phiên thật do người chạy (AUD-HAR-1067, D-907) |
| T-3987 | [PLAN-guard-split-2026-11-22.md](PLAN-guard-split-2026-11-22.md) | bỏ | - | không | giữ `guard.py` một tệp (D-960, ADR-0189) |
| T-3988 | [PLAN-guard-split-2026-11-22.md](PLAN-guard-split-2026-11-22.md) | bỏ | - | không | giữ `guard.py` một tệp (D-960, ADR-0189) |
| T-3989 | [PLAN-guard-split-2026-11-22.md](PLAN-guard-split-2026-11-22.md) | bỏ | - | không | giữ `guard.py` một tệp (D-960, ADR-0189) |
| T-3990 | [PLAN-guard-split-2026-11-22.md](PLAN-guard-split-2026-11-22.md) | bỏ | - | không | giữ `guard.py` một tệp (D-960, ADR-0189) |
| T-3557 | [PLAN-harden-2026-10-27-loops.md](PLAN-harden-2026-10-27-loops.md) | bỏ | - | không | audit delta đã chạy (D-371); cổng review_debt và audit cuối pha giữ việc này |
| T-3554 | [PLAN-harden-2026-10-27-loops.md](PLAN-harden-2026-10-27-loops.md) | hoãn | 2027-02-19 | chủ | pilot chưa chạy (không có `docs/ops/PILOT-next-step.md`), Stop hook mới in gợi ý; cần phiên thật ở hai dự án đích |
| T-3726 | [PLAN-harden-2026-11-11.md](../archive/autopilot/PLAN-harden-2026-11-11.md) | bỏ | - | không | đã xong bằng đường khác (CHANGELOG, mục T-3726; AUD-PERF-028/029 đã sửa); AUD-PERF-030 còn mở ở sổ |
| T-3728 | [PLAN-harden-2026-11-11.md](../archive/autopilot/PLAN-harden-2026-11-11.md) | bỏ | - | không | đã xong: AUD-XFEAT-048 và AUD-PERF-031 đã sửa; skill autopilot có `stage-approve` |
| T-3740 | [PLAN-harden-2026-11-11.md](../archive/autopilot/PLAN-harden-2026-11-11.md) | bỏ | - | không | AUD-SEC-629/630 đã sửa; AUD-SEC-631 (xanh) CHƯA sửa, theo dõi ở `docs/ops/AUDIT-STATUS.md` |
| T-3729 | [PLAN-harden-2026-11-11.md](../archive/autopilot/PLAN-harden-2026-11-11.md) | bỏ | - | không | TEST, DOC, HAR đã quét lại tới a1d756dc; Gate cũ không còn đạt được |
| T-3892 | [PLAN-harden-2026-11-14-complete.md](../archive/autopilot/PLAN-harden-2026-11-14-complete.md) | bỏ | - | không | đợt trả nợ D-936 thay; phần còn lại theo dõi ở sổ audit |
| T-5020 | [PLAN-harden-2026-11-24.md](PLAN-harden-2026-11-24.md) | hoãn | 2027-02-12 | chủ | chờ T-4007; chưa có `docs/ops/TAG-RULESET-DRILL.json` |
| T-5017 | [PLAN-harden-2026-11-24.md](PLAN-harden-2026-11-24.md) | hoãn | 2027-03-12 | chủ | việc của người mở khoá; chưa có `docs/ops/HOTEL-UI-PILOT.json` |
| T-5018 | [PLAN-harden-2026-11-24.md](PLAN-harden-2026-11-24.md) | hoãn | 2027-03-12 | chủ | bản đã cắt nhưng `registry.json` còn `type`/`risk`/`pack` rỗng, chưa đủ đích lên bản mới, chưa có `CEILING-ROLLOUT.json` |
| T-5019 | [PLAN-harden-2026-11-24.md](PLAN-harden-2026-11-24.md) | bỏ | - | không | trùng T-3989 và T-3990 của PLAN-guard-split |
| T-5023 | [PLAN-harden-2026-11-24.md](PLAN-harden-2026-11-24.md) | bỏ | - | không | nợ review đã trả ở các lần phát hành sau |
| T-4007 | [PLAN-improve-2026-11-23.md](PLAN-improve-2026-11-23.md) | hoãn | 2027-02-12 | chủ | ruleset tag đã active; còn danh tính phát hành và `docs/ops/TAG-RULESET-DRILL.md` |
| T-5775 | [PLAN-measure-2026-12-19.md](PLAN-measure-2026-12-19.md) | bỏ | - | không | đã thu gọn bảng skill repo khung bằng số đếm transcript; phần đo còn lại không làm |
| T-5776 | [PLAN-measure-2026-12-19.md](PLAN-measure-2026-12-19.md) | làm | 2027-01-10 | không | sổ từ chối thật ở checkout chính trong WSL; chạy qua lệnh của khung |
| T-5778 | [PLAN-measure-2026-12-19.md](PLAN-measure-2026-12-19.md) | hoãn | 2027-03-05 | chủ | còn 33 skill chưa có ca; lượt đo tốn tiền thật (D-919) |
| T-5784 | [PLAN-measure-2026-12-19.md](PLAN-measure-2026-12-19.md) | hoãn | 2027-03-05 | chủ | chờ đường chạy thật và manifest chủ duyệt (D-802, D-920) |
| T-5780 | [PLAN-measure-2026-12-19.md](PLAN-measure-2026-12-19.md) | hoãn | 2027-03-05 | chủ | còn A/B, cần `stored-kb` thật và ngân sách |
| T-5783 | [PLAN-measure-2026-12-19.md](PLAN-measure-2026-12-19.md) | làm | 2027-01-29 | không | nghiệm thu PLAN ở GO-NO-GO kế tiếp; T-5782 đã xong |
| T-5218 | [PLAN-optimize-2026-11-29.md](PLAN-optimize-2026-11-29.md) | hoãn | 2027-03-05 | chủ | xong giao thức và manifest; chạy tám task chờ chủ duyệt ngân sách |
| T-5060 | [PLAN-site-cms-2026-11-26.md](PLAN-site-cms-2026-11-26.md) | làm | 2027-02-12 | T-5059 | chưa có `research/2026-11-26-site-cms-pilot.md` |
| T-3669 | [PLAN-upgrade-2026-11-02.md](PLAN-upgrade-2026-11-02.md) | làm | 2027-01-29 | không | `ci_check_text` chưa xét `github.event`; `templates/ci.yml` chưa có actionlint/zizmor |
| T-3709 | [PLAN-upgrade-2026-11-02.md](PLAN-upgrade-2026-11-02.md) | làm | 2027-01-20 | không | chưa có `research/evidence/guard-compile-cost/result.json`; hạn gốc trước 2027-01-21 |
| T-5081 | [PLAN-upgrade-2026-11-27.md](PLAN-upgrade-2026-11-27.md) | làm | 2027-02-05 | không | hook đã đăng ký; còn đối chiếu payload thật của sự kiện |
| T-5223 | [PLAN-upgrade-2026-11-27.md](PLAN-upgrade-2026-11-27.md) | bỏ | - | không | D-915: không dựng hook Agent |
| T-5851 | [PLAN-less-code-2026-12-25.md](PLAN-less-code-2026-12-25.md) | làm | 2027-02-15 | không | chờ bản phát hành có `reuse-check` |
| T-5853 | [PLAN-less-code-2026-12-25.md](PLAN-less-code-2026-12-25.md) | làm | 2027-03-15 | không | chờ bản phát hành có `--layout artifact` |
| T-5859 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-01-15 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5864 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | hoãn | 2027-02-01 | T-5863 | chờ T-5863 |
| T-5865 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | hoãn | 2027-02-05 | T-5862 | chờ T-5862 |
| T-5866 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | hoãn | 2027-02-15 | T-5864 | chờ T-5864 |
| T-5870 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-10 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5871 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-01 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5872 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-20 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5873 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-01-30 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5874 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-01-30 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5875 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | hoãn | 2027-02-28 | chủ | chủ xác nhận quy mô, rủi ro và loại dự án |
| T-5876 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-01-30 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5877 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | hoãn | 2027-02-05 | T-5876 | chờ T-5876 |
| T-5878 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-20 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5879 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-20 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5880 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-10 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5881 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | hoãn | 2027-02-15 | T-5863 | chờ T-5863 |
| T-5882 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-20 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5883 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-25 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5884 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-10 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5885 | [PLAN-weak-areas-2026-12-25.md](PLAN-weak-areas-2026-12-25.md) | làm | 2027-02-28 | không | hồ sơ `research/2026-12-25-weak-areas-ceiling.md` |
| T-5886 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | làm | 2027-01-02 | không | Giao ngắn theo D-980, giữ kiểm tra nghiệp vụ |
| T-5887 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | làm | 2027-01-30 | không | D-981 · độ sâu |
| T-5888 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-02-06 | T-5887 | D-981 · phạm vi |
| T-5889 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-02-06 | T-5887 | D-981 · quyền và chuẩn |
| T-5890 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-02-13 | T-5887 | D-981 · nhu cầu và kiến trúc |
| T-5891 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-02-20 | T-5889 | D-981 · an toàn |
| T-5892 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-02-27 | T-5891 | D-981 · dữ liệu và API |
| T-5893 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-06 | T-5892 | D-981 · giao và phục hồi |
| T-5894 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-02-27 | T-5890 | D-981 · trải nghiệm |
| T-5895 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-06 | T-5888 | D-981 · SEO kỹ thuật |
| T-5896 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-13 | T-5895 | D-981 · SEO nội dung, AEO và GEO |
| T-5897 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-13 | T-5895 | D-981 · địa phương và danh mục |
| T-5898 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-13 | T-5894 | D-981 · ASO và mạng xã hội |
| T-5899 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-20 | T-5896 | D-981 · marketing, CRO và giữ chân |
| T-5900 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-20 | T-5892 | D-981 · giá và doanh thu |
| T-5901 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-20 | T-5893 | D-981 · hỗ trợ và vòng đời |
| T-5902 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-06 | T-5891 | D-981 · AI, dữ liệu và điều phối |
| T-5903 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-03-27 | T-5899 | D-981 · thử tích hợp |
| T-5904 | [PLAN-lean-quality-2026-12-26.md](PLAN-lean-quality-2026-12-26.md) | hoãn | 2027-04-30 | T-5903 | D-981 · quyết định mở rộng |
