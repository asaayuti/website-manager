import os
import tempfile
import unittest

from website_manager import detector
from website_manager.detector import Listener, choose_hosts, parse_proc_net, unit_for_pid
from website_manager.probe import ProbeResult


class DetectorTests(unittest.TestCase):
    def test_parse_proc_net_ipv4(self):
        text = (
            "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"
            "   0: 0100007F:0BB9 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 12345 1\n"
            "   1: 0100007F:1F90 00000000:0000 01 00000000:00000000 00:00000000 00000000  1000        0 99999 1\n"
            "   2: 00000000:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 555 1\n"
        )
        listeners = parse_proc_net(text)
        self.assertEqual(
            listeners,
            [Listener("127.0.0.1", 3001, "12345"), Listener("0.0.0.0", 8080, "555")],
        )

    def test_parse_proc_net_ipv6(self):
        text = (
            "  sl  local_address                         remote_address                        st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"
            "   0: 00000000000000000000000000000000:1F90 00000000000000000000000000000000:0000 0A 00:00000000 00:00000000 00:00000000  1000        0 777 1\n"
        )
        listeners = parse_proc_net(text, v6=True)
        self.assertEqual(listeners, [Listener("::", 8080, "777")])

    def test_choose_hosts(self):
        self.assertEqual(
            choose_hosts(
                [Listener("192.168.1.4", 80, "1"), Listener("0.0.0.0", 80, "2")]
            ),
            ["127.0.0.1", "192.168.1.4"],
        )
        self.assertEqual(
            choose_hosts([Listener("192.168.1.4", 3040, "1")]), ["192.168.1.4"]
        )
        self.assertEqual(choose_hosts([Listener("::", 80, "1")]), ["127.0.0.1", "::1"])
        self.assertEqual(
            choose_hosts([Listener("100.86.22.78", 8780, "1")]), ["100.86.22.78"]
        )

    def test_unit_for_pid(self):
        with tempfile.TemporaryDirectory() as tmp:
            pid_dir = os.path.join(tmp, "2080")
            os.makedirs(pid_dir)
            with open(os.path.join(pid_dir, "cgroup"), "w") as handle:
                handle.write(
                    "0::/user.slice/user-1000.slice/user@1000.service/app.slice/proyekku.service\n"
                )
            self.assertEqual(unit_for_pid(2080, proc_root=tmp), "proyekku.service")
            with open(os.path.join(pid_dir, "cgroup"), "w") as handle:
                handle.write(
                    "0::/user.slice/user-1000.slice/user@1000.service/init.scope\n"
                )
            self.assertIsNone(unit_for_pid(2080, proc_root=tmp))
            self.assertIsNone(unit_for_pid(9999, proc_root=tmp))

    def _detect(
        self,
        probe_map,
        unit_info=None,
        hosts=None,
        pids=None,
        units=None,
        bind_scope="loopback",
    ):
        def fake_probe(host, port, timeout=1.0):
            return probe_map.get(host)

        return detector._detect_port(
            3040,
            hosts or ["127.0.0.1"],
            pids or [],
            units or [],
            unit_info or {},
            0.5,
            fake_probe,
            bind_scope=bind_scope,
        )

    def test_classify_bind(self):
        self.assertEqual(detector.classify_bind([Listener("0.0.0.0", 80, "1")]), "any")
        self.assertEqual(
            detector.classify_bind(
                [Listener("::", 80, "1"), Listener("127.0.0.1", 80, "2")]
            ),
            "any",
        )
        self.assertEqual(
            detector.classify_bind(
                [Listener("127.0.0.1", 80, "1"), Listener("::1", 80, "2")]
            ),
            "loopback",
        )
        self.assertEqual(
            detector.classify_bind([Listener("192.168.1.4", 80, "1")]), "lan"
        )
        self.assertEqual(detector.classify_bind([Listener("::1", 80, "1")]), "loopback")

    def test_detect_prefers_human_page_title(self):
        rec = self._detect(
            {"127.0.0.1": ProbeResult(200, "ProyekKu — Manajemen Proyek", "/")}
        )
        self.assertEqual(rec["name"], "ProyekKu")
        self.assertEqual(rec["id"], "auto-3040")
        self.assertEqual(rec["url"], "http://127.0.0.1:3040")
        self.assertEqual(rec["monogram"], "P")
        self.assertEqual(rec["bind_scope"], "loopback")
        self.assertTrue(rec["hint"] == "")

    def test_detect_records_bind_scope(self):
        rec = self._detect(
            {"127.0.0.1": ProbeResult(200, "ProyekKu", "/")}, bind_scope="any"
        )
        self.assertEqual(rec["bind_scope"], "any")

    def test_detect_generic_title_uses_service_name(self):
        info = {
            "meja-cockpit.service": {
                "description": "Meja Cockpit - Pluang Dashboard (Next.js local)",
                "workingdirectory": "/x",
            }
        }
        rec = self._detect(
            {"127.0.0.1": ProbeResult(200, "Dashboard", "/")},
            unit_info=info,
            units=["meja-cockpit.service"],
        )
        self.assertEqual(rec["name"], "Meja Cockpit")
        self.assertEqual(rec["service"], "meja-cockpit.service")
        self.assertEqual(rec["monogram"], "MC")

    def test_detect_lowercase_title_uses_service_name(self):
        info = {
            "clip-studio-frontend.service": {
                "description": "Clip Studio frontend (Next.js, port 3200)"
            }
        }
        rec = self._detect(
            {"127.0.0.1": ProbeResult(200, "clip-studio local", "/")},
            unit_info=info,
            units=["clip-studio-frontend.service"],
        )
        self.assertEqual(rec["name"], "Clip Studio")

    def test_detect_uses_specific_host_url(self):
        rec = self._detect(
            {"192.168.1.4": ProbeResult(200, "Meja Cockpit", "/")},
            hosts=["192.168.1.4"],
        )
        self.assertEqual(rec["url"], "http://192.168.1.4:3040")

    def test_detect_collects_icon_candidates(self):
        rec = self._detect(
            {
                "127.0.0.1": ProbeResult(
                    200,
                    "ProyekKu",
                    "/",
                    icon_urls=(
                        "http://127.0.0.1:3040/icon.svg",
                        "http://127.0.0.1:3040/favicon.ico",
                    ),
                )
            }
        )
        self.assertEqual(
            rec["iconCandidates"],
            ["http://127.0.0.1:3040/icon.svg", "http://127.0.0.1:3040/favicon.ico"],
        )
        fallback = self._detect(
            {"127.0.0.1": ProbeResult(200, "ProyekKu", "/", icon_urls=())}
        )
        self.assertEqual(
            fallback["iconCandidates"], ["http://127.0.0.1:3040/favicon.ico"]
        )

    def test_detect_rejects_empty_or_failed_probe(self):
        self.assertIsNone(self._detect({"127.0.0.1": ProbeResult(200, "", "/")}))
        self.assertIsNone(self._detect({}))


if __name__ == "__main__":
    unittest.main()
