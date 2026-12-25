"""T-5898: kiểm bản mô tả giả và địa chỉ với server loopback."""

import copy
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).parent / "fixtures/process/store"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in {"/vi", "/en", "/vi/install", "/en/install"}:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        title = "Tra cứu hướng dẫn" if self.path.startswith("/vi") else "Search guides"
        self.wfile.write(f'<meta property="og:title" content="{title}">'.encode())

    def log_message(self, *_args):
        pass


def inspect(data, base):
    errors = []
    for locale, entry in data["locales"].items():
        for item in entry["features"] + entry["image_claims"]:
            if item not in data["capabilities"]:
                errors.append((locale, "claim"))
        if not entry["description"].strip() or entry["description"] != data["approved_copy"].get(locale):
            errors.append((locale, "description"))
        image = ROOT / entry["image"]
        try:
            title = ElementTree.parse(image).getroot().find("{http://www.w3.org/2000/svg}title")
            if title is None or title.text not in entry["image_claims"]:
                errors.append((locale, "image"))
        except (OSError, ElementTree.ParseError):
            errors.append((locale, "image"))
        for key in ("route", "fallback"):
            try:
                with urlopen(base + entry[key], timeout=2) as response:
                    content = response.read().decode("utf-8")
                if key == "route" and f'content="{entry["social_title"]}"' not in content:
                    errors.append((locale, "preview"))
            except HTTPError as exc:
                exc.close()
                errors.append((locale, key))
    return errors


def totals(rows):
    result = {}
    for row in rows:
        key = (row["channel"], row["metric"])
        result[key] = result.get(key, 0) + row["count"]
    return result


class StoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def setUp(self):
        self.data = json.loads((ROOT / "listing.json").read_text(encoding="utf-8"))

    def test_listing_and_mutations(self):
        self.assertEqual(inspect(self.data, self.base), [])
        for field, value, error in (
            ("features", ["thanh toán"], "claim"),
            ("image", "missing.svg", "image"),
            ("social_title", "Sai tiêu đề", "preview"),
            ("route", "/missing", "route"),
            ("fallback", "/missing", "fallback"),
            ("description", "Tính năng không có", "description"),
        ):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.data)
                changed["locales"]["vi"][field] = value
                self.assertIn(("vi", error), inspect(changed, self.base))

    def test_metrics_keep_channels_apart(self):
        result = totals(self.data["metrics"])
        self.assertEqual(result[("google-search", "impressions")], 4)
        self.assertEqual(result[("social-platform", "views")], 9)
        self.assertNotIn(("google-search", "views"), result)


if __name__ == "__main__":
    unittest.main()
