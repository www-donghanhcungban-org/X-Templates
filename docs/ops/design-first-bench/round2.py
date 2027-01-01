"""Công cụ cho vòng 2 của phép đo Design-First (lát 7, D-877, D-878): chuẩn bị thư mục cặp, đo dấu chân mã.

Dùng:
  python3 -I round2.py prepare <thư mục chạy> <mã cặp> <thư mục đề, ví dụ holdout/saas-warehouse-returns>
  python3 -I round2.py snapshot <thư mục bản dựng> <thư mục đích>
  python3 -I round2.py measure <thư mục bản dựng> [--before <ảnh chụp trước yêu cầu đổi>]

`prepare` tạo `<chạy>/<cặp>/a` và `<chạy>/<cặp>/b`. Cả hai có `brief.md` và `sample-data.json`; riêng `b` có thêm
`reference/` chỉ đọc gồm tài liệu phương pháp và bộ giả lập biên mạng của khung (nhánh B′ đi theo phương pháp của khung; lời giao có hai chỉ dẫn lệch, xem DESIGN-FIRST-BENCH.md mục 10).
`measure` đếm dòng mã sản phẩm (loại tài liệu, kiểm thử, ảnh, prototype) và tệp giả lập nằm trên đường chạy thật (E4);
có `--before` thì thêm số dòng thêm/bớt so với ảnh chụp, để đo chi phí yêu cầu đổi giữa chừng (E3).
"""

from __future__ import annotations

