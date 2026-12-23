"""Ghép blueprint (`xt.py compose`, `POST /api/blueprint`): chọn tài liệu, dựng tệp chính và backlog, giữ trạng thái cũ
theo ID, ghi tệp (T-5805, ADR-0090). Mô-đun không import `xt`: hàm cần phần lõi nhận `core` là mô-đun `xt` do nơi gọi truyền
vào; `xt.py` giữ lại các tên cũ (`xt.compose`, `xt.carry_states`…). Chỉ stdlib."""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import posixpath
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, NamedTuple, Optional, Protocol, Sequence, Set, Tuple


class Item(Protocol):
    id: str
    text: str


class Doc(Protocol):
    rel: str
    kind: str
    title: str
    meta: Dict[str, object]
    items: List[Item]


class Core(Protocol):
    """Phần của `xt` mà nhóm ghép dùng; test AST ở `test_ops_setup_edges` giữ khớp hai phía."""

    DEFAULT_SCALE: str
    FEATURE_FACTS: Tuple[str, ...]
    ITEM_RE: re.Pattern[str]
    LEVELS: Tuple[str, ...]
    NORM_TAIL_RE: re.Pattern[str]
    STALE_NOTE_RE: re.Pattern[str]
    FrontmatterError: type[Exception]
    _as_list: Callable[[object], List[str]]
    _blueprint_front: Callable[[Path, str], Optional[Tuple[str, str, str]]]
    _note_segment: Callable[[str], str]
    _reg_version: Callable[[Path], Optional[Tuple[str, Tuple[int, int, int], bool]]]
    _rel_link: Callable[[Path], str]
    blueprint_files: Callable[[Path], List[Path]]
    effective_level: Callable[..., str]
    essential_ids: Callable[[Doc, Iterable[str]], Set[str]]
    load_docs: Callable[[Path], Tuple[List[Doc], List[str]]]
    parse_frontmatter: Callable[[str], Tuple[Dict[str, object], str, int]]
    resolve_modules: Callable[[Iterable[str], Dict[str, Doc]], Tuple[List[Doc], List[str]]]
    write_atomic: Callable[..., None]


# `·` cũng là dấu ghi chú: dự án hay nối `· Bằng chứng: …` sau `· Nguồn:` như chữ của khung (hotel-manager, 3.1.0).
LOOSE_NOTE_RE = re.compile(r"\s(?:[—–-]{1,2}\s*|·\s*|\()(?:Bằng chứng|Miễn|Không áp dụng|Thiếu|Kiểm)\s*:.*$")
LINK_SUB_RE = re.compile(r"(\[[^\]]*\])\(([^)\s]+)\)")
FORMAT = 2  # định dạng blueprint (ADR-0183); tệp không có khoá `format` là định dạng 1
OWN_HEADING = "## Mục riêng của dự án"
ROW_START = "\n- [ ] `"
PARTS = ("Bắt buộc khi lên M", "Bắt buộc khi lên L", "Tuỳ chọn")  # ba phần của backlog, theo mức gốc của mục


class Config(NamedTuple):
    """Cấu hình của một lần ghép, đọc lại được từ frontmatter (ADR-0183). `framework`/`compose_id` rỗng: tệp không ghi."""

    profile: str
    industries: List[str]
    extra: List[str]
    scale: str
    features: List[str]
    include_may: bool
    layout: str  # split | single
    framework: str = ""
    compose_id: str = ""
    fmt: int = FORMAT


def _has_may(core: Core, path: Path) -> bool:
    """Bản cũ (tệp chính hoặc backlog nó khai) có mục MAY của khung không; phần mục riêng của dự án không tính."""
    for p in core.blueprint_files(path):
        text = p.read_text(encoding="utf-8") if p.is_file() else ""
        items = map(core.ITEM_RE.match, text.split(f"\n{OWN_HEADING}", 1)[0].splitlines())
        if any(m and m["level"] == "MAY" for m in items):
            return True
    return False


