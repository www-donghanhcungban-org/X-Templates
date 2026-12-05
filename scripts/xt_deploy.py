"""Verify configured deployments against the remote default branch and retain read-back artifacts."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Callable, Protocol
from urllib.parse import urlsplit

import xt_ops_setup
import xt_release_ops

Doc = dict[str, Any]


class Core(xt_release_ops.Core, Protocol):
    DEPLOY_LEDGER: str
    DEPLOY_ENV_DROP: frozenset[str]
    DEPLOY_ENV_DROP_PREFIX: tuple[str, ...]
    DEPLOY_ENV_SYSTEM: tuple[str, ...]
    GO_GIT_KEEP_ENV: tuple[str, ...]
    DEPLOY_ENV_NAME: re.Pattern[str]
    _go_git: Callable[..., str]
    _validate_deploy_ledger: Callable[[Any], Doc]
    _deploy_subject_ok: Callable[[Any], bool]
    _autonomy: Callable[..., tuple[int, list[str]]]
    now_iso: Callable[[], str]


# Danh sách khai tường minh cho phép một số tuỳ chọn trình thông dịch đã bị lọc khỏi môi trường thừa kế.
_ENV_NEVER = frozenset({"BASH_ENV", "ENV", "SHELLOPTS", "BASHOPTS", "PS4"})
_ENV_NEVER_PREFIX = ("LD_", "DYLD_", "BASH_FUNC_", "XT_DEPLOY_")
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NULL_MARKERS = ("null", "Null", "NULL", "~")


def _check_env_names(core: Core, names: Sequence[str]) -> None:
    for name in names:
        forbidden_git = name.startswith("GIT_") and name not in core.GO_GIT_KEEP_ENV
        if (
            not _ENV_NAME.fullmatch(name)
            or name in _NULL_MARKERS
            or name in _ENV_NEVER
            or name.startswith(_ENV_NEVER_PREFIX)
            or forbidden_git
        ):
            raise core.DeployError(f"xt.yaml: deploy_env_pass có tên không hợp lệ hoặc không được phép qua: {name}")


def env_pass_names(core: Core, value: str) -> tuple[str, ...]:
    names = tuple(dict.fromkeys(name for name in re.split(r"[\s,]+", value) if name))
    _check_env_names(core, names)
    return names


def command_env(core: Core, environ: Mapping[str, str], names: Sequence[str] | None) -> dict[str, str]:
    """Môi trường dùng chung cho deploy, smoke, digest và rollback. Chỉ nêu tên khi thiếu biến."""
    if names is None:
        return {
            k: v
            for k, v in environ.items()
            if k not in core.DEPLOY_ENV_DROP and not k.startswith(core.DEPLOY_ENV_DROP_PREFIX)
        }
    _check_env_names(core, names)
    missing = [name for name in names if name not in environ]
    if missing:
        raise core.DeployError(f"deploy_env_pass khai {', '.join(missing)} nhưng môi trường chạy không có biến đó")
    return {k: environ[k] for k in (*core.DEPLOY_ENV_SYSTEM, *names) if k in environ}


def receipt_url(value: str) -> str | None:
    if not value:
        return None
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username is not None or url.query or url.fragment:
        raise ValueError("url môi trường phải là HTTP(S), không chứa thông tin đăng nhập, query hoặc fragment")
    return value


def artifact_root(state: Path, digest: str) -> Path:
    root = state / "artifacts" / digest
    if root.resolve() != root:
        raise ValueError("thư mục lưu artifact đi qua symlink")
    return root


def artifact_file(root: Path, name: str) -> Path:
    path = root / name
    if (
        not name
        or Path(name).is_absolute()
        or Path(name).as_posix() != name
        or ".." in Path(name).parts
        or path.resolve() != path
        or not path.is_relative_to(root)
        or ".git" in Path(name).parts
    ):
        raise ValueError("đường dẫn artifact phải là file tương đối trong dự án")
    return path


def verify_artifacts(root: Path, digest: str, arts: list[Doc]) -> None:
    manifest = hashlib.sha256()
    names = set()
    for item in sorted(arts, key=lambda a: a["path"]):
        name = item["path"]
        path = artifact_file(root, name)
        if name in names or not path.is_file():
            raise ValueError("thiếu hoặc trùng artifact đã lưu")
        names.add(name)
        with path.open("rb") as stream:
            observed = hashlib.file_digest(stream, "sha256").hexdigest()
        if observed != item["sha256"]:
            raise ValueError("artifact đã lưu sai SHA-256")
        manifest.update(f"{name}\0{observed}\n".encode())
    if not names or manifest.hexdigest() != digest:
        raise ValueError("bộ artifact đã lưu không khớp digest receipt")


def retain_artifacts(base: Path, state: Path, digest: str, arts: list[Doc]) -> None:
    final = artifact_root(state, digest)
    if not final.exists():
        final.parent.mkdir(mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=final.parent) as temp:
            dest = Path(temp) / "candidate"
            for item in arts:
                source = artifact_file(base, item["path"])
                target = artifact_file(dest, item["path"])
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                if not source.is_file():
                    raise ValueError("artifact nguồn không phải file")
                shutil.copyfile(source, target)
            verify_artifacts(dest, digest, arts)
            dest.rename(final)
    verify_artifacts(final, digest, arts)


def clean_adapter_checkout(core: Core, base: Path, destination: Path, head: str) -> Path:
    """Run promoted commands from the reviewed Git tree. Ignored files in the build checkout are not executable inputs."""
    tree = (
        destination.resolve() / "source"
    )  # TMPDIR có thể là symlink (macOS /var → /private/var): kiểm đường dẫn cần bản đã resolve
    core._go_git(
        destination,
        "không tạo được checkout của adapter",
        "clone",
        "-q",
        "--no-local",
        "--no-checkout",
        "--template=",
        "--",
        str(base),
        str(tree),
    )
    core._go_git(
        tree, "không đọc được commit adapter", "-c", "core.hooksPath=/dev/null", "checkout", "-q", "--detach", head
    )
    return tree


def materialize_artifacts(saved: Path, checkout: Path, paths: tuple[str, ...]) -> None:
    for name in paths:
        dest = artifact_file(checkout, name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(artifact_file(saved, name), dest)


def production_authority(core: Core, base: Path, env: str, head: str, ledger: Doc) -> xt_ops_setup.Origin:
    clean, actual, readable = core._release_tree(base)
    if not readable or clean["result"] != "PASS" or actual != head:
        raise ValueError("production cần checkout sạch, đúng HEAD")
    return remote_authority(core, base, env, head, ledger["envs"], (base / "xt.yaml").read_text(encoding="utf-8"))


def remote_authority(core: Core, base: Path, env: str, head: str, envs: Doc, config_text: str) -> xt_ops_setup.Origin:
    origin = xt_ops_setup.Origin(core, base)
    target = xt_ops_setup.target(origin, env)
    if not target["remote_grant"]:
        raise ValueError(f"thiếu grant deploy env={env} trên nhánh mặc định của origin")
    if not target["target_adapter"] or origin.file("xt.yaml") != config_text:
        raise ValueError("cấu hình adapter không khớp nhánh mặc định hiện hành")
    relation = origin.get(f"compare/{head}...{origin.sha}")
    if not isinstance(relation, dict) or relation.get("status") not in {"ahead", "identical"}:
        raise ValueError("HEAD chưa nằm trong nhánh chính của remote")
    upstream = origin.file(core.DEPLOY_LEDGER)
    if upstream is None or core._validate_deploy_ledger(json.loads(upstream))["envs"] != envs:
        raise ValueError("sổ triển khai chưa khớp nhánh chính của remote")
    return origin


def approve_candidate(core: Core, base: Path, env: str, subject: Doc, ledger: Doc) -> None:
    dev = ledger["envs"].get("dev", {}).get("current")
    if not dev or dev["result"] != "deployed" or not xt_release_ops.matches(subject, dev["subject"]):
        raise ValueError("dev.current chưa xác nhận đúng content và digest của ứng viên")
    report = core.release_check(base, core.RELEASE_SIGN_BLUEPRINT, core.RELEASE_SIGN_STATUS)
    if (
        report["verdict"] != "GO"
        or report["promotion"]["state"] != "approved"
        or any(report["subject"].get(k) != v for k, v in subject.items())
    ):
        raise ValueError("promotion chưa approved cho đúng HEAD, content và digest")
    origin = production_authority(core, base, env, subject["head"], ledger)
    if not xt_release_ops.protected_signoff(core, base, origin, subject):
        raise ValueError("chữ ký GO cho ứng viên không còn hiệu lực trên nhánh mặc định")


def print_status(core: Core, ledger: Doc) -> None:
    """Đầu ra chữ của `deploy status` (chuyển từ xt.py, D-740)."""
    if not ledger["envs"]:
        print("Chưa có biên nhận triển khai.")
    for env, state in sorted(ledger["envs"].items()):
        if state["unknown"]:
            print(f"{env}: chưa rõ bản đang phục vụ")
        elif state["current"] is None:
            print(f"{env}: chưa có biên nhận")
        else:
            current = state["current"]
            print(f"{env}: {current['result']} {current['subject']['digest']}")


def metrics(core: Core, ledger: Doc) -> dict[str, Doc]:
    """Tính số liệu từ các biên nhận còn giữ trong sổ, theo cùng bộ lọc với đầu ra trạng thái; sự kiện canary không phải
    một lần chạy deploy nên không tính ở đây."""
    grouped: dict[str, list[Doc]] = {name: [] for name in ledger["envs"]}
    for receipt in ledger["events"]:
        if receipt.get("kind") != CANARY_KIND:
            grouped.setdefault(receipt["env"], []).append(receipt)
    return {
        name: {
            "runs": len(events),
            "rollback_rate": sum(event["result"] == "rolled_back" for event in events) / len(events) if events else 0.0,
            "durations_seconds": [
                (
                    datetime.datetime.fromisoformat(event["finished"])
                    - datetime.datetime.fromisoformat(event["started"])
                ).total_seconds()
                for event in events
            ],
        }
        for name, events in grouped.items()
    }


def dev_receipt(core: Core, candidate: Doc, artifacts: list[Doc], prior: str) -> Doc:
    """Biên nhận khởi đầu của một lần chạy; `env`/`url` của môi trường cấu hình riêng ghi đè sau (chuyển từ xt.py)."""
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    on_ci = os.environ.get("GITHUB_ACTIONS") == "true" and run_id.isdecimal()
    return {
        "env": "dev",
        "subject": candidate,
        "artifacts": artifacts,
        "started": core.now_iso(),
        "previous_digest": prior or None,
        "url": "http://127.0.0.1:4317",
        "deploy": None,
        "rollback": None,
        "smoke": None,
        "served_digest": None,
        "runner": {
            "kind": "ci" if on_ci else "local",
            "run_id": run_id if on_ci else None,
            "run_url": f"https://github.com/{repo}/actions/runs/{run_id}"
            if on_ci and re.fullmatch(r"[\w.-]+/[\w.-]+", repo)
            else None,
        },
        "session": None,
    }


# Canary (SPEC-l4-canary, ADR-0136): xt.py chỉ giữ móc (sổ nhận `envs.<E>.canary` và sự kiện `kind: canary`, rẽ nhánh
# ở `_dev_execute`, khoá trong HARD_GATED_KEYS); hình dạng, trình tự và cổng SLO nằm ở đây (D-740).
CANARY_KIND = "canary"
CANARY_STATES = ("canary", "promoted", "rolled_back", "halted", "halt_failed")
CANARY_REASONS = ("slo_p95", "slo_error", "unknown_metrics", "shift_failed", "smoke_failed", "expired", None)
CANARY_FIELDS = frozenset(
    {"state", "subject", "percent", "window_minutes", "started", "decided", "reason", "by", "thresholds"}
)
CANARY_THRESHOLDS = frozenset({"p95_ms", "error_pct", "min_requests"})


def _whole(value: Any, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _positive(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _thresholds_problem(value: Any) -> str:
    if not isinstance(value, dict) or value.keys() != CANARY_THRESHOLDS:
        return "`thresholds` cần `p95_ms`, `error_pct` và `min_requests`"
    error = value["error_pct"]
    if not _positive(value["p95_ms"]) or not _positive(error) or error > 100:
        return "`thresholds` cần `p95_ms` > 0 và `error_pct` trong (0, 100]"
    return "" if _whole(value["min_requests"], 1, sys.maxsize) else "`thresholds.min_requests` cần số nguyên ≥ 1"


def canary_problem(core: Core, canary: Any) -> str:
    """`envs.<E>.canary` (SPEC-l4-canary §2.6): null hoặc object đúng hình; "" = hợp lệ."""
    if canary is None:
        return ""
    if not isinstance(canary, dict) or canary.keys() != CANARY_FIELDS:
        return "canary cần đúng các trường của SPEC-l4-canary §2.6"
    if canary["state"] not in CANARY_STATES or not core._deploy_subject_ok(canary["subject"]):
        return "canary có `state` hoặc `subject` sai"
    if not _whole(canary["percent"], 1, 50) or not _whole(canary["window_minutes"], 1, 1440):
        return "canary cần `percent` 1–50 và `window_minutes` 1–1440"
    decided = canary["decided"]
    if core._deploy_utc(canary["started"]) is None or (decided is not None and core._deploy_utc(decided) is None):
        return "canary cần `started`/`decided` dạng UTC ISO 8601"
    if canary["reason"] not in CANARY_REASONS or canary["by"] not in ("human", "agent", None):
        return "canary có `reason` hoặc `by` sai"
    return _thresholds_problem(canary["thresholds"])


def canary_event_problem(core: Core, event: Doc) -> str:
    """Sự kiện `kind: canary` trong `events`: một lần chuyển trạng thái, cùng hình `envs.<E>.canary` kèm `env`."""
    env = event.get("env")
    if not isinstance(env, str) or not core.DEPLOY_ENV_NAME.fullmatch(env):
        return "sự kiện canary cần `env` hợp lệ"
    return canary_problem(core, {key: value for key, value in event.items() if key not in ("kind", "env")})


CANARY_KEYS = frozenset(
    {"canary_envs", "canary_percent", "canary_window_minutes"}
    | {"canary_slo_p95_ms", "canary_slo_error_pct", "canary_slo_min_requests"}
)
CANARY_ENV_KEY = re.compile(r"canary_(?:shift|metrics)_([a-z][a-z0-9]{0,15})")


def _canary_keys_problem(core: Core, config: Mapping[str, str], names: Sequence[str]) -> str:
    """Khoá `canary_*` sai (S-809, §6): tên môi trường trong `canary_envs` (tách như `deploy_envs`: khoảng trắng) phải
    khớp `DEPLOY_ENV_NAME`, nằm trong `deploy_envs`, khác `dev`; khoá `canary_*` không thuộc §2.1 bị từ chối, không lặng
    lẽ bỏ qua (khoá thêm sau phải được khung nhận ra trước khi có hiệu lực)."""
    deploy_envs = config.get("deploy_envs", "").split()
    bad = [n for n in names if not core.DEPLOY_ENV_NAME.fullmatch(n) or n == "dev" or n not in deploy_envs]
    if bad:
        return f"`canary_envs` có {', '.join(bad)} — mỗi tên cách nhau khoảng trắng, nằm trong `deploy_envs`, khác dev"
    unknown = sorted(
        k for k in config if k.startswith("canary_") and k not in CANARY_KEYS and not CANARY_ENV_KEY.fullmatch(k)
    )
    return f"khoá canary không nhận ra (SPEC-l4-canary §2.1): {', '.join(unknown)}" if unknown else ""


def canary_config(core: Core, env: str, config: Mapping[str, str], slot: Doc) -> dict[str, str] | None:
    """Khoá `canary_*` khi `env` thuộc `canary_envs` và `merge_autonomy` ≥ L4; None = đường deploy cũ (S-816).
    Gọi sau `_deploy_authorized_head`: mọi env khác `dev` đã qua `remote_authority` và `config` (đọc trước khoá) phải
    trùng xt.yaml ở nhánh chính vừa xác thực — khoá ở đây là khoá nhánh chính (§2.1, S-808). Đang có canary → từ chối
    (S-810). `canary_envs` có giá trị thì khoá phải đúng ở mọi mức và mọi env (§6: exit 2 trước khi đụng đích)."""
    if (slot.get("canary") or {}).get("state") == "canary":
        raise core.DeployError(f"{env} đang có canary chạy — quyết bằng `deploy canary` hoặc dừng bằng `deploy halt`")
    names = config.get("canary_envs", "").split()
    if not names:
        return None
    problem = _canary_keys_problem(core, config, names)
    if problem:
        raise core.DeployError(f"xt.yaml: {problem}")
    if env not in names or core._autonomy(dict(config))[0] < 4:
        return None
    return {key: value for key, value in config.items() if key.startswith("canary_")}


def canary_run(core: Core, driver: Any, ledger: Doc, slot: Doc, target: Doc | None, receipt: Doc, config: Doc) -> Any:
    """Điểm cắm trình tự canary của `deploy run` (§2.3), thay bước áp dụng; trả (receipt, ok) như `_dev_execute`.
    T-5255 làm thật. Tới khi đó từ chối trước khi đụng môi trường: dự án đã khai canary thì không lặng lẽ lên 100%."""
    raise core.DeployError(f"canary cho {driver.environment} chưa có ở bản khung này (T-5255) — không triển khai")


def cmd_canary(core: Core, args: argparse.Namespace) -> int:
    """`deploy canary --env E` (§2.4); T-5256 làm thật."""
    print(f"✗ deploy canary: chưa có ở bản khung này (T-5256), env={args.env}", file=sys.stderr)
    return 2


def cmd_halt(core: Core, args: argparse.Namespace) -> int:
    """`deploy halt --env E` (§2.5); T-5257 làm thật."""
    print(f"✗ deploy halt: chưa có ở bản khung này (T-5257), env={args.env}", file=sys.stderr)
    return 2
