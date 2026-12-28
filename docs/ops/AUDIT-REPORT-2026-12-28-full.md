# Tiếp quản và rà toàn bộ X-Templates ngày 28/12/2026

**Dừng mở rộng nâng cấp.** Một lỗi đỏ ở cổng quay lui và một lỗi cam ở biên nhận đã được tái hiện độc lập trên
kho giả. Không có bằng chứng mất dữ liệu thật. Bản 3.52.0 đã phát hành vẫn là mốc sử dụng. Chưa ký cho cây mới.
[D-1011 và thứ tự sửa](../autopilot/PLAN-harden-owner-2026-12-28.md) · [Quyết định trong 90 ngày](../../ROADMAP.md).

## Phạm vi và chênh lệch

Mốc `65bd2efa04271173a207520fed5186d99eee8139` sau #1534. Sau khi fetch, `git rev-list --left-right --count main...origin/main`
trả `0 0`, không có PR mở. `python3 scripts/xt.py audit plan` trả 0, nhận diện 2.029 tệp, trong đó có 556 Python,
160 JS/TS, 22 shell, 531 tệp kiểm thử, 42 UI, 12 dữ liệu, 30 workflow và 1.031 Markdown. Nhóm có thể chồng lấn.
Delta yêu cầu DOC và HAR. Lần này rà cả 13 nhóm, chia ba cụm đọc độc lập gồm công cụ, mẫu và ứng dụng, CI và hook.
Giữ mức **rút gọn** vì còn phép đo thiếu và chưa đủ cơ sở kết luận trên mọi đường chạy CLI, mẫu và giao diện.

| Sổ | Trước ghi phát hiện | Sau đối soát |
|---|---|---|
| [Audit](AUDIT-STATUS.md) | 314 xanh mở. 52 chấp nhận có hạn gồm 1 đỏ, 18 cam và 33 xanh | 320 mở gồm 1 đỏ, 1 cam và 318 xanh. Giữ nguyên 52 chấp nhận. Tổng còn theo dõi 372 |
| [Task](../autopilot/OPEN-TASKS.md) | 48 gồm 22 làm, 26 hoãn | Thêm T-5941…5946 thành 54 gồm 27 làm, 27 hoãn. Một số việc xử lý nhiều phát hiện |
| [Blueprint](../../BLUEPRINT.md) | 65 MUST đạt, 5 miễn, 0 mở. 26 SHOULD đạt, 2 miễn, 896 mở | Không đổi trạng thái. Đính chính nhầm 2 SHOULD miễn thành 2 MAY mở trong kế hoạch cũ. Hai tệp blueprint không đổi từ `9c5dc220` |

Không cộng số từ các sổ khác nhau. Trước khi thêm phát hiện, `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict`
trả 0. Sau khi thêm, kiểm cấu trúc trả 0 và `--strict` trả 1 đúng hai ID bên dưới. Chưa thể chốt G7.

## Ba ca kiểm cần thêm trước khi sửa

| Phát hiện | Cách tái hiện bằng dữ liệu giả | Kết quả và điều kiện đạt |
|---|---|---|
| 🔴 AUD-HAR-1123 · phiên bản | Dùng `RollbackDrillTest` ở [test phát hành](../../tests/test_release_states.py). Tạo thẻ 1.0.0 với CLI in `xt.py 11.0.0`, tạo bản 1.1.0 không gắn thẻ rồi gọi `run_drill()`. | Trả 0 và báo đã về v1.0.0. [Bộ kiểm](../../scripts/xt_rollback_drill.py) tìm chuỗi con. Phải trả 1 khi phiên bản sai và 0 khi đúng. |
| 🔴 Cùng AUD-HAR-1123 · tệp riêng | Dùng fixture trên, cho trình cài cũ chỉ giữ dòng MARKER trong PROGRESS. Đọc lại sau khi lùi, dòng ban đầu “tiến độ” đã mất. | Vẫn trả 0 và báo tệp còn nguyên. Cần đối chiếu toàn bộ byte trước và sau. Kiểm độc lập với ca phiên bản. |
| 🟠 AUD-DATA-031 · biên nhận | Dùng `StaleTest` trong [test nâng](../../tests/test_upgrade_rehearsal.py). Lập và áp kế hoạch ở A, sao chép cả cây đã cài sang B, giữ symlink, rồi áp lại kế hoạch gốc ở B. | Trả 0, `committed`, cùng mã giao dịch ở A. [Bộ cài](../../scripts/xt_upgrade_txn.py) tra biên nhận trước khi kiểm gốc. Theo [SPEC](../specs/SPEC-upgrade-by-scale.md) cần `STALE_PLAN` ở B và giữ khả năng gọi lại ở A. Chưa thấy ghi nhầm tệp. |

**Xác minh đối kháng.** Cụm CLI và cụm CI tái hiện chéo cả hai ca quay lui. Cụm mẫu xác minh lại ca sao chép do
cụm CLI phát hiện. Mỗi lần dùng kho tạm mới. Xếp đỏ cho hai ca cùng cổng vì thông báo đạt giả có thể che mất nội dung.
Các Gate trong sổ chỉ bắt được lỗi sau khi thêm các đối chứng này. Kiểm thêm hành vi hợp lệ để tránh sửa bằng cách từ chối mọi lần thử.

## Bằng chứng theo nhóm

