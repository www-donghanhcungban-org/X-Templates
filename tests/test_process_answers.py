"""Ca giá và trích dẫn giả lập, không suy ra kết quả tìm kiếm thật."""

import copy
import importlib.util
import json
import unittest
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures/process/answers"
spec = importlib.util.spec_from_file_location("pricing_contract", FIXTURES / "contract.py")
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AnswersTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((FIXTURES / "pricing.json").read_text())

    def test_supported_and_unknown(self):
        self.assertEqual(module.validate(self.data), 0.1)
        self.data["answer"].update(status="insufficient", claim="")
        self.assertEqual(module.validate(self.data), 0.1)
        self.data["report"].update(impressions=0, clicks=0)
        self.assertIsNone(module.validate(self.data))

    def test_mismatches_fail(self):
        mutations = (
            ("answer", "source_url", "https://example.test/cu"),
            ("answer", "effective", "2026-01-01"),
            ("answer", "claim", "Quyền hết ngay"),
            ("source", "editor", ""),
            ("source", "internal_links", []),
            ("source", "referrals", [{"url": "https://example.org", "paid_link": True}]),
            ("report", "scope", ""),
            ("report", "citations", None),
            ("report", "clicks", 101),
            ("bots", "GPTBot", "allow"),
        )
        for section, key, value in mutations:
            with self.subTest(section=section, key=key):
                data = copy.deepcopy(self.data)
                data[section][key] = value
                with self.assertRaises((ValueError, KeyError)):
                    module.validate(data)

    def test_bulk_duplicates_and_valid_translation(self):
        pages = [
            {"url": "https://example.test/gia", "locale": "vi", "text": "Giá theo kỳ"},
            {"url": "https://example.test/en/price", "locale": "en", "text": "Price per term"},
        ]
        module.check_pages(pages)
        pages.append({"url": "https://example.test/gia-2", "locale": "vi", "text": "  GIÁ theo kỳ "})
        with self.assertRaises(ValueError):
            module.check_pages(pages)

    def test_observations_and_aggregate_only(self):
        sample = module.summarize_observations("sample", ["correct", "wrong", "no_answer", "lost"])
        self.assertEqual(sample, {"ratio": 1 / 3, "lost": 1, "wrong": 1, "no_answer": 1})
        self.assertIsNone(module.summarize_observations("sample", ["lost"])["ratio"])
        self.assertEqual(
            module.summarize_observations("total", citations=3), {"citations": 3, "ratio": None, "lost": None}
        )
        with self.assertRaises(ValueError):
            module.summarize_observations("total", ["correct"], 3)
