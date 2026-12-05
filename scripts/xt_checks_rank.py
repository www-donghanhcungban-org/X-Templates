"""Bản check nào còn hiệu lực trên một head (T-2404, #1075) — hàm thuần, chỉ stdlib, dùng chung cho rollup GraphQL
(`--pr-json`, `gh pr view`) và rollup dựng từ REST (`rest_rollup` của xt.py).

Một head có thể mang nhiều bản check cùng tên: re-run trong cùng lần chạy, hoặc lần chạy (check suite) mới của cùng
workflow — ví dụ PR nháp chạy bản rút gọn (job nặng `skipped`, `quality` đỏ) rồi `ready_for_review` chạy bản đủ. Lần
chạy mới thay toàn bộ lần cũ của cùng workflow: thứ tự lần chạy đứng ĐẦU khi xếp hạng, rồi mới đến thời điểm bắt đầu
và id (bản `skipped` của lần nháp bắt đầu muộn hơn từng che bản thật đỏ của lần đủ — xanh giả).
"""

from __future__ import annotations

import re
from typing import Any

RUN_RE = re.compile(r"/actions/runs/(\d+)(?:/|$)")
# Bản chỉ có ở lần chạy cũ mà không chặn gì (xanh, bị bỏ qua) → bỏ hẳn. CANCELLED/STALE KHÔNG nằm đây: bản khởi
# `CI_RED` ở base và job quá `timeout-minutes` cũng ra CANCELLED — bỏ đi là xanh giả; chúng thành `QUEUED` (chờ).
SUPERSEDED_QUIET = {"SUCCESS", "SKIPPED", "NEUTRAL"}

Rank = tuple[int, int, str, int]
Key = tuple[str, str, str, str]


def run_order(c: dict[str, Any]) -> int:
    """Thứ tự lần chạy chứa bản check, lớn hơn = mới hơn: REST → `checkSuiteId` (id check suite, `rest_rollup` đặt);
    GraphQL → run id trong `detailsUrl` (`…/actions/runs/<id>/job/…`). Không biết → -1 (xếp như trước T-1075)."""
    suite = c.get("checkSuiteId")
    if type(suite) is int:
        return suite
    m = RUN_RE.search(str(c.get("detailsUrl") or ""))
    return int(m.group(1)) if m else -1


def rank(c: dict[str, Any]) -> Rank:
    """Thứ hạng "mới nhất": lần chạy trước; trong cùng lần chạy, thời điểm bắt đầu rồi id. Thiếu thời điểm (vừa xếp
    hàng) = mới nhất — chiều chặt, không để bản xanh cũ che lần chạy lại. Id một mình không đủ: suite cũ treo `queued`
    có thể mang id lớn hơn (#208)."""
    raw, cid = c.get("startedAt"), c.get("databaseId")
    started = raw if isinstance(raw, str) else ""
    return (run_order(c), 0 if started else 1, started, cid if type(cid) is int else -1)


def _workflow(c: dict[str, Any]) -> tuple[str, str, str] | None:
    flow = c.get("workflowName")
    if not isinstance(flow, str) or not flow or run_order(c) < 0:
        return None
    return (str(c.get("__typename")), str(c.get("appId")), flow)


def _key(c: dict[str, Any]) -> Key:
    name = str(c.get("name") or c.get("context"))
    return (str(c.get("__typename")), str(c.get("appId")), str(c.get("workflowName")), name)


def _state(c: dict[str, Any]) -> str:
    return str(c.get("conclusion") or "") if c.get("status") == "COMPLETED" else "PENDING"


