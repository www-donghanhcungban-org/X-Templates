"""T-5297 (AUD-HAR-714, 730, 731, 734): trần reviewer khớp theo bậc thật của `model-tiers.json` (danh sách đóng, D-611),
dấu đỉnh không trùng phần chung của nhà cung cấp, doctor chỉ coi họ Claude thật, `.pyz` mang bảng bậc.

Đối chứng: mọi tên hợp lệ sinh từ bảng (NFKC, hoa/thường, tiền tố nhà cung cấp, hậu tố ngày/phiên bản/ngữ cảnh) vẫn
vào trần — siết luật không được từ chối oan reviewer hợp lệ hiện nay."""

from __future__ import annotations

import copy
import itertools
import json
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock
import zipfile
import zlib
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import xt
import xt_pack
import xt_review_ceiling as rc
import xt_tiers

TABLE = json.loads(xt_tiers.table_path(SCRIPTS).read_text(encoding="utf-8"))
SUFFIXES = ("", "-20261101", "@20261101", "-2026-11-01", "-v1", "-v1:0", "[1m]", "-20261101-v1:0")


def fullwidth(text: str) -> str:
    """Chữ/số ASCII sang toàn khổ: NFKC đưa về như cũ."""
    return "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text)


def base_names(doc: dict[str, Any], tier: str = "top-1") -> Iterator[tuple[str, str]]:
    """(nhà cung cấp, tên) hợp lệ của bậc `tier` mỗi nhà, sinh từ bảng: bí danh, ID, tên hiển thị, có/không tiền tố."""
    for vendor, table in doc["vendors"].items():
        item = table[tier]
        ident, alias = item["id"], item.get("alias")
        names = {ident, f"{vendor}/{ident}", ident.replace("-", " ").title()}
        if alias:
            pre, _, post = ident.partition(alias)
            version = ".".join(p for p in post.split("-") if p)
            names |= {alias, f"{alias.title()} {version}", f"{pre.strip('-').title()} {alias.title()} {version}"}
            names |= {f"{pre}{alias}", f"{alias}{post}"}
        for name in sorted(names):
            yield vendor, name


def variants(name: str) -> Iterator[str]:
    """Biến thể người khai trung thực có thể ghi: hoa/thường, toàn khổ (NFKC), hậu tố ngày/phiên bản/ngữ cảnh."""
    for case, suffix in itertools.product((str, str.upper, str.lower, fullwidth), SUFFIXES):
        yield case(name) + suffix


