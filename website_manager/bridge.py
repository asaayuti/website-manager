"""Jembatan TCP LAN → loopback untuk situs yang hanya listen di 127.0.0.1.

Website Manager membuka listener di IP LAN mesin (mis. 192.168.1.4:3001) dan meneruskan
byte dua arah ke 127.0.0.1:3001, sehingga HP di Wi-Fi rumah bisa membuka situs
yang aslinya loopback-only tanpa mengubah konfigurasi service aslinya.
"""

from __future__ import annotations

import logging
import socket
import threading

log = logging.getLogger("website_manager.bridge")


class TcpBridge:
    """Satu listener TCP yang meneruskan koneksi ke target_host:target_port."""

    def __init__(
        self,
        listen_ip: str,
        listen_port: int,
        *,
        target_host: str = "127.0.0.1",
        target_port: int | None = None,
    ):
        self.listen_ip = listen_ip
        self.listen_port = listen_port
        self.target_host = target_host
        self.target_port = target_port or listen_port
        self._sock: socket.socket | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> bool:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((self.listen_ip, self.listen_port))
            sock.listen(64)
            sock.settimeout(0.5)
        except OSError as exc:
            sock.close()
            log.debug(
                "bridge %s:%s dilewati: %s", self.listen_ip, self.listen_port, exc
            )
            return False
        self._sock = sock
        self._thread = threading.Thread(
            target=self._accept_loop,
            name=f"website-manager-bridge-{self.listen_port}",
            daemon=True,
        )
        self._thread.start()
        return True

    def _accept_loop(self) -> None:
        while not self._stop.is_set():
            try:
                client, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(client,), daemon=True).start()

    def _handle(self, client: socket.socket) -> None:
        try:
            upstream = socket.create_connection(
                (self.target_host, self.target_port), timeout=3
            )
        except OSError:
            try:
                client.close()
            except OSError:
                pass
            return
        client.settimeout(None)
        upstream.settimeout(None)

        def pump(source: socket.socket, sink: socket.socket) -> None:
            try:
                while True:
                    data = source.recv(65536)
                    if not data:
                        break
                    sink.sendall(data)
            except OSError:
                pass
            finally:
                try:
                    sink.shutdown(socket.SHUT_WR)
                except OSError:
                    pass

        back = threading.Thread(target=pump, args=(upstream, client), daemon=True)
        forth = threading.Thread(target=pump, args=(client, upstream), daemon=True)
        forth.start()
        back.start()
        forth.join()
        back.join()
        for sock in (client, upstream):
            try:
                sock.close()
            except OSError:
                pass

    def stop(self) -> None:
        self._stop.set()
        if self._sock is not None:
            try:
                self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


class BridgeManager:
    """Menyelaraskan kumpulan TcpBridge dengan port loopback yang perlu dijembatani."""

    def __init__(self, bridge_cls=TcpBridge, *, target_host: str = "127.0.0.1"):
        self._bridge_cls = bridge_cls
        self._target_host = target_host
        self._lock = threading.Lock()
        self._bridges: dict[int, object] = {}
        self._listen_ip: str | None = None

    def sync(self, ports: set[int], listen_ip: str | None) -> None:
        with self._lock:
            if not listen_ip:
                self._stop_all_locked()
                self._listen_ip = None
                return
            if listen_ip != self._listen_ip:
                self._stop_all_locked()
                self._listen_ip = listen_ip
            for port in list(self._bridges):
                if port not in ports:
                    self._bridges.pop(port).stop()
            for port in sorted(ports):
                if port in self._bridges:
                    continue
                bridge = self._bridge_cls(
                    listen_ip, port, target_host=self._target_host
                )
                if bridge.start():
                    self._bridges[port] = bridge
                    log.info(
                        "bridge LAN %s:%s -> %s:%s",
                        listen_ip,
                        port,
                        self._target_host,
                        port,
                    )

    def active_ports(self) -> list[int]:
        with self._lock:
            return sorted(self._bridges)

    def stop_all(self) -> None:
        with self._lock:
            self._stop_all_locked()
            self._listen_ip = None

    def _stop_all_locked(self) -> None:
        for bridge in self._bridges.values():
            bridge.stop()
        self._bridges.clear()