def supersede(rollup: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Lần chạy cũ của cùng workflow (cùng loại, app, `workflowName`) khi đã có lần mới hơn: bản trùng tên với lần mới
    để `rank` loại; bản chỉ có ở lần cũ — xanh/bỏ qua/huỷ → bỏ, còn lại (đỏ, đang chạy) → `QUEUED`: lần mới chưa tạo
    bản thay (job `needs` chỉ sinh check-run khi job con xong), chờ chứ không báo đỏ, cũng không coi là xanh."""
    newest: dict[tuple[str, str, str], int] = {}
    for c in rollup:
        flow = _workflow(c)
        if flow is not None:
            newest[flow] = max(newest.get(flow, -1), run_order(c))
    fresh = {_key(c) for c in rollup if (f := _workflow(c)) is not None and run_order(c) == newest[f]}
    out: list[dict[str, Any]] = []
    for c in rollup:
        flow = _workflow(c)
        if flow is None or run_order(c) == newest[flow] or _key(c) in fresh:
            out.append(c)
        elif _state(c) not in SUPERSEDED_QUIET:
            out.append({**c, "status": "QUEUED", "conclusion": ""})
    return out


def latest(rollup: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mỗi khoá (loại, app, workflow, tên) chỉ giữ bản xếp hạng cao nhất; hoà (không có gì để xếp) → giữ cả. Khác app,
    khác workflow hoặc khác nguồn (check-run/commit status) là check khác (AUD-CODE-007)."""
    rollup = supersede(rollup)
    best: dict[Key, Rank] = {}
    for c in rollup:
        best[_key(c)] = max(best.get(_key(c), rank(c)), rank(c))
    return [c for c in rollup if rank(c) == best[_key(c)]]


def rest_entry(c: dict[str, Any], flows: dict[int, str]) -> dict[str, Any]:
    """Một check-run REST (`GET commits/{sha}/check-runs`) → bản dạng rollup GraphQL, kèm `databaseId`,
    `checkSuiteId` và `workflowName` (tra `flows` theo id suite) khi có."""
    app, suite = c.get("app"), c.get("check_suite")
    sid = suite.get("id") if isinstance(suite, dict) else None
    out: dict[str, Any] = {
        "__typename": "CheckRun",
        "name": c.get("name"),
        "status": str(c.get("status", "")).upper(),
        "conclusion": str(c.get("conclusion") or "").upper(),
    }
    extra = {
        "startedAt": c.get("started_at") if isinstance(c.get("started_at"), str) else None,
        "appId": app["id"] if isinstance(app, dict) and "id" in app else None,
        "databaseId": c.get("id") if type(c.get("id")) is int else None,
        "checkSuiteId": sid if type(sid) is int else None,
        "workflowName": flows.get(sid) if type(sid) is int else None,
    }
    return out | {k: v for k, v in extra.items() if v is not None}


def shared_suites(runs: list[dict[str, Any]]) -> bool:
    """Có tên check (cùng app) nằm ở ≥ 2 check suite của head — dấu hiệu một workflow chạy nhiều lần, chỉ khi đó mới
    cần hỏi thêm bản đồ suite → workflow (`suite_workflows`)."""
    seen: dict[tuple[str, str], int] = {}
    for c in runs:
        entry = rest_entry(c, {})
        sid = entry.get("checkSuiteId")
        if sid is None:
            continue
        key = (str(entry.get("appId")), str(entry.get("name")))
        if seen.setdefault(key, sid) != sid:
            return True
    return False


def suite_workflows(pages: list[Any]) -> dict[int, str]:
    """`GET actions/runs?head_sha=…` (các trang) → {id check suite: định danh workflow}. REST check-run không mang
    workflow; thiếu bản đồ thì `supersede` không áp cho REST (chỉ còn xếp theo suite trong cùng tên)."""
    out: dict[int, str] = {}
    for page in pages:
        for run in page.get("workflow_runs") or [] if isinstance(page, dict) else []:
            if isinstance(run, dict) and type(run.get("check_suite_id")) is int and run.get("workflow_id") is not None:
                event = run.get("event")
                # Cùng workflow nhưng khác sự kiện (push + pull_request trên một head) là hai dòng chạy độc lập.
                out[run["check_suite_id"]] = f"workflow:{run['workflow_id']}" + (
                    f":{event}" if isinstance(event, str) else ""
                )
    return out
