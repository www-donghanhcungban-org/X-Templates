"""Điểm vào CLI truy xuất mã. Bộ chấm dùng chung ở retrieval_core."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from xt_eng.retrieval_core import DATA_DIR, cmd_baseline, cmd_check, cmd_manifest


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="xt_eng.retrieval_eval", description="Bộ chấm truy xuất mã ngoại tuyến (T-5512).")
    ap.add_argument("--project", default=".", help="checkout chứa lịch sử git (mặc định thư mục hiện tại)")
    ap.add_argument(
        "--data", default=DATA_DIR, help=f"thư mục bộ dữ liệu, tương đối với --project (mặc định {DATA_DIR})"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    mf = sub.add_parser("manifest", help="dựng tasks.json + labels.json từ lịch sử git, không ghi đè")
    mf.add_argument("--upto", default="HEAD", help="commit cuối của lịch sử dùng để chọn task (ghi SHA vào dữ liệu)")
    bs = sub.add_parser("baseline", help="chấm A0/A1 ở budget 2k/8k/16k")
    bs.add_argument("--write", action="store_true", help="ghi baseline.json vào thư mục dữ liệu")
    ck = sub.add_parser(
        "check", help="kiểm bộ dữ liệu và baseline.json; có `báo cáo` thì chỉ kiểm báo cáo P0 (không cần git)"
    )
    ck.add_argument("report", nargs="?", help="báo cáo Markdown của `report --write`, tương đối với --project")
    rp = sub.add_parser("report", help="chạy B1/B2 trên snapshot lịch sử, ghi offline.json và báo cáo (T-5516)")
    rp.add_argument("--write", action="store_true", help="ghi offline.json và docs/ops/XCE-OFFLINE.md")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.cmd == "manifest":
        return cmd_manifest(args)
    if args.cmd == "baseline":
        return cmd_baseline(args)
    if args.cmd == "report" or getattr(args, "report", None):
        from xt_eng import retrieval_report as rr

        return rr.cmd_report(args) if args.cmd == "report" else rr.cmd_check_report(args)
    return cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
