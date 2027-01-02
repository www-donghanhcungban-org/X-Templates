# Nhật ký quyết định tự duyệt

> Ghi bởi `xt.py loop decide`. Phiên chính tự duyệt điểm quyết định theo tiêu chí chất lượng cuối (`LOOP-STOP-018`, ADR-0008 của khung). Người xem lại bất cứ lúc nào; đổi ý → quyết định mới ghi "thay D-NNN", không sửa mục cũ.
> Bản tháng trước: [`DECISIONS-2026-10.md`](DECISIONS-2026-10.md) (D-001…D-287), [`DECISIONS-2026-11.md`](DECISIONS-2026-11.md) (D-292…D-679) — máy đọc cả bản tháng (T-3651).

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

### D-995 · 2026-12-26T15:49:07+00:00 · Rà G7: dọn worktree và quét việc còn dở nên tin git tới đâu?

- Phương án: (1) Giữ cấu hình git của máy, chỉ ghi chú rủi ro · (2) Ép cờ git, coi mọi nguồn không đọc được là chưa kết luận, một hạn chung cho lượt quét ở hook
- Chọn: Ép cờ git, coi mọi nguồn không đọc được là chưa kết luận, một hạn chung cho lượt quét ở hook
- Lý do (tiêu chí chất lượng cuối): Cấu hình máy làm git status im lặng thì worktree còn .env bị xoá, không khôi phục được. Hạn riêng từng lời gọi cộng dồn vượt hạn hook và mất cả ngữ cảnh. Làm rõ ADR-0200 mục 3: các khối của hook chạy tuần tự từ ADR-0201, chỉ các nguồn bên trong leftovers chạy song song, trong hạn 8 giây
- Đường lùi: Hoàn nguyên PR; đặt cleanup_after_merge: off và session_leftovers: off ở xt.yaml

### D-996 · 2026-12-26T21:22:48+00:00 · AUD-HAR-1106 còn ba helper Git dùng hạn 60 giây, làm sao giữ hạn hook?

- Phương án: (1) Truyền hàm Git có hạn vào helper dùng chung · (2) Chép logic đọc Git sang leftovers
- Chọn: Truyền hàm Git có hạn vào helper dùng chung
- Lý do (tiêu chí chất lượng cuối): Dùng lại parser và giữ nguyên hành vi cleanup, kiểm bằng hạn đã hết
- Đường lùi: Hoàn nguyên riêng commit sửa hạn

### D-997 · 2026-12-26T21:23:12+00:00 · Restore chấp nhận view audit_log thay bảng, xử lý thế nào?

- Phương án: (1) Kiểm loại bảng như sign_in_attempts và thêm hồi quy PGlite · (2) Chỉ kiểm tên relation
- Chọn: Kiểm loại bảng như sign_in_attempts và thêm hồi quy PGlite
- Lý do (tiêu chí chất lượng cuối): Rà độc lập đã tái hiện restore thành công khi thiếu bảng, phải từ chối trước khi báo kết quả
- Đường lùi: Hoàn nguyên riêng thay đổi pack

### D-998 · 2026-12-26T21:24:16+00:00 · Git trả tên tệp mơ hồ và tên nhánh có phân cách Unicode khi rà G7

- Phương án: (1) Giữ worktree khi listing có ký tự thay thế hoặc xuống dòng, tách ref chỉ bằng LF · (2) Đổi mọi runner sang bytes
- Chọn: Giữ worktree khi listing có ký tự thay thế hoặc xuống dòng, tách ref chỉ bằng LF
- Lý do (tiêu chí chất lượng cuối): Tái hiện mất tệp gắn cờ khi giải mã thay thế và chuẩn hoá CR. Chấp nhận giữ thừa worktree để bảo toàn dữ liệu, không đổi parser lệnh khác.
- Đường lùi: Chuyển riêng listing sang bytes sau khi kiểm tương thích

### D-999 · 2026-12-26T22:42:20+00:00 · Cắt bản sau 3.51.0 theo yêu cầu phát hành ngày 27/12

- Phương án: (1) 3.52.0 thêm leftovers và cleanup-merged · (2) 3.51.1 chỉ sửa lỗi
- Chọn: 3.52.0 thêm leftovers và cleanup-merged
- Lý do (tiêu chí chất lượng cuối): Có thêm lệnh CLI và khả năng quét đầu phiên, tương thích ngược. G7 đạt ở 1700e1f1, cần ký lại đúng ứng viên.
- Đường lùi: Giữ 3.51.0 nếu cổng không đạt, sau phát hành dùng bản sửa mới

### D-1000 · 2026-12-26T23:13:21+00:00 · Bổ sung sự kiện GitHub cho Steward mà không trao quyền merge cho workflow chạy theo PR?

- Phương án: (1) Workflow chỉ phát tín hiệu, Steward dùng workflow_run và kiểm lại GitHub · (2) Cho Steward nhận trực tiếp cả review từ nhánh PR
- Chọn: Workflow chỉ phát tín hiệu, Steward dùng workflow_run và kiểm lại GitHub
- Lý do (tiêu chí chất lượng cuối): Tách quyền ghi khỏi PR, giữ kiểm head và lịch bù. Chấp nhận thêm một job không checkout.
- Đường lùi: Hoàn nguyên workflow tín hiệu và mục workflow_run tương ứng

### D-1001 · 2026-12-27T02:20:01+00:00 · Triển khai tối ưu G0–G8 theo thứ tự nào?

- Phương án: (1) Sửa phân nhóm và nâng cấp trước, đo từng thay đổi rồi mới tinh giản · (2) Đổi ngay số job và lượt review
- Chọn: Sửa phân nhóm và nâng cấp trước, đo từng thay đổi rồi mới tinh giản
- Lý do (tiêu chí chất lượng cuối): Hai lượt CI có hơn 90% thời gian job ở test, nhưng chưa đủ dữ liệu để cắt kiểm tra. Gán chi phí mới đạt 39,8%.
- Đường lùi: Hoàn nguyên từng PR, giữ bộ đo và ngưỡng gốc

### D-1002 · 2026-12-27T06:38:03+00:00 · Duyệt PLAN-harden-branches-2026-12-27

- Phương án: (1) Đối chiếu theo nội dung, sửa riêng đích ghi qua liên kết với đối chứng chỉ đọc · (2) Gộp nguyên các nhánh cũ
- Chọn: Đối chiếu theo nội dung, sửa riêng đích ghi qua liên kết với đối chứng chỉ đọc
- Lý do (tiêu chí chất lượng cuối): D-967 ghi nhận chặn oan và bỏ lọt. ADR-0194 đã tắt PowerShell. PR #1513 đã mang mã Steward. Giữ chính sách merge hiện hành và lịch sử.
- Đường lùi: Đảo PR sửa, dùng các SHA gốc trong bảng đối chiếu để xét lại

