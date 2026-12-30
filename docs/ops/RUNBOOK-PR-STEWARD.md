# Runbook — `pr-steward` (`BASE-DOC-004`)

> Dịch vụ chạy liên tục duy nhất của khung: workflow [`pr-steward.yml`](../../.github/workflows/pr-steward.yml)
> ([ADR-0027](../adr/0027-pr-steward-on-github.md)) giữ cho PR đủ tiêu chuẩn "merge theo làn" vào nhánh chính kể cả khi
> không còn phiên agent nào. Không có deploy/rollback riêng: workflow là file trong repo, rollback = revert commit.

## 1. Steward làm gì, khi nào chạy

Mỗi lượt gọi `python3 scripts/xt.py pr steward --apply` (dự án đích: `.xtemplates/scripts/xt.py`). Lệnh duyệt PR đang mở,
với mỗi PR chạy cùng luật với `pr next`, rồi tự làm đúng các hành động sau:

| Hành động (`pr next`) | Steward làm |
|---|---|
| `merge` | `PUT pulls/<N>/merge` squash, ghim `sha=<head>`, `commit_title` = tiêu đề PR + ` (#N)` (D-254; repo nên đặt `squash_merge_commit_title: PR_TITLE` cho mọi đường merge khác) — chỉ khi `merge-check` = `merge` ở đúng head đó (kể cả PR người đã bật auto-merge: merge ghim head ngay). Thiếu `XT_STEWARD_TOKEN`: merge xong thì `POST actions/workflows/ci.yml/dispatches` trên nhánh đích (`→ dispatch CI ✓`; tên khác: biến `XT_CI_WORKFLOW`) |
| `disable-auto-merge` | `gh pr merge --disable-auto` — auto-merge do người bật trên PR chưa đủ điều kiện (dọn dẹp, không để GitHub merge head chưa đánh giá) |
| `update` | `PUT pulls/<N>/update-branch` ghim `expected_head_sha` — **chỉ khi có secret `XT_STEWARD_TOKEN`** |
| `review`, `republish-review`, `fix`, `debt`, `rethink`, `split-or-close`, `retarget`, `defer-human`, `wait` | chỉ ghi vào bản tóm tắt (Step Summary), không làm gì |

`rethinks[]` (lần `pr rethink` đã dùng, D-211) chỉ nằm ở `.autopilot/reviews.json` cục bộ, không đăng lên PR — steward ở
CI/clone khác có thể báo `rethink` ở chỗ worktree tác giả báo `split-or-close` (trần `max_rethink`). Vô hại cho merge: cả
hai chỉ ghi Step Summary, không thuộc hành động máy làm (AUD-XFEAT-042).

PR từ fork hoặc tác giả không có quyền ghi repo luôn thành `defer-human` (người merge). Khi `merge_review: required`, PR làn chuẩn được gắn nhãn
`xt-standard-lane`; không gắn được nhãn thì lượt đó không merge (exit 1, `warn`). Máy **không bao giờ bật auto-merge** của
GitHub (D-122, [ADR-0036](../adr/0036-pinned-merge-no-auto-merge-drop-merge-gate.md) — auto-merge không ghim head): mọi
merge là merge ghim head sau `merge-check` = `merge`; CI chưa xong → `wait`, lượt `workflow_run` kế (workflow trong
`workflows:` xong) hoặc lịch 10 phút xét lại.

Theo [ADR-0202](../adr/0202-steward-pr-events.md), cài cả `pr-events.yml` và `pr-steward.yml` trên nhánh mặc định. Khi PR chuyển sang sẵn sàng, có review mới, check ngoài hoàn tất hoặc commit status đổi, tra lượt `pr-events` rồi lượt `pr-steward` có nguồn `workflow_run`. Tín hiệu chỉ yêu cầu xét lại. Lượt bị thiếu hoặc đến muộn có lịch bù.

Kích hoạt: `schedule` mỗi 10 phút (lưới bù) · `workflow_run` khi một workflow tạo check trên PR xong — danh sách
`workflows:` của `pr-steward.yml` (`CI`, `Secret scan`, `Dependency audit`, `pack-web-api`, `CodeQL`, `pr-title`; stub
`merge-gate` không kích, D-122; dự án đích đặt tên workflow khác thì sửa danh sách) ·
`check_suite: completed` (check của app ngoài) · `issue_comment` mang dấu `xt-review v1` của OWNER/COLLABORATOR/MEMBER
hoặc `vars.XT_REVIEW_IDENTITY` · `workflow_dispatch` (nhập `pr` để chỉ xét một PR). Khoá idempotent (repo, PR, head, hành động) và đọc lại PR ngay trước
mỗi hành động, nên sự kiện lặp/sai thứ tự không lặp tác dụng phụ. Job chỉ checkout nhánh mặc định, không chạy mã của PR.

