# Quyết định thiết kế

Bản đầy đủ của từng quyết định ở [`adr/`](adr/). Trang này tóm tắt và dẫn link. Quay lại [README](../README.md).

[Đề xuất nâng cấp theo quy mô dự án và tác vụ quản trị](autopilot/PLAN-integrated-upgrade-2026-11-27.md).

## Khi đọc quyết định cũ

Xem [ADR-0211](adr/0211-decision-index.md) về cách tra các đính chính.

Các ADR lưu quyết định tại thời điểm viết. Bảng này đối chiếu phần thay đổi với mã tại `7f8cd24f` ngày 31/12/2026.

| ADR gốc | Phần cần đọc cùng |
|---|---|
| 0008, 0009, 0014 | [ADR-0029](adr/0029-two-executor-tiers-milestone-audit-release-check.md) làm rõ việc phân công, kiểm tra theo mốc và cổng phát hành. ADR-0033 thay phần kiểm theo mốc của pha build. |
| 0017, 0018, 0019 | [ADR-0040](adr/0040-build-phase-local-actions-allowed.md) phân biệt quyền thao tác cục bộ trong pha build với quyền gộp PR. Ba dạng `git reset --hard`, `git clean` và `dd` ở ADR-0017 §2 do [guard](../.claude/hooks/guard.py) xét theo ngữ cảnh. Chúng không có trong [danh sách cấm tĩnh](../.claude/settings.json). |
| 0023, 0024, 0027 | [ADR-0028](adr/0028-single-merge-eligibility.md) thống nhất điều kiện gộp, bao gồm review đúng head khi bắt buộc. Đọc tiếp ADR-0032 và ADR-0036 trước khi áp dụng hướng dẫn về `merge-gate`. |
| 0031 | ADR-0031 được làm rõ ở [ADR-0040](adr/0040-build-phase-local-actions-allowed.md) về quyền cục bộ và [ADR-0041](adr/0041-build-phase-minimal-gates.md) về cổng tối thiểu. |
| 0034 | [ADR-0039](adr/0039-minimal-target-ci-jobs.md) thay phần chia job theo từng tác vụ của ADR-0034. |
| 0052 | Đường lùi ghi `perf compare --schema 1` không dùng được. Kiểm giao diện bằng `python3 scripts/xt.py perf compare --help`. Lệnh so sánh nhận hai tệp, ví dụ `perf compare truoc.json sau.json`. |
| 0053, 0059 | ADR-0059 §6 bổ sung PR cắt bản, lượt cuối chưa kết luận và `review_identity` vào các trường hợp xét `rethink`. Xem ADR-0062 về thay đổi lượt rà. Khi phát hành, kiểm cả hàng `review_debt` trong `release-check` theo ADR-0057, kể cả khi PR đã gộp. |
| [0094](adr/0094-python-313-floor.md) | Để tính chi phí chạy Python 3.13, xem ma trận `compat-py313` của [CI](../.github/workflows/ci.yml). Tại mốc đối chiếu, ma trận có 10 phần chạy riêng ngoài 10 phần của `test`. |

## Chỉ mục theo số

- [ADR-0001](adr/0001-framework-as-id-library-with-machine-composition.md): khung là thư viện ID, máy ghép và máy kiểm "xong".
- [ADR-0002](adr/0002-harness-stop-points-and-evidence-hooks.md): hook chặn hành động nguy hiểm, Stop hook đọc bằng chứng.
- [ADR-0003](adr/0003-scale-s-floor-only.md): ở quy mô S chỉ sàn (baseline, hồ sơ, ngành) là MUST.
- [ADR-0004](adr/0004-scale-m-module-must-cap.md): ở quy mô M mỗi module tối đa 4 MUST, phần vượt là `MUST@L`.
- [ADR-0005](adr/0005-audit-with-machine-support.md): audit có máy đỡ — sổ máy đọc, `xt.py audit plan/check`.
- [ADR-0007](adr/0007-rename-technical-identifiers-to-xtemplates.md): định danh kỹ thuật theo tên X-Templates
  (`.xtemplates/`, `xt.py`, `xt.yaml`, `XT_*`); `install.py` tự chuyển dự án đã cài bản ≤ 2.x. Thay ADR-0006.
