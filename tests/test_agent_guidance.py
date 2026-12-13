"""T-5425: rút gọn một nhóm hướng dẫn trùng chỉ khi máy đã kiểm tương đương và có số paired cùng acceptance.

Nhóm xét: luật ghi công AI (`LOOP-HARNESS-027`, nhà ở `harness-files.md`) lặp ở `AGENTS.md` §3 và
`framework/templates/AGENTS.md` §3. Test ghim (1) văn bản còn nguyên khi kết luận là "giữ", (2) phần máy cưỡng chế
(guard chặn commit/PR, in lý do và cách sửa; repo không khai `forbid` thì cho qua), (3) phần máy KHÔNG cưỡng chế (nội
dung tệp) — lý do văn bản phải ở lại, (4) bộ chạy paired (T-5510) chưa có biến hướng dẫn nên không có số, (5) số đếm
tĩnh trong `docs/ops/AGENT-EVAL-SUMMARY.md` khớp văn bản hiện tại."""

from __future__ import annotations

import concurrent.futures
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SUMMARY = ROOT / "docs" / "ops" / "AGENT-EVAL-SUMMARY.md"
BYTES_PER_TOKEN = 4  # quy ước đếm tĩnh của repo (`xt_eng/retrieval_eval.BYTES_PER_TOKEN`)

# Đoạn sẽ bị cắt nếu rút gọn (ứng viên). Đổi văn bản → cập nhật cả bảng đếm tĩnh trong SUMMARY.
SPANS: dict[str, tuple[Path, str]] = {
    "AGENTS.md §3": (
        ROOT / "AGENTS.md",
        "Không tên model/URL phiên AI trong artefact đẩy lên repo** — cưỡng chế bởi guard ở commit/PR "
        "(`ai_attribution`, `LOOP-HARNESS-027`); nội dung file do review.",
    ),
    "framework/templates/AGENTS.md §3": (
        ROOT / "framework" / "templates" / "AGENTS.md",
        " (`ai_attribution` → guard chặn commit/PR ghi tên model/URL phiên)",
    ),
}
ATTRIBUTION = "Claude-Session: https://claude.ai/code/session_x"


