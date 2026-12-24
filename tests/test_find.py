"""T-5833 (R-62): `scripts/xt_find.py` — tìm yêu cầu của khung theo chữ, ID, mức và trạng thái."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import xt
import xt_find as xf

DOC = """---
title: {title}
kind: module
updated: 2026-01-01
---

# {title}

## Checklist

{body}
"""

GUIDE_DOC = DOC.format(
    title="Quản lý bí mật",
    body="""- [ ] `SEC-AAA-001` **MUST** Không ghi bí mật vào log. → Kiểm: grep nhật ký CI.
- [ ] `SEC-AAA-002` **SHOULD** Ngừng dùng 2026-01-01 — gộp: không ghi bí mật vào log.
- [ ] `SEC-AAA-010` **MUST@M** Xoay khoá định kỳ.

### Nhóm hoá đơn

- [ ] `SEC-AAA-011` **MAY** Lưu chứng từ bất biến.

#### Sâu hơn

- [ ] `SEC-AAA-012` **MAY** Chứng từ có mã.

### Tiếp nhận

- [ ] `SEC-AAA-013` **MAY** Ghi nhận yêu cầu.

```
- [ ] `SEC-AAA-099` **MUST** Trong khối mã, không tính.
```
""",
)

LOGIN_DOC = DOC.format(
    title="Xác thực",
    body="""- [ ] `BE-BBB-001` **MUST** Giới hạn đăng nhập thất bại, rồi khoá tạm tài khoản.
- [ ] `BE-BBB-002` **MUST** Băm mật khẩu bằng thuật toán chậm.
- [ ] `BE-BBB-003` **SHOULD** Rate limit endpoint login; quét dependencies.
- [ ] `BE-BBB-004` **SHOULD** Sao lưu cơ sở dữ liệu. · Nguồn: thử
""",
)

BLUEPRINT = """---
title: b
backlog: BACKLOG.md
---

# B

