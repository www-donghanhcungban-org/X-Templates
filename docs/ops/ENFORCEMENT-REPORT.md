# Báo cáo áp dụng phản hồi cho lỗi lịch sử đã sửa (T-5422)

> Mỗi khối dưới đây là một lỗi 🔴 đã sửa trong sổ audit, được áp dụng quy trình phản hồi của khung
> (`framework/11-autonomous-loop/framework-feedback.md`, `LOOP-FB-006`): triệu chứng, nguyên nhân, lớp chịu trách
> nhiệm, regression, đối chứng (ca hợp lệ không bị chặn oan), cách gỡ bản sửa và bằng chứng. Mọi trường qua `redact`
> trước khi lưu; khối đúng dạng chính tắc của `render_record`.
>
> Kiểm cấu trúc: `python3 scripts/xt.py feedback enforce` · chạy regression và đối chứng thật:
> `python3 scripts/xt.py feedback enforce run` · gỡ bản sửa trong bản sao tạm, regression phải đỏ do assertion còn
> đối chứng phải xanh: `python3 scripts/xt.py feedback enforce revert` (thêm `--only ENF-NNN` để chạy một khối).
> Gate của task: `tests.test_feedback_enforcement` chạy cả ba chế độ trên báo cáo thật.

## Cách chọn

Năm lỗi đều 🔴, `đã sửa`, có test cụ thể xác nhận trong sổ, thuộc năm lớp khác nhau (công cụ kiểm tĩnh, luồng autopilot,
hook guard, cổng merge, CI phát hành) và dùng cách hỏng khác nhau: xanh giả vì dữ liệu đầu vào, xanh giả vì không ràng cây,
lọt vì cú pháp shell, ghi trạng thái trước khi từ chối, cấu hình CI gắn nhầm điều kiện. Ca có Chromium hay mạng bị loại để
bằng chứng chạy được trên mọi máy dev.

## ENF-001 · AUD-HAR-544

- Sổ: AUD-HAR-544
- Mức: 🔴
- Lớp: static-check
- Loại: cong-cu
- Triệu chứng: `static-check pii-vn` báo không phát hiện (exit 0) trên CSV/TSV xuất từ Excel có BOM UTF-8 dù cột đầu là cột nhạy cảm: cổng quyền riêng tư xanh giả.
- Nguyên nhân: BOM dính vào ô tiêu đề đầu nên tên cột nhạy cảm số 1 không khớp; mã không bỏ BOM trước khi đọc tiêu đề (`srm` và `dedup-leak` đã bỏ).
- Regression: tests.test_check_pii_vn.PiiVnTest.test_utf8_bom_does_not_hide_the_first_sensitive_column
- Đối chứng: tests.test_feedback_enforcement.ControlCaseTest.test_bom_csv_with_harmless_header_stays_clean
- Gỡ sửa: ["scripts/xt_checks/kind_pii_vn.py", "text = text.removeprefix(BOM)", "text = text"]
- Bằng chứng: `python3 -m unittest tests.test_check_pii_vn.PiiVnTest.test_utf8_bom_does_not_hide_the_first_sensitive_column tests.test_feedback_enforcement.ControlCaseTest.test_bom_csv_with_harmless_header_stays_clean` → exit 0; `python3 scripts/xt.py feedback enforce revert --only ENF-001` → exit 0
- Lý do chọn: cổng quyền riêng tư cho qua dữ liệu cá nhân; lớp kiểm tĩnh, regression chạy dưới một giây.

## ENF-002 · AUD-HAR-260

- Sổ: AUD-HAR-260
- Mức: 🔴
- Lớp: loop
- Loại: cong-cu
- Triệu chứng: `perf trial status --check` vẫn exit 0 sau một commit lạ làm K=9 (chậm gấp ba gốc) hoặc khi cây bẩn, vì chỉ đọc số của lần giữ K=2 ở sổ.
- Nguyên nhân: kiểm không ràng HEAD với cây neo của lần giữ, nên Gate xanh nhờ số đo của cây khác.
- Regression: tests.test_flow.TrialFlowTest.test_flow_46_status_check_bound_to_kept_tree
- Đối chứng: tests.test_flow.TrialFlowTest.test_flow_45_status_check_follows_target_without_loop_record
- Gỡ sửa: ["scripts/xt.py", "if not trial_same_tree(base, head, want):", "if False:"]
- Bằng chứng: `python3 -m unittest tests.test_flow.TrialFlowTest.test_flow_46_status_check_bound_to_kept_tree tests.test_flow.TrialFlowTest.test_flow_45_status_check_follows_target_without_loop_record` → exit 0; `python3 scripts/xt.py feedback enforce revert --only ENF-002` → exit 0
- Lý do chọn: bằng chứng xanh của vòng autopilot phải gắn đúng cây; ca chạy git thật trong repo tạm.

## ENF-003 · AUD-SEC-611

