"""Báo cáo P0 ngoại tuyến của XCE (T-5516, T-5517; D-806, D-807, D-852). Chỉ stdlib, chỉ dùng trong repo khung; không gọi mô hình, mạng hay API
(0 USD). Giao ước: `docs/specs/SPEC-context-retrieval.md` §2.6–§2.8, §2.11, §2.16.

Chạy bộ truy xuất thật (`xt_context`: index theo băm, exact + BM25, đóng gói `pack.pack_index`) trên **snapshot lịch sử** của
24 task (đọc blob qua git, không checkout) ở ba budget, hai nhánh:
- `B1` = exact cho định danh có dạng mã + lexical BM25 trên spec/Gate/đường dẫn, đóng gói theo budget.
- `B2` = B1 + `files:`/đường dẫn đổi/tệp test của task xếp trước.
Chấm bằng đúng bộ chấm của baseline (`retrieval_eval.score_task`, `cell`): recall-any/full, precision byte, đủ block; thêm độ
chính xác nguồn (block `full` trả về có sha256 khớp nhãn), trạng thái pack, thời gian nguội/ấm, chi phí cập nhật, kích thước
index. Tệp `offline.json` (số tất định, kèm khối `timing` phụ thuộc máy) và `docs/ops/XCE-OFFLINE.md` do máy sinh từ nó.

T-5517 thêm các nhánh `G-<tín hiệu>-<k>` ở budget 8 000: B2 + block khớp truy vấn trong tệp lân cận của tệp hạt giống (import một
bước qua cạnh chắc của T-5403, đồng thay đổi trong lịch sử git trước snapshot), cấu hình chọn trên tập `tune`, lợi đo trên `eval`
(điểm dừng D-852: lợi recall-any < `MIN_LIFT` → dừng P1/P2). Kèm trần mức tệp để giải thích vì sao tín hiệu có/không giúp.

`check <báo cáo>` không đọc lịch sử git: kiểm `offline.json` khớp dữ liệu và baseline hiện có, báo cáo Markdown đúng bản dựng
từ `offline.json`, và quyết định khớp số. Dựng lại số cần lịch sử git đầy đủ và CPython ≥ 3.14 (dữ liệu có cú pháp 3.14)."""

from __future__ import annotations

import argparse
import ast
import hashlib
import os
import sys
import time
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

from xt_context import graph as gr
from xt_context import index as ix
from xt_context import pack
from xt_eng import import_graph as ig
from xt_eng import paired_bench as pb
from xt_eng import retrieval_eval as ev

Doc = dict[str, Any]
SCHEMA: Final = 1
TASK: Final = "T-5516/T-5517"
OFFLINE: Final = "offline.json"
REPORT: Final = "docs/ops/XCE-OFFLINE.md"
CMD: Final = "python3 scripts/xt_eng/retrieval_eval.py report --write"
ARMS: Final = {
    "B1": "exact (định danh có dạng mã) + lexical BM25 trên spec/Gate/đường dẫn, đóng gói theo budget (`xt_context.pack`)",
    "B2": "B1 + block thuộc `files:`/đường dẫn đổi/tệp test của task xếp trước",
}
EVAL_BUDGET: Final = 8000
MIN_ANY: Final = 0.9
MIN_FULL: Final = 0.8
PRIOR: Final = (("B1", False), ("B2", True))
# T-5517: B2 + hàng xóm đồ thị một bước. Tên `G-<tín hiệu>-<k>`: tối đa k tệp lân cận mỗi hạt giống, ghép xen kẽ (`graph.merge`).
GRAPH_SIGNALS: Final = {
    "imp": "tệp import hoặc được import bởi hạt giống qua cạnh chắc (`static`, T-5403)",
    "co": f"tệp từng đổi cùng commit với hạt giống trong {gr.HISTORY} commit trước snapshot (bỏ commit > {gr.COMMIT_CAP} tệp `.py`)",
    "both": "hợp của hai tín hiệu trên",
}
GRAPH_K: Final = (3, 5, 10)
GRAPH_ARMS: Final = {f"G-{sig}-{k}": (sig, k) for sig in GRAPH_SIGNALS for k in GRAPH_K}
GRAPH_POLICY: Final = "interleave"
MIN_LIFT: Final = 0.15  # D-852: P1/P2 chỉ tiếp khi recall-any ở 8k/eval tăng ≥ mức này so với B2


