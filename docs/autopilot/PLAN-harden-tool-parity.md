# Trả nợ tương đương công cụ

Pha harden thuộc kế hoạch trả nợ ngày 30/12/2026. D-1026 và D-1027.
Đối chiếu cả xoá và đổi tên tệp bằng công cụ gốc theo AUD-SEC-1058.

- [x] `T-5961` Đối chiếu danh sách công cụ gốc, mô tả cách thay thế trong dự án đích, kiểm từng harness với thao tác tạo, sửa, chạy lệnh. (files: framework/templates/harness/, framework/templates/AGENTS.md, scripts/xt_adapter.py, tests/test_adapters.py, tests/test_tool_parity.py, tests/test_adapter_conformance.py, docs/, CHANGELOG.md, PROGRESS.md) — Gate: `python3 -m unittest tests.test_tool_parity tests.test_adapters tests.test_adapter_conformance`
