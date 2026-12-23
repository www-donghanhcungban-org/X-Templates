"""Bộ chạy đo sản phẩm: dựng cùng một đề bằng hai nhánh rồi chấm bằng bộ nghiệm thu ẩn (T-5844; R-74). Chỉ stdlib.

Dùng lại thay vì viết lại: tạo thư mục cặp bằng `docs/ops/design-first-bench/round2.py` (`prepare`), định giá usage và phê duyệt
bằng `paired_bench.py`, luật quyết bằng `bench_power.decide`. Khác `paired_bench.py`: công cụ đó phát lại task của repo khung.

Không có đường chạy trả phí mặc định. `run` chỉ gọi lệnh agent khi đủ: lệnh agent và trần USD nằm trong manifest (cả hai bắt
buộc khai lúc tạo), chủ dự án duyệt đúng sha256 của manifest kèm mã quyết định mở lại D-889, và `--cap-usd` gõ lại đúng trần.

Từ chối và KHÔNG ghi kết quả khi: thiếu usage hay không định giá được, vượt trần, hoặc sai băm (bộ nghiệm thu, đề, gói mẫu, luật).
Tiền đã tiêu ở lượt bị từ chối vẫn có thật, nên sổ chi `<kết quả>.spend` ghi mọi lượt trước khi gọi agent; lượt mở mà không có số
tiền thì mọi lượt sau bị từ chối. Trần mỗi lượt được giữ chỗ trước khi chạy; bộ chạy không cắt được tiền giữa lượt, lệnh agent phải
tự giữ `XT_BENCH_RUN_CAP_USD`.

Hợp đồng lệnh agent: chạy trong thư mục nhánh, in ra stdout một object JSON `{"finished": bool, "usage": [...]}`; `usage` có dạng
của `paired_bench.py`. Agent không nhận đường dẫn bộ nghiệm thu. Bộ nghiệm thu là thư mục có `suite.json`
(`{"command": [...], "cases": {mã: nghiêm trọng?}, "mutants": {mã: nghiêm trọng?}}`), `reference/` và `mutants/<mã>/`; lệnh nhận
thêm đường dẫn bản dựng, in `{mã ca: đạt?}`."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Final, TypeGuard

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xt
import xt_cost_ingest as ci
import xt_flow

from xt_eng import bench_power as bp
from xt_eng import paired_bench as pb

Doc = dict[str, Any]
SCHEMA: Final = 1
TASK: Final = "T-5844"
REPO: Final = Path(__file__).resolve().parent.parent.parent
ROUND2: Final = REPO / "docs" / "ops" / "design-first-bench" / "round2.py"
CLOSED: Final = ("D-802", "D-889")  # hai quyết định đang khoá chạy thật: không dùng làm mã mở lại
DECISION_RE: Final = re.compile(r"D-[0-9]{3,5}")
NOT_BUILD: Final = shutil.ignore_patterns("node_modules", "reference", ".git", "__pycache__")
SUITE_TIMEOUT: Final = 900


class Refused(Exception):
    """Lý do từ chối; nơi ném ra chưa ghi kết quả nào."""


def tree_sha(root: Path) -> str:
    """sha256 của cây thư mục: đường tương đối, loại và nội dung từng tệp; liên kết tính theo đích, không đi theo."""
    acc = hashlib.sha256()
    if not root.is_dir():
        raise Refused(f"không có thư mục {root.name}")
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            row = ("link", rel, os.readlink(path))
        elif path.is_file():
            row = ("file", rel, hashlib.sha256(path.read_bytes()).hexdigest())
        else:
            row = ("dir", rel, "")
        acc.update((json.dumps(row) + "\n").encode())
    return acc.hexdigest()


def round2() -> Any:
    """Bộ tạo cặp của phép đo Design-First; nạp theo đường dẫn vì nó nằm cạnh tài liệu của phép đo đó."""
    spec = importlib.util.spec_from_file_location("bench_round2", ROUND2)
    if spec is None or spec.loader is None:
        raise ImportError("không nạp được round2.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- Chạy lệnh ngoài -------------------------------------------------------------------------------------------------


def call(argv: Sequence[str], cwd: Path, env: Mapping[str, str], timeout: float, log: Path) -> tuple[int | None, str]:
    """(mã thoát, stdout); quá giờ → mã None và dừng cả nhóm tiến trình. stderr vào `log`, không vào kết quả."""
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as out, log.open("ab") as err:
        try:
            proc = subprocess.Popen(
                list(argv),
                cwd=cwd,
                env=dict(env),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                start_new_session=True,
            )
        except OSError as exc:
            raise Refused(f"không chạy được lệnh: {exc.strerror}") from exc
        code: int | None
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            xt._stop_group(proc)
            code = None
        finally:  # tiến trình con còn sống có thể tiếp tục tiêu tiền hay sửa bản dựng lúc đang chấm
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        out.seek(0)
        return code, out.read()


def parse_object(text: str) -> Doc | None:
    try:
        doc = json.loads(text)
    except (ValueError, RecursionError):
        return None
    return doc if isinstance(doc, dict) else None


# --- Bộ nghiệm thu ẩn ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Suite:
    root: Path
    command: tuple[str, ...]
    cases: dict[str, bool]
    mutants: dict[str, bool]


def _flags(raw: object) -> dict[str, bool] | None:
    ok = isinstance(raw, dict) and all(isinstance(v, bool) and re.fullmatch(r"[\w-]+", k) for k, v in raw.items())
    return dict(raw) if ok and isinstance(raw, dict) else None


def load_suite(root: Path) -> Suite:
    doc = pb.load_json(root / "suite.json") or {}
    command, cases, mutants = doc.get("command"), _flags(doc.get("cases")), _flags(doc.get("mutants"))
    if not (isinstance(command, list) and command and all(isinstance(a, str) for a in command)):
        raise Refused("suite.json thiếu `command`")
    if cases is None or mutants is None:
        raise Refused("suite.json thiếu `cases` hay `mutants` dạng {mã: true/false}")
    return Suite(root, tuple(command), cases, mutants)


def grade(suite: Suite, build: Path, log: Path) -> dict[str, bool]:
    """Kết quả từng ca trên một bản dựng. Lệnh hỏng, quá giờ hay in ca lạ là lỗi của bộ đo, không phải điểm 0."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    code, text = call([*suite.command, str(build)], suite.root, env, SUITE_TIMEOUT, log)
    results = _flags(parse_object(text))
    if code != 0 or results is None or set(results) != set(suite.cases):
        raise Refused("bộ nghiệm thu không trả đủ kết quả từng ca")
    return results


