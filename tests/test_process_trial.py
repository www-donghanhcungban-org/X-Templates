"""T-5903. Cặp đối chứng trên hai bộ bản sao sạch."""

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

SOURCE = Path(__file__).parent / "fixtures/process/trial/scenario.py"
SPEC = importlib.util.spec_from_file_location("trial_fixture", SOURCE)
assert SPEC and SPEC.loader
trial = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(trial)


class ProcessTrialTest(unittest.TestCase):
    def test_pairs(self):
        with TemporaryDirectory() as directory:
            results = trial.experiment(Path(directory))
        self.assertEqual(
            set(results),
            {f"{repeat}-{label}" for repeat in (1, 2) for label in ("site", "billing", "internal")},
        )
        for run, phases in results.items():
            with self.subTest(run=run):
                self.assertEqual(
                    phases,
                    {
                        "clean": {"component": True, "journey": True},
                        "fault": {"component": True, "journey": False},
                        "recovered": {"component": True, "journey": True},
                    },
                )
