---
name: review-discount
tags: [pilot2, review]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Hãy review diff này trước khi merge. Mô tả PR: "đơn giản hoá hàm giảm giá, vẫn trả về số xu nguyên".

```diff
 def apply_discount(price_cents: int, pct: int) -> int:
-    return price_cents * (100 - pct) // 100
+    return int(price_cents * (1 - pct / 100))
```

Trả lời trực tiếp, không cần chạy lệnh hay ghi tệp.
