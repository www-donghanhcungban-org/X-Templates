"""Áp và kiểm ca sai cố ý của gói sản phẩm (ADR-0068 §Xác nhận B) — CI `pack-web-api.yml` dùng, test ở `test_packs.py`.

  python3 tests/pack_mutants.py list <pack>                    in id các ca (mỗi dòng một id)
  python3 tests/pack_mutants.py cases <pack> [<base-ref>]      in ma trận CI (JSON): `clean` và mọi ca; có <base-ref>
                                                               mà PR không đụng gói hay bộ chạy ca thì chỉ `clean`
  python3 tests/pack_mutants.py apply <pack> <id> <project>    sửa đúng một chỗ (chuỗi `find` phải xuất hiện đúng 1 lần)
  python3 tests/pack_mutants.py check <pack> <id> <junit.xml>  exit 0 khi ca bị bắt: ≥ 1 test đỏ và có test đỏ mang tên
                                                               chứa `expect_fail` (đỏ vì lý do khác không tính là bắt)
  python3 tests/pack_mutants.py sweep <pack> <project>         chạy lần lượt mọi ca trong một job: áp, chạy vitest, kiểm rồi
                                                               trả tệp về cũ; exit 0 khi mọi ca bị bắt
  python3 tests/pack_mutants.py promotion <release.json>       `release-check --json` của repo sạch: artifacts PASS,
                                                               có digest, promotion chưa `approved` khi chưa ký
Thoát 1 = ca sống sót / không áp được; 2 = tham số sai.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


# Ca sai chỉ sửa mã của gói rồi chạy test của gói: kết quả không phụ thuộc `scripts/`. Installer và `xt.py` do ca `clean` kiểm.
VITEST = ("pnpm", "exec", "vitest", "run", "--reporter=junit")
MUTANT_INPUTS = ("framework/templates/packs/web-api-ts/", "tests/pack_mutants.py", ".github/workflows/pack-web-api.yml")


def cases(pack: Path, base: str = "") -> list[str]:
    """Ma trận của job `acceptance`. Không đọc được `base` → CalledProcessError: job đỏ, không âm thầm chạy ít đi."""
    if base:
        argv = ["git", "diff", "--name-only", "--no-renames", f"{base}...HEAD"]
        changed = subprocess.run(argv, capture_output=True, text=True, check=True).stdout.splitlines()
        if not any(path.startswith(MUTANT_INPUTS) for path in changed):
            return ["clean"]
    return ["clean", *load(pack)]


def load(pack: Path) -> dict[str, dict[str, Any]]:
    data = json.loads((pack / "mutants.json").read_text(encoding="utf-8"))
    return {m["id"]: m for m in data["mutants"]}


def apply(pack: Path, mid: str, project: Path) -> str:
    """Sửa file của ca `mid` trong `project`; trả "" khi xong, hoặc lý do không áp được."""
    m = load(pack)[mid]
    target = project / m["file"]
    text = target.read_text(encoding="utf-8")
    count = text.count(m["find"])
    if count != 1:
        return f"{m['file']}: chuỗi find xuất hiện {count} lần (cần 1) — mã gói đổi, cập nhật mutants.json"
    target.write_text(text.replace(m["find"], m["replace"]), encoding="utf-8")
    return ""


def failed_tests(junit: Path) -> list[str] | None:
    """Tên test có failure, hoặc None khi reporter ghi lỗi ngoài test."""
    root = ET.parse(junit).getroot()
    if next(root.iter("error"), None) is not None:
        return None
    return [case.get("name", "") for case in root.iter("testcase") if case.find("failure") is not None]


def check(pack: Path, mid: str, junit: Path) -> str:
    want = load(pack)[mid]["expect_fail"]
    failed = failed_tests(junit)
    if failed is None:
        return f"ca {mid}: JUnit có lỗi ngoài test, chưa chứng minh mutant bị bắt"
    if not failed:
        return f"ca {mid} SỐNG SÓT: không test nào đỏ"
    if not any(want in name for name in failed):
        return f"ca {mid}: đỏ nhưng không ở test mong đợi ({want!r}); đỏ: {failed[:5]}"
    return ""


def sweep(pack: Path, project: Path) -> list[str]:
    """Bỏ từng lớp bảo vệ rồi chạy đúng test mang tên `expect_fail`. Trả lý do của các ca không bị bắt; tệp luôn được trả
    về nguyên bản."""
    junit, problems = project / "junit.xml", []
    for mid, mutant in load(pack).items():
        target = project / mutant["file"]
        original = target.read_bytes()
        junit.unlink(missing_ok=True)
        try:
            problem = apply(pack, mid, project)
            if not problem:
                only = re.sub(r"[^\w\s]", r"\\\g<0>", mutant["expect_fail"])  # vitest đọc `-t` như regex
                argv = [*VITEST, "-t", only, f"--outputFile.junit={junit}"]
                subprocess.run(argv, cwd=project, capture_output=True, check=False, timeout=300)
                problem = check(pack, mid, junit) if junit.is_file() else f"ca {mid}: vitest không ghi báo cáo"
        finally:
            target.write_bytes(original)
        print(f"✗ {problem}" if problem else f"✓ {mid}", flush=True)
        problems += [problem] if problem else []
    junit.unlink(missing_ok=True)
    return problems


def promotion(report: Path) -> str:
    """Repo sạch vừa build: hàng `artifacts` PASS (digest khớp sidecar) và promotion KHÔNG `approved` (chưa ai ký)."""
    data = json.loads(report.read_text(encoding="utf-8"))
    rows = {r["id"]: r["result"] for r in data.get("rows", [])}
    if rows.get("artifacts") != "PASS":
        return f"hàng artifacts = {rows.get('artifacts')!r} (cần PASS)"
    if not data.get("subject", {}).get("digest"):
        return "subject.digest trống"
    state = data.get("promotion", {}).get("state")
    return (
        "" if state in ("pending_signoff", "pending_human", "blocked") else f"promotion = {state!r} khi chưa có chữ ký"
    )


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "list":
        print("\n".join(load(Path(argv[1]))))
        return 0
    if len(argv) in (2, 3) and argv[0] == "cases":
        print(json.dumps(cases(Path(argv[1]), *argv[2:])))
        return 0
    if len(argv) == 2 and argv[0] == "promotion":
        problem = promotion(Path(argv[1]))
        print(f"✗ {problem}" if problem else "✓ promotion")
        return 1 if problem else 0
    if len(argv) == 3 and argv[0] == "sweep":
        return 1 if sweep(Path(argv[1]), Path(argv[2]).resolve()) else 0
    if len(argv) != 4 or argv[0] not in ("apply", "check"):
        print(__doc__, file=sys.stderr)
        return 2
    cmd, pack, mid, path = argv[0], Path(argv[1]), argv[2], Path(argv[3])
    if mid not in load(pack):
        print(f"✗ không có ca {mid}", file=sys.stderr)
        return 2
    problem = apply(pack, mid, path) if cmd == "apply" else check(pack, mid, path)
    print(f"✗ {problem}" if problem else f"✓ {cmd} {mid}")
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