def blueprint_config(core: Core, path: Path) -> Optional[Config]:
    """Cấu hình của blueprint đã ghép ở `path`: một nơi đọc cho ghép lại, dashboard và phép so với khung đang cài. Tệp định
    dạng 1 vẫn đọc được: `include_may` suy từ có mục MAY hay không, `layout` suy từ khoá `backlog`. Hồ sơ/quy mô đọc bằng
    `_blueprint_front` như cổng (thiếu/lạ → ""). Không đọc được tệp hay frontmatter → None."""
    front = core._blueprint_front(path.parent, path.name)
    if front is None:
        return None
    try:
        meta = core.parse_frontmatter(path.read_text(encoding="utf-8"))[0]
    except core.FrontmatterError:
        return None
    may, layout, fmt = (str(meta.get(k) or "") for k in ("include_may", "layout", "format"))
    return Config(
        profile=front[1],
        industries=core._as_list(meta.get("industries")),
        extra=core._as_list(meta.get("extra")),
        scale=front[0],
        features=[f for f in core._as_list(meta.get("features")) if f in core.FEATURE_FACTS],
        include_may=may == "true" if may in ("true", "false") else _has_may(core, path),
        layout=layout if layout in ("split", "single") else "split" if meta.get("backlog") else "single",
        framework=str(meta.get("framework") or ""),
        compose_id=str(meta.get("compose_id") or ""),
        fmt=int(fmt) if fmt.isdecimal() else 1,
    )


def find_by_slug(docs: List[Doc], kind: str, slug: str) -> Optional[Doc]:
    for d in docs:
        if d.kind == kind and str(d.meta.get("slug")) == slug:
            return d
    return None


def _pick_sources(docs: List[Doc], profile: str, industries: List[str]) -> Tuple[Doc, List[Doc]]:
    """Hồ sơ + các gói ngành theo slug; không có thì thoát kèm gợi ý lệnh `list`."""
    prof = find_by_slug(docs, "profile", profile)
    if prof is None:
        raise SystemExit(f"Không có hồ sơ '{profile}'. Xem: xt.py list profiles")
    inds: List[Doc] = []
    for s in industries:
        ind = find_by_slug(docs, "industry", s)
        if ind is None:
            raise SystemExit(f"Không có gói ngành '{s}'. Xem: xt.py list industries")
        inds.append(ind)
    return prof, inds


def _applies(core: Core, d: Doc, profile: str, extra_rels: Set[str]) -> bool:
    """Module có áp dụng cho hồ sơ không? `--add` là lựa chọn có chủ đích của người dùng → bỏ lọc `applies_to`."""
    if d.rel in extra_rels:
        return True
    at = core._as_list(d.meta.get("applies_to"))
    return not at or "all" in at or profile in at


def _compose_order(
    core: Core, docs: List[Doc], profile: str, prof: Doc, inds: List[Doc], extra: List[str]
) -> List[Doc]:
    """Thứ tự ghép: baseline → module (hồ sơ, ngành, `--add`) → hồ sơ → ngành; bỏ trùng, lọc `applies_to`."""
    by_rel = {d.rel: d for d in docs}
    baseline = sorted((d for d in docs if d.kind == "baseline"), key=lambda d: d.rel)
    patterns: List[str] = []
    for src in [prof, *inds]:
        patterns.extend(core._as_list(src.meta.get("modules")))
    patterns.extend(extra)
    mods, missing = core.resolve_modules(patterns, by_rel)
    bad_extra = [m for m in missing if m in extra]
    if bad_extra:
        raise SystemExit("Module --add không tồn tại: " + ", ".join(bad_extra) + " (xem: xt.py list modules)")

    extra_rels = {d.rel for d in core.resolve_modules(extra, by_rel)[0]}
    ordered: List[Doc] = []
    seen = set()
    for d in [*baseline, *mods, prof, *inds]:
        if d.rel in seen:
            continue
        if d.kind in ("module", "baseline", "standard") and not _applies(core, d, profile, extra_rels):
            continue
        seen.add(d.rel)
        ordered.append(d)
    return ordered


def _part(core: Core, it: Item, kind: str, essential: bool) -> int:
    """Phần của mục trong backlog: 0 thành MUST khi lên M, 1 khi lên L, 2 không bao giờ. Tính bằng chính
    `effective_level` nên gồm cả sàn theo loại tài liệu và mục thiết yếu của `--feature`."""
    return next((i for i, sc in enumerate(("M", "L")) if core.effective_level(it, sc, kind, essential) == "MUST"), 2)


def _compose_sections(
    core: Core,
    root: Path,
    ordered: List[Doc],
    scale: str,
    include_may: bool,
    levels: Optional[Tuple[str, ...]] = None,
    features: Sequence[str] = (),
    part: Optional[int] = None,
) -> Tuple[List[str], Dict[str, int]]:
    """Mỗi tài liệu có mục thành một phần `### tiêu đề` + danh sách mục ở mức hiệu lực theo quy mô; đếm theo mức.
    `levels`: chỉ in mục ở các mức này (đếm vẫn đủ); phần không còn mục nào thì bỏ. `features`: fact bật (ADR-0030).
    `part`: chỉ in mục thuộc phần đó của backlog (chỉ số trong `PARTS`)."""
    shown = core.LEVELS if levels is None else levels
    counts = {lv: 0 for lv in core.LEVELS}
    sections: List[str] = []
    for d in ordered:
        rows = []
        ess = core.essential_ids(d, features)
        for it in d.items:
            lv = core.effective_level(it, scale, d.kind, it.id in ess)
            if lv == "MAY" and not include_may:
                continue
            counts[lv] += 1
            if lv in shown and part in (None, _part(core, it, d.kind, it.id in ess)):
                rows.append(f"- [ ] `{it.id}` **{lv}** {_rebase_links(it.text, f'{d.rel}.md', core._rel_link(root))}")
        if not rows:
            continue
        link = f"{core._rel_link(root)}/{d.rel}.md"
        sections.append(f"### {d.title}\n\nNguồn khung: [`{d.rel}.md`]({link})\n\n" + "\n".join(rows))
    return sections, counts


