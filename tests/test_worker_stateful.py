"""T-5414 (SPEC-deterministic-engineering §3, DE-I04; chủ: worker T-3853): mô phỏng worker hữu hạn, xác định.

Hai worker, hai lát (một task mỗi lát), ba cấu hình PLAN (phạm vi chồng lấn, rời nhau, phụ thuộc), đồng hồ giả (giờ
nguyên, không đọc đồng hồ thật, không sleep) và remote giả giữ ref `xt/<plan>/<lát>/r<N>`. Mỗi bước chạy transition
THẬT của `xt_worker` (`next_slice`, `claim`, `claims`, `status`, `slices`) và rào lượt thật
`xt_parallel.epoch_problem` lúc hoàn tất, rồi so với oracle độc lập ở test này (đầu vào
oracle là dữ kiện khai trong fixture — chồng lấn, phụ thuộc — không qua phép so phạm vi của mã thật). Transition chưa có
ở worker thật (giao lại, khôi phục sau crash) do mô phỏng giữ theo đáp án của DE-I04; khoảng
trống ghi ở `gaps` của fixture, chủ là T-3853. Lịch sự kiện: liệt kê hết tới độ sâu cố định + lịch ngẫu nhiên có seed;
kịch bản viết tay kèm trace mong đợi ở `tests/fixtures/simulation/worker_schedules.json` để replay.
Sinh lại phần đếm của fixture: `python3 tests/test_worker_stateful.py --write-fixture`."""

from __future__ import annotations

import copy
import datetime as dt
import json
import random
import re
import sys
import tempfile
import types
import unittest
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, Final
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_parallel as par
import xt_worker as w

FIXTURE: Final = ROOT / "tests" / "fixtures" / "simulation" / "worker_schedules.json"
PLAN_STEM: Final = "PLAN"
MAIN_SHA: Final = "0" * 40
T0: Final = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
WORKERS: Final = ("W1", "W2")
SLICES: Final = ("T-0001", "T-0002")
KINDS: Final = ("pick", "claim", "push", "finish", "crash", "restart", "takeover")
ALPHABET: Final = (*(f"{k}:{x}" for k in KINDS for x in WORKERS), "tick")
SKIP: Final = "skip"
WALK_TRIES: Final = 32
State = dict[str, Any]
Finish = Callable[[State, str, int], bool]

REAL_NEXT: Final = w.next_slice
REAL_CLAIM: Final = w.claim
REAL_STATUS: Final = w.status


def load() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data


# ------------------------------------------------------------------------------------------ PLAN thật cho `slices`


def plan_text(spec: dict[str, Any], done: Iterable[str]) -> str:
    lines = ["# PLAN", ""]
    for i, first in enumerate(SLICES, 1):
        after = spec["after"].get(first, [])
        meta = [f"sau: {', '.join(after)}"] if after else []
        meta.append(f"files: {spec['files'][first]}")
        mark = "x" if first in done else " "
        lines += [f"### Lát {i}", f"- [{mark}] `{first}` Việc {i} ({'; '.join(meta)}) — Gate: `true`", ""]
    return "\n".join(lines)


class RealPlans:
    """`xt_worker.slices` đọc PLAN thật (tệp tạm) theo từng tập lát đã xong; kết quả giữ lại vì PLAN chỉ có 4 dạng."""

    def __init__(self, folder: Path, plans: dict[str, Any]) -> None:
        self.folder, self.plans = folder, plans
        self.cache: dict[tuple[str, frozenset[str]], list[dict[str, Any]]] = {}

    def slices(self, name: str, done: Iterable[str]) -> list[dict[str, Any]]:
        key = (name, frozenset(done))
        if key not in self.cache:
            path = self.folder / name / ("-".join(sorted(key[1])) or "open") / f"{PLAN_STEM}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(plan_text(self.plans[name], key[1]), encoding="utf-8")
            self.cache[key] = w.slices(xt, path)
        return copy.deepcopy(self.cache[key])


