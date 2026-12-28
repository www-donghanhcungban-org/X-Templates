# Kế hoạch thực hiện sau khi tiếp quản · D-1011

**Mục tiêu đầu tiên** là loại ba kết quả thành công sai trước khi thử nâng thêm một kho. Giữ bản 3.52.0 đã phát hành.
Mốc khảo sát `65bd2efa` có 65 MUST đạt theo sổ, 5 miễn và 0 mở. [Báo cáo](../ops/AUDIT-REPORT-2026-12-28-full.md)
ghi bằng chứng và giới hạn. [Lộ trình 90 ngày](../../ROADMAP.md) nêu kết quả cần đạt.
Phạm vi theo [D-1006](PLAN-upgrade-2026-12-27.md). Chỉ dùng kho tạm và dữ liệu giả, không đổi quyền, không ký hay phát hành.

## Rà lại sau khi gộp · D-1012

- [x] `T-5947` AUD-DATA-032. Ưu tiên phục hồi giao dịch dở trước khi từ chối kế hoạch khác gốc. Giữ đối chứng biên nhận sao chép. (files: scripts/xt_upgrade_txn.py, tests/test_upgrade_rehearsal.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_upgrade_rehearsal.StaleTest`
- [x] `T-5948` AUD-DOC-380. Chỉ rõ bước cài thư viện Chromium trên máy dev Linux khi thiếu thư viện. (files: requirements-e2e.txt) — Gate: `python3 -m unittest tests.test_pack_ui.PackUiTest.test_chromium_installs_system_packages_only_for_missing_libraries_on_ci`

## Hàng đợi thực hiện

Điều phối viên giữ một PR đáy, mỗi bản sửa một nhánh. T-5941 và T-5942 độc lập về mã, ưu tiên gộp T-5941 trước.
Mỗi lỗi cần bổ sung ca tái hiện đỏ trên mã cũ trước khi sửa. Khi có thay đổi công cụ, cập nhật CHANGELOG và bằng chứng
liên quan trong cùng PR. Ghi rõ lý do sửa cổng G7. Chỉ đóng phát hiện sau khi đối chiếu SHA đã gộp, kết quả kiểm và ca đối chứng.

Đã [kiểm ghép T-5941…5943](../../research/2026-12-28-rollback-receipt.md) trên `9832e4a3` ngày 28/12.

- [x] `T-5941` AUD-HAR-1123. Khi lùi về 1.0.0, CLI báo 11.0.0 hoặc chỉ còn dòng đánh dấu trong PROGRESS thì diễn tập phải trả 1. Đúng phiên bản và nguyên từng byte thì trả 0. (files: scripts/xt_rollback_drill.py, tests/test_release_states.py, CHANGELOG.md; exec: deep; topo: review) — Gate: `python3 -m unittest tests.test_release_states.RollbackDrillTest`
- [x] `T-5942` AUD-DATA-031. Sau khi áp kế hoạch, gọi lại ở đúng gốc vẫn nhận cùng giao dịch. Sao chép cả biên nhận sang gốc khác rồi áp lại phải trả STALE_PLAN, exit 2, không thay tệp dự án. (files: scripts/xt_upgrade_txn.py, tests/test_upgrade_rehearsal.py, CHANGELOG.md; exec: deep; topo: review) — Gate: `python3 -m unittest tests.test_upgrade_rehearsal`
- [x] `T-5943` Kiểm ghép hai bản sửa trên cùng SHA. Cài vào dự án tạm rồi cài lại bằng thẻ trước. Lưu tag, phiên bản CLI, kết quả đối chiếu nội dung và mã thoát. Thiếu tag phải báo lỗi. (sau: T-5941, T-5942; files: research/; topo: review) — Gate: `python3 scripts/xt_rollback_drill.py`
- [x] `T-5944` AUD-HAR-1124 và AUD-DOC-379. Kiểm lại miễn trừ phân phối, dữ liệu bản phát hành và mô tả Chromium. Đối chiếu nguồn ghim, không thay phiên bản hoặc tự đánh dấu đạt khi thiếu bằng chứng. (files: BLUEPRINT-BACKLOG.md, docs/ops/DEPENDENCIES.md, requirements-e2e.txt) — Gate: `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --run`
- [x] `T-5945` AUD-XFEAT-066. Khi sửa tiêu đề trong tệp có mtime thấp hơn tệp khác, lần đọc lại phải thấy tiêu đề mới. Kiểm cả đổi tên giữ số tệp, thêm, bớt và hai lần đọc khi không đổi. (files: scripts/xt_app/api_catalog.py, tests/test_app_catalog.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_app_catalog`
- [ ] `T-5946` AUD-SEC-985. Chờ môi trường cho phép chạy lệnh chuẩn trên toàn lịch sử. Lưu SHA, phạm vi ref và exit, không lưu nội dung bí mật. Nếu công cụ không chạy, giữ trạng thái chưa đo. (files: research/; topo: review) — Gate: `gitleaks git --redact --no-banner --log-opts='--all --diff-merges=first-parent HEAD'`

## Phân công, ưu tiên và ngân sách dự kiến

Các khoảng dưới đây là **ước lượng ngày công** cho một người, chưa gồm thời gian chờ CI, quyền hay cửa sổ đo.
Nếu vượt khoảng, dừng mở việc cùng luồng để tách nguyên nhân và chốt lại phạm vi. Mỗi cổng bên trên chỉ kiểm phần ghi trong task.

| Ưu tiên và hạn xét | Chủ thực hiện | Thứ tự và đầu ra cần xem khi duyệt |
|---|---|---|
| P0 · 29/12 | Duy trì phát hành · 0,5–1 ngày | T-5941. Giữ cả mẫu thành công và hai mẫu thất bại độc lập. So đầu ra CLI với định dạng thực của thẻ. Chụp tệp ngay trước khi lùi. Cần bằng chứng đỏ trước sửa ở cả hai mẫu. |
| P0 · 30/12 | Duy trì bộ cài · 0,5–1 ngày | T-5942. Xác minh gốc sau khi lấy khóa và trước khi công nhận biên nhận. Kiểm gọi lại đúng gốc, khác gốc, giao dịch dở và phục hồi theo [SPEC §3.2](../specs/SPEC-upgrade-by-scale.md). |
| P0 · 31/12 | Điều phối phát hành · 0,5 ngày | T-5943 sau hai PR. Kiểm thêm bộ cổng đầy đủ trên cây sạch. Tách kết quả diễn tập nội bộ khỏi kết quả ở kho đích. Đối soát HAR-812, HAR-849 và T-5932 đúng hạn kể cả khi chờ quyền. |
| P1 · 03/01 | Duy trì tài liệu · 0,5 ngày | T-5944. Nếu thiếu bằng chứng checksum hoặc chữ ký, ghi rõ phần thiếu, liên kết nguồn và giữ trạng thái đúng. |
| P1 · 10/01 | Duy trì dashboard · 0,5–1 ngày | T-5945. Đo nạp lần đầu và đọc lại trên cùng máy trước và sau. Giữ lợi ích bộ nhớ đệm khi tệp không đổi. |
| Chờ môi trường · xét 31/12 | Chủ môi trường kiểm | T-5946 độc lập, không thử cách khác để lách chặn. Ghi riêng kết quả CI đã có. |

## Diễn tập ở kho đại diện

1. **Điều kiện vào.** T-5941…5943 đạt, có môi trường cho phép hoàn nguyên với hook hoạt động và [hạn chế lần trước](../../research/2026-12-28-upgrade-x-shop.md) đã được đối soát. Ghim SHA ứng viên, SHA nhánh mặc định của kho đích, phiên bản và phạm vi cài. Kiểm PR trùng. Chỉ làm trên bản sao.
2. **Đường cơ sở.** Cài đủ phụ thuộc với đúng runtime và lockfile. Ghi kết quả cổng toàn kho, CI tĩnh, doctor, test domain và hành trình tính tiền. Phân loại lại 641 lỗi lint từ lần chỉ cài domain. Nếu chưa qua cổng commit, giải quyết lỗi nền với chủ kho, không bỏ cổng.
3. **Nâng và lặp lại.** So danh sách dự kiến với tệp thực đổi. Xác minh hook, quyền, chỉnh sửa riêng, tệp đề xuất và phép tính 53.998 đồng. Cài lần hai không sinh thay đổi bổ sung. Ghi commit nâng khi cổng cho phép.
4. **Lùi và đối chứng.** Hoàn nguyên commit nâng trong môi trường được phép, cài lại hook của bản cũ, so tệp với mốc ban đầu và chạy lại đúng bộ kiểm. Lưu hai SHA commit, diff, mã thoát và phần chưa kiểm. Nếu thất bại, giữ bản sao để chẩn đoán, dừng ở kho đó.
5. **Quyết định.** Chỉ sau x-shop đạt đủ bốn bước mới xét xboss rồi kho nâng xa. Chủ từng kho duyệt áp dụng riêng. Bản ứng viên thay đổi thì chạy lại những kho đã thử trước khi tổng hợp.

## Theo tuần và các việc đã có mã

| Kỳ | Ai làm gì | Tiêu chí bàn giao |
|---|---|---|
| 28/12–03/01 | Điều phối rà nợ, nhóm đo lường đối soát PLAN đang dùng và lưu trữ. Chốt D7 của [T-5904](PLAN-lean-quality-2026-12-26.md) ngày 02/01 nếu đủ dữ liệu. | Tách chi phí gán được và chưa gán, khớp tổng đã loại trùng. Khi thiếu mẫu ghi số thiếu và chưa kết luận. |
| 04–10/01 | Duy trì harness xử lý [T-5270](PLAN-auto-mode-2026-12-04.md) và [T-5776](PLAN-measure-2026-12-19.md). Nhóm tra cứu khóa mẫu trước khi tinh chỉnh. | Kết quả tự kiểm cách ly đủ đạt, lỗi và chưa kiểm được. Báo hiện tượng quan sát thật. AUD-XFEAT-067 thuộc hồi quy công khai, không đưa vào tập giữ kín. |
| 11–21/01 | Chủ an toàn rà chi tiết [14 bất biến](../ops/DETERMINISTIC-ACCEPTANCE.md), khoản đỏ AUD-SEC-406 và từng khoản cam trước hạn. | Mỗi khoản có test, chủ, kết luận và rủi ro còn lại. Chưa đủ chứng cứ thì giữ mở, không tự gia hạn hay nới quyền. Hoãn thí điểm tách CLI nếu thiếu nguồn lực. |
| 22–26/01 | Điều phối đọc D-980 ngày 23/01, T-5904 ngày 25/01 và ra báo cáo ngày 26/01. | Tách từng thử nghiệm, số mẫu và khoảng quan sát. Ghi giữ, lùi hoặc chưa kết luận cho mỗi thay đổi. Chuyển nợ còn lại sang kỳ tiếp theo với nguyên ID và hạn. |

Cuối mỗi PR chạy `scripts/dev-task.sh gate-fast`, theo dõi CI theo chính sách repo. Sau khi gộp, kiểm lại phần đổi bằng
`python3 scripts/xt.py audit plan` và đối chiếu [sổ task](OPEN-TASKS.md) bằng `python3 scripts/xt_plan_open.py --check`.
Trước quyết định phát hành cần đủ cổng, gồm `scripts/dev-task.sh gate`, `python3 scripts/xt.py loop verify --all`,
`python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md --strict` và `python3 scripts/xt.py release-check` trên đúng cây.
Một bản sửa gây hồi quy thì lùi riêng PR đó, mở lại phát hiện và chạy lại từ bước bị ảnh hưởng.