- [ADR-0008](adr/0008-main-session-self-approves-decisions.md): phiên chính tự duyệt điểm quyết định chuyên môn
  theo tiêu chí chất lượng cuối, ghi `D-NNN`; điểm dừng về hành động không tự duyệt (cơ chế sau: ADR-0018).
- [ADR-0009](adr/0009-single-session-autopilot.md): autopilot chạy một phiên đến khi xong (compaction có checkpoint),
  việc cần người `loop defer` gom cuối phiên.
- [ADR-0010](adr/0010-feedback-from-target-projects.md): phản hồi từ dự án đích về khung qua `FB-NNN` + Routine gộp
  → PR nháp, người duyệt trước khi công khai.
- [ADR-0011](adr/0011-gate-fail-closed-in-autopilot.md): trong vòng autopilot, `lint`/`test` rỗng hoặc no-op làm cổng đỏ.
- [ADR-0012](adr/0012-blueprint-by-scale-and-task-iteration-cap.md): `BLUEPRINT.md` chỉ chứa MUST theo quy mô,
  SHOULD/MAY ở `BLUEPRINT-BACKLOG.md`; trần vòng một phiên chỉ đếm task.
- [ADR-0013](adr/0013-machine-decides-when-to-merge.md): `xt.py merge-check` quyết khi nào merge PR; tự merge chỉ
  bằng lệnh ghim head (mức tự chủ: ADR-0015/0024).
- [ADR-0015](adr/0015-auto-merge-on-open-l3.md): mức `merge_autonomy: L3` (mặc định, chủ repo yêu cầu) — máy merge
  mọi làn trừ ngoại lệ cứng (chính sách review hiện hành xem ADR-0079); cơ chế auto-merge thay bởi ADR-0036 (merge ghim head).
- [ADR-0014](adr/0014-pr-per-slice-and-machine-merge.md): mỗi lát code một PR; máy tự merge khi `merge-check` cho
  phép bằng lệnh ghim head (`gh pr merge`, REST `PUT …/merge` có `sha`, MCP `merge_pull_request` có `expectedHeadSha`).
- [ADR-0016](adr/0016-l3-keeps-hard-exceptions.md): ở L3 PR chạm tiền/dữ liệu người dùng thật/auth/mật mã/bí mật
  vẫn người merge (`merge-check` trả `hard`, guard chặn merge) — tắt được bằng ADR-0020.
- [ADR-0017](adr/0017-allow-all-bash-behind-fences.md): `permissions.allow` gồm `Bash` — mọi lệnh Bash không hỏi;
  hàng rào là `deny`/`ask` của settings và hook guard.
- [ADR-0018](adr/0018-deny-dangerous-allow-rest.md): guard không hỏi người — lệnh nguy hiểm/không đảo ngược bị
  chặn, còn lại cho chạy; `XT_GUARD_POLICY=strict` giữ hành vi hỏi cũ.
- [ADR-0019](adr/0019-hard-exceptions-denied-under-no-ask.md): dưới chính sách không hỏi, merge PR ngoại lệ cứng
  (`hard`) bị chặn — người merge (bật auto-merge bị chặn phẳng ở mọi PR — ADR-0036).
- [ADR-0020](adr/0020-hard-exceptions-owner-opt-out.md): chủ dự án tắt được chốt người của ngoại lệ cứng
  (`xt.yaml` `merge_hard_exceptions: auto` đã commit ở nhánh đích; thiếu khoá = `human`; PR đổi khoá luôn người merge);
  repo khung `auto`; mẫu dự án đích `auto` từ 3.24.0 (chủ repo 2026-10-25, D-176; trước đó `human`).
- [ADR-0021](adr/0021-merge-watch-after-opening-pr.md): mở PR xong chạy nền `xt.py merge-watch` (30 giây/lần, gọi lại
  `merge-check`) tới khi PR đã merge hoặc cần hành động.
- [ADR-0022](adr/0022-production-grants-in-plan.md): duyệt kế hoạch = một lần người duyệt mục Ủy quyền production
  (`- grant:` trong PLAN.md, máy kiểm `xt.py grant-check`); PR đổi grant/khoá luôn người merge; hạn mức autopilot mặc định x2.
- [ADR-0023](adr/0023-merge-gate-required-check.md): required check `merge-gate` (`pull_request_target`) đỏ khi
  `merge-check` báo `hard` mà PR đang bật auto-merge — bỏ bởi ADR-0036 (stub xanh tới khi chủ repo gỡ khỏi ruleset).