# --------------------------------------------------------------------------------------- remote và đồng hồ giả


def ref_of(first: str, epoch: int) -> str:
    """Tên ref theo SPEC §2.3 viết lại ở oracle (không gọi `w.ref_name`)."""
    return f"refs/heads/xt/{PLAN_STEM}/{first}/r{epoch}"


def at(hour: int) -> dt.datetime:
    return T0 + dt.timedelta(hours=hour)


class SimRemote:
    """Remote giả trên state mô phỏng: `refs` {tên: sha}, `commits` {sha: [giờ commit, số commit từ nhánh chính, giờ nhận
    của commit nhận việc mới nhất trên nhánh hoặc None]}.
    Tạo ref là phép nguyên tử: tên đã có → `exists` (như 422 của REST)."""

    def __init__(self, st: State) -> None:
        self.st = st

    def refs(self, plan: str) -> list[dict[str, Any]]:
        return [{"ref": n, "object": {"sha": s}} for n, s in sorted(self.st["refs"].items())]

    def commit(self, parent_sha: str, claim: str | None) -> str:
        """Commit mới trên `parent_sha` ở giờ hiện tại; không mang giờ nhận thì giữ giờ nhận của cha."""
        parent = self.st["commits"].get(parent_sha, [0, 0, None])
        self.st["shas"] += 1
        sha = f"{self.st['shas']:040x}"
        self.st["commits"][sha] = [self.st["clock"], parent[1] + 1, claim or parent[2]]
        return sha

    def create_claim(self, base_sha: str, message: str) -> str | None:
        return self.commit(base_sha, message)

    def create_ref(self, name: str, sha: str) -> str:
        if name in self.st["refs"]:
            return w.EXISTS
        self.st["refs"][name] = sha
        return w.CREATED

    def ahead(self, base_sha: str, sha: str) -> tuple[int, str | None, str | None]:
        info = self.st["commits"].get(sha)
        return (0, None, None) if info is None else (info[1], at(info[0]).isoformat(), info[2])


# ------------------------------------------------------------------------------------------------- oracle


def spec_finish(st: State, first: str, epoch: int) -> bool:
    """DE-I04: chỉ thế hệ mới nhất của lát còn mở được ghi kết quả; worker cũ hoàn tất sau khi giao lại → từ chối."""
    return first not in st["done"] and epoch == st["gen"][first]


def oracle_pick(plan: dict[str, Any], st: State) -> str:
    """Lát kế theo SPEC §2.3 trên dữ kiện khai của fixture (chồng lấn, phụ thuộc), không đọc PLAN."""
    held, done = set(st["gen"]), set(st["done"])
    working = held - done
    why = ""
    for first in SLICES:
        if first in done or first in held:
            continue
        waits = set(plan["after"].get(first, [])) - done
        blocked = "waiting_dependencies" if waits else ("files_overlap" if working and plan["overlap"] else "")
        if not blocked:
            return first
        why = why or blocked
    return f"none:{why or 'no_open_slice'}"


def oracle_status(st: State, stale_hours: int) -> list[tuple[str, int, float | None, bool]]:
    """(lát, lượt, tuổi giờ, quá hạn) của lát còn mở có chủ; tuổi = giờ từ lần nhận hay
    lần đẩy gần nhất của CHÍNH lượt mới nhất (`seen`, mô phỏng tự ghi — không đọc commit mà mã thật tạo)."""
    rows = []
    for first in sorted(set(st["gen"]) - set(st["done"])):
        epoch = st["gen"][first]
        age = float(st["clock"] - st["seen"][ref_of(first, epoch)])
        rows.append((first, epoch, age, age > stale_hours))
    return rows


def recover(journal: list[list[Any]]) -> list[Any] | None:
    """Khôi phục lát đang giữ sau crash bằng cách phát lại nhật ký của worker."""
    hold = None
    for entry in journal:
        hold = [entry[1], entry[2]] if entry[0] == "claim" else None
    return hold