class AtCeilingStrictTest(unittest.TestCase):
    """AUD-HAR-714: chỉ model đúng bậc `top-1` của bảng; tên chỉ chứa chữ của bí danh hay đời cũ không vào trần."""

    def ok(self, model: str | None, effort: str | None = "high") -> bool:
        return rc.at_ceiling(model, effort, xt.MODEL_TABLE, xt.model_family)

    def test_old_or_lookalike_names_are_not_at_ceiling(self):
        for model in (
            "magnum-opus-72b",
            "claude-opus-4-1",
            "claude-opus-4-1-20250805",
            "anthropic/claude-opus-4-1",
            "Opus 4.1",
            "opus-4",
            "claude-opus-5",
            "claude-opus-5-6",
            "opus-5-5-5",
            "opusx",
            "my-opus",
            "evil/claude-opus-5-5",  # tiền tố không phải nhà cung cấp của ID theo bảng (AUD-HAR-727)
            "openai/claude-opus-5-5",
            "anthropic/gpt-6.2-sol",
            "gpt-6.2-sol-mini",
            "gpt-6.2-sol-20261101-fable",
            "claude-opus-5-5-fable",
            "claude-opus-5-5x",
            "claude-opus-5-5-20261",  # không phải hậu tố ngày đủ 8 số
            "sonnet",
            "claude-sonnet-5-5",
        ):
            with self.subTest(model=model):
                self.assertFalse(self.ok(model), model)
                self.assertFalse(self.ok(model, "xhigh"), model)

    def test_routed_and_bedrock_ids_are_at_ceiling(self):
        """AUD-HAR-842: ID khai trung thực qua Bedrock/bộ định tuyến không bị từ chối oan; nhà cung cấp sai vẫn từ chối."""
        for model in (
            "us.anthropic.claude-opus-5-5-v1:0",
            "anthropic.claude-opus-5-5-20261101-v1:0",
            "global.anthropic.claude-opus-5-5",
            "openrouter/anthropic/claude-opus-5-5",
            "claude-opus-5.5",
            "us-gov.anthropic.claude-opus-5-5-v1:0",
            "apac.anthropic.claude-opus-5-5",
            "global.openai.gpt-6.2-sol",  # vùng đóng + nhà cung cấp của họ gpt
            "openai.gpt-6.2-sol",  # không vùng: `openai.` đọc là nhà cung cấp, đúng nhà cung cấp của họ
        ):
            with self.subTest(model=model):
                self.assertTrue(self.ok(model), model)
        for model in (
            "us.openai.claude-opus-5-5-v1:0",
            "us.anthropic.claude-opus-4-1-v1:0",
            "x/us.anthropic.claude-opus-5-5",
            "openrouter/openai/claude-opus-5-5",
            "anthropic.magnum-opus-72b",
            # Review lát F: vùng Bedrock chỉ theo danh sách đóng — từ 2–6 chữ bất kỳ (tên họ) không phải vùng.
            "haiku.anthropic.claude-opus-5-5",
            "sonnet.anthropic.claude-opus-5-5",
            "mythos.anthropic.opus",
            "a.anthropic.claude-opus-5-5",
            "us_gov.anthropic.claude-opus-5-5",
            # Đoạn nhà cung cấp rỗng (`//`) không phải "không có nhà cung cấp".
            "openai//claude-opus-5-5",
            "anthropic//claude-opus-5-5",
            "anthropic//gpt-6.2-sol",
            "evil//gpt-6.2-sol",
            # `openai.` là nhà cung cấp, không phải vùng: nhà cung cấp sai vẫn từ chối.
            "global.anthropic.gpt-6.2-sol",
            "openai.claude-opus-5-5",
        ):
            with self.subTest(model=model):
                self.assertFalse(self.ok(model), model)

    def test_every_valid_variant_from_the_table_is_still_at_ceiling(self):
        """Đối chứng: tên `top-1` sinh từ bảng và mọi biến thể đều vào trần ở cả `high` và `xhigh`."""
        count = 0
        for _vendor, name in base_names(TABLE):
            for model in variants(name):
                count += 1
                with self.subTest(model=model):
                    self.assertTrue(self.ok(model), model)
                    self.assertTrue(self.ok(model, "xhigh"), model)
                    self.assertFalse(self.ok(model, "max"), model)
                    self.assertFalse(self.ok(model, "medium"), model)
        self.assertGreater(count, 200)

    def test_valid_variants_pass_the_whole_clean_path(self):
        """Cùng chuỗi kiểm với `pr reviewed --clean` (năng lực + trần): reviewer `top-1` nhận người viết bậc cao nhất.
        Chữ toàn khổ không có ở đây: nhận diện họ (`_review_models_error`, `re.A`, review #247) từ chối từ trước."""
        for _vendor, name in base_names(TABLE):
            for model in (name, name.upper() + "-20261101", name.lower() + "[1m]", name + "-v1:0"):
                with self.subTest(model=model):
                    record = {"clean": True, "reviewer_model": model, "author_model": "claude-fable-5-2"}
                    record.update(reviewer_effort="high", author_effort="max")
                    self.assertIsNone(xt.review_capability_error(model, "claude-fable-5-2", "high", "max"))
                    self.assertTrue(xt._ledger_clean_valid(record), model)

    def test_changing_any_version_digit_leaves_the_ceiling(self):
        """Thuộc tính: đổi một chữ số của tên hợp lệ (đời khác) thì không còn ở trần."""
        for _vendor, name in base_names(TABLE):
            for i, c in enumerate(name):
                if not c.isdigit():
                    continue
                other = name[:i] + str((int(c) + 1) % 10) + name[i + 1 :]
                with self.subTest(model=other):
                    self.assertFalse(self.ok(other), other)

    def test_other_tiers_of_the_table_are_not_at_ceiling(self):
        for tier in ("bottom", "top-2", "top"):
            for _vendor, name in base_names(TABLE, tier):
                for model in (name, name.upper() + "-20261101"):
                    with self.subTest(tier=tier, model=model):
                        self.assertFalse(self.ok(model), model)

    def test_hand_built_table_without_ids_accepts_the_bare_family(self):
        """Bảng dựng tay (không có `ids`): họ bí danh chỉ nhận đúng bí danh; họ ID nhận ID."""
        claude = {"haiku": "anthropic", "sonnet": "anthropic", "opus": "anthropic", "fable": "anthropic"}
        tiers = xt_tiers.Tiers({"haiku": 1, "sonnet": 2, "opus": 3, "fable": 4}, {"acme-pro": 1}, claude, True)
        self.assertTrue(rc.at_ceiling("opus", "high", tiers, xt.model_family))
        self.assertTrue(rc.at_ceiling("Opus-20261101", "high", tiers, xt.model_family))
        self.assertFalse(rc.at_ceiling("claude-opus-5-5", "high", tiers, xt.model_family))
        no_ids = types.SimpleNamespace(
            by_alias=dict(tiers.by_alias), by_id={}, vendor=claude
        )  # như `_NO_TABLE` của xt.py
        self.assertTrue(rc.at_ceiling("opus", "high", no_ids, xt.model_family))
        self.assertFalse(rc.at_ceiling("opus", "high", xt._NO_TABLE, xt.model_family))

    def test_build_records_the_id_of_every_family(self):
        tiers = xt_tiers.build(TABLE)
        self.assertEqual(tiers.ids["opus"], "claude-opus-5-5")
        self.assertEqual(tiers.ids["gpt-6.2-sol"], "gpt-6.2-sol")
        self.assertEqual(xt_tiers.EMPTY.ids, {})


