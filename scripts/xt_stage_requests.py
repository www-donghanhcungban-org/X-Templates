"""Lát chuẩn bị request-ID cho reopen; chỉ dùng cùng giao dịch update_stage của core."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

Doc = dict[str, Any]
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
REV_RE = re.compile(r"[0-9a-f]{64}")


class RequestError(ValueError):
    """Request không hợp lệ, trùng ID khác nội dung hoặc sổ receipt hỏng."""


@dataclass(frozen=True)
class ReopenRequest:
    request_id: str
    expected_revision: str
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not ID_RE.fullmatch(self.request_id):
            raise RequestError("request-id phải là 1–64 ký tự ASCII chữ/số/._-, bắt đầu bằng chữ/số")
        if not isinstance(self.expected_revision, str) or not REV_RE.fullmatch(self.expected_revision):
            raise RequestError("request-id cần expected-revision đầy đủ 64 hex chữ thường")
        if not isinstance(self.reason, str):
            raise RequestError("reason phải là chuỗi")

    def metadata(self) -> Doc:
        # reason nằm trong event hiện có; không ghi thêm bản sao của nội dung đó.
        return {"schema": 1, "id": self.request_id, "expected_revision": self.expected_revision}


def _read_request(event: Doc) -> ReopenRequest:
    meta = event.get("request")
    if not isinstance(meta, dict) or set(meta) != {"schema", "id", "expected_revision"}:
        raise RequestError("metadata request trong sổ không hợp lệ")
    if type(meta["schema"]) is not int or meta["schema"] != 1 or event.get("event") != "reopen":
        raise RequestError("schema/operation request không được hỗ trợ")
    return ReopenRequest(meta["id"], meta["expected_revision"], event.get("reason"))


def _find(led: Doc | None, wanted: ReopenRequest) -> int | None:
    """Chỉ đọc sổ đã được core kiểm; ID duy nhất xuyên mọi cycle trong một sổ."""
    if led is None:
        return None
    found = None
    seen: set[str] = set()
    for index, event in enumerate(led["history"]):
        if "request" not in event:
            continue  # sổ cũ không có request-ID vẫn đọc được
        previous = _read_request(event)
        if previous.request_id in seen:
            raise RequestError("request-id xuất hiện nhiều lần trong sổ; cần đối chiếu trước")
        seen.add(previous.request_id)
        if previous.request_id == wanted.request_id:
            if previous != wanted:
                raise RequestError("request-id đã dùng cho nội dung hoặc revision khác")
            found = index
    return found


def _receipt(core: ModuleType, led: Doc, index: int, *, replayed: bool) -> Doc:
    event = led["history"][index]
    return {
        "schema": 1,
        "request_id": event["request"]["id"],
        "operation": "reopen",
        "event_index": index,
        "cycle": event["cycle"],
        "stage": event["stage"],
        "outcome": "applied",
        "replayed": replayed,
        "current_revision": core._stage_revision(led),
    }


class _Replay(Exception):
    """Thoát callback trước write_atomic; không ghi lại sổ khi đã có receipt."""

    def __init__(self, receipt: Doc) -> None:
        super().__init__("request already applied")
        self.receipt = receipt


def reopen(core: ModuleType, base: Path, request: ReopenRequest) -> Doc:
    """Dùng lock, validator và atomic write sẵn có; replay không thực hiện chuyển trạng thái."""

    def apply(led: Doc | None) -> Doc:
        index = _find(led, request)
        if led is not None and index is not None:
            raise _Replay(_receipt(core, led, index, replayed=True))
        # ID chưa dùng: luôn kiểm revision và điều kiện reopen hiện hành.
        new: Doc = core._stage_reopen(core._stage_expected(led, request.expected_revision), request.reason)
        new["history"][-1]["request"] = request.metadata()
        return new

    try:
        result = core.update_stage(base, apply)
    except _Replay as exc:
        return exc.receipt
    # Chỉ trả receipt thành công sau khi update_stage đã ghi nguyên tử.
    return _receipt(core, result, len(result["history"]) - 1, replayed=False)


def cmd(core: ModuleType, args: argparse.Namespace, base: Path) -> int:
    """Cờ opt-in trả receipt JSON; không đi qua lối ghi sổ thứ hai."""
    try:
        request = ReopenRequest(args.request_id, args.expect_revision, args.reason)
        receipt = reopen(core, base, request)
    except (RequestError, core.StageError, OSError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, ensure_ascii=False))
    return 0
