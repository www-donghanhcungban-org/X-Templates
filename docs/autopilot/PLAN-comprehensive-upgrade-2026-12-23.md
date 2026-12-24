# PLAN — Nâng cấp toàn diện sau 3.49.0 (bổ sung và sửa kế hoạch P0–P3)

> Lập 2026-12-23 theo yêu cầu của chủ dự án. Đầu vào: bản đánh giá ngoài v3.49.0 kèm 34 gói việc P0.01…P3.08, và lượt quét sâu ở [hồ sơ bằng chứng](../../research/2026-12-23-deep-scan-v3.49.0.md) (mã R-xx dưới đây trỏ tới đó).
> Trạng thái: **đã nghiệm thu** 2026-12-24; T-5836 đóng không làm (D-965); làm từ 2026-12-23 (D-937), sau khi [PR 1407](https://github.com/www-donghanhcungban-org/X-Templates/pull/1407) đã merge.

## Tóm tắt

- **Giữ hướng của kế hoạch gốc:** sửa đường chạy đầu, không mất bằng chứng, kiểm chất lượng test, rồi mới mở rộng.
- **Chèn một đợt trước P0:** hạn nợ 2027-01-21, phát hành không chờ CI, luật hoá đơn đã đổi. Đợt này phải xong trước **2027-01-14**.
- **Hỏi trước khi xây thêm:** 9 trên 17 dự án đích không có blueprint. Phải biết lý do trước khi đầu tư sâu vào blueprint.
- **Viết lại P2:** không chạy 24 lượt như đề xuất. Chuẩn bị miễn phí trước, chỉ chạy trả phí khi chủ mở lại D-889.
- **Hoãn P3**, trừ phần nâng cấp dự án đích, vì phần đó đang gây khó thật.
- **Không dùng lịch 21 tuần cho hai kỹ sư.** Repo có 640 commit trong 31 ngày, do một chủ và các agent làm. Nút thắt là quyết định của chủ, nên kế hoạch xếp theo thứ tự, hạn thật và việc cần chủ.

## Nguyên tắc cho mọi task

1. **Nối tiếp D-936.** Trả nợ sổ audit đi trước. Hàng nợ đã nằm trong D-936 thì không mở task thứ hai ở đây.
2. **Test đỏ trước.** Mỗi lỗi hành vi có một test đỏ trên `dc532e9a` rồi mới sửa.
3. **Mã mới ở mô-đun riêng.** `xt.py` còn 77 dòng dưới trần, `guard.py` đã chạm trần. Chạm guard phải gom lô và có ADR.
4. **Siết cổng ở dự án đích qua hai bước.** Bản đầu chỉ cảnh báo, bản minor sau mới chặn. Lý do: 511 MUST ở hotel-manager và X-Scanner đang đạt mà không có lệnh kiểm.
5. **Đổi định dạng blueprint đúng một lần** (T-5806), không để năm task đổi năm lần.
6. **Máy giữ thứ tự hạn.** `sau:` khoá các đợt sau vào đợt 1, nên `loop next` không đẩy việc có hạn xuống cuối. Không gỡ các khoá này.
7. **Đảo quyết định cũ thì ghi quyết định mới** nêu dữ kiện nào đã khác.

## Ngân sách

- Số vòng: 400 (`max(40, 8 × 50 task)`) · Chi phí dịch vụ ngoài: 0 USD · Timeout Gate: 1200 giây
- Chạy Gate ở WSL hoặc Linux. Windows gốc thiếu API POSIX nên `gate-fast` đỏ ở typecheck.

## Hạn

| Loại | Ngày | Nếu trễ | Cách xử lý |
|---|---|---|---|
| Hạn thật | 2027-01-20 đến 2027-01-31 | Sổ audit đỏ, `release-check` NO-GO, không phát hành được | Xong T-5799 và T-5800 trước 2027-01-14. Không dời hạn hàng loạt |
| Hạn thật | Đang quá hạn từ 2026-07-01 | Dự án bán lẻ, tài chính, vận chuyển làm theo nghị định cũ | T-5803 làm ngay trong đợt 1, phát hành kèm bản kế tiếp |

## Việc

### Đợt 0 — Dọn mặt bằng và hỏi đúng câu

- [x] `T-5796` Đối soát 50 task mở ở 20 PLAN thành ba nhóm: làm, hoãn có hạn, bỏ kèm lý do. Chuyển PLAN hết việc sang `docs/archive/autopilot/`. Thêm lệnh chỉ đọc liệt kê task mở của mọi PLAN kèm tuổi và người chặn (R-81) (cỡ M; files: docs/autopilot/, docs/archive/autopilot/, scripts/xt_plan_open.py, tests/test_plan_open.py) — Gate: `python3 -m unittest tests.test_plan_open`
- [x] `T-5797` Sổ đăng ký nói thật về mức dùng: thêm cột có blueprint hay chỉ dùng harness, số bản và số ngày tụt, tỷ lệ MUST đạt có lệnh kiểm; điền `type` cho 13 repo đọc được từ mã (phần `type`, `risk` và lý do còn lại ở mục Việc cần chủ). `--strict` chỉ đỏ khi quá ngưỡng khai. Thay phần registry của T-5018 (R-70, R-71) (cỡ M; files: docs/ops/registry.json, docs/ops/TARGETS.md, scripts/xt_registry_usage.py, tests/test_registry.py) — Gate: `python3 -m unittest tests.test_registry`

### Đợt 1 — Hạn, phát hành và luật (xong trước 2027-01-14)

- [x] `T-5798` `audit check` nhận `--today`, cảnh báo trước 21 ngày, in số hàng hết hạn theo tuần, báo cả hàng `mở` đã quá hạn. Ca đối chứng: 16 hàng cùng hạn thì cảnh báo, một hàng quá hạn thì mã thoát 1 (R-01) (cỡ S; files: scripts/xt_audit_due.py, scripts/xt.py, tests/test_audit_due.py) — Gate: `python3 -m unittest tests.test_audit_due`
- [x] `T-5799` Xử lý khoảng 144 hàng `chấp nhận` hết hạn 20–31/01: sửa, bác bỏ, hoặc giữ kèm điều kiện. Gộp rủi ro cấu trúc của guard về một hàng mẹ. Không ngày nào quá 15 hàng cùng hạn (R-01) (cỡ L; sau: T-5798; files: docs/ops/AUDIT-STATUS.md, docs/adr/) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict --today 2027-02-01`
- [x] `T-5800` Quyết riêng ba hạn cùng ngày: hỗ trợ gói `web-api-ts`, ngoại lệ X-Scanner, ba bản ghim beta của gói CMS. `doctor` nhắc khi gói sắp hết hỗ trợ (R-02) (cỡ S; sau: T-5797, T-5798; files: framework/templates/packs/, docs/ops/registry.json, docs/adr/, scripts/xt_pack.py, tests/test_packs.py) — Gate: `python3 -m unittest tests.test_packs`
- [x] `T-5801` Cô lập nguồn cài trong `test_doctor`: so tập mã cảnh báo thay vì tổng số, có ca đã xác minh và chưa xác minh (R-04) (cỡ S; files: tests/test_doctor.py, tests/test_deterministic_target.py) — Gate: `python3 -m unittest tests.test_doctor`
- [x] `T-5802` Phát hành chờ check `quality` của đúng commit, có trần thời gian. Đỏ, bị huỷ, vắng hoặc quá giờ thì không gắn thẻ. Ghi id lượt CI vào biên nhận (R-03) (cỡ M; sau: T-5801; files: .github/workflows/release-tag.yml, scripts/xt_release_ops.py, tests/test_release_contract.py, docs/adr/) — Gate: `python3 -m unittest tests.test_release_contract`
- [x] `T-5803` Đọc bản gốc Nghị định 254/2026 và Thông tư 91/2026, sửa bốn mục, ba bảng pháp lý và cảnh báo lập hoá đơn sau 23:59 ở `fintech.md`. Thêm danh sách văn bản hết hiệu lực để `validate` bắt mục còn dẫn. Rà nốt văn bản ở hai thư mục luật (R-05) (cỡ M; files: framework/03-industries/, framework/16-compliance-privacy/, framework/superseded-laws.json, scripts/xt_law_status.py, tests/test_law_status.py) — Gate: `python3 -m unittest tests.test_law_status`
- [x] `T-5804` Bỏ số phiên bản khỏi chữ `BASE-DEP-003`, dồn runtime vào một bảng máy đọc có ngày hết hỗ trợ, các hồ sơ trỏ về đó (R-06) (cỡ S; files: framework/01-baseline/dependencies.md, framework/02-profiles/, framework/runtime-versions.json, tests/test_runtime_versions.py) — Gate: `python3 -m unittest tests.test_runtime_versions`

### Đợt 2 — Blueprint không mất dữ liệu (P0.04–P0.06)

- [x] `T-5805` Tách nhóm ghép blueprint khỏi `xt.py` sang mô-đun riêng, không đổi hành vi, hạ trần đúng số dòng rút ra (R-54, kéo P1.02 lên trước) (cỡ M; sau: T-5796, T-5799, T-5800, T-5802, T-5803; files: scripts/xt.py, scripts/xt_blueprint.py, scripts/install.py, tests/test_docs_budget.py) — Gate: `python3 -m unittest tests.test_docs_budget tests.test_contract_surface tests.test_app_compose tests.test_install_new`
- [x] `T-5806` ADR và định dạng blueprint mới, đổi một lần: phiên bản khung, `include_may`, kiểu một tệp hay hai tệp, mức gốc của từng mục, hạn miễn trừ. Backlog chia ba phần: bắt buộc khi lên M, bắt buộc khi lên L, tuỳ chọn. Tệp cũ vẫn đọc được (R-12, R-60) (cỡ M; sau: T-5805; files: docs/adr/, framework/00-method/composition.md, scripts/xt_blueprint.py, tests/test_blueprint_format.py) — Gate: `python3 -m unittest tests.test_blueprint_format`
- [x] `T-5807` So trước khi ghi: liệt kê ID có trạng thái sắp bị bỏ và dừng tới khi xác nhận; thêm `compose --refresh` đọc cấu hình cũ; từ chối đích không phải blueprint; giữ lời duyệt khi mục đổi chữ. Thử đủ các ca ở R-12, R-13, R-15; S → M → S phải vẫn giữ 1.924 (cỡ M; sau: T-5806; files: scripts/xt_blueprint.py, scripts/xt.py, tests/test_blueprint_diff.py) — Gate: `python3 -m unittest tests.test_blueprint_diff`
- [x] `T-5808` Ghi cặp tệp an toàn: khoá giữa các tiến trình, so băm nguồn trước khi thay, nhật ký để phục hồi. `blueprint-status --strict` đỏ khi cặp lệch. Tiêm lỗi ở cả hai chiều đổi quy mô (R-14, R-16) (cỡ M; sau: T-5807; files: scripts/xt_blueprint.py, scripts/xt.py, tests/test_blueprint_pair.py) — Gate: `python3 -m unittest tests.test_blueprint_pair`
- [x] `T-5809` Form ghép trên dashboard mở bằng cấu hình của dự án, trả đúng danh sách ID bị bỏ, không ghi khi chưa xác nhận; sinh lệnh tương đương chạy được ở dự án đích (R-10) (cỡ M; sau: T-5807; files: scripts/app/views/compose.js, scripts/xt_app/api_compose.py, tests/test_app_compose.py) — Gate: `python3 -m unittest tests.test_app_compose`
- [x] `T-5810` Báo blueprint cũ hơn khung đang cài: `install.py`, `doctor` và `release-check` nêu ID thêm, bớt, đổi chữ kèm lệnh sửa. Bản đầu chỉ cảnh báo (R-11) (cỡ M; sau: T-5806, T-5807; files: scripts/xt_blueprint_drift.py, scripts/xt.py, scripts/install.py, .claude/skills/upgrade/SKILL.md, tests/test_blueprint_drift.py) — Gate: `python3 -m unittest tests.test_blueprint_drift`

### Đợt 3 — Người mới chạy được ngay (P0.02, P0.03)

- [x] `T-5811` Bước kế và README của dự án mới: đầu tiên là `pnpm prototype`, sau đó bản dev có DB, rồi preview Docker; ghi điều kiện cần; bước tin cậy hook cho Codex; thông báo rõ khi chạy trên Windows gốc; log cài ngắn; bỏ hai cảnh báo do mẫu sinh ra (R-21, R-22, R-26) (cỡ M; sau: T-5810; files: scripts/install.py, framework/templates/packs/, framework/templates/PROGRESS.md, tests/test_install_new.py) — Gate: `python3 -m unittest tests.test_install_new`
- [x] `T-5812` `pnpm dev` kiểm trước DB, migration và cổng; lỗi in một câu kèm lệnh sửa rồi thoát. Thêm `/readyz` và một lệnh dựng DB dev (R-20) (cỡ M; sau: T-5811; files: framework/templates/packs/web-api-ts/, tests/test_pack_dev_preflight.py) — Gate: `python3 -m unittest tests.test_pack_dev_preflight tests.test_packs`
- [x] `T-5813` CI tạo dự án sạch cho cả hai gói và chạy đúng lệnh đã in, kiểm nội dung trang rồi dọn dịch vụ. Gồm ca thiếu DB, chưa migrate, thiếu Docker, cổng bận. Đóng T-5058 và T-5059 (R-23) (cỡ M; sau: T-5811, T-5812; files: .github/workflows/pack-first-run.yml, .github/workflows/pack-web-api.yml, tests/test_ci.py) — Gate: `python3 -m unittest tests.test_ci`
- [x] `T-5814` README hai ngôn ngữ: khối cài đặt ở đầu, clone theo thẻ phát hành, bảng chọn gói, mức hỗ trợ từng công cụ agent; dời danh sách ADR ra khỏi README. Test đỏ khi một gói không được nhắc (R-23, R-24) (cỡ S; sau: T-5799, T-5802; files: README.md, tests/test_readme_released_tag.py) — Gate: `python3 -m unittest tests.test_readme_released_tag tests.test_executable_docs`
- [x] `T-5815` Gói `web-api-ts`: đăng xuất huỷ phiên ở máy chủ, nhật ký đăng nhập không lộ email hay token, giới hạn thử theo tài khoản, tài khoản DB riêng cho ứng dụng (R-25; topo: review; exec: deep) (cỡ M; sau: T-5812; files: framework/templates/packs/web-api-ts/, tests/test_packs.py) — Gate: `python3 -m unittest tests.test_packs`

### Đợt 4 — Bằng chứng chứng minh đúng điều đã ghi (P0.07–P0.09)

- [x] `T-5816` Sửa mã đang trái MUST: thêm timeout cho 5 lời gọi git, giữ chuỗi nguyên nhân ở checkpoint, chỉnh `--version`. Thêm kiểm tĩnh cho timeout và cho đề mục ADR mới (R-31) (cỡ M; sau: T-5810; files: scripts/, tests/test_static_check.py) — Gate: `python3 -m unittest tests.test_static_check`
- [x] `T-5817` Ví dụ cho 108 lệnh lá còn thiếu, để ở bảng dữ liệu riêng. Test duyệt cả cây lệnh: bỏ ví dụ của một lệnh thì đỏ đúng lệnh đó (P0.07) (cỡ M; sau: T-5816; files: scripts/xt_help_examples.py, scripts/xt.py, tests/test_cli_help_tree.py) — Gate: `python3 -m unittest tests.test_cli_help_tree`
- [x] `T-5818` Đổi lệnh kiểm của 11 MUST thiếu sang test đo đúng mệnh đề. Mỗi mục có một đột biến làm đỏ đúng mục đó (R-30) (cỡ L; sau: T-5808, T-5817; files: BLUEPRINT.md, tests/test_blueprint_evidence.py) — Gate: `python3 -m unittest tests.test_blueprint_evidence`
- [x] `T-5819` Với 25 MUST phủ một phần: bổ sung test hoặc ghi rõ phần chưa phủ. Đưa 11 mục của T-5818 vào `requirement-map.json`, rồi mới quyết có phủ hết 65 mục không (R-34) (cỡ L; sau: T-5818; files: BLUEPRINT.md, docs/ops/requirement-map.json, scripts/xt_eng/requirement_map.py, tests/test_requirement_map.py) — Gate: `python3 -m unittest tests.test_requirement_map`
- [x] `T-5820` Miễn trừ MUST có hạn, máy kiểm ngày thật. Lệnh kiểm rỗng và miễn trừ thiếu hạn chỉ cảnh báo ở bản đầu (R-32, R-33) (cỡ M; sau: T-5806, T-5816; files: scripts/xt_waivers.py, scripts/xt.py, framework/11-autonomous-loop/stop-points-and-escalation.md, tests/test_waivers.py) — Gate: `python3 -m unittest tests.test_waivers`
- [x] `T-5821` Khai lệnh thật cho ba hàng `attack`, `rollback`, `acceptance` của repo khung. `release-check` in số hàng không kiểm ngay cạnh kết luận (R-35) (cỡ M; sau: T-5820; files: xt.yaml, scripts/xt.py, tests/test_release_states.py) — Gate: `python3 -m unittest tests.test_release_states`
- [x] `T-5822` Kiểm đột biến theo dòng đổi trong PR cho các tệp trọng yếu, có trần thời gian; lượt hằng tuần lấy mẫu có hạt giống trên cả guard (R-36) (cỡ M; sau: T-5799; files: scripts/xt_mutate.py, .github/workflows/mutation.yml, tests/test_mutate_guard.py) — Gate: `python3 -m unittest tests.test_mutate_guard`

### Đợt 5 — Lớp an toàn đúng chỗ

- [x] `T-5823` Hook `PreToolUse` phủ PowerShell và tool MCP chạy lệnh hoặc ghi tệp cục bộ; cài đặt điền `claude_min_version`; `doctor` cảnh báo khi thiếu. Đổi matcher trước hoặc cùng lúc với luật `PowerShell(...)`, vì luật này bật lại tool (R-40, R-41, R-42; topo: review; exec: deep) (cỡ M; sau: T-5799; files: .claude/settings.json, .claude/hooks/guard.py, framework/templates/xt.yaml, scripts/install.py, tests/test_hook_matchers.py, docs/adr/) — Gate: `python3 -m unittest tests.test_hook_matchers`
- [x] `T-5824` Khi thiếu `python3` hoặc guard hỏng: không thoáng hơn lúc guard lành, luôn in cảnh báo. Biến chính sách gõ sai thì coi như `strict` và nêu tên biến (R-43, R-44; topo: review; exec: deep) (cỡ M; sau: T-5823; files: .claude/hooks/, tests/test_hook_failure_modes.py) — Gate: `python3 -m unittest tests.test_hook_failure_modes`
- [x] `T-5825` Nhật ký guard ghi họ lệnh đã che và băm lệnh; báo tỷ lệ chặn theo mã. Đổi nhãn báo cáo thành "chặn oan trên tập ca" (R-45, thay phần công cụ của T-5776) (cỡ M; sau: T-5824; files: .claude/hooks/guard.py, scripts/xt_denials.py, tests/test_denials.py) — Gate: `python3 -m unittest tests.test_denials`
- [x] `T-5826` Kiểm chỉ đọc cấu hình GitHub: job dùng khoá phải có môi trường giới hạn nhánh, tệp ruleset khớp bản đang chạy. Đính SBOM của hai gói mẫu vào bản phát hành (R-46, R-48) (cỡ M; sau: T-5802; files: scripts/xt_ops_setup.py, .github/rulesets/, .github/workflows/release-tag.yml, tests/test_ops_setup_drift.py) — Gate: `python3 -m unittest tests.test_ops_setup_drift`

### Đợt 6 — Nhanh hơn, dễ sửa hơn

- [x] `T-5827` ADR xét lại D-307, rồi nạp guard và `xt.py` từ bytecode có băm ghim; lệch bất kỳ thì biên dịch từ nguồn. Mục tiêu ở WSL: hook ≤ 250 mili giây, `--help` ≤ 250 mili giây. Rà đối kháng độc lập trước khi merge (R-50, R-51; topo: review; exec: deep) (cỡ M; sau: T-5825; files: .claude/hooks/, scripts/xt.py, scripts/install.py, tests/test_pinned_bytecode.py, docs/adr/) — Ghi chú: phần hook đạt (143 mili giây, ADR-0190, D-961); phần `--help` chưa đạt, chuyển sang T-5846 — Gate: `python3 -m unittest tests.test_pinned_bytecode`
- [x] `T-5828` Bỏ lượt chạy trọn bộ test chỉ để đổi tên nhánh. Trước khi bỏ, đặt lại lỗi mà job đó sinh ra để bắt và chứng minh job còn lại vẫn đỏ (R-52) (cỡ S; sau: T-5813; files: .github/workflows/ci.yml, tests/test_ci.py) — Gate: `python3 -m unittest tests.test_ci tests.test_ci_shard`
- [x] `T-5829` Tách khoảng 1.200 dòng khối lá khỏi `xt.py`: contrast, ci-check, license-check, vendor-check, grant-check, prompt-assets-scan. Mỗi khối một PR, đầu ra không đổi (R-55) (cỡ L; sau: T-5821, T-5827; files: scripts/, tests/test_docs_budget.py) — Gate: `python3 -m unittest tests.test_contract_surface tests.test_docs_budget`
- [x] `T-5830` Chia `test_hooks.py` theo cụm, giữ nguyên tập ca. Thêm hàm vá báo lỗi khi vá nhầm tên (cỡ M; sau: T-5825; files: tests/, tests/shard-weights.json) — Gate: `python3 -m unittest tests.test_ci_shard`
- [~] `T-5831` **KHÔNG LÀM** Quyết định mới thay D-695: tách guard theo thứ tự bộ nạp, cụm MCP, cụm Edit, sau cùng mới tới lõi. Gộp và đóng T-3987…T-3990, T-5019 (R-53; topo: review; exec: deep) (cỡ L; sau: T-5827, T-5830; files: .claude/hooks/, docs/adr/, scripts/install.py) — Bỏ: KHÔNG LÀM, đóng 2026-12-24 (D-960, ADR-0189): chỉ tách được 1,8 % `guard.py`, không bớt xung đột, không nhanh hơn — Gate: `python3 scripts/xt.py autonomy-bench`

### Đợt 7 — Thư viện dễ tìm và đúng (P1.06, P1.07)

- [x] `T-5832` Dashboard lọc ở máy chủ, ghi rõ "đang hiện 200/487", xếp ngành và hồ sơ lên đầu, lọc được SHOULD (R-61) (cỡ S; sau: T-5809; files: scripts/xt_app/api_blueprint.py, scripts/app/views/blueprint.js, tests/test_app_blueprint.py) — Gate: `python3 -m unittest tests.test_app_blueprint`
- [x] `T-5833` Lệnh `xt.py find`: tìm yêu cầu theo chữ, ID, mức và trạng thái, mặc định 10 kết quả, coi "hóa" và "hoá" là một. Không chạm `scripts/xt_context` và T-5518…T-5523. Mốc: 18 trên 20 câu hỏi gắn nhãn có mục đúng trong 10 kết quả đầu (R-62, thay P1.06) (cỡ M; sau: T-5829; files: scripts/xt_find.py, scripts/xt.py, tests/test_find.py) — Gate: `python3 -m unittest tests.test_find`
- [x] `T-5834` Sửa `PRF-WEB-005` và `PRF-STATIC-003`: số đo lab ở S, số thực địa từ M. Thêm luật `validate` bắt mục đòi INP mà chỉ kiểm bằng Lighthouse. Rà 254 MUST của hồ sơ và ngành theo cùng câu hỏi (R-63) (cỡ M; sau: T-5804; files: framework/02-profiles/, framework/03-industries/, tests/test_check_measures_claim.py) — Gate: `python3 -m unittest tests.test_check_measures_claim`
- [x] `T-5835` Lịch rà nguồn theo rủi ro: luật và hạn hỗ trợ 30 ngày, chuẩn 90 ngày, còn lại 180 ngày. Chạy hằng tuần, cập nhật một issue, không làm cổng PR (theo D-317). Đọc cả `framework/runtime-versions.json` và `framework/superseded-laws.json`: báo khi `eol` còn dưới 90 ngày hoặc `checked` quá 30 ngày, kể cả hàng `eol: null` (R-07) (cỡ S; sau: T-5803, T-5804; files: .github/workflows/source-freshness.yml, scripts/xt_source_age.py, tests/test_source_age.py) — Gate: `python3 -m unittest tests.test_source_age`
- [~] `T-5836` **KHÔNG LÀM** ADR và khai dữ kiện dự án (có dữ liệu cá nhân, có thanh toán, repo công khai…). Khai rõ "không có" thì gom module liên quan thành một dòng miễn chung, ID vẫn liệt kê. Không khai thì đầu ra giữ nguyên từng byte (R-64) (cỡ L; sau: T-5806, T-5810; files: docs/adr/, framework/, scripts/xt_blueprint.py, tests/test_project_facts.py) — Bỏ: KHÔNG LÀM, đóng 2026-12-24 (D-965): đo thử thì quy mô S không bớt MUST nào, M bớt 5–12 %, đổi lại rủi ro miễn nhầm yêu cầu pháp lý — Gate: `python3 -m unittest tests.test_project_facts`

### Đợt 8 — Dự án đích nâng cấp được (phần cần giữ của P3)

- [x] `T-5837` Kênh tự nâng: thiếu token thì lượt chạy xanh và báo có bản mới kèm lệnh; `doctor` nói kênh đang tắt; dự án mới không nhận workflow chắc chắn đỏ (R-72) (cỡ S; sau: T-5811; files: framework/templates/xt-upgrade.yml, scripts/xt_distribution.py, tests/test_upgrade_channel.py) — Gate: `python3 -m unittest tests.test_upgrade_channel`
- [x] `T-5838` Diễn tập nâng rồi lùi trên bản chép của hai dự án thật đang ở 3.34.0, gồm hook, settings, blueprint. PR nâng tự tóm tắt: hành vi đổi, tệp xung đột, việc phải làm. Thực hiện INS-01…INS-05 của `SPEC-upgrade-by-scale` (R-73, thay P3.06) (cỡ L; sau: T-5810, T-5820, T-5837; files: scripts/xt_distribution.py, docs/ops/, tests/test_upgrade_rehearsal.py) — Gate: `python3 -m unittest tests.test_upgrade_rehearsal`
- [x] `T-5839` Ma trận hỗ trợ sinh từ `pack.json` cho 14 hồ sơ và 8 ngành: có mã đã kiểm, chỉ có yêu cầu, thử nghiệm. `install.py --harness` in mức hỗ trợ của công cụ đã chọn (R-79) (cỡ S; sau: T-5814; files: scripts/xt_support_matrix.py, README.md, scripts/install.py, tests/test_support_matrix.py) — Gate: `python3 -m unittest tests.test_support_matrix`
- [x] `T-5840` Chọn skill theo hồ sơ khi cài: lõi quy trình bật đủ mô tả, phần còn lại chỉ để tên. Đo skill có tự kích hoạt trước và sau; gộp T-5775 (R-78) (cỡ M; sau: T-5839; files: scripts/install.py, framework/skill-catalog.md, tests/test_skill_selection.py) — Gate: `python3 -m unittest tests.test_skill_selection`
- [x] `T-5841` Sao lưu và dựng lại sổ `.autopilot/`; cảnh báo khi gỡ worktree còn giữ sổ duy nhất (R-80) (cỡ S; sau: T-5799; files: scripts/xt_ledger_backup.py, tests/test_ledger_backup.py) — Gate: `python3 -m unittest tests.test_ledger_backup`

### Đợt 9 — Đo hiệu quả, phần miễn phí (P2 viết lại)

- [x] `T-5842` Dùng dữ liệu đã có: USD theo dải ngữ cảnh mỗi tin nhắn, và chi phí mỗi task ở ba dự án sản phẩm nếu có transcript. Ghi rõ đây là quan sát, không phải nhân quả (cỡ M; sau: T-5797, T-5799; files: scripts/xt_eng/cost_baseline.py, docs/ops/COST-BASELINE.md, tests/test_cost_baseline.py) — Gate: `python3 -m unittest tests.test_cost_baseline`
- [x] `T-5843` Đăng ký trước luật quyết kèm mô phỏng: đạt nhầm ≤ 5 %, lực ≥ 80 % ở mức hiệu quả đã khai. Đưa luật cũ của P2 vào thì test phải đỏ. Thay 7 ngày chờ lỗi bằng bộ nghiệm thu ẩn có đột biến (R-75, R-76) (cỡ M; sau: T-5842; files: docs/ops/PRODUCT-BENCH-PREREG.md, scripts/xt_eng/bench_power.py, tests/test_bench_power.py) — Gate: `python3 -m unittest tests.test_bench_power`
- [x] `T-5844` Bộ chạy đo sản phẩm dựng từ chuỗi Design-First đã có, thử bằng agent giả. Thiếu usage, vượt trần hoặc sai băm thì từ chối (R-74) (cỡ L; sau: T-5843; files: scripts/xt_eng/product_bench.py, tests/test_product_bench.py) — Gate: `python3 -m unittest tests.test_product_bench`
- [x] `T-5846` Giảm thời gian `xt.py --help` ở WSL xuống ≤ 250 mili giây: đo lại sau T-5829, tìm phần tốn nhất (thân mô-đun, dựng argparse, biên dịch) rồi mới chọn cách; không đạt thì ghi số đo và quyết định giữ (tách từ T-5827; R-51) (cỡ M; sau: T-5827, T-5829; files: scripts/xt.py, docs/adr/, research/) — Ghi chú: không đạt, 510 mili giây; giữ nguyên theo D-963 — Gate: `python3 -m unittest tests.test_contract_surface`
- [x] `T-5847` CI: ca đột biến của gói `web-api-ts` chỉ chạy khi gói hoặc bộ chạy ca đổi; ca `clean` và lần đẩy lên `main` giữ nguyên (phát sinh khi đo mốc đợt 6; D-962) (cỡ S; sau: T-5828; files: .github/workflows/pack-web-api.yml, tests/pack_mutants.py, tests/test_packs.py, tests/test_ci.py) — Gate: `python3 -m unittest tests.test_packs`
- [x] `T-5845` Nghiệm thu PLAN: đo lại các mốc ở mục "Khi nào coi là đạt", ghi vào GO-NO-GO kế tiếp (cỡ S; sau: T-5819, T-5822, T-5826, T-5828, T-5831, T-5832, T-5833, T-5834, T-5835, T-5838, T-5840, T-5841, T-5844, T-5846, T-5847; files: docs/ops/, PROGRESS.md, CHANGELOG.md) — Ghi chú: kết quả ở cột "Nghiệm thu" bên dưới; ba mốc chưa trọn, chép vào GO-NO-GO khi cắt bản kế — Gate: `python3 scripts/xt.py progress-check`

## Khi nào coi là đạt

| Đợt | Mốc đo | Lúc lập PLAN | Nghiệm thu 2026-12-24, `main` ở `e221b028` |
|---|---|---|---|
| 1 | Sổ audit xanh với ngày giả 2027-02-01. Bản kế tiếp công bố sau khi CI của commit đó xanh | 165 lỗi. 13 trên 14 bản công bố trước CI | **Đạt một phần.** `audit check --today 2027-02-01` thoát 0. Nửa sau chưa đo được: chưa cắt bản nào từ khi có T-5802; `tests.test_release_contract` xanh |
| 2 | Không đường ghép nào làm mất trạng thái mà không báo | Ít nhất 6 đường mất im lặng | **Đạt** trên các ca đã biết: `test_blueprint_pair`, `test_blueprint_drift`, `test_app_compose` xanh |
| 3 | Từ thư mục trống, làm đúng README thì mở được trang ở cả hai gói, ba lần liên tiếp trong CI | Gói web dừng ở bước 3 | **Đạt.** `pack-first-run` xanh sáu lần liên tiếp trên `main` |
| 4 | 65 trên 65 MUST có lệnh kiểm đo đúng mệnh đề, hoặc ghi rõ phần chưa phủ | 29 đủ | **Đạt.** `test_blueprint_must`, `test_blueprint_evidence` xanh; phần chưa phủ ghi ở từng mục |
| 5 | Các ca thiếu `python3` và guard hỏng không thoáng hơn lúc guard lành | 5 ca lọt khi thiếu `python3`, 2 ca lọt khi guard hỏng | **Đạt.** `test_hook_failure_modes` xanh |
| 6 | Hook ≤ 250 mili giây ở WSL. Phút máy mỗi PR giảm ít nhất 25 % | Khoảng 550 mili giây. 139–157 phút | **Hook đạt** khi có dòng ghim: 143 mili giây, có hiệu lực từ bản phát hành kế. **Phút máy KHÔNG đạt**, xem dưới |
| 7 | 18 trên 20 câu hỏi tìm đúng yêu cầu | Chưa có lệnh tìm | **Đạt.** 37 trên 40 ở bộ câu hỏi mù thứ ba (T-5833) |
| 8 | Hai dự án ở 3.34.0 nâng lên rồi lùi về đúng nội dung cũ | Chưa thử trên dự án thật | **Đạt.** [Diễn tập](../ops/UPGRADE-REHEARSAL.md) trên bản chép hai dự án thật; lùi bằng `git revert` |

**Phút máy mỗi PR** (cộng mọi job của lượt cuối, đo qua API):

| Loại PR | Trước (#1395…#1407) | Sau (#1426…#1439) |
|---|---|---|
| Có chạy `pack-web-api` | 165–181 | 154–185 |
| Không chạy `pack-web-api` | 147–148 | 124–134 |

Workflow `CI` giảm từ 142–157 còn 114–133 phút nhờ T-5828, nhưng `pack-web-api` tăng từ 18 lên 46–51 phút khi thêm ca đột biến. T-5847 bớt
khoảng 32–35 phút ở PR không đụng gói; đo ở #1444 còn 139 phút, vẫn chưa tới mức giảm 25 %; PR có đụng gói (#1443) vẫn tốn 184 phút. Phần còn lại là hai lượt trọn bộ test
(Python 3.15 và 3.13), giữ lại vì mỗi lượt bắt một loại lỗi khác nhau.

## Việc cần chủ dự án

| Việc | Vì sao chỉ chủ làm được | Cần trước | Nếu chưa trả lời |
|---|---|---|---|
| ~~Xác nhận địa chỉ PayPal đúng (R-08)~~ | Chủ đã xác nhận 2026-12-24: `paypal.me/donhanhcungban` là đúng; README sửa chữ hiển thị cho khớp | — | — |
| ~~Vì sao 9 dự án không có blueprint, và có muốn chúng dùng không~~ | Chủ đã quyết 2026-12-24 (D-964): tám dự án dùng blueprint, `stored` giữ harness | — | — |
| Mức `risk` của cả 17 dự án; `type` của stored, Dhcb-Tools, Sales-Hunter, X-Studio (phần còn lại của T-5797) | Mức rủi ro là quyết định của người chịu trách nhiệm | Đợt 2 | Sổ để trống, `registry --usage` vẫn chạy |
| Chuyển `XT_STEWARD_TOKEN` vào môi trường giới hạn nhánh, hoặc dùng GitHub App; bật bản phát hành bất biến | Khoá thật và quyền quản trị | Đợt 5 | T-5826 chỉ báo lệch |
| Khởi động phiên thử sandbox (T-5286) ở một dự án mẫu trong WSL | Cần phiên thật trên máy của chủ | Đợt 5 | Giữ tuỳ chọn, xét lại hạn ở T-5799 |
| Mở lại D-889 và đặt trần USD cho phép đo sản phẩm | Dịch vụ trả phí | Sau T-5844 | Dừng ở phần miễn phí |
| Nhịp phát hành cho dự án đích: đề xuất kênh ổn định hai tuần một bản, cộng bản vá bảo mật | Đổi luật "cắt bản sớm" | Đợt 8 | Giữ nhịp hiện tại |
| Mời 5–6 người mới thử bản đã sửa để tìm chướng ngại | Cần người thật | Sau đợt 3 | Chỉ dùng số đo máy của T-5813 |
| Người dự phòng có quyền ký và xoay khoá | Hiện chỉ một người giữ quyền | Trong quý | Ghi thành rủi ro mở |

## Nếu chủ mở lại phép đo trả phí

1. **Chặng 1:** bốn cặp trên bốn đề khác nhau. Nhánh A là gói mẫu thuần, nhánh B là gói mẫu cộng quy trình.
2. **Dừng ngay** nếu chi phí trung bình nhân của B so với A lớn hơn 1,10.
3. **Chặng 2:** số cặp tính theo độ phân tán đo được ở chặng 1.
4. **Không kết luận theo từng ngành** khi ngành đó chưa đủ số cặp đăng ký trước.
5. Nếu tắt Design-First ở nhánh B, ghi rõ B không còn là cấu hình mặc định (D-881).

## 34 gói của kế hoạch gốc đi đâu

| Gói gốc | Xử lý | Vào đâu |
|---|---|---|
| P0.01 | Đã làm trong lượt quét | Hồ sơ bằng chứng §3 |
| P0.02, P0.03 | Giữ, mở rộng | T-5811, T-5812, T-5813, T-5814 |
| P0.04, P0.05, P0.06 | Giữ, thêm ca và gộp định dạng | T-5806 đến T-5810 |
| P0.07 | Giữ | T-5817 |
| P0.08 | Giữ. Phần phân loại đã xong sơ bộ | T-5816, T-5818, T-5819, T-5820 |
| P0.09 | Giữ, thêm điều kiện CI | T-5802, T-5821 |
| P1.01 | Dùng `test_contract_surface` có sẵn, thêm mốc tốc độ | T-5805, T-5827 |
| P1.02 | Kéo lên trước P0.04 | T-5805 |
| P1.03 | Hoãn tới khi khối lá tách xong | Sau T-5829 |
| P1.04, P1.05 | **Thay.** Không thêm chế độ Lite (D-650). Làm gọn lần đầu của quy mô S | T-5811, T-5836, T-5840 |
| P1.06 | **Thay** mục tiêu giảm 30 % ký tự bằng tìm đúng yêu cầu | T-5833 |
| P1.07 | Thu hẹp: sửa lọc và form ghép, không thêm bảng điều khiển (ADR-0038) | T-5809, T-5832 |
| P1.08, P1.09 | Đổi mục đích: tìm chướng ngại, không so nhanh chậm | Việc cần chủ |
| P2.01 | **Viết lại** luật quyết | T-5843 |
| P2.02, P2.07 | **Thay** 7 ngày chờ bằng nghiệm thu ẩn | T-5843 |
| P2.03 | **Thay** công cụ | T-5844 |
| P2.04, P2.05, P2.06, P2.08 | Khoá sau quyết định của chủ | Mục "Nếu chủ mở lại" |
| P3.01 | Chọn theo dữ liệu 17 dự án, không theo ngành của P2 | T-5797 |
| P3.02 | Thu hẹp thành ma trận hỗ trợ | T-5839 |
| P3.03, P3.04 | Hoãn. Mở khi ít nhất hai dự án thật cần cùng một gói hoặc mô-đun | — |
| P3.05 | Giữ phần sổ đăng ký chỉ đọc | T-5797 |
| P3.06 | Giữ, làm trên dự án thật | T-5838 |
| P3.07, P3.08 | Hoãn tới khi sổ đăng ký có dữ liệu | — |

## Không làm

- Không thêm luật guard để đuổi từng cách viết lệnh. Chỉ thêm khi có ca từ phiên thật (ADR-0166).
- Không siết trần kích thước thư mục. Trần rộng là quyết định của chủ (ADR-0092).
- Không mở lại truy xuất mã T-5518…T-5523 (D-852, D-853).
- Không bắt đóng 886 SHOULD của repo khung (ADR-0012).
- Không gộp hàng loạt mục gần trùng. Phần lớn là mục sàn cố ý lặp.

## Rủi ro

| Rủi ro | Dấu hiệu | Cách đỡ |
|---|---|---|
| Hạn 2027-01-21 bị dời hàng loạt như lần trước | T-5799 chỉ đổi ngày, không đổi trạng thái | Mỗi hàng giữ lại phải ghi điều kiện mới |
| Đổi định dạng blueprint làm hỏng dự án đích | Ghép lại bản cũ mất trạng thái | T-5806 thử với blueprint từ 3.29, 3.34, 3.40, 3.48 |
| Bytecode ghim băm mở lỗ mới ở guard | Tệp giả được nạp | Rà đối kháng độc lập, lệch là biên dịch từ nguồn |
| Quá nhiều việc cùng lúc | Hơn ba nhánh mở | Theo thứ tự đợt; đợt 5 trở đi chỉ mở khi đợt 1 đã xong |
