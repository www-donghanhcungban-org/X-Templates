"""T-5895: kiểm HTML và quyền qua HTTP trên fixture cục bộ."""

import json
import threading
import unittest
import urllib.error
import urllib.request
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urljoin
from xml.etree import ElementTree


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.canonical = []
        self.title = False
        self.jsonld = False
        self.reading_json = False
        self.data = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            self.links.append(a.get("href"))
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        if tag == "title":
            self.title = True
        if tag == "script" and a.get("type") == "application/ld+json":
            self.reading_json = True

    def handle_data(self, data):
        if self.reading_json:
            self.data += data

    def handle_endtag(self, tag):
        if tag == "script" and self.reading_json:
            self.jsonld = isinstance(json.loads(self.data), dict)
            self.reading_json = False


class Handler(BaseHTTPRequestHandler):
    fault = ""
    slug = "/new"

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        path = self.path
        base = "http://%s:%s" % self.server.server_address
        if path == "/old" and self.slug != "/old":
            self.send_response(301)
            self.send_header("Location", self.slug)
            self.end_headers()
            return
        if path == "/private":
            status = 200 if self.fault == "private" else 403
            body = "SECRET" if status == 200 else "forbidden"
        elif path == "/draft":
            status = 200 if self.fault == "draft" else 404
            body = "draft"
        elif path == "/robots.txt":
            status, body = 200, "User-agent: *\nDisallow: /private\nSitemap: " + base + "/sitemap.xml"
        elif path == "/sitemap.xml":
            url = "/missing" if self.fault == "sitemap" else self.slug
            status, body = 200, "<urlset><url><loc>" + base + url + "</loc></url></urlset>"
        elif path == self.slug:
            canonical = "/old" if self.fault == "canonical" else self.slug
            status, body = (
                200,
                (
                    '<html><head><title>Article</title><link rel="canonical" href="'
                    + base
                    + canonical
                    + '"><script type="application/ld+json">{"headline":"Article"}</script></head>'
                    + '<body><a href="/">Home</a></body></html>'
                ),
            )
        elif path == "/":
            status, body = 200, "home"
        else:
            status, body = 404, "missing"
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body.encode())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url):
    try:
        with urllib.request.build_opener(NoRedirect).open(url, timeout=3) as response:
            return response.status, response.headers, response.read().decode()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.headers, error.read().decode()


def verify(base, slug, previous=None):
    status, _, html = fetch(base + slug)
    assert status == 200
    page = Page()
    page.feed(html)
    assert page.title and page.canonical == [base + slug] and page.jsonld
    assert all(fetch(urljoin(base, link))[0] == 200 for link in page.links)
    status, _, sitemap = fetch(base + "/sitemap.xml")
    assert status == 200 and base + slug in [node.text for node in ElementTree.fromstring(sitemap).iter("loc")]
    status, _, robots = fetch(base + "/robots.txt")
    assert status == 200 and "Sitemap: " + base + "/sitemap.xml" in robots
    assert fetch(base + "/draft")[0] == 404
    assert fetch(base + "/private")[0] == 403
    if previous:
        status, headers, _ = fetch(base + previous)
        assert status == 301 and headers["Location"] == slug


class SearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://%s:%s" % cls.server.server_address

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def test_public_and_private_with_slug_change(self):
        Handler.fault = ""
        Handler.slug = "/old"
        verify(self.base, "/old")
        status, _, robots = fetch(self.base + "/robots.txt")
        self.assertEqual(status, 200)
        self.assertIn("/private", robots)
        Handler.slug = "/new"
        verify(self.base, "/new", "/old")

    def test_wrong_output_is_detected(self):
        Handler.slug = "/new"
        for fault in ("canonical", "sitemap", "draft", "private"):
            with self.subTest(fault=fault):
                Handler.fault = fault
                with self.assertRaises(AssertionError):
                    verify(self.base, "/new", "/old")
        Handler.fault = ""

    def test_cli_has_no_public_search_surface(self):
        self.assertEqual(fetch(self.base + "/cli")[0], 404)