def _format_keys(cfg: Config) -> List[str]:
    """Khoá frontmatter chung của hai tệp cùng một lần ghép; `compose_id` trùng nhau là cùng cặp."""
    framework = [f"framework: {cfg.framework}"] if cfg.framework else []
    return [f"format: {cfg.fmt}", *framework, f"compose_id: {cfg.compose_id}"]


def _compose_header(
    cfg: Config, today: str, counts: Dict[str, int], link_root: str, backlog: Optional[str] = None
) -> List[str]:
    """Frontmatter + đầu trang + bảng đếm mục của BLUEPRINT.md (các dòng, chưa nối). `backlog`: tên file SHOULD/MAY.
    `features` (ADR-0030) chỉ in khi có fact bật."""
    profile, ind_slugs, extra, scale, features = cfg[:5]
    ind_names = ", ".join(ind_slugs) or "(không)"
    # xt.py nằm cạnh framework/ theo cùng gốc liên kết: dự án đích `.xtemplates/scripts/xt.py`, repo khung `scripts/xt.py`.
    xt_cmd = posixpath.join(posixpath.dirname(link_root), "scripts", "xt.py")
    header = [
        "---",
        "title: Blueprint dự án",
        "kind: blueprint",
        f"profile: {profile}",
        f"industries: [{', '.join(ind_slugs)}]",
        f"extra: [{', '.join(extra)}]",
        f"scale: {scale}",
        f"include_may: {str(cfg.include_may).lower()}",
        f"layout: {cfg.layout}",
        *_format_keys(cfg),
        f"generated: {today}",
        *([f"backlog: {backlog}"] if backlog else []),
        *([f"features: [{', '.join(features)}]"] if features else []),
        "---",
        "",
        "# Blueprint dự án",
        "",
        f"> Sinh bởi `xt.py compose` ngày {today} — hồ sơ **{profile}**, ngành **{ind_names}**, quy mô **{scale}**.",
        "> Trạng thái: `[ ]` chưa · `[x]` đạt kèm `— Kiểm: `<lệnh chạy lại được>`` (không có lệnh thì `— Bằng chứng: <file|URL>`)",
        "> · `[~]` kèm `— Không áp dụng: <điều kiện>` hoặc",
        '> `— Miễn: <lý do> · Duyệt: "<lời chủ dự án>" <ngày> · Hạn: YYYY-MM-DD` (`Duyệt` bắt buộc ở MUST, nhận cả link —',
        "> LOOP-STOP-024; `Hạn` là ngày xét lại — ADR-0183).",
        f"> Kiểm tiến độ: `python3 {xt_cmd} blueprint-status BLUEPRINT.md --strict --run` (còn MUST chưa đạt hoặc lệnh kiểm",
        "> đỏ → exit 1; `loop verify` chạy lại cùng các lệnh trước khi autopilot dừng — LOOP-DESIGN-023).",
        *(
            [
                f"> File này chỉ chứa MUST ở quy mô {scale}; SHOULD/MAY ở [`{backlog}`]({backlog}) — không chặn verdict,"
                " `blueprint-status` đọc cả hai, ghép lại thì mục chuyển file theo ID (ADR-0012)."
            ]
            if backlog
            else []
        ),
        *(
            [
                f"> Feature: {', '.join(features)} — mục thiết yếu của các fact này là MUST ở quy mô M dù ghi `MUST@L`;"
                " ghép lại phải truyền lại đúng `--feature` (ADR-0030)."
            ]
            if features
            else []
        ),
        "",
        "| Mức | Số mục |",
        "|---|---|",
        f"| MUST | {counts['MUST']} |",
        f"| SHOULD | {counts['SHOULD']} |",
    ]
    if cfg.include_may:
        header.append(f"| MAY | {counts['MAY']} |")
    header.append("")
    return header


