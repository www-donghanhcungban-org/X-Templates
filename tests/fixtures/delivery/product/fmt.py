"""Mã sản phẩm mẫu cho E2E giao hàng: định dạng phép cộng (Unicode có dấu để thử mã hoá)."""

from product import calc


def show(a: int, b: int) -> str:
    return f"{a} + {b} = {calc.add(a, b)} (tổng)"
