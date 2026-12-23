"""Luật quyết đăng ký trước cho phép đo sản phẩm, kèm mô phỏng xác suất đạt nhầm và lực (T-5843; R-75, R-76). Chỉ stdlib, 0 USD.

1. `decide` là luật: nhận các cặp đã chạy theo thứ tự, trả kết luận và số cặp cần. `scripts/xt_eng/product_bench.py` dùng
   đúng hàm này trên số thật, nên luật được mô phỏng và luật được áp là một.
2. `simulate` sinh cặp giả lập từ hạt giống cố định (chỉ `random.random`, có bảo đảm tái lập) rồi đếm số lần luật nói "đạt".
3. `rule_errors` từ chối luật đạt nhầm quá 5 % ở một thế giới không có lợi, hay lực dưới 80 % ở mức hiệu quả đã khai. So bằng
   biên Wilson 95 % phía bất lợi, nên sai số mô phỏng không làm luật xấu lọt qua. Luật cũ của gói P2 bị hàm này từ chối.

Mô phỏng trả lời "nếu thế giới như khai thì luật quyết đúng bao nhiêu lần"; nó không phải bằng chứng khung có hiệu quả."""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import math
import random
import statistics
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from xt_eng import tier_report as tr

# --- Luật đã đăng ký: đổi một số ở đây là đổi luật, phải có quyết định mới và sinh lại bảng của tài liệu --------------
ALPHA: Final = 0.025  # một phía, cho từng cổng
STAGE1: Final = 4  # số cặp chặng 1, bốn đề khác nhau
STOP_RATIO: Final = 1.10  # chặng 1: trung bình nhân USD B/A vượt mức này thì dừng
MIN_SAVING: Final = 0.15  # mức giảm quan sát tối thiểu mới đáng nói
EFFECT_RATIO: Final = 0.70  # mức hiệu quả đã khai: B rẻ hơn 30 %
MARGIN: Final = 0.10  # điểm nghiệm thu ẩn của B được kém A nhiều nhất chừng này (thang 0–1)
MIN_PAIRS: Final = 20
MAX_PAIRS: Final = 30
SIZE_POWER: Final = 0.90  # lực dùng khi tính số cặp, cao hơn mức phải đạt vì độ phân tán chặng 1 đo từ bốn cặp
# Bộ nghiệm thu ẩn (thay việc chờ 7 ngày, R-76)
MIN_CASES: Final = 5
MIN_MUTANTS: Final = 8
MIN_KILLED: Final = 0.90

MAX_FALSE: Final = 0.05
MIN_POWER: Final = 0.80
TRIALS: Final = 2000
SEED: Final = 5843

PASS: Final = "đạt"
FAIL: Final = "không đạt"
STOP: Final = "dừng sớm"
MORE: Final = "cần thêm cặp"

DOC: Final = "docs/ops/PRODUCT-BENCH-PREREG.md"
CMD: Final = "python3 scripts/xt_eng/bench_power.py"
BEGIN: Final = "<!-- bench_power: đầu phần máy sinh -->"
END: Final = "<!-- bench_power: cuối phần máy sinh -->"
NORMAL: Final = statistics.NormalDist()


@dataclass(frozen=True)
class Pair:
    """Một cặp A/B trên cùng đề. `quality_*` = tỉ lệ ca nghiệm thu ẩn đạt (0–1). `support_*`, `passed_*` chỉ luật cũ dùng."""

    usd_a: float
    usd_b: float
    quality_a: float
    quality_b: float
    critical_b: bool = False
    support_a: float = 0.0
    support_b: float = 0.0
    passed_a: bool = True
    passed_b: bool = True


@dataclass(frozen=True)
class Verdict:
    result: str
    why: str
    pairs: int  # tổng số cặp cần để kết luận


Rule = Callable[[Callable[[], Pair]], str]


def t_inside(t: float, df: int) -> float:
    """P(|T| < t), T ~ Student `df` bậc tự do nguyên: tổng hữu hạn theo góc (Abramowitz và Stegun 26.7.3, 26.7.4)."""
    theta = math.atan(t / math.sqrt(df))
    sin, cos = math.sin(theta), math.cos(theta)
    odd = df % 2
    term = cos if odd else 1.0
    total = term if df > 1 else 0.0
    for k in range(2 + odd, df - 1, 2):
        term *= cos * cos * (k - 1) / k
        total += term
    return 2 / math.pi * (theta + sin * total) if odd else sin * total


