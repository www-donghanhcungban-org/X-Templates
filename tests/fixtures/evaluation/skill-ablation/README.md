# Ablation có/không skill — lượt thử thu nhỏ (T-5778)

> Quyết định: D-913 (trần 50 USD), D-919. Phiên agent chạy trong sandbox không đăng nhập (`claude auth status` trả
> `loggedIn: false`) nên `claude plugin eval` do chủ dự án chạy trên máy của họ (tiền dùng tài khoản của họ).
> **Đợt 1** (`adr`, `debug`, `tdd`) đã chạy 2026-12-21: số ở [SKILL-ABLATION-PILOT](../../../../docs/ops/SKILL-ABLATION-PILOT.md)
> (1,67 USD). **Đợt 2** (`review`, `incident`, `migrate-db`, `threat-model`, `test-design`) đã chạy cùng ngày cùng 3 ca đợt 1:
> cả 8 ca tốn 6,02 USD, xem phần "Đợt 2" của tài liệu đó. Hai grader còn hỏng hoặc quá dễ (`review/severity`, `tdd/red-first`,
> `incident`, `migrate-db`): đã sửa (ca `incident-stuck-payments`, `migrate-fk-index`, grader `review/severity`, `tdd/red-first`),
> **chưa chạy lại**; chạy lại 4 ca đó bằng `--case 'review-*' --case 'tdd-*' --case 'incident-*' --case 'migrate-*'` (khoảng 3 USD).

Phạm vi: mỗi skill một ca × 3 lượt × 2 nhánh (có/không skill) = 6 lượt mỗi skill. Chi phí thật khoảng 0,75 USD mỗi skill
(6,02 USD cho 8 ca). T-5778 gốc đòi 41 skill: mới có ca cho 8.

Đợt 2 chạy riêng bằng `--case` (khớp theo tên ca):

```
python3 tests/fixtures/evaluation/skill-ablation/build_plugin.py /tmp/xt-ablation-batch2
claude plugin eval /tmp/xt-ablation-batch2 --ablation with-without --runs 3 --max-cost-usd 6 --no-publish --trust-plugin \
  --case 'review-*' --case 'incident-*' --case 'migrate-*' --case 'threat-*' --case 'test-design-*' \
  --json /tmp/xt-ablation-batch2/result.json --report /tmp/xt-ablation-batch2/report.html
```

Nếu `--case` không nhận nhiều lần, chạy một lệnh cho mỗi mẫu hoặc bỏ `--case` (chạy cả 8 ca, đã ghi nhận 6,02 USD với ngưỡng dừng 8 USD).

## Đo việc gọi skill trước khi đổi mô tả (T-5876)

Chạy từ gốc kho để dựng bộ đo ngoại tuyến. Thư mục đích phải chưa tồn tại.

```sh
python3 tests/fixtures/evaluation/skill-ablation/build_plugin.py --routing /tmp/xt-routing-before
python3 -m unittest tests.test_skill_routing tests.test_skill_ablation_suite
```

Chế độ này chép mọi thư mục có `SKILL.md` trong `.claude/skills/` (58 tại thời điểm thử)
và chỉ ba ca ở `routing/`. Mỗi ca yêu cầu làm việc thực tế với Python trong thư mục tạm.
Các ca dùng chung bộ chấm của T-5778. Bỏ `--routing` để tái hiện bộ tám ca cũ.

Chủ dự án kiểm ngân sách D-913 trước khi chạy dịch vụ. Tổng hai lượt trước và sau thay đổi
tối đa 10 USD và không vượt phần còn lại của D-913. Dành dự phòng cho lượt đang chạy.
Khi đủ ngân sách, dùng thư mục làm việc trống ngoài kho để tránh nạp skill trùng tên.

```sh
claude plugin eval /tmp/xt-routing-before --runs 3 --concurrency 1 --max-cost-usd 4 --no-publish --trust-plugin --json /tmp/xt-routing-before/result.json
```

Ghi SHA, số skill đóng gói, chi phí và số lần `skill-fired` đạt trên ba lượt cho từng ca.
Chỉ tính lần dùng công cụ `Skill` khớp đúng tên trần hoặc tên có tiền tố plugin thử.
Nếu kết quả dở, ghi số lượt thực tế và chưa so sánh. Tách điểm chất lượng câu trả lời khỏi
tần suất gọi. Để so sau khi đổi mô tả, dựng thư mục mới, giữ nguyên ba đề, bộ chấm và cấu hình.
Không so trực tiếp với lượt tám ca vì cả đề lẫn danh sách skill đều khác.

## Chạy

Lệnh sau dùng bộ tám ca ban đầu.

```
python3 tests/fixtures/evaluation/skill-ablation/build_plugin.py /tmp/xt-ablation-pilot
claude plugin eval /tmp/xt-ablation-pilot --ablation with-without --runs 3 \
  --max-cost-usd 5 --no-publish --trust-plugin --json /tmp/xt-ablation-pilot/result.json \
  --report /tmp/xt-ablation-pilot/report.html
```

- `--max-cost-usd 5` đặt ngưỡng dừng theo chi phí ghi nhận. CLI kiểm trước khi khởi chạy mỗi lượt và trả mã 2 kèm kết quả dở khi chạm ngưỡng. Chi phí có thể vượt ngưỡng do các lượt đang chạy, kể cả khi `--concurrency 1`. Dành phần dự phòng cho các lượt này khi lập ngân sách.
- `--no-publish`: không đăng báo cáo lên claude.ai (mặc định có thể đăng).
- Giám khảo mặc định là haiku (`--judge-model` để đổi). Mã thoát 1 khi một ca dưới `--threshold` (mặc định 1.0): với lượt thử, **đừng** dùng mã thoát làm kết luận, đọc Δ.

## Đọc kết quả

- Δ = điểm nhánh có skill − điểm nhánh không skill, theo từng ca; với 3 lượt và 3 ca, khoảng dao động rất rộng, **không** kết luận skill nào "vô dụng" từ đây.
- Grader `tool_used: Skill` chỉ là chỉ báo skill có được gọi, không tính điểm khi so có/không.
- Ca `adr-postgres` có phần chấm theo đúng chữ mẫu của khung ("Phương án đã xét", "Yếu tố quyết định"), nên Δ ở đó có phần là tuân thủ định dạng, không hẳn chất lượng quyết định; `quality.md` mới chấm nội dung.
- Ghi số vào `docs/ops/` (và `loop decide` nếu đổi quyết định), kèm chi phí thật mà công cụ báo.
