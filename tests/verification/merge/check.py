"""Gate của T-5412: `python3 tests/verification/merge/check.py` — chạy lại pilot model merge và đối chiếu bản ghi.

Exit 0 = số trạng thái, trace và báo cáo khớp `config.json`; 1 = lệch hoặc thiếu; 2 = không đọc được đầu vào.
Tuỳ chọn: `--update` (ghi lại số và trace), `--table` (in khối số liệu cho báo cáo), `--config`, `--doc`, `--no-doc`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pilot

if __name__ == "__main__":
    sys.exit(pilot.main(sys.argv[1:]))