### D-1003 · 2026-12-27T08:50:44+00:00 · Duyệt PLAN-workflows-2026-12-27, tích hợp đánh giá gần đây của stored thế nào?

- Phương án: (1) Tra theo việc, tận dụng 58 skill và kiểm chất lượng định tuyến bằng fixture ngoại tuyến · (2) Cài thêm từng plugin hoặc nạp catalog vào mỗi phiên
- Chọn: Tra theo việc, tận dụng 58 skill và kiểm chất lượng định tuyến bằng fixture ngoại tuyến
- Lý do (tiêu chí chất lượng cuối): Có 250 loại việc nhưng bằng chứng 58 hồ sơ gần đây khác nhau. Bảng đọc theo nhu cầu giữ quyền hiện hành, kiểm thử được, tránh phụ thuộc và chỉ dẫn chưa kiểm.
- Đường lùi: Gỡ cờ tra và điểm gọi, giữ tìm yêu cầu nguyên bản

### D-1004 · 2026-12-27T10:45:39+00:00 · Duyệt PLAN-stored-guides-2026-12-27 và tích hợp 28 skill mới như thế nào?

- Phương án: (1) Giữ 250 việc, trỏ ra kho nguồn · (2) Nhập nguyên 28 skill và mã phụ trợ · (3) Bổ sung 144 việc, 28 hướng dẫn có điều kiện dừng theo nhu cầu và đo truy vấn trên bản cài
- Chọn: Bổ sung 144 việc, 28 hướng dẫn có điều kiện dừng theo nhu cầu và đo truy vấn trên bản cài
- Lý do (tiêu chí chất lượng cuối): stored tại 6ad0edb có 394 việc và 28 skill. Sổ audit còn lỗi ở công cụ và bằng chứng. Viết lại chỉ dẫn, giữ skill hiện hành, không thêm quyền hay mã ngoài. Đo riêng đúng việc, chọn hướng dẫn và kết quả thực thi.
- Đường lùi: Đảo thay đổi bảng, cờ guide và điểm gọi. Không có dữ liệu cần di trú.

### D-1005 · 2026-12-27T13:22:45+00:00 · Duyệt PLAN-harden-guard-isolation cho AUD-HAR-926 và lỗi chạy chung test hook?

- Phương án: (1) Dựng gốc kiểm thử độc lập và giới hạn thời gian đăng ký guard của dự án trong lúc nạp mã nguồn · (2) Chỉ chạy ở checkout trong home và mỗi lớp trong một tiến trình
- Chọn: Dựng gốc kiểm thử độc lập và giới hạn thời gian đăng ký guard của dự án trong lúc nạp mã nguồn
- Lý do (tiêu chí chất lượng cuối): Trên 29f38148 đã tái hiện 13 ca đỏ ở /tmp và 5 ca đỏ khi chạy chung. Giữ nguyên quyết định của guard, khôi phục đúng mô-đun trước cả khi nạp thất bại và kiểm cả hai thứ tự.
- Đường lùi: Hoàn nguyên PR riêng, giữ lệnh tái hiện và mở lại AUD-HAR-926.

### D-1006 · 2026-12-27T14:17:17+00:00 · Duyệt PLAN nâng cấp gắn toàn bộ nợ và đối soát delta 9c5dc220?

- Phương án: (1) Gộp theo sổ gốc, trả nợ theo mức rủi ro và hạn, sửa có hồi quy · (2) Chỉ xử lý bảy mục tháng 12
- Chọn: Gộp theo sổ gốc, trả nợ theo mức rủi ro và hạn, sửa có hồi quy
- Lý do (tiêu chí chất lượng cuối): Chủ kho yêu cầu ưu tiên duy nhất nâng cấp và trả nợ. Có 375 hàng audit và 48 task còn hiệu lực. Kiểm riêng quyền, tính đúng chi phí và workflow.
- Đường lùi: Hoàn nguyên từng PR, mở lại đúng ID còn thiếu bằng chứng.

### D-1007 · 2026-12-27T14:24:44+00:00 · Duyệt PLAN xử lý nợ guard cùng đợt nâng cấp?

- Phương án: (1) Tối ưu nhánh chỉ đọc có chứng cứ và sửa fixture, giữ mọi chặn · (2) Nới hạn giờ guard
- Chọn: Tối ưu nhánh chỉ đọc có chứng cứ và sửa fixture, giữ mọi chặn
- Lý do (tiêu chí chất lượng cuối): HAR-852 lặp quét hậu tố và HAR-1114 dùng sai gốc đích, giữ chính sách an toàn
- Đường lùi: Revert PR và giữ bằng chứng đo

### D-1008 · 2026-12-27T14:36:14+00:00 · T-5929, xử lý ba phần HAR-849 thế nào?

- Phương án: (1) Bảo vệ commondir và giữ nguyên chặn với fd, hết ngân sách · (2) Miễn trừ theo cách viết fd
- Chọn: Bảo vệ commondir và giữ nguyên chặn với fd, hết ngân sách
- Lý do (tiêu chí chất lượng cuối): ADR-0139 giữ chặn bảo thủ. Mã BUDGET vẫn chặn. Trường hợp dựng commondir cần hồi quy trên cả hai chế độ trước khi sửa.
- Đường lùi: Hoàn nguyên sửa guard và mở lại HAR-849 nếu sai quyết định.

### D-1009 · 2026-12-28T02:00:09+00:00 · Duyệt PLAN-harden-delta-2026-12-28 cho bốn lỗi rà sau #1526?

- Phương án: (1) Sửa tại nguồn phân loại, giữ bằng chứng trước và sau cho cả ba nhóm · (2) Ghi nợ rồi chờ lần rà tiếp theo
- Chọn: Sửa tại nguồn phân loại, giữ bằng chứng trước và sau cho cả ba nhóm
- Lý do (tiêu chí chất lượng cuối): Sai phán quyết CI, sai số đo và mất dấu hiệu đã có ca tái hiện. Theo D-1006 sửa trước khi xét G7, không nới cổng.
- Đường lùi: Hoàn nguyên PR và mở lại các mục tương ứng trong sổ.

### D-1010 · 2026-12-28T08:42:12+00:00 · Xử lý phát hiện khi rà #1531 và #1532 thế nào?

