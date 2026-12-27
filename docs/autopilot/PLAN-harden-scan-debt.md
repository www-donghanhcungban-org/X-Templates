# D-1007 · giảm quét lặp giữ chính sách

Pha harden. Đối chiếu guard hai chính sách và corpus. Không đổi trần hoặc mở quyền.

- [x] `T-5927` AUD-HAR-852 đầu vào họ find dài không hành động không được quét bậc hai. Giữ chặn khi có hành động, biến thể fd và trích dẫn. (exec: deep; files: .claude/hooks/guard.py, tests/test_guard_audit1019.py) — Gate: `python3 -m unittest tests.test_guard_audit1019`
- [x] `T-5928` AUD-HAR-1114 nguồn liên kết fixture và ca đối chứng giải đúng gốc checkout. (files: tests/fixtures/autonomy/guard.json, tests/test_guard_strict.py) — Gate: `python3 -m unittest tests.test_guard_strict.LinkedTargetTest`
- [x] `T-5929` AUD-HAR-849 chặn ghi bằng chứng khi cùng lệnh dựng commondir. Giữ chính sách fd bảo thủ của ADR-0139 và kiểm cả hai chế độ trên chuỗi giả. (sau: T-5927; files: .claude/hooks/guard.py, tests/test_guard_worktree_evidence.py) — Gate: `python3 -m unittest tests.test_guard_worktree_evidence`
- [ ] `T-5932` Đối chiếu thêm quyết định guard trên toàn bộ corpus ở hai chế độ với 9c5dc220 khi có môi trường cho phép. Ghi lại từng sai khác và kiểm lại corpus chuẩn. (sau: T-5929; files: research/) — Gate: `python3 scripts/xt.py autonomy-bench`
- [x] `T-5933` AUD-TEST-033 kiểm trần 100 ký tự có dấu qua Git, CLI và MCP. Đúng trần qua, thêm một ký tự bị chặn đúng lý do. (files: tests/test_hooks_policy.py) — Gate: `python3 -m unittest tests.test_hooks_policy.GuardTitleRuleTest`
