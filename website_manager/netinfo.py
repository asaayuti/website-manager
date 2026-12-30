"""Info jaringan lokal mesin: IP LAN utama dan daftar alamat IP milik mesin ini."""

from __future__ import annotations

import ipaddress
import socket
import subprocess
import threading
import time

_CACHE_TTL = 15.0
_lock = threading.Lock()
_cache: dict = {"lan_ip": None, "lan_ips": [], "ts": 0.0}


def _run(args: list[str]) -> str:
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=1.5, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout if result.returncode == 0 else ""


def _detect() -> tuple[str | None, list[str]]:
    lan_ip: str | None = None
    ips: list[str] = []

    # 1) Alamat sumber rute default = IP LAN utama (mis. 192.168.1.4).
    parts = _run(["ip", "-4", "route", "get", "1.1.1.1"]).split()
    if "src" in parts:
        candidate = parts[parts.index("src") + 1]
        try:
            if not ipaddress.ip_address(candidate).is_loopback:
                lan_ip = candidate
        except ValueError:
            pass

    # 2) Semua alamat IPv4 non-loopback milik antarmuka mesin.
    for line in _run(["ip", "-4", "-o", "addr", "show"]).splitlines():
        parts = line.split()
        if "inet" not in parts:
            continue
        address = parts[parts.index("inet") + 1].split("/")[0]
        try:
            if ipaddress.ip_address(address).is_loopback:
                continue
        except ValueError:
            continue
        if address not in ips:
            ips.append(address)

    # 3) Cadangan: UDP connect trick bila perintah `ip` tidak tersedia.
    if not lan_ip:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.5)
            sock.connect(("1.1.1.1", 80))
            candidate = sock.getsockname()[0]
            sock.close()
            if candidate and not candidate.startswith("127."):
                lan_ip = candidate
        except OSError:
            pass

    if lan_ip and lan_ip not in ips:
        ips.insert(0, lan_ip)
    return lan_ip, ips


def refresh_cache(force: bool = False) -> tuple[str | None, list[str]]:
    now = time.monotonic()
    with _lock:
        if not force and _cache["ts"] and now - _cache["ts"] < _CACHE_TTL:
            return _cache["lan_ip"], list(_cache["lan_ips"])
    lan_ip, ips = _detect()
    with _lock:
        _cache.update(lan_ip=lan_ip, lan_ips=ips, ts=time.monotonic())
    return lan_ip, ips


def primary_lan_ip() -> str | None:
    """IP LAN utama mesin (mis. 192.168.1.4), None bila tidak ada jaringan."""
    return refresh_cache()[0]


def lan_ips() -> list[str]:
    """Semua alamat IPv4 non-loopback milik mesin ini (Wi-Fi, Tailscale, docker, dll.)."""
    return refresh_cache()[1]
