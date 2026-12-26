# ADR-0200: Phiên mới tự quét việc còn dở và nối vào kế hoạch

- **Trạng thái:** Đã chấp nhận ngày 2026-12-26 theo yêu cầu của chủ repo.
- **Liên quan:** [ADR-0196](0196-cleanup-after-merge.md) (dọn thứ đã merge), [ADR-0125](0125-progress-char-caps-and-section-priority.md) (ngân sách ngữ cảnh của hook), [ADR-0172](0172-session-check.md).

## Bối cảnh

Phiên mới chỉ biết việc dở qua `PROGRESS.md`, do phiên trước tự ghi. Ngày 2026-12-26 kho này còn chín worktree, mười stash và 30 nhánh trung gian mà bộ dọn không nhận, vì tên nhánh không trùng PR nào.
Một PR và ba nhánh chỉ có trên GitHub cũng không được nhắc.

Dữ kiện (đọc ngày 2026-12-26): theo [tài liệu hook](https://code.claude.com/docs/en/hooks), ngữ cảnh của SessionStart vào trước lời nhắn đầu tiên và bị thay bằng bản xem trước khi vượt 10.000 ký tự.
Theo [agent view](https://code.claude.com/docs/en/agent-view), `claude agents --json` là cách được hỗ trợ để đọc trạng thái phiên từ bên ngoài.

## Quyết định

1. Lệnh chỉ đọc `xt.py leftovers` (module `scripts/xt_leftovers.py`): PR mở, nhánh ở máy và trên `origin`, worktree khác, stash, phiên khác đang chạy. Không fetch, không xoá.
2. "Đã merge" xét theo nội dung: commit nằm trong nhánh mặc định, trong head của PR đã merge hoặc đang mở, hoặc `git merge-tree` cho thấy gộp vào không đổi gì.
3. Hook SessionStart chạy lệnh song song với các khối khác, mỗi lời gọi tối đa 6 giây, và chèn khối ≤ 1.400 ký tự. Khối nhường 5.000 ký tự ưu tiên của `PROGRESS.md`. Không còn gì dở thì không in. Sau compaction thì bỏ qua.
4. Luật ghép: lập kế hoạch cho yêu cầu mới trước, nối việc cũ vào sau; việc chạm cùng tệp hoặc đang chặn thì xếp trước. Không đụng việc của phiên đang chạy.
5. Tiêu đề PR từ fork không vào ngữ cảnh, vì đó là chữ của người ngoài. Mọi chuỗi bị bỏ ký tự điều khiển và cắt độ dài.
6. Nguồn không đọc được thì ghi rõ, không coi là hết việc. Tắt bằng `session_leftovers: off`.

## Phương án đã loại

- Hook `UserPromptSubmit`: chạy lại ở mọi lời nhắn, trong khi chỉ lần đầu cần.
- Hook chạy nền (`async`): kết quả tới ở lượt sau, tức là sau khi agent đã lập kế hoạch.
- Chỉ dặn trong `AGENTS.md`: agent phải tự gõ năm lệnh và dễ quên.
- Tự mở PR hay tự xoá: phiên mới không biết việc nào còn cần.

## Hệ quả

- Hook chậm thêm khoảng 1 giây ở kho này (4,2 lên 5,3 giây; hạn 20 giây).
- Phiên tương tác mở ở terminal khác không hiện trong `claude agents --json` cho tới khi được đưa vào nền.
- Ref trên `origin` là bản của lần fetch gần nhất.
- Nhánh merge bằng squash rồi bị sửa tiếp trên nhánh mặc định có thể còn bị báo khi PR của nó nằm ngoài 200 PR merge gần nhất.
- Đường lùi: đặt `session_leftovers: off`, hoặc gỡ module và khối tương ứng ở `session-start.sh`.
