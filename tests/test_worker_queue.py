"""T-3853 lát 1 (SPEC-factory-parallel §2.3): nhận việc bằng ref, lát kế tiếp, trạng thái quá hạn, trần đọc từ nhánh chính,
chi phí cộng dồn theo trailer."""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_worker as w
from git_fixture import isolated_git_environment

REAL_COMMITTED_KEYS = w.committed_keys

CLAIM_SHA = "e" * 40
NOW = dt.datetime(2026, 12, 4, 12, 0, tzinfo=dt.timezone.utc)
PLAN = """# PLAN

### Lát A
- [x] `T-0010` Đầu lát A — Gate: `true`
- [ ] `T-0011` Sau trong lát A (files: a/) — Gate: `true`

### Lát B
- [ ] `T-0020` Đầu lát B (files: b/) — Gate: `true`

### Lát C
- [ ] `T-0030` Đầu lát C (sau: T-0020; files: c/) — Gate: `true`

### Lát D
- [x] `T-0040` Xong hết — Gate: `true`
"""


def ref(first: str, epoch: int, sha: str = "a" * 40, plan: str = "PLAN") -> dict:
    return {"ref": w.ref_name(plan, first, epoch), "object": {"sha": sha}}


class FakeRemote:
    def __init__(self, refs: list[dict] | None = None, result: str = w.CREATED, ahead=(0, None)) -> None:
        self._refs, self.result, self._ahead, self.created = refs or [], result, ahead, []
        self.claims: list[tuple[str, str]] = []
        self.claim_sha: str | None = CLAIM_SHA

    def refs(self, plan: str) -> list[dict]:
        return self._refs

    def create_claim(self, base_sha: str, message: str) -> str | None:
        self.claims.append((base_sha, message))
        return self.claim_sha

    def create_ref(self, name: str, sha: str) -> str:
        self.created.append((name, sha))
        return self.result

    def ahead(self, base_sha: str, sha: str) -> tuple[int, str | None, str | None]:
        return (*self._ahead, None)[:3]  # ca cũ chỉ khai (số commit, giờ commit cuối): commit đầu không có thông điệp


class RefTest(unittest.TestCase):
    def test_ref_name_round_trips_and_has_no_time(self) -> None:
        name = w.ref_name("PLAN-x", "T-0010", 3)
        self.assertEqual(name, "refs/heads/xt/PLAN-x/T-0010/r3")
        self.assertEqual(w.parse_ref(name), ("PLAN-x", "T-0010", 3))

    def test_parse_ref_rejects_foreign_refs(self) -> None:
        for bad in (
            None,
            5,
            "refs/heads/main",
            "refs/heads/xt/p/T-1/r0",
            "refs/heads/xt/p/T-1/rx",
            "refs/heads/xt/p/t-1/r1",
        ):
            self.assertIsNone(w.parse_ref(bad))

    def test_claims_keep_highest_epoch_and_skip_junk(self) -> None:
        got = w.claims([ref("T-0010", 1, "1" * 40), ref("T-0010", 2, "2" * 40), ref("T-0010", 1), {"ref": "x"}, "rác"])
        self.assertEqual(got["T-0010"]["epoch"], 2)
        self.assertEqual(got["T-0010"]["sha"], "2" * 40)
        self.assertIsNone(w.claims([{"ref": w.ref_name("p", "T-1", 1), "object": 5}])["T-1"]["sha"])

    def test_claim_points_the_ref_at_a_commit_carrying_the_claim_time(self) -> None:
        """AUD-HAR-1008/1009: ref trỏ commit nhận việc của chính lượt đó, không trỏ thẳng đầu nhánh chính hay lượt cũ."""
        remote = FakeRemote()
        local = NOW.astimezone(dt.timezone(dt.timedelta(hours=7))).replace(microsecond=5)
        self.assertEqual(w.claim(remote, "PLAN", "T-0020", "b" * 40, 2, now=local), w.CREATED)
        self.assertEqual(remote.created, [("refs/heads/xt/PLAN/T-0020/r2", CLAIM_SHA)])
        base, message = remote.claims[0]
        self.assertEqual((base, w.claimed_at(message)), ("b" * 40, "2026-12-04T12:00:00Z"))
        self.assertIn("T-0020 lượt r2", message.splitlines()[0])

    def test_claim_without_a_claim_commit_is_failed_and_creates_no_ref(self) -> None:
        remote = FakeRemote()
        remote.claim_sha = None
        self.assertEqual(w.claim(remote, "PLAN", "T-0020", "b" * 40), w.FAILED)
        self.assertEqual(remote.created, [])

    def test_claim_outcomes_are_passed_through(self) -> None:
        for result in (w.CREATED, w.EXISTS, w.FAILED):
            remote = FakeRemote(result=result)
            self.assertEqual(w.claim(remote, "PLAN", "T-0020", "b" * 40), result)
            self.assertEqual(remote.created, [("refs/heads/xt/PLAN/T-0020/r1", CLAIM_SHA)])
        self.assertEqual(FakeRemote().create_ref("n", "s"), w.CREATED)


class SliceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.plan = self.tmp / "PLAN.md"
        self.plan.write_text(PLAN, encoding="utf-8")

    def test_slices_have_open_tasks_and_external_dependencies(self) -> None:
        got = {s["first"]: s for s in w.slices(xt, self.plan)}
        self.assertEqual(got["T-0010"]["open"], ["T-0011"])
        self.assertEqual(got["T-0030"]["after"], ["T-0020"])
        self.assertEqual(got["T-0040"]["open"], [])
        self.assertEqual(got["T-0010"]["id"], "PLAN/T-0010")

    def test_dependency_inside_the_slice_is_not_external(self) -> None:
        self.plan.write_text(
            "### X\n- [ ] `T-0001` a — Gate: `true`\n- [ ] `T-0002` b (sau: T-0001) — Gate: `true`\n", encoding="utf-8"
        )
        self.assertEqual(w.slices(xt, self.plan)[0]["after"], [])

    def test_next_slice_skips_claimed_done_and_waiting(self) -> None:
        plan = w.slices(xt, self.plan)
        chosen, why = w.next_slice(xt, plan, {})
        self.assertEqual((chosen["first"], why), ("T-0010", ""))
        chosen, _ = w.next_slice(xt, plan, w.claims([ref("T-0010", 1)]))
        self.assertEqual(chosen["first"], "T-0020")  # lát A đã có chủ; lát C chờ B
        self.assertEqual(
            w.next_slice(xt, plan, w.claims([ref("T-0010", 1), ref("T-0020", 1)])), (None, "waiting_dependencies")
        )

    def test_next_slice_reasons(self) -> None:
        plan = w.slices(xt, self.plan)
        self.assertEqual(w.next_slice(xt, plan, {}, max_parallel=0), (None, "max_parallel"))
        held = w.claims([ref("T-0010", 1)])
        self.assertEqual(w.next_slice(xt, plan, held, max_parallel=1), (None, "max_parallel"))
        self.assertIsNotNone(w.next_slice(xt, plan, held, max_parallel=2)[0])
        done = [s for s in plan if s["first"] == "T-0040"]
        self.assertEqual(w.next_slice(xt, done, {}), (None, "no_open_slice"))
        finished = w.claims([ref("T-0040", 1)])
        self.assertEqual(
            w.next_slice(xt, done, finished, max_parallel=1), (None, "no_open_slice")
        )  # lát xong không tính song song