def task_query(task: Doc) -> Doc:
    """Truy vấn của bộ truy xuất B: chỉ dữ kiện có ở thời điểm truy vấn trong `tasks.json` (không đọc nhãn)."""
    q, cls = task["query"], task["class"]
    if cls == "fix":
        return {"text": q["text"], "gate": q["gate"], "files": list(q["files"])}
    if cls == "review":
        return {
            "text": " ".join([q["subject"], *(h["path"] for h in q["hunks"])]),
            "gate": "",
            "files": list(q["paths"]),
        }
    return {"text": " ".join(q["tests"]), "gate": "", "files": sorted({t.split("::", 1)[0] for t in q["tests"]})}


def items_of(idx: ix.Index, doc: Doc) -> list[tuple[ev.Item, bytes]]:
    """Khối `retrieval` → (mục chấm, byte nội dung đã trả cho agent; rỗng khi `location`). Khoảng byte lấy từ index (pack không
    in `start`/`end`); block định danh theo `(path, start)` — pack in `lines[0]`, cùng một block với `line0`."""
    recs = {(r.path, r.line0): r for r in idx.blocks}
    out: list[tuple[ev.Item, bytes]] = []
    for b in doc["blocks"]:
        r = recs[(b["path"], b["lines"][0])]
        stop = {"full": r.end, "skeleton": r.head}.get(b["mode"], r.start)
        out.append(
            (ev.Item(r.path, r.symbol, b["mode"], r.start, stop, pack.tokens(b)), b.get("text", "").encode("utf-8"))
        )
    return out


def source_counts(entry: Doc, pairs: list[tuple[ev.Item, bytes]]) -> list[int]:
    """[nhãn `full` được mục `full` phủ mà đoạn byte của nhãn trong nội dung đã trả có sha256 khớp nhãn, nhãn `full` được mục
    `full` phủ]. So đúng đoạn `[start, end)` của nhãn (một lớp phủ method thì so phần method, không so cả lớp)."""
    num = den = 0
    for lb, raw in zip(ev.labels_of(entry), entry["labels"], strict=True):
        got = [
            text[lb.start - it.cs : lb.end - it.cs] for it, text in pairs if lb.need == "full" and ev.full_hit(it, lb)
        ]
        den += bool(got)
        num += any(hashlib.sha256(span).hexdigest() == raw["sha256"] for span in got)
    return [num, den]


def run_pack(
    idx: ix.Index, read: ix.Reader, task: Doc, budget: int, prior: bool, expand: pack.Expander | None = None
) -> Doc:
    head = {"sha": task["snapshot"], "dirty": False, "digest": idx.digest}
    return pack.pack_index(
        idx, read, task_query(task), budget, head, prior, backend="bm25", expand=expand, policy=GRAPH_POLICY
    )


def arm_row(
    idx: ix.Index,
    read: ix.Reader,
    task: Doc,
    entry: Doc | None,
    budget: int,
    prior: bool,
    expand: pack.Expander | None = None,
) -> Doc | None:
    doc = run_pack(idx, read, task, budget, prior, expand)
    if entry is None:
        return None
    pairs = items_of(idx, doc)
    row = ev.score_task(ev.labels_of(entry), [it for it, _ in pairs])
    return row | {"src": source_counts(entry, pairs), "status": doc["status"]}


def cell_of(rows: list[Doc | None]) -> Doc:
    out = ev.cell(rows)
    have = [r for r in rows if r is not None]
    num, den = sum(r["src"][0] for r in have), sum(r["src"][1] for r in have)
    out["src"] = {"num": num, "den": den, "rate": ev.ratio(num, den)}
    out["status"] = dict(sorted(Counter(r["status"] for r in have).items()))
    return out


