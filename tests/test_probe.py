import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from website_manager.probe import (
    check_url,
    extract_icon_urls,
    extract_title,
    is_local_hostname,
    is_local_url,
    local_port,
    normalize_url,
    probe_http,
)


class _Pages(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def do_GET(self):
        routes = {
            "/": (
                200,
                "text/html; charset=utf-8",
                "<html><head><title>Halo — Dunia</title></head></html>",
            ),
            "/json": (200, "application/json", '{"ok": true}'),
            "/redir": (302, "text/html", ""),
            "/auth": (401, "text/html; charset=utf-8", "<title>Masuk Dulu</title>"),
            "/err": (500, "text/html", "<title>Error</title>"),
            "/notitle": (200, "text/html", "<html><body>tanpa judul</body></html>"),
            "/with-icon": (
                200,
                "text/html; charset=utf-8",
                "<html><head><title>Ikon</title>"
                '<link rel="icon" href="/logo.png"></head></html>',
            ),
        }
        if self.path == "/redir":
            self.send_response(302)
            self.send_header("Location", "/login")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path == "/login":
            status, ctype, body = (
                200,
                "text/html; charset=utf-8",
                "<title>Halaman Login</title>",
            )
        else:
            status, ctype, body = routes.get(
                self.path, (404, "text/html", "<title>404</title>")
            )
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Pages)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_extract_title(self):
        self.assertEqual(extract_title("<title>  Halo   Dunia </title>"), "Halo Dunia")
        self.assertEqual(extract_title("<html></html>"), "")
        self.assertEqual(extract_title('<TITLE data-x="1">Atas</TITLE>'), "Atas")

    def test_extract_icon_urls(self):
        base = "http://127.0.0.1:3001/app/"
        document = """
        <html><head>
          <link rel="apple-touch-icon" href="/apple.png">
          <link rel="icon" type="image/svg+xml" href="icon.svg">
          <link rel="shortcut icon" href="//127.0.0.1:3001/favicon.ico">
          <link rel="icon" href="data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=">
          <link rel="stylesheet" href="/app.css">
          <link rel="icon" href="data:text/plain;base64,SGk=">
          <link rel="icon" href="icon.svg">
        </head></html>
        """
        self.assertEqual(
            extract_icon_urls(document, base),
            (
                "http://127.0.0.1:3001/app/icon.svg",
                "http://127.0.0.1:3001/favicon.ico",
                "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=",
                "http://127.0.0.1:3001/apple.png",
            ),
        )
        self.assertEqual(extract_icon_urls("<html></html>", base), ())

    def test_probe_html_and_redirect(self):
        result = probe_http("127.0.0.1", self.port)
        self.assertIsNotNone(result)
        self.assertEqual(result.status, 200)
        self.assertEqual(result.title, "Halo — Dunia")
        self.assertEqual(result.icon_urls, ())
        with_icon = probe_http("127.0.0.1", self.port, path="/with-icon")
        self.assertEqual(
            with_icon.icon_urls, (f"http://127.0.0.1:{self.port}/logo.png",)
        )

        redirected = probe_http("127.0.0.1", self.port, path="/redir")
        self.assertIsNotNone(redirected)
        self.assertEqual(redirected.title, "Halaman Login")
        self.assertEqual(redirected.path, "/login")

        auth = probe_http("127.0.0.1", self.port, path="/auth")
        self.assertIsNotNone(auth)
        self.assertEqual(auth.status, 401)

    def test_probe_rejects_json_errors_and_untitled(self):
        self.assertIsNone(probe_http("127.0.0.1", self.port, path="/json"))
        self.assertIsNone(probe_http("127.0.0.1", self.port, path="/err"))
        untitled = probe_http("127.0.0.1", self.port, path="/notitle")
        self.assertIsNotNone(untitled)
        self.assertEqual(untitled.title, "")

    def test_probe_unreachable(self):
        probe_sock = socket.socket()
        probe_sock.bind(("127.0.0.1", 0))
        free_port = probe_sock.getsockname()[1]
        probe_sock.close()
        self.assertIsNone(probe_http("127.0.0.1", free_port, timeout=0.3))

    def test_check_url(self):
        self.assertTrue(check_url(f"http://127.0.0.1:{self.port}/"))
        self.assertTrue(check_url(f"http://127.0.0.1:{self.port}/json"))

    def test_local_detection(self):
        self.assertTrue(is_local_hostname("localhost"))
        self.assertTrue(is_local_hostname("127.0.0.1"))
        self.assertTrue(is_local_hostname("192.168.1.4"))
        self.assertTrue(is_local_hostname("100.86.22.78"))
        self.assertFalse(is_local_hostname("example.com"))
        self.assertFalse(is_local_hostname("8.8.8.8"))
        self.assertTrue(is_local_url("http://127.0.0.1:3000"))
        self.assertTrue(is_local_url("http://localhost:3000/x"))
        self.assertFalse(is_local_url("https://example.com"))
        self.assertEqual(local_port("http://127.0.0.1:3040/"), 3040)
        self.assertEqual(local_port("http://localhost/"), 80)
        self.assertIsNone(local_port("https://example.com:8443"))

    def test_normalize_url(self):
        self.assertEqual(normalize_url("127.0.0.1:5000"), "http://127.0.0.1:5000")
        self.assertEqual(
            normalize_url(" https://contoh.id/a?b=1 "), "https://contoh.id/a?b=1"
        )
        for bad in (
            "",
            "javascript:alert(1)",
            "ftp://x",
            "http://",
            "http://user:pass@x.id",
            "http://a b",
            "http://x:99999",
        ):
            self.assertIsNone(normalize_url(bad), bad)


if __name__ == "__main__":
    unittest.main()