class FilesOverlapTest(unittest.TestCase):
    """AUD-HAR-704 (SPEC §2.1, §2.3): `worker next` xét cả `files:` — lát giao phạm vi với lát đang có chủ thì không giao;
    task còn mở thiếu `files:` không bao giờ chạy song song."""

    def plan(self, text: str) -> list[dict]:
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "PLAN.md"
        path.write_text(text, encoding="utf-8")
        return w.slices(xt, path)

    def two(self, a: str, b: str) -> list[dict]:
        return self.plan(f"### A\n- [ ] `T-0001` a{a} — Gate: `true`\n\n### B\n- [ ] `T-0002` b{b} — Gate: `true`\n")

    def test_slice_scope_is_union_of_open_tasks(self) -> None:
        got = self.plan(
            "### A\n- [x] `T-0001` xong (files: cũ/) — Gate: `true`\n- [ ] `T-0002` a (files: x/, y.py) — Gate: `true`\n"
            "- [ ] `T-0003` b (files: x/) — Gate: `true`\n"
        )[0]
        self.assertEqual((got["files"], got["unscoped"]), (["x/", "y.py"], False))

    def test_overlapping_slice_is_not_given_while_the_other_is_held(self) -> None:
        for a, b in (
            (" (files: scripts/x.py)", " (files: scripts/x.py)"),  # trùng
            (" (files: scripts/)", " (files: scripts/x.py)"),  # thư mục chứa nhau
            (" (files: scripts/*.py)", " (files: scripts/x.py)"),  # glob
        ):
            with self.subTest(a=a, b=b):
                plan = self.two(a, b)
                self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0001", 1)])), (None, "files_overlap"))
                self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0002", 1)])), (None, "files_overlap"))
                self.assertEqual(w.next_slice(xt, plan, {})[0]["first"], "T-0001")  # chưa ai có chủ: giao lát đầu

    def test_blocking_slices_are_named_and_only_held_slices_are_compared(self) -> None:
        """AUD-HAR-844: so phạm vi chỉ với lát đang có chủ (không mọi cặp lát) và nêu tên lát chặn."""
        text = "".join(f"### L{i}\n- [ ] `T-{i:04}` a (files: d{i}/) — Gate: `true`\n\n" for i in range(1, 41))
        plan = self.plan(text + "### Z\n- [ ] `T-0099` z (files: d2/, d1/) — Gate: `true`\n")
        with unittest.mock.patch.object(xt, "_path_overlap", wraps=xt._path_overlap) as overlap:
            held = w.claims([ref("T-0001", 1)])
            self.assertEqual(w.next_slice(xt, plan, held)[0]["first"], "T-0002")
            self.assertLessEqual(overlap.call_count, 1)
        blocked: list[str] = []
        held = w.claims([ref(f"T-{i:04}", 1) for i in range(1, 41)])
        self.assertEqual(w.next_slice(xt, plan, held, blocked_by=blocked), (None, "files_overlap"))
        self.assertEqual(blocked, ["T-0001", "T-0002"])

    def test_disjoint_slices_run_together(self) -> None:
        plan = self.two(" (files: a/)", " (files: b/)")
        self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0001", 1)]))[0]["first"], "T-0002")

    def test_unscoped_slice_never_runs_beside_another(self) -> None:
        for a, b in (("", " (files: b/)"), (" (files: a/)", "")):
            with self.subTest(a=a, b=b):
                plan = self.two(a, b)
                self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0001", 1)])), (None, "files_overlap"))

    def test_finished_held_slice_does_not_block(self) -> None:
        plan = self.plan(
            "### A\n- [x] `T-0001` xong (files: x/) — Gate: `true`\n\n### B\n- [ ] `T-0002` b (files: x/) — Gate: `true`\n"
        )
        self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0001", 1)]))[0]["first"], "T-0002")

    def test_overlap_skips_to_a_later_disjoint_slice(self) -> None:
        plan = self.plan(
            "### A\n- [ ] `T-0001` a (files: x/) — Gate: `true`\n\n### B\n- [ ] `T-0002` b (files: x/y.py) — Gate: `true`\n"
            "\n### C\n- [ ] `T-0003` c (files: z/) — Gate: `true`\n"
        )
        self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0001", 1)]))[0]["first"], "T-0003")

    def test_first_blocking_reason_in_plan_order_is_reported(self) -> None:
        plan = self.plan(
            "### A\n- [ ] `T-0001` a (files: x/) — Gate: `true`\n\n### B\n- [ ] `T-0002` b (files: x/) — Gate: `true`\n"
            "\n### C\n- [ ] `T-0003` c (sau: T-0009; files: z/) — Gate: `true`\n"
        )
        self.assertEqual(w.next_slice(xt, plan, w.claims([ref("T-0001", 1)])), (None, "files_overlap"))
        self.assertEqual(w.next_slice(xt, plan[::-1], w.claims([ref("T-0001", 1)])), (None, "waiting_dependencies"))


