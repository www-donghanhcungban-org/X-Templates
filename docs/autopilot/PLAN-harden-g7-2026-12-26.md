# G7 sau 3.51.0

D-990…D-992 bổ sung ghim đích khôi phục, giới hạn SMTP, sửa khai báo phiên, mẫu hủy và thử nghiệm đối chứng. Xem [ADR-0199](../adr/0199-cleanup-ref-transaction.md).

[D-989](DECISIONS.md) · [Tái hiện](../ops/AUDIT-REPORT-2026-12-26-delta.md). Kiểm riêng Vitest trên bản sao tạm. Giữ nguyên kỳ D7/D30 và quyết định T-5904.

- [x] `T-5913` Chặn dọn khi thiếu bằng chứng, kiểm khôi phục, cổng proxy và phiếu (cỡ M; files: scripts/xt_postmerge.py, tests/test_postmerge.py, framework/templates/packs/web-app-ts/, tests_e2e/pack_proxy.py, tests/test_pack_web_app.py, tests/test_process_outcome.py) — Gate: `python3 -m unittest tests.test_postmerge tests.test_pack_web_app tests.test_process_outcome`