@functools.cache
def t_critical(df: int) -> float:
    """Điểm cắt một phía mức `ALPHA` bằng chia đôi."""
    lo, hi = 0.0, 1000.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_inside(mid, df) < 1 - 2 * ALPHA else (lo, mid)
    return hi


def mean(values: Sequence[float]) -> float:
    return math.fsum(values) / len(values)


def deviation(values: Sequence[float]) -> float:
    """Độ lệch chuẩn mẫu (n − 1)."""
    mid = mean(values)
    return math.sqrt(math.fsum((v - mid) ** 2 for v in values) / (len(values) - 1))


def upper_bound(values: Sequence[float]) -> float:
    """Biên trên một phía mức `ALPHA` của trung bình (t ghép cặp)."""
    n = len(values)
    return mean(values) + t_critical(n - 1) * deviation(values) / math.sqrt(n)


def pairs_needed(sd: float, gap: float) -> int:
    """Số cặp để kiểm định t một phía thấy khoảng cách `gap` với lực `SIZE_POWER` khi độ lệch chuẩn là `sd`; quá trần thì lấy trần."""
    for n in range(STAGE1, MAX_PAIRS + 1):
        if (t_critical(n - 1) + NORMAL.inv_cdf(SIZE_POWER)) * sd <= gap * math.sqrt(n):
            return n
    return MAX_PAIRS


def log_ratios(pairs: Sequence[Pair]) -> list[float]:
    return [math.log(p.usd_b / p.usd_a) for p in pairs]


def quality_gaps(pairs: Sequence[Pair]) -> list[float]:
    """A trừ B: dương là B kém hơn."""
    return [p.quality_a - p.quality_b for p in pairs]


def target_pairs(first: Sequence[Pair]) -> int:
    """Tổng số cặp theo độ phân tán đo ở chặng 1, lấy cổng cần nhiều cặp hơn."""
    cost = pairs_needed(deviation(log_ratios(first)), -math.log(EFFECT_RATIO))
    quality = pairs_needed(deviation(quality_gaps(first)), MARGIN)
    return max(MIN_PAIRS, cost, quality)


def final_verdict(pairs: Sequence[Pair]) -> Verdict:
    """Mọi cổng phải qua. Lỗi nghiêm trọng ở B chặn trước, bất kể chi phí."""
    n, logs = len(pairs), log_ratios(pairs)
    if any(p.critical_b for p in pairs):
        return Verdict(FAIL, "có lỗi nghiêm trọng (mất dữ liệu, sai quyền) ở nhánh B", n)
    if upper_bound(quality_gaps(pairs)) >= MARGIN:
        return Verdict(FAIL, "chưa loại được khả năng B kém A quá biên chất lượng", n)
    if upper_bound(logs) >= 0:
        return Verdict(FAIL, "chưa loại được khả năng B không rẻ hơn A", n)
    if mean(logs) > math.log(1 - MIN_SAVING):
        return Verdict(FAIL, "B rẻ hơn nhưng dưới mức giảm tối thiểu", n)
    return Verdict(PASS, "B rẻ hơn và chất lượng không kém quá biên", n)


def decide(pairs: Sequence[Pair]) -> Verdict:
    """Luật đã đăng ký. Chỉ có hai lần nhìn: sau `STAGE1` cặp và khi đủ số cặp đã tính; ở giữa luôn là "cần thêm cặp"."""
    if len(pairs) < STAGE1:
        return Verdict(MORE, "chưa xong chặng 1", STAGE1)
    first = pairs[:STAGE1]
    if mean(log_ratios(first)) > math.log(STOP_RATIO):
        return Verdict(STOP, "chặng 1: B đắt hơn A quá mức dừng", STAGE1)
    target = target_pairs(first)
    if len(pairs) < target:
        return Verdict(MORE, "chưa đủ số cặp tính từ chặng 1", target)
    return final_verdict(pairs[:target])


