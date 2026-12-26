# Nhật ký quyết định tự duyệt — tháng 11/2026

> Bản tháng của [`DECISIONS.md`](DECISIONS.md) (cách T-3651): 106 mục D-292…D-400 (2026-11-01…08; đợt 2 D-311…D-330 dời 2026-11-04, đợt 3 D-331…D-333, đợt 4 D-334…D-338, đợt 5 D-340, đợt 6 D-341…D-343, đợt 7 D-344…D-347 đợt 8 D-348, D-351 đợt 9 D-356 và đợt 10 D-357, D-360 dời 2026-11-05; không có D-339, D-349, D-350 — số bỏ hẳn; đợt 11 D-352…D-400 dời 2026-11-17) dời nguyên văn để `docs/autopilot` còn trong trần byte (ADR-0043, không nới trần). `loop decide` vẫn ghi vào `DECISIONS.md`; mọi công cụ đọc cả bản tháng. Không sửa mục cũ — đổi ý ghi quyết định mới "thay D-NNN".
> Đợt cuối 2026-12-26: 226 mục D-418…D-679, tháng 11 đã khép.

### D-292 · 2026-11-01T03:17:20+00:00 · Duyệt PLAN-upgrade-2026-11-01 (ADR-0061 Adaptive Agent theo nhận định chủ dự án; stored ưu tiên 1-3; sửa batch audit delta) và cách máy hoá ADR-0061

- Phương án: (1) Bảng topology máy đọc, mặc định self, giữ hai tầng executor cho parallel, đợt 4, rethink tối đa 1 mỗi PR, thêm KPI thời gian vào loop stats; 7 lát mỗi lát một PR, tự làm (topo self), lát chạm harness topo review · (2) Giữ mặc định giao executor và chờ số đo LOOP-ORCH-020 như ADR-0045 · (3) Bỏ hẳn executor và executor-deep, chỉ một agent cộng reviewer
- Chọn: Bảng topology máy đọc, mặc định self, giữ hai tầng executor cho parallel, đợt 4, rethink tối đa 1 mỗi PR, thêm KPI thời gian vào loop stats; 7 lát mỗi lát một PR, tự làm (topo self), lát chạm harness topo review
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: khớp thực tế vận hành phiên 2026-10-31 và dữ kiện sống 2026-11-01 (Harness design: đơn giản nhất, chỉ tăng khi cần; ROI: cost per task, PR cycle time); tiêu chí 2: đường lùi một dòng topo parallel trả hành vi cũ; tiêu chí 3: số đo LOOP-ORCH-020 vẫn chạy và có thêm trục thời gian; chủ dự án có quyền cuối, số 4 và 1 rethink ghi là khởi điểm tự đặt; phương án 2 không bao giờ có số, phương án 3 mất chuyển cấp ADR-0029
- Đường lùi: Revert PR từng lát; PLAN ghi topo parallel cho mọi task; max_rethink 0

### D-293 · 2026-11-01T04:33:04+00:00 · T-3606: khung chưa có scanner prompt-assets-scan (chỉ bảng ai-security.md:106 trỏ script dự án đích) — lát này làm gì?

- Phương án: (1) Tài liệu trước: SEC-AI-018 thêm luật XT-H-024 (lời bỏ xác nhận/không từ chối, gói không ghim, quét README/docs), CMP-LIC-024 mới cho XT-H-026; scanner thành T-3613 đợt kế (lát ≤ 150 dòng, mỗi lát một PR) · (2) Hiện thực xt.py prompt-assets-scan ngay (4 luật cũ + 2 mới + miễn trừ + test, ~300 dòng) trong lát này
- Chọn: Tài liệu trước: SEC-AI-018 thêm luật XT-H-024 (lời bỏ xác nhận/không từ chối, gói không ghim, quét README/docs), CMP-LIC-024 mới cho XT-H-026; scanner thành T-3613 đợt kế (lát ≤ 150 dòng, mỗi lát một PR)
- Lý do (tiêu chí chất lượng cuối): Đúng/an toàn ngang nhau (luật đã có nhà, scanner là công cụ cưỡng chế); phương án 1 nhỏ, đảo ngược được, đúng trần lát của ADR-0061; scanner là feature riêng cần spec miễn trừ + fixture, ghi task T-3613 kèm Gate test
- Đường lùi: Bỏ T-3613, sửa lại chữ SEC-AI-018/CMP-LIC-024 về bản trước (giữ ID)

### D-294 · 2026-11-01T04:46:03+00:00 · ADR-0060 (sáu skill theo tác vụ, #365) chưa có D-NNN — ghi hồi tố cách nào? (AUD-DOC-133)

- Phương án: (1) Ghi D-NNN hồi tố 2026-11-01 xác nhận phiên chính đã tự duyệt ADR-0060 theo tiêu chí chất lượng cuối; dòng Trạng thái ADR-0060 dẫn D-NNN kèm chữ 'hồi tố' · (2) Để trống, coi ADR-0060 là quyết định của chủ repo (yêu cầu 2026-10-31) không cần D-NNN
- Chọn: Ghi D-NNN hồi tố 2026-11-01 xác nhận phiên chính đã tự duyệt ADR-0060 theo tiêu chí chất lượng cuối; dòng Trạng thái ADR-0060 dẫn D-NNN kèm chữ 'hồi tố'
- Lý do (tiêu chí chất lượng cuối): AGENTS.md §4: quyết định chuyên môn phiên chính tự duyệt phải có D-NNN; ADR-0060 là thiết kế (chọn 6 skill, mẫu) dù yêu cầu từ chủ repo; ghi hồi tố giữ dấu vết, không sửa lịch sử
- Đường lùi: Xoá câu dẫn D-NNN ở ADR-0060 (giữ mục D trong sổ)

### D-295 · 2026-11-01T11:05:35+00:00 · Máy hoá cấu hình review/merge mới của chủ dự án 2026-11-01 (review 1 lần, 3 mức rủi ro, cổng production) cho khung và dự án đích thế nào?

- Phương án: (1) ADR-0062 thay ADR-0059 §1-2: review 1 lần; 🔴 sửa trong 1 commit rồi pr debt --fixed (không review lại), 🟠/🟢 ghi nợ; rủi ro thấp = làn nhanh (CI + tự rà diff, máy merge ghim head); trung bình = làn chuẩn, 1 review logic/phạm vi/test; cao = ngoại lệ cứng + schema/migration, review độc lập bắt buộc kể cả pha build; release-check thêm hàng migration/rollback/acceptance · (2) Chỉ sửa tài liệu/skill, giữ máy ADR-0059 (review 2 lần) — kỷ luật thay máy · (3) Review 1 lần nhưng 🔴 vẫn cần review lại delta sau sửa (giữ một phần ADR-0059)
- Chọn: ADR-0062 thay ADR-0059 §1-2: review 1 lần; 🔴 sửa trong 1 commit rồi pr debt --fixed (không review lại), 🟠/🟢 ghi nợ; rủi ro thấp = làn nhanh (CI + tự rà diff, máy merge ghim head); trung bình = làn chuẩn, 1 review logic/phạm vi/test; cao = ngoại lệ cứng + schema/migration, review độc lập bắt buộc kể cả pha build; release-check thêm hàng migration/rollback/acceptance
- Lý do (tiêu chí chất lượng cuối): Đúng chữ chủ dự án (người có quyền cuối, ADR-0008): 'chỉ review 1 lần: nghiêm trọng thì sửa, cam/xanh ghi nợ cho merge'. An toàn: 🔴 vẫn không ghi nợ (phải sửa, ghi đã sửa ở sổ tại head), cao rủi ro không hoãn review ở pha build (chặt hơn ADR-0037), audit cuối pha quét lại diff là lưới đỡ cho bản sửa không review lại; giữ đường lùi (revert ADR + REVIEW_ROUNDS). PA2 trái luật mới (PR vẫn đứng ở lượt 2); PA3 trái 'chỉ review 1 lần'.
- Đường lùi: Revert PR của ADR-0062: REVIEW_ROUNDS=2 và _debt_problem cũ (ADR-0059), bỏ hàng release-check mới; dự án đích nâng khung bản kế

### D-296 · 2026-11-01T14:49:58+00:00 · Kế hoạch sửa audit cuối pha 2026-11-01 (0 🔴, 6 🟠 mới, 7 🟢; 4 🟠 là hồi quy của đợt)?

- Phương án: (1) Ba đợt theo nhà file: guard (SEC-270/271, PERF-004, + nợ SEC-254/256) · xt.py (SEC-272, CODE-034, HAR-181/182 + 🟢 scanner rẻ) · tài liệu (DOC-162…165, XFEAT-043, HAR-185/187); mỗi đợt 1 PR, test đỏ trước, review 1 lần theo ADR-0062; rồi audit delta lại 7 nhóm chưa quét · (2) Một PR gộp mọi 🟠 · (3) Ghi nợ hết, sang đợt kế
- Chọn: Ba đợt theo nhà file: guard (SEC-270/271, PERF-004, + nợ SEC-254/256) · xt.py (SEC-272, CODE-034, HAR-181/182 + 🟢 scanner rẻ) · tài liệu (DOC-162…165, XFEAT-043, HAR-185/187); mỗi đợt 1 PR, test đỏ trước, review 1 lần theo ADR-0062; rồi audit delta lại 7 nhóm chưa quét
- Lý do (tiêu chí chất lượng cuối): Đúng/an toàn: hồi quy guard (perf treo hook, sed/+= lọt) sửa trước; PR theo nhà file nhỏ, review 1 lần đủ tập trung; PA2 quá lớn (>150 dòng, nhiều nhà); PA3 để lỗ bảo mật đã tái hiện
- Đường lùi: Revert PR từng đợt

### D-297 · 2026-11-01T16:50:34+00:00 · Quét lại T-3623: 5 🟠 mới (guard sed bậc hai, awk stdin, API shell Perl/Ruby/PHP, printf -v PS4; test perf xanh giả) — làm gì?

- Phương án: (1) Đợt 5 một PR guard sửa cả 5 (test đỏ trước, OR với luật cũ, bench), rồi Đợt 6 quét lại DOC/XFEAT/HAR cụm nhỏ · (2) Ghi nợ hết, sang cắt bản
- Chọn: Đợt 5 một PR guard sửa cả 5 (test đỏ trước, OR với luật cũ, bench), rồi Đợt 6 quét lại DOC/XFEAT/HAR cụm nhỏ
- Lý do (tiêu chí chất lượng cuối): 4/5 là lỗ guard đã tái hiện chạy thật (lệnh nguy hiểm lọt) — tiêu chí (1) an toàn; cùng nhà file nên một PR; PA2 để lỗ bảo mật vào bản phát hành
- Đường lùi: Revert PR đợt 5

### D-298 · 2026-11-01T17:44:20+00:00 · Sau PLAN-fix-2026-11-01 (#389–#392), máy đòi audit delta lại các PR sửa — làm tiếp hay dừng đợt?

- Phương án: (1) Dừng đợt: không quét delta lặp các PR sửa (đã review 1 lần theo ADR-0062); audit tổng thể kế tiếp ở đầu đợt /complete trước khi cắt 3.30.0, gom nợ còn lại (🟠 SEC-276/287/288/290/291/292, HAR-182 phần còn lại + 🔴 guard có từ trước) thành PLAN mới · (2) Quét delta tiếp sau mỗi đợt sửa
- Chọn: Dừng đợt: không quét delta lặp các PR sửa (đã review 1 lần theo ADR-0062); audit tổng thể kế tiếp ở đầu đợt /complete trước khi cắt 3.30.0, gom nợ còn lại (🟠 SEC-276/287/288/290/291/292, HAR-182 phần còn lại + 🔴 guard có từ trước) thành PLAN mới
- Lý do (tiêu chí chất lượng cuối): Cấu hình chủ dự án 2026-11-01: audit tổng thể MỘT lần cuối mỗi giai đoạn + review 1 lần mỗi PR; quét lặp các bản sửa đã cho thấy mỗi lượt sinh 🟠 mới ở chính bản sửa (vòng không hội tụ, chi phí lớn); nợ đã có ID ở sổ, release-check vẫn NO-GO nên không phát hành mang nợ
- Đường lùi: Chạy /audit delta 457a69e..HEAD bất kỳ lúc nào

### D-299 · 2026-11-01T23:29:52+00:00 · Đầu /complete trước 3.30.0: sổ còn 18 🔴 + 26 🟠 lách bộ phân tích bash của guard (AUD-SEC-180…292) — sửa thế nào?

- Phương án: (1) Vá từng phát hiện như các đợt trước (mỗi ca một luật nhận dạng) · (2) Tập con chuẩn: guard chặn (BUDGET, fail-closed) mọi cấu trúc nó không mô phỏng chắc ở vùng mã (backtick, comment có nháy, IFS mở rộng, bảng alias, ~N, PID-rồi-ngoặc, brace có thăng, nháy không đóng, bash -c/eval thân động, ghi biến prompt, ống vào shell) + lệnh gh đăng nội dung chỉ nhận thân chữ nguyên văn/file chữ — ADR-0063 · (3) Chấp nhận rủi ro các 🔴 lách cố ý (chủ + hạn), dựa vào bộ phân loại Auto
- Chọn: Tập con chuẩn: guard chặn (BUDGET, fail-closed) mọi cấu trúc nó không mô phỏng chắc ở vùng mã (backtick, comment có nháy, IFS mở rộng, bảng alias, ~N, PID-rồi-ngoặc, brace có thăng, nháy không đóng, bash -c/eval thân động, ghi biến prompt, ống vào shell) + lệnh gh đăng nội dung chỉ nhận thân chữ nguyên văn/file chữ — ADR-0063
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: đóng theo lớp thay vì từng ca — #372 cho thấy vá từng ca không hội tụ (7 lượt review, mỗi lượt lộ ca mới); (3) đơn giản, test được: luật cấu trúc ngắn, mỗi lớp một test; đo trên 1567 lệnh Bash thật của các phiên: vùng mã chạm luật mới ~24 lệnh (đều là backtick trong message commit nháy kép — bash thực thi thật, tức lỗi) → chặn oan ~0; PA3 để 🔴 an toàn vào bản phát hành (vi phạm tiêu chí 1)
- Đường lùi: Revert PR của từng lớp; luật mới OR với luật cũ nên gỡ một lớp không mở lại lớp khác

### D-300 · 2026-11-01T23:53:42+00:00 · Duyệt PLAN-harden-2026-11-01 (/complete trước 3.30.0): 7 lát — A–D guard theo ADR-0063, E xt.py, F sổ (🟢 nợ review), G release-check

- Phương án: (1) Duyệt nguyên PLAN, mỗi lát một PR, lát guard một review tập trung trước merge · (2) Gộp lát A–D thành một PR guard lớn
- Chọn: Duyệt nguyên PLAN, mỗi lát một PR, lát guard một review tập trung trước merge
- Lý do (tiêu chí chất lượng cuối): (1) an toàn + (2) đường lùi: mỗi lớp một PR revert được độc lập; PR ≤ ~150 dòng mã theo luật harden; (3) test được: mỗi lát có mẫu tái hiện của sổ làm test đỏ trước; PA2 vượt trần dòng và khó review
- Đường lùi: Sửa PLAN (bỏ/tách task) bằng D mới; loop init lại

### D-301 · 2026-11-02T03:21:39+00:00 · Lát C (T-3632) sau review trước PR (4 🔴): nguồn thân của gh đăng được — danh sách đen từng dạng hay danh sách trắng?

