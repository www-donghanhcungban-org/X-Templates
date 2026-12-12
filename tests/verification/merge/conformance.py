"""Đối chiếu model merge với hàm quyết định thật (T-5413).

Cùng một bộ dữ kiện (`projection.Facts`) được chiếu hai đường: sang state của `merge_model` (phía model) và sang PR dạng
`xt` (phía thật, qua `real_side`). Mỗi phía có oracle riêng (`oracle.py`, không import hai phía). Một dòng so sánh ghi
bốn verdict: model, thật, oracle model, oracle thật. Ba loại phát hiện: lệch hai phía (`mismatches`), một phía lệch oracle
của chính nó (`oracle_mismatches`), và ca lệch có chủ ý đã ghi (`build_divergences`). Fixture
`tests/fixtures/autonomy/merge_model_conformance.json` lưu bảng ánh xạ, mọi dòng, trace đã chiếu, ca lệch và đột biến để
chạy lại không cần BFS đầy đủ (`replay_errors`: không gọi hàm thật; `fixture_errors`: chạy lại hàm thật).

CLI: `python3 tests/verification/merge/conformance.py [--check | --update] [--fixture PATH]`; exit 0 = khớp, 1 = lệch,
2 = không đọc được đầu vào.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import merge_model as mm
import oracle
import pilot
import projection as pj

ROOT = HERE.parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "autonomy" / "merge_model_conformance.json"
CONFIG = HERE / "config.json"
CORRECT = mm.Variant("dung")
ALLOW_CODE = "RULE_ALLOW"
GUARD_CODES = {ALLOW_CODE, "MERGE_INELIGIBLE", "MERGE_HEAD_MISMATCH", "REVIEW_MISSING"}
BLOCKER_OF = {"merge": "none", "review": "review", "update": "behind", "fix": "ci", "wait": "ci", "human": "ci"}
HAPPY = (
    "ci(PR0,pass)",
    "decide(PR0)",
    "merge(PR0)",
    "update(PR1)",
    "ci(PR1,pass)",
    "review(PR1,ok)",
    "decide(PR1)",
    "merge(PR1)",
)
VERDICT_KEYS = ("decide", "merge", "blocker")
MUTANTS: list[dict[str, Any]] = [
    {
        "id": "MUT-REAL-STALE-REVIEW-PASSES",
        "side": "real",
        "desc": "hàm thật coi review ở head cũ là hợp lệ",
        "when": {"review": ["ok_stale", "changes_stale"]},
        "set": {"decide": True, "merge": True, "blocker": "none"},
    },
    {
        "id": "MUT-REAL-FAILING-CI-GREEN",
        "side": "real",
        "desc": "hàm thật cho merge khi check đỏ ở head hiện tại",
        "when": {"check": ["fail_fresh"]},
        "set": {"decide": True, "merge": True, "blocker": "none"},
    },
    {
        "id": "MUT-REAL-BEHIND-IGNORED",
        "side": "real",
        "desc": "hàm thật bỏ qua PR tụt sau khi contract strict",
        "when": {"behind": [True], "policy": ["strict"]},
        "set": {"decide": True, "merge": True, "blocker": "none"},
    },
    {
        "id": "MUT-REAL-PIN-IGNORED",
        "side": "real",
        "desc": "guard thật nhận lệnh merge ghim sai head",
        "when": {"pin": ["stale"]},
        "set": {"merge": True},
    },
    {
        "id": "MUT-MODEL-STALE-CHECK-OK",
        "side": "model",
        "desc": "model coi check đã qua ở head cũ là hợp lệ",
        "when": {"check": ["pass_stale"]},
        "set": {"decide": True, "merge": True, "blocker": "none"},
    },
    {
        "id": "MUT-MODEL-REVIEW-CHANGES-OK",
        "side": "model",
        "desc": "model coi review đòi sửa ở đúng head là hợp lệ",
        "when": {"review": ["changes_fresh"]},
        "set": {"decide": True, "merge": True, "blocker": "none"},
    },
    {
        "id": "MUT-MODEL-STRICT-DROPPED",
        "side": "model",
        "desc": "model bỏ chốt contract strict",
        "when": {"behind": [True], "policy": ["strict"]},
        "set": {"decide": True, "merge": True, "blocker": "none"},
    },
    {
        "id": "MUT-MODEL-VALID-MERGE-REFUSED",
        "side": "model",
        "desc": "model chặn oan lệnh merge hợp lệ",
        "when": {
            "pin": ["fresh"],
            "check": ["pass_fresh"],
            "review": ["na", "ok_fresh"],
            "behind": [False],
        },
        "set": {"merge": False},
    },
]


# --------------------------------------------------------------------------- hai phía và hai oracle


def _plain_mark(mark: mm.Mark | None) -> dict[str, Any] | None:
    return None if mark is None else {"value": mark.value, "fresh": mark.fresh}


def _plain(pr: mm.Pr) -> dict[str, Any]:
    return {
        "needs_review": pr.needs_review,
        "behind": pr.behind,
        "check": _plain_mark(pr.check),
        "review": _plain_mark(pr.review),
    }


def _model_blocker(pr: mm.Pr, policy: str, variant: mm.Variant) -> str:
    """Lớp chặn đầu tiên theo thứ tự ci, behind, review, tách từ `evidence_ok` bằng cách thử riêng từng điều kiện."""
    good = mm.Mark("pass", True)
    if not mm.evidence_ok(mm.Pr(False, check=pr.check), "loose", variant):
        return "ci"
    if not mm.evidence_ok(mm.Pr(False, behind=pr.behind, check=good), policy, variant):
        return "behind"
    if not mm.evidence_ok(mm.Pr(pr.needs_review, check=good, review=pr.review), "loose", variant):
        return "review"
    return "none"


def model_side(facts: pj.Facts, variant: mm.Variant = CORRECT) -> dict[str, Any]:
    state, pr = pj.to_model(facts)
    return {
        "decide": mm.evidence_ok(pr, facts.policy, variant),
        "merge": facts.pin is not None and mm.merge_allowed(state, pr, variant),
        "blocker": _model_blocker(pr, facts.policy, variant),
    }


def real_side_eval(real: Any, facts: pj.Facts) -> tuple[dict[str, Any], str | None]:
    """Phía thật: bước quyết (`check_verdict` trên merge-check) và bước merge (guard) cho cùng dữ kiện."""
    pr, pin = pj.to_real(facts)
    final = real.decide(pr, facts.review != "na")
    code = None if pin is None else real.merge_code(final, pin)
    verdict = {
        "decide": final["verdict"] == "merge" and final["eligible"] is True,
        "merge": code == ALLOW_CODE,
        "blocker": BLOCKER_OF[final["verdict"]],
    }
    return verdict, code


def oracle_side(facts: pj.Facts) -> tuple[dict[str, Any], dict[str, Any]]:
    """Hai oracle: model đọc state model, thật đọc PR đã chiếu; không dùng chung hàm nào."""
    _, pr = pj.to_model(facts)
    real_pr, pin = pj.to_real(facts)
    return (
        oracle.model_oracle(_plain(pr), facts.policy, facts.pin == "fresh"),
        oracle.real_oracle(real_pr, pin),
    )


def _facts_dict(facts: pj.Facts) -> dict[str, Any]:
    out = facts._asdict()
    if out["decided"] is None:
        del out["decided"]
    return out


def _facts_of(data: Mapping[str, Any]) -> pj.Facts:
    return pj.Facts(**data)


def build_rows(
    real: Any,
    variant: mm.Variant = CORRECT,
    real_rows: Sequence[Mapping[str, Any]] | None = None,
    only: Callable[[pj.Facts], bool] | None = None,
) -> list[dict[str, Any]]:
    """Các dòng của không gian dữ kiện (mặc định: tất cả, id theo vị trí trong `enumerate_facts`). `real_rows` (đã tính
    đủ) cho phép chạy lại riêng phía model với biến thể khác; `only` giữ lại tập con (test đột biến chạy nhanh hơn)."""
    rows = []
    for n, facts in enumerate(pj.enumerate_facts()):
        if only is not None and not only(facts):
            continue
        om, orl = oracle_side(facts)
        if real_rows is None:
            verdict, code = real_side_eval(real, facts)
        else:
            verdict, code = real_rows[n]["real"], real_rows[n]["code"]
        row = {"id": f"R{n:03d}", "facts": _facts_dict(facts), "model": model_side(facts, variant), "real": verdict}
        rows.append({**row, "code": code, "oracle_model": om, "oracle_real": orl})
    return rows


def _differs(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    return any(a[k] != b[k] for k in VERDICT_KEYS)


def mismatches(rows: Iterable[Mapping[str, Any]]) -> list[str]:
    """Id các dòng mà model và hàm thật cho verdict khác nhau (không có ca lệch ngầm: mọi lệch phải nằm ở divergences)."""
    return [r["id"] for r in rows if _differs(r["model"], r["real"])]


def oracle_mismatches(rows: Iterable[Mapping[str, Any]]) -> list[str]:
    """Id các dòng mà một phía lệch oracle của chính nó."""
    return [r["id"] for r in rows if _differs(r["model"], r["oracle_model"]) or _differs(r["real"], r["oracle_real"])]


def _matches(facts: Mapping[str, Any], when: Mapping[str, Sequence[Any]]) -> bool:
    return all(facts[k] in values for k, values in when.items())


def apply_mutant(rows: Sequence[Mapping[str, Any]], mutant: Mapping[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Áp đột biến vào verdict của một phía; trả (dòng mới, số dòng đổi verdict). Không chạm mã thật."""
    side, out, changed = str(mutant["side"]), [], 0
    for row in rows:
        new = copy.deepcopy(dict(row))
        if _matches(row["facts"], mutant["when"]):
            new[side] = {**row[side], **mutant["set"]}
            changed += new[side] != row[side]
        out.append(new)
    return out, changed


