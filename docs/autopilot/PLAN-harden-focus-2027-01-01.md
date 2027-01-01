# Kế hoạch 3.x · Dồn sức cho một chu trình nâng và lùi trọn vẹn

**Chủ dự án duyệt ngày 01/01/2027** (D-1046 cho `T-5977`, D-1047 cho phần còn lại). Kế hoạch này không mở phạm vi mới. Nó xếp lại thứ tự làm trong phạm vi
[D-1006](PLAN-upgrade-2026-12-27.md) và [lộ trình 90 ngày](../../ROADMAP.md) (D-1011), giữ nguyên ID, Gate và hạn
của mọi task gốc. Task mở có hàng ở [OPEN-TASKS](OPEN-TASKS.md).

## 1. Dữ kiện tại `79e69731`

| Dữ kiện | Nguồn kiểm lại |
|---|---|
| Chỉ số chính của lộ trình đang là 0 lượt đủ chu trình trên 1 lượt đã bắt đầu. Lượt 28/12 dừng trước commit nâng. | [Diễn tập x-shop](../../research/2026-12-28-upgrade-x-shop.md) |
| Lượt 24/12 đã lùi trùng từng byte trên x-shop và hotel-manager, nhưng cài với `--no-git-hooks` và chưa chạy bộ test hay CI của dự án. Lượt này không tính vào mẫu. | [UPGRADE-REHEARSAL](../ops/UPGRADE-REHEARSAL.md) §Còn lại |
| Từ #1528 đến #1595 có 65 commit vào `main`, trong đó 23 commit `docs:` đối chiếu sổ. Không commit nào thêm lượt thử ở kho đích. | `git log --since=2026-12-28 --pretty=format:%s` |
| Origin còn 23 nhánh ngoài `main`. Hook `reference-transaction` của WF-GIT-022 từ chối tạo nhánh mới, exit 128. Không mở được PR nào cho tới khi dọn. | `git fetch --prune origin` rồi `git switch -c <tên>` |
| 21 trong 23 nhánh đã có đối chiếu. Hai đầu nhánh chưa có trong sổ là `b6021f02` và `4fff7b2a`. Còn 11 worktree tách HEAD tại `5e5e38ea`. | [BRANCHES](../ops/BRANCHES-2026-12-27.md), `git worktree list` |
| Cả 17 sản phẩm trong sổ đều lệch so với khung 3.53.0. Sổ ghi x-shop ở 3.34.0, lượt 28/12 ghi 3.51.0. | `python3 scripts/xt.py registry` |
| Sổ audit còn 260 xanh mở, đã chấp nhận 1 đỏ, 15 cam, 33 xanh. Có 104 dòng mang hạn 2027-01-21. | [PROGRESS](../../PROGRESS.md), `grep -c 2027-01-21 docs/ops/AUDIT-STATUS.md` |
| Không có PR mở. | `gh pr list --state open` |

## 2. Thứ tự và cách chia chỗ

WF-GIT-022 cho tối đa ba nhánh, mặc định hai việc song song. Chia hai chỗ như sau cho tới khi `T-5980` có kết quả.

| Chỗ | Dành cho | Khi chỗ trống |
|---|---|---|
| 1 | Chu trình x-shop: `T-5978`, `T-5980`, rồi `T-5981` | Lấy việc ở chỗ 2, không lấy việc mới ngoài kế hoạch |
| 2 | Nợ có hạn theo ngày: T-5270, T-5776, T-5969, 14 bất biến, khoản đỏ và cam hạn 21/01 | Nợ giao diện theo [PLAN UI](PLAN-harden-ui-quality.md) §2, T-5975 trước |

Không đổi ngày của task gốc. Task giao diện không kịp vì nhường chỗ được báo "chặn do nhường chỗ" ở mốc 10/01
và 21/01 để chủ dự án xếp lại. PLAN UI đã ghi sẵn điều này: khi thiếu người, nhường chỗ cho an toàn và nâng cấp.

## 3. Task mới

### Mở khoá nhánh · đi trước mọi việc

- [x] `T-5977` Đưa origin về còn `main`. So lại SHA của 21 nhánh với bảng BRANCHES, kiểm riêng `b6021f02` và `4fff7b2a`. Lưu một `git bundle` chứa mọi ref sắp xoá ở ngoài cây repo, ghi đường dẫn và sha256 vào sổ, rồi mới xoá ref. Với 11 worktree, so mã blob của tệp chưa commit trước khi gỡ cây sạch bằng `cleanup-merged`. Thay D-1017 bằng quyết định mới. Rà `.github/dependabot.yml` vì nhánh của bot cũng tính vào trần. (files: docs/ops/BRANCHES-2026-12-27.md, PROGRESS.md) — Gate: `python3 scripts/xt.py leftovers`

