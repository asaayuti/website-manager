import http.client
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

from markas.hub import Hub
from markas.server import create_server
from markas.store import Store

AUTO = [
    {
        "id": "auto-3001",
        "source": "auto",
        "port": 3001,
        "url": "http://127.0.0.1:3001",
        "name": "ProyekKu",
        "monogram": "P",
        "color": "mustard",
        "pageTitle": "ProyekKu — Manajemen Proyek",
        "service": "proyekku.service",
        "hint": "",
        "bind_scope": "loopback",
    },
    {
        "id": "auto-8781",
        "source": "auto",
        "port": 8781,
        "url": "http://127.0.0.1:8781",
        "name": "AGY Quota Monitor",
        "monogram": "AQ",
        "color": "sky",
        "pageTitle": "AGY Quota Monitor",
        "service": "agy-quota-monitor.service",
        "hint": "",
        "bind_scope": "loopback",
    },
]


class _NullBridges:
    """Pengganti BridgeManager di tes supaya tidak membuka listener sungguhan."""

    def __init__(self):
        self.calls = []

    def sync(self, ports, listen_ip):
        self.calls.append((set(ports), listen_ip))

    def stop_all(self):
        pass


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data_dir = os.path.join(self.tmp.name, "data")
        static_dir = os.path.join(self.tmp.name, "static")
        os.makedirs(static_dir)
        with open(os.path.join(static_dir, "index.html"), "w") as handle:
            handle.write("<!doctype html><title>Markas uji</title>")
        with open(os.path.join(static_dir, "app.css"), "w") as handle:
            handle.write("body{color:red}")
        with open(os.path.join(self.tmp.name, "rahasia.txt"), "w") as handle:
            handle.write("jangan bocor")

        self.scan_calls = 0

        def scan_fn(ignore_ports=()):
            self.scan_calls += 1
            return [dict(item) for item in AUTO]

        def check_fn(url):
            return ":9998" not in url

        self.store = Store(data_dir)
        self.data_dir = data_dir
        self.bridges = _NullBridges()
        self.hub = Hub(
            self.store,
            scan_fn=scan_fn,
            check_fn=check_fn,
            local_check=lambda url: "127.0.0.1" in url or "localhost" in url,
            bridges=self.bridges,
            lan_ip_fn=lambda: "192.168.1.4",
        )
        self.hub.refresh()
        self.server = create_server("127.0.0.1", 0, self.hub, static_dir)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        raw_body = json.dumps(body).encode("utf-8") if body is not None else None
        hdrs = dict(headers or {})
        if raw_body is not None:
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw_body, headers=hdrs)
        response = conn.getresponse()
        raw = response.read()
        conn.close()
        return response.status, raw

    def json_request(self, method, path, body=None, headers=None):
        status, raw = self.request(method, path, body, headers)
        return status, json.loads(raw.decode("utf-8")) if raw else None

    def test_state_and_health(self):
        status, state = self.json_request("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual({s["id"] for s in state["sites"]}, {"auto-3001", "auto-8781"})
        self.assertEqual(state["stats"]["alive"], 2)
        self.assertTrue(all(s["alive"] for s in state["sites"]))
        self.assertIn("generatedAt", state)
        status, health = self.json_request("GET", "/api/health")
        self.assertEqual((status, health), (200, {"ok": True}))

    def test_static_files_and_traversal(self):
        status, raw = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Markas uji", raw)
        status, raw = self.request("GET", "/static/app.css")
        self.assertEqual(status, 200)
        self.assertIn(b"color:red", raw)
        for path in (
            "/static/../rahasia.txt",
            "/static/%2e%2e/rahasia.txt",
            "/static/tidak-ada.js",
        ):
            status, raw = self.request("GET", path)
            self.assertEqual(status, 404, path)
            self.assertNotIn(b"jangan bocor", raw)
        status, _ = self.request("GET", "/tidak-ada")
        self.assertEqual(status, 404)

    def test_security_headers(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", "/")
        response = conn.getresponse()
        response.read()
        self.assertIn(
            "default-src 'self'", response.getheader("Content-Security-Policy")
        )
        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.getheader("X-Frame-Options"), "DENY")
        conn.close()

    def test_host_and_origin_guards(self):
        status, _ = self.json_request(
            "GET", "/api/state", headers={"Host": "evil.example"}
        )
        self.assertEqual(status, 403)
        status, _ = self.json_request(
            "POST",
            "/api/sites",
            {"name": "Blog", "url": "https://blog.example.com"},
            headers={"Origin": "http://evil.example"},
        )
        self.assertEqual(status, 403)
        allowed_origin = f"http://127.0.0.1:{self.port}"
        status, state = self.json_request(
            "POST",
            "/api/sites",
            {"name": "Blog", "url": "https://blog.example.com"},
            headers={"Origin": allowed_origin},
        )
        self.assertEqual(status, 201)
        self.assertEqual(state["stats"]["manual"], 1)

    def test_manual_crud_and_status(self):
        status, state = self.json_request(
            "POST", "/api/sites", {"name": "Lokal Baru", "url": "127.0.0.1:9999"}
        )
        self.assertEqual(status, 201)
        site = next(s for s in state["sites"] if s["name"] == "Lokal Baru")
        self.assertEqual(site["url"], "http://127.0.0.1:9999")
        self.assertTrue(site["alive"])
        self.assertTrue(site["local"])
        sid = site["id"]

        status, state = self.json_request(
            "PUT",
            f"/api/sites/{sid}",
            {"name": "Lokal Mati", "url": "http://127.0.0.1:9998"},
        )
        self.assertEqual(status, 200)
        site = next(s for s in state["sites"] if s["id"] == sid)
        self.assertEqual(site["name"], "Lokal Mati")
        self.assertFalse(site["alive"])

        status, state = self.json_request(
            "POST", "/api/sites", {"name": "Eksternal", "url": "https://contoh.id"}
        )
        ext = next(s for s in state["sites"] if s["name"] == "Eksternal")
        self.assertIsNone(ext["alive"])
        self.assertFalse(ext["local"])
        self.assertIsNone(ext["port"])

        status, state = self.json_request(
            "POST",
            "/api/sites",
            {"name": "Manual Proyekku", "url": "http://localhost:3001"},
        )
        self.assertEqual(status, 201)
        ids = {s["id"] for s in state["sites"]}
        self.assertNotIn("auto-3001", ids)
        self.assertTrue(
            any(
                s["name"] == "Manual Proyekku" and s["source"] == "manual"
                for s in state["sites"]
            )
        )

        status, state = self.json_request("DELETE", f"/api/sites/{sid}")
        self.assertEqual(status, 200)
        self.assertNotIn(sid, {s["id"] for s in state["sites"]})
        status, payload = self.json_request("DELETE", f"/api/sites/{sid}")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)
        self.assertEqual(
            Store(self.data_dir).snapshot_manual()[-1]["name"], "Manual Proyekku"
        )

    def test_validation_errors(self):
        cases = [
            {"name": "", "url": "http://x.id"},
            {"name": "X", "url": "javascript:alert(1)"},
            {"name": "X", "url": "http://x.id", "color": "pink"},
            {"name": "X", "url": "http://x.id", "monogram": "ABC"},
            {"name": "X", "url": "http://x.id", "iconUrl": "bukan url"},
            ["bukan", "objek"],
        ]
        for payload in cases:
            status, data = self.json_request("POST", "/api/sites", payload)
            self.assertEqual(status, 400, payload)
            self.assertIn("error", data)
        status, _ = self.request(
            "POST", "/api/sites", None, {"Content-Type": "application/json"}
        )
        self.assertEqual(status, 400)
        status, _ = self.json_request("PUT", "/api/sites/m-tidakada", {"name": "Y"})
        self.assertEqual(status, 404)

    def test_hidden_flow(self):
        status, state = self.json_request("POST", "/api/hidden", {"id": "auto-8781"})
        self.assertEqual(status, 200)
        self.assertNotIn("auto-8781", {s["id"] for s in state["sites"]})
        self.assertEqual([h["id"] for h in state["hidden"]], ["auto-8781"])
        self.assertEqual(state["stats"]["hidden"], 1)
        self.assertEqual(state["stats"]["total"], 1)
        self.assertNotIn(8781, self.bridges.calls[-1][0])

        status, _ = self.json_request("POST", "/api/hidden", {"id": "auto-9999"})
        self.assertEqual(status, 404)
        status, _ = self.json_request("POST", "/api/hidden", {"id": "m-123"})
        self.assertEqual(status, 400)

        status, state = self.json_request("DELETE", "/api/hidden/auto-8781")
        self.assertEqual(status, 200)
        self.assertIn("auto-8781", {s["id"] for s in state["sites"]})
        self.assertEqual(state["hidden"], [])
        self.assertIn(8781, self.bridges.calls[-1][0])

    def test_refresh_and_dead_transition(self):
        self.assertEqual(self.scan_calls, 1)
        # Scan berikutnya: 8781 hilang -> status mati, tile tetap ada
        self.hub.scan_fn = lambda ignore_ports=(): [
            dict(item) for item in AUTO if item["id"] == "auto-3001"
        ]
        # Gagal sekali belum dicap mati (probe bisa lambat); gagal dua kali baru mati.
        status, state = self.json_request("POST", "/api/refresh")
        self.assertEqual(status, 200)
        self.assertTrue(
            next(s for s in state["sites"] if s["id"] == "auto-8781")["alive"]
        )
        self.assertEqual(state["stats"]["dead"], 0)
        status, state = self.json_request("POST", "/api/refresh")
        self.assertEqual(status, 200)
        dead = next(s for s in state["sites"] if s["id"] == "auto-8781")
        self.assertFalse(dead["alive"])
        self.assertEqual(state["stats"]["dead"], 1)
        self.assertEqual(state["stats"]["alive"], 1)
        self.assertTrue(any(s["id"] == "auto-8781" for s in state["hidden"]) is False)

    def test_lan_urls_and_bridge_sync(self):
        status, state = self.json_request("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(state["lanIp"], "192.168.1.4")
        proyekku = next(s for s in state["sites"] if s["id"] == "auto-3001")
        self.assertEqual(proyekku["url"], "http://127.0.0.1:3001")
        self.assertEqual(proyekku["lanUrl"], "http://192.168.1.4:3001")
        self.assertEqual(self.bridges.calls[-1], ({3001, 8781}, "192.168.1.4"))

        status, state = self.json_request(
            "POST", "/api/sites", {"name": "Lokal", "url": "http://127.0.0.1:9999"}
        )
        self.assertEqual(status, 201)
        site = next(s for s in state["sites"] if s["name"] == "Lokal")
        self.assertEqual(site["lanUrl"], "http://192.168.1.4:9999")
        self.assertIn(9999, self.bridges.calls[-1][0])

        status, state = self.json_request(
            "POST", "/api/sites", {"name": "Luar", "url": "https://contoh.id"}
        )
        self.assertEqual(status, 201)
        ext = next(s for s in state["sites"] if s["name"] == "Luar")
        self.assertEqual(ext["lanUrl"], "https://contoh.id")

    def test_lan_host_and_origin_allowed(self):
        with mock.patch(
            "markas.netinfo.lan_ips", return_value=["192.168.1.4", "100.86.22.78"]
        ):
            status, state = self.json_request(
                "POST",
                "/api/sites",
                {"name": "Dari HP", "url": "https://contoh.id"},
                headers={
                    "Host": f"192.168.1.4:{self.port}",
                    "Origin": f"http://192.168.1.4:{self.port}",
                },
            )
            self.assertEqual(status, 201)
            self.assertEqual(state["stats"]["manual"], 1)
            status, _ = self.json_request(
                "GET", "/api/state", headers={"Host": f"100.86.22.78:{self.port}"}
            )
            self.assertEqual(status, 200)
            status, _ = self.json_request(
                "GET", "/api/state", headers={"Host": f"10.9.9.9:{self.port}"}
            )
            self.assertEqual(status, 403)
            status, _ = self.json_request(
                "POST",
                "/api/sites",
                {"name": "X", "url": "https://contoh.id"},
                headers={
                    "Host": f"192.168.1.4:{self.port}",
                    "Origin": "http://192.168.1.4:9999",
                },
            )
            self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
