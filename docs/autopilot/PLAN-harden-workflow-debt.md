# Trả nợ kiểm tra danh mục trong đợt nâng cấp

Theo D-1006, chỉ sửa ca lỗi của danh mục đã tái hiện. Giữ quy tắc xếp hạng hiện tại.

- [x] `T-5930` AUD-HAR-1117 mỗi bảng phải có dữ liệu dù bảng khác đã hợp lệ. Từ chối cả bảng trống trước, giữa và cuối tệp, tiếp tục bỏ qua ví dụ trong khối mã. (files: scripts/xt_find.py, tests/test_find_workflow.py) — Gate: `python3 -m unittest tests.test_find_workflow tests.test_workflow_catalog`
- [x] `T-5931` AUD-HAR-1116 khi người dùng gõ dấu rõ ràng, phân biệt “bị mất” với “bí mật”. Giữ tra không dấu, kiểm cả Unicode tổ hợp và nhiều lần xuất hiện trong câu. (sau: T-5930; files: scripts/xt_find.py, tests/test_find_workflow.py, tests/test_workflow_catalog.py) — Gate: `python3 -m unittest tests.test_find_workflow tests.test_workflow_catalog tests.test_find tests.test_skill_routing`