class LimitsTest(unittest.TestCase):
    def test_required_keys_missing_are_errors(self) -> None:
        got, errors = w.limits({})
        self.assertEqual(got, {})
        self.assertEqual(len(errors), 2)
        self.assertEqual(len(w.limits(None)[1]), 2)

    def test_valid_numbers_and_optional_keys(self) -> None:
        got, errors = w.limits({"worker_budget_usd": "12.5", "worker_max_turns": "30", "worker_max_parallel": "2"})
        self.assertEqual(
            (got, errors), ({"worker_budget_usd": 12.5, "worker_max_turns": 30, "worker_max_parallel": 2}, [])
        )

    def test_invalid_values_are_errors_even_for_optional_keys(self) -> None:
        for key, bad in (
            ("worker_budget_usd", "-1"),
            ("worker_budget_usd", "nan"),
            ("worker_budget_usd", "inf"),
            ("worker_max_turns", "1.5"),
            ("worker_max_turns", "x"),
            ("worker_max_reassign", "-2"),
        ):
            base = {"worker_budget_usd": "1", "worker_max_turns": "1"}
            with self.subTest(key=key, bad=bad):
                self.assertEqual(len(w.limits({**base, key: bad})[1]), 1)

    def test_whole_float_for_integer_key_is_accepted(self) -> None:
        self.assertEqual(w.limits({"worker_budget_usd": "1", "worker_max_turns": "3.0"})[0]["worker_max_turns"], 3)


class StatusTest(unittest.TestCase):
    def test_age_and_stale_are_reported_not_acted_on(self) -> None:
        held = w.claims([ref("T-0010", 2, "c" * 40)])
        late = FakeRemote(ahead=(3, "2026-12-02T12:00:00Z"))
        rows = w.status(late, held, "m" * 40, 24, NOW, {"T-0010"})
        self.assertEqual(
            (rows[0]["epoch"], rows[0]["commits"], rows[0]["age_hours"], rows[0]["stale"]), (2, 3, 48.0, True)
        )
        fresh = w.status(FakeRemote(ahead=(1, "2026-12-04T11:00:00+00:00")), held, "m" * 40, 24, NOW, {"T-0010"})
        self.assertEqual((fresh[0]["age_hours"], fresh[0]["stale"], fresh[0]["age_note"]), (1.0, False, "ok"))

    def test_no_worker_commit_means_unknown_age(self) -> None:
        held = w.claims([ref("T-0010", 1)])
        row = w.status(FakeRemote(ahead=(0, "2026-12-01T00:00:00Z")), held, "m" * 40, 24, NOW, {"T-0010"})[0]
        self.assertEqual((row["age_hours"], row["stale"], row["age_note"]), (None, False, "chưa rõ tuổi"))
        bad = w.status(FakeRemote(ahead=(1, "không phải giờ")), held, "m" * 40, 24, NOW, {"T-0010"})[0]
        self.assertIsNone(bad["age_hours"])
        no_sha = w.status(
            FakeRemote(), {"T-0010": {"epoch": 1, "ref": "r", "sha": None}}, "m" * 40, 24, NOW, {"T-0010"}
        )
        self.assertEqual(no_sha[0]["commits"], 0)

    def test_age_starts_at_the_later_of_claim_and_last_commit(self) -> None:
        """AUD-HAR-1009: commit cuối thừa hưởng từ lượt cũ không làm lượt mới quá hạn; worker còn đẩy thì không quá hạn dù
        nhận đã lâu; giờ nhận hỏng thì dùng giờ commit cuối."""
        held = w.claims([ref("T-0010", 2, "c" * 40)])
        for last, claimed, want in (
            ("2026-12-01T12:00:00Z", "2026-12-04T11:00:00Z", (1.0, False)),
            ("2026-12-04T11:00:00Z", "2026-12-01T12:00:00Z", (1.0, False)),
            ("2026-12-02T12:00:00Z", "2026-12-01T12:00:00Z", (48.0, True)),
            ("2026-12-02T12:00:00Z", "hỏng", (48.0, True)),
            (None, "2026-12-03T06:00:00Z", (30.0, True)),
        ):
            with self.subTest(last=last, claimed=claimed):
                remote = FakeRemote(ahead=(1, last, f"nhận\n\nXt-Claimed-At: {claimed}"))
                row = w.status(remote, held, "m" * 40, 24, NOW, {"T-0010"})[0]
                self.assertEqual((row["age_hours"], row["stale"]), want)

    def test_claimed_at_comes_from_the_first_worker_commit(self) -> None:
        """AUD-HAR-704: `worker status` in thời điểm nhận = trailer `Xt-Claimed-At` của commit đầu worker đẩy (Q-1)."""
        held = w.claims([ref("T-0010", 1, "c" * 40)])
        first = "feat: bắt đầu\n\nthân\n\nXt-Claimed-At: 2026-12-03T10:00:00Z\nXt-Cost-Usd: 0.5\n"
        row = w.status(FakeRemote(ahead=(2, "2026-12-04T11:00:00Z", first)), held, "m" * 40, 24, NOW, {"T-0010"})[0]
        self.assertEqual(row["claimed_at"], "2026-12-03T10:00:00Z")
        self.assertEqual(set(row), {"slice", "epoch", "ref", "commits", "age_hours", "stale", "age_note", "claimed_at"})

    def test_claimed_at_unknown_when_trailer_missing_or_bad(self) -> None:
        for msg in (
            None,
            "",
            "không trailer",
            "Xt-Claimed-At: 2026-12-03T10:00:00Z",  # một đoạn duy nhất là tiêu đề, không phải trailer
            "s\n\nXt-Claimed-At: không phải giờ",
            "s\n\nXt-Claimed-At: 2026-12-03T10:00:00Z\nXt-Claimed-At: 2026-12-03T11:00:00Z",  # hai giá trị
            "s\n\nXt-Claimed-At: 2026-12-03T10:00:00Z\n\nđoạn sau",  # trailer phải ở đoạn cuối
        ):
            with self.subTest(msg=msg):
                self.assertIsNone(w.claimed_at(msg))
        self.assertEqual(
            w.claimed_at("s\n\nxt-claimed-at:   2026-12-03T10:00:00+07:00 \n"), "2026-12-03T10:00:00+07:00"
        )

    def test_claimed_at_of_a_reassigned_round_is_its_own(self) -> None:
        """AUD-HAR-845 (T-5323): ref lượt r2 tạo từ đầu nhánh r1 — compare `main...r2` liệt kê commit của r1 trước; thời
        điểm nhận là trailer của commit MỚI NHẤT có dòng `Xt-Claimed-At` (như `spent()`), không phải commit cũ nhất; dòng
        đó hỏng → None, không lùi về dòng cũ hơn (AUD-HAR-865, như `parse_cost`)."""
        msgs = [
            ("2026-12-01T00:10:00Z", "r1\n\nXt-Claimed-At: 2026-12-01T00:00:00Z\nXt-Cost-Usd: 1"),
            ("2026-12-01T02:00:00Z", "r1 tiếp\n\nXt-Cost-Usd: 2"),
            ("2026-12-04T10:00:00Z", "r2\n\nXt-Claimed-At: 2026-12-04T09:00:00Z"),
            ("2026-12-04T11:00:00Z", "r2 tiếp\n\nXt-Cost-Usd: 3"),
        ]
        commits = [{"commit": {"committer": {"date": d}, "message": m}} for d, m in msgs]
        compare = {"ahead_by": len(commits), "commits": commits}
        held = w.claims([ref("T-0010", 1, "1" * 40), ref("T-0010", 2, "2" * 40)])
        with unittest.mock.patch.object(xt, "_gh_one", return_value=compare):
            row = w.status(w.GhRemote(xt), held, "m" * 40, 24, NOW, {"T-0010"})[0]
        self.assertEqual((row["epoch"], row["claimed_at"]), (2, "2026-12-04T09:00:00Z"))
        commits.append(
            {"commit": {"committer": {"date": "2026-12-04T12:00:00Z"}, "message": "r2 x\n\nXt-Claimed-At: hỏng"}}
        )
        compare["ahead_by"] = len(commits)
        with unittest.mock.patch.object(xt, "_gh_one", return_value=compare):
            self.assertIsNone(w.status(w.GhRemote(xt), held, "m" * 40, 24, NOW, {"T-0010"})[0]["claimed_at"])
        compare["ahead_by"] = 9  # danh sách không đủ: không đoán
        with unittest.mock.patch.object(xt, "_gh_one", return_value=compare):
            self.assertIsNone(w.status(w.GhRemote(xt), held, "m" * 40, 24, NOW, {"T-0010"})[0]["claimed_at"])

    def test_finished_slices_are_not_listed(self) -> None:
        held = w.claims([ref("T-0010", 1), ref("T-0040", 1)])
        self.assertEqual([r["slice"] for r in w.status(FakeRemote(), held, "m" * 40, 24, NOW, {"T-0010"})], ["T-0010"])