def mean_ms(values: list[float]) -> float:
    return round(1000 * sum(values) / len(values), 1) if values else 0.0


class Signals:
    """Dữ kiện đồ thị của một snapshot: cạnh import (T-5403), bảng đồng thay đổi và số đếm đọc lịch sử."""

    def __init__(self, edges: frozenset[ig.Edge], co: gr.CoChange, seen: dict[str, int]) -> None:
        self.edges = edges
        self.co = co
        self.seen = seen

    def expander(self, signal: str, k: int) -> pack.Expander:
        def expand(seeds: Sequence[str]) -> dict[str, str]:
            near: dict[str, str] = {}
            if signal in ("imp", "both"):
                near |= gr.import_neighbours(self.edges, seeds, k)
            if signal in ("co", "both"):
                near |= gr.cochange_neighbours(self.co, seeds, k)
            return near

        return expand


def snapshot_signals(repo: ev.Repo, sha: str, read: ix.Reader) -> Signals:
    """Đồ thị import của hai gốc `scripts/` và `.claude/hooks/` ở snapshot, và đồng thay đổi từ `HISTORY` commit trước nó.

    Lịch sử đọc không được (clone nông không có SHA, lỗi git) thì bảng đồng thay đổi rỗng — không bao giờ lỗi."""
    parsed: dict[str, ast.Module | str] = {}
    for rel in sorted(repo.tree(sha)):
        data = read(rel) if ig.locate(rel) is not None else None
        if data is None:
            continue
        try:
            parsed[rel] = ast.parse(data)
        except (SyntaxError, ValueError, RecursionError) as exc:
            parsed[rel] = type(exc).__name__
    out = repo.git("log", "--no-merges", f"-n{gr.HISTORY}", "--name-only", "--format=%x00%H", sha)
    co, seen = gr.parse_log((out or b"").decode("utf-8", "replace"))
    return Signals(ig.analyse(parsed).edges, co, seen)


def coverage(entry: Doc | None, files: set[str]) -> int:
    """Số nhãn `.py` (mọi mức) có tệp nằm trong `files`; nhãn của tệp khác bị bỏ (index chỉ có tệp Python)."""
    return sum(lb["path"] in files for lb in (entry or {"labels": []})["labels"])


def ceiling_row(task: Doc, entry: Doc | None, doc: Doc, sig: Signals, tree: dict[str, str]) -> Doc | None:
    """Trần mức tệp: tệp của nhãn có nằm trong tập tệp ứng viên không (hạt giống = tệp B2 đã đóng gói và tệp `files:` có thật)."""
    if entry is None:
        return None
    query = task_query(task)
    seeds = {b["path"] for b in doc["blocks"]} | {f for f in query["files"] if f in tree and f.endswith(".py")}
    imp = set(gr.import_neighbours(sig.edges, seeds, GRAPH_K[1]))
    co = set(gr.cochange_neighbours(sig.co, seeds, GRAPH_K[1]))
    sets = {"seed": seeds, "imp": seeds | imp, "co": seeds | co, "both": seeds | imp | co}
    return {
        "task": task["id"],
        "split": task["split"],
        "labels": len(entry["labels"]),
        "covered": {k: coverage(entry, v) for k, v in sets.items()},
        "files": {k: len(v) for k, v in sets.items()},
    }