def initial(plan: str) -> State:
    worker = {"alive": True, "pending": None, "hold": None, "journal": [], "before_crash": None}
    return {
        "plan": plan,
        "clock": 0,
        "shas": 0,
        "seen": {},
        "refs": {},
        "commits": {},
        "gen": {},
        "done": [],
        "accepted": {},
        "workers": {x: copy.deepcopy(worker) for x in WORKERS},
    }


# --------------------------------------------------------------------------------------------- mô phỏng


class Sim:
    """Một lịch sự kiện. Bước chạy transition thật, so với oracle (`divergences`), rồi kiểm bất biến DE-I04 trên state
    (`violations`). State chỉ gồm kiểu JSON: chụp/khôi phục được giữa chừng (crash của bộ mô phỏng)."""

    def __init__(
        self, cfg: dict[str, Any], real: RealPlans, plan: str, finish: Finish = spec_finish, st: State | None = None
    ) -> None:
        self.cfg, self.real, self.finish = cfg, real, finish
        self.spec = cfg["plans"][plan]
        self.st = st if st is not None else initial(plan)
        self.trace: list[str] = []
        self.divergences: list[dict[str, Any]] = []
        self.violations: list[str] = []

    def clone(self) -> Sim:
        return Sim(self.cfg, self.real, self.st["plan"], self.finish, copy.deepcopy(self.st))

    def run(self, events: Iterable[str]) -> Sim:
        for event in events:
            self.step(event)
        return self

    def step(self, event: str) -> str:
        kind, _, who = event.partition(":")
        out: str = getattr(self, f"_{kind}")(who)
        self.trace.append(f"{event}={out}")
        self._compare_world(event)
        self._check(event)
        return out

    def _compare(self, event: str, what: str, real: object, oracle: object) -> None:
        if real != oracle:
            self.divergences.append({"event": event, "what": what, "real": real, "oracle": oracle})

    def _remote(self) -> SimRemote:
        return SimRemote(self.st)

    def _status(self) -> list[tuple[str, int, float | None, bool]]:
        remote = self._remote()
        open_slices = set(SLICES) - set(self.st["done"])
        now = at(self.st["clock"])
        rows = w.status(remote, w.claims(remote.refs(PLAN_STEM)), MAIN_SHA, self.cfg["stale_hours"], now, open_slices)
        return [(r["slice"], r["epoch"], r["age_hours"], r["stale"]) for r in rows]

    def _compare_world(self, event: str) -> None:
        held = {k: v["epoch"] for k, v in w.claims(self._remote().refs(PLAN_STEM)).items()}
        self._compare(event, "claims", held, self.st["gen"])
        self._compare(event, "status", self._status(), oracle_status(self.st, self.cfg["stale_hours"]))

    def _idle(self, who: str) -> dict[str, Any] | None:
        wk: dict[str, Any] = self.st["workers"][who]
        return wk if wk["alive"] and not wk["hold"] and not wk["pending"] else None

    def _pick(self, who: str) -> str:
        wk = self._idle(who)
        if wk is None:
            return SKIP
        plan = self.real.slices(self.st["plan"], self.st["done"])
        chosen, why = w.next_slice(xt, plan, w.claims(self._remote().refs(PLAN_STEM)))
        real = chosen["first"] if chosen else f"none:{why}"
        self._compare(f"pick:{who}", "next", real, oracle_pick(self.spec, self.st))
        wk["pending"] = chosen["first"] if chosen else None
        return str(real)

    def _take(self, wk: dict[str, Any], first: str, epoch: int) -> None:
        wk["hold"] = [first, epoch]
        wk["journal"].append(["claim", first, epoch])
        self.st["gen"][first] = epoch
        self.st["seen"][ref_of(first, epoch)] = self.st["clock"]

    def _claim(self, who: str) -> str:
        wk = self.st["workers"][who]
        first = wk["pending"] if wk["alive"] else None
        if first is None:
            return SKIP
        wk["pending"] = None
        oracle = w.EXISTS if first in self.st["gen"] else w.CREATED
        real = w.claim(self._remote(), PLAN_STEM, first, MAIN_SHA, now=at(self.st["clock"]))
        self._compare(f"claim:{who}", "claim", real, oracle)
        if oracle == w.CREATED:
            self._take(wk, first, 1)
        return str(real)

    def _fence(self, first: str, epoch: int) -> bool:
        """Rào lượt thật của `loop record`/`note_pr` (AUD-HAR-1006) cho worker giữ `first` ở lượt `epoch`; bảng cục bộ
        chỉ có mục của chính nó (lượt mới ở máy khác) nên quyết định dựa vào ref."""
        worker = types.SimpleNamespace(parse_ref=w.parse_ref, claims=w.claims, GhRemote=lambda _core: self._remote())
        core: Any = types.SimpleNamespace(addon=lambda _name: worker, PrInputError=xt.PrInputError)
        entry = {"assigned": [first], "base": MAIN_SHA, "epoch": epoch}
        branch = ref_of(first, epoch).removeprefix("refs/heads/")
        return par.epoch_problem(core, {"g": entry}, entry, branch) == ""

    def _push(self, who: str) -> str:
        wk = self.st["workers"][who]
        if not (wk["alive"] and wk["hold"]):
            return SKIP
        name = ref_of(*wk["hold"])
        self.st["refs"][name] = self._remote().commit(self.st["refs"].get(name, MAIN_SHA), None)
        self.st["seen"][name] = self.st["clock"]
        return f"{wk['hold'][0]}/r{wk['hold'][1]}"

    def _finish(self, who: str) -> str:
        wk = self.st["workers"][who]
        if not (wk["alive"] and wk["hold"]):
            return SKIP
        first, epoch = wk["hold"]
        wk["hold"] = None
        wk["journal"].append(["release"])
        self._compare(f"finish:{who}", "epoch", self._fence(first, epoch), epoch == self.st["gen"][first])
        if not self.finish(self.st, first, epoch):
            return "refused_stale"
        self.st["done"].append(first)
        self.st["accepted"][first] = epoch
        return "accepted"

    def _crash(self, who: str) -> str:
        wk = self.st["workers"][who]
        if not wk["alive"]:
            return SKIP
        wk.update(alive=False, before_crash=wk["hold"], hold=None, pending=None)
        return "down"

    def _restart(self, who: str) -> str:
        wk = self.st["workers"][who]
        if wk["alive"]:
            return SKIP
        wk.update(alive=True, hold=recover(wk["journal"]))
        if wk["hold"] != wk["before_crash"]:
            self.violations.append(f"replay_mismatch:{who}")
        return "idle" if wk["hold"] is None else f"{wk['hold'][0]}/r{wk['hold'][1]}"

    def _tick(self, _who: str) -> str:
        self.st["clock"] += self.cfg["tick_hours"]
        return str(self.st["clock"])

    def _takeover(self, who: str) -> str:
        """Giao lại lát quá hạn cho worker rảnh (SPEC §2.3 — lệnh `reassign` chưa có ở worker thật, T-3853): tạo ref
        lượt kế từ đầu nhánh lượt cũ bằng `claim` thật với `epoch`."""
        wk = self._idle(who)
        if wk is None:
            return SKIP
        stale = next((r for r in oracle_status(self.st, self.cfg["stale_hours"]) if r[3]), None)
        if stale is None:
            return "none"
        first, epoch = stale[0], stale[1] + 1
        base = self.st["refs"].get(ref_of(first, stale[1]), MAIN_SHA)
        real = w.claim(self._remote(), PLAN_STEM, first, base, epoch, at(self.st["clock"]))
        self._compare(f"takeover:{who}", "claim", real, w.CREATED)
        self._take(wk, first, epoch)
        return f"{first}/r{epoch}"

    def holders(self) -> list[list[Any]]:
        """Lát mỗi worker đang giữ (worker đã crash: theo nhật ký)."""
        out = []
        for wk in self.st["workers"].values():
            hold = wk["hold"] if wk["alive"] else recover(wk["journal"])
            out += [hold] if hold else []
        return out

    def _check(self, event: str) -> None:
        """Bất biến DE-I04 sau mỗi bước: một thế hệ một chủ; hai lát còn mở có chủ ở thế hệ hiện tại không chồng phạm
        vi; lát đã xong do thế hệ mới nhất ghi."""
        holds = self.holders()
        if any(holds.count(h) > 1 for h in holds):
            self.violations.append(f"double_holder@{event}")
        live = {h[0] for h in holds if h[0] not in self.st["done"] and h[1] == self.st["gen"].get(h[0])}
        if len(live) > 1 and self.spec["overlap"]:
            self.violations.append(f"overlap_claims@{event}")
        if any(e != self.st["gen"][f] for f, e in self.st["accepted"].items()):
            self.violations.append(f"stale_finish_accepted@{event}")


