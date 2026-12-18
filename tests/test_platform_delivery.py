"""D-884: đo theo đề, đọc đúng blueprint và tách bằng chứng từng nền tảng."""

import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "framework/templates"
NATIVE = TEMPLATES / "ui-gates/native-evidence.py"
BENCH = runpy.run_path(str(ROOT / "docs/ops/design-first-bench/platforms.py"))


class PlatformDeliveryTest(unittest.TestCase):
    def test_context_reads_both_files_without_promoting_backlog(self):
        select = runpy.run_path(str(TEMPLATES / "task-context.py"))["select"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "app.md"
            path.write_text("- [x] `ARC-INT-002` **MUST** x\n  tiếp\n- [ ] `OTHER-001` y\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                select(path, ["retry"])
            other = path.with_name("app-BACKLOG.md")
            other.write_text("- [ ] `BE-API-008` **SHOULD** z", encoding="utf-8")
            lines = select(path, ["retry"])
            self.assertIn("tiếp", lines)
            self.assertNotIn("OTHER", lines)
            self.assertIn("**SHOULD**", lines)
            self.assertIn("app-BACKLOG.md:1", lines)
            other.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            with self.assertRaises(ValueError):
                select(path, ["ARC-INT-002"])

    def test_native_manifest_binds_target_commit_and_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "runner").write_bytes(b"synthetic report")
            image = root / "image"
            image.write_bytes(b"synthetic image")
            run = root / "run.json"
            receipt = root / "receipt.json"
            spec = dict(
                os="fixture",
                build="1",
                commit="a" * 40,
                fixture="v1",
                task="save",
                result="pass",
                report="runner",
                image="image",
            )

            def invoke(mode, target, code=0, commit="a" * 40):
                cmd = [
                    sys.executable,
                    str(NATIVE),
                    mode,
                    str(run if mode == "build" else receipt),
                    "--target",
                    target,
                    "--commit",
                    commit,
                ]
                result = subprocess.run(cmd, capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)
                return result.stdout

            for target in ("ios", "android", "windows", "macos", "linux"):
                config = (
                    dict(device="test", runtime="physical", text_size="large")
                    if target in ("ios", "android")
                    else dict(window="900x600", scale="2", input="keyboard")
                )
                run.write_text(json.dumps(dict(spec, target=target, **config)), encoding="utf-8")
                receipt.write_bytes(invoke("build", target))
                invoke("check", target)
                invoke("check", target, 2, "b" * 40)
            invoke("check", "ios", 2)
            image.write_bytes(b"changed")
            invoke("check", "linux", 2)
            data = json.loads(run.read_bytes())
            data["result"] = "fail"
            run.write_text(json.dumps(data), encoding="utf-8")
            receipt.write_bytes(invoke("build", "linux", 1))
            invoke("check", "linux", 1)
            data["image"] = str(image)
            run.write_text(json.dumps(data), encoding="utf-8")
            invoke("build", "linux", 2)

    def test_pairs_weight_cases_not_repetitions(self):
        def arm(n):
            return dict(dict.fromkeys(BENCH["METRICS"], n), passed=True, evidence="fixture")

        rows = [
            dict(case=c, repeat=i, a=arm(2), b=arm(n)) for c, i, n in (("news", 1, 1), ("news", 2, 1), ("job", 1, 5))
        ]
        rows[2]["b"]["passed"] = False
        result = BENCH["compare"](rows)
        self.assertEqual(result["mean_delta_b_minus_a"]["errors"], 1)
        self.assertEqual(result["failed"], [["job", 1, "b"]])
        self.assertEqual(len(result["missing"]), 8)
        with self.assertRaises(ValueError):
            BENCH["compare"](rows + rows)
        for invalid in (True, -1, float("nan")):
            rows[0]["a"]["input_tokens"] = invalid
            with self.assertRaises(ValueError):
                BENCH["compare"](rows)
