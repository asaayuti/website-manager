"""Deteksi rute Tailscale Serve dan Cloudflare Tunnel yang mengarah ke service lokal."""

from __future__ import annotations

import ipaddress
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


@dataclass(frozen=True)
class RemoteRoute:
    provider: str  # "tailscale" | "cloudflare"
    url: str
    port: int

    def as_dict(self) -> dict:
        return {"provider": self.provider, "url": self.url}


def _run(args: list[str]) -> str:
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=2.0, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout if result.returncode == 0 else ""


def _target_port(target: str) -> int | None:
    """Ambil port dari target proxy lokal (mis. http://127.0.0.1:3200)."""
    try:
        parts = urlsplit(target.strip())
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    host = (parts.hostname or "").lower()
    if not host:
        return None
    if host != "localhost":
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            return None
        if not (ip.is_loopback or ip.is_private):
            return None
    try:
        return parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        return None


def _with_path(base: str, path: str) -> str:
    if not path or path == "/":
        return base
    return base.rstrip("/") + "/" + path.lstrip("/")


def parse_tailscale_serve(payload: str) -> list[RemoteRoute]:
    """Parse keluaran `tailscale serve status --json` menjadi rute remote."""
    try:
        data = json.loads(payload)
    except (TypeError, ValueError):
        return []
    web = data.get("Web") if isinstance(data, dict) else None
    if not isinstance(web, dict):
        return []
    routes: list[RemoteRoute] = []
    for host_key, entry in web.items():
        if not isinstance(host_key, str) or not isinstance(entry, dict):
            continue
        handlers = entry.get("Handlers")
        if not isinstance(handlers, dict):
            continue
        host, _, port_text = host_key.rpartition(":")
        if not host:
            host, port_text = host_key, "443"
        try:
            listen_port = int(port_text)
        except ValueError:
            listen_port = 443
        base = f"https://{host}" + ("" if listen_port == 443 else f":{listen_port}")
        for path, handler in handlers.items():
            if not isinstance(handler, dict):
                continue
            proxy = handler.get("Proxy")
            if not isinstance(proxy, str):
                continue
            port = _target_port(proxy)
            if port is None:
                continue
            routes.append(
                RemoteRoute(
                    provider="tailscale",
                    url=_with_path(base, str(path)),
                    port=port,
                )
            )
    return routes


def discover_tailscale(run=None) -> list[RemoteRoute]:
    runner = run or _run
    return parse_tailscale_serve(runner(["tailscale", "serve", "status", "--json"]))


def _clean_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    return value.strip()


def parse_cloudflare_config(text: str) -> list[RemoteRoute]:
    """Ambil pasangan hostname + service lokal dari config.yml cloudflared."""
    routes: list[RemoteRoute] = []
    rule: dict[str, str] = {}

    def flush() -> None:
        hostname = rule.get("hostname")
        service = rule.get("service")
        if not hostname or not service:
            return
        port = _target_port(service)
        if port is None:
            return
        try:
            service_path = urlsplit(service).path
        except ValueError:
            service_path = ""
        path = rule.get("path") or service_path
        routes.append(
            RemoteRoute(
                provider="cloudflare",
                url=_with_path(f"https://{hostname}", path or ""),
                port=port,
            )
        )

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("- "):
            flush()
            rule = {}
            stripped = stripped[2:].strip()
        match = re.match(r"^(hostname|service|path)\s*:\s*(.+)$", stripped)
        if match:
            rule[match.group(1)] = _clean_scalar(match.group(2))
    flush()
    return routes


def default_cloudflare_configs() -> list[Path]:
    paths: list[Path] = []
    for base in (
        Path.home() / ".cloudflared",
        Path.home() / ".config" / "cloudflared",
        Path("/etc/cloudflared"),
    ):
        for name in ("config.yml", "config.yaml"):
            paths.append(base / name)
    return paths


def discover_cloudflare(config_paths=None) -> list[RemoteRoute]:
    paths = (
        list(config_paths) if config_paths is not None else default_cloudflare_configs()
    )
    routes: list[RemoteRoute] = []
    seen: set[tuple[str, str]] = set()
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError:
            continue
        for route in parse_cloudflare_config(text):
            key = (route.provider, route.url)
            if key in seen:
                continue
            seen.add(key)
            routes.append(route)
    return routes


def discover(run=None, config_paths=None) -> list[RemoteRoute]:
    """Semua rute remote yang aktif/terkonfigurasi untuk service lokal."""
    routes = discover_tailscale(run=run) + discover_cloudflare(
        config_paths=config_paths
    )
    pairs = sorted({(r.provider, r.url, r.port) for r in routes})
    return [RemoteRoute(provider=p, url=u, port=port) for p, u, port in pairs]


def by_port(routes: list[RemoteRoute]) -> dict[int, list[dict]]:
    """Kelompokkan rute per port lokal untuk ditempel ke state situs."""
    grouped: dict[int, list[dict]] = {}
    for route in routes:
        bucket = grouped.setdefault(route.port, [])
        item = route.as_dict()
        if item not in bucket:
            bucket.append(item)
    order = {"tailscale": 0, "cloudflare": 1}
    for bucket in grouped.values():
        bucket.sort(key=lambda item: order.get(item.get("provider"), 9))
    return grouped
