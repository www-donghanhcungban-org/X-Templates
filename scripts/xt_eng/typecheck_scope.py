"""Đối chiếu tệp production với phạm vi mypy strict, coverage và manifest cài/đóng gói (T-5405, DE-I11,
SPEC-deterministic-engineering, lớp cấu trúc mã). Chỉ stdlib, chỉ dùng trong repo khung, chỉ báo cáo (D-800): `report`
luôn exit 0 kể cả khi có phát hiện; exit 2 khi không đọc được cấu hình nguồn (T-5423 mới nối cổng).

Tập tệp là mọi `.py` dưới `scripts/` và `.claude/hooks/` (`import_graph.collect`, dùng lại, không dựng parser thứ hai).
Mỗi tệp được phân loại, kèm lý do: `production` (mô-đun của khung, mặc định cài sang dự án đích), `public-entrypoint`
(lệnh người hoặc host gọi trực tiếp: bảng cố định, hoặc có khối `if __name__ == "__main__"`), `build-dev-only` (công cụ
của repo khung, không vào trình cài và `.pyz`: đúng `REPO_ONLY_SCRIPTS`/`REPO_ONLY_PACKAGES` của `xt_pack.py`, đọc bằng
AST, không chép tay). Bảng `FIXED` là danh sách ngoại lệ có lý do; tệp ngoài bảng và ngoài `REPO_ONLY_*` mặc định là
production phải cài.

Các phép đối chiếu (mỗi phát hiện: `check`, tệp, chi tiết):
- `typecheck`: tệp không nằm trong lệnh `typecheck` của `xt.yaml` (tệp hoặc thư mục liệt kê), lệnh thiếu `--strict`,
  mục liệt kê không còn tồn tại. Mọi loại tệp đều phải qua mypy strict. Chỉ đọc lệnh mypy: đường dẫn và `--strict` dừng
  ở toán tử shell đầu tiên (`&&`, `||`, `;`, `|`).
- `coverage`: tệp mà `.coveragerc` không đo: ngoài `source`, bị `omit`, ngoài `report.include`, hoặc thư mục trung gian
  thiếu `__init__.py` (coverage bỏ qua cả thư mục, tệp không bị đếm là chưa phủ). `source` chỉ nhận đường dẫn thư mục.
  Mẫu `omit`/`include` theo ngữ nghĩa glob của coverage (`*` không đi qua `/`); mẫu coverage từ chối → exit 2.
- `manifest-install` / `manifest-pack`: tệp phải cài/đóng gói (`ships` của phân loại) mà manifest không liệt kê. Manifest
  đọc bằng AST từ `install.py` (`optional_scripts`, bộ tên trong `install_framework`, `HARNESS_DIRS`) và `xt_pack.py`
  (`ARTIFACT_SCRIPTS`, `PACKAGES`), không nhập mô-đun. `.pyz` là tập con có chủ ý: chỉ tệp có `ships` chứa `pack` bị đòi.
- `dev-only-shipped`: tệp build/dev-only lại nằm trong manifest.
- `closure`: tệp trong manifest nhập tĩnh (cấp mô-đun) một tệp ngoài manifest cùng layout — hỏng lúc nạp. `closure-lazy`:
  cùng nhưng nhập trong hàm hoặc `importlib` với tên hằng — hỏng khi chạy tới tính năng đó. Nhập `optional` (try) và
  `typing` bỏ qua. Nạp theo đường tệp (`spec_from_file_location`) không thấy được.
- `stale-entry`: mục manifest trỏ tệp/thư mục không còn.

Ngoài phạm vi: `tests/`, `tests_e2e/`, `framework/templates/` (không thuộc hai gốc trên)."""

from __future__ import annotations

import argparse
import ast
import configparser
import functools
import json
import re
import shlex
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from xt_eng import import_graph as ig