| Nhóm | Kết quả thực đo ở mốc rà và giới hạn |
|---|---|
| ARCH | `python3 scripts/xt_eng/boundaries.py check` và `python3 scripts/xt_eng/import_graph.py check` cùng trả 0. Trong 179 cạnh có 4 thành phần liên thông mạnh, 3 mới so với mốc của công cụ. Chưa chứng minh lỗi khởi động. |
| SEC | [Secret scan](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52286078474) và [CodeQL](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52286078453) thành công. Hook chặn lệnh Gitleaks cục bộ trước thực thi với UNRESOLVED_TARGET, trùng AUD-SEC-985. Hoãn T-5946, chưa có kết quả lịch sử trên máy. |
| CODE | `python3 -m ruff check scripts tests` và ShellCheck trên dev-task cùng hook trả 0. Kiểm tĩnh không phát hiện hai kết luận sai nêu trên. |
| TEST | [CI](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52286078418) có đủ 10 shard test, 10 shard tương thích 3.13, coverage, critical, quality thành công. Cổng cục bộ có lỗi, xem bên dưới. |
| PERF | Một lượt gọi danh mục trả 43.859 byte, nạp lần đầu 131,7 ms và đọc lại 9,3 ms. Một cặp đo trong lúc chạy cổng không đủ tính p95 hoặc kết luận tải. |
| A11Y | Job app-e2e ở CI trên thành công. Rà cấu hình Chromium, axe và bàn phím. Chưa chạy lại trên thiết bị thật hoặc đo trình đọc màn hình. |
| DEP | [Dependency audit](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52286078608) thành công. Pin và hash của hai tệp E2E khớp. AUD-DOC-379 còn mô tả `--with-deps` khác với bước chuẩn bị Chromium hiện tại. |
| CI | `python3 scripts/xt.py ci-check` trả 0 trên 19 workflow của repo. Số 30 ở bước dò phạm vi có cả mẫu. Ba lượt kiểm cấu hình, phụ thuộc, phát hành và hook qua lần lượt 85, 15 và 23 ca. Chưa đo lại quyền thực của từng danh tính. |
| DOC | `python3 scripts/check-links.py` trả 0 trên cây gốc. Đối chiếu #1533 và #1534, kế hoạch cũ, bảng phụ thuộc và hướng dẫn cài. Cập nhật điểm vào ở README. |
| DATA | Xác minh AUD-DATA-031 và đọc đường phục hồi trong mẫu. Chưa chạy lại PostgreSQL. [Diễn tập x-shop](../../research/2026-12-28-upgrade-x-shop.md) bị dừng trước commit, chưa thể coi là đã lùi. |
| CFG | Rà các ghim, cấu hình cổng và bước yêu cầu khóa riêng ở workflow phát hành. `python3 scripts/xt_guard_pin.py check` trả 0, thiếu môi trường dựng lại pin 3.13 cục bộ. |
| XFEAT | Hai lượt kiểm ứng dụng và mẫu qua 131 và 98 ca, có lớp trùng. Đặt mtime của tệp B ở tương lai rồi sửa tiêu đề A, cache giữ tiêu đề cũ dù đọc thẳng đã đổi (AUD-XFEAT-066). Tra “cô lập dữ liệu giữa các tenant” chỉ trả chuyển dữ liệu, “cô lập tenant” trả đúng (AUD-XFEAT-067). |
| HAR | `python3 scripts/xt.py doctor --json` và `doctor --fix` trả 0, không sửa gì, một cảnh báo khi sandbox không khả dụng. AUD-HAR-1124 ghi nhận lý do miễn PRF-CLI-008 đã lạc hậu vì workflow hiện xuất archive. |

## Kiểm tại máy và việc còn thiếu

- `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --run` với thư mục tạm riêng trả 0 cho 69 lệnh.
  `audit plan` chỉ ra 73 dẫn chiếu có tệp nguồn đã đổi. Có mục không gắn lệnh hoặc là miễn trừ. Chưa xác nhận thủ công hết 73 lời mô tả.
- `env -u GIT_SSH_COMMAND scripts/dev-task.sh gate` phát sinh lỗi test khởi tạo vòng. Chạy riêng
  `tests.test_xt.AuditRegressionTest.test_record_rejects_path_like_task_id` trong môi trường mặc định trả 1 do `loop init` trả 2.
  Đặt TMPDIR riêng, chạy lại ca này cùng `MilestoneAuditPhaseTest` và `SymlinkLoopUnstuckTest` được 10/10, exit 0.
  Chưa kết luận nguyên nhân cho mọi lỗi của cổng đầy đủ. Không dùng 10 ca này để công bố coverage tại máy.
- Các phép thử phụ về tệp tạm, tác động của leftovers lên Git và đường dẫn tùy chọn có khoảng trắng bị hook chặn.
  Chưa xác minh các giả thuyết đó. Giữ nguyên hook và các giới hạn cũ về quét corpus, sandbox và bản sao x-shop.
- `python3 scripts/xt.py leftovers` trả 25 mục. Hai worktree có tệp riêng ở `3cd9dd33` gồm workflow-find và workflow-product.
  22 đầu nhánh trong [bảng ngày 27/12](BRANCHES-2026-12-27.md) còn khớp SHA. Nhánh bổ sung `fbe4eff3` có ba tệp khác main khi so
  trong phạm vi hai hướng dẫn, test và bài nghiên cứu. Đối chiếu lại nội dung khi lập bộ đo tra cứu. Giữ nguyên các nhánh và tệp riêng.
