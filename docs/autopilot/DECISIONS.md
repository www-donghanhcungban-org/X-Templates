# Nhật ký quyết định tự duyệt

> Ghi bởi `xt.py loop decide`. Phiên chính tự duyệt điểm quyết định theo tiêu chí chất lượng cuối (`LOOP-STOP-018`, ADR-0008 của khung). Người xem lại bất cứ lúc nào; đổi ý → quyết định mới ghi "thay D-NNN", không sửa mục cũ.
> Bản tháng trước: [`DECISIONS-2026-10.md`](DECISIONS-2026-10.md) (D-001…D-287), [`DECISIONS-2026-11.md`](DECISIONS-2026-11.md) (D-292…D-417) — máy đọc cả bản tháng (T-3651).

### D-418 · 2026-11-11T14:21:20+00:00 · D-417 nói Edit trên GO-NO-GO cho qua khi không mang nội dung dạng dòng ký — nhưng ca A1 của review lượt 3 (Edit xoá một ký tự làm hai dòng nối thành dòng ký) không mang nội dung như vậy. Phạm vi luật chặn Edit là gì?

- Phương án: (1) Chặn mọi Edit/MultiEdit lên file GO-NO-GO (kể cả file chưa ký); sửa GO-NO-GO chỉ bằng Write cả file hoặc xt.py release-sign · (2) Chỉ chặn Edit có nội dung dạng dòng ký/neo như chữ của D-417
- Chọn: Chặn mọi Edit/MultiEdit lên file GO-NO-GO (kể cả file chưa ký); sửa GO-NO-GO chỉ bằng Write cả file hoặc xt.py release-sign
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: một Edit bất kỳ có thể nối dòng thành chữ ký mà chuỗi old/new không lộ gì; chỉ luật không phụ thuộc mô hình tool mới đóng được lớp này. Đính chính phạm vi D-417, không đổi hướng.
- Đường lùi: Nới về phương án 2 kèm mô hình Edit của lượt 3

### D-419 · 2026-11-11T17:40:19+00:00 · Chủ dự án 2026-11-11 (tầm nhìn xưởng tự động đầu-cuối: người chỉ nêu ý tưởng, ra sản phẩm triển khai được) trả lời ba câu hỏi của phiên: song song nếu không chạm cùng file; thiết lập sau khi lên bản dev; ở mọi quy mô — máy hoá thế nào?

- Phương án: (1) ADR-0075: dây chuyền đầu-cuối trên lõi hiện có — đơn vị thành công là ý tưởng tới bản dev có receipt không hỏi người; song song mặc định khi files: đã khai không giao và diff thật nằm trong files: (máy kiểm), file mọi PR cùng chạm do phiên điều phối ghi hoặc theo mảnh; agent ký và duyệt giai đoạn ở S/M/L qua khoá HARD_GATED với hàng bằng chứng máy thay dòng người dùng thử; việc người gom một checklist in ra khi bản dev xanh; cơ chế chất lượng bù (nghiệm thu độc lập, đúng digest, tự quay lui, chữ ký chặn phân phối) merge trước phần nới · (2) Giữ lộ trình cũ: ADR-0068 lát C–E và S1–S11 của research 2026-11-08, tuần tự, agent ký chỉ ở quy mô S · (3) Nền tảng điều phối tập trung quản agent, build, deploy nhiều dự án
- Chọn: ADR-0075: dây chuyền đầu-cuối trên lõi hiện có — đơn vị thành công là ý tưởng tới bản dev có receipt không hỏi người; song song mặc định khi files: đã khai không giao và diff thật nằm trong files: (máy kiểm), file mọi PR cùng chạm do phiên điều phối ghi hoặc theo mảnh; agent ký và duyệt giai đoạn ở S/M/L qua khoá HARD_GATED với hàng bằng chứng máy thay dòng người dùng thử; việc người gom một checklist in ra khi bản dev xanh; cơ chế chất lượng bù (nghiệm thu độc lập, đúng digest, tự quay lui, chữ ký chặn phân phối) merge trước phần nới
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt ba trả lời; phiên chọn cách máy hoá theo tiêu chí chất lượng cuối: (1) đúng/an toàn — điều kiện song song do máy kiểm thay lời khai, khoá nới vẫn trong HARD_GATED_KEYS và người merge một lần, tiền/dữ liệu thật/pháp lý vẫn qua grant và loop defer, cơ chế bù có trước phần nới; (2) đường lùi — mỗi năng lực một khoá, mỗi lát một PR; (3) đơn giản — dựng trên xt.py, install.py, gói và registry sẵn có, không tách xt.py, một gói trong 3.x; phương án 2 không cho bản chạy và M/L luôn chờ người, phương án 3 đã loại ở ADR-0068. Thay một phần D-142 (không song song worktree), mặc định self của ADR-0061, điều kiện scale S của ADR-0074, giai đoạn 2/3 chỉ người của ADR-0058/0069 — có hiệu lực khi lát tương ứng có mã
- Đường lùi: PR này chỉ có tài liệu: revert là về hiện trạng; khi có mã, mỗi năng lực lùi bằng khoá của nó (song song về self, release_signoff và khoá giai đoạn về human hoặc bỏ khoá)

### D-420 · 2026-11-11T17:40:19+00:00 · Duyệt PLAN-factory-e2e (ADR-0075): 24 task T-3740…T-3763 trong 8 lát — thứ tự nào?

- Phương án: (1) Bản dev trước (Lát 0–2, pilot 1) → chất lượng bù (Lát 3) → song song (Lát 4) → mọi quy mô (Lát 5, sau Lát 3) → thiết lập một lần và production (Lát 6) → vòng học, kênh vào, pilot 2 (Lát 7) · (2) Song song và worker ngoài phiên trước để mọi lát sau chạy nhanh hơn, rồi mới bản dev · (3) Mở mọi quy mô trước (bỏ scale S của release-sign, giai đoạn 2/3) rồi mới nghiệm thu độc lập và bản dev
- Chọn: Bản dev trước (Lát 0–2, pilot 1) → chất lượng bù (Lát 3) → song song (Lát 4) → mọi quy mô (Lát 5, sau Lát 3) → thiết lập một lần và production (Lát 6) → vòng học, kênh vào, pilot 2 (Lát 7)
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: phần nới ở M/L chỉ vào sau khi nghiệm thu độc lập, receipt và tự quay lui đã merge — phương án 3 bỏ chốt người khi chưa có gì bù; (2) đường lùi: lát dọc mỏng trước cho số đo thật (pilot 1) trước khi đổi mô hình điều phối; (3) đơn giản: trong repo khung phần lớn task cùng ghi scripts/xt.py nên song song trước (phương án 2) ít lợi mà thêm rủi ro tích hợp khi chưa có phép so diff với files:; đúng lời chủ dự án thiết lập sau khi lên bản dev — không việc người nào trước pilot 1; công nghệ bản dev chưa chọn, T-3740 tra nguồn sống rồi T-3741 chốt bằng ADR
- Đường lùi: Xoá hoặc sửa PLAN-factory-e2e.md bằng PR; task chưa có mã nên không cần hoàn tác gì khác
- Đính chính (2026-11-11, cùng PR): chủ dự án hỏi "có bao gồm các đề xuất bổ sung chưa" — đối chiếu bảy đề xuất thấy sót Routine tuần/phân loại phản hồi, PR nâng dự án đích sau tag và chi phí mỗi lát → thêm T-3764, T-3765, sửa T-3754; PLAN nay 26 task T-3740…T-3765, thứ tự lát không đổi.
- Đính chính số (khi gộp `main` #503, 2026-11-11): `main` đã cấp T-3740 cho việc khác ở PLAN-harden-2026-11-11 — task nghiên cứu của PLAN-factory-e2e đánh số lại thành T-3766 để không tái sử dụng ID; PLAN là T-3741…T-3766.
- Đính chính số (khi gộp `main` #504, 2026-11-11): `main` tiếp tục cấp T-3741, T-3742 cho việc khác ở PLAN-harden-2026-11-11 — cả dải của PLAN-factory-e2e dời sang T-3841…T-3866 (T-37xx → T-38xx, giữ hai chữ số cuối) để hết trùng với phiên đang cấp số tuần tự; các số T-37xx ở mục này và ở commit cũ của nhánh đọc theo phép dời đó.

### D-422 · 2026-11-11T19:40:12+00:00 · Chủ dự án 2026-11-11: còn gì cần viết đặc tả thì viết nốt trước — duyệt bảy đặc tả SPEC-factory-* (deploy, intake, acceptance, parallel, scale, setup, learning) của PLAN-factory-e2e với các lựa chọn thiết kế nào?

- Phương án: (1) Duyệt bộ bảy đặc tả với: receipt là sổ theo git do xt.py deploy ghi, release-check chỉ đọc sổ; hợp đồng triển khai trung lập công cụ, gói dùng Docker Engine + Compose; bản dev là môi trường dựng lại bằng một lệnh, không phải địa chỉ luôn bật; bộ nghiệm thu khoá bằng digest ở sổ riêng và phải đỏ trước khi viết mã; mở M/L bằng hai khoá trần riêng mặc định S và 1 thuộc HARD_GATED_KEYS, dòng người dùng thử ghi MÁY MÔ PHỎNG; mục MUST lớp B vẫn là việc người; mảnh changelog.d cho CHANGELOG, sổ sách còn lại do phiên điều phối ghi; worker bắt buộc có trần chi phí; admin-plan chỉ đọc; repo sản phẩm là repo riêng hoặc bundle; không đổi schema registry · (2) Chỉ viết ADR ở từng lát (T-3841, T-3850), không viết đặc tả trước · (3) Dùng lại release_signoff: agent và stage_approval: agent cho mọi quy mô, không thêm khoá trần
- Chọn: Duyệt bộ bảy đặc tả với: receipt là sổ theo git do xt.py deploy ghi, release-check chỉ đọc sổ; hợp đồng triển khai trung lập công cụ, gói dùng Docker Engine + Compose; bản dev là môi trường dựng lại bằng một lệnh, không phải địa chỉ luôn bật; bộ nghiệm thu khoá bằng digest ở sổ riêng và phải đỏ trước khi viết mã; mở M/L bằng hai khoá trần riêng mặc định S và 1 thuộc HARD_GATED_KEYS, dòng người dùng thử ghi MÁY MÔ PHỎNG; mục MUST lớp B vẫn là việc người; mảnh changelog.d cho CHANGELOG, sổ sách còn lại do phiên điều phối ghi; worker bắt buộc có trần chi phí; admin-plan chỉ đọc; repo sản phẩm là repo riêng hoặc bundle; không đổi schema registry
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: scenario Given/When/Then có trước mã để bộ nghiệm thu độc lập bám vào; khoá trần riêng tránh nới ngầm dự án đã bật quyền ở S khi nâng khung (phương án 3 nới ngầm — research 2026-11-08 luận điểm 7); không đọc được không tính đạt; receipt do lệnh ghi và guard chặn ghi tay; lớp B giữ người đúng bảy loại máy không thể; (2) đường lùi: mỗi năng lực một khoá xt.yaml, khoá trống là hành vi cũ; (3) đơn giản: sổ theo git theo tiền lệ STAGE.json và kéo về được theo ADR-0010, không dịch vụ ngoài, không đổi schema registry, mã vẫn trong xt.py; công cụ container chọn theo dữ kiện tra 2026-11-11 (Apache-2.0, có sẵn trên runner ubuntu-latest); phương án 2 để người viết mã tự định nghĩa đạt là gì
- Đường lùi: Đặc tả chưa có mã: sửa hoặc thay bằng phiên bản 2 qua PR; từng lựa chọn đổi được ở task của nó bằng D-NNN mới ghi thay D này
- Ghi chú số: nhánh chính không có D-421 — số đó đã cấp cho bản nháp cùng quyết định này ở một nhánh cục bộ không đẩy (bản trước review); không tái sử dụng. Lựa chọn "worker nhận việc bằng nhánh remote" của bản nháp đã bị D-423 thay.

### D-423 · 2026-11-11T19:40:53+00:00 · Review độc lập bộ đặc tả SPEC-factory-* trước khi công bố trả 6 lỗi chặn, 18 mục nên sửa — sửa thiết kế thế nào?

- Phương án: (1) Sửa đặc tả trước khi mở PR: (1) đơn vị song song là tập task giao cho một worktree, phạm vi là hợp files:, worktree được tick dòng task của mình, sổ do lệnh ghi chỉ phiên điều phối chạy; (2) nhận việc bằng API tạo ref nguyên tử, nhánh quá hạn được tiếp quản bằng đẩy fast-forward; (3) trần worker đọc ở nhánh chính và thuộc HARD_GATED_KEYS, tính theo lát, cửa sổ lỗi lọt là hằng số; (4) chặn phân phối bằng tag do workflow có cổng tạo và ghi nguồn cài, không chặn install.py theo promotion; nâng dự án đích theo mô hình kéo; (5) đã có khoá nghiệm thu thì kiểm theo sổ, ghim lệnh và số ca; (6) production đòi HEAD nằm trong nhánh chính của remote, rollback cùng điều kiện quyền, digest_<env> bắt buộc, current là bản đang phục vụ; khoá trần đọc mới từ remote lấy mức thấp hơn, lệnh hàng bằng chứng phải trùng nhánh chính, không ghi đè dòng 20 của người; không thêm hàng deploy khi dự án chưa khai môi trường · (2) Công bố bản nháp và ghi 6 lỗi chặn thành nợ review, sửa khi cài · (3) Bỏ các phần bị bắt lỗi (worker ngoài phiên, production, mọi quy mô) khỏi đặc tả, chỉ giữ bản dev
- Chọn: Sửa đặc tả trước khi mở PR: (1) đơn vị song song là tập task giao cho một worktree, phạm vi là hợp files:, worktree được tick dòng task của mình, sổ do lệnh ghi chỉ phiên điều phối chạy; (2) nhận việc bằng API tạo ref nguyên tử, nhánh quá hạn được tiếp quản bằng đẩy fast-forward; (3) trần worker đọc ở nhánh chính và thuộc HARD_GATED_KEYS, tính theo lát, cửa sổ lỗi lọt là hằng số; (4) chặn phân phối bằng tag do workflow có cổng tạo và ghi nguồn cài, không chặn install.py theo promotion; nâng dự án đích theo mô hình kéo; (5) đã có khoá nghiệm thu thì kiểm theo sổ, ghim lệnh và số ca; (6) production đòi HEAD nằm trong nhánh chính của remote, rollback cùng điều kiện quyền, digest_<env> bắt buộc, current là bản đang phục vụ; khoá trần đọc mới từ remote lấy mức thấp hơn, lệnh hàng bằng chứng phải trùng nhánh chính, không ghi đè dòng 20 của người; không thêm hàng deploy khi dự án chưa khai môi trường
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: cả sáu lỗi chặn đều có đường tái hiện và phần lớn là đường để phiên tự nới (trần chi phí và khoá ở cây làm việc, xoá khoá xt.yaml để tắt kiểm, mã chưa merge lên production, rollback không cần quyền) — đúng thứ luật bất đối xứng cấm; sửa ở đặc tả rẻ hơn sửa sau khi có mã và bộ nghiệm thu đã khoá theo đặc tả sai; (2) đường lùi: chưa có mã, đổi chữ là đủ; (3) đơn giản: mô hình kéo bỏ được token ghi chéo repo (ADR-0010), tag làm thuộc tính bền thay cho trạng thái tức thời; phương án 2 đưa lỗ đã biết vào nền của 26 task; phương án 3 bỏ ba phần chủ dự án yêu cầu
- Đường lùi: Sửa đặc tả bằng PR và D-NNN mới; chưa task nào có mã

### D-424 · 2026-11-11T20:21:32+00:00 · Review #505 (bộ đặc tả) trả 3 lỗi chặn — tag phiên bản ai cũng tạo được nên không phải thuộc tính bền; deploy rollback production chạy được lệnh của nhánh chưa merge; tiếp quản nhánh quá hạn không có đồng hồ, không có bước nhận, không giữ trần chi phí — sửa thế nào?

- Phương án: (1) Sửa trong PR: (1) thuộc tính bền của một bản là attestation do workflow phát hành ký, kiểm ở nơi dùng bằng lệnh chỉ đọc release-verify; ruleset tag và luật guard cấm phiên agent tạo tag phiên bản là lớp chặn thêm; (2) rollback ở môi trường khác dev cũng đòi HEAD nằm trong nhánh chính của remote, digest_<env> chạy không có biến đáp án; (3) bỏ tự tiếp quản: nhánh quá hạn chỉ báo, phiên điều phối giao lại bằng lệnh có D-NNN, thời điểm nhận nằm trong tên ref, chi phí cộng dồn đi theo nhánh, có trần số lượt; worktree song song do xt.py tạo và không tick PLAN; ở M/L và giai đoạn 2/3 agent chỉ ký/duyệt ứng viên đã nằm trên nhánh chính; canary bằng số ngày + danh sách thu hồi; các phần còn câu hỏi chặn (F-131, F-133, F-121, F-113, F-142) về Draft, task của chúng quyết trước khi viết mã · (2) Giữ thiết kế tiếp quản tự động và vá từng lỗ (commit nhận việc, nhịp sống, bộ đếm) · (3) Ghi cả ba thành nợ review, merge đặc tả như đang có
- Chọn: Sửa trong PR: (1) thuộc tính bền của một bản là attestation do workflow phát hành ký, kiểm ở nơi dùng bằng lệnh chỉ đọc release-verify; ruleset tag và luật guard cấm phiên agent tạo tag phiên bản là lớp chặn thêm; (2) rollback ở môi trường khác dev cũng đòi HEAD nằm trong nhánh chính của remote, digest_<env> chạy không có biến đáp án; (3) bỏ tự tiếp quản: nhánh quá hạn chỉ báo, phiên điều phối giao lại bằng lệnh có D-NNN, thời điểm nhận nằm trong tên ref, chi phí cộng dồn đi theo nhánh, có trần số lượt; worktree song song do xt.py tạo và không tick PLAN; ở M/L và giai đoạn 2/3 agent chỉ ký/duyệt ứng viên đã nằm trên nhánh chính; canary bằng số ngày + danh sách thu hồi; các phần còn câu hỏi chặn (F-131, F-133, F-121, F-113, F-142) về Draft, task của chúng quyết trước khi viết mã
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: ba lỗi đều là đường đưa thứ chưa qua cổng tới nơi dùng (tag giả tới mọi dự án đích, lệnh nhánh chưa merge tới production, hai worker cùng tiêu trần); attestation là bằng chứng mà người tạo tag giả không làm ra được, khác với tên tag; một nơi quyết định giao lại thì không còn đua; (2) đường lùi: chưa có mã; phần Draft ghi rõ điều phải thử thật trước khi duyệt; (3) đơn giản: bỏ hẳn cơ chế tiếp quản tự động thay vì thêm ba cơ chế con để vá — hai lượt review liên tiếp đều tìm ra lỗ ở chính phần này nên thiết kế trên giấy chưa đủ tin, cần thử trên git/GitHub thật (phương án 2 đi tiếp trên giấy); phương án 3 đưa lỗ đã biết vào nền của 26 task
- Đường lùi: Sửa đặc tả bằng PR và D-NNN mới; chưa task nào có mã

### D-425 · 2026-11-11T23:57:24+00:00 · install.py gặp thư mục cha là symlink trên đường ghi harness/.github/adapter: từ chối cả lần cài hay bỏ qua file đó?

- Phương án: (1) Bỏ qua file đó (skipped-symlink) kèm cảnh báo, cài tiếp phần còn lại · (2) Từ chối cả lần cài (exit 2)
- Chọn: Bỏ qua file đó (skipped-symlink) kèm cảnh báo, cài tiếp phần còn lại
- Lý do (tiêu chí chất lượng cuối): Cùng quy ước AUD-HAR-010 cho symlink ở đích: đúng và an toàn (không ghi ra ngoài), đường lùi giữ nguyên, người dùng thấy cảnh báo; từ chối cả lần chặn dự án monorepo hợp lệ có .github là symlink
- Đường lùi: Đổi classify_copy trả lỗi thay vì skipped-symlink

### D-426 · 2026-11-12T00:07:26+00:00 · AUD-DATA-011: migration 0005 đã phát hành dựng index thường — sửa tại chỗ, thêm runner không transaction, hay giữ + test chặn migration mới?

- Phương án: (1) Giữ 0005, test buộc migration mới CONCURRENTLY (0005 miễn có dòng sổ), README nêu cách làm; chấp nhận tới 2027-01-21 · (2) Thêm runner kysely chạy migration không transaction (phạm vi lớn, API chưa xác minh) · (3) Sửa 0005 tại chỗ
- Chọn: Giữ 0005, test buộc migration mới CONCURRENTLY (0005 miễn có dòng sổ), README nêu cách làm; chấp nhận tới 2027-01-21
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: DB-MIG-003 cấm sửa migration đã áp; runner mới cần xác minh API kysely và có phạm vi riêng; test chặn tái phát ngay, đường lùi giữ nguyên
- Đường lùi: Bỏ MigrationIndexTest và dòng README; mở lại dòng sổ

### D-427 · 2026-11-12T05:49:35+00:00 · AUD-DEP-021 (T-3720): quét lockfile npm của gói web-api-ts bằng công cụ nào trong dep-audit.yml?

- Phương án: (1) pnpm audit --audit-level moderate với pnpm đã ghim 12.16.1 (endpoint npm bulk advisory; không thêm action hay image bên thứ ba) · (2) google/osv-scanner-action v2.7.1 (ghim SHA; action chạy image Docker theo tag, gửi tên gói/phiên bản/hash tới api.osv.dev, cần security-events: write) · (3) Tải binary osv-scanner kèm kiểm SHA256SUMS và slsa-verifier (chuỗi cung ứng mạnh nhưng thêm 2 công cụ phải ghim và bảo trì)
- Chọn: pnpm audit --audit-level moderate với pnpm đã ghim 12.16.1 (endpoint npm bulk advisory; không thêm action hay image bên thứ ba)
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: pnpm đã là phụ thuộc tin cậy của gói và pack-web-api.yml, tự đo 2026-11-12 trên lockfile thật: pnpm 12.16.1 audit → No known vulnerabilities, exit 0; phương án 2 thêm image chỉ ghim theo tag và gửi dữ liệu ra ngoài, phương án 3 thêm hai công cụ phải tự xác minh checksum; (2) đường lùi: một bước workflow; (3) đơn giản, theo chuẩn: BASE-DEP-004 chỉ đòi quét có nhịp. Ngưỡng moderate: đỏ ở mức vừa trở lên, tránh PR đỏ vì advisory thấp ở phụ thuộc gián tiếp. Chưa đo: hành vi khi lockfile ở định dạng v13 thử nghiệm
- Đường lùi: Xoá job pack-npm-audit khỏi dep-audit.yml và khối npm khỏi dependabot.yml; hoặc đổi sang phương án 2 bằng một PR

### D-428 · 2026-11-12T06:41:12+00:00 · Mốc «Lát 2 — 🟠 mới» đã xong: chạy audit delta ngay hay sau Lát 3 (🔴 guard)?

- Phương án: (1) Chạy audit delta ngay trước khi sang Lát 3 (quét lại 6 nhóm đổi file + 3 nhóm chưa quét) · (2) Sang Lát 3 trước; audit delta một lần sau Lát 3 cùng T-3729 (quét lại TEST/DOC/HAR) và trước release-check
- Chọn: Sang Lát 3 trước; audit delta một lần sau Lát 3 cùng T-3729 (quét lại TEST/DOC/HAR) và trước release-check
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: mọi diff ngoài tài liệu từ 7ca87a6 (#497…#510, #512) đã qua review độc lập sạch ở head (ADR-0057), nên quét lại ngay trùng việc; Lát 3 là các 🔴 đã biết từ audit 11-11 — hoãn không che lỗi chưa biết trong khoảng này vì review từng PR đã rà delta. (2) đường lùi: audit delta vẫn chạy trước release-check (hàng audit và review_debt chặn GO), nên không bỏ qua, chỉ gộp một lần. (3) tiết kiệm: một lượt audit nhiều nhóm thay vì hai. Điều kiện đảo: nếu Lát 3 phát sinh 🔴 mới ngoài PLAN thì audit delta ngay.
- Đường lùi: Chạy audit delta ngay ở giữa Lát 3 bằng /audit delta; thêm 🔴/🟠 mới vào PLAN-harden-2026-11-11
- Đính chính (2026-11-12, review #512 🟠-1): lời "#512 … đã qua review độc lập sạch ở head" ở trên được viết trước khi #512 có review; review sạch của #512 ghi sau, ở head chứa chính D-428. Phạm vi lập luận: #497…#510 (đã có dấu review sạch trên PR). Chưa kiểm hàng `audit`/`review_debt` của `release-check` có đòi một lượt audit delta đã chạy hay chỉ đếm 🔴/🟠 mở và file đổi sau SHA quét (hàng `review_debt` đang báo 2 file của #512) — kỷ luật chạy audit delta trước release-check là của phiên chính.

### D-429 · 2026-11-12T15:13:01+00:00 · AUD-SEC-645: CR trần ngoài nháy xử lý thế nào ở guard?

- Phương án: (1) Bỏ \r khỏi lex.whitespace của tokenizer · (2) Luật STRICT_BARE: CR trần ngoài nháy → BUDGET (chặn ở mọi chính sách)
- Chọn: Luật STRICT_BARE: CR trần ngoài nháy → BUDGET (chặn ở mọi chính sách)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: shlex.split, str.split và regex \s ở các tầng khác vẫn tách từ ở CR nên sửa tokenizer không đóng được mọi tầng; BUDGET ở tập con chuẩn đóng cùng lúc, theo D-415 (không đọc chắc → chặn, không thêm cách đọc mới). Chi phí: dòng lệnh CRLF dán vào có CR trần bị chặn — bash vốn đọc sai các lệnh đó.
- Đường lùi: Xoá luật CR khỏi STRICT_BARE và ca corpus aud645-*, rồi chọn phương án 1 nếu đo được CRLF dán vào gây chặn oan thường xuyên

### D-430 · 2026-11-13T00:49:09+00:00 · Mở rộng tập con guard đọc chắc bằng cách nào để họ lỗi cú pháp shell hội tụ?

- Phương án: (1) Thêm từng cú pháp vào bảng cấm STRICT_* · (2) Ngữ pháp dương: lệnh có luật chỉ qua khi mọi từ thuộc dạng được phép (cổng _ruled_word_why trong _allowlist_why), cú pháp bash mới mặc định ngoài tập con · (3) Parser bash thật (bashlex/tree-sitter)
- Chọn: Ngữ pháp dương: lệnh có luật chỉ qua khi mọi từ thuộc dạng được phép (cổng _ruled_word_why trong _allowlist_why), cú pháp bash mới mặc định ngoài tập con
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: bảng cấm cho qua mọi cú pháp chưa liệt kê nên 16 🔴 cùng họ vẫn mở sau 12 ngày (ADR-0063 đã hứa 'ngoài tập con → chặn'); ngữ pháp dương làm lệch của bộ đọc nghiêng về chặn. (3) stdlib-only loại phương án 3. Đo trên 18.274 lệnh thật: cổng hẹp chặn thêm 13 lệnh (0,07 %), dưới ngưỡng 0,2 %. Chủ repo đã chọn hướng 'khoá tập con đọc chắc'.
- Đường lùi: Revert từng lát (độc lập nhau); quay về bảng cấm STRICT_* của ADR-0063/0065

### D-431 · 2026-11-13T00:49:23+00:00 · Cổng tập con: mã lý do, độ rộng và ngưỡng dừng

- Phương án: (1) Mã BUDGET deny mọi chính sách, cổng hẹp (P0–P8), lớp giá trị biến không biết chấp nhận có hạn 2027-01-21 theo ADR-0067, ngưỡng dừng 0,2 % lệnh thật mỗi lát · (2) Mã mới tách ask/deny, biến thể chặt cấm mọi từ mở đầu bằng mở rộng (chặn thêm 0,41 %)
- Chọn: Mã BUDGET deny mọi chính sách, cổng hẹp (P0–P8), lớp giá trị biến không biết chấp nhận có hạn 2027-01-21 theo ADR-0067, ngưỡng dừng 0,2 % lệnh thật mỗi lát
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: BUDGET đã thuộc UNSURE_CODES nên chặn ở mọi chính sách, ADR-0018/0019 cấm guard hỏi người nên không tách ask/deny; (4) trải nghiệm: cổng hẹp chặn 0,07 % so với 0,41 % của biến thể chặt, và 2,0 % nếu cấm mọi mở rộng trần; lớp 'giá trị biến không biết' (git reset "$X") cần phạm vi chấp nhận của ADR-0067 hoặc sandbox, không đóng được ở cú pháp. Mỗi lát có ca corpus chặn + ca đối chứng allow, lát nào làm hơn 0,2 % lệnh thật đổi từ cho qua sang chặn thì không merge và mở D mới.
- Đường lùi: Đổi mã BUDGET sang mã khác hoặc nới ngưỡng bằng D mới; revert từng lát

### D-432 · 2026-11-13T00:49:24+00:00 · Hai 🔴 ngoài lớp cú pháp: 691 (ssh-agent) và 648 (formatter chạm dòng ký GO-NO-GO)

- Phương án: (1) 691 bằng đọc lại hậu tố (lệnh lạ có tên có luật trong 3 đối số đầu thì quét hậu tố như một lệnh), không bảng trình bọc; 648 xử lý phía Write/Edit (dòng §5 có ô tên/ngày mà không ở dạng bảng chuẩn thì chặn lúc ghi), ngoài cổng · (2) Bảng trình bọc lệnh mở rộng mãi cho 691; 648 chặn formatter ở Bash
- Chọn: 691 bằng đọc lại hậu tố (lệnh lạ có tên có luật trong 3 đối số đầu thì quét hậu tố như một lệnh), không bảng trình bọc; 648 xử lý phía Write/Edit (dòng §5 có ô tên/ngày mà không ở dạng bảng chuẩn thì chặn lúc ghi), ngoài cổng
- Lý do (tiêu chí chất lượng cuối): (2) giữ đường lùi và (3) đơn giản, test được: bảng trình bọc lại là danh sách cấm phải vá mãi (cùng lỗi cốt lõi); đọc lại hậu tố chỉ thêm chặn, gitleaks git --no-banner vẫn qua. 648 là lỗi ghi file, không phải đọc lệnh Bash nên không thuộc cổng.
- Đường lùi: Bỏ lát 6 và luật Write/Edit của 648; quay về bảng trình bọc hoặc ghi chấp nhận có hạn

### D-433 · 2026-11-13T00:51:31+00:00 · Cắt chỗ nào để docs/autopilot về dưới trần byte khi thêm D-429…D-432?

- Phương án: (1) Dời PLAN-3.14-app.md (đã đóng, 0 task mở, 20 KB) sang docs/archive/autopilot theo ADR-0070 · (2) Nới trần byte của docs/autopilot
- Chọn: Dời PLAN-3.14-app.md (đã đóng, 0 task mở, 20 KB) sang docs/archive/autopilot theo ADR-0070
- Lý do (tiêu chí chất lượng cuối): (1) đúng quy tắc ADR-0043: cắt chỗ khác, không nới trần; PLAN không còn task mở, PROGRESS không nhắc, chỉ SPEC-app, ADR-0038, CHANGELOG-ARCHIVE trỏ tới nên viết lại ba liên kết là đủ; test_plan_waves nhúng cứng nên không phụ thuộc đường dẫn.
- Đường lùi: git mv ngược về docs/autopilot và hoàn lại ba liên kết

### D-434 · 2026-11-13T01:31:08+00:00 · GATE_NAMES có gồm cả tên thụ động/trình thông dịch (python3, echo, cat, ls…) mà _scan_command có nhánh không?

- Phương án: (1) Giữ nguyên: gom mọi tên _scan_command có nhánh vào GATE_NAMES · (2) Tách thêm GATE_PASSIVE (trình thông dịch không phải shell + bảng thụ động) khỏi GATE_NAMES; test buộc mỗi tên rẽ nhánh phải thuộc một trong hai tập
- Chọn: Tách thêm GATE_PASSIVE (trình thông dịch không phải shell + bảng thụ động) khỏi GATE_NAMES; test buộc mỗi tên rẽ nhánh phải thuộc một trong hai tập
- Lý do (tiêu chí chất lượng cuối): (1) đúng và nhất quán: ADR-0076 ghi python3 scripts/xt.py … không qua cổng và D-432 coi echo/grep/cat là bảng thụ động, nên cổng không được kích hoạt ở các tên đó; (4) trải nghiệm: phương án 1 kéo python3/echo vào cổng ở lát 2 và có rủi ro vượt ngưỡng chặn oan 0,2 % của D-431. Test hai tập vẫn bắt tên rẽ nhánh mới bị quên.
- Đường lùi: Gộp GATE_PASSIVE trở lại GATE_NAMES (một dòng) nếu đo thấy lát 2 cần kích hoạt ở tên thụ động

### D-435 · 2026-11-13T02:36:22+00:00 · Trình thông dịch (python3/node/perl/ruby/php) nằm ở GATE_PASSIVE (D-434) nên cổng P2/P3 không kích hoạt: python3 "$X"-c '…' (mở rộng dính vào cờ -c) vẫn lọt sau ADR-0076. Xử lý thế nào?

- Phương án: (1) Kích hoạt cổng P2/P3 cho trình thông dịch (bỏ python3/node/perl/ruby/php khỏi GATE_PASSIVE) · (2) Giữ PASSIVE nhưng thêm luật hẹp: cờ của trình thông dịch có mở rộng/glob → BUDGET (cờ -c/-e/-m/--eval… nguyên văn, mở rộng chỉ ở đối số sau)
- Chọn: Giữ PASSIVE nhưng thêm luật hẹp: cờ của trình thông dịch có mở rộng/glob → BUDGET (cờ -c/-e/-m/--eval… nguyên văn, mở rộng chỉ ở đối số sau)
- Lý do (tiêu chí chất lượng cuối): (1) an toàn và (4) trải nghiệm: bỏ trình thông dịch khỏi PASSIVE kéo mọi lệnh 'python3 scripts/xt.py …', 'python3 -m unittest …' qua cổng (hàng nghìn lệnh lành mỗi phiên) và là rủi ro vượt ngưỡng chặn oan 0,2 % của D-431; luật hẹp chỉ chạm lệnh mà CỜ có mở rộng (hiếm) nên đóng đúng lỗ python3 "$X"-c mà không đổi D-434. Cổng vẫn ngữ pháp dương: mọi từ ở vị trí cờ của trình thông dịch phải nguyên văn.
- Đường lùi: Bỏ luật hẹp, chuyển trình thông dịch về GATE_NAMES nếu đo cho thấy chặn oan thấp

### D-436 · 2026-11-13T02:51:24+00:00 · Cắt chỗ nào để docs/ops về dưới trần byte khi ghi AUD-SEC-724…728 (còn 996 B dưới trần)?

- Phương án: (1) Dời AUDIT-REPORT-2026-11-04-delta.md và AUDIT-REPORT-2026-11-05-delta.md (14,5 KB) sang docs/archive/ops theo ADR-0070 · (2) Dời GO-NO-GO của bản cũ (3.29.0…3.32.0) · (3) Nới trần byte của docs/ops
- Chọn: Dời AUDIT-REPORT-2026-11-04-delta.md và AUDIT-REPORT-2026-11-05-delta.md (14,5 KB) sang docs/archive/ops theo ADR-0070
- Lý do (tiêu chí chất lượng cuối): (1) đúng quy tắc ADR-0043/ADR-0070: cắt chỗ khác, không nới trần; giữ báo cáo đầy đủ gần nhất (2026-11-02-full) và delta gần nhất (2026-11-11); không công cụ nào đọc hai báo cáo theo đường dẫn (grep scripts/, tests/, .github/, .claude/, framework/), PROGRESS không nhắc; chỉ AUDIT-STATUS có hai liên kết, viết lại cùng liên kết trong hai báo cáo, check-links xanh. (2) bị loại: GO-NO-GO 3.30.0…3.31.1 còn chờ người ký (PROGRESS) và guard chặn dời GO-NO-GO*.md bằng Bash.
- Đường lùi: git mv ngược về docs/ops và hoàn lại liên kết

### D-437 · 2026-11-13T07:40:47+00:00 · Lát 2: P2 (không tra GIT_DANGER_LONG) buộc đổi expect của ca từng là đối chứng cho qua (--set-upstream$X, --verbose$X, --soft$X, curl -G -sSd$TOKEN…). Chấp nhận hay thu hẹp P2 bằng bảng cờ nguy hiểm theo lệnh con?

- Phương án: (1) A: đổi expect các ca đó sang BUDGET và ghi D (theo đúng ADR-0076, chặn oan đo được 0,005 %) · (2) B: thu hẹp P2 bằng bảng cờ nguy hiểm theo từng lệnh con (quay lại cách liệt kê mà ADR đã loại; 711 còn lọt dạng mới)
- Chọn: A: đổi expect các ca đó sang BUDGET và ghi D (theo đúng ADR-0076, chặn oan đo được 0,005 %)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: bảng cờ theo lệnh con chính là danh sách cấm đã gây 16 🔴 cùng họ (D-430); (4) trải nghiệm: đo trên 19.026 lệnh Bash thật chỉ 1 lệnh (0,005 %, dưới ngưỡng 0,2 % của D-431) đổi từ cho qua sang chặn — một vòng lặp git log -S"$id" có giá trị dính liền cờ ngắn. Cách viết lại có sẵn: tên cờ nguyên văn, mở rộng chỉ ở giá trị sau dấu = hoặc ở đối số kế.
- Đường lùi: Thu hẹp P2 bằng bảng cờ theo lệnh con (phương án B) nếu đo cho thấy chặn oan thường xuyên; khôi phục expect cũ của các ca control

### D-438 · 2026-11-13T07:40:48+00:00 · Lát 2: cổng _ruled_word_why ghi đè câu hỏi BUDGET đã có của luật cũ (gh … $(echo)-d ở strict đổi ask → deny; dấu GIT_DYN_FLAG_MARK không còn lệnh thật sinh ra). Chấp nhận hay cổng nhường khi luật cũ đã hỏi BUDGET?

- Phương án: (1) A: chấp nhận (BUDGET là deny ở mọi chính sách), đổi quyết định thô sang deny và thay ví dụ của dấu · (2) B: cổng nhường khi luật cũ đã hỏi BUDGET (sửa _argv_shell_check)
- Chọn: A: chấp nhận (BUDGET là deny ở mọi chính sách), đổi quyết định thô sang deny và thay ví dụ của dấu
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: D-431 đặt BUDGET deny ở mọi chính sách và ADR-0018/0019 cấm guard hỏi người, nên 'ask' mang mã BUDGET vốn đã thành deny — quyết định CUỐI không đổi; phương án B thêm một nhánh ngoại lệ vào _argv_shell_check (thêm cách đọc mới, ngược D-415). Đây là siết (ask → deny), không phải hạ mã như lỗi review #523.
- Đường lùi: Thêm nhánh nhường BUDGET vào _argv_shell_check và khôi phục 5 dòng AS_MAIN raw ask

### D-439 · 2026-11-13T07:40:49+00:00 · printf ở GATE_PASSIVE dù printf -v ghi biến; pytest/tox/nox ở GATE_NAMES trong khi ADR-0076 ghi pytest không qua cổng. Xếp thế nào?

- Phương án: (1) printf → GATE_NAMES; pytest/tox/nox giữ GATE_NAMES (siết, chặn oan thêm đo được 0 ở cả hai), ADR dòng 56 được D này đính chính · (2) printf giữ PASSIVE; pytest/tox/nox → GATE_PASSIVE theo câu chữ ADR
- Chọn: printf → GATE_NAMES; pytest/tox/nox giữ GATE_NAMES (siết, chặn oan thêm đo được 0 ở cả hai), ADR dòng 56 được D này đính chính
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: đo trên 19.026 lệnh Bash thật cả hai phương án chênh 0 lệnh; khi chi phí bằng nhau chọn bên chặt (printf -v ghi biến như read/let; pytest chạy mã từ conftest/-p). ADR-0076 không sửa (đã Accepted): câu 'pytest không qua cổng' bị D này thay — cổng chỉ chặn dạng cờ/lệnh con có mở rộng nên rất hiếm chạm pytest.
- Đường lùi: Chuyển printf về GATE_PASSIVE hoặc pytest/tox/nox sang GATE_PASSIVE (sửa PASSIVE_PIN và test ghim)

### D-451 · 2026-11-13T11:35:37+00:00 · Xếp hai sửa tài liệu pilot ở đâu?

- Phương án: (1) Tạo ca cho/chặn giả chỉ để gắn ID đã sửa · (2) Xếp hai sửa tài liệu vào nhóm tài liệu/bằng chứng có sẵn, giữ review nguồn sống và kiểm liên kết
- Chọn: Xếp hai sửa tài liệu vào nhóm tài liệu/bằng chứng có sẵn, giữ review nguồn sống và kiểm liên kết
- Lý do (tiêu chí chất lượng cuối): Nhóm cũ giữ nghĩa/ngưỡng, thêm hai ID. Review độc lập nguồn sống: workflow ghim/API environment/metadata; receipt chưa xác minh, không tạo ca giả.
- Đường lùi: Có adapter triển khai thật: thêm ca, gỡ hai ID khỏi scope.
### D-442 · 2026-11-13T10:37:42+00:00 · Khôi phục vòng bị chặn khi đổi PLAN hoặc ngân sách như thế nào?

- Phương án: (1) Từ chối mọi loop init tới khi loop unblock · (2) Giữ nguyên cờ blocked, lý do và thời điểm qua mọi loop init; chỉ loop unblock có lý do mới gỡ chặn
- Chọn: Giữ nguyên cờ blocked, lý do và thời điểm qua mọi loop init; chỉ loop unblock có lý do mới gỡ chặn
- Lý do (tiêu chí chất lượng cuối): Từ chối init gây bế tắc khi ngân sách hết hoặc PLAN mất vì unblock cũng từ chối. Mang cờ giữ nguyên hàng rào và bằng chứng gỡ chặn, đồng thời cho sửa PLAN/ngân sách. Hướng dẫn release dùng lối ra thật của vòng.
- Đường lùi: Hoàn lại bản vá và test trong PR riêng nếu hợp đồng vòng cần đổi.

### D-450 · 2026-11-13T11:35:35+00:00 · Đóng AUD-HAR-378/379 trong corpus khi adapter hiện tại chưa chạy vòng thật?

- Phương án: (1) Chỉ thêm ID hoặc miễn trừ vào scope · (2) Thêm adapter loop_block giới hạn, chạy CLI thật và kiểm trạng thái/hướng dẫn
- Chọn: Thêm adapter loop_block giới hạn, chạy CLI thật và kiểm trạng thái/hướng dẫn
- Lý do (tiêu chí chất lượng cuối): Hành vi block/init/unblock là quyết định tự chủ nên phải có bằng chứng corpus. Hai kịch bản carry/expired, mỗi kịch bản có control phục hồi; mutation bỏ cờ phải false_green, sai lối ra phải mismatch. Không gắn nhãn vào ca không liên quan hay nới yêu cầu phủ.
- Đường lùi: Tách adapter bằng PR riêng khi có nhóm corpus vòng lặp tương đương, giữ các ca và không khai đóng nợ nếu mất coverage.
### D-440 · 2026-11-13T10:26:25+00:00 · Lát 4: cờ exec ngoài -a TÊN (AUD-SEC-659) và {fd}> đứng đầu lệnh (AUD-SEC-657/700) — BUDGET như bảng P0 của ADR-0076 hay đọc lại như bash?

- Phương án: (1) BUDGET mọi lệnh có luật mà exec có cờ ngoài -a TÊN hoặc có {fd}> ở đầu (đúng chữ ADR; phải đổi ca đối chứng d432-ctl-432-exec-al (exec -al bash -c true, #433)) · (2) Đọc lại như bash: cụm cờ exec theo getopt (_wrapper_opt_takes_next, như _exec_login) và {tên} coi như số fd trong _strip_prefixes — dạng nguy hiểm ra cùng mã dạng trơn, dạng lành vẫn qua
- Chọn: Đọc lại như bash: cụm cờ exec theo getopt (_wrapper_opt_takes_next, như _exec_login) và {tên} coi như số fd trong _strip_prefixes — dạng nguy hiểm ra cùng mã dạng trơn, dạng lành vẫn qua
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: đọc lại cho đúng mã luật cũ của dạng trơn (exec -la x git push --force → RULE_DENY như dạng không cờ; {fd}>o git reset --hard → RULE_DENY) — đóng đúng lỗ 657/659/700 mà KHÔNG làm đổi mã luật; (3) bền/đơn giản: dùng lại cơ chế getopt đã có của _exec_login thay vì liệt kê; (4) trải nghiệm: không đụng ca #433 (exec -al bash -c true) và đo thêm 0 lệnh thật bị chặn nếu chọn BUDGET cho {fd}> nên không cần siết thêm. Ngoại lệ ADR chỉ là lựa chọn cách đóng, không nới luật.
- Đường lùi: Chuyển sang BUDGET đúng chữ ADR (exec cờ lạ, {fd}> đầu lệnh có luật), đổi ca d432-ctl-432-exec-al sang BUDGET và ghi lý do

### D-441 · 2026-11-13T10:27:22+00:00 · docs/autopilot vượt trần byte 318 B sau D-440 và T-3790: cắt chỗ nào?

- Phương án: (1) Dời PLAN-harden-2026-11-05.md (đã đóng, 0 task mở, 3,5 KB) sang docs/archive/autopilot theo ADR-0070 · (2) Nới trần byte của docs/autopilot
- Chọn: Dời PLAN-harden-2026-11-05.md (đã đóng, 0 task mở, 3,5 KB) sang docs/archive/autopilot theo ADR-0070
- Lý do (tiêu chí chất lượng cuối): (1) đúng quy tắc ADR-0043: cắt chỗ khác, không nới trần; PLAN không còn task mở, PROGRESS không nhắc, các chỗ nhắc (ADR-0069, DECISIONS, CHANGELOG, guard.py) chỉ là văn xuôi nên không có liên kết nào hỏng; xt.py vẫn quét docs/archive/autopilot khi cấp số task nên T-NNNN không tái sử dụng.
- Đường lùi: git mv ngược PLAN-harden-2026-11-05.md về docs/autopilot

### D-443 · 2026-11-13T11:11:58+00:00 · Khôi phục CI #530 khi test_fast có nháy lồng ngoài ngữ pháp P0?

- Phương án: (1) Mở ngoại lệ số học có nháy lồng trong guard · (2) Giữ guard; lấy nproc vào biến rồi tính cùng ceil(N/2)
- Chọn: Giữ guard; lấy nproc vào biến rồi tính cùng ceil(N/2)
- Lý do (tiêu chí chất lượng cuối): Hai ngoại lệ parser thử nghiệm đều bị review độc lập tìm ra bypass thật bằng sentinel vô hại. Theo D-415, viết lại lệnh vào tập con đọc chắc; giữ fallback 2, tập test, runner, công thức và ngưỡng. Test so sánh 12 đầu vào số và ca nproc lỗi cho kết quả như cũ; hai payload phải vẫn BUDGET.
- Đường lùi: Hoàn lại cú pháp lệnh khi có parser nháy đủ bằng chứng; không nới guard hay cổng để phục hồi CI.
### D-444 · 2026-11-13T11:12:00+00:00 · P4 xử lý thay lệnh trần có hậu tố và câu hỏi GO_SIGN cũ thế nào?

- Phương án: (1) Ngoại lệ cho những câu hỏi hoặc control từng được phép · (2) Áp đúng P4; bare substitution còn chữ sau ra BUDGET, giữ các deny cũ
- Chọn: Áp đúng P4; bare substitution còn chữ sau ra BUDGET, giữ các deny cũ
- Lý do (tiêu chí chất lượng cuối): D-415: tập con đọc chắc. patch đổi raw ask GO_SIGN → deny BUDGET (default vẫn deny; strict siết ask), không nới ma trận build/harden. Mẫu 505 lượt không đổi quyết định, chưa đại diện lịch sử; bản nháp, AUD-SEC-609 mở.
- Đường lùi: Hoàn lại lát P4 bằng PR riêng nếu phép đo rộng hơn vượt 0,2%; không đổi ngưỡng hay che lỗ còn lại.

### D-447 · 2026-11-13T11:22:00+00:00 · P4 có giữ thay lệnh trần dính tiền tố ở từ cuối khi có thể thành đường gốc?

- Phương án: (1) Giữ phạm vi chỉ hậu tố, để AUD-SEC-609 mở · (2) Chặn cả tiền tố/hậu tố, chỉ giữ thay lệnh trần là nguyên từ cuối
- Chọn: Chặn cả tiền tố/hậu tố, chỉ giữ thay lệnh trần là nguyên từ cuối
- Lý do (tiêu chí chất lượng cuối): Guard-only probe rm -rf /$(echo) được cho qua, còn Bash stub rm chỉ in argv xác nhận đối số cuối thành /. Đây là cùng lỗi thu hẹp argv nên chọn cách chặt theo D-415; dạng có nháy giữ nguyên. Thay thế giới hạn chỉ hậu tố của D-444; cập nhật control dính tiền tố và test viết lại có nháy. Không đổi ngưỡng D-431.
- Đường lùi: Hoàn lại phần mở rộng P4 bằng PR riêng nếu số đo rộng hơn vượt ngưỡng, giữ ca khai thác và ghi rõ residual.
### D-445 · 2026-11-13T11:12:01+00:00 · Ngoặc trong tham số Bash không nháy làm lệch tokenizer, nên chặn ở đâu?

- Phương án: (1) Mở rộng parser để hiểu mọi dạng tham số lồng · (2) Precheck lexical theo ngữ cảnh nháy, ngoài tập con trả BUDGET
- Chọn: Precheck lexical theo ngữ cảnh nháy, ngoài tập con trả BUDGET
- Lý do (tiêu chí chất lượng cuối): D-415 ưu tiên chặn cú pháp chưa đọc chắc. Precheck trước tách argv đóng cả thay lệnh/thay tiến trình trong tham số; literal và dạng có nháy giữ nguyên. Một số lý do RULE_DENY thành BUDGET nhưng ma trận chính sách không nới deny; corpus cũ không đổi quyết định. RecursionError ở lối đọc sớm được tách thành lát kế, không khai đã đóng.
- Đường lùi: Hoàn lại precheck bằng PR riêng khi có parser tương đương được kiểm đối kháng; giữ các ca regression.

### D-452 · 2026-11-13T11:47:36+00:00 · Khởi tạo dự án mới offline nguyên tử và không chạy hook trước commit đầu thế nào?

- Phương án: (1) Bootstrap trực tiếp trong đích, giữ file dở khi hỏng · (2) Dựng ở sibling riêng, commit rồi hook/doctor, công bố bằng rename nguyên tử
- Chọn: Dựng ở sibling riêng, commit rồi hook/doctor, công bố bằng rename nguyên tử
- Lý do (tiêu chí chất lượng cuối): Đích thiếu hoặc rỗng; rename thất bại khi đích có nội dung hay symlink, tránh hai lần chạy ghi đè. Không nhúng đường staging vào file. Init không template, core.hooksPath chỉ repo mới; manifest khai trước đường hook cuối, commit đầu rồi mới copy hook và doctor trước công bố. Lọc GIT_* để không chạm repo khác; danh tính thiếu chỉ ghi tạm cục bộ. Ý tưởng luôn là dữ liệu, không remote/network.
- Đường lùi: Giữ installer cũ nguyên; bỏ nhánh --new bằng PR riêng nếu có lỗi nguyên tử, giữ regression và không tự sửa thư mục đã có dữ liệu.

### D-453 · 2026-11-13T12:04:43+00:00 · Khởi tạo offline có bỏ toàn bộ kiểm tra doctor hay chỉ probe phiên bản từ xa?

- Phương án: (1) Monkeypatch doctor hoặc bỏ các kiểm tra sâu khi bootstrap · (2) Thêm doctor --offline, chỉ bỏ kiểm phiên bản từ xa mang tính gợi ý
- Chọn: Thêm doctor --offline, chỉ bỏ kiểm phiên bản từ xa mang tính gợi ý
- Lý do (tiêu chí chất lượng cuối): F-111 phải tạo dự án không mạng, nhưng vẫn cần mọi kiểm tra cục bộ. Thêm cờ rõ nghĩa và giữ hành vi online mặc định; --new gọi doctor đã cài với --offline. Regression phải chứng minh không gọi probe mạng và vẫn kiểm hook/framework/cổng. Không giả VERSION hay thay kết quả doctor.
- Đường lùi: Bỏ nhánh --offline bằng PR riêng nếu doctor tách kiểm local/remote theo API tương đương; giữ hợp đồng offline của --new.

### D-455 · 2026-11-13T13:01:54+00:00 · Giữ inode của đích rỗng khi người gọi đang đứng trong thư mục đó như thế nào?

- Phương án: (1) Thay cả thư mục bằng rename rồi bắt người gọi cd lại hoặc từ chối dấu chấm · (2) Đích mới dùng staging; đích rỗng có sẵn giữ inode, claim .git độc quyền rồi bootstrap tại chỗ
- Chọn: Đích mới dùng staging; đích rỗng có sẵn giữ inode, claim .git độc quyền rồi bootstrap tại chỗ
- Lý do (tiêu chí chất lượng cuối): Probe shell thật thấy rename cả thư mục làm cwd cũ mất liên kết, dù tên đích có đủ file. Giữ inode cho đích có sẵn; ghi tương đối trong thư mục đã giữ, kiểm danh tính đích trước mỗi pha và không đi theo symlink thay thế. Khi hỏng giữ output dở và dữ liệu đồng thời, không xoá đệ quy đích có sẵn. Đích chưa tồn tại vẫn công bố staging nguyên tử. Chỉ thay nhánh đích rỗng của D-452; không thêm hạn chế dùng dấu chấm.
- Đường lùi: Hoàn lại nhánh tại chỗ khi có cách công bố giữ cwd tương đương; giữ probe shell/race và không xoá dữ liệu để khôi phục.

### D-457 · 2026-11-13T13:19:31+00:00 · Tạo chỗ cho các lát harden và xưởng dưới trần docs/autopilot bằng cách nào?

- Phương án: (1) Dời hai PLAN factory-A và factory-BE đã đóng, không còn trong PROGRESS, vào docs/archive/autopilot theo ADR-0070 · (2) Tăng trần byte docs/autopilot
- Chọn: Dời hai PLAN factory-A và factory-BE đã đóng, không còn trong PROGRESS, vào docs/archive/autopilot theo ADR-0070
- Lý do (tiêu chí chất lượng cuối): Hai PLAN có 13 task đều đóng, không được PROGRESS nhắc là việc sống; dời giữ nguyên lịch sử và số ID, viết lại liên kết. Không đổi trần hoặc dời PLAN đang chạy.
- Đường lùi: git mv ngược và hoàn lại liên kết trong PR riêng.

### D-459 · 2026-11-13T13:21:24+00:00 · P4: cùng thân bash -c chứa $(pwd)/sub bị tokenizer thay bằng $PWD, làm mất chặn khi bọc. Xử lý thế nào?

- Phương án: (1) Kiểm P4 trên đường thân shell literal nguyên văn đang có trước bước thay $(pwd), không thêm parser · (2) Miễn $(pwd) hoặc nới bất biến wrapper của fuzz
- Chọn: Kiểm P4 trên đường thân shell literal nguyên văn đang có trước bước thay $(pwd), không thêm parser
- Lý do (tiêu chí chất lượng cuối): Cùng byte thân lệnh phải giữ kết luận khi bọc bash -c. Miễn trừ hoặc bỏ invariant che một đường mất cú pháp. Dùng đường raw literal sẵn có giữ D415; phải giữ quoted/whole-final control và đo lại đúng source.
- Đường lùi: Revert bản bổ sung trong PR riêng; giữ audit609 mở và ca fuzz đỏ làm bằng chứng.

### D-460 · 2026-11-13T13:24:09+00:00 · F111: publish thư mục mới mà không thay inode thư mục xuất hiện đồng thời như thế nào?

- Phương án: (1) Mkdir đích thiếu với exist_ok=False rồi bootstrap qua cwd giữ inode; giữ output dở nếu lỗi, cùng cơ chế claim .git như đích rỗng đã có · (2) Giữ staging rồi thêm rename-noreplace riêng theo từng hệ điều hành
- Chọn: Mkdir đích thiếu với exist_ok=False rồi bootstrap qua cwd giữ inode; giữ output dở nếu lỗi, cùng cơ chế claim .git như đích rỗng đã có
- Lý do (tiêu chí chất lượng cuối): Path.rename ghi đè thư mục rỗng xuất hiện giữa chừng, làm cwd của người khác mất liên kết. Exclusive mkdir portable trong stdlib nhận một đích duy nhất; giữ inode và dữ liệu khi lỗi quan trọng hơn atomic publish. Chỉ ghi sau khi kiểm đầu vào. Từ chối nếu tiến trình khác tạo đích trước mkdir; không chuyển sang nhánh existing trong race. Thay D452 phần staging cho đích thiếu.
- Đường lùi: Khôi phục staging chỉ khi có primitive no-replace portable và probe giữ inode qua race xanh; giữ regression cạnh tranh.

### D-475 · 2026-11-13T14:49:02+00:00 · T3763 Gate gốc có ba ALLOW process-sub argv trái P4: giữ grammar hay miễn các lệnh cat/echo/source này?

- Phương án: (1) Giữ P4: đúng ba process-sub argv thành BUDGET rõ ràng, giữ đối chứng ALLOW bằng script/input file nguyên văn · (2) Thêm ngoại lệ cho nội dung process-sub được xem là lành
- Chọn: Giữ P4: đúng ba process-sub argv thành BUDGET rõ ràng, giữ đối chứng ALLOW bằng script/input file nguyên văn
- Lý do (tiêu chí chất lượng cuối): Gate riêng đã chạy801test891s, chỉ ba subtest bash x.sh <(cat f), bash <(echo echo-hi), source <(printf...) trái hợp đồng tất cả process-sub argv ngoài tập con (D444/ADR0076). Ngoại lệ theo nội dung lành quay lại bảng cấm. Đổi đúngbaexpect là siết theo spec, không hạ invariant hay phạm vi; hashguard/505sample0delta giữ nguyên. Fuzz đầy đủ đã qua ở lượt riêng.
- Đường lùi: Chỉ mở process-sub qua SPEC/ADR có bộ đọc và bằng chứng tương đương; không trả expect ALLOW khi parser chưa chắc.

### D-478 · 2026-11-13T16:30:30+00:00 · P4 gate-fast toàn repo còn hai ALLOW dùng thay lệnh trần/process-sub argv trái grammar: xử lý thế nào?

- Phương án: (1) Đúng hai input cũ thành BUDGET, thêm quoted/literal rewrites ALLOW ở default và strict; numeric-loop giữ nguyên assertion · (2) Miễn hai dạng lành cụ thể để giữ ALLOW cũ
- Chọn: Đúng hai input cũ thành BUDGET, thêm quoted/literal rewrites ALLOW ở default và strict; numeric-loop giữ nguyên assertion
- Lý do (tiêu chí chất lượng cuối): Full455classsummaries chỉ có hai mâu thuẫn grammar và mộtnumeric-loop chưa rõnguyênnhân. Probe2original+2rewrites default/strict8callsđúngkếtluận; numericquietbaseline75ebd025/candidateec758 đềuallowNONE với8sunchanged, CPU1.68/1.57s, chưađủquykếtlượtđỏdotải. Khôngthêmexemption, khôngnớiSCAN_SECONDS/timeout/invariant. Chỉbổsungfailurediagnostic nếu cầnđểgiữreason/code lầnsau.
- Đường lùi: Mở dạng ngoài grammar chỉ qua ADR có bằngchứng tươngđương; không trả ALLOW hoặc tăngbudget chỉđểcổngxanh.
### D-477 · 2026-11-13T15:59:22+00:00 · Lát T3736/T3737 vượt150dòng khi cần adapter corpus CLI thật: tách hình thức hay giữ một PR nguyên khối?

- Phương án: (1) Một PR cùng lifecyclefix, adapter giới hạn, hồi quy và auditrefs; mỗi phần cần để bằng chứng đúng hành vi · (2) Tách nhiều PR helper/adapter/fix làm mỗi phần dưới150dòng
- Chọn: Một PR cùng lifecyclefix, adapter giới hạn, hồi quy và auditrefs; mỗi phần cần để bằng chứng đúng hành vi
- Lý do (tiêu chí chất lượng cuối): Hai bug cùng hợp đồng blocked và recovery. Đóng HAR378379 đòi ca thật carry/expired/control cùng lúc, không gắnIDvào ca khôngliênquan hoặc miễntrừ scope. Gitfixture phải cáchly routing/config để tests khôngđụngrepo ngoài. Mộtlát rollbackđược, độc lậpreviewvàgate-fast xanh; tách chỉ đểđếm dòng làm review phải ghép nhiều phần bằngchứng.
- Đường lùi: Revert toàn PR hoặc tách adapter ở PR sau khi có nguồn bằngchứng tươngđương, không bỏ coverage hoặc khai đóng nợ khi mất ca.

### D-479 · 2026-11-14T02:39:45+00:00 · PR #513: nâng gói web-api-ts sau khi Biome kiểm YAML và kiểu Node vượt runtime?

- Phương án: (1) Nâng Kysely, Biome và Vitest; giữ @types/node 24.19.2 và chuẩn hoá khoảng trắng trước chú thích trong mẫu xt.yaml · (2) Giữ cả nhóm ở bản cũ và đợi Dependabot tách các nâng cấp
- Chọn: Nâng Kysely, Biome và Vitest; giữ @types/node 24.19.2 và chuẩn hoá khoảng trắng trước chú thích trong mẫu xt.yaml
- Lý do (tiêu chí chất lượng cuối): Kiểu Node bám runtime 24; cách sinh YAML giữ nguyên giá trị, vẫn được formatter kiểm; lint, typecheck, build và 34 test trên PostgreSQL đã chạy
- Đường lùi: Revert PR #513 để trở về lockfile và khoảng trắng mẫu trước nâng cấp

### D-480 · 2026-11-14T03:11:52+00:00 · T-3729: kiểm việc quét lại TEST, DOC, HAR bằng cổng nào?

- Phương án: (1) Kiểm sổ theo schema và đòi đúng ba nhóm có trạng thái đã quét · (2) Dùng audit check --strict cho cả sổ và mọi nợ phát hành
- Chọn: Kiểm sổ theo schema và đòi đúng ba nhóm có trạng thái đã quét
- Lý do (tiêu chí chất lượng cuối): Cổng cũ exit 0 khi cả ba nhóm chưa quét. Cổng theo phạm vi kiểm đúng việc và không buộc đóng nợ ngoài T-3729
- Đường lùi: Revert thay đổi Gate của T-3729, giữ cổng phát hành audit --strict

### D-481 · 2026-11-14T03:31:15+00:00 · Audit DOC: đồng bộ hướng dẫn G7/MVP với quyền opt-in đã triển khai ra sao?

- Phương án: (1) Trỏ README và vòng đời tới ADR-0069/0074, nêu người duyệt mặc định và phạm vi MVP · (2) Chép lại điều kiện chi tiết trong từng tài liệu
- Chọn: Trỏ README và vòng đời tới ADR-0069/0074, nêu người duyệt mặc định và phạm vi MVP
- Lý do (tiêu chí chất lượng cuối): Giữ một nhà cho điều kiện; lời hướng dẫn khớp code đang chạy và không thay đổi điều kiện phê duyệt
- Đường lùi: Revert lát tài liệu để phục hồi cách diễn đạt trước đó

### D-482 · 2026-11-14T03:45:11+00:00 · Giữ trần docs/autopilot khi hợp nhất các PR sau #532 bằng cách nào?

- Phương án: (1) Dời nguyên văn các quyết định cũ đã có trong bản phát hành sang sổ tháng theo D-314 · (2) Dời thêm PLAN đã đóng sang kho theo ADR-0070
- Chọn: Dời nguyên văn các quyết định cũ đã có trong bản phát hành sang sổ tháng theo D-314
- Lý do (tiêu chí chất lượng cuối): Các PR đang sửa PLAN hoặc cần nghiệm thu chúng; sổ tháng được máy đọc, giữ nguyên ID và giảm xung đột trên các mục đang dùng
- Đường lùi: Đưa các mục về đúng thứ tự trong DECISIONS.md và phục hồi mô tả phạm vi sổ tháng

### D-483 · 2026-11-14T04:00:47+00:00 · AUD-TEST-105: xử lý cặp mẫu retry CPU được ghép chéo thế nào?

- Phương án: (1) Dùng cặp nhỏ/lớn từ cùng lần đo lại · (2) Giữ cực trị từ hai lần đo và thêm báo cáo chỉ số riêng
- Chọn: Dùng cặp nhỏ/lớn từ cùng lần đo lại
- Lý do (tiêu chí chất lượng cuối): Nếu cả hai lượt đều vượt ngưỡng, phép kiểm phải đỏ; đối chiếu trong cùng lượt giữ tỷ lệ, sàn, độ dư và một lần retry
- Đường lùi: Revert thay đổi helper và ca đồng hồ giả nếu cần
### D-485 · 2026-11-14T07:23:00+00:00 · Chọn chính sách runtime cho X-Templates khi chuyển Python 3.15?

- Phương án: (1) Chỉ hỗ trợ dòng Python 3.15, ghim 3.15.2 trong repo và CI · (2) Dùng Python 3.15 mặc định, giữ cổng hỗ trợ 3.11 và 3.14
- Chọn: Chỉ hỗ trợ dòng Python 3.15, ghim 3.15.2 trong repo và CI
- Lý do (tiêu chí chất lượng cuối): Người dùng yêu cầu bỏ các dòng cũ. Một dòng Python giữ môi trường phát triển và CI nhất quán. Giữ kiểm thử nhánh main và ngưỡng coverage hiện hành.
- Đường lùi: Revert PR runtime và trả về bản khung trước khi nâng nếu dự án đích chưa chuyển được.

### D-484 · 2026-11-14T04:01:16+00:00 · T-3842: tách việc đưa CLI triển khai vào khung ra sao?

- Phương án: (1) Tách bộ đọc sổ và deploy status khỏi lệnh có hiệu ứng · (2) Đưa cùng lúc bộ đọc, chạy và quay lui
- Chọn: Tách bộ đọc sổ và deploy status khỏi lệnh có hiệu ứng
- Lý do (tiêu chí chất lượng cuối): Bộ đọc sổ có test offline và có thể dùng chung cho release-check và registry. Lát điều khiển cần giữ trạng thái khi thất bại và cổng quyền riêng.
- Đường lùi: Revert lát đọc sổ mà chưa cần thay đổi đích triển khai hay dữ liệu thật

### D-486 · 2026-11-14T08:41:08+00:00 · Cổng merge và thứ tự PR cho khung và dự án đích?

- Phương án: (1) CI xanh, ưu tiên số PR tăng dần · (2) Giữ review bắt buộc theo làn
- Chọn: CI xanh, ưu tiên số PR tăng dần
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu áp dụng cho cả dự án đích và không bắt buộc review; giữ check CI và ghim head
- Đường lùi: Đặt merge_review required và khôi phục thứ tự steward theo ADR-0079

### D-488 · 2026-11-14T13:06:45+00:00 · Cổng merge làm gì khi không xác minh được ruleset hoặc nguồn của check bắt buộc?

- Phương án: (1) Giữ hành vi hiện tại và dựa vào ruleset GitHub · (2) Không kết luận merge khi không đọc được ruleset hoặc không xác minh đúng app; giữ CI và ruleset
- Chọn: Không kết luận merge khi không đọc được ruleset hoặc không xác minh đúng app; giữ CI và ruleset
- Lý do (tiêu chí chất lượng cuối): Hai fixture độc lập tái hiện verdict merge sai; GitHub yêu cầu check từ app đã ghim, nên chờ bằng chứng đầy đủ giữ an toàn và đường lùi
- Đường lùi: Revert PR nếu giao diện GitHub không cung cấp đủ nguồn và khôi phục xử lý thủ công trong lúc sửa adapter

### D-489 · 2026-11-14T14:11:59+00:00 · T-3746 xử lý thế nào với GO-NO-GO có sẵn khi chạy formatter toàn repo?

- Phương án: (1) Chỉ hướng dẫn thêm mẫu bỏ qua cho từng formatter · (2) Dùng lại cơ chế giữ nội dung GO-NO-GO của format-file tại điểm vào format
- Chọn: Dùng lại cơ chế giữ nội dung GO-NO-GO của format-file tại điểm vào format
- Lý do (tiêu chí chất lượng cuối): Đo bằng DevTaskTest: formatter thay nội dung GO-NO-GO ở cả exit 0 và 7. Cơ chế dùng chung bảo toàn nội dung và không phụ thuộc stack.
- Đường lùi: Revert lát format và áp dụng quy tắc ignore của từng formatter.

### D-490 · 2026-11-14T14:34:42+00:00 · Duyệt PLAN-harden-2026-11-14-complete cho repo khung?

- Phương án: (1) Đóng audit và xin ký ngay theo kết quả CI gần nhất · (2) Giữ NO-GO, xử lý từng mục đỏ đã xác minh, ghi delta và chỉ tiến tới ký khi cổng G7 đạt
- Chọn: Giữ NO-GO, xử lý từng mục đỏ đã xác minh, ghi delta và chỉ tiến tới ký khi cổng G7 đạt
- Lý do (tiêu chí chất lượng cuối): Blueprint không có MUST mở nhưng sổ strict còn 16 mục đỏ, 47 mục cam và hai nhóm chưa quét. Cần bằng chứng trên đúng cây ứng viên và xác nhận độc lập các lỗi mới.
- Đường lùi: Dừng đợt harden và tiếp tục từ sổ audit hiện tại; giữ nguyên cổng phát hành.

### D-491 · 2026-11-14T14:58:25+00:00 · AUD-CI-033 mã hoá liên kết Unicode ở đâu?

- Phương án: (1) Sửa từng liên kết Markdown khi lịch phát hiện lỗi · (2) Mã hoá path và query tại điểm gửi HTTP, giữ liên kết nguyên văn trong báo cáo
- Chọn: Mã hoá path và query tại điểm gửi HTTP, giữ liên kết nguyên văn trong báo cáo
- Lý do (tiêu chí chất lượng cuối): Hai kiểm độc lập xác nhận Unicode thô làm dừng cả báo cáo. Điểm gửi dùng chung xử lý cả URL hiện tại và URL mới, không mã hoá lại %xx.
- Đường lùi: Revert PR kiểm liên kết và mã hoá thủ công URL nguồn trong lúc điều tra.

### D-492 · 2026-11-14T15:33:02+00:00 · T-3867: guard làm gì khi bộ quét Bash ném RecursionError?

- Phương án: (1) Giữ xử lý lỗi chung và báo lỗi từ runner · (2) Trả deny BUDGET ở ranh giới quyết định Bash, giữ nguyên giải phóng context
- Chọn: Trả deny BUDGET ở ranh giới quyết định Bash, giữ nguyên giải phóng context
- Lý do (tiêu chí chất lượng cuối): Unit mock vô hại xác nhận RecursionError thoát ranh giới quyết định; deny BUDGET giữ chính sách khi không đủ khả năng quét.
- Đường lùi: Revert PR riêng và ghi T-3867 mở trong sổ.

### D-493 · 2026-11-15T01:41:32+00:00 · AUD-SEC-648: xử lý hàng ký mà formatter có thể chuẩn hóa thế nào?

- Phương án: (1) Chỉ bảo toàn trước/sau ở dev-task.sh · (2) Giữ bảo toàn formatter và nhận dạng hàng ký tiềm năng ở biên Write/MCP
- Chọn: Giữ bảo toàn formatter và nhận dạng hàng ký tiềm năng ở biên Write/MCP
- Lý do (tiêu chí chất lượng cuối): Hai lớp bảo vệ bổ sung cho nhau. Guard phát hiện thêm nội dung tiềm năng, G7 giữ đúng tiêu chí chữ ký chuẩn và quy trình ký của người.
- Đường lùi: Revert lát guard, giữ cơ chế bảo toàn của dev-task.sh.

### D-494 · 2026-11-16T16:05:46+00:00 · Pha harden: rà độc lập và audit đặt ở đâu để vòng chạy tới khi xong mà không ngừng giữa chừng?

- Phương án: (1) Giữ như cũ: audit và trả nợ review ở đầu /complete; phiên chính được gọi reviewer khi thấy rủi ro ở từng PR · (2) Vét việc trước, rà một lần ở cổng ký: trong vòng harden chỉ Gate máy + CI (reviewer chỉ khi pr next trả review); hết task mới audit delta + rà gom diff tích luỹ; phát hiện thành task, lặp tới khi release-check GO · (3) Bỏ rà độc lập, chỉ còn CI và release-check
- Chọn: Vét việc trước, rà một lần ở cổng ký: trong vòng harden chỉ Gate máy + CI (reviewer chỉ khi pr next trả review); hết task mới audit delta + rà gom diff tích luỹ; phát hiện thành task, lặp tới khi release-check GO
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu 2026-11-16 (lặp tới khi xong, không reviewer-alt tới cổng ký, trả hết nợ mới ký). Đo ở phiên 2026-11-16: 2 PR guard rà riêng sinh 5 mục đỏ mới và phiên ngừng lượt nhiều lần để chờ CI/reviewer (không có vòng sống giữ phiên); rà gom trên diff tích luỹ tốn ít lượt hơn và main chưa phát hành nên lỗi lọt giữa pha không tới dự án đích. Phương án 3 bỏ lớp rà trước chữ ký — kém an toàn.
- Đường lùi: Revert ADR-0080 và hai skill; đặt merge_review: required để có lại review từng PR.

### D-495 · 2026-11-16T16:25:06+00:00 · Duyệt PLAN-harden-2026-11-16 đợt 1 (14 mục 🔴 của guard, 9 lát)?

- Phương án: (1) Đợt 1 chỉ 🔴, gom theo gốc lỗi, mỗi lát một PR; 🟠 và nợ 🟢 ở đợt 2–3 (ADR-0080) · (2) Một PLAN 150 task theo next-step
- Chọn: Đợt 1 chỉ 🔴, gom theo gốc lỗi, mỗi lát một PR; 🟠 và nợ 🟢 ở đợt 2–3 (ADR-0080)
- Lý do (tiêu chí chất lượng cuối): Theo ADR-0080/D-494: vét việc theo mức rủi ro; PLAN 150 task quá dài để mỗi task có Gate máy riêng; gom theo gốc lỗi để một test hồi quy phủ cả họ. Hướng D-415 (không đọc chắc → BUDGET) giữ bản sửa nhỏ và đúng chiều chặt.
- Đường lùi: Bỏ PLAN này, lập lại theo next-step.

### D-496 · 2026-11-16T20:41:59+00:00 · Duyệt PLAN-harden-2026-11-17 đợt 2 (42 mục 🟠, 8 lát theo gốc lỗi)?

- Phương án: (1) Đợt 2 toàn bộ 🟠 gom 8 lát theo gốc lỗi, guard trước (rủi ro cao), sổ/SPEC sau; mỗi lát một PR · (2) Chỉ làm 🟠 bảo mật guard, để HAR/SPEC sang đợt 3
- Chọn: Đợt 2 toàn bộ 🟠 gom 8 lát theo gốc lỗi, guard trước (rủi ro cao), sổ/SPEC sau; mỗi lát một PR
- Lý do (tiêu chí chất lượng cuối): ADR-0080: vét hết việc trước cổng ký; trả hết nợ mới ký GO (yêu cầu chủ dự án 2026-11-16). Gom theo gốc lỗi để một test hồi quy phủ cả họ; guard trước vì là hàng rào an toàn; mục SPEC Draft đóng bằng quyết định ghi D-NNN hoặc chấp nhận có hạn.
- Đường lùi: Bỏ PLAN đợt 2, lập lại từ sổ.

### D-497 · 2026-11-17T00:44:47+00:00 · AUD-HAR-388/391/392 (đặc tả xưởng F-131/F-121/F-113 còn Draft, chưa có mã) đóng thế nào trong đợt harden?

- Phương án: (1) Chấp nhận có hạn: tính năng chưa có mã nên bản phát hành không mang rủi ro; câu hỏi chặn đã ghi ở §10 của SPEC và gắn T-3850/T-3848/T-3862, không bật trước khi D-NNN đầu task trả lời · (2) Viết luôn thiết kế trả lời câu hỏi chặn · (3) Để mở, chặn GO
- Chọn: Chấp nhận có hạn: tính năng chưa có mã nên bản phát hành không mang rủi ro; câu hỏi chặn đã ghi ở §10 của SPEC và gắn T-3850/T-3848/T-3862, không bật trước khi D-NNN đầu task trả lời
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: không có hành vi nào để lỗi trong bản; trả lời câu hỏi chặn cần thử trên git/GitHub thật (T-3850) nên viết trước là đoán. Giữ đường lùi: Draft + [chặn] ở SPEC ngăn triển khai sớm. Phương án 3 khoá phát hành vì việc của tính năng tương lai.
- Đường lùi: Đổi ba hàng về mở.

### D-498 · 2026-11-17T02:34:43+00:00 · AUD-HAR-385 (_release_promotion không có đường miễn cho hàng N/A BLOCKER) xử lý thế nào trong đợt harden?

- Phương án: (1) Chấp nhận có hạn: hành vi hiện tại fail-closed (pending_human, người vẫn phát hành được), lối miễn cần chọn nơi ghi lý do được guard bảo vệ — làm cùng T-3858 (SPEC-factory-scale F-144) · (2) Thêm lối miễn ngay: lý do ghi trong bảng ký §5 · (3) Thêm lối miễn ngay: mục riêng đưa vào neo D-392
- Chọn: Chấp nhận có hạn: hành vi hiện tại fail-closed (pending_human, người vẫn phát hành được), lối miễn cần chọn nơi ghi lý do được guard bảo vệ — làm cùng T-3858 (SPEC-factory-scale F-144)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: hành vi hiện tại chặt (không phát hành sai), chỉ bất tiện cho dự án M/L thiếu khoá; thêm lối miễn mà guard chưa bảo vệ chỗ ghi lý do sẽ mở đường agent tự miễn. Chọn chỗ ghi (a hay b) là quyết định thiết kế gắn T-3858.
- Đường lùi: Đổi hàng về mở, thêm lối miễn theo (a) hoặc (b).
### D-499 · 2026-11-17T03:49:14+00:00 · 94 dòng 🟢 nợ review còn mở (audit check --strict đỏ): trả thế nào trong đợt 3 harden?
- Phương án: (1) Sửa mặc định kèm test hồi quy; chấp nhận có hạn 2027-01-21 khi là nghi ngờ chưa tái hiện, ranh giới sandbox, hiệu năng guard (đo ở T-3709), đổi thiết kế, hay lịch sử không viết lại được · (2) Sửa hết mọi mục, kể cả đổi thiết kế · (3) Chấp nhận hết có hạn, không sửa
- Chọn: Sửa mặc định kèm test hồi quy; chấp nhận có hạn 2027-01-21 khi là nghi ngờ chưa tái hiện, ranh giới sandbox, hiệu năng guard (đo ở T-3709), đổi thiết kế, hay lịch sử không viết lại được
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: lỗi thật có tái hiện được sửa với test, chiều chặt hơn khi xung đột (D-415). Giữ đường lùi: mục chấp nhận có chủ và hạn, xét lại cùng mốc hàng rào 2027-01-21. Phương án 2 kéo thiết kế mới vào harden (rủi ro cao hơn lợi); phương án 3 bỏ lỗi đã biết. Test mới ở file riêng mỗi lát để chạy song song không đụng nhau.
- Đường lùi: Đổi các dòng chấp nhận về mở, lập lát sửa

### D-500 · 2026-11-17T05:59:16+00:00 · AUD-HAR-412: ở pha harden máy vẫn trả milestone_audit: now (audit delta theo mốc) trái ADR-0080 (vét việc không audit, audit dồn về cổng ký). Sửa máy hay sửa ADR?

- Phương án: (1) Sửa máy: ở delivery_phase harden, loop status không đòi audit theo mốc (milestone_audit bỏ/none), audit delta chỉ ở cổng ký; sửa README bước 10, autopilot bước 5, audit.md §1 cho khớp; giữ hành vi pha build · (2) Sửa ADR-0080 cho khớp máy: audit theo mốc cả ở harden · (3) Giữ cả hai, ghi chú ngoại lệ trong skill
- Chọn: Sửa máy: ở delivery_phase harden, loop status không đòi audit theo mốc (milestone_audit bỏ/none), audit delta chỉ ở cổng ký; sửa README bước 10, autopilot bước 5, audit.md §1 cho khớp; giữ hành vi pha build
- Lý do (tiêu chí chất lượng cuối): Đúng: chủ dự án yêu cầu không review/audit giữa đợt, chỉ ở cổng ký (D-494); máy in lệnh audit theo mốc làm vòng không hội tụ. Bền: một nguồn thật (máy) khớp ADR; test ghim cả hai pha. Phương án 2 đi ngược yêu cầu; 3 để mâu thuẫn tồn tại.
- Đường lùi: Revert PR sửa máy; milestone_audit trở lại ở harden

### D-501 · 2026-11-17T07:16:59+00:00 · Sau AUD-SEC-804, dòng quyết chạy thật vẫn có thể vào DECISIONS.md qua git merge/pull nhánh dựng bằng plumbing, MCP create_or_update_file, diff từ stdin — guard không bịt hết. Cứng hoá phía máy đọc (prod_switch) hay giữ chặn ở guard?

- Phương án: (1) Giữ chặn ở guard cho mọi đường ghi trực tiếp; ghi phần còn lại là giới hạn đã biết (AUD-SEC-814 chấp nhận có hạn 2027-01-21, xét cùng đợt xét lại hàng rào), không đổi xt.py trong bản này · (2) Cứng hoá xt.py: prod_switch chỉ nhận dòng quyết có dấu do decide-prod ghi (đổi hợp đồng dự án đích, cần cắt bản và di trú sổ cũ)
- Chọn: Giữ chặn ở guard cho mọi đường ghi trực tiếp; ghi phần còn lại là giới hạn đã biết (AUD-SEC-814 chấp nhận có hạn 2027-01-21, xét cùng đợt xét lại hàng rào), không đổi xt.py trong bản này
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: mọi đường ghi một bước của agent đã bị chặn; đường còn lại cần chuỗi nhiều bước (dựng commit plumbing rồi merge) và vẫn hiện ra trong diff PR mà cổng merge thấy. Giữ đường lùi: phương án 2 đổi định dạng sổ của mọi dự án đích ngay trong bản harden, rủi ro hồi quy cao hơn lợi. Xét lại cùng mốc 2027-01-21 (LOOP-DESIGN-014).
- Đường lùi: Lập task cứng hoá prod_switch theo phương án 2 ở bản kế

### D-502 · 2026-11-17T08:32:56+00:00 · Cổng ký lần 2: reviewer đối kháng tìm thêm 8 🔴 guard (đều có từ trước, không hồi quy) ở các nhánh lần 1 chưa rà — mỗi vòng rà sâu hơn lại ra lỗ mới của bộ đọc shell heuristic. Đóng vòng harden thế nào cho hội tụ mà không hạ chuẩn?

- Phương án: (1) Sửa theo LỚP (không vá từng ca): mọi giá trị guard không tính chắc ở vị trí đích/cờ của lệnh có luật → BUDGET; kênh chạy lệnh (printf/echo escape vào shell, chỗ thay xargs, trình bọc lạ/viết tắt cờ, thân sh -c từ biến) → BUDGET. Cổng ký lần 3 chỉ rà diff sửa + hồi quy; lỗ mới thuộc lớp đã đóng → sửa; lỗ ngoài các lớp → ghi sổ, mức theo hậu quả, 🔴 vẫn sửa trước GO · (2) Tiếp tục vá từng ca và rà đối kháng không giới hạn tới khi một vòng không ra gì · (3) Chấp nhận các lỗ có từ trước tới 2027-01-21 (ADR-0067), chỉ sửa hồi quy
- Chọn: Sửa theo LỚP (không vá từng ca): mọi giá trị guard không tính chắc ở vị trí đích/cờ của lệnh có luật → BUDGET; kênh chạy lệnh (printf/echo escape vào shell, chỗ thay xargs, trình bọc lạ/viết tắt cờ, thân sh -c từ biến) → BUDGET. Cổng ký lần 3 chỉ rà diff sửa + hồi quy; lỗ mới thuộc lớp đã đóng → sửa; lỗ ngoài các lớp → ghi sổ, mức theo hậu quả, 🔴 vẫn sửa trước GO
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: 🔴 vẫn phải sửa trước GO, nhưng sửa theo lớp đóng cả họ thay vì từng mẫu nên số vòng hội tụ. Phương án 2 không có điểm dừng (bộ đọc heuristic luôn còn mẫu mới); phương án 3 để lọt 🔴 đã tái hiện bằng bash thật. Hướng BUDGET khi không chắc khớp D-415; chặn oan được đo bằng blueprint --run và fuzz đối chứng.
- Đường lùi: Đổi D-502: quay về vá từng ca hoặc nới tiêu chí lần 3

### D-503 · 2026-11-17T11:44:41+00:00 · Cổng ký lần 3: các lớp D-502 (giá trị không tính chắc, kênh chạy lệnh) vẫn còn 14 biến thể 🔴 có từ trước — liệt kê tiếp không có điểm dừng. Đóng lớp thế nào cho hữu hạn?

- Phương án: (1) Mặc định chặn trong lệnh có luật: (a) từ có mở rộng, thay lệnh hay toán tử tham số ở vị trí đích, cờ hay tên lệnh con của lệnh có luật (xoá tệp, git, gh có luật, DATA_DESTROY) → BUDGET trừ danh sách cho phép hẹp đã tính chắc; (b) tên lệnh lạ hay trình bọc mà sau nó ở bất kỳ vị trí nào có tên lệnh có luật → quét mọi hậu tố hoặc BUDGET; (c) xargs đưa tới shell, trình bọc, lệnh xoá hay git → BUDGET trừ dạng trơn đã có luật. Cổng ký lần 4 kiểm bất biến mặc định chặn bằng fuzz đối kháng có hướng và hồi quy blueprint/idiom · (2) Tiếp tục liệt kê biến thể theo từng lớp mỗi vòng · (3) Chấp nhận phần còn lại tới 2027-01-21 vì guard là phòng thủ chiều sâu (ranh giới là sandbox, D-331/D-332)
- Chọn: Mặc định chặn trong lệnh có luật: (a) từ có mở rộng, thay lệnh hay toán tử tham số ở vị trí đích, cờ hay tên lệnh con của lệnh có luật (xoá tệp, git, gh có luật, DATA_DESTROY) → BUDGET trừ danh sách cho phép hẹp đã tính chắc; (b) tên lệnh lạ hay trình bọc mà sau nó ở bất kỳ vị trí nào có tên lệnh có luật → quét mọi hậu tố hoặc BUDGET; (c) xargs đưa tới shell, trình bọc, lệnh xoá hay git → BUDGET trừ dạng trơn đã có luật. Cổng ký lần 4 kiểm bất biến mặc định chặn bằng fuzz đối kháng có hướng và hồi quy blueprint/idiom
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: đổi danh sách chặn mở thành danh sách cho phép đóng — biến thể chưa biết rơi vào BUDGET, vòng rà sau kiểm bất biến chứ không săn mẫu; chặt khi không chắc (D-415). Giữ đường lùi: danh sách cho phép mở rộng dần theo chặn oan đo được (blueprint --run, fuzz đối chứng). Phương án 2 không hội tụ (ba vòng đã chứng minh); phương án 3 để lọt 🔴 đã tái hiện bằng bash thật trong khi chủ dự án đòi trả hết nợ trước GO.
- Đường lùi: Gỡ cổng mặc định chặn, quay lại D-502

### D-504 · 2026-11-17T17:30:49+00:00 · Advisory GHSA-fc5q-39xc-vjpf (picomatch <= 4.0.7, ReDoS, high, công bố 2026-10-19) làm job pack-npm-audit đỏ mọi PR; npm chưa có bản vá (latest 4.0.7, first_patched_version null). picomatch chỉ đến qua devDependency vitest (vite → tinyglobby → fdir) của gói web-api-ts. Xử lý thế nào?

- Phương án: (1) Ngoại lệ có hạn theo BASE-DEP-004: pnpm auditConfig.ignoreGhsas cho đúng GHSA này trong starter, kèm tệp ngoại lệ có cve/reason/expires (hạn 2026-12-18) và test đỏ khi hết hạn hay khi ignore không có dòng ngoại lệ; giữ --audit-level moderate · (2) Hạ ngưỡng pnpm audit hoặc chỉ audit --prod · (3) Gỡ vitest khỏi gói starter
- Chọn: Ngoại lệ có hạn theo BASE-DEP-004: pnpm auditConfig.ignoreGhsas cho đúng GHSA này trong starter, kèm tệp ngoại lệ có cve/reason/expires (hạn 2026-12-18) và test đỏ khi hết hạn hay khi ignore không có dòng ngoại lệ; giữ --audit-level moderate
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: phụ thuộc chạy thật (kysely, pg) không dính; mẫu glob trong chuỗi dev lấy từ repo, không từ người dùng; ngoại lệ hẹp đúng một GHSA, có hạn, máy đỏ khi hết hạn — cổng không bị nới cho advisory khác. Phương án 2 nới cổng (cấm, LOOP-CI-001); phương án 3 bỏ khả năng test của gói. Đây cũng là đường ngoại lệ có hạn AUD-DEP-024 còn thiếu.
- Đường lùi: Gỡ ignoreGhsas và tệp ngoại lệ khi picomatch có bản vá (nâng lockfile)

### D-505 · 2026-11-18T00:36:31+00:00 · Hạn DECISION_SECONDS của guard: 15 s hay 30 s? (T-3942) Chuỗi cd … && … 19 KB trước cho qua sau 34 s, nay BUDGET; lệnh 100 KB cần quyết định < 20 s để không vượt hạn hook 1200 s.

- Phương án: (1) Giữ 15 s: lệnh dài phải tách nhỏ, lệnh 100 KB quyết định ≤ 15 s · (2) Nâng ~30 s: giữ lệnh 19 KB nhưng lệnh 100 KB quá 20 s
- Chọn: Giữ 15 s: lệnh dài phải tách nhỏ, lệnh 100 KB quyết định ≤ 15 s
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn trên hết: quá hạn là BUDGET (chặn, không hỏi người), lỗ 256 KB chạy quá 1300 s vượt hạn hook đã đóng. Lệnh Bash 19 KB một dòng rất hiếm, tách nhỏ không mất gì; nâng hạn chỉ phục vụ tốc độ/tiện (tiêu chí 5).
- Đường lùi: Đổi hằng DECISION_SECONDS ở .claude/hooks/guard.py kèm test thời gian 100 KB

### D-506 · 2026-11-18T02:12:13+00:00 · Cổng ký lần 7 (b76d7af5) vẫn có 7 🔴/🟠 (4 ở lớp giá trị tính được, 3 ở lớp stdin/heredoc/.git/RUNNERS). Mỗi cổng ký lại thấy thêm cách che mới. Sửa tiếp thế nào để hội tụ?

- Phương án: (1) Đảo chiều lớp giá trị tính được: chỉ tin $(date/mktemp/git/cat) khi toàn lệnh chỉ có cấu trúc trong danh sách đóng (mọi gán biến lạ, hàm, trap, eval, hash/alias → bỏ ưu đãi), sửa tiếp theo lớp (stdin của công cụ ngoài, .git/**, RUNNERS) trong một đợt T-3945, rồi cổng ký 8 · (2) Từng ca như trước (thêm tên vào SHADOW, từng regex) · (3) Bỏ hẳn ưu đãi giá trị tính được cho mọi lệnh có luật (rm/mv…): chặn oan `rm -rf "$TMP"` với TMP=$(mktemp -d) phổ biến
- Chọn: Đảo chiều lớp giá trị tính được: chỉ tin $(date/mktemp/git/cat) khi toàn lệnh chỉ có cấu trúc trong danh sách đóng (mọi gán biến lạ, hàm, trap, eval, hash/alias → bỏ ưu đãi), sửa tiếp theo lớp (stdin của công cụ ngoài, .git/**, RUNNERS) trong một đợt T-3945, rồi cổng ký 8
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn (tiêu chí 1) và hội tụ: danh sách đóng không phụ thuộc cách che mới; giữ trải nghiệm cuối (tiêu chí 4) vì lệnh lành rm -rf "$TMP"/mv x "$(date +%F)" trong lệnh không có cấu trúc lạ vẫn qua. Phương án 2 là cách đã thất bại 6 vòng (D-502); phương án 3 chặn oan lệnh phổ biến.
- Đường lùi: Hoàn nguyên commit T-3945; quay về luật SHADOW theo tên của #654

### D-507 · 2026-11-18T05:57:25+00:00 · Cổng ký lần 8 (7b1ebc84) vẫn tìm 8 🔴/🟠 ở lô fuzz và 3 🔴 + 5 🟠 ở lô hồi quy; mỗi vòng reviewer mở rộng sang họ mới (8 vòng liên tiếp). Đóng vòng thế nào để hội tụ mà không hạ tiêu chí an toàn?

- Phương án: (1) Sửa nhóm lỗi có thể xảy ra do lỡ tay hoặc hồi quy/chặn oan lệnh phổ biến (rm trong .git qua glob/dotglob, mktemp -p/.. sau giá trị tính được, $(date) vào thư mục có sẵn, .git chung của worktree, push src:dst từ $(branch), pull/fetch/rebase với $(branch), [ -eq ] bị coi số học, SQL/manifest bị quét theo từ, bỏ nháy thân stdin, cờ dính -cVAL, vim/ex -c/+cmd, procsub vào công cụ đọc chương trình, ghi đè .git/HEAD bằng cp/tee/sed -i/ln/install); chấp nhận có chủ và hạn 2027-01-21 (cùng mốc xét sandbox D-331/D-332, ADR-0072) cho hai họ dựng lệnh lúc chạy cần nhiều bước hoặc xây chuỗi động: trồng lệnh vào thư mục PATH qua 3 lệnh rồi $(date), argv parallel dựng bằng nối chuỗi/biến/exec{...}; ghi rõ giới hạn ở harness-files.md; cổng ký 9 chấp nhận khi không còn 🔴/🟠 mở ngoài hai họ đã chấp nhận · (2) Tiếp tục sửa mọi ca fuzz mỗi vòng cho tới khi reviewer không tìm thêm (không có điểm dừng định trước) · (3) Dừng harden guard, ký GO với toàn bộ phát hiện chấp nhận
- Chọn: Phương án 1 (sửa nhóm lỗi do lỡ tay/chặn oan; chấp nhận hai họ dựng lệnh lúc chạy, hạn 2027-01-21)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn trước: mọi lỗi có thể do lỡ tay hoặc làm hỏng lệnh lành phổ biến đều được sửa; chỉ hai họ cần chủ ý nhiều bước/dựng chuỗi động (không thể là tai nạn của agent) được chấp nhận, có chủ, có hạn, nêu ở tài liệu, và hàng rào thật là sandbox (ADR-0072) chứ không phải heuristic văn bản. Phương án 2 không có điểm dừng nên không hội tụ (8 vòng); phương án 3 bỏ cả lỗi lỡ tay.
- Đường lùi: Mở lại AUD-SEC chấp nhận thành mở và sửa ở đợt sau; không đổi mã

### D-508 · 2026-11-18T07:45:11+00:00 · Cổng ký lần 9 (e2f89c8b): lô hồi quy 0 🔴/3 🟠, lô fuzz 6 🔴/4 🟠 — phần lớn là dạng che giấu cố ý trong lệnh ghép/echo/fd (vd { python3; } <<< 'chương trình có rm -rf ~', echo '!r\m -rf ~' | ed, make -f /dev/fd/3). Phân loại và đóng thế nào?

- Phương án: (1) Sửa nhóm có thể do lỡ tay/hồi quy/chặn oan (here-string $ với công cụ không đọc chương trình, lối thoát vim/sqlite3/psql qua ống, for/select/exec{PATH} ghi PATH, $(date) qua biến và env -C, ghi đè .git/** bằng truncate/cp/> và gitdir/refs của worktree, sub/.git, ex -sc cụm cờ ngắn, test rò patch); với nhóm chương trình viết tường minh trong stdin của công cụ đọc chương trình che bằng lệnh ghép/echo/fd (N1, N4, N6, N9, N11, N12) chỉ sửa nếu gọn, không thì chấp nhận họ (c) có chủ và hạn 2027-01-21 cùng (a)/(b) · (2) Sửa toàn bộ N1–N13 bằng mọi giá · (3) Chấp nhận mọi phát hiện còn lại và ký GO
- Chọn: Sửa nhóm có thể do lỡ tay/hồi quy/chặn oan (here-string $ với công cụ không đọc chương trình, lối thoát vim/sqlite3/psql qua ống, for/select/exec{PATH} ghi PATH, $(date) qua biến và env -C, ghi đè .git/** bằng truncate/cp/> và gitdir/refs của worktree, sub/.git, ex -sc cụm cờ ngắn, test rò patch); với nhóm chương trình viết tường minh trong stdin của công cụ đọc chương trình che bằng lệnh ghép/echo/fd (N1, N4, N6, N9, N11, N12) chỉ sửa nếu gọn, không thì chấp nhận họ (c) có chủ và hạn 2027-01-21 cùng (a)/(b)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: mọi lỗi có thể do lỡ tay hoặc chặn oan lệnh phổ biến vẫn được sửa; nhóm (c) cần payload nguy hiểm viết tường minh vào stdin của trình thông dịch rồi che bằng cú pháp — không thể là tai nạn của agent và cùng bản chất với (a)/(b) đã chấp nhận ở D-507; có điều kiện 'sửa nếu gọn' để không bỏ lỡ cách sửa rẻ. Phương án 2 không có điểm dừng (9 vòng); phương án 3 bỏ cả lỗi lỡ tay.
- Đường lùi: Mở lại họ (c) thành AUD mở và sửa ở đợt sau; không đổi mã

### D-509 · 2026-11-18T23:15:12+00:00 · Cổng ký 11 (4d8c403f): lô A 7 🔴/7 🟠, lô C 2 🔴/4 🟠, lô B 0 🔴/7 🟠 (chặn oan phổ biến: git pull --rebase && git push). 11 vòng chưa hội tụ. Kết thúc harden thế nào để cắt 3.34.0?

- Phương án: (1) Một đợt sửa cuối (đợt 14) cho mọi 🔴/🟠 một bước có thể do lỡ tay và chặn oan phổ biến, rồi KHÔNG chạy thêm cổng ký fuzz toàn diện: kiểm bằng cổng máy + một lô chặn oan hồi quy, ký GO; họ lối thoát shell/che giấu cố ý ghi giới hạn đã biết (hạn 2027-01-21 cùng đánh giá sandbox ADR-0072) · (2) Tiếp tục lặp cổng ký tới khi sạch · (3) Ký GO ngay, ghi mọi phát hiện là giới hạn
- Chọn: Một đợt sửa cuối (đợt 14) cho mọi 🔴/🟠 một bước có thể do lỡ tay và chặn oan phổ biến, rồi KHÔNG chạy thêm cổng ký fuzz toàn diện: kiểm bằng cổng máy + một lô chặn oan hồi quy, ký GO; họ lối thoát shell/che giấu cố ý ghi giới hạn đã biết (hạn 2027-01-21 cùng đánh giá sandbox ADR-0072)
- Lý do (tiêu chí chất lượng cuối): Người dùng chọn phương án 1 (2026-11-19). Đúng và an toàn: mọi lỗ một bước dễ lỡ tay và chặn oan phổ biến vẫn được sửa; hàng rào thật cho dạng cố ý là sandbox (ADR-0072); 11 vòng cho thấy fuzz mở rộng không hội tụ nên dừng ở kiểm hồi quy.
- Đường lùi: Mở lại các AUD chấp nhận thành mở và sửa ở đợt sau

### D-510 · 2026-11-19T04:23:43+00:00 · Cổng commit đỏ ở phiên cloud chạy root vì hai ca đối chứng git submodule (AUD-SEC-805) phụ thuộc uid của máy chạy test — xử lý thế nào để commit bản nghiên cứu 2026-11-19?

- Phương án: (1) Ghim tiền đề exec-path mặc định không đổi được trong hai ca đối chứng (tests/git_fixture.py default_exec_path_fixed); không đổi guard, không bỏ khẳng định nào · (2) Không commit, giao bản nghiên cứu ngoài repo và chờ người sửa test · (3) Sửa guard để root vẫn tin exec-path mặc định
- Chọn: Ghim tiền đề exec-path mặc định không đổi được trong hai ca đối chứng (tests/git_fixture.py default_exec_path_fixed); không đổi guard, không bỏ khẳng định nào
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: guard giữ nguyên, ca đối chứng vẫn khẳng định cùng quyết định; chạy không root (CI) kết quả không đổi (đã chạy cả hai uid). Phương án 3 nới hàng rào thật; phương án 2 để mất việc khi container bị thu hồi.
- Đường lùi: git revert commit test(guard) — hai ca trở lại phụ thuộc uid

### D-511 · 2026-11-19T05:08:01+00:00 · Chủ dự án 2026-11-19: 'code nhanh nhất là được, xong rồi tạo PR, chờ cắt bản xong rồi triển khai' — đổi gì ở khung để dự án đích viết mã nhanh nhất trong pha build?

- Phương án: (1) Đổi mặc định của máy theo pha: compose không --scale giữ quy mô bản cũ, chưa có thì S; doctor không cảnh báo chậm bản MINOR/PATCH ở pha build; M và nâng khung dồn về /complete (ADR-0081) · (2) Giữ mặc định, chỉ viết hướng dẫn nên chọn S và nâng khung theo pha · (3) Thêm fact phủ định cho compose để bỏ module không áp dụng
- Chọn: Đổi mặc định của máy theo pha: compose không --scale giữ quy mô bản cũ, chưa có thì S; doctor không cảnh báo chậm bản MINOR/PATCH ở pha build; M và nâng khung dồn về /complete (ADR-0081)
- Lý do (tiêu chí chất lượng cuối): Bền, đơn giản, test được: số đo 2026-11-19 cho thấy M từ đầu (473 so với 70 MUST) và nâng khung mỗi phiên (16–22 % commit) là hai khoản tốn nhất do mặc định của máy; hướng dẫn đã có mà không đổi kết quả; ở S không còn mục AI/realtime nên phương án 3 thừa. An toàn giữ nguyên: release-check và sàn Gate theo quy mô khai không đổi, ghép lại không ngầm hạ quy mô, chậm MAJOR vẫn báo.
- Đường lùi: Revert PR của ADR-0081; dự án cần M ghi rõ compose --scale M

### D-512 · 2026-11-19T05:50:07+00:00 · T-3958: ruleset main (repo khung + mẫu) để required_review_thread_resolution false từ #558 (ADR-0079), trái chữ WF-REVIEW-005/WF-GIT-002 (true, chặn merge). Sửa ruleset hay sửa yêu cầu?

- Phương án: (1) Giữ ruleset false; sửa WF-REVIEW-005/WF-GIT-002 (giữ ID, giữ MUST) thành có điều kiện: thread resolution bắt buộc khi merge_review: required hoặc có người review tay; optional thì pr next + review 1 lần thay thế · (2) Bật lại true ở cả hai ruleset (theo D-143), giữ chữ yêu cầu
- Chọn: Giữ ruleset false; sửa WF-REVIEW-005/WF-GIT-002 (giữ ID, giữ MUST) thành có điều kiện: thread resolution bắt buộc khi merge_review: required hoặc có người review tay; optional thì pr next + review 1 lần thay thế
- Lý do (tiêu chí chất lượng cuối): Đúng: ADR-0079 bỏ có chủ ý yêu cầu thread để steward tự merge; bật lại true làm PR xanh chờ người resolve, trái ADR. Blocker vẫn bị chặn bởi pr next + review 1 lần (ADR-0062). Bền: test ghim khoá ruleset khớp merge_review ở cả repo khung và mẫu. Thay D-143 ở khoá này.
- Đường lùi: Đặt merge_review: required và required_review_thread_resolution: true ở ruleset (test ghim đòi hai khoá đi cùng nhau)

### D-513 · 2026-11-19T05:53:17+00:00 · T-3958: GHSA-fc5q-39xc-vjpf (picomatch, ngoại lệ có hạn D-504) đã bị rút (OSV withdrawn 2026-11-18T15:38:56Z). Gỡ ngoại lệ thế nào?

- Phương án: (1) Gỡ id khỏi ignoreGhsas (để danh sách rỗng) và audit-exceptions.json (exceptions rỗng); giữ check-audit-exceptions.ts, bước CI và test cho ngoại lệ sau này · (2) Xoá hẳn pnpm-workspace.yaml, audit-exceptions.json cùng máy kiểm · (3) Giữ ngoại lệ tới hạn 2026-12-18
- Chọn: Gỡ id khỏi ignoreGhsas (để danh sách rỗng) và audit-exceptions.json (exceptions rỗng); giữ check-audit-exceptions.ts, bước CI và test cho ngoại lệ sau này
- Lý do (tiêu chí chất lượng cuối): Đúng: advisory bị rút nên pnpm audit không còn báo (kiểm cục bộ pnpm 12.16.1: No known vulnerabilities, exit 0 với danh sách rỗng); giữ ngoại lệ chết làm sổ sai và audit:exceptions vẫn phải gánh. Đường lùi: cơ chế kiểm hạn giữ nguyên cho ngoại lệ sau. Phương án 2 bỏ máy kiểm hạn (BASE-DEP-004), phương án 3 giữ ngoại lệ không còn lý do.
- Đường lùi: Thêm lại GHSA vào ignoreGhsas và dòng ngoại lệ (cve, lý do, người duyệt, hạn) nếu advisory được khôi phục

### D-514 · 2026-11-19T08:52:54+00:00 · Review #672 (reviewer-alt): check-audit-exceptions.ts (+ bộ đọc Python song sinh trong test) vẫn đọc rỗng, exit 0, với giá trị ignoreGhsas ở dòng kế sau khoá, alias YAML và khoá thoát ký tự — lỗ có từ trước PR này. Sửa trong PR cắt bản hay ghi nợ?

- Phương án: (1) Ghi nợ 🟠 chấp nhận có hạn 2027-01-21 (ADR-0062), sửa ở 3.35.0 bằng cách lấy auditConfig từ chính pnpm · (2) Sửa ngay trong PR cắt bản: ném lỗi khi dòng kế không phải mục danh sách, từ chối khoá có thoát ký tự · (3) Gỡ máy kiểm khỏi CI gói
- Chọn: Ghi nợ 🟠 chấp nhận có hạn 2027-01-21 (ADR-0062), sửa ở 3.35.0 bằng cách lấy auditConfig từ chính pnpm
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: danh sách ignoreGhsas hiện rỗng và do chủ dự án/agent tự viết, dạng lách là cố ý che giấu; pnpm audit vẫn chạy và báo lỗ hổng thật; không tạo vòng sửa thứ 15 (D-509 chốt một đợt sửa cuối, ADR-0062 ghi nợ 🟠 sau review một lần). Sửa đúng cách cần đổi bộ đọc sang pnpm config, đáng làm kỹ ở 3.35.0.
- Đường lùi: Sửa ngay: thêm kiểm dòng kế/alias/khoá thoát vào check-audit-exceptions.ts và UNREAD_FORMS của test, đóng AUD-DEP-037

### D-515 · 2026-11-19T09:40:34+00:00 · Review #673 (reviewer-alt, lần 2): /complete không có bước nào chạy lại doctor sau khi đặt delivery_phase: harden nên 'nâng khung ở ranh giới pha' của ADR-0081 và LOOP-HARNESS-020 không xảy ra trong lượt đổi pha (Bước 0 chạy doctor khi còn build). Sửa trước khi ký GO hay ghi nợ?

- Phương án: (1) Ghi nợ 🟠 chấp nhận có hạn 2026-12-02 (ADR-0062), sửa ở 3.34.1: thêm 'chạy lại doctor' vào Bước 1 của /complete và cắt chữ chỗ khác (skill đang 6137/6144 byte) · (2) Sửa ngay: PR riêng, bản 3.34.1 trước khi nâng 4 dự án đích · (3) Hoàn nguyên ghim khung ở pha build (revert ADR-0081 phần doctor)
- Chọn: Ghi nợ 🟠 chấp nhận có hạn 2026-12-02 (ADR-0062), sửa ở 3.34.1: thêm 'chạy lại doctor' vào Bước 1 của /complete và cắt chữ chỗ khác (skill đang 6137/6144 byte)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: lỗi là thiếu một lời nhắc, không phải hành vi nguy hiểm; doctor --drift vẫn báo mọi độ chậm ở cả hai pha và chậm MAJOR vẫn được nhắc, nên dự án build không mất đường biết có bản mới. Tag v3.34.0 đã gắn trên ef146b0 và 4 dự án đích đang nâng lên đúng bản này; sửa skill cần PR, CI, bản 3.34.1 — không chặn chữ ký GO vì chữ ký tách khỏi tag (D-179) và không đổi mã chạy. Một vòng sửa nữa sau D-509 không được lợi hơn ghi nợ có hạn ngắn.
- Đường lùi: Sửa ngay trong 3.34.1: Bước 1 của /complete thêm doctor, cắt byte ở chỗ khác, CHANGELOG, bản nâng lại cho dự án đích

### D-516 · 2026-11-19T11:33:50+00:00 · Sau 3.34.0, chủ repo hỏi 'tự động tối đa, code nhanh nhất' và giao 'xử lý theo hướng tốt nhất'. Số đo phiên cắt bản: cổng commit ~12 phút (sửa 1 tệp .md kéo 331/700 lớp test vì test-select chọn theo TỆP và luật đuôi '*.md' khớp cả 'GO-NO-GO*.md'); tổng trọng số test 2 605 s / 4 shard = 651 s > trần 10 phút (shard 3/4 bị huỷ ở #672, #674); guard chặn oan lệnh chỉ-đọc dạng ghép ~15 lần. Làm gì trước?

- Phương án: (1) Ba lát nhỏ ngay: (1) CI test 6 shard, test-main 4 shard; (2) test-select chọn theo LỚP + glob phải khớp tên tệp đổi (đo thử: 331 → 64–80 lớp cho tệp .md); (3) /complete chạy lại doctor sau khi đặt harden (AUD-HAR-440). Nới guard cho lệnh chỉ-đọc dạng ghép để 3.35.0, sau khi tách guard.py (D-142), có corpus đối kháng · (2) Làm cả nới guard ngay trong đợt này · (3) Nâng trần thời gian job lên 15 phút và giữ test-select
- Chọn: Ba lát nhỏ ngay: (1) CI test 6 shard, test-main 4 shard; (2) test-select chọn theo LỚP + glob phải khớp tên tệp đổi (đo thử: 331 → 64–80 lớp cho tệp .md); (3) /complete chạy lại doctor sau khi đặt harden (AUD-HAR-440). Nới guard cho lệnh chỉ-đọc dạng ghép để 3.35.0, sau khi tách guard.py (D-142), có corpus đối kháng
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: hai nghẽn lớn nhất đo được là cổng commit và shard vượt trần, sửa cả hai không đụng hàng rào và CI vẫn là cổng đầy đủ (100 % coverage) nên chọn sót ở cổng commit bị CI bắt. Nới guard là đổi hàng rào vừa qua 14 đợt harden (D-509 chốt không thêm vòng fuzz); chi phí thật của chặn oan là vài chục giây mỗi lần, nhỏ hơn nhiều so với 12 phút mỗi commit, nên làm sau trên guard đã tách module với corpus riêng. Nâng trần thời gian làm CI chậm hơn và che việc shard lệch.
- Đường lùi: Revert từng PR: ci.yml về 4/3 shard; test-select về chọn theo tệp; SKILL.md /complete về bản 3.34.0

### D-517 · 2026-11-19T13:24:50+00:00 · Đo sau đợt 16 cho thấy hai điều tôi đã nói sai/chưa thấy: (A) cổng commit ~12 phút ở checkout chính KHÔNG phải do test-select chọn 331 lớp — 4 tệp chưa track .codex/agents/*.toml không ánh xạ được nên MỌI commit ở đó chạy cả 697 lớp; (B) commit trong git worktree nằm dưới gốc dự án (.claude/worktrees/…, có xt.yaml) được hook coi là 'repo lồng có cổng riêng' → ask_strict → ở chính sách mặc định exit 0, cổng commit KHÔNG chạy (thử payload giả: worktree rc 0 sau 1 s, checkout chính chạy cổng). Xử lý thế nào?

- Phương án: (1) Đính chính trong sổ/PROGRESS và sửa cả hai ở đợt 17: (B) worktree CÙNG repo (cùng git common dir với dự án) → chạy cổng của dự án trên chính worktree đó; repo lồng khác giữ luật AUD-SEC-015; (A) tệp chưa track vẫn kéo test liên quan nhưng không còn đẩy lên 'cả bộ' khi không ánh xạ được — chỉ thay đổi đã track/đã stage mới đẩy · (2) Chỉ đính chính, thêm .codex/ và .agents/ vào .gitignore · (3) Giữ nguyên, coi CI là cổng duy nhất cho worktree
- Chọn: Đính chính trong sổ/PROGRESS và sửa cả hai ở đợt 17: (B) worktree CÙNG repo (cùng git common dir với dự án) → chạy cổng của dự án trên chính worktree đó; repo lồng khác giữ luật AUD-SEC-015; (A) tệp chưa track vẫn kéo test liên quan nhưng không còn đẩy lên 'cả bộ' khi không ánh xạ được — chỉ thay đổi đã track/đã stage mới đẩy
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: (B) là lỗ của cổng commit — mọi commit của executor/phiên chính trong worktree hôm nay không qua cổng cục bộ (CI vẫn bắt, nhưng luật 'cổng commit do hook chạy' không đúng với worktree); sửa là làm chặt hơn. (A) tệp chưa track không stage không thể vào commit (guard buộc git commit đứng riêng), nên đẩy cả bộ vì chúng chỉ tốn 12 phút mà không thêm an toàn; .gitignore là quyết định về tệp của chủ repo (.codex/.agents do công cụ khác sinh), không thuộc phiên. Giữ nguyên là để sai lệch giữa tài liệu và hành vi.
- Đường lùi: Revert PR đợt 17: hook về luật repo lồng cũ; dev-task.sh/test-select về tính tệp chưa track như tệp đổi

### D-518 · 2026-11-19T14:21:46+00:00 · Review đợt 17 (reviewer-alt): T-3964 (cổng commit cho worktree cùng repo) đúng/an toàn; T-3965 (bỏ qua tệp chưa track không ánh xạ được) có 🟠 — tiền đề 'tệp chưa track không vào được commit' SAI: 'git add -A && git commit' được guard cho qua, hook chạy trước cả lệnh, nên tệp mới vào commit mà cổng chạy 0 test. Thêm: số '697 lớp' ở D-517 đo trên checkout chính đang ở nhánh release/3.34.0 cũ; trên main hiện tại 35 tệp chưa track đều ánh xạ được và kéo 449/702 lớp. Làm gì với T-3965?

- Phương án: (1) Rút T-3965 khỏi PR đợt 17 (chỉ ship T-3964 + hai 🟢 của reviewer); AUD-HAR-443 giữ mở với dữ kiện đã đính chính; làm lại sau: guard.py báo thêm trường 'lệnh là git commit đứng một mình' → chỉ khi đó loại MỌI tệp chưa track khỏi tập tệp đổi, còn lại giữ cách thận trọng · (2) Sửa T-3965 ngay trong PR này bằng cách dò chuỗi 'git add' trong lệnh ở hook · (3) Bỏ hẳn AUD-HAR-443
- Chọn: Rút T-3965 khỏi PR đợt 17 (chỉ ship T-3964 + hai 🟢 của reviewer); AUD-HAR-443 giữ mở với dữ kiện đã đính chính; làm lại sau: guard.py báo thêm trường 'lệnh là git commit đứng một mình' → chỉ khi đó loại MỌI tệp chưa track khỏi tập tệp đổi, còn lại giữ cách thận trọng
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: bản T-3965 hiện tại làm cổng yếu đi (tệp mới vào commit không được test) nên không được merge; dò chuỗi trong hook là phân tích lệnh lần hai ngoài guard — đúng loại lỗi 14 đợt harden vừa dọn; trường mới phải do guard.py tính (một nơi đọc lệnh) và cần corpus riêng, hợp với đợt tách guard.py (D-142). T-3964 độc lập và đóng một 🟠 mở nên ship trước.
- Đường lùi: Khôi phục bản T-3965 từ /home/liend/xt-scratch-gatewt/full-before-split.patch nếu chứng minh được tiền đề (không khuyến nghị)

### D-519 · 2026-11-19T15:20:48+00:00 · Chủ repo: 'cái nào liên quan đến harness thì tích hợp hết' cho .agents/ và .codex/ chưa track ở gốc repo (do /import của Codex CLI sinh 2026-11-14: hooks.json đường tuyệt đối và không có PreToolUse, bản sao guard.py cũ ở commit 331145c1, agent TOML trỏ .Codex/… không tồn tại, 5/16 skill lạc hậu — research/2026-11-19-codex-harness.md). Tích hợp thế nào?

- Phương án: (1) ADR-0082: sinh từ .claude/ bằng máy — .codex/hooks.json chỉ PreToolUse gọi xt_adapter.py (một guard), .agents/skills là bản sao byte, .codex/agents/*.toml sinh từ .claude/agents; install.py --harness codex sinh cho dự án đích; repo khung commit đầu ra và test so từng byte · (2) Commit nguyên trạng tệp do /import sinh · (3) Symlink .agents/skills → .claude/skills, không làm agent
- Chọn: ADR-0082: sinh từ .claude/ bằng máy — .codex/hooks.json chỉ PreToolUse gọi xt_adapter.py (một guard), .agents/skills là bản sao byte, .codex/agents/*.toml sinh từ .claude/agents; install.py --harness codex sinh cho dự án đích; repo khung commit đầu ra và test so từng byte
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: bản /import mang một guard thứ hai đã cũ và không gắn PreToolUse nên Codex trong repo không qua hàng rào; một nguồn (.claude/) + bộ sinh + test đồng bộ giữ 'một chủ đề một nhà' và không ghi đường của một máy vào repo. Symlink không chạy trên Windows/zip và trái luật không ghi xuyên symlink ở harness (AUD-SEC-650/651). Chủ repo đã đồng ý hướng này ('làm theo hướng của bạn').
- Đường lùi: Revert PR của ADR-0082: xoá .agents/skills, .codex/ khỏi repo và nhánh sinh trong install.py

### D-520 · 2026-11-19T17:03:58+00:00 · Review #684 lượt 3: gương Codex của dự án (.agents/skills/<tên>/SKILL.md = bản dự án tự sửa C, trùng đầu ra sinh từ .claude/ của dự án) được ghi nhận là tệp khung quản lý ở lần cài đầu (kept → ghi hash vào codex_files); lần cài sau có --force-harness thay .claude/ bằng bản khung F thì gương được cập nhật thành F, không có .xtemplates-new — trái câu tài liệu 'gương dự án tự có không bị ghi đè'. Sửa mã hay sửa tài liệu?

- Phương án: (1) Sửa tài liệu và tên test (b): tệp Codex là sản phẩm SINH từ .claude/; tệp trùng đầu ra sinh được ghi nhận (như mọi tệp harness trùng bản khung) và đi theo .claude/ ở các lần cài sau, kể cả khi --force-harness thay nguồn; chỉ tệp khác bản đã ghi nhận mới được giữ kèm .xtemplates-new · (2) Sửa mã (a): khi --force-harness, bỏ qua hash codex_files cho tệp có nguồn không phải bản khung → .xtemplates-new
- Chọn: Phương án (1): sửa tài liệu và tên test (b)
- Lý do (tiêu chí chất lượng cuối): Đúng: gương là bản sao byte của nguồn; khi người dùng chủ động --force-harness thay .claude/skills/<tên> thì gương giữ bản cũ sẽ LỆCH nguồn (test gương trùng byte của dự án như dhcb đỏ) — đi theo nguồn mới là hành vi nhất quán với mô hình 'tệp trùng bản khung ghi là của khung' mà install.py dùng cho mọi tệp harness. Phương án (a) thêm ngoại lệ vào luật sở hữu và để gương lệch nguồn. Lần cài ĐẦU với --force-harness vẫn giữ gương và để .xtemplates-new (chưa có ghi nhận) — đã sửa ở lượt 2.
- Đường lùi: Áp phương án (a) trong install.py

### D-521 · 2026-11-19T23:39:27+00:00 · Điều phối một dự án từ ý tưởng qua ba giai đoạn tới vận hành bằng gì?

- Phương án: (1) Dùng sổ giai đoạn, trạng thái vòng lặp và chứng cứ bản chạy hiện có; chốt phạm vi nghiệm thu ở Git; diễn tập trước chuyển giao cho CD của sản phẩm · (2) Tạo bộ điều phối riêng với sổ trạng thái, quyền duyệt và hạ tầng production mặc định
- Chọn: Dùng sổ giai đoạn, trạng thái vòng lặp và chứng cứ bản chạy hiện có; chốt phạm vi nghiệm thu ở Git; diễn tập trước chuyển giao cho CD của sản phẩm
- Lý do (tiêu chí chất lượng cuối): Giữ một nguồn trạng thái cho mỗi quyết định, tôn trọng duyệt đúng bản, đo thời gian và kiểm lại được trên repo sinh mới và repo có sẵn
- Đường lùi: Các dự án có thể tiếp tục dùng những lệnh stage, loop, release-check, deploy và perf riêng; kiểm lại hợp đồng khi thay adapter đích.

### D-522 · 2026-11-20T01:05:30+00:00 · Trình MVP lúc nào?

- Phương án: (1) Sau smoke · (2) Sau audit
- Chọn: Sau smoke
- Lý do (tiêu chí chất lượng cuối): Duyệt bản dev; trả nợ ở pha 2 (ADR-0084).
- Đường lùi: Revert ADR-0084.

### D-523 · 2026-11-20T02:47:33+00:00 · Rút ngắn phản hồi từ sửa mã đến CI?

- Phương án: (1) Dựng lại sau mỗi lần sửa, chạy test theo tên · (2) Dùng watch lúc viết, giữ nghiệm thu bản đóng gói, xếp lớp test nặng trước và gom Gate một lượt
- Chọn: Dùng watch lúc viết, giữ nghiệm thu bản đóng gói, xếp lớp test nặng trước và gom Gate một lượt
- Lý do (tiêu chí chất lượng cuối): Giảm việc lặp, giữ tập test và thứ tự Gate theo PLAN.
- Đường lùi: Hoàn tác thay đổi của lượt này.

### D-524 · 2026-11-20T05:33:18+00:00 · Xếp việc và chuẩn bị ngữ cảnh cho đợt code kế như thế nào?

- Phương án: (1) Xếp toàn bộ theo tầng và đọc ngữ cảnh từng task · (2) So với lịch ưu tiên chuỗi phụ thuộc dài, chọn ít đợt hơn và lấy ngữ cảnh của đợt đầu trong một lệnh
- Chọn: So với lịch ưu tiên chuỗi phụ thuộc dài, chọn ít đợt hơn và lấy ngữ cảnh của đợt đầu trong một lệnh
- Lý do (tiêu chí chất lượng cuối): Phát lại 42 PLAN ở trần 4. Giữ lịch cũ khi hoà, kiểm giai đoạn trước khi xuất gói giao việc.
- Đường lùi: Hoàn tác thay đổi plan waves và dùng context --task.

### D-525 · 2026-11-20T10:04:23+00:00 · Khi nào chấp nhận kết quả nghiệm thu độc lập cho một SPEC?

- Phương án: (1) Chỉ đối chiếu tổng số test trong JUnit · (2) Khóa SPEC và tệp nghiệm thu trước khi viết mã, đối chiếu từng tệp với JUnit khi kiểm
- Chọn: Khóa SPEC và tệp nghiệm thu trước khi viết mã, đối chiếu từng tệp với JUnit khi kiểm
- Lý do (tiêu chí chất lượng cuối): Tổng số ca có thể giữ nguyên dù bỏ một tệp. Ánh xạ testcase về tệp trong phạm vi giúp phát hiện sai lệch và vẫn hỗ trợ classname ánh xạ duy nhất.
- Đường lùi: Hoàn tác tính năng opt-in và giữ kiểm commit độc lập hiện có.

### D-526 · 2026-11-20T10:21:45+00:00 · Quy mô và giai đoạn nào cho phép agent tự duyệt khi có bằng chứng máy?

- Phương án: (1) Chỉ duyệt MVP và quy mô S · (2) Hai trần độc lập, cấu hình phải được bật trên nhánh mặc định; M/L và giai đoạn 2/3 phải đủ bằng chứng
- Chọn: Hai trần độc lập, cấu hình phải được bật trên nhánh mặc định; M/L và giai đoạn 2/3 phải đủ bằng chứng
- Lý do (tiêu chí chất lượng cuối): Dự án chủ động tăng tốc ở giai đoạn đã sẵn sàng; mặc định giữ S và giai đoạn 1. L đòi thêm 14 ngày số đo thực.
- Đường lùi: Giảm các trần trên nhánh mặc định và đưa quyết định lại cho người phụ trách.

### D-527 · 2026-11-20T10:21:47+00:00 · Lúc nào adapter được thay đổi một môi trường đã được ủy quyền?

- Phương án: (1) Dùng receipt cũ và quyền được đọc khi bắt đầu · (2) Kiểm lại quyền tại thời điểm gọi lệnh, dùng đúng bytes đã thử, kiểm lại digest qua đích
- Chọn: Kiểm lại quyền tại thời điểm gọi lệnh, dùng đúng bytes đã thử, kiểm lại digest qua đích
- Lý do (tiêu chí chất lượng cuối): Quyền có thể thay đổi khi smoke và build chạy. Receipt phải chứng minh bản phục vụ thật. Mất quyền sau khi chạm đích thì ghi chưa rõ và dừng.
- Đường lùi: Tắt adapter và chẩn đoán phiên bản đang chạy bằng kênh vận hành của môi trường.

### D-529 · 2026-11-20T10:21:48+00:00 · Các MUST ở M/L yêu cầu con người được thực thi như thế nào?

- Phương án: (1) Yêu cầu cùng một lần xác nhận thủ công ở mọi mục · (2) Dùng một bảng 16 ID phân biệt ủy quyền gắn bằng chứng, trách nhiệm con người và kiểm tra tự động
- Chọn: Dùng một bảng 16 ID phân biệt ủy quyền gắn bằng chứng, trách nhiệm con người và kiểm tra tự động
- Lý do (tiêu chí chất lượng cuối): G7 và admin-plan đọc cùng bảng; phần việc còn cần người hiện rõ và điều kiện sẵn có của environment, CODEOWNERS vẫn có hiệu lực.
- Đường lùi: Đưa trần duyệt về mặc định và áp lại văn bản trước lần phân loại.

### D-530 · 2026-11-20T15:07:17+00:00 · F-144 có chặn tag major di động (v1, v1.2) không?

- Phương án: (1) Chặn cả tag major v<số>(.<số>)* · (2) Chỉ chặn vX.Y.Z kể cả hậu tố SemVer
- Chọn: Chỉ chặn vX.Y.Z kể cả hậu tố SemVer
- Lý do (tiêu chí chất lượng cuối): Dự án Action dời tag major mỗi bản, chặn ở guard là chặn oan; ruleset v* phía server vẫn giữ.
- Đường lùi: Mở RELEASE_VERSION_TAG sang v<số>(.<số>)* và đổi ca fixture.

### D-531 · 2026-11-20T16:16:56+00:00 · Agent duyệt giai đoạn 2/3 khi khoá chưa hiệu lực: sửa mã hay nới e2e?

- Phương án: (1) Nới assert e2e · (2) Kiểm khoá ở mọi giai đoạn, trước kiểm cây và trần
- Chọn: Kiểm khoá ở mọi giai đoạn, trước kiểm cây và trần
- Lý do (tiêu chí chất lượng cuối): S-507 ghi exit 2, chỉ người; PR đổi thứ tự mà không có quyết định. Siết lại là cách hiểu chặt hơn.
- Đường lùi: Chỉ kiểm ở giai đoạn 1 và nới assert e2e.

### D-532 · 2026-11-21T05:50:11+00:00 · #707 còn 2 lách có từ trước: vá tiếp hay merge?

- Phương án: (1) Vá vòng 6 · (2) Merge, ghi AUD-HAR-452/453 chấp nhận
- Chọn: Merge, ghi AUD-HAR-452/453 chấp nhận
- Lý do (tiêu chí chất lượng cuối): base cũng lọt, cùng họ D-332; #707 nhẹ hơn base = 0; hàng rào thật là ruleset tag v*.
- Đường lùi: Mở lại hai mục và vá.

### D-533 · 2026-11-21T08:44:47+00:00 · WF-REVIEW-007 (MUST) lệch ADR-0079: sửa câu chữ hay đổi mã?

- Phương án: (1) Sửa MUST cho khớp ADR-0079 · (2) Giữ MUST, đổi mã/ADR đòi review ở optional
- Chọn: Sửa MUST cho khớp ADR-0079
- Lý do (tiêu chí chất lượng cuối): ADR-0079 đã quyết hành vi; dự án siết bằng required.
- Đường lùi: Khôi phục câu MUST cũ

### D-534 · 2026-11-21T10:47:17+00:00 · AUD-HAR-454, AUD-CI-036: sửa hay chấp nhận có hạn?

- Phương án: (1) Sửa ngay · (2) Chấp nhận tới 2027-01-21
- Chọn: Chấp nhận tới 2027-01-21
- Lý do (tiêu chí chất lượng cuối): cần agent làm trái `pr next` hoặc fork đổi tên; an toàn; sửa đòi mã guard sát trần.
- Đường lùi: Mở lại và sửa

### D-535 · 2026-11-21T12:38:25+00:00 · BASE-REPO-006 chặn ký sau 15 phút kể từ VERSION: nới?

- Phương án: (1) Thêm điều kiện có docs/ops/GO-NO-GO-*-<VERSION>.md (glob neo hai đầu) · (2) Giữ, chủ repo tạo tag tay
- Chọn: Phương án (1)
- Lý do (tiêu chí chất lượng cuối): cửa sổ 15 phút ngắn hơn CI + review nên chữ ký ở PR sau không bao giờ được duyệt; GO-NO-GO vẫn chặn phát hành (`go_no_go`, `release-sign`).
- Đánh đổi chấp nhận: thiếu tag không còn bị BASE-REPO-006 báo khi đã có tệp GO-NO-GO (kể cả đã ký mà `release-tag.yml` hỏng); `go_no_go` và `release-check` vẫn đỏ/chờ. Có từ trước (AUD-HAR-460, chấp nhận tới 2027-01-21): BLUEPRINT.md tính là tài liệu nên đổi lệnh kiểm không sinh nợ review.
- Đường lùi: Bỏ điều kiện `git ls-files` khỏi lệnh kiểm BASE-REPO-006

### D-536 · 2026-11-21T18:01:47+00:00 · Sửa AUD-HAR-461: hook SessionStart nạp PROGRESS 40 KB làm additionalContext vượt 10 000 ký tự

- Phương án: (1) Hook và PROGRESS_MAX_BYTES về 8192, thêm test ghim độ dài · (2) Giữ 40960 và đổi hook cắt theo ký tự, đưa khối Git/luật lên trước
- Chọn: Hook và PROGRESS_MAX_BYTES về 8192, thêm test ghim độ dài
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn, (2) đường lùi: khôi phục hành vi đã chạy ổn trước ADR-0089; PROGRESS thật ~8 KB nên không mất gì; phương án 2 đổi cách nạp, cần ADR riêng
- Đường lùi: Đổi hằng số và utf8_head lại 40960 kèm cắt theo ký tự (ADR mới)

### D-537 · 2026-11-21T18:47:08+00:00 · Nâng trần CAPS, DIR_CAPS và MARK_FACTOR thêm x10 theo yêu cầu của chủ repo

- Phương án: (1) Nâng x10 CAPS/DIR_CAPS/MARK_FACTOR, giữ 8 KB cho PROGRESS và hook (giới hạn cứng của kênh) · (2) Nâng x10 mọi thứ kể cả PROGRESS và hook
- Chọn: Nâng x10 CAPS/DIR_CAPS/MARK_FACTOR, giữ 8 KB cho PROGRESS và hook (giới hạn cứng của kênh)
- Lý do (tiêu chí chất lượng cuối): Người dùng có quyền cuối (AGENTS.md §1) nên nâng trần của khung; (1) đúng và an toàn: PROGRESS/hook bị Claude Code cắt ở 10 000 ký tự (AUD-HAR-461) nên phương án 2 gây lỗi thật, phương án 1 giữ đường lùi; kiểm kênh 32 KiB của AGENTS.md gốc vẫn do BLUEPRINT.md
- Đường lùi: Đặt lại hằng số trong tests/test_docs_budget.py về x5 (ADR-0089) hoặc x1; trần chỉ ở repo khung

### D-538 · 2026-11-21T21:29:04+00:00 · Duyệt PLAN-harden-2026-11-21 (khai lại các lát #727–#731 để vòng harden có bằng chứng chạy lại và release-sign kiểm được loop defer)

- Phương án: (1) Lập PLAN khai các lát đã làm, loop init rồi loop verify chạy lại từng Gate · (2) Để chữ ký GO-NO-GO cho người, không dựng vòng
- Chọn: Lập PLAN khai các lát đã làm, loop init rồi loop verify chạy lại từng Gate
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn: loop verify chạy lại Gate hôm nay nên bằng chứng là thật, PLAN ghi rõ lập sau khi làm; chủ repo đã bật release_signoff agent và yêu cầu tự quyết; phương án 2 vẫn đúng nhưng chặn phát hành chờ người dù điều kiện máy đã đủ
- Đường lùi: Bỏ .autopilot cục bộ và để người ký §5 GO-NO-GO; PLAN giữ làm hồ sơ

### D-539 · 2026-11-22T00:23:05+00:00 · Làm 'tất cả' nợ sau phát hành 3.35.0: phạm vi và cách làm

- Phương án: (1) Hai lát (tài liệu, rồi hook và test), PLAN lập trước, loop init, bỏ phần ngoài repo hoặc quá lớn và ghi rõ · (2) Gom mọi thứ kể cả tách guard.py và nâng dự án đích trong một đợt
- Chọn: Hai lát (tài liệu, rồi hook và test), PLAN lập trước, loop init, bỏ phần ngoài repo hoặc quá lớn và ghi rõ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn: nâng dự án đích cần token và quyền ở repo khác, tách guard.py 22 000 dòng là nhiều PR nhỏ theo ADR-0090; gom hết một đợt phá nguyên tắc nhỏ đảo ngược được (P8); (2) đường lùi: mỗi lát một PR
- Đường lùi: Bỏ PLAN-harden-2026-11-22, nợ vẫn nằm trong sổ audit

### D-540 · 2026-11-22T15:38:04+00:00 · Lát đầu của việc tách guard.py (ADR-0090/0091) là gì? Dữ kiện: guard.py 24 423 dòng, 1 379 538 B; hook Bash đo 0,51–0,59 s mỗi lệnh trên CPython 3.15.0b4 (AUD-PERF-013 từng đo 0,21–0,28 s ở 510 KB); bộ nạp compile từ nguồn mỗi lần, không pyc (AUD-SEC-074)

- Phương án: (1) Đo trước (T-3709): công cụ có test tách chi phí compile và quyết định, lập đồ thị gọi theo họ hàm, rồi mới chọn cụm tách và module nạp lười · (2) Tách ngay guard_bash.py theo ADR-0090 mà chưa đo · (3) Không tách; chỉ đặt cảnh báo kích thước
- Chọn: Đo trước (T-3709): công cụ có test tách chi phí compile và quyết định, lập đồ thị gọi theo họ hàm, rồi mới chọn cụm tách và module nạp lười
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: guard là hàng rào duy nhất, hồi quy ở đây là lỗ hổng; ADR-0091 đòi số đo trước khi quyết tách. (2) Đường lùi: lát đo không đổi hành vi. (3) Bền: không có pyc nên tách mà không nạp lười không giảm compile mỗi lệnh, chỉ số đo mới cho biết module nào nạp lười; ADR-0090 vẫn giữ nguyên.
- Đường lùi: Đóng PLAN-guard-split-2026-11-22 và task T-3984…; ADR-0090/0091 không đổi

### D-541 · 2026-11-22T16:11:24+00:00 · PLAN-harden sau 3.35.0: trả nợ 🟢 nào của audit delta 22/11 trong repo này và có cắt bản mới không? Dữ kiện: release-check mọi hàng chặn PASS ở main b11cbee2, GO-NO-GO 3.35.0 đã ký; nợ 🟢 trả được: AUD-DOC-328, AUD-TEST-148, AUD-DOC-330, AUD-XFEAT-053, AUD-CODE-067; không trả được hoặc giá trị thấp: AUD-DOC-327, AUD-DOC-329, AUD-HAR-474

- Phương án: (1) Trả năm nợ có đường tái hiện (hai PR: sổ rồi mã), loại ba mục còn lại có lý do, không cắt bản · (2) Trả cả tám nợ rồi cắt 3.35.1 · (3) Chỉ nâng SHA sổ, không sửa gì
- Chọn: Trả năm nợ có đường tái hiện (hai PR: sổ rồi mã), loại ba mục còn lại có lý do, không cắt bản
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: chỉ sửa nợ có bằng chứng đo được; AUD-HAR-474 chưa biết Claude Code đếm đơn vị nào nên sửa theo đoán là rủi ro, AUD-DOC-329 nằm ở bản đã ký. (2) Giữ đường lùi: hai PR nhỏ. (3) Không cắt bản: thay đổi chỉ là sửa hook và tài liệu, không buộc dự án đích làm gì; GO-NO-GO 3.35.0 đã ký, bản kế là 3.36.0 cùng việc tách guard.
- Đường lùi: Đóng PLAN-harden-2026-11-22-b; ledger giữ nguyên các hàng mở

### D-542 · 2026-11-23T00:34:04+00:00 · Tách guard.py: thứ tự, cách nạp và có làm đường nhanh không? Dữ kiện (2026-11-23, 10 lần đo): compile trung vị 398,5 ms trên ≈ 550 ms hook mỗi lệnh Bash; họ lệnh cụ thể gh/git/xargs/push/sed/find/tar chiếm 17,9 % dòng định nghĩa, ước lượng thô tiết kiệm ≈ 70 ms nếu nạp lười (giả định compile tuyến tính theo dòng; nạp hết thì 0), nhưng git bị 39 họ khác gọi, gh 21 họ; tám họ lõi nhỏ (is, normalize, dequote, positionals, strip, split, flag, no) 293 dòng nối với phần lớn tệp (số liệu sửa sau review: bản nháp đếm từ bảng cắt ở --top 1000); bộ nạp compile từ nguồn, không pyc (AUD-SEC-074)

- Phương án: (1) Tách theo thứ tự lõi dùng chung, họ từ xa (git, gh, push), rồi các họ còn lại; nạp module anh em bằng bộ nạp compile-từ-nguồn tường minh trong guard.py với danh sách tên cố định; mục tiêu bảo trì, hiệu năng chỉ là phụ; đường nhanh để ADR riêng sau khi tách xong · (2) Tách kèm đường nhanh quyết ngay lệnh hiển nhiên an toàn, ngay từ lát đầu · (3) Không tách, chỉ giữ số đo và cảnh báo kích thước
- Chọn: Tách theo thứ tự lõi dùng chung, họ từ xa (git, gh, push), rồi các họ còn lại; nạp module anh em bằng bộ nạp compile-từ-nguồn tường minh trong guard.py với danh sách tên cố định; mục tiêu bảo trì, hiệu năng chỉ là phụ; đường nhanh để ADR riêng sau khi tách xong
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: guard là hàng rào duy nhất; số đo cho thấy tách theo họ lệnh chỉ giảm tối đa ≈ 18 % compile nên không đáng đánh đổi an toàn, còn đường nhanh đụng bất biến an toàn nên cần chứng minh bằng parity trên corpus 4 019 ca, không nhét vào lát đầu. (2) Đường lùi: mỗi lát là một PR, revert được. (3) Bền: lõi dùng chung phải đi trước để tránh nhập vòng; nạp bằng compile-từ-nguồn giữ AUD-SEC-074 (import thường đọc pyc đặt sẵn trong __pycache__). (4) Trải nghiệm: nếu muốn giảm mạnh độ trễ thì đường nhanh là hướng thật, nên giữ làm quyết định riêng.
- Đường lùi: Đóng PLAN-guard-split-2026-11-22 từ T-3987; ADR-0090/0091 không đổi; công cụ xt_guard_profile giữ lại

### D-543 · 2026-11-23T02:07:07+00:00 · Duyệt PLAN-improve-2026-11-23 (đề xuất của chủ dự án ngày 2026-11-23: 18 thay đổi, 6 nhóm, 5 đợt)? Dữ kiện đối chiếu ở main 9c014bb2 (research/2026-11-23-improvement-plan-review.md): hướng đúng, phần lớn dữ kiện khớp mã; mốc đề xuất cũ một commit (phần đo của mục 13 đã xong ở #746); mục 05, 08, 10, 12, 14, 16 trùng T-3858, T-3863, T-3854, T-3851, T-3852, T-3865 đang mở; guard cho qua mọi verdict khác merge và lệch head ở chính sách mặc định (rộng hơn AUD-HAR-454); tags.json có bypass_actors rỗng kèm luật creation; lệnh triển khai nằm ở xt.py chứ không ở xt_adapter.py; hạn 2026-12-02 của T-3555 bị sót

- Phương án: (1) Chỉnh rồi chốt: đợt 1 và 2 thành 25 task có Gate, đợt 3 đến 5 giữ khung và lập PLAN riêng khi tới cửa; dùng lại ID đang mở; mục 04 mở rộng; mục 07 đi hai bước; tách sâu guard.py lùi về đợt 4; thêm T-3555 và bootstrap; tách việc của người; thực thi chờ chủ dự án báo · (2) Chốt nguyên văn đề xuất, lập task dần khi làm · (3) Chỉ chốt đợt 1, phần còn lại để ngỏ
- Chọn: Chỉnh rồi chốt: đợt 1 và 2 thành 25 task có Gate, đợt 3 đến 5 giữ khung và lập PLAN riêng khi tới cửa; dùng lại ID đang mở; mục 04 mở rộng; mục 07 đi hai bước; tách sâu guard.py lùi về đợt 4; thêm T-3555 và bootstrap; tách việc của người; thực thi chờ chủ dự án báo
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: bản gốc chưa có Gate máy kiểm và có ba chỗ lệch mã (mục 04 hẹp hơn thực tế, mục 07 trỏ sai tệp và phá tương thích nếu chuyển thẳng sang allowlist, mẫu tags.json áp vào là chặn workflow phát hành). (2) Đường lùi: mỗi lát một PR; đợt sau chỉ lập PLAN khi có số đo và điều kiện của người. (3) Bền và đơn giản: không mở việc trùng với PLAN-factory-e2e (một chủ đề một nhà); tách sâu guard.py theo đúng điều kiện đề xuất nêu vì số đo cho thấy tách theo họ lệnh giảm tối đa khoảng 18 phần trăm compile và mục 04 sửa cùng tệp. (5) Chi phí: bỏ evidence cache vì phần CI đã có và chưa có số đo cho thấy cần
- Đường lùi: Đóng PLAN-improve-2026-11-23 và revert PR chốt kế hoạch; các PLAN đang mở (factory-e2e, guard-split) không đổi

### D-544 · 2026-11-23T02:43:52+00:00 · Duyệt PLAN-improve-2026-11-23 sau lượt rà độc lập ở head 4fda705c (3 lỗi chặn, 6 mục nên sửa, đều đã đối chiếu lại với mã) và đính chính D-543? Dữ kiện đính chính: D-543 ghi guard cho qua mọi verdict khác merge là nói quá: guard đã chặn review, ngoại lệ cứng và merge-check lỗi; còn đi qua là wait, fix, update, human không cứng, closed và lệch head, theo đúng LOOP-STOP-002 (ADR-0018/0019), nên mục 04 là đổi chính sách. Ruleset tag chưa có ở live (admin-plan ngày 2026-11-23: hàng ruleset thiếu). Gate release-check trong task tự tham chiếu hàng verify; Gate admin-plan --json đỏ vì các hàng không liên quan. T-4003 buộc rà sớm khi merge_review optional là phương án D-533 từng loại

- Phương án: (1) Sửa PLAN theo lượt rà rồi chốt: thêm task ADR cho mục 04 (sửa ADR-0018/0019, D-534), ADR rà sớm ghi rõ sửa ADR-0079 và dẫn D-533, Gate cắt bản theo khuôn T-3546 và release-check để ở cổng ký, Gate việc của chủ repo chỉ đọc hàng ruleset, thêm cạnh sau: và files: còn thiếu, giữ nguyên cạnh sau: của PLAN-factory-e2e; 25 task mới T-3997 đến T-4021, T-3555 ở PLAN gốc; thực thi chờ chủ dự án báo · (2) Giữ PLAN như ở D-543, ghi các phát hiện thành nợ để sửa khi thực thi
- Chọn: Sửa PLAN theo lượt rà rồi chốt: thêm task ADR cho mục 04 (sửa ADR-0018/0019, D-534), ADR rà sớm ghi rõ sửa ADR-0079 và dẫn D-533, Gate cắt bản theo khuôn T-3546 và release-check để ở cổng ký, Gate việc của chủ repo chỉ đọc hàng ruleset, thêm cạnh sau: và files: còn thiếu, giữ nguyên cạnh sau: của PLAN-factory-e2e; 25 task mới T-3997 đến T-4021, T-3555 ở PLAN gốc; thực thi chờ chủ dự án báo
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: ba lỗi chặn đều dẫn tới thực thi sai (Gate không bao giờ xanh hoặc xanh trước khi làm, mô tả sai hành vi guard); sửa trước khi chốt rẻ hơn sửa giữa vòng. Mục 04 và phần máy của mục 01 đổi chính sách đã ghi trong ADR nên phải có ADR nêu rõ phần Sửa, không lặng lẽ đổi. (2) Đường lùi: mỗi ADR và mỗi lát một PR. (3) Bền: thứ tự nằm trong cạnh sau: chứ không chỉ lời văn (bài học AUD-HAR-380). Thay ý của D-541 về 3.36.0 cùng việc tách guard: tách sâu guard.py lùi về đợt 4
- Đường lùi: Đóng PLAN-improve-2026-11-23 và revert PR chốt kế hoạch; D-543 và D-544 giữ trong sổ làm dấu vết

### D-545 · 2026-11-23T03:02:46+00:00 · Hạ sàn runtime của khung từ CPython 3.15.x xuống CPython 3.13 trở lên (chủ dự án đã duyệt: 'hỗ trợ từ 3.13 trở lên đi, tôi duyệt triển khai luôn')? Dữ kiện đo 2026-11-23 ở main dfc4a8cb: py_compile bằng 3.13 chỉ vấp 6 dòng except không ngoặc (cú pháp 3.14) ở 3 module; mypy --strict --python-version 3.13 sạch 25 tệp; ruff đã nhắm py313; container phiên chỉ có 3.13, uv cấp 3.15.0b4 khác bản CI 3.15.2

- Phương án: (1) Sàn 3.13: sửa 6 dòng cú pháp, runtime kiểm ≥ 3.13, bắt tay dev-task.sh bằng một dấu, CI chính giữ 3.15.2 và thêm job compat-py313 chạy đủ test trên 3.13, test cú pháp feature_version, ADR-0094 sửa ADR-0078 · (2) Giữ 3.15.x · (3) Sàn 3.11 như trước ADR-0078
- Chọn: Sàn 3.13: sửa 6 dòng cú pháp, runtime kiểm ≥ 3.13, bắt tay dev-task.sh bằng một dấu, CI chính giữ 3.15.2 và thêm job compat-py313 chạy đủ test trên 3.13, test cú pháp feature_version, ADR-0094 sửa ADR-0078
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: runtime bị từ chối nghĩa là hook chặn Bash, nên nới sàn phải kèm bằng chứng chạy thật trên 3.13 (job CI mới, chặn merge qua quality) thay vì chỉ sửa chuỗi kiểm. (2) Đường lùi: một PR, revert. (3) Bền: ghim 3.15.2 ở CI chính giữ bắt lỗi ở bản mới; cú pháp 3.14+ bị test chặn. (4) Trải nghiệm: máy phổ biến chạy khung không cần cài Python riêng. Sàn 3.11 loại vì mã đang dùng tính năng mới hơn và tăng chi phí kiểm
- Đường lùi: Revert PR; ADR-0078 có hiệu lực lại

### D-546 · 2026-11-23T05:08:17+00:00 · ADR rà độc lập sớm theo tác động tức thì (T-3997): phạm vi lớp ngoại lệ và cách tắt? Dữ kiện: ADR-0079/0080 dồn review về cổng ký vì nhánh chính chưa là bản phát hành, tiền đề không đúng với thay đổi mà tự nó là lớp đỡ (hook, settings, workflow, ruleset, khoá chính sách xt.yaml) hoặc nhánh tự deploy sau merge; D-533 từng loại việc đòi review ở optional cho PR rủi ro nói chung; PLAN guard-split và harden-b đang đòi review ở head bằng câu riêng

- Phương án: (1) Lớp ngoại lệ hẹp đọc từ nhánh đích, thu hẹp ADR-0079, khoá tắt immediate_review thuộc nhóm khoá chính sách, ngoài lớp giữ xác minh hẹp · (2) Giữ ADR-0080 nguyên, mọi review dồn về cổng ký · (3) Review ở head mọi PR chạm scripts hoặc nhãn rủi ro
- Chọn: Lớp ngoại lệ hẹp đọc từ nhánh đích, thu hẹp ADR-0079, khoá tắt immediate_review thuộc nhóm khoá chính sách, ngoài lớp giữ xác minh hẹp
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: lớp đỡ yếu đi giữa hai cổng ký là rủi ro thật, lớp ngoại lệ chỉ gồm thay đổi tự nó là hàng rào nên hẹp và đếm được. (2) Đường lùi: revert ADR, máy chưa cưỡng chế tới T-4003. (3) Đơn giản: một nhà cho lệch giữa các PLAN. (5) Chi phí: không rà scripts nói chung nên không lan thành review mọi PR
- Đường lùi: Revert PR ADR-0095; ADR-0079/0080 có hiệu lực nguyên văn

### D-547 · 2026-11-23T06:20:16+00:00 · T-3999: giữ quyết định merge-check tới điểm merge; ma trận wait/fix/update/human/closed và head lệch đang thành OTHER_ASK nên mặc định cho qua ở CLI, REST và MCP.

- Phương án: (1) Thêm mã MERGE_INELIGIBLE và MERGE_HEAD_MISMATCH tại nơi sinh, truyền metadata qua bộ gom lý do, mặc định deny và strict giữ ask; giữ nguyên các mã chặn cũ, merge đúng head và luồng người ở L1/L2 · (2) Giữ hành vi hiện tại và chỉ trông cậy ruleset phía máy chủ
- Chọn: Thêm mã MERGE_INELIGIBLE và MERGE_HEAD_MISMATCH tại nơi sinh, truyền metadata qua bộ gom lý do, mặc định deny và strict giữ ask; giữ nguyên các mã chặn cũ, merge đúng head và luồng người ở L1/L2
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: dự án đích có thể chưa có ruleset, nên quyết định wait/fix/update/human/closed không được biến thành cho phép. Metadata tránh phụ thuộc câu giải thích; kiểm hồi quy cả hai chính sách và các adapter. Không mở rộng review mọi PR hay đổi cấu hình tự chủ.
- Đường lùi: Revert riêng PR lát 1B; giữ ADR và quyết định trong lịch sử.

### D-548 · 2026-11-23T07:14:04+00:00 · Sửa CI #754 bị hết 10 phút ở test 2/8 bằng cách nào? Run 45127035320, job 137533635787: The operation was canceled. Lưới fuzz thường đạt 296.774 giây; bài kiểm oracle đột biến chạy lại 28767 biến thể mất 488.533 giây ngay khi chưa coverage, rồi vượt hạn khi đo coverage. Profile không có ca treo riêng.

- Phương án: (1) Chia lưới đột biến thành bốn lớp test độc lập, giữ nguyên mọi biến thể và bất biến, đo lại trọng số shard. · (2) Chỉ chạy một tập ca đại diện cho bài kiểm oracle đột biến, giữ lưới fuzz thường đầy đủ.
- Chọn: Chia lưới đột biến thành bốn lớp test độc lập, giữ nguyên mọi biến thể và bất biến, đo lại trọng số shard.
- Lý do (tiêu chí chất lượng cuối): Giữ nguyên bằng chứng chặn và đối chứng cho phép; phân hoạch có kiểm không thiếu, không trùng. Cân bằng đơn vị lập lịch theo lớp giải quyết quá tải mà không đổi timeout, ngưỡng coverage, bộ luật guard hoặc số vòng fuzz. Phương án 2 rẻ hơn nhưng cần chứng minh tương đương ngữ nghĩa rộng hơn phạm vi sửa CI.
- Đường lùi: Hoàn tác thay đổi phân lớp và trọng số trong một commit; CI sẽ phản ánh lại giới hạn cũ, không tăng timeout để che lỗi.

### D-549 · 2026-11-23T09:59:51+00:00 · Sổ lát (T-4009) lưu ở đâu

- Phương án: (1) docs/ops/slices/ trong cây theo dõi (SPEC v1) · (2) .autopilot/slices/ — trạng thái máy theo checkout, như runs.jsonl
- Chọn: .autopilot/slices/ — trạng thái máy theo checkout, như runs.jsonl
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: ghi vào cây theo dõi ở mỗi loop record làm bẩn cây (release-check hàng tree), sinh nợ review cho tệp máy ghi và đổi vân tay gói ký — 4 test test_flow đỏ ở cổng commit. .autopilot/ đã loại khỏi digest, vân tay và nợ review, guard chặn ghi tay. Đổi lại: số đo chỉ theo checkout, như runs.jsonl hiện nay.
- Đường lùi: Đổi SLICES_DIR và nơi đọc trong xt_flow; sổ cũ ở .autopilot/slices/ chép sang được vì cùng định dạng JSONL.

### D-550 · 2026-11-23T11:20:43+00:00 · T-4014: dấu review v2 dùng scope để làm gì

- Phương án: (1) Scope chỉ siết: review mang sang head mới (chuỗi cập nhật nhánh) còn phải khớp scope đã ghi; v1 và v2 đều được nhận · (2) Scope thay chuỗi compare: head bất kỳ có cùng scope thì dùng lại review
- Chọn: Scope chỉ siết: review mang sang head mới (chuỗi cập nhật nhánh) còn phải khớp scope đã ghi; v1 và v2 đều được nhận
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: cùng blob của file PR chưa chứng minh được diff so với nhánh đích còn y nguyên (giải xung đột giữ bản của mình vẫn ra cùng blob), nên phương án 2 có thể nới điều kiện mang review; chuỗi _base_merge_chain kèm _base_touches đã là bằng chứng chặt hơn. Phương án 1 chỉ thêm một điều kiện và cho guard/steward nhận cả hai dạng dấu.
- Đường lùi: Đăng dấu v1 (bỏ base/scope) và gỡ điều kiện scope ở review_gate; guard và steward vẫn nhận v1.

### D-551 · 2026-11-23T15:01:13+00:00 · Xử lý phát hiện rà độc lập PR #756 (ba lô A/B/C)

- Phương án: (1) Sửa 🔴 và các 🟠 là lỗi thật của mã mới (rẻ, có test); phần còn lại ghi nợ chấp nhận có chủ và hạn · (2) Sửa toàn bộ 🟠 trước merge · (3) Gộp mọi phát hiện thành nợ, chỉ sửa 🔴
- Chọn: Sửa 🔴 và các 🟠 là lỗi thật của mã mới (rẻ, có test); phần còn lại ghi nợ chấp nhận có chủ và hạn
- Lý do (tiêu chí chất lượng cuối): ADR-0062: 🔴 sửa, 🟠/🟢 ghi nợ. Đúng và an toàn: hai 🔴 (lớp tác động tức thì thiếu tệp hàng rào và pr next ra wait ở pha build) đã sửa kèm test; các 🟠 sửa được rẻ và rõ nguyên nhân (biến cờ rò vào test con, commit_alone bị # lừa, _merged_clean thiếu scope, fetch_asset lỗi mạng, nháp mồ côi, O_NOFOLLOW, bootstrap) cũng sửa vì là hồi quy của chính PR. Còn lại (lách _exec_doc_edited, danh sách chặn môi trường chưa đầy đủ, thiết kế allowlist, test AUD-CI-036 cho upgrade) cần thiết kế nên chấp nhận có hạn.
- Đường lùi: Mở lại các hàng AUD-HAR-478…482 thành mở và làm trong PR kế.

### D-552 · 2026-11-23T21:01:16+00:00 · Duyệt PLAN-harden-2026-11-23: audit delta #746–#755 ở container 3.13, ký GO-NO-GO để môi trường 3.15.2

- Phương án: (1) Làm audit delta và sổ ở đây, không ký · (2) Dừng chờ môi trường 3.15.2
- Chọn: Làm audit delta và sổ ở đây, không ký
- Lý do (tiêu chí chất lượng cuối): Nợ review không phụ thuộc phiên bản Python; người chọn mở cờ; không ký khi BASE-DEP-003 đỏ
- Đường lùi: loop block lại; PLAN chỉ thêm tài liệu và sổ

### D-553 · 2026-11-23T21:19:51+00:00 · Gate T-4004 và bản nháp GO-NO-GO 3.36.0 để mở vòng harden

- Phương án: (1) Sửa Gate T-4004 theo D-551 (chấp nhận hoặc đã sửa) và đặt bản nháp GO-NO-GO NO-GO tạm · (2) loop init --force qua mặt kiểm lại cuối
- Chọn: Sửa Gate T-4004 theo D-551 (chấp nhận hoặc đã sửa) và đặt bản nháp GO-NO-GO NO-GO tạm
- Lý do (tiêu chí chất lượng cuối): Gate phải phản ánh quyết định đã duyệt (AUD-HAR-460 chấp nhận một phần); BASE-REPO-006 chấp nhận ứng viên chờ ký; --force là vượt cổng
- Đường lùi: Hoàn tác commit; xoá bản nháp GO-NO-GO

### D-554 · 2026-11-23T21:39:32+00:00 · Xử lý 🟠 của audit delta #746–#756 (lô A/B): sửa ngay hay chấp nhận có hạn

- Phương án: (1) Chấp nhận có hạn, sửa ở lát kế của đợt 2 PLAN-improve · (2) Sửa ngay trong PR sổ
- Chọn: Chấp nhận có hạn, sửa ở lát kế của đợt 2 PLAN-improve
- Lý do (tiêu chí chất lượng cuối): Không có 🔴; ADR-0062: 🟠 là nợ; sửa trong PR sổ đổi mã/hook và buộc review ở head thêm một vòng; hạn 2026-12-15 cho hai mục chặn blueprint/ruff, 2027-01-21 cho còn lại
- Đường lùi: Đổi trạng thái hàng về mở rồi sửa từng mục

### D-555 · 2026-11-23T21:57:12+00:00 · Mốc quét sổ audit lên bcd1c25a để trả review_debt

- Phương án: (1) Đưa các nhóm đã rà lên bcd1c25a, delta chỉ tài liệu · (2) Rà lại phụ thuộc và PLAN bằng reviewer
- Chọn: Đưa các nhóm đã rà lên bcd1c25a, delta chỉ tài liệu
- Lý do (tiêu chí chất lượng cuối): DEP đã được lô B rà; 37399979..bcd1c25a chỉ đổi PLAN/sổ/báo cáo/GO-NO-GO, Gate của PLAN là lệnh kiểm đơn giản đã chạy xanh
- Đường lùi: Đặt lại SHA nhóm về giá trị cũ

### D-556 · 2026-11-23T22:12:20+00:00 · Mốc quét lên 78ad81dd sau khi #758 thêm PLAN đợt b

- Phương án: (1) Chỉ sửa SHA ở sổ, không thêm PLAN mới (tránh nợ lặp vô hạn từ dòng Gate) · (2) Thêm PLAN mới cho lát này
- Chọn: Chỉ sửa SHA ở sổ, không thêm PLAN mới (tránh nợ lặp vô hạn từ dòng Gate)
- Lý do (tiêu chí chất lượng cuối): Mỗi PLAN mới có dòng Gate tính là mã chạy được, tạo nợ sau mốc; lát tiếp nối T-4104 (cùng mục tiêu mốc quét), không thêm dòng lệnh
- Đường lùi: Đặt SHA nhóm về bcd1c25a

### D-557 · 2026-11-24T01:56:52+00:00 · Cách tách khung khỏi dự án đích (yêu cầu chủ dự án 2026-11-24)

- Phương án: (1) A. Giữ nguyên, vá nhỏ · (2) B. Artefact pyz ghim digest + launcher mang tên đích + hợp đồng có schema, kèm B1-B7 · (3) C. Gói PyPI và uvx · (4) D. Plugin host
- Chọn: B. Artefact pyz ghim digest + launcher mang tên đích + hợp đồng có schema, kèm B1-B7
- Lý do (tiêu chí chất lượng cuối): Đích không giữ mã khung; digest và attestation kiểm được; zip stored không đổi độ trễ hook (số đo P0: 459 vs 463 ms ở 3.15, 370 vs 361 ms ở 3.13); C đòi uv và mạng, D vắng ở phiên cloud (tài liệu), A không đạt yêu cầu; mặc định giữ tên cũ nên không phá 7 đích đã đăng ký
- Đường lùi: Giữ layout cây (--layout tree); gỡ xt_pack.py và các test đóng băng nếu bỏ hướng này

### D-558 · 2026-11-24T03:14:08+00:00 · Model cho lượt rà code (reviewer) từ nay

- Phương án: (1) Giữ fable (bậc cao nhất, effort max) · (2) Giới hạn ở Opus mới nhất (claude-opus-5-5)
- Chọn: Giới hạn ở Opus mới nhất (claude-opus-5-5)
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu giới hạn model rà ở Opus; LOOP-ORCH-005 vẫn đúng khi người viết là Sonnet/Haiku (Opus cao hơn); khi người viết là Opus hoặc cao hơn thì ghi INCONCLUSIVE hoặc nâng bậc có lý do (D-161); giảm chi phí so với fable
- Đường lùi: Đổi model trong lệnh giao reviewer về fable; cấu hình agents chỉ đổi sau nghiên cứu vai trò

### D-559 · 2026-11-24T03:15:38+00:00 · Quy tắc model cho review và rà code ở mọi harness (mở rộng D-558)

- Phương án: (1) Mỗi harness dùng bậc cao nhất · (2) Mỗi harness dùng thấp hơn đúng một bậc so với bậc cao nhất; harness chỉ có một hoặc hai bậc thì chốt sau nghiên cứu
- Chọn: Mỗi harness dùng thấp hơn đúng một bậc so với bậc cao nhất; harness chỉ có một hoặc hai bậc thì chốt sau nghiên cứu
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu (áp dụng cho cả dự án đích); giảm chi phí rà; LOOP-ORCH-005 giữ cho người viết thấp hơn bậc rà, ca người viết bằng chính bậc rà xử lý theo nghiên cứu vai trò (INCONCLUSIVE hoặc Gate máy)
- Đường lùi: Quay về bậc cao nhất ở từng harness; chưa đổi tệp cấu hình nào trước khi có nghiên cứu

### D-560 · 2026-11-24T04:12:27+00:00 · Triển khai vai trò model (Haiku, rà bằng đỉnh trừ một nấc) và đồng bộ các harness

- Phương án: (1) Chỉ đổi cấu hình Claude · (2) Bảng bậc theo nhà cung cấp làm nguồn duy nhất (model-tiers.json), agent explore bằng Haiku, phiên chính viết code ở Opus, đồng bộ Codex và hướng dẫn các harness khác (ADR-0098)
- Chọn: Bảng bậc theo nhà cung cấp làm nguồn duy nhất (model-tiers.json), agent explore bằng Haiku, phiên chính viết code ở Opus, đồng bộ Codex và hướng dẫn các harness khác (ADR-0098)
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu triển khai hướng tốt nhất và đồng bộ mọi harness (áp dụng cả dự án đích); một nguồn bảng bậc giữ nhất quán giữa agent Claude, agent Codex và adapter khác; phiên chính viết bằng Opus giải xung đột D-558 với LOOP-ORCH-005; Haiku chỉ cho tra cứu chỉ đọc, kèm cách đo; không nới cổng
- Đường lùi: Bỏ explore.md và model-tiers.json; D-558/D-559 vẫn đúng ở mức lệnh giao reviewer

### D-561 · 2026-11-24T05:30:48+00:00 · Giữ agent explore ở Haiku sau thí nghiệm 10 câu (ADR-0098)?

- Phương án: (1) Giữ Haiku cho tra cứu chỉ đọc · (2) Đổi explore lên Sonnet
- Chọn: Giữ Haiku cho tra cứu chỉ đọc
- Lý do (tiêu chí chất lượng cuối): Haiku đúng 10/10 câu tra cứu (định nghĩa, hằng, cờ, giá trị khoá) so với grep của phiên chính; 27,5K token, 19 giây, 13 lệnh. Mẫu nhỏ nên chỉ xác nhận ngưỡng dừng (sai > 1/10) chưa bị vi phạm; phiên chính đối chiếu cả 10 câu bằng grep vì đây là thí nghiệm, chưa phải tỷ lệ đọc lại vận hành. Đo lại khi có --cost.
- Đường lùi: Đổi model: haiku thành sonnet ở .claude/agents/explore.md và bảng vai ở model-tiers.json, sinh lại gương Codex

### D-562 · 2026-11-24T06:01:28+00:00 · Chọn gợi ý skill nào từ stored để áp dụng vào khung đợt này?

- Phương án: (1) Dò drift cờ lệnh trong tài liệu, ghi chi phí vào sổ lát và trả nợ rà #774 · (2) Làm thêm eval A/B skill và quét SBOM/VEX
- Chọn: Dò drift cờ lệnh trong tài liệu, ghi chi phí vào sổ lát và trả nợ rà #774
- Lý do (tiêu chí chất lượng cuối): Cả hai ý được chọn có cổng kiểm máy tất định, chưa có ở khung (đã grep: không có test đối chiếu cờ, và xt_flow đọc sự kiện cost nhưng không lệnh nào ghi), làm được bằng stdlib trong một lát và đo được ngay (376 cờ, 0 lệch hiện tại làm đường cơ sở). Eval A/B cần chạy model thật, SBOM/VEX cần công cụ ngoài: chưa có số đo cần nên để lại. Mục bàn giao XT-H của stored đều đã vào khung nên không còn gì chưa xử lý ở danh mục đó.
- Đường lùi: Xoá tests/test_doc_command_drift.py; bỏ cờ --cost (xt_flow vẫn trả null no_source như trước)

### D-563 · 2026-11-24T06:01:40+00:00 · Quan hệ contract, min_contract, tiền tố biến và gốc công cụ trong tool.json (G8 và G9 của rà #774)?

- Phương án: (1) contract mặc định bằng hợp đồng artefact hỗ trợ và phải không thấp hơn min_contract; env rơi về tiền tố XT khi tiền tố riêng chưa đặt; gốc không trùng thư mục công cụ khác · (2) Giữ như bản P2a: contract tuỳ ý, env chỉ đọc tiền tố riêng, gốc tuỳ ý theo regex
- Chọn: contract mặc định bằng hợp đồng artefact hỗ trợ và phải không thấp hơn min_contract; env rơi về tiền tố XT khi tiền tố riêng chưa đặt; gốc không trùng thư mục công cụ khác
- Lý do (tiêu chí chất lượng cuối): Cách đầu an toàn hơn: tool.json mâu thuẫn bị từ chối thay vì âm thầm nhận; đổi tên công cụ không làm biến chính sách cũ bị bỏ qua mà không báo (hàng rào im lặng tắt); --tool-name git hay claude không đặt được công cụ vào thư mục của công cụ khác. Đánh đổi: danh sách thư mục dành riêng phải bảo trì. Thiếu tool.json mà gốc khác mặc định thì config và tiền tố vẫn mặc định, nên launcher ở P3 phải ghi tool.json cùng lúc.
- Đường lùi: Bỏ RESERVED_ROOTS, ràng buộc contract và nhánh rơi về XT ở xt_toolcfg.py

### D-564 · 2026-11-24T06:29:15+00:00 · Đưa ~19 máy kiểm từ các ý skill của stored vào khung bằng cách nào?

- Phương án: (1) Một lệnh static-check theo loại và gói xt_checks, mỗi loại một module · (2) Mỗi máy kiểm một lệnh xt.py riêng
- Chọn: Một lệnh static-check theo loại và gói xt_checks, mỗi loại một module
- Lý do (tiêu chí chất lượng cuối): Cách đầu đổi hợp đồng ADR-0097 một lần, không làm xt.py phình thêm, mỗi loại có module và test riêng nên viết song song được và gỡ được từng loại; đầu ra và mã thoát thống nhất cho hook và CI. Đánh đổi: thêm một lớp điều phối nhỏ và một gói vào artefact. Chọn loại theo bốn tiêu chí: có MUST hay SHOULD đã đòi mà chưa có máy kiểm, stdlib tất định, ít báo nhầm, nhỏ hơn 150 dòng.
- Đường lùi: Xoá gói xt_checks, lệnh static-check và các dòng đăng ký ở install.py, xt_pack.py, xt.yaml

### D-565 · 2026-11-24T07:16:42+00:00 · Chọn mức tự động nào với Claude Ship cho khung và dự án đích?

- Phương án: (1) Bậc A mặc định, bậc B (Code Review phụ) khi chủ tổ chức bật và đặt trần chi phí, bậc C chỉ sau khi có số đo từ B, không bao giờ merge mà không người duyệt · (2) Bật cả PR Steward và Approvals ngay để tự động tối đa
- Chọn: Bậc A mặc định, bậc B (Code Review phụ) khi chủ tổ chức bật và đặt trần chi phí, bậc C chỉ sau khi có số đo từ B, không bao giờ merge mà không người duyệt
- Lý do (tiêu chí chất lượng cuối): Tự động nhiều nhất mà không mất hàng rào: bậc A đã tự động toàn bộ vòng PR của khung; bậc B thêm một người rà độc lập với chi phí đặt trần; bậc C thêm theo dõi PR chỉ khi B cho thấy giá trị. Hiệu quả theo tuyên bố của Anthropic là số nội bộ không đối chứng nên chưa đủ căn cứ bật mọi thứ. Tài liệu chính thức cho thấy hook của dự án không áp dụng cho git và gh của lệnh ship, và approving review của Claude được tính là approval, nên phương án hai tạo đường merge ngoài kiểm soát của pr next. Bật dịch vụ trả phí là việc của người.
- Đường lùi: Đổi ADR-0100 sang bậc khác và cập nhật mẫu cấu hình ở framework

### D-566 · 2026-11-24T08:40:59+00:00 · Cập nhật dữ kiện lỗi thời của khung theo nghiên cứu nguồn sống thế nào?

- Phương án: (1) Chỉ ghi số đã tra lại từ nguồn gốc, phần chưa xác minh để nhãn chưa xác minh, không đổi mức ID trừ khi có nguồn gốc · (2) Áp mọi đề xuất của báo cáo nghiên cứu kể cả mốc pháp lý từ nguồn thứ cấp
- Chọn: Chỉ ghi số đã tra lại từ nguồn gốc, phần chưa xác minh để nhãn chưa xác minh, không đổi mức ID trừ khi có nguồn gốc
- Lý do (tiêu chí chất lượng cuối): Luật P2 của khung: phiên bản và luật phải xác minh từ nguồn sống kèm ngày, không được thì ghi chưa xác minh. Các báo cáo đều tự nhận có phần dựa vào bản tóm tắt của mô hình nhỏ hoặc nguồn thứ cấp; khi tôi tra lại thì bắt được hai lẫn lộn (scorecard-action so với Scorecard CLI, hồ sơ api-service chưa theo Python 3.15.2). Mốc pháp lý EU AI Act sau Omnibus chỉ có bình luận pháp lý thứ cấp vì EUR-Lex không đọc được, nên không đưa vào khung và không hạ mức CMP-AI-012.
- Đường lùi: git revert commit của PR; mọi số cũ nằm trong lịch sử

### D-567 · 2026-11-24T08:58:10+00:00 · Đưa các ý KHUNG của catalog stored vào khung bằng ID mới ở mức nào?

- Phương án: (1) Chỉ SHOULD hoặc MAY: SHOULD khi bổ sung trực tiếp cho một ID có sẵn và viện dẫn ID đó, MAY khi nguồn chỉ là đề xuất của catalog stored; không có MUST · (2) Đặt mức theo đề xuất của báo cáo rà soát, kể cả MUST cho một số ý
- Chọn: Chỉ SHOULD hoặc MAY: SHOULD khi bổ sung trực tiếp cho một ID có sẵn và viện dẫn ID đó, MAY khi nguồn chỉ là đề xuất của catalog stored; không có MUST
- Lý do (tiêu chí chất lượng cuối): Đa số ý chỉ có nguồn là đề xuất của catalog stored chưa đối chiếu nguồn gốc, nên không thể bắt buộc dự án đích. Mức theo quan hệ với ID có sẵn giúp SHOULD vẫn có căn cứ nội bộ, và mọi ID viện dẫn đã được máy kiểm là có thật. WF-CI-029 chỉ có nguồn stored và không bổ sung ID nào nên hạ xuống MAY. Riêng AI-PROTO-020 có nguồn chính thức (changelog MCP 2026-07-28) nhưng chỉ viết điều changelog nói.
- Đường lùi: git revert commit của PR; ID chưa được ID nào khác viện dẫn ngược

### D-568 · 2026-11-24T09:14:53+00:00 · Nâng skill ui-verify và adr thay vì thêm skill mới

- Phương án: (1) nâng hai skill hiện có · (2) thêm skill mới · (3) giữ nguyên
- Chọn: nâng hai skill hiện có
- Lý do (tiêu chí chất lượng cuối): XC-DOCAI-025 đòi mỗi skill mới có câu mẫu và description không trùng; ý stored phần lớn đã có; description giữ nguyên nên định tuyến không đổi
- Đường lùi: git revert commit nâng skill

### D-569 · 2026-11-24T09:52:43+00:00 · Áp dụng đối chiếu XT-H-163 và đợt 2 static-check trong một PR

- Phương án: (1) một PR hai việc nhỏ cùng đợt · (2) tách hai PR
- Chọn: một PR hai việc nhỏ cùng đợt
- Lý do (tiêu chí chất lượng cuối): cả hai chỉ thêm tài liệu và module độc lập, không chung tệp nóng; tách thêm một vòng CI mà không giảm rủi ro
- Đường lùi: git revert commit của PR

### D-570 · 2026-11-24T10:37:00+00:00 · Ghi quy tắc làm lát kế trên nhánh cục bộ khi PR đáy chờ merge

- Phương án: (1) ID mới LOOP-DESIGN-029 SHOULD · (2) chỉ sửa LOOP-DESIGN-020 · (3) chỉ ghi vào AGENTS.md
- Chọn: ID mới LOOP-DESIGN-029 SHOULD
- Lý do (tiêu chí chất lượng cuối): 020 mô tả PR chồng cần đẩy nhiều nhánh; trường hợp một nhánh được phép là khác; một chủ đề một nhà, ID ổn định; SHOULD vì nhiều dự án đẩy được nhiều nhánh
- Đường lùi: git revert commit của PR

### D-571 · 2026-11-24T11:31:41+00:00 · Sửa phát hiện rà Opus trước khi mở PR srm/llms-txt

- Phương án: (1) sửa 🔴 và 🟠 rẻ ngay trước PR · (2) mở PR rồi ghi nợ 🟠
- Chọn: sửa 🔴 và 🟠 rẻ ngay trước PR
- Lý do (tiêu chí chất lượng cuối): 🔴 bắt buộc sửa (ADR-0062); 🟠 đều rẻ, cùng tệp, và một cái (biên test đột biến) đã làm CI đỏ lần trước; tránh thêm PR nợ
- Đường lùi: git revert commit của PR

### D-572 · 2026-11-24T11:50:40+00:00 · Thoát mã nào khi một loại static-check gặp lỗi ngoài dự kiến

- Phương án: (1) mã 2 kèm tên lỗi · (2) để traceback mã 1
- Chọn: mã 2 kèm tên lỗi
- Lý do (tiêu chí chất lượng cuối): mã 1 nghĩa là có phát hiện; CI tách được hỏng công cụ khỏi phát hiện thật; không nuốt lỗi vì vẫn in tên lỗi
- Đường lùi: git revert commit của PR

### D-573 · 2026-11-24T12:36:58+00:00 · Hoàn thiện PLAN nâng trần và tiếp quản PR #786 sau khi main đã dùng D-571/D-572

- Phương án: (1) Giữ kế hoạch năm đợt, sửa phụ thuộc và Gate để kiểm kết quả thật, merge PR tài liệu rồi triển khai từng task ở PR riêng · (2) Merge nguyên kế hoạch, chỉ sửa xung đột văn bản và để Gate yếu cho các phiên sau
- Chọn: Giữ kế hoạch năm đợt, sửa phụ thuộc và Gate để kiểm kết quả thật, merge PR tài liệu rồi triển khai từng task ở PR riêng
- Lý do (tiêu chí chất lượng cuối): Kế thừa quyết định trên nhánh ngày 2026-11-24T11:29:42+00:00 (D-571 chưa merge); cấp số mới để giữ nguyên D-571/D-572 đã có trên main. Báo cáo đã tái hiện lỗi SBOM/VEX và thiếu nguồn sổ lát; Gate chỉ validate hoặc tìm chữ không chứng minh chức năng. Tách test diễn tập chín nguồn khỏi sự kiện thực của pilot, gắn đúng quyền admin với T-5020 và khóa đủ phụ thuộc trước phát hành.
- Đường lùi: git revert PR tài liệu; các phát hiện và hạn chấp nhận trong sổ audit giữ nguyên

### D-574 · 2026-11-24T13:18:43+00:00 · Duyệt PLAN-harden-2026-11-24 thực thi kế hoạch nâng trần và xử lý NO-GO đầu vào

- Phương án: (1) Thực thi đủ các lát tự động, cùng ID cho cùng việc; Gate hồi quy và CI, audit theo lô ở cổng ký; defer quyền hoặc dữ liệu bên ngoài thiếu · (2) Chỉ đóng nợ sổ đầu vào và để nguyên các lỗi nâng trần đã tái hiện
- Chọn: Thực thi đủ các lát tự động, cùng ID cho cùng việc; Gate hồi quy và CI, audit theo lô ở cổng ký; defer quyền hoặc dữ liệu bên ngoài thiếu
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu complete sau khi kế hoạch đã merge. NO-GO hiện có audit và review_debt; sáu input SBOM/VEX sai kiểu đang báo sạch, strict pack thiếu package vẫn đạt. Giữ API cũ, thêm checked trong cùng lượt đọc; cấu trúc sai dùng SBM000/VEX000; viết ADR mới. Không được coi kế hoạch hoặc bằng chứng tổng hợp là triển khai xong.
- Đường lùi: Revert từng PR nhỏ bằng commit mới nếu hồi quy; giữ sổ, không sửa lịch sử hay nới cổng.

### D-575 · 2026-11-24T13:27:44+00:00 · Giữ ID ổn định khi chuyển PLAN-ceiling sang PLAN-harden mà không trùng task máy đọc

- Phương án: (1) Chuyển toàn bộ danh sách task máy đọc sang PLAN-harden, PLAN-ceiling giữ chiến lược và liên kết; giữ nguyên ID và Gate · (2) Cấp ID mới cho cùng công việc trong PLAN-harden và giữ các task cũ chưa xong
- Chọn: Chuyển toàn bộ danh sách task máy đọc sang PLAN-harden, PLAN-ceiling giữ chiến lược và liên kết; giữ nguyên ID và Gate
- Lý do (tiêu chí chất lượng cuối): Gate test_task_ids_unique_across_plans tái hiện đỏ khi hai PLAN cùng khai T-5001 đến T-5020. Một chủ đề một nhà: chuyển nơi quản lý task, không sửa test hay tăng ngoại lệ KNOWN. Lịch sử đầy đủ còn ở PR #786.
- Đường lùi: Chuyển danh sách task trở lại một PLAN duy nhất; không tạo hai chủ sở hữu cho cùng ID.

### D-576 · 2026-11-24T13:28:08+00:00 · T-5004 dùng parser thực thi chung và mô-đun hiện có để phát hiện thay đổi tài liệu thực thi

- Phương án: (1) So cấu trúc ID–lệnh bằng parser thật ở hai cây Git, đặt điều phối đọc cây trong xt_release_ops đã được phân phối/kiểm kiểu; giữ facade và ranh giới lỗi hiện hành · (2) Tiếp tục regex dòng diff trong xt.py, thêm từng ca ngoại lệ
- Chọn: So cấu trúc ID–lệnh bằng parser thật ở hai cây Git, đặt điều phối đọc cây trong xt_release_ops đã được phân phối/kiểm kiểu; giữ facade và ranh giới lỗi hiện hành
- Lý do (tiêu chí chất lượng cuối): AUD-HAR-478 có hoán Gate, NFD, grant viết hoa, backlog và file nhị phân cùng false positive. Vá regex tiếp sẽ lệch parser; mô-đun release hiện có quản lý bằng chứng đọc, giảm logic trùng trong xt.py và giữ trần dòng tại 08a9ad2. Cần regression cho cả chín mặt của phát hiện trước khi đóng sổ.
- Đường lùi: Revert riêng PR parser bằng commit mới; giữ ca hồi quy và trạng thái sổ trung thực nếu hồi quy.

### D-577 · 2026-11-24T13:32:20+00:00 · T-5012 dùng axe đã ghim trong repo cho cổng UI của starter

- Phương án: (1) Runner CI luôn chạy ma trận trình duyệt với đường dẫn axe đã ghim, thiếu axe hoặc trình duyệt thì đỏ; thêm chế độ rõ ràng cho pack_preview và giữ biên nhận hiện có · (2) Thêm gói axe vào mọi dự án đích dù chính sách hiện tại chỉ vendor trong repo khung
- Chọn: Runner CI luôn chạy ma trận trình duyệt với đường dẫn axe đã ghim, thiếu axe hoặc trình duyệt thì đỏ; thêm chế độ rõ ràng cho pack_preview và giữ biên nhận hiện có
- Lý do (tiêu chí chất lượng cuối): tests_e2e/vendor/axe đã có nguồn và digest theo D-133. Dùng cùng runner trên starter được scaffold thật cho ca tốt/xấu, không thêm phụ thuộc hay đổi chính sách phân phối. Lỗi môi trường trình duyệt phải được báo là chưa đo, không thành xanh.
- Đường lùi: Revert riêng cổng UI của lát này, giữ biên nhận deploy và bài kiểm hiện có.

### D-578 · 2026-11-24T13:32:21+00:00 · T-5007 phân biệt allowlist vắng/rỗng và chặn điều khiển Git trong adapter

- Phương án: (1) Khóa vắng là kế thừa đã lọc, khóa rỗng là không kế thừa tùy ý; production đòi khai khóa; cấm họ GIT_* mặc định và trong allowlist trừ hai biến CA khai tường minh; null/Null/NULL/~ là cấu hình lỗi · (2) Giữ cách hiểu khóa rỗng như khóa vắng và chỉ chặn vài biến Git đã biết
- Chọn: Khóa vắng là kế thừa đã lọc, khóa rỗng là không kế thừa tùy ý; production đòi khai khóa; cấm họ GIT_* mặc định và trong allowlist trừ hai biến CA khai tường minh; null/Null/NULL/~ là cấu hình lỗi
- Lý do (tiêu chí chất lượng cuối): Giữ đường dev hiện có nhưng production không âm thầm kế thừa môi trường. Hai ngoại lệ GIT_SSL_CAINFO/GIT_SSL_CAPATH theo GO_GIT_KEEP_ENV đã có; không cho Git config/SSH/exec/repo overrides. Bộ đọc phẳng không phân biệt chữ null có quote nên dành các cách viết này cho lỗi rõ ràng. Logic vào xt_deploy hiện có, facade xt giữ tương thích và lỗi config; không tăng trần dòng.
- Đường lùi: Revert PR adapter bằng commit mới; không tự thay allowlist production hay đọc giá trị bí mật.

### D-579 · 2026-11-24T13:42:16+00:00 · T-5008 ràng buộc merge bằng host, repo, PR và SHA đầy đủ

- Phương án: (1) Bản ghi bất biến MergeIntent từ dữ liệu PR đã chuẩn hóa, executor kiểm lại live và dùng đúng tuple với SHA ghim; guard xét cả đích môi trường và yêu cầu pin, giữ ưu tiên verdict/review · (2) Tiếp tục dựng lại lệnh merge từ các chuỗi repo riêng và cho phép lệnh thiếu pin sau kiểm cũ
- Chọn: Bản ghi bất biến MergeIntent từ dữ liệu PR đã chuẩn hóa, executor kiểm lại live và dùng đúng tuple với SHA ghim; guard xét cả đích môi trường và yêu cầu pin, giữ ưu tiên verdict/review
- Lý do (tiêu chí chất lượng cuối): AUD-HAR-492 cho thấy đích và pin không được ràng buộc xuyên suốt. Intent là dữ liệu định danh, không phải quyền bỏ qua cổng. Snapshot offline chỉ xem trước, ghi thật phải kiểm lại live đúng tuple. Tách helper kiểu chặt vào module nhỏ nếu cần để giữ trần core; ADR-0102 ghi renderer, precedence host/repo và cả CLI/REST/MCP. Thay cấu hình typecheck/install chỉ để bao phủ module mới, không nới ngưỡng.
- Đường lùi: Revert riêng PR intent; không tắt guard, nới cổng hay chuyển sang merge không ghim SHA.

### D-580 · 2026-11-24T13:42:17+00:00 · T-5009 gắn sự kiện CLI vào đúng lát và nguồn thực

- Phương án: (1) Nguồn gốc xác định hoặc --slice khai rõ khi mơ hồ; giữ binding PR đã xác lập, SHA/thời điểm merge thật, receipt hash bền; incident có introduced_by tùy chọn được kiểm, không suy từ issue · (2) Gán mọi sự kiện vào lát mới nhất và suy merge/sự cố từ các số liên kết có sẵn
- Chọn: Nguồn gốc xác định hoặc --slice khai rõ khi mơ hồ; giữ binding PR đã xác lập, SHA/thời điểm merge thật, receipt hash bền; incident có introduced_by tùy chọn được kiểm, không suy từ issue
- Lý do (tiêu chí chất lượng cuối): Loop init ghi requirement cho từng lát đúng SPEC, qua map một lượt. PR merge phải có merge SHA và thời điểm từ nguồn; deployed chỉ sau biên nhận lưu thành công. Receipt thuộc nhiều lát chỉ gán theo lineage Git kiểm được hoặc phạm vi khai rõ, không chọn lát mới nhất. Mẫu post-mortem thêm introduced_by (PR hoặc null); null không tạo suy đoán. Ghi lặp khử trùng trong khóa trạng thái, lỗi metric không làm sai kết quả thao tác gốc. Gate phải chạy thật cả chín nguồn.
- Đường lùi: Revert từng PR producer/report; giữ file sự kiện cũ, không sửa tay sổ hay bịa số còn thiếu.

### D-581 · 2026-11-24T13:45:26+00:00 · Chuẩn bị bộ kiểm bằng chứng dù diễn tập admin, pilot và rollout chưa mở khóa

- Phương án: (1) Tách T-5024 làm hợp đồng và validator có test, giữ nguyên Gate dữ liệu thật của T-5020/T-5017/T-5018 và trạng thái chờ · (2) Chờ đủ quyền và người thử mới viết cả bộ kiểm
- Chọn: Tách T-5024 làm hợp đồng và validator có test, giữ nguyên Gate dữ liệu thật của T-5020/T-5017/T-5018 và trạng thái chờ
- Lý do (tiêu chí chất lượng cuối): Ba task gốc còn phần mã có thể làm trong phiên. Chuẩn bị bộ kiểm khiến bước người thực hiện có tiêu chí cụ thể; test dùng fixture được ghi rõ, không xuất thành bằng chứng production. Live corroboration chỉ đọc và fail-closed khi không có quyền hay nguồn. Không tick task gốc từ kết quả unit test.
- Đường lùi: Revert riêng validator và SPEC nếu chưa phù hợp, không động vào hệ thống hay bằng chứng thật.

### D-582 · 2026-11-24T13:52:40+00:00 · T-5011 và bộ kiểm pilot dùng chung hợp đồng xuất sổ lát có nguồn gốc

- Phương án: (1) Schema 1 với entries gồm repo/commit/event; gộp theo repo và JSON sự kiện chuẩn, giữ toàn bộ nguồn ở origins khi trùng · (2) Gộp dòng sự kiện không giữ repo hoặc commit nguồn
- Chọn: Schema 1 với entries gồm repo/commit/event; gộp theo repo và JSON sự kiện chuẩn, giữ toàn bộ nguồn ở origins khi trùng
- Lý do (tiêu chí chất lượng cuối): Các worktree có thể chứa bản sao cùng sự kiện; đếm lại làm sai số đo. Repo là owner/name, commit là SHA đầy đủ của checkout khi xuất, event giữ schema 1 native. origins bảo toàn nhiều nguồn sau gộp, repo/commit đại diện phải nằm trong origins. Host mặc định github.com cho registry hiện tại; host tường minh phải được kiểm. Validator đối chiếu native merge_sha, head, digest và receipt với pilot thật.
- Đường lùi: Revert exporter và validator tương ứng cùng phiên bản hợp đồng, giữ sổ nguồn nguyên vẹn.

### D-583 · 2026-11-24T14:07:40+00:00 · Tách phụ thuộc triển khai của hướng dẫn thiết kế và hai cổng trình duyệt độc lập

- Phương án: (1) T-5013 và T-5014 theo T-5005; hai runner UI có Gate thật riêng, workflow tích hợp tuần tự, mẫu thiết kế được làm ngay · (2) Giữ mọi tài liệu và bộ kiểm thiết kế chờ runner starter dù không dùng mã hoặc kết quả của runner đó
- Chọn: T-5013 và T-5014 theo T-5005; hai runner UI có Gate thật riêng, workflow tích hợp tuần tự, mẫu thiết kế được làm ngay
- Lý do (tiêu chí chất lượng cuối): T-5012 kiểm starter còn T-5013 kiểm verify-render trên fixture riêng; T-5014 là brief/phương án/thử tác vụ và không cần browser chạy để soạn. Chúng chỉ cùng sửa workflow nên tích hợp theo lượt. Chromium cục bộ bị môi trường chặn, nhưng điều đó không chặn phần tài liệu độc lập. Giữ nguyên cả hai Gate trình duyệt, không tick từ unit test hay đổi yêu cầu dữ liệu thật của pilot.
- Đường lùi: Khôi phục phụ thuộc nếu kiểm tra cho thấy có giao ước thực thi bắt buộc; không bỏ hoặc làm yếu Gate.

### D-584 · 2026-11-24T14:13:19+00:00 · T-5015 giao ước draft và pilot của static-check design-evidence

- Phương án: (1) Schema 1: brief, ít nhất hai phương án và lựa chọn, trial có not_tested rõ hoặc dữ liệu từng người ẩn danh; pilot yêu cầu đo được và tổng đếm khớp, checked báo phạm vi đã kiểm · (2) Chỉ tìm đủ tên mục trong Markdown, cho phép pilot qua với trạng thái chưa thử
- Chọn: Schema 1: brief, ít nhất hai phương án và lựa chọn, trial có not_tested rõ hoặc dữ liệu từng người ẩn danh; pilot yêu cầu đo được và tổng đếm khớp, checked báo phạm vi đã kiểm
- Lý do (tiêu chí chất lượng cuối): T-5014 đã có mẫu và D-581/D-582 đã có envelope ceiling phụ trợ. Bộ kiểm phải kiểm cấu trúc/kiểu, ID duy nhất, số hữu hạn không âm, tổng số người/hoàn thành và dữ liệu thời gian/lỗi/trợ giúp; không suy dữ liệu thiếu thành 0. Draft cho not_tested kèm lý do và bước kế, pilot từ chối trạng thái đó. Đây là kiểm hồ sơ, không chứng minh người thật đã tham gia; T-5017 vẫn đòi nguồn và kết quả thật.
- Đường lùi: Revert kind và SPEC mới, giữ API static-check hiện có và tài liệu gốc.

### D-587 · 2026-11-24T14:39:07+00:00 · Khắc phục phép thử mutant llms.txt không ổn định trên CI #791

- Phương án: (1) Giữ nguyên hai phép đo CPU implementation thật; đối chiếu production và mutant bằng tổng byte đường dẫn qua os.open/os.stat/os.lstat thực, tỷ lệ 6 hiện có và khẳng định đã đo · (2) Tăng kích thước hoặc chạy lại phép đo thời gian mutant cho tới khi vượt ngưỡng
- Chọn: Giữ nguyên hai phép đo CPU implementation thật; đối chiếu production và mutant bằng tổng byte đường dẫn qua os.open/os.stat/os.lstat thực, tỷ lệ 6 hiện có và khẳng định đã đo
- Lý do (tiêu chí chất lượng cuối): Job 138516996544 ở head b5af328 báo AssertionError not raised; tái hiện cục bộ dưới coverage sysmon cho kết quả phụ thuộc cặp thời gian, do parser/I/O và syscall che tỷ lệ concat. Đo OS API thật tại n128/512: production 24/24 byte, mutant 19764/275508 byte (13.94 lần). Kiểm tất định đúng hồi quy prefix, giữ các phép đo CPU đầu-cuối đang bảo vệ implementation và không thay cpu_budget hay ngưỡng chung. T-5027 sửa Gate CI này trong cùng PR, không rerun mù và không bỏ test.
- Đường lùi: Revert riêng thay đổi positive-control nếu đối chứng không phân biệt được; giữ hai test CPU và yêu cầu CI xanh trước merge.

### D-588 · 2026-11-24T17:37:34+00:00 · PR #797: gắn danh tính đích và nguồn policy cho mọi bước đọc, kiểm quyền, merge và theo dõi như thế nào?

- Phương án: (1) Xác minh origin của checkout trước lần đọc đầu; chỉ dùng policy của checkout cùng host/repo; giữ bộ host/repo/PR/head tường minh xuyên suốt, đích hoặc endpoint chưa xác minh thì dừng · (2) Cho phép checkout điều khiển repo khác bằng cách tải động policy từ base đã xác minh của repo đích và mở rộng ngữ cảnh nhiều host
- Chọn: Xác minh origin của checkout trước lần đọc đầu; chỉ dùng policy của checkout cùng host/repo; giữ bộ host/repo/PR/head tường minh xuyên suốt, đích hoặc endpoint chưa xác minh thì dừng
- Lý do (tiêu chí chất lượng cuối): Review độc lập tại c319bf8 đã tái hiện 7 lỗi đỏ: lần đọc đầu chọn sai host, policy từ checkout khác, thao tác đi kèm mất đích, watch mất selector, PR suy từ nhánh khác PR gh chọn, MCP không chứng minh host, cache quyền trộn host. Phương án 1 giữ nguồn policy và đích thống nhất, ít trạng thái hơn và có ca hồi quy rõ. Unattended merge cần số PR tường minh; MCP không có metadata endpoint tin cậy trả UNVERIFIED và dùng lệnh REST ghim đích đã xác minh. So sánh gốc worktree khi đứng trong thư mục con, tách chuẩn hóa URL người dùng khỏi API html_url chuẩn; snapshot chỉ xem trước. Mọi sửa lỗi đỏ nằm trong một commit theo ADR-0062; không sửa ngưỡng, bỏ test hay tự đăng dấu review.
- Đường lùi: Revert nguyên lát T-5008 nếu hợp đồng chưa đủ, giữ đường merge đã được policy kiểm và không nới nhánh chưa xác minh; không tự động chuyển sang tải policy từ repo khác.

### D-589 · 2026-11-24T22:52:53+00:00 · PR #797: sửa CI BASE-CFG-001 và ba nhánh thiếu coverage thế nào để giữ nguyên hợp đồng merge?

- Phương án: (1) Tách scheme, userinfo và host của origin; kiểm SSH bắt buộc git@ và HTTPS không userinfo, giữ bộ quét hiện tại; thêm test cho nhánh lỗi hiện có · (2) Thêm ngoại lệ ssh://git vào bộ quét hoặc bỏ helper chưa phủ để làm coverage xanh
- Chọn: Tách scheme, userinfo và host của origin; kiểm SSH bắt buộc git@ và HTTPS không userinfo, giữ bộ quét hiện tại; thêm test cho nhánh lỗi hiện có
- Lý do (tiêu chí chất lượng cuối): Run 45466895506, checks job 138704077943 nhận nhầm userinfo thành host; coverage job 138713852620 thiếu xt.py:7636,7638,18564. Phương án 1 biểu diễn rõ giao thức mà vẫn nhận và từ chối cùng tập origin, giữ nguyên gate và ngưỡng 100%, kiểm steward không ghi khi thiếu danh tính live.
- Đường lùi: Revert riêng commit sửa CI nếu ma trận URL hoặc cổng hồi quy không đạt; giữ nguyên điều kiện CI xanh trước merge.

### D-590 · 2026-11-24T23:22:22+00:00 · PR #797: khép các lỗ hổng chọn đích còn lại trước merge thế nào?

- Phương án: (1) Dùng bộ phân tích cờ pflag đã có; kiểm host theo đúng lệnh, môi trường thực thi hiệu lực và đối chiếu danh tính phản hồi từng phần với PR đã yêu cầu · (2) Bổ sung từng mẫu chuỗi cho cờ gộp và chỉ kiểm đích khi toàn bộ merge intent đã đầy đủ
- Chọn: Dùng bộ phân tích cờ pflag đã có; kiểm host theo đúng lệnh, môi trường thực thi hiệu lực và đối chiếu danh tính phản hồi từng phần với PR đã yêu cầu
- Lý do (tiêu chí chất lượng cuối): Rà độc lập ở eb04e18 tái hiện đổi repo qua -sR sau -R hợp lệ, khác host do gh pr bỏ www., và merge-watch chuyển PR7 sang PR8 từ phản hồi thiếu html_url. Cần giữ nguyên đích đã chọn kể cả khi phản hồi chưa đủ SHA; tái dùng parser có sẵn và dừng khi mơ hồ. Bổ sung môi trường env -u/-i vào kiểm provenance của selector, giữ nguyên policy, coverage và cổng.
- Đường lùi: Revert commit sửa riêng nếu hồi quy; không merge PR khi còn lỗi đỏ hoặc CI chưa xanh.

### D-591 · 2026-11-25T01:28:38+00:00 · T-5029: đọc policy nhánh đích thế nào để nhánh cục bộ không che ref thật?

- Phương án: (1) Chỉ đổi tên ngắn sang refs/remotes/origin/<base> khi gọi git show · (2) Xác minh ref chính xác bằng show-ref --verify, đọc bằng OID và giữ mặc định chặt khi vắng
- Chọn: Xác minh ref chính xác bằng show-ref --verify, đọc bằng OID và giữ mặc định chặt khi vắng
- Lý do (tiêu chí chất lượng cuối): Tên đầy đủ vẫn có thể bị git phân giải sang nhánh cục bộ khi ref thật vắng; OID từ đúng ref khóa nguồn đọc, kiểm hồi quy với repo Git thật và không nới cổng.
- Đường lùi: git revert commit của PR sửa T-5029

### D-592 · 2026-11-25T01:31:19+00:00 · PR #797: sửa hai lỗi review mới về môi trường lệnh và sổ review thế nào?

- Phương án: (1) Tái sử dụng sổ gán biến bảo thủ và chỉ kiểm đích lúc đăng review · (2) Tách bằng chứng môi trường thực thi và kiểm URL review trước mọi tác dụng phụ
- Chọn: Tách bằng chứng môi trường thực thi và kiểm URL review trước mọi tác dụng phụ
- Lý do (tiêu chí chất lượng cuối): Bằng chứng chọn host/repo phải phản ánh môi trường của tiến trình con; review lệch đích không được ghi vào sổ cục bộ. Sửa nhỏ trong giao thức hiện có, thêm ca đỏ/xanh thật, giữ mọi ngưỡng và chính sách tự chủ.
- Đường lùi: git revert commit của PR sửa AUD-HAR-531 và AUD-HAR-532

### D-593 · 2026-11-25T02:09:36+00:00 · PR #797: nguồn policy T-5029 được tích hợp riêng hay kiểm cùng giao thức merge đã sửa?

- Phương án: (1) Giữ T-5029 ở PR kế tiếp sau #797 · (2) Gộp bản sửa T-5029 đã rà độc lập vào cùng commit khép giao thức merge và kiểm toàn bộ trên một cây mã
- Chọn: Gộp bản sửa T-5029 đã rà độc lập vào cùng commit khép giao thức merge và kiểm toàn bộ trên một cây mã
- Lý do (tiêu chí chất lượng cuối): Đích thực thi và nguồn policy cùng quyết định một quyền merge; kiểm chúng trên cùng HEAD tránh chốt giao thức khi nguồn policy còn bị che. T-5029 đã tái hiện đỏ, qua rà độc lập và 4264 test; vẫn chạy lại cổng kết hợp và CI, giữ mọi ngưỡng, giữ ID và bằng chứng riêng.
- Đường lùi: git revert commit khép giao thức merge; vẫn giữ lịch sử ba phát hiện audit

### D-594 · 2026-11-25T02:56:52+00:00 · PR #797: khép hai dòng thiếu coverage khi đăng review thế nào?

- Phương án: (1) Thêm hồi quy mất origin lúc đăng review và kiểm gửi lại đúng đích sau khi khôi phục · (2) Bỏ xử lý PrInputError tại bước đăng review vì URL đã được kiểm trước
- Chọn: Thêm hồi quy mất origin lúc đăng review và kiểm gửi lại đúng đích sau khi khôi phục
- Lý do (tiêu chí chất lượng cuối): CI run 45534056621, job 138939373237 báo scripts/xt.py:18520–18521 chưa được phủ. Số PR vẫn hợp lệ ngoại tuyến nên lỗi origin tại bước đăng có thể xảy ra; cần giữ mã thoát 3, sổ chưa đăng và khả năng gửi lại đúng một lần, giữ nguyên ngưỡng coverage 100 %.
- Đường lùi: Revert riêng commit bổ sung hồi quy nếu test sai; không bỏ handler hay thay ngưỡng cổng.

### D-595 · 2026-11-25T03:32:04+00:00 · Tiếp tục harden sau #797 với ba lát độc lập theo worktree

- Phương án: (1) Tách chủ sở hữu cho trần lõi, nguồn sổ lát và bằng chứng thiết kế; phiên chính tích hợp sổ sách chung và mở PR tuần tự sau Gate · (2) Thực hiện tuần tự toàn bộ mã và sổ sách trong một checkout
- Chọn: Tách chủ sở hữu cho trần lõi, nguồn sổ lát và bằng chứng thiết kế; phiên chính tích hợp sổ sách chung và mở PR tuần tự sau Gate
- Lý do (tiêu chí chất lượng cuối): Các hợp đồng D-580, D-582, D-583 và D-584 đã chốt. Worktree riêng tránh ghi đè; một chủ cho xt.py và xt_flow, một chủ cho thiết kế, một chủ cho ngân sách. Giữ trần lõi tại main 65e7d9a và giữ nguyên cổng; sau lát ngắn chuyển sang bộ kiểm bằng chứng T-5024 theo D-581. Chỉ mở PR kế khi PR đáy đã merge.
- Đường lùi: Bỏ từng worktree chưa xuất bản hoặc revert PR tương ứng bằng commit mới; không sửa sổ máy hay nới Gate.

### D-598 · 2026-11-25T03:51:44+00:00 · T-5012 chạy ma trận UI trên starter thật với trạng thái API xác định

- Phương án: (1) Trình duyệt thật đọc HTML CSS JS của starter vừa cài, API fixture tạo loading rỗng lỗi và thành công; giữ luồng Postgres và receipt hiện có riêng, CI chạy cùng runner · (2) Dựng lặp Docker và toàn bộ backend chỉ để cưỡng bức từng trạng thái UI
- Chọn: Trình duyệt thật đọc HTML CSS JS của starter vừa cài, API fixture tạo loading rỗng lỗi và thành công; giữ luồng Postgres và receipt hiện có riêng, CI chạy cùng runner
- Lý do (tiêu chí chất lượng cuối): D-577 ghim axe hiện có. Ma trận 1280/390/320 và bàn phím cần trạng thái tái lập để có ca đạt và ca sai chính xác. Chỉ API dùng fixture, trình duyệt và mã giao diện chạy thật; không thay bài kiểm backend. Chromium cục bộ lỗi quyền hệ thống được báo chưa đo, không biến thành Pass.
- Đường lùi: Revert runner và phần workflow tương ứng; giữ luồng nghiệm thu Postgres đang có và không bỏ cổng trình duyệt.

### D-599 · 2026-11-25T03:55:54+00:00 · T-5013 chỉ miễn phép đo chưa thực hiện trong phạm vi khai rõ

- Phương án: (1) Ngoại lệ schema 1 ghim target viewport theme state check element, lý do bằng chứng hạn UTC; UNMEASURED vẫn hiện, strict chỉ nhận ngoại lệ hợp lệ, vi phạm đã đo luôn đỏ · (2) Miễn theo glob selector hoặc bỏ toàn bộ lỗi của một trang khi có ghi chú
- Chọn: Ngoại lệ schema 1 ghim target viewport theme state check element, lý do bằng chứng hạn UTC; UNMEASURED vẫn hiện, strict chỉ nhận ngoại lệ hợp lệ, vi phạm đã đo luôn đỏ
- Lý do (tiêu chí chất lượng cuối): Gate phải phân biệt lỗi đã đo với giới hạn phép đo. Selector chính xác và hạn lịch hợp lệ giữ phạm vi xem lại; trường sai hoặc selector trùng gây lỗi cấu hình. Axe chạy lại trên trang mới ở từng viewport/theme, CI kiểm bằng chính runner và fixture thực qua Chromium.
- Đường lùi: Revert giao ước ngoại lệ và runner cùng nhau; giữ strict và không đổi vi phạm đã đo thành Pass.

### D-602 · 2026-11-25T04:27:09+00:00 · Gom các task cùng hợp đồng thành lát tích hợp để giữ một PR cho mỗi tính năng

- Phương án: (1) Một lát sổ gồm T-5009/T-5010/T-5011 và một lát cổng UI gồm T-5012/T-5013; giữ riêng hồ sơ thiết kế, bằng chứng ceiling và guard, chạy nguyên từng Gate · (2) Một PR cho từng task dù cùng đổi hợp đồng và cùng tệp workflow
- Chọn: Một lát sổ gồm T-5009/T-5010/T-5011 và một lát cổng UI gồm T-5012/T-5013; giữ riêng hồ sơ thiết kế, bằng chứng ceiling và guard, chạy nguyên từng Gate
- Lý do (tiêu chí chất lượng cuối): Các producer, chỉ số và archive cùng một hợp đồng sổ đã chốt ở D-580/D-582; hai runner UI dùng chung workflow nhưng vẫn có Gate thật độc lập. Gộp phần phụ thuộc trực tiếp giữ rollback theo tính năng, tránh trạng thái giữa chừng và giảm lượt CI trùng. Không bỏ hoặc thay Gate, không tick từ fixture khi cần nguồn thật; cập nhật tiêu đề Lát để định danh sổ tương ứng tính năng.
- Đường lùi: Tách lại thành PR nối tiếp theo hai patch đã kiểm; giữ lịch sử và mọi cổng hiện có.

### D-603 · 2026-11-25T05:02:54+00:00 · T-5012/T-5013 chạy Chromium thật trên CI khi môi trường cục bộ chặn trình duyệt

- Phương án: (1) Cài bản ghim trên GitHub Actions, chạy nguyên hai Gate, lưu ảnh và báo cáo thật; giữ bằng chứng cục bộ là chưa đo và PLAN mở tới khi vòng được xác minh trong môi trường phù hợp · (2) Chờ đổi quyền máy cục bộ trước khi cấu hình và chạy hai Gate trình duyệt
- Chọn: Cài bản ghim trên GitHub Actions, chạy nguyên hai Gate, lưu ảnh và báo cáo thật; giữ bằng chứng cục bộ là chưa đo và PLAN mở tới khi vòng được xác minh trong môi trường phù hợp
- Lý do (tiêu chí chất lượng cuối): Playwright Python đã cài nhưng Chromium có sẵn thoát với socket EPERM; tải bản ghim trả HTTP 403 và yêu cầu nâng quyền bị chính sách phiên từ chối. Người dùng yêu cầu cài để test. Runner CI đã là môi trường nghiệm thu được duyệt của repo; cài browser theo lock và giữ đầy đủ ca tốt/xấu cho bằng chứng thật, không đổi ngưỡng, không bỏ test và không viết tay trạng thái máy.
- Đường lùi: Revert riêng phần runner CI nếu môi trường thay đổi; giữ log và ảnh đã đo, chỉ đóng task khi có Gate thực đạt ở đúng nguồn.

### D-604 · 2026-11-25T05:13:00+00:00 · T-5031 làm phép thử mutant SRM ổn định bằng số thao tác thật

- Phương án: (1) Giữ năm Gate CPU và ngưỡng mutant 6, dùng số lần băm/so sánh thật cho đối chứng production và mutant list.count tại 128/512 đơn vị · (2) Giữ phép đo CPU của mutant rồi chỉ chạy lại khi trượt
- Chọn: Giữ năm Gate CPU và ngưỡng mutant 6, dùng số lần băm/so sánh thật cho đối chứng production và mutant list.count tại 128/512 đơn vị
- Lý do (tiêu chí chất lượng cuối): Gate UI tại 28da5fc gặp AssertionError not raised trong MutationTest của SRM; blob giống main, chạy riêng đạt nhưng số CPU hai lượt biến động lớn. Đếm thực trên dữ liệu đầu vào cho production 256/1024 và mutant 16256/261632, tách rõ tuyến tính và bậc hai ở cùng ngưỡng 6. Giữ nguyên code sản phẩm, năm kiểm CPU đầu-cuối, helper, floor và slack; tránh biến lần chạy may mắn thành bằng chứng cổng tin cậy.
- Đường lùi: Revert riêng phép thử và giữ log đỏ cùng số đo; không nới ngưỡng hay bỏ kiểm mutant.

### D-605 · 2026-11-24T08:27:24+00:00 · Vai trò model theo độ khó: lập kế hoạch ở Opus và thêm tầng Haiku cho việc cơ học có sửa tệp (sửa ADR-0098)?

- Phương án: (1) Giữ ADR-0098: phiên chính lập PLAN/SPEC ở Fable, Haiku chỉ cho tra cứu chỉ đọc · (2) Phiên chính lập PLAN/SPEC và việc phức tạp ở Opus 5.5 (top-1), việc đơn giản ở Sonnet 5.5, việc cơ học có Gate ở Haiku 5.5 qua agent executor-mech; Fable chỉ khi chủ dự án bật
- Chọn: Phiên chính lập PLAN/SPEC và việc phức tạp ở Opus 5.5 (top-1), việc đơn giản ở Sonnet 5.5, việc cơ học có Gate ở Haiku 5.5 qua agent executor-mech; Fable chỉ khi chủ dự án bật
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu (2026-11-24): kế hoạch và việc phức tạp Opus 5.5, việc đơn giản Sonnet 5.5, việc cơ học Haiku 5.5. Phiên chính ở Opus bỏ hẳn ca Fable viết code mà reviewer Opus không cao hơn (LOOP-ORCH-005 vẫn giữ: người viết Opus effort ≤ xhigh, reviewer-alt Opus max). Haiku chỉ nhận việc cơ học có lệnh Gate kiểm máy, đỏ một lần chuyển executor (Sonnet), không quyết định, không bảo mật/license, không test mới; giữ cổng, không nới. Giảm chi phí: Opus bằng nửa giá Fable.
- Đường lùi: Đặt lại main_session.plan_spec_decision = top ở model-tiers.json, xoá executor-mech.md và gương Codex, khôi phục câu Fable → Opus → Sonnet ở LOOP-ORCH-019

### D-606 · 2026-11-25T14:30:33+00:00 · Nới trần dòng .claude/hooks/guard.py thêm 10 dòng để sửa AUD-HAR-541 (luật tag bỏ sót glob chỉ gồm ? và lớp ký tự)?

- Phương án: (1) Nới trần 24645 lên 24664 bằng ADR-0103, giữ guard là tệp một khối · (2) Nén hoặc gộp dòng ở chỗ khác của guard.py để giữ nguyên trần · (3) Chấp nhận rủi ro và chờ tách guard theo PLAN-guard-split
- Chọn: Nới trần 24645 lên 24664 bằng ADR-0103, giữ guard là tệp một khối
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: ruleset tag phía máy chủ chưa chạy thật (T-4007 cần admin) nên guard là hàng rào duy nhất cho tag phiên bản; lỗ hổng đã tái hiện bằng bộ phân tích guard. Tách module là việc lớn và guard nạp như một khối nên chưa làm trong lát này; nén dòng ở chỗ khác rủi ro làm lệch luật bảo vệ không liên quan. Trần mới bằng đúng số đo, không dư.
- Đường lùi: Hoàn nguyên commit; trần về 24645 và AUD-HAR-541 quay lại trạng thái mở

### D-607 · 2026-11-25T16:40:58+00:00 · Cách đóng nốt AUD-HAR-541/566 trong luật tag glob của guard

- Phương án: (1) Mở rộng _tag_glob theo cú pháp lớp ký tự và đoạn chỉ gồm glob, nới trần guard 8 dòng (ADR-0104) · (2) Coi mọi glob ở vị trí tên tag là tag phiên bản · (3) Chấp nhận lỗ hổng, chờ ruleset tag phía máy chủ
- Chọn: Mở rộng _tag_glob theo cú pháp lớp ký tự và đoạn chỉ gồm glob, nới trần guard 8 dòng (ADR-0104)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: chặn các dạng bash bung ra vX.Y.Z đã đo, không chặn oan refspec dùng chung _tag_glob; giữ đường lùi
- Đường lùi: Hoàn nguyên commit; trần guard về 24664

### D-608 · 2026-11-26T05:20:03+00:00 · Duyệt PLAN tối ưu khung đợt 1 (PLAN-optimize-2026-11-26): làm lát nào trước trong 31 lát nghiên cứu đề xuất

- Phương án: (1) Đợt 1 gồm các lát không chạm tệp nóng (test fuzz, ánh xạ test-select, kiểm kiểu settings, check-links, registry, sổ đo) chạy song song worktree; lát chạm guard.py, xt.py, settings.json mở PLAN riêng sau · (2) Làm thẳng ba đòn bẩy lớn nhất trước (nén sớm 400K, trần thông báo cổng đỏ, tách guard) dù chạm hàng rào đang kẹt trần dòng · (3) Chỉ ghi nghiên cứu, không sửa gì đợt này
- Chọn: Đợt 1 gồm các lát không chạm tệp nóng (test fuzz, ánh xạ test-select, kiểm kiểu settings, check-links, registry, sổ đo) chạy song song worktree; lát chạm guard.py, xt.py, settings.json mở PLAN riêng sau
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn trước: lát đợt 1 chỉ thêm test hoặc sửa công cụ ngoài hàng rào, parity đã đo; giữ đường lùi bằng PR nhỏ; lát chạm hàng rào cần ADR và số đo sau khi đợt 1 nhả trần trọng số
- Đường lùi: Hoàn nguyên từng PR squash; PLAN đợt sau chưa mở nên không có gì phải gỡ

### D-609 · 2026-11-26T05:20:04+00:00 · X-Scanner (lõi 3.29.0) và X-Agents (lõi 2.0.0) có nâng lên 3.36.0 trong đợt này không

- Phương án: (1) Giữ bản, ghi ngoại lệ có hạn 2027-01-21 trong registry kèm điều kiện mở · (2) Nâng cả hai cùng đợt với năm repo ở 3.34.0
- Chọn: Giữ bản, ghi ngoại lệ có hạn 2027-01-21 trong registry kèm điều kiện mở
- Lý do (tiêu chí chất lượng cuối): X-Scanner có cổng trần 1 048 576 B mỗi tệp trong khi xt.py 1 259 177 B và guard.py 1 384 897 B nên PR nâng chắc chắn đỏ; X-Agents từ 2.0.0 đổi 283 tệp, 3 hook tự sửa phải gộp tay, guard đổi từ hỏi người sang không hỏi nên cần PLAN di trú riêng tại repo đó
- Đường lùi: Xoá ngoại lệ trong registry và mở PR nâng khi một trong ba điều kiện mở đạt

### D-610 · 2026-11-26T05:34:13+00:00 · Phạm vi đợt tối ưu và danh sách dự án đích sau chỉ đạo của chủ dự án 2026-11-26

- Phương án: (1) Chỉ sửa trong repo khung (cả mã khung và mẫu cài cho đích), hoãn mọi PR nâng ở dự án đích; loại X-Agents khỏi danh sách dự án đích (registry, TARGETS), thay phần X-Agents của D-609 · (2) Giữ canary X-Company và ngoại lệ X-Agents như D-608/D-609
- Chọn: Chỉ sửa trong repo khung (cả mã khung và mẫu cài cho đích), hoãn mọi PR nâng ở dự án đích; loại X-Agents khỏi danh sách dự án đích (registry, TARGETS), thay phần X-Agents của D-609
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chỉ đạo trực tiếp: trước mắt tối ưu dự án khung, chưa nâng đích, loại X-Agents; giữ đường lùi vì không có thay đổi nào ở repo đích (canary dừng trước khi đẩy nhánh)
- Đường lùi: Thêm lại dòng X-Agents vào registry và TARGETS; mở lại task canary T-5038 trong PLAN đợt sau

### D-611 · 2026-11-26T06:15:16+00:00 · C12: mở rộng luật 'bản sửa xanh giả/âm tính giả kèm bộ sinh biến thể; lớp lỗi có ≥ 2 PR nối thì đổi sang danh sách đóng' từ guard sang mọi công cụ cổng

- Phương án: (1) Mở rộng sang mọi công cụ cổng và hàng rào (guard, verify-render, check-links, static-check…), ghi vào skill /complete bước 4–5 · (2) Giữ phạm vi guard như ghi nhớ hiện tại
- Chọn: Mở rộng sang mọi công cụ cổng và hàng rào (guard, verify-render, check-links, static-check…), ghi vào skill /complete bước 4–5
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: chuỗi #819→#820→#821 (verify-render) và #815→#818 (guard) cho thấy cùng mẫu vá lặp ở công cụ ngoài guard; luật chỉ đòi thêm test, không nới cổng
- Đường lùi: Xoá vế (c) khỏi skill /complete, giữ hai vế đầu

### D-612 · 2026-11-26T06:15:16+00:00 · C06: chặn tag phiên bản viết bằng glob ở vị trí tên tag thế nào để đóng cả lớp AUD-HAR-541 mà guard.py không tăng dòng

- Phương án: (1) Mọi ký tự glob không nháy ở vị trí tên tag của dạng tạo (git tag <tên>, update-ref refs/tags/<tên>) thì deny; không chạm refspec; đối chứng không chặn oan -l/-n/--contains/--merged/--points-at/-d · (2) Tiếp tục vá theo từng mẫu glob đã đo (như #815, #818) · (3) Chấp nhận lỗ, chờ ruleset tag phía máy chủ (T-4007)
- Chọn: Mọi ký tự glob không nháy ở vị trí tên tag của dạng tạo (git tag <tên>, update-ref refs/tags/<tên>) thì deny; không chạm refspec; đối chứng không chặn oan -l/-n/--contains/--merged/--points-at/-d
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: 70/1 500 lệnh sinh ra vẫn lọt sau hai lần vá mẫu; danh sách đóng đóng cả lớp; tên tag có glob không nháy không có ca dùng hợp lệ khi tạo tag; giữ trần dòng (0 dòng ròng) nên không cần ADR nới trần; thay phần đã bác ở D-607
- Đường lùi: Hoàn nguyên commit; quay lại luật _tag_glob của ADR-0104

### D-613 · 2026-11-26T06:15:17+00:00 · C04: ngưỡng nén sớm phiên chính

- Phương án: (1) autoCompactWindow 400000 ở settings dự án, chỉ khi tài liệu sống xác nhận khoá có hiệu lực ở cấp dự án; kèm pre-compact.sh in chỉ dẫn tóm tắt; đo preTokens và tỉ lệ Gate xanh lần đầu trước khi đưa sang mẫu đích · (2) Giữ mặc định của Claude Code · (3) Đặt qua biến môi trường CLAUDE_CODE_AUTO_COMPACT_WINDOW
- Chọn: autoCompactWindow 400000 ở settings dự án, chỉ khi tài liệu sống xác nhận khoá có hiệu lực ở cấp dự án; kèm pre-compact.sh in chỉ dẫn tóm tắt; đo preTokens và tỉ lệ Gate xanh lần đầu trước khi đưa sang mẫu đích
- Lý do (tiêu chí chất lượng cuối): Mô phỏng trên chuỗi lượt thật giảm 55 % cache-read phiên chính (cận trên); khoá settings là đường lùi rẻ nhất (xoá một khoá), biến môi trường thắng cả cờ CLI nên kém đường lùi; chưa xác minh thì không thêm khoá
- Đường lùi: Xoá khoá autoCompactWindow khỏi .claude/settings.json

### D-614 · 2026-11-26T07:57:57+00:00 · Luật merge PR theo yêu cầu chủ dự án 2026-11-26 (merge từ nhỏ lên lớn theo số PR, bỏ draft, main chỉ gộp vào PR nhỏ nhất để giải xung đột rồi chờ merge) — cơ chế nào cho khung và dự án đích

- Phương án: (1) Hàng FIFO theo số PR do khung tự làm: một cổng chung xt_merge_queue.gate trong merge-check/pr next/merge-watch/steward; chỉ PR đầu hàng được update/merge, PR khác wait 'chờ tới lượt'; PR nháp, đỏ, cần người, ngoại lệ cứng, chồng nhánh hoặc kẹt quá 120 phút thì ra hàng; khoá merge_queue đọc ở xt.yaml nhánh đích, mặc định fifo; đường lùi merge_queue: off · (2) Merge queue gốc của GitHub (ruleset Require merge queue + merge_group) · (3) FIFO tuyệt đối: PR nhỏ nhất đỏ hay chờ người thì cả hàng đứng · (4) Giữ như cũ, chỉ kỷ luật phiên agent
- Chọn: Hàng FIFO theo số PR do khung tự làm: một cổng chung xt_merge_queue.gate trong merge-check/pr next/merge-watch/steward; chỉ PR đầu hàng được update/merge, PR khác wait 'chờ tới lượt'; PR nháp, đỏ, cần người, ngoại lệ cứng, chồng nhánh hoặc kẹt quá 120 phút thì ra hàng; khoá merge_queue đọc ở xt.yaml nhánh đích, mặc định fifo; đường lùi merge_queue: off
- Lý do (tiêu chí chất lượng cuối): Đúng ý chủ dự án và an toàn: guard tự chặn merge chen qua MERGE_INELIGIBLE, ghim head giữ nguyên (ADR-0036); merge queue gốc không dùng được vì chủ repo là tài khoản User, PUT merge ghim head không hỗ trợ queue và queue gốc xếp theo lúc vào hàng chứ không theo số; FIFO tuyệt đối làm hotel-manager và x-shop đứng khoảng 10 ngày vì PR đỏ treo từ 16/11; đo hôm nay 13 lượt update-branch thừa trên 8 PR (khoảng 1 390 phút-job), hàng FIFO giảm N(N+1)/2 lượt CI về N
- Đường lùi: Commit merge_queue: off vào xt.yaml nhánh đích; hoặc hoàn nguyên các PR ADR-0105

### D-615 · 2026-11-26T09:58:25+00:00 · Chủ dự án 2026-11-26 yêu cầu lập PLAN bù ba chỗ hở khi đối chiếu khung với một yêu cầu site giới thiệu công ty (Figma, animation, admin tin tức, SEO/Index, bảo mật, bàn giao): (a) không có gói site + CMS, (b) thiếu mục kiểm SEO kỹ thuật JSON-LD/sitemap/Search Console, (c) không có bước duyệt thiết kế trước khi code. Phạm vi và thứ tự nào?

- Phương án: (1) Ba lát theo rủi ro tăng dần: SEO kỹ thuật (chỉ tài liệu + test) → bước duyệt thiết kế và hợp đồng bàn giao file thiết kế (khung không sinh file Figma) → gói site-cms-ts mở bằng nghiên cứu + ADR rồi mới viết mã; pilot cuối bằng chính yêu cầu mẫu · (2) Làm gói site-cms-ts trước vì là chỗ hở lớn nhất, gộp SEO và duyệt thiết kế vào gói · (3) Chỉ bổ sung tài liệu (mục kiểm SEO, bước duyệt thiết kế, hướng dẫn chọn CMS), không làm gói
- Chọn: Ba lát theo rủi ro tăng dần: SEO kỹ thuật (chỉ tài liệu + test) → bước duyệt thiết kế và hợp đồng bàn giao file thiết kế (khung không sinh file Figma) → gói site-cms-ts mở bằng nghiên cứu + ADR rồi mới viết mã; pilot cuối bằng chính yêu cầu mẫu
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: mục kiểm SEO và bước duyệt thiết kế áp cho mọi dự án, không chỉ dự án dùng gói — nhốt vào gói (phương án 2) bỏ sót dự án tự chọn stack; gói cần chọn stack từ nguồn sống trước (P2) nên không thể đi đầu. (2) đường lùi: hai lát đầu chỉ tài liệu + test, revert một PR; gói là thư mục riêng theo ADR-0068. (3) bền/test được: gói có nghiệm thu CI + mutants như web-api-ts. Phương án 3 rẻ nhưng để dự án site công ty tiếp tục rơi vào web-api-ts nhiều tenant (sai hồ sơ). Sinh file Figma bị loại: không có API ghi node thiết kế ổn định (chưa xác minh — T-5052 kiểm), khung chỉ định hợp đồng duyệt và bàn giao.
- Đường lùi: Xoá hoặc sửa PLAN-site-cms-2026-11-26.md bằng PR; chưa có mã. Khi gói đã merge: gỡ thư mục packs/site-cms-ts + workflow, dự án đích đã cài giữ starter (của dự án).

### D-617 · 2026-11-26T10:25:01+00:00 · Vá mặc định lệch khi khung nhận site giới thiệu công ty có admin tin tức (chủ dự án 2026-11-26: 'phân tích rồi chọn đúng tiêu chuẩn phù hợp'). Đo bằng compose: /factory --new luôn dùng gói web-api-ts (nhiều tenant); bảng hồ sơ đẩy site có đăng nhập biên tập về web-app (SEO PRF-WEB-012 chỉ SHOULD); ở S/M không mục sàn nào bắt MFA admin, chống brute force, lọc HTML biên tập; UX-VISUAL-001 dẫn WCAG 2.3.3 như thể bắt buộc trong khi đó là AAA. Mức nào cho sàn quản trị?

- Phương án: (1) Sàn theo ASVS 5.0: mục hồ sơ static-site MUST (mọi quy mô) cho phần ASVS L1 của ranh giới quản trị — CSRF 3.5.x, brute force 6.3.1, không tài khoản mặc định 6.3.2, lọc HTML biên tập 1.3.1, truy vấn tham số hoá 1.2.4; mục MUST@M cho phần L2 — MFA 6.3.3, hết hạn phiên 7.3.1/7.3.2; web-app thêm MUST@M MFA + phiên cho tài khoản quản trị; factory chọn gói theo profiles; sửa trích dẫn UX-VISUAL-001 ghi rõ AAA và lý do khung chặt hơn · (2) Mọi mục (cả MFA, phiên) MUST ở mọi quy mô · (3) Không thêm mục sàn; dựa vào --feature auth và ADR-0030
- Chọn: Sàn theo ASVS 5.0: mục hồ sơ static-site MUST (mọi quy mô) cho phần ASVS L1 của ranh giới quản trị — CSRF 3.5.x, brute force 6.3.1, không tài khoản mặc định 6.3.2, lọc HTML biên tập 1.3.1, truy vấn tham số hoá 1.2.4; mục MUST@M cho phần L2 — MFA 6.3.3, hết hạn phiên 7.3.1/7.3.2; web-app thêm MUST@M MFA + phiên cho tài khoản quản trị; factory chọn gói theo profiles; sửa trích dẫn UX-VISUAL-001 ghi rõ AAA và lý do khung chặt hơn
- Lý do (tiêu chí chất lượng cuối): (1) đúng: mức bám nguyên văn ASVS 5.0 (L1 là mức tối thiểu cho mọi app ra Internet; MFA và timeout phiên là L2) — phương án 2 ép L2 lên MVP S trái chuẩn, phương án 3 sai vì ADR-0030 chỉ nâng ở M, S vẫn trống và trần MAX_ESSENTIAL của authn-authz đã đủ 4; /complete ghép lại M trước khi phát hành nên MFA thành MUST đúng lúc có người dùng thật. (2) đường lùi: mục mới, ID mới, không đổi ID cũ; revert một PR. (3) không chép luật: mục hồ sơ trỏ về nhà SEC-WEB-007, BE-AUTH-003/005/013. UX-VISUAL-001 giữ MUST (cách hiểu chặt hơn, tiêu chí 1) nhưng ghi đúng mức AAA. Nguồn: ASVS v5.0.0 5.0/en (đọc 2026-11-26), NIST SP 800-63B-4 final, WCAG 2.2, Google Search Central.
- Đường lùi: Revert PR fix/site-defaults; mục PRF-STATIC-018/019, PRF-WEB-020 bị gỡ thì đánh MAY + Ngừng dùng theo conventions (không tái dùng ID).

### D-619 · 2026-11-26T14:17:14+00:00 · Chủ dự án 2026-11-26 duyệt quy trình cho dự án làm cho khách: chào giá trước G0, và khách duyệt thiết kế (Figma/Penpot) là điểm dừng bắt buộc trước khi code UI. Cơ chế nào để máy chặn được?

- Phương án: (1) Sổ riêng docs/autopilot/DESIGN.json (sổ bằng chứng của guard); lệnh xt.py stage design-submit/design-reopen/design-check; duyệt bằng xt.py stage approve --design --sha --note — luôn chỉ người (guard chặn mọi stage approve có cờ ngoài --sha/--note, đã thử bằng payload giả 2026-11-26; xt.py từ chối phiên agent); loop next/record chặn task (ui: yes) khi PROJECT.md khai 'Duyệt thiết kế: khách' mà bản thiết kế mới nhất chưa duyệt; logic ở module mới xt_design.py, nới trần dòng xt.py qua ADR · (2) Gắn sự kiện thiết kế vào sổ giai đoạn STAGE.json · (3) Chỉ tài liệu + loop defer, không máy chặn
- Chọn: Sổ riêng docs/autopilot/DESIGN.json (sổ bằng chứng của guard); lệnh xt.py stage design-submit/design-reopen/design-check; duyệt bằng xt.py stage approve --design --sha --note — luôn chỉ người (guard chặn mọi stage approve có cờ ngoài --sha/--note, đã thử bằng payload giả 2026-11-26; xt.py từ chối phiên agent); loop next/record chặn task (ui: yes) khi PROJECT.md khai 'Duyệt thiết kế: khách' mà bản thiết kế mới nhất chưa duyệt; logic ở module mới xt_design.py, nới trần dòng xt.py qua ADR
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: duyệt của khách là việc người theo định nghĩa — phương án 2 cho agent tự duyệt khi stage_approval: agent và phải sửa bộ phát lại lịch sử sổ giai đoạn; phương án 3 trái P1, agent tự viết tệp duyệt được. Figma không có trạng thái duyệt đọc được qua REST (Dev Mode status chỉ là nhãn, không người duyệt — đọc 2026-11-26) nên bằng chứng duyệt phải ở sổ của khung. (2) đường lùi: dự án không khai 'Duyệt thiết kế: khách' không đổi gì. (3) dùng lại lớp chặn của ADR-0058, guard chỉ thêm tên sổ vào EVIDENCE_LEDGERS.
- Đường lùi: Revert PR; dự án đang khai 'Duyệt thiết kế: khách' bỏ dòng đó hoặc chuyển 'không'; DESIGN.json giữ làm hồ sơ.

### D-620 · 2026-11-26T15:43:35+00:00 · Gắn lời khách duyệt thiết kế (DESIGN.json) với gì để git revert sổ hay sửa PROJECT.md không mở được khoá task ui?

- Phương án: (1) Hash nội dung SHA-256 của tệp bằng chứng ghi lúc design-submit (evidence_sha256), so với tệp ở cây làm việc; sổ đã có history thì luôn coi là khai khách · (2) SHA đã duyệt phải là tổ tiên của HEAD và tệp bằng chứng không đổi từ SHA đó tới HEAD (git merge-base/diff) · (3) Tách khai báo khỏi PROJECT.md: chỉ sổ DESIGN.json quyết định có khoá hay không
- Chọn: Hash nội dung SHA-256 của tệp bằng chứng ghi lúc design-submit (evidence_sha256), so với tệp ở cây làm việc; sổ đã có history thì luôn coi là khai khách
- Lý do (tiêu chí chất lượng cuối): Tổ tiên SHA khoá oan sau merge squash/rebase và clone nông (đã đo trên PR 843) và cần git lúc đọc; hash nội dung chịu được các thao tác đó mà vẫn bắt revert sổ, sửa/xoá/symlink mockup; tách khỏi PROJECT.md đổi giao ước ADR-0106 cho mọi dự án, còn coi sổ có history là khai khách vá đúng lỗ với ít thay đổi nhất
- Đường lùi: Revert PR; bản cũ so `submitted` nguyên khối nên sổ có evidence_sha256 thành hỏng — người xoá DESIGN.json bằng commit rồi agent trình lại

### D-622 · 2026-11-26T22:24:06+00:00 · Nợ 6 của review PR 844 (ADR-0106): (a) luật guard AUD-SEC-498 chỉ nhận import xt, chưa nhận import xt_design, nên script trình thông dịch nạp xt_design.approve trong tiến trình lọt guard; (b) dòng khai Duyệt thiết kế chỉ đọc ở cây làm việc, nên sửa thành không sau khi đã design-submit thì mở khoá được. Sửa thế nào, ở mức nào?

- Phương án: (1) (a) nhận cả xt_design ở _xt_imports và XT_INPROC_NAME_RE bằng sửa tại chỗ (không thêm dòng guard.py, không nới trần); (b) khi docs/autopilot/DESIGN.json tồn tại (kể cả hỏng, rỗng) thì dự án coi là khách bất kể PROJECT.md; ghi ADR-0108 thay các giới hạn tương ứng của ADR-0106 · (2) Như phương án 1 nhưng (b) còn đòi PROJECT.md ở nhánh chính của remote cũng khai khách (như ADR-0069), tức đọc PROJECT.md từ origin/main bằng git show · (3) Không sửa mã, chỉ giữ nguyên giới hạn đã ghi ở ADR-0106
- Chọn: (a) nhận cả xt_design ở _xt_imports và XT_INPROC_NAME_RE bằng sửa tại chỗ (không thêm dòng guard.py, không nới trần); (b) khi docs/autopilot/DESIGN.json tồn tại (kể cả hỏng, rỗng) thì dự án coi là khách bất kể PROJECT.md; ghi ADR-0108 thay các giới hạn tương ứng của ADR-0106
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: (a) cùng hiệu ứng duyệt thay khách mà guard đã chặn cho import xt; sửa tại chỗ giữ trần dòng guard.py; (b) đóng đúng lỗ reviewer tái hiện (sửa PROJECT.md chưa commit thành không khi đang chờ duyệt) mà không phụ thuộc mạng hay remote. Phương án 2 mạnh hơn nhưng phụ thuộc git remote, tăng bề mặt lỗi (offline, clone nông, worktree) — để sau nếu có số liệu; phương án 3 để hở lỗ đã tái hiện. (2) đường lùi: hai sửa nhỏ độc lập, revert một PR; không đổi ID. (3) kiểm được bằng test; không thêm phụ thuộc.
- Đường lùi: Revert PR; luật guard và declared() về như ADR-0106; ADR-0108 đổi trạng thái thành Bị thay.

### D-623 · 2026-11-27T00:38:21+00:00 · Bậc model tối đa của reviewer-alt: opus trở xuống hay được dùng bậc top?

- Phương án: (1) reviewer-alt chỉ opus trở xuống, trần effort high · (2) reviewer-alt được dùng bậc top (fable) khi chủ bật
- Chọn: reviewer-alt chỉ opus trở xuống, trần effort high
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-11-26 (research unified-upgrade-plan §12.4), ghi sổ ngày 2026-11-27: giữ chi phí review thấp; ưu tiên tiêu chí (3) bền, đơn giản. Đính chính 2026-11-27 (rà lại PR 846): câu trước đây "người viết opus vẫn có reviewer cùng họ effort cao hơn khi cần" chỉ đúng khi effort người viết ≤ medium — với trần high, reviewer opus/high không cao hơn người viết opus effort ≥ high hay người viết bậc top; tuyến xử lý ở D-625.
- Đường lùi: Đổi lại khung reviewer-alt và LOOP-ORCH-019 theo bậc top; ghi D-NNN mới.

### D-624 · 2026-11-27T00:46:02+00:00 · Gói site-cms-ts: dùng stack nào cho site giới thiệu công ty có admin tin tức, SEO, bảo mật?

- Phương án: (1) Astro (tĩnh) + Decap CMS (lưu vào git, đăng nhập OAuth của git host) · (2) Payload CMS + Next.js (một ứng dụng, Postgres) · (3) Astro + admin tự viết (Node + Postgres)
- Chọn: Astro (tĩnh) + Decap CMS (lưu vào git, đăng nhập OAuth của git host)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn: site tĩnh không có CSDL/phiên người dùng, bề mặt tấn công nhỏ nhất, CSP bằng hash không buộc render động; Payload có 8 advisory critical từ 2025 (SQLi, RCE) và MFA lõi chưa xác minh, Next.js CSP nonce tắt SSG/ISR; admin tự viết tự gánh CSRF/MFA/XSS rich text. (2) đường lùi: nội dung là tệp trong git nên chuyển sang Payload/Ghost sau không mất dữ liệu. (3) MFA admin (ASVS 6.3.3) giao cho git host (bắt buộc 2FA ở tổ chức) — không ứng viên CMS nào có TOTP gốc đã xác minh. Cái giá: người soạn tin cần tài khoản git host và proxy OAuth tự host; ghi ở ADR-0109.
- Đường lùi: Đổi sang Payload (Postgres, MFA bằng plugin hoặc proxy xác thực) bằng ADR mới; nội dung Markdown/JSON trong git nhập lại được.

### D-625 · 2026-11-27T02:12:03+00:00 · Với trần reviewer opus/high (D-623), diff thuộc lớp bắt buộc review (guard, hook, workflow, ngoại lệ cứng — ADR-0095, ADR-0062) lấy review sạch hợp lệ bằng đường nào khi người viết là executor-deep (opus/high) hoặc phiên chính (opus tới xhigh, hay bậc top)?

- Phương án: (1) Hạ bậc phía người viết cho lớp bắt buộc review: mặc định giao executor (sonnet); việc khó gọi executor-deep với effort medium theo lần gọi và khai đúng author-effort; phiên chính không tự viết diff lớp này. Diff tầng sâu ở effort cao vẫn được rà nhưng ghi inconclusive và không merge qua đường review · (2) Bỏ trần high cho reviewer-alt (giữ effort max như hiện tại) để giữ luật reviewer cao hơn người viết · (3) Nới luật D-161: reviewer cùng họ cùng effort, context độc lập, được ghi clean · (4) Reviewer khác nhà cung cấp cho diff tầng sâu
- Chọn: Hạ bậc phía người viết cho lớp bắt buộc review: mặc định giao executor (sonnet); việc khó gọi executor-deep với effort medium theo lần gọi và khai đúng author-effort; phiên chính không tự viết diff lớp này. Diff tầng sâu ở effort cao vẫn được rà nhưng ghi inconclusive và không merge qua đường review
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn, cách hiểu chặt hơn: giữ nguyên cả hai quyết định của chủ dự án (D-161 reviewer cao hơn người viết; D-623 trần opus/high) và không nới cổng nào. Phương án 2 trái D-623; phương án 3 nới luật review; phương án 4 chưa dùng được vì bảng bậc ngoài Anthropic còn verified false. Cái giá: mã khó nhất do bậc thấp hơn hoặc effort thấp hơn viết — bù bằng phiên chính viết đặc tả và ca kiểm trước, reviewer opus/high rà cả PR; đo lại bằng bộ đánh giá G10. (2) đường lùi: chỉ là quy ước định tuyến trong ADR và skill review, đổi bằng ADR mới.
- Đường lùi: ADR mới thay tuyến: bật reviewer khác nhà cung cấp khi bảng bậc được xác minh, hoặc chủ dự án nâng trần effort reviewer.

### D-626 · 2026-11-27T02:12:03+00:00 · Duyệt bản hợp nhất Revision 4 của kế hoạch nâng cấp (research unified-upgrade-plan §0) và PLAN-upgrade-2026-11-27: phạm vi và thứ tự nào?

- Phương án: (1) Một lịch duy nhất ở §0.5 thay §6/§12.6/§23/§35; thu hẹp Code Intelligence thành mở rộng xt_guard_profile và xt.py context, không cache bền, so A/B/C có ngưỡng dừng; đăng ký task mới cho việc chưa có nhà; đợt 0 sổ + chính sách review + hạn 02/12, rồi guard, rồi giải phóng trần xt.py · (2) Giữ nguyên ba lớp Revision 1–3 và triển khai theo §35 R0–R6 · (3) Viết lại toàn bộ tài liệu thành một bản mới, bỏ phần lịch sử
- Chọn: Một lịch duy nhất ở §0.5 thay §6/§12.6/§23/§35; thu hẹp Code Intelligence thành mở rộng xt_guard_profile và xt.py context, không cache bền, so A/B/C có ngưỡng dừng; đăng ký task mới cho việc chưa có nhà; đợt 0 sổ + chính sách review + hạn 02/12, rồi guard, rồi giải phóng trần xt.py
- Lý do (tiêu chí chất lượng cuối): Ba reviewer độc lập đối chiếu main be1bf6b4 tìm 4 lỗi chặn: bốn bảng lịch mâu thuẫn và ba câu cùng tự nhận thắng; xt_code_index trùng xt_guard_profile --closure, xt.py context, test-select và trái chính §30.1; lối ghi nợ review không trả được dưới trần high; nhiều việc thiếu ID và lệnh kiểm. Phương án 2 để nguyên các lỗi đó; phương án 3 mất số đo và nguồn đã kiểm, rủi ro sai mới cao. Tiêu chí (3) bền, đơn giản, theo chuẩn một chủ đề một nhà.
- Đường lùi: Revert PR; các bảng lịch cũ còn nguyên trong tài liệu làm lịch sử.

### D-627 · 2026-11-27T02:29:44+00:00 · executor-deep (opus) chạy effort nào để diff việc khó có review sạch hợp lệ dưới trần reviewer opus/high (D-623, D-625)?

- Phương án: (1) Mặc định của vai là effort medium (frontmatter executor-deep và gương Codex); việc khó giao executor-deep opus/medium, reviewer opus/high rà · (2) Giữ frontmatter effort high, hạ xuống medium bằng tham số từng lần gọi · (3) Giữ effort high; diff tầng sâu luôn inconclusive
- Chọn: Mặc định của vai là effort medium (frontmatter executor-deep và gương Codex); việc khó giao executor-deep opus/medium, reviewer opus/high rà
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chỉ đạo 2026-11-27: việc khó gọi executor-deep opus ở effort medium. Đặt ở frontmatter vì đó là mặc định máy kiểm được bằng test và doctor, không phụ thuộc người gọi nhớ truyền tham số; cặp opus/medium viết, opus/high rà hợp lệ theo luật reviewer cao hơn người viết (D-161) mà không nới cổng. Phương án 2 dễ quên và lời khai author-effort lệch thực tế; phương án 3 làm lớp bắt buộc review không merge được.
- Đường lùi: Đổi frontmatter về high bằng D-NNN mới khi trần effort reviewer được nâng hoặc bộ đánh giá G10 cho thấy medium tụt chất lượng.

### D-628 · 2026-11-27T05:15:33+00:00 · autoCompactWindow 400000 ở .claude/settings.json (T-5040, D-613): dự án đích nhận khoá này khi cài mới trước khi có số đo preTokens và tỉ lệ Gate xanh. Xử lý thế nào?

- Phương án: (1) Chấp nhận ở repo khung; lọc khoá khỏi bản chép sang đích ở install.py (task mới T-5080) cho tới khi đo xong; khoá việc cắt bản T-5079 chờ T-5080 · (2) Chấp nhận cả ở đích như hiện tại (install.py chép nguyên settings) · (3) Bỏ khoá khỏi .claude/settings.json của khung, chỉ ghi khuyến nghị trong tài liệu
- Chọn: Chấp nhận ở repo khung; lọc khoá khỏi bản chép sang đích ở install.py (task mới T-5080) cho tới khi đo xong; khoá việc cắt bản T-5079 chờ T-5080
- Lý do (tiêu chí chất lượng cuối): D-613 và LOOP-CTX-016 đều đặt điều kiện đo trước khi mang sang dự án đích; reviewer độc lập xếp việc này là 🟠 vì subagent không tự quyết định phạm vi. Tiêu chí (1) cách hiểu chặt hơn: khung dùng thử nén sớm ở chính repo khung (đo được ngay), đích không nhận cho tới khi có số. Phương án 2 bỏ điều kiện của D-613; phương án 3 mất khả năng đo ở repo khung. (2) đường lùi: lọc là một khoá trong install.py, gỡ bằng một PR. Cái giá: một task nhỏ chạm install.py và việc cắt bản phụ thuộc nó.
- Đường lùi: Bỏ lọc khi D-613 được đo đạt (preTokens, tỉ lệ Gate xanh lần đầu), ghi D-NNN mới.

### D-629 · 2026-11-27T08:24:14+00:00 · Giới hạn CPU cho việc nặng (cổng commit, test song song, vi sai) khi nhiều việc chạy cùng lúc ở khung và dự án đích: cơ chế nào, tham số tính thế nào?

- Phương án: (1) Khay dùng chung theo máy: mọi tham số suy ra từ số nhân (dành phần nhân cho hook và phiên tương tác, số việc nặng tối đa theo nhân, mỗi việc nhận phần chia của số nhân còn lại theo số việc đang chạy nhưng có sàn và trần; việc của PR đầu hàng ưu tiên bằng nice); mô-đun stdlib dùng chung gọi từ dev-task.sh và lệnh test của xt.yaml; mọi tham số ghi đè được bằng biến môi trường, tắt được · (2) Con số cố định cho máy 14 nhân (dành 2, 3 việc, mỗi việc 4) · (3) Chỉ cgroup/systemd-run ở máy người dùng (ngoài kho mã) · (4) Giữ nguyên: mỗi tiến trình tự lấy số nhân của máy
- Chọn: Khay dùng chung theo máy: mọi tham số suy ra từ số nhân (dành phần nhân cho hook và phiên tương tác, số việc nặng tối đa theo nhân, mỗi việc nhận phần chia của số nhân còn lại theo số việc đang chạy nhưng có sàn và trần; việc của PR đầu hàng ưu tiên bằng nice); mô-đun stdlib dùng chung gọi từ dev-task.sh và lệnh test của xt.yaml; mọi tham số ghi đè được bằng biến môi trường, tắt được
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chỉ đạo 2026-11-27: làm theo hướng tốt nhất, áp dụng tổng quát max core chứ không con số cụ thể, cho cả khung và dự án đích. Tiêu chí (1) đúng/an toàn: tải cao làm hook, guard và phiên tương tác chậm (đã thấy tải 12–13 trên 14 nhân khi nhiều gate chạy cùng lúc); dành phần nhân cho chúng là phòng ngừa rẻ. (2) đường lùi: một mô-đun nhỏ và hai chỗ gọi, tắt bằng biến môi trường. (3) bền/đơn giản/theo chuẩn: công thức theo số nhân chạy được trên máy 2 nhân lẫn 64 nhân; stdlib; chia theo số việc đang chạy nhưng không lãng phí nhân rảnh (một việc chạy một mình được dùng phần lớn máy). Phương án 2 hỏng khi đổi máy; phương án 3 ngoài kho nên dự án đích không nhận; phương án 4 giữ tình trạng tranh nhau. Giới hạn đã biết: chia theo số việc không theo lượng cần; chỉ ràng buộc tiến trình khởi chạy qua mô-đun; BASE-GATE-005: không thêm ngưỡng thời gian cứng.
- Đường lùi: Gỡ mô-đun và hai chỗ gọi, về mặc định cũ; hoặc đặt biến tắt ở dự án đích.

### D-630 · 2026-11-27T08:57:45+00:00 · T-5082: ngoài khay (số việc nặng tối đa theo số nhân), có thêm cổng nhận việc theo tải CPU thật không, và ngưỡng mặc định?

- Phương án: (1) Có: cổng nhận việc theo áp lực CPU (PSI some avg10 làm tín hiệu chính, dự phòng loadavg 1 phút chia số nhân); không nhận việc mới khi áp lực vượt ngưỡng cao 85 % của mức bão hoà, nhận lại khi xuống dưới ngưỡng thấp (trễ); việc bị từ chối xếp hàng thử lại có lùi dần, không bỏ; luôn nhận việc nếu chưa có việc nặng nào đăng ký và luôn nhận việc của PR đầu hàng đợi; không hạn thời gian cứng · (2) Có, ngưỡng mặc định 80 % · (3) Có, ngưỡng mặc định 90 % · (4) Không: chỉ đếm khay theo số nhân
- Chọn: Có: cổng nhận việc theo áp lực CPU (PSI some avg10 làm tín hiệu chính, dự phòng loadavg 1 phút chia số nhân); không nhận việc mới khi áp lực vượt ngưỡng cao 85 % của mức bão hoà, nhận lại khi xuống dưới ngưỡng thấp (trễ); việc bị từ chối xếp hàng thử lại có lùi dần, không bỏ; luôn nhận việc nếu chưa có việc nặng nào đăng ký và luôn nhận việc của PR đầu hàng đợi; không hạn thời gian cứng
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-11-27: đồng ý lớp cổng theo tải, mặc định 85 %. Tiêu chí (1): đếm khay chặn tức thì nhưng không thấy tiến trình ngoài khung (trình duyệt, build khác) làm máy bão hoà; cổng theo tải chặn dựa trên tải thật nên hook, guard và phiên tương tác không bị đói nhân. 85 % là điểm xuất phát giữa 80 và 90 % do chủ chọn, chưa đo: ghi ADR và đo PSI trên máy 14 nhân khi chạy một gate đầy đủ để hiệu chỉnh. (2) đường lùi: tắt bằng XT_CPU_SHARE=off hoặc đặt ngưỡng; một mô-đun. (3) PSI đo việc phải chờ nhân chứ không phải % (không bị đánh lừa khi chờ I/O), dự phòng loadavg/n khi không có PSI; hai ngưỡng có trễ để không dao động; chờ chứ không bỏ việc; BASE-GATE-005: chờ có lùi dần, không đặt hạn thời gian cứng. Giới hạn đã biết: PSI/loadavg đo trễ nên khay vẫn cần; ngưỡng ngoài kho (cgroup) là cấu hình máy.
- Đường lùi: Bỏ lớp cổng tải (giữ khay) hoặc đặt XT_CPU_SHARE=off; ghi D-NNN mới nếu đổi ngưỡng mặc định sau khi đo.

### D-631 · 2026-11-27T11:44:37+00:00 · T-5082 nên tính worker theo số việc hay theo lease đã cấp?

- Phương án: (1) Tính lại theo số việc như ADR-0112 · (2) Trừ ngân sách đã giữ dưới khoá, dùng XT_JOBS làm trần
- Chọn: Trừ ngân sách đã giữ dưới khoá, dùng XT_JOBS làm trần
- Lý do (tiêu chí chất lượng cuối): Hai gate trên môi trường 9 CPU được cấp 5 + 3 worker và chồng một CPU với công thức cũ. Cấp theo lease cho 5 + 2, khớp ngân sách 7 và không chồng affinity.
- Đường lùi: Đặt XT_CPU_SHARE=off để dùng lại đường chạy trước khi bật điều phối.

### D-633 · 2026-11-27T13:50:36+00:00 · T-5082 (review #865, 🟠2): slots/XT_CPU_SLOTS không bảo đảm số việc nặng cùng lúc vì worker_budget cấp ceil(2u/3) cho việc đầu — sửa mã hay sửa tài liệu?

- Phương án: (1) A: giữ mã worker_budget, sửa tài liệu: mặc định tối đa 2 việc nặng (việc đầu ceil(2u/3), việc sau phần còn lại), slots là trần trên không bảo đảm đạt; mở nợ 🟠 hành vi slots · (2) B: cho việc đầu cấp tối đa usable//slots để đạt đúng slots việc cùng lúc (đổi hành vi, giảm tốc việc đơn lẻ)
- Chọn: A: giữ mã worker_budget, sửa tài liệu: mặc định tối đa 2 việc nặng (việc đầu ceil(2u/3), việc sau phần còn lại), slots là trần trên không bảo đảm đạt; mở nợ 🟠 hành vi slots
- Lý do (tiêu chí chất lượng cuối): Giữ đường lùi và không đổi hành vi đã đo ở ADR-0113 (8+4 trên 14 CPU); sai lệch tài liệu là lỗi đúng-sai cần sửa ngay, còn đổi chính sách cấp là quyết định riêng cần số đo; B làm chậm việc đơn lẻ khi máy rảnh
- Đường lùi: Đổi sang B bằng quyết định mới thay D này: sửa worker_budget và test, cập nhật lại ADR-0113 và tài liệu

### D-634 · 2026-11-27T14:45:56+00:00 · Gán bậc model cho agent Codex và xác thực dấu review thế nào?

- Phương án: (1) Dùng bảng vai ADR-0098 cho gương khung và so bậc theo ID đã đối chiếu trong Codex CLI · (2) Để agent kế thừa model phiên và chỉ so effort
- Chọn: Dùng bảng vai ADR-0098 cho gương khung và so bậc theo ID đã đối chiếu trong Codex CLI
- Lý do (tiêu chí chất lượng cuối): Giữ tuyến ADR-0110, reviewer luôn high và cao hơn executor thường. Executor sâu chỉ nhận clean khi effort thấp hơn reviewer. Các dự án đích vẫn chọn dùng model ghim qua cờ cài.
- Đường lùi: Revert commit để gương khung trở lại model kế thừa và khôi phục cách so cũ.

### D-635 · 2026-11-27T14:50:17+00:00 · Giữ lease T-5082 khi dừng shell của workload bằng tín hiệu ra sao?

- Phương án: (1) Quản lý nhóm tiến trình riêng ở Linux và giữ lease tới khi nhóm dừng sau tín hiệu · (2) Giữ chuyển tín hiệu tới tiến trình con trực tiếp và chấp nhận tiến trình cháu còn chạy ngoài ngân sách
- Chọn: Quản lý nhóm tiến trình riêng ở Linux và giữ lease tới khi nhóm dừng sau tín hiệu
- Lý do (tiêu chí chất lượng cuối): Giữ kế toán CPU và RAM khi huỷ các tác vụ shell. Dùng nhóm phiên trong phạm vi khay Linux có procfs, giữ đường chạy trực tiếp trên hệ khác và khi khay tắt.
- Đường lùi: Revert lát sửa vòng đời nhóm tiến trình và mở lại AUD-HAR-580.

### D-636 · 2026-11-27T14:52:02+00:00 · Có đổi XT_CPU_SLOTS từ trần thành mục tiêu số việc đồng thời của T-5082 không?

- Phương án: (1) Giữ XT_CPU_SLOTS là trần và XT_JOBS là cách dành chỗ cho thêm việc khi workload phù hợp · (2) Giới hạn việc đầu theo usable chia slots để dành trước CPU cho việc chưa đến
- Chọn: Giữ XT_CPU_SLOTS là trần và XT_JOBS là cách dành chỗ cho thêm việc khi workload phù hợp
- Lý do (tiêu chí chất lượng cuối): Giữ hành vi đã kiểm ở #865. Trên 14 CPU, lịch 8 + 4 tận dụng hết 12 CPU, lịch 4 + 4 + 4 dùng được khi các việc tự khai XT_JOBS=4. Đổi mặc định sẽ hạ phần cấp khi chỉ có một việc từ 8 xuống 4; chưa có số đo workload thật trên WSL2 để biện minh.
- Đường lùi: Xét lại nếu số đo workload trên WSL2 cho thấy giảm thời gian hoàn thành nhiều việc mà vẫn đáp ứng độ trễ của gate đi đầu.

### D-637 · 2026-11-27T16:09:17+00:00 · Chuyển danh tính tạo tag của T-4007 thế nào để triển khai ruleset mà vẫn giữ hợp đồng bản cài?

- Phương án: (1) Cho workflow dùng GitHub App theo cấu hình repo, lỗi rõ khi đã bật App nhưng không cấp được token; giữ đường đang dùng ở repo chưa bật · (2) Thay ngay toàn bộ đường tạo tag bằng GitHub App bắt buộc trên khung và mọi dự án đích
- Chọn: Cho workflow dùng GitHub App theo cấu hình repo, lỗi rõ khi đã bật App nhưng không cấp được token; giữ đường đang dùng ở repo chưa bật
- Lý do (tiêu chí chất lượng cuối): Ruleset chỉ cho một App tạo tag. Cần chuẩn bị và diễn tập App trên đúng repo trước khi áp luật live, đồng thời bản cài cũ chưa có App vẫn cần đi qua đúng cổng release hiện hành.
- Đường lùi: Trước khi áp ruleset có thể bỏ biến Client ID để trở về đường cũ. Sau khi áp ruleset, thay hoặc khôi phục App được phép cùng lúc với cấu hình workflow.

### D-638 · 2026-11-27T17:03:59+00:00 · Thứ tự xử lý audit delta của X-Templates ở mốc 60681783?

- Phương án: (1) Tách từng lỗi có ca tái hiện tiến hành song song cục bộ theo phạm vi; merge qua hàng đợi, làm lại audit và cổng ký · (2) Gộp thay đổi installer, khay CPU, cổng kiểm và CI vào một PR
- Chọn: Tách từng lỗi có ca tái hiện tiến hành song song cục bộ theo phạm vi; merge qua hàng đợi, làm lại audit và cổng ký
- Lý do (tiêu chí chất lượng cuối): Mỗi sửa có Gate và đường lùi riêng; giữ quyền live và số đo môi trường ở các task phụ thuộc, không trộn chúng vào sửa mã
- Đường lùi: Revert từng PR nếu hồi quy; mở lại đúng hàng audit và chạy lại Gate của lát đó

### D-640 · 2026-11-27T18:35:52+00:00 · Khép hai phát hiện tái hiện độc lập trong audit bổ sung ở feb86abd thế nào?

- Phương án: (1) Ghi hai mục mở. Sửa theo từng PR có ca hồi quy trong luồng CLI và API. · (2) Gộp hai sửa vào bản reflow đang kiểm.
- Chọn: Ghi hai mục mở. Sửa theo từng PR có ca hồi quy trong luồng CLI và API.
- Lý do (tiêu chí chất lượng cuối): Mỗi lỗi nằm ở một luồng riêng. Ca hồi quy chạy được trên Git scratch, không cần chạm GitHub thật, và có thể xác định chính xác thay đổi khi một cổng đỏ.
- Đường lùi: Hoàn nguyên từng PR riêng và mở lại đúng hàng audit.

### D-641 · 2026-11-27T20:08:01+00:00 · Xử lý cổng ac-trace xanh khi thiếu test cho AC trong Markdown thế nào?

- Phương án: (1) Đăng ký lỗi chặn release và sửa parser cùng bảng AC–scenario trong mẫu SPEC · (2) Ghi nhận dạng Markdown ngoài phạm vi của cổng
- Chọn: Đăng ký lỗi chặn release và sửa parser cùng bảng AC–scenario trong mẫu SPEC
- Lý do (tiêu chí chất lượng cuối): Hai lần chạy độc lập trên 75eb07cd đều thấy cùng một tiêu chí thiếu test bị bỏ qua khi đặt trong code span hợp lệ. Bảng ánh xạ đáp ứng WF-SDD-002/003 và giữ mã kịch bản PM-SPEC-002/004.
- Đường lùi: Hoàn tác PR sửa nếu gây hồi quy và mở lại hàng audit cho tới khi có Gate xanh trên cùng fixture.

### D-642 · 2026-11-27T20:23:24+00:00 · Ghi nhận giấy phép các phụ thuộc verify-render ở mốc 75eb07cd thế nào?

- Phương án: (1) Chấp thuận đúng hai gói MPL-2.0 4.13.0 cho CI và máy dev, lập bảng bốn gói ghim và kiểm bảng theo lockfile · (2) Đổi các gói kiểm tương phản sang thư viện có giấy phép khác
- Chọn: Chấp thuận đúng hai gói MPL-2.0 4.13.0 cho CI và máy dev, lập bảng bốn gói ghim và kiểm bảng theo lockfile
- Lý do (tiêu chí chất lượng cuối): Hai lượt đối chiếu registry và SHA-512 cho cùng metadata. Bốn gói nằm trong devDependencies của verify-render. Quyết định giới hạn phạm vi đó và đáp ứng BASE-DEP-005.
- Đường lùi: Nếu thay phiên bản hoặc cách phân phối, rà lại metadata và ghi quyết định mới. Có thể gỡ gói và cập nhật Gate trước khi đổi phạm vi.

### D-643 · 2026-11-28T13:32:39+00:00 · Duyệt PLAN-harden 2026-11-28 sau xác minh D-638

- Phương án: (1) Dùng tiếp PLAN audit đã xác minh và bổ sung việc trực tiếp · (2) Mở PLAN kế riêng cho nợ audit còn mở và cổng ký
- Chọn: Mở PLAN kế riêng cho nợ audit còn mở và cổng ký
- Lý do (tiêu chí chất lượng cuối): Giữ nguyên bằng chứng đợt D-638, giữ ID đã có, nghiệm thu từng lát và chỉ ký sau audit strict cùng review delta
- Đường lùi: Bỏ PLAN kế và quay lại PLAN D-638 nếu phạm vi audit đổi trước khi mở PR

### D-645 · 2026-11-28T14:45:13+00:00 · Sau audit chi phí ngày 28/11, sửa gì trước để giảm ngữ cảnh và thời gian mà vẫn phát hiện lỗi?

- Phương án: (1) Giới hạn bằng chứng ci-triage sau che dữ liệu, giữ chữ ký đầy đủ và log gốc. Sửa audit delta ở lát riêng để dùng lại diff theo SHA và báo thiếu dữ liệu hoặc đổi harness. · (2) Giảm bộ kiểm hoặc rút PROGRESS và gộp hai lần quét phụ thuộc ngay.
- Chọn: Giới hạn bằng chứng ci-triage sau che dữ liệu, giữ chữ ký đầy đủ và log gốc. Sửa audit delta ở lát riêng để dùng lại diff theo SHA và báo thiếu dữ liệu hoặc đổi harness.
- Lý do (tiêu chí chất lượng cuối): Tái hiện mất nhóm và 26 lần gọi Git cho ba SHA. Mười dòng test dài trả hơn 164 KB ngữ cảnh. Cổng và thông tin chẩn đoán phải tiếp tục phân biệt được lỗi.
- Đường lùi: Hoàn tác riêng từng lát, giữ báo cáo và các ca hồi quy để đối chiếu.

### D-646 · 2026-11-28T14:55:37+00:00 · Làm thế nào giảm thời gian toàn lệnh audit plan sau khi đã bỏ các git diff trùng?

- Phương án: (1) Mỗi lượt audit chỉ dò một lần cho mỗi tên công cụ, dùng cùng kết quả cho mọi nhóm và đo lại toàn lệnh. · (2) Chỉ tối ưu Git hoặc lưu cache công cụ qua nhiều lượt.
- Chọn: Mỗi lượt audit chỉ dò một lần cho mỗi tên công cụ, dùng cùng kết quả cho mọi nhóm và đo lại toàn lệnh.
- Lý do (tiêu chí chất lượng cuối): Đo xen kẽ trên cùng checkout, toàn lệnh khoảng 7 giây. Profile mới ghi 5,8 giây ở 68 lần dò công cụ. Cache trong lượt giữ phân loại nhất quán và vẫn phát hiện công cụ vừa cài ở lượt kế.
- Đường lùi: Hoàn tác riêng thay đổi audit_tools và giữ kết quả đo cùng test danh sách công cụ.

### D-647 · 2026-11-28T16:20:17+00:00 · Cách hoàn thành các bản sửa harness còn kẹt review ở #907?

- Phương án: (1) Giữ dấu inconclusive và chờ reviewer đủ điều kiện cho mã hiện tại · (2) Giao triển khai độc lập từ đặc tả trên main sạch theo tuyến D-625, kiểm toàn bộ cây cuối và giữ lịch sử PR nối tiếp
- Chọn: Giao triển khai độc lập từ đặc tả trên main sạch theo tuyến D-625, kiểm toàn bộ cây cuối và giữ lịch sử PR nối tiếp
- Lý do (tiêu chí chất lượng cuối): Chủ dự án giao tự xử lý và merge tuần tự. PR #891 đã dùng commit hoàn tác khôi phục nguyên cây base rồi tích hợp bản độc lập. So cây Git, Gate và review độc lập ở đúng head cho phép kiểm cả hành vi lẫn tác giả. Các lát sau dùng cùng tuyến và đối chứng nghiệp vụ.
- Đường lùi: Trước merge giữ nhánh và commit cũ để đối chiếu. Khi bản mới chưa đạt thì giữ PR nháp và sửa theo kết quả review và CI.

### D-648 · 2026-11-28T17:09:28+00:00 · Phân loại phần mô-đun của tên đối tượng trong ba API stdlib như thế nào?

- Phương án: (1) Thay toàn bộ quy tắc cũ bằng bộ phân loại tên đối tượng mới. · (2) Giữ quy tắc toàn chuỗi hiện có, thêm nhận diện tiền tố mô-đun đúng cú pháp từng loader.
- Chọn: Giữ quy tắc toàn chuỗi hiện có, thêm nhận diện tiền tố mô-đun đúng cú pháp từng loader.
- Lý do (tiêu chí chất lượng cuối): Review T-5068 xác nhận trên stdlib rằng tên có dấu hai chấm hoặc thành phần thuộc tính vẫn tải mô-đun. Giữ quyết định phòng vệ hiện có và xét phần tên mô-đun một cách bảo thủ khi không thể biết ranh giới mà không import.
- Đường lùi: Hoàn tác riêng phần nhận diện bổ sung và mở lại AUD-HAR-576 nếu hợp đồng API hoặc bộ đối chứng thay đổi.

### D-649 · 2026-11-28T18:00:55+00:00 · Tích hợp và đo hiệu quả eval từ tài liệu đính kèm thế nào?

- Phương án: (1) Dùng số đo và SHA của candidate trong hồ sơ để xác nhận phát hành. · (2) Áp hợp đồng P0 trên main, chạy test thật và giữ tách kết quả cục bộ, CI, môi trường đích.
- Chọn: Áp hợp đồng P0 trên main, chạy test thật và giữ tách kết quả cục bộ, CI, môi trường đích.
- Lý do (tiêu chí chất lượng cuối): Candidate đính kèm không truy cập được theo SHA và quyết định D-647/D-648 trên main thuộc việc khác. Đối chứng tập danh tính và policy độc lập tránh xanh giả. Bộ đo cục bộ dùng stdlib, giới hạn đầu vào và đối chiếu tập hợp.
- Đường lùi: Hoàn tác từng lát checker; giữ khóa nghiệm thu cũ có lịch sử, dùng quy trình amend khi nâng phiên bản thay vì sửa sổ tay.

### D-650 · 2026-11-28T18:36:45+00:00 · Sau khi đối chiếu bản nhận định ngoài ngày 28/11 (lite mode, đa host, MCP/Skills, earned autonomy), nâng cấp khung theo hướng nào trước?

- Phương án: (1) Làm theo lộ trình ba pha của bản nhận định: lite mode mới, init --demo, chuyển skill sang chuẩn, adapter SDK, mức tự chủ mới, control plane. · (2) Chỉ làm phần kiểm lại còn thiếu thật: bước kế sau lệnh cài, trang chọn đường theo cỡ việc, test skill theo chuẩn, gương skill cho Gemini, khối autonomy tư vấn đọc từ sổ lát, mẫu issue, cập nhật ma trận host và adapter OpenCode 2.x.
- Chọn: Chỉ làm phần kiểm lại còn thiếu thật: bước kế sau lệnh cài, trang chọn đường theo cỡ việc, test skill theo chuẩn, gương skill cho Gemini, khối autonomy tư vấn đọc từ sổ lát, mẫu issue, cập nhật ma trận host và adapter OpenCode 2.x.
- Lý do (tiêu chí chất lượng cuối): Đo ở 44ee1f8 cho thấy sáu đề xuất đã có hoặc đã quyết (ADR-0012, 0055, 0064, 0068, 0082, 0093). Chỗ hở thật nằm sau lệnh cài (README 5 dòng, không bước kế), ở việc khung chưa tự kiểm skill và ở thang L0-L4 chưa có máy đọc. Phương án 2 nhỏ, đảo ngược được, không chạm guard.py và xt.py đang sát trần dòng.
- Đường lùi: Mỗi task một PR, hoàn tác riêng; bỏ PLAN-approach-2026-11-28 nếu chủ dự án chọn lộ trình khác.

### D-651 · 2026-11-28T18:36:51+00:00 · Có đưa Skills over MCP, adapter cho OpenAI Agents SDK và LangGraph, control plane, API ghép blueprint và hệ plugin vào lộ trình lúc này không?

- Phương án: (1) Có: làm MCP server phân phối skill và adapter SDK ở pha 1, nền tảng ở pha 2 như bản nhận định đề xuất. · (2) Chưa: giữ skill dạng tệp làm nguồn duy nhất, ghi điều kiện mở lại cho từng mục trong research 2026-11-28 mục 7.2.
- Chọn: Chưa: giữ skill dạng tệp làm nguồn duy nhất, ghi điều kiện mở lại cho từng mục trong research 2026-11-28 mục 7.2.
- Lý do (tiêu chí chất lượng cuối): Tài liệu Claude Code đọc ngày 28/11 ghi MCP skills chưa hỗ trợ ở phiên cloud, claude -p, GitHub Actions và Agent SDK, là các chế độ khung chạy chính; skill MCP bỏ qua hooks và server ngoài connector không được quét. OpenAI Agents SDK và LangGraph không đọc AGENTS.md, SKILL.md hay tệp hook nên không có bề mặt dùng lại. Repo có 15 sao, 0 issue, chưa có người dùng nào chờ nền tảng. Claude Agent SDK đã nạp nguyên .claude theo mặc định.
- Đường lùi: Mở lại từng mục khi điều kiện ở mục 7.2 xảy ra; quyết định này không xoá hay đổi mã nào.

### D-652 · 2026-11-28T18:41:54+00:00 · Chủ dự án hỏi nâng trần PROGRESS.md lên 10 kB hay 100 kB được không; trả lời và làm gì?

- Phương án: (1) Nâng PROGRESS_MAX_BYTES và trần của hook lên 10 240 hoặc 102 400 byte. · (2) Giữ 8 192 byte lúc này; mở task đổi cách nạp: hook SessionStart nạp theo ưu tiên mục và cắt mục Quyết định trước, đo trần bằng ký tự, kèm ADR mới.
- Chọn: Giữ 8 192 byte lúc này; mở task đổi cách nạp: hook SessionStart nạp theo ưu tiên mục và cắt mục Quyết định trước, đo trần bằng ký tự, kèm ADR mới.
- Lý do (tiêu chí chất lượng cuối): Tài liệu hook Claude Code đọc 2026-11-28: additionalContext trần 10 000 ký tự, vượt thì chỉ còn đường dẫn tệp và 2 000 ký tự đầu, không có cấu hình nào nâng. Đã thử 40 960 byte ở ADR-0089 và gây AUD-HAR-461 mức đỏ, ADR-0091 hạ lại. Đo hôm nay: additionalContext 7 989 ký tự, còn 1 811 ký tự tới 9 800 khi vòng tự động tắt; khi khối Autopilot đạt 2 400 ký tự thì ngân sách PROGRESS còn khoảng 6 600 ký tự, thấp hơn 7 294 ký tự hiện có, nên nâng số chỉ làm phần cuối bị cắt nhiều hơn.
- Đường lùi: Không đổi mã ở quyết định này; bỏ T-5120 nếu chủ dự án chọn giữ nguyên cách nạp.

### D-653 · 2026-11-28T20:59:07+00:00 · Nhận bản kế hoạch tối ưu X-Templates ngày 29/11 (18 gói P01-P18, K01-K06) vào lộ trình thế nào?

- Phương án: (1) Đăng ký cả 18 gói thành task mới, chạy theo lịch bốn cửa của bản đề xuất · (2) Gắn gói vào task đã có nhà; chỉ đăng ký mới đối soát, hợp đồng đo SPEC, concurrency CI theo PR, audit danh tính bằng chứng CI và baseline A; gói còn lại giữ điều kiện Revision 4
- Chọn: Gắn gói vào task đã có nhà; chỉ đăng ký mới đối soát, hợp đồng đo SPEC, concurrency CI theo PR, audit danh tính bằng chứng CI và baseline A; gói còn lại giữ điều kiện Revision 4
- Lý do (tiêu chí chất lượng cuối): Đối soát ở d08f4a40: 11 gói đã có T-ID (T-5009-5011, T-5072, T-5113, T-5116, T-5120, T-5213...), đăng ký lại sẽ trùng ID và chép backlog. Revision 4 dòng 107 đã đặt điều kiện cho C17/C16/C21 (cần lịch 11, 12 merge và số đo chi phí thật). Nhận K01, K02, K03, K06; K04 về T-5113, K05 giữ mốc 400K. Năm task mới nhỏ, đảo ngược được, không chạm guard.py và xt.py.
- Đường lùi: Bỏ PLAN-optimize-2026-11-29; các task cũ không đổi

### D-654 · 2026-11-29T01:53:06+00:00 · Cắt 3.37.0 khi T-5041 chưa xong và audit delta 78ad81d..4e2b07a9 còn 11 🟠?

- Phương án: (1) Cắt ngay: sửa 🔴 (AUD-CODE-070, #926), chấp nhận 11 🟠 có hạn 2026-12-31, AUD-HAR-541 giữ mở vì ruleset tag đã active · (2) Chờ T-5041 và sửa hết 11 🟠 rồi mới cắt
- Chọn: Cắt ngay: sửa 🔴 (AUD-CODE-070, #926), chấp nhận 11 🟠 có hạn 2026-12-31, AUD-HAR-541 giữ mở vì ruleset tag đã active
- Lý do (tiêu chí chất lượng cuối): Chủ dự án đặt phát hành lên trước (2026-11-29). Không còn 🔴 mở; 🟠 đều có tái hiện, đã ghi sổ kèm hạn; hai 🟠 guard (pyc loader, PowerShell) sửa ngay sau phát hành. T-5041 chờ để đóng AUD-HAR-541, nhưng hai ruleset tag active từ 2026-11-28 là lớp đỡ phía máy chủ. Dự án đích nhận bản qua upgrade do chính họ chạy (D-610), đảo ngược được bằng ghim bản cũ.
- Đường lùi: Không tạo tag; hoặc phát hành 3.37.1 sửa các 🟠; dự án đích giữ 3.36.0

### D-655 · 2026-11-29T05:48:16+00:00 · T-5077: ngoại lệ hotfix cho luật mở PR nháp (LOOP-STOP-031) khai thế nào để guard biết?

- Phương án: (1) Biến môi trường tiền tố lệnh · (2) Khoá trong xt.yaml do chủ dự án đặt · (3) Không có ngoại lệ trong guard: agent luôn mở nháp, hotfix do người tự chạy ở terminal của họ
- Chọn: Không có ngoại lệ trong guard: agent luôn mở nháp, hotfix do người tự chạy ở terminal của họ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: biến môi trường do chính agent đặt được nên là đường lách; khoá xt.yaml agent cũng sửa được. Phương án 3 không tạo bề mặt lách, đơn giản nhất, dễ đạt 0 dòng ròng ở guard.py; hotfix thật vốn do người quyết.
- Đường lùi: Nếu cần agent mở PR không nháp: thêm khoá ở xt.yaml bằng ADR nối và một nhánh đọc khoá trong guard

### D-656 · 2026-11-29T10:33:53+00:00 · Nhận hồ sơ đề xuất Agent Engineering Framework (AEF) ngày 29/11 vào lộ trình thế nào để không trùng?

- Phương án: (1) Nhận nguyên: ADR mới chọn B, đăng ký các pha P0-P7 và 22 ca nghiệm thu thành task · (2) Đối soát: giữ mọi task đã có nhà, chỉ đăng ký ba phần chưa có nhà (hợp đồng năng lực host máy đọc, placement chỉ quan sát, ca lease/fencing cho worker) với phụ thuộc vào số đo; phần còn lại ghi điều kiện mở lại; chưa viết ADR · (3) Không nhận: lưu hồ sơ làm tham khảo
- Chọn: Đối soát: giữ mọi task đã có nhà, chỉ đăng ký ba phần chưa có nhà (hợp đồng năng lực host máy đọc, placement chỉ quan sát, ca lease/fencing cho worker) với phụ thuộc vào số đo; phần còn lại ghi điều kiện mở lại; chưa viết ADR
- Lý do (tiêu chí chất lượng cuối): (1) đúng: hồ sơ tự ghi chưa chạy gate và chưa có số đo, nên placement/dispatch trước baseline A (T-5218) và sổ lát (T-5011) là kết luận không có bằng chứng (P1, LOOP-ORCH-020). (2) đường lùi: chỉ thêm SPEC, không đổi dispatch, không đổi cổng. (3) đơn giản: ADR-0064/0068/0097 đã chốt hướng B (lõi nhẹ, adapter, không control plane tập trung) nên ADR mới chỉ nhân đôi; ADR viết khi SPEC placement có số. Phương án 1 tạo backlog song song với PLAN-optimize-2026-11-29, PLAN-factory-e2e và PLAN-approach
- Đường lùi: Đóng T-5220..T-5222 bằng ghi chú Ngừng dùng; hồ sơ vẫn ở research để mở lại

### D-657 · 2026-11-29T11:15:54+00:00 · T-5071: làm hook Agent cùng lát hay tách?

- Phương án: (1) Làm cả ba phần ngay, viết hook theo trường effort phỏng đoán · (2) Tách hook Agent thành T-5223, T-5071 làm trước hai phần máy kiểm đã xác minh
- Chọn: Tách hook Agent thành T-5223, T-5071 làm trước hai phần máy kiểm đã xác minh
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): tên trường effort trong payload Agent chưa quan sát được (P2); hook sai tên trường là xanh giả. Tiêu chí 2: lát nhỏ, đảo ngược được; xt.py giữ đúng trần 23 626 dòng.
- Đường lùi: Gộp T-5223 lại vào T-5071 trong PLAN-upgrade-2026-11-27 và làm hook trước khi tick

### D-658 · 2026-11-29T15:02:54+00:00 · AUD-HAR-605: sửa hay chấp nhận bậc tối đa chung giữa các nhà?

- Phương án: (1) Sửa ngay: bậc tối đa theo từng nhà · (2) Chấp nhận có hạn, mở lại khi thêm nhà hoặc đổi số bậc
- Chọn: Chấp nhận có hạn, mở lại khi thêm nhà hoặc đổi số bậc
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: chưa tái hiện; hiện hai nhà cùng tối đa 4 nên không lọt reviewer bậc cao. Tiêu chí 3: sửa sớm là thêm mã cho giả thuyết. Mở lại khi bảng bậc đổi.
- Đường lùi: Đổi dòng sổ về mở và sửa theo hướng đã ghi

### D-659 · 2026-11-29T15:37:21+00:00 · Nhận bản 'Kế hoạch tối ưu AEF toàn diện — UACM Cache-First Continuous Intelligence' (29/11) vào lộ trình thế nào?

- Phương án: (1) Nhận nguyên: đăng ký bảy pha P0-P6 (F01-H05) và 21 ca kiểm thành task, viết ADR và schema bộ nhớ ngay · (2) Đối soát: giữ mọi việc đã có nhà; đăng ký tám task cho phần chưa có nhà theo ba đợt (làm ngay: mẫu đo cache từ transcript, SPEC-uacm chỉ quan sát, test bất biến qua compaction, audit đường dữ liệu vào context bền; sau sổ lát: lớp token cache trong SPEC và mã, quan sát compaction; sau baseline A: giao thức phiên dài); phần tác động hành vi và bộ nhớ dài hạn ghi điều kiện mở lại
- Chọn: Đối soát: giữ mọi việc đã có nhà; đăng ký tám task cho phần chưa có nhà theo ba đợt (làm ngay: mẫu đo cache từ transcript, SPEC-uacm chỉ quan sát, test bất biến qua compaction, audit đường dữ liệu vào context bền; sau sổ lát: lớp token cache trong SPEC và mã, quan sát compaction; sau baseline A: giao thức phiên dài); phần tác động hành vi và bộ nhớ dài hạn ghi điều kiện mở lại
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng): bản đề xuất tự ghi chưa đo, chưa chạy Gate; đối soát ở 2e3d29cd cho thấy 3 lớp token cache, bản ghi quan sát compaction, phiên bản checkpoint và threat model context chưa có nhà, còn 11 nhóm khác đã có T-ID. Hệ số đọc cache thật theo model (0,025-0,1 lần giá vào, đọc 2026-11-29) khác giả định 10% của bản đề xuất nên mô hình chi phí nén phải dựa số đo. Tiêu chí 2: đợt 0 chỉ thêm tài liệu, test và sổ audit, không đổi hành vi. Tiêu chí 3: không lập sổ hay controller thứ hai, giữ Revision 4 dòng 107, D-610, D-628, ADR-0009.
- Đường lùi: Bỏ PLAN-uacm-2026-11-29, ghi Ngừng dùng cho T-5224..T-5231; task cũ không đổi

### D-660 · 2026-11-29T16:13:54+00:00 · Duyệt PLAN-harden-2026-11-29: sửa AUD-HAR-608/609, kiểm lại cuối, cổng ký

- Phương án: (1) A: PLAN gọn hai lát rồi cổng ký · (2) B: kéo task build/cải tiến vào harden
- Chọn: A: PLAN gọn hai lát rồi cổng ký
- Lý do (tiêu chí chất lượng cuối): Chỉ hàng release-check FAIL chặn cổng ký; việc build ở PLAN riêng (tiêu chí 1-3)
- Đường lùi: Xoá PLAN-harden-2026-11-29, quay lại PLAN-upgrade

### D-661 · 2026-11-29T16:54:25+00:00 · Xử lý phát hiện rà lô sau 3.37.0 (AUD-HAR-610..616)

- Phương án: (1) A: sửa 🟠 trần reviewer (610/611) và 🟢 exec-mech (613); chấp nhận có hạn 614/615/616 và 612 đã sửa ở #942 · (2) B: sửa hết kể cả guard gh api và --symbols
- Chọn: A: sửa 🟠 trần reviewer (610/611) và 🟢 exec-mech (613); chấp nhận có hạn 614/615/616 và 612 đã sửa ở #942
- Lý do (tiêu chí chất lượng cuối): 615 là nợ ADR-0119 đã biết, guard.py ở trần dòng cần ADR; 614/616 không gây sai kết quả; 610/611 chặn đường lách trần reviewer (tiêu chí 1)
- Đường lùi: Mở lại dòng sổ thành mở, tạo task sửa

### D-662 · 2026-11-30T00:54:05+00:00 · Cắt bản 3.38.0 từ ứng viên hardening sau 3.37.0

- Phương án: (1) A: cắt 3.38.0, đổi VERSION và CHANGELOG, GO-NO-GO v3.38.0 ký lại · (2) B: giữ 3.37.0, chữ ký ứng viên mới không được máy công nhận
- Chọn: A: cắt 3.38.0, đổi VERSION và CHANGELOG, GO-NO-GO v3.38.0 ký lại
- Lý do (tiêu chí chất lượng cuối): Máy chỉ nhận một GO-NO-GO mỗi phiên bản; thay đổi đã merge buộc dự án đích (trần reviewer, guard PR nháp) cần cắt bản sớm theo AGENTS.md §7 (tiêu chí 1-2)
- Đường lùi: Hoàn tác PR cắt bản; chưa gắn tag nên không có gì phát hành

### D-663 · 2026-11-30T02:10:41+00:00 · Xử lý AUD-HAR-617/618 (🟠) từ audit danh tính bằng chứng CI (T-5217)

- Phương án: (1) A: chấp nhận có hạn 2027-01-21, sửa ở task đăng ký sau · (2) B: sửa ngay khoá rest_rollup và danh mục check kiểm mã ở xt.py
- Chọn: A: chấp nhận có hạn 2027-01-21, sửa ở task đăng ký sau
- Lý do (tiêu chí chất lượng cuối): Ruleset main có 5 check bắt buộc nên 618 không trúng ở repo khung; không job nào trùng tên giữa workflow nên 617 chưa va chạm thật; xt.py ở trần dòng và hướng sửa 618 đổi thiết kế (danh mục check ở xt.yaml) cần SPEC (tiêu chí 1-3)
- Đường lùi: Mở lại hai dòng sổ thành mở và đăng ký task sửa

### D-664 · 2026-11-30T03:40:28+00:00 · Nợ rà #952 (T-5219): chưa thử thật trên Git Bash và cảnh báo hook ra stderr

- Phương án: (1) A: ghi nợ AUD-HAR-622 (🟠) và 623 (🟢) chấp nhận có hạn 2027-01-21 · (2) B: chặn #952 tới khi có runner Windows
- Chọn: A: ghi nợ AUD-HAR-622 (🟠) và 623 (🟢) chấp nhận có hạn 2027-01-21
- Lý do (tiêu chí chất lượng cuối): Bản sửa đã kiểm bằng mô phỏng symlink và bộ biến thể đóng, review sạch 0 đỏ, 21 test cổng commit cũ xanh, không hồi quy Linux; không có runner Windows trong CI, thử thật cần người hoặc máy Windows (tiêu chí 1-2)
- Đường lùi: Mở lại dòng sổ thành mở và đăng ký task thử thật trên Git Bash

### D-665 · 2026-11-30T04:55:35+00:00 · Sổ lát T-5009: xử lý lệch SPEC và ba câu hỏi mở

- Phương án: (1) A: giữ hành vi hiện tại, ghi giới hạn và nợ có hạn · (2) B: sửa ngay introduced_by, gán lát theo merge_sha và không ghi với --pr-json
- Chọn: A: giữ hành vi hiện tại, ghi giới hạn và nợ có hạn
- Lý do (tiêu chí chất lượng cuối): B đổi POST-MORTEM dự án đích (cần cắt bản) và tốn dòng xt.py ở trần; số đo không chặn luồng nên giới hạn ghi rõ là đủ (tiêu chí 1-3)
- Đường lùi: Mở lại các dòng sổ thành mở và đăng ký task sửa

### D-666 · 2026-11-30T05:36:06+00:00 · Sổ lát sau rà #956: merge-watch không ghi merged và deploy quay lui chủ động chưa có test riêng

- Phương án: (1) A: chấp nhận có hạn 2027-01-21, ghi nợ AUD-HAR-627/629 · (2) B: sửa ngay finish_watch gọi nguồn ghi và thêm test quay lui riêng
- Chọn: A: chấp nhận có hạn 2027-01-21, ghi nợ AUD-HAR-627/629
- Lý do (tiêu chí chất lượng cuối): B tốn dòng xt.py ở trần (finish_watch nằm trong xt.py) và không chặn luồng; số đo thiếu ghi rõ là đủ (tiêu chí 1-3); AUD-HAR-628 sửa được trong một dòng nên sửa luôn
- Đường lùi: Mở lại hai dòng sổ và đăng ký task sửa
- Đính chính (cùng ngày): `finish_watch` nằm ở `scripts/xt_merge_intent.py`, không ở `xt.py`. Lý do vẫn đúng ở hai điểm: sửa cần đọc lại PR đã merge (`mergeCommit`) ở nhánh thoát của `merge-watch`, việc này không còn là một dòng; và số đo không chặn luồng.

### D-667 · 2026-11-30T09:45:23+00:00 · Hợp nhất nghiên cứu CPU/RAM toàn chuỗi (#958) vào kế hoạch tổng thể

- Phương án: (1) A: PLAN-resource riêng 8 task (đợt 0 làm ngay, đợt 2 chờ ADR và số đo), RM2-08/09/10 chưa đăng ký · (2) B: nhận nguyên 11 gói RM2 thành task và đổi mặc định chia động ngay
- Chọn: A: PLAN-resource riêng 8 task (đợt 0 làm ngay, đợt 2 chờ ADR và số đo), RM2-08/09/10 chưa đăng ký
- Lý do (tiêu chí chất lượng cuối): Tài liệu tự ghi mọi thuật toán, ngưỡng và ước lượng là giả thuyết chưa đo; đổi chính sách cấp phát cần ADR nối tiếp D-630/D-633/D-636 và benchmark độc lập; khoảng trống B, C đã tự kiểm trên mã nên đợt 0 an toàn phát hành riêng (tiêu chí 1-3)
- Đường lùi: Bỏ PLAN-resource-2026-11-30, ghi Ngừng dùng cho T-5237..T-5244; không có mã nào đổi ở lát này

### D-668 · 2026-11-30T12:27:24+00:00 · T-5240: hồ sơ không có cận cấu hình thì độ tin cậy xử lý thế nào?

- Phương án: (1) dùng ước lượng hồ sơ, gắn low_confidence; có cận thì lấy max(ước lượng, cận) · (2) coi như needs_profile: job chạy lần đầu phải chờ
- Chọn: dùng ước lượng hồ sơ, gắn low_confidence; có cận thì lấy max(ước lượng, cận)
- Lý do (tiêu chí chất lượng cuối): Chưa nối vào đường chạy nên chưa gây hại; needs_profile làm job đầu tiên không bao giờ có hồ sơ (kẹt). Cờ low_confidence cho phép T-5241/T-5244 đo rồi siết. Tiêu chí 1+3.
- Đường lùi: đổi sang needs_profile trong xt_resource_policy.py, một hàm confidence

### D-669 · 2026-11-30T12:27:25+00:00 · T-5240: số worker từ CPU phân số (3,5 CPU) tính RAM theo ceil hay floor?

- Phương án: (1) ceil: 4 worker, tính RAM cho 4 · (2) floor: 3 worker, ít RAM hơn
- Chọn: ceil: 4 worker, tính RAM cho 4
- Lý do (tiêu chí chất lượng cuối): Tính RAM theo ceil không bao giờ đặt cọc thiếu (an toàn trước OOM, tiêu chí 1); phí CPU phân số nhỏ và là chuyện tốc độ (tiêu chí 5).
- Đường lùi: đổi ceil thành floor trong hàm tính worker

### D-670 · 2026-11-30T12:27:27+00:00 · T-5240: ngưỡng aging chưa có trong SPEC thì xử lý thế nào?

- Phương án: (1) trường bắt buộc của Budget, không có giá trị mặc định; bổ sung SPEC khi có số đo · (2) đặt mặc định đề xuất trong mã
- Chọn: trường bắt buộc của Budget, không có giá trị mặc định; bổ sung SPEC khi có số đo
- Lý do (tiêu chí chất lượng cuối): Không bịa số chưa đo (P1, SPEC ghi mọi số là đề xuất); bắt buộc truyền vào để chỗ gọi phải chọn có ý thức. Tiêu chí 1+3.
- Đường lùi: thêm mặc định vào Budget sau khi T-5241 có dữ liệu

### D-671 · 2026-11-30T14:53:39+00:00 · Stop hook tính một vòng cho mỗi lần dừng kể cả khi chỉ chờ việc nền: sửa thế nào cho khung và dự án đích?

- Phương án: (1) Khai báo chờ có bằng chứng: lệnh `loop wait --reason … [--pid N] [--ttl S]` ghi hạn chờ vào state; Stop hook cho dừng không tăng vòng khi hạn còn hiệu lực (pid sống hoặc chưa quá ttl), có trần ttl và số lần cho phép; thông điệp chặn dừng dạy dùng lệnh này · (2) Chỉ không đếm vòng khi trạng thái không đổi giữa hai lần dừng (idle), có trần riêng, vẫn chặn dừng · (3) Giữ nguyên, nâng max_iterations
- Chọn: Khai báo chờ có bằng chứng: lệnh `loop wait --reason … [--pid N] [--ttl S]` ghi hạn chờ vào state; Stop hook cho dừng không tăng vòng khi hạn còn hiệu lực (pid sống hoặc chưa quá ttl), có trần ttl và số lần cho phép; thông điệp chặn dừng dạy dùng lệnh này
- Lý do (tiêu chí chất lượng cuối): Chỉ phương án 1 bỏ luôn lượt model vô ích và tránh trần 8 lần chặn liên tiếp của Claude Code, trong khi vẫn có bằng chứng và trần chống lách (P1, tiêu chí 1+3+4). Phương án 2 vẫn buộc model sinh lượt rỗng; phương án 3 che lỗi, không sửa.
- Đường lùi: bỏ nhánh `wait` trong hook_stop và lệnh loop wait; hành vi về như cũ (chặn mọi lần dừng khi còn việc)

### D-672 · 2026-11-30T14:58:52+00:00 · T-5239: mặc định fence của sổ registry khi nâng bản?

- Phương án: (1) giữ cầu tương thích (min_protocol=1): bản cũ vẫn đọc lease mới; chỉ chặn bản cũ khi chạy `registry fence` · (2) tự fence khi nâng bản: mọi bản cũ trong domain dừng với rc 2
- Chọn: giữ cầu tương thích (min_protocol=1): bản cũ vẫn đọc lease mới; chỉ chặn bản cũ khi chạy `registry fence`
- Lý do (tiêu chí chất lượng cuối): Tự fence làm hỏng dự án đích còn bản cũ dùng chung khay trước khi họ kịp nâng (tiêu chí 1+2: an toàn, giữ đường lùi); fence là hành động tường minh. T-5244 xét lại sau khi có số đo.
- Đường lùi: đặt min_protocol=2 làm mặc định trong xt_resource_registry.py

### D-673 · 2026-11-30T14:58:53+00:00 · T-5239: nguồn session_id của phiên/chuỗi/pha (SPEC §6 câu 1)?

- Phương án: (1) biến môi trường XT_RESOURCE_SESSION tường minh, rơi về CLAUDE_CODE_SESSION_ID khi có; launcher/harness gắn ở T-5243 · (2) launcher tự sinh định danh
- Chọn: biến môi trường XT_RESOURCE_SESSION tường minh, rơi về CLAUDE_CODE_SESSION_ID khi có; launcher/harness gắn ở T-5243
- Lý do (tiêu chí chất lượng cuối): Đọc biến sẵn có, không đoán và không sinh định danh giả (tiêu chí 1+3); phiên không khai vẫn phân bổ như cũ nên không phá hành vi. Việc nối launcher thuộc T-5243.
- Đường lùi: đổi nguồn trong hàm định danh của xt_resource_registry.py

### D-674 · 2026-11-30T14:58:54+00:00 · T-5239: lease kẹt ở RECOVERY_REQUIRED (daemon/tiến trình rò rỉ còn mang dấu lease)?

- Phương án: (1) chỉ chẩn đoán qua `registry status`, không tự cấp lại · (2) thêm TTL để kích báo động, vẫn không tự cấp lại
- Chọn: chỉ chẩn đoán qua `registry status`, không tự cấp lại
- Lý do (tiêu chí chất lượng cuối): Cả hai giữ bất biến không cấp lại RAM còn sống (tiêu chí 1); chọn tối giản, chưa có số đo cho ngưỡng TTL (P1: không bịa số). Báo động thêm ở T-5243/T-5244 khi có dữ liệu.
- Đường lùi: thêm trường since và ngưỡng cảnh báo vào registry status

### D-675 · 2026-11-30T15:18:53+00:00 · Đính chính D-673 (nguồn session_id): mã chỉ đọc XT_RESOURCE_SESSION, không có fallback CLAUDE_CODE_SESSION_ID như D-673 ghi. Sửa mã hay đính chính quyết định?

- Phương án: (1) Đính chính D-673: chưa có fallback; nối CLAUDE_CODE_SESSION_ID ở T-5243/T-5242 cùng lúc quyết định chia phần theo phiên · (2) Thêm fallback vào mã ngay
- Chọn: Đính chính D-673: chưa có fallback; nối CLAUDE_CODE_SESSION_ID ở T-5243/T-5242 cùng lúc quyết định chia phần theo phiên
- Lý do (tiêu chí chất lượng cuối): Fallback làm mọi chuỗi trong một phiên Claude dùng chung một suất, tức đổi phân bổ mặc định, trái SPEC §4 (không đổi mặc định cấp phát trước T-5244) và chưa có số đo (tiêu chí 1, P1). D-673 sai ở chỗ hứa fallback; phần còn lại (đọc biến tường minh) giữ nguyên.
- Đường lùi: thêm fallback trong hàm labels của xt_resource_registry.py kèm test và ghi D-NNN mới

### D-676 · 2026-11-30T15:18:55+00:00 · Rà #967 (blocking): chỉ sửa 🔴 hay sửa cả 🟠 #2 (xoá lease trước khi kiểm domain) và #3 (PID tái dùng ghi đè lease RECOVERY)?

- Phương án: (1) Sửa 🔴 #1 và 🟠 #2, #3 trong #967; 🟠/🟢 còn lại ghi sổ · (2) Chỉ sửa 🔴, ghi nợ 🟠
- Chọn: Sửa 🔴 #1 và 🟠 #2, #3 trong #967; 🟠/🟢 còn lại ghi sổ
- Lý do (tiêu chí chất lượng cuối): #2 và #3 vi phạm chính tiêu chí nghiệm thu của T-5239 (SPEC §2.5 mục 1 và 3, §3: sổ không thành sổ trống, reservation không bị cấp lại) và cùng đường mã với #1, nên sửa luôn rẻ hơn mở PR nợ rồi sửa lại (tiêu chí 1+3). ADR-0062 vẫn áp cho các mục còn lại.
- Đường lùi: tách #2/#3 thành PR nợ riêng nếu diff #967 quá lớn

### D-677 · 2026-11-30T15:36:35+00:00 · Stop hook: khoá chờ `loop wait` có được tôn trọng khi `stop_hook_active=true` không? (autopilot một phiên: gần như mọi lần dừng sau lần đầu đều mang cờ này)

- Phương án: (1) a: giữ như D-671 (cờ true thì không cho dừng chờ) · (2) b: bỏ điều kiện cờ; chỉ dựa vào hạn ttl, pid sống và max_waits · (3) c: chỉ cho dừng khi khoá chờ mới khai sau lần chặn cuối (wait.since > lần chặn)
- Chọn: b: bỏ điều kiện cờ; chỉ dựa vào hạn ttl, pid sống và max_waits
- Lý do (tiêu chí chất lượng cuối): Phương án a làm cả bản sửa vô dụng đúng ở lần dừng thứ hai (câu nhắc dạy dùng loop wait rồi dừng, hook lại chặn). Cho dừng là hướng an toàn, không tạo vòng chặn vô hạn; trần ttl/pid/max_waits đã đủ chống lách (tiêu chí 1+4). c phức tạp hơn mà không thêm an toàn. Chưa xác minh bằng phiên thật: cần đo sau khi cài.
- Đường lùi: thêm lại điều kiện stop_hook_active ở _hook_turn trong xt_loop_wait.py (1–3 dòng)

### D-678 · 2026-11-30T17:35:34+00:00 · Audit delta 3.39.0 (41f26d83..7c9d2d62): sửa hay chấp nhận từng phát hiện? (🟠 client giao thức 1 xoá lease RECOVERY; nợ 🟢 #967 AUD-HAR-634/635/637)

- Phương án: (1) Sửa hết trong đợt này (auto-fence, đọc lease qua read_owned, thiết kế lại dev-task.sh) · (2) Sửa 🟠 có bản sửa nhỏ và 🟢 rẻ; chấp nhận có hạn phần cần thiết kế (A1 + AUD-HAR-634/635/637), nối T-5243/T-5244
- Chọn: Sửa 🟠 có bản sửa nhỏ và 🟢 rẻ; chấp nhận có hạn phần cần thiết kế (A1 + AUD-HAR-634/635/637), nối T-5243/T-5244
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: chia sẻ CPU mặc định tắt (XT_CPU_SHARE=on mới bật), client cũ chỉ ảnh hưởng máy nhiều bản khung khi bật; fence thủ công có sẵn; sửa dở trong cổng ký rủi ro hơn chấp nhận có hạn. (2) giữ đường lùi. T-5243/T-5244 đã có nhà trong PLAN-resource.
- Đường lùi: đổi trạng thái các dòng AUD-HAR thành mở và sửa ở T-5243/T-5244 trước 2027-01-21

### D-679 · 2026-11-30T18:46:14+00:00 · Cắt 3.39.0 ngay sau audit delta và #971, hay chờ T-5241…T-5244 của PLAN-resource?

- Phương án: (1) Cắt 3.39.0 bây giờ: 0 🔴, các 🟠 đã sửa hoặc chấp nhận có hạn, release-check hết FAIL · (2) Chờ hết PLAN-resource rồi cắt một bản lớn
- Chọn: Cắt 3.39.0 bây giờ: 0 🔴, các 🟠 đã sửa hoặc chấp nhận có hạn, release-check hết FAIL
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: máy kiểm xanh, bản chia nhỏ dễ lùi hơn; (2) giữ đường lùi: tag đảo ngược được bằng bản vá; (3) chia sẻ CPU mặc định tắt nên phần dở dang (T-5241…5244) không chạm dự án đích; (5) tốc độ chỉ phá hoà.
- Đường lùi: đặt VERSION về 3.38.0, gỡ mục [3.39.0] khỏi CHANGELOG; nếu đã gắn tag thì phát hành 3.39.1 sửa tiếp, không xoá tag

### D-680 · 2026-12-01T05:59:08+00:00 · Ma trận đo baseline CPU của T-5241 giữ 1/2/3/4 CPU hay chỉ 4 CPU và máy lớn?

- Phương án: (1) Giữ 1/2/3/4 CPU theo SPEC-resource-budget §4 · (2) Chỉ 4 CPU và máy lớn (20 CPU)
- Chọn: Chỉ 4 CPU và máy lớn (20 CPU)
- Lý do (tiêu chí chất lượng cuối): Chủ dự án (2026-12-01): máy ≤ 3 CPU khó xảy ra, gate-fast ở 1 CPU lượt đầu ~36 phút nên đo quá chậm; số 1 CPU giữ làm tham chiếu, không làm mốc nghiệm thu; đã đo gate ở 4 và 20 CPU.
- Đường lùi: Đặt lại .wslconfig 1/2/3 CPU và chạy xt_resource_baseline.py cho từng mức; khôi phục "1/2/3/4 CPU" ở tiêu chí nghiệm thu T-5241 của SPEC-resource-budget và ở mục T-5241/T-5244 của PLAN-resource (đã đổi theo D-680; bản ghi này ban đầu ghi nhầm là §4).

### D-681 · 2026-12-01T07:49:28+00:00 · Dữ liệu thô của đo baseline (manifest JSON, trace) giữ ở đâu và bao lâu?

- Phương án: (1) Commit mọi manifest và trace vào research/data, giữ vĩnh viễn · (2) Commit manifest JSON (vài KB, đã gồm pha/đỉnh), không lưu trace thô theo từng lần chụp; giữ vĩnh viễn trong git · (3) Không commit dữ liệu thô, chỉ giữ cục bộ 30 ngày
- Chọn: Commit manifest JSON (vài KB, đã gồm pha/đỉnh), không lưu trace thô theo từng lần chụp; giữ vĩnh viễn trong git
- Lý do (tiêu chí chất lượng cuối): (1) manifest là bằng chứng của số trong báo cáo nên phải truy được sau này, và đã qua che bí mật xt.redact; (2) đường lùi dễ vì file nhỏ, xoá bằng commit; (3) không lưu trace theo từng lần chụp nên không phình repo và không có dữ liệu cá nhân; số vẫn đủ dựng lại bảng báo cáo.
- Đường lùi: Xoá research/data/resource-baseline hoặc chuyển sang kho ngoài; sửa báo cáo trỏ lại.

### D-682 · 2026-12-01T09:14:03+00:00 · Mức thấp nhất của ma trận đo baseline CPU của T-5241 là 4 CPU hay 6 CPU?

- Phương án: (1) Giữ 4 CPU và máy lớn (D-680) · (2) 6 CPU và máy lớn (20 CPU), thay 4 CPU
- Chọn: 6 CPU và máy lớn (20 CPU), thay 4 CPU
- Lý do (tiêu chí chất lượng cuối): Chủ dự án (2026-12-01): 6 CPU là mức tối thiểu cần hỗ trợ; đã có số gate ở 4 và 20 CPU, số 4 CPU giữ làm tham chiếu không làm mốc nghiệm thu; cần đo gate ở 6 CPU bằng bản công cụ có lấy mẫu cây.
- Đường lùi: Quay về 4 CPU: sửa lại tiêu chí T-5241 của SPEC-resource-budget và mục T-5241/T-5244 của PLAN-resource thành 4 CPU và máy lớn (D-680); D-682 thay D-680 ở mức thấp nhất, mọi phần khác của D-680 (bỏ 1/2/3) giữ nguyên.

### D-683 · 2026-12-01T11:02:16+00:00 · Máy dưới 6 CPU có được điều phối (khay/chia CPU) không?

- Phương án: (1) Không điều phối dưới 6 CPU (chạy như thường) · (2) Giữ chế độ C ≤ 4 dùng đủ C cho một chuỗi nặng
- Chọn: Không điều phối dưới 6 CPU (chạy như thường)
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-12-01: máy dưới 6 CPU khó xảy ra, đo quá chậm (gate 1 CPU ~36 phút); cùng mạch D-680/D-682; đơn giản hơn, ít bề mặt lỗi
- Đường lùi: Đổi ngưỡng ở T-5242/T-5244 và đo lại ma trận thấp hơn

### D-684 · 2026-12-01T11:42:08+00:00 · T-5242: trần slots ở chế độ fair trên máy 6–7 CPU

- Phương án: (1) Giữ slots như ADR-0113 (phiên thứ hai chờ khay) · (2) Bỏ hoặc nâng slots khi bật fair
- Chọn: Giữ slots như ADR-0113 (phiên thứ hai chờ khay)
- Lý do (tiêu chí chất lượng cuối): Opt-in, giữ đường lùi, không đổi hành vi khi chưa có số đo; T-5244 đo ma trận 6 CPU rồi mới quyết
- Đường lùi: Đổi ở T-5244 sau số đo

### D-685 · 2026-12-01T11:42:09+00:00 · T-5242: việc mới khi phần trống ít hơn phần chia của nó

- Phương án: (1) Nhận ngay phần trống, không nở thêm sau · (2) Chờ tới khi đủ phần
- Chọn: Nhận ngay phần trống, không nở thêm sau
- Lý do (tiêu chí chất lượng cuối): Không chặn việc, đơn giản; phần mượn trả qua propose/ack
- Đường lùi: Đổi sang chờ nếu T-5244 thấy thiệt

### D-686 · 2026-12-01T11:42:11+00:00 · T-5242: ngân sách chia trên máy lớn (reserve ceil(n/8))

- Phương án: (1) Giữ reserve ADR-0113; 10/10 cần XT_CPU_RESERVE=0 · (2) Bỏ reserve khi fair
- Chọn: Giữ reserve ADR-0113; 10/10 cần XT_CPU_RESERVE=0
- Lý do (tiêu chí chất lượng cuối): Giữ dự phòng cho hệ thống và lệnh điều khiển, an toàn hơn; hành vi mặc định không đổi
- Đường lùi: Đổi mặc định reserve ở T-5244

### D-687 · 2026-12-01T11:42:12+00:00 · T-5242: chế độ fair đặt theo tiến trình hay theo khay

- Phương án: (1) Theo tiến trình; ADR ghi mọi client cùng khay đặt cùng giá trị · (2) Ghi chế độ vào header sổ khay
- Chọn: Theo tiến trình; ADR ghi mọi client cùng khay đặt cùng giá trị
- Lý do (tiêu chí chất lượng cuối): Nhỏ, đảo ngược được, không đổi định dạng sổ; adapter T-5243 xử lý đồng nhất
- Đường lùi: Thêm trường header ở T-5243 nếu lệch thật

### D-688 · 2026-12-01T13:58:27+00:00 · T-5243: có bọc setup/bootstrap vào khay ở chế độ baseline mặc định không

- Phương án: (1) Chỉ bọc khi bật fair hoặc manifest (mặc định không đổi đường chạy) · (2) Bọc cả ở baseline
- Chọn: Chỉ bọc khi bật fair hoặc manifest (mặc định không đổi đường chạy)
- Lý do (tiêu chí chất lượng cuối): Mặc định giữ hành vi hiện tại cho tới khi T-5244 kết luận; đảo ngược dễ, ít rủi ro trên máy dev
- Đường lùi: Mở bọc mặc định ở T-5244 nếu số đo cho phép

### D-689 · 2026-12-01T13:58:41+00:00 · T-5243: lối mở xt.py cho lát 2 (run_gate_shell, mutate-guard, test-weights, perf)

- Phương án: (1) Tách lời gọi sang module riêng, giữ nguyên trần dòng xt.py · (2) Nới trần dòng xt.py bằng ADR
- Chọn: Tách lời gọi sang module riêng, giữ nguyên trần dòng xt.py
- Lý do (tiêu chí chất lượng cuối): Trần dòng là cổng chất lượng (ADR-0092 chỉ nới bằng ADR); tách module đơn giản, đảo ngược được
- Đường lùi: Nới trần bằng ADR nếu tách không khả thi

### D-690 · 2026-12-01T13:58:43+00:00 · T-5243: điểm dừng adapter đặt ở đâu và ai được ack

- Phương án: (1) Ranh giới task của dev-task.sh, ack chỉ từ leader, grow không xét cổng tải · (2) Ack từ mọi hậu duệ
- Chọn: Ranh giới task của dev-task.sh, ack chỉ từ leader, grow không xét cổng tải
- Lý do (tiêu chí chất lượng cuối): An toàn: lúc ranh giới không còn worker; chỉ chủ lease đổi lease; grow chỉ trong phần trống nên không tăng tải
- Đường lùi: Mở rộng người ack ở lát sau nếu cần

### D-691 · 2026-12-01T16:27:09+00:00 · T-5245: khi bật XT_CPU_POLICY=fair mà thiếu xt_resource_policy.py thì xử lý thế nào?

- Phương án: (1) run/probe dừng mã 2 kèm lỗi rõ · (2) chạy như khay tắt kèm cảnh báo
- Chọn: run/probe dừng mã 2 kèm lỗi rõ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): người bật fair chủ động muốn chính sách; âm thầm hạ về baseline làm số đo T-5244 sai mà không ai biết. Nhất quán với XT_CPU_POLICY sai giá trị.
- Đường lùi: Đổi nhánh thiếu module sang cảnh báo + chạy khay tắt trong xt_cpu_share.py; thêm test

### D-692 · 2026-12-02T00:07:18+00:00 · T-5228: phần ghi cache của OpenAI (TTL 30 phút/12 giờ) có ánh xạ vào khoá cw5/cw1h của sổ lát không?

- Phương án: (1) giữ không ánh xạ, trả unknown cho phần ghi cache OpenAI cho tới khi mở rộng khoá · (2) thêm khoá cw30m và cw12h ngay
- Chọn: giữ không ánh xạ, trả unknown cho phần ghi cache OpenAI cho tới khi mở rộng khoá
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, cách hiểu chặt hơn): TTL OpenAI không trùng 5 phút/1 giờ của Anthropic, ép vào cw5/cw1h làm sai giá và tỉ lệ trúng; unknown trung thực hơn số sai. Tiêu chí 2: thêm khoá sau là mở rộng schema, không phá dữ liệu cũ; thêm ngay khi chưa có người dùng thật là thiết kế sớm.
- Đường lùi: Thêm cw30m/cw12h vào SPEC-slice-ledger §2.6 và T-5229; dòng cũ báo độ phủ qua coverage.cache_layers nên không cần di trú

### D-693 · 2026-12-02T01:30:28+00:00 · T-2812 (guard, fd/bfs/gfind): (1) chặn fd -e pyc -X rm ở gốc dự án? (2) đưa fd/fdfind/bfs/gfind vào _GATE_BRANCHED? (3) giữ trần dòng guard.py bằng gộp hằng hay tách module?

- Phương án: (1) chặn như find (D-153), đưa vào _GATE_BRANCHED, gộp hằng đã chứng minh giống hệt · (2) cho qua bộ lọc của fd (hiểu regex fd), xếp GATE_PASSIVE, tách module riêng
- Chọn: chặn như find (D-153), đưa vào _GATE_BRANCHED, gộp hằng đã chứng minh giống hệt
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): guard là hàng rào không hỏi người; chặn oan ở gốc dự án có lối thoát (chạy ở thư mục con, D-153) còn hiểu sai regex fd là lọt xoá. fd -X không phải lệnh thụ động nên không xếp GATE_PASSIVE. Gộp hằng chỉ chấp nhận vì đã import so bản base/nhánh giống hệt và luật mới là tập cha (0 lệnh nhẹ hơn trên 4034 lệnh x 2 thư mục x 2 chính sách).
- Đường lùi: Revert PR T-2812; hoặc chuyển sang phương án 2 bằng ADR mới sau khi xác minh bảng cờ fd với nguồn sống

### D-694 · 2026-12-02T03:11:40+00:00 · T-5010: mẫu số ratio phủ loại sự kiện của sổ lát tính trên 9 loại hay bỏ loại tuỳ chọn (incident, review)? Và các điểm còn lại (tên trường, cost khi từ chối trước Gate, outcome của lượt)

- Phương án: (1) ratio trên loại bắt buộc, present/missing đủ 9 loại; giữ tên per_slice; cost ghi cả khi từ chối trước Gate; outcome sang T-5011 · (2) giữ ratio trên 9 loại như hiện tại
- Chọn: ratio trên loại bắt buộc, present/missing đủ 9 loại; giữ tên per_slice; cost ghi cả khi từ chối trước Gate; outcome sang T-5011
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, cách hiểu chặt hơn): không có incident là tin tốt, đưa vào mẫu số làm tỉ lệ phủ tụt khi mọi thứ ổn và T-5011/T-5017 đọc sai nghĩa; present/missing vẫn đủ 9 loại nên không mất thông tin. Cost ghi cả lượt không tới Gate khớp SPEC §2.5 và cost_id chặn đếm trùng; thêm outcome là mở rộng schema nên để T-5011.
- Đường lùi: Đổi mẫu số về 9 loại trong kind_coverage và SPEC-slice-ledger §2.4; test FLOW-59 và test_kind_coverage_per_slice theo

### D-695 · 2026-12-02T04:14:44+00:00 · T-3996/T-3987: ranh giới cụm đầu tiên khi tách guard.py theo bao đóng nhóm từ xa (git, gh, push)

- Phương án: (1) lõi trọn trước: PR đầu = bộ nạp + lõi 389 định nghĩa (4 311 dòng định nghĩa, 434 hằng, gồm 41 hạt giống bị gọi ngược), PR sau tách cụm từ xa 152 định nghĩa (1 779 dòng, 136 hằng riêng) · (2) lõi lớn dần: PR đầu = lõi của riêng push (229 định nghĩa) + cụm push (7 định nghĩa), rồi mở rộng theo git, gh · (3) một module chứa cả bao đóng 541 định nghĩa
- Chọn: (1) lõi trọn trước; chấp nhận có điều kiện PR đầu lớn hơn "một cụm nhỏ" của ADR-0090 mục 3: mỗi PR của chuỗi chứng minh luật mới là tập cha của luật cũ (so quyết định thô base với nhánh, ≥ 2 thư mục × 2 chính sách mặc định/`XT_GUARD_POLICY=strict`, 0 lệnh nhẹ hơn) và qua review độc lập vì chạm guard.py
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): guard là hàng rào bảo mật; phương án 2 đổi ranh giới lõi mỗi PR nên phải rà lặp 73 chỗ `patch.object(guard, …)` thuộc lõi nhiều lần, rủi ro lệch cao hơn một lần rà rõ ràng. Tiêu chí 3 (theo chuẩn): đúng thứ tự ADR-0093 mục 1; phương án 3 trộn lõi với luật từ xa, trái ADR-0093 mục 1 nên loại. Số đo: research/2026-11-23-guard-compile-cost.md mục T-3996.
- Đường lùi: Quay về phương án 2 bằng quyết định mới nếu PR đầu quá lớn để rà; công cụ đo và báo cáo giữ nguyên

### D-696 · 2026-12-02T12:45:00+00:00 · T-3850: duyệt đề xuất P-1…P-6 và câu hỏi Q-1…Q-4 của ADR-0124 (song song theo file, worker ngoài phiên) sau khi thử thật năm điểm [chặn]

- Phương án: (1) duyệt P-1…P-6 như đề xuất; Q-1 trailer `Xt-Claimed-At` trên commit đầu worker đẩy; Q-2 worktree do agent tạo chỉ chạy tuần tự trừ khi đăng ký chủ động (P-5), sửa SPEC §2.1; Q-3 giữ ref làm lịch sử; Q-4 task guard P-3 đứng trước T-3851 · (2) Q-1 dùng ref đánh dấu riêng có thời điểm · (3) Q-3 mở ngoại lệ guard cho xoá ref `xt/<plan>/*`
- Chọn: (1) duyệt P-1…P-6 như đề xuất; Q-1 trailer `Xt-Claimed-At` trên commit đầu worker đẩy; Q-2 worktree do agent tạo chỉ chạy tuần tự trừ khi đăng ký chủ động (P-5), sửa SPEC §2.1; Q-3 giữ ref làm lịch sử; Q-4 task guard P-3 (T-5247) đứng trước T-3851; F-131/F-133 chưa Approved
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): tạo ref cùng tên là phép nguyên tử duy nhất đã thử thật (5/5 vòng một 201, bảy 422), còn ref khác tên rồi liệt kê lại cho hai bên cùng thắng; P-3 bịt lỗ toàn vẹn của harness hiện tại (agent ở worktree ghi được `.autopilot/` của cây chính) nên phải đi trước mọi mã song song. Tiêu chí 2 (đường lùi): giữ ref làm lịch sử là đảo ngược được và không nới guard; phương án 3 nới guard. Tiêu chí 3 (đơn giản, kiểm được): trailer kiểm lại được từ GitHub, ref không mang dấu thời gian; phương án 2 thêm ref mà guard không cho xoá.
- Đường lùi: Quyết định mới đổi từng P/Q; SPEC-factory-parallel giữ Draft ở phần F-131/F-133 cho tới khi T-5247 có mã và §2.3/S-410 sửa xong

### D-697 · 2026-12-02T13:30:00+00:00 · T-5057: bảy điểm thiết kế của starter gói `site-cms-ts` (nguồn Decap, 2FA + allowlist ở proxy, preview Decap, nguồn `lastmod`, starter rỗng, `support_until`/`git_host`, Biome cho `.astro`)

- Phương án: (1) như starter hiện có: Decap từ CDN ghim bản + SRI, proxy bắt buộc 2FA + `ADMIN_USERS`, tắt preview Decap, `lastmod` từ trường `updated`, starter không kèm bài mẫu, `support_until` 2027-03-02 + `compat.git_host: github`, Biome `html.experimentalFullSupportEnabled` · (2) Decap từ npm devDependency chép vào dist (hoặc tải tarball kiểm integrity lúc build), chỉ dựa chính sách 2FA của tổ chức GitHub, bật preview kèm bộ lọc riêng, `lastmod` từ `git log`, cho `validate` bỏ qua cây `starter/`/`managed/` để kèm bài mẫu, tắt luật unused của Biome cho `.astro`
- Chọn: (1) CDN ghim bản + SRI; (2) bắt buộc 2FA + allowlist; (3) tắt preview; (4) trường `updated` do biên tập viên điền; (5) starter rỗng, không sửa `validate`; (6) chấp nhận tạm 2027-03-02 và `github` — ngày hạn chưa có nguồn, ghi "(chưa xác minh)"; (7) bật hỗ trợ đầy đủ của Biome
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): 2FA + allowlist chặt hơn ADR-0109 §3, đúng cho mã xác thực; preview Decap render HTML chưa lọc (advisory) nên tắt; SRI khoá nội dung tệp CDN. Tiêu chí 3 (bền, đơn giản): npm devDependency kéo cây phụ thuộc lớn vào mọi dự án đích; `git log` sai khi CI clone nông; `xt.py` sát trần dòng nên không sửa `validate`; bật Biome đầy đủ là cấu hình mới của gói, không nới cổng có sẵn
- Đường lùi: Mỗi điểm đổi bằng quyết định mới; Decap tự host bằng bước tải tarball; `lastmod` đổi trong `src/lib/lastmod.ts` + test; `support_until` sửa khi T-5058 cắt bản

### D-698 · 2026-12-02T14:00:00+00:00 · T-5011: schema sự kiện `cost` (outcome, exit_code, partial), cách phân biệt refused/red, nơi lưu lịch sử xuất sổ lát và lát nhận khoản khi trùng `cost_id`

- Phương án: (1) `partial` do người gọi khai (`--cost …,partial=1`); phân biệt `refused`/`red` bằng dấu inode/mtime của tệp bằng chứng chụp trước khi chạy; lịch sử xuất cần đường dẫn tường minh; cùng `cost_id` ở hai lát thì lát của bản ghi sớm nhất nhận khoản, hoà theo băm nội dung · (2) suy `partial` từ `cancelled` · (3) bỏ `partial`, dùng `partial_usd` cấp cohort (§2.5) · (4) `loop_record` trả cờ "đã chạy Gate" (xt.py dài thêm, cần nới trần bằng ADR) · (5) vị trí lịch sử mặc định trong `.git/` chung của các worktree · (6) cùng `cost_id`: bản ghi đọc trước nhận khoản
- Chọn: (1) schema `cost` thêm `outcome` (green/red/refused/cancelled), `exit_code`, `partial` do người gọi khai; dấu inode/mtime kèm ghi nợ 🟢 (AUD-HAR-654); đường dẫn lịch sử tường minh; bản ghi sớm nhất nhận khoản
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, cách hiểu chặt hơn): `partial` khai rõ không suy diễn sai (lượt bị ngắt chưa chắc thiếu chi phí); lát nhận khoản không phụ thuộc thứ tự đọc hay thứ tự hai worktree xuất. Tiêu chí 2 (đường lùi): heuristic inode/mtime chỉ ảnh hưởng nhãn phân tích chi phí, đảo ngược được, tránh làm xt.py dài thêm khi đang sát trần dòng (ADR-0119). Tiêu chí 3 (đơn giản, test được): đường dẫn tường minh không đoán vị trí, CI và phiên sau chỉ rõ tệp.
- Đường lùi: phương án (2) hoặc (3) cho `partial`; (4) loop_record trả cờ + nới trần bằng ADR; (5) thêm vị trí mặc định bằng quyết định mới; (6) đổi `xt_flow._costs`

### D-700 · 2026-12-02T09:34:15+00:00 · T-5116: tám điểm SPEC §5 mơ hồ khi triển khai khối autonomy (declared, lỗi lọt, tuần lịch, baseline, window_short, change_failure, intervention_rate, hình dạng dữ liệu)

- Phương án: (1) Duyệt cách hiểu của executor: declared đọc ref HEAD lấy mức thấp hơn; L1 đếm sự cố có introduced_by khớp PR còn đường lùi đếm mọi sự cố; hai khung 7 ngày cuộn; baseline 56 ngày trước 28 ngày; window_short chỉ khi còn PR chưa qua 14 ngày; khoá triggered cho đường lùi; mở task ghi introduced_by · (2) Chặt hơn: L1 đếm cả sự cố không gắn PR, hoặc dùng tuần ISO trọn
- Chọn: Duyệt cách hiểu của executor: declared đọc ref HEAD lấy mức thấp hơn; L1 đếm sự cố có introduced_by khớp PR còn đường lùi đếm mọi sự cố; hai khung 7 ngày cuộn; baseline 56 ngày trước 28 ngày; window_short chỉ khi còn PR chưa qua 14 ngày; khoá triggered cho đường lùi; mở task ghi introduced_by
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: khối chỉ tư vấn (không cấp quyền), cách hiểu 1 là cái duy nhất dựng được ACC-116-5/6 bằng lệnh thật; cách chặt hơn làm ACC-116-6 không thấy hạ mức. Điểm yếu (lỗi lọt luôn 0 vì incident check ghi introduced_by null) được ghi nợ bằng task riêng thay vì ép đo sai
- Đường lùi: Đổi từng điểm bằng quyết định mới và sửa xt_flow.autonomy_*; khoá autonomy xoá được vì chưa nơi nào buộc đọc

### D-701 · 2026-12-02T10:11:02+00:00 · Chủ dự án bỏ kế hoạch đo baseline trên grant 1/2/3/4 CPU: phạm vi đo còn lại của T-5241/T-5244 và trạng thái chờ trong loop

- Phương án: (1) Bỏ hẳn đo 1/2/3/4 CPU (xác nhận D-680/D-682/D-683); ma trận chỉ còn 6 CPU và máy lớn; gỡ chờ-người T-5242/T-5243 vì đã xong trong PLAN; T-5241/T-5244 giữ phần 6 CPU/máy lớn · (2) Giữ đo 1/2/3/4 CPU như kế hoạch cũ
- Chọn: Bỏ hẳn đo 1/2/3/4 CPU (xác nhận D-680/D-682/D-683); ma trận chỉ còn 6 CPU và máy lớn; gỡ chờ-người T-5242/T-5243 vì đã xong trong PLAN; T-5241/T-5244 giữ phần 6 CPU/máy lớn
- Lý do (tiêu chí chất lượng cuối): Chủ dự án quyết định; tiêu chí 1: máy dưới 6 CPU không điều phối (D-683) nên số đo ở đó không ảnh hưởng mặc định nào, chỉ tốn giờ (gate-fast 1 CPU ~36 phút); sổ loop không còn chờ một việc đã bỏ
- Đường lùi: Mở lại bằng quyết định mới: khôi phục dòng 1/2/3/4 trong T-5241/T-5244 và nhánh C ≤ 4 của SPEC-resource-budget §mode

### D-702 · 2026-12-02T10:41:13+00:00 · T-5121: check L1 escaped_vs_baseline so phần gần nhất (PR merge 14 ngày đã đóng) với baseline trung bình theo 28 ngày — lệch đơn vị, nghiêng về phía đạt; chọn cách cân

- Phương án: (1) (a) giữ như chữ SPEC · (2) (b) quy baseline về cùng đơn vị 14 ngày (tốc độ lỗi lọt trên 14 ngày), sửa dòng SPEC §5.3, ACC-116-3 và ca test mới · (3) (c) cả hai phía cùng cửa sổ 14 ngày đã đóng
- Chọn: (b) quy baseline về cùng đơn vị 14 ngày (tốc độ lỗi lọt trên 14 ngày), sửa dòng SPEC §5.3, ACC-116-3 và ca test mới
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (cách hiểu chặt hơn): (a) làm phép so lệch về phía đạt nên cấp mức tự chủ cao hơn thực tế; (b) sửa đúng lệch với thay đổi nhỏ nhất, vẫn giữ baseline 56 ngày ổn định hơn cửa sổ 14 ngày của (c)
- Đường lùi: Quay về (a) bằng quyết định mới: đổi mẫu số baseline trong xt_flow.escaped_vs_baseline, SPEC §5.3 và giá trị mong đợi ACC-116-3

### D-703 · 2026-12-02T12:48:16+00:00 · T-5120: trần ký tự PROGRESS (8800 tổng, 5000 ưu tiên), cách giữ shellcheck sạch, phạm vi cảnh báo và sửa chữ '8 KB' lan rộng

- Phương án: (1) Duyệt: trần 8800/5000 (lấy dòng luật dài hơn, làm tròn xuống, vẫn ≥ 8192); PROGRESS_PRIORITY_CHARS chỉ nằm trong chú thích hook và test ghim từ đó; cảnh báo phần ưu tiên chỉ ở progress-check; sửa thêm LOOP-HARNESS-004 và mẫu PROGRESS.md; chữ '8 KB' ở nơi khác thành task T-5122 · (2) Export biến hoặc tắt shellcheck có lý do; đưa cảnh báo vào doctor; sửa luôn mọi chỗ '8 KB' trong PR này
- Chọn: Duyệt: trần 8800/5000 (lấy dòng luật dài hơn, làm tròn xuống, vẫn ≥ 8192); PROGRESS_PRIORITY_CHARS chỉ nằm trong chú thích hook và test ghim từ đó; cảnh báo phần ưu tiên chỉ ở progress-check; sửa thêm LOOP-HARNESS-004 và mẫu PROGRESS.md; chữ '8 KB' ở nơi khác thành task T-5122
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: số làm tròn xuống là cách hiểu chặt hơn và thoả ≥ 8192 của SPEC; không tắt shellcheck và không chạm doctor giữ phạm vi lát nhỏ, đảo ngược được (tiêu chí 2); chữ lỗi thời ở nhiều tệp là nợ tài liệu tách riêng, không trộn vào PR chạm hook
- Đường lùi: Đổi hằng số ở xt.py và hook theo quyết định mới; ADR-0125 đổi bằng ADR mới

### D-704 · 2026-12-02T13:43:50+00:00 · T-5119: cơ chế chặn của mẫu adapter OpenCode 2.x — ctx.tool.hook execute.before ném lỗi, permission.hook evaluate deny, hay cả hai

- Phương án: (1) A: execute.before gửi {tool,args,sessionID,cwd} cho xt_adapter.py opencode2 rồi throw khi deny; adapter lỗi với tool shell/ghi thì chặn (fail-closed); thêm tool patch cho host opencode2 · (2) B: permission.hook evaluate với effect deny (cách tài liệu ghi) · (3) C: A chính, B lớp phụ
- Chọn: A: execute.before gửi {tool,args,sessionID,cwd} cho xt_adapter.py opencode2 rồi throw khi deny; adapter lỗi với tool shell/ghi thì chặn (fail-closed); thêm tool patch cho host opencode2
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): đọc mã nguồn tag v2.4.3 thấy execute.before chặn được bằng ném lỗi; hook permission.evaluate không có tên tool/đối số, shell bị tách thành lệnh con và hook không chạy với tool không gọi assert nên guard mất ngữ cảnh nguyên lệnh (&&, --no-verify) — yếu hơn 1.x và lệch SPEC §8.2.2/ACC-119-1. Tiêu chí 3: A dùng chung nhánh parse với 1.x, đơn giản hơn C. Rủi ro: bằng chứng là mã nguồn ở tag chứ không phải tài liệu; mẫu ghi rõ chưa chạy thật trên OpenCode 2.x
- Đường lùi: Đổi sang B hoặc C bằng quyết định mới: sửa mẫu opencode-v2-xt.ts, nhánh parse của xt_adapter.py và fixture ACC-119-1/2

### D-705 · 2026-12-02T15:54:20+00:00 · PR 1010: adapter opencode2 còn cho qua bốn ca (CR đơn giữa dòng, đường trong ngoặc kép, U+0085 và ZWSP trước tiêu đề) — chặn thêm hay bám đúng đường OpenCode ghi

- Phương án: (1) A: giữ, adapter bám đúng đường OpenCode thật sự ghi (bốn ca không ghi .env/.autopilot/: tệp tên lạ trong docs/ hoặc OpenCode từ chối cả patch) · (2) B: chặn mọi dòng có '*** Add File:' giữa dòng hoặc có ký tự điều khiển
- Chọn: A: giữ, adapter bám đúng đường OpenCode thật sự ghi (bốn ca không ghi .env/.autopilot/: tệp tên lạ trong docs/ hoặc OpenCode từ chối cả patch)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: đối chiếu từng ca với parser OpenCode v2.4.3 cho thấy không ca nào ghi tệp được bảo vệ; B chặt hơn nhưng chặn nhầm nội dung hợp lệ (tài liệu có ví dụ patch) mà không thêm an toàn thực. Điểm tựa là port parser trong rv2/attack.py, nên mỗi lần OpenCode đổi parser phải chạy lại
- Đường lùi: Chuyển sang B bằng quyết định mới: thêm luật chặn dòng có tiêu đề giữa dòng hoặc ký tự điều khiển trong patch_paths

### D-706 · 2026-12-02T16:13:19+00:00 · PR 1010: tập khoảng trắng cắt tiêu đề patch của adapter dùng chung cho mọi host — theo tập JS, theo từng host, hay hợp ba tập

- Phương án: (1) Hợp của tập trim JS, White_Space của Rust (có U+0085) và ký tự mà regex cũ cắt (U+001C-U+001F); một hằng PATCH_TRIM chung cho mọi host · (2) Tập riêng theo host (JS cho opencode2, Rust cho codex)
- Chọn: Hợp của tập trim JS, White_Space của Rust (có U+0085) và ký tự mà regex cũ cắt (U+001C-U+001F); một hằng PATCH_TRIM chung cho mọi host
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: bản chỉ dùng tập JS làm codex hồi quy ở U+0085 (review bắt được, Codex thật 0.173.0 ghi .env); hợp tập chỉ thêm chặn nhầm theo hướng an toàn và có kiểm tự động trên mọi code point rằng không ký tự nào bản cũ cắt mà bản mới bỏ. Sửa lập luận D-705: OpenCode từ chối U+0085 chỉ đúng với opencode2, không đúng với codex
- Đường lùi: Tách tập theo host bằng quyết định mới: PATCH_TRIM thành bảng theo host trong xt_adapter.patch_paths

### D-707 · 2026-12-03T03:12:10+00:00 · T-3851: các điểm đặc tả parallel không nói thẳng (điểm so ở cây tuần tự, phạm vi mặc định của worktree đã đăng ký, task ngoài assigned, tên khoá state)

- Phương án: (1) Cách hiểu chặt và đơn giản: cây tuần tự so với HEAD và chỉ cảnh báo; worktree đăng ký luôn cho file PLAN và changelog.d/<ID|nhánh>.md; task ngoài assigned thì đỏ; khoá state là worktrees theo git-dir · (2) Cây tuần tự so từ merge-base với nhánh chính; task ngoài assigned chỉ cảnh báo
- Chọn: Cách hiểu chặt và đơn giản: cây tuần tự so với HEAD và chỉ cảnh báo; worktree đăng ký luôn cho file PLAN và changelog.d/<ID|nhánh>.md; task ngoài assigned thì đỏ; khoá state là worktrees theo git-dir
- Lý do (tiêu chí chất lượng cuối): Đúng và chặt hơn ở phần chặn; so với HEAD không cảnh báo lẫn file của task trước; file PLAN do máy tick, luật PLAN trong worktree song song thuộc T-3852
- Đường lùi: Đổi điểm so và danh sách phạm vi trong scripts/xt_parallel.py

### D-708 · 2026-12-03T03:25:55+00:00 · T-3851 đã bật song song mặc định trước khi có đăng ký worktree và mảnh changelog (T-3852): có cắt bản ở trạng thái này không

- Phương án: (1) Không cắt bản trước khi T-3852 xong · (2) Cắt bản kèm ghi chú dùng parallel: off
- Chọn: Không cắt bản trước khi T-3852 xong
- Lý do (tiêu chí chất lượng cuối): Ở dự án đích các PR cùng đợt dễ xung đột CHANGELOG và worktree chưa đăng ký chỉ cảnh báo; không phát hành là đường chặt và đảo ngược được
- Đường lùi: Cắt bản và ghi khoá parallel: off trong CHANGELOG

### D-709 · 2026-12-03T04:47:24+00:00 · T-3852: danh sách bị chặn trong worktree song song và cách hiểu trùng tên mảnh changelog

- Phương án: (1) Chặt theo §2.2: chặn cả CHANGELOG.md, BLUEPRINT*.md toàn tệp, loop decide, changelog compile; trùng tên = trùng khi bỏ khác hoa/thường và dạng Unicode · (2) Chỉ chặn đúng các tệp §2.2 liệt kê từng dấu tick, cho sửa nội dung BLUEPRINT và loop decide
- Chọn: Chặt theo §2.2: chặn cả CHANGELOG.md, BLUEPRINT*.md toàn tệp, loop decide, changelog compile; trùng tên = trùng khi bỏ khác hoa/thường và dạng Unicode
- Lý do (tiêu chí chất lượng cuối): Cách hiểu chặt hơn của §2.2; nới sau dễ hơn thu hẹp
- Đường lùi: Bớt mục trong danh sách chặn ở scripts/xt_parallel.py

### D-710 · 2026-12-03T05:31:06+00:00 · Lịch sử chạy gate/test/CI và commit lưu bền ở đâu để làm dữ liệu tối ưu (bổ sung D-681: manifest baseline đã giữ trong git, trace thô không)?

- Phương án: (1) Chỉ git và manifest baseline như hiện nay (không ghi từng lần chạy) · (2) Ghi mỗi lần chạy gate/test-weights vào sổ nối thêm cục bộ (gitignore), có lệnh xuất theo tháng vào research/data/history/ để commit, và lệnh nhập lịch sử CI từ gh; mọi trường qua redact, host chỉ ghi lớp máy · (3) Commit thẳng mỗi lần chạy vào repo
- Chọn: Ghi mỗi lần chạy gate/test-weights vào sổ nối thêm cục bộ (gitignore), có lệnh xuất theo tháng vào research/data/history/ để commit, và lệnh nhập lịch sử CI từ gh; mọi trường qua redact, host chỉ ghi lớp máy
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn: redact, không hostname/đường dẫn/argv thô; (2) đường lùi: sổ cục bộ xoá được, shard đã commit xoá bằng commit; (3) bền, đơn giản: nối thêm JSONL stdlib, xuất có chủ đích nên không tạo commit/xung đột mỗi lần gate và không phình repo; so với 1 thì có dữ liệu theo thời gian cho tối ưu, so với 3 thì không nhiễu lịch sử. CI chỉ giữ ngắn hạn nên phải nhập định kỳ. Số tách theo lớp máy (6 CPU khác 20 CPU).
- Đường lùi: Bỏ móc ghi trong dev-task.sh và xt_history.py, xoá research/data/history/ và sổ cục bộ; D-681 vẫn đủ cho manifest baseline.

### D-711 · 2026-12-03T06:01:29+00:00 · T-5244 lát 1: chốt sáu điểm thiết kế công cụ benchmark không có trong SPEC và đóng băng ngưỡng §2.6 trước khi đo

- Phương án: (1) Nhận cả sáu điểm như agent đề xuất (phiên khai bằng XT_RESOURCE_SESSION; mỗi round chạy cả hai arm xen kẽ chẵn/lẻ; bắt đầu = lần đầu thấy lease applied ≥ 1; so trung bình theo round, ngưỡng chờ giữ nguyên 1,25 × A1 không dung sai; ca solo chỉ xét overhead; thêm --pause/--cwd/--log-dir) và đóng băng ngưỡng §2.6 đúng cột đề xuất, không sửa sau khi đo · (2) Thêm dung sai bằng khoảng lấy mẫu 0,25 s vào ngưỡng chờ lâu nhất · (3) Đặt XT_CPU_SHARE_ID riêng cho mỗi phiên như task ghi
- Chọn: Nhận cả sáu điểm như agent đề xuất (phiên khai bằng XT_RESOURCE_SESSION; mỗi round chạy cả hai arm xen kẽ chẵn/lẻ; bắt đầu = lần đầu thấy lease applied ≥ 1; so trung bình theo round, ngưỡng chờ giữ nguyên 1,25 × A1 không dung sai; ca solo chỉ xét overhead; thêm --pause/--cwd/--log-dir) và đóng băng ngưỡng §2.6 đúng cột đề xuất, không sửa sau khi đo
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: giữ ngưỡng chặt, lỗi lấy mẫu chỉ làm kết luận nghiêng về giữ opt-in nên không mở nhầm; đặt XT_CPU_SHARE_ID làm khay bị bỏ qua (cpu_share_wrap không bọc) nên phép đo vô nghĩa. (2) đường lùi: tuỳ chọn là cờ CLI, đổi được. (3) đơn giản, theo chuẩn SPEC: không sửa ngưỡng sau khi đo; dung sai là sửa ngưỡng ngầm. Cột 'người duyệt sửa' của §2.6 để trống nghĩa là chủ dự án không đổi ngưỡng; phiên chính đóng băng chúng ở D này.
- Đường lùi: Đổi ngưỡng/cờ: sửa SPEC §2.6 và xt_resource_bench.py; mọi số đo lấy trước đó bị coi không hợp lệ và đo lại.

### D-712 · 2026-12-03T10:23:56+00:00 · Có tiếp tục benchmark và chọn mặc định chia sẻ CPU giữa các phiên (T-5244, T-5241 phần đo) hay để scheduler WSL/Windows lo?

- Phương án: (1) Tiếp tục đo T-5241/T-5244 trên nhiều mức CPU, kết luận mở hay giữ opt-in · (2) Dừng đầu tư: đóng T-5244 không làm, giữ cơ chế đã có ở chế độ opt-in, để WSL chia CPU; mở lại khi có triệu chứng thật
- Chọn: Dừng đầu tư: đóng T-5244 không làm, giữ cơ chế đã có ở chế độ opt-in, để WSL chia CPU; mở lại khi có triệu chứng thật
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-12-03. (1) an toàn: không đổi mặc định khi chưa có số. (2) đường lùi: mã đã merge giữ nguyên, opt-in. (3) đơn giản: scheduler WSL đã chia công bằng, benchmark tốn máy thật và công người; T-5251 (D-710) vẫn thu dữ liệu để quyết lại bằng số. T-5242/T-5243/T-5245 đã xong từ trước, không đổi. Ngưỡng đóng băng D-711 vẫn giữ cho lần mở lại.
- Đường lùi: Bỏ dấu đóng ở T-5244 trong PLAN-resource-2026-11-30.md, đo lại theo SPEC §2.6 và D-711

### D-713 · 2026-12-03T10:29:44+00:00 · SPEC-factory-parallel §2.3: điều kiện chung của worker reassign, trạng thái claim khi worker ở clone khác, thiết kế worker stop/claim/--replace-pr, và chi phí khi lượt trước chưa có commit riêng (AUD-HAR-682/683)

- Phương án: (1) Một danh sách điều kiện duy nhất ở §2.3 (§6 chỉ liên kết); không có mục đăng ký tại máy gọi = claim unknown; --replace-pr là phần của D-NNN giao lại, có scenario riêng; lượt 1 của lát mới có chi phí 0, lượt N>1 mà lượt trước chưa có trailer thì null và chỉ giao lại khi khai --assume-spent-usd trong D-NNN · (2) Giữ ba cách nêu rải rác, lượt 1 chưa commit coi là null và dừng lát · (3) Bỏ --replace-pr và worker stop, chỉ cho nhận lại PR
- Chọn: Một danh sách điều kiện duy nhất ở §2.3 (§6 chỉ liên kết); không có mục đăng ký tại máy gọi = claim unknown; --replace-pr là phần của D-NNN giao lại, có scenario riêng; lượt 1 của lát mới có chi phí 0, lượt N>1 mà lượt trước chưa có trailer thì null và chỉ giao lại khi khai --assume-spent-usd trong D-NNN
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: null không bao giờ bị đọc thành 0 ở lượt giao lại, phải có số chủ động khai trong D-NNN; lượt 1 chưa từng chạy thì 0 là đúng nghĩa. (2) đường lùi: mọi cờ là CLI, chưa có mã T-3853. (3) đơn giản, test được: một nguồn điều kiện, mỗi nhánh có scenario S-NNN. Phương án 2 vẫn để lát mới không chạy được; phương án 3 bỏ khả năng thay PR hỏng.
- Đường lùi: Revert PR sửa SPEC, mở lại AUD-HAR-682/683

### D-714 · 2026-12-03T12:49:19+00:00 · Chủ dự án yêu cầu nâng merge_autonomy từ L3 lên L4 (2026-12-03): có đổi xt.yaml không?

- Phương án: (1) Đổi merge_autonomy: L4, ghi rõ máy hiện xử L4 như L3 (chưa có nhánh mã riêng); lý do và đường lùi trong commit/PR · (2) Giữ L3 và giải thích L4 không thêm quyền
- Chọn: Đổi merge_autonomy: L4, ghi rõ máy hiện xử L4 như L3 (chưa có nhánh mã riêng); lý do và đường lùi trong commit/PR
- Lý do (tiêu chí chất lượng cuối): Người dùng có quyền cuối (AGENTS.md §1); khoá không thuộc HARD_GATED_KEYS; (1) an toàn: không nới quyền thật vì merge_check chỉ so < 3 và < 2, ngoại lệ cứng và guard giữ nguyên; (2) đường lùi một dòng; (3) trung thực: ghi rõ L4 chưa đổi hành vi máy. Đính chính sau rà #1030: bản đầu viết "làn kiến trúc vẫn có người" là sai ở repo này — `merge_hard_exceptions: auto` nên máy merge cả làn kiến trúc sau CI xanh; định nghĩa L4 (stop-points §Mức tự chủ) đòi làn kiến trúc có người nhưng máy chưa cưỡng chế. Guard và điểm dừng bắt buộc giữ nguyên.
- Đường lùi: Đặt lại merge_autonomy: L3 trong xt.yaml

### D-715 · 2026-12-03T13:23:41+00:00 · Nâng L4 thành mức có hành vi thật: phạm vi, điều kiện, và dùng gì để thử khi chưa có deploy production thật?

- Phương án: (1) L4 = L3 + phát hành canary tự động trong hàng rào: bậc canary trong deploy, cổng SLO đọc số đo perf/field tự quay lui, kill switch deploy halt; ngoại lệ cứng vẫn theo merge_hard_exceptions; thử bằng adapter giả trên repo khung rồi chờ chủ dự án có đích thật · (2) Chỉ đổi nhãn L4, không thêm mã · (3) L4 cũng gỡ guard và nhóm tiền/dữ liệu thật
- Chọn: L4 = L3 + phát hành canary tự động trong hàng rào: bậc canary trong deploy, cổng SLO đọc số đo perf/field tự quay lui, kill switch deploy halt; ngoại lệ cứng vẫn theo merge_hard_exceptions; thử bằng adapter giả trên repo khung rồi chờ chủ dự án có đích thật
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chọn theo đề xuất tốt nhất (2026-12-03). (1) đúng và an toàn: canary, SLO và kill switch là hàng rào đúng định nghĩa L4; không gỡ guard, tiền/dữ liệu thật vẫn cần người (phương án 3 bị loại). (2) đường lùi: tắt khoá xt.yaml thì về hành vi L3; mỗi lát một PR. (3) làm được trên cái đã có (xt_deploy: run/rollback/smoke/digest/grant-check, perf/field). Phương án 2 không đáp ứng yêu cầu tự chủ hơn. Chưa có production thật nên thử bằng adapter giả; ngưỡng SLO mặc định lấy từ ngân sách perf/field hiện có và là khoá HARD_GATED (người đổi).
- Đường lùi: Hạ merge_autonomy về L3, đóng các task T-5252…T-5259 chưa làm, tắt khoá canary trong xt.yaml

### D-716 · 2026-12-03T15:22:45+00:00 · Chủ dự án yêu cầu huỷ T-5241 (đo baseline 6 CPU) và T-5244 (benchmark và chọn mặc định chia CPU): PLAN-resource xử lý hai task này thế nào?

- Phương án: (1) Huỷ cả hai: đánh dấu [~] kèm lý do, gỡ khỏi PROGRESS; mã đã merge (T-5238…T-5240, T-5242/5243/5245/5251) giữ nguyên, chế độ chia CPU vẫn opt-in · (2) Giữ T-5241 mở chờ máy thật, chỉ đóng T-5244 như D-712
- Chọn: Huỷ cả hai: đánh dấu [~] kèm lý do, gỡ khỏi PROGRESS; mã đã merge (T-5238…T-5240, T-5242/5243/5245/5251) giữ nguyên, chế độ chia CPU vẫn opt-in
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-12-03. (1) an toàn: không đổi mặc định khi chưa có số; ngưỡng đóng băng D-711 không còn người đo nên không dùng. (2) đường lùi: chỉ đổi dấu trong PLAN, mã không đổi. (3) đơn giản: bỏ việc chờ người đổi .wslconfig; T-5251 vẫn thu dữ liệu nếu muốn mở lại.
- Đường lùi: Đổi [~] về [ ] ở T-5241/T-5244 trong PLAN-resource-2026-11-30.md, đo theo SPEC-resource-budget §2.6 và D-711

### D-717 · 2026-12-03T15:34:20+00:00 · Chủ dự án yêu cầu xoá luôn mã điều phối CPU (khay CPU ADR-0112/0113/0115/0121): gỡ tới đâu và xử lý ADR, SPEC, mục audit liên quan ra sao?

- Phương án: (1) Gỡ xt_cpu_share.py, xt_resource_registry.py, xt_resource_policy.py cùng test, các điểm nối (xt.py, xt_field.py, dev-task.sh, xt.yaml, install/pack) và biến XT_CPU_*/XT_RESOURCE_*; giữ xt_resource_baseline.py (đo cho sổ lịch sử T-5251); ADR cũ giữ nguyên làm lịch sử, thêm ADR mới thay thế; mục audit gắn với mã đã gỡ đóng bằng bác bỏ kèm lý do · (2) Chỉ tắt mặc định, giữ mã ở chế độ opt-in
- Chọn: Gỡ xt_cpu_share.py, xt_resource_registry.py, xt_resource_policy.py cùng test, các điểm nối (xt.py, xt_field.py, dev-task.sh, xt.yaml, install/pack) và biến XT_CPU_*/XT_RESOURCE_*; giữ xt_resource_baseline.py (đo cho sổ lịch sử T-5251); ADR cũ giữ nguyên làm lịch sử, thêm ADR mới thay thế; mục audit gắn với mã đã gỡ đóng bằng bác bỏ kèm lý do
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-12-03. (1) an toàn: bỏ bề mặt tin cậy lease/symlink/env còn nhiều nợ (AUD-HAR-634/635/637/642/646/647); gate quay về đường chạy cũ ceil(nproc/2) đã có sẵn khi khay tắt. (2) đường lùi: ADR-0112 §Đường lùi nêu cách bỏ hẳn; mã còn trong git, khôi phục bằng revert. (3) đơn giản: bỏ ~4000 dòng và 6 biến môi trường.
- Đường lùi: Revert PR gỡ mã điều phối CPU; ADR-0112/0113/0115/0121 còn nguyên

### D-718 · 2026-12-04T02:16:46+00:00 · T-3853 lát 1: ref nhận việc của worker đặt <lát> theo gì — tên mục ### hay task đầu của lát — và T-3853 chia lát thế nào?

- Phương án: (1) Tên mục ### của PLAN làm <lát> (slug), một PR cho cả T-3853 · (2) Task đầu của lát (cùng id sổ lát <plan>/<task đầu>), chia T-3853 thành bốn lát PR: nhận việc và đọc, reassign và stop, loop run --worktree, hàng đợi nhiều dự án
- Chọn: Task đầu của lát (cùng id sổ lát <plan>/<task đầu>), chia T-3853 thành bốn lát PR: nhận việc và đọc, reassign và stop, loop run --worktree, hàng đợi nhiều dự án
- Lý do (tiêu chí chất lượng cuối): (1) đúng: tên mục ### có dấu cách, tiếng Việt, đổi được khi sửa tiêu đề nên ref cũ mồ côi; task đầu của lát là định danh ổn định, trùng id sổ lát nên mọi số đo nối được. (2) đường lùi: ref chỉ là tên, đổi quy ước bằng một lát nhận việc mới. (3) nhỏ, đảo ngược được (P8): một PR cho cả F-133 vượt khả năng rà một lượt.
- Đường lùi: Đổi ref_name và parse_ref ở xt_worker.py, SPEC §2.3 về slug tên mục; ref đã tạo giữ làm lịch sử

### D-719 · 2026-12-04T03:06:54+00:00 · Nghiên cứu chế độ quyền Auto (research/2026-12-04-auto-mode.md): lát này làm tới đâu và duyệt PLAN-auto-mode-2026-12-04 thế nào?

- Phương án: (1) PR này chỉ gồm nghiên cứu, bằng chứng, PLAN 14 task T-5260…T-5273 và các quyết định; mọi thay đổi mã, hook, luật đi theo task riêng có Gate, mỗi task một PR · (2) Gộp luôn các sửa hook và guard (sổ từ chối, guard không trả allow ở Auto, subagent-stop) vào PR này · (3) Chỉ viết báo cáo nghiên cứu, không lập PLAN và không ghi quyết định
- Chọn: PR này chỉ gồm nghiên cứu, bằng chứng, PLAN 14 task T-5260…T-5273 và các quyết định; mọi thay đổi mã, hook, luật đi theo task riêng có Gate, mỗi task một PR
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: các thay đổi chạm .claude/ là sửa cấu hình agent, cần test payload giả và rà riêng từng cái; gộp vào một PR nghiên cứu sẽ không ai rà kỹ. Tiêu chí 2: PR chỉ tài liệu revert được không ảnh hưởng hành vi. Tiêu chí 3: bản nháp đã qua một lượt rà đối kháng độc lập ở effort xhigh, sửa 3 chỗ sai và thêm 2 lỗ thiết kế trước khi chốt; phương án 3 bỏ phí kết quả vì không có nhà cho việc tiếp theo
- Đường lùi: Revert PR nghiên cứu; PLAN chưa có task nào chạy nên không có gì phải gỡ thêm

### D-720 · 2026-12-04T03:07:12+00:00 · Khi phiên ở chế độ Auto (luật deny/ask → hook guard → bộ phân loại), vai trò của guard và của bộ phân loại trong khung là gì?

- Phương án: (1) Giữ deny + guard là lớp cứng do khung sở hữu và kiểm thử; bộ phân loại là lớp ngoài: không dựa vào nó để bỏ luật guard, không chép luật của nó vào guard, không tìm đường qua nó; khi phiên ở Auto hook của khung chỉ trả deny hoặc im lặng, không trả allow (PreToolUse Bash/MCP và PermissionRequest); ngoài Auto giữ ADR-0013/0014 · (2) Rút dần luật guard vì đã có bộ phân loại của Auto · (3) Tắt Auto bằng disableAutoMode, quay về dontAsk + allowlist hẹp cho mọi phiên
- Chọn: Giữ deny + guard là lớp cứng do khung sở hữu và kiểm thử; bộ phân loại là lớp ngoài: không dựa vào nó để bỏ luật guard, không chép luật của nó vào guard, không tìm đường qua nó; khi phiên ở Auto hook của khung chỉ trả deny hoặc im lặng, không trả allow (PreToolUse Bash/MCP và PermissionRequest); ngoài Auto giữ ADR-0013/0014
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: guard trả allow cho merge ở ba hook; tài liệu ghi PermissionRequest là nơi duyệt duy nhất khi Auto rơi về hỏi hoặc khi bật denyInsteadOfPrompting, và hook allow có thể thay việc rà — hook của repo không được là bên duyệt điều lớp ngoài đang xét (cách hiểu chặt hơn). Phương án 2 loại: bộ phân loại bỏ lọt 17 % theo số nhà cung cấp tự công bố, không chạy ở Manual/dontAsk/host khác, luật phía máy chủ không in ra được, repo không kiểm thử được. Phương án 3 loại: phiên tương tác hỏi liên tục và mất lớp bắt ca guard không có luật. Tiêu chí 3: một điều kiện theo permission_mode, test bằng payload giả
- Đường lùi: Bỏ điều kiện permission_mode trong guard (revert PR của T-5268); ADR-0013/0014 còn nguyên

### D-721 · 2026-12-04T03:07:14+00:00 · Phiên Auto vắng người có thể treo ở hộp thoại khi bộ phân loại chặn 3 lần liên tiếp hoặc 20 lần cộng dồn (ngưỡng không cấu hình được): khung xử lý thế nào?

- Phương án: (1) Ba bước theo thứ tự: (1) bị chặn là kết luận, không thử lại biến thể; (2) hook PermissionDenied chỉ ghi sổ siêu dữ liệu, không bao giờ trả retry, loop status báo số đếm như ước lượng chặn trên; (3) sau khi T-5268 vào mã, hướng dẫn chủ máy cân nhắc denyInsteadOfPrompting kèm đủ tác dụng phụ · (2) Hook PermissionDenied trả retry: true để agent thử lại · (3) Khuyên chạy bypassPermissions cho mọi lượt vắng người
- Chọn: Ba bước theo thứ tự: (1) bị chặn là kết luận, không thử lại biến thể; (2) hook PermissionDenied chỉ ghi sổ siêu dữ liệu, không bao giờ trả retry, loop status báo số đếm như ước lượng chặn trên; (3) sau khi T-5268 vào mã, hướng dẫn chủ máy cân nhắc denyInsteadOfPrompting kèm đủ tác dụng phụ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: retry biến hook của repo thành công cụ thúc agent làm lại điều vừa bị từ chối, ngược LOOP-STOP-025; bypassPermissions bỏ cả lớp bộ phân loại, chỉ chấp nhận trong container dùng một lần (LOOP-CTX-020). Sổ không lưu nguyên tool_input vì lệnh bị chặn dễ chứa bí mật. denyInsteadOfPrompting bỏ AskUserQuestion và tool Plan, biến ask thành từ chối và làm PermissionRequest thành nơi duyệt duy nhất — nên chỉ khuyên sau khi guard không còn trả allow ở Auto. Tiêu chí 3: hook chỉ ghi, fail-open, test bằng payload giả; có số rồi mới quyết tiếp (T-5269)
- Đường lùi: Gỡ hook PermissionDenied khỏi .claude/settings.json (revert PR của T-5261); sổ là tệp cục bộ, xoá được

### D-722 · 2026-12-04T03:07:29+00:00 · Auto mặc định chặn merge PR chưa có người duyệt (tài liệu chính thức; ruleset main đòi 0 lượt duyệt; 51/58 PR gần nhất do danh tính khác tác giả merge): ai merge PR trong khung?

- Phương án: (1) Khoá merge_actor ở xt.yaml: steward (mặc định) — phiên không gọi lệnh merge, pr next trả chờ + merge-watch, job steward trên CI merge ghim head; session — hành vi ADR-0013, chỉ khi chủ dự án đặt; human — chờ người; thiếu workflow steward thì trả việc cho người; chờ steward là chờ thụ động (không pr steward --apply, không workflow_dispatch, không đẩy commit hay đăng dấu nhằm kích merge sau khi bị chặn) · (2) Giữ nguyên: phiên thử merge, sau lần đầu bị bộ phân loại chặn trong phiên thì pr next chuyển sang chờ steward · (3) Khung khuyên sẵn chủ dự án thêm ngoại lệ merge vào autoMode của họ · (4) Chuyển sang auto-merge của GitHub và bắt buộc review ở ruleset
- Chọn: Khoá merge_actor ở xt.yaml: steward (mặc định) — phiên không gọi lệnh merge, pr next trả chờ + merge-watch, job steward trên CI merge ghim head; session — hành vi ADR-0013, chỉ khi chủ dự án đặt; human — chờ người; thiếu workflow steward thì trả việc cho người; chờ steward là chờ thụ động (không pr steward --apply, không workflow_dispatch, không đẩy commit hay đăng dấu nhằm kích merge sau khi bị chặn)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: mặc định của Auto đã được công bố nên thử rồi mới biết là cố ý chạm một kết luận đã biết (LOOP-STOP-025 theo cách hiểu chặt); do của pr next là đầu ra tool, không phải ý người dùng. Tiêu chí 2: đổi lại bằng một dòng xt.yaml. Tiêu chí 3: pr next vẫn là hàm thuần, test được; phương án 2 cần trạng thái phiên và phụ thuộc hook vắng mặt ở thread Project. Phương án 3 loại: gỡ một luật an toàn là quyền của chủ dự án, khung không mặc định hoá. Phương án 4 loại: đảo ADR-0036 và buộc mọi dự án đích có người duyệt; để ngỏ cho dự án có reviewer là người. Đổi hành vi dự án đích nên T-5265 kèm ADR mới thay một phần ADR-0013 và ghi chú phát hành
- Đường lùi: Đặt merge_actor: session trong xt.yaml của dự án để về hành vi ADR-0013; hoặc revert PR của T-5265

### D-723 · 2026-12-04T03:07:30+00:00 · Cấu hình bộ phân loại (autoMode) chỉ đọc từ settings người dùng, managed hoặc --settings, không đọc từ settings dự án: khung giúp dự án đích cấu hình thế nào?

- Phương án: (1) Phát hành tài liệu hướng dẫn cho chủ dự án (không phải tệp settings, không nằm trong tệp agent nạp làm chỉ dẫn): mục autoMode.environment nên khai, cách xem cấu hình hiệu lực và các lần bị chặn, denyInsteadOfPrompting kèm tác dụng phụ, disableAutoMode; không có dòng autoMode.allow chép sẵn; trình cài và agent không ghi ~/.claude/; doctor cảnh báo autoMode hoặc defaultMode auto đặt nhầm ở settings dự án; phiên cloud chỉ có server-managed settings, không tìm kênh khác · (2) Trình cài của khung tự ghi autoMode vào ~/.claude/settings.json của người dùng · (3) Đặt autoMode trong .claude/settings.json của dự án
- Chọn: Phát hành tài liệu hướng dẫn cho chủ dự án (không phải tệp settings, không nằm trong tệp agent nạp làm chỉ dẫn): mục autoMode.environment nên khai, cách xem cấu hình hiệu lực và các lần bị chặn, denyInsteadOfPrompting kèm tác dụng phụ, disableAutoMode; không có dòng autoMode.allow chép sẵn; trình cài và agent không ghi ~/.claude/; doctor cảnh báo autoMode hoặc defaultMode auto đặt nhầm ở settings dự án; phiên cloud chỉ có server-managed settings, không tìm kênh khác
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: agent hay trình cài tự ghi cấu hình bộ phân loại là tự nới quyền của mình (luật Self-Modification, ADR-0002); mẫu có dòng allow chép sẵn hoặc viết như lời cho phép sẽ thành nội dung cấp quyền khi agent đọc lại (Instruction Poisoning). Phương án 3 vô hiệu: tài liệu ghi bộ phân loại không đọc autoMode từ settings dự án vì repo có thể tự chèn luật allow. Tiêu chí 4: chủ dự án có một chỗ đọc đủ, tự quyết
- Đường lùi: Gỡ tài liệu hướng dẫn và cảnh báo doctor (revert PR của T-5266); không có tệp nào ngoài repo bị đụng tới

### D-724 · 2026-12-04T07:55:45+00:00 · PLAN-auto-mode: PR #1045 (T-5268) do phiên chính Opus viết nhận review INCONCLUSIVE theo ADR-0110 (không bao giờ clean); các task còn lại chạm hook/guard/settings/xt.py thì ai viết?

- Phương án: (1) Task chạm lớp bắt buộc review hoặc mã xt.py giao executor-deep (opus/medium, khai --author-effort medium) viết theo dòng PLAN, reviewer-alt rà; PR do phiên chính đã viết (#1045, bản nháp T-5261) chờ người review trên GitHub; phiên chính chỉ tự viết task chỉ tài liệu · (2) Phiên chính tiếp tục tự viết mọi task, mọi PR chờ người review · (3) Cho executor-deep viết lại y nguyên diff của #1045 để lấy review clean
- Chọn: Task chạm lớp bắt buộc review hoặc mã xt.py giao executor-deep (opus/medium, khai --author-effort medium) viết theo dòng PLAN, reviewer-alt rà; PR do phiên chính đã viết (#1045, bản nháp T-5261) chờ người review trên GitHub; phiên chính chỉ tự viết task chỉ tài liệu
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: đúng tuyến ADR-0110/D-625, không tự nâng reviewer, không sửa lời khai tác giả; phương án 3 là viết lại hình thức để né cổng LOOP-ORCH-005 — loại. Tiêu chí 2: PR đã viết giữ nguyên, người review được. Tiêu chí 3: PLAN đã khai exec: deep cho các task này; phương án 2 dồn mọi PR cho người, hàng đợi đứng.
- Đường lùi: Phiên chính tự viết lại task và ghi pr reviewed --inconclusive như cũ

### D-725 · 2026-12-04T10:11:02+00:00 · Duyệt ADR-0129 (thu hẹp allow tên trần Edit/Write/WebFetch)?

- Phương án: (1) Duyệt cả hai: WebFetch theo domain; blockWritesOutsideWorkingDirectories sau khi thử trên máy · (2) Chỉ WebFetch theo domain · (3) Giữ nguyên
- Chọn: Duyệt cả hai: WebFetch theo domain; blockWritesOutsideWorkingDirectories sau khi thử trên máy
- Lý do (tiêu chí chất lượng cuối): Chủ dự án duyệt 2026-12-04: lỗ ghi ngoài thư mục làm việc và WebFetch mọi URL là thật; việc 1 phải thử worktree/scratchpad/memory/loop trước khi bật; làm theo thứ tự PLAN hiện tại (T-5274, T-5275 sau T-5266)
- Đường lùi: Gỡ khoá blockWritesOutsideWorkingDirectories và trả WebFetch tên trần trong .claude/settings.json

### D-726 · 2026-12-04T11:29:18+00:00 · T-5265: cưỡng chế merge_actor thế nào (session chỉ chủ dự án đặt; repo khung để giá trị gì)?

- Phương án: (1) merge_actor vào HARD_GATED_KEYS (PR đổi khoá cần người merge), khoá hiệu lực = giá trị chặt hơn giữa cây làm việc và xt.yaml nhánh đích, giá trị lạ = human, merge-check của phiên áp khoá (steward → wait + merge-watch), job steward CI tôn trọng human; repo khung = steward · (2) Chỉ pr next đọc khoá từ cây làm việc, không vào HARD_GATED_KEYS, merge-check giữ nguyên · (3) Bỏ session, chỉ steward/human
- Chọn: merge_actor vào HARD_GATED_KEYS (PR đổi khoá cần người merge), khoá hiệu lực = giá trị chặt hơn giữa cây làm việc và xt.yaml nhánh đích, giá trị lạ = human, merge-check của phiên áp khoá (steward → wait + merge-watch), job steward CI tôn trọng human; repo khung = steward
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: phiên không tự hạ khoá về session trong PR của chính nó (đọc nhánh đích, PR đổi khoá cần người); giá trị lạ rơi về chặt nhất. Tiêu chí 2: giữ session cho chủ dự án muốn ADR-0013. Tiêu chí 3: repo khung có pr-steward.yml chạy steward --apply nên steward là thực tế; test khoá. Chi phí: dự án đích nâng bản có một lần người merge PR thêm dòng merge_actor; doctor cảnh báo thêm khi thiếu workflow steward
- Đường lùi: Đặt merge_actor: session trong xt.yaml (qua PR người merge) hoặc revert commit T-5265

### D-727 · 2026-12-04T12:05:22+00:00 · T-5265: PR chạm merge_actor có luôn cần người merge (D-726)?

- Phương án: (1) Chỉ khi khoá hiệu lực bị nới sang session (thứ bậc human > steward > session); thêm steward/đổi sang human máy merge · (2) Mọi thay đổi khoá đều cần người (D-726 cũ)
- Chọn: Chỉ khi khoá hiệu lực bị nới sang session (thứ bậc human > steward > session); thêm steward/đổi sang human máy merge
- Lý do (tiêu chí chất lượng cuối): Chủ dự án hỏi 2026-12-04 vì sao vẫn merge tay; tiêu chí 1 vẫn giữ: phiên không tự hạ về session (nới luôn cần người, khoá hiệu lực vẫn lấy giá trị chặt hơn cây/nhánh đích); tiêu chí 4: bỏ một lần merge tay vô ích cho PR T-5265 và mỗi lần dự án đích nâng bản
- Đường lùi: Trả merge_actor về HARD_GATED_KEYS như D-726

### D-728 · 2026-12-04T12:53:21+00:00 · T-5272: chặn pr steward --apply trong phiên agent thế nào?

- Phương án: (1) Guard luôn chặn steward --apply trong phiên (mã MERGE_INELIGIBLE, mọi dạng gọi kể cả python3 -I/dev-task.sh/token mờ sau pr); xt.py tự từ chối --apply ngoài job CI (GITHUB_ACTIONS + GITHUB_RUN_ID số + GITHUB_EVENT_PATH có thật, và không phải phiên agent); --human cho người chạy tay ngoài phiên · (2) Guard xét từng PR qua merge-check theo merge_actor, cho qua khi đủ điều kiện · (3) Chỉ xt.py tự từ chối, guard không đổi
- Chọn: Guard luôn chặn steward --apply trong phiên (mã MERGE_INELIGIBLE, mọi dạng gọi kể cả python3 -I/dev-task.sh/token mờ sau pr); xt.py tự từ chối --apply ngoài job CI (GITHUB_ACTIONS + GITHUB_RUN_ID số + GITHUB_EVENT_PATH có thật, và không phải phiên agent); --human cho người chạy tay ngoài phiên
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: steward --apply là merge, phiên agent không merge khi steward lo (D-722/D-726); biến CI giả được nên hàng rào thật trong phiên là guard, xt.py là lớp thứ hai; luật mới là tập cha luật cũ (so 3530 lệnh, 0 ca lỏng hơn). Tiêu chí 3: một mã chung với merge chưa đủ điều kiện; pr-steward.yml không đổi
- Đường lùi: Revert commit T-5272 (guard.py, xt_merge_actor.py, xt.py)

### D-729 · 2026-12-04T14:45:35+00:00 · Cho phiên dọn /tmp của dự án mình thế nào (chủ dự án: dự án nào xoá /tmp/<tiền tố của dự án đó>)?

- Phương án: (1) Lệnh riêng xt.py tmp-clean: chỉ xoá con trực tiếp của thư mục tạm có tên bắt đầu bằng tiền tố dự án (mặc định xt-), cùng chủ, không đi theo symlink, mặc định chỉ xoá mục cũ hơn ngưỡng, có --dry-run; không đụng settings deny và guard · (2) Sửa deny Bash(rm -rf /*) và luật guard để cho rm -rf /tmp/xt-* · (3) Giữ nguyên, chủ dọn tay
- Chọn: Lệnh riêng xt.py tmp-clean: chỉ xoá con trực tiếp của thư mục tạm có tên bắt đầu bằng tiền tố dự án (mặc định xt-), cùng chủ, không đi theo symlink, mặc định chỉ xoá mục cũ hơn ngưỡng, có --dry-run; không đụng settings deny và guard
- Lý do (tiêu chí chất lượng cuối): Chủ dự án cho ngoại lệ 2026-12-04, chỉ tiền tố của chính dự án (xt-*; xw-* của X-Workspace). Tiêu chí 1: deny glob không loại trừ được một thư mục con nên sửa nó là nới cả cây gốc; lệnh có kiểm tiền tố thu hẹp đúng phạm vi và test được. Tiêu chí 2: không đổi settings/guard, gỡ lệnh là hết ngoại lệ
- Đường lùi: Gỡ lệnh tmp-clean và module xt_tmpclean

### D-730 · 2026-12-04T15:34:32+00:00 · Phạm vi tự đổi cấu hình GitHub qua API?

- Phương án: (1) Mọi repo thuộc www-donghanhcungban-org tự động hoàn toàn (đọc GET trước, ghi giá trị cũ làm đường lùi, đổi nhỏ từng bước, kiểm lại); repo ngoài tài khoản cần người · (2) Chỉ repo khung X-Templates · (3) Không tự đổi, chỉ lập danh sách cho người
- Chọn: Mọi repo thuộc www-donghanhcungban-org tự động hoàn toàn (đọc GET trước, ghi giá trị cũ làm đường lùi, đổi nhỏ từng bước, kiểm lại); repo ngoài tài khoản cần người
- Lý do (tiêu chí chất lượng cuối): Chủ dự án cho phép 2026-12-04 bằng văn bản: dự án thuộc tài khoản này tự động hoàn toàn, dự án đích ngoài tài khoản cần người cho phép. Tiêu chí 1: giữ nguyên hàng rào guard/bộ phân loại (bị chặn là kết luận) và luôn lưu giá trị cũ; tiêu chí 2: mỗi đổi đảo ngược được bằng một lệnh PATCH/PUT ngược
- Đường lùi: Chủ thu hồi quyền; khôi phục từng cài đặt từ bảng giá trị cũ trong docs/ops/

### D-731 · 2026-12-04T15:53:47+00:00 · Chuyển repo khung sang tổ chức GitHub để dùng merge queue?

- Phương án: (1) Không chuyển lúc này; steward theo sự kiện đã sửa là đủ; xét lại khi có bằng chứng merge queue dùng được và chi phí đổi URL/secret/environment chấp nhận được · (2) Chuyển một repo thử trước · (3) Chuyển ngay repo khung
- Chọn: Không chuyển lúc này; steward theo sự kiện đã sửa là đủ; xét lại khi có bằng chứng merge queue dùng được và chi phí đổi URL/secret/environment chấp nhận được
- Lý do (tiêu chí chất lượng cuối): Chủ dự án giao quyền quyết (2026-12-04). Tiêu chí 1: tài liệu GitHub không xác nhận merge queue dùng được cho repo public của tổ chức Free, còn chuyển repo khó đảo ngược hoàn toàn (URL, App phát hành, environment xt-release, ruleset chưa rõ có giữ không). Tiêu chí 3: lợi ích đã đạt bằng cách sửa trigger steward (workflow_run nghe mọi workflow có check)
- Đường lùi: Không có gì để lùi; muốn chuyển thì thử một repo nhỏ trước theo bước ở docs/ops/GITHUB-SETTINGS-2026-12-04.md

### D-732 · 2026-12-04T22:38:50+00:00 · Reviewer ở bậc cao nhất của bảng tuyến (opus/high, ADR-0110) có được ghi clean bất kể bậc của người viết không?

- Phương án: (1) Có: reviewer/reviewer-alt ở đúng trần cố định (opus, effort high) nhận clean với mọi người viết; model/effort khai sai bị từ chối như cũ · (2) Không: giữ LOOP-ORCH-005 (reviewer phải cao hơn người viết); diff của phiên chính opus ≥ high chỉ ghi inconclusive
- Chọn: Có: reviewer/reviewer-alt ở đúng trần cố định (opus, effort high) nhận clean với mọi người viết; model/effort khai sai bị từ chối như cũ
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-12-05: đã reviewer là cao nhất rồi thì hợp lệ hết, không cần biết người code là ai. Tiêu chí 1: review độc lập ở trần vẫn là kiểm tra thật và hai reviewer đã rà #1054; cái giá là bỏ ràng buộc cao hơn người viết — nợ rủi ro được chấp nhận, ghi vào ADR; không khai gian vì máy vẫn đối chiếu lời khai reviewer với trần
- Đường lùi: ADR mới thay ADR-0131, khôi phục review_capability_error cũ; dấu review đã ghi giữ nguyên

### D-733 · 2026-12-05T02:18:31+00:00 · Reviewer chuẩn là model nào, effort nào, và có cần biết người viết không?

- Phương án: (1) Reviewer là model bậc ngay dưới frontier của mọi nhà cung cấp (Claude: Opus; Codex: gpt-6.2-sol); reviewer effort high, reviewer-alt effort xhigh, max cấm; ở trần thì nhận clean với mọi người viết · (2) Chỉ Opus/high được miễn như ADR-0131; Codex Sol vẫn phải cao hơn người viết · (3) Cho cả effort max và bậc frontier làm reviewer
- Chọn: Reviewer là model bậc ngay dưới frontier của mọi nhà cung cấp (Claude: Opus; Codex: gpt-6.2-sol); reviewer effort high, reviewer-alt effort xhigh, max cấm; ở trần thì nhận clean với mọi người viết
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-12-05: reviewer là model mới nhất dưới frontier một bậc của tất cả nhà cung cấp, high hoặc xhigh là cao nhất, không cần biết người viết. Tiêu chí 1: reviewer độc lập ở trần là kiểm tra thật; máy vẫn từ chối khai vượt trần (max, frontier) và reviewer dưới trần vẫn theo luật năng lực cũ. Tiêu chí 3: đơn giản và theo bảng bậc, không khoá cứng tên họ (suy ra top-1 từ MODEL_TIER nên nhà cung cấp mới có bậc cùng thang tự vào).
- Đường lùi: ADR mới thay ADR-0132; trả at_ceiling về họ opus và effort high, EFFORT_CEILING về high; sync-codex để trả reviewer-alt về high

### D-734 · 2026-12-05T02:19:04+00:00 · Có đưa khoá attribution (tắt ghi công AI) vào settings của khung và dự án đích không?

- Phương án: (1) Có: khoá attribution trong .claude/settings.json, install.py chỉ thêm khi dự án chưa đặt attribution hay includeCoAuthoredBy · (2) Không: chỉ nhắc trong AGENTS.md · (3) Dạng attribution=false
- Chọn: Có: khoá attribution trong .claude/settings.json, install.py chỉ thêm khi dự án chưa đặt attribution hay includeCoAuthoredBy
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu 2026-12-05 áp cho cả dự án đích. Tiêu chí 1: dạng object chạy trên bản cũ, dạng false làm bản cũ bỏ cả settings; không đè khoá của dự án. Tiêu chí 2: guard ai_attribution giữ nguyên làm lớp chặn cuối.
- Đường lùi: Gỡ khoá attribution khỏi settings.json và _merge_attribution khỏi install.py

### D-735 · 2026-12-05T02:27:15+00:00 · Bảng bậc model theo nhà cung cấp lấy từ đâu để tự nhận diện mà không cho dự án đích nới luật review?

- Phương án: (1) Đọc model-tiers.json của khung lúc chạy, ghim bằng băm nội dung đóng trong mã (xt_tiers.PIN); lệch/thiếu → bảng rỗng (fail-closed) · (2) Sinh dict trong mã từ model-tiers.json bằng lệnh sinh + test khớp · (3) Đọc thẳng JSON không ghim
- Chọn: Đọc model-tiers.json của khung lúc chạy, ghim bằng băm nội dung đóng trong mã (xt_tiers.PIN); lệch/thiếu → bảng rỗng (fail-closed)
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chọn 2026-12-05. Tiêu chí 1: băm đóng trong mã cổng giữ hàng rào ADR-0114 (dự án sửa bảng thì lệch băm, bảng rỗng, reviewer không vào được trần, doctor báo). Tiêu chí 3: một nguồn là model-tiers.json; thêm nhà cung cấp chỉ sửa bảng và đặt lại PIN, không sửa dict; xt.py giảm khối dict cứng. Tiêu chí 2: xt.py chạy lẻ vẫn chạy với bảng rỗng.
- Đường lùi: ADR mới thay ADR-0134: trả hai dict CLAUDE_MODEL_TIERS/CODEX_MODEL_TIERS vào xt.py, gỡ xt_tiers.py và các dòng đăng ký ở install.py, xt_pack.py, xt.yaml

### D-736 · 2026-12-05T03:55:15+00:00 · Cách để chạy tối đa 3 việc song song trên nhánh riêng mà không tranh tài nguyên, vẫn theo quy trình merge

- Phương án: (1) Hạ mặc định đợt song song 4 xuống 3, giữ nguyên quy tắc worktree, files không giao và hàng merge theo số PR; CPU do hệ điều hành chia (ADR-0126) · (2) Thêm khoá flock xếp hàng gate giữa các worktree · (3) Khôi phục khay CPU hoặc lease
- Chọn: Hạ mặc định đợt song song 4 xuống 3, giữ nguyên quy tắc worktree, files không giao và hàng merge theo số PR; CPU do hệ điều hành chia (ADR-0126)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: cách ít bề mặt nhất không đổi luật merge; tranh chấp file đã chặn bởi files đôi một không giao và hàng merge theo số PR. Tiêu chí 2: ADR-0126 đã gỡ điều phối CPU theo yêu cầu chủ dự án nên không khôi phục; khoá flock có nguy cơ làm gate chạy trong hook commit chờ quá hạn, chưa có số đo. Tiêu chí 3: đổi một hằng số kèm test.
- Đường lùi: Đặt lại WAVE_MAX_DEFAULT = 4 và các chữ mặc định 4; ADR mới thay ADR-0135

### D-737 · 2026-12-05T09:34:12+00:00 · install.py gộp luật WebFetch(domain:…) của khung vào dự án đích khi nào?

- Phương án: (1) Luôn gộp vào mọi dự án đích · (2) Chỉ gộp khi dự án đã có luật WebFetch (trần hay domain)
- Chọn: Chỉ gộp khi dự án đã có luật WebFetch (trần hay domain)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): trước đây WebFetch trần của khung không được gộp sang dự án đã cài, nên gộp domain vô điều kiện sẽ nới quyền tải web cho dự án chưa từng cho; cài mới vẫn nhận danh sách của khung.
- Đường lùi: Đổi _framework_allow trong scripts/install.py về không kiểm project; cập nhật test và CHANGELOG.

### D-738 · 2026-12-05T10:01:01+00:00 · Sau rà #1066, install.py có gộp luật WebFetch(domain:…) vào dự án đã cài không (thay D-737)?

- Phương án: (1) Giữ gộp khi dự án đã có WebFetch (D-737) · (2) Bỏ bước gộp, chỉ cài mới nhận danh sách
- Chọn: Bỏ bước gộp, chỉ cài mới nhận danh sách
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: rà độc lập chỉ ra bước gộp không bao giờ thu hẹp quyền, chỉ nới (dự án chỉ có luật domain nhận thêm 14 host, dự án có WebFetch trần bị rộng thêm danh sách mạng của sandbox), và manifest cũ có ghi allow nên lý do ở D-737 sai. Bỏ bước gộp là phương án chặt hơn và ít mã hơn.
- Đường lùi: Khôi phục _framework_allow và merge_permissions của PR này, thêm test; hoặc làm việc gỡ WebFetch trần theo manifest.

### D-739 · 2026-12-05T14:55:45+00:00 · ADR L4 (T-5252): L4 độc lập với merge_hard_exceptions hay phụ thuộc, và lên/hạ mức thế nào?

- Phương án: (1) L4 chỉ thêm quyền thăng cấp canary tự động ở deploy; không đổi quyền merge; canary_* vào HARD_GATED_KEYS; lên mức do chủ khai, hạ mức tự động theo số đo · (2) L4 kéo theo nới merge_hard_exceptions (làn kiến trúc tự động) · (3) L4 tự lên mức khi đủ số đo
- Chọn: L4 chỉ thêm quyền thăng cấp canary tự động ở deploy; không đổi quyền merge; canary_* vào HARD_GATED_KEYS; lên mức do chủ khai, hạ mức tự động theo số đo
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): quyền nới chỉ ở một chỗ (thăng cấp canary), có cổng SLO và kill switch; không nới merge; hạ mức tự động nhưng nâng mức do người khai nên một lỗi đo không tự cấp thêm quyền; tiêu chí 2: hạ về L3 là lùi hoàn toàn
- Đường lùi: Đặt merge_autonomy: L3 trong xt.yaml; ADR mới thay ADR-0136

### D-740 · 2026-12-05T15:37:18+00:00 · T-5255 cần sửa xt.py (đúng trần dòng): làm móc canary thế nào?

- Phương án: (1) A: task móc riêng T-5279 sau T-5254 — chuyển ~60 dòng (_print_deploy_status, _deploy_metrics, _dev_receipt) sang xt_deploy.py lấy chỗ, rồi thêm móc (sổ nhận canary, sự kiện kind canary, rẽ nhánh ở _dev_execute, canary_* vào HARD_GATED_KEYS); T-5255/5256/5257 sau đó chỉ chạm xt_deploy.py · (2) B: refactor tách cả trình tự deploy sang xt_deploy.py trước, rồi mới làm canary · (3) C: nới trần dòng xt.py bằng ADR
- Chọn: A: task móc riêng T-5279 sau T-5254 — chuyển ~60 dòng (_print_deploy_status, _deploy_metrics, _dev_receipt) sang xt_deploy.py lấy chỗ, rồi thêm móc (sổ nhận canary, sự kiện kind canary, rẽ nhánh ở _dev_execute, canary_* vào HARD_GATED_KEYS); T-5255/5256/5257 sau đó chỉ chạm xt_deploy.py
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 3 (bền, đơn giản, theo chuẩn tách module của scripts/AGENTS.md) và 2 (đường lùi nhỏ): A là bước nhỏ nhất đủ mở đường, không đổi hành vi, không nới trần; B lớn hơn cần thiết và kéo thêm PR; C đi ngược hướng tách module. Tuần tự sau T-5254 vì cùng sửa xt.py
- Đường lùi: Hoàn tác PR T-5279 (chuyển lại hàm, gỡ móc); canary mất đường vào deploy run

### D-741 · 2026-12-05T23:30:55+00:00 · Dưới L4 mà dự án đã khai canary_envs cho một env: deploy run --env <env> chạy thế nào? (SPEC-l4-canary §2.1/§2.7 chưa nói; hôm nay lên thẳng 100%)

- Phương án: (1) A: lên thẳng 100% như hôm nay (canary_envs chỉ có hiệu lực ở L4) · (2) B: từ chối exit 2 trước mọi tác động lên đích, lời nhắc bỏ canary_envs hoặc nâng merge_autonomy lên L4 · (3) C: vẫn đòi bậc canary nhưng thăng cấp cần người (deploy promote)
- Chọn: B: từ chối exit 2 trước mọi tác động lên đích, lời nhắc bỏ canary_envs hoặc nâng merge_autonomy lên L4
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): máy tự hạ L4 về L3 khi lỗi lọt xấu hơn baseline (ADR-0136 §5), nên phương án A biến đúng lúc chất lượng xấu đi thành đẩy production lên 100% không qua canary; C thêm lệnh và trạng thái chưa có SPEC; B an toàn, đơn giản, test được, và người gỡ được bằng cách đổi canary_envs (khoá cổng, chỉ người) hoặc nâng mức. Rollback không bị chặn (D-743) nên đường lùi production luôn mở
- Đường lùi: Sửa xt_deploy.canary_config trả None dưới L4 (hành vi cũ ở T-5279) và gỡ test từ chối; ADR mới nếu đổi ý hẳn

### D-742 · 2026-12-05T23:31:08+00:00 · Số đo canary (requests, errors, p95_ms đã kiểm) ghi ở đâu trong sổ DEPLOYS.json? (SPEC-l4-canary §2.6 gạch 3)

- Phương án: (1) A: trường metrics tuỳ chọn trong object envs.<E>.canary · (2) B: chỉ ghi trong sự kiện kind canary (nối thêm, không sửa), object canary giữ nguyên 9 trường cố định của §2.6
- Chọn: B: chỉ ghi trong sự kiện kind canary (nối thêm, không sửa), object canary giữ nguyên 9 trường cố định của §2.6
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 3 (bền, đơn giản, test được): sự kiện là nhật ký chỉ nối thêm nên số đo không bị ghi đè và kiểm hình đã có (xt_deploy.canary_event_problem); object canary là trạng thái hiện tại nên giữ nhỏ và hình cố định; A thêm hai nơi chứa cùng dữ kiện dễ lệch nhau. T-5256 chỉ phải nới hình sự kiện, và nới percent trong object cho phép 100 khi state=promoted (review #1079 🟢-5)
- Đường lùi: Thêm trường metrics tuỳ chọn vào canary_problem ở xt_deploy.py; sổ cũ vẫn đọc được vì trường tuỳ chọn

### D-743 · 2026-12-05T23:31:11+00:00 · deploy rollback --env E khi sổ đang có canary chạy (canary.state=canary): chặn hay cho chạy? (review #1079 🟢-3: rollback chạy nhưng canary.state vẫn là canary nên mọi deploy run sau bị S-810 chặn)

- Phương án: (1) A: chặn rollback, chỉ cho deploy halt (kill switch) · (2) B: cho rollback chạy như hôm nay và ghi canary.state=rolled_back (kèm lý do) trong cùng bản ghi sổ
- Chọn: B: cho rollback chạy như hôm nay và ghi canary.state=rolled_back (kèm lý do) trong cùng bản ghi sổ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 và 2 (an toàn, giữ đường lùi): rollback là hướng an toàn nhất của production; chặn nó (A) làm mất khả năng lùi — đột biến M6 ở review #1079 cho thấy đúng hậu quả (exit 2 'canary chưa có'); B đóng khe hở trạng thái cũ mà không thêm đường vào. deploy halt vẫn là kill switch riêng, không cần quyền deploy (T-5257)
- Đường lùi: Thêm kiểm trong _dev_execute: sổ có canary.state=canary thì rollback exit 2 và trỏ deploy halt; gỡ phần ghi rolled_back

### D-744 · 2026-12-06T00:04:51+00:00 · Kiểm canary_envs (dạng, thuộc deploy_envs, khác dev) chạy ở mọi mức và mọi env — gồm deploy run --env dev và dưới L4 — hay chỉ khi env thuộc canary_envs ở L4? (lát sửa nợ #1079)

- Phương án: (1) A: chỉ kiểm khi mức ≥ L4 và env thuộc canary_envs (lỏng, sai dạng ở dưới L4 vẫn đi đường cũ) · (2) B: kiểm ở mọi mức và mọi env khi canary_envs có giá trị, sai thì exit 2 trước khi đụng đích
- Chọn: B: kiểm ở mọi mức và mọi env khi canary_envs có giá trị, sai thì exit 2 trước khi đụng đích
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): cấu hình canary sai dạng (prod,edge, PROD, [prod]) lặng lẽ đi đường cũ làm production lên thẳng 100% mà không qua canary; B phát hiện sớm, cùng luật D-741, test được. Giá phải trả: dự án khai canary_envs gồm dev bị chặn cả deploy run --env dev cho tới khi sửa khai báo — người gỡ được bằng cách sửa canary_envs. Khi canary_envs trống không đọc khoá nào (S-816)
- Đường lùi: Giới hạn _canary_keys_problem về mức ≥ L4 và env thuộc canary_envs; gỡ test tương ứng

### D-745 · 2026-12-06T00:04:52+00:00 · merge_autonomy: gác bằng HARD_GATED_KEYS (mọi đổi là ngoại lệ cứng, như ADR-0136 §5 ghi) hay chỉ khi PR NÂNG mức (hạ mức tự do), cùng luật chỉ-nới của merge_actor?

- Phương án: (1) A: thêm merge_autonomy vào HARD_GATED_KEYS — mọi thay đổi, kể cả hạ mức, thành ngoại lệ cứng · (2) B: ngoại lệ cứng chỉ khi nâng mức hoặc lặp khoá (xt_merge_actor.autonomy_raised); hạ mức không bị giữ
- Chọn: B: ngoại lệ cứng chỉ khi nâng mức hoặc lặp khoá (xt_merge_actor.autonomy_raised); hạ mức không bị giữ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 và 2: nâng mức là nới quyền tự động nên cần giữ; hạ mức là thắt lại (máy tự hạ L4 về L3 khi lỗi lọt xấu đi, ADR-0136 §5) nên chặn nó làm mất đường lùi an toàn. B cùng luật loosened() của merge_actor, đơn giản và test được. Lệch chữ ADR-0136 §5 ('khoá đã nằm trong HARD_GATED_KEYS') nhưng đúng tinh thần; ghi lệch ở AUD-HAR-760/765, ADR không sửa (ADR cũ bất biến)
- Đường lùi: Thêm merge_autonomy vào HARD_GATED_KEYS và gỡ autonomy_raised khỏi loosened()

### D-746 · 2026-12-06T00:38:03+00:00 · canary_envs trống mà có khoá canary_* khác (tên sai như canary_env, gạch nối, danh sách khối YAML, canary_shift_<env> ngoài canary_envs): deploy run đi đường cũ (lên 100%) hay từ chối? (review #1082 🟠-1; SPEC S-816 hiện: canary_envs trống → không canary_* nào được đọc)

- Phương án: (1) A: giữ S-816 nguyên chữ — canary_envs trống thì không đọc khoá canary_* nào, đi đường cũ · (2) B: canary_envs trống/null/[] mà có BẤT KỲ khoá canary_* khác → exit 2 trước mọi tác động lên đích; dự án không có khoá canary_* nào vẫn y hệt cũ; null/[] không kèm khoá khác coi là trống
- Chọn: B: canary_envs trống/null/[] mà có BẤT KỲ khoá canary_* khác → exit 2 trước mọi tác động lên đích; dự án không có khoá canary_* nào vẫn y hệt cũ; null/[] không kèm khoá khác coi là trống
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): ý định canary rõ ràng (đã khai canary_percent hay canary_shift_prod) nhưng gõ sai tên khoá hoặc sai dạng YAML thì A lặng lẽ đẩy production lên thẳng 100% — cùng lớp lỗi D-741/D-744 muốn đóng, và sau T-5255 là khe hở thật; B cùng luật, rẻ, test được, người gỡ bằng cách xoá khoá canary_* hay sửa canary_envs. Dự án không dùng canary không bị ảnh hưởng (không có khoá canary_*)
- Đường lùi: Gỡ nhánh kiểm khoá canary_* khi canary_envs trống ở xt_deploy.canary_config và trả S-816 về chữ cũ

### D-747 · 2026-12-06T01:36:39+00:00 · T-5255: chấp nhận ba chỗ lệch spec của executor (từ chối canary khi chưa có current đã xác nhận hoặc ứng viên trùng current; kiểm guard lệnh canary trong canary_run sau approve_candidate; bộ lọc khoá S-819 không phân biệt hoa thường) và AUD-HAR-769 (deploy run vào canary in 'deployed' và ghi sự kiện lát deployed khi bản mới chưa thăng cấp): sửa ngay ở xt.py hay để T-5256?

- Phương án: (1) A: chấp nhận ba lệch, sửa AUD-HAR-769 trong T-5255 (chạm xt.py, in trạng thái canary, bỏ sự kiện lát deployed) · (2) B: chấp nhận ba lệch, để AUD-HAR-769 cho T-5256 (cùng lát ghi phát hành khi thăng cấp, được chạm xt.py trong trần dòng)
- Chọn: B: chấp nhận ba lệch, để AUD-HAR-769 cho T-5256 (cùng lát ghi phát hành khi thăng cấp, được chạm xt.py trong trần dòng)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 và 3: ba lệch đều chặt hơn spec, có đường gỡ và test. AUD-HAR-769 là sai lệch thông báo/số đo lát, không phải đường vào production; sửa đúng cần quyết định luồng phát hành khi thăng cấp, vốn là việc của T-5256 — sửa sớm ở T-5255 dễ làm lại. Hạn chế: tới T-5256, lead time/số lần deploy của dự án dùng canary tính lần cài canary là một lần deploy; canary chỉ bật khi người khai canary_envs ở L4. Ghi AUD-HAR-769 mở, hạn 2026-12-15, và thêm vào PLAN T-5256
- Đường lùi: Sửa AUD-HAR-769 ngay bằng nhánh canary ở xt.py (in trạng thái, bỏ sự kiện lát deployed); gỡ test chặn canary khi chưa có current

### D-748 · 2026-12-06T02:14:51+00:00 · Review #1084 (merged) có 🔴: sau khi vào canary khung không còn đường lùi đúng (deploy canary/halt còn stub; rollback lấy previous nên null → exit 2, hoặc lùi về bản cũ hơn bản đang phục vụ). Sửa thế nào và theo thứ tự nào so với T-5256/T-5257?

- Phương án: (1) A: gộp vào T-5257 (halt) làm sau T-5256 · (2) B: tạo T-5280 'sửa nợ rà #1084' làm TRƯỚC T-5257 và sau T-5256: rollback khi canary.state=canary nhắm vào current (digest của current làm bản quay về), chạy được khi previous null, ghi rolled_back (S-818); kiểm lại chữ ký GO trước shift; giao ước adapter; chặn khoá canary_shift/metrics_<env> ngoài canary_envs; 🔴 ghi sổ mở nên release-check chặn cắt bản tới khi T-5280 xong · (3) C: tạm khoá canary_run (exit 2) tới khi halt và rollback đúng
- Chọn: B: tạo T-5280 'sửa nợ rà #1084' làm TRƯỚC T-5257 và sau T-5256: rollback khi canary.state=canary nhắm vào current (digest của current làm bản quay về), chạy được khi previous null, ghi rolled_back (S-818); kiểm lại chữ ký GO trước shift; giao ước adapter; chặn khoá canary_shift/metrics_<env> ngoài canary_envs; 🔴 ghi sổ mở nên release-check chặn cắt bản tới khi T-5280 xong
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): 🔴 là bẫy production có điều kiện (L4 + canary_envs + grant), không phải đường mặc định; sửa đúng cần mã rollback/halt thật, nên C chỉ chuyển việc và buộc đổi nhiều test rồi lại bật lại; A trộn một lỗi an toàn vào kill switch làm review khó. B tách riêng, có test theo R1b/R2, và 🔴 mở trong sổ chặn release-check nên không cắt bản khi canary còn bẫy. Tính năng chưa có người dùng (opt-in, mới có T-5255)
- Đường lùi: Gộp T-5280 vào T-5257, hoặc khoá canary_run bằng exit 2 nếu cần chặn ngay

### D-749 · 2026-12-06T02:14:53+00:00 · Đường canary: lệnh deploy_E/smoke/digest/rollback nhận cùng biến như đường thường, không tín hiệu 'bước một phần' — adapter thường đẩy 100% lưu lượng ngay ở bước deploy trước shift (review #1084 🟠-2). Có thêm biến báo chế độ canary không?

- Phương án: (1) A: giữ nguyên, 'chưa thăng cấp' chỉ kiểm trên sổ · (2) B: truyền XT_DEPLOY_MODE=canary (và XT_CANARY_PERCENT đích) cho deploy/smoke/digest/rollback ở đường canary, ghi giao ước ở SPEC-l4-canary §2.3, adapter giả mô phỏng chia lưu lượng; lần triển khai đầu (không có current) đi đường thường như D-747
- Chọn: B: truyền XT_DEPLOY_MODE=canary (và XT_CANARY_PERCENT đích) cho deploy/smoke/digest/rollback ở đường canary, ghi giao ước ở SPEC-l4-canary §2.3, adapter giả mô phỏng chia lưu lượng; lần triển khai đầu (không có current) đi đường thường như D-747
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: nếu adapter không biết đang ở bước một phần thì canary không thật sự giữ phần lớn lưu lượng ở bản cũ và SLO đo sai. Chi phí nhỏ (vài dòng ở DevPreview.invoke, một biến môi trường, SPEC); biến mới chỉ có mặt ở đường canary nên dự án không khai canary không đổi (S-816)
- Đường lùi: Gỡ XT_DEPLOY_MODE khỏi đường canary và phần giao ước ở SPEC

### D-750 · 2026-12-06T03:44:03+00:00 · T-5256: dưới L4, canary xanh không có lệnh nào cho người thăng cấp nên cuối cùng 'expired' quay lui (AUD-HAR-770); rollback_failed giữ canary.state=canary vì §2.6 không có trạng thái cho ca này (AUD-HAR-771). Xử lý?

- Phương án: (1) A: thêm lệnh deploy promote do người chạy (D-741 đã bác phương án C; cần ADR mới) · (2) B: chấp nhận expired — dưới L4 canary xanh hết hạn sẽ quay lui; chủ nâng lại L4 rồi gọi deploy canary; lời nhắc ở đầu ra; rollback_failed do deploy rollback (T-5280) xử lý · (3) C: hold dừng đồng hồ expired (canary treo vô hạn ở một phần lưu lượng)
- Chọn: B: chấp nhận expired — dưới L4 canary xanh hết hạn sẽ quay lui; chủ nâng lại L4 rồi gọi deploy canary; lời nhắc ở đầu ra; rollback_failed do deploy rollback (T-5280) xử lý
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 và 2: B an toàn nhất — hết hạn thì lùi về bản cũ đã xác nhận, không treo lưu lượng một phần (C) và không thêm bề mặt thăng cấp mới ngoài ADR-0136 (A). Chi phí: một lần canary xanh bị lùi, người chạy lại. rollback_failed giữ state canary là đúng vì chưa lùi được; deploy rollback sau D-748 nhắm vào current nên gỡ được. Đầu ra JSON của deploy canary (decision/state/reason/metrics/receipt) ghi vào SPEC §2.2 ở T-5280
- Đường lùi: Thêm deploy promote bằng ADR mới, hoặc đổi hold thành dừng đồng hồ

### D-752 · 2026-12-06T05:21:50+00:00 · Cách kiểm cấu hình phiên đầu phiên và chống dừng sớm (SPEC-session-check)

- Phương án: (1) A: session-check cảnh báo ở SessionStart + hồ sơ mẫu + Stop hook ép tiếp tục có trần 3 lần · (2) B: như A và chặn ghi/merge ở PreToolUse khi phiên sai cấu hình · (3) C: chỉ tài liệu SESSION-SETUP, không hook
- Chọn: A: session-check cảnh báo ở SessionStart + hồ sơ mẫu + Stop hook ép tiếp tục có trần 3 lần
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1-2: SessionStart không chặn được và model có thể vắng trong payload nên B chặn nhầm; A đo được UNK rồi mới cân nhắc B; C không chống quên. Fail-open giữ đường lùi.
- Đường lùi: Gỡ nhánh session-check ở session-start.sh và stop-guard.sh; bỏ session-profile.json

### D-753 · 2026-12-06T05:46:14+00:00 · Hướng sandbox cho phiên agent (chỉ thị chủ: luật repo áp dụng nguyên trong sandbox, cho tra cứu internet, khoá lệnh nguy hiểm ra ngoài)

- Phương án: (1) 1: sandbox Bash có sẵn + guard giữ nguyên, allowlist mạng, không cho chạy lại ngoài sandbox · (2) 2: devcontainer có firewall · (3) 3: srt claude bọc cả tiến trình
- Chọn: 1: sandbox Bash có sẵn + guard giữ nguyên, allowlist mạng, không cho chạy lại ngoài sandbox
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1-2: chủ yêu cầu giữ mọi luật repo và khoá thoát ra ngoài; sandbox Bash cộng guard (hook chạy ngoài sandbox, vẫn áp dụng) đạt ngay, đảo ngược bằng một khoá; 2 và 3 nặng hơn, 3 còn là beta. Chưa bật cho tới khi cài socat và thử thật.
- Đường lùi: Đặt sandbox.enabled false hoặc gỡ khối sandbox khỏi settings; guard không đổi

### D-751 · 2026-12-06T04:02:34+00:00 · Sau sửa AUD-HAR-705: (1) áp luật so đầu nhánh đích cho merge_autonomy (autonomy_raised cũng chỉ so merge-base nên có cùng lỗ dời dòng) ngay hay ghi nợ? (2) ghi luật mới của 705 ở đâu cho tài liệu khớp (ADR-0130 §3 còn mô tả luật cũ)?

- Phương án: (1) A: áp ngay cho merge_autonomy (thêm một lần đọc REST) và ADR mới bổ sung ADR-0130 · (2) B: ghi nợ 🟠 AUD-HAR-790 cho merge_autonomy (hạn 2026-12-15) và ghi luật mới ở CHANGELOG + sổ; ADR bổ sung làm cùng lát merge_autonomy
- Chọn: B: ghi nợ 🟠 AUD-HAR-790 cho merge_autonomy (hạn 2026-12-15) và ghi luật mới ở CHANGELOG + sổ; ADR bổ sung làm cùng lát merge_autonomy
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 2 và 3: lát 705/709 đã lớn (982 test, hai vùng cổng); trộn thêm merge_autonomy làm review khó và chạm thêm REST ở máy merge. merge_autonomy có hai lớp đỡ (repo khung bật strict up-to-date, autonomy_raised bắt nâng so merge-base) nên lỗ chỉ mở khi dời dòng ở dự án không strict; ghi nợ có hạn và sửa riêng, ADR bổ sung đi cùng lát đó để một ADR nói đủ cả hai khoá
- Đường lùi: Áp so đầu nhánh đích cho autonomy_raised trong xt_merge_actor và viết ADR bổ sung ADR-0130 ngay

### D-754 · 2026-12-06T07:04:00+00:00 · Quyền agent ở L4: kiểm và cài thế nào khi luật cấm agent/trình cài ghi ~/.claude và autoMode (ADR-0127, D-723, LOOP-STOP-023)?

- Phương án: (1) A: lệnh perm-check chỉ đọc (PC-01…PC-09) + hướng dẫn 'cài' là script chủ tự chạy, mặc định dry-run, chỉ đụng GitHub của repo và in phần ~/.claude để chủ tự dán · (2) B: như A nhưng agent tự ghi ~/.claude/settings.json (autoMode.allow, denyInsteadOfPrompting) cho đủ quyền · (3) C: chỉ tài liệu hướng dẫn, không lệnh kiểm
- Chọn: A: lệnh perm-check chỉ đọc (PC-01…PC-09) + hướng dẫn 'cài' là script chủ tự chạy, mặc định dry-run, chỉ đụng GitHub của repo và in phần ~/.claude để chủ tự dán
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1-2: B phá luật bất biến (agent tự nới quyền cho chính nó, ADR-0127 điều 3-4, LOOP-STOP-023) và khung đã quyết không chép luật allow; C không phát hiện được thiếu quyền (vd bộ phân loại chặn pr reviewed, sandbox thiếu). A đo được mọi điều kiện L4, fail-open, và để chủ giữ quyết định rủi ro. Cấu hình GitHub của repo thuộc tổ chức cho phép sửa qua API kèm ghi giá trị cũ (đã được chủ cho phép trước).
- Đường lùi: Gỡ perm-check và script cài; SESSION-SETUP quay về hướng dẫn tay

### D-755 · 2026-12-06T07:18:43+00:00 · Duyệt PLAN-harden-2026-12-06 (đợt cổng ký sau canary): gom 61 lỗi audit --strict thế nào, và T-5280 (🔴 AUD-HAR-800) ở PLAN nào?

- Phương án: (1) A: 12 task theo chủ đề, mỗi task một PR; T-5280 chuyển nhà sang PLAN-harden (T-5292), PLAN-l4-canary chỉ trỏ · (2) B: mỗi nợ một PR (≈60 PR) · (3) C: chấp nhận hàng loạt 🟢 bằng D-NNN, chỉ sửa 🔴/🟠
- Chọn: A: 12 task theo chủ đề, mỗi task một PR; T-5280 chuyển nhà sang PLAN-harden (T-5292), PLAN-l4-canary chỉ trỏ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1-3: 🔴 800 chặn release-check nên làm đầu; B quá nhỏ gây hàng đợi PR dài và xung đột CHANGELOG; C bỏ ngỏ lỗi có đường tái hiện khi hạn 2026-12-31 gần, chỉ dùng chấp nhận cho mục không sửa được hợp lý. A nhóm theo tệp để executor sửa một lần, mỗi nhóm có Gate máy; mục không sửa được thì chấp nhận có hạn kèm D-NNN ở bước cổng ký.
- Đường lùi: Đóng vòng harden, trả T-5280 về PLAN-l4-canary

### D-756 · 2026-12-06T08:25:37+00:00 · T-5292: lý do ghi cho rollback thủ công khi đang canary (S-818 chỉ nói 'kèm reason'); rollback phụ thuộc biên nhận cài đã ghim; chặn XT_CANARY_* ở deploy_env_pass

- Phương án: (1) A: thêm lý do manual vào CANARY_REASONS và SPEC; thiếu biên nhận ghim thì rollback exit 2 (fail-closed); từ chối mọi tên XT_CANARY_* từ môi trường người dùng · (2) B: dùng lại lý do sẵn có (tương thích sổ cũ nhưng ghi sai nguyên nhân) · (3) C: manual kèm by từ XT_ACTOR, quyết cùng T-5257
- Chọn: A: thêm lý do manual vào CANARY_REASONS và SPEC; thiếu biên nhận ghim thì rollback exit 2 (fail-closed); từ chối mọi tên XT_CANARY_* từ môi trường người dùng
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: sổ phải ghi đúng nguyên nhân (B ghi sai, mất bằng chứng); fail-closed khi thiếu biên nhận hợp P1 và luật cổng duyệt, không đoán đích quay về. Tiêu chí 2: khung và scripts cài trọn gói nên sổ có manual chỉ lệch với bản khung cũ chưa nâng, ghi ở CHANGELOG phần dự án đích. C thêm trường chưa có người dùng: để T-5257 quyết cùng halt.
- Đường lùi: Đổi manual thành lý do sẵn có hoặc thêm by ở T-5257; gỡ chặn XT_CANARY_* khỏi deploy_env_pass

### D-765 · 2026-12-07T03:33:31+00:00 · ADR-0139 (T-5295, guard lệnh dựng worktree): giữ phép nới tầng dữ liệu (cho qua chuỗi chỉ gồm lệnh in như echo 'git worktree add' && ...) hay bỏ, giữ chặn oan như base?

- Phương án: (1) Giữ phép nới tầng dữ liệu, vá từng lối thoát reviewer tìm ra · (2) Bỏ phép nới, giữ chặn oan lệnh in chữ git worktree add cùng chuỗi ghi thư mục bằng chứng như base (danh sách đóng D-611)
- Chọn: Bỏ phép nới, giữ chặn oan lệnh in chữ git worktree add cùng chuỗi ghi thư mục bằng chứng như base (danh sách đóng D-611)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: ba lượt rà T-5295, mỗi lượt lộ một lối thoát mới của tầng chỉ-in: backtick trong chỉ số mảng ở cờ v của test/printf; backtick dựng gián tiếp qua ANSI-C, printf định dạng b, chỉ số đệ quy; gán đầu lệnh trước dấu hai chấm; tìm lệnh qua đường dẫn, PATH, LD_PRELOAD. Vá tiếp từng lối không giữ được hàng rào. (3) đơn giản, test được: guard mới là tập cha của base ở cả hai chính sách; chặn oan còn lại base cũng chặn.
- Đường lùi: ADR mới thêm lại phép nới kèm bộ sinh biến thể phủ đủ bốn lớp lối thoát trên, so quyết định base/nhánh nới 0

### D-766 · 2026-12-07T03:33:42+00:00 · AUD-HAR-689 (S-420 vế 2, T-5321): so phạm vi PR đã merge trước khi tick bằng cách nào, và T-5321 xong ở đâu khi chưa lệnh nào gọi note_pr?

- Phương án: (1) A: worker ghi số PR, head, nhánh vào mục đăng ký worktree (note_pr); loop record so files: của assigned với file thật của PR qua REST; không chứng minh được PR đã merge thì không tick, không có đường git dự phòng · (2) B: so bằng merge-base cục bộ, không cần mạng · (3) C: bỏ yêu cầu S-420 vế 2 khỏi SPEC-factory-parallel
- Chọn: A: worker ghi số PR, head, nhánh vào mục đăng ký worktree (note_pr); loop record so files: của assigned với file thật của PR qua REST; không chứng minh được PR đã merge thì không tick, không có đường git dự phòng
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: B sai khi main có commit chen giữa (diff merge-base không phải diff của PR); git cục bộ không chứng minh được PR đã merge nên A không có đường git dự phòng, chặt hơn dòng PLAN cũ (không mạng thì merge-base). C bỏ một bảo đảm SPEC đã duyệt. (2) đường lùi: mục không có pr (state cũ, cây tuần tự) giữ hành vi S-419. (3) T-5321 tick ở phạm vi đã giao (#1101: phần so và note_pr); lời gọi note_pr sau mỗi lần đẩy thuộc lát loop run --worktree của T-3853, AUD-HAR-689 giữ mở, hạn cùng T-3853.
- Đường lùi: Bỏ nhánh so pr_scope ở loop record; mục đăng ký có pr quay về hành vi S-419

### D-767 · 2026-12-07T03:33:49+00:00 · AUD-HAR-725 (T-5298): dự án đích để trống tmp_prefix thì tmp-clean làm gì, khi trống từng nghĩa là xt- trùng tiền tố của chính X-Templates?

- Phương án: (1) Trống nghĩa là xt- (như cũ): dọn cả mục xt-* của khung và của dự án khác dùng tiền tố đó · (2) Trống thì tmp-clean từ chối, exit 2, đòi dự án khai tmp_prefix riêng · (3) Trống vẫn dùng xt-, doctor nhắc khai tiền tố
- Chọn: Trống thì tmp-clean từ chối, exit 2, đòi dự án khai tmp_prefix riêng
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: /tmp dùng chung giữa các dự án trên cùng máy; ngầm dùng xt- xoá được tệp của X-Templates hay dự án khác, lệnh xoá phải có phạm vi khai rõ. (3) đơn giản, test được: một nhánh exit 2 có thông báo, không đoán. Đánh đổi: dự án đích phải khai một dòng tmp_prefix trước lần dọn đầu. Đã có ở 849f3402 (T-5298, #1092).
- Đường lùi: Đặt tmp_prefix: xt- ở xt.yaml của dự án đích, hoặc trả mặc định xt- trong xt_tmpclean

### D-768 · 2026-12-07T03:41:08+00:00 · AUD-HAR-752 (PR 1075 merge khi chưa review) và AUD-HAR-721 (concurrency pr-steward thay lượt chờ): xử lý thế nào ở cổng ký khi không tái hiện được?

- Phương án: (1) Giữ mở, chặn ký tới khi tái hiện được · (2) Chấp nhận có hạn 2027-01-21: 752 kèm bằng chứng đã thu hẹp nguyên nhân và biện pháp đỡ; 721 chỉ ảnh hưởng merge_review: required · (3) Bác bỏ cả hai
- Chọn: Chấp nhận có hạn 2027-01-21: 752 kèm bằng chứng đã thu hẹp nguyên nhân và biện pháp đỡ; 721 chỉ ảnh hưởng merge_review: required
- Lý do (tiêu chí chất lượng cuối): (1) đúng: đo 2026-12-07: PR 1075 có merged_by www-donghanhcungban-org (tài khoản chủ); mọi merge của steward mang tài khoản donghanhcungban (PR 1096-1107); run pr-steward 19:06:33-19:06:54Z ghi review làn chuẩn, không run nào tới 19:09:05Z; không phiên Claude Code hay Codex cục bộ nào gọi lệnh merge trong 19:04-19:09:30Z; merge_actor lúc đó là steward nên phiên cục bộ không merge. Còn lại: thao tác của tài khoản chủ ngoài harness hoặc phiên cloud mang danh chủ; không có đường máy nào để sửa. Bác bỏ thì mất dấu ứng viên phiên cloud. (2) đường lùi: hạn 2027-01-21 xét lại; biện pháp đỡ: PR chạm cổng merge/guard/deploy giữ nháp tới khi review xong rồi mới ready. 721 là lập luận cơ chế, chưa đo, chỉ chạm merge_review: required (repo này optional).
- Đường lùi: Mở lại hàng 752/721 về mở, thêm task tái hiện bằng steward giả hoặc nhật ký phiên cloud

### D-769 · 2026-12-07T04:31:22+00:00 · AUD-HAR-689 (🟠, S-420 vế 2) còn mở tới khi T-3853 (loop run --worktree) gọi note_pr; cổng ký cần 0 🟠 mở (audit check --strict). Xử lý thế nào trong đợt harden này?

- Phương án: (1) Giữ mở, chặn ký tới khi T-3853 xong · (2) Chấp nhận có hạn 2027-01-21 (hoặc cùng T-3853 nếu sớm hơn), kèm hệ quả đo được · (3) Kéo lát loop run --worktree của T-3853 vào đợt harden
- Chọn: Chấp nhận có hạn 2027-01-21 (hoặc cùng T-3853 nếu sớm hơn), kèm hệ quả đo được
- Lý do (tiêu chí chất lượng cuối): (1) đúng: hôm nay chưa lệnh nào gọi note_pr nên mục đăng ký không có pr, loop record giữ hành vi S-419: ghi ngoài files: chỉ cảnh báo (đã thấy khi tick T-5321); lệch phạm vi vẫn qua review và CI của chính PR, không có đường tick mà PR chưa merge vì tick chạy ở nhánh chính sau merge. Phần so khi có pr đã có mã và test (#1101, D-766). (2) đường lùi: hạn 2027-01-21 xét lại. (3) phạm vi: lát loop run --worktree là tính năng mới của PLAN-factory-e2e (D-718), kéo vào harden làm phình đợt; phương án 1 chặn ký vì một mục chỉ cảnh báo.
- Đường lùi: Mở lại hàng 689 về mở; chặn ký tới khi T-3853 lát 3 merge

### D-770 · 2026-12-07T08:35:05+00:00 · T-5326 review APPROVE nhưng lộ lỗ guard có từ base (🔴 884 đích ghi qua tuỳ chọn output của git; 🟠 885-888; 🟢 889): xử lý ở đâu, theo thứ tự nào?

- Phương án: (1) Sửa 🔴 884 ngay trong PR T-5326 · (2) Task riêng: T-5330 (🔴 884 + 🟠 888 cùng gốc) rồi T-5331 (🟠 885-887 + 🟢 889, họ dựng cây) rồi T-5328 · (3) Gộp mọi lỗ vào T-5328
- Chọn: Task riêng: T-5330 (🔴 884 + 🟠 888 cùng gốc) rồi T-5331 (🟠 885-887 + 🟢 889, họ dựng cây) rồi T-5328
- Lý do (tiêu chí chất lượng cuối): ADR-0062: PR chỉ sửa 🔴 do chính diff gây ra; 884 có từ base nên không chặn PR T-5326. Lát nhỏ một chủ đề thì đo nới 0 được. 🔴 là lỗ tắt hook và giả bằng chứng nên đi trước mọi 🟠. T-5330 làm ngay trên nhánh xếp chồng từ đầu T-5326 (34f41e59) vì cùng tệp guard; PR chỉ mở sau khi T-5326 merge
- Đường lùi: Bỏ dòng PLAN T-5330/T-5331, gộp các hàng sổ vào T-5328

### D-771 · 2026-12-07T09:22:53+00:00 · Chủ yêu cầu (2026-12-07) xoá toàn bộ tính năng XT_DEVQ: gỡ đến đâu, lúc nào?

- Phương án: (1) Gỡ hẳn: khối xếp hàng devq ở dev-task.sh, biến XT_DEVQ/XT_DEVQ_MEMORY/XT_DEVQ_TIMEOUT, test riêng, dòng mặc định ở conftest, nhắc trong README/SESSION-SETUP/SPEC-perm-check; ADR mới ghi việc gỡ; task T-5332 sau T-5330 · (2) Giữ biến làm no-op kèm cảnh báo ngừng dùng một bản rồi mới gỡ · (3) Gỡ ngay song song các task guard đang chạy
- Chọn: Gỡ hẳn: khối xếp hàng devq ở dev-task.sh, biến XT_DEVQ/XT_DEVQ_MEMORY/XT_DEVQ_TIMEOUT, test riêng, dòng mặc định ở conftest, nhắc trong README/SESSION-SETUP/SPEC-perm-check; ADR mới ghi việc gỡ; task T-5332 sau T-5330
- Lý do (tiêu chí chất lượng cuối): Chủ nói rõ toàn bộ và xong mới làm. Gỡ hẳn đơn giản nhất, tệp không giao với các task guard; dự án đích chỉ mất một lớp bọc tuỳ chọn fail-open nên không có hành vi bắt buộc nào đổi, không cần no-op. Xếp sau T-5330 để giữ tối đa hai việc nặng cùng lúc và để số ADR không trùng
- Đường lùi: Hoàn tác PR T-5332 (git revert); khối devq cũ fail-open nên khôi phục không cần cấu hình

### D-772 · 2026-12-07T10:42:36+00:00 · T-5332 (gỡ XT_DEVQ) xong trước T-5330: giữ thứ tự D-771 (chờ T-5330 merge) hay mở PR T-5332 ngay?

- Phương án: (1) Giữ sau T-5330 như D-771 · (2) Mở PR T-5332 ngay sau T-5326 (đã merge)
- Chọn: Mở PR T-5332 ngay sau T-5326 (đã merge)
- Lý do (tiêu chí chất lượng cuối): Hai lý do xếp sau của D-771 đã hết: T-5332 đã có ADR-0143 nên không trùng số, và T-5332 làm xong khi chỉ còn một executor nặng chạy. Tệp không giao với T-5330; ý 'xong mới làm' của chủ đã thoả vì T-5332 bắt đầu sau khi T-5326 xong. Chờ T-5330 (còn phủ thêm lệnh git) chỉ để PR nằm yên.
- Đường lùi: Đặt lại sau: T-5330 trong PLAN; PR T-5332 chờ #T-5330 merge

### D-773 · 2026-12-07T13:15:20+00:00 · SPEC-l4-canary 1.7 duyệt đổi served_percent nguyên/thời điểm ghi/exit_code null theo result (AUD-HAR-875…879, T-5329): chốt số quyết định

- Phương án: (1) Duyệt theo D-NNN mới (phiên chính tự duyệt, ADR-0008) · (2) Chờ người duyệt riêng trước khi ghi số
- Chọn: Duyệt theo D-NNN mới (phiên chính tự duyệt, ADR-0008)
- Lý do (tiêu chí chất lượng cuối): Sửa chỉ làm đúng hợp đồng đã có ở SPEC-factory-deploy, không đổi phạm vi hay rủi ro bảo mật/pháp lý; review độc lập (reviewer, opus) đã APPROVE 0 mục chặn. Theo ADR-0008 phiên chính tự duyệt quyết định chuyên môn đã có bằng chứng, không cần chờ người.
- Đường lùi: Đổi cột Duyệt của hàng 1.7 về D-NNN, lùi SPEC về 1.6 nếu sai

### D-774 · 2026-12-07T15:38:14+00:00 · Nâng năng lực frontend/UI/UX bằng cách nào mà không tăng review mặc định?

- Phương án: (1) Nạp nhiều skill thiết kế ngoài và thêm một vòng review UI cho mọi thay đổi · (2) Thêm ui-design tự viết nạp theo tác vụ, dùng kiến thức trong khung và kiểm chứng ui-verify có phạm vi
- Chọn: Thêm ui-design tự viết nạp theo tác vụ, dùng kiến thức trong khung và kiểm chứng ui-verify có phạm vi
- Lý do (tiêu chí chất lượng cuối): Khung đã có token, states, a11y và cổng; khoảng trống là tổng hợp thiết kế, nhìn bản render và tiêu chí chất lượng theo brief. Chắt lọc nguồn đã đọc, giữ hợp đồng sản phẩm và kiểm độc lập bắt buộc; không biến heuristic thẩm mỹ thành chuẩn máy.
- Đường lùi: Gỡ ui-design và các liên kết mới; giữ ui-verify, các module và cổng hiện có. Nguồn ngoài không được cài hay chạy.

### D-775 · 2026-12-07T22:56:23+00:00 · Bổ sung skill UI/UX nào từ mục 06 của stored mà tăng năng lực thực thi và không tạo audit trùng?

- Phương án: (1) Cài nhiều bộ skill thiết kế nguyên trạng và cho tất cả chạy mặc định · (2) Thêm ba skill chuyên biệt ui-system, ui-motion, ux-flow; diễn giải chọn lọc nguồn đã kiểm, giữ ui-design làm điểm vào và ui-verify làm nhà kiểm chứng
- Chọn: Thêm ba skill chuyên biệt ui-system, ui-motion, ux-flow; diễn giải chọn lọc nguồn đã kiểm, giữ ui-design làm điểm vào và ui-verify làm nhà kiểm chứng
- Lý do (tiêu chí chất lượng cuối): Các nguồn đã đọc chỉ ra ba khoảng trống khác nhau: contract và drift của design system, vòng đời chuyển động bị gián đoạn, nhận biết hành động và ma sát luồng. Tách trigger giúp chỉ nạp phần cần; kỹ thuật tinh chỉnh thị giác vào reference theo nhu cầu. Giữ quyền, cổng, schema và chính sách review hiện có.
- Đường lùi: Hoàn tác ba skill, reference và liên kết mới; ui-design/ui-verify cùng bộ kiểm hiện hành vẫn dùng được. Không nhập executable, dataset hay asset của nguồn ngoài.

### D-776 · 2026-12-07T23:53:56+00:00 · Chủ dự án yêu cầu đưa mọi nhóm skill UI/UX hữu ích vào repo để agent chọn theo yêu cầu dự án, kể cả specialist đã để dành ở D-775; tổ chức phạm vi và cách nạp thế nào?

- Phương án: (1) Giữ ba skill chuyên sâu hiện có, chỉ bổ sung link tới các nhóm chuyên biệt ngoài repo. · (2) Mở rộng thành danh mục specialist theo nền tảng, tài sản thiết kế, marketing và nghiên cứu UX; mỗi skill tự viết ngắn, method trong framework, catalog định tuyến theo task/stack/tool, mirror và installer hiện có; chọn mọi năng lực hữu ích đã kiểm nguồn, không vendor mã hay asset ngoài. · (3) Nhập nguyên các skill pack nguồn ngoài và để tất cả chạy mặc định.
- Chọn: Mở rộng thành danh mục specialist theo nền tảng, tài sản thiết kế, marketing và nghiên cứu UX; mỗi skill tự viết ngắn, method trong framework, catalog định tuyến theo task/stack/tool, mirror và installer hiện có; chọn mọi năng lực hữu ích đã kiểm nguồn, không vendor mã hay asset ngoài.
- Lý do (tiêu chí chất lượng cuối): Yêu cầu mới ưu tiên độ phủ theo từng dự án. Các nhóm specialist có đầu ra riêng được thêm vào repo và có thể được gọi độc lập; phương pháp nạp theo nhu cầu giữ nguồn luật và bằng chứng của khung. Giữ ngưỡng kiểm, quyền, schema và review; không tự cài integration, dịch vụ, executable, preset hoặc tài sản thương hiệu từ nguồn ngoài. D-776 bổ sung phạm vi của D-775, không sửa lại quyết định cũ.
- Đường lùi: Hoàn tác commit mở rộng danh mục, giữ nguyên năm skill UI/UX và bốn method từ hai lát trước; không tác động dữ liệu hay tài khoản dự án đích.

### D-777 · 2026-12-10T05:40:12+00:00 · Review T-5328 nâng AUD-HAR-894 (giá trị nhiễm vào số học thường, có dạng tự chứa chạy lệnh giấu) lên 🔴: sửa trong PR T-5328, task riêng, hay chấp nhận có hạn?

- Phương án: (1) Sửa trong PR T-5328 bằng phương án V của ADR-0140 · (2) Task riêng T-5333 sau khi T-5328 merge; đo hình chặt hơn, không đạt chặn oan ≤ 0,1 % thì chấp nhận có hạn bằng D-NNN · (3) Chấp nhận có hạn ngay, không sửa
- Chọn: Task riêng T-5333 sau khi T-5328 merge; đo hình chặt hơn, không đạt chặn oan ≤ 0,1 % thì chấp nhận có hạn bằng D-NNN
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): lỗ chạy lệnh thật nên không chấp nhận ngay. Phương án V đã đo chặn oan 0,35 % vượt ngưỡng 0,1 %, nhồi vào T-5328 làm PR vượt phạm vi và lặp lại vòng vá không dứt; PR T-5328 đã đóng đúng phạm vi nới 0 và chặn oan 0,031 %. Task riêng giữ đường lùi, 🔴 trong sổ vẫn chặn phát hành cho tới khi sửa hoặc chấp nhận có hạn.
- Đường lùi: Bỏ T-5333 khỏi PLAN và đổi AUD-HAR-894 sang chấp nhận có hạn bằng D-NNN mới; không đụng mã.

### D-778 · 2026-12-10T09:31:02+00:00 · PR 1147 (T-5333) bị review chặn 4 mục đỏ F1-F4: sửa trong PR hay chỉ sửa F4 và mở lại AUD-HAR-894?

- Phương án: (1) Sửa F1-F5, F7, F9 trong PR; F6 và F8 ghi nợ · (2) Chỉ sửa F4 (CI đỏ), mở lại AUD-HAR-894 và ghi F1-F3 thành mục mới
- Chọn: Sửa F1-F5, F7, F9 trong PR; F6 và F8 ghi nợ
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: dạng tự chứa của AUD-HAR-894 vẫn chạy được lệnh giấu nên không được đóng mục đỏ; F1-F3 nằm trong chính mã luồng mới; ADR-0062 đỏ sửa trong PR. F6 (shell con đọc biến môi trường) và F8 (nối chuỗi) là lớp hở khác, ghi nợ có ca tái hiện.
- Đường lùi: Quay về phương án 2: giữ commit sửa F4, mở lại AUD-HAR-894 trong sổ audit

### D-779 · 2026-12-10T10:07:42+00:00 · autoCompactWindow nâng lên 500000 và luôn đi kèm dự án đích (bỏ bộ lọc D-628)?

- Phương án: (1) 500000 ở settings khung và bỏ UNSHIPPED_SETTINGS_KEYS để bản chép mới và force-harness mang khoá sang đích · (2) 500000 chỉ ở settings khung, đích vẫn bị lọc
- Chọn: 500000 ở settings khung và bỏ UNSHIPPED_SETTINGS_KEYS để bản chép mới và force-harness mang khoá sang đích
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu trực tiếp (2026-12-10): mức 500k và khoá luôn đi kèm dự án. Khoá đã có ở đích do chủ đặt vẫn giữ nguyên giá trị; đường gộp cho đích đã có settings chưa thêm khoá cấp cao (ghi nợ riêng).
- Đường lùi: Đặt lại UNSHIPPED_SETTINGS_KEYS thành autoCompactWindow và giá trị 400000

### D-780 · 2026-12-10T11:43:15+00:00 · Bỏ review và review-alt từng PR vì tốn kém; dồn rà soát về audit cuối pha, merge khi test và CI qua?

- Phương án: (1) Đặt immediate_review: off (merge_review đã optional), giữ reviewer chỉ cho audit cổng ký cuối pha · (2) Giữ review từng PR cho PR chạm guard/cổng/hook
- Chọn: Đặt immediate_review: off (merge_review đã optional), giữ reviewer chỉ cho audit cổng ký cuối pha
- Lý do (tiêu chí chất lượng cuối): Chủ dự án quyết định trực tiếp 2026-12-10: review từng PR quá tốn kém, rà dồn về audit cuối pha (ADR-0080), chỉ cần test và CI qua là được merge. Đổi bằng cấu hình đã có (ADR-0095), không nới guard hay hạ ngưỡng cổng; nợ 🔴/🟠/🟢 do audit cuối pha bắt.
- Đường lùi: Xoá khoá immediate_review khỏi xt.yaml (vắng = on) và khôi phục đoạn review từng PR trong AGENTS.md

### D-781 · 2026-12-10T12:22:28+00:00 · Sau khi bỏ rà từng PR (D-780), PR cực kỳ quan trọng (tiền bạc, tài khoản) xử lý thế nào?

- Phương án: (1) Giữ rà độc lập cho lớp này: dự án khai acceptance_paths để máy đòi rà dù immediate_review off; PR của repo khung chạm tiền, tài khoản, token, dữ liệu thật do phiên chính gọi người rà top-1 trước khi đặt sẵn sàng · (2) Bỏ rà hoàn toàn, chỉ audit cuối pha
- Chọn: Giữ rà độc lập cho lớp này: dự án khai acceptance_paths để máy đòi rà dù immediate_review off; PR của repo khung chạm tiền, tài khoản, token, dữ liệu thật do phiên chính gọi người rà top-1 trước khi đặt sẵn sàng
- Lý do (tiêu chí chất lượng cuối): Chủ dự án nói rõ 2026-12-10: vẫn rà PR cực kỳ quan trọng như tiền bạc, tài khoản. Máy đã có đòn bẩy acceptance_paths (protected trong merge-check không phụ thuộc immediate_review) nên không cần đổi mã. Đúng và an toàn thắng chi phí cho lớp rủi ro không đảo ngược.
- Đường lùi: Xoá đoạn ngoại lệ khỏi AGENTS.md, ADR-0158 và CHANGELOG; dự án bỏ acceptance_paths

### D-782 · 2026-12-10T13:32:02+00:00 · Dự án đích đã cài trước đây có nhận autoCompactWindow qua bản cập nhật không, và phạm vi rà soát độc lập ở cổng ký?

- Phương án: (1) Cho nhận: đường gộp settings thêm autoCompactWindow khi đích chưa có (không ghi đè giá trị của chủ); rà soát cổng ký chỉ cho PR chạm guard, tiền, tài khoản, bảo mật, phần còn lại bỏ qua có ghi chú · (2) Chỉ cài mới nhận; rà soát cổng ký theo lô toàn bộ PR
- Chọn: Cho nhận: đường gộp settings thêm autoCompactWindow khi đích chưa có (không ghi đè giá trị của chủ); rà soát cổng ký chỉ cho PR chạm guard, tiền, tài khoản, bảo mật, phần còn lại bỏ qua có ghi chú
- Lý do (tiêu chí chất lượng cuối): Chủ dự án quyết định trực tiếp 2026-12-10: cho nhận autoCompactWindow, rà soát chỉ lớp rủi ro (guard, tiền, tài khoản, bảo mật). Đóng AUD-HAR-911. Không ghi đè khoá của chủ dự án nên đảo ngược được; bỏ qua phần còn lại là chấp nhận rủi ro có ghi sổ, bù bằng test hồi quy và CI.
- Đường lùi: Gỡ nhánh thêm khoá khỏi đường gộp; trở lại rà soát cổng ký theo lô toàn bộ PR

### D-783 · 2026-12-10T14:11:04+00:00 · Cổng ký: xử lý 20 dòng nợ rà còn mở khiến audit check --strict đỏ?

- Phương án: (1) Sửa AUD-HAR-906 (🟠) và 908 (🟢) vì thuộc guard; chấp nhận có hạn 18 dòng 🟢 còn lại không thuộc guard, tiền, tài khoản, bảo mật · (2) Chấp nhận có hạn cả 20 dòng, không sửa 906
- Chọn: Sửa AUD-HAR-906 (🟠) và 908 (🟢) vì thuộc guard; chấp nhận có hạn 18 dòng 🟢 còn lại không thuộc guard, tiền, tài khoản, bảo mật
- Lý do (tiêu chí chất lượng cuối): Chủ dự án 2026-12-10: rà soát cuối pha chỉ cho guard, tiền, tài khoản, bảo mật, phần còn lại bỏ qua. 906 là lỗ hở chạy lệnh thật trong guard nên sửa (tiêu chí đúng và an toàn); 18 dòng 🟢 là tài liệu, hiệu năng, độ bền công cụ nên chấp nhận có hạn đã ghi chủ và ngày, kèm số liệu: không dòng nào là 🔴/🟠.
- Đường lùi: Đổi trạng thái 18 dòng về mở và rà theo lô trước khi ký

### D-784 · 2026-12-10T15:00:15+00:00 · Thực thi kế hoạch 7 lớp (#1152, T-5401…5428) thế nào so với cổng ký harden đang chờ?

- Phương án: (1) Đợt 1 (T-5401, T-5402) làm ngay; đợt 2+ mở sau khi cổng ký harden đóng · (2) Nhập cả 28 task vào PLAN-harden và chạy trước cổng ký
- Chọn: Đợt 1 (T-5401, T-5402) làm ngay; đợt 2+ mở sau khi cổng ký harden đóng
- Lý do (tiêu chí chất lượng cuối): Chủ repo 2026-12-10: tiếp quản #1152, merge xong rồi thực thi. Tài liệu nguồn tự ghi rủi ro chương trình lấn cổng ký, đợt 2+ mở sau ký; đợt 1 chỉ tài liệu và đo nên không cản. Vòng hiện còn 28/88 lượt, trần đề xuất cho 28 task là 224, nên chạy đợt 2+ ở vòng mới. Tiêu chí 1 và 2: đúng, an toàn, giữ đường lùi.
- Đường lùi: Nhập T-5403…5428 vào PLAN-harden bằng quyết định mới nếu chủ muốn chạy trước cổng ký

### D-786 · 2026-12-10T16:41:11+00:00 · Cổng ký: xử lý phát hiện của rà độc lập hai PR guard (#1150 có 3 mục 🟠; #1154 có 1 🔴 và 2 🟠; thêm 1 🔴 và 1 🟠 có từ trước) thế nào?

- Phương án: (1) Sửa mọi 🔴/🟠 trước khi ký bằng hai task chạy song song (T-5336 nhóm số học và biến nhiễm, T-5337 nhóm cây và cấu hình git); ghi 🟢 thành nợ chấp nhận có hạn · (2) Chỉ sửa hai 🔴, chấp nhận có hạn các 🟠
- Chọn: Sửa mọi 🔴/🟠 trước khi ký bằng hai task chạy song song (T-5336 nhóm số học và biến nhiễm, T-5337 nhóm cây và cấu hình git); ghi 🟢 thành nợ chấp nhận có hạn
- Lý do (tiêu chí chất lượng cuối): Cả hai báo cáo đều có đường tái hiện bằng bash thật (tệp P hoặc ev/state.json bị ghi), nghĩa là guard cho qua lệnh ghi giả bằng chứng hoặc chạy lệnh giấu: thuộc lớp guard mà chủ repo giữ rà ở cổng ký. Tiêu chí 1 (đúng và an toàn) thắng tốc độ. Chặn oan trên corpus vẫn 0 nới, nên sửa tiếp theo hình đã đo. 🟢 là chặn oan hẹp, nghi vấn hệ tệp không phân biệt hoa thường và lệch docstring nên chấp nhận có hạn.
- Đường lùi: Đổi trạng thái các mục 🟠 về chấp nhận có hạn kèm hạn nếu chủ muốn ký sớm

### D-787 · 2026-12-10T20:10:32+00:00 · Hai khoảng hở còn lại sau T-5336 và T-5337: khoá cấu hình git chứa $ hoặc backtick ở kênh chạy lệnh (git -c "$k=./mk" status) và chỗ thay của lệnh không có nguồn nhiễm theo CHILD_TAINT_RE hoặc script ngoài đọc biến môi trường — sửa tiếp hay chấp nhận có hạn?

- Phương án: (1) Chấp nhận có hạn đến 2027-01-21, ghi hai dòng sổ AUD-HAR-924 và 925, không mở rộng phạm vi hai task · (2) Sửa ngay: chặn mọi khoá chứa $ hoặc backtick ở kênh chạy lệnh
- Chọn: Chấp nhận có hạn đến 2027-01-21, ghi hai dòng sổ AUD-HAR-924 và 925, không mở rộng phạm vi hai task
- Lý do (tiêu chí chất lượng cuối): Cả hai đều là giới hạn đã ghi trong docstring hoặc ADR từ trước, cần nguồn nhiễm do chính kẻ viết lệnh dựng sẵn (biến k phải mang giá trị nhiễm) nên rủi ro thấp hơn các lỗ vừa sửa; phương án sửa ngay làm đỏ tests.test_adapters.test_config_env_hooks_path_denied (3 literal ghim mã NO_VERIFY) và phải đổi kỳ vọng ngoài files của task, cần đo chặn oan riêng. Sổ vẫn có chủ và hạn nên không giấu rủi ro. Tiêu chí 2 và 3: giữ đường lùi, đơn giản; sửa trong đợt hạn 2027-01-21.
- Đường lùi: Mở task sửa riêng khi chủ yêu cầu hoặc khi tái hiện được với nguồn nhiễm thật

### D-788 · 2026-12-10T22:48:24+00:00 · Làm sao chạy song song các Gate nặng của loop verify --all (đang tuần tự, hơn 1 giờ trên máy 18 nhân gần như rảnh)?

- Phương án: (1) Chạy các nhóm Gate cần chạy lại cùng lúc bằng một bể luồng (mỗi Gate vẫn một tiến trình con, cùng timeout), số luồng đặt qua XT_VERIFY_JOBS, mặc định theo số nhân, 1 = tuần tự như cũ · (2) Giữ tuần tự, chỉ chạy nhiều loop record riêng ở main
- Chọn: Chạy các nhóm Gate cần chạy lại cùng lúc bằng một bể luồng (mỗi Gate vẫn một tiến trình con, cùng timeout), số luồng đặt qua XT_VERIFY_JOBS, mặc định theo số nhân, 1 = tuần tự như cũ
- Lý do (tiêu chí chất lượng cuối): Chủ repo 2026-12-10 đã chốt chạy các tác vụ nặng song song tối đa. verify tuần tự là nút thắt lớn nhất của vòng và của 28 task tiếp theo. Giữ nguyên kết quả và thứ tự in, vẫn kiểm cây không đổi (stable) và ghi verified.json như cũ; phương án 2 không đổi được kiểm lại cuối mà Stop hook đòi. Tiêu chí 4 trải nghiệm cuối và 5 tốc độ chỉ phá hòa, nhưng ở đây hai phương án ngang an toàn nên tốc độ quyết.
- Đường lùi: Đặt XT_VERIFY_JOBS=1 hoặc revert PR

### D-789 · 2026-12-11T00:03:25+00:00 · Mở chương trình tối ưu chi phí agent (CE-01…08 của research/2026-12-11-agent-cost-efficiency-plan.md) khi nào và theo thứ tự nào, khi số đo CE-01 cho thấy sổ lát có 0 sự kiện chi phí?

- Phương án: (1) Mở ngay CE-02…06 (chỉ fixture, dữ liệu cục bộ, không tiêu ngân sách), CE-02 đi đầu để đưa usage vào sổ lát và nối lần chạy agent với task; CE-07/08 chờ chủ duyệt ngân sách · (2) Chờ cổng ký harden rồi mới mở như kế hoạch §7
- Chọn: Mở ngay CE-02…06 (chỉ fixture, dữ liệu cục bộ, không tiêu ngân sách), CE-02 đi đầu để đưa usage vào sổ lát và nối lần chạy agent với task; CE-07/08 chờ chủ duyệt ngân sách
- Lý do (tiêu chí chất lượng cuối): Chủ repo yêu cầu 2026-12-11 nghiên cứu thêm, tối ưu rồi triển khai luôn. CE-01 đo 966 tệp transcript: executor-deep 39,0 %, reviewer-alt 27,5 %, phiên chính 25,7 % chi phí ước tính; sổ lát 0 sự kiện cost trên 63 lát nên chưa quyết được bằng số trong sổ; effort ghi trong transcript lệch effort khai báo. Không có số trong sổ thì mọi tối ưu sau chỉ là đoán, nên đo trước (an toàn, chỉ thêm đo, đường lùi trọn vẹn). CE-02…06 không tiêu ngân sách ngoài và không đổi mặc định runtime; CE-07 (paired benchmark trả phí) và CE-08 (đổi mặc định) vẫn đòi chủ duyệt ngân sách và nằm sau cổng ký harden.
- Đường lùi: Không mở task CE; mọi thay đổi của CE-02…06 là thêm đo, opt-in

### D-790 · 2026-12-11T01:27:59+00:00 · Điều chỉnh chương trình chi phí agent theo chỉ thị chủ repo 2026-12-11: giữ nguyên maxTurns hay giảm trần lượt; CE-06 đo gì; thêm gì?

- Phương án: (1) Giữ maxTurns mọi agent; CE-06 thành kiểm soát tiến triển thích ứng (tín hiệu tất định, chỉ báo, không dừng việc đang tiến triển); thêm CE-09 công cụ tất định thay AI; KPI là chi phí trên mỗi task hoàn thành gồm retry, rà, audit, rework · (2) Giảm trần lượt 120→60 và 160→80 như bản đầu
- Chọn: Giữ maxTurns mọi agent; CE-06 thành kiểm soát tiến triển thích ứng (tín hiệu tất định, chỉ báo, không dừng việc đang tiến triển); thêm CE-09 công cụ tất định thay AI; KPI là chi phí trên mỗi task hoàn thành gồm retry, rà, audit, rework
- Lý do (tiêu chí chất lượng cuối): Chủ repo yêu cầu giữ nguyên maxTurns vì giảm cứng làm việc dang dở, mất context, dựng lại cache và tăng tổng chi phí; chất lượng và hoàn thành công việc đứng trên chi phí. Tiết kiệm đến từ loại việc AI không cần làm (công cụ tất định, bỏ đọc lặp, đúng tầng) và ngăn vòng lặp vô ích. Nối vào hook và bộ đếm hiện có (post-tool-failure, subagent-stop, same_failure_count, LOOP-ORCH-014), không dựng hệ thứ hai. D-780 và D-781 giữ nguyên. Đo chi phí trên mỗi task hoàn thành trước khi đổi bất kỳ mặc định nào.
- Đường lùi: Mọi thay đổi opt-in, mặc định chỉ quan sát; tắt biến cấu hình là về hành vi cũ

### D-791 · 2026-12-11T03:19:41+00:00 · Cổng commit và lệnh sàn của verify giữ ô CPU chung (ADR-0163) bằng cách nào: bọc trong dev-task.sh gọi xt_slots qua Python khi có, hay chỉ đổi xt.yaml của repo khung sang free_jobs/XT_JOBS?

- Phương án: (1) Bọc trong dev-task.sh: gọi xt_slots qua Python khi có, truyền số ô giữ được vào XT_JOBS; dự án đích không có Python thì chạy như hiện nay (không giữ ô) · (2) Chỉ đổi xt.yaml của repo khung sang free_jobs/XT_JOBS
- Chọn: Bọc trong dev-task.sh: gọi xt_slots qua Python khi có, truyền số ô giữ được vào XT_JOBS; dự án đích không có Python thì chạy như hiện nay (không giữ ô)
- Lý do (tiêu chí chất lượng cuối): Chủ repo chốt 2026-12-11 chia tải theo tổng nhân, việc nặng chờ đủ ô. Cổng commit là nguồn nặng thứ hai gây tải 29–31 nên phải cùng giữ ô, không chỉ riêng verify. Phương án 1 phủ cả dự án đích (cổng commit chạy ở đó) với chi phí khởi động Python mỗi lần chạy việc nặng, nhỏ so với hàng chục phút của cổng; fail-open khi thiếu Python giữ hành vi cũ. Phương án 2 chỉ phủ repo khung nên chồng tải vẫn xảy ra ở dự án đích. Đo trước khi tin: số ô giữ và thời gian chờ ghi ra để thấy việc nặng có bị bỏ đói không.
- Đường lùi: XT_SLOTS=0 tắt giữ ô; hoặc revert PR

### D-792 · 2026-12-11T03:24:13+00:00 · Mẫu số KPI chi phí trên mỗi task hoàn thành: đếm task hoàn thành có chi phí gán được, mọi task đã xong, hay giới hạn theo khoảng thời gian có transcript?

- Phương án: (1) A: chỉ task hoàn thành có chi phí gán được (135); task không có chi phí và chi phí chưa gán báo riêng; độ phủ báo kèm mọi con số · (2) B: mọi task đã xong (557), chia cả chi phí chưa gán · (3) C: giới hạn nhóm task theo khoảng thời gian có transcript (cần ngày đóng task, PLAN chưa có)
- Chọn: A: chỉ task hoàn thành có chi phí gán được (135); task không có chi phí và chi phí chưa gán báo riêng; độ phủ báo kèm mọi con số
- Lý do (tiêu chí chất lượng cuối): Số đo thực tế là KPI (chủ repo chốt). B cho 2,28 USD mỗi task, thấp giả tạo vì phần lớn chi phí phiên chính không gán được task và 422 trên 557 task không có chi phí. C cần ngày đóng task mà PLAN không có. A trung thực nhất nhưng độ phủ mới 28,4 % theo USD (20,7 % theo lần chạy), nên con số 9,41 USD mỗi task là cận dưới chưa đủ để so trước sau. Vì vậy thêm T-5508: sự kiện cost mang thời điểm chạy thật, gán chi phí phiên chính và lần chạy không có mã task theo cửa sổ thời gian và nhánh làm việc, mỗi loại gán có provenance riêng; KPI chỉ dùng để quyết định đổi mặc định khi độ phủ đạt ngưỡng ghi ở T-5508. CE-07 dùng đúng định nghĩa mẫu số này.
- Đường lùi: Đổi mẫu số bằng quyết định mới; báo cáo sinh lại từ sổ nên không mất dữ liệu

### D-793 · 2026-12-11T04:20:15+00:00 · Độ phủ gán chi phí cho từng task chỉ đạt 32,1 % (ngưỡng đề xuất 70 %) vì chi phí còn lại là phiên chính điều phối nhiều task cùng lúc trên nhánh main; ép gán hay đo KPI theo cách khác?

- Phương án: (1) KPI theo cửa sổ: tổng chi phí mọi lần chạy (gồm phiên chính) trong cửa sổ chia cho số task hoàn thành trong cửa sổ; task hoàn thành lấy từ commit merge có mã task trong lịch sử git; gán từng task chỉ dùng cho bảng phân tách, báo cáo kèm độ phủ · (2) Đổi quy trình: mỗi task làm ở worktree riêng và phiên chính chạy trong đó · (3) Ghi sự kiện bắt đầu task ở xt.py để mở cửa sổ gán phiên chính · (4) Chấp nhận KPI là cận dưới theo lớp direct
- Chọn: KPI theo cửa sổ: tổng chi phí mọi lần chạy (gồm phiên chính) trong cửa sổ chia cho số task hoàn thành trong cửa sổ; task hoàn thành lấy từ commit merge có mã task trong lịch sử git; gán từng task chỉ dùng cho bảng phân tách, báo cáo kèm độ phủ
- Lý do (tiêu chí chất lượng cuối): Yêu cầu của chủ repo là chi phí trên mỗi task hoàn thành gồm toàn bộ retry, review, audit và rework: tổng chi phí chia cho số task hoàn thành đáp ứng đúng mà không cần gán từng khoản cho task, nên không bị cắt xén bởi phần chi phí phiên chính không gán được. Phiên chính là chi phí điều phối thật, cần nằm trong KPI chứ không bị loại. Phương án 2 đổi quy trình và không ép được việc điều phối nhiều task; phương án 3 phải đổi xt.py (đã đúng trần dòng) và kéo theo task khác; phương án 4 để KPI thiếu quá nửa chi phí. Cửa sổ dùng thời điểm chạy thật (run_ts, T-5508) và thời điểm merge của commit có mã task. Giữ gán từng task cho bảng phân tách và chẩn đoán điểm nóng. Sự kiện cũ không lưu bền thêm run_ts: ingest thường xuyên là đủ, transcript bị dọn thì thành chưa đo.
- Đường lùi: Báo cáo sinh lại từ sổ nên không mất dữ liệu; đổi định nghĩa bằng quyết định mới

### D-794 · 2026-12-11T05:57:53+00:00 · Sau T-5338 và T-5339, chia nhỏ nhóm Gate guard (10 mô-đun độc lập, 1.105 giây tuần tự khi máy rảnh) theo đề xuất xargs -P 3 hay theo lớp test, và Gate khai số ô cần?

- Phương án: (1) Giữ nguyên Gate của các task đã tick; mỗi Gate giữ 1 ô; ghi đề xuất chia nhỏ như nợ đo được · (2) Sửa Gate của các task guard đã tick sang xargs -P 3 (khoảng 493 giây) · (3) Chia theo lớp test cho bể (khoảng 140–190 giây) và thêm cú pháp Gate khai số ô
- Chọn: Giữ nguyên Gate của các task đã tick; mỗi Gate giữ 1 ô; ghi đề xuất chia nhỏ như nợ đo được
- Lý do (tiêu chí chất lượng cuối): Cổng ký đang chờ kiểm lại cuối; sửa Gate của task đã tick là sửa cổng và làm mất bằng chứng v2 khớp, cú pháp Gate khai số ô đổi giao ước PLAN và ADR-0163. Với T-5338 và T-5339 verify chạy các nhóm song song và nhóm guard mất khoảng 18 phút khi máy rảnh (tuần tự ở ô riêng), thay vì hơn một giờ khi tải 29. Mỗi Gate giữ một ô là thận trọng và an toàn: không vượt tổng nhân. Đề xuất A (-P 3, bớt 55 %) và B (theo lớp, bớt 80–85 %) ghi thành nợ 🟢 có chủ để làm khi chi phí chờ thực sự lớn.
- Đường lùi: Không đổi gì ở Gate; không có thay đổi để lùi

### D-795 · 2026-12-11T08:35:31+00:00 · CE-07 (paired benchmark trả phí) và CE-08 (đổi mặc định) cần trần USD/token/giờ và cohort; chủ repo cho làm theo đề xuất của phiên chính. Đặt ngân sách và thứ tự thế nào?

- Phương án: (1) Trần 150 USD theo bảng giá đã ghi, 7 ngày, cohort 8 task chia ba lớp (cơ học, vừa, sâu) x hai nhánh A/B x một lượt, chạy trên repo tạm; CE-07 sau CE-04/05/06; CE-08 chỉ rollout opt-in từng biến · (2) Không chạy benchmark trả phí, chỉ dùng số đo cục bộ · (3) Trần lớn hơn (500 USD) với 3 lượt lặp để có khoảng tin cậy chặt
- Chọn: Trần 150 USD theo bảng giá đã ghi, 7 ngày, cohort 8 task chia ba lớp (cơ học, vừa, sâu) x hai nhánh A/B x một lượt, chạy trên repo tạm; CE-07 sau CE-04/05/06; CE-08 chỉ rollout opt-in từng biến
- Lý do (tiêu chí chất lượng cuối): Chủ repo đã chọn làm theo đề xuất. Trần 150 USD bằng khoảng 16 lượt chạy với chi phí đo được 9,41 USD mỗi task hoàn thành, đủ cho một so sánh có cặp nhưng không đủ làm hỏng ngân sách nếu số đo sai; cảnh báo 70 % và 90 %, dừng nhận lượt mới tại trần, không vượt trần để lấy số đẹp. Chất lượng trên hết: chạy tại repo tạm, giữ commit, SPEC, quyền, Gate, đối cân thứ tự, phân biệt cache nguội và ấm, đo cả rework và audit; CE-08 chỉ nâng từng biến đạt tiêu chí và ở dạng opt-in, mặc định giữ cũ nên không đổi hành vi của dự án đích và không cần ký lại; lỗi critical hay mất bằng chứng thì dừng và quay về mặc định cũ. Phương án hai không cho số đối chứng. Phương án ba tốn gấp ba mà mẫu một chủ vẫn nhiễu.
- Đường lùi: Tắt cờ opt-in, mặc định cũ còn nguyên; không có gì để lùi ở dữ liệu

### D-796 · 2026-12-11T08:49:33+00:00 · T-5509 đo task hoàn thành bằng gì: mã T-NNNN trong tiêu đề commit (chữ D-793) hay lần đầu dòng tick của task trong PLAN trên main; chi phí chia theo lượt hay gom ở run_ts đầu; cửa sổ vòng kết thúc ở đâu?

- Phương án: (1) Dùng lần tick đầu trong PLAN trên main, chia chi phí theo từng lượt, vòng kết thúc ở lần hoàn thành muộn nhất của task trong PLAN · (2) Dùng mã T-NNNN trong tiêu đề commit đúng chữ D-793, gom chi phí ở run_ts đầu · (3) Giao của hai cách đếm task
- Chọn: Dùng lần tick đầu trong PLAN trên main, chia chi phí theo từng lượt, vòng kết thúc ở lần hoàn thành muộn nhất của task trong PLAN
- Lý do (tiêu chí chất lượng cuối): Số đo của executor: 839 task theo tick và 235 theo tiêu đề, vì tiêu đề lẫn task chỉ được thêm hoặc bị huỷ và nhiều PR cũ không ghi mã; trong cửa sổ gần đây hai cách gần bằng nhau (59 và 61 từ 04/12), nên tick là mẫu số đúng và đủ hơn, vẫn lấy từ git và không phụ thuộc runs.jsonl. Gom chi phí ở thời điểm đầu làm sai số theo tuần vì 595 trên 1.173 USD phiên chính nằm ở nhóm chạy dài hơn 24 giờ. Giữ vòng mở khi PLAN còn task chưa xong biến PLAN bỏ dở thành cửa sổ phủ gần hết dữ liệu. D-793 giữ nguyên mục tiêu KPI theo cửa sổ, chỉ đổi cách xác định mẫu số; đổi lại chỉ cần sửa parse_ticks.
- Đường lùi: Sửa parse_ticks sang đếm theo tiêu đề commit và sinh lại COST-BASELINE

### D-797 · 2026-12-11T09:24:26+00:00 · T-5505 đổi phần Kiểm của LOOP-ORCH-002: prompt giao việc chỉ cần task+SPEC, Gate, tệp trong phạm vi, diff hoặc bằng chứng, giả thuyết đã loại, lý do chọn tầng; ngân sách và quyền đọc từ frontmatter agent. Chấp nhận, và chấp nhận ba nhóm tệp ngoài files: của task?

- Phương án: (1) Chấp nhận: bỏ chép phần cố định vào prompt, giữ ghi nhận ở tệp agent; chấp nhận ba nhóm tệp ngoài phạm vi · (2) Giữ Kiểm cũ, chép ngân sách và quyền vào mỗi prompt
- Chọn: Chấp nhận: bỏ chép phần cố định vào prompt, giữ ghi nhận ở tệp agent; chấp nhận ba nhóm tệp ngoài phạm vi
- Lý do (tiêu chí chất lượng cuối): Phần cố định (maxTurns, tools, mẫu báo cáo, điều kiện chuyển cấp) đã nằm ở tệp agent nên chép lại vào mỗi prompt chỉ tốn token mà không thêm thông tin, và làm lệch khi tệp agent đổi; Kiểm mới vẫn đòi đủ thông tin quyết định việc, và test model_tiers khoá nội dung quy tắc. Ba nhóm tệp ngoài phạm vi là cần thiết: xt_cost_ingest để đo đọc lặp bằng bộ đọc có sẵn (không dựng bộ đo thứ hai), test_model_tiers nơi đã khoá quy tắc agent, gương .codex bắt buộc sinh lại. maxTurns, model, effort, thứ tự tiền tố prompt không đổi nên không hạ năng lực và giữ cache.
- Đường lùi: Hoàn tác quy tắc 10 và 11 của executor và phần Gói giao việc, sinh lại gương .codex

### D-798 · 2026-12-11T10:01:50+00:00 · T-5507 công cụ tất định xt_toil: chấp nhận ba lựa chọn của executor — mục của nhánh đích đứng trước khi gỡ CHANGELOG, cho dòng trống phân cách trong ca một dòng, không tự git fetch?

- Phương án: (1) Chấp nhận cả ba; mô-đun opt-in, không commit hay push, từ chối DECISIONS và .autopilot · (2) Đòi mục của nhánh mình đứng trước · (3) Chỉ gỡ khi không có dòng trống
- Chọn: Chấp nhận cả ba; mô-đun opt-in, không commit hay push, từ chối DECISIONS và .autopilot
- Lý do (tiêu chí chất lượng cuối): Thứ tự nhánh đích trước khớp bản gỡ tay 12 lần so với 4 lần theo thứ tự ngược, và có cờ --ours-first để đảo. Không cho dòng trống thì chỉ gỡ được 6 trên 61 ca xung đột thật, mất phần lớn lợi ích mà vẫn an toàn như nhau vì mọi ca nhiều dòng bị từ chối. Không tự fetch giữ lệnh thuần cục bộ và dễ đoán. Đo trên 142 commit gộp có CHANGELOG: gỡ được 26, từ chối 35, 25 trong 26 trùng bản gỡ tay. Công cụ không commit, không push, không đổi lịch sử, từ chối DECISIONS, GO-NO-GO và .autopilot, nên không mở rộng quyền của agent.
- Đường lùi: Bỏ xt_toil.py, mục trong install.py, xt_pack.py, xt.yaml; không có dữ liệu để lùi

### D-799 · 2026-12-11T10:19:41+00:00 · T-5504 rà tầng sâu: bộ phân loại tất định chạy ở chế độ báo cáo cho thấy chưa đủ dữ kiện để đổi tầng mặc định ở lớp nào. Chấp nhận kết luận và hai ngưỡng lớp rộng (từ 8 tệp, từ 4 mô-đun) do executor đặt?

- Phương án: (1) Giữ chính sách phân tầng hiện hành, chấp nhận bộ phân loại ở chế độ báo cáo và hai ngưỡng, để CE-07 đo trước khi đề xuất ADR · (2) Hạ tầng mặc định cho lớp thường ngay · (3) Bắt buộc bộ phân loại quyết định tầng
- Chọn: Giữ chính sách phân tầng hiện hành, chấp nhận bộ phân loại ở chế độ báo cáo và hai ngưỡng, để CE-07 đo trước khi đề xuất ADR
- Lý do (tiêu chí chất lượng cuối): Không lớp nào có từ 10 task tầng mặc định có Gate nên xanh lần đầu không phân biệt được hai tầng (gần 100 % ở cả hai, vì mỗi task chỉ ghi một lần loop record); đổi mặc định lúc này là đoán và có thể hạ năng lực việc phức tạp, trái chỉ thị giữ chất lượng. Bộ phân loại chỉ báo cáo bất đồng nên an toàn; năm lớp nhạy cảm, protected, đỏ trước, spec hở, rộng luôn đề xuất tầng sâu và không bao giờ đề xuất hạ. Hai ngưỡng lớp rộng thiên về thận trọng (nghiêng về tầng sâu). Quan sát ghi đè 59/127 lần chạy tầng sâu, nhiều ở task self/review nơi exec: không có hiệu lực, giao CE-07 đo trước rồi mới ADR.
- Đường lùi: Bỏ tier_report.py và §Phân tầng; không đổi chính sách nên không có gì để lùi

### D-800 · 2026-12-11T10:58:06+00:00 · Chủ repo yêu cầu xong toàn bộ kế hoạch đã có rồi mới ký phát hành, trong khi PLAN kỹ thuật tất định (D-784) hẹn T-5403 trở đi chỉ mở sau cổng ký harden. Xếp lại thế nào?

- Phương án: (1) Làm xong chương trình chi phí rồi chạy T-5401…T-5428 theo đợt (tối đa 3 song song) trước, ký phát hành sau cùng một lần; kiểm mới ở chế độ báo cáo, không nới cổng, và kiểm lại verify, đóng dấu sổ, release-check ở cây cuối · (2) Ký harden trước, chương trình tất định sau (đúng D-784) · (3) Chỉ làm đợt 1 rồi ký
- Chọn: Làm xong chương trình chi phí rồi chạy T-5401…T-5428 theo đợt (tối đa 3 song song) trước, ký phát hành sau cùng một lần; kiểm mới ở chế độ báo cáo, không nới cổng, và kiểm lại verify, đóng dấu sổ, release-check ở cây cuối
- Lý do (tiêu chí chất lượng cuối): Chủ repo là người có quyền cuối và đã nói rõ thứ tự: xong toàn bộ kế hoạch đã có rồi ký, và tạm hoãn việc ký. Lý do của D-784 (chương trình không được lấn cổng ký) vẫn được giữ bằng cách ký một lần ở cây cuối với verify và release-check chạy lại, nên không có chữ ký nào dựa trên bằng chứng cũ. Rủi ro: 26 PR chạm cổng và kiểm mới có thể làm cây đổi nhiều, nên kiểm mới đặt ở chế độ báo cáo (không nới ngưỡng, không skip test), mỗi task một PR, chỉ tối đa ba song song, và nếu một task làm đỏ cổng hoặc lấn cổng ký thì dừng mở lát mới và ký phần đã đạt theo D-784.
- Đường lùi: Quay lại D-784: ký harden trước rồi mở chương trình tất định sau

### D-801 · 2026-12-11T11:43:07+00:00 · T-5403 đồ thị import: chấp nhận ba lựa chọn của executor — SCC tính trên mọi cạnh giải được (kể cả deferred, dynamic), import ngoài repo trong try không ghi unresolved, import a.b.c chỉ tạo cạnh tới a.b.c?

- Phương án: (1) Chấp nhận cả ba; loại cạnh vẫn nằm trong baseline để T-5404 lọc; chế độ báo cáo · (2) Thêm SCC riêng cho cạnh static ngay · (3) Ghi cả optional ngoài repo bằng danh sách stdlib
- Chọn: Chấp nhận cả ba; loại cạnh vẫn nằm trong baseline để T-5404 lọc; chế độ báo cáo
- Lý do (tiêu chí chất lượng cuối): Một tập SCC đơn giản và tất định; loại cạnh đã nằm trong baseline nên T-5404 có thể lọc chu trình lúc nạp (static) khi cần mà không đổi lược đồ. Ghi optional ngoài repo cần sys.stdlib_module_names đổi theo phiên bản Python, làm baseline không ổn định giữa 3.13 và 3.15, trái yêu cầu tất định. Cạnh a.b.c không tới gói cha khớp hành vi import thật của Python. Đo trên repo: 74 mô-đun, 84 cạnh, 1 SCC 5 nút (xt, xt_deploy, xt_field, xt_flow, xt_release_ops) chỉ qua import trong hàm hoặc động, nên chu trình này không phải lỗi nạp; kiểm chỉ báo cáo theo D-800.
- Đường lùi: Bỏ import_graph.py và baseline; xt_guard_profile giữ hành vi cũ

### D-803 · 2026-12-11T12:48:34+00:00 · T-5510 bộ chạy paired benchmark: 4 biến x 8 cặp = 64 lượt nhưng trần 150 USD chỉ đủ khoảng 16 lượt; chia lớp 3/3/2; tiêu chí đạt chặt hơn chữ của task (khoảng bootstrap của tỉ lệ USD B/A dưới 1 và p90 wall time không tăng quá 10 %); nhánh A là harness hoàn tác commit của biến. Chọn thế nào?

- Phương án: (1) Xếp lịch từng biến theo thứ tự, trần dừng các biến sau và chúng nhận chưa đủ dữ kiện; chia lớp 3/3/2; giữ tiêu chí chặt; nhánh A hoàn tác commit của biến; chạy thật hoãn đến sau chữ ký bằng loop defer · (2) Gộp mọi biến thành một nhánh B · (3) Xin chủ repo nâng trần
- Chọn: Xếp lịch từng biến theo thứ tự, trần dừng các biến sau và chúng nhận chưa đủ dữ kiện; chia lớp 3/3/2; giữ tiêu chí chặt; nhánh A hoàn tác commit của biến; chạy thật hoãn đến sau chữ ký bằng loop defer
- Lý do (tiêu chí chất lượng cuối): Tách tác động từng biến là mục đích của so sánh có cặp, gộp lại làm mất khả năng quy kết; trần 150 USD là điều chủ repo đã duyệt (D-795) nên không tự nâng, biến nào hết ngân sách thì ghi chưa đủ dữ kiện, đúng nguyên tắc không vượt trần để lấy số đẹp. Tiêu chí chặt hơn (thêm khoảng bootstrap và p90) nghiêng về không nâng mặc định khi chưa chắc, phù hợp ưu tiên chất lượng; với n = 8 kết quả có thể là chưa đủ dữ kiện và đó là kết luận hợp lệ. Lớp 3/3/2 giảm số task sâu vì đắt nhất. Nhánh A hoàn tác đúng commit của biến cho so sánh sạch hơn dùng harness ở commit cha, vốn lẫn các thay đổi khác. Chạy thật cần tệp phê duyệt manifest của chủ và nằm ngoài đường ngắn D-802, nên loop defer.
- Đường lùi: Bỏ paired_bench.py và COST-BENCH.md; không có chi tiêu nào để lùi

### D-802 · 2026-12-11T12:19:38+00:00 · Chủ repo chọn đường ngắn: ký phát hành sớm. Xếp lại thế nào so với D-800, và chấp nhận T-5506 (ba tệp ngoài files:, tách lời gọi chờ theo từ khoá, ngưỡng repeat 5, same_failure 3, reread 2, stall 90)?

- Phương án: (1) Hoàn tất chương trình chi phí (T-5506, dựng bộ chạy T-5510, rà T-5511 không đổi mặc định), ký phát hành, rồi mới chạy chương trình tất định theo D-784; chạy benchmark trả phí và các task tất định sau chữ ký · (2) Giữ D-800, ký sau khi hết chương trình tất định
- Chọn: Hoàn tất chương trình chi phí (T-5506, dựng bộ chạy T-5510, rà T-5511 không đổi mặc định), ký phát hành, rồi mới chạy chương trình tất định theo D-784; chạy benchmark trả phí và các task tất định sau chữ ký
- Lý do (tiêu chí chất lượng cuối): Chủ repo chọn đường ngắn và ký sớm, nên D-800 bị thay bằng D-784 (chương trình tất định mở sau cổng ký harden); nhánh T-5403 đã làm xong được giữ cục bộ chưa đẩy. Chương trình chi phí chỉ làm phần không tốn ngân sách: T-5510 dựng bộ chạy paired bằng fixture tổng hợp, lần chạy thật trong trần 150 USD (D-795) hoãn đến sau chữ ký bằng loop defer, vì không có số benchmark thì T-5511 chỉ có thể kết luận giữ mặc định cũ, đúng nguyên tắc chỉ nâng khi có số. T-5506 chấp nhận: mặc định chỉ quan sát (XT_PROGRESS_SIGNALS=observe), không dừng agent, không đổi maxTurns; ba tệp ngoài phạm vi (xt.py một dòng SLICE_KINDS không thêm dòng, xt_flow.py loại progress là tuỳ chọn, hai test sổ lát) cần để thêm loại sự kiện progress; việc tách lời gọi chờ (sleep, until, tail -f, đọc /tmp) là quyết định đo lường hợp lý vì mọi chuỗi lặp dài ở lượt xanh đều là chờ Gate nền, nâng ngưỡng lên 17 sẽ làm tín hiệu vô dụng; dương giả đo được 1/657 (0,15 %), same_failure và stall chưa từng bật trên dữ liệu thật.
- Đường lùi: Quay lại D-800 bằng quyết định mới; XT_PROGRESS_SIGNALS=off trả hành vi cũ

### D-804 · 2026-12-11T13:28:11+00:00 · T-5511 (CE-08): chưa có lượt benchmark thật nào, quyết định rollout từng biến tối ưu chi phí thế nào?

- Phương án: (1) Không nâng mặc định biến nào, ghi trạng thái và công tắc lùi từng biến vào tài liệu điều phối, hoãn chạy benchmark thật và quyết định nâng đến sau chữ ký · (2) Nâng T-5506 sang warn mặc định · (3) Nâng bộ phân loại tầng thành quyết định thật
- Chọn: Không nâng mặc định biến nào, ghi trạng thái và công tắc lùi từng biến vào tài liệu điều phối, hoãn chạy benchmark thật và quyết định nâng đến sau chữ ký
- Lý do (tiêu chí chất lượng cuối): Nguyên tắc chủ repo: đo trước, tối ưu sau, kiểm chứng bằng số liệu thực tế; CE-07 chưa chạy nên không có số để nâng bất kỳ biến nào, và nâng khi chưa có số có thể hạ chất lượng. Bộ phân loại tầng chỉ báo cáo và còn chưa đủ dữ kiện (không lớp nào có 10 task mặc định có Gate). T-5506 mặc định observe chỉ ghi sổ; warn có dương giả 0,15 % nhưng chưa có số về lợi ích, nên giữ opt-in. T-5505 và T-5507 không đổi cơ chế cưỡng chế. Mỗi biến có công tắc lùi, ghi trong tài liệu điều phối; nâng mặc định cần số CE-07 trong trần 150 USD (D-795), tiêu chí §6 và ADR.
- Đường lùi: Gỡ mục Trạng thái rollout khỏi tài liệu điều phối

### D-805 · 2026-12-11T14:36:05+00:00 · Cắt bản phát hành nào cho pha harden hiện tại (203 commit kể từ v3.39.0, #975 đến #1182): số phiên bản và thứ tự ký?

- Phương án: (1) 3.40.0 (minor: thêm công cụ, sổ chi phí, chia tải CPU, chỉnh Kiểm LOOP-ORCH-002), theo bốn PR như 3.39.0: cắt bản kèm GO-NO-GO, dời mốc và điền subject, agent ký (release_signoff: agent, ADR-0074), ghi PROGRESS · (2) 3.39.1 (patch) · (3) Chưa cắt bản
- Chọn: 3.40.0 (minor: thêm công cụ, sổ chi phí, chia tải CPU, chỉnh Kiểm LOOP-ORCH-002), theo bốn PR như 3.39.0: cắt bản kèm GO-NO-GO, dời mốc và điền subject, agent ký (release_signoff: agent, ADR-0074), ghi PROGRESS
- Lý do (tiêu chí chất lượng cuối): Chủ repo yêu cầu ký phát hành sau khi xong kế hoạch. Thay đổi gồm công cụ mới (xt_slots, xt_verify_pool, xt_cost_ingest, xt_toil, tier_report, paired_bench, xt_progress), biến môi trường mới và chỉnh phần Kiểm của LOOP-ORCH-002 đổi cách dự án đích đọc mục, nên theo SemVer và conventions.md là minor, không phải patch. Trạng thái máy: loop verify --all xanh 23 Gate + 69 lệnh kiểm blueprint ở 9d0fb41c, release-check GO không FAIL, audit check --strict đạt, mọi PR CI xanh. xt.yaml khai release_signoff: agent nên agent ký bằng release-sign sau khi PR GO-NO-GO merge (ADR-0074), như bản 3.39.0. Ghi rõ trong GO-NO-GO: sửa T-5336/T-5337 chưa có lượt rà độc lập thứ hai (D-780, D-782), chương trình kỹ thuật tất định T-5402…T-5428 và chạy benchmark trả phí CE-07 hoãn sau chữ ký (D-802), nợ 🟢 AUD-HAR-927…929.
- Đường lùi: Không bump VERSION, không ký; bản 3.39.0 vẫn là bản phát hành gần nhất

### D-806 · 2026-12-11T15:48:37+00:00 · Đưa việc truy xuất mã theo task vào lộ trình theo cách nào?

- Phương án: (1) Tích hợp cx và phụ thuộc runtime của dự án đó · (2) Thử nghiệm lõi Python cục bộ, lập chuẩn đo ngoại tuyến trước, dùng lại context và sổ chi phí · (3) Tiếp tục giao mọi lượt tra cứu cho Explore
- Chọn: Thử nghiệm lõi Python cục bộ, lập chuẩn đo ngoại tuyến trước, dùng lại context và sổ chi phí
- Lý do (tiêu chí chất lượng cuối): Phù hợp lõi stdlib và giấy phép của khung. Đo độ phủ thân hàm, độ chính xác nguồn và chi phí hoàn thành trên cùng task trước khi quyết định rollout. Ưu tiên sau đường ký đang chạy.
- Đường lùi: Đóng PLAN ở trạng thái đề xuất và tiếp tục dùng context cùng Explore hiện có.

### D-807 · 2026-12-11T16:19:04+00:00 · Chủ repo yêu cầu nghiên cứu lại PR #1186 (kế hoạch XCE), hợp nhất kế hoạch và triển khai luôn. Hợp nhất và xếp thứ tự thế nào?

- Phương án: (1) Tiếp quản #1186 (gộp main vào nhánh, thêm mục Hợp nhất), giữ XCE là nhánh đo của chương trình chi phí và dùng đồ thị import T-5403; thứ tự: T-5403, rồi P0 T-5512 đến T-5516 tuần tự, rồi P1 và P2 theo kết luận của T-5516; chương trình tất định T-5404 trở đi song song khi files không giao · (2) Giữ XCE là kế hoạch riêng, không nối · (3) Gộp T-5512…T-5522 vào PLAN-cost
- Chọn: Tiếp quản #1186 (gộp main vào nhánh, thêm mục Hợp nhất), giữ XCE là nhánh đo của chương trình chi phí và dùng đồ thị import T-5403; thứ tự: T-5403, rồi P0 T-5512 đến T-5516 tuần tự, rồi P1 và P2 theo kết luận của T-5516; chương trình tất định T-5404 trở đi song song khi files không giao
- Lý do (tiêu chí chất lượng cuối): Đã tái hiện số đo của #1186: lệnh context --symbols cho T-5505 trả đúng 2.853 byte như bảng. Sau khi bản 3.40.0 ký xong, điều kiện hoãn của D-802 đã hết, và chủ repo yêu cầu triển khai. XCE dùng lại sổ chi phí, KPI cửa sổ, paired_bench và quy tắc quyết định của CE-07, nên nối vào chương trình chi phí là đúng nguyên tắc không dựng hệ đo thứ hai; không gộp thân task sang PLAN-cost vì files của T-5512 đến T-5522 và phụ thuộc riêng nên giữ PLAN riêng cho plan waves rõ. T-5513 và T-5517 phụ thuộc T-5403 (đồ thị import, xt_guard_profile) nên T-5403 đi trước. P0 chỉ ngoại tuyến, 0 USD; pilot trả phí cần manifest, trần và phê duyệt riêng; mặc định giữ cũ (D-804).
- Đường lùi: Đóng PLAN XCE ở trạng thái đề xuất theo D-806 và tiếp tục dùng context cùng Explore

### D-808 · 2026-12-11T17:09:32+00:00 · Chủ repo hỏi vì sao PR nháp vẫn chạy CI và dặn: nếu ảnh hưởng PR khác thì luôn tắt. Có tắt không?

- Phương án: (1) Khôi phục điều kiện bỏ qua PR nháp ở các job nặng của ci.yml (như #1075), quality đỏ trên nháp, ready_for_review chạy đủ; sửa test_ci tương ứng · (2) Giữ CI chạy trên PR nháp
- Chọn: Khôi phục điều kiện bỏ qua PR nháp ở các job nặng của ci.yml (như #1075), quality đỏ trên nháp, ready_for_review chạy đủ; sửa test_ci tương ứng
- Lý do (tiêu chí chất lượng cuối): Đã đo: repo public không tốn phút, concurrency theo từng PR nên không chặn run khác, nhưng mọi job dùng chung một hồ runner; ở run CI của #1187 lúc nháp, 32 job chờ runner trung vị 14 giây, tối đa 215 giây khi trùng CI của PR khác. Vậy có ảnh hưởng, và chủ repo đã dặn tắt. LOOP-STOP-031 (b) cũng mô tả PR nháp bỏ job nặng; #1116 gỡ điều đó như phần phụ của một sửa guard. Khôi phục đúng hai hunk ci.yml và test_ci.py của #1116, không đụng phần guard. An toàn: job con skipped khác success nên quality đỏ trên nháp, nháp không merge được, ready_for_review kích chạy đủ; PR đáy được ready ngay khi tạo nên không mất thời gian.
- Đường lùi: Revert commit này, CI nháp chạy lại

### D-809 · 2026-12-11T18:17:30+00:00 · Chủ repo yêu cầu audit và xoá mã chết, mã trùng lặp, thứ không còn áp dụng và ghi chú lỗi thời trên toàn repo. Sáu lô rà đã xong; sửa đến đâu trong đợt này?

- Phương án: (1) Xoá hết mục đã chứng minh chết hoặc trùng (cả test đi kèm, sửa test thay vì xoá ca để giữ phủ 100 %), dời PLAN đã xong vào archive, sửa ghi chú sai; GIỮ và ghi nợ có hạn các mục cần ADR hoặc ảnh hưởng dự án đích (khối chuyển đổi từ bản 2.x, lệnh loop resume cũ, stub merge-gate, TRAY_ENV, bảy loại xt_checks, DANGER_MARKERS) · (2) Xoá luôn cả mục cần ADR và tương thích ngược dự án đích · (3) Chỉ ghi nhận, không sửa
- Chọn: Xoá hết mục đã chứng minh chết hoặc trùng (cả test đi kèm, sửa test thay vì xoá ca để giữ phủ 100 %), dời PLAN đã xong vào archive, sửa ghi chú sai; GIỮ và ghi nợ có hạn các mục cần ADR hoặc ảnh hưởng dự án đích (khối chuyển đổi từ bản 2.x, lệnh loop resume cũ, stub merge-gate, TRAY_ENV, bảy loại xt_checks, DANGER_MARKERS)
- Lý do (tiêu chí chất lượng cuối): Sáu lô đo được: mã chết thật rất ít (8 tên không với tới được từ mã cấp mô-đun, 3 hằng bị định nghĩa trùng và bị bản sau che trong guard, các hàm bọc mỏng), chủ yếu là test dùng, nên xoá hàm và sửa test gọi thẳng hàm bên dưới giữ nguyên phủ. approved_for_tag và 3 tệp repairs là báo nhầm, giữ. Guard chỉ xoá khi chứng minh quyết định allow/deny không đổi, trần 25.459 không tăng. Các mục tương thích ngược nâng cấp từ bản cũ, loop resume (ADR-0051 hẹn gỡ bằng ADR), merge-gate (chờ ruleset sống của dự án khác), TRAY_ENV (đổi lược đồ dữ liệu đã commit) vẫn có đường gọi sống hoặc ảnh hưởng dự án đích đã cài: xoá bây giờ trái tiêu chí giữ đường lùi, nên ghi nợ có hạn, mỗi mục sẽ cần một ADR riêng. Thứ tự: ba executor song song ở worktree riêng với tệp không giao nhau (mã prod trừ guard, guard, tài liệu và ghi chú), gom helper test trùng sau khi PR guard merge vì cùng sửa tests/test_hooks.py.
- Đường lùi: Revert các PR của đợt này, không đổi dữ liệu nào

### D-810 · 2026-12-11T19:30:18+00:00 · Điều kiện env trong _opaque_value_why của guard chưa từng có hiệu lực vì CD_WORD_RE bản sau che bản đầu. Giữ hành vi hiện hành hay thêm env vào điều kiện?

- Phương án: (1) Giữ hành vi hiện hành, xoá bản bị che; ghi nợ để xét siết riêng bằng task có ca fixture đối chứng · (2) Thêm env vào điều kiện ngay (siết)
- Chọn: Giữ hành vi hiện hành, xoá bản bị che; ghi nợ để xét siết riêng bằng task có ca fixture đối chứng
- Lý do (tiêu chí chất lượng cuối): Đợt này là xoá mã chết với điều kiện quyết định allow/deny không đổi: nạp guard.py đã chứng minh không hàm nào đọc bản đầu lúc nạp nên bản đầu chưa từng có hiệu lực, và autonomy-bench giữ 4621/4621 ca, chặn oan 0, fixture guard.json không đổi. Siết thêm env có thể đổi quyết định của lệnh env X=1 và đòi ca fixture đối chứng chặn oan cùng chỗ trống dòng dưới trần 25.459; đó là thay đổi hàng rào bảo mật nên phải làm thành task riêng có test, không lẫn vào đợt xoá. Ghi chú: đây là khoảng trống tiềm tàng nhưng hành vi hiện hành đã được tập test hiện có khoá, và FUNC_DEF_RE hai bản không bản nào bao trọn bản kia (bản bị che khớp `1f() { bash; }`, bản đang chạy khớp `f() if true; then bash; fi`), nên giữ bản đang chạy để hành vi không đổi; lỗ hổng tên hàm bắt đầu bằng chữ số ở bản đang chạy do audit bắt, xem ghi sổ.
- Đường lùi: Khôi phục bản đầu CD_WORD_RE; hành vi thực tế không đổi

### D-811 · 2026-12-11T22:36:43+00:00 · Chủ repo đặt trần CE-07 xuống 50 USD (D-795 đặt 150 USD, cohort 8 task, 4 biến, lịch 64 lượt). Ở ~9,41 USD/lượt, 50 USD chỉ đủ khoảng 5 lượt. Thu hẹp phạm vi thế nào để khớp trần?

- Phương án: (1) Trần 50 USD, một biến (đường context T-5505), cohort 2 task lớp vừa, tối đa 4 lượt (~38 USD); kết luận luôn 'chưa đủ dữ kiện' vì dưới 6 cặp, chỉ đo khả thi và chi phí thật mỗi lượt · (2) Trần 50 USD nhưng giữ cohort 8 và 4 biến: bộ chạy dừng sau ~5 lượt, thiếu cặp, tốn tiền mà không có số dùng được · (3) Giữ trần 150 USD của D-795 và hoãn CE-07
- Chọn: Trần 50 USD, một biến (đường context T-5505), cohort 2 task lớp vừa, tối đa 4 lượt (~38 USD); kết luận luôn 'chưa đủ dữ kiện' vì dưới 6 cặp, chỉ đo khả thi và chi phí thật mỗi lượt
- Lý do (tiêu chí chất lượng cuối): Chủ repo chọn trần 50 USD và giao hướng thu hẹp cho phiên chính. Đúng và an toàn trước: không để benchmark tuyên bố thắng trên 2 cặp, nên thêm sàn MIN_PAIRS=6 khiến kết luận pilot luôn là chưa đủ dữ kiện, không bao giờ 'đạt'. Phương án hai đốt 50 USD cho lịch bị cắt giữa chừng; một biến, 2 task cho số đo USD/lượt thật và kiểm tra bộ chạy hoạt động, đủ làm đầu vào cho pilot XCE và cho quyết định có đáng chi 150 USD hay không. CE-08 vẫn giữ mặc định cũ; D-802 vẫn khoá chạy thật, chưa mở. Chạy thật vẫn cần manifest chủ duyệt.
- Đường lùi: Đặt lại CAP_USD=150, QUOTA 3/3/2, bỏ PILOT_VARIANTS và MIN_PAIRS trong scripts/xt_eng/paired_bench.py rồi sinh lại docs/ops/COST-BENCH.md; không có dữ liệu nào để lùi

### D-812 · 2026-12-12T00:19:46+00:00 · T-5407: mô-đun mới xt_policy_types nhập trong thân on_check hay ở đầu xt_merge_actor.py? Nhập ở đầu làm đỏ các test chép một vài mô-đun (tests/test_hooks, test_loop_wait, test_hook_precompact_output), nằm ngoài files của task

- Phương án: (1) Giữ nhập trong thân hàm; bản cài thiếu xt_policy_types chỉ lỗi khi merge-check gặp verdict merge (không bao giờ cho merge nhầm), ghi nợ chuyển lên đầu tệp · (2) Chuyển lên đầu tệp và sửa các test ngoài phạm vi files
- Chọn: Giữ nhập trong thân hàm; bản cài thiếu xt_policy_types chỉ lỗi khi merge-check gặp verdict merge (không bao giờ cho merge nhầm), ghi nợ chuyển lên đầu tệp
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: lỗi chỉ làm merge-check thất bại (fail-closed: guard đọc stdout rỗng thành `lỗi` rồi `ask`), không đổi verdict; cài đúng luôn có đủ hai tệp (install.py và xt_pack.py đã thêm, test_pack kiểm khớp). Giữ phạm vi task nhỏ, đảo ngược được; nâng lên đầu tệp là việc riêng kèm sửa các test chép mô-đun. Rà độc lập (opus, xhigh) đã tái hiện bản cài thiếu mô-đun và xác nhận không nơi nào nuốt lỗi rồi cho merge.
- Đường lùi: Chuyển import lên đầu xt_merge_actor.py và thêm xt_policy_types vào danh sách chép của các test

### D-813 · 2026-12-12T01:32:10+00:00 · T-5404: PLAN nói 'ranh giới domain/policy/I/O đã duyệt' nhưng repo không có tài liệu nào liệt kê ranh giới đó, và import_graph.py baseline sẽ xoá ba khoá boundary_* khỏi architecture-baseline.json. Chốt vùng/luật và xử lý baseline thế nào?

- Phương án: (1) Giữ hai luật seed executor đặt (B-ENTRY: không tệp nào import ngược scripts/xt.py theo ADR-0090, 10 ngoại lệ có chủ/lý do/điều kiện xoá; B-POLICY-IO: nhóm merge/review-ceiling không import deploy/release_ops/ops_setup/field, 0 vi phạm), SPEC §8 ghi đề xuất; chế độ báo cáo; sửa import_graph baseline giữ khoá boundary_* ở T-5423 · (2) Chờ chủ duyệt danh sách vùng/luật trước khi nhận T-5404
- Chọn: Giữ hai luật seed executor đặt, SPEC §8 ghi đề xuất; chế độ báo cáo; sửa import_graph baseline giữ khoá boundary_* ở T-5423
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: chế độ báo cáo, chưa nối cổng (T-5423 mới nối) nên luật sai chỉ cho báo cáo sai, không chặn ai; hai luật đo được từ ADR-0090 và ranh giới nhóm merge hiện 0 vi phạm. Chờ chủ làm dừng cả chương trình trong khi sửa luật chỉ là sửa JSON, đảo ngược được. Rủi ro xoá khoá boundary_* được che vì boundaries check thoát 2 khi thiếu khoá và SPEC §8 ghi giới hạn; sửa gốc ở T-5423 trước khi nối cổng.
- Đường lùi: Revert PR T-5404; hoặc sửa boundary_zones/boundary_rules trong architecture-baseline.json, không đổi mã

### D-814 · 2026-12-12T01:47:49+00:00 · T-5405: báo cáo typecheck_scope thấy xt_history.py và xt_resource_baseline.py (có khối __main__) không có trong optional_scripts của install.py; xt_derived.py đã được executor xếp build-dev-only theo ADR-0087. Cài sang dự án đích hay dev-only?

- Phương án: (1) Chế độ báo cáo, để hai tệp là phát hiện mở (chưa vào ngoại lệ FIXED), giữ xt_derived trong FIXED vì ADR-0087 ghi rõ chỉ repo khung; quyết cài/không cài ở T-5423 trước khi nối cổng · (2) Đưa ngay hai tệp vào FIXED là dev-only
- Chọn: Chế độ báo cáo, để hai tệp là phát hiện mở (chưa vào ngoại lệ FIXED), giữ xt_derived trong FIXED vì ADR-0087 ghi rõ chỉ repo khung; quyết cài/không cài ở T-5423 trước khi nối cổng
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: cách hiểu chặt hơn là coi tệp thiếu cho tới khi có bằng chứng; xt_history được dev-task.sh gọi fail-open nên có thể cố ý không cài, nhưng xt_resource_baseline chưa rõ chỗ dùng, đoán ngoại lệ sẽ che một lỗi cài thật. Chế độ báo cáo nên không chặn ai; ngoại lệ đã có căn cứ (xt_derived, ADR-0087) thì giữ.
- Đường lùi: Revert PR T-5405 hoặc thêm hai tệp vào bảng FIXED của scripts/xt_eng/typecheck_scope.py kèm quyết định

### D-815 · 2026-12-12T06:43:35+00:00 · T-5419: test_pack.TreeClassificationTest (unclassified) làm test đỏ khi PR khác thêm scripts/xt_*.py hoặc gói mới chưa xếp vào artefact/repo-khung; giữ đỏ hay chỉ báo cáo?

- Phương án: (1) Giữ test đỏ: mô-đun mới buộc phải phân loại ngay (REPO_ONLY_* hoặc ARTIFACT_SCRIPTS/install.py), chạm các PR song song một lần · (2) Chỉ báo cáo, không làm test đỏ
- Chọn: Giữ test đỏ: mô-đun mới buộc phải phân loại ngay (REPO_ONLY_* hoặc ARTIFACT_SCRIPTS/install.py), chạm các PR song song một lần
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn trước: mô-đun chưa phân loại là rủi ro thiếu tệp ở dự án đích (đã từng xảy ra ở xt_derived/xt_history, D-814); cách hiểu chặt hơn thắng. Chi phí chỉ là một dòng phân loại ở PR sinh mô-đun mới, CI báo ngay. Test đỏ ở PR song song chỉ xảy ra khi mô-đun nằm ngoài phân loại; T-5406 (xt_eng/dead_code.py) kiểm sau khi gộp main.
- Đường lùi: Đổi unclassified thành báo cáo trong scripts/xt_pack.py và bỏ TreeClassificationTest; không dữ liệu nào để lùi

### D-816 · 2026-12-12T09:50:58+00:00 · T-5408: hai phát hiện ngoài phạm vi — (1) _ci_blocker/_ci_buckets coi check bắt buộc có conclusion lạ là đạt (fail-open, tái hiện bằng đọc mã xt.py:6589-6603); (2) check_verdict nhánh human giữ eligible/auto_merge_ok true dù verdict human. Xử lý thế nào?

- Phương án: (1) (1) ghi hàng audit 🟠 mở + sửa ở PR riêng ngay sau T-5408 (trạng thái lạ → not_run, 4 ca đỏ vào rollup.json/pr.json); (2) ghi 🟢 mở, không đổi hành vi JSON trong lát này · (2) Mở rộng files T-5408 sang scripts/xt.py và sửa luôn · (3) Ghi chấp nhận có hạn cả hai vì GitHub chỉ phát conclusion thuộc enum
- Chọn: (1) ghi hàng audit 🟠 mở + sửa ở PR riêng ngay sau T-5408 (trạng thái lạ → not_run, 4 ca đỏ vào rollup.json/pr.json); (2) ghi 🟢 mở, không đổi hành vi JSON trong lát này
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn trước: cổng merge fail-open với trạng thái lạ là cách hiểu lỏng; sửa là cách hiểu chặt hơn và nhỏ. Giữ lát T-5408 chỉ-test (không đổi mã sản xuất, đảo ngược được) nên tách PR riêng; GitHub ruleset vẫn chặn phía server nên 🟠 chứ không 🔴. (2) JSON tự mâu thuẫn nhưng guard chỉ đọc verdict, đổi hành vi cần sửa test T-5407 nên ghi 🟢.
- Đường lùi: Revert PR T-5408 (chỉ test/corpus); hai hàng sổ đổi trạng thái sang chấp nhận có hạn kèm lý do

### D-817 · 2026-12-12T10:18:16+00:00 · T-5406: kiểm kê có 22 ứng viên chỉ còn test gọi (subject_fingerprint, perf_load, suite_workflows, note_pr, DANGER_MARKERS, 17 HELP ở xt_checks/kind_*), 0 ứng viên xoá cơ học an toàn. Xoá, giữ hay mở files sang xt.py/guard.py/xt_checks để thử refactor?

- Phương án: (1) Kết thúc bằng inventory có chứng cứ (chế độ báo cáo), không xoá gì; ghi note_pr (docstring bảo worker gọi nhưng không ai gọi) là 🟢 mở vì là hở nối dây chứ không phải mã chết · (2) Mở files sang xt.py/xt_parallel.py/guard.py/xt_checks* và xoá các ứng viên test-only cùng assert · (3) Ghi chấp nhận có hạn cả 22
- Chọn: Kết thúc bằng inventory có chứng cứ (chế độ báo cáo), không xoá gì; ghi note_pr (docstring bảo worker gọi nhưng không ai gọi) là 🟢 mở vì là hở nối dây chứ không phải mã chết
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn trước: PLAN cho phép kết thúc bằng inventory khi chưa có ứng viên đủ an toàn; test-only là hợp đồng công khai có thể có người dùng ngoài repo (subject_fingerprint, perf_load) nên xoá là cách hiểu lỏng. Ba tệp đích gồm guard.py ở trần dòng và xt.py ở trần 23.626, không nên chạm cho lợi ích nhỏ. Giữ đường lùi: chỉ thêm mô-đun báo cáo. note_pr cần quyết riêng với chủ worker (PLAN-guard-split).
- Đường lùi: Revert PR T-5406 (mô-đun xt_eng/dead_code.py, test, inventory; không đổi mã sản xuất)

### D-818 · 2026-12-12T14:26:49+00:00 · T-5409: đề xuất Hypothesis dev-only trong PROPERTY-PILOT.md hay không?

- Phương án: (1) Không đề xuất: chưa có số đo so sánh vì Hypothesis chưa cài; stdlib 1000 ca x 10 thuộc tính ~0,08 giây, bắt đủ 2 claim sai và 3 mutant · (2) Đề xuất ở lát sau kèm đo cùng mutant và cùng ngân sách thời gian
- Chọn: Không đề xuất: chưa có số đo so sánh vì Hypothesis chưa cài; stdlib 1000 ca x 10 thuộc tính ~0,08 giây, bắt đủ 2 claim sai và 3 mutant
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: PLAN chỉ cho đề xuất khi số đo chứng minh lợi ích, hiện chưa có số; không thêm phụ thuộc. Điều kiện mở phương án 2 đã ghi ở mục 5 PROPERTY-PILOT.md; stdlib đã đủ cho mục tiêu pilot.
- Đường lùi: Mở lát đo Hypothesis dev-only theo điều kiện mục 5 PROPERTY-PILOT.md; không có dữ liệu nào để lùi

### D-819 · 2026-12-12T14:45:41+00:00 · T-5412: model merge stdlib (chưa chạy TLC) có được tính là bằng chứng lớp 4 cho DE-I02 khi nghiệm thu không?

- Phương án: (1) Tính kèm phạm vi đã duyệt; chạy TLC thật là task riêng, không bắt buộc · (2) Giữ DE-I02 ở chưa kiểm chứng tới khi có TLC (ghim jar theo SHA-256, thêm Java vào job phát triển)
- Chọn: Tính kèm phạm vi đã duyệt; chạy TLC thật là task riêng, không bắt buộc
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: báo cáo ghi trung thực chưa chạy TLC và phạm vi đã duyệt, DE-I02 phần TLC vẫn là chưa kiểm chứng, không khai quá bằng chứng. Phương án 2 kéo thêm phụ thuộc Java và ghim jar ra ngoài phạm vi task; tài liệu nguồn coi model stdlib là phương án riêng khi chưa có TLC.
- Đường lùi: Đổi mô tả DE-I02 về chưa kiểm chứng ở FORMAL-MERGE-PILOT.md và bỏ tham chiếu bằng chứng lớp 4

### D-820 · 2026-12-12T14:45:43+00:00 · T-5412: ghim head không phân biệt được trong model vì merge là nguyên tử (bo_ghim_rieng không vỡ gì). Xử lý thế nào?

- Phương án: (1) Task sau (T-5413 hoặc riêng) tách merge thành đọc lại rồi merge để có cửa sổ xen giữa · (2) Chấp nhận là giới hạn đã ghi trong báo cáo
- Chọn: Task sau (T-5413 hoặc riêng) tách merge thành đọc lại rồi merge để có cửa sổ xen giữa
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: đây là chỗ ghim head có giá trị thật nên cần model phân biệt được; giới hạn đang ghi rõ trong báo cáo nên không có khai quá. Không đổi gì ở T-5412, chỉ định hướng task sau (T-5413 chiếu state sang hàm quyết định thực).
- Đường lùi: Bỏ ghi chú định hướng; model giữ nguyên

### D-821 · 2026-12-12T15:09:08+00:00 · T-5416: bằng chứng evidence đời cũ (thiếu trường v2) ở bước tick xử lý thế nào?

- Phương án: (1) Vẫn cho tick, loop verify chạy lại Gate (loop verify --all trước done đã chạy lại mọi Gate) · (2) Bắt loop record lại mới được tick
- Chọn: Vẫn cho tick, loop verify chạy lại Gate (loop verify --all trước done đã chạy lại mọi Gate)
- Lý do (tiêu chí chất lượng cuối): Phương án 2 chặt hơn nhưng làm đỏ nhiều fixture viết tay ngoài files và buộc mọi vòng đang chạy record lại. Phương án 1 vẫn fail-closed ở cổng done vì verify --all chạy lại mọi Gate; evidence lạ, sai task, sai revision, nguồn symlink thì không được nhận.
- Đường lùi: Đổi _verdict_task đòi schema 2 và sửa các fixture test_xt_loop tương ứng

### D-822 · 2026-12-12T15:09:10+00:00 · T-5416: merge_decision khi PR thiếu headRefOid trả gì?

- Phương án: (1) wait (đọc lại PR, dữ liệu gh có thể thiếu tạm thời) · (2) human
- Chọn: wait (đọc lại PR, dữ liệu gh có thể thiếu tạm thời)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: trước đó máy ra lệnh --match-head-commit rỗng (tái hiện bằng probe), nay không merge khi thiếu head; wait không bao giờ cho merge, tự hết khi gh trả đủ dữ liệu, không kéo người vào việc thoáng qua.
- Đường lùi: Đổi nhánh thiếu head sang verdict human ở merge_decision

### D-823 · 2026-12-12T15:09:11+00:00 · T-5416: xt_evidence.py nạp tuỳ chọn (addon) hay bắt buộc import?

- Phương án: (1) addon: bản cài tối giản thiếu xt_evidence.py giữ luật cũ · (2) Bắt buộc import, sửa danh sách chép mô-đun ở test_hooks, test_loop_wait, test_hook_precompact_output
- Chọn: addon: bản cài tối giản thiếu xt_evidence.py giữ luật cũ
- Lý do (tiêu chí chất lượng cuối): Cách 2 cần sửa test ngoài files của task; cách 1 giữ lát nhỏ, đảo ngược được, bản cài đủ mô-đun luôn có xt_evidence (install.py và xt_pack.py đã thêm). Nâng lên import bắt buộc làm ở task sau.
- Đường lùi: Đổi addon thành import đầu tệp và thêm xt_evidence vào danh sách chép của ba test

### D-824 · 2026-12-12T15:23:58+00:00 · T-5414: ba khoảng trống 🟠 của worker (G1 hoàn tất không xét thế hệ, G3 crash trước commit đầu giữ lát vô hạn, G4 lượt mới thừa hưởng tuổi lượt cũ) xử lý thế nào?

- Phương án: (1) Ghi sổ 🟠 chấp nhận có hạn 2027-01-21, chủ T-3853 (phần CÒN của PLAN-guard-split); mô phỏng T-5414 giữ đáp án đúng ở spec_finish và kịch bản để nhắc · (2) Mở rộng files T-5414 sang xt_parallel.py và xt_worker.py để sửa ngay cả ba
- Chọn: Ghi sổ 🟠 chấp nhận có hạn 2027-01-21, chủ T-3853 (phần CÒN của PLAN-guard-split); mô phỏng T-5414 giữ đáp án đúng ở spec_finish và kịch bản để nhắc
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: ba khoảng trống là phối hợp worker (giữ lát, từ chối hoàn tất cũ), không phải lỗ hổng bảo mật hay mất dữ liệu, và merge vẫn qua CI cùng cổng merge. Sửa cần quyết định thiết kế (nơi ghi giờ nhận, nơi so epoch) thuộc T-3853; trộn vào lát mô phỏng làm phình phạm vi và khó đảo ngược. Test mô phỏng đã ghim các khoảng trống nên sẽ đỏ khi sửa để nhắc cập nhật fixture.
- Đường lùi: Mở lại ba hàng AUD-HAR-1006/1008/1009 ở trạng thái mở và làm sớm trong T-3853

### D-825 · 2026-12-12T15:35:27+00:00 · T-5413: DIV-CARRY — SPEC DE-I03 nói review đúng head, nhưng hàm thật cho review sạch ở head cũ đi tiếp khi head mới chỉ là cập nhật nhánh sạch (AUD-HAR-059). Xử lý thế nào?

- Phương án: (1) Giữ hàm thật; sửa SPEC DE-I03 và thêm biến thể carry vào model ở task sau (ghi hàng AUD 🟢 mở) · (2) Siết hàm thật, bỏ mang qua (thêm một vòng review sau mỗi lần cập nhật nhánh, đảo ngược AUD-HAR-059) · (3) Giữ nguyên, chỉ ghi nhận ca lệch
- Chọn: Giữ hàm thật; sửa SPEC DE-I03 và thêm biến thể carry vào model ở task sau (ghi hàng AUD 🟢 mở)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: hàm thật chặt bằng hoặc hơn model ở mọi ca lệch khác và cơ chế mang qua có lý do riêng đã audit (AUD-HAR-059, dấu phạm vi v2); siết nó đổi hành vi sản xuất ngoài phạm vi test-only của T-5413. Để SPEC lệch hàm thật mà không ghi là che khuất, nên ghi hàng mở để sửa SPEC và model.
- Đường lùi: Bỏ hàng AUD-HAR-1011; ca lệch DIV-CARRY vẫn ghi ở fixture conformance

### D-826 · 2026-12-12T15:35:28+00:00 · T-5413: policy_cu (contract lúc quyết) không có tương ứng trong hàm thật vì hàm thật luôn đọc contract hiện tại; chỉ lộ ở trace, không lộ ở lưới 240 dòng. Xử lý thế nào?

- Phương án: (1) Ghi nhận như hiện tại (giới hạn đã ghi trong fixture và FORMAL-MERGE-PILOT §9) · (2) Thêm chiều decided vào lưới (số dòng gấp đôi, test chậm hơn)
- Chọn: Ghi nhận như hiện tại (giới hạn đã ghi trong fixture và FORMAL-MERGE-PILOT §9)
- Lý do (tiêu chí chất lượng cuối): Phương án 2 gấp đôi thời gian test (~17 giây, đã gọi guard 240 lần mỗi lần dựng) chỉ để phủ một biến thể mà hàm thật không có đối ứng; hành vi thật đã đúng (đọc contract hiện tại, chặt hơn). Giới hạn được ghi trung thực nên không khai quá.
- Đường lùi: Thêm chiều decided vào lưới ở tests/verification/merge/projection.py và sinh lại fixture

### D-827 · 2026-12-12T17:22:41+00:00 · T-5410: mutant treo (timeout) và lỗi bộ chạy được chấm thế nào so với contract cũ của mutate-guard?

- Phương án: (1) Giữ hai cách đọc song song: contract cũ tính cả hai là bị giết, bộ đo mới xt_mutate.measure để riêng và không tính vào điểm · (2) Đổi mutate-guard báo treo/lỗi bộ chạy riêng, exit khác 0 khi có lỗi bộ chạy
- Chọn: Giữ hai cách đọc song song: contract cũ tính cả hai là bị giết, bộ đo mới xt_mutate.measure để riêng và không tính vào điểm
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: PLAN yêu cầu ghi kết quả song song với contract cũ trước khi xét đổi phần tổng hợp hay weekly job; đổi exit của mutate-guard là đổi cổng CI chưa có số đo thật. Điều kiện mở phương án 2 ghi ở MUTATION-POLICY-PILOT.md §4 (khi job tuần thật sự gặp treo hoặc lỗi bộ chạy).
- Đường lùi: Đổi cmd_mutate_guard báo ba loại riêng và cập nhật test_mutate_guard cùng mutation.yml

### D-828 · 2026-12-12T17:22:44+00:00 · T-5410: đưa xt_mutate.measure vào job tuần mutation.yml ngay hay chờ?

- Phương án: (1) Thêm ngay một bước (~30 giây với 4 tiến trình) · (2) Chờ sửa GAP-HOLD-STALE-KEYS (mutant hold_stale sống) rồi mới thêm để job không đỏ
- Chọn: Chờ sửa GAP-HOLD-STALE-KEYS (mutant hold_stale sống) rồi mới thêm để job không đỏ
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: thêm bước khi biết một mutant sống làm job tuần đỏ ngay hoặc phải nới ngưỡng, mà luật cấm nới cổng để xanh. Chờ có khẳng định đủ khoá ở test_merge_actor rồi mới nối; chạm cấu hình CI đã được tránh trong lát này. Thời gian thật của mutation.yml (~15 phút/36 mutant, chú thích ghi ~4 phút) cần đo lại trên runner trước.
- Đường lùi: Thêm bước measure vào .github/workflows/mutation.yml kèm lý do trong commit

### D-829 · 2026-12-12T17:53:57+00:00 · T-5411: loop record --task T -- "" (lệnh rỗng) trả exit 0 và ghi evidence exit_code 0, trong khi record -- không có lệnh trả exit 2. Xử lý thế nào?

- Phương án: (1) Từ chối lệnh rỗng hoặc chỉ khoảng trắng bằng exit 2, nhất quán với ca thiếu lệnh (task nhỏ riêng chạm xt.py) · (2) Giữ nguyên, coi như true/: (lệnh bất kỳ khác Gate đã bị loop verify không nhận)
- Chọn: Từ chối lệnh rỗng hoặc chỉ khoảng trắng bằng exit 2, nhất quán với ca thiếu lệnh (task nhỏ riêng chạm xt.py)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: evidence exit 0 từ lệnh rỗng là bằng chứng giả dù hiện không tick và không được nhận; từ chối ở gốc chặt hơn. Nhưng sửa đổi mã sản xuất ở xt.py nằm ngoài lát test-only của T-5411 nên ghi hàng 🟢 mở và làm ở lát riêng; test hiện ghim không tick và không thành bằng chứng Gate.
- Đường lùi: Bỏ hàng AUD-HAR-1016; hành vi record với lệnh rỗng giữ nguyên

### D-830 · 2026-12-12T17:53:58+00:00 · T-5411: khi evidence T-001 bị sửa tay thành task khác, loop next vẫn báo Sẵn sàng T-002 vì open_dependencies chỉ đọc ô [x] trong PLAN, không đọc evidence. Xử lý thế nào?

- Phương án: (1) Giữ nguyên: loop status vẫn báo verify cho T-001 và loop verify cùng Stop hook chặn ở cuối · (2) Bắt sau: yêu cầu evidence hợp lệ của task trước
- Chọn: Giữ nguyên: loop status vẫn báo verify cho T-001 và loop verify cùng Stop hook chặn ở cuối
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: việc chặn ở cuối (verify, Stop hook) giữ nguyên, T-002 chưa thể ticked mà không có Gate xanh của chính nó; phương án 2 đổi ngữ nghĩa phụ thuộc cho mọi vòng đang chạy và cần test ghim riêng. Ghi hàng 🟢 để xét ở lát harden.
- Đường lùi: Đổi open_dependencies đọc cả evidence hợp lệ của task trước và thêm test ghim

### D-831 · 2026-12-12T22:16:36+00:00 · T-5420: ở --json, đường lỗi thoát 2 nay in JSON ra stdout (trước rỗng); merge-check là chỗ nhạy vì guard đọc stdout bất kể mã thoát. In gì?

- Phương án: (1) In đúng dạng guard tự dựng khi hỏng (verdict lỗi, reasons merge-check không chạy được) cộng khối diagnostics · (2) Chỉ in JSON lỗi khi có cờ mới --diagnostics
- Chọn: In đúng dạng guard tự dựng khi hỏng (verdict lỗi, reasons merge-check không chạy được) cộng khối diagnostics
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: quyết định và lời báo của guard giữ nguyên, thêm khối diagnostics mà không đổi hợp đồng cũ; đúng yêu cầu mở rộng JSON hiện có thay vì thêm cờ mới.
- Đường lùi: Đổi sang cờ --diagnostics và bỏ in JSON ở đường lỗi

### D-832 · 2026-12-12T22:16:39+00:00 · T-5420: phạm vi 'checks' và 'policy' của PLAN hiểu là lệnh nào?

- Phương án: (1) checks = static-check (gói xt_checks), policy = merge-check; thêm --json cho xt.py checks ở task riêng nếu cần · (2) Thêm --json cho xt.py checks trong cùng task
- Chọn: checks = static-check (gói xt_checks), policy = merge-check; thêm --json cho xt.py checks ở task riêng nếu cần
- Lý do (tiêu chí chất lượng cuối): Nhỏ, đảo ngược được: chỉ mở rộng các lệnh đã có chế độ --json; thêm checks --json cần quy ước gom mã thoát 5 mục, là thiết kế riêng.
- Đường lùi: Mở task thêm checks --json

### D-833 · 2026-12-12T23:07:57+00:00 · T-5415 G4: tiến trình chết sau canary_shift nhưng trước khi canary_run ghi sổ làm lưu lượng rò (sổ chỉ có unknown, rollback đường thường không đưa canary về 0). Xử lý thế nào?

- Phương án: (1) Ghi nợ AUD-HAR 🟠 chấp nhận có hạn, chủ T-5257/T-5258 (phương án sửa: ghi ý định canary vào sổ trước khi shift) · (2) Sửa ngay xt_deploy.py trong task mô phỏng
- Chọn: Ghi nợ AUD-HAR 🟠 chấp nhận có hạn, chủ T-5257/T-5258 (phương án sửa: ghi ý định canary vào sổ trước khi shift)
- Lý do (tiêu chí chất lượng cuối): Đúng và giữ đường lùi: task chỉ mô phỏng, sửa mã deploy cần thiết kế ghi ý định trước (đổi hợp đồng sổ) nên thuộc task riêng; test kịch bản crash_after_shift_leaks ghim lỗ hổng và đỏ khi vá.
- Đường lùi: Bỏ hàng AUD và mở task sửa xt_deploy.py

### D-834 · 2026-12-12T23:08:05+00:00 · T-5415 G3/G5/G1/G2: không control nhóm đối chứng, rollback không idempotent, halt còn stub, chưa có trọn vòng canary. Xử lý?

- Phương án: (1) Ghi 🟢 mở: G5 chấp nhận để sau T-5258, G3 ghi SPEC §10 sau pilot; G1/G2 giữ chủ T-5257/T-5258 (GapTest đỏ khi tick) · (2) Mở rộng giao ước ngay (operation ID, control) trong task này
- Chọn: Ghi 🟢 mở: G5 chấp nhận để sau T-5258, G3 ghi SPEC §10 sau pilot; G1/G2 giữ chủ T-5257/T-5258 (GapTest đỏ khi tick)
- Lý do (tiêu chí chất lượng cuối): Nhỏ, đảo ngược được: đổi giao ước canary ảnh hưởng dự án đích và SPEC-l4-canary, thuộc task riêng; GapTest bảo đảm khoảng trống không bị quên.
- Đường lùi: Mở task mở rộng giao ước canary

### D-835 · 2026-12-12T23:52:29+00:00 · T-5417: G1 (khi không đọc được actions/runs), G4 (không required), G6a (ruleset không strict) vẫn hở sau khi chặn G3a. Chặn thêm ngay hay ghi khoảng trống có chủ?

- Phương án: (1) Ghi khoảng trống có chủ (AUD-HAR-617/618 giữ chấp nhận có hạn D-663, 620 mở), test tripwire test_gap_cases_still_open buộc chuyển sang enforced khi sửa; G3a chặn ngay · (2) Chặn G1 bản đỏ thắng, G4 trả human, G6a chặn ở pr next ngay trong task này
- Chọn: Ghi khoảng trống có chủ (AUD-HAR-617/618 giữ chấp nhận có hạn D-663, 620 mở), test tripwire test_gap_cases_still_open buộc chuyển sang enforced khi sửa; G3a chặn ngay
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn nhưng giữ đường lùi: mỗi cách chặn đổi hành vi dự án đích hoặc trái ADR-0034 (G6a), sửa xt.py và test_merge ngoài phạm vi, và G1 làm chặn oan kiểu #58 khi token thiếu quyền actions:read; repo khung có 5 check bắt buộc và strict nên chưa dính. T-5423 quyết lại khi nối vào cổng.
- Đường lùi: Mở task chặn G1/G4/G6a có ADR (G6a) và cắt bản cho dự án đích

### D-836 · 2026-12-13T00:19:17+00:00 · T-5421: requirement_map.py import xt.py (static) để dùng xt.load_docs nên phạm B-ENTRY, test_architecture_graph đỏ 6 ca; tệp architecture-baseline.json ngoài files: của task. Xử lý?

- Phương án: (1) Thêm ngoại lệ B-ENTRY cho requirement_map.py vào boundary_exceptions (giống baseline, cost_baseline, paired_bench, tier_report), chủ PLAN-guard-split, và bổ sung tệp vào files: của PLAN · (2) Import động bằng importlib để né luật
- Chọn: Thêm ngoại lệ B-ENTRY cho requirement_map.py vào boundary_exceptions (giống baseline, cost_baseline, paired_bench, tier_report), chủ PLAN-guard-split, và bổ sung tệp vào files: của PLAN
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: né luật bằng import động là lách cổng; ngoại lệ có chủ và điều kiện gỡ đúng mẫu các mô-đun cùng loại, đảo ngược được.
- Đường lùi: Gỡ dòng ngoại lệ và tách load_docs khỏi xt.py trong PLAN-guard-split

### D-837 · 2026-12-13T00:19:20+00:00 · T-5421: chứng cứ review (ba ca LOOP-STOP-022, LOOP-CI-001, LOOP-CTX-006) nằm ở đâu và ai ghi?

- Phương án: (1) Người ký thêm bản ghi source: review vào tệp chứng cứ lúc ký (đã có test); các ca review hiện trỏ tạm docs/ops/AUDIT-STATUS.md · (2) Nối với signoff-package/GO-NO-GO.md để sinh bản ghi review tự động
- Chọn: Người ký thêm bản ghi source: review vào tệp chứng cứ lúc ký (đã có test); các ca review hiện trỏ tạm docs/ops/AUDIT-STATUS.md
- Lý do (tiêu chí chất lượng cuối): Nhỏ, đảo ngược được: không đổi gói ký; bản đồ phân biệt review với kiểm máy nên không giả máy bằng review. T-5423 quyết nối vào cổng khi đã có chứng cứ review thật.
- Đường lùi: Chuyển sang sinh bản ghi từ signoff-package ở T-5423

### D-838 · 2026-12-13T00:49:02+00:00 · T-5418: Gate pilot sandbox exit 0 khi thiếu backend (not-run, chưa kiểm chứng). Giữ vậy hay bắt CI chạy --require-backend (exit 3)?

- Phương án: (1) Giữ: Gate exit 0 và in 'chưa kiểm chứng' khi thiếu bwrap; --require-backend có sẵn cho ai muốn ép · (2) Ép CI chạy --require-backend, cài bubblewrap và nới hạn chế userns apparmor trên runner
- Chọn: Giữ: Gate exit 0 và in 'chưa kiểm chứng' khi thiếu bwrap; --require-backend có sẵn cho ai muốn ép
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: không báo xanh giả (not-run ghi rõ chưa kiểm chứng); runner CI Ubuntu 24.04 chưa xác minh dựng được namespace nên ép sẽ làm CI đỏ vì môi trường. Cùng mẫu T-5412 (TLC). T-5427 quyết lại khi nghiệm thu DE-I13.
- Đường lùi: Bật --require-backend ở CI sau khi xác minh runner

### D-839 · 2026-12-13T00:49:05+00:00 · T-5418: chọn backend cách ly cho dự án đích (bwrap trực tiếp, sandbox Bash của Claude Code D-753, hay devcontainer)?

- Phương án: (1) Chưa chọn: pilot chứng minh bwrap dựng được và tách actor giữ credential; chọn backend thuộc SC-09/PC-08 của hai SPEC, ghi khoảng trống trả về · (2) Chọn bwrap làm backend chuẩn ngay
- Chọn: Chưa chọn: pilot chứng minh bwrap dựng được và tách actor giữ credential; chọn backend thuộc SC-09/PC-08 của hai SPEC, ghi khoảng trống trả về
- Lý do (tiêu chí chất lượng cuối): Đảo ngược được: sandbox Claude Code (D-753) chưa bật và không bị pilot chạm (D-754 cấm ghi ~/.claude); chọn backend cho dự án đích cần SPEC và kiểm 'dựng được namespace' trên nhiều môi trường, chưa có bằng chứng.
- Đường lùi: Mở task chọn backend kèm ADR

### D-840 · 2026-12-13T01:10:38+00:00 · T-5424: ở XT_GUARD_POLICY=strict hook Claude hỏi người, còn adapter luôn dùng chính sách mặc định nên Codex/OpenCode cho qua. Xử lý?

- Phương án: (1) Giữ nguyên như ADR-0082 ghi ask không hỗ trợ; ghi AUD 🟠 chấp nhận có hạn, sửa ở lát riêng (khi strict adapter đổi ask thành deny) · (2) Sửa ngay xt_adapter.decide trong task này
- Chọn: Giữ nguyên như ADR-0082 ghi ask không hỗ trợ; ghi AUD 🟠 chấp nhận có hạn, sửa ở lát riêng (khi strict adapter đổi ask thành deny)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn nhưng nhỏ, đảo ngược được: đổi ask thành deny ở mọi host đổi hành vi dự án đích (cần cắt bản, CHANGELOG mục dự án đích, cập nhật probe fixture) và đã trải 3 vòng review cho bản sửa ~/$HOME; tách lát để không phình PR chạm guard. Chặt hơn là hướng đã chọn.
- Đường lùi: Bỏ hàng AUD và giữ ask không hỗ trợ

### D-841 · 2026-12-13T01:10:42+00:00 · T-5424: ô mcp.merge x opencode2 chưa xác minh tên tool MCP; các nợ ngoài diff (OpenCode cd, symlink giữa đường, tiền tố local: khi bật cờ machines) và ba 🟢 của review lần 3. Xử lý?

- Phương án: (1) Giữ mcp.merge x opencode2 là not-run; ghi sổ các nợ: local:/cd/symlink 🟠 chấp nhận có hạn, ba 🟢 và đo độ trễ patch lớn 🟢 mở; không mở task research ngay · (2) Mở task research đọc mã nguồn OpenCode 2.x và sửa local:/cd ngay
- Chọn: Giữ mcp.merge x opencode2 là not-run; ghi sổ các nợ: local:/cd/symlink 🟠 chấp nhận có hạn, ba 🟢 và đo độ trễ patch lớn 🟢 mở; không mở task research ngay
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: không tuyên bố parity khi chưa có nguồn; cờ machines mặc định tắt ở bản phát hành và guard + CI vẫn chặn ghi tay .autopilot ở Claude; sửa local:/cd cần plugin theo dõi cd hoặc dạng xét thêm, là lát riêng có test host thật. Ba 🟢 là chữ trong tài liệu/test, ghi nợ.
- Đường lùi: Mở task research OpenCode 2.x

### D-842 · 2026-12-13T01:59:56+00:00 · T-5422: executor đặt mô-đun ở scripts/xt_eng/ (không phải xt_checks/ như files: của PLAN) và sửa README.md (ngoài files:) để test_readme_lists_every_subcommand qua. Chấp nhận?

- Phương án: (1) Chấp nhận: xt_eng là gói chỉ-repo-khung nằm trong typecheck, không import xt.py (tránh B-ENTRY), xt_checks được cài vào dự án đích; sửa files: của PLAN cho khớp (thêm xt_eng/feedback_enforcement.py và README.md) · (2) Chuyển mô-đun sang xt_checks theo nguyên văn files:
- Chọn: Chấp nhận: xt_eng là gói chỉ-repo-khung nằm trong typecheck, không import xt.py (tránh B-ENTRY), xt_checks được cài vào dự án đích; sửa files: của PLAN cho khớp (thêm xt_eng/feedback_enforcement.py và README.md)
- Lý do (tiêu chí chất lượng cuối): Đúng và đơn giản: lệnh feedback enforce chỉ có nghĩa ở repo khung (cần sổ audit), đặt trong gói cài vào dự án đích sẽ phát hành mã vô dụng; README bắt buộc liệt kê mọi lệnh con.
- Đường lùi: Chuyển mô-đun sang xt_checks và cập nhật install/pack

### D-843 · 2026-12-13T01:59:59+00:00 · T-5422: cơ chế gỡ sửa (revert) chỉ là một phép thay văn bản, ENF-004 (đổi thứ tự) chỉ chứng minh bắt được việc thiếu đối chiếu, ENF-003 có hai lớp bảo vệ dư. Chấp nhận mức bằng chứng này?

- Phương án: (1) Chấp nhận có ghi giới hạn: ENF-004/ENF-003 ghi rõ trong báo cáo và hàng AUD 🟢; mở rộng nhiều phép thay khi cần · (2) Bắt thêm phép thay cho thứ tự và lớp dư trong task này
- Chọn: Chấp nhận có ghi giới hạn: ENF-004/ENF-003 ghi rõ trong báo cáo và hàng AUD 🟢; mở rộng nhiều phép thay khi cần
- Lý do (tiêu chí chất lượng cuối): Nhỏ, đảo ngược được: bằng chứng hiện có (regression đỏ khi bỏ bản sửa, đối chứng xanh) đã trung thực với giới hạn nêu rõ; hỗ trợ nhiều phép thay là thiết kế JSON khác, làm khi mở rộng ngoài năm lỗi.
- Đường lùi: Mở rộng Gỡ sửa thành danh sách phép thay

### D-844 · 2026-12-13T02:33:34+00:00 · T-5425: không cắt văn bản nào (nhóm LOOP-HARNESS-027 máy chưa kiểm tương đương toàn phần, LOOP-STOP-031 phần b không bị chặn, không có số paired). Ghi quyết định xác nhận 'giữ'?

- Phương án: (1) Ghi D-NNN: giữ nguyên AGENTS.md và framework, kết luận ở AGENT-EVAL-SUMMARY.md, xét lại sau CE-07 khi bộ chạy paired có biến hướng dẫn · (2) Chỉ để báo cáo và CHANGELOG
- Chọn: Ghi D-NNN: giữ nguyên AGENTS.md và framework, kết luận ở AGENT-EVAL-SUMMARY.md, xét lại sau CE-07 khi bộ chạy paired có biến hướng dẫn
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: rút gọn khi chưa chứng minh máy kiểm tương đương và chưa có số đo bỏ mất phạm vi luật (P1); D-804 đã quyết không đổi mặc định khi chưa có số; ghi quyết định để task sau không lặp lại việc xét.
- Đường lùi: Xét lại nhóm hướng dẫn khi paired_bench có biến guidance và CE-07 được duyệt

### D-845 · 2026-12-13T02:33:36+00:00 · T-5425: có thêm biến 'guidance' vào bộ chạy paired (scripts/xt_eng/paired_bench.py) không? Việc này vượt D-811 (chỉ biến context) và nằm ngoài files: của task.

- Phương án: (1) Hoãn đến sau CE-07; paired_bench giữ biến context, test T-5425 đỏ khi bộ chạy có biến hướng dẫn để nhắc xét lại · (2) Mở task mới thêm biến guidance ngay
- Chọn: Hoãn đến sau CE-07; paired_bench giữ biến context, test T-5425 đỏ khi bộ chạy có biến hướng dẫn để nhắc xét lại
- Lý do (tiêu chí chất lượng cuối): Nhỏ, đảo ngược được: không có ngân sách chạy thật (D-802, D-811) nên biến mới chưa tạo ra số đo; thêm biến sau khi CE-07 được duyệt và có manifest.
- Đường lùi: Mở task thêm biến guidance vào paired_bench

### D-846 · 2026-12-13T03:16:40+00:00 · T-5423: thiết kế tầng critical — mô-đun gate_tiers.py ngoài files: của PLAN, tầng chỉ THÊM kiểm (không thay job bắt buộc), nằm trong needs của quality. Chấp nhận?

- Phương án: (1) Chấp nhận: scripts/xt_eng/gate_tiers.py không import xt (tránh B-ENTRY, xt.py chỉ còn ~115 dòng), tầng critical = kiểm thêm theo tệp đổi, chọn rỗng/thiếu kết quả/hết giờ đều đỏ, tệp không phân loại được và đổi cấu hình thì chạy mọi kiểm; gate-fast không đổi; sửa files: của PLAN · (2) Gói classifier vào xt.py
- Chọn: Chấp nhận: scripts/xt_eng/gate_tiers.py không import xt (tránh B-ENTRY, xt.py chỉ còn ~115 dòng), tầng critical = kiểm thêm theo tệp đổi, chọn rỗng/thiếu kết quả/hết giờ đều đỏ, tệp không phân loại được và đổi cấu hình thì chạy mọi kiểm; gate-fast không đổi; sửa files: của PLAN
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: classifier cần coverage 100% và mypy --strict, đặt trong xt.py vượt trần dòng; thiết kế chỉ thêm kiểm và rơi về chặt hơn nên không làm lỏng cổng; fan-in quality vẫn đòi mọi job con success.
- Đường lùi: Gỡ job critical khỏi needs của quality và khoá critical ở xt.yaml

### D-847 · 2026-12-13T03:16:48+00:00 · T-5423: D-813 (import_graph.py baseline xoá khoá boundary_*), D-814 (xt_history.py/xt_resource_baseline.py cài sang dự án đích hay dev-only nên typecheck_scope chưa nối), cách nối REQ-EVIDENCE --machine-only, job critical chưa có run CI thật. Xử lý?

- Phương án: (1) Ghi nợ: không nối typecheck_scope/import_graph/dead_code (lý do ở DETERMINISTIC-GATES §3); giữ --machine-only theo D-837; ranh giới đã chặn ở PR qua RepoBoundaryTest; run CI thật của job critical kiểm ở PR này · (2) Quyết D-813/D-814 và sửa import_graph trong task này
- Chọn: Ghi nợ: không nối typecheck_scope/import_graph/dead_code (lý do ở DETERMINISTIC-GATES §3); giữ --machine-only theo D-837; ranh giới đã chặn ở PR qua RepoBoundaryTest; run CI thật của job critical kiểm ở PR này
- Lý do (tiêu chí chất lượng cuối): Đúng và đảo ngược được: nối kiểm khi chưa quyết phạm vi cài đặt hoặc khi baseline còn xoá khoá sẽ cho tín hiệu sai; test ranh giới đã giữ ở tầng PR nên không mất bảo vệ; chi phí job critical xác nhận bằng CI thật.
- Đường lùi: Mở task sửa baseline và quyết phạm vi cài đặt rồi nối typecheck_scope

### D-848 · 2026-12-13T04:51:30+00:00 · T-5426: DE-I14 ghi 'xung đột với tệp chủ → báo và dừng' nhưng installer báo bằng .xtemplates-new rồi tiếp tục (exit 0); xt.yaml được nối khối chú thích; đích bận thoát mã 2. Xử lý?

- Phương án: (1) Giữ hành vi: hiểu 'dừng' là dừng ghi đè tệp chủ (đã kiểm owner-files-kept); không thêm cờ strict (đổi hợp đồng ADR-0097, nâng cấp tự động dựa exit 0); đích bận exit 2 chưa ghi gì; ngoại lệ nối chú thích ở xt.yaml được test cho phép đúng dạng; sửa chữ DE-I14/SPEC §5 ở T-5427 · (2) Thêm cờ --strict-conflicts và đưa khối chú thích sang xt.yaml.xtemplates-new
- Chọn: Giữ hành vi: hiểu 'dừng' là dừng ghi đè tệp chủ (đã kiểm owner-files-kept); không thêm cờ strict (đổi hợp đồng ADR-0097, nâng cấp tự động dựa exit 0); đích bận exit 2 chưa ghi gì; ngoại lệ nối chú thích ở xt.yaml được test cho phép đúng dạng; sửa chữ DE-I14/SPEC §5 ở T-5427
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn, giữ đường lùi: tệp chủ không bị ghi đè là điều cốt lõi và đã có test đỏ khi đảo; cờ mới đổi hợp đồng công khai cần ADR và cắt bản, tách lát riêng. Mã 2 nhất quán nhóm lỗi đích và đã ghi trong docstring.
- Đường lùi: Mở task thêm --strict-conflicts kèm ADR và đổi chỗ nối chú thích

### D-849 · 2026-12-13T05:57:37+00:00 · CE-07 (benchmark trả phí paired, bộ chạy paired_bench): mở khoá chạy thật với ngân sách nào, và khi nào?

- Phương án: (1) Mở khoá theo lời duyệt của chủ 2026-12-13 ('tới lượt thì cứ chạy đi, tôi duyệt 150$-200$'): trần 150 USD, tuyệt đối không vượt 200 USD, dùng manifest do paired_bench manifest sinh, chạy sau khi chương trình tất định đóng (T-5427, T-5428), dừng ngay khi chạm trần, báo số thật · (2) Giữ khoá chạy thật và trần 50 USD của D-811
- Chọn: Mở khoá theo lời duyệt của chủ 2026-12-13 ('tới lượt thì cứ chạy đi, tôi duyệt 150$-200$'): trần 150 USD, tuyệt đối không vượt 200 USD, dùng manifest do paired_bench manifest sinh, chạy sau khi chương trình tất định đóng (T-5427, T-5428), dừng ngay khi chạm trần, báo số thật
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: chi tiền thật chỉ khi chủ duyệt rõ ràng và có số tiền; trần thấp hơn mức chủ duyệt (150, không dùng hết 200) và dừng khi chạm trần giữ đường lùi; số paired thật là điều kiện để T-5511 quyết nâng biến mặc định (D-804) và xét lại T-5425 (D-845).
- Đường lùi: Đặt lại khoá chạy thật ở paired_bench (exit 3) và trần 50 USD của D-811

### D-850 · 2026-12-13T06:37:17+00:00 · T-5428: kiểm đường quyết định phát hành bằng fixture — chấp nhận kết quả của executor (chỉ thêm test, không sửa mã sản xuất) và đóng task?

- Phương án: (1) Chấp nhận: 177 test xanh, ca âm cho pending/rejected/sai subject/VERSION/GO-NO-GO đổi, chạy thật bước approval của release-tag.yml trên repo fixture, 9/9 mutant tay bị giết; không có lỗi thật ở approved_for_tag · (2) Đòi thêm mutant trên chính tệp workflow trước khi đóng
- Chọn: Chấp nhận: 177 test xanh, ca âm cho pending/rejected/sai subject/VERSION/GO-NO-GO đổi, chạy thật bước approval của release-tag.yml trên repo fixture, 9/9 mutant tay bị giết; không có lỗi thật ở approved_for_tag
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: mọi trạng thái trong PLAN đều có ca âm chạy bằng máy và mutant bị giết; sửa workflow nằm ngoài files của task và thuộc vùng cổng merge cần ADR; khoảng hở ghi thành nợ AUD-HAR-1036 để cổng ký harden xét.
- Đường lùi: Hoàn nguyên commit test; T-5428 mở lại

### D-851 · 2026-12-13T11:35:06+00:00 · T-5515: móc xt.py context --retrieve làm sao khi mọi commit chạm xt.py vượt hạn 1200 giây của hook cổng commit trên máy 4 CPU?

- Phương án: (1) Tách móc xt.py sang T-5523 chờ máy nhiều nhân, hạ cánh phần thư viện pack.py trước · (2) Thử commit lần nữa cho tới khi lọt hạn · (3) Nới hạn hook hoặc bỏ qua cổng commit
- Chọn: Tách móc xt.py sang T-5523 chờ máy nhiều nhân, hạ cánh phần thư viện pack.py trước
- Lý do (tiêu chí chất lượng cuối): Bằng chứng: hai lần commit chạm xt.py đều quá hạn 1200 giây (mỗi lần ~20 phút), gate-fast độc lập 1070 giây và 3747 giây CPU vì xt.py làm cổng chọn gần như mọi test; phương án 2 lặp lại kết quả đã thấy, phương án 3 là tắt/bỏ qua hook (bị chặn, AGENTS.md §3). Phương án 1 giữ đường lùi (đúng, an toàn): phần thư viện có test và coverage 100%, T-5516 dùng thẳng retrieval_for; móc là 15 dòng đã có patch và test viết sẵn.
- Đường lùi: Gộp lại T-5523 vào T-5515 khi có máy đủ nhân; bỏ xt_context không ảnh hưởng gì vì cờ mặc định tắt

### D-852 · 2026-12-13T12:08:45+00:00 · T-5516: kết luận P0 ngoại tuyến (B1/B2 so A0/A1 ở 8k, tập eval) — tiếp P1 hay dừng?

- Phương án: (1) Tiếp P1 có điểm dừng cứng: làm T-5517 (đồ thị import một bước) trước; nếu recall-any ở 8k/eval không tăng ≥ 0,15 so với B2 hiện tại (0,25) thì dừng P1/P2, giữ Explore, đóng T-5518/5520/5521/5522 · (2) Dừng ngay: B không vượt baseline ở recall-any (0,25 so 0,25), chỉ hơn ở recall-full · (3) Mở pilot trả phí ngay bằng cấu hình P0
- Chọn: Tiếp P1 có điểm dừng cứng: làm T-5517 (đồ thị import một bước) trước; nếu recall-any ở 8k/eval không tăng ≥ 0,15 so với B2 hiện tại (0,25) thì dừng P1/P2, giữ Explore, đóng T-5518/5520/5521/5522
- Lý do (tiêu chí chất lượng cuối): Số đo thật: recall-any B2 0,25 = A0 0,25, full 0,22 so 0 và nguồn khớp 100 % — chưa đạt mốc 0,90/0,80 nên không mở pilot (tiêu chí 1: đúng, an toàn); dừng ngay bỏ phí hướng đồ thị chưa thử, nhưng cho P1 chạy vô hạn thì tốn; điểm dừng cứng giữ đường lùi (tiêu chí 2). Pack ở 8k hầu hết partial và lớp ci gần 0 là chỗ T-5517 nhắm tới.
- Đường lùi: Bỏ xt_context khỏi vòng đo: cờ --retrieve chưa nối, không đổi hành vi nào khác; đóng T-5517…T-5522 bằng loop defer

### D-853 · 2026-12-13T13:18:38+00:00 · T-5517: đồ thị một bước không nâng recall (G-co-3 chọn theo tune: eval 0,22 so B2 0,25) — dừng P1/P2 như điểm dừng D-852 hay thử thêm?

- Phương án: (1) Dừng P1/P2 theo D-852: defer T-5518, T-5519, T-5520, T-5521, T-5522, T-5523; giữ Explore, không mở pilot trả phí; giữ mã xt_context và báo cáo làm bằng chứng · (2) Thử thêm tín hiệu (call graph, đồng thay đổi có trọng số, thay BM25) cho tới khi có lợi · (3) Mở pilot trả phí với cấu hình B2 hiện có
- Chọn: Dừng P1/P2 theo D-852: defer T-5518, T-5519, T-5520, T-5521, T-5522, T-5523; giữ Explore, không mở pilot trả phí; giữ mã xt_context và báo cáo làm bằng chứng
- Lý do (tiêu chí chất lượng cuối): Số đo: lợi −0,04 (cần ≥ +0,15); import một bước không thêm tệp nhãn nào (trần tệp 54 → 54), đồng thay đổi có trần 78/79 nhưng recall block không tăng vì nút thắt là chọn block trong tệp (tệp đã có 54/79, block chỉ 20/79). Điểm dừng đã tự đặt trước ở D-852 (tiêu chí 1: đúng và an toàn; không đổi tiêu chí sau khi thấy số). Thử thêm là chạy theo số đo tune đã thấy lệch khỏi eval (quá khớp), pilot trả phí chưa đạt mốc 0,90/0,80 và chưa có phê duyệt riêng. Mở lại chỉ khi có ranker cấp block do chủ duyệt (T-5520) hoặc bộ dữ liệu mới.
- Đường lùi: Bỏ defer: mở lại từng task từ PLAN; mã graph.py, search scope và pack expand tắt mặc định nên không ảnh hưởng gì khác

### D-854 · 2026-12-13T16:23:35+00:00 · Duyệt PLAN-harden-2026-12-13: trả nợ audit delta cổng ký (2 🔴 guard, 3 🟠, các 🟢) trước khi ký?

- Phương án: (1) Sửa gộp 6 task (guard riêng, rà độc lập ở head), rồi verify --all và ký · (2) Chấp nhận có hạn hai 🔴 guard và ký ngay
- Chọn: Sửa gộp 6 task (guard riêng, rà độc lập ở head), rồi verify --all và ký
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn: guard được cài sang mọi dự án đích và hai 🔴 lách được luật deny; chấp nhận có hạn trái luật không ký khi còn 🔴 mở
- Đường lùi: Đổi task thành [~] kèm lý do và chuyển hàng sổ sang chấp nhận có hạn

### D-855 · 2026-12-14T02:01:32+00:00 · Sau khi pack.declared nhận glob (T-5605), số đo XCE-OFFLINE lệch mẫu số precision byte của B2/G-* (XCE-F08 khai tests/test_guard_*.py): dựng lại báo cáo hay giữ bản cũ và ghi chú?

- Phương án: (1) A: chạy lại report --write để XCE-OFFLINE.md và offline.json khớp mã mới (chạy ~15 phút), kèm ghi chú đổi mẫu số · (2) B: giữ bản cũ, chỉ ghi chú ở CHANGELOG và sổ
- Chọn: A: chạy lại report --write để XCE-OFFLINE.md và offline.json khớp mã mới (chạy ~15 phút), kèm ghi chú đổi mẫu số
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 đúng và an toàn: số công bố phải tái lập được từ mã hiện tại; chênh chỉ ở mẫu số precision byte, tử số recall/full và quyết định dừng P1/P2 (D-852/D-853) không đổi; B để số liệu lệch mã mà check không phát hiện
- Đường lùi: git revert commit dựng lại báo cáo, trả hai tệp về bản cũ

### D-856 · 2026-12-14T08:14:08+00:00 · AUD-SEC-1007 (gán có điều kiện): dạng lành 'if c; then x=1; else x=2; fi; echo $x' giống hệt lỗ thật 'if true; then d=.claude; else d=build; fi; rm -rf $d'. Chặn cả hai, sửa một phần, hay tách task?

- Phương án: (1) A: sửa ca local x (gỡ chặn oan), chấp nhận chặn oan ca 'x=1; { x=2; }' và ca if/else có gán hai nhánh, ghi ADR-0166 và CHANGELOG như chặn oan có chủ đích; sửa trọn AUD-SEC-1007 · (2) B: chỉ coi gán trong if/case là 'có thể' khi biến có giá trị chắc ở trước khối: lọt 'if c; then d=.claude; else d=build; fi; rm -rf $d', sửa một phần · (3) C: tách 1006 ngay, để 1007 thành task riêng và ghi sổ 🔴 mở
- Chọn: A: sửa ca local x (gỡ chặn oan), chấp nhận chặn oan ca 'x=1; { x=2; }' và ca if/else có gán hai nhánh, ghi ADR-0166 và CHANGELOG như chặn oan có chủ đích; sửa trọn AUD-SEC-1007
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn): hai ca bị chặn oan đều có cách viết lại (gán chắc một lần, tên biến khác cho mỗi nhánh), còn B và C để lại một lỗ 🔴 thật ở lớp hàng rào guard; phân biệt lành với lỗ phải đoán cú pháp nhánh if, đã cho thấy ở #1227 là vô tận; cho nhóm lành bị chặn oan có chủ đích ghi trong ADR
- Đường lùi: git revert commit T-5609: trả luật gán có điều kiện về bản T-5608; hai ca lành qua lại, lỗ 1007 mở lại

### D-857 · 2026-12-14T14:42:08+00:00 · Lát guard T-5607…T-5614 (AUD-SEC-1003…1019): sau 5 vòng rà độc lập còn tiếp tục vá hay đưa lên main và chấp nhận rủi ro dư của bộ chặn dựa trên danh sách

- Phương án: (1) Vá tiếp tới khi một lượt rà không còn 🔴 (không có điểm dừng, mỗi vòng ra lớp mới) · (2) Đưa lát lên main (nới 0, 17 hàng AUD-SEC-1003…1019 đã sửa, mọi PoC đã biết bị chặn theo kiểm của người sửa; commit T-5614 chưa có lượt rà thứ sáu), ghi rủi ro dư thành hàng sổ chấp nhận có hạn 2027-01-21, bỏ bộ chặn dựa trên danh sách làm biên bảo mật (sandbox Bash opt-in D-331/D-332 là lớp thật)
- Chọn: Đưa lát lên main (nới 0, 17 hàng AUD-SEC-1003…1019 đã sửa, mọi PoC đã biết bị chặn theo kiểm của người sửa; commit T-5614 chưa có lượt rà thứ sáu), ghi rủi ro dư thành hàng sổ chấp nhận có hạn 2027-01-21, bỏ bộ chặn dựa trên danh sách làm biên bảo mật (sandbox Bash opt-in D-331/D-332 là lớp thật)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 đúng và an toàn: lát chỉ siết (nới 0 trên 49.834 + 7.318 chuỗi, hai chính sách, so base 370e98ca) nên đưa lên không tệ hơn base; mỗi vòng rà ra lớp lỗi mới ở cùng một khái niệm (gán chắc) và 5 vòng đã đổi thiết kế sang danh sách đóng (D-611); guard là heuristic theo ADR-0018, không phải biên bảo mật; giữ trần chặn oan ghi ADR-0166
- Đường lùi: Mở PR đảo lát hoặc nối T-5615 tiếp tục vá; hàng AUD-SEC-1020 chuyển mở

### D-858 · 2026-12-15T00:44:35+00:00 · Cắt bản nào cho cổng ký pha harden này (59 commit kể từ v3.40.0, #1183…#1244): số phiên bản và có cắt ngay không?

- Phương án: (1) 3.41.0 (minor: thêm LOOP-STOP-032 SHOULD đổi việc dự án đích phải làm, guard siết tới ADR-0166, công cụ tất định và Context Engine sửa), theo bốn PR như 3.40.0: cắt bản kèm GO-NO-GO, dời mốc và điền subject, agent ký (release_signoff: agent, ADR-0074), ghi PROGRESS · (2) 3.40.1 (patch: chỉ sửa lỗi) · (3) Chưa cắt bản, chỉ đóng cổng ký trong sổ
- Chọn: 3.41.0 (minor: thêm LOOP-STOP-032 SHOULD đổi việc dự án đích phải làm, guard siết tới ADR-0166, công cụ tất định và Context Engine sửa), theo bốn PR như 3.40.0: cắt bản kèm GO-NO-GO, dời mốc và điền subject, agent ký (release_signoff: agent, ADR-0074), ghi PROGRESS
- Lý do (tiêu chí chất lượng cuối): Cổng ký /complete kết thúc ở GO-NO-GO của một bản; GO-NO-GO 3.40.0 đã ký nên không còn gì để ký nếu không có VERSION mới. LOOP-STOP-032 đổi việc dự án đích phải làm (AGENTS.md mẫu), nên theo conventions.md là minor, và dự án đích chỉ nhận qua bản cắt (CHANGELOG đã ghi). Trạng thái máy: loop verify --all xanh 10 Gate ở 79019e29, mọi lát guard T-5609…T-5617 có bằng chứng riêng, release-check GO không FAIL, audit check --strict đạt, ba lô audit delta độc lập (reviewer-alt xhigh) đã sửa 3 🟠 ở #1243/#1244, mọi PR CI xanh. xt.yaml khai release_signoff: agent nên agent ký bằng release-sign sau khi PR GO-NO-GO merge. Rủi ro còn lại ghi trong GO-NO-GO: guard là lớp heuristic (AUD-SEC-1020 chấp nhận có hạn 2027-01-21, D-857).
- Đường lùi: Không ký: bản 3.40.0 vẫn là bản phát hành gần nhất; nếu đã gắn thẻ thì phát hành bản vá sau, không xoá thẻ.

### D-859 · 2026-12-15T05:33:35+00:00 · Từ kiểm kê 18 ghi chú bộ nhớ và nghiên cứu 2026-11-25…12-14 chưa áp dụng, mục nào biến thành luật/lệnh cho khung và dự án đích, mục nào hoãn?

- Phương án: (1) Làm ba lát nhỏ không đụng guard.py: (S1) lệnh quét ký tự bidi/vô hình trên mọi tệp git theo dõi (XT-H-167) kèm bước CI mẫu cho dự án đích; (S2) bản sao cây của test không chép .claude/worktrees (nguyên nhân gốc ENOSPC cổng commit); (S3) luật văn xuôi SHOULD: vector SSRF viết không chuẩn (XT-H-164, SEC-WEB-008), cổng mới ra mắt chế độ báo cáo trước (XT-H-166), WF-GIT-021 đồng bộ main và kiểm commit sau cổng đỏ, luật không dùng pgrep -f chờ, bước blueprint-status --run ở skill gate, đồng bộ mẫu AGENTS.md dự án đích · (2) Làm thêm máy hoá guard cho pgrep -f, T-5275 blockWritesOutsideWorkingDirectories, self-test cách ly XT-H-165, LOOP-HARNESS-031 · (3) Chỉ ghi nhận, không làm gì
- Chọn: Làm ba lát nhỏ không đụng guard.py: (S1) lệnh quét ký tự bidi/vô hình trên mọi tệp git theo dõi (XT-H-167) kèm bước CI mẫu cho dự án đích; (S2) bản sao cây của test không chép .claude/worktrees (nguyên nhân gốc ENOSPC cổng commit); (S3) luật văn xuôi SHOULD: vector SSRF viết không chuẩn (XT-H-164, SEC-WEB-008), cổng mới ra mắt chế độ báo cáo trước (XT-H-166), WF-GIT-021 đồng bộ main và kiểm commit sau cổng đỏ, luật không dùng pgrep -f chờ, bước blueprint-status --run ở skill gate, đồng bộ mẫu AGENTS.md dự án đích
- Lý do (tiêu chí chất lượng cuối): Tiêu chí (1) đúng và an toàn, (2) đường lùi, (3) bền đơn giản test được: ba lát đầu có phép kiểm máy hoặc là văn xuôi SHOULD không đổi mức MUST nên không chặn oan, dự án đích nhận qua template/CLI. Guard.py đang ở trần dòng và mọi PR chạm guard cần ADR nâng trần cùng rà độc lập (D-782): pgrep -f chỉ ghi luật SHOULD, máy hoá để sau. T-5275 cần thử trên máy thật (worktree, scratchpad ngoài thư mục dự án có thể gãy phiên) và installer chưa gộp khoá này: hoãn. XT-H-165 cần lệnh mới khoảng 100 dòng, giá trị vừa: hoãn. LOOP-HARNESS-031 máy hoá giá trị vừa: hoãn. Ghi chú bộ nhớ lỗi thời được dọn riêng ở bộ nhớ, không vào repo.
- Đường lùi: Mỗi lát một PR riêng, revert độc lập; không đổi mức MUST nào; bỏ lệnh quét thì chỉ mất một bước CI mẫu.

### D-860 · 2026-12-15T07:23:02+00:00 · 20 hàng chấp nhận hết hạn 2026-12-15 trong sổ audit: xử lý thế nào trước khi cắt 3.42.0?

- Phương án: (1) Gia hạn cả 20 hàng đến 2027-01-21 · (2) Sửa 11 hàng rẻ không chạm guard.py (tài liệu, cấu hình, nguồn pr_rethink_cap), gia hạn 9 hàng cần guard.py hoặc ADR đến 2027-01-21 · (3) Sửa cả guard.py trong đợt này
- Chọn: Sửa 11 hàng rẻ không chạm guard.py (tài liệu, cấu hình, nguồn pr_rethink_cap), gia hạn 9 hàng cần guard.py hoặc ADR đến 2027-01-21
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: hàng sửa rẻ đóng thật thay vì kéo nợ; guard.py ở đúng trần dòng nên mọi sửa guard cần ADR nâng trần và rà độc lập, gom một lô cùng AUD-SEC-1020/AUD-HAR-1051 (D-857, hạn 2027-01-21) an toàn hơn vá lẻ từng ca. Hạn mới trùng hạn guard đã chấp nhận, vẫn có chủ và quyết định.
- Đường lùi: Hàng đã gia hạn: đặt lại hạn sớm hơn trong sổ; hàng đã sửa: revert PR sửa.

### D-861 · 2026-12-15T11:04:12+00:00 · Cắt bản 3.42.0 ngay sau 3.41.0?

- Phương án: (1) Cắt 3.42.0 (minor): lệnh static-check invisible-chars, luật SHOULD mới, sửa sổ hết hạn 2026-12-15 · (2) Chờ gom thêm thay đổi rồi mới cắt
- Chọn: Cắt 3.42.0 (minor): lệnh static-check invisible-chars, luật SHOULD mới, sửa sổ hết hạn 2026-12-15
- Lý do (tiêu chí chất lượng cuối): Dự án đích chỉ nhận lệnh quét ký tự bidi/vô hình và các luật SHOULD khi có bản mới; hạn chấp nhận của 20 hàng sổ đã xử lý nên không còn lý do chờ; hai lượt rà độc lập (0 🔴, mọi 🟠 đã sửa, kể cả lỗ tiền tố BOM UTF-16 ở #1256) đã xong trước khi cắt. Đúng và an toàn thắng tốc độ: không chờ thêm vì không có thay đổi mở.
- Đường lùi: Không đánh thẻ: xoá PR ký chưa merge; đã gắn thẻ thì phát hành bản vá 3.42.1, không xoá thẻ.

### D-862 · 2026-12-15T13:22:43+00:00 · 24 hàng chấp nhận hết hạn 2026-12-31 trong sổ audit: xử lý thế nào?

- Phương án: (1) Gia hạn cả 24 hàng đến 2027-01-21 · (2) Sửa 15 hàng không chạm guard.py/ADR (công cụ static-check, verify-render, nghiệm thu, xt.py/merge/deploy/worker), đóng 2 hàng nhờ đã cắt bản, gia hạn 7 hàng cần guard.py/ADR/claude thật đến 2027-01-21 · (3) Sửa tất cả kể cả guard.py
- Chọn: Sửa 15 hàng không chạm guard.py/ADR (công cụ static-check, verify-render, nghiệm thu, xt.py/merge/deploy/worker), đóng 2 hàng nhờ đã cắt bản, gia hạn 7 hàng cần guard.py/ADR/claude thật đến 2027-01-21
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: hàng sửa được thì đóng thật thay vì kéo nợ (nhất quán D-860); guard.py ở trần dòng nên sửa gộp một lô sau ADR nâng trần và rà độc lập (D-857); hàng cần claude thật hoặc ADR không thể đóng bằng test cục bộ. Hạn mới trùng hạn guard 2027-01-21.
- Đường lùi: Hàng đã gia hạn: đặt lại hạn sớm hơn trong sổ; hàng đã sửa: revert PR sửa.

### D-863 · 2026-12-15T15:56:57+00:00 · Cắt bản 3.43.0 ngay sau 3.42.0?

- Phương án: (1) Cắt 3.43.0 (minor): hàng merge chỉ miễn kẹt khi cập nhật dẫn tới merge, trần reviewer theo danh sách vùng đóng, static-check chặn liên kết, sửa 13 hàng sổ hết hạn 2026-12-31 · (2) Chờ gom thêm lô guard.py rồi mới cắt
- Chọn: Cắt 3.43.0 (minor): hàng merge chỉ miễn kẹt khi cập nhật dẫn tới merge, trần reviewer theo danh sách vùng đóng, static-check chặn liên kết, sửa 13 hàng sổ hết hạn 2026-12-31
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: bản sửa đổi hành vi cổng merge và static-check ở dự án đích (liên kết tượng trưng nay exit 2), nên dự án đích cần bản mới có ghi chú; hạn chấp nhận 12-31 đã xử lý; delta được rà độc lập trước khi cắt. Không chờ lô guard.py vì cần ADR nâng trần và rà riêng, đã gia hạn có chủ đến 2027-01-21.
- Đường lùi: Không đánh thẻ: xoá PR ký chưa merge; đã gắn thẻ thì phát hành bản vá 3.43.1, không xoá thẻ.

### D-864 · 2026-12-17T06:56:28+00:00 · Sau #1272 (ghim vite 8.3.8, vá GHSA-p4f5-76q4-ffq7) làm hết hiệu lực chữ ký GO-NO-GO 3.43.0: xử lý review_debt và ký lại thế nào?

- Phương án: (1) Dời mốc quét audit lên 9f67ad17 sau rà độc lập delta (reviewer-alt, 0 🔴 0 🟠 2 🟢 ghi sổ), rồi verify, release-check, ký lại · (2) Tự xác nhận diff hai tệp rồi dời mốc, không rà độc lập · (3) Hoãn cắt bản 3.43.0 cho tới lần cắt kế
- Chọn: Dời mốc quét audit lên 9f67ad17 sau rà độc lập delta (reviewer-alt, 0 🔴 0 🟠 2 🟢 ghi sổ), rồi verify, release-check, ký lại
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): diff chạm lockfile thuộc merge_risk_paths nên cần mắt thứ hai; rà độc lập đã tái sinh lockfile giống từng byte, audit sạch, integrity khớp registry. Hoãn bỏ một bản vá bảo mật critical đã sẵn sàng. Hai 🟢 ghi sổ có chủ và hạn 2027-01-21 (AUD-DEP-042, AUD-DEP-043).
- Đường lùi: Gỡ override và về lockfile cũ bằng PR đảo #1272; huỷ thẻ v3.43.0 chưa gắn nếu PR ký chưa merge

### D-865 · 2026-12-17T05:53:47+00:00 · Design-First: task dựng prototype bị chính cổng duyệt thiết kế giữ (ADR-0106 giữ mọi task `ui: yes`) thì lấy gì để trình?

> Đính chính số: bốn mục D-865…D-868 lúc ghi mang số D-864…D-867 (ba commit đầu của phần hoàn thiện PR #1270 còn dùng số cũ trong thông điệp). Dời lên một số ngày 2026-12-17 vì PR #1273 đã dùng D-864 cho việc dời mốc quét audit 3.43.0.

- Phương án: (1) Thêm thẻ `(design: prototype)`: task dựng bản đem trình không bị giữ kể cả khi kèm `ui: yes`; mọi giá trị `design:` khác `no` vẫn giữ · (2) Bỏ thẻ `ui: yes` khỏi task prototype và dựa vào quy ước viết PLAN · (3) Cho mọi task `ui: yes` chạy khi sổ chưa có bản trình nào
- Chọn: Thêm thẻ `(design: prototype)`: task dựng bản đem trình không bị giữ kể cả khi kèm `ui: yes`; mọi giá trị `design:` khác `no` vẫn giữ
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: phương án 3 mở mọi task giao diện trước lần trình đầu, trái ADR-0106; phương án 2 không có máy kiểm, PLAN ghi `ui: yes` theo thói quen là kẹt vòng (không trình được vì prototype bị giữ, không duyệt được vì chưa trình). Phương án 1 là ngoại lệ hẹp, khai tường minh, hiểu chặt (khai lẫn giá trị vẫn giữ) và có test luồng đầu-cuối trong tests/test_design_gate.py. ADR-0168.
- Đường lùi: Gỡ nhánh is_prototype trong scripts/xt_design.py; PLAN đang dùng thẻ sẽ bị giữ như `design: yes` (chặt hơn), sổ thiết kế không đổi.

### D-866 · 2026-12-17T05:53:58+00:00 · PLAN ghi phụ thuộc bằng `after: T-NNN` trong khi máy chỉ đọc `sau:`, nên phụ thuộc bị bỏ qua lặng lẽ: xử lý thế nào?

- Phương án: (1) Coi `after: T-NNN` là liên kết hỏng (fail-closed) như các lỗi gõ `sau:` khác · (2) Nhận `after:` làm bí danh của `sau:` · (3) Chỉ sửa tài liệu, không đổi máy
- Chọn: Coi `after: T-NNN` là liên kết hỏng (fail-closed) như các lỗi gõ `sau:` khác
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: phương án 3 để nguyên lỗ, PR #1270 đã ghi `after:` ở sáu tệp mà không ai thấy thứ tự không có hiệu lực; phương án 2 tạo hai cách viết cho một khoá và làm PLAN cũ đổi nghĩa. Phương án 1 không đổi nghĩa PLAN hợp lệ, chỉ biến lỗi lặng thành lỗi thấy được; `after:` theo sau là chữ thường vẫn qua. Test: tests/test_xt_core.py test_review173b_bad_links_fail_closed.
- Đường lùi: Trả PLAN_LINK_LOOSE_RE trong scripts/xt.py về biểu thức cũ.

### D-867 · 2026-12-17T05:53:59+00:00 · Prototype frontend của gói web-api-ts: đặt phần giả lập ở đâu?

- Phương án: (1) Ở biên mạng: thư mục `prototype/` ngoài `src/`, thay `fetch` rồi chạy nguyên `app.js`, có test đối chiếu `contract/openapi.json` · (2) Nhánh `?prototype=1` trong `app.js` với adapter riêng trong `src/` (cách ban đầu của PR #1270) · (3) Server giả riêng trả `/v1` qua mạng
- Chọn: Ở biên mạng: thư mục `prototype/` ngoài `src/`, thay `fetch` rồi chạy nguyên `app.js`, có test đối chiếu `contract/openapi.json`
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: phương án 2 đóng gói mã giả lập vào bản phát hành và bật được bằng tham số URL trên production, bản được duyệt cũng không phải mã sẽ chạy; phương án 3 thêm một tiến trình mà vẫn phải giữ đồng bộ hợp đồng. Phương án 1 cho bản duyệt đúng là mã giao diện phát hành, bản dựng không chứa giả lập, và hợp đồng lệch thì test đỏ. Nguồn và ngày đọc: research/2026-12-17-design-first-product-factory.md.
- Đường lùi: Xoá thư mục prototype/, hai test prototype và script `prototype` của starter; giao diện sản phẩm không đổi nên không cần hoàn tác gì khác.

### D-868 · 2026-12-17T06:52:48+00:00 · Thay đổi một dòng ở scripts/xt.py để chặn `after: T-NNN` (D-866) không commit được trên máy 4 nhân: cổng commit buộc chạy 1.281 lớp test và vượt hạn 1.200 giây của hook. Xử lý thế nào trong PR #1270?

- Phương án: (1) Tách phần mã của D-866 thành việc nối tiếp T-5729, làm trên máy chạy hết cổng trong hạn; PR này sửa tài liệu cho đúng hành vi hiện tại và thêm test cấm `after:` trên dòng task của mẫu · (2) Dựng một lớp chặn riêng trong scripts/xt_design.py chỉ có hiệu lực khi cổng thiết kế đang khoá · (3) Tạo commit qua API GitHub để khỏi qua cổng commit cục bộ
- Chọn: Tách phần mã của D-866 thành việc nối tiếp T-5729, làm trên máy chạy hết cổng trong hạn; PR này sửa tài liệu cho đúng hành vi hiện tại và thêm test cấm `after:` trên dòng task của mẫu
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: phương án 3 là bỏ qua hook, trái ADR-0018; phương án 2 tạo cơ chế thứ hai cho cùng một lỗi, chỉ đỡ khi đang khoá và sẽ thừa khi T-5729 xong. Phương án 1 không nới cổng nào, giữ D-866 nguyên vẹn, và bảo đảm duyệt thiết kế không phụ thuộc `after:` vì thẻ `design: yes` tự giữ task backend. Số đo: lần chạy hook dừng ở 735/1.281 lớp sau 1.200 giây; bộ không chạm xt.py ước 780 giây.
- Đường lùi: Áp bản vá T-5729 (một biểu thức PLAN_LINK_LOOSE_RE và bốn khẳng định ở tests/test_xt_core.py) rồi sửa lại ba câu tài liệu về `after:`.

### D-869 · 2026-12-17T09:22:00+00:00 · Ngân sách lát 5 PLAN Design-First (đo có đối chứng lát dọc cũ và Design-First; T-5720, T-5723): chủ repo uỷ quyền phiên chính tự chọn mức

- Phương án: (1) Trần 100 USD, tuyệt đối không quá 100, dừng khi chạm trần, báo số thật; tối thiểu 2 loại sản phẩm x 2 nhánh x lặp 2 lần · (2) Trần 50 USD, một loại sản phẩm x 2 nhánh x lặp 2 lần (pilot, không đủ để kết luận về hiệu quả) · (3) Không cấp ngân sách, lát 5 giữ defer
- Chọn: Trần 100 USD, tuyệt đối không quá 100, dừng khi chạm trần, báo số thật; tối thiểu 2 loại sản phẩm x 2 nhánh x lặp 2 lần
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): PLAN cấm khẳng định hiệu quả khi chưa có số đối chứng; dưới hai loại sản phẩm hoặc không lặp thì số đo không đủ để kết luận nên mức 50 USD chỉ cho pilot. Cơ sở ước lượng: baseline chi phí khoảng 9,18 USD cho một task hoàn thành (docs/ops/COST-BASELINE.md), 8 lần chạy cộng chấm điểm khoảng 75 USD, có biên cho lần chạy lại. Tiêu chí 2 (đường lùi): trần cứng, dừng khi chạm trần. Chỉ áp cho lát 5; T-5721 vẫn cần người chọn sản phẩm thật.
- Đường lùi: Dừng chạy, phần ngân sách chưa dùng hết hiệu lực, PLAN trở lại ghi chưa có ngân sách; số đã đo giữ nguyên trong DESIGN-FIRST-BENCH.md kèm giới hạn

### D-870 · 2026-12-17T09:26:19+00:00 · ADR-0075 đặt 'không câu hỏi nào cho người' trên đường ý tưởng tới bản dev, còn cổng duyệt thiết kế (ADR-0106…0108) chỉ chấp nhận người duyệt: mặc định của dòng khai Duyệt thiết kế khi /factory chọn đường design_first là gì?

- Phương án: (1) Mặc định không cho dự án tự dùng, khách khi có khách hoặc hợp đồng đòi duyệt (dòng khai nhập ở PLAN/PROJECT, sticky theo ADR-0108) · (2) Mặc định khách cho mọi sản phẩm có giao diện, coi lần duyệt là một việc người ở đầu · (3) Trình prototype cùng bản dev rồi người duyệt sau, backend không bị giữ
- Chọn: Mặc định không cho dự án tự dùng, khách khi có khách hoặc hợp đồng đòi duyệt (dòng khai nhập ở PLAN/PROJECT, sticky theo ADR-0108)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): cổng duyệt khoá backend bằng máy, nên chỉ nên bật khi có người thật có quyền duyệt; mặc định khách làm xưởng tự dùng kẹt chờ người, trái ADR-0075; phương án 3 bỏ ý nghĩa của việc duyệt trước backend. Tiêu chí 2 (đường lùi): không đổi hành vi mặc định hiện hành của ADR-0075; dòng khai đã sticky nên không tự nới sau khi sổ có. Chưa có số đối chứng (lát 5) nên không đặt design_first làm mặc định của /factory (T-5727).
- Đường lùi: Đổi mặc định sang khách bằng PR sửa phương pháp và skill factory; dự án đã khai khách không bị ảnh hưởng

### D-871 · 2026-12-17T10:18:56+00:00 · Receipt triển khai hiện tại có đủ trường để tách prototype khỏi bản thật không, hay mở rộng, hay cần receipt riêng (SPEC Design-First §11 câu 4, T-5702)?

- Phương án: (1) Dùng lại receipt triển khai (không thêm trường) · (2) Mở rộng receipt triển khai: thêm khoá vào subject hoặc trường loại bản · (3) Receipt riêng cho prototype (T-5710), dạng khác receipt triển khai, không đi qua sổ DEPLOYS
- Chọn: Receipt riêng cho prototype (T-5710), dạng khác receipt triển khai, không đi qua sổ DEPLOYS
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): receipt triển khai là sự kiện đẩy artifact lên một môi trường kèm smoke, rollback và served_digest, còn prototype không triển khai; validator đóng chặt (_deploy_subject_ok đòi đúng head/content/digest, artifact đúng path/sha256) và nằm trong vùng cổng cứng của deploy, mở rộng là nới cổng và để một prototype trông như một lần triển khai, trái nguyên tắc bốn loại bằng chứng không thay nhau (ADR-0168). Thiếu hẳn trường cần cho prototype: loại bản, phiên bản dữ liệu mẫu, trình duyệt, bề rộng, digest manifest. Tiêu chí 2 (đường lùi): thêm một sổ/dạng mới không đụng receipt cũ nên bỏ đi không ảnh hưởng triển khai.
- Đường lùi: Bỏ receipt riêng, dùng bằng chứng nghiệm thu và DESIGN-BASELINE.md; receipt triển khai không đổi

### D-872 · 2026-12-17T11:12:13+00:00 · Kiểm lệch mã giao diện hiện tại so với manifest prototype đã duyệt (F-157, T-5731): băm tệp nguồn, so ảnh, hay cả hai?

- Phương án: (1) Băm tệp nguồn liệt kê ở sources của manifest (SHA-256), ảnh chỉ để người xem · (2) So ảnh chụp với ảnh đã duyệt · (3) Cả hai, lệch ở một trong hai là đỏ
- Chọn: Băm tệp nguồn liệt kê ở sources của manifest (SHA-256), ảnh chỉ để người xem
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): băm nguồn là tất định và cùng kết quả ở mọi máy; nghiên cứu mục 3 (Playwright test-snapshots) ghi kết quả so ảnh khác nhau theo hệ điều hành và trình duyệt nên so ảnh sinh báo lệch giả và làm cổng ồn, người ta sẽ quen bỏ qua. Ảnh vẫn nằm trong receipt (digest) làm bằng chứng cho người duyệt xem, không làm cổng. Tiêu chí 3: đơn giản, test được bằng mutation một byte. Hạn chế nêu rõ: băm nguồn không bắt lệch do phụ thuộc hay CSS sinh ra lúc dựng; chỉ phủ các tệp sources khai.
- Đường lùi: Thêm so ảnh làm chế độ cảnh báo (không đỏ) ở PR riêng nếu có số đo báo lệch giả thấp; bỏ kiểm lệch thì receipt vẫn giữ digest manifest

### D-873 · 2026-12-17T11:16:33+00:00 · Gói ngoài web-api-ts theo hợp đồng prototype thế nào (T-5724): chỉ ghi tài liệu, hay thêm khai báo máy đọc được ở pack.json?

- Phương án: (1) Chỉ ghi ma trận áp dụng vào packs/README.md · (2) Khoá tùy chọn prototype ở pack.json, installer kiểm lược đồ và hiện ở --plan, test đối chiếu với starter/package.json, mục lục có cột Prototype
- Chọn: Khoá tùy chọn prototype ở pack.json, installer kiểm lược đồ và hiện ở --plan, test đối chiếu với starter/package.json, mục lục có cột Prototype
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 và 3: tài liệu chép tay sẽ lệch khỏi mã; khai báo máy đọc được cho test đối chiếu lệnh prototype với scripts thật của starter và với thư mục prototype. Gói site-cms-ts khai không hỗ trợ kèm lý do (site tĩnh, nội dung nằm trong git, phần đăng nhập CMS cần proxy OAuth và khoá thật nên không giả lập): không dựng prototype giả cho gói không có backend để mô phỏng, và không chạy pnpm install trong framework/templates (đã làm hỏng cổng validate). Khoá là tùy chọn nên gói cũ vẫn cài được.
- Đường lùi: Gỡ khoá prototype khỏi hai pack.json và khỏi bộ kiểm lược đồ của install.py; khoá tùy chọn nên không ảnh hưởng gói đã cài; mục lục trở lại bảng cũ

### D-874 · 2026-12-17T12:16:34+00:00 · Giao thức đo cặp đối chứng lát dọc và Design-First (T-5720): stack, nhánh so sánh, người chấm, chi phí, phạm vi báo cáo?

- Phương án: (1) Chạy hết bốn đề, một lần mỗi nhánh, rồi mới tính chi phí · (2) Thử một đề tuning trước để kiểm giao thức và đo chi phí, rồi chạy hai đề holdout với trần cứng 100 USD, chấm mù bằng agent khác kèm máy đo tất định, báo mẫu nhỏ là giai thoại
- Chọn: Thử một đề tuning trước để kiểm giao thức và đo chi phí, rồi chạy hai đề holdout với trần cứng 100 USD, chấm mù bằng agent khác kèm máy đo tất định, báo mẫu nhỏ là giai thoại
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: kết luận về hiệu quả chỉ đáng tin khi giao thức đã qua thử và có người chấm không biết nhánh; D-869 đặt trần 100 USD nên cần số chi phí thật trước khi chạy hàng loạt. Cố định: stack Node 24 chỉ stdlib (node:http, node:fs), không cài gói, vì starter web-api-ts cần pnpm install và Postgres, không có trong môi trường đo; hạn chế này sẽ ghi vào báo cáo. Cả hai nhánh dùng cùng agent executor (sonnet, maxTurns 120), cùng đề, cùng dữ liệu mẫu, cùng bề rộng 390 và 1280, cùng quyền công cụ; khác nhau duy nhất là phương pháp trong lời giao. Chấm: máy đo tất định (tràn ngang, lỗi console, yêu cầu hỏng, kết quả xt_design_lint) cộng agent chấm độc lập chỉ thấy thư mục đổi tên ngẫu nhiên, làm năm tác vụ của đề ở hai bề rộng; mù không hoàn hảo vì cấu trúc thư mục có thể lộ nhánh, sẽ ghi. Chi phí đo từ transcript bằng xt_cost_ingest (ước tính theo bảng giá niêm yết, không phải tiền đã trả). Dừng ngay khi tổng ước tính chạm 80 USD để chừa chỗ chấm. Mẫu hai đề x hai nhánh x một lần chỉ là giai thoại: T-5727 chỉ có thể giữ tuỳ chọn trừ khi kết quả rất nhất quán.
- Đường lùi: Không chạy thêm; bỏ docs/ops/DESIGN-FIRST-BENCH.md kết quả, giữ nguyên bộ đề; Design-First vẫn là tuỳ chọn như hiện nay

### D-875 · 2026-12-17T13:18:29+00:00 · Thử Design-First trên sản phẩm thật (T-5721): chạy thế nào trên dhcb và xboss mà không chạm sản phẩm hay dữ liệu thật?

- Phương án: (1) Chạy agent thẳng trong thư mục làm việc của dhcb và xboss · (2) Chạy trên bản sao cách ly của commit đã theo dõi (không .env, không dữ liệu thật), mỗi nhánh một bản sao, chỉ dữ liệu tổng hợp, không đẩy gì lên kho của họ; kết quả ghi ở repo khung
- Chọn: Chạy trên bản sao cách ly của commit đã theo dõi (không .env, không dữ liệu thật), mỗi nhánh một bản sao, chỉ dữ liệu tổng hợp, không đẩy gì lên kho của họ; kết quả ghi ở repo khung
- Lý do (tiêu chí chất lượng cuối): Chủ chọn hai sản phẩm (tin nhắn 2026-12-17 'áp lên dhcb và xboss'). Tiêu chí 1: sản phẩm thật có nhánh đang sửa dở và dữ liệu người dùng thật nên không được chạm; bản sao từ git chỉ có tệp đã theo dõi. Tính năng thử chọn nhỏ, không liên quan tiền, xác thực, quyền hay dữ liệu cá nhân. Ngân sách vẫn dưới trần D-869 (100 USD cho cả lát 5; đã dùng khoảng 20), dừng khi ước tính chạm 85 USD. Mẫu hai sản phẩm là giai thoại, kết luận về hiệu quả không đổi.
- Đường lùi: Xoá các bản sao; kho dhcb và xboss không bị sửa; bỏ mục sản phẩm thật khỏi báo cáo

### D-876 · 2026-12-17T15:23:00+00:00 · Chủ dự án yêu cầu Design-First là mặc định và chứng minh hiệu quả bằng cách nâng năng lực cho nó (2026-12-17); số đo hiện có chưa đủ kết luận (p = 0,28, đắt hơn 43–71 %). Đặt mặc định thế nào?

- Phương án: (1) Giữ tuỳ chọn cho tới khi đo lại đủ · (2) Đặt mặc định ngay cho đường chọn của /factory (mọi việc có giao diện không tầm thường), giữ cổng duyệt thiết kế theo D-870, mở lát 7 nâng năng lực rồi đo lại bằng tiêu chí chốt trước kèm điều kiện lùi · (3) Đặt mặc định cả cổng duyệt thiết kế là khách
- Chọn: Đặt mặc định ngay cho đường chọn của /factory (mọi việc có giao diện không tầm thường), giữ cổng duyệt thiết kế theo D-870, mở lát 7 nâng năng lực rồi đo lại bằng tiêu chí chốt trước kèm điều kiện lùi
- Lý do (tiêu chí chất lượng cuối): Chủ dự án có quyền cuối (AGENTS.md mục 1) và đã chọn hướng mặc định. Tiêu chí 1: cổng duyệt khoá backend bằng máy nên bật mặc định khi không có người duyệt sẽ kẹt xưởng tự dùng, trái ADR-0075; nên phương án 3 bị loại, cổng vẫn theo D-870 và chủ có thể đổi bằng một quyết định. Tiêu chí 2: giữ đường lùi bằng điều kiện lùi chốt trước (DESIGN-FIRST-PREREG). Tiêu chí 3-4: năng lực của chính đường Design-First (bộ giả lập dùng lại, chế độ gọn, chặn mở rộng phạm vi) là chỗ phép đo cho thấy kém: chi phí cao hơn, dấu chân lớn hơn, lớp giả lập bị để lại; phép đo cũ chạy một đoạn lời giao chứ không phải đường của khung nên cần đo lại bằng chính đường đó. Trung thực: không khai hiệu quả đã được chứng minh; chỉ khai số đo được.
- Đường lùi: PR đổi dòng mặc định ở skill factory và phương pháp về tuỳ chọn; dự án đã khai đường không bị ảnh hưởng

### D-877 · 2026-12-17T15:23:02+00:00 · Ngân sách đo lại Design-First sau khi nâng năng lực (lát 7) lấy từ đâu và trần bao nhiêu?

- Phương án: (1) Xin chủ cấp thêm ngân sách riêng · (2) Dùng phần còn lại của trần D-869 (100 USD cho cả lát 5 và lát 7; đã dùng khoảng 33 USD), dừng khi tổng ước tính chạm 85 USD
- Chọn: Dùng phần còn lại của trần D-869 (100 USD cho cả lát 5 và lát 7; đã dùng khoảng 33 USD), dừng khi tổng ước tính chạm 85 USD
- Lý do (tiêu chí chất lượng cuối): Chủ đã uỷ quyền tự chọn ngân sách và chọn hướng chứng minh bằng đo lại; phép đo trước tốn khoảng 33 USD ước tính nên còn dư để đo lại hai vòng nhỏ trong trần cũ. Tiêu chí 1: không tiêu ngoài trần đã duyệt; số chi là ước tính giá niêm yết chứ không phải tiền đã trả.
- Đường lùi: Dừng đo lại; báo số đã có; không chạy thêm

### D-878 · 2026-12-17T15:52:21+00:00 · Vòng 2 chấm giao diện thế nào, khi vòng 1 chủ yếu chấm bằng bộ đo DOM và thao tác tác vụ?

- Phương án: (1) Giữ cách chấm vòng 1 (tác vụ, cuộn ngang, thang 1–5 không xem ảnh) · (2) Thêm chấm thị giác: người chấm xem ảnh từng trạng thái và khung hình/video chuyển động, thang riêng, chốt trước khi chạy
- Chọn: Thêm chấm thị giác: người chấm xem ảnh từng trạng thái và khung hình/video chuyển động, thang riêng, chốt trước khi chạy
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu giao diện phải chấm bằng hình ảnh và hoạt ảnh; vòng 1 chỉ chụp ảnh tĩnh và không chấm chuyển động nên bỏ sót đúng phần Design-First hứa cải thiện. Chromium máy này chụp khung hình và quay video được (đã thử). Chưa chạy lượt nào của vòng 2 nên bổ sung vào tiêu chí chốt trước vẫn hợp lệ.
- Đường lùi: Bỏ tiêu chí thị giác khỏi PREREG bằng D-NNN mới nếu bộ chụp không chạy ổn; vòng 1 không bị ảnh hưởng

### D-879 · 2026-12-17T20:35:23+00:00 · Bản rà độc lập T-5726 nêu các điểm lệch của vòng 2 đang chạy (E5 ghi 5/5 mà đề chỉ có 4 tác vụ, cách đọc ngưỡng chi phí, quy tắc đếm dòng E4 đổi giữa vòng, lời giao B′ nói chế độ gọn, ba cặp sản phẩm thật chưa chốt trước, lỗi bộ giả lập dùng lại). Xử lý thế nào mà không phá quy tắc giữ phép đo sạch?

- Phương án: (1) Giữ tiêu chí và lời giao đã chạy; ghi mọi lệch thành hạn chế trong báo cáo; đo lại dòng mã mọi cặp bằng công cụ cuối cùng; báo cáo cả hai cách đọc và chỉ khai hiệu quả khi cả hai cùng đạt; ghi ba cặp sản phẩm thật là thăm dò vì đề viết sau khi thấy số tổng hợp; sửa lỗi bộ giả lập sau khi vòng 2 kết thúc · (2) Dừng vòng 2, sửa hết rồi chạy lại từ đầu · (3) Sửa bộ giả lập ngay và áp cho các cặp còn lại (trộn hai phiên bản)
- Chọn: Giữ tiêu chí và lời giao đã chạy; ghi mọi lệch thành hạn chế trong báo cáo; đo lại dòng mã mọi cặp bằng công cụ cuối cùng; báo cáo cả hai cách đọc và chỉ khai hiệu quả khi cả hai cùng đạt; ghi ba cặp sản phẩm thật là thăm dò vì đề viết sau khi thấy số tổng hợp; sửa lỗi bộ giả lập sau khi vòng 2 kết thúc
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): quy tắc 4.1 của tiêu chí chốt trước cấm sửa phương pháp, bộ giả lập hay lời giao sau lượt đầu và cấm đổi cách chấm sau khi thấy số; cách đọc chặt hơn thắng. Mọi lệch đều có thể ghi và đo lại mà không đổi dữ liệu thô. Phương án 2 tốn thêm khoảng 25 USD mà không đổi được các lệch về lời giao đã chạy; phương án 3 trộn hai phiên bản trong cùng một phép đo. Tiêu chí 2 (đường lùi): chủ muốn chặt hơn thì chạy lại, ngân sách còn đủ.
- Đường lùi: Chạy lại toàn bộ vòng 2 với tiêu chí và lời giao đã sửa, bản dựng cũ giữ làm dữ liệu so sánh

### D-880 · 2026-12-17T21:00:37+00:00 · Vòng 2 (6 cặp tổng hợp) cho kết quả chưa chứng minh và chạm điều kiện lùi chi phí (xây ×1,95 > 1,5); xử lý đề xuất lùi design_first về tuỳ chọn ra sao, và có chạy ba cặp sản phẩm thật không?

- Phương án: (1) Ghi đề xuất đưa design_first về tuỳ chọn cho chủ quyết định, giữ mặc định hiện tại (D-876) đến khi chủ quyết; không chạy ba cặp sản phẩm thật; báo cáo kết quả đúng số đo · (2) Tự đưa design_first về tuỳ chọn ngay · (3) Chạy thêm ba cặp sản phẩm thật rồi mới kết luận
- Chọn: Ghi đề xuất đưa design_first về tuỳ chọn cho chủ quyết định, giữ mặc định hiện tại (D-876) đến khi chủ quyết; không chạy ba cặp sản phẩm thật; báo cáo kết quả đúng số đo
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng, an toàn): tiêu chí chốt trước chỉ cho đề xuất khi chạm điều kiện lùi, còn chủ đã quyết mặc định (D-876) nên chủ quyết lùi, không tự lùi và không tự giữ lặng lẽ. Ba cặp thật không thể đổi kết luận: E2 cần tỷ lệ xây ≤ 1,25 từ 1,95 qua sáu cặp, thêm ba cặp không đủ; đề ba cặp thật viết sau khi thấy số tổng hợp nên chỉ là thăm dò (D-879). Tiêu chí 5 (chi phí): tiết kiệm khoảng 15 USD ước tính.
- Đường lùi: Chạy ba cặp sản phẩm thật theo bản lời giao chốt trước ở tệp riêng, ghi là thăm dò

### D-881 · 2026-12-17T23:34:39+00:00 · Chủ khung (tin nhắn 'duyệt design first mặc định', 2026-12-18) quyết định về đề xuất lùi ở D-880: giữ hay đưa design_first về tuỳ chọn?

- Phương án: (1) Giữ design_first là mặc định của /factory (chủ duyệt), lời khai hiệu quả vẫn là chưa chứng minh; mặc định lùi chỉ khi chủ đổi ý · (2) Đưa design_first về tuỳ chọn theo điều kiện lùi
- Chọn: Giữ design_first là mặc định của /factory (chủ duyệt), lời khai hiệu quả vẫn là chưa chứng minh; mặc định lùi chỉ khi chủ đổi ý
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: đây là quyết định của chủ, được tiêu chí chốt trước dành cho chủ (D-880); chủ đã nhắn duyệt mặc định sau khi được báo số đo (chất lượng +0,67/50 không có ý nghĩa thống kê, chi phí xây gấp 1,95 lần). Quyết định này không đổi kết luận đo: tài liệu giữ 'chưa chứng minh hiệu quả' (ADR-0169 mục 6) và nêu chi phí cao hơn. Tiêu chí 2: đường lùi giữ nguyên, đổi mặc định về tuỳ chọn bằng PR sửa phương pháp và skill factory (D-870).
- Đường lùi: Đổi mặc định về tuỳ chọn bằng PR sửa phương pháp, skill factory và SPEC

### D-882 · 2026-12-18T00:52:28+00:00 · Cắt bản 3.44.0 (Design-First mặc định) khi hiệu quả chưa chứng minh?

- Phương án: (1) Cắt 3.44.0 ngay, mặc định theo chủ (D-881), lời khai hiệu quả giữ 'chưa chứng minh', ba lượt rà delta đã sửa hết 🔴/🟠 · (2) Hoãn cắt bản tới khi có vòng đo thứ ba trên sản phẩm thật
- Chọn: Cắt 3.44.0 ngay, mặc định theo chủ (D-881), lời khai hiệu quả giữ 'chưa chứng minh', ba lượt rà delta đã sửa hết 🔴/🟠
- Lý do (tiêu chí chất lượng cuối): Chủ đã duyệt mặc định (D-881) nên lý do hoãn không còn; (1) an toàn: CHANGELOG và GO-NO-GO nói rõ chưa chứng minh, ba lượt rà độc lập đã đóng 🔴/🟠, đường lùi còn nguyên; hoãn chỉ giữ sửa lỗi kit và câu chữ ở nhánh
- Đường lùi: Nếu chủ đổi ý: đặt lại design_first thành tuỳ chọn ở skill factory và phương pháp §1 (D-880), phát hành bản vá

### D-883 · 2026-12-18T00:23:07+00:00 · Mở rộng luồng thiết kế và kiểm theo nền tảng thế nào?

> Đính chính số: hai mục D-883 và D-884 lúc ghi trên nhánh `feat/platform-first-delivery` mang số D-881 và D-882 (hai commit của PR #1292 còn dùng số cũ trong thông điệp). Dời lên hai số ngày 2026-12-18 khi gộp `main` vì #1291 và #1293 đã dùng D-881 cho quyết định giữ mặc định Design-First và D-882 cho việc cắt bản 3.44.0.

- Phương án: (1) Thêm gói và cổng riêng từng nền tảng · (2) Dùng hồ sơ hiện có, một lát đại diện và phép thử theo nền tảng
- Chọn: Dùng hồ sơ hiện có, một lát đại diện và phép thử theo nền tảng
- Lý do (tiêu chí chất lượng cuối): Hai gói web đã cài được với cả cấu hình mặc định và adapter codex. Dùng chung hợp đồng và dữ liệu mẫu, giữ hành vi nhập liệu và vòng đời riêng, tránh nhân đôi mã và cổng.
- Đường lùi: Hoàn nguyên thay đổi hướng dẫn, mẫu và kiểm thử trong PR này.

### D-884 · 2026-12-18T00:54:15+00:00 · Cách thực hiện kiểm phục hồi và bằng chứng đa nền tảng?

- Phương án: (1) Thêm dịch vụ lưu khóa, cổng và reviewer cho mọi thay đổi · (2) Dùng PostgreSQL hiện có, bằng chứng native riêng và đo theo tác vụ
- Chọn: Dùng PostgreSQL hiện có, bằng chứng native riêng và đo theo tác vụ
- Lý do (tiêu chí chất lượng cuối): Đã tái hiện mất phản hồi sau 201. Cùng một giao dịch bảo vệ ghi chú và khóa, client cũ tiếp tục dùng được. Giữ nguyên receipt web và số cổng. Chủ yêu cầu tiếp tục trên PR nháp.
- Đường lùi: Lùi client và server trước khi lùi migration 0006. Bảo lưu bảng khoá nếu còn lượt gửi lại. Bỏ các công cụ tự chọn.

> Đính chính 2026-12-18 (D-886): thứ tự lùi trên không làm được ở bản dev của gói. Ảnh có trước `0006` không khởi động khi DB còn `0006`, nên phải lùi migration bằng mã mới trước rồi mới lùi ứng dụng; bảng khoá mất ở bước đó. Thiết kế xử lý tranh chấp đã đổi theo D-885.

### D-885 · 2026-12-18T04:37:34+00:00 · Lần gửi lại ghi chú của gói web-api-ts xử lý tranh chấp cùng khoá thế nào?

- Phương án: (1) Giữ cách ban đầu của PR 1292: lấy advisory lock bằng hashtextextended rồi mới tra, không bắt lỗi khoá chính · (2) Chèn thẳng với ON CONFLICT và chờ ở khoá chính · (3) Tra trước, thử advisory lock tính số ở ứng dụng, tra lại, chèn; khoá chính là rào cuối trả 409
- Chọn: Tra trước, thử advisory lock tính số ở ứng dụng, tra lại, chèn; khoá chính là rào cuối trả 409
- Lý do (tiêu chí chất lượng cuối): (1) Đúng và an toàn: lần gửi lại của yêu cầu đã xong luôn nhận lại kết quả thay vì 409 oan khi một yêu cầu khác còn giữ khoá; lỗi 23505 ở mức cô lập cao hơn thành 409 thay vì 500; không dựa vào hàm băm không có trong tài liệu PostgreSQL. Chờ ở khoá chính thì không trả được 409 mà BE-API-008 đòi và giữ kết nối trong pool. (3) Test được: 13 test trên PostgreSQL thật, 26 đột biến tay và 2 ca sai cố ý đều bị bắt. Kèm theo: khoá nhận UUID trần hoặc trong ngoặc kép, không phân biệt hoa thường; nội dung không lưu nguyên vẹn được thì 422.
- Đường lùi: Hoàn nguyên commit sửa server, migration và test của lát này; hợp đồng với client không đổi nên client mới vẫn chạy với mã cũ của PR

### D-886 · 2026-12-18T04:37:42+00:00 · Ảnh cũ không khởi động khi cơ sở dữ liệu đã áp migration 0006: sửa lời khai đường lùi hay đổi bộ chạy migration?

- Phương án: (1) Sửa lời khai ở README, ADR-0170 và ghim hành vi bằng test; bước lùi là migrate down bằng mã mới trước deploy rollback · (2) Cho migrate up của ảnh cũ bỏ qua migration nó không biết để rollback ứng dụng chạy được trên lược đồ mới
- Chọn: Sửa lời khai ở README, ADR-0170 và ghim hành vi bằng test; bước lùi là migrate down bằng mã mới trước deploy rollback
- Lý do (tiêu chí chất lượng cuối): Dữ kiện: tái hiện trên PostgreSQL 16, ảnh thiếu 0006 chạy migrate up thoát mã 1 với corrupted migrations; sau migrate down bằng mã mới thì thoát mã 0. Câu 'lùi client và server trước, giữ bảng' ở D-884 vì vậy không làm được trên bản dev. (1) An toàn: bộ chạy từ chối lược đồ lạ là hành vi chặt hơn; nới nó là đổi luật khởi động của mọi dự án đích và cần bài e2e Docker lùi qua ranh migration mà phiên này không chạy được. (2) Đường lùi vẫn có, chỉ thêm một bước tay và mất lịch sử khoá. Phương án 2 ghi thành việc riêng.
- Đường lùi: Không đổi hành vi nên không cần lùi mã; nếu sau này làm phương án 2 thì sửa lại mục Lùi của README gói và bỏ test ghim

### D-887 · 2026-12-18T04:37:51+00:00 · Ba công cụ nền tảng của PR 1292 gặp đầu vào thiếu hoặc mơ hồ thì nhận lỏng hay từ chối?

- Phương án: (1) Giữ như PR: thiếu ID và đầu vào sai chung một lỗi, số chưa đo không có cách ghi, check không cần digest · (2) Từ chối và nói rõ: mã thoát 0/1/2 tách 'thiếu mục' khỏi 'đầu vào sai', null là chưa đo, check buộc digest, manifest có runner và started_at
- Chọn: Từ chối và nói rõ: mã thoát 0/1/2 tách 'thiếu mục' khỏi 'đầu vào sai', null là chưa đo, check buộc digest, manifest có runner và started_at
- Lý do (tiêu chí chất lượng cuối): (1) Đúng: check không so digest của manifest với số ghi ở baseline thì manifest và tệp bằng chứng cùng bị thay vẫn ra 'đạt'; benchmark từ chối null nên số chưa đo chỉ còn cách ghi 0 hoặc bỏ đo, trái chính lời dặn của tài liệu; task-context không nhận mục đánh dấu [X] và tính nhầm mục nằm trong khối mã. (3) Test được: 23 test, coverage dòng và nhánh 100/100/99 phần trăm, mypy strict và ruff sạch. Số benchmark tính lại chỉ đổi hàng desktop (761 lên 1421 byte) vì bộ tín hiệu desktop đổi từ PRF-DESK-012, PRF-DESK-013 sang PRF-DESK-004, PRF-DESK-010, PRF-DESK-013; mốc A của phép so ghi theo thẻ v3.44.0 thay cho commit riêng của nhánh.
- Đường lùi: Hoàn nguyên commit sửa ba công cụ; định dạng run.json cũ thiếu runner và started_at sẽ lại được nhận

### D-888 · 2026-12-18T04:43:01+00:00 · Client của gói web-api-ts gửi Idempotency-Key ở dạng nào?

- Phương án: (1) UUID trần như các API phổ biến · (2) String có ngoặc kép của Structured Fields theo bản nháp IETF; server nhận cả hai dạng
- Chọn: String có ngoặc kép của Structured Fields theo bản nháp IETF; server nhận cả hai dạng
- Lý do (tiêu chí chất lượng cuối): Dữ kiện tra 2026-12-18 tại datatracker.ietf.org: draft-ietf-httpapi-idempotency-key-header-09 (2026-11-21, còn hiệu lực tới 2027-05-25, chưa thành RFC) ghi giá trị là Item của Structured Fields (RFC 9651) và phải là String. (3) Theo chuẩn: gói là mẫu tham chiếu của BE-API-008 nên bên gửi theo đúng dạng bản nháp, bên nhận rộng hơn để client gửi dạng trần không vỡ. Hợp đồng OpenAPI khai đúng hai dạng server nhận và có test đối chiếu từng dạng với server thật.
- Đường lùi: Đổi một dòng ở app.js về dạng trần và sửa biểu thức kiểm header ở ma trận e2e; server không cần đổi vì đã nhận cả hai

### D-889 · 2026-12-18T07:10:59+00:00 · CE-07 (benchmark trả phí paired): bộ chạy paired_bench chưa có đường chạy thật (exit 3, D-802) — dựng bộ chạy rồi chạy pilot/cohort 8 task, hay đóng defer?

- Phương án: (1) Dựng bộ chạy thật rồi chạy pilot D-811 (2 task, 1 biến, ~38 USD) · (2) Dựng bộ chạy thật rồi chạy cohort 8 task (~150 USD) · (3) Không chạy, đóng CE-07 bằng defer và sửa PROGRESS cho đúng sự thật
- Chọn: Không chạy, đóng CE-07 bằng defer và sửa PROGRESS cho đúng sự thật
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chọn không chạy (2026-12-18). Đúng và an toàn: D-849 chỉ cấp ngân sách, không có bộ chạy thật; PROGRESS nói quá khi viết cứ chạy. Không tiêu USD; pilot D-811 luôn kết luận chưa đủ dữ kiện nên giá trị thấp so với công dựng.
- Đường lùi: Mở lại bằng quyết định mới: dựng đường chạy thật ở paired_bench (thay REAL_RUN), manifest chủ duyệt, trần D-849 (150, tuyệt đối 200 USD); T-5511 và T-5425 chờ số thật

### D-890 · 2026-12-18T08:12:01+00:00 · Cắt bản 3.45.0 (toàn bộ [Unreleased]: #1292, #1297, #1298) ngay hay chờ đo mười cặp sản phẩm thật và starter native?

- Phương án: (1) Cắt 3.45.0 ngay, GO-NO-GO khai rõ chưa chứng minh hiệu quả đa nền tảng, native chỉ có hướng dẫn · (2) Chờ starter native và đo mười cặp thật rồi mới cắt
- Chọn: Cắt 3.45.0 ngay, GO-NO-GO khai rõ chưa chứng minh hiệu quả đa nền tảng, native chỉ có hướng dẫn
- Lý do (tiêu chí chất lượng cuối): Chủ yêu cầu làm hết phần Unreleased (2026-12-18). Đúng và an toàn: rà độc lập delta #1292 không có đỏ, một cam đã sửa ở #1298, hai xanh mở có chủ và hạn; lời khai không nói quá. Đổi hành vi dự án đích (starter, check --digest) nên cắt bản sớm theo AGENTS §7. Chờ native/đo thật cần ngân sách và thiết kế chưa duyệt.
- Đường lùi: Gỡ thẻ v3.45.0 và release; hoàn nguyên VERSION/CHANGELOG bằng PR; dự án đích giữ 3.44.0 (3.43.0 phát hành trước vẫn dùng được)

### D-891 · 2026-12-18T12:11:56+00:00 · Duyệt PLAN-finish-2026-12-18: phạm vi và thứ tự

- Phương án: (1) Gồm T-5257/58, perm-check, session-check; T-5286 và T-5275 defer; rồi audit, cắt bản, áp dụng và đo ở dự án đích · (2) Chỉ T-5257/58 rồi cắt bản, để perm-check và session-check cho đợt sau
- Chọn: Gồm T-5257/58, perm-check, session-check; T-5286 và T-5275 defer; rồi audit, cắt bản, áp dụng và đo ở dự án đích
- Lý do (tiêu chí chất lượng cuối): Chủ yêu cầu xử lý hết rồi cắt bản. SPEC cả hai đã duyệt (D-752, D-754), mã chia mô-đun riêng nên không chạm trần xt.py và guard.py. Việc cần sudo hoặc đổi settings người dùng (T-5286, T-5275) là điểm dừng bắt buộc nên defer, không tự làm.
- Đường lùi: Bỏ các PR perm-check và session-check chưa merge; chỉ cắt bản với phần đã merge

### D-892 · 2026-12-18T12:51:56+00:00 · T-5750: tripwire test_halt_is_still_a_stub đỏ khi halt làm thật; cách đóng và quy tắc ghi by

- Phương án: (1) A: mở phạm vi sang tests/test_deploy_simulation.py và fixture canary_schedules.json, đưa halted/halt_failed vào mô phỏng, đóng gap G1, tick T-5257 ở PLAN-l4-canary kèm sửa test_integration_tasks_are_still_open · (2) B: sửa tối thiểu test chốt thành 'halt đã thật', dời việc mô phỏng sang T-5258
- Chọn: A: mở phạm vi sang tests/test_deploy_simulation.py và fixture canary_schedules.json, đưa halted/halt_failed vào mô phỏng, đóng gap G1, tick T-5257 ở PLAN-l4-canary kèm sửa test_integration_tasks_are_still_open
- Lý do (tiêu chí chất lượng cuối): Tripwire được viết đúng cho lúc này: yêu cầu nối halt thật vào mô phỏng. B để mô phỏng thiếu kill switch, tức bằng chứng T-5258 thiếu đúng chuyển trạng thái quan trọng nhất; tiêu chí (1) đúng và an toàn thắng tốc độ. Ghi by: trong phiên agent luôn là agent (XT_ACTOR=human không đổi được) — cách chặt hơn, không cho agent tự khai là người; SPEC chỉ ghi 'theo XT_ACTOR hoặc phiên' nên không mâu thuẫn. Lệnh adapter của halt đọc cùng nguồn cấu hình với deploy rollback (đã qua guard); nếu khác thì executor phải báo, không tự chọn nguồn mới.
- Đường lùi: Revert PR của T-5750; trả test chốt về trạng thái cũ và cmd_halt về stub

### D-893 · 2026-12-18T13:42:45+00:00 · Hai điểm executor nêu: (1) T-5750 đổi hành vi deploy rollback sau halt_failed; (2) T-5756 chưa sửa luật LOOP-ORCH-019 mà SPEC session-check bắt sửa

- Phương án: (1) Nhận (1): rollback sau halt_failed lùi theo đường canary (CANARY_OPEN), đã có test và SPEC 1.8; (2) gộp sửa LOOP-ORCH-019 vào T-5757 · (2) Không nhận (1), để rò lưu lượng sau halt_failed như cũ; (2) mở lát docs riêng ngay
- Chọn: Nhận (1): rollback sau halt_failed lùi theo đường canary (CANARY_OPEN), đã có test và SPEC 1.8; (2) gộp sửa LOOP-ORCH-019 vào T-5757
- Lý do (tiêu chí chất lượng cuối): (1) Mô phỏng chứng minh bản mới vẫn nhận lưu lượng sau halt_failed (traffic_leak); tiêu chí (1) đúng và an toàn thắng: sửa là siết chứ không nới quyền, có test và ghi SPEC. (2) Lát docs riêng thêm một vòng PR và CI chỉ cho một luật; T-5757 cùng ngữ cảnh session-check, gộp giữ ít PR hơn (tiêu chí 5 chỉ phá hoà). Còn lại ghi nợ 🟢 cho audit cuối đợt: HEAD của halt không kiểm nằm trong nhánh chính nên script adapter có thể khác bản ở main dù dòng lệnh trùng; sau halt_failed rollback gửi XT_CANARY_PERCENT bằng percent chứ không phải 100.
- Đường lùi: Revert phần CANARY_OPEN trong PR của T-5750 và mục 1.8 của SPEC; bỏ phần sửa LOOP-ORCH-019 khỏi T-5757

### D-894 · 2026-12-18T15:37:22+00:00 · T-5751: tripwire test_integration_tasks_are_still_open đỏ khi tick T-5258; đóng gap G2 ở cùng commit hay dời

- Phương án: (1) A: sửa thêm tests/fixtures/simulation/canary_schedules.json và tests/test_deploy_simulation.py để đóng G2 cùng commit, giữ tick T-5258 · (2) B: bỏ tick khỏi commit này, đóng G2 ở lát sau
- Chọn: A: sửa thêm tests/fixtures/simulation/canary_schedules.json và tests/test_deploy_simulation.py để đóng G2 cùng commit, giữ tick T-5258
- Lý do (tiêu chí chất lượng cuối): Tripwire đúng ý: tick T-5258 thì gap G2 phải đóng. B để sổ và bằng chứng lệch nhau một PR và thêm một vòng CI; A cùng khuôn với D-892, nhỏ và có test. Ghi nợ cho audit cuối đợt: change_failure đang coi biên nhận rollback_failed của halt_failed là phát hành đạt (nên tính là hỏng), và deploy rollback khi lùi canary không ghi by.
- Đường lùi: Revert commit T-5751 và trả hai tệp tripwire về trạng thái cũ

### D-895 · 2026-12-18T16:16:22+00:00 · T-5755: hai chỗ lệch SPEC: (1) khối perm ở SessionStart bị bỏ khi ca xấu nhất của ADR-0125; (2) doctor/SessionStart chỉ chạy kiểm cục bộ và doctor báo FAIL ở mức warn

- Phương án: (1) Giữ cách executor chọn: perm sau PROGRESS, chỉ lấy chỗ còn lại; doctor warn, không đổi exit code; PC-03…PC-05 chỉ ở perm-check · (2) Hạ trần Autopilot 2400 xuống ~1500 để dành chỗ cho perm (đổi ADR-0125 và test ACC-120); doctor FAIL thành error
- Chọn: Giữ cách executor chọn: perm sau PROGRESS, chỉ lấy chỗ còn lại; doctor warn, không đổi exit code; PC-03…PC-05 chỉ ở perm-check
- Lý do (tiêu chí chất lượng cuối): (1) Bảo đảm của ADR-0125 (PROGRESS ưu tiên) thắng một dòng cảnh báo; perm-check và doctor vẫn báo đủ khi gõ tay, và hạ trần Autopilot đổi hợp đồng đã chốt cho mọi dự án. (2) PC-03…PC-05 gọi gh tới 30 giây trong hook chỉ có 20 giây nên không thể ở SessionStart; doctor chuyển FAIL thành error sẽ làm doctor thoát 1 ở mọi dự án đang lệch, đổi hành vi hiện có ngoài phạm vi. Cả hai giữ đường lùi: gỡ nhánh gọi doctor/session-start.sh.
- Đường lùi: Gỡ nhánh gọi perm-check ở doctor và session-start.sh; giữ lệnh xt.py perm-check

### D-896 · 2026-12-18T17:45:10+00:00 · T-5757: vị trí khối phiên ở SessionStart; lệnh sửa và người sửa của SC-07; nơi đặt hồ sơ riêng; AGENTS.md §8 và mẫu CLAUDE.md còn chữ cũ của LOOP-ORCH-019

- Phương án: (1) Khối phiên sau PROGRESS như perm (D-895); SC-07 gợi loop resolve/unblock nhưng ghi người sửa là H; hồ sơ riêng ở .claude/session-profile.json, vắng thì dùng mẫu; sửa mẫu framework/templates/CLAUDE.md, không tự sửa AGENTS.md · (2) Theo đúng SPEC: khối phiên lên đầu, SC-07 người sửa A, sửa luôn AGENTS.md §8
- Chọn: Khối phiên sau PROGRESS như perm (D-895); SC-07 gợi loop resolve/unblock nhưng ghi người sửa là H; hồ sơ riêng ở .claude/session-profile.json, vắng thì dùng mẫu; sửa mẫu framework/templates/CLAUDE.md, không tự sửa AGENTS.md
- Lý do (tiêu chí chất lượng cuối): ADR-0125 giữ PROGRESS ưu tiên nên cả hai khối chỉ lấy chỗ còn lại. loop resolve và unblock theo EXIT_UNBLOCK là việc người đã xem, nên để agent tự gỡ chặn của chính mình là tự nới giám sát: giữ H (tiêu chí 1). Hồ sơ riêng ở .claude/session-profile.json có mẫu dự phòng vì dùng __file__ của mô-đun từng lộ lỗi bộ cài lẫn. AGENTS.md là luật vận hành của chính agent, agent không tự sửa; ghi cho chủ quyết, còn mẫu CLAUDE.md của khung thì đồng bộ vì dự án đích chép nó. Nhiễu cảnh báo L3 khác L4 ở dự án đích là hành vi đúng SPEC, giữ.
- Đường lùi: Gỡ nhánh gọi session-check ở doctor và session-start.sh; trả LOOP-ORCH-019 về chữ cũ

### D-897 · 2026-12-18T18:55:37+00:00 · T-5758/T-5759: Stop hook mở rộng chỉ áp khi vòng không bật; loop stop cho dừng; khối luật lõi in ở mọi nguồn SessionStart

- Phương án: (1) Giữ cách executor chọn: nhánh mới chỉ chạy khi vòng đã done hoặc chưa có kết luận, không xét stop_hook_active ở vòng đang bật (D-677); loop stop cho dừng như defer/block; khối luật lõi in ở mọi nguồn (SPEC: mỗi SessionStart) · (2) Thêm trần 3 lần không có loop record vào cả vòng đang bật; vẫn nhắc sau loop stop
- Chọn: Giữ cách executor chọn: nhánh mới chỉ chạy khi vòng đã done hoặc chưa có kết luận, không xét stop_hook_active ở vòng đang bật (D-677); loop stop cho dừng như defer/block; khối luật lõi in ở mọi nguồn (SPEC: mỗi SessionStart)
- Lý do (tiêu chí chất lượng cuối): Vòng đang bật đã chặn dừng mỗi lượt còn việc; thêm trần chặn ngay trong chế độ một phiên có thể defer oan các task dài nhiều lượt Stop (tiêu chí 1 và 3: đúng, đơn giản, không phá D-677). loop stop là ý chủ động dừng, nhắc sau đó chỉ phiền người; nếu agent lạm dụng thì lộ ở sổ chứ không phải ở hook. Khối luật lõi in ở mọi nguồn khớp chữ SPEC. Ghi nợ cho audit cuối đợt: SC-08 không thấy ngữ cảnh mô hình nên ca xấu nhất ADR-0125 bỏ trọn khối mà không báo; lượt Stop của phiên khác bị bỏ qua (T-2522).
- Đường lùi: Revert PR của T-5758/T-5759; trả stop-guard và khối session-start về trạng thái trước

### D-898 · 2026-12-18T19:47:48+00:00 · Cách xử lý đợt rà độc lập delta 3.45.0..HEAD (🔴 1, 🟠 5, 🟢 20): sửa 🔴 (xt-perm-setup.sh --apply không bị guard chặn) bằng cách nào, Stop hook tự defer, PC-05 ở L3, và phạm vi 🟢

- Phương án: (1) Sửa 🔴 bằng luật guard chặn xt-perm-setup.sh --apply (cùng tiền lệ xt.py pr steward --apply) kèm ADR nâng trần guard.py và ca đối chứng; bỏ bước tự defer của Stop hook; PC-05 giữ FAIL ở L3 nhưng lời sửa nói đặt strict=true rồi mới áp; sửa 🟠 ngay, sửa các 🟢 an toàn/giám sát/auth ngay, còn lại ghi sổ audit có chủ và hạn 2027-01-21; gộp mọi sửa vào MỘT PR nhiều commit · (2) Chỉ để script tự từ chối chạy --apply trong phiên agent (đọc biến phiên); giữ tự defer; sửa 🟠 ở PR riêng từng cái
- Chọn: Sửa 🔴 bằng luật guard chặn xt-perm-setup.sh --apply (cùng tiền lệ xt.py pr steward --apply) kèm ADR nâng trần guard.py và ca đối chứng; bỏ bước tự defer của Stop hook; PC-05 giữ FAIL ở L3 nhưng lời sửa nói đặt strict=true rồi mới áp; sửa 🟠 ngay, sửa các 🟢 an toàn/giám sát/auth ngay, còn lại ghi sổ audit có chủ và hạn 2027-01-21; gộp mọi sửa vào MỘT PR nhiều commit
- Lý do (tiêu chí chất lượng cuối): Script tự từ chối dựa biến môi trường phiên bị lách bằng env -u (lô A đã chứng minh cùng kiểu với halt), còn guard là hàng rào thật và đã có tiền lệ; trần guard.py nâng bằng ADR là đường quy định, không phải nới ngầm (tiêu chí 1). Tự defer sau 3 lượt người dùng nhắn là lỗi thật: việc bị gắn 'chờ người' mang sang vòng sau và agent không được gỡ (D-896), nên bỏ hẳn, cờ stop_hook_active đã đủ chống vòng vô hạn. PC-05: mẫu ruleset strict=false là chọn có chủ ý (BASE-GATE-007 b); không đổi mẫu, chỉ làm lời sửa trung thực. Gộp một PR vì mỗi vòng CI ~1 giờ và các sửa cùng là một đợt rà (thỏa thuận cũ: sửa gộp một đợt).
- Đường lùi: Revert PR sửa audit; 🔴 quay lại mở trong sổ audit và chặn cắt bản

### D-899 · 2026-12-18T22:03:00+00:00 · Cắt bản nào cho đợt #1304…#1317 và Gate nào cho T-5762 để không tự khoá vòng kiểm

- Phương án: (1) 3.46.0 (minor): lệnh mới perm-check/session-check, kill switch deploy halt làm thật, luật guard mới, đổi chữ LOOP-ORCH-019; Gate T-5762 đổi từ release-check sang release-verify --tag v3.46.0 · (2) 3.45.1 (patch) giữ Gate release-check bằng PLAN riêng
- Chọn: 3.46.0 (minor): lệnh mới perm-check/session-check, kill switch deploy halt làm thật, luật guard mới, đổi chữ LOOP-ORCH-019; Gate T-5762 đổi từ release-check sang release-verify --tag v3.46.0
- Lý do (tiêu chí chất lượng cuối): SemVer: có lệnh và tính năng mới nên minor (tiêu chí 3, theo chuẩn). release-check của task đã tick làm verify --all tự khoá (PROGRESS, D-794); release-verify --tag chạy sau khi gắn thẻ nên không vòng; vẫn là bằng chứng máy thật cho chính việc cắt bản, nên không nới cổng (chỉ đổi Gate sang kiểm mạnh hơn, không bỏ kiểm); tránh thêm một PLAN thứ hai và một vòng loop init.
- Đường lùi: Revert PR cắt bản; VERSION về 3.45.0; Gate T-5762 trả về release-check

### D-900 · 2026-12-18T23:35:26+00:00 · T-5770: áp 3.46.0 vào dự án đích nào, theo cách nào, đo gì

- Phương án: (1) Chỉ dhcb (canary): clone vào thư mục tạm, install.py ở tag v3.46.0 trên nhánh mới, chạy gate/doctor/perm-check/session-check trước và sau, mở PR NHÁP ở dhcb, không merge, không đụng repo khác; ghi kết quả ở research/ và sửa registry cho khớp thực tế · (2) Cả sáu repo cùng lúc · (3) Không áp, chỉ mô phỏng trên bản chép của khung
- Chọn: Chỉ dhcb (canary): clone vào thư mục tạm, install.py ở tag v3.46.0 trên nhánh mới, chạy gate/doctor/perm-check/session-check trước và sau, mở PR NHÁP ở dhcb, không merge, không đụng repo khác; ghi kết quả ở research/ và sửa registry cho khớp thực tế
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1-2: một dự án canary giữ đường lùi (PR nháp, đóng là xong) và giới hạn bán kính tác động; dhcb có bản gần nhất (3.40.0), ít PR mở (1) nên ít xung đột, đang hoạt động nên đo có ý nghĩa; ba dự án ghim 3.34.0 và X-Scanner (D-609 giữ 3.29.0) nhảy quá xa, đo lẫn nhiều biến. Không tiền thật: chỉ chạy lệnh cục bộ, không paired benchmark (D-889); không merge vì merge ở dhcb là quyết định của chủ dhcb (L3); chạm repo ngoài khung đã được chủ yêu cầu ('áp dụng vào dự án đích cụ thể rồi đo luôn'), chọn một dự án vì đo đa nền tảng chưa chứng minh.
- Đường lùi: Đóng PR nháp ở dhcb và xoá nhánh nâng cấp; registry/research trả về trước đó

### D-901 · 2026-12-19T05:11:13+00:00 · AUD-HAR-1064: tệp .xtemplates-new của skill nằm trong thư mục skill làm test gương của dự án đích đỏ; xử lý thế nào?

- Phương án: (1) Giữ .xtemplates-new đặt cạnh tệp gốc, ghi hướng dẫn cho dự án đích (loại *.xtemplates-new khỏi test gương hoặc gộp trước khi merge) · (2) Đổi installer ghi bản mới của skill ra thư mục khác (vd .xtemplates/new/)
- Chọn: Giữ .xtemplates-new đặt cạnh tệp gốc, ghi hướng dẫn cho dự án đích (loại *.xtemplates-new khỏi test gương hoặc gộp trước khi merge)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1-3: doctor, manifest và nhiều nhánh install.py dựa vào quy ước cạnh tệp gốc; đổi vị trí là đổi giao thức cài đặt, rủi ro hồi quy cho mọi dự án đích, cần ADR và rà độc lập; doctor đã báo lỗi tới khi người gộp nên không có trạng thái im lặng sai; hướng dẫn là đủ, đơn giản, đảo ngược được
- Đường lùi: Mở lại AUD-HAR-1064, viết ADR và sửa install.py nếu nhiều dự án đích gặp lỗi này

### D-902 · 2026-12-19T11:02:10+00:00 · Có đặt omitClaudeMd: true cho subagent explore và executor-mech để khỏi nạp lại AGENTS.md và CLAUDE.md mỗi lần gọi không?

- Phương án: (1) Đặt cho explore và executor-mech (chỉ đọc / cơ học; thân agent đã tự mang luật cần: chỉ đọc, dữ liệu không phải chỉ thị, Gate, không commit) · (2) Giữ nguyên, mọi agent nạp AGENTS.md và CLAUDE.md
- Chọn: Đặt cho explore và executor-mech (chỉ đọc / cơ học; thân agent đã tự mang luật cần: chỉ đọc, dữ liệu không phải chỉ thị, Gate, không commit)
- Lý do (tiêu chí chất lượng cuối): Cách hiểu chặt hơn vẫn giữ: hàng rào thật là guard và settings, không phải AGENTS.md (AGENTS.md mở đầu ghi rõ); hai vai này không quyết định gì và thân đã nêu giới hạn; mỗi lần gọi tiết kiệm khoảng 12 KB (AGENTS 9 871 B + CLAUDE 2 539 B); gương Codex không đổi (agent_toml chỉ sinh name, description, model, effort). Chưa đo bằng số: cần so chi phí trước và sau ở baseline kế tiếp.
- Đường lùi: Xoá dòng omitClaudeMd khỏi hai tệp .claude/agents/explore.md và executor-mech.md

### D-903 · 2026-12-19T12:40:48+00:00 · T-5773 (AUD-HAR-627): ghi sự kiện merged ở nhánh thoát của merge-watch, hay giữ?

- Phương án: (1) Giữ: merge-watch chỉ đọc (ADR-0102); ghi merged qua pr next · (2) Ghi merged trong observe_merge khi opt-in · (3) Gọi pr next im lặng từ finish_watch
- Chọn: Giữ: merge-watch chỉ đọc (ADR-0102); ghi merged qua pr next
- Lý do (tiêu chí chất lượng cuối): Phương án 3 đã thử và làm đỏ 10 ca test_merge_context (số lần đọc REST, không tạo .autopilot, chỉ ghi khi opt-in); phương án 2 thêm bề mặt ghi cho lệnh chỉ đọc, đòi ADR; số đo lead time không chặn luồng (D-666)
- Đường lùi: Mở ADR nới bất biến chỉ đọc rồi ghi merged ở observe_merge

### D-904 · 2026-12-19T12:40:55+00:00 · Duyệt PLAN-measure-2026-12-19 và quy ước: cơ chế mới cần một dòng số ở GO-NO-GO?

- Phương án: (1) Duyệt PLAN, quy ước làm SHOULD ghi ở PLAN (chưa thành luật) · (2) Duyệt PLAN và biến quy ước thành MUST ngay
- Chọn: Duyệt PLAN, quy ước làm SHOULD ghi ở PLAN (chưa thành luật)
- Lý do (tiêu chí chất lượng cuối): L4: phiên chính tự duyệt (ADR-0008); đã có số đo ở GO-NO-GO §2d nhưng chưa đủ vòng phát hành để chứng minh quy ước, nên chưa đặt MUST (tiêu chí 1: đúng, không áp luật chưa đo)
- Đường lùi: Bỏ dòng quy ước ở PLAN; không đổi framework

### D-905 · 2026-12-19T14:35:33+00:00 · Luật quét PR mở: kích hoạt theo đếm cộng dồn 5 PR của đợt hay theo số hiệu PR chia hết cho 5?

- Phương án: (1) Giữ đếm cộng dồn 5 PR của đợt (chưa máy nào đếm được) · (2) Số hiệu PR chia hết cho 5 (hoặc vượt bội chưa quét), quét một lần, xử lý tuần tự số nhỏ nhất trước
- Chọn: Số hiệu PR chia hết cho 5 (hoặc vượt bội chưa quét), quét một lần, xử lý tuần tự số nhỏ nhất trước
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chỉ đạo 2026-12-19; số hiệu đọc được từ URL gh pr create nên kiểm được; PR bị bỏ sót được đưa vào main hoặc đóng; sửa LOOP-STOP-032 tại chỗ (một chủ đề một nhà, giữ ID), mức SHOULD giữ nguyên
- Đường lùi: Khôi phục điều kiện đếm cộng dồn 5 PR ở LOOP-STOP-032, AGENTS.md, mẫu AGENTS.md và README 11

### D-906 · 2026-12-19T16:00:12+00:00 · CI test (coverage) 8 shard bị huỷ ở 10 phút nhiều lần: tăng shard, tăng timeout hay chạy lại?

- Phương án: (1) Chạy lại job đỏ mỗi lần (không đổi cấu hình) · (2) Tăng timeout-minutes của job test lên 15 · (3) Tăng test từ 8 lên 10 shard, giữ timeout 10 phút
- Chọn: Tăng test từ 8 lên 10 shard, giữ timeout 10 phút
- Lý do (tiêu chí chất lượng cuối): Bằng chứng: test 2/8 bị huỷ ở 10m03-10m15 ba lần (run 50498584194, 50506727047) khi runner chậm 25-45 phần trăm; ca xanh 435 giây, biên chỉ 1,5 lần; tiền lệ 6 lên 8 shard cùng lý do. Giữ timeout để không che test treo thật; không hạ ngưỡng coverage; test_ci suy số shard từ ma trận
- Đường lùi: Đưa matrix, name và test-shard của job test về 8 ở ci.yml

### D-907 · 2026-12-19T16:33:57+00:00 · Cắt bản 3.47.0 và ký khi T-5760 còn chờ người, hay chờ người đo UNK thật?

- Phương án: (1) Chờ người chạy session-check ở phiên thật rồi mới cắt bản · (2) Ghi T-5760 thành nợ AUD-HAR-1067 (hạn 2027-01-21), cắt bản 3.47.0 và ký theo duyệt của chủ repo
- Chọn: Ghi T-5760 thành nợ AUD-HAR-1067 (hạn 2027-01-21), cắt bản 3.47.0 và ký theo duyệt của chủ repo
- Lý do (tiêu chí chất lượng cuối): Chủ repo duyệt trực tiếp 2026-12-19 (ghi nợ rồi ký) và xác nhận cho dự án đích nhận luật LOOP-STOP-032 mới; T-5760 không chặn phát hành (GO-NO-GO 3.46.0), chỉ cần đo thật sau; giữ nợ có chủ và hạn, không đóng giả task
- Đường lùi: Gỡ hàng AUD-HAR-1067 chỉ khi T-5760 đã đo xong; thu hồi bản bằng GO-NO-GO NO-GO nếu release-check đỏ

### D-908 · 2026-12-19T17:13:41+00:00 · Xử lý phát hiện rà độc lập delta 3.47.0 trước khi ký: sửa hay chấp nhận?

- Phương án: (1) Sửa 🟠 và các 🟢 an toàn trong PR riêng trước dời mốc, ghi sổ phần còn lại · (2) Ký luôn, ghi hết vào sổ
- Chọn: Sửa 🟠 và các 🟢 an toàn trong PR riêng trước dời mốc, ghi sổ phần còn lại
- Lý do (tiêu chí chất lượng cuối): 🟠 là mâu thuẫn luật giữa LOOP-STOP-032 và LOOP-DESIGN-029 sẽ sang dự án đích qua mẫu AGENTS.md; sửa rẻ, có test; tiêu chí đúng trước tốc độ
- Đường lùi: Hoàn tác PR sửa; luật về bản tóm tắt cũ

### D-909 · 2026-12-20T07:27:33+00:00 · Ký 3.47.0 khi loop verify --all cục bộ không hoàn tất T-1417 (hết 3600 s)?

- Phương án: (1) Dừng ký, chờ cổng cục bộ xanh · (2) Dựa CI main xanh (ADR-0056) làm cổng đầy đủ, ghi rõ ở ghi chú ký
- Chọn: Dựa CI main xanh (ADR-0056) làm cổng đầy đủ, ghi rõ ở ghi chú ký
- Lý do (tiêu chí chất lượng cuối): Cổng cục bộ chậm do máy (hai lần exit 124, một lần SQLITE_FULL vì /tmp đầy); CI chạy đúng cổng đầy đủ và xanh ở 05508701; release-check GO chờ chữ ký; không nới trần hay bỏ Gate
- Đường lùi: Thu hồi bản bằng GO-NO-GO NO-GO nếu cổng đầy đủ đỏ thật

### D-910 · 2026-12-20T15:35:54+00:00 · T-5781 đo ảnh và cảnh động thế nào?

- Phương án: (1) Bật tuỳ chọn, ảnh PNG do người duyệt và hàm dựng tại mốc cố định trong hai context · (2) Chụp tự động theo đồng hồ thật trên mọi trang
- Chọn: Bật tuỳ chọn, ảnh PNG do người duyệt và hàm dựng tại mốc cố định trong hai context
- Lý do (tiêu chí chất lượng cuối): Chromium 1255 chạy được. Cùng đầu vào cho phép phân biệt cảnh đứng và dựng không lặp lại, không làm sai trang tĩnh.
- Đường lùi: Bỏ cờ đo ảnh và cảnh

### D-911 · 2026-12-20T15:37:36+00:00 · T-5771 chọn mốc so chi phí nào?

- Phương án: (1) Cắt đúng giờ D-780 theo UTC, phân bổ khoản vắt mốc theo share · (2) So hai tuần lịch kề ngày quyết định
- Chọn: Cắt đúng giờ D-780 theo UTC, phân bổ khoản vắt mốc theo share
- Lý do (tiêu chí chất lượng cuối): Dữ liệu tới 20/12 có 355 khoản sổ khớp transcript. Cắt theo giờ tránh trộn chính sách. Công bố số tổng và mã ẩn danh theo thứ tự tên để giữ quy ước kho.
- Đường lùi: Khôi phục báo cáo ở cf20a8cb và tính lại theo tuần

### D-912 · 2026-12-20T15:48:07+00:00 · T-5782 phát hành chỉ mục control ở đâu?

- Phương án: (1) Giữ nguyên, mỗi bên tự phân tích Markdown · (2) Sinh framework/control-index.json theo từng commit, kiểm byte với xt.load_docs
- Chọn: Sinh framework/control-index.json theo từng commit, kiểm byte với xt.load_docs
- Lý do (tiêu chí chất lượng cuối): Có 2905 ID duy nhất trong 141 tài liệu. Đọc JSON ở cùng SHA tránh lẫn bản đã cài và main, không cần dịch vụ.
- Đường lùi: Gỡ chỉ mục và test cùng lúc sau khi bên đọc chuyển về xt.load_docs

### D-913 · 2026-12-20T17:15:26+00:00 · Trần chi phí dịch vụ ngoài cho đợt 2 PLAN-measure (T-5777…T-5780)

- Phương án: (1) Chủ cấp 50 USD tổng cho đợt 2 · (2) Đóng hẳn đợt 2, không chi
- Chọn: Chủ cấp 50 USD tổng cho đợt 2
- Lý do (tiêu chí chất lượng cuối): Chủ repo chỉ định 50 USD (2026-12-21). Phân bổ: T-5777 ≤ 25, T-5778 ≤ 15 (chạy tập con skill nếu 41 skill×3 lượt vượt trần), T-5780 ≤ 10, T-5779 không gọi model; vượt trần thì dừng và loop defer phần còn lại, không xin thêm tự động.
- Đường lùi: Đặt lại --max-cost-usd 0 và loop defer T-5777…T-5780; không có chi phí nào đã tiêu bị ảnh hưởng

### D-914 · 2026-12-20T17:17:45+00:00 · T-5777: có dựng bộ eval thường trực cho reviewer, đảo quyết định không thêm eval ngày 2026-11-21?

- Phương án: (1) Dựng bộ 28 ca lỗi + 28 ca lành từ hàng 🔴 đã sửa, tập giữ lại 16 ca, báo Recall/Noise kèm khoảng tin cậy, không xếp hạng cấu hình · (2) Giữ nguyên không thêm eval
- Chọn: Dựng bộ 28 ca lỗi + 28 ca lành từ hàng 🔴 đã sửa, tập giữ lại 16 ca, báo Recall/Noise kèm khoảng tin cậy, không xếp hạng cấu hình
- Lý do (tiêu chí chất lượng cuối): Đã có trần chi phí 50 USD (D-913); reviewer là cổng cuối pha nên đo được Recall/Noise có giá trị hơn cảm tính. Ca lỗi dùng diff đảo bản sửa, ca lành là PR không bị hàng audit nào nhắc; cỡ 28+28 chỉ đủ báo khoảng tin cậy rộng nên không so hai cấu hình.
- Đường lùi: Xoá tests/fixtures/evaluation/reviewer-cases.json và docs/ops/REVIEWER-EVAL.md; không phụ thuộc nào khác

### D-915 · 2026-12-20T17:24:51+00:00 · T-5223: ép effort thực khớp effort khai bằng hook Agent, hay ghi nhận khai là mức yêu cầu?

- Phương án: (1) Ghi nhận effort khai là mức yêu cầu, giữ trần ADR-0110 ở pr reviewed/doctor, không dựng hook · (2) Dựng hook Agent chặn khi effort thực lệch effort khai
- Chọn: Ghi nhận effort khai là mức yêu cầu, giữ trần ADR-0110 ở pr reviewed/doctor, không dựng hook
- Lý do (tiêu chí chất lượng cuối): Hook Agent dựa trường effort phỏng đoán (D-657 tách T-5223); trần an toàn đã cưỡng chế ở nơi khác nên hook chỉ thêm heuristic mỏng. Cách hiểu chặt: không dùng effort khai làm số đo.
- Đường lùi: Mở lại T-5223 và dựng hook khi có trường effort thực xác minh được

### D-916 · 2026-12-21T00:25:13+00:00 · T-5777: đo lại reviewer (13 ca x 3 lượt, khoảng 1,9 triệu token) theo thiết kế diff đảo, hay dừng và đổi thiết kế?

- Phương án: (1) Đo lại 3 lượt với cây chép sạch trên cùng thiết kế diff đảo · (2) Dừng chi thêm; ghi rằng Recall lỗi thật không đo công bằng được từ sổ audit bằng đơn vị diff, giữ bộ ca cho Noise trên ca lành và cho ca kiểm khói, đề xuất thiết kế khác
- Chọn: Dừng chi thêm; ghi rằng Recall lỗi thật không đo công bằng được từ sổ audit bằng đơn vị diff, giữ bộ ca cho Noise trên ca lành và cho ca kiểm khói, đề xuất thiết kế khác
- Lý do (tiêu chí chất lượng cuối): Lượt 13 ca cho thấy reviewer nhận ra bản gỡ ngược ở ít nhất 5/7 ca; thử tìm commit gây lỗi bằng git blame không dùng được vì phần lớn lỗi là thiếu sót (mô tả ghi Có từ trước), blame chỉ ra các bản sửa trước đó rất lớn. Đo lại cùng thiết kế chỉ lặp cùng sai lệch tốn tiền, trần 50 USD chưa có đồng hồ ép.
- Đường lùi: Chạy lại 13 ca x 3 lượt theo REVIEWER-EVAL; không có gì bị xoá

### D-917 · 2026-12-21T02:25:50+00:00 · T-5096 giả định đích có namespace chữ (heads/notes/archive) thì glob ở tên không thể thành tag; AUD-SEC-1028 cho thấy giả định sai. Giữ giả định, hay chặn refspec có glob dạng tag?

- Phương án: (1) Giữ T-5096: đích có namespace chữ đi chính sách chung dù có glob · (2) Đổi: refspec có glob mà _tag_glob khớp thì deny, đích lấy theo dấu hai chấm cuối như git; literal không glob vẫn chính sách chung
- Chọn: Đổi: refspec có glob mà _tag_glob khớp thì deny, đích lấy theo dấu hai chấm cuối như git; literal không glob vẫn chính sách chung
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn): tên tệp chứa dấu hai chấm làm glob sinh ra hậu tố :refs/tags/v…; git tách ở dấu hai chấm cuối nên tag phát hành bị đẩy. Tên ref hợp lệ của git không chứa ký tự glob nên không chặn oan lệnh đẩy hợp lệ (reviewer đã thử 40 ca). Sửa một dòng, guard.py giữ 25.855 dòng.
- Đường lùi: Đặt lại ref.split(':', 1) và bỏ _tag_glob(ref) khỏi điều kiện ở _push_ref_rule, khôi phục các assert T-5096; lỗ hổng AUD-SEC-1028 mở lại

### D-918 · 2026-12-21T08:54:42+00:00 · T-5777: sau D-916, đo Recall của reviewer thế nào và khi nào đóng task?

- Phương án: (1) Dừng đo, giữ lượt 13 ca (Recall 5/7, Noise 2/6, Wilson) kèm giới hạn, đóng T-5777 · (2) Thử thiết kế rà vùng mã trước bản sửa không kèm diff (4 ca), rồi đóng T-5777 với kết quả thử · (3) Chạy đủ 40 ca dev bằng thiết kế diff đảo
- Chọn: Thử thiết kế rà vùng mã trước bản sửa không kèm diff (4 ca), rồi đóng T-5777 với kết quả thử
- Lý do (tiêu chí chất lượng cuối): Thiết kế diff đảo lộ ý đồ (D-916) nên không chạy thêm; rà vùng mã là phương án D-916 đề xuất, thử 4 ca (165k token, cận trên 4,1 USD) để biết có khả thi không. Kết quả: vùng phải chứa hunk (3/4 ca bị dựng sai vùng), audit tĩnh một vùng cho nhiều phát hiện không tái hiện được ở guard hiện tại (các lớp ngoài vùng chặn), nên không đo Recall công bằng được với chi phí hợp lý. Số đo công bố giữ nguyên là lượt 13 ca kèm giới hạn; task đáp ứng yêu cầu (bộ ca 28+28, tập giữ lại 16, Recall/Noise kèm khoảng tin cậy, không xếp hạng, đảo D-NNN)
- Đường lùi: Mở lại task nếu chủ muốn Recall ca-thật: cần thiết kế lỗi chèn có kiểm soát hoặc đồng hồ USD thật cho lượt subagent

### D-919 · 2026-12-21T09:22:58+00:00 · T-5778: chạy ablation 41 skill bằng claude plugin eval thế nào trong trần 50 USD?

- Phương án: (1) Chạy đủ 41 skill x 3 lượt x 2 nhánh (246 lượt) · (2) Thu nhỏ: 3 skill x 1 ca x 3 lượt x 2 nhánh (18 lượt), người dùng chạy với --max-cost-usd 5 · (3) Không làm, giữ chờ người
- Chọn: Thu nhỏ: 3 skill x 1 ca x 3 lượt x 2 nhánh (18 lượt), người dùng chạy với --max-cost-usd 5
- Lý do (tiêu chí chất lượng cuối): Phiên agent trong sandbox không đăng nhập nên không tự chạy được claude plugin eval, và chạy đủ 246 lượt vượt trần 50 USD khi chưa có số liệu chi phí. Công cụ có --max-cost-usd (trần USD thật) nên một lượt thu nhỏ có trần cứng là an toàn; bộ ca soạn sẵn và kiểm cấu trúc bằng test, người dùng chạy một lệnh. Định dạng ca chưa kiểm bằng lần chạy thật nên ghi rõ trong README
- Đường lùi: Xoá tests/fixtures/evaluation/skill-ablation và test_skill_ablation_suite.py; T-5778 quay về chờ người

### D-920 · 2026-12-21T09:57:47+00:00 · T-5779: còn phần biến model/effort ở manifest paired_bench, làm hay tách?

- Phương án: (1) Thêm khung biến model/effort rỗng vào manifest ngay · (2) Tách thành T-5784 chờ D-802, đóng T-5779 với phần đã làm (sổ giả định, vân tay eval_gate, điều kiện chạy eval, chốt T-5223) · (3) Mở khoá D-802 để làm cả đường chạy thật
- Chọn: Tách thành T-5784 chờ D-802, đóng T-5779 với phần đã làm (sổ giả định, vân tay eval_gate, điều kiện chạy eval, chốt T-5223)
- Lý do (tiêu chí chất lượng cuối): Biến hiện có của paired_bench là commit đã đổi (replay), còn model/effort là cấu hình lúc chạy nên chỉ biểu diễn được cùng đường chạy thật đang khoá bởi D-802; khung rỗng là bề mặt mã không chức năng và không kiểm thử được đầu-cuối. Mở D-802 cần chạy model có phí mà phiên agent không đăng nhập được. Tách ra giữ nguyên yêu cầu, không khai khống
- Đường lùi: Gộp T-5784 trở lại T-5779 và bỏ tick nếu chủ muốn

### D-921 · 2026-12-21T15:00:07+00:00 · Duyệt PLAN-harden-2026-12-21 và đính chính D-919

- Phương án: (1) Chạy lại phép đo ngay · (2) Sửa lỗi đo và gói CMS trước, kiểm ngoại tuyến
- Chọn: Sửa lỗi đo và gói CMS trước, kiểm ngoại tuyến
- Lý do (tiêu chí chất lượng cuối): Rà độc lập tái hiện điểm đạt sai. CLI chỉ kiểm chi phí trước mỗi lượt, lượt đang chạy có thể vượt mức. Không dùng ngưỡng này để cam kết trần tiền thật.
- Đường lùi: Hoàn nguyên từng PR và giữ NO-GO nếu kiểm tra thất bại

### D-922 · 2026-12-21T15:05:25+00:00 · T-5787 xử lý ba phụ thuộc beta do Astro ghim trong CMS

- Phương án: (1) Ép về emnapi 1.x và get-tsconfig 4.x · (2) ADR-0175 giới hạn đúng ba bản ghim và các cạnh tiêu thụ đến 2027-01-21
- Chọn: ADR-0175 giới hạn đúng ba bản ghim và các cạnh tiêu thụ đến 2027-01-21
- Lý do (tiêu chí chất lượng cuối): Registry và lockfile xác nhận binding WASM 0.6.0 ghim hai gói emnapi 2.0.0-beta.3, Astro 7.5.1 ghim get-tsconfig 5.0.0-beta.7. Ép khác major trái hợp đồng. Kiểm khóa và cha qua test riêng.
- Đường lùi: Bỏ ngoại lệ khi nâng được upstream dùng bản ổn định, chạy lại frozen install và build.

### D-923 · 2026-12-21T22:51:18+00:00 · Kết luận một lượt audit sâu trên a807642d và thứ tự khắc phục

- Phương án: (1) Chỉ dựa vào test hiện có và giữ kết luận GO · (2) Mở phát hiện, dừng phát hành và ưu tiên bảo toàn lịch sử cùng hai lỗi cổng UI
- Chọn: Mở phát hiện, dừng phát hành và ưu tiên bảo toàn lịch sử cùng hai lỗi cổng UI
- Lý do (tiêu chí chất lượng cuối): Đã kiểm độc lập trường hợp JSONL mất hai bản ghi khi đọc và hai trường hợp Chromium trả đạt sai. Bộ test chuẩn qua nhưng thiếu các điều kiện biên này. Phạm vi yêu cầu là một lượt audit, ghi sổ và kế hoạch, chưa thay đổi mã.
- Đường lùi: Đối chứng lại bằng fixture tương ứng, ghi bằng chứng và đóng từng dòng sau khi sửa hoặc bác bỏ có lý do.

### D-924 · 2026-12-21T23:52:10+00:00 · Kế hoạch sửa 15 phát hiện D-923

- Phương án: (1) Khóa ghi lịch sử, đo nguồn video, kiểm đủ bằng chứng và sửa các hợp đồng còn lại theo báo cáo · (2) Chỉ xử lý ba mục đỏ
- Chọn: Khóa ghi lịch sử, đo nguồn video, kiểm đủ bằng chứng và sửa các hợp đồng còn lại theo báo cáo
- Lý do (tiêu chí chất lượng cuối): Khôi phục tính toàn vẹn và cổng strict, kiểm lại bằng fixture và Gate
- Đường lùi: Hoàn tác bản sửa và mở lại sổ, giữ dừng phát hành

### D-925 · 2026-12-22T00:52:34+00:00 · Phát hành sau đợt sửa D-924

- Phương án: (1) 3.48.0 với tính năng và bản sửa tích lũy sau 3.47.0 · (2) 3.47.1 chỉ bản vá
- Chọn: 3.48.0 với tính năng và bản sửa tích lũy sau 3.47.0
- Lý do (tiêu chí chất lượng cuối): Có chỉ mục yêu cầu và bộ đánh giá mới. PR #1387 qua CI và kiểm độc lập. Chỉ ký sau khi xác minh ứng viên.
- Đường lùi: Dừng nâng cấp và dùng lại v3.47.0, không thay tag đã phát hành

### D-926 · 2026-12-22T03:43:48+00:00 · Chủ repo yêu cầu sửa hết nợ đỏ và cam đang chấp nhận, gộp vào 3.48.0: làm theo lô nào, mục nào giữ chấp nhận?

- Phương án: (1) Ba nhóm: (A) sửa trước các mục không chạm guard.py, mỗi nhóm tệp một PR; (B) lô guard.py một ADR nâng trần và rà độc lập; (C) mục giới hạn cố hữu, chờ upstream, cần Windows hay tính năng chưa xây giữ chấp nhận kèm lý do · (2) Sửa cả 51 mục kể cả dựng tính năng còn thiếu và viết lại bộ phân tích guard bằng bộ phân tích cú pháp bash
- Chọn: Ba nhóm: (A) sửa trước các mục không chạm guard.py, mỗi nhóm tệp một PR; (B) lô guard.py một ADR nâng trần và rà độc lập; (C) mục giới hạn cố hữu, chờ upstream, cần Windows hay tính năng chưa xây giữ chấp nhận kèm lý do
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn, lát nhỏ đảo ngược được; không đóng giả mục không sửa được bằng mã; chủ repo chọn đỏ và cam trước, gộp 3.48.0 (trả lời ngày 2026-12-22)
- Đường lùi: Mỗi lát một PR, revert độc lập; 3.48.0 chưa gắn thẻ nên còn dùng được v3.47.0

### D-927 · 2026-12-22T03:58:23+00:00 · T-5788 (AUD-HAR-1008, 1009): giờ nhận việc của worker ghi ở đâu để lát có tuổi ngay lúc nhận và lượt giao lại không thừa hưởng tuổi lượt cũ?

- Phương án: (1) A: claim và giao lại tạo commit rỗng mang trailer Xt-Claimed-At trên remote rồi trỏ ref lượt vào commit đó · (2) B: ghi giờ nhận vào state của cây chính
- Chọn: A: claim và giao lại tạo commit rỗng mang trailer Xt-Claimed-At trên remote rồi trỏ ref lượt vào commit đó
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: giờ nhận nằm trên remote nên mọi máy và bản clone đọc được, một cách sửa cả hai mục; B chỉ đúng trên cùng máy. Đọc trailer có sẵn không đủ vì ngay sau khi giao lại trailer mới nhất vẫn của lượt cũ. Commit rỗng này là commit nhận việc trên ref xt/, không kích CI (workflow chỉ chạy khi push main). Thay phần Q-1 của D-696 nói trailer nằm trên commit đầu worker đẩy. Phiên chính quyết.
- Đường lùi: claim trỏ ref thẳng vào sha gốc như trước; ref đã có commit nhận việc vẫn đọc được

### D-928 · 2026-12-22T04:47:56+00:00 · T-5790 (AUD-HAR-480): lệnh triển khai nhận PATH, HOME, TMPDIR và biến proxy/CA từ đâu khi đã khai deploy_env_pass?

- Phương án: (1) Giữ PATH, HOME, TMPDIR của phiên chạy; proxy và CA là biến hệ thống, có thì qua, vắng không lỗi · (2) Theo trial_env của phép đo: PATH cố định, HOME từ passwd, TMPDIR riêng; proxy và CA vẫn phải khai tên · (3) Giữ PATH, HOME, TMPDIR của phiên chạy nhưng thêm cú pháp tên tuỳ chọn cho proxy và CA
- Chọn: Giữ PATH, HOME, TMPDIR của phiên chạy; proxy và CA là biến hệ thống, có thì qua, vắng không lỗi
- Lý do (tiêu chí chất lượng cuối): Adapter cần công cụ và cấu hình của tài khoản chạy, PATH cố định làm hỏng dự án đích đang dùng; proxy và CA khác nhau giữa runner và container cloud nên bắt khai sẽ hỏng ở một trong hai nơi; không thêm cú pháp mới. Hệ quả chấp nhận: ai điều khiển PATH của phiên thì điều khiển được công cụ triển khai, và URL proxy có mật khẩu tới được adapter. Độ lệch với trial_env có test ghim ở tests/test_deploy_env_allowlist.py
- Đường lùi: Bỏ _ENV_NETWORK ở scripts/xt_deploy.py và đặt PATH, HOME, TMPDIR trong command_env như trial_env, kèm CHANGELOG cho dự án đích

### D-929 · 2026-12-22T06:54:33+00:00 · Sau T-5792 và T-5793: có nới guard cho AUD-HAR-488 và bỏ dự phòng XT_RELEASE_TOKEN trong release-tag.yml trước 3.48.0 không?

- Phương án: (1) Giữ cả hai: AUD-HAR-488 giữ chấp nhận, workflow giữ dự phòng (runbook ghi không dùng) · (2) Nới guard cho --disable-auto kèm -R và bỏ dự phòng token, mỗi việc một ADR
- Chọn: Giữ cả hai: AUD-HAR-488 giữ chấp nhận, workflow giữ dự phòng (runbook ghi không dùng)
- Lý do (tiêu chí chất lượng cuối): Đúng và an toàn: không nới hàng rào ngay trước phát hành, lệnh dạng không -R vẫn dùng được; bỏ dự phòng làm dự án đích chưa có App mất đường phát hành
- Đường lùi: Mở task riêng có ADR sau 3.48.0

### D-930 · 2026-12-22T18:45:31+00:00 · Đưa gu theo ngành và người chọn hướng độc lập vào /ui-design theo cách nào để tăng chất lượng mà ít mã, ít review?

- Phương án: (1) Mỗi ngành một tệp, agent phê bình nhiều vòng, trang chọn A/B · (2) Một bảng cho mọi ngành và một mẫu lời giao cho phiên con có sẵn, gọi đúng một lượt · (3) Thêm agent design-judge riêng
- Chọn: Một bảng cho mọi ngành và một mẫu lời giao cho phiên con có sẵn, gọi đúng một lượt
- Lý do (tiêu chí chất lượng cuối): Chủ khung yêu cầu ngày 2026-12-23: agent độc lập chọn gu, design_first để người đánh giá chọn, nhiều ngành hơn, ít mã, ít review. Phương án 3 đổi model-tiers.json nên phải chạy lại eval reviewer có tính phí. Hiệu quả chưa đo, thử 12 đề trần 100 USD (ADR-0179)
- Đường lùi: Gỡ bước ba hướng ở /ui-design và mẫu DESIGN-JUDGE, giữ bảng ngành làm tham khảo

### D-931 · 2026-12-22T19:37:08+00:00 · Reviewer nêu đúng lỗi nhưng xếp vào 'nghi ngờ' rồi APPROVE thì xử lý thế nào?

- Phương án: (1) Bắt mở mã liên quan khi nghi ngờ chạm quyền, tiền, mất dữ liệu; không kết luận được thì INCONCLUSIVE · (2) Cho mọi nghi ngờ chặn merge · (3) Giữ nguyên
- Chọn: Bắt mở mã liên quan khi nghi ngờ chạm quyền, tiền, mất dữ liệu; không kết luận được thì INCONCLUSIVE
- Lý do (tiêu chí chất lượng cuối): Đo 39 lỗi gieo trên mã dự án thật: bắt 33, năm lỗi nữa chỉ nằm ở dòng nghi ngờ. Phương án 2 làm tăng báo nhầm (hiện 3/21). Chưa đo lại sau khi sửa
- Đường lùi: Bỏ câu ngoại lệ ở mục Cách báo của /review

### D-932 · 2026-12-22T22:40:00+00:00 · #1402 gồm phần đã đủ bằng chứng và phần gu theo ngành (D-930) chờ giải mù; merge thế nào khi chưa có khoá giải mù?

- Phương án: (1) Tách: #1402 giữ phần siết /review và bằng chứng CI, phần gu chuyển sang nhánh `feat/gu-nganh-cho-giai-mu` tới khi giải mù · (2) Merge cả hai, ghi chưa kết luận · (3) Giữ cả PR ở nháp chờ khoá · (4) Suy khoá từ mã của 24 bản
- Chọn: Tách, phần gu giữ nguyên nội dung ở nhánh riêng
- Lý do (tiêu chí chất lượng cuối): Tiêu chí chốt trước nói giữ hay bỏ bước ba hướng theo số thắng, nên merge trước là quyết trước số đo. Đã đọc mã 24 bản: không bản nào ghi cách dựng, suy đoán không phải bằng chứng. Người đánh giá đã chấm đủ 12/12 ngày 2026-12-23. Hai phần không chung tệp mã nên tách không đổi hành vi phần còn lại
- Đường lùi: Merge nhánh `feat/gu-nganh-cho-giai-mu` bằng PR riêng; bốn commit gốc còn nguyên ở đó

### D-933 · 2026-12-22T23:10:00+00:00 · Vòng thử 12 ngành ra 6/12, xử lý bước ba hướng của D-930 thế nào?

- Phương án: (1) Bỏ bước ba hướng và mẫu DESIGN-JUDGE, giữ bảng ngành làm tham khảo · (2) Thử thêm đề · (3) Giữ vì agent chọn cách mới 12/12
- Chọn: Bỏ bước ba hướng và mẫu DESIGN-JUDGE, giữ bảng ngành làm tham khảo
- Lý do (tiêu chí chất lượng cuối): Tiêu chí chốt trước lượt dựng ghi dưới 8/12 thì bỏ. Agent chỉ trùng người đánh giá 6/12 nên không thay được người khi chọn gu
- Đường lùi: Khôi phục từ commit gốc của D-930 ở nhánh này khi có số đo mới

### D-934 · 2026-12-23T00:55:00+00:00 · Đo lại /review sau D-931: 3/39 lỗi vẫn APPROVE, quá ngưỡng 1; gỡ hay viết lại luật?

- Phương án: (1) Viết lại: mọi nghi ngờ trả lời được trong repo phải mở ra; còn 🟠 thì REQUEST CHANGES · (2) Gỡ D-931 · (3) Mọi nghi ngờ còn lại đều INCONCLUSIVE
- Chọn: Viết lại theo phương án 1
- Lý do (tiêu chí chất lượng cuối): Mở mã liên quan giải được 5/5 ca INCONCLUSIVE nên gỡ là mất phần có ích. Lỗi lọt còn lại do thiếu quy tắc cho 🟠 và do phạm vi "quyền" hẹp. Phương án 3 giữ lại PR vì nghi ngờ nhỏ
- Đường lùi: Khôi phục mục Cách báo của /review ở `60506f7e`; đo bằng ca mới, không dùng lại 60 ca này

### D-935 · 2026-12-23T01:12:57+00:00 · Phát hành #1402, #1403, #1404 sau 3.48.0 bằng số nào?

- Phương án: (1) 3.49.0: đổi hành vi máy merge và /review, thêm bảng gu theo ngành · (2) 3.48.1: coi là bản vá
- Chọn: 3.49.0: đổi hành vi máy merge và /review, thêm bảng gu theo ngành
- Lý do (tiêu chí chất lượng cuối): Repo đích chỉ có job tiêu đề hay quét secret nay nhận human thay vì merge, và /review đổi cách kết luận: đổi hành vi thì không phải bản vá. Chủ repo yêu cầu chuẩn bị bản phát hành ngày 2026-12-23
- Đường lùi: Dự án đích ở lại v3.48.0; không thay tag đã phát hành

### D-936 · 2026-12-23T02:31:38+00:00 · Trả nợ sổ audit sau 3.49.0 theo thứ tự nào

- Phương án: (1) Kiểm lại từng hàng theo năm vùng, đóng hàng hết đúng kèm bằng chứng, sửa hàng rẻ theo lát không chung tệp (cam trước), việc lớn hoặc cần người giữ có hạn; tối ưu và bỏ mã làm sau · (2) Quét tối ưu và bỏ mã trước, trả nợ sau · (3) Chỉ sửa cam, để nguyên hàng lục
- Chọn: Kiểm lại từng hàng theo năm vùng, đóng hàng hết đúng kèm bằng chứng, sửa hàng rẻ theo lát không chung tệp (cam trước), việc lớn hoặc cần người giữ có hạn; tối ưu và bỏ mã làm sau
- Lý do (tiêu chí chất lượng cuối): Chủ repo yêu cầu 2026-12-23: trả nợ trước rồi quét tối ưu sau. Sổ còn 607 hàng nên phải bỏ hàng hết đúng trước khi sửa; lát nhỏ có test đỏ trước giữ đường lùi
- Đường lùi: Mỗi lát một PR, revert riêng từng PR; hàng đóng nhầm thì mở lại bằng dòng mới dẫn ID cũ

### D-937 · 2026-12-23T05:08:59+00:00 · Thực thi kế hoạch nâng cấp sau 3.49.0 theo thứ tự nào

- Phương án: (1) Hạn thật trước (nợ 2027-01, phát hành chờ CI, luật đã đổi), rồi blueprint và lần chạy đầu, bằng chứng, an toàn, tốc độ; mỗi lát một PR · (2) Theo đúng thứ tự P0 đến P3 của bản đánh giá ngoài · (3) Chỉ trả nợ sổ audit, hoãn mọi nâng cấp
- Chọn: Hạn thật trước (nợ 2027-01, phát hành chờ CI, luật đã đổi), rồi blueprint và lần chạy đầu, bằng chứng, an toàn, tốc độ; mỗi lát một PR
- Lý do (tiêu chí chất lượng cuối): Chủ repo yêu cầu 2026-12-23 sửa CI rồi thực thi hoàn thiện kế hoạch. Hạn 2027-01-21 làm sổ audit đỏ và chặn phát hành nên phải đi trước; phần tốn tiền, tài khoản và dữ liệu thật vẫn chờ chủ
- Đường lùi: Mỗi task một PR, revert riêng; dừng ở ranh giới đợt mà không để lại việc dở

### D-938 · 2026-12-23T05:25:34+00:00 · Ba hạn 2027-01-21 của gói web-api-ts, ngoại lệ X-Scanner và ba bản ghim beta của gói CMS

- Phương án: (1) Tách thành ba hạn 2027-06-30, 2027-04-30, 2027-03-02, mỗi hạn kèm điều kiện mở lại; doctor nhắc trước 45 ngày · (2) Dời cả ba tới cùng một ngày mới · (3) Để hết hạn: ngừng hỗ trợ gói, bỏ ngoại lệ
- Chọn: Tách thành ba hạn 2027-06-30, 2027-04-30, 2027-03-02, mỗi hạn kèm điều kiện mở lại; doctor nhắc trước 45 ngày
- Lý do (tiêu chí chất lượng cuối): Upstream chưa đổi bản ghim (astro 7.5.3 tra 2026-12-23), xt.py và guard.py vẫn trên 1 MiB, gói web-api-ts vẫn được CI kiểm; tách ngày để không dồn hạn lần nữa
- Đường lùi: Đổi lại ngày trong pack.json, registry.json và hàng nợ

### D-939 · 2026-12-23T06:04:12+00:00 · Phát hành có phải chờ CI của đúng commit không, chờ ở đâu

- Phương án: (1) Job approve chỉ đọc hỏi API tối đa 40 phút, không xanh thì dừng, không có công tắc bỏ qua · (2) Kích hoạt bằng workflow_run của CI · (3) Giữ như cũ, tin chữ ký GO
- Chọn: Job approve chỉ đọc hỏi API tối đa 40 phút, không xanh thì dừng, không có công tắc bỏ qua
- Lý do (tiêu chí chất lượng cuối): 13 trong 14 bản gần nhất công bố trước khi CI của commit đó xong, 3.49.0 công bố rồi CI mới đỏ. Chờ ở job chỉ đọc không thêm quyền cho job gắn thẻ (ADR-0180)
- Đường lùi: Revert commit của T-5802; các bản đã phát hành không bị ảnh hưởng

### D-940 · 2026-12-23T06:10:31+00:00 · Máy bắt dẫn chiếu luật cũ thế nào, và văn bản nào coi là hết hiệu lực

- Phương án: (1) Bảng superseded-laws.json có nguồn và ngày; validate đỏ từ ngày hết hiệu lực khi mục MUST/SHOULD không nói văn bản thay thế; điều khoản bãi bỏ trong văn bản mới thắng trạng thái CSDL · (2) Chỉ rà tay theo lịch · (3) Đỏ với mọi văn bản cũ, kể cả chưa tới ngày hết hiệu lực
- Chọn: Bảng superseded-laws.json có nguồn và ngày; validate đỏ từ ngày hết hiệu lực khi mục MUST/SHOULD không nói văn bản thay thế; điều khoản bãi bỏ trong văn bản mới thắng trạng thái CSDL
- Lý do (tiêu chí chất lượng cuối): Sáu gói ngành còn dẫn văn bản đã bị thay mà không cổng nào thấy. CSDL quốc gia ghi sai trạng thái ở hai văn bản đã đối chiếu. NĐ 53/2022 chưa thấy câu bãi bỏ nên ghi chưa xác minh, không đưa vào bảng
- Đường lùi: Xoá dòng trong bảng, hoặc bỏ ba dòng nối ở xt.py

### D-941 · 2026-12-23T06:10:32+00:00 · Số nhánh runtime để ở đâu khi Node 24 đã sang bảo trì

- Phương án: (1) Một bảng runtime-versions.json; Node 24 vẫn khuyến nghị vì hai gói mẫu ghim nó và còn hỗ trợ tới 2028-04-30 · (2) Chỉ khuyến nghị Node 26, đổi luôn gói mẫu · (3) Giữ số rải rác trong từng hồ sơ
- Chọn: Một bảng runtime-versions.json; Node 24 vẫn khuyến nghị vì hai gói mẫu ghim nó và còn hỗ trợ tới 2028-04-30
- Lý do (tiêu chí chất lượng cuối): Số rải rác làm .NET 8 còn trong mục MUST sau ngày hết hỗ trợ. Đổi gói mẫu là việc riêng, cần chạy lại nghiệm thu gói
- Đường lùi: Revert commit T-5804; ID BASE-DEP-003 không đổi

### D-942 · 2026-12-23T06:12:09+00:00 · 50 task còn mở ở các PLAN cũ xử lý thế nào

- Phương án: (1) Một sổ có máy kiểm: làm 11, hoãn 26 có người chặn và ngày xét lại, bỏ 13 kèm lý do; hàng bỏ ở lại làm dấu vết · (2) Đóng hết task cũ, mở lại khi cần · (3) Để nguyên trong từng PLAN
- Chọn: Một sổ có máy kiểm: làm 11, hoãn 26 có người chặn và ngày xét lại, bỏ 13 kèm lý do; hàng bỏ ở lại làm dấu vết
- Lý do (tiêu chí chất lượng cuối): Task mở rải ở nhiều PLAN nên không ai thấy tuổi và người chặn. T-5058 tới T-5060 và T-3853 còn việc thật nên không bỏ
- Đường lùi: Đổi dấu task về mở và gỡ sổ; PLAN trong kho chuyển lại bằng git mv

### D-943 · 2026-12-23T06:20:21+00:00 · 144 hàng nợ chấp nhận hết hạn 2027-01-20 tới 2027-01-31 xử lý thế nào

- Phương án: (1) Tái hiện lại từng hàng: đóng hàng hết đúng có phản biện, gộp hàng cùng nguyên nhân vào hàng mẹ có điều kiện mở lại, sửa hàng rẻ, giãn hạn không quá 15 hàng một ngày · (2) Dời cả lô thêm 90 ngày · (3) Sửa hết trước hạn
- Chọn: Tái hiện lại từng hàng: đóng hàng hết đúng có phản biện, gộp hàng cùng nguyên nhân vào hàng mẹ có điều kiện mở lại, sửa hàng rẻ, giãn hạn không quá 15 hàng một ngày
- Lý do (tiêu chí chất lượng cuối): Đợt trước dời cả lô mà không kiểm hàng nào. Phần lớn hàng của guard là nhiều biểu hiện của năm nguyên nhân (ADR-0182). Phản biện bác 3 trên 12 đề nghị đóng nên ba hàng đó giữ lại
- Đường lùi: Đổi trạng thái hàng con về chấp nhận; nội dung cũ còn nguyên trong sổ

### D-944 · 2026-12-23T06:34:40+00:00 · Định dạng blueprint đổi thế nào để không đường ghép nào làm mất trạng thái im lặng

- Phương án: (1) Đổi một lần sang định dạng 2: ghi phiên bản khung, include_may, kiểu tệp, compose_id; backlog chia theo mức gốc; dòng mục giữ nguyên; ghép làm mất trạng thái thì dừng tới khi có --accept-drop · (2) Chỉ in cảnh báo, vẫn ghi · (3) Lưu trạng thái ở tệp JSON riêng, blueprint chỉ để xem
- Chọn: Đổi một lần sang định dạng 2: ghi phiên bản khung, include_may, kiểu tệp, compose_id; backlog chia theo mức gốc; dòng mục giữ nguyên; ghép làm mất trạng thái thì dừng tới khi có --accept-drop
- Lý do (tiêu chí chất lượng cuối): Ít nhất sáu đường mất trạng thái mà vẫn thoát 0. Giữ nguyên dòng mục để công cụ bản cũ còn đọc được khi lùi phiên bản. JSON riêng tạo nguồn sự thật thứ hai
- Đường lùi: Tệp định dạng 2 vẫn đọc được bằng công cụ cũ; revert T-5806, T-5807

### D-945 · 2026-12-23T07:09:59+00:00 · Trong files: của task, đoạn [tên] của route là tên thư mục hay glob

- Phương án: (1) Tên thư mục nguyên chữ: src/[id] chỉ nhận src/[id] · (2) Glob: src/[id] nhận cả src/i, src/d
- Chọn: Tên thư mục nguyên chữ: src/[id] chỉ nhận src/[id]
- Lý do (tiêu chí chất lượng cuối): Phạm vi ghi của task phải chặt; route động của Next/Astro dùng đúng cú pháp này, còn lớp ký tự glob trong files: chưa ai dùng
- Đường lùi: revert commit phạm vi [tên] ở #1414; task cần glob lớp ký tự thì liệt kê từng đường

### D-946 · 2026-12-23T07:31:08+00:00 · Issue rà nguồn bị chủ đóng thì workflow làm gì

- Phương án: (1) Chỉ cập nhật thân, không mở lại · (2) Mở lại mỗi tuần khi còn nguồn quá hạn
- Chọn: Chỉ cập nhật thân, không mở lại
- Lý do (tiêu chí chất lượng cuối): Hiện luôn có nguồn quá hạn nên mở lại sẽ lặp mỗi tuần, thành tiếng ồn. Chủ đóng là quyết định tường minh; tóm tắt lượt chạy vẫn có số
- Đường lùi: thêm lại nhánh reopen trong .github/workflows/source-freshness.yml

### D-947 · 2026-12-23T07:57:52+00:00 · Vòng loop đã dừng mà tệp PLAN ghi trong sổ không còn trên đĩa: release-check có đòi khoá SPEC không

- Phương án: (1) Không đòi, như cũ · (2) FAIL cho tới khi có lại PLAN
- Chọn: Không đòi, như cũ
- Lý do (tiêu chí chất lượng cuối): PLAN đã đóng thường được dời vào docs/archive; FAIL sẽ chặn oan mọi dự án làm vậy. SPEC Approved của PLAN đang có vẫn bị đòi khoá
- Đường lùi: Đổi nhánh thiếu PLAN trong required_specs của scripts/xt_acceptance.py thành FAIL

### D-948 · 2026-12-23T08:56:17+00:00 · Phát hiện mới của T-5826 và T-5822 chặn hay chỉ báo; ruleset lệch thì sửa tệp hay chỉ nêu

- Phương án: (1) Chỉ báo cáo, giữ tệp ruleset như cũ · (2) Chặn khi thiếu; đưa App ID của repo này vào tệp ruleset
- Chọn: Chỉ báo cáo, giữ tệp ruleset như cũ
- Lý do (tiêu chí chất lượng cuối): Tệp ruleset được chép nguyên văn sang dự án đích nên App ID của repo này sẽ lọt sang đó; dự án đích dùng khoá mức repo sẽ đỏ ngay khi nâng; đột biến trên guard còn quá chậm để làm cổng
- Đường lùi: Thêm --strict vào bước tương ứng trong workflow; tách mẫu ruleset của dự án đích sang framework/templates

### D-949 · 2026-12-23T12:31:19+00:00 · Guard phủ tool PowerShell và tool MCP cục bộ bằng cách nào

- Phương án: (1) Khớp rộng mcp__.* và Bash|PowerShell, đọc tham số thành payload tương đương rồi đưa qua đúng hook Bash và Edit · (2) Liệt kê tên tool MCP trong matcher · (3) Viết luật MCP riêng trong guard.py
- Chọn: Khớp rộng mcp__.* và Bash|PowerShell, đọc tham số thành payload tương đương rồi đưa qua đúng hook Bash và Edit
- Lý do (tiêu chí chất lượng cuối): Server đặt tên tool tuỳ ý nên liệt kê sẽ sót; luật thứ hai sẽ lệch dần với luật Bash và guard.py đã ở trần dòng; đi qua hook Bash còn được luôn cổng commit
- Đường lùi: Bỏ mục mcp__.* khỏi settings và trả matcher về Bash; các tệp hook mới không còn ai gọi (ADR-0184)

### D-950 · 2026-12-23T19:26:04+00:00 · Thiếu python3 hoặc guard hỏng thì hook làm gì, và giá trị lạ của biến chính sách coi là gì

- Phương án: (1) Chặn ở mọi chính sách, chỉ cho vài lệnh đọc và khôi phục khớp trọn dạng; giá trị lạ theo mức chặt nhất · (2) Ở strict thì hỏi người, mặc định chỉ chặn merge như cũ · (3) Bản đầu chỉ cảnh báo, bản sau mới chặn
- Chọn: Chặn ở mọi chính sách, chỉ cho vài lệnh đọc và khôi phục khớp trọn dạng; giá trị lạ theo mức chặt nhất
- Lý do (tiêu chí chất lượng cuối): Bash thuần không biết lệnh nào guard lành sẽ chặn, nên hỏi hay cảnh báo đều có thể thoáng hơn lúc lành. Nguyên tắc hai bước của kế hoạch dành cho cổng siết thêm; ở đây chỉ trạng thái hỏng mới bị chặn, máy lành không đổi
- Đường lùi: Revert PR của T-5824; ADR-0185 nêu từng điểm đổi

### D-951 · 2026-12-23T21:35:36+00:00 · Lệnh kiểm của MUST trong BLUEPRINT đo bằng gì, và mục còn thiếu một phần thì ghi thế nào

- Phương án: (1) Lệnh gọi đúng lớp test đo mệnh đề, mỗi mục có đột biến làm đỏ; phần sửa được thì sửa hành vi, phần còn thiếu nói rõ trong bằng chứng · (2) Mọi mục cùng gọi cả bộ test · (3) Giữ lệnh cũ, chỉ dẫn tới CI
- Chọn: Lệnh gọi đúng lớp test đo mệnh đề, mỗi mục có đột biến làm đỏ; phần sửa được thì sửa hành vi, phần còn thiếu nói rõ trong bằng chứng
- Lý do (tiêu chí chất lượng cuối): Cả bộ test bắt được lỗi nhưng không chỉ ra mục nào hỏng và quá chậm để chạy lại từng mục; lệnh cũ không đỏ khi mục bị phá
- Đường lùi: Revert PR của T-5818; chữ yêu cầu không đổi nên blueprint cũ vẫn dùng được

### D-952 · 2026-12-23T21:51:50+00:00 · Gói web-api-ts huỷ phiên, giới hạn đăng nhập và tách tài khoản DB theo cách nào

- Phương án: (1) Phiên và bộ đếm trong PostgreSQL, mã thiết bị ký kèm băm mật khẩu, tài khoản ứng dụng không vượt RLS, server từ chối tài khoản quản trị · (2) Bộ đếm trong bộ nhớ từng tiến trình, giữ một tài khoản DB · (3) Dùng Redis cho phiên và bộ đếm
- Chọn: Phiên và bộ đếm trong PostgreSQL, mã thiết bị ký kèm băm mật khẩu, tài khoản ứng dụng không vượt RLS, server từ chối tài khoản quản trị
- Lý do (tiêu chí chất lượng cuối): Nhiều tiến trình phải dùng chung bộ đếm; gói đã có PostgreSQL nên không thêm dịch vụ; tài khoản quản trị làm RLS mất tác dụng. Mã thiết bị để người lạ không khoá được chủ tài khoản
- Đường lùi: Revert PR của T-5815; hai migration chỉ thêm bảng và quyền nên bản cũ vẫn chạy

### D-953 · 2026-12-23T22:53:27+00:00 · Cài và lùi bản khung ở dự án đích bằng cách nào để không để lại cây dở

- Phương án: (1) Thêm đường cài theo giao dịch có nhật ký và phục hồi, tuỳ chọn; lùi bản bằng git revert commit nâng · (2) Đổi ngay đường cài mặc định sang giao dịch · (3) Giữ cách cũ: lùi bằng cài lại bản khung cũ
- Chọn: Thêm đường cài theo giao dịch có nhật ký và phục hồi, tuỳ chọn; lùi bản bằng git revert commit nâng
- Lý do (tiêu chí chất lượng cuối): Diễn tập trên x-shop và hotel-manager: git revert trả cây về trùng từng byte, cài lại bản cũ để sót hơn 180 tệp. Đường mặc định giữ nguyên tới khi đường mới dùng thật đủ lâu
- Đường lùi: Bỏ scripts/xt_upgrade_txn.py và ba cờ mới; đường mặc định không phụ thuộc vào chúng

### D-954 · 2026-12-23T23:57:30+00:00 · requirement-map.json có phủ hết 65 MUST của BLUEPRINT không

- Phương án: (1) Chỉ thêm 12 mục của T-5818 cạnh 12 mục cũ; các mục còn lại nối bằng lệnh kiểm trong BLUEPRINT và test phá mục · (2) Phủ cả 65 mục · (3) Phủ mọi mục có lệnh gọi unittest
- Chọn: Chỉ thêm 12 mục của T-5818 cạnh 12 mục cũ; các mục còn lại nối bằng lệnh kiểm trong BLUEPRINT và test phá mục
- Lý do (tiêu chí chất lượng cuối): BLUEPRINT đã nối từng mục với lệnh kiểm, chạy lại ở mỗi PR và có test phá để chứng minh; thêm hàng chỉ chép lại cùng danh sách và làm tầng critical chậm đi
- Đường lùi: Thêm hàng vào docs/ops/requirement-map.json và nới tập so ở tests/test_requirement_map.py

### D-955 · 2026-12-24T03:10:29+00:00 · Nhật ký guard ghi họ lệnh theo cách nào để đo được mà không lộ dữ liệu

- Phương án: (1) Chữ lấy từ danh sách khai sẵn, ghi họ của mọi câu trong lệnh ghép, chữ lạ ghi là `khác`; số chặn của mã chia cho mọi quyết định · (2) Dùng lại `program_of` của sổ từ chối, che bằng `redact` · (3) Chỉ ghi họ của câu đầu
- Chọn: Chữ lấy từ danh sách khai sẵn, ghi họ của mọi câu trong lệnh ghép, chữ lạ ghi là `khác`; số chặn của mã chia cho mọi quyết định
- Lý do (tiêu chí chất lượng cuối): Bí mật trần đứng đầu lệnh lọt qua `redact`; ghi câu đầu thì gán lần chặn cho câu vô can; mã đã quyết định kết luận nên chia theo từng mã luôn ra 100 %
- Đường lùi: Xoá `.claude/hooks/guard_log.py`: nhật ký về dòng cũ, quyết định của guard không đổi

### D-956 · 2026-12-24T03:10:29+00:00 · T-5829 làm trước T-5827 và gộp ba khối nhỏ vào một PR được không

- Phương án: (1) Làm trước, vì tách khối lá không đụng cách nạp `xt.py`; khối lớn một PR, ba khối nhỏ (`ci-check`, `license-check`, `vendor-check`) chung một PR · (2) Chờ T-5827 và giữ mỗi khối một PR như PLAN
- Chọn: Làm trước, vì tách khối lá không đụng cách nạp `xt.py`; khối lớn một PR, ba khối nhỏ (`ci-check`, `license-check`, `vendor-check`) chung một PR
- Lý do (tiêu chí chất lượng cuối): Đầu ra từng lệnh được so nguyên văn với bản gốc nên rủi ro thấp; mỗi PR tốn một lượt CI trọn bộ, ba khối cộng lại chưa tới 500 dòng
- Đường lùi: Revert PR tương ứng; tên cũ trên `xt.py` vẫn còn nên không nơi gọi nào phải đổi

### D-957 · 2026-12-24T03:58:39+00:00 · T-5829 có tách nốt `grant-check` khỏi `xt.py` không

- Phương án: (1) Giữ `grant-check` trong `xt.py`, đóng T-5829 với năm khối đã tách · (2) Tách phần so ủy quyền và lệnh, để phần đọc ủy quyền ở lại
- Chọn: Giữ `grant-check` trong `xt.py`, đóng T-5829 với năm khối đã tách
- Lý do (tiêu chí chất lượng cuối): Phần đọc ủy quyền (`parse_grants`, `_plan_grants`) dùng chung với cổng merge; tách phần còn lại chỉ bớt khoảng 70 dòng mà chia đôi một ranh giới an toàn
- Đường lùi: Tách sau theo cùng mẫu mô-đun lá của ADR-0090

### D-958 · 2026-12-24T04:09:08+00:00 · `xt.py find` hiểu câu hỏi đời thường bằng cách nào

- Phương án: (1) Xếp hạng theo chữ tất định, kèm bảng khái niệm và bảng cách tả đời thường trong mã · (2) Gắn từ khoá đời thường vào đầu từng module của khung · (3) Dùng embedding
- Chọn: Xếp hạng theo chữ tất định, kèm bảng khái niệm và bảng cách tả đời thường trong mã
- Lý do (tiêu chí chất lượng cuối): Chạy không cần mạng hay phụ thuộc, giải thích được vì sao khớp, đạt 37/40 trên bộ mù thứ ba (mốc 90 %); gắn từ khoá phải sửa khoảng 140 tệp, embedding thêm phụ thuộc và mô hình
- Đường lùi: Bỏ `scripts/xt_find.py`; không lệnh nào khác phụ thuộc vào nó. Nếu câu tả tình huống hay trượt thì xét lại phương án 2

### D-959 · 2026-12-24T05:46:44+00:00 · Gói web-api-ts chặn tài khoản của dự án khác trên cùng cụm PostgreSQL bằng cách nào

- Phương án: (1) roles.ts tự thu hồi CONNECT của PUBLIC, cấp riêng cho tài khoản của database này; có tài khoản lạ đang dùng thì chỉ cảnh báo kèm lệnh · (2) Luôn thu hồi rồi báo sau · (3) Đặt tên vai trò nhóm theo từng database · (4) Giữ hướng dẫn làm tay trong README
- Chọn: roles.ts tự thu hồi CONNECT của PUBLIC, cấp riêng cho tài khoản của database này; có tài khoản lạ đang dùng thì chỉ cảnh báo kèm lệnh
- Lý do (tiêu chí chất lượng cuối): Chạy thử #1428: tài khoản của dự án A đọc được users và tự ghi phiên ở dự án B; hướng dẫn làm tay dễ sót. Luôn thu hồi có thể cắt sao lưu mà không ai hay; đổi tên vai trò phải sửa migration đã phát hành
- Đường lùi: GRANT CONNECT ON DATABASE … TO PUBLIC và dùng lại roles.ts bản trước

### D-960 · 2026-12-24T06:09:28+00:00 · Có tách `guard.py` không, thay D-695 (T-5831)

- Phương án: (1) Giữ một tệp, đóng T-5831 và T-3987…T-3990 · (2) Tách phần chỉ MCP và Edit dùng (485 dòng) sang một tệp · (3) Theo D-695: dời lõi 389 định nghĩa rồi tách cụm từ xa · (4) Dời phần chỉ Bash dùng sang tệp riêng
- Chọn: Giữ một tệp, đóng T-5831 và T-3987…T-3990
- Lý do (tiêu chí chất lượng cuối): Phần tách được chỉ 1,8 % số dòng (đo lại độc lập: 1,7 %), 0 trên 47 commit gần đây chỉ đụng phần đó, biên dịch chỉ bớt 7,5 trên 434 mili giây; đổi lại hàng rào thêm bộ nạp, danh sách cài và ca hỏng phải giữ mãi. Phương án 3 và 4 đụng lõi hàng rào mà chưa có bằng chứng quyết định không đổi
- Đường lùi: Quyết định mới khi gặp điều kiện mở lại ở ADR-0189; ADR-0093 mục 3 và 4 giữ làm điều kiện

### D-961 · 2026-12-24T08:05:00+00:00 · Có nạp guard từ bytecode ghim băm không, và dòng ghim đặt ở đâu (T-5827, xét lại D-307)

- Phương án: (1) Dòng ghim nằm trong `_lib.sh`, cạnh bộ nạp · (2) Tệp ghim riêng, hook hỏi index của git · (3) Giữ biên dịch từ nguồn mỗi lần · (4) Tiến trình guard thường trú
- Chọn: Dòng ghim nằm trong `_lib.sh`, cạnh bộ nạp
- Lý do (tiêu chí chất lượng cuối): Hook từ khoảng 530 còn 143 mili giây; ai sửa được dòng ghim thì vốn sửa được bộ nạp nên không thêm chỗ phải tin. Tệp riêng bị hai vòng tấn công phá, vòng hai ra hai lỗi đỏ do phép hỏi git; bản này qua vòng ba không còn phát hiện. Mọi lệch đều về biên dịch từ nguồn
- Đường lùi: `python3 scripts/xt_guard_pin.py drop` rồi commit, hoặc revert commit của ADR-0190

### D-962 · 2026-12-24T09:40:00+00:00 · Có chạy ca đột biến của gói `web-api-ts` ở mọi PR đổi script không (T-5847)

- Phương án: (1) PR chỉ chạy ca đột biến khi gói hoặc bộ chạy ca đổi, lần đẩy lên `main` luôn chạy đủ · (2) Giữ như cũ · (3) Bỏ `scripts/xt*.py` khỏi `paths` của workflow · (4) Gộp nhiều ca vào một job
- Chọn: PR chỉ chạy ca đột biến khi gói hoặc bộ chạy ca đổi, lần đẩy lên `main` luôn chạy đủ
- Lý do (tiêu chí chất lượng cuối): Ca đột biến sửa mã của gói rồi chạy test của gói, không phụ thuộc `scripts/`; tốn khoảng 32 phút máy ở #1436. Phương án 3 bỏ luôn ca `clean`, là ca kiểm bộ cài và `xt.py` trên dự án thật. Không đọc được nhánh gốc thì job đỏ, không âm thầm chạy ít đi
- Đường lùi: Bỏ đối số nhánh gốc ở bước `cases` của `pack-web-api.yml`, mọi PR lại chạy đủ

### D-963 · 2026-12-24T10:20:00+00:00 · Có làm tiếp mục tiêu `xt.py --help` ≤ 250 mili giây không (T-5846)

- Phương án: (1) Giữ nguyên, ghi số đo · (2) Tách `xt.py` thành tệp khởi động mỏng nạp bytecode có băm ghim như guard · (3) Sinh sẵn chữ trợ giúp thành tệp tĩnh
- Chọn: Giữ nguyên, ghi số đo
- Lý do (tiêu chí chất lượng cuối): Đo 2026-12-24 ở WSL, trung vị 15 lần: 510 mili giây, trong đó biên dịch 310, thân mô-đun 46, còn lại là dựng cây lệnh và nạp mô-đun cạnh. Chỉ bỏ biên dịch mới đạt. Phương án 2 thêm một bộ nạp phải giữ an toàn, và dòng ghim hết hiệu lực ở hầu hết PR vì `xt.py` hay đổi. Phương án 3 chỉ làm nhanh `--help`, không lệnh thật nào nhanh hơn. Hook chạy ở mỗi lời gọi nên đáng làm; `xt.py` thì không
- Đường lùi: Mở lại khi `xt.py` được gọi ở mỗi lời gọi tool, hoặc khi tách `xt.py` vì lý do khác

### D-964 · 2026-12-24T12:30:00+00:00 · Chín dự án chỉ dùng harness có ghép blueprint không (T-5797, T-5836)

- Phương án: (1) Ghép blueprint cho cả chín · (2) Ghép cho tám dự án phần mềm, `stored` giữ harness · (3) Giữ nguyên cả chín
- Chọn: Ghép cho tám dự án phần mềm, `stored` giữ harness
- Lý do (tiêu chí chất lượng cuối): Chủ repo quyết trong phiên 2026-12-24. `stored` là thư viện tài liệu nên phần lớn yêu cầu cho phần mềm không áp dụng. Ghép sau 3.50.0 để dùng định dạng blueprint 2 và các bản sửa của lượt rà; mục "không áp dụng" ghi lý do từng mục, chủ xem trong PR của dự án
- Đường lùi: Bỏ `BLUEPRINT.md` ở dự án đó, dự án trở lại mức harness

### D-965 · 2026-12-24T13:20:00+00:00 · Có làm khai dữ kiện dự án để gom mục không áp dụng không (T-5836, R-64)

- Phương án: (1) Không làm, ghi `[~]` từng mục như hiện nay · (2) Làm với ba dữ kiện dữ liệu cá nhân, cơ sở dữ liệu, AI · (3) Làm đủ các dữ kiện nêu trong R-64, gồm thanh toán và repo công khai
- Chọn: Không làm, ghi `[~]` từng mục như hiện nay
- Lý do (tiêu chí chất lượng cuối): Đo trên mã thật: khai cả ba là "không" thì ở S vẫn 70 MUST như cũ; ở M web-app 474 còn 425, desktop-app 405 còn 357, cli-tool 273 còn 259. Thanh toán và repo công khai không có nhóm mục riêng để gỡ. Lượt phản biện tìm ra bốn đường miễn nhầm hoặc mất dấu MUST đã miễn, phần nhiều là yêu cầu pháp lý và bảo mật dữ liệu. Lợi nhỏ, rủi ro rơi đúng vào chỗ nặng nhất
- Đường lùi: Mở lại khi có dự án ở M hoặc L mà số mục `[~]` vì cùng một dữ kiện gây khó thật; thiết kế gốc là ba dữ kiện, danh sách ID tường minh, chỉ gom mục chưa có trạng thái

### D-966 · 2026-12-24T11:23:41+00:00 · Phát hành các thay đổi sau 3.49.0 bằng số nào?

- Phương án: (1) 3.50.0: thêm lệnh, thêm chỗ guard chặn, đổi định dạng blueprint nhưng vẫn đọc bản cũ · (2) 4.0.0: coi hook chặn khi thiếu guard và miễn trừ quá hạn là phá vỡ tương thích · (3) Tách thành nhiều bản nhỏ
- Chọn: 3.50.0: thêm lệnh, thêm chỗ guard chặn, đổi định dạng blueprint nhưng vẫn đọc bản cũ
- Lý do (tiêu chí chất lượng cuối): Tệp blueprint và manifest cũ vẫn đọc được, không gỡ lệnh nào của dự án đích. Cổng chặt hơn đều nêu lý do và cách sửa, CHANGELOG ghi việc dự án đích phải làm. Các thay đổi đã trộn trên `main` và được rà như một khối nên tách ra sẽ phải rà lại
- Đường lùi: Dự án đích ở lại v3.49.0, hoặc `git revert` commit nâng; không thay tag đã phát hành

### D-967 · 2026-12-24T13:42:53+00:00 · Hai lỗ cam có từ trước của guard (AUD-SEC-1049, AUD-SEC-1051): sửa trước 3.50.0 hay chấp nhận có hạn?

- Phương án: (1) Chấp nhận có hạn, phát hành 3.50.0 với guard hiện tại, làm tiếp hai nhánh sửa · (2) Giữ 3.50.0 lại tới khi sửa xong cả hai · (3) Đưa hai bản sửa dở vào 3.50.0
- Chọn: Chấp nhận có hạn, phát hành 3.50.0 với guard hiện tại, làm tiếp hai nhánh sửa
- Lý do (tiêu chí chất lượng cuối): Hai lỗ có từ trước, không do bản này. Đã thử sửa và rà đối kháng: bản PowerShell chặn oan lệnh hằng ngày (`ssh-add`, `wsl git status`, `$_.key`), bản liên kết chặn oan `git status` sau `cd` vào liên kết, và cả hai vẫn còn đường lọt. Guard chưa ổn định mà đưa vào sát lúc phát hành thì rủi ro hơn lỗ đang có; 3.50.0 đã chặt hơn 3.49.0 vì bản cũ không xét PowerShell. Bản sửa nằm ở nhánh `fix/guard-350-orange` và `fix/guard-350-links`. Chủ repo xem lại khi ký
- Đường lùi: Chủ repo không ký thì giữ 3.50.0 lại và làm phương án 2; hạn hai hàng sổ giữ nguyên 2027-01-21 và 2027-02-05

### D-968 · 2026-12-24T17:28:23+00:00 · Nâng khung lên tầng mới theo hướng nào để viết ít mã hơn và ít phải rà?

- Phương án: (1) Máy giữ việc dùng lại, gói web đúng nền đang dùng, rồi ngừng chép mã khung · (2) Thêm yêu cầu và skill về thiết kế, dùng lại mã · (3) Chuyển harness sang plugin của Claude Code trước
- Chọn: Máy giữ việc dùng lại, gói web đúng nền đang dùng, rồi ngừng chép mã khung
- Lý do (tiêu chí chất lượng cuối): Đo trên 8 ứng dụng web thật: luật bằng chữ đã có mà xboss vẫn có 136 tệp tự viết nút, 3 tệp dùng nút chung; gói khởi đầu dùng HTML thuần trong khi 6 trên 8 dự án chạy Next.js. Plugin chưa nạp được ở phiên cloud (tài liệu Claude Code đọc 2026-12-25)
- Đường lùi: Mỗi lát là một PR hoàn lại được; xoá .xt-reuse.json thì cổng về chế độ báo cáo

### D-969 · 2026-12-24T23:31:28+00:00 · Phát hành các thay đổi sau 3.50.0 bằng số nào?

- Phương án: (1) 3.51.0: thêm lệnh reuse-check, gói web-app-ts và cờ --layout, mặc định không đổi · (2) 4.0.0: coi manifest có khoá mới và doctor --drift đỏ khi thiếu tệp công cụ là phá vỡ tương thích · (3) 3.50.1: chỉ phát hành phần sửa, giữ tính năng mới lại
- Chọn: 3.51.0: thêm lệnh reuse-check, gói web-app-ts và cờ --layout, mặc định không đổi
- Lý do (tiêu chí chất lượng cuối): Chỉ thêm tính năng, không gỡ lệnh nào; người rà nâng thử từ v2.0.0, v3.20.0, v3.37.0 và v3.50.0 theo cách mặc định đều đạt. Hai tính năng mới phải tự bật. Lệnh doctor --drift chỉ đỏ thêm khi tệp công cụ bị mất, lời báo nêu cách sửa
- Đường lùi: Dự án đích ở lại v3.50.0 hoặc git revert commit nâng; không thay tag đã phát hành

### D-970 · 2026-12-24T23:46:48+00:00 · Ngoại lệ get-tsconfig beta ở ADR-0175 chỉ nêu astro 7.5.1, trong khi lockfile đang ở 7.5.2: xử lý thế nào?

- Phương án: (1) Mở ngoại lệ cho đúng astro 7.5.2 với cùng gói beta và cùng hạn 2027-03-02 · (2) Hạ astro về 7.5.1
- Chọn: Mở ngoại lệ cho đúng astro 7.5.2 với cùng gói beta và cùng hạn 2027-03-02
- Lý do (tiêu chí chất lượng cuối): ADR-0175 đã xác minh từ registry rằng 7.5.2 ghim cùng get-tsconfig 5.0.0-beta.7; test vẫn đỏ với bản khác; hạ bản không bỏ được gói beta
- Đường lùi: Revert PR #1454 và dòng trạng thái ở ADR-0175

### D-971 · 2026-12-25T03:12:59+00:00 · compat-py313 4/8 bị huỷ ở 10 phút (run 51712804933): chạy lại, tăng giới hạn hay chia thêm nhóm?

- Phương án: (1) Chỉ chạy lại job đỏ mỗi lần · (2) Tăng timeout-minutes lên 15 · (3) Chia compat-py313 từ 8 lên 10 shard, giữ giới hạn 10 phút
- Chọn: Chia compat-py313 từ 8 lên 10 shard, giữ giới hạn 10 phút
- Lý do (tiêu chí chất lượng cuối): Sáu run xanh trước đó cho shard 4 mất 380-596 giây trên trần 600, nên runner chậm là đỏ; giữ trần để không che test treo thật; cùng tập test; tiền lệ D-906 ở job test
- Đường lùi: Đưa matrix, name và test-shard của job compat-py313 về 8 ở ci.yml

### D-972 · 2026-12-25T05:37:26+00:00 · Nâng các mục yếu theo thứ tự nào, bỏ việc nào?

- Phương án: (1) Làm trọn 48 đề xuất · (2) Làm 32 việc đã qua phản biện theo năm đợt, bỏ 6, chờ chủ 5, phần còn lại vào task đang mở · (3) Chỉ làm đợt nhanh rồi dừng đo
- Chọn: Làm 32 việc đã qua phản biện theo năm đợt, bỏ 6, chờ chủ 5, phần còn lại vào task đang mở
- Lý do (tiêu chí chất lượng cuối): Chủ yêu cầu nâng tới trần; phản biện đã loại việc không đo được lợi ích hoặc phình mã; mỗi việc có Gate và PR nhỏ nên dừng được ở bất kỳ đợt nào
- Đường lùi: Đổi các dòng còn mở của PLAN-weak-areas sang [~] kèm lý do

### D-973 · 2026-12-25T07:41:22+00:00 · Dự án đích có luật PowerShell(...) mà chưa đặt biến: bộ cài có thêm CLAUDE_CODE_USE_POWERSHELL_TOOL=0 không, và executor-deep giữ cache bao lâu?

- Phương án: (1) Thêm biến 0 rồi báo rõ là chưa biết bên nào thắng; cache 1 giờ chỉ ở executor-deep · (2) Không thêm biến khi đã có luật PowerShell; cache 1 giờ cho mọi subagent
- Chọn: Thêm biến 0 rồi báo rõ là chưa biết bên nào thắng; cache 1 giờ chỉ ở executor-deep
- Lý do (tiêu chí chất lượng cuối): Cách hiểu chặt hơn cho tool chưa có lớp chặn chắc trên Windows gốc; cache 1 giờ chỉ có lời ở vai hay nghỉ quá 5 phút, mức tiết kiệm mới là giả lập
- Đường lùi: Đặt biến là 1 ở settings dự án; xoá khối experimental trong executor-deep.md rồi chạy install.py . --sync-codex

### D-974 · 2026-12-25T08:43:18+00:00 · web-api-ts giới hạn đăng nhập theo địa chỉ thế nào, và site-cms-ts lên mức đã kiểm khi nào?

- Phương án: (1) 100 lần mỗi LOGIN_LOCK_SECONDS, đếm sau khi giữ chỗ, địa chỉ đang khoá bị từ chối trước khi giữ chỗ, máy quen không được miễn; mức của site-cms-ts suy thẳng từ workflow · (2) Trần thấp hơn và miễn máy quen; giữ site-cms-ts ở mức thử nghiệm bằng danh sách khai tay
- Chọn: 100 lần mỗi LOGIN_LOCK_SECONDS, đếm sau khi giữ chỗ, địa chỉ đang khoá bị từ chối trước khi giữ chỗ, máy quen không được miễn; mức của site-cms-ts suy thẳng từ workflow
- Lý do (tiêu chí chất lượng cuối): Đo được: 60 người chung địa chỉ vào đủ, địa chỉ bị khoá gọi 50 luồng không chặn ai; danh sách khai tay dễ bị quên và PR chỉ merge khi workflow mới đã xanh
- Đường lùi: Đổi DEFAULT_IP_POLICY trong src/login-limit.ts hoặc git revert; bỏ workflow thì mức tự hạ

### D-975 · 2026-12-25T11:08:24+00:00 · web-app-ts dùng bộ diện mạo nào làm mặc định, và đổi bộ bằng cách nào (T-5862)

- Phương án: (1) van-hanh làm mặc định, ba bộ cùng một tập token, đổi bằng một dòng @import ở globals.css · (2) giữ bảng màu xanh lá cũ làm mặc định, hai bộ mới là tuỳ chọn · (3) công tắc đổi bộ lúc chạy cho người dùng cuối
- Chọn: van-hanh làm mặc định, ba bộ cùng một tập token, đổi bằng một dòng @import ở globals.css
- Lý do (tiêu chí chất lượng cuối): gói dành cho ứng dụng nghiệp vụ nhiều dòng nên bộ gọn hợp nhất; đổi lúc build không thêm mã chạy ở trình duyệt; cả ba bộ qua kiểm tương phản 34 cặp và verify-render --strict; chưa có chấm mù nên không khai là đẹp hơn
- Đường lùi: đổi dòng @import ở globals.css, DEFAULT_LOOK trong tests/test_pack_web_app.py và danh sách bộ ở pack-web-app.yml

### D-976 · 2026-12-25T11:09:05+00:00 · khoá đăng nhập của web-app-ts (T-5860) lấy khoá ký máy quen ở đâu, và production qua http thì sao

- Phương án: (1) HMAC bằng BETTER_AUTH_SECRET sẵn có; production từ chối khởi động khi địa chỉ là http · (2) thêm biến bí mật riêng cho máy quen; http chỉ cảnh báo
- Chọn: HMAC bằng BETTER_AUTH_SECRET sẵn có; production từ chối khởi động khi địa chỉ là http
- Lý do (tiêu chí chất lượng cuối): không thêm một bí mật phải giữ và xoay; cookie __Host- cần https nên chạy http ở production sẽ hỏng âm thầm, từ chối sớm dễ thấy hơn
- Đường lùi: thêm biến riêng ở sign-in-lock.ts, bỏ phép kiểm http ở phần đọc môi trường; máy quen cũ phải đăng nhập lại một lần

### D-977 · 2026-12-25T12:13:51+00:00 · web-app-ts chứng minh chủ hộp thư bằng cách nào khi đăng ký và quên mật khẩu (T-5863)

- Phương án: (1) hộp thư trước: đăng ký chỉ hỏi email, chung một luồng liên kết đặt mật khẩu với quên mật khẩu; mọi việc phụ thuộc tài khoản chạy sau khi đã trả lời; SMTP tự chọn, thiếu thì production không khởi động · (2) giữ đăng ký kèm mật khẩu rồi gửi thư xác minh sau · (3) dùng dịch vụ gửi thư qua API riêng
- Chọn: hộp thư trước: đăng ký chỉ hỏi email, chung một luồng liên kết đặt mật khẩu với quên mật khẩu; mọi việc phụ thuộc tài khoản chạy sau khi đã trả lời; SMTP tự chọn, thiếu thì production không khởi động
- Lý do (tiêu chí chất lượng cuối): chặn chiếm trước tài khoản và lộ email có tài khoản ngay từ thiết kế, một luồng thay cho hai nên ít mã hơn; SMTP không buộc vào nhà cung cấp nào. Nodemailer 10.6.11 mới 3 ngày nhưng là bản vá lỗi mức cao đúng việc gói làm, bản đủ 7 ngày còn dính lỗi
- Đường lùi: git revert PR này; dự án đã cài giữ bản cũ của gói; giới hạn thư sửa ở PER_RECIPIENT và PER_ADDRESS trong inbox.ts

### D-978 · 2026-12-25T13:32:26+00:00 · db:restore của web-app-ts kiểm gì sau khi khôi phục (T-5867)

- Phương án: (1) chỉ đọc danh mục: RLS bật và ép, còn chính sách, quyền của app_rw và app_auth, vai trò không vượt RLS · (2) thêm phép thử đọc và ghi chéo tổ chức bằng app_rw
- Chọn: chỉ đọc danh mục: RLS bật và ép, còn chính sách, quyền của app_rw và app_auth, vai trò không vượt RLS
- Lý do (tiêu chí chất lượng cuối): chính sách và trigger được chép nguyên trong một giao dịch nên phép thử gần như không thêm bảo đảm; ba lượt rà đều tìm ra ca báo nhầm bản đúng hoặc bỏ sót bản hở; báo nhầm lúc cứu sự cố nguy hiểm hơn, và bớt được khoảng 60 dòng
- Đường lùi: lấy lại phép thử từ commit d8d3db24 của nhánh feat/web-app-backup, kèm tắt trigger bằng session_replication_role

### D-979 · 2026-12-25T15:34:27+00:00 · Caddyfile của web-app-ts xử lý địa chỉ khách khi có CDN đứng trước thế nào (T-5868)

- Phương án: (1) Đặt sẵn header_up X-Forwarded-For bằng client_ip, có CDN chỉ thêm khối servers ở đầu tệp · (2) Chỉ ghi chú, người dùng CDN tự sửa hai chỗ
- Chọn: Đặt sẵn header_up X-Forwarded-For bằng client_ip, có CDN chỉ thêm khối servers ở đầu tệp
- Lý do (tiêu chí chất lượng cuối): Không có CDN thì client_ip chính là địa chỉ kết nối nên hành vi không đổi; có CDN thì bớt một bước dễ quên. Thiếu trusted_proxies_strict thì khách tự khai được địa chỉ, nên có ca kiểm riêng
- Đường lùi: git revert PR của T-5868

### D-980 · 2026-12-25T17:52:42+00:00 · Duyệt PLAN tinh gọn khung và dự án đích ngày 26/12/2026 theo tiêu chí nào?

- Phương án: (1) Giữ mọi cổng, thử giao ngắn bằng context sẵn có và đo từng dự án trước khi mở rộng · (2) Mở thêm quy mô XS và giảm kiểm tra cho toàn bộ dự án
- Chọn: Giữ mọi cổng, thử giao ngắn bằng context sẵn có và đo từng dự án trước khi mở rộng
- Lý do (tiêu chí chất lượng cuối): Hai mẫu giao việc thiếu ID. Ưu tiên đúng nghiệp vụ, an toàn, coverage, hiệu năng, trải nghiệm và bảo trì trước chi phí. Giữ D-780 và D-781, kiểm số thực trên từng repo.
- Đường lùi: Lùi riêng thay đổi không đạt, dùng lại ngữ cảnh đầy đủ và giữ nguyên các cổng.

### D-981 · 2026-12-25T19:40:23+00:00 · Gộp chiều sâu toàn vòng đời và tìm kiếm vào kế hoạch tinh gọn D-980 bằng cách nào?

- Phương án: (1) Giữ sáu cặp đo, thêm đợt theo rủi ro và hồ sơ, dùng ca đối chứng và sổ hiện có · (2) Bật đồng loạt checklist mới cho mọi dự án ngay trong bốn tuần
- Chọn: Giữ sáu cặp đo, thêm đợt theo rủi ro và hồ sơ, dùng ca đối chứng và sổ hiện có
- Lý do (tiêu chí chất lượng cuối): D-980 giữ mốc so sánh. Khung có 2905 mục và gói site đã thử metadata. Đo phần thiếu và tách tác động tìm kiếm theo kênh giúp tránh lặp hoặc suy diễn từ số tick.
- Đường lùi: Rút riêng đợt bổ sung, ghi lý do ở sổ theo quy ước, giữ nguyên các thử nghiệm và lớp bảo vệ cũ.

### D-982 · 2026-12-25T23:48:16+00:00 · Bắt đầu D-981 sớm và kiểm các hồ sơ chưa có ứng dụng bằng cách nào?

- Phương án: (1) Bắt đầu ngay theo yêu cầu chủ, fixture ngoại tuyến với hợp đồng, biến thể sai và dữ liệu tổng hợp, đánh dấu giới hạn · (2) Chờ đến 24/01 và đợi đủ ứng dụng thật cho từng ngành
- Chọn: Bắt đầu ngay theo yêu cầu chủ, fixture ngoại tuyến với hợp đồng, biến thể sai và dữ liệu tổng hợp, đánh dấu giới hạn
- Lý do (tiêu chí chất lượng cuối): Chủ yêu cầu triển khai ngay. Có thể đo được luồng trên fixture, tách khỏi sáu cặp D-980 và các kết luận người dùng thật. Không suy rộng từ mô phỏng.
- Đường lùi: Lùi từng fixture, chỉ mở rộng khi có thử nghiệm trên đích và dữ liệu đủ kỳ.

### D-983 · 2026-12-25T23:59:33+00:00 · Ghim ba cặp T-5903 và thời điểm mở rộng

- Phương án: (1) Cùng fixture và dữ liệu, so kiểm từng thành phần với kiểm xuyên bước, giữ cả mẫu lỗi, kết quả chỉ dùng cục bộ · (2) Coi kết quả giả là hiệu quả thực và mở rộng ngay
- Chọn: Cùng fixture và dữ liệu, so kiểm từng thành phần với kiểm xuyên bước, giữ cả mẫu lỗi, kết quả chỉ dùng cục bộ
- Lý do (tiêu chí chất lượng cuối): Chủ yêu cầu làm ngay nhưng chưa đủ kỳ 7 và 30 ngày. Cùng thử trang giá sai nguồn, sự kiện đến muộn sau huỷ và quyền bị rút khi retry. Tách khỏi sáu cặp D-980.
- Đường lùi: Giữ bộ kiểm gốc, dừng mở rộng và xem lại hợp đồng nếu bỏ sót ca âm.

### D-984 · 2026-12-26T01:50:57+00:00 · T-5874 lấy dữ kiện nhánh nhận ở đâu?

- Phương án: (1) Đọc tệp đang checkout · (2) Đọc đúng SHA của nhánh origin đã fetch, dùng lại khoá và ghi nguyên tử của registry pull
- Chọn: Đọc đúng SHA của nhánh origin đã fetch, dùng lại khoá và ghi nguyên tử của registry pull
- Lý do (tiêu chí chất lượng cuối): Hai clone đích có HEAD tách rời, dhcb có VERSION 3.50.0 tại HEAD nhưng 3.40.0 trên origin/main. Giữ ngưỡng strict hiện tại, tách chính sách ngưỡng ngày khỏi lát thu thập.
- Đường lùi: Lùi riêng lệnh sync và dữ liệu lấy từ clone, giữ registry pull.

### D-985 · 2026-12-26T06:23:35+00:00 · T-5875 có mở rộng sau khi thử X-Enterprise không?

- Phương án: (1) Ghi số đo đối chứng, giữ mở lần áp dụng đầu · (2) Coi ghép lại là đạt để mở rộng
- Chọn: Ghi số đo đối chứng, giữ mở lần áp dụng đầu
- Lý do (tiêu chí chất lượng cuối): Chủ chọn X-Enterprise để thử. Kho đã có bằng chứng ở 68 mục MUST. Ghép mới tạo 70 mục trống, chưa đo được công thu thập bằng chứng lần đầu.
- Đường lùi: Đánh giá lại sau lần áp dụng đầu có số đo công và bằng chứng.

### D-986 · 2026-12-26T06:36:09+00:00 · Duyệt PLAN-harden 26/12 cho blueprint của khung?

- Phương án: (1) Ghép lại ở quy mô S, kiểm từng bằng chứng MUST · (2) Đợi lần cắt bản kế
- Chọn: Ghép lại ở quy mô S, kiểm từng bằng chứng MUST
- Lý do (tiêu chí chất lượng cuối): Doctor báo LOOP-CI-016 còn chỉ dẫn cũ về dọn nhánh sau merge. Có thể đồng bộ riêng mà giữ nguyên các miễn trừ.
- Đường lùi: Hoàn tác PR đồng bộ nếu thay đổi trạng thái nghiệm thu.

### D-987 · 2026-12-26T06:50:12+00:00 · Duyệt PLAN T-5906 sau rà G7 648a5508?

- Phương án: (1) Ghim kho, lịch sử thật và SHA lúc xóa, giữ nhánh khi thiếu bằng chứng · (2) Chỉ kiểm lại SHA trước khi gọi branch -D
- Chọn: Ghim kho, lịch sử thật và SHA lúc xóa, giữ nhánh khi thiếu bằng chứng
- Lý do (tiêu chí chất lượng cuối): Ba ca tái hiện cho thấy tên nhánh và kết quả gh có thể không còn đúng. Kiểm trước vẫn có khoảng trống tới lúc xóa. Giữ cấu hình nhánh để không xóa cấu hình của nhánh vừa tạo lại.
- Đường lùi: Dừng dọn tự động theo ADR-0196 nếu có ca mất nhánh, giữ nhật ký phục hồi.

### D-988 · 2026-12-26T07:11:47+00:00 · Duyệt PLAN-harden-evidence sau rà G7?

- Phương án: (1) Ghim riêng đáp án và phiếu đã xác minh theo nguồn, mức, SHA, kiểm cả ca âm · (2) Tin dữ liệu tự khai nếu đủ trường
- Chọn: Ghim riêng đáp án và phiếu đã xác minh theo nguồn, mức, SHA, kiểm cả ca âm
- Lý do (tiêu chí chất lượng cuối): Bảy ca tái hiện cho thấy tự khai không đủ bằng chứng. Chưa có phiếu được thẩm định cho L4/L5. Không đổi ngày hay kết quả thử nghiệm.
- Đường lùi: Lùi riêng từng thay đổi và giữ phát hiện tương ứng mở nếu mất ca đối chứng.

### D-989 · 2026-12-26T10:39:06+00:00 · G7 eeefbd8d xử lý các bằng chứng không đầy đủ thế nào?

- Phương án: (1) T-5913 sửa chung đợt G7, từ chối cờ xung đột, giữ nhánh khi danh sách chạm trần, kiểm theo migration và xác nhận cổng, phiếu · (2) Chỉ nêu giới hạn và đợi sau phát hành
- Chọn: T-5913 sửa chung đợt G7, từ chối cờ xung đột, giữ nhánh khi danh sách chạm trần, kiểm theo migration và xác nhận cổng, phiếu
- Lý do (tiêu chí chất lượng cuối): Đã tái hiện độc lập bốn ca. Xem trước có thể xóa thật nên xếp đỏ. Giữ tương thích bản sao cũ trước 0003. Chưa cho phép kết luận T-5904.
- Đường lùi: Lùi theo commit, giữ NO-GO và mở lại phát hiện tương ứng nếu kiểm lại không đạt.

### D-990 · 2026-12-26T10:41:32+00:00 · Bổ sung T-5913 sau xác minh chéo G7?

- Phương án: (1) Chặn cấu hình đích nhập nhằng và query SMTP, khôi phục ref bằng CAS khi checkout chen ngang, giữ mốc hủy đầu, kiểm phiếu thật · (2) Chỉ ghi nợ
- Chọn: Chặn cấu hình đích nhập nhằng và query SMTP, khôi phục ref bằng CAS khi checkout chen ngang, giữ mốc hủy đầu, kiểm phiếu thật
- Lý do (tiêu chí chất lượng cuối): Đo được lệch tên DB với %40, TLS bị tắt, HEAD mất ref, hủy lặp dời mốc. Không ghi đè ref mới. Giữ đường khôi phục dump trước 0003.
- Đường lùi: Chặn phát hành và hoàn tác riêng phần lỗi, giữ nhật ký SHA.

### D-991 · 2026-12-26T10:43:20+00:00 · Gói web-app-ts công bố BE-AUTH-004 khi chưa xoay phiên?

- Phương án: (1) Rút công bố và nêu rõ giới hạn trong README, giữ yêu cầu của blueprint · (2) Đổi luồng phiên của mọi ứng dụng và tài khoản ngay
- Chọn: Rút công bố và nêu rõ giới hạn trong README, giữ yêu cầu của blueprint
- Lý do (tiêu chí chất lượng cuối): Hai lượt PGlite xác nhận phiên cũ còn hợp lệ sau khi thành owner. Không thể cam kết luồng cấp quyền ngoài gói. Không hạ yêu cầu nghiệm thu.
- Đường lùi: Công bố lại khi có kiểm thử xoay phiên trên mọi đường đổi quyền.

### D-992 · 2026-12-26T10:47:54+00:00 · T-5913 bảo vệ ref và đích khôi phục khi hai thao tác chen nhau?

- Phương án: (1) Dùng giao dịch Git kiểm HEAD đã biết và tip, ghim địa chỉ TCP của kết nối đã kiểm cho libpq · (2) Xóa rồi dựng lại khi HEAD đổi, phân giải DNS hai lần
- Chọn: Dùng giao dịch Git kiểm HEAD đã biết và tip, ghim địa chỉ TCP của kết nối đã kiểm cho libpq
- Lý do (tiêu chí chất lượng cuối): Dựng lại quá trễ có thể để commit mất cha. Giao dịch thay bước bù của D-990. Hai client có thể chọn IP khác nhau. Chưa thể điều phối checkout ngoài giao dịch, không chạy dọn khi đổi nhánh đồng thời.
- Đường lùi: Giữ nhánh nếu không thể xác minh, dừng khôi phục khi không ghim được đích.

### D-993 · 2026-12-26T11:32:30+00:00 · Xử lý phản hồi PR thiếu trường và tài liệu review lặp thế nào?

- Phương án: (1) Bỏ hàng sai và giữ mô tả riêng · (2) Giữ nhánh khi dữ liệu thiếu, gom điều kiện review về một nhà và bỏ mã thừa có bằng chứng
- Chọn: Giữ nhánh khi dữ liệu thiếu, gom điều kiện review về một nhà và bỏ mã thừa có bằng chứng
- Lý do (tiêu chí chất lượng cuối): Không thể loại trừ PR đang mở khi thiếu tên. Hai mô tả review trái test.
- Đường lùi: Hoàn nguyên từng lát nếu hợp đồng thay đổi

### D-994 · 2026-12-26T14:00:38+00:00 · Tách khối nào khỏi xt.py trước: perf trial (1.973 dòng) hay autonomy-bench (556 dòng)?

- Phương án: (1) Tách perf trial trước vì lớn nhất · (2) Tách autonomy-bench, giữ perf trial và các hàm _perf_ trong xt.py
- Chọn: Tách autonomy-bench, giữ perf trial và các hàm _perf_ trong xt.py
- Lý do (tiêu chí chất lượng cuối): ADR-0071 mục 5 chạy một mình tệp xt.py lấy từ commit gốc, kể cả qua ống git cat-file, để agent không sửa được người chấm; tách ra thì bộ chấm hỏng hoặc nạp mã từ cây đang bị chấm. autonomy-bench chỉ có một lệnh và hai hằng số dùng ở ngoài, đầu ra so giống từng byte
- Đường lùi: Hoàn nguyên PR tách; muốn tách perf trial thì cần ADR mới đổi cách ghim công cụ chấm sang cả gói
