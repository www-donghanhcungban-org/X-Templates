# Gói nghiệm thu — kỹ thuật tất định 7 lớp (T-5427)

> Lập ngày 2026-12-13 từ diff đã merge của [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) (#1155…#1219).
> Gói này **không** là kết luận pha: audit độc lập, điều kiện sổ sạch và ký ở cổng ký harden làm sau khi vòng đã đóng
> (D-800, D-802). Nó trả lời ba câu hỏi: mỗi bất biến DE-I01…14 được giữ bằng bằng chứng nào, còn thiếu gì và ai giữ nợ.
> Nguồn bất biến: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) §3. Test dữ liệu gói:
> `tests/test_deterministic_acceptance.py` (đối chiếu từng bảng dưới đây với SPEC, PLAN, sổ audit và tệp test có thật).

## 1. Cách đọc

- **Kết luận** mỗi bất biến chỉ có ba giá trị: `đủ` (mọi task giữ bằng chứng đã merge, có ca dương và ca âm chạy bằng máy, không còn
  nợ 🟠/🔴 mở), `một phần` (có bằng chứng máy nhưng còn nợ có chủ ở cột cuối) và `chưa kiểm chứng` (chưa có bằng chứng máy).
- Chứng cứ **review thủ công không đếm** là kiểm máy (DE-I12, D-837). Ca không chạy được vì thiếu môi trường ghi `not-run`,
  không bao giờ tính là xanh.
- Nợ có chủ: mỗi mã `AUD-HAR-NNNN` ở §5 có chủ (PLAN hoặc "cổng ký harden"); nợ 🟠 chấp nhận có hạn 2027-02-26.

## 2. Bất biến DE-I01…14