- [ADR-0024](adr/0024-auto-merge-after-clean-review.md): merge theo làn — PR quan trọng (làn chuẩn) `reviewer` rà sạch
  mới merge, PR làn nhanh merge khi CI xanh — luôn bằng lệnh ghim head (cơ chế: ADR-0036).
- [ADR-0025](adr/0025-merge-by-lane-state-machine-in-code.md): luật merge theo làn nằm trong code — `xt.py pr next`
  trả một hành động kế tiếp, `pr reviewed` ghi kết quả review ở đúng head.
- [ADR-0026](adr/0026-autopilot-evidence-write-denied.md): ghi/xoá tay `.autopilot/` (bằng chứng, trạng thái vòng,
  sổ review) bị chặn, không chỉ hỏi.
- [ADR-0027](adr/0027-pr-steward-on-github.md): workflow `pr-steward` trên GitHub merge ghim head PR đủ
  tiêu chuẩn khi CI xanh và không còn phiên agent (tắt auto-merge do người bật — ADR-0036); `pr reviewed` đăng kết quả review lên PR.
- [ADR-0028](adr/0028-single-merge-eligibility.md): một điều kiện "được merge" (`merge_eligibility`) cho
  `merge-check`, `pr next`, guard và steward khi `merge_review: required` (ADR-0079).
- [ADR-0029](adr/0029-two-executor-tiers-milestone-audit-release-check.md): hai tầng executor (`executor-deep`) có
  chuyển cấp sau 2 lần đỏ, mốc PLAN → audit delta, `pr reviewed --inconclusive`, `release-check` (G7 máy đọc).
- [ADR-0030](adr/0030-essential-items-not-capped-at-m.md): mục `essential` không bị trần MUST ở M khi fact bật
  (`compose --feature`), thí điểm `08-backend/authn-authz.md`.
- [ADR-0031](adr/0031-delivery-phase-build-harden.md): `delivery_phase: build|harden` — pha build merge PR làn chuẩn
  ngoài ngoại lệ cứng khi CI xanh, review ghi nợ; `release-check` đòi `harden` và hết nợ review trước G7.
- [ADR-0032](adr/0032-merge-check-review-verdict.md): `merge-check` trả verdict `review` (exit 1, không gợi lệnh
  merge) khi CI/làn cho merge mà review ở head chưa hợp lệ — thay ADR-0028 §2.
- [ADR-0033](adr/0033-build-phase-lean-autopilot.md): pha build tối giản autopilot — audit delta theo mốc gom về
  trước G7, reviewer chỉ khi `pr next` trả `review`, `PROGRESS.md` cập nhật theo lát.
- [ADR-0034](adr/0034-target-ci-ruleset-minimal-max-parallel.md): CI, E2E và ruleset dự án đích tối thiểu khi triển
  khai ban đầu, song song tối đa — matrix tĩnh không job lập kế hoạch, job `e2e`, ruleset không strict (nay 2 check `quality`, `gitleaks` — ADR-0036); không CD.
- [ADR-0035](adr/0035-merge-gate-workflow-run-check-run.md): `merge-gate` qua `workflow_run` + check-run REST — bỏ
  bởi ADR-0036, không triển khai.
- [ADR-0036](adr/0036-pinned-merge-no-auto-merge-drop-merge-gate.md): máy không bao giờ bật auto-merge của GitHub
  (guard `deny`, mã `AUTO_MERGE_ENABLE`); mọi đường merge của máy (phiên qua `pr next`, steward `--apply`) ghim head sau
  `merge-check` = `merge` ở đúng head, CI chưa xong → `wait`; bỏ required check `merge-gate` (thay ADR-0023, ADR-0035).
