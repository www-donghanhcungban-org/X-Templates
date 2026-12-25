# SPEC-deterministic-engineering — Hợp đồng 7 lớp kiểm chứng: bất biến, chủ, yêu cầu critical

| Trường | Giá trị |
|---|---|
| ID tính năng | `T-5401` (chủ các task `T-5401…T-5428`) |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, D-784, xếp lại D-800, ADR-0008) |
| Phiên bản | 1.2 (T-5401 chốt mốc `930bbce7`, §7; T-5404 thêm §8) |
| Kế hoạch | [`PLAN-deterministic-engineering-2026-12-10.md`](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) |
| Nguồn | [`research/2026-12-10-deterministic-engineering-plan.md`](../../research/2026-12-10-deterministic-engineering-plan.md) (khảo sát tại `bffbc5d2`, #1150; đối chiếu lại tại `930bbce7`, #1177) |
| Mã | `tests/test_engineering_plan_contract.py` (kiểm hợp đồng này, chỉ stdlib) |

## 1. User story
Là chủ repo, tôi muốn với một PR cụ thể trả lời được: **đã kiểm cây mã nào, ai có thẩm quyền xác nhận, kết quả đó cho phép
hành động gì**, để một PR đạt kiểm tra kỹ thuật không bị nhầm với bản phát hành đã ký.

## 2. Phạm vi
- Có: 7 lớp có chủ và 14 bất biến DE-I01…14 gắn với lớp (§3), 17 yêu cầu critical có ID thật gắn vào bất biến (§4), bảng đối chiếu từng task
  với chủ đang có (§5), bằng chứng đăng ký ở đợt 1 (§6).
- Không: thêm kiểm mới vào cổng (thuộc T-5423 sau chế độ báo cáo), đổi workflow phát hành, nâng `grant`, đích production thật.
- Số `T-5401…5428` và `DE-I01…14` là mã của chương trình này; ID yêu cầu ở §4 là ID **đã có** trong `framework/`, không cấp mới.

## 3. Bất biến và chủ
Bảng lớp: mỗi lớp (§2 của tài liệu nguồn) có **chủ** chịu trách nhiệm khi bằng chứng của lớp đỏ và các bất biến phủ lớp đó (theo
"Độ phủ của ma trận" ở tài liệu nguồn; một bất biến có thể phủ nhiều lớp, cột "Lớp" của bảng bất biến là lớp chính và phải nằm
trong hàng lớp tương ứng). Lớp 1 và 2 mới chỉ có bất biến gián tiếp; T-5404, T-5405 thêm hàng riêng nếu cần.

| Lớp | Tên | Chủ | Bất biến phủ |
|---|---|---|---|
| L1 | Cấu trúc mã | cổng chất lượng (`xt.yaml`, `dev-task.sh`); ranh giới guard thuộc PLAN-guard-split | DE-I11 |
| L2 | Kiểu và hợp đồng | bề mặt công khai ADR-0097 (`install.py`, `xt_pack.py`) | DE-I05, DE-I09 |
| L3 | Kiểm thử hành vi | guard và cổng chất lượng | DE-I06, DE-I11 |
| L4 | Mô hình và mô phỏng | luồng merge, worker (T-3853), canary/deploy | DE-I02, DE-I04, DE-I07 |
| L5 | Quyền thực thi và chuỗi bằng chứng | luồng merge, recorder, phát hành | DE-I01, DE-I03, DE-I05, DE-I08, DE-I10, DE-I13 |
| L6 | Yêu cầu và phản hồi | sổ audit và blueprint | DE-I12 |
| L7 | Adapter và dự án đích | adapter host (ADR-0082, ADR-0097), trình cài | DE-I09, DE-I14 |

Bảng bất biến — mỗi hàng: lớp chính (1–7), mức (`critical` = liên quan merge, quyền ghi, provenance, tác động ngoài, phát hành; `thường`), **chủ**
(thành phần/PLAN chịu trách nhiệm khi bằng chứng đỏ), task giữ bằng chứng khi nghiệm thu. Phán quyết mong đợi (ca hợp lệ và ca phải
chặn) của từng mã nằm ở bảng "Ma trận bất biến" của tài liệu nguồn và là **đáp án có trước khi chạy**: test viết theo đó, không
suy ngược từ mã.

| Mã | Lớp | Mức | Chủ | Task giữ bằng chứng |
|---|---|---|---|---|
| DE-I01 | 5 | critical | luồng merge (`xt_merge_actor`) | T-5408, T-5417 |
| DE-I02 | 4 | critical | luồng merge (`xt_merge_actor`) | T-5412, T-5413, T-5417 |
| DE-I03 | 5 | critical | luồng merge, quy tắc review D-781 | T-5408, T-5417 |
| DE-I04 | 4 | critical | worker (T-3853) | T-5414 |
| DE-I05 | 5 | critical | recorder `loop record` (`xt.py`, `xt_evidence`) | T-5411, T-5416, T-5417 |
| DE-I06 | 3 | thường | guard (`.claude/hooks/guard.py`) | T-5408, T-5410, T-5424 |
| DE-I07 | 4 | critical | canary/deploy (`xt_deploy.py`) | T-5414, T-5415 |
| DE-I08 | 5 | critical | bộ dựng (`xt_pack.py`, T-4203) | T-5419 |
| DE-I09 | 7 | thường | adapter host (ADR-0082, ADR-0097) | T-5424, T-5426 |
| DE-I10 | 5 | critical | canary và phát hành (`xt_release_ops.py`) | T-5415, T-5428 |
| DE-I11 | 1 | thường | cổng chất lượng (`xt.yaml`, `dev-task.sh`) | T-5404, T-5405, T-5410, T-5423 |
| DE-I12 | 6 | thường | sổ audit và blueprint | T-5421, T-5422, T-5427 |
| DE-I13 | 5 | critical | cách ly phiên (SPEC-session-check, SPEC-perm-check) | T-5418 |
| DE-I14 | 7 | thường | trình cài (`install.py`) | T-5426 |

## 4. Yêu cầu critical đã gắn
Mỗi hàng: ID thật trong `framework/` (test kiểm có dòng định nghĩa `- [ ] \`ID\``), bất biến nó đỡ, chủ, loại bằng chứng
(`máy` = test/CI/lệnh exit code; `thủ công` = người hoặc phiên chính ký, ghi riêng; `máy+thủ công`). Mỗi bất biến `critical` có
ít nhất một yêu cầu; chứng cứ review thủ công **không** đếm là kiểm máy (DE-I12).

| ID | Bất biến | Chủ | Loại bằng chứng |
|---|---|---|---|
| LOOP-STOP-022 | DE-I01, DE-I03 | luồng merge | máy+thủ công |
| LOOP-STOP-029 | DE-I01 | luồng merge | máy |
| LOOP-STOP-031 | DE-I01 | luồng merge | máy |
| LOOP-STOP-009 | DE-I02 | luồng merge | máy |
| LOOP-DESIGN-022 | DE-I02, DE-I12 | recorder | máy |
| LOOP-ORCH-006 | DE-I04 | worker | máy |
| LOOP-STOP-027 | DE-I05 | recorder | máy |
| LOOP-DESIGN-004 | DE-I05 | recorder | máy |
| AI-AGENT-005 | DE-I07 | canary/deploy | máy |
| LOOP-CI-015 | DE-I08 | bộ dựng | máy |
| WF-REL-009 | DE-I08, DE-I10 | phát hành | máy+thủ công |
| LOOP-STOP-002 | DE-I06, DE-I13 | guard | máy |
| LOOP-STOP-025 | DE-I13 | cách ly phiên | máy |
| BASE-GATE-005 | DE-I11 | cổng chất lượng | máy |
| LOOP-CI-001 | DE-I11 | cổng chất lượng | máy+thủ công |
| QA-COV-005 | DE-I06, DE-I11 | cổng chất lượng | máy |
| LOOP-CTX-006 | DE-I12 | sổ audit và blueprint | thủ công |

## 5. Đối chiếu task với chủ đang có
Không làm hai lần (khung: một chủ đề một nhà). Cột "Chủ hiện có" chép từ khảo sát tại `bffbc5d2`, đối chiếu lại tại `930bbce7`
(§7: trạng thái các task chủ không đổi); task không có chủ khác thì chương trình này là chủ. Khoảng trống phát hiện khi làm trả về đúng chủ ở cột này, không sửa tại đây.

| Task | Chủ hiện có | Cách phối hợp |
|---|---|---|
| T-5401 | chương trình này | SPEC, PLAN, test hợp đồng |
| T-5402 | chương trình này | baseline và chi phí (#1160, `docs/ops/DETERMINISTIC-BASELINE.md`); timeout 2 400 s cho T-5423 và T-5427 |
| T-5403 | PLAN-guard-split (T-3996, T-5069, T-5072, T-5075 xong) | dùng lại bộ phân tích `xt_guard_profile` |
| T-5404 | PLAN-guard-split | chế độ báo cáo; T-5423 mới nối vào cổng; luật và ngoại lệ ở §8 |
| T-5405 | PLAN-tool-independence (T-4202, T-4203) | đối chiếu manifest và phạm vi typecheck |
| T-5406 | PLAN-guard-split (T-3987…3990 còn mở) | chỉ inventory và một refactor cơ học có characterization test |
| T-5407 | chương trình này | một hàm quyết định merge/evidence, so đường cũ và mới |
| T-5408 | chương trình này | corpus quanh hàm vừa chọn, đáp án từ SPEC |
| T-5409 | chương trình này | pilot sinh input stdlib có seed |
| T-5410 | mã `mutate-guard` ở `xt.py`, chưa có PLAN | giữ contract cũ, báo song song, chuyển mô-đun trước khi mở rộng |
| T-5411 | chương trình này | E2E CLI trong repo tạm, adapter giả |
| T-5412 | chương trình này | model merge hữu hạn, TLC hoặc bộ liệt kê stdlib |
| T-5413 | chương trình này | chiếu cùng trace sang hàm thật |
| T-5414 | worker, T-3853 (T-5294, T-5321 xong) | mô phỏng; transition còn thiếu trả về T-3853 |
| T-5415 | canary, PLAN-l4-canary (T-5292 xong; T-5257, T-5258 mở) | mô phỏng trên adapter giả; dừng ở mô phỏng nếu chưa tích hợp |
| T-5416 | chương trình này | evidence v2 theo từng nơi tiêu thụ |
| T-5417 | CI và audit (T-5216, T-5217 xong; AUD-HAR-617/618 hạn 2027-01-21, 619/620 mở) | bắt đầu bằng đối chiếu các mã này |
| T-5418 | SPEC-session-check, SPEC-perm-check, ADR-0127 | pilot trên repo tạm; thiếu backend thì chưa kiểm chứng |
| T-5419 | PLAN-tool-independence (T-4203) | kế thừa test pack, thêm điều kiện còn thiếu |
| T-5420 | chương trình này | JSON và mã lỗi ổn định cho checks/policy/loop |
| T-5421 | chương trình này | 10–20 requirement ID thật qua check và evidence |
| T-5422 | chương trình này | feedback cho ít nhất 5 lỗi lịch sử đã sửa |
| T-5423 | chương trình này | nối kiểm đủ chứng cứ vào đúng tầng CI, giữ fan-in `quality` |
| T-5424 | ADR-0082, ADR-0097 | parity, unsupported, not-run, live theo ô |
| T-5425 | chương trình này; bộ chạy paired thuộc PLAN-cost-efficiency (T-5510) | benchmark paired dùng lại bộ của T-5510; giữ văn bản nếu chưa có dữ liệu |
| T-5426 | chương trình này | cài–nâng–lùi; tệp chủ không bị ghi đè, xung đột báo bằng `*.xtemplates-new` rồi tiếp tục (D-848), ngoại lệ duy nhất `xt.yaml` được nối khối chú thích |
| T-5427 | chương trình này | gói nghiệm thu cho cổng ký harden |
| T-5428 | chương trình này | fixture qua `approved_for_tag`; ký thật là bước sau |

## 6. Đăng ký đợt 1 (T-5401)
- SHA khảo sát `bffbc5d2`; đăng ký trên `main` sau #1152. Số lớn nhất của PLAN trước đó là 5334, nên dải 5401…5428 chưa bị chạm;
  kiểm lại lúc nạp đợt 2 (`_max_task_number`), chạm thì đổi số theo bảng cũ → mới và sửa mọi `sau:` cùng lượt.
- Pha `harden`, quy mô S, không có `docs/autopilot/STAGE.json` (không khai giai đoạn sản phẩm). D-784 hẹn đợt 2 trở đi mở sau
  cổng ký harden; **D-800 xếp lại**: chương trình chạy trọn (sau chương trình chi phí) **trước** ký phát hành, ký một lần ở cây
  cuối; kiểm mới ở chế độ báo cáo; điều kiện dừng của D-784 giữ nguyên (PLAN §Mục tiêu).
- Lịch máy: `plan waves` trần 3 cho 28 task xếp 13 đợt (đúng tài liệu nguồn). Phiên bản lịch ghi ở PLAN khi nạp đợt 2.
- Gate của đợt 1: test hợp đồng `tests.test_engineering_plan_contract` bắt ID lặp, thiếu chủ (lớp, bất biến, yêu cầu, task),
  thiếu mapping critical, lớp không có bất biến hoặc lớp chính của bất biến không phủ nó, task của §3/§5 không có trong PLAN.

## 7. Lần kiểm chốt mốc (T-5401, 2026-12-11)
Mốc: `930bbce765cade509c0f07f44f5d6b2be52a2c86` (`main`, #1177), worktree từ `origin/main`, CPython 3.15.2. Kết quả:
- **Cấp ID:** `_max_task_number` = 5511 (chương trình chi phí T-5501…5511, T-5335…5339 đăng ký sau); dải T-5401…5428 đã giữ
  trong PLAN từ #1155 và không PLAN nào khác (gồm kho lưu) định nghĩa số trong dải — không cần đổi số.
- **Pha/STAGE:** `xt.yaml` `delivery_phase: harden`; không có `STAGE.json`. PLAN-harden-2026-12-06 hết task mở.
- **Lịch:** `python3 scripts/xt.py plan waves --plan <PLAN> --max 3` → exit 0, 28 task, 13 đợt, 0 bị chặn (khớp tài liệu nguồn).
- **Gate:** mọi mô-đun `tests.*` và script `python3 …` trong Gate của T-5402…T-5428 hoặc đã có trong cây hoặc nằm trong
  `files:` của chính task; lệnh `dev-task.sh` (`typecheck`, `lint`, `gate`, `gate-fast`) và `xt.py` (`autonomy-bench`,
  `ci-check`, `audit`) đều tồn tại. Không dòng PLAN nào phải đổi Gate, `files:` hoặc `sau:`.
- **Phần đã có:** T-5402 merge ở #1160 (baseline, timeout 2 400 s) nhưng chưa tick trong PLAN (tick theo `loop record`).
  `scripts/xt.py` 23 620/23 626 dòng (dư 6), `.claude/hooks/guard.py` 25 459/25 459 (dư 0) — task khai `xt.py` vẫn phải cho
  hiệu số dòng ≤ 0. `scripts/xt_eng/` có thêm `cost_baseline.py`, `tier_report.py` (chương trình chi phí); T-5510 sẽ thêm
  `paired_bench.py` mà T-5425 dùng lại. Sổ lát ([SPEC-slice-ledger](SPEC-slice-ledger.md)) và UACM (PLAN-uacm-2026-11-29 hết
  task mở) không trùng task nào ở §5; SPEC-deterministic-toil tự ghi không trùng T-5401…5428.
- **Task chủ (§5):** T-3853, T-3987…3990, T-5257, T-5258 còn mở; T-3996, T-4202, T-4203, T-5069, T-5072, T-5075, T-5216,
  T-5217, T-5292, T-5294, T-5321 xong — không đổi so với `bffbc5d2`.
- **Sổ audit:** AUD-HAR-617/618 🟠 chấp nhận (hạn 2027-01-21), AUD-HAR-619/620 🟢 mở — không đổi; T-5417 bắt đầu từ đây.
- **Giao file với PLAN khác:** T-5506 (mở) khai `xt.yaml`, `scripts/install.py`, `scripts/xt_pack.py` trùng T-5405, T-5407,
  T-5410, T-5416, T-5420; T-5511 khai `framework/11-autonomous-loop/orchestration-and-subagents.md` nằm trong thư mục T-5425
  khai. D-800 cho chương trình chi phí chạy trước nên không song song chéo hai PLAN.
- **Lệnh kiểm:** `python3 -m unittest tests.test_plan_files tests.test_engineering_plan_contract`, `python3 scripts/xt.py
  validate`, `python3 scripts/check-links.py` (exit code ghi ở evidence `loop record` của T-5401).

## 8. Ranh giới domain/policy/I/O (T-5404, lớp 1, DE-I11)
Chế độ **báo cáo** (D-800): `python3 scripts/xt_eng/boundaries.py check` luôn exit 0 khi đọc được luật (2 khi không đọc
được); T-5423 mới nối vào cổng. Dùng lại đồ thị của `scripts/xt_eng/import_graph.py` (T-5403), không có bộ phân tích thứ hai.
Luật nằm trong `docs/ops/architecture-baseline.json` cạnh phần đồ thị (ba khoá `boundary_zones`, `boundary_rules`,
`boundary_exceptions`); chi tiết định dạng ở docstring của mô-đun.
- **Tập cạnh có hướng:** quy tắc cấm cạnh `src -> dst` từ vùng `from` (hoặc `*`) tới vùng `to`; cạnh giữa hai tệp cùng vùng
  không bao giờ vi phạm; mọi loại cạnh của đồ thị đều tính. Vi phạm trả về đúng cạnh: quy tắc, tệp nguồn, tệp đích, các loại cạnh.
- **Ngoại lệ:** mỗi ngoại lệ gắn một quy tắc và một cạnh có hướng, **bắt buộc** có `reason`, `owner`, `remove_when` không
  rỗng; thiếu một trường, quy tắc không tồn tại hoặc trùng → vi phạm. Ngoại lệ mà cạnh đã hết là "có thể xoá" (tin tốt).
  `--base <tệp luật cũ>` báo ngoại lệ **mới** so với bản đó (tăng ngoại lệ).
- **Luật hiện có (đề xuất của T-5404, chờ chủ duyệt qua `loop decide`):** `B-ENTRY` — không tệp nào import ngược `scripts/xt.py`
  (điểm vào CLI, ADR-0090), 10 ngoại lệ ban đầu thuộc PLAN-guard-split; `B-POLICY-IO` — quyết định merge/review
  (`xt_merge_intent`, `xt_merge_actor`, `xt_merge_queue`, `xt_merge_repos`, `xt_review_ceiling`) không import mô-đun triển khai/phát hành
  (`xt_deploy`, `xt_release_ops`, `xt_ops_setup`, `xt_field`), 0 ngoại lệ. Thêm vùng hoặc quy tắc là sửa dữ liệu, không sửa mã.
- **Giới hạn:** `import_graph.py baseline` ghi lại cả tệp từ đồ thị và bỏ ba khoá luật (khi đó `check` thoát 2); sinh lại
  phần đồ thị cần giữ ba khoá này.
