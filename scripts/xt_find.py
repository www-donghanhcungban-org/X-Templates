"""T-5833 (R-62): tìm một yêu cầu của khung theo chữ, ID, mức và trạng thái (`xt.py find`, chỉ đọc).

Mục yêu cầu đọc bằng bộ đọc của lõi (`core.load_docs`), trạng thái đọc từ `BLUEPRINT.md` + backlog nó khai. Mô-đun nhận
`core` (mô-đun `xt`) từ nơi gọi, như `xt_blueprint_status`. Nối vào CLI: `register(sub, core)`.

Xếp hạng tất định, giải thích được (cột "khớp"):
1. ID khớp trọn đứng đầu, rồi ID khớp tiền tố (từ có `-`, hoặc cả câu hỏi là một từ viết hoa).
2. Còn lại theo điểm: mỗi âm tiết trong câu hỏi cộng IDF (từ hiếm nặng hơn) nhân trọng số trường có nó (chữ của mục,
   đề mục, tên module, đường tệp, ghi chú Kiểm/Nguồn); hai âm tiết đi liền (từ ghép) cộng thêm; mục phủ nhiều âm tiết
   hơn được nhân hệ số; mục "Ngừng dùng" bị hạ. Câu hỏi nhắc một khái niệm trong `CONCEPTS` thì cách gọi khác
   của nó cũng được tính (một lần cho mỗi khái niệm, lấy cách gọi khớp mạnh nhất).
3. Chuẩn hoá: NFC, không phân biệt hoa thường; dấu thanh tách khỏi vị trí đặt ("hóa" = "hoá"); câu hỏi gõ hoàn toàn
   không dấu thì so trên chữ đã bỏ dấu."""

from __future__ import annotations

import argparse
import dataclasses
import functools
import json
import math
import re
import sys
import unicodedata
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `xt` cạnh tệp này

