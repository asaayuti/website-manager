import base64
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from website_manager.icons import FaviconStore, IconData, detect_image_type, fetch_icon

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
SVG_BYTES = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
    b'<rect width="16" height="16" fill="#f0a24a"/></svg>'
)


class _Icons(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def do_GET(self):
        routes = {
            "/icon.svg": (200, "image/svg+xml", SVG_BYTES),
            "/icon.png": (200, "image/png", PNG_BYTES),
            "/fake.ico": (
                200,
                "text/html; charset=utf-8",
                b"<!doctype html><html><title>Bukan ikon</title></html>",
            ),
            "/html-svg": (
                200,
                "text/html",
                b'<html><body><svg xmlns="http://www.w3.org/2000/svg"></svg></body></html>',
            ),
            "/svg-script": (
                200,
                "image/svg+xml",
                b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            ),
        }
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/icon.svg")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        status, ctype, body = routes.get(
            self.path, (404, "text/plain", b"tidak ada")
        )
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class DetectImageTests(unittest.TestCase):
    def test_detects_common_formats(self):
        self.assertEqual(detect_image_type(PNG_BYTES), ("image/png", "png"))
        self.assertEqual(
            detect_image_type(b"\x00\x00\x01\x00" + b"\x00" * 8),
            ("image/x-icon", "ico"),
        )
        self.assertEqual(
            detect_image_type(SVG_BYTES, "image/svg+xml"),
            ("image/svg+xml", "svg"),
        )
        self.assertEqual(
            detect_image_type(b"GIF89a" + b"\x00" * 8), ("image/gif", "gif")
        )
        self.assertEqual(
            detect_image_type(b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 4),
            ("image/webp", "webp"),
        )

    def test_rejects_html_empty_and_svg_script(self):
        self.assertIsNone(detect_image_type(b"", "image/png"))
        self.assertIsNone(detect_image_type(b"<html></html>", "text/html"))
        self.assertIsNone(detect_image_type(PNG_BYTES, "text/html"))
        self.assertIsNone(detect_image_type(SVG_BYTES, "image/png"))
        self.assertIsNone(
            detect_image_type(
                b'<svg xmlns="http://www.w3.org/2000/svg"><script>x</script></svg>',
                "image/svg+xml",
            )
        )


class FetchIconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Icons)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_fetches_svg_png_and_redirect(self):
        svg = fetch_icon(self.url("/icon.svg"))
        self.assertIsNotNone(svg)
        self.assertEqual((svg.content_type, svg.extension), ("image/svg+xml", "svg"))
        self.assertEqual(svg.data, SVG_BYTES)

        png = fetch_icon(self.url("/icon.png"))
        self.assertIsNotNone(png)
        self.assertEqual(png.content_type, "image/png")

        redirected = fetch_icon(self.url("/redirect"))
        self.assertIsNotNone(redirected)
        self.assertEqual(redirected.data, SVG_BYTES)

    def test_rejects_html_missing_oversize_and_external(self):
        self.assertIsNone(fetch_icon(self.url("/fake.ico")))
        self.assertIsNone(fetch_icon(self.url("/html-svg")))
        self.assertIsNone(fetch_icon(self.url("/svg-script")))
        self.assertIsNone(fetch_icon(self.url("/tidak-ada")))
        self.assertIsNone(fetch_icon(self.url("/icon.png"), max_bytes=8))
        self.assertIsNone(fetch_icon("https://example.com/favicon.ico"))
        self.assertIsNone(fetch_icon("http://user:pass@127.0.0.1:1/x.ico"))
        self.assertIsNone(fetch_icon("file:///etc/passwd"))

    def test_data_urls(self):
        encoded = base64.b64encode(SVG_BYTES).decode("ascii")
        icon = fetch_icon(f"data:image/svg+xml;base64,{encoded}")
        self.assertIsNotNone(icon)
        self.assertEqual(icon.data, SVG_BYTES)
        plain = fetch_icon("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3C/svg%3E")
        self.assertIsNotNone(plain)
        self.assertEqual(plain.extension, "svg")
        self.assertIsNone(fetch_icon("data:text/plain;base64,PHN2Zz48L3N2Zz4="))
        self.assertIsNone(fetch_icon("data:image/svg+xml;base64,bukan-base64!!!"))


class FaviconStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now = [100.0]
        self.store = FaviconStore(
            self.tmp.name,
            retry_after=60.0,
            clock=lambda: self.now[0],
        )

    def test_caches_first_successful_candidate_and_persists(self):
        calls = []

        def fake_fetch(url):
            calls.append(url)
            if url.endswith(".ico"):
                return None
            return IconData("image/svg+xml", "svg", SVG_BYTES)

        candidates = ["http://127.0.0.1:3001/favicon.ico", "http://127.0.0.1:3001/icon.svg"]
        entry = self.store.ensure("auto-3001", candidates, fetch=fake_fetch)
        self.assertIsNotNone(entry)
        self.assertEqual(calls, candidates)
        self.assertEqual(entry["source"], candidates[1])
        self.assertEqual(entry["contentType"], "image/svg+xml")
        self.assertEqual(len(entry["hash"]), 12)

        url = self.store.url_for("auto-3001")
        self.assertEqual(url, f"/api/icon/auto-3001?v={entry['hash']}")
        read = self.store.read("auto-3001")
        self.assertEqual(read, (SVG_BYTES, "image/svg+xml", entry["hash"]))

        # Pemanggilan berikutnya tidak mengunduh ulang.
        calls.clear()
        again = self.store.ensure("auto-3001", candidates, fetch=fake_fetch)
        self.assertEqual(again["hash"], entry["hash"])
        self.assertEqual(calls, [])

        # Cache bertahan setelah restart.
        reopened = FaviconStore(self.tmp.name)
        self.assertEqual(reopened.url_for("auto-3001"), url)
        self.assertEqual(reopened.read("auto-3001")[0], SVG_BYTES)

    def test_failure_retry_ttl_and_changed_candidates(self):
        calls = []

        def failing(url):
            calls.append(url)
            return None

        self.assertIsNone(
            self.store.ensure("auto-2", ["http://127.0.0.1:2/favicon.ico"], fetch=failing)
        )
        self.assertEqual(len(calls), 1)
        self.store.ensure("auto-2", ["http://127.0.0.1:2/favicon.ico"], fetch=failing)
        self.assertEqual(len(calls), 1)  # masih dalam TTL

        self.now[0] += 61
        self.store.ensure("auto-2", ["http://127.0.0.1:2/favicon.ico"], fetch=failing)
        self.assertEqual(len(calls), 2)

        # Kandidat baru langsung dicoba meski masih dalam TTL.
        self.store.ensure(
            "auto-2",
            ["http://127.0.0.1:2/favicon.ico", "http://127.0.0.1:2/icon.svg"],
            fetch=failing,
        )
        self.assertEqual(len(calls), 4)

    def test_changed_source_refetches_and_rejects_bad_inputs(self):
        def fake_fetch(url):
            if "new" in url:
                return IconData("image/png", "png", PNG_BYTES)
            return IconData("image/svg+xml", "svg", SVG_BYTES)

        self.store.ensure("auto-3", ["http://127.0.0.1:3/old.svg"], fetch=fake_fetch)
        entry = self.store.ensure("auto-3", ["http://127.0.0.1:3/new.png"], fetch=fake_fetch)
        self.assertEqual(entry["source"], "http://127.0.0.1:3/new.png")
        self.assertEqual(entry["file"], "auto-3.png")

        for bad_id in ("", "../x", "a/b", "a b", "."):
            self.assertIsNone(self.store.ensure(bad_id, ["http://127.0.0.1/x"], fetch=fake_fetch))
            self.assertIsNone(self.store.read(bad_id))
            self.assertIsNone(self.store.url_for(bad_id))

        # Hasil fetch dengan tipe/ekstensi tidak aman ditolak.
        def bad_fetch(url):
            return IconData("text/html", "html", b"<html></html>")

        self.assertIsNone(
            self.store.ensure("auto-4", ["http://127.0.0.1:4/favicon.ico"], fetch=bad_fetch)
        )


if __name__ == "__main__":
    unittest.main()
