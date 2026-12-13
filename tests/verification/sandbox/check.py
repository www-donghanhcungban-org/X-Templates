"""Gate của T-5418: `python3 tests/verification/sandbox/check.py` — chạy pilot cách ly trên repo tạm.

Exit 0 = `verified` (đã kiểm chứng) hoặc `not-run` (chưa kiểm chứng: thiếu backend — in rõ, không phải xanh); 1 = thao
tác lệch kỳ vọng hoặc báo cáo `docs/ops/SANDBOX-PILOT.md` lệch danh mục; 2 = không đọc được báo cáo; 3 = `not-run` khi
có `--require-backend`. Tuỳ chọn: `--json`, `--bwrap PATH`, `--no-bwrap`, `--workers N`, `--doc`, `--no-doc`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sandbox_pilot

if __name__ == "__main__":
    sys.exit(sandbox_pilot.main(sys.argv[1:]))
