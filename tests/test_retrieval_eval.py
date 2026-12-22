"""T-5512 (XCE P0): bộ chấm truy xuất mã ngoại tuyến — repo git tổng hợp dựng trong thư mục tạm, không gọi mạng hay mô hình.
Kiểm: block và khoảng byte/dòng (Unicode, CRLF, decorator, async, lớp lồng, binary, tệp lỗi, symlink), chọn task tất định
theo lớp, nhóm và tập, nhãn any/full từ diff và caller/test, bộ truy xuất A0/A1 không đọc nhãn, chấm có tử/mẫu (mẫu số 0
→ `chưa đo`), kiểm bắt lộ diff tương lai, tệp đổi tên, task thiếu nhãn, nhãn trỏ ra ngoài snapshot; không in đường dẫn
tuyệt đối; chạy hai lần cho cùng kết quả."""

from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, cast
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from xt_context import blocks as bk
from xt_context import index as ix
from xt_context import pack
from xt_eng import retrieval_core as rv
from xt_eng import retrieval_eval
from xt_eng import retrieval_report as rr

Doc = dict[str, Any]
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00",
    "GIT_CONFIG_NOSYSTEM": "1",
}
ALL = {"fix": 99, "review": 99, "ci": 99}
PROP_PY = (
    "class Thing:\n    @property\n    def value(self):\n        return self._v\n\n"
    "    @value.setter\n    def value(self, new):\n        self._v = new\n"
)
PLAN = """# PLAN

## Lát
- [ ] `T-0001` Sửa `alpha` và `beta` trong a (files: scripts/a.py, scripts/bin.py, docs/x.md) — Gate: `python3 -m unittest`
- [ ] `T-0002` Việc hai (files: scripts/a.py) — Gate: `true`
- [ ] `T-0003` Việc ba — Gate: `true`
"""
A_PY = '''"""Mô-đun mẫu: chú thích tiếng Việt có dấu."""
import os

LIMIT = 3


def alpha(x):
    return beta(x) + LIMIT


def beta(x):
    y = x
    return y * 2


@decorate
@other(
    1,
)
def gamma():
    v = 1
    return os.sep


class Kls(Base):
    attr = 1

    def method(self):
        return alpha(1)

    async def run_async(self):
        return self.method()

    class Inner:
        def deep(self):
            return 0
'''
B_PY = """from a import alpha, beta


def use_alpha():
    return alpha(2)


def u1():
    return beta(1)


def u2():
    return beta(2)


def u3():
    return beta(3)


def u4():
    return beta(4)
"""
CRLF_PY = "def café():\r\n    return 'é'\r\n\r\n\r\ndef zeta():\r\n    return café()\r\n"
TEST_PY = """import unittest

from a import beta


class ATest(unittest.TestCase):
    def test_beta(self):
        self.assertEqual(beta(1), 2)
"""


