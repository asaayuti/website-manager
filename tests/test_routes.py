import json
import os
import tempfile
import unittest

from website_manager import routes


TAILSCALE_JSON = json.dumps(
    {
        "TCP": {"443": {"HTTPS": True}, "8443": {"HTTPS": True}},
        "Web": {
            "sayuti-pc.tail687751.ts.net:443": {
                "Handlers": {"/": {"Proxy": "http://127.0.0.1:3200"}}
            },
            "sayuti-pc.tail687751.ts.net:8443": {
                "Handlers": {"/": {"Proxy": "http://192.168.1.4:3040"}}
            },
        },
    }
)


class RouteTests(unittest.TestCase):
    def test_parse_tailscale_serve(self):
        parsed = routes.parse_tailscale_serve(TAILSCALE_JSON)
        self.assertEqual(
            [(r.provider, r.url, r.port) for r in parsed],
            [
                ("tailscale", "https://sayuti-pc.tail687751.ts.net", 3200),
                ("tailscale", "https://sayuti-pc.tail687751.ts.net:8443", 3040),
            ],
        )

    def test_parse_tailscale_rejects_external_proxy(self):
        payload = json.dumps(
            {
                "Web": {
                    "host.ts.net:443": {
                        "Handlers": {"/": {"Proxy": "https://example.com:8443"}}
                    }
                }
            }
        )
        self.assertEqual(routes.parse_tailscale_serve(payload), [])

    def test_parse_cloudflare_config(self):
        text = """
tunnel: abc-123
credentials-file: /home/x/.cloudflared/abc.json
ingress:
  - hostname: app.example.com
    service: http://localhost:3001
  - hostname: notes.example.com
    path: /notes
    service: http://127.0.0.1:3005
  - service: http_status:404
"""
        parsed = routes.parse_cloudflare_config(text)
        self.assertEqual(
            [(r.provider, r.url, r.port) for r in parsed],
            [
                ("cloudflare", "https://app.example.com", 3001),
                ("cloudflare", "https://notes.example.com/notes", 3005),
            ],
        )

    def test_discover_cloudflare_reads_config_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.yml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(
                    "ingress:\n  - hostname: a.example.com\n"
                    "    service: http://localhost:3200\n"
                )
            found = routes.discover_cloudflare([path])
        self.assertEqual([r.url for r in found], ["https://a.example.com"])

    def test_discover_combines_and_groups_by_port(self):
        def fake_run(args):
            return TAILSCALE_JSON if args[0] == "tailscale" else ""

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.yml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(
                    "ingress:\n  - hostname: clip.example.com\n"
                    "    service: http://localhost:3200\n"
                )
            found = routes.discover(run=fake_run, config_paths=[path])
        grouped = routes.by_port(found)
        self.assertEqual(
            [item["provider"] for item in grouped[3200]], ["tailscale", "cloudflare"]
        )
        self.assertEqual(
            grouped[3040][0]["url"], "https://sayuti-pc.tail687751.ts.net:8443"
        )


if __name__ == "__main__":
    unittest.main()