def tokens(text: str) -> int:
    return -(-len(text.encode("utf-8")) // BYTES_PER_TOKEN)


def load_guard() -> Any:
    sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
    import guard

    return guard


class GroupTextTest(unittest.TestCase):
    """Kết luận "giữ": đoạn trùng còn nguyên và nhà của luật vẫn là mục checklist có ID."""

    def test_spans_kept(self) -> None:
        for name, (path, span) in SPANS.items():
            with self.subTest(name):
                self.assertIn(span, path.read_text(encoding="utf-8"))

    def test_home_checklist_id_present(self) -> None:
        home = (ROOT / "framework" / "11-autonomous-loop" / "harness-files.md").read_text(encoding="utf-8")
        self.assertRegex(home, r"- \[ \] `LOOP-HARNESS-027` \*\*MAY\*\*")


class MachineEquivalenceTest(unittest.TestCase):
    """Phần guard cưỡng chế (lý do + cách sửa) và phần không cưỡng chế (nội dung tệp)."""

    g: Any

    @classmethod
    def setUpClass(cls) -> None:
        cls.g = load_guard()

    def repo(self, xt: str) -> str:
        d = tempfile.mkdtemp(prefix="xt-5425-")
        self.addCleanup(shutil.rmtree, d, True)
        Path(d, "xt.yaml").write_text(f'lint: ""\n{xt}', encoding="utf-8")
        return d

    def decide(self, cmd: str, d: str) -> dict[str, Any]:
        with mock.patch.dict(os.environ, {"XT_GUARD_POLICY": ""}):
            out: dict[str, Any] = self.g.apply_policy(self.g.bash_decision(cmd, d, d))
        return out

    def test_forbid_denies_commit_and_pr_with_reason_and_fix(self) -> None:
        d = self.repo("ai_attribution: forbid\n")
        for cmd in (
            f'git commit -m "fix: a" -m "{ATTRIBUTION}"',
            f"gh pr create --draft --title 'fix: a' --body '{ATTRIBUTION}'",
        ):
            with self.subTest(cmd):
                out = self.decide(cmd, d)
                self.assertEqual(out["decision"], "deny")
                reason = str(out["reason"])
                self.assertIn("LOOP-HARNESS-027", reason)  # lý do: ID luật
                self.assertIn("ai_attribution: forbid", reason)  # lý do: cấu hình nào bật
                self.assertIn("chạy lại", reason)  # cách sửa

    def test_without_forbid_commit_allowed(self) -> None:
        d = self.repo("")
        self.assertNotEqual(self.decide(f'git commit -m "fix: a" -m "{ATTRIBUTION}"', d)["decision"], "deny")

    def test_clean_commit_allowed_under_forbid(self) -> None:
        d = self.repo("ai_attribution: forbid\n")
        self.assertNotEqual(self.decide('git commit -m "fix: a"', d)["decision"], "deny")

    def test_file_content_not_machine_checked(self) -> None:
        """Khoảng hở: ghi tên model/URL phiên vào TỆP không bị guard chặn → văn bản "nội dung file do review" phải ở."""
        d = self.repo("ai_attribution: forbid\n")
        path = str(Path(d, "NOTES.md"))
        decision, _ = self.g.edit_decision(path, d, {"file_path": path, "content": ATTRIBUTION})
        self.assertNotEqual(decision, "deny")

    def test_concurrent_decisions_stable(self) -> None:
        d = self.repo("ai_attribution: forbid\n")
        cmd = f'git commit -m "fix: a" -m "{ATTRIBUTION}"'
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            got = list(pool.map(lambda _: self.decide(cmd, d)["decision"], range(16)))
        self.assertEqual(set(got), {"deny"})


class PairedBenchTest(unittest.TestCase):
    """Bộ chạy paired (T-5510) chưa có biến hướng dẫn và còn khoá chạy thật → không có số để rút gọn."""

    def test_no_guidance_variant_and_real_run_locked(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        from xt_eng import paired_bench as pb

        keys = {k for k, _, _ in pb.VARIANTS}
        msg = "bộ chạy đã có biến hướng dẫn: chạy lại đánh giá T-5425 và cập nhật AGENT-EVAL-SUMMARY"
        self.assertFalse(keys & {"guidance", "agents"}, msg)
        self.assertIn("D-802", pb.REAL_RUN)


class SummaryTest(unittest.TestCase):
    """`docs/ops/AGENT-EVAL-SUMMARY.md`: kết luận, bằng chứng và số đếm tĩnh khớp văn bản hiện tại."""

    text: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SUMMARY.read_text(encoding="utf-8")

    def test_conclusion_and_evidence_ids(self) -> None:
        self.assertIn("Kết luận: **giữ**", self.text)
        for ref in ("T-5425", "LOOP-HARNESS-027", "LOOP-STOP-031", "D-802", "D-804", "D-811", "chưa đủ dữ kiện"):
            with self.subTest(ref):
                self.assertIn(ref, self.text)

    def test_static_counts_match_spans(self) -> None:
        total_b = total_t = 0
        for name, (_, span) in SPANS.items():
            b, t = len(span.encode("utf-8")), tokens(span)
            total_b, total_t = total_b + b, total_t + t
            with self.subTest(name):
                self.assertRegex(self.text, rf"\| {re.escape(name)} \| {b} \| {t} \|")
        self.assertRegex(self.text, rf"\| Tổng \| {total_b} \| {total_t} \|")

    def test_tokens_rounds_up(self) -> None:
        self.assertEqual((tokens(""), tokens("a"), tokens("abcd"), tokens("ă")), (0, 1, 1, 1))


if __name__ == "__main__":
    unittest.main()
