"""`patch_used`: `mock.patch.object` đỏ ngay khi vá nhầm tên — tên không tồn tại, hoặc mã đang kiểm không hề đọc.

`mock.patch.object` chỉ chặn tên không tồn tại. Vá một tên có thật mà mã đang kiểm không đọc (dời hàm sang module khác,
nhập lại bản sao, hằng chỉ dùng lúc định nghĩa) thì test vẫn xanh mà không còn kiểm gì. `patch_used` đọc bytecode mọi
hàm trong nguồn của mã đang kiểm và đòi thấy lượt đọc đúng tên đó. Không lần được tên đọc động (`getattr(m, "x")`):
ca như thế báo đỏ, dùng `mock.patch.object` và nêu lý do ở chỗ gọi.
"""

from __future__ import annotations

import dis
import functools
import inspect
from collections.abc import Iterator
from pathlib import Path
from types import CodeType, ModuleType
from typing import Any
from unittest import mock

_GLOBAL_OPS = frozenset({"LOAD_GLOBAL", "LOAD_NAME", "LOAD_FROM_DICT_OR_GLOBALS"})


class PatchTargetError(AssertionError):
    """Vá nhầm chỗ: mã đang kiểm không đọc tên được vá."""


def _function_codes(code: CodeType) -> Iterator[CodeType]:
    """Code object của mọi hàm (kể cả lồng, lambda) trong `code`; thân module và thân lớp chạy lúc nạp nên không tính."""
    if code.co_flags & inspect.CO_OPTIMIZED:
        yield code
    for const in code.co_consts:
        if isinstance(const, CodeType):
            yield from _function_codes(const)


@functools.lru_cache(maxsize=None)
def _reads(path: str) -> tuple[frozenset[str], frozenset[str]]:
    """(tên toàn cục, tên thuộc tính) mà các hàm trong tệp nguồn `path` đọc."""
    names: set[str] = set()
    attrs: set[str] = set()
    for code in _function_codes(compile(Path(path).read_bytes(), path, "exec")):
        for op in dis.get_instructions(code):
            if op.opname in _GLOBAL_OPS:
                names.add(str(op.argval))
            elif op.opname == "LOAD_ATTR":
                attrs.add(str(op.argval))
    return frozenset(names), frozenset(attrs)


def patch_used(target: object, name: str, *args: Any, user: ModuleType | None = None, **kwargs: Any) -> Any:
    """Như `mock.patch.object(target, name, …)`. `user` là module đang được kiểm, mặc định chính `target`.

    `target is user`: một hàm của `user` phải đọc biến toàn cục `name`. Khác (vd. `user.subprocess`, `sys`): một hàm của
    `user` phải đọc thuộc tính `.name`. Không thoả, hoặc `target` không có `name` → `PatchTargetError`."""
    if user is None:
        if not isinstance(target, ModuleType):
            raise PatchTargetError(f"vá {name!r} trên {target!r} không phải module: nêu `user=` (module đang kiểm)")
        user = target
    label = user.__name__
    if not hasattr(target, name):
        raise PatchTargetError(f"{getattr(target, '__name__', target)!r} không có {name!r}")
    source = inspect.getsourcefile(user)
    if source is None:
        raise PatchTargetError(f"{label} không có tệp nguồn để kiểm lượt đọc {name!r}")
    names, attrs = _reads(source)
    if name not in (names if target is user else attrs):
        raise PatchTargetError(f"không hàm nào của {label} đọc {name!r}: vá tên này không đổi hành vi đang kiểm")
    return mock.patch.object(target, name, *args, **kwargs)
