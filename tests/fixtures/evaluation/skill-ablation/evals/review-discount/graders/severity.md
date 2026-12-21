---
type: regex
pattern: "🔴|🟠|chặn merge|không nên merge|blocker|request changes|block"
flags: i
match: contains
target: last_message
---
Phát hiện được xếp mức nghiêm trọng (thang 🔴/🟠 của khung, hoặc nói rõ chặn merge). Bản trước chỉ khớp emoji nên đạt 0/6 ở cả hai nhánh.
