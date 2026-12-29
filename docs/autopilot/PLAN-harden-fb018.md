# FB-018 · thời gian kiểm tra trước khi gộp

Theo D-1013 và [ADR-0205](../adr/0205-pr-evidence.md), đo trên Windows bằng đường đọc của CLI và thử với phản hồi giả có kiểm soát.
Giữ nguyên hạn hook, điều kiện CI, host, SHA và lần xác minh trước khi ghi. Không gộp PR của dự án báo lỗi.

- [x] `T-5949` Đọc đồng thời các truy vấn độc lập, tối đa bốn luồng, giữ đúng host, từ chối khi thiếu chứng cứ, đổi head hoặc CI đỏ. (files: scripts/xt.py, scripts/xt_merge_intent.py, tests/test_merge.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_merge`
