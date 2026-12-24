"""Hai cách đặt công cụ của khung ở dự án đích (ADR-0193), dùng bởi `install.py --layout`.

`tree`: từng tệp mã ở `.xtemplates/scripts/`. `artifact`: mã nằm trong một tệp `xt.pyz` do `xt_pack` dựng, `xt.py` là tệp khởi
động ghim băm (`xt_launcher.py`). Manifest ghi layout và băm mọi tệp công cụ ở khoá `tool`; đổi layout chỉ xoá tệp còn đúng
băm. Mô-đun này chỉ có ở repo khung."""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
from types import ModuleType
from typing import Any

import xt_pack

TREE, ARTIFACT = "tree", "artifact"
LAYOUTS = (TREE, ARTIFACT)
KEY = "tool"
SCRIPTS = ".xtemplates/scripts"
PACKED = "xt.pyz"
LAUNCHER = Path(__file__).with_name("xt_launcher.py")
PIN_LINE = '\nSHA256 = ""\n'
# Tệp mà hook, adapter của host, CI mẫu hay tài liệu của khung chạy thẳng bằng đường dẫn, cùng mô-đun chúng nhập (trừ `xt`,
# do tệp khởi động đưa từ artefact). `tests/test_artifact_layout.py` dò lại các nơi gọi đó và đỏ khi danh sách thiếu.
ON_DISK = (
    "xt_adapter.py",
    "xt_flow.py",
    "xt_guard_pin.py",
    "xt_progress.py",
    "xt_cost_ingest.py",
    "xt_slice.py",
    "xt_slots.py",
)
PLAIN = ("dev-task.sh", "check-links.py", "xt-perm-setup.sh")  # chưa bao giờ nằm trong artefact
STATIC = "app"  # giao diện tĩnh của `xt.py app`, máy chủ đọc từ đĩa


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _seen(installer: ModuleType, path: Path) -> str | None:
    """Băm của tệp thường; không có gì ở đó → rỗng; thư mục, liên kết hay nằm dưới liên kết → None: không phải tệp khung đặt."""
    if not os.path.lexists(path):
        return ""
    real = path.is_file() and not path.is_symlink() and not installer.parent_symlink(path)
    return _digest(path.read_bytes()) if real else None


def _files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def in_artifact_only(name: str) -> bool:
    """Tệp hay gói mà layout `artifact` không đặt trên đĩa."""
    return name in xt_pack.PACKAGES or (name in xt_pack.ARTIFACT_SCRIPTS and name not in (*ON_DISK, "xt.py"))


def packed(src: Path) -> tuple[bytes, bytes]:
    """(artefact, tệp khởi động đã điền băm của nó) dựng từ `scripts/` của khung nguồn."""
    data = xt_pack.build_bytes(src / "scripts")
    text = LAUNCHER.read_text(encoding="utf-8")
    if text.count(PIN_LINE) != 1:
        raise xt_pack.PackError(f"{LAUNCHER}: không thấy đúng một dòng ghim băm")
    return data, text.replace(PIN_LINE, f'\nSHA256 = "{_digest(data)}"\n').encode("utf-8")


def expected(src: Path, layout: str) -> dict[str, str]:
    """Đường dẫn trong dự án → băm của mọi tệp công cụ mà khung nguồn này đặt theo `layout`."""
    scripts = src / "scripts"
    names = [n for n in (*PLAIN, *xt_pack.ARTIFACT_SCRIPTS) if (scripts / n).is_file()]
    found = {n: _digest((scripts / n).read_bytes()) for n in names}
    for folder in (STATIC, *xt_pack.PACKAGES):
        found |= {p.relative_to(scripts).as_posix(): _digest(p.read_bytes()) for p in _files(scripts / folder)}
    if layout == ARTIFACT:
        data, launcher = packed(src)
        found = {n: digest for n, digest in found.items() if not in_artifact_only(n.partition("/")[0])}
        found |= {PACKED: _digest(data), "xt.py": _digest(launcher)}
    return {f"{SCRIPTS}/{name}": digest for name, digest in found.items()}


def _record(installer: ModuleType, target: Path) -> tuple[str, dict[str, str]]:
    """(layout, băm từng tệp) theo manifest; bản cài cũ hay manifest hỏng → layout nhìn trên đĩa và không có băm."""
    doc = installer.load_manifest_doc(target).get(KEY)
    doc = doc if isinstance(doc, dict) else {}
    layout = doc.get("layout")
    if layout not in LAYOUTS:
        layout = ARTIFACT if (target / SCRIPTS / PACKED).is_file() else TREE
    files = doc.get("files")
    rows = files.items() if isinstance(files, dict) else ()
    return layout, {rel: installer.manifest_hash(v) for rel, v in rows if isinstance(v, str) and _inside(rel)}