def evaluate(repo: ev.Repo, tasks_doc: Doc, labels_doc: Doc) -> Doc:
    """Chạy B1/B2 và nhánh đồ thị G trên mọi snapshot; index làm mới tăng dần giữa các snapshot (dựng nguội một lần)."""
    entries = {e["id"]: e for e in labels_doc["labels"] if e["labels"]}
    prev: ix.Index | None = None
    res: dict[tuple[str, int], dict[str, Doc | None]] = {(a, b): {} for a, _ in PRIOR for b in ev.BUDGETS}
    res |= {(name, EVAL_BUDGET): {} for name in GRAPH_ARMS}
    sizes: list[Doc] = []
    ceil: list[Doc | None] = []
    history: list[dict[str, int]] = []
    build_s: list[float] = []
    run_s: list[float] = []
    for t in tasks_doc["tasks"]:
        sha = t["snapshot"]
        repo.objects(sorted(set(repo.tree(sha).values())))

        def read(rel: str, sha: str = sha) -> bytes | None:
            return repo.source(sha, rel)

        t0 = time.perf_counter()
        idx = ix.build_from(read, sorted(repo.tree(sha)), prev)
        build_s.append(time.perf_counter() - t0)
        prev = idx
        sizes.append(
            {
                "task": t["id"],
                "files": idx.stats["files"],
                "blocks": idx.stats["blocks"],
                "postings": sum(len(r.counts) for r in idx.blocks),
            }
        )
        for arm, prior in PRIOR:
            for budget in ev.BUDGETS:
                t1 = time.perf_counter()
                res[(arm, budget)][t["id"]] = arm_row(idx, read, t, entries.get(t["id"]), budget, prior)
                run_s.append(time.perf_counter() - t1)
        sig = snapshot_signals(repo, sha, read)
        history.append(sig.seen)
        for name, (signal, k) in GRAPH_ARMS.items():
            res[(name, EVAL_BUDGET)][t["id"]] = arm_row(
                idx, read, t, entries.get(t["id"]), EVAL_BUDGET, True, sig.expander(signal, k)
            )
        ceil.append(
            ceiling_row(t, entries.get(t["id"]), run_pack(idx, read, t, EVAL_BUDGET, True), sig, repo.tree(sha))
        )
    t2 = time.perf_counter()
    ix.build_from(read, sorted(repo.tree(sha)), prev)  # cùng snapshot lần nữa: chỉ đọc và băm, không phân tích lại
    timing = {
        "cold_s": round(build_s[0], 2),
        "warm_same_ms": mean_ms([time.perf_counter() - t2]),
        "update_ms_mean": mean_ms(build_s[1:]),
    }
    return assemble(
        tasks_doc, labels_doc, res, sizes, timing | {"query_ms_mean": mean_ms(run_s)}, graph_doc(ceil, history)
    )


CEIL_SETS: Final = ("seed", "imp", "co", "both")


def mean(values: list[int], digits: int = 1) -> float:
    return round(sum(values) / len(values), digits) if values else 0.0


def graph_doc(ceil: list[Doc | None], history: list[dict[str, int]]) -> Doc:
    """Cấu hình tín hiệu đồ thị, số đếm lịch sử và trần mức tệp theo tập (tune/eval)."""
    ceiling: Doc = {}
    for split in ev.SPLITS:
        rows = [r for r in ceil if r is not None and r["split"] == split]
        ceiling[split] = {
            "tasks": len(rows),
            "labels": sum(r["labels"] for r in rows),
            "covered": {k: sum(r["covered"][k] for r in rows) for k in CEIL_SETS},
            "files_mean": {k: mean([r["files"][k] for r in rows]) for k in CEIL_SETS},
        }
    return {
        "policy": GRAPH_POLICY,
        "per_seed": list(GRAPH_K),
        "signals": dict(GRAPH_SIGNALS),
        "history": gr.HISTORY,
        "commit_cap": gr.COMMIT_CAP,
        "seed_hits": pack.SEED_HITS,
        "extra_hits": pack.EXTRA_HITS,
        "history_stats": {
            "tasks": len(history),
            "commits_mean": mean([h["commits"] for h in history]),
            "used_mean": mean([h["used"] for h in history]),
            "bulk_total": sum(h["bulk"] for h in history),
            "single_total": sum(h["single"] for h in history),
        },
        "ceiling": ceiling,
    }