LIMIT = 10
TEXT_SHOWN = 200
TONES = "\u0300\u0301\u0303\u0309\u0323"  # huyền, sắc, ngã, hỏi, nặng; dấu mũ/móc/trăng là chữ cái khác, giữ nguyên
WORD_RE = re.compile(r"[^\W_]+")
ID_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*-?")
WEIGHTS = {"mục": 1.0, "đề mục": 0.6, "module": 0.6, "tệp": 0.4, "ghi chú": 0.3}
PHRASE_BONUS = 1.0
SYNONYM_WEIGHT = 0.7
RETIRED_FACTOR = 0.2
RETIRED_PREFIX = "Ngừng dùng"
GENERIC_HEADING = "Checklist"
STATUSES = {"open": " ", "done": "xX", "skipped": "~", "none": ""}
# Hư từ và từ để hỏi: hiếm trong checklist nên IDF sẽ thổi phồng chúng. Vẫn tính khi ghép đôi với từ khác ("sao lưu").
STOPWORDS = (
    "ai bao bị các cái cần cho có của đã để đến đó được gì hay khi không là làm lại mà mỗi một nào nên nếu nhiêu"
    " những phải ra sao sẽ thế thì thì tôi trong từ và vào về với a an and are be do does for how i in is it my of on"
    " or should the to we what when with"
)
# Đồng nghĩa: mỗi dòng là một khái niệm, các cách gọi ngăn bằng `|` — thuật ngữ khung viết và cách người Việt hoặc
# người nói tiếng Anh thường gõ. Mỗi dòng phải có ít nhất một cách gọi có thật trong khung (test kiểm). Tránh âm tiết
# đơn mơ hồ ("tối", "luật"). Thứ tự: bảo mật · vận hành · kiểm thử/mã · dữ liệu · nghiệp vụ · giao diện · riêng tư ·
# AI · quy trình · nền tảng.
CONCEPTS = """
mật khẩu | password | passwd
đăng nhập | login | log in | sign in | authentication
xác thực | authentication | authn
phân quyền | authorization | authz | rbac
xác thực hai lớp | đa yếu tố | mfa | 2fa
phiên đăng nhập | session
tài khoản | account
đăng xuất | logout
khoá bí mật | secret | api key | credential
bí mật | secret
rò rỉ | bị lộ | leak
mã hoá | encryption | encrypt
băm | hash
chữ ký | signature | hmac
giả mạo | spoofing | chữ ký
lỗ hổng | vulnerability | cve
tấn công | attack
mã độc | malware
chèn mã | injection
kiểm soát truy cập | access control | idor
mô hình mối đe doạ | threat model
chuỗi cung ứng | supply chain
tường lửa | firewall
nhật ký | log | logging
nhật ký kiểm toán | audit log | audit trail
giám sát | monitoring | quan sát | observability
cảnh báo | alert | alerting
truy vết | trace | tracing
chỉ số | metric
bảng điều khiển | dashboard
sự cố | incident | outage
post mortem | postmortem | rút kinh nghiệm | hậu kiểm | không đổ lỗi | blameless
trực sự cố | on call | oncall
quy trình xử lý | runbook | playbook
sao lưu | backup
khôi phục | restore | phục hồi | recovery
thảm hoạ | disaster | dr
diễn tập | drill
triển khai | deploy | deployment
hoàn tác | rollback | quay lui | đường lùi | lùi bản
phát hành | release
phiên bản | version | semver
lịch sử thay đổi | changelog
môi trường thử | staging
môi trường thật | production | prod
cờ tính năng | feature flag
đường ống | pipeline | ci cd
kiểm thử | test | testing
chập chờn | flaky
độ phủ | coverage
kiểm thử tải | load test | stress test
dữ liệu mẫu | fixture | seed
phân tích tĩnh | static analysis | lint
rà mã | code review | review code
nợ kỹ thuật | technical debt
tài liệu | documentation | docs
quyết định kiến trúc | adr
phụ thuộc | dependency | dependencies | thư viện | library
giấy phép | license | licensing
bản quyền | copyright
mã nguồn mở | open source | oss
thành phần phần mềm | sbom
cập nhật | update | upgrade | nâng cấp
hết hỗ trợ | eol | deprecated | ngừng dùng
bộ nhớ đệm | cache | caching
giới hạn tốc độ | rate limit | chặn spam | throttle
thử lại | retry
quá thời gian | timeout | hết hạn chờ
ngắt mạch | circuit breaker
hàng đợi | queue
tác vụ nền | job nền | background job | cron
gửi trùng | gửi hai lần | idempotency | idempotent | double submit
tranh chấp | race condition | đồng thời | concurrency
giao dịch | transaction
chỉ mục | index
truy vấn | query
cơ sở dữ liệu | database | csdl | db
di trú | migration | migrate
phân trang | pagination | cursor
tìm kiếm | search
hiệu năng | performance | chậm | tối ưu tốc độ
độ trễ | latency
mở rộng quy mô | scaling | scalability | autoscale
chịu tải | load | throughput
chi phí | cost | tốn tiền
ngân sách | budget
thanh toán | payment | checkout
hoàn tiền | refund
hoá đơn | invoice
đối soát | reconcile | reconciliation
tồn kho | inventory | stock
đơn hàng | order
múi giờ | timezone | time zone
làm tròn | rounding
tiền tệ | currency | money
tải lên | upload
tệp đính kèm | attachment
thời gian thực | realtime | websocket | sse
thông báo đẩy | push notification
thư điện tử | email
tích hợp | integration | webhook
giao diện | ui
nền tối | giao diện tối | chế độ tối | dark mode | dark | theme | color scheme
nền sáng | light mode
tương phản | contrast
trợ năng | accessibility | a11y | tiếp cận | khuyết tật
trình đọc màn hình | screen reader | voiceover
bàn phím | keyboard
di động | mobile | điện thoại
màn hình nhỏ | responsive
ngoại tuyến | offline | mất mạng | rớt mạng
chuyển động | animation | motion | hiệu ứng
phông chữ | font | typography
biểu đồ | chart
biểu mẫu | form
kiểm tra đầu vào | validation | validate
trạng thái rỗng | empty state
đang tải | loading | skeleton
thông báo lỗi | error message
đa ngôn ngữ | i18n | l10n | bản địa hoá | dịch thuật
nội dung người dùng | ugc
kiểm duyệt | moderation
quyền riêng tư | riêng tư | privacy
dữ liệu cá nhân | pii | personal data
dữ liệu khách | dữ liệu người dùng | dữ liệu cá nhân
vi phạm dữ liệu | lộ dữ liệu | data breach | rò rỉ dữ liệu
thông báo vi phạm | khai báo sự cố | báo cơ quan
đồng ý | consent | cookie
xoá dữ liệu | delete data | quyền được xoá
thời hạn lưu | retention | lưu giữ
tuân thủ | compliance
kiểm toán | audit
pháp luật | quy định | regulation
trẻ em | children
bệnh nhân | patient
học sinh | student
người thuê | tenant | đa khách hàng | multitenant
trí tuệ nhân tạo | ai
mô hình ngôn ngữ | llm
tác tử | agent
câu lệnh | prompt
ảo giác | bịa | hallucination
đánh giá mô hình | eval | evaluation
tinh chỉnh | fine tuning
truy hồi | rag | retrieval
rào chắn | guardrail
ngữ cảnh | context
tiêu chí chấp nhận | acceptance criteria
ước lượng | estimate | estimation
lộ trình | roadmap
ưu tiên | priority | prioritization
rủi ro | risk
bàn giao | handover | handoff
làm quen | onboarding
nhánh | branch
yêu cầu gộp | pull request | pr
gộp nhánh | merge
hạ tầng | infrastructure | iac
máy chủ | server
tên miền | domain | dns
chứng chỉ | certificate | tls | https
vùng chứa | container | docker
quyền tối thiểu | least privilege
ứng dụng máy tính | desktop
thiết bị nhúng | firmware | iot
trò chơi | game
hợp đồng thông minh | smart contract
dòng lệnh | cli
"""