Điều kiện cần: **không** cần "Allow auto-merge" — nên **tắt** ở Settings → General để không ai bật nhầm. Nên đặt secret
`XT_STEWARD_TOKEN` (fine-grained PAT hoặc GitHub App: contents + pull requests: write, actions: read — đọc
`actions/runs` của head, thiếu thì ngay sau `gh pr ready` check đỏ của lần chạy nháp có thể ra `fix` giả, AUD-HAR-744;
và check cùng tên ở suite cũ còn đỏ, bị huỷ hay đang chạy vẫn chặn merge dù suite mới xanh, AUD-HAR-617):
merge bằng `GITHUB_TOKEN` vẫn vào
nhưng GitHub không chạy workflow `push` cho commit đó — steward bù bằng `workflow_dispatch` của `ci.yml` trên nhánh đích
(GitHub cho `GITHUB_TOKEN` tạo sự kiện này; job cần `actions: write`, T-2402; PR đổi `VERSION` thì cả `release-tag.yml` — §4) — và
không có token thì steward không cập nhật nhánh tụt.

Ruleset của repo khung: `.github/rulesets/main.json` đòi **5** check — `quality`, `protection-guard`, `gitleaks`,
`dep-audit`, `pack-npm-audit` (thêm ở #622); **"up to date" bật** (`strict: true`), yêu cầu giải quyết luồng thảo luận
tắt. Ruleset sống (`gh api repos/www-donghanhcungban-org/X-Templates/rules/branches/main`) đã có đủ 5 check theo sổ
[`GITHUB-SETTINGS-2026-12-04.md`](GITHUB-SETTINGS-2026-12-04.md) (kiểm ngày 2026-12-04; trước đó, ngày 2026-11-17, mới có
4 check đầu, thiếu `pack-npm-audit`). PR tụt sau `main` cần cập nhật để CI chạy lại.

## 2. Triệu chứng và chẩn đoán

Chẩn đoán chỉ đọc (không `--apply`), từ máy dev có `gh` đã đăng nhập:

```bash
python3 scripts/xt.py pr next --pr <N>                        # MỘT bước kế + lý do (why) + lệnh (do)
python3 scripts/xt.py pr steward --pr <N> --repo owner/repo   # đúng thứ steward sẽ làm với PR, không thực thi
python3 scripts/xt.py pr steward --json                       # mọi PR mở, máy đọc
python3 scripts/xt.py merge-check --pr <N>                    # vì sao chưa đủ điều kiện merge (CI, review, nhãn risk:)
```

Exit 1 của `pr steward` = có PR lỗi/cảnh báo (`error`/`warn`), không phải steward hỏng. Kết quả mỗi lượt nằm ở Step
Summary của run `pr-steward` (mục `## pr-steward`, mỗi PR một dòng).

| Triệu chứng | Nguyên nhân hay gặp | Xử lý |
|---|---|---|
| PR treo, không ai merge | `action` = `review` (chưa có dấu review sạch ở đúng head), `fix`, `wait` (CI chưa xanh), hoặc `defer-human` (fork/tác giả không quyền ghi, ngoại lệ cứng) | Đọc `why` của `pr next`; làm đúng `do`. Review xong: `xt.py pr reviewed --pr <N> --head <H> --clean ...` (đăng lên PR; steward kích bằng `issue_comment`) |
| Auto-merge người bật bị tắt | Đúng thiết kế (D-122): PR chưa đủ điều kiện ở head hiện tại → `disable-auto-merge` | Không bật lại; steward/`pr next` merge ghim head khi đủ điều kiện. Tắt "Allow auto-merge" ở Settings → General |
| PR chưa merge | CI chưa xong, nhánh tụt base, cấu hình cần review hoặc API báo lỗi | Đọc `pr next` và Step Summary; xử lý nguyên nhân được nêu |
| CI không chạy trên nhánh chính sau merge | Steward merge bằng `GITHUB_TOKEN` (thiếu `XT_STEWARD_TOKEN`) và dispatch CI lỗi: summary có `→ dispatch CI ✗ …` + `warn` (job đỏ) — thường thiếu `actions: write` (pr-steward.yml cũ), `ci.yml` thiếu `workflow_dispatch`, hoặc file CI tên khác | Chạy lại `install.py --with-github` (dự án đích); tên file CI khác: đặt biến `XT_CI_WORKFLOW`; chạy tay `gh workflow run ci.yml --ref main`; hoặc đặt secret `XT_STEWARD_TOKEN` (merge kích `push`) |
| PR tụt sau nhánh đích, không tự cập nhật | Thiếu `XT_STEWARD_TOKEN` | Đặt secret hoặc cập nhật nhánh bằng `gh pr update-branch <N>` |
| Run steward đỏ nhưng PR không bị gì | `warn` không gắn được nhãn `xt-standard-lane` (thiếu `issues: write`) hoặc `error` không đọc lại được PR | Xem Step Summary; lượt sau tự thử lại |
| Không thấy steward chạy | Workflow bị disable; cron GitHub bị tắt sau 60 ngày repo không hoạt động; `issue_comment` bị lọc (không phải dấu review của người có quyền ghi) | `gh workflow list`; chạy tay `gh workflow run pr-steward.yml` |
| Merge nhầm | PR đủ điều kiện máy nhưng nội dung sai | Revert commit squash qua PR mới; siết nhãn `risk:`/`merge_hard_exceptions`; ghi nguyên nhân (D-NNN nếu đổi luật) |
| Token lộ/hết hạn | `XT_STEWARD_TOKEN` | Thu hồi token ở GitHub và cập nhật secret. Khi dùng `GITHUB_TOKEN`, steward báo nhánh tụt để cập nhật. |

Bí mật: chỉ `XT_STEWARD_TOKEN` (Settings → Secrets and variables → Actions) và biến `XT_REVIEW_IDENTITY` (tuỳ chọn);
giá trị không nằm trong repo. Liên hệ trực: chủ repo (sự cố bảo mật: `SECURITY.md`).

## 3. Tắt khẩn và khôi phục

Tắt (thứ tự nhanh nhất trước):

1. `gh workflow disable pr-steward.yml` (hoặc Actions → pr-steward → Disable workflow) — dừng mọi trigger, không đổi
   file. Run đang chạy: `gh run cancel <id>`.
2. Gỡ auto-merge đã bật cho từng PR: `gh pr merge <N> --disable-auto` (liệt kê: `gh pr list --json number,autoMergeRequest`).
3. Cắt quyền: xoá secret `XT_STEWARD_TOKEN`; Settings → General bỏ "Allow auto-merge"; ruleset nhánh chính yêu cầu review/check.
4. Dứt điểm lâu dài: PR xoá/sửa `pr-steward.yml`, nêu lý do trong PR. Máy không bật auto-merge (guard chặn mọi đường bật,
   ADR-0036), nên tắt steward là dừng mọi merge tự động ngoài phiên agent.

Khôi phục: `gh workflow enable pr-steward.yml` → `gh workflow run pr-steward.yml` → chạy
`python3 scripts/xt.py pr steward --json` đối chiếu kết quả → đặt lại secret nếu đã gỡ (không cần bật lại "Allow
auto-merge"). Sau tắt dài ngày PR cũ có thể tụt nhánh: cập nhật (steward có token hoặc `gh pr update-branch`) rồi review lại ở head mới.
Workflow bị sửa hỏng: revert commit qua PR; dự án đích chạy lại `install.py` để chép bản chuẩn.

> Hiện steward vẫn merge PR không nháp khi CI xanh; luật nháp/hàng đợi `LOOP-STOP-031` mới là kỷ luật (máy: `T-5075`, `T-5077`).

## 4. Đẩy tag phát hành (`release-tag.yml`)

Workflow `release-tag.yml` tự chạy khi `VERSION` đổi trên `main` (ADR-0047). Khi steward merge bằng `GITHUB_TOKEN`, nó gọi `workflow_dispatch` với SHA merge (AUD-HAR-124).

Bản phát hành phải mang dòng ghim bytecode của guard (ADR-0190). Trong PR cắt bản chạy `python3 scripts/xt_guard_pin.py write` rồi commit `.claude/hooks/_lib.sh`; lệnh cần
`python3.13`, `python3.14`, `python3.15` trên PATH, đúng bản vá ghi ở bước setup-python cuối job `checks` trong `ci.yml`. Khối rỗng hoặc lệch thì
`release-check` ra NO-GO. PR sửa `guard.py` về sau phải chạy `drop`.

Khi ứng viên đã có chữ ký GO, job `approve` chờ tối đa 40 phút cho check `quality` của đúng commit đó xanh (ADR-0180). CI đỏ, bị huỷ,
vắng, quá giờ hoặc API GitHub lỗi thì run đỏ và không có tag. Cách xử lý:

- CI đỏ hoặc bị huỷ do hạ tầng: `gh run rerun <id> --failed` cho tới khi xanh, rồi chạy lại run của `release-tag.yml`. CI đỏ do mã:
  sửa trên `main` rồi phát hành commit mới.
- Commit chưa có lượt CI (steward dispatch CI ở ngọn `main` khi `main` đã đi tiếp): tạo nhánh tạm ở đúng commit, chạy
  `gh workflow run ci.yml --ref <nhánh tạm>`, chờ xanh rồi chạy `release-tag.yml` với input `sha`, sau đó xoá nhánh tạm.
- Tệp CI của dự án không tên `ci.yml`: đặt repository variable `XT_CI_WORKFLOW`. Job tổng hợp vẫn phải tên `quality`.

Lượt CI đã dùng (id, lần chạy, kết luận) nằm ở `<repo>-vX.Y.Z.ci.json` của release, có attestation riêng.

GitHub App phát hành là danh tính duy nhất được tạo tag `v*` (AUD-CI-044). Ruleset `tags-create.json` chặn mọi actor khác, và
`admin-plan` chỉ nhận bypass gồm đúng một App. Token cá nhân, `GITHUB_TOKEN` và tài khoản của người đều không có bypass.

- Không đặt `XT_RELEASE_TOKEN`. Job `tag` của workflow còn đọc secret này khi chưa khai Client ID, nhưng ruleset từ chối lần đẩy
  tag của nó. Nếu secret đang có, gỡ secret và thu hồi token.
- Không đẩy tag tay. Tag tay bị ruleset từ chối và cũng không có archive hay biên nhận `.promotion.json`.
- Job `tag` chạy thay cho `tag-app` nghĩa là chưa khai `XT_RELEASE_APP_CLIENT_ID`: cấu hình App theo mục dưới rồi chạy lại.

Khi run đỏ, sửa cấu hình App rồi chạy `workflow_dispatch` của `release-tag.yml` với input `sha` là commit cần phát hành. Khi chưa có
tag, workflow tạo tag rồi dựng release có archive và biên nhận. Khi tag đã có mà release thiếu, còn nháp hoặc thiếu tệp
(`state=missing`, `draft`, `incomplete`), kiểm hai tệp đã tải lên rồi công bố, hoặc cắt bản mới (tăng `VERSION`).

Một push lên `main` chứa ≥ 2 commit đổi `VERSION` (merge không squash) chỉ tag commit ngọn của push (`GITHUB_SHA`); gắn tag cho
commit còn lại bằng `workflow_dispatch` với input `sha` = commit đó (AUD-DOC-086).

### Cấu hình GitHub App phát hành

Chủ repo tạo và cài GitHub App chỉ cho repo cần phát hành, cấp **Contents: write** và **Workflows: write**, rồi chấp nhận các quyền được yêu cầu. Khai repository variable `XT_RELEASE_APP_CLIENT_ID` bằng **Client ID** của App. Tạo Actions Environment `xt-release`, chọn **Selected branches and tags** và thêm rule loại **Branch** với tên chính xác `main`, không thêm rule cho tag. Trong environment đó đặt environment secret `XT_RELEASE_APP_PRIVATE_KEY` bằng nội dung khoá riêng PEM hợp lệ do GitHub tạo cho chính App đó (không dùng token, đường dẫn tệp hay App ID làm khoá). Chủ repo kiểm tra và gỡ secret cùng tên ở cấp repository nếu đã tồn tại, để không có đường lấy khoá ngoài environment. Job khai `deployment: false`: vẫn nhận environment secret và chịu quy tắc branch, không tạo deployment. Client ID dùng để action xác thực; ruleset bypass cần **numeric App ID** của cùng App, là một giá trị khác. Mục `bypass_actors` của `tags-create.json` có đúng một phần tử `{"actor_id": <App ID>, "actor_type": "Integration", "bypass_mode": "always"}`; `tags.json` không có bypass. Không điền ID mẫu vào ruleset.

Khi bật App trên repo dùng Actions allowlist, kiểm chính sách cho phép `actions/create-github-app-token` tại SHA ghim trong workflow.

Sau khi `approve` duyệt ứng viên, workflow chọn một job theo Client ID. Job `tag-app` dùng environment `xt-release` và mint installation token cho đúng repo hiện tại với hai quyền trên. Checkout và push dùng installation token. Job thất bại nếu thiếu hoặc sai khoá, App chưa cài hoặc mint trả token rỗng. Thao tác release dùng `GITHUB_TOKEN`.

Xoay khoá: tạo khoá mới ở App, thay `XT_RELEASE_APP_PRIVATE_KEY` trong environment, rồi xoá khoá cũ ở App. Lộ khoá: xoá khoá ở App trước (chưa phát hành được cho tới khi có khoá mới), giữ nguyên variable và ruleset. Đổi sang App khác: thay App ID trong `tags-create.json` và ruleset sống cùng lúc với Client ID và khoá.

Trước khi bật trên repo thật, dùng App và khoá riêng cho repo thử với cùng workflow, phạm vi quyền và ruleset. Cấu hình App như trên và kiểm các ca khoá sai hoặc token rỗng cùng một lần phát hành thử đủ annotated tag, attestation, archive và biên nhận. Khoá App production chỉ lưu trong environment `xt-release` của repo phát hành thật. Sau diễn tập, chủ repo xác minh App ID và phạm vi cài production, áp ruleset tạo tag cho App production, giữ ruleset sửa và xoá không bypass, rồi kiểm lần phát hành live.