- Phương án: (1) Giữ các gói đã kiểm, sửa nguồn và mốc kiểm kê, bắt buộc có khóa trước khi tạo token · (2) Gỡ pyee ngay và cho phép action tự chọn phương thức xác thực
- Chọn: Giữ các gói đã kiểm, sửa nguồn và mốc kiểm kê, bắt buộc có khóa trước khi tạo token
- Lý do (tiêu chí chất lượng cuối): PyPI chỉ khai greenlet cho Playwright 1.66.1, chưa thử gỡ pyee trên các dự án. OIDC khi thiếu khóa trái hợp đồng phát hành. Giữ quyền và phạm vi cũ.
- Đường lùi: Quay về SHA v3.4.0 và bản ghim trước #1531 nếu kiểm hồi quy đỏ.

### D-1011 · 2026-12-28T12:08:34+00:00 · Duyệt lộ trình 90 ngày và PLAN sửa lỗi sau đợt quét toàn kho 65bd2efa?

- Phương án: (1) Ưu tiên tính đúng của nâng và lùi, thử trên bản sao, đo hiệu quả, chỉ mở rộng sau D-1006 · (2) Mở đồng thời các gói và tăng số kho dùng ứng viên trước khi đo hoàn nguyên
- Chọn: Ưu tiên tính đúng của nâng và lùi, thử trên bản sao, đo hiệu quả, chỉ mở rộng sau D-1006
- Lý do (tiêu chí chất lượng cuối): Hai lượt độc lập xác nhận G7 có thể báo đạt dù sai bản hoặc mất nội dung, và biên nhận cũ có thể xác nhận sai gốc. Bản sao x-shop chưa qua hoàn nguyên. Tách từng PR, giữ nguyên quyền và ngưỡng.
- Đường lùi: Dừng thử ở bản sao, lùi từng PR khi hồi quy, giữ bản đã phát hành và đối soát theo PLAN nâng cấp cũ.

### D-1012 · 2026-12-28T23:45:57+00:00 · Xử lý phát hiện sau D-1011 thế nào?

- Phương án: (1) Giữ thứ tự kiểm gốc trước journal · (2) Ưu tiên journal trước gốc, gốc trước biên nhận và bổ sung hướng dẫn Chromium cục bộ
- Chọn: Ưu tiên journal trước gốc, gốc trước biên nhận và bổ sung hướng dẫn Chromium cục bộ
- Lý do (tiêu chí chất lượng cuối): CLI trên 49e13ed4 trả 2 thay vì 1 khi cần phục hồi theo SPEC §3.2. Script Chromium chỉ tự cài thư viện trên CI. Giữ giới hạn D-1011 và T-5946.
- Đường lùi: Lùi riêng bản sửa và mở lại phát hiện.

### D-1013 · 2026-12-29T00:44:26+00:00 · FB-018 xử lý vượt hạn 15 giây khi đọc chứng cứ gộp PR thế nào?

- Phương án: (1) Tăng thời hạn hook · (2) Đọc REST độc lập đồng thời, giới hạn bốn luồng, truyền đúng ngữ cảnh host và giữ kiểm tra cuối
- Chọn: Đọc REST độc lập đồng thời, giới hạn bốn luồng, truyền đúng ngữ cảnh host và giữ kiểm tra cuối
- Lý do (tiêu chí chất lượng cuối): PR 173 trên Windows mất 15,92 giây với bản cài và 15,34 giây ở f77aaa97. Các truy vấn độc lập chờ tuần tự. Giữ nguyên hạn, SHA và mọi điều kiện gộp.
- Đường lùi: Lùi PR tối ưu, phục hồi đường đọc tuần tự.

### D-1014 · 2026-12-29T01:28:47+00:00 · Khi nào cho phép tác vụ nặng của khung và dự án đích bắt đầu?

- Phương án: (1) Giữ hạn 300/900 giây rồi chạy với số ô hiện có · (2) Chờ đủ ô dùng chung và đủ CPU khi đo được, kể cả sau hạn cũ. Giữ hạn của bên gọi và tránh gom lồng.
- Chọn: Chờ đủ ô dùng chung và đủ CPU khi đo được, kể cả sau hạn cũ. Giữ hạn của bên gọi và tránh gom lồng.
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu luôn chờ máy rảnh. Hai dự án dùng TMPDIR riêng có thể tách khoá. dev-task.sh còn ép chạy một luồng khi không có ô. Dùng chung thư mục khoá mặc định trên POSIX và cùng mã cài đặt.
- Đường lùi: Lùi riêng thay đổi điều phối nếu phát hiện bế tắc, giữ nguyên các cổng kiểm tra.

### D-1015 · 2026-12-29T02:56:20+00:00 · Sửa hai chặn nhầm ở tầng nào?

- Phương án: (1) Đổi chính sách xử lý mọi lệnh chưa rõ · (2) Sửa bước tách lệnh và chuỗi lồng trong guard, giữ chính sách chung
- Chọn: Sửa bước tách lệnh và chuỗi lồng trong guard, giữ chính sách chung
- Lý do (tiêu chí chất lượng cuối): Hai test giả tái hiện git trong lệnh Gitleaks chuẩn và tên cổng nằm trong nội dung ghi Markdown. Giữ kiểm tra lệnh Git trực tiếp, hậu tố và đích ghi thật.
- Đường lùi: Lùi PR và dùng lại bản guard đã ghim trước đó.

### D-1016 · 2026-12-29T04:48:45+00:00 · Khi gặp vướng mắc trong repo, ai xử lý trước khi hỏi chủ dự án?

- Phương án: (1) Chuyển ngay cho chủ dự án · (2) Từng agent tự xử lý trong quyền được giao, phiên chính nhận phần vượt quyền subagent
- Chọn: Từng agent tự xử lý trong quyền được giao, phiên chính nhận phần vượt quyền subagent
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu áp dụng ở khung và bản cài. PR #1547 tạo được sau khi sửa đúng định dạng tiêu đề, vẫn giữ nguyên guard.
- Đường lùi: Hoàn tác hướng dẫn tự xử lý và hai tham chiếu AGENTS.md.

### D-1017 · 2026-12-29T06:21:01+00:00 · Xử lý 25 mục leftovers ở 9eef0357 thế nào?

- Phương án: (1) Đối chiếu SHA với D-1002, kiểm lại chức năng và lưu bằng chứng, giữ ref và bản nháp · (2) Gộp lại các nhánh đang xung đột
- Chọn: Đối chiếu SHA với D-1002, kiểm lại chức năng và lưu bằng chứng, giữ ref và bản nháp
- Lý do (tiêu chí chất lượng cuối): 22 đầu nhánh trùng sổ trước, fbe4eff3 trùng cây 06d9669e, hai bản nháp đã được phát triển tiếp ở #1515–1517. Gộp lại có thể lùi phiên bản hoặc mở quyền ngoài repo. Duyệt T-5952.
- Đường lùi: Khi SHA hoặc nội dung đổi, mở lại đúng mục và so với main mới.

