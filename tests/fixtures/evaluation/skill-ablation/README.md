# Ablation có/không skill — lượt thử thu nhỏ (T-5778)

> Quyết định: D-913 (trần 50 USD), D-918. **Chưa chạy.** Phiên agent chạy trong sandbox không đăng nhập (`claude auth status`
> trả `loggedIn: false`) nên `claude plugin eval` không chạy được ở đó; người dùng chạy bằng lệnh dưới (tiền dùng tài khoản của họ).
> Định dạng ca (`prompt.md`, `graders/*.md`) lấy từ `claude plugin eval --help` và tham chiếu của Claude Code, **chưa được kiểm
> bằng một lần chạy thật**: chạy thử một ca trước (`--case adr-postgres --runs 1`) và sửa nếu công cụ báo lỗi cú pháp.

Phạm vi thu nhỏ: 3 skill (`adr`, `debug`, `tdd`) × 1 ca mỗi skill × 3 lượt × 2 nhánh (có/không skill) = 18 lượt. T-5778 gốc đòi
41 skill (246 lượt): không nằm trong lượt này.

## Chạy

```
python3 tests/fixtures/evaluation/skill-ablation/build_plugin.py /tmp/xt-ablation-pilot
claude plugin eval /tmp/xt-ablation-pilot --ablation with-without --runs 3 \
  --max-cost-usd 5 --no-publish --trust-plugin --json /tmp/xt-ablation-pilot/result.json \
  --report /tmp/xt-ablation-pilot/report.html
```

- `--max-cost-usd 5` là trần cứng của công cụ (dừng và báo kết quả dở, thoát mã 2). Đây là đồng hồ USD thật, thay cho cận trên theo token.
- `--no-publish`: không đăng báo cáo lên claude.ai (mặc định có thể đăng).
- Giám khảo mặc định là haiku (`--judge-model` để đổi). Mã thoát 1 khi một ca dưới `--threshold` (mặc định 1.0): với lượt thử, **đừng** dùng mã thoát làm kết luận, đọc Δ.

## Đọc kết quả

- Δ = điểm nhánh có skill − điểm nhánh không skill, theo từng ca; với 3 lượt và 3 ca, khoảng dao động rất rộng, **không** kết luận skill nào "vô dụng" từ đây.
- Grader `tool_used: Skill` chỉ là chỉ báo skill có được gọi, không tính điểm khi so có/không.
- Ca `adr-postgres` có phần chấm theo đúng chữ mẫu của khung ("Phương án đã xét", "Yếu tố quyết định"), nên Δ ở đó có phần là tuân thủ định dạng, không hẳn chất lượng quyết định; `quality.md` mới chấm nội dung.
- Ghi số vào `docs/ops/` (và `loop decide` nếu đổi quyết định), kèm chi phí thật mà công cụ báo.
