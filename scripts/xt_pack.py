#!/usr/bin/env python3
"""Dựng artefact `.pyz` tất định của khung (ADR-0097, pha P1).

Artefact là một zipapp stdlib chứa `xt.py`, các module `xt_*.py`, hai gói `xt_app`, `xt_checks`, `VERSION` và bảng bậc
`framework/templates/harness/model-tiers.json` của khung.
Dự án cài với `--layout artifact` giữ tệp này thay cho cây mã (ADR-0193). Tất định: mục sắp theo tên, `mtime` và quyền cố định,
`ZIP_STORED` (đo P0: nạp từ zip không đổi độ trễ đáng kể, deflate chậm hơn và phụ thuộc phiên bản zlib), dòng shebang
cố định. Hai lần dựng cùng nguồn cho cùng `sha256`. Không gồm `app/` (giao diện tĩnh của `xt.py app` đọc tệp cạnh mã, chưa
chạy từ zip), `dev-task.sh`, guard và hook.

    python3 scripts/xt_pack.py build --out DIST/xt.pyz [--strict]
    python3 scripts/xt_pack.py verify DIST/xt.pyz [--sha256 HEX]
    python3 scripts/xt_pack.py compare A.pyz B.pyz

Mã thoát: 0 đạt · 1 lệch bản dựng/ghim hoặc lệnh kiểm gói lỗi · 2 dùng sai (tệp thiếu, ghim sai dạng, nguồn lỗi).
`compare` và lệch ở `verify` in chẩn đoán: byte khác đầu tiên của cả tệp, thành viên ZIP thừa/thiếu/đổi thứ tự và, ở thành
viên lệch đầu tiên, chế độ, mtime, kiểu nén, byte khác đầu tiên (docs/ops/REPRODUCIBILITY.md).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import io
import os
import re
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ARTIFACT_SCRIPTS = (
    "xt.py",
    "xt_adapter.py",
    "xt_flow.py",
    "xt_stage_requests.py",
    "xt_acceptance.py",
    "xt_ops_setup.py",
    "xt_release_ops.py",
    "xt_release_ci.py",
    "xt_release_read.py",
    "xt_merge_intent.py",
    "xt_deploy.py",
    "xt_distribution.py",
    "xt_help_examples.py",
    "xt_scale.py",
    "xt_field.py",
    "xt_law_status.py",
    "xt_measure_claim.py",
    "xt_design.py",
    "xt_toolcfg.py",
    "xt_shard.py",
    "xt_merge_queue.py",
    "xt_merge_actor.py",
    "xt_policy_types.py",
    "xt_review_ceiling.py",
    "xt_review_claim.py",
    "xt_rethink.py",
    "xt_tiers.py",
    "xt_registry_usage.py",
    "xt_blueprint.py",
    "xt_blueprint_pair.py",
    "xt_blueprint_status.py",
    "xt_waivers.py",
    "xt_blueprint_drift.py",
    "xt_contrast.py",
    "xt_prompt_scan.py",
    "xt_vendor.py",
    "xt_find.py",
    "xt_reuse.py",
    "xt_sandbox_probe.py",
    "xt_license.py",
    "xt_ci_check.py",
    "xt_slice.py",
    "xt_worker.py",
    "xt_compact.py",
    "xt_denials.py",
    "xt_audit_due.py",
    "xt_automode.py",
    "xt_pack_support.py",
    "xt_perm.py",
    "xt_session.py",
    "xt_tmpclean.py",
    "xt_postmerge.py",
    "xt_leftovers.py",
    "xt_guard_profile.py",
    "xt_loop_wait.py",
    "xt_parallel.py",
    "xt_checks_rank.py",
    "xt_text_scan.py",
    "xt_ledger_backup.py",
    "xt_hook_cover.py",
    "xt_guard_pin.py",
    "xt_upgrade_summary.py",
    "xt_verify_pool.py",
    "xt_evidence.py",
    "xt_cost_ingest.py",
    "xt_slots.py",
    "xt_toil.py",
    "xt_progress.py",
    "xt_mutate.py",
    "xt_autonomy_bench.py",
    "xt_diagnostics.py",
)
PACKAGES = ("xt_app", "xt_checks")
# Chỉ ở repo khung, không vào artefact hay bộ cài: `unclassified` đối chiếu cây `scripts/` với hai danh sách này.
REPO_ONLY_SCRIPTS = (
    "xt_derived.py",
    "xt_design_lint.py",
    "xt_design_receipt.py",
    "xt_history.py",
    "xt_launcher.py",
    "xt_layout.py",
    "xt_pack.py",
    "xt_plan_open.py",
    "xt_resource_baseline.py",
    "xt_source_age.py",
    "xt_rollback_drill.py",
    "xt_support_matrix.py",
    "xt_skill_listing.py",
    "xt_upgrade_txn.py",
)
REPO_ONLY_PACKAGES = ("xt_context", "xt_eng")
# Bảng bậc model (ADR-0134): `xt_tiers.load` đọc mục này khi chạy từ `.pyz`, thiếu thì trần reviewer rỗng (AUD-HAR-734).
TABLE_MEMBER = "framework/templates/harness/model-tiers.json"
SHEBANG = b"#!/usr/bin/env python3\n"
MAIN = b"import sys\nimport xt\n\nsys.exit(xt.main())\n"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
FILE_MODE = 0o100644 << 16
SHA256_RE = re.compile(r"[0-9a-f]{64}")
# Trường ZipInfo so theo từng thành viên khi chẩn đoán (nội dung so riêng bằng byte).
MEMBER_FIELDS = (
    "external_attr",
    "date_time",
    "compress_type",
    "create_system",
    "create_version",
    "extract_version",
    "flag_bits",
    "internal_attr",
    "extra",
    "comment",
)
# OSError: bzip2 hỏng ("Invalid data stream"); `diagnose` chạy trên artefact không tin được nên không được văng ra ngoài.
# lzma.LZMAError và ZstdError (từ 3.14, không có ở 3.13) không là con của OSError; mô-đun nào thiếu ở bản dựng thì bỏ qua.
OPTIONAL_ZIP_ERRORS: Tuple[Tuple[str, str], ...] = (("lzma", "LZMAError"), ("compression.zstd", "ZstdError"))


def optional_errors(table: Tuple[Tuple[str, str], ...]) -> Tuple[type[BaseException], ...]:
    """Lớp lỗi của các mô-đun có thể thiếu ở bản dựng (bảng `(mô-đun, tên lớp)`); mục không nạp được thì bỏ qua."""
    found: list[type[BaseException]] = []
    for mod, name in table:
        try:
            found.append(getattr(importlib.import_module(mod), name))
        except (ImportError, AttributeError):
            continue
    return tuple(found)


ZIP_ERRORS: Tuple[type[BaseException], ...] = (
    zipfile.BadZipFile,
    NotImplementedError,
    RuntimeError,
    EOFError,
    zlib.error,
    OSError,
    *optional_errors(OPTIONAL_ZIP_ERRORS),
)
# Trần tổng kích thước khai báo của các thành viên chung sẽ giải nén, mỗi artefact (artefact thật ~2 MiB): zip nhỏ khai
# thành viên khổng lồ không được giải nén để so; cũng là trần cộng dồn số byte giải nén thật (khai báo có thể sai).
MAX_DIAG_BYTES = 32 << 20
DIAG_CHUNK = 1 << 16


class PackError(Exception):
    """Nguồn hoặc đối số không dùng được (mã thoát 2)."""


def _read(p: Path) -> bytes:
    if p.is_symlink():
        raise PackError(f"không đóng gói liên kết tượng trưng: {p}")
    return p.read_bytes()


def _package_files(scripts: Path, pkg: str, strict: bool) -> List[str]:
    root = scripts / pkg
    if root.is_symlink():
        raise PackError(f"không đóng gói liên kết tượng trưng: {root}")
    if strict and not root.is_dir():
        raise PackError(f"thiếu thư mục gói: {root}")
    if strict and not (root / "__init__.py").is_file():
        raise PackError(f"thiếu __init__.py ở {root}")
    return [p.relative_to(scripts).as_posix() for p in root.rglob("*.py")]


def entries(scripts: Path, strict: bool = False) -> List[Tuple[str, bytes]]:
    """(tên trong zip, nội dung) theo thứ tự tên. Thiếu `xt.py` là lỗi; module tuỳ chọn vắng thì bỏ qua, trừ khi
    `strict` (bản phát hành đòi đủ). `VERSION` và bảng bậc `TABLE_MEMBER` của khung (cạnh `scripts/`) vào artefact khi có."""
    names = [n for n in ARTIFACT_SCRIPTS if (scripts / n).is_file() or (scripts / n).is_symlink()]
    if "xt.py" not in names:
        raise PackError(f"thiếu xt.py ở {scripts}")
    absent = [n for n in ARTIFACT_SCRIPTS if n not in names]
    if strict and absent:
        raise PackError(f"thiếu module: {', '.join(absent)}")
    for pkg in PACKAGES:
        names.extend(_package_files(scripts, pkg, strict))
    out = [(n, _read(scripts / n)) for n in sorted(set(names))]
    if strict and not (scripts.parent / "VERSION").is_file():
        raise PackError(f"thiếu VERSION ở {scripts.parent}")
    if (scripts.parent / "VERSION").is_file():
        out.append(("VERSION", _read(scripts.parent / "VERSION")))
    table = scripts.parent / TABLE_MEMBER
    if strict and not table.is_file():
        raise PackError(f"thiếu {TABLE_MEMBER} ở {scripts.parent}")
    if table.is_file():
        out.append((TABLE_MEMBER, _read(table)))
    out.append(("__main__.py", MAIN))
    return sorted(out)


def build_bytes(scripts: Path, strict: bool = False) -> bytes:
    buf = io.BytesIO()
    buf.write(SHEBANG)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, data in entries(scripts, strict):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = FILE_MODE
            info.create_system = 3
            z.writestr(info, data)
    return buf.getvalue()


def build(scripts: Path, out: Path, strict: bool = False) -> str:
    """Ghi artefact ra `out` nguyên tử (tệp tạm cạnh đích rồi đổi tên; không ghi qua liên kết tượng trưng), chmod 755,
    trả `sha256` của nó."""
    if out.is_symlink():
        raise PackError(f"đích là liên kết tượng trưng: {out}")
    data = build_bytes(scripts, strict)
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=out.parent, prefix=f".{out.name}.", suffix=".tmp")  # tên không đoán được
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        tmp.chmod(0o755)
        os.replace(tmp, out)
    except BaseException:
        tmp.unlink(missing_ok=True)  # không để tệp tạm sót khi đích không ghi được
        raise
    return hashlib.sha256(data).hexdigest()


def _smoke_packages(data: bytes, scripts: Path) -> List[str]:
    """Chạy lệnh của từng gói từ bản sao các byte vừa kiểm, ngoài cây nguồn và site-packages."""
    errors = []
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory).resolve()
        archive = work / "xt.pyz"
        archive.write_bytes(data)
        (work / "input.txt").write_text("Tiếng Việt\n", encoding="utf-8")
        empty_bin = work / "bin"
        empty_bin.mkdir()
        env = {"CLAUDE_PROJECT_DIR": str(work), "PATH": str(empty_bin)}
        commands = {
            "xt_app": ["--framework", str(scripts.resolve().parent / "framework"), "app", "--smoke"],
            "xt_checks": ["static-check", "nfc", "input.txt", "--json"],
        }
        for pkg, args in commands.items():
            try:
                result = subprocess.run(
                    [sys.executable, "-I", "-S", str(archive), *args],
                    cwd=work,
                    env=env,
                    timeout=60,
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                )
            except subprocess.TimeoutExpired:
                errors.append(f"{pkg}: lệnh kiểm quá hạn")
                continue
            except OSError as exc:
                errors.append(f"{pkg}: không chạy được lệnh kiểm: {exc}")
                continue
            if result.returncode:
                detail = (result.stderr or result.stdout).strip()
                errors.append(f"{pkg}: lệnh kiểm thoát mã {result.returncode} {detail}".rstrip())
    return errors


def unclassified(scripts: Path) -> List[str]:
    """Đối chiếu cây `scripts/` với phân loại của bộ dựng: mô-đun `xt*.py` hoặc gói (thư mục có `__init__.py`) chưa xếp vào
    artefact (`ARTIFACT_SCRIPTS`, `PACKAGES`) hay vào repo khung (`REPO_ONLY_*`), và tên đã xếp mà không còn trong cây.
    Rỗng là cây khớp phân loại."""
    known = {*ARTIFACT_SCRIPTS, *REPO_ONLY_SCRIPTS, *PACKAGES, *REPO_ONLY_PACKAGES}
    found = {p.name for p in scripts.glob("xt*.py")} | {p.parent.name for p in scripts.glob("*/__init__.py")}
    return [f"chưa xếp loại: {n}" for n in sorted(found - known)] + [
        f"đã xếp loại nhưng không còn trong cây: {n}" for n in sorted(known - found)
    ]


def _first_diff(a: bytes, b: bytes) -> int:
    """Offset byte đầu tiên khác nhau; một chuỗi là tiền tố của chuỗi kia thì là độ dài chuỗi ngắn hơn."""
    lo, hi = 0, min(len(a), len(b))
    while lo < hi:
        mid = (lo + hi) // 2
        if a[lo : mid + 1] == b[lo : mid + 1]:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _byte_at(data: bytes, offset: int) -> str:
    return f"0x{data[offset]:02x}" if offset < len(data) else "hết"


def _member_diffs(ia: zipfile.ZipInfo, da: bytes, ib: zipfile.ZipInfo, db: bytes) -> List[str]:
    out = [
        f"{f}: {getattr(ia, f)!r} so với {getattr(ib, f)!r}" for f in MEMBER_FIELDS if getattr(ia, f) != getattr(ib, f)
    ]
    if da != db:
        at = _first_diff(da, db)
        out.append(
            f"byte khác đầu tiên ở offset {at} ({_byte_at(da, at)} so với {_byte_at(db, at)}), "
            f"kích thước {len(da)} so với {len(db)}"
        )
    return out


def _name_diffs(names_a: List[str], names_b: List[str], label_a: str, label_b: str) -> List[str]:
    sa, sb = set(names_a), set(names_b)
    out = []
    for names, label in ((sa - sb, label_a), (sb - sa, label_b)):
        if names:
            out.append(f"thành viên chỉ có ở {label}: {', '.join(sorted(names))}")
    for dup, label in ((names_a, label_a), (names_b, label_b)):
        if len(dup) != len(set(dup)):
            out.append(f"thành viên trùng tên ở {label}")
    ordered_a = [n for n in names_a if n in sb]
    ordered_b = [n for n in names_b if n in sa]
    at = next((i for i, (x, y) in enumerate(zip(ordered_a, ordered_b)) if x != y), None)
    if at is not None:
        out.append(f"thứ tự thành viên khác: vị trí {at} là {ordered_a[at]} so với {ordered_b[at]}")
    return out


class DiagnoseTooLarge(Exception):
    """Kích thước khai báo hay số byte giải nén thật vượt `MAX_DIAG_BYTES`, hoặc kiểu nén không đọc có giới hạn: dừng."""


def _check_declared(infos: Dict[str, zipfile.ZipInfo], other: Dict[str, zipfile.ZipInfo], label: str) -> None:
    """Kích thước khai báo ở mục lục trung tâm (chưa giải nén gì) của các thành viên chung; quá trần thì từ chối."""
    total = sum(i.file_size for name, i in infos.items() if name in other)
    if total > MAX_DIAG_BYTES:
        raise DiagnoseTooLarge(
            f"kích thước khai báo của {label} là {total} byte, vượt trần {MAX_DIAG_BYTES}: không giải nén"
        )


def _read_member(z: zipfile.ZipFile, info: zipfile.ZipInfo, budget: List[int], label: str) -> bytes:
    """Đọc một thành viên với trần cộng dồn `budget[0]` byte đã giải nén của cả artefact (AUD-HAR-1048).

    `file_size` ở mục lục chỉ là lời khai: zip khai nhỏ mà nén thật hàng trăm MiB thì `ZipFile.read` vẫn giải nén hết rồi
    mới cắt. Chỉ đọc `ZIP_STORED` (định dạng artefact) và `ZIP_DEFLATED` (zlib giải nén có `max_length`, mỗi lần đọc ra
    tối đa một khúc); bzip2/lzma/zstd giải nén cả khối không giới hạn đầu ra nên từ chối, không giải nén."""
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise DiagnoseTooLarge(
            f"thành viên {info.filename} của {label} nén kiểu {info.compress_type} (chỉ đọc 0/8): không giải nén"
        )
    parts: List[bytes] = []
    with z.open(info) as fp:
        while chunk := fp.read(DIAG_CHUNK):
            budget[0] -= len(chunk)
            if budget[0] < 0:
                raise DiagnoseTooLarge(f"nội dung giải nén của {label} vượt trần {MAX_DIAG_BYTES}: dừng giải nén")
            parts.append(chunk)
    return b"".join(parts)


def _diagnose_members(a: bytes, b: bytes, label_a: str, label_b: str) -> List[str]:
    with zipfile.ZipFile(io.BytesIO(a)) as za, zipfile.ZipFile(io.BytesIO(b)) as zb:
        infos_a = {i.filename: i for i in za.infolist()}
        infos_b = {i.filename: i for i in zb.infolist()}
        _check_declared(infos_a, infos_b, label_a)
        _check_declared(infos_b, infos_a, label_b)
        out = _name_diffs([i.filename for i in za.infolist()], [i.filename for i in zb.infolist()], label_a, label_b)
        differing = []
        budget_a, budget_b = [MAX_DIAG_BYTES], [MAX_DIAG_BYTES]
        for name in (n for n in infos_a if n in infos_b):
            da = _read_member(za, infos_a[name], budget_a, label_a)
            found = _member_diffs(infos_a[name], da, infos_b[name], _read_member(zb, infos_b[name], budget_b, label_b))
            if found:
                differing.append((name, found))
    if differing:
        out.extend(f"thành viên {differing[0][0]}: {line}" for line in differing[0][1])
        if len(differing) > 1:
            out.append(f"còn {len(differing) - 1} thành viên khác cũng lệch (không liệt kê)")
    return out or [
        "tên, thứ tự, trường và nội dung mọi thành viên giống nhau: lệch ở tiền tố, mục lục trung tâm hay chú thích"
    ]


def diagnose(a: bytes, b: bytes, label_a: str = "A", label_b: str = "B") -> List[str]:
    """Giải thích vì sao hai artefact khác byte; rỗng là giống hệt. Dòng đầu: offset byte khác đầu tiên của cả tệp; tiếp theo
    là thành viên thừa/thiếu/trùng tên/đổi thứ tự, rồi trường ZipInfo và byte khác đầu tiên của thành viên lệch đầu tiên."""
    if a == b:
        return []
    at = _first_diff(a, b)
    head = f"byte khác đầu tiên của cả tệp ở offset {at} (độ dài {len(a)} so với {len(b)}; {label_a} so với {label_b})"
    try:
        return [head, *_diagnose_members(a, b, label_a, label_b)]
    except ZIP_ERRORS + (DiagnoseTooLarge,) as exc:
        return [head, f"không đọc được ZIP để so từng thành viên: {exc}"]


def verify(artifact: Path, scripts: Path, sha256: Optional[str] = None) -> List[str]:
    """So byte và ghim với bản dựng từ nguồn trước khi chạy lệnh kiểm của từng gói; rỗng là đạt.
    Ghim đã khai (kể cả chuỗi rỗng) mà không đúng dạng 64 hex là lỗi dùng sai."""
    if sha256 is not None and not SHA256_RE.fullmatch(sha256.lower()):
        raise PackError("ghim sha256 phải là 64 ký tự hex")
    data = artifact.read_bytes()
    errors: List[str] = []
    if sha256 is not None and hashlib.sha256(data).hexdigest() != sha256.lower():
        errors.append("sha256 không khớp giá trị ghim")
    expected = build_bytes(scripts)
    if data != expected:
        errors.append("nội dung không khớp bản dựng tất định từ nguồn")
        errors.extend(f"  {line}" for line in diagnose(data, expected, "artefact", "nguồn"))
    return errors or _smoke_packages(data, scripts)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="ví dụ:\n  python3 scripts/xt_pack.py build --out dist/xt.pyz --strict\n"
        "  python3 scripts/xt_pack.py verify dist/xt.pyz\n\n"
        "Dựng artefact .pyz tất định của khung (ADR-0097)",
    )
    ap.add_argument("--scripts", type=Path, default=Path(__file__).resolve().parent, help="thư mục chứa xt.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="dựng artefact")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--strict", action="store_true", help="đòi đủ module, gói và VERSION (bản phát hành)")
    v = sub.add_parser("verify", help="đối chiếu artefact với nguồn rồi chạy lệnh kiểm từng gói")
    v.add_argument("artifact", type=Path)
    v.add_argument("--sha256", default=None)
    c = sub.add_parser("compare", help="so hai artefact và chẩn đoán thành viên ZIP khác nhau")
    c.add_argument("first", type=Path)
    c.add_argument("second", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "build":
            print(build(args.scripts, args.out, args.strict))
            return 0
        if args.cmd == "compare":
            errors = diagnose(args.first.read_bytes(), args.second.read_bytes(), str(args.first), str(args.second))
            if not errors:
                print("✓ giống từng byte")
        else:
            errors = verify(args.artifact, args.scripts, args.sha256)
    except (PackError, OSError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    for err in errors:
        print(f"✗ {err}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