SCHEMA: Final = 1
PRODUCTION: Final = "production"
ENTRYPOINT: Final = "public-entrypoint"
DEV_ONLY: Final = "build-dev-only"
INSTALL: Final = "install"
PACK: Final = "pack"
INSTALL_PY: Final = "scripts/install.py"
PACK_PY: Final = "scripts/xt_pack.py"
INSTALL_FUNC: Final = "install_framework"
YAML: Final = "xt.yaml"
COVERAGERC: Final = ".coveragerc"
HOOKS_DIR: Final = ".claude/hooks/"
REASON_MAIN: Final = "có khối __main__: chạy trực tiếp như lệnh"
REASON_DEFAULT: Final = "mô-đun của khung; mặc định cài sang dự án đích"
MYPY_VALUE_OPTIONS: Final = frozenset(
    {"--python-version", "--config-file", "--exclude", "--cache-dir", "-c", "-m", "-p"}
)
CLOSURE_CHECKS: Final = {ig.STATIC: "closure", ig.DEFERRED: "closure-lazy", ig.DYNAMIC: "closure-lazy"}
MAIN_TESTS: Final = frozenset({"__name__ == '__main__'", '__name__ == "__main__"'})

# path → (loại, lý do, layout phải chứa tệp). Ngoại lệ có chủ: ghi lý do để người sau biết vì sao không bị đòi.
FIXED: Final[Mapping[str, tuple[str, str, tuple[str, ...]]]] = {
    "scripts/xt.py": (ENTRYPOINT, "CLI chính của khung, vào cả dự án đích và .pyz", (INSTALL, PACK)),
    "scripts/xt_adapter.py": (ENTRYPOINT, "adapter hook cho host agent khác, host gọi trực tiếp", (INSTALL, PACK)),
    "scripts/check-links.py": (ENTRYPOINT, "kiểm liên kết, `xt.yaml` lint gọi ở dự án đích", (INSTALL,)),
    ".claude/hooks/guard.py": (
        ENTRYPOINT,
        "hook PreToolUse gọi trực tiếp; cài cùng thư mục hooks của harness",
        (INSTALL,),
    ),
    "scripts/install.py": (ENTRYPOINT, "trình cài chạy từ repo khung, không tự chép sang dự án đích", ()),
}
# Tệp/gói chỉ ở repo khung (`build-dev-only`) lấy từ `xt_pack.REPO_ONLY_SCRIPTS`/`REPO_ONLY_PACKAGES` (nhà duy nhất
# của danh sách, đọc bằng AST), không chép tay ở đây: thêm gói mới chỉ cần khai ở `xt_pack.py` (AUD-HAR-1041).
REPO_ONLY_NAMES: Final = ("REPO_ONLY_SCRIPTS", "REPO_ONLY_PACKAGES")
REASON_REPO_ONLY: Final = "chỉ ở repo khung (`xt_pack.REPO_ONLY_*`); không vào trình cài và .pyz"
SHELL_OPERATORS: Final = frozenset({"&&", "||", ";", "|", "&"})
# Token glob của coverage (`coverage.files.G2RX_TOKENS`, bản 7.x), thử lần lượt tại mỗi vị trí: `None` là mẫu coverage
# từ chối; `\g<0>` giữ nguyên; `*` không đi qua `/`, `**` và `/*` cuối mẫu thì có.
GLOB_TOKENS: Final = tuple(
    (re.compile(rx), sub)
    for rx, sub in (
        (r"\*\*\*+", None),
        (r"[^/]+\*\*+", None),
        (r"\*\*+[^/]+", None),
        (r"\*\*/\*\*", None),
        (r"^\*+/", "(?:.*/)?"),
        (r"/\*+$", "/.*"),
        (r"\*\*/", "(?:.*/)?"),
        (r"/", "/"),
        (r"\*", "[^/]*"),
        (r"\?", "[^/]"),
        (r"\[.*?\]", r"\g<0>"),
        (r"[a-zA-Z0-9_-]+", r"\g<0>"),
        (r"[\[\]]", None),
        (r"[\s\S]", r"\\\g<0>"),
    )
)


class ScopeError(ValueError):
    """Cấu hình nguồn (xt.yaml, .coveragerc, install.py, xt_pack.py) không đọc được hoặc sai dạng."""


@dataclass(frozen=True)
class Entry:
    path: str
    kind: str
    reason: str
    ships: tuple[str, ...]  # layout phải chứa tệp


@dataclass(frozen=True)
class Finding:
    check: str
    path: str
    detail: str