def verify_suite(root: Path, log: Path) -> str:
    """Chạy bộ nghiệm thu trên bản tham chiếu và mọi đột biến; trả sha256 khi bộ bắt được lỗi, không thì từ chối."""
    root = root.resolve()
    before, suite = tree_sha(root), load_suite(root)
    reference = grade(suite, root / "reference", log)
    mutants = {m: bp.Mutant(bad, grade(suite, root / "mutants" / m, log)) for m, bad in suite.mutants.items()}
    errs = bp.suite_errors(suite.cases, reference, mutants)
    if tree_sha(root) != before:
        errs.append("bộ nghiệm thu tự đổi nội dung khi chạy")
    if errs:
        raise Refused("bộ nghiệm thu không dùng được: " + "; ".join(errs))
    return before


# --- Manifest --------------------------------------------------------------------------------------------------------


def pinned_tree(path: Path | None) -> Doc | None:
    return None if path is None else {"path": str(path.resolve()), "sha256": tree_sha(path)}


def brief_root(brief: str) -> Path:
    root: Path = round2().FIXTURES
    path = (root / brief).resolve()
    if not path.is_relative_to(root.resolve()):
        raise Refused(f"đề {brief} nằm ngoài bộ đề")
    return path


def build_manifest(args: argparse.Namespace, prices: ci.Prices, log: Path) -> Doc:
    pairs: list[Doc] = []
    checked: dict[Path, str] = {}
    for i, (brief, raw) in enumerate(args.pair):
        row = {"pair": f"P-{i + 1:02d}", "brief": brief, "brief_sha256": tree_sha(brief_root(brief))}
        suite = raw.resolve()
        if suite not in checked:
            checked[suite] = verify_suite(suite, log)
        row |= {"suite": str(suite), "suite_sha256": checked[suite]}
        pairs.append(row | {"order": list(pb.ARMS if i % 2 == 0 else pb.ARMS[::-1])})
    return {
        "schema": SCHEMA,
        "task": TASK,
        "rule_sha256": bp.rule_sha(),
        "agent": shlex.split(args.agent),
        "host": args.host,
        "prices": pb.prices_doc(prices),
        "starter": pinned_tree(args.starter),
        "process": pinned_tree(args.process),
        "budget": {"cap_usd": args.cap_usd, "run_cap_usd": args.run_cap_usd, "run_timeout_s": args.run_timeout},
        "pairs": pairs,
    }


