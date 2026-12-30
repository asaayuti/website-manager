import json
import os
import tempfile
import unittest

from website_manager.store import Store, ValidationError, build_state, validate_site_fields


def _auto(port, name, alive=True, **extra):
    base = {
        "id": f"auto-{port}",
        "source": "auto",
        "port": port,
        "url": f"http://127.0.0.1:{port}",
        "name": name,
        "monogram": name[:1].upper(),
        "color": "mustard",
        "alive": alive,
        "service": None,
        "pageTitle": name,
        "hint": "",
        "lastChecked": "2026-12-29T00:00:00Z",
        "lastSeen": "2026-12-29T00:00:00Z",
        "firstSeen": "2026-12-29T00:00:00Z",
    }
    base.update(extra)
    return base


class ValidationTests(unittest.TestCase):
    def test_valid_fields(self):
        fields = validate_site_fields(
            {
                "name": "  Situs   Saya ",
                "url": "127.0.0.1:5050",
                "color": "sage",
                "monogram": "ab",
                "iconUrl": "",
            }
        )
        self.assertEqual(
            fields,
            {
                "name": "Situs Saya",
                "url": "http://127.0.0.1:5050",
                "color": "sage",
                "monogram": "AB",
                "iconUrl": None,
            },
        )

    def test_required_fields(self):
        with self.assertRaises(ValidationError):
            validate_site_fields({"url": "http://x.id"})
        with self.assertRaises(ValidationError):
            validate_site_fields({"name": "X", "url": "javascript:alert(1)"})
        with self.assertRaises(ValidationError):
            validate_site_fields({"name": "X", "url": "http://x.id", "color": "ungu"})
        with self.assertRaises(ValidationError):
            validate_site_fields({"name": "X", "url": "http://x.id", "monogram": "ABC"})
        with self.assertRaises(ValidationError):
            validate_site_fields("bukan objek")

    def test_partial_update(self):
        self.assertEqual(
            validate_site_fields({"name": "Baru"}, partial=True), {"name": "Baru"}
        )
        self.assertEqual(
            validate_site_fields({"color": None}, partial=True), {"color": None}
        )
        self.assertEqual(validate_site_fields({}, partial=True), {})


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(self.tmp.name)

    def test_manual_crud_persists(self):
        site = self.store.add_site({"name": "Docs", "url": "https://docs.example.com"})
        self.assertTrue(site["id"].startswith("m-"))
        self.assertEqual(self.store.snapshot_manual()[0]["name"], "Docs")

        updated = self.store.update_site(site["id"], {"name": "Dokumen"})
        self.assertEqual(updated["name"], "Dokumen")
        self.assertIsNone(self.store.update_site("m-tidakada", {"name": "X"}))

        reopened = Store(self.tmp.name)
        self.assertEqual(reopened.snapshot_manual()[0]["name"], "Dokumen")
        self.assertTrue(reopened.delete_site(site["id"]))
        self.assertFalse(reopened.delete_site(site["id"]))
        self.assertEqual(Store(self.tmp.name).snapshot_manual(), [])

    def test_hidden_persists_and_dedupes(self):
        self.store.hide("auto-3001")
        self.store.hide("auto-3001")
        self.assertEqual(self.store.hidden_ids(), ["auto-3001"])
        self.assertEqual(Store(self.tmp.name).hidden_ids(), ["auto-3001"])
        self.store.unhide("auto-3001")
        self.assertEqual(self.store.hidden_ids(), [])

    def test_detected_persists(self):
        self.store.replace_detected([_auto(3001, "ProyekKu")])
        self.assertEqual(
            Store(self.tmp.name).snapshot_detected()[0]["name"], "ProyekKu"
        )

    def test_corrupt_files_fallback(self):
        for name in ("sites.json", "prefs.json", "detected.json"):
            with open(os.path.join(self.tmp.name, name), "w") as handle:
                handle.write("{rusak")
        fresh = Store(self.tmp.name)
        self.assertEqual(fresh.snapshot_manual(), [])
        self.assertEqual(fresh.snapshot_detected(), [])
        self.assertEqual(fresh.hidden_ids(), [])

    def test_wrong_json_shape_fallback(self):
        with open(os.path.join(self.tmp.name, "sites.json"), "w") as handle:
            json.dump({"bukan": "list"}, handle)
        with open(os.path.join(self.tmp.name, "prefs.json"), "w") as handle:
            json.dump([1, 2], handle)
        fresh = Store(self.tmp.name)
        self.assertEqual(fresh.snapshot_manual(), [])
        self.assertEqual(fresh.hidden_ids(), [])


