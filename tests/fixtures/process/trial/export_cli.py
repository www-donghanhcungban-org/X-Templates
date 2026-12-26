"""Xuất báo cáo đã cho phép của fixture T-5903."""

import argparse
from contextlib import closing
import json
import sqlite3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("db")
    parser.add_argument("--tenant", required=True)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.db)) as db:
        row = db.execute("SELECT answer FROM sources WHERE tenant = ? AND key = 'report'", (args.tenant,)).fetchone()
    if row is None:
        parser.exit(1, "Không có báo cáo\n")
    print(json.dumps({"tenant": args.tenant, "report": row[0]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
