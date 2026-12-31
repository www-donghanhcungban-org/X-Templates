# T-5932 · Đối chiếu guard cho AUD-HAR-849 ngày 2026-12-31

So sánh `.claude/hooks/guard.py` tại `9c5dc220` và `4de9305374d1` bằng bộ đo và dữ liệu của mốc sau.

| Chính sách | Cặp kết quả | Khác allowed, decision hoặc code |
|---|---:|---:|
| Mặc định | 4.819 | 0 |
| strict | 4.819 | 0 |

Để lặp lại, lấy nguồn cũ bằng `git show 9c5dc220:.claude/hooks/guard.py`. Nạp nguồn đó bằng
`xt._exec_source` vào module riêng và bản hiện tại bằng `BenchEnv.module("guard")`.
Trong thư mục tạm, dùng `autonomy_corpus(Path("tests/fixtures/autonomy"))` của
[`xt_autonomy_bench`](../scripts/xt_autonomy_bench.py). Với từng ca nhóm guard, lần lượt đặt
`env._mods["guard"]` thành từng module và gọi `_bench_guard(dict(case["input"], policy=policy), env)`.
So toàn bộ hai từ điển trả về cho từng giá trị `default` và `strict`. Phép so thoát 0.

`python3 scripts/xt.py autonomy-bench` dùng chính sách gốc của từng ca, đạt 5.052/5.052, exit 0.
`python3 -m unittest tests.test_guard_worktree_evidence` đạt 33/33, exit 0.

Không có sai khác trong tập đo. Bằng chứng cho bản sửa dựng commondir ở `82d18ae2` nằm trong
kiểm thử worktree riêng. Theo D-1008, vẫn giữ chặn bảo thủ với fd và chấp nhận đổi mã
chặn ở ca backtick. Không suy rộng kết quả trên sang mọi lệnh shell.