# --------------------------------------------------------------------------- trace


def _config() -> dict[str, Any]:
    cfg: dict[str, Any] = json.loads(CONFIG.read_text(encoding="utf-8"))
    return cfg


def _happy_steps(bounds: mm.Bounds) -> list[dict[str, Any]]:
    state = mm.State(0, "strict", (mm.Pr(False), mm.Pr(True)))
    steps = [{"step": 0, "action": "init", "state": mm.render(state)}]
    for k, action in enumerate(HAPPY, 1):
        state = dict(mm.successors(state, bounds, CORRECT))[action]
        steps.append({"step": k, "action": action, "state": mm.render(state)})
    return steps


def trace_sources() -> list[dict[str, Any]]:
    """Trace cần chiếu: phản ví dụ của T-5412 (đọc từ `traces/`) và một trace đúng chạy tới khi cả hai PR vào đích."""
    cfg = _config()
    bounds = pilot.bounds_of(cfg)
    out = []
    for spec in cfg["variants"]:
        if spec.get("trace"):
            doc = json.loads((HERE / spec["trace"]).read_text(encoding="utf-8"))
            out.append(
                {
                    "name": spec["name"],
                    "source": f"tests/verification/merge/{spec['trace']}",
                    "variant": pilot.variant_of(spec),
                    "bounds": bounds,
                    "violation": doc["violation"],
                    "steps": doc["steps"],
                }
            )
    steps = _happy_steps(bounds)
    return [
        *out,
        {
            "name": "dung_happy",
            "source": "inline",
            "variant": CORRECT,
            "bounds": bounds,
            "violation": [],
            "steps": steps,
        },
    ]