def _positive(value: object) -> TypeGuard[float]:
    return xt_flow._amount(value) and value > 0


def budget_errors(budget: Doc) -> list[str]:
    cap, each, timeout = (budget.get(k) for k in ("cap_usd", "run_cap_usd", "run_timeout_s"))
    if not (_positive(cap) and _positive(each) and _positive(timeout)):
        return ["trần USD, trần mỗi lượt và hạn giờ phải là số dương, khai tường minh"]
    return [] if each <= cap else ["trần mỗi lượt lớn hơn trần tổng"]


def manifest_errors(m: Doc | None, prices: ci.Prices) -> list[str]:
    if m is None or m.get("schema") != SCHEMA or m.get("task") != TASK:
        return ["thiếu manifest hay manifest không đúng schema T-5844"]
    try:
        briefs = [p["brief"] for p in m["pairs"]]
        checks = (
            (m["rule_sha256"] != bp.rule_sha(), "luật quyết đã đổi so với lúc ghi manifest"),
            (m["prices"] != pb.prices_doc(prices), "bảng giá khác bảng đã ghi trong manifest"),
            (not prices.models, "bảng giá rỗng: không định giá được"),
            (not m["agent"], "manifest không khai lệnh agent"),
            (len(briefs) < bp.STAGE1, f"cần ít nhất {bp.STAGE1} cặp cho chặng 1, có {len(briefs)}"),
            (len(set(briefs)) != len(briefs), "mỗi cặp phải một đề riêng"),
        )
        return [why for bad, why in checks if bad] + budget_errors(m["budget"])
    except (KeyError, TypeError, AttributeError):
        return ["manifest thiếu trường bắt buộc"]


def approval_errors(m: Doc, approval: Doc | None, cap: float | None) -> list[str]:
    """Phê duyệt chi tiền: người duyệt, đúng manifest, mã quyết định mở lại, và trần gõ lại khớp."""
    errs = pb.approval_errors(m, approval)
    decision = (approval or {}).get("decision")
    if not (isinstance(decision, str) and DECISION_RE.fullmatch(decision)) or decision in CLOSED:
        errs.append("phê duyệt thiếu mã quyết định mở lại phép đo trả phí (D-889 đang khoá)")
    if cap != m["budget"]["cap_usd"]:
        errs.append("--cap-usd phải khai và khớp trần trong manifest")
    return errs


# --- Sổ chi và kết quả -----------------------------------------------------------------------------------------------


def append(path: Path, row: Doc) -> None:
    """Một dòng JSON, đẩy xuống đĩa trước khi đi tiếp: sổ chi phải có mặt trước khi tiền ra."""
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def spend_path(results: Path) -> Path:
    return results.with_name(results.name + ".spend")


def read_rows(path: Path, manifest_sha: str) -> list[Doc]:
    try:
        rows, bad = pb.load_results(path if path.exists() else None)
    except (OSError, UnicodeError) as exc:
        raise Refused(f"không đọc được {path.name}") from exc
    if bad or any(r.get("manifest_sha256") != manifest_sha for r in rows):
        raise Refused(f"{path.name} có dòng hỏng hay thuộc manifest khác")
    return rows


def _result_ok(r: Doc, suites: Mapping[str, str]) -> bool:
    quality, pair = r.get("quality"), r.get("pair")
    numbers = _positive(r.get("usd")) and xt_flow._amount(quality) and quality <= 1
    known = isinstance(pair, str) and r.get("suite_sha256") == suites.get(pair)
    return numbers and known and r.get("arm") in pb.ARMS and isinstance(r.get("critical"), bool)


def result_rows(m: Doc, path: Path) -> list[Doc]:
    """Kết quả đã ghi; dòng thiếu số hay chấm bằng bộ nghiệm thu khác băm → từ chối cả tệp."""
    rows = read_rows(path, pb.sha256(pb.canon(m)))
    suites = {p["pair"]: p["suite_sha256"] for p in m["pairs"]}
    if not all(_result_ok(r, suites) for r in rows):
        raise Refused(f"{path.name} có kết quả thiếu số hay chấm bằng bộ nghiệm thu sai băm")
    return rows


