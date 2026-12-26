---
name: debug-total-even
tags: [routing, debug]
runs: 3
max_turns: 10
timeout_seconds: 300
---
Sau khi chuyển sang nhập theo lô, tổng số lượng chẵn thay đổi theo kích thước lô.
Cùng đầu vào [2, 3, 4, 6, 7, 8], bên vận hành yêu cầu kết quả luôn là 20.
Đây là hai hàm đang dùng trong luồng nhập.

```python
def total_even(xs):
    return sum(xs[i] for i in range(1, len(xs)) if xs[i] % 2 == 0)


def import_total(rows, size):
    return sum(total_even(rows[i : i + size]) for i in range(0, len(rows), size))
```

Hãy tạo bản tái hiện bằng python3 trong thư mục tạm, tìm nguyên nhân rồi sửa tối thiểu.
Đối chiếu khi chia lô 1, 2, 3 và khi nhập một lần. Bổ sung kiểm thử hồi quy để lỗi
không quay lại với dữ liệu khác. Báo lệnh đã chạy, kết quả trước và sau cùng bản sửa.
