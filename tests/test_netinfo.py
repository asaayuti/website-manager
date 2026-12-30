import unittest
from unittest import mock

from website_manager import netinfo


class _Result:
    def __init__(self, stdout: str, returncode: int = 0):
        self.stdout = stdout
        self.returncode = returncode


def _fake_run(args, **kwargs):
    if args[:3] == ["ip", "-4", "route"]:
        return _Result("1.1.1.1 via 192.168.1.1 dev wlp2s0 src 192.168.1.4 uid 1000\n")
    if args[:4] == ["ip", "-4", "-o", "addr"]:
        return _Result(
            "1: lo    inet 127.0.0.1/8 scope host lo\n"
            "2: wlp2s0    inet 192.168.1.4/24 brd 192.168.1.255 scope global dynamic wlp2s0\n"
            "3: tailscale0    inet 100.86.22.78/32 scope global tailscale0\n"
            "4: docker0    inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0\n"
        )
    return _Result("", 1)


class NetinfoTests(unittest.TestCase):
    def tearDown(self):
        netinfo.refresh_cache(force=True)

    def test_detect_parses_ip_output(self):
        with mock.patch("website_manager.netinfo.subprocess.run", side_effect=_fake_run):
            lan_ip, ips = netinfo.refresh_cache(force=True)
        self.assertEqual(lan_ip, "192.168.1.4")
        self.assertEqual(ips, ["192.168.1.4", "100.86.22.78", "172.17.0.1"])

    def test_fallback_when_ip_command_missing(self):
        with mock.patch("website_manager.netinfo.subprocess.run", side_effect=OSError):
            lan_ip, ips = netinfo._detect()
        self.assertTrue(lan_ip is None or not lan_ip.startswith("127."))
        self.assertIsInstance(ips, list)


if __name__ == "__main__":
    unittest.main()