def compose(
    core: Core,
    root: Path,
    profile: str,
    industries: List[str],
    scale: str,
    include_may: bool,
    today: Optional[str] = None,
    extra: Optional[List[str]] = None,
    features: Optional[List[str]] = None,
    promoted: Optional[List[str]] = None,
) -> str:
    """Blueprint một file mọi mức. `features`/`promoted`: như `compose_split`."""
    given = Config(profile, industries, extra or [], scale, norm_features(core, features), include_may, "single")
    ordered, cfg = _prepare(core, root, given)
    feats = cfg.features
    today = today or _dt.date.today().isoformat()
    sections, counts = _compose_sections(core, root, ordered, scale, include_may, features=feats)
    header = _compose_header(cfg, today, counts, core._rel_link(root))
    if promoted is not None:
        promoted.extend(essential_promoted(core, ordered, scale, feats))
    return "\n".join(header) + "\n" + "\n\n".join(sections) + "\n"


def _compose_id(core: Core, ordered: List[Doc], cfg: Config) -> str:
    """12 hex tất định của lần ghép: cấu hình + phiên bản khung + (ID, mức, chữ quy phạm) của mọi mục được chọn. Không gồm
    ngày, trạng thái hay gốc liên kết, nên ghép lại cùng đầu vào ra cùng giá trị."""
    rows = []
    for d in ordered:
        ess = core.essential_ids(d, cfg.features)
        for it in d.items:
            lv = core.effective_level(it, cfg.scale, d.kind, it.id in ess)
            if lv != "MAY" or cfg.include_may:
                text = unicodedata.normalize("NFC", core.NORM_TAIL_RE.split(it.text, maxsplit=1)[0]).strip()
                rows.append([it.id, lv, text])
    blob = json.dumps([[*cfg], sorted(rows)], ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def _prepare(core: Core, root: Path, given: Config) -> Tuple[List[Doc], Config]:
    """Tài liệu theo thứ tự ghép + cấu hình đủ khoá để ghi frontmatter (phiên bản khung, `compose_id`)."""
    ordered, slugs = _compose_sources(core, root, given.profile, given.industries, given.extra)
    ver = core._reg_version(root)
    cfg = given._replace(industries=slugs, framework=ver[0] if ver else "")
    return ordered, cfg._replace(compose_id=_compose_id(core, ordered, cfg))


def norm_features(core: Core, features: Optional[Iterable[str]]) -> List[str]:
    """Fact theo thứ tự `FEATURE_FACTS`, bỏ trùng — ghép hai lần cùng tập fact ra cùng byte; fact lạ → SystemExit."""
    given = set(features or [])
    unknown = sorted(given - set(core.FEATURE_FACTS))
    if unknown:
        raise SystemExit(f"Feature không hỗ trợ: {', '.join(unknown)} (chọn trong: {', '.join(core.FEATURE_FACTS)})")
    return [f for f in core.FEATURE_FACTS if f in given]


def essential_promoted(core: Core, ordered: List[Doc], scale: str, features: Sequence[str]) -> List[str]:
    """ID mục lên MUST nhờ fact (so với ghép không `--feature`) — báo cáo diff MUST/SHOULD của ADR-0030."""
    out: List[str] = []
    for d in ordered:
        ess = core.essential_ids(d, features)
        out.extend(
            it.id
            for it in d.items
            if core.effective_level(it, scale, d.kind, it.id in ess) != core.effective_level(it, scale, d.kind)
        )
    return out


def _compose_sources(
    core: Core, root: Path, profile: str, industries: List[str], extra: List[str]
) -> Tuple[List[Doc], List[str]]:
    """Tài liệu theo thứ tự ghép + slug gói ngành; khung lỗi/hồ sơ lạ → SystemExit."""
    docs, errors = core.load_docs(root)
    if errors:
        raise SystemExit("Khung có lỗi, chạy 'xt.py validate' trước:\n  " + "\n  ".join(errors[:20]))
    prof, inds = _pick_sources(docs, profile, industries)
    return _compose_order(core, docs, profile, prof, inds, extra), [str(i.meta.get("slug")) for i in inds]


def compose_split(
    core: Core,
    root: Path,
    profile: str,
    industries: List[str],
    scale: str,
    include_may: bool,
    today: Optional[str] = None,
    extra: Optional[List[str]] = None,
    backlog_name: str = "BLUEPRINT-BACKLOG.md",
    features: Optional[List[str]] = None,
    promoted: Optional[List[str]] = None,
) -> Tuple[str, str]:
    """ADR-0012: (BLUEPRINT.md chỉ MUST hiệu lực ở quy mô, backlog SHOULD/MAY). Agent đọc file chính mỗi vòng; quy mô
    chỉ đổi nhãn nên bản một file nặng như nhau ở S/M/L (web-app + ecommerce ~690 KB), MUST ở S chỉ ~40 KB.
    `features`: fact của dự án (ADR-0030); có `promoted` thì thêm ID mục thiết yếu được đưa lên MUST."""
    given = Config(profile, industries, extra or [], scale, norm_features(core, features), include_may, "split")
    ordered, cfg = _prepare(core, root, given)
    feats = cfg.features
    today = today or _dt.date.today().isoformat()
    must, counts = _compose_sections(core, root, ordered, scale, include_may, ("MUST",), feats)
    parts = [
        _compose_sections(core, root, ordered, scale, include_may, ("SHOULD", "MAY"), feats, i)[0]
        for i in range(len(PARTS))
    ]
    header = _compose_header(cfg, today, counts, core._rel_link(root), backlog_name)
    if promoted is not None:
        promoted.extend(essential_promoted(core, ordered, scale, feats))
    bl_header = [
        "---",
        "title: Blueprint dự án — backlog SHOULD/MAY",
        "kind: blueprint-backlog",
        f"scale: {scale}",
        *_format_keys(cfg),
        f"generated: {today}",
        "---",
        "",
        "# Blueprint dự án — backlog SHOULD/MAY",
        "",
        f"> Sinh cùng blueprint chính bởi `xt.py compose` ngày {today}, quy mô **{scale}** (ADR-0012). Mục ở đây không",
        "> chặn verdict; làm khi còn ngân sách. Trạng thái như blueprint chính: `[x]` đạt kèm bằng chứng · `[~]` miễn",
        "> trừ ghi `— Miễn: <lý do>` / `— Không áp dụng: <điều kiện>`. Đổi quy mô thì ghép lại: mục chuyển file theo ID.",
        "> Mục xếp theo lúc nó thành MUST: khi lên M, khi lên L, hoặc không bao giờ (ADR-0183).",
        "",
        "| Mức | Số mục |",
        "|---|---|",
        f"| SHOULD | {counts['SHOULD']} |",
        *([f"| MAY | {counts['MAY']} |"] if include_may else []),
        "",
        "| Phần | Số mục |",
        "|---|---|",
        *(f"| {t} | {sum(sec.count(ROW_START) for sec in p)} |" for t, p in zip(PARTS, parts, strict=True) if p),
        "",
    ]
    main = "\n".join(header) + "\n" + "\n\n".join(must) + "\n"
    rest = "\n\n".join("\n\n".join([f"## {t}", *p]) for t, p in zip(PARTS, parts, strict=True) if p)
    return main, "\n".join(bl_header) + "\n" + rest + "\n"


def _carried_note(core: Core, old_line: str, new_line: str) -> str:
    """Ghi chú dự án thêm sau chữ của mục: chữ không đổi → giữ NGUYÊN phần đuôi (mọi định dạng); chữ đổi → tìm ghi chú
    `— Bằng chứng/Miễn/Thiếu:` (cả `-`, `–`, `(Miễn: …)`) trong phần ghi chú."""
    old_body, new_body = old_line[5:], new_line[5:]
    if old_body.startswith(new_body):
        return old_body[len(new_body) :]
    seg = core._note_segment(old_line)
    nm = LOOSE_NOTE_RE.search(seg)
    return nm.group(0) if nm else ""


def _normative(core: Core, m: "re.Match[str]") -> str:
    """Phần quy phạm của mục: chữ yêu cầu TRƯỚC `→ Kiểm:`/`· Nguồn:` — đổi chữ là đổi yêu cầu (REC-06). Mức MUST/SHOULD và
    ngưỡng quy mô KHÔNG tính (đổi quy mô chuyển mức mà yêu cầu giữ nguyên — ADR-0012: bằng chứng cũ vẫn đúng); đổi cách
    kiểm hoặc nguồn cũng không làm bằng chứng cũ hết giá trị."""
    parts = core.NORM_TAIL_RE.split(m["text"], maxsplit=1)
    head = core.STALE_NOTE_RE.split(parts[0], maxsplit=1)[0]
    note = LOOSE_NOTE_RE.search(head) if len(parts) == 1 else None  # chỉ mục KHÔNG đuôi: thân có thể tự nhắc `— Miễn:`
    return (head[: note.start()] if note else head).strip()


def _norm_rev(norm: str) -> str:
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:8]


