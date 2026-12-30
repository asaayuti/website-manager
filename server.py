#!/usr/bin/env python3
"""Website Manager — launcher situs pribadi lokal + Wi-Fi rumah.

Jalankan: python3 server.py [--port 4790] [--data-dir ./data]
Default bind 0.0.0.0 supaya bisa dibuka dari HP di Wi-Fi rumah; pakai --host 127.0.0.1
bila hanya ingin dari PC. Tanpa dependensi di luar Python 3 stdlib.
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import threading
from pathlib import Path

from website_manager import netinfo
from website_manager.hub import Hub
from website_manager.server import create_server
from website_manager.store import Store

ROOT = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Website Manager — launcher situs pribadi lokal"
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="0.0.0.0 = PC + Wi-Fi rumah (default), 127.0.0.1 = PC saja",
    )
    parser.add_argument("--port", type=int, default=4790)
    parser.add_argument("--data-dir", default=str(ROOT / "data"))
    parser.add_argument("--static-dir", default=str(ROOT / "static"))
    parser.add_argument(
        "--interval", type=float, default=8.0, help="interval pindai (detik)"
    )
    args = parser.parse_args(argv)
    if args.host not in ("0.0.0.0", "127.0.0.1", "::"):
        print(
            "Pakai --host 0.0.0.0 (Wi-Fi rumah) atau --host 127.0.0.1 (PC saja)",
            file=sys.stderr,
        )
        return 2

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    store = Store(args.data_dir)
    hub = Hub(store, ignore_ports={args.port}, interval=args.interval)
    server = create_server(args.host, args.port, hub, args.static_dir)

    def stop_server(signum, frame):  # noqa: ARG001
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop_server)
    signal.signal(signal.SIGINT, stop_server)

    hub.start_background()
    host_display = f"[{args.host}]" if ":" in args.host else args.host
    print(
        f"Website Manager berjalan di http://{host_display}:{args.port} (data: {args.data_dir})",
        flush=True,
    )
    if args.host in ("0.0.0.0", "::"):
        lan_ip = netinfo.primary_lan_ip()
        print(
            f"  dari PC: http://127.0.0.1:{args.port}"
            + (
                f"  |  dari HP (Wi-Fi rumah): http://{lan_ip}:{args.port}"
                if lan_ip
                else ""
            ),
            flush=True,
        )
    try:
        server.serve_forever(poll_interval=0.4)
    finally:
        hub.stop_background()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
