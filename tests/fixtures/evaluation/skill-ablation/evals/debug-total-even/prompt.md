---
name: debug-total-even
tags: [pilot, debug]
runs: 3
max_turns: 6
timeout_seconds: 300
---
Test này đang đỏ và tôi không hiểu vì sao:

```python
def total_even(xs):
    total = 0
    for i in range(1, len(xs)):
        if xs[i] % 2 == 0:
            total += xs[i]
    return total


def test_total_even():
    assert total_even([2, 4, 6]) == 12  # thực tế trả 10
```

Hãy gỡ lỗi. Trả lời trực tiếp, không cần chạy lệnh hay ghi tệp.