- Phương án: (1) Vá thêm từng dạng reviewer nêu, giữ 17 ca đối chứng cũ ($(ls|wc), $(git log --oneline), xargs -I{}, nhóm < tệp) · (2) Danh sách trắng (ADR-0063 lát C): thân chỉ là chữ nguyên văn, $(cat <<'EOF'…), $(cat tệp nguyên văn), tệp/stdin-chuyển-hướng trên chính gh ở thư mục biết; endpoint api đọc dấu; 17 ca đối chứng cũ thành chặn
- Chọn: Danh sách trắng (ADR-0063 lát C): thân chỉ là chữ nguyên văn, $(cat <<'EOF'…), $(cat tệp nguyên văn), tệp/stdin-chuyển-hướng trên chính gh ở thư mục biết; endpoint api đọc dấu; 17 ca đối chứng cũ thành chặn
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: dấu đi qua được tên tệp (ls), thông điệp commit (guard không chặn commit mang dấu: git log --oneline/%s, show --stat), tr/printf — danh sách đen không hội tụ (ADR-0063, #372). Đo 1567 lệnh Bash thật: luật gh mới đổi 0 quyết định; đường thay thế cho agent: ghi thân ra tệp rồi --body-file (lệnh riêng).
- Đường lùi: Trả _gh_strict_why về a41e64c và expect của 17 ca guard-control-* trong tests/fixtures/autonomy/guard.json
### D-302 · 2026-11-02T04:20:53+00:00 · Kế hoạch sửa sau audit toàn bộ 2026-11-02 (AUDIT-REPORT-2026-11-02-full.md): 3 🟠 mới + 21 🟢, 4 🔴 guard có từ trước — chủ dự án triển khai sau

- Phương án: (1) Ba đợt theo tác động/chi phí: P0 trước 3.30.0 (4 🔴 guard lát C ADR-0063 + SEC-248 tiền tố docs/autopilot, CODE-036 khoá reviews.json, HAR-197 hàng go_no_go_file, HAR-036/198 matcher hook, CI-027 schedule secret-scan, DOC-175 PROGRESS); P1 2–4 tuần (DOC-180 lưu trữ sổ + trần docs, SEC-329 mã lý do làm khoá chính, PERF-013 cache guard kiểm sha256, HAR-199 đo chặn oan, CODE-037/038, CI-028, DEP-010, TEST-051); P2 cần ADR (sandbox/egress bắt buộc cho autopilot, tách xt.py theo lát, nội dung DOC-176…178/181, XFEAT-046) · (2) Gộp tất cả vào PLAN-harden-2026-11-01 đang chạy, không phân đợt · (3) Chỉ sửa 🔴 rồi cắt 3.30.0, hoãn toàn bộ 🟠/🟢
- Chọn: Ba đợt theo tác động/chi phí: P0 trước 3.30.0 (4 🔴 guard lát C ADR-0063 + SEC-248 tiền tố docs/autopilot, CODE-036 khoá reviews.json, HAR-197 hàng go_no_go_file, HAR-036/198 matcher hook, CI-027 schedule secret-scan, DOC-175 PROGRESS); P1 2–4 tuần (DOC-180 lưu trữ sổ + trần docs, SEC-329 mã lý do làm khoá chính, PERF-013 cache guard kiểm sha256, HAR-199 đo chặn oan, CODE-037/038, CI-028, DEP-010, TEST-051); P2 cần ADR (sandbox/egress bắt buộc cho autopilot, tách xt.py theo lát, nội dung DOC-176…178/181, XFEAT-046)
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: 🔴 và 🟠 chạm merge/hàng rào đi trước, mỗi đợt một PR nhỏ đảo ngược được; (3) bền và test được: 🟠 có Gate đỏ trước; P2 đổi cấu trúc nên cần ADR riêng thay vì chèn vào PLAN đang chạy (PA2 phình phạm vi lát guard, PA3 để lại 🟠 CODE-036/HAR-197 làm lệch G7 lặp lại)
- Đường lùi: Sửa thứ tự/đợt bằng D mới; mỗi PR revert độc lập

### D-303 · 2026-11-02T05:16:50+00:00 · ADR-0064 harness đa nhà cung cấp — ba lựa chọn triển khai sau khi chủ dự án trả lời 2026-11-02 (1: cả 6 công cụ; 2: nâng LOOP-HARNESS-022 nếu không làm chậm code; 3: vị trí luật 'cái nào tốt thì làm')

- Phương án: (1) Lát B làm cả 6 adapter (Codex, Gemini CLI, Cursor, Copilot CLI, Grok Build, OpenCode) theo thứ tự OSI trước; LOOP-HARNESS-022 nâng SHOULD → MUST@M chỉ cho phiên autopilot không người trực (doctor kiểm, chủ dự án chấp nhận chi phí cài một lần + allowlist); luật giữ ở .claude/hooks/guard.py làm nhà vật lý duy nhất, thêm chế độ core trung lập, adapter mỏng ở .xtemplates/harness/<tool>/ gọi lõi — không dời thư mục trong 3.x · (2) Như trên nhưng dời guard.py sang .xtemplates/harness/core.py ngay, .claude/hooks chỉ còn shim · (3) Chỉ Codex + Gemini đợt đầu, LOOP-HARNESS-022 giữ SHOULD
- Chọn: Lát B làm cả 6 adapter (Codex, Gemini CLI, Cursor, Copilot CLI, Grok Build, OpenCode) theo thứ tự OSI trước; LOOP-HARNESS-022 nâng SHOULD → MUST@M chỉ cho phiên autopilot không người trực (doctor kiểm, chủ dự án chấp nhận chi phí cài một lần + allowlist); luật giữ ở .claude/hooks/guard.py làm nhà vật lý duy nhất, thêm chế độ core trung lập, adapter mỏng ở .xtemplates/harness/<tool>/ gọi lõi — không dời thư mục trong 3.x
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: MUST@M cho phiên không người trực đóng lỗ 'guard không phải sandbox' ở 5/7 công cụ tắt sandbox mặc định; chi phí là cài một lần + allowlist registry/git, không chạm vòng code (phiên tương tác không bị ép) nên không làm chậm tiến độ; (2) đường lùi: giữ guard.py tại chỗ là diff nhỏ nhất, revert từng adapter độc lập; dời thư mục (PA2) đụng DIR_CAPS, harness.sha256.json, hàng trăm tham chiếu test và cả 3 công cụ đang nạp .claude/settings.json — chỉ xét ở 4.0 cùng mốc 2027-01-21; (3) bền, test được: lõi một nơi, adapter là dữ liệu + fixture theo phiên bản; PA3 bỏ 4 công cụ chủ dự án đã chọn
- Đường lùi: Mỗi adapter một PR revert độc lập; mức LOOP-HARNESS-022 hạ lại bằng D mới + CHANGELOG; dời thư mục làm ADR riêng khi cần

### D-304 · 2026-11-02T05:23:27+00:00 · Gom mọi đề xuất/nâng cấp ngày 2026-11-02 (chủ dự án: 'cập nhật tất cả đề xuất, nâng cấp trong hôm nay rồi tối ưu lại và triển khai') thành một PLAN

- Phương án: (1) Một PLAN-upgrade-2026-11-02 thay PLAN-harden-2026-11-01: 5 task mở của harden chép cùng ID + P0/P1/P2 của D-302 + lát A–E ADR-0064 (D-303), gộp việc trùng (SEC-329↔lát A, DOC-181↔lát A, HAR-036/198↔CI-027/028, TEST-051↔HAR-199), xếp 🔴 guard → 🟠 audit → lõi/sandbox → P1 → adapter → nội dung → sổ/phát hành; để ngoài ARCH-008, DOC-179, PERF-014 · (2) Ba PLAN song song (harden, audit, harness) chạy lần lượt · (3) Chỉ chạy PLAN-harden tới 3.30.0 rồi mới lập PLAN cho audit + ADR-0064
- Chọn: Một PLAN-upgrade-2026-11-02 thay PLAN-harden-2026-11-01: 5 task mở của harden chép cùng ID + P0/P1/P2 của D-302 + lát A–E ADR-0064 (D-303), gộp việc trùng (SEC-329↔lát A, DOC-181↔lát A, HAR-036/198↔CI-027/028, TEST-051↔HAR-199), xếp 🔴 guard → 🟠 audit → lõi/sandbox → P1 → adapter → nội dung → sổ/phát hành; để ngoài ARCH-008, DOC-179, PERF-014
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: 🔴 guard vẫn đi đầu, không task nào làm yếu cổng; một sổ máy đọc (loop status) thay ba; (3) đơn giản, test được: gộp 4 cặp trùng bớt ~4 PR, phụ thuộc sau: rõ trong một file; PA2 ba vòng loop init chồng nhau, PA3 trì hoãn 🟠 CODE-036/HAR-197 làm lệch G7 ngay ở lần cắt 3.30.0; việc để ngoài cần ADR/research riêng (D-142, đợt nội dung)
- Đường lùi: Tách lại PLAN bằng D mới; task giữ ID nên loop init mang bằng chứng theo

### D-305 · 2026-11-02T08:39:37+00:00 · AUD-TEST-052: test_quote_like_repeat_not_cubic đỏ ngẫu nhiên khi cổng chạy song song — sửa test thế nào?

- Phương án: (1) giữ ngưỡng tỉ lệ mặc định, chỉ đổi đồng hồ sang process_time · (2) dùng cpu_budget.assert_not_quadratic ratio 40 ở cỡ 16 (đồng hồ process_time) — chỉ canh bậc ba trở lên · (3) sửa _quote_exec_scripts thành tuyến tính rồi giữ ngưỡng cũ
- Chọn: dùng cpu_budget.assert_not_quadratic ratio 40 ở cỡ 16 (đồng hồ process_time) — chỉ canh bậc ba trở lên
- Lý do (tiêu chí chất lượng cuối): đo (review #405 R10): main và HEAD cùng bậc hai (n=16→64: 0,068→1,18 s CPU) do thân trích Θ(n²) theo đầu vào — có từ trước, không phải hồi quy; ngưỡng cũ chỉ xanh nhờ SLACK; tên test canh bậc ba và cpu_budget cho phép ratio 40 cho test canh hàm mũ; bậc ba vẫn bị bắt. Phương án 3 là việc tối ưu riêng, không thuộc lát sửa
- Đường lùi: trả ratio mặc định trong test_quote_like_repeat_not_cubic khi _quote_exec_scripts tuyến tính (mở task PERF)

### D-306 · 2026-11-02T08:59:29+00:00 · T-3653/AUD-CODE-038: gộp 4 runner subprocess (run_gate_shell, _git, _floor_run, _perf_run) thành một _run(cmd, cwd, timeout, env)?

- Phương án: (1) gộp thành một _run theo PLAN · (2) giữ 4 runner (mỗi cái một giao ước riêng), chỉ gộp đường GET REST: latest_framework_tag qua _gh_api
- Chọn: giữ 4 runner (mỗi cái một giao ước riêng), chỉ gộp đường GET REST: latest_framework_tag qua _gh_api
- Lý do (tiêu chí chất lượng cuối): đọc mã 2026-11-02: _floor_run đã gọi run_gate_shell (không phải biến thể); run_gate_shell = bash pipefail + guard (LOOP-STOP-027) + nhóm tiến trình + output qua file tạm (review #220); _git = GIT_SAFE_READ + không grafts (AUD-SEC-158) + errors=replace; _perf_run = đo không lượng tử bằng thread waitpid (AUD-PERF-003). Gộp phải mang cờ cho từng giao ước — thêm nhánh, dễ làm mất bảo đảm an toàn đã sửa (tiêu chí 1 > 3); xác minh đối kháng của audit cũng ghi PARTIAL. Đường REST trùng thật nên gộp
- Đường lùi: tách hàm chung khi có runner thứ năm cùng giao ước; phần AUD-CODE-038 về runner ghi bác bỏ kèm D này

### D-307 · 2026-11-02T09:22:29+00:00 · T-3652/AUD-PERF-013: cache bytecode guard.py khoá theo sha256 nguồn để bớt ~0,13 s mỗi lệnh Bash?

- Phương án: (1) cache marshal khoá sha256 nguồn trong thư mục do install/doctor tạo (theo PLAN) · (2) không cache; giữ compile từ nguồn (AUD-SEC-074), sổ ghi chấp nhận chi phí; tăng tốc thật đi qua tách guard/nạp lười (AUD-ARCH-008, cần ADR) · (3) tiến trình guard thường trú (daemon) giữ module đã nạp
- Chọn: không cache; giữ compile từ nguồn (AUD-SEC-074), sổ ghi chấp nhận chi phí; tăng tốc thật đi qua tách guard/nạp lười (AUD-ARCH-008, cần ADR)
- Lý do (tiêu chí chất lượng cuối): đọc mã + mô hình đe doạ 2026-11-02: khoá sha256 chỉ ràng buộc NGUỒN, không ràng buộc bytecode — ai ghi được file cache (đặt tên theo sha256 nguồn công khai) thì thay mã guard mà git diff không thấy (cache bị gitignore), đúng lớp lỗi AUD-SEC-074 (pyc giả khớp header). Không có bí mật nào để ký trong máy agent. Sửa thẳng guard.py thì hiện trong diff và review. Tiêu chí 1 (an toàn) > 5 (tốc độ): ~0,13 s × ~1.500 lệnh ≈ 3–4 phút/phiên được chấp nhận. Daemon thêm bề mặt tấn công và trạng thái sống lâu
- Đường lùi: nếu có nơi lưu agent không ghi được (thư mục người dùng chỉ đọc, ký bằng khoá ngoài máy agent) thì làm phương án 1 qua ADR mới

### D-308 · 2026-11-02T10:14:40+00:00 · T-3640/AUD-SEC-329: chính sách guard suy từ chuỗi lý do — sửa bằng cách mỗi luật trả code tường minh (PLAN) hay khoá bằng test?

- Phương án: (1) mỗi luật (100+ chỗ trả lý do) trả code tường minh, REASON_CODES chỉ còn fallback · (2) giữ REASON_CODES; ReasonCodeLockTest: mỗi mã trong REASON_CODES có ≥ 1 lệnh thật chạy end-to-end và khẳng định mã — đổi câu chữ lý do làm test đỏ thay vì âm thầm cho qua
- Chọn: giữ REASON_CODES; ReasonCodeLockTest: mỗi mã trong REASON_CODES có ≥ 1 lệnh thật chạy end-to-end và khẳng định mã — đổi câu chữ lý do làm test đỏ thay vì âm thầm cho qua
- Lý do (tiêu chí chất lượng cuối): rủi ro của AUD-SEC-329 là đổi câu chữ làm deny thành cho qua MÀ KHÔNG AI BIẾT; test khoá biến lỗi im lặng thành CI đỏ với diff nhỏ (66 dòng test, 31 dòng guard cho chế độ core), tái hiện của sổ ('push thẳng nhánh chính' → 'đẩy thẳng…') nay đỏ ở ca PUSH_MAIN. Sửa 100+ luật chạm toàn guard 9,4k dòng — rủi ro hồi quy cao hơn lợi ích khi đã có khoá (tiêu chí 1–3). ADR-0017 §2 (AUD-DOC-181) chưa làm, giữ nợ
- Đường lùi: khi đổi lớn bộ luật guard (tách guard_core) thì chuyển sang code tường minh từng luật, giữ ReasonCodeLockTest làm hàng rào

### D-309 · 2026-11-02T11:12:12+00:00 · T-3645: git hook pre-commit chạy lại cổng commit trong phiên Claude Code (hook Bash của khung đã chạy cổng trước git commit) — chạy hai lần hay bỏ qua?

- Phương án: (1) luôn chạy (cổng chạy hai lần mỗi commit trong phiên Claude) · (2) bỏ qua khi CLAUDECODE đặt VÀ dự án có .claude/hooks/pre-bash-guard.sh · (3) dấu tem (cây chỉ mục đã qua cổng) do hook Claude ghi, pre-commit so tem
- Chọn: bỏ qua khi CLAUDECODE đặt VÀ dự án có .claude/hooks/pre-bash-guard.sh
- Lý do (tiêu chí chất lượng cuối): Claude Code đặt CLAUDECODE cho shell của nó (kiểm 2026-11-02 trong phiên); hook Bash của khung đã chạy đúng cổng ngay trước commit, chạy lại chỉ tốn thời gian (gate-fast có thể vài phút). Tem trong .git cũng giả được như biến môi trường mà phức tạp hơn. Sàn git hook nhắm sai sót của công cụ không có hook chặn, không phải agent cố lách: agent đặt CLAUDECODE=1 để lách là hành vi lách (LOOP-STOP-025) — ghi giới hạn
- Đường lùi: bỏ điều kiện trong pre-commit (luôn chạy) nếu thấy công cụ khác đặt CLAUDECODE hay bị lách

### D-310 · 2026-11-02T11:25:40+00:00 · T-3642…3644 adapter: kiểm bằng gì và xử lý host tự đọc .claude/settings.json (Copilot, Cursor, Grok) thế nào?

- Phương án: (1) theo PLAN: ≥ 10 ca autonomy-bench mỗi công cụ (nhóm bench mới) + tránh nạp hai lần · (2) test bảng tests/test_adapters.py (≥ 10 ca/host qua hàm thật, giao thức chặn từng host, plugin OpenCode chạy thật bằng bun) + chấp nhận hook Claude chạy thêm ở Copilot/Cursor/Grok
- Chọn: test bảng tests/test_adapters.py (≥ 10 ca/host qua hàm thật, giao thức chặn từng host, plugin OpenCode chạy thật bằng bun) + chấp nhận hook Claude chạy thêm ở Copilot/Cursor/Grok
- Lý do (tiêu chí chất lượng cuối): bench cần nhóm ca mới trong engine autonomy-bench (đọc payload từng host) — nhiều mã hơn cho cùng bảo đảm mà test bảng cho; test chạy đúng hàm của adapter và guard thật. Hai lần chạy không đổi quyết định (cùng một guard, deny thắng); Copilot/Cursor không có cơ chế khử trùng theo nguồn, công tắc duy nhất là tắt toàn cục (disableAllHooks, Third-Party Imports) sẽ tắt luôn hook của khung — tiêu chí 1 > 5
- Đường lùi: thêm nhóm 'adapter' vào autonomy-bench khi số host/ca tăng; bỏ hook adapter của host nào đọc .claude/settings.json nếu đo được hook Claude chặn đúng ở host đó

### D-311 · 2026-11-02T04:56:37+00:00 · AUD-XFEAT-039 (#401): PR Dependabot không ghi được review sạch — miễn luật năng lực cho tác giả bot thế nào?

- Phương án: (1) Không miễn: steward/người merge PR bot · (2) Miễn khi tác giả PR và MỌI commit không phải merge là bot tin cậy (TRUSTED_BOTS), kiểm qua REST đúng PR/head mà sổ ghi; reviewer chỉ cần họ model rõ · (3) Miễn theo login người mở PR
- Chọn: Miễn khi tác giả PR và MỌI commit không phải merge là bot tin cậy (TRUSTED_BOTS), kiểm qua REST đúng PR/head mà sổ ghi; reviewer chỉ cần họ model rõ
- Lý do (tiêu chí chất lượng cuối): Yêu cầu chủ dự án 2026-11-02 (mọi PR tự kiểm + tự merge). (1) an toàn: review #401 cho thấy phương án 3 né được bằng URL ghép/chữ số Unicode và commit người đẩy thêm; phương án 2 đóng cả hai. (3) đơn giản: dùng lại TRUSTED_BOTS của steward.
- Đường lùi: Bỏ nhánh TRUSTED_BOTS trong _review_models_error và _bot_author_error (scripts/xt.py), bỏ cờ trong pr-review.yml

### D-312 · 2026-11-02T16:17:51+00:00 · PR 401: sau review chặn ở 4b3ff99, mã đã đổi (bản sửa 🟠 AUD-SEC-353/354 ở 6886950 + gộp main xung đột _pr_reviewed với khoá sổ T-3648) — pr debt từ chối vì không có 🔴; đi tiếp thế nào? (#401)

- Phương án: (1) pr rethink: mở một lượt review mới ở head hiện tại (max_rethink 1), reviewer-alt rà toàn diff rồi pr reviewed · (2) Đổi mức hai dòng 🟠 thành 🔴 để pr debt --fixed nhận · (3) Để steward/người merge, phiên không đi tiếp
- Chọn: pr rethink: mở một lượt review mới ở head hiện tại (max_rethink 1), reviewer-alt rà toàn diff rồi pr reviewed
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: mã sau review đổi thật ở đúng hàm vừa giải xung đột (_pr_reviewed + update_reviews) — cần một lượt rà độc lập ở head mới, không ghi nợ được; đổi mức để máy nhận là sửa lời khai cho khớp máy (phương án 2 sai P1); (2) giữ đường lùi: rethink dùng đúng trần max_rethink 1 (ADR-0061); chủ dự án yêu cầu 2026-11-02 giải xung đột và merge PR 401
- Đường lùi: Không review lại: đóng PR 401, mở PR mới từ main với cùng thay đổi và review một lần

### D-313 · 2026-11-02T16:18:45+00:00 · PR 401 kẹt sau D-312: pr rethink không mở lượt review (ADR-0062 trần 1), pr debt từ chối vì mã đổi sau review mà không có 🔴 — merge nội dung PR 401 thế nào? (#401)

- Phương án: (1) PR thay thế từ main: một commit = diff ròng của PR 401 (đã gộp main), review một lần ở head mới, đóng PR 401 kèm liên kết · (2) Đổi mức 🟠 AUD-SEC-353/354 thành 🔴 để pr debt --fixed nhận · (3) Revert bản sửa 🟠 ở PR 401 rồi ghi nợ
- Chọn: PR thay thế từ main: một commit = diff ròng của PR 401 (đã gộp main), review một lần ở head mới, đóng PR 401 kèm liên kết
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: bản sửa 🟠 và phần giải xung đột ở _pr_reviewed chưa được rà — PR mới cho đúng một lượt review độc lập trên toàn diff; phương án 2 sửa lời khai cho khớp máy (sai P1); phương án 3 bỏ bản sửa an toàn đã có test. (2) đường lùi: PR 401 đóng chứ không xoá, mở lại được; chủ dự án yêu cầu 2026-11-02 giải xung đột và merge PR 401
- Đường lùi: Mở lại PR 401, đóng PR thay thế

### D-314 · 2026-11-02T19:44:29+00:00 · T-3651 DIR_CAPS cho docs/ops và docs/autopilot: có đếm file lưu trữ (AUDIT-STATUS-ARCHIVE.md, DECISIONS-YYYY-MM.md) vào trần không?

- Phương án: (1) Đếm cả file lưu trữ (trần = tổng sau lưu trữ + 5 %) · (2) Loại file lưu trữ khỏi pathspec; trần = file đang dùng + 5 %; lưu trữ đóng băng, không trần
- Chọn: Loại file lưu trữ khỏi pathspec; trần = file đang dùng + 5 %; lưu trữ đóng băng, không trần
- Lý do (tiêu chí chất lượng cuối): (1) đúng: mục tiêu AUD-DOC-180 là chặn sổ ĐANG ĐỌC/GHI phình (lint, audit check parse mỗi PR); đếm lưu trữ làm việc lưu trữ không bao giờ hạ tổng → trần chạm sau ~20 PR mà không có đường hợp lệ nào xuống dưới trừ xoá lịch sử (trái P1). (3) đơn giản: một pathspec loại trừ. Lưu trữ chỉ thêm khi chạy đợt lưu trữ có PR riêng
- Đường lùi: Bỏ hai pathspec :(exclude) và đặt trần theo tổng gồm lưu trữ

### D-315 · 2026-11-02T23:29:24+00:00 · AUD-DOC-183: D-303 ghi LOOP-HARNESS-022 → MUST@M nhưng ADR-0064/harness-files/CHANGELOG ghi MUST@L — đính chính mức nào?

- Phương án: (1) Giữ MUST@L, ghi D này đính chính D-303; ADR-0064 và CHANGELOG trỏ D-303 + D này · (2) Đổi sang MUST@M như chữ D-303
- Chọn: Giữ MUST@L, ghi D này đính chính D-303; ADR-0064 và CHANGELOG trỏ D-303 + D này
- Lý do (tiêu chí chất lượng cuối): (1) đúng: harness-files.md đã có 4 MUST trơn; MUST@M thành 5 MUST hiệu lực ở M, `xt.py validate` đỏ "trần 4" (ADR-0004, review orange-docs đã chạy). (3) theo chuẩn khung: trần MUST/module là luật. D-303 sai chữ, không sai ý (chủ dự án chọn bắt buộc khi chạy không người trực)
- Đường lùi: Hạ MUST khác của harness-files.md xuống SHOULD rồi đổi LOOP-HARNESS-022 sang MUST@M (cần D mới)

### D-316 · 2026-11-02T23:29:25+00:00 · AUD-DOC-194: T-3649 làm hàng release-check `go_no_go` BLOCKER ở mọi quy mô, khác PLAN (`go_no_go_file`, BLOCKER ở M/L, S = SHOULD) — giữ bản đã làm?

- Phương án: (1) Giữ: tên go_no_go, BLOCKER mọi quy mô; PLAN T-3649 ghi Đổi theo D này · (2) Sửa mã theo PLAN: S = SHOULD
- Chọn: Giữ: tên go_no_go, BLOCKER mọi quy mô; PLAN T-3649 ghi Đổi theo D này
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: phát hành không có GO-NO-GO đã ký là lỗi ở mọi quy mô (3.29.0 thiếu file); chặt hơn PLAN. (3) đơn giản: một quy tắc; README, --help, mẫu GO-NO-GO đã khớp mã (orange-docs)
- Đường lùi: Thêm nhánh quy mô S → SHOULD trong _release_go_no_go

### D-317 · 2026-11-02T23:29:25+00:00 · AUD-DOC-228: validate --stale bỏ sót ~95 % ngày nguồn (dòng ghi đọc/rà YYYY-MM-DD) — sửa thế nào?

- Phương án: (1) (a) nới VERIFIED_AT_RE nhận đọc/rà, loại chưa/không … lại, 403 · (2) (b) chuẩn hoá ~248 dòng Nguồn sang chữ xác minh theo conventions §5 · (3) (c) chấp nhận có hạn — --stale chỉ tham khảo, không ở cổng
- Chọn: (c) chấp nhận có hạn — --stale chỉ tham khảo, không ở cổng
- Lý do (tiêu chí chất lượng cuối): (1) đúng: --stale không thuộc gate/CI nên không có xanh giả ở cổng; (a) đổi nghĩa 'xác minh' theo chữ tự do dễ đếm sai lần nữa (AUD-DOC-216), (b) chạm ~248 dòng ở nhiều module — làm cùng đợt nội dung AUD-DOC-179 (PLAN riêng). (5) chi phí: phá hoà
- Đường lùi: Làm (b) trong PLAN nội dung kế; hoặc (a) nếu đưa --stale vào cổng

### D-318 · 2026-11-02T23:50:44+00:00 · AUD-HAR-205 phần còn: loop run --agent host khác Claude chưa có cờ chế độ quyền — thêm cờ tự duyệt từng host hay mở --agent-args?

- Phương án: (1) Thêm cờ tự duyệt từng host (codex --full-auto, gemini --yolo, …) vào bảng lệnh · (2) Mở --agent-args cho người dùng tự truyền cờ; bảng lệnh không thêm cờ bỏ qua quyền; research cờ từng host rồi mới thêm · (3) Chấp nhận nợ, không làm
- Chọn: Mở --agent-args cho người dùng tự truyền cờ; bảng lệnh không thêm cờ bỏ qua quyền; research cờ từng host rồi mới thêm
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: cờ tự duyệt chưa xác minh có thể là chế độ bỏ qua quyền (LOOP-STOP-028 cấm khung tự bật); cờ do người chạy truyền vào là quyết định của họ. (2) giữ đường lùi: thêm cờ đã research sau. Phần Claude đã sửa (--permission-mode auto). Việc này cần /research từng host nên làm sau PLAN này
- Đường lùi: Bỏ --agent-args

### D-319 · 2026-11-03T00:23:23+00:00 · Nhánh guard (#420): AUD-SEC-373 (sổ giai đoạn bảo vệ bằng liệt kê lệnh ghi) và AUD-SEC-374 (lời gọi thực thi sau literal lạ coi là trong chuỗi) — sửa tận gốc cần ADR; đóng PLAN thế nào? Kèm hệ quả chặn mới grep -rl … docs | xargs sed -i

- Phương án: (1) Chấp nhận có hạn 2027-01-31: ADR mới chọn bảo vệ theo tiền tố docs/ (như .autopilot/) hoặc vân tay sổ do xt.py stage ghi; tách literal theo họ trình thông dịch hoặc coi lời gọi trong vùng chưa chắc là lời gọi; nhận chặn mới (hướng chặt) · (2) Làm ngay trong PR này · (3) Để mở, chặn phát hành
- Chọn: Chấp nhận có hạn 2027-01-31: ADR mới chọn bảo vệ theo tiền tố docs/ (như .autopilot/) hoặc vân tay sổ do xt.py stage ghi; tách literal theo họ trình thông dịch hoặc coi lời gọi trong vùng chưa chắc là lời gọi; nhận chặn mới (hướng chặt)
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: cả hai là giới hạn của cách liệt kê đã biết (ADR-0063) — bản sửa hiện tại đóng mọi dạng đã tái hiện; đổi mô hình bảo vệ là quyết định kiến trúc cần ADR + đo chặn oan trên kho lệnh thật, làm vội trong PR nợ dễ hồi quy (#372, ADR-0061). (2) giữ đường lùi: chấp nhận có hạn, chủ phiên chính. Chặn mới grep|xargs sed -i dưới docs là hướng chặt, đường thay thế: sửa từng file bằng Edit
- Đường lùi: Mở ADR sớm hơn và làm trước 3.30.0 nếu chủ dự án đòi

### D-320 · 2026-11-03T03:46:58+00:00 · T-3635: đóng 39 dòng nợ review còn mở sau hai lô sửa rẻ thế nào (24 chấp nhận, 2 bác bỏ, 2 đã sửa từ trước theo phân loại có bằng chứng; 11 sửa-ngay mà lô bỏ qua vì chạm file ngoài phạm vi lô)?

- Phương án: (1) Ghi theo phân loại; 11 dòng bỏ qua → chấp nhận hạn 2026-12-15 (đợt kế), chủ phiên chính · (2) Sửa nốt 11 dòng trong PR này · (3) Để mở
- Chọn: Ghi theo phân loại; 11 dòng bỏ qua → chấp nhận hạn 2026-12-15 (đợt kế), chủ phiên chính
- Lý do (tiêu chí chất lượng cuối): (1) đúng: mỗi dòng có lý do/bằng chứng phân loại đã chạy (reviewer agent, chỉ đọc); 11 dòng chưa sửa không được ghi đã sửa (P1). (2) giữ đường lùi: hạn ngắn, chủ rõ; PR này đã lớn (hai lô ~1.100 dòng), thêm sửa làm review kém (bài học #372). (3) audit check --strict nhận chấp nhận có chủ + hạn
- Đường lùi: Mở lại từng dòng (đổi chấp nhận → mở) khi có lô sửa

### D-321 · 2026-11-03T05:19:35+00:00 · AUD-SEC-388 lượt 2: 7 lệnh dạng n=$(…) + $((n±k)) + $var không nháy còn bị chặn (BUDGET) — giữ chặn hay tin lệnh chỉ in số (wc, date +%s, grep -c)?

- Phương án: (1) Giữ chặn; lý do chặn gợi viết "$var" · (2) Tin lệnh chỉ in số (heuristic)
- Chọn: Giữ chặn; lý do chặn gợi viết "$var"
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: bash đánh giá đệ quy giá trị biến trong số học nên n=$(…) gán được IFS (đã tái hiện bash 5.2.21); danh sách lệnh 'chỉ in số' là danh sách trắng dễ lách (ADR-0063, bài học #372). (4) UX: đường viết thay một bước (nháy biến), đo 3884 lệnh thật chỉ 9 đổi quyết định
- Đường lùi: Thêm danh sách trắng lệnh đếm khi đo được chặn oan đáng kể

### D-322 · 2026-11-03T06:11:39+00:00 · PR 422: review tìm thêm 5 dạng lách IFS (function NAME { IFS=…}, "((" giả, từ lệnh có nháy, read định nghĩa trong eval, IFS=… exec read) — base cũng lọt cả 5; vá tiếp trong PR hay đổi cách?

- Phương án: (1) Vá tiếp 5 dạng trong PR này (lần thứ tư) · (2) Merge PR (chặt hơn base, không mở đường mới — ADR-0056); AUD-SEC-388 trả về mở, liệt kê dạng còn lọt; PR kế: ADR mới — luật chung theo ADR-0063: mọi gán IFS/tên-đích-động có mặt thì mọi mở rộng không đọc chắc → BUDGET, chỉ một mẫu cho phép neo chặt (while IFS= read -r v … "$v"), không suy theo cấu trúc · (3) Chấp nhận lớp IFS là giới hạn đã biết, giao sandbox
- Chọn: Merge PR (chặt hơn base, không mở đường mới — ADR-0056); AUD-SEC-388 trả về mở, liệt kê dạng còn lọt; PR kế: ADR mới — luật chung theo ADR-0063: mọi gán IFS/tên-đích-động có mặt thì mọi mở rộng không đọc chắc → BUDGET, chỉ một mẫu cho phép neo chặt (while IFS= read -r v … "$v"), không suy theo cấu trúc
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: ba lượt vá theo cấu trúc lệnh đều lọt dạng mới (#372, ADR-0061 max_rethink) — hội tụ cần đổi mô hình (danh sách trắng, không suy cấu trúc), là quyết định kiến trúc → ADR; head chặn mọi dạng đã biết trước đó, 5 dạng mới base cũng lọt nên merge không làm tệ hơn. (2) giữ đường lùi: 🔴 vẫn mở ở sổ → release-check chặn phát hành tới khi xong. Phương án 3 trái tiêu chí 1 khi sandbox chưa bắt buộc ở mọi quy mô
- Đường lùi: Đóng PR 422, gom vào PR ADR mới

### D-323 · 2026-11-03T09:50:44+00:00 · AUD-SEC-388 sau ADR-0065 (sửa review lượt 2 đóng dạng toán hạng có nháy): giữ đã sửa hay trả về mở?

- Phương án: (1) Giữ đã sửa; review 1 lần của PR #423 (ADR-0062, reviewer-alt) là review độc lập lượt 3 — 🔴 mới thì sửa trong PR, không ghi nợ · (2) Trả về mở tới khi có review riêng lượt 3 rồi mới mở PR
- Chọn: Giữ đã sửa; review 1 lần của PR #423 (ADR-0062, reviewer-alt) là review độc lập lượt 3 — 🔴 mới thì sửa trong PR, không ghi nợ
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: review đối kháng của PR vẫn chặn merge nếu còn dạng lọt (🔴 không thành nợ); (3) đơn giản: không tạo thêm vòng ngoài luồng review 1 lần; mọi dạng của review lượt 1-2 có test đỏ trước
- Đường lùi: Đổi hàng AUD-SEC-388 về mở trong sổ nếu review #423 hoặc audit sau tìm dạng lọt

### D-324 · 2026-11-03T11:38:52+00:00 · AUD-SEC-400 (ghi script rồi chạy cùng lệnh) chặn oan 6,8 % lệnh thật (260 dạng cat > f <<'EOF' … EOF; python3 f): giữ chặn hay quét thân heredoc có nháy như script?

- Phương án: (1) A: giữ chặn mọi ghi-rồi-chạy cùng lệnh; viết lại bằng Write rồi chạy ở lệnh riêng · (2) B: khi cat/tee là nơi duy nhất ghi tệp bằng > từ heredoc CÓ NHÁY và tệp được shell/trình thông dịch chạy cùng lệnh, guard quét thân heredoc như script của trình đó (như bash <<'EOF' / python3 - <<'EOF'); mọi dạng khác giữ chặn
- Chọn: B: khi cat/tee là nơi duy nhất ghi tệp bằng > từ heredoc CÓ NHÁY và tệp được shell/trình thông dịch chạy cùng lệnh, guard quét thân heredoc như script của trình đó (như bash <<'EOF' / python3 - <<'EOF'); mọi dạng khác giữ chặn
- Lý do (tiêu chí chất lượng cuối): (1) an toàn hơn A: A chỉ đẩy nội dung sang lệnh riêng mà guard không đọc tệp, B quét thật nội dung (bắt cả cat > x.sh <<'EOF' rm -rf ~ mà base cho qua); (4) gỡ ~260 chặn oan; (3) dùng lại đường quét heredoc sẵn có, không suy cấu trúc mới — đúng tinh thần ADR-0065 (miễn theo giá trị chắc chắn)
- Đường lùi: Bỏ nhánh miễn B trong _script_run_why, trả fixture d270 về BUDGET

### D-325 · 2026-11-03T12:02:49+00:00 · T-3635: 5 nợ review 🟢 còn mở cần sửa mã/thử nghiệm (AUD-SEC-376 cần PR thử trên GitHub, HAR-216 go_no_go fence, HAR-217 argparse --agent-args, HAR-218 research cờ host, SEC-381 danger prompt-assets) — sửa ngay trước 3.30.0 hay chấp nhận có hạn?

- Phương án: (1) Chấp nhận có hạn 2027-01-21 (chủ: phiên chính), lý do từng dòng; sửa ở PLAN sau 3.30.0 · (2) Sửa cả 5 trước khi cắt 3.30.0
- Chọn: Chấp nhận có hạn 2027-01-21 (chủ: phiên chính), lý do từng dòng; sửa ở PLAN sau 3.30.0
- Lý do (tiêu chí chất lượng cuối): (2) giữ đường lùi + (5) tốc độ: cả 5 là 🟢, không lùi so với base, không chặn hành động nguy hiểm mới; 376 cần dựng PR thử (ra khỏi máy), 218 cần /research — không làm trong lát khép PLAN; T-3635 cho phép chấp nhận (chủ + hạn)
- Đường lùi: Đổi các dòng về mở và thêm task vào PLAN kế

### D-326 · 2026-11-03T12:37:03+00:00 · Review #426: 🔴 AUD-SEC-399/400 khai đóng sớm (miễn D-324 quét sai thư mục/stdin/uniq, /dev/shm; mảng chữ nguyên văn và $@ không áp luật) + lỗ liệt kê trình chạy/writer có từ trước (python3 -m, PATH=., iconv -o, …) — xử lý thế nào?

- Phương án: (1) Sửa mọi dạng do mã mới cho qua (D-324 thu hẹp: không miễn khi có cd/pushd/popd, stdin/here-string/đối số của trình chạy, writer ngoài cat/tee; /dev/ chỉ bỏ null/std*/fd/tty; mảng chữ thay phần tử vào argv rồi áp luật, $@ sau set --/hàm là mảng nhiễm) thành ID 🔴 mới đã sửa; lỗ liệt kê có từ trước ghi ID 🔴 mở riêng (chặn phát hành, PLAN kế); 🟠/🟢 sửa luôn · (2) Bỏ hẳn miễn D-324 và mọi phần 399 mới, trả 399/400 về mở
- Chọn: Sửa mọi dạng do mã mới cho qua (D-324 thu hẹp: không miễn khi có cd/pushd/popd, stdin/here-string/đối số của trình chạy, writer ngoài cat/tee; /dev/ chỉ bỏ null/std*/fd/tty; mảng chữ thay phần tử vào argv rồi áp luật, $@ sau set --/hàm là mảng nhiễm) thành ID 🔴 mới đã sửa; lỗ liệt kê có từ trước ghi ID 🔴 mở riêng (chặn phát hành, PLAN kế); 🟠/🟢 sửa luôn
- Lý do (tiêu chí chất lượng cuối): (1) đóng mọi lỗ do PR này mở ra, ghi trung thực phần còn lại (không khai đóng sớm — bài học #423); (4) giữ gỡ chặn oan D-324; lỗ liệt kê là giới hạn mô hình danh sách đen, cần ADR riêng (sandbox/allowlist trình chạy) — không vá tiếp trong lát này
- Đường lùi: Revert commit sửa review #426

### D-327 · 2026-11-03T13:21:18+00:00 · AUD-SEC-406: lỗ liệt kê trình chạy/trình ghi của luật ghi-rồi-chạy (AUD-SEC-400) — đóng bằng cách nào; và chặn oan 'cd trước cat > f' của D-326?

- Phương án: (1) Vá tiếp danh sách trình chạy/trình ghi · (2) ADR-0066: xét theo TÊN tệp đích ghi được nhắc lại ở chỗ khác của lệnh (trừ lệnh chỉ đọc trong danh sách trắng với tệp không đuôi script), thêm -o/--output và đích ghi của bộ quét script; miễn D-324 chỉ mất khi cd nằm giữa ghi và chạy · (3) Bắt buộc sandbox Claude Code
- Chọn: ADR-0066: xét theo TÊN tệp đích ghi được nhắc lại ở chỗ khác của lệnh (trừ lệnh chỉ đọc trong danh sách trắng với tệp không đuôi script), thêm -o/--output và đích ghi của bộ quét script; miễn D-324 chỉ mất khi cd nằm giữa ghi và chạy
- Lý do (tiêu chí chất lượng cuối): (1) không phụ thuộc danh sách trình chạy — lệnh lạ bị tính (hướng an toàn); sandbox không chặn force-push qua mạng; (4) gỡ chặn oan cd-trước của D-326; (3) dùng dữ liệu đích ghi sẵn có, không suy cấu trúc mới (ADR-0065)
- Đường lùi: Revert PR triển khai; AUD-SEC-406 về mở

### D-328 · 2026-11-03T14:26:55+00:00 · ADR-0066 chặn mới 340/5237 lệnh (6,5 %): giữ nguyên, thêm lệnh không chạy mã vào danh sách trắng (B), miễn tệp dữ liệu đưa cho script có sẵn (C), hay B+C? Giữ 3 miễn theo giá trị (p.json đối số dữ liệu của -c chỉ đọc; tên gốc bỏ đuôi không tính với đuôi dữ liệu; tệp nội dung gh -F/--body-file/< F)?

- Phương án: (1) A: giữ nguyên · (2) B: thêm mkdir/echo/printf/chmod/sha*sum/md5sum/touch/sed -n chỉ in vào danh sách trắng; giữ 3 miễn theo giá trị · (3) B+C: thêm cả miễn tệp dữ liệu cho script có sẵn
- Chọn: B: thêm mkdir/echo/printf/chmod/sha*sum/md5sum/touch/sed -n chỉ in vào danh sách trắng; giữ 3 miễn theo giá trị
- Lý do (tiêu chí chất lượng cuối): (1) B chỉ thêm lệnh không chạy mã — không mở đường thực thi; C đảo phần AUD-SEC-407 vừa siết và tin vào nội dung script có sẵn (có thể exec đối số) → loại; 3 miễn theo giá trị có kiểm _read_only_script/đuôi dữ liệu/đọc nội dung — giữ (giữ 6 ca D-270); (4) bớt chặn oan ~24 ca
- Đường lùi: Bỏ các lệnh B khỏi danh sách trắng

### D-329 · 2026-11-03T15:12:36+00:00 · #427 review chặn: 7 🔴 (3 hồi quy do miễn mới — AUD-SEC-410 trả sớm mở lại find . -delete qua rebase --exec/make --eval; D-324 cd bỏ mất gán CDPATH; -oVALUE dính; 3 lỗ miễn mới — perl do $ARGV, chiếm tên lệnh đọc qua PATH, LESSOPEN/GIT_EXTERNAL_DIFF; AUD-SEC-406 khai đóng sai với tên dựng lúc chạy) — đổi chiến lược thế nào (max_rethink, ADR-0061)?

- Phương án: (1) Vá tiếp từng 🔴 trong PR · (2) Thu PR về luật CHẶN, bỏ/siết mọi miễn mới: AUD-SEC-410 về hành vi base (bỏ trả sớm); D-324 về hành vi #426 (có cd/pushd/popd/gán biến trước writer là mất miễn); _reuse_data_arg chỉ họ python; lệnh đọc mất miễn khi tên lệnh trùng tên gốc tệp vừa ghi hoặc lệnh có gán/export biến (GIT_*, LESS*, PATH), bỏ less; -o đọc cụm cờ kiểu getopt (miễn git grep theo n[:2]); AUD-SEC-406 giữ MỞ (tên dựng lúc chạy) — T-3635 bỏ tick, sửa câu ADR · (3) Đóng PR, giữ AUD-SEC-406 mở
- Chọn: Thu PR về luật CHẶN, bỏ/siết mọi miễn mới: AUD-SEC-410 về hành vi base (bỏ trả sớm); D-324 về hành vi #426 (có cd/pushd/popd/gán biến trước writer là mất miễn); _reuse_data_arg chỉ họ python; lệnh đọc mất miễn khi tên lệnh trùng tên gốc tệp vừa ghi hoặc lệnh có gán/export biến (GIT_*, LESS*, PATH), bỏ less; -o đọc cụm cờ kiểu getopt (miễn git grep theo n[:2]); AUD-SEC-406 giữ MỞ (tên dựng lúc chạy) — T-3635 bỏ tick, sửa câu ADR
- Lý do (tiêu chí chất lượng cuối): (1) gỡ mọi hồi quy và lỗ do miễn mới, giữ phần chặn đã chứng minh; khai trung thực 406 còn mở (bài học #423/#426); (2) đường lùi: revert PR; vá tiếp từng 🔴 (phương án 1) là mô hình #372 không điểm dừng
- Đường lùi: Đóng PR #427, revert về main

### D-330 · 2026-11-03T15:40:20+00:00 · docs/ops còn 6 B dưới trần (ADR-0043) và mọi dòng đã sửa có ở tag v3.29.0 đã lưu trữ hết — lấy chỗ cho sổ nợ review #427 thế nào?

- Phương án: (1) Nới trần docs/ops · (2) Lưu trữ đợt 2: dòng đã sửa có nguyên văn trên origin/main (PR sửa đã merge), cũ nhất trước, dời nguyên văn sang AUDIT-STATUS-ARCHIVE.md; ghi tiêu chí mới ở đầu file lưu trữ · (3) Rút gọn chữ các dòng đang mở
- Chọn: Lưu trữ đợt 2: dòng đã sửa có nguyên văn trên origin/main (PR sửa đã merge), cũ nhất trước, dời nguyên văn sang AUDIT-STATUS-ARCHIVE.md; ghi tiêu chí mới ở đầu file lưu trữ
- Lý do (tiêu chí chất lượng cuối): (1)(3) không nới cổng (LOOP-CI-001), không sửa chữ người khác; dòng đã sửa trên main là lịch sử đóng băng, máy đọc cả hai file; tiêu chí tag chỉ là mốc thuận tiện, mốc main vẫn bất biến
- Đường lùi: Dời các dòng về AUDIT-STATUS.md

### D-331 · 2026-11-03T15:49:52+00:00 · Hai 🔴 mở AUD-SEC-406 (tên dựng/ngầm) và AUD-SEC-414 (HOME/CDPATH trước cd, patch) thuộc lớp lách guard bằng tên/mã dựng lúc chạy — vá tiếp, chặn rộng, bật sandbox bắt buộc, hay chấp nhận có hạn?

- Phương án: (1) Vá tiếp từng dạng · (2) Chặn mọi mở rộng/tệp ghi trong lệnh chạy mã · (3) Bật sandbox bắt buộc trong settings của khung · (4) ADR-0067: chấp nhận có hạn 2027-01-21 lớp lách bằng tên/mã dựng lúc chạy khi mọi dạng nguyên văn đã chặn; ranh giới cứng ở ruleset GitHub/CI/review; đánh giá sandbox opt-in trước hạn
- Chọn: ADR-0067: chấp nhận có hạn 2027-01-21 lớp lách bằng tên/mã dựng lúc chạy khi mọi dạng nguyên văn đã chặn; ranh giới cứng ở ruleset GitHub/CI/review; đánh giá sandbox opt-in trước hạn
- Lý do (tiêu chí chất lượng cuối): (3) phân tích tĩnh shell không đầy đủ theo nguyên lý — vá tiếp là vòng không điểm dừng kèm hồi quy (#426/#427); (1) không nới luật, không khai đóng, force-push/xoá nhánh chính bị ruleset máy chủ chặn; (2) chỉ đổi trạng thái sổ; chặn rộng/sandbox bắt buộc gây chặn oan lớn hoặc chưa chạy được ở cloud
- Đường lùi: Đổi AUD-SEC-406/414/410/413 về mở

### D-332 · 2026-11-03T16:19:32+00:00 · Review #428 chặn: ADR-0067 chấp nhận quá phạm vi (AUD-SEC-414 và phần nguyên văn của 406 — sponge/tar/unzip/openssl/xxd, tệp nạp ngầm — vẫn lọt dù nguyên văn; nói quá lớp ngoài; đảo ADR-0065 không ghi) — sửa thế nào?

- Phương án: (1) Giữ chấp nhận, sửa câu chữ · (2) Thu hẹp ADR-0067 về ĐÚNG lớp tên dựng lúc chạy (điều kiện a/b/c), ghi Thay một phần ADR-0065; 414 về mở; tách 2 ID 🔴 mở mới (trình ghi chưa liệt kê; tệp nạp ngầm); task T-3663 sửa luật tĩnh; T-3635 bỏ tick; sửa mô tả lớp ngoài (review không là ranh giới máy chủ; tắt hook cục bộ không có lớp cứng khi sandbox tắt)
- Chọn: Thu hẹp ADR-0067 về ĐÚNG lớp tên dựng lúc chạy (điều kiện a/b/c), ghi Thay một phần ADR-0065; 414 về mở; tách 2 ID 🔴 mở mới (trình ghi chưa liệt kê; tệp nạp ngầm); task T-3663 sửa luật tĩnh; T-3635 bỏ tick; sửa mô tả lớp ngoài (review không là ranh giới máy chủ; tắt hook cục bộ không có lớp cứng khi sandbox tắt)
- Lý do (tiêu chí chất lượng cuối): (1) cách hiểu chặt: dạng nguyên văn sửa được bằng luật tĩnh nên không được chấp nhận; cổng --strict không xanh giả; (3) giữ điểm dừng cho đúng lớp không giải được tĩnh
- Đường lùi: Đổi các dòng sổ về trạng thái trước #428

### D-333 · 2026-11-03T17:43:50+00:00 · T-3663: luật AUD-SEC-415 chặn lệnh Kiểm PRF-CLI-004 (git ls-files --error-unmatch scripts/xt.py … && python3 scripts/xt.py --help) — viết lại lệnh Kiểm hay miễn git ls-files?

- Phương án: (1) Viết lại lệnh Kiểm: bỏ scripts/xt.py khỏi git ls-files (CI chỉ có tệp đã track), theo tiền lệ UX-DS-021 · (2) Thêm git ls-files vào danh sách đọc REUSE_GIT_READS
- Chọn: Viết lại lệnh Kiểm: bỏ scripts/xt.py khỏi git ls-files (CI chỉ có tệp đã track), theo tiền lệ UX-DS-021
- Lý do (tiêu chí chất lượng cuối): (1) không thêm miễn trừ mới vào guard (bài học hồi quy #426/#427); lệnh Kiểm lỏng hơn chút ở máy dev nhưng CI giữ nguyên ý (tệp tồn tại = đã track); (3) đơn giản
- Đường lùi: Trả lệnh Kiểm cũ và thêm miễn ls-files bằng ADR

### D-334 · 2026-11-03T19:08:57+00:00 · Nợ #429 (PR #430): AUD-SEC-419 — duyệt 2 lệnh chặn→qua có chủ đích (shellcheck, git log là lệnh đọc; mất miễn khi GIT_*/-C/-c/*PAGER=) và chấp nhận phần (b) git apply/patch từ tệp diff vẫn BUDGET?

- Phương án: (1) Duyệt: (a) gỡ chặn oan bằng danh sách đọc có điều kiện mất miễn; (b) chấp nhận chặn oan có chủ đích tới 2027-01-21 · (2) Giữ chặn cả (a)
- Chọn: Duyệt: (a) gỡ chặn oan bằng danh sách đọc có điều kiện mất miễn; (b) chấp nhận chặn oan có chủ đích tới 2027-01-21
- Lý do (tiêu chí chất lượng cuối): (1) shellcheck/which/type/command -v/git log không chạy mã tệp; git log chỉ chạy textconv/pager qua cấu hình mà guard đã chặn (HOOK_BYPASS) hoặc qua GIT_*/-c/*PAGER= — đã làm mất miễn; (b) diff từ tệp không đọc được đích nên giữ chặn là hướng an toàn; (4) gỡ chặn oan đo được
- Đường lùi: Bỏ shellcheck/which/type/command -v/git log khỏi danh sách đọc

### D-335 · 2026-11-03T20:51:21+00:00 · Đính chính D-334 (review #430/#431): lý do 'git log chỉ chạy textconv/pager qua cấu hình mà guard đã chặn (HOOK_BYPASS)' sai tiền đề — ghi thô ~/.gitconfig từng lọt (AUD-SEC-424, nay chặn ở #431) và pager không chạy khi không TTY — giữ hay bỏ miễn git log?

- Phương án: (1) Giữ miễn git log (D-334), sửa lý do: an toàn dựa trên chặn ghi mọi tệp cấu hình git (.git/config, config.worktree, gitconfig toàn cục — #431/#432) + mất miễn khi GIT_*/-C/-c; pager không chạy khi không TTY · (2) Bỏ miễn git log
- Chọn: Giữ miễn git log (D-334), sửa lý do: an toàn dựa trên chặn ghi mọi tệp cấu hình git (.git/config, config.worktree, gitconfig toàn cục — #431/#432) + mất miễn khi GIT_*/-C/-c; pager không chạy khi không TTY
- Lý do (tiêu chí chất lượng cuối): (1) sau #431/#432 mọi đường ghi cấu hình git đã chặn nên git log không chạy được mã mới; (4) gỡ chặn oan; thay lý do D-334
- Đường lùi: Bỏ git log khỏi danh sách đọc

### D-336 · 2026-11-03T21:58:57+00:00 · AUD-SEC-434 (phía đọc cấu hình git: HOME=/XDG_CONFIG_HOME=/GIT_CONFIG_GLOBAL=tệp vừa ghi ở lệnh trước, declare -x GIT_CONFIG_*) — vá theo tệp ghi hay luật phía đọc? (kèm đính chính D-335)

- Phương án: (1) Tiếp tục chặn phía ghi theo từng tệp/đường · (2) Luật phía đọc: lệnh git có HOME=/XDG_CONFIG_HOME=/GIT_CONFIG_GLOBAL|SYSTEM=(khác /dev/null)/GIT_CONFIG_PARAMETERS/GIT_CONFIG_COUNT|KEY_n|VALUE_n gán bằng mọi cách (đầu lệnh, export, declare -x, env, typeset -x) trong cùng lệnh → commit/push xử như bỏ qua hook (luật no_verify sẵn có); lệnh git khác → BUDGET; giữ chặn phía ghi
- Chọn: Luật phía đọc: lệnh git có HOME=/XDG_CONFIG_HOME=/GIT_CONFIG_GLOBAL|SYSTEM=(khác /dev/null)/GIT_CONFIG_PARAMETERS/GIT_CONFIG_COUNT|KEY_n|VALUE_n gán bằng mọi cách (đầu lệnh, export, declare -x, env, typeset -x) trong cùng lệnh → commit/push xử như bỏ qua hook (luật no_verify sẵn có); lệnh git khác → BUDGET; giữ chặn phía ghi
- Lý do (tiêu chí chất lượng cuối): (1) đóng cả lớp: tệp ghi ở lệnh trước không cần dò, git chỉ đọc cấu hình lạ khi có biến này; OR với luật cũ; (3) một luật thay cho vá từng tệp (#431/#432 lặp); đính chính D-335: miễn git log an toàn nhờ luật phía đọc này + chặn ghi tệp cấu hình
- Đường lùi: Bỏ luật phía đọc

### D-337 · 2026-11-03T22:44:43+00:00 · T-3666/AUD-SEC-434: luật phía đọc D-336 áp cho biến trỏ TỆP cấu hình (HOME, XDG_CONFIG_HOME, GIT_CONFIG_GLOBAL|SYSTEM) hay cả GIT_CONFIG_PARAMETERS/GIT_CONFIG_COUNT|KEY_n|VALUE_n?

- Phương án: (1) Chỉ biến trỏ tệp; biến cấu hình một lần guard đọc được nguyên giá trị nên xét bằng luật khoá sẵn có (hooksPath, khoá chạy lệnh, alias) · (2) Đủ danh sách D-336, chấp nhận chặn oan push/alias qua biến môi trường
- Chọn: Chỉ biến trỏ tệp; biến cấu hình một lần guard đọc được nguyên giá trị nên xét bằng luật khoá sẵn có (hooksPath, khoá chạy lệnh, alias)
- Lý do (tiêu chí chất lượng cuối): (1) giá trị GIT_CONFIG_PARAMETERS/KEY_n/VALUE_n nằm ngay trong lệnh — luật khoá đã chặn khoá nguy hiểm (không có tệp ẩn để đọc); chỉ biến trỏ tệp mới đưa nội dung guard không thấy; (4) giữ hành vi đúng của test adapter/alias; thu hẹp D-336 theo bằng chứng
- Đường lùi: Mở rộng luật phía đọc cho đủ danh sách

### D-338 · 2026-11-03T23:42:17+00:00 · Đính chính D-336 (review #433): 'git chỉ đọc cấu hình lạ khi có các biến này' sai — GIT_DIR/--git-dir, GIT_TEMPLATE_DIR/--template, GIT_EXEC_PATH/--exec-path, hard link cũng dẫn git tới cấu hình/mã ngoài; luật phía đọc mở rộng thế nào?

- Phương án: (1) Mở rộng luật phía đọc (D-336/337) thêm GIT_DIR/--git-dir/GIT_COMMON_DIR (khác .git của dự án), GIT_TEMPLATE_DIR/--template, GIT_EXEC_PATH/--exec-path; chặn ghi qua hard link bằng so inode — T-3667 · (2) Chấp nhận lớp này theo ADR-0067
- Chọn: Mở rộng luật phía đọc (D-336/337) thêm GIT_DIR/--git-dir/GIT_COMMON_DIR (khác .git của dự án), GIT_TEMPLATE_DIR/--template, GIT_EXEC_PATH/--exec-path; chặn ghi qua hard link bằng so inode — T-3667
- Lý do (tiêu chí chất lượng cuối): (1) các dạng này nguyên văn trong một lệnh nên luật tĩnh bắt được (ADR-0067 chỉ chấp nhận tên dựng lúc chạy); (3) cùng một luật phía đọc, không thêm miễn trừ
- Đường lùi: Bỏ các biến/cờ mới khỏi luật phía đọc

### D-340 · 2026-11-04T01:05:06+00:00 · Audit delta 2026-11-04: xử lý nợ Git guard sau #434 thế nào?

- Phương án: (1) Sửa các đường lách Git guard tái hiện được, giữ test hồi quy có đối chứng và chạy cổng đầy đủ trước PR · (2) Giữ các phát hiện mở và hoãn sang đợt sandbox
- Chọn: Sửa các đường lách Git guard tái hiện được, giữ test hồi quy có đối chứng và chạy cổng đầy đủ trước PR
- Lý do (tiêu chí chất lượng cuối): Hai ca scratch cho Git đọc cấu hình đổi hook hoặc chạy alias mà guard cho qua. Chặn ở đầu đọc và ghi theo phạm vi hẹp, giữ đường lùi bằng một lát PR. Chạy phiên tương tác.
- Đường lùi: Revert commit sửa guard và mở lại phát hiện với bằng chứng tái hiện.

### D-341 · 2026-11-04T05:34:12+00:00 · Nhận 90 bài học stored XT-H-027…116 (chủ dự án yêu cầu 2026-11-04): mức và phạm vi?

- Phương án: (1) Một PR nội dung: bổ sung vào ID có sẵn giữ mức; ID mới mặc định SHOULD; đổi mức chỉ khi đề xuất có và module còn chỗ (WF-CI-016 SHOULD→MUST@L vì ci-cd-pipeline đủ 4 MUST@M; CMP-AI-017 MAY→SHOULD; mới MUST@L: SEC-SUPPLY-033, AI-AGENTIC-020); công cụ (ci-check agent-action, bước actionlint/zizmor trong templates/ci.yml, release-check provenance, baseline.json) tách task T-3669 · (2) Áp đúng mức đề xuất (WF-CI-016 MUST@M, nhiều MUST@L) và làm công cụ cùng PR
- Chọn: Một PR nội dung: bổ sung vào ID có sẵn giữ mức; ID mới mặc định SHOULD; đổi mức chỉ khi đề xuất có và module còn chỗ (WF-CI-016 SHOULD→MUST@L vì ci-cd-pipeline đủ 4 MUST@M; CMP-AI-017 MAY→SHOULD; mới MUST@L: SEC-SUPPLY-033, AI-AGENTIC-020); công cụ (ci-check agent-action, bước actionlint/zizmor trong templates/ci.yml, release-check provenance, baseline.json) tách task T-3669
- Lý do (tiêu chí chất lượng cuối): (1) MUST@M vượt trần 4 MUST/module (ADR-0004) và mục MUST cần Kiểm máy có thật — công cụ chưa có thì không nâng; (2) mỗi đổi mức một dòng CHANGELOG, đường lùi rõ; (3) nội dung và công cụ tách lát, PR nội dung dễ review; dữ kiện xác minh nguồn sống trước khi ghép (P2)
- Đường lùi: Hạ các mức đã nâng về mức cũ ở PR sau; ID mới đổi MAY + Ngừng dùng

### D-342 · 2026-11-04T08:39:09+00:00 · T-3671 lỗ 5 (AUD-SEC-457): cd tới thư mục không có nối bằng ; / xuống dòng / || — đích ghi sau đó giải thế nào?

- Phương án: (1) Xét cả hai nhánh: đường đã giải và thư mục không biết (D-106), lấy kết quả chặt hơn · (2) Chỉ coi thư mục là không biết (None) như spec ban đầu
- Chọn: Xét cả hai nhánh: đường đã giải và thư mục không biết (D-106), lấy kết quả chặt hơn
- Lý do (tiêu chí chất lượng cuối): (1) phương án 2 mở lỗ mới đo được: mkdir .autopilot; cd .autopilot; echo x > v (lúc kiểm chưa có thư mục, lúc chạy có) và đỏ 3 test cũ; xét cả hai nhánh giữ mọi chặn cũ và thêm chặn mới; cd X && … giữ nguyên
- Đường lùi: Gỡ _failed_cd_scan

### D-343 · 2026-11-04T08:39:10+00:00 · T-3671 lỗ 4 (AUD-SEC-456): git config --rename-section — chặn mọi rename hay chỉ khi đích ngoài danh sách section an toàn?

- Phương án: (1) Chặn khi nguồn là section bảo vệ (core/include/includeIf/alias/biến) hoặc đích có tên con hay ngoài danh sách an toàn (user, author, committer, color, push, pull, status, log, i18n, column, advice, rerere, gc, pack, tag, fetch) · (2) Chặn mọi --rename-section
- Chọn: Chặn khi nguồn là section bảo vệ (core/include/includeIf/alias/biến) hoặc đích có tên con hay ngoài danh sách an toàn (user, author, committer, color, push, pull, status, log, i18n, column, advice, rerere, gc, pack, tag, fetch)
- Lý do (tiêu chí chất lượng cuối): (1) đổi tên vào section bảo vệ (vd user→core) hay từ section bảo vệ đều bị chặn; (4) không chặn oan đổi tên section vô hại; danh sách chặt theo git-config(1), thêm section mới cần quyết định mới
- Đường lùi: Chặn mọi --rename-section

### D-344 · 2026-11-04T08:39:11+00:00 · Thay D-123 (AUD-CI-031, review PR 435): mẫu secret-scan dùng gitleaks-action hay CLI?

- Phương án: (1) CLI gitleaks 8.30.1 ghim SHA-256 kiểm trước khi giải nén, quyền contents: read, quét lịch sử + diff merge (#435 đã làm, chủ repo mở); dương tính giả ở commit merge tạm miễn bằng vân tay file:rule:line trong .gitleaksignore hay gitleaks:allow · (2) Quay lại gitleaks-action
- Chọn: CLI gitleaks 8.30.1 ghim SHA-256 kiểm trước khi giải nén, quyền contents: read, quét lịch sử + diff merge (#435 đã làm, chủ repo mở); dương tính giả ở commit merge tạm miễn bằng vân tay file:rule:line trong .gitleaksignore hay gitleaks:allow
- Lý do (tiêu chí chất lượng cuối): (1) action bỏ sót commit thứ 31+ (AUD-CI-030) và cần secret giấy phép cho org; CLI ghim checksum là chuỗi cung ứng chặt hơn; (3) giữ tên required check gitleaks; thay D-123 vì chủ repo đã tự làm lát CLI ở #435
- Đường lùi: Khôi phục gitleaks-action ghim SHA ở secret-scan.yml và mẫu

### D-345 · 2026-11-04T08:39:12+00:00 · Đính chính D-338 (AUD-SEC-451, review PR 435): D-338 ghi 'không thêm miễn trừ' nhưng #434/#435 thêm miễn .git của dự án (gốc, dấu / cuối, --separate-git-dir của chính dự án); 4 dạng còn bị chặn oan (GIT_DIR=.git/worktrees/w, GIT_DIR=$CLAUDE_PROJECT_DIR/.git, GIT_DIR=$(git rev-parse --git-dir), touch sub/.git) — sửa hay chấp nhận?

- Phương án: (1) Chấp nhận có hạn 2027-01-21: lý do chặn có câu viết lại (bỏ GIT_DIR khi chạy trong dự án, dùng git -C; tạo tệp rỗng bằng tên khác); miễn trừ đã thêm chỉ là .git của chính dự án, ghi đúng ở D này · (2) Thêm miễn cho từng dạng
- Chọn: Chấp nhận có hạn 2027-01-21: lý do chặn có câu viết lại (bỏ GIT_DIR khi chạy trong dự án, dùng git -C; tạo tệp rỗng bằng tên khác); miễn trừ đã thêm chỉ là .git của chính dự án, ghi đúng ở D này
- Lý do (tiêu chí chất lượng cuối): (1) giá trị dựng lúc chạy ($(…), biến) guard không giải chắc — miễn là nới (ADR-0067 chỉ chấp nhận, không miễn); worktree gitdir trỏ commondir có thể khác; (4) cả 4 dạng có cách viết tương đương không bị chặn
- Đường lùi: Thêm miễn cho .git/worktrees/<tên> có commondir trỏ .git dự án

### D-346 · 2026-11-04T11:44:42+00:00 · Đính chính D-342 (review PR 438, T-3672): cd hỏng xét theo thư mục 'không biết' chặn oan lệnh thường; cd - theo OLDPWD tự theo dõi bị lách (OLDPWD=X cd -, PWD=X) — mô hình thư mục chạy thế nào?

- Phương án: (1) Tập ứng viên: cd không chắc hiệu lực (; / xuống dòng / || không theo exit, sau !, đường có .. mà phần trước chưa có, đích bị xoá/dời trước đó, cdable_vars) → {thư mục trước} ∪ {đích}; cd trong ống/nền/nhóm ống không đổi thư mục lệnh sau; cd - và cd -- - luôn KHÔNG BIẾT (None, D-106); CDPATH giữ None; luật đích xét mọi ứng viên, chặt nhất thắng · (2) Giữ D-342 (None khi cd hỏng) và theo dõi OLDPWD
- Chọn: Tập ứng viên: cd không chắc hiệu lực (; / xuống dòng / || không theo exit, sau !, đường có .. mà phần trước chưa có, đích bị xoá/dời trước đó, cdable_vars) → {thư mục trước} ∪ {đích}; cd trong ống/nền/nhóm ống không đổi thư mục lệnh sau; cd - và cd -- - luôn KHÔNG BIẾT (None, D-106); CDPATH giữ None; luật đích xét mọi ứng viên, chặt nhất thắng
- Lý do (tiêu chí chất lượng cuối): (1) đóng cả lớp cd hỏng/ống/nền đã tái hiện bằng bash 5.2 thật (AUD-SEC-459/460) và hồi quy cd - (AUD-SEC-466); (4) gỡ 4 chặn oan đo được (AUD-SEC-463); một mô hình thay cho vá từng ca; thay D-342
- Đường lùi: Khôi phục _failed_cd_scan (D-342)

### D-347 · 2026-11-04T13:24:36+00:00 · Audit delta guard 2026-11-04 (sau 438): mô hình tập ứng viên theo từng bước (D-346) vẫn lọt 4 🔴 mới + 3 🔴 có từ trước (cd trong if/while/hàm/eval, cd -P, lastpipe, || exit/return, repo trần chỉ xét ứng viên đầu) — mô phỏng luồng điều khiển bash không hội tụ; chọn mô hình nào?

- Phương án: (1) Hợp mọi đích (bảo thủ): từ lệnh cd/pushd/popd/eval-chứa-cd ĐẦU TIÊN trở đi (trừ chuỗi chỉ gồm cd đích nguyên văn nối bằng && từ đầu lệnh, không khối điều khiển/hàm/ống), mọi lệnh sau xét trên HỢP {thư mục đầu} ∪ {mọi đích cd nguyên văn đã giải theo chữ và theo realpath}; có đích không biết (biến, cd -, .. lặp trong vòng, eval) → None (D-106); mọi phép xét đích ghi/repo trần/Git dir giả/pending xét đủ mọi ứng viên; bỏ miễn || exit|return; alias đặt cùng lệnh lưu trong ScanBudget cho shell lồng/eval · (2) Tiếp tục vá D-346 theo từng ca (lastpipe, exit, -P, khối điều khiển…)
- Chọn: Hợp mọi đích (bảo thủ): từ lệnh cd/pushd/popd/eval-chứa-cd ĐẦU TIÊN trở đi (trừ chuỗi chỉ gồm cd đích nguyên văn nối bằng && từ đầu lệnh, không khối điều khiển/hàm/ống), mọi lệnh sau xét trên HỢP {thư mục đầu} ∪ {mọi đích cd nguyên văn đã giải theo chữ và theo realpath}; có đích không biết (biến, cd -, .. lặp trong vòng, eval) → None (D-106); mọi phép xét đích ghi/repo trần/Git dir giả/pending xét đủ mọi ứng viên; bỏ miễn || exit|return; alias đặt cùng lệnh lưu trong ScanBudget cho shell lồng/eval
- Lý do (tiêu chí chất lượng cuối): (1) hợp mọi đích là xấp xỉ trên đúng (sound) cho mọi luồng điều khiển: bash chỉ có thể đứng ở thư mục đầu hoặc một đích đã cd tới — không cần mô phỏng if/while/hàm/ống/exit; (3) một luật thay cho vá 7 ca, test được; (4) giữ gỡ chặn oan AUD-SEC-463 vì ứng viên là thư mục biết, không phải None; đánh đổi: thêm chặn oan khi đích cd là thư mục canh — chấp nhận theo tiêu chí (1) > (4); thay D-346
- Đường lùi: Khôi phục _CwdWalk theo D-346

### D-348 · 2026-11-04T14:31:31+00:00 · T-3673 (AUD-SEC-475): tệp archive do tar -c/zip/ar/jar/cpio -o/pax -w/7z a/python -m zipfile -c tạo ra vào write_targets kéo theo luật ADR-0066 — tạo archive rồi nhắc lại ở lệnh khác cùng lệnh Bash bị BUDGET (tar -czf a.tgz src && tar -tzf a.tgz) — giữ hay miễn?

- Phương án: (1) Giữ chặt (A): như mọi tệp tự ghi theo ADR-0066; lý do chặn có câu viết lại (tách lệnh) · (2) Chỉ xét archive ở _write_asks (B) · (3) Giữ A + miễn khi lệnh sau chỉ đọc archive (C)
- Chọn: Giữ chặt (A): như mọi tệp tự ghi theo ADR-0066; lý do chặn có câu viết lại (tách lệnh)
- Lý do (tiêu chí chất lượng cuối): (1) archive vừa tạo có thể được chạy như script (tar -cf x p && sh x) — miễn theo kiểu lệnh đọc là bề mặt lách mới; (3) nhất quán ADR-0066, không thêm miễn trừ (ADR-0065); (4) chi phí: agent tách lệnh, đo trên lệnh/CI repo này không dùng dạng đó
- Đường lùi: Phương án C với test cho từng lệnh chỉ đọc

### D-351 · 2026-11-04T18:39:44+00:00 · Review #439 🔴 AUD-SEC-490: cd tương đối trong thân vòng lặp/hàm chỉ giải từ tập lúc gặp, không giải lại từ đích cd đứng sau (cuối thân vòng, nơi gọi hàm) — D-347 khai 'đúng cho mọi luồng điều khiển' là sai; sửa thế nào?

- Phương án: (1) Đích cd tương đối (kể cả ..) trong thân vòng lặp/hàm/trap → thêm None (thư mục không biết, D-106); đích tuyệt đối giữ như cũ · (2) Lặp điểm bất động trên mọi lệnh cd của thân vòng/hàm cho tới khi tập ổn định, quá CWD_UNION_MAX thì None
- Chọn: Đích cd tương đối (kể cả ..) trong thân vòng lặp/hàm/trap → thêm None (thư mục không biết, D-106); đích tuyệt đối giữ như cũ
- Lý do (tiêu chí chất lượng cuối): (1) cả hai đều sound; (3) phương án 1 là một luật, không cần mô phỏng thêm, test được, khép cả nơi gọi hàm lẫn trap; (4) chặn oan thêm chỉ khi cd tương đối nguyên văn trong vòng/hàm rồi ghi đích nhạy cảm/chạy git — dạng hiếm (corpus review 10 815 lệnh không đổi quyết định nào ở head); (1) > (4). Đính chính D-347: câu 'đúng cho mọi luồng điều khiển' chỉ đúng khi đích cd trong vòng/hàm là tuyệt đối.
- Đường lùi: Lặp điểm bất động (phương án 2) nếu đo thấy chặn oan trên lệnh thật

### D-356 · 2026-11-04T22:53:05+00:00 · T-3551: chốt ADR-0071 perf trial — 14 điểm hở của bản nháp (ID FLOW, nơi đo candidate, nguồn cấu hình, kiểm trỏ đúng cây, start khi HEAD lệch cây giữ, held-out, falsifier, PERF-LOG, --resume, neo công cụ chấm, sửa file khoá, khoá điểm nóng, đo xen kẽ)

- Phương án: (1) Nhận cả 14 đề xuất của bản nháp: FLOW giữ nghĩa nghiên cứu §10 cho 20…23, ca mới FLOW-27…34; candidate đo ở worktree dựng lại; cấu hình JSON đọc từ commit gốc; kiểm trỏ đúng cây bằng probe + quét .pth/symlink; từ chối start khi HEAD^{tree} ≠ kept_tree; held-out hạt giống lúc finish, phải improved; falsifier trúng → thu hồi; PERF-LOG miễn khi chỉ nối thêm; --resume R1 rơi về R2; công cụ chấm neo cả exec blob gốc lẫn Gate <(git show); sửa file khoá → thu hồi + tính lượt; khoá điểm nóng theo đường file + kiểm diff; luôn đo xen kẽ · (2) Giữ phương án B cho ID FLOW (đổi nghĩa FLOW-20…23 theo PLAN) và đo candidate tại chỗ cho rẻ hơn
- Chọn: Nhận cả 14 đề xuất của bản nháp: FLOW giữ nghĩa nghiên cứu §10 cho 20…23, ca mới FLOW-27…34; candidate đo ở worktree dựng lại; cấu hình JSON đọc từ commit gốc; kiểm trỏ đúng cây bằng probe + quét .pth/symlink; từ chối start khi HEAD^{tree} ≠ kept_tree; held-out hạt giống lúc finish, phải improved; falsifier trúng → thu hồi; PERF-LOG miễn khi chỉ nối thêm; --resume R1 rơi về R2; công cụ chấm neo cả exec blob gốc lẫn Gate <(git show); sửa file khoá → thu hồi + tính lượt; khoá điểm nóng theo đường file + kiểm diff; luôn đo xen kẽ
- Lý do (tiêu chí chất lượng cuối): (1) spike đo được: đo theo khối 18 % improved sai trong A/A, đo tại chỗ bị .pth bị ignore lừa — các phương án chặt hơn chặn cả hai; (3) ID ổn định theo conventions (không đổi nghĩa ID đã dùng); (2) mỗi task một PR, perf trial là lệnh mới, Gate mẫu cũ giữ nguyên làm đường lùi; chi phí +0,8 s/cây chỉ phá hoà (5)
- Đường lùi: Gỡ skill /optimize khỏi perf trial, quay về Gate mẫu perf-gate.sh; finish --no-apply là lối tạm

### D-357 · 2026-11-04T22:54:48+00:00 · T-3680…T-3687 (perf trial, ADR-0071): mỗi task một PR (8 PR) hay gộp?

- Phương án: (1) 4 PR, mỗi PR hai task liền kề (3680+3681, 3682+3683, 3684+3685, 3686+3687), mỗi task một commit, nhánh xếp chồng, gộp origin/main sau mỗi merge (không force-push) · (2) 8 PR, mỗi task một PR như PLAN
- Chọn: 4 PR, mỗi PR hai task liền kề (3680+3681, 3682+3683, 3684+3685, 3686+3687), mỗi task một commit, nhánh xếp chồng, gộp origin/main sau mỗi merge (không force-push)
- Lý do (tiêu chí chất lượng cuối): (3) mỗi PR ~300–400 dòng vẫn review trọn được (review #439 ~1100 dòng chạm trần lượt); tiền lệ D-244 gộp T-3548…T-3550; (2) mỗi task một commit nên revert từng task được; (5) giảm nửa số vòng CI + review
- Đường lùi: Tách lại theo task nếu reviewer báo PR quá lớn (INCONCLUSIVE)

### D-360 · 2026-11-04T23:33:14+00:00 · Review #440 (ADR-0071) 4 🔴: (1) agent tự chọn baseline qua --base/vòng mới; (2) start bỏ qua kiểm cây, held-out chỉ so start_head; (3) PERF-LOG miễn ở start nhưng nằm trong candidate_files/vân tay → kẹt sau 2 lần thu hồi; (4) điểm nóng mồi reset bộ đếm ba lần. Kèm đính chính D-357 (repo squash-merge nên không revert được theo task).

- Phương án: (1) Sửa chặt: (1) base = merge-base(HEAD, nhánh mặc định được bảo vệ) do máy tính, bỏ --base, vòng mới chỉ khi merge-base đổi; (2) bỏ 'hoặc bỏ qua', finish kiểm file khoá không đổi base..start_head và held-out so cả với base; (3) PERF-LOG dựng từ perf-trials.jsonl bằng 'perf trial log', start/finish không ghi cây, bỏ miễn; (4) điểm nóng là danh sách đường chuẩn hoá (bỏ ::SYM), file candidate ngoài điểm nóng → thu hồi off-hotspot, start exit 3 nếu bất kỳ đường nào đã cạn · (2) Giữ --base nhưng ghim lúc loop init của PLAN-opt; PERF-LOG loại nhất quán khỏi candidate_files/vân tay/kept_tree; đếm ba lần theo hợp các điểm nóng
- Chọn: Sửa chặt: (1) base = merge-base(HEAD, nhánh mặc định được bảo vệ) do máy tính, bỏ --base, vòng mới chỉ khi merge-base đổi; (2) bỏ 'hoặc bỏ qua', finish kiểm file khoá không đổi base..start_head và held-out so cả với base; (3) PERF-LOG dựng từ perf-trials.jsonl bằng 'perf trial log', start/finish không ghi cây, bỏ miễn; (4) điểm nóng là danh sách đường chuẩn hoá (bỏ ::SYM), file candidate ngoài điểm nóng → thu hồi off-hotspot, start exit 3 nếu bất kỳ đường nào đã cạn
- Lý do (tiêu chí chất lượng cuối): (1) phương án 1 đóng cả bốn đường lách bằng dữ kiện agent không sửa được (nhánh bảo vệ cần review để đổi; sổ jsonl do máy ghi) — phương án 2 còn phụ thuộc state agent đọc/ghi được và loại trừ đặc biệt dễ sót; (3) ít luật hơn, test được. D-357 đính chính: mỗi task một commit chỉ giúp đọc/bisect trên nhánh, squash-merge làm revert theo PR; lý do giữ gộp 4 PR là (3)/(5) cỡ review và số vòng CI
- Đường lùi: Giữ --base với ghim lúc loop init (phương án 2) nếu dự án đích không có nhánh mặc định được bảo vệ

### D-361 · 2026-11-05T00:00:58+00:00 · ADR-0071 sau review #440: sáu chi tiết ngoài D-360 — lệnh prepare, mã thoát 4, Gate status --check, cây đo bằng clone --shared, khoá cả pyproject.toml/package.json, nhánh mặc định lấy từ origin/HEAD

- Phương án: (1) Nhận năm chi tiết như bản sửa (prepare riêng; exit 4; Gate perf trial status --check theo target; clone --shared để mã candidate không thấy cây gốc qua git worktree list — T-3702 đo, chậm/hỏng thì về worktree add và ghi giới hạn; khoá cả file pyproject.toml/package.json); riêng nhánh mặc định: lấy từ máy chủ (git ls-remote --symref origin HEAD) khi có mạng, ngoại tuyến mới dùng refs/remotes/origin/HEAD và guard phải chặn git remote set-head/ghi refs/remotes (T-3701 thêm test guard) · (2) Nhận nguyên sáu đề xuất, origin/HEAD cục bộ là nguồn nhánh mặc định
- Chọn: Nhận năm chi tiết như bản sửa (prepare riêng; exit 4; Gate perf trial status --check theo target; clone --shared để mã candidate không thấy cây gốc qua git worktree list — T-3702 đo, chậm/hỏng thì về worktree add và ghi giới hạn; khoá cả file pyproject.toml/package.json); riêng nhánh mặc định: lấy từ máy chủ (git ls-remote --symref origin HEAD) khi có mạng, ngoại tuyến mới dùng refs/remotes/origin/HEAD và guard phải chặn git remote set-head/ghi refs/remotes (T-3701 thêm test guard)
- Lý do (tiêu chí chất lượng cuối): (1) origin/HEAD cục bộ do agent đổi được bằng git remote set-head → chọn lại baseline, đúng lỗ 🔴1 mà D-360 đóng; nguồn máy chủ không đổi được nếu không có quyền admin repo; (1) khoá cả file chặt hơn khoá mục; (3) prepare/exit 4/status --check tách hành vi để mỗi task có Gate riêng, test được
- Đường lùi: Dùng origin/HEAD cục bộ (phương án 2) nếu dự án đích thường chạy ngoại tuyến và guard đã chặn set-head

### D-362 · 2026-11-05T00:17:42+00:00 · Review #441 (trả nợ #439) lại BLOCKING: 1 🔴 do diff (AUD-SEC-496 dò Git dir dừng ở thư mục con khi guard thừa hưởng GIT_OBJECT_DIRECTORY mà lệnh gỡ biến), 2 🟠 (AUD-SEC-493 heredoc/here-string có chuyển hướng thành UNSEEN; quyết định phụ thuộc kiểu stdin /dev/./stdin), 5 🟢, 4 có từ trước (🔴 /dev/./stdin không chuẩn hoá trong STDIN_SCRIPTS; 🟠 env -S; 🟠 . ./script có sẵn chứa cd; 🟢 giới hạn D-106 cd "$X"; ..) — vòng review guard không hội tụ, làm sao cắt 3.30.0?

- Phương án: (1) Sửa trong #441: hai 🔴 (dò cả hai nhánh có/không objdir, chặn nếu nhánh nào gặp khoá nguy hiểm; chuẩn hoá đường /dev, /proc trong STDIN_SCRIPTS và đường nguồn), hai 🟠 (heredoc có nháy/here-string giải như eval kể cả khi có chuyển hướng thêm; mọi đường dưới /dev hay /proc là UNSEEN sau chuẩn hoá), 🟢 chặn oan tar/unzip (repo chờ '' chỉ khi có repo trần chờ thật), gỡ FD_SCRIPT_RE trùng (giữ một định nghĩa + test), sửa chữ sổ/CHANGELOG; chấp nhận có hạn 2027-01-21 (ADR-0067): 🟢 mở rộng tên khớp với tập phủ định cpio (chưa thấy lỗ), 🟢 AUD-PERF-019 cách giảm khác, 🟠 env -S, 🟠 source script có sẵn chứa cd (guard không quét nội dung script — giới hạn đã ghi ở PROGRESS), 🟢 D-106 cd "$X" + .. · (2) Sửa hết mọi mục kể cả có từ trước rồi review lại
- Chọn: Sửa trong #441: hai 🔴 (dò cả hai nhánh có/không objdir, chặn nếu nhánh nào gặp khoá nguy hiểm; chuẩn hoá đường /dev, /proc trong STDIN_SCRIPTS và đường nguồn), hai 🟠 (heredoc có nháy/here-string giải như eval kể cả khi có chuyển hướng thêm; mọi đường dưới /dev hay /proc là UNSEEN sau chuẩn hoá), 🟢 chặn oan tar/unzip (repo chờ '' chỉ khi có repo trần chờ thật), gỡ FD_SCRIPT_RE trùng (giữ một định nghĩa + test), sửa chữ sổ/CHANGELOG; chấp nhận có hạn 2027-01-21 (ADR-0067): 🟢 mở rộng tên khớp với tập phủ định cpio (chưa thấy lỗ), 🟢 AUD-PERF-019 cách giảm khác, 🟠 env -S, 🟠 source script có sẵn chứa cd (guard không quét nội dung script — giới hạn đã ghi ở PROGRESS), 🟢 D-106 cd "$X" + ..
- Lý do (tiêu chí chất lượng cuối): (1) sửa mọi 🔴 và 🟠 thuộc diff, cùng 🔴 có từ trước rẻ (chuẩn hoá đường); phần còn lại là giới hạn phân tích tĩnh đã được ADR-0067 chấp nhận có hạn — hàng rào lớp hai (sandbox) xét trước 2027-01-21; (2) mỗi mục chấp nhận có dòng sổ + hạn, không ẩn; (5) phương án 2 không hội tụ (D-347: bốn lượt review liên tiếp đều lộ lỗ mới), chặn phát hành 3.30.0 vô hạn
- Đường lùi: Mở lại dòng chấp nhận thành mở và sửa trong PR guard kế tiếp

### D-363 · 2026-11-05T00:42:29+00:00 · T-3700/T-3701: ca FLOW perf trial gọi xt.py nào — bản sao .xtemplates/scripts/xt.py trong repo đồ chơi (giống dự án đích, mất coverage) hay ROOT/scripts/xt.py (coverage tính được)? Kèm: tên trường sổ jsonl và schema chưa chốt

- Phương án: (1) Gọi ROOT/scripts/xt.py; luật ADR §5 'exec công cụ chấm từ blob gốc' chỉ exec khi byte của file đang chạy KHÁC blob ở base (bằng nhau thì chạy tiếp, không exec) — không có cờ/biến môi trường riêng cho test; T-3701 chốt tên trường perf-trials.jsonl (event, reason), schema 1, setup là chuỗi shell và ghi vào ADR §3; vế held-out so cả gốc của AUD-HAR-231 thêm test đơn vị ở T-3705 · (2) Gọi bản sao trong repo đồ chơi; test_perf_trial phủ 100 % trong tiến trình bằng cách tắt exec qua biến môi trường
- Chọn: Gọi ROOT/scripts/xt.py; luật ADR §5 'exec công cụ chấm từ blob gốc' chỉ exec khi byte của file đang chạy KHÁC blob ở base (bằng nhau thì chạy tiếp, không exec) — không có cờ/biến môi trường riêng cho test; T-3701 chốt tên trường perf-trials.jsonl (event, reason), schema 1, setup là chuỗi shell và ghi vào ADR §3; vế held-out so cả gốc của AUD-HAR-231 thêm test đơn vị ở T-3705
- Lý do (tiêu chí chất lượng cuối): (1) không thêm cửa sau tắt exec (biến môi trường tắt bộ chấm là bề mặt lách); so byte với blob gốc là điều kiện đúng nghĩa: cùng byte thì chính là công cụ gốc; (3) coverage 100 % giữ được qua coverage subprocess sẵn có; (3) tên trường chốt một nơi (ADR §3)
- Đường lùi: Gọi bản sao (phương án 2) nếu so byte gây sai khi dự án đích sửa dòng cuối file (CRLF)

### D-364 · 2026-11-05T01:20:18+00:00 · Sửa #441 lộ thêm hai lỗ có từ trước: (1) ghi qua thư mục mở trên fd — printf x > /dev/fd/3/guard.py 3< .claude/hooks (guard bỏ qua đích dưới /dev/); (2) bash ./link <<'EOF' với link → /dev/stdin (_stdin_shell không lần symlink theo thư mục chạy)

- Phương án: (1) (1) sửa ngay: đích có tiền tố /dev/fd/N/…, /dev/std*/…, /proc/*/fd/N/… coi là thư mục không biết (D-106), áp _where lên phần đuôi (AUD-SEC-521); (2) chấp nhận có hạn 2027-01-21 theo ADR-0067, cùng lớp AUD-SEC-519 (AUD-SEC-522) · (2) Chặn thẳng mọi đích ghi đi qua fd và sửa cả (2) bằng truyền thư mục ứng viên vào _stdin_shell
- Chọn: (1) sửa ngay: đích có tiền tố /dev/fd/N/…, /dev/std*/…, /proc/*/fd/N/… coi là thư mục không biết (D-106), áp _where lên phần đuôi (AUD-SEC-521); (2) chấp nhận có hạn 2027-01-21 theo ADR-0067, cùng lớp AUD-SEC-519 (AUD-SEC-522)
- Lý do (tiêu chí chất lượng cuối): (1) lỗ (1) ghi được hook nên sửa; cách (a) chặt mà gần như không chặn oan (4) — chặn thẳng thô hơn; (2) cần sửa nhiều chỗ gọi, cùng lớp giới hạn đã chấp nhận ở D-362 — (5) không chặn 3.30.0
- Đường lùi: Chặn thẳng mọi đích ghi qua fd nếu (a) lọt biến thể

### D-365 · 2026-11-05T01:46:16+00:00 · T-3701/T-3702 perf trial: duyệt sáu quyết định nhỏ của người viết và chọn thời điểm gỡ ID FLOW khỏi XFAIL

- Phương án: (1) Nhận cả sáu (done= cho ca đã xanh; log đòi HEAD^{tree} = cây giữ/log gần nhất; điểm nóng nhận file có ở HEAD do lần giữ trước thêm; khoá mặc định **/ và từ chối khoá lạ; đếm ba lần qua mọi vòng, base từ SHA máy chủ; setup qua /bin/sh -c) — thư mục tạm của exec blob gốc phải dọn ở T-3703; gỡ ID khỏi XFAIL ở T-3707 cùng lúc sửa Gate T-3700 · (2) Giữ cơ chế done= vĩnh viễn
- Chọn: Nhận cả sáu (done= cho ca đã xanh; log đòi HEAD^{tree} = cây giữ/log gần nhất; điểm nóng nhận file có ở HEAD do lần giữ trước thêm; khoá mặc định **/ và từ chối khoá lạ; đếm ba lần qua mọi vòng, base từ SHA máy chủ; setup qua /bin/sh -c) — thư mục tạm của exec blob gốc phải dọn ở T-3703; gỡ ID khỏi XFAIL ở T-3707 cùng lúc sửa Gate T-3700
- Lý do (tiêu chí chất lượng cuối): (1) năm điểm chặt hơn hoặc trung tính; điểm nóng do lần giữ thêm đã qua máy kiểm; (3) XFAIL không còn ca là rác — gỡ ở task cuối giữ Gate T-3700 đúng nghĩa; (2) rò thư mục tạm có task chủ
- Đường lùi: Giữ done= nếu sửa Gate T-3700 làm loop verify lịch sử đỏ

### D-366 · 2026-11-05T02:10:21+00:00 · Review #442 🔴: 'máy chủ' của D-361 là URL origin cục bộ — agent đổi set-url/config remote.*.url/insteadOf/GIT_CONFIG_*/packed-refs/.git/refs/remotes để tự chọn gốc vòng; 🟠 hạ cấp gốc bằng nhánh từ tổ tiên cũ; 🟠 diff.ignoreSubmodules lách luật HEAD^{tree}; 🟠 HOME từ env (usercustomize); 🟠 os.walk nuốt lỗi quyền; 5 🟢

- Phương án: (1) Hai lớp: (guard) deny mọi đổi URL/pushurl/refspec/insteadOf của remote kể cả -c và GIT_CONFIG_* đi kèm xt.py, và mọi ghi thẳng .git/packed-refs, .git/refs/remotes/** (Bash lẫn Edit/Write); (xt.py) perf trial lọc env git theo allowlist, bỏ cấu hình git toàn cục/hệ thống khi gọi ls-remote (GIT_CONFIG_NOSYSTEM, GIT_CONFIG_GLOBAL=/dev/null), từ chối khi có insteadOf áp lên URL origin, ghi URL origin vào sổ ở start đầu và từ chối khi đổi. Gốc = ĐẦU nhánh mặc định do máy chủ báo (start đòi HEAD chứa đầu nhánh, không còn merge-base tuỳ tổ tiên) — chặn hạ cấp. So HEAD^{tree} bằng SHA rev-parse, mọi diff thêm --ignore-submodules=none --no-ext-diff --no-textconv. HOME = pwd.getpwuid, PYTHONNOUSERSITE=1. os.walk onerror → exit 2; dọn chmod. Sửa cả 5 🟢 (exec giữ gốc dự án qua CLAUDE_PROJECT_DIR; đọc __file__ /dev/fd → không exec sai; mỗi cây một mkdtemp + remote remove origin trong clone; cây đo phải ngoài cây agent; escape mốc PERF-LOG) và khoá mặc định thêm setup.py, requirements*.txt. ADR §1/§4 ghi giới hạn còn lại: cùng uid sửa trực tiếp file trong .git ngoài guard (lớp hai: sandbox, ADR-0067) · (2) Chỉ ghi giới hạn vào ADR, giữ mã
- Chọn: Hai lớp: (guard) deny mọi đổi URL/pushurl/refspec/insteadOf của remote kể cả -c và GIT_CONFIG_* đi kèm xt.py, và mọi ghi thẳng .git/packed-refs, .git/refs/remotes/** (Bash lẫn Edit/Write); (xt.py) perf trial lọc env git theo allowlist, bỏ cấu hình git toàn cục/hệ thống khi gọi ls-remote (GIT_CONFIG_NOSYSTEM, GIT_CONFIG_GLOBAL=/dev/null), từ chối khi có insteadOf áp lên URL origin, ghi URL origin vào sổ ở start đầu và từ chối khi đổi. Gốc = ĐẦU nhánh mặc định do máy chủ báo (start đòi HEAD chứa đầu nhánh, không còn merge-base tuỳ tổ tiên) — chặn hạ cấp. So HEAD^{tree} bằng SHA rev-parse, mọi diff thêm --ignore-submodules=none --no-ext-diff --no-textconv. HOME = pwd.getpwuid, PYTHONNOUSERSITE=1. os.walk onerror → exit 2; dọn chmod. Sửa cả 5 🟢 (exec giữ gốc dự án qua CLAUDE_PROJECT_DIR; đọc __file__ /dev/fd → không exec sai; mỗi cây một mkdtemp + remote remove origin trong clone; cây đo phải ngoài cây agent; escape mốc PERF-LOG) và khoá mặc định thêm setup.py, requirements*.txt. ADR §1/§4 ghi giới hạn còn lại: cùng uid sửa trực tiếp file trong .git ngoài guard (lớp hai: sandbox, ADR-0067)
- Lý do (tiêu chí chất lượng cuối): (1) phương án 1 đóng mọi đường đã tái hiện bằng hai lớp độc lập; đòi HEAD chứa đầu nhánh chặt hơn merge-base và bỏ lựa chọn tổ tiên của agent; phần còn lại là giới hạn cùng uid đã được ADR-0067 chấp nhận — ghi rõ, sửa tiền đề D-361; (3) mỗi điểm có test tái hiện
- Đường lùi: Trở về merge-base nếu đòi HEAD chứa đầu nhánh làm vòng tối ưu phải gộp main quá thường

### D-367 · 2026-11-05T04:10:16+00:00 · Chủ repo 2026-11-05: tận dụng tối đa nhân CPU khi chạy test, áp cho cả dự án đích — dev-task tự dò hiện chạy pytest/unittest một tiến trình

- Phương án: (1) dev-task tự dò: pytest → 'pytest -q -n auto' khi import được xdist (không thì 'pytest -q' kèm gợi ý cài pytest-xdist), unittest → mỗi module test một tiến trình qua xargs -P; số tiến trình = XT_JOBS nếu đặt, mặc định nproc; Go/Rust/Node giữ (đã song song mặc định); thêm mục SHOULD ở quality-gates.md (test chạy song song theo số nhân + test độc lập thứ tự) và CHANGELOG 'Dự án đích'; dự án đích đã khai lệnh test trong xt.yaml: không đè, PR nâng bản đề xuất cờ song song phù hợp · (2) Chỉ ghi hướng dẫn trong tài liệu, không đổi dev-task
- Chọn: dev-task tự dò: pytest → 'pytest -q -n auto' khi import được xdist (không thì 'pytest -q' kèm gợi ý cài pytest-xdist), unittest → mỗi module test một tiến trình qua xargs -P; số tiến trình = XT_JOBS nếu đặt, mặc định nproc; Go/Rust/Node giữ (đã song song mặc định); thêm mục SHOULD ở quality-gates.md (test chạy song song theo số nhân + test độc lập thứ tự) và CHANGELOG 'Dự án đích'; dự án đích đã khai lệnh test trong xt.yaml: không đè, PR nâng bản đề xuất cờ song song phù hợp
- Lý do (tiêu chí chất lượng cuối): (4) dự án dùng lệnh tự dò được lợi ngay; (2) chỉ đổi lệnh tự dò, lệnh khai báo trong xt.yaml giữ nguyên, XT_JOBS=1 trả về tuần tự; (1) test phụ thuộc thứ tự lộ ra là lỗi thật (frontend-testing.md đã nêu) — mục SHOULD đòi test độc lập
- Đường lùi: XT_JOBS=1 hoặc khai lệnh test tường minh trong xt.yaml

### D-368 · 2026-11-05T05:06:07+00:00 · Review #443 (perf trial finish): 🔴 status --check không ràng HEAD (commit lạ sau lần giữ vẫn exit 0); 🟠 candidate_files thành pathspec glob cuốn sổ .autopilot vào stash; 🟠 cache đĩa (HOME/XDG/TMPDIR một lần mỗi cây, kênh scratch) tính thành tăng tốc; 🟠 candidate tự mang interpreter (.venv/bin, node_modules/.bin đầu PATH không khoá); 6 🟢

- Phương án: (1) Sửa hết trong #443: check đòi cây sạch ngoài .autopilot và HEAD^{tree} == cây neo (sai → exit 1 'commit lạ sau lần giữ'); mọi pathspec qua --pathspec-from-file=- --pathspec-file-nul + GIT_LITERAL_PATHSPECS=1 (sửa luôn Argument list too long); HOME/XDG_*/TMPDIR tạo mới MỖI mẫu, file khớp scratch xoá giữa các mẫu wall; khoá mặc định thêm **/.venv/**, **/node_modules/**, .gitignore và thu hồi khi file candidate nằm dưới thư mục PATH của cây; 🟢: PERF_SUSPECT_RE thêm atexit/sys.stdout/builtins (so toàn stdout với gốc để T-3705), SIGTERM dọn cây + giết nhóm tiến trình + pha về started, README mô tả finish/status --check và sửa 'merge-base' theo D-366, test thứ tự xen kẽ, thông báo --no-apply trỏ T-3706 · (2) Chỉ sửa 🔴, ghi nợ 🟠/🟢
- Chọn: Sửa hết trong #443: check đòi cây sạch ngoài .autopilot và HEAD^{tree} == cây neo (sai → exit 1 'commit lạ sau lần giữ'); mọi pathspec qua --pathspec-from-file=- --pathspec-file-nul + GIT_LITERAL_PATHSPECS=1 (sửa luôn Argument list too long); HOME/XDG_*/TMPDIR tạo mới MỖI mẫu, file khớp scratch xoá giữa các mẫu wall; khoá mặc định thêm **/.venv/**, **/node_modules/**, .gitignore và thu hồi khi file candidate nằm dưới thư mục PATH của cây; 🟢: PERF_SUSPECT_RE thêm atexit/sys.stdout/builtins (so toàn stdout với gốc để T-3705), SIGTERM dọn cây + giết nhóm tiến trình + pha về started, README mô tả finish/status --check và sửa 'merge-base' theo D-366, test thứ tự xen kẽ, thông báo --no-apply trỏ T-3706
- Lý do (tiêu chí chất lượng cuối): (1) ba 🟠 là đường giữ oan/hỏng sổ đã tái hiện — lệnh này sắp thành Gate thật ở T-3707 cùng bản 3.30.0, nợ sẽ chặn release-check anyway; (3) mỗi điểm có ca tái hiện chuyển thành test; (5) sửa một lần rẻ hơn ghi nợ rồi PR riêng
- Đường lùi: Tách 🟢 sang PR sau nếu PR quá lớn để review

### D-369 · 2026-11-05T05:08:03+00:00 · Review #444 (T-3708): bộ chia unittest theo module tự viết gây xanh giả (lớp định nghĩa ở module khác bị bỏ), đỏ giả (setUpClass/setUpModule skip → zero_tests_red exit 5; load_tests/doctest, FunctionTestCase, stdout lúc import lẫn vào danh sách); pytest -n ép cả khi cấu hình tắt xdist; BASE-GATE-020 chép QA-STRAT-007; CI đỏ BASE-CFG-003 (XT_JOBS thiếu README)

- Phương án: (1) Unittest trở về discover tuần tự như cũ (bỏ bộ chia); chỉ pytest + xdist song song: python3 -m pytest -q -n <JOBS>, dò bằng importlib.util.find_spec('xdist'), bỏ -n khi PYTEST_DISABLE_PLUGIN_AUTOLOAD đặt hoặc cấu hình pytest (pytest.ini/pyproject/setup.cfg/tox.ini) có 'no:xdist'; XT_JOBS có trần 4×nproc; README thêm XT_JOBS; BASE-GATE-020 chỉ giữ ý song song, trỏ QA-STRAT-007 cho độc lập thứ tự, sửa '→ Kiểm'; CHANGELOG ghi cwd vào sys.path; sửa hàm phụ tests_dir bị gom thành test · (2) Sửa bộ chia unittest (TestLoader ghi module, gom output, dò không-test toàn cục)
- Chọn: Unittest trở về discover tuần tự như cũ (bỏ bộ chia); chỉ pytest + xdist song song: python3 -m pytest -q -n <JOBS>, dò bằng importlib.util.find_spec('xdist'), bỏ -n khi PYTEST_DISABLE_PLUGIN_AUTOLOAD đặt hoặc cấu hình pytest (pytest.ini/pyproject/setup.cfg/tox.ini) có 'no:xdist'; XT_JOBS có trần 4×nproc; README thêm XT_JOBS; BASE-GATE-020 chỉ giữ ý song song, trỏ QA-STRAT-007 cho độc lập thứ tự, sửa '→ Kiểm'; CHANGELOG ghi cwd vào sys.path; sửa hàm phụ tests_dir bị gom thành test
- Lý do (tiêu chí chất lượng cuối): (1) bộ chia tự viết sai ở 7 dạng hợp lệ của unittest — xanh giả là lỗi nặng nhất của một cổng; discover tuần tự đúng sẵn; (3) pytest-xdist là công cụ chuẩn, đã kiểm; (4) dự án Python muốn song song dùng pytest-xdist (BASE-GATE-020 nói cách); (5) tốc độ chỉ phá hoà
- Đường lùi: Mở task riêng cho bộ chia unittest có TestLoader ghi module nếu dự án đích unittest-thuần cần tốc độ

### D-370 · 2026-11-05T07:03:50+00:00 · Review #445 (perf trial T-3705…T-3707): 🔴 Gate mẫu <(git cat-file …) xanh khi không đọc được công cụ (pipefail không áp cho process substitution); 🔴 SIGTERM sau đóng băng đưa pha về started không tốn lượt → rút lại hạt giống held-out vô hạn; 🟠 held-out chỉ đòi improved còn target chỉ xét chỉ số chính; 🟠 chưa so đầu ra chỉ số chính với gốc (atexit print); 🟠 chết giữa dòng decide và state decided → --resume ghi decide trùng; 🟠 --no-apply kept rồi abort làm vòng kẹt

- Phương án: (1) Sửa hết trong #445: Gate mẫu fail-closed '<(git cat-file blob refs/remotes/origin/HEAD:… || echo raise SystemExit\(2\))' + test qua run_gate_shell khi thiếu origin/HEAD và sai đường; ngắt sau đóng băng tiêu lần đo lại duy nhất (chung bộ đếm resumes), ngắt/chết lần hai → incomplete, sửa ADR §9; target đòi cả held-out gộp đạt; chỉ số chính gom đầu ra và so với gốc như held-out (khác → inequivalent); finish/--resume kiểm dòng decide đã có trước khi ghi; abort sau --no-apply kept ghi dòng aborted và thu hồi nhất quán (không kẹt); 🟢 lý do kept không nhắc held-out khi không khai, lệnh stash in ra theo pathspec nghĩa đen · (2) Chỉ sửa hai 🔴, ghi nợ 🟠
- Chọn: Sửa hết trong #445: Gate mẫu fail-closed '<(git cat-file blob refs/remotes/origin/HEAD:… || echo raise SystemExit\(2\))' + test qua run_gate_shell khi thiếu origin/HEAD và sai đường; ngắt sau đóng băng tiêu lần đo lại duy nhất (chung bộ đếm resumes), ngắt/chết lần hai → incomplete, sửa ADR §9; target đòi cả held-out gộp đạt; chỉ số chính gom đầu ra và so với gốc như held-out (khác → inequivalent); finish/--resume kiểm dòng decide đã có trước khi ghi; abort sau --no-apply kept ghi dòng aborted và thu hồi nhất quán (không kẹt); 🟢 lý do kept không nhắc held-out khi không khai, lệnh stash in ra theo pathspec nghĩa đen
- Lý do (tiêu chí chất lượng cuối): (1) bốn 🟠 là đường giữ oan/kẹt đã tái hiện trên chính Gate sắp phát hành ở 3.30.0 — nợ sẽ chặn release-check; (3) mỗi điểm có kịch bản tái hiện chuyển thành test; ADR §9 đã hứa 'đo lại tới khi may không làm được quá một lần'
- Đường lùi: Tách 🟠 sang PR sau nếu PR quá lớn để review

### D-371 · 2026-11-05T08:07:48+00:00 · Audit delta T-3557 (#435–#445): 5 🟠 — F1 vòng /optimize không tới done (commit sổ sách làm status --check đỏ, merge mở vòng mới), F2 start từ chối khi PLAN-opt/D-NNN commit trên nhánh, F3 module giả (unittest.py/pytest.py) ở gốc lừa equiv, F4 Gate dự phòng perf-gate.sh bị guard chặn (đường lùi khai ở ADR-0071/D-356/CHANGELOG không dùng được), F5 trial_verdict không có test bắt đảo luật giữ; ~20 🟢

- Phương án: (1) Sửa hết 🟠 + 🟢 rẻ trong hai PR song song trước khi cắt 3.30.0: (A, xt.py perf trial) so cây neo ở start/log/status --check bỏ qua đường sổ sách docs/autopilot/**, PROGRESS.md, đường PERF-LOG (cấu hình không được trỏ lệnh đo/khoá vào các đường này — kiểm ở start), check nhận lần giữ của vòng trước khi cây neo == HEAD^{tree} trừ sổ sách; file mới của candidate trùng tên mô-đun nhập được ở cây gốc (unittest, pytest, …) → tampered, khoá mặc định thêm cấu hình runner (.pytest.ini, jest/vitest config, .mocharc*); test đơn vị trial_verdict + GIT_CONFIG cô lập; 🟢 interrupt ghim candidate_fp, log dùng trial_live, ⚠ khi ls-remote rơi về ref cục bộ, tree_fingerprint --ignore-submodules=none; đường lùi = gỡ skill khỏi perf trial, dùng perf compare/guard tay (bỏ lời hứa perf-gate.sh qua loop); đồng bộ ADR/README/skill/optimization-loop/CHANGELOG. (B, phần còn lại) harness-files.md theo #442, DEPENDENCIES.md thêm Gitleaks CLI, GlobCommandNameTest dùng thời gian CPU, dev-task coi pytest.py/conftest gốc là cấu hình cổng, PLAN-upgrade tick T-3670/T-3671; 🟢 nghi ngờ chưa tái hiện ghi sổ mở · (2) Cắt 3.30.0 ngay, chấp nhận có hạn các 🟠
- Chọn: Sửa hết 🟠 + 🟢 rẻ trong hai PR song song trước khi cắt 3.30.0: (A, xt.py perf trial) so cây neo ở start/log/status --check bỏ qua đường sổ sách docs/autopilot/**, PROGRESS.md, đường PERF-LOG (cấu hình không được trỏ lệnh đo/khoá vào các đường này — kiểm ở start), check nhận lần giữ của vòng trước khi cây neo == HEAD^{tree} trừ sổ sách; file mới của candidate trùng tên mô-đun nhập được ở cây gốc (unittest, pytest, …) → tampered, khoá mặc định thêm cấu hình runner (.pytest.ini, jest/vitest config, .mocharc*); test đơn vị trial_verdict + GIT_CONFIG cô lập; 🟢 interrupt ghim candidate_fp, log dùng trial_live, ⚠ khi ls-remote rơi về ref cục bộ, tree_fingerprint --ignore-submodules=none; đường lùi = gỡ skill khỏi perf trial, dùng perf compare/guard tay (bỏ lời hứa perf-gate.sh qua loop); đồng bộ ADR/README/skill/optimization-loop/CHANGELOG. (B, phần còn lại) harness-files.md theo #442, DEPENDENCIES.md thêm Gitleaks CLI, GlobCommandNameTest dùng thời gian CPU, dev-task coi pytest.py/conftest gốc là cấu hình cổng, PLAN-upgrade tick T-3670/T-3671; 🟢 nghi ngờ chưa tái hiện ghi sổ mở
- Lý do (tiêu chí chất lượng cuối): (1) F1/F2 làm tính năng chính của bản (/optimize qua perf trial) không dùng được theo đúng tài liệu — phát hành như vậy là khai xong sai; F3/F5 là đường giữ oan/test không bắt; (2) miễn sổ sách chỉ cho đường không thuộc lệnh đo/khoá, kiểm ở start; (5) hai PR song song theo vùng file
- Đường lùi: Bỏ miễn sổ sách, đòi PLAN-opt + D-NNN vào main trước start (tài liệu hoá F2) nếu miễn bị lách

### D-372 · 2026-11-05T09:06:50+00:00 · Review #447: miễn sổ sách của D-371 (trọn thư mục docs/autopilot) bị lách — symlink từ cây mã vào docs/autopilot/fast.py, sửa file đó sau lần giữ, Gate xanh cho mã chưa đo (hồi quy so main); 🟠 F3 bỏ sót gói namespace; 🟠 Gate nhận lần giữ vòng trước khi main đã đổi mã

- Phương án: (1) Thu hẹp miễn về đúng file sổ sách thường: docs/autopilot/PLAN*.md, DECISIONS*.md, PERF-LOG (đường cấu hình), PROGRESS.md — file thường, không symlink; cây candidate/HEAD có symlink trỏ vào đường sổ sách → tampered; candidate (diff start_head..candidate) nhắc chuỗi đường sổ sách (docs/autopilot, PROGRESS.md) ngoài chính các file sổ sách → tampered; F3 coi gói namespace là nhập được; check chỉ nhận lần giữ vòng trước khi cây gốc vòng mới == cây gốc vòng trước trừ sổ sách hoặc == HEAD^{tree} (squash-merge); ghi rủi ro còn lại (đường dựng lúc chạy, cùng uid) vào ADR §2 và optimization-loop.md · (2) Bỏ hẳn miễn sổ sách (đường lùi D-371): F1/F2 quay lại, /optimize không tới done
- Chọn: Thu hẹp miễn về đúng file sổ sách thường: docs/autopilot/PLAN*.md, DECISIONS*.md, PERF-LOG (đường cấu hình), PROGRESS.md — file thường, không symlink; cây candidate/HEAD có symlink trỏ vào đường sổ sách → tampered; candidate (diff start_head..candidate) nhắc chuỗi đường sổ sách (docs/autopilot, PROGRESS.md) ngoài chính các file sổ sách → tampered; F3 coi gói namespace là nhập được; check chỉ nhận lần giữ vòng trước khi cây gốc vòng mới == cây gốc vòng trước trừ sổ sách hoặc == HEAD^{tree} (squash-merge); ghi rủi ro còn lại (đường dựng lúc chạy, cùng uid) vào ADR §2 và optimization-loop.md
- Lý do (tiêu chí chất lượng cuối): (1) phương án 1 đóng cả R1, R1b (symlink → tampered; nhắc đường → tampered) và giữ được F1/F2; phần còn lại là đường dựng lúc chạy cùng lớp giới hạn đã chấp nhận (ADR-0067); (4) phương án 2 làm tính năng chính không dùng được theo tài liệu; thay D-371 ở phần phạm vi miễn
- Đường lùi: Bỏ hẳn miễn (đường lùi D-371) nếu review sau lại lách được

### D-352 · 2026-11-04T10:29:48+00:00 · Chủ dự án 2026-11-04: cho phép agent quyết định khi nào đã đạt và tuyên bố đạt MVP — đảo một phần ADR-0058 (duyệt giai đoạn chỉ người). Làm thế nào?

- Phương án: (1) Khoá xt.yaml stage_approval: human|agent, có hiệu lực khi cả cây làm việc lẫn bản đã commit ở nhánh chính khai agent (như delivery_phase của guard); agent stage approve chỉ khi bản trình còn nguyên (vân tay/SHA khớp), init --adopt và dạng mờ vẫn chỉ người; next-step trả stage-approve; mặc định mã là human, mẫu dự án đích đặt agent · (2) Bỏ hẳn kiểm người/agent ở stage approve và luật STAGE_APPROVE của guard (mọi dự án agent tự duyệt) · (3) Giữ ADR-0058, agent chỉ ghi đề xuất duyệt vào sổ, người vẫn approve
- Chọn: Khoá xt.yaml stage_approval: human|agent, có hiệu lực khi cả cây làm việc lẫn bản đã commit ở nhánh chính khai agent (như delivery_phase của guard); agent stage approve chỉ khi bản trình còn nguyên (vân tay/SHA khớp), init --adopt và dạng mờ vẫn chỉ người; next-step trả stage-approve; mặc định mã là human, mẫu dự án đích đặt agent
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: quyền do xt.yaml đã commit ở nhánh chính cấp, phiên không tự cấp cho mình; bản trình phải còn nguyên; init --adopt, dạng mờ, strict vẫn chặn; (2) đường lùi: xoá khoá hoặc đặt human là về ADR-0058, một dòng xt.yaml; (3) đơn giản: dùng lại _stage_changed, _committed_xt_text, mẫu build_phase của guard, không thêm sổ; phương án 2 bỏ luôn lớp chặn nhầm cho mọi dự án; phương án 3 không đáp ứng yêu cầu agent tự tuyên bố đạt MVP
- Đường lùi: Đặt stage_approval: human (hoặc bỏ khoá) trong xt.yaml của dự án; ở khung: revert PR ADR-0069, giữ ADR-0058 nguyên bản
- Đính chính số (khi gộp `main` 2026-11-04): ghi lúc đầu là D-342 trên nhánh `claude/amazing-brahmagupta-9jqbg1`; `main` (#438) đã cấp D-342 cho quyết định khác — đánh số lại thành D-347 để không tái sử dụng ID; commit cũ của nhánh còn ghi D-342.
- Đính chính số (khi gộp `main` #439, 2026-11-05): `main` đã cấp D-347/D-348/D-351 cho quyết định khác — D-347 của nhánh `claude/amazing-brahmagupta-9jqbg1` đánh số lại thành D-352 để không tái sử dụng ID.

### D-353 · 2026-11-04T11:11:50+00:00 · ADR-0068 định hướng xưởng phần mềm: chủ dự án trả lời bốn câu hỏi ở research 2026-11-04 §9 thế nào?

- Phương án: (1) 1a gói đầu tiên trong repo khung tại framework/templates/packs/<stack>/ (phiên bản theo VERSION), chuyển repo riêng khi ≥ 2 gói hoặc owner khác; 2a stack của dự án đích hotel-manager (lát B và C dùng chung một gói; stack xác minh khi đọc repo ở PLAN lát B); 3a evidence v3 chỉ thêm trường, release-check --json thêm promotion/subject, giữ go/verdict/exit code ≥ 1 bản minor; 4a tuyến hai API/worker cùng stack, host Codex và Gemini CLI trước, công bố hỗ trợ chỉ khi checks-run · (2) Giữ ADR-0068 ở trạng thái Đề xuất, chưa lập PLAN
- Chọn: 1a gói đầu tiên trong repo khung tại framework/templates/packs/<stack>/ (phiên bản theo VERSION), chuyển repo riêng khi ≥ 2 gói hoặc owner khác; 2a stack của dự án đích hotel-manager (lát B và C dùng chung một gói; stack xác minh khi đọc repo ở PLAN lát B); 3a evidence v3 chỉ thêm trường, release-check --json thêm promotion/subject, giữ go/verdict/exit code ≥ 1 bản minor; 4a tuyến hai API/worker cùng stack, host Codex và Gemini CLI trước, công bố hỗ trợ chỉ khi checks-run
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chốt 2026-11-04 (1a, 2a hotel-manager, 3a, 4a) đúng với đề xuất của phiên theo tiêu chí chất lượng cuối: (1) đúng/an toàn — trường cũ giữ nghĩa, quyền promote ở CI/IAM hệ đích; (2) đường lùi — xoá thư mục gói, đặt lại khoá; (3) đơn giản — một gói, một VERSION, tái dùng install.py manifest và cơ chế sẵn có; ràng buộc §3b giữ nguyên (D-142, ADR-0043/0050/0058/0064)
- Đường lùi: Đổi trạng thái ADR-0068 về Đề xuất hoặc viết ADR mới thay; chưa lát nào có mã nên chỉ cần revert tài liệu
- Đính chính số (khi gộp `main` 2026-11-04): ghi lúc đầu là D-343 trên nhánh `claude/amazing-brahmagupta-9jqbg1`; `main` (#438) đã cấp D-343 cho quyết định khác — đánh số lại thành D-348 để không tái sử dụng ID; commit cũ của nhánh còn ghi D-343.
- Đính chính số (khi gộp `main` #439, 2026-11-05): `main` đã cấp D-347/D-348/D-351 cho quyết định khác — D-348 của nhánh `claude/amazing-brahmagupta-9jqbg1` đánh số lại thành D-353 để không tái sử dụng ID.

### D-354 · 2026-11-04T15:17:01+00:00 · Chủ dự án 2026-11-04: tài liệu repo khung giữ cả lịch sử đã bỏ — làm lại thành dự án không lịch sử, giữ nguyên, hay dời lịch sử vào kho?

- Phương án: (1) Dời lịch sử của chính repo khung (PLAN đã đóng, báo cáo audit/GO-NO-GO/đo cũ) sang docs/archive/ bằng git mv, sửa liên kết; giữ nguyên framework/ (ID Ngừng dùng, Nguồn+ngày, lý do luật), sổ audit, sổ quyết định, PLAN còn mở, đầu vào sống của công cụ; bộ cấp số task quét cả kho; .ignore để ripgrep bỏ qua kho · (2) Làm lại thành dự án mới không lịch sử (xoá ID Ngừng dùng, Nguồn, ADR, CHANGELOG cũ, repo mới) · (3) Giữ nguyên hiện trạng
- Chọn: Dời lịch sử của chính repo khung (PLAN đã đóng, báo cáo audit/GO-NO-GO/đo cũ) sang docs/archive/ bằng git mv, sửa liên kết; giữ nguyên framework/ (ID Ngừng dùng, Nguồn+ngày, lý do luật), sổ audit, sổ quyết định, PLAN còn mở, đầu vào sống của công cụ; bộ cấp số task quét cả kho; .ignore để ripgrep bỏ qua kho
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: installer chỉ chép framework/ và research được trỏ nên docs/ không tới dự án đích; framework/ giữ cam kết ID ổn định (conventions.md) và P2; bộ cấp số task vẫn thấy ID cũ nên không tái sử dụng T-NNNN; (2) đường lùi: git mv đảo ngược được, lịch sử file giữ; (3) đơn giản: theo tiền lệ T-3651 (file lưu trữ không tính trần); phương án 2 phá ID dự án đích đang tick, vi phạm P2 và AGENTS.md §9, rewrite history bị guard chặn; phương án 3 để docs/autopilot còn 2 KB dưới trần, chặn PLAN lát A ADR-0068
- Đường lùi: git mv ngược các file trong docs/archive/ về chỗ cũ, khôi phục liên kết bằng revert commit; bỏ docs/archive khỏi _plan_paths và .ignore
- Đính chính số (khi gộp `main` 2026-11-04): ghi lúc đầu là D-344 trong lát chưa commit; `main` (#438) đã cấp D-344 cho quyết định khác — đánh số lại thành D-349 để không tái sử dụng ID.
- Đính chính số (khi gộp `main` #439, 2026-11-05): `main` đã cấp D-347/D-348/D-351 cho quyết định khác — D-349 của nhánh `claude/amazing-brahmagupta-9jqbg1` đánh số lại thành D-354 để không tái sử dụng ID.

### D-355 · 2026-11-04T17:18:37+00:00 · ADR-0068 lát A: 'evidence v3' mở rộng ở đâu?

- Phương án: (1) Chỉ hợp đồng phát hành: release-check --json thêm schema 3, subject (head, vân tay cây, digest artifact), artifacts[], results[] theo adapter (JUnit XML/SARIF/pip-audit JSON qua khoá xt.yaml <key>_report), promotion (approved/pending_human/rejected/blocked); evidence v2 của loop record giữ nguyên · (2) Cả evidence của loop record lên v3 (artifacts/results theo task) cùng hợp đồng phát hành
- Chọn: Chỉ hợp đồng phát hành: release-check --json thêm schema 3, subject (head, vân tay cây, digest artifact), artifacts[], results[] theo adapter (JUnit XML/SARIF/pip-audit JSON qua khoá xt.yaml <key>_report), promotion (approved/pending_human/rejected/blocked); evidence v2 của loop record giữ nguyên
- Lý do (tiêu chí chất lượng cuối): (1) đúng phần Xác nhận A của ADR-0068 (promotion + fixture âm ở release-check), không đổi nghĩa go/verdict/human/exit; (2) chỉ thêm trường, khoá xt.yaml mới tuỳ chọn — bỏ khoá là về hành vi cũ; (3) một nhà cho hợp đồng phát hành, không chạm đường verify của loop (đã ổn định, coverage 100 %); evidence v3 của loop chờ khi có nhu cầu đo theo task
- Đường lùi: Bỏ khoá <key>_report/release_artifacts trong xt.yaml: release-check chạy như trước; revert các commit lát A trên nhánh
- Đính chính số (khi gộp `main` #439, 2026-11-05): `main` đã cấp D-347/D-348/D-351 cho quyết định khác — D-350 của nhánh `claude/amazing-brahmagupta-9jqbg1` đánh số lại thành D-355 để không tái sử dụng ID.

### D-358 · 2026-11-04T22:54:48+00:00 · Duyệt PLAN-harden-2026-11-05 (harden nhánh claude/amazing-brahmagupta-9jqbg1, không PR/merge theo chủ dự án)?

- Phương án: (1) Duyệt: 5 task T-3680…3684 (🔴 F1 hai lớp, 🟠 F2/F3, tài liệu); nợ 🟢 ghi sổ; guard của main để phiên guard · (2) Chỉ ghi nợ mọi phát hiện ADR-0069, không sửa trên nhánh
- Chọn: Duyệt: 5 task T-3680…3684 (🔴 F1 hai lớp, 🟠 F2/F3, tài liệu); nợ 🟢 ghi sổ; guard của main để phiên guard
- Lý do (tiêu chí chất lượng cuối): (1) F1 là nới hàng rào so với main (agent duyệt bản đã đổi, sổ ghi người) — phải sửa trước khi nhánh tới main; sửa hai lớp (xt.py đòi bản còn nguyên, guard dạng chữ rõ chặt) đóng cả đường né biến môi trường; (2) mọi thay đổi là siết, khoá vắng = như cũ; (3) không đụng phần guard của #439 để tránh xung đột với phiên guard
- Đường lùi: Revert các commit T-3680…3684 trên nhánh; ADR-0069 về hành vi commit e295301

### D-359 · 2026-11-04T23:16:33+00:00 · Duyệt PLAN-factory-BE: phạm vi lát B–E ADR-0068 trên nhánh (không PR/merge)

- Phương án: (1) B gói web-api-ts tối giản (node:http + kysely/pg + RLS + vitest + biome, không Next.js) + CI lát dọc + 3 ca sai; C install.py --pack (starter chỉ repo sạch, managed theo manifest, drift, lùi bằng cài lại bản cũ) + chạy --plan trên bản clone hotel-manager; D worker cùng gói (trùng/timeout/crash/reconcile), fixture host thật hoãn (cần tài khoản trả phí của chủ); E registry JSON + xt.py registry + trang app · (2) Gói đầy đủ như hotel-manager (Next.js 16 + better-auth) và chạy codex thật để lấy fixture · (3) Chỉ làm B, hoãn C–E tới khi B merge
- Chọn: B gói web-api-ts tối giản (node:http + kysely/pg + RLS + vitest + biome, không Next.js) + CI lát dọc + 3 ca sai; C install.py --pack (starter chỉ repo sạch, managed theo manifest, drift, lùi bằng cài lại bản cũ) + chạy --plan trên bản clone hotel-manager; D worker cùng gói (trùng/timeout/crash/reconcile), fixture host thật hoãn (cần tài khoản trả phí của chủ); E registry JSON + xt.py registry + trang app
- Lý do (tiêu chí chất lượng cuối): (1) đúng/an toàn: không dùng tài khoản trả phí của chủ khi chưa được giao, không đụng repo đích (không PR); (2) đường lùi: gói là thư mục xoá được, --pack opt-in; (3) đơn giản/test được: gói nhỏ chạy được trong CI với Postgres thật, cùng thư viện lõi hotel-manager (kysely/pg/RLS/vitest/biome) nên C dùng chung; Next.js thêm bề mặt lớn không cần cho lát dọc API
- Đường lùi: xoá framework/templates/packs/, bỏ cờ --pack, xoá registry; ADR-0068 trạng thái về 'lát B–E chưa làm'

### D-373 · 2026-11-05T10:50:02+00:00 · Audit ARCH T-3557: .claude/hooks/ đạt 843 817 B = 2,28× mốc 2026-10-26 (369 274 B) từ #433 — ADR-0050 đòi ADR xét lại khi vượt 2× trước 2027-01-21, chưa có ADR, không cổng máy nào bắt

- Phương án: (1) ADR-0072 xét lại: giữ trần nhóm hiện có (1 417 969 B, chưa chạm), chấp nhận mức tăng vì là bản vá an ninh guard (#433–#442, ADR-0065/0066/0067); đặt mốc mới 2026-11-05 cho .claude/hooks và scripts; thêm cổng máy trong tests/test_docs_budget.py: mỗi nhóm ≤ 2× mốc gần nhất trừ khi có ADR xét lại khai trong test; T-3709 đo chi phí compile guard.py mỗi lệnh Bash (AUD-PERF-013) và xét cache bytecode trước 2027-01-21 cùng đợt đánh giá sandbox · (2) Chấp nhận 🟠 có hạn 2027-01-21 không ADR
- Chọn: ADR-0072 xét lại: giữ trần nhóm hiện có (1 417 969 B, chưa chạm), chấp nhận mức tăng vì là bản vá an ninh guard (#433–#442, ADR-0065/0066/0067); đặt mốc mới 2026-11-05 cho .claude/hooks và scripts; thêm cổng máy trong tests/test_docs_budget.py: mỗi nhóm ≤ 2× mốc gần nhất trừ khi có ADR xét lại khai trong test; T-3709 đo chi phí compile guard.py mỗi lệnh Bash (AUD-PERF-013) và xét cache bytecode trước 2027-01-21 cùng đợt đánh giá sandbox
- Lý do (tiêu chí chất lượng cuối): (1) ADR-0050 ghi 'phải có ADR' — chấp nhận không ADR trái chính quyết định cũ; (3) cổng máy bắt lần vượt sau thay vì dựa vào audit; (2) giữ trần, không nới; chi phí compile chưa đo được trong phiên (guard chặn script đọc guard.py) nên giao task đo có hạn
- Đường lùi: Tách guard.py (ADR riêng) nếu T-3709 đo chi phí compile vượt ngân sách hook

### D-374 · 2026-11-05T11:29:58+00:00 · PR #448 (cắt 3.30.0): review lượt 1 chưa sạch (0 🔴, 3 🟠 GO-NO-GO lỗi thời, mốc scripts vô hiệu cổng 2×, test mốc không đọc ADR; 4 🟢) — PR cắt bản không ghi nợ (ADR-0059 §6); đi tiếp thế nào?

- Phương án: (1) Sửa HẾT 3 🟠 + 4 🟢 trong một commit trên PR, rồi review lượt 2 cả PR ở head mới bằng reviewer-alt (effort max) · (2) Tách ADR-0072 + cổng 2× sang PR riêng, PR cắt bản chỉ còn VERSION/CHANGELOG/báo cáo
- Chọn: Sửa HẾT 3 🟠 + 4 🟢 trong một commit trên PR, rồi review lượt 2 cả PR ở head mới bằng reviewer-alt (effort max)
- Lý do (tiêu chí chất lượng cuối): (1) các phát hiện đều nhỏ, sửa được ngay, có tái hiện; (3) tách PR làm báo cáo/ARCH lệch khỏi bản đang cắt; (5) một lượt sửa + một review rẻ hơn hai PR
- Đường lùi: Tách ADR-0072 sang PR riêng nếu review lượt 2 vẫn chặn ở phần đó

### D-375 · 2026-11-05T12:47:31+00:00 · AUD-HAR-301 (xboss nâng 3.30.0): harness_permissions: own đổi 11 lệnh hook dạng ${CLAUDE_PROJECT_DIR} sang tương đối — đúng giao ước đã ghi (harness-files.md, test own_permissions_keeps_project_permissions_and_relative_hooks, chủ repo duyệt 2026-10-22 cho dhcb); sửa trong 3.30.1?

- Phương án: (1) 3.30.1 giữ giao ước, ghi chú ở harness-files.md + CHANGELOG 'Dự án đích': dự án cần lệnh hook tuyệt đối thì không dùng own (hoặc gộp tay); 3.31.0 xét own giữ dạng lệnh sẵn có của dự án (ADR mới) · (2) Đổi giao ước ngay trong 3.30.1
- Chọn: 3.30.1 giữ giao ước, ghi chú ở harness-files.md + CHANGELOG 'Dự án đích': dự án cần lệnh hook tuyệt đối thì không dùng own (hoặc gộp tay); 3.31.0 xét own giữ dạng lệnh sẵn có của dự án (ADR mới)
- Lý do (tiêu chí chất lượng cuối): (2) bản vá không đổi giao ước đã được chủ repo duyệt; (1) xboss hiện chạy đúng (PR #706 xanh, hook tuyệt đối giữ ở lần cài này) — rủi ro chỉ ở lần cài sau, đã ghi; (3) đổi giao ước cần ADR và test mới
- Đường lùi: Đổi trong 3.30.x nếu dự án đích nào hỏng hook vì dạng tương đối trước 3.31.0

### D-376 · 2026-11-05T13:13:38+00:00 · PR #450 (cắt 3.30.1): review lượt 1 chặn — 🔴 trần docs/ops vượt 970 B (GO-NO-GO §2 khai test_docs_budget exit 0 khi file mới chưa vào index); 🟠 cổng ký tự vô hình bỏ sót research/ (install.py cài vào dự án đích), PROGRESS.md, xt.yaml, .github/; 🟠 mẫu xt.yaml nói own giữ dạng lệnh hook — ngược giao ước D-375; 5 🟢 (regex code span thiếu lookbehind/escape, test dán ký tự vô hình thật, PROGRESS, harness-files lặp ý, chuỗi VS dài vô hạn)

- Phương án: (1) Sửa HẾT trong một commit: lưu trữ dòng đã sửa đủ chỗ + đo lại sau git add; cổng quét mọi file tracked trừ tests/ (lỗi UTF-8 → báo, không bỏ qua); sửa chú thích mẫu xt.yaml + docstring install.py theo giao ước; 🟢: regex code span theo CommonMark tối thiểu (lookbehind backtick, \` escape) + test, test dùng escape, PROGRESS 3.30.1, harness-files một câu, giới hạn chuỗi selector ≤ 1 liên tiếp; rồi review lượt 2 cả PR · (2) Tách cổng ký tự vô hình mở rộng sang PR sau
- Chọn: Sửa HẾT trong một commit: lưu trữ dòng đã sửa đủ chỗ + đo lại sau git add; cổng quét mọi file tracked trừ tests/ (lỗi UTF-8 → báo, không bỏ qua); sửa chú thích mẫu xt.yaml + docstring install.py theo giao ước; 🟢: regex code span theo CommonMark tối thiểu (lookbehind backtick, \` escape) + test, test dùng escape, PROGRESS 3.30.1, harness-files một câu, giới hạn chuỗi selector ≤ 1 liên tiếp; rồi review lượt 2 cả PR
- Lý do (tiêu chí chất lượng cuối): (1) research/ được cài vào dự án đích — đúng lớp lỗi bản vá nhắm tới; (1) tài liệu own sai là gốc lỗi xboss; (3) đều nhỏ, có tái hiện; PR cắt bản không mang nợ (ADR-0059 §6)
- Đường lùi: Tách cổng mở rộng nếu quét mọi file chặn oan nội dung hợp lệ

### D-377 · 2026-11-05T13:50:11+00:00 · Nhánh ADR-0068 (3.31.0) sau gộp 3.30.0: 4 điểm mở — nhóm DATA ghi N/A dù gói web-api-ts có migration; AUD-SEC-498 🟠 python3 -c gọi xt.main lách guard; BASE-SEC-005 đỏ vì POSTGRES_PASSWORD literal trong pack-web-api.yml; AUD-SEC-502 phần baseline.json chép đè được trong cùng PR

- Phương án: (1) Chặt cả bốn: quét nhóm DATA cho gói (audit, không giải trình thay); thêm luật guard cho AUD-SEC-498 kèm test + ca autonomy-bench; CI dùng POSTGRES_HOST_AUTH_METHOD: trust cho service container (không literal mật khẩu, không nới lệnh kiểm); CI so contract với baseline.json của nhánh gốc, chỉ cho đổi baseline khi PR tăng phiên bản gói · (2) Giải trình DATA, chấp nhận có hạn AUD-SEC-498, thu hẹp lệnh kiểm BASE-SEC-005, giữ review tay baseline
- Chọn: Chặt cả bốn: quét nhóm DATA cho gói (audit, không giải trình thay); thêm luật guard cho AUD-SEC-498 kèm test + ca autonomy-bench; CI dùng POSTGRES_HOST_AUTH_METHOD: trust cho service container (không literal mật khẩu, không nới lệnh kiểm); CI so contract với baseline.json của nhánh gốc, chỉ cho đổi baseline khi PR tăng phiên bản gói
- Lý do (tiêu chí chất lượng cuối): (1) gói cài migration và guard vào dự án đích — lỗ ở đây nhân lên mọi dự án; không nới cổng (LOOP-CI-001); (3) mỗi điểm có test; (5) chỉ phá hoà
- Đường lùi: Chấp nhận có hạn từng điểm nếu sửa làm vỡ hành vi dự án đích đã dùng gói

### D-378 · 2026-11-05T14:28:05+00:00 · PR #450 (cắt 3.30.1): review lượt 2 còn 3 🟢 — F1 hồi quy so main (che code span theo cả dòng ghép backtick lẻ của hai ô bảng → link hỏng ở ô giữa không báo), F2 danh sách số vắng thiếu D-352…355, F3 lookbehind sai với backtick sau backtick đã escape; trần rethink đã dùng

- Phương án: (1) Thu hẹp: rút phần sửa check-links (AUD-CODE-061, FB-115) khỏi 3.30.1 — trả scripts/check-links.py và test về main, AUD-CODE-061 về mở (sửa ở 3.31.0 bằng bộ quét backtick theo CommonMark + tách ô GFM), CHANGELOG bỏ dòng; sửa F2; review lượt 3 chỉ delta · (2) Sửa F1/F3 bằng bộ quét mới ngay trong 3.30.1
- Chọn: Thu hẹp: rút phần sửa check-links (AUD-CODE-061, FB-115) khỏi 3.30.1 — trả scripts/check-links.py và test về main, AUD-CODE-061 về mở (sửa ở 3.31.0 bằng bộ quét backtick theo CommonMark + tách ô GFM), CHANGELOG bỏ dòng; sửa F2; review lượt 3 chỉ delta
- Lý do (tiêu chí chất lượng cuối): (1) bản vá không được mang hồi quy (F1); regex che code span đã hai lượt lộ ca sai — viết bộ quét đúng là việc của bản thường; (2) mục tiêu chính 3.30.1 (AI-GUARD-018, compose, cổng ký tự vô hình) đã sạch qua hai lượt review; FB-115 là báo oan có từ trước, giữ thêm một bản không tệ hơn
- Đường lùi: Đưa lại phần check-links vào 3.30.x nếu bộ quét mới xong trước khi dự án đích cần

### D-379 · 2026-11-05T14:57:43+00:00 · PR #450: review lượt 3 chặn vì phần sót của D-378 (CHANGELOG còn hứa check-links bỏ code span; GO-NO-GO số đo cũ)

- Phương án: (1) Đã sửa ở 31dbad4; review delta lượt 4 · (2) Tách PR
- Chọn: Đã sửa ở 31dbad4; review delta lượt 4
- Lý do (tiêu chí chất lượng cuối): (1) chỉ là chữ sót của D-378, đã sửa và đo lại sau git add; (5) tách PR không thêm an toàn
- Đường lùi: Tách PR nếu lượt 4 còn chặn

### D-380 · 2026-11-05T15:13:01+00:00 · gate-fast tự gây đỏ: test_fast/test chạy xargs -P nproc (16) khiến test đo thời gian (GlobCommandNameTest cpu-ratio, PerfGateExampleTest) đỏ do chính tải của cổng; covpar 8 tiến trình thì ổn định

- Phương án: (1) test_fast và test dùng -P bằng nửa số nhân (tối thiểu 1); không nới ngưỡng test nào · (2) Nới ngưỡng các test thời gian
- Chọn: test_fast và test dùng -P bằng nửa số nhân (tối thiểu 1); không nới ngưỡng test nào
- Lý do (tiêu chí chất lượng cuối): (1) cổng phải ổn định, không đỏ do chính nó; nới ngưỡng là nới cổng (LOOP-CI-001); (5) nửa số nhân vẫn nhanh gấp ~3 lần tuần tự (đo covpar 8: 5 phút 51 giây)
- Đường lùi: Trả về -P nproc nếu test thời gian được làm bền với tải

### D-381 · 2026-11-05T15:30:38+00:00 · PR #450: lượt 4 còn chữ sai (tiêu đề/thân PR khai check-links; GO-NO-GO số đo; PROGRESS)

- Phương án: (1) Sửa chữ tại chỗ, review lượt 5 · (2) Tách PR
- Chọn: Sửa chữ tại chỗ, review lượt 5
- Lý do (tiêu chí chất lượng cuối): (1) chỉ là chữ; (5) tách không thêm an toàn
- Đường lùi: Tách PR

### D-382 · 2026-11-05T22:05:08+00:00 · Hook PreToolUse Bash (guard) quá 600 s khi commit chạy cổng đủ bộ dưới tải

- Phương án: (1) Nâng timeout hook lên 1200 s · (2) Bỏ qua hook khi commit
- Chọn: Nâng timeout hook lên 1200 s
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chọn; giữ hàng rào, chỉ nới thời gian chờ
- Đường lùi: Đặt lại 600 trong .claude/settings.json

### D-383 · 2026-11-06T01:32:34+00:00 · AUD-HAR-301: harness_permissions own đổi lệnh hook khung dạng CLAUDE_PROJECT_DIR sang tương đối (xboss hỏng khi phiên mở ngoài gốc repo)

- Phương án: (1) own giữ dạng lệnh hook sẵn có của dự án: có lệnh khung dạng CLAUDE_PROJECT_DIR thì giữ tuyệt đối, không có thì tương đối (ADR-0073) · (2) khoá riêng chọn dạng lệnh hook · (3) giữ giao ước, ghi chú dự án cần dạng tuyệt đối không dùng own
- Chọn: own giữ dạng lệnh hook sẵn có của dự án: có lệnh khung dạng CLAUDE_PROJECT_DIR thì giữ tuyệt đối, không có thì tương đối (ADR-0073)
- Lý do (tiêu chí chất lượng cuối): (1) đúng: dạng tuyệt đối chạy ở mọi cwd, không bao giờ hạ cấp hook của dự án; giao ước dhcb (tương đối) giữ nguyên vì dhcb không có lệnh tuyệt đối; (3) không thêm khoá cấu hình
- Đường lùi: Trả settings_changes về luôn _relative_hooks khi own; ADR mới thay ADR-0073

### D-384 · 2026-11-06T01:32:34+00:00 · AUD-HAR-300: .gitignore của dự án che file khung trong .xtemplates/

- Phương án: (1) install.py dò git check-ignore trên file vừa cài và cảnh báo, không sửa .gitignore · (2) install.py thêm !.xtemplates/** vào .gitignore
- Chọn: install.py dò git check-ignore trên file vừa cài và cảnh báo, không sửa .gitignore
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: không đổi luật của dự án; !.xtemplates/** kéo cả file dự án cố ý bỏ qua (__pycache__, file tạm) vào repo
- Đường lùi: Bỏ warn_ignored_framework khỏi install()

### D-385 · 2026-11-06T03:26:13+00:00 · PR #454 (cắt 3.31.0): review lượt 1 BLOCKING (F1 test timeout đỏ giả ở main; F2–F7 chữ GO-NO-GO/CHANGELOG) — đã sửa hết ở 616f512, CI xanh

- Phương án: (1) Thêm một lượt sửa hết phát hiện rồi review lại chỉ delta 6f416ea..616f512 (ADR-0059 §6) · (2) Tách PR sửa test riêng, PR cắt bản chỉ chữ
- Chọn: Thêm một lượt sửa hết phát hiện rồi review lại chỉ delta 6f416ea..616f512 (ADR-0059 §6)
- Lý do (tiêu chí chất lượng cuối): (1) đã sửa hết kèm bằng chứng (0/48 dưới tải, mutant vẫn đỏ); (3) delta nhỏ, tách PR thêm vòng CI mà không giảm rủi ro
- Đường lùi: Đóng #454, tách PR test rồi cắt lại

### D-386 · 2026-11-06T03:58:20+00:00 · PR #454 (cắt 3.31.0): review lượt 2 BLOCKING chỉ vì F-A (CHANGELOG khai dự án đích nhận timeout hook khi cài lại, nhưng gộp hooks không đồng bộ timeout)

- Phương án: (1) Sửa tận gốc trong PR: install.py _sync_timeout (nâng, không hạ) + test, rồi review delta 6b7fedc..head · (2) Chỉ sửa chữ CHANGELOG thành bước tay, ghi sổ install.py làm sau
- Chọn: Sửa tận gốc trong PR: install.py _sync_timeout (nâng, không hạ) + test, rồi review delta 6b7fedc..head
- Lý do (tiêu chí chất lượng cuối): (1) dự án đích nhận đúng hạn chờ hook không cần tay — tránh kẹt hook 600 s như D-382; câu CHANGELOG thành đúng; (3) thay đổi nhỏ theo mẫu _sync_on_failure, có test đỏ trước
- Đường lùi: Bỏ _sync_timeout khỏi _merge_hook_events, CHANGELOG ghi bước tay

### D-387 · 2026-11-07T01:35:11+00:00 · Đưa sửa installer #455…#458 tới dự án đích thế nào

- Phương án: (1) Cắt 3.31.1 ngay (bản vá, chỉ installer), cập nhật các PR nâng 3.31.0 đang mở lên 3.31.1 · (2) Chờ gom vào 3.32.0
- Chọn: Cắt 3.31.1 ngay (bản vá, chỉ installer), cập nhật các PR nâng 3.31.0 đang mở lên 3.31.1
- Lý do (tiêu chí chất lượng cuối): (1) dự án đích đang nâng 3.31.0 gặp đúng các lỗi này (Prettier đỏ ở X-Company, diff settings.json phình ở dhcb); (2) bản vá nhỏ, không đổi ID/khoá, lùi được bằng cài lại 3.31.0; (3) theo semver patch
- Đường lùi: Dự án đích cài lại bằng bản khung 3.31.0

### D-388 · 2026-11-07T02:00:01+00:00 · PR #461 (cắt 3.31.1): review lượt 1 REQUEST CHANGES — 2 🟠 lời khai sai (trạng thái dự án đích; nguyên nhân review_debt) + 3 🟢

- Phương án: (1) Sửa hết trên nhánh (ADR-0059 §6: PR cắt bản không mang nợ) rồi review lại delta · (2) Ghi nợ và cắt bản như hiện tại
- Chọn: Sửa hết trên nhánh (ADR-0059 §6: PR cắt bản không mang nợ) rồi review lại delta
- Lý do (tiêu chí chất lượng cuối): (1) GO-NO-GO là tài liệu người ký — lời khai sai không được ship; review_debt sẽ đỏ cả trên main nếu không dời SHA nhóm 4; (3) sửa nhỏ, chỉ tài liệu/sổ/1 test
- Đường lùi: Revert commit sửa của lượt 2

### D-389 · 2026-11-07T04:00:25+00:00 · AUD-HAR-219: gắn chữ ký GO-NO-GO §5 với ứng viên thế nào để chữ ký ở commit A không duyệt cây đổi mã sau đó?

- Phương án: (1) Dòng 'subject: content <64 hex>' (evidence_fingerprint — vân tay nội dung trừ GO-NO-GO/DECISIONS/PROGRESS) và, khi khai release_artifacts, 'subject: digest <64 hex>'; so đủ 64 hex đúng ô · (2) Dòng subject theo SHA HEAD (40 hex) · (3) Giữ so 12 hex digest bất kỳ đâu, thêm cảnh báo
- Chọn: Dòng 'subject: content <64 hex>' (evidence_fingerprint — vân tay nội dung trừ GO-NO-GO/DECISIONS/PROGRESS) và, khi khai release_artifacts, 'subject: digest <64 hex>'; so đủ 64 hex đúng ô
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: SHA HEAD đổi ngay khi commit chữ ký nên không ký được; vân tay nội dung đã loại file ký nên ổn định qua commit ký và squash, đổi khi mã đổi; so đúng ô đủ 64 hex bỏ khớp ngẫu nhiên. (2) đường lùi: khoá tuỳ chọn cũ giữ nguyên, chỉ thêm dòng. (3) tái dùng evidence_fingerprint có test
- Đường lùi: Revert PR; promotion quay về so 12 hex digest

### D-390 · 2026-11-07T04:00:30+00:00 · AUD-SEC-497: chặn agent tự ghi dòng ký §5 của GO-NO-GO*.md ở đâu?

- Phương án: (1) Guard: Edit/Write/MultiEdit vào GO-NO-GO*.md làm xuất hiện dòng ký mới (tên + ngày) ở §5 → deny; Bash ghi vào GO-NO-GO*.md → deny (sửa bằng Edit để guard so được) · (2) Chỉ dựa review PR · (3) Chặn mọi sửa GO-NO-GO*.md
- Chọn: Guard: Edit/Write/MultiEdit vào GO-NO-GO*.md làm xuất hiện dòng ký mới (tên + ngày) ở §5 → deny; Bash ghi vào GO-NO-GO*.md → deny (sửa bằng Edit để guard so được)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: mẫu ghi chữ ký là của người, agent tự ký được thì promotion approved không còn nghĩa; chặn mọi sửa thì agent không lập được phần máy. (3) đơn giản, test bằng payload giả. Giới hạn còn lại (script ghi file với tên dựng lúc chạy) ghi ở harness-files như AUD-SEC-406
- Đường lùi: Revert PR; guard thôi chặn, lớp sau là review PR

### D-391 · 2026-11-07T04:05:22+00:00 · AUD-TEST-061 lộ ra: SARIF thật của gitleaks 8.30.1 không ghi level, adapter coi là warning nên report có leak ra PASS — xử lý thế nào?

- Phương án: (1) Kết quả của công cụ quét bí mật (tool.driver.name gitleaks) là error bất kể level · (2) Giữ theo SARIF §3.27.10, dựa exit code công cụ · (3) Mọi warning là FAIL
- Chọn: Kết quả của công cụ quét bí mật (tool.driver.name gitleaks) là error bất kể level
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: một leak ra PASS là xanh giả; release-check đọc report, không đọc exit code, nên --exit-code 0 làm cổng xanh. Phương án 3 làm FAIL giả với CodeQL/ruff warning. (3) hẹp, test được bằng fixture thật
- Đường lùi: Revert commit; gitleaks quay về luật level mặc định SARIF

### D-392 · 2026-11-07T04:49:32+00:00 · AUD-SEC-497 (tiếp): agent sửa tiêu đề phiên bản hay dòng subject của GO-NO-GO đã ký → chữ ký người chuyển sang ứng viên mới; guard có chặn?

- Phương án: (1) File trên đĩa đã có dòng ký §5: deny Edit/Write đổi dòng '# ' đầu tiên hoặc dòng 'subject:' (thêm/sửa/xoá) · (2) Giữ cho sửa, review PR là lớp sau
- Chọn: File trên đĩa đã có dòng ký §5: deny Edit/Write đổi dòng '# ' đầu tiên hoặc dòng 'subject:' (thêm/sửa/xoá)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: sau AUD-HAR-219 (D-389) chữ ký gắn ứng viên qua dòng subject — agent đổi được dòng đó là lách được cả hai sửa; agent cần đổi thì xoá dòng ký trước (được phép), người ký lại. (2) đường lùi: xoá dòng ký vẫn mở
- Đường lùi: Revert commit; guard chỉ chặn dòng ký

### D-393 · 2026-11-07T05:11:40+00:00 · AUD-HAR-319: subject.content loại file theo TÊN ở mọi cấp (src/DECISIONS.md, src/x/GO-NO-GO-y.md đổi mã vẫn approved) — sửa thế nào?

- Phương án: (1) Vân tay riêng cho subject: chỉ loại GO-NO-GO*.md ở GO_NO_GO_DIRS, sổ DECISIONS_LOG, PROGRESS.md gốc và .autopilot/; giữ evidence_fingerprint cũ cho gói stage · (2) Thu hẹp _signoff_excluded chung · (3) Chấp nhận, ghi giới hạn ở mẫu §1
- Chọn: Vân tay riêng cho subject: chỉ loại GO-NO-GO*.md ở GO_NO_GO_DIRS, sổ DECISIONS_LOG, PROGRESS.md gốc và .autopilot/; giữ evidence_fingerprint cũ cho gói stage
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: approved phải phủ mọi mã; tập loại trừ hẹp đúng các file ký/sổ máy đọc. (2) đường lùi và không hồi quy: không đổi evidence_fingerprint/_changed_since mà gói stage và AUD-HAR-164 dựa vào. (3) test được bằng repo tạm
- Đường lùi: Revert; subject.content quay về evidence_fingerprint

### D-394 · 2026-11-07T05:35:38+00:00 · Nợ #462/#463: SARIF suppression vắng status, suppression của gitleaks, bản tháng DECISIONS trong vân tay subject — luật nào?

- Phương án: (1) Chặt: chỉ bỏ qua khi mọi suppression ghi rõ status accepted; công cụ quét bí mật không bao giờ bỏ qua (D-391); bản tháng DECISIONS vẫn tính vào vân tay · (2) Lỏng: vắng status = accepted, gitleaks cũng bỏ qua, loại bản tháng
- Chọn: Chặt: chỉ bỏ qua khi mọi suppression ghi rõ status accepted; công cụ quét bí mật không bao giờ bỏ qua (D-391); bản tháng DECISIONS vẫn tính vào vân tay
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: mặc định khi vắng status chưa xác minh được trong SARIF 2.1.0 errata01 §3.35.3 — cách hiểu chặt; lệch về đỏ giả an toàn hơn xanh giả; bí mật bị chặn trong report vẫn là bí mật trong lịch sử. (2) nới sau được khi có nguồn
- Đường lùi: Đổi một biểu thức trong _sarif_suppressed / bỏ nhánh SECRET_SCANNERS

### D-395 · 2026-11-07T11:38:43+00:00 · Cắt bản sau #462…#469 — 3.31.2 hay 3.32.0?

- Phương án: (1) 3.32.0 (minor): đổi việc dự án đích phải làm (dòng subject GO-NO-GO, D-389) và guard chặn ký §5; không phá tương thích ngược dữ liệu · (2) 3.31.2 (patch)
- Chọn: 3.32.0 (minor): đổi việc dự án đích phải làm (dòng subject GO-NO-GO, D-389) và guard chặn ký §5; không phá tương thích ngược dữ liệu
- Lý do (tiêu chí chất lượng cuối): (1) đúng: SemVer — #463 thêm yêu cầu mới với dự án đích (GO-NO-GO cũ ở lại pending_human tới khi ký lại), không phải vá lỗi thuần; (3) theo chuẩn; nợ review đã trả hết (audit check --strict exit 0), release-check GO chờ người
- Đường lùi: Không merge PR cắt bản; hoặc cắt bản vá sau đó

### D-396 · 2026-11-07T12:18:23+00:00 · PR #470 (cắt 3.32.0): review lượt 1 APPROVE với 1 🟢 — câu GO-NO-GO khai sai trạng thái AUD-SEC-538, sót AUD-HAR-321

- Phương án: (1) Sửa một dòng GO-NO-GO trên nhánh theo đề xuất reviewer (ngoài vân tay subject) · (2) Ghi nhận, giữ nguyên
- Chọn: Sửa một dòng GO-NO-GO trên nhánh theo đề xuất reviewer (ngoài vân tay subject)
- Lý do (tiêu chí chất lượng cuối): (1) GO-NO-GO là tài liệu người ký — không ship lời khai sai; sửa không đổi subject.content (GO-NO-GO ngoài vân tay, đã kiểm)
- Đường lùi: Revert commit sửa

### D-397 · 2026-11-08T00:33:49+00:00 · AUD-HAR-325: install.py ghi git_hooks của manifest.json thế nào khi thư mục hook nằm ngoài cây dự án (git worktree, core.hooksPath ngoài)?

- Phương án: (1) Trong cây dự án → tương đối dự án (như cũ); trong git common dir → '.git/' + đường tương đối common dir (vd .git/hooks/pre-commit, đúng với mọi bản sao); ngoài cả hai → 'core.hooksPath/<tên>' (không ghi đường máy) · (2) Chỉ ghi tên hook · (3) Giữ tuyệt đối, sửa tay mỗi lần
- Chọn: Trong cây dự án → tương đối dự án (như cũ); trong git common dir → '.git/' + đường tương đối common dir (vd .git/hooks/pre-commit, đúng với mọi bản sao); ngoài cả hai → 'core.hooksPath/<tên>' (không ghi đường máy)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: manifest.json được commit — không lộ đường máy, giống nhau giữa bản sao chính và worktree; (2) giữ dạng tương đối cũ cho ca thường; (3) git_hooks chỉ để ghi nhận (AUD-HAR-204), không nơi nào đọc lại nên đổi dạng không phá
- Đường lùi: Revert PR; shown_path ghi tuyệt đối như cũ

### D-398 · 2026-11-08T01:54:45+00:00 · Dùng nguồn nào để xác minh artifact sau deploy trong pilot xboss?

- Phương án: (1) Dùng SHA và health do workflow deploy báo. · (2) Staging cô lập tải archive đúng run, kiểm hash và đối chiếu HTTP với bản cài.
- Chọn: Staging cô lập tải archive đúng run, kiểm hash và đối chiếu HTTP với bản cài.
- Lý do (tiêu chí chất lượng cuối): Chủ dự án chọn staging cô lập ngày 2026-11-08. Hash archive và probe HTTP độc lập kiểm được lỗi tráo artifact hoặc route cũ trong khi dùng dữ liệu giả.
- Đường lùi: Gỡ workflow pilot và bỏ biên nhận staging. Luồng production giữ quyền duyệt hiện hành.

### D-399 · 2026-11-08T02:27:59+00:00 · AUD-HAR-327: đóng đề xuất 'Khi chạy thật' thế nào mà không sửa mục cũ của sổ (LOOP-STOP-019)?

- Phương án: (1) Dòng THÊM mới máy đọc: lệnh 'xt.py loop decide-prod --ref D-NNN --choice …' ghi vào sổ hiện hành một mục có dòng 'Khi chạy thật đã quyết (D-NNN): …'; release-check trừ đề xuất có D-NNN đã có dòng quyết; nhãn cũ giữ nguyên · (2) Đổi nhãn dòng cũ (#477) · (3) Ghi quyết định ở GO-NO-GO §5, máy đọc từ đó
- Chọn: Dòng THÊM mới máy đọc: lệnh 'xt.py loop decide-prod --ref D-NNN --choice …' ghi vào sổ hiện hành một mục có dòng 'Khi chạy thật đã quyết (D-NNN): …'; release-check trừ đề xuất có D-NNN đã có dòng quyết; nhãn cũ giữ nguyên
- Lý do (tiêu chí chất lượng cuối): (1) đúng luật sổ chỉ thêm, dấu vết đầy đủ; máy đếm theo ID nên không lệch bản tháng; (2) đường lùi: xoá mục thêm; (3) một lệnh, test được; phương án 3 trộn hai việc (ký bản và quyết dịch vụ) và dời theo từng bản
- Đường lùi: Revert PR; quay về nhãn đổi tay

### D-400 · 2026-11-08T02:56:02+00:00 · Chủ dự án quyết đề xuất "Khi chạy thật" của D-126: Khi cần nhiều người hoặc dùng trên điện thoại: web app lưu trữ (phương án 3) dùng lại API JSON của SPEC-app, cần chủ repo chọn hosting và đăng nhập

- Phương án: (1) Chuyển theo đề xuất của D-126 · (2) Giữ tự host
- Chọn: giữ tự host xt.py app (cục bộ, không hosting/tài khoản), chưa chuyển sang web app lưu trữ; xét lại khi thật sự cần nhiều người hay dùng trên điện thoại — chủ repo quyết 2026-11-08
- Lý do (tiêu chí chất lượng cuối): chủ dự án quyết ở G7 (GO-NO-GO #18) — điểm dừng về hành động, không phải phiên tự duyệt
- Đường lùi: đổi ý → `loop decide` mới nhắc mục này và D-126 (kèm `--prod` nếu chuyển dịch vụ)
- Khi chạy thật đã quyết (D-126): giữ tự host xt.py app (cục bộ, không hosting/tài khoản), chưa chuyển sang web app lưu trữ; xét lại khi thật sự cần nhiều người hay dùng trên điện thoại — chủ repo quyết 2026-11-08

### D-401 · 2026-11-08T09:40:44+00:00 · Chủ repo 2026-11-08: 'cho agent ký GO-NO-GO' — agent ký §5 thế nào cho đúng và an toàn, áp ở đâu?

- Phương án: (1) Khoá release_signoff: agent theo mẫu ADR-0069 (cây + nhánh chính, HARD_GATED); lệnh xt.py release-sign chỉ ký khi release-check không FAIL BLOCKER, việc người còn lại chỉ là chữ ký, subject khớp; ô tên ghi agent; guard chỉ cho một lệnh đơn chữ rõ; repo khung bật, mẫu dự án đích để trống (opt-in) · (2) Bỏ luật GO_SIGN, agent ghi dòng ký bằng Edit như người · (3) Cùng khoá nhưng mẫu dự án đích bật sẵn agent như stage_approval
- Chọn: Khoá release_signoff: agent theo mẫu ADR-0069 (cây + nhánh chính, HARD_GATED); lệnh xt.py release-sign chỉ ký khi release-check không FAIL BLOCKER, việc người còn lại chỉ là chữ ký, subject khớp; ô tên ghi agent; guard chỉ cho một lệnh đơn chữ rõ; repo khung bật, mẫu dự án đích để trống (opt-in)
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng/an toàn, cách hiểu chặt): chữ ký agent chỉ có khi máy đã đạt mọi hàng BLOCKER và ghi rõ là agent (không mạo danh người, P1); quyền đến từ cấu hình đã commit ở nhánh chính nên phiên không tự cấp; tiêu chí 2: đường lùi một dòng. Dự án đích có thể có người dùng thật/DPIA nên chỉ bật khi chủ dự án chọn (phương án 3 chặt kém hơn).
- Đường lùi: Đặt release_signoff: human hoặc xoá khoá ở xt.yaml (PR người merge); chữ ký agent cũ hết hạn sau release_approval_days

### D-402 · 2026-11-08T10:03:55+00:00 · Phản biện ADR-0074: PR mồi vừa thêm release_signoff vào HARD_GATED_KEYS vừa bật khoá — steward chạy xt.py của main (chưa biết khoá) có thể tự merge; điều kiện ký chưa xét loop defer và quy mô M/L; in-process và --blueprint/--status làm giả release-check; đổi nhánh mặc định dời ruleset khỏi main. Làm gì?

- Phương án: (1) Tách: PR này chỉ thêm mã + khoá dạng chú thích, PR sau bật khoá (người merge); release-sign đòi scale S và không còn loop defer; bỏ --blueprint/--status/--unchecked-must; guard chặn in-process sign/release, đổi nhánh mặc định, MCP ghi thẳng main · (2) Giữ một PR bật luôn khoá, ghi giới hạn vào ADR
- Chọn: Tách: PR này chỉ thêm mã + khoá dạng chú thích, PR sau bật khoá (người merge); release-sign đòi scale S và không còn loop defer; bỏ --blueprint/--status/--unchecked-must; guard chặn in-process sign/release, đổi nhánh mặc định, MCP ghi thẳng main
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1: khoá nới chỉ có hiệu lực khi người merge một PR mà máy đã biết là khoá chỉ người đổi; điều kiện ký chặt theo cách hiểu an toàn; đóng ba đường làm giả mà phản biện tìm ra. Tiêu chí 2: mỗi phần đảo ngược được bằng revert.
- Đường lùi: Revert từng thay đổi guard/xt.py; khoá vẫn tắt nên không có hiệu lực tới khi PR bật được merge

### D-403 · 2026-11-08T10:39:31+00:00 · Cắt bản sau #472…#479 (decide-prod, AUD-HAR-325/327…331) — 3.33.0 hay 3.32.1, cắt ngay hay chờ PR đang mở (#474, #480)?

- Phương án: (1) 3.33.0 (minor) cắt ngay từ main a09f7a7: thêm lệnh loop decide-prod và mẫu GO-NO-GO #18 trỏ lệnh này (đổi việc dự án đích); AUD-HAR-329 làm GO-NO-GO đã ký của dự án đích về chờ người — vá sớm; PR đang mở vào bản kế · (2) 3.32.1 (patch) cắt ngay · (3) Chờ #480/#474 merge rồi cắt chung
- Chọn: 3.33.0 (minor) cắt ngay từ main a09f7a7: thêm lệnh loop decide-prod và mẫu GO-NO-GO #18 trỏ lệnh này (đổi việc dự án đích); AUD-HAR-329 làm GO-NO-GO đã ký của dự án đích về chờ người — vá sớm; PR đang mở vào bản kế
- Lý do (tiêu chí chất lượng cuối): (1) đúng: SemVer — #478 thêm lệnh mới và đổi mẫu dự án đích, không phải vá thuần; AUD-HAR-329 đang làm chữ ký §5 của dự án đích về pending_human khi ghi quyết định vào bản tháng — giữ lại là để lỗi chạy tiếp; release-check trên main a09f7a7 ra GO (sau unshallow); (2) PR đang mở chưa review/CI đỏ (#480 gitleaks), chờ chúng là treo bản vá vô hạn; AGENTS §7 cắt bản sớm khi đổi việc dự án đích
- Đường lùi: Không merge PR cắt bản; hoặc cắt bản vá sau đó

### D-404 · 2026-11-09T01:53:24+00:00 · PR #480 (release-sign, ADR-0074): kiểm lại bản sửa ac81683 còn 2 🔴 (NO-GO người trên nhánh PR bị xoá rồi ký; dự án thư mục con quét rỗng) và 🟠 (ô Không GO/Hold, đổi VERSION né lọc, dòng NO-GO thiếu ngày, xoá đã lên main). Sửa thế nào?

- Phương án: (1) Quét LỊCH SỬ: release_sign từ chối khi bất kỳ blob GO-NO-GO*.md (mọi thư mục, mọi độ sâu, mọi phiên bản) từng xuất hiện trong lịch sử của mọi ref cục bộ và remote (git log --all) có dòng quyết định của người (tên khác agent) mà ô quyết định không phải GO — kể cả thiếu ngày/ô ?; lời từ chối chỉ hết hiệu lực khi một commit sau nó thêm dòng GO của người, hoặc quá release_approval_days tính từ ngày commit; không đọc được lịch sử → từ chối · (2) Vá từng lỗ trên cách quét hiện có (thêm ref nhánh PR, sửa đường thư mục con, coi ô ? là từ chối, bỏ lọc VERSION) · (3) Bỏ hẳn release-sign khỏi PR này, chỉ giữ nghiên cứu + ADR ở trạng thái Đề xuất
- Chọn: Quét LỊCH SỬ: release_sign từ chối khi bất kỳ blob GO-NO-GO*.md (mọi thư mục, mọi độ sâu, mọi phiên bản) từng xuất hiện trong lịch sử của mọi ref cục bộ và remote (git log --all) có dòng quyết định của người (tên khác agent) mà ô quyết định không phải GO — kể cả thiếu ngày/ô ?; lời từ chối chỉ hết hiệu lực khi một commit sau nó thêm dòng GO của người, hoặc quá release_approval_days tính từ ngày commit; không đọc được lịch sử → từ chối
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: lịch sử git là nơi lời từ chối của người không xoá được bằng commit mới — đóng cùng lúc nhánh PR, xoá đã lên main, đổi tên/đổi VERSION, thư mục con (pathspec theo tên ở mọi độ sâu), dòng thiếu ngày/ô ?; phương án 2 vẫn là danh sách chặn từng lỗ (đã vỡ 2 lần); (2) giữ đường lùi: khoá release_signoff vẫn tắt mặc định, bỏ dòng khoá là về người ký; (3) một luật, test được bằng fixture sẵn có; phương án 3 bỏ yêu cầu của chủ repo (D-401) khi có cách làm đúng. Còn lại có từ trước, ghi nợ: neo tin cậy ref theo dõi cũ (agent không fetch) — cùng lớp release_agent_signoff/_main_key_is
- Đường lùi: Revert commit sửa; hoặc bỏ release-sign (phương án 3)

### D-405 · 2026-11-09T02:15:25+00:00 · D-404 (quét lịch sử lời từ chối GO-NO-GO): hạn hiệu lực theo release_approval_days đọc từ xt.yaml cây làm việc — agent đặt release_approval_days: 1 là mọi NO-GO cũ hết hiệu lực. Giữ hạn thế nào?

- Phương án: (1) Bỏ hết hạn theo tuổi: lời từ chối của người chỉ gỡ bằng một dòng GO của người ở commit sau (thay một phần D-404) · (2) Đưa release_approval_days vào HARD_GATED_KEYS (ảnh hưởng cả promotion) · (3) Hạn = max(cấu hình, 30 ngày) · (4) Đọc khoá cả ở nhánh chính như _main_key_is
- Chọn: Bỏ hết hạn theo tuổi: lời từ chối của người chỉ gỡ bằng một dòng GO của người ở commit sau (thay một phần D-404)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: không còn tham số agent sửa được trong điều kiện ký; người đã từ chối thì người gỡ — đúng ý ADR-0074 'Giữ: lời từ chối NO-GO'; phương án 3 vẫn hết hạn tự động, 2/4 thêm bề mặt cấu hình; (3) bỏ một nhánh mã và một nguồn cấu hình, test được; (4) dự án có NO-GO cũ mà người chưa ký GO lần nào sau đó thì agent không ký được — người ký một lần là gỡ
- Đường lùi: Khôi phục nhánh hết hạn theo release_approval_days (D-404 nguyên bản)

### D-406 · 2026-11-09T06:03:25+00:00 · PR #480 vòng kiểm 3: quét lịch sử git CỤC BỘ (D-404) lách được bằng lệnh guard cho qua — merge -s ours (giản lược lịch sử), fetch --depth=1 (shallow), branch -rd / filter-branch / push --delete (xoá ref), fetch repo ngoài (GO người lạ gỡ mọi NO-GO); config log.showRoot; gỡ lời từ chối toàn cục; chặn oan GO viết tự do. Neo tin cậy ở đâu?

- Phương án: (1) Neo ở REMOTE: release_sign tự clone --mirror mới của remote origin (gồm refs/pull/*/head GitHub giữ vĩnh viễn) vào thư mục tạm, cấu hình git cô lập (GIT_CONFIG_GLOBAL/NOSYSTEM, -c log.showRoot=true), quét git log --all --full-history -p ở đó; lời từ chối = hợp của bản mirror và lịch sử cục bộ; dòng GO gỡ lời từ chối CHỈ tính từ bản mirror và chỉ gỡ lời từ chối cùng phiên bản (vX.Y.Z trong tên tệp/tiêu đề) hoặc phiên bản lớn hơn; không clone được (mạng, không có origin) → từ chối; nhận ô GO viết tự do (bỏ **, sau GO là dấu câu/chữ) · (2) Vá tiếp trên lịch sử cục bộ: chặn branch -rd/fetch --depth/merge -s ours ở guard, --full-history, lọc ref ngoài · (3) Rút release-sign khỏi PR #480, giữ nghiên cứu + ADR-0074 ở trạng thái Đề xuất, làm lại ở PR riêng
- Chọn: Neo ở REMOTE: release_sign tự clone --mirror mới của remote origin (gồm refs/pull/*/head GitHub giữ vĩnh viễn) vào thư mục tạm, cấu hình git cô lập (GIT_CONFIG_GLOBAL/NOSYSTEM, -c log.showRoot=true), quét git log --all --full-history -p ở đó; lời từ chối = hợp của bản mirror và lịch sử cục bộ; dòng GO gỡ lời từ chối CHỈ tính từ bản mirror và chỉ gỡ lời từ chối cùng phiên bản (vX.Y.Z trong tên tệp/tiêu đề) hoặc phiên bản lớn hơn; không clone được (mạng, không có origin) → từ chối; nhận ô GO viết tự do (bỏ **, sau GO là dấu câu/chữ)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: agent không viết lại được lịch sử remote (guard chặn force-push, ruleset main) và không xoá được refs/pull/* — đóng cả lớp xoá ref/shallow/rewrite/repo ngoài một lần, thay vì danh sách chặn guard (đã vỡ 3 vòng); GO gỡ chỉ từ remote nên fetch repo ngoài không gỡ được; fail-closed khi offline; (2) đường lùi: khoá release_signoff vẫn tắt mặc định; (3) một nguồn tin cậy, test bằng remote bare cục bộ; (4) chi phí: clone mirror mỗi lần ký — chấp nhận, ký hiếm. Phương án 3 bỏ yêu cầu D-401 khi đã có cách làm đúng. Giới hạn còn lại đã khai: GO_SIGN lọt tên dựng lúc chạy (dòng GO giả tên người) — ranh giới là sandbox
- Đường lùi: Revert commit; hoặc phương án 3

### D-407 · 2026-11-09T07:58:16+00:00 · AUD-SEC-551 (nợ #480): guard cho git push --delete nhánh remote khác main và filter-branch -- --all; NO-GO của người trên nhánh chưa có PR bị xoá thì release-sign ký được. Sửa thế nào?

- Phương án: (1) Guard xếp vào nhóm không đảo ngược (deny): xoá nhánh/tag remote khác nhánh hiện tại của phiên — git push <remote> --delete|-d <ref>, git push <remote> :<ref>, git push --prune, gh api -X DELETE …/git/refs/…; và git filter-branch / filter-repo có --all hoặc --branches/--tags; xoá nhánh của chính phiên (HEAD hiện tại) vẫn cho · (2) Chỉ ghi luật: NO-GO của người phải đi qua PR (refs/pull/*) mới bền; không đổi guard · (3) release-sign từ chối khi reflog/ref theo dõi cục bộ có nhánh remote đã mất
- Chọn: Guard xếp vào nhóm không đảo ngược (deny): xoá nhánh/tag remote khác nhánh hiện tại của phiên — git push <remote> --delete|-d <ref>, git push <remote> :<ref>, git push --prune, gh api -X DELETE …/git/refs/…; và git filter-branch / filter-repo có --all hoặc --branches/--tags; xoá nhánh của chính phiên (HEAD hiện tại) vẫn cho
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: xoá nhánh của người khác và viết lại mọi ref là hành động khó đảo ngược — đúng nhóm máy chặn của ADR-0018, và đóng đường xoá NO-GO khỏi neo D-406; phương án 2 để lỗ mở, 3 không đáng tin (reflog/ref cục bộ agent sửa được); (2) đường lùi: người tự chạy lệnh ngoài phiên; xoá nhánh của chính phiên vẫn được; (3) luật guard test được bằng payload giả + autonomy-bench (đo chặn oan trên corpus)
- Đường lùi: Gỡ luật mới khỏi guard (revert PR)

### D-408 · 2026-11-09T13:20:05+00:00 · AUD-SEC-571 (🔴): cờ ăn giá trị đứng trước lệnh con gh (cobra nhấc lên) lách các luật gh khác (api xoá repo, api xoá ref, api gộp PR, repo edit visibility). Sửa thế nào?

- Phương án: (1) Chuẩn hoá một lần ở đầu _gh_rule: tách cờ ăn giá trị trước lệnh con theo cobra stripFlags rồi dời đường lệnh con lên đầu, mọi luật gh đọc dạng đã chuẩn hoá; giữ cách đọc cũ làm đường chặt (deny nếu một trong hai cách đọc deny) · (2) Vá từng luật (api, các cặp trong GH_ASK)
- Chọn: Chuẩn hoá một lần ở đầu _gh_rule: tách cờ ăn giá trị trước lệnh con theo cobra stripFlags rồi dời đường lệnh con lên đầu, mọi luật gh đọc dạng đã chuẩn hoá; giữ cách đọc cũ làm đường chặt (deny nếu một trong hai cách đọc deny)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: đóng cả lớp một lần cho mọi luật gh hiện có và sau này — vá từng luật đã để lọt ở AUD-SEC-570 rồi 571; đọc cả hai cách (như push AUD-SEC-102) giữ chiều chặt; (3) một chỗ, test được bằng corpus; (2) đường lùi: revert
- Đường lùi: Revert PR sửa AUD-SEC-571

### D-409 · 2026-11-09T16:03:32+00:00 · AUD-SEC-575/577/578/579 + AUD-DOC-281: ngoài _gh_rule, các nơi khác trong guard đọc lệnh gh nguyên văn (_gh_kind cho alias/extension/lệnh lạ, luật dấu review, luật ghi công AI/tiêu đề PR, luật gửi bí mật) nên cờ đứng trước lệnh con lách được. Sửa thế nào?

- Phương án: (1) Một điểm vào duy nhất: mọi luật đọc lệnh gh nhận dạng chuẩn hoá cobra (đường lệnh con theo cobra stripFlags, KHÔNG phụ thuộc bảng nhóm khi xác định token đầu — để alias/extension/lệnh lạ cũng được nhận đúng) và dạng nguyên văn; quyết định chặt hơn thắng; thay D-408 ở phạm vi (D-408 chỉ áp trong _gh_rule) · (2) Vá từng luật còn lại
- Chọn: Một điểm vào duy nhất: mọi luật đọc lệnh gh nhận dạng chuẩn hoá cobra (đường lệnh con theo cobra stripFlags, KHÔNG phụ thuộc bảng nhóm khi xác định token đầu — để alias/extension/lệnh lạ cũng được nhận đúng) và dạng nguyên văn; quyết định chặt hơn thắng; thay D-408 ở phạm vi (D-408 chỉ áp trong _gh_rule)
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: đã vá từng luật hai lần (570, 571) và vẫn sót ba lớp — một điểm vào đóng cả lớp kể cả luật thêm sau; đọc hai cách giữ chiều chặt; (3) một hàm, test bằng corpus đối chiếu dạng cờ-trước-lệnh-con với dạng chuẩn cho MỌI ca gh đang có
- Đường lùi: Revert PR sửa

### D-410 · 2026-11-10T06:37:59+00:00 · Review #491: phần gỡ chặn oan REVIEW_FORGE (AUD-HAR-364: GH_POST_ARGV_RE, _gh_wrapped điều kiện dương) nới hai đường giả dấu review mà main chặn (lệnh con dính mở rộng rỗng gh pr comment$Z; lệnh trong tham số sh -c và giá trị TÊN=… như GIT_EDITOR). Xử lý thế nào?

- Phương án: (1) Rút phần AUD-HAR-364 khỏi #491, khôi phục hành vi main cho lọc dấu review, thêm test ghim mọi dạng giả dấu reviewer tìm ra (deny REVIEW_FORGE); AUD-HAR-364 về mở, làm lại ở PR riêng với thiết kế chặt · (2) Vá ngay trong #491 (đuôi regex nhận $/backtick, quay về phép thử chữ ghép khi có token động, đọc giá trị TÊN=… như chữ shell)
- Chọn: Rút phần AUD-HAR-364 khỏi #491, khôi phục hành vi main cho lọc dấu review, thêm test ghim mọi dạng giả dấu reviewer tìm ra (deny REVIEW_FORGE); AUD-HAR-364 về mở, làm lại ở PR riêng với thiết kế chặt
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: REVIEW_FORGE là luật 🔴; gỡ một chặn oan 🟢 không đáng đổi bằng hai đường giả dấu — rút về main là chắc chắn không nới; vá tại chỗ là thiết kế mới chưa được review; (2) đường lùi: PR riêng cho AUD-HAR-364; (3) test ghim giữ chiều chặt cho lần sau
- Đường lùi: Khôi phục phần AUD-HAR-364 ở PR riêng sau review

### D-411 · 2026-11-10T07:46:13+00:00 · AUD-SEC-587 (tên lệnh/cờ gh có mở rộng): ở XT_GUARD_POLICY=strict trả ask/BUDGET hay raise ScanTooComplex (chặn ở mọi chính sách như lớp A ADR-0065)?

- Phương án: (1) ask/BUDGET: mặc định chặn, strict hỏi người; lệnh có dấu review giữ mã REVIEW_FORGE · (2) ScanTooComplex: chặn ở mọi chính sách; ca REVIEW_FORGE đổi thành BUDGET
- Chọn: ask/BUDGET: mặc định chặn, strict hỏi người; lệnh có dấu review giữ mã REVIEW_FORGE
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: không có đường cho qua — mặc định chặn, strict là chế độ người duyệt từng lệnh nên hỏi là đúng ngữ nghĩa strict; (3) giữ mã REVIEW_FORGE chính xác hơn cho lệnh giả dấu, test ghim D-410 không phải đổi
- Đường lùi: Đổi _gh_dyn_name sang raise ScanTooComplex

### D-412 · 2026-11-10T09:22:40+00:00 · Câu hỏi mở của executor #492 (mở rộng trong nháy kép đứng riêng ở vị trí cờ; mở rộng không nháy dính sau chữ; lệnh đăng chữ với biến đứng riêng): sửa ngay trong #492 hay ghi nợ?

- Phương án: (1) Ghi nợ 🟠 riêng (AUD-SEC-591…593), làm ở lát sau với thiết kế chung (xét phương án miễn đối số vị trí đầu) · (2) Mở rộng #492 chặn mọi token chỉ gồm mở rộng ở lệnh có luật cờ
- Chọn: Ghi nợ 🟠 riêng (AUD-SEC-591…593), làm ở lát sau với thiết kế chung (xét phương án miễn đối số vị trí đầu)
- Lý do (tiêu chí chất lượng cuối): (1) an toàn: #492 không nới gì, chỉ chặt thêm; các dạng còn hở đã hở trên main và có dòng sổ; (3) phương án chặn rộng chặn oan lệnh đóng/merge PR có số PR trong biến — cần đo trên lệnh thật trước khi chọn; lát nhỏ (P8)
- Đường lùi: Gộp vào lát sau

### D-413 · 2026-11-10T11:52:01+00:00 · release-sign (AUD-HAR-340, #493): không worktree nào có .autopilot/state.json thì sao?

- Phương án: (1) Từ chối ký (fail-closed); cần loop init trước — đường /complete đã có bước này · (2) Coi sổ vắng là không có việc chờ
- Chọn: Từ chối ký (fail-closed); cần loop init trước — đường /complete đã có bước này
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: .autopilot/ không commit nên clone riêng không biết sổ dự án chính — coi vắng là sạch mở lại đúng lỗ AUD-HAR-340; (2) đường lùi: loop init tạo sổ rỗng; khoá release_signoff hiện chưa bật nên không chặn ai
- Đường lùi: Cho sổ vắng ở mọi worktree là không có việc chờ

### D-414 · 2026-11-10T15:03:52+00:00 · Workflow thiết kế AUD-SEC-591/592/593 phát hiện lỗi gốc: từ chỉ gồm toán tử shell trong nháy (';' hay dấu ống trong nháy đơn) làm tokenize/split_commands cắt lệnh ở MỌI luật (git push có --force sau ';' trong nháy được cho qua — đã tái hiện). Thứ tự làm và 4 điểm spec để phiên chính quyết?

- Phương án: (1) Sửa gốc tokenizer trước ở PR riêng (🔴), rồi PR cài spec 591/592/593 không cần vá tạm R0; nhận cả 4 khuyến nghị của spec: bỏ miễn trừ thân không nháy, pr close chế độ tail, bảng 12 hàng lệnh đăng chữ · (2) Cài spec kèm vá tạm R0 trong lớp gh trước, mở dòng 🔴 cho gốc làm sau
- Chọn: Sửa gốc tokenizer trước ở PR riêng (🔴), rồi PR cài spec 591/592/593 không cần vá tạm R0; nhận cả 4 khuyến nghị của spec: bỏ miễn trừ thân không nháy, pr close chế độ tail, bảng 12 hàng lệnh đăng chữ
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: lỗi gốc lách cả luật force-push và no-verify, nặng hơn ba nợ 🟠 — sửa gốc đóng mọi luật, vá tạm chỉ đóng gh; (3) đơn giản hơn: không thêm R0 rồi gỡ; các khuyến nghị spec đều là cách hiểu chặt hơn và đã đo 0 chặn oan trên lệnh thật
- Đường lùi: Tách lại: R0 trong lớp gh

### D-415 · 2026-11-11T03:22:00+00:00 · Review #495 BLOCKING: 7 hồi quy 🔴 đều đến từ phần mở rộng (GlueWord, _SubstTrack/PROCSUB_WORD, đường lùi flat của tokenize), còn lõi LitWord được xác nhận đúng và không chặn oan. Sửa thế nào?

- Phương án: (1) Thu hẹp #495 về lõi: giữ LitWord + bỏ chuyển hướng ở chữ đọc lại (eval, echo nối ống sang sh) + watch; gỡ GlueWord, _SubstTrack/PROCSUB_WORD và đường lùi flat, trả hành vi của main cho thay tiến trình/thay lệnh; các dạng thay tiến trình/thay lệnh che phần sau (main cũng hở) ghi 🔴 mở riêng, làm ở PR sau theo hướng chặn khi không đọc chắc · (2) Vá từng hồi quy trong #495, giữ nguyên thiết kế mở rộng
- Chọn: Thu hẹp #495 về lõi: giữ LitWord + bỏ chuyển hướng ở chữ đọc lại (eval, echo nối ống sang sh) + watch; gỡ GlueWord, _SubstTrack/PROCSUB_WORD và đường lùi flat, trả hành vi của main cho thay tiến trình/thay lệnh; các dạng thay tiến trình/thay lệnh che phần sau (main cũng hở) ghi 🔴 mở riêng, làm ở PR sau theo hướng chặn khi không đọc chắc
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: phần mở rộng đã hai lượt liên tiếp sinh hồi quy — mỗi lần vá thêm một cách đọc là thêm chỗ lệch với bash; gỡ về main chắc chắn không yếu hơn main ở lớp đó; lõi LitWord đóng đúng lỗ đã tái hiện; (2) đường lùi: PR riêng cho lớp thay tiến trình; (3) nhỏ, review được (P8) — diff hiện 647 dòng
- Đường lùi: Khôi phục phần mở rộng ở PR riêng

### D-416 · 2026-11-11T08:34:16+00:00 · Duyệt PLAN-harden-2026-11-11 (audit delta 454d146..7ca87a6: 3 🔴 mới, 5 🟠 mới, 4 🔴 guard có từ trước, tối ưu có số)

- Phương án: (1) Sửa mọi 🔴 (mới + có từ trước) và 🟠 mới theo lát ≤150 dòng, tối ưu rủi ro thấp có số; 🟠 guard có từ trước để PLAN kế · (2) Chỉ sửa 🔴 mới rồi cắt bản; phần còn lại ghi nợ · (3) Gom mọi 🔴/🟠 mở (kể cả 16 🟠 cũ) và cache bytecode guard vào một đợt
- Chọn: Sửa mọi 🔴 (mới + có từ trước) và 🟠 mới theo lát ≤150 dòng, tối ưu rủi ro thấp có số; 🟠 guard có từ trước để PLAN kế
- Lý do (tiêu chí chất lượng cuối): (1) đúng và an toàn: 7 🔴 mở đều là đường lách hàng rào hoặc ghi ngoài dự án — sửa hết trước khi cắt 3.34.0; (2) giữ đường lùi: mỗi lát một PR nhỏ, test đỏ trước; (3) bền: 609/606 theo bài học D-415 (không đọc chắc → BUDGET); cache bytecode ngược AUD-SEC-074 nên cần ADR riêng; (5) phương án 3 quá rộng cho một đợt
- Đường lùi: Revert từng PR lát; PLAN kế nhận phần còn lại

### D-417 · 2026-11-11T14:21:06+00:00 · AUD-SEC-615: guard GO_SIGN mô hình tool Edit thế nào khi ba lượt review liên tiếp đều tìm ra chỗ mô hình lệch tool thật (CR trần, new_string rỗng nuốt xuống dòng, khớp dự phòng nháy cong và escape unicode, old phải duy nhất)?

- Phương án: (1) Thêm tiếp từng mô hình Edit theo mã tool hiện hành · (2) Chặt: với file GO-NO-GO, Edit/MultiEdit chỉ cho qua khi không mang nội dung dạng dòng ký hay neo; mọi thay đổi chạm §5, tiêu đề, subject đi bằng Write cả file — Write là nội dung y nguyên nên guard đọc đúng như release-check; CR không kèm LF và BOM lệch đĩa thì chặn · (3) Giữ bản vá lượt 3, ghi nợ các ca còn lọt
- Chọn: Chặt: với file GO-NO-GO, Edit/MultiEdit chỉ cho qua khi không mang nội dung dạng dòng ký hay neo; mọi thay đổi chạm §5, tiêu đề, subject đi bằng Write cả file — Write là nội dung y nguyên nên guard đọc đúng như release-check; CR không kèm LF và BOM lệch đĩa thì chặn
- Lý do (tiêu chí chất lượng cuối): Tiêu chí 1 (đúng và an toàn, cách hiểu chặt hơn) và 3 (đơn giản, test được): mô hình theo mã tool bị minify sẽ lệch mỗi lần tool đổi bản — đúng bài học D-415 (ca không đọc chắc thì chặn, không thêm cách đọc mới). Write cả file không cần mô hình. Giá phải trả: agent sửa GO-NO-GO bằng Write thay Edit (tiêu chí 4, thấp hơn).
- Đường lùi: Bỏ luật chặn Edit trên GO-NO-GO và quay lại mô hình hai cách áp của lượt 3 (patch lượt 3 lưu ở scratch slices/sec615.patch trước khi sửa)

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