def _carry_line(
    core: Core,
    line: str,
    m: "re.Match[str]",
    old: Tuple[str, str, str],
    dropped: Optional[List[str]],
    stale: Optional[List[str]],
) -> Tuple[str, int]:
    """Một mục có ở cả hai bản: (dòng mới đã mang trạng thái/ghi chú, 1 nếu có mang). `old` = (ô, dòng cũ, phần quy phạm cũ)."""
    state, old_line, old_norm = old
    if state != " " and old_norm != _normative(core, m):  # đổi yêu cầu: không mang `[x]`/`[~]` sang (REC-06)
        if stale is not None:
            stale.append(m["id"])
        return f"{line} — Cũ (rev {_norm_rev(old_norm)}, trước đó [{state.lower()}])", 1
    note = _carried_note(core, old_line, line)
    if dropped is not None and state != " " and not note and old_line[5:] != line[5:]:
        dropped.append(m["id"])
    if (state, note) != (" ", ""):
        return f"- [{state}]{line[5:]}{note}", 1
    return line, 0


def carry_states(
    core: Core,
    old: str,
    new: str,
    framework_ids: Optional[Set[str]] = None,
    dropped: Optional[List[str]] = None,
    stale: Optional[List[str]] = None,
) -> Tuple[str, int]:
    """Chuyển ô trạng thái + ghi chú (— Bằng chứng/Miễn/Thiếu: …) từ blueprint cũ sang bản ghép mới theo ID.
    Có `framework_ids`: mục cũ có ID KHÔNG thuộc khung (mục riêng của dự án) được giữ nguyên ở cuối, không mất im lặng.
    Có `dropped`: thêm ID mục `[x]`/`[~]` mà chữ đổi và không tìm được ghi chú để mang theo — người gọi cảnh báo.
    Chữ yêu cầu (phần quy phạm) đổi (REC-06, T-1505): mục `[x]`/`[~]` KHÔNG mang trạng thái sang — về `[ ]` kèm
    `— Cũ (rev <8 hex của chữ yêu cầu cũ>, trước đó [x|~])`, ID vào `stale` (bằng chứng cũ không chứng minh yêu cầu mới)."""
    prev: Dict[str, Tuple[str, str, str]] = {}
    for line in unicodedata.normalize("NFC", old).splitlines():
        m = core.ITEM_RE.match(line)
        if m:
            prev[m["id"]] = (m["state"], line, _normative(core, m))
    kept, lines, new_ids = 0, [], set()
    for line in unicodedata.normalize("NFC", new).splitlines():  # cả hai phía NFC (AUD-HAR-070)
        m = core.ITEM_RE.match(line)
        if m:
            new_ids.add(m["id"])
            if m["id"] in prev:
                line, hit = _carry_line(core, line, m, prev[m["id"]], dropped, stale)
                kept += hit
        lines.append(line)
    own = [ln for i, (_, ln, _n) in prev.items() if framework_ids is not None and i not in new_ids | framework_ids]
    if own:
        lines += ["", f"{OWN_HEADING} (giữ từ bản trước khi ghép lại)", "", *own]
    return "\n".join(lines) + "\n", kept


