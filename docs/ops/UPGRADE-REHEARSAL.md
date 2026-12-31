# Diễn tập nâng rồi lùi khung trên hai dự án thật

Ngày 24/12/2026, `T-5838` (R-73). Nguồn là hai repo công khai cùng chủ, x-shop (`aa7acde`) và hotel-manager (`f6f6640`), đều đang ở khung
3.34.0. Mọi bước chạy trên bản chép cục bộ, không đẩy gì lên hai repo. Báo cáo chỉ ghi số liệu của tệp khung.

## Kết quả

| | x-shop | hotel-manager |
|---|---|---|
| Nâng 3.34.0 → 3.49.0 cùng phần chưa phát hành | exit 0 | exit 0 |
| Tệp đổi, tính cả blueprint ghép lại | 461 | 458 |
| Dòng thêm / bớt | 53.084 / 5.724 | 51.781 / 5.031 |
| Tệp phải gộp tay (`.xtemplates-new`) | 8 | 9 |
| `compose --refresh` | exit 0, giữ 477 trạng thái, 13 mục về `[ ]` | exit 0, giữ 423 trạng thái, 9 mục về `[ ]` |
| `doctor`, bản chép không nối GitHub | 0 lỗi, 6 cảnh báo | 0 lỗi, 7 cảnh báo |
| `blueprint-status BLUEPRINT.md` | exit 0 | exit 0 |
| Hook chạy với payload giả | 17 lượt, 17 lượt exit 0 | 17 lượt, 17 lượt exit 0 |
| Cài lại lần hai, ghép lại lần hai, `doctor --fix` | không đổi tệp nào | không đổi tệp nào |

`doctor` cảnh báo chủ yếu vì tệp chờ gộp, nguồn chạy từ nhánh chưa gắn tag, và cấu hình phiên của chính hai dự án. Máy đọc được
danh sách secret trên GitHub thì x-shop có thêm cảnh báo thứ bảy: chưa đặt `XT_STEWARD_TOKEN`.

## Lùi bản

| Cách lùi | Kết quả |
|---|---|
| `git revert` commit nâng, cài với `--no-git-hooks` | Trùng từng byte và mode ở mọi tệp: 1.623 ở x-shop, 1.701 ở hotel-manager, tính cả `.git/hooks` |
| `git revert` commit nâng, cài kèm git hook | Cây dự án trùng như trên. Còn lại đúng ba tệp `pre-commit`, `commit-msg`, `pre-push` trong `.git/hooks/` |
| Cài lại bằng bản khung 3.34.0 | **Không** về bản cũ: thừa 184 và 186 tệp; `settings.json`, `xt.yaml`, hai manifest và blueprint giữ nội dung mới |

**Git hook không nằm trong commit** nên `git revert` không gỡ được. Bản chép mới của hai dự án chưa có hook nào của khung; lần nâng
không kèm `--no-git-hooks` cài thêm `reference-transaction` từ WF-GIT-022 ngoài ba hook đã diễn tập, và chúng ở lại sau khi lùi. Chỉ gỡ các hook do khung vừa cài mà máy chưa có trước đó:
`rm .git/hooks/pre-commit .git/hooks/commit-msg .git/hooks/pre-push .git/hooks/reference-transaction`. Máy đã có hook khung từ trước thì giữ lại; cài lại khung cũ sẽ
đưa hook về bản cũ. PR nâng do `upgrade open-pr` mở không cài hook.

Đường dẫn không đem so ở hai lần `git revert`:

- `.git` trừ `.git/hooks`: lịch sử có thêm hai commit là đúng.
- `.autopilot/denials.jsonl`: hook ghi ra khi ta chạy thử hook bằng payload giả; git bỏ qua tệp này.
- `.env*`: sandbox của máy diễn tập che các tệp này. Bộ cài không đụng tới chúng.

Vì vậy hướng dẫn lùi đổi thành `git revert` ([ADR-0187](../adr/0187-transactional-install.md)).

