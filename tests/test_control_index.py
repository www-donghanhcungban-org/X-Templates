"""T-5782 — sinh chỉ mục ID theo tài liệu nguồn và kiểm bản công bố."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt

FRAMEWORK = ROOT / "framework"
INDEX = FRAMEWORK / "control-index.json"


def render() -> bytes:
    docs, errors = xt.load_docs(FRAMEWORK)
    if errors:
        raise ValueError(errors)
    files = {f"{doc.rel}.md": sorted(item.id for item in doc.items) for doc in docs if doc.items}
    ids = [key for keys in files.values() for key in keys]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Chỉ mục rỗng hoặc trùng ID")
    return (json.dumps({"schema": 1, "files": files}, indent=2, ensure_ascii=False) + "\n").encode()


class ControlIndexTest(unittest.TestCase):
    def test_published_index_matches_sources(self) -> None:
        self.assertEqual(INDEX.read_bytes(), render(), "Sinh lại chỉ mục theo framework/README.md")