class CostTest(unittest.TestCase):
    def test_parse_cost_takes_newest_valid(self) -> None:
        self.assertEqual(w.parse_cost(["", "1.5\n", "9\n"]), 1.5)
        self.assertIsNone(w.parse_cost(["bad\n", "1.5\n"]))  # trailer mới nhất hỏng: không lùi về giá trị cũ
        self.assertIsNone(w.parse_cost(["-1\n", "2\n"]))
        self.assertIsNone(w.parse_cost(["2\nextra\n", "1\n"]))  # nhiều giá trị trong một commit
        self.assertIsNone(w.parse_cost(["", "x"]))
        self.assertIsNone(w.parse_cost(["", "  \n"]))
        self.assertIsNone(w.parse_cost([]))

    def git(self, cwd: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()

    def repo(self) -> Path:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(isolated_git_environment())
        for cmd in (("init", "-q", "-b", "main"), ("config", "user.name", "t"), ("config", "user.email", "t@t")):
            self.git(tmp, *cmd)
        (tmp / "f").write_text("0", encoding="utf-8")
        self.git(tmp, "add", ".")
        self.git(tmp, "commit", "-q", "-m", "base")
        return tmp

    def commit(self, repo: Path, msg: str, name: str = "f") -> None:
        (repo / name).write_text(msg, encoding="utf-8")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-q", "-m", msg)

    def test_last_trailer_on_first_parent_wins_and_lineage_of_main_is_ignored(self) -> None:
        repo = self.repo()
        self.commit(repo, "main-only\n\nXt-Cost-Usd: 99")  # lịch sử nhánh chính không bao giờ được đọc
        self.git(repo, "checkout", "-q", "-b", "w")
        self.commit(repo, "one\n\nXt-Cost-Usd: 1.25", "a")
        self.commit(repo, "two\n\nXt-Cost-Usd: 2.5", "b")
        self.commit(repo, "three, không trailer", "c")
        self.assertEqual(w.spent(xt, repo, "w", "main", 2), 2.5)

    def test_no_trailer_is_none_except_first_turn(self) -> None:
        repo = self.repo()
        self.git(repo, "checkout", "-q", "-b", "w")
        self.commit(repo, "không trailer", "a")
        self.assertIsNone(w.spent(xt, repo, "w", "main", 2))
        self.assertEqual(w.spent(xt, repo, "w", "main", 1), 0.0)

    def test_unreadable_refs_are_none(self) -> None:
        repo = self.repo()
        self.assertIsNone(w.spent(xt, repo, "không-có", "main", 1))
        with unittest.mock.patch.object(
            xt,
            "_git",
            side_effect=[subprocess.CompletedProcess([], 0, "abc\n", ""), subprocess.CompletedProcess([], 1, "", "")],
        ):
            self.assertIsNone(w.spent(xt, repo, "w", "main", 1))


class CommandsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.tmp / "PLAN.md").write_text(PLAN, encoding="utf-8")
        self.enterContext(unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.tmp)}))
        self.enterContext(unittest.mock.patch.object(xt, "progress_base_ref", return_value=None))
        self.keys: dict | None = {}
        self.enterContext(unittest.mock.patch.object(w, "committed_keys", side_effect=lambda *_: self.keys))

    def run_cmd(self, fn, remote: FakeRemote, **kw) -> tuple[int, str, str]:
        args = argparse.Namespace(plan="PLAN.md", json=kw.pop("json", False))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fn(xt, args, remote, **kw)
        return code, out.getvalue(), err.getvalue()

    def test_next_prints_and_exits_by_result(self) -> None:
        code, out, _ = self.run_cmd(w.cmd_next, FakeRemote())
        self.assertEqual((code, "T-0010" in out), (0, True))
        code, out, _ = self.run_cmd(w.cmd_next, FakeRemote(), json=True)
        self.assertEqual(json.loads(out)["slice"], "PLAN/T-0010")
        busy = FakeRemote([ref("T-0010", 1), ref("T-0020", 1)])
        code, out, _ = self.run_cmd(w.cmd_next, busy)
        self.assertEqual((code, "waiting_dependencies" in out), (1, True))
        code, out, _ = self.run_cmd(w.cmd_next, busy, json=True)
        self.assertEqual((code, json.loads(out)["slice"]), (1, None))

    def test_next_reads_max_parallel_from_main_only(self) -> None:
        keys = {"worker_max_parallel": "1", "worker_budget_usd": "1", "worker_max_turns": "1"}
        with unittest.mock.patch.object(w, "committed_keys", return_value=keys):
            code, out, _ = self.run_cmd(w.cmd_next, FakeRemote([ref("T-0010", 1)]))
        self.assertEqual((code, "max_parallel" in out), (1, True))

    def test_next_refuses_when_the_parallel_ceiling_cannot_be_read(self) -> None:
        for keys in (None, {"worker_max_parallel": "abc"}, {"worker_max_parallel": "-1"}):
            self.keys = keys
            code, out, err = self.run_cmd(w.cmd_next, FakeRemote())
            self.assertEqual((code, out, "worker_max_parallel" in err), (2, "", True))
        self.keys = {"worker_budget_usd": "1"}  # thiếu khoá bắt buộc khác là việc của loop run, không chặn next
        self.assertEqual(self.run_cmd(w.cmd_next, FakeRemote())[0], 0)

    def test_status_and_next_survive_gh_failures_and_bad_json(self) -> None:
        class BadAhead(FakeRemote):
            def ahead(self, base_sha: str, sha: str) -> tuple[int, str | None]:
                raise xt.PrInputError("compare 404")

        class BadJson(FakeRemote):
            def refs(self, plan: str) -> list[dict]:
                raise ValueError("không phải JSON")

        with unittest.mock.patch.object(w, "_main_sha", return_value=("origin/main", "m" * 40)):
            self.assertEqual(self.run_cmd(w.cmd_status, BadAhead([ref("T-0010", 1)]), now=NOW)[0], 2)
            self.assertEqual(self.run_cmd(w.cmd_status, BadJson(), now=NOW)[0], 2)
        self.assertEqual(self.run_cmd(w.cmd_next, BadJson())[0], 2)

    def test_naive_commit_date_is_read_as_utc(self) -> None:
        self.assertEqual(w._age_hours("2026-12-04T00:00:00", NOW), 12.0)

    def test_missing_plan_and_gh_errors_exit_2(self) -> None:
        args = argparse.Namespace(plan="không-có.md", json=False)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(w.cmd_next(xt, args), 2)
            self.assertEqual(w.cmd_status(xt, args), 2)
        self.assertIn("không thấy PLAN", err.getvalue())

        class Broken(FakeRemote):
            def refs(self, plan: str) -> list[dict]:
                raise xt.PrInputError("gh hỏng")

        self.assertEqual(self.run_cmd(w.cmd_next, Broken())[0], 2)
        with unittest.mock.patch.object(w, "_main_sha", return_value=("origin/main", "m" * 40)):
            self.assertEqual(self.run_cmd(w.cmd_status, Broken(), now=NOW)[0], 2)

    def test_status_needs_main_and_prints_rows(self) -> None:
        code, _, err = self.run_cmd(w.cmd_status, FakeRemote(), now=NOW)
        self.assertEqual(code, 2)
        self.assertIn("nhánh chính", err)
        remote = FakeRemote([ref("T-0010", 1)], ahead=(2, "2026-12-01T00:00:00Z"))
        with unittest.mock.patch.object(w, "_main_sha", return_value=("origin/main", "m" * 40)):
            code, out, _ = self.run_cmd(w.cmd_status, remote, now=NOW)
            self.assertEqual((code, "QUÁ HẠN" in out), (0, True))
            code, out, _ = self.run_cmd(w.cmd_status, remote, now=NOW, json=True)
            self.assertTrue(json.loads(out)[0]["stale"])
            (self.tmp / "xt.yaml").write_text("worker_stale_hours: 999\n", encoding="utf-8")
            self.assertNotIn("QUÁ HẠN", self.run_cmd(w.cmd_status, remote, now=NOW)[1])

    def test_status_text_prints_every_spec_field(self) -> None:
        """AUD-HAR-704: dòng chữ có lát, lượt, nhánh, tuổi, thời điểm nhận (`Xt-Claimed-At`), quá hạn."""
        first = "s\n\nXt-Claimed-At: 2026-12-01T00:00:00Z"
        remote = FakeRemote([ref("T-0010", 2)], ahead=(2, "2026-12-03T12:00:00Z", first))
        with unittest.mock.patch.object(w, "_main_sha", return_value=("origin/main", "m" * 40)):
            out = self.run_cmd(w.cmd_status, remote, now=NOW)[1]
            self.assertEqual(
                out.strip(),
                "T-0010 · r2 · xt/PLAN/T-0010/r2 · 2 commit · tuổi 24.0 h · Xt-Claimed-At 2026-12-01T00:00:00Z",
            )
            self.assertEqual(
                json.loads(self.run_cmd(w.cmd_status, remote, now=NOW, json=True)[1])[0]["claimed_at"], first[-20:]
            )
            fresh = FakeRemote([ref("T-0010", 1)])
            out = self.run_cmd(w.cmd_status, fresh, now=NOW)[1]
            self.assertIn("chưa rõ tuổi · Xt-Claimed-At chưa rõ", out)

    def test_next_reports_files_overlap(self) -> None:
        (self.tmp / "PLAN.md").write_text(
            "### A\n- [ ] `T-0001` a (files: x/) — Gate: `true`\n\n### B\n- [ ] `T-0002` b (files: x/) — Gate: `true`\n",
            encoding="utf-8",
        )
        code, out, _ = self.run_cmd(w.cmd_next, FakeRemote([ref("T-0001", 1)]), json=True)
        want = {"slice": None, "name": None, "reason": "files_overlap", "blocked_by": ["T-0001"]}
        self.assertEqual((code, json.loads(out)), (1, want))
        code, out, _ = self.run_cmd(w.cmd_next, FakeRemote([ref("T-0001", 1)]))
        self.assertEqual((code, out), (1, "không có lát để nhận (files_overlap: T-0001)\n"))

    def test_main_sha_and_committed_keys_read_the_remote_branch(self) -> None:
        with unittest.mock.patch.object(xt, "progress_base_ref", return_value="origin/main"):
            shown = subprocess.CompletedProcess([], 0, "worker_budget_usd: 5\n", "")
            with unittest.mock.patch.object(xt, "_git", return_value=shown):
                self.assertEqual(REAL_COMMITTED_KEYS(xt, self.tmp)["worker_budget_usd"], "5")
            failed = subprocess.CompletedProcess([], 128, "", "x")
            with unittest.mock.patch.object(xt, "_git", return_value=failed):
                self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.tmp))
                self.assertIsNone(w._main_sha(xt, self.tmp))
        self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.tmp))

    def test_default_plan_comes_from_loop_state(self) -> None:
        args = argparse.Namespace(plan=None, json=False)
        with unittest.mock.patch.object(xt, "read_state", return_value={"plan": "PLAN.md"}):
            self.assertEqual(w._context(xt, args)[2], "PLAN")
        with unittest.mock.patch.object(xt, "read_state", return_value=None), contextlib.redirect_stderr(io.StringIO()):
            self.assertIsNone(w._context(xt, args))  # PLAN mặc định không có trong repo tạm