### Chu trình x-shop · chỉ số chính

Nối [PLAN sau tiếp quản](PLAN-harden-owner-2026-12-28.md) §Diễn tập ở kho đại diện, bước 1 đến 5, và
[PLAN 30 ngày](PLAN-upgrade-2026-12-27.md) mục 5. Chỉ làm trên bản sao, dữ liệu giả, không đẩy gì lên x-shop.

- [x] `T-5978` Đường cơ sở. Ghim SHA nhánh mặc định của x-shop, runtime và lockfile theo chính kho đó. Cài đủ phụ thuộc toàn kho. Chạy và lưu mã thoát của cổng commit, lint, test domain, `ci-check`, `doctor --json` và phép tính 53.998 đồng. Phân loại 641 lỗi lint của lượt 28/12 thành thiếu phụ thuộc hay lỗi có sẵn. (sau: T-5977; files: research/) — Gate: `python3 -m unittest tests.test_upgrade_rehearsal`
- [x] `T-5979` **Bỏ:** cổng commit xanh ở mốc sạch ([đường cơ sở](../../research/2027-01-01-x-shop-baseline.md)), không có lỗi nền để sửa. Lỗi nền. Chỉ mở khi `T-5978` cho thấy cổng commit đỏ ở mốc sạch. Theo bước 2 của PLAN sau tiếp quản, giải quyết với chủ kho và không bỏ cổng. Sửa bằng PR của x-shop trong phiên của kho đó, rồi ghim lại SHA. Cổng xanh thì bỏ task này kèm lý do. (sau: T-5978; files: research/) — Gate: `python3 scripts/xt_plan_open.py --check`
- [x] `T-5980` Một lượt đủ chu trình với ứng viên v3.53.0 (`0114cb11`). Nâng khi hook hoạt động, so danh sách dự kiến với tệp thực đổi, cài lần hai không sinh thay đổi, commit nâng qua cổng, chạy lại bộ kiểm của `T-5978`. Sau đó `git revert` commit nâng, cài lại hook bản cũ theo UPGRADE-REHEARSAL §Lùi bản, so byte và mode với mốc ban đầu, chạy lại đúng bộ kiểm. Lưu hai SHA, diff, mã thoát và phần chưa kiểm. Guard chặn thì dừng, ghi mã, không đi đường khác. Ghi một dòng vào chỉ số của ROADMAP, kể cả khi lỗi hay bị chặn. (sau: T-5978; files: research/, ROADMAP.md, PROGRESS.md; exec: deep) — Gate: `python3 scripts/xt_rollback_drill.py`
- [x] `T-5981` Đồng bộ sổ sản phẩm. Đọc phiên bản khung trên nhánh mặc định của 17 kho bằng lệnh chỉ đọc, ghi `revision` và `checked`, sửa dòng x-shop. Không đổi `max_behind`. (files: docs/ops/registry.json) — Gate: `python3 -m unittest tests.test_registry`

`main` đã có thay đổi chưa phát hành sau v3.53.0. Lượt này dùng thẻ đã ký. Đổi ứng viên thì mở dòng mới trong chỉ số,
giữ nguyên dòng cũ.

### Quyết định của chủ dự án · một buổi

- [x] `T-5982` **Đã quyết** (D-1048, D-1049, D-1050): Chủ dự án chọn làm, bỏ hoặc hẹn ngày cho từng dòng trong bảng dưới. Ghi một D-NNN cho mỗi nhóm và sửa OPEN-TASKS trong cùng commit. (files: docs/autopilot/OPEN-TASKS.md, docs/autopilot/DECISIONS.md, PROGRESS.md) — Gate: `python3 scripts/xt_plan_open.py --check`