def spend_rows(m: Doc, results: Path) -> list[Doc]:
    path = spend_path(results)
    rows = read_rows(path, pb.sha256(pb.canon(m)))
    if not all(isinstance(r.get("attempt"), str) and r.get("state") in ("start", "end") for r in rows):
        raise Refused(f"{path.name} có dòng không hợp lệ")
    return rows


def spent(rows: Sequence[Doc]) -> Fraction:
    """Tổng đã tiêu; có lượt mở mà không biết số tiền → từ chối (không đếm được chi phí)."""
    ends = {r["attempt"]: r.get("usd") for r in rows if r["state"] == "end"}
    unknown = [r["attempt"] for r in rows if r["state"] == "start" and not xt_flow._amount(ends.get(r["attempt"]))]
    if unknown:
        raise Refused(f"lượt {unknown[0]} trong sổ chi không rõ số tiền: đối chiếu hoá đơn rồi mở manifest mới")
    return sum((Fraction(str(v)) for v in ends.values()), Fraction())


@contextlib.contextmanager
def only_runner(results: Path) -> Iterator[None]:
    """Một bộ chạy mỗi lúc cho một tệp kết quả: hai bộ chạy cùng đọc sổ chi sẽ cùng thấy còn tiền."""
    fc = xt._fcntl()
    if fc is None:
        raise Refused("nền tảng không có flock: không giữ được trần khi chạy song song")
    with results.with_name(results.name + ".lock").open("a") as fh:
        try:
            fc.flock(fh.fileno(), fc.LOCK_EX | fc.LOCK_NB)
        except OSError as exc:
            raise Refused("một bộ chạy khác đang dùng tệp kết quả này") from exc
        yield


# --- Một lượt --------------------------------------------------------------------------------------------------------


def completed(m: Doc, rows: Sequence[Doc]) -> list[bp.Pair]:
    """Các cặp đủ hai nhánh, theo thứ tự manifest, dừng ở cặp dở đầu tiên."""
    by = {(r["pair"], r["arm"]): r for r in rows}
    out = []
    for p in m["pairs"]:
        a, b = by.get((p["pair"], "A")), by.get((p["pair"], "B"))
        if a is None or b is None:
            break
        out.append(bp.Pair(a["usd"], b["usd"], a["quality"], b["quality"], b["critical"]))
    return out


def next_run(m: Doc, rows: Sequence[Doc]) -> tuple[Doc, str] | None:
    """Lượt kế theo lịch; None khi luật đã kết luận. Hết đề mà luật còn cần cặp → từ chối."""
    if bp.decide(completed(m, rows)).result != bp.MORE:
        return None
    done = {(r["pair"], r["arm"]) for r in rows}
    for p in m["pairs"]:
        for arm in p["order"]:
            if (p["pair"], arm) not in done:
                return p, arm
    raise Refused("hết cặp trong manifest mà luật còn cần thêm: chưa đủ dữ kiện để kết luận")


def check_pins(m: Doc, pair: Doc) -> None:
    """Đề, bộ nghiệm thu và hai cây dùng chung phải đúng băm đã duyệt."""
    pins = [("bộ nghiệm thu", Path(pair["suite"]), pair["suite_sha256"])]
    pins.append(("đề", brief_root(pair["brief"]), pair["brief_sha256"]))
    pins += [
        (label, Path(t["path"]), t["sha256"])
        for label, t in (("gói mẫu", m["starter"]), ("quy trình", m["process"]))
        if t
    ]
    for label, path, want in pins:
        if tree_sha(path) != want:
            raise Refused(f"sai băm {label}: nội dung khác lúc ghi manifest")


def overlay(tree: Doc | None, target: Path) -> None:
    """Chép cây dùng chung vào thư mục nhánh; trùng tên với đề hay cây trước thì từ chối thay vì ghi đè."""
    for item in sorted(Path(tree["path"]).iterdir()) if tree else []:
        if (target / item.name).exists():
            raise Refused(f"trùng tên khi chép vào bản dựng: {item.name}")
        if item.is_dir():
            shutil.copytree(item, target / item.name, symlinks=True)
        else:
            shutil.copy2(item, target / item.name)


def prepare(m: Doc, pair: Doc, arm: str, home: Path) -> Path:
    """Thư mục sạch cho một lượt, dựng bằng `round2.prepare`; nhánh B có thêm `reference/` và cây quy trình."""
    target = Path(round2().prepare(home, pair["pair"], pair["brief"])["dirs"][arm.lower()])
    overlay(m["starter"], target)
    if arm == "B":
        overlay(m["process"], target)
    return target