### D-1018 · 2026-12-29T07:07:04+00:00 · Duyệt PLAN-harden-cpu-cancel sau khi rà d85986bb cho khung và bản cài?

- Phương án: (1) Bỏ qua khoá khi thiếu fcntl, để các hàng đợi chạy hết · (2) Giữ đủ ô bằng khoá byte của Windows khi thiếu fcntl, huỷ việc xếp hàng ở hai bể và ngừng chờ ô trước khi chạy Gate
- Chọn: Giữ đủ ô bằng khoá byte của Windows khi thiếu fcntl, huỷ việc xếp hàng ở hai bể và ngừng chờ ô trước khi chạy Gate
- Lý do (tiêu chí chất lượng cuối): Ba ca cam tái hiện độc lập. Chỉ bỏ khoá sẽ vi phạm yêu cầu chờ CPU. Dùng thư viện chuẩn, giữ nguyên điều kiện merge, pin và hạn giờ. Không mở quyền ghi state trên Windows.
- Đường lùi: Hoàn tác riêng bản sửa, dùng WSL2, kiểm lại trên các fixture cô lập.

### D-1019 · 2026-12-29T07:08:05+00:00 · Bổ sung gate-par vào đợt sửa CPU sau khi tái hiện cấp một ô cho ba nhóm?

- Phương án: (1) Chạy cả ba nhóm cùng số XT_JOBS · (2) Chia ngân sách ô cho các nhóm, chia đợt khi ít hơn ba ô
- Chọn: Chia ngân sách ô cho các nhóm, chia đợt khi ít hơn ba ô
- Lý do (tiêu chí chất lượng cuối): Ba nhóm cùng chạy dù chỉ có một ô. Giữ đủ số lệnh, thứ tự báo lỗi và tránh để việc con gom lồng.
- Đường lùi: Hoàn tác thay đổi phân nhóm và dùng gate tuần tự.

### D-1020 · 2026-12-29T08:19:47+00:00 · Xử lý hàng guard_pin của G7 sau #1545 và #1546 thế nào?

- Phương án: (1) Đợi tới khi đổi VERSION mới dựng · (2) Dựng và đối chiếu ngay ba bản CPython từ mã đã rà, giữ nguyên VERSION
- Chọn: Dựng và đối chiếu ngay ba bản CPython từ mã đã rà, giữ nguyên VERSION
- Lý do (tiêu chí chất lượng cuối): G7 đang báo thiếu ghim. Có đủ ba trình Python trên máy. Giữ nguyên mã và chính sách guard, kiểm lại ở CI và trước mọi lần phát hành.
- Đường lùi: Dùng xt_guard_pin.py drop theo ADR-0190 nếu nguồn đổi, để G7 báo thiếu ghim cho tới khi dựng lại.

### D-1021 · 2026-12-29T09:49:12+00:00 · Chặn truy vấn PR đang chờ khi ngắt trước lúc vét hàng thế nào?

- Phương án: (1) Kiểm cờ dừng ở đầu mỗi việc đọc · (2) Chỉ huỷ Future khi shutdown
- Chọn: Kiểm cờ dừng ở đầu mỗi việc đọc
- Lý do (tiêu chí chất lượng cuối): Rà sau #1550 tái hiện worker lấy việc trước khi shutdown lấy khoá. Dùng cờ có sẵn của interruptible_pool, giữ nguyên điều kiện merge.
- Đường lùi: Hoàn nguyên riêng lớp kiểm cờ, giữ kiểm thử hồi quy và mở lại AUD-HAR-1128.

### D-1022 · 2026-12-29T09:51:34+00:00 · Windows nhận biết tiến trình yêu cầu ô đã thoát thế nào?

- Phương án: (1) Theo dõi ống stdin trong khi gom ô · (2) Kiểm PID cha bằng getppid
- Chọn: Theo dõi ống stdin trong khi gom ô
- Lý do (tiêu chí chất lượng cuối): Trên Windows PID cha không đổi sau khi cha thoát. Ống đóng là tín hiệu nhả ô mà hold đang dùng.
- Đường lùi: Hoàn nguyên riêng phép dò ống và giữ kiểm thử mất tiến trình cha.

### D-1023 · 2026-12-29T12:11:55+00:00 · Duyệt T-5958 xử lý AUD-HAR-812 sau #1553 trong phạm vi D-1006?

- Phương án: (1) Gắn số PR và SHA vào tên lượt CI nháp, chỉ merge-watch chờ lỗi có dấu nháp đến hạn đang có · (2) Giữ một lần đọc lại bất kể nguồn của lỗi CI
- Chọn: Gắn số PR và SHA vào tên lượt CI nháp, chỉ merge-watch chờ lỗi có dấu nháp đến hạn đang có
- Lý do (tiêu chí chất lượng cuối): Lượt nháp của #1553 có quality đỏ và lượt đủ xanh cùng SHA. Mẫu #1522 chưa xác lập cận trên. Đọc tên qua dữ liệu sẵn có, giữ điều kiện gộp và không thêm yêu cầu mạng cho hook.
- Đường lùi: Hoàn nguyên T-5958, giữ T-5926 và đọc lại pr next khi thấy lỗi nháp.

### D-1024 · 2026-12-29T16:11:41+00:00 · Hai ca dừng sớm của watch sau #1555?

- Phương án: (1) Dùng chung dữ kiện phân loại check hữu hiệu, chỉ chờ lỗi hoặc huỷ đúng lượt nháp · (2) Lọc lại rollup trong watch
- Chọn: Dùng chung dữ kiện phân loại check hữu hiệu, chỉ chờ lỗi hoặc huỷ đúng lượt nháp
- Lý do (tiêu chí chất lượng cuối): Hai ca tái hiện lệch app và huỷ toàn bộ. Giữ nguyên verdict cổng và chốt người khi thiếu check thật.
- Đường lùi: Hoàn nguyên lát T-5959

### D-1025 · 2026-12-29T17:28:31+00:00 · Trả nợ các sổ sau #1557 theo thứ tự nào?

- Phương án: (1) Đối chiếu theo ID, sửa theo cụm có ca tái hiện và Gate, tách việc cần chủ hoặc ngày đo · (2) Đóng theo tuổi và theo tổng số
- Chọn: Đối chiếu theo ID, sửa theo cụm có ca tái hiện và Gate, tách việc cần chủ hoặc ngày đo
- Lý do (tiêu chí chất lượng cuối): 48 task, 366 phát hiện và 27 mục Git có giao nhau. Ưu tiên lỗi kiểm tra báo đạt sai có thể thử ngoại tuyến, giữ rủi ro có hạn và mọi điều kiện chặn.
- Đường lùi: Hoàn nguyên từng PR, mở lại ID kèm bằng chứng