def registered_rule(draw: Callable[[], Pair]) -> str:
    pairs: list[Pair] = []
    while (v := decide(pairs)).result == MORE:
        pairs += [draw() for _ in range(v.pairs - len(pairs))]
    return v.result


# --- Luật cũ của gói P2 (12 cặp), giữ nguyên để hàm kiểm từ chối nó bằng số ------------------------------------------

OLD_PAIRS: Final = 12
OLD_MIN_PASSED: Final = 10


def old_cost_gate(pairs: Sequence[Pair]) -> bool:
    """USD trên lượt đạt (tổng USD cả lượt hỏng chia số lượt đạt) của B thấp hơn A ít nhất 15 %."""
    ok_a, ok_b = sum(p.passed_a for p in pairs), sum(p.passed_b for p in pairs)
    if not ok_a or not ok_b:
        return False
    return sum(p.usd_b for p in pairs) / ok_b <= (1 - MIN_SAVING) * sum(p.usd_a for p in pairs) / ok_a


def old_p2_rule(draw: Callable[[], Pair]) -> str:
    """Điều kiện mở rộng cũ. Lỗi lọt sau 7 ngày coi như bằng 0 ở cả hai nhánh (ứng dụng không có người dùng, R-76)."""
    pairs = [draw() for _ in range(OLD_PAIRS)]
    ok_b = sum(p.passed_b for p in pairs)
    support = statistics.median(p.support_b for p in pairs) <= statistics.median(p.support_a for p in pairs)
    enough = ok_b >= OLD_MIN_PASSED and ok_b >= sum(p.passed_a for p in pairs)
    return PASS if enough and support and old_cost_gate(pairs) else FAIL


def old_cost_rule(draw: Callable[[], Pair]) -> str:
    """Riêng ngưỡng chi phí của luật cũ."""
    return PASS if old_cost_gate([draw() for _ in range(OLD_PAIRS)]) else FAIL


# --- Thế giới giả lập ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class World:
    """Giả định sinh dữ liệu. `sd` = độ lệch chuẩn của log tỉ số USD trong một cặp; `quality_drop` = B kém A trung bình."""

    key: str
    ratio: float
    quality_drop: float
    sd: float
    benefit: bool | None  # True: luật phải nói "đạt" (lực); False: nói "đạt" là sai; None: chỉ báo độ nhạy
    quality_sd: float = 0.12
    critical: float = 0.0
    passed: float = 0.85
    support_sd: float = 0.5


WORLDS: Final = (
    World("hai nhánh bằng nhau, phân tán thấp", 1.0, 0.0, 0.3, False),
    World("hai nhánh bằng nhau, phân tán vừa", 1.0, 0.0, 0.5, False),
    World("hai nhánh bằng nhau, phân tán cao", 1.0, 0.0, 0.8, False),
    World("B rẻ hơn 30 % nhưng kém đúng biên chất lượng", 0.7, MARGIN, 0.3, False),
    World("B rẻ hơn 50 % nhưng kém đúng biên chất lượng", 0.5, MARGIN, 0.5, False),
    World("B rẻ hơn 30 %, chất lượng bằng, phân tán thấp", EFFECT_RATIO, 0.0, 0.3, True),
    World("B rẻ hơn 30 %, chất lượng bằng, phân tán vừa", EFFECT_RATIO, 0.0, 0.5, True),
    World("độ nhạy: như trên, phân tán cao", EFFECT_RATIO, 0.0, 0.8, None),
    World("độ nhạy: B rẻ hơn 20 %, phân tán thấp", 0.8, 0.0, 0.3, None),
    World("độ nhạy: B rẻ hơn 30 %, 1 % lượt B có lỗi nghiêm trọng", EFFECT_RATIO, 0.0, 0.3, None, critical=0.01),
)