def _rebase_links(text: str, doc_rel: str, link_root: str) -> str:
    """Liên kết tương đối trong mục (tính từ file module) -> tính từ BLUEPRINT.md qua link_root. `doc_rel`: đường file
    module CÓ `.md` (`Doc.rel` thì không — anchor nội trang thiếu đuôi thành link gãy, bản vá 3.30.1)."""
    base = posixpath.dirname(doc_rel)

    def sub(m: "re.Match[str]") -> str:
        target = m.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("/"):
            return m.group(0)
        if target.startswith("#"):  # anchor nội trang của module: sang BLUEPRINT phải trỏ về chính file module
            return f"{m.group(1)}({link_root}/{doc_rel}{target})"
        return f"{m.group(1)}({link_root}/{posixpath.normpath(posixpath.join(base, target))})"

    return LINK_SUB_RE.sub(sub, text)


def _backlog_path(out: Path) -> Path:
    return out.with_name(f"{out.stem}-BACKLOG{out.suffix}")


def _carry_merge(
    core: Core, fw: Path, olds: List[Path], main: str, backlog: Optional[str]
) -> Tuple[str, Optional[str], Dict[str, Any]]:
    """Ghép lại: giữ tick/miễn trừ/bằng chứng theo ID từ mọi file cũ (bản một file hoặc chính + backlog), mục chuyển
    file khi đổi quy mô vẫn giữ trạng thái; mục riêng của dự án về cuối file chính. Không in gì; trả thêm
    `{"kept": int, "stale": [id], "dropped": [id], "own": [id]}` — `kept` = số mục `carry_states` mang trạng thái/ghi chú
    sang trừ mục đổi chữ yêu cầu (`stale`), đúng số in ở dòng `↺ Giữ trạng thái`."""
    fw_ids = {it.id for d in core.load_docs(fw)[0] for it in d.items}
    old = "\n".join(p.read_text(encoding="utf-8") for p in olds)
    dropped: List[str] = []
    stale: List[str] = []
    main, kept = carry_states(core, old, main, fw_ids, dropped, stale)
    if backlog is not None:
        backlog, kept_bl = carry_states(core, old, backlog, dropped=dropped, stale=stale)
        kept += kept_bl
    own = [m["id"] for m in map(core.ITEM_RE.match, main.splitlines()) if m and m["id"] not in fw_ids]
    return main, backlog, {"kept": kept - len(stale), "stale": stale, "dropped": dropped, "own": own}


