"""Chạy test dưới pytest: không cho `dev-task.sh` trong test tự xếp hàng qua `devq` thật của máy (đặt trước khi có
tiến trình con; test riêng của hàng đợi, `test_dev_task_devq.py`, tự dựng môi trường nên không bị ảnh hưởng)."""

import os

os.environ.setdefault("XT_DEVQ", "off")
