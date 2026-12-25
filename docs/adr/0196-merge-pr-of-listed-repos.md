# ADR-0196: Phiên merge được PR của repo khác đã khai

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 (chủ repo duyệt mục tiêu; D-979).
- **Bổ sung:** [ADR-0013](0013-machine-decides-when-to-merge.md), [ADR-0019](0019-hard-exceptions-denied-under-no-ask.md),
  [ADR-0102](0102-merge-intent.md), [ADR-0130](0130-merge-actor.md). Luật cho repo của phiên giữ nguyên.

## Bối cảnh

Guard chạy `merge-check` cho repo của phiên, nên phiên mở ở X-Templates không merge được PR của dự án nào khác trong cùng tổ
chức, kể cả khi luật của dự án đó cho phiên merge. Chặn như vậy là đúng khi chưa có cách đọc luật của repo đích: lấy cấu
hình repo A quyết cho repo B có thể cho merge ngoại lệ cứng của B.

## Các phương án

1. Khai repo được phép ở `xt.yaml` của phiên; `merge-check --repo` đọc luật của repo đích trên GitHub.
2. Đọc `xt.yaml` từ bản clone của repo đích ở máy. Bỏ: tệp ở máy sửa được, và có thể cũ.
3. Giữ chặn, mở phiên trong từng repo. Bỏ: đây là việc chủ repo muốn bớt.

## Quyết định

Chọn phương án 1.

**Khoá `merge_repos`** ở `xt.yaml`: danh sách `owner/repo` hoặc `owner/*`, cách nhau dấu phẩy. Repo đích phải khớp ở cả cây làm
việc lẫn `xt.yaml` của nhánh mặc định trên GitHub (đọc qua REST, không qua ref cục bộ). Vắng, rỗng, khoá lặp, một phần tử
sai dạng hoặc tệp có BOM thì không repo nào được phép. Khoá thuộc `HARD_GATED_KEYS`: PR đổi nó luôn do người merge.

**`merge-check --pr <số> --repo <owner/repo>`** (`scripts/xt_merge_repos.py`):

- Host là host của `origin` ở phiên. Lần đọc PR đầu tiên không kèm `--hostname`, vì `gh pr merge --repo` cũng dùng host mặc định
  đó; phản hồi phải mang đúng host, repo và số PR.
- Luật là `xt.yaml` ở nhánh đích của PR trên GitHub, cùng sổ nghiệm thu `docs/autopilot/ACCEPTANCE.json`. Không đọc được, không
  có tệp, khoá `merge_*` lạ, khoá lặp, giá trị lạ, dòng viết sai dạng, BOM hay ký tự vô hình cạnh tên khoá thì từ chối.
- BOM bị từ chối chứ không gỡ: phép nhận PR đổi khoá cứng giữ BOM nên không thấy khoá ở dòng đầu. Gỡ BOM ở đây sẽ cho hiệu
  lực một khoá vào nhánh chính mà chưa ai duyệt. Phép nhận đó ở repo của phiên sửa riêng (AUD-HAR-1097).
- Hai tệp đó được dựng thành một dự án tạm rồi chạy đúng đường quyết định sẵn có. Vì vậy CI, xung đột, review, ngoại lệ cứng,
  làn, hàng theo số PR, PR nháp, fork và `merge_actor` theo đúng luật repo đích, không có bộ luật thứ hai phải giữ khớp.
- PR đổi head hoặc nhánh đích trong lúc kiểm thì từ chối.

**Guard** chỉ cho qua khi cả lệnh Bash đúng từng chữ:

`gh pr merge <số> --repo <owner/repo> --squash --match-head-commit <sha 40>`

Repo, host, số PR và head trong kết quả `merge-check` phải khớp lệnh; `GH_HOST` khác host đã kiểm thì chặn. Dạng `-R`, URL,
`HOST/owner/repo`, REST, MCP, lệnh nối hay lồng vẫn bị chặn như trước. Không thêm dạng REST vì một dạng là đủ.

**Hạn giờ:** một quyết định của guard có 15 giây, đủ cho bộ quét nhưng không đủ cho `merge-check --repo`: đo ngày 2026-12-25,
ba PR thật của một repo đích mất 42 đến 60 giây với 45 đến 57 lời gọi REST. Dạng lệnh trên ngắn và cố định nên không cần
hạn của bộ quét: riêng nó được chờ đủ `MERGE_CHECK_TIMEOUT` (90 giây), rồi hạn quyết định dời đúng số giây đã chờ. Quá 90 giây thì
chặn và nói rõ lý do. Mọi lệnh khác giữ 15 giây. Hook Claude có hạn 1.200 giây; adapter của host khác tự hạ 90 giây theo hạn hook
của host (10 đến 30 giây), nên ở đó PR đứng sau trong hàng thường bị chặn. Chỉ tool Bash được chờ: tool PowerShell (tắt mặc
định, ADR-0194) giữ một hạn 15 giây chung cho ba cách đọc lệnh, nên phép kiểm lâu hơn thì bị chặn với lời báo hết hạn quét;
chạy lại bằng Bash. Hai lần đọc PR được giữ: lần đầu kiểm host mặc định
của `gh`, lần sau bắt PR đổi giữa chừng; bớt một lần chỉ giảm một lời gọi.

**Trần dòng:** `guard.py` từ 26.342 lên 26.375. Điều kiện "cả lệnh đúng từng chữ" cần chuỗi lệnh gốc, và hạn giờ nằm trong tiến
trình guard, nên hai phần này chỉ đặt được ở đó; phần còn lại nằm ở `scripts/`. `xt.py` không tăng.

## Hệ quả

- Repo khung khai `www-donghanhcungban-org/*`. Dự án đích không khai thì không đổi gì.
- Repo đích phải tự cho phép: `merge_autonomy` từ L2 và `merge_actor: session`. Mặc định `steward` thì phiên vẫn chờ.
- Steward chạy mã của nhánh chính. Khi mã này chưa lên nhánh chính, nó chưa coi `merge_repos` là khoá cứng, nên PR đầu tiên
  đưa khoá vào phải do người xem và merge (cùng tình huống D-402). Với PR đó không có máy nào giữ: PR sẵn sàng và CI xanh là
  steward tự merge. Vì vậy phiên giữ PR ở nháp, không `gh pr ready`, tới khi chủ repo tự merge.
- Chính sách của phiên dựa vào `origin` của checkout, như mọi khoá merge khác.
- Còn lại: giữa lúc kiểm và lúc merge, `--match-head-commit` chỉ ghim head; đổi nhánh đích, nhãn hay luật trong khoảng đó không
  bị phát hiện, giống repo của phiên.
- `pr next` và `merge-watch` chưa nhận repo khác.
- Mỗi PR mở đứng trước tốn thêm 8 đến 18 lời gọi REST. Hàng quá dài thì hết 90 giây và lệnh bị chặn.
- Tiến trình `merge-check` bị giết khi hết hạn để lại một thư mục `xt-merge-repos-*` (vài chục KB, chỉ có luật merge) trong thư mục
  tạm. `xt.py tmp-clean` dọn ở repo khung; dự án đích chờ hệ điều hành dọn.
- Đường lùi: xoá dòng `merge_repos` ở `xt.yaml`.

## Kiểm

`python3 -m unittest tests.test_merge_repos`