def assemble(
    tasks_doc: Doc,
    labels_doc: Doc,
    res: dict[tuple[str, int], dict[str, Doc | None]],
    sizes: list[Doc],
    timing: Doc,
    graph: Doc,
) -> Doc:
    tasks = tasks_doc["tasks"]
    rows = [
        {"arm": a, "budget": b, "task": t["id"], "class": t["class"], "split": t["split"]}
        | (res[(a, b)][t["id"]] or {"labels": ev.NOT_MEASURED})
        for (a, b) in res
        for t in tasks
    ]
    cells = [
        {"arm": a, "budget": b, "split": s, "class": c}
        | cell_of([res[(a, b)][t["id"]] for t in tasks if s in ("all", t["split"]) and c in ("all", t["class"])])
        for (a, b) in res
        for s in ("all", *ev.SPLITS)
        for c in ("all", *ev.CLASSES)
    ]
    labels = [d for e in labels_doc["labels"] for d in e["labels"]]
    data = {
        "tasks": len(tasks),
        "by_class": dict(Counter(t["class"] for t in tasks)),
        "by_split": dict(Counter(t["split"] for t in tasks)),
        "labels_any": len(labels),
        "labels_full": sum(d["need"] == "full" for d in labels),
        "missing_labels": sorted(
            t["id"] for t in tasks if not any(e["id"] == t["id"] and e["labels"] for e in labels_doc["labels"])
        ),
    }
    return {
        "schema": SCHEMA,
        "task": TASK,
        "upto": tasks_doc["upto"],
        "data_sha256": {"tasks": pb.sha256(pb.canon(tasks_doc)), "labels": pb.sha256(pb.canon(labels_doc))},
        "estimator": pack.ESTIMATOR,
        "budgets": list(ev.BUDGETS),
        "arms": dict(ARMS),
        "params": {
            "backend": "bm25",
            "max_hits": pack.MAX_HITS,
            "full_share": pack.FULL_SHARE,
            "read_next_cap": pack.READ_NEXT_CAP,
            "min_budget": pack.MIN_BUDGET,
        },
        "dataset": data,
        "command": CMD,
        "cells": cells,
        "rows": rows,
        "index": sizes,
        "graph": graph,
        "timing": timing,
    }


# --- Quyết định (§2.8, §2.11) -----------------------------------------------------------------------------------------


def pick(cells: list[Doc], arm: str) -> Doc:
    return next(
        c for c in cells if (c["arm"], c["budget"], c["split"], c["class"]) == (arm, EVAL_BUDGET, "eval", "all")
    )


def micro(c: Doc, key: str) -> float:
    v = c[key]["micro"]
    return float(v) if isinstance(v, (int, float)) else -1.0


def reaches(c: Doc, exact_source: bool) -> bool:
    ok = micro(c, "any") >= MIN_ANY and micro(c, "full") >= MIN_FULL
    return ok and (not exact_source or c["src"]["rate"] == 1.0)


def at(cells: list[Doc], arm: str, split: str) -> Doc:
    key = (arm, EVAL_BUDGET, split, "all")
    return next(c for c in cells if (c["arm"], c["budget"], c["split"], c["class"]) == key)


def graph_verdict(cells: list[Doc]) -> Doc:
    """Chọn cấu hình G theo recall-any ở tập tune (hoà: cấu hình đứng trước), rồi đo lợi trên eval so với B2 (D-852)."""
    best = max(GRAPH_ARMS, key=lambda arm: (micro(at(cells, arm, "tune"), "any"), -list(GRAPH_ARMS).index(arm)))
    base, got = micro(at(cells, "B2", "eval"), "any"), micro(at(cells, best, "eval"), "any")
    lift = round(got - base, 4)
    return {
        "pick": best,
        "tune_any": micro(at(cells, best, "tune"), "any"),
        "base_any": base,
        "eval_any": got,
        "lift": lift,
        "min_lift": MIN_LIFT,
        "stop": lift < MIN_LIFT,
    }