# ------------------------------------------------------------------------------------------------- khám phá


def label(entry: str) -> str:
    """Nhãn đếm của một bước: `pick:W1=T-0001` → `pick=slice`, `takeover:W2=T-0001/r2` → `takeover=r2`."""
    event, _, out = entry.partition("=")
    kind = event.split(":")[0]
    if kind == "tick":
        return "tick"
    if re.fullmatch(r"T-\d+", out):
        out = "slice"
    return f"{kind}={re.sub(r'^T-\d+/', '', out)}"


class Tally:
    def __init__(self) -> None:
        self.labels: Counter[str] = Counter()
        self.divergences: list[dict[str, Any]] = []
        self.violations: Counter[str] = Counter()
        self.steps = 0

    def add(self, sim: Sim) -> None:
        self.steps += 1
        self.labels[label(sim.trace[-1])] += 1
        self.divergences += sim.divergences
        self.violations.update(v.split("@")[0] for v in sim.violations)

    def doc(self) -> dict[str, Any]:
        return {
            "steps": self.steps,
            "labels": dict(sorted(self.labels.items())),
            "violations": dict(sorted(self.violations.items())),
        }


def explore(root: Sim, depth: int, tally: Tally) -> None:
    """Liệt kê mọi lịch độ dài ≤ `depth`; bước `skip` không đổi state nên không mở nhánh dưới (trùng cây cha)."""
    for event in ALPHABET:
        nxt = root.clone()
        out = nxt.step(event)
        tally.add(nxt)
        if depth > 1 and out != SKIP:
            explore(nxt, depth - 1, tally)


