"""Gói `web-app-ts` (ADR-0192): khai báo tài nguyên một lần, mỗi lớp bảo vệ có ca bỏ lớp đó, CI chạy đủ các ca."""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import pack_mutants
import xt_reuse

PACK = ROOT / "framework/templates/packs/web-app-ts"
STARTER = PACK / "starter"
WORKFLOW = ROOT / ".github/workflows/pack-web-app.yml"

# Vitest giả: ghi báo cáo có một test đỏ khi tệp `guard.txt` mất chữ `giữ`, mọi test xanh khi còn.
STUB = """
import pathlib, sys
report = pathlib.Path(sys.argv[-1].split("=", 1)[1])
text = pathlib.Path("guard.txt").read_text(encoding="utf-8")
if "treo" in text:
    raise SystemExit(1)
failure = "" if "giữ" in text else "<failure/>"
report.write_text(f'<testsuite><testcase name="lớp được giữ">{failure}</testcase></testsuite>', encoding="utf-8")
"""


class StarterTest(unittest.TestCase):
    def test_one_resource_is_one_short_file(self) -> None:
        """Mốc của T-5849: thêm một tài nguyên dưới 60 dòng, và không tệp nào khác nhắc tên trường của nó."""
        customers = (STARTER / "src/resources/customers.ts").read_text(encoding="utf-8")
        self.assertLess(len(customers.splitlines()), 60)
        fields = re.findall(r"(?m)^    (\w+): ", customers)
        self.assertGreaterEqual(len(fields), 5)
        code = [p for p in (STARTER / "src").rglob("*.ts*") if p.name != "customers.ts"]
        for path in code:
            text = path.read_text(encoding="utf-8")
            for field in ("full_name", "debt", "remark"):
                self.assertIn(field, fields)
                self.assertNotIn(field, text, path.name)

    def test_starter_has_no_reuse_debt(self) -> None:
        parser = argparse.ArgumentParser()
        xt_reuse.register(parser.add_subparsers())
        args = parser.parse_args(["reuse-check", "--root", str(STARTER), "--strict"])
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(args.fn(args), 0, out.getvalue())

    def test_tailwind_scans_source_only(self) -> None:
        """Để mặc định thì Tailwind đọc cả `.data/` đang được ghi và bản dev treo ở bước biên dịch."""
        css = (STARTER / "src/app/globals.css").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'(?m)^@import "tailwindcss".*$', css), ['@import "tailwindcss" source("..");'])

    def test_every_resource_has_a_migration(self) -> None:
        index = (STARTER / "src/resources/index.ts").read_text(encoding="utf-8")
        names = re.findall(r'from "\./(\w+)\.ts"', index)
        migrations = {p.stem[5:] for p in (STARTER / "migrations").glob("*.sql")}
        self.assertLessEqual({name for name in names if name != "define"}, migrations)


class MutantTest(unittest.TestCase):
    def test_every_case_removes_one_layer_and_names_a_real_test(self) -> None:
        tests = "\n".join(p.read_text(encoding="utf-8") for p in (STARTER / "test").glob("*.ts"))
        names = set(re.findall(r'\bit\("([^"]+)"', tests))
        cases = pack_mutants.load(PACK)
        listed = json.loads((PACK / "mutants.json").read_text(encoding="utf-8"))["mutants"]
        self.assertEqual(len(cases), len(listed), "id trùng")
        self.assertGreaterEqual(len(cases), 15)
        for mid, case in cases.items():
            with self.subTest(mid):
                source = (STARTER / case["file"]).read_text(encoding="utf-8")
                self.assertEqual(source.count(case["find"]), 1)
                self.assertNotEqual(case["find"], case["replace"])
                self.assertIn(case["expect_fail"], names)

    def sweep(self, *cases: tuple[str, str]) -> tuple[list[str], str]:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / "stub.py").write_text(STUB, encoding="utf-8")
        (base / "guard.txt").write_text("giữ một\n", encoding="utf-8")
        mutants = [
            {"id": f"ca-{n}", "file": "guard.txt", "find": find, "replace": new, "expect_fail": "lớp được giữ"}
            for n, (find, new) in enumerate(cases)
        ]
        (base / "mutants.json").write_text(json.dumps({"mutants": mutants}), encoding="utf-8")
        with (
            mock.patch.object(pack_mutants, "VITEST", (sys.executable, str(base / "stub.py"))),
            redirect_stdout(io.StringIO()) as out,
        ):
            code = pack_mutants.main(["sweep", str(base), str(base)])
            problems = pack_mutants.sweep(base, base)
        self.assertEqual(code, 1 if problems else 0)
        self.assertEqual((base / "guard.txt").read_text(encoding="utf-8"), "giữ một\n", "tệp phải về nguyên bản")
        self.assertFalse((base / "junit.xml").exists())
        return problems, out.getvalue()

    def test_sweep_runs_only_the_named_test(self) -> None:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / "guard.txt").write_text("giữ", encoding="utf-8")
        case = {"id": "a", "file": "guard.txt", "find": "giữ", "replace": "bỏ", "expect_fail": "đủ (cả hai) a.b"}
        (base / "mutants.json").write_text(json.dumps({"mutants": [case]}), encoding="utf-8")
        with mock.patch.object(pack_mutants.subprocess, "run") as run, redirect_stdout(io.StringIO()):
            pack_mutants.sweep(base, base)
        self.assertEqual(run.call_args.args[0][-3:-1], ["-t", r"đủ \(cả hai\) a\.b"])

    def test_sweep_accepts_only_caught_cases(self) -> None:
        self.assertEqual(self.sweep(("giữ", "bỏ"))[0], [])
        problems, out = self.sweep(("giữ", "bỏ"), ("một", "hai"), ("giữ", "treo"), ("không có", "x"))
        self.assertEqual(len(problems), 3)
        self.assertIn("ca-1 SỐNG SÓT", problems[0])
        self.assertIn("ca-2: vitest không ghi báo cáo", problems[1])
        self.assertIn("xuất hiện 0 lần", problems[2])
        self.assertIn("✓ ca-0", out)

    def test_ci_runs_both_databases_every_case_and_the_production_flow(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("\npermissions:\n  contents: read\n", text)
        self.assertNotIn("secrets.", text)
        for command in (
            "--new --pack web-app-ts",
            "reuse-check --strict",
            "dev-task.sh gate-par",
            'TEST_DATABASE_URL="$ADMIN_URL" pnpm test\n',
            'pack_mutants.py sweep framework/templates/packs/web-app-ts "$APP"',
            "grep -F startup_refused",
            "tests_e2e/app_flow.py --url",
        ):
            with self.subTest(command):
                self.assertIn(command, text)
        image = re.compile(r"image: (postgres:\S+)")
        other = (ROOT / ".github/workflows/pack-web-api.yml").read_text(encoding="utf-8")
        self.assertEqual(image.findall(text), image.findall(other))


if __name__ == "__main__":
    unittest.main()
