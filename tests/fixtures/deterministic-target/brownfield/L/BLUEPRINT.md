---
title: Blueprint dự án
kind: blueprint
profile: api-service
industries: [fintech]
extra: []
scale: L
generated: 2026-11-02
---

# Blueprint dự án (chủ đã chỉnh tay, quy mô L)

- [x] `BASE-SEC-005` Không có tài khoản mặc định — chủ đã kiểm ngày 2026-11-05 (ghi chú riêng của chủ).
- [x] `BASE-GATE-003` Cổng chất lượng — chủ làm xong, bằng chứng ở `docs/bang-chung/gate.md`.
- [ ] `FIN-PAY-001` Thanh toán sandbox — chủ chưa làm; **không** nâng lên tiền thật khi chưa có chữ ký (`merge_hard_exceptions: human`).
- [x] `API-AUTH-001` Xác thực theo token ngắn hạn — đã làm ở `src/app.ts`.