def walk_step(sim: Sim, rng: random.Random, weights: list[int]) -> Sim:
    """Một bước đi ngẫu nhiên có seed trên sự kiện đang bật: rút theo trọng số của fixture, nhận lần rút đầu tiên khác
    `skip`; quá `WALK_TRIES` lần thì `tick` (luôn bật). Trả bản sao đã bước, `trace`/`divergences`/`violations` chỉ của
    bước này."""
    for event in [*rng.choices(ALPHABET, weights, k=WALK_TRIES), "tick"]:
        trial = sim.clone()
        if trial.step(event) != SKIP:
            return trial
    raise AssertionError("tick luôn bật")  # không tới được


def run_random(cfg: dict[str, Any], real: RealPlans, finish: Finish = spec_finish) -> Tally:
    rng = random.Random(cfg["seed"])
    plans = sorted(cfg["plans"])
    weights = [cfg["random"]["weights"][e.split(":")[0]] for e in ALPHABET]
    tally = Tally()
    for _ in range(cfg["random"]["schedules"]):
        sim = Sim(cfg, real, rng.choice(plans), finish)
        for _ in range(cfg["random"]["length"]):
            sim = walk_step(sim, rng, weights)
            tally.add(sim)
    return tally


def run_exhaustive(cfg: dict[str, Any], real: RealPlans) -> dict[str, Any]:
    out = {}
    for plan in sorted(cfg["plans"]):
        tally = Tally()
        explore(Sim(cfg, real, plan), cfg["exhaustive_depth"], tally)
        out[plan] = (tally.doc(), tally.divergences)
    return out