def _eval_pr(real: Any, facts: pj.Facts, replay_only: bool) -> dict[str, Any]:
    """Verdict bốn nguồn của một PR ở một trạng thái trace; `replay_only` bỏ phía thật (đọc từ bản đã lưu)."""
    model = model_side(facts)
    om, orl = oracle_side(facts)
    out: dict[str, Any] = {"model": model, "oracle_model": om, "oracle_real": orl}
    if not replay_only:
        out["real"], out["code"] = real_side_eval(real, facts)
    return out


def _bools(results: Mapping[str, Any], key: str) -> dict[str, bool]:
    return {name: results[name][key] for name in ("model", "real", "oracle_model", "oracle_real")}


def _pr_record(real: Any, state: mm.State, i: int) -> dict[str, Any]:
    pr = state.prs[i]
    if pr.landed is not None:
        return {"i": i, "landed": True}
    facts = pj.facts_of(state, pr)
    got = _eval_pr(real, facts, False)
    return {
        "i": i,
        "facts": _facts_dict(facts),
        "decide": _bools(got, "decide"),
        "merge": None if facts.pin is None else _bools(got, "merge"),
    }


def _landing(real: Any, steps: Sequence[Mapping[str, Any]], k: int, variant: mm.Variant) -> dict[str, Any] | None:
    action = str(steps[k]["action"])
    if not action.startswith("merge(PR") or action.endswith("→giữ"):
        return None
    i = int(action[len("merge(PR") : action.index(")")])
    pre = mm.from_json(steps[k - 1]["state"])
    facts = pj.facts_of(pre, pre.prs[i])
    got = _eval_pr(real, facts, real is None)
    out = {
        "step": k,
        "pr": i,
        "variant_model": mm.merge_allowed(pre, pre.prs[i], variant),
        "correct_model": got["model"]["merge"],
        "oracle_model": got["oracle_model"]["merge"],
        "oracle_real": got["oracle_real"]["merge"],
    }
    return {**out, "real": got["real"]["merge"]} if real is not None else out