Form = Callable[[str], str]


class FindError(Exception):
    """Không đọc được đầu vào hoặc đầu vào không dùng được: exit 2."""


@functools.cache
def _stem(word: str) -> str:
    """Số nhiều tiếng Anh về số ít; âm tiết tiếng Việt không kết thúc bằng `s` nên không bị đụng."""
    if not word.isascii() or len(word) <= 3 or word.endswith("ss") or not word.endswith("s"):
        return word
    return word[:-3] + "y" if word.endswith("ies") else word[:-1]


@functools.cache
def toned(word: str) -> str:
    """Khoá có dấu: chữ cái + dấu thanh tách riêng, để vị trí đặt dấu không còn ý nghĩa."""
    marks = unicodedata.normalize("NFD", word)
    base = unicodedata.normalize("NFC", "".join(c for c in marks if c not in TONES))
    return _stem(base) + "".join(c for c in marks if c in TONES)


@functools.cache
def folded(word: str) -> str:
    """Khoá không dấu."""
    marks = unicodedata.normalize("NFD", word.replace("đ", "d"))
    return _stem("".join(c for c in marks if not unicodedata.combining(c)))


def words(text: str) -> list[str]:
    return WORD_RE.findall(unicodedata.normalize("NFC", text).casefold())


@dataclasses.dataclass(frozen=True)
class Entry:
    id: str
    level: str
    scale: str | None
    text: str
    path: str
    line: int
    title: str
    heading: str
    fields: dict[str, str]  # tên trường trong WEIGHTS → chữ


def _headings(core: Any, doc: Any) -> dict[int, str]:
    """Số dòng của mục → chuỗi đề mục bao nó (bỏ `# tiêu đề trang` và đề mục chung "Checklist")."""
    stack: dict[int, str] = {}
    found: dict[int, str] = {}
    for number, line in core._lines_outside_fences(doc.body, doc.body_offset + 1):
        if match := core.HEADING_RE.match(line):
            depth = len(match[1])
            stack = {level: name for level, name in stack.items() if level < depth}
            stack[depth] = match[2]
        else:
            found[number] = " / ".join(n for level, n in stack.items() if level > 1 and n != GENERIC_HEADING)
    return found


def load_entries(core: Any, framework: Path) -> tuple[list[Entry], list[str]]:
    """(mọi mục yêu cầu của khung, lỗi đọc của từng tệp)."""
    try:
        docs, errors = core.load_docs(framework)
    except (OSError, UnicodeDecodeError) as exc:
        raise FindError(f"không đọc được {framework}: {exc}") from exc
    entries: list[Entry] = []
    for doc in docs:
        if not doc.items:
            continue
        headings = _headings(core, doc)
        for item in doc.items:
            body = core.NORM_TAIL_RE.split(item.text, maxsplit=1)[0]
            heading = headings.get(item.line, "")
            fields = {
                "mục": body,
                "đề mục": heading,
                "module": doc.title,
                "tệp": doc.rel,
                "ghi chú": item.text[len(body) :],
            }
            path = f"{doc.rel}.md"
            entries.append(
                Entry(item.id, item.level, item.scale, item.text, path, item.line, doc.title, heading, fields)
            )
    if not entries:
        raise FindError(f"không có mục yêu cầu nào trong {framework}")
    return entries, list(errors)


