"""`xt.py reuse-check` — giữ việc dùng lại component, token và mã chung bằng máy (T-5848, ADR-0191).

Có thư viện dùng chung chưa đủ: người viết (và agent) vẫn viết lại nếu không có gì chặn. Bộ kiểm đếm năm loại nợ theo
TỪNG TỆP rồi so với mốc đã commit; tệp nào tệ hơn mốc thì đỏ, tệp mới phải sạch, nợ cũ không chặn ai.

  RC-001 điều khiển HTML thô (`<button>`, `<table>`…) ngoài thư mục UI dùng chung
  RC-002 màu viết cứng (mã màu, lớp bảng màu Tailwind như `bg-zinc-800`) ngoài chỗ khai token
  RC-003 `style` viết thẳng trên phần tử (chỉ đặt biến CSS thì không tính)
  RC-004 số dòng vượt trần của một tệp giao diện
  RC-005 số dòng nằm trong khối trùng với nơi khác trong repo

Miễn một dòng: `reuse-ignore: RC-00N — <lý do>` ở dòng đó hoặc dòng liền trước; thiếu lý do thì không miễn.

Exit: 0 = không tệ hơn mốc (chưa có mốc thì chỉ báo cáo, trừ `--strict`) · 1 = có tệp tệ hơn mốc · 2 = lỗi dùng.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

BASELINE = ".xt-reuse.json"
SCHEMA = 1
WINDOW = 12  # số dòng có nghĩa liên tiếp giống nhau thì coi là một khối trùng
MIN_LINE = 7  # dòng ngắn hơn (`}`, `);`) không mang nghĩa, bỏ khỏi khối so trùng
MAX_LINES = 500
MAX_BYTES = 2_000_000
SHOWN = 5
MARKUP = frozenset({".tsx", ".jsx", ".vue", ".svelte"})
STYLED = MARKUP | {".css", ".scss"}
SOURCE = MARKUP | {".ts", ".js", ".mjs", ".py", ".cs", ".go", ".dart", ".kt", ".swift", ".rs"}
UI_HOME = ("*components/ui/*", "src/ui/*", "*/src/ui/*", "packages/ui/*", "packages/*-ui/*")
RULES = {
    "RC-001": "điều khiển HTML thô ngoài thư mục UI dùng chung",
    "RC-002": "màu viết cứng thay vì token",
    "RC-003": "style viết thẳng trên phần tử",
    "RC-004": "dòng vượt trần của một tệp giao diện",
    "RC-005": "dòng nằm trong khối trùng",
}
SKIP_RE = re.compile(
    r"(^|/)(\.xtemplates|\.claude|\.agents|\.codex|node_modules|dist|build|vendor|third_party|generated|coverage"
    r"|tests?|__tests__|e2e|tests_e2e|fixtures|migrations)/|\.(test|spec|stories|min|gen|d)\.\w+$|(^|/)test_[^/]*\.py$"
)
RAW_RE = re.compile(r"<(?:button|input|select|textarea|table|dialog)\b(?![^>]*type=[\"']hidden[\"'])")
PALETTE = (
    "slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple"
    "|fuchsia|pink|rose"
)
COLOR_RE = re.compile(
    r"(?<=[\"'`\[(,:\s])(?<!url\()#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])"
    r"|\b(?:rgba?|hsla?|oklch)\(\s*[\d.]"
    rf"|(?<![\w-])(?:bg|text|border|ring|fill|stroke|from|via|to|outline|divide|decoration|shadow|accent|caret)"
    rf"-(?:{PALETTE})-\d{{2,3}}\b"
)
LINK_RE = re.compile(r"(?:href|to)=[\"']#[^\"']*[\"']")
TOKEN_RE = re.compile(r"^\s*--[\w-]+\s*:")
STYLE_RE = re.compile(r"\bstyle=(?:\{\{(?!\s*[\"']--)|\"(?!\s*--))")
COMMENT_RE = re.compile(r"/\*.*?\*/|<!--.*?-->|(?:(?<=\s)|^)//[^\n]*", re.DOTALL | re.MULTILINE)
WAIVER_RE = re.compile(r"reuse-ignore:\s*(RC-00[1-3])\s*[—–-]+\s*\S")
NOISE = ("import ", "from ", "export * ", "//", "#", "*", "/*", "using ", "package ")

Counts = Dict[str, Dict[str, int]]


class ReuseError(Exception):
    """Lỗi dùng: mốc hỏng, thư mục hay nhánh gốc không đọc được."""


@dataclass
class Settings:
    ui_home: Sequence[str] = UI_HOME
    ignore: Sequence[str] = ()
    max_lines: int = MAX_LINES
    counts: Optional[Counts] = None
    notes: List[str] = field(default_factory=list)


@dataclass
class Report:
    counts: Counts = field(default_factory=lambda: {rule: {} for rule in RULES})
    where: Dict[Tuple[str, str], List[str]] = field(default_factory=dict)
    files: int = 0

    def add(self, rule: str, path: str, amount: int, places: List[str]) -> None:
        if amount:
            self.counts[rule][path] = amount
            self.where[rule, path] = places


# ---------------------------------------------------------------- mốc


def _strings(data: Dict[str, Any], key: str, default: Sequence[str]) -> Sequence[str]:
    value = data.get(key, default)
    if not isinstance(value, (list, tuple)) or not all(isinstance(item, str) for item in value):
        raise ReuseError(f"`{key}` ở mốc phải là danh sách chuỗi")
    return value


def _is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def parse_baseline(text: str) -> Settings:
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ReuseError(f"mốc không phải JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("counts"), dict):
        raise ReuseError(f"mốc cần `schema: {SCHEMA}` và `counts`")
    counts: Counts = {rule: {} for rule in RULES}
    for rule, files in data["counts"].items():
        if rule not in RULES or not isinstance(files, dict) or not all(map(_is_count, files.values())):
            raise ReuseError(f"`counts.{rule}` ở mốc không hợp lệ")
        counts[rule] = files
    limit = data.get("max_lines", MAX_LINES)
    if not _is_count(limit):
        raise ReuseError("`max_lines` ở mốc phải là số nguyên dương")
    return Settings(
        _strings(data, "ui_home", UI_HOME),
        _strings(data, "ignore", ()),
        limit,
        counts,
        list(_strings(data, "notes", ())),
    )


def dump_baseline(settings: Settings, counts: Counts) -> str:
    data = {
        "schema": SCHEMA,
        "ui_home": list(settings.ui_home),
        "ignore": list(settings.ignore),
        "max_lines": settings.max_lines,
        "notes": settings.notes,
        "counts": {rule: dict(sorted(files.items())) for rule, files in counts.items()},
    }
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def _git(root: Path, *args: str) -> "subprocess.CompletedProcess[bytes]":
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ReuseError(f"không chạy được git: {exc}") from exc


def load_settings(root: Path, name: str, against: Optional[str]) -> Settings:
    """Mốc ở cây làm việc; có `--against` thì lấy mốc của nhánh gốc, để PR không tự nới mốc của mình."""
    if against:
        if _git(root, "rev-parse", "--verify", "--quiet", f"{against}^{{commit}}").returncode:
            raise ReuseError(f"không thấy `{against}`; chạy `git fetch` trước")
        shown = _git(root, "show", f"{against}:./{name}")
        if shown.returncode == 0:
            return parse_baseline(shown.stdout.decode("utf-8", "replace"))
    path = root / name
    return parse_baseline(path.read_text(encoding="utf-8")) if path.is_file() else Settings()


# ---------------------------------------------------------------- đo


def _matches(path: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)


def list_files(root: Path, ignore: Sequence[str]) -> List[str]:
    done = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if done.returncode:
        raise ReuseError(f"`{root}` không phải repo git")
    names = sorted(set(done.stdout.decode("utf-8", "surrogateescape").split("\0")))
    wanted = SOURCE | STYLED
    return [n for n in names if Path(n).suffix in wanted and not SKIP_RE.search(n) and not _matches(n, ignore)]


def read_source(path: Path) -> Optional[str]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        return None
    return path.read_text(encoding="utf-8", errors="replace")


def _blank(match: "re.Match[str]") -> str:
    return "\n" * match.group().count("\n")


def _waived(raw: List[str], index: int, rule: str) -> bool:
    return any(rule in WAIVER_RE.findall(line) for line in raw[max(0, index - 1) : index + 1])


def _hits(rule: str, line: str) -> int:
    if rule == "RC-001":
        return len(RAW_RE.findall(line))
    if rule == "RC-003":
        return len(STYLE_RE.findall(line))
    return 0 if TOKEN_RE.match(line) else len(COLOR_RE.findall(LINK_RE.sub("", line)))


def scan_lines(path: str, text: str, settings: Settings, report: Report) -> None:
    suffix = Path(path).suffix
    if suffix not in STYLED:
        return
    raw, clean = text.split("\n"), COMMENT_RE.sub(_blank, text).split("\n")
    rules = ["RC-002"]
    if suffix in MARKUP:
        rules += ["RC-003"] if _matches(path, settings.ui_home) else ["RC-001", "RC-003"]
        over = len(raw) - settings.max_lines
        report.add("RC-004", path, max(0, over), [f"{len(raw)} dòng, trần {settings.max_lines}"])
    for rule in rules:
        found = [(n, _hits(rule, line)) for n, line in enumerate(clean)]
        kept = [(n, hits) for n, hits in found if hits and not _waived(raw, n, rule)]
        report.add(rule, path, sum(hits for _, hits in kept), [f"dòng {n + 1}: {raw[n].strip()[:90]}" for n, _ in kept])


def scan_duplicates(texts: Dict[str, str], report: Report) -> None:
    lines: Dict[str, List[Tuple[int, str]]] = {}
    seen: Dict[int, List[Tuple[str, int]]] = defaultdict(list)
    for path, text in texts.items():
        kept = [(n, line.strip()) for n, line in enumerate(text.split("\n"), 1)]
        lines[path] = [(n, line) for n, line in kept if len(line) >= MIN_LINE and not line.startswith(NOISE)]
        body = [line for _, line in lines[path]]
        for start in range(len(body) - WINDOW + 1):
            seen[hash(tuple(body[start : start + WINDOW]))].append((path, start))
    covered: Dict[str, set[int]] = defaultdict(set)
    partner: Dict[str, Counter[str]] = defaultdict(Counter)
    for spots in seen.values():
        for path, start in spots if len(spots) > 1 else ():
            others = [(p, s) for p, s in spots if p != path or abs(s - start) >= WINDOW]
            if others:
                covered[path].update(range(start, start + WINDOW))
                partner[path][f"{others[0][0]}:{lines[others[0][0]][others[0][1]][0]}"] += 1
    for path, indexes in covered.items():
        first = lines[path][min(indexes)][0]
        places = [f"từ dòng {first}, giống {other}" for other, _ in partner[path].most_common(SHOWN)]
        report.add("RC-005", path, len(indexes), places)


def measure(root: Path, settings: Settings) -> Report:
    report, texts = Report(), {}
    for name in list_files(root, settings.ignore):
        text = read_source(root / name)
        if text is None:
            continue
        report.files += 1
        scan_lines(name, text, settings, report)
        if Path(name).suffix in SOURCE:
            texts[name] = text
    scan_duplicates(texts, report)
    return report


# ---------------------------------------------------------------- so với mốc


def worse(old: Counts, new: Counts) -> List[Tuple[str, str, int, int]]:
    """Tệp tệ hơn mốc: (luật, tệp, mốc, nay). Tệp đổi tên giữ được mốc của tệp đã mất có nợ nhỏ nhất đủ chứa."""
    out = []
    for rule in RULES:
        gone = sorted(count for path, count in old[rule].items() if path not in new[rule])
        for path, count in sorted(new[rule].items()):
            before = old[rule].get(path, 0)
            if count <= before:
                continue
            heir = next((left for left in gone if left >= count), None) if not before else None
            if heir is None:
                out.append((rule, path, before, count))
            else:
                gone.remove(heir)
    return out


def tightened(old: Counts, new: Counts) -> Counts:
    """Mốc chỉ hạ: mỗi tệp lấy số nhỏ hơn giữa mốc và hiện tại."""
    return {
        rule: {path: min(count, old[rule].get(path, count)) for path, count in files.items()}
        for rule, files in new.items()
    }


def write_baseline(path: Path, settings: Settings, report: Report, reason: Optional[str]) -> int:
    old = settings.counts
    risen = worse(old, report.counts) if old is not None else []
    if risen and not (reason or "").strip():
        print(f"reuse-check: {len(risen)} tệp tệ hơn mốc nên không ghi. Sửa, hoặc nêu lý do bằng `--accept-worse`.")
        return show_worse(risen, report)
    if risen:
        settings.notes.append(f"nới {len(risen)} tệp: {str(reason).strip()}")
    counts = report.counts if old is None or risen else tightened(old, report.counts)
    path.write_text(dump_baseline(settings, counts), encoding="utf-8")
    print(f"reuse-check: đã ghi mốc {path.name} — {summary(counts)}")
    return 0


# ---------------------------------------------------------------- CLI


def summary(counts: Counts) -> str:
    return " · ".join(f"{rule} {sum(files.values())} ở {len(files)} tệp" for rule, files in counts.items())


def show_worse(rows: List[Tuple[str, str, int, int]], report: Report) -> int:
    for rule, path, before, now in rows:
        print(f"✗ {rule} {path}: {before} → {now} ({RULES[rule]})")
        for place in report.where[rule, path][:SHOWN]:
            print(f"    {place}")
    return 1


def judge(args: argparse.Namespace, settings: Settings, report: Report) -> int:
    base = settings.counts
    if base is None and not args.strict:
        print(f"reuse-check: {report.files} tệp, chưa có mốc nên chỉ báo cáo — {summary(report.counts)}")
        print(f"Bật cổng: `xt.py reuse-check --write-baseline` rồi commit {args.baseline}.")
        return 0
    empty: Counts = {rule: {} for rule in RULES}
    rows = worse(empty if args.strict or base is None else base, report.counts)
    print(f"reuse-check: {report.files} tệp — {summary(report.counts)}")
    if rows:
        print("Dùng component/token/hàm sẵn có; có lý do thật thì `reuse-ignore: RC-00N — <lý do>` ở đúng dòng.")
        return show_worse(rows, report)
    return 0


def run(args: argparse.Namespace) -> int:
    root = Path(args.root)
    try:
        settings = load_settings(root, args.baseline, args.against)
        report = measure(root, settings)
    except (OSError, ReuseError) as exc:
        print(f"reuse-check: {exc}", file=sys.stderr)
        return 2
    if args.json:
        rows = worse(settings.counts or {rule: {} for rule in RULES}, report.counts)
        keys = ("rule", "path", "before", "now")
        worse_rows = [dict(zip(keys, row, strict=True)) for row in rows]
        data = {"files": report.files, "has_baseline": settings.counts is not None, "counts": report.counts}
        print(json.dumps({**data, "worse": worse_rows}, ensure_ascii=False, indent=1))
        return 1 if rows and (args.strict or settings.counts is not None) else 0
    if args.write_baseline:
        return write_baseline(root / args.baseline, settings, report, args.accept_worse)
    return judge(args, settings, report)


def register(sub: Any, _core: Any = None) -> None:
    parser = sub.add_parser("reuse-check", help="chặn viết lại component, màu cứng, tệp phình và mã trùng (so với mốc)")
    parser.add_argument("--root", default=".", help="gốc dự án cần đo")
    parser.add_argument("--baseline", default=BASELINE, metavar="FILE", help="tệp mốc, đường dẫn tính từ gốc dự án")
    parser.add_argument("--against", metavar="REF", help="so với mốc ở nhánh gốc (dùng trong CI, vd origin/main)")
    parser.add_argument("--write-baseline", action="store_true", help="ghi mốc; mốc đã có thì chỉ hạ, không nâng")
    parser.add_argument("--accept-worse", metavar="LÝ DO", help="cho ghi mốc cao hơn, lý do lưu vào `notes`")
    parser.add_argument("--strict", action="store_true", help="bỏ qua mốc: còn nợ là đỏ (dự án mới)")
    parser.add_argument("--json", action="store_true")
    parser.set_defaults(fn=run)
