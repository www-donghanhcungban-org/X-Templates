"""Loại `motion` (UX-VISUAL-001..003, UX-A11Y-015, UX-STATE-020, FE-TEST-014): chuyển động CSS phải tôn trọng
`prefers-reduced-motion`, không chớp quá 3 lần/giây và dừng được. Quét bằng regex (heuristic: bỏ chú thích `/* */`, không
phân tích @import, biến `var()`, hay khai báo trải nhiều tệp). Báo: `MOT001` `transition: all`; `MOT002` tệp có chuyển động
nhưng không có khối `@media (prefers-reduced-motion: reduce)` (một phát hiện ở dòng chuyển động đầu tiên); `MOT003` hoạt ảnh
`infinite` có thời lượng < 0,34 giây (từng hoạt ảnh của khối quy tắc: số hoạt ảnh theo danh sách tên hay shorthand, số lần
lặp và thời lượng thứ i theo `animation-iteration-count`/`animation-duration` hay mục thứ i của shorthand `animation:` —
khai báo sau thắng, danh sách ngắn lặp vòng như CSS; thời lượng là mốc thời gian đầu của mục, trước hay sau `infinite`;
từ khoá và đơn vị s, ms không phân biệt hoa thường — AUD-A11Y-012); `MOT004` hoạt ảnh `infinite` mà tệp không có
`animation-play-state`. Bỏ một mã cho
một dòng bằng `/* xt-allow: MOT00N */`; `--opt ignore=MOT002,…` bỏ mã toàn cục."""

from __future__ import annotations

import bisect
import re
from pathlib import Path

from . import Finding, read_text

HELP = (
    "chuyển động CSS: transition all, thiếu prefers-reduced-motion, hoạt ảnh lặp vô hạn chớp nhanh hoặc không dừng được"
)
OPTS = ("ignore",)
SUFFIXES = (".css", ".scss")
MIN_SECONDS = 0.34
LOOKAHEAD = 2000  # khối khai báo dài hơn mức này không xét: giữ thời gian quét tuyến tính theo cỡ tệp (rà #776)
ALLOW = re.compile(r"xt-allow:\s*([A-Z0-9, ]+)")
TRANSITION_ALL = re.compile(r"\btransition(?:-property)?\s*:[^;}]{0,300}\ball\b")
# Neo lookbehind (cho phép tiền tố nhà cung cấp `-webkit-`): chỉ thử ở đầu mỗi tên thuộc tính; `\b` khớp sau mỗi dấu `-` nên
# `animation-animation-…` từng bậc hai (rà #776 lượt hai).
MOTION = re.compile(
    r"@keyframes\b|(?<![\w-])(?:-[a-z]+-)?(?:(?:animation|transition)[\w-]*+|view-transition-name)\s*:", re.IGNORECASE
)
REDUCED = re.compile(r"@media[^{]{0,300}prefers-reduced-motion\s*:\s*reduce")
ANIMATION = re.compile(r"\banimation(?:-iteration-count)?\s*:(?P<value>[^;}]{0,300})")
# Từ khoá CSS không phân biệt hoa thường; tên hoạt ảnh như `infinite-fade` không phải số lần lặp.
INFINITE = re.compile(r"(?<![\w-])infinite(?![\w-])", re.IGNORECASE)
# Khai báo quyết định từng hoạt ảnh của khối, theo thứ tự xuất hiện (cái sau thắng; shorthand đặt lại cả ba longhand).
DECLARATION = re.compile(r"\banimation(?P<prop>-name|-duration|-iteration-count)?\s*:(?P<value>[^;}]{0,300})")
TIME = re.compile(r"(?<![\w.-])(\d++(?:\.\d++)?|\.\d++)(ms|s)\b", re.IGNORECASE)


def _blank_comments(text: str) -> str:
    """Thay nội dung bình luận `/* … */` bằng khoảng trắng (giữ xuống dòng để số dòng không lệch); bình luận không đóng kéo
    tới hết tệp như CSS. Vòng `find` tuyến tính — regex `.*?` thử lại từ mỗi `/*` nên bậc hai với tệp nhiều `/*` không đóng."""
    parts: list[str] = []
    pos = 0
    while (start := text.find("/*", pos)) != -1:
        end = text.find("*/", start + 2)
        stop = len(text) if end == -1 else end + 2
        parts.append(text[pos:start])
        parts.append(re.sub(r"[^\n]", " ", text[start:stop]))
        pos = stop
    parts.append(text[pos:])
    return "".join(parts)


def _seconds(match: re.Match[str]) -> float:
    value = float(match.group(1))
    return value / 1000 if match.group(2).lower() == "ms" else value


def _block(clean: str, hit: re.Match[str]) -> str:
    low = max(0, hit.start() - LOOKAHEAD)
    opener = clean.rfind("{", low, hit.start())
    start = opener + 1 if opener >= 0 else low
    high = min(len(clean), hit.end() + LOOKAHEAD)
    closer = clean.find("}", hit.end(), high)
    return clean[start : closer if closer >= 0 else high]


