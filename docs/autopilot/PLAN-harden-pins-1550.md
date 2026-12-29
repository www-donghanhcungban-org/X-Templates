# Kiểm lại ghim guard sau đợt sửa công cụ

Theo D-1020 và [ADR-0190](../adr/0190-pinned-guard-bytecode.md), dựng lại từ nguồn
hiện hành rồi đối chiếu đủ ba bản CPython. Giữ nguyên chính sách và phiên bản.

- [x] `T-5955` Ghim guard cho CPython 3.13, 3.14, 3.15 và kiểm bản dựng. (files: .claude/hooks/_lib.sh) — Gate: `python3 scripts/xt_guard_pin.py check --all`