- Sổ: AUD-SEC-611
- Mức: 🔴
- Lớp: hook
- Loại: hook-lot
- Triệu chứng: guard cho qua `function g { git push origin feat/me --force; }; g`; sau bản sửa đầu, review còn thấy `rm -rf do function x /` và `rm -f do function x .claude/settings.json` lọt khỏi `RULE_DENY`/`HOOK_BYPASS` vì từ khoá `do`, `!`, `then` làm đối số bị coi là đầu lệnh.
- Nguyên nhân: đọc từ khoá khai thân hàm (`function TÊN`, `for TÊN do`) ở tầng token giữ vị trí đầu lệnh qua mọi từ khoá, nên `function x` làm đối số bị viết lại thành `x ()` và cắt argv của lệnh có luật.
- Regression: tests.test_hooks_refs.GuardFunctionKeywordTest.test_keyword_as_argument_does_not_split_argv
- Đối chứng: tests.test_hooks_refs.GuardFunctionKeywordTest.test_harmless_function_bodies_still_pass
- Gỡ sửa: [".claude/hooks/guard.py", "or (start and last in SHELL_KEYWORDS)", "or (last in SHELL_KEYWORDS)"]
- Bằng chứng: `python3 -m unittest tests.test_hooks_refs.GuardFunctionKeywordTest.test_keyword_as_argument_does_not_split_argv tests.test_hooks_refs.GuardFunctionKeywordTest.test_harmless_function_bodies_still_pass` → exit 0; `python3 scripts/xt.py feedback enforce revert --only ENF-003` → exit 0
- Lý do chọn: hook để lọt hành động không đảo ngược; cần đối chứng vì chặn quá tay làm hỏng việc hằng ngày.

## ENF-004 · AUD-HAR-532

- Sổ: AUD-HAR-532
- Mức: 🔴
- Lớp: merge
- Loại: cong-cu
- Triệu chứng: `pr reviewed --pr <URL khác host hoặc repo của checkout>` ghi review vào sổ cục bộ (cả slice và cost) rồi mới từ chối; `--no-publish` còn bỏ qua bước đối chiếu.
- Nguyên nhân: đối chiếu host/repo của URL với origin chạy sau bước ghi sổ nên URL lệch đích vẫn để lại dấu review.
- Regression: tests.test_merge_target_binding.MergeTargetBindingTest.test_wrong_review_url_leaves_review_slice_and_cost_unchanged
- Đối chứng: tests.test_merge_target_binding.MergeTargetBindingTest.test_native_review_publication_uses_the_bound_enterprise_target
- Gỡ sửa: ["scripts/xt_merge_intent.py", "target.require(url[\"host\"], url[\"repo\"], \"URL review\", error)", "pass"]
- Bằng chứng: `python3 -m unittest tests.test_merge_target_binding.MergeTargetBindingTest.test_wrong_review_url_leaves_review_slice_and_cost_unchanged tests.test_merge_target_binding.MergeTargetBindingTest.test_native_review_publication_uses_the_bound_enterprise_target` → exit 0; `python3 scripts/xt.py feedback enforce revert --only ENF-004` → exit 0
- Lý do chọn: cổng merge và dấu review là đường deploy; ca dùng đối tượng giả cho GitHub, không mạng.

## ENF-005 · AUD-CI-048

- Sổ: AUD-CI-048
- Mức: 🔴
- Lớp: ci
- Loại: cong-cu
- Triệu chứng: workflow tạo tag luôn gắn environment `xt-release` và chuẩn bị action GitHub App kể cả khi chưa khai Client ID, nên đường phát hành cũ có thể không chạy được.
- Nguyên nhân: một job duy nhất cho cả hai đường; runner chuẩn bị mọi action của job trước khi xét điều kiện từng bước.
- Regression: tests.test_release_assets.ReleaseAssetsTest.test_tag_jobs_are_exclusive_and_legacy_skips_app_environment_and_action
- Đối chứng: tests.test_release_assets.ReleaseAssetsTest.test_app_token_is_scoped_and_required_when_enabled
- Gỡ sửa: [".github/workflows/release-tag.yml", "    name: tag\n    needs: approve\n", "    name: tag\n    needs: approve\n    environment: xt-release\n"]
- Bằng chứng: `python3 -m unittest tests.test_release_assets.ReleaseAssetsTest.test_tag_jobs_are_exclusive_and_legacy_skips_app_environment_and_action tests.test_release_assets.ReleaseAssetsTest.test_app_token_is_scoped_and_required_when_enabled` → exit 0; `python3 scripts/xt.py feedback enforce revert --only ENF-005` → exit 0
- Lý do chọn: lớp CI/phát hành; kiểm cấu hình YAML bằng test tĩnh, không cần runner.

## Giới hạn

- `Gỡ sửa` là một phép thay văn bản duy nhất mô phỏng bỏ phần bản sửa mà regression dựa vào; không thay cho đối chiếu với
  commit gốc của bản sửa.
- Bản ghi chỉ có giá trị khi cả `check`, `run` và `revert` xanh ở commit hiện tại; sổ audit là nguồn của mức và trạng thái.