def statuses(core: Any, blueprint: Path) -> tuple[dict[str, str], list[str]]:
    """(ID → `open`/`done`/`skipped`, cảnh báo) từ blueprint và backlog nó khai."""
    names = {mark: name for name, marks in STATUSES.items() for mark in marks}
    found: dict[str, str] = {}
    warnings: list[str] = []
    for number, path in enumerate(core.blueprint_files(blueprint)):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            if number == 0:
                raise FindError(f"không đọc được {path}: {type(exc).__name__}") from exc
            warnings.append(f"không đọc được backlog {path.name}: {type(exc).__name__}")
            continue
        for line in text.splitlines():
            if match := core.ITEM_RE.match(line):
                found[match["id"]] = names[match["state"]]
    return found, warnings


@dataclasses.dataclass(frozen=True)
class Query:
    form: Form
    shown: dict[str, str]  # khoá → chữ người dùng gõ
    sequence: list[str]  # mọi âm tiết theo thứ tự, để so cụm
    terms: list[str]  # âm tiết được tính điểm, không trùng
    pairs: list[tuple[str, str]]
    synonyms: list[tuple[list[tuple[str, ...]], list[tuple[tuple[str, ...], str]]]]  # (cách gọi đã gõ, còn lại)


def _keys(form: Form, text: str) -> tuple[str, ...]:
    return tuple(form(w) for w in words(text))


def _grams(keys: Sequence[str], size: int) -> set[tuple[str, ...]]:
    return {tuple(keys[i : i + size]) for i in range(len(keys) - size + 1)}


def _contains(keys: Sequence[str], phrase: tuple[str, ...]) -> bool:
    return phrase in _grams(keys, len(phrase))


def concepts() -> list[list[str]]:
    return [[name.strip() for name in line.split("|")] for line in CONCEPTS.strip().splitlines()]


def parse_query(raw: Sequence[str]) -> Query:
    typed = words(" ".join(raw))
    form = folded if all(folded(w) == _stem(w) for w in typed) else toned
    sequence = [form(w) for w in typed]
    stop = {form(w) for w in words(STOPWORDS)}
    terms = list(dict.fromkeys(k for k in sequence if k not in stop)) or list(dict.fromkeys(sequence))
    pairs = list(dict.fromkeys(p for p in zip(sequence, sequence[1:]) if not stop.issuperset(p)))
    synonyms = []
    for names in concepts():
        phrases = [(_keys(form, name), name) for name in names]
        here = [phrase for phrase, _ in phrases if _contains(sequence, phrase)]
        if here:
            synonyms.append((here, [(phrase, name) for phrase, name in phrases if phrase not in here]))
    shown: dict[str, str] = {}
    for key, word in zip(sequence, typed):
        shown.setdefault(key, word)
    return Query(form, shown, sequence, terms, pairs, synonyms)


@dataclasses.dataclass(frozen=True)
class Indexed:
    keys: dict[str, tuple[str, ...]]
    grams: dict[str, set[tuple[str, ...]]]
    vocabulary: set[str]


def _index(form: Form, entry: Entry) -> Indexed:
    keys = {name: _keys(form, text) for name, text in entry.fields.items()}
    grams = {name: _grams(k, 2) for name, k in keys.items()}
    return Indexed(keys, grams, {k for found in keys.values() for k in found})


def _has(doc: Indexed, name: str, phrase: tuple[str, ...]) -> bool:
    """Trường `name` có cụm này: một âm tiết thì có mặt, nhiều âm tiết thì mọi cặp liền nhau đều có."""
    if len(phrase) == 1:
        return phrase[0] in doc.keys[name]
    return _grams(phrase, 2) <= doc.grams[name]


def _typed_value(query: Query, phrase: tuple[str, ...], idf: Callable[[str], float]) -> float:
    """Giá trị của chính chữ người dùng gõ nếu khớp: cách gọi tương đương được tính ít nhất bằng chừng đó."""
    value = sum(idf(k) for k in phrase if k in query.terms)
    # cùng cách cộng của cụm ở `_score`: n âm tiết có n-1 cặp, mỗi cặp được trung bình IDF
    return value * (1 + PHRASE_BONUS * (len(phrase) - 1) / len(phrase))