| Nhóm đang chờ | Đề xuất của phiên điều phối |
|---|---|
| T-5904, kỳ D7 ngày 02/01 | `observations` trong [PROCESS-TRIAL](../ops/PROCESS-TRIAL.md) còn rỗng. Ghi thiếu số và giữ "chưa kết luận". Việc này phiên điều phối tự làm. |
| T-5875 và các trường `type`, `risk`, `pack` rỗng trong sổ sản phẩm | Chủ điền cho 17 kho, làm cùng lúc với `T-5981`. |
| T-5518 đến T-5523, sáu task tra cứu ngữ cảnh hoãn tới 31/03 | Bỏ. D-853 đã dừng và không có người dùng nào đang bị chặn. |
| T-5218, T-5778, T-5780, T-5784, các lượt đo tốn tiền | Một quyết định ngân sách chung, hoặc bỏ cho tới mốc ngày 61 đến 90 của lộ trình. |
| T-5275, T-5760, T-3554, cần phiên thật do người chạy | Gộp thành một buổi chạy thật, hoặc hẹn ngày cụ thể. |
| T-4007, T-5020, T-1834, thao tác trên cấu hình GitHub | Làm trong một lần đăng nhập quản trị. |
| `XT_STEWARD_TOKEN`, Dependabot security updates | Theo RUNBOOK-PR-STEWARD §1. |
| T-5286, dhcb#1599 | Chưa đọc hồ sơ, chưa có đề xuất. |
| Việc nhường chỗ cho D-1044 và D-1045 | Xác nhận mục 2 và mục 5 của kế hoạch này. |

### Sổ audit

- [x] `T-5983` Phân loại 260 mục xanh mở theo tác động, không theo tuổi (D-1040). Nhóm A chạm cài, nâng, lùi, quyền, guard, dữ liệu hoặc tiền thì giữ hạn. Nhóm B là phần còn lại, lập danh sách đề xuất đóng có lý do, gộp hoặc dời sau 27/03 để chủ dự án quyết. Không tự đóng và không tự gia hạn. (files: docs/ops/) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict`

Cập nhật sổ ngay trong PR sửa. Mỗi tuần một PR đối soát theo ROADMAP §Nhịp điều hành, thay cho một PR `docs:` sau mỗi bản sửa.

## 4. Lịch, ghép với các mốc đã có

| Kỳ | Chỗ 1 | Chỗ 2 | Mốc của chủ dự án |
|---|---|---|---|
| 01–03/01 | `T-5977` | T-5904 ghi kỳ D7 ngày 02/01 | Duyệt kế hoạch này |
| 04–10/01 | `T-5978`, `T-5980` | T-5969 hạn 08/01, T-5270 và T-5776 hạn 10/01 | `T-5982` trước 08/01, `T-5979` nếu phát sinh |
| 11–21/01 | `T-5981`. Nếu x-shop đạt, chuẩn bị xboss theo bước 5 của PLAN sau tiếp quản | 14 bất biến, AUD-SEC-406, cam hạn 21/01, `T-5983`, T-5972 và T-5975 khi còn chỗ | Quyết định sandbox D-331 và D-332 ngày 21/01 |
| 22–26/01 | Chạy lại kho đã thử nếu ứng viên đổi | Đọc D-980 ngày 23/01, T-5904 D30 ngày 25/01 | Báo cáo và quyết định mốc 26/01 |

## 5. Quy tắc giữ phạm vi

- Không thêm `feat` vào khung cho tới khi `T-5980` có kết quả. Ngoại lệ phải ghi việc nhường chỗ theo ROADMAP §Chọn việc đầu tư tiếp, mục 4.
- Không cắt bản mới cho tới khi một kho đích đủ chu trình. Giữ ngoại lệ của PLAN 30 ngày mục 2 cho bản sửa cần thiết đã qua cổng.
- Lần dùng thật đầu tiên của D-1045 ghi riêng chi phí lõi, chi phí từng bản và chi phí kiểm chung theo PLAN UI §1. Lùi theo đường lùi đã ghi ở D-1045.

## 6. Dừng và lùi

- Ở x-shop, một lần nhầm đích, mất tệp, tăng quyền ngoài dự kiến hoặc không phục hồi được là đủ để dừng nhân rộng. Giữ bản sao để chẩn đoán, chưa chuyển sang xboss.
- Với `T-5977`, khôi phục ref từ bundle bằng `git fetch <bundle> <ref>` rồi đẩy lại nhánh cần dùng.
- Bỏ kế hoạch này thì thứ tự cũ còn nguyên, vì không hạn nào của task gốc bị đổi.

## 7. Nghiệm thu

`python3 scripts/xt.py plan waves --plan docs/autopilot/PLAN-harden-focus-2027-01-01.md --max 2` để xếp đợt.
Sau mỗi PR chạy `scripts/dev-task.sh gate-fast` và `python3 scripts/xt_plan_open.py --check`. Kế hoạch đạt khi
ROADMAP có một dòng chỉ số mới cho x-shop kèm bằng chứng, origin chỉ còn `main` và mỗi dòng của bảng `T-5982` có quyết định.