class BuildStateTests(unittest.TestCase):
    def test_merge_hidden_and_manual_override(self):
        manual = [
            {
                "id": "m-1",
                "name": "Proyekku Baru",
                "url": "http://localhost:3001",
                "createdAt": "x",
            },
            {"id": "m-2", "name": "Blog", "url": "https://blog.example.com"},
        ]
        detected = [
            _auto(3001, "ProyekKu"),
            _auto(8781, "AGY Quota Monitor", alive=False),
            _auto(8788, "Token Harbor"),
        ]
        state = build_state(
            manual,
            detected,
            hidden=["auto-8788"],
            manual_alive={"m-1": True},
            now="2026-12-29T00:00:00Z",
        )
        names = [s["name"] for s in state["sites"]]
        # auto-3001 digantikan manual port 3001; auto-8788 tersembunyi; urut nama
        self.assertEqual(names, ["AGY Quota Monitor", "Blog", "Proyekku Baru"])
        self.assertEqual(state["hidden"][0]["id"], "auto-8788")
        self.assertEqual([s["id"] for s in state["sites"]], ["auto-8781", "m-2", "m-1"])

        blog = next(s for s in state["sites"] if s["id"] == "m-2")
        self.assertIsNone(blog["alive"])
        self.assertFalse(blog["local"])
        self.assertIsNone(blog["port"])

        proyek = next(s for s in state["sites"] if s["id"] == "m-1")
        self.assertTrue(proyek["alive"])
        self.assertTrue(proyek["local"])
        self.assertEqual(proyek["port"], 3001)
        self.assertEqual(proyek["monogram"], "PB")

        self.assertEqual(
            state["stats"],
            {
                "total": 3,
                "alive": 1,
                "dead": 1,
                "links": 1,
                "local": 2,
                "manual": 2,
                "hidden": 1,
            },
        )

    def test_manual_local_without_status_is_not_dead(self):
        manual = [{"id": "m-1", "name": "Lokal", "url": "http://127.0.0.1:9999"}]
        state = build_state(manual, [], [], {}, now="t")
        site = state["sites"][0]
        self.assertIsNone(site["alive"])
        self.assertTrue(site["local"])
        self.assertEqual(site["port"], 9999)

    def test_lan_urls(self):
        manual = [
            {"id": "m-1", "name": "Lokal", "url": "http://127.0.0.1:5000/x?y=1"},
            {"id": "m-2", "name": "Localhost", "url": "http://localhost/"},
            {"id": "m-3", "name": "Luar", "url": "https://blog.example.com"},
            {"id": "m-4", "name": "LAN", "url": "http://192.168.1.9:7000"},
        ]
        detected = [
            _auto(3001, "Loopback", bind_scope="loopback"),
            _auto(3200, "Any", url="http://127.0.0.1:3200", bind_scope="any"),
            _auto(3040, "Khusus", url="http://192.168.1.4:3040", bind_scope="lan"),
        ]
        state = build_state(manual, detected, [], {}, lan_ip="192.168.1.50")
        by_id = {site["id"]: site for site in state["sites"]}
        self.assertEqual(by_id["auto-3001"]["url"], "http://127.0.0.1:3001")
        self.assertEqual(by_id["auto-3001"]["lanUrl"], "http://192.168.1.50:3001")
        self.assertEqual(by_id["auto-3200"]["lanUrl"], "http://192.168.1.50:3200")
        self.assertEqual(by_id["auto-3040"]["lanUrl"], "http://192.168.1.4:3040")
        self.assertEqual(by_id["m-1"]["lanUrl"], "http://192.168.1.50:5000/x?y=1")
        self.assertEqual(by_id["m-2"]["lanUrl"], "http://192.168.1.50/")
        self.assertEqual(by_id["m-3"]["lanUrl"], "https://blog.example.com")
        self.assertEqual(by_id["m-4"]["lanUrl"], "http://192.168.1.9:7000")
        self.assertEqual(state["lanIp"], "192.168.1.50")

    def test_lan_url_without_lan_ip_is_original(self):
        state = build_state(
            [{"id": "m-1", "name": "Lokal", "url": "http://127.0.0.1:5000"}], [], [], {}
        )
        self.assertEqual(state["sites"][0]["lanUrl"], "http://127.0.0.1:5000")
        self.assertIsNone(state["lanIp"])

    def test_remote_urls_by_port(self):
        manual = [{"id": "m-1", "name": "Lokal", "url": "http://127.0.0.1:5000"}]
        detected = [_auto(3200, "Clip Studio", bind_scope="loopback")]
        remote_routes = {
            3200: [{"provider": "tailscale", "url": "https://pc.ts.net"}],
            5000: [{"provider": "cloudflare", "url": "https://app.example.com"}],
        }
        state = build_state(manual, detected, [], {}, remote_routes=remote_routes)
        by_id = {site["id"]: site for site in state["sites"]}
        self.assertEqual(
            by_id["auto-3200"]["remoteUrls"],
            [{"provider": "tailscale", "url": "https://pc.ts.net"}],
        )
        self.assertEqual(
            by_id["m-1"]["remoteUrls"],
            [{"provider": "cloudflare", "url": "https://app.example.com"}],
        )


if __name__ == "__main__":
    unittest.main()