@dataclass(frozen=True)
class Scope:
    entries: tuple[Entry, ...]
    findings: tuple[Finding, ...]


@dataclass(frozen=True)
class Manifest:
    layout: str
    scripts: frozenset[str]  # tên tệp trực tiếp dưới scripts/
    packages: frozenset[str]  # thư mục dưới scripts/ chép nguyên
    hooks: bool  # cả thư mục .claude/hooks/

    def ships(self, path: str) -> bool:
        if path.startswith(HOOKS_DIR):
            return self.hooks
        parts = path.split("/")
        if parts[0] != "scripts":
            return False
        return parts[1] in (self.scripts if len(parts) == 2 else self.packages)


@dataclass(frozen=True)
class TypeScope:
    strict: bool
    paths: tuple[str, ...]


@dataclass(frozen=True)
class CovScope:
    sources: tuple[str, ...]
    omit: tuple[str, ...]
    include: tuple[str, ...]  # report.include
    namespace: bool


def has_main(tree: ast.Module | str) -> bool:
    if isinstance(tree, str):
        return False
    return any(isinstance(n, ast.If) and ast.unparse(n.test) in MAIN_TESTS for n in tree.body)


@functools.cache
def own_repo_only() -> Manifest:
    """`REPO_ONLY_*` của `xt_pack.py` cạnh công cụ này: mặc định của `classify` khi người gọi không truyền (vd
    `dead_code`, quét chính repo khung)."""
    return repo_only(Path(__file__).resolve().parent.parent.parent)


def classify(path: str, tree: ast.Module | str, only: Manifest | None = None) -> Entry:
    fixed = FIXED.get(path)
    if fixed:
        return Entry(path, *fixed)
    if (only or own_repo_only()).ships(path):
        return Entry(path, DEV_ONLY, REASON_REPO_ONLY, ())
    if has_main(tree):
        return Entry(path, ENTRYPOINT, REASON_MAIN, (INSTALL,))
    return Entry(path, PRODUCTION, REASON_DEFAULT, (INSTALL,))


def read_text(repo: Path, rel: str) -> str:
    try:
        return (repo / rel).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        raise ScopeError(f"không đọc được {rel} ({type(exc).__name__})") from exc


def parse_file(repo: Path, rel: str) -> ast.Module:
    text = read_text(repo, rel)
    try:
        return ast.parse(text, rel)
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ScopeError(f"không phân tích được {rel} ({type(exc).__name__})") from exc


def strings(value: object, what: str) -> tuple[str, ...]:
    if not isinstance(value, (tuple, list)) or not all(isinstance(v, str) for v in value):
        raise ScopeError(f"{what} phải là bộ chuỗi")
    return tuple(value)


def module_strings(tree: ast.Module, name: str, rel: str) -> tuple[str, ...]:
    """Bộ chuỗi hằng được gán cho `name` ở cấp mô-đun của `rel`."""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            try:
                value = ast.literal_eval(node.value)
            except ValueError as exc:
                raise ScopeError(f"{rel}: {name} không phải hằng ({type(exc).__name__})") from exc
            return strings(value, f"{rel}: {name}")
    raise ScopeError(f"{rel}: không thấy {name}")


def pack_manifest(repo: Path) -> Manifest:
    tree = parse_file(repo, PACK_PY)
    scripts = module_strings(tree, "ARTIFACT_SCRIPTS", PACK_PY)
    packages = module_strings(tree, "PACKAGES", PACK_PY)
    return Manifest(PACK, frozenset(scripts), frozenset(packages), False)


def repo_only(repo: Path) -> Manifest:
    """Tệp và gói chỉ ở repo khung: `REPO_ONLY_SCRIPTS`/`REPO_ONLY_PACKAGES` của `xt_pack.py` (không nhập mô-đun)."""
    tree = parse_file(repo, PACK_PY)
    scripts, packages = (module_strings(tree, name, PACK_PY) for name in REPO_ONLY_NAMES)
    return Manifest("repo-only", frozenset(scripts), frozenset(packages), False)