def _score(query: Query, doc: Indexed, idf: Callable[[str], float], length: float) -> tuple[float, list[str]]:
    """(điểm, lý do khớp) của một mục; `length` = độ dài chữ của mục so với trung bình (mục dài khớp ngẫu nhiên hơn)."""
    weights = {**WEIGHTS, "mục": WEIGHTS["mục"] / (0.5 + 0.5 * length)}
    score = 0.0
    covered: set[str] = set()
    why: list[str] = []
    for term in query.terms:
        found = [name for name in weights if term in doc.keys[name]]
        if found:
            score += idf(term) * sum(weights[name] for name in found)
            covered.add(term)
            why.append(f"{query.shown[term]}: {', '.join(found)}")
    for pair in query.pairs:
        found = [name for name in weights if pair in doc.grams[name]]
        if found:
            score += PHRASE_BONUS * (idf(pair[0]) + idf(pair[1])) / 2 * sum(weights[name] for name in found)
            why.append(f"cụm “{query.shown[pair[0]]} {query.shown[pair[1]]}”: {', '.join(found)}")
    for here, others in query.synonyms:  # mỗi khái niệm chỉ tính cách gọi khớp mạnh nhất, không cộng dồn
        best: tuple[float, list[str], str] = (0.0, [], "")
        for there, name_there in others:
            found = [n for n in weights if _has(doc, n, there) and not any(_has(doc, n, h) for h in here)]
            worth = max(sum(map(idf, there)), *(_typed_value(query, h, idf) for h in here))
            gain = worth * sum(weights[n] for n in found)
            if gain > best[0]:
                best = (gain, found, name_there)
        gain, found, name_there = best
        if found:
            score += SYNONYM_WEIGHT * gain
            covered.update(k for phrase in here for k in phrase if k in query.terms)
            why.append(f"đồng nghĩa “{name_there}”: {', '.join(found)}")
    return score * (0.3 + 0.7 * len(covered) / len(query.terms)), why


def split_ids(raw: Sequence[str], ids: Sequence[str]) -> tuple[dict[str, tuple[int, str]], list[str]]:
    """(ID → (bậc, lý do), phần còn lại của câu hỏi). Bậc 2: khớp trọn; bậc 1: khớp tiền tố."""
    tokens = " ".join(raw).split()
    hits: dict[str, tuple[int, str]] = {}
    rest: list[str] = []
    for token in tokens:
        word = token.strip(".,;:()[]`'\"?!*")
        wanted = word.upper()
        alone = len(tokens) == 1 and len(word) > 1 and word.isupper()
        exact = wanted in ids
        prefixed = ("-" in word or alone) and ID_WORD_RE.fullmatch(word)
        matched = [i for i in ids if i == wanted or (not exact and prefixed and i.startswith(wanted))]
        for item_id in matched:
            tier = (2, f"ID trọn {wanted}") if exact else (1, f"tiền tố ID {wanted}")
            hits[item_id] = max(hits.get(item_id, tier), tier)
        if not matched:
            rest.append(token)
    return hits, rest


def rank(entries: Sequence[Entry], raw: Sequence[str]) -> list[tuple[Entry, float, list[str]]]:
    """Mục khớp câu hỏi, tốt nhất trước. Câu hỏi không có chữ nào → mọi mục theo ID."""
    ordered = sorted(entries, key=lambda e: e.id)
    if not " ".join(raw).strip():
        return [(e, 0.0, []) for e in ordered]
    hits, rest = split_ids(raw, [e.id for e in ordered])
    query = parse_query(rest)
    scored: dict[str, tuple[float, list[str]]] = {}
    if query.terms:
        docs = [_index(query.form, e) for e in ordered]
        frequency: dict[str, int] = {}
        for doc in docs:
            for key in doc.vocabulary:
                frequency[key] = frequency.get(key, 0) + 1
        total = len(docs)

        def idf(key: str) -> float:
            seen = frequency.get(key, 0)
            return math.log(1 + (total - seen + 0.5) / (seen + 0.5))

        average = sum(len(d.keys["mục"]) for d in docs) / total or 1.0
        for entry, doc in zip(ordered, docs):
            score, why = _score(query, doc, idf, len(doc.keys["mục"]) / average)
            if score > 0:
                factor = RETIRED_FACTOR if entry.text.startswith(RETIRED_PREFIX) else 1.0
                scored[entry.id] = (score * factor, why)
    found = []
    for entry in ordered:
        tier, reason = hits.get(entry.id, (0, ""))
        score, why = scored.get(entry.id, (0.0, []))
        if tier or score:
            found.append((tier, score, entry, [reason, *why] if tier else why))
    found.sort(key=lambda row: (-row[0], -row[1], row[2].id))
    return [(entry, round(score, 4), why) for _, score, entry, why in found]