def _items(value: str) -> list[str]:
    """Danh sách cách nhau bởi dấu phẩy ở mức ngoài cùng: phẩy trong `steps(2, end)`/`cubic-bezier(…)` không tách."""
    items, depth, start = [], 0, 0
    for index, char in enumerate(value):
        depth += (char == "(") - (char == ")")
        if char == "," and depth <= 0:
            items.append(value[start:index])
            start = index + 1
    return [*items, value[start:]]


def _first_time(item: str) -> float | None:
    """Mốc thời gian đầu của một mục là thời lượng (CSS: mốc thứ hai là độ trễ), ở bất kỳ vị trí nào so với `infinite`."""
    found = TIME.search(item)
    return _seconds(found) if found else None


def _animations(block: str) -> tuple[int, list[float | None], list[bool]]:
    """Số hoạt ảnh, thời lượng và cờ lặp vô hạn của khối, đọc theo thứ tự khai báo như cascade CSS: khai báo sau thắng,
    shorthand `animation:` đặt lại tên, thời lượng và số lần lặp. Số hoạt ảnh là độ dài danh sách tên (`animation-name` hay
    số mục shorthand); khối không khai tên thì lấy danh sách longhand dài nhất (tên có thể ở quy tắc khác)."""
    names: list[str] | None = None
    durations: list[float | None] = []
    loops: list[bool] = []
    for declaration in DECLARATION.finditer(block):
        items, prop = _items(declaration["value"]), declaration["prop"]
        if prop is None or prop == "-name":
            names = items
        if prop is None or prop == "-duration":
            durations = [_first_time(item) for item in items]
        if prop is None or prop == "-iteration-count":
            loops = [INFINITE.search(item) is not None for item in items]
    return (len(names) if names is not None else max(len(durations), len(loops))), durations, loops


def _looping(clean: str) -> list[re.Match[str]]:
    """Khai báo `animation`/`animation-iteration-count` có `infinite` trong giá trị."""
    return [hit for hit in ANIMATION.finditer(clean) if INFINITE.search(hit["value"])]


def _too_fast(clean: str, hit: re.Match[str]) -> bool:
    """Có hoạt ảnh lặp vô hạn nào thời lượng < `MIN_SECONDS` (AUD-A11Y-012): hoạt ảnh thứ i lấy số lần lặp và thời lượng
    thứ i (danh sách ngắn hơn số hoạt ảnh lặp vòng như CSS, nên một `infinite` áp cho mọi hoạt ảnh)."""
    count, durations, loops = _animations(_block(clean, hit))
    if not durations or not loops:
        return False
    picked = [durations[i % len(durations)] for i in range(count) if loops[i % len(loops)]]
    return any(seconds is not None and seconds < MIN_SECONDS for seconds in picked)


def _check_text(path: str, text: str, ignore: set[str]) -> list[Finding]:
    allow: dict[int, set[str]] = {}
    for number, raw in enumerate(text.split("\n"), 1):
        marker = ALLOW.search(raw)
        if marker:
            allow[number] = {c.strip() for c in marker.group(1).split(",")}
    clean = _blank_comments(text)
    seen: dict[tuple[int, str], Finding] = {}
    newlines = [m.start() for m in re.finditer("\n", clean)]  # một lần: đếm lại từ đầu tệp cho mỗi phát hiện là bậc hai
    pausable = "animation-play-state" in clean

    def add(offset: int, code: str, message: str) -> None:
        line = bisect.bisect_right(newlines, offset - 1) + 1  # số `\n` đứng trước offset
        if code not in ignore and code not in allow.get(line, set()):
            seen.setdefault((line, code), Finding(path, line, code, message))

    for hit in TRANSITION_ALL.finditer(clean):
        add(hit.start(), "MOT001", "`transition: all` — nêu rõ thuộc tính cần chuyển")
    first = MOTION.search(clean)
    if first and not REDUCED.search(clean):
        add(first.start(), "MOT002", "có chuyển động nhưng thiếu @media (prefers-reduced-motion: reduce)")
    for hit in _looping(clean):
        if _too_fast(clean, hit):
            add(hit.start(), "MOT003", "hoạt ảnh lặp vô hạn dưới 0,34 giây — nguy cơ chớp quá 3 lần/giây")
        if not pausable:
            add(hit.start(), "MOT004", "hoạt ảnh lặp vô hạn không có animation-play-state — không dừng được")
    return list(seen.values())


def check(files: list[Path], opts: dict[str, str]) -> list[Finding]:
    ignore = {code for code in opts.get("ignore", "").split(",") if code}
    found: list[Finding] = []
    for path in files:
        text = read_text(path)
        if text is not None:
            found.extend(_check_text(str(path), text, ignore))
    return found