### D-1026 · 2026-12-29T17:31:34+00:00 · Bao phủ công cụ Claude Code cho mọi harness, kể cả Write?

- Phương án: (1) Đối chiếu theo thao tác, ưu tiên tool gốc, chỉ dùng tương đương được cấp quyền, kiểm matcher và payload · (2) Gắn bí danh Write vào mọi host
- Chọn: Đối chiếu theo thao tác, ưu tiên tool gốc, chỉ dùng tương đương được cấp quyền, kiểm matcher và payload
- Lý do (tiêu chí chất lượng cuối): Hook không tạo tool của nhà cung cấp. Bảy cấu hình có giao thức khác nhau. Giữ guard và nêu rõ phần phụ thuộc môi trường.
- Đường lùi: Hoàn nguyên riêng PR adapter và bảng tra

### D-1027 · 2026-12-29T17:41:18+00:00 · Kiểm thao tác xoá trong công cụ thay thế Write và Edit thế nào (AUD-SEC-1058)?

- Phương án: (1) Giữ kiểm sửa, thêm xét xoá nguồn bằng cùng luật guard với MCP, không thực thi lệnh · (2) Chỉ kiểm từng đường như sửa tệp
- Chọn: Giữ kiểm sửa, thêm xét xoá nguồn bằng cùng luật guard với MCP, không thực thi lệnh
- Lý do (tiêu chí chất lượng cuối): Bản vá xoá hay dời tệp nguồn và Delete có thể gỡ chính hàng rào. Dùng lại quyết định hiện có và kiểm các đích trong cùng bản vá.
- Đường lùi: Hoàn nguyên riêng thay đổi adapter và mở lại AUD-SEC-1058

### D-1028 · 2026-12-29T17:56:59+00:00 · Rà nguồn hỗ trợ ở #1554 theo cách nào?

- Phương án: (1) Đổi ví dụ cũ sang hợp đồng API v1, kiểm từng nhánh, giữ ngày cũ ở nguồn chưa đọc lại · (2) Chỉ đổi ngày rà ở đầu tài liệu
- Chọn: Đổi ví dụ cũ sang hợp đồng API v1, kiểm từng nhánh, giữ ngày cũ ở nguồn chưa đọc lại
- Lý do (tiêu chí chất lượng cuối): Hai phiên bản API có cấu trúc khác nhau. Cần phân biệt hết hỗ trợ chuẩn, bảo trì mở rộng và trạng thái chưa biết.
- Đường lùi: Hoàn nguyên riêng tài liệu của T-5962

### D-1029 · 2026-12-30T04:19:34+00:00 · Xử lý tên cột CSV trùng sau strip trong SRM?

- Phương án: (1) Báo SRM000 trước khi đọc dữ liệu · (2) Ưu tiên cột đúng chính tả ban đầu
- Chọn: Báo SRM000 trước khi đọc dữ liệu
- Lý do (tiêu chí chất lượng cuối): Hai cột unit_id có thể che giao nhau giữa các nhóm. Từ chối đầu vào mơ hồ giữ kết quả độc lập thứ tự.
- Đường lùi: Hoàn nguyên lát kiểm trùng nếu hợp đồng CSV quy định thứ tự ưu tiên.

### D-1030 · 2026-12-30T04:22:13+00:00 · Sửa hai báo sai còn lại của #1558 thế nào?

- Phương án: (1) Khử đường dẫn lặp và xét dấu nháy trong thẻ iframe · (2) Chỉ ghi giới hạn trong tài liệu
- Chọn: Khử đường dẫn lặp và xét dấu nháy trong thẻ iframe
- Lý do (tiêu chí chất lượng cuối): Đã tái hiện CRD001 và LOC005 trên đầu vào hợp lệ. Giữ đối chứng hai tệp cùng tên và thuộc tính thật.
- Đường lùi: Hoàn nguyên phần sửa theo từng bộ kiểm.

### D-1031 · 2026-12-30T05:26:36+00:00 · Kiểm đích LLM008 trên Windows khi không có dir_fd?

- Phương án: (1) Mở từng thành phần bằng CreateFile, giữ handle và từ chối reparse point · (2) Chỉ kiểm tồn tại bằng Path.is_file và is_dir
- Chọn: Mở từng thành phần bằng CreateFile, giữ handle và từ chối reparse point
- Lý do (tiêu chí chất lượng cuối): Hai test Windows đỏ. Giữ handle không chia sẻ quyền ghi hay xoá trong lúc kiểm giúp tránh đổi thư mục giữa các bước. Giữ nguyên dir_fd trên POSIX.
- Đường lùi: Hoàn nguyên nhánh Windows và giữ lỗi LLM008 ở trạng thái mở

### D-1032 · 2026-12-30T06:10:15+00:00 · Phân biệt ảnh trên thư mục Windows hỗ trợ tên khác hoa thường thế nào?

- Phương án: (1) Dùng tên thực giữ nguyên hoa thường và kiểm alias theo hệ tệp · (2) Dựa vào phép so sánh của WindowsPath
- Chọn: Dùng tên thực giữ nguyên hoa thường và kiểm alias theo hệ tệp
- Lý do (tiêu chí chất lượng cuối): Hai tệp Logo.png và logo.png trên WSL có samefile trả False nhưng WindowsPath so bằng nhau. Đường qua liên kết rồi .. lại có thể cùng tệp trên Windows.
- Đường lùi: Hoàn nguyên riêng thay đổi nhận diện tên nếu hợp đồng đường dẫn thay đổi.

### D-1033 · 2026-12-30T07:15:57+00:00 · Cắt phiên bản nào sau v3.52.0?

- Phương án: (1) 3.53.0 · (2) 3.52.1
- Chọn: 3.53.0
- Lý do (tiêu chí chất lượng cuối): Có bổ sung hỗ trợ công cụ và hành vi kiểm mới bên cạnh sửa lỗi. G7 tại 348885c1 trả GO. Chủ repo yêu cầu phát hành.
- Đường lùi: Dừng ứng viên trước ký hoặc phát hành bản sửa kế tiếp, giữ nguyên tag đã công bố.

### D-1034 · 2026-12-30T09:22:28+00:00 · HAR-1111 xử lý worktree đã mất thư mục thế nào?

