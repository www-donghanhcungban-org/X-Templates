# ADR-0196: Tự dọn những gì đã merge vào nhánh mặc định

- **Trạng thái:** Đã chấp nhận ngày 2026-12-26 theo yêu cầu của chủ repo.
- **Liên quan:** [ADR-0102](0102-merge-intent.md) (`merge-watch` chỉ đọc, được nới ở đây cho bước dọn cục bộ), D-729 và D-767 (`tmp-clean`), D-903.

## Bối cảnh

GitHub xoá nhánh từ xa được (`delete_branch_on_merge`, `WF-GIT-005`), còn nhánh, worktree và tệp tạm ở máy thì tích lại: `/tmp` đầy từng làm cổng commit đỏ.
`LOOP-CI-016` giao việc xoá nhánh cho agent, mà guard chặn `git branch -D` gõ tay, và squash merge khiến `git branch -d` từ chối.

## Quyết định

1. `xt.py cleanup-merged` (module `scripts/xt_postmerge.py`) chỉ dọn của chính dự án đang đứng.
2. Xoá nhánh cục bộ chỉ khi GitHub có PR đã merge vào nhánh mặc định, không phải từ fork, và commit của nhánh nằm trọn trong head PR đó. Nhánh còn PR mở dùng làm
   head hoặc base thì giữ. Không đọc được `gh` thì giữ.
3. Gỡ worktree chỉ khi không phải worktree chính, không phải nơi đang đứng, không khoá, và ngoài thư mục dựng lại được thì không còn gì chưa commit, chưa theo dõi
   hay bị ignore. Vì vậy `.env` và sổ `.autopilot/` luôn giữ worktree lại.
4. Tệp tạm: đúng luật `tmp-clean` (tiền tố `tmp_prefix`, cùng chủ, cũ hơn 60 phút), ở `/tmp` và thư mục tạm của tiến trình. Chưa khai tiền tố thì không dọn.
5. Tự chạy ở hai chỗ: `merge-watch` thấy PR đã merge, và hook SessionStart (chạy nền) cho PR merge ngoài phiên. Tắt bằng `cleanup_after_merge: off`. Đường tự động chỉ chạy khi `xt.py` nằm
   trong chính dự án được dọn.
6. Không xoá nhánh từ xa và không đổi nhánh đang checkout.
7. Đường dọn sau merge giữ mọi mục tạm chứa `.git`: đó có thể là việc chưa merge của phiên khác cùng tiền tố.
8. Lệnh nhắc khi một trong hai phía còn tắt: `cleanup_after_merge: off` ở máy, `delete_branch_on_merge` ở GitHub.

## Phương án đã loại

- Nới guard cho agent tự gõ `git branch -D`: guard không biết nhánh nào đã merge.
- Đẩy lệnh xoá nhánh từ xa: hook `pre-push` của khung chặn, và GitHub đã làm được việc này.
- Đổi nhánh đang checkout về `main`: chạy nền sẽ kéo cây làm việc đi khi agent đang sửa.

## Hệ quả

- `merge-watch` không còn thuần chỉ đọc: khi PR đã merge nó xoá ở máy.
- Nhánh đang checkout được dọn ở lần sau, khi đã chuyển đi.
- Khôi phục: `git branch <tên> <sha>` với SHA ở `<git-common-dir>/xt-cleanup.log`. Tệp tạm đã xoá thì không khôi phục được.
- Đường lùi: đặt `cleanup_after_merge: off`, hoặc gỡ module và hai điểm gọi.