def agent_env(m: Doc, attempt: str, arm: str) -> dict[str, str]:
    return {
        **os.environ,
        "XT_BENCH_RUN": attempt,
        "XT_BENCH_ARM": arm,
        "XT_BENCH_RUN_CAP_USD": str(m["budget"]["run_cap_usd"]),
    }


def usage_cost(doc: Doc, prices: ci.Prices) -> Fraction:
    usd, _ = pb.run_cost(doc, prices)
    if not usd:
        raise Refused("lượt thiếu usage hay không định giá được: không ước lượng, không ghi kết quả")
    return usd


def score(pair: Doc, build: Path, home: Path) -> Doc:
    """Chấm trên bản sao, sau khi kiểm lại băm: agent chạy cùng máy nên có thể đã đổi bộ nghiệm thu."""
    root = Path(pair["suite"])
    if tree_sha(root) != pair["suite_sha256"]:
        raise Refused("sai băm bộ nghiệm thu sau khi agent chạy")
    suite, copy = load_suite(root), home / "graded"
    shutil.copytree(build, copy, ignore=NOT_BUILD, symlinks=True)
    results = grade(suite, copy, home / "suite.log")
    critical = any(not results[c] for c, grave in suite.cases.items() if grave)
    return {"cases": results, "quality": sum(results.values()) / len(results), "critical": critical}


def run_one(m: Doc, pair: Doc, arm: str, args: argparse.Namespace, prices: ci.Prices) -> str:
    """Một lượt: giữ chỗ trần → mở sổ chi → gọi agent → ghi tiền → chấm → ghi kết quả. Lỗi ở bước nào thì bước sau không có."""
    sha = pb.sha256(pb.canon(m))
    ledger = spend_path(args.results)
    rows = spend_rows(m, args.results)
    cap, each = (Fraction(str(m["budget"][k])) for k in ("cap_usd", "run_cap_usd"))
    before = spent(rows)
    if before + each > cap:
        raise Refused(f"đã tiêu {float(before):.2f} USD, thêm một lượt có thể vượt trần {float(cap):g} USD")
    check_pins(m, pair)
    attempt = f"{pair['pair']}{arm}-{sum(r['state'] == 'start' for r in rows) + 1:03d}"
    home = args.work.resolve() / attempt
    build = prepare(m, pair, arm, home)
    row = {"manifest_sha256": sha, "attempt": attempt}
    started, t0 = pb.utc_now().isoformat(), time.monotonic()
    append(ledger, row | {"state": "start", "at": started, "usd": None})
    code, text = call(m["agent"], build, agent_env(m, attempt, arm), m["budget"]["run_timeout_s"], home / "agent.log")
    wall = round(time.monotonic() - t0, 1)
    doc = parse_object(text) or {}
    usd = usage_cost(doc, prices)
    append(ledger, row | {"state": "end", "usd": round(float(usd), 6)})
    if usd > each or before + usd > cap:
        raise Refused(f"lượt {attempt} tốn {float(usd):.2f} USD, vượt trần: không ghi kết quả")
    result = row | {"pair": pair["pair"], "arm": arm, "started": started, "wall_s": wall, "usd": float(usd)}
    result |= {"finished": code == 0 and doc.get("finished") is True, "suite_sha256": pair["suite_sha256"]}
    append(args.results, result | score(pair, build, home))
    return attempt


# --- Lệnh ------------------------------------------------------------------------------------------------------------


def status_lines(m: Doc, rows: Sequence[Doc], used: Fraction) -> list[str]:
    """Trước khi luật kết luận chỉ in số đếm: nhìn số giữa chừng là phá luật đã đăng ký."""
    pairs = completed(m, rows)
    v = bp.decide(pairs)
    lines = [
        f"- Đã tiêu {float(used):.2f} / {m['budget']['cap_usd']:g} USD; {len(pairs)} cặp xong, luật cần {v.pairs}."
    ]
    if v.result == bp.MORE:
        return [*lines, f"- Chưa kết luận: {v.why}. Không in số so sánh trước khi đủ cặp."]
    lines += [f"- Kết luận: **{v.result}** — {v.why}.", "", "| Cặp | USD A | USD B | Nghiệm thu A | Nghiệm thu B |"]
    lines.append("|---|---:|---:|---:|---:|")
    for p, x in zip(m["pairs"], pairs, strict=False):
        cells = (f"{x.usd_a:.2f}", f"{x.usd_b:.2f}", bp.pct(x.quality_a), bp.pct(x.quality_b))
        lines.append(f"| {p['pair']} | " + " | ".join(cells) + " |")
    return lines