def git(cwd: Path, *args: str) -> str:
    base = ("git", "-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false")
    done = subprocess.run([*base, *args], cwd=cwd, env=ENV, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def write(root: Path, rel: str, text: str | bytes) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_bytes(text.encode("utf-8"))


def commit(root: Path, msg: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", msg)
    return git(root, "rev-parse", "HEAD")


def replace(root: Path, rel: str, old: str, new: str) -> None:
    text = (root / rel).read_bytes().decode("utf-8")
    assert old in text, (rel, old)
    write(root, rel, text.replace(old, new, 1))


def build_repo(root: Path) -> dict[str, str]:
    git(root, "init", "-q", "-b", "main")
    files: dict[str, str | bytes] = {
        "docs/autopilot/PLAN.md": PLAN,
        "docs/tool.py": "x = 1\n",
        "scripts/a.py": A_PY,
        "scripts/b.py": B_PY,
        "scripts/c.py": "def big():\n    return 0\n",
        "scripts/crlf.py": CRLF_PY,
        "scripts/bin.py": b"\0\x01binary",
        "scripts/bad.py": "def (:\n",
        "scripts/lonecr.py": b"x = 1\rprint(x)\n",
        "scripts/latin.py": b"x = '\xe9'\n",
        "scripts/my_secret.py": "K = 1\n",
        "tests/test_a.py": TEST_PY,
    }
    for rel, text in files.items():
        write(root, rel, text)
    os.symlink("/etc/hosts", root / "scripts" / "link.py")
    sha = {"c0": commit(root, "chore: khởi tạo")}
    replace(root, "docs/autopilot/PLAN.md", "- [ ] `T-0001`", "- [x] `T-0001`")
    replace(root, "scripts/a.py", "    return beta(x) + LIMIT", "    return beta(x) + LIMIT + 1")
    replace(root, "scripts/a.py", "    y = x\n", "    y = x + 0\n")
    replace(root, "tests/test_a.py", "beta(1), 2)", "beta(1), 2, 'thông điệp')")
    sha["fix"] = commit(root, "feat(a): sửa alpha (T-0001)")
    replace(root, "scripts/a.py", "        return alpha(1)", "        return alpha(1) * 2")
    current = (root / "tests/test_a.py").read_text(encoding="utf-8")
    write(root, "tests/test_a.py", current + "\n    def test_method(self):\n        self.assertTrue(True)\n")
    write(root, "scripts/new_mod.py", "def fresh():\n    return 1\n")
    sha["ci"] = commit(root, "fix(a): method nhân đôi")
    replace(root, "scripts/crlf.py", "    return café()\r\n", "    return café() + 'x'\r\n")
    replace(root, "scripts/a.py", "    v = 1\n", "    v = 1\n    w = 2\n")
    replace(root, "scripts/a.py", "LIMIT = 3", "LIMIT = 4")
    write(root, "docs/tool.py", "x = 2\n")
    sha["review"] = commit(root, "fix(crlf): zeta nối chuỗi")
    git(root, "mv", "scripts/b.py", "scripts/b2.py")
    replace(root, "scripts/b2.py", "    return alpha(2)", "    return alpha(3)")
    sha["rename"] = commit(root, "refactor(b): đổi tên b thành b2")
    replace(root, "scripts/a.py", "import os\n", "import os\nimport sys\n")
    sha["module"] = commit(root, "chore(a): thêm import")
    replace(root, "docs/autopilot/PLAN.md", "- [ ] `T-0002`", "- [x] `T-0002`")
    replace(root, "docs/autopilot/PLAN.md", "- [ ] `T-0003`", "- [x] `T-0003`")
    replace(root, "scripts/c.py", "    return 0", "    return 1")
    sha["two"] = commit(root, "feat(c): hai task")
    replace(root, "docs/autopilot/PLAN.md", "## Lát\n", "## Lát\n- [x] `T-0009` Mới thêm và tick cùng lúc\n")
    replace(root, "scripts/c.py", "    return 1", "    return 2")
    sha["late"] = commit(root, "feat(c): task mới")
    replace(root, "scripts/c.py", "    return 2", "    return 2\n" + "    x = 0\n" * (rv.MAX_CHANGED + 5))
    sha["big"] = commit(root, "feat(c): diff lớn")
    git(root, "checkout", "-q", "-b", "side")
    replace(root, "scripts/c.py", "def big():", "def big():  # nhánh")
    commit(root, "feat(c): nhánh phụ")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge: nhánh phụ", "side")
    sha["head"] = git(root, "rev-parse", "HEAD")
    return sha


class RepoCase(unittest.TestCase):
    tmp: tempfile.TemporaryDirectory[str]
    root: Path
    sha: dict[str, str]
    tasks: Doc
    labels: Doc

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory(prefix="xt-xce-test-")
        cls.root = Path(cls.tmp.name)
        cls.sha = build_repo(cls.root)
        built = rv.build_manifest(rv.Repo(cls.root), "HEAD", quota=ALL)
        assert built is not None
        cls.tasks, cls.labels = built

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def by_change(self, key: str) -> tuple[Doc, Doc]:
        entry = next(e for e in self.labels["labels"] if e["change"] == self.sha[key])
        task = next(t for t in self.tasks["tasks"] if t["id"] == entry["id"])
        return task, entry

    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = retrieval_eval.main(["--project", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()


class BlockTest(unittest.TestCase):
    def test_blocks_spans_decorators_nested_async(self) -> None:
        data = A_PY.encode("utf-8")
        blocks = {b.symbol: b for b in rv.parse_blocks("scripts/a.py", data)}
        self.assertEqual(
            list(blocks),
            ["alpha", "beta", "gamma", "Kls", "Kls.method", "Kls.run_async", "Kls.Inner"] + ["Kls.Inner.deep"],
        )
        g = blocks["gamma"]
        self.assertTrue(data[g.start : g.end].startswith(b"@decorate\n"))
        self.assertTrue(data[g.start : g.head].endswith(b"def gamma():\n"))
        self.assertEqual((g.line0, g.line, g.line1), (16, 20, 22))
        self.assertEqual(blocks["Kls.run_async"].kind, "async")
        self.assertEqual(blocks["Kls"].kind, "class")
        lines = data.split(b"\n")
        m = blocks["Kls.method"]
        self.assertEqual(data[m.start : m.end], b"\n".join(lines[m.line0 - 1 : m.line1]) + b"\n")
        self.assertEqual(blocks["Kls.method"].key, "scripts/a.py::Kls.method")

    def test_unicode_crlf_and_last_line_without_newline(self) -> None:
        data = CRLF_PY.encode("utf-8")
        z = {b.symbol: b for b in rv.parse_blocks("s.py", data)}
        self.assertEqual(data[z["café"].start : z["café"].end], "def café():\r\n    return 'é'\r\n".encode())
        self.assertTrue(data[z["zeta"].start : z["zeta"].end].endswith(b"\r\n"))
        tail = rv.parse_blocks("t.py", "x = 1\ndef f():\n    return 'ý'".encode())
        self.assertEqual(tail[0].end, len("x = 1\ndef f():\n    return 'ý'".encode()))
        self.assertEqual(tail[0].start, 6)

    def test_empty_broken_and_text_check(self) -> None:
        self.assertEqual(rv.parse_blocks("e.py", b""), [])
        self.assertEqual(bk.line_ends(b""), [0])
        self.assertEqual(bk.line_ends(b"a\n"), [2])
        self.assertEqual(rv.parse_blocks("bad.py", b"def (:\n"), [])
        self.assertEqual(rv.parse_blocks("nul.py", b"x = 1\0"), [])
        for bad in (b"\0", b"a\rb", b"\xe9"):
            self.assertFalse(rv.source_ok(bad))
        self.assertTrue(rv.source_ok("a\r\nb ý".encode()))

    def test_innermost_insertion_and_names(self) -> None:
        blocks = rv.parse_blocks("a.py", A_PY.encode("utf-8"))
        found, miss = rv.changed_blocks(blocks, [(8, 1), (4, 1), (21, 0), (13, 0), (0, 0), (25, 1)])
        self.assertEqual(sorted(b.symbol for b in found), ["Kls", "alpha", "gamma"])
        self.assertEqual(miss, 3)  # dòng cấp tệp, chèn sau dòng cuối của beta, chèn ở đầu tệp
        names = {b.symbol: rv.own_names(b) for b in blocks}
        self.assertIn("beta", names["alpha"])
        self.assertNotIn("v", names["gamma"])  # chỉ gán (Store), không đọc: không phải tham chiếu
        self.assertIn("sep", names["gamma"])
        self.assertIn("Base", names["Kls"])
        self.assertNotIn("alpha", names["Kls"])  # thân method thuộc block method

    def test_eligible_paths(self) -> None:
        self.assertTrue(rv.eligible("100644", "blob", "scripts/x.py"))
        for mode, kind, path in (
            ("120000", "blob", "scripts/l.py"),
            ("160000", "commit", "scripts/m.py"),
            ("100644", "blob", "docs/x.py"),
            ("100644", "blob", "scripts/x.md"),
            ("100644", "blob", "scripts/../x.py"),
            ("100644", "blob", "/scripts/x.py"),
            ("100755", "blob", "scripts/db_password.py"),
        ):
            self.assertFalse(rv.eligible(mode, kind, path), path)


class ParseTest(unittest.TestCase):
    def test_log_and_diff_parsers_ignore_stray_lines(self) -> None:
        self.assertEqual(rv.parse_log("@@S lạc\nM\tx.py\n"), [])
        log = rv.parse_log(
            "@@C " + "a" * 40 + " " + "b" * 40 + "\n@@S tiêu đề\n\nM\tscripts/x.py\nR100\told.py\tnew.py\n"
        )
        self.assertEqual((log[0].subject, log[0].files), ("tiêu đề", [("M", "scripts/x.py"), ("R", "new.py")]))
        self.assertEqual(rv.parse_diff("rác\n"), [])
        diff = rv.parse_diff(
            "diff --git a/o.py b/n.py\nsimilarity index 90%\nrename from o.py\nrename to n.py\nindex 1..2 100644\n"
            "--- a/o.py\n+++ b/n.py\n@@ -3 +3,2 @@\n-x\n+y\n+z\n\\ No newline at end of file\n"
            "diff --git a/d b/d\nnew file mode 100644\n--- /dev/null\n+++ b/d\t\n@@ -0,0 +1 @@\n+a\n"
        )
        self.assertEqual((diff[0].old, diff[0].new, diff[0].old_ranges, diff[0].changed), ("o.py", "n.py", [(3, 1)], 3))
        self.assertEqual((diff[1].old, diff[1].new, diff[1].old_ranges), (None, "d", [(0, 0)]))

    def test_batch_reader_handles_missing_tree_and_truncated(self) -> None:
        self.assertEqual(rv._batch(b"", 1), [None])
        out = b"x missing\n" + b"t tree 3\nabc\n" + b"o blob 2\nhi\n"
        self.assertEqual(rv._batch(out, 3), [None, None, b"hi"])
        self.assertEqual(
            rv._tree(b"100644 blob abc\tscripts/a.py\x00120000 blob def\tscripts/l.py\x00"), {"scripts/a.py": "abc"}
        )

    def test_tokens_and_query_text(self) -> None:
        self.assertEqual(
            rv.query_tokens("Sửa `symbols_for` của cmdContext trong tests và XMLParser"),
            sorted({"symbols_for", "symbols", "cmdcontext", "cmd", "context", "xmlparser", "xml", "parser"}),
        )
        self.assertEqual(rv.query_tokens(""), [])
        self.assertEqual(rv.tokens(0), 0)
        self.assertEqual(rv.tokens(5), 2)


class ManifestTest(RepoCase):
    def test_classes_queries_and_rejections(self) -> None:
        sel = self.labels["selection"]
        self.assertEqual({c: sel[c]["picked"] for c in rv.CLASSES}, {"fix": 1, "ci": 1, "review": 2})
        self.assertEqual(
            sel["fix"]["rejected"], {"dòng task chưa có ở snapshot": 1, "không đúng một task được đánh [x]": 1}
        )
        self.assertIn(f"diff Python quá {rv.MAX_CHANGED} dòng", sel["review"]["rejected"])
        self.assertIn(f"số block nguồn bị sửa ngoài 1..{rv.MAX_FULL}", sel["review"]["rejected"])
        self.assertIn("không có test bị thêm hay sửa", sel["ci"]["rejected"])
        fix, _ = self.by_change("fix")
        self.assertEqual(fix["id"], "XCE-F01")
        self.assertEqual(fix["snapshot"], self.sha["c0"])
        self.assertEqual(fix["query"]["task"], "T-0001")
        self.assertEqual(fix["query"]["files"], ["scripts/a.py", "scripts/bin.py", "docs/x.md"])
        ci, _ = self.by_change("ci")
        self.assertEqual(ci["query"], {"tests": ["tests/test_a.py::ATest.test_method"]})
        rev, _ = self.by_change("review")
        self.assertEqual(rev["query"]["subject"], "fix(crlf): zeta nối chuỗi")
        self.assertIn({"path": "scripts/crlf.py", "old": [6, 1]}, rev["query"]["hunks"])
        self.assertNotIn("docs/tool.py", [h["path"] for h in rev["query"]["hunks"]])
        self.assertEqual([t["id"] for t in self.tasks["tasks"]], ["XCE-F01", "XCE-R01", "XCE-R02", "XCE-C01"])

    def test_labels_full_any_refs_and_provenance(self) -> None:
        _, fix = self.by_change("fix")
        got = {(lb["symbol"], lb["need"], lb["source"]) for lb in fix["labels"]}
        self.assertEqual(
            got,
            {
                ("alpha", "full", "diff"),
                ("beta", "full", "diff"),
                ("ATest.test_beta", "any", "diff"),
                ("Kls.method", "any", "caller"),
                ("use_alpha", "any", "caller"),
            },
        )
        self.assertEqual(fix["notes"]["refs_skipped"], [{"via": "scripts/a.py::beta", "blocks": 4}])
        caller = next(lb for lb in fix["labels"] if lb["symbol"] == "use_alpha")
        self.assertEqual(caller["via"], "scripts/a.py::alpha")
        _, ci = self.by_change("ci")
        self.assertEqual(
            [(lb["symbol"], lb["need"]) for lb in ci["labels"] if lb["source"] == "diff"], [("Kls.method", "full")]
        )
        self.assertIn(("Kls.run_async", "caller"), {(lb["symbol"], lb["source"]) for lb in ci["labels"]})
        _, rev = self.by_change("review")
        self.assertEqual(rev["notes"]["unlabeled_hunks"], 1)  # LIMIT cấp tệp
        self.assertEqual(sorted(lb["symbol"] for lb in rev["labels"] if lb["need"] == "full"), ["gamma", "zeta"])
        _, ren = self.by_change("rename")
        self.assertEqual(ren["notes"]["renamed"], [["scripts/b.py", "scripts/b2.py"]])
        self.assertEqual({lb["path"] for lb in ren["labels"] if lb["need"] == "full"}, {"scripts/b.py"})
        self.assertNotIn("bytes_text", json.dumps(self.labels))

    def test_ref_labels_keep_symbol_order_not_start_order(self) -> None:
        """AUD-HAR-1049: nhãn caller theo `path::symbol` (rồi `start`) như bộ P1 đã ghim, không theo `(path, start)`."""

        def blk(path: str, symbol: str, start: int) -> bk.Block:
            return bk.Block(path, symbol, "function", start, start + 5, start + 3, 1, 2, 1, ast.Pass())

        users = [blk("m.py", "zeta", 10), blk("m.py", "alpha", 50), blk("m.py", "C.v", 70), blk("m.py", "C.v", 60)]
        by_ident = {b.ident: b for b in users}

        class FakeRepo:
            def refs(self, sha: str) -> dict[str, list[tuple[str, int]]]:
                return {"target": sorted(by_ident)}  # đúng thứ tự `(path, start)` của `Repo.refs`

            def block(self, sha: str, ident: tuple[str, int]) -> bk.Block:
                return by_ident[ident]

        target = blk("lib.py", "target", 0)
        picked = rv.Picked("fix", rv.Commit("c", ("p",), 0), {}, [target], [], "lib.py", {"refs_skipped": []})
        with mock.patch.object(rv, "REF_CAP", 10):
            rv.add_refs(cast(rv.Repo, FakeRepo()), picked)
        self.assertEqual(
            [(b.symbol, b.start) for b, _ in picked.refs], [("C.v", 60), ("C.v", 70), ("alpha", 50), ("zeta", 10)]
        )

    def test_groups_and_splits(self) -> None:
        group = {t["id"]: t["group"] for t in self.tasks["tasks"]}
        fix, _ = self.by_change("fix")
        ci, _ = self.by_change("ci")
        ren, _ = self.by_change("rename")
        rev, _ = self.by_change("review")
        self.assertEqual(group[fix["id"]], group[ci["id"]])  # Kls.method: full của ci, caller của fix
        self.assertEqual(group[fix["id"]], group[ren["id"]])
        self.assertNotEqual(group[fix["id"]], group[rev["id"]])
        side = {t["group"]: t["split"] for t in self.tasks["tasks"]}
        self.assertTrue(all(t["split"] == side[t["group"]] for t in self.tasks["tasks"]))
        self.assertEqual(sorted(side.values()), ["eval", "tune"])

    def test_quota_cap_and_reproducible(self) -> None:
        repo = rv.Repo(self.root)
        small = rv.build_manifest(repo, "HEAD", quota={"fix": 1, "review": 1, "ci": 0})
        assert small is not None
        self.assertEqual(small[1]["selection"]["review"]["picked"], 1)
        self.assertEqual(small[1]["selection"]["ci"]["examined"], 0)
        capped = rv.build_manifest(rv.Repo(self.root), "HEAD", quota=ALL, cap=1)
        assert capped is not None
        rejected = capped[1]["selection"]
        self.assertTrue(any("trần số task mỗi tệp chính" in rejected[c]["rejected"] for c in rv.CLASSES))
        again = rv.build_manifest(rv.Repo(self.root), "HEAD", quota=ALL)
        self.assertEqual(again, (self.tasks, self.labels))
        self.assertIsNone(rv.build_manifest(rv.Repo(self.root), "không-có"))

    def test_bad_commit_and_git_failures(self) -> None:
        repo = rv.Repo(self.root)
        bogus = rv.Commit("f" * 40, ("e" * 40,), 0)
        self.assertEqual(rv.evaluate(repo, "review", bogus), "không đọc được diff")
        self.assertIsNone(rv.Repo(self.root / "không-có").git("status"))
        self.assertEqual(repo.tree("không-có"), {})
        self.assertEqual(repo.tree("không-có"), {})
        self.assertEqual(repo.blocks(self.sha["c0"], "scripts/không-có.py"), [])
        self.assertEqual(repo.objects([f"{self.sha['c0']}:scripts", "0" * 40]), [None, None])
        self.assertEqual(repo.objects(["0" * 40]), [None])

    def test_snapshot_excludes_binary_symlink_secret(self) -> None:
        repo = rv.Repo(self.root)
        tree = repo.tree(self.sha["c0"])
        self.assertNotIn("scripts/link.py", tree)
        self.assertNotIn("scripts/my_secret.py", tree)
        self.assertNotIn("docs/tool.py", tree)
        for rel in ("scripts/bin.py", "scripts/lonecr.py", "scripts/latin.py"):
            self.assertIn(rel, tree)
            self.assertIsNone(repo.source(self.sha["c0"], rel))
        self.assertEqual(repo.blocks(self.sha["c0"], "scripts/bad.py"), [])
        self.assertIs(repo.refs(self.sha["c0"]), repo.refs(self.sha["c0"]))

    def test_hook_environment_does_not_redirect_git(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-xce-other-") as other:
            git(Path(other), "init", "-q")
            with mock.patch.dict(os.environ, {"GIT_DIR": str(Path(other) / ".git")}):
                head = rv.Repo(self.root).git("rev-parse", "HEAD")
        self.assertEqual((head or b"").decode().strip(), self.sha["head"])


class ScoreTest(unittest.TestCase):
    def test_hits_precision_and_complete(self) -> None:
        lbs = [rv.Label("a.py", "f", "full", 10, 50, 20), rv.Label("a.py", "C.m", "any", 40, 80, 45)]
        loc = rv.make_item("a.py", "f", "location", 10, 10)
        skel = rv.make_item("a.py", None, "skeleton", 40, 45)
        whole = rv.make_item("a.py", None, "full", 0, 100)
        other = rv.make_item("b.py", "f", "full", 0, 100)
        self.assertEqual(rv.score_task(lbs, [loc])["any"], [1, 2])
        self.assertEqual(rv.score_task(lbs, [loc])["precision"], [0, 0])
        s = rv.score_task(lbs, [skel, other])
        self.assertEqual((s["any"], s["full"], s["precision"], s["complete"]), ([1, 2], [0, 1], [5, 105], False))
        s = rv.score_task(lbs, [whole])
        self.assertEqual((s["any"], s["full"], s["precision"], s["complete"]), ([2, 2], [1, 1], [70, 100], True))
        self.assertEqual(rv.merged([*lbs, rv.Label("a.py", "g", "any", 90, 95, 91)])["a.py"], [(10, 80), (90, 95)])

    def test_cell_zero_denominators_and_missing_labels(self) -> None:
        empty = rv.cell([])
        self.assertEqual(empty["any"]["macro"], rv.NOT_MEASURED)
        self.assertEqual(empty["complete"]["rate"], rv.NOT_MEASURED)
        row = {"any": [1, 2], "full": [0, 0], "precision": [0, 0], "complete": False}
        c = rv.cell([row, None])
        self.assertEqual((c["tasks"], c["missing_labels"]), (2, 1))
        self.assertEqual(c["any"], {"num": 1, "den": 2, "micro": 0.5, "macro": 0.5, "n": 1})
        self.assertEqual(c["full"]["micro"], rv.NOT_MEASURED)
        self.assertEqual(c["precision"]["macro"], rv.NOT_MEASURED)
        self.assertNotEqual(c["full"]["micro"], 0)


class BaselineTest(RepoCase):
    def test_a0_uses_symbols_for_on_snapshot(self) -> None:
        repo = rv.Repo(self.root)
        fix, _ = self.by_change("fix")
        items = rv.a0_rank(repo, fix)
        self.assertEqual([i.symbol for i in items], ["alpha", "beta", "gamma", "Kls"])
        self.assertTrue(all(i.mode == "location" and i.cs == i.ce for i in items))
        ci, _ = self.by_change("ci")
        self.assertEqual(rv.a0_files(ci), ["tests/test_a.py"])
        self.assertEqual([i.symbol for i in rv.a0_rank(repo, ci)], ["ATest"])

    def test_a1_rank_fit_and_partial(self) -> None:
        repo = rv.Repo(self.root)
        rev, _ = self.by_change("review")
        self.assertEqual(rv.a1_rank(repo, rev)[0].path, "scripts/crlf.py")
        fix, _ = self.by_change("fix")
        ranked = rv.a1_rank(repo, fix)
        self.assertEqual(
            [i.path for i in ranked], ["scripts/a.py", "scripts/b.py", "tests/test_a.py"]
        )  # bin.py: binary
        self.assertTrue(all(i.mode == "full" and i.symbol is None and i.cs == 0 for i in ranked))
        sha = fix["snapshot"]
        part = rv.fit(repo, sha, ranked, ranked[0].tokens + 12)
        self.assertEqual(part[0], ranked[0])
        self.assertEqual(len(part), 2)
        self.assertLess(part[1].ce, ranked[1].ce)
        self.assertEqual(rv.fit(repo, sha, ranked, 3), [])
        locs = [rv.make_item("a.py", "f", "location", 0, 0)] * 3
        self.assertEqual(len(rv.fit(repo, sha, locs, locs[0].tokens * 2)), 2)

    def test_retriever_never_reads_labels(self) -> None:
        repo = rv.Repo(self.root)
        for t in self.tasks["tasks"]:
            self.assertEqual(set(t), rv.TASK_KEYS)
            self.assertEqual(rv.a1_rank(repo, copy.deepcopy(t)), rv.a1_rank(rv.Repo(self.root), t))

    def test_baseline_report_and_missing_labels(self) -> None:
        repo = rv.Repo(self.root)
        rep = rv.build_baseline(repo, self.tasks, self.labels)
        self.assertEqual(rep, rv.build_baseline(rv.Repo(self.root), self.tasks, self.labels))
        allc = {(c["arm"], c["budget"]): c for c in rep["cells"] if c["split"] == "all" and c["class"] == "all"}
        self.assertEqual(allc[("A0", 8000)]["precision"]["micro"], rv.NOT_MEASURED)
        self.assertEqual(allc[("A0", 8000)]["full"]["num"], 0)
        self.assertGreater(allc[("A1", 16000)]["any"]["num"], 0)
        self.assertEqual(len(rep["cells"]), 2 * 3 * 3 * 4)
        self.assertEqual(len(rep["rows"]), 2 * 3 * len(self.tasks["tasks"]))
        lab = copy.deepcopy(self.labels)
        lab["labels"][0]["labels"] = []
        miss = rv.build_baseline(repo, self.tasks, lab)
        self.assertEqual(miss["cells"][0]["missing_labels"], 1)
        self.assertEqual(miss["rows"][0]["labels"], rv.NOT_MEASURED)
        text = rv.render_summary(rep)
        self.assertIn("chưa đo", text)
        self.assertIn("| A1 | 16000 | all | all |", text)
        self.assertNotIn(str(self.root), text)


class CheckTest(RepoCase):
    def write_data(self, data: Path, tasks: Doc, labels: Doc) -> None:
        data.mkdir(parents=True, exist_ok=True)
        (data / "tasks.json").write_text(rv.dump(tasks), encoding="utf-8")
        (data / "labels.json").write_text(rv.dump(labels), encoding="utf-8")

    def errors(self, tasks: Doc, labels: Doc) -> list[str]:
        with tempfile.TemporaryDirectory(prefix="xt-xce-data-") as d:
            self.write_data(Path(d), tasks, labels)
            return rv.check_errors(rv.Repo(self.root), Path(d))

    def test_clean_dataset_passes_after_baseline(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-xce-data-") as d:
            self.write_data(Path(d), self.tasks, self.labels)
            repo = rv.Repo(self.root)
            self.assertEqual(
                rv.check_errors(repo, Path(d)),
                [f"baseline.json lệch bản máy sinh — chạy lại `{rv.CMD} baseline --write`"],
            )
            rep = rv.build_baseline(repo, self.tasks, self.labels)
            (Path(d) / "baseline.json").write_text(rv.dump(rep), encoding="utf-8")
            self.assertEqual(rv.check_errors(repo, Path(d)), [])
            self.assertEqual(rv.check_errors(repo, Path(d) / "không-có"), ["thiếu hay hỏng tasks.json/labels.json"])

    def test_future_leak_rename_and_outside_snapshot(self) -> None:
        tasks, labels = copy.deepcopy(self.tasks), copy.deepcopy(self.labels)
        rev, _ = self.by_change("review")
        t = next(x for x in tasks["tasks"] if x["id"] == rev["id"])
        t["query"]["subject"] += " " + self.sha["review"][:7]
        fix_t = tasks["tasks"][0]
        fix_t["query"]["text"] += " (bổ sung từ tương lai)"
        ren = next(e for e in labels["labels"] if e["change"] == self.sha["rename"])
        full = next(lb for lb in ren["labels"] if lb["need"] == "full")
        full["path"] = "scripts/b2.py"
        rv_e = next(e for e in labels["labels"] if e["change"] == self.sha["review"])
        rv_e["labels"][0]["sha256"] = "0" * 64
        errs = self.errors(tasks, labels)
        self.assertIn(f"{rev['id']}: query chứa SHA commit thay đổi hay nhãn thiếu `change` (lộ diff tương lai)", errs)
        self.assertIn("XCE-F01: truy vấn không có nguyên văn ở PLAN của snapshot (lộ tương lai)", errs)
        self.assertTrue(any("nhãn trỏ ra ngoài snapshot: scripts/b2.py::use_alpha" in e for e in errs))
        self.assertTrue(any(e.startswith(f"{rv_e['id']}: nhãn lệch nguồn") for e in errs))

    def test_wrong_snapshot_and_missing_change(self) -> None:
        tasks, labels = copy.deepcopy(self.tasks), copy.deepcopy(self.labels)
        tasks["tasks"][1]["snapshot"] = self.sha["head"]
        labels["labels"][2]["change"] = "abc"
        errs = self.errors(tasks, labels)
        self.assertIn(f"{tasks['tasks'][1]['id']}: snapshot không phải cha first-parent của commit thay đổi", errs)
        self.assertTrue(any(e.startswith(labels["labels"][2]["id"]) and "thiếu `change`" in e for e in errs))

    def test_structure_errors(self) -> None:
        t, lab = self.tasks, self.labels
        self.assertEqual(rv.structure_errors(t | {"schema": 2}, lab), ["tasks.json/labels.json sai schema"])
        self.assertEqual(rv.structure_errors(t, lab | {"labels": [1]}), ["labels.json thiếu danh sách nhãn"])
        bad = copy.deepcopy(t)
        bad["tasks"][0]["labels"] = []
        bad["tasks"].append("rác")
        bad["tasks"].append({"id": "X", "class": "?", "split": "?", "group": "G", "snapshot": "z", "query": {"a": 1}})
        errs = rv.structure_errors(bad, lab)
        self.assertTrue(errs[0].startswith("task XCE-F01: khoá khác"))
        self.assertTrue(errs[1].startswith("task ?: khoá khác"))
        self.assertEqual(
            errs[2:],
            [
                "X: lớp không hợp lệ",
                "X: tập không hợp lệ",
                "X: snapshot không phải SHA",
                "X: query khác khoá của lớp (có thể lộ nhãn)",
            ],
        )
        dup = copy.deepcopy(t)
        dup["tasks"].append(copy.deepcopy(dup["tasks"][0]))
        labs = copy.deepcopy(lab)
        labs["labels"][1]["labels"] = []
        labs["labels"].append({"id": "XCE-Z99", "labels": ["rác", {"path": "/etc/x.py", "symbol": "", "need": "x"}]})
        errs = rv.structure_errors(dup, labs)
        self.assertIn("XCE-F01: id lặp", errs)
        self.assertIn(f"{lab['labels'][1]['id']}: thiếu nhãn", errs)
        self.assertIn("XCE-Z99: nhãn cho task không có", errs)
        self.assertIn("XCE-Z99: nhãn không phải object", errs)
        for why in ("nhãn trỏ ra ngoài snapshot: /etc/x.py", "nhãn thiếu symbol", "nhãn có `need` khác full/any"):
            self.assertIn(f"XCE-Z99: {why}", errs)
        self.assertIn("XCE-Z99: khoảng byte hỏng", errs)
        self.assertIn("XCE-Z99: khoảng dòng hỏng", errs)
        self.assertEqual(self.errors(dup, labs), errs)


class CliTest(RepoCase):
    def test_manifest_baseline_check_round_trip(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-xce-cli-") as d:
            with mock.patch.object(rv, "QUOTA", ALL):
                code, out, err = self.run_main("--data", d, "manifest")
                self.assertEqual((code, err), (0, ""))
                self.assertIn("4 task (fix 1/99, review 2/99, ci 1/99)", out)
                self.assertEqual(self.run_main("--data", d, "manifest")[0], 0)  # cùng nội dung: không đổi gì
            code, out, err = self.run_main("--data", d, "check")
            self.assertEqual(code, 1)
            self.assertIn("baseline.json lệch", err)
            code, out, err = self.run_main("--data", d, "baseline")
            self.assertEqual(code, 0)
            self.assertFalse((Path(d) / "baseline.json").exists())
            code, out2, _ = self.run_main("--data", d, "baseline", "--write")
            self.assertEqual((code, out2), (0, out))
            self.assertEqual(self.run_main("--data", d, "check"), (0, "OK\n", ""))
            (Path(d) / "tasks.json").write_text("{}", encoding="utf-8")
            code, _, err = self.run_main("--data", d, "manifest")
            self.assertEqual(code, 1)
            self.assertIn("tasks.json đã có và khác nội dung", err)
            self.assertEqual(self.run_main("--data", d, "baseline")[:2], (2, ""))
            (Path(d) / "tasks.json").write_text("rác", encoding="utf-8")
            code, _, err = self.run_main("--data", d, "baseline")
            self.assertEqual((code, err), (2, "LỖI: thiếu hay hỏng tasks.json/labels.json\n"))
            for text in (out, out2, err):
                self.assertNotIn(str(self.root), text)
                self.assertNotIn(d, text)

    def test_manifest_without_history(self) -> None:
        code, _, err = self.run_main("--data", "x", "manifest", "--upto", "không-có")
        self.assertEqual((code, err), (2, "LỖI: không đọc được lịch sử git tới `--upto`\n"))

    def test_script_entry_point(self) -> None:
        argv = ["retrieval_eval.py", "--project", str(self.root), "--data", "không-có", "check"]
        err = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "retrieval_eval.py"), run_name="__main__")
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("thiếu hay hỏng", err.getvalue())


def fake_cell(arm: str, any_m: float | str, full_m: float | str, rate: float = 1.0, split: str = "eval") -> Doc:
    return {
        "arm": arm,
        "budget": rr.EVAL_BUDGET,
        "split": split,
        "class": "all",
        "any": {"micro": any_m},
        "full": {"micro": full_m},
        "src": {"rate": rate},
    }


class DecisionTest(unittest.TestCase):
    """T-5516: quyết định tiếp hoặc dừng theo mốc §2.8 và điểm dừng §2.11."""

    def decide(
        self,
        a0: tuple[float | str, float | str],
        a1: tuple[float, float],
        b1: tuple[float, float, float],
        b2: tuple[float, float, float],
        graph: dict[str, tuple[float, float]] | None = None,
    ) -> Doc:
        """`graph`: nhánh G → (recall-any tune, recall-any eval); nhánh không nêu = (0, 0)."""
        base = [fake_cell("A0", *a0), fake_cell("A1", *a1)]
        gcells = []
        for arm in rr.GRAPH_ARMS:
            tune, held = (graph or {}).get(arm, (0.0, 0.0))
            gcells += [fake_cell(arm, tune, 0.0, split="tune"), fake_cell(arm, held, 0.0)]
        b = [fake_cell("B1", *b1), fake_cell("B2", *b2), fake_cell("B2", b2[0], b2[1], split="tune"), *gcells]
        return rr.decide(base, b)

    def test_graph_verdict_picks_on_tune_and_stops_without_lift(self) -> None:
        dec = self.decide((0.2, 0.0), (0, 0), (0.5, 0.5, 1.0), (0.3, 0.1, 0.9))
        self.assertEqual(dec["outcome"], "stop-p1")
        self.assertEqual(dec["graph"]["pick"], next(iter(rr.GRAPH_ARMS)))  # hoà tune: cấu hình đứng trước
        self.assertTrue(dec["graph"]["stop"])
        self.assertIn("D-852", dec["text"])
        got = {"G-co-5": (0.4, 0.1), "G-imp-3": (0.3, 0.9)}  # chọn theo tune, không theo eval
        dec = self.decide((0.2, 0.0), (0, 0), (0.5, 0.5, 1.0), (0.3, 0.1, 0.9), got)
        self.assertEqual((dec["graph"]["pick"], dec["graph"]["eval_any"], dec["graph"]["lift"]), ("G-co-5", 0.1, -0.2))
        self.assertEqual(dec["outcome"], "stop-p1")

    def test_graph_lift_keeps_p1_open(self) -> None:
        dec = self.decide((0.2, 0.0), (0, 0), (0.5, 0.5, 1.0), (0.3, 0.1, 0.9), {"G-both-5": (0.5, 0.45)})
        self.assertEqual((dec["graph"]["pick"], dec["graph"]["lift"], dec["graph"]["stop"]), ("G-both-5", 0.15, False))
        self.assertEqual(dec["outcome"], "continue-p1")

    def test_four_outcomes(self) -> None:
        self.assertEqual(self.decide((0.95, 0.9), (0, 0), (0.1, 0.1, 1.0), (0.1, 0.1, 1.0))["outcome"], "stop-baseline")
        self.assertEqual(self.decide((0.2, 0.0), (0, 0), (0.5, 0.5, 1.0), (0.95, 0.85, 1.0))["outcome"], "open-pilot")
        keep = {"G-co-5": (0.5, 0.5)}
        self.assertEqual(
            self.decide((0.2, 0.0), (0, 0), (0.5, 0.5, 1.0), (0.3, 0.1, 0.9), keep)["outcome"], "continue-p1"
        )
        self.assertEqual(self.decide((0.3, 0.1), (0, 0), (0.2, 0.1, 1.0), (0.3, 0.1, 1.0))["outcome"], "stop-no-gain")

    def test_gap_prior_and_not_measured(self) -> None:
        dec = self.decide((rv.NOT_MEASURED, rv.NOT_MEASURED), (0, 0), (0.25, 0.2, 1.0), (0.25, 0.22, 1.0))
        self.assertEqual(dec["best_baseline"], {"any": 0.0, "full": 0.0})
        self.assertEqual(dec["gap"], {"any": 0.65, "full": 0.58})
        self.assertTrue(dec["keep_files_prior"])
        same = self.decide((0, 0), (0, 0), (0.25, 0.2, 1.0), (0.25, 0.2, 1.0))
        self.assertFalse(same["keep_files_prior"])
        self.assertEqual(rr.micro({"any": {"micro": rv.NOT_MEASURED}}, "any"), -1.0)


class ReportTest(RepoCase):
    def evaluate(self) -> Doc:
        return rr.evaluate(rv.Repo(self.root), self.tasks, self.labels)

    def test_evaluate_shape_and_determinism(self) -> None:
        a, b = self.evaluate(), self.evaluate()
        for rep in (a, b):
            timing = rep.pop("timing")
            self.assertEqual(set(timing), {"cold_s", "warm_same_ms", "update_ms_mean", "query_ms_mean"})
        self.assertEqual(a, b)
        n = len(self.tasks["tasks"])
        arms = 2 * 3 + len(rr.GRAPH_ARMS)  # B1/B2 ở ba budget, nhánh G chỉ ở 8000
        self.assertEqual(len(a["rows"]), arms * n)
        self.assertEqual(len(a["cells"]), arms * 3 * 4)
        self.assertEqual([s["task"] for s in a["index"]], [t["id"] for t in self.tasks["tasks"]])
        self.assertEqual(a["dataset"]["tasks"], n)
        self.assertEqual(a["dataset"]["missing_labels"], [])
        self.assertEqual(a["data_sha256"]["tasks"], rv.pb.sha256(rv.pb.canon(self.tasks)))
        for row in a["rows"]:
            self.assertEqual(len(row["src"]), 2)
            self.assertLessEqual(row["src"][0], row["src"][1])
            self.assertIn(row["status"], {"ok", "partial", "fallback"})
        allc = {(c["arm"], c["budget"]): c for c in a["cells"] if c["split"] == "all" and c["class"] == "all"}
        total = sum(len(e["labels"]) for e in self.labels["labels"])
        self.assertEqual(allc[("B2", 8000)]["any"]["den"], total)
        self.assertGreater(allc[("B2", 16000)]["any"]["num"], 0)
        self.assertEqual(allc[("B2", 16000)]["src"]["rate"], 1.0)
        self.assertNotIn(str(self.root), rv.dump(a))

    def test_graph_block_and_ceiling(self) -> None:
        rep = self.evaluate()
        g = rep["graph"]
        self.assertEqual((g["policy"], g["per_seed"], g["history"]), ("interleave", [3, 5, 10], 400))
        self.assertEqual(sorted(g["signals"]), sorted(["imp", "co", "both"]))
        h = g["history_stats"]
        self.assertEqual(h["tasks"], len(self.tasks["tasks"]))
        self.assertGreater(h["commits_mean"], 0)
        self.assertLessEqual(h["used_mean"], h["commits_mean"])
        for split in ("tune", "eval"):
            c = g["ceiling"][split]
            cov = c["covered"]
            self.assertLessEqual(cov["seed"], cov["imp"])
            self.assertLessEqual(cov["seed"], cov["co"])
            self.assertLessEqual(max(cov["imp"], cov["co"]), cov["both"])
            self.assertLessEqual(cov["both"], c["labels"])
            self.assertLessEqual(c["files_mean"]["seed"], c["files_mean"]["both"])
        self.assertEqual(sum(g["ceiling"][s]["tasks"] for s in ("tune", "eval")), len(self.tasks["tasks"]))
        arms = {c["arm"] for c in rep["cells"]}
        self.assertTrue(set(rr.GRAPH_ARMS) <= arms)
        budgets = {c["budget"] for c in rep["cells"] if c["arm"] in rr.GRAPH_ARMS}
        self.assertEqual(budgets, {rr.EVAL_BUDGET})

    def test_graph_off_is_b2(self) -> None:
        """Hàng xóm rỗng thì G y hệt B2 (cùng số trên mọi ô)."""
        repo = rv.Repo(self.root)
        fix, entry = self.by_change("fix")
        sha = fix["snapshot"]
        repo.objects(sorted(set(repo.tree(sha).values())))

        def read(rel: str) -> bytes | None:
            return repo.source(sha, rel)

        idx = ix.build_from(read, sorted(repo.tree(sha)))
        base = rr.arm_row(idx, read, fix, entry, 8000, True)
        self.assertEqual(rr.arm_row(idx, read, fix, entry, 8000, True, lambda seeds: {}), base)

    def test_signals_cochange_imports_and_failures(self) -> None:
        repo = rv.Repo(self.root)
        fix, _ = self.by_change("fix")
        sha = fix["snapshot"]
        repo.objects(sorted(set(repo.tree(sha).values())))
        sig = rr.snapshot_signals(repo, sha, lambda rel: repo.source(sha, rel))
        self.assertGreaterEqual(sig.seen["commits"], 1)
        near = sig.expander("both", 5)(["scripts/a.py"])
        self.assertNotIn("scripts/a.py", near)
        self.assertEqual(near, sig.expander("both", 5)(["scripts/a.py"]))
        self.assertEqual(sig.expander("imp", 5)(["lạ.py"]), {})
        broken = rr.snapshot_signals(repo, sha, lambda rel: b"def (:\n" if rel.endswith("a.py") else None)
        self.assertEqual(broken.edges, frozenset())
        with mock.patch.object(rv.Repo, "git", lambda self, *a, **k: None):
            quiet = rr.snapshot_signals(repo, sha, lambda rel: None)
        self.assertEqual((quiet.co, quiet.seen["commits"]), ({}, 0))

    def test_ceiling_row_without_labels(self) -> None:
        repo = rv.Repo(self.root)
        fix, entry = self.by_change("fix")
        sha = fix["snapshot"]
        repo.objects(sorted(set(repo.tree(sha).values())))

        def read(rel: str) -> bytes | None:
            return repo.source(sha, rel)

        idx = ix.build_from(read, sorted(repo.tree(sha)))
        doc = rr.run_pack(idx, read, fix, 8000, True)
        sig = rr.snapshot_signals(repo, sha, read)
        self.assertIsNone(rr.ceiling_row(fix, None, doc, sig, repo.tree(sha)))
        row = rr.ceiling_row(fix, entry, doc, sig, repo.tree(sha))
        assert row is not None
        self.assertEqual((row["task"], row["labels"]), (fix["id"], len(entry["labels"])))
        self.assertEqual(rr.coverage(None, {"scripts/a.py"}), 0)
        self.assertGreater(rr.mean([2, 3]), 2.4)
        self.assertEqual(rr.mean([]), 0.0)

    def test_missing_labels_are_counted_not_zeroed(self) -> None:
        lab = copy.deepcopy(self.labels)
        lab["labels"][0]["labels"] = []
        rep = rr.evaluate(rv.Repo(self.root), self.tasks, lab)
        self.assertEqual(rep["dataset"]["missing_labels"], [lab["labels"][0]["id"]])
        first = next(r for r in rep["rows"] if r["task"] == lab["labels"][0]["id"])
        self.assertEqual(first["labels"], rv.NOT_MEASURED)
        cell = next(
            c for c in rep["cells"] if (c["arm"], c["budget"], c["split"], c["class"]) == ("B1", 2000, "all", "all")
        )
        self.assertEqual(cell["missing_labels"], 1)

    def test_task_query_uses_only_query_fields(self) -> None:
        fix, _ = self.by_change("fix")
        self.assertEqual(set(rr.task_query(fix)), {"text", "gate", "files"})
        self.assertEqual(rr.task_query(fix)["files"], fix["query"]["files"])
        rev, _ = self.by_change("review")
        q = rr.task_query(rev)
        self.assertEqual((q["gate"], q["files"]), ("", rev["query"]["paths"]))
        self.assertIn(rev["query"]["subject"], q["text"])
        ci, _ = self.by_change("ci")
        q = rr.task_query(ci)
        self.assertEqual(q["files"], sorted({t.split("::", 1)[0] for t in ci["query"]["tests"]}))
        self.assertEqual(q["text"], " ".join(ci["query"]["tests"]))

    def test_items_and_source_counts(self) -> None:
        repo = rv.Repo(self.root)
        fix, entry = self.by_change("fix")
        sha = fix["snapshot"]
        repo.objects(sorted(set(repo.tree(sha).values())))
        idx = ix.build_from(lambda rel: repo.source(sha, rel), sorted(repo.tree(sha)))
        doc = pack.pack_index(
            idx,
            lambda rel: repo.source(sha, rel),
            rr.task_query(fix),
            8000,
            {"sha": sha, "dirty": False, "digest": idx.digest},
            True,
            "bm25",
        )
        pairs = rr.items_of(idx, doc)
        self.assertEqual(len(pairs), len(doc["blocks"]))
        recs = {(r.path, r.line0): r for r in idx.blocks}
        for (item, text), block in zip(pairs, doc["blocks"], strict=True):
            r = recs[(block["path"], block["lines"][0])]
            want = {"full": (r.start, r.end), "skeleton": (r.start, r.head), "location": (r.start, r.start)}[
                block["mode"]
            ]
            self.assertEqual((item.cs, item.ce), want)
            self.assertEqual(text, block.get("text", "").encode("utf-8"))
            self.assertEqual(item.tokens, pack.tokens(block))
            if block["mode"] == "full":
                self.assertEqual(hashlib.sha256(text).hexdigest(), block["sha256"])
        full = [lb for lb in entry["labels"] if lb["need"] == "full"]
        num, den = rr.source_counts(entry, pairs)
        self.assertLessEqual(den, len(full))
        self.assertEqual(num, den)
        broken = copy.deepcopy(entry)
        for lb in broken["labels"]:
            lb["sha256"] = "0" * 64
        self.assertEqual(rr.source_counts(broken, pairs), [0, den])

    def test_items_of_keeps_same_symbol_blocks_apart(self) -> None:
        data = PROP_PY.encode()

        def read(rel: str) -> bytes | None:
            return data if rel == "p.py" else None

        idx = ix.build_from(read, ["p.py"])
        query = {"text": "`Thing.value`", "gate": "", "files": []}
        doc = pack.pack_index(idx, read, query, 8000, {"sha": None, "dirty": None, "digest": idx.digest}, True, "bm25")
        got = [(it.cs, it.ce) for it, _ in rr.items_of(idx, doc) if it.symbol == "Thing.value"]
        self.assertEqual(got, [(r.start, r.end) for r in idx.blocks if r.symbol == "Thing.value"])
        self.assertEqual(len(set(got)), 2)

    def test_source_counts_compares_label_bytes_inside_covering_block(self) -> None:
        data = b"class C:\n    def m(self):\n        return 1\n"
        start, head = 9, 9 + len(b"    def m(self):\n")
        label = {
            "path": "a.py",
            "symbol": "C.m",
            "need": "full",
            "bytes": [start, len(data)],
            "head": head,
            "sha256": hashlib.sha256(data[start:]).hexdigest(),
        }
        whole = rv.Item("a.py", "C", "full", 0, len(data), 1)
        entry = {"labels": [label]}
        self.assertEqual(rr.source_counts(entry, [(whole, data)]), [1, 1])
        stale = {"labels": [label | {"sha256": "0" * 64}]}
        self.assertEqual(rr.source_counts(stale, [(whole, data)]), [0, 1])
        edited = data.replace(b"return 1", b"return 2")
        self.assertEqual(rr.source_counts(entry, [(whole, edited)]), [0, 1])
        skeleton = rv.Item("a.py", "C", "skeleton", 0, head, 1)
        self.assertEqual(rr.source_counts(entry, [(skeleton, b"")]), [0, 0])

    def test_repo_refs_and_block_use_path_and_start(self) -> None:
        data = PROP_PY.encode()
        repo = rv.Repo(self.root)
        blocks = rv.parse_blocks("p.py", data)
        getter, setter = (b for b in blocks if b.symbol == "Thing.value")
        with (
            mock.patch.object(rv.Repo, "tree", return_value={"p.py": "oid"}),
            mock.patch.object(rv.Repo, "objects", return_value=[data]),
            mock.patch.object(rv.Repo, "blocks", return_value=blocks),
        ):
            users = repo.refs("sha")
            self.assertEqual(repo.block("sha", setter.ident), setter)
            self.assertEqual(repo.block("sha", getter.ident), getter)
        self.assertEqual(sorted(users["_v"]), sorted([getter.ident, setter.ident]))

    def test_add_refs_keeps_every_caller_with_a_shared_name(self) -> None:
        data = PROP_PY.encode()
        repo = rv.Repo(self.root)
        blocks = rv.parse_blocks("p.py", data)
        cls, getter, setter = (b for b in blocks if b.symbol in ("Thing", "Thing.value"))
        pick = rv.Picked("fix", rv.Commit("c" * 40, ("p" * 40,), 0), {}, [cls], [], "p.py", {"refs_skipped": []})
        by_ident = {b.ident: b for b in blocks}
        with (
            mock.patch.object(rv.Repo, "refs", return_value={"Thing": [getter.ident, setter.ident]}),
            mock.patch.object(rv.Repo, "block", side_effect=lambda sha, ident: by_ident[ident]),
        ):
            rv.add_refs(repo, pick)
        self.assertEqual([b.ident for b, _ in pick.refs], [getter.ident, setter.ident])

    def test_arm_row_without_labels(self) -> None:
        repo = rv.Repo(self.root)
        fix, _ = self.by_change("fix")
        sha = fix["snapshot"]
        idx = ix.build_from(lambda rel: repo.source(sha, rel), sorted(repo.tree(sha)))
        self.assertIsNone(rr.arm_row(idx, lambda rel: repo.source(sha, rel), fix, None, 8000, False))


class ReportFilesTest(RepoCase):
    def setUp(self) -> None:
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-xce-rep-")))
        (self.data / "tasks.json").write_text(rv.dump(self.tasks), encoding="utf-8")
        (self.data / "labels.json").write_text(rv.dump(self.labels), encoding="utf-8")
        self.base = rv.build_baseline(rv.Repo(self.root), self.tasks, self.labels)
        (self.data / "baseline.json").write_text(rv.dump(self.base), encoding="utf-8")
        self.report = self.root / rr.REPORT
        self.addCleanup(lambda: self.report.unlink(missing_ok=True))

    def test_report_write_check_and_tamper(self) -> None:
        code, out, err = self.run_main("--data", str(self.data), "report")
        self.assertEqual((code, err), (0, ""))
        self.assertFalse((self.data / rr.OFFLINE).exists())
        self.assertIn("## Quyết định", out)
        self.assertIn("| B2 | 8000 | eval | all |", out)
        self.assertNotIn(str(self.root), out)
        code, _, _ = self.run_main("--data", str(self.data), "report", "--write")
        self.assertEqual(code, 0)
        self.assertTrue(self.report.is_file())
        rep = json.loads((self.data / rr.OFFLINE).read_text(encoding="utf-8"))
        self.assertEqual(rep["decision"], rr.decide(self.base["cells"], rep["cells"]))
        self.assertEqual(rr.render_md(rep, self.base), self.report.read_text(encoding="utf-8"))
        ok = self.run_main("--data", str(self.data), "check", rr.REPORT)
        self.assertEqual(ok, (0, "OK\n", ""))
        text = self.report.read_text(encoding="utf-8")
        self.report.write_text(text + "sửa tay\n", encoding="utf-8")
        code, _, err = self.run_main("--data", str(self.data), "check", rr.REPORT)
        self.assertEqual(code, 1)
        self.assertIn("không phải bản dựng", err)
        self.report.write_text(text, encoding="utf-8")
        tampered = copy.deepcopy(rep)
        tampered["decision"]["outcome"] = "stop-no-gain" if rep["decision"]["outcome"] == "open-pilot" else "open-pilot"
        (self.data / rr.OFFLINE).write_text(rv.dump(tampered), encoding="utf-8")
        _, _, err = self.run_main("--data", str(self.data), "check", rr.REPORT)
        self.assertIn("quyết định không khớp", err)
        stale = copy.deepcopy(rep)
        stale["data_sha256"]["tasks"] = "0" * 64
        (self.data / rr.OFFLINE).write_text(rv.dump(stale), encoding="utf-8")
        _, _, err = self.run_main("--data", str(self.data), "check", rr.REPORT)
        self.assertIn("không khớp bộ dữ liệu", err)
        self.report.unlink()
        (self.data / rr.OFFLINE).write_text(rv.dump(rep), encoding="utf-8")
        _, _, err = self.run_main("--data", str(self.data), "check", rr.REPORT)
        self.assertIn("không phải bản dựng", err)

    def test_missing_or_broken_inputs(self) -> None:
        code, _, err = self.run_main("--data", str(self.data), "check", rr.REPORT)
        self.assertEqual(code, 1)
        self.assertIn(f"thiếu hay hỏng tasks.json/labels.json/baseline.json/{rr.OFFLINE}", err)
        (self.data / "baseline.json").unlink()
        code, _, err = self.run_main("--data", str(self.data), "report")
        self.assertEqual((code, err), (2, "LỖI: thiếu hay hỏng tasks.json/labels.json/baseline.json\n"))
        (self.data / "baseline.json").write_text(rv.dump(self.base), encoding="utf-8")
        broken = copy.deepcopy(self.tasks)
        broken["tasks"][0]["query"]["lộ"] = 1
        (self.data / "tasks.json").write_text(rv.dump(broken), encoding="utf-8")
        code, _, err = self.run_main("--data", str(self.data), "report")
        self.assertEqual(code, 2)
        self.assertIn("khác", err)

    def test_script_entry_point_runs_report_check(self) -> None:
        argv = ["retrieval_eval.py", "--project", str(self.root), "--data", str(self.data), "check", rr.REPORT]
        err = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                runpy.run_path(str(ROOT / "scripts" / "xt_eng" / "retrieval_eval.py"), run_name="__main__")
        self.assertEqual(cm.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
