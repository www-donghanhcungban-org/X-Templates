"""SESSION-CHECK lõi chỉ đọc: SC-01…SC-04, SC-06 (SPEC-session-check, D-752, ADR-0172, T-5756).

Mỗi kiểm là một hàm `scNN(ctx) -> Result` đăng ký ở `CHECKS`; kiểm sau (SC-05, SC-07…SC-09) thêm hàm và một dòng đăng
ký. Không ghi gì, không gọi lệnh ngoài, không gọi mạng. Payload hook, biến môi trường, tên repo/nhánh và khoá `xt.yaml`
do bên gọi đưa vào (một nhà đọc `xt.yaml`: `xt.py`). Payload không cho biết → `UNK` kèm cách làm cho biết, không đoán.
Hồ sơ mong đợi (`session-profile.json`) sai khoá hay sai kiểu → `ProfileError` (lệnh trả exit 2, không in khối đoán mò).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import xt_tiers
from xt_review_ceiling import EFFORT_ORDER

OK, WARN, UNK, FAIL = "OK", "WARN", "UNK", "FAIL"
BUDGET = 1800  # ký tự tối đa của khối trạng thái (SPEC §2.1)
EFFORT_ENV = (
    "CLAUDE_EFFORT",
    "CLAUDE_CODE_EFFORT_LEVEL",
)  # thứ tự đọc khi payload không có effort (SPEC §5: chưa xác minh)
REMOTE_ENV = "CLAUDE_CODE_REMOTE"  # "true" ở phiên cloud (chưa xác minh)
PROFILE_KEYS = {"schema", "note", "main", "name_pattern", "settings", "xt_yaml", "core_rules", "accepted"}
MAIN_KEYS = {"recommended", "effort_max", "permission_modes"}
SETTINGS_KEYS = {"env", "forbid_keys", "forbid_env", "required_hooks"}
ACCEPTED_KEYS = {"id", "reason", "until"}
MAX_CORE_RULES = 8
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SUFFIX_RE = re.compile(r"\[[^\]]*\]\Z")  # `claude-opus-5-5[1m]` → bỏ đuôi ngữ cảnh


class ProfileError(ValueError):
    """Hồ sơ sai: thông điệp nêu khoá (SC-S07)."""


@dataclass(frozen=True)
class Profile:
    recommended: tuple[str, ...]
    effort_max: str
    permission_modes: tuple[str, ...]
    name_pattern: str
    settings: Mapping[str, Any]
    xt_yaml: Mapping[str, str]
    core_rules: tuple[str, ...]
    accepted: tuple[Mapping[str, str], ...]


@dataclass(frozen=True)
class TierTable:
    """Tên bậc theo thứ tự của `model-tiers.json` và bảng tên model (ID, bí danh; chữ thường) → tên bậc."""

    names: tuple[str, ...]
    models: Mapping[str, str]
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    """Một dòng kết quả: `fix` là lệnh sửa (WARN/FAIL), cách làm cho biết (UNK) hoặc ghi chú (OK)."""

    id: str
    level: str
    who: str
    reason: str
    fix: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"id": self.id, "level": self.level, "who": self.who, "reason": self.reason, "fix": self.fix}

    def line(self) -> str:
        tail = f" → {self.fix}" if self.fix else ""
        return f"{self.id} {self.level} [{self.who}] {self.reason}{tail}"


@dataclass
class Ctx:
    """Đầu vào của các kiểm; mọi trường do bên gọi đọc rồi đưa vào (test truyền giả)."""

    profile: Profile
    tiers: TierTable | None = None
    payload: Mapping[str, Any] = field(default_factory=dict)
    env: Mapping[str, str] = field(default_factory=dict)
    repo: str = ""
    branch: str = ""
    xt_yaml: Mapping[str, str] | None = None


# Hồ sơ và bảng bậc


def read_json(path: Path) -> Any:
    """JSON của tệp; không đọc/không phân tích được → `ProfileError` nêu tệp."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ProfileError(f"{path.name}: không đọc được ({type(exc).__name__})") from exc


def tier_table(doc: Any) -> TierTable | None:
    """Bảng bậc từ nội dung `model-tiers.json` (dựng bằng `xt_tiers.build`); bảng hỏng → None (SC-01 báo `UNK`)."""
    if not isinstance(doc, dict):
        return None
    built = xt_tiers.build(doc)
    if not built.ok:
        return None
    names = tuple(str(n) for n in doc["tiers"])
    models: dict[str, str] = {}
    for family, rank in {**built.by_alias, **built.by_id}.items():
        models[family.lower()] = names[rank - 1]
        models[built.ids[family].lower()] = names[rank - 1]
    return TierTable(names, models, tuple(sorted(f.lower() for f in built.by_alias)))