- Phương án: (1) Giữ toàn bộ nhánh đến khi prune · (2) Giữ nhánh liên quan và kiểm tra, khóa HEAD từ bản ghi quản trị duy nhất
- Chọn: Giữ nhánh liên quan và kiểm tra, khóa HEAD từ bản ghi quản trị duy nhất
- Lý do (tiêu chí chất lượng cuối): Ca kho tạm tái hiện nhánh độc lập bị giữ. 34 test qua, vẫn dừng khi rebase, bisect hoặc bản ghi không rõ.
- Đường lùi: Hoàn nguyên bản sửa HAR-1111 để giữ mọi nhánh khi thiếu worktree.

### D-1035 · 2026-12-30T10:17:00+00:00 · HAR-479 báo trước biến môi trường bị lọc thế nào?

- Phương án: (1) Sao chép quy tắc sang doctor · (2) Dùng chung bộ lọc với deploy, giữ hợp đồng dev trong bản cảnh báo
- Chọn: Dùng chung bộ lọc với deploy, giữ hợp đồng dev trong bản cảnh báo
- Lý do (tiêu chí chất lượng cuối): 32 kiểm thử qua. Không lộ giá trị và tránh lệch bộ lọc. D-551 yêu cầu cảnh báo trước khi đổi mặc định.
- Đường lùi: Hoàn nguyên phần cảnh báo doctor.

### D-1036 · 2026-12-30T10:54:15+00:00 · HAR-622 nhận cwd có ổ đĩa từ Git Bash thế nào?

- Phương án: (1) Chỉ cảnh báo khi nghi ngờ · (2) Nhận đường tuyệt đối bản địa tại chỗ đọc payload và giữ đường POSIX
- Chọn: Nhận đường tuyệt đối bản địa tại chỗ đọc payload và giữ đường POSIX
- Lý do (tiêu chí chất lượng cuối): Git Bash thật chạy sai gốc 6/9 ca dù cổng xanh. Sau sửa 9/9 ca chỉ tạo dấu ở đúng checkout. Giữ nguyên cách xét đường tương đối và ranh giới repo.
- Đường lùi: Hoàn nguyên lát HAR-622, chạy gate thủ công tại worktree trước khi đẩy.

### D-1037 · 2026-12-30T11:33:46+00:00 · Chốt thiết kế nhận nguyên tử và trần chi phí toàn ý tưởng F-113 (HAR-392) trước T-3862?

- Phương án: (1) Hàng đợi bằng nhãn · (2) Điều phối tự host một máy, giao dịch SQLite và giữ ngân sách theo mã thao tác · (3) Cơ sở dữ liệu cụm nhiều máy
- Chọn: Điều phối tự host một máy, giao dịch SQLite và giữ ngân sách theo mã thao tác
- Lý do (tiêu chí chất lượng cuối): Hai kết nối tranh lượt chỉ một bên nhận. Hai khoản 60 trên 100 chỉ cấp một, không trừ lại khi phát trùng. ADR-0209. Giữ Draft đến khi T-3862 đủ điều kiện triển khai.
- Đường lùi: Dừng cấp lượt, giữ sổ và đối soát trước khi nhận thủ công.

### D-1038 · 2026-12-30T12:43:42+00:00 · HAR-618: bằng chứng CI khi kho không có check bắt buộc?

- Phương án: (1) Chỉ loại tên đã biết · (2) Khai danh sách tên job kiểm mã trong xt.yaml ở nhánh đích, thiếu bằng chứng thì human
- Chọn: Khai danh sách tên job kiểm mã trong xt.yaml ở nhánh đích, thiếu bằng chứng thì human
- Lý do (tiêu chí chất lượng cuối): Ngày 30/12 hai ca tên ghép trả merge sai. Danh sách loại trừ không bao quát tên riêng. Chính sách ở nhánh đích tránh PR tự cấp quyền.
- Đường lùi: Trước phát hành giữ bản hiện hành và yêu cầu xác nhận thủ công khi chưa đủ bằng chứng.

### D-1039 · 2026-12-31T00:51:34+00:00 · Xử lý nợ G7 và hồi quy gitdir của Git Windows thế nào?

- Phương án: (1) Dựng ghim, nhận đúng hai cách viết gitdir, kiểm lại rồi quét delta và verify toàn bộ · (2) Giữ chặn dọn nhánh trên Windows, hoãn G7
- Chọn: Dựng ghim, nhận đúng hai cách viết gitdir, kiểm lại rồi quét delta và verify toàn bộ
- Lý do (tiêu chí chất lượng cuối): Ca worktree mất trên Windows thất bại vì Git ghi dấu gạch xuôi. So byte cả đường dẫn vẫn giữ phân biệt hoa thường và kiểm bản ghi duy nhất.
- Đường lùi: Hoàn nguyên PR dọn nhánh nếu kiểm tra Windows hoặc kiểm trạng thái bận thất bại.

### D-1040 · 2026-12-31T03:11:35+00:00 · Trả toàn bộ nợ tại 019e2640 theo cách nào?

- Phương án: (1) Đóng đồng loạt theo tuổi · (2) Theo từng nhóm, đối chiếu lại và kiểm độc lập từng lỗi
- Chọn: Theo từng nhóm, đối chiếu lại và kiểm độc lập từng lỗi
- Lý do (tiêu chí chất lượng cuối): Có 284 mục mở và 50 mục chấp nhận, gồm 17 đỏ hoặc cam. Giữ phạm vi D-1006 và các giới hạn về quyền. Sửa ngay phần có bằng chứng, giữ nguyên mục cần môi trường thật. DOC-134 dùng sổ thủ công, DOC-304 trỏ bảng quy mô.
- Đường lùi: Hoàn nguyên từng PR và mở lại hàng tương ứng.

### D-1041 · 2026-12-31T05:43:51+00:00 · Đính chính các ADR đã chấp nhận mà vẫn tra được từ số cũ bằng cách nào?

- Phương án: (1) Sửa lại từng văn bản đã chấp nhận · (2) Ghi quan hệ thay thế trong chỉ mục, kiểm liên kết ngược và giữ nguyên ADR cũ
- Chọn: Ghi quan hệ thay thế trong chỉ mục, kiểm liên kết ngược và giữ nguyên ADR cũ
- Lý do (tiêu chí chất lượng cuối): Đối chiếu tại 7f8cd24f cho thấy giao diện perf compare và ma trận CI đã khác ví dụ cũ. Chỉ mục có thể kiểm máy và giữ nguyên bằng chứng lịch sử.
- Đường lùi: Hoàn nguyên phần chỉ mục và kiểm tra liên quan, lập ADR thay thế nếu cần.

### D-1042 · 2026-12-31T06:46:08+00:00 · HAR-627: bù sự kiện merged bị thiếu trên đường chỉ chạy merge-watch thế nào?