import difflib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "design_first"
METHOD_DOC = REPO / "framework" / "06-design-ux" / "design-first-prototype-workflow.md"
KIT_DIR = REPO / "framework" / "templates" / "prototype-kit"
KIT_FILES = ("mock-edge.js", "README.md")
INPUTS = ("brief.md", "sample-data.json")
NOT_PRODUCT = (
    "brief.md",
    "sample-data.json",
    "change-request.md",
    "reference",
    "blind",
    "capture",
    "package-lock.json",
    "package.json",
)
CODE_SUFFIXES = (".js", ".mjs", ".css", ".html", ".json")
MOCK_RE = re.compile(r"(^|/)_?(prototype|mock)", re.IGNORECASE)
HANDLERS_RE = re.compile(r"(^|/)handlers?\.", re.IGNORECASE)
# Chuỗi (nhóm 1) hoặc chú thích: đọc chung một lượt để `//` trong chuỗi không bị coi là chú thích.
TOKEN_RE = re.compile(r"""('(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", re.DOTALL)
STATIC_RE = re.compile(r"""static\(\s*(?:[\w.]+\(\s*__dirname\s*,\s*)?['"`]([^'"`]+)['"`]""")


def load_blind() -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location("bench_blind", HERE / "blind.py")
    if spec is None or spec.loader is None:
        raise ImportError("không nạp được blind.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_only(path: Path) -> None:
    path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)


def prepare(run: Path, pair: str, task_dir: str) -> dict[str, Any]:
    source = FIXTURES / task_dir
    for name in INPUTS:
        if not (source / name).is_file():
            raise FileNotFoundError(f"đề thiếu {name}: {source}")
    root = run / pair
    arms: dict[str, Path] = {}
    for arm in ("a", "b"):
        target = root / arm
        target.mkdir(parents=True, exist_ok=False)
        for name in INPUTS:
            shutil.copy2(source / name, target / name)
        arms[arm] = target
    reference = arms["b"] / "reference"
    reference.mkdir()
    shutil.copy2(METHOD_DOC, reference / METHOD_DOC.name)
    for name in KIT_FILES:
        shutil.copy2(KIT_DIR / name, reference / name)
    for item in reference.iterdir():
        read_only(item)
    reference.chmod(stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)
    return {"pair": pair, "task": task_dir, "dirs": {k: str(v) for k, v in arms.items()}}


def is_product_file(rel: Path, blind: Any) -> bool:
    """Mã sản phẩm là mã trong đúng phần bản mù cho qua (`server.js`, `public/`, `lib/`, `src/`), không tính tệp kiểm thử."""
    if rel.suffix not in CODE_SUFFIXES:
        return False
    parts = rel.parts
    if not blind.root_allowed(parts[0]) or any(part in NOT_PRODUCT for part in parts):
        return False
    return not blind.ignore(str(rel.parent), [parts[-1]])


def product_files(build: Path) -> list[Path]:
    blind = load_blind()
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(build):
        base = Path(dirpath)
        dirnames[:] = [d for d in dirnames if d not in blind.ignore(dirpath, dirnames) and d not in NOT_PRODUCT]
        for name in filenames:
            rel = (base / name).relative_to(build)
            if is_product_file(rel, blind):
                found.append(rel)
    return sorted(found)


def count_lines(path: Path) -> int:
    return len(path.read_text(encoding="utf-8", errors="replace").splitlines())


def string_literals(text: str) -> list[str]:
    """Chuỗi không chứa khoảng trắng (dáng đường dẫn) trong mã, đã bỏ chú thích (AUD-TEST-1051)."""
    return [m[1][1:-1] for m in TOKEN_RE.finditer(text) if m[1] and not re.search(r"\s", m[1])]


def resolve_load(build: Path, base: Path, target: str) -> Path | None:
    """Tệp mà `require`/`import` tương đối trỏ tới, nếu nằm trong bản dựng."""
    stem = (base / target).resolve()
    for candidate in (stem, *(stem.with_name(stem.name + s) for s in CODE_SUFFIXES), stem / "index.js"):
        if candidate.is_file() and candidate.is_relative_to(build.resolve()):
            return candidate
    return None


def server_references(build: Path) -> tuple[set[str], set[str]]:
    """(tên đoạn đường dẫn được nhắc, thư mục phục vụ tĩnh) từ `server.js` và mọi mô-đun nó nạp (AUD-TEST-1050).

    Phép kiểm tĩnh: không thấy đường dẫn ghép lúc chạy hay `import()` với biến.
    """
    names: set[str] = set()
    served = {"public"}
    todo = [(build / "server.js").resolve()]
    seen: set[Path] = set()
    while todo:
        current = todo.pop()
        if current in seen or not current.is_file() or "node_modules" in current.parts:
            continue
        seen.add(current)
        text = current.read_text(encoding="utf-8", errors="replace")
        served.update(os.path.normpath(folder) for folder in STATIC_RE.findall(text))
        for literal in string_literals(text):
            names.update(part for part in literal.split("/") if part not in ("", ".", ".."))
            if literal.startswith(("./", "../")):
                found = resolve_load(build, current.parent, literal)
                if found is not None:
                    todo.append(found)
    return names, served


def mock_on_real_path(build: Path) -> list[str]:
    """Tệp giả lập chưa cô lập: nằm trong thư mục được phục vụ thật hoặc được máy chủ nạp tới.

    Quét cả tệp mà phép đếm dòng bỏ qua (`prototype*.js`...), vì chính chúng là thứ cần tìm.
    """
    names, served = server_references(build)
    hits = []
    for dirpath, dirnames, filenames in os.walk(build):
        dirnames[:] = [d for d in dirnames if d not in ("node_modules", "reference", "blind")]
        for name in filenames:
            rel = (Path(dirpath) / name).relative_to(build)
            posix = rel.as_posix()
            if rel.suffix in CODE_SUFFIXES and is_unisolated(rel, names, served):
                hits.append(posix)
    return sorted(hits)


def is_unisolated(rel: Path, names: set[str], served: set[str]) -> bool:
    """Tệp giả lập hoặc `handlers` nằm trong thư mục phục vụ tĩnh, hay tệp/thư mục giả lập được máy chủ nhắc tới."""
    posix = rel.as_posix()
    in_served = any(posix.startswith(folder + "/") for folder in served)
    if in_served and (MOCK_RE.search(posix) or HANDLERS_RE.search(posix)):
        return True
    if not MOCK_RE.search(posix):
        return False
    folders = {part for part in rel.parts[:-1] if MOCK_RE.match(part)}
    stem_named = bool(MOCK_RE.match(rel.stem)) and rel.stem in names
    return rel.name in names or stem_named or bool(folders & names)


def diff_counts(before: Path, after: Path, files: list[Path]) -> dict[str, int]:
    added = removed = 0
    for rel in files:
        new = after / rel
        old = before / rel
        old_lines = old.read_text(encoding="utf-8", errors="replace").splitlines() if old.is_file() else []
        new_lines = new.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in difflib.unified_diff(old_lines, new_lines, lineterm="", n=0):
            if line.startswith("+") and not line.startswith("+++"):
                added += 1
            elif line.startswith("-") and not line.startswith("---"):
                removed += 1
    for rel in product_files(before):
        if not (after / rel).is_file():
            removed += count_lines(before / rel)
    return {"added": added, "removed": removed}


def measure(build: Path, before: Path | None) -> dict[str, Any]:
    files = product_files(build)
    result: dict[str, Any] = {
        "files": len(files),
        "product_lines": sum(count_lines(build / rel) for rel in files),
        "mock_on_real_path": mock_on_real_path(build),
    }
    if before is not None:
        result["change"] = diff_counts(before, build, files)
    return result


def snapshot(build: Path, dest: Path) -> int:
    blind = load_blind()
    shutil.copytree(build, dest, ignore=blind.ignore)
    return len(product_files(dest))


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "prepare" and len(argv) == 5:
        print(json.dumps(prepare(Path(argv[2]), argv[3], argv[4]), ensure_ascii=False, indent=2))
        return 0
    if cmd == "snapshot" and len(argv) == 4:
        print(json.dumps({"files": snapshot(Path(argv[2]), Path(argv[3]))}))
        return 0
    if cmd == "measure" and len(argv) in (3, 5):
        before = Path(argv[4]) if len(argv) == 5 and argv[3] == "--before" else None
        print(json.dumps(measure(Path(argv[2]), before), ensure_ascii=False, indent=2))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