class MainCapTest(unittest.TestCase):
    """Lô F delta 2026-12-07 (T-5323): trần worker đọc ở nhánh chính của remote VỪA fetch, không qua `progress_base_ref`
    — `XT_PROGRESS_BASE=HEAD`, `origin/HEAD` lệch sang nhánh làm việc hay ref theo dõi chưa fetch từng trả trần của nhánh
    làm việc (worker tự nới trần)."""

    TIGHT = "worker_max_parallel: 1\nworker_budget_usd: 5\nworker_max_turns: 3\n"

    def git(self, cwd: Path, *args: str) -> str:
        cfg = ("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null")
        return subprocess.run(["git", *cfg, "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout

    def setUp(self) -> None:
        self.enterContext(isolated_git_environment())
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-cap-")))
        self.origin, self.clone = tmp / "origin", tmp / "clone"
        self.origin.mkdir()
        self.git(self.origin, "init", "-q", "-b", "main")
        (self.origin / "xt.yaml").write_text("worker_max_parallel: 2\nworker_budget_usd: 50\nworker_max_turns: 3\n")
        self.git(self.origin, "add", "-A")
        self.git(self.origin, "commit", "-qm", "base")
        self.git(tmp, "clone", "-q", str(self.origin), str(self.clone))
        self.git(self.clone, "checkout", "-qb", "xt/PLAN/T-1/r1")
        (self.clone / "xt.yaml").write_text("worker_max_parallel: 9\nworker_budget_usd: 500\nworker_max_turns: 3\n")
        self.git(self.clone, "commit", "-qam", "nới trần")
        self.git(self.clone, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/heads/xt/PLAN/T-1/r1")  # lệch
        (self.origin / "xt.yaml").write_text(self.TIGHT)  # chủ siết sau khi clone: phiên chưa fetch
        self.git(self.origin, "commit", "-qam", "siết")

    def cap(self) -> dict:
        return w.limits(REAL_COMMITTED_KEYS(xt, self.clone))[0]

    def test_cap_comes_from_freshly_fetched_main_whatever_the_env(self) -> None:
        want = {"worker_max_parallel": 1, "worker_budget_usd": 5.0, "worker_max_turns": 3}
        for env in ({"XT_PROGRESS_BASE": "HEAD"}, {"XT_PROGRESS_BASE": "xt/PLAN/T-1/r1"}, {"XT_PROGRESS_BASE": ""}, {}):
            with self.subTest(env=env), unittest.mock.patch.dict(os.environ, env):
                self.assertEqual(self.cap(), want)

    def test_master_only_remote_and_fetch_failure(self) -> None:
        self.git(self.origin, "branch", "-m", "main", "master")
        self.assertEqual(self.cap()["worker_max_parallel"], 1)  # remote chỉ có master
        self.git(self.origin, "rm", "-q", "xt.yaml")
        self.git(self.origin, "commit", "-qm", "bỏ xt.yaml")
        why: list[str] = []
        self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.clone, why))  # nhánh chính vắng tệp
        self.assertEqual(
            (why[0].startswith("fetch origin/main: "), why[1:]), (True, ["origin/master không có xt.yaml"])
        )
        self.git(self.clone, "remote", "set-url", "origin", str(self.origin.parent / "gone"))
        why.clear()
        self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.clone, why))  # không fetch được → không đọc trần cũ
        self.assertEqual([w.split(":")[0] for w in why], ["fetch origin/main"])  # không đọc được remote: không lùi
        self.git(self.clone, "remote", "set-url", "origin", str(self.origin))
        self.git(self.origin, "branch", "-m", "master", "trunk")
        why.clear()
        self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.clone, why))  # remote không có cả main lẫn master
        self.assertEqual([w.split(":")[0] for w in why], ["fetch origin/main", "fetch origin/master"])

    def with_master(self) -> None:
        """Remote có cả `main` (trần chặt) và `master` (trần lỏng hơn, bản cũ)."""
        self.git(self.origin, "branch", "master", "HEAD~1")
        (self.origin / "xt.yaml").write_text("worker_max_parallel: 1\nworker_budget_usd: 4\nworker_max_turns: 3\n")
        self.git(self.origin, "commit", "-qam", "siết thêm")

    def test_stale_ref_lock_does_not_fall_back_to_master(self) -> None:
        """AUD-HAR-862: khoá `refs/remotes/origin/main.lock` sót sau một fetch bị giết làm fetch `main` lỗi — remote VẪN có
        `main`, không được đọc trần lỏng của `master`."""
        self.with_master()
        lock = self.clone / ".git" / "refs" / "remotes" / "origin" / "main.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("")
        why: list[str] = []
        self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.clone, why))
        self.assertEqual([w.split(":")[0] for w in why], ["fetch origin/main"])
        lock.unlink()
        self.assertEqual(self.cap()["worker_budget_usd"], 4.0)  # gỡ khoá: đọc lại nhánh chính thật

    def fake_git(self, fetch_main: str, probe: int) -> tuple[list[dict[str, str]], object]:
        """`_git` của xt với fetch `main` lỗi `fetch_main` và `ls-remote` trả `probe`; lệnh khác chạy thật. Ghi env của
        từng lần fetch/ls-remote."""
        real, envs = xt._git, []

        def fake(cwd: Path, *args: str, env: dict[str, str] | None = None, stdin: str | None = None) -> object:
            if args[0] in ("fetch", "ls-remote"):
                envs.append(dict(env or {}))
            if args[0] == "fetch" and args[-1].startswith("+refs/heads/main:"):
                return subprocess.CompletedProcess(args, 128, "", fetch_main)
            if args[0] == "ls-remote":
                return subprocess.CompletedProcess(args, probe, "", "")
            return real(cwd, *args, env=env, stdin=stdin)

        return envs, fake

    def test_network_error_reads_no_cap_and_missing_main_falls_back(self) -> None:
        """AUD-HAR-862: lỗi mạng (ls-remote cũng lỗi, 128) → None; ls-remote trả 2 (remote đọc được, không có `main`) →
        lùi sang `master`. Fetch chạy không người: `GIT_TERMINAL_PROMPT=0`, ssh batch (AUD-HAR-867)."""
        # `setUp` đã `isolated_git_environment()` (bỏ mọi `GIT_*`): lệnh ssh riêng của máy không làm đỏ phép so env.
        self.with_master()
        envs, fake = self.fake_git(
            "fatal: unable to access 'https://git.example/o/r.git/': Could not resolve host", 128
        )
        why: list[str] = []
        with unittest.mock.patch.object(xt, "_git", side_effect=fake):
            self.assertIsNone(REAL_COMMITTED_KEYS(xt, self.clone, why))
        self.assertEqual(len(why), 1)
        self.assertIn("Could not resolve host", why[0])
        self.assertEqual(
            [(e["GIT_TERMINAL_PROMPT"], e["GIT_SSH_COMMAND"]) for e in envs], [("0", "ssh -o BatchMode=yes")] * 2
        )
        envs, fake = self.fake_git("fatal: lỗi đã dịch", 2)
        with (
            unittest.mock.patch.object(xt, "_git", side_effect=fake),
            unittest.mock.patch.dict(os.environ, {"GIT_SSH_COMMAND": "ssh -i ~/.ssh/k"}),
        ):
            got = REAL_COMMITTED_KEYS(xt, self.clone)
        self.assertEqual(w.limits(got)[0]["worker_max_parallel"], 2)  # trần của master
        self.assertEqual({e["GIT_SSH_COMMAND"] for e in envs}, {"ssh -i ~/.ssh/k"})  # đã đặt thì giữ nguyên

    def test_project_in_a_subdirectory_reads_its_own_xt_yaml(self) -> None:
        """AUD-HAR-866: monorepo (`apps/web`) — trần đọc từ `xt.yaml` của dự án, không phải ở gốc repo."""
        web = self.origin / "apps" / "web"
        web.mkdir(parents=True)
        (self.origin / "xt.yaml").unlink()
        (web / "xt.yaml").write_text(self.TIGHT)
        self.git(self.origin, "add", "-A")
        self.git(self.origin, "commit", "-qm", "dời vào apps/web")
        (self.clone / "apps" / "web").mkdir(parents=True)
        why: list[str] = []
        got = REAL_COMMITTED_KEYS(xt, self.clone / "apps" / "web", why)
        self.assertEqual((w.limits(got)[0]["worker_max_parallel"], why), (1, []))

    def test_local_branch_named_like_the_tracking_ref_does_not_shadow_it(self) -> None:
        """Review T-5323 🟢: đọc `refs/remotes/origin/main:xt.yaml` bằng tên đầy đủ — nhánh cục bộ `origin/main` (git ưu tiên
        `refs/heads/` hơn `refs/remotes/` khi giải tên tắt) mang trần nới không che được nhánh chính."""
        self.git(self.clone, "branch", "origin/main", "HEAD")  # HEAD = nhánh làm việc đã nới trần
        self.assertEqual(self.git(self.clone, "show", "origin/main:xt.yaml").count("worker_max_parallel: 9"), 1)
        self.assertEqual(self.cap()["worker_max_parallel"], 1)

    def test_next_names_the_refs_it_tried(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "PLAN.md").write_text(PLAN, encoding="utf-8")

        def failed(_core, _base, why=None):
            why.append("fetch origin/main: mất mạng")
            return None

        err = io.StringIO()
        with (
            unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(tmp)}),
            unittest.mock.patch.object(w, "committed_keys", side_effect=failed),
            contextlib.redirect_stderr(err),
        ):
            self.assertEqual(w.cmd_next(xt, argparse.Namespace(plan="PLAN.md", json=False), FakeRemote()), 2)
        self.assertIn("đã thử origin/main, origin/master (fetch origin/main: mất mạng)", err.getvalue())