def local_tuples(func: ast.FunctionDef) -> dict[str, tuple[str, ...]]:
    """Biến cục bộ gán bộ chuỗi hằng trong hàm (vd `optional_scripts`)."""
    found: dict[str, tuple[str, ...]] = {}
    for node in ast.walk(func):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Tuple):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                continue
            for target in node.targets:
                if isinstance(target, ast.Name):
                    found[target.id] = strings(value, f"{INSTALL_PY}: {target.id}")
    return found


def expand(elts: Sequence[ast.expr], names: Mapping[str, tuple[str, ...]]) -> tuple[str, ...]:
    """Phần tử của bộ ở vòng lặp: chuỗi hằng, hoặc `*tên` của bộ cục bộ."""
    out: list[str] = []
    for elt in elts:
        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
            out.append(elt.value)
        elif isinstance(elt, ast.Starred) and isinstance(elt.value, ast.Name) and elt.value.id in names:
            out.extend(names[elt.value.id])
        else:
            raise ScopeError(f"{INSTALL_PY}: phần tử vòng lặp cài không phải hằng chuỗi")
    return tuple(out)


def install_loops(func: ast.FunctionDef) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(tệp script, thư mục gói) từ hai vòng `for … in (…)` của `install_framework`: vòng có `*tên` là tệp, vòng
    toàn chuỗi hằng với biến `name` là gói."""
    names = local_tuples(func)
    scripts: tuple[str, ...] | None = None
    packages: tuple[str, ...] | None = None
    for node in ast.walk(func):
        if not (isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple)):
            continue
        if any(isinstance(e, ast.Starred) for e in node.iter.elts):
            scripts = scripts or expand(node.iter.elts, names)
        elif isinstance(node.target, ast.Name) and node.target.id == "name":
            packages = packages or expand(node.iter.elts, names)
    if scripts is None or packages is None:
        raise ScopeError(f"{INSTALL_PY}: không thấy danh sách tệp/gói trong {INSTALL_FUNC}")
    return scripts, packages


def install_manifest(repo: Path) -> Manifest:
    tree = parse_file(repo, INSTALL_PY)
    funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == INSTALL_FUNC]
    if not funcs:
        raise ScopeError(f"{INSTALL_PY}: không thấy hàm {INSTALL_FUNC}")
    scripts, packages = install_loops(funcs[0])
    hooks = "hooks" in module_strings(tree, "HARNESS_DIRS", INSTALL_PY)
    return Manifest(INSTALL, frozenset(scripts), frozenset(packages), hooks)


def typecheck_scope(repo: Path) -> TypeScope:
    """Đường dẫn và cờ `--strict` của lệnh `typecheck:` (YAML phẳng `task: lệnh`)."""
    line = next((x for x in read_text(repo, YAML).splitlines() if x.startswith("typecheck:")), None)
    if line is None:
        raise ScopeError(f"{YAML}: không có lệnh typecheck")
    # `punctuation_chars` tách toán tử dính liền chữ (`x.py;`, `a&&b`) mà `shlex.split` để nguyên (AUD-HAR-1047)
    lexer = shlex.shlex(line.partition(":")[2], posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError as exc:
        raise ScopeError(f"{YAML}: lệnh typecheck sai cú pháp") from exc
    start = next((i for i, t in enumerate(tokens) if t == "mypy" or t.endswith("/mypy")), None)
    if start is None:
        raise ScopeError(f"{YAML}: lệnh typecheck không gọi mypy")
    # lệnh mypy dừng ở toán tử shell đầu tiên: phần sau (`&& ruff … --strict x`) không phải đối số mypy
    end = next((i for i in range(start + 1, len(tokens)) if tokens[i] in SHELL_OPERATORS), len(tokens))
    args = tokens[start + 1 : end]
    paths: list[str] = []
    skip = False
    for token in args:
        if skip or token.startswith("-"):
            skip = token in MYPY_VALUE_OPTIONS
            continue
        paths.append(token.removeprefix("./").rstrip("/"))
    return TypeScope("--strict" in args, tuple(paths))


def split_list(value: str) -> tuple[str, ...]:
    return tuple(x for part in value.splitlines() for x in (s.strip() for s in part.split(",")) if x)


def coverage_scope(repo: Path) -> CovScope:
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    text = read_text(repo, COVERAGERC)
    try:
        cp.read_string(text)
        namespace = cp.getboolean("run", "include_namespace_packages", fallback=False) or cp.getboolean(
            "report", "include_namespace_packages", fallback=False
        )
    except (configparser.Error, ValueError) as exc:
        raise ScopeError(f"{COVERAGERC}: không đọc được ({type(exc).__name__})") from exc
    return CovScope(
        tuple(s.removeprefix("./").rstrip("/") for s in split_list(cp.get("run", "source", fallback=""))),
        split_list(cp.get("run", "omit", fallback="")) + split_list(cp.get("report", "omit", fallback="")),
        split_list(cp.get("report", "include", fallback="")),
        namespace,
    )


def glob_regex(pattern: str) -> re.Pattern[str]:
    """Mẫu glob của `.coveragerc` → regex theo ngữ nghĩa coverage (`GLOB_TOKENS`); mẫu coverage từ chối → ScopeError."""
    pattern = pattern.removeprefix("./")
    if "/" not in pattern:
        pattern = f"**/{pattern}"  # mẫu không có `/` khớp tên tệp ở mọi nơi
    out: list[str] = []
    pos = 0
    while pos < len(pattern):
        match, sub = next((m, s) for rx, s in GLOB_TOKENS if (m := rx.match(pattern, pos)))
        if sub is None:
            raise ScopeError(f"{COVERAGERC}: mẫu glob không hợp lệ ({pattern!r})")
        out.append(match.expand(sub))
        pos = match.end()
    return re.compile("".join(out))


def glob_match(path: str, patterns: Iterable[str]) -> bool:
    """Khớp đúng ngữ nghĩa glob của coverage: `*` không đi qua `/` (`**` thì có), nên `report.include = scripts/*.py`
    không phủ `scripts/pkg/x.py`. Thử cả `path` và `/path` (mẫu bắt đầu bằng `*/` còn khớp đường dẫn tuyệt đối)."""
    return any(glob_regex(p).fullmatch(c) for p in patterns for c in (path, f"/{path}"))


def coverage_gap(repo: Path, path: str, cov: CovScope) -> str:
    """Lý do coverage không đo `path`; chuỗi rỗng khi có đo."""
    roots = [s for s in cov.sources if path.startswith(f"{s}/")]
    if not roots:
        return "ngoài `source` của .coveragerc"
    if glob_match(path, cov.omit):
        return "khớp `omit`"
    if cov.include and not glob_match(path, cov.include):
        return "ngoài `report.include`"
    if cov.namespace:
        return ""
    root = max(roots, key=len)
    parts = path[len(root) + 1 :].split("/")[:-1]
    for i in range(len(parts)):
        folder = "/".join([root, *parts[: i + 1]])
        if not (repo / folder / "__init__.py").is_file():
            return f"thư mục {folder} thiếu __init__.py nên coverage bỏ qua"
    return ""


def typecheck_findings(repo: Path, entries: Iterable[Entry], ts: TypeScope) -> list[Finding]:
    out: list[Finding] = []
    if not ts.strict:
        out.append(Finding("typecheck", YAML, "lệnh typecheck thiếu --strict"))
    out += [
        Finding("stale-entry", p, f"{YAML} typecheck liệt kê đường dẫn không tồn tại")
        for p in ts.paths
        if not (repo / p).exists()
    ]
    for e in entries:
        if not any(e.path == p or e.path.startswith(f"{p}/") for p in ts.paths):
            out.append(Finding("typecheck", e.path, f"không nằm trong lệnh typecheck ({e.kind})"))
    return out


def coverage_findings(repo: Path, entries: Iterable[Entry], cov: CovScope) -> list[Finding]:
    gaps = ((e, coverage_gap(repo, e.path, cov)) for e in entries)
    return [Finding("coverage", e.path, f"{why} ({e.kind})") for e, why in gaps if why]


def manifest_findings(repo: Path, entries: Iterable[Entry], manifests: Sequence[Manifest]) -> list[Finding]:
    out: list[Finding] = []
    for e in entries:
        for m in manifests:
            if m.layout in e.ships and not m.ships(e.path):
                out.append(
                    Finding(
                        f"manifest-{m.layout}",
                        e.path,
                        f"cần có ở layout {m.layout} ({e.kind}) nhưng manifest không liệt kê",
                    )
                )
            if e.kind == DEV_ONLY and m.ships(e.path):
                out.append(Finding("dev-only-shipped", e.path, f"{e.reason}, nhưng manifest {m.layout} có tệp này"))
    for m in manifests:
        out += [
            Finding("stale-entry", f"scripts/{n}", f"manifest {m.layout} liệt kê tệp không tồn tại")
            for n in sorted(m.scripts)
            if not (repo / "scripts" / n).is_file()
        ]
        out += [
            Finding("stale-entry", f"scripts/{n}", f"manifest {m.layout} liệt kê thư mục không tồn tại")
            for n in sorted(m.packages)
            if not (repo / "scripts" / n).is_dir()
        ]
    return out


def closure_findings(edges: Iterable[ig.Edge], manifests: Sequence[Manifest]) -> list[Finding]:
    groups: dict[tuple[str, str, str], set[str]] = {}
    for src, dst, kind in edges:
        check = CLOSURE_CHECKS.get(kind)
        for m in manifests:
            if check and m.ships(src) and not m.ships(dst):
                groups.setdefault((check, m.layout, dst), set()).add(src)
    return [
        Finding(check, dst, f"layout {layout}: được nhập bởi {', '.join(sorted(srcs))} nhưng manifest không liệt kê")
        for (check, layout, dst), srcs in groups.items()
    ]


def scan(repo: Path) -> Scope:
    """Phân loại mọi tệp và gom phát hiện của các phép đối chiếu; thiếu cấu hình nguồn → ScopeError."""
    parsed = ig.collect(repo)
    manifests = (install_manifest(repo), pack_manifest(repo))
    only = repo_only(repo)
    entries = tuple(classify(p, t, only) for p, t in sorted(parsed.items()))
    findings = [
        *typecheck_findings(repo, entries, typecheck_scope(repo)),
        *coverage_findings(repo, entries, coverage_scope(repo)),
        *manifest_findings(repo, entries, manifests),
        *closure_findings(ig.analyse(parsed).edges, manifests),
    ]
    return Scope(entries, tuple(sorted(set(findings), key=lambda f: (f.check, f.path, f.detail))))


def render(scope: Scope) -> str:
    kinds = {k: sum(e.kind == k for e in scope.entries) for k in (PRODUCTION, ENTRYPOINT, DEV_ONLY)}
    lines = [
        f"Đối chiếu phạm vi: {len(scope.entries)} tệp ({', '.join(f'{k} {n}' for k, n in kinds.items())}), "
        f"{len(scope.findings)} phát hiện (chế độ báo cáo, exit 0)"
    ]
    by_check: dict[str, list[Finding]] = {}
    for f in scope.findings:
        by_check.setdefault(f.check, []).append(f)
    for check, items in by_check.items():
        lines.append(f"{check} ({len(items)}):")
        lines += [f"  {f.path}: {f.detail}" for f in items]
    lines.append("Phân loại ngoài production mặc định:")
    lines += [f"  [{e.kind}] {e.path}: {e.reason}" for e in scope.entries if e.kind != PRODUCTION]
    return "\n".join(lines) + "\n"


def to_doc(scope: Scope) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "task": "T-5405",
        "entries": [
            {"path": e.path, "kind": e.kind, "reason": e.reason, "ships": list(e.ships)} for e in scope.entries
        ],
        "findings": [{"check": f.check, "path": f.path, "detail": f.detail} for f in scope.findings],
    }


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="xt_eng.typecheck_scope", description="Đối chiếu phạm vi typecheck/coverage/manifest (T-5405)."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("report", help="in phân loại và phát hiện (chỉ báo cáo)")
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--json", action="store_true", help="in JSON ổn định thay cho văn bản")
    args = ap.parse_args(argv)
    try:
        scope = scan(args.repo.resolve())
    except ScopeError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(to_doc(scope), ensure_ascii=False, indent=1) if args.json else render(scope),
        end="\n" if args.json else "",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