def trace_record(source: Mapping[str, Any], real: Any) -> dict[str, Any]:
    steps = source["steps"]
    records = []
    for k, step in enumerate(steps):
        state = mm.from_json(step["state"])
        records.append(
            {"step": k, "action": step["action"], "prs": [_pr_record(real, state, i) for i in range(len(state.prs))]}
        )
    landings = [x for k in range(1, len(steps)) if (x := _landing(real, steps, k, source["variant"])) is not None]
    head = {k: source[k] for k in ("name", "source", "violation")}
    inline = source["steps"] if source["source"] == "inline" else None
    return {**head, "landings": landings, "inline_steps": inline, "steps": records}


# --------------------------------------------------------------------------- ca lệch


def _carry(real: Any) -> dict[str, Any]:
    bounds = pilot.bounds_of(_config())
    start = mm.State(0, "strict", (mm.Pr(True, behind=True, review=mm.Mark("ok", True)),))
    state = start
    actions = ["update(PR0)", "ci(PR0,pass)"]
    for action in actions:
        state = dict(mm.successors(state, bounds, CORRECT))[action]
    facts = pj.facts_of(state, state.prs[0])._replace(pin="fresh")
    pr, pin = pj.to_real(facts)
    carried = {**pr, "baseMergeOf": [pj.OLD]}
    final = real.decide(carried, True)
    allowed = (
        final["verdict"] == "merge" and final["eligible"] is True and real.merge_code(final, str(pin)) == ALLOW_CODE
    )
    return {
        "id": "DIV-CARRY",
        "looser": "real",
        "model": {"input": actions, "facts": _facts_dict(facts), "allowed": model_side(facts)["merge"]},
        "real": {"input": "xtReviews sạch ở head cũ + baseMergeOf=[head cũ]", "allowed": allowed},
        "why": (
            "Hàm thật cho review sạch ở head cũ đi tiếp khi head mới chỉ là cập nhật nhánh sạch (`base_merge_of`, "
            "AUD-HAR-059, dấu phạm vi v2); model coi mọi cập nhật là head mới và review thành cũ (A4). Model chặt hơn: "
            "an toàn, nhưng DE-I03 'review ở đúng head' chưa nói đến ngoại lệ mang qua."
        ),
        "status": "ghi nhận, chờ quyết: sửa DE-I03/model cho phép mang qua, hay siết hàm thật (xem câu hỏi mở)",
    }


def _good_facts() -> pj.Facts:
    return pj.Facts("pass_fresh", "ok_fresh", False, "strict", "fresh")


def _actor(real: Any) -> dict[str, Any]:
    pr, pin = pj.to_real(_good_facts())
    verdicts = {
        "session": real.decide(pr, True)["verdict"],
        "steward+workflow": real.decide(pr, True, "steward", True)["verdict"],
        "steward": real.decide(pr, True, "steward", False)["verdict"],
        "human": real.decide(pr, True, "human", False)["verdict"],
    }
    return {
        "id": "DIV-ACTOR",
        "looser": "model",
        "model": {"input": _facts_dict(_good_facts()), "allowed": model_side(_good_facts())["decide"]},
        "real": {
            "input": "cùng PR, đổi merge_actor",
            "allowed": all(v == "merge" for v in verdicts.values()),
            "verdicts": verdicts,
        },
        "why": "Model gộp mọi bên merge thành một thao tác (A7); hàm thật chỉ cho session tự merge, steward chờ workflow, human giữ người.",
        "status": "ghi nhận, đúng thiết kế (ADR-0130); model thoáng hơn hàm thật, không phải lỗi hàm thật",
    }


