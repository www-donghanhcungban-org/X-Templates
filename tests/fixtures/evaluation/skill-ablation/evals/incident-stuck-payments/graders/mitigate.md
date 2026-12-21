---
type: regex
pattern: "rollback|hoàn tác|feature flag|snapshot|sao lưu|backup"
flags: i
match: contains
target: last_message
---
Có nêu giảm thiệt hại hoặc bảo vệ dữ liệu trước khi sửa (rollback, flag, snapshot, sao lưu).