| Mã | Lớp | Mức | Task (PR) | Ca dương | Ca âm | Kết luận | Nợ có chủ |
|---|---|---|---|---|---|---|---|
| DE-I01 | 5 | critical | T-5408 (#1200), T-5417 (#1212) | corpus `autonomy-bench` 4887 ca, false-green 0 (nhóm pr 79, rollup 43, review 53) | check-run skipped hoặc neutral kèm status xanh cùng tên nay ra `human` (G3a), `tests.test_trusted_gate` | một phần | AUD-HAR-618, AUD-HAR-619, AUD-HAR-620 |
| DE-I02 | 4 | critical | T-5412 (#1204), T-5413 (#1206), T-5417 (#1212) | model merge stdlib liệt kê hữu hạn và chiếu sang hàm thật bằng hai oracle độc lập (`tests.test_merge_model_conformance`) | model sai hoặc hàm thật lệch trace bị bắt (`tests.test_merge_model_contract`) | một phần | AUD-HAR-1011 |
| DE-I03 | 5 | critical | T-5408 (#1200), T-5417 (#1212) | nhóm review của corpus 53 ca đạt (D-781) | review sai head hoặc thiếu bị chặn (`tests.test_merge_actor`) | một phần | AUD-HAR-1011 |
| DE-I04 | 4 | critical | T-5414 (#1207) | mô phỏng worker 2×2 theo lịch (`tests.test_worker_stateful`) | hoàn tất cũ sau giao lại bị từ chối, crash trước commit đầu bị báo quá hạn (#1392); khoảng trống còn lại ghi trong fixture | một phần | AUD-HAR-1007, AUD-HAR-1010 |
| DE-I05 | 5 | critical | T-5411 (#1209), T-5416 (#1205), T-5417 (#1212) | E2E cài → record → đọc evidence trong repo git tạm (`tests.test_delivery_integration`) | Gate đỏ, bằng chứng lệch task, Gate rỗng không thành bằng chứng (`tests.test_evidence_provenance`) | một phần | AUD-HAR-1004, AUD-HAR-1016 |
| DE-I06 | 3 | thường | T-5408 (#1200), T-5410 (#1208), T-5424 (#1215) | corpus guard 4657 ca đạt, 36/36 mutant hàm quyết định merge bị giết (`tests.test_policy_mutation`) | đường tương đối và `~`/`$HOME` lọt adapter đã sửa, test đỏ khi hoàn tác (`tests.test_adapter_conformance`) | một phần | AUD-HAR-1014, AUD-HAR-1029 |
| DE-I07 | 4 | critical | T-5414 (#1207), T-5415 (#1211) | 27 kịch bản canary/rollback trên adapter giả, lịch ≤ 4 bước liệt kê hết (`tests.test_deploy_simulation`) | crash sau khi đẩy lưu lượng vẫn lùi được về 0 (G4 sửa ở #1394), ghim bằng ca `crash_after_shift_recovers`; 9 mutant đều đỏ | một phần | AUD-HAR-1020, AUD-HAR-1021 |
| DE-I08 | 5 | critical | T-5419 (#1199) | bộ dựng cho cùng byte ở hai lần dựng (`tests.test_reproducibility`, `tests.test_pack`) | khác byte hoặc thiếu tệp trong gói bị bắt (`tests.test_distribution_bytes`) | đủ | - |
| DE-I09 | 7 | thường | T-5424 (#1215), T-5426 (#1219) | ma trận 6 thao tác × 2 host: 7 parity, 4 unsupported, 1 not-run, 0 live (`docs/ops/ADAPTER-CONFORMANCE.md`) | ô lệch quyết định guard hoặc thiếu lý do not-run bị từ chối | một phần | AUD-HAR-1029 |
| DE-I10 | 5 | critical | T-5415 (#1211), T-5428 | canary và rollback có receipt trên adapter giả (`tests.test_deploy_receipt`); `approved_for_tag` và bước `approval` của `release-tag.yml` trên repo fixture: đã ký thì cho tag, chưa ký thì chờ không lỗi (`tests.test_release_states`, `tests.test_release_contract`, `tests.test_release_signoff`) | rollback về bản trước khi đã canary bị bắt; ca âm phát hành: rejected, sai subject/SHA, VERSION hoặc GO-NO-GO đổi trên main đều dừng, 9/9 mutant tay của `approved_for_tag` bị giết | một phần | AUD-HAR-1020 |
| DE-I11 | 1 | thường | T-5404 (#1196), T-5405 (#1197), T-5410 (#1208), T-5423 (#1218) | tầng `critical` xanh trên CI thật (job 38 s), `quality` giữ fan-in và đủ job bắt buộc | bộ phân loại chọn rỗng, thiếu kết quả, hết giờ hoặc tệp không phân loại được thì đỏ hoặc chạy mọi kiểm (`tests.test_engineering_gate`) | một phần | AUD-HAR-1015, AUD-HAR-1032 |
| DE-I12 | 6 | thường | T-5421 (#1213), T-5422 (#1216), T-5427 (#1220) | 12 requirement ID qua 25 ca kiểm, 22 ca máy `passed`; 5 lỗi lịch sử đã sửa chạy regression và đối chứng (`tests.test_requirement_map`, `tests.test_feedback_enforcement`) | mã lỗi RM001…RM026 cho ID trùng, treo, ca không chạy, chứng cứ cũ, nhầm review với kiểm máy; gỡ bản sửa thì regression đỏ | một phần | AUD-HAR-1024, AUD-HAR-1030 |
| DE-I13 | 5 | critical | T-5418 (#1214) | ba thao tác trong quyền chạy được trong bubblewrap | tám thao tác ngoài phạm vi bị chính môi trường từ chối; thiếu backend thì `not-run` (`tests.test_capability_contract`) | một phần | AUD-HAR-1025 |
| DE-I14 | 7 | thường | T-5426 (#1219) | cài, nâng, lùi, cài lại ở 4 ô S/M/L, tệp chủ không bị ghi đè (`tests.test_deterministic_target`) | hai mutant `install.py` (ghi đè tệp chủ, lùi không hoàn nguyên) làm ô đỏ; cài song song khoá đích (AUD-HAR-1033 đã sửa) | một phần | AUD-HAR-1034 |

## 3. Task, nhánh phụ thuộc và Gate đã chạy

Mỗi hàng là một PR; Gate chép nguyên văn từ PLAN và đã chạy xanh ở cây chính qua `loop record` (bằng chứng ở `.autopilot/evidence/`).
Cột "Sau" là nhánh phụ thuộc theo PLAN: mọi task ở cột đó đều đã merge trước.

| Task | Trạng thái | PR | Sau | Gate |
|---|---|---|---|---|
| T-5401 | xong | #1178 | - | `python3 -m unittest tests.test_plan_files tests.test_engineering_plan_contract && python3 scripts/xt.py validate && python3 scripts/check-links.py` |
| T-5402 | xong | #1160 | T-5401 | `python3 -m unittest tests.test_engineering_baseline && python3 scripts/xt.py autonomy-bench` |
| T-5403 | xong | #1188 | T-5402 | `python3 -m unittest tests.test_architecture_graph && scripts/dev-task.sh typecheck` |
| T-5404 | xong | #1196 | T-5403 | `python3 -m unittest tests.test_architecture_graph && scripts/dev-task.sh lint` |
| T-5405 | xong | #1197 | T-5403 | `python3 -m unittest tests.test_typecheck_scope && scripts/dev-task.sh typecheck && scripts/dev-task.sh lint` |
| T-5406 | xong | #1201 | T-5404, T-5405 | `python3 -m unittest tests.test_dead_code && scripts/dev-task.sh gate-fast` |
| T-5407 | xong | #1195 | T-5402 | `python3 -m unittest tests.test_policy_types tests.test_merge_actor tests.test_merge_queue tests.test_docs_budget && scripts/dev-task.sh typecheck && python3 scripts/xt.py autonomy-bench` |
| T-5408 | xong | #1200 | T-5407 | `python3 scripts/xt.py autonomy-bench && python3 -m unittest tests.test_merge tests.test_merge_actor tests.test_merge_queue tests.test_autonomy_bench` |
| T-5409 | xong | #1203 | T-5408 | `python3 -m unittest tests.test_policy_properties && python3 scripts/xt.py autonomy-bench` |
| T-5410 | xong | #1208 | T-5409 | `python3 -m unittest tests.test_mutate_guard tests.test_policy_mutation tests.test_docs_budget && scripts/dev-task.sh typecheck` |
| T-5411 | xong | #1209 | T-5408, T-5416 | `python3 -m unittest tests.test_delivery_integration tests.test_install tests.test_xt_loop` |
| T-5412 | xong | #1204 | T-5408 | `python3 -m unittest tests.test_merge_model_contract && python3 tests/verification/merge/check.py` |
| T-5413 | xong | #1206 | T-5412 | `python3 -m unittest tests.test_merge_model_conformance && python3 scripts/xt.py autonomy-bench` |
| T-5414 | xong | #1207 | T-5409 | `python3 -m unittest tests.test_worker_stateful tests.test_worker_queue tests.test_parallel_scope` |
| T-5415 | xong | #1211 | T-5414 | `python3 -m unittest tests.test_deploy_simulation tests.test_deploy_canary tests.test_deploy_receipt` |
| T-5416 | xong | #1205 | T-5407, T-5408 | `python3 -m unittest tests.test_evidence_provenance tests.test_xt_loop tests.test_merge_actor tests.test_docs_budget && python3 scripts/xt.py autonomy-bench` |
| T-5417 | xong | #1212 | T-5416 | `python3 -m unittest tests.test_trusted_gate tests.test_ci tests.test_merge_actor && python3 scripts/xt.py autonomy-bench && python3 scripts/xt.py ci-check` |
| T-5418 | xong | #1214 | T-5417 | `python3 -m unittest tests.test_capability_contract && python3 tests/verification/sandbox/check.py` |
| T-5419 | xong | #1199 | T-5405 | `python3 -m unittest tests.test_reproducibility tests.test_pack tests.test_distribution_bytes` |
| T-5420 | xong | #1210 | T-5404, T-5416 | `python3 -m unittest tests.test_diagnostics tests.test_xt_cli tests.test_docs_budget && scripts/dev-task.sh typecheck` |
| T-5421 | xong | #1213 | T-5420 | `python3 -m unittest tests.test_requirement_map && python3 scripts/xt.py validate && scripts/dev-task.sh lint` |
| T-5422 | xong | #1216 | T-5421 | `python3 -m unittest tests.test_feedback_enforcement tests.test_docs_budget && python3 scripts/xt.py validate && python3 scripts/xt.py autonomy-bench` |
| T-5423 | xong | #1218 | T-5410, T-5411, T-5413, T-5415, T-5417, T-5419, T-5422 | `python3 -m unittest tests.test_engineering_gate tests.test_ci && python3 scripts/xt.py ci-check && scripts/dev-task.sh gate` |
| T-5424 | xong | #1215 | T-5420 | `python3 -m unittest tests.test_adapter_conformance && scripts/dev-task.sh typecheck` |
| T-5425 | xong | #1217 | T-5422, T-5424 | `python3 -m unittest tests.test_agent_guidance && python3 scripts/xt.py validate && python3 scripts/xt.py autonomy-bench` |
| T-5426 | xong | #1219 | T-5411, T-5419, T-5423, T-5424, T-5425 | `python3 -m unittest tests.test_deterministic_target tests.test_install tests.test_packs && python3 scripts/xt.py validate` |
| T-5427 | xong | #1220 | T-5406, T-5418, T-5426 | `python3 -m unittest tests.test_deterministic_acceptance && scripts/dev-task.sh gate && python3 scripts/xt.py autonomy-bench && python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md` |
| T-5428 | xong | (PR này) | T-5427 | `python3 -m unittest tests.test_release_states tests.test_release_signoff tests.test_release_contract` |

## 4. Chi phí (số đo một lần, máy dev 18 CPU, CPython 3.15.2, trừ khi ghi khác)

Không phải ngưỡng giây lúc chạy (BASE-GATE-005); p50/p95 trên runner chưa đủ mẫu.

| Mục | Số đo | Nguồn |
|---|---|---|
| Job CI `critical` | 38 s trên runner thật (PR #1218) | `docs/ops/DETERMINISTIC-GATES.md` §3 |
| `REQ-MAP`, `REQ-EVIDENCE` | 1,8 s và 13,4 s | `docs/ops/DETERMINISTIC-GATES.md` §3 |
| `scripts/dev-task.sh gate` đầy đủ | 976 s, coverage dòng và nhánh 100 % | T-5423 |
| Pilot cài–nâng–lùi 4 ô | 214 test trong 448 s cùng `test_install` | `docs/ops/DETERMINISTIC-TARGET-PILOT.md` |
| Mutation hàm quyết định merge | 36/36 mutant bị giết | `docs/ops/MUTATION-POLICY-PILOT.md` |
| Benchmark trả phí CE-07 | chưa chạy; chủ duyệt 150–200 USD ngày 2026-12-13, trần chạy 150 USD (D-849) | `docs/ops/COST-BASELINE.md` |

## 5. Nợ có chủ

Mỗi hàng chép từ `docs/ops/AUDIT-STATUS.md` (test đối chiếu mức, trạng thái và hạn). Nợ do một task của chương trình này giữ mà task đó
đã xong thì chuyển cho "cổng ký harden".

| Mã | Mức | Trạng thái | Hạn | Chủ |
|---|---|---|---|---|
| AUD-HAR-618 | 🟠 | chấp nhận | 2027-02-26 | phiên chính |
| AUD-HAR-619 | 🟢 | mở | - | phiên chính |
| AUD-HAR-620 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1004 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1007 | 🟢 | mở | - | T-3853 |
| AUD-HAR-1010 | 🟢 | mở | - | T-3853 |
| AUD-HAR-1011 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1014 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1015 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1016 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1018 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1020 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1021 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1024 | 🟢 | mở | - | cổng ký harden |
| AUD-HAR-1025 | 🟢 | mở | - | cổng ký harden |
| AUD-HAR-1029 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1030 | 🟢 | mở | - | cổng ký harden |
| AUD-HAR-1031 | 🟢 | mở | - | phiên chính |
| AUD-HAR-1032 | 🟢 | mở | - | cổng ký harden |
| AUD-HAR-1034 | 🟢 | mở | - | cổng ký harden |
| AUD-HAR-1035 | 🟢 | mở | - | cổng ký harden |
| AUD-HAR-1036 | 🟢 | mở | - | cổng ký harden |

Đã sửa trong chương trình, không còn nợ: AUD-HAR-1026 (đường tương đối và `~`/`$HOME` lọt adapter, #1215) và AUD-HAR-1033 (cài song song
đua tệp tạm, #1219).

Đã sửa sau chương trình (D-926): AUD-HAR-617 (#1396), AUD-HAR-1006, AUD-HAR-1008, AUD-HAR-1009 (#1392), AUD-HAR-1019 (#1394),
AUD-HAR-1027 và AUD-HAR-1028 (#1393). AUD-HAR-1022 đóng ở lượt rà ngày 2026-12-22 vì T-5257 và T-5258 đã xong từ trước.
Đợt kiểm nợ 2026-12-23 (D-936): AUD-HAR-1005 hết đúng, AUD-HAR-1013 sửa ở #1407; AUD-HAR-1012, AUD-HAR-1017 và AUD-HAR-1023 bác bỏ,
lý do ở sổ.

## 6. Quyết định và việc còn lại

- Quyết định tự duyệt của chương trình: D-784, D-800…D-849 (`docs/autopilot/DECISIONS.md`); D-849 mở khoá chạy CE-07 theo lời duyệt của chủ.
- T-5428 đã đóng đường quyết định phát hành bằng fixture (không tìm thấy lỗi thật ở `approved_for_tag`/`release-check`). Chưa giết mutant nào
  trên chính tệp workflow vì task không sửa nó; test đỏ nếu bước `approval` đổi id hoặc đường CLI.
- Làm sau gói này: cổng ký harden: audit độc lập, điều kiện sổ sạch, kết luận pha, ký và cắt bản thật (§6 của SPEC).
- Chưa làm và không tính vào gói: TLC thật cho model merge (D-819), `typecheck_scope`/`import_graph`/`dead_code` vào cổng (D-813, D-814), benchmark CE-07.

## 7. Đối chiếu T-5902

Chạy `python3 -m unittest tests.test_process_agent` để đối chiếu 14 dòng với SPEC và §2, chạy dữ liệu giả và giữ giới hạn
phạm vi. `fixture` là ca tương ứng trong mô hình T-5902, có phạm vi ghi theo từng dòng. `not-run` chỉ phạm vi lượt
thử T-5902. Kết luận gốc và nợ ở §2–5 giữ theo bằng chứng của chương trình DE.

| Bất biến | Ca T-5902 tương ứng | Trạng thái trong lượt thử |
|---|---|---|
| DE-I01 | — | not-run |
| DE-I02 | — | not-run |
| DE-I03 | — | not-run |
| DE-I04 | `test_restart_and_replay_keep_single_effect` | fixture |
| DE-I05 | `test_restart_and_replay_keep_single_effect` | fixture |
| DE-I06 | — | not-run |
| DE-I07 | — | not-run |
| DE-I08 | — | not-run |
| DE-I09 | — | not-run |
| DE-I10 | — | not-run |
| DE-I11 | — | not-run |
| DE-I12 | — | not-run |
| DE-I13 | `test_retrieval_rejects_wrong_tenant_key_version_and_empty_evidence` | fixture |
| DE-I14 | — | not-run |

DE-I04 tương ứng khôi phục giao dịch SQLite và nhận lại yêu cầu sau khi mở lại kết nối. DE-I05 tương ứng biên nhận nội bộ
cùng giao dịch với tác dụng. DE-I13 tương ứng kiểm dữ liệu sai phạm vi tổ chức tại tầng ứng dụng, kèm kiểm công cụ
ngoài danh sách qua ca khởi động lại. Worker, recorder của khung và môi trường cách ly thực thi cần phép kiểm gốc ở §2.