- [x] `SEC-AAA-001` **MUST** Không ghi bí mật vào log. — Bằng chứng: x
- [~] `BE-BBB-001` **MUST** Giới hạn. — Không áp dụng: không có đăng nhập
"""

BACKLOG = "- [ ] `BE-BBB-003` **SHOULD** Rate limit.\ndòng thường\n"


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.framework = self.root / "framework"
        self.write("framework/12-security/secrets.md", GUIDE_DOC)
        self.write("framework/08-backend/auth.md", LOGIN_DOC)
        self.write("framework/README.md", DOC.format(title="Chỉ mục", body="không có mục"))
        env = unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def blueprint(self) -> Path:
        self.write("BACKLOG.md", BACKLOG)
        return self.write("BLUEPRINT.md", BLUEPRINT)

    def find(self, *argv: str) -> tuple[int, str, str]:
        parser = argparse.ArgumentParser()
        xf.register(parser.add_subparsers(), xt)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                args = parser.parse_args(["find", *argv])
                args.framework = self.framework
                code = args.fn(args)
            except SystemExit as exc:
                code = int(str(exc.code))
        return code, out.getvalue(), err.getvalue()

    def results(self, *argv: str) -> list[dict[str, Any]]:
        code, out, err = self.find("--json", *argv)
        self.assertEqual((code, err), (0, ""))
        found: list[dict[str, Any]] = json.loads(out)["results"]
        return found

    def ids(self, *argv: str) -> list[str]:
        return [r["id"] for r in self.results(*argv)]


class NormalizeTest(Fixture):
    def test_tone_placement_is_one_word(self) -> None:
        for old, new in (("hóa", "hoá"), ("thủy", "thuỷ"), ("khỏe", "khoẻ"), ("HÓA", "hoá")):
            self.assertEqual(xf.toned(old.casefold()), xf.toned(new), old)
        self.assertEqual(self.ids("hóa đơn"), self.ids("hoá đơn"))
        self.assertEqual(self.ids("hóa đơn")[0], "SEC-AAA-011")

    def test_different_tone_or_letter_is_another_word(self) -> None:
        self.assertNotEqual(xf.toned("hoá"), xf.toned("hoà"))
        self.assertNotEqual(xf.toned("mật"), xf.toned("mặt"))
        self.assertNotEqual(xf.toned("to"), xf.toned("tô"))
        self.assertEqual(self.find("bì mật")[0], 0)  # "mật" vẫn khớp
        self.assertEqual(self.find("bỉ")[0], 1)

    def test_no_diacritics_query(self) -> None:
        self.assertEqual(self.ids("hoa don")[0], "SEC-AAA-011")
        self.assertEqual(self.ids("dang nhap that bai")[0], "BE-BBB-001")
        self.assertEqual(xf.folded("đơn"), "don")

    def test_nfd_input(self) -> None:
        self.assertEqual(self.ids(unicodedata.normalize("NFD", "mật khẩu"))[0], "BE-BBB-002")

    def test_english_plural(self) -> None:
        self.assertEqual(
            [xf.toned(w) for w in ("dependencies", "logs", "class", "css", "gas", "log")],
            ["dependency", "log", "class", "css", "gas", "log"],
        )
        self.assertEqual(self.ids("dependency")[0], "BE-BBB-003")


class RankTest(Fixture):
    def test_exact_id_comes_alone_and_first(self) -> None:
        self.assertEqual(self.ids("sec-aaa-010"), ["SEC-AAA-010"])
        first = self.results("(SEC-AAA-010), mật khẩu")[0]
        self.assertEqual((first["id"], first["matched"][0]), ("SEC-AAA-010", "ID trọn SEC-AAA-010"))

    def test_id_prefix(self) -> None:
        self.assertEqual(self.ids("BE-BBB"), ["BE-BBB-001", "BE-BBB-002", "BE-BBB-003", "BE-BBB-004"])
        self.assertEqual(self.ids("sec-aaa-01"), ["SEC-AAA-010", "SEC-AAA-011", "SEC-AAA-012", "SEC-AAA-013"])
        self.assertEqual(self.ids("SEC")[0], "SEC-AAA-001")
        self.assertEqual(len(self.ids("SEC")), 6)

    def test_lowercase_single_word_is_text_not_prefix(self) -> None:
        self.assertEqual(self.find("sec")[0], 1)

    def test_exact_beats_prefix_given_both(self) -> None:
        found = self.ids("BE- BE-BBB-004")
        self.assertEqual(found[:2], ["BE-BBB-004", "BE-BBB-001"])

    def test_hyphenated_text_that_is_no_id_stays_text(self) -> None:
        self.assertEqual(self.ids("rate-limit")[0], "BE-BBB-003")

    def test_body_beats_note_and_retired_is_lowered(self) -> None:
        found = self.ids("bí mật log")
        self.assertEqual(found[0], "SEC-AAA-001")
        scores = {r["id"]: r["score"] for r in self.results("ghi bí mật vào log")}
        self.assertLess(scores["SEC-AAA-002"], scores["SEC-AAA-001"] / 2)

    def test_heading_is_searchable_without_the_generic_one(self) -> None:
        by_id = {r["id"]: r for r in self.results("SEC")}
        self.assertEqual(by_id["SEC-AAA-001"]["heading"], "")
        self.assertEqual(by_id["SEC-AAA-012"]["heading"], "Nhóm hoá đơn / Sâu hơn")
        self.assertEqual(by_id["SEC-AAA-013"]["heading"], "Tiếp nhận")
        self.assertIn("đề mục", " ".join(self.results("sâu hơn")[0]["matched"]))

    def test_synonym_both_directions_and_phrase(self) -> None:
        first = self.results("password")[0]
        self.assertEqual((first["id"], first["matched"]), ("BE-BBB-002", ["đồng nghĩa “mật khẩu”: mục"]))
        self.assertEqual(self.ids("giới hạn tốc độ")[0], "BE-BBB-003")
        self.assertEqual(self.ids("backup")[0], "BE-BBB-004")
        self.assertEqual(self.ids("đăng nhập")[0], "BE-BBB-001")

    def test_one_concept_counts_once(self) -> None:
        self.add("Giao diện theme.", "Giao diện theme dark, color scheme.")
        first, second = self.results("nền tối")
        self.assertEqual((len(first["matched"]), len(second["matched"])), (1, 1))

    def test_other_wording_is_worth_what_the_typed_words_would_be(self) -> None:
        self.add("Dùng theme.", "Nền.", *["Theme."] * 6)
        self.assertEqual(self.ids("nền tối")[-1], "ZZ-RANK-002")  # "theme" phổ biến vẫn trên một âm tiết rời
        self.add("Post-mortem.", "Sau đó.", "Sau cùng.")
        self.assertEqual(self.ids("rút kinh nghiệm sau")[0], "ZZ-RANK-001")

    def test_everyday_description_finds_the_framework_term(self) -> None:
        self.add("Mỗi màn hình có trạng thái rỗng.", "Màn hình.", "Trạng thái.")
        first = self.results("trang web này trống trơn")[0]
        self.assertEqual((first["id"], first["matched"]), ("ZZ-RANK-001", ["đồng nghĩa “trạng thái rỗng”: mục"]))
        self.assertEqual(self.ids("trang trong tron")[0], "ZZ-RANK-001")

    def test_description_may_be_split_by_a_few_words_only(self) -> None:
        keys = ["trang", "web", "của", "tôi", "chậm"]
        self.assertFalse(xf._near(keys, ("trang", "chậm")))
        self.assertTrue(xf._near(keys[1:], ("web", "chậm")))
        self.assertFalse(xf._near(keys, ("chậm", "trang")))
        self.assertTrue(xf._near(["sập", "rồi"], ("sập",)))

    def test_term_does_not_expand_to_the_description(self) -> None:
        self.add("Có trạng thái rỗng.", "Trang trống trơn.")
        self.assertEqual(self.ids("trạng thái rỗng"), ["ZZ-RANK-001"])

    def test_module_prose_about_the_question_lifts_its_items(self) -> None:
        for name, prose in (("a", "Không liên quan."), ("b", "Kho lạnh giữ thực phẩm; mất điện thì thực phẩm hỏng.")):
            item = f"{prose}\n\n- [ ] `ZZ-{name.upper()}-001` **MAY** Bảo quản thực phẩm."
            self.write(f"framework/{name}.md", DOC.format(title="Kho", body=item))
        self.assertEqual(self.ids("thực phẩm hỏng khi mất điện")[:2], ["ZZ-B-001", "ZZ-A-001"])

    def add(self, *texts: str) -> None:
        body = "\n".join(f"- [ ] `ZZ-RANK-{n:03}` **MAY** {t}" for n, t in enumerate(texts, start=1))
        self.write("framework/x.md", DOC.format(title="Hạng", body=body))

    def test_adjacent_syllables_beat_scattered_ones(self) -> None:
        self.add("Kho quỹ và tồn đọng.", "Tồn kho theo quỹ đọng.")
        self.assertEqual(self.ids("tồn kho"), ["ZZ-RANK-002", "ZZ-RANK-001"])

    def test_covering_more_of_the_query_beats_one_rare_word(self) -> None:
        self.add("Cá.", "Voi rừng.", "Rừng.", "Rừng.", "Rừng.", "Voi.", "Voi.", "Voi.")
        self.assertEqual(self.ids("cá voi rừng")[0], "ZZ-RANK-002")

    def test_long_item_needs_more_than_a_passing_word(self) -> None:
        self.add("Chim " + "lá " * 60, "Chim.")
        self.assertEqual(self.ids("chim"), ["ZZ-RANK-002", "ZZ-RANK-001"])

    def test_stopwords_alone_are_still_searched(self) -> None:
        self.assertEqual(self.ids("rồi")[0], "BE-BBB-001")

    def test_stopwords_do_not_score_alone(self) -> None:
        self.assertEqual(self.results("thế nào mật khẩu"), self.results("mật khẩu"))

    def test_order_is_deterministic_across_hash_seeds(self) -> None:
        argv = [
            str(ROOT / "scripts" / "xt.py"),
            "--framework",
            str(self.framework),
            "find",
            "--json",
            "bí mật đăng nhập log",
        ]
        seen = set()
        for seed in ("1", "2"):
            done = subprocess.run(
                [sys.executable, *argv],
                env={**os.environ, "PYTHONHASHSEED": seed},
                capture_output=True,
                check=True,
            )
            seen.add(done.stdout)
        self.assertEqual(len(seen), 1)


class ConceptTableTest(unittest.TestCase):
    def test_each_line_is_a_concept_the_framework_really_names(self) -> None:
        entries, _ = xf.load_entries(xt, ROOT / "framework")
        text = "\n".join(f" {' '.join(xf.words(v))} " for e in entries for v in e.fields.values())
        for names in xf.concepts():
            keys = [" ".join(xf.words(n)) for n in names]
            self.assertGreaterEqual(len(keys), 2, names)
            self.assertEqual(len(set(keys)), len(keys), names)
            self.assertTrue(all(keys), names)
            self.assertTrue(any(f" {k} " in text for k in keys), f"không cách gọi nào có trong khung: {names}")

    def test_each_symptom_leads_to_terms_the_framework_really_uses(self) -> None:
        entries, _ = xf.load_entries(xt, ROOT / "framework")
        text = "\n".join(f" {' '.join(map(xf.toned, xf.words(v)))} " for e in entries for v in e.fields.values())
        for told, meant in xf.symptoms():
            self.assertEqual(len(set(told)), len(told), told)
            self.assertTrue(all(map(xf.words, told)), told)
            missing = [term for term in meant if f" {' '.join(map(xf.toned, xf.words(term)))} " not in text]
            self.assertEqual(missing, [], told)


class FilterTest(Fixture):
    def test_level(self) -> None:
        self.assertEqual(self.ids("--level", "may"), ["SEC-AAA-011", "SEC-AAA-012", "SEC-AAA-013"])
        self.assertEqual(self.ids("--level", "SHOULD", "bí mật"), ["SEC-AAA-002"])

    def test_status(self) -> None:
        self.blueprint()
        self.assertEqual(self.ids("--status", "done"), ["SEC-AAA-001"])
        self.assertEqual(self.ids("--status", "skipped"), ["BE-BBB-001"])
        self.assertEqual(self.ids("--status", "open"), ["BE-BBB-003"])
        self.assertNotIn("SEC-AAA-001", self.ids("--status", "none"))
        self.assertEqual(self.ids("--status", "done", "--level", "must", "log"), ["SEC-AAA-001"])

    def test_status_shown_only_with_a_blueprint(self) -> None:
        self.assertIsNone(self.results("SEC-AAA-001")[0]["status"])
        self.blueprint()
        self.assertEqual(self.results("SEC-AAA-001")[0]["status"], "done")
        self.assertEqual(self.results("SEC-AAA-010")[0]["status"], "none")

    def test_status_without_blueprint_is_an_error(self) -> None:
        code, out, err = self.find("--status", "open")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--status cần blueprint", err)

    def test_explicit_blueprint(self) -> None:
        other = self.write("x/plan.md", "- [x] `BE-BBB-002` **MUST** Băm.\n")
        self.assertEqual(self.ids("--blueprint", str(other), "--status", "done"), ["BE-BBB-002"])
        code, _, err = self.find("--blueprint", str(self.root / "không-có.md"), "log")
        self.assertEqual(code, 2)
        self.assertIn("FileNotFoundError", err)

    def test_missing_or_bad_backlog_warns(self) -> None:
        self.write("BLUEPRINT.md", BLUEPRINT)
        code, _, err = self.find("log")
        self.assertEqual(code, 0)
        self.assertIn("không đọc được backlog BACKLOG.md", err)
        (self.root / "BACKLOG.md").write_bytes(b"\xff")
        self.assertIn("UnicodeDecodeError", self.find("log")[2])


class OutputTest(Fixture):
    def test_text_output(self) -> None:
        self.blueprint()
        code, out, _ = self.find("bí mật", "--limit", "1")
        self.assertEqual(code, 0)
        self.assertIn("SEC-AAA-001  MUST  [done]  12-security/secrets.md:11", out)
        self.assertIn("khớp: bí: mục", out)
        self.assertIn("1/", out.splitlines()[-1])

    def test_scale_no_reason_and_long_text(self) -> None:
        self.write("framework/x.md", DOC.format(title="Dài", body="- [ ] `ZZ-LONG-001` **MUST@L** " + "dài " * 80))
        code, out, _ = self.find("--level", "must")
        self.assertEqual(code, 0)
        self.assertNotIn("khớp:", out)
        self.assertIn("ZZ-LONG-001  MUST@L  x.md:11", out)
        long = next(line for line in out.splitlines() if line.startswith("  dài"))
        self.assertTrue(long.endswith("…"))
        self.assertLessEqual(len(long), xf.TEXT_SHOWN + 3)

    def test_default_limit_is_ten_and_total_is_reported(self) -> None:
        body = "\n".join(f"- [ ] `ZZ-MANY-{n:03}` **MAY** Kho." for n in range(1, 13))
        self.write("framework/x.md", DOC.format(title="Nhiều", body=body))
        data = json.loads(self.find("--json", "kho")[1])
        self.assertEqual((data["query"], data["total"], len(data["results"])), ("kho", 12, 10))

    def test_empty_result(self) -> None:
        code, out, err = self.find("zzzqqq")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("không có yêu cầu nào khớp “zzzqqq”", err)
        code, out, _ = self.find("--json", "zzzqqq")
        self.assertEqual((code, json.loads(out)), (1, {"query": "zzzqqq", "total": 0, "results": []}))

    def test_bad_arguments_exit_2(self) -> None:
        for argv in ((), ("",), ("?!",), ("x", "--limit", "0"), ("x", "--limit", "a"), ("x", "--level", "CAN")):
            code, out, err = self.find(*argv)
            self.assertEqual((code, out), (2, ""), argv)
            self.assertTrue(err, argv)

    def test_broken_frontmatter_warns(self) -> None:
        self.write("framework/hong.md", "không frontmatter\n")
        code, _, err = self.find("log")
        self.assertEqual(code, 0)
        self.assertIn("⚠ hong.md", err)

    def test_unreadable_framework_exits_2(self) -> None:
        (self.framework / "hong.md").write_bytes(b"\xff")
        code, out, err = self.find("log")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("không đọc được", err)

    def test_framework_without_items_exits_2(self) -> None:
        self.framework = self.root / "không-có"
        code, out, err = self.find("log")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("không có mục yêu cầu nào", err)


class WiringTest(Fixture):
    def test_register_adds_the_subcommand(self) -> None:
        parser = argparse.ArgumentParser()
        xf.register(parser.add_subparsers(), xt)
        args = parser.parse_args(["find", "mật khẩu", "--json"])
        args.framework = self.framework
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(args.fn(args), 0)
        self.assertEqual(json.loads(out.getvalue())["results"][0]["id"], "BE-BBB-002")

    def test_real_repo_through_the_command_line(self) -> None:
        cmd = [sys.executable, str(ROOT / "scripts" / "xt.py"), "find", "--json", "SEC-SECRET-007"]
        done = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual([r["id"] for r in json.loads(done.stdout)["results"]], ["SEC-SECRET-007"])

    def test_every_framework_item_is_searchable(self) -> None:
        entries, errors = xf.load_entries(xt, ROOT / "framework")
        self.assertEqual(errors, [])
        self.assertEqual(len({e.id for e in entries}), len(entries))
        self.assertGreater(len(entries), 1000)


if __name__ == "__main__":
    unittest.main()