- Phương án: (1) Gọi thêm pr next trên mạng sau mỗi lần thấy MERGED · (2) Dùng bằng chứng REST đã ghim trong lần đọc hiện tại, chỉ ghi vào lát đã theo dõi đúng PR và head
- Chọn: Dùng bằng chứng REST đã ghim trong lần đọc hiện tại, chỉ ghi vào lát đã theo dõi đúng PR và head
- Lý do (tiêu chí chất lượng cuối): Sau #1586 còn thiếu #1580 và #1581. pr next ghi bù đúng 13955f9a và 019e2640. Tái sử dụng dữ liệu thật, giữ số lần gọi API và không tạo quyền ghi từ xa.
- Đường lùi: Gỡ nối sự kiện từ watch, duy trì lời nhắc ADR-0197 và dữ liệu hiện có.

### D-1043 · 2026-12-31T14:18:51+00:00 · Tích hợp cải thiện giao diện vào 3.x mà không nhân đôi công việc thế nào?

- Phương án: (1) Mở ngay thư viện 20 màn và thay quy trình thiết kế mặc định · (2) Trả nợ kiểm UI trước, dùng luồng thành viên T-5864 làm mẫu cùng T-5880…5883, đo trước khi nhân rộng
- Chọn: Trả nợ kiểm UI trước, dùng luồng thành viên T-5864 làm mẫu cùng T-5880…5883, đo trước khi nhân rộng
- Lý do (tiêu chí chất lượng cuối): Mốc a86fa6e3 có ba bộ diện mạo và các task đã lập. Sáu cặp vòng 2 có tỷ lệ chi phí dựng trung bình 1,95 và chênh thị giác chưa chắc chắn. D-1006 giới hạn giai đoạn hiện tại ở nâng cấp và trả nợ. Giữ chính sách duyệt và kiểm của dự án.
- Đường lùi: Nếu luồng không đạt, giữ quy trình hiện hành, lùi riêng thay đổi gây lỗi và mở lại ID liên quan. Bảo toàn kết quả đo và các ca hồi quy.

### D-1044 · 2026-12-31T14:35:13+00:00 · Ưu tiên UI/UX theo yêu cầu chủ dự án thế nào trong 3.x?

- Phương án: (1) Tạo thêm bộ giao diện và bước duyệt riêng · (2) Đặt bản sắc và hiệu quả vào brief cùng phép thử hiện có, thực hành trên Tổng quan và Thư viện khi trả nợ tiếp cận T-5975
- Chọn: Đặt bản sắc và hiệu quả vào brief cùng phép thử hiện có, thực hành trên Tổng quan và Thư viện khi trả nợ tiếp cận T-5975
- Lý do (tiêu chí chất lượng cuối): Dùng cùng truy vấn BASE-SEC, kết quả đầu nằm ở y=814 trên màn 390 x 900. Mục tiêu là đưa vào nửa trên, giữ bàn phím, đo số lần đọc API và không thêm phụ thuộc. Dùng lại ba bộ diện mạo và bằng chứng sẵn có.
- Đường lùi: Lùi riêng phần trình bày, giữ ca kiểm hành vi và mốc đo. Không thay quyền hoặc đường thiết kế mặc định.

### D-1045 · 2026-12-31T14:51:28+00:00 · Sau khi chốt PLAN có sản phẩm UI, ai chọn hướng và kiểm công nghệ khi nào?

- Phương án: (1) Giữ phác thảo nhẹ và tự chọn như cũ · (2) Dựng bảy UI tương tác dùng chung nghiệp vụ, kiểm công nghệ tại lúc dựng, đề xuất một và chờ người chọn qua sổ thiết kế
- Chọn: Dựng bảy UI tương tác dùng chung nghiệp vụ, kiểm công nghệ tại lúc dựng, đề xuất một và chờ người chọn qua sổ thiết kế
- Lý do (tiêu chí chất lượng cuối): Chủ dự án yêu cầu bảy bản cho mỗi dự án và giữ quyền chọn. Tái dùng cổng người duyệt, hạn chế chi phí nhân bảy phần dữ liệu và kiểm.
- Đường lùi: Phục hồi mẫu và định tuyến cũ cho PLAN mới, giữ bằng chứng và lịch sử duyệt đã có.

### D-1046 · 2027-01-01T03:13:17+00:00 · Dọn 23 nhánh trên origin để tạo được nhánh mới theo WF-GIT-022 thế nào (thay phần giữ ref của D-1017)?

- Phương án: (1) Giữ ref theo D-1017, không mở được PR mới · (2) Lưu bundle mọi ref ngoài cây repo, xoá 23 nhánh, gỡ worktree sạch
- Chọn: Lưu bundle mọi ref ngoài cây repo, xoá 23 nhánh, gỡ worktree sạch
- Lý do (tiêu chí chất lượng cuối): Chủ dự án đồng ý ngày 01/01. SHA của 21 nhánh khớp bảng BRANCHES; hai nhánh còn lại không có nội dung riêng ngoài main. Guard chặn agent xoá ref nên chủ tự chạy lệnh.
- Đường lùi: git fetch từ bundle rồi đẩy lại nhánh cần dùng

### D-1047 · 2027-01-01T03:44:22+00:00 · Duyệt PLAN-harden-focus-2027-01-01 (thứ tự, hai chỗ làm, quy tắc giữ phạm vi, T-5978 đến T-5983)?

- Phương án: (1) Giữ thứ tự cũ, nhiều luồng song song · (2) Duyệt kế hoạch dồn sức cho chu trình x-shop
- Chọn: Duyệt kế hoạch dồn sức cho chu trình x-shop
- Lý do (tiêu chí chất lượng cuối): Chủ dự án duyệt ngày 01/01. Chỉ số chính của lộ trình chưa có lượt đủ chu trình.
- Đường lùi: Hoàn nguyên PR kế hoạch, thứ tự cũ còn nguyên vì không đổi hạn task gốc

### D-1048 · 2027-01-01T06:39:00+00:00 · T-5982: sáu task tra cứu ngữ cảnh T-5518…T-5523 làm gì?

- Phương án: (1) Bỏ, mở task mới nếu có dữ liệu hoặc ranker mới · (2) Giữ hoãn tới 2027-03-31
- Chọn: Bỏ, mở task mới nếu có dữ liệu hoặc ranker mới
- Lý do (tiêu chí chất lượng cuối): D-853 đã dừng nhánh này và không có người dùng nào bị chặn; chủ dự án giao phiên tự quyết
- Đường lùi: bỏ tick ở PLAN-context-retrieval và khôi phục hàng OPEN-TASKS

### D-1049 · 2027-01-01T06:39:01+00:00 · T-5982: các việc chờ tiền, khoá thật, quyền quản trị hoặc người thao tác?

