# Truy xuất mã theo task cho xTemplates

Khảo sát ngày 2026-12-11 trên [xTemplates tại 3897631](https://github.com/www-donghanhcungban-org/X-Templates/tree/3897631f2585a994e379d49a81fb9e8a86d55a25). Đề xuất thử một đường truy xuất cục bộ bên cạnh Explore. Giá trị cần chứng minh là agent tìm đủ thân hàm để xử lý task với ít lượt đọc và chi phí hoàn thành thấp hơn. [PLAN và các mốc nghiệm thu](../docs/autopilot/PLAN-context-retrieval-2026-12-11.md)

## Điểm xuất phát

| Khả năng | Bằng chứng ở revision khảo sát | Việc thuộc XCE |
| --- | --- | --- |
| Explore và phân tuyến | [Explore](../.claude/agents/explore.md) có Read, Glob, Grep, trả vị trí trong ≤ 25 dòng. [Điều phối](../framework/11-autonomous-loop/orchestration-and-subagents.md) chọn vai. | Phiên điều phối có thể đưa pack vào handoff. Khi thiếu bằng chứng, Explore tra tiếp với quyền hiện có. |
| Pack theo task | [context_pack và cmd_context](https://github.com/www-donghanhcungban-org/X-Templates/blob/3897631f2585a994e379d49a81fb9e8a86d55a25/scripts/xt.py#L9563-L9604) xuất task, yêu cầu, spec, Gate, phạm vi, đếm byte. Handoff cũng gọi context_pack. | Trường retrieval có phiên bản, chỉ xuất khi bật. Tách phạm vi được sửa khỏi kết quả đọc tham khảo. |
| Symbol và quan hệ | [symbols_for](../scripts/xt_guard_profile.py) phân tích lại từng tệp Python đã khai, lấy định nghĩa cấp tệp. Closure trong profiler phục vụ phân tích cục bộ. | Định danh method theo lớp, trích khoảng nguồn, tìm caller/test với độ tin cậy ghi rõ. |
| BM25, co-change, index tăng dần, ba mức đóng gói | Ở đường gọi context đã kiểm chưa có bốn chức năng này. T-5403 đã quy hoạch đồ thị import cho kiểm kiến trúc. | Làm tìm kiếm cục bộ trước. Tận dụng cạnh import tương thích từ T-5403 khi có, thử tín hiệu Git riêng. |
| Compaction, PLAN, SPEC, Gate | [UACM](../docs/specs/SPEC-uacm.md) quan sát nén và cache. PLAN cấp Gate cho task. | Đo fallback, lượt đọc bổ sung và nén. Review luôn nhận diff đầy đủ và Gate do PLAN cấp. |
| Đo chi phí | [COST-BASELINE](../docs/ops/COST-BASELINE.md) ghi 9,18 USD ước tính/task trên 524 task trong cửa sổ tổng. [COST-BENCH](../docs/ops/COST-BENCH.md) ghi 0 lượt A/B, đường chạy thật hoãn theo D-802. | Tái dùng sổ, manifest, lớp cache, công thức chi phí và verdict hiện có. |

### Đo trực tiếp hành vi hiện tại

Trên checkout của SHA khảo sát, chạy lệnh sau cho từng task và đếm byte UTF-8 của stdout kể cả newline. Ba task minh họa kích thước danh mục ở ba loại việc. Chúng chưa đại diện cho toàn bộ repo.

~~~sh
python3 scripts/xt.py context --plan docs/autopilot/PLAN-cost-efficiency-2026-12-11.md --task T-5502 --symbols --json
~~~

| Task | Đường dẫn khai | Byte tệp theo pack | Tệp có khóa symbols | Số định nghĩa | Byte stdout |
| --- | ---: | ---: | ---: | ---: | ---: |
| T-5502 nhập usage | 13 | 1.421.627 | 8 | 347 | 25.925 |
| T-5505 handoff và đọc lặp | 6 | 767.635 | 1 | 15 | 2.853 |
| T-5510 benchmark có cặp | 5 | 796.042 | 2 | 73 | 7.159 |

Ví dụ, một task thay đổi cách bỏ qua tệp trong `context --symbols` cần tìm chỗ gắn kết quả ở `cmd_context`, thân hàm `symbols_for` và test kiểm giao diện. Danh sách tên giúp định vị, còn thân hàm cho biết nhánh điều kiện nào cần sửa. Chấm hai mức riêng. Byte tệp khai trong PLAN chỉ mô tả phạm vi. Usage và lần đọc thực tế cần lấy từ lần chạy agent.

## cx thực sự đo gì?

Đã đối chiếu README, giấy phép và bộ đo ở commit `16caf4d1`. Tác giả ghép kết quả từ khóa, graph và lịch sử Git, dùng model chọn mức chi tiết rồi đọc nguồn từ đĩa. Năm suite có tổng 28 task. Baseline mô phỏng một lượt grep rồi đọc toàn bộ năm tệp. Latency công bố dùng index ấm. Đây là số tác giả báo cáo. [README và bảng số liệu](https://github.com/undevable/context-explorer/blob/16caf4d19e37728f209d02f1f334c1798ba96c4e/README.md) · [Bộ đo](https://github.com/undevable/context-explorer/blob/16caf4d19e37728f209d02f1f334c1798ba96c4e/bench/run_bench.py)

Ở FastAPI, mức giảm 97,6% so với grep+read đi cùng recall thân symbol 57,1%. Ở Hono, mức giảm 95,7% so với grep+read còn 9,6% khi baseline biết trước đúng tệp. Hai kết quả này giải thích vì sao xTemplates cần đếm lần phải đọc tiếp và đối chứng với Explore hiện có. Tính chính xác của đoạn trích chỉ được khẳng định khi bytes, dòng và revision khớp nguồn. Việc chọn trúng đoạn vẫn cần đo.

Upstream ghi PolyForm Noncommercial 1.0.0. XCE chọn triển khai độc lập bằng mã, tài liệu và fixture do xTemplates viết. Đánh giá riêng giấy phép của parser và mô hình trước khi phân phối. [Giấy phép cx](https://github.com/undevable/context-explorer/blob/16caf4d19e37728f209d02f1f334c1798ba96c4e/LICENSE.md)

## Thiết kế đề xuất

1. **Query theo task.** Lấy Task ID, Requirement ID, tiêu chí nghiệm thu, tên symbol và phạm vi từ pack. Khi review hoặc triage, lấy thêm hunk đã có, đường dẫn workflow, tên test và vị trí trong stack trace. Dùng dữ liệu đã có ở thời điểm truy vấn. Diff gợi ý chỗ liên quan, quyền sửa do PLAN quyết.
2. **Index theo worktree.** Python AST là adapter đầu tiên. Lưu đường dẫn tương đối, tên đủ lớp/hàm, loại block, khoảng byte nửa mở, dòng 1-based, hash và phiên bản adapter. Với Markdown/config, hỗ trợ heading/khoảng dòng rõ loại. Dùng manifest Git và byte của working tree, xử lý rename/delete, dirty edit và đổi nhánh. Cập nhật trong một transaction. Khóa cache pack gồm thế hệ index, query, diff, policy, budget và phiên bản ranker. Tệp chưa tracked chỉ xét khi task khai rõ. Cache lỗi dẫn về đọc thông thường.
3. **Tìm ứng viên.** Bắt đầu bằng khớp tên đủ, tách snake_case/camelCase, ID và token đường dẫn. Thử BM25 qua SQLite FTS5. Kiểm tra tính sẵn có khi khởi tạo, ghi backend vào kết quả và dùng tìm từ khóa stdlib khi thiếu. Ràng buộc tham số và quote token theo cú pháp MATCH. Chọn backend bằng recall tại cùng ngân sách. [SQLite FTS5](https://www.sqlite.org/fts5.html#the_bm25_function)
4. **Xếp hạng.** Ưu tiên tên khớp, thứ hạng lexical và phạm vi. Mở rộng một bước theo import/test/call có bằng chứng. Mỗi cạnh mang loại và nguồn. Tên mơ hồ, gọi động và interface chưa resolve cần ghi unknown. Co-change chỉ là tín hiệu yếu, giới hạn số commit và kích thước commit, bỏ commit định dạng hàng loạt. Shallow clone có thể bỏ tín hiệu này. Cùng điểm thì sắp theo path, byte đầu và loại. Đo trên tập giữ riêng trước khi giữ từng tín hiệu.
5. **Pack.** Full là bytes trích từ đúng buffer đã hash. Skeleton là các khoảng chữ ký/decorator nguyên văn. Chú thích và dấu lược nằm trong metadata. Drop chỉ bỏ nội dung khỏi pack. Trả hash, khoảng nguồn, lý do chọn, budget đã dùng, số block bỏ, trạng thái partial và lý do fallback. Ưu tiên block chính, gộp khoảng trùng. Block bắt buộc vượt trần thì trả vị trí và báo thiếu. Kiểm Unicode, BOM, CRLF, decorator nhiều dòng và tệp đổi giữa index/read. Kiểm ngân sách cả metadata, phân biệt token ước tính và usage của host.
6. **Phân phối.** Lõi Python stdlib, CLI hiện hữu gọi module anh em có trong bộ cài dự án đích. Parser đa ngôn ngữ là adapter tùy chọn, ưu tiên TS/JS rồi Go/Rust khi có fixture đại diện. Tree-sitter hỗ trợ cây cú pháp và cập nhật khi sửa tệp. Resolve tên xuyên module cần bằng chứng riêng. Chỉ thử Rust khi profile chỉ rõ phần xử lý làm vượt ngân sách. [Tree-sitter](https://tree-sitter.github.io/tree-sitter/)
7. **Biên dữ liệu.** Chỉ đọc regular file hợp lệ trong root. Loại symlink thoát root, VCS, build/vendor, binary, secret và vùng nhạy cảm trước index, cache, pack và telemetry. Cache cô lập theo worktree, có thể xóa. Telemetry chỉ giữ số đếm, kích thước, thời gian, provenance. Pilot offline. Decision model tùy chọn chỉ chọn nhãn enum cho ID đã xác nhận, có timeout và fallback. MCP dùng chung API đọc.

## Phép thử và tiêu chí quyết định

| Phép đo | Thiết kế so sánh | Cách quyết định |
| --- | --- | --- |
| Retrieval ngoại tuyến | Đề xuất 24 task lịch sử chia đều sửa code, review và CI triage. Chia đôi theo nhóm thay đổi để các task gần nhau ở cùng phía. Ghim SHA trước thay đổi và query. Đánh nhãn symbol cần thấy, symbol cần full và file tham khảo. Dùng diff sau sửa để hỗ trợ gán nhãn, bổ sung caller/test ngoài diff. Giấu nhãn và kết quả tương lai khỏi ranker. | Báo recall-any, recall-full cho mục tiêu sửa, precision trong budget, số task đủ mọi block bắt buộc. Macro theo task và lớp, có tử/mẫu. Mốc **đề xuất** ở 8k token ước tính là recall-any ≥ 90%, full ≥ 80%, 100% khoảng đối chiếu đúng nguồn. Mẫu này chỉ quyết mở pilot. |
| So từng tín hiệu | A0 là context/symbols và trace đọc nếu có. A1 là tìm lexical rồi đọc tệp cùng ngân sách. Chạy B1 symbol + lexical, B2 thêm BM25, B3 thêm graph, B4 thêm co-change. Ranker là một biến riêng. Thử 2k/8k/16k với cùng estimator. | Đếm lượt đọc tiếp và fallback. Đo thời gian tạo index nguội, truy vấn ấm p50/p95, cập nhật một tệp, RSS và dung lượng cache. Chỉ giữ bước giúp tăng recall hoặc giảm byte với chất lượng tương đương. Thiếu trace Explore thì ghi thiếu. |
| A/B đến khi hoàn thành | Giữ cùng SHA, Gate, host, model, quyền, cache. Đối cân AB/BA. A dùng quy trình hiện hành, B thêm XCE và được quay về Explore. Tính mọi lượt ranker, retry, rework, audit và CI. Theo dõi compaction, lượt đọc, lỗi hồi quy và USD/task hoàn thành. Ghi riêng chi phí máy index. | Dùng chuẩn CE-07. Cận trên bootstrap 95% của tỉ số USD B/A < 1, Gate xanh lần đầu giảm tối đa 5 điểm %, p90 thời gian tăng tối đa 10%, không lỗi critical mới. Thiếu cặp, usage hay khoảng chạm 1 thì ghi chưa đủ dữ kiện. [Quy tắc kết luận](../docs/ops/COST-BENCH.md) |

**Diễn giải 21%.** Với 100.000 token đầu vào, giả định 35% dùng khám phá và giảm được 60% phần đó thì tiết kiệm gộp 21.000 token. Nếu ranker và đọc bổ sung dùng thêm 6.000 token cùng cách tính, còn 15.000 token. Cả hai là kịch bản giả định. Khi có dữ liệu phải tính cache read/write, input/output và giá từng vai. Phân bổ chi phí tạo index nguội theo số truy vấn thực tế trong vòng đời index.