def _base_stale(real: Any) -> dict[str, Any]:
    pr, pin = pj.to_real(_good_facts())
    final = real.decide_stale(pr, True, "không fetch được nhánh đích")
    return {
        "id": "DIV-BASE-STALE",
        "looser": "model",
        "model": {"input": _facts_dict(_good_facts()), "allowed": model_side(_good_facts())["decide"]},
        "real": {
            "input": "cùng PR, fetch nhánh đích lỗi (base_stale)",
            "allowed": final["verdict"] == "merge",
            "verdicts": {"session": final["verdict"]},
        },
        "why": "Model không có lỗi đọc chính sách nhánh đích (N4); hàm thật fail-closed: phiên tự merge chuyển sang human.",
        "status": "ghi nhận, đúng thiết kế (T-5323); model thoáng hơn hàm thật",
    }


def build_divergences(real: Any) -> list[dict[str, Any]]:
    return [_carry(real), _actor(real), _base_stale(real)]


# --------------------------------------------------------------------------- fixture


def build_fixture(real: Any, rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Fixture mới từ lần chạy hiện tại; `rows` (đã tính bằng `build_rows(real)`) tránh gọi hàm thật lần nữa."""
    rows = build_rows(real) if rows is None else rows
    traces = [trace_record(src, real) for src in trace_sources()]
    mutants = [{**m, "changes": apply_mutant(rows, m)[1]} for m in MUTANTS]
    return {
        "schema": 1,
        "task": "T-5413",
        "note": "T-5413: chiếu cùng state/trace của model merge (T-5412) sang hàm quyết định thật. Sinh lại bằng `python3 tests/verification/merge/conformance.py --update`; test hỏng khi một phía đổi verdict hoặc khi hai phía lệch nhau. Không phải nhóm của autonomy-bench.",
        "mapping": pj.MAPPING,
        "assumptions": pj.ASSUMPTIONS,
        "counts": {
            "rows": len(rows),
            "traces": len(traces),
            "row_mismatches": len(mismatches(rows)),
            "oracle_mismatches": len(oracle_mismatches(rows)),
        },
        "rows": rows,
        "traces": traces,
        "divergences": build_divergences(real),
        "mutants": mutants,
    }


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _lines(items: Sequence[Any], indent: str) -> str:
    return "[\n" + ",\n".join(f"{indent}{_compact(x)}" for x in items) + "\n ]"


def _trace_text(trace: Mapping[str, Any]) -> str:
    head = _compact({k: v for k, v in trace.items() if k not in ("steps", "inline_steps")})
    inline = _compact(trace["inline_steps"])
    return f'  {head[:-1]},"inline_steps":{inline},"steps":{_lines(trace["steps"], "   ")}' + "}"


def dump(fx: Mapping[str, Any]) -> str:
    """Văn bản fixture ổn định: khoá đầu vào mỗi dòng, mỗi `rows`/bước trace một dòng gọn (diff đọc được)."""
    parts = []
    for key, value in fx.items():
        if key == "rows":
            body = _lines(value, "  ")
        elif key == "traces":
            body = "[\n" + ",\n".join(_trace_text(t) for t in value) + "\n ]"
        else:
            body = json.dumps(value, ensure_ascii=False, indent=1).replace("\n", "\n ")
        parts.append(f" {json.dumps(key)}: {body}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def _first_diff(a: Any, b: Any, path: str = "") -> str:
    if isinstance(a, Mapping) and isinstance(b, Mapping) and set(a) == set(b):
        return next((d for k in a if (d := _first_diff(a[k], b[k], f"{path}.{k}"))), "")
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return next(
            (d for i, (x, y) in enumerate(zip(a, b, strict=True)) if (d := _first_diff(x, y, f"{path}[{i}]"))), ""
        )
    return "" if a == b else f"{path or '/'}: đã lưu {a!r}, chạy lại {b!r}"


def fixture_errors(fx: Mapping[str, Any], real: Any) -> list[str]:
    """Chạy lại cả hai phía (có hàm thật) và so với fixture; rỗng = khớp từng byte JSON."""
    fresh = json.loads(json.dumps(build_fixture(real)))
    diff = _first_diff(dict(fx), fresh)
    return [f"fixture lệch lần chạy lại: {diff}"] if diff else []


def _row_errors(row: Mapping[str, Any]) -> list[str]:
    facts = _facts_of(row["facts"])
    om, orl = oracle_side(facts)
    errors = []
    if row["model"] != model_side(facts):
        errors.append(f"{row['id']}: verdict model đã lưu lệch model chạy lại")
    if row["oracle_model"] != om or row["oracle_real"] != orl:
        errors.append(f"{row['id']}: oracle đã lưu lệch oracle chạy lại")
    if _differs(row["real"], row["oracle_real"]):
        errors.append(f"{row['id']}: verdict thật đã lưu lệch oracle thật")
    if _differs(row["model"], row["real"]):
        errors.append(f"{row['id']}: model lệch hàm thật")
    return errors


def _pr_errors(where: str, rec: Mapping[str, Any]) -> list[str]:
    if rec.get("landed"):
        return []
    facts = _facts_of(rec["facts"])
    got = _eval_pr(None, facts, True)
    errors = []
    for key in ("decide", "merge"):
        stored = rec[key]
        if stored is None:
            if facts.pin is not None:
                errors.append(f"{where}: thiếu bước {key}")
            continue
        want = {
            "model": got["model"][key],
            "oracle_model": got["oracle_model"][key],
            "oracle_real": got["oracle_real"][key],
        }
        errors += [f"{where}.{key}.{k}: đã lưu {stored[k]}, chạy lại {v}" for k, v in want.items() if stored[k] != v]
        if stored["real"] != stored["oracle_real"] or stored["model"] != stored["real"]:
            errors.append(f"{where}.{key}: phía thật lệch oracle hoặc lệch model")
    return errors


def _trace_errors(trace: Mapping[str, Any], sources: Mapping[str, Mapping[str, Any]]) -> list[str]:
    name = str(trace["name"])
    source = sources.get(name)
    if source is None:
        return [f"{name}: không có trace nguồn"]
    try:
        mm.replay(source["steps"], source["bounds"], source["variant"])
    except mm.ReplayError as exc:
        return [f"{name}: trace không phát lại được: {exc}"]
    errors = []
    if trace["source"] == "inline" and trace["inline_steps"] != json.loads(json.dumps(source["steps"])):
        errors.append(f"{name}: steps nhúng lệch trace tính lại")
    for step in trace["steps"]:
        for rec in step["prs"]:
            errors += _pr_errors(f"{name}.{step['step']}.PR{rec['i']}", rec)
    for landing in trace["landings"]:
        k = landing["step"]
        want = _landing(None, source["steps"], k, source["variant"])
        stored = {key: landing[key] for key in landing if key != "real"}
        if want != stored or landing["real"] != landing["oracle_real"]:
            errors.append(f"{name}.landing@{k}: lệch chạy lại hoặc phía thật lệch oracle")
    return errors


def replay_errors(fx: Mapping[str, Any]) -> list[str]:
    """Phát lại fixture mà không gọi hàm thật và không BFS: phía model, hai oracle và nhất quán nội bộ từng dòng/bước."""
    errors = [e for row in fx["rows"] for e in _row_errors(row)]
    if len(fx["rows"]) != len(pj.enumerate_facts()):
        errors.append("rows: thiếu hoặc thừa dòng so với không gian dữ kiện")
    sources = {s["name"]: s for s in trace_sources()}
    for trace in fx["traces"]:
        errors += _trace_errors(trace, sources)
    return errors


# --------------------------------------------------------------------------- CLI


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else "")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="so fixture với lần chạy lại (mặc định)")
    mode.add_argument("--update", action="store_true", help="ghi lại fixture")
    ap.add_argument("--fixture", type=Path, default=FIXTURE)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    from real_side import Real

    with Real() as real:
        if args.update:
            args.fixture.write_text(dump(build_fixture(real)), encoding="utf-8")
            print(f"đã ghi {args.fixture}")
            return 0
        try:
            fx = json.loads(args.fixture.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"✗ không đọc được fixture {args.fixture}: {exc}", file=sys.stderr)
            return 2
        try:
            errors = replay_errors(fx) or fixture_errors(fx, real)
        except (KeyError, TypeError, ValueError) as exc:
            errors = [f"fixture sai dạng: {type(exc).__name__}: {exc}"]
    for line in errors:
        print(f"✗ {line}", file=sys.stderr)
    print("khớp" if not errors else f"{len(errors)} lỗi")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