- Phương án: (1) Không chi tiền, không đổi cấu hình GitHub; giữ hạn đã hẹn, T-5904 ghi thiếu số kỳ D7 và dời tới kỳ D30 2027-01-25 · (2) Bỏ hết các việc này
- Chọn: Không chi tiền, không đổi cấu hình GitHub; giữ hạn đã hẹn, T-5904 ghi thiếu số kỳ D7 và dời tới kỳ D30 2027-01-25
- Lý do (tiêu chí chất lượng cuối): giữ đường lùi, không mở chi phí hay quyền mới khi chủ dự án chỉ giao tự quyết trong repo. Hạn: đo tốn tiền T-5218/5778/5780/5784 2027-03-05; phiên thật T-5275/5760/3554 2027-02-19; quản trị T-4007/5020/1834 2027-02-12; T-5875 2027-02-28; XT_STEWARD_TOKEN và Dependabot security updates giữ tắt; giữ nhường chỗ D-1044/D-1045
- Đường lùi: sửa hạn ở OPEN-TASKS và ghi quyết định mới

### D-1050 · 2027-01-01T06:39:02+00:00 · T-5982: phân loại mục xanh (AUDIT-TRIAGE-2027-01-01)?

- Phương án: (1) Duyệt làm thứ tự ưu tiên: A giữ hạn, dời và gộp nhóm B, mục đề xuất đóng chỉ đóng sau khi kiểm từng mục · (2) Đóng ngay 11 mục đề xuất đóng
- Chọn: Duyệt làm thứ tự ưu tiên: A giữ hạn, dời và gộp nhóm B, mục đề xuất đóng chỉ đóng sau khi kiểm từng mục
- Lý do (tiêu chí chất lượng cuối): phân loại mới dựa trên dòng tóm tắt, chưa tái hiện nên chưa đủ bằng chứng để đóng
- Đường lùi: bỏ phân loại, sổ audit chưa đổi

### D-1051 · 2027-01-01T14:16:45+00:00 · Áp dụng mức khuyến nghị trở lên cho UI/UX thế nào?

- Phương án: (1) Chỉ sửa hướng dẫn thiết kế · (2) Đồng bộ yêu cầu, skill, mẫu và phép thử với các tiêu chí nâng cao đã chọn
- Chọn: Đồng bộ yêu cầu, skill, mẫu và phép thử với các tiêu chí nâng cao đã chọn
- Lý do (tiêu chí chất lượng cuối): Theo yêu cầu chủ dự án, kết quả đối chiếu Knowns UI và stored ngày 2027-01-01 cho thấy kiểm tra mặc định còn bỏ lọt nút nhỏ và chữ mờ. Tách ngưỡng nội bộ khỏi tuyên bố tuân thủ WCAG.
- Đường lùi: Hoàn nguyên thay đổi chính sách và bộ kiểm cùng nhau nếu quyết định bị thay thế.

### D-1052 · 2027-01-01T14:25:22+00:00 · Chuẩn hóa phong cách và hiệu ứng giao diện bằng cách nào?

- Phương án: (1) Áp một bộ hiệu ứng chung · (2) Chọn theo tác vụ, định nghĩa biến thể tĩnh và phép thử theo từng hiệu ứng
- Chọn: Chọn theo tác vụ, định nghĩa biến thể tĩnh và phép thử theo từng hiệu ứng
- Lý do (tiêu chí chất lượng cuối): ADR-0179 ghi nhận lựa chọn thẩm mỹ thiếu đồng thuận. Đo kết quả thao tác và khả năng phục hồi giúp so sánh các hướng khác nhau.
- Đường lùi: Gỡ bảng tham chiếu khỏi quy trình chọn hướng, giữ quy tắc nghiệm thu hiện hành.

### D-1053 · 2027-01-01T15:13:39+00:00 · Ghép UI nâng cao và nghiên cứu chống giao diện rập khuôn vào đâu?

- Phương án: (1) Thêm skill riêng và mở bộ mẫu cho mọi ngành ngay · (2) Nối PLAN UI hiện có, kiểm sai lệch trước và thử mù trên hai luồng trước khi đổi mặc định
- Chọn: Nối PLAN UI hiện có, kiểm sai lệch trước và thử mù trên hai luồng trước khi đổi mặc định
- Lý do (tiêu chí chất lượng cuối): Mẫu am.css qua kiểm cũ, phiếu đánh giá đã có phép đổi logo. Mười repo cho thấy điểm tĩnh phụ thuộc đầu vào. Giữ hạn an toàn và T-5975, hoãn nhân rộng mẫu để dành chỗ cho kiểm thực tế.
- Đường lùi: Dừng các lát T-5984…5991 chưa làm theo quy trình PLAN, giữ mốc cũ và lùi riêng từng PR gây hồi quy.

### D-1055 · 2027-01-02T04:49:04+00:00 · T-5975 kiểm được lời đọc của trình đọc màn hình trong phiên Linux bằng cách nào?

- Phương án: (1) Chờ thiết bị có NVDA hoặc VoiceOver · (2) Chạy Orca thực qua AT-SPI và Firefox trong container tách mạng, chỉ ghi lại câu ứng dụng trên dự án tạm
- Chọn: Chạy Orca thực qua AT-SPI và Firefox trong container tách mạng, chỉ ghi lại câu ứng dụng trên dự án tạm
- Lý do (tiêu chí chất lượng cuối): PLAN đòi trình đọc thật. Theo dõi đầu ra lời nói cùng thao tác bàn phím kiểm được số lần và nội dung câu. Tách riêng các tổ hợp chưa thử, không suy rộng kết quả.
- Đường lùi: Mở lại phát hiện khi có sai khác trong phép thử lặp hoặc trên tổ hợp mới.

### D-1056 · 2027-01-02T05:29:18+00:00 · Duyệt PLAN-harden-target-l4 theo yêu cầu chủ dự án ngày 02/01/2027 về L4, tự gộp và pr next ở khung và dự án đích?

- Phương án: (1) Giữ mẫu L3 và yêu cầu từng người chỉnh khi cài mới · (2) Đồng bộ mẫu mới và autonomous với L4 của khung, giữ safe và lựa chọn của từng kho đã cài
- Chọn: Đồng bộ mẫu mới và autonomous với L4 của khung, giữ safe và lựa chọn của từng kho đã cài
- Lý do (tiêu chí chất lượng cuối): Bản cài trống tạo L3, khác hồ sơ phiên L4. Dùng chung mức khi khởi tạo, vẫn xét CI, review, ghim head, điều kiện canary và quyền riêng của từng kho. Không ghi đè chính sách cũ khi nâng.
- Đường lùi: Đặt lại mẫu và autonomous về L3, dùng PR riêng của dự án đã cài để đổi chính sách.