class GhRemoteTest(unittest.TestCase):
    def run_gh(self, code: int, stderr: str = "") -> str:
        done = subprocess.CompletedProcess([], code, "", stderr)
        with unittest.mock.patch.object(subprocess, "run", return_value=done):
            return w.GhRemote(xt).create_ref("refs/heads/xt/p/T-1/r1", "a" * 40)

    def test_create_ref_maps_http_outcomes(self) -> None:
        self.assertEqual(self.run_gh(0), w.CREATED)
        self.assertEqual(self.run_gh(1, "gh: Reference already exists (HTTP 422)"), w.EXISTS)
        self.assertEqual(self.run_gh(1, "HTTP 422 something else"), w.FAILED)
        self.assertEqual(self.run_gh(1, "HTTP 500"), w.FAILED)

    def test_ahead_with_malformed_compare_keeps_the_count_only(self) -> None:
        """AUD-HAR-844: compare trả phần tử lạ → không biết giờ/thông điệp, không ném `AttributeError`."""
        for commits in ([1, 2], ["x", "y"], [{"commit": 5}, {}], [{"commit": {"committer": 7}}, None]):
            with self.subTest(commits=commits):
                got = {"ahead_by": 2, "commits": commits}
                with unittest.mock.patch.object(xt, "_gh_one", return_value=got):
                    self.assertEqual(w.GhRemote(xt).ahead("a" * 40, "b" * 40), (2, None, None))
        one = {"ahead_by": 1, "commits": [{"commit": {"committer": 7, "message": "m"}}]}
        with unittest.mock.patch.object(xt, "_gh_one", return_value=one):
            self.assertEqual(w.GhRemote(xt).ahead("a" * 40, "b" * 40), (1, None, None))

    def test_create_ref_network_errors_are_failed(self) -> None:
        for exc in (OSError("không có gh"), subprocess.TimeoutExpired("gh", 1)):
            with unittest.mock.patch.object(subprocess, "run", side_effect=exc):
                self.assertEqual(w.GhRemote(xt).create_ref("n", "s"), w.FAILED)

    def claim_gh(self, code: int, stdout: str, tree: object = None) -> tuple[str | None, list[str]]:
        done = subprocess.CompletedProcess([], code, stdout, "")
        base = {"tree": {"sha": "d" * 40} if tree is None else tree}
        with (
            unittest.mock.patch.object(xt, "_gh_one", return_value=base) as read,
            unittest.mock.patch.object(subprocess, "run", return_value=done) as run,
        ):
            got = w.GhRemote(xt).create_claim("a" * 40, "nhận\n\nXt-Claimed-At: 2026-12-04T12:00:00Z")
        read.assert_called_once_with("repos/{owner}/{repo}/git/commits/" + "a" * 40)
        return got, run.call_args[0][0] if run.called else []

    def test_create_claim_posts_an_empty_commit_on_the_base(self) -> None:
        got, cmd = self.claim_gh(0, json.dumps({"sha": "e" * 40}))
        self.assertEqual(got, "e" * 40)
        self.assertEqual(cmd[:5], ["gh", "api", "-X", "POST", "repos/{owner}/{repo}/git/commits"])
        fields = cmd[6::2]
        self.assertEqual(set(cmd[5::2]), {"-f"})
        self.assertEqual(fields[1:], ["tree=" + "d" * 40, "parents[]=" + "a" * 40])  # cùng cây với cha: commit rỗng
        self.assertTrue(fields[0].startswith("message=nhận\n"))

    def test_create_claim_failures_are_none(self) -> None:
        for code, out in (
            (1, ""),
            (0, "không phải JSON"),
            (0, "[]"),
            (0, "{}"),
            (0, '{"sha": 5}'),
            (0, '{"sha": "x"}'),
        ):
            with self.subTest(code=code, out=out):
                self.assertIsNone(self.claim_gh(code, out)[0])
        for tree in ("x", {}, {"sha": 5}):
            with self.subTest(tree=tree):
                self.assertEqual(self.claim_gh(0, "", tree), (None, []))  # không biết cây thì không tạo commit
        for exc in (xt.PrInputError("mạng"), ValueError("JSON")):
            with unittest.mock.patch.object(xt, "_gh_one", side_effect=exc):
                self.assertIsNone(w.GhRemote(xt).create_claim("a" * 40, "m"))
        with (
            unittest.mock.patch.object(xt, "_gh_one", return_value={"tree": {"sha": "d" * 40}}),
            unittest.mock.patch.object(subprocess, "run", side_effect=OSError("không có gh")),
        ):
            self.assertIsNone(w.GhRemote(xt).create_claim("a" * 40, "m"))

    def test_refs_flatten_pages_and_ahead_reads_compare(self) -> None:
        pages = [[{"ref": "a"}, "rác"], {"x": 1}, [{"ref": "b"}]]
        with unittest.mock.patch.object(xt, "_gh_api", return_value=pages):
            self.assertEqual(w.GhRemote(xt).refs("PLAN"), [{"ref": "a"}, {"ref": "b"}])
        compare = {
            "ahead_by": 2,
            "commits": [{"commit": {"committer": {"date": "d1"}}}, {"commit": {"committer": {"date": "d2"}}}],
        }
        with unittest.mock.patch.object(xt, "_gh_one", return_value=compare):
            self.assertEqual(w.GhRemote(xt).ahead("m", "s"), (2, "d2", None))
        with unittest.mock.patch.object(xt, "_gh_one", return_value={}):
            self.assertEqual(w.GhRemote(xt).ahead("m", "s"), (0, None, None))
        weird = {"ahead_by": "2", "commits": [{"commit": {"committer": {"date": 5}, "message": 7}}]}
        with unittest.mock.patch.object(xt, "_gh_one", return_value=weird):
            self.assertEqual(w.GhRemote(xt).ahead("m", "s"), (0, None, None))

    def test_ahead_reads_first_commit_message_only_when_compare_is_complete(self) -> None:
        """Compare trả commit cũ trước, tối đa 250: thiếu commit đầu (ahead_by > số đã trả) thì không đoán."""
        commits = [
            {"commit": {"committer": {"date": "d1"}, "message": "đầu\n\nXt-Claimed-At: 2026-12-01T00:00:00Z"}},
            {"commit": {"committer": {"date": "d2"}, "message": "sau"}},
        ]
        with unittest.mock.patch.object(xt, "_gh_one", return_value={"ahead_by": 2, "commits": commits}):
            self.assertEqual(w.GhRemote(xt).ahead("m", "s")[2], commits[0]["commit"]["message"])
        with unittest.mock.patch.object(xt, "_gh_one", return_value={"ahead_by": 300, "commits": commits}):
            self.assertEqual(w.GhRemote(xt).ahead("m", "s"), (300, "d2", None))

    def test_bad_claim_line_of_the_newest_round_does_not_fall_back(self) -> None:
        """AUD-HAR-865: lượt r2 chỉ có dòng `Xt-Claimed-At` hỏng → dừng ở r2, giờ nhận None; không in giờ của r1."""
        r2 = "r2\n\nXt-Claimed-At: 2026-12-04 9h"
        commits = [
            {"commit": {"committer": {"date": "d1"}, "message": "r1\n\nXt-Claimed-At: 2026-12-01T00:00:00Z"}},
            {"commit": {"committer": {"date": "d2"}, "message": r2}},
            {"commit": {"committer": {"date": "d3"}, "message": "sau, không trailer"}},
        ]
        with unittest.mock.patch.object(xt, "_gh_one", return_value={"ahead_by": 3, "commits": commits}):
            got = w.GhRemote(xt).ahead("m", "s")
        self.assertEqual(got, (3, "d3", r2))
        self.assertIsNone(w.claimed_at(got[2]))


class ParserTest(unittest.TestCase):
    def test_worker_subcommands_are_registered(self) -> None:
        parser = xt.build_parser()
        for sub in ("next", "status"):
            args = parser.parse_args(["worker", sub, "--json", "--plan", "P.md"])
            self.assertEqual((args.worker_cmd, args.json, args.plan), (sub, True, "P.md"))

    def test_limit_keys_are_human_only_in_xt_py(self) -> None:
        for key in w.LIMIT_KEYS:
            self.assertIn(key, xt.HARD_GATED_KEYS)


if __name__ == "__main__":
    unittest.main()