def decide(base_cells: list[Doc], b_cells: list[Doc]) -> Doc:
    a = {arm: pick(base_cells, arm) for arm in ("A0", "A1")}
    b = {arm: pick(b_cells, arm) for arm, _ in PRIOR}
    best_a = {k: max(micro(c, k) for c in a.values()) for k in ("any", "full")}
    best_b = {k: max(micro(c, k) for c in b.values()) for k in ("any", "full")}
    if any(reaches(c, False) for c in a.values()):
        outcome, text = "stop-baseline", "Dừng: baseline đơn giản (A0/A1) đã đạt mốc §2.8; giữ đường Explore (§2.11)."
    elif any(reaches(c, True) for c in b.values()):
        outcome, text = "open-pilot", "Mở pilot T-5521 theo CE-07; mặc định vẫn giữ cũ (D-804), không bật mặc định."
    elif any(best_b[k] > best_a[k] for k in best_b):
        outcome, text = (
            "continue-p1",
            "Chưa đạt mốc §2.8 nhưng B hơn baseline: tiếp P1 (T-5517…), thử từng cải tiến độc lập.",
        )
    else:
        outcome, text = (
            "stop-no-gain",
            "Dừng: pack ở 8k thiếu thân hàm `full` dưới mốc và không nhánh B nào hơn baseline (§2.11).",
        )
    graph = graph_verdict(b_cells)
    if outcome == "continue-p1" and graph["stop"]:
        outcome, text = (
            "stop-p1",
            "Dừng P1/P2 theo D-852: đồ thị một bước không nâng recall-any đủ mức; giữ đường Explore, không mở pilot.",
        )
    prior_gain = micro(b["B2"], "any") > micro(b["B1"], "any") or micro(b["B2"], "full") > micro(b["B1"], "full")
    return {
        "graph": graph,
        "budget": EVAL_BUDGET,
        "split": "eval",
        "thresholds": {"any": MIN_ANY, "full": MIN_FULL, "source": 1.0},
        "best_baseline": best_a,
        "best_b": best_b,
        "outcome": outcome,
        "text": text,
        "gap": {k: round(max(0.0, t - best_b[k]), 4) for k, t in (("any", MIN_ANY), ("full", MIN_FULL))},
        "keep_files_prior": prior_gain,
    }


# --- Báo cáo Markdown -------------------------------------------------------------------------------------------------


def fmt(m: Doc) -> str:
    v = m["micro"]
    return f"{m['num']}/{m['den']}" + ("" if isinstance(v, str) else f" ({v:.2f})".replace(".", ","))


def table(cells: list[Doc], rows: list[tuple[str, int, str, str]]) -> list[str]:
    out = [
        "| Nhánh | Budget | Tập | Lớp | Recall-any | Recall-full | Precision byte | Nguồn khớp | Đủ block |",
        "|---|---:|---|---|---|---|---|---|---|",
    ]
    for key in rows:
        c = next(x for x in cells if (x["arm"], x["budget"], x["split"], x["class"]) == key)
        src = fmt(c["src"] | {"micro": c["src"]["rate"]}) if "src" in c else "n/a"
        done = f"{c['complete']['num']}/{c['complete']['den']}"
        out.append(
            f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {fmt(c['any'])} | {fmt(c['full'])} | {fmt(c['precision'])} | {src} | {done} |"
        )
    return out


def graph_lines(rep: Doc, cells: list[Doc]) -> list[str]:
    g, v = rep["graph"], rep["decision"]["graph"]
    h = g["history_stats"]
    keys = [(a, EVAL_BUDGET, s, "all") for s in ev.SPLITS for a in ("B2", *GRAPH_ARMS)]
    out = [
        f"## Tín hiệu đồ thị một bước (T-5517) ở {EVAL_BUDGET} token",
        f"- Hạt giống = tệp của {g['seed_hits']} hit đầu; mỗi tín hiệu cho tối đa k tệp lân cận mỗi hạt giống (k ∈ {', '.join(map(str, g['per_seed']))}),"
        f" block khớp truy vấn trong các tệp đó (tối đa {g['extra_hits']}) ghép vào danh sách xếp hạng theo chính sách `{g['policy']}` rồi đóng gói như B2.",
        *[f"- G-{k}-K: {g['signals'][k]}." for k in GRAPH_SIGNALS],
        f"- Lịch sử: trung bình {h['commits_mean']} commit đọc mỗi task ({h['used_mean']} dùng được; bỏ {h['bulk_total']} commit hàng loạt và"
        f" {h['single_total']} commit một tệp trên {h['tasks']} task); clone nông cho ít commit hơn và không bao giờ lỗi.",
        "",
        *table(cells, keys),
        "",
        "### Trần mức tệp (tệp của nhãn có nằm trong tập ứng viên không; không phải recall block)",
        "| Tập | Nhãn | Hạt giống | + import | + đồng thay đổi | + cả hai | Số tệp trung bình (hạt giống → cả hai) |",
        "|---|---:|---|---|---|---|---|",
    ]
    for split in ev.SPLITS:
        c = g["ceiling"][split]
        cov = [f"{c['covered'][k]}/{c['labels']}" for k in CEIL_SETS]
        out.append(
            f"| {split} | {c['labels']} | {' | '.join(cov)} | {c['files_mean']['seed']} → {c['files_mean']['both']} |"
        )
    out += [
        "",
        f"- Chọn theo tune: `{v['pick']}` (recall-any {v['tune_any']:.2f}); trên eval {v['eval_any']:.2f} so với B2 {v['base_any']:.2f},"
        f" lợi {v['lift']:+.2f} (cần ≥ {v['min_lift']:.2f}).",
        "",
    ]
    return out


