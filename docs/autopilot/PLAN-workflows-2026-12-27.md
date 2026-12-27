# Từ đánh giá tới quy trình có thể kiểm chứng

Đầu vào là yêu cầu tự nhiên hoặc tên hạng mục. Dữ liệu Markdown tiếng Việt đi cùng khung.
Tra ngoại tuyến, không chạy chỉ dẫn của catalog, không tự cấp quyền hay cài công cụ.
Chung một giao ước ở framework/workflows/ cho bảng tổng quan và hai bảng chi tiết.
Mỗi hàng có nhóm hai chữ số, hạng mục, việc, skill chính, bằng chứng, ca biên và chỉ số theo dõi.
Giữ hành vi tìm ID. Dùng kết quả cho một lát có kiểm chứng. Chỉ nạp đúng mục cần.

- [x] `T-5916` Tra cứu quy trình trong find, kiểm fixture và ca lỗi (topo: parallel) (exec: deep) (files: scripts/xt_find.py, tests/test_find_workflow.py) — Gate: `python3 -m unittest tests.test_find_workflow`
- [x] `T-5917` Viết quy trình chi tiết nhóm 01–06 từ tình huống bằng lời mới, có đối chứng (topo: parallel) (files: framework/workflows/product.md) — Gate: `python3 scripts/xt.py validate`
- [x] `T-5918` Bảng 72 hạng mục, nhóm kỹ thuật 08–16, đối chiếu đánh giá và nối skill (files: framework/workflows/README.md, framework/workflows/delivery.md, framework/skill-catalog.md, .claude/skills/, .agents/skills/, research/) — Gate: `python3 scripts/xt.py checks`
- [x] `T-5919` Nghiệm thu toàn bộ tuyến và truy vấn thực (sau: T-5916, T-5917, T-5918; files: tests/test_workflow_catalog.py) — Gate: `python3 -m unittest tests.test_workflow_catalog tests.test_find_workflow tests.test_skill_routing`
