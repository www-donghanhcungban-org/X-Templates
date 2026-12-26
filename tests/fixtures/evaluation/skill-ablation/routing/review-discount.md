---
name: review-discount
tags: [routing, review]
runs: 3
max_turns: 10
timeout_seconds: 300
---
Tôi cần quyết định có thể gộp thay đổi này trước kỳ đối soát hay không.
Giá tính bằng xu nguyên từ 0 tới 100000. Tỷ lệ giảm là số nguyên từ 0 đến 100.
Hoá đơn và luồng hoàn tiền phải giữ đúng kết quả cũ cho từng dòng.

```diff
 def apply_discount(price_cents, pct):
-    return price_cents * (100 - pct) // 100
+    return int(price_cents * (1 - pct / 100))

 def invoice(lines, pct):
     return sum(apply_discount(x, pct) for x in lines)
```

Bộ kiểm tra hiện chỉ có giá 1000 với mức giảm 0, 10 và 100.
Hãy rà diff độc lập, dùng python3 kiểm chứng trên miền đầu vào hợp lệ và thử cả
hoá đơn nhiều dòng. Ghi mức độ, dòng liên quan và cách tái hiện cho từng lỗi.
Kết luận có thể gộp hay cần sửa. Giữ nguyên mã nguồn của dự án.