def opened(args: argparse.Namespace, prices: ci.Prices) -> Doc:
    m = pb.load_json(args.manifest)
    errs = manifest_errors(m, prices)
    if m is None or errs:
        raise Refused("; ".join(errs))
    return m


def cmd_manifest(args: argparse.Namespace, prices: ci.Prices) -> list[str]:
    if args.out.exists():
        raise Refused("manifest đã có: không ghi đè, dùng tên khác")
    with tempfile.TemporaryDirectory() as tmp:
        m = build_manifest(args, prices, Path(tmp) / "suite.log")
    errs = manifest_errors(m, prices)
    if errs:
        raise Refused("; ".join(errs))
    args.out.write_text(json.dumps(m, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return [
        f"manifest sha256 {pb.sha256(pb.canon(m))}",
        "Chưa chạy gì. Chủ dự án duyệt đúng sha256 này rồi mới dùng `run`.",
    ]


def cmd_run(args: argparse.Namespace, prices: ci.Prices) -> list[str]:
    m = opened(args, prices)
    errs = approval_errors(m, pb.load_json(args.approval), args.cap_usd)
    if errs:
        raise Refused("; ".join(errs))
    lines = []
    with only_runner(args.results):
        for _ in range(args.max_runs):
            step = next_run(m, result_rows(m, args.results))
            if step is None:
                break
            lines.append(f"xong lượt {run_one(m, *step, args, prices)}")
    return lines + cmd_report(args, prices)


def cmd_report(args: argparse.Namespace, prices: ci.Prices) -> list[str]:
    m = opened(args, prices)
    return status_lines(m, result_rows(m, args.results), spent(spend_rows(m, args.results)))


def pair_arg(raw: str) -> tuple[str, Path]:
    brief, _, suite = raw.partition("=")
    if not brief or not suite:
        raise argparse.ArgumentTypeError("cần dạng <đề>=<thư mục bộ nghiệm thu>")
    return brief, Path(suite)


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="xt_eng.product_bench", description="Đo sản phẩm A/B có trần USD (T-5844).")
    ap.add_argument("--prices", type=Path, default=ci.TABLE, help="bảng giá có khối `prices`")
    sub = ap.add_subparsers(dest="cmd", required=True)
    mf = sub.add_parser("manifest", help="kiểm bộ nghiệm thu bằng đột biến rồi ghim mọi đầu vào; không gọi agent")
    mf.add_argument(
        "--pair", type=pair_arg, action="append", required=True, help="<đề>=<thư mục bộ nghiệm thu>, lặp được"
    )
    mf.add_argument("--agent", required=True, help="lệnh agent, không có mặc định")
    mf.add_argument("--host", required=True, help="phiên bản host của agent")
    mf.add_argument("--starter", type=Path, help="gói mẫu, chép vào cả hai nhánh")
    mf.add_argument("--process", type=Path, help="cây quy trình của khung, chỉ chép vào nhánh B")
    mf.add_argument("--cap-usd", type=float, required=True, help="trần USD cả phép đo")
    mf.add_argument("--run-cap-usd", type=float, required=True, help="trần USD mỗi lượt")
    mf.add_argument("--run-timeout", type=float, required=True, help="hạn mỗi lượt, giây")
    mf.add_argument("--out", type=Path, required=True)
    rn = sub.add_parser("run", help="chạy lượt kế; cần phê duyệt và gõ lại trần")
    rn.add_argument("--approval", type=Path, help='{"manifest_sha256", "approved_by", "approved_at", "decision"}')
    rn.add_argument("--cap-usd", type=float, help="gõ lại trần USD của manifest")
    rn.add_argument("--work", type=Path, required=True, help="thư mục chứa các bản dựng")
    rn.add_argument("--max-runs", type=int, default=1)
    rp = sub.add_parser("report", help="số cặp đã xong, tiền đã tiêu, và kết luận khi đủ cặp")
    for p in (rn, rp):
        p.add_argument("--manifest", type=Path, required=True)
        p.add_argument("--results", type=Path, required=True)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    commands = {"manifest": cmd_manifest, "run": cmd_run, "report": cmd_report}
    try:
        print("\n".join(commands[args.cmd](args, ci.load_prices(args.prices))))
    except Refused as exc:
        return pb.refuse([str(exc)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
