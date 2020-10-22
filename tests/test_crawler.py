"""Unit and integration tests for AsyncCrawler using a local http.server."""

import asyncio
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, Tuple

from crawler import AsyncCrawler, extract_metadata, is_same_origin, normalize_url


SITE_PAGES: Dict[str, Tuple[int, str]] = {
    "/": (
        200,
        "<html><head><title>Home Page</title>"
        '<meta name="description" content="Main index">'
        "</head><body><h1>Welcome</h1>"
        '<a href="/about">About</a>'
        '<a href="/docs/guide#intro">Guide</a>'
        '<a href="/missing">Broken</a>'
        '<a href="https://external.example.org/out">External</a>'
        "</body></html>",
    ),
    "/about": (
        200,
        "<html><head><title>About Us</title></head>"
        '<body><h1>About</h1><a href="/">Home</a><a href="/deep/page">Deep</a></body></html>',
    ),
    "/docs/guide": (
        200,
        "<html><head><title>User Guide</title></head>"
        "<body><h1>Guide</h1><h2>Setup</h2></body></html>",
    ),
    "/deep/page": (
        200,
        "<html><head><title>Deep Page</title></head><body><h1>Depth 2</h1></body></html>",
    ),
}


class _TestSiteHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        status, body = SITE_PAGES.get(self.path, (404, "<html><title>Not Found</title></html>"))
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format: str, *args: object) -> None:
        return


class CrawlerTest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _TestSiteHandler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_url_normalization_and_origin_check(self) -> None:
        self.assertEqual(
            normalize_url("/docs/guide/#section", "http://example.com/"),
            "http://example.com/docs/guide",
        )
        self.assertIsNone(normalize_url("mailto:test@example.com", "http://example.com/"))
        self.assertTrue(is_same_origin("http://example.com/a", "http://example.com/b"))
        self.assertFalse(is_same_origin("http://example.com/a", "https://other.com/a"))

    def test_html_metadata_extraction(self) -> None:
        html = SITE_PAGES["/"][1]
        meta = extract_metadata(html, "http://127.0.0.1:8000/")
        self.assertEqual(meta.title, "Home Page")
        self.assertEqual(meta.description, "Main index")
        self.assertEqual(meta.headings, ["Welcome"])
        self.assertIn("http://127.0.0.1:8000/about", meta.links)
        self.assertIn("http://127.0.0.1:8000/docs/guide", meta.links)

    def test_async_crawler_respects_same_origin_depth_and_reports_broken_links(self) -> None:
        crawler = AsyncCrawler(max_depth=2, max_pages=20, concurrency=4)
        report = asyncio.run(crawler.crawl(self.base_url + "/"))

        urls = {p.url for p in report.pages}
        self.assertIn(self.base_url + "/", urls)
        self.assertIn(self.base_url + "/about", urls)
        self.assertIn(self.base_url + "/docs/guide", urls)
        self.assertIn(self.base_url + "/deep/page", urls)
        self.assertNotIn("https://external.example.org/out", urls)

        broken_urls = [p.url for p in report.broken_pages]
        self.assertEqual(broken_urls, [self.base_url + "/missing"])

    def test_depth_limit_excludes_deeper_pages(self) -> None:
        crawler = AsyncCrawler(max_depth=1, max_pages=20, concurrency=3)
        report = asyncio.run(crawler.crawl(self.base_url + "/"))
        urls = {p.url for p in report.pages}
        self.assertIn(self.base_url + "/about", urls)
        self.assertNotIn(self.base_url + "/deep/page", urls)


if __name__ == "__main__":
    unittest.main()