def render_md(rep: Doc, base: Doc) -> str:
    cells = base["cells"] + rep["cells"]
    arms = ("A0", "A1", "B1", "B2")
    d, t, dec = rep["dataset"], rep["timing"], rep["decision"]
    keys8 = [(a, EVAL_BUDGET, "eval", "all") for a in arms]
    keys_budget = [(a, b, s, "all") for s in ("eval", "all") for b in rep["budgets"] for a in arms]
    keys_class = [(a, EVAL_BUDGET, "eval", c) for c in ev.CLASSES for a in arms]
    lines = [
        "# XCE — báo cáo P0 ngoại tuyến (T-5516, T-5517)",
        "",
        f"Máy sinh từ `research/data/xce/{OFFLINE}`; không sửa tay. Tái lập (cần lịch sử git đầy đủ và CPython ≥ 3.14): `{rep['command']}`;"
        f" kiểm không cần git: `python3 scripts/xt_eng/retrieval_eval.py check {REPORT}`. 0 USD, không gọi mô hình hay mạng.",
        "",
        "## Dữ liệu",
        f"- upto `{rep['upto']}`; tasks sha256 `{rep['data_sha256']['tasks'][:16]}`, labels `{rep['data_sha256']['labels'][:16]}`.",
        f"- {d['tasks']} task ({', '.join(f'{k} {v}' for k, v in sorted(d['by_class'].items()))}; tập {', '.join(f'{k} {v}' for k, v in sorted(d['by_split'].items()))});"
        f" nhãn {d['labels_any']} any, trong đó {d['labels_full']} full; task thiếu nhãn: {', '.join(d['missing_labels']) or 'không'}.",
        f"- Estimator: {rep['estimator']}. Nhánh A0/A1 lấy từ `baseline.json` (estimator theo byte mục); B tính cả khối JSON, chặt hơn.",
        *[f"- {arm}: {text}" for arm, text in sorted(rep["arms"].items())],
        f"- Tham số: {', '.join(f'{k}={v}' for k, v in sorted(rep['params'].items()))}.",
        "",
        f"## Mốc §2.8 ở {EVAL_BUDGET} token, tập eval",
        *table(cells, keys8),
        "",
        "## Ba budget, tập eval và tất cả",
        *table(cells, keys_budget),
        "",
        f"## Theo lớp ở {EVAL_BUDGET} token, tập eval",
        *table(cells, keys_class),
        "",
        "## Trạng thái pack (B1/B2, mọi task)",
        *[
            f"- {c['arm']} {c['budget']}: {c['status']}"
            for c in rep["cells"]
            if (c["split"], c["class"]) == ("all", "all") and c["arm"] in ("B1", "B2")
        ],
        "",
        *graph_lines(rep, cells),
        "## Thời gian và kích thước index (phụ thuộc máy, không kiểm)",
        f"- Máy: {t['machine']}, CPython {t['python']}. Dựng nguội (snapshot đầu) {t['cold_s']} giây; làm mới ấm cùng snapshot không đổi {t['warm_same_ms']} ms"
        f" (chỉ đọc và băm); cập nhật tăng dần giữa hai snapshot xa nhau trong lịch sử (không phải một lần sửa) trung bình {t['update_ms_mean']} ms;"
        f" một truy vấn + đóng gói trung bình {t['query_ms_mean']} ms (BM25 stdlib).",
        f"- Index theo snapshot: {min(s['files'] for s in rep['index'])}–{max(s['files'] for s in rep['index'])} tệp,"
        f" {min(s['blocks'] for s in rep['index'])}–{max(s['blocks'] for s in rep['index'])} block,"
        f" {min(s['postings'] for s in rep['index'])}–{max(s['postings'] for s in rep['index'])} mục token-theo-trường.",
        "",
        "## Quyết định",
        f"- {dec['text']} (outcome `{dec['outcome']}`).",
        f"- Tốt nhất ở {dec['budget']}/{dec['split']}: baseline any {dec['best_baseline']['any']:.2f}, full {dec['best_baseline']['full']:.2f};"
        f" B any {dec['best_b']['any']:.2f}, full {dec['best_b']['full']:.2f}; mốc any ≥ {dec['thresholds']['any']}, full ≥ {dec['thresholds']['full']}, nguồn 100 %.",
        f"- Khoảng cách tới mốc của nhánh B tốt nhất: any {dec['gap']['any']:.2f}, full {dec['gap']['full']:.2f}.",
        f"- Tín hiệu `files:` (B2 so B1): {'giữ — tăng recall' if dec['keep_files_prior'] else 'không tăng recall ở tập eval'}.",
        "",
    ]
    return "\n".join(lines)