def _blueprint(core: Any, args: argparse.Namespace) -> tuple[dict[str, str] | None, list[str]]:
    path = args.blueprint or core.project_dir() / "BLUEPRINT.md"
    if args.blueprint is None and not path.exists():
        if args.status:
            raise FindError(f"--status cần blueprint; không có {path}")
        return None, []
    return statuses(core, path)


def search(core: Any, args: argparse.Namespace) -> tuple[list[dict[str, Any]], int, list[str]]:
    """(kết quả đã cắt theo --limit, tổng số khớp, cảnh báo)."""
    entries, errors = load_entries(core, args.framework)
    state, warnings = _blueprint(core, args)
    if args.level:
        entries = [e for e in entries if e.level == args.level]
    if args.status:
        assert state is not None  # _blueprint đã báo lỗi khi thiếu
        entries = [e for e in entries if state.get(e.id, "none") == args.status]
    ranked = rank(entries, args.query)
    results = [
        {
            "id": e.id,
            "level": e.level,
            "scale": e.scale,
            "status": None if state is None else state.get(e.id, "none"),
            "path": e.path,
            "line": e.line,
            "module": e.title,
            "heading": e.heading,
            "text": e.text,
            "score": score,
            "matched": why,
        }
        for e, score, why in ranked[: args.limit]
    ]
    return results, len(ranked), errors + warnings


def _render(result: dict[str, Any]) -> str:
    level = result["level"] + (f"@{result['scale']}" if result["scale"] else "")
    state = f"  [{result['status']}]" if result["status"] else ""
    text = result["text"]
    if len(text) > TEXT_SHOWN:
        text = text[:TEXT_SHOWN].rstrip() + "…"
    lines = [f"{result['id']}  {level}{state}  {result['path']}:{result['line']}", f"  {text}"]
    if result["matched"]:
        lines.append(f"  khớp: {'; '.join(result['matched'])}")
    return "\n".join(lines)


def run(core: Any, args: argparse.Namespace) -> int:
    """Exit 0 có kết quả · 1 không có · 2 đầu vào sai hoặc không đọc được."""
    if not words(" ".join(args.query)) and not (args.level or args.status):
        print("✗ cần chữ cần tìm, --level hoặc --status", file=sys.stderr)
        return 2
    try:
        results, total, warnings = search(core, args)
    except FindError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    for warning in warnings:
        print(f"⚠ {warning}", file=sys.stderr)
    query = " ".join(args.query)
    if args.json:
        print(json.dumps({"query": query, "total": total, "results": results}, ensure_ascii=False, indent=2))
    elif results:
        print("\n".join([*map(_render, results), f"{len(results)}/{total} mục khớp"]))
    if not results:
        print(f"✗ không có yêu cầu nào khớp “{query}” với bộ lọc đã chọn", file=sys.stderr)
    return 0 if results else 1


def _limit(raw: str) -> int:
    value = int(raw)
    if value < 1:
        raise argparse.ArgumentTypeError("cần số nguyên từ 1")
    return value


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("query", nargs="*", metavar="CHỮ", help="chữ, ID hoặc tiền tố ID cần tìm")
    parser.add_argument("--level", type=str.upper, choices=("MUST", "SHOULD", "MAY"), help="mức ghi trong khung")
    parser.add_argument(
        "--status", choices=tuple(STATUSES), help="trạng thái trong blueprint (none: không có trong blueprint)"
    )
    parser.add_argument("--blueprint", type=Path, help="mặc định: BLUEPRINT.md ở gốc dự án, nếu có")
    parser.add_argument("--limit", type=_limit, default=LIMIT, help=f"số kết quả tối đa (mặc định {LIMIT})")
    parser.add_argument("--json", action="store_true", help="đầu ra JSON")


def register(sub: Any, core: Any) -> None:
    parser = sub.add_parser("find", help="tìm yêu cầu của khung theo chữ, ID, mức, trạng thái")
    add_arguments(parser)
    parser.set_defaults(fn=lambda args: run(core, args))


def main(argv: Sequence[str] | None = None) -> int:
    import xt

    parser = argparse.ArgumentParser(prog="xt_find.py", description="Tìm yêu cầu của khung")
    parser.add_argument("--framework", type=Path, default=xt.DEFAULT_FRAMEWORK, help="thư mục framework/")
    add_arguments(parser)
    return run(xt, parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