class SignatureTest(unittest.TestCase):
    """AUD-HAR-730: dấu đỉnh không được là phần chung với model khác của cùng nhà cung cấp (`acme-xl` → `acme`)."""

    def table(self) -> xt_tiers.Tiers:
        doc = copy.deepcopy(TABLE)
        doc["vendors"]["acme"] = {t: {"id": f"acme-{s}"} for t, s in zip(doc["tiers"], ("s", "m", "l", "xl"))}
        tiers = xt_tiers.build(doc)
        self.assertTrue(tiers.ok)
        self.enterContext(unittest.mock.patch.multiple(xt, MODEL_TABLE=tiers))
        return tiers

    def test_vendor_prefix_is_not_a_frontier_mark(self):
        tiers = self.table()
        for model in ("acme-l", "acme-m", "acme-s", "ACME L", "acme/acme-l"):
            with self.subTest(model=model):
                self.assertFalse(rc.is_top_model(model, tiers, xt.model_family), model)
        self.assertTrue(rc.at_ceiling("acme-l", "high", tiers, xt.model_family))
        for model in ("acme-xl", "ACME XL", "acme-xl-preview", "vendor/acme_xl"):
            with self.subTest(model=model):
                self.assertTrue(rc.is_top_model(model, tiers, xt.model_family), model)
                self.assertFalse(rc.at_ceiling(model, "high", tiers, xt.model_family), model)

    def test_distinct_signatures_still_catch_abbreviations(self):
        """Đối chứng: dấu riêng của đỉnh (`astra`, `fable`) vẫn bắt tên viết tắt sau khi siết."""
        tiers = xt.MODEL_TABLE
        for model in ("GPT Astra", "astra-gpt-6.2", "gpt-6.2-astra-preview", "claude-fable", "Fable 5.2"):
            with self.subTest(model=model):
                self.assertTrue(rc.is_top_model(model, tiers, xt.model_family), model)
        self.assertEqual(rc._signature("gpt-6.2-astra", ["gpt-6.2-sol", "gpt-6-luna"]), "astra")
        self.assertEqual(rc._signature("acme-xl", ["acme-l"]), "")
        self.assertEqual(rc._signature("acme-ultra-xl", ["acme-l"]), "ultra")  # đoạn riêng gần cuối nhất


