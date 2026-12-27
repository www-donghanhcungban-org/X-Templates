# Hướng dẫn theo tình huống và tra việc cụ thể

D-1004. Người lập kế hoạch mô tả vấn đề dài thường không tìm thấy việc.
Đo số nhóm đúng trong ba gợi ý đầu, tách khỏi chất lượng đầu ra thực tế.
Giữ cách tra ID, quyền, dữ liệu cục bộ và dạng JSON cũ khi không yêu cầu hướng dẫn.
Chỉ gợi ý theo dữ liệu trong bản cài. Không chạy công cụ ngoài hay thêm plugin.

- [x] `T-5920` Thêm 72 việc sản phẩm, kiểm bảng sau khi ghép (topo: parallel) (files: framework/workflows/product.md) — Gate: `python3 scripts/xt.py validate`
- [x] `T-5921` Thêm 72 việc kỹ thuật, kiểm nguồn và phạm vi (topo: parallel) (files: framework/workflows/delivery.md) — Gate: `python3 scripts/xt.py validate`
- [x] `T-5922` Tra hướng dẫn theo tình huống và ghép vào từng việc. Từ chối bảng lỗi và truy vấn vô nghĩa (sau: T-5920, T-5921; files: scripts/xt_find.py, framework/workflows/guides.md, tests/test_find_workflow.py, tests/test_workflow_catalog.py) — Gate: `python3 -m unittest tests.test_find tests.test_workflow_catalog tests.test_find_workflow tests.test_skill_routing`
- [x] `T-5923` Gắn vào luồng nghiên cứu, lập kế hoạch, kiểm và bàn giao. Kiểm kết quả đối chiếu và hai bộ skill (sau: T-5922; files: framework/workflows/README.md, framework/skill-catalog.md, .claude/skills/, .agents/skills/, research/) — Gate: `python3 scripts/xt.py checks`
