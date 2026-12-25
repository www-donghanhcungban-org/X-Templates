# ADR-0195: Phiên merge được PR của repo khác đã khai

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 (chủ repo duyệt mục tiêu; D-977).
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
việc lẫn `xt.yaml` của nhánh mặc định trên GitHub (đọc qua REST, không qua ref cục bộ). Vắng, rỗng, khoá lặp hoặc một phần tử
sai dạng thì không repo nào được phép. Khoá thuộc `HARD_GATED_KEYS`: PR đổi nó luôn do người merge.

**`merge-check --pr <số> --repo <owner/repo>`** (`scripts/xt_merge_repos.py`):

- Host là host của `origin` ở phiên. Lần đọc PR đầu tiên không kèm `--hostname`, vì `gh pr merge --repo` cũng dùng host mặc định
  đó; phản hồi phải mang đúng host, repo và số PR.
- Luật là `xt.yaml` ở nhánh đích của PR trên GitHub, cùng sổ nghiệm thu `docs/autopilot/ACCEPTANCE.json`. Không đọc được, không
  có tệp, khoá `merge_*` lạ, khoá lặp, giá trị lạ hay dòng viết sai dạng thì từ chối.
- Hai tệp đó được dựng thành một dự án tạm rồi chạy đúng đường quyết định sẵn có. Vì vậy CI, xung đột, review, ngoại lệ cứng,
  làn, hàng theo số PR, PR nháp, fork và `merge_actor` theo đúng luật repo đích, không có bộ luật thứ hai phải giữ khớp.
- PR đổi head hoặc nhánh đích trong lúc kiểm thì từ chối.

**Guard** chỉ cho qua khi cả lệnh Bash đúng từng chữ:

`gh pr merge <số> --repo <owner/repo> --squash --match-head-commit <sha 40>`

Repo, host, số PR và head trong kết quả `merge-check` phải khớp lệnh; `GH_HOST` khác host đã kiểm thì chặn. Dạng `-R`, URL,
`HOST/owner/repo`, REST, MCP, lệnh nối hay lồng vẫn bị chặn như trước. Không thêm dạng REST vì một dạng là đủ.

**Trần dòng:** `guard.py` từ 26.342 lên 26.363. Điều kiện "cả lệnh đúng từng chữ" cần chuỗi lệnh gốc, chỉ guard có; phần còn
lại nằm ở `scripts/`. `xt.py` không tăng.

## Hệ quả

- Repo khung khai `www-donghanhcungban-org/*`. Dự án đích không khai thì không đổi gì.
- Repo đích phải tự cho phép: `merge_autonomy` từ L2 và `merge_actor: session`. Mặc định `steward` thì phiên vẫn chờ.
- Steward chạy mã của nhánh chính. Khi mã này chưa lên nhánh chính, nó chưa coi `merge_repos` là khoá cứng, nên PR đầu tiên
  đưa khoá vào phải do người xem và merge (cùng tình huống D-402).
- Chính sách của phiên dựa vào `origin` của checkout, như mọi khoá merge khác.
- Còn lại: giữa lúc kiểm và lúc merge, `--match-head-commit` chỉ ghim head; đổi nhánh đích, nhãn hay luật trong khoảng đó không
  bị phát hiện, giống repo của phiên.
- `pr next` và `merge-watch` chưa nhận repo khác.
- Đường lùi: xoá dòng `merge_repos` ở `xt.yaml`.

## Kiểm

`python3 -m unittest tests.test_merge_repos`