# --- Kiểm và CLI ------------------------------------------------------------------------------------------------------


def check_report(project: Path, data: Path, report: Path) -> list[str]:
    """Kiểm không cần git: dữ liệu, baseline, bản Markdown và quyết định khớp `offline.json`."""
    t, lab, base, rep = (pb.load_json(data / n) for n in ("tasks.json", "labels.json", "baseline.json", OFFLINE))
    if t is None or lab is None or base is None or rep is None:
        return [f"thiếu hay hỏng tasks.json/labels.json/baseline.json/{OFFLINE}"]
    errs = []
    if rep.get("data_sha256") != {"tasks": pb.sha256(pb.canon(t)), "labels": pb.sha256(pb.canon(lab))}:
        errs.append(f"{OFFLINE} không khớp bộ dữ liệu hiện có — chạy lại `{CMD}`")
    if rep.get("decision") != decide(base["cells"], rep["cells"]):
        errs.append("quyết định không khớp số trong báo cáo")
    path = project / report
    if not path.is_file() or path.read_text(encoding="utf-8") != render_md(rep, base):
        errs.append(f"{report} không phải bản dựng từ {OFFLINE} — chạy lại `{CMD}`")
    return errs


def cmd_report(args: argparse.Namespace) -> int:
    data = ev.data_dir(args)
    t, lab, base = (pb.load_json(data / n) for n in ("tasks.json", "labels.json", "baseline.json"))
    if t is None or lab is None or base is None:
        return ev.refuse(["thiếu hay hỏng tasks.json/labels.json/baseline.json"], 2)
    errs = ev.structure_errors(t, lab)
    if errs:
        return ev.refuse(errs, 2)
    rep = evaluate(ev.Repo(Path(args.project)), t, lab)
    rep["timing"] |= {"machine": f"{os.cpu_count()} CPU", "python": sys.version.split()[0]}
    rep["decision"] = decide(base["cells"], rep["cells"])
    text = render_md(rep, base)
    if args.write:
        out = Path(args.project) / REPORT
        out.parent.mkdir(parents=True, exist_ok=True)
        (data / OFFLINE).write_text(ev.dump(rep), encoding="utf-8")
        out.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


def cmd_check_report(args: argparse.Namespace) -> int:
    errs = check_report(Path(args.project), ev.data_dir(args), Path(args.report))
    if errs:
        return ev.refuse(errs, 1)
    print("OK")
    return 0
