"""Chạy và đối chiếu pilot model merge hữu hạn (T-5412): kiểm `config.json` đủ trường, chạy mọi biến thể bằng bộ liệt kê
stdlib, so số trạng thái và trace với bản đã ghi, kiểm báo cáo `docs/ops/FORMAL-MERGE-PILOT.md` khớp cấu hình.

`check.py` (Gate) gọi `main`. `--update` chạy lại rồi ghi số và trace mới (chỉ dùng khi cố ý đổi model hoặc phạm vi; diff
phải nằm trong PR). Exit 0 = khớp, 1 = lệch hoặc cấu hình thiếu, 2 = không đọc được đầu vào.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import merge_model as mm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CONFIG = HERE / "config.json"
DOC = ROOT / "docs" / "ops" / "FORMAL-MERGE-PILOT.md"
TLC_STATES = ("chưa chạy", "đã chạy")
TLC_RAN_KEYS = ("version", "states", "exit_code", "command")
FLAGS = ("check_head", "review_head", "strict", "pin_head", "recheck")
ITEM_GROUPS = (("assumptions",), ("abstraction", "modeled"), ("abstraction", "not_modeled"))
ID_RE = re.compile(r"[A-Z][A-Z0-9_]*\d")


def _get(cfg: Mapping[str, Any], path: Sequence[str]) -> Any:
    node: Any = cfg
    for key in path:
        node = node.get(key) if isinstance(node, Mapping) else None
    return node


def _text_errors(cfg: Mapping[str, Any], paths: Iterable[Sequence[str]]) -> list[str]:
    return [
        f"{'.'.join(p)}: phải là chuỗi khác rỗng"
        for p in paths
        if not isinstance(_get(cfg, p), str) or not _get(cfg, p).strip()
    ]


def _int_error(where: str, value: Any, low: int) -> list[str]:
    ok = isinstance(value, int) and not isinstance(value, bool) and value >= low
    return [] if ok else [f"{where}: phải là số nguyên ≥ {low} (đang là {value!r})"]


def _bounds_errors(cfg: Mapping[str, Any]) -> list[str]:
    bounds = _get(cfg, ("bounds",))
    if not isinstance(bounds, Mapping):
        return ["bounds: thiếu"]
    errors = _int_error("bounds.prs", bounds.get("prs"), 1) + _int_error("bounds.heads", bounds.get("heads"), 1)
    errors += _int_error("bounds.base_pushes", bounds.get("base_pushes"), 0)
    policies = bounds.get("policies")
    if not isinstance(policies, list) or not policies or not set(policies) <= set(mm.POLICIES):
        errors.append(f"bounds.policies: tập con khác rỗng của {list(mm.POLICIES)}")
    return errors


def _item_errors(cfg: Mapping[str, Any]) -> list[str]:
    """Assumptions và ranh giới trừu tượng: danh sách khác rỗng, mỗi mục có `id` dạng `A1` và `text` khác rỗng; id không
    trùng trong mọi nhóm."""
    errors: list[str] = []
    seen: set[str] = set()
    for path in ITEM_GROUPS:
        items = _get(cfg, path)
        if not isinstance(items, list) or not items:
            errors.append(f"{'.'.join(path)}: danh sách phải khác rỗng")
            continue
        for item in items:
            ident = str(item.get("id", "")) if isinstance(item, Mapping) else ""
            text = item.get("text") if isinstance(item, Mapping) else None
            if not ID_RE.fullmatch(ident) or not isinstance(text, str) or not text.strip():
                errors.append(f"{'.'.join(path)}: mục {ident or '?'} thiếu id hoặc nội dung")
            if ident in seen:
                errors.append(f"{'.'.join(path)}: id {ident} trùng")
            seen.add(ident)
    return errors


def _invariant_errors(cfg: Mapping[str, Any]) -> list[str]:
    table = _get(cfg, ("invariants",))
    if not isinstance(table, Mapping) or set(table) != set(mm.INVARIANTS):
        return [f"invariants: phải mô tả đúng {list(mm.INVARIANTS)}"]
    return _text_errors(cfg, [("invariants", name, "text") for name in mm.INVARIANTS])


def variant_of(spec: Mapping[str, Any]) -> mm.Variant:
    flags = spec.get("flags") or {}
    if not isinstance(flags, Mapping) or not set(flags) <= set(FLAGS):
        raise ValueError(f"cờ lạ ở biến thể {spec.get('name')!r}: {flags!r}")
    return mm.Variant(str(spec["name"]), **flags)


def _variant_errors(spec: Any) -> list[str]:
    name = spec.get("name") if isinstance(spec, Mapping) else None
    if not isinstance(name, str) or not name:
        return ["variants: biến thể thiếu tên"]
    try:
        variant_of(spec)
    except (TypeError, ValueError) as exc:
        return [f"variants.{name}: {exc}"]
    expect = spec.get("expect")
    if expect is not None and expect not in mm.INVARIANTS:
        return [f"variants.{name}: expect {expect!r} không phải invariant của model"]
    if expect is not None and not (isinstance(spec.get("trace"), str) and spec["trace"]):
        return [f"variants.{name}: biến thể sai phải có đường dẫn trace"]
    return []


def _result_errors(name: str, spec: Mapping[str, Any], got: Any) -> list[str]:
    where = f"results.{name}"
    if not isinstance(got, Mapping):
        return [f"{where}: thiếu"]
    errors = _int_error(f"{where}.initial", got.get("initial"), 1) + _int_error(f"{where}.states", got.get("states"), 1)
    errors += _int_error(f"{where}.edges", got.get("edges"), 0) + _int_error(f"{where}.depth", got.get("depth"), 0)
    bad = spec.get("expect") is not None
    errors += _int_error(f"{where}.trace_len", got.get("trace_len"), 1 if bad else 0)
    if spec.get("liveness"):
        errors += _int_error(f"{where}.stuck", got.get("stuck"), 0)
    if not isinstance(got.get("violation"), list) or bad != bool(got.get("violation")):
        errors.append(f"{where}.violation: biến thể sai phải ghi invariant vỡ, model đúng phải rỗng")
    return errors


def _variants_errors(cfg: Mapping[str, Any]) -> list[str]:
    specs = _get(cfg, ("variants",))
    if not isinstance(specs, list) or not specs:
        return ["variants: danh sách phải khác rỗng"]
    errors = [e for spec in specs for e in _variant_errors(spec)]
    names = [s.get("name") for s in specs if isinstance(s, Mapping)]
    if len(names) != len(set(names)):
        errors.append("variants: tên biến thể trùng")
    if not errors:
        results = _get(cfg, ("results",))
        table = results if isinstance(results, Mapping) else {}
        errors += [e for spec in specs for e in _result_errors(spec["name"], spec, table.get(spec["name"]))]
    return errors


def _tlc_errors(cfg: Mapping[str, Any]) -> list[str]:
    """TLC ghi trạng thái riêng: `chưa chạy` kèm lý do; `đã chạy` phải có phiên bản, lệnh, số trạng thái và mã thoát."""
    status = _get(cfg, ("tlc", "status"))
    if status not in TLC_STATES:
        return [f"tlc.status: phải là một trong {list(TLC_STATES)} (đang là {status!r})"]
    if status == "chưa chạy":
        return _text_errors(cfg, [("tlc", "why")])
    return [f"tlc.{key}: TLC khai đã chạy mà thiếu {key}" for key in TLC_RAN_KEYS if _get(cfg, ("tlc", key)) is None]


def validate_config(cfg: Mapping[str, Any]) -> list[str]:
    """Lỗi của cấu hình pilot (rỗng = đủ). Bắt bỏ trống số trạng thái, assumptions, ranh giới, lệnh chạy, trạng thái TLC."""
    texts = [("tool", "name"), ("tool", "command"), ("tool", "python"), ("tool", "date"), ("spec",)]
    errors = _text_errors(cfg, texts) + _bounds_errors(cfg) + _item_errors(cfg) + _invariant_errors(cfg)
    return errors + _variants_errors(cfg) + _tlc_errors(cfg)


def bounds_of(cfg: Mapping[str, Any]) -> mm.Bounds:
    b = cfg["bounds"]
    return mm.Bounds(int(b["prs"]), int(b["heads"]), int(b["base_pushes"]), tuple(str(p) for p in b["policies"]))


def summary(run: mm.Run, liveness: bool) -> dict[str, Any]:
    out: dict[str, Any] = {
        "initial": run.initial,
        "states": run.states,
        "edges": run.edges,
        "depth": run.depth,
        "violation": list(run.violation),
        "trace_len": len(run.trace),
    }
    return {**out, "stuck": run.stuck} if liveness else out


def trace_doc(name: str, run: mm.Run, bounds: mm.Bounds) -> dict[str, Any]:
    steps = [{"step": n, "action": label, "state": mm.render(s)} for n, (label, s) in enumerate(run.trace)]
    return {
        "variant": name,
        "bounds": bounds.__dict__ | {"policies": list(bounds.policies)},
        "violation": list(run.violation),
        "steps": steps,
    }


def run_all(cfg: Mapping[str, Any]) -> dict[str, mm.Run]:
    bounds = bounds_of(cfg)
    return {s["name"]: mm.explore(bounds, variant_of(s), bool(s.get("liveness"))) for s in cfg["variants"]}


def compare(cfg: Mapping[str, Any], runs: Mapping[str, mm.Run], base: Path) -> list[str]:
    """Số và trace tính lại so với bản đã ghi; biến thể sai phải vỡ đúng invariant mong đợi."""
    errors: list[str] = []
    bounds = bounds_of(cfg)
    for spec in cfg["variants"]:
        name, run, liveness = spec["name"], runs[spec["name"]], bool(spec.get("liveness"))
        got, rec = summary(run, liveness), cfg["results"][name]
        if got != rec:
            errors.append(f"results.{name}: số ghi {rec} ≠ số chạy {got} — chạy `check.py --update` nếu cố ý đổi")
        if spec.get("expect") is not None:
            errors += _trace_errors(base / spec["trace"], trace_doc(name, run, bounds))
    return expect_errors(cfg, runs) + errors


def expect_errors(cfg: Mapping[str, Any], runs: Mapping[str, mm.Run]) -> list[str]:
    """Đáp án có trước khi chạy: biến thể sai phải vỡ đúng invariant mong đợi; biến thể `expect: null` không vỡ gì."""
    errors: list[str] = []
    for spec in cfg["variants"]:
        expect, broke = spec.get("expect"), runs[spec["name"]].violation
        if (expect is None and broke) or (expect is not None and expect not in broke):
            errors.append(
                f"{spec['name']}: mong đợi {expect or 'không vi phạm'}, chạy ra {list(broke) or 'không vi phạm'}"
            )
    return errors


def _trace_errors(path: Path, want: Mapping[str, Any]) -> list[str]:
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{path.name}: không đọc được trace ({exc})"]
    return [] if saved == want else [f"{path.name}: trace đã lưu lệch trace tính lại"]


def _num(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def _flags_text(spec: Mapping[str, Any]) -> str:
    flags = spec.get("flags") or {}
    return ", ".join(f"`{k}={json.dumps(v)}`" for k, v in flags.items()) or "—"


def results_table(cfg: Mapping[str, Any]) -> list[str]:
    """Khối số liệu báo cáo phải chứa nguyên văn (sinh từ `config.json`, không gõ tay)."""
    b, first = cfg["bounds"], cfg["results"][cfg["variants"][0]["name"]]
    lines = [
        f"Phạm vi đã duyệt: {b['prs']} PR, {b['heads']} head mỗi PR, {b['base_pushes']} commit ngoài vào nhánh đích,"
        f" contract {' / '.join(b['policies'])}; {first['initial']} trạng thái đầu.",
        "",
        "| Biến thể | Chốt bị tắt | Invariant mong đợi | Trạng thái | Cạnh | Độ sâu | Vi phạm | Độ dài trace | Kẹt |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for spec in cfg["variants"]:
        r = cfg["results"][spec["name"]]
        stuck = _num(r["stuck"]) if "stuck" in r else "—"
        broke = ", ".join(r["violation"]) or "không"
        cells = [f"`{spec['name']}`", _flags_text(spec), spec.get("expect") or "không", _num(r["states"])]
        cells += [_num(r["edges"]), _num(r["depth"]), broke, _num(r["trace_len"]), stuck]
        lines.append(f"| {' | '.join(cells)} |")
    return lines


def _flat(text: str) -> str:
    return " ".join(text.split())


def doc_errors(cfg: Mapping[str, Any], text: str) -> list[str]:
    """Báo cáo phải chứa nguyên văn mọi mục assumptions/ranh giới (`**ID** nội dung`), khối số liệu, và câu trạng thái
    TLC; số liệu lệch, mục bị bỏ hay khai đã chạy TLC khi chưa chạy đều đỏ."""
    flat = _flat(text)
    errors = [
        f"báo cáo thiếu mục {item['id']} (đúng nguyên văn config)"
        for path in ITEM_GROUPS
        for item in _get(cfg, path)
        if _flat(f"**{item['id']}** {item['text']}") not in flat
    ]
    if _flat("\n".join(results_table(cfg))) not in flat:
        errors.append("báo cáo thiếu khối số liệu khớp config (sinh bằng `check.py --table`)")
    if cfg["tlc"]["status"] == "chưa chạy" and "chưa chạy TLC" not in flat:
        errors.append("báo cáo phải nói rõ `chưa chạy TLC`")
    return errors


def _update(cfg: dict[str, Any], path: Path, runs: Mapping[str, mm.Run]) -> int:
    """Ghi số và trace mới; không ghi gì khi đáp án mong đợi không đạt (không biến kết quả sai thành bản ghi)."""
    wrong = expect_errors(cfg, runs)
    for e in wrong:
        print(f"✗ {e}")
    if wrong:
        return 1
    bounds = bounds_of(cfg)
    cfg["results"] = {s["name"]: summary(runs[s["name"]], bool(s.get("liveness"))) for s in cfg["variants"]}
    for spec in cfg["variants"]:
        if spec.get("expect") is not None:
            out = path.parent / spec["trace"]
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                json.dumps(trace_doc(spec["name"], runs[spec["name"]], bounds), ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8",
            )
    path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    errors = validate_config(cfg)
    for e in errors:
        print(f"✗ {e}")
    return 1 if errors else 0


def _report(cfg: Mapping[str, Any], runs: Mapping[str, mm.Run]) -> None:
    for spec in cfg["variants"]:
        r = runs[spec["name"]]
        broke = ", ".join(r.violation) or "không vi phạm"
        print(f"{spec['name']}: {_num(r.states)} trạng thái, {_num(r.edges)} cạnh, sâu {r.depth} — {broke}")
    tlc = cfg["tlc"]
    if tlc["status"] == "chưa chạy":
        print(f"TLC: chưa chạy TLC — {tlc['why']}")
    else:
        print(f"TLC {tlc['version']}: {tlc['states']} trạng thái, exit {tlc['exit_code']}")


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Kiểm pilot model merge hữu hạn (T-5412)")
    p.add_argument("--config", type=Path, default=CONFIG)
    p.add_argument("--doc", type=Path, default=DOC)
    p.add_argument("--no-doc", action="store_true", help="không đối chiếu báo cáo (cấu hình thử)")
    p.add_argument("--update", action="store_true", help="ghi số trạng thái và trace mới vào config/traces")
    p.add_argument("--table", action="store_true", help="in khối số liệu cho báo cáo rồi thoát")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        text = "" if args.no_doc or args.table else args.doc.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"✗ không đọc được đầu vào: {exc}")
        return 2
    if args.table:
        print("\n".join(results_table(cfg)))
        return 0
    runs = run_all(cfg)
    if args.update:
        return _update(cfg, args.config, runs)
    _report(cfg, runs)
    errors = validate_config(cfg)
    errors += [] if errors else compare(cfg, runs, args.config.parent)
    errors += [] if errors or args.no_doc else doc_errors(cfg, text)
    for e in errors:
        print(f"✗ {e}")
    print("✓ pilot khớp bản ghi" if not errors else f"✗ {len(errors)} lỗi")
    return 1 if errors else 0