- [ADR-0037](adr/0037-reviewers-only-in-harden.md): reviewer chỉ ở pha `harden`; chuyển `harden` chỉ khi lên production (một chiều).
- [ADR-0038](adr/0038-local-app-on-xt.md): app web cục bộ `xt.py app` chỉ đọc, không chạy lệnh.
- [ADR-0039](adr/0039-minimal-target-ci-jobs.md): CI mẫu dự án đích 3 job: `gate` ∥ `e2e` → `quality`.
- [ADR-0040](adr/0040-build-phase-local-actions-allowed.md): pha `build` guard cho chạy mọi hành động chỉ tác động trong dự án/thư mục tạm.
- [ADR-0041](adr/0041-build-phase-minimal-gates.md): pha `build` không áp sàn Gate M/L, không `dev-task.sh gate` trước push (cổng commit vẫn chạy), không trần 150 dòng.
- [ADR-0042](adr/0042-release-check-attack-and-perf.md): `release-check` chạy `attack`/`perf` của `xt.yaml` trước phát hành.
- [ADR-0043](adr/0043-size-budget.md): trần byte đóng băng bề mặt 3.x (file hướng dẫn, thư mục mã/hook/mảng 11).
- [ADR-0044](adr/0044-reviewer-higher-capability.md): reviewer năng lực cao hơn người viết (bậc model, hoặc cùng họ effort cao hơn) thay "khác họ".
- [ADR-0045](adr/0045-split-by-context-measure-before-fold.md): tách agent con chỉ vì context; đổi kiến trúc agent qua eval so sánh; đo trước khi đổi mặc định giao việc.
- [ADR-0046](adr/0046-autopilot-build-complete-harden.md): `/autopilot` = pha build, `done` không đòi hết MUST blueprint; `/complete` = pha harden (audit, nợ review, hoàn thiện, `release-check`, GO-NO-GO); sàn an toàn không đổi.
- [ADR-0047](adr/0047-build-loop-until-audit-clean.md): pha build không chờ người — mẫu dự án đích `merge_hard_exceptions: auto`; `/autopilot` lặp đợt build → `/audit delta` → đợt kế tới khi hết việc và audit toàn diện sạch, rồi **đề xuất** `/complete` (không tự chạy); `loop init` đợt kế (sau `loop verify --all` trên cây có PLAN mới) không bị vòng `done` chặn và mang việc chờ người cùng ID; workflow gắn tag sau khi ứng viên trên `main` có kết quả GO và phê duyệt khớp nội dung.
- [ADR-0048](adr/0048-optimize-skill-and-field-loop.md): `/optimize` chỉ cho ngân sách đang đỏ có số (`release-check` hàng `perf`, `docs/ops/FIELD-<ngày>.json` do người xuất — agent không cầm khoá production; giai đoạn sản phẩm 3 thêm mục tiêu chưa đỏ, `LOOP-OPT-017`); người xác nhận spec/UX/bảo mật **một lần** ở `GO-NO-GO.md`; bản chỉ tối ưu nghiệm thu delta; `LOOP-OPT-005` MUST@M.
- [ADR-0049](adr/0049-workflow-in-fanout-skills.md): `/audit` và `/research` nhiều mục dùng tool Workflow khi người gõ trực tiếp và có tool (cùng luật nhánh subagent: agent chỉ đọc, lô ≤ 5, phiên chính gộp và quyết; gọi từ `/autopilot`/`/complete` → subagent); không bật `ultracode` mặc định.
- [ADR-0050](adr/0050-raise-dir-size-caps.md): trần tổng byte thư mục (`scripts/`, `.claude/hooks/`, `framework/11-autonomous-loop/`) nâng thêm 1 MiB mỗi nhóm theo chủ repo; trần từng file nạp đầu phiên giữ nguyên.
- [ADR-0051](adr/0051-split-session-attach-from-resume.md): Đã triển khai `loop attach` để gắn phiên, `loop resolve` để giải quyết việc chờ và `loop unblock` để mở lại vòng. `loop resume` giữ nghĩa cũ (D-201).
- [ADR-0052](adr/0052-loop-state-rev-progress-perf-v2-next-step.md): Đã triển khai các lát 0–2 về `rev`, tiến triển theo task, mẫu perf v2 và `loop next-step` chỉ đọc. Xem ADR-0071 cho lát 3 về `perf trial`.
- [ADR-0053](adr/0053-review-round-budget-per-pr.md): ngân sách review mỗi PR — hai lượt chưa sạch rồi `pr next` trả `rethink`, thêm lượt qua `pr rethink --decision D-NNN`; review trước PR dùng cho đúng head (D-209; phần duyệt của PLAN-phase-gated-review). Quyết định 2 thay bởi ADR-0059.
- [ADR-0054](adr/0054-fail-closed-unavailable-state-lock-and-guard-loader.md): không ghi state khi thiếu khoá, không thực thi khi guard lỗi nạp (fail-closed).
- [ADR-0055](adr/0055-optional-install-policy-presets.md): preset chính sách cài đặt tuỳ chọn (`install.py --preset`).
- [ADR-0056](adr/0056-delivery-speed-review-scope-ci-gate-ids.md): tốc độ giao hàng — lỗi có từ trước không chặn PR (sổ audit chặn phát hành), CI là cổng đầy đủ mọi pha, `loop decide` đánh số qua nhánh remote (D-221).
- [ADR-0057](adr/0057-merged-review-covers-release-debt.md): `release-check` coi nợ review là đã phủ khi mọi commit chạm file là squash của PR có review sạch ở head (dấu `xt-review` trên GitHub) — bớt PR sổ chỉ để dời SHA sau squash-merge (D-222).
- [ADR-0058](adr/0058-product-stages-machine-lock.md): ba giai đoạn sản phẩm MVP → hoàn thiện → tối ưu khoá bằng máy (`xt.py stage`, sổ `docs/autopilot/STAGE.json`); người duyệt mặc định (`stage approve`), ngoại lệ MVP theo ADR-0069; PLAN khai giai đoạn, `release-check` hàng `stage` (D-239).
- [ADR-0059](adr/0059-review-twice-fix-once-debt.md) (§1–2 thay bởi ADR-0062): review 2 lần, sửa 1 lần — hết lượt thì `pr next` trả `debt`, phát hiện 🟠/🟢 còn lại ghi nợ ở sổ audit (`nợ-review: #N`, `pr debt`) rồi tiếp tục, 🔴 vẫn `pr rethink`; nợ trả cuối pha (`audit check --strict`) (luật chủ dự án 2026-10-30, D-257).
- [ADR-0060](adr/0060-task-skills.md): sáu skill theo tác vụ phát triển (`/debug`, `/tdd`, `/ui-verify`, `/upgrade`, `/migrate-db`, `/incident`), tuỳ chọn cho dự án đích.
- [ADR-0144](adr/0144-ui-design-capability.md): `/ui-design` dẫn từ brief tới UI chạy được, nạp kiến thức theo tác vụ và dùng `/ui-verify`; [nghiên cứu frontend/UI/UX](../research/2026-12-07-frontend-design-capability.md), không thêm lượt reviewer mặc định.
- [ADR-0145](adr/0145-focused-ui-ux-skills.md): chọn lọc mục 06 của stored để thêm `/ui-system`, `/ui-motion`, `/ux-flow` và reference tinh chỉnh thị giác; [phạm vi nguồn, lựa chọn và kiểm chứng](../research/2026-12-08-stored-ui-ux-skills.md).
- [ADR-0146](adr/0146-project-specific-ui-ux-catalog.md): thêm 19 specialist để agent chọn theo dự án; [catalog 24 skill UI/UX](../framework/06-design-ux/skill-catalog.md), [nguồn và bằng chứng](../research/2026-12-08-ui-ux-specialist-catalog.md). Tổng repo 40 skill khi ban hành ADR-0146 (nay 58, xem [catalog toàn khung](../framework/skill-catalog.md)); method đọc theo nhiệm vụ, phân phối qua installer hiện có.
- [ADR-0061](adr/0061-adaptive-agent-topology.md): Đã triển khai `loop status --json` với `topology`, `plan waves` và số đo thời gian tới xanh trong `loop stats`. [ADR-0135](adr/0135-parallel-wave-default-three.md) đổi mặc định từ 4 xuống 3.
- [ADR-0062](adr/0062-review-once-risk-tiers.md): review 1 lần theo ba mức rủi ro — thấp = làn nhanh (CI + tự rà diff, máy merge ghim head), trung bình = một review logic/phạm vi/test, cao (ngoại lệ cứng kể cả đã miễn, schema/migration) = một review độc lập bắt buộc cả ở pha build; 🔴 sửa rồi `pr debt --fixed`, 🟠/🟢 ghi nợ rồi merge; `release-check` thêm migration/rollback/nghiệm thu (cấu hình chủ dự án 2026-11-01, D-295).
- [ADR-0063](adr/0063-guard-canonical-subset.md): guard chỉ cho chạy tập con bash nó đọc chắc (backtick, nháy/ngoặc không đóng, `$IFS`, `~N`, brace bung `#`, mã động, đăng dấu review…) — ngoài tập con thì chặn (`BUDGET`) thay vì vá từng ca lách (D-299).
- [ADR-0064](adr/0064-multi-provider-harness.md) (D-303): harness đa nhà cung cấp — một lõi chính sách trung lập, adapter mỏng theo công cụ (Codex, Gemini CLI, Cursor, Copilot CLI, Grok Build, OpenCode), sàn chung bằng git hook, vòng lặp ngoài `loop run --agent`, sandbox kiểm bằng `doctor`; nghiên cứu `research/2026-11-02-multi-provider-harness.md`.
- [ADR-0065](adr/0065-guard-allowlist-dynamic-expansion.md) (D-322): guard xét mở rộng động theo danh sách trắng — từ lệnh dựng lúc chạy, tách/gán theo tên động (`IFS`), heredoc đọc lại, dữ liệu thành mã (`mapfile -C`, `${x@P}`) → `BUDGET`; không suy cấu trúc lệnh để miễn.
- [ADR-0066](adr/0066-guard-written-file-reuse.md) (D-327): tệp do chính lệnh ghi mà tên được nhắc lại ở chỗ khác của lệnh (trừ lệnh chỉ đọc trong danh sách trắng) → `BUDGET` — không liệt kê trình chạy (AUD-SEC-406).
- [ADR-0067](adr/0067-guard-static-limit-layered-defense.md) (D-331/D-332): tên tệp/mô-đun dựng lúc chạy trong lệnh tự ghi tệp — giới hạn phân tích tĩnh, chấp nhận có hạn 2027-01-21 (thay một phần ADR-0065); dạng nguyên văn vẫn phải chặn.
- [ADR-0068](adr/0068-software-factory-direction.md) (D-353): định hướng xưởng phần mềm — lõi hiện có + gói sản phẩm có phiên bản (`framework/templates/packs/<stack>/`, stack hotel-manager) + hợp đồng bằng chứng/phát hành có kiểu (evidence v3 thêm trường, `release-check` thêm `promotion`) + registry file; năm lát A–E, mỗi lát một PLAN/PR riêng.
- [ADR-0069](adr/0069-agent-stage-approval.md) (D-352): agent tự nghiệm thu giai đoạn sản phẩm khi `xt.yaml` (cây và bản đã commit ở nhánh chính) khai `stage_approval: agent` — duyệt bản trình còn nguyên, `next-step` trả `stage-approve`; `init --adopt`, dạng mờ vẫn chỉ người (thay một phần ADR-0058).
- [ADR-0070](adr/0070-archive-repo-history.md) (D-354): lịch sử của chính repo khung (PLAN đã đóng, báo cáo audit, GO-NO-GO và ghi chép đo cũ) vào [`docs/archive/`](archive/README.md) — `framework/` giữ nguyên (ID "Ngừng dùng", Nguồn + ngày); số task không tái sử dụng (`xt.py` quét cả kho); `.ignore` để tìm kiếm mặc định bỏ qua kho.
- [ADR-0071](adr/0071-perf-trial.md) (D-356, D-360, D-366, D-368, D-370, D-371, D-372): `perf trial` — máy quản lý trọn một lần thử tối ưu: baseline = đầu nhánh mặc định do máy chủ báo, đo xen kẽ base/`start_head`/candidate ở cây dựng lại từ tree object, cấu hình và công cụ chấm từ commit gốc, held-out lúc finish, falsifier ghi trước, giữ/thu hồi tự động, sổ bền `.autopilot/` dựng PERF-LOG; lát 3 của ADR-0052, triển khai T-3700…T-3707.
- [ADR-0072](adr/0072-review-dir-caps-after-2x.md) (D-373): `.claude/hooks/` vượt 2× mốc 2026-10-26 do bản vá guard #433–#442 — giữ trần `DIR_CAPS`, mốc mới 2026-11-05 cho hooks, cổng máy `SIZE_MARKS` (mỗi nhóm ≤ 2× mốc gần nhất); T-3709 đo chi phí compile `guard.py`.
- [ADR-0073](adr/0073-own-permissions-hook-form.md) (D-383): `harness_permissions: own` giữ dạng lệnh hook sẵn có của dự án — có lệnh khung dạng `${CLAUDE_PROJECT_DIR}` thì giữ tuyệt đối, không có thì tương đối (AUD-HAR-301).
- [ADR-0074](adr/0074-agent-release-signoff.md) (D-401): chủ repo cho agent ký §5 GO-NO-GO — khoá `release_signoff: agent` (cây + nhánh chính, chỉ người đổi), `xt.py release-sign` chỉ ký khi `release-check` không FAIL và chỉ còn chữ ký, ô tên ghi `agent`; mẫu dự án đích để trống.
- [ADR-0075](adr/0075-end-to-end-factory.md) (D-419): xưởng đầu-cuối theo chủ dự án 2026-11-11 — ý tưởng tới bản dev có receipt không hỏi người; song song khi `files:` không giao và diff nằm trong `files:`; agent ký/duyệt ở mọi quy mô qua khoá chỉ người bật; việc người gom một checklist sau bản dev; cơ chế chất lượng bù merge trước phần nới. Việc: [PLAN-factory-e2e](autopilot/PLAN-factory-e2e.md); đặc tả: `docs/specs/SPEC-factory-*.md` (D-422…D-424).
- [ADR-0183](adr/0183-blueprint-format-2.md) (D-944): blueprint định dạng 2 ghi đủ đầu vào của lần ghép, ghi hai tệp như một khối.
- [ADR-0184](adr/0184-guard-covers-powershell-and-mcp.md) (D-949): guard phủ tool PowerShell và tool MCP chạy lệnh, ghi tệp cục bộ.
- [ADR-0185](adr/0185-hooks-fail-closed-without-guard.md): thiếu `python3` hoặc guard hỏng thì hook chặn, trừ lệnh chỉ đọc và lệnh khôi phục hàng rào.
- [ADR-0186](adr/0186-web-api-session-and-db-roles.md): gói `web-api-ts` tách tài khoản DB, huỷ phiên ở máy chủ, giới hạn đăng nhập theo tài khoản.
- [ADR-0187](adr/0187-transactional-install.md): cài theo giao dịch chạy thử trên bản chép; lùi bản bằng `git revert` commit nâng.
- [ADR-0188](adr/0188-web-api-database-connect-fence.md): gói `web-api-ts` tự khoá quyền nối vào database, để dự án khác trên cùng cụm PostgreSQL không vào được.
- [ADR-0189](adr/0189-keep-guard-in-one-file.md): giữ `guard.py` một tệp; phần tách được chỉ 1,8 %, không bớt xung đột và không nhanh hơn.
- [ADR-0192](adr/0192-web-app-ts-pack.md): gói `web-app-ts` khai tài nguyên một lần; bảng, form, quyền, nhật ký và SQL đọc từ một khai báo.
- [ADR-0191](adr/0191-reuse-ratchet.md): nợ dùng lại chỉ được giảm so với mốc đã commit, thay cho cổng tuyệt đối.
- [ADR-0190](adr/0190-pinned-guard-bytecode.md): hook chạy guard từ bytecode có băm ghim trong `_lib.sh`; lệch hay thiếu thì biên dịch từ nguồn. Xét lại một phần D-307.
- [ADR-0195](adr/0195-web-app-inbox-first.md): gói `web-app-ts` chỉ cho chủ hộp thư đặt mật khẩu; đăng ký và quên mật khẩu dùng chung một luồng thư. Thay mục 5 của ADR-0192.
- [ADR-0193](adr/0193-artifact-layout-tool-only.md): `install.py --layout artifact` để mã công cụ ở dự án đích trong một `xt.pyz` có băm ghim, kiểm ở mọi lần chạy; mặc định vẫn là cây mã. Làm một phần pha P5 của ADR-0097.

Nghiên cứu nền ngày 2026-10-13 ở [`research/`](../research/): phân tích khung cũ, trích xuất catalog `www-donghanhcungban-org/stored`,
AI agent và giao thức, cơ chế Claude Code. Khung cũ khôi phục được bằng `git archive 1b80fe4`.

Định hướng [xưởng phần mềm từ 34 mục stored](../research/2026-11-04-software-factory-direction.md) (4/11/2026, chấp nhận qua
[ADR-0068](adr/0068-software-factory-direction.md), D-353): gói sản phẩm có phiên bản, bằng chứng phát hành có kiểu, lộ trình
nghiệm thu A–E; lát A–E đã làm, gộp một PR (#451) theo quyết định chủ dự án (D-358/D-359) thay vì mỗi lát một PR.