def _inside(rel: str) -> bool:
    return rel.startswith(f"{SCRIPTS}/") and ".." not in Path(rel).parts


def chosen(installer: ModuleType, target: Path, requested: str | None) -> str:
    """Layout của lần cài này: cờ, không có cờ thì giữ layout đang dùng."""
    return requested or _record(installer, target)[0]


def problem(installer: ModuleType, target: Path, requested: str | None) -> str | None:
    """Lý do không đặt được công cụ theo layout đã chọn, hỏi trước khi ghi bất cứ gì. Đổi layout sẽ xoá tệp nên mọi tệp công cụ
    phải còn đúng băm lúc cài, hoặc đúng bản sắp cài (lần đổi trước bị đứt giữa chừng)."""
    layout = chosen(installer, target, requested)
    now, files = _record(installer, target)
    try:
        after = expected(installer.SRC, layout) if layout == ARTIFACT or layout != now else {}
        if layout == now:
            return None
        before = expected(installer.SRC, now)
    except xt_pack.PackError as exc:
        return f"✗ --layout {layout}: không dựng được {PACKED}: {exc}"
    known = files or before
    edited = [
        rel
        for rel, digest in sorted(known.items())
        if _seen(installer, target / rel) not in ("", digest, before.get(rel, digest), after.get(rel, digest))
    ]
    if not edited:
        return None
    hint = (
        "đưa chúng về bản đã cài (`git checkout -- <tệp>`)"
        if files
        else "bản cài này chưa ghi băm: chạy lại install.py không kèm --layout để nâng trước (lần đó ghi đè các tệp này)"
    )
    return (
        f"✗ --layout {layout}: {len(edited)} tệp công cụ khác bản khung đã cài nên không xoá và chưa ghi gì: "
        f"{', '.join(edited)} — {hint}, rồi đổi layout"
    )


def arrange(
    installer: ModuleType, layout: str, staged: list[Path], packages: list[Path]
) -> tuple[list[Path], list[Path]]:
    """Bộ tệp và gói sẽ đặt vào dự án, từ bản chép đủ trong thư mục chờ. `xt.py` đứng cuối: nó đổi thì layout mới có hiệu lực."""
    if layout == TREE:
        return staged, packages
    data, launcher = packed(installer.SRC)
    entry = staged[-1]
    entry.write_bytes(launcher)
    archive = entry.with_name(PACKED)
    archive.write_bytes(data)
    kept = [path for path in staged[:-1] if not in_artifact_only(path.name)]
    return [*kept, archive, entry], [path for path in packages if not in_artifact_only(path.name)]


def settle(installer: ModuleType, target: Path, layout: str, names: list[str]) -> None:
    """Sau khi đặt `names`: xoá tệp công cụ của lần cài trước không còn dùng (chỉ tệp còn đúng băm) rồi ghi manifest."""
    now, files = _record(installer, target)
    scripts = target / SCRIPTS
    shipped = [scripts / name for name in names if (scripts / name).is_file()]
    shipped += [p for name in names for p in _files(scripts / name)]
    record = {p.relative_to(target).as_posix(): installer.hash_label(_digest(p.read_bytes())) for p in shipped}
    if files:
        source = expected(installer.SRC, now) if now != layout else {}
    else:  # chưa ghi băm thì cũng không chắc layout cũ: lần đổi trước có thể đứt sau khi đã đặt `xt.pyz`
        source = expected(installer.SRC, TREE)
        source |= expected(installer.SRC, ARTIFACT) if (scripts / PACKED).is_file() else {}
    for rel, digest in sorted((files or source).items()):
        if rel not in record and _seen(installer, target / rel) in (digest, source.get(rel, digest)):
            (target / rel).unlink()
            _prune(target / rel, scripts)
    left = [name for name in xt_pack.PACKAGES if layout == ARTIFACT and (scripts / name).exists()]
    if left:
        installer.log(f"  ⚠ {SCRIPTS}/ còn tệp không phải của khung ở {', '.join(left)}, giữ nguyên — thừa thì xoá tay")
    tool: dict[str, Any] = {"layout": layout, "files": record}
    if installer.load_manifest_doc(target).get(KEY) != tool:
        installer.update_manifest_doc(target, **{KEY: tool})


def _prune(path: Path, scripts: Path) -> None:
    """Dọn bytecode của tệp vừa xoá và thư mục đã rỗng, không đi lên quá `scripts/`."""
    folder = path.parent
    shutil.rmtree(folder / "__pycache__", ignore_errors=True)
    while folder != scripts and not any(folder.iterdir()):
        folder.rmdir()
        folder = folder.parent