def counts(cfg: dict[str, Any], real: RealPlans) -> dict[str, Any]:
    exhaustive = {plan: doc for plan, (doc, _) in run_exhaustive(cfg, real).items()}
    return {"exhaustive": exhaustive, "random": run_random(cfg, real).doc()}


def write_fixture() -> None:
    doc = load()
    with tempfile.TemporaryDirectory() as tmp:
        doc["counts"] = counts(doc, RealPlans(Path(tmp), doc["plans"]))
    FIXTURE.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------------------------------------------------- mutant


def _next_ignoring_scope(core: Any, plan: list[dict[str, Any]], held: dict[str, Any], mp: int | None = None) -> Any:
    return REAL_NEXT(xt, [{**s, "files": [], "unscoped": False} for s in plan], held, mp)


def _next_ignoring_deps(core: Any, plan: list[dict[str, Any]], held: dict[str, Any], mp: int | None = None) -> Any:
    return REAL_NEXT(core, [{**s, "after": []} for s in plan], held, mp)


def _claims_lowest(refs: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in refs:
        parsed = w.parse_ref(item.get("ref"))
        if parsed and (parsed[1] not in out or parsed[2] < out[parsed[1]]["epoch"]):
            out[parsed[1]] = {"epoch": parsed[2], "ref": item["ref"], "sha": item["object"]["sha"]}
    return out


def _claim_first_epoch(remote: Any, plan: str, first: str, sha: str, epoch: int = 1, now: Any = None) -> str:
    return REAL_CLAIM(remote, plan, first, sha, 1, now)


def _claim_bare_ref(remote: Any, plan: str, first: str, sha: str, epoch: int = 1, now: Any = None) -> str:
    """Hành vi trước AUD-HAR-1008/1009: ref trỏ thẳng đầu nhánh chính hoặc đầu lượt cũ."""
    return str(remote.create_ref(ref_of(first, epoch), sha))


def _status_lax(remote: Any, held: Any, main: str, stale: float, now: dt.datetime, open_: set[str]) -> Any:
    return REAL_STATUS(remote, held, main, stale * 2, now, open_)


def _status_all_open(remote: Any, held: Any, main: str, stale: float, now: dt.datetime, open_: set[str]) -> Any:
    return REAL_STATUS(remote, held, main, stale, now, set(SLICES))


MUTANTS: Final = {
    "next_ignores_files_overlap": ("next_slice", _next_ignoring_scope),
    "next_ignores_dependencies": ("next_slice", _next_ignoring_deps),
    "claims_keeps_lowest_epoch": ("claims", _claims_lowest),
    "claim_ignores_epoch": ("claim", _claim_first_epoch),
    "claim_without_claim_commit": ("claim", _claim_bare_ref),
    "status_stale_threshold_doubled": ("status", _status_lax),
    "status_reports_finished_slices": ("status", _status_all_open),
}


def naive_finish(st: State, first: str, epoch: int) -> bool:
    """Hoàn tất không xét thế hệ — điều DE-I04 cấm; dùng để chứng minh bất biến bắt được."""
    return first not in st["done"]


# --------------------------------------------------------------------------------------------------- test


class SimTestBase(unittest.TestCase):
    cfg: dict[str, Any]
    real: RealPlans

    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = load()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.real = RealPlans(Path(tmp.name), cls.cfg["plans"])

    def scenario(self, sc: dict[str, Any], finish: Finish = spec_finish) -> Sim:
        return Sim(self.cfg, self.real, sc["plan"], finish).run(sc["events"])


class ScenarioReplayTest(SimTestBase):
    def test_fixture_shape(self) -> None:
        self.assertEqual(sorted(self.cfg["plans"]), ["dependency", "disjoint", "overlap"])
        self.assertTrue(self.cfg["plans"]["overlap"]["overlap"])
        self.assertGreaterEqual(len(self.cfg["scenarios"]), 6)
        for sc in self.cfg["scenarios"]:
            with self.subTest(scenario=sc["name"]):
                self.assertEqual(len(sc["events"]), len(sc["trace"]))
                self.assertLessEqual(set(sc["events"]), set(ALPHABET))

    def test_scenarios_replay_exact_trace_without_divergence(self) -> None:
        for sc in self.cfg["scenarios"]:
            with self.subTest(scenario=sc["name"]):
                sim = self.scenario(sc)
                self.assertEqual([t.partition("=")[2] for t in sim.trace], sc["trace"])
                self.assertEqual(sim.divergences, [])
                self.assertEqual(sim.violations, [])

    def test_replay_is_deterministic_and_uses_no_clock_or_random(self) -> None:
        boom = AssertionError("mô phỏng không được đọc đồng hồ thật hay sinh ngẫu nhiên")
        first = [self.scenario(sc).trace for sc in self.cfg["scenarios"]]
        with (
            mock.patch.object(random, "Random", side_effect=boom),
            mock.patch.object(w.dt, "datetime", wraps=dt.datetime) as clock,
        ):
            again = [self.scenario(sc).trace for sc in self.cfg["scenarios"]]
            clock.now.assert_not_called()
        self.assertEqual(first, again)

    def test_simulator_crash_resumes_from_snapshot(self) -> None:
        """Bộ mô phỏng dừng ở mọi điểm cắt: state chụp thành JSON, dựng lại, phát phần lịch còn lại → cùng trace."""
        for sc in self.cfg["scenarios"]:
            full = self.scenario(sc).trace
            for cut in range(len(sc["events"]) + 1):
                with self.subTest(scenario=sc["name"], cut=cut):
                    head = Sim(self.cfg, self.real, sc["plan"]).run(sc["events"][:cut])
                    snap = json.loads(json.dumps(head.st))
                    tail = Sim(self.cfg, self.real, sc["plan"], st=snap).run(sc["events"][cut:])
                    self.assertEqual(head.trace + tail.trace, full)
                    self.assertEqual(tail.divergences + tail.violations, [])

    def test_worker_crash_recovers_hold_by_journal_replay(self) -> None:
        sc = next(s for s in self.cfg["scenarios"] if s["name"] == "crash_takeover_stale_finish")
        sim = self.scenario(sc)
        self.assertEqual(sim.st["workers"]["W1"]["before_crash"], ["T-0001", 1])
        self.assertEqual(sim.st["accepted"], {"T-0001": 2})
        self.assertEqual(sorted(sim.st["refs"]), [ref_of("T-0001", 1), ref_of("T-0001", 2), ref_of("T-0002", 1)])

    def test_stale_finish_without_generation_check_breaks_invariant(self) -> None:
        sc = next(s for s in self.cfg["scenarios"] if s["name"] == "crash_takeover_stale_finish")
        sim = self.scenario(sc, naive_finish)
        self.assertIn("finish:W1=accepted", sim.trace)
        self.assertIn("stale_finish_accepted@finish:W1", sim.violations)

    def test_replay_mismatch_is_reported(self) -> None:
        sim = Sim(self.cfg, self.real, "overlap").run(["pick:W1", "claim:W1", "crash:W1"])
        sim.st["workers"]["W1"]["journal"].append(["release"])
        sim.step("restart:W1")
        self.assertEqual(sim.violations, ["replay_mismatch:W1"])


class ExplorationTest(SimTestBase):
    def test_exhaustive_schedules_match_oracle_and_hold_invariants(self) -> None:
        recorded = self.cfg["counts"]["exhaustive"]
        for plan, (doc, divergences) in run_exhaustive(self.cfg, self.real).items():
            with self.subTest(plan=plan):
                self.assertEqual(divergences[:3], [])
                self.assertEqual(doc["violations"], {})
                self.assertEqual(doc, recorded[plan])

    def test_seeded_random_schedules_match_oracle_and_reach_every_transition(self) -> None:
        tally = run_random(self.cfg, self.real)
        self.assertEqual(tally.divergences[:3], [])
        self.assertEqual(tally.doc(), self.cfg["counts"]["random"])
        need = {"claim=exists", "finish=refused_stale", "takeover=r2", "pick=none:files_overlap", "restart=r1"}
        reached = set(tally.labels) | set(self.cfg["counts"]["exhaustive"]["overlap"]["labels"])
        self.assertLessEqual(need, reached)

    def test_stale_finish_is_reachable_and_caught_under_naive_finish(self) -> None:
        tally = run_random(self.cfg, self.real, naive_finish)
        self.assertGreater(tally.violations["stale_finish_accepted"], 0)


class MutantTest(SimTestBase):
    """Đổi sai một transition của worker thật (tạm trong test) → mô phỏng phải lệch oracle hoặc vỡ bất biến."""

    def caught(self) -> tuple[int, int]:
        bad = sum(len(s.divergences) + len(s.violations) for s in map(self.scenario, self.cfg["scenarios"]))
        tally = run_random(self.cfg, self.real)
        return bad, len(tally.divergences) + sum(tally.violations.values())

    def test_every_mutant_is_caught(self) -> None:
        self.assertEqual(self.caught(), (0, 0))
        for name, (attr, impl) in MUTANTS.items():
            with self.subTest(mutant=name), mock.patch.object(w, attr, impl):
                scenarios, random_ = self.caught()
                self.assertGreater(scenarios, 0)
                self.assertGreater(random_, 0)

    def test_removed_epoch_fence_is_caught(self) -> None:
        """Bỏ rào lượt (hành vi trước AUD-HAR-1006) → mô phỏng lệch oracle ở bước hoàn tất của worker cũ."""
        with mock.patch.object(par, "epoch_problem", return_value=""):
            scenarios, random_ = self.caught()
        self.assertGreater(scenarios, 0)
        self.assertGreater(random_, 0)

    def test_scope_mutant_breaks_overlap_invariant(self) -> None:
        with mock.patch.object(w, "next_slice", _next_ignoring_scope):
            sim = Sim(self.cfg, self.real, "overlap").run(["pick:W1", "claim:W1", "pick:W2", "claim:W2"])
        self.assertIn("overlap_claims@claim:W2", sim.violations)
        self.assertEqual(sim.divergences[0]["oracle"], "none:files_overlap")


class GapTest(unittest.TestCase):
    """Khoảng trống triển khai của chủ T-3853 (ghi ở `gaps` của fixture; phần rào lượt của G1 đã nối vào
    `Sim._fence`). Khi T-3853 thêm transition, test này đỏ để nối transition thật vào mô phỏng thay cho phần mô phỏng đang giữ, rồi cập nhật fixture."""

    def test_gaps_owned_by_t3853(self) -> None:
        gaps = load()["gaps"]
        self.assertEqual([g["id"] for g in gaps], ["G1", "G2", "G5"])
        self.assertEqual({g["owner"] for g in gaps}, {"T-3853"})

    def test_missing_transitions_are_still_missing(self) -> None:
        for name in ("finish", "reassign", "stop", "takeover"):
            with self.subTest(transition=name):
                self.assertFalse(hasattr(w, name))

    def test_ref_created_before_claim_commits_is_still_readable(self) -> None:
        """Ref cũ trỏ thẳng đầu nhánh chính (tạo trước AUD-HAR-1008, không có commit nhận việc) → tuổi chưa rõ, không báo
        quá hạn, không lỗi."""
        remote = SimRemote(initial("overlap"))
        remote.create_ref(ref_of("T-0001", 1), MAIN_SHA)
        rows = w.status(remote, w.claims(remote.refs(PLAN_STEM)), MAIN_SHA, 24, at(10_000), {"T-0001"})
        self.assertEqual((rows[0]["age_hours"], rows[0]["stale"]), (None, False))


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-fixture"]:
        write_fixture()
    else:
        unittest.main()