def _report_carry(info: Dict[str, Any]) -> None:
    """stderr: kết quả `_carry_merge` (giữ trạng thái, mục đổi chữ, mục mất ghi chú, mục riêng của dự án)."""
    stale: List[str] = info["stale"]
    dropped: List[str] = info["dropped"]
    own: List[str] = info["own"]
    print(f"↺ Giữ trạng thái {info['kept']} mục theo ID từ bản cũ", file=sys.stderr)
    if stale:
        print(
            f"⚠ {len(stale)} mục đổi chữ yêu cầu — đã đặt lại [ ] kèm `— Cũ (rev …)`, "
            f"cần làm/kiểm lại theo yêu cầu mới: {', '.join(stale)}",
            file=sys.stderr,
        )
    if dropped:
        print(
            f"⚠ {len(dropped)} mục [x]/[~] đổi chữ mà không mang được ghi chú (Bằng chứng/Kiểm/Miễn) — so với bản cũ, "
            f"ghi lại: {', '.join(dropped)}",
            file=sys.stderr,
        )
    if own:
        print(f"↺ Giữ {len(own)} mục riêng của dự án ở cuối: {', '.join(own[:10])}", file=sys.stderr)


def _report_essential(features: List[str], scale: str, promoted: List[str]) -> None:
    """stderr: diff MUST/SHOULD do `--feature` (ADR-0030); fact bật ở S/L không đổi mức nào thì nói rõ."""
    if not features:
        return
    if promoted:
        print(
            f"↑ {len(promoted)} mục thiết yếu lên MUST ở quy mô {scale} (feature {', '.join(features)}; ADR-0030): "
            + ", ".join(promoted),
            file=sys.stderr,
        )
    else:
        why = (
            "không module nào trong hồ sơ/gói đã ghép khai mục thiết yếu cho fact này"
            if scale == "M"
            else "fact chỉ đổi mức ở quy mô M"
        )
        print(
            f"ℹ --feature {', '.join(features)} không đổi mức mục nào ở quy mô {scale} ({why} — ADR-0030)",
            file=sys.stderr,
        )


def _old_features(core: Core, path: Path) -> List[str]:
    """`features:` của blueprint đã ghép trước (chỉ fact hợp lệ); file không có/không đọc được → []."""
    cfg = blueprint_config(core, path)
    return cfg.features if cfg else []


def _warn_dropped_features(
    core: Core,
    src: Tuple[Path, str, List[str], str, bool],
    extra: List[str],
    out_path: Path,
    feats: List[str],
    promoted: List[str],
) -> None:
    """stderr: ghép lại bỏ fact mà bản cũ đã bật → mục thiết yếu của fact đó rơi về SHOULD (ADR-0030); im lặng nếu không bỏ.
    `src` = (framework, profile, industries, scale, include_may) như `compose`."""
    old = _old_features(core, out_path)
    dropped = [f for f in old if f not in feats]
    if not dropped:
        return
    framework, profile, industries, scale, _include_may = src
    ordered, _ = _compose_sources(core, framework, profile, industries, extra)
    lost = [i for i in essential_promoted(core, ordered, scale, old) if i not in promoted]
    print(
        f"⚠ bỏ feature {', '.join(dropped)}: {len(lost)} mục về SHOULD" + (f" ({', '.join(lost)})" if lost else ""),
        file=sys.stderr,
    )


