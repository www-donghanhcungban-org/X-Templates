"""T-5890: chạy lát tra cứu và đối chiếu chuỗi quyết định G0–G5."""

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures/process/discovery"


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def basic_errors(brief):
    errors = []
    for name in ("problem", "segment"):
        if not nonempty(brief.get(name)):
            errors.append(name)
    alternatives = brief.get("alternatives", [])
    if len({a for a in alternatives if nonempty(a)}) < 2:
        errors.append("alternatives")
    for name, fields in {
        "metric": ("event", "baseline", "target", "unit", "due"),
        "cost": ("limit", "currency", "window"),
        "decision": ("id", "document", "chosen", "rejected", "reason", "rollback"),
        "diagram": ("actor", "component", "dependency", "optional"),
        "setup": ("required_config", "fallback", "command"),
        "handover": ("document", "owner"),
    }.items():
        item = brief.get(name) or {}
        if any(item.get(field) is None or item.get(field) == "" for field in fields):
            errors.append(name)
    if not brief.get("assumptions") or any(
        any(not nonempty(a.get(k)) for k in ("id", "claim", "verify", "due")) for a in brief["assumptions"]
    ):
        errors.append("assumptions")
    return errors


def requirement_errors(requirements):
    errors = []
    ids = set()
    for req in requirements:
        if any(not nonempty(req.get(k)) for k in ("id", "subject", "constraint", "priority", "spec", "acceptance")):
            errors.append("requirement")
        if req.get("id") in ids:
            errors.append("duplicate")
        ids.add(req.get("id"))
    if not requirements:
        errors.append("requirements")
    # Hai yêu cầu cứng cho cùng chức năng không thể vừa bắt buộc offline vừa chỉ online.
    for req in requirements:
        for other in requirements:
            if req.get("subject") == other.get("subject") and req.get("priority") == other.get("priority") == "must":
                if {req.get("constraint"), other.get("constraint")} == {"offline", "online"}:
                    errors.append("conflict")
    return errors


def validate(brief):
    """Trả lỗi cụ thể, không coi tài liệu đủ trường là bằng chứng hiệu quả."""
    return basic_errors(brief) + requirement_errors(brief.get("requirements") or [])


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / "project"
        shutil.copytree(FIXTURE, self.base)
        self.brief = json.loads((self.base / "brief.json").read_text(encoding="utf-8"))

    def run_sample(self, **variables):
        env = {**os.environ, **variables}
        env.pop("DOCUMENT_DIR", None)
        env.pop("SUGGESTIONS_AVAILABLE", None)
        env.update(variables)
        return subprocess.run([sys.executable, "lookup.py"], cwd=self.base, env=env, capture_output=True, text=True)

    def test_traceability_and_conflicts(self):
        self.assertEqual(validate(self.brief), [])
        missing = copy.deepcopy(self.brief)
        missing["decision"]["rollback"] = ""
        self.assertIn("decision", validate(missing))
        for section, key in (("metric", "event"), ("cost", "currency"), ("diagram", "component"), ("setup", "command")):
            mutated = copy.deepcopy(self.brief)
            mutated[section][key] = ""
            self.assertIn(section, validate(mutated))
        mutated = copy.deepcopy(self.brief)
        mutated["alternatives"] = ["Tài liệu in", "Tài liệu in"]
        self.assertIn("alternatives", validate(mutated))
        mutated = copy.deepcopy(self.brief)
        mutated["requirements"][1]["id"] = "R-001"
        self.assertIn("duplicate", validate(mutated))
        conflict = copy.deepcopy(self.brief)
        conflict["requirements"].append({**conflict["requirements"][0], "id": "R-003", "constraint": "online"})
        self.assertIn("conflict", validate(conflict))
        conflict["requirements"][-1]["priority"] = "should"
        self.assertNotIn("conflict", validate(conflict))
        self.assertTrue((self.base / self.brief["handover"]["document"]).is_file())
        self.assertTrue((self.base / self.brief["decision"]["document"]).is_file())
        for req in self.brief["requirements"]:
            spec = (self.base / req["spec"]).read_text(encoding="utf-8")
            self.assertIn(req["id"], spec)

    def test_clean_start_missing_configuration_and_dependency(self):
        missing = self.run_sample()
        self.assertEqual(missing.returncode, 2)
        self.assertIn("Thiếu DOCUMENT_DIR", missing.stderr)
        self.assertNotIn("Gợi ý khả dụng", missing.stdout)
        docs = self.base / "dữ liệu"
        docs.mkdir()
        (docs / "guide.txt").write_text("Hướng dẫn tiếng Việt", encoding="utf-8")
        online = self.run_sample(DOCUMENT_DIR=str(docs), SUGGESTIONS_AVAILABLE="1")
        offline = self.run_sample(DOCUMENT_DIR=str(docs), SUGGESTIONS_AVAILABLE="0")
        self.assertEqual((online.returncode, offline.returncode), (0, 0))
        self.assertIn("Hướng dẫn tiếng Việt", offline.stdout)
        self.assertIn("Gợi ý khả dụng", online.stdout)
        self.assertIn("Gợi ý không khả dụng", offline.stdout)
        self.assertNotIn("Gợi ý khả dụng", offline.stdout)
        (docs / "guide.txt").write_text("", encoding="utf-8")
        self.assertEqual(self.run_sample(DOCUMENT_DIR=str(docs)).returncode, 2)
        (docs / "guide.txt").unlink()
        self.assertEqual(self.run_sample(DOCUMENT_DIR=str(docs)).returncode, 2)


if __name__ == "__main__":
    unittest.main()