def drawer(world: World, rng: random.Random) -> Callable[[], Pair]:
    """Chỉ dùng `rng.random()` và hàm ngược của phân phối chuẩn, để cùng hạt giống ra cùng dãy ở mọi bản Python."""

    def z(sd: float) -> float:
        return sd * NORMAL.inv_cdf(rng.random() or 0.5)

    def draw() -> Pair:
        side = world.sd / math.sqrt(2)
        return Pair(
            usd_a=math.exp(z(side)),
            usd_b=world.ratio * math.exp(z(side)),
            quality_a=0.0,
            quality_b=z(world.quality_sd) - world.quality_drop,
            critical_b=rng.random() < world.critical,
            support_a=math.exp(z(world.support_sd)),
            support_b=math.exp(z(world.support_sd)),
            passed_a=rng.random() < world.passed,
            passed_b=rng.random() < world.passed - world.quality_drop,
        )

    return draw


def simulate(rule: Rule, world: World, trials: int = TRIALS, seed: int = SEED) -> int:
    """Số lần luật nói "đạt" trong `trials` lần thử."""
    rng = random.Random(seed)
    draw = drawer(world, rng)
    return sum(rule(draw) == PASS for _ in range(trials))


@dataclass(frozen=True)
class Row:
    world: World
    passed: int
    trials: int

    @property
    def rate(self) -> float:
        return self.passed / self.trials

    @property
    def bounds(self) -> tuple[float, float]:
        lo, hi = tr.wilson(self.passed, self.trials) or (0.0, 1.0)
        return lo, hi

    def error(self) -> str | None:
        lo, hi = self.bounds
        if self.world.benefit is True and lo < MIN_POWER:
            return f"lực {pct(self.rate)} (biên dưới {pct(lo)}) < {pct(MIN_POWER)} ở thế giới '{self.world.key}'"
        if self.world.benefit is False and hi > MAX_FALSE:
            return f"đạt nhầm {pct(self.rate)} (biên trên {pct(hi)}) > {pct(MAX_FALSE)} ở thế giới '{self.world.key}'"
        return None


def table(rule: Rule, trials: int = TRIALS, seed: int = SEED, worlds: Sequence[World] = WORLDS) -> list[Row]:
    return [Row(w, simulate(rule, w, trials, seed), trials) for w in worlds]


def rule_errors(rows: Sequence[Row]) -> list[str]:
    """Lý do từ chối luật (rỗng = luật đạt cả hai yêu cầu)."""
    return [why for r in rows if (why := r.error()) is not None]


def pct(v: float) -> str:
    return f"{100 * v:.1f} %".replace(".", ",")


# --- Bộ nghiệm thu ẩn có đột biến (thay "chờ 7 ngày xem có lỗi") -----------------------------------------------------


@dataclass(frozen=True)
class Mutant:
    """Một bản tham chiếu bị cài lỗi: có phải lỗi nghiêm trọng không, và kết quả từng ca khi chạy bộ nghiệm thu trên nó."""

    critical: bool
    results: Mapping[str, bool]


def suite_errors(cases: Mapping[str, bool], reference: Mapping[str, bool], mutants: Mapping[str, Mutant]) -> list[str]:
    """Lý do không nhận bộ nghiệm thu. `cases` = mã ca → có nghiêm trọng không. Bộ chỉ có giá trị khi qua hết ở bản tham
    chiếu và bắt được lỗi cài sẵn; ca thiếu kết quả tính là không đạt ở bản tham chiếu và không bắt được gì ở đột biến."""
    broken = sorted(c for c in cases if reference.get(c) is not True)
    alive = sorted(m for m, x in mutants.items() if not any(x.results.get(c) is False for c in cases))
    grave = [m for m in alive if mutants[m].critical]
    killed = (len(mutants) - len(alive)) / len(mutants) if mutants else 0.0
    checks = (
        (len(cases) < MIN_CASES, f"có {len(cases)} ca, cần ít nhất {MIN_CASES}"),
        (not any(cases.values()), "không ca nào nhắm lỗi nghiêm trọng (mất dữ liệu, sai quyền)"),
        (bool(broken), "bản tham chiếu không qua ca: " + ", ".join(broken)),
        (len(mutants) < MIN_MUTANTS, f"có {len(mutants)} đột biến, cần ít nhất {MIN_MUTANTS}"),
        (bool(grave), "không bắt được đột biến nghiêm trọng: " + ", ".join(grave)),
        (killed < MIN_KILLED, f"bắt được {pct(killed)} đột biến, cần ít nhất {pct(MIN_KILLED)}"),
    )
    return [why for bad, why in checks if bad]