def _str_list(obj: Any, key: str) -> tuple[str, ...]:
    if not isinstance(obj, list) or not all(isinstance(x, str) and x for x in obj):
        raise ProfileError(f"{key}: phải là danh sách chuỗi khác rỗng")
    return tuple(obj)


def _str_map(obj: Any, key: str) -> dict[str, str]:
    if not isinstance(obj, dict) or not all(isinstance(v, str) for v in obj.values()):
        raise ProfileError(f"{key}: phải là object chuỗi → chuỗi")
    return {str(k): v for k, v in obj.items()}


def _object(obj: Any, key: str, keys: set[str], optional: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Object có đúng các khoá `keys` (trừ `optional` được vắng); khoá lạ hay thiếu → `ProfileError` nêu khoá."""
    if not isinstance(obj, dict):
        raise ProfileError(f"{key}: phải là object")
    extra = sorted(set(obj) - keys)
    if extra:
        raise ProfileError(f"{key}: khoá lạ {', '.join(extra)}")
    missing = sorted(keys - optional - set(obj))
    if missing:
        raise ProfileError(f"{key}: thiếu khoá {', '.join(missing)}")
    return obj


def _accepted(obj: Any) -> tuple[Mapping[str, str], ...]:
    if not isinstance(obj, list):
        raise ProfileError("accepted: phải là danh sách")
    out = []
    for i, item in enumerate(obj):
        entry = _str_map(_object(item, f"accepted[{i}]", ACCEPTED_KEYS, frozenset({"reason"})), f"accepted[{i}]")
        if not DATE_RE.fullmatch(entry["until"]):
            raise ProfileError(f"accepted[{i}].until: phải dạng YYYY-MM-DD")
        out.append(entry)
    return tuple(out)


def _pattern(obj: Any) -> str:
    """`name_pattern` chỉ dùng `{repo}` và `{branch}`; mẫu khác (khoá lạ, ngoặc lẻ) → `ProfileError`."""
    if not isinstance(obj, str) or not obj:
        raise ProfileError("name_pattern: phải là chuỗi khác rỗng")
    try:
        obj.format(repo="r", branch="b")
    except (KeyError, IndexError, ValueError) as exc:
        raise ProfileError(f"name_pattern: chỉ dùng {{repo}} và {{branch}} ({type(exc).__name__})") from exc
    return obj


def _main(obj: Any, tiers: TierTable | None) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    main = _object(obj, "main", MAIN_KEYS)
    recommended = _str_list(main["recommended"], "main.recommended")
    unknown = [t for t in recommended if tiers is not None and t not in tiers.names]
    if unknown:
        raise ProfileError(f"main.recommended: bậc không có trong model-tiers.json: {', '.join(unknown)}")
    effort_max = main["effort_max"]
    if effort_max not in EFFORT_ORDER:
        raise ProfileError(f"main.effort_max: phải là một trong {', '.join(EFFORT_ORDER)}")
    return recommended, str(effort_max), _str_list(main["permission_modes"], "main.permission_modes")


def _settings(obj: Any) -> dict[str, Any]:
    settings = _object(obj, "settings", SETTINGS_KEYS, frozenset({"forbid_env"}))
    _str_map(settings["env"], "settings.env")
    for key in ("forbid_keys", "forbid_env", "required_hooks"):
        if key in settings:
            _str_list(settings[key], f"settings.{key}")
    return settings


def _core_rules(obj: Any) -> tuple[str, ...]:
    rules = _str_list(obj, "core_rules")
    if len(rules) > MAX_CORE_RULES:
        raise ProfileError(f"core_rules: tối đa {MAX_CORE_RULES} dòng")
    return rules


def parse_profile(doc: Any, tiers: TierTable | None) -> Profile:
    """Hồ sơ schema 1 (SPEC §2.6): khoá lạ, thiếu khoá, kiểu sai hay bậc lạ → `ProfileError` nêu khoá (không đoán).
    Bảng bậc vắng (`tiers` None) thì không kiểm được tên bậc; SC-01 sẽ báo `UNK`."""
    top = _object(doc, "hồ sơ", PROFILE_KEYS, frozenset({"note"}))
    if top["schema"] != 1:
        raise ProfileError("schema: chỉ nhận 1")
    recommended, effort_max, modes = _main(top["main"], tiers)
    return Profile(
        recommended=recommended,
        effort_max=effort_max,
        permission_modes=modes,
        name_pattern=_pattern(top["name_pattern"]),
        settings=_settings(top["settings"]),
        xt_yaml=_str_map(top["xt_yaml"], "xt_yaml"),
        core_rules=_core_rules(top["core_rules"]),
        accepted=_accepted(top["accepted"]),
    )


# SC-01 — model phiên chính (chỉ thông tin, không bao giờ WARN/FAIL)


def model_name(payload: Mapping[str, Any]) -> str:
    """`model` của payload: chuỗi, hoặc object có `id`/`display_name`; vắng → ""."""
    raw = payload.get("model")
    if isinstance(raw, dict):
        raw = raw.get("id") or raw.get("display_name")
    return raw.strip() if isinstance(raw, str) else ""


def tier_of(name: str, table: TierTable) -> str | None:
    """Bậc của model: khớp ID/bí danh nguyên văn, ID có đuôi ngày, hoặc bí danh đứng thành từ (`Opus 5.5`)."""
    key = SUFFIX_RE.sub("", name.lower()).rpartition("/")[2]
    if key in table.models:
        return table.models[key]
    for model, tier in table.models.items():
        if model not in table.aliases and key.startswith(model + "-"):
            return tier
    for alias in table.aliases:
        if re.search(rf"\b{re.escape(alias)}\b", key):
            return table.models[alias]
    return None


def sc01(ctx: Ctx) -> Result:
    name = model_name(ctx.payload)
    if not name:
        return Result("SC-01", UNK, "H", "payload không có model", "chạy `/status` để xem model")
    if ctx.tiers is None:
        return Result("SC-01", UNK, "H", f"model {name[:60]}; không đọc được model-tiers.json", "cập nhật khung")
    tier = tier_of(name, ctx.tiers)
    want = ", ".join(ctx.profile.recommended)
    if tier is None:
        return Result("SC-01", OK, "H", f"model {name[:60]} không có trong model-tiers.json", f"khuyến nghị {want}")
    if tier in ctx.profile.recommended:
        return Result("SC-01", OK, "H", f"model {name[:60]} (bậc {tier}, đúng khuyến nghị)")
    return Result(
        "SC-01", OK, "H", f"model {name[:60]} (bậc {tier}, người dùng chọn)", f"khuyến nghị {want} (`/model`, tuỳ ý)"
    )


# SC-02 — effort


def effort_of(ctx: Ctx) -> str:
    raw = ctx.payload.get("effort")
    level = raw.get("level") if isinstance(raw, dict) else raw
    if isinstance(level, str) and level.strip():
        return level.strip().lower()
    return next((ctx.env[k].strip().lower() for k in EFFORT_ENV if ctx.env.get(k, "").strip()), "")


def sc02(ctx: Ctx) -> Result:
    level = effort_of(ctx)
    cap = ctx.profile.effort_max
    if not level:
        return Result("SC-02", UNK, "H", "payload và môi trường không có effort", "chạy `/effort` để xem mức")
    if level not in EFFORT_ORDER:
        return Result(
            "SC-02", UNK, "H", f"effort lạ {level[:20]}", f"đặt `/effort` một trong {', '.join(EFFORT_ORDER)}"
        )
    if EFFORT_ORDER.index(level) > EFFORT_ORDER.index(cap):
        return Result("SC-02", WARN, "H", f"effort {level} vượt {cap} (chỉ tốn chi phí)", f"`/effort {cap}`")
    return Result("SC-02", OK, "H", f"effort {level}")


# SC-03 — chế độ quyền


def sc03(ctx: Ctx) -> Result:
    mode = ctx.payload.get("permission_mode")
    if not isinstance(mode, str) or not mode:
        return Result(
            "SC-03", UNK, "H", "payload không có permission_mode", "xem chế độ ở dòng trạng thái của Claude Code"
        )
    allowed = ctx.profile.permission_modes
    if mode in allowed:
        return Result("SC-03", OK, "H", f"chế độ {mode}")
    fix = "chọn Auto: Shift+Tab hoặc `claude --permission-mode auto`; phiên cloud: bộ chọn chế độ quyền"
    return Result("SC-03", WARN, "H", f"chế độ {mode[:40]} ngoài {', '.join(allowed)}", fix)


# SC-04 — tên phiên (LOOP-HARNESS-028)


def sc04(ctx: Ctx) -> Result:
    if not ctx.repo or not ctx.branch:
        return Result(
            "SC-04", UNK, "H", "không biết tên repo hoặc nhánh", "chạy trong cây git có nhánh (không detached)"
        )
    if "session_title" not in ctx.payload:
        return Result("SC-04", UNK, "H", "payload không có session_title", "xem tên phiên ở đầu cửa sổ Claude Code")
    want = ctx.profile.name_pattern.format(repo=ctx.repo, branch=ctx.branch)
    title = ctx.payload.get("session_title")
    if isinstance(title, str) and title.strip() == want:
        return Result("SC-04", OK, "A" if remote(ctx) else "H", f"tên phiên {want}")
    shown = title.strip()[:60] if isinstance(title, str) and title.strip() else "(trống)"
    if remote(ctx):
        return Result("SC-04", WARN, "A", f"tên phiên {shown} khác {want}", f'tool set_session_title "{want}"')
    return Result("SC-04", WARN, "H", f"tên phiên {shown} khác {want}", f"`/rename {want}`")


def remote(ctx: Ctx) -> bool:
    return ctx.env.get(REMOTE_ENV, "").strip().lower() == "true"


# SC-06 — xt.yaml


def sc06(ctx: Ctx) -> Result:
    if ctx.xt_yaml is None:
        return Result("SC-06", UNK, "A", "chưa đọc được xt.yaml", "chạy ở gốc repo có xt.yaml")
    diffs = [
        f"{k}: {ctx.xt_yaml.get(k, '(vắng)')[:40]} ≠ {v}"
        for k, v in ctx.profile.xt_yaml.items()
        if ctx.xt_yaml.get(k) != v
    ]
    if not diffs:
        return Result("SC-06", OK, "A", f"xt.yaml khớp hồ sơ ({len(ctx.profile.xt_yaml)} khoá)")
    fix = "Edit xt.yaml theo hồ sơ; đổi merge_autonomy thì kèm `loop decide` (D-NNN)"
    return Result("SC-06", WARN, "A", "; ".join(diffs), fix)


CHECKS: dict[str, Callable[[Ctx], Result]] = {
    "SC-01": sc01,
    "SC-02": sc02,
    "SC-03": sc03,
    "SC-04": sc04,
    "SC-06": sc06,
}

EXPLAIN: dict[str, str] = {
    "SC-01": "Đọc payload.model, tra bậc ở model-tiers.json. Chỉ thông tin: không WARN/FAIL. Ai sửa: người (`/model`, tuỳ ý).",
    "SC-02": "Đọc payload.effort.level hoặc $CLAUDE_EFFORT; vượt main.effort_max → WARN. Ai sửa: người (`/effort`).",
    "SC-03": "Đọc payload.permission_mode; ngoài main.permission_modes → WARN. Ai sửa: người (Shift+Tab, bộ chọn).",
    "SC-04": "So payload.session_title với name_pattern (LOOP-HARNESS-028). Ai sửa: agent ở cloud, người ở CLI (`/rename`).",
    "SC-06": "So khoá xt.yaml với xt_yaml của hồ sơ. Ai sửa: agent (Edit; đổi merge_autonomy kèm D-NNN).",
}


def run_all(ctx: Ctx) -> list[Result]:
    """Chạy mọi kiểm theo thứ tự ID; kiểm này đọc lỗi không chặn kiểm khác."""
    return [check(ctx) for check in CHECKS.values()]


def render(results: Sequence[Result], budget: int = BUDGET) -> str:
    """Khối trạng thái ≤ `budget` ký tự: vượt thì bỏ dần dòng `OK` từ cuối, giữ mọi dòng khác (SPEC §2.1)."""
    head = "===== Session check ====="
    lines = [r.line() for r in results]
    keep = [True] * len(results)
    for i in reversed(range(len(results))):
        if len("\n".join([head, *(ln for ln, k in zip(lines, keep, strict=True) if k)])) <= budget:
            break
        keep[i] = results[i].level != OK
    return "\n".join([head, *(ln for ln, k in zip(lines, keep, strict=True) if k)])


def exit_code(results: Sequence[Result], strict: bool) -> int:
    """0 kể cả khi lệch; 1 khi `strict` và có `FAIL` (SPEC §2.1). Hồ sơ sai (exit 2) do bên gọi bắt `ProfileError`."""
    return 1 if strict and any(r.level == FAIL for r in results) else 0
