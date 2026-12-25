"""T-5893. Chạy giao bản, canary, và lùi qua artifact và snapshot tạm."""

import importlib.util
import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCENARIO = Path(__file__).parent / "fixtures/process/delivery/release.py"
SPEC = importlib.util.spec_from_file_location("delivery_fixture", SCENARIO)
assert SPEC and SPEC.loader
fixture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture)


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.base = self.write("base.json", {"version": 1, "latency_ms": 12})
        self.candidate = self.write("candidate.json", {"version": 2, "latency_ms": 20})
        self.data = self.write("data.json", {"at": 8, "items": ["A", "B"]})
        self.source = "build-of-source-2"

    def write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value))
        return path

    def receipt(self):
        return {
            "source": self.source,
            "digest": fixture.digest(self.candidate),
            "stages": {"unit": 0, "integration": 0, "e2e": 0, "load": 0},
        }

    def release(self, receipt, *, count=100):
        return fixture.release(self.base, self.candidate, self.data, receipt, self.source, count=count)

    def test_evidence_and_healthy_promotion(self):
        receipt = fixture.check_build(self.candidate, self.data, self.source, 2, ["A", "B"])
        self.assertEqual(receipt, self.receipt())
        wrong_version = fixture.check_build(self.candidate, self.data, self.source, 3, ["A", "B"])
        self.assertEqual(self.release(wrong_version), (self.base, "NO-GO", ["evidence-invalid"]))
        for overrides in [
            {"source": "stale"},
            {"digest": "other"},
            {"stages": {"unit": 0, "integration": 0, "e2e": 0}},
            {"stages": {"unit": 0, "integration": 0, "e2e": 1, "load": 0}},
        ]:
            with self.subTest(overrides=overrides):
                self.assertEqual(self.release({**receipt, **overrides}), (self.base, "NO-GO", ["evidence-invalid"]))
        routes, errors, samples = fixture.observe(self.base, self.candidate, self.data, 100)
        self.assertEqual((dict(routes), errors, samples), ({"base": 90, "candidate": 10}, 0, [20] * 10))
        artifact, state, alerts = self.release(receipt)
        self.assertEqual((artifact, state, alerts), (self.candidate, "GO", []))
        self.assertEqual(fixture.serve(artifact, self.data), (2, ["A", "B"], 20))
        self.assertEqual(self.release(receipt, count=5), (self.base, "NO-GO", ["canary-slo"]))

    def test_failed_canary_and_restored_snapshot(self):
        snapshot = self.root / "copy.json"
        shutil.copyfile(self.data, snapshot)
        self.write(self.candidate.name, {"version": 2, "latency_ms": 51})
        self.assertEqual(self.release(self.receipt()), (self.base, "NO-GO", ["canary-slo"]))
        self.candidate.write_text("{")
        routes, errors, _ = fixture.observe(self.base, self.candidate, self.data, 100)
        self.assertEqual(errors, routes["candidate"])
        artifact, state, alerts = self.release(self.receipt())
        self.assertEqual((artifact, state, alerts), (self.base, "NO-GO", ["canary-slo"]))
        self.data.write_text("{")
        with self.assertRaises(ValueError):
            fixture.serve(artifact, self.data)
        with self.assertRaises(ValueError):
            fixture.restore(snapshot, self.data, disruption=10, recovered=9)
        metrics = fixture.restore(snapshot, self.data, disruption=10, recovered=22)
        self.assertEqual(metrics, {"rpo": 2, "rto": 12})
        self.assertLessEqual(metrics["rpo"], 5)
        self.assertLessEqual(metrics["rto"], 15)
        self.assertEqual(fixture.serve(artifact, self.data), (1, ["A", "B"], 12))
        self.assertEqual(self.data.read_bytes(), snapshot.read_bytes())