# --- Phần máy sinh của tài liệu đăng ký ------------------------------------------------------------------------------


def rule_doc() -> dict[str, float]:
    """Mọi con số định nghĩa luật; đổi một số là đổi mã băm mà `product_bench.py` ghim vào manifest."""
    return {
        "alpha": ALPHA,
        "stage1_pairs": STAGE1,
        "stage1_stop_ratio": STOP_RATIO,
        "min_saving": MIN_SAVING,
        "effect_ratio": EFFECT_RATIO,
        "quality_margin": MARGIN,
        "min_pairs": MIN_PAIRS,
        "max_pairs": MAX_PAIRS,
        "size_power": SIZE_POWER,
        "suite_min_cases": MIN_CASES,
        "suite_min_mutants": MIN_MUTANTS,
        "suite_min_killed": MIN_KILLED,
    }


def rule_sha() -> str:
    return hashlib.sha256(json.dumps(rule_doc(), sort_keys=True).encode()).hexdigest()


def demand(world: World) -> str:
    if world.benefit is None:
        return "chỉ báo"
    return f"≥ {pct(MIN_POWER)}" if world.benefit else f"≤ {pct(MAX_FALSE)}"


def render_block() -> str:
    """Bảng tham số và bảng mô phỏng ba luật, tất định theo `SEED` và `TRIALS`."""
    rules = (registered_rule, old_p2_rule, old_cost_rule)
    tables = [table(r) for r in rules]
    lines = [
        BEGIN,
        "",
        f"Sinh bằng `{CMD} doc`, kiểm bằng `{CMD} check`. Hạt giống {SEED}, {TRIALS} lần thử mỗi ô; trong ngoặc là khoảng"
        " Wilson 95 %.",
        "",
        "| Tham số của luật | Giá trị |",
        "|---|---:|",
        *(f"| `{k}` | {v:g} |".replace(".", ",") for k, v in rule_doc().items()),
        "",
        f"Mã băm của luật: `{rule_sha()}`",
        "",
        '| Thế giới giả lập | Yêu cầu với tỉ lệ nói "đạt" | Luật đăng ký | Luật cũ của P2 | Riêng ngưỡng chi phí cũ |',
        "|---|---|---:|---:|---:|",
    ]
    for rows in zip(*tables, strict=True):
        cells = [f"{pct(r.rate)} ({pct(r.bounds[0])}–{pct(r.bounds[1])})" for r in rows]
        lines.append(f"| {rows[0].world.key} | {demand(rows[0].world)} | " + " | ".join(cells) + " |")
    lines.append("")
    for name, got in zip(("Luật đăng ký", "Luật cũ của P2", "Riêng ngưỡng chi phí cũ"), tables, strict=True):
        errs = rule_errors(got)
        lines.append(
            f"- {name}: " + (f"**bị từ chối**, {len(errs)} lý do; " + "; ".join(errs) if errs else "**đạt**") + "."
        )
    return "\n".join([*lines, "", END])


def splice(text: str, block: str) -> str | None:
    """Thay phần giữa hai dấu; thiếu dấu → None."""
    head, begin, rest = text.partition(BEGIN)
    _, end, tail = rest.partition(END)
    return head + block + tail if begin and end else None


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="xt_eng.bench_power", description="Luật quyết và mô phỏng của phép đo sản phẩm.")
    ap.add_argument("cmd", choices=("doc", "check"), help="sinh hoặc kiểm phần máy sinh của tài liệu đăng ký")
    ap.add_argument("--file", type=Path, default=Path(DOC))
    args = ap.parse_args(argv)
    old = args.file.read_text(encoding="utf-8") if args.file.is_file() else ""
    new = splice(old, render_block())
    if new is None:
        print(f"LỖI: {args.file.name} thiếu hai dấu của phần máy sinh", file=sys.stderr)
        return 2
    if args.cmd == "doc":
        args.file.write_text(new, encoding="utf-8")
    elif new != old:
        print("LỖI: bảng lệch bản máy sinh — chạy lại lệnh `doc`", file=sys.stderr)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