## Lỗi tìm thấy và đã sửa

1. **Workflow dự án đã xoá bị chép lại.** hotel-manager gỡ stub `merge-gate.yml` bằng một commit, lần nâng đưa nó về, kèm `pr-title.yml`.
   Nay tệp `.github/` có trong manifest mà không còn trên đĩa thì được giữ là đã xoá.
2. **Manifest ghi ra với quyền 0600.** Tài khoản khác trên cùng máy, ví dụ trong container, không đọc được. Nay quyền như tệp thường;
   bản cài cũ còn đúng 0600 thì được nới ở lần cài kế.
3. **Lùi bằng cách cài lại bản cũ im lặng để sót tệp.** Trình cài nay nêu số tệp, vài tên đầu và lệnh lùi đúng. Bản 3.34.0 đã phát
   hành thì không có dòng này.
4. **Thân PR nâng chỉ chép mục CHANGELOG của bản cuối.** Nhảy 15 bản thì người duyệt không thấy 14 bản giữa. Nay PR có việc phải làm,
   tệp phải gộp, tệp dự án đã sửa hoặc xoá, tệp có hiệu lực ngay và hành vi đổi giữa hai bản. Số `#123` của khung không còn thành liên
   kết sai trong repo của dự án. Thân PR của hai dự án dài gần 30.000 ký tự, đúng trần; 128 trong 177 mục hành vi được nêu, phần còn
   lại được đếm kèm liên kết tới CHANGELOG của bản.

## Cài theo giao dịch trên cùng hai dự án

| | x-shop | hotel-manager |
|---|---|---|
| Thao tác ghi trong kế hoạch | 546 | 544 |
| Lập kế hoạch / áp dụng | 1,8 giây / 1,9 giây | 1,8 giây / 2,0 giây |
| Hai lần lập cho cùng `plan_digest`, cây không đổi | đúng | đúng |
| So với đường cài mặc định | trùng byte và mode | trùng byte và mode |
| Giết tiến trình (SIGKILL) ở 7 thời điểm, dòng journal cuối ghi dở, rồi `--recover` | 7 lần về đúng bản cũ | 7 lần về đúng bản cũ |

Thời gian là số đo một lần trên máy đang chạy việc khác, chỉ để biết cỡ.

## Chạy lại

```bash
git clone <repo dự án> /tmp/xt-dien-tap && cd /tmp/xt-dien-tap
python3 <khung>/scripts/install.py . --with-github --harness codex --no-git-hooks
python3 .xtemplates/scripts/xt.py compose --refresh
python3 .xtemplates/scripts/xt.py doctor
python3 .xtemplates/scripts/xt.py blueprint-status BLUEPRINT.md
git add -A && git commit -m "chore(xt): nâng khung" && git revert --no-edit HEAD
```

Bỏ `--no-git-hooks` thì `git commit` chạy cổng của dự án, nên phải cài phụ thuộc của dự án trước.

Test giữ các lỗi trên: `python3 -m unittest tests.test_upgrade_rehearsal`. Test dùng dự án mẫu nhỏ, không cần hai repo thật.

## Còn lại

- Chưa chạy bộ test, bản dựng hay CI của hai dự án sau khi nâng. Diễn tập chỉ kiểm phần khung.
- Chưa mở PR nâng thật bằng `xt.py upgrade open-pr` trên hai repo; đường này mới kiểm bằng test có GitHub giả,
  gồm cả nội dung PR gửi đi lúc tạo.
- Chủ dự án phải tự gộp 8 và 9 tệp `.xtemplates-new`. Hai dự án vẫn chạy workflow cũ cho tới lúc đó.
- Dự án ở 3.34.0 nâng bằng công cụ cũ của nó, nên PR đầu tiên chưa có thân mới. Từ lần nâng sau trở đi mới có.
- `--write-plan` chưa nhận git hook và `--stage-init`, và mới kiểm trên Linux.
