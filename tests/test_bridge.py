import socket
import threading
import time
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from website_manager.bridge import BridgeManager, TcpBridge


class _Hello(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def do_GET(self):
        body = b"halo dari loopback"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class _FakeBridge:
    def __init__(self, listen_ip, listen_port, **kwargs):
        self.listen_ip = listen_ip
        self.listen_port = listen_port
        self.kwargs = kwargs
        self.started = False
        self.stopped = False
        self.fail = False

    def start(self):
        if self.fail:
            return False
        self.started = True
        return True

    def stop(self):
        self.stopped = True


class BridgeTests(unittest.TestCase):
    def test_tcp_bridge_forwards_http(self):
        upstream = ThreadingHTTPServer(("127.0.0.1", 0), _Hello)
        up_port = upstream.server_address[1]
        threading.Thread(
            target=upstream.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        ).start()
        bridge_port = _free_port()
        bridge = TcpBridge(
            "127.0.0.1", bridge_port, target_host="127.0.0.1", target_port=up_port
        )
        self.assertTrue(bridge.start())
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{bridge_port}/", timeout=3
            ) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"halo dari loopback")
        finally:
            bridge.stop()
            upstream.shutdown()
            upstream.server_close()
        refused = False
        deadline = time.time() + 1.5
        while time.time() < deadline:
            probe = socket.socket()
            probe.settimeout(0.2)
            try:
                probe.connect(("127.0.0.1", bridge_port))
            except OSError:
                refused = True
                break
            finally:
                probe.close()
            time.sleep(0.05)
        self.assertTrue(refused, "listener bridge masih menerima koneksi setelah stop")

    def test_manager_sync_lifecycle(self):
        created = []

        def factory(listen_ip, port, **kwargs):
            bridge = _FakeBridge(listen_ip, port, **kwargs)
            created.append(bridge)
            return bridge

        manager = BridgeManager(bridge_cls=factory)
        manager.sync({3001, 8781}, "192.168.1.4")
        self.assertEqual(manager.active_ports(), [3001, 8781])
        self.assertTrue(all(b.started for b in created))
        manager.sync({3001}, "192.168.1.4")
        self.assertEqual(manager.active_ports(), [3001])
        self.assertTrue(created[1].stopped)
        manager.sync({3001}, "192.168.1.5")
        self.assertEqual(manager.active_ports(), [3001])
        self.assertEqual(manager._bridges[3001].listen_ip, "192.168.1.5")
        manager.sync(set(), None)
        self.assertEqual(manager.active_ports(), [])
        self.assertTrue(all(b.stopped for b in created))

    def test_manager_skips_failed_bind(self):
        created = []

        def factory(listen_ip, port, **kwargs):
            bridge = _FakeBridge(listen_ip, port, **kwargs)
            bridge.fail = port == 3001
            created.append(bridge)
            return bridge

        manager = BridgeManager(bridge_cls=factory)
        manager.sync({3001, 8781}, "192.168.1.4")
        self.assertEqual(manager.active_ports(), [8781])


if __name__ == "__main__":
    unittest.main()