class DoctorClaudeFamilyTest(unittest.TestCase):
    """AUD-HAR-731: `model` của settings chỉ hợp lệ khi thuộc họ Claude thật của bảng; bảng rỗng không in "()"."""

    def findings(self, model: str, tiers: Any) -> list[str]:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / ".claude").mkdir()
        (base / ".claude" / "settings.json").write_text(json.dumps({"model": model}), encoding="utf-8")
        with unittest.mock.patch.multiple(xt, MODEL_TABLE=tiers):
            return [f.msg for f in xt._doctor_harness_settings(base)]

    def test_alias_of_another_vendor_is_not_claude(self):
        doc = copy.deepcopy(TABLE)
        doc["vendors"]["openai"]["top-1"]["alias"] = "sol"
        tiers = xt_tiers.build(doc)
        self.assertEqual(tiers.vendor["sol"], "openai")
        [msg] = self.findings("sol", tiers)
        self.assertIn("`model` ngoài họ của khung", msg)
        self.assertIn("(haiku, sonnet, opus, fable)", msg)
        self.assertNotIn("sol,", msg)
        self.assertEqual(self.findings("opus", tiers), [])  # đối chứng: họ Claude vẫn qua

    def test_empty_table_skips_the_model_check(self):
        """Bảng rỗng: doctor đã cảnh báo bảng (ADR-0134); không cảnh báo thêm với danh sách "()"."""
        for model in ("opus", "gpt-6.2-sol"):
            with self.subTest(model=model):
                self.assertEqual(self.findings(model, xt_tiers.EMPTY), [])
        self.assertEqual(rc.claude_families(xt_tiers.EMPTY), [])
        self.assertEqual(rc.claude_families(xt.MODEL_TABLE), ["haiku", "sonnet", "opus", "fable"])


class ArtifactTableTest(unittest.TestCase):
    """AUD-HAR-734: `.pyz` mang `model-tiers.json`; nạp `xt` từ artefact thì bảng bậc đủ (không rỗng)."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="xt-")))

    def test_real_artifact_carries_the_table(self):
        out = self.tmp / "dist" / "xt.pyz"
        xt_pack.build(SCRIPTS, out, strict=True)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.read(xt_pack.TABLE_MEMBER), xt_tiers.table_path(SCRIPTS).read_bytes())
        code = "import sys, xt; print(xt.MODEL_TABLE.ok, sorted(xt.MODEL_TIER)[:1], xt.in_artifact())"
        r = subprocess.run(
            [sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(out)!r}); {code}"],
            capture_output=True,
            text=True,
            check=False,
            cwd=self.tmp,
        )
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "True ['fable'] True"), r.stderr)

    def fake(self, with_table: bool) -> Path:
        s = self.tmp / "src" / "scripts"
        s.mkdir(parents=True)
        (s / "xt.py").write_text("def main():\n    return 0\n", encoding="utf-8")
        if with_table:
            table = xt_tiers.table_path(s)
            table.parent.mkdir(parents=True)
            table.write_text("{}", encoding="utf-8")
        return s

    def test_table_is_optional_unless_strict(self):
        s = self.fake(with_table=False)
        names = [n for n, _ in xt_pack.entries(s)]
        self.assertNotIn(xt_pack.TABLE_MEMBER, names)
        with unittest.mock.patch.object(xt_pack, "ARTIFACT_SCRIPTS", ("xt.py",)):
            with unittest.mock.patch.object(xt_pack, "PACKAGES", ()):
                (s.parent / "VERSION").write_text("1\n", encoding="utf-8")
                with self.assertRaisesRegex(xt_pack.PackError, "model-tiers.json"):
                    xt_pack.entries(s, strict=True)
                xt_tiers.table_path(s).parent.mkdir(parents=True)
                xt_tiers.table_path(s).write_text("{}", encoding="utf-8")
                self.assertIn(xt_pack.TABLE_MEMBER, [n for n, _ in xt_pack.entries(s, strict=True)])

    def test_load_reads_the_table_from_a_zip(self):
        good = self.tmp / "good.pyz"
        with zipfile.ZipFile(good, "w") as z:
            z.writestr(xt_pack.TABLE_MEMBER, json.dumps(TABLE))
        self.assertTrue(xt_tiers.load(good).ok)
        missing = self.tmp / "missing.pyz"
        with zipfile.ZipFile(missing, "w") as z:
            z.writestr("xt.py", "")
        self.assertIs(xt_tiers.load(missing), xt_tiers.EMPTY)
        broken = self.tmp / "broken.pyz"
        broken.write_bytes(b"not a zip")
        self.assertIs(xt_tiers.load(broken), xt_tiers.EMPTY)
        for exc in (zlib.error("bad"), NotImplementedError("method"), RuntimeError("encrypted")):  # AUD-HAR-842 (2)
            with self.subTest(exc=type(exc).__name__):
                with unittest.mock.patch.object(zipfile.ZipFile, "read", side_effect=exc):
                    self.assertIs(xt_tiers.load(good), xt_tiers.EMPTY)
        self.assertEqual(xt_pack.TABLE_MEMBER, "/".join(xt_tiers.TABLE_REL))


if __name__ == "__main__":
    unittest.main()
