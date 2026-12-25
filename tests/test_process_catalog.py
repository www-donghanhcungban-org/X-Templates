"""Kiểm HTML giả, không thay cho kiểm site và số liệu tìm kiếm thực."""

import copy
import importlib.util
from html.parser import HTMLParser
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "catalog_site", Path(__file__).parent / "fixtures/process/catalog/site.py"
)
assert SPEC and SPEC.loader
site = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(site)

DATA = {
    "locales": {"vi": "/vi/", "en": "/en/"},
    "name": "Cửa hàng thử",
    "address": "Địa chỉ mẫu",
    "hours": "09:00–17:00",
    "variant": "đỏ",
    "price": 120,
    "stock": 3,
    "image": "/red.jpg",
    "alt": "Áo đỏ",
    "filter": "/?color=red",
    "video": "/watch/red",
    "thumbnail": "/red-video.jpg",
}


class Document(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.links = {}
        self.fields = {}
        self.images = []
        self.anchors = {}
        self.active = None
        self.lang = ""
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs["lang"]
        if tag == "link" and attrs.get("rel") == "alternate":
            self.links[attrs["hreflang"]] = attrs["href"]
        if tag == "span":
            self.active = attrs.get("id")
        if tag == "img":
            self.images.append((attrs.get("src"), attrs.get("alt")))
        if tag == "a":
            self.anchors[attrs.get("id")] = attrs.get("href")

    def handle_endtag(self, tag):
        if tag == "span":
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.fields[self.active] = data


class CatalogProcessTest(unittest.TestCase):
    def setUp(self):
        self.data = copy.deepcopy(DATA)
        self.site = site.Site(self.data)
        self.site.build()

    def assert_catalog(self, pages, expected):
        self.assertEqual(set(pages), set(expected["locales"]))
        for locale, html in pages.items():
            doc = Document(html)
            self.assertEqual(doc.lang, locale)
            self.assertEqual(doc.links, expected["locales"])
            for key in ("name", "address", "hours", "variant", "price", "stock"):
                self.assertEqual(doc.fields.get(key), str(expected[key]))
            self.assertIn((expected["image"], expected["alt"]), doc.images)
            self.assertIn((expected["thumbnail"], "video"), doc.images)
            self.assertEqual(doc.anchors, {"filter": expected["filter"], "video": expected["video"]})
            self.assertTrue(expected["image"] and expected["alt"] and expected["thumbnail"])

    def test_two_way_locales_and_catalog(self):
        self.assert_catalog(self.site.cache, DATA)

    def test_wrong_hours_price_stock_or_missing_image_is_detected(self):
        for key, value in (("hours", "00:00"), ("price", 5), ("stock", 0), ("image", ""), ("thumbnail", "")):
            with self.subTest(key=key):
                self.data[key] = value
                self.site.build()
                with self.assertRaises(AssertionError):
                    self.assert_catalog(self.site.cache, DATA)
                self.data[key] = DATA[key]

    def test_missing_reciprocal_link_and_locale_are_detected(self):
        pages = self.site.cache.copy()
        pages["en"] = pages["en"].replace('<link rel="alternate" hreflang="vi" href="/vi/">', "")
        with self.assertRaises(AssertionError):
            self.assert_catalog(pages, DATA)
        del pages["vi"]
        with self.assertRaises(AssertionError):
            self.assert_catalog(pages, DATA)

    def test_update_rebuilds_all_locales_and_replaces_old_cache(self):
        self.data.update(price=99, stock=0, image="/new.jpg", alt="Áo mới", hours="10:00–18:00")
        with self.assertRaises(AssertionError):
            self.assert_catalog(self.site.cache, self.data)
        self.site.build()
        self.assert_catalog(self.site.cache, self.data)
        for html in self.site.cache.values():
            self.assertNotIn("/red.jpg", html)
            self.assertNotIn("09:00–17:00", html)


if __name__ == "__main__":
    unittest.main()