def compose_write(
    core: Core,
    framework: Path,
    profile: str,
    industries: List[str],
    scale: str,
    include_may: bool,
    out_path: Path,
    extra: Optional[List[str]] = None,
    features: Optional[List[str]] = None,
    full: bool = False,
    quiet: bool = False,
) -> Dict[str, Any]:
    """Đường ghi của `compose --out` (CLI và `POST /api/blueprint` dùng chung): ghép, giữ tick/miễn trừ theo ID từ
    `out_path` + `<tên>-BACKLOG.md` cũ nếu còn khai ở frontmatter; ghi nguyên tử từng tệp. Lỗi như `compose` (SystemExit). Trả
    `{"written": [Path], "kept", "dropped", "stale" (int), "promoted": [id]}`: `kept` = số mục mang được trạng thái/ghi
    chú từ bản cũ trừ mục đổi chữ (số của dòng `↺ Giữ trạng thái`), `dropped` = số mục `[x]`/`[~]` đổi chữ mà không mang
    được ghi chú, `stale` = số mục đổi chữ yêu cầu bị đặt lại `[ ]`; không có bản cũ → 0. `quiet`: không in stderr."""
    extra = extra or []
    feats = features or []
    bl_path = _backlog_path(out_path)
    src = (framework, profile, industries, scale, include_may)
    backlog: Optional[str] = None
    promoted: List[str] = []
    if full:
        main = compose(core, *src, extra=extra, features=feats, promoted=promoted)
    else:
        main, backlog = compose_split(
            core, *src, extra=extra, backlog_name=bl_path.name, features=feats, promoted=promoted
        )
    if not quiet:
        _report_essential(norm_features(core, feats), scale, promoted)
        _warn_dropped_features(core, src, extra, out_path, norm_features(core, feats), promoted)
    olds = [p for p in core.blueprint_files(out_path) if p in (out_path, bl_path) and p.exists()]
    info: Dict[str, Any] = {"kept": 0, "stale": [], "dropped": []}
    if olds:
        main, backlog, info = _carry_merge(core, framework, olds, main, backlog)
        if not quiet:
            _report_carry(info)
    core.write_atomic(out_path, main)
    written = [out_path]
    if backlog is not None:
        core.write_atomic(bl_path, backlog)
        written.append(bl_path)
    return {
        "written": written,
        "kept": int(info["kept"]),
        "dropped": len(info["dropped"]),
        "stale": len(info["stale"]),
        "promoted": promoted,
    }


def _old_scale(core: Core, path: Path) -> str:
    """`scale:` của blueprint đã ghép trước, đọc bằng chính bộ đọc của cổng (`_blueprint_front`: nháy, comment, chữ
    thường — AUD-HAR-437); file không đọc được/giá trị lạ → ""."""
    got = core._blueprint_front(path.parent, path.name)
    return got[0] if got else ""


def compose_scale(core: Core, given: Optional[str], out: Optional[str]) -> str:
    """Quy mô của lần ghép (ADR-0081): `--scale` truyền vào thắng; vắng → giữ quy mô của bản đã ghép ở `--out` (ghép lại
    không ngầm hạ M/L xuống S); chưa có bản nào → `DEFAULT_SCALE`. Vắng `--scale` thì in một dòng stderr nói rõ nguồn."""
    if given:
        return given
    old = ""
    if (
        out and Path(out).exists()
    ):  # chưa có bản nào → mặc định; có mà không đọc được quy mô → đòi `--scale` (fail-closed)
        old = _old_scale(core, Path(out))
        if not old:
            raise ValueError(
                f"không đọc được quy mô của {out} (frontmatter `scale:` hỏng hay lạ) — truyền `--scale S|M|L`"
            )
    why = (
        "giữ theo bản đã ghép"
        if old
        else "mặc định: lên M khi đã có người dùng thật (`--scale M`), thường ở `/complete`"
    )
    print(f"ℹ quy mô {old or core.DEFAULT_SCALE} ({why}) — ADR-0081", file=sys.stderr)
    return old or core.DEFAULT_SCALE


def cmd_compose(core: Core, args: argparse.Namespace) -> int:
    try:
        args.scale = compose_scale(core, args.scale, args.out)
    except ValueError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    src = (args.framework, args.profile, args.industry or [], args.scale, args.include_may)
    feats = args.feature or []
    if args.out:
        res = compose_write(core, *src, Path(args.out), extra=args.add or [], features=feats, full=args.full)
        bl_name = _backlog_path(Path(args.out)).name
        print(f"✓ Đã ghi {args.out}" + (f" + {bl_name}" if len(res["written"]) > 1 else ""))
        return 0
    bl_path = _backlog_path(Path("BLUEPRINT.md"))
    backlog: Optional[str] = None
    promoted: List[str] = []
    if args.full:
        main = compose(core, *src, extra=args.add or [], features=feats, promoted=promoted)
    else:
        main, backlog = compose_split(
            core, *src, extra=args.add or [], backlog_name=bl_path.name, features=feats, promoted=promoted
        )
    _report_essential(norm_features(core, feats), args.scale, promoted)
    sys.stdout.write(main)
    if backlog is not None:
        n = sum(1 for ln in backlog.splitlines() if core.ITEM_RE.match(ln))
        print(f"ℹ {n} mục SHOULD/MAY không in — dùng --out (ghi kèm {bl_path.name}) hoặc --full", file=sys.stderr)
    return 0
